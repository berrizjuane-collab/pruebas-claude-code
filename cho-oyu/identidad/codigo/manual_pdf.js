// Imprime el manual de identidad en PDF (A4 apaisado) con Playwright y, si se pide, una imagen por página para
// revisarlo.  Antes: python3 manual_imagenes.py .. ../../laminas · node maquetas.js ../.. ../manual/img · python3 manual.py ..
//
//   node manual_pdf.js [../manual/manual.html] [../Cho_Oyu_manual_Meseta.pdf] [carpeta_vistas]
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const html = path.resolve(process.argv[2] || path.join(__dirname, '..', 'manual', 'manual.html'));
const pdf = path.resolve(process.argv[3] || path.join(__dirname, '..', 'Cho_Oyu_manual_Meseta.pdf'));
const vistas = process.argv[4];

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1123, height: 794 } });
  const fallos = [];
  p.on('requestfailed', r => fallos.push(r.url()));
  await p.goto('file://' + html, { waitUntil: 'networkidle' });
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(600);
  await p.pdf({ path: pdf, width: '297mm', height: '210mm', printBackground: true, preferCSSPageSize: true });
  console.log(`${path.basename(pdf)}: ${(fs.statSync(pdf).size / 1e6).toFixed(1)} MB`);
  if (vistas) {                     // una captura por página, para revisar la maqueta sin abrir el PDF
    fs.mkdirSync(vistas, { recursive: true });
    const n = await p.evaluate(() => document.querySelectorAll('.pag').length);
    for (let i = 0; i < n; i++) {
      const el = (await p.$$('.pag'))[i];
      await el.screenshot({ path: path.join(vistas, `p${String(i + 1).padStart(2, '0')}.jpg`), type: 'jpeg', quality: 70 });
    }
  }
  if (fallos.length) console.log('no cargaron:\n' + fallos.join('\n'));
  await b.close();
})();
