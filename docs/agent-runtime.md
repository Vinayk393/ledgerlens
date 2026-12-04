# Local Qwen3 investigation runtime

This is an application runtime with explicit budgets, not an unconstrained SQL agent. Use `backend/.venv/bin/python -m ledgerlens.agent 'QUESTION'` after importing the snapshot and starting Ollama. It uses only local `qwen3:4b` or `qwen3:8b`; a filesystem lock prevents concurrent LedgerLens runs, and the runtime rejects another loaded model.

## What failed and how it was diagnosed

The installed `qwen3:4b` tag has digest `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`, Q4_K_M quantization, on Ollama 0.30.10. Its legacy template opens a thinking block unconditionally. Initial `think:false` attempts exhausted 700 tokens with unstructured content and no calls. Enabling `think:true` correctly separated private reasoning, but a broad optional/nested tool catalog still exhausted 1,500 tokens. Flat/primitive schema and soft-switch probes alone did not resolve those attempts. A template-only diagnostic alias was tested locally and is not used by the application; the original tag was not overwritten.

The [official Qwen model card](https://huggingface.co/Qwen/Qwen3-4B) recommends temperature 0.6 / top_p 0.95 / top_k 20 for thinking and warns about greedy decoding loops. The [Ollama tool-calling docs](https://docs.ollama.com/capabilities/tool-calling) and [structured-output docs](https://docs.ollama.com/capabilities/structured-outputs) describe the two supported protocol paths used here.

## Explicit execution stages

1. A schema-constrained local request selects an allowlisted action and flat typed arguments. It receives the question and actual compact observations, never evaluation labels.
2. The complete arguments are validated by Pydantic. A native Ollama request receives only the selected concrete primitive signature. The actual returned native call must match the selected action and arguments exactly before dispatch. This is a real native tool call; no call is fabricated from prose or a planner decision.
3. The same shared analytical function used by API/MCP executes. Its full result, normalized filters, duration and error are checkpointed. The model receives bounded evidence projections with short run-local handles. Those handles resolve to full application-owned source results and original stable IDs.
4. The model selects another available action or finishes. Finalization is a separate schema-constrained request, so a JSON grammar does not compete with native tool-call syntax. It uses only the question and actual observations. The model votes true/false once per compatible evidence code, preventing repeated handles; the application resolves the selected codes into exact calculation and source-field sentences.
5. Final Pydantic validation rejects unknown evidence handles, nonfinite JSON, missing evidence for completed data answers, unknown numeric fields, and numeric quantities inconsistent with cited source values. No arbitrary model prose enters the rendered answer. Completion checks require the main total and requested inspected examples. These checks do not replace human review of task scope and evidence relevance.

The default 4096-token context remains bounded. Total measured token budget is 28,000 across requests; maximum generation 1,500 per request, six total calls, 360-second total timeout and two invalid-action/output repairs. Per-tool budgets are one aggregate, one comparison, one source-record discovery, two record inspections and one narrative-availability check. These limits deliberately constrain multistep questions; larger investigations may need separate questions. Do not silently exceed them.

Private thinking fields and unstructured intermediate assistant prose are neither persisted nor exported. Runtime-reported generated tokens include private generation, without disclosing it. Diagnostics store only flags, token counts and validation errors. A truncated generation never becomes an accepted final answer. Cancellation closes the HTTP request and checkpoints the cancelled state; server-side GPU cancellation depends on Ollama. Read-only database work already running in a thread may finish after cancellation.

## Provenance and development recordings

Each run records the model digest, quantization, runtime version, installed template hash, native schema hash, prompt/schema versions and hashes, sampling settings, context, actual request usage/timing, runtime memory report, and full tool events. Defaults use a fixed seed with sampling; these are single seeded development runs, not repeated-sampling accuracy estimates or a guarantee of bit-for-bit GPU reproducibility.

`backend/.venv/bin/python scripts/record_investigations.py` records the authored development questions sequentially and checkpoints each completed prediction in data/recording-batch.json. Runs remain in ignored data/runs. `--only RECIPE_ID` selects a question; `--retry-failed` records a new attempt while preserving earlier attempts. `--rerun --only RECIPE_ID` retains an additional attempt even when an earlier protocol run completed. Intended-scope labels are stored outside the agent context.

`backend/.venv/bin/python -m ledgerlens.export.investigations` prepares local static artifacts with independent DuckDB checks over the frozen Parquet file. Each run distinguishes reference checks, intended scope, typed numeric checks and the absence of human evidence-support review. Reference checks are not full-task accuracy scores. Failed or unsupported examples remain explicitly labeled.

These commands do not deploy, upload or make source/data public. The static recording viewer works from local exported JSON and has no live inference or fake typing. Release still needs the owner's explicit approval of concrete contents and destination.

## v18 repair and actual recordings

Final evidence selection uses a schema-constrained boolean ballot, rather than an array that Qwen repeatedly populated with duplicate handles. Only selected true entries become claims; the application never adds unselected claims. Completed comparisons require a cited total and requests for examples require an inspected source citation. Empty optional dimension slots normalize to absent filters before validation; nonempty original company/issue strings remain unchanged. Date overlap is rejected before native dispatch. Earlier failed and incomplete attempts remain in local checkpoints.

The native call remains observable and must match the validated planner action and arguments. This two-stage arrangement is deliberately narrow and adds latency; it is not an unconstrained agent or an accuracy guarantee. Actual request timings, budgets and provenance travel with each run.

## v20 empty-evidence contract

Development testing exposed an empty-selection format mismatch for an abstention request. Nonempty evidence still uses an explicit boolean ballot. No-evidence finalization now requires an empty claims array (and safely accepts the empty object/omitted optional claims from older recordings only when there are zero eligible references). Capability-gated questions proceed directly to the actual final model request. A completed data report still requires its relevant evidence and total.

A finish action has no tool arguments; unvalidated intermediate planner prose is discarded rather than treated as an execution event or answer. Export sanitation applies the same rule to earlier recordings. Actual native calls, validated arguments, results, durations and structured errors remain preserved. Real development guard reruns produced clarification in 4.28s and unsupported customer-denominator abstention in 6.24s; these are individual recordings, not accuracy scores.

## Public input scope

The API/CLI question entry points conservatively reject explicit requests for other products, years outside coverage, and dated natural-language windows without quarter labels or an explicit full-snapshot scope. This prevents substituting credit cards or rounding May/annual requests to a quarter. The shared analytical API/MCP functions still accept exact validated day boundaries. The compact free-text workflow currently supports explicit quarters and the whole snapshot, plus ID inspection. These input guards are outside the direct-Agent experiment and do not change its frozen v20 prompts, schemas, capability rules or cases.

### v21 safety fixes

The local runtime rejects a selected state that conflicts with one unambiguous explicit geography in the question, rather than silently calculating a different scope. It does not rewrite model arguments or claim to implement a complete natural-language parser. Tool errors are included in subsequent bounded observations as well as actual execution events. Both changes have software regression checks. The exported 60-case model comparison remains the frozen v20 study and does not measure these later changes.
