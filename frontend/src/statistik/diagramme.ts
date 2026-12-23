import type { ChartConfiguration, ChartDataset } from 'chart.js';
import { jahresbeschriftung, kumuliert, mitDeckkraft, prozent, summe } from './daten';
import type { Statistikdaten } from './daten';

export interface Palette {
  brand: string;
  brandDark: string;
  green: string;
  red: string;
  amber: string;
  purple: string;
  teal: string;
  ink3: string;
  ink4: string;
  border: string;
}

export interface Diagramm {
  id: string;
  leer: boolean;
  config: ChartConfiguration;
}

export const kategorieFarben = (p: Palette) => [
  p.brand,
  p.teal,
  p.green,
  p.amber,
  p.red,
  p.purple,
  p.ink4,
];

function linie(label: string, data: number[], farbe: string): ChartDataset<'line'> {
  return {
    label,
    data,
    borderColor: farbe,
    backgroundColor: mitDeckkraft(farbe, 0.08),
    borderWidth: 2.5,
    fill: true,
    pointBackgroundColor: farbe,
    pointBorderColor: '#fff',
    pointBorderWidth: 2,
    pointRadius: 5,
    tension: 0.4,
  };
}

const balken = (label: string, data: number[], backgroundColor: string | string[]) =>
  ({ label, data, backgroundColor, borderRadius: 4, borderSkipped: false }) as const;

/** Beschreibt alle Diagramme der Seite, ohne sie zu zeichnen. */
export function diagramme(d: Statistikdaten, p: Palette): Diagramm[] {
  const jahre = jahresbeschriftung(d.years);
  const bestand = kumuliert(d.eingereicht);
  const quote = d.eingereicht.map((anzahl, i) => prozent(d.abgeschlossen[i] ?? 0, anzahl));
  const anteil = (wert: number) => prozent(wert, summe(d.kategorie_werte));

  const ohneRaster = { grid: { display: false } };
  const werteachse = { beginAtZero: true, grid: { color: p.border }, ticks: { precision: 0 } };
  const ohneLegende = { legend: { display: false } };

  return [
    {
      id: 'trendChart',
      leer: summe(d.eingereicht) === 0,
      config: {
        type: 'line',
        data: {
          labels: jahre,
          datasets: [
            linie('Eingereicht', d.eingereicht, p.brand),
            linie('Abgeschlossen', d.abgeschlossen, p.green),
            {
              ...linie('Genehmigt', d.genehmigt, p.amber),
              borderDash: [4, 3],
              borderWidth: 2,
              fill: false,
              pointRadius: 4,
            },
          ],
        },
        options: {
          interaction: { mode: 'index', axis: 'x', intersect: false },
          scales: { x: ohneRaster, y: werteachse },
        },
      },
    },
    {
      id: 'katChart',
      leer: summe(d.kategorie_werte) === 0,
      config: {
        type: 'doughnut',
        data: {
          labels: d.kategorie_labels,
          datasets: [
            {
              data: d.kategorie_werte,
              backgroundColor: kategorieFarben(p),
              borderColor: '#fff',
              borderWidth: 3,
              hoverOffset: 8,
            },
          ],
        },
        options: {
          cutout: '68%',
          plugins: {
            ...ohneLegende,
            tooltip: {
              callbacks: {
                label: ({ label, parsed }) => ` ${label}: ${parsed} (${anteil(parsed)}%)`,
              },
            },
          },
        } as ChartConfiguration<'doughnut'>['options'],
      },
    },
    {
      id: 'entscheidungChart',
      leer: summe(d.genehmigt) + summe(d.abgelehnt) === 0,
      config: {
        type: 'bar',
        data: {
          labels: jahre,
          datasets: [
            balken('Genehmigt', d.genehmigt, mitDeckkraft(p.green, 0.82)),
            balken('Abgelehnt', d.abgelehnt, mitDeckkraft(p.red, 0.72)),
          ],
        },
        options: {
          interaction: { mode: 'index' },
          scales: { x: { ...ohneRaster, ticks: { maxRotation: 0 } }, y: werteachse },
        },
      },
    },
    {
      id: 'statusChart',
      leer: summe(d.status_werte) === 0,
      config: {
        type: 'doughnut',
        data: {
          labels: d.status_labels,
          datasets: [
            {
              data: d.status_werte,
              backgroundColor: [
                p.brand,
                p.teal,
                p.amber,
                p.purple,
                p.green,
                p.brandDark,
                p.ink4,
                p.red,
                p.ink3,
              ],
              borderColor: '#fff',
              borderWidth: 3,
              hoverOffset: 6,
            },
          ],
        },
        options: {
          cutout: '62%',
          plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, padding: 10 } } },
        } as ChartConfiguration<'doughnut'>['options'],
      },
    },
    {
      id: 'kumulChart',
      leer: summe(d.eingereicht) === 0,
      config: {
        type: 'line',
        data: { labels: jahre, datasets: [linie('Gesamt kumuliert', bestand, p.purple)] },
        options: { plugins: ohneLegende, scales: { x: ohneRaster, y: werteachse } },
      },
    },
    {
      id: 'prioChart',
      leer: summe(d.prioritaet_werte) === 0,
      config: {
        type: 'bar',
        data: {
          labels: d.prioritaet_labels,
          datasets: [
            balken('Anliegen', d.prioritaet_werte, [
              mitDeckkraft(p.ink4, 0.65),
              mitDeckkraft(p.brand, 0.78),
              mitDeckkraft(p.amber, 0.82),
              mitDeckkraft(p.red, 0.82),
            ]),
          ],
        },
        options: {
          indexAxis: 'y',
          plugins: ohneLegende,
          scales: { x: werteachse, y: ohneRaster },
        },
      },
    },
    {
      id: 'quoteChart',
      leer: summe(quote) === 0,
      config: {
        type: 'line',
        data: { labels: jahre, datasets: [linie('Abschlussquote', quote, p.teal)] },
        options: {
          plugins: {
            ...ohneLegende,
            tooltip: {
              callbacks: { label: ({ parsed }) => ` ${parsed.y ?? 0}% abgeschlossen` },
            },
          },
          scales: {
            x: ohneRaster,
            y: { ...werteachse, max: 100, ticks: { callback: (wert) => `${wert}%` } },
          },
        },
      },
    },
  ];
}
