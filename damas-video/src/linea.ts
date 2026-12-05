/*
 * Línea de tiempo del video.
 *
 * Todo lo que pasa en pantalla (fichas, cámara, textos, consola, efectos y
 * sonidos) sale de aquí. Las posiciones NO se escriben a mano: se toman de
 * src/datos/partida.json, que genera `npm run verificar` ejecutando damas.c.
 * La clase Mesa mueve las fichas y, tras cada jugada, compara su tablero con
 * el de damas.c: si no coinciden, lanza un error y el video no se construye.
 *
 * Este archivo es TypeScript «borrable» (sin enums ni namespaces) para que
 * Node lo ejecute directamente desde scripts/sfx.ts.
 */

export const FPS = 60;
export const ANCHO = 1920;
export const ALTO = 1080;
export const S = 92; // lado de una casilla, en px del tablero
export const seg = (s: number) => Math.round(s * FPS);

export type Tipo = 1 | 2 | 3 | 4; // b n B N, igual que damas.c
export const MARCA = 10;
export const LETRA: Record<number, string> = { 1: 'b', 2: 'n', 3: 'B', 4: 'N' };

export type Pose = {
  x: number;
  y: number;
  z: number;
  op: number;
  esc: number;
  giro: number;
  tipo: Tipo;
  marcada: boolean;
};
export type Curva = 'suave' | 'salto' | 'caida' | 'hundir' | 'corona' | 'empujon' | 'fijo';
export type Segmento = { t0: number; t1: number; de: Pose; a: Pose; curva: Curva; altura: number; estela: boolean; hacia?: { x: number; y: number } };

export type Cam = { t: number; ax: number; ay: number; cx: number; cy: number; zoom: number; tilt: number; rot: number };

export type Titular = { t0: number; t1: number; etiqueta: string; lineas: string[]; sub?: { t0: number; texto: string }; numero: string };

export type EstadoConsola = {
  t0: number;
  aviso?: string;
  lineas: string[]; // la última recibe lo tecleado
  texto: string;
  tTeclea: number;
  ritmo: number;
  tEnter: number;
};

export type Marcador = { t: number; turno: number; fichas: [number, number]; pulso?: 'turno' | 'fichas2' };

export type Efecto =
  | { clase: 'impacto'; t: number; cas: string; color: string; fuerza: number }
  | { clase: 'destinos'; t0: number; t1: number; desde: string; casillas: string[]; flechas: boolean }
  | { clase: 'seleccion'; t0: number; t1: number; cas: string }
  | { clase: 'objetivo'; t0: number; t1: number; cas: string }
  | { clase: 'rayos'; t0: number; t1: number; desde: string; paso: number; rayos: Rayo[] }
  | { clase: 'camino'; t0: number; t1: number; puntos: string[]; color: string; tachado: boolean }
  | { clase: 'corona'; t0: number; cas: string }
  | { clase: 'barrido'; t0: number }
  | { clase: 'etiqueta'; t0: number; t1: number; cas: string; texto: string; color: string; dx: number; dy: number }
  | { clase: 'retiro'; t0: number; casillas: string[] };
export type Rayo = { casillas: string[]; bloqueo?: { casillas: string[]; etiqueta: string } };

export type Toma =
  | { clase: 'error'; t0: number; t1: number; lineas: string[] }
  | { clase: 'victoria'; t0: number; t1: number; texto: string; cas: string };

export type Cue = { t: number; tipo: string; v?: number };

export type Linea = {
  duracion: number;
  pistas: Record<string, Segmento[]>;
  camara: Cam[];
  titulares: Titular[];
  consola: EstadoConsola[];
  consolaVisible: [number, number];
  marcador: Marcador[];
  efectos: Efecto[];
  tomas: Toma[];
  cues: Cue[];
  t: Record<string, number>; // marcas con nombre (gancho, cierre...)
  armado: { cas: string; t: number }[]; // orden en que se arman las casillas
};

// ---------------------------------------------------------------- geometría

export const colFila = (cas: string) => ({ c: cas.charCodeAt(0) - 97, f: Number(cas[1]) - 1 });
export const casilla = (f: number, c: number) => String.fromCharCode(97 + c) + (f + 1);
export const casillaXY = (cas: string) => {
  const { c, f } = colFila(cas);
  return { x: (c - 3.5) * S, y: (3.5 - f) * S };
};
export const oscura = (f: number, c: number) => (f + c) % 2 === 0;

// ---------------------------------------------------------------- curvas

export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a: number, b: number, p: number) => a + (b - a) * p;
export const easeInOutCubic = (p: number) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);
export const easeOutCubic = (p: number) => 1 - Math.pow(1 - p, 3);
export const easeInCubic = (p: number) => p * p * p;
export const easeOutQuint = (p: number) => 1 - Math.pow(1 - p, 5);
export const easeInOutQuint = (p: number) => (p < 0.5 ? 16 * p ** 5 : 1 - Math.pow(-2 * p + 2, 5) / 2);
export const easeOutBack = (p: number, s = 1.70158) => 1 + (s + 1) * Math.pow(p - 1, 3) + s * Math.pow(p - 1, 2);
export const easeInOutExpo = (p: number) =>
  p === 0 ? 0 : p === 1 ? 1 : p < 0.5 ? Math.pow(2, 20 * p - 10) / 2 : (2 - Math.pow(2, -20 * p + 10)) / 2;
// Rebote corto para la caída de una ficha.
export const easeOutBounce = (p: number) => {
  const n = 7.5625;
  const d = 2.75;
  if (p < 1 / d) return n * p * p;
  if (p < 2 / d) return n * (p -= 1.5 / d) * p + 0.75;
  if (p < 2.5 / d) return n * (p -= 2.25 / d) * p + 0.9375;
  return n * (p -= 2.625 / d) * p + 0.984375;
};

// Posición de una ficha en un instante.
export const poseEn = (pista: Segmento[] | undefined, t: number): Pose | null => {
  if (!pista || pista.length === 0 || t < pista[0].t0) return null;
  let s = pista[0];
  for (const x of pista) {
    if (x.t0 <= t) s = x;
    else break;
  }
  if (t >= s.t1 || s.t1 === s.t0) return s.a;
  const p = (t - s.t0) / (s.t1 - s.t0);
  return interpolar(s, p);
};

