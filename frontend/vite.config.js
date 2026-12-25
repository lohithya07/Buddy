import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// In development and preview, /api is proxied to the FastAPI backend.
const apiTarget = process.env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8000'

// Hostnames the dev/preview server answers to. Vite rejects unknown Host
// headers; inside a GitHub Codespace the server is reached as
// <codespace-name>-5173.app.github.dev, so the whole *.app.github.dev domain
// is allowed. localhost and IP addresses are allowed by Vite anyway.
const allowedHosts = ['.app.github.dev']

export default defineConfig({
  plugins: [react()],
  define: {
    __BUILD_TIME__: JSON.stringify(new Date().toISOString()),
  },
  server: {
    host: true,
    port: 5173,
    allowedHosts,
    proxy: { '/api': { target: apiTarget, changeOrigin: true } },
  },
  preview: {
    host: true,
    port: 4173,
    allowedHosts,
    proxy: { '/api': { target: apiTarget, changeOrigin: true } },
  },
})
