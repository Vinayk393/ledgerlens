"""Deliberate public field allowlist, aggregate geography shards, bounded examples."""

import gzip
import hashlib
import json

import polars as pl

from ledgerlens.ingestion.fetch import ROOT
from ledgerlens.repository.db import engine
from ledgerlens.tools.schemas import CompareArgs, Filters
from ledgerlens.tools.service import Tools


def write(path, value):
    content = json.dumps(
        value, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return {
        "bytes": len(content),
        "gzip_bytes": len(gzip.compress(content)),
        "sha256": hashlib.sha256(content).hexdigest(),
    }


def main():
    df = pl.read_parquet(ROOT / "data/processed/complaints.parquet").with_columns(
        pl.col("date_received").dt.strftime("%Y-%m").alias("month")
    )
    manifest = json.loads((ROOT / "data/processed/manifest.json").read_text())
    out = ROOT / "frontend/public/data"
    out.mkdir(parents=True, exist_ok=True)
    companies = sorted(df["company"].unique().to_list())
    issues = sorted(df["issue"].unique().to_list())
    months = sorted(df["month"].unique().to_list())
    ci = {v: i for i, v in enumerate(companies)}
    ii = {v: i for i, v in enumerate(issues)}
    mi = {v: i for i, v in enumerate(months)}
    states = sorted(v for v in df["state"].unique().to_list() if v is not None)
    index = {
        "snapshot": manifest,
        "companies": companies,
        "issues": issues,
        "months": months,
        "states": ["ALL", *states, "MISSING"],
        "shards": {},
        "evidence_selection": "Up to 2 most recent complaints per quarter and original issue, for each geography. Examples are a bounded nonrandom selection; company-filtered examples may be absent. No narratives available.",
        "public_fields": [
            "complaint_id",
            "date_received",
            "state",
            "company",
            "issue",
            "sub_issue",
            "company_response",
            "timely",
            "source_url",
        ],
        "default_filters": {
            "state": "CA",
            "company": "",
            "issue": "",
            "a": "2025-Q2",
            "b": "2025-Q3",
        },
    }
    for state in index["states"]:
        part = (
            df
            if state == "ALL"
            else df.filter(
                pl.col("state").is_null()
                if state == "MISSING"
                else pl.col("state") == state
            )
        )
        cube = (
            part.group_by("month", "company", "issue")
            .len()
            .sort("month", "company", "issue")
        )
        counts = [
            [mi[r["month"]], ci[r["company"]], ii[r["issue"]], r["len"]]
            for r in cube.to_dicts()
        ]
        examples = (
            part.with_columns(
                pl.col("date_received").dt.year().cast(pl.String).alias("year"),
                pl.col("date_received").dt.quarter().alias("quarter"),
            )
            .sort("date_received", "complaint_id", descending=True)
            .group_by("year", "quarter", "issue", maintain_order=True)
            .head(2)
            .sort("date_received", "complaint_id", descending=True)
            .select(
                "complaint_id",
                "date_received",
                "state",
                "company",
                "issue",
                "sub_issue",
                "company_response",
                "timely",
            )
            .to_dicts()
        )
        for r in examples:
            r["date_received"] = r["date_received"].isoformat()
            r["source_url"] = (
                f"https://www.consumerfinance.gov/data-research/consumer-complaints/search/detail/{r['complaint_id']}"
            )
        index["shards"][state] = write(
            out / f"shards/{state}.json",
            {
                "snapshot_id": manifest["snapshot_id"],
                "state": state,
                "rows": counts,
                "examples": examples,
                "population_count": len(part),
            },
        )
    baseline = Tools(engine()).compare_periods(
        CompareArgs(
            a=Filters(start="2025-04-01", end="2025-07-01", state="CA"),
            b=Filters(start="2025-07-01", end="2025-10-01", state="CA"),
        )
    )
    write(out / "default-comparison.json", baseline)
    write(out / "index.json", index)
    if not (out / "evaluations.json").exists():
        write(
            out / "evaluations.json",
            {
                "status": "not_run",
                "results": [],
                "reason": "No reviewed real-model evaluation results have been published. Software fixture tests are not model accuracy measurements.",
            },
        )
    if not (out / "investigations.json").exists():
        write(
            out / "investigations.json",
            {
                "status": "not_recorded",
                "runs": [],
                "reason": "No validated saved model investigations have been published.",
            },
        )
    print(
        "Exported",
        len(index["shards"]),
        "geography shards; largest",
        max(x["bytes"] for x in index["shards"].values()),
        "bytes; CA",
        index["shards"]["CA"],
    )


if __name__ == "__main__":
    main()
