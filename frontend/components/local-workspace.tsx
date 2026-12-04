"use client";
import { useEffect, useRef, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import SiteHeader from "./site-header";
import { EvidenceView } from "./investigations";
import type { SavedRun } from "@/lib/investigations";
export default function LocalWorkspace() {
  const [enabled, setEnabled] = useState(false),
    [question, setQuestion] = useState(
      "Compare California credit-card complaints in Q2 and Q3 2025. Which issue categories account for the change? Show calculations and inspect supporting complaint examples.",
    ),
    [model, setModel] = useState("qwen3:4b"),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [run, setRun] = useState<SavedRun | null>(null),
    [evidence, setEvidence] = useState<string | null>(null);
  const request = useRef<AbortController | null>(null);
  useEffect(() => {
    setEnabled(
      ["localhost", "127.0.0.1", "[::1]", "host.docker.internal"].includes(
        location.hostname,
      ) && location.port === "8000",
    );
    return () => request.current?.abort();
  }, []);
  function editQuestion(value: string) {
    setQuestion(value);
    setRun(null);
    setEvidence(null);
    setError("");
  }
  async function ask(e: React.FormEvent) {
    e.preventDefault();
    if (!enabled || busy) return;
    setRun(null);
    setError("");
    setBusy(true);
    const controller = new AbortController();
    request.current = controller;
    try {
      const response = await fetch("/investigate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, model }),
        signal: controller.signal,
      });
      if (!response.ok) {
        const body = await response
          .json()
          .catch(() => ({
            detail: `Local investigation request failed (HTTP ${response.status}). Check that the local services are running.`,
          }));
        throw Error(
          typeof body.detail === "string"
            ? body.detail
            : Array.isArray(body.detail)
              ? body.detail
                  .map((item: { msg: string }) =>
                    item.msg.replace(/^Value error, /i, ""),
                  )
                  .join(" ")
              : "The local request could not be validated.",
        );
      }
      setRun(await response.json());
    } catch (e) {
      setError(
        e instanceof Error && e.name === "AbortError"
          ? "Cancellation requested; the local HTTP request was closed."
          : e instanceof Error
            ? e.message
            : "The local investigation failed.",
      );
    } finally {
      setBusy(false);
      request.current = null;
    }
  }
  function download() {
    if (!run) return;
    const blob = new Blob([JSON.stringify(run, null, 2)], {
      type: "application/json",
    });
    const href = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = href;
    a.download = `ledgerlens-local-${run.id}.json`;
    a.click();
    URL.revokeObjectURL(href);
  }
  return (
    <>
      <SiteHeader active="investigations" />
      <main id="main" className="workspace reading-page local-workspace">
        <div className="page-intro">
          <h1>Ask LedgerLens locally</h1>
          <p className="subtitle">
            Your local model, the frozen snapshot, and evidence you can inspect.
          </p>
        </div>
        {!enabled ? (
          <section className="analysis-section">
            <h2>Open the local application</h2>
            <p>
              Start <code>scripts/local.sh api</code> from the repository, then
              open{" "}
              <a href="http://127.0.0.1:8000/local/">
                the local question workspace
              </a>
              . It requires the imported PostgreSQL snapshot and Ollama. This
              static page does not run a remote model.
            </p>
            <p>
              <a href="/investigations/">Browse actual saved investigations</a>
            </p>
          </section>
        ) : (
          <>
            <form onSubmit={ask} className="local-question">
              <label htmlFor="local-question">Research question</label>
              <textarea
                id="local-question"
                value={question}
                onChange={(e) => editQuestion(e.target.value)}
                required
                maxLength={4000}
                rows={5}
                disabled={busy}
              />
              <label htmlFor="local-model">Local model</label>
              <select
                id="local-model"
                value={model}
                disabled={busy}
                onChange={(e) => {
                  setModel(e.target.value);
                  setRun(null);
                }}
              >
                <option value="qwen3:4b">Qwen3 4B</option>
                <option value="qwen3:8b">Qwen3 8B</option>
              </select>
              <div className="local-actions">
                <button type="submit" disabled={busy || !question.trim()}>
                  Ask local model
                </button>
                {busy && (
                  <button
                    type="button"
                    onClick={() => request.current?.abort()}
                  >
                    Cancel request
                  </button>
                )}
              </div>
              <p className="muted">
                Specify geography and explicit quarters, or the whole 2024–2025
                snapshot. Native tools supply the data; the application renders
                model-selected evidence into exact calculations. Run one model
                at a time.
              </p>
            </form>
            {busy && (
              <p role="status">
                The local model is running. Actual tool results and execution
                timing will appear when this request finishes.
              </p>
            )}
            {error && (
              <p role="alert" className="notice">
                {error}
              </p>
            )}
            {run && (
              <section className="analysis-section">
                <h2>
                  {run.final?.status === "clarification"
                    ? "Clarification needed"
                    : run.final?.status === "unsupported"
                      ? "Source limitation"
                      : run.final
                        ? "Recorded local answer"
                        : "Investigation did not complete"}
                </h2>
                <p className="recorded-label">
                  Actual local model run · {run.settings.model} ·{" "}
                  {(run.elapsed_ms / 1000).toFixed(1)} s ·{" "}
                  {run.token_usage.toLocaleString()} measured tokens
                </p>
                <p>{run.final?.answer ?? run.error?.message}</p>
                <p className="notice">
                  This execution has not received independent answer review.
                  Complaint volume is not a customer complaint rate, company
                  quality measure, or proof of causation.
                </p>
                <ol className="claim-list">
                  {run.final?.claims.map((claim, i) => (
                    <li key={i}>
                      <p>{claim.text}</p>
                      <div className="claim-evidence">
                        {claim.evidence_ids.map((ref) => (
                          <button
                            key={ref}
                            onClick={() => setEvidence(ref)}
                            aria-label={`Inspect evidence ${ref} for claim ${i + 1}`}
                          >
                            {ref}
                          </button>
                        ))}
                        {claim.quantities.map((q, j) => (
                          <button
                            className="quantity-link"
                            key={j}
                            onClick={() => setEvidence(q.evidence_id)}
                          >
                            {q.field
                              .replace("denominator.", "")
                              .replace("row.", "")}
                            :{" "}
                            {q.value === null
                              ? "Not defined"
                              : q.value.toLocaleString()}
                          </button>
                        ))}
                      </div>
                    </li>
                  ))}
                </ol>
                <button onClick={download}>Download this actual run</button>
                <details className="analysis-section">
                  <summary>
                    Execution: actual tool calls, arguments, results and errors
                  </summary>
                  <pre className="json-block">
                    {JSON.stringify(run.events, null, 2)}
                  </pre>
                  <h3>Measured model requests</h3>
                  <pre className="json-block">
                    {JSON.stringify(run.model_requests, null, 2)}
                  </pre>
                </details>
                <details>
                  <summary>Model settings and provenance</summary>
                  <pre className="json-block">
                    {JSON.stringify(
                      {
                        snapshot_id: run.snapshot_id,
                        settings: run.settings,
                        provenance: run.provenance,
                      },
                      null,
                      2,
                    )}
                  </pre>
                </details>
              </section>
            )}
          </>
        )}
        <Dialog.Root
          open={!!evidence}
          onOpenChange={(open) => {
            if (!open) setEvidence(null);
          }}
        >
          <Dialog.Portal>
            <Dialog.Overlay className="overlay" />
            <Dialog.Content className="drawer">
              <Dialog.Title>Evidence {evidence}</Dialog.Title>
              <Dialog.Description>
                Application-resolved source fields, filters, denominator and
                snapshot.
              </Dialog.Description>
              <Dialog.Close className="close">Close evidence</Dialog.Close>
              {evidence && run?.evidence[evidence] && (
                <EvidenceView id={evidence} item={run.evidence[evidence]} />
              )}
            </Dialog.Content>
          </Dialog.Portal>
        </Dialog.Root>
      </main>
    </>
  );
}
