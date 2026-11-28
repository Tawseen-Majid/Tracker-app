/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': 'http://localhost:8000' },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/setupTests.ts',
    css: false,
    coverage: {
      provider: 'v8',
      include: ['src/**/*.{ts,tsx}'],
      exclude: [
        'src/**/*.test.*',
        'src/**/__tests__/**',
        'src/main.tsx',
        'src/test/**',
        'src/setupTests.ts',
        'src/**/mocks.ts',
        'src/app/mocks.ts',
        'src/vite-env.d.ts',
      ],
      // TODO(CI stage): raise to lines/statements/functions 70, branches 60 once the parts are in.
      thresholds: { lines: 0, statements: 0, functions: 0, branches: 0 },
    },
  },
})
