import React from 'react';
import { EQUIPO, MATERIA } from '../creditos';
import { C, FUENTE } from '../estilo';
import { ALTO, ANCHO, azar, clamp, easeInCubic, easeInOutCubic, easeOutCubic, easeOutQuint, type Linea, type Toma } from '../linea.ts';
import { Cursor } from './Interfaz';

const mono: React.CSSProperties = { fontFamily: FUENTE, whiteSpace: 'pre' };
const lleno: React.CSSProperties = { position: 'absolute', left: 0, top: 0, width: ANCHO, height: ALTO };

const Codigo: React.FC<{ texto: string; op: number }> = ({ texto, op }) => (
  <div style={{ ...mono, position: 'absolute', left: 60, top: 48, fontSize: 24, color: 'rgba(255,255,255,0.8)', opacity: op, padding: '6px 14px', border: '1.5px solid rgba(255,255,255,0.45)', borderRadius: 8 }}>{texto}</div>
);

// ------------------------------------------------------------------ GANCHO
const TITULO = 'DAMAS ESPAÑOLAS';
const T_TAM = 128;
const T_ANCHO = TITULO.length * T_TAM * 0.6;
const T_X = (ANCHO - T_ANCHO) / 2;
const T_Y = 470;

const chispas = Array.from({ length: 170 }, (_, i) => {
  const r = azar(77 + i * 13);
  const x = T_X + r() * T_ANCHO;
  const y = T_Y + 20 + r() * (T_TAM * 0.8);
  const ang = Math.atan2(y - 540, x - 960) + (r() - 0.5) * 1.2;
  const vel = 500 + r() * 1300;
  return { x, y, ang, vel, tam: 4 + Math.floor(r() * 4) * 3, col: [C.amarillo, C.cian, '#ffffff', C.amarillo][Math.floor(r() * 4)], vida: 30 + r() * 40 };
});
const letras = TITULO.split('').map((ch, i) => {
  const r = azar(500 + i * 29);
  const cx = T_X + (i + 0.5) * T_TAM * 0.6;
  return { ch, cx, vx: (cx - 960) * (2.2 + r() * 1.5) + (r() - 0.5) * 600, vy: (r() - 0.6) * 1100, rot: (r() - 0.5) * 900, esc: 1.6 + r() * 2.2 };
});

