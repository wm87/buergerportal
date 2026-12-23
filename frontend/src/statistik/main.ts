import {
  ArcElement,
  BarController,
  BarElement,
  CategoryScale,
  Chart,
  DoughnutController,
  Filler,
  Legend,
  LinearScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip,
} from 'chart.js';
import type { Statistikdaten } from './daten';
import { diagramme, kategorieFarben } from './diagramme';
import type { Palette } from './diagramme';
import { baueLegende, baueSparkline, zeigeLeer } from './elemente';

Chart.register(
  ArcElement,
  BarController,
  BarElement,
  CategoryScale,
  DoughnutController,
  Filler,
  Legend,
  LinearScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip,
);

const quelle = document.getElementById('statistics-data')?.textContent;
if (!quelle) throw new Error('Die Statistikdaten konnten nicht geladen werden.');
const daten = JSON.parse(quelle) as Statistikdaten;

const stile = getComputedStyle(document.documentElement);
const farbe = (name: string) => stile.getPropertyValue(`--${name}`).trim();
const palette: Palette = {
  brand: farbe('brand'),
  brandDark: farbe('brand-dark'),
  green: farbe('green'),
  red: farbe('red'),
  amber: farbe('amber'),
  purple: farbe('purple'),
  teal: farbe('teal'),
  ink3: farbe('ink-3'),
  ink4: farbe('ink-4'),
  border: farbe('border'),
};

Chart.defaults.font.family = "'Instrument Sans Variable', system-ui, sans-serif";
Chart.defaults.color = palette.ink3;
Chart.defaults.locale = 'de-DE';
Chart.defaults.plugins.legend.labels.boxWidth = 10;
Chart.defaults.plugins.legend.labels.padding = 14;
if (matchMedia('(prefers-reduced-motion: reduce)').matches) Chart.defaults.animation = false;

for (const { id, leer, config } of diagramme(daten, palette)) {
  const canvas = document.getElementById(id);
  if (!(canvas instanceof HTMLCanvasElement)) continue;
  if (leer) zeigeLeer(canvas);
  else new Chart(canvas, config);
}

const legende = document.getElementById('kat-legend');
if (legende) {
  baueLegende(legende, daten.kategorie_labels, daten.kategorie_werte, kategorieFarben(palette));
}
const sparkline = document.getElementById('spark-total');
if (sparkline) baueSparkline(sparkline, daten.years, daten.eingereicht);
