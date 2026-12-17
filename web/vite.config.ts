import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [react()],
  optimizeDeps: { exclude: ['@frame/core', '@frame/site', '@frame/themes', '@frame/ui'] },
});
