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

### Release destination correction
- Read-only Chrome verification found GitHub `Vinayk393` (after refreshing a stale settings page) and Vercel **Alpha Hobby**, scope `alpha-bfea`. The connected GitHub tool belongs to a different account, so its earlier `sk101-art/ledgerlens` proposal is superseded. Nothing was created or uploaded to either account.
- Final proposed targets: `Vinayk393/ledgerlens` and `alpha-bfea/ledgerlens`; use existing Chrome/GitHub Desktop sign-in flow after approval. Do not take an import path that automatically publishes production as the first deployment.

### Evaluation review tooling
- Added a local manual-review worksheet generator with actual case/model/run IDs and null judgments. No reviewer identities, human approvals or semantic scores are filled automatically. Optional reviews are checksum/run-bound; incomplete templates remain unreviewed and partial workflow scores remain withheld. The evaluation viewer can display supplied manual review provenance and complete-workflow scores later.
- Current evidence-support judgments remain unreviewed. This is visible rather than inferred from numeric/reference checks. Reviewer instructions are in docs/evaluation.md.
- CI action definitions were checked against current official repositories and pinned to resolved commit SHAs: checkout/setup-node/upload-artifact v7 and setup-uv v10.4.2. Hosted CI has not run because source is unpublished.

### Reported stale-preview issue
- Owner screenshot showed the original hash-based placeholder still open in an old browser document. Current source/static bundles no longer contained that text. Navigated the owner's existing IAB tab to `/investigations/` and visually verified 13 actual recordings, +751 / 2,660 / 3,411, numeric evidence controls and original source examples. Kept that working tab open.
- Added legacy hash compatibility for `#investigations`, `#evaluation` and `#methodology` with a browser regression check. This prevents old bookmarks from returning to obsolete placeholder routes after refresh.
- 4B v20 completed all 60 predictions. Its switch to 8B hit an Ollama asynchronous-unload race; added a bounded wait for `/api/ps` to become empty before switching. Resumed the same configuration, skipped all existing 4B checkpoints, and verified 8B starts alone with digest `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`, Q4_K_M, 4096 context and 5,569,815,510 runtime-reported bytes.

