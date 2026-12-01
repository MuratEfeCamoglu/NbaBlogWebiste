import { defineConfig, devices } from "@playwright/test";

const PORT = 3100;

export default defineConfig({
  testDir: "tests/e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  reporter: "list",
  // Pages live under /altust/; tests use relative paths such as "siralama".
  use: { baseURL: `http://localhost:${PORT}/altust/` },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: `npm run build && npm run preview -- --port ${PORT} --strictPort`,
    url: `http://localhost:${PORT}/altust/`,
    // Always start a fresh server so a stale one never answers for this build.
    reuseExistingServer: false,
    timeout: 180_000,
  },
});
