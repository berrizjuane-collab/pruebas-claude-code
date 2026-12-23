/* Shishapangma · la cresta sobre los pastos — motor de la web (sin dependencias).
   Escenario WebGL en el que, entre lámina y lámina, sube el agua del Paiku Tso: la lámina que se va se refleja del
   revés en el lago y la nueva aparece a través del agua, que se calma.  Piezas colgadas con física de péndulo, la mala
   del altímetro, rótulos de cimas y campos proyectados con la cámara de cada lámina, ruta y perfil ligados al scroll. */
(() => {
'use strict';
const D = document, R = D.documentElement;
R.classList.add('js');
const $ = (s, r = D) => r.querySelector(s);
const $$ = (s, r = D) => [...r.querySelectorAll(s)];
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const suave = t => t * t * (3 - 2 * t);
const miles = n => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches;
const tactil = matchMedia('(pointer: coarse)').matches;

// ------------------------------------------------------------------------------------------ orientación
// Una sola lámina apaisada para todo; 'v' (pantallas estrechas o verticales) solo cambia el encuadre y las zonas.
const IW = 2560, IH = 1440, TODA = [0, 0, 1, 1];
const mqMovil = matchMedia('(max-width: 760px), (max-aspect-ratio: 4/5)');
const orientar = () => (mqMovil.matches ? 'v' : 'h');
let ORI = orientar();
let VW = innerWidth, VH = innerHeight;

// ------------------------------------------------------------------------------------------ capítulos
const nums = s => (s ? s.trim().split(/\s+/).map(Number) : null);
const caps = $$('section.cap').map((el, i) => {
  const d = el.dataset;
  return {
    el, i, id: el.id, lamina: d.lamina,
    kbh: nums(d.kb) || [1.02, .5, .5, 1.04, .5, .5], kbv: nums(d.kbV) || [1, .5, .5, 1, .5, .5],
    foco: { h: nums(d.foco) || TODA, v: nums(d.focoV) || nums(d.foco) || TODA },
    dim: +(d.dim || .08), noche: +(d.noche || 0), nieve: +(d.nieve || 0), estrellas: +(d.estrellas || 0),
    brillos: +(d.brillos || 0), banda: nums(d.banda) || [.66, .98], alt: +(d.alt || 0), nombre: d.capitulo || '', pines: d.pines || null, top: 0, h: 1,
  };
});
const pasosRuta = $$('#ruta .paso[data-tramo]');
const pasosNombre = $$('#nombre .paso');
const topPaso = new Map();
function medir() {
  VW = innerWidth; VH = innerHeight;
  const y = scrollY;
  for (const c of caps) { const r = c.el.getBoundingClientRect(); c.top = r.top + y; c.h = r.height; }
  for (const p of [...pasosRuta, ...pasosNombre]) topPaso.set(p, p.getBoundingClientRect().top + y);
  const rb = $('.barra').getBoundingClientRect();
  barraH = rb.bottom;
  const rm = $('.mala').getBoundingClientRect();
  malaCaja = [rm.left - 8, rm.top - 16, VW, rm.bottom + 16];
}
let barraH = 64, malaCaja = [0, 0, 0, 0];
// márgenes (px) que la caja de foco debe respetar: barra y mala (a la derecha en escritorio, bajo la barra en móvil)
// y el aire que piden los rótulos encima
function margenes(c) {
  const pins = c && c.pines ? 1 : 0;
  return ORI === 'v' ? [Math.max(barraH, malaCaja[3]) + 4 + pins * 56, 6, 8, 6] : [barraH + 4 + pins * 70, VW - malaCaja[0] + 4, 8, 8];
}

// ------------------------------------------------------------------------------------------ WebGL
const lienzo = $('#fondo');
let gl = null, U = {}, esGL2 = false;
try {
  gl = lienzo.getContext('webgl2', { antialias: false, alpha: false, premultipliedAlpha: false, powerPreference: 'high-performance' });
  esGL2 = !!gl;
  if (!gl) gl = lienzo.getContext('webgl', { antialias: false, alpha: false }) || lienzo.getContext('experimental-webgl');
} catch (e) { gl = null; }

const VS = `attribute vec2 p; varying vec2 vUv;
void main(){ vUv = vec2(p.x * .5 + .5, .5 - p.y * .5); gl_Position = vec4(p, 0., 1.); }`;
// La transición es el lago: una línea de agua sube por la pantalla.  Por encima queda la lámina que se va; por debajo,
// esa misma lámina reflejada del revés (Fresnel: casi espejo junto a la orilla del agua) y, a través del agua, la
// lámina nueva, ondulada por las olas que se calman a medida que sube el nivel.  En las crestas, destellos.
const FS = `#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
varying vec2 vUv;
uniform sampler2D uA, uB;
uniform vec4 uTA, uTB;
uniform float uP, uT, uDim, uNoche, uLA, uLB, uAsp, uSuave;
uniform vec3 uFondo, uAgua;
float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float ruido(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3. - 2. * f);
  return mix(mix(h21(i), h21(i + vec2(1., 0.)), u.x), mix(h21(i + vec2(0., 1.)), h21(i + vec2(1., 1.)), u.x), u.y); }
float fbm(vec2 p){ float a = .5, s = 0.; for (int i = 0; i < 4; i++){ s += a * ruido(p); p = p * 2.03 + 17.1; a *= .5; } return s; }
vec3 lamina(sampler2D t, vec4 T, vec2 uv, float listo){
  vec2 q = T.xy + clamp(uv, 0., 1.) * T.zw;
  vec3 c = texture2D(t, clamp(q, vec2(.0005), vec2(.9995))).rgb;
  return mix(uFondo, c, listo);
}
vec3 laminaLibre(sampler2D t, vec4 T, vec2 uv, float listo){        // sin recortar al encuadre: el reflejo puede
  vec2 q = T.xy + uv * T.zw;                                          // mirar más arriba de lo que se ve en pantalla
  vec3 c = texture2D(t, clamp(q, vec2(.0005), vec2(.9995))).rgb;
  return mix(uFondo, c, listo);
}
vec3 noche(vec3 c){
  float L = clamp(dot(c, vec3(.299, .587, .114)) * 1.45, 0., 1.);
  vec3 base = mix(vec3(6., 12., 30.) / 255., vec3(190., 204., 236.) / 255., pow(L, 1.35));
  return .78 * base + .22 * c * vec3(.45, .55, .9);
}
void main(){
  vec2 uv = vUv;
  vec3 col;
  if (uP <= .0005) col = lamina(uA, uTA, uv, uLA);
  else if (uP >= .9995) col = lamina(uB, uTB, uv, uLB);
  else if (uSuave > .5) col = mix(lamina(uA, uTA, uv, uLA), lamina(uB, uTB, uv, uLB), smoothstep(0., 1., uP));
  else {
    float p = uP;
    float nivel = mix(1.14, -.14, p);                                  // p ya llega suavizado desde el scroll
    float x = uv.x * uAsp;
    float ola = .010 * sin(x * 7.5 + uT * 1.6) + .005 * sin(x * 19. - uT * 2.3) + .004 * (fbm(vec2(x * 3., uT * .3)) - .5);
    float lw = nivel + ola;
    if (uv.y < lw) {
      col = lamina(uA, uTA, uv, uLA);
      float cerca = smoothstep(.14, 0., lw - uv.y);
      col = mix(col, col * vec3(.84, .9, 1.), cerca * .55);          // la bruma fría sobre el agua
    } else {
      // bajo la línea de agua: perspectiva de una superficie que se aleja hacia la orilla (las olas se aprietan allí)
      float d = uv.y - lw;
      float pr = 1. / (d * 3. + .5);
      float calma = 1. - .7 * smoothstep(.35, 1., p);
      float zw = pr + uT * .16, xw = x * (1. + pr * .6);
      float o1 = fbm(vec2(xw * 3., zw * 5.));
      float o2 = fbm(vec2(xw * 6. + 3.1, zw * 12. - uT * .35));
      vec2 r = vec2((o1 - .5) * .012, (o2 - .5) * .06) * calma;        // el reflejo se rompe más en vertical
      vec2 ur = vec2(uv.x + r.x, lw - d * .92 + r.y);                    // espejo respecto a la orilla del agua
      vec3 refl = laminaLibre(uA, uTA, ur, uLA);
      float fuera = smoothstep(0., -.06, uTA.y + ur.y * uTA.w);        // por encima de la lámina: el reflejo se apaga
      refl = mix(refl, uAgua, .12 + .3 * clamp(d * 2., 0., 1.)) * vec3(.88, .94, 1.04);
      vec3 tras = lamina(uB, uTB, uv + r * .8 * (1. - p), uLB);          // la lámina nueva, vista a través del agua
      tras = mix(tras, uAgua, .2 * (1. - smoothstep(.5, 1., p)) * exp(-d * 1.5));
      float fres = clamp(exp(-d * 3.4) * (1. - smoothstep(.72, 1., p)), 0., 1.) * (1. - fuera);
      col = mix(tras, refl, fres * .93);
      // destellos: rayitas horizontales en las crestas, finas y apretadas junto a la orilla
      float g = ruido(vec2(xw * 22., zw * 36. + uT * .5));
      float destello = smoothstep(.85, .98, g) * smoothstep(.42, .7, o2);
      col += destello * exp(-d * 5.) * vec3(1., .96, .9) * .5 * calma;
      // la orilla: una línea de espuma fina y viva, con una sombra justo debajo
      float orilla = exp(-pow(d * 230., 2.)) * (.5 + .5 * fbm(vec2(x * 14., uT * .7)));
      col *= 1. - .18 * exp(-pow((d - .012) * 90., 2.));
      col = mix(col, vec3(.93, .96, 1.), orilla * .5);
    }
  }
  col = mix(col, noche(col), uNoche);
  vec2 dd = vUv - .5; dd.x *= mix(1., uAsp, .6);
  float vig = smoothstep(.98, .28, length(dd));
  col *= mix(1., .6 + .4 * vig, .75);
  col *= 1. - uDim;
  col += (h21(vUv * vec2(1733., 977.) + fract(uT * .37)) - .5) * .016;
  gl_FragColor = vec4(col, 1.);
}`;
function compilar(tipo, src) {
  const s = gl.createShader(tipo); gl.shaderSource(s, src); gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}
if (gl) {
  try {
    const prog = gl.createProgram();
    gl.attachShader(prog, compilar(gl.VERTEX_SHADER, VS));
    gl.attachShader(prog, compilar(gl.FRAGMENT_SHADER, FS));
    gl.bindAttribLocation(prog, 0, 'p');
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
    gl.useProgram(prog);
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    for (const n of ['uA', 'uB', 'uTA', 'uTB', 'uP', 'uT', 'uDim', 'uNoche', 'uLA', 'uLB', 'uAsp', 'uSuave', 'uFondo', 'uAgua'])
      U[n] = gl.getUniformLocation(prog, n);
    gl.uniform1i(U.uA, 0); gl.uniform1i(U.uB, 1);
    gl.uniform3f(U.uFondo, 14 / 255, 42 / 255, 92 / 255);
    gl.uniform3f(U.uAgua, 16 / 255, 46 / 255, 92 / 255);
    gl.uniform1f(U.uSuave, reducido ? 1 : 0);
  } catch (err) { console.warn('WebGL no disponible:', err); gl = null; }
}
if (!gl) { lienzo.hidden = true; $('#respaldo').hidden = false; }

const texturas = new Map();
function pedir(clave, subirYa = true) {
  const key = clave + '-h';
  let T = texturas.get(key);
  if (!T) {
    T = { key, img: new Image(), tex: null, cargada: false, lista: false, t0: 0, uso: 0 };
    T.img.decoding = 'async';
    T.img.onload = () => { T.cargada = true; };
    T.img.src = `laminas/${key}.webp`;
    texturas.set(key, T);
  }
  T.uso = performance.now();
  if (subirYa && gl && T.cargada && !T.tex) subir(T);
  return T;
}
function subir(T) {
  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, T.img);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  if (esGL2) { gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); }
  else gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  T.tex = tex; T.lista = true; T.t0 = T.vista ? performance.now() - 2000 : performance.now(); T.vista = true;
  const vivas = [...texturas.values()].filter(t => t.tex).sort((a, b) => b.uso - a.uso);
  for (const t of vivas.slice(5)) { gl.deleteTexture(t.tex); t.tex = null; t.lista = false; }
}
const aparicion = T => (T && (gl ? T.lista : T.cargada) ? clamp((performance.now() - T.t0) / 800) : 0);

