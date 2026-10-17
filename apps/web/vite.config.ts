import tailwindcss from '@tailwindcss/postcss';
import vinext from 'vinext';
import { defineConfig, loadEnv } from 'vite';
export default defineConfig(({ mode, isPreview }) => {
  const env = loadEnv(mode, process.cwd(), 'API_PROXY_TARGET');
  // Server-side setting only. No FRED credentials or direct browser API origin.
  const proxy = {
    '/api': {
      target: env.API_PROXY_TARGET || 'http://127.0.0.1:8002',
      changeOrigin: true,
    },
  };
  return {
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
