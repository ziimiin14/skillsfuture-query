"""Text-to-Cypher NL query pipeline (Part C).

    question
      │  (1) LLM + graph schema  ->  Cypher
      ▼
    generated Cypher
      │  (2) static read-only guard, then execute in a READ transaction
      ▼
    query results (rows)
      │  (3) LLM formats a grounded natural-language answer
      ▼
    answer

The LLM authors and phrases; the graph computes. Because the answer is built
only from rows the query actually returned, it stays grounded in the data.
Safety is enforced twice: a keyword guard (``cypher_guard``) and a Neo4j read
transaction (``run_read_query``).

If execution fails (e.g. the LLM produced invalid Cypher), the real client gets
one self-correction attempt with the error fed back.
"""

from __future__ import annotations

from typing import Any

from app.db.neo4j_client import run_read_query
from app.llm.client import GeminiClient, get_llm_client
from app.llm.cypher_guard import CypherSafetyError, validate_read_only
from app.llm.schema_context import build_schema_context

MAX_ATTEMPTS = 2  # initial try + one self-correction with the DB error fed back


def _try_cypher(
    cypher_raw: str | None,
) -> tuple[list[dict[str, Any]] | None, str | None, str | None]:
    """Validate + execute one candidate query.

    Returns (rows, safe_cypher, error). Exactly one of rows/error is set.
    """
    if not cypher_raw:
        return None, None, "No query was generated for this question."
    try:
        safe = validate_read_only(cypher_raw)
    except CypherSafetyError as exc:
        return None, cypher_raw, f"Rejected unsafe query: {exc}"
    try:
        return run_read_query(safe), safe, None
    except Exception as exc:  # noqa: BLE001 - surface DB error for self-correction
        return None, safe, f"Query execution failed: {exc}"


def answer_question(question: str, client: GeminiClient | None = None) -> dict[str, Any]:
    """Run the full NL -> Cypher -> execute -> NL pipeline."""
    client = client or get_llm_client()
    schema = build_schema_context()

    rows: list[dict[str, Any]] | None = None
    cypher: str | None = None
    error: str | None = None
    feedback: str | None = None

    for _ in range(MAX_ATTEMPTS):
        cypher_raw = client.generate_cypher(question, schema, feedback)
        rows, cypher, error = _try_cypher(cypher_raw)
        if error is None:
            break
        # Feed the failure back so the LLM can self-correct on the next attempt.
        feedback = f"Previous query:\n{cypher}\nError:\n{error}"

    if error is not None:
        return {
            "question": question,
            "cypher": cypher,
            "data": [],
            "answer": (
                "Sorry, I couldn't answer that from the graph. "
                "Try asking about the skills a role needs, a learning path to a "
                "role, transferable skills between economies, or courses for a skill."
            ),
            "error": error,
        }

    answer = client.summarize(question, cypher, rows) or "(no summary produced)"
    return {
        "question": question,
        "cypher": cypher,
        "data": rows,
        "answer": answer.strip(),
        "error": None,
    }
