import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { HomePage } from './HomePage';
import type { HomePageData } from './types';

const rootElement = document.getElementById('home-root');
const dataElement = document.getElementById('homepage-data');

if (!rootElement || !dataElement?.textContent) {
  throw new Error('Die BürgerPortal-Startseite konnte nicht initialisiert werden.');
}

const pageData = JSON.parse(dataElement.textContent) as HomePageData;

createRoot(rootElement).render(
  <StrictMode>
    <HomePage data={pageData} />
  </StrictMode>,
);
