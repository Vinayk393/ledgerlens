import { test, expect } from "@playwright/test";
import path from "node:path";
import { readFile } from "node:fs/promises";
import AxeBuilder from "@axe-core/playwright";

for (const width of [390, 768, 1440]) {
  test(`Editorial Explore retains data and interactions at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 1000 });
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    const requests: string[] = [];
    page.on("request", (r) => requests.push(r.url()));
    await page.goto("/explore/");
    await expect(
      page.getByRole("heading", {
        name: "Credit-card complaints",
        exact: true,
      }),
    ).toBeVisible();
    await expect(page.locator(".subtitle")).toHaveText(
      "California · Q2 and Q3 2025",
    );
    await expect(page.locator(".finding")).toHaveText(
      "Recorded complaints increased by 751, from 2,660 to 3,411.",
    );
    const summary = page.getByRole("region", { name: "Comparison summary" });
    await expect(summary).toContainText("+751");
    await expect(summary).toContainText("2,660");
    await expect(summary).toContainText("3,411");
    await expect(summary).toContainText("+28.2%");
    await expect(
      page.getByRole("img", { name: /Monthly complaint counts/ }),
    ).toBeVisible();
    await expect(
      page.getByRole("list", { name: /Top issues ranked/ }).locator("li"),
    ).toHaveCount(8);
    await expect(
      page.getByRole("button", {
        name: "Filter by issue: Problem with a company's investigation into an existing problem",
        exact: true,
      }),
    ).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBeTruthy();
    expect(
      await page
        .locator(".issue-select")
        .evaluateAll((nodes) =>
          nodes.every(
            (n) =>
              n.scrollWidth <= n.clientWidth + 1 &&
              getComputedStyle(n).textOverflow !== "ellipsis",
          ),
        ),
    ).toBeTruthy();
    expect(
      await page.locator("h1").evaluate((n) => getComputedStyle(n).fontFamily),
    ).toContain("Source Serif 4");
    expect(
      await page
        .locator("button,select,input")
        .evaluateAll((nodes) =>
          nodes
            .filter((n) => n.getBoundingClientRect().width > 0)
            .every((n) => parseFloat(getComputedStyle(n).fontSize) >= 14),
        ),
    ).toBeTruthy();
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({
      path: path.resolve("../outputs", `explore-revised-${width}-full.png`),
      fullPage: true,
    });
    await page.screenshot({
      path: path.resolve("../outputs", `explore-revised-${width}.png`),
    });
    await page
      .getByRole("img", { name: /Monthly complaint counts/ })
      .scrollIntoViewIfNeeded();
    const chartBox = await page
      .getByRole("img", { name: /Monthly complaint counts/ })
      .boundingBox();
    if (chartBox) {
      await page.mouse.move(
        chartBox.x + chartBox.width * 0.4,
        chartBox.y + chartBox.height * 0.5,
      );
      await expect(page.locator(".chart-tooltip")).toBeVisible();
      await expect(page.locator(".chart-tooltip")).not.toContainText("NaN");
    }
    await page.getByText("See calculation", { exact: true }).click();
    await expect(page.locator(".summary-calculation")).toContainText(
      "3,411 − 2,660 = +751",
    );
    await expect(page.locator(".summary-calculation")).toContainText(
      "28.2331%",
    );
    await page.getByText("See calculation", { exact: true }).click();
    await page
      .getByRole("button", { name: /Open complaint/ })
      .first()
      .click();
    await expect(page.getByRole("dialog")).toContainText(
      "Unavailable in this snapshot",
    );
    await expect(
      page.getByRole("link", { name: "View original CFPB record" }),
    ).toHaveAttribute("href", /search\/detail\/\d+/);
    await page.keyboard.press("Escape");
    if (width < 700)
      await page
        .getByRole("button", { name: "Analysis filters", exact: true })
        .click();
    const form =
      width < 700 ? page.getByRole("dialog") : page.locator(".desktop-filters");
    await form
      .getByRole("combobox", { name: "Geography", exact: true })
      .selectOption("NY");
    expect(new URL(page.url()).searchParams.get("state")).not.toBe("NY");
    await expect(
      form.getByText("Selections have not been applied."),
    ).toBeVisible();
    await form
      .getByRole("button", { name: "Apply filters", exact: true })
      .click();
    await expect(page).toHaveURL(/state=NY/);
    await expect(page.locator(".subtitle")).toHaveText("NY · Q2 and Q3 2025");
    await expect(page.locator(".finding")).not.toContainText(
      "from 2,660 to 3,411",
    );
    await page.goBack();
    await expect(page.locator(".finding")).toContainText("from 2,660 to 3,411");
    const dl = page.waitForEvent("download");
    await page.getByRole("button", { name: "Export CSV", exact: true }).click();
    const saved = await dl;
    expect(saved.suggestedFilename()).toBe(
      "ledgerlens-filtered-aggregates.csv",
    );
    const csv = await readFile((await saved.path())!, "utf8");
    expect(csv).toContain("snapshot_id");
    expect(csv).toContain("cfpb-2024-2025-2737cb4ab976");
    await page
      .getByRole("button", {
        name: "Filter by issue: Getting a credit card",
        exact: true,
      })
      .focus();
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(/issue=Getting/);
    await expect(
      page.getByRole("button", { name: "Remove issue filter" }),
    ).toContainText("Getting a credit card");
    await page.getByRole("button", { name: "Remove issue filter" }).click();
    await expect(page.locator(".finding")).toContainText("from 2,660 to 3,411");
    await page.locator(".methods-section summary").click();
    await expect(page.locator(".methods-section")).toContainText(
      "2737cb4ab976",
    );
    expect(requests.some((u) => /:(8000|11434|54329)\//.test(u))).toBeFalsy();
    expect(errors).toEqual([]);
  });
  test(`Accessible editorial controls at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 1000 });
    await page.goto("/explore/");
    await expect(page.locator(".finding")).toBeVisible();
    expect(
      (
        await new AxeBuilder({ page })
          .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
          .analyze()
      ).violations,
    ).toEqual([]);
    await page
      .getByRole("button", {
        name: /See calculation for Getting a credit card:/,
      })
      .click();
    expect(
      (
        await new AxeBuilder({ page })
          .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
          .analyze()
      ).violations,
    ).toEqual([]);
  });
}
test("keyboard, empty examples and existing status behavior", async ({
  page,
}) => {
  await page.goto("/explore/");
  await expect(page.locator(".finding")).toBeVisible();
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("link", { name: "Skip to analysis" }),
  ).toBeFocused();
  await page
    .getByRole("searchbox", { name: "Search selected examples" })
    .fill("NO_SUCH_ID");
  await expect(
    page.getByText("No selected examples match.", { exact: false }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Evaluation", exact: true }).click();
  await expect(page).toHaveURL(/\/evaluation\//);
  await expect(
    page.getByRole("heading", {
      name: "Workflow comparison",
    }),
  ).toBeVisible();
});
test("real loading failure and retry", async ({ page }) => {
  await page.route("**/data/shards/CA.json", (r) =>
    r.fulfill({ status: 503, body: "Unavailable" }),
  );
  await page.goto("/explore/");
  await expect(page.locator(".error[role=alert]")).toContainText(
    "could not be loaded",
  );
  await page.unroute("**/data/shards/CA.json");
  await page.getByRole("button", { name: "Retry", exact: true }).click();
  await expect(page.locator(".finding")).toContainText("from 2,660 to 3,411");
});
