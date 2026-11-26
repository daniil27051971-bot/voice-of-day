import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// The browser talks to one origin: Vite proxies /api to the backend.
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    strictPort: true,
    watch: {
      // Docker Desktop on Windows does not always deliver file events to the
      // container through a bind mount; polling keeps HMR reliable in Compose.
      usePolling: process.env.VITE_USE_POLLING === 'true',
      interval: 300,
    },
    proxy: {
      '/api': {
        target: process.env.VITE_PROXY_TARGET || 'http://localhost:8000',
        changeOrigin: false,
      },
    },
  },
});