export const interpolar = (s: Segmento, p: number): Pose => {
  const { de, a } = s;
  const base = { ...a };
  switch (s.curva) {
    case 'suave': {
      const q = easeInOutCubic(p);
      return { ...base, x: lerp(de.x, a.x, q), y: lerp(de.y, a.y, q), z: lerp(de.z, a.z, q) + Math.sin(Math.PI * q) * s.altura, op: lerp(de.op, a.op, q), esc: lerp(de.esc, a.esc, q), tipo: q < 0.5 ? de.tipo : a.tipo, marcada: de.marcada && a.marcada };
    }
    case 'salto': {
      // Despega rápido, cuelga un instante arriba y cae con decisión.
      const q = easeInOutQuint(p);
      const h = Math.sin(Math.PI * clamp(p * 1.04 - 0.02)) * s.altura;
      return { ...base, x: lerp(de.x, a.x, q), y: lerp(de.y, a.y, q), z: h, esc: 1 + 0.08 * Math.sin(Math.PI * p), tipo: de.tipo, marcada: false };
    }
    case 'caida': {
      const q = easeOutBounce(p);
      return { ...base, x: lerp(de.x, a.x, easeOutCubic(p)), y: lerp(de.y, a.y, easeOutCubic(p)), z: lerp(de.z, a.z, q), op: clamp(p * 5), esc: lerp(de.esc, a.esc, easeOutCubic(p)) };
    }
    case 'hundir': {
      const q = easeInCubic(p);
      return { ...base, x: de.x, y: de.y, z: lerp(de.z, a.z, q), op: lerp(de.op, 0, easeInCubic(p)), esc: lerp(de.esc, a.esc, q), tipo: de.tipo, marcada: de.marcada };
    }
    case 'corona': {
      // Se eleva, gira dos vueltas como moneda y baja ya convertida en dama.
      const subir = easeOutCubic(clamp(p / 0.35));
      const bajar = easeInOutCubic(clamp((p - 0.72) / 0.28));
      const z = s.altura * subir * (1 - bajar);
      const giro = 720 * easeInOutCubic(clamp((p - 0.12) / 0.62));
      return { ...base, x: a.x, y: a.y, z, giro: giro % 360, tipo: giro < 450 ? de.tipo : a.tipo, esc: 1 + 0.22 * subir * (1 - bajar) };
    }
    case 'empujon': {
      // Intento rechazado: avanza un tercio y vuelve como un resorte.
      const ida = p < 0.4 ? easeOutCubic(p / 0.4) : 1 - easeOutBack(clamp((p - 0.4) / 0.6), 2.2);
      const k = 0.34 * ida;
      const h = s.hacia ?? a;
      return { ...base, x: lerp(de.x, h.x, k), y: lerp(de.y, h.y, k), z: 14 * Math.sin(Math.PI * clamp(p / 0.4)) * (p < 0.4 ? 1 : 0), op: 1, tipo: de.tipo, marcada: false };
    }
    default:
      return a;
  }
};

// ---------------------------------------------------------------- la mesa

type Viva = { id: string; cas: string; tipo: Tipo; marcada: boolean };

class Mesa {
  pistas: Record<string, Segmento[]> = {};
  vivas = new Map<string, Viva>();
  cuenta = 0;

