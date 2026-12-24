/// <reference lib="webworker" />
import { lies } from './lesen';

/** Lädt und entpackt das Stadtmodell abseits der Seite, damit sie dabei nicht stockt. */
self.addEventListener('message', ({ data }: MessageEvent<{ url: string; anteil: number }>) => {
  const lade = async () => {
    const antwort = await fetch(data.url);
    if (!antwort.ok || !antwort.body) throw new Error(`Stadtmodell: Status ${antwort.status}`);
    const strom = antwort.body.pipeThrough(new DecompressionStream('gzip'));
    const stadt = lies(new Uint8Array(await new Response(strom).arrayBuffer()), data.anteil);
    self.postMessage(
      stadt,
      Object.values(stadt).map((feld: Int16Array<ArrayBuffer>) => feld.buffer),
    );
  };
  // Ein abgelehntes Versprechen erreicht die Seite nicht von selbst.
  lade().catch((fehler: unknown) => {
    self.postMessage({ fehler: String(fehler) });
  });
});
