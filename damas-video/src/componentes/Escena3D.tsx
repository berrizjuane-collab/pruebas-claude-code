import React from 'react';
import { C } from '../estilo';
import { PERSPECTIVA, S, clamp, interpolar, poseEn, type Cam, type Linea } from '../linea.ts';
import { Efectos3D } from './Efectos3D';
import { Pieza } from './Pieza';
import { Tablero } from './Tablero';

const LADO = 8 * S;

export const Escena3D: React.FC<{ f: number; linea: Linea; cam: Cam; filtro?: string }> = ({ f, linea, cam, filtro }) => {
  const piezas: React.ReactNode[] = [];
  const girando: React.ReactNode[] = [];
  const estelas: React.ReactNode[] = [];
  const surcos: React.ReactNode[] = [];

  for (const [id, pista] of Object.entries(linea.pistas)) {
    const pose = poseEn(pista, f);
    if (!pose) continue;
    // Una ficha que gira como moneda deja de ser paralela al tablero: va en su
    // propio contexto 3D (ver Efectos3D) y se dibuja encima de la columna de luz.
    (pose.giro % 360 !== 0 ? girando : piezas).push(<Pieza key={id} pose={pose} f={f} />);

    // Estela: ecos de la ficha mientras se mueve (y un poco después).
    const s = pista.find((x) => x.estela && f > x.t0 && f < x.t1 + 10);
    if (s) {
      const fin = Math.min(f, s.t1);
      const ecos = 9;
      for (let k = 1; k <= ecos; k++) {
        const tk = fin - k * 1.6;
        if (tk <= s.t0) break;
        const p = (tk - s.t0) / (s.t1 - s.t0);
        const pe = interpolar(s, p);
        const desvanece = f > s.t1 ? 1 - (f - s.t1) / 10 : 1;
        estelas.push(<Pieza key={`${id}-eco${k}`} pose={pe} f={f} fantasma={0.34 * (1 - k / (ecos + 1)) * desvanece} />);
      }
      // surco de luz sobre el tablero, del origen a la posición actual
      const actual = interpolar(s, clamp((fin - s.t0) / (s.t1 - s.t0)));
      const op = f > s.t1 ? 1 - (f - s.t1) / 10 : 1;
      const color = s.curva === 'salto' ? C.amarillo : C.cian;
      surcos.push(
        <svg
          key={`${id}-surco`}
          width={LADO}
          height={LADO}
          viewBox={`${-LADO / 2} ${-LADO / 2} ${LADO} ${LADO}`}
          style={{ position: 'absolute', left: -LADO / 2, top: -LADO / 2, transform: 'translateZ(1.5px)', overflow: 'visible' }}
        >
          <defs>
            <linearGradient id={`g-${id}`} x1={s.de.x} y1={s.de.y} x2={actual.x} y2={actual.y} gradientUnits="userSpaceOnUse">
              <stop offset="0" stopColor={color} stopOpacity={0} />
              <stop offset="1" stopColor={color} stopOpacity={0.95} />
            </linearGradient>
          </defs>
          <line x1={s.de.x} y1={s.de.y} x2={actual.x} y2={actual.y} stroke={`url(#g-${id})`} strokeWidth={26} strokeLinecap="round" opacity={0.35 * op} />
          <line x1={s.de.x} y1={s.de.y} x2={actual.x} y2={actual.y} stroke={`url(#g-${id})`} strokeWidth={7} strokeLinecap="round" opacity={op} />
        </svg>,
      );
    }
  }

  const camara = `rotateX(${cam.tilt}deg) rotateZ(${cam.rot}deg) scale3d(${cam.zoom}, ${cam.zoom}, ${cam.zoom}) translate3d(${-cam.cx}px, ${-cam.cy}px, 0px)`;
  // Cada hijo con preserve-3d bajo un padre plano es un contexto 3D propio:
  // se ordenan por separado y se componen en orden del DOM.
  const capa = (contenido: React.ReactNode) => (
    <div style={{ position: 'absolute', left: cam.ax, top: cam.ay, width: 0, height: 0, transformStyle: 'preserve-3d', transform: camara }}>{contenido}</div>
  );

  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        perspective: PERSPECTIVA,
        perspectiveOrigin: `${cam.ax}px ${cam.ay}px`,
        filter: filtro,
      }}
    >
      {/* el tablero solo: sus casillas vuelan giradas durante el armado */}
      {capa(<Tablero f={f} armado={linea.armado} tMarco={linea.t.armadoFin - 30} />)}
      {capa(
        <>
          {surcos}
          <Efectos3D f={f} efectos={linea.efectos} capa="suelo" />
          {estelas}
          {piezas}
        </>,
      )}
      {capa(<Efectos3D f={f} efectos={linea.efectos} capa="aire" />)}
      {girando.length > 0 && capa(girando)}
    </div>
  );
};
