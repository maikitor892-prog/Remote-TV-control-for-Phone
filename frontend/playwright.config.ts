import { defineConfig } from "@playwright/test";
import { randomBytes } from "node:crypto";
import { existsSync } from "node:fs";
process.env.TEST_PASSWORD ||= randomBytes(24).toString("hex");
const baseURL = "http://127.0.0.1:18765";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  use: {
    actionTimeout: 5000,
    baseURL,
    viewport: { width: 390, height: 844 },
    launchOptions: {
      executablePath: existsSync("/usr/bin/chromium")
        ? "/usr/bin/chromium"
        : undefined,
    },
  },
  webServer: {
    command: "cd .. && .venv/bin/python -m tests.e2e",
    url: baseURL,
    timeout: 30000,
  },
});
