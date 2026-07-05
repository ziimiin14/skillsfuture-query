"""Graph schema definition: node labels, relationship types, and constraints.

Schema overview
---------------
Node labels     : Sector, SkillTrack, Skill, JobRole, Course
Relationships   :
    (Sector)     -[:HAS]->            (SkillTrack)
    (SkillTrack) -[:CONTAINS]->       (Skill)
    (Skill)      -[:REQUIRED_BY]->    (JobRole)     {importance}
    (Skill)      -[:PREREQUISITE_OF]->(Skill)       {note}
    (Course)     -[:TEACHES]->        (Skill)

Every node carries a unique ``id`` (e.g. ``SKL-01``). Uniqueness constraints
also create the backing index used for fast MERGE / lookup during ingestion.
"""

from __future__ import annotations

from app.db.neo4j_client import run_query

NODE_LABELS = ["Sector", "SkillTrack", "Skill", "JobRole", "Course"]

# Relationship type constants (kept in one place to avoid typos in Cypher).
REL_HAS = "HAS"
REL_CONTAINS = "CONTAINS"
REL_REQUIRED_BY = "REQUIRED_BY"
REL_PREREQUISITE_OF = "PREREQUISITE_OF"
REL_TEACHES = "TEACHES"


def create_constraints() -> None:
    """Create id-uniqueness constraints for every node label (idempotent)."""
    for label in NODE_LABELS:
        run_query(
            f"CREATE CONSTRAINT {label.lower()}_id_unique IF NOT EXISTS "
            f"FOR (n:{label}) REQUIRE n.id IS UNIQUE"
        )


def drop_all() -> None:
    """Delete every node and relationship. Used by ``--reset`` ingestion."""
    run_query("MATCH (n) DETACH DELETE n")
