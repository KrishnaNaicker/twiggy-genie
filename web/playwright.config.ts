import { defineConfig } from "@playwright/test";

export const SITE = "http://localhost:3217";

export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  reporter: "list",
  timeout: 20_000,
  expect: { timeout: 6_000 },
  use: { baseURL: SITE, channel: "chrome", trace: "retain-on-failure" },
  webServer: [{ command: "npx next start -p 3217", url: SITE }],
});
