// Maquetas del manual: capturas de la web del Shishapangma en escritorio y en móvil, y cuatro fotogramas de la
// transición del lago.  Necesita la web servida (python3 -m http.server 8765 desde shishapangma/) y Playwright.
//
//   node maquetas.js http://localhost:8765/ ../manual/img
//
// Las posiciones de scroll se calculan a partir de la posición de cada capítulo, así que sobreviven a cambios de texto.
const { chromium } = require('playwright');
const path = require('path');
const URL = process.argv[2] || 'http://localhost:8765/';
const OUT = process.argv[3] || path.join(__dirname, '..', 'manual', 'img');

// [nombre, capítulo, desplazamiento dentro del capítulo en pantallas]
const ESCRITORIO = [
  ['portada', 'portada', 0], ['nombre', 'nombre', .9], ['cifras', 'cifras', 0], ['paiku', 'paiku', 1],
  ['ruta', 'ruta', 5.5], ['base', 'campo-base', 2.2], ['cumbre', 'cumbre', .9], ['historia', 'historia', 1.75],
];
const MOVIL = [['portada', 'portada', 0], ['cifras', 'cifras', .17], ['ruta', 'ruta', 4.9], ['cumbre', 'cumbre', .95]];

async function capturar(navegador, vista, lista, sufijo, transicion) {
  const p = await navegador.newPage(vista);
  await p.goto(URL, { waitUntil: 'networkidle' });
  await p.waitForTimeout(2500);
  const tops = await p.evaluate(() => Object.fromEntries([...document.querySelectorAll('section.cap')]
    .map(s => [s.id, s.getBoundingClientRect().top + scrollY])));
  const VH = vista.viewport.height;
  const ir = async y => { await p.evaluate(y => window.scrollTo(0, y), Math.round(y)); await p.waitForTimeout(1700); };
  for (const [nombre, cap, k] of lista) {
    await ir(tops[cap] + k * VH);
    await p.screenshot({ path: path.join(OUT, `maq_${sufijo}_${nombre}.jpg`), type: 'jpeg', quality: 82 });
  }
  if (transicion) {                       // el agua sube entre el nombre y las cifras
    const t0 = tops.cifras - .9 * VH;
    for (const [i, f] of [.3, .45, .6, .75].entries()) {
      await ir(t0 + f * .85 * VH);
      await p.screenshot({ path: path.join(OUT, `maq_lago_${i + 1}.jpg`), type: 'jpeg', quality: 82 });
    }
  }
  await p.close();
}

(async () => {
  const b = await chromium.launch();
  await capturar(b, { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 }, ESCRITORIO, 'escritorio', true);
  await capturar(b, { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }, MOVIL, 'movil', false);
  await b.close();
  console.log('maquetas en', OUT);
})();
