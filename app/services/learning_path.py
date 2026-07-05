"""Learning-path computation (Part B.1).

Given a learner's current skills and a target job role, compute an ordered
sequence of skills to acquire that respects prerequisite dependencies.

Algorithm
---------
1. Resolve the role's required skills; drop those the learner already has.
2. Pull in every *missing* transitive prerequisite of those target skills
   (a foundation skill may be required indirectly even if the role does not
   list it directly).
3. Topologically sort the resulting set over the ``PREREQUISITE_OF`` DAG using
   Kahn's algorithm, breaking ties by difficulty (Foundation → Advanced) then
   skill id, so earlier, more foundational skills come first.

Each returned step is tagged with why it is included (``required`` = directly
demanded by the role, ``prerequisite`` = needed to unlock a required skill).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from app.services import graph_queries as gq


class RoleNotFoundError(ValueError):
    """Raised when a target role id cannot be resolved."""


def _topological_order(
    skill_ids: list[str],
    edges: list[dict[str, str]],
    skills_by_id: dict[str, dict[str, Any]],
) -> list[str]:
    """Kahn's algorithm with a difficulty/id tie-break for stable ordering."""
    indegree: dict[str, int] = {sid: 0 for sid in skill_ids}
    adjacency: dict[str, list[str]] = defaultdict(list)
    for edge in edges:
        adjacency[edge["source"]].append(edge["target"])
        indegree[edge["target"]] += 1

    def sort_key(sid: str) -> tuple[int, str]:
        skill = skills_by_id.get(sid, {})
        diff = gq.DIFFICULTY_ORDER.get(skill.get("difficulty"), 99)
        return (diff, sid)

    # Ready set = nodes with no unmet prerequisites, popped in tie-break order.
    ready = sorted([sid for sid in skill_ids if indegree[sid] == 0], key=sort_key)
    ordered: list[str] = []
    while ready:
        current = ready.pop(0)
        ordered.append(current)
        for nxt in adjacency[current]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
        ready.sort(key=sort_key)

    # A cycle would leave nodes unvisited; append them deterministically so the
    # result is never silently truncated (the provided dataset is acyclic).
    if len(ordered) < len(skill_ids):
        remaining = sorted(set(skill_ids) - set(ordered), key=sort_key)
        ordered.extend(remaining)
    return ordered


def compute_learning_path(
    current_skill_ids: list[str], target_role_id: str
) -> dict[str, Any]:
    """Return an ordered learning path from current skills to a target role."""
    role = gq.get_role(target_role_id)
    if role is None:
        raise RoleNotFoundError(f"Role not found: {target_role_id}")

    current = set(current_skill_ids)
    required = gq.get_required_skills(target_role_id)
    required_ids = {s["id"] for s in required}

    # Directly required skills the learner is missing.
    missing_required = required_ids - current

    # Add transitive prerequisites of those missing skills (also missing ones).
    prereqs = gq.get_all_prerequisites(list(missing_required))
    prereq_ids = {p["id"] for p in prereqs} - current

    to_acquire = missing_required | prereq_ids
    if not to_acquire:
        return {
            "target_role": role,
            "already_qualified": True,
            "steps": [],
            "path_skill_ids": [],
        }

    # Fetch full skill nodes for the acquire set for ordering + labelling.
    skills_by_id = {s["id"]: s for s in gq.list_skills() if s["id"] in to_acquire}
    edges = gq.get_prerequisite_edges_within(list(to_acquire))
    ordered_ids = _topological_order(list(to_acquire), edges, skills_by_id)

    steps = []
    for position, sid in enumerate(ordered_ids, start=1):
        skill = skills_by_id[sid]
        steps.append(
            {
                "position": position,
                "skill_id": sid,
                "skill_name": skill["name"],
                "difficulty": skill.get("difficulty"),
                "reason": "required" if sid in required_ids else "prerequisite",
            }
        )

    return {
        "target_role": role,
        "already_qualified": False,
        "steps": steps,
        "path_skill_ids": ordered_ids,
    }
