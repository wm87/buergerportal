/** Liefert die exportierte Demo aus wie GitHub Pages: Ordnerseiten, Teilabrufe und 404-Seite. */
import { createReadStream } from 'node:fs';
import { readFile, stat } from 'node:fs/promises';
import { createServer } from 'node:http';
import { extname, join, normalize } from 'node:path';

const [, , ordner = '', port = '4173', basis = '/buergerportal/'] = process.argv;
const TYPEN: Record<string, string> = {
  '.css': 'text/css',
  '.csv': 'text/csv; charset=utf-8',
  '.html': 'text/html; charset=utf-8',
  '.jpg': 'image/jpeg',
  '.js': 'text/javascript',
  '.json': 'application/json',
  '.svg': 'image/svg+xml',
  '.woff2': 'font/woff2',
};

async function finde(pfad: string): Promise<string | null> {
  const datei = join(ordner, normalize(pfad));
  const angaben = await stat(datei).catch(() => null);
  if (!angaben) return null;
  return angaben.isDirectory() ? finde(join(pfad, 'index.html')) : datei;
}

createServer((anfrage, antwort) => {
  void (async () => {
    const pfad = decodeURIComponent(new URL(anfrage.url ?? '/', 'http://localhost').pathname);
    const datei = pfad.startsWith(basis) ? await finde(pfad.slice(basis.length)) : null;
    if (!datei) {
      antwort.writeHead(404, { 'Content-Type': 'text/html; charset=utf-8' });
      antwort.end(await readFile(join(ordner, '404.html')));
      return;
    }
    const { size } = await stat(datei);
    const kopf = {
      'Accept-Ranges': 'bytes',
      'Content-Type': TYPEN[extname(datei)] ?? 'application/octet-stream',
    };
    const bereich = /^bytes=(\d+)-(\d*)$/.exec(anfrage.headers.range ?? '');
    if (!bereich) {
      antwort.writeHead(200, { ...kopf, 'Content-Length': size });
      createReadStream(datei).pipe(antwort);
      return;
    }
    const start = Number(bereich[1]);
    const end = Math.min(bereich[2] ? Number(bereich[2]) : size - 1, size - 1);
    antwort.writeHead(206, {
      ...kopf,
      'Content-Length': end - start + 1,
      'Content-Range': `bytes ${start}-${end}/${size}`,
    });
    createReadStream(datei, { start, end }).pipe(antwort);
  })();
}).listen(Number(port), '127.0.0.1');
