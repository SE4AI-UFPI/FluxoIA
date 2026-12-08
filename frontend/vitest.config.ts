import path from 'node:path'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

/**
 * Configuração dos testes de **componente** (jsdom + Testing Library).
 *
 * Separada da suíte existente em `node:test` (arquivos `tests/*.test.ts`, que
 * continuam rodando pelo runner atual): aqui o `include` cobre apenas
 * `tests/componentes/**`.
 */
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(import.meta.dirname, './src'),
    },
  },
  test: {
    environment: 'jsdom',
    globals: false,
    include: ['tests/componentes/**/*.test.tsx'],
    setupFiles: ['tests/componentes/setup.ts'],
    css: false,
    restoreMocks: true,
  },
})
