import type { Stadt } from './lesen';
import { auge, kamera, umkehrung } from './mathe';
import type { Blick, Vektor } from './mathe';
import * as S from './schattierer';

/** Ein Anliegen als Licht über der Stadt. */
export interface Licht {
  /** Meter östlich und nördlich vom Markt. */
  ort: [number, number];
  farbe: Vektor;
  hoehe: number;
  /** Wann es beim Start aufgeht, von 0 bis 1. */
  aufgang: number;
  /** Laufende Abstimmungen pulsieren und schlagen Wellen. */
  puls: boolean;
}

/** Alles, was sich von Bild zu Bild ändert. */
export interface Zustand {
  blick: Blick;
  versatz: [number, number];
  zeit: number;
  /** 0: Die Stadt schläft, 1: alle Fenster und Laternen an. */
  wach: number;
  /** Wie weit die Lichter schon aufgegangen sind. */
  ablauf: number;
  gewaehlt: number;
  /** Farbe des gewählten Lichts, falls sie von seinem Stand abweicht. */
  ton: Vektor | null;
  /** Wie stark im Westen noch der Sonnenuntergang glüht. */
  abendrot: number;
  /** Wie stark die übrigen Lichter hinter dem gewählten zurücktreten. */
  betonung: number;
  funken: {
    ziel: Vektor;
    fortschritt: number;
    umkreis: number;
    dafuer: number;
    anzahl: number;
  } | null;
  bogen: { von: Vektor; nach: Vektor; fortschritt: number; farbe: Vektor } | null;
  blende: number;
}

export interface Szene {
  zeichne: (zustand: Zustand) => void;
  setzeLichter: (lichter: Licht[]) => void;
  setzeGroesse: (breite: number, hoehe: number) => void;
  beende: () => void;
}

/** Ausschnitt der Lichtkarte: West- und Südrand, Breite und Höhe in Metern. */
const RAHMEN: [number, number, number, number] = [-5200, -6400, 10_400, 12_800];
const LICHTKARTE = 768;
const STUFEN = 6;

function oeffne(leinwand: HTMLCanvasElement): WebGL2RenderingContext {
  const gl = leinwand.getContext('webgl2', {
    alpha: false,
    antialias: false,
    powerPreference: 'high-performance',
    failIfMajorPerformanceCaveat: true,
  });
  if (!gl) throw new Error('WebGL 2 steht nicht zur Verfügung.');
  return gl;
}

/**
 * Wirft, wenn keine echte Grafikkarte zeichnet. Software bräuchte Sekunden für ein Bild und
 * hielte dabei die ganze Seite an. Nicht jeder Browser lehnt das von sich aus ab.
 */
export function pruefeGrafik() {
  const gl = oeffne(document.createElement('canvas'));
  const auskunft = gl.getExtension('WEBGL_debug_renderer_info');
  const name = String(gl.getParameter(auskunft?.UNMASKED_RENDERER_WEBGL ?? gl.RENDERER));
  gl.getExtension('WEBGL_lose_context')?.loseContext();
  if (/swiftshader|llvmpipe|software|basic render/i.test(name)) {
    throw new Error(`Keine Grafikkarte: ${name}`);
  }
}

