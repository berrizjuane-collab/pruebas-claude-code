#!/usr/bin/env python3
"""Imágenes del manual de identidad «Paiku»: las piezas compuestas sobre el azul del lago (JPEG, para que el PDF no
cargue con PNG de transparencia), las seis láminas del PDF de la etapa 1 en JPEG y la hoja de estilo que sustituye
las piezas WebP por estas versiones dentro del manual.

    python3 manual_imagenes.py <carpeta_identidad> <carpeta_laminas_webp>
      (desde identidad/codigo: python3 manual_imagenes.py .. ../../laminas)

Escribe <identidad>/manual/img/pz_*.jpg, lam_*.jpg y <identidad>/manual/piezas_manual.css.
"""
import os
import sys
import json
from PIL import Image

ident, laminas = sys.argv[1], sys.argv[2]
FONDO = (14, 42, 92)                          # --color-lago, el fondo de las páginas del manual
salida = os.path.join(ident, 'manual', 'img')
os.makedirs(salida, exist_ok=True)
meta = json.load(open(os.path.join(ident, 'plantillas', 'plantillas.json')))

css = ['/* Generado por codigo/manual_imagenes.py: las piezas del manual en JPEG sobre el azul del lago. */']
total = 0
for nombre, m in sorted(meta.items()):
    if nombre.startswith('_') or nombre == 'friso_pangden':
        continue
    im = Image.open(os.path.join(ident, 'plantillas', m['archivo'])).convert('RGBA')
    base = Image.new('RGBA', im.size, FONDO + (255,))
    base.alpha_composite(im)
    ruta = os.path.join(salida, f'pz_{nombre}.jpg')
    base.convert('RGB').save(ruta, 'JPEG', quality=86, optimize=True, progressive=False, subsampling=0)
    total += os.path.getsize(ruta)
    if 'corte' in m:
        css.append(f'.bloque[data-p="{nombre}"], .corte[data-p="{nombre}"] {{ border-image-source: url(img/pz_{nombre}.jpg); }}')
    else:
        css.append(f'.pz[data-p="{nombre}"] {{ background-image: url(img/pz_{nombre}.jpg); }}')
open(os.path.join(ident, 'manual', 'piezas_manual.css'), 'w').write('\n'.join(css) + '\n')

LAMINAS = ['paiku_tso', 'campo_base', 'campo_1', 'campo_2', 'campo_3', 'cumbre']
for k in LAMINAS:
    im = Image.open(os.path.join(laminas, f'{k}-h.webp')).convert('RGB')
    im = im.resize((2240, 1260), Image.LANCZOS)
    ruta = os.path.join(salida, f'lam_{k}.jpg')
    im.save(ruta, 'JPEG', quality=80, optimize=True)
    total += os.path.getsize(ruta)
print(f'manual/img: {total / 1e6:.1f} MB')
