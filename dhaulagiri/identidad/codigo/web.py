#!/usr/bin/env python3
"""Pasa las piezas PNG de letreros.py a WebP (con transparencia) y escribe plantillas.json.

    python3 web.py <carpeta_png> <carpeta_plantillas> [calidad=86]

plantillas.json: por pieza, tamaño en px (a 2x), tamaño de uso en CSS px (la mitad), zona segura en px y en %
(el rectángulo donde puede ir texto sin pisar marco, clavos ni franjas) y, en los tablones de 9 cortes, el corte
y la regla CSS de `border-image`.
"""
import os
import sys
import json
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
q = int(sys.argv[3]) if len(sys.argv) > 3 else 86
os.makedirs(dst, exist_ok=True)
meta = json.load(open(os.path.join(src, 'piezas.json')))
salida = {'_leeme': 'Imágenes a 2x: úsense a la mitad de su tamaño en px CSS. zona_segura.pct = [x, y, ancho, alto] en % '
                    'de la imagen. Los tablones de 9 cortes llevan su regla border-image.'}
total = 0
for nombre, m in sorted(meta.items()):
    im = Image.open(os.path.join(src, nombre + '.png'))
    ruta = os.path.join(dst, nombre + '.webp')
    im.save(ruta, 'WEBP', quality=q, method=6, alpha_quality=90)
    kb = os.path.getsize(ruta) // 1024
    total += kb
    e = dict(archivo=nombre + '.webp', px=[m['ancho'], m['alto']], css_px=[m['ancho'] // 2, m['alto'] // 2], kb=kb)
    for k in ('zona_segura', 'nota', 'corte', 'margen', 'periodo', 'css', 'repetir'):
        if k in m:
            e[k] = m[k]
    salida[nombre] = e
    print(f'{nombre:28s} {kb:5d} KB')
json.dump(salida, open(os.path.join(dst, 'plantillas.json'), 'w'), ensure_ascii=False, indent=1)
print('total', total, 'KB')

# ----------------------------------------------------------------------------------------- letreros.css
# Componente: <div class="lt" data-p="letrero_cal_gastado"><div class="lt-zona">…</div></div>
# La caja toma la proporción de la imagen; .lt-zona ocupa exactamente la zona segura.  Los tamaños de letra dentro
# se dan en cqw (relativos al ancho del letrero) para que el texto escale con él.
L = ['/* Letreros de lodge de la identidad «Thak Khola». Generado por codigo/web.py a partir de plantillas.json. */',
     '.lt { position: relative; container-type: inline-size; background: center / 100% 100% no-repeat; }',
     '.lt-zona { position: absolute; left: var(--zx); top: var(--zy); width: var(--zw); height: var(--zh);',
     '  display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; }',
     '.tablon { border-style: solid; }']
for nombre, e in salida.items():
    if nombre.startswith('_'):
        continue
    if 'corte' in e:
        c = e['corte']; m = e['margen']
        L.append(f'.tablon[data-p="{nombre}"] {{ border-width: {c // 2}px; border-image: url({nombre}.webp) {c} fill / {c // 2}px round; '
                 f'border-image-outset: {m // 2}px; }}')
        continue
    if 'zona_segura' in e and 'pct' in e['zona_segura']:
        x, y, w, h = e['zona_segura']['pct']
        L.append(f'.lt[data-p="{nombre}"] {{ aspect-ratio: {e["px"][0]} / {e["px"][1]}; background-image: url({nombre}.webp); '
                 f'--zx: {x}%; --zy: {y}%; --zw: {w}%; --zh: {h}%; }}')
open(os.path.join(dst, 'letreros.css'), 'w').write('\n'.join(L) + '\n')
print('letreros.css')
