#!/usr/bin/env python3
"""Descarga las fuentes de la identidad «Meseta» (woff2, subconjuntos latín y latín extendido), un subconjunto
mínimo de Noto Serif Tibetan para el nombre tibetano, sus licencias OFL, y escribe fuentes.css.

    python3 fuentes.py <carpeta_fuentes>
"""
import os
import re
import sys
import urllib.parse
import urllib.request

DST = sys.argv[1]
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
FAMILIAS = {  # familia de Google Fonts -> (ejes css2, carpeta en google/fonts, subconjuntos)
    'Unbounded': (':wght@400;600;800', 'unbounded', ('latin-ext', 'latin')),
    'Literata': (':ital,wght@0,400;0,600;1,400', 'literata', ('latin-ext', 'latin')),
    'Red Hat Mono': (':wght@400;500', 'redhatmono', ('latin-ext', 'latin')),
}


def get(url, binario=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60) as r:
        d = r.read()
    return d if binario else d.decode('utf-8')


os.makedirs(DST, exist_ok=True)
css_out = ['/* Fuentes de la identidad «Meseta» del Cho Oyu (SIL Open Font License 1.1). Generado por codigo/fuentes.py. */']
for fam, (ejes, carpeta, subs) in FAMILIAS.items():
    css = get('https://fonts.googleapis.com/css2?family=' + fam.replace(' ', '+') + ejes + '&display=swap')
    grupos = {}   # (estilo, subconjunto, url) -> pesos: las variables sirven el mismo archivo para todos los pesos
    for sub, bloque in re.findall(r'/\* ([\w-]+) \*/\s*(@font-face \{.*?\})', css, re.S):
        if sub not in subs:
            continue
        peso = int(re.search(r'font-weight: (\d+)', bloque).group(1))
        estilo = re.search(r'font-style: (\w+)', bloque).group(1)
        src = re.search(r'url\((https://[^)]+\.woff2)\)', bloque).group(1)
        rango = re.search(r'unicode-range: ([^;]+);', bloque).group(1)
        grupos.setdefault((estilo, sub, src, rango), []).append(peso)
    for (estilo, sub, src, rango), pesos in grupos.items():
        p0, p1 = min(pesos), max(pesos)
        nombre = f"{carpeta}-{p0 if p0 == p1 else f'{p0}-{p1}'}{'i' if estilo == 'italic' else ''}-{sub}.woff2"
        with open(os.path.join(DST, nombre), 'wb') as f:
            f.write(get(src, True))
        w = str(p0) if p0 == p1 else f'{p0} {p1}'
        css_out.append(f"@font-face {{ font-family: '{fam}'; font-style: {estilo}; font-weight: {w}; font-display: swap;\n"
                       f"  src: url({nombre}) format('woff2'); unicode-range: {rango}; }}")
        print('ok', nombre, flush=True)
    lic = get(f'https://raw.githubusercontent.com/google/fonts/main/ofl/{carpeta}/OFL.txt')
    with open(os.path.join(DST, f'OFL-{carpeta}.txt'), 'w') as f:
        f.write(lic)
# el nombre tibetano (ཇོ་བོ་དབུ་ཡག): un subconjunto mínimo de Noto Serif Tibetan, solo con sus ocho signos
TIBETANO = 'ཇོ་བོ་དབུ་ཡག'
css = get('https://fonts.googleapis.com/css2?family=Noto+Serif+Tibetan&text=' + urllib.parse.quote(''.join(sorted(set(TIBETANO)))))
src = re.search(r'url\((https://[^)]+)\)', css).group(1)
rango = re.search(r'unicode-range: ([^;]+);', css).group(1)
with open(os.path.join(DST, 'notoseriftibetan-jobodbuyag.woff2'), 'wb') as f:
    f.write(get(src, True))
with open(os.path.join(DST, 'OFL-notoseriftibetan.txt'), 'w') as f:
    f.write(get('https://raw.githubusercontent.com/notofonts/tibetan/main/OFL.txt'))
css_out.append("@font-face { font-family: 'Noto Serif Tibetan'; font-style: normal; font-weight: 400; font-display: swap;\n"
               f"  src: url(notoseriftibetan-jobodbuyag.woff2) format('woff2'); unicode-range: {rango}; }}")
print('ok notoseriftibetan-jobodbuyag.woff2', flush=True)
with open(os.path.join(DST, 'fuentes.css'), 'w') as f:
    f.write('\n'.join(css_out) + '\n')
print('fuentes.css')
