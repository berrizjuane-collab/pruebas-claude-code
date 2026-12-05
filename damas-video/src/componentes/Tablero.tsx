import React from 'react';
import { C, FUENTE } from '../estilo';
import { S, azar, casilla, clamp, easeOutBack, easeOutCubic, oscura } from '../linea.ts';

const PAD = 54; // marco alrededor de las 64 casillas
const LADO = 8 * S;
const ANCHO_MARCO = LADO + 2 * PAD;
const GROSOR_LOSA = 34;

// Desorden inicial de cada casilla (sale de la explosión del título).
const caos = Array.from({ length: 64 }, (_, i) => {
  const r = azar(1000 + i * 17);
  return {
    dx: (r() - 0.5) * 900,
    dy: (r() - 0.5) * 700 - 120,
    dz: 380 + r() * 520,
    rz: (r() - 0.5) * 340,
    rx: (r() - 0.5) * 160,
  };
});

const estiloCasilla = (clara: boolean): React.CSSProperties =>
  clara
    ? {
        background: 'linear-gradient(145deg, #ffeb6e 0%, #f5d23a 48%, #e3b925 100%)',
        boxShadow: 'inset 1.5px 1.5px 0 rgba(255,255,255,0.55), inset -2px -2px 0 rgba(120,80,0,0.28), 0 0 16px rgba(255,214,60,0.22)',
      }
    : {
        background: 'radial-gradient(circle at 50% 38%, #1a45ea 0%, #0c2bc0 62%, #081f9c 100%)',
        boxShadow: 'inset 0 0 0 1px rgba(80,140,255,0.18), inset 0 -3px 8px rgba(0,0,40,0.35)',
      };

