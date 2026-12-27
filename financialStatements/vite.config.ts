import { defineConfig } from 'vite-plus'
import { lint } from '@rohta/toolchain-config/vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  base: '/company_analysis/financialStatements/',
  // テスト設定（vp test = Vitest）。ビルドには影響しない。
  // recharts は jsdom だと寸法 0 で描画されないため test/setup.ts で寸法を差し替える。
  test: {
    environment: 'jsdom',
    setupFiles: ['./test/setup.ts'],
    include: ['test/**/*.test.tsx'],
    // recharts + jsdom は 1 回の描画に数秒かかり、既定の 5 秒では足りない。
    testTimeout: 60000,
  },
  lint: {
    ...lint,
    plugins: [...lint.plugins, 'react'],
    env: { ...lint.env, browser: true },
    ignorePatterns: [...lint.ignorePatterns, 'dist/**'],
    rules: {
      ...lint.rules,
      // useCompanyData が URL パラメータ欠落時に effect 内で setState する既存実装を許容する。
      'react/set-state-in-effect': 'off',
    },
  },
})
