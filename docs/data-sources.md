# CFPB snapshot provenance

Source: [CFPB Consumer Complaint Database](https://www.consumerfinance.gov/data-research/consumer-complaints/), [API](https://cfpb.github.io/api/ccdb/), [field reference](https://cfpb.github.io/api/ccdb/fields.html), [OpenAPI source](https://raw.githubusercontent.com/cfpb/ccdb5-api/main/swagger-config.yaml). Retrieved December 3, 2026. Exact UTC retrieval times, URLs, filters, hashes and partition counts are in [snapshot-manifest.json](snapshot-manifest.json).

## Label audit

A small all-product API response was fetched first, followed by a 20-record exact-product sample. The date-scoped product aggregation included `Credit card`, with sub-products `General-purpose credit card or charge card` and `Store credit card`. No historical `Credit card or prepaid card` product bucket was returned for the selected dates. Extraction uses only the exact original `Credit card` label. The product aggregation is a faceted aggregation, not the filtered result count; counts reconcile to `hits.total` and the full CSV partitions instead.

The current CSV has 15 columns. Complaint ID is a string key, source timestamps are reduced to their published UTC calendar date, and original issue, sub-issue, company and geography labels are retained. Textual `None` and empty source values are represented as null in normalized storage. ZIP and tags remain in ignored raw downloads and are excluded from the public field allowlist. Company response and public response are separate fields.

## Two important observed source changes

The [September 2026 release notes](https://cfpb.github.io/api/ccdb/release-notes.html) say narratives were removed. The sample and all four CSV exports contain no narrative field. All 165,967 normalized narratives are null with a snapshot-wide unavailable-source warning. A null here does not establish that the original complainant withheld consent. Consent is also absent. No synthetic narrative or inferred quote is substituted. Narrative search returns an explicit unsupported result. Future narrative work requires a separately sourced, provenance-checked archive and a new snapshot.

The current OpenAPI document describes `date_received_max` as exclusive. Actual returned records include that entire date. Four six-month exports therefore overlap on three boundary days. Preparation reconciles each raw CSV against its own exact API count, verifies overlapping records are identical in every retained field, removes 631 exact duplicate boundary records, and excludes 179 out-of-scope records on January 1, 2026. The resulting local snapshot uses [2024-01-01, 2026-01-01) and contains 165,967 unique complaint IDs; 637 have missing state. The initial date query ending 2025-12-31 also returned 165,967, independently confirming the final scope count at acquisition time.

## Reproduction and freezing

Run `python -m ledgerlens.ingestion.fetch`, then `python -m ledgerlens.ingestion.prepare` in the locked backend environment. Four partitions each remain below the upstream 100,000 CSV export cap. Two concurrent requests maximum, one-second delay before export, 20-second connection and 180-second request timeouts, at most three attempts for transient transport/429/5xx failures. Access-denied responses are never retried. Cache integrity is checked before reuse.

Raw bytes and their sidecars remain ignored under data/raw. Exact recreation of this frozen version requires these cached bytes (or an archive with matching checksums); rerunning against a changed upstream creates a new version, not an identical historical snapshot. The Parquet checksum, partition checksums, schema version and resulting row count are committed as metadata. No claim that a sample or truncated response is complete is made.

## Category review

The implementation uses an identity mapping for all 15 original issue labels, listed in the snapshot manifest. No company names or historical categories are merged, and no semantic normalization was applied. The mapping table records that decision. This is a preservation decision, not a claim of external human taxonomy approval.

## Public exports

Monthly × company × original-issue counts are sharded by exact geography, plus a separately computed national shard. Every company and issue combination is supported by the full aggregate cube; quarters are limited to the eight complete quarters in 2024–2025. Missing geography has its own shard and is included in national counts.

Examples are at most two most-recent records per quarter/issue/geography, with complaint ID as tie breaker. This deterministic, nonrandom selection is not representative; company-filtered examples can be absent despite nonzero complete counts. No narratives, ZIP codes, tags or inferred personal details are exported. Aggregate sizes and checksums are in public/data/index.json: largest geography shard 274,965 bytes, California 151,586 bytes / 22,607 gzip bytes at initial export.

Complaint volume is not a customer complaint rate, company-quality measure or proof of causation. CFPB complaints are not a statistical sample of all consumers' experiences.
