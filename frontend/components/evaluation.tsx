"use client";
import { useEffect, useMemo, useState, useRef } from "react";
import SiteHeader from "./site-header";
import Chart from "./chart";
import type { SavedRun } from "@/lib/investigations";
type Model = {
  model: string;
  completed: number;
  expected: number;
  status: string;
  full_task_success: null;
  automatic_checks_pass?: number;
  median_latency_ms?: number;
  median_tokens?: number;
  invalid_calls?: number;
  configuration?: string;
  failures?: Record<string, number>;
  metrics?: {
    numerical_correctness: { passed: number; total: number };
    citation_integrity: { passed: number; total: number };
    clarification_behavior: { passed: number; total: number };
    abstention_behavior: { passed: number; total: number };
    invalid_native_calls: number;
    uncertainty: string;
  } | null;
};
type CaseRow = {
  case_id: string;
  model: string;
  kind: string;
  split: string;
  question: string;
  status: string;
  outcome: string;
  automatic_checks_pass: boolean;
  latency_ms: number;
  tokens: number;
  failure_category: string | null;
  artifact: string;
};
type Index = {
  models: Model[];
  cases: CaseRow[];
  snapshot_id: string;
  generated_at: string;
  review_status: string;
  metric_definition: string;
  sampling: string;
  baseline_input: string;
};
type Detail = {
  case: {
    question: string;
    expected_status: string;
    expected: unknown;
    fixture: string | null;
    review: unknown;
  };
  record: SavedRun;
  scoring: {
    checks: Record<string, boolean>;
    notes: string[];
    human_evidence_support: string;
    full_task_success: null;
  };
};
const name = (s: string) =>
  s === "structured-workflow"
    ? "Structured filter-and-report"
    : s.replace("qwen3:", "Qwen3 ").replace("b", "B");
