/** Filterlisten senden ihr Formular direkt bei einer Auswahl ab. */
export function starteAutosubmit() {
  for (const liste of document.querySelectorAll<HTMLSelectElement>('select[data-autosubmit]')) {
    liste.addEventListener('change', () => liste.form?.requestSubmit());
  }
}

/** Zeigt den gewählten Dateinamen an und nimmt Dateien per Drag-and-drop entgegen. */
export function starteDateiauswahl() {
  for (const zone of document.querySelectorAll<HTMLElement>('[data-dateiauswahl]')) {
    const eingabe = zone.querySelector<HTMLInputElement>('input[type=file]');
    const text = zone.querySelector('.file-zone-text');
    if (!eingabe || !text) continue;
    const hinweis = text.textContent;

    eingabe.addEventListener('change', () => {
      const name = eingabe.files?.[0]?.name;
      text.textContent = name ?? hinweis;
      zone.classList.toggle('has-file', name !== undefined);
    });
    // Das unsichtbare Eingabefeld füllt die Fläche aus und nimmt die Datei selbst entgegen.
    for (const [ereignis, aktiv] of [
      ['dragenter', true],
      ['dragleave', false],
      ['drop', false],
    ] as const) {
      zone.addEventListener(ereignis, () => zone.classList.toggle('dragover', aktiv));
    }
  }
}
