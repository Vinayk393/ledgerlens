"use client";
import { useEffect, useState } from "react";
import * as Tabs from "@radix-ui/react-tabs";
import SiteHeader from "./site-header";
import { fmt, signed } from "@/lib/data";
import type { RunIndex, SavedRun, Evidence } from "@/lib/investigations";
function JSONBlock({ value }: { value: unknown }) {
  return <pre className="json-block">{JSON.stringify(value, null, 2)}</pre>;
}
export function EvidenceView({ id, item }: { id: string; item: Evidence }) {
  const row = item.row;
  return (
    <article className="resolved-evidence">
      <h3>
        {id} · {item.tool.replaceAll("_", " ")}
      </h3>
      {row && (
        <dl className="calculation">
          {Object.entries(row)
            .filter(
              ([k]) =>
                ![
                  "snapshot_id",
                  "evidence_id",
                  "source_url",
                  "narrative",
                ].includes(k),
            )
            .map(([k, v]) => (
              <div key={k}>
                <dt>{k.replaceAll("_", " ")}</dt>
                <dd>{v === null ? "Not provided" : String(v)}</dd>
              </div>
            ))}
        </dl>
      )}
      <h3>Calculation denominator</h3>
      <JSONBlock value={item.denominator} />
      <details open>
        <summary>Filters and metric definitions</summary>
        <JSONBlock value={item.normalized_filters} />
        <dl className="calculation">
          {Object.entries(item.metric_definitions).map(([k, v]) => (
            <div key={k}>
              <dt>{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>
      </details>
      {row && typeof row.source_url === "string" && (
        <a href={row.source_url} target="_blank" rel="noreferrer">
          View original CFPB record
        </a>
      )}
      <p className="notice">{item.warnings.join(" ")}</p>
      <p className="muted break">Snapshot: {item.snapshot_id}</p>
    </article>
  );
}
export default function Investigations() {
  const [index, setIndex] = useState<RunIndex | null>(null),
    [run, setRun] = useState<SavedRun | null>(null),
    [selected, setSelected] = useState(""),
    [evidence, setEvidence] = useState<string | null>(null),
    [tab, setTab] = useState("evidence"),
    [error, setError] = useState(""),
    [loading, setLoading] = useState(true);
  useEffect(() => {
    fetch("/data/investigations.json")
      .then((r) => {
        if (!r.ok) throw Error("Unable to load saved investigations.");
        return r.json();
      })
      .then((data: RunIndex) => {
        setIndex(data);
        const id = new URLSearchParams(location.search).get("run");
        setSelected(
          data.runs.some((r) => r.id === id)
            ? id!
            : (data.runs.find((r) => r.id === "b0381a0b-dfca-4cc2-9d33-21f21110327f")?.id ?? data.runs[0]?.id ?? ""),
        );
        setLoading(false);
      })
      .catch((e) => {
        setError(e.message);
        setLoading(false);
      });
  }, []);
  useEffect(() => {
    const back = () =>
      setSelected(
        new URLSearchParams(location.search).get("run") ??
          index?.runs.find((r) => r.id === "b0381a0b-dfca-4cc2-9d33-21f21110327f")?.id ?? index?.runs[0]?.id ??
          "",
      );
    window.addEventListener("popstate", back);
    return () => window.removeEventListener("popstate", back);
  }, [index]);
  useEffect(() => {
    if (!selected) {
      setRun(null);
      return;
    }
    let active = true;
    setRun(null);
    setLoading(true);
    setError("");
    fetch(`/data/investigations/${encodeURIComponent(selected)}.json`)
      .then((r) => {
        if (!r.ok) throw Error("The saved run could not be loaded.");
        return r.json();
      })
      .then((data: SavedRun) => {
        if (active) {
          setRun(data);
          setEvidence(Object.keys(data.evidence)[0] ?? null);
          setTab("evidence");
          setLoading(false);
        }
      })
      .catch((e) => {
        if (active) {
          setError(e.message);
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [selected]);
  const choose = (id: string) => {
    setSelected(id);
    window.history.pushState({}, "", `?run=${encodeURIComponent(id)}`);
  };
  const showEvidence = (ref: string) => {
    setEvidence(ref);
    setTab("evidence");
    document
      .querySelector("#evidence-panel")
      ?.scrollIntoView({ behavior: "instant", block: "nearest" });
  };
  const comparison = run?.events.find(
    (e) => e.name === "compare_periods" && !e.error,
  )?.result;
  const rows = (comparison?.rows ?? []) as {
    issue: string;
    a: number;
    b: number;
    difference: number;
  }[];
  const largest = Math.max(1, ...rows.map((r) => Math.abs(r.difference)));
  const manualURL = (() => {
    if (!run) return "/explore/";
    const f = comparison?.normalized_filters as
      | {
          a?: {
            state?: string;
            company?: string;
            issue?: string;
            start: string;
          };
          b?: { start: string };
        }
      | undefined;
    if (!f?.a || !f.b) return "/explore/";
    const quarter = (d: string) =>
      `${d.slice(0, 4)}-Q${Math.floor((Number(d.slice(5, 7)) - 1) / 3) + 1}`;
    return `/explore/?${new URLSearchParams({ state: f.a.state ?? "ALL", company: f.a.company ?? "", issue: f.a.issue ?? "", a: quarter(f.a.start), b: quarter(f.b.start) })}`;
  })();
  return (
    <>
      <SiteHeader active="investigations" />
      <main id="main" className="workspace">
        <div className="page-intro">
          <h1>Saved investigations</h1>
          <p className="subtitle">
            Recorded model answers, with the evidence and execution behind them.
          </p>
          <p>
            These are actual local model runs. No live inference is simulated.
          </p>
          <RunLocallyCard />
        </div>
        {error && (
          <p className="error" role="alert">
            {error} <button onClick={() => location.reload()}>Retry</button>
          </p>
        )}
        {loading && <p role="status">Loading saved recording…</p>}
        {index && !index.runs.length && !loading && (
          <section className="analysis-section">
            <h2>No saved model runs yet</h2>
            <p>{index.reason}</p>
          </section>
        )}
        {index && index.runs.length > 0 && (
          <div className="investigation-layout">
            <aside className="run-list" aria-label="Saved model runs">
              <p>{index.runs.length} recordings</p>
              <ul>
                {index.runs.map((item) => (
                  <li key={item.id}>
                    <button
                      onClick={() => choose(item.id)}
                      aria-current={selected === item.id ? "true" : undefined}
                    >
                      <strong>{item.title}</strong>
                      <span>
                        {item.model} · {item.outcome.replaceAll("_", " ")} ·{" "}
                        {(item.elapsed_ms / 1000).toFixed(1)}s
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            </aside>
            {run && (
              <div className="run-workspace">
                <article className="run-answer">
                  <div className="recorded-label">
                    Saved model run · {run.settings.model}
                  </div>
                  <h2>{run.question}</h2>
                  <div className="run-badges" aria-label="Recording summary">
                    <span className="mono-pill">{run.settings.model}</span>
                    <span className="mono-pill">{(run.elapsed_ms / 1000).toFixed(1)} s</span>
                    <span className="mono-pill">{fmt(run.token_usage)} tokens</span>
                    <span className="mono-pill">{run.events.length} tool {run.events.length === 1 ? "call" : "calls"}</span>
                  </div>
                  <p className="muted">
                    Recorded{" "}
                    {new Date(run.created_at).toLocaleString("en-US", {
                      timeZone: "America/Los_Angeles",
                      dateStyle: "medium",
                      timeStyle: "short",
                    })}{" "}
                    Pacific · {(run.elapsed_ms / 1000).toFixed(1)}s ·{" "}
                    {fmt(run.token_usage)} measured tokens
                  </p>
                  <p className="notice">
                    <strong>Development recording.</strong>{" "}
                    {run.review_status === "needs_review"
                      ? "One or more scope/reference checks failed. Inspect the validation details before relying on this answer."
                      : "Reference checks are shown below. The answer has not received human evidence-support review."}
                  </p>
                  {run.final ? (
                    <>
                      <p className="muted">
                        The model selected the claims and evidence. LedgerLens
                        renders their exact calculations and source fields.
                      </p>
                      <p className="saved-answer">{run.final.answer}</p>
                      <ol className="claim-list">
                        {run.final.claims.map((claim, i) => (
                          <li key={i}>
                            <p>{claim.text}</p>
                            <div className="claim-evidence">
                              {claim.evidence_ids.map((ref) => (
                                <button
                                  key={ref}
                                  onClick={() => showEvidence(ref)}
                                  aria-label={`Show evidence ${ref} for claim ${i + 1}`}
                                >
                                  {ref}
                                </button>
                              ))}
                              {claim.quantities.map((q, j) => (
                                <button
                                  key={j}
                                  className="quantity-link"
                                  onClick={() => showEvidence(q.evidence_id)}
                                >
                                  {q.field
                                    .split(".")
                                    .at(-1)
                                    ?.replaceAll("_", " ")}
                                  :{" "}
                                  {q.value === null
                                    ? "Not defined"
                                    : fmt(q.value)}
                                </button>
                              ))}
                            </div>
                          </li>
                        ))}
                      </ol>
                    </>
                  ) : (
                    <div className="error">
                      <h3>Run did not produce a validated answer</h3>
                      <p>{run.error?.message ?? "Execution failed."}</p>
                      <p>
                        The actual failure is retained. No successful answer was
                        substituted.
                      </p>
                    </div>
                  )}
                  {rows.length > 0 && (
                    <section className="saved-comparison">
                      <h3>Supporting issue differences</h3>
                      <p className="muted">
                        Period B minus A · Top {Math.min(5, rows.length)} of{" "}
                        {rows.length} original categories
                      </p>
                      <ul>
                        {rows.slice(0, 5).map((row) => (
                          <li key={row.issue}>
                            <span>{row.issue}</span>
                            <div
                              className="contribution-track"
                              aria-hidden="true"
                            >
                              <span className="zero-line" />
                              <span
                                className={`contribution-bar ${row.difference < 0 ? "negative" : "positive"}`}
                                style={{
                                  width: `${(Math.abs(row.difference) / largest) * 46}%`,
                                }}
                              />
                            </div>
                            <strong>{signed(row.difference)}</strong>
                          </li>
                        ))}
                      </ul>
                      <details>
                        <summary>Supporting chart data</summary>
                        <JSONBlock
                          value={{ denominator: comparison?.denominator, rows }}
                        />
                      </details>
                    </section>
                  )}
                  <section className="run-methods">
                    <h3>Recording and validation</h3>
                    <p>
                      {run.review_status.replaceAll("_", " ")}.{" "}
                      {run.validation?.text_support_review ??
                        "Evidence-support text has not received a human review."}
                    </p>
                    {run.validation && (
                      <ul>
                        {Object.entries(run.validation.checks).map(
                          ([name, passed]) => (
                            <li key={name}>
                              {name.replaceAll("_", " ")}:{" "}
                              {passed ? "passed" : "failed"}
                            </li>
                          ),
                        )}
                      </ul>
                    )}
                    <details>
                      <summary>Explicit filters, model and snapshot</summary>
                      <JSONBlock
                        value={{
                          snapshot_id: run.snapshot_id,
                          filters: run.events
                            .map((e) => e.result.normalized_filters)
                            .filter(Boolean),
                          settings: run.settings,
                          provenance: run.provenance,
                        }}
                      />
                    </details>
                    <p>
                      <a href={manualURL}>
                        Change filters in manual exploration
                      </a>
                    </p>
                    <p className="muted">
                      Manual exploration opens without this recorded answer. The
                      recording keeps its original filters and snapshot.
                    </p>
                    <a href={`/data/investigations/${run.id}.json`} download>
                      Download evidence and execution JSON
                    </a>
                  </section>
                </article>
                <section
                  id="evidence-panel"
                  className="trace-panel"
                  aria-label="Evidence and execution"
                >
                  <Tabs.Root value={tab} onValueChange={setTab}>
                    <Tabs.List aria-label="Recording detail">
                      <Tabs.Trigger value="evidence">Evidence</Tabs.Trigger>
                      <Tabs.Trigger value="execution">Execution</Tabs.Trigger>
                    </Tabs.List>
                    <Tabs.Content value="evidence">
                      {evidence && run.evidence[evidence] ? (
                        <>
                          <label className="field">
                            Evidence reference
                            <select
                              value={evidence}
                              onChange={(e) => setEvidence(e.target.value)}
                            >
                              {Object.keys(run.evidence).map((ref) => (
                                <option key={ref} value={ref}>
                                  {ref} · {run.evidence[ref].tool}
                                </option>
                              ))}
                            </select>
                          </label>
                          <EvidenceView
                            id={evidence}
                            item={run.evidence[evidence]}
                          />
                        </>
                      ) : (
                        <p>
                          No tool evidence was returned in this run.
                          Clarifications can be valid without data calls.
                        </p>
                      )}
                    </Tabs.Content>
                    <Tabs.Content value="execution">
                      <h3>Observable tool execution</h3>
                      <p className="muted">
                        Calls, arguments, results, duration and errors. Private
                        model reasoning is not stored or displayed.
                      </p>
                      {run.events.length ? (
                        run.events.map((event, i) => (
                          <details key={event.id}>
                            <summary>
                              {i + 1}. {event.name} ·{" "}
                              {event.duration_ms.toFixed(1)}ms
                              {event.error ? " · error" : ""}
                            </summary>
                            <h3>Arguments</h3>
                            <JSONBlock value={event.arguments} />
                            <h3>Result</h3>
                            <JSONBlock value={event.result} />
                            {event.error && (
                              <p className="error">
                                {event.error.type}: {event.error.message}
                              </p>
                            )}
                          </details>
                        ))
                      ) : (
                        <p>No tool calls occurred.</p>
                      )}
                      <details>
                        <summary>Runtime usage and request events</summary>
                        <JSONBlock
                          value={{
                            elapsed_ms: run.elapsed_ms,
                            token_usage: run.token_usage,
                            invalid_calls_or_outputs:
                              run.invalid_calls_or_outputs,
                          }}
                        />
                      </details>
                    </Tabs.Content>
                  </Tabs.Root>
                </section>
              </div>
            )}
          </div>
        )}
      </main>
    </>
  );
}

export function RunLocallyCard() {
  return (
    <aside className="run-locally-card">
      <div>
        <p className="eyebrow">Want live local analysis?</p>
        <h2>Run LedgerLens locally</h2>
        <p>This public site intentionally serves saved artifacts only. Start the API, PostgreSQL and Ollama on your machine to ask a new question.</p>
      </div>
      <pre><code>docker compose up -d{"\n"}ollama pull qwen3:4b{"\n"}scripts/local.sh api</code></pre>
      <a href="https://github.com/Vinayk393/ledgerlens">View setup and source on GitHub</a>
    </aside>
  );
}