// encuadre dirigido: rectángulo de la lámina (en uv) que cubre la pantalla con zoom z hacia (fx, fy), sin que la
// caja de foco [u0 v0 u1 v1] del capítulo salga de la pantalla menos sus márgenes mg [arriba, derecha, abajo,
// izquierda] en px. Si la caja no cabe (pantallas muy estrechas o muy anchas), la vista se queda dentro de ella.
function encuadre(z, fx, fy, caja = TODA, mg = [0, 0, 0, 0]) {
  const rs = VW / VH, ri = IW / IH;
  let sx0 = 1, sy0 = 1;
  if (rs > ri) sy0 = ri / rs; else sx0 = rs / ri;
  const [u0, v0, u1, v1] = caja;
  const fu = Math.max(.35, 1 - (mg[1] + mg[3]) / VW), fv = Math.max(.35, 1 - (mg[0] + mg[2]) / VH);
  const zmax = Math.min(sx0 * fu / Math.max(u1 - u0, 1e-3), sy0 * fv / Math.max(v1 - v0, 1e-3));
  z = clamp(z, 1, Math.max(1, zmax));
  const sx = sx0 / z, sy = sy0 / z, px = sx / VW, py = sy / VH;
  const eje = (f, s, a, b, mA, mB) => {
    const lo = b + mB - s, hi = a - mA;
    const x = f - s / 2;
    return clamp(lo <= hi ? clamp(x, lo, hi) : clamp(x, hi, lo), 0, 1 - s);
  };
  return [eje(fx, sx, u0, u1, mg[3] * px, mg[1] * px), eje(fy, sy, v0, v1, mg[0] * py, mg[2] * py), sx, sy];
}
// la ruta, de hito en hito: la cámara se acerca a cada campo mientras se lee su ficha y viaja al siguiente con el
// trazo; con la última ficha se abre a la ruta entera
const perfilRuta = $('#perfil');
function camaraRuta(c, T) {
  const cfg = GRUPOS.ruta;
  if (!cfg.L || !cfg.hitos || c.pines !== 'ruta') return T;
  // la cámara llega al CBA con su tablón (el primero) y desde ahí sigue a la cabeza del trazo
  const Rr = avance(pasosRuta, scrollY, 1), R0 = avance(pasosRuta, scrollY, 0) - Rr, pts = cfg.L.ruta;
  if (R0 <= 0 && Rr <= 0) return T;
  const hasta = rutaHasta(cfg, Rr), k = Math.min(pts.length - 2, Math.floor(hasta)), f = hasta - k;
  const u = lerp(pts[k][0], pts[k + 1][0], f), v = lerp(pts[k][1], pts[k + 1][1], f);
  if (!cfg.caja) {
    const dentro = pts.filter(q => q[0] >= 0 && q[0] <= 1 && q[1] >= 0 && q[1] <= 1);
    const us = dentro.map(q => q[0]), vs = dentro.map(q => q[1]);
    cfg.caja = [Math.min(...us) - .04, Math.min(...vs) - .06, Math.max(...us) + .04, Math.max(...vs) + .02].map(x => clamp(x));
  }
  const mg = margenes(c).slice(), zf = ORI === 'v' ? 1.25 : 1.6;
  // el perfil de la ruta ocupa el pie de la pantalla: la cabeza del trazo se queda por encima de él
  const pf = perfilRuta && perfilRuta.getBoundingClientRect();
  if (pf && pf.height && pf.top < VH && pf.bottom > 0) mg[2] = Math.max(mg[2], VH - pf.top + 10);
  const F = encuadre(zf, u, v, [u - .02, v - .03, u + .02, v + .02], mg);
  const A = encuadre(1, (cfg.caja[0] + cfg.caja[2]) / 2, (cfg.caja[1] + cfg.caja[3]) / 2, cfg.caja, mg);
  const ent = reducido ? 1 : suave(clamp(Math.max(R0, Rr / .6))), sal = suave(clamp((Rr - 5.4) / .6));
  return T.map((x, i) => lerp(lerp(x, F[i], ent), A[i], sal));
}
const aPantalla = (T, u, v) => [(u - T[0]) / T[2] * VW, (v - T[1]) / T[3] * VH];