export const Gancho: React.FC<{ f: number; linea: Linea }> = ({ f, linea }) => {
  const E = linea.t.explosion;
  if (f > E + 80) return null;
  const tc = linea.t.consolaTeclea;
  const tt = linea.t.tituloTeclea;
  const ritmo = linea.t.tituloRitmo;
  const cmd = 'damas.exe'.slice(0, clamp(Math.floor((f - tc) / 3) + 1, 0, 9));
  const nTitulo = f < tt ? 0 : Math.min(TITULO.length, Math.floor((f - tt) / ritmo) + 1);
  const dt = f - E;
  const R = dt < 0 ? 0 : 60 + 1400 * easeOutCubic(clamp(dt / 24));
  const negro = dt < 26;

  return (
    <>
      {negro && (
        <div
          style={{
            ...lleno,
            background: `radial-gradient(ellipse at 50% 48%, #15161c 0%, ${C.negroConsola} 60%, #020203 100%)`,
            maskImage: dt >= 0 ? `radial-gradient(circle at 50% 52%, transparent ${R}px, black ${R + 80}px)` : undefined,
            WebkitMaskImage: dt >= 0 ? `radial-gradient(circle at 50% 52%, transparent ${R}px, black ${R + 80}px)` : undefined,
          }}
        >
          <div style={{ ...mono, position: 'absolute', left: 64, top: 58, fontSize: 30, color: C.grisConsola, opacity: dt < 0 ? 1 : 1 - clamp(dt / 10) }}>
            {'C:\\UCAB\\damas> '}
            {f >= tc ? cmd : ''}
            {f < tt && <Cursor f={f} tam={30} color={C.grisConsola} fijo={f >= tc && f < tc + 27} />}
          </div>
        </div>
      )}
      {dt < 0 && (
        <div style={{ ...mono, position: 'absolute', left: T_X, top: T_Y, fontSize: T_TAM, fontWeight: 800, lineHeight: 1.2, color: '#eef0f6', textShadow: '0 0 30px rgba(220,230,255,0.35)' }}>
          {TITULO.slice(0, nTitulo)}
          <Cursor f={f} tam={T_TAM} color="#eef0f6" fijo={nTitulo > 0 && nTitulo < TITULO.length} />
        </div>
      )}
      {dt >= 0 &&
        letras.map((l, i) => {
          const p = dt / 60;
          if (p > 0.75) return null;
          return (
            <div
              key={i}
              style={{
                ...mono,
                position: 'absolute',
                left: l.cx - T_TAM * 0.3,
                top: T_Y,
                fontSize: T_TAM,
                fontWeight: 800,
                lineHeight: 1.2,
                color: i % 3 === 0 ? C.cian : C.amarillo,
                textShadow: `0 0 40px ${i % 3 === 0 ? C.cian : C.amarillo}`,
                transform: `translate(${l.vx * easeOutCubic(p)}px, ${l.vy * easeOutCubic(p)}px) rotate(${l.rot * p}deg) scale(${1 + (l.esc - 1) * easeOutCubic(p)})`,
                opacity: 1 - easeInCubic(clamp(p / 0.75)),
                filter: `blur(${p * 14}px)`,
              }}
            >
              {l.ch}
            </div>
          );
        })}
      {dt >= 0 && dt < 80 &&
        chispas.map((c, i) => {
          if (dt > c.vida) return null;
          const p = dt / c.vida;
          const d = c.vel * (1 - Math.pow(1 - clamp(dt / 60), 3)) * 0.55;
          return (
            <div
              key={i}
              style={{
                position: 'absolute',
                left: c.x + Math.cos(c.ang) * d,
                top: c.y + Math.sin(c.ang) * d + 120 * p * p,
                width: c.tam,
                height: c.tam,
                background: c.col,
                boxShadow: `0 0 12px ${c.col}`,
                opacity: 1 - easeInCubic(p),
              }}
            />
          );
        })}
      {dt >= 0 && dt < 44 && (
        <div style={{ position: 'absolute', left: 960, top: 560, width: 0, height: 0 }}>
          {[0, 8].map((k) => {
            const p = clamp((dt - k) / 36);
            if (p <= 0 || p >= 1) return null;
            const r = 40 + 1300 * easeOutCubic(p);
            return (
              <div
                key={k}
                style={{
                  position: 'absolute',
                  left: -r,
                  top: -r,
                  width: 2 * r,
                  height: 2 * r,
                  borderRadius: '50%',
                  border: `${(k ? 4 : 10) * (1 - p) + 1}px solid ${k ? C.amarillo : C.cian}`,
                  boxShadow: `0 0 40px ${C.cian}, inset 0 0 40px ${C.cian}`,
                  opacity: 1 - p,
                }}
              />
            );
          })}
        </div>
      )}
      {dt >= 0 && dt < 10 && <div style={{ ...lleno, background: 'radial-gradient(circle at 50% 52%, rgba(242,254,255,1) 0%, rgba(143,244,255,0.75) 22%, rgba(94,242,255,0.18) 48%, rgba(94,242,255,0) 70%)', opacity: easeInCubic(1 - dt / 10) }} />}
    </>
  );
};

