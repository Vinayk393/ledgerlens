# LedgerLens implementation plan

## Objective
Build an evidence-first CFPB research workspace, starting with a real-data Explore vertical slice. Do not publish source/data or production without reviewing concrete contents and destination with the owner. Show the first working Explore screen before extending its visual pattern.

## Phase 1 — initial preflight history
- Empty workspace confirmed; no existing project overwritten.
- Python 3.12.0, Node 24.22.3, Docker CLI 29.9.3, Ollama CLI 0.30.10, Git 2.50.1. About 72 GiB available.
- Docker daemon and Ollama runtime initially unavailable. uv/npm absent from PATH; bootstrap into ignored work/.
- Network access granted for session. No paid services.
- Found ../2026-11-29/build-the-real-filingscout-evaluation-bundle; inspect interfaces/tests for possible reuse.
- Official documentation consulted: CFPB database/API/field reference; Next static export; Ollama tool calling; official MCP Python SDK (current main differs from v1 FastMCP examples).
- Small API request started, bounded 60-second timeout. Audit labels before product extraction.

## Remaining phases
2. Validated analytical tools + independently expressed DuckDB oracle.
3. Static public JSON + useful Explore chart/table/evidence slice (first review gate).
4. Bounded Ollama agent and provenance; no invented saved runs.
5. Thin official SDK stdio MCP adapter + parity.
6. Reviewed dev/held-out evaluation cases, actual sequential model runs, checkpointing.
7. Extend reviewed UI to investigations/evaluation/methodology.
8. PostgreSQL/CI/browser verification, walkthrough, GitHub/Vercel preview preparation and approval.

## Evidence and reproduction
Commands and results will be appended as each phase completes. Unrun tests and missing model results must remain explicit.

## Phase 1 — completed evidence
- Complete exact-product acquisition: four CSV partitions (each <100,000 rows), two concurrent requests maximum. Cached HTTPX responses with URL/time/hash; no 401/403 retries.
- Snapshot `cfpb-2024-2025-2737cb4ab976`: 165,967 unique complaints, 637 missing state. Parquet checksum and partition counts in docs/snapshot-manifest.json.
- Important audit correction: the current API includes the upper date's entire day despite the OpenAPI description. Verified 631 exact boundary overlaps before removing them; excluded 179 January 1, 2026 records. Raw rows = 166,777.
- September 2026 upstream release removed narratives. All 165,967 are explicitly unavailable. No quotes or substitute text invented.
- PostgreSQL Docker service healthy. Alembic migration applied; two consecutive imports both reconciled to 165,967 rows.
- Commands: `docker compose up -d`; `uv sync --project backend --frozen`; `backend/.venv/bin/python -m ledgerlens.ingestion.fetch`; `backend/.venv/bin/python -m ledgerlens.ingestion.prepare`; `backend/.venv/bin/alembic -c backend/alembic.ini upgrade head`; `backend/.venv/bin/python -m ledgerlens.ingestion.load` (repeat safe).
- Exact historical recreation requires cached raw bytes matching the committed checksums; fresh upstream data may create a different version.

## Phase 2 — completed analytical vertical slice checks
- Shared Pydantic/SQLAlchemy tools: aggregate_complaints, compare_periods, search_narratives, get_complaint. Bounded, allowlisted, parameterized; [start,end) local dates, compatible comparisons, zero denominators and explicit missing geography.
- Independent DuckDB/Parquet reference queries agree with real PostgreSQL for five geography/company combinations, including missing geography and empty results. Every exported geography aggregate cell checked against DuckDB.
- FastAPI/tool dispatch and actual official SDK v1 stdio MCP transport parity passed.
- `LEDGERLENS_INTEGRATION=1 backend/.venv/bin/pytest -q backend/tests`: 19 passed before the Explore-only revision; one upstream Starlette/httpx deprecation warning.
- Separate PostgreSQL CI database with 603 real partial fixture records: 18 passed, 1 intentionally skipped (full-snapshot cube reconciliation). No fixture scores represented as model accuracy.