// ------------------------------------------------------------------------------------------ estado por scroll
let raton = [0, 0], ratonS = [0, 0];
addEventListener('pointermove', e => { if (e.pointerType === 'mouse') raton = [e.clientX / VW * 2 - 1, e.clientY / VH * 2 - 1]; }, { passive: true });
const kbDe = (c, t) => { const k = ORI === 'v' ? c.kbv : c.kbh; return [lerp(k[0], k[3], t), lerp(k[1], k[4], t), lerp(k[2], k[5], t)]; };
const progCap = (c, y) => clamp((y + VH - c.top) / (c.h + VH));
let EST = null;
function calcular(t) {
  const y = scrollY;
  let cur = 0;
  for (const c of caps) if (c.top - y < VH * .9) cur = c.i;
  const E = caps[cur], P = caps[cur - 1];
  const ent = P ? suave(clamp((VH * .9 - (E.top - y)) / (VH * .85))) : 1;
  let A, B, p, kA, kB;
  const kE = kbDe(E, progCap(E, y));
  if (P && P.lamina !== E.lamina) { A = P.lamina; B = E.lamina; p = ent; kA = kbDe(P, progCap(P, y)); kB = kE; }
  else if (P) { A = B = E.lamina; p = 1; const kP = kbDe(P, progCap(P, y)); kA = kB = kP.map((v, j) => lerp(v, kE[j], ent)); }
  else { A = B = E.lamina; p = 1; kA = kB = kE; }
  const v = k => lerp(P ? P[k] : E[k], E[k], ent);
  ratonS[0] += (raton[0] - ratonS[0]) * .05; ratonS[1] += (raton[1] - ratonS[1]) * .05;
  const vida = reducido ? 0 : 1;
  const resp = 1 + .005 * Math.sin(t * .0002) * vida;
  const par = (k, c) => encuadre(k[0] * resp * (1 + .012 * vida), k[1] + ratonS[0] * .008 * vida / k[0], k[2] + ratonS[1] * .006 * vida / k[0],
    c.foco[ORI], margenes(c));
  const cA = P && P.lamina !== E.lamina ? P : E;
  EST = { cur, E, P, ent, A, B, p, TA: camaraRuta(cA, par(kA, cA)), TB: camaraRuta(E, par(kB, E)), dim: v('dim'), noche: v('noche'),
    nieve: v('nieve'), estrellas: v('estrellas'), brillos: v('brillos'), banda: E.banda, alt: lerp(P ? P.alt : E.alt, E.alt, ent), y };
  return EST;
}

