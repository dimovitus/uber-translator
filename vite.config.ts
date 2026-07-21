import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const target = env.VITE_LIBRETRANSLATE_URL || 'https://libretranslate.com'

  return {
    plugins: [react(), tailwindcss()],
    server: {
      proxy: {
        '/api/translate': {
          target,
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api\/translate/, '/translate'),
        },
        '/api/detect': {
          target,
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api\/detect/, '/detect'),
        },
      },
    },
  }
})
