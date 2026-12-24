/** Programme für die Grafikkarte (GLSL ES 3.00). Alle Farben sind linear, Längen in Metern. */

const KOPF = `#version 300 es
precision highp float;
precision highp int;
uniform mat4 kamera;
uniform vec3 auge;
uniform float zeit;
uniform float dunst;
uniform float abendrot;
`;

/** Abendhimmel: unten im Westen glüht noch der Sonnenuntergang nach. */
const HIMMEL = `
const vec3 WESTEN = vec3(-.93, .37, 0.);
vec3 himmel(vec3 r) {
  float h = clamp(r.z, 0., 1.);
  float glut = pow(max(dot(normalize(vec3(r.xy, .0001)), WESTEN), 0.), 2.5) * abendrot;
  vec3 rand = mix(vec3(.026, .052, .112), vec3(.34, .125, .085), glut * .8);
  vec3 mitte = mix(vec3(.012, .032, .080), vec3(.060, .040, .092), glut * .7);
  vec3 c = mix(rand, mitte, smoothstep(0., .16, h));
  return mix(c, vec3(.0035, .0095, .028), smoothstep(.08, .62, h));
}
vec3 imDunst(vec3 farbe, vec3 ort) {
  // An hauchdünnen Kanten kann ein einzelner Bildpunkt entgleisen; er würde sonst weithin strahlen.
  if (!(dot(farbe, farbe) < 80.)) farbe = vec3(.02);
  vec3 weg = ort - auge;
  float weit = length(weg);
  float dicht = 1. - exp(-pow(weit / dunst, 1.7));
  // Von oben gesehen liegt unter dem Dunst die dunkle Stadt, nicht der helle Horizont.
  float flach = smoothstep(.55, .05, -weg.z / weit);
  return mix(farbe, himmel(vec3(weg.xy / weit, .02)) * mix(.42, 1., flach), dicht);
}
float zufall(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}
float wolke(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3. - 2. * f);
  return mix(mix(zufall(i), zufall(i + vec2(1., 0.)), f.x), mix(zufall(i + vec2(0., 1.)), zufall(i + 1.), f.x), f.y);
}
`;

/** Schein der Anliegen auf Häuser und Straßen, von oben gesehen vorab gezeichnet. */
const SCHEIN = `
uniform sampler2D schein;
uniform vec4 rahmen;
vec3 scheinBei(vec2 p) {
  vec2 uv = (p - rahmen.xy) / rahmen.zw;
  if (uv.x < 0. || uv.y < 0. || uv.x > 1. || uv.y > 1.) return vec3(0.);
  return texture(schein, uv).rgb;
}
`;

export const HAUS_ECKE = `${KOPF}
layout(location = 0) in vec4 ecke;
out vec3 ort;
flat out float art;
void main() {
  ort = ecke.xyz * .25;
  art = ecke.w;
  gl_Position = kamera * vec4(ort, 1.);
}`;

