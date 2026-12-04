"use client";
import { useEffect, useState, useMemo, useCallback, useRef } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import dynamic from "next/dynamic";
import {
  analyze,
  defaults,
  fromURL,
  query,
  quarter,
  periodLabel,
  dateRange,
  download,
  fmt,
  signed,
  type Filters,
  type Index,
  type Shard,
  type Example,
} from "@/lib/data";
import FiltersForm, { stateName } from "./filters";
import IssueRanking from "./issue-ranking";
import SiteHeader from "./site-header";
const Chart = dynamic(() => import("./chart"), {
  ssr: false,
  loading: () => <p>Loading chart module…</p>,
});
export default function Explore() {
  const [index, setIndex] = useState<Index | null>(null),
    [shard, setShard] = useState<Shard | null>(null),
    [applied, setApplied] = useState<Filters>(defaults),
    [draft, setDraft] = useState<Filters>(defaults),
    [busy, setBusy] = useState(true),
    [error, setError] = useState(""),
    [filtersOpen, setFiltersOpen] = useState(false),
    [metric, setMetric] = useState<string | null>(null),
    [record, setRecord] = useState<Example | null>(null),
    [search, setSearch] = useState(""),
    [page, setPage] = useState(0);
  const cache = useRef<Record<string, Shard>>({});
  const seq = useRef(0);
  const apply = useCallback(async (f: Filters, idx: Index, push = true) => {
    if (f.a === f.b) {
      setError("Choose two different, nonoverlapping comparison quarters.");
      return;
    }
    const request = ++seq.current;
    setBusy(true);
    setError("");
    try {
      let data = cache.current[f.state];
      if (!data) {
        const response = await fetch(
          `/data/shards/${encodeURIComponent(f.state)}.json`,
        );
        if (!response.ok)
          throw Error(
            "The geography export could not be loaded. Please retry.",
          );
        data = await response.json();
        if (data.snapshot_id !== idx.snapshot.snapshot_id)
          throw Error("Snapshot mismatch. Reload to get a consistent export.");
        cache.current[f.state] = data;
      }
      if (request !== seq.current) return;
      setShard(data);
      setApplied(f);
      setDraft(f);
      setPage(0);
      setSearch("");
      setFiltersOpen(false);
      if (push) window.history.pushState({}, "", `?${query(f)}`);
    } catch (e) {
      if (request === seq.current)
        setError(e instanceof Error ? e.message : "Unable to load data.");
    } finally {
      if (request === seq.current) setBusy(false);
    }
  }, []);
  useEffect(() => {
    let active = true;
    fetch("/data/index.json")
      .then((r) => {
        if (!r.ok) throw Error("Snapshot index unavailable. Reload to retry.");
        return r.json();
      })
      .then((idx: Index) => {
        if (active) {
          setIndex(idx);
          void apply(fromURL(idx), idx, false);
        }
      })
      .catch((e) => {
        setError(e.message);
        setBusy(false);
      });
    return () => {
      active = false;
    };
  }, [apply]);
  useEffect(() => {
    const back = () => {
      if (index) void apply(fromURL(index), index, false);
    };
    window.addEventListener("popstate", back);
    return () => window.removeEventListener("popstate", back);
  }, [index, apply]);
  const result = useMemo(
    () => (index && shard ? analyze(index, shard, applied) : null),
    [index, shard, applied],
  );
  const issueClick = useCallback(
    (issue: string) => {
      if (index) void apply({ ...applied, issue }, index);
    },
    [index, apply, applied],
  );
  const trend = useMemo(
    () => ({
      grid: { left: 58, right: 36, top: 26, bottom: 42 },
      media: [
        {
          query: { maxWidth: 500 },
          option: { xAxis: { axisLabel: { interval: 5 } } },
        },
        {
          query: { minWidth: 501, maxWidth: 850 },
          option: { xAxis: { axisLabel: { interval: 3 } } },
        },
        {
          query: { minWidth: 851 },
          option: { xAxis: { axisLabel: { interval: 1 } } },
        },
      ],
      tooltip: {
        trigger: "axis",
        className: "chart-tooltip",
        formatter: (
          items: {
            axisValueLabel: string;
            seriesName: string;
            marker: string;
            data: number | null;
          }[],
        ) => {
          const present = items.filter((item) => typeof item.data === "number");
          const item =
            present.find((item) => item.seriesName !== "All months") ??
            present[0];
          if (!item) return "";
          return `${item.axisValueLabel}<br/>${item.marker}${item.seriesName === "All months" ? "Complaints received" : item.seriesName}: <strong>${fmt(item.data!)}</strong>`;
        },
      },
      xAxis: {
        type: "category",
        boundaryGap: false,
        data: result?.monthly.map((r) => r.month),
        axisLabel: {
          fontSize: 14,
          margin: 14,
          formatter: (v: string) =>
            new Date(v + "-02").toLocaleDateString("en-US", {
              month: "short",
              year: "2-digit",
            }),
          hideOverlap: true,
        },
        axisLine: { lineStyle: { color: "#DFE5EB" } },
        axisTick: { show: false },
      },
      yAxis: {
        type: "value",
        min: 0,
        splitNumber: 4,
        splitLine: { lineStyle: { color: "#E8EDF1" } },
        axisLabel: { fontSize: 14, formatter: (v: number) => fmt(v) },
      },
      series: [
        {
          name: "All months",
          type: "line",
          data: result?.monthly.map((r) => r.count),
          symbolSize: 4,
          itemStyle: { color: "#8B9BAB" },
          lineStyle: { width: 1.5, color: "#8B9BAB" },
        },
        {
          name: `A · ${periodLabel(applied.a)}`,
          type: "line",
          data: result?.monthly.map((r) =>
            quarter(r.month) === applied.a ? r.count : null,
          ),
          connectNulls: false,
          symbolSize: 7,
          itemStyle: { color: "#203D59" },
          lineStyle: { width: 3, color: "#203D59" },
        },
        {
          name: `B · ${periodLabel(applied.b)}`,
          type: "line",
          data: result?.monthly.map((r) =>
            quarter(r.month) === applied.b ? r.count : null,
          ),
          connectNulls: false,
          symbolSize: 7,
          symbol: "rect",
          itemStyle: { color: "#6888A5" },
          lineStyle: { width: 3, type: "dashed", color: "#6888A5" },
        },
      ],
    }),
    [result, applied],
  );
  const filterForm = index ? (
    <FiltersForm
      index={index}
      draft={draft}
      setDraft={setDraft}
      busy={busy}
      unapplied={JSON.stringify(draft) !== JSON.stringify(applied)}
      onApply={() => void apply(draft, index)}
      onReset={() => void apply(defaults, index)}
    />
  ) : null;
  const evidence =
    result?.examples.filter((r) =>
      `${r.complaint_id} ${r.company} ${r.issue}`
        .toLowerCase()
        .includes(search.toLowerCase()),
    ) ?? [];
  const periodText =
    applied.a.slice(0, 4) === applied.b.slice(0, 4)
      ? `${applied.a.slice(5)} and ${applied.b.slice(5)} ${applied.a.slice(0, 4)}`
      : `${applied.a.slice(5)} ${applied.a.slice(0, 4)} and ${applied.b.slice(5)} ${applied.b.slice(0, 4)}`;
  const exportCSV = () => {
    if (!index || !result) return;
    const quote = (v: unknown) => `"${String(v ?? "").replaceAll('"', '""')}"`;
    const header = [
      "snapshot_id",
      "geography",
      "month",
      "company",
      "issue",
      "count",
      "period",
      "period_a",
      "period_b",
      "shard_sha256",
    ];
    const rows = result.selected
      .filter((r) =>
        [applied.a, applied.b].includes(quarter(index.months[r[0]])),
      )
      .map((r) => [
        index.snapshot.snapshot_id,
        applied.state,
        index.months[r[0]],
        index.companies[r[1]],
        index.issues[r[2]],
        r[3],
        quarter(index.months[r[0]]) === applied.a ? "A" : "B",
        applied.a,
        applied.b,
        index.shards[applied.state].sha256,
      ]);
    download(
      "ledgerlens-filtered-aggregates.csv",
      [header, ...rows].map((r) => r.map(quote).join(",")).join("\r\n"),
    );
  };
  return (
    <>
      <SiteHeader active="explore" />
      <main id="main" className="workspace">
        <div className="page-intro">
          <h1>Credit-card complaints</h1>
          <p className="subtitle">
            {stateName(applied.state)} · {periodText}
          </p>
          {result && (
            <p className="finding">
              {result.difference > 0 ? (
                <>
                  Recorded complaints increased by{" "}
                  <strong>{fmt(result.difference)}</strong>, from{" "}
                  {fmt(result.a)} to {fmt(result.b)}.
                </>
              ) : result.difference < 0 ? (
                <>
                  Recorded complaints decreased by{" "}
                  <strong>{fmt(Math.abs(result.difference))}</strong>, from{" "}
                  {fmt(result.a)} to {fmt(result.b)}.
                </>
              ) : (
                <>
                  Recorded complaints were unchanged, at {fmt(result.a)} in each
                  period.
                </>
              )}
            </p>
          )}
        </div>
        <div className="desktop-filters">{filterForm}</div>
        <div className="mobile-tools">
          <button onClick={() => setFiltersOpen(true)}>Analysis filters</button>
          <button onClick={exportCSV} disabled={!result || busy}>
            Export CSV
          </button>
        </div>
        {error && (
          <div role="alert" className="error">
            {error}
            <button
              onClick={() =>
                index ? void apply(draft, index) : window.location.reload()
              }
            >
              Retry
            </button>
            <button onClick={() => index && void apply(defaults, index)}>
              Reset filters
            </button>
          </div>
        )}
        {busy && (
          <p role="status" className="loading-status">
            Loading snapshot aggregates…
          </p>
        )}
        {index && result && (
          <div aria-busy={busy} className={busy ? "loading-content" : ""}>
            <div className="analysis-context">
              <div className="applied" aria-label="Applied filters">
                <span>Applied:</span>
                {(["state", "company", "issue"] as const)
                  .filter((k) => applied[k])
                  .map((k) => (
                    <button
                      key={k}
                      onClick={() =>
                        void apply(
                          { ...applied, [k]: k === "state" ? "ALL" : "" },
                          index,
                        )
                      }
                      aria-label={`Remove ${k} filter`}
                    >
                      {k === "state" ? stateName(applied[k]) : applied[k]}{" "}
                      <span aria-hidden="true">×</span>
                    </button>
                  ))}
              </div>
              <button
                className="desktop-export"
                onClick={exportCSV}
                disabled={busy}
              >
                Export CSV
              </button>
            </div>
            <section
              className="comparison-summary"
              aria-label="Comparison summary"
            >
              <div className="primary-change">
                <span>Change in recorded complaints</span>
                <strong>{signed(result.difference)}</strong>
                <span>
                  complaints · {periodLabel(applied.b)} minus{" "}
                  {periodLabel(applied.a)}
                </span>
              </div>
              <div className="supporting-values">
                <dl>
                  <div>
                    <dt>Period A · {periodLabel(applied.a)}</dt>
                    <dd>{fmt(result.a)}</dd>
                  </div>
                  <div>
                    <dt>Period B · {periodLabel(applied.b)}</dt>
                    <dd>{fmt(result.b)}</dd>
                  </div>
                  <div>
                    <dt>Change relative to period A</dt>
                    <dd>
                      {result.percentage === null
                        ? "Not defined"
                        : `${result.percentage > 0 ? "+" : ""}${result.percentage.toFixed(1)}%`}
                    </dd>
                  </div>
                </dl>
                <details className="summary-calculation">
                  <summary>See calculation</summary>
                  <dl className="calculation">
                    <dt>Period A</dt>
                    <dd>
                      {fmt(result.a)} distinct complaint IDs,{" "}
                      {dateRange(applied.a).start} ≤ date &lt;{" "}
                      {dateRange(applied.a).end}.
                    </dd>
                    <dt>Period B</dt>
                    <dd>
                      {fmt(result.b)} distinct complaint IDs,{" "}
                      {dateRange(applied.b).start} ≤ date &lt;{" "}
                      {dateRange(applied.b).end}.
                    </dd>
                    <dt>Absolute change</dt>
                    <dd>
                      {fmt(result.b)} − {fmt(result.a)} ={" "}
                      {signed(result.difference)} complaints.
                    </dd>
                    <dt>Percentage change</dt>
                    <dd>
                      {result.a
                        ? `100 × (${result.b} − ${result.a}) / ${result.a} = ${result.percentage?.toFixed(4)}%`
                        : "Not defined: the period A denominator is zero."}
                    </dd>
                    <dt>Filters and denominators</dt>
                    <dd>
                      {stateName(applied.state)} ·{" "}
                      {applied.company || "All companies"} ·{" "}
                      {applied.issue || "All issues"}. Shares divide issue
                      counts by all matching complaints in the same period: A ={" "}
                      {fmt(result.a)}, B = {fmt(result.b)}. Includes records
                      without narratives.
                    </dd>
                  </dl>
                  <p>
                    Snapshot provenance and the supporting aggregate download
                    are in <a href="#data-methods">Data and methods</a>.
                  </p>
                </details>
              </div>
            </section>
            <p className="definition">
              These are recorded complaint volumes—not customer complaint rates,
              measures of company quality, or evidence of causation.
            </p>
            {result.a + result.b === 0 ? (
              <section className="analysis-section empty">
                <h2>No complaints match these periods and filters</h2>
                <p>Try another company, issue, geography, or quarter.</p>
                <button onClick={() => void apply(defaults, index)}>
                  Reset filters
                </button>
              </section>
            ) : (
              <>
                <section
                  className="analysis-section trend-section"
                  aria-labelledby="trend-heading"
                >
                  <div className="section-title">
                    <div>
                      <h2 id="trend-heading">Monthly complaint volume</h2>
                      <p>Complaints received · January 2024–December 2025</p>
                    </div>
                    <div
                      className="legend"
                      aria-label="Selected comparison periods"
                    >
                      <span>
                        <i className="period-a" />A · {applied.a.slice(5)}{" "}
                        {applied.a.slice(0, 4)}
                      </span>
                      <span>
                        <i className="period-b" />B · {applied.b.slice(5)}{" "}
                        {applied.b.slice(0, 4)}
                      </span>
                    </div>
                  </div>
                  <Chart
                    option={trend}
                    label={`Monthly complaint counts for ${stateName(applied.state)}. Period A is ${periodLabel(applied.a)}, shown as a solid navy line with circles; period B is ${periodLabel(applied.b)}, shown as a dashed muted blue line with squares. Equivalent values are in the monthly data table.`}
                    height={320}
                  />
                  <details className="data-table-disclosure">
                    <summary>View monthly data table</summary>
                    <div className="table-scroll">
                      <table>
                        <caption>
                          Counts under the applied geography, company and issue
                          filters
                        </caption>
                        <thead>
                          <tr>
                            <th>Month</th>
                            <th>Comparison period</th>
                            <th>Complaints received</th>
                          </tr>
                        </thead>
                        <tbody>
                          {result.monthly.map((r) => (
                            <tr key={r.month}>
                              <td>{r.month}</td>
                              <td>
                                {quarter(r.month) === applied.a
                                  ? "A"
                                  : quarter(r.month) === applied.b
                                    ? "B"
                                    : "Outside comparison"}
                              </td>
                              <td>{fmt(r.count)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </details>
                </section>
                <section
                  className="analysis-section"
                  aria-labelledby="issues-heading"
                >
                  <div className="section-title">
                    <div>
                      <h2 id="issues-heading">
                        Which issues account for the change?
                      </h2>
                      <p>
                        {periodLabel(applied.b)} minus {periodLabel(applied.a)}{" "}
                        · Largest absolute differences first
                      </p>
                    </div>
                  </div>
                  <IssueRanking
                    rows={result.rows}
                    total={result.difference}
                    onSelect={issueClick}
                    onCalculation={setMetric}
                  />
                </section>
              </>
            )}
            <section
              className="analysis-section evidence"
              aria-labelledby="evidence-heading"
            >
              <div className="section-title">
                <div>
                  <h2 id="evidence-heading">Complaint evidence</h2>
                  <p>
                    <strong>
                      {fmt(result.a + result.b)} matching complaints
                    </strong>{" "}
                    in the complete aggregate data.
                    <br />
                    {result.examples.length} selected examples available in this
                    public export
                    {search ? `; ${evidence.length} match your search` : "."}
                  </p>
                </div>
                <label className="search">
                  <span>Search selected examples</span>
                  <input
                    type="search"
                    placeholder="Complaint ID, company or issue"
                    value={search}
                    onChange={(e) => {
                      setSearch(e.target.value);
                      setPage(0);
                    }}
                  />
                </label>
              </div>
              <p className="notice">
                <strong>Narratives unavailable.</strong> CFPB removed narrative
                text in September 2026. These records retain reported issue
                categories and company-response fields.
              </p>
              <div className="table-scroll">
                <table>
                  <caption className="sr-only">
                    Selected complaint records. Select a complaint ID to inspect
                    the source fields.
                  </caption>
                  <thead>
                    <tr>
                      <th>Received</th>
                      <th>Complaint ID</th>
                      <th>Company and reported issue</th>
                      <th className="response-column">Company response</th>
                    </tr>
                  </thead>
                  <tbody>
                    {evidence.slice(page * 8, page * 8 + 8).map((r) => (
                      <tr key={r.complaint_id} onClick={() => setRecord(r)}>
                        <td className="date-cell">
                          <time dateTime={r.date_received}>
                            {r.date_received}
                          </time>
                        </td>
                        <td>
                          <button
                            className="record-link"
                            aria-label={`Open complaint ${r.complaint_id}`}
                            onClick={() => setRecord(r)}
                          >
                            {r.complaint_id}
                          </button>
                        </td>
                        <td>
                          <strong className="company-name">{r.company}</strong>
                          <span className="issue-name">{r.issue}</span>
                        </td>
                        <td className="response-column">
                          {r.company_response ?? "Not provided"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {!evidence.length && (
                <p className="empty">
                  No selected examples match. Aggregate counts are complete; the
                  examples are a bounded selection, so their absence does not
                  imply that no complaints exist.
                </p>
              )}
              <div className="pagination">
                <span>
                  Showing {evidence.length ? page * 8 + 1 : 0}–
                  {Math.min((page + 1) * 8, evidence.length)} of{" "}
                  {evidence.length} selected examples
                </span>
                <div>
                  <button
                    disabled={page === 0}
                    onClick={() => setPage(page - 1)}
                  >
                    Previous
                  </button>
                  <button
                    disabled={(page + 1) * 8 >= evidence.length}
                    onClick={() => setPage(page + 1)}
                  >
                    Next
                  </button>
                </div>
              </div>
              <details className="data-table-disclosure">
                <summary>How the examples were selected</summary>
                <p>{index.evidence_selection}</p>
                <p>
                  Examples illustrate recorded classifications. They do not
                  establish prevalence or verify the reported experience.
                </p>
              </details>
            </section>
            <section className="methods-section" id="data-methods">
              <details>
                <summary>Data and methods</summary>
                <p>
                  One frozen snapshot of {fmt(index.snapshot.row_count)} CFPB
                  complaints under the original product label “Credit card”,
                  received from January 1, 2024 through December 31, 2025.
                  Original company and issue labels are preserved.{" "}
                  {fmt(index.snapshot.missing_state)} records have missing
                  geography, retained explicitly in national counts.
                </p>
                <p>
                  Counts are distinct complaint identifiers. All local date
                  windows include the start and exclude the end. Issue shares
                  use all matching complaints in each period; the percentage
                  change uses period A as its denominator and is undefined when
                  A is zero.
                </p>
                <p>
                  The CFPB database is not a representative sample of consumers.
                  Complaint volumes are not customer complaint rates,
                  company-quality measures, or proof of causation. Narrative
                  examples are unavailable in this snapshot.
                </p>
                <dl className="calculation">
                  <dt>Snapshot</dt>
                  <dd className="break">{index.snapshot.snapshot_id}</dd>
                  <dt>Current aggregate shard</dt>
                  <dd>
                    {fmt(index.shards[applied.state].bytes)} bytes uncompressed
                    · {fmt(index.shards[applied.state].gzip_bytes)} bytes
                    gzipped
                  </dd>
                  <dt>SHA-256</dt>
                  <dd className="break mono">
                    {index.shards[applied.state].sha256}
                  </dd>
                </dl>
                <div className="method-links">
                  <a href={`/data/shards/${applied.state}.json`} download>
                    Download supporting aggregates
                  </a>
                  <a
                    href="/data/index.json"
                    download="ledgerlens-snapshot.json"
                  >
                    Download snapshot metadata
                  </a>
                  <a
                    href="https://cfpb.github.io/api/ccdb/release-notes.html"
                    target="_blank"
                    rel="noreferrer"
                  >
                    CFPB release notes
                  </a>
                </div>
              </details>
            </section>
            <footer>
              <span>LedgerLens</span>
              <p>Explore consumer-finance complaints. Check every claim.</p>
            </footer>
          </div>
        )}
      </main>
      <Dialog.Root open={filtersOpen} onOpenChange={setFiltersOpen}>
        <Dialog.Portal>
          <Dialog.Overlay className="overlay" />
          <Dialog.Content className="drawer filter-drawer">
            <Dialog.Title>Analysis filters</Dialog.Title>
            <Dialog.Description>
              Choose filters, then apply to update the analysis.
            </Dialog.Description>
            <Dialog.Close className="close" aria-label="Close filters">
              ×
            </Dialog.Close>
            {filterForm}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
      <Dialog.Root
        open={metric !== null}
        onOpenChange={(v) => {
          if (!v) setMetric(null);
        }}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="overlay" />
          <Dialog.Content className="modal">
            <Dialog.Title>{metric}</Dialog.Title>
            <Dialog.Close className="close" aria-label="Close calculation">
              ×
            </Dialog.Close>
            <Dialog.Description>
              {["Investigations", "Evaluation", "Methodology"].includes(
                metric ?? "",
              )
                ? "Project status and methodology"
                : "Calculation and reproducible evidence"}
            </Dialog.Description>
            {metric === "Investigations" ? (
              <>
                <p>No validated saved model runs are published yet.</p>
                <p>
                  Recorded runs will include real execution events, model
                  settings and evidence references. No inference is being
                  simulated.
                </p>
              </>
            ) : metric === "Evaluation" ? (
              <>
                <p>
                  No reviewed real-model evaluation results have been published.
                </p>
                <p>
                  Software fixture tests verify implementation behavior; they do
                  not measure model accuracy.
                </p>
                <a href="/data/evaluations.json" download>
                  Download evaluation status
                </a>
              </>
            ) : metric === "Methodology" ? (
              <>
                <p>
                  Counts are distinct complaint IDs received by CFPB, using
                  original product label “Credit card”, from January 1, 2024
                  through December 31, 2025.
                </p>
                <p>
                  Local date windows include the start and exclude the end.
                  Issue and company labels are preserved. Missing geography is
                  retained as an explicit filter.
                </p>
                <p>
                  Complaint volumes are not customer complaint rates, measures
                  of company quality, or causal evidence. The database is not a
                  representative sample of all consumer experiences.
                </p>
                <p>
                  Narrative text was removed by the source in September 2026. No
                  narratives are available in this snapshot.
                </p>
                <a
                  href="https://cfpb.github.io/api/ccdb/release-notes.html"
                  target="_blank"
                  rel="noreferrer"
                >
                  CFPB release notes
                </a>
              </>
            ) : (
              index &&
              result && (
                <>
                  <dl className="calculation">
                    <dt>Period A</dt>
                    <dd>
                      {periodLabel(applied.a)} · {dateRange(applied.a).start} ≤
                      date &lt; {dateRange(applied.a).end}
                    </dd>
                    <dt>Period B</dt>
                    <dd>
                      {periodLabel(applied.b)} · {dateRange(applied.b).start} ≤
                      date &lt; {dateRange(applied.b).end}
                    </dd>
                    <dt>Calculation</dt>
                    <dd>
                      {result.rows.find((r) => r.issue === metric)
                        ? (() => {
                            const r = result.rows.find(
                              (r) => r.issue === metric,
                            )!;
                            return `${fmt(r.b)} − ${fmt(r.a)} = ${signed(r.difference)} complaints for this issue`;
                          })()
                        : metric === "Period A"
                          ? `${fmt(result.a)} distinct complaint IDs received in period A under the applied filters`
                          : metric === "Period B"
                            ? `${fmt(result.b)} distinct complaint IDs received in period B under the applied filters`
                            : metric === "Percentage change"
                              ? result.a
                                ? `100 × (${result.b} − ${result.a}) / ${result.a} = ${result.percentage?.toFixed(4)}%`
                                : "Not defined: period A denominator is zero."
                              : `${fmt(result.b)} − ${fmt(result.a)} = ${signed(result.difference)} complaints`}
                    </dd>
                    <dt>Denominators</dt>
                    <dd>
                      All matching complaints: A = {fmt(result.a)}; B ={" "}
                      {fmt(result.b)}. Includes records with unavailable
                      narratives.
                    </dd>
                    <dt>Filters</dt>
                    <dd>
                      {stateName(applied.state)} ·{" "}
                      {applied.company || "All companies"} ·{" "}
                      {applied.issue || "All issues"}
                    </dd>
                    <dt>Snapshot</dt>
                    <dd className="break">{index.snapshot.snapshot_id}</dd>
                    <dt>Aggregate shard SHA-256</dt>
                    <dd className="break mono">
                      {index.shards[applied.state].sha256}
                    </dd>
                  </dl>
                  <a href={`/data/shards/${applied.state}.json`} download>
                    Download supporting aggregate shard
                  </a>
                  <p className="muted">
                    Complete monthly × company × issue counts for this
                    geography; no individual complaint database is downloaded.
                  </p>
                </>
              )
            )}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
      <Dialog.Root
        open={record !== null}
        onOpenChange={(v) => {
          if (!v) setRecord(null);
        }}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="overlay" />
          <Dialog.Content className="drawer">
            <Dialog.Title>Complaint {record?.complaint_id}</Dialog.Title>
            <Dialog.Close className="close" aria-label="Close complaint">
              ×
            </Dialog.Close>
            <Dialog.Description>
              Public source record · {record?.date_received}
            </Dialog.Description>
            {record && (
              <>
                <dl className="calculation">
                  {Object.entries({
                    Company: record.company,
                    Issue: record.issue,
                    "Sub-issue": record.sub_issue,
                    State: record.state,
                    "Company response": record.company_response,
                    "Timely response": record.timely,
                  }).map(([k, v]) => (
                    <div key={k}>
                      <dt>{k}</dt>
                      <dd>{v ?? "Not provided"}</dd>
                    </div>
                  ))}
                </dl>
                <h3>Consumer narrative</h3>
                <p className="notice">
                  Unavailable in this snapshot. CFPB removed narrative text in
                  September 2026.
                </p>
                <p>
                  Reported categories are not independently verified facts. A
                  selected record does not establish prevalence.
                </p>
                <a href={record.source_url} target="_blank" rel="noreferrer">
                  View original CFPB record
                </a>
                <p className="muted break">
                  Snapshot: {index?.snapshot.snapshot_id}
                </p>
              </>
            )}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </>
  );
}
