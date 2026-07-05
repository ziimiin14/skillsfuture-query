"""Safety guard for LLM-generated Cypher (Part C).

The NL pipeline lets an LLM author Cypher, so we must ensure that Cypher can only
*read*. Two independent layers enforce this:

1. This static check — strips code fences, rejects multiple statements, and
   denies any write / schema / procedure keyword.
2. Execution inside a Neo4j **read transaction** (``run_read_query``), which the
   server enforces regardless of what slips past the static check.

Defense in depth: either layer alone would block a write; both must pass.
"""

from __future__ import annotations

import re

# Whole-word, case-insensitive. Covers writes, schema changes, and procedure
# calls (our read queries never need CALL / APOC / LOAD CSV).
_FORBIDDEN = re.compile(
    r"\b(CREATE|MERGE|DELETE|DETACH|SET|REMOVE|DROP|FOREACH|CALL|LOAD\s+CSV|"
    r"USING\s+PERIODIC\s+COMMIT|GRANT|REVOKE|START\s+DATABASE|STOP\s+DATABASE)\b",
    re.IGNORECASE,
)

_FENCE = re.compile(r"^```(?:cypher|sql)?\s*|\s*```$", re.IGNORECASE | re.MULTILINE)


class CypherSafetyError(ValueError):
    """Raised when generated Cypher is not a safe, single read statement."""


def clean_cypher(raw: str) -> str:
    """Strip markdown fences / surrounding whitespace from an LLM response."""
    text = _FENCE.sub("", raw).strip()
    # Drop a single trailing semicolon (a lone statement terminator is fine).
    if text.endswith(";"):
        text = text[:-1].strip()
    return text


def validate_read_only(cypher: str) -> str:
    """Return cleaned Cypher if it is a single read statement, else raise."""
    cleaned = clean_cypher(cypher)
    if not cleaned:
        raise CypherSafetyError("Empty query.")
    # Reject multiple statements (a second statement after a semicolon).
    if ";" in cleaned:
        raise CypherSafetyError("Multiple statements are not allowed.")
    match = _FORBIDDEN.search(cleaned)
    if match:
        raise CypherSafetyError(f"Forbidden keyword in query: {match.group(0).upper()}")
    return cleaned