export const HAUS_FARBE = `${KOPF}${HIMMEL}${SCHEIN}
in vec3 ort;
flat in float art;
uniform float wach;
out vec4 farbe;
void main() {
  vec3 kreuz = cross(dFdx(ort), dFdy(ort));
  // Hauchdünne Dreiecke haben am Rand keine messbare Fläche.
  vec3 n = dot(kreuz, kreuz) > 1e-12 ? normalize(kreuz) : vec3(0., 0., 1.);
  vec3 blick = ort - auge;
  if (dot(n, blick) > 0.) n = -n;
  bool dach = art >= 0.;
  float zahl = dach ? art : -art - 1.;
  float sorte = mod(zahl, 8.);
  float haus = floor(zahl / 8.);
  float eigen = fract(haus * .6180339);
  bool kirche = sorte == 1.;
  bool palast = sorte == 2.;
  float weit = length(blick);

  vec3 stoff = dach
    ? mix(vec3(.105, .118, .150), vec3(.170, .098, .082), step(.45, eigen) * .8)
    : mix(vec3(.140, .148, .172), vec3(.190, .168, .148), fract(eigen * 7.3));
  vec3 oben = mix(vec3(.030, .050, .108), vec3(.088, .142, .285), n.z * .5 + .5);
  float abend = max(dot(n, normalize(vec3(-.90, .36, .22))), 0.);
  float tief = mix(.30, 1., smoothstep(0., 24., ort.z));
  vec3 licht = oben * tief + vec3(1., .42, .24) * abend * .30 * abendrot * tief;
  licht += vec3(1., .58, .28) * exp(-ort.z / 5.5) * (dach ? 0. : .32);
  if (kirche || palast) {
    // Scheinwerfer am Boden, die nach oben hin schwächer werden
    stoff = dach ? stoff : vec3(.30, .255, .20);
    licht += vec3(1., .66, .34) * (kirche ? 1.5 : 1.) * wach * exp(-ort.z / 48.) * (dach ? .30 : .75 + .25 * n.y);
  }
  vec3 c = stoff * licht;

  vec3 nah = scheinBei(ort.xy);
  c += stoff * nah * 5.5 * exp(-ort.z / 65.) + nah * (dach ? .035 : .07) * exp(-ort.z / 50.);

  if (!dach && !kirche && sorte != 3. && abs(n.z) < .3) {
    vec2 quer = normalize(vec2(-n.y, n.x));
    vec2 raster = vec2(dot(ort.xy, quer) / 2.9, (ort.z - .8) / 3.35);
    vec2 zelle = floor(raster);
    vec2 f = fract(raster);
    vec2 rand = min(fwidth(raster) * .75, vec2(1.));
    float fenster = smoothstep(.24 - rand.x, .24 + rand.x, f.x) * smoothstep(.76 + rand.x, .76 - rand.x, f.x)
      * smoothstep(.26 - rand.y, .26 + rand.y, f.y) * smoothstep(.80 + rand.y, .80 - rand.y, f.y);
    float los = zufall(zelle + vec2(haus * .731, haus * .137));
    float voll = mix(.10, .34, fract(eigen * 13.7));
    float an = step(1. - voll, los) * step(fract(los * 41.3), wach);
    float fern = smoothstep(.30, .95, max(rand.x, rand.y));
    float hell = mix(fenster * an, voll * .20 * wach, fern);
    vec3 ton = mix(vec3(1., .56, .22), vec3(1., .78, .50), fract(los * 17.));
    ton = mix(ton, vec3(.45, .66, 1.), step(.93, fract(los * 29.)));
    c = mix(c, c * .45 + himmel(reflect(normalize(blick), n)) * .16, fenster * (1. - fern) * (1. - an));
    c += ton * hell * mix(.55, 1.75, fract(los * 7.)) * smoothstep(2600., 500., weit);
    c += ton * hell * .62 * smoothstep(500., 2600., weit);
  }
  farbe = vec4(imDunst(c, ort), 1.);
}`;

export const BAUM_ECKE = `${KOPF}
layout(location = 0) in vec4 baum;
layout(location = 1) in vec3 form;
out vec3 ort;
flat out float los;
void main() {
  float hoch = baum.z * .25;
  los = baum.w / 32000.;
  float dreh = los * 6.28;
  vec2 r = mat2(cos(dreh), sin(dreh), -sin(dreh), cos(dreh)) * form.xy;
  ort = vec3(baum.xy * .25 + r * hoch * mix(.34, .46, fract(los * 7.)), form.z * hoch);
  gl_Position = kamera * vec4(ort, 1.);
}`;

