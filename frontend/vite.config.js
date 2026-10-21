import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// In development, /api calls are proxied to the FastAPI backend (uvicorn on port 8000).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': process.env.CFOX_API_URL || 'http://127.0.0.1:8000' },
  },
})
