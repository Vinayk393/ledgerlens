import SiteHeader from "@/components/site-header";
import index from "@/public/data/index.json";
export const metadata = { title: "Data and methods — LedgerLens" };
export default function Page() {
  return (
    <>
      <SiteHeader active="methodology" />
      <main id="main" className="workspace reading-page">
        <div className="page-intro">
          <h1>Data and methods</h1>
          <p className="subtitle">
            A frozen source, explicit calculations, inspectable evidence.
          </p>
        </div>
        <section className="architecture-strip" aria-labelledby="architecture-title">
          <div><p className="eyebrow">System architecture</p><h2 id="architecture-title">One frozen data path, two independent query paths.</h2></div>
          <ol className="architecture-flow">
            <li><strong>HTTPX</strong><span>bounded CFPB CSV retrieval</span></li>
            <li><strong>Polars / Parquet</strong><span>audit + preparation</span></li>
            <li><strong>PostgreSQL</strong><span>application queries</span></li>
            <li><strong>DuckDB</strong><span>independent reconciliation</span></li>
            <li><strong>FastAPI / MCP / Ollama</strong><span>bounded analytical tools</span></li>
            <li><strong>Static Next.js</strong><span>public aggregate export</span></li>
          </ol>
          <p className="muted">PostgreSQL and DuckDB query the same frozen snapshot independently; the browser receives selected aggregates and bounded records, never the full raw database.</p>
        </section>
        <section className="analysis-section">
          <h2>Coverage and provenance</h2>
          <p>
            This snapshot contains{" "}
            {index.snapshot.row_count.toLocaleString("en-US")} CFPB complaints
            under the exact original product label “Credit card”, received from
            January 1, 2024 through December 31, 2025. Coverage is national;
            state and company filters preserve original source labels.
          </p>
          <p>
            {index.snapshot.missing_state.toLocaleString("en-US")} records have
            missing state. They remain in national counts and can be selected
            explicitly as missing geography.
          </p>
          <p className="notice">
            <strong>Narratives are unavailable.</strong> The CFPB removed
            complaint narratives in September 2026. This snapshot has no
            narrative text. Missing text does not establish that the original
            complainant withheld consent.
          </p>
          <p>
            Four bounded CSV exports were reconciled against their API counts.
            Actual upstream upper dates were inclusive, contrary to the API
            description. Preparation verified and removed{" "}
            {index.snapshot.exact_overlap_rows_removed} identical
            boundary-overlap records and excluded{" "}
            {index.snapshot.outside_scope_rows_removed} records outside the
            selected dates. Original company and issue labels were not merged.
          </p>
          <p>
            Snapshot:{" "}
            <span className="mono break">{index.snapshot.snapshot_id}</span>
          </p>
          <a href="/data/index.json" download>
            Download source URLs, checksums, row counts and retrieval times
          </a>
        </section>
        <section className="analysis-section">
          <h2>Metric definitions</h2>
          <dl className="calculation">
            <dt>Count</dt>
            <dd>
              Distinct complaint identifiers received in a date window. Local
              windows include the start date and exclude the end date.
            </dd>
            <dt>Issue share</dt>
            <dd>
              Issue count divided by all complaints matching the same filters
              and period. Undefined when that denominator is zero.
            </dd>
            <dt>Absolute change</dt>
            <dd>Period B count minus period A count.</dd>
            <dt>Percentage change</dt>
            <dd>100 × (B − A) / A. Undefined when A is zero.</dd>
            <dt>Issue contribution</dt>
            <dd>
              Issue count in B minus issue count in A. Contributions across all
              original categories sum to the total difference. This is an
              additive description, not a causal attribution.
            </dd>
          </dl>
        </section>
        <section className="analysis-section">
          <h2>What these records can support</h2>
          <p>
            Complaint volume is not a customer complaint rate, a measure of
            company quality, or proof of causation. Company size, customer
            counts, market share, reporting behavior and database coverage can
            all affect observed counts. The database is not a representative
            sample of all consumers’ experiences.
          </p>
          <p>
            {index.evidence_selection} Examples illustrate classifications and
            available response fields. They do not establish prevalence or
            independently verify reported experiences.
          </p>
        </section>
        <section className="analysis-section">
          <h2>Local models and recorded runs</h2>
          <p>
            Free-text investigations use local Ollama with Qwen3 4B initially.
            The loop permits only validated analytical functions, enforces
            call/context/token/time budgets and rejects nonexistent evidence
            references. Each saved run records the actual model digest,
            quantization, runtime, prompt version, settings, memory report and
            execution events.
          </p>
          <p>
            Private model reasoning is discarded. The Execution view shows
            observable calls, arguments, results, timing and errors. A “Saved
            model run” is a recording; changing its analysis opens manual
            exploration without carrying over the answer.
          </p>
          <p>
            The static site reads exported artifacts and has no dependency on a
            laptop, database or model service. Its development recordings do not
            constitute an accuracy evaluation.
          </p>
        </section>
        <section className="analysis-section">
          <h2>Source documentation</h2>
          <div className="method-links">
            <a
              href="https://www.consumerfinance.gov/data-research/consumer-complaints/"
              target="_blank"
              rel="noreferrer"
            >
              CFPB database
            </a>
            <a
              href="https://cfpb.github.io/api/ccdb/release-notes.html"
              target="_blank"
              rel="noreferrer"
            >
              CFPB release notes
            </a>
            <a
              href="https://cfpb.github.io/api/ccdb/fields.html"
              target="_blank"
              rel="noreferrer"
            >
              Field reference
            </a>
          </div>
        </section>
      </main>
    </>
  );
}