  idEn(cas: string) {
    for (const v of this.vivas.values()) if (v.cas === cas) return v.id;
    throw new Error(`No hay ficha en ${cas}`);
  }
  pose(id: string): Pose {
    const p = this.pistas[id];
    return p[p.length - 1].a;
  }
  push(id: string, s: Segmento) {
    const p = (this.pistas[id] ??= []);
    if (p.length && s.t0 < p[p.length - 1].t1) s.t0 = p[p.length - 1].t1; // nunca solapar
    if (s.t1 < s.t0) s.t1 = s.t0;
    p.push(s);
  }
  reposo(cas: string, tipo: Tipo, marcada = false): Pose {
    const { x, y } = casillaXY(cas);
    return { x, y, z: 0, op: 1, esc: 1, giro: 0, tipo, marcada };
  }
  aparecer(cas: string, tipo: Tipo, t0: number, dur: number, desdeZ = 320) {
    const id = `f${++this.cuenta}`;
    const a = this.reposo(cas, tipo);
    this.push(id, { t0, t1: t0 + dur, de: { ...a, z: desdeZ, op: 0, esc: 1.15 }, a, curva: 'caida', altura: 0, estela: false });
    this.vivas.set(id, { id, cas, tipo, marcada: false });
    return id;
  }
  matriz() {
    const m = Array.from({ length: 8 }, () => Array(8).fill(0));
    for (const v of this.vivas.values()) {
      const { f, c } = colFila(v.cas);
      m[f][c] = v.tipo + (v.marcada ? MARCA : 0);
    }
    return m;
  }
  comprobar(tablero: number[][], donde: string) {
    const m = this.matriz();
    for (let f = 0; f < 8; f++)
      for (let c = 0; c < 8; c++)
        if (m[f][c] !== tablero[f][c])
          throw new Error(`El video no coincide con damas.c en ${donde}: casilla ${casilla(f, c)} video=${m[f][c]} damas.c=${tablero[f][c]}`);
  }
  armar(tablero: number[][], t0: number, separacion: number, dur: number) {
    // Blancas y negras se alternan; cada bando entra desde su lado.
    const blancas: string[] = [];
    const negras: string[] = [];
    for (let f = 0; f < 8; f++)
      for (let c = 0; c < 8; c++) {
        const v = tablero[f][c];
        if (v === 1 || v === 3) blancas.push(casilla(f, c));
        if (v === 2 || v === 4) negras.push(casilla(f, c));
      }
    // Las negras entran desde su lado (h8 primero), espejo de las blancas.
    negras.sort((a, b) => {
      const p = colFila(a);
      const q = colFila(b);
      return (7 - p.f) * 8 + (7 - p.c) - ((7 - q.f) * 8 + (7 - q.c));
    });
    const orden: { cas: string; tipo: Tipo }[] = [];
    for (let i = 0; i < Math.max(blancas.length, negras.length); i++) {
      if (blancas[i]) orden.push({ cas: blancas[i], tipo: tipoEn(tablero, blancas[i]) });
      if (negras[i]) orden.push({ cas: negras[i], tipo: tipoEn(tablero, negras[i]) });
    }
    const caidas: { t: number; cas: string; tipo: Tipo }[] = [];
    orden.forEach((o, i) => {
      const t = t0 + i * separacion;
      this.aparecer(o.cas, o.tipo, t, dur);
      caidas.push({ t: t + Math.round(dur * 0.36), cas: o.cas, tipo: o.tipo });
    });
    return caidas;
  }
  reconfigurar(tablero: number[][], t0: number, dur: number) {
    // Empareja fichas del mismo tipo por cercanía: las que siguen se deslizan,
    // las que sobran se hunden y las nuevas caen desde arriba.
    const destino: { cas: string; tipo: Tipo }[] = [];
    for (let f = 0; f < 8; f++)
      for (let c = 0; c < 8; c++) if (tablero[f][c]) destino.push({ cas: casilla(f, c), tipo: tablero[f][c] as Tipo });
    const libres = [...this.vivas.values()];
    const pares: { v: Viva; d: { cas: string; tipo: Tipo }; dist: number }[] = [];
    for (const v of libres)
      for (const d of destino)
        if (v.tipo === d.tipo && !v.marcada) {
          const a = colFila(v.cas);
          const b = colFila(d.cas);
          pares.push({ v, d, dist: Math.hypot(a.c - b.c, a.f - b.f) });
        }
    pares.sort((p, q) => p.dist - q.dist);
    const usadas = new Set<string>();
    const ocupados = new Set<string>();
    const asignados: { v: Viva; d: { cas: string; tipo: Tipo } }[] = [];
    for (const p of pares) {
      if (usadas.has(p.v.id) || ocupados.has(p.d.cas) || p.dist > 4.5) continue;
      usadas.add(p.v.id);
      ocupados.add(p.d.cas);
      asignados.push(p);
    }
    const mitad = Math.round(dur * 0.5);
    for (const v of libres)
      if (!usadas.has(v.id)) {
        const de = this.pose(v.id);
        this.push(v.id, { t0, t1: t0 + mitad, de, a: { ...de, z: -30, esc: 0.55, op: 0 }, curva: 'hundir', altura: 0, estela: false });
        this.vivas.delete(v.id);
      }
    asignados.forEach(({ v, d }, i) => {
      const de = this.pose(v.id);
      const a = this.reposo(d.cas, d.tipo);
      const retraso = Math.round((i % 5) * 2);
      const viaje = Math.hypot(a.x - de.x, a.y - de.y);
      this.push(v.id, { t0: t0 + retraso, t1: t0 + dur - 4 + retraso, de, a, curva: 'suave', altura: viaje > 1 ? 26 + viaje * 0.12 : 0, estela: false });
      v.cas = d.cas;
    });
    let k = 0;
    for (const d of destino)
      if (!ocupados.has(d.cas)) {
        this.aparecer(d.cas, d.tipo, t0 + mitad - 6 + k * 3, dur - mitad + 6, 220);
        k++;
      }
  }
  mover(desde: string, hasta: string, t0: number, dur: number, curva: Curva, altura: number) {
    const id = this.idEn(desde);
    const de = this.pose(id);
    const v = this.vivas.get(id)!;
    const a = this.reposo(hasta, v.tipo);
    this.push(id, { t0, t1: t0 + dur, de, a, curva, altura, estela: true });
    v.cas = hasta;
    return id;
  }
  marcar(cas: string, t: number) {
    const id = this.idEn(cas);
    const v = this.vivas.get(id)!;
    const de = this.pose(id);
    this.push(id, { t0: t, t1: t, de, a: { ...de, marcada: true }, curva: 'fijo', altura: 0, estela: false });
    v.marcada = true;
  }
  retirarMarcadas(t: number, dur: number) {
    const casillas: string[] = [];
    for (const v of [...this.vivas.values()])
      if (v.marcada) {
        const de = this.pose(v.id);
        this.push(v.id, { t0: t, t1: t + dur, de, a: { ...de, z: -10, esc: 0.2, op: 0 }, curva: 'hundir', altura: 0, estela: false });
        this.vivas.delete(v.id);
        casillas.push(v.cas);
      }
    return casillas;
  }
  coronar(cas: string, t0: number, dur: number) {
    const id = this.idEn(cas);
    const v = this.vivas.get(id)!;
    const de = this.pose(id);
    const nuevo: Tipo = v.tipo === 1 ? 3 : 4;
    this.push(id, { t0, t1: t0 + dur, de, a: { ...de, tipo: nuevo }, curva: 'corona', altura: 120, estela: false });
    v.tipo = nuevo;
  }
  intento(desde: string, hacia: string, t0: number, dur: number) {
    const id = this.idEn(desde);
    const de = this.pose(id);
    const { x, y } = casillaXY(hacia);
    this.push(id, { t0, t1: t0 + dur, de: { ...de }, a: { ...de }, curva: 'empujon', altura: 0, estela: false, hacia: { x, y } });
  }
}

const tipoEn = (t: number[][], cas: string) => {
  const { f, c } = colFila(cas);
  return (t[f][c] % MARCA) as Tipo;
};

// ---------------------------------------------------------------- guion

type Paso = any;
type EscenaDatos = { id: string; inicio: { tablero: number[][]; turno: number; fichas: [number, number] }; pasos: Paso[] };
export type Partida = { escenas: EscenaDatos[] };