## Phase 3 — working slice and design review
- Static Next App Router export, real trend, complete issue comparison, filterable bounded evidence examples, calculation details, CSV downloads and public metadata. No API required by the browser.
- 62 geography shards; California 151,586 bytes / 22,607 gzip bytes; largest 274,965 bytes. Full raw database excluded from browser and Git.
- Core investigation: California Q2 2025 = 2,660; Q3 = 3,411; difference +751; percentage +28.2330827%. Top issue differences +341, +247, +107. Recorded counts, not rates or causation.
- Initial Explore design shown and inspected at 390, 768, 1440. Owner requested revision before other-page design; no design approval assumed.
- Local hardened app Node cannot load native SWC; official Node 24.23.0 installed under ignored work/bootstrap, SHA-256 checked against nodejs.org SHASUMS. The normal Node/npm workflow needs no global project dependencies.
- Local Chromium launch blocked by macOS Mach-port restrictions. Official Playwright 1.65.2 Docker image provides a working runner. Initial UI suite: 6 passed, including axe checks after fixing an inline-link underline issue.

## Editorial Explore revision — completed
Owner explicitly requested: white background; #172B40/#526171 text, #DFE5EB rules, #C2410C accent; Source Serif 4 title only; horizontal filters, primary absolute difference, one calculation disclosure, full wrapping original issue labels and signed contribution bars, quieter evidence table, metadata near bottom. Keep backend, dataset, calculations, evaluation behavior and other-page design unchanged.

Implemented:
- Simple wordmark; removed the pending GitHub link and decorative icon.
- Result-derived title/subtitle/factual finding; absolute change primary, counts and percentage supporting.
- Compact horizontal filters wrapping at medium widths; phone drawer, draft/apply/reset and URL/back behavior retained.
- Removed outer dashboard cards/shadows; thin rules and editorial spacing. Self-hosted Source Serif 4 (title only) and Geist for remaining text.
- Full original issue labels in a ranked list; positive/negative bars share a visible zero line, values and direction labels align consistently; keyboard-accessible selection and calculation actions.
- Generous monthly chart with navy circles/solid line for A and muted-blue squares/dashed line for B, readable 14px labels and data-table alternative.
- Complaint ID is the inspection action; no repeated Inspect controls. Complete matching population distinguished from selected exported examples. Original company names and narrative-availability warnings retained.
- Hashes and downloads in Data and methods near the bottom.

Verification command after final build:
`docker run --rm -v "$PWD:/app" -w /app/frontend -e PLAYWRIGHT_BASE_URL=http://host.docker.internal:8765 mcr.microsoft.com/playwright:v1.65.2-noble node node_modules/@playwright/test/cli.js test`

The static server is `python3 -m http.server 8765 --directory frontend/out --bind 127.0.0.1`. Frontend build: `npm run build --prefix frontend`. On this host, put work/bootstrap/node-v24.23.0-darwin-arm64/bin on PATH first. Screenshots are in outputs/explore-revised-*.

## Later work — not completed or approved
- Agent runtime is experimental: bounded native Ollama loop, strict evidence references, checkpoints and provenance exist. Two actual 4B attempts failed output validation; no successful saved model investigations or evaluation scores are published. Runtime-reported 4B memory: 3,169,761,361 bytes at 4096 context, Q4_K_M; digest recorded locally. Further runtime changes paused for the explicit Explore-only scope.
- No 8B comparison, reviewed 60-case evaluation, 12 validated saved investigations or recorded walkthrough yet. Public status JSON honestly says no published runs/results.
- Other-page design remains on hold pending revised Explore review.
- Local Git repository initialized; nothing pushed, no remote configured, no Vercel preview/production published. Vercel static config and CI draft exist; live GitHub Actions/Vercel verification remains undone.
- Production or public source/data release still requires showing concrete contents and destination for owner approval.

### Revised Explore — final checks
- Final production static build passed (Next.js 16.5.0 / TypeScript 7.0.2).
- 8 Playwright tests passed in the official Docker runner across 390, 768 and 1440px, including axe WCAG A/AA checks for page and calculation dialogs at each width.
- Verified result-derived finding and unchanged 2,660 / 3,411 / +751 / +28.2% values; full issue-label wrapping; no page overflow; controls >=14px; Source Serif 4 on h1.
- Draft/apply, URL/back, keyboard issue selection, summary calculation, source-record drawer/link, CSV metadata, empty search and error/retry all passed. Actual hover regression check confirms no NaN values outside selected periods.
- Manually inspected generated desktop, tablet and phone screenshots. Crowded x-axis labels were spaced by breakpoint; last labels no longer clip.
- Screenshots: outputs/explore-revised-{390,768,1440}.png and matching -full.png files.
- Backend, frozen dataset, analytical functions and evaluation behavior were not changed for this editorial revision. Other-page design remains on hold.

