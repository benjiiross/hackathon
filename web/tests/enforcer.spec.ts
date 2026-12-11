import { expect, test } from "@playwright/test";

test("REVISE banner, pricing rejected, then ship it and two artifacts", async ({ page }) => {
  await page.goto("/?source=mock&speed=10");
  await page.waitForFunction(
    () => document.querySelector('[data-testid="agent-pricing"]')?.getAttribute("data-status") === "rejected",
    undefined,
    { polling: "raf", timeout: 30_000 },
  );
  await expect(page.getByTestId("revise-banner")).toContainText("Sent back to work");
  await expect(page.getByTestId("revise-culprits")).toContainText("pricing");
  await expect(page.getByTestId("ship-it")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByTestId("artifact-docx")).toBeVisible();
  await expect(page.getByTestId("artifact-pptx")).toBeVisible();
});

test("easter egg after 3 enforcer clicks", async ({ page }) => {
  await page.goto("/?source=mock&speed=20");
  const enforcer = page.getByTestId("agent-enforcer");
  await enforcer.click();
  await enforcer.click();
  await expect(page.getByTestId("easter-egg")).toHaveCount(0);
  await enforcer.click();
  await expect(page.getByTestId("easter-egg")).toContainText("Père Fouettard");
});
