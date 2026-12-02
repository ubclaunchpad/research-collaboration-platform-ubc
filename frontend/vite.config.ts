import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  server: {
    // /api/* goes to the FastAPI backend, so no CORS setup is needed locally
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
    // fake mode imports ../sample_data/researchers_sample.json
    fs: { allow: ['..'] },
  },
  test: {
    environment: 'jsdom',
  },
})
