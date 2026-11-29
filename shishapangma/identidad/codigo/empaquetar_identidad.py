#!/usr/bin/env python3
"""Empaqueta la identidad «Paiku» en Shishapangma_identidad.zip (sin las propuestas ni las fuentes del manual).

    python3 empaquetar_identidad.py <carpeta_identidad> <zip>
      (desde identidad/codigo: python3 empaquetar_identidad.py .. ../../Shishapangma_identidad.zip)
"""
import os
import sys
import zipfile

ident, destino = sys.argv[1], sys.argv[2]
RAIZ = 'Shishapangma_identidad_Paiku'
SUELTOS = ['README.md', 'Shishapangma_manual_Paiku.pdf', 'muestrario.html', 'piezas.css', 'tokens.css', 'tokens.json']
CARPETAS = {'plantillas': None, 'fuentes': None, 'codigo': ('.py', '.js')}

with zipfile.ZipFile(destino, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for f in SUELTOS:
        z.write(os.path.join(ident, f), f'{RAIZ}/{f}')
    for d, ext in CARPETAS.items():
        for n in sorted(os.listdir(os.path.join(ident, d))):
            ruta = os.path.join(ident, d, n)
            if os.path.isfile(ruta) and (ext is None or n.endswith(ext)):
                z.write(ruta, f'{RAIZ}/{d}/{n}')
    # el manual se rehace con su HTML y su hoja de estilo (las imágenes las regeneran los scripts)
    for n in ('manual.html', 'manual.css', 'piezas_manual.css'):
        z.write(os.path.join(ident, 'manual', n), f'{RAIZ}/manual/{n}')
print(f'{os.path.basename(destino)}: {os.path.getsize(destino) / 1e6:.1f} MB')
