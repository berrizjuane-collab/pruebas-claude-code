import React from 'react';
import { C, FUENTE } from '../estilo';
import { clamp, easeInCubic, easeOutCubic, easeOutQuint, type Linea, type Titular } from '../linea.ts';

const mono: React.CSSProperties = { fontFamily: FUENTE, whiteSpace: 'pre' };

// Cursor de la consola de Windows: un subrayado que parpadea.
export const Cursor: React.FC<{ f: number; tam: number; color?: string; fijo?: boolean }> = ({ f, tam, color = C.blanco, fijo }) => {
  const on = fijo || Math.floor(f / 16) % 2 === 0;
  return (
    <span
      style={{
        display: 'inline-block',
        width: tam * 0.6,
        height: Math.max(3, tam * 0.13),
        background: color,
        boxShadow: `0 0 10px ${color}`,
        verticalAlign: 'baseline',
        marginBottom: -tam * 0.05,
        opacity: on ? 1 : 0,
      }}
    />
  );
};

type Capitulo = { numero: string; etiqueta: string; t0: number; t1: number };
const capitulos = (ts: Titular[]): Capitulo[] => {
  const out: Capitulo[] = [];
  for (const t of ts) {
    const u = out[out.length - 1];
    if (u && u.numero === t.numero && t.t0 <= u.t1 + 30) u.t1 = Math.max(u.t1, t.t1);
    else out.push({ numero: t.numero, etiqueta: t.etiqueta, t0: t.t0, t1: t.t1 });
  }
  return out;
};

const X = 104;

export const Titulares: React.FC<{ f: number; linea: Linea }> = ({ f, linea }) => {
  const nodos: React.ReactNode[] = [];
  for (const cap of capitulos(linea.titulares)) {
    if (f < cap.t0 - 2 || f > cap.t1 + 2) continue;
    const entra = easeOutQuint(clamp((f - cap.t0) / 34));
    const sale = easeInCubic(clamp((f - (cap.t1 - 16)) / 16));
    // número gigante de fondo
    nodos.push(
      <div
        key={`n${cap.numero}`}
        style={{
          ...mono,
          position: 'absolute',
          left: X - 34 - 120 * (1 - entra) - 60 * sale,
          top: 6,
          fontSize: 330,
          fontWeight: 800,
          lineHeight: 1,
          color: 'transparent',
          WebkitTextStroke: '2px rgba(94,242,255,0.2)',
          opacity: entra * (1 - sale),
          letterSpacing: -10,
        }}
      >
        {cap.numero}
      </div>,
    );
    // etiqueta del capítulo, tecleada
    const n = Math.floor(clamp((f - cap.t0 - 4) / (cap.etiqueta.length * 1.1)) * cap.etiqueta.length);
    nodos.push(
      <div key={`t${cap.numero}`} style={{ position: 'absolute', left: X, top: 128, display: 'flex', alignItems: 'center', gap: 16, opacity: 1 - sale, transform: `translateY(${-20 * sale}px)` }}>
        <div style={{ width: 34 * entra, height: 6, background: C.cian, boxShadow: `0 0 14px ${C.cian}` }} />
        <div style={{ ...mono, fontSize: 27, fontWeight: 700, letterSpacing: '0.16em', color: C.cian, textShadow: '0 0 14px rgba(94,242,255,0.6)' }}>
          {cap.etiqueta.slice(0, n)}
          {f < cap.t0 + 4 + cap.etiqueta.length * 1.1 + 24 && <Cursor f={f} tam={27} color={C.cian} fijo={n < cap.etiqueta.length} />}
        </div>
      </div>,
    );
  }

  // titulares: cada línea sube desde su propia ranura
  linea.titulares.forEach((t, k) => {
    if (f < t.t0 || f > t.t1) return;
    t.lineas.forEach((texto, i) => {
      const pin = easeOutQuint(clamp((f - t.t0 - i * 4) / 26));
      const pout = easeInCubic(clamp((f - (t.t1 - 18) - i * 3) / 15));
      const y = (1 - pin) * 105 - pout * 105;
      nodos.push(
        <div key={`h${k}-${i}`} style={{ position: 'absolute', left: X - 6, top: 186 + i * 68, height: 72, width: 860, overflow: 'hidden' }}>
          <div
            style={{
              ...mono,
              position: 'absolute',
              left: 6,
              top: 0,
              fontSize: 54,
              fontWeight: 800,
              lineHeight: '70px',
              color: C.amarillo,
              textShadow: '0 0 26px rgba(255,225,77,0.38), 0 4px 0 rgba(3,10,64,0.6)',
              transform: `translateY(${y}%)`,
              opacity: clamp(pin * 1.4) * (1 - pout),
            }}
          >
            {texto}
          </div>
        </div>,
      );
    });
    if (t.sub && f >= t.sub.t0) {
      const p = easeOutQuint(clamp((f - t.sub.t0) / 22));
      const pout = easeInCubic(clamp((f - (t.t1 - 16)) / 16));
      const pulso = 0.5 + 0.5 * Math.sin((f - t.sub.t0) / 7);
      nodos.push(
        <div
          key={`s${k}`}
          style={{
            position: 'absolute',
            left: X,
            top: 186 + t.lineas.length * 68 + 20,
            display: 'flex',
            alignItems: 'center',
            gap: 18,
            opacity: p * (1 - pout),
            transform: `translateX(${-40 * (1 - p)}px)`,
          }}
        >
          <div style={{ width: 8, height: 52, background: C.cian, boxShadow: `0 0 ${10 + 12 * pulso}px ${C.cian}` }} />
          <div style={{ ...mono, fontSize: 40, fontWeight: 700, color: C.blanco, textShadow: '0 0 18px rgba(255,255,255,0.35)' }}>{t.sub.texto}</div>
        </div>,
      );
    }
  });
  return <>{nodos}</>;
};

