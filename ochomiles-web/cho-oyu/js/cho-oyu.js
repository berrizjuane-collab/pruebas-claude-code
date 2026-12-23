/* Cho Oyu · la Diosa Turquesa — el motor de la web.
   Las láminas son el fondo, en WebGL, y cada capítulo entra con su transición, ligada al scroll:
     · viento     — un frente de nieve venteada barre la lámina de oeste a este (los capítulos de montaña);
     · grieta     — la lámina se cuartea como la costra de sal y las losas caen (la gente, el paso, la ruta);
     · horizonte  — la cumbre sube con el perfil real del horizonte visto desde la cima: primero asoma el Everest.
   Encima: la firma (el horizonte como barra de avance, que se puede arrastrar), la cota de la cámara, las cimas y
   campos proyectados con su visibilidad real (el Everest va «detrás, oculto» hasta la cumbre), la ruta dibujándose,
   la luz rasante del Campo 2 sobre una placa de sastrugi y las entradas de las piezas (barrido, cuarteo, venas).
   Sin WebGL, dos imágenes que se funden; con «reducir movimiento», fundidos y nada que se mueva solo. */
(() => {
  'use strict';
  const D = document, R = D.documentElement;
  R.classList.add('js');
  const $ = (s, el = D) => el.querySelector(s), $$ = (s, el = D) => [...el.querySelectorAll(s)];
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const suave = t => t * t * (3 - 2 * t);
  const miles = n => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
  const km = d => d >= 10000 ? Math.round(d / 1000) + ' km' : (d / 1000).toFixed(1).replace('.', ',') + ' km';
  const mq = matchMedia('(prefers-reduced-motion: reduce)');
  let reduce = mq.matches;
  if (mq.addEventListener) mq.addEventListener('change', e => { reduce = e.matches; sucio = true; });

  // ------------------------------------------------------------------ datos
  const PRE = window.CHO_DATOS || {};
  let proy = PRE.proyecciones || null, hzDatos = PRE.horizonte || null;
  const cargarJSON = (u, ya) => ya ? Promise.resolve(ya) : fetch(u).then(r => r.ok ? r.json() : null).catch(() => null);

  // ------------------------------------------------------------------ capítulos
  const MODO = { viento: 0, grieta: 1, horizonte: 2, fundido: 3 };
  const VIENTO = { nangpa_la: .28, campo_1: .5, campo_2: .3, campo_3: .22, cumbre: .55 };   // nieve venteada de fondo
  const caps = $$('main > section.cap').map(el => ({
    el, id: el.id, lam: el.dataset.lamina, alt: +el.dataset.alt || 0, nombre: el.dataset.capitulo || '',
    kb: (el.dataset.kb || '1 .5 .5 1 .5 .5').trim().split(/\s+/).map(Number),
    foco: (el.dataset.foco || '0 0 1 1').trim().split(/\s+/).map(Number),
    panV: (el.dataset.panV || el.dataset.foco || '.3 .7').trim().split(/\s+/).map(Number).filter((v, i, a) => a.length === 2 || i === 0 || i === 2),
    trans: el.dataset.trans || 'viento', dim: +(el.dataset.dim || .2), ruta: el.dataset.ruta === '1',
    cab: $('.cab-cap', el), top: 0, alto: 0, sale: -1, obst: $$('.bloques > *, .cab-cap', el)
  }));
  const conRuta = new Set(caps.filter(c => c.ruta).map(c => c.lam));
  let W = innerWidth, H = innerHeight, vert = W / H < .85, docAlto = 1;

  function medir() {
    W = innerWidth; H = innerHeight;
    const v = W / H < .85;
    if (v !== vert) { vert = v; for (const k in pinesDe) for (const p of pinesDe[k]) p.w = 0; }
    const rb = $('.barra').getBoundingClientRect(), rn = nav ? nav.getBoundingClientRect() : { height: 0 };
    mgTop = Math.max(40, rb.bottom + 4); mgBot = Math.max(24, (vert ? .6 : .7) * rn.height);
    for (const c of caps) { const r = c.el.getBoundingClientRect(); c.top = r.top + scrollY; c.alto = r.height; }
    docAlto = Math.max(1, R.scrollHeight - H);
    redimGL(); medirHorizonte(); dibujarPerfil(); sucio = true;
  }

  // qué capítulo manda y cuánto va su transición: empieza cuando su borde asoma al 80 % de la pantalla
  function estado(y) {
    let i = 0;
    for (let k = 1; k < caps.length; k++) if (y >= caps[k].top - .8 * H) i = k;
    return [i, i === 0 ? 1 : clamp((y - (caps[i].top - .8 * H)) / (.7 * H))];
  }
  // avance del Ken Burns de un capítulo: desde que empieza a entrar hasta que el siguiente termina de entrar
  function avanceKB(j, y) {
    const a = j === 0 ? 0 : caps[j].top - .8 * H;
    const b = j + 1 < caps.length ? caps[j + 1].top - .1 * H : docAlto + .2 * H;
    return clamp((y - a) / Math.max(1, b - a));
  }

  // ------------------------------------------------------------------ encuadre dirigido
  // Cada capítulo declara la caja de su lámina que debe verse entera (data-foco «u0 v0 u1 v1», en fracciones de la
  // lámina apaisada): campos, figuras, cimas y ruta. La cámara nunca acerca ni se desplaza tanto que la saque de
  // pantalla, descontando la barra de arriba, el horizonte de abajo y el aire que piden los rótulos. Si la caja no
  // cabe (pantallas muy anchas), la vista se queda dentro de ella. En vertical no hay recortes: la misma lámina
  // apaisada se recorre con un paneo a lo largo del capítulo (data-pan-v «u0 u1»).
  const IA = 16 / 9;
  let mgTop = 64, mgBot = 40;
  const ptr = { x: 0, y: 0, tx: 0, ty: 0, cx: .5, cy: .45, movido: false };
  const SIN_PINES = new Set(['portada', 'laminas', 'colofon']);
  const margenes = c => [mgTop + (c && !SIN_PINES.has(c.id) ? (vert ? 40 : 62) : 0), 8, mgBot, 8];
  function encuadre(z, fx, fy, caja, mg, out) {
    const rs = W / H;
    let sx0 = 1, sy0 = 1;
    if (rs > IA) sy0 = IA / rs; else sx0 = rs / IA;
    const [u0, v0, u1, v1] = caja;
    const fu = Math.max(.35, 1 - (mg[1] + mg[3]) / W), fv = Math.max(.35, 1 - (mg[0] + mg[2]) / H);
    const zmax = Math.min(sx0 * fu / Math.max(u1 - u0, 1e-3), sy0 * fv / Math.max(v1 - v0, 1e-3));
    z = clamp(z, 1, Math.max(1, zmax));
    const sx = sx0 / z, sy = sy0 / z, px = sx / W, py = sy / H;
    const eje = (f, s2, a, b, mA, mB) => {
      const lo = b + mB - s2, hi = a - mA;
      const x = f - s2 / 2;
      return clamp(lo <= hi ? clamp(x, lo, hi) : clamp(x, hi, lo), 0, 1 - s2);
    };
    out[0] = eje(fx, sx, u0, u1, mg[3] * px, mg[1] * px); out[1] = eje(fy, sy, v0, v1, mg[0] * py, mg[2] * py);
    out[2] = sx; out[3] = sy;
    return out;
  }
  function ventana(c, k, out) {
    const kb = c.kb, e = reduce ? 0 : suave(k);
    let z, fx, fy, caja = c.foco;
    if (vert) {
      z = 1; fx = lerp(c.panV[0], c.panV[1], reduce ? .5 : e); fy = (c.foco[1] + c.foco[3]) / 2;
      caja = [fx - .005, c.foco[1], fx + .005, c.foco[3]];
    } else { z = lerp(kb[0], kb[3], e); fx = lerp(kb[1], kb[4], e); fy = lerp(kb[2], kb[5], e); }
    if (!reduce) { fx += ptr.x * .006 / z; fy += ptr.y * .004 / z; }
    return encuadre(z, fx, fy, caja, margenes(c), out);
  }

  // la ruta, campo a campo: la cámara se acerca al campo base, viaja de un campo al siguiente con curva suave
  // mientras el trazo avanza, y al final se abre a la ruta entera
  const rutaInfo = {};
  function infoRuta(lam) {
    if (lam in rutaInfo) return rutaInfo[lam];
    const L = proy && proy.laminas && proy.laminas[lam], pts = L && L.ruta;
    if (!pts || !pts.length) return null;
    const n = pts.length - 1, dentro = pts.map((q, i) => [i / n, q[0], q[1]]).filter(q => q[1] >= 0 && q[1] <= 1 && q[2] >= 0 && q[2] <= 1);
    const claves = [dentro[0]];
    for (const c of L.campos || []) {
      const [u, v] = c.h; if (u < 0 || u > 1 || v < 0 || v > 1) continue;
      let mejor = 0, d0 = 1e9;
      pts.forEach((q, i) => { const d = (q[0] - u) ** 2 + (q[1] - v) ** 2; if (d < d0) { d0 = d; mejor = i; } });
      claves.push([mejor / n, u, v]);
    }
    claves.sort((a, b) => a[0] - b[0]);
    const fin = dentro[dentro.length - 1];
    if (claves[claves.length - 1][0] < fin[0] - .02) claves.push(fin);
    const us = dentro.map(q => q[1]), vs = dentro.map(q => q[2]);
    const caja = [Math.min(...us) - .05, Math.min(...vs) - .06, Math.max(...us) + .05, Math.max(...vs) + .02].map(v => clamp(v));
    return (rutaInfo[lam] = { claves: claves.filter((q, i) => !i || q[0] > claves[i - 1][0] + .01), caja });
  }
  const rF = [0, 0, 1, 1], rT = [0, 0, 1, 1];
  function camaraRuta(c, rp, r) {
    const R = infoRuta(c.lam); if (!R || rp <= 0) return r;
    const K = R.claves, h = clamp(rp / .8);
    let u = K[0][1], v = K[0][2];
    for (let j = 0; j < K.length - 1; j++) if (h <= K[j + 1][0] || j === K.length - 2) {
      const f = suave(clamp((h - K[j][0]) / Math.max(1e-3, K[j + 1][0] - K[j][0])));
      u = lerp(K[j][1], K[j + 1][1], f); v = lerp(K[j][2], K[j + 1][2], f); break;
    }
    const zf = vert ? 1.3 : 1.75;
    // en apaisado los bloques de este capítulo van a la derecha: la cabeza del trazo viaja algo a la izquierda del centro
    const ux = vert ? u : u + .09 / zf;
    encuadre(zf, ux, v, [u - .02, v - .03, u + .02, v + .02], margenes(c), rF);
    encuadre(1, (R.caja[0] + R.caja[2]) / 2, (R.caja[1] + R.caja[3]) / 2, R.caja, margenes(c), rT);
    const ent = reduce ? 1 : suave(clamp(rp / .07)), sal = suave(clamp((rp - .84) / .12));
    for (let k = 0; k < 4; k++) r[k] = lerp(lerp(r[k], rF[k], ent), rT[k], sal);
    return r;
  }

  // ------------------------------------------------------------------ WebGL
  const lienzo = $('#fondo');
  let gl = null, prog = null, U = {}, texNegra = null, texHz = null;
  const VS = 'attribute vec2 aP;varying vec2 vUv;void main(){vUv=vec2(aP.x*.5+.5,.5-aP.y*.5);gl_Position=vec4(aP,0.,1.);}';
  const FS = `precision highp float;
varying vec2 vUv;
uniform sampler2D uA, uB, uHz;
uniform vec4 uRA, uRB;
uniform float uT, uModo, uTiempo, uAsp, uFA, uFB, uViento, uVel;
uniform vec2 uOrigen;
const vec3 ABISMO = vec3(.027,.102,.086);
const vec3 NIEVE = vec3(.863,.937,.898);
const vec3 TURQ = vec3(.435,.863,.776);
const vec3 SAL = vec3(.972,.962,.925);
const vec3 CALIZA = vec3(.843,.871,.651);
float hash(vec2 p){ p = fract(p*vec2(123.34,456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
vec2 hash2(vec2 p){ float n = hash(p); return vec2(n, hash(p+n+17.17)); }
float ruido(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f*f*(3.-2.*f);
  return mix(mix(hash(i), hash(i+vec2(1.,0.)), u.x), mix(hash(i+vec2(0.,1.)), hash(i+vec2(1.,1.)), u.x), u.y); }
float fbm(vec2 p){ float a = .5, s = 0.; for (int i = 0; i < 5; i++){ s += a*ruido(p); p = p*2.03 + vec2(1.7,9.2); a *= .5; } return s; }
vec3 lam(sampler2D t, vec4 r, vec2 p, float f){ return mix(ABISMO, texture2D(t, r.xy + clamp(p,0.,1.)*r.zw).rgb, f); }
// nieve venteada: hilos largos en la dirección del viento, finos a través, que corren
float volada(vec2 p, float v){
  vec2 q = vec2(p.x*uAsp*1.3 - uTiempo*v + (p.y-.5)*.6, p.y*24.);
  return smoothstep(.56, .86, fbm(q + vec2(0., fbm(p*vec2(2.,5.) + uTiempo*.18)*2.4)));
}
void main(){
  vec2 p = vUv; vec3 col; float t = uT;
  float apaga = 1. - smoothstep(.86, 1., t);
  if (uModo < .5) {
    // VIENTO: el frente cruza de oeste a este; delante arrastra la lámina vieja, detrás asienta la nueva
    float n = fbm(vec2(p.y*2.6, 3.1 + uTiempo*.12)), n2 = fbm(vec2(p.y*9., uTiempo*.45));
    float frente = mix(-.55, 1.55, t);
    float d = frente - (p.x + (n-.5)*.46 + (n2-.5)*.09 - (p.y-.5)*.32);
    float m = smoothstep(-.02, .16, d + (fbm(p*vec2(3., 14.) - vec2(uTiempo*.6, 0.)) - .5)*.12);
    float banda = smoothstep(-.07, 0., d) * exp(-max(d,0.)*3.6) * apaga;
    float v = volada(p, 2.2 + uVel*2.5);
    float g = smoothstep(.58, .9, fbm(vec2(p.x*uAsp*4. - uTiempo*3.4, p.y*70. + p.x*6.)));
    float nube = banda*(.08 + .62*v + .45*g);
    vec3 a = lam(uA, uRA, p - vec2(banda*(.05 + .05*v), banda*.006), uFA);
    a *= 1. - .18*smoothstep(-.3, -.02, d)*(1. - m)*apaga;
    vec3 b = lam(uB, uRB, p + vec2((1.-m)*.05, 0.), uFB);
    col = mix(a, b, m);
    col = mix(col, NIEVE, clamp(nube, 0., .9));
    col += TURQ*.08*exp(-abs(d)*30.)*v*apaga;
  } else if (uModo < 1.5) {
    // GRIETA: la costra se agrieta desde un punto (donde estaba el puntero) y las losas caen una a una
    vec2 g = vec2(p.x*uAsp, p.y)*5.2;
    g += (vec2(ruido(g*2.7), ruido(g*2.7 + 7.3)) - .5)*.42;
    vec2 ig = floor(g), fg = fract(g);
    float F1 = 8., F2 = 8.; vec2 c1 = vec2(0.), id1 = vec2(0.);
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
      vec2 b = vec2(float(i), float(j)); vec2 o = hash2(ig + b); vec2 r = b + o - fg; float dd = dot(r, r);
      if (dd < F1) { F2 = F1; F1 = dd; c1 = ig + b + o; id1 = ig + b; } else if (dd < F2) { F2 = dd; }
    }
    F1 = sqrt(F1); F2 = sqrt(F2);
    vec2 O = vec2(uOrigen.x*uAsp, uOrigen.y);
    float dc = length(c1/5.2 - O), hc = hash(id1 + 3.7);
    float frente = t*2.2;
    float dist = length(vec2(p.x*uAsp, p.y) - O);
    float alc = smoothstep(frente, frente - .06, dist);
    float alcC = smoothstep(frente, frente - .12, dc);
    float caida = max(smoothstep(0., .16, frente - (.26 + dc*.85 + hc*.24)), smoothstep(.9, 1., t));
    vec2 off = (hash2(id1 + 9.1) - .5)*.016*alcC*(1. - caida);
    vec3 a = lam(uA, uRA, p + off, uFA)*(1. - .2*alcC*(1. - caida));
    vec3 b = lam(uB, uRB, p, uFB);
    col = mix(a, b, caida);
    float e = F2 - F1, w = .04 + .025*ruido(p*60.);
    float linea = (1. - smoothstep(0., w, e))*alc*apaga, borde = (1. - smoothstep(w, w*3.5, e))*alc*apaga;
    float vivo = 1. - caida;
    col = mix(col, SAL, linea*(.3 + .7*vivo));
    col = mix(col, col*.55, borde*.5*vivo);
    col += TURQ*borde*.22*vivo;
    col += SAL*.6*exp(-abs(dist - frente)*60.)*(1. - smoothstep(0., w*2., e))*apaga;
  } else if (uModo < 2.5) {
    // HORIZONTE: la cumbre sube con la silueta real del horizonte visto desde la cima (el Everest delante)
    float hy = texture2D(uHz, vec2(p.x, .5)).r;
    float sil = mix(1.2, -.45, t) + (hy - .68)*.8*min(1., uAsp/1.7);
    float e = p.y - sil;
    float m = smoothstep(-.003, .006, e);
    float sobre = step(e, 0.);
    vec3 a = lam(uA, uRA, p, uFA)*(1. - .4*exp(e*6.)*sobre*apaga);
    vec3 b = lam(uB, uRB, p + vec2(0., -.03*(1. - t)), uFB);
    col = mix(a, b, m);
    col = mix(col, SAL, exp(-abs(e)*210.)*.85*apaga);
    float halo = exp(e*12.)*sobre*apaga;
    col += (CALIZA*.24 + TURQ*.10)*halo;
  } else {
    col = mix(lam(uA, uRA, p, uFA), lam(uB, uRB, p, uFB), smoothstep(0., 1., t));
  }
  if (uViento > .001) col = mix(col, NIEVE, volada(p + vec2(0., .13), .9 + uVel*1.5)*uViento*.2);
  col += (hash(p*vec2(1931., 1213.) + fract(uTiempo*.37)*31.) - .5)*.026;
  gl_FragColor = vec4(col, 1.);
}`;

  function iniciarGL() {
    try { gl = lienzo.getContext('webgl', { antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance' }); } catch (e) { gl = null; }
    if (!gl) return false;
    const sh = (tipo, src) => { const s = gl.createShader(tipo); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
    try {
      prog = gl.createProgram();
      gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS));
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
    } catch (e) { console.warn('Cho Oyu: sin WebGL', e); gl = null; return false; }
    gl.useProgram(prog);
    const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, 'aP'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    for (const n of ['uA', 'uB', 'uHz', 'uRA', 'uRB', 'uT', 'uModo', 'uTiempo', 'uAsp', 'uFA', 'uFB', 'uViento', 'uVel', 'uOrigen']) U[n] = gl.getUniformLocation(prog, n);
    gl.uniform1i(U.uA, 0); gl.uniform1i(U.uB, 1); gl.uniform1i(U.uHz, 2);
    texNegra = nuevaTex(); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array([7, 26, 22]));
    texHz = nuevaTex(); subirHorizonte();
    lienzo.addEventListener('webglcontextlost', e => { e.preventDefault(); gl = null; R.classList.add('sin-gl'); }, false);
    return true;
  }
  function nuevaTex() {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return t;
  }
  function subirHorizonte() {
    if (!gl || !texHz) return;
    // el perfil, recortado (sin las caídas de la meseta en primer plano) y suavizado, para la silueta de la transición
    const n = 512, a = new Uint8Array(n), y0 = new Float32Array(n), r = 8;
    for (let i = 0; i < n; i++) { const y = hzPts.length ? hzY(i / (n - 1) * 1200) : 150; y0[i] = y < 150 ? y : 150 + (y - 150) * .3; }
    for (let i = 0; i < n; i++) {
      let s = 0, w = 0;
      for (let q = -r; q <= r; q++) { const k = Math.exp(-q * q / (r * r * .5)); s += y0[clamp(i + q, 0, n - 1)] * k; w += k; }
      a[i] = clamp(s / w / 210) * 255;
    }
    gl.bindTexture(gl.TEXTURE_2D, texHz); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, n, 1, 0, gl.LUMINANCE, gl.UNSIGNED_BYTE, a);
  }
  function redimGL() {
    if (!gl) return;
    let dpr = Math.min(devicePixelRatio || 1, 1.75);
    const max = 3.4e6; if (W * H * dpr * dpr > max) dpr = Math.sqrt(max / (W * H));
    const w = Math.round(W * dpr), h = Math.round(H * dpr);
    if (lienzo.width !== w || lienzo.height !== h) { lienzo.width = w; lienzo.height = h; }
    gl.viewport(0, 0, w, h);
  }

  // texturas: se piden la del capítulo, sus vecinas y, luego, todas; se suben de una en una por fotograma
  const texs = {}, cola = [];
  function textura(lam) {
    const k = lam + '-h';
    let e = texs[k];
    if (!e) {
      e = texs[k] = { k, img: new Image(), tex: null, listo: false, t0: 0 };
      e.img.decoding = 'async';
      const ok = () => { if (!e.cargado) { e.cargado = true; cola.push(e); } };
      e.img.onload = () => (e.img.decode ? e.img.decode().then(ok, ok) : ok());
      e.img.src = `laminas/${k}.webp`;
    }
    return e;
  }
  function subirCola(ahora) {
    if (!cola.length) return;
    const e = cola.shift();
    if (gl) {
      e.tex = nuevaTex(); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, e.img);
    }
    e.listo = true; e.t0 = ahora; sucio = true;
  }
  const fundidoTex = (e, ahora) => e.listo ? (reduce ? 1 : clamp((ahora - e.t0) / 700)) : 0;
  function precargar(i) {
    for (const j of [i, i + 1, i - 1, i + 2]) if (caps[j]) textura(caps[j].lam);
  }
  let todasPedidas = false;
  function pedirTodas() {
    if (todasPedidas) return; todasPedidas = true;
    const laminas = [...new Set(caps.map(c => c.lam))];
    let n = 0; const sig = () => { if (n < laminas.length) { textura(laminas[n++]); setTimeout(sig, 900); } };
    setTimeout(() => (window.requestIdleCallback ? requestIdleCallback(sig) : sig()), 1500);
  }

  // sin WebGL: dos imágenes colocadas igual que la ventana, que se funden
  const rl = $$('#respaldo .rl');
  function colocarImg(img, lam, r, op) {
    const src = `laminas/${lam}-h.webp`;
    if (img.dataset.src !== src) { img.src = src; img.dataset.src = src; }
    const w = W / r[2], h = H / r[3];
    img.style.width = w + 'px'; img.style.height = h + 'px';
    img.style.transform = `translate(${-r[0] * w}px, ${-r[1] * h}px)`;
    img.style.opacity = op;
  }

  // ------------------------------------------------------------------ marcas proyectadas
  const capaMarcas = $('#marcas'), pinesDe = {};
  function pines(lam) {
    if (pinesDe[lam]) return pinesDe[lam];
    const L = proy && proy.laminas && proy.laminas[lam]; if (!L) return null;
    const lista = [];
    const pon = (tipo, o, html) => {
      const el = D.createElement('div');
      el.className = `pin ${tipo}${o.vis ? '' : ' oculto'}`;
      el.innerHTML = `<span class="rot">${html}</span><span class="asta"></span><span class="pt"></span>`;
      capaMarcas.append(el);
      lista.push({ el, asta: el.children[1], rot: el.children[0], o, on: false, w: 0, h: 0, alza: -1 });
    };
    for (const c of L.cimas) if (c.vis || c.id === 'everest')
      pon('cima', c, `<b>${c.nombre}</b>${c.vis ? miles(c.cota) + ' m' : '<i>detrás, oculto</i>'} · ${km(c.d)}`);
    for (const c of L.campos || []) if (c.vis && c.id !== 'Cima')
      pon('campo', c, `<b>${c.id === 'CBA' ? 'Campo base' : c.id}</b>${miles(c.cota)} m`);
    if (conRuta.has(lam)) for (const r of L.rasgos || []) if (r.vis) pon('rasgo', r, `<b>${r.nombre}</b>`);
    return (pinesDe[lam] = lista);
  }
  let lamPines = null;
  // obstáculos de los rótulos: los bloques del capítulo y su título mientras se ven
  function obstaculos(c) {
    const o = [];
    for (const el of c.obst) {
      const r = el.getBoundingClientRect();
      if (r.bottom < 0 || r.top > H || r.width < 2) continue;
      if (el.classList.contains('cab-cap') && c.sale > .6) continue;
      o.push([r.left - 6, r.top - 6, r.right + 6, r.bottom + 6]);
    }
    return o;
  }
  // los rótulos buscan hueco: colgados encima de su punto, más arriba si chocan, y si no caben, debajo; nunca se salen
  // de pantalla ni pisan la barra, el horizonte, los bloques u otros rótulos
  function colocarPines(c, r, visible, solo) {
    const lam = c.lam;
    if (lamPines && lamPines !== lam) for (const p of pinesDe[lamPines] || []) if (p.on) { p.on = false; p.el.classList.remove('on'); }
    lamPines = lam;
    const lista = pines(lam); if (!lista) return;
    const cajas = visible ? obstaculos(c) : [], top = mgTop + 4, bot = H - mgBot - 4;
    const orden = lista.map(p => ({ p, x: (p.o.h[0] - r[0]) / r[2] * W, y: (p.o.h[1] - r[1]) / r[3] * H })).sort((a, b) => b.y - a.y);
    const libre = (x0, y0, x1, y1) => x0 >= 6 && x1 <= W - 6 && y0 >= top && y1 <= bot && !cajas.some(k => x0 < k[2] && x1 > k[0] && y0 < k[3] && y1 > k[1]);
    for (const { p, x, y } of orden) {
      let on = visible && (!solo || p.o.id === solo) && x > 32 && x < W - 32 && y > top && y < bot;   // un punto en el borde no arrastra su rótulo
      let sitio = null;
      if (on) {
        if (!p.w) { p.w = p.rot.offsetWidth; p.h = p.rot.offsetHeight; }
        const dx = clamp(x, 8 + p.w / 2, W - 8 - p.w / 2) - x;
        const tapado = cajas.some(k => x - 5 < k[2] && x + 5 > k[0] && y - 5 < k[3] && y + 5 > k[1]);
        for (const abajo of [false, true]) {
          for (let n = 0; n < 4 && !sitio && !tapado; n++) {
            const alza = 18 + n * (p.h + 6), x0 = x + dx - p.w / 2, x1 = x + dx + p.w / 2;
            const y0 = abajo ? y + alza : y - alza - p.h, y1 = y0 + p.h;
            if (libre(x0, y0, x1, y1)) sitio = { abajo, alza, dx, caja: [x0 - 4, y0 - 3, x1 + 4, y1 + 3] };
          }
          if (sitio) break;
        }
        if (!sitio) on = false;
      }
      if (on !== p.on) { p.on = on; p.el.classList.toggle('on', on); }
      if (!on) continue;
      cajas.push(sitio.caja);
      if (sitio.abajo !== p.abajo) { p.abajo = sitio.abajo; p.el.classList.toggle('abajo', sitio.abajo); }
      if (sitio.alza !== p.alza) { p.alza = sitio.alza; p.asta.style.height = sitio.alza + 'px'; }
      if (sitio.dx !== p.dx) { p.dx = sitio.dx; p.rot.style.transform = sitio.dx ? `translateX(${sitio.dx.toFixed(0)}px)` : ''; }
      p.el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, ${sitio.abajo ? '-4.5px' : '-100%'})`;
    }
  }

  // ------------------------------------------------------------------ la ruta, dibujándose
  const trazo = $('#trazo');
  const [tHalo, tOcu, tVis] = $$('path', trazo), tCabH = $('.cab-halo', trazo), tCab = $('.cab', trazo);
  let rutaOp = -1;
  function dibujarRuta(lam, r, prog, op) {
    const pts = proy && proy.laminas && proy.laminas[lam] && proy.laminas[lam].ruta;
    op = pts && pts.length ? op : 0;
    if (op !== rutaOp) { trazo.style.opacity = op; rutaOp = op; }
    if (!op) return;
    if (trazo.getAttribute('width') != W || trazo.getAttribute('height') != H) {
      trazo.setAttribute('width', W); trazo.setAttribute('height', H); trazo.setAttribute('viewBox', `0 0 ${W} ${H}`);
    }
    const ui = 0, n = pts.length, fin = clamp(prog) * (n - 1), k = Math.floor(fin), f = fin - k;
    const P = i => [(pts[i][ui] - r[0]) / r[2] * W, (pts[i][1] - r[1]) / r[3] * H];
    let dv = '', doc = '', ultV = -2, ultO = -2, px = 0, py = 0;
    for (let i = 1; i <= Math.min(k + 1, n - 1); i++) {
      const a = P(i - 1); let b = P(i);
      if (i === k + 1) b = [lerp(a[0], b[0], f), lerp(a[1], b[1], f)];
      const vis = pts[i - 1][3] && pts[i][3];
      const seg = `${b[0].toFixed(1)},${b[1].toFixed(1)}`;
      if (vis) { dv += (ultV === i - 1 ? ' L' : ` M${a[0].toFixed(1)},${a[1].toFixed(1)} L`) + seg; ultV = i; }
      else { doc += (ultO === i - 1 ? ' L' : ` M${a[0].toFixed(1)},${a[1].toFixed(1)} L`) + seg; ultO = i; }
      px = b[0]; py = b[1];
    }
    tVis.setAttribute('d', dv); tHalo.setAttribute('d', dv); tOcu.setAttribute('d', doc);
    const cab = fin > .01;
    for (const c of [tCab, tCabH]) { c.setAttribute('cx', px.toFixed(1)); c.setAttribute('cy', py.toFixed(1)); c.style.opacity = cab ? 1 : 0; }
  }

  // ------------------------------------------------------------------ perfil de la ruta
  const perfil = $('#perfil'), pfSvg = perfil && $('svg', perfil), pfDato = $('#perfil-dato');
  let pfEsc = null, pfUltimo = -1;
  function dibujarPerfil() {
    if (!pfSvg || !proy || !proy.perfil) return;
    const w = pfSvg.clientWidth || 600, h = pfSvg.clientHeight || 150;
    pfSvg.setAttribute('viewBox', `0 0 ${w} ${h}`);
    const P = proy.perfil, kmMax = P.campos.Cima || 8.071, m0 = 5550, m1 = 8300;
    const X = k => 8 + k / kmMax * (w - 16), Y = m => h - 18 - (m - m0) / (m1 - m0) * (h - 40);
    pfEsc = { X, Y, kmMax };
    const linea = P.puntos.map(([k, m], i) => `${i ? 'L' : 'M'}${X(k).toFixed(1)},${Y(m).toFixed(1)}`).join('');
    $('.pf-linea', pfSvg).setAttribute('d', linea);
    $('.pf-area', pfSvg).setAttribute('d', `${linea}L${X(kmMax)},${h - 18}L${X(0)},${h - 18}Z`);
    const g = $('.pf-campos', pfSvg); g.innerHTML = '';
    // los rótulos de los campos buscan hueco: arriba o abajo, a un lado o al otro, sin pisarse entre ellos ni salirse
    // (en pantalla angosta el C1 y el C2 quedan muy juntos)
    const ns = 'http://www.w3.org/2000/svg', puestos = [];
    const choca = (a, b) => a[0] < b[2] + 3 && a[2] > b[0] - 3 && a[1] < b[3] + 2 && a[3] > b[1] - 2;
    const orden = Object.entries(P.campos).sort((a, b) => (b[0] === 'Cima') - (a[0] === 'Cima'));   // la cima, primero
    for (const [id, k] of orden) {
      const m = P.cotas[id], x = X(k), y = Y(m);
      g.insertAdjacentHTML('beforeend', `<line x1="${x}" y1="${y}" x2="${x}" y2="${h - 18}"/><circle cx="${x}" cy="${y}" r="3"/>`);
      const t = D.createElementNS(ns, 'text'); t.textContent = `${id === 'Cima' ? 'cima' : id} · ${miles(m)}`; g.appendChild(t);
      const tw = t.getBBox().width || t.textContent.length * 6.8, th = 11;   // sin pintar aún, se estima
      // el perfil sube hacia la derecha: arriba a la izquierda y abajo a la derecha del punto no se cruza con la línea
      const cand = [[x - 7, y - 9, 'end'], [x + 7, y + 17, 'start'], [x - 7, y - 24, 'end'], [x + 7, y + 32, 'start'],
        [x + 7, y - 9, 'start'], [x - 7, y + 17, 'end'], [x + 7, y - 24, 'start'], [x - 7, y + 32, 'end']];
      // la primera que quepa sin pisar a nadie; si ninguna, la que menos pise sin salirse
      let elegido = null, caja = null, menos = 1e9;
      for (const c of cand) {
        const x0 = c[2] === 'start' ? c[0] : c[0] - tw, b = [x0, c[1] - th, x0 + tw, c[1] + 2];
        if (b[0] < 0 || b[2] > w || b[1] < 0 || b[3] > h - 18) continue;
        const pisa = puestos.reduce((sum, q) => sum + (choca(b, q) ? Math.max(0, Math.min(b[2], q[2]) - Math.max(b[0], q[0])) * Math.max(0, Math.min(b[3], q[3]) - Math.max(b[1], q[1])) + 1 : 0), 0);
        if (pisa < menos) { menos = pisa; elegido = c; caja = b; if (!pisa) break; }
      }
      if (!elegido) { elegido = [x - 7, y - 9, 'end']; caja = [x - 7 - tw, y - 20, x - 7, y - 7]; }
      puestos.push(caja);
      t.setAttribute('x', elegido[0]); t.setAttribute('y', elegido[1]); t.setAttribute('text-anchor', elegido[2]);
    }
    pfUltimo = -1;
  }
  function altDeKm(k) {
    const pts = proy.perfil.puntos;
    let j = 1; while (j < pts.length - 1 && pts[j][0] < k) j++;
    const a = pts[j - 1], b = pts[j];
    return lerp(a[1], b[1], clamp((k - a[0]) / Math.max(1e-6, b[0] - a[0])));
  }
  function moverPerfil(prog) {
    if (!pfEsc) return;
    const k = clamp(prog) * pfEsc.kmMax;
    if (Math.abs(k - pfUltimo) < .004) return; pfUltimo = k;
    const pts = proy.perfil.puntos;
    let j = 1; while (j < pts.length - 1 && pts[j][0] < k) j++;
    const a = pts[j - 1], b = pts[j], f = clamp((k - a[0]) / Math.max(1e-6, b[0] - a[0]));
    const m = lerp(a[1], b[1], f);
    const c = $('.pf-punto', pfSvg); c.setAttribute('cx', pfEsc.X(k)); c.setAttribute('cy', pfEsc.Y(m));
    if (pfDato) pfDato.textContent = `km ${k.toFixed(1).replace('.', ',')} · ${miles(m)} m · 8,1 km de ruta, 2 530 m de desnivel`;
  }

  // ------------------------------------------------------------------ la firma: el horizonte
  const nav = $('#horizonte'), hzSvg = nav && $('svg', nav), hzLinea = $('#hz-linea'), hzTierra = $('#hz-tierra'), hzAndado = $('#hz-andado');
  const hzPunto = $('#hz-punto'), hzMarcas = $('#hz-marcas'), hzEverest = $('#hz-everest');
  const TICK = { portada: 6, tingri: 40, nangpa: 133, cba: 226, c1: 320, c2: 413, c3: 506, cumbre: 600, ruta: 790, laminas: 985, colofon: 1150 };
  const ROMANO = { tingri: 'I', nangpa: 'II', cba: 'III', c1: 'IV', c2: 'V', c3: 'VI', cumbre: 'VII', ruta: 'VIII' };
  let hzPts = [], hzRect = null, navRect = null, hzX = -1;
  function prepararHorizonte() {
    if (!hzDatos || !hzDatos.d) return;
    hzPts = []; const re = /[ML]\s*(-?[\d.]+)[ ,](-?[\d.]+)/g; let m;
    while ((m = re.exec(hzDatos.d))) hzPts.push([+m[1], +m[2]]);
    hzLinea.setAttribute('d', hzDatos.d);
    hzTierra.setAttribute('d', `${hzDatos.d} L1200,210 L0,210 Z`);
    hzMarcas.innerHTML = '';
    for (const c of caps) if (ROMANO[c.id]) {
      const a = D.createElement('a'); a.href = '#' + c.id; a.textContent = ROMANO[c.id];
      a.style.left = (TICK[c.id] / 12) + '%'; a.title = c.nombre; a.dataset.id = c.id; hzMarcas.append(a);
    }
    subirHorizonte(); medirHorizonte(); hzX = -1;
  }
  function hzY(x) {
    if (!hzPts.length) return 120;
    const paso = hzPts[1][0] - hzPts[0][0] || 2, i = clamp(Math.floor(x / paso), 0, hzPts.length - 2), f = clamp((x - hzPts[i][0]) / paso);
    return lerp(hzPts[i][1], hzPts[i + 1][1], f);
  }
  function medirHorizonte() { if (hzSvg) { hzRect = hzSvg.getBoundingClientRect(); navRect = nav.getBoundingClientRect(); hzX = -1; } }
  const anclas = () => caps.map((c, i) => [i === 0 ? 0 : c.top - .45 * H, TICK[c.id] ?? 0]);
  function xDeY(y) {
    const A = anclas();
    for (let i = 0; i < A.length - 1; i++) if (y < A[i + 1][0]) return lerp(A[i][1], A[i + 1][1], clamp((y - A[i][0]) / Math.max(1, A[i + 1][0] - A[i][0])));
    const u = A[A.length - 1]; return lerp(u[1], 1200, clamp((y - u[0]) / Math.max(1, docAlto - u[0])));
  }
  function yDeX(x) {
    const A = anclas();
    for (let i = 0; i < A.length - 1; i++) if (x < A[i + 1][1]) return lerp(A[i][0], A[i + 1][0], clamp((x - A[i][1]) / Math.max(1, A[i + 1][1] - A[i][1])));
    const u = A[A.length - 1]; return lerp(u[0], docAlto, clamp((x - u[1]) / (1200 - u[1])));
  }
  let capHz = '';
  function moverHorizonte(y, idCap) {
    if (!hzPts.length || !hzRect) return;
    const x = clamp(xDeY(y), 0, 1200);
    if (Math.abs(x - hzX) < .15) return; hzX = x;
    const yy = hzY(x), sx = hzRect.width / 1200, sy = hzRect.height / 210;
    hzPunto.style.setProperty('--hx', (hzRect.left - navRect.left + x * sx).toFixed(1) + 'px');
    hzPunto.style.setProperty('--hy', (hzRect.top + yy * sy - navRect.bottom).toFixed(1) + 'px');
    let d = 'M0,' + hzPts[0][1];
    for (const p of hzPts) { if (p[0] > x) break; d += 'L' + p[0] + ',' + p[1]; }
    hzAndado.setAttribute('d', d + 'L' + x.toFixed(1) + ',' + yy.toFixed(1));
    hzEverest.style.left = (hzRect.left - navRect.left + 600.1 * sx) + 'px';
    hzEverest.classList.toggle('on', x >= 596);
    if (idCap !== capHz) { capHz = idCap; for (const a of hzMarcas.children) a.classList.toggle('on', a.dataset.id === idCap); }
  }
  // arrastrar el punto por el horizonte recorre el relato
  if (nav) {
    let arr = false;
    const ir = e => { if (!hzRect) return; const x = clamp((e.clientX - hzRect.left) / hzRect.width * 1200, 0, 1200); scrollTo(0, yDeX(x)); };
    nav.addEventListener('pointerdown', e => { if (e.target.closest('a')) return; arr = true; nav.setPointerCapture(e.pointerId); ir(e); e.preventDefault(); });
    nav.addEventListener('pointermove', e => { if (arr) ir(e); });
    const fin = () => { arr = false; };
    nav.addEventListener('pointerup', fin); nav.addEventListener('pointercancel', fin);
  }

  // ------------------------------------------------------------------ barra: capítulo y cota
  const barraCap = $('#barra-cap'), cotaNum = $('#cota-num'), velo = $('#velo');
  let cotaUlt = -1, capUlt = '', dimUlt = -1;

  // ------------------------------------------------------------------ piezas: entradas y brillos
  const vistas = new IntersectionObserver(es => {
    for (const e of es) if (e.isIntersecting) {
      const el = e.target; vistas.unobserve(el);
      el.classList.add('vista');
      if (el.dataset.anim === 'cuarteo' && !reduce) cuartear(el);
    }
  }, { rootMargin: '0px 0px -12% 0px', threshold: .12 });
  $$('.aparece').forEach(el => vistas.observe(el));

  const NS = 'http://www.w3.org/2000/svg';
  function cuartear(el) {
    const w = el.offsetWidth, h = el.offsetHeight; if (!w || !h) return;
    const svg = D.createElementNS(NS, 'svg'); svg.setAttribute('class', 'grietas-svg'); svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
    svg.setAttribute('aria-hidden', 'true');
    let s = (w * 31 + h * 17) % 9973; const az = () => (s = (s * 16807) % 2147483647) / 2147483647;
    const ox = w * (.3 + .4 * az()), oy = h * (.32 + .36 * az()), n = 5 + Math.floor(az() * 3), lado = Math.min(w, h);
    const ramas = [];
    const rama = (x, y, ang, largo, nivel) => {
      const p = [[x, y]]; const pasos = 5 + Math.floor(az() * 3);
      for (let k = 0; k < pasos; k++) {
        ang += (az() - .5) * .7; const l = largo / pasos * (.6 + .8 * az());
        x += Math.cos(ang) * l; y += Math.sin(ang) * l; p.push([x, y]);
        if (nivel < 1 && k === 2 && az() < .55) rama(x, y, ang + (az() < .5 ? -1 : 1) * (.5 + .5 * az()), largo * .45, nivel + 1);
      }
      ramas.push({ d: 'M' + p.map(q => q[0].toFixed(1) + ',' + q[1].toFixed(1)).join('L'), nivel });
    };
    for (let k = 0; k < n; k++) rama(ox, oy, k / n * Math.PI * 2 + az() * .6, lado * (.38 + .3 * az()), 0);
    for (const r of ramas) for (const cl of ['g-sombra', 'g-luz']) {
      const p = D.createElementNS(NS, 'path'); p.setAttribute('d', r.d); p.setAttribute('class', cl + (r.nivel ? ' g-fina' : ''));
      svg.append(p);
    }
    el.append(svg);
    $$('path', svg).forEach((p, k) => {
      const L = p.getTotalLength(); p.style.strokeDasharray = L; p.style.strokeDashoffset = L;
      p.animate([{ strokeDashoffset: L }, { strokeDashoffset: 0 }], { duration: 520, delay: (k >> 1) * 35 + (p.classList.contains('g-fina') ? 260 : 0), easing: 'cubic-bezier(.2,.8,.3,1)', fill: 'forwards' });
    });
    svg.animate([{ opacity: 1 }, { opacity: 1, offset: .55 }, { opacity: .32 }], { duration: 1700, easing: 'ease-out', fill: 'forwards' });
  }

  // la turquesa: el brillo sigue al puntero y la pieza se inclina como una gema
  $$('.pieza[data-anim="venas"]').forEach(el => {
    const bg = getComputedStyle(el).backgroundImage;
    if (bg && bg !== 'none') el.style.setProperty('--mascara', bg);
    el.addEventListener('pointermove', e => {
      const r = el.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
      el.style.setProperty('--mx', (x * 100).toFixed(1) + '%'); el.style.setProperty('--my', (y * 100).toFixed(1) + '%');
      if (!reduce && el.classList.contains('vista') && e.pointerType !== 'touch')
        el.style.transform = `perspective(900px) rotateX(${((.5 - y) * 5).toFixed(2)}deg) rotateY(${((x - .5) * 6).toFixed(2)}deg)`;
    });
    el.addEventListener('pointerenter', () => { el.style.transition = 'transform .18s ease-out'; });
    el.addEventListener('pointerleave', () => { el.style.transition = 'transform .7s var(--mov-suave)'; el.style.transform = ''; });
  });

  // ------------------------------------------------------------------ V · la luz rasante del alba sobre la placa
  const rasante = $('.luz-rasante');
  const luzRasante = (() => {
    if (!rasante) return null;
    const cv = $('canvas', rasante), ctx = cv.getContext('2d');
    const dato = D.createElement('p'); dato.className = 'pz-k sol'; dato.setAttribute('aria-hidden', 'true'); $('.pz', rasante).append(dato);
    let AW = 0, AH = 0, alt = null, nx, ny, nz, ao, img = null, ult = [-9, -9], visible = false;
    const RELIEVE = 16, PASOS = [1.5, 3, 5, 8, 12, 17, 23, 30, 39, 50, 64];
    const io = new IntersectionObserver(es => { visible = es[0].isIntersecting; }, { rootMargin: '200px' }); io.observe(rasante);
    const im = new Image();
    im.onload = () => {
      AW = im.naturalWidth; AH = im.naturalHeight; cv.width = AW; cv.height = AH;
      const o = D.createElement('canvas'); o.width = AW; o.height = AH; const oc = o.getContext('2d'); oc.drawImage(im, 0, 0);
      const px = oc.getImageData(0, 0, AW, AH).data, n = AW * AH;
      alt = new Float32Array(n); nx = new Float32Array(n); ny = new Float32Array(n); nz = new Float32Array(n); ao = new Float32Array(n);
      for (let i = 0; i < n; i++) alt[i] = px[i * 4] / 255 * RELIEVE;
      for (let y = 0; y < AH; y++) for (let x = 0; x < AW; x++) {
        const i = y * AW + x, xl = x ? i - 1 : i, xr = x < AW - 1 ? i + 1 : i, yu = y ? i - AW : i, yd = y < AH - 1 ? i + AW : i;
        const gx = (alt[xr] - alt[xl]) / 2, gy = (alt[yd] - alt[yu]) / 2, l = Math.hypot(gx, gy, 1);
        nx[i] = -gx / l; ny[i] = -gy / l; nz[i] = 1 / l;
      }
      // oclusión: cuánto más hondo está cada punto que su entorno (caja 9 × 9, dos pasadas)
      const tmp = new Float32Array(n), r = 4, kk = 2 * r + 1;
      for (let y = 0; y < AH; y++) for (let x = 0; x < AW; x++) {
        let s = 0; for (let q = -r; q <= r; q++) s += alt[y * AW + clamp(x + q, 0, AW - 1)]; tmp[y * AW + x] = s / kk;
      }
      for (let y = 0; y < AH; y++) for (let x = 0; x < AW; x++) {
        let s = 0; for (let q = -r; q <= r; q++) s += tmp[clamp(y + q, 0, AH - 1) * AW + x];
        ao[y * AW + x] = clamp((s / kk - alt[y * AW + x]) / 4);
      }
      img = ctx.createImageData(AW, AH); ult = [-9, -9];
    };
    im.src = 'plantillas/sastrugi_meseta_altura.png';
    return function (prog) {
      if (!alt || !visible) return;
      const p = reduce ? .5 : clamp(prog);
      const az = (48 + 96 * p) * Math.PI / 180, el = (2.5 + 21 * p) * Math.PI / 180;
      if (Math.abs(az - ult[0]) < .004 && Math.abs(el - ult[1]) < .002) return; ult = [az, el];
      const sa = Math.sin(az), ca = Math.cos(az), ce = Math.cos(el), te = Math.tan(el);
      const Lx = sa * ce, Ly = -ca * ce, Lz = Math.sin(el), dx = sa, dy = -ca;
      const q = clamp((el * 180 / Math.PI - 2.5) / 21);
      const sol = [255, lerp(160, 232, q), lerp(122, 205, q)], cielo = [lerp(52, 96, q), lerp(92, 150, q), lerp(138, 182, q)];
      const d = img.data;
      for (let y = 0; y < AH; y++) for (let x = 0; x < AW; x++) {
        const i = y * AW + x, h0 = alt[i];
        let oc = 0;
        for (let k = 0; k < PASOS.length; k++) {
          const s = PASOS[k], xs = Math.round(x + dx * s), ys = Math.round(y + dy * s);
          if (xs < 0 || ys < 0 || xs >= AW || ys >= AH) break;
          const e = alt[ys * AW + xs] - h0 - te * s; if (e > oc) oc = e;
        }
        const som = 1 - clamp(oc / 1.4), lam = Math.max(0, nx[i] * Lx + ny[i] * Ly + nz[i] * Lz) * som * 1.7;
        const amb = (.58 + .42 * nz[i]) * (1 - .55 * ao[i]);
        const j = i * 4;
        d[j] = Math.min(255, cielo[0] * amb + sol[0] * lam); d[j + 1] = Math.min(255, cielo[1] * amb + sol[1] * lam);
        d[j + 2] = Math.min(255, cielo[2] * amb + sol[2] * lam); d[j + 3] = 255;
      }
      ctx.putImageData(img, 0, 0);
      dato.textContent = `sol ${(el * 180 / Math.PI).toFixed(0)}° · acimut ${(az * 180 / Math.PI).toFixed(0)}°`;
    };
  })();

  // ------------------------------------------------------------------ visor de las láminas
  const visor = $('#visor');
  if (visor) {
    const vi = $('#visor-img'), vt = $('#visor-txt');
    $$('#galeria button').forEach(b => b.addEventListener('click', () => {
      vi.src = `laminas/${b.dataset.l}-h.webp`; vi.alt = b.textContent.trim(); vt.textContent = b.textContent.trim();
      if (visor.showModal) visor.showModal(); else visor.setAttribute('open', '');
    }));
    $('#visor-cerrar').addEventListener('click', () => visor.close());
    visor.addEventListener('click', e => { if (e.target === visor) visor.close(); });
  }

  // ------------------------------------------------------------------ puntero
  addEventListener('pointermove', e => {
    ptr.tx = e.clientX / W * 2 - 1; ptr.ty = e.clientY / H * 2 - 1; ptr.cx = e.clientX / W; ptr.cy = e.clientY / H; ptr.movido = true;
  }, { passive: true });

  // ------------------------------------------------------------------ el fotograma
  let sucio = true, ys = scrollY, yAnt = scrollY, vel = 0, tAnt = 0, intro = reduce ? 1 : 0, introT0 = 0;
  let transIdx = -1, origen = [.5, .45], rpCab = 0;
  const rA = [0, 0, 1, 1], rB = [0, 0, 1, 1];

  function fotograma(ahora) {
    requestAnimationFrame(fotograma);
    const dt = Math.min(.05, (ahora - tAnt) / 1000 || .016); tAnt = ahora;
    const y = scrollY;
    ys = reduce ? y : ys + (y - ys) * (1 - Math.exp(-dt * 11));
    if (Math.abs(y - ys) < .25) ys = y;
    vel = lerp(vel, clamp(Math.abs(y - yAnt) / (H * .03)), .08); yAnt = y;
    const pxA = ptr.x, pyA = ptr.y;
    ptr.x = lerp(ptr.x, ptr.tx, 1 - Math.exp(-dt * 3)); ptr.y = lerp(ptr.y, ptr.ty, 1 - Math.exp(-dt * 3));
    const mov = Math.abs(ptr.x - pxA) + Math.abs(ptr.y - pyA) > 1e-4;
    subirCola(ahora);

    let [i, t] = estado(ys);
    precargar(i);
    const B = caps[i], A = caps[Math.max(0, i - 1)];
    if (i !== transIdx) {
      transIdx = i;
      origen = ptr.movido ? [clamp(ptr.cx, .15, .85), clamp(ptr.cy, .2, .8)] : [.36 + .28 * Math.random(), .34 + .2 * Math.random()];
    }
    let modo = A.lam === B.lam || reduce ? MODO.fundido : (MODO[B.trans] ?? 0);
    const eB = textura(B.lam), eA = textura(A.lam);
    let fA = fundidoTex(eA, ahora), fB = fundidoTex(eB, ahora);
    ventana(A, avanceKB(Math.max(0, i - 1), ys), rA); ventana(B, avanceKB(i, ys), rB);
    // la ruta manda la cámara de su capítulo: rp es el avance del scroll por él, y la cabeza llega a la cima al 80 %
    const rp = B.ruta ? clamp((ys - (B.top - .1 * H)) / (B.alto * .78)) : 0;
    rpCab = clamp(rp / .8);
    if (B.ruta && t > .5) camaraRuta(B, rp, rB);

    // la entrada: el primer viento descubre Tingri
    let texA = eA, rAx = rA;
    if (intro < 1) {
      if (eB.listo && !introT0) introT0 = ahora;
      if (i !== 0 || ys > H * .3) intro = 1;
      else if (introT0) intro = clamp((ahora - introT0) / 2600);
      if (intro < 1) { t = intro; modo = MODO.viento; texA = null; fA = 0; rAx = rB; fB = eB.listo ? 1 : 0; }
      if (intro >= 1) pedirTodas();
    }
    const te = modo === MODO.fundido ? t : suave(t) * .15 + t * .85;
    const viento = reduce ? 0 : lerp(VIENTO[A.lam] || 0, VIENTO[B.lam] || 0, t);
    const anima = (t > 0 && t < 1) || viento > 0 || intro < 1 || fA < 1 || fB < 1 || Math.abs(y - ys) > .25 || mov;

    if (gl && (anima || sucio)) {
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, texA && texA.tex ? texA.tex : texNegra);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, eB.tex || texNegra);
      gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, texHz);
      gl.uniform4fv(U.uRA, rAx); gl.uniform4fv(U.uRB, rB);
      gl.uniform1f(U.uT, te); gl.uniform1f(U.uModo, modo); gl.uniform1f(U.uTiempo, (ahora / 1000) % 600);
      gl.uniform1f(U.uAsp, W / H); gl.uniform1f(U.uFA, texA && texA.tex ? fA : 0); gl.uniform1f(U.uFB, eB.tex ? fB : 0);
      gl.uniform1f(U.uViento, viento); gl.uniform1f(U.uVel, vel); gl.uniform2f(U.uOrigen, origen[0], origen[1]);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    } else if (!gl) {
      colocarImg(rl[0], A.lam, rA, 1); colocarImg(rl[1], B.lam, rB, intro < 1 ? intro : t);
    }
    sucio = false;

    // marcas y ruta: solo con la lámina asentada
    const asentada = t > .97 && intro >= 1;
    // en la ruta los rótulos no esperan a que se vaya el título (la cámara arranca en el campo base, que tiene que verse
    // con su nombre): esquivan el título como cualquier otro bloque
    const conTitulo = !(B.sale > .22 || !B.cab);
    colocarPines(B, rB, asentada && (!conTitulo || (B.ruta && rp > 0)) && !SIN_PINES.has(B.id), conTitulo ? 'CBA' : null);
    dibujarRuta(B.lam, rB, rpCab, B.ruta ? clamp((t - .9) * 10) : 0);
    if (B.id === 'ruta') moverPerfil(rpCab);
    if (luzRasante) { const c2 = caps.find(c => c.id === 'c2'); if (c2) luzRasante((ys - (c2.top - .5 * H)) / (c2.alto * .9)); }

    // barra
    let alt = lerp(A.alt, B.alt, suave(t));
    if (B.ruta && t > .97 && rpCab > 0 && rpCab < 1 && proy && proy.perfil) alt = altDeKm(rpCab * (proy.perfil.campos.Cima || 8.071));   // la cota sigue a la cabeza del trazo
    if (Math.round(alt) !== cotaUlt) { cotaUlt = Math.round(alt); cotaNum.textContent = miles(cotaUlt); }
    const nombre = t > .5 ? B.nombre : A.nombre;
    if (nombre !== capUlt) { capUlt = nombre; barraCap.textContent = nombre; }
    const dim = lerp(A.dim, B.dim, t);
    if (Math.abs(dim - dimUlt) > .003) { dimUlt = dim; velo.style.setProperty('--dim', dim.toFixed(3)); }
    moverHorizonte(ys, t > .5 ? B.id : A.id);

    // los títulos de capítulo se los lleva el viento cuando llegan los bloques
    for (const c of caps) {
      if (!c.cab) continue;
      const s = clamp((ys - (c.top + .3 * H)) / (.55 * H));
      if (Math.abs(s - c.sale) > .002) { c.sale = s; c.cab.style.setProperty('--sale', s.toFixed(3)); }
    }
  }

  // ------------------------------------------------------------------ arranque
  if (!iniciarGL()) R.classList.add('sin-gl');
  medir();
  addEventListener('resize', () => { medir(); }, { passive: true });
  if ('ResizeObserver' in window) new ResizeObserver(() => medir()).observe($('main'));
  if (D.fonts && D.fonts.ready) D.fonts.ready.then(medir);
  D.addEventListener('visibilitychange', () => { sucio = true; });
  Promise.all([cargarJSON('datos/proyecciones.json', proy), cargarJSON('datos/horizonte.json', hzDatos)]).then(([p, h]) => {
    if (p) proy = p;
    if (h) { hzDatos = h; prepararHorizonte(); }
    dibujarPerfil(); sucio = true;
  });
  textura(caps[0].lam);
  requestAnimationFrame(fotograma);
})();
