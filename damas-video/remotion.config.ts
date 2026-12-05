import { Config } from '@remotion/cli/config';
import { existsSync, readdirSync } from 'node:fs';

// Si existe el Chromium «headless shell» de Playwright (como en el
// contenedor donde se hizo este video), se usa; si no, Remotion descarga
// el suyo la primera vez.
const buscarChrome = () => {
  if (process.env.REMOTION_CHROME) return process.env.REMOTION_CHROME;
  const base = '/opt/pw-browsers';
  if (!existsSync(base)) return null;
  for (const d of readdirSync(base)) {
    const ruta = `${base}/${d}/chrome-headless-shell-linux64/chrome-headless-shell`;
    if (d.startsWith('chromium_headless_shell-') && existsSync(ruta)) return ruta;
  }
  return null;
};

Config.setBrowserExecutable(buscarChrome());
Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(96);
Config.setCodec('h264');
Config.setCrf(17);
Config.setX264Preset('slow');
Config.setPixelFormat('yuv420p');
Config.setAudioBitrate('192k');
Config.setOverwriteOutput(true);
Config.setChromiumOpenGlRenderer('swangle');
