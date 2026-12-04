"""Conservative, cached CFPB acquisition. No access-denied retries."""

import asyncio
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx

URL = "https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/"
ROOT = Path(__file__).resolve().parents[4]
RAW = ROOT / "data/raw"


async def fetch(client, params, name):
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / name
    meta = path.with_suffix(path.suffix + ".meta.json")
    if path.exists() and meta.exists():
        expected = json.loads(meta.read_text())["sha256"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Cache checksum mismatch: {path}")
        return path
    for attempt in range(3):
        try:
            r = await client.get(URL, params=params)
            r.raise_for_status()
            break
        except httpx.HTTPStatusError as exc:
            if (
                exc.response.status_code not in (429, 500, 502, 503, 504)
                or attempt == 2
            ):
                raise
        except httpx.TransportError:
            if attempt == 2:
                raise
        await asyncio.sleep(2 ** (attempt + 1))
    path.write_bytes(r.content)
    meta.write_text(
        json.dumps(
            {
                "url": str(r.url),
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
                "sha256": hashlib.sha256(r.content).hexdigest(),
                "bytes": len(r.content),
                "status": r.status_code,
                "filters": params,
            },
            indent=2,
        )
    )
    print(name, len(r.content), flush=True)
    return path


async def main():
    # Four six-month CSV exports, each below the documented 100,000 export limit.
    limits = ["2024-01-01", "2024-07-01", "2025-01-01", "2025-07-01", "2026-01-01"]
    sem = asyncio.Semaphore(2)
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(180, connect=20),
        headers={"User-Agent": "LedgerLens/0.1 public research snapshot"},
        follow_redirects=True,
    ) as c:

        async def part(a, b):
            async with sem:
                params = {
                    "date_received_min": a,
                    "date_received_max": b,
                    "product": "Credit card",
                }
                count = await fetch(
                    c, {**params, "size": 1, "no_aggs": "true"}, f"{a}.count.json"
                )
                x = json.loads(count.read_text())
                n = x["hits"]["total"]
                if n["relation"] != "eq" or n["value"] > 100000 or x.get("timed_out"):
                    raise ValueError(f"Unsafe export size: {n}")
                await asyncio.sleep(1)
                await fetch(c, {**params, "format": "csv"}, f"{a}.csv")

        await asyncio.gather(*(part(a, b) for a, b in zip(limits, limits[1:])))


if __name__ == "__main__":
    asyncio.run(main())
