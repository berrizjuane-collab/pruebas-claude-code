import React from 'react';
import { C } from '../estilo';
import { S, azar, casillaXY, clamp, easeInCubic, easeOutBack, easeOutCubic, type Efecto } from '../linea.ts';

const LADO = 8 * S;
const abs: React.CSSProperties = { position: 'absolute', left: 0, top: 0 };

// Aparece en [t0, t0+entra] y se va en [t1-sale, t1].
const vida = (f: number, t0: number, t1: number, entra = 10, sale = 10) =>
  clamp((f - t0) / entra) * (1 - clamp((f - (t1 - sale)) / sale));

const Cuadro: React.FC<{ cas: string; z?: number; children?: React.ReactNode; style?: React.CSSProperties }> = ({ cas, z = 1, children, style }) => {
  const { x, y } = casillaXY(cas);
  return (
    <div style={{ ...abs, width: S, height: S, transform: `translate3d(${x - S / 2}px, ${y - S / 2}px, ${z}px)`, ...style }}>{children}</div>
  );
};

const Equis: React.FC<{ tam: number; color: string; grosor?: number }> = ({ tam, color, grosor = 9 }) => (
  <div style={{ position: 'absolute', left: '50%', top: '50%', width: 0, height: 0 }}>
    {[45, -45].map((r) => (
      <div
        key={r}
        style={{
          position: 'absolute',
          left: -tam / 2,
          top: -grosor / 2,
          width: tam,
          height: grosor,
          borderRadius: grosor,
          background: color,
          boxShadow: `0 0 16px ${color}`,
          transform: `rotate(${r}deg)`,
        }}
      />
    ))}
  </div>
);

// Un plano SVG del tamaño del tablero, apoyado sobre él.
const PlanoSVG: React.FC<{ z?: number; children: React.ReactNode }> = ({ z = 2, children }) => (
  <svg
    width={LADO}
    height={LADO}
    viewBox={`${-LADO / 2} ${-LADO / 2} ${LADO} ${LADO}`}
    style={{ ...abs, left: -LADO / 2, top: -LADO / 2, transform: `translateZ(${z}px)`, overflow: 'visible' }}
  >
    {children}
  </svg>
);

const colorDe = (c: string) => (c === 'rojo' ? C.rojo : C.cian);

