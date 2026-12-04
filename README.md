# LedgerLens

Explore consumer-finance complaints. Check every claim.

LedgerLens is an evidence-first research workspace for students, researchers, journalists and consumer advocates. Its initial frozen CFPB snapshot contains **165,967 Credit card complaints received in 2024–2025**, including 637 with missing state. Counts describe recorded complaint volume, not customer complaint rates, company quality or causation.

### Resume-ready project bullets

- Built an evidence-first CFPB research workspace over a frozen, independently reconciled **165,967-record** credit-card complaint snapshot, with interactive comparisons and source-linked calculations.
- Implemented shared, typed analytical tools across FastAPI, a local Ollama agent, and a stdio MCP server; cross-checked PostgreSQL results against independent DuckDB queries over Parquet.
- Delivered a static Next.js exploration site with shareable filters, accessible charts and evidence views, recorded model investigations, and inspectable evaluation artifacts that run without a hosted database or model service.
- Published a 60-case, independently labeled evaluation with checkpointed Qwen3 runs and downloadable per-case evidence; measured 55/60 automatic checks for 4B v20 and 57/60 for 8B v21, with protocol and runtime differences disclosed.

These automatic checks are software-scored against authored cases; they are not human-reviewed full-task success or a controlled 4B-versus-8B benchmark.

![Explore screenshot](outputs/explore-revised-1440.png)

[Watch the 18-second recorded walkthrough](outputs/ledgerlens-walkthrough.webm) · [Chapters and recording provenance](outputs/walkthrough-chapters.json)