// ------------------------------------------------------------------------------------------ fondo
const respaldo = $$('#respaldo .rl');
function dibujarFondo(t) {
  const S = EST;
  const TA = pedir(S.A), TB = pedir(S.B);
  if (!gl) {
    const [ra, rb] = respaldo;
    const poner = (el, T, R) => {          // el mismo encuadre que el WebGL, para que los rótulos caigan en su sitio
      if (el.dataset.k !== T.key) { el.style.backgroundImage = `url(laminas/${T.key}.webp)`; el.dataset.k = T.key; }
      const e = VW / R[2] / IW;
      el.style.transform = `translate3d(${(-R[0] * IW * e).toFixed(1)}px, ${(-R[1] * IH * e).toFixed(1)}px, 0) scale(${e.toFixed(4)})`;
    };
    poner(ra, TA, S.TA); poner(rb, TB, S.TB);
    ra.style.opacity = TA.cargada ? 1 - S.p : 0; rb.style.opacity = TB.cargada ? S.p : 0;
    $('#respaldo').style.setProperty('--oscuro', (S.dim + S.noche * .35).toFixed(3));
    return;
  }
  const dpr = Math.min(devicePixelRatio || 1, tactil ? 1.5 : 1.75);
  const w = Math.round(lienzo.clientWidth * dpr), h = Math.round(lienzo.clientHeight * dpr);
  if (lienzo.width !== w || lienzo.height !== h) { lienzo.width = w; lienzo.height = h; }
  gl.viewport(0, 0, w, h);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, TA.tex || null);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, TB.tex || null);
  gl.uniform4fv(U.uTA, S.TA); gl.uniform4fv(U.uTB, S.TB);
  gl.uniform1f(U.uP, S.p); gl.uniform1f(U.uT, t / 1000);
  gl.uniform1f(U.uDim, S.dim); gl.uniform1f(U.uNoche, S.noche);
  gl.uniform1f(U.uAsp, VW / VH);
  gl.uniform1f(U.uLA, aparicion(TA)); gl.uniform1f(U.uLB, aparicion(TB));
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  for (const j of [S.cur + 1, S.cur - 1, S.cur + 2]) {        // subir de antemano la lámina siguiente
    const c = caps[j]; if (!c) continue;
    const T = texturas.get(c.lamina + '-h');
    if (T && T.cargada && !T.tex) { T.uso = performance.now() - 1; subir(T); break; }
  }
}
function precargar() {
  const i = EST ? EST.cur : 0;
  const orden = [];
  for (let d = 0; d < caps.length; d++) for (const j of [i + d, i - d]) if (caps[j] && !orden.includes(caps[j].lamina)) orden.push(caps[j].lamina);
  let k = 0;
  const sig = () => { if (k >= orden.length) return; const T = pedir(orden[k++], false); if (T.cargada) sig(); else T.img.addEventListener('load', sig, { once: true }); };
  sig();
}

// ------------------------------------------------------------------------------------------ rótulos y ruta
let PROY = null;
const capaMarcas = $('#marcas');
const trazo = { svg: $('#trazo'), halo: $('#trazo .halo'), vis: $('#trazo .vis'), ocu: $('#trazo .ocu'), cab: $('#trazo .cab'), cabH: $('#trazo .cab-halo') };
const CORTO = { shisha: 'Shishapangma', central: 'Cima central', molamenqing: 'Molamenqing', porong: 'Porong Ri', langtang_ri: 'Langtang Ri',
  dorje_lakpa: 'Dorje Lakpa', loenpo: 'Loenpo Gang', langtang_lirung: 'Langtang Lirung', ganesh: 'Ganesh I', labuche: 'Labuche Kang',
  gaurishankar: 'Gaurishankar', cho_oyu: 'Cho Oyu', gyachung: 'Gyachung Kang', everest: 'Everest', lhotse: 'Lhotse', makalu: 'Makalu', manaslu: 'Manaslu' };
const CAMPO_TXT = { CBA: 'Campo Base Avanzado', C1: 'Campo 1', C2: 'Campo 2', C3: 'Campo 3', Central: 'Cima central', Cima: 'Cima principal' };
const GRUPOS = {
  macizo: { lamina: 'paiku_tso', cimas: ['shisha', 'molamenqing', 'porong', 'langtang_ri'], destacar: 'shisha' },
  // en la ruta, la cima principal la marca su propio hito (destacado) y la arista cimera se lee en el trazo
  ruta: { lamina: 'ruta', cimas: ['molamenqing', 'porong'], campos: ['CBA', 'C1', 'C2', 'C3', 'Central', 'Cima'], rasgos: true, sinRasgos: ['arista_cimera'], ruta: true, destacarCampo: 'Cima' },
  base: { lamina: 'campo_base', cimas: ['shisha', 'central', 'molamenqing'], destacar: 'shisha' },
  campo1: { lamina: 'campo_1', cimas: ['porong', 'langtang_ri'], destacar: 'porong' },
  campo2: { lamina: 'campo_2', cimas: ['porong', 'langtang_ri'] },
  campo3: { lamina: 'campo_3', cimas: ['porong'] },
  cumbre: { lamina: 'cumbre', cimas: ['shisha', 'cho_oyu', 'everest', 'lhotse', 'makalu'], destacar: 'shisha', estrecho: ['shisha', 'everest'] },
};
let marcas = [];
function crearPin(clase, html) {
  const el = D.createElement('div'); el.className = 'pin ' + clase;
  el.innerHTML = `<span class="hilo"></span><span class="punto"></span><span class="rotulo">${html}</span>`;
  capaMarcas.appendChild(el); return el;
}
function montarMarcas() {
  for (const m of marcas) m.el.remove();
  marcas = [];
  if (!PROY) return;
  for (const [g, cfg] of Object.entries(GRUPOS)) {
    const L = PROY.laminas[cfg.lamina]; if (!L) continue;
    cfg.L = L;
    (cfg.cimas || []).forEach((id, k) => {
      const c = L.cimas.find(x => x.id === id); if (!c) return;
      if (!c.vis && !(cfg.ocultas || []).includes(id)) return;
      const nombre = CORTO[id] || c.nombre;
      const el = crearPin((cfg.destacar === id ? 'destacado ' : '') + (c.vis ? '' : 'oculta'), `${nombre}<i>${miles(c.cota)} m</i>`);
      marcas.push({ el, g, tipo: 'cima', id, c, orden: k });
    });
    for (const id of (cfg.campos || [])) {
      const c = L.campos.find(x => x.id === id); if (!c || !c.vis) continue;
      const el = crearPin(cfg.destacarCampo === id ? 'destacado' : 'campo', `${CAMPO_TXT[id]}<i>${miles(c.cota)} m</i>`);
      marcas.push({ el, g, tipo: 'campo', id, c });
    }
    if (cfg.rasgos) for (const r of L.rasgos) { if (r.vis && !(cfg.sinRasgos || []).includes(r.id)) marcas.push({ el: crearPin('rasgo', r.nombre), g, tipo: 'rasgo', id: r.id, c: r }); }
    if (cfg.ruta) {
      const pts = L.ruta;
      const cerca = (u, v) => { let b = 0, bd = 1e9; pts.forEach((p, k) => { const d = (p[0] - u) ** 2 + (p[1] - v) ** 2; if (d < bd) { bd = d; b = k; } }); return b; };
      const ref = id => { const c = L.campos.find(x => x.id === id) || L.rasgos.find(x => x.id === id); return c ? cerca(c.h[0], c.h[1]) : 0; };
      cfg.hitos = [0, ref('seracs'), ref('C1'), ref('C2'), ref('C3'), ref('Central'), pts.length - 1];
      for (const m of marcas) if (m.g === g && m.tipo !== 'cima') m.idx = ref(m.id);
    }
  }
  for (const m of marcas) { m.ancho = 0; m.h = 34; }
}
// Los rótulos nunca quedan bajo un bloque, la barra o la mala: se meten en la pantalla, cuelgan hacia abajo si arriba
// no hay sitio y, si aun así chocan, se apartan (se funden) mientras pasa el bloque.
const tablas = () => $$('.cap .bloque, .cap .pz, .cap .faldon-cap, #perfil').map(el => el.getBoundingClientRect())
  .filter(r => r.bottom > 0 && r.top < VH && r.width > 2).map(r => [r.left - 8, r.top - 8, r.right + 8, r.bottom + 8]);