export const construirLinea = (partida: Partida): Linea => {
  const mesa = new Mesa();
  const camara: Cam[] = [];
  const titulares: Titular[] = [];
  const consola: EstadoConsola[] = [];
  const marcador: Marcador[] = [];
  const efectos: Efecto[] = [];
  const tomas: Toma[] = [];
  const cues: Cue[] = [];
  const marcas: Record<string, number> = {};

  const esc = (id: string) => {
    const e = partida.escenas.find((x) => x.id === id);
    if (!e) throw new Error(`Falta la escena ${id} en partida.json: corre npm run verificar`);
    return e;
  };
  const lineas = (e: EscenaDatos) => e.pasos.filter((p) => p.clase === 'linea');
  const destinos = (e: EscenaDatos, desde: string) => {
    const d = e.pasos.find((p) => p.clase === 'destinos' && p.desde === desde);
    if (!d) throw new Error(`Faltan destinos de ${desde} en ${e.id}`);
    return d.lista.map((x: any) => x.a) as string[];
  };

  const cam = (t: number, c: Partial<Cam>) => {
    const previa = camara.length ? camara[camara.length - 1] : { t: 0, ax: 960, ay: 560, cx: 0, cy: 0, zoom: 1, tilt: 26, rot: 0 };
    camara.push({ ...previa, ...c, t: seg(t) });
  };
  const centro = (...cs: string[]) => {
    const p = cs.map(casillaXY);
    return { cx: p.reduce((a, b) => a + b.x, 0) / p.length, cy: p.reduce((a, b) => a + b.y, 0) / p.length };
  };

  // Teclear una jugada en el prompt. Devuelve el instante del Enter.
  const teclear = (t: number, etiqueta: string[], texto: string, ritmo = 4, aviso?: string, espera = 0.16) => {
    const tTeclea = seg(t);
    const tEnter = tTeclea + texto.length * ritmo + seg(espera);
    const previo = consola.length ? consola[consola.length - 1].t0 + 1 : 0;
    consola.push({ t0: Math.max(previo, tTeclea - seg(0.35)), aviso, lineas: etiqueta, texto, tTeclea, ritmo, tEnter });
    for (let i = 0; i < texto.length; i++) if (texto[i] !== ' ') cues.push({ t: tTeclea + i * ritmo, tipo: 'tecla', v: i });
    cues.push({ t: tEnter, tipo: 'enter' });
    return tEnter;
  };
  // Prompt en espera (sin teclear todavía).
  const prompt = (t: number, etiqueta: string[], aviso?: string) => {
    consola.push({ t0: seg(t), aviso, lineas: etiqueta, texto: '', tTeclea: 1e9, ritmo: 4, tEnter: 1e9 });
  };
  const jugadaDe = (turno: number) => [`Jugador ${turno}, jugada: `];
  const marca = (t: number, turno: number, fichas: [number, number], pulso?: Marcador['pulso']) =>
    marcador.push({ t: seg(t), turno, fichas, pulso });

  const titular = (t0: number, t1: number, numero: string, etiqueta: string, lineasT: string[], sub?: { t0: number; texto: string }) =>
    titulares.push({ t0: seg(t0), t1: seg(t1), numero, etiqueta, lineas: lineasT, sub: sub && { t0: seg(sub.t0), texto: sub.texto } });

  const transicion = (t: number) => {
    efectos.push({ clase: 'barrido', t0: seg(t) });
    cues.push({ t: seg(t), tipo: 'transicion' });
  };

  // Ejecuta una jugada ya verificada: anima, marca y comprueba contra damas.c.
  const jugar = (
    e: EscenaDatos,
    paso: Paso,
    t0: number,
    dur: number,
    opciones: { curva?: Curva; altura?: number; corona?: { t: number; dur: number } } = {},
  ) => {
    const tt = seg(t0);
    const d = seg(dur);
    const salto = paso.comida !== null;
    const curva = opciones.curva ?? (salto ? 'salto' : 'suave');
    const altura = opciones.altura ?? (salto ? 120 : 16);
    mesa.mover(paso.origen, paso.destino, tt, d, curva, altura);
    cues.push({ t: tt, tipo: salto ? 'salto' : 'desliza', v: d });
    let tComida = tt + d;
    if (salto) {
      // La ficha comida se marca cuando la que salta pasa por encima.
      const a = colFila(paso.origen);
      const b = colFila(paso.destino);
      const m = colFila(paso.comida);
      const frac = Math.abs(m.f - a.f) / Math.abs(b.f - a.f);
      const q = curva === 'salto' ? 0.5 : frac;
      tComida = tt + Math.round(d * clamp(q, 0.2, 0.8));
      mesa.marcar(paso.comida, tComida);
      efectos.push({ clase: 'impacto', t: tComida, cas: paso.comida, color: '#ff4d5e', fuerza: paso.codigo === 3 ? 1 : 0.8 });
      cues.push({ t: tComida, tipo: 'impacto', v: paso.codigo === 3 ? 1 : 0.8 });
      if (paso.codigo === 2) cues.push({ t: tComida + 2, tipo: 'marca' });
    }
    let fin = tt + d;
    if (paso.codigo === 3) {
      if (opciones.corona) {
        const tc = seg(opciones.corona.t);
        const ret = mesa.retirarMarcadas(tt + d, seg(0.3));
        if (ret.length > 1) efectos.push({ clase: 'retiro', t0: tt + d, casillas: ret });
        mesa.coronar(paso.destino, tc, seg(opciones.corona.dur));
        efectos.push({ clase: 'corona', t0: tc, cas: paso.destino });
        cues.push({ t: tc, tipo: 'corona' });
        fin = tc + seg(opciones.corona.dur);
      } else {
        const ret = mesa.retirarMarcadas(tt + d, ret0(salto));
        if (ret.length > 1) {
          efectos.push({ clase: 'retiro', t0: tt + d, casillas: ret });
          cues.push({ t: tt + d, tipo: 'retiro' });
        }
        // La dama recién coronada sólo se ve en el paso de coronación.
        const { f } = colFila(paso.destino);
        const v = mesa.vivas.get(mesa.idEn(paso.destino))!;
        if ((v.tipo === 1 && f === 7) || (v.tipo === 2 && f === 0)) mesa.coronar(paso.destino, fin, seg(1));
      }
    } else if (paso.codigo === 1) {
      const { f } = colFila(paso.destino);
      const v = mesa.vivas.get(mesa.idEn(paso.destino))!;
      if ((v.tipo === 1 && f === 7) || (v.tipo === 2 && f === 0)) mesa.coronar(paso.destino, fin, seg(1));
    }
    mesa.comprobar(paso.tablero, `${e.id} tras «${paso.texto}»`);
    return { fin, tComida };
  };
  const ret0 = (salto: boolean) => (salto ? seg(0.22) : 0);

  // ================================================================ GANCHO
  // Consola negra, se teclea el título y estalla en el tablero.
  const peon = esc('peon');
  marcas.consolaTeclea = seg(0.25);
  marcas.tituloTeclea = seg(0.85);
  marcas.tituloRitmo = 3;
  marcas.explosion = seg(1.92);
  for (let i = 0; i < 'damas.exe'.length; i++) cues.push({ t: marcas.consolaTeclea + i * 3, tipo: 'tecla', v: i });
  cues.push({ t: marcas.consolaTeclea + 9 * 3 + 8, tipo: 'enter' });
  for (let i = 0; i < 'DAMAS ESPAÑOLAS'.length; i++)
    if ('DAMAS ESPAÑOLAS'[i] !== ' ') cues.push({ t: marcas.tituloTeclea + i * marcas.tituloRitmo, tipo: 'tecla', v: i });
  cues.push({ t: marcas.explosion - 4, tipo: 'enter' });
  cues.push({ t: marcas.explosion, tipo: 'explosion' });

  // Casillas: salen del centro de la explosión, ordenadas por distancia.
  const armado: { cas: string; t: number }[] = [];
  const t0Armado = marcas.explosion + seg(0.06);
  const todas: { cas: string; d: number }[] = [];
  for (let f = 0; f < 8; f++) for (let c = 0; c < 8; c++) todas.push({ cas: casilla(f, c), d: Math.hypot(c - 3.5, f - 3.5) + ((f * 7 + c * 3) % 5) * 0.12 });
  todas.sort((a, b) => a.d - b.d);
  todas.forEach((x, i) => armado.push({ cas: x.cas, t: t0Armado + Math.round(i * 0.75) }));
  marcas.armadoFin = t0Armado + Math.round(63 * 0.75) + seg(0.5);

  const caidas = mesa.armar(peon.inicio.tablero, seg(2.72), 3, seg(0.32));
  caidas.forEach((c, i) => cues.push({ t: c.t, tipo: 'ficha', v: i }));
  mesa.comprobar(peon.inicio.tablero, 'posición inicial');
  marcas.contador0 = seg(2.72);
  marcas.contadorFin = caidas[caidas.length - 1].t;

  cam(0, { ax: 960, ay: 585, cx: 0, cy: 10, zoom: 0.8, tilt: 58, rot: 28 });
  cam(1.92, { zoom: 0.84, tilt: 54, rot: 24 });
  cam(3.5, { ax: 960, ay: 560, cx: 0, cy: 0, zoom: 1.02, tilt: 24, rot: -4 });
  cam(4.35, { zoom: 1.04, tilt: 23, rot: -6 });

  // ================================================================ 01 PEÓN
  marcas.peon = seg(4.4);
  transicion(4.38);
  cam(4.6, {});
  cam(5.2, { ax: 1400, ay: 548, ...centro('d3'), zoom: 1.06, tilt: 27, rot: -7 });
  titular(4.85, 8.9, '01', '01 · EL PEÓN', ['Avanza una casilla', 'en diagonal,', 'siempre hacia adelante.']);
  marcas.consolaEntra = seg(5.05);
  marca(4.4, peon.inicio.turno, peon.inicio.fichas);
  prompt(5.1, jugadaDe(1));
  efectos.push({ clase: 'etiqueta', t0: seg(5.1), t1: seg(6.5), cas: 'g3', texto: 'b = peón blanco', color: 'blanco', dx: -30, dy: -92 });
  efectos.push({ clase: 'etiqueta', t0: seg(5.25), t1: seg(6.5), cas: 'b6', texto: 'n = peón negro', color: 'amarillo', dx: 20, dy: 88 });
  efectos.push({ clase: 'seleccion', t0: seg(5.35), t1: seg(6.45), cas: 'c3' });
  efectos.push({ clase: 'destinos', t0: seg(5.5), t1: seg(6.45), desde: 'c3', casillas: destinos(peon, 'c3'), flechas: true });
  cues.push({ t: seg(5.5), tipo: 'destello' });
  const [p1] = lineas(peon);
  const enter1 = teclear(5.85, jugadaDe(1), p1.texto);
  const m1 = jugar(peon, p1, (enter1 + 4) / FPS, 0.55);
  cam(6.0, { ...centro('d3'), zoom: 1.08 });
  cam(7.2, { ...centro('d4'), zoom: 1.13, rot: -5 });
  prompt(m1.fin / FPS + 0.05, jugadaDe(p1.turno), p1.aviso);
  marca(m1.fin / FPS + 0.05, p1.turno, p1.fichas, 'turno');

  // ================================================================ 02 CAPTURA OBLIGATORIA
  const obl = esc('obligatoria');
  transicion(8.95);
  marcas.obligatoria = seg(9.0);
  mesa.reconfigurar(obl.inicio.tablero, seg(9.0), seg(0.8));
  mesa.comprobar(obl.inicio.tablero, 'inicio de captura obligatoria');
  cues.push({ t: seg(9.05), tipo: 'reconfig' });
  cam(9.95, { ...centro('c3', 'd4'), zoom: 1.16, tilt: 29, rot: 6 });
  titular(9.25, 15.15, '02', '02 · CAPTURA OBLIGATORIA', ['Si puedes comer,', 'debes comer.']);
  marca(9.4, obl.inicio.turno, obl.inicio.fichas);
  prompt(9.4, jugadaDe(1));
  const [o1, o2] = lineas(obl);
  const enterO1 = teclear(10.05, jugadaDe(1), o1.texto);
  mesa.intento(o1.origen, o1.destino, enterO1 + 2, seg(0.42));
  cues.push({ t: enterO1 + 10, tipo: 'error' });
  tomas.push({ clase: 'error', t0: enterO1 + 10, t1: enterO1 + 10 + seg(1.3), lineas: [o1.aviso.split('. ')[0] + '.', o1.aviso.split('. ')[1]] });
  mesa.comprobar(o1.tablero, 'tras el intento rechazado');
  const tras = (enterO1 + 10 + seg(1.3)) / FPS;
  prompt(tras, jugadaDe(1));
  efectos.push({ clase: 'objetivo', t0: seg(tras + 0.05), t1: seg(tras + 1.25), cas: o2.comida });
  efectos.push({ clase: 'seleccion', t0: seg(tras + 0.05), t1: seg(tras + 1.25), cas: o2.origen });
  efectos.push({ clase: 'destinos', t0: seg(tras + 0.2), t1: seg(tras + 1.25), desde: o2.origen, casillas: destinos(obl, 'c3'), flechas: false });
  efectos.push({ clase: 'camino', t0: seg(tras + 0.15), t1: seg(tras + 1.25), puntos: [o2.origen, o2.comida, o2.destino], color: 'cian', tachado: false });
  cues.push({ t: seg(tras + 0.15), tipo: 'destello' });
  const enterO2 = teclear(tras + 0.45, jugadaDe(1), o2.texto);
  const mo2 = jugar(obl, o2, (enterO2 + 4) / FPS, 0.6);
  cam(tras, { ...centro('d4'), zoom: 1.2, rot: 4 });
  cam(mo2.fin / FPS + 0.3, { ...centro('d4', 'e5'), zoom: 1.26, rot: 2 });
  prompt(mo2.fin / FPS + 0.05, jugadaDe(o2.turno), o2.aviso);
  marca(mo2.tComida / FPS, 1, o2.fichas, 'fichas2');
  marca(mo2.fin / FPS + 0.05, o2.turno, o2.fichas, 'turno');

  // ================================================================ 03 CADENA
  const cad = esc('cadena');
  transicion(15.2);
  marcas.cadena = seg(15.25);
  mesa.reconfigurar(cad.inicio.tablero, seg(15.25), seg(0.8));
  mesa.comprobar(cad.inicio.tablero, 'inicio de la cadena');
  cues.push({ t: seg(15.3), tipo: 'reconfig' });
  cam(16.1, { ...centro('d2', 'd3'), zoom: 1.12, tilt: 30, rot: -5 });
  titular(15.45, 21.4, '03', '03 · CADENA', ['La misma ficha', 'sigue comiendo.'], { t0: 17.35, texto: 'El turno no cambia.' });
  marca(15.65, cad.inicio.turno, cad.inicio.fichas);
  prompt(15.65, jugadaDe(1));
  const [c1, c2, c3] = lineas(cad);
  const enterC1 = teclear(16.25, jugadaDe(1), c1.texto);
  const mc1 = jugar(cad, c1, (enterC1 + 4) / FPS, 0.5);
  marca(mc1.tComida / FPS, 1, c1.fichas, 'fichas2');
  efectos.push({ clase: 'etiqueta', t0: mc1.tComida + seg(0.15), t1: seg(19.9), cas: c1.comida, texto: 'x = ficha comida', color: 'rojo', dx: -180, dy: 0 });
  prompt(mc1.fin / FPS + 0.04, [`Siga capturando con la ficha ${c1.cadena}.`, 'Destino: '], c1.aviso);
  cam(mc1.fin / FPS + 0.1, { ...centro('d4'), zoom: 1.16, rot: -4 });
  const enterC2 = teclear(mc1.fin / FPS + 0.42, [`Siga capturando con la ficha ${c1.cadena}.`, 'Destino: '], c2.texto, 5, c1.aviso, 0.12);
  const mc2 = jugar(cad, c2, (enterC2 + 4) / FPS, 0.5);
  cues.push({ t: mc2.tComida + 2, tipo: 'cadena', v: 1 });
  marca(mc2.tComida / FPS, 1, c2.fichas, 'fichas2');
  prompt(mc2.fin / FPS + 0.04, [`Siga capturando con la ficha ${c2.cadena}.`, 'Destino: '], c2.aviso);
  cam(mc2.fin / FPS + 0.1, { ...centro('d5'), zoom: 1.18, rot: -3 });
  const enterC3 = teclear(mc2.fin / FPS + 0.4, [`Siga capturando con la ficha ${c2.cadena}.`, 'Destino: '], c3.texto, 5, c2.aviso, 0.12);
  const mc3 = jugar(cad, c3, (enterC3 + 4) / FPS, 0.5);
  cues.push({ t: mc3.tComida + 2, tipo: 'cadena', v: 2 });
  marca(mc3.tComida / FPS, 1, c3.fichas, 'fichas2');
  prompt(mc3.fin / FPS + 0.3, jugadaDe(c3.turno), c3.aviso);
  marca(mc3.fin / FPS + 0.3, c3.turno, c3.fichas, 'turno');
  cam(mc3.fin / FPS + 0.5, { ...centro('d5'), zoom: 1.08, rot: -6 });
  marcas.cadenaFin = mc3.fin;

  // ================================================================ 04 CORONACIÓN
  const cor = esc('coronacion');
  transicion(21.4);
  mesa.reconfigurar(cor.inicio.tablero, seg(21.45), seg(0.8));
  mesa.comprobar(cor.inicio.tablero, 'inicio de la coronación');
  cues.push({ t: seg(21.5), tipo: 'reconfig' });
  cam(22.3, { ...centro('c6', 'd7'), zoom: 1.2, tilt: 30, rot: 7 });
  const iCor1 = titulares.length;
  titular(21.65, 24.9, '04', '04 · CORONACIÓN', ['Llega al final:', 'se convierte', 'en dama.']);
  marca(21.85, cor.inicio.turno, cor.inicio.fichas);
  prompt(21.85, jugadaDe(1));
  const [k1] = lineas(cor);
  efectos.push({ clase: 'seleccion', t0: seg(22.2), t1: seg(22.95), cas: k1.origen });
  const enterK1 = teclear(22.4, jugadaDe(1), k1.texto);
  const tSalto = (enterK1 + 4) / FPS;
  const mk1 = jugar(cor, k1, tSalto, 0.55, { corona: { t: tSalto + 0.6, dur: 1.25 } });
  marca(mk1.tComida / FPS, 1, k1.fichas, 'fichas2');
  cam(tSalto + 0.6, { ...centro('d8', 'd7'), zoom: 1.5, tilt: 34, rot: 12 });
  cam(tSalto + 1.9, { ...centro('d7', 'e7'), zoom: 1.42, tilt: 31, rot: 9 });
  efectos.push({ clase: 'etiqueta', t0: seg(tSalto + 1.35), t1: seg(26.9), cas: k1.destino, texto: 'B = dama blanca', color: 'cian', dx: 40, dy: -112 });
  prompt(mk1.fin / FPS + 0.05, jugadaDe(k1.turno), k1.aviso);
  marca(mk1.fin / FPS + 0.05, k1.turno, k1.fichas, 'turno');
  titulares[iCor1].t1 = seg(mk1.fin / FPS + 0.1 + 0.3);
  titular(mk1.fin / FPS + 0.1, 27.2, '04', '04 · CORONACIÓN', ['Coronar', 'cierra el turno.']);
  efectos.push({ clase: 'camino', t0: seg(mk1.fin / FPS + 0.45), t1: seg(27.0), puntos: [k1.destino, 'e7', 'f6'], color: 'rojo', tachado: true });
  cues.push({ t: seg(mk1.fin / FPS + 0.45), tipo: 'bloqueo' });
  cam(mk1.fin / FPS + 0.4, { ...centro('e7'), zoom: 1.34, rot: 6 });

  // ================================================================ 05 LA DAMA
  const dam = esc('dama');
  transicion(27.25);
  marcas.dama = seg(27.3);
  mesa.reconfigurar(dam.inicio.tablero, seg(27.3), seg(0.8));
  mesa.comprobar(dam.inicio.tablero, 'inicio de la dama');
  cues.push({ t: seg(27.35), tipo: 'reconfig' });
  cam(28.15, { ax: 1400, ay: 548, cx: 0, cy: 0, zoom: 1.0, tilt: 27, rot: -6 });
  const iDama1 = titulares.length;
  titular(27.5, 30.6, '05', '05 · LA DAMA', ['Cualquier distancia,', 'en las 4 diagonales.']);
  marca(27.7, dam.inicio.turno, dam.inicio.fichas);
  prompt(27.7, jugadaDe(1));
  // Rayos: las 13 casillas que damas.c acepta para la dama en d4.
  const lista = destinos(dam, 'd4');
  const rayo = (df: number, dc: number) => {
    const out: string[] = [];
    const o = colFila('d4');
    for (let k = 1; k < 8; k++) {
      const cas = casilla(o.f + df * k, o.c + dc * k);
      if (o.f + df * k < 0 || o.f + df * k > 7 || o.c + dc * k < 0 || o.c + dc * k > 7) break;
      if (!lista.includes(cas)) break;
      out.push(cas);
    }
    return out;
  };
  const rayos = [rayo(1, 1), rayo(1, -1), rayo(-1, 1), rayo(-1, -1)].map((casillas) => ({ casillas }));
  if (rayos.reduce((a, r) => a + r.casillas.length, 0) !== lista.length) throw new Error('Los rayos no cubren los destinos de damas.c');
  efectos.push({ clase: 'rayos', t0: seg(28.2), t1: seg(29.75), desde: 'd4', paso: 5, rayos });
  cues.push({ t: seg(28.2), tipo: 'rayos' });
  const [d1, d2, d3] = lineas(dam);
  const enterD1 = teclear(29.05, jugadaDe(1), d1.texto);
  const md1 = jugar(dam, d1, (enterD1 + 4) / FPS, 0.62, { altura: 22 });
  cam(md1.fin / FPS, { ...centro('f6'), zoom: 1.08, rot: -4 });
  prompt(md1.fin / FPS + 0.02, jugadaDe(2), d1.aviso);
  marca(md1.fin / FPS + 0.02, d1.turno, d1.fichas, 'turno');
  const enterD2 = teclear(md1.fin / FPS + 0.12, jugadaDe(2), d2.texto, 3, d1.aviso, 0.08);
  const md2 = jugar(dam, d2, (enterD2 + 3) / FPS, 0.32);
  prompt(md2.fin / FPS + 0.02, jugadaDe(1), d2.aviso);
  marca(md2.fin / FPS + 0.02, d2.turno, d2.fichas, 'turno');
  // Los titulares del mismo capítulo se relevan sin hueco: el viejo sube y
  // sale mientras el nuevo entra por debajo.
  titulares[iDama1].t1 = seg(md2.fin / FPS - 0.1 + 0.3);
  titular(md2.fin / FPS - 0.1, 33.05 + 0.15 + 0.3, '05', '05 · LA DAMA', ['Come a distancia', 'y cae en cualquier', 'casilla libre detrás.']);
  const tD3 = md2.fin / FPS + 0.2;
  efectos.push({ clase: 'objetivo', t0: seg(tD3), t1: seg(tD3 + 1.5), cas: d3.comida });
  efectos.push({ clase: 'destinos', t0: seg(tD3 + 0.1), t1: seg(tD3 + 1.5), desde: d3.origen, casillas: destinos(dam, 'h8'), flechas: false });
  efectos.push({ clase: 'camino', t0: seg(tD3 + 0.05), t1: seg(tD3 + 1.5), puntos: [d3.origen, 'a1'], color: 'cian', tachado: false });
  cues.push({ t: seg(tD3 + 0.1), tipo: 'destello' });
  cam(tD3, { ...centro('d4', 'e5'), zoom: 1.04, rot: -8 });
  const enterD3 = teclear(tD3 + 0.62, jugadaDe(1), d3.texto);
  const md3 = jugar(dam, d3, (enterD3 + 4) / FPS, 0.72, { curva: 'suave', altura: 70 });
  cam(md3.fin / FPS + 0.1, { ...centro('c3'), zoom: 1.1, rot: -5 });
  prompt(md3.fin / FPS + 0.04, jugadaDe(d3.turno), d3.aviso);
  marca(md3.tComida / FPS, 1, d3.fichas, 'fichas2');
  marca(md3.fin / FPS + 0.04, d3.turno, d3.fichas, 'turno');

  // Bloqueos: ni fichas propias ni dos enemigas seguidas.
  const blq = esc('bloqueo');
  const tB = 33.05;
  transicion(tB - 0.05);
  mesa.reconfigurar(blq.inicio.tablero, seg(tB), seg(0.75));
  mesa.comprobar(blq.inicio.tablero, 'inicio de los bloqueos');
  cues.push({ t: seg(tB + 0.05), tipo: 'reconfig' });
  titular(tB + 0.15, 35.6, '05', '05 · LA DAMA', ['No salta sus fichas', 'ni dos enemigas', 'seguidas.']);
  marca(tB + 0.4, blq.inicio.turno, blq.inicio.fichas);
  prompt(tB + 0.4, jugadaDe(1));
  cam(tB + 0.85, { ...centro('e2', 'e3'), zoom: 1.28, tilt: 31, rot: 5 });
  const destE1 = destinos(blq, 'e1');
  efectos.push({
    clase: 'rayos',
    t0: seg(tB + 0.95),
    t1: seg(35.55),
    desde: 'e1',
    paso: 7,
    rayos: [
      { casillas: destE1.filter((x) => x === 'd2'), bloqueo: { casillas: ['c3'], etiqueta: 'propia' } },
      { casillas: [], bloqueo: { casillas: ['f2', 'g3'], etiqueta: 'dos seguidas' } },
    ],
  });
  cues.push({ t: seg(tB + 0.95), tipo: 'rayos' });
  cues.push({ t: seg(tB + 0.95) + 14, tipo: 'bloqueo' });
  cues.push({ t: seg(tB + 0.95) + 26, tipo: 'bloqueo' });

  // ================================================================ 06 VICTORIA
  const vic = esc('victoria');
  transicion(35.6);
  marcas.victoria = seg(35.65);
  mesa.reconfigurar(vic.inicio.tablero, seg(35.65), seg(0.75));
  mesa.comprobar(vic.inicio.tablero, 'inicio de la victoria');
  cues.push({ t: seg(35.7), tipo: 'reconfig' });
  cam(36.45, { ...centro('e3', 'f4'), zoom: 1.1, tilt: 28, rot: 4 });
  titular(35.85, 38.2, '06', '06 · VICTORIA', ['Gana quien deja', 'al rival sin fichas', 'o sin jugadas.']);
  marca(36.0, vic.inicio.turno, vic.inicio.fichas);
  prompt(36.0, jugadaDe(1));
  const [v1] = lineas(vic);
  efectos.push({ clase: 'objetivo', t0: seg(36.3), t1: seg(37.3), cas: v1.comida });
  const enterV1 = teclear(36.5, jugadaDe(1), v1.texto);
  const mv1 = jugar(vic, v1, (enterV1 + 4) / FPS, 0.62, { curva: 'suave', altura: 60 });
  marca(mv1.tComida / FPS, 1, v1.fichas, 'fichas2');
  efectos.push({ clase: 'etiqueta', t0: seg(36.2), t1: mv1.tComida, cas: v1.comida, texto: 'N = dama negra', color: 'rojo', dx: 60, dy: -100 });
  cam(mv1.fin / FPS, { ...centro('g5'), zoom: 1.22, rot: 6 });
  if (v1.ganador !== 1) throw new Error('damas.c no declara ganador al Jugador 1');
  const tVic = mv1.fin + seg(0.3);
  tomas.push({ clase: 'victoria', t0: tVic, t1: seg(41.15), texto: `Gana el Jugador ${v1.ganador} (blancas).`, cas: v1.destino });
  cues.push({ t: tVic, tipo: 'victoria' });
  marcas.victoriaToma = tVic;

  // Detrás de la pantalla verde el tablero vuelve a la posición inicial:
  // el cierre es el menú del juego, listo para otra partida.
  mesa.reconfigurar(peon.inicio.tablero, seg(39.4), seg(0.7));
  mesa.comprobar(peon.inicio.tablero, 'posición inicial del cierre');

  // ================================================================ CIERRE
  marcas.cierre = seg(41.05);
  cues.push({ t: marcas.cierre, tipo: 'cierre' });
  marcas.consolaSale = tVic;
  const duracion = seg(44.6);

  // Una pequeña cola de cámara para que el tablero respire de fondo.
  cam(41.0, { ax: 960, ay: 600, cx: 0, cy: 0, zoom: 1.2, tilt: 52, rot: -18 });
  cam(44.6, { zoom: 1.28, tilt: 50, rot: -26 });

  // Encuadre: mientras hay titulares y consola a la izquierda, el tablero
  // no invade esa columna y sus casillas nunca se salen de la pantalla.
  // Se corrige cada llave de cámara (primero desplazando, luego alejando).
  camara.sort((a, b) => a.t - b.t);
  for (const k of camara) if (k.t >= marcas.consolaEntra && k.t <= marcas.victoriaToma) encuadrar(k);

  return {
    duracion,
    pistas: mesa.pistas,
    camara,
    titulares,
    consola,
    consolaVisible: [marcas.consolaEntra, marcas.consolaSale],
    marcador,
    efectos,
    tomas,
    cues: cues.sort((a, b) => a.t - b.t),
    t: marcas,
    armado,
  };
};

