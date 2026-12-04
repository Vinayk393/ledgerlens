# Evaluation status and protocol

No reviewed real-model comparison scores have been published. Saved model investigations are development recordings, including failures and clarifications, not a held-out evaluation set. CI protocol fixtures verify software and never count as model accuracy measurements.

The intended study compares a structured filter/report workflow, Qwen3 4B and Qwen3 8B with approximately 20 development cases and 40 held-out cases. Separate question families, companies and periods where practical. Keep held-out labels out of model context/retrieval. Numeric labels use independently expressed DuckDB queries over Parquet. Human evidence-support review must remain explicitly absent until actually performed. Synthetic material is limited to labeled adversarial or fault-injection fixtures.

Report full-task success, numerical correctness, evidence support, clarification/abstention, invalid calls, latency and measured token usage, broken down by case type with representative failures. Separate deterministic workflow measurements from seeded model sampling and repeated-sampling trials. For repeated sampling report pass@3 (at least one success) and pass^3 (all three succeed). Record exact settings, uncertainty and incomplete cases. Do not aggregate an incomplete/unreviewed result set into headline scores.

The recording reference checker currently validates PostgreSQL tool output against DuckDB, intended numeric/comparison scope, actual source-record fields, existing evidence handles and typed numeric quantities. It does not establish that every sentence is semantically supported, that requested examples are complete, or that the entire task succeeded. Its output is shown per run rather than presented as an accuracy percentage.

## Implemented reproducible experiment

`backend/.venv/bin/python -m ledgerlens.evaluation.cases` freezes 60 authored specifications (20 development, 40 held-out) and independently queries expected numeric labels with DuckDB. Case generation is deterministic for a frozen Parquet input. The held-out numeric/comparison states, companies and periods are disjoint from development where practical; question templates overlap, so this is a limited domain benchmark, not a broad generalization claim. Case specifications have engineering review. No human evidence-support review is claimed.

`backend/.venv/bin/python -m ledgerlens.evaluation.experiment --models structured-workflow qwen3:4b qwen3:8b` runs sequentially, unloads each model before the next, checkpoints each prediction in ignored `data/evaluation/experiments/<configuration-hash>/`, and resumes from existing files. Models receive only the question and actual observations. The structured workflow receives explicit form filters, not natural-language interpretation. Its function never reads expected numeric labels or expected status to generate an answer. Synthetic adversarial warning text and synthetic service failures are labeled fixtures; source complaints and calculations remain real.

The fixed default seed is 42 with the recorded sampling settings. `--repeats 3` uses seeds 42, 43 and 44 and a separate configuration. Single-sample results cannot support pass@3/pass^3. Every complete prediction, including malformed-output failures, is checkpointed before moving on; scoring failures are retained as failures rather than losing the experiment.

`backend/.venv/bin/python -m ledgerlens.export.evaluations` prepares local, unpublished per-case artifacts. It withholds partial-workflow aggregate checks and all unreviewed full-task/evidence-support accuracy scores. The page exposes expected labels, actual answers, quantitative checks, actual traces, latency, measured tokens and synthetic fixture labels. Its automatic checks are narrower than full-task success. No external publication occurs.

### What the model comparison measures

The measured system includes deterministic capability gates, Pydantic validation, a schema-constrained action selector, verified native calls and application-rendered model-selected claims. In particular, clarification for absent geography/quarter/year and abstention for unavailable customer denominators are partly enforced by capability rules. Their behavior scores describe the whole pipeline, not isolated Qwen reasoning. A development-only latency probe using a soft switch and assistant prefill showed no useful speed improvement and was not adopted. Interrupted development attempts remain in local logs; held-out prompts and labels were not used to tune the runtime.

Automatic metrics separately report numeric-label correctness, citation integrity, clarification, abstention, invalid native calls/outputs, latency and measured token usage. Semantic evidence support and full-task success remain unreviewed, rather than being inferred from successful JSON validation. Median token counts cover runtime-reported completed requests; failed requests may have unreported in-flight generation. No population confidence interval is asserted for this small, authored, template-overlapping set. The software has tests for pass@3 versus pass^3 on labeled synthetic fixtures; no repeated-sampling measurement is claimed until actual three-sample experiments complete.

Timing caveat: development predictions overlapped with local compilation and browser/software checks. These are observed end-to-end latencies under variable machine contention, not a controlled hardware-performance benchmark. Clarification/abstention counters check requested outcome status; semantic correctness of each explanation remains part of the unreviewed support/task-success labels.

## Manual evidence-support review

The application does not infer human approval from a completed model run or passing software tests. Run `backend/.venv/bin/python -m ledgerlens.evaluation.reviews` after exporting results to prepare `data/evaluation/reviews.template.json`. It contains actual case/model/run IDs and null reviewer, timestamp and judgments. It is not a completed review.

A reviewer can copy this to `data/evaluation/reviews.json`, fill only cases they actually inspected, and leave other entries null. For each inspected case, verify the requested scope and behavior, arithmetic, whether every selected claim is supported by its resolved evidence, whether examples are relevant and nonrepresentative, and whether unsupported conclusions/quotes were avoided. Supply a reviewer identity, timezone-qualified timestamp, task-success decision, evidence-support label, and concise support/failure note. Do not inspect or score private model reasoning.

Reviews are bound to the case-manifest checksum and exact prediction run ID. Stale annotations cannot attach to a new model attempt. Null templates and incomplete annotations count as unreviewed. The exporter shows per-case annotations when supplied and releases aggregate task/evidence-support scores only after all 60 predictions and reviews for that workflow exist. There are currently no completed human reviews; no identities or approvals have been filled by the implementation.

## Historical protocol boundary

The fixed-set 4B/8B comparison records `ledgerlens-native-v20`. The shipped local runtime advances to v21 to include structured tool errors in subsequent model observations; v20 already recorded those errors in execution traces. The exported study is explicitly pinned to v20, including its failures. Its results do not measure the v21 change. A synthetic protocol regression verifies error propagation in v21; it is a software check, not real-model accuracy evidence.

Running the evaluation command from the current checkout creates/resumes a new v21 configuration. It does not overwrite v20 checkpoints. The public exporter deliberately selects `RECORDED_STUDY_VERSION` in `export/evaluations.py`; updating the public comparison is an explicit reviewed change after the replacement study is complete. Individual configuration downloads identify the actual protocol for every displayed workflow.
