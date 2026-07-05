"""API routes for graph browsing and the two required query types (Part B).

The natural-language endpoint (Part C) lives on the same router below.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.llm.pipeline import answer_question
from app.models.api import (
    GapAnalysisRequest,
    GapAnalysisResponse,
    LearningPathRequest,
    LearningPathResponse,
    NLQueryRequest,
    NLQueryResponse,
)
from app.services.gap_analysis import analyze_gaps
from app.services.learning_path import RoleNotFoundError, compute_learning_path

router = APIRouter()


# --------------------------------------------------------------------------- #
# Part B.1 — Learning path
# --------------------------------------------------------------------------- #
@router.post("/learning-path", response_model=LearningPathResponse, tags=["queries"])
def post_learning_path(req: LearningPathRequest) -> dict:
    """Compute an ordered learning path to a target role (respects prerequisites)."""
    try:
        return compute_learning_path(req.current_skill_ids, req.target_role_id)
    except RoleNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# --------------------------------------------------------------------------- #
# Part B.2 — Gap analysis
# --------------------------------------------------------------------------- #
@router.post("/gap-analysis", response_model=GapAnalysisResponse, tags=["queries"])
def post_gap_analysis(req: GapAnalysisRequest) -> dict:
    """Return prioritised skill gaps and recommended courses for a target role."""
    try:
        return analyze_gaps(req.current_skill_ids, req.target_role_id)
    except RoleNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# --------------------------------------------------------------------------- #
# Part C — Natural language query
# --------------------------------------------------------------------------- #
@router.post("/nl-query", response_model=NLQueryResponse, tags=["nl"])
def post_nl_query(req: NLQueryRequest) -> dict:
    """Answer a plain-English question via text-to-Cypher: the LLM generates a
    read-only Cypher query from the graph schema, we execute it, and the LLM
    phrases the answer from the returned rows."""
    return answer_question(req.question)
