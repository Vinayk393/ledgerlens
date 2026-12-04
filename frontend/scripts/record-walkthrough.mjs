/** Record actual public UI and artifacts; no generated model activity is shown. */
import { chromium } from "@playwright/test";
import { copyFile, mkdir, writeFile } from "node:fs/promises";
import { resolve } from "node:path";

const origin = process.env.PLAYWRIGHT_BASE_URL ?? "http://host.docker.internal:8765";
const output = resolve("../outputs");
const capture = resolve("../work/walkthrough-capture");
await mkdir(output, { recursive: true });
await mkdir(capture, { recursive: true });
const browser = await chromium.launch();
const context = await browser.newContext({
  viewport: { width: 1440, height: 900 },
  recordVideo: { dir: capture, size: { width: 1440, height: 900 } },
  reducedMotion: "reduce",
});
const page = await context.newPage();
const video = page.video();
const chapters = [];
const start = Date.now();
const chapter = (name) => chapters.push({ name, seconds: +(Date.now() - start).toFixed(0) / 1000 });
const pause = (ms = 1800) => page.waitForTimeout(ms);
try {
  await page.goto(origin + "/", { waitUntil: "domcontentloaded" });
  await page.getByText("Recorded complaints increased by 751", { exact: false }).waitFor();
  chapter("Real California Q2–Q3 comparison");
  await pause(2200);
  await page.getByText("See calculation", { exact: true }).click();
  await page.getByText("3,411 − 2,660 = +751").waitFor();
  chapter("Calculation and evidence");
  await pause();

  await page.getByRole("link", { name: "Investigations", exact: true }).click();
  await page.getByRole("button", { name: /California: Q2 2025 count/ }).click();
  await page.locator(".saved-answer").getByText("2,660 distinct complaints", { exact: false }).waitFor();
  chapter("Actual saved model investigation");
  await pause();
  await page.locator(".quantity-link").first().click();
  await page.locator(".resolved-evidence").getByText("2660", { exact: true }).waitFor();
  await pause();
  await page.getByRole("tab", { name: "Execution", exact: true }).click();
  await page.locator(".trace-panel summary").filter({ hasText: "aggregate_complaints" }).click();
  chapter("Observed tool call and result");
  await pause();
  await page.getByRole("button", { name: /Earlier bounded-generation failure/ }).click();
  await page.getByRole("heading", { name: "Run did not produce a validated answer" }).waitFor();
  chapter("Recorded failure example");
  await pause();

  await page.getByRole("link", { name: "Evaluation", exact: true }).click();
  await page.getByRole("heading", { name: "Workflow comparison" }).waitFor();
  chapter("Measured fixed-case evaluation");
  await pause(2800);
  await page.getByRole("combobox", { name: "Workflow", exact: true }).selectOption("qwen3:8b");
  await page.getByLabel("Search questions").fill("development-01");
  await page.getByRole("button", { name: /Inspect development-01 · Qwen3 8B/ }).click();
  await page.locator("#case-detail").getByText("Actual answer").waitFor();
  chapter("Inspectable individual result");
  await pause(2600);
} finally {
  await context.close();
  await browser.close();
}
await copyFile(await video.path(), resolve(output, "ledgerlens-walkthrough.webm"));
await writeFile(resolve(output, "walkthrough-chapters.json"), JSON.stringify({
  source: origin,
  recorded_at: new Date().toISOString(),
  duration_seconds: +(Date.now() - start).toFixed(0) / 1000,
  chapters,
}, null, 2) + "\n");
console.log(JSON.stringify({ output: resolve(output, "ledgerlens-walkthrough.webm"), chapters }));
