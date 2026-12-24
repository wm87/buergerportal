import{a as e,c as t,d as n,f as r,i,l as a,n as o,o as s,r as c,s as l,t as u,u as d}from"./main-B10XhZCX.js";var f=`#version 300 es
precision highp float;
precision highp int;
uniform mat4 kamera;
uniform vec3 auge;
uniform float zeit;
uniform float dunst;
uniform float abendrot;
`,p=`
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
`,m=`
uniform sampler2D schein;
uniform vec4 rahmen;
vec3 scheinBei(vec2 p) {
  vec2 uv = (p - rahmen.xy) / rahmen.zw;
  if (uv.x < 0. || uv.y < 0. || uv.x > 1. || uv.y > 1.) return vec3(0.);
  return texture(schein, uv).rgb;
}
`,h=`${f}
layout(location = 0) in vec4 ecke;
out vec3 ort;
flat out float art;
void main() {
  ort = ecke.xyz * .25;
  art = ecke.w;
  gl_Position = kamera * vec4(ort, 1.);
}`,g=`${f}${p}${m}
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
}`,_=`${f}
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
}`,v=`${f}${p}${m}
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
}`,y=`${f}
layout(location = 0) in vec2 ecke;
uniform float hoehe;
uniform float mass;
out vec3 ort;
void main() {
  ort = vec3(ecke * mass, hoehe);
  gl_Position = kamera * vec4(ort, 1.);
}`,b=`${f}${p}${m}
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
}`,x=`${f}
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
}`,S=`${f}${p}${m}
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
}`,C=`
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
`,w=`${f}${C}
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
}`,T=`${f}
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
}`,E=`${f}${C}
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
}`,D=`${f}
in vec2 lage;
in vec4 glanz;
out vec4 farbe;
void main() {
  float r = length(lage);
  if (r > 1.) discard;
  float kern = smoothstep(.20, .10, r);
  float hof = pow(max(1. - r, 0.), 3.);
  farbe = vec4((glanz.rgb * hof * 1.5 + mix(glanz.rgb, vec3(1.), .42) * kern * 3.2) * glanz.a, 0.);
}`,O=`${f}${C}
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
}`,k=`${f}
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
}`,A=`${f}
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
}`,j=`${f}
in vec2 lage;
in vec4 glanz;
out vec4 farbe;
void main() {
  float r = length(lage);
  if (r > 1.) discard;
  farbe = vec4((glanz.rgb * pow(1. - r, 2.) * 1.6 + vec3(1.) * smoothstep(.3, .1, r) * 2.6) * glanz.a, 0.);
}`,M=`${f}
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
}`,N=`${f}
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
}`,P=`#version 300 es
out vec2 uv;
void main() {
  uv = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.;
  gl_Position = vec4(uv * 2. - 1., 0., 1.);
}`,F=`${f}${p}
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
}`,I=`#version 300 es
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
}`,L=`#version 300 es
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
}`,R=`#version 300 es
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
}`,z=[-5200,-6400,10400,12800],B=768,ee=6;function V(e){let t=e.getContext(`webgl2`,{alpha:!1,antialias:!1,powerPreference:`high-performance`,failIfMajorPerformanceCaveat:!0});if(!t)throw Error(`WebGL 2 steht nicht zur Verfügung.`);return t}function H(e,r,i){let a=V(e),o=a.getExtension(`EXT_color_buffer_float`)===null?a.RGBA8:a.RGBA16F,s=i?0:Math.min(4,a.getParameter(a.MAX_SAMPLES));function c(e,t){let n=a.createProgram();for(let[r,i]of[[a.VERTEX_SHADER,e],[a.FRAGMENT_SHADER,t]]){let e=a.createShader(r);if(!e)throw Error(`Die Grafikkarte ist nicht verfügbar.`);a.shaderSource(e,i),a.compileShader(e),a.attachShader(n,e)}a.linkProgram(n);let r=new Map;return{p:n,ort:e=>(r.has(e)||r.set(e,a.getUniformLocation(n,e)),r.get(e)??null)}}let l={himmel:c(P,F),haus:c(h,g),boden:c(y,b),baum:c(_,v),strasse:c(x,S),strahl:c(w,T),kopf:c(E,D),ring:c(O,k),funken:c(A,j),bogen:c(M,N),kleiner:c(P,I),groesser:c(P,L),ausgabe:c(P,R)};for(let{p:e}of Object.values(l))if(!a.getProgramParameter(e,a.LINK_STATUS)&&!a.isContextLost()){let t=(a.getAttachedShaders(e)??[]).map(e=>a.getShaderInfoLog(e));throw Error(`Schattierer: ${t.join(` `)} ${a.getProgramInfoLog(e)??``}`)}function u(e,t,n,r=0){let i=a.createVertexArray();a.bindVertexArray(i);let o=a.createBuffer();a.bindBuffer(a.ARRAY_BUFFER,o),a.bufferData(a.ARRAY_BUFFER,e,a.STATIC_DRAW);let s=n===a.FLOAT?4:2,c=t.reduce((e,[t])=>e+t,0)*s,l=0;return t.forEach(([e,t=!1],i)=>{a.enableVertexAttribArray(i),a.vertexAttribPointer(i,e,n,t,c,l),a.vertexAttribDivisor(i,r),l+=e*s}),{vao:i,puffer:o,anzahl:e.byteLength/c}}let f=u(r.haeuser,[[4]],a.SHORT),p=u(r.strassen,[[2],[2,!0],[2]],a.SHORT),m=u(r.wasser,[[2]],a.SHORT),C=u(r.gruen,[[2]],a.SHORT),H=32e3,te=u(new Int16Array([-32e3,-32e3,H,-32e3,-32e3,H,H,H]),[[2]],a.SHORT),U=u(r.baeume,[[4]],a.SHORT,1);{let e=[[.5,.08],[1,.42],[.66,.8],[0,1]],t=(t,n)=>{let[r=0,i=0]=e[n]??[],a=(t+n*.5)*Math.PI*2/5;return[Math.cos(a)*r,Math.sin(a)*r,i]},n=[0,1,2,3,4].flatMap(e=>[0,1,2].flatMap(n=>[...t(e,n),...t(e+1,n),...t(e,n+1),...n<2?[...t(e+1,n),...t(e+1,n+1),...t(e,n+1)]:[]]));a.bindVertexArray(U.vao),a.bindBuffer(a.ARRAY_BUFFER,a.createBuffer()),a.bufferData(a.ARRAY_BUFFER,new Float32Array(n),a.STATIC_DRAW),a.enableVertexAttribArray(1),a.vertexAttribPointer(1,3,a.FLOAT,!1,0,0)}let W=a.createVertexArray(),G=u(new Float32Array,[[2],[4],[4]],a.FLOAT,1);function K(e,t){let n=a.createTexture();a.bindTexture(a.TEXTURE_2D,n),a.texStorage2D(a.TEXTURE_2D,1,o,e,t);for(let[e,t]of[[a.TEXTURE_MIN_FILTER,a.LINEAR],[a.TEXTURE_MAG_FILTER,a.LINEAR],[a.TEXTURE_WRAP_S,a.CLAMP_TO_EDGE],[a.TEXTURE_WRAP_T,a.CLAMP_TO_EDGE]])a.texParameteri(a.TEXTURE_2D,e,t);let r=a.createFramebuffer();return a.bindFramebuffer(a.FRAMEBUFFER,r),a.framebufferTexture2D(a.FRAMEBUFFER,a.COLOR_ATTACHMENT0,a.TEXTURE_2D,n,0),{textur:n,rahmen:r,breite:e,hoehe:t}}function q({textur:e,rahmen:t}){a.deleteTexture(e),a.deleteFramebuffer(t)}let J=K(B,B),Y,X=[],Z;function ne(){Y&&q(Y),X.forEach(q),Z&&(a.deleteFramebuffer(Z.rahmen),a.deleteRenderbuffer(Z.farbe),a.deleteRenderbuffer(Z.tiefe))}function Q(t,n,r,i){a.useProgram(t.p),a.uniformMatrix4fv(t.ort(`kamera`),!1,r),a.uniform3fv(t.ort(`auge`),i),a.uniform1f(t.ort(`zeit`),n.zeit),a.uniform1f(t.ort(`dunst`),3e3+n.blick.abstand*.9),a.uniform1f(t.ort(`wach`),n.wach),a.uniform1f(t.ort(`feinheit`),.3443/e.height),a.uniform1f(t.ort(`seiten`),e.width/e.height),a.uniform1i(t.ort(`schein`),0),a.uniform4fv(t.ort(`rahmen`),z),a.uniform1f(t.ort(`ablauf`),n.ablauf),a.uniform1f(t.ort(`gewaehlt`),n.gewaehlt),a.uniform1f(t.ort(`betonung`),n.betonung),a.uniform3fv(t.ort(`eigenerTon`),n.ton??[-1,-1,-1]),a.uniform1f(t.ort(`abendrot`),n.abendrot)}function re(e,t,n){a.bindFramebuffer(a.FRAMEBUFFER,J.rahmen),a.viewport(0,0,B,B),a.clearColor(0,0,0,1),a.clear(a.COLOR_BUFFER_BIT),a.disable(a.DEPTH_TEST),a.enable(a.BLEND),a.blendFunc(a.ONE,a.ONE),Q(l.ring,e,t,n),a.uniform1i(l.ring.ort(`vonOben`),1),a.bindVertexArray(G.vao),a.drawArraysInstanced(a.TRIANGLE_STRIP,0,4,G.anzahl)}function ie(e,t,r){a.disable(a.BLEND),a.disable(a.DEPTH_TEST),a.depthMask(!1),Q(l.himmel,e,t,r),a.uniformMatrix4fv(l.himmel.ort(`zurueck`),!1,n(t)),a.bindVertexArray(W),a.drawArrays(a.TRIANGLES,0,3),a.enable(a.DEPTH_TEST),a.depthMask(!0),a.activeTexture(a.TEXTURE0),a.bindTexture(a.TEXTURE_2D,J.textur),Q(l.haus,e,t,r),a.bindVertexArray(f.vao),a.drawArrays(a.TRIANGLES,0,f.anzahl),Q(l.baum,e,t,r),a.bindVertexArray(U.vao),a.drawArraysInstanced(a.TRIANGLES,0,75,U.anzahl),Q(l.strasse,e,t,r),a.bindVertexArray(p.vao),a.drawArrays(a.TRIANGLES,0,p.anzahl),Q(l.boden,e,t,r);for(let[e,t,n,r,i]of[[m,2,.25,.25,a.TRIANGLES],[C,1,.12,.25,a.TRIANGLES],[te,0,0,1,a.TRIANGLE_STRIP]])a.uniform1i(l.boden.ort(`stoff`),t),a.uniform1f(l.boden.ort(`hoehe`),n),a.uniform1f(l.boden.ort(`mass`),r),a.bindVertexArray(e.vao),a.drawArrays(i,0,e.anzahl)}function ae(e,t,n){a.enable(a.BLEND),a.blendFunc(a.ONE,a.ONE),a.depthMask(!1),a.bindVertexArray(G.vao);for(let r of[l.ring,l.strahl,l.kopf])Q(r,e,t,n),a.uniform1i(r.ort(`vonOben`),0),a.drawArraysInstanced(a.TRIANGLE_STRIP,0,4,G.anzahl);a.bindVertexArray(W),e.bogen&&e.bogen.fortschritt>0&&(Q(l.bogen,e,t,n),a.uniform3fv(l.bogen.ort(`von`),e.bogen.von),a.uniform3fv(l.bogen.ort(`nach`),e.bogen.nach),a.uniform3fv(l.bogen.ort(`ton`),e.bogen.farbe),a.uniform1f(l.bogen.ort(`fortschritt`),e.bogen.fortschritt),a.drawArrays(a.TRIANGLE_STRIP,0,128)),e.funken&&e.funken.fortschritt>0&&e.funken.fortschritt<1&&(Q(l.funken,e,t,n),a.uniform3fv(l.funken.ort(`ziel`),e.funken.ziel),a.uniform1f(l.funken.ort(`fortschritt`),e.funken.fortschritt),a.uniform1f(l.funken.ort(`umkreis`),e.funken.umkreis),a.uniform1f(l.funken.ort(`dafuer`),e.funken.dafuer),a.drawArraysInstanced(a.TRIANGLE_STRIP,0,4,e.funken.anzahl*10)),a.depthMask(!0)}function $(e,t,n){a.bindFramebuffer(a.FRAMEBUFFER,n.rahmen),a.viewport(0,0,n.breite,n.hoehe),a.activeTexture(a.TEXTURE0),a.bindTexture(a.TEXTURE_2D,t),a.uniform1i(e.ort(`bild`),0),a.drawArrays(a.TRIANGLES,0,3)}function oe(t){if(!Y)return;a.disable(a.DEPTH_TEST),a.disable(a.BLEND),a.bindVertexArray(W),a.useProgram(l.kleiner.p);let n=Y.textur;X.forEach((e,t)=>{a.uniform1i(l.kleiner.ort(`erstes`),+(t===0)),$(l.kleiner,n,e),n=e.textur}),a.enable(a.BLEND),a.blendFunc(a.ONE,a.ONE),a.useProgram(l.groesser.p);for(let e=X.length-1;e>0;e--){let[t,n]=[X[e],X[e-1]];t&&n&&(a.uniform1f(l.groesser.ort(`staerke`),.8),$(l.groesser,t.textur,n))}a.disable(a.BLEND),a.useProgram(l.ausgabe.p),a.activeTexture(a.TEXTURE1),a.bindTexture(a.TEXTURE_2D,X[0]?.textur??null),a.uniform1i(l.ausgabe.ort(`leuchten`),1),a.uniform1f(l.ausgabe.ort(`zeit`),t.zeit),a.uniform1f(l.ausgabe.ort(`blende`),t.blende),$(l.ausgabe,Y.textur,{rahmen:null,breite:e.width,hoehe:e.height})}return{setzeGroesse:function(t,n){if(e.width===t&&e.height===n&&Y)return;e.width=t,e.height=n,ne(),Y=K(t,n),X=Array.from({length:ee},(e,r)=>K(Math.max(1,t>>r+1),Math.max(1,n>>r+1)));let r=a.createFramebuffer(),i=a.createRenderbuffer(),c=a.createRenderbuffer();a.bindFramebuffer(a.FRAMEBUFFER,r);for(let[e,r,l]of[[i,o,a.COLOR_ATTACHMENT0],[c,a.DEPTH_COMPONENT24,a.DEPTH_ATTACHMENT]])a.bindRenderbuffer(a.RENDERBUFFER,e),a.renderbufferStorageMultisample(a.RENDERBUFFER,s,r,t,n),a.framebufferRenderbuffer(a.FRAMEBUFFER,l,a.RENDERBUFFER,e);Z={rahmen:r,farbe:i,tiefe:c}},setzeLichter(e){a.deleteVertexArray(G.vao),a.deleteBuffer(G.puffer),G=u(new Float32Array(e.flatMap(({ort:e,farbe:t,hoehe:n,aufgang:r,puls:i},a)=>[...e,...t,1,n,r,+!!i,a*.618%1])),[[2],[4],[4]],a.FLOAT,1)},zeichne(n){if(!Y||!Z||a.isContextLost())return;let r=d(n.blick,e.width/e.height,n.versatz),i=t(n.blick);re(n,r,i),a.bindFramebuffer(a.FRAMEBUFFER,Z.rahmen),a.viewport(0,0,e.width,e.height),a.clear(a.DEPTH_BUFFER_BIT),ie(n,r,i),ae(n,r,i),a.bindFramebuffer(a.READ_FRAMEBUFFER,Z.rahmen),a.bindFramebuffer(a.DRAW_FRAMEBUFFER,Y.rahmen);let{width:o,height:s}=e;a.blitFramebuffer(0,0,o,s,0,0,o,s,a.COLOR_BUFFER_BIT,a.NEAREST),a.invalidateFramebuffer(a.READ_FRAMEBUFFER,[a.COLOR_ATTACHMENT0,a.DEPTH_ATTACHMENT]),oe(n)},beende(){ne(),a.getExtension(`WEBGL_lose_context`)?.loseContext()}}}var te=5.5,U=3,W=7,G=[1,.8,.62,.48],K=27,q=()=>matchMedia(`(prefers-reduced-motion: reduce)`).matches;function J(e,t){let n=new Worker(new URL(`/buergerportal/static/dist/assets/arbeiter-Dpeu9fba.js`,``+import.meta.url),{type:`module`});return new Promise((r,i)=>{n.addEventListener(`message`,({data:e})=>{`fehler`in e?i(Error(e.fehler)):r(e)}),n.addEventListener(`error`,({message:e})=>{i(Error(e))}),n.postMessage({url:new URL(e,location.href).href,anteil:t})}).finally(()=>{n.terminate()})}var Y=()=>navigator.connection?.saveData===!0;async function X(t){let{leinwand:n,geschichte:f}=t;if(Y())throw Error(`Der Datensparmodus ist an.`);{let e=V(document.createElement(`canvas`)),t=e.getExtension(`WEBGL_debug_renderer_info`),n=String(e.getParameter(t?.UNMASKED_RENDERER_WEBGL??e.RENDERER));if(e.getExtension(`WEBGL_lose_context`)?.loseContext(),/swiftshader|llvmpipe|software|basic render/i.test(n))throw Error(`Keine Grafikkarte: ${n}`)}let p=function(){let{deviceMemory:e=8}=navigator;return e<4||Math.min(screen.width,screen.height)<500}(),[m,h]=await Promise.all([J(t.modell,p?.55:1),fetch(t.lichter).then(e=>e.json())]),g=l(h.lichter),_=H(n,m,p);_.setzeLichter(g);let v=q(),y=v?W:0,b=0,x=0,S=!0,C=0,w=0,T=+!!p,E=0,D=u,O=u,k=1,A=-1,j=new Float32Array(16),M=0;function N(){let{clientWidth:e,clientHeight:t}=n,r=Math.min(devicePixelRatio,p?1.25:1.75)*(G[T]??.48);_.setzeGroesse(Math.max(1,Math.round(e*r)),Math.max(1,Math.round(t*r)))}function P(){M=s(0,1,y/te);let t=i(O,D,s(0,1,k)),a=(1-s(0,1,y/6.5))**2,l={...t,abstand:t.abstand*(1+a*1.1),neigung:t.neigung+a*16,richtung:t.richtung+Math.sin(y*.045)*9-a*28},u=f?e(r(f.point),l):[l,l],d=c(f?x:0,u),p=f?g.findIndex(({id:e})=>e===f.id):-1,m=d.naehe>.02&&p>=0,h=g[p],_=h?[...h.ort,h.hoehe*1.55]:[0,0,0];return{blick:{...d.blick,abstand:d.blick.abstand*(n.clientWidth<n.clientHeight?1.35:1),richtung:d.blick.richtung+(m?Math.sin(y*.11)*2.5:0)},versatz:function(){let e=n.clientWidth>=860,t=s(.3,.9,x)*(1-s(7.4,8,x));return e?[.2+.12*t,.02]:[0,.12+.3*t]}(),zeit:y,wach:s(.05,1,y/U),ablauf:M,gewaehlt:m?p:A,ton:m?d.ton:null,betonung:m?d.naehe:A>=0?.35:0,abendrot:d.abendrot,funken:f&&m?{ziel:_,fortschritt:d.stimmen,umkreis:760,dafuer:f.approval/100,anzahl:Math.min(600,f.votes)}:null,bogen:m&&d.vorlage>0?{von:_,nach:o,fortschritt:d.vorlage,farbe:[.62,.42,1]}:null,blende:s(0,.9,y)}}function F(e){(E=e>K?E+1:Math.max(0,E-2))<=24||(E=0,T<G.length-1?(T++,N()):t.beiUeberlastung())}function I(e){if(C=0,!S)return;let r=w?Math.min(100,e-w):16;w=e,x=v?Math.round(b):x+(b-x)*(1-Math.exp(-r/190)),k=v?1:Math.min(1,k+r/1900),v||(y+=r/1e3);let i=P();if(_.zeichne(i),j=d(i.blick,n.clientWidth/n.clientHeight,i.versatz),M<1||!L){let e=Math.round(g.length*M);t.beiJahr(g[Math.max(0,e-1)]?.jahr??0,M),L=M>=1}v||(F(r),R())}let L=!1;function R(){!C&&S&&(C=requestAnimationFrame(I))}let z=new ResizeObserver(()=>{N(),R()});return z.observe(n),N(),R(),{setzeStelle(e){b=e,R()},waehle(e,t){O=i(O,D,s(0,1,k)),k=0,A=t===null?-1:g.findIndex(e=>e.id===t);let[n,a]=e?r(e):u.ziel;D=e?{ziel:[n,a,40],abstand:1350,neigung:21,richtung:O.richtung+24}:u,R()},zeigeAuf(e,r){if(x>.35&&x<7.6){t.beiZeigen(null,0,0);return}let{clientWidth:i,clientHeight:o}=n,s=null;for(let t of g){let n=a(j,[...t.ort,t.hoehe]);if(!n)continue;let[c,l]=[n[0]*i,n[1]*o],u=Math.hypot(c-e,l-r);u<(s?.weit??24)&&(s={licht:t,x:c,y:l,weit:u})}t.beiZeigen(s?.licht??null,s?.x??0,s?.y??0)},setzeRuhe(e){(v=e)&&(y=Math.max(y,W)),w=0,R()},setzeSichtbar(e){S=e,w=0,R()},beende(){S=!1,cancelAnimationFrame(C),z.disconnect(),_.beende()}}}export{X as starteRegie};