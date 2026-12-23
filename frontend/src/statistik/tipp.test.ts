import { fireEvent, screen } from '@testing-library/dom';
import { beforeEach, describe, expect, it } from 'vitest';
import { lage, starteTipps } from './tipp';
import type { Tipp } from './tipp';

const fenster = { width: 400, height: 300 };
const groesse = { width: 100, height: 50 };

describe('Lage der Anzeige', () => {
  it('steht rechts über dem Punkt', () => {
    expect(lage({ x: 100, y: 200 }, groesse, fenster)).toEqual({ x: 114, y: 136 });
  });
  it('weicht am rechten und oberen Rand aus', () => {
    expect(lage({ x: 380, y: 20 }, groesse, fenster)).toEqual({ x: 266, y: 34 });
  });
  it('bleibt im Fenster, auch wenn auf beiden Seiten zu wenig Platz ist', () => {
    const { x } = lage({ x: 60, y: 200 }, { width: 380, height: 50 }, fenster);
    expect(x).toBeGreaterThanOrEqual(4);
  });
});

describe('Anzeige der Werte', () => {
  const tipps: Tipp[] = [
    { titel: '2025', zeilen: [{ wert: 1900, name: 'eingegangen', art: 'eingegangen' }] },
    {
      titel: '<b>2026</b>',
      zeilen: [
        { wert: 28, name: 'eingegangen', art: 'eingegangen' },
        { wert: 18, name: 'entschieden', art: 'entschieden' },
      ],
    },
  ];
  let diagramm: HTMLElement;
  let anzeige: HTMLElement;
  let marken: HTMLElement[];

  beforeEach(() => {
    diagramm = document.createElement('div');
    diagramm.dataset.diagramm = '';
    marken = tipps.map((tipp) => {
      const marke = document.createElement('span');
      marke.dataset.tipp = JSON.stringify(tipp);
      return marke;
    });
    diagramm.append(...marken);
    const leer = document.createElement('div');
    leer.dataset.diagramm = '';
    leer.id = 'leer';
    document.body.replaceChildren(diagramm, leer);
    starteTipps();
    anzeige = document.querySelector<HTMLElement>('.tipp') ?? diagramm;
  });

  it('zeigt die Werte unter dem Zeiger und behandelt Namen als Text', () => {
    fireEvent.pointerMove(marken[1] ?? diagramm, { clientX: 10, clientY: 10 });
    expect(anzeige).toBeVisible();
    expect(anzeige).toHaveTextContent('<b>2026</b>28eingegangen18entschieden');
    expect(marken[1]).toHaveClass('aktiv');
    fireEvent.pointerMove(diagramm);
    expect(anzeige).not.toBeVisible();
    expect(marken[1]).not.toHaveClass('aktiv');
  });

  it('schreibt große Zahlen mit Tausenderpunkt', () => {
    fireEvent.pointerDown(marken[0] ?? diagramm);
    expect(anzeige).toHaveTextContent('1.900');
    fireEvent.pointerLeave(diagramm);
    expect(anzeige).not.toBeVisible();
  });

  it('bleibt nach dem Antippen stehen, bis woanders getippt wird', () => {
    fireEvent.pointerDown(marken[0] ?? diagramm, { pointerType: 'touch' });
    fireEvent.pointerLeave(diagramm, { pointerType: 'touch' });
    expect(anzeige).toBeVisible();
    fireEvent.pointerDown(document.body, { pointerType: 'touch' });
    expect(anzeige).not.toBeVisible();
  });

  it('lässt sich mit den Pfeiltasten durchgehen und sagt die Werte an', () => {
    fireEvent.keyDown(diagramm, { key: 'ArrowRight' });
    fireEvent.keyDown(diagramm, { key: 'ArrowRight' });
    fireEvent.keyDown(diagramm, { key: 'ArrowRight' });
    expect(screen.getByRole('status')).toHaveTextContent('28 eingegangen, 18 entschieden');
    fireEvent.keyDown(diagramm, { key: 'Home' });
    expect(marken[0]).toHaveClass('aktiv');
    fireEvent.keyDown(diagramm, { key: 'End' });
    fireEvent.keyDown(diagramm, { key: 'ArrowLeft' });
    fireEvent.keyDown(diagramm, { key: 'x' });
    expect(marken[0]).toHaveClass('aktiv');
    fireEvent.keyDown(diagramm, { key: 'Escape' });
    expect(anzeige).not.toBeVisible();
  });

  it('bleibt beim Rollen nur bei Tastaturbedienung stehen', () => {
    fireEvent.keyDown(diagramm, { key: 'End' });
    fireEvent.scroll(window);
    expect(anzeige).toBeVisible();
    fireEvent.pointerMove(marken[0] ?? diagramm);
    fireEvent.scroll(window);
    expect(anzeige).not.toBeVisible();
  });

  it('nimmt nur Diagramme mit Werten in die Tabreihenfolge auf', () => {
    expect(diagramm.tabIndex).toBe(0);
    expect(document.getElementById('leer')?.tabIndex).toBe(-1);
  });
});
