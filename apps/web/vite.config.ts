/// <reference types="vitest/config" />
import { fileURLToPath } from 'node:url';
import { defineConfig, loadEnv, searchForWorkspaceRoot } from 'vite';
import react from '@vitejs/plugin-react';

// Shared synthetic contract examples (packages/contracts/examples), used by fixture mode and tests.
const contractExamples = fileURLToPath(new URL('../../packages/contracts/examples', import.meta.url));

export default defineConfig(({ mode }) => {
  // API_PROXY_TARGET is read here only (dev server); it is not exposed to the browser bundle.
  const env = loadEnv(mode, process.cwd(), '');
  const apiTarget = env.API_PROXY_TARGET || 'http://localhost:8000';

  return {
    plugins: [react()],
    resolve: {
      alias: { '@contract-examples': contractExamples },
    },
    server: {
      port: 5173,
      fs: { allow: [searchForWorkspaceRoot(process.cwd()), contractExamples] },
      proxy: {
        '/api': { target: apiTarget, changeOrigin: true },
      },
    },
    preview: {
      port: 4173,
      proxy: {
        '/api': { target: apiTarget, changeOrigin: true },
      },
    },
    test: {
      environment: 'node',
    },
  };
});
