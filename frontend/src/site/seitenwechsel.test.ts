import { fireEvent, screen } from '@testing-library/dom';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { starteSeitenwechsel } from './seitenwechsel';

const skipTransition = vi.fn();
const wechsle = (url?: string) => {
  const ereignis = Object.assign(new Event('pageswap'), {
    viewTransition: { skipTransition },
    activation: url ? { entry: { url } } : null,
  });
  window.dispatchEvent(ereignis);
};
const name = (text: string) => screen.getByText(text).style.viewTransitionName;

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['performance'] });
  document.body.innerHTML = `
    <header class="akte-kopf"><h1>Akte</h1></header>
    <a href="/antraege/1/"><h2>Radweg</h2><p>Text</p></a><a href="/antraege/2/">Bank</a>`;
  document.body.addEventListener('click', (ereignis) => {
    ereignis.preventDefault();
  });
  starteSeitenwechsel();
});
afterEach(() => {
  vi.useRealTimers();
  skipTransition.mockClear();
});

it('lässt nur den Titel des geöffneten Anliegens wandern', () => {
  vi.advanceTimersByTime(5000);
  fireEvent.click(screen.getByText('Text'));
  wechsle('http://localhost:3000/antraege/1/');
  expect([name('Radweg'), name('Akte'), name('Bank')]).toEqual(['titel', 'none', '']);
  // Zurück aus dem Zwischenspeicher und weiter zum nächsten
  fireEvent.click(screen.getByText('Bank'));
  wechsle('http://localhost:3000/antraege/2/');
  expect([name('Radweg'), name('Akte'), name('Bank')]).toEqual(['', 'none', 'titel']);
  expect(skipTransition).not.toHaveBeenCalled();
});

it('benennt nichts, wenn der Wechsel nicht vom Link kommt', () => {
  fireEvent.click(screen.getByText('Bank'));
  wechsle('http://localhost:3000/woanders/');
  expect([name('Akte'), name('Bank')]).toEqual(['', '']);
});

it('verzichtet bei langsamer Verbindung auf den Übergang', () => {
  vi.advanceTimersByTime(5000);
  fireEvent.click(screen.getByText('Bank'));
  vi.advanceTimersByTime(1500);
  wechsle('http://localhost:3000/antraege/2/');
  expect(skipTransition).toHaveBeenCalled();
  expect(name('Bank')).toBe('');
});
