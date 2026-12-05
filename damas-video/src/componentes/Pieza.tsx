import React from 'react';
import { C, FICHA, FUENTE } from '../estilo';
import { LETRA, type Pose } from '../linea.ts';

export const D = 72; // diámetro de la ficha
const GROSOR = 12;
const CAPAS = 6;

const disco = (d: number): React.CSSProperties => ({
  position: 'absolute',
  left: -d / 2,
  top: -d / 2,
  width: d,
  height: d,
  borderRadius: '50%',
});

// Una ficha en el espacio del tablero. «fantasma» dibuja sólo la cara,
// translúcida, para la estela de movimiento.
export const Pieza: React.FC<{ pose: Pose; f: number; fantasma?: number }> = ({ pose, f, fantasma }) => {
  const [luz, base, sombra, canto, halo] = FICHA[pose.tipo];
  const dama = pose.tipo >= 3;
  const marcada = pose.marcada;
  const op = pose.op * (fantasma ?? 1) * (marcada ? 0.42 : 1);
  if (pose.op * (fantasma ?? 1) <= 0.004) return null;
  const z = Math.max(pose.z, -40);
  const pulso = 0.5 + 0.5 * Math.sin(f / 5);
  const letraColor = pose.tipo === 4 ? '#fff4f5' : '#071a6e';

  return (
    <div style={{ position: 'absolute', left: 0, top: 0, transformStyle: 'preserve-3d', transform: `translate3d(${pose.x}px, ${pose.y}px, 0px)` }}>
      {!fantasma && (
        <div
          style={{
            ...disco(D * 1.25),
            background: 'radial-gradient(circle, rgba(0,3,30,0.72) 0%, rgba(0,3,30,0.35) 45%, rgba(0,3,30,0) 70%)',
            transform: `translate3d(${z * 0.18}px, ${z * 0.22}px, 0.6px) scale(${1 + Math.max(0, z) / 260})`,
            opacity: pose.op * Math.max(0.25, 1 - Math.max(0, z) / 300),
          }}
        />
      )}
      {marcada && !fantasma && (
        <div
          style={{
            ...disco(D + 14),
            border: `3px solid ${C.rojo}`,
            boxShadow: `0 0 ${18 + 14 * pulso}px rgba(255,68,88,0.8), inset 0 0 18px rgba(255,68,88,0.6)`,
            transform: 'translateZ(0.9px)',
            opacity: pose.op,
          }}
        />
      )}
      <div
        style={{
          position: 'absolute',
          left: 0,
          top: 0,
          transformStyle: 'preserve-3d',
          transform: `translateZ(${z}px) rotateY(${pose.giro}deg) scale3d(${pose.esc}, ${pose.esc}, ${pose.esc})`,
        }}
      >
        {!fantasma &&
          Array.from({ length: CAPAS }).map((_, i) => (
            <div
              key={i}
              style={{
                ...disco(D),
                background: i === 0 ? '#020725' : canto,
                transform: `translateZ(${(i * GROSOR) / CAPAS}px)`,
                opacity: op,
              }}
            />
          ))}
        <div
          style={{
            ...disco(D),
            transform: `translateZ(${GROSOR}px)`,
            opacity: op,
            background: `radial-gradient(circle at 36% 30%, ${luz} 0%, ${base} 44%, ${sombra} 100%)`,
            boxShadow: `inset 0 0 0 3px ${sombra}, inset 0 -6px 10px rgba(0,0,0,0.25), 0 0 ${dama ? 34 : 22}px ${halo}`,
            filter: marcada ? 'saturate(0.35) brightness(0.7)' : undefined,
          }}
        >
          <div style={{ position: 'absolute', inset: 9, borderRadius: '50%', border: '2px solid rgba(0,10,60,0.2)' }} />
          {dama && <div style={{ position: 'absolute', inset: 4, borderRadius: '50%', border: '2px solid rgba(255,255,255,0.75)' }} />}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontFamily: FUENTE,
              fontWeight: 800,
              fontSize: dama ? 42 : 40,
              lineHeight: 1,
              color: letraColor,
              paddingBottom: 4,
              textShadow: '0 1px 0 rgba(255,255,255,0.35)',
            }}
          >
            {LETRA[pose.tipo]}
          </div>
        </div>
        {dama && !marcada && (
          <div
            style={{
              ...disco(D + 18),
              transform: `translateZ(${GROSOR + 1.5}px) rotateZ(${f * 1.6}deg)`,
              border: `2.5px dashed ${base}`,
              opacity: op * (0.65 + 0.35 * pulso),
              boxShadow: `0 0 18px ${halo}`,
            }}
          />
        )}
        {marcada && (
          <div
            style={{
              position: 'absolute',
              left: -40,
              top: -44,
              width: 80,
              height: 80,
              transform: `translateZ(${GROSOR + 3}px)`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontFamily: FUENTE,
              fontWeight: 800,
              fontSize: 70,
              color: C.rojo,
              opacity: pose.op * (fantasma ?? 1),
              textShadow: `0 0 ${14 + 12 * pulso}px rgba(255,68,88,0.95), 0 0 2px #fff`,
            }}
          >
            x
          </div>
        )}
      </div>
    </div>
  );
};
