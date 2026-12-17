import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The React app runs on port 5173. Any request that starts with /api is passed on to
// FastAPI on port 8000, so the browser only ever talks to one address (no CORS problems).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: { '/api': 'http://localhost:8000' },
  },
})