export const BAUM_FARBE = `${KOPF}${HIMMEL}${SCHEIN}
in vec3 ort;
flat in float los;
out vec4 farbe;
void main() {
  vec3 kreuz = cross(dFdx(ort), dFdy(ort));
  vec3 n = dot(kreuz, kreuz) > 1e-12 ? normalize(kreuz) : vec3(0., 0., 1.);
  if (dot(n, ort - auge) > 0.) n = -n;
  vec3 stoff = mix(vec3(.040, .085, .060), vec3(.075, .100, .050), fract(los * 5.));
  float tief = smoothstep(-2., 16., ort.z);
  vec3 licht = mix(vec3(.030, .050, .108), vec3(.115, .185, .330), n.z * .5 + .5) * tief;
  licht += vec3(1., .42, .24) * max(dot(n, normalize(vec3(-.90, .36, .22))), 0.) * .28 * tief;
  licht += scheinBei(ort.xy) * 2.6 * exp(-ort.z / 45.);
  farbe = vec4(imDunst(stoff * licht, ort), 1.);
}`;

export const BODEN_ECKE = `${KOPF}
layout(location = 0) in vec2 ecke;
uniform float hoehe;
uniform float mass;
out vec3 ort;
void main() {
  ort = vec3(ecke * mass, hoehe);
  gl_Position = kamera * vec4(ort, 1.);
}`;

export const BODEN_FARBE = `${KOPF}${HIMMEL}${SCHEIN}
in vec3 ort;
uniform int stoff;
out vec4 farbe;
void main() {
  vec3 blick = normalize(ort - auge);
  vec3 nah = scheinBei(ort.xy);
  vec3 c;
  if (stoff == 2) {
    float kraeuseln = wolke(ort.xy * .16 + zeit * vec2(.35, .2)) + wolke(ort.xy * .43 - zeit * vec2(.3, .5)) - 1.;
    float anders = wolke(ort.xy * .21 - zeit * vec2(.25, .3)) + wolke(ort.xy * .37 + zeit * vec2(.45, .1)) - 1.;
    vec3 n = normalize(vec3(kraeuseln * .05, anders * .05, 1.));
    vec3 r = reflect(blick, n);
    c = himmel(vec3(r.xy, abs(r.z))) * .85 + vec3(.004, .010, .018) + nah * .85 * (.7 + kraeuseln * .4);
  } else if (stoff == 1) {
    float laub = wolke(ort.xy / 9.) * .6 + wolke(ort.xy / 3.5) * .4;
    c = mix(vec3(.002, .008, .009), vec3(.009, .027, .023), laub) + nah * vec3(.35, .6, .4) * .5 * (.5 + laub);
  } else {
    c = vec3(.0060, .0100, .0195) + nah * .42;
  }
  farbe = vec4(imDunst(c, ort), 1.);
}`;

export const STRASSE_ECKE = `${KOPF}
layout(location = 0) in vec2 mitte;
layout(location = 1) in vec2 quer;
layout(location = 2) in vec2 lage;
uniform float feinheit;
out vec3 ort;
out vec3 band;
void main() {
  float breite = abs(lage.y);
  vec2 m = mitte * .25;
  float weit = distance(vec3(m, 0.), auge);
  // Ferne Straßen bleiben einen Bildpunkt breit, werden dafür dunkler. Sonst flimmern sie.
  float halb = max(breite * .5, weit * feinheit);
  ort = vec3(m + quer * halb, .35);
  band = vec3(lage.x * .25, sign(lage.y), breite);
  gl_Position = kamera * vec4(ort, 1.);
}`;