// Tarjeta de consola: reproduce lo que imprime jugar() después del tablero.
export const Consola: React.FC<{ f: number; linea: Linea }> = ({ f, linea }) => {
  const [v0, v1] = linea.consolaVisible;
  if (f < v0 || f > v1 + 12) return null;
  const entra = easeOutQuint(clamp((f - v0) / 26));
  const sale = clamp((f - v1) / 12);

  let m = linea.marcador[0];
  for (const x of linea.marcador) if (x.t <= f) m = x;
  let e = linea.consola[0];
  for (const x of linea.consola) if (x.t0 <= f) e = x;

  const pulsoTurno = m.pulso === 'turno' ? 1 - clamp((f - m.t) / 36) : 0;
  const pulsoFichas = m.pulso === 'fichas2' ? 1 - clamp((f - m.t) / 30) : 0;
  const tecleado = f >= e.tTeclea ? e.texto.slice(0, Math.min(e.texto.length, Math.floor((f - e.tTeclea) / e.ritmo) + 1)) : '';
  const escribiendo = f >= e.tTeclea && f < e.tEnter;
  const enviado = f >= e.tEnter;
  const destelloEnter = enviado ? 1 - clamp((f - e.tEnter) / 12) : 0;
  const avisoEntra = e.aviso ? easeOutCubic(clamp((f - e.t0) / 10)) : 0;

  const fila = (txt: React.ReactNode, extra: React.CSSProperties = {}) => (
    <div style={{ ...mono, fontSize: 25, lineHeight: '36px', color: 'rgba(246,248,255,0.88)', ...extra }}>{txt}</div>
  );

  return (
    <div
      style={{
        position: 'absolute',
        left: X - 8,
        top: 600,
        width: 778,
        borderRadius: 16,
        background: 'linear-gradient(180deg, rgba(4,12,70,0.88) 0%, rgba(2,8,48,0.92) 100%)',
        border: '1.5px solid rgba(94,242,255,0.38)',
        boxShadow: '0 30px 80px rgba(0,0,30,0.55), 0 0 40px rgba(40,110,255,0.25), inset 0 1px 0 rgba(255,255,255,0.08)',
        transform: `translateY(${(1 - entra) * 60}px)`,
        opacity: entra * (1 - sale),
        overflow: 'hidden',
      }}
    >
      <div style={{ height: 44, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 18px', background: 'rgba(255,255,255,0.07)', borderBottom: '1px solid rgba(94,242,255,0.2)' }}>
        <div style={{ ...mono, fontSize: 19, color: 'rgba(220,228,255,0.75)' }}>C:\UCAB\damas.exe</div>
        <div style={{ display: 'flex', gap: 20, alignItems: 'center', opacity: 0.7 }}>
          <div style={{ width: 16, height: 2.5, background: '#dfe6ff' }} />
          <div style={{ width: 14, height: 14, border: '2.5px solid #dfe6ff' }} />
          <div style={{ position: 'relative', width: 16, height: 16 }}>
            {[45, -45].map((r) => (
              <div key={r} style={{ position: 'absolute', left: -2, top: 7, width: 20, height: 2.5, background: '#dfe6ff', transform: `rotate(${r}deg)` }} />
            ))}
          </div>
        </div>
      </div>
      <div style={{ padding: '20px 28px 24px 28px' }}>
        {fila(
          <>
            Jugador 1 (blancas b/B): <b style={{ color: C.blanco }}>{m.fichas[0]}</b> fichas
          </>,
        )}
        {fila(
          <>
            Jugador 2 (negras  n/N):{' '}
            <b style={{ color: pulsoFichas > 0 ? C.rojo : C.amarillo, display: 'inline-block', transform: `scale(${1 + 0.5 * pulsoFichas})`, textShadow: pulsoFichas > 0 ? `0 0 14px ${C.rojo}` : undefined }}>
              {m.fichas[1]}
            </b>{' '}
            fichas
          </>,
          { background: `rgba(255,68,88,${0.22 * pulsoFichas})`, borderRadius: 6 },
        )}
        {fila(
          <>
            Turno:{' '}
            <b
              style={{
                color: C.amarillo,
                display: 'inline-block',
                transform: `scale(${1 + 0.3 * pulsoTurno})`,
                transformOrigin: 'left center',
                textShadow: `0 0 ${6 + 20 * pulsoTurno}px rgba(255,225,77,0.8)`,
              }}
            >
              Jugador {m.turno}
            </b>
          </>,
        )}
        <div style={{ height: 14 }} />
        <div style={{ ...mono, fontSize: 26, lineHeight: '38px', height: 38, color: C.verdeAviso, textShadow: '0 0 14px rgba(98,255,132,0.55)', opacity: avisoEntra, transform: `translateX(${(1 - avisoEntra) * -16}px)` }}>
          {e.aviso ?? ''}
        </div>
        {e.lineas.map((l, i) => {
          const ultima = i === e.lineas.length - 1;
          return (
            <div
              key={i}
              style={{
                ...mono,
                fontSize: 34,
                lineHeight: '48px',
                color: C.blanco,
                background: ultima && destelloEnter > 0 ? `rgba(255,255,255,${0.16 * destelloEnter})` : undefined,
                borderRadius: 6,
              }}
            >
              {l}
              {ultima && (
                <b style={{ color: C.blanco, textShadow: '0 0 12px rgba(255,255,255,0.6)' }}>
                  {tecleado}
                  {!enviado && <Cursor f={f} tam={34} fijo={escribiendo} />}
                </b>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
