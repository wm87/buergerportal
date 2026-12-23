/** Ohne Server lässt sich nichts speichern: Formulare öffnen stattdessen einen Hinweis. */
export function starteSperre(
  gehe = (ziel: string) => {
    location.assign(ziel);
  },
) {
  const dialog = document.querySelector<HTMLDialogElement>('#demo-dialog');
  if (!dialog) return;

  // In der Capture-Phase, damit kein anderes Skript vorher eine Anfrage absendet.
  document.addEventListener(
    'submit',
    (ereignis) => {
      const formular = ereignis.target as HTMLFormElement;
      if (formular.method !== 'post') return;
      ereignis.preventDefault();
      ereignis.stopImmediatePropagation();
      if (formular.action.endsWith('/logout/')) gehe(dialog.dataset.start ?? '/');
      else dialog.showModal();
    },
    { capture: true },
  );
}
