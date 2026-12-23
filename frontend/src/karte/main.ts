import 'ol/ol.css';
import { starteKartenseite } from './seite';

const wurzel = document.querySelector<HTMLElement>('[data-kartenseite]');
if (wurzel) {
  starteKartenseite(wurzel).catch((fehler: unknown) => {
    wurzel.classList.add('gestoert');
    console.error(fehler);
  });
}