export const STRASSE_FARBE = `${KOPF}${HIMMEL}${SCHEIN}
in vec3 ort;
in vec3 band;
uniform float feinheit;
uniform float wach;
out vec4 farbe;
void main() {
  float breite = band.z;
  float weit = distance(ort, auge);
  float schmal = min(1., breite * .5 / (weit * feinheit));
  bool schiene = breite < 4.;
  float rang = clamp((breite - 4.) / 10., 0., 1.);
  float laengs = (fract(band.x / 27.) - .5) * 27.;
  float seitlich = band.y * breite * .5;
  float laterne = exp(-(laengs * laengs + seitlich * seitlich) / 15.);
  float mitteln = smoothstep(500., 1700., weit);
  laterne = mix(laterne, .20, mitteln);
  vec3 c = vec3(.012, .016, .026);
  vec3 warm = mix(vec3(1., .50, .20), vec3(1., .66, .36), rang);
  float quer = exp(-band.y * band.y * .8);
  if (!schiene) c += warm * laterne * quer * mix(.24, .80, rang) * wach;
  else c += vec3(.012, .020, .034);
  c += scheinBei(ort.xy) * (schiene ? .18 : .55);

  if (breite >= 8.) {
    float spur = band.y > 0. ? 1. : -1.;
    float fahrt = band.x * spur - zeit * mix(9., 15., rang) * mix(.8, 1.2, step(0., spur));
    float platz = floor(fahrt / 46.);
    float da = step(.42, zufall(vec2(platz, breite + spur)));
    float lang = (fract(fahrt / 46.) - .5) * 46.;
    float wagen = exp(-pow(lang / 1.6, 2.)) + exp(-pow(lang / 6.5, 2.)) * step(lang, 0.) * .28;
    float inSpur = exp(-pow((abs(band.y) - .45) / .26, 2.));
    vec3 lampe = spur > 0. ? vec3(1., .90, .72) * 2.4 : vec3(1., .10, .05) * 1.7;
    c += lampe * wagen * inSpur * da * wach * smoothstep(3400., 900., weit);
  }
  farbe = vec4(imDunst(c * mix(.35, 1., schmal), ort), 1.);
}`;

/** Je Anliegen: Ort, Höhe, Farbe, Reihenfolge des Erscheinens und Betonung. */
const LICHT = `
layout(location = 0) in vec2 platz;
layout(location = 1) in vec4 ton;
layout(location = 2) in vec4 werte;
uniform float ablauf;
uniform float betonung;
uniform float gewaehlt;
uniform vec3 eigenerTon;
float istGewaehlt() { return float(gl_InstanceID) == gewaehlt ? 1. : 0.; }
vec3 farbton() { return istGewaehlt() > .5 && eigenerTon.r >= 0. ? eigenerTon : ton.rgb; }
float aufgang() { return smoothstep(werte.y, werte.y + .06, ablauf * 1.06); }
`;

export const STRAHL_ECKE = `${KOPF}${LICHT}
uniform float feinheit;
out vec2 lage;
out vec4 glanz;
void main() {
  vec2 e = vec2[4](vec2(-1., 0.), vec2(1., 0.), vec2(-1., 1.), vec2(1., 1.))[gl_VertexID];
  float auf = aufgang();
  float ist = istGewaehlt();
  float hoch = werte.x * mix(.2, 1., auf) * mix(1., 1.55, ist);
  float weit = distance(vec3(platz, hoch), auge);
  vec2 zumAuge = auge.xy - platz;
  vec2 rechts = normalize(vec2(-zumAuge.y, zumAuge.x));
  float breit = max(4.5, weit * feinheit * 3.2) * mix(1., 1.7, ist);
  lage = e;
  float ruhe = mix(1., mix(.30, 1., ist), betonung);
  glanz = vec4(farbton(), auf * ruhe * mix(1., 1.5, ist));
  gl_Position = kamera * vec4(vec3(platz + rechts * e.x * breit, e.y * hoch), 1.);
}`;

export const STRAHL_FARBE = `${KOPF}
in vec2 lage;
in vec4 glanz;
out vec4 farbe;
void main() {
  float x = lage.x;
  float kern = exp(-x * x * 90.);
  float hof = exp(-x * x * 9.);
  float hoch = mix(.16, 1., pow(max(lage.y, 0.), 1.7));
  float ende = smoothstep(1., .985, lage.y);
  farbe = vec4((glanz.rgb * hof * .55 + mix(glanz.rgb, vec3(1.), .28) * kern * 1.9) * hoch * ende * glanz.a, 0.);
}`;

