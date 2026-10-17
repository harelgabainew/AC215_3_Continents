import { defineConfig } from '@playwright/test';

if (!process.env.PLAYWRIGHT_BASE_URL) {
  throw new Error(
    'Run the isolated tests/frontend_integration/compose.yaml stack.',
  );
}

// One Chromium smoke test of the actual production HTTP path, without API routes.
export default defineConfig({
  testDir: './tests/integration',
  timeout: 30_000,
  forbidOnly: !!process.env.CI,
  workers: 1,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: process.env.PLAYWRIGHT_BASE_URL,
    browserName: 'chromium',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
});
