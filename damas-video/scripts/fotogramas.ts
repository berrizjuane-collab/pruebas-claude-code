/*
 * Control de calidad: renderiza fotogramas sueltos a PNG.
 *   node scripts/fotogramas.ts <carpeta> <seg1> <seg2> ...
 * (también acepta f123 para un fotograma exacto)
 */
import { bundle } from '@remotion/bundler';
import { renderStill, selectComposition } from '@remotion/renderer';
import { mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { existsSync, readdirSync } from 'node:fs';

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..');
const [carpeta, ...tiempos] = process.argv.slice(2);
mkdirSync(carpeta, { recursive: true });
const chrome = (() => {
  const base = '/opt/pw-browsers';
  if (!existsSync(base)) return null;
  for (const d of readdirSync(base)) {
    const r = `${base}/${d}/chrome-headless-shell-linux64/chrome-headless-shell`;
    if (d.startsWith('chromium_headless_shell-') && existsSync(r)) return r;
  }
  return null;
})();
const serveUrl = await bundle({ entryPoint: join(raiz, 'src', 'index.ts'), publicDir: join(raiz, 'public') });
const composition = await selectComposition({ serveUrl, id: 'DamasEspanolas', browserExecutable: chrome, chromiumOptions: { gl: 'swangle' } });
for (const t of tiempos) {
  const frame = t.startsWith('f') ? Number(t.slice(1)) : Math.round(Number(t) * 60);
  const salida = join(carpeta, `f${String(frame).padStart(4, '0')}.png`);
  const t0 = Date.now();
  await renderStill({ serveUrl, composition, frame, output: salida, browserExecutable: chrome, chromiumOptions: { gl: 'swangle' }, imageFormat: 'png' });
  console.log(salida, `${Date.now() - t0} ms`);
}
