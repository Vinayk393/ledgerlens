"""Idempotent transactional import of a validated snapshot into PostgreSQL."""

import json
import os
from pathlib import Path

import polars as pl
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from ledgerlens.ingestion.fetch import ROOT
from ledgerlens.repository.db import engine
from ledgerlens.repository.models import CategoryMapping, Complaint, Snapshot


def main():
    data = Path(os.getenv("LEDGERLENS_DATA_DIR", str(ROOT / "data"))) / "processed"
    meta = json.loads((data / "manifest.json").read_text())
    rows = pl.read_parquet(data / "complaints.parquet").to_dicts()
    with engine().begin() as con:
        con.execute(
            insert(Snapshot)
            .values(id=meta["snapshot_id"], metadata_json=meta)
            .on_conflict_do_nothing()
        )
        for i in range(0, len(rows), 1000):
            con.execute(
                insert(Complaint).values(rows[i : i + 1000]).on_conflict_do_nothing()
            )
        for issue in meta["issues"]:
            con.execute(
                insert(CategoryMapping)
                .values(
                    original=issue,
                    mapped=issue,
                    review_note="Identity mapping: exact upstream label; no category merge.",
                )
                .on_conflict_do_nothing()
            )
        n = con.scalar(
            select(func.count())
            .select_from(Complaint)
            .where(Complaint.snapshot_id == meta["snapshot_id"])
        )
        assert n == meta["row_count"], (n, meta["row_count"])
    print(f"Imported/reconciled {n} unique complaints: {meta['snapshot_id']}")


if __name__ == "__main__":
    main()
