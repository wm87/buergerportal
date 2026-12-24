import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { StadtLicht } from './lichter';
import { starteRegie } from './regie';
import { erzeugeSzene, pruefeGrafik } from './szene';
import type { Zustand } from './szene';

vi.mock('./szene', () => ({ erzeugeSzene: vi.fn(), pruefeGrafik: vi.fn() }));

const szene = { zeichne: vi.fn(), setzeLichter: vi.fn(), setzeGroesse: vi.fn(), beende: vi.fn() };
const bild = () => szene.zeichne.mock.lastCall?.[0] as Zustand;
const beiJahr = vi.fn();
const beiZeigen = vi.fn();
const beiUeberlastung = vi.fn();
let antwort: object;
let wartend: FrameRequestCallback[];
let uhrzeit = 0;

/** Lässt so viele Bilder zeichnen, wie in die Zeit passen. */
function laufe(sekunden: number, jeBild = 16) {
  for (let ms = 0; ms < sekunden * 1000; ms += jeBild) {
    uhrzeit += jeBild;
    for (const zeichne of wartend.splice(0)) zeichne(uhrzeit);
  }
}

async function starte({ ruhig = false, geschichte = true } = {}) {
  vi.stubGlobal('matchMedia', () => ({ matches: ruhig }));
  const leinwand = document.createElement('canvas');
  Object.defineProperties(leinwand, { clientWidth: { value: 1200 }, clientHeight: { value: 800 } });
  return starteRegie({
    leinwand,
    modell: '/stadt.bin',
    lichter: '/lichter.json',
    geschichte: geschichte ? { id: 2, point: [12.39, 51.33], votes: 39, approval: 64 } : null,
    beiJahr,
    beiZeigen,
    beiUeberlastung,
  });
}

beforeEach(() => {
  antwort = {};
  wartend = [];
  vi.mocked(erzeugeSzene).mockReturnValue(szene);
  vi.stubGlobal('requestAnimationFrame', (f: FrameRequestCallback) => wartend.push(f));
  vi.stubGlobal('cancelAnimationFrame', () => {
    wartend = [];
  });
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe = vi.fn();
      disconnect = vi.fn();
    },
  );
  vi.stubGlobal(
    'Worker',
    class extends EventTarget {
      terminate = vi.fn();
      postMessage() {
        queueMicrotask(() => {
          this.dispatchEvent(new MessageEvent('message', { data: antwort }));
        });
      }
    },
  );
  const lichter = [
    [1, 'Alt', 12.3747, 51.3404, 'entschieden', 2017],
    [2, 'Bänke', 12.39, 51.33, 'entschieden', 2025],
    [3, 'Neu', 12.37, 51.345, 'abstimmung', 2026],
  ];
  vi.stubGlobal('fetch', () => Promise.resolve(Response.json({ lichter })));
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('Auftakt', () => {
  it('lässt die Lichter nacheinander aufgehen und zählt mit', async () => {
    await starte();
    laufe(0.5);
    expect(bild().ablauf).toBeLessThan(0.1);
    laufe(7);
    expect(bild().ablauf).toBe(1);
    expect(beiJahr).toHaveBeenLastCalledWith(2026, 1);
    const aufrufe = beiJahr.mock.calls.length;
    laufe(0.5);
    expect(beiJahr.mock.calls).toHaveLength(aufrufe);
  });

  it('zeigt bei reduzierter Bewegung sofort das fertige Bild und hält still', async () => {
    const regie = await starte({ ruhig: true });
    laufe(0.1);
    expect(szene.zeichne).toHaveBeenCalledOnce();
    expect([bild().ablauf, bild().blende, bild().wach]).toEqual([1, 1, 1]);
    // Zwischen zwei Kapiteln gibt es keinen Flug, sondern das nähere Bild.
    regie.setzeStelle(0.9);
    laufe(0.1);
    const kapitel = bild().blick;
    regie.setzeStelle(1.2);
    laufe(0.1);
    expect(bild().blick).toEqual(kapitel);
  });

  it('meldet, wenn das Modell nicht lesbar ist', async () => {
    antwort = { fehler: 'Status 404' };
    await expect(starte()).rejects.toThrow('Status 404');
    expect(erzeugeSzene).not.toHaveBeenCalled();
  });
});

