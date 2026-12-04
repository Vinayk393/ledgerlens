# Resume the local 8B evaluation

The fixed comparison is checkpointed in `data/evaluation/experiments/a23407e7f51678a3`. Its Qwen3 4B run is complete. Some 8B predictions have a recorded Ollama `ConnectError` because the local service exited. The prediction files for those connection failures have been removed so the runner can retry them; successful predictions remain and completed checkpoints are skipped.

1. Start Ollama from Applications and wait for `curl http://127.0.0.1:11434/api/version` to return a version.
2. Run `backend/.venv/bin/python work/v20-resume/run.py --models qwen3:4b qwen3:8b` from the repository root. The wrapper loads the v20 `protocol.py` and `runtime.py` files extracted from Git revision `0d1d9a5`; this retains the original experiment ID and skips fully checkpointed 4B cases. The current v21 application source is unchanged. The runner checks that one model is loaded at a time.
3. When all 60 predictions per model are complete, run `backend/.venv/bin/python -m ledgerlens.export.evaluations` and `scripts/local.sh build`.
4. Run backend tests, static browser tests, and refresh the release manifest.

The exporter omits automatic aggregate measurements for incomplete 8B data. Full-task success and human evidence-support scores remain withheld until genuinely reviewed.
