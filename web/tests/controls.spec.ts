import { expect, test } from "@playwright/test";

test("drop zone rejects a pdf with a visible message", async ({ page }) => {
  await page.route("**/api/runs", (route) => route.fulfill({ json: { run_id: "x" } }));
  await page.goto("/?source=mock&speed=20");
  await page.getByTestId("dropzone-input").setInputFiles({ name: "rfp.pdf", mimeType: "application/pdf", buffer: Buffer.from("x") });
  await expect(page.getByTestId("drop-message")).toContainText(".md or .txt");
});

test("speed picker changes the replay speed", async ({ page }) => {
  await page.goto("/?source=mock&speed=20");
  await page.getByTestId("speed-5").click();
  await expect(page.getByTestId("run-status")).toHaveAttribute("data-speed", "5");
});
