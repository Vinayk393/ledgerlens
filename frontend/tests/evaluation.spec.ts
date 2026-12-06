import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "node:path";
for (const width of [390, 768, 1440]) {
  test(`Evaluation evidence and keyboard inspection at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 1000 });
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto("/evaluation/");
    await expect(
      page.getByRole("heading", { name: "Workflow comparison" }),
    ).toBeVisible();
    await page
      .getByRole("combobox", { name: "Workflow", exact: true })
      .selectOption("structured-workflow");
    await page.getByLabel("Search questions").fill("development-01");
    const button = page.getByRole("button", {
      name: /Inspect development-01 · Structured filter-and-report/,
      exact: true,
    });
    await button.focus();
    await page.keyboard.press("Enter");
    await expect(page.locator("#case-detail")).toContainText("Actual answer");
    await expect(page.locator("#case-detail")).toContainText("2,660");
    await expect(page.locator("#case-detail")).toContainText("unreviewed");
    await page
      .getByText("Claims, supporting evidence and actual execution", {
        exact: true,
      })
      .click();
    await expect(page.locator("#case-detail")).toContainText(
      "aggregate_complaints",
    );
    await expect(page.locator("#case-detail")).toContainText("2660");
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
      .getByText("Claims, supporting evidence and actual execution", {
        exact: true,
      })
      .click();
    await page.evaluate(() => scrollTo(0, 0));
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({
      path: path.resolve("../outputs", `evaluation-${width}-full.png`),
      fullPage: true,
    });
    await page.getByLabel("Search questions").fill("no-such-case-zz");
    await expect(
      page.getByText("No matching recorded predictions."),
    ).toBeVisible();
    await page.getByRole("button", { name: "Reset search" }).click();
    await expect(
      page.getByRole("button", {
        name: /Inspect development-01 · Structured filter-and-report/,
      }),
    ).toBeVisible();
    expect(errors).toEqual([]);
  });
}
test("Evaluation outcome and task filters surface recorded failures", async ({ page }) => {
  await page.goto("/evaluation/");
  await page.getByRole("button", { name: "Jump to failures" }).click();
  await expect(page.getByText("held_out-39").first()).toBeVisible();
  await page.getByLabel("Task type").selectOption("tool_failure");
  await expect(page.getByText("held_out-39").first()).toBeVisible();
  await expect(page.getByText("held_out-40").first()).toBeVisible();
  await expect(page.getByText("development-01")).toHaveCount(0);
});
test("Evaluation downloads never manufacture reviewed scores", async ({
  request,
}) => {
  const index = await (await request.get("/data/evaluations.json")).json();
  expect(index.publication_status).toBe("published");
  for (const model of index.models) {
    if ((model.human_reviewed ?? 0) < model.expected)
      expect(model.full_task_success).toBeNull();
    if (model.completed < 60)
      expect(model.automatic_checks_pass).toBeUndefined();
  }
  const row = index.cases.find(
    (c: { model: string; case_id: string }) =>
      c.model === "structured-workflow" && c.case_id === "development-01",
  );
  const detail = await (await request.get(row.artifact)).json();
  expect(detail.case.expected.count).toBe(2660);
  if (!detail.human_review) {
    expect(detail.scoring.full_task_success).toBeNull();
    expect(detail.scoring.human_evidence_support).toBe("unreviewed");
  } else {
    expect(detail.human_review.run_id).toBe(detail.record.id);
    expect(detail.scoring.full_task_success).toBe(
      detail.human_review.full_task_success,
    );
  }
});
