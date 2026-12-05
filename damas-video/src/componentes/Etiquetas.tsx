import React from 'react';
import { C, COLOR_ETIQUETA, FUENTE } from '../estilo';
import { casillaXY, clamp, easeOutBack, easeOutQuint, proyectar, type Cam, type Linea } from '../linea.ts';

const mono: React.CSSProperties = { fontFamily: FUENTE, whiteSpace: 'pre' };

// El conector nace en el borde de la ficha, no en su centro: la letra de la
// ficha (b, n, B, N, x) es justo lo que la etiqueta explica y no se tapa.
const Chip: React.FC<{ x: number; y: number; ax0: number; ay0: number; borde: number; texto: string; color: string; v: number; escala: number }> = ({ x, y, ax0, ay0, borde, texto, color, v, escala }) => {
  const d = Math.hypot(x - ax0, y - ay0) || 1;
  const ax = ax0 + ((x - ax0) / d) * borde;
  const ay = ay0 + ((y - ay0) / d) * borde;
  const len = Math.max(0, d - borde);
  const ang = (Math.atan2(y - ay, x - ax) * 180) / Math.PI;
  return (
    <>
      <div style={{ position: 'absolute', left: ax, top: ay, width: len * v, height: 3, background: color, opacity: 0.85 * v, transformOrigin: '0 50%', transform: `rotate(${ang}deg)`, boxShadow: `0 0 8px ${color}` }} />
      <div style={{ position: 'absolute', left: ax - 6, top: ay - 6, width: 12, height: 12, borderRadius: '50%', background: color, boxShadow: `0 0 14px ${color}`, opacity: v }} />
      <div
        style={{
          ...mono,
          position: 'absolute',
          left: x,
          top: y,
          transform: `translate(-50%, -50%) scale(${escala})`,
          padding: '8px 18px 9px',
          borderRadius: 12,
          background: 'rgba(3,10,64,0.92)',
          border: `2.5px solid ${color}`,
          color,
          fontSize: 28,
          fontWeight: 800,
          boxShadow: `0 0 26px ${color}55, 0 12px 30px rgba(0,0,20,0.5)`,
          opacity: v,
        }}
      >
        {texto}
      </div>
    </>
  );
};

export const Etiquetas: React.FC<{ f: number; linea: Linea; cam: Cam }> = ({ f, linea, cam }) => {
  const nodos: React.ReactNode[] = [];
  linea.efectos.forEach((e, n) => {
    if (e.clase === 'etiqueta') {
      if (f < e.t0 || f > e.t1) return;
      const v = clamp((f - e.t0) / 10) * (1 - clamp((f - (e.t1 - 10)) / 10));
      const { x, y } = casillaXY(e.cas);
      const p = proyectar(cam, x, y, 14);
      nodos.push(
        <Chip key={n} ax0={p.x} ay0={p.y} borde={40 * p.k * cam.zoom} x={p.x + e.dx} y={p.y + e.dy} texto={e.texto} color={COLOR_ETIQUETA[e.color]} v={v} escala={0.85 + 0.15 * easeOutBack(clamp((f - e.t0) / 14), 2)} />,
      );
    }
    if (e.clase === 'rayos') {
      e.rayos.forEach((r, ri) => {
        if (!r.bloqueo) return;
        const tb = e.t0 + r.casillas.length * e.paso + 10 + ri * 12;
        if (f < tb || f > e.t1) return;
        const v = clamp((f - tb) / 10) * (1 - clamp((f - (e.t1 - 12)) / 12));
        const cs = r.bloqueo.casillas.map(casillaXY);
        const cx = cs.reduce((a, b) => a + b.x, 0) / cs.length;
        const cy = cs.reduce((a, b) => a + b.y, 0) / cs.length;
        const p = proyectar(cam, cx, cy, 14);
        const dy = ri === 0 ? -96 : -110;
        const dx = ri === 0 ? -70 : 90;
        nodos.push(<Chip key={`${n}-${ri}`} ax0={p.x} ay0={p.y} borde={0} x={p.x + dx} y={p.y + dy} texto={r.bloqueo.etiqueta} color={C.rojo} v={v} escala={0.85 + 0.15 * easeOutBack(clamp((f - tb) / 14), 2)} />);
      });
    }
  });
  return <>{nodos}</>;
};

// Contadores del arranque: se llenan a medida que caen las fichas.
export const Contadores: React.FC<{ f: number; linea: Linea }> = ({ f, linea }) => {
  const t0 = linea.t.contador0;
  const fin = linea.t.peon + 18;
  if (f < t0 - 10 || f > fin) return null;
  let blancas = 0;
  let negras = 0;
  for (const c of linea.cues) if (c.tipo === 'ficha' && c.t <= f) (c.v! % 2 === 0 ? blancas++ : negras++);
  const entra = easeOutQuint(clamp((f - t0 + 10) / 24));
  const sale = clamp((f - (fin - 18)) / 18);
  const bloque = (titulo: string, letra: string, n: number, color: string, x: number, lado: number) => (
    <div style={{ position: 'absolute', left: x, top: 380, width: 340, textAlign: 'center', opacity: entra * (1 - sale), transform: `translateX(${lado * (1 - entra) * 80 + lado * sale * 60}px)` }}>
      <div style={{ ...mono, fontSize: 30, fontWeight: 700, letterSpacing: '0.22em', color }}>{titulo}</div>
      <div style={{ ...mono, fontSize: 170, fontWeight: 800, lineHeight: 1.05, color, textShadow: `0 0 40px ${color}88` }}>{String(n).padStart(2, '0')}</div>
      <div style={{ ...mono, fontSize: 30, fontWeight: 700, color: 'rgba(246,248,255,0.75)' }}>
        fichas <span style={{ color }}>{letra}</span>
      </div>
    </div>
  );
  return (
    <>
      {bloque('BLANCAS', 'b', blancas, C.blanco, 90, -1)}
      {bloque('NEGRAS', 'n', negras, C.amarillo, 1490, 1)}
    </>
  );
};
