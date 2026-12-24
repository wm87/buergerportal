import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    include: ['frontend/src/**/*.test.{ts,tsx}'],
    setupFiles: ['./frontend/src/test-setup.ts'],
    clearMocks: true,
    restoreMocks: true,
    coverage: {
      include: ['frontend/src/**/*.{ts,tsx}'],
      // Einstiegspunkte, WebGL und die Verdrahtung mit OpenLayers brauchen einen echten
      // Browser, sie prüft e2e/.
      exclude: [
        '**/*.test.*',
        '**/main.{ts,tsx}',
        '**/types.ts',
        '**/test-setup.ts',
        '**/karte/{ebenen,grundkarte,klein,seite,wahl}.ts',
        '**/stadt/{arbeiter,szene}.ts',
      ],
      thresholds: { lines: 90, functions: 90, statements: 90, branches: 80 },
    },
  },
});
