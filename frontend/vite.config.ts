import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwind from '@tailwindcss/vite'

export default defineConfig(({mode})=>({
  plugins: [react(),tailwind()],
  resolve: {alias: mode==='offline' ? [{'find':/^\.\/runtime$/,replacement:new URL('./src/offline.jsx',import.meta.url).pathname.replace(/^\/(\w:)/,'$1').replaceAll('%20',' ')}] : []}
}))
