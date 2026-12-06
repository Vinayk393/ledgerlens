import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

for (const width of [390, 1440]) {
  test(`Cover explains evidence-first workflow at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 1000 });
    await page.goto("/");
    await expect(page.getByRole("heading", { name: /Do you trust AI summaries/i })).toBeVisible();
    await expect(page.getByRole("link", { name: "Get started" })).toHaveAttribute("href", "/explore/");
    await expect(page.getByText("165,967").first()).toBeVisible();
    await expect(page.getByText("PostgreSQL results reconciled against DuckDB")).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
    expect(await new AxeBuilder({ page }).analyze()).toEqual(expect.objectContaining({ violations: [] }));
  });
}