export const KOPFLICHT_ECKE = `${KOPF}${LICHT}
uniform float feinheit;
uniform float seiten;
out vec2 lage;
out vec4 glanz;
void main() {
  vec2 e = vec2[4](vec2(-1.), vec2(1., -1.), vec2(-1., 1.), vec2(1.))[gl_VertexID];
  float auf = aufgang();
  float ist = istGewaehlt();
  vec3 ort = vec3(platz, werte.x * mix(.2, 1., auf) * mix(1., 1.55, ist));
  float weit = distance(ort, auge);
  float puls = 1. + werte.z * .22 * sin(zeit * 2.2 + werte.w * 6.28);
  float blitz = 1. + 5. * smoothstep(.08, 0., abs(ablauf * 1.06 - werte.y - .03));
  float gross = max(15., weit * feinheit * 11.) * puls * mix(1., 1.6, ist);
  lage = e;
  float ruhe = mix(1., mix(.30, 1., ist), betonung);
  glanz = vec4(farbton(), auf * ruhe * mix(1., 1.6, ist) * mix(1., blitz, step(ablauf, .999)));
  vec4 p = kamera * vec4(ort, 1.);
  float bild = gross / (weit * .3443);
  p.xy += e * vec2(bild / seiten, bild) * p.w;
  p.z -= .0004 * p.w;
  gl_Position = p;
}`;

export const KOPFLICHT_FARBE = `${KOPF}
in vec2 lage;
in vec4 glanz;
out vec4 farbe;
void main() {
  float r = length(lage);
  if (r > 1.) discard;
  float kern = smoothstep(.20, .10, r);
  float hof = pow(max(1. - r, 0.), 3.);
  farbe = vec4((glanz.rgb * hof * 1.5 + mix(glanz.rgb, vec3(1.), .42) * kern * 3.2) * glanz.a, 0.);
}`;

/** Wellen am Boden, wo gerade abgestimmt wird, und der Fleck Licht unter jedem Anliegen. */
export const RING_ECKE = `${KOPF}${LICHT}
uniform bool vonOben;
uniform vec4 rahmen;
out vec2 lage;
out vec4 glanz;
out vec2 eigen;
void main() {
  vec2 e = vec2[4](vec2(-1.), vec2(1., -1.), vec2(-1., 1.), vec2(1.))[gl_VertexID];
  float ist = istGewaehlt();
  float weite = vonOben ? mix(130., 260., ist) + werte.z * 60. : mix(70., 130., ist) * (.35 + .65 * max(werte.z, ist));
  lage = e;
  eigen = vec2(max(werte.z, ist), werte.w);
  float ruhe = mix(1., mix(.35, 1., ist), betonung);
  glanz = vec4(farbton(), aufgang() * ruhe * mix(1., 1.5, ist));
  vec2 p = platz + e * weite;
  if (vonOben) gl_Position = vec4((p - rahmen.xy) / rahmen.zw * 2. - 1., 0., 1.);
  else gl_Position = kamera * vec4(p, 1.2, 1.);
}`;

export const RING_FARBE = `${KOPF}
in vec2 lage;
in vec4 glanz;
in vec2 eigen;
uniform bool vonOben;
out vec4 farbe;
void main() {
  float r = length(lage);
  if (r > 1.) discard;
  if (vonOben) {
    farbe = vec4(glanz.rgb * pow(1. - r, 2.4) * glanz.a * .55, 1.);
    return;
  }
  float fleck = pow(1. - r, 4.) * .35;
  float t = fract(zeit * .32 + eigen.y);
  float welle = smoothstep(.045, 0., abs(r - t)) * (1. - t) * eigen.x;
  float zweite = fract(t + .5);
  welle += smoothstep(.045, 0., abs(r - zweite)) * (1. - zweite) * eigen.x;
  farbe = vec4(glanz.rgb * (fleck + welle * .9) * glanz.a, 0.);
}`;

/**
 * Funken: Jede Stimme steigt aus einem Haus der Umgebung auf und fliegt zum Anliegen. Zehn Punkte
 * hintereinander ergeben ihren Schweif.
 */
