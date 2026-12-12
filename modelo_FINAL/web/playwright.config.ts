import { defineConfig } from '@playwright/test'

const baseURL = 'http://127.0.0.1:4189'
export default defineConfig({
  testDir: './tests/e2e',
  use: { baseURL, channel: process.env.PW_CHANNEL },
  webServer: { command: 'npm run preview -- --host 127.0.0.1 --port 4189 --strictPort', url: baseURL },
  expect: { timeout: 3500 },
})
