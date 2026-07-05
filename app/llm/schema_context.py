"""Graph schema + node catalogue fed to the LLM for Cypher generation (Part C).

The LLM writes correct, grounded Cypher only if it knows both the graph's *shape*
(labels, properties, relationships) and its *vocabulary* (the actual nodes). This
dataset is small (~120 nodes), so instead of hand-written few-shot examples we
give the model the **entire node catalogue** at runtime — every Sector, Track,
Skill, JobRole, and Course with its key properties.

With the real vocabulary in context, the model can *semantically* map a user's
wording to the exact node — "AI Engineer" → the JobRole "AI / Machine Learning
Engineer", "sustainability" → the relevant sector/skills — and filter by the
exact id/name, so we no longer need substring-matching heuristics or examples.

The catalogue is read from Neo4j once and cached (``build_schema_context`` is
``lru_cache``d), so it costs a single set of queries per process. It reflects the
graph at first use; restart the process after re-ingesting to refresh it.
"""

from __future__ import annotations

from functools import lru_cache

from app.db.neo4j_client import run_query

_STATIC_SCHEMA = """\
GRAPH SCHEMA (Neo4j)

Node labels and properties:
  (:Sector     {id, name, economy, description})
  (:SkillTrack {id, name, sector_id, description})
  (:Skill      {id, name, difficulty, economy, transferability, sdfe_priority, track_ids})
  (:JobRole    {id, name, sector_id, seniority, economy})
  (:Course     {id, name, provider, duration_hours, skill_ids, difficulty, sfc_funded})

Relationships (direction matters):
  (:Sector)-[:HAS]->(:SkillTrack)
  (:SkillTrack)-[:CONTAINS]->(:Skill)
  (:Skill)-[:REQUIRED_BY]->(:JobRole)          // skill is required by a role
  (:Skill)-[:PREREQUISITE_OF]->(:Skill)        // source must be learned before target
  (:Course)-[:TEACHES]->(:Skill)

How to build the query:
  - A full catalogue of every node currently in the graph is provided below,
    grouped by label with its key properties.
  - SEMANTICALLY map the user's wording to the exact node(s) using that
    catalogue. e.g. if the user says "AI Engineer", find the matching JobRole
    ("AI / Machine Learning Engineer") and filter by its exact id or name; if
    they mention a topic like "sustainability", pick the matching skills/sector.
  - Prefer filtering on the exact `id` (stable) or exact `name` you found in the
    catalogue over guessing substrings.
  - Connect nodes by traversing the relationships above; do not rely on the
    id-array properties (track_ids, skill_ids) — use CONTAINS / TEACHES edges.
  - "Transferable [X]-economy skills to [Y]" means: rank Skills whose economy = X
    by their transferability (High > Medium > Low). Cross-economy REQUIRED_BY
    edges are rare, so do not require them.
  - PREREQUISITE_OF is transitive via *: (p:Skill)-[:PREREQUISITE_OF*1..]->(s).
"""

# Per-label: which properties to render in the catalogue, in display order.
# id-array properties are intentionally omitted (query via relationships instead).
_CATALOGUE_SPEC: list[tuple[str, list[str]]] = [
    ("Sector", ["id", "name", "economy", "description"]),
    ("SkillTrack", ["id", "name", "sector_id", "description"]),
    ("Skill", ["id", "name", "difficulty", "economy", "transferability", "sdfe_priority"]),
    ("JobRole", ["id", "name", "seniority", "economy", "sector_id"]),
    ("Course", ["id", "name", "provider", "duration_hours", "difficulty", "sfc_funded"]),
]


def _format_node(node: dict, props: list[str]) -> str:
    parts = [f"{p}={node[p]}" for p in props if node.get(p) is not None]
    return "  - " + " | ".join(parts)


def _catalogue() -> str:
    """Render every node in the graph, grouped by label, from live queries."""
    blocks: list[str] = []
    for label, props in _CATALOGUE_SPEC:
        rows = run_query(f"MATCH (n:{label}) RETURN n ORDER BY n.id")
        nodes = [row["n"] for row in rows]
        header = (
            f"{label} — {len(nodes)} nodes; each has: {', '.join(props)}"
        )
        lines = [header] + [_format_node(n, props) for n in nodes]
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


@lru_cache
def build_schema_context() -> str:
    """Return the full prompt context: schema + the complete node catalogue."""
    return (
        f"{_STATIC_SCHEMA}\n"
        "NODE CATALOGUE (every node currently in the graph):\n\n"
        f"{_catalogue()}"
    )