### Final robustness and historical measurements
- Full real-PostgreSQL/backend check: 46 tests passed (one upstream Starlette/httpx deprecation warning).
- Found and fixed a runtime failure-context omission: structured tool errors were retained in execution traces but omitted from the next bounded model context. Runtime protocol is now v21; a synthetic service-failure regression verifies the actual error reaches the next request and no evidence is fabricated (16 agent software tests pass).
- The ongoing, immutable 4B/8B fixed-set experiment remains v20. Its exporter explicitly selects and labels that historical protocol; no v21 accuracy is inferred from v20 recordings. The already running process retains its imported v20 implementation.
- Added upstream self-hosted font license notices to static assets. No source/data has been uploaded.
- Browser suite: 27/28 passed initially; a tablet navigation timed out before load. The focused complete Evaluation suite then passed all four checks at 390/768/1440px. Old-hash compatibility passed. No application exception was observed in the timeout.
- Current runtime v21 additionally rejects unambiguous explicit-geography substitutions before dispatch; models must correct their selected filter rather than silently answering for a different state. Regression fixtures use independent geography examples. Frozen v20 predictions remain untouched.
- Latest full backend suite: **52 passed** against the research PostgreSQL snapshot. Isolated CI fixture suite: **50 passed, 2 intentionally skipped** (full-snapshot-only checks). Neither fixture checks nor protocol mocks are real-model accuracy measurements.
- GitHub Desktop now opens the relocated `/Users/vinaykrishna/Developer/ledgerlens` checkout. Verified current repository `ledgerlens`, current branch `main`, latest local commit, and `Publish repository` (no remote publication). Existing gridpulse/wildfirewatch repositories were not modified.
- Prepared Vercel preview-only CLI path from current official documentation. The selected release tooling is pinned independently under ignored `work/release-tools` (Vercel 68.6.0); no global install, login, project creation or upload. Shell GitHub identity also differs from Desktop; use the verified Desktop/browser identity for publication.
- Increased the local static server's connection backlog and disabled preview caching, addressing intermittent browser navigation stalls without extending test timeouts. The complete Playwright suite then passed **28/28** at 390/768/1440px, including keyboard, axe, URL/back, calculations, evidence, errors, cancellation fixtures and legacy bookmark redirects. The same static server is configured in CI.
- Vercel CLI 68.6.0 version/help verified with a project-local global-config directory. Dry-run refused to proceed without credentials; it did not upload files or create resources. Existing-session device authorization is open; the provider explicitly requires acceptance of its terms and access grant, so user confirmation is pending. No authentication secrets are printed or tracked.
- Owner explicitly approved Vercel CLI access for Alpha. The existing Chrome session showed `Device Authorized`; CLI confirmed `vinaykrishna881-7451`. Credentials stay in ignored project-local `work/vercel-config`, never in source or exports. A subsequent dry run required linking a project; no project, upload, repository or deployment has been created.
- Recorded an actual 22-second local walkthrough through the saved California investigation, numeric/source evidence, real execution trace, clarification and inspectable evaluation artifacts. This preliminary recording will be refreshed after the complete 8B study export so its table is current.
- Owner requested publication and pinning. Vercel CLI access to Alpha was authorized and succeeded; this is permission for the CLI app only, not source/data upload or a production release.
- During Qwen3 8B evaluation, Ollama exited after held_out-08; held_out-09 onward checkpoints were explicit ConnectError failures without model provenance. Removed only those failed 8B checkpoint files so the runner can retry; retained successful 8B and all 4B predictions. macOS refused both opening the app and direct server bind. Owner is reopening Ollama. Do not count service failures as model results.
- Added `docs/resume-evaluation.md` with checkpointed restart steps. Until Ollama is back, the last honest export contains 60/60 4B and 14 genuine 8B predictions; 8B aggregate score remains withheld.
- Still required before reviewable release: complete/resume 8B, refresh evaluation and walkthrough, build and full checks, regenerate exact inventory, commit everything. Then show the concrete source/static contents and destinations and obtain approval before making source/data public. After authorization, create/push and pin `Vinayk393/ledgerlens`, create a preview-only `alpha-bfea/ledgerlens` project, verify hosted site and protection, show preview URL. Production needs separate approval.
- Granted session-local network/filesystem access; this process now reaches Ollama 0.40.21 and PostgreSQL and verifies 8B loaded with its recorded digest/context. Built an ignored v20 resume wrapper from Git `0d1d9a5` agent sources. Updated the runner to skip fully checkpointed models before Ollama preflight/unload, which preserves the exact `a23407e7f51678a3` configuration; targeted software tests passed 22/22. The first resume attempt reached that ID and skipped 4B but stopped because the owner's separate v21 process still held `data/agent.lock`. Session permission denied signalling that process; asked owner to stop it once with Ctrl+C. No checkpoint was overwritten.
- Owner chose to let the separate v21 study finish first. Its 8B run currently holds the one-model lock. Do not interrupt or launch a second model. The original v20 study remains 60/60 4B and 27/60 8B, ready for checkpoint resume when the lock releases.
- Published a **private** GitHub repository through the verified `Vinayk393` GitHub Desktop session: `https://github.com/Vinayk393/ledgerlens.git`. Verified remote and pushed HEAD `5e4aa10` with `git ls-remote`. Private publication preserves the raw-data boundary; GitHub profile pinning waits until the final public release.
- The owner authorized a first Vercel Production deployment to `alpha-bfea/ledgerlens` after the CLI rejected preview-only deployment for a project with no prior deployments. Created the project with no paid add-on. The first build exposed `.vercelignore` excluding `frontend/public/data`; narrowed the rule to `/data/`, reran the dry inventory (public exports included; raw root data excluded) and deployed successfully. Production URL: `https://ledgerlens-umber.vercel.app`. Node 24, frontend install/build commands and static output are set on the Vercel project. Disabled Vercel Authentication so public pages are accessible. Home and exported index/investigation data returned HTTP 200; four key hosted JSON files exactly matched the local files. The hosted evaluation is honestly marked incomplete until the final export.
- The local browser rerun with API running passed 27/28; its sole static-origin navigation timeout passed immediately as a focused test. A hosted-browser pass is running to check public pages separately. The earlier 6 local-page failures were caused by the API not running in that check, not an application assertion failure.
- Owner prioritized the quickest defensible result over resuming v20. The v21 8B fixed 60-case run is already underway; use its completed checkpoints after it finishes. The public exporter now selects v20 baseline/4B and v21 8B explicitly, shows each workflow's prompt version, and warns that cross-protocol automatic-check counts are descriptive rather than a controlled model-size comparison. Human semantic review remains absent and its scores withheld. No v20 8B resume is required for this release.
- Hosted Vercel browser checks for Explore, Investigations, Evaluation and Methodology passed **22/22** at 390/768/1440px against the actual public domain. A working GitHub link is prepared for the public repository release.
- Owner confirmed public GitHub visibility at action time. Published `Vinayk393/ledgerlens`; the unauthenticated GitHub API reports `private: false`. GitHub Actions passed on both the initial and release commits. Vercel Git is connected to that repository's `main` branch; Node 24 and static build settings were verified remotely. Profile pinning remains to be performed after the browser authentication handoff returns control.
- Completed the 60-case v21 8B checkpointed run without deleting failed predictions. Final selected export contains **180 actual predictions**: structured baseline 60/60, Qwen3 4B v20 55/60, Qwen3 8B v21 57/60 passing automatic checks. 8B failures: held-out comparison case 21 exhausted the decision-validation budget; held-out tool-failure cases 39–40 exhausted final-response validation. These scores do not measure human full-task success or semantic evidence support; the model protocols and Ollama runtime versions differ. The public table and downloads label these differences and withhold absent human scores.
- Final-export PostgreSQL backend suite passed **52/52** (one upstream Starlette deprecation warning), Ruff lint/format passed, and Next.js static build passed. Final local browser suite and refreshed walkthrough are in progress before the last push/deploy.
- Final release export verified: all **180** case artifacts exist, each workflow has **60/60** predictions, automatic-check scores are 60/60 baseline, 55/60 4B v20 and 57/60 8B v21, and absent human full-task scores are null. The Vercel dry inventory includes all 180 case artifacts and no private root `data/` or credential paths. Re-recorded the 18-second walkthrough against the final local export.
- The first full final browser run passed 27/28; the one local preview test timed out waiting for full browser `load` on `/evaluation/`. A focused rerun passed. Adjusted this static-route check and the previously flaky public local-route check to wait for document content before assertions; full rerun is underway. Hosted Vercel checks previously passed 22/22.
- The full final local Playwright suite then passed **28/28 in 30.4 seconds** with 390/768/1440px, keyboard, axe, evidence, filters, failures and no-local-service-route checks. Final release manifest: 13,845,081 bytes of selected source/artifacts and 9,359,928 bytes of static export; `data/`, `work/`, environments, models and secrets are excluded. The 18-second real-UI walkthrough and chapter provenance are tracked. Remaining: push final artifacts, verify GitHub Actions and Vercel final deployment, test hosted site without local services, and pin repository after browser handoff returns.

