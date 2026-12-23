import { defineConfig } from "@playwright/test";

// The API's test server allows exactly this address. See backend/tests/website_server.py.
const SITE = "http://localhost:3217";
export const API = "http://localhost:8217";

export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  reporter: "list",
  timeout: 20_000,
  expect: { timeout: 6_000 },
  use: { baseURL: SITE, channel: "chrome", trace: "retain-on-failure" },
  webServer: [
    { command: "npx next start -p 3217", url: SITE },
    {
      command: "docker compose up -d --wait && uv run python -m tests.website_server",
      cwd: "../backend",
      url: `${API}/health`,
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
    },
  ],
});