export const FUNKEN_ECKE = `${KOPF}
uniform vec3 ziel;
uniform float fortschritt;
uniform float umkreis;
uniform float dafuer;
uniform float feinheit;
uniform float seiten;
out vec2 lage;
out vec4 glanz;
float los(float n) { return fract(sin(n * 78.233 + 1.7) * 43758.5453); }
void main() {
  vec2 e = vec2[4](vec2(-1.), vec2(1., -1.), vec2(-1., 1.), vec2(1.))[gl_VertexID];
  float nr = float(gl_InstanceID / 10);
  float schweif = float(gl_InstanceID % 10) / 10.;
  float winkel = los(nr) * 6.2831853;
  float fern = umkreis * sqrt(mix(.05, 1., los(nr + 91.)));
  vec3 start = vec3(ziel.xy + vec2(cos(winkel), sin(winkel)) * fern, mix(6., 20., los(nr + 17.)));
  float eigen = clamp((fortschritt * 1.55 - los(nr + 43.)) * 1.8 - schweif * .075, 0., 1.);
  float t = eigen * eigen * (3. - 2. * eigen);
  vec3 ort = mix(start, ziel, t);
  ort.z += sin(t * 3.14159) * fern * .42;
  ort.xy += vec2(sin(t * 7. + nr), cos(t * 6. + nr * 2.)) * 9. * sin(t * 3.14159);
  float weit = distance(ort, auge);
  float gross = max(5., weit * feinheit * 8.) * (1. - schweif * .75);
  lage = e;
  vec3 ton = los(nr + 7.) < dafuer ? vec3(.62, .42, 1.) : vec3(1., .46, .20);
  glanz = vec4(ton, smoothstep(0., .06, eigen) * smoothstep(1., .95, eigen) * pow(1. - schweif, 2.) * 1.3);
  vec4 p = kamera * vec4(ort, 1.);
  float bild = gross / (weit * .3443);
  p.xy += e * vec2(bild / seiten, bild) * p.w;
  gl_Position = p;
}`;

export const FUNKEN_FARBE = `${KOPF}
in vec2 lage;
in vec4 glanz;
out vec4 farbe;
void main() {
  float r = length(lage);
  if (r > 1.) discard;
  farbe = vec4((glanz.rgb * pow(1. - r, 2.) * 1.6 + vec3(1.) * smoothstep(.3, .1, r) * 2.6) * glanz.a, 0.);
}`;

/** Leuchtende Verbindung zwischen zwei Orten, etwa vom Anliegen zum Rathaus. */
export const BOGEN_ECKE = `${KOPF}
uniform vec3 von;
uniform vec3 nach;
uniform float feinheit;
out vec2 lage;
void main() {
  float t = float(gl_VertexID / 2) / 63.;
  float s = gl_VertexID % 2 == 0 ? -1. : 1.;
  float hoch = distance(von.xy, nach.xy) * .22;
  vec3 ort = mix(von, nach, t) + vec3(0., 0., sin(t * 3.14159) * hoch);
  vec3 weiter = mix(von, nach, t + .01) + vec3(0., 0., sin((t + .01) * 3.14159) * hoch);
  vec3 quer = normalize(cross(weiter - ort, auge - ort));
  lage = vec2(t, s);
  gl_Position = kamera * vec4(ort + quer * s * max(2.6, distance(ort, auge) * feinheit * 2.2), 1.);
}`;

export const BOGEN_FARBE = `${KOPF}
in vec2 lage;
uniform float fortschritt;
uniform vec3 ton;
out vec4 farbe;
void main() {
  float da = smoothstep(fortschritt, fortschritt - .015, lage.x);
  float quer = exp(-lage.y * lage.y * 7.);
  float lauf = pow(max(0., 1. - abs(fract(lage.x * 1.5 - zeit * .45) - .5) * 2.), 10.);
  float spitze = exp(-pow((lage.x - fortschritt) * 26., 2.)) * step(fortschritt, .995);
  farbe = vec4(mix(ton, vec3(1.), .3) * quer * da * (.75 + lauf * 1.8 + spitze * 4.), 0.);
}`;

