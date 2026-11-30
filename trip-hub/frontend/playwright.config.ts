import { defineConfig } from '@playwright/test'
import { resolve } from 'node:path'

export default defineConfig({
  testDir: './e2e',
  workers: 1,
  retries: 0,
  forbidOnly: !!process.env.CI,
  timeout: 60_000,
  use: {
    baseURL: 'http://127.0.0.1:5181',
    channel: 'chrome',
    viewport: { width: 1440, height: 1000 },
    video: process.env.RECORD_DEMO ? { mode: 'on', size: { width: 1440, height: 1000 } } : 'off',
    screenshot: 'only-on-failure',
    launchOptions: { slowMo: process.env.RECORD_DEMO ? 150 : 0 },
  },
  webServer: [
    {
      command: `"${process.env.TRIPHUB_PYTHON || 'python'}" -m uvicorn browser_app:app --app-dir tests --host 127.0.0.1 --port 8011`,
      cwd: resolve(process.cwd(), '..', 'backend'),
      url: 'http://127.0.0.1:8011/health',
      reuseExistingServer: false,
      env: {
        DATABASE_URL: 'sqlite://',
        CORS_ORIGINS: '["http://127.0.0.1:5181"]',
        LLM_INPUT_USD_PER_MILLION: '0',
        LLM_OUTPUT_USD_PER_MILLION: '0',
      },
    },
    {
      command: 'npm run build && npm run preview -- --host 127.0.0.1 --port 5181 --strictPort',
      url: 'http://127.0.0.1:5181',
      reuseExistingServer: false,
      env: { VITE_API_URL: 'http://127.0.0.1:8011' },
    },
  ],
})
