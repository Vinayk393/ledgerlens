// Record actual local static artifacts; never simulate inference or tool events.
import { chromium } from "../frontend/node_modules/playwright/index.mjs";
import fs from "node:fs/promises";
import path from "node:path";
const root = process.cwd();
const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({
  viewport: { width: 1280, height: 900 },
  reducedMotion: "reduce",
  recordVideo: {
    dir: path.join(root, "work/walkthrough"),
    size: { width: 1280, height: 900 },
  },
});
const page = await context.newPage();
const base = process.env.PLAYWRIGHT_BASE_URL ?? "http://127.0.0.1:8765";
const started = Date.now();
const chapters = [];
async function caption(text) {
  chapters.push({ seconds: (Date.now() - started) / 1000, text });
  await page.evaluate((text) => {
    let e = document.getElementById("walkthrough-caption");
    if (!e) {
      e = document.createElement("div");
      e.id = "walkthrough-caption";
      Object.assign(e.style, {
        position: "fixed",
        bottom: "0",
        left: "0",
        right: "0",
        zIndex: "99999",
        padding: "14px 28px",
        background: "#fff",
        borderTop: "1px solid #DFE5EB",
        font: "16px sans-serif",
        color: "#172B40",
      });
      document.body.append(e);
    }
    e.textContent = text;
  }, text);
}
async function hold(ms = 1800) {
  await page.waitForTimeout(ms);
} // Deliberate reading pauses in the recorded walkthrough.
try {
  await page.goto(base + "/investigations/");
  await page.getByRole("button", { name: /California: Q2 to Q3 2025/ }).click();
  await page.locator(".saved-answer").waitFor();
  await caption(
    "1. A saved Qwen3 investigation over the real frozen CFPB snapshot.",
  );
  await hold(2800);
  await page.locator(".quantity-link").first().click();
  await caption(
    "2. Click a number to inspect its filters, denominator and calculation.",
  );
  await hold(2200);
  const sourceClaim = page
    .locator(".claim-list li")
    .filter({ hasText: /Complaint [0-9]+, received/ })
    .first();
  await sourceClaim.getByRole("button", { name: /Show evidence/ }).click();
  await page.getByRole("link", { name: "View original CFPB record" }).waitFor();
  await caption(
    "Source records preserve company names and response fields. Narratives are unavailable.",
  );
  await hold(2300);
  await page.getByRole("tab", { name: "Execution", exact: true }).click();
  await page
    .locator(".trace-panel summary")
    .filter({ hasText: "compare_periods" })
    .click();
  await caption(
    "The execution panel shows actual calls, arguments, results, timing and errors.",
  );
  await hold(2400);
  await page
    .getByRole("button", { name: /A comparison that needs clarification/ })
    .click();
  await page
    .locator(".saved-answer")
    .filter({ hasText: "Please specify" })
    .waitFor();
  await caption(
    "3. Missing comparison information produces a clarification, not invented filters.",
  );
  await hold(2400);
  await page.getByRole("link", { name: "Evaluation", exact: true }).click();
  await page.getByRole("heading", { name: "Workflow comparison" }).waitFor();
  await page
    .getByRole("heading", { name: "Workflow comparison" })
    .scrollIntoViewIfNeeded();
  await caption(
    "4. Inspect actual fixed-set measurements. Semantic support and full-task accuracy remain unreviewed.",
  );
  await hold(3200);
  const index = await (
    await context.request.get(base + "/data/evaluations.json")
  ).json();
  const sample =
    index.cases.find(
      (c) => c.model === "qwen3:8b" && !c.automatic_checks_pass,
    ) ??
    index.cases.find((c) => c.model === "qwen3:8b") ??
    index.cases.find((c) => c.model === "qwen3:4b");
  if (sample) {
    await page
      .getByRole("combobox", { name: "Workflow", exact: true })
      .selectOption(sample.model);
    await page.getByLabel("Search questions").fill(sample.case_id);
    await page
      .getByRole("button", {
        name: new RegExp(`Inspect ${sample.case_id} · Qwen3`),
      })
      .click();
    await page
      .locator("#case-detail")
      .getByRole("heading", { name: "Actual answer", exact: true })
      .waitFor();
    await caption(
      "Each case retains its expected behavior, actual answer, checks and supporting evidence.",
    );
    await hold(3000);
  }
  await fs.mkdir(path.join(root, "outputs"), { recursive: true });
  await context.close();
  await page
    .video()
    .saveAs(path.join(root, "outputs/ledgerlens-walkthrough.webm"));
  await fs.writeFile(
    path.join(root, "outputs/walkthrough-chapters.json"),
    JSON.stringify(
      {
        label:
          "Actual static saved-run walkthrough; no live inference is simulated",
        chapters,
      },
      null,
      2,
    ),
  );
  console.log("Recorded outputs/ledgerlens-walkthrough.webm");
} finally {
  await browser.close();
}
