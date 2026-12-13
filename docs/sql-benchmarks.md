# PostgreSQL & DuckDB SQL Benchmarks

Measured against frozen snapshot `cfpb-2024-2025-2737cb4ab976` (**165,967** rows in PostgreSQL 17.7 and Parquet/DuckDB).

## 1. PostgreSQL `EXPLAIN (ANALYZE, BUFFERS)` Before vs. After Alembic `0002`

Migration `0002` adds composite B-tree indexes `(snapshot_id, state, date_received)`, `(snapshot_id, company, date_received)`, `(snapshot_id, issue, date_received)`, `(snapshot_id, date_received, complaint_id)` and `pg_trgm` GIN indexes on `company` and `issue`.

| Query | Before (`0001`) ms | After (`0002`) ms | Speedup | Plan Change |
|---|---:|---:|---:|---|
| `state_quarter_filter` | 3.756 | 1.390 | 2.7x | `Sort -> Aggregate -> Bitmap Heap Scan` -> `Sort -> Aggregate -> Index Scan` |
| `company_date_filter` | 2.605 | 0.267 | 9.76x | `Aggregate -> Bitmap Heap Scan -> BitmapAnd` -> `Aggregate -> Index Only Scan` |
| `trgm_company_ilike` | 0.225 | 0.219 | 1.03x | `Limit -> Incremental Sort -> Index Scan` -> `Limit -> Incremental Sort -> Index Scan` |
| `keyset_cursor_page` | 0.128 | 0.040 | 3.2x | `Limit -> Incremental Sort -> Index Scan` -> `Limit -> Index Scan` |

## 2. PostgreSQL vs. DuckDB Analytical Aggregations

| Analytical Query | PostgreSQL (ms) | DuckDB (ms) | DuckDB Speedup |
|---|---:|---:|---:|
| `rollup_state_issue` | 27.147 | 4.464 | 6.08x |
| `monthly_company_top20` | 77.326 | 8.540 | 9.05x |
| `ca_q2_vs_q3_2025_by_issue` | 3.538 | 2.965 | 1.19x |