## Current phase — local agent and saved investigations
- Owner approved the revised Explore pattern for remaining pages on December 3, 2026. Proceed with fixing Qwen3 4B and recording real investigations. Source, data and production remain unpublished until explicit release approval.
- Reproduced earlier failure: three 700-token responses stopped at length with no tools. Installed qwen3:4b template opens a thinking block unconditionally. With `think:false`, reasoning was emitted as content; a custom template-only diagnostic alias did not resolve the request. Original model tag unchanged.
- Focused probe with native `think:true` correctly separates a private thinking field and returns a normal short answer. Testing native tool dispatch next. Never export or display private reasoning.
- Preserve the locked snapshot and calculations; add only retrieval capabilities genuinely needed for supporting records. Record all run settings and actual failures; no fabricated success or evaluation metrics.
- Diagnosis continues: separated thinking alone and a flat native-argument adapter did not prevent 1,500-token truncation on a broad tool catalog. These attempts were retained as failures. Qwen's official model card warns against greedy thinking-mode decoding; a seeded recommended-sampling probe and documented /no_think soft switch are being checked. No unsuccessful run is counted as a completed investigation.

## Storage relocation — user requested
- Entire LedgerLens workspace moved from iCloud Documents to `/Users/vinaykrishna/Developer/ledgerlens`. Use this explicit working directory for all subsequent work; do not write into the old Documents path.
- All 32,464 regular files verified by SHA-256 before source cleanup: 2,843,271,648 bytes. Symlink targets verified. No source-file content lost. Original Documents workspace now contains zero files; protected empty directories may remain.
- API and static preview stopped before migration; model batches had completed and all run checkpoints were preserved. Existing Docker named database volume preserved by an explicit Compose project name. No publishing occurred.
- Reinstall local editable Python environment and rebuild frontend to repair absolute paths after relocation.
- Codex attachment APIs rejected the standalone checkout because they require a registered linked worktree. This chat may retain its old default cwd; use the new absolute path explicitly until the folder is opened as a Codex project.

### Relocation verification
- Reinstalled the editable backend environment with the frozen lockfile; runtime ROOT resolves to `/Users/vinaykrishna/Developer/ledgerlens`.
- `LEDGERLENS_INTEGRATION=1 backend/.venv/bin/python -m pytest -q backend/tests`: 26 passed; one upstream Starlette/httpx deprecation warning.
- Project-local Node `npm run build --prefix frontend`: passed; all four application pages statically exported from the new location.
- Existing Docker PostgreSQL container remains healthy; 165,967 complaints and 31 recorded investigation attempts present. No database migration or duplicate database created by relocation.
- Original Documents location confirmed to contain zero files. Only protected empty directory stubs remain.

## Continued locally — agent repairs and evaluation
- Working root remains `/Users/vinaykrishna/Developer/ledgerlens`; nothing is written to iCloud Documents. No push, upload, preview deployment or production release authorized.
- v18 replaces duplicate-prone final arrays with a boolean evidence ballot; rejects completed comparisons without their total and example tasks without cited inspected records. Blank optional dimensions normalize to absent before native dispatch; original nonempty labels remain unchanged.
- Actual California core rerun `0cc1d240-e2aa-49e0-b0ed-60cbdd4a3bfe`: completed in 292.42s, comparison plus two inspected records, eight selected claims. National rerun `a63b31aa-15cc-4341-b5e5-33d413cda0bf`: completed in 63.25s. Earlier attempts preserved.
- Added fixed 60-case specification/independent DuckDB labels, checkpoint/resume experiment runner, structured-input baseline, labeled adversarial/service-failure fixtures and local per-case evaluation exports/viewer. Full-task accuracy remains withheld until human evidence-support review; no invented scores or reviews.
- Agent/evaluation focused tests: 16 passed. Structured baseline v3: all 60 actual executions completed and passed automatic reference/behavior checks; this is not a real-model accuracy measurement.
- Qwen3 8B downloaded locally but not loaded during 4B recordings. Model comparison and final recording export/browser checks remain next.

