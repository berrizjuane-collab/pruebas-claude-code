/*
 * Efectos de sonido 100 % sintetizados (sin muestras ni música con derechos).
 *   node scripts/sfx.ts            → public/sfx.wav
 *
 * Lee los «cues» de la línea de tiempo (src/linea.ts), así que cada sonido cae
 * en el fotograma exacto del evento: teclas, Enter, saltos, capturas, error,
 * coronación, victoria… El video funciona igual sin audio
 * (REMOTION_SIN_AUDIO=1 npm run render).
 */
import { writeFileSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { construirLinea, FPS, azar, type Cue } from '../src/linea.ts';

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..');
const partida = JSON.parse(readFileSync(join(raiz, 'src', 'datos', 'partida.json'), 'utf8'));
const linea = construirLinea(partida);

const SR = 48000;
const N = Math.ceil((linea.duracion / FPS) * SR) + SR; // un segundo de cola
const L = new Float32Array(N);
const R = new Float32Array(N);
const TAU = Math.PI * 2;

// ----------------------------------------------------------------- utilidades
const nota = (n: number) => 440 * Math.pow(2, (n - 69) / 12); // MIDI → Hz
const env = (t: number, a: number, d: number) => (t < 0 ? 0 : t < a ? t / a : Math.exp(-(t - a) / d));

/** Suma una señal mono, generada muestra a muestra, con paneo (-1 izq … 1 der). */
const sumar = (t0: number, dur: number, gen: (t: number, i: number) => number, gan: number, pan = 0) => {
  const i0 = Math.round(t0 * SR);
  const n = Math.round(dur * SR);
  const gl = gan * Math.cos(((pan + 1) * Math.PI) / 4);
  const gr = gan * Math.sin(((pan + 1) * Math.PI) / 4);
  for (let i = 0; i < n; i++) {
    const k = i0 + i;
    if (k < 0 || k >= N) continue;
    const v = gen(i / SR, i);
    L[k] += v * gl;
    R[k] += v * gr;
  }
};

/** Ruido blanco determinista. */
const ruido = (semilla: number) => {
  const r = azar(semilla);
  return () => r() * 2 - 1;
};

/** Filtro paso bajo de un polo (estado propio). */
const pasoBajo = () => {
  let y = 0;
  return (x: number, fc: number) => {
    const a = 1 - Math.exp((-TAU * fc) / SR);
    y += a * (x - y);
    return y;
  };
};

/** Pasa banda biquad (RBJ), con frecuencia variable por muestra. */
const pasaBanda = (q: number) => {
  let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  return (x: number, fc: number) => {
    const w = (TAU * fc) / SR;
    const al = Math.sin(w) / (2 * q);
    const b0 = al, b2 = -al, a0 = 1 + al, a1 = -2 * Math.cos(w), a2 = 1 - al;
    const y = (b0 * x + b2 * x2 - a1 * y1 - a2 * y2) / a0;
    x2 = x1; x1 = x; y2 = y1; y1 = y;
    return y;
  };
};

const cuadrada = (fase: number) => (fase % 1 < 0.5 ? 1 : -1);

// Panorama: la consola está a la izquierda, el tablero a la derecha.
const IZQ = -0.35;
const DER = 0.3;

// ----------------------------------------------------------------- instrumentos
const tecla = (t: number, v: number) => {
  const r = ruido(1000 + Math.round(t * 977) + v);
  const bp = pasaBanda(1.4);
  const f = 2600 + ((v * 37) % 7) * 180;
  sumar(t, 0.05, (s) => bp(r(), 3800) * env(s, 0.0008, 0.006) * 2.4 + Math.sin(TAU * f * s) * env(s, 0.0005, 0.004) * 0.35, 0.22, IZQ);
};

const enter = (t: number) => {
  const r = ruido(2000 + Math.round(t * 131));
  const lp = pasoBajo();
  sumar(t, 0.14, (s) => lp(r(), 1800) * env(s, 0.001, 0.02) * 2.2 + Math.sin(TAU * 140 * s) * env(s, 0.001, 0.035) * 0.8, 0.32, IZQ);
};

const tok = (t: number, tono: number, gan: number, pan = DER) => {
  // Ficha de plástico que toca la madera: dos parciales inarmónicos + chasquido.
  const r = ruido(3000 + Math.round(t * 401));
  const lp = pasoBajo();
  sumar(t, 0.16, (s) => (Math.sin(TAU * tono * s) * 0.7 + Math.sin(TAU * tono * 2.76 * s) * 0.25) * env(s, 0.0006, 0.028) + lp(r(), 5000) * env(s, 0.0004, 0.004) * 0.9, gan, pan);
};

const silbido = (t: number, dur: number, f0: number, f1: number, gan: number, pan = DER, q = 1.2) => {
  // Viento filtrado con barrido: transiciones, saltos y deslizamientos.
  const r = ruido(4000 + Math.round(t * 613));
  const bp = pasaBanda(q);
  sumar(t, dur, (s) => {
    const p = s / dur;
    const fc = f0 * Math.pow(f1 / f0, p);
    return bp(r(), fc) * Math.sin(Math.PI * p) ** 1.5 * 1.6;
  }, gan, pan);
};

const golpe = (t: number, fuerza: number) => {
  // Impacto de captura: bombo corto + crujido + blip de 8 bits.
  const r = ruido(5000 + Math.round(t * 211));
  const lp = pasoBajo();
  sumar(t, 0.5, (s) => {
    const f = 50 + 130 * Math.exp(-s / 0.045);
    return Math.sin(TAU * f * s) * env(s, 0.001, 0.12) * 1.1 + lp(r(), 2600) * env(s, 0.0005, 0.025) * 1.3;
  }, 0.42 * fuerza, DER);
  sumar(t + 0.01, 0.12, (s) => cuadrada((880 - 2600 * s) * s) * env(s, 0.001, 0.035) * 0.25, 0.3 * fuerza, DER);
};

const blip = (t: number, f0: number, f1: number, dur: number, gan: number, pan = DER) => {
  let fase = 0;
  sumar(t, dur, (s) => {
    const f = f0 + (f1 - f0) * (s / dur);
    fase += f / SR;
    return cuadrada(fase) * env(s, 0.002, dur * 0.45) * 0.5;
  }, gan, pan);
};

const campana = (t: number, f: number, dur: number, gan: number, pan = DER) => {
  sumar(t, dur, (s) => (Math.sin(TAU * f * s) + 0.35 * Math.sin(TAU * f * 2.0 * s) * Math.exp(-s / 0.12) + 0.18 * Math.sin(TAU * f * 3.01 * s) * Math.exp(-s / 0.06)) * env(s, 0.002, dur * 0.32), gan, pan);
};

const explosion = (t: number) => {
  const r = ruido(6000);
  const r2 = ruido(6001);
  const lp = pasoBajo();
  const hp = pasaBanda(0.7);
  sumar(t, 1.8, (s) => {
    const f = 32 + 110 * Math.exp(-s / 0.18);
    const cuerpo = Math.sin(TAU * f * s) * env(s, 0.002, 0.42) * 1.2;
    const polvo = lp(r(), 300 + 2400 * Math.exp(-s / 0.25)) * env(s, 0.002, 0.35) * 1.6;
    const chispa = hp(r2(), 6500) * env(s, 0.004, 0.5) * 0.5;
    return cuerpo + polvo + chispa;
  }, 0.55, 0);
  // estela brillante de las chispas
  [84, 88, 91, 96].forEach((n, i) => campana(t + 0.04 + i * 0.05, nota(n), 1.1, 0.05, (i % 2 ? 0.5 : -0.5)));
};

const error = (t: number) => {
  // «system("color 4F")»: zumbido grave desafinado + glitch digital.
  let f1 = 0, f2 = 0;
  const r = ruido(7000);
  sumar(t, 0.55, (s) => {
    f1 += 98 / SR;
    f2 += 104 / SR;
    const trem = 0.75 + 0.25 * cuadrada(s * 18);
    return (cuadrada(f1) + cuadrada(f2)) * 0.5 * trem * env(s, 0.003, 0.3) * 0.7;
  }, 0.24, 0);
  sumar(t, 0.09, (s) => (Math.floor(s * 900) % 3 === 0 ? r() : 0) * env(s, 0.001, 0.03), 0.3, 0);
};

const corona = (t: number) => {
  // Subida (0,7 s) y acorde de campanas al coronar.
  const r = ruido(8000);
  const bp = pasaBanda(3);
  sumar(t, 0.9, (s) => {
    const p = Math.min(1, s / 0.7);
    const f = 220 * Math.pow(6, p);
    return (bp(r(), f * 2) * 1.4 + Math.sin(TAU * (220 * Math.pow(6, p)) * s * 0.5) * 0.25) * p * p * (s < 0.72 ? 1 : Math.exp(-(s - 0.72) / 0.05));
  }, 0.22, DER);
  [72, 76, 79, 84, 88].forEach((n, i) => campana(t + 0.68 + i * 0.045, nota(n), 1.6, 0.075, DER + (i - 2) * 0.12));
};

const victoria = (t: number) => {
  // Arpegio ascendente y acorde mayor sostenido (síntesis aditiva).
  [60, 64, 67, 72].forEach((n, i) => campana(t + i * 0.09, nota(n), 0.9, 0.1, -0.2 + i * 0.13));
  [60, 64, 67, 72, 76].forEach((n, i) => {
    const f = nota(n);
    sumar(t + 0.38, 2.2, (s) => {
      let v = 0;
      for (let h = 1; h <= 5; h++) v += Math.sin(TAU * f * h * s * (1 + 0.0015 * i)) / (h * h);
      return v * env(s, 0.04, 0.9) * (1 + 0.06 * Math.sin(TAU * 5 * s));
    }, 0.06, (i - 2) * 0.25);
  });
  [96, 100, 103, 108].forEach((n, i) => campana(t + 0.45 + i * 0.07, nota(n), 0.8, 0.03, i % 2 ? 0.6 : -0.6));
};

const cierre = (t: number) => {
  // Pad grave suave + campana: vuelta al menú del juego.
  [48, 55, 60, 64].forEach((n, i) => {
    const f = nota(n);
    sumar(t, 3.2, (s) => (Math.sin(TAU * f * s) + 0.3 * Math.sin(TAU * f * 2 * s)) * Math.min(1, s / 0.5) * Math.exp(-Math.max(0, s - 0.6) / 1.2), 0.045, (i - 1.5) * 0.3);
  });
  campana(t + 0.15, nota(84), 1.8, 0.07, 0);
};

// ----------------------------------------------------------------- partitura
const s = (f: number) => f / FPS;
let fichas = 0;
for (const c of linea.cues as Cue[]) {
  const t = s(c.t);
  switch (c.tipo) {
    case 'tecla': tecla(t, c.v ?? 0); break;
    case 'enter': enter(t); break;
    case 'explosion': explosion(t); break;
    case 'ficha': tok(t, 760 + ((fichas++ * 53) % 9) * 40, 0.13, ((fichas % 8) - 3.5) * 0.12 + 0.05); break;
    case 'transicion': silbido(t, 0.5, 500, 3200, 0.16, 0.1, 0.9); break;
    case 'reconfig': silbido(t, 0.7, 2400, 600, 0.12, DER, 0.8); tok(t + 0.62, 980, 0.07); break;
    case 'desliza': silbido(t, s(c.v ?? 30), 900, 1500, 0.09, DER, 2); tok(t + s(c.v ?? 30), 1050, 0.13); break;
    case 'salto': silbido(t, s(c.v ?? 30), 700, 2600, 0.14, DER, 1.4); tok(t + s(c.v ?? 30), 880, 0.16); break;
    case 'impacto': golpe(t, c.v ?? 1); break;
    case 'marca': blip(t, 1320, 660, 0.09, 0.1); break;
    case 'cadena': campana(t, nota((c.v ?? 1) === 1 ? 76 : 80), 0.7, 0.11); campana(t + 0.06, nota((c.v ?? 1) === 1 ? 83 : 87), 0.6, 0.07); break;
    case 'error': error(t); break;
    case 'destello': campana(t, nota(93), 0.5, 0.035, DER); campana(t + 0.03, nota(100), 0.45, 0.025, DER); break;
    case 'corona': corona(t); break;
    case 'bloqueo': blip(t, 230, 210, 0.07, 0.1); blip(t + 0.09, 200, 180, 0.09, 0.1); break;
    case 'retiro': silbido(t, 0.3, 1800, 500, 0.08); break;
    case 'rayos': for (let k = 0; k < 7; k++) blip(t + k * s(7), 660 * Math.pow(2, k / 7), 700 * Math.pow(2, k / 7), 0.05, 0.05); break;
    case 'victoria': victoria(t); break;
    case 'cierre': cierre(t); break;
    default: break;
  }
}

// ----------------------------------------------------------------- mezcla final
// Reverberación ligera (Schroeder: cuatro peines por canal) para dar espacio.
const reverb = (x: Float32Array, retrasos: number[]) => {
  const y = new Float32Array(x.length);
  for (const d of retrasos) {
    const buf = new Float32Array(d);
    let k = 0;
    for (let i = 0; i < x.length; i++) {
      const out = buf[k];
      buf[k] = x[i] + out * 0.78;
      y[i] += out / retrasos.length;
      k = (k + 1) % d;
    }
  }
  return y;
};
const wl = reverb(L, [1557, 1617, 1491, 1422]);
const wr = reverb(R, [1617, 1557, 1422, 1491]);
let pico = 0;
for (let i = 0; i < N; i++) {
  // limitador suave: nunca recorta
  L[i] = Math.tanh((L[i] + wl[i] * 0.16) * 1.1);
  R[i] = Math.tanh((R[i] + wr[i] * 0.16) * 1.1);
  pico = Math.max(pico, Math.abs(L[i]), Math.abs(R[i]));
}
const escala = pico > 0.89 ? 0.89 / pico : 1; // techo ≈ −1 dBFS

// WAV PCM 16 bits estéreo
const datos = Buffer.alloc(N * 4);
for (let i = 0; i < N; i++) {
  datos.writeInt16LE(Math.round(Math.max(-1, Math.min(1, L[i] * escala)) * 32767), i * 4);
  datos.writeInt16LE(Math.round(Math.max(-1, Math.min(1, R[i] * escala)) * 32767), i * 4 + 2);
}
const cab = Buffer.alloc(44);
cab.write('RIFF', 0);
cab.writeUInt32LE(36 + datos.length, 4);
cab.write('WAVE', 8);
cab.write('fmt ', 12);
cab.writeUInt32LE(16, 16);
cab.writeUInt16LE(1, 20);
cab.writeUInt16LE(2, 22);
cab.writeUInt32LE(SR, 24);
cab.writeUInt32LE(SR * 4, 28);
cab.writeUInt16LE(4, 32);
cab.writeUInt16LE(16, 34);
cab.write('data', 36);
cab.writeUInt32LE(datos.length, 40);
const salida = join(raiz, 'public', 'sfx.wav');
writeFileSync(salida, Buffer.concat([cab, datos]));
console.log(`${salida}: ${(N / SR).toFixed(2)} s, ${linea.cues.length} eventos, pico ${(20 * Math.log10(pico * escala)).toFixed(1)} dBFS`);
