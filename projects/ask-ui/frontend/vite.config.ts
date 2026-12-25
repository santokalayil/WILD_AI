import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // In development the page runs on :5173 and the API on :8000; this keeps them one origin.
  server: { proxy: { '/api': 'http://localhost:8000' } },
  test: { environment: 'node' },
})
