import tailwindcss from '@tailwindcss/postcss';
import vinext from 'vinext';
import { defineConfig, loadEnv } from 'vite';
export default defineConfig(({ mode, isPreview }) => {
  const env = loadEnv(mode, process.cwd(), 'API_PROXY_TARGET');
  // Server-side setting only. No FRED credentials or direct browser API origin.
  // Only backend routes: a bare '/api' prefix also captures dev source modules
  // such as /api/client.ts, which then 404 at the backend and break hydration.
  const proxy = {
    '/api/v1': {
      target: env.API_PROXY_TARGET || 'http://127.0.0.1:8002',
      changeOrigin: true,
    },
  };
  return {
    assetsInclude: ['**/landing/content.html'],
    css: { postcss: { plugins: [tailwindcss()] } },
    // The exported app is static; preview serves dist/client with the same API proxy.
    plugins: isPreview ? [] : [vinext()],
    ...(isPreview
      ? { appType: 'mpa' as const, build: { outDir: 'dist/client' } }
      : {}),
    server: { host: '127.0.0.1', port: 5176, strictPort: true, proxy },
    preview: { host: '127.0.0.1', port: 5176, strictPort: true, proxy },
  };
});
