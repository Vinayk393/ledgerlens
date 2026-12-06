"use client";

import { useEffect } from "react";
import SiteHeader from "./site-header";

const pillars = [
  ["165,967", "frozen CFPB credit-card complaints", "Snapshot ID + source manifest"],
  ["2 paths", "PostgreSQL results reconciled against DuckDB", "Independent aggregate oracle"],
  ["180", "saved predictions across 60 authored cases", "Recorded artifacts, not live demos"],
];

export default function Cover() {
  useEffect(() => {
    const routes: Record<string, string> = {
      "#investigations": "/investigations/",
      "#evaluation": "/evaluation/",
      "#methodology": "/methodology/",
    };
    const destination = routes[window.location.hash];
    if (destination) window.location.replace(destination);
  }, []);

  return (
    <>
      <SiteHeader active="home" />
      <main id="main" className="cover">
        <section className="cover-hero">
          <p className="eyebrow reveal r1">Evidence-first consumer-finance research</p>
          <div className="cover-grid">
            <div>
              <h1 className="reveal r2">Do you trust AI summaries of financial data?</h1>
              <p className="cover-lede reveal r3">
                Most dashboards ask you to accept the answer. LedgerLens makes
                the claim, calculation, dataset and tool trace inspectable.
              </p>
              <div className="cover-actions reveal r4">
                <a className="cta" href="/explore/">Get started</a>
                <a className="quiet-link" href="/investigations/">Recorded investigations</a>
                <a className="quiet-link" href="/evaluation/">Evaluation</a>
              </div>
              <p className="cover-note reveal r5">
                Complaint counts describe recorded volume—not rates, company
                quality, or causation.
              </p>
            </div>
            <article className="proof-card reveal r3" aria-label="Claim verification preview">
              <div className="proof-head"><span>CLAIM</span><span className="verified">VERIFIED</span></div>
              <p className="proof-claim">California complaints increased by <strong>751</strong> between Q2 and Q3 2025.</p>
              <div className="proof-flow">
                <span>Claim</span><i /> <span className="mono-pill">compare_periods</span><i /> <span>Frozen CFPB record set</span>
              </div>
              <dl>
                <div><dt>Period A</dt><dd>2,660</dd></div>
                <div><dt>Period B</dt><dd>3,411</dd></div>
                <div><dt>Check</dt><dd>+751</dd></div>
              </dl>
              <p className="proof-foot"><span className="mono-pill">DuckDB</span> independent reconciliation · <span className="mono-pill">CFPB</span> source labels preserved</p>
            </article>
          </div>
        </section>
        <section className="failure-strip" aria-label="Common AI dashboard failure modes">
          <p><strong>What breaks trust?</strong></p>
          <ul><li>Hallucinated numbers</li><li>Unverifiable citations</li><li>Opaque calculations</li></ul>
        </section>
        <section className="cover-section">
          <div className="cover-section-head">
            <p className="eyebrow">How LedgerLens fixes it</p>
            <h2>Every visible conclusion has a path back to evidence.</h2>
          </div>
          <div className="pillar-grid">
            {pillars.map(([value, label, tag]) => <article key={value} className="pillar"><strong>{value}</strong><p>{label}</p><span className="mono-pill">{tag}</span></article>)}
          </div>
        </section>
        <section className="cover-section use-cases">
          <div><p className="eyebrow">A research workspace, not a chatbot shell</p><h2>Explore a pattern. Inspect the proof. Read the limits.</h2></div>
          <div className="route-list">
            <a href="/explore/"><strong>Explore complaint patterns</strong><span>Filters, period comparisons, issue contributions and source records.</span></a>
            <a href="/investigations/"><strong>Open saved model runs</strong><span>Actual tool events, settings, errors and model-selected evidence.</span></a>
            <a href="/evaluation/"><strong>Inspect the evaluation</strong><span>60 cases, 180 predictions, per-case results and clear scope limits.</span></a>
          </div>
        </section>
      </main>
    </>
  );
}
