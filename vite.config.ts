import path from 'path';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  test: { environment: 'node', include: ['src/**/*.test.ts'] },
  server: { proxy: { "/api": "http://localhost:8000" } },
  optimizeDeps: {
    exclude: ['lucide-react'],
  },
});