export const Tablero: React.FC<{ f: number; armado: { cas: string; t: number }[]; tMarco: number }> = ({ f, armado, tMarco }) => {
  const marco = clamp((f - tMarco) / 24);
  const mapa = new Map(armado.map((a) => [a.cas, a.t]));

  const casillas: React.ReactNode[] = [];
  for (let fila = 0; fila < 8; fila++)
    for (let col = 0; col < 8; col++) {
      const cas = casilla(fila, col);
      const t = mapa.get(cas) ?? 0;
      if (f < t) continue;
      const p = clamp((f - t) / 22);
      const i = fila * 8 + col;
      const k = caos[i];
      const q = easeOutBack(p, 1.25);
      const qq = easeOutCubic(p);
      const clara = !oscura(fila, col);
      const x = (col - 4) * S;
      const y = (7 - fila - 4) * S;
      const tr =
        p >= 1
          ? `translate3d(${x}px, ${y}px, 0px)`
          : `translate3d(${x + k.dx * (1 - qq)}px, ${y + k.dy * (1 - qq)}px, ${k.dz * (1 - q)}px) rotateZ(${k.rz * (1 - qq)}deg) rotateX(${k.rx * (1 - qq)}deg) scale(${0.35 + 0.65 * qq})`;
      casillas.push(
        <div
          key={cas}
          style={{
            position: 'absolute',
            left: 0,
            top: 0,
            width: S,
            height: S,
            transform: tr,
            opacity: clamp(p * 4),
            ...estiloCasilla(clara),
          }}
        >
          {!clara && (
            <div
              style={{
                position: 'absolute',
                left: S / 2 - 4,
                top: S / 2 - 4,
                width: 8,
                height: 8,
                borderRadius: 2,
                background: C.gris,
                boxShadow: '0 0 6px rgba(143,154,196,0.6)',
                opacity: 0.85,
              }}
            />
          )}
        </div>,
      );
    }

  const etiqueta = (texto: string, x: number, y: number, key: string) => (
    <div
      key={key}
      style={{
        position: 'absolute',
        left: x - 20,
        top: y - 18,
        width: 40,
        height: 36,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        fontFamily: FUENTE,
        fontWeight: 700,
        fontSize: 26,
        color: C.blanco,
        opacity: 0.86 * marco,
        transform: 'translateZ(0.5px)',
        textShadow: '0 0 10px rgba(120,170,255,0.6)',
      }}
    >
      {texto}
    </div>
  );

  const etiquetas: React.ReactNode[] = [];
  for (let i = 0; i < 8; i++) {
    const cx = (i - 3.5) * S;
    const cy = (3.5 - i) * S;
    etiquetas.push(etiqueta(String.fromCharCode(65 + i), cx, -LADO / 2 - PAD / 2, `A${i}`));
    etiquetas.push(etiqueta(String.fromCharCode(97 + i), cx, LADO / 2 + PAD / 2, `a${i}`));
    etiquetas.push(etiqueta(String(i + 1), -LADO / 2 - PAD / 2, cy, `L${i}`));
    etiquetas.push(etiqueta(String(i + 1), LADO / 2 + PAD / 2, cy, `R${i}`));
  }

  const cara = (estilo: React.CSSProperties, key: string) => (
    <div key={key} style={{ position: 'absolute', background: 'linear-gradient(180deg, #0b2390 0%, #040c3e 100%)', opacity: marco, ...estilo }} />
  );

  return (
    <div style={{ position: 'absolute', left: 0, top: 0, transformStyle: 'preserve-3d' }}>
      {/* resplandor bajo el tablero */}
      <div
        style={{
          position: 'absolute',
          left: -ANCHO_MARCO * 0.85,
          top: -ANCHO_MARCO * 0.85,
          width: ANCHO_MARCO * 1.7,
          height: ANCHO_MARCO * 1.7,
          borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(40,110,255,0.42) 0%, rgba(20,60,220,0.18) 38%, rgba(0,0,0,0) 68%)',
          transform: `translateZ(${-GROSOR_LOSA - 2}px)`,
          opacity: marco,
        }}
      />
      {/* cantos de la losa */}
      {cara({ left: -ANCHO_MARCO / 2, top: ANCHO_MARCO / 2, width: ANCHO_MARCO, height: GROSOR_LOSA, transformOrigin: 'top center', transform: 'translateZ(-1px) rotateX(-90deg)' }, 'frente')}
      {cara({ left: -ANCHO_MARCO / 2, top: -ANCHO_MARCO / 2, width: ANCHO_MARCO, height: GROSOR_LOSA, transformOrigin: 'top center', transform: 'translateZ(-1px) rotateX(-90deg)' }, 'fondo')}
      {cara({ left: -ANCHO_MARCO / 2, top: -ANCHO_MARCO / 2, width: GROSOR_LOSA, height: ANCHO_MARCO, transformOrigin: 'left center', transform: 'translateZ(-1px) rotateY(90deg)' }, 'izq')}
      {cara({ left: ANCHO_MARCO / 2, top: -ANCHO_MARCO / 2, width: GROSOR_LOSA, height: ANCHO_MARCO, transformOrigin: 'left center', transform: 'translateZ(-1px) rotateY(90deg)' }, 'der')}
      {/* marco */}
      <div
        style={{
          position: 'absolute',
          left: -ANCHO_MARCO / 2,
          top: -ANCHO_MARCO / 2,
          width: ANCHO_MARCO,
          height: ANCHO_MARCO,
          borderRadius: 14,
          background: 'linear-gradient(160deg, #0d2496 0%, #071660 55%, #040d45 100%)',
          border: '2px solid rgba(94,242,255,0.45)',
          boxShadow: '0 0 70px rgba(40,120,255,0.45), inset 0 0 30px rgba(0,0,30,0.55)',
          transform: 'translateZ(-0.6px)',
          opacity: marco,
        }}
      />
      {/* filo luminoso de las casillas */}
      <div
        style={{
          position: 'absolute',
          left: -LADO / 2 - 4,
          top: -LADO / 2 - 4,
          width: LADO + 8,
          height: LADO + 8,
          borderRadius: 4,
          border: '2px solid rgba(255,225,77,0.55)',
          boxShadow: '0 0 22px rgba(255,225,77,0.35)',
          transform: 'translateZ(-0.3px)',
          opacity: marco,
        }}
      />
      {casillas}
      {etiquetas}
    </div>
  );
};
