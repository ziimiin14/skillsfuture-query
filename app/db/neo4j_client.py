"""Thin wrapper around the official Neo4j Python driver.

Provides a process-wide driver singleton plus small helpers for running
read/write queries. The driver is thread-safe and manages its own connection
pool, so a single instance is shared across the FastAPI app.
"""

from __future__ import annotations

from typing import Any

from neo4j import Driver, GraphDatabase

from app.config import Settings, get_settings

_driver: Driver | None = None


def get_driver(settings: Settings | None = None) -> Driver:
    """Return the shared Neo4j driver, creating it on first use."""
    global _driver
    if _driver is None:
        settings = settings or get_settings()
        _driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(
                settings.neo4j_username,
                settings.neo4j_password.get_secret_value(),
            ),
            # Suppress "property key does not exist" notifications: the optional
            # REQUIRED_BY.importance property is absent in the provided dataset,
            # and reading it defensively is intentional, not a mistake.
            notifications_disabled_classifications=["UNRECOGNIZED"],
        )
    return _driver


def close_driver() -> None:
    """Close the shared driver (call on application shutdown)."""
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None


def verify_connectivity(settings: Settings | None = None) -> None:
    """Raise if the database cannot be reached / authenticated."""
    get_driver(settings).verify_connectivity()


def run_query(
    cypher: str,
    parameters: dict[str, Any] | None = None,
    settings: Settings | None = None,
) -> list[dict[str, Any]]:
    """Execute a Cypher query and return rows as plain dicts."""
    settings = settings or get_settings()
    driver = get_driver(settings)
    records, _, _ = driver.execute_query(
        cypher,
        parameters_=parameters or {},
        database_=settings.neo4j_database,
    )
    return [record.data() for record in records]


def run_read_query(
    cypher: str,
    parameters: dict[str, Any] | None = None,
    settings: Settings | None = None,
) -> list[dict[str, Any]]:
    """Execute a query inside a **read transaction**.

    Used for LLM-generated Cypher (Part C): a read transaction is the database's
    own guarantee that no writes can occur — any write clause raises an error
    server-side — layered on top of the static keyword guard in
    ``app.llm.cypher_guard``.
    """
    settings = settings or get_settings()
    driver = get_driver(settings)
    with driver.session(database=settings.neo4j_database) as session:
        return session.execute_read(
            lambda tx: [record.data() for record in tx.run(cypher, parameters or {})]
        )
