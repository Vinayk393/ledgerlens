# Architecture

The local Python application ingests bounded CFPB CSV exports, validates scope and completeness, writes a frozen Parquet snapshot, and imports it transactionally into PostgreSQL. A composite `(snapshot_id, complaint_id)` primary key and conflict-safe inserts make repeated imports idempotent. Alembic owns schema changes.

`ledgerlens.tools` supplies Pydantic argument models and shared parameterized SQLAlchemy functions. FastAPI, the native Ollama loop, and the official MCP Python SDK v1 stdio adapter all dispatch these functions. No model can provide SQL. Group fields are enum allowlists, limits are bounded, comparisons require matching dimensions and nonoverlapping date windows. Local dates always include start and exclude end.

Every result carries a snapshot, normalized filters, metric definitions, rows, denominators, warnings and stable content-derived evidence handles. Handles resolve to application-owned results; the agent rejects unknown references. This proves referential existence, not semantic support for every model sentence. Evidence-support review remains required before publication.

DuckDB queries Parquet with independently expressed SQL. It does not import the analytical implementation. Integration checks compare PostgreSQL and DuckDB totals, shares, differences and every exported geography aggregate cell.

The public Next.js application is an App Router static export. Its browser fetches a small dimension/provenance index and one aggregate geography shard. ECharts draws SVG charts; tables expose the underlying values. Radix supplies focus-managed modal and drawer behavior. Geist is bundled locally by the `geist` package, without runtime font requests. Public exploration never calls FastAPI, PostgreSQL or Ollama. The full raw complaint database is not shipped to browsers.

The local agent is a bounded explicit Ollama native-tool loop, restricted to qwen3:4b / qwen3:8b with one LedgerLens run at a time and no other loaded model. It records model digest, quantization, runtime, context, generation settings, prompt hash/version, request timing, measured token counts, runtime-reported model memory, tool arguments/results/timing/errors, and structured final claims. Private thinking fields are never persisted. Checkpoints and database events capture actual execution only. Closing a client cancels its HTTP request; server-side GPU cancellation depends on Ollama.

Investigations and real-model evaluations remain unpublished until validated and reviewed. Status artifacts explicitly distinguish no results from zero accuracy. CI fixture tests are software checks, not model measurements.