### Release completed — December 4, 2026
- Final public source commit `fc85486` was pushed to `Vinayk393/ledgerlens`. The repository is public, contains the reviewed source, selected aggregate/evaluation artifacts, screenshots and walkthrough, and excludes raw CFPB downloads, PostgreSQL data, Ollama models, local environments, credentials and ignored runtime output.
- GitHub Actions run `47424237302` completed successfully for `fc85486`. Earlier initial and release runs also completed successfully.
- Vercel production deployment `dpl_ADhRMpk1tdYt952u9TEzwjEqvau3` is **Ready** and owns `https://ledgerlens-umber.vercel.app`, plus the configured project aliases. It uses the static Next.js export and has no dependency on local PostgreSQL, Ollama or the developer laptop.
- The hosted production domain passed **22/22 Playwright checks in 38.6 seconds** across 390, 768 and 1440px. Checks covered Explore, Investigations, Evaluation and Methodology; keyboard/accessibility behavior; downloads; saved-run evidence; old bookmarks; and the absence of requests to local services.
- Hosted key exports were byte-compared with the final local build, including the index, default comparison, investigations, evaluation summary and an individual held-out case. The public evaluation contains all **180** selected predictions and reports only actual automatic-check results: 60/60 structured baseline, 55/60 Qwen3 4B v20 and 57/60 Qwen3 8B v21. Human full-task/evidence-support scores remain null and explicitly unreviewed.
- The GitHub profile now visibly pins `ledgerlens` without removing the existing four pinned repositories. Its description accurately identifies an evidence-first CFPB credit-card complaint workspace with local-model investigations and inspectable calculations.
- Release limitations remain deliberate: complaint counts are not complaint rates, company-quality measures or causal evidence; narrative text is unavailable in this frozen upstream release; model protocols/runtime versions differ; and no human semantic evaluation is claimed.
- Routine reproduction remains: `scripts/local.sh check`, `scripts/local.sh browser-check`, `scripts/local.sh build`. The data recreation commands and frozen snapshot checksums remain documented above and in `docs/data-sources.md` / `docs/snapshot-manifest.json`.
- No required implementation or release task remains. Future work is optional: perform and publish a genuinely human-reviewed evidence-support study, or run a controlled same-protocol/same-runtime 4B-versus-8B comparison.

