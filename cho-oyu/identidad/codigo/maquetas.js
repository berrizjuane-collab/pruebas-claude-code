// Capturas de la web para el manual (manual/img/web_*.jpg): escritorio, móvil y las tres transiciones a medio
// camino.  Sirve la carpeta de la web con un servidor mínimo y la recorre con Playwright (WebGL por SwiftShader).
//
//   node maquetas.js ../.. ../manual/img        (desde identidad/codigo; ../.. es cho-oyu/)
const { chromium } = require('playwright');
const http = require('http');
const fs = require('fs');
const path = require('path');
const raiz = path.resolve(process.argv[2] || path.join(__dirname, '..', '..'));
const out = path.resolve(process.argv[3] || path.join(__dirname, '..', 'manual', 'img'));
const TIPOS = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json',
  '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };

const TOMAS = [   // [nombre, ancho, alto, escala, sección, desplazamiento en pantallas desde su borde]
  ['web_portada', 1440, 900, 1.1, 'portada', 0],
  ['web_tingri', 1440, 900, 1.1, 'tingri', .62],
  ['web_cba_ruta', 1440, 900, 1.1, 'cba', 1.25],
  ['web_c2_luz', 1440, 900, 1.1, '.luz-rasante', -.25],
  ['web_ruta', 1440, 900, 1.1, 'ruta', 1.05],
  ['web_cumbre', 1440, 900, 1.1, 'cumbre', .75],
  ['trans_grieta', 1440, 900, 1.1, 'nangpa', -.44],
  ['trans_viento', 1440, 900, 1.1, 'c1', -.42],
  ['trans_horizonte', 1440, 900, 1.1, 'cumbre', -.46],
  ['movil_portada', 390, 844, 2, 'portada', 0],
  ['movil_tingri', 390, 844, 2, 'tingri', .4],
  ['movil_c2', 390, 844, 2, '.luz-rasante', -.2],
  ['movil_cumbre', 390, 844, 2, 'cumbre', .7],
];

const servidor = http.createServer((q, r) => {
  const f = path.join(raiz, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(raiz) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'Content-Type': TIPOS[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(r);
});

servidor.listen(0, '127.0.0.1', async () => {
  const url = `http://127.0.0.1:${servidor.address().port}/index.html`;
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  for (const [nombre, w, h, dpr, sec, f] of TOMAS) {
    const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: dpr });
    await p.goto(url, { waitUntil: 'load' });
    await p.evaluate(() => document.fonts.ready);
    await p.waitForTimeout(3200);
    const y = await p.evaluate(([sec, f]) => {
      const e = sec.startsWith('.') ? document.querySelector(sec) : document.getElementById(sec);
      return Math.max(0, e.getBoundingClientRect().top + scrollY + f * innerHeight);
    }, [sec, f]);
    await p.evaluate(v => scrollTo(0, v), y);
    await p.waitForTimeout(2200);
    await p.screenshot({ path: path.join(out, nombre + '.jpg'), type: 'jpeg', quality: 78 });
    console.log(nombre);
    await p.close();
  }
  await b.close(); servidor.close();
});
