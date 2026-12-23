import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

const pfad = (relativ: string) => fileURLToPath(new URL(relativ, import.meta.url));
const port = Number(process.env.VITE_PORT ?? 5173);
// Nur für die statische Demo gesetzt, die unter einem Unterpfad liegt.
const demo = process.env.DEMO_URL ? new URL(process.env.DEMO_URL).pathname : undefined;

export default defineConfig({
  root: pfad('.'),
  base: `${demo ?? '/'}static/dist/`,
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port,
    strictPort: true,
    // Django liefert die Seiten von einem anderen Port aus.
    cors: { origin: /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/ },
    origin: `http://127.0.0.1:${port}`,
    // Unter Windows erfährt der Container nicht, wenn sich eine eingebundene Datei ändert.
    // Dann sieht Vite selbst einmal pro Sekunde nach.
    watch: { usePolling: process.env.VITE_POLLING === 'true', interval: 1000 },
  },
  build: {
    outDir: pfad('../static/dist/'),
    emptyOutDir: true,
    manifest: 'manifest.json',
    // Als data:-URL eingebettete Schriften würde die Content-Security-Policy blockieren.
    assetsInlineLimit: 0,
    rolldownOptions: {
      input: [
        pfad('./src/site/main.ts'),
        pfad('./src/home/main.tsx'),
        pfad('./src/statistik/main.ts'),
        pfad('./src/karte/main.ts'),
        pfad('./src/karte/klein.ts'),
        pfad('./src/karte/wahl.ts'),
        ...(demo ? [pfad('./src/demo/main.ts')] : []),
      ],
    },
  },
});
