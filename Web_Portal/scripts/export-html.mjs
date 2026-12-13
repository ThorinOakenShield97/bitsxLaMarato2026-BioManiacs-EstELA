import { build } from 'vite'
import { writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

const root = fileURLToPath(new URL('../', import.meta.url))
const result = await build({
  root,
  configFile: false,
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': fileURLToPath(new URL('../src/', import.meta.url)) } },
  build: {
    write: false,
    modulePreload: false,
    assetsInlineLimit: Infinity,
    rolldownOptions: { output: { codeSplitting: false } },
  },
})

const files = result.output
const script = files.find(file => file.type === 'chunk')
const style = files.find(file => file.fileName.endsWith('.css'))
const page = files.find(file => file.fileName === 'index.html')
if (files.length !== 3 || !page || !script || !style) {
  throw new Error('Expected one HTML page, one script and one stylesheet')
}
// The application entry runs after the root element exists, as with a deferred module.
const html = page.source
  .replace(/<script\b[^>]*\bsrc="[^"]+"[^>]*><\/script>/, '')
  .replace(/<link\b[^>]*rel="stylesheet"[^>]*>/, () => '<style>' + style.source + '</style>')
  .replace('</body>', () => '<script type="module">' + script.code.replace(/<\/script/gi, '<\\/script') + '</script></body>')
await writeFile(new URL('../../EstELA.html', import.meta.url), html)
