import React from 'react';
import { ALTO, ANCHO, azar, casillaXY, clamp, proyectar, type Cam, type Linea } from '../linea.ts';

const lleno: React.CSSProperties = { position: 'absolute', left: 0, top: 0, width: ANCHO, height: ALTO };

const polvo = Array.from({ length: 46 }, (_, i) => {
  const r = azar(9000 + i * 7);
  return { x: r() * ANCHO, y: r() * ALTO, vx: (r() - 0.5) * 0.25, vy: -0.08 - r() * 0.3, tam: 3 + r() * 9, op: 0.15 + r() * 0.35, fase: r() * 6.28 };
});

// Fondo azul de consola (1F) con luz, rejilla de celdas y polvo en suspensión.
export const Fondo: React.FC<{ f: number; cam: Cam }> = ({ f, cam }) => {
  const px = (cam.ax - 960) * 0.05 + cam.rot * 2;
  return (
    <>
      <div style={{ ...lleno, background: 'radial-gradient(ellipse 75% 85% at 62% 45%, #1440d8 0%, #0b25aa 34%, #071a7c 62%, #030b44 100%)' }} />
      <div
        style={{
          ...lleno,
          backgroundImage: 'radial-gradient(circle, rgba(150,175,255,0.22) 1.5px, transparent 2px)',
          backgroundSize: '30px 30px',
          backgroundPosition: `${px}px ${cam.tilt * 1.5}px`,
          maskImage: 'radial-gradient(ellipse 70% 70% at 60% 50%, black 0%, transparent 85%)',
          WebkitMaskImage: 'radial-gradient(ellipse 70% 70% at 60% 50%, black 0%, transparent 85%)',
          opacity: 0.55,
        }}
      />
      <div
        style={{
          ...lleno,
          background: `linear-gradient(${112 + Math.sin(f / 140) * 6}deg, rgba(120,190,255,0) 30%, rgba(120,190,255,0.09) 46%, rgba(120,190,255,0) 58%)`,
        }}
      />
      {polvo.map((p, i) => {
        const x = (((p.x + p.vx * f + Math.sin(f / 80 + p.fase) * 20 - px * 2) % ANCHO) + ANCHO) % ANCHO;
        const y = (((p.y + p.vy * f) % ALTO) + ALTO) % ALTO;
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: x,
              top: y,
              width: p.tam,
              height: p.tam,
              borderRadius: '50%',
              background: 'radial-gradient(circle, rgba(190,220,255,0.9) 0%, rgba(190,220,255,0) 70%)',
              opacity: p.op * (0.6 + 0.4 * Math.sin(f / 30 + p.fase)),
            }}
          />
        );
      })}
    </>
  );
};

// Viñeta, líneas de monitor y destellos. Los destellos son luz que nace en la
// casilla del evento (mezcla «screen»): iluminan sin lavar la imagen a gris.
export const Post: React.FC<{ f: number; linea: Linea; cam: Cam }> = ({ f, linea, cam }) => {
  const luces: React.ReactNode[] = [];
  linea.efectos.forEach((e, n) => {
    let a = 0;
    let cas = '';
    let color = '';
    let radio = 0;
    if (e.clase === 'impacto' && f >= e.t && f < e.t + 10) {
      a = 0.32 * e.fuerza * (1 - (f - e.t) / 10);
      cas = e.cas;
      color = '255,170,185';
      radio = 520;
    }
    if (e.clase === 'corona' && f >= e.t0 + 8 && f < e.t0 + 40) {
      const q = (f - e.t0 - 8) / 32;
      a = 0.75 * Math.min(1, q * 6) * (1 - q) * (1 - q);
      cas = e.cas;
      color = '190,250,255';
      radio = 900;
    }
    if (a <= 0) return;
    const { x, y } = casillaXY(cas);
    const p = proyectar(cam, x, y, 30);
    luces.push(
      <div
        key={n}
        style={{
          ...lleno,
          mixBlendMode: 'screen',
          opacity: clamp(a),
          background: `radial-gradient(circle ${radio}px at ${p.x}px ${p.y}px, rgba(${color},1) 0%, rgba(${color},0.45) 25%, rgba(${color},0) 100%)`,
        }}
      />,
    );
  });
  return (
    <>
      <div style={{ ...lleno, background: 'radial-gradient(ellipse 80% 80% at 50% 50%, rgba(0,0,0,0) 55%, rgba(0,2,25,0.55) 100%)' }} />
      <div style={{ ...lleno, background: 'repeating-linear-gradient(0deg, rgba(0,0,30,0.07) 0px, rgba(0,0,30,0.07) 1px, transparent 1px, transparent 4px)' }} />
      {luces}
    </>
  );
};
