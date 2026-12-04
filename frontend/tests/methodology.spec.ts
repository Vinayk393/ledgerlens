import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "node:path";
for (const width of [390, 768, 1440]) {
  test(`Methodology remains readable and accessible at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 1000 });
    await page.goto("/methodology/");
    await expect(
      page.getByRole("heading", { name: "Data and methods", exact: true }),
    ).toBeVisible();
    await expect(page.locator("main")).toContainText("165,967");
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
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({
      path: path.resolve("../outputs", `methodology-${width}-full.png`),
      fullPage: true,
    });
  });
}
test("Public routes use static files and have no local-service requests", async ({
  page,
}) => {
  const services: string[] = [];
  page.on("request", (r) => {
    if (/:(8000|11434|54329)\b/.test(r.url())) services.push(r.url());
  });
  for (const route of [
    "/",
    "/investigations/",
    "/evaluation/",
    "/methodology/",
  ]) {
    await page.goto(route, { waitUntil: "domcontentloaded" });
    await expect(page.locator("main h1")).toBeVisible();
    await expect(
      page.getByRole("navigation", { name: "Main navigation" }),
    ).toBeVisible();
  }
  expect(services).toEqual([]);
});
