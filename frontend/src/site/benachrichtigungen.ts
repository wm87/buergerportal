const ABSTAND_MS = 60_000;

function zeige(badge: HTMLElement, anzahl: number) {
  badge.hidden = anzahl === 0;
  badge.textContent = anzahl > 99 ? '99+' : String(anzahl);
  badge.setAttribute('aria-label', `${anzahl} ungelesene Benachrichtigungen`);
}

/** Hält die Zahl ungelesener Benachrichtigungen aktuell, solange der Tab sichtbar ist. */
export function starteBenachrichtigungen() {
  const badge = document.getElementById('notif-badge');
  const url = badge?.dataset.url;
  if (!badge || !url) return;

  const aktualisiere = async () => {
    if (document.hidden) return;
    try {
      const antwort = await fetch(url, { headers: { Accept: 'application/json' } });
      if (!antwort.ok) return;
      const { count } = (await antwort.json()) as { count: number };
      zeige(badge, count);
    } catch {
      // Kurzzeitig offline: Der nächste Durchlauf versucht es erneut.
    }
  };

  void aktualisiere();
  setInterval(() => void aktualisiere(), ABSTAND_MS);
  document.addEventListener('visibilitychange', () => void aktualisiere());

  const formular = document.querySelector<HTMLFormElement>('#alle-gelesen');
  formular?.addEventListener('submit', (ereignis) => {
    ereignis.preventDefault();
    void fetch(formular.action, { method: 'POST', body: new FormData(formular) }).then(
      (antwort) => {
        if (!antwort.ok) return;
        document.querySelectorAll('.notif-dot').forEach((punkt) => {
          punkt.classList.add('read');
        });
        zeige(badge, 0);
        formular.remove();
      },
    );
  });
}
