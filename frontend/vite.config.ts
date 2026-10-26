import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  // During development (npm run dev) API calls go to the RenalSense server: python backend/run.py
  server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
})
