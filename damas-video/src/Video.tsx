import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame } from 'remotion';
import { Escena3D } from './componentes/Escena3D';
import { Contadores, Etiquetas } from './componentes/Etiquetas';
import { Fondo, Post } from './componentes/Fondo';
import { Consola, Titulares } from './componentes/Interfaz';
import { Cierre, Gancho, Tomas } from './componentes/Pantallas';
import partida from './datos/partida.json';
import { cargarFuentes } from './fuentes';
import { camaraEn, casillaXY, clamp, construirLinea, proyectar, type Partida } from './linea.ts';

cargarFuentes();
export const LINEA = construirLinea(partida as unknown as Partida);
// REMOTION_SIN_AUDIO=1 (npm run render:mudo) quita la pista: el video no depende del sonido.
export const CON_AUDIO = (process.env.REMOTION_SIN_AUDIO ?? '') === '';

// Sacudidas de cámara: impactos, el error rojo y la explosión inicial.
const sacudidas = (() => {
  const s: { t: number; amp: number; dur: number }[] = [{ t: LINEA.t.explosion, amp: 26, dur: 24 }];
  for (const e of LINEA.efectos) if (e.clase === 'impacto') s.push({ t: e.t, amp: 9 * e.fuerza, dur: 14 });
  for (const t of LINEA.tomas) if (t.clase === 'error') s.push({ t: t.t0, amp: 18, dur: 20 });
  return s;
})();

export const Video: React.FC = () => {
  const f = useCurrentFrame();
  const base = camaraEn(LINEA.camara, f);
  let sx = 0;
  let sy = 0;
  for (const s of sacudidas) {
    const dt = f - s.t;
    if (dt < 0 || dt > s.dur) continue;
    const a = s.amp * Math.pow(1 - dt / s.dur, 2);
    sx += a * Math.sin(dt * 2.7 + s.t);
    sy += a * Math.cos(dt * 3.3 + s.t * 0.7);
  }
  const cam = {
    ...base,
    ax: base.ax + sx,
    ay: base.ay + sy,
    rot: base.rot + Math.sin(f / 95) * 0.7,
    tilt: base.tilt + Math.sin(f / 73) * 0.6,
  };

  const victoria = LINEA.tomas.find((t) => t.clase === 'victoria');
  const origen = victoria && victoria.clase === 'victoria' ? (() => {
    const { x, y } = casillaXY(victoria.cas);
    return proyectar(camaraEn(LINEA.camara, victoria.t0), x, y, 12);
  })() : null;
  const enCierre = f >= LINEA.t.cierre;
  const desenfoque = enCierre ? `blur(${6 * clamp((f - LINEA.t.cierre) / 20)}px) brightness(0.62)` : undefined;

  return (
    <AbsoluteFill style={{ backgroundColor: '#030a40', overflow: 'hidden' }}>
      {CON_AUDIO && <Audio src={staticFile('sfx.wav')} />}
      <Fondo f={f} cam={cam} />
      <Escena3D f={f} linea={LINEA} cam={cam} filtro={desenfoque} />
      {!enCierre && <Etiquetas f={f} linea={LINEA} cam={cam} />}
      <Contadores f={f} linea={LINEA} />
      <Titulares f={f} linea={LINEA} />
      <Consola f={f} linea={LINEA} />
      <Tomas f={f} linea={LINEA} origenVictoria={origen} />
      <Cierre f={f} linea={LINEA} />
      <Gancho f={f} linea={LINEA} />
      <Post f={f} linea={LINEA} cam={cam} />
    </AbsoluteFill>
  );
};
