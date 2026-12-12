import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: { rolldownOptions: { output: { codeSplitting: { groups: [
    { name: "schema", test: /node_modules\/ajv/ },
    { name: "science", test: /model\/resultados\// },
    { name: "charts", test: /node_modules\/(recharts|d3-|victory-vendor|@reduxjs|redux|react-redux)/ },
    { name: "react", test: /node_modules\/(react|react-dom|scheduler)\// },
  ] } } } },
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  optimizeDeps: { entries: ['index.html'] },
  server: { watch: { ignored: ['**/model/**', '**/docs/**'] } },
  test: { dir: 'tests', exclude: ['**/e2e/**'] },
})
