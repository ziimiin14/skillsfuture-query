# Mini Skill & Competency Graph System

Ingests the SkillsFuture Skills Framework dataset into a **Neo4j** knowledge
graph and exposes an intelligent query interface over **FastAPI**, including a
natural-language layer backed by **Gemini** (`google-genai`).

Covers assignment **Parts A (modelling & ingestion)**, **B (learning-path &
gap-analysis queries)**, and **C (natural-language querying)**.

> **📋 Development plan:** see **[`docs/PLAN.md`](docs/PLAN.md)** for the phased
> build plan and milestones (M1–M4), laid out as a **Gantt chart**.

---

## Architecture

```
                        ┌──────────────────────────────────────────┐
   HTTP (JSON)          │                FastAPI (app.main)          │
  ───────────────────▶  │  /learning-path  /gap-analysis  /nl-query  │
                        └───────────────┬────────────────────────────┘
                                        │
             ┌──────────────────────────┼───────────────────────────┐
             ▼                          ▼                           ▼
   services/learning_path     services/gap_analysis         llm/pipeline (Part C)
             │                          │                 NL → Cypher → execute → NL
             │                          │                            │
             └───────────┬─────────────┘                            │
                         ▼                                           ▼
              services/graph_queries  ◀───── Cypher ─────▶    Neo4j graph
                         ▲
                         │  (Part A ingestion)
              ingest/loader  ◀──── data/skillsfuture_dataset.json
```

- **Parts A & B do not depend on the LLM.** The NL layer (`app/llm`) sits on top
  and calls the same graph services.
- **NL layer uses Gemini.** The `/nl-query` endpoint calls Gemini (via
  `google-genai`) to generate and phrase queries; a `GEMINI_API_KEY` is required
  for it. Parts A & B work without it. See
  [Part C](#part-c--natural-language-queries).

### Module layout

| Path | Responsibility |
|------|----------------|
| `app/config.py` | Settings from `.env` (secrets as `SecretStr`). |
| `app/db/` | Neo4j driver wrapper + schema constraints. |
| `app/ingest/` | JSON → graph loader + `python -m app.ingest` CLI (Part A). |
| `app/services/` | Learning-path, gap-analysis, shared Cypher (Part B). |
| `app/llm/` | Text-to-Cypher pipeline: schema context, Gemini client, safety guard (Part C). |
| `app/api/` + `app/main.py` | FastAPI routes and app. |

---

## Setup (≤ 15 minutes)

### Prerequisites
Install [`uv`](https://docs.astral.sh/uv/) (manages Python and dependencies) and
Neo4j via Homebrew, then start Neo4j:
```bash
brew install uv
brew install neo4j
brew services start neo4j
```

### 1. Install dependencies
```bash
uv sync
```

### 2. Configure `.env`
Create `.env` in the repo root (it is git-ignored):
```dotenv
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your-neo4j-password

# Part C — LLM (Gemini Developer API via google-genai). Required for /nl-query.
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash
```
Get a key from [Google AI Studio](https://ai.google.dev/gemini-api/docs/get-started).
Parts A & B (ingestion, `/learning-path`, `/gap-analysis`) run without it; only
the `/nl-query` endpoint needs the key.

### 3. Ingest the dataset (Part A)
```bash
uv run python -m app.ingest --reset
```
Prints an actual-vs-expected count table for every node label and relationship
type. All rows should read `[ok]`.

### 4. Run the API
```bash
uv run uvicorn app.main:app --reload
```
Open **http://127.0.0.1:8000/docs** for interactive Swagger docs.

---

## Part A — Graph model

**Nodes:** `Sector`, `SkillTrack`, `Skill`, `JobRole`, `Course` (each keyed by a
unique `id` with a uniqueness constraint).

**Relationships:**

| Source | Relationship | Target | Origin in dataset |
|--------|--------------|--------|-------------------|
| Sector | `HAS` | SkillTrack | `edges.sector_has_track` |
| SkillTrack | `CONTAINS` | Skill | derived from `skills[].track_ids` |
| Skill | `REQUIRED_BY` | JobRole | `edges.skill_required_by_role` |
| Skill | `PREREQUISITE_OF` | Skill | `edges.skill_prerequisite_of` |
| Course | `TEACHES` | Skill | derived from `courses[].skill_ids` |

Ingestion is **idempotent** (`MERGE` on ids), so re-running upserts rather than
duplicating. See [`docs/DESIGN.md`](docs/DESIGN.md) for schema rationale,
trade-offs, and scaling notes.

---

## Part B — Query interface

### Learning path — `POST /learning-path`
Ordered skills to acquire for a target role, respecting prerequisites
(topological sort, foundational-first tie-break).
```bash
curl -s localhost:8000/learning-path -H 'content-type: application/json' \
  -d '{"current_skill_ids":["SKL-02","SKL-51","SKL-20"],"target_role_id":"ROL-01"}'
```

### Gap analysis — `POST /gap-analysis`
Missing skills ranked by priority (SDFE-priority, prerequisite unlocks,
difficulty) with recommended courses per gap.
```bash
curl -s localhost:8000/gap-analysis -H 'content-type: application/json' \
  -d '{"current_skill_ids":["SKL-01","SKL-03","SKL-17","SKL-18","SKL-19"],"target_role_id":"ROL-02"}'
```

Valid ids are listed in [`data/skillsfuture_dataset.json`](data/skillsfuture_dataset.json)
(e.g. `ROL-01` = Data Scientist, `SKL-01` = Python Programming).

---

## Part C — Natural language queries (text-to-Cypher)

`POST /nl-query` answers a plain-English question by having the LLM **generate a
Cypher query** from the graph schema, executing it read-only, and having the LLM
**phrase the answer** from the returned rows.

```bash
curl -s localhost:8000/nl-query -H 'content-type: application/json' \
  -d '{"question":"I know Python and SQL. What is the fastest path to becoming an AI Engineer?"}'
```

Response includes the generated `cypher`, the `data` rows it returned, and the
natural-language `answer` — so every answer is transparent and auditable.

> **Worked examples:** see **[`results/`](results/)** for the 3 required NL
> templates run against this endpoint, each with its input and full output
> (answer, generated Cypher, and returned rows).

### Pipeline
```
question ──▶ (1) LLM + graph schema ──▶ Cypher
                                          │  (2) read-only guard + READ transaction
                                          ▼
             answer ◀── (3) LLM phrases ── query results (rows)
```

The LLM authors and phrases; **the graph computes the answer**, so it can't
invent skills or courses that aren't in the data. Handles the 3 required
templates (skills-for-role, fastest-path, transferable-between-economies) plus
ad-hoc questions like "What courses teach Machine Learning?".

### Safety
LLM-generated Cypher passes two independent guards before running:
1. A static keyword check ([`cypher_guard.py`](app/llm/cypher_guard.py)) — rejects
   `CREATE/MERGE/DELETE/SET/CALL/…` and multi-statement queries.
2. Execution inside a Neo4j **read transaction** — the server itself blocks any
   write that slips past the static check.

If a generated query errors, the pipeline gets **one self-correction retry** with
the error fed back to the model.

### Grounding the LLM
The model never sees the raw data during setup — it sees the graph schema plus a
**node catalogue** (every node and its key properties) generated at runtime from
Neo4j. That lets it map loose wording ("AI Engineer") to the exact node
("AI / Machine Learning Engineer") and filter by exact id/name. This context is
built in [`schema_context.py`](app/llm/schema_context.py).

---

## Design document

See **[`docs/DESIGN.md`](docs/DESIGN.md)** for schema choices, trade-offs, and
how the system scales to the full SkillsFuture framework.
