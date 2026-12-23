import { screen } from '@testing-library/dom';
import { beforeEach, describe, expect, it } from 'vitest';
import { jahresbeschriftung, kumuliert, mitDeckkraft, prozent } from './daten';
import type { Statistikdaten } from './daten';
import { diagramme } from './diagramme';
import type { Palette } from './diagramme';
import { baueLegende, baueSparkline, zeigeLeer } from './elemente';

const daten: Statistikdaten = {
  years: [2025, 2026],
  eingereicht: [4, 6],
  abgeschlossen: [1, 3],
  genehmigt: [1, 0],
  abgelehnt: [0, 0],
  kategorie_labels: ['Mangel', 'Umwelt'],
  kategorie_werte: [10, 0],
  status_labels: ['Eingereicht'],
  status_werte: [10],
  prioritaet_labels: ['Hoch'],
  prioritaet_werte: [10],
};
const palette = Object.fromEntries(
  ['brand', 'brandDark', 'green', 'red', 'amber', 'purple', 'teal', 'ink3', 'ink4', 'border'].map(
    (name) => [name, '#112233'],
  ),
) as unknown as Palette;

let behaelter: HTMLElement;
beforeEach(() => {
  behaelter = document.createElement('div');
  document.body.replaceChildren(behaelter);
});

describe('Berechnungen', () => {
  it('teilt nicht durch null', () => {
    expect(prozent(3, 0)).toBe(0);
    expect(prozent(1, 3)).toBe(33);
  });
  it('summiert fortlaufend', () => {
    expect(kumuliert([1, 2, 3])).toEqual([1, 3, 6]);
  });
  it('markiert das laufende Jahr', () => {
    expect(jahresbeschriftung([2025, 2026])).toEqual(['2025', '2026*']);
  });
  it('wandelt Farben mit Deckkraft um', () => {
    expect(mitDeckkraft('#165D91', 0.5)).toBe('rgba(22, 93, 145, 0.5)');
  });
});

describe('Diagramme', () => {
  const nachId = (d: Statistikdaten) =>
    Object.fromEntries(diagramme(d, palette).map((diagramm) => [diagramm.id, diagramm]));

  it('berechnet Bestand und Abschlussquote', () => {
    const alle = nachId(daten);
    expect(alle.kumulChart?.config.data.datasets[0]?.data).toEqual([4, 10]);
    expect(alle.quoteChart?.config.data.datasets[0]?.data).toEqual([25, 50]);
  });

  it('meldet leere Auswertungen', () => {
    const leer = nachId({ ...daten, genehmigt: [0, 0] });
    expect(leer.entscheidungChart?.leer).toBe(true);
    expect(leer.trendChart?.leer).toBe(false);
  });
});

describe('Elemente', () => {
  it('führt nur Kategorien mit Fällen auf und behandelt Namen als Text', () => {
    baueLegende(behaelter, ['<b>Mangel</b>', 'Umwelt'], [3, 0], ['#112233']);
    expect(screen.getAllByRole('listitem')).toHaveLength(1);
    expect(screen.getByText('<b>Mangel</b>')).toBeInTheDocument();
  });
  it('kennzeichnet das laufende Jahr in der Sparkline', () => {
    baueSparkline(behaelter, daten.years, daten.eingereicht);
    const tipps = [...behaelter.children].map((balken) => (balken as HTMLElement).dataset.tip);
    expect(tipps).toEqual(['2025: 4', '2026 (vorläufig): 6']);
  });
  it('ersetzt leere Diagramme durch einen Hinweis', () => {
    const canvas = document.createElement('canvas');
    behaelter.append(canvas);
    zeigeLeer(canvas);
    expect(canvas).not.toBeVisible();
    expect(screen.getByRole('status')).toHaveTextContent('noch keine Fälle');
  });
});
