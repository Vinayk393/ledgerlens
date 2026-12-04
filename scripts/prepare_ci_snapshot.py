"""Small real-record CI fixture from reviewed public allowlisted exports.
This is a partial software fixture, never the complete research snapshot.
"""

import hashlib
import json
import os
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[1]
index = json.loads((ROOT / "frontend/public/data/index.json").read_text())
rows = {}
for state in ["CA", "NY", "MISSING"]:
    shard = json.loads((ROOT / f"frontend/public/data/shards/{state}.json").read_text())
    for r in shard["examples"]:
        rows[r["complaint_id"]] = {
            **{k: v for k, v in r.items() if k != "source_url"},
            "product": "Credit card",
            "sub_product": None,
            "company_public_response": None,
            "narrative": None,
            "consent": None,
            "submitted_via": None,
            "snapshot_id": "CI_PARTIAL_REAL_RECORDS",
        }
data = list(rows.values())
df = pl.DataFrame(data).with_columns(pl.col("date_received").str.to_date())
out = Path(os.getenv("LEDGERLENS_DATA_DIR", str(ROOT / "data"))) / "processed"
out.mkdir(parents=True, exist_ok=True)
existing_manifest = out / "manifest.json"
if (
    existing_manifest.exists()
    and json.loads(existing_manifest.read_text()).get("snapshot_id")
    != "CI_PARTIAL_REAL_RECORDS"
):
    raise ValueError(
        "Refusing to overwrite a research snapshot. Set LEDGERLENS_DATA_DIR to an isolated fixture directory."
    )
df.write_parquet(out / "complaints.parquet")
meta = {
    "snapshot_id": "CI_PARTIAL_REAL_RECORDS",
    "row_count": len(df),
    "issues": sorted(df["issue"].unique().to_list()),
    "source_snapshot_id": index["snapshot"]["snapshot_id"],
    "fixture_status": "Partial real public records for software CI only; not model evaluation or full snapshot.",
    "parquet_sha256": hashlib.sha256(
        (out / "complaints.parquet").read_bytes()
    ).hexdigest(),
}
(out / "manifest.json").write_text(json.dumps(meta, indent=2))
print(meta["fixture_status"], len(df))
