# LedgerLens

**An evidence-first research workspace for consumer-finance complaints.** LedgerLens turns a question about CFPB credit-card complaints into inspectable counts, period comparisons, source records and model tool traces—without asking a reader to trust an opaque AI summary.

[Live demo](https://ledgerlens-umber.vercel.app) · [Explore the data](https://ledgerlens-umber.vercel.app/explore/) · [Recorded investigations](https://ledgerlens-umber.vercel.app/investigations/) · [Evaluation artifacts](https://ledgerlens-umber.vercel.app/evaluation/)

`Python 3.12` `FastAPI` `PostgreSQL` `DuckDB` `Polars` `Parquet` `Ollama / Qwen3` `MCP` `Next.js` `TypeScript` `ECharts` `Playwright`

![LedgerLens recruiter walkthrough](outputs/ledgerlens-recruiter-walkthrough.gif)

## Verified metrics

| Measure | Verified value | What it means |
| --- | ---: | --- |
| Frozen CFPB snapshot | **165,967** complaints | Exact original product label `Credit card`, received in 2024–2025; 637 records have missing state. |
| Query reconciliation | **PostgreSQL + DuckDB** | Application queries are independently checked against DuckDB over prepared Parquet. |
| Saved model investigations | **13** | Actual local recordings with tool events, settings, evidence handles and retained failures. |
| Evaluation | **60 cases / 180 predictions** | One structured workflow and two recorded Qwen3 workflows, with downloadable per-case artifacts. |
| Automatic checks | **60/60 · 55/60 · 57/60** | Structured workflow, Qwen3 4B v20, Qwen3 8B v21 respectively. These are not human-review scores. |
| Shared tool surface | **FastAPI + MCP parity** | The API, local agent and stdio MCP server use the same typed analytical functions. |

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

## What the public site does

The Vercel deployment is a static export: it works without a hosted database, Ollama process or remote model account. It includes real aggregate shards, selected source records, 13 actual recorded investigations and all published evaluation artifacts. It excludes raw CFPB downloads, local database files, model files, credentials and runtime checkpoints.

Complaint volume is not a customer complaint rate, a measure of company quality, or evidence of causation. CFPB narratives are unavailable in this frozen upstream release; LedgerLens does not invent text or citations.

## Run locally

Prerequisites: Python 3.12, [uv](https://docs.astral.sh/uv/), Node 24, Docker Desktop and [Ollama](https://ollama.com/).

```sh
uv sync --project backend --frozen
docker compose up -d
ollama pull qwen3:4b

# Recreate/import the documented snapshot when raw cache is available
backend/.venv/bin/python -m ledgerlens.ingestion.fetch
backend/.venv/bin/python -m ledgerlens.ingestion.prepare
backend/.venv/bin/alembic -c backend/alembic.ini upgrade head
backend/.venv/bin/python -m ledgerlens.ingestion.load
backend/.venv/bin/python -m ledgerlens.export.public

npm ci --prefix frontend
npm run build --prefix frontend
python3 scripts/static_preview.py
```

For local free-text investigation, start the API in another terminal:

```sh
scripts/local.sh api
# then open http://127.0.0.1:8000/local/
```

The official SDK MCP adapter is a separate stdio process:

```sh
backend/.venv/bin/python -m ledgerlens.mcp.server
```

## Verification

```sh
# Full snapshot integration checks require PostgreSQL with the imported snapshot.
LEDGERLENS_INTEGRATION=1 backend/.venv/bin/pytest -q backend/tests

npm run build --prefix frontend
npm run test:e2e --prefix frontend
```

The final release passed 52 backend/integration tests, 28 local Playwright checks and 22 hosted-production checks across 390px, 768px and 1440px viewports. CI fixture tests are software checks, not model-accuracy measurements.

## Evaluation scope

The published evaluation contains 60 authored cases (20 development, 40 held-out) and 180 saved predictions. The structured baseline passed 60/60 automatic checks; Qwen3 4B v20 passed 55/60 and Qwen3 8B v21 passed 57/60. These runs differ in prompt protocol and Ollama runtime version, so they are descriptive records—not a controlled 4B-versus-8B comparison. Human full-task success and semantic evidence-support review remain explicitly unreviewed and withheld.

See [data sources](docs/data-sources.md), [evaluation protocol](docs/evaluation.md), [architecture](docs/architecture.md) and [implementation evidence](PLAN.md) for full provenance and limitations.