// ---------------------------------------------------------------- cámara

export const camaraEn = (keys: Cam[], t: number): Cam => {
  if (t <= keys[0].t) return keys[0];
  for (let i = 1; i < keys.length; i++) {
    const a = keys[i - 1];
    const b = keys[i];
    if (t <= b.t) {
      const p = easeInOutCubic((t - a.t) / Math.max(1, b.t - a.t));
      return {
        t,
        ax: lerp(a.ax, b.ax, p),
        ay: lerp(a.ay, b.ay, p),
        cx: lerp(a.cx, b.cx, p),
        cy: lerp(a.cy, b.cy, p),
        zoom: lerp(a.zoom, b.zoom, p),
        tilt: lerp(a.tilt, b.tilt, p),
        rot: lerp(a.rot, b.rot, p),
      };
    }
  }
  return keys[keys.length - 1];
};

export const PERSPECTIVA = 2100;

// Zona libre para el tablero mientras la columna izquierda tiene texto.
export const ZONA = { izq: 935, der: 1912, arr: 14, aba: 1074 };
const MARCO = 4 * S + 54;

const limites = (c: Cam) => {
  const p = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([u, v]) => proyectar(c, u * MARCO, v * MARCO, 0));
  return { izq: Math.min(...p.map((q) => q.x)), der: Math.max(...p.map((q) => q.x)), arr: Math.min(...p.map((q) => q.y)), aba: Math.max(...p.map((q) => q.y)) };
};

