#!/usr/bin/env python3
"""Pasa las piezas PNG de plantillas.py a WebP (con transparencia) y escribe plantillas.json y plantillas.css.

    python3 web.py <carpeta_png> <carpeta_plantillas> [calidad=86]

plantillas.json: por pieza, tamaño en px (a 2x), tamaño de uso en px CSS (la mitad), zona segura en px y en %
(el rectángulo donde puede ir texto sin pisar dobladillos, biseles, flecos ni cuerdas) y, en las de 9 cortes, el
corte y la regla CSS de `border-image`.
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
                    'de la imagen (sombra incluida). Las de 9 cortes llevan su regla border-image; el friso se repite en x.'}
total = 0
for nombre, m in sorted(meta.items()):
    im = Image.open(os.path.join(src, nombre + '.png'))
    ruta = os.path.join(dst, nombre + '.webp')
    im.save(ruta, 'WEBP', quality=q, method=6, alpha_quality=92)
    kb = os.path.getsize(ruta) // 1024
    total += kb
    e = dict(archivo=nombre + '.webp', px=[m['ancho'], m['alto']], css_px=[m['ancho'] // 2, m['alto'] // 2], kb=kb)
    for k in ('zona_segura', 'nota', 'corte', 'margen', 'periodo', 'repetir', 'tinta'):
        if k in m:
            e[k] = m[k]
    if 'corte' in m:
        c = m['corte']
        e['css'] = f'border-width: {c // 2}px; border-image: url({nombre}.webp) {c} fill / {c // 2}px round;'
    salida[nombre] = e
    print(f'{nombre:22s} {kb:5d} KB')
json.dump(salida, open(os.path.join(dst, 'plantillas.json'), 'w'), ensure_ascii=False, indent=1)
print('total', total, 'KB')

# ----------------------------------------------------------------------------------------- plantillas.css
# Piezas de proporción fija:  <div class="pz" data-p="tienda_pano"><div class="pz-zona">…</div></div>
#   la caja toma la proporción de la imagen y .pz-zona ocupa exactamente su zona segura; dentro, los tamaños en cqw.
# Bloques de cualquier tamaño (9 cortes):  <div class="bloque" data-p="hielo_9">…</div>
# Friso repetible:  <div class="friso-pangden"></div>
L = ['/* Plantillas de la identidad «Paiku» (Shishapangma). Generado por codigo/web.py a partir de plantillas.json. */',
     '.pz { position: relative; container-type: inline-size; background: center / 100% 100% no-repeat; }',
     '.pz-zona { position: absolute; left: var(--zx); top: var(--zy); width: var(--zw); height: var(--zh);',
     '  display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; }',
     '.bloque { border-style: solid; }',
     '.friso-pangden { height: 20px; background: url(friso_pangden.webp) repeat-x left center / auto 100%; }']
for nombre, e in salida.items():
    if nombre.startswith('_') or nombre == 'friso_pangden':
        continue
    if 'corte' in e:
        L.append(f'.bloque[data-p="{nombre}"] {{ {e["css"]} }}')
        continue
    if 'zona_segura' in e and 'pct' in e['zona_segura']:
        x, y, w, h = e['zona_segura']['pct']
        L.append(f'.pz[data-p="{nombre}"] {{ aspect-ratio: {e["px"][0]} / {e["px"][1]}; background-image: url({nombre}.webp); '
                 f'--zx: {x}%; --zy: {y}%; --zw: {w}%; --zh: {h}%; }}')
open(os.path.join(dst, 'plantillas.css'), 'w').write('\n'.join(L) + '\n')
print('plantillas.css')