### Agent / MCP / interface phase checks
- Thirteen actual saved-run artifacts prepared, including a real generation failure, clarification and unsupported narrative/rate/date requests. Latest California, national, CITIBANK and source-record reruns complete and reference-check. The older New York run remains explicitly needs-review because it omits a comparison total; it is not silently promoted to full success.
- Added a same-origin local browser question workspace at `http://127.0.0.1:8000/local/`, served by `scripts/local.sh api`; public static origin has no active form or local-service requests. New local questions remain ignored checkpoints and are not auto-selected for export.
- Full backend check after import/fixture cleanup: 35 passed, one upstream Starlette/httpx deprecation warning; Ruff standard error/import rules pass. Independent DuckDB now resolves every exported example ID and original source field.
- Existing 17 Explore/investigation/evaluation browser checks passed. Local-form replay fixtures verify keyboard evidence inspection, stale-answer clearing, error display and public-origin isolation; these are software tests, not new model measurements. Added methodology checks at all three widths. Final combined rerun underway.
- Frozen v19 model experiment has per-prediction checkpoints under `data/evaluation/experiments/47fab278868ad216`; model runs are sequential. No partial aggregate model scores are exported. Structured baseline's 60-case completed export is separate from model accuracy.
- Reproduce: `scripts/local.sh check`; `scripts/local.sh browser-check`; `scripts/local.sh evaluate --models qwen3:4b qwen3:8b`; `backend/.venv/bin/python -m ledgerlens.export.evaluations`; `scripts/local.sh build`.
- Vercel configured for static files with framework Other, root Node 24 engine and no server functions. Proposed GitHub destination `sk101-art/ledgerlens` identified from authenticated account; neither repository nor deployment created. Release contents/destinations await explicit approval after local verification.

### Interface phase completed locally
- Combined Playwright run: 27 passed at 390/768/1440px, including real static data/recordings, calculation and source drawers, URL/back state, export privacy, keyboard navigation, axe WCAG checks, local-question protocol/cancel/error fixtures, methodology and absence of public local-service requests. Replay fixtures are explicitly software checks and never counted as model runs.
- Fixed mobile keyboard scrolling for evaluation tables and disambiguated case actions by workflow. Plot axis labels no longer clip; static legend markers and tabular alternatives identify workflows without hover. Explicit Turbopack frontend root avoids ambiguity from the repository's Node engine manifest.
- Added CI-snapshot overwrite protection: an existing research manifest cannot be replaced by the software fixture generator. Focused evaluation tests: 5 passed, including this data-loss guard and distinct pass@3/pass^3 fixture checks.
- Added project-local command helper and release inventory generator. Initial local inventory: ~7.7 MB deliberately selected source/artifacts and ~7.3 MB built static files; regenerate after final model exports. Raw/runtime 2.8 GB remains local/ignored.
- GitHub/Vercel destinations are proposals only; no external source/data publication or deployment. Selected screenshot and recording artifacts are allowlisted deliberately.

### Final protocol freeze and local checks
- v19 development abstention case exposed an empty-evidence ballot mismatch. Corrected in v20 before the final full cohort. Earlier v19 partial predictions (including one completed held-out numeric prediction) remain local diagnostics and are not pooled with v20 scores. The correction was based on development case 18, not a held-out failure.
- v20 real guard reruns: ambiguous `b0381a0b-dfca-4cc2-9d33-21f21110327f` clarification (4.28s); rate `b3ee99bb-1713-4cf1-a07f-fc0de05cf481` unsupported (6.24s). Mandatory final schema fields and strict no-evidence handling have regression coverage.
- Latest full PostgreSQL/backend run: 37 passed; upstream Starlette/httpx warning only. Ruff passes. Explore after restoring its calculation callback: 8 Playwright tests pass across all three widths.
- Final v20 experiment configuration: `data/evaluation/experiments/a23407e7f51678a3`, model log `work/evaluation-models-v20.log`; one model at a time. No further prompt/schema/capability changes during this cohort. Baseline v20 separately completes 60 cases.
- Local commits: `d0a7b54` initial coherent application; `f3fd56c` empty-evidence/privacy hardening and calculation cleanup. Neither pushed; no remote configured.
- Clean Linux npm install/static build succeeded in the official Playwright container under its bundled Node 26.14 (engine warning expected); primary local build and configured CI/Vercel runtime remain Node 24.23/24.x. This is additional cross-platform validation, not an assertion that hosted CI has run.
