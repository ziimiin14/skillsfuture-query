"""Gap analysis (Part B.2).

Given a learner's acquired skills and a target role, return the missing skills
("gaps") ranked by priority, each annotated with recommended courses.

Priority model
---------------
A gap's priority score rewards skills that unblock the most progress and matter
most for the role:

* ``+3`` if the skill is an SDFE priority skill (``sdfe_priority``).
* ``+2`` if the role marks it ``Core`` importance (``+0`` for Supporting/None —
  the provided dataset omits importance, so this term is usually neutral).
* ``+1`` per *other gap* that this skill is a prerequisite of (an "unlock":
  learning it first clears the way for more of the remaining gaps).
* A small foundational bonus (Foundation ``+1`` … Advanced ``+0``) so quick,
  early wins float up when scores otherwise tie.

Scores map to High/Medium/Low bands for a readable, ranked output.
"""

from __future__ import annotations

from typing import Any

from app.services import graph_queries as gq
from app.services.learning_path import RoleNotFoundError

_FOUNDATION_BONUS = {"Foundation": 1, "Intermediate": 0, "Advanced": 0}


def _priority_band(score: float) -> str:
    if score >= 5:
        return "High"
    if score >= 3:
        return "Medium"
    return "Low"


def analyze_gaps(current_skill_ids: list[str], target_role_id: str) -> dict[str, Any]:
    """Return ranked skill gaps with course recommendations for a target role."""
    role = gq.get_role(target_role_id)
    if role is None:
        raise RoleNotFoundError(f"Role not found: {target_role_id}")

    current = set(current_skill_ids)
    required = gq.get_required_skills(target_role_id)
    required_ids = {s["id"] for s in required}

    gap_skills = [s for s in required if s["id"] not in current]
    gap_ids = {s["id"] for s in gap_skills}

    # Count, for each gap, how many *other gaps* it is a prerequisite of.
    prereq_edges = gq.get_prerequisite_edges_within(list(gap_ids))
    unlock_count: dict[str, int] = {sid: 0 for sid in gap_ids}
    for edge in prereq_edges:
        unlock_count[edge["source"]] += 1

    gaps: list[dict[str, Any]] = []
    for skill in gap_skills:
        sid = skill["id"]
        score = 0.0
        if skill.get("sdfe_priority"):
            score += 3
        if skill.get("importance") == "Core":
            score += 2
        score += unlock_count[sid]
        score += _FOUNDATION_BONUS.get(skill.get("difficulty"), 0)

        courses = gq.get_courses_for_skill(sid)
        gaps.append(
            {
                "skill_id": sid,
                "skill_name": skill["name"],
                "difficulty": skill.get("difficulty"),
                "sdfe_priority": bool(skill.get("sdfe_priority")),
                "importance": skill.get("importance"),
                "unlocks": unlock_count[sid],
                "priority_score": round(score, 2),
                "priority": _priority_band(score),
                "recommended_courses": [
                    {
                        "course_id": c["id"],
                        "name": c["name"],
                        "provider": c.get("provider"),
                        "duration_hours": c.get("duration_hours"),
                        "sfc_funded": c.get("sfc_funded"),
                    }
                    for c in courses
                ],
            }
        )

    # Rank by score desc, then unlocks desc, then id for stability.
    gaps.sort(key=lambda g: (-g["priority_score"], -g["unlocks"], g["skill_id"]))

    return {
        "target_role": role,
        "required_count": len(required_ids),
        "acquired_count": len(required_ids & current),
        "gap_count": len(gaps),
        "gaps": gaps,
    }
