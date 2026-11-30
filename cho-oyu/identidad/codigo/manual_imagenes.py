#!/usr/bin/env python3
"""Imágenes del manual (en manual/img/, no van al repositorio: se regeneran).

  * las ocho láminas en JPEG de 2200 px, desde los másteres de 5120 × 2880 si se pasan (salida/ del motor) o, si no,
    desde las WebP de la web (2560 px);
  * cada pieza compuesta sobre el fondo de página del manual (sombra del hielo) en JPEG: Chrome mete las imágenes
    sin pérdida en el PDF, y una RGBA de 3 000 px pesaría decenas de MB; un JPEG sobre el color de la página es
    igual a la vista y pesa cien veces menos.  Las de 9 cortes conservan su tamaño (el corte va en px).

    python3 manual_imagenes.py .. ../../laminas [carpeta_de_masteres]
"""
import glob
import json
import os
import sys

from PIL import Image

IDENT, LAMINAS = sys.argv[1], sys.argv[2]
MASTERES = sys.argv[3] if len(sys.argv) > 3 else None
OUT = os.path.join(IDENT, 'manual', 'img')
os.makedirs(OUT, exist_ok=True)
FONDO = (0x0B, 0x26, 0x21)
ORDEN = ['tingri', 'nangpa_la', 'campo_base', 'campo_1', 'campo_2', 'campo_3', 'cumbre', 'ruta']

for i, nombre in enumerate(ORDEN, 1):
    src = None
    if MASTERES:
        m = glob.glob(os.path.join(MASTERES, f'co_{i:02d}_{nombre}.png'))
        src = m[0] if m else None
    src = src or os.path.join(LAMINAS, f'{nombre}-h.webp')
    im = Image.open(src).convert('RGB')
    im = im.resize((2200, round(2200 * im.height / im.width)), Image.LANCZOS)   # 190 ppp en A4 apaisado
    im.save(os.path.join(OUT, f'lamina_{i:02d}.jpg'), quality=80, optimize=True, progressive=True)
    print('lámina', i, os.path.basename(src))

meta = json.load(open(os.path.join(IDENT, 'plantillas', 'plantillas.json')))
for clave, m in meta.items():
    im = Image.open(os.path.join(IDENT, 'plantillas', m['archivo'])).convert('RGBA')
    if not m.get('nueve') and max(im.size) > 1600:
        k = 1600 / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    fondo = Image.new('RGBA', im.size, FONDO + (255,))
    fondo.alpha_composite(im)
    fondo.convert('RGB').save(os.path.join(OUT, clave + '.jpg'), quality=84, optimize=True)
print('piezas', len(meta))
