import { continueRender, delayRender, staticFile } from 'remotion';

// JetBrains Mono (licencia OFL) viaja dentro del proyecto: no depende de internet.
let pedido = false;
export const cargarFuentes = () => {
  if (pedido || typeof document === 'undefined') return;
  pedido = true;
  const espera = delayRender('Cargando JetBrains Mono');
  const pesos = [400, 500, 700, 800];
  Promise.all(
    pesos.map((p) =>
      new FontFace('JetBrains Mono', `url(${staticFile(`fuentes/jetbrains-mono-latin-${p}-normal.woff2`)}) format('woff2')`, {
        weight: String(p),
      })
        .load()
        .then((f) => document.fonts.add(f)),
    ),
  )
    .then(() => continueRender(espera))
    .catch((e) => {
      console.error(e);
      continueRender(espera);
    });
};