export default function Evaluation() {
  const [data, setData] = useState<Index | null>(null),
    [error, setError] = useState(""),
    [query, setQuery] = useState(""),
    [model, setModel] = useState("all"),
    [detail, setDetail] = useState<Detail | null>(null),
    [busy, setBusy] = useState(false),
    [selected, setSelected] = useState("");
  const requestId = useRef(0);
  useEffect(() => {
    if (detail) {
      const target = document.getElementById("case-detail");
      target?.scrollIntoView({ block: "start" });
      target?.focus({ preventScroll: true });
    }
  }, [detail]);
  useEffect(() => {
    const controller = new AbortController();
    fetch("/data/evaluations.json", { signal: controller.signal })
      .then((r) => {
        if (!r.ok) throw Error("Evaluation artifacts could not be loaded.");
        return r.json();
      })
      .then(setData)
      .catch((e) => {
        if (e.name !== "AbortError") setError(e.message);
      });
    return () => controller.abort();
  }, []);
  const rows = useMemo(
    () =>
      data?.cases.filter(
        (c) =>
          (model === "all" || c.model === model) &&
          `${c.case_id} ${c.question} ${c.kind} ${c.split}`
            .toLowerCase()
            .includes(query.toLowerCase()),
      ) ?? [],
    [data, query, model],
  );
  const complete =
    data?.models.filter((m) => m.status === "complete_unreviewed") ?? [];
  const byType = useMemo(() => {
    if (!data) return [];
    return [...new Set(data.cases.map((c) => c.kind))].map((kind) => ({
      kind,
      models: data.models.map((m) => {
        const cases = data.cases.filter(
          (c) => c.kind === kind && c.model === m.model,
        );
        return {
          model: m.model,
          total: cases.length,
          pass: cases.filter((c) => c.automatic_checks_pass).length,
          complete: m.status === "complete_unreviewed",
        };
      }),
    }));
  }, [data]);
  async function inspect(row: CaseRow) {
    const current = ++requestId.current;
    setSelected(row.case_id + " " + row.model);
    setBusy(true);
    setDetail(null);
    setError("");
    try {
      const r = await fetch(row.artifact);
      if (!r.ok) throw Error("Case evidence could not be loaded.");
      const loaded = await r.json();
      if (current === requestId.current) setDetail(loaded);
    } catch (e) {
      if (current === requestId.current)
        setError(e instanceof Error ? e.message : "Unable to load case.");
    } finally {
      if (current === requestId.current) setBusy(false);
    }
  }
  const plot = useMemo(
    () => ({
      grid: { left: 50, right: 25, top: 65, bottom: 55 },
      legend: {
        top: 0,
        selectedMode: false,
        textStyle: { fontSize: 14, color: "#526171" },
      },
      tooltip: {
        trigger: "item",
        formatter: (p: unknown) => {
          const d = (p as { data: { name: string; value: number[] } }).data;
          return `${d.name}: ${d.value[0]} s; ${d.value[1]} / 60 automatic checks`;
        },
      },
      xAxis: {
        type: "value",
        name: "Median latency (seconds)",
        nameLocation: "middle",
        nameGap: 32,
        axisLabel: { fontSize: 14 },
        splitLine: { lineStyle: { color: "#DFE5EB" } },
      },
      yAxis: {
        type: "value",
        min: 0,
        max: 60,
        name: "",
        nameTextStyle: { fontSize: 14 },
        axisLabel: { fontSize: 14 },
        splitLine: { lineStyle: { color: "#DFE5EB" } },
      },
      series: complete.map((m, i) => ({
        name: name(m.model),
        type: "scatter",
        symbol: ["circle", "rect", "diamond"][i],
        symbolSize: 12,
        itemStyle: { color: ["#526171", "#172B40", "#5B7B9A"][i] },
        data: [
          {
            name: name(m.model),
            value: [
              Number(((m.median_latency_ms ?? 0) / 1000).toFixed(2)),
              m.automatic_checks_pass,
            ],
          },
        ],
      })),
    }),
    [data],
  );
  return (
    <>
      <SiteHeader active="evaluation" />
      <main id="main" className="workspace evaluation-page">
        <div className="page-intro">
          <h1>Evaluation</h1>
          <p className="subtitle">
            Measured executions. Inspectable evidence. Explicit review limits.
          </p>
        </div>
        {error && (
          <p role="alert">
            {error}{" "}
            <button onClick={() => location.reload()}>Reload artifacts</button>
          </p>
        )}
        {!data && !error && <p role="status">Loading evaluation artifacts…</p>}
        {data && (
          <>
            <p className="finding">{data.review_status}</p>
            <p className="muted">{data.sampling}</p>
            <p className="muted">
              Recorded export:{" "}
              <time dateTime={data.generated_at}>
                {new Date(data.generated_at).toLocaleString("en-US", {
                  timeZone: "America/Los_Angeles",
                })}{" "}
                Pacific
              </time>
              . These artifacts do not stream live model activity.
            </p>
            <section className="analysis-section">
              <h2>Workflow comparison</h2>
              <p>{data.baseline_input}</p>
              <div
                className="table-scroll"
                tabIndex={0}
                role="region"
                aria-label="Scrollable evaluation table"
              >
                <table>
                  <caption>
                    Fixed 60-case experiment · 20 development and 40 held-out
                    questions
                  </caption>
                  <thead>
                    <tr>
                      <th>Workflow</th>
                      <th>Predictions</th>
                      <th>Automatic checks</th>
                      <th>Median latency</th>
                      <th>Median tokens</th>
                      <th>Invalid calls / outputs</th>
                      <th>Full-task success</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.models.map((m) => (
                      <tr key={m.model}>
                        <th scope="row">{name(m.model)}</th>
                        <td>
                          {m.completed} / {m.expected}
                        </td>
                        <td>
                          {m.status === "complete_unreviewed"
                            ? `${m.automatic_checks_pass} / 60`
                            : m.completed
                              ? "Incomplete — withheld"
                              : "Not run"}
                        </td>
                        <td>
                          {m.median_latency_ms !== undefined
                            ? `${(m.median_latency_ms / 1000).toFixed(2)} s`
                            : "—"}
                        </td>
                        <td>{m.median_tokens ?? "—"}</td>
                        <td>{m.invalid_calls ?? "—"}</td>
                        <td>Awaiting human review</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="notice">{data.metric_definition}</p>
            </section>
            {complete.length > 0 && (
              <section className="analysis-section">
                <h2>Latency and automatic checks</h2>
                <p className="muted">
                  Only complete workflows appear. This chart does not show
                  human-reviewed task success; the comparison table supplies the
                  same values.
                </p>
                <p className="muted">
                  Vertical axis: cases passing automatic checks, out of 60.
                </p>
                <Chart
                  label="Median measured latency versus cases passing automatic checks; values also in workflow comparison table."
                  option={plot}
                  height={300}
                />
              </section>
            )}
            <section className="analysis-section">
              <h2>Numerical and behavior checks</h2>
              <div
                className="table-scroll"
                tabIndex={0}
                role="region"
                aria-label="Numerical and behavior metrics"
              >
                <table>
                  <caption>
                    Complete fixed-set measurements; citation integrity is
                    distinct from semantic evidence support
                  </caption>
                  <thead>
                    <tr>
                      <th>Check</th>
                      {data.models.map((m) => (
                        <th key={m.model}>{name(m.model)}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {(
                      [
                        ["numerical_correctness", "Numerical correctness"],
                        ["citation_integrity", "Citation integrity"],
                        ["clarification_behavior", "Clarification behavior"],
                        ["abstention_behavior", "Abstention behavior"],
                      ] as const
                    ).map(([key, label]) => (
                      <tr key={key}>
                        <th scope="row">{label}</th>
                        {data.models.map((m) => (
                          <td key={m.model}>
                            {m.metrics
                              ? `${m.metrics[key].passed} / ${m.metrics[key].total}`
                              : "—"}
                          </td>
                        ))}
                      </tr>
                    ))}
                    <tr>
                      <th scope="row">Invalid native calls</th>
                      {data.models.map((m) => (
                        <td key={m.model}>
                          {m.metrics?.invalid_native_calls ?? "—"}
                        </td>
                      ))}
                    </tr>
                  </tbody>
                </table>
              </div>
              <p className="muted">
                Fixed authored cases and one hardware/runtime configuration.
                Single samples do not establish sampling stability or population
                accuracy. Question templates overlap across splits. Full-task
                success and semantic evidence support remain unreviewed.
              </p>
            </section>
            <section className="analysis-section">
              <h2>Checks by task type</h2>
              <div
                className="table-scroll"
                tabIndex={0}
                role="region"
                aria-label="Scrollable evaluation table"
              >
                <table>
                  <caption>
                    Passing automatic checks / cases · incomplete workflow
                    summaries withheld
                  </caption>
                  <thead>
                    <tr>
                      <th>Task type</th>
                      {data.models.map((m) => (
                        <th key={m.model}>{name(m.model)}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {byType.map((t) => (
                      <tr key={t.kind}>
                        <th scope="row">{t.kind.replaceAll("_", " ")}</th>
                        {t.models.map((m) => (
                          <td key={m.model}>
                            {m.complete ? `${m.pass} / ${m.total}` : "—"}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
            <section className="analysis-section">
              <h2>Observed failures</h2>
              {complete.every((m) => !Object.keys(m.failures ?? {}).length) ? (
                <p>
                  No automatic-check failures in the complete workflows measured
                  so far. This does not establish semantic correctness.
                </p>
              ) : (
                <ul>
                  {complete.flatMap((m) =>
                    Object.entries(m.failures ?? {}).map(([k, v]) => (
                      <li key={m.model + k}>
                        {name(m.model)} · {k.replaceAll("_", " ")}: {v}
                      </li>
                    )),
                  )}
                </ul>
              )}
            </section>
            <section className="analysis-section">
              <h2>Inspect individual cases</h2>
              <div className="evaluation-filters">
                <label>
                  Search questions
                  <input
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    type="search"
                  />
                </label>
                <label>
                  Workflow
                  <select
                    aria-label="Workflow"
                    value={model}
                    onChange={(e) => setModel(e.target.value)}
                  >
                    <option value="all">All workflows</option>
                    {data.models.map((m) => (
                      <option key={m.model} value={m.model}>
                        {name(m.model)}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <p className="muted">
                {rows.length} recorded predictions · select a case to inspect
                its expected behavior, actual answer and evidence.
              </p>
              <div
                className="table-scroll case-table"
                tabIndex={0}
                role="region"
                aria-label="Recorded case results"
              >
                <table>
                  <thead>
                    <tr>
                      <th>Case / workflow</th>
                      <th>Question</th>
                      <th>Outcome</th>
                      <th>Automatic checks</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((r) => (
                      <tr key={r.case_id + r.model}>
                        <td>
                          <button
                            className="text-link"
                            aria-label={`Inspect ${r.case_id} · ${name(r.model)}`}
                            onClick={() => inspect(r)}
                            aria-expanded={
                              selected === r.case_id + " " + r.model
                            }
                            aria-controls="case-detail"
                          >
                            {r.case_id}
                          </button>
                          <br />
                          <span className="muted">{name(r.model)}</span>
                        </td>
                        <td>
                          {r.question}
                          <br />
                          <span className="muted">
                            {r.split.replace("_", " ")} ·{" "}
                            {r.kind.replaceAll("_", " ")}
                          </span>
                        </td>
                        <td>{r.outcome.replaceAll("_", " ")}</td>
                        <td>{r.automatic_checks_pass ? "Pass" : "Fail"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {!rows.length && (
                <p>
                  No matching recorded predictions.{" "}
                  <button
                    onClick={() => {
                      setQuery("");
                      setModel("all");
                    }}
                  >
                    Reset search
                  </button>
                </p>
              )}
              <article
                id="case-detail"
                className="case-detail"
                aria-live="polite"
                tabIndex={-1}
              >
                {busy && <p role="status">Loading selected case evidence…</p>}
                {detail && (
                  <>
                    <h3>{selected}</h3>
                    <p>{detail.case.question}</p>
                    {detail.case.fixture && (
                      <p className="notice">
                        Clearly labeled synthetic fixture:{" "}
                        {detail.case.fixture.replaceAll("_", " ")}. Underlying
                        complaints are real source records.
                      </p>
                    )}
                    <h3>Expected behavior</h3>
                    <pre className="json-block">
                      {JSON.stringify(detail.case.expected, null, 2)}
                    </pre>
                    <h3>Actual answer</h3>
                    <p>
                      {detail.record.final?.answer ??
                        detail.record.error?.message ??
                        "No validated answer."}
                    </p>
                    <h3>Scoring</h3>
                    <ul>
                      {Object.entries(detail.scoring.checks).map(([k, v]) => (
                        <li key={k}>
                          {k.replaceAll("_", " ")}: {v ? "Pass" : "Fail"}
                        </li>
                      ))}
                    </ul>
                    <p className="notice">
                      Human evidence support:{" "}
                      {detail.scoring.human_evidence_support}. Full-task success
                      is withheld.
                    </p>
                    {detail.scoring.notes.map((n, i) => (
                      <p key={i}>{n}</p>
                    ))}
                    <details>
                      <summary>
                        Claims, supporting evidence and actual execution
                      </summary>
                      <h3>Claims</h3>
                      <pre className="json-block">
                        {JSON.stringify(detail.record.final?.claims, null, 2)}
                      </pre>
                      <h3>Evidence</h3>
                      <pre className="json-block">
                        {JSON.stringify(detail.record.evidence, null, 2)}
                      </pre>
                      <h3>Tool calls</h3>
                      <pre className="json-block">
                        {JSON.stringify(detail.record.events, null, 2)}
                      </pre>
                    </details>
                  </>
                )}
              </article>
            </section>
            <section className="analysis-section">
              <h2>Configuration and evidence downloads</h2>
              <ul>
                <li>
                  <a href="/data/evaluations.json" download>
                    Experiment results index
                  </a>
                </li>
                <li>
                  <a href="/data/evaluation/case-manifest.json" download>
                    All cases and independently queried expected labels
                  </a>
                </li>
                {data.models
                  .filter((m) => m.configuration)
                  .map((m) => (
                    <li key={m.model}>
                      <a href={m.configuration} download>
                        {name(m.model)} configuration
                      </a>
                    </li>
                  ))}
              </ul>
              <p className="muted">
                Snapshot: {data.snapshot_id}. These are local unpublished
                artifacts. Engineering-reviewed case specifications are distinct
                from outstanding human evidence-support review. Synthetic
                material appears only in explicitly labeled adversarial and
                service-failure fixtures.
              </p>
            </section>
          </>
        )}
      </main>
    </>
  );
}
