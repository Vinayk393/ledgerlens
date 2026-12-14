<p align="center">
  <img src="docs/assets/hero-banner.png" alt="LedgerLens — Evidence-First Consumer Finance Research" width="100%" />
</p>

**An evidence-first research workspace for consumer-finance complaints that turns questions into inspectable counts, source records, and MCP tool traces.**

[**Live Demo →**](https://ledgerlens-umber.vercel.app) · [Explore the data](https://ledgerlens-umber.vercel.app/explore/) · [Recorded investigations](https://ledgerlens-umber.vercel.app/investigations/) · [Evaluation artifacts](https://ledgerlens-umber.vercel.app/evaluation/)

- **165,967 Frozen CFPB Complaints:** `Credit card` records (2024–2025; `637` missing state), independently reconciled between PostgreSQL and DuckDB over versioned Parquet.
- **FastAPI + MCP Tool Parity:** Bounded `Qwen3 4B/8B` tool-calling agent and stdio MCP server share the exact same typed analytical functions across `13` saved local investigations.
- **52 Backend + 28 Local / 22 Hosted Playwright Checks:** Verified across 390px, 768px, and 1440px viewports (`55/60` Qwen3 4B, `57/60` Qwen3 8B, `60/60` structured baseline automatic checks).

---

## Dashboard & Walkthrough

<p align="center">
  <img src="outputs/explore-revised-1440.png" alt="LedgerLens question, evidence, and answer explorer" width="100%" />
</p>
<p align="center"><em>Data Explorer (`1440px`): question → reconciled complaint counts → inspectable source records.</em></p>

<details>
<summary>Watch the recruiter walkthrough GIF &amp; inspect a recorded investigation</summary>

![LedgerLens recruiter walkthrough](outputs/ledgerlens-recruiter-walkthrough.gif)

![LedgerLens recorded investigations](outputs/investigations-1440-full.png)

</details>

---

## Evaluation & Dataset Coverage

<p align="center">
  <img src="docs/assets/eval-chart.png" alt="LedgerLens evaluation and dataset coverage chart" width="100%" />
</p>

> **Evaluation Scope & Limitations:** The `60`-case benchmark (`20` dev, `40` held-out; `180` saved predictions) reports **automatic checks** (`60/60` structured, `55/60` Qwen3 4B v20, `57/60` Qwen3 8B v21) across differing prompt protocols and Ollama runtime versions—not a controlled 4B-vs-8B comparison or human-reviewed semantic accuracy. Complaint volume is not a complaint rate or measure of company quality; CFPB narratives are unavailable in this frozen release.

<details>
<summary>Full verified metrics table</summary>

| Measure | Verified value | What it means |
| --- | ---: | --- |
| Frozen CFPB snapshot | **165,967** complaints | Exact original product label `Credit card`, received in 2024–2025; 637 records have missing state. |
| Query reconciliation | **PostgreSQL + DuckDB** | Application queries are independently checked against DuckDB over prepared Parquet. |
| Saved model investigations | **13** | Actual local recordings with tool events, settings, evidence handles and retained failures. |
| Evaluation | **60 cases / 180 predictions** | One structured workflow and two recorded Qwen3 workflows, with downloadable per-case artifacts. |
| Automatic checks | **60/60 · 55/60 · 57/60** | Structured workflow, Qwen3 4B v20, Qwen3 8B v21 respectively. These are not human-review scores. |
| Shared tool surface | **FastAPI + MCP parity** | The API, local agent and stdio MCP server use the same typed analytical functions. |

</details>

---

## Architecture

```mermaid
flowchart LR
  A[CFPB public CSV exports] --> B[HTTPX retrieval + audit manifest]
  B --> C[Polars preparation]
  C --> D[Versioned Parquet]
  D --> E[(PostgreSQL)]
  D --> F[(DuckDB reference queries)]
  E --> G[FastAPI typed tools]
  F -. independently reconciles .-> G
  G --> H[MCP stdio adapter]
  G --> I[Bounded Ollama / Qwen3 agent]
  D --> J[Static aggregate + evidence export]
  J --> K[Next.js public site]
```

The Vercel deployment is a static export requiring no hosted database or Ollama process; it serves real aggregate shards, selected source records, `13` recorded investigations, and all evaluation artifacts.

---

## Run locally & verify

Prerequisites: Python 3.12, [uv](https://docs.astral.sh/uv/), Node 24, Docker Desktop, and [Ollama](https://ollama.com/).

```sh
uv sync --project backend --frozen
docker compose up -d
ollama pull qwen3:4b

backend/.venv/bin/python -m ledgerlens.ingestion.fetch
backend/.venv/bin/python -m ledgerlens.ingestion.prepare
backend/.venv/bin/alembic -c backend/alembic.ini upgrade head
backend/.venv/bin/python -m ledgerlens.ingestion.load
backend/.venv/bin/python -m ledgerlens.export.public

npm ci --prefix frontend && npm run build --prefix frontend
python3 scripts/static_preview.py
```

```sh
# Local free-text investigation API + stdio MCP server
scripts/local.sh api
backend/.venv/bin/python -m ledgerlens.mcp.server

# Tests
LEDGERLENS_INTEGRATION=1 backend/.venv/bin/pytest -q backend/tests
npm run test:e2e --prefix frontend
```

See [data sources](docs/data-sources.md), [evaluation protocol](docs/evaluation.md), [architecture](docs/architecture.md), and [implementation evidence](PLAN.md) for full provenance.
