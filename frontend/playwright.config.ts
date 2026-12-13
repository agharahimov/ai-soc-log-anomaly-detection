import { defineConfig } from "@playwright/test";

const externalUrl = process.env.SOC_TEST_URL;
const baseURL = externalUrl ?? "http://127.0.0.1:18273";

export default defineConfig({
  testDir: "./tests",
  timeout: 45_000,
  use: {
    baseURL,
    browserName: "chromium",
    actionTimeout: 7000,
    viewport: { width: 1440, height: 1000 },
    trace: "retain-on-failure"
  },
  webServer: externalUrl ? undefined : [
    {
      command: "python -m tests.serve_browser",
      cwd: "../backend",
      url: "http://127.0.0.1:18200/api/health",
      gracefulShutdown: { signal: "SIGTERM", timeout: 5000 }
    },
    {
      command: "npm run preview -- --port 18273 --strictPort",
      env: { SOC_API_TARGET: "http://127.0.0.1:18200" },
      url: baseURL,
      gracefulShutdown: { signal: "SIGTERM", timeout: 5000 }
    }
  ]
});
