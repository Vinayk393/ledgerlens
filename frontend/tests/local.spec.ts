/** Software protocol fixtures replay an existing recording; not new model runs or accuracy measurements. */
import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "node:path";
const localOrigin = () => {
  const url = new URL(
    process.env.PLAYWRIGHT_BASE_URL ?? "http://127.0.0.1:8765",
  );
  url.port = "8000";
  return url.origin;
};
for (const width of [390, 768, 1440]) {
  test(`Local question form, evidence and stale-answer clearing at ${width}px (protocol fixture)`, async ({
    page,
    request,
  }) => {
    const index = await (await request.get("/data/investigations.json")).json();
    const summary = index.runs.find(
      (r: { title: string }) => r.title === "California: Q2 2025 count",
    );
    const recording = await (
      await request.get(`/data/investigations/${summary.id}.json`)
    ).json();
    await page.route("**/investigate", (route) =>
      route.fulfill({ json: recording }),
    );
    await page.setViewportSize({ width, height: 1000 });
    await page.goto(localOrigin() + "/local/");
    await page
      .getByLabel("Research question", { exact: true })
      .fill("How many CA credit-card complaints in Q2 2025?");
    await page
      .getByRole("button", { name: "Ask local model", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "Recorded local answer" }),
    ).toBeVisible();
    await expect(page.locator("main")).toContainText(
      "2,660 distinct complaints",
    );
    await page
      .getByRole("button", { name: /^Inspect evidence E[0-9]+ for claim 1$/ })
      .click();
    await expect(page.getByRole("dialog")).toContainText("2660");
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog")).toHaveCount(0);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBeTruthy();
    expect(
      (
        await new AxeBuilder({ page })
          .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
          .analyze()
      ).violations,
    ).toEqual([]);
    await page
      .getByLabel("Research question", { exact: true })
      .fill("A changed question");
    await expect(
      page.getByRole("heading", { name: "Recorded local answer" }),
    ).toHaveCount(0);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({
      path: path.resolve("../outputs", `local-question-${width}-full.png`),
      fullPage: true,
    });
  });
}
test("Public static origin explains local requirements without contacting the API", async ({
  page,
}) => {
  const calls: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/investigate")) calls.push(r.url());
  });
  await page.goto("/local/", { waitUntil: "domcontentloaded" });
  await expect(
    page.getByRole("heading", { name: "Open the local application" }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Ask local model" }),
  ).toHaveCount(0);
  expect(calls).toEqual([]);
});
test("Local request errors are visible (synthetic service fixture)", async ({
  page,
}) => {
  await page.route("**/investigate", (route) =>
    route.fulfill({
      status: 503,
      json: { detail: "SYNTHETIC TEST FIXTURE: service unavailable" },
    }),
  );
  await page.goto(localOrigin() + "/local/");
  await page
    .getByRole("button", { name: "Ask local model", exact: true })
    .click();
  await expect(
    page.getByRole("alert").filter({ hasText: "SYNTHETIC TEST FIXTURE" }),
  ).toContainText("SYNTHETIC TEST FIXTURE: service unavailable");
  await expect(
    page.getByRole("button", { name: "Ask local model", exact: true }),
  ).toBeEnabled();
});

test("Cancelling closes the actual browser request (synthetic transport fixture)", async ({
  page,
}) => {
  let release!: () => void;
  let entered!: () => void;
  const gate = new Promise<void>((r) => {
    release = r;
  });
  const ready = new Promise<void>((r) => {
    entered = r;
  });
  await page.route("**/investigate", async (route) => {
    entered();
    await gate;
    await route.abort().catch(() => {});
  });
  await page.goto(localOrigin() + "/local/");
  await page
    .getByRole("button", { name: "Ask local model", exact: true })
    .click();
  await ready;
  await expect(page.getByRole("status")).toContainText(
    "The local model is running",
  );
  await page
    .getByRole("button", { name: "Cancel request", exact: true })
    .click();
  release();
  await expect(
    page.getByRole("alert").filter({ hasText: "Cancellation requested" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Recorded local answer" }),
  ).toHaveCount(0);
});
