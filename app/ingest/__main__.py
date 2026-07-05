"""CLI entry point for dataset ingestion.

Usage:
    uv run python -m app.ingest              # load / upsert into Neo4j
    uv run python -m app.ingest --reset      # wipe graph first, then load
    uv run python -m app.ingest --path other.json
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.db.neo4j_client import close_driver, verify_connectivity
from app.ingest.loader import EXPECTED_COUNTS, ingest


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest SkillsFuture dataset into Neo4j.")
    parser.add_argument("--path", type=Path, default=None, help="Path to dataset JSON.")
    parser.add_argument(
        "--reset", action="store_true", help="Delete all existing graph data first."
    )
    args = parser.parse_args()

    try:
        verify_connectivity()
    except Exception as exc:  # noqa: BLE001 - surface a friendly message
        print(f"ERROR: cannot connect to Neo4j: {exc}", file=sys.stderr)
        print("Is Neo4j running? Check NEO4J_URI / credentials in .env.", file=sys.stderr)
        return 1

    print("Ingesting dataset into Neo4j" + (" (reset)" if args.reset else "") + " ...")
    counts = ingest(path=args.path, reset=args.reset)

    print("\nGraph contents (actual vs expected):")
    all_ok = True
    for key, actual in counts.items():
        expected = EXPECTED_COUNTS.get(key)
        status = "ok" if expected is None or actual == expected else "MISMATCH"
        if status == "MISMATCH":
            all_ok = False
        print(f"  {key:<18} {actual:>4}  (expected {expected})  [{status}]")

    close_driver()
    if not all_ok:
        print("\nWARNING: some counts did not match expected values.", file=sys.stderr)
        return 2
    print("\nIngestion complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