**Public static site:** [LedgerLens on Vercel](https://ledgerlens-umber.vercel.app). **Source:** [Vinayk393/ledgerlens](https://github.com/Vinayk393/ledgerlens). The static frontend contains real aggregates, bounded record examples and actual saved-run artifacts. Local free-text investigations use PostgreSQL and Ollama. No paid services, remote database or cloud model account is required.

CFPB removed narratives in September 2026. This snapshot has no narrative text; source records preserve classifications and response fields. No quotes have been fabricated.

## Recorded evaluation

All three workflows have 60 saved predictions on the same authored cases: structured filter-and-report **60/60**, Qwen3 4B **55/60**, and Qwen3 8B **57/60** passing automatic checks. The 4B run used prompt v20 and Ollama 0.30.10; the 8B run used prompt v21 and Ollama 0.40.21. These figures describe each run and cannot isolate model-size effects. There are no human evidence-support judgments, so full-task success and semantic evidence-support scores remain withheld. The evaluation page links each configuration, expected label, actual answer, trace and failure. Single seeded samples do not support pass@3 or pass^3.

## Local workspace

The working copy is `/Users/vinaykrishna/Developer/ledgerlens`, outside iCloud Documents/Desktop. Open this folder in Codex or GitHub Desktop. Existing source, frozen data, local dependencies, saved runs and database volume were preserved and verified after relocation. All commands below run from this repository root.

For the current machine, `scripts/local.sh` uses the project-local uv/Node bootstrap when available. `scripts/local.sh build`, `preview`, `api`, `ask 'QUESTION'`, `evaluate`, `check` and `browser-check` avoid depending on global npm/uv installations. Fresh machines need the prerequisites below; the ignored bootstrap cache is not part of the source release.

## Run locally

Use Python 3.12, uv, Node 24.23.0, Docker Desktop and Ollama. Dependencies are project-local and locked.

```sh
uv sync --project backend --frozen
docker compose up -d
backend/.venv/bin/python -m ledgerlens.ingestion.fetch
backend/.venv/bin/python -m ledgerlens.ingestion.prepare
backend/.venv/bin/alembic -c backend/alembic.ini upgrade head
backend/.venv/bin/python -m ledgerlens.ingestion.load
backend/.venv/bin/python -m ledgerlens.export.public
npm ci --prefix frontend
npm run build --prefix frontend
python3 scripts/static_preview.py
```

Open [localhost:8765](http://localhost:8765). Static exploration does not need the backend services after export. Raw downloads and model/runtime files stay ignored. Exact historical recreation needs cached raw bytes matching the manifest; fresh upstream data may produce a new snapshot.

For the API and MCP:

```sh
backend/.venv/bin/uvicorn ledgerlens.api.app:app --host 127.0.0.1 --port 8000
backend/.venv/bin/python -m ledgerlens.mcp.server
```

Open [the local question workspace](http://127.0.0.1:8000/local/) after starting the API. It provides a real question form, cancellation, inspectable calculations/source fields, execution events and a run download. New local questions remain in ignored local checkpoints; the public recording exporter selects only the authored recording batch. On the static public origin the local form is unavailable and makes no API or model requests.

The second command is a separate stdio process. The official MCP SDK adapter exposes the same typed, parameterized functions as the API and agent; diagnostics do not use stdout. Tools include aggregate, period comparison, bounded source-record discovery, record inspection and explicit unavailable-narrative search.

For local models:

```sh
ollama pull qwen3:4b
backend/.venv/bin/python -m ledgerlens.agent 'Compare California credit-card complaints in Q2 and Q3 2025. Which issues account for the change? Inspect supporting complaint records.'
backend/.venv/bin/python scripts/record_investigations.py
backend/.venv/bin/python -m ledgerlens.export.investigations
```

Run one model at a time. Generation is bounded; failures are saved rather than replaced with invented answers. See [agent runtime](docs/agent-runtime.md) for settings, provenance, protocol, known limits and reproduction. Reference-checked recordings still require human semantic review and are not model-accuracy scores.

## Run a new evaluation

```sh
ollama pull qwen3:8b
backend/.venv/bin/python -m ledgerlens.evaluation.cases
scripts/local.sh evaluate --models structured-workflow qwen3:4b qwen3:8b
backend/.venv/bin/python -m ledgerlens.export.evaluations
scripts/local.sh build
```

Experiments resume from per-prediction checkpoints. Models run one at a time with fixed, recorded settings. The structured baseline is given explicit user form filters; agents receive only the question. The 60-case set has 20 development and 40 held-out questions. Numeric labels use independent DuckDB queries. Human semantic evidence-support review remains unreviewed and full-task accuracy scores are withheld. The published baseline and 4B runs used historical prompt v20; the published 8B run uses v21. The command above starts a new v21 experiment and does not overwrite historical checkpoints. Download each published workflow configuration and see the [evaluation protocol](docs/evaluation.md) for provenance and comparability limits.

If a local Ollama service stops during a study, reopen it and rerun the same configuration to continue its checkpoints. The [historical v20 recovery notes](docs/resume-evaluation.md) document an optional older study; failed connection attempts are not treated as model predictions.

Manual evidence-support review is a separate, explicit workflow: generate an unreviewed worksheet with `backend/.venv/bin/python -m ledgerlens.evaluation.reviews`. No human identity, approval or score is auto-filled. See the review rubric in the evaluation documentation. Actual model tags can change; exact reproduction requires matching the recorded model digests, runtime, settings and frozen snapshot checksums.

## Checks

```sh
LEDGERLENS_INTEGRATION=1 backend/.venv/bin/pytest -q backend/tests
npm run build --prefix frontend
npm run test:e2e --prefix frontend
```

Integration checks need the imported PostgreSQL snapshot. DuckDB independently checks totals, shares, differences and aggregate exports. The stdio MCP test launches the real transport. Browser tests expect the static server at port 8765. On Macs where browser process launch is restricted, use the matching official Docker runner:

```sh
docker run --rm -v "$PWD:/app" -w /app/frontend \
  -e PLAYWRIGHT_BASE_URL=http://host.docker.internal:8765 \
  mcr.microsoft.com/playwright:v1.65.2-noble \
  node node_modules/@playwright/test/cli.js test
```

CI uses a separate, clearly labeled 603-record real-data subset for PostgreSQL software checks, not full-snapshot or model accuracy claims. The complete local snapshot path checks all exported aggregate cells.

## Architecture and limits

HTTPX → audited CSV → Polars/Parquet → idempotent PostgreSQL import. Shared Pydantic/SQLAlchemy tools serve FastAPI, local Ollama and official SDK MCP. DuckDB is the independent reference path. Next.js App Router statically exports the editorial workspace; geography shards avoid sending the raw database to browsers. Geist and Source Serif 4 are self-hosted.

California complaints increased from 2,660 in Q2 2025 to 3,411 in Q3: +751 (+28.2%). Original issue differences add to the total; examples are a bounded nonrandom selection and do not establish prevalence. Source URLs, retrieval timestamps, hashes and boundary deduplication are documented in [data sources](docs/data-sources.md) and [snapshot manifest](docs/snapshot-manifest.json).

[Architecture](docs/architecture.md) · [Evaluation protocol/status](docs/evaluation.md) · [Implementation plan and evidence](PLAN.md)

The static Vercel deployment was verified against the local JSON exports. The first deployment had to target Production under Vercel's project rule, and the owner explicitly approved that destination. See [release preparation](docs/release.md) for the exact publication boundary, current deployment and remaining checks.
