import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const BACKEND = 'http://127.0.0.1:8000'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Every backend route lives under /api, so this is the only prefix that
    // ever needs proxying. The rest of the path space is free for the
    // frontend's own client-side routes (including /verify and /admin,
    // which would otherwise collide with API paths of the same name on a
    // real page load or refresh, not just client-side navigation).
    proxy: {
      '/api': BACKEND,
    },
  },
})
