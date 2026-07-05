# Design Document — Mini Skill & Competency Graph System

## (a) Graph schema design choices

### Labelled property graph in Neo4j
Skills, roles, tracks, sectors, and courses form a densely interconnected web
whose most valuable questions are *traversal* questions — "what are the
transitive prerequisites of this skill?", "which skills does this role require
that I don't have?". These are awkward multi-join queries in a relational store
but are first-class, index-free-adjacency traversals in a property graph. Neo4j
was the assignment's preferred option and fits the access pattern.

### One node label per entity type; ids as the merge key
Each entity becomes its own label (`Sector`, `SkillTrack`, `Skill`, `JobRole`,
`Course`) with the dataset's stable `SKL-`/`ROL-`/… ids as the natural key. A
uniqueness constraint per label enforces integrity *and* provisions the index
that makes `MERGE`-by-id ingestion and lookups fast.

### Directed, semantically-named relationships
The five required relationships are modelled exactly as specified, with
direction chosen to match how queries traverse them:

| Relationship | Direction | Why |
|--------------|-----------|-----|
| `(Sector)-[:HAS]->(SkillTrack)` | top-down | taxonomy ownership |
| `(SkillTrack)-[:CONTAINS]->(Skill)` | top-down | a track groups skills |
| `(Skill)-[:REQUIRED_BY]->(JobRole)` | skill→role | "what does this role need" fans in on the role |
| `(Skill)-[:PREREQUISITE_OF]->(Skill)` | prereq→dependent | source must be learned before target |
| `(Course)-[:TEACHES]->(Skill)` | course→skill | course discovery per skill gap |

`PREREQUISITE_OF` points **from prerequisite to dependent**, so a topological
sort over the edges yields a valid learning order directly. Note that `CONTAINS`
and `TEACHES` are **not** in the JSON `edges` block — they are derived from
`skills[].track_ids` and `courses[].skill_ids` (66 and 55 edges; verified),
which is easy to miss if you only load the three edge arrays.

---

## (b) Trade-offs considered

- **Neo4j vs. NetworkX (in-memory).** NetworkX would remove the DB dependency
  and make setup trivial, but it doesn't persist, doesn't scale past one process,
  and wouldn't demonstrate the graph-database modelling the role targets. Neo4j
  costs a local service in exchange for persistence, Cypher, and a realistic
  path to the full framework.

- **Gap ranking: heuristic score vs. learned model.** With no labelled outcome
  data, a transparent, explainable heuristic (SDFE priority + prerequisite
  "unlock" count + difficulty bonus) is more defensible and debuggable than a
  black-box model — each term maps to a clear, stated rationale.

- **Text-to-Cypher vs. fixed intent templates (Part C).** The LLM generates
  Cypher from the graph schema rather than classifying into predefined intents:
  it generalises to unanticipated questions and keeps logic in one prompt instead
  of a growing `if/elif`. The graph computes the answer, so the LLM only authors
  the query and phrases the returned rows — it can't hallucinate skills/courses.
  Two risks are mitigated: **safety** — every generated query passes a static
  keyword check *and* runs in a Neo4j read transaction (defense in depth);
  **grounding** — the prompt includes a live node catalogue (all ~120 nodes), so
  the model resolves loose wording ("AI Engineer") to the exact node with no
  few-shot examples.

### Assumptions / known data gaps
- `REQUIRED_BY.importance` is documented (Core/Supporting) but **absent** in the
  provided JSON. The schema supports it and gap-ranking rewards `Core`, but the
  term is neutral until the data carries it.
- Course nodes lack the README's `mode`/`certification`/`url` fields; only fields
  actually present are loaded.

---

## (c) Scaling to the full SkillsFuture framework

The full framework is ~38 sectors, 119+ job roles, and many more skills/courses
— roughly an order of magnitude larger. The design scales along three axes:

1. **Data & query cost.** Even the full framework is small for Neo4j (thousands
   of nodes). Id uniqueness constraints already provide the needed indexes, and
   batched `UNWIND ... MERGE` ingestion is O(edges). Prerequisite expansion is a
   bounded traversal from the target skills — it touches the local neighbourhood,
   not the whole graph — so query cost grows with pathway depth, not graph size.

2. **Schema stability.** New sectors/roles/skills are just more nodes and edges —
   no migration. New *relationship types* (`SIMILAR_TO`, role-to-role ladders,
   …) slot in without touching existing queries.

3. **LLM layer (the one part that must change).** The prompt currently includes
   the full node catalogue, which works only because the dataset is tiny (~120
   nodes); at full scale that would exceed the context window. The fix is
   *retrieval* — resolve the user's terms to candidate nodes first (full-text or
   vector search) and inject only those, keeping the static schema fixed. The
   rest of the pipeline (read-only guards, self-correction retry) is unchanged.