function escalonar(lista) {
  lista.sort((a, b) => a.y - b.y);
  const obst = [[-1e4, -1e4, 1e4, barraH + 2], malaCaja, ...tablas()], cajas = [];
  const choca = (x0, y0, x1, y1) => obst.some(c => x0 < c[2] && x1 > c[0] && y0 < c[3] && y1 > c[1]) || cajas.some(c => x0 < c[2] && x1 > c[0] && y0 < c[3] && y1 > c[1]);
  for (const m of lista) {
    const ro = m.el.querySelector('.rotulo');
    if (!m.ancho) { m.ancho = ro.offsetWidth || 110; m.alto = ro.offsetHeight || 28; }
    const der = ORI === 'h' ? malaCaja[0] : VW;
    const xc = clamp(m.x, 10 + m.ancho / 2, der - 10 - m.ancho / 2), dx = Math.round(xc - m.x);
    if (dx !== m.dx) { m.dx = dx; m.el.style.setProperty('--dx', dx + 'px'); }
    const x0 = xc - m.ancho / 2 - 6, x1 = xc + m.ancho / 2 + 6;
    let sitio = null;
    // si el punto se sale de la pantalla (la cámara ya subió tras la cabeza del trazo), el rótulo se retira con él
    const enPantalla = m.x > 32 && m.x < der - 32 && m.y > barraH && m.y < VH - 6;
    const puntoLibre = enPantalla && !obst.slice(2).some(c => m.x > c[0] && m.x < c[2] && m.y > c[1] && m.y < c[3]);
    if (puntoLibre) {
      for (const abajo of [false, true]) {
        for (let h = m.tipo === 'campo' ? 26 : 34; h < 240 && !sitio; h += 10) {
          const ya = abajo ? m.y + h + 4 : m.y - h - 8 - m.alto, yb = ya + m.alto + 4;
          if (ya > barraH && yb < VH - 4 && !choca(x0, ya, x1, yb)) sitio = { abajo, h, caja: [x0, ya, x1, yb] };
        }
        if (sitio) break;
      }
    }
    const tapado = !sitio;
    if (tapado !== !!m.tapado) { m.tapado = tapado; m.el.classList.toggle('tapado', tapado); }
    if (!sitio) continue;
    cajas.push(sitio.caja);
    if (sitio.abajo !== !!m.abajo) { m.abajo = sitio.abajo; m.el.classList.toggle('abajo', sitio.abajo); }
    if (Math.abs(sitio.h - m.h) > 1) { m.h = sitio.h; m.el.style.setProperty('--h', sitio.h + 'px'); }
  }
}
function avance(lista, y, k0 = 0) {
  let Rr = 0;
  lista.forEach((p, k) => { if (k < k0) return; Rr += suave(clamp((VH * .8 - (topPaso.get(p) - y)) / (VH * .45))); });
  return Rr;
}
function rutaHasta(cfg, Rr) {
  const h = cfg.hitos; if (!h) return 0;
  const k = Math.min(h.length - 2, Math.floor(Rr)), f = Rr - k;
  return Rr >= h.length - 1 ? h[h.length - 1] : lerp(h[k], h[k + 1], f);
}
function dibujarTrazo(L, T, hasta) {
  const pts = L.ruta;
  let dv = '', doc = '', prev = null, cab = null;
  const n = Math.min(pts.length - 1, hasta);
  const P = p => aPantalla(T, p[0], p[1]);
  for (let k = 0; k < Math.ceil(n); k++) {
    const f = Math.min(1, n - k);
    const a = pts[k], b = pts[k + 1];
    const [x0, y0] = P(a);
    let [x1, y1] = P(b);
    x1 = lerp(x0, x1, f); y1 = lerp(y0, y1, f);
    const vis = a[3] && b[3];
    if (vis) { if (prev !== true) dv += `M${x0.toFixed(1)} ${y0.toFixed(1)}`; dv += `L${x1.toFixed(1)} ${y1.toFixed(1)}`; }
    else { if (prev !== false) doc += `M${x0.toFixed(1)} ${y0.toFixed(1)}`; doc += `L${x1.toFixed(1)} ${y1.toFixed(1)}`; }
    prev = vis; cab = [x1, y1];
  }
  trazo.vis.setAttribute('d', dv); trazo.halo.setAttribute('d', dv); trazo.ocu.setAttribute('d', doc);
  if (cab && hasta > .5) {
    const pul = reducido ? 0 : (Math.sin(performance.now() / 280) + 1) / 2;
    trazo.cab.setAttribute('cx', cab[0]); trazo.cab.setAttribute('cy', cab[1]); trazo.cab.setAttribute('r', 6);
    trazo.cabH.setAttribute('cx', cab[0]); trazo.cabH.setAttribute('cy', cab[1]); trazo.cabH.setAttribute('r', 11 + pul * 8);
  } else { trazo.cab.setAttribute('r', 0); trazo.cabH.setAttribute('r', 0); }
}
function actualizarMarcas() {
  if (!PROY) return;
  const S = EST;
  let g = S.E.pines, apagado = 1;
  if (!g && S.P && S.P.pines && S.P.lamina === S.E.lamina) { g = S.P.pines; apagado = clamp(1 - S.ent * 1.8); }
  const cfg = g ? GRUPOS[g] : null;
  const pleno = cfg && S.B === cfg.lamina ? clamp((S.p - .8) / .2) * apagado : 0;
  const y = S.y;
  const Rn = g === 'macizo' ? avance(pasosNombre, y) : 0;
  const Rr = g === 'ruta' ? avance(pasosRuta, y, 1) : 0;
  const hasta = cfg && cfg.ruta ? rutaHasta(cfg, Rr) : 0;
  const activos = [];
  for (const m of marcas) {
    const activo = m.g === g && pleno > 0;
    let on = activo;
    if (activo && g === 'macizo') on = m.id === 'shisha' ? Rn > .3 : Rn > 2.2;
    if (activo && g === 'ruta' && m.tipo !== 'cima') on = (m.idx ?? 0) <= hasta + 1;
    if (activo && g === 'ruta' && m.tipo === 'cima') on = Rr > 5.6;
    if (activo && cfg.estrecho && VW < 600 && m.tipo === 'cima' && !cfg.estrecho.includes(m.id)) on = false;
    m.el.classList.toggle('on', on);
    if (activo) {
      const [x, yy] = aPantalla(S.TB, m.c.h[0], m.c.h[1]);
      m.el.style.transform = `translate3d(${x.toFixed(1)}px, ${yy.toFixed(1)}px, 0)`;
      if (on && m.tipo !== 'rasgo') { m.x = x; m.y = yy; activos.push(m); }
    }
  }
  if (activos.length) escalonar(activos);
  capaMarcas.style.opacity = pleno;
  if (cfg && cfg.ruta && pleno > 0) { dibujarTrazo(cfg.L, S.TB, hasta); trazo.svg.style.opacity = pleno; }
  else trazo.svg.style.opacity = 0;
  if (g === 'ruta') { actualizarPerfil(Rr); S.plenoRuta = pleno; }
}

