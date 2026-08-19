import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 开发环境：/api 请求代理到 FastAPI 后端（localhost:8000）
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
