import { expect, test } from "@playwright/test";

test("board renders 6 agents, specialists think in parallel, run finishes", async ({ page }) => {
  await page.goto("/?source=mock&speed=10");
  for (const id of ["coordinator", "pricing", "legal", "technical_fit", "competitive", "enforcer"]) {
    await expect(page.getByTestId(`agent-${id}`)).toBeVisible();
  }
  await page.waitForFunction(
    () =>
      ["pricing", "legal", "technical_fit", "competitive"].every(
        (id) => document.querySelector(`[data-testid="agent-${id}"]`)?.getAttribute("data-status") === "thinking",
      ),
    undefined,
    { polling: "raf", timeout: 30_000 },
  );
  await expect(page.getByTestId("run-status")).toHaveText("finished", { timeout: 40_000 });
  await expect(page.getByTestId("timeline-line")).toHaveCount(80);
  await page.screenshot({ path: "test-results/board.png" });
});