// ------------------------------------------------------------------------------------------ perfil
const perfil = { svg: $('#perfil svg'), dato: $('#perfil-dato'), km: [], z: [], hitosKm: [] };
const PX = km => km / perfil.kmMax * 600, PY = z => 160 - (z - 5400) / (8200 - 5400) * 150;
function construirPerfil() {
  if (!PROY || !perfil.svg) return;
  const pts = PROY.perfil.puntos;
  perfil.km = pts.map(p => p[0]); perfil.z = pts.map(p => p[1]); perfil.kmMax = perfil.km[perfil.km.length - 1];
  let d = '';
  pts.forEach((p, k) => { d += (k ? 'L' : 'M') + PX(p[0]).toFixed(1) + ' ' + PY(p[1]).toFixed(1); });
  $('.linea', perfil.svg).setAttribute('d', d);
  $('.area', perfil.svg).setAttribute('d', d + `L600 170L0 170Z`);
  const cm = PROY.perfil.campos, ct = PROY.perfil.cotas;
  perfil.hitosKm = [cm.CBA, (cm.CBA + cm.C1) * .55, cm.C1, cm.C2, cm.C3, cm.Central, perfil.kmMax];
  const g = $('.marcas', perfil.svg); g.innerHTML = '';
  const ns = 'http://www.w3.org/2000/svg';
  for (const id of ['CBA', 'C1', 'C2', 'C3', 'Cima']) {
    const km = id === 'Cima' ? perfil.kmMax : cm[id];
    const x = PX(km), y = PY(ct[id]);
    const l = D.createElementNS(ns, 'line'); l.setAttribute('x1', x); l.setAttribute('x2', x); l.setAttribute('y1', y); l.setAttribute('y2', 168); g.appendChild(l);
    const t = D.createElementNS(ns, 'text'); t.setAttribute('x', Math.min(566, Math.max(2, x - 10))); t.setAttribute('y', y - 8); t.textContent = id; g.appendChild(t);
  }
}
function actualizarPerfil(Rr) {
  if (!perfil.km.length) return;
  const h = perfil.hitosKm;
  const k = Math.min(h.length - 2, Math.floor(Rr)), f = Rr - k;
  const km = Rr >= h.length - 1 ? h[h.length - 1] : lerp(h[k], h[k + 1], f);
  let j = perfil.km.findIndex(v => v >= km); if (j < 0) j = perfil.km.length - 1;
  const z = perfil.z[j];
  let d = '';
  for (let i = 0; i <= j; i++) d += (i ? 'L' : 'M') + PX(perfil.km[i]).toFixed(1) + ' ' + PY(perfil.z[i]).toFixed(1);
  $('.hecho', perfil.svg).setAttribute('d', d);
  const p = $('.punto', perfil.svg); p.setAttribute('cx', PX(km)); p.setAttribute('cy', PY(z));
  perfil.dato.textContent = `${km.toFixed(1).replace('.', ',')} km · ${miles(z)} m`;
  EST.altRuta = Math.max(5620, z);       // en la ruta, la cota de la mala sube con la cabeza del trazo
}