### Recruiter experience upgrade — December 6, 2026
- Replaced `/` with a high-impact evidence-first cover page and moved the interactive workspace to `/explore/`. The cover explains the problem with unverified AI summaries, shows a concrete Claim → `compare_periods` → frozen CFPB record-set proof chain, and links directly to Explore, recorded investigations and evaluation.
- Applied a forensic-financial-ledger visual system: archival paper ground, subtle ledger grid, slate surfaces, monospaced verification pills, tabular figures and reduced-motion-safe staged cover reveals. All visible factual values remain sourced from the frozen static artifacts.
- Fixed Explorer select rendering with `appearance: none` / `-webkit-appearance: none` plus the existing single SVG chevron. Evaluation’s 9-column comparison now lives in a deliberate scroll container and its ECharts legend has a wider independent row.
- Reworked public local-model affordances into a copyable Run LedgerLens locally card with Docker, Ollama and API commands plus a source link; public static pages no longer expose a broken `127.0.0.1` hyperlink.
- Saved Investigations now defaults to the representative 4.3-second clarification recording rather than the 292.4-second California comparison and surfaces model, measured latency, tokens and tool calls as compact badges. Long-form records remain directly selectable.
- Added Evaluation outcome/task-type filters, a Jump to failures action, 25-row pagination, a single manual-review scope callout, and explicit recorded engineering findings. The page preserves the actual `0 / 2` tool-failure finding and clearly identifies v20/Ollama 0.30.10 versus v21/Ollama 0.40.21 comparability limits.
- Added the full-stack architecture diagram to Methodology. Rewrote README as a portfolio overview with live links, a verified-metrics table, Mermaid architecture, concise local-run/verification instructions and an updated tracked GIF preview.
- `scripts/local.sh build` passed. Local Chrome inspection confirmed the new Cover, `/explore/` CTA, responsive visual hierarchy, Evaluation table and default 4.3-second investigation. The requested backend integration and local Playwright runs are currently blocked only by a stopped PostgreSQL service and an installed Docker.app bundle with a missing executable; the code changes do not touch backend logic. The macOS sandbox also blocks spawned headless Chromium (Mach-port permission), so browser checks are ready but must be run by CI/Vercel or a functioning Docker runner.
- Final follow-up repaired the root legacy-bookmark redirect after moving Explore and removed the unsupported visual-flow ARIA label. The ledger grid is now a decorative pseudo-element rather than a document background, retaining the visual treatment while allowing deterministic accessibility contrast analysis. GitHub Actions is the pending final build/browser verification because this shell has no `npm` command on PATH.
- Final GitHub Actions verification completed successfully on commit `e3f578c` (run `47695090426`): backend and frontend jobs both passed. The frontend suite passed all 31 static browser checks, including the new cover at 390px and 1440px, legacy-bookmark redirects, Explore controls, saved investigations, evaluation filters and WCAG scanning. A final cover animation adjustment preserves full text contrast throughout the staged entrance; it uses motion only, never opacity.
- Deployed the verified static production update to Vercel deployment `dpl_Gd2VsGGebs9WiufqKTnWbWgCLk2u`; the public alias `https://ledgerlens-umber.vercel.app` returned HTTP 200 from Vercel verification. Public-browser verification confirmed the new cover headline and its Get started handoff to `/explore/`. The public export remains static and has no local database, Ollama or raw-data dependency.

