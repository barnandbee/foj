import { defineConfig } from 'vite'

// Relative base so the build works at any path (GitHub Pages project site or a preview host).
export default defineConfig({
  base: './',
  build: { outDir: 'dist', assetsInlineLimit: 0, chunkSizeWarningLimit: 900 },
})