// ------------------------------------------------------------------------------------------ piezas colgadas: péndulo
// Cada faldón, bandera o paño colgado es un péndulo amortiguado: lo empujan la aceleración del scroll, la caída al
// aparecer y el ratón o el dedo.
const colgados = $$('.colgado').map(el => {
  const w = el.getBoundingClientRect().width || 300;
  const f = clamp(1.25 - w / 1400, .55, 1.2);
  return { el, ang: 0, vel: 0, w: 2 * Math.PI * f, z: .15 + Math.random() * .05 };
});
const visibles = new Set();
const obsColg = new IntersectionObserver(es => {
  for (const e of es) {
    const c = colgados.find(x => x.el === e.target); if (!c) continue;
    if (e.isIntersecting) { visibles.add(c); if (!c.visto && c.el.hasAttribute('data-caida')) { c.visto = true; c.el.classList.add('visto'); c.vel += (Math.random() < .5 ? -1 : 1) * (12 + Math.random() * 10); } }
    else visibles.delete(c);
  }
}, { rootMargin: '0px 0px -8% 0px' });
colgados.forEach(c => obsColg.observe(c.el));
function empujar(c, fuerza) { if (!reducido) c.vel += fuerza; }
for (const c of colgados) {
  c.el.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') empujar(c, (Math.random() < .5 ? -1 : 1) * 8); });
  c.el.addEventListener('pointerdown', () => empujar(c, (Math.random() < .5 ? -1 : 1) * 15));
}
let yAnt = scrollY, vAnt = 0, vScroll = 0;
function pendulos(dt) {
  if (reducido) return;
  const s = dt / 1000;
  const v = (scrollY - yAnt) / Math.max(s, 1e-3); yAnt = scrollY;
  vScroll += (v - vScroll) * clamp(s * 12);
  const acel = (vScroll - vAnt) / Math.max(s, 1e-3); vAnt = vScroll;
  for (const c of visibles) {
    const F = clamp(-acel * .0015, -55, 55);
    const a = -c.w * c.w * c.ang - 2 * c.z * c.w * c.vel + F;
    c.vel += a * s; c.ang += c.vel * s;
    c.ang = clamp(c.ang, -8, 8);
    if (Math.abs(c.ang) < .002 && Math.abs(c.vel) < .002) { c.ang = 0; c.vel = 0; }
    c.el.style.setProperty('--giro', c.ang.toFixed(3) + 'deg');
  }
}

// ------------------------------------------------------------------------------------------ apariciones
const obsVer = new IntersectionObserver(es => {
  for (const e of es) if (e.isIntersecting) { e.target.classList.add('visto'); obsVer.unobserve(e.target); }
}, { rootMargin: '0px 0px -12% 0px' });
$$('.paso, .cronologia li').forEach(el => obsVer.observe(el));
const obsCifras = new IntersectionObserver(es => {
  for (const e of es) {
    if (!e.isIntersecting) continue;
    obsCifras.unobserve(e.target);
    const el = e.target, fin = +el.dataset.cuenta, t0 = performance.now(), dur = reducido ? 0 : 1600;
    const paso = t => {
      const k = dur ? clamp((t - t0) / dur) : 1;
      const v = fin * (1 - Math.pow(1 - k, 3));
      el.textContent = fin >= 1900 && fin <= 2100 ? String(Math.round(v)) : miles(v);
      if (k < 1) requestAnimationFrame(paso);
    };
    requestAnimationFrame(paso);
  }
}, { threshold: .6 });
$$('[data-cuenta]').forEach(el => { el.textContent = '0'; obsCifras.observe(el); });

// ------------------------------------------------------------------------------------------ mala del altímetro
const cuentas = $$('#cuentas li'), cotaEl = $('#cota');
const ALT0 = 4500, ALT1 = 8200;
function colocarCuentas() {
  for (const li of cuentas) {
    const a = +li.dataset.alt;
    li.style.setProperty('--y', ((ALT1 - a) / (ALT1 - ALT0) * 100).toFixed(2) + '%');
    li.style.setProperty('--x', ((a - ALT0) / (ALT1 - ALT0) * 100).toFixed(2) + '%');
  }
}
let altPrev = null;
function actualizarMala() {
  const a = EST.altRuta ? lerp(EST.alt, EST.altRuta, EST.plenoRuta || 0) : EST.alt;
  cotaEl.style.setProperty('--y', ((ALT1 - a) / (ALT1 - ALT0) * 100).toFixed(2) + '%');
  cotaEl.style.setProperty('--x', ((a - ALT0) / (ALT1 - ALT0) * 100).toFixed(2) + '%');
  // de camino, la cota corre de diez en diez; al llegar, se para en la del capítulo (8 027, no 8 030)
  // (también en la ruta: al pasar por un campo o por la cima, la cota es la suya)
  const parada = [EST.E.alt, ...cuentas.map(li => +li.dataset.alt)].find(v => Math.abs(a - v) < 6);
  const ver = parada !== undefined ? parada : Math.round(a / 10) * 10;
  if (String(ver) !== cotaEl.dataset.v) { cotaEl.dataset.v = ver; cotaEl.firstChild.textContent = miles(ver); }
  for (const li of cuentas) {
    const b = +li.dataset.alt;
    const pasada = a >= b - 15;
    if (pasada !== li.classList.contains('pasada')) {
      li.classList.toggle('pasada', pasada);
      if (pasada && altPrev !== null) { li.classList.remove('suena'); void li.offsetWidth; li.classList.add('suena'); }
    }
  }
  altPrev = a;
}