// ── Nachbearbeitung ──────────────────────────────────────────────────────────
export const BILD_ECKE = `#version 300 es
out vec2 uv;
void main() {
  uv = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.;
  gl_Position = vec4(uv * 2. - 1., 0., 1.);
}`;

export const HIMMEL_FARBE = `${KOPF}${HIMMEL}
in vec2 uv;
uniform mat4 zurueck;
out vec4 farbe;
void main() {
  vec4 fern = zurueck * vec4(uv * 2. - 1., 1., 1.);
  vec3 r = normalize(fern.xyz / fern.w - auge);
  vec3 c = himmel(vec3(r.xy, max(r.z, .015)));
  vec2 gitter = vec2(atan(r.y, r.x) * 260., r.z * 300.);
  float stern = zufall(floor(gitter));
  float funkeln = .6 + .4 * sin(zeit * 1.7 + stern * 90.);
  c += vec3(.8, .9, 1.) * smoothstep(.9965, 1., stern) * smoothstep(.10, .4, r.z)
    * smoothstep(.5, .1, length(fract(gitter) - .5)) * funkeln;
  farbe = vec4(c, 1.);
}`;

export const VERKLEINERN = `#version 300 es
precision highp float;
in vec2 uv;
uniform sampler2D bild;
uniform bool erstes;
out vec4 farbe;
void main() {
  vec2 p = 1. / vec2(textureSize(bild, 0));
  vec3 summe = vec3(0.);
  float gewicht = 0.;
  for (int i = 0; i < 5; i++) {
    vec2 weg = i == 0 ? vec2(0.) : vec2(i % 2 == 0 ? 1. : -1., i > 2 ? 1. : -1.);
    vec3 c = texture(bild, uv + p * weg).rgb;
    float hell = max(c.r, max(c.g, c.b));
    if (!(hell < 64.)) continue;
    // Sehr helle Einzelpunkte zählen weniger, sonst blitzt das Leuchten von Bild zu Bild auf.
    float w = (i == 0 ? 4. : 1.) * (erstes ? 1. / (1. + hell) : 1.);
    summe += c * w;
    gewicht += w;
  }
  vec3 c = summe / max(gewicht, .001);
  if (erstes) c = min(c * smoothstep(.28, 1.1, max(c.r, max(c.g, c.b))), vec3(9.));
  farbe = vec4(c, 1.);
}`;

export const VERGROESSERN = `#version 300 es
precision highp float;
in vec2 uv;
uniform sampler2D bild;
uniform float staerke;
out vec4 farbe;
void main() {
  vec2 p = 1. / vec2(textureSize(bild, 0));
  vec3 c = vec3(0.);
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    c += texture(bild, uv + p * vec2(x, y)).rgb * float((2 - abs(x)) * (2 - abs(y)));
  }
  farbe = vec4(c / 16. * staerke, 1.);
}`;

export const AUSGABE = `#version 300 es
precision highp float;
in vec2 uv;
uniform sampler2D bild;
uniform sampler2D leuchten;
uniform float zeit;
uniform float blende;
out vec4 farbe;
void main() {
  vec3 c = min(texture(bild, uv).rgb, vec3(16.)) + texture(leuchten, uv).rgb * .72;
  vec2 m = uv - .5;
  c *= 1. - dot(m, m) * .55;
  c *= 1.75;
  c = clamp(c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14), 0., 1.);
  c = pow(c, vec3(1. / 2.2));
  // Feines Korn, damit der dunkle Himmel keine Stufen zeigt
  vec2 k = gl_FragCoord.xy + mod(floor(zeit * 24.), 64.) * 5.588238;
  float korn = fract(52.9829189 * fract(dot(k, vec2(.06711056, .00583715))));
  c += (korn - .5) / 150.;
  farbe = vec4(c * blende, 1.);
}`;