// ------------------------------------------------------------------ TOMAS
export const Tomas: React.FC<{ f: number; linea: Linea; origenVictoria: { x: number; y: number } | null }> = ({ f, linea, origenVictoria }) => {
  const nodos: React.ReactNode[] = [];
  linea.tomas.forEach((t: Toma, i) => {
    if (f < t.t0 || f > t.t1) return;
    const dt = f - t.t0;
    if (t.clase === 'error') {
      // system("color 4F"): toda la consola se vuelve roja de golpe.
      const salida = clamp((f - (t.t1 - 10)) / 10);
      const glitch = dt < 6 ? (dt % 2 === 0 ? 1 : -1) * (6 - dt) * 4 : 0;
      nodos.push(
        <div key={i} style={{ ...lleno, clipPath: `inset(${easeInCubic(salida) * 100}% 0 0 0)` }}>
          <div style={{ ...lleno, background: `radial-gradient(ellipse at 50% 45%, #e0232f 0%, ${C.rojoError} 55%, #7a0a13 100%)`, opacity: 0.95 }} />
          {dt < 6 &&
            [0, 1, 2, 3].map((k) => (
              <div key={k} style={{ position: 'absolute', left: glitch * (k % 2 ? 1 : -1.5), top: 200 + k * 190, width: ANCHO, height: 60 + k * 12, background: k % 2 ? 'rgba(255,255,255,0.22)' : 'rgba(80,0,10,0.5)' }} />
            ))}
          <Codigo texto={'system("color 4F")'} op={clamp(dt / 8)} />
          <div style={{ position: 'absolute', left: 0, top: 360, width: ANCHO, textAlign: 'center', transform: `translateX(${glitch}px)` }}>
            {t.lineas.map((l, k) => (
              <div key={k} style={{ ...mono, fontSize: 76, fontWeight: 800, lineHeight: '100px', color: '#ffffff', textShadow: '0 0 30px rgba(255,255,255,0.45), 4px 0 0 rgba(0,255,255,0.25), -4px 0 0 rgba(255,0,60,0.3)' }}>
                {l}
              </div>
            ))}
            <div style={{ ...mono, marginTop: 48, fontSize: 32, color: 'rgba(255,255,255,0.9)', opacity: clamp((dt - 14) / 8) }}>
              Presione una tecla para continuar . . . <Cursor f={f} tam={32} />
            </div>
          </div>
        </div>,
      );
    } else {
      // system("color 2F"): la victoria inunda la pantalla desde la última captura.
      const o = origenVictoria ?? { x: 960, y: 540 };
      const R = 2400 * easeInOutCubic(clamp(dt / 30));
      const texto = t.texto;
      const n = Math.min(texto.length, Math.max(0, Math.floor((dt - 16) / 2) + 1));
      const r = azar(4242);
      const confeti = Array.from({ length: 150 }, (_, k) => {
        const x0 = r() * ANCHO;
        const vel = 260 + r() * 420;
        const inicio = 8 + r() * 70;
        const vaiven = 30 + r() * 60;
        const fase = r() * 6.28;
        const tam = 8 + Math.floor(r() * 3) * 5;
        const col = [C.blanco, C.amarillo, C.cian, C.verdeAviso, C.blanco][Math.floor(r() * 5)];
        const tt = (dt - inicio) / 60;
        if (tt < 0) return null;
        const y = -40 + vel * tt;
        if (y > ALTO + 40) return null;
        return (
          <div
            key={k}
            style={{
              position: 'absolute',
              left: x0 + Math.sin(tt * 3 + fase) * vaiven,
              top: y,
              width: tam,
              height: tam * (0.5 + 0.5 * Math.abs(Math.cos(tt * 5 + fase))),
              background: col,
              boxShadow: `0 0 10px ${col}`,
              transform: `rotate(${tt * 260 + fase * 50}deg)`,
              opacity: 0.95,
            }}
          />
        );
      });
      // Al empezar el cierre, la misma línea que baja y descubre el menú
      // se lleva el verde: no hay corte seco entre las dos pantallas.
      const barreCierre = easeInOutCubic(clamp((f - linea.t.cierre) / 22)) * ALTO;
      nodos.push(
        <div key={i} style={{ ...lleno, clipPath: `inset(${barreCierre}px 0 0 0)` }}>
        <div style={{ ...lleno, clipPath: `circle(${R}px at ${o.x}px ${o.y}px)` }}>
          <div style={{ ...lleno, background: `radial-gradient(ellipse at 50% 48%, #1fc35e 0%, ${C.verdeExito} 50%, #075c26 100%)` }} />
          <div style={{ ...lleno, background: 'repeating-linear-gradient(0deg, rgba(0,0,0,0.05) 0px, rgba(0,0,0,0.05) 2px, transparent 2px, transparent 5px)' }} />
          {confeti}
          <Codigo texto={'system("color 2F")'} op={clamp((dt - 10) / 10)} />
          <div style={{ position: 'absolute', left: 0, top: 400, width: ANCHO, textAlign: 'center' }}>
            <div style={{ ...mono, fontSize: 84, fontWeight: 800, color: '#ffffff', textShadow: '0 0 40px rgba(255,255,255,0.55), 0 6px 0 rgba(0,60,20,0.5)' }}>
              {texto.slice(0, n)}
              {n < texto.length && <Cursor f={f} tam={84} fijo />}
            </div>
            <div style={{ ...mono, marginTop: 56, fontSize: 32, color: 'rgba(255,255,255,0.9)', opacity: clamp((dt - 80) / 10) }}>
              Presione una tecla para continuar . . . <Cursor f={f} tam={32} />
            </div>
          </div>
        </div>
        </div>,
      );
    }
  });
  return <>{nodos}</>;
};

