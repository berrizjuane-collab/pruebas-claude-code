/* Dhaulagiri I · la montaña blanca — motor de la web (sin dependencias).
   Escenario WebGL con pasada de brocha entre láminas, letreros colgados con física de péndulo, altímetro de
   campanillas, rótulos de cimas y campos proyectados con la cámara de cada lámina, ruta y perfil ligados al scroll. */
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
const TAM = { h: [2560, 1440], v: [1440, 2880] };
const orientar = () => (innerWidth / innerHeight < 0.8 ? 'v' : 'h');
let ORI = orientar();
let VW = innerWidth, VH = innerHeight;

// ------------------------------------------------------------------------------------------ capítulos
const nums = s => (s ? s.trim().split(/\s+/).map(Number) : null);
const caps = $$('section.cap').map((el, i) => {
  const d = el.dataset;
  return {
    el, i, id: el.id, lamina: d.lamina,
    kbh: nums(d.kb) || [1.04, .5, .5, 1.1, .5, .5], kbv: nums(d.kbV) || nums(d.kb) || [1.04, .5, .5, 1.1, .5, .5],
    dim: +(d.dim || .08), noche: +(d.noche || 0), nieve: +(d.nieve || 0), estrellas: +(d.estrellas || 0),
    ang: (+(d.ang || -6)) * Math.PI / 180, alt: +(d.alt || 0), nombre: d.capitulo || '', pines: d.pines || null, top: 0, h: 1,
  };
});
const pasosRuta = $$('#ruta .paso[data-tramo]');
const pasosNombre = $$('#nombre .paso');
const pasosValle = $$('#thak-khola .paso');
const topPaso = new Map();
function medir() {
  VW = innerWidth; VH = innerHeight;
  const y = scrollY;
  for (const c of caps) { const r = c.el.getBoundingClientRect(); c.top = r.top + y; c.h = r.height; }
  for (const p of [...pasosRuta, ...pasosNombre, ...pasosValle]) topPaso.set(p, p.getBoundingClientRect().top + y);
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
// La transición es una pasada de brocha cargada de cal: bandas de cerdas con retraso propio, borde seco y, en el
// frente, un velo blanquecino de pintura fresca que se seca enseguida.
const FS = `#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
varying vec2 vUv;
uniform sampler2D uA, uB;
uniform vec4 uTA, uTB;
uniform float uP, uT, uDim, uNoche, uAng, uLA, uLB, uAsp, uSem, uSuave;
uniform vec3 uFondo, uCal;
float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float ruido(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3. - 2. * f);
  return mix(mix(h21(i), h21(i + vec2(1., 0.)), u.x), mix(h21(i + vec2(0., 1.)), h21(i + vec2(1., 1.)), u.x), u.y); }
float fbm(vec2 p){ float a = .5, s = 0.; for (int i = 0; i < 4; i++){ s += a * ruido(p); p = p * 2.03 + 17.1; a *= .5; } return s; }
vec3 lamina(sampler2D t, vec4 T, vec2 uv, float listo){
  vec2 q = T.xy + uv * T.zw;
  vec3 c = texture2D(t, clamp(q, vec2(.0005), vec2(.9995))).rgb;
  return mix(uFondo, c, listo);
}
vec3 noche(vec3 c){
  float L = clamp(dot(c, vec3(.299, .587, .114)) * 1.45, 0., 1.);
  vec3 base = mix(vec3(14., 12., 20.) / 255., vec3(196., 200., 224.) / 255., pow(L, 1.35));
  return .78 * base + .22 * c * vec3(.45, .5, .8);
}
void main(){
  vec2 uv = vUv;
  vec3 col;
  if (uP <= .0005) col = lamina(uA, uTA, uv, uLA);
  else if (uP >= .9995) col = lamina(uB, uTB, uv, uLB);
  else {
    vec2 q = uv - .5; q.x *= uAsp;
    float ca = cos(uAng), sa = sin(uAng);
    vec2 r = vec2(ca * q.x + sa * q.y, -sa * q.x + ca * q.y);
    float ex = .5 * (abs(ca) * uAsp + abs(sa));
    float ey = .5 * (abs(sa) * uAsp + abs(ca));
    float f = r.x / ex * .5 + .5;
    float g = r.y / ey * .5 + .5;
    float gw = g + (fbm(vec2(f * 2.6, g * 3.0 + uSem)) - .5) * .06;
    float banda = floor(gw * 6.);
    float retraso = h21(vec2(banda, uSem)) * .3;
    float t = uP * 1.55 - retraso;
    float cerda = ruido(vec2(f * 5., g * 240.)) * .55 + ruido(vec2(f * 1.6, g * 70.)) * .45;
    float seco = (cerda - .5) * .09 + (fbm(vec2(f * 7., g * 18.)) - .5) * .12;
    float m = smoothstep(0., .06, t - f + seco);
    m = mix(m, smoothstep(0., 1., uP), uSuave);
    vec2 dir = vec2(ca, sa) / vec2(uAsp, 1.);
    float frente = smoothstep(.0, .05, t - f + seco) * (1. - smoothstep(.05, .2, t - f + seco));
    vec3 a = lamina(uA, uTA, uv, uLA);
    vec3 b = lamina(uB, uTB, uv - dir * (1. - m) * .01 * (1. - uSuave), uLB);
    col = mix(a, b, m);
    col = mix(col, uCal, frente * (.3 + .3 * cerda) * (1. - uSuave));
  }
  col = mix(col, noche(col), uNoche);
  vec2 d = vUv - .5; d.x *= mix(1., uAsp, .6);
  float vig = smoothstep(.98, .28, length(d));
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
    for (const n of ['uA', 'uB', 'uTA', 'uTB', 'uP', 'uT', 'uDim', 'uNoche', 'uAng', 'uLA', 'uLB', 'uAsp', 'uSem', 'uSuave', 'uFondo', 'uCal'])
      U[n] = gl.getUniformLocation(prog, n);
    gl.uniform1i(U.uA, 0); gl.uniform1i(U.uB, 1);
    gl.uniform3f(U.uFondo, 30 / 255, 25 / 255, 23 / 255);
    gl.uniform3f(U.uCal, 238 / 255, 232 / 255, 221 / 255);
    gl.uniform1f(U.uSuave, reducido ? 1 : 0);
  } catch (err) { console.warn('WebGL no disponible:', err); gl = null; }
}
if (!gl) { lienzo.hidden = true; $('#respaldo').hidden = false; }

const texturas = new Map();
function pedir(clave, ori = ORI, subirYa = true) {
  const key = clave + '-' + ori;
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

// encuadre: rectángulo de la lámina (en uv) que cubre la pantalla, con zoom z centrado en (fx, fy)
function encuadre(z, fx, fy) {
  const [iw, ih] = TAM[ORI];
  const rs = VW / VH, ri = iw / ih;
  let sx = 1, sy = 1;
  if (rs > ri) sy = ri / rs; else sx = rs / ri;
  sx /= z; sy /= z;
  const cx = clamp(fx, sx / 2, 1 - sx / 2), cy = clamp(fy, sy / 2, 1 - sy / 2);
  return [cx - sx / 2, cy - sy / 2, sx, sy];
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
  const ent = P ? suave(clamp((VH * .9 - (E.top - y)) / (VH * .72))) : 1;
  let A, B, p, kA, kB;
  const kE = kbDe(E, progCap(E, y));
  if (P && P.lamina !== E.lamina) { A = P.lamina; B = E.lamina; p = ent; kA = kbDe(P, progCap(P, y)); kB = kE; }
  else if (P) { A = B = E.lamina; p = 1; const kP = kbDe(P, progCap(P, y)); kA = kB = kP.map((v, j) => lerp(v, kE[j], ent)); }
  else { A = B = E.lamina; p = 1; kA = kB = kE; }
  const v = k => lerp(P ? P[k] : E[k], E[k], ent);
  ratonS[0] += (raton[0] - ratonS[0]) * .05; ratonS[1] += (raton[1] - ratonS[1]) * .05;
  const vida = reducido ? 0 : 1;
  const resp = 1 + .005 * Math.sin(t * .0002) * vida;
  const par = k => [k[0] * resp * (1 + .012 * vida), k[1] + ratonS[0] * .008 * vida / k[0], k[2] + ratonS[1] * .006 * vida / k[0]];
  EST = { cur, E, P, ent, A, B, p, TA: encuadre(...par(kA)), TB: encuadre(...par(kB)), dim: v('dim'), noche: v('noche'),
    nieve: v('nieve'), estrellas: v('estrellas'), alt: lerp(P ? P.alt : E.alt, E.alt, ent), ang: E.ang, y };
  return EST;
}

// ------------------------------------------------------------------------------------------ fondo
const respaldo = $$('#respaldo .rl');
let semilla = 1.7, ultima = '';
function dibujarFondo(t) {
  const S = EST;
  const TA = pedir(S.A), TB = pedir(S.B);
  const clave = S.A + '>' + S.B;
  if (clave !== ultima) { ultima = clave; semilla = (semilla * 7.31 + 3.17) % 97; }
  if (!gl) {
    const [ra, rb] = respaldo;
    const poner = (el, T, z) => {
      if (el.dataset.k !== T.key) { el.style.backgroundImage = `url(laminas/${T.key}.webp)`; el.dataset.k = T.key; }
      el.style.transform = `scale(${z.toFixed(3)})`;
    };
    const k = kbDe(S.E, progCap(S.E, S.y));
    poner(ra, TA, k[0]); poner(rb, TB, k[0]);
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
  gl.uniform1f(U.uAng, S.ang); gl.uniform1f(U.uAsp, VW / VH); gl.uniform1f(U.uSem, semilla);
  gl.uniform1f(U.uLA, aparicion(TA)); gl.uniform1f(U.uLB, aparicion(TB));
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  for (const j of [S.cur + 1, S.cur - 1, S.cur + 2]) {        // subir de antemano la lámina siguiente
    const c = caps[j]; if (!c) continue;
    const T = texturas.get(c.lamina + '-' + ORI);
    if (T && T.cargada && !T.tex) { T.uso = performance.now() - 1; subir(T); break; }
  }
}
function precargar() {
  const i = EST ? EST.cur : 0;
  const orden = [];
  for (let d = 0; d < caps.length; d++) for (const j of [i + d, i - d]) if (caps[j] && !orden.includes(caps[j].lamina)) orden.push(caps[j].lamina);
  let k = 0;
  const sig = () => { if (k >= orden.length) return; const T = pedir(orden[k++], ORI, false); if (T.cargada) sig(); else T.img.addEventListener('load', sig, { once: true }); };
  sig();
}

// ------------------------------------------------------------------------------------------ rótulos y ruta
let PROY = null;
const capaMarcas = $('#marcas');
const trazo = { svg: $('#trazo'), halo: $('#trazo .halo'), vis: $('#trazo .vis'), ocu: $('#trazo .ocu'), cab: $('#trazo .cab'), cabH: $('#trazo .cab-halo') };
const CORTO = { dh1: 'Dhaulagiri I', dh2: 'Dhaulagiri II', dh3: 'Dhaulagiri III', dh4: 'Dhaulagiri IV', dh5: 'Dhaulagiri V',
  dh6: 'Dhaulagiri VI', churen: 'Churen Himal', churen_e: 'Churen Himal Este', putha: 'Putha Hiunchuli', gurja: 'Gurja Himal',
  tukuche: 'Tukuche Peak', nilgiri: 'Nilgiri Norte', tilicho: 'Tilicho', ann1: 'Annapurna I', ann_sur: 'Annapurna Sur',
  gangapurna: 'Gangapurna', ann3: 'Annapurna III', machapuchare: 'Machapuchare' };
const CAMPO_TXT = { CB: 'Campo Base', C1: 'Campo 1', C2: 'Campo 2', C3: 'Campo 3', Cima: 'Cima' };
const GRUPOS = {
  macizo: { lamina: 'poon_hill', cimas: ['dh1', 'dh2', 'dh3', 'dh4', 'dh5', 'dh6', 'gurja', 'tukuche'], destacar: 'dh1', campos: ['C2', 'C3'] },
  valle: { lamina: 'thak_khola', cimas: ['dh1'], ocultas: ['dh1'], destacar: 'dh1' },
  ruta: { lamina: 'ruta', cimas: ['dh1', 'tukuche', 'gurja'], campos: ['CB', 'C1', 'C2', 'C3', 'Cima'], rasgos: true, ruta: true, destacar: 'dh1' },
  campo1: { lamina: 'campo_1', campos: ['C2', 'C3'], rasgos: ['arista'] },
  campo2: { lamina: 'campo_2', cimas: ['ann1', 'nilgiri', 'tilicho', 'gangapurna', 'ann3', 'ann_sur'], destacar: 'ann1' },
  campo3: { lamina: 'campo_3', cimas: ['tukuche'] },
  cumbre: { lamina: 'cumbre', cimas: ['dh2', 'dh3', 'dh4', 'dh5', 'dh6', 'churen', 'putha'], destacar: 'dh2' },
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
      const oculta = !c.vis;
      if (oculta && !(cfg.ocultas || []).includes(id)) return;
      const nombre = CORTO[id] || c.nombre;
      const html = `${nombre}<i>${miles(c.cota)} m${oculta ? ' · tras su arista este' : ''}</i>`;
      const el = crearPin((cfg.destacar === id ? 'destacado ' : '') + (oculta ? 'oculta' : ''), html);
      marcas.push({ el, g, tipo: 'cima', id, c, orden: k });
    });
    for (const id of (cfg.campos || [])) {
      const c = L.campos.find(x => x.id === id); if (!c || !c.vis) continue;
      const el = crearPin('campo', `${CAMPO_TXT[id]}<i>${miles(c.cota)} m</i>`);
      marcas.push({ el, g, tipo: 'campo', id, c });
    }
    if (cfg.rasgos) {
      for (const r of L.rasgos) {
        if (!r.vis || (Array.isArray(cfg.rasgos) && !cfg.rasgos.includes(r.id))) continue;
        marcas.push({ el: crearPin('rasgo', r.nombre), g, tipo: 'rasgo', id: r.id, c: r });
      }
    }
    if (cfg.ruta) {
      const pts = L.ruta;
      const cerca = (u, v) => { let b = 0, bd = 1e9; pts.forEach((p, k) => { const d = (p[0] - u) ** 2 + (p[1] - v) ** 2; if (d < bd) { bd = d; b = k; } }); return b; };
      const ref = id => { const c = L.campos.find(x => x.id === id) || L.rasgos.find(x => x.id === id); return c ? cerca(c.h[0], c.h[1]) : 0; };
      cfg.hitos = [0, ref('cascada'), ref('C1'), ref('C2'), ref('C3'), pts.length - 1];
      for (const m of marcas) if (m.g === g && m.tipo !== 'cima') m.idx = ref(m.id);
    }
  }
  for (const m of marcas) { m.ancho = 0; m.h = 34; }
}
function escalonar(lista) {
  lista.sort((a, b) => a.y - b.y);
  const cajas = [];
  for (const m of lista) {
    const ro = m.el.querySelector('.rotulo');
    if (!m.ancho) { m.ancho = ro.offsetWidth || 110; m.alto = ro.offsetHeight || 28; }
    let h = m.tipo === 'campo' ? 26 : 34;
    const choca = hh => {
      const x0 = m.x - m.ancho / 2 - 4, x1 = m.x + m.ancho / 2 + 4, y1 = m.y - hh - 4, y0 = y1 - m.alto - 4;
      return cajas.some(c => x0 < c[2] && x1 > c[0] && y0 < c[3] && y1 > c[1]);
    };
    while (h < 220 && choca(h)) h += 10;
    const y1 = m.y - h - 4;
    cajas.push([m.x - m.ancho / 2 - 4, y1 - m.alto - 4, m.x + m.ancho / 2 + 4, y1]);
    if (Math.abs(h - m.h) > 1) { m.h = h; m.el.style.setProperty('--h', h + 'px'); }
  }
}
function avance(lista, y, k0 = 0) {        // cuántos pasos de la lista han subido por encima del 80 % de la pantalla
  let R = 0;
  lista.forEach((p, k) => { if (k < k0) return; R += suave(clamp((VH * .8 - (topPaso.get(p) - y)) / (VH * .45))); });
  return R;
}
function rutaHasta(cfg, R) {
  const h = cfg.hitos; if (!h) return 0;
  const k = Math.min(h.length - 2, Math.floor(R)), f = R - k;
  return R >= h.length - 1 ? h[h.length - 1] : lerp(h[k], h[k + 1], f);
}
function dibujarTrazo(L, T, hasta, ori) {
  const pts = L.ruta;
  let dv = '', doc = '', prev = null, cab = null;
  const n = Math.min(pts.length - 1, hasta);
  const P = p => aPantalla(T, ori === 'v' ? p[2] : p[0], p[1]);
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
    if (activo && g === 'macizo') on = m.tipo === 'cima' ? (m.id === 'dh1' ? Rn > .3 : Rn > 1.3 && m.orden <= 1 + (Rn - 1.3) * 12) : Rn > 2.3;
    if (activo && g === 'ruta' && m.tipo !== 'cima') on = (m.idx ?? 0) <= hasta + 1;
    if (activo && g === 'ruta' && m.tipo === 'cima') on = Rr > 4.6;
    m.el.classList.toggle('on', on);
    if (activo) {
      const [x, yy] = aPantalla(S.TB, ORI === 'v' ? m.c.v[0] : m.c.h[0], m.c.h[1]);
      m.el.style.transform = `translate3d(${x.toFixed(1)}px, ${yy.toFixed(1)}px, 0)`;
      if (on && m.tipo !== 'rasgo') { m.x = x; m.y = yy; activos.push(m); }
    }
  }
  if (activos.length > 1) escalonar(activos);
  capaMarcas.style.opacity = pleno;
  if (cfg && cfg.ruta && pleno > 0) { dibujarTrazo(cfg.L, S.TB, hasta, ORI); trazo.svg.style.opacity = pleno; }
  else if (g === 'macizo' && pleno > 0 && Rn > 2.3) { dibujarTrazo(cfg.L, S.TB, cfg.L.ruta.length - 1, ORI); trazo.svg.style.opacity = pleno * clamp(Rn - 2.3); }
  else trazo.svg.style.opacity = 0;
  if (g === 'ruta') actualizarPerfil(Rr);
}

// ------------------------------------------------------------------------------------------ perfil
const perfil = { svg: $('#perfil svg'), dato: $('#perfil-dato'), km: [], z: [], hitosKm: [] };
const PX = km => km / perfil.kmMax * 600, PY = z => 160 - (z - 4500) / (8300 - 4500) * 150;
function construirPerfil() {
  if (!PROY || !perfil.svg) return;
  const pts = PROY.perfil.puntos;
  perfil.km = pts.map(p => p[0]); perfil.z = pts.map(p => p[1]); perfil.kmMax = perfil.km[perfil.km.length - 1];
  let d = '';
  pts.forEach((p, k) => { d += (k ? 'L' : 'M') + PX(p[0]).toFixed(1) + ' ' + PY(p[1]).toFixed(1); });
  $('.linea', perfil.svg).setAttribute('d', d);
  $('.area', perfil.svg).setAttribute('d', d + `L600 170L0 170Z`);
  const cm = PROY.perfil.campos, ct = PROY.perfil.cotas;
  const rasgoKm = (() => { const L = PROY.laminas.ruta; const c = L.rasgos.find(r => r.id === 'cascada'); return c ? cm.C1 * .45 : cm.C1 * .5; })();
  perfil.hitosKm = [cm.CB, rasgoKm, cm.C1, cm.C2, cm.C3, cm.Cima];
  const g = $('.marcas', perfil.svg); g.innerHTML = '';
  for (const id of ['CB', 'C1', 'C2', 'C3', 'Cima']) {
    const x = PX(cm[id]), y = PY(ct[id]);
    const ns = 'http://www.w3.org/2000/svg';
    const l = D.createElementNS(ns, 'line'); l.setAttribute('x1', x); l.setAttribute('x2', x); l.setAttribute('y1', y); l.setAttribute('y2', 168); g.appendChild(l);
    const t = D.createElementNS(ns, 'text'); t.setAttribute('x', Math.min(574, Math.max(2, x - 8))); t.setAttribute('y', y - 8); t.textContent = id; g.appendChild(t);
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
}

// ------------------------------------------------------------------------------------------ letreros: péndulo
// Cada letrero colgado es un péndulo amortiguado; lo empuja la aceleración del scroll (como si el valle se moviera
// bajo él), la caída al aparecer y el dedo o el ratón.
const colgados = $$('.colgado').map(el => {
  const w = el.getBoundingClientRect().width || 300;
  const f = clamp(1.25 - w / 1400, .55, 1.15);           // los pequeños oscilan más deprisa
  return { el, ang: 0, vel: 0, w: 2 * Math.PI * f, z: .16 + Math.random() * .05, visible: false };
});
const visibles = new Set();
const obsColg = new IntersectionObserver(es => {
  for (const e of es) {
    const c = colgados.find(x => x.el === e.target); if (!c) continue;
    if (e.isIntersecting) { visibles.add(c); if (!c.visto && c.el.hasAttribute('data-caida')) { c.visto = true; c.el.classList.add('visto'); c.vel += (Math.random() < .5 ? -1 : 1) * (14 + Math.random() * 10); } }
    else visibles.delete(c);
  }
}, { rootMargin: '0px 0px -8% 0px' });
colgados.forEach(c => obsColg.observe(c.el));
function empujar(c, fuerza) { if (!reducido) c.vel += fuerza; }
for (const c of colgados) {
  c.el.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') empujar(c, (Math.random() < .5 ? -1 : 1) * 9); });
  c.el.addEventListener('pointerdown', () => empujar(c, (Math.random() < .5 ? -1 : 1) * 16));
}
let yAnt = scrollY, vAnt = 0, vScroll = 0;
function pendulos(dt) {
  if (reducido) return;
  const s = dt / 1000;
  const v = (scrollY - yAnt) / Math.max(s, 1e-3); yAnt = scrollY;
  vScroll += (v - vScroll) * clamp(s * 12);
  const acel = (vScroll - vAnt) / Math.max(s, 1e-3); vAnt = vScroll;
  for (const c of visibles) {
    const F = clamp(-acel * .0016, -60, 60);
    const a = -c.w * c.w * c.ang - 2 * c.z * c.w * c.vel + F;
    c.vel += a * s; c.ang += c.vel * s;
    c.ang = clamp(c.ang, -9, 9);
    if (Math.abs(c.ang) < .002 && Math.abs(c.vel) < .002) { c.ang = 0; c.vel = 0; }
    c.el.style.setProperty('--giro', c.ang.toFixed(3) + 'deg');
  }
}

// ------------------------------------------------------------------------------------------ apariciones
const obsVer = new IntersectionObserver(es => {
  for (const e of es) if (e.isIntersecting) { e.target.classList.add('visto'); obsVer.unobserve(e.target); }
}, { rootMargin: '0px 0px -12% 0px' });
$$('.paso, .cronologia li').forEach(el => obsVer.observe(el));

// cifras que cuentan al aparecer
const obsCifras = new IntersectionObserver(es => {
  for (const e of es) {
    if (!e.isIntersecting) continue;
    obsCifras.unobserve(e.target);
    const el = e.target, fin = +el.dataset.cuenta, t0 = performance.now(), dur = reducido ? 0 : 1500;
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

// ------------------------------------------------------------------------------------------ altímetro
const altimetro = $('#altimetro'), campanas = $$('#campanas li'), cotaEl = $('#cota');
const ALT0 = 2300, ALT1 = 8350;
const vertical = () => !matchMedia('(max-width: 760px), (max-aspect-ratio: 4/5)').matches;
function colocarCampanas() {
  for (const li of campanas) {
    const a = +li.dataset.alt;
    li.style.setProperty('--y', ((ALT1 - a) / (ALT1 - ALT0) * 100).toFixed(2) + '%');
    li.style.setProperty('--x', ((a - ALT0) / (ALT1 - ALT0) * 100).toFixed(2) + '%');
  }
}
let altPrev = null;
function actualizarAltimetro() {
  const a = EST.alt;
  cotaEl.style.setProperty('--y', ((ALT1 - a) / (ALT1 - ALT0) * 100).toFixed(2) + '%');
  cotaEl.style.setProperty('--x', ((a - ALT0) / (ALT1 - ALT0) * 100).toFixed(2) + '%');
  const txt = miles(a / 10) === miles(altPrev / 10) ? null : miles(Math.round(a / 10) * 10);
  if (txt) cotaEl.firstChild.textContent = txt;
  for (const li of campanas) {
    const b = +li.dataset.alt;
    const pasada = a >= b - 15;
    if (pasada !== li.classList.contains('pasada')) {
      li.classList.toggle('pasada', pasada);
      if (pasada && altPrev !== null) { li.classList.remove('suena'); void li.offsetWidth; li.classList.add('suena'); }
    }
  }
  altPrev = a;
}

// ------------------------------------------------------------------------------------------ aire: nieve y estrellas
const aire = $('#aire'), ctx = aire.getContext('2d');
let copos = [], chispas = [];
function prepararAire() {
  const dpr = Math.min(devicePixelRatio || 1, 1.5);
  aire.width = Math.round(VW * dpr); aire.height = Math.round(VH * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const n = tactil ? 90 : 170;
  copos = Array.from({ length: n }, () => ({ x: Math.random() * VW, y: Math.random() * VH, r: .6 + Math.random() * 2.1, v: 18 + Math.random() * 46, f: Math.random() * 6.28 }));
  chispas = Array.from({ length: 60 }, () => ({ x: Math.random() * VW, y: Math.random() * VH * .32, r: .5 + Math.random() * 1.2, f: Math.random() * 6.28, w: .6 + Math.random() * 2 }));
}
function dibujarAire(t, dt) {
  const nieve = reducido ? 0 : EST.nieve, est = EST.estrellas;
  ctx.clearRect(0, 0, VW, VH);
  if (nieve < .01 && est < .01) return;
  const s = dt / 1000, viento = 26 + 20 * Math.sin(t * .00031);
  if (nieve > .01) {
    ctx.fillStyle = '#EEE8DD';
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
  ctx.globalAlpha = 1;
}

// ------------------------------------------------------------------------------------------ galería
const LAMINAS = [
  ['poon_hill', 'El macizo desde Poon Hill', '3 210 m · alba', 'La primera luz en la cara sur del Dhaulagiri I, a 38 km, sobre el mar de nubes del Myagdi; a la izquierda, los Dhaulagiri II a VI y el Gurja Himal.'],
  ['thak_khola', 'Thak Khola', '2 550 m · mañana · Larjung', 'Una caravana de mulas cruza el lecho de grava del Kali Gandaki entre casas thakalis; arriba, la cara este del Dhaulagiri.'],
  ['ruta', 'La ruta normal', 'desde 11 500 m al noreste', 'El campo base en el Chhonbardan, la cascada de hielo, el collado noreste y la arista hasta la cima.'],
  ['campo_base', 'Campo Base', '4 700 m · última hora de la tarde', 'La cara norte, 3 400 m de pared sobre el glaciar Chhonbardan, con luz rasante del oeste.'],
  ['campo_1', 'Campo 1', '5 850 m · media mañana', 'El collado noreste y la arista que sube 2 300 m hasta la cima; una cordada sale del campo.'],
  ['campo_2', 'Campo 2', '6 500 m · atardecer', 'La sombra del Dhaulagiri cruza el Kali Gandaki; enfrente, el Annapurna I, el Nilgiri y el Tilicho.'],
  ['campo_3', 'Campo 3', '7 300 m · medianoche', 'La luna sobre el Tukuche Peak y las mesetas del Mustang; luz en las carpas.'],
  ['cumbre', 'Cumbre', '8 167 m · media mañana', 'Desde la arista cimera, los Dhaulagiri II a VI, el Churen Himal y el Putha Hiunchuli.'],
];
const pista = $('#pista-galeria');
if (pista) {
  const rom = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII'];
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
  actualizarAltimetro();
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
    medir(); prepararAire(); colocarCampanas();
    if (o !== ORI) { ORI = o; precargar(); }
    for (const m of marcas) m.ancho = 0;
  }, 120);
}
addEventListener('resize', alCambiarTamano, { passive: true });
addEventListener('orientationchange', alCambiarTamano, { passive: true });
addEventListener('load', medir);
if (D.fonts && D.fonts.ready) D.fonts.ready.then(medir);

fetch('datos/proyecciones.json').then(r => r.json()).then(j => { PROY = j; montarMarcas(); construirPerfil(); })
  .catch(err => console.warn('Sin proyecciones:', err));

medir(); colocarCampanas(); prepararAire();
calcular(performance.now());
precargar();
requestAnimationFrame(marco);
})();
