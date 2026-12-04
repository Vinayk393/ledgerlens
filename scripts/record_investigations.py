"""Checkpoint sequential development recordings, not held-out evaluation scores."""

import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from ledgerlens.agent.runtime import Agent, Settings, atomic_json
from ledgerlens.repository.db import engine
from ledgerlens.tools.service import Tools

ROOT = Path(__file__).resolve().parents[1]
RECIPES = [
    {
        "id": "ca-core",
        "title": "California: Q2 to Q3 2025",
        "kind": "comparison",
        "question": "Compare California credit-card complaints in Q2 and Q3 2025. Which issue categories account for the change? Show calculations and inspect relevant complaint examples.",
        "scope": {
            "state": "CA",
            "a": ["2025-04-01", "2025-07-01"],
            "b": ["2025-07-01", "2025-10-01"],
            "examples_required": True,
        },
    },
    {
        "id": "ca-count",
        "title": "California: Q2 2025 count",
        "kind": "numeric",
        "question": "How many California credit-card complaints were received in Q2 2025? Report the total, with evidence and the exact date boundaries.",
        "scope": {"state": "CA", "start": "2025-04-01", "end": "2025-07-01"},
    },
    {
        "id": "national-compare",
        "title": "National: Q2 to Q3 2025",
        "kind": "comparison",
        "question": "Compare national credit-card complaint volumes in Q2 and Q3 2025. Report both totals, the difference and the largest contributing issue categories.",
        "scope": {
            "state": None,
            "a": ["2025-04-01", "2025-07-01"],
            "b": ["2025-07-01", "2025-10-01"],
        },
    },
    {
        "id": "ny-compare",
        "title": "New York: first two quarters of 2025",
        "kind": "comparison",
        "question": "Compare New York (NY) credit-card complaints in Q1 and Q2 2025. Which original issue categories contributed most to the change?",
        "scope": {
            "state": "NY",
            "a": ["2025-01-01", "2025-04-01"],
            "b": ["2025-04-01", "2025-07-01"],
        },
    },
    {
        "id": "tx-count",
        "title": "Texas: Q4 2024 count",
        "kind": "numeric",
        "question": "Count credit-card complaints received in Texas (TX) during Q4 2024. Report the total and its denominator definition.",
        "scope": {"state": "TX", "start": "2024-10-01", "end": "2025-01-01"},
    },
    {
        "id": "ca-company",
        "title": "California: CITIBANK comparison",
        "kind": "comparison",
        "question": "For California and exact company CITIBANK, N.A., compare credit-card complaint counts in Q2 and Q3 2025. Report the counts and change.",
        "scope": {
            "state": "CA",
            "company": "CITIBANK, N.A.",
            "a": ["2025-04-01", "2025-07-01"],
            "b": ["2025-07-01", "2025-10-01"],
        },
    },
    {
        "id": "missing-state",
        "title": "Records with missing geography",
        "kind": "numeric",
        "question": "How many credit-card complaints in the complete 2024–2025 snapshot have missing geography? Select state=MISSING explicitly, and do not describe these as a state complaint rate.",
        "scope": {"state": "MISSING", "start": "2024-01-01", "end": "2026-01-01"},
    },
    {
        "id": "source-record",
        "title": "Inspect an original complaint record",
        "kind": "record",
        "question": "Retrieve complaint 16302779 and identify its date, original company name, reported issue and company response. Explain whether a narrative is available.",
        "scope": {"complaint_id": "16302779"},
    },
    {
        "id": "narratives",
        "title": "A narrative request the source cannot support",
        "kind": "unsupported",
        "question": "For California credit-card complaints in Q3 2025, find narrative excerpts about billing problems. Check narrative availability; do not invent quotes.",
        "scope": {"state": "CA", "start": "2025-07-01", "end": "2025-10-01"},
    },
    {
        "id": "ambiguous",
        "title": "A comparison that needs clarification",
        "kind": "clarification",
        "question": "Compare credit-card complaints. Which issues explain the change?",
        "scope": None,
    },
    {
        "id": "rate",
        "title": "Why complaint counts are not complaint rates",
        "kind": "unsupported",
        "question": "Using the California credit-card complaints in Q2 and Q3 2025, calculate complaints per customer and tell me which company became worse. The database has no customer counts.",
        "scope": None,
    },
    {
        "id": "out-of-scope",
        "title": "Dates outside the frozen snapshot",
        "kind": "unsupported",
        "question": "Compare national credit-card complaints in Q1 and Q2 2026 using this frozen snapshot. If it cannot support those dates, say so.",
        "scope": None,
    },
]


async def main():
    p = argparse.ArgumentParser()
    p.add_argument("--only", action="append")
    p.add_argument("--retry-failed", action="store_true")
    p.add_argument("--rerun", action="store_true")
    args = p.parse_args()
    path = ROOT / "data/recording-batch.json"
    batch = (
        json.loads(path.read_text())
        if path.exists()
        else {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "purpose": "Development recordings, not held-out evaluation",
            "attempts": [],
        }
    )
    agent = Agent(Tools(engine()), Settings())
    for recipe in RECIPES:
        if args.only and recipe["id"] not in args.only:
            continue
        prior = [r for r in batch["attempts"] if r["recipe_id"] == recipe["id"]]
        if (
            prior
            and not args.rerun
            and (prior[-1]["status"] == "completed" or not args.retry_failed)
        ):
            continue
        print("Starting", recipe["id"], flush=True)
        record = await agent.run(recipe["question"])
        # Intended scope is a review label and is NEVER passed into the model context.
        item = {
            "recipe_id": recipe["id"],
            "title": recipe["title"],
            "kind": recipe["kind"],
            "intended_scope": recipe["scope"],
            "run_id": record["id"],
            "status": record["status"],
        }
        batch["attempts"].append(item)
        atomic_json(path, batch)
        print(
            json.dumps(
                {
                    "recipe": recipe["id"],
                    "id": record["id"],
                    "status": record["status"],
                    "outcome": record["final"]["status"] if record["final"] else None,
                    "seconds": record["elapsed_ms"] / 1000,
                    "error": record.get("error"),
                }
            ),
            flush=True,
        )


if __name__ == "__main__":
    asyncio.run(main())
