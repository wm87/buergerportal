/** Füllt Balken auf den Wert aus `data-pct`. */
export function starteBalken() {
  const balken = document.querySelectorAll<HTMLElement>('[data-pct]');
  // Ein Frame Abstand, damit der Übergang von 0 aus sichtbar animiert.
  requestAnimationFrame(() => {
    for (const element of balken) {
      const wert = Number(element.dataset.pct);
      element.style.width = `${Math.min(100, Math.max(0, wert || 0))}%`;
    }
  });
}

/** Blendet Karten beim Scrollen ein. Ohne Unterstützung sind sie sofort sichtbar. */
export function starteEinblenden() {
  const karten = document.querySelectorAll('.reveal');
  if (!('IntersectionObserver' in window)) {
    karten.forEach((karte) => {
      karte.classList.add('revealed');
    });
    return;
  }
  const beobachter = new IntersectionObserver(
    (eintraege) => {
      for (const { isIntersecting, target } of eintraege) {
        if (!isIntersecting) continue;
        target.classList.add('revealed');
        beobachter.unobserve(target);
      }
    },
    { threshold: 0.1 },
  );
  karten.forEach((karte) => {
    beobachter.observe(karte);
  });
}
