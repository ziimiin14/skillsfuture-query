"""Ingest the SkillsFuture JSON dataset into Neo4j.

The loader is **idempotent**: every node and relationship is created with
``MERGE`` keyed on ``id`` (or an id pair), so re-running the pipeline updates
properties in place rather than duplicating data.

Two relationship families are *not* present in the JSON ``edges`` block and are
instead derived from node properties (documented in dataset_README.md):

* ``(SkillTrack)-[:CONTAINS]->(Skill)`` from ``skills[].track_ids``
* ``(Course)-[:TEACHES]->(Skill)``     from ``courses[].skill_ids``

Known dataset gap: ``skill_required_by_role`` edges are documented to carry an
``importance`` (Core/Supporting) field, but the provided JSON omits it. We load
whatever ``importance`` value is present and default to ``None`` otherwise so
downstream ranking can degrade gracefully.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.db import schema
from app.db.neo4j_client import run_query

# Expected counts from dataset_README.md — used for post-ingest verification.
EXPECTED_COUNTS = {
    "Sector": 8,
    "SkillTrack": 12,
    "Skill": 52,
    "JobRole": 18,
    "Course": 30,
    "HAS": 12,
    "CONTAINS": 66,  # derived from track_ids (sum of len(track_ids))
    "REQUIRED_BY": 74,
    "PREREQUISITE_OF": 30,
    "TEACHES": 55,  # derived from skill_ids (sum of len(skill_ids))
}


def load_dataset(path: Path | None = None) -> dict[str, Any]:
    """Read and parse the dataset JSON."""
    path = path or get_settings().dataset_path
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# --------------------------------------------------------------------------- #
# Node ingestion
# --------------------------------------------------------------------------- #
def _ingest_nodes(label: str, rows: list[dict[str, Any]]) -> None:
    """MERGE a batch of nodes of one label, setting all provided properties.

    ``id`` is the merge key; every other field is written via ``SET``. This uses
    APOC-free plain Cypher and passes the whole batch as a single parameter for
    one round-trip.
    """
    run_query(
        f"""
        UNWIND $rows AS row
        MERGE (n:{label} {{id: row.id}})
        SET n += row
        """,
        {"rows": rows},
    )


def _ingest_all_nodes(data: dict[str, Any]) -> None:
    _ingest_nodes("Sector", data["sectors"])
    _ingest_nodes("SkillTrack", data["skill_tracks"])
    _ingest_nodes("Skill", data["skills"])
    _ingest_nodes("JobRole", data["job_roles"])
    _ingest_nodes("Course", data["courses"])


# --------------------------------------------------------------------------- #
# Relationship ingestion
# --------------------------------------------------------------------------- #
def _ingest_sector_has_track(data: dict[str, Any]) -> None:
    edges = data["edges"]["sector_has_track"]
    run_query(
        f"""
        UNWIND $edges AS e
        MATCH (s:Sector {{id: e.source}})
        MATCH (t:SkillTrack {{id: e.target}})
        MERGE (s)-[:{schema.REL_HAS}]->(t)
        """,
        {"edges": edges},
    )


def _ingest_track_contains_skill(data: dict[str, Any]) -> None:
    """Derived from ``skills[].track_ids``."""
    pairs = [
        {"track_id": track_id, "skill_id": skill["id"]}
        for skill in data["skills"]
        for track_id in skill.get("track_ids", [])
    ]
    run_query(
        f"""
        UNWIND $pairs AS p
        MATCH (t:SkillTrack {{id: p.track_id}})
        MATCH (s:Skill {{id: p.skill_id}})
        MERGE (t)-[:{schema.REL_CONTAINS}]->(s)
        """,
        {"pairs": pairs},
    )


def _ingest_skill_required_by_role(data: dict[str, Any]) -> None:
    edges = [
        {
            "source": e["source"],
            "target": e["target"],
            # importance is documented but absent in the provided JSON.
            "importance": e.get("importance"),
        }
        for e in data["edges"]["skill_required_by_role"]
    ]
    run_query(
        f"""
        UNWIND $edges AS e
        MATCH (s:Skill {{id: e.source}})
        MATCH (r:JobRole {{id: e.target}})
        MERGE (s)-[rel:{schema.REL_REQUIRED_BY}]->(r)
        SET rel.importance = e.importance
        """,
        {"edges": edges},
    )


def _ingest_skill_prerequisite_of(data: dict[str, Any]) -> None:
    edges = data["edges"]["skill_prerequisite_of"]
    run_query(
        f"""
        UNWIND $edges AS e
        MATCH (a:Skill {{id: e.source}})
        MATCH (b:Skill {{id: e.target}})
        MERGE (a)-[rel:{schema.REL_PREREQUISITE_OF}]->(b)
        SET rel.note = e.note
        """,
        {"edges": edges},
    )


def _ingest_course_teaches_skill(data: dict[str, Any]) -> None:
    """Derived from ``courses[].skill_ids``."""
    pairs = [
        {"course_id": course["id"], "skill_id": skill_id}
        for course in data["courses"]
        for skill_id in course.get("skill_ids", [])
    ]
    run_query(
        f"""
        UNWIND $pairs AS p
        MATCH (c:Course {{id: p.course_id}})
        MATCH (s:Skill {{id: p.skill_id}})
        MERGE (c)-[:{schema.REL_TEACHES}]->(s)
        """,
        {"pairs": pairs},
    )


def _ingest_all_relationships(data: dict[str, Any]) -> None:
    _ingest_sector_has_track(data)
    _ingest_track_contains_skill(data)
    _ingest_skill_required_by_role(data)
    _ingest_skill_prerequisite_of(data)
    _ingest_course_teaches_skill(data)


# --------------------------------------------------------------------------- #
# Verification
# --------------------------------------------------------------------------- #
def count_graph() -> dict[str, int]:
    """Return counts of every node label and relationship type."""
    counts: dict[str, int] = {}
    for label in schema.NODE_LABELS:
        rows = run_query(f"MATCH (n:{label}) RETURN count(n) AS c")
        counts[label] = rows[0]["c"]
    for rel in (
        schema.REL_HAS,
        schema.REL_CONTAINS,
        schema.REL_REQUIRED_BY,
        schema.REL_PREREQUISITE_OF,
        schema.REL_TEACHES,
    ):
        rows = run_query(f"MATCH ()-[r:{rel}]->() RETURN count(r) AS c")
        counts[rel] = rows[0]["c"]
    return counts


def ingest(path: Path | None = None, reset: bool = False) -> dict[str, int]:
    """Run the full ingestion pipeline and return final graph counts.

    Args:
        path: dataset JSON path (defaults to configured dataset).
        reset: when True, wipe the graph before loading.
    """
    data = load_dataset(path)
    if reset:
        schema.drop_all()
    schema.create_constraints()
    _ingest_all_nodes(data)
    _ingest_all_relationships(data)
    return count_graph()
