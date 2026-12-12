import { defineConfig } from "@playwright/test";

const database = "e2e/undercover.db";
const api = "http://127.0.0.1:8001";

export default defineConfig({
  testDir: "e2e",
  outputDir: "e2e/test-results",
  reporter: "list",
  use: { baseURL: "http://localhost:5174" },
  webServer: [
    {
      command:
        "node e2e/reset.mjs && uv run -m uvicorn backend.main:app --port 8001",
      url: `${api}/api/health`,
      env: { UNDERCOVER_DB: database },
      reuseExistingServer: false,
    },
    {
      command: "npx vite dashboard --port 5174 --strictPort",
      url: "http://localhost:5174",
      env: { UNDERCOVER_API_URL: api },
      reuseExistingServer: false,
    },
  ],
});