describe('Bedienung', () => {
  it('hält an, zeigt dabei alle Lichter und läuft danach weiter', async () => {
    const regie = await starte();
    laufe(1);
    regie.setzeRuhe(true);
    laufe(0.1);
    const { zeit, ablauf } = bild();
    expect(ablauf).toBe(1);
    const bilder = szene.zeichne.mock.calls.length;
    laufe(1);
    expect(szene.zeichne.mock.calls).toHaveLength(bilder);
    regie.setzeRuhe(false);
    laufe(1);
    expect(bild().zeit).toBeGreaterThan(zeit + 0.9);
  });

  it('erzählt beim Rollen die Geschichte mit Stimmen und Weg ins Rathaus', async () => {
    const regie = await starte();
    laufe(8);
    expect([bild().funken, bild().bogen, bild().ton]).toEqual([null, null, null]);
    regie.setzeStelle(4);
    laufe(3);
    expect(bild().funken).toMatchObject({ anzahl: 39, dafuer: 0.64 });
    expect(bild().gewaehlt).toBe(1);
    regie.setzeStelle(5);
    laufe(3);
    expect(bild().bogen?.fortschritt).toBeGreaterThan(0);
  });

  it('bleibt ohne Geschichte beim Blick über die Stadt', async () => {
    const regie = await starte({ geschichte: false });
    laufe(8);
    const { abstand } = bild().blick;
    regie.setzeStelle(4);
    laufe(3);
    expect(bild().blick.abstand).toBeCloseTo(abstand);
    expect(bild().funken).toBeNull();
  });

  it('fliegt zum gewählten Anliegen und zurück', async () => {
    const regie = await starte();
    laufe(8);
    const weit = bild().blick.abstand;
    regie.waehle([12.37, 51.345], 3);
    laufe(3);
    expect([bild().gewaehlt, bild().blick.abstand < weit]).toEqual([2, true]);
    regie.waehle(null, null);
    laufe(3);
    expect([bild().gewaehlt, bild().blick.abstand]).toEqual([-1, expect.closeTo(weit)]);
  });

  it('benennt das Licht unter dem Zeiger, aber nicht während der Erzählung', async () => {
    const regie = await starte();
    laufe(8);
    const treffer = new Set<number>();
    for (let x = 0; x < 1200; x += 20) {
      for (let y = 0; y < 800; y += 20) {
        regie.zeigeAuf(x, y);
        const licht = beiZeigen.mock.lastCall?.[0] as StadtLicht | null;
        if (licht) treffer.add(licht.id);
      }
    }
    expect(treffer).toContain(1);
    regie.setzeStelle(4);
    laufe(3);
    regie.zeigeAuf(600, 400);
    expect(beiZeigen).toHaveBeenLastCalledWith(null, 0, 0);
  });
});

describe('Rücksicht auf das Gerät', () => {
  it('lädt im Datensparmodus kein Stadtmodell', async () => {
    vi.stubGlobal('navigator', { connection: { saveData: true } });
    await expect(starte()).rejects.toThrow('Datensparmodus');
    expect(erzeugeSzene).not.toHaveBeenCalled();
  });

  it('zeichnet gröber, wenn die Bilder zu lange brauchen', async () => {
    await starte();
    laufe(1);
    const [breite] = szene.setzeGroesse.mock.lastCall as [number, number];
    laufe(4, 50);
    const [danach] = szene.setzeGroesse.mock.lastCall as [number, number];
    expect(danach).toBeLessThan(breite * 0.7);
    expect(beiUeberlastung).not.toHaveBeenCalled();
    laufe(3, 50);
    expect(beiUeberlastung).toHaveBeenCalled();
  });

  it('lädt nichts, wenn keine Grafikkarte zeichnet', async () => {
    const lade = vi.fn();
    vi.stubGlobal('fetch', lade);
    vi.mocked(pruefeGrafik).mockImplementationOnce(() => {
      throw new Error('Keine Grafikkarte');
    });
    await expect(starte()).rejects.toThrow('Keine Grafikkarte');
    expect(lade).not.toHaveBeenCalled();
  });

  it('ruht außerhalb des Bildes und räumt am Ende auf', async () => {
    const regie = await starte();
    laufe(1);
    regie.setzeSichtbar(false);
    laufe(0.1);
    const bilder = szene.zeichne.mock.calls.length;
    laufe(1);
    expect(szene.zeichne.mock.calls).toHaveLength(bilder);
    regie.setzeSichtbar(true);
    laufe(0.1);
    expect(szene.zeichne.mock.calls.length).toBeGreaterThan(bilder);
    regie.beende();
    laufe(0.1);
    expect(szene.beende).toHaveBeenCalled();
    expect(wartend).toEqual([]);
  });
});
