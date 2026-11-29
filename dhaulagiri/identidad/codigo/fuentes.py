#!/usr/bin/env python3
"""Descarga las fuentes de la identidad (woff2, por subconjuntos) y sus licencias OFL, y escribe fuentes.css.

    python3 fuentes.py <carpeta_fuentes>
"""
import os
import re
import sys
import urllib.request

DST = sys.argv[1]
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
FAMILIAS = {  # familia Google Fonts -> (pesos, carpeta en google/fonts, subconjuntos que se conservan)
    'Yatra One': ('400', 'yatraone', ('devanagari', 'latin-ext', 'latin')),
    'Martel': ('400;700', 'martel', ('devanagari', 'latin-ext', 'latin')),
    'Kalam': ('400;700', 'kalam', ('latin-ext', 'latin')),
}


def get(url, binario=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60) as r:
        d = r.read()
    return d if binario else d.decode('utf-8')


os.makedirs(DST, exist_ok=True)
css_out = ['/* Fuentes de la identidad «Thak Khola» (SIL Open Font License 1.1). Generado por codigo/fuentes.py. */']
for fam, (pesos, carpeta, subs) in FAMILIAS.items():
    url = 'https://fonts.googleapis.com/css2?family=' + fam.replace(' ', '+') + ':wght@' + pesos + '&display=swap'
    css = get(url)
    for sub, bloque in re.findall(r'/\* ([\w-]+) \*/\s*(@font-face \{.*?\})', css, re.S):
        if sub not in subs:
            continue
        peso = re.search(r'font-weight: (\d+)', bloque).group(1)
        src = re.search(r'url\((https://[^)]+\.woff2)\)', bloque).group(1)
        rango = re.search(r'unicode-range: ([^;]+);', bloque).group(1)
        nombre = f"{carpeta}-{peso}-{sub}.woff2"
        with open(os.path.join(DST, nombre), 'wb') as f:
            f.write(get(src, True))
        css_out.append(f"@font-face {{ font-family: '{fam}'; font-style: normal; font-weight: {peso}; font-display: swap;\n"
                       f"  src: url({nombre}) format('woff2'); unicode-range: {rango}; }}")
        print('ok', nombre)
    lic = get(f'https://raw.githubusercontent.com/google/fonts/main/ofl/{carpeta}/OFL.txt')
    with open(os.path.join(DST, f'OFL-{carpeta}.txt'), 'w') as f:
        f.write(lic)
with open(os.path.join(DST, 'fuentes.css'), 'w') as f:
    f.write('\n'.join(css_out) + '\n')
print('fuentes.css')
