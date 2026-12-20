import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    strictPort: true,
    proxy: {
      '/api/v1/products': 'http://localhost:8001',
      '/api/v1/orders': 'http://localhost:8000',
      '/ready/products': { target: 'http://localhost:8001', rewrite: () => '/ready' },
      '/ready': 'http://localhost:8000',
    },
  },
});
