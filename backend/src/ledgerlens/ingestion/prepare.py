"""Validate complete partitions, preserve labels, freeze normalized Parquet."""

import hashlib
import json
from datetime import date

import polars as pl

from ledgerlens.ingestion.fetch import RAW, ROOT

FIELDS = {
    "Date received": "date_received",
    "Product": "product",
    "Sub-product": "sub_product",
    "Issue": "issue",
    "Sub-issue": "sub_issue",
    "Company": "company",
    "State": "state",
    "Company response to consumer": "company_response",
    "Company public response": "company_public_response",
    "Timely response?": "timely",
    "Complaint ID": "complaint_id",
    "Submitted via": "submitted_via",
}


def main():
    frames, sources, partitions = [], [], []
    for path in sorted(RAW.glob("*.csv")):
        meta = json.loads(path.with_suffix(".csv.meta.json").read_text())
        assert hashlib.sha256(path.read_bytes()).hexdigest() == meta["sha256"]
        count = json.loads(path.with_suffix(".count.json").read_text())["hits"]["total"]
        df = (
            pl.read_csv(path, infer_schema=False, null_values=["None", ""])
            .select(list(FIELDS))
            .rename(FIELDS)
        )
        assert count["relation"] == "eq" and len(df) == count["value"], (
            path,
            len(df),
            count,
        )
        df = df.with_columns(
            pl.col("date_received").str.slice(0, 10).str.to_date(),
            pl.lit(None, dtype=pl.String).alias("narrative"),
            pl.lit(None, dtype=pl.String).alias("consent"),
        )
        a, b = (
            meta["filters"]["date_received_min"],
            meta["filters"]["date_received_max"],
        )
        assert df.filter(
            (pl.col("date_received") < date.fromisoformat(a))
            | (pl.col("date_received") > date.fromisoformat(b))
        ).is_empty()
        assert df["product"].unique().to_list() == ["Credit card"]
        frames.append(df)
        sources.append(meta)
        partitions.append(
            {
                "start": a,
                "upstream_end_inclusive": b,
                "rows": len(df),
                "sha256": meta["sha256"],
            }
        )
    assert len(frames) == 4, "All four partitions are required"
    df = pl.concat(frames).sort("complaint_id")
    raw_rows = len(df)
    # Observed API upper bound is INCLUSIVE despite Swagger documentation.
    # Adjacent boundary-day records must match exactly before deduplication.
    conflicts = df.unique().group_by("complaint_id").len().filter(pl.col("len") > 1)
    assert conflicts.is_empty(), "Conflicting records across boundary overlap"
    df = df.unique(subset=["complaint_id"]).sort("complaint_id")
    overlap_rows = raw_rows - len(df)
    outside_rows = df.filter(pl.col("date_received") >= date(2026, 1, 1)).height
    df = df.filter(pl.col("date_received") < date(2026, 1, 1))
    fingerprint = hashlib.sha256(
        "".join(p["sha256"] for p in partitions).encode()
    ).hexdigest()
    snapshot_id = "cfpb-2024-2025-" + fingerprint[:12]
    df = df.with_columns(pl.lit(snapshot_id).alias("snapshot_id"))
    target = ROOT / "data/processed"
    target.mkdir(exist_ok=True)
    df.write_parquet(target / "complaints.parquet", compression="zstd")
    manifest = {
        "snapshot_id": snapshot_id,
        "schema_version": 1,
        "raw_partition_rows": raw_rows,
        "exact_overlap_rows_removed": overlap_rows,
        "outside_scope_rows_removed": outside_rows,
        "upstream_date_semantics": "Observed inclusive upper day; documented exclusive upper bound is inaccurate. Exact overlapping boundary records verified equal before deduplication; local dates use half-open boundaries.",
        "product_labels": df["product"].unique().to_list(),
        "date_start": "2024-01-01",
        "date_end_exclusive": "2026-01-01",
        "row_count": len(df),
        "unique_ids": df["complaint_id"].n_unique(),
        "missing_state": df["state"].null_count(),
        "missing_narratives": df["narrative"].null_count(),
        "narrative_status": "Removed from upstream September 2026; unavailable for every record in this snapshot.",
        "category_mapping": "Identity only: preserve every original issue and company label. No merging.",
        "issues": sorted(df["issue"].unique().to_list()),
        "sources": sources,
        "partitions": partitions,
        "parquet_sha256": hashlib.sha256(
            (target / "complaints.parquet").read_bytes()
        ).hexdigest(),
    }
    (target / "manifest.json").write_text(
        json.dumps(manifest, indent=2, allow_nan=False)
    )
    (ROOT / "docs/snapshot-manifest.json").write_text(
        json.dumps(manifest, indent=2, allow_nan=False)
    )
    print(
        json.dumps(
            {k: v for k, v in manifest.items() if k not in ("sources", "issues")},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
