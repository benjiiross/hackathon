import { existsSync } from "node:fs";
import { homedir } from "node:os";
import { defineConfig } from "@playwright/test";

const port = Number(process.env.WEB_PORT ?? 3000);
const cached = `${homedir()}/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome`;
const executablePath = process.env.PW_CHROMIUM ?? (existsSync(cached) ? cached : undefined);

export default defineConfig({
  testDir: "tests",
  timeout: 60_000,
  use: {
    baseURL: `http://localhost:${port}`,
    viewport: { width: 1920, height: 1080 },
    launchOptions: { executablePath },
  },
  webServer: {
    command: "npm run dev",
    url: `http://localhost:${port}`,
    reuseExistingServer: true,
    timeout: 60_000,
    env: { WEB_PORT: String(port) },
  },
});