// ------------------------------------------------------------------------------------------ aire: nieve, estrellas y destellos del lago
const aire = $('#aire'), ctx = aire.getContext('2d');
let copos = [], chispas = [], destellos = [];
function prepararAire() {
  const dpr = Math.min(devicePixelRatio || 1, 1.5);
  aire.width = Math.round(VW * dpr); aire.height = Math.round(VH * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const n = tactil ? 90 : 170;
  copos = Array.from({ length: n }, () => ({ x: Math.random() * VW, y: Math.random() * VH, r: .6 + Math.random() * 2.1, v: 18 + Math.random() * 46, f: Math.random() * 6.28 }));
  chispas = Array.from({ length: 70 }, () => ({ x: Math.random() * VW, y: Math.random() * VH * .34, r: .5 + Math.random() * 1.2, f: Math.random() * 6.28, w: .6 + Math.random() * 2 }));
  // los destellos se reparten con perspectiva: pocos y diminutos junto a la orilla lejana, más y mayores cerca
  destellos = Array.from({ length: tactil ? 46 : 80 }, () => {
    const q = Math.random() ** .7;
    return { x: Math.random() * VW, q, l: 2 + q * q * 13, f: Math.random() * 6.28, w: .7 + Math.random() * 2.2 };
  });
  if (!chispa) {                   // un destello suave (elipse con degradado) que se estira al dibujarlo
    chispa = D.createElement('canvas'); chispa.width = 64; chispa.height = 16;
    const c = chispa.getContext('2d'), g = c.createRadialGradient(32, 8, 0, 32, 8, 32);
    g.addColorStop(0, 'rgba(255,250,238,1)'); g.addColorStop(.18, 'rgba(255,244,222,.75)');
    g.addColorStop(.5, 'rgba(236,228,255,.18)'); g.addColorStop(1, 'rgba(236,228,255,0)');
    c.setTransform(1, 0, 0, .25, 0, 6); c.fillStyle = g; c.fillRect(0, -26, 64, 64);
  }
}
let chispa = null;
function dibujarAire(t, dt) {
  const nieve = reducido ? 0 : EST.nieve, est = EST.estrellas, br = reducido ? 0 : EST.brillos * clamp(EST.p * 2 - 1);
  ctx.clearRect(0, 0, VW, VH);
  if (nieve < .01 && est < .01 && br < .01) return;
  const s = dt / 1000, viento = 30 + 22 * Math.sin(t * .00031);
  if (nieve > .01) {
    ctx.fillStyle = '#F2F0EA';
    const n = Math.round(copos.length * clamp(nieve * 2.4));
    for (let i = 0; i < n; i++) {
      const c = copos[i];
      c.y += c.v * s; c.x += (viento + Math.sin(t * .001 + c.f) * 14) * s * (c.r / 2);
      if (c.y > VH + 4) { c.y = -4; c.x = Math.random() * VW; }
      if (c.x > VW + 4) c.x = -4;
      ctx.globalAlpha = .35 + .4 * (c.r / 2.7);
      ctx.beginPath(); ctx.arc(c.x, c.y, c.r, 0, 6.283); ctx.fill();
    }
  }
  if (est > .01) {
    ctx.fillStyle = '#F4F1FF';
    for (const c of chispas) {
      const a = Math.max(0, Math.sin(t * .001 * c.w + c.f)) ** 6 * est * .9;
      if (a < .02) continue;
      ctx.globalAlpha = a; ctx.beginPath(); ctx.arc(c.x, c.y, c.r, 0, 6.283); ctx.fill();
    }
  }
  if (br > .01) {                  // destellos del sol en las ondas del lago: chispas alargadas que titilan y derivan
    const [y0, y1] = EST.banda;
    ctx.globalCompositeOperation = 'lighter';
    for (const c of destellos) {
      const a = Math.max(0, Math.sin(t * .0016 * c.w + c.f)) ** 8 * br * (.35 + .4 * c.q);
      if (a < .02) continue;
      c.x += (6 + 10 * c.q) * s; if (c.x > VW + 20) c.x = -20;
      const y = VH * (y0 + (y1 - y0) * c.q), L = c.l * (1 + .4 * Math.sin(t * .002 + c.f));
      ctx.globalAlpha = a; ctx.drawImage(chispa, c.x - L, y - L * .16, L * 2, L * .32);
    }
    ctx.globalCompositeOperation = 'source-over';
  }
  ctx.globalAlpha = 1;
}

// ------------------------------------------------------------------------------------------ galería
const LAMINAS = [
  ['paiku_tso', 'El macizo desde el Paiku Tso', '4 760 m · tarde dorada', 'El macizo del Shishapangma, a 62 km, reflejado en el Paiku Tso; a la izquierda, el Molamenqing; a la derecha, el Porong Ri y el Langtang Ri.'],
  ['campo_base', 'Campo Base Avanzado', '5 620 m · tarde · glaciar Yebokangjal', 'Llega la caravana de yaks; al fondo, la vertiente norte, 2 400 m más arriba.'],
  ['campo_1', 'Campo 1', '6 360 m · media mañana', 'La repisa sobre el campo de seracs, bajo el Porong Ri.'],
  ['campo_2', 'Campo 2', '7 000 m · alba', 'El sol, a la espalda, enciende el Porong Ri y el Langtang Ri; encima, la sombra de la Tierra.'],
  ['campo_3', 'Campo 3', '7 450 m · medianoche', 'La luna sobre la meseta tibetana y el Paiku Tso; luz en las carpas.'],
  ['cumbre', 'Cumbre', '8 008 m · primera hora', 'Desde la cima central, la arista hasta la principal; en el horizonte, el Cho Oyu y el Everest.'],
  ['ruta', 'La ruta normal', 'desde 11 000 m al noroeste · tarde', 'El glaciar Yebokangjal, el campo de seracs, la pala, la cara noroeste y la arista norte.'],
];
const pista = $('#pista-galeria');
if (pista) {
  const rom = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII'];
  pista.innerHTML = LAMINAS.map(([k, t, s, x], i) => `<figure class="lamina-g"><div class="marco"><img src="laminas/${k}-g.webp" alt="${x}" loading="lazy" width="1280" height="720"></div>
    <figcaption><h3>${rom[i]} · ${t}<small>${s}</small></h3><p>${x}</p></figcaption></figure>`).join('');
}

// ------------------------------------------------------------------------------------------ barra
const capEl = $('#capitulo'), friso = $('.barra .friso');
let capPrev = '';
function actualizarBarra() {
  const n = EST.E.nombre;
  if (n !== capPrev) {
    capPrev = n;
    if (reducido) capEl.textContent = n;
    else { capEl.style.opacity = 0; setTimeout(() => { capEl.textContent = n; capEl.style.opacity = 1; }, 180); }
  }
  const total = D.documentElement.scrollHeight - VH;
  friso.style.setProperty('--leido', clamp(scrollY / Math.max(total, 1)).toFixed(4));
}

// ------------------------------------------------------------------------------------------ bucle
let tPrev = performance.now(), visible = true;
D.addEventListener('visibilitychange', () => { visible = !D.hidden; if (visible) { tPrev = performance.now(); requestAnimationFrame(marco); } });
function marco(t) {
  if (!visible) return;
  const dt = Math.min(64, t - tPrev); tPrev = t;
  calcular(t);
  dibujarFondo(t);
  actualizarMarcas();
  actualizarMala();
  actualizarBarra();
  pendulos(dt);
  dibujarAire(t, dt);
  requestAnimationFrame(marco);
}

let reloj = 0;
function alCambiarTamano() {
  clearTimeout(reloj);
  reloj = setTimeout(() => {
    const o = orientar();
    medir(); prepararAire(); colocarCuentas();
    if (o !== ORI) { ORI = o; precargar(); }
    medir();
    for (const m of marcas) m.ancho = 0;
  }, 120);
}
addEventListener('resize', alCambiarTamano, { passive: true });
addEventListener('orientationchange', alCambiarTamano, { passive: true });
addEventListener('load', medir);
if (D.fonts && D.fonts.ready) D.fonts.ready.then(medir);

fetch('datos/proyecciones.json').then(r => r.json()).then(j => { PROY = j; montarMarcas(); construirPerfil(); })
  .catch(err => console.warn('Sin proyecciones:', err));

if (reducido) { const a = $('#ondas animate'); if (a) a.remove(); }
medir(); colocarCuentas(); prepararAire();
calcular(performance.now());
precargar();
requestAnimationFrame(marco);
})();