export function erzeugeSzene(leinwand: HTMLCanvasElement, stadt: Stadt, sparsam: boolean): Szene {
  const gl = oeffne(leinwand);
  const genau = gl.getExtension('EXT_color_buffer_float') !== null;
  const format = genau ? gl.RGBA16F : gl.RGBA8;
  const abtastungen = sparsam ? 0 : Math.min(4, gl.getParameter(gl.MAX_SAMPLES) as number);

  // ── Programme ─────────────────────────────────────────────────────────────
  function programm(ecke: string, farbe: string) {
    const p = gl.createProgram();
    for (const [typ, text] of [
      [gl.VERTEX_SHADER, ecke],
      [gl.FRAGMENT_SHADER, farbe],
    ] as const) {
      const teil = gl.createShader(typ);
      if (!teil) throw new Error('Die Grafikkarte ist nicht verfügbar.');
      gl.shaderSource(teil, text);
      gl.compileShader(teil);
      gl.attachShader(p, teil);
    }
    gl.linkProgram(p);
    const orte = new Map<string, WebGLUniformLocation | null>();
    const ort = (name: string) => {
      if (!orte.has(name)) orte.set(name, gl.getUniformLocation(p, name));
      return orte.get(name) ?? null;
    };
    return { p, ort };
  }
  type Programm = ReturnType<typeof programm>;
  const alle = {
    himmel: programm(S.BILD_ECKE, S.HIMMEL_FARBE),
    haus: programm(S.HAUS_ECKE, S.HAUS_FARBE),
    boden: programm(S.BODEN_ECKE, S.BODEN_FARBE),
    baum: programm(S.BAUM_ECKE, S.BAUM_FARBE),
    strasse: programm(S.STRASSE_ECKE, S.STRASSE_FARBE),
    strahl: programm(S.STRAHL_ECKE, S.STRAHL_FARBE),
    kopf: programm(S.KOPFLICHT_ECKE, S.KOPFLICHT_FARBE),
    ring: programm(S.RING_ECKE, S.RING_FARBE),
    funken: programm(S.FUNKEN_ECKE, S.FUNKEN_FARBE),
    bogen: programm(S.BOGEN_ECKE, S.BOGEN_FARBE),
    kleiner: programm(S.BILD_ECKE, S.VERKLEINERN),
    groesser: programm(S.BILD_ECKE, S.VERGROESSERN),
    ausgabe: programm(S.BILD_ECKE, S.AUSGABE),
  };
  for (const { p } of Object.values(alle)) {
    if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) {
      const meldungen = (gl.getAttachedShaders(p) ?? []).map((teil) => gl.getShaderInfoLog(teil));
      throw new Error(`Schattierer: ${meldungen.join(' ')} ${gl.getProgramInfoLog(p) ?? ''}`);
    }
  }

  // ── Formen ────────────────────────────────────────────────────────────────
  function form(
    daten: ArrayBufferView<ArrayBuffer>,
    felder: [anzahl: number, normiert?: boolean][],
    typ: number,
    je = 0,
  ) {
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    const puffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, puffer);
    gl.bufferData(gl.ARRAY_BUFFER, daten, gl.STATIC_DRAW);
    const mass = typ === gl.FLOAT ? 4 : 2;
    const schritt = felder.reduce((summe, [n]) => summe + n, 0) * mass;
    let versatz = 0;
    felder.forEach(([n, normiert = false], stelle) => {
      gl.enableVertexAttribArray(stelle);
      gl.vertexAttribPointer(stelle, n, typ, normiert, schritt, versatz);
      gl.vertexAttribDivisor(stelle, je);
      versatz += n * mass;
    });
    return { vao, puffer, anzahl: daten.byteLength / schritt };
  }
  const haeuser = form(stadt.haeuser, [[4]], gl.SHORT);
  const strassen = form(stadt.strassen, [[2], [2, true], [2]], gl.SHORT);
  const wasser = form(stadt.wasser, [[2]], gl.SHORT);
  const gruen = form(stadt.gruen, [[2]], gl.SHORT);
  const weite = 32_000;
  const boden = form(
    new Int16Array([-weite, -weite, weite, -weite, -weite, weite, weite, weite]),
    [[2]],
    gl.SHORT,
  );
  const baeume = form(stadt.baeume, [[4]], gl.SHORT, 1);
  {
    // Runde Krone aus fünf Seiten und drei Ringen; mehr sieht man aus der Luft nicht.
    const ringe = [
      [0.5, 0.08],
      [1, 0.42],
      [0.66, 0.8],
      [0, 1],
    ] as const;
    const punkt = (seite: number, ring: number) => {
      const [weit = 0, hoch = 0] = ringe[ring] ?? [];
      const winkel = ((seite + ring * 0.5) * Math.PI * 2) / 5;
      return [Math.cos(winkel) * weit, Math.sin(winkel) * weit, hoch];
    };
    const krone = [0, 1, 2, 3, 4].flatMap((s) =>
      [0, 1, 2].flatMap((r) => [
        ...[...punkt(s, r), ...punkt(s + 1, r), ...punkt(s, r + 1)],
        ...(r < 2 ? [...punkt(s + 1, r), ...punkt(s + 1, r + 1), ...punkt(s, r + 1)] : []),
      ]),
    );
    gl.bindVertexArray(baeume.vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(krone), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);
  }
  const leer = gl.createVertexArray();
  let lichter = form(new Float32Array(0), [[2], [4], [4]], gl.FLOAT, 1);

  // ── Zwischenbilder ────────────────────────────────────────────────────────
  function bild(breite: number, hoehe: number) {
    const textur = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, textur);
    gl.texStorage2D(gl.TEXTURE_2D, 1, format, breite, hoehe);
    for (const [name, wert] of [
      [gl.TEXTURE_MIN_FILTER, gl.LINEAR],
      [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
      [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
      [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
    ] as const) {
      gl.texParameteri(gl.TEXTURE_2D, name, wert);
    }
    const rahmen = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, rahmen);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, textur, 0);
    return { textur, rahmen, breite, hoehe };
  }
  function loesche({ textur, rahmen }: { textur: WebGLTexture; rahmen: WebGLFramebuffer }) {
    gl.deleteTexture(textur);
    gl.deleteFramebuffer(rahmen);
  }
  const lichtkarte = bild(LICHTKARTE, LICHTKARTE);
  let haupt: ReturnType<typeof bild> | undefined;
  let stufen: ReturnType<typeof bild>[] = [];
  let roh:
    { rahmen: WebGLFramebuffer; farbe: WebGLRenderbuffer; tiefe: WebGLRenderbuffer } | undefined;

  function verwirf() {
    if (haupt) loesche(haupt);
    stufen.forEach(loesche);
    if (roh) {
      gl.deleteFramebuffer(roh.rahmen);
      gl.deleteRenderbuffer(roh.farbe);
      gl.deleteRenderbuffer(roh.tiefe);
    }
  }

  function setzeGroesse(breite: number, hoehe: number) {
    if (leinwand.width === breite && leinwand.height === hoehe && haupt) return;
    leinwand.width = breite;
    leinwand.height = hoehe;
    verwirf();
    haupt = bild(breite, hoehe);
    stufen = Array.from({ length: STUFEN }, (_, i) =>
      bild(Math.max(1, breite >> (i + 1)), Math.max(1, hoehe >> (i + 1))),
    );
    const rahmen = gl.createFramebuffer();
    const farbe = gl.createRenderbuffer();
    const tiefe = gl.createRenderbuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, rahmen);
    for (const [puffer, form, stelle] of [
      [farbe, format, gl.COLOR_ATTACHMENT0],
      [tiefe, gl.DEPTH_COMPONENT24, gl.DEPTH_ATTACHMENT],
    ] as const) {
      gl.bindRenderbuffer(gl.RENDERBUFFER, puffer);
      gl.renderbufferStorageMultisample(gl.RENDERBUFFER, abtastungen, form, breite, hoehe);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER, stelle, gl.RENDERBUFFER, puffer);
    }
    roh = { rahmen, farbe, tiefe };
  }

  // ── Zeichnen ──────────────────────────────────────────────────────────────
  function starte(programm: Programm, z: Zustand, matrix: Float32Array<ArrayBuffer>, ort: Vektor) {
    gl.useProgram(programm.p);
    gl.uniformMatrix4fv(programm.ort('kamera'), false, matrix);
    gl.uniform3fv(programm.ort('auge'), ort);
    gl.uniform1f(programm.ort('zeit'), z.zeit);
    gl.uniform1f(programm.ort('dunst'), 3000 + z.blick.abstand * 0.9);
    gl.uniform1f(programm.ort('wach'), z.wach);
    gl.uniform1f(programm.ort('feinheit'), 0.3443 / leinwand.height);
    gl.uniform1f(programm.ort('seiten'), leinwand.width / leinwand.height);
    gl.uniform1i(programm.ort('schein'), 0);
    gl.uniform4fv(programm.ort('rahmen'), RAHMEN);
    gl.uniform1f(programm.ort('ablauf'), z.ablauf);
    gl.uniform1f(programm.ort('gewaehlt'), z.gewaehlt);
    gl.uniform1f(programm.ort('betonung'), z.betonung);
    gl.uniform3fv(programm.ort('eigenerTon'), z.ton ?? [-1, -1, -1]);
    gl.uniform1f(programm.ort('abendrot'), z.abendrot);
  }

  function zeichneLichtkarte(z: Zustand, matrix: Float32Array<ArrayBuffer>, ort: Vektor) {
    gl.bindFramebuffer(gl.FRAMEBUFFER, lichtkarte.rahmen);
    gl.viewport(0, 0, LICHTKARTE, LICHTKARTE);
    gl.clearColor(0, 0, 0, 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.disable(gl.DEPTH_TEST);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);
    starte(alle.ring, z, matrix, ort);
    gl.uniform1i(alle.ring.ort('vonOben'), 1);
    gl.bindVertexArray(lichter.vao);
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, lichter.anzahl);
  }

  function zeichneStadt(z: Zustand, matrix: Float32Array<ArrayBuffer>, ort: Vektor) {
    gl.disable(gl.BLEND);
    gl.disable(gl.DEPTH_TEST);
    gl.depthMask(false);
    starte(alle.himmel, z, matrix, ort);
    gl.uniformMatrix4fv(alle.himmel.ort('zurueck'), false, umkehrung(matrix));
    gl.bindVertexArray(leer);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    gl.enable(gl.DEPTH_TEST);
    gl.depthMask(true);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, lichtkarte.textur);
    starte(alle.haus, z, matrix, ort);
    gl.bindVertexArray(haeuser.vao);
    gl.drawArrays(gl.TRIANGLES, 0, haeuser.anzahl);

    starte(alle.baum, z, matrix, ort);
    gl.bindVertexArray(baeume.vao);
    gl.drawArraysInstanced(gl.TRIANGLES, 0, 75, baeume.anzahl);

    starte(alle.strasse, z, matrix, ort);
    gl.bindVertexArray(strassen.vao);
    gl.drawArrays(gl.TRIANGLES, 0, strassen.anzahl);

    starte(alle.boden, z, matrix, ort);
    for (const [flaeche, stoff, hoehe, mass, was] of [
      [wasser, 2, 0.25, 0.25, gl.TRIANGLES],
      [gruen, 1, 0.12, 0.25, gl.TRIANGLES],
      [boden, 0, 0, 1, gl.TRIANGLE_STRIP],
    ] as const) {
      gl.uniform1i(alle.boden.ort('stoff'), stoff);
      gl.uniform1f(alle.boden.ort('hoehe'), hoehe);
      gl.uniform1f(alle.boden.ort('mass'), mass);
      gl.bindVertexArray(flaeche.vao);
      gl.drawArrays(was, 0, flaeche.anzahl);
    }
  }

  function zeichneLichter(z: Zustand, matrix: Float32Array<ArrayBuffer>, ort: Vektor) {
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);
    gl.depthMask(false);
    gl.bindVertexArray(lichter.vao);
    for (const programm of [alle.ring, alle.strahl, alle.kopf]) {
      starte(programm, z, matrix, ort);
      gl.uniform1i(programm.ort('vonOben'), 0);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, lichter.anzahl);
    }
    gl.bindVertexArray(leer);
    if (z.bogen && z.bogen.fortschritt > 0) {
      starte(alle.bogen, z, matrix, ort);
      gl.uniform3fv(alle.bogen.ort('von'), z.bogen.von);
      gl.uniform3fv(alle.bogen.ort('nach'), z.bogen.nach);
      gl.uniform3fv(alle.bogen.ort('ton'), z.bogen.farbe);
      gl.uniform1f(alle.bogen.ort('fortschritt'), z.bogen.fortschritt);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 128);
    }
    if (z.funken && z.funken.fortschritt > 0 && z.funken.fortschritt < 1) {
      starte(alle.funken, z, matrix, ort);
      gl.uniform3fv(alle.funken.ort('ziel'), z.funken.ziel);
      gl.uniform1f(alle.funken.ort('fortschritt'), z.funken.fortschritt);
      gl.uniform1f(alle.funken.ort('umkreis'), z.funken.umkreis);
      gl.uniform1f(alle.funken.ort('dafuer'), z.funken.dafuer);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, z.funken.anzahl * 10);
    }
    gl.depthMask(true);
  }

  function durch(
    programm: Programm,
    quelle: WebGLTexture,
    ziel: { rahmen: WebGLFramebuffer | null; breite: number; hoehe: number },
  ) {
    gl.bindFramebuffer(gl.FRAMEBUFFER, ziel.rahmen);
    gl.viewport(0, 0, ziel.breite, ziel.hoehe);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, quelle);
    gl.uniform1i(programm.ort('bild'), 0);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  function lassLeuchten(z: Zustand) {
    if (!haupt) return;
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.BLEND);
    gl.bindVertexArray(leer);
    gl.useProgram(alle.kleiner.p);
    let quelle = haupt.textur;
    stufen.forEach((stufe, i) => {
      gl.uniform1i(alle.kleiner.ort('erstes'), i === 0 ? 1 : 0);
      durch(alle.kleiner, quelle, stufe);
      quelle = stufe.textur;
    });
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);
    gl.useProgram(alle.groesser.p);
    for (let i = stufen.length - 1; i > 0; i--) {
      const [von, nach] = [stufen[i], stufen[i - 1]];
      if (!von || !nach) continue;
      gl.uniform1f(alle.groesser.ort('staerke'), 0.8);
      durch(alle.groesser, von.textur, nach);
    }
    gl.disable(gl.BLEND);
    gl.useProgram(alle.ausgabe.p);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, stufen[0]?.textur ?? null);
    gl.uniform1i(alle.ausgabe.ort('leuchten'), 1);
    gl.uniform1f(alle.ausgabe.ort('zeit'), z.zeit);
    gl.uniform1f(alle.ausgabe.ort('blende'), z.blende);
    durch(alle.ausgabe, haupt.textur, {
      rahmen: null,
      breite: leinwand.width,
      hoehe: leinwand.height,
    });
  }

  return {
    setzeGroesse,
    setzeLichter(neu) {
      gl.deleteVertexArray(lichter.vao);
      gl.deleteBuffer(lichter.puffer);
      const daten = new Float32Array(
        neu.flatMap(({ ort, farbe, hoehe, aufgang, puls }, i) => [
          ...ort,
          ...farbe,
          1,
          hoehe,
          aufgang,
          puls ? 1 : 0,
          (i * 0.618) % 1,
        ]),
      );
      lichter = form(daten, [[2], [4], [4]], gl.FLOAT, 1);
    },
    zeichne(z) {
      if (!haupt || !roh || gl.isContextLost()) return;
      const matrix = kamera(z.blick, leinwand.width / leinwand.height, z.versatz);
      const ort = auge(z.blick);
      zeichneLichtkarte(z, matrix, ort);
      gl.bindFramebuffer(gl.FRAMEBUFFER, roh.rahmen);
      gl.viewport(0, 0, leinwand.width, leinwand.height);
      gl.clear(gl.DEPTH_BUFFER_BIT);
      zeichneStadt(z, matrix, ort);
      zeichneLichter(z, matrix, ort);
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, roh.rahmen);
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, haupt.rahmen);
      const { width: b, height: h } = leinwand;
      gl.blitFramebuffer(0, 0, b, h, 0, 0, b, h, gl.COLOR_BUFFER_BIT, gl.NEAREST);
      gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.COLOR_ATTACHMENT0, gl.DEPTH_ATTACHMENT]);
      lassLeuchten(z);
    },
    beende() {
      verwirf();
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    },
  };
}
