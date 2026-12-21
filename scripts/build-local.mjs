import { build } from 'esbuild'
import { readFile, writeFile, mkdir } from 'node:fs/promises'
import { dirname } from 'node:path'
import postcss from 'postcss'
import tailwindcss from 'tailwindcss'
import autoprefixer from 'autoprefixer'

let envFile = ''
try { envFile = await readFile('.env', 'utf8') } catch {}
const fileApi = envFile.match(/^\s*VITE_API_URL\s*=\s*(.+?)\s*$/m)?.[1]?.replace(/^['"]|['"]$/g, '')
const apiUrl = process.env.VITE_API_URL || fileApi || ''
await mkdir('dist/assets', { recursive: true })
await build({
  entryPoints: ['src/main.tsx'],
  bundle: true,
  minify: true,
  outdir: 'dist/assets',
  entryNames: 'workscope',
  format: 'esm',
  jsx: 'automatic',
  define: {
    'import.meta.env.VITE_API_URL': JSON.stringify(apiUrl),
    'process.env.NODE_ENV': '"production"',
  },
  plugins: [{
    name: 'workscope-styles',
    setup(context) {
      context.onLoad({ filter: /style\.css$/ }, async ({ path }) => {
        const css = await readFile(path, 'utf8')
        const result = await postcss([tailwindcss(), autoprefixer()]).process(css, { from: path })
        return { contents: result.css, loader: 'css', resolveDir: dirname(path) }
      })
    },
  }],
})
const html = await readFile('index.html', 'utf8')
await writeFile('dist/index.html', html.replace(
  '<script type="module" src="/src/main.tsx"></script>',
  '<link rel="stylesheet" href="/assets/workscope.css"/><script type="module" src="/assets/workscope.js"></script>',
))
console.log('Workscope frontend prepared in dist.')
