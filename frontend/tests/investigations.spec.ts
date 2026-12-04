import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "node:path";
for (const width of [390, 768, 1440]) {
  test(`Real saved recording and trace at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 1000 });
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto("/investigations/");
    await page
      .getByRole("button", { name: /California: Q2 2025 count/ })
      .click();
    await expect(page.locator(".saved-answer")).toContainText(
      "2,660 distinct complaints",
    );
    await expect(page.locator(".recorded-label")).toContainText(
      "Saved model run · qwen3:4b",
    );
    await expect(page.locator(".run-answer")).toContainText(
      "The model selected the claims and evidence.",
    );
    await page.locator(".quantity-link").first().click();
    await expect(page.locator(".resolved-evidence")).toContainText("2660");
    await page.getByRole("tab", { name: "Execution", exact: true }).click();
    await page
      .locator(".trace-panel summary")
      .filter({ hasText: "aggregate_complaints" })
      .click();
    await expect(page.locator(".trace-panel")).toContainText(
      '"period": "2025-Q2"',
    );
    await expect(page.locator(".trace-panel")).toContainText('"count": 2660');
    await expect(page.locator(".trace-panel")).toContainText(
      '"start": "2025-04-01"',
    );
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBeTruthy();
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({
      path: path.resolve("../outputs", `investigations-${width}-full.png`),
      fullPage: true,
    });
    expect(
      (
        await new AxeBuilder({ page })
          .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
          .analyze()
      ).violations,
    ).toEqual([]);
    await page
      .getByRole("link", { name: "Change filters in manual exploration" })
      .click();
    await expect(
      page.getByRole("heading", {
        name: "Credit-card complaints",
        exact: true,
      }),
    ).toBeVisible();
    await expect(page.locator(".saved-answer")).toHaveCount(0);
    expect(new URL(page.url()).searchParams.has("run")).toBeFalsy();
    await page.goBack();
    await expect(page.locator(".saved-answer")).toContainText(
      "2,660 distinct complaints",
    );
    await page
      .getByRole("button", { name: /Earlier bounded-generation failure/ })
      .click();
    await expect(
      page.getByRole("heading", {
        name: "Run did not produce a validated answer",
      }),
    ).toBeVisible();
    await expect(page.locator(".saved-answer")).toHaveCount(0);
    expect(errors).toEqual([]);
  });
}
test("Methodology and evaluation retain honest source/evaluation limitations", async ({
  page,
}) => {
  await page.goto("/methodology/");
  await expect(
    page.getByRole("heading", { name: "Data and methods", exact: true }),
  ).toBeVisible();
  await expect(page.locator("main")).toContainText("165,967");
  await expect(page.locator("main")).toContainText("637");
  await expect(page.locator("main")).toContainText(
    "removed complaint narratives",
  );
  await page.getByRole("link", { name: "Evaluation", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Workflow comparison" }),
  ).toBeVisible();
  await expect(page.locator("main")).toContainText(
    "Full-task accuracy and evidence-support scores withheld",
  );
  await expect(page.locator("table").first()).toContainText(
    "Awaiting human review",
  );
  expect(
    (
      await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
        .analyze()
    ).violations,
  ).toEqual([]);
});
test("Recording downloads contain actual calls and no private model output fields", async ({
  request,
}) => {
  const index = await (await request.get("/data/investigations.json")).json();
  const count = index.runs.find(
    (r: { title: string }) => r.title === "California: Q2 2025 count",
  );
  expect(count).toBeTruthy();
  const run = await (
    await request.get(`/data/investigations/${count.id}.json`)
  ).json();
  expect(run.events[0].name).toBe("aggregate_complaints");
  expect(run.provenance.model.digest).toMatch(/^[a-f0-9]{64}$/);
  expect(run.settings.num_ctx).toBe(4096);
  expect(run.validation.checks.tool_results_match_duckdb).toBeTruthy();
  expect(run.review_status).toBe("reference_checked");
  expect(run.validation.text_support_review).toContain("Not human-reviewed");
  for (const entry of run.model_requests) {
    expect(entry).not.toHaveProperty("thinking");
    expect(entry).not.toHaveProperty("response");
  }
  expect(run.model_final.claims.length).toBeGreaterThan(0);
  expect(index.publication_status).toBe("unpublished");
});

test("Old placeholder bookmarks open actual working pages", async ({
  page,
}) => {
  for (const [hash, heading] of [
    ["investigations", "Saved investigations"],
    ["evaluation", "Evaluation"],
    ["methodology", "Data and methods"],
  ]) {
    await page.goto("/#" + hash);
    await expect(page).toHaveURL(new RegExp("/" + hash + "/$"));
    await expect(
      page.getByRole("heading", { name: heading, exact: true, level: 1 }),
    ).toBeVisible();
    await expect(
      page.getByText("No validated saved model runs are published yet."),
    ).toHaveCount(0);
  }
});
