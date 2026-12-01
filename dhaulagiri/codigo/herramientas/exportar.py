#!/usr/bin/env python3
"""Láminas para la web a partir de los masters (renderizar.sh):

    python3 herramientas/exportar.py <carpeta_masters> <carpeta_laminas> [clave,clave...]

  <clave>-h.webp  2560x1440  la lámina del escenario, en escritorio y en móvil (en vertical, la web la recorre
                             con un paneo: cada capítulo dice qué parte debe verse)
  <clave>-g.webp  1280x720   galería

Sin la lista de claves exporta las ocho de escenas.ORDEN_WEB.
"""
import os
import sys
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import escenas as S          # noqa: E402
import escenas_extra         # noqa: E402,F401  láminas VII y VIII

M, OUT = sys.argv[1], sys.argv[2]
claves = sys.argv[3].split(',') if len(sys.argv) > 3 else S.ORDEN_WEB
os.makedirs(OUT, exist_ok=True)
for clave in claves:
    i = S.ORDEN.index(clave) + 1 if clave in S.ORDEN else S.NUMERO[clave]
    ruta = os.path.join(M, f'dh_{i:02d}_{clave}.png')
    if not os.path.exists(ruta):
        print('falta', ruta)
        continue
    im = Image.open(ruta).convert('RGB')
    im.resize((2560, 1440), Image.LANCZOS).save(os.path.join(OUT, f'{clave}-h.webp'), 'WEBP', quality=86, method=6)
    im.resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, f'{clave}-g.webp'), 'WEBP', quality=82, method=6)
    tam = [os.path.getsize(os.path.join(OUT, f'{clave}-{k}.webp')) // 1024 for k in 'hg']
    print('ok', clave, 'h/g KB', tam, flush=True)
