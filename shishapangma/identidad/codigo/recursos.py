"""Recursos de las tres propuestas de identidad (identidad/propuestas.html):

  contornos.svg   curvas de nivel reales del Copernicus GLO-30 alrededor de las dos cimas (firma de «Cresta»)
  trama_1964.jpg  la lámina de la cumbre en trama de semitono de periódico, a dos tintas (firma de «1964»)
  paiku.jpg, alba_c2.jpg, cumbre.jpg   las láminas de vista_previa/ en JPEG ligero para la página

    python3 identidad/codigo/recursos.py      (desde shishapangma/; necesita codigo/data/ con el GLO-30)
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage import measure

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, '..', '..'))
sys.path.insert(0, os.path.join(RAIZ, 'codigo'))
import dem          # noqa: E402

OUT = os.path.join(RAIZ, 'identidad', 'propuestas', 'recursos')
os.makedirs(OUT, exist_ok=True)
VP = os.path.join(RAIZ, 'vista_previa')

# --- curvas de nivel: 9 x 7 km alrededor de la cima principal (28.3522 N, 85.7814 E), cada 100 m
lo0, lo1, la0, la1 = 85.735, 85.828, 28.322, 28.385
Z, lons, lats = dem.mosaico('glo30', lo0, la0, lo1, la1)
Z = ndi.gaussian_filter(np.nan_to_num(Z, nan=float(np.nanmin(Z))), 1.4)
H, W = Z.shape
kx = np.cos(np.radians(28.35))
ancho = 1000.0
alto = ancho * (H / (W * kx))
sx, sy = ancho / (W - 1), alto / (H - 1)
caminos = []
for z in range(5600, 8000, 100):
    for c in measure.find_contours(Z, z):
        if len(c) < 12:
            continue
        c = c[::2] if len(c) > 60 else c
        d = 'M' + ' L'.join(f'{p[1] * sx:.1f} {p[0] * sy:.1f}' for p in c)
        maestra = z % 500 == 0
        caminos.append(f'<path d="{d}" stroke-width="{1.4 if maestra else 0.6}" opacity="{0.95 if maestra else 0.55}"/>')
cimas = [(28.3522, 85.7814, '8027'), (28.3556, 85.7778, '8008'), (28.3564, 85.8086, '7703')]
marcas = []
for la, lo, cota in cimas:
    x = (lo - lons[0]) / (lons[1] - lons[0]) * sx
    y = (lats[0] - la) / (lats[0] - lats[1]) * sy
    marcas.append(f'<path d="M{x:.1f} {y - 7:.1f} L{x + 6:.1f} {y + 4:.1f} L{x - 6:.1f} {y + 4:.1f} Z" fill="#E9EDF2"/>'
                  f'<text x="{x + 9:.1f}" y="{y + 4:.1f}" fill="#E9EDF2" font-family="DM Mono, monospace" font-size="13">{cota}</text>')
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho:.0f} {alto:.0f}" preserveAspectRatio="xMidYMid slice">'
       f'<g fill="none" stroke="#9EC0E0" stroke-linejoin="round">{"".join(caminos)}</g>{"".join(marcas)}</svg>')
open(os.path.join(OUT, 'contornos.svg'), 'w').write(svg)
print('contornos.svg', len(caminos), 'curvas', round(len(svg) / 1024), 'KB')

# --- trama de semitono a dos tintas (tinta y bermellón) sobre la lámina de la cumbre
im = Image.open(os.path.join(VP, 'sp_06_cumbre.jpg')).convert('L').resize((1600, 900), Image.LANCZOS)
g = np.asarray(im).astype(np.float32) / 255.0
g = np.clip((g - 0.12) / 0.80, 0, 1)
papel = np.array([228, 226, 218], np.float32)
tinta = np.array([26, 26, 31], np.float32)
roja = np.array([214, 64, 34], np.float32)
yy, xx = np.mgrid[0:900, 0:1600].astype(np.float32)


def trama(valor, paso, ang):
    a = np.radians(ang)
    u = (xx * np.cos(a) + yy * np.sin(a)) / paso
    v = (-xx * np.sin(a) + yy * np.cos(a)) / paso
    d = np.hypot(u - np.round(u), v - np.round(v))          # distancia al centro de la celda
    r = np.sqrt(np.clip(valor, 0, 1)) * 0.62                  # radio del punto según la oscuridad
    return np.clip((r - d) * paso * 0.9 + 0.5, 0, 1)          # punto con borde suave de ~1 px


oscuro = 1.0 - g
k_tinta = trama(oscuro, 6.5, 45)
cielo = ndi.gaussian_filter((g > 0.55).astype(np.float32) * (yy < 520), 6)   # el bermellón entra en el cielo claro
k_roja = trama(np.clip(0.30 * cielo * (1 - yy / 900.0) * 2.2, 0, 0.42), 9.0, 15)
out = papel[None, None, :] * np.ones((900, 1600, 1), np.float32)
out = out * (1 - k_roja[..., None]) + roja * k_roja[..., None] * 0.9 + out * k_roja[..., None] * 0.1
out = out * (1 - k_tinta[..., None]) + tinta * k_tinta[..., None]
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'trama_1964.jpg'), quality=86, optimize=True)
print('trama_1964.jpg')

for src, dst in (('sp_01_paiku_tso.jpg', 'paiku.jpg'), ('sp_04_campo_2.jpg', 'alba_c2.jpg'), ('sp_06_cumbre.jpg', 'cumbre.jpg')):
    Image.open(os.path.join(VP, src)).convert('RGB').save(os.path.join(OUT, dst), quality=84, optimize=True, progressive=True)
    print(dst, round(os.path.getsize(os.path.join(OUT, dst)) / 1024), 'KB')