const encuadrar = (c: Cam) => {
  // Ancho y alto proyectados no dependen de ax/ay: primero el zoom que cabe,
  // después el desplazamiento mínimo para meterlo en la zona.
  for (let b = limites(c); b.der - b.izq > ZONA.der - ZONA.izq || b.aba - b.arr > ZONA.aba - ZONA.arr; b = limites(c)) c.zoom -= 0.005;
  const b = limites(c);
  if (b.izq < ZONA.izq) c.ax += ZONA.izq - b.izq;
  else if (b.der > ZONA.der) c.ax -= b.der - ZONA.der;
  if (b.arr < ZONA.arr) c.ay += ZONA.arr - b.arr;
  else if (b.aba > ZONA.aba) c.ay -= b.aba - ZONA.aba;
};

// Proyecta un punto del tablero (x, y, z) a la pantalla, con la misma
// transformación CSS que usa <Tablero/>.
export const proyectar = (c: Cam, x: number, y: number, z: number) => {
  let px = (x - c.cx) * c.zoom;
  let py = (y - c.cy) * c.zoom;
  let pz = z * c.zoom;
  const r = (c.rot * Math.PI) / 180;
  const qx = px * Math.cos(r) - py * Math.sin(r);
  const qy = px * Math.sin(r) + py * Math.cos(r);
  px = qx;
  py = qy;
  const a = (c.tilt * Math.PI) / 180;
  const ry = py * Math.cos(a) - pz * Math.sin(a);
  const rz = py * Math.sin(a) + pz * Math.cos(a);
  const k = PERSPECTIVA / (PERSPECTIVA - rz);
  return { x: c.ax + px * k, y: c.ay + ry * k, k };
};

// Generador pseudoaleatorio determinista (cada fotograma igual en cada render).
export const azar = (semilla: number) => {
  let s = semilla >>> 0 || 1;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};
