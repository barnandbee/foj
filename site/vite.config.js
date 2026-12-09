import { defineConfig } from 'vite'
import { fileURLToPath } from 'node:url'
import { createHash } from 'node:crypto'

const GOOGLE_FONTS =
  '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' +
  '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Libre+Caslon+Text&display=swap">'

// Sign-in screen (src/gate.js): building with SITE_USERNAME and SITE_PASSWORD set puts a hash of
// the two in the build, never the password itself. Without them the site opens with no sign-in.
const loginUser = (process.env.SITE_USERNAME || '').trim().toLowerCase()
const loginPass = (process.env.SITE_PASSWORD || '').trim()
const LOGIN_HASH = loginUser && loginPass ? createHash('sha256').update(`wfe-login:${loginUser}:${loginPass}`).digest('hex') : ''

// Relative base so the build works at any path (GitHub Pages project site or a preview host).
// `vite build --mode preview` swaps the self-hosted fonts for Google Fonts.
export default defineConfig(({ mode }) => ({
  base: './',
  define: { __LOGIN_HASH__: JSON.stringify(LOGIN_HASH) },
  build: { outDir: mode === 'preview' ? 'dist-preview' : 'dist', assetsInlineLimit: 0, chunkSizeWarningLimit: 900 },
  resolve: {
    alias: mode === 'preview' ? [{ find: /^\.\/fonts\.js$/, replacement: fileURLToPath(new URL('./src/fonts-remote.js', import.meta.url)) }] : [],
  },
  plugins: [
    {
      name: 'preview-fonts',
      transformIndexHtml: (html) => (mode === 'preview' ? html.replace('</head>', `${GOOGLE_FONTS}\n</head>`) : html),
    },
  ],
}))
