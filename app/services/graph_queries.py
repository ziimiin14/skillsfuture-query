"""Reusable read queries against the skill graph.

These are thin, well-named wrappers over Cypher that the higher-level services
(learning path, gap analysis) and the entity-browse endpoints compose. Keeping
Cypher here (rather than scattered across services) makes the graph access
surface easy to review and test.
"""

from __future__ import annotations

from typing import Any

from app.db.neo4j_client import run_query

# Difficulty ordering used for sequencing / tie-breaking.
DIFFICULTY_ORDER = {"Foundation": 0, "Intermediate": 1, "Advanced": 2}


# --------------------------------------------------------------------------- #
# Entity lookups
# --------------------------------------------------------------------------- #
def get_skill(skill_id: str) -> dict[str, Any] | None:
    rows = run_query("MATCH (s:Skill {id: $id}) RETURN s", {"id": skill_id})
    return rows[0]["s"] if rows else None


def get_role(role_id: str) -> dict[str, Any] | None:
    rows = run_query("MATCH (r:JobRole {id: $id}) RETURN r", {"id": role_id})
    return rows[0]["r"] if rows else None


def list_skills() -> list[dict[str, Any]]:
    rows = run_query("MATCH (s:Skill) RETURN s ORDER BY s.id")
    return [row["s"] for row in rows]


def find_role_by_name(name: str) -> dict[str, Any] | None:
    """Case-insensitive substring match on role name (best single match)."""
    rows = run_query(
        """
        MATCH (r:JobRole)
        WHERE toLower(r.name) CONTAINS toLower($name)
        RETURN r ORDER BY size(r.name) LIMIT 1
        """,
        {"name": name},
    )
    return rows[0]["r"] if rows else None


def find_skills_by_names(names: list[str]) -> list[dict[str, Any]]:
    """Resolve a list of free-text skill names to skill nodes (best match each)."""
    resolved: list[dict[str, Any]] = []
    seen: set[str] = set()
    for name in names:
        rows = run_query(
            """
            MATCH (s:Skill)
            WHERE toLower(s.name) CONTAINS toLower($name)
            RETURN s ORDER BY size(s.name) LIMIT 1
            """,
            {"name": name.strip()},
        )
        if rows and rows[0]["s"]["id"] not in seen:
            resolved.append(rows[0]["s"])
            seen.add(rows[0]["s"]["id"])
    return resolved


# --------------------------------------------------------------------------- #
# Relationship queries
# --------------------------------------------------------------------------- #
def get_required_skills(role_id: str) -> list[dict[str, Any]]:
    """Skills required by a role, each with the REQUIRED_BY ``importance``."""
    rows = run_query(
        """
        MATCH (s:Skill)-[rel:REQUIRED_BY]->(r:JobRole {id: $id})
        RETURN s AS skill, rel.importance AS importance
        ORDER BY s.id
        """,
        {"id": role_id},
    )
    return [{**row["skill"], "importance": row["importance"]} for row in rows]


def get_prerequisite_edges_within(skill_ids: list[str]) -> list[dict[str, str]]:
    """PREREQUISITE_OF edges whose both endpoints are in ``skill_ids``."""
    rows = run_query(
        """
        MATCH (a:Skill)-[:PREREQUISITE_OF]->(b:Skill)
        WHERE a.id IN $ids AND b.id IN $ids
        RETURN a.id AS source, b.id AS target
        """,
        {"ids": skill_ids},
    )
    return [{"source": r["source"], "target": r["target"]} for r in rows]


def get_all_prerequisites(skill_ids: list[str]) -> list[dict[str, Any]]:
    """All transitive prerequisites (ancestors) of the given target skills."""
    rows = run_query(
        """
        MATCH (p:Skill)-[:PREREQUISITE_OF*1..]->(t:Skill)
        WHERE t.id IN $ids
        RETURN DISTINCT p AS skill
        """,
        {"ids": skill_ids},
    )
    return [row["skill"] for row in rows]


def get_courses_for_skill(skill_id: str) -> list[dict[str, Any]]:
    """Courses that teach a given skill, shortest first."""
    rows = run_query(
        """
        MATCH (c:Course)-[:TEACHES]->(s:Skill {id: $id})
        RETURN c ORDER BY c.duration_hours
        """,
        {"id": skill_id},
    )
    return [row["c"] for row in rows]


def get_skills_by_economy(economy: str) -> list[dict[str, Any]]:
    rows = run_query(
        "MATCH (s:Skill {economy: $economy}) RETURN s ORDER BY s.id",
        {"economy": economy},
    )
    return [row["s"] for row in rows]


def roles_requiring_skill_in_economy(skill_id: str, economy: str) -> list[str]:
    """Names of roles in ``economy`` that require the given skill."""
    rows = run_query(
        """
        MATCH (s:Skill {id: $id})-[:REQUIRED_BY]->(r:JobRole {economy: $economy})
        RETURN r.name AS name ORDER BY r.name
        """,
        {"id": skill_id, "economy": economy},
    )
    return [r["name"] for r in rows]


def list_economies() -> list[str]:
    rows = run_query(
        "MATCH (s:Skill) WHERE s.economy IS NOT NULL "
        "RETURN DISTINCT s.economy AS economy ORDER BY economy"
    )
    return [r["economy"] for r in rows]
