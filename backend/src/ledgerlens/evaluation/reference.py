"""Independent DuckDB oracle. Does not call SQLAlchemy tool calculations."""

from pathlib import Path

import duckdb


def comparison(parquet: Path, a: dict, b: dict):
    con = duckdb.connect()

    # DuckDB parameterized table function used directly in each period query.
    def counts(f):
        where = ["date_received >= CAST(? AS DATE)", "date_received < CAST(? AS DATE)"]
        params = [str(parquet), str(f["start"]), str(f["end"])]
        for k in ("state", "company", "issue"):
            if f.get(k):
                if k == "state" and f[k] == "MISSING":
                    where.append("state IS NULL")
                else:
                    where.append(f"{k} = ?")
                    params.append(f[k])
        return dict(
            con.execute(
                "SELECT issue, count(DISTINCT complaint_id) FROM read_parquet(?) WHERE "
                + " AND ".join(where)
                + " GROUP BY issue",
                params,
            ).fetchall()
        )

    ac, bc = counts(a), counts(b)
    ta, tb = sum(ac.values()), sum(bc.values())
    return {
        "a": ta,
        "b": tb,
        "difference": tb - ta,
        "issues": {
            k: {
                "a": ac.get(k, 0),
                "b": bc.get(k, 0),
                "difference": bc.get(k, 0) - ac.get(k, 0),
                "share_a": ac.get(k, 0) / ta if ta else None,
                "share_b": bc.get(k, 0) / tb if tb else None,
            }
            for k in ac.keys() | bc.keys()
        },
    }
