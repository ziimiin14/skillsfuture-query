"""Gemini LLM client for the text-to-Cypher pipeline (Part C).

Wraps Google's Gemini Developer API (``google-genai``) with two calls the
pipeline needs:

  generate_cypher(question, schema_context, feedback) -> str | None
  summarize(question, cypher, rows)                    -> str | None

Both return ``None`` on any failure so the pipeline can degrade gracefully
(surface an error / retry) rather than crash. The client is lazily initialised,
so importing this module never requires credentials.
"""

from __future__ import annotations

import json
from typing import Any

from app.config import Settings, get_settings

CYPHER_SYSTEM = """You translate a user's question into ONE read-only Neo4j Cypher \
query against the provided graph schema and node catalogue.

Rules:
- Output ONLY JSON: {"cypher": "<query>"}.
- The query MUST be read-only: no CREATE, MERGE, DELETE, SET, REMOVE, CALL, etc.
- Use exactly the labels, relationships, and property names in the schema.
- Resolve the user's wording to real nodes using the node catalogue in the
  context, then filter by the exact id or name you find there.
- RETURN human-readable fields (names, not just ids) and add a sensible LIMIT.
- If the question cannot be answered from this schema, return {"cypher": null}."""

SUMMARY_SYSTEM = """You are a career-guidance assistant. Answer the user's question \
in clear, friendly prose using ONLY the provided query results (JSON). Do not \
invent skills, roles, or courses that are not in the results. If the results are \
empty, say you couldn't find a match."""


class GeminiClient:
    """Gemini Developer API client (lazy-initialised)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = None

    def _get_client(self):
        if self._client is None:
            from google import genai

            self._client = genai.Client(
                api_key=self._settings.gemini_api_key.get_secret_value()
            )
        return self._client

    def _generate(self, system: str, user: str, json_mode: bool) -> str | None:
        from google.genai import types

        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=0.0,
            response_mime_type="application/json" if json_mode else "text/plain",
        )
        try:
            resp = self._get_client().models.generate_content(
                model=self._settings.gemini_model, contents=user, config=config
            )
            return resp.text
        except Exception:  # noqa: BLE001 - caller degrades gracefully
            return None

    def generate_cypher(
        self, question: str, schema_context: str, feedback: str | None = None
    ) -> str | None:
        user = f"{schema_context}\n\nQuestion: {question}"
        if feedback:
            user += (
                f"\n\nYour previous query failed. Fix it.\n{feedback}\n"
                "Return corrected JSON."
            )
        raw = self._generate(CYPHER_SYSTEM, user, json_mode=True)
        if not raw:
            return None
        try:
            return json.loads(raw).get("cypher")
        except (json.JSONDecodeError, AttributeError):
            return None

    def summarize(
        self, question: str, cypher: str, rows: list[dict[str, Any]]
    ) -> str | None:
        user = (
            f"Question: {question}\n\n"
            f"Query results (JSON):\n{json.dumps(rows, default=str)}"
        )
        return self._generate(SUMMARY_SYSTEM, user, json_mode=False)


def get_llm_client(settings: Settings | None = None) -> GeminiClient:
    """Return a Gemini client built from settings."""
    return GeminiClient(settings or get_settings())