### Database indexing, `/v1/` API rigor, and Continuous Eval (`v1.1`) — December 13, 2026
- **Phase 1 (PostgreSQL & DuckDB SQL depth)**:
  - Added Alembic migration `0002_composite_and_gin_indexes.py` creating `pg_trgm` extension, composite B-tree indexes `(snapshot_id, state, date_received)`, `(snapshot_id, company, date_received)`, `(snapshot_id, issue, date_received)`, `(snapshot_id, date_received, complaint_id)`, and GIN trigram indexes on `company` and `issue`.
  - Added `backend/src/ledgerlens/repository/benchmark.py` and recorded real `EXPLAIN (ANALYZE, BUFFERS)` before/after `0002` timings + PostgreSQL vs. DuckDB analytical aggregation speedups on the 165,967-row snapshot in `docs/benchmarks.json` and `docs/sql-benchmarks.md`:
    - `company_date_filter`: 2.605 ms (`0001`) -> 0.267 ms (`0002`, **9.76x** faster, `Bitmap Heap Scan` -> `Index Only Scan`).
    - `keyset_cursor_page`: 0.128 ms (`0001`) -> 0.040 ms (`0002`, **3.2x** faster).
    - `state_quarter_filter`: 3.756 ms (`0001`) -> 1.390 ms (`0002`, **2.7x** faster).
    - DuckDB vs. PostgreSQL analytical aggregations: `monthly_company_top20` **9.05x** faster (8.540 ms vs. 77.326 ms); `rollup_state_issue` **6.08x** faster (4.464 ms vs. 27.147 ms).
- **Phase 2 (`/v1/` API contract rigor)**:
  - Added `backend/src/ledgerlens/api/schemas.py` with strict Pydantic v2 (`extra="forbid"`) schemas, base64 keyset cursor `(date_received, complaint_id)` pagination, and uniform structured error payloads (`ApiErrorResponse` with `code`, `type`, `message`, `request_id`, `details`).
  - Wired `/v1/health`, `/v1/complaints`, `/v1/complaints/query`, `/v1/complaints/{complaint_id}`, `/v1/tools/*`, and `/v1/investigate` in `backend/src/ledgerlens/api/app.py` with `X-Request-ID` middleware and global 4xx/5xx handlers while preserving legacy routes.
- **Phase 3 (Continuous Eval `v1.1` & CI regression gating)**:
  - Extended `backend/src/ledgerlens/evaluation/cases.py` with `ledgerlens-cases-v1.1` (120 cases: 34 development, 86 held-out), adding 16 temporal numeric/comparison cases, 24 unanswerable/abstention cases, and 20 prompt-injection/scope-override adversarial cases while keeping `ledgerlens-cases-v1` (60 cases / 180 saved predictions) intact.
  - Added fine-grained failure taxonomy (`classify_failure`: `tool_selection_error`, `wrong_argument`, `unsupported_citation`, `missed_abstention`, `prompt_injection_susceptibility`, `validation_budget_exhausted`, `execution_error`) and extended `metrics.py` with `latency_p50_ms`, `latency_p95_ms`, `avg_tool_calls_per_query`, `citation_faithfulness_rate`, `safe_abstention_rate`, `prompt_injection_resistance_rate`, and token totals.
  - Hardened `initial_capabilities` in `capabilities.py` against `Untrusted note:` prompt-injection payloads.
  - Added `backend/src/ledgerlens/evaluation/ci_gate.py` (120/120 passing on `structured-workflow` `v1.1`) and wired it into `.github/workflows/ci.yml` so PRs fail if accuracy, citation faithfulness, safe abstention, or prompt-injection resistance drops below thresholds.
- **Verification**: `ruff check` passed; `pytest` passed **61/61** backend tests; `ledgerlens.evaluation.ci_gate` passed **120/120**; frontend build + Playwright E2E verified.