// ------------------------------------------------------------------ CIERRE
export const Cierre: React.FC<{ f: number; linea: Linea }> = ({ f, linea }) => {
  const t0 = linea.t.cierre;
  if (f < t0) return null;
  const dt = f - t0;
  const barre = easeInOutCubic(clamp(dt / 22));
  const lineaY = barre * ALTO;
  const filas: { texto: string; tam: number; peso: number; color: string; alto: number; cursor?: boolean; antes?: number }[] = [
    { texto: '==================================', tam: 46, peso: 700, color: C.cian, alto: 58 },
    { texto: 'DAMAS ESPAÑOLAS', tam: 112, peso: 800, color: C.cian, alto: 132 },
    { texto: '==================================', tam: 46, peso: 700, color: C.cian, alto: 58 },
    { texto: '1. Jugar Damas', tam: 36, peso: 700, color: C.amarillo, alto: 52, antes: 34 },
    { texto: '2. Salir', tam: 36, peso: 700, color: C.amarillo, alto: 52 },
    { texto: 'Elige una opción: ', tam: 36, peso: 700, color: C.amarillo, alto: 52, cursor: true },
    { texto: MATERIA, tam: 40, peso: 800, color: C.blanco, alto: 58, antes: 50 },
    { texto: 'Equipo: ' + EQUIPO.join(' · '), tam: 30, peso: 600, color: C.amarillo, alto: 44 },
  ];
  const total = filas.reduce((a, r) => a + r.alto + (r.antes ?? 0), 0);
  let y = (ALTO - total) / 2 - 10;
  return (
    <div style={{ ...lleno, clipPath: `inset(0 0 ${100 - barre * 100}% 0)` }}>
      <div style={{ ...lleno, background: 'radial-gradient(ellipse at 50% 45%, rgba(16,52,220,0.55) 0%, rgba(6,22,130,0.72) 55%, rgba(2,8,60,0.92) 100%)' }} />
      <Codigo texto={'system("color 1E")'} op={clamp((dt - 10) / 10)} />
      {filas.map((r, i) => {
        y += r.antes ?? 0;
        const top = y;
        y += r.alto;
        const ti = 14 + i * 5 + (i >= 6 ? 16 : 0);
        const p = easeOutQuint(clamp((dt - ti) / 20));
        const destello = 1 - clamp((dt - ti) / 16);
        return (
          <div
            key={i}
            style={{
              ...mono,
              position: 'absolute',
              left: 0,
              top,
              width: ANCHO,
              textAlign: 'center',
              fontSize: r.tam,
              fontWeight: r.peso,
              lineHeight: `${r.alto}px`,
              color: r.color,
              opacity: p,
              transform: `translateY(${(1 - p) * 26}px)`,
              textShadow: `0 0 ${18 + 30 * destello}px ${r.color}${i < 3 ? 'aa' : '66'}`,
            }}
          >
            {i >= 3 && i <= 5 ? <span style={{ display: 'inline-block', width: 560, textAlign: 'left' }}>{r.texto}{r.cursor && <Cursor f={f} tam={36} color={C.amarillo} />}</span> : r.texto}
          </div>
        );
      })}
      {dt < 26 && <div style={{ position: 'absolute', left: 0, top: lineaY - 3, width: ANCHO, height: 6, background: '#f0fdff', boxShadow: '0 0 30px #5ef2ff, 0 0 80px #5ef2ff' }} />}
    </div>
  );
};