// Dos capas: «suelo» (planos paralelos al tablero) y «aire» (planos verticales o
// inclinados). Chrome ordena cada contexto 3D con un árbol BSP que parte los
// planos por su extensión infinita; si un plano vertical comparte contexto con
// las fichas, corta sus caras y las letras parpadean. Por eso el aire va aparte.
export const Efectos3D: React.FC<{ f: number; efectos: Efecto[]; capa: 'suelo' | 'aire' }> = ({ f, efectos, capa }) => {
  const suelo: React.ReactNode[] = [];
  const aire: React.ReactNode[] = [];
  const nodos = suelo;
  efectos.forEach((e, n) => {
    const key = `e${n}`;
    switch (e.clase) {
      case 'destinos': {
        if (f < e.t0 || f > e.t1) break;
        const v = vida(f, e.t0, e.t1, 12, 12);
        const o = casillaXY(e.desde);
        e.casillas.forEach((cas, i) => {
          const p = clamp((f - e.t0 - i * 3) / 14);
          const s = 0.6 + 0.4 * easeOutBack(p, 2);
          const pulso = 0.5 + 0.5 * Math.sin((f - e.t0) / 6 + i);
          nodos.push(
            <Cuadro key={`${key}-${cas}`} cas={cas} z={1.2}>
              <div
                style={{
                  position: 'absolute',
                  inset: 5,
                  borderRadius: 10,
                  border: `4px solid ${C.cian}`,
                  background: `rgba(94,242,255,${0.16 + 0.14 * pulso})`,
                  boxShadow: `0 0 ${16 + 12 * pulso}px rgba(94,242,255,0.85), inset 0 0 18px rgba(94,242,255,0.55)`,
                  transform: `scale(${s})`,
                  opacity: v * clamp(p * 3),
                }}
              />
              <div
                style={{
                  position: 'absolute',
                  left: S / 2 - 9,
                  top: S / 2 - 9,
                  width: 18,
                  height: 18,
                  borderRadius: '50%',
                  background: C.cian,
                  boxShadow: '0 0 14px #5ef2ff',
                  opacity: v * clamp(p * 3),
                }}
              />
            </Cuadro>,
          );
        });
        if (e.flechas)
          nodos.push(
            <PlanoSVG key={`${key}-fl`} z={2.5}>
              <defs>
                <marker id={`punta${n}`} viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4.2" markerHeight="4.2" orient="auto-start-reverse">
                  <path d="M0,0 L10,5 L0,10 z" fill={C.cian} />
                </marker>
              </defs>
              {e.casillas.map((cas, i) => {
                const d = casillaXY(cas);
                const len = Math.hypot(d.x - o.x, d.y - o.y) - 30;
                const ux = (d.x - o.x) / Math.hypot(d.x - o.x, d.y - o.y);
                const uy = (d.y - o.y) / Math.hypot(d.x - o.x, d.y - o.y);
                const p = easeOutCubic(clamp((f - e.t0 - 4 - i * 4) / 16));
                const x0 = o.x + ux * 38;
                const y0 = o.y + uy * 38;
                return (
                  <g key={cas} opacity={v}>
                    <line x1={x0} y1={y0} x2={x0 + ux * (len - 8) * p} y2={y0 + uy * (len - 8) * p} stroke="rgba(94,242,255,0.35)" strokeWidth={16} strokeLinecap="round" />
                    <line x1={x0} y1={y0} x2={x0 + ux * (len - 8) * p} y2={y0 + uy * (len - 8) * p} stroke={C.cian} strokeWidth={6} strokeLinecap="round" markerEnd={p > 0.6 ? `url(#punta${n})` : undefined} />
                  </g>
                );
              })}
            </PlanoSVG>,
          );
        break;
      }
      case 'seleccion': {
        if (f < e.t0 || f > e.t1) break;
        const v = vida(f, e.t0, e.t1, 10, 10);
        const pulso = 0.5 + 0.5 * Math.sin((f - e.t0) / 5);
        nodos.push(
          <Cuadro key={key} cas={e.cas} z={1.4}>
            <div
              style={{
                position: 'absolute',
                inset: -4,
                borderRadius: '50%',
                border: `4px dashed ${C.cian}`,
                transform: `rotate(${(f - e.t0) * 2.2}deg) scale(${0.9 + 0.06 * pulso})`,
                opacity: v,
                boxShadow: `0 0 22px rgba(94,242,255,0.7)`,
              }}
            />
          </Cuadro>,
        );
        break;
      }
      case 'objetivo': {
        if (f < e.t0 || f > e.t1) break;
        const v = vida(f, e.t0, e.t1, 8, 8);
        const pulso = 0.5 + 0.5 * Math.sin((f - e.t0) / 4);
        nodos.push(
          <Cuadro key={key} cas={e.cas} z={16}>
            <div style={{ position: 'absolute', inset: -6, opacity: v, transform: `scale(${1.04 + 0.1 * pulso})` }}>
              <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', border: `5px solid ${C.rojo}`, boxShadow: `0 0 26px rgba(255,68,88,0.9)` }} />
              {[0, 90, 180, 270].map((r) => (
                <div key={r} style={{ position: 'absolute', left: '50%', top: '50%', width: 0, height: 0, transform: `rotate(${r}deg)` }}>
                  <div style={{ position: 'absolute', left: -3, top: -(S / 2 + 18), width: 6, height: 20, borderRadius: 3, background: C.rojo }} />
                </div>
              ))}
            </div>
          </Cuadro>,
        );
        break;
      }
      case 'rayos': {
        if (f < e.t0 || f > e.t1) break;
        const v = vida(f, e.t0, e.t1, 6, 14);
        const o = casillaXY(e.desde);
        e.rayos.forEach((r, ri) => {
          const todos = r.casillas.length;
          r.casillas.forEach((cas, k) => {
            const tk = e.t0 + k * e.paso;
            if (f < tk) return;
            const p = clamp((f - tk) / 10);
            const destello = 1 - easeOutCubic(clamp((f - tk) / 22));
            nodos.push(
              <Cuadro key={`${key}-${ri}-${cas}`} cas={cas} z={1.1}>
                <div
                  style={{
                    position: 'absolute',
                    inset: 4,
                    borderRadius: 8,
                    border: `3px solid ${C.cian}`,
                    background: `rgba(94,242,255,${0.2 + 0.5 * destello})`,
                    boxShadow: `0 0 ${14 + 26 * destello}px rgba(94,242,255,0.9)`,
                    opacity: v * clamp(p * 2),
                  }}
                />
              </Cuadro>,
            );
          });
          // haz de luz hasta la última casilla encendida
          const enc = Math.min(todos, Math.floor((f - e.t0) / e.paso) + 1);
          const parcial = clamp(((f - e.t0) % e.paso) / e.paso);
          if (todos > 0 && enc > 0) {
            const ult = casillaXY(r.casillas[enc - 1]);
            const sig = enc < todos ? casillaXY(r.casillas[enc]) : ult;
            const fx = ult.x + (sig.x - ult.x) * (enc < todos ? parcial : 0);
            const fy = ult.y + (sig.y - ult.y) * (enc < todos ? parcial : 0);
            nodos.push(
              <PlanoSVG key={`${key}-haz${ri}`} z={2.2}>
                <line x1={o.x} y1={o.y} x2={fx} y2={fy} stroke="rgba(94,242,255,0.3)" strokeWidth={22} strokeLinecap="round" opacity={v} />
                <line x1={o.x} y1={o.y} x2={fx} y2={fy} stroke="#dffcff" strokeWidth={5} strokeLinecap="round" opacity={v} />
              </PlanoSVG>,
            );
          }
          if (r.bloqueo) {
            const tb = e.t0 + todos * e.paso + 4 + ri * 12;
            if (f >= tb) {
              const p = easeOutBack(clamp((f - tb) / 14), 2.4);
              const desde = todos > 0 ? casillaXY(r.casillas[todos - 1]) : o;
              const hasta = casillaXY(r.bloqueo.casillas[r.bloqueo.casillas.length - 1]);
              nodos.push(
                <PlanoSVG key={`${key}-bl${ri}`} z={2.3}>
                  <line x1={desde.x} y1={desde.y} x2={desde.x + (hasta.x - desde.x) * clamp(p)} y2={desde.y + (hasta.y - desde.y) * clamp(p)} stroke="rgba(255,68,88,0.35)" strokeWidth={22} strokeLinecap="round" opacity={v} />
                  <line x1={desde.x} y1={desde.y} x2={desde.x + (hasta.x - desde.x) * clamp(p)} y2={desde.y + (hasta.y - desde.y) * clamp(p)} stroke={C.rojo} strokeWidth={6} strokeDasharray="14 10" strokeLinecap="round" opacity={v} />
                </PlanoSVG>,
              );
              r.bloqueo.casillas.forEach((cas) => {
                nodos.push(
                  <Cuadro key={`${key}-bx${ri}-${cas}`} cas={cas} z={1.3}>
                    <div
                      style={{
                        position: 'absolute',
                        inset: 4,
                        borderRadius: 8,
                        border: `4px solid ${C.rojo}`,
                        background: 'rgba(255,68,88,0.28)',
                        boxShadow: '0 0 26px rgba(255,68,88,0.85)',
                        opacity: v * clamp(p),
                      }}
                    />
                  </Cuadro>,
                );
                nodos.push(
                  <Cuadro key={`${key}-bxx${ri}-${cas}`} cas={cas} z={30}>
                    <div style={{ position: 'absolute', inset: 0, opacity: v * clamp(p * 2), transform: `scale(${0.4 + 0.6 * p})` }}>
                      <Equis tam={64} color={C.rojo} />
                    </div>
                  </Cuadro>,
                );
              });
            }
          }
        });
        break;
      }
      case 'camino': {
        if (f < e.t0 || f > e.t1) break;
        const v = vida(f, e.t0, e.t1, 10, 12);
        const col = colorDe(e.color);
        const a = casillaXY(e.puntos[0]);
        const b = casillaXY(e.puntos[e.puntos.length - 1]);
        const p = easeOutCubic(clamp((f - e.t0) / 24));
        if (e.puntos.length >= 3) {
          // Arco de salto en un plano vertical: la trayectoria exacta que hará la ficha.
          const L = Math.hypot(b.x - a.x, b.y - a.y);
          const ang = (Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI;
          const H = 110;
          const dash = (f - e.t0) * -2.2;
          aire.push(
            <div key={key} style={{ ...abs, transformStyle: 'preserve-3d', transform: `translate3d(${a.x}px, ${a.y}px, 2px) rotateZ(${ang}deg) rotateX(-90deg)` }}>
              <svg width={L} height={H + 30} viewBox={`0 ${-H - 20} ${L} ${H + 30}`} style={{ position: 'absolute', left: 0, top: -H - 20, overflow: 'visible', opacity: v }}>
                <path d={`M0,0 Q${L / 2},${-H * 2} ${L},0`} fill="none" stroke={col} strokeOpacity={0.3} strokeWidth={16} strokeLinecap="round" pathLength={1} strokeDasharray={`${p} 1`} />
                <path d={`M0,0 Q${L / 2},${-H * 2} ${L},0`} fill="none" stroke={col} strokeWidth={5} strokeLinecap="round" strokeDasharray="16 12" strokeDashoffset={dash} opacity={p > 0.02 ? 1 : 0} style={{ clipPath: `inset(0 ${(1 - p) * 100}% 0 0)` }} />
              </svg>
            </div>,
          );
          if (e.tachado && p > 0.8) {
            const q = easeOutBack(clamp((f - e.t0 - 18) / 14), 2.5);
            nodos.push(
              <Cuadro key={`${key}-x`} cas={e.puntos[e.puntos.length - 1]} z={8}>
                <div style={{ position: 'absolute', inset: 0, opacity: v, transform: `scale(${q})` }}>
                  <Equis tam={70} color={C.rojo} grosor={10} />
                </div>
              </Cuadro>,
            );
          }
        } else {
          nodos.push(
            <PlanoSVG key={key} z={2.1}>
              <line x1={a.x} y1={a.y} x2={a.x + (b.x - a.x) * p} y2={a.y + (b.y - a.y) * p} stroke="rgba(94,242,255,0.28)" strokeWidth={20} strokeLinecap="round" opacity={v} />
              <line x1={a.x} y1={a.y} x2={a.x + (b.x - a.x) * p} y2={a.y + (b.y - a.y) * p} stroke={col} strokeWidth={5} strokeDasharray="16 12" strokeDashoffset={(f - e.t0) * -2} strokeLinecap="round" opacity={v} />
            </PlanoSVG>,
          );
        }
        break;
      }
      case 'impacto': {
        const dt = f - e.t;
        if (dt < 0 || dt > 48) break;
        const { x, y } = casillaXY(e.cas);
        const p = dt / 48;
        const r = azar(e.t * 31 + 7);
        nodos.push(
          <div key={`${key}-onda`} style={{ ...abs, transform: `translate3d(${x}px, ${y}px, 1.6px)` }}>
            <div
              style={{
                position: 'absolute',
                left: -60,
                top: -60,
                width: 120,
                height: 120,
                borderRadius: '50%',
                border: `${6 * (1 - p) + 1}px solid ${e.color}`,
                boxShadow: `0 0 30px ${e.color}`,
                transform: `scale(${0.4 + easeOutCubic(p) * 2.6 * e.fuerza})`,
                opacity: (1 - p) * 0.95,
              }}
            />
            <div
              style={{
                position: 'absolute',
                left: -90,
                top: -90,
                width: 180,
                height: 180,
                borderRadius: '50%',
                background: 'radial-gradient(circle, rgba(255,255,255,0.95) 0%, rgba(255,120,140,0.55) 30%, rgba(255,68,88,0) 70%)',
                opacity: Math.max(0, 1 - dt / 12),
              }}
            />
          </div>,
        );
        // chispas: «píxeles» de consola que saltan y caen
        for (let i = 0; i < 26; i++) {
          const ang = r() * Math.PI * 2;
          const vel = 120 + r() * 260 * e.fuerza;
          const vz = 140 + r() * 260;
          const tam = 5 + Math.floor(r() * 3) * 3;
          const col = [C.rojo, C.amarillo, '#ffffff', C.rojo][Math.floor(r() * 4)];
          const tt = dt / 60;
          const px = Math.cos(ang) * vel * easeOutCubic(clamp(tt * 1.6));
          const py = Math.sin(ang) * vel * easeOutCubic(clamp(tt * 1.6));
          const pz = Math.max(0, vz * tt - 700 * tt * tt) + 6;
          aire.push(
            <div
              key={`${key}-c${i}`}
              style={{
                ...abs,
                width: tam,
                height: tam,
                left: -tam / 2,
                top: -tam / 2,
                background: col,
                boxShadow: `0 0 10px ${col}`,
                transform: `translate3d(${x + px}px, ${y + py}px, ${pz}px) rotateX(-60deg)`,
                opacity: 1 - easeInCubic(p),
              }}
            />,
          );
        }
        break;
      }
      case 'corona': {
        const dt = f - e.t0;
        if (dt < 0 || dt > 120) break;
        const { x, y } = casillaXY(e.cas);
        const sube = easeOutCubic(clamp(dt / 26));
        const apaga = 1 - clamp((dt - 70) / 50);
        const r = azar(e.t0 * 13 + 3);
        // columna de luz: dos planos verticales cruzados
        [0, 90].map((rz) =>
          aire.push(
            <div key={`${key}-col${rz}`} style={{ ...abs, transformStyle: 'preserve-3d', transform: `translate3d(${x}px, ${y}px, 0px) rotateZ(${rz + 45}deg) rotateX(-90deg)` }}>
              <div
                style={{
                  position: 'absolute',
                  left: -70,
                  top: -560 * sube,
                  width: 140,
                  height: 560 * sube,
                  background: 'linear-gradient(0deg, rgba(220,255,255,0.95) 0%, rgba(94,242,255,0.55) 25%, rgba(94,242,255,0.12) 70%, rgba(94,242,255,0) 100%)',
                  maskImage: 'linear-gradient(90deg, transparent 0%, black 35%, black 65%, transparent 100%)',
                  WebkitMaskImage: 'linear-gradient(90deg, transparent 0%, black 35%, black 65%, transparent 100%)',
                  opacity: apaga * 0.9,
                }}
              />
            </div>,
          ),
        );
        // anillos en el suelo
        for (let k = 0; k < 3; k++) {
          const q = clamp((dt - 40 - k * 9) / 40);
          if (q <= 0 || q >= 1) continue;
          nodos.push(
            <div key={`${key}-an${k}`} style={{ ...abs, transform: `translate3d(${x}px, ${y}px, 1.8px)` }}>
              <div style={{ position: 'absolute', left: -70, top: -70, width: 140, height: 140, borderRadius: '50%', border: `${5 * (1 - q) + 1}px solid ${C.cian}`, boxShadow: `0 0 30px ${C.cian}`, transform: `scale(${0.5 + 3.2 * easeOutCubic(q)})`, opacity: 1 - q }} />
            </div>,
          );
        }
        // espiral de partículas
        for (let i = 0; i < 46; i++) {
          const a0 = r() * Math.PI * 2;
          const rad0 = 30 + r() * 30;
          const vz = 140 + r() * 320;
          const giro = 3 + r() * 4;
          const inicio = r() * 30;
          const tt = (dt - inicio) / 60;
          if (tt < 0) continue;
          const col = [C.cian, '#ffffff', C.amarillo, C.cian][Math.floor(r() * 4)];
          const rad = rad0 + tt * (60 + r() * 120);
          const ang = a0 + tt * giro;
          const tam = 4 + Math.floor(r() * 3) * 3;
          const op = clamp(tt * 6) * (1 - clamp((tt - 0.6) / 0.8));
          if (op <= 0) continue;
          aire.push(
            <div
              key={`${key}-p${i}`}
              style={{
                ...abs,
                left: -tam / 2,
                top: -tam / 2,
                width: tam,
                height: tam,
                background: col,
                boxShadow: `0 0 12px ${col}`,
                transform: `translate3d(${x + Math.cos(ang) * rad}px, ${y + Math.sin(ang) * rad}px, ${tt * vz + 10}px) rotateX(-60deg)`,
                opacity: op,
              }}
            />,
          );
        }
        break;
      }
      case 'barrido': {
        const dt = f - e.t0;
        if (dt < 0 || dt > 40) break;
        const p = easeInCubic(clamp(dt / 40)) * 0.25 + easeOutCubic(clamp(dt / 40)) * 0.75;
        const yy = -LADO / 2 - 60 + (LADO + 120) * p;
        nodos.push(
          <div key={key} style={{ ...abs, transform: `translate3d(${-LADO / 2 - 40}px, ${yy}px, 3px)` }}>
            <div style={{ position: 'absolute', left: 0, top: -90, width: LADO + 80, height: 90, background: 'linear-gradient(180deg, rgba(94,242,255,0) 0%, rgba(94,242,255,0.22) 100%)', opacity: 1 - clamp((dt - 28) / 12) }} />
            <div style={{ position: 'absolute', left: 0, top: -3, width: LADO + 80, height: 6, background: '#e8feff', boxShadow: '0 0 24px #5ef2ff, 0 0 60px #5ef2ff', opacity: 1 - clamp((dt - 28) / 12) }} />
          </div>,
        );
        break;
      }
      case 'retiro': {
        const dt = f - e.t0;
        if (dt < 0 || dt > 30) break;
        const pts = e.casillas.map(casillaXY);
        nodos.push(
          <PlanoSVG key={key} z={20}>
            <polyline points={pts.map((p) => `${p.x},${p.y}`).join(' ')} fill="none" stroke={C.rojo} strokeWidth={8} strokeLinecap="round" opacity={1 - dt / 30} />
          </PlanoSVG>,
        );
        break;
      }
      default:
        break;
    }
  });
  return <>{capa === 'aire' ? aire : suelo}</>;
};
