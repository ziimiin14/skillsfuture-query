"""Request/response DTOs for the FastAPI layer.

These shape the public JSON contract and drive the auto-generated OpenAPI docs.
Service functions return plain dicts; routes validate/serialise through these.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


# --------------------------------------------------------------------------- #
# Shared / entity models
# --------------------------------------------------------------------------- #
class RoleOut(BaseModel):
    id: str
    name: str
    sector_id: str | None = None
    seniority: str | None = None
    economy: str | None = None


# --------------------------------------------------------------------------- #
# Learning path (Part B.1)
# --------------------------------------------------------------------------- #
class LearningPathRequest(BaseModel):
    current_skill_ids: list[str] = Field(
        default_factory=list,
        description="Skill ids the learner already has, e.g. ['SKL-02'].",
        examples=[["SKL-02", "SKL-51", "SKL-20"]],
    )
    target_role_id: str = Field(examples=["ROL-01"])


class LearningPathStep(BaseModel):
    position: int
    skill_id: str
    skill_name: str
    difficulty: str | None = None
    reason: str = Field(description="'required' (role demands it) or 'prerequisite'.")


class LearningPathResponse(BaseModel):
    target_role: RoleOut
    already_qualified: bool
    steps: list[LearningPathStep]
    path_skill_ids: list[str]


# --------------------------------------------------------------------------- #
# Gap analysis (Part B.2)
# --------------------------------------------------------------------------- #
class GapAnalysisRequest(BaseModel):
    current_skill_ids: list[str] = Field(
        default_factory=list, examples=[["SKL-02", "SKL-03", "SKL-27", "SKL-29"]]
    )
    target_role_id: str = Field(examples=["ROL-16"])


class CourseOut(BaseModel):
    course_id: str
    name: str
    provider: str | None = None
    duration_hours: int | None = None
    sfc_funded: bool | None = None


class GapItem(BaseModel):
    skill_id: str
    skill_name: str
    difficulty: str | None = None
    sdfe_priority: bool
    importance: str | None = None
    unlocks: int
    priority_score: float
    priority: str
    recommended_courses: list[CourseOut]


class GapAnalysisResponse(BaseModel):
    target_role: RoleOut
    required_count: int
    acquired_count: int
    gap_count: int
    gaps: list[GapItem]


# --------------------------------------------------------------------------- #
# Natural language query (Part C)
# --------------------------------------------------------------------------- #
class NLQueryRequest(BaseModel):
    question: str = Field(
        description="A plain-English question about skills, roles, or pathways.",
        examples=["I know Python and SQL. What is the fastest path to becoming an AI Engineer?"],
    )


class NLQueryResponse(BaseModel):
    question: str
    cypher: str | None = Field(
        default=None, description="The Cypher query the LLM generated and ran."
    )
    answer: str = Field(description="Natural-language answer, grounded in the results.")
    data: list[dict] = Field(
        default_factory=list, description="Rows the generated query returned."
    )
    error: str | None = Field(
        default=None, description="Set if the query could not be generated/executed."
    )
