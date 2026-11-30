#!/usr/bin/env python3
"""Comprueba que una paleta no repite colores de la serie: distancia CIEDE2000 de cada color al más cercano de
las webs anteriores (serie_colores.json: los tokens :root de las nueve webs y de la antesala, y los colores de
las propuestas no elegidas del Dhaulagiri y del Shishapangma).  Y contraste WCAG de pares texto/fondo.

    python3 distancias.py            # comprueba las paletas de paletas.json
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def hex_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lab(h):
    r, g, b = (lin(c) for c in hex_rgb(h))
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = (0.2126 * r + 0.7152 * g + 0.0722 * b)
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def de2000(h1, h2):
    L1, a1, b1 = lab(h1); L2, a2, b2 = lab(h2)
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
    Cm = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360; h2p = math.degrees(math.atan2(b2, a2p)) % 360
    dL, dC = L2 - L1, C2p - C1p
    dh = h2p - h1p
    if C1p * C2p == 0: dh = 0
    elif dh > 180: dh -= 360
    elif dh < -180: dh += 360
    dH = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2))
    Lm, Cmp = (L1 + L2) / 2, (C1p + C2p) / 2
    hm = h1p + h2p
    if C1p * C2p != 0:
        hm = (h1p + h2p + 360) / 2 if abs(h1p - h2p) > 180 else (h1p + h2p) / 2
    T = 1 - 0.17 * math.cos(math.radians(hm - 30)) + 0.24 * math.cos(math.radians(2 * hm)) + \
        0.32 * math.cos(math.radians(3 * hm + 6)) - 0.20 * math.cos(math.radians(4 * hm - 63))
    dth = 30 * math.exp(-((hm - 275) / 25) ** 2)
    RC = 2 * math.sqrt(Cmp ** 7 / (Cmp ** 7 + 25 ** 7))
    SL = 1 + 0.015 * (Lm - 50) ** 2 / math.sqrt(20 + (Lm - 50) ** 2)
    SC = 1 + 0.045 * Cmp; SH = 1 + 0.015 * Cmp * T
    RT = -math.sin(math.radians(2 * dth)) * RC
    return math.sqrt((dL / SL) ** 2 + (dC / SC) ** 2 + (dH / SH) ** 2 + RT * (dC / SC) * (dH / SH))


def lum(h):
    r, g, b = (lin(c) for c in hex_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def serie():
    d = json.load(open(os.path.join(HERE, 'serie_colores.json')))
    return [(web, h, nom) for web, cols in d.items() for h, nom in cols.items()]


def mas_cercano(h, S):
    return min(((de2000(h, s), web, s, nom) for web, s, nom in S), key=lambda t: t[0])


if __name__ == '__main__':
    S = serie()
    pal = json.load(open(os.path.join(HERE, 'paletas.json')))
    ok = True
    for ident, p in pal.items():
        print(f'== {ident}')
        for nom, (h, rol) in p['colores'].items():
            d, web, s, n = mas_cercano(h, S)
            umbral = 6 if p.get('neutros') and nom in p['neutros'] else 10
            marca = 'ok ' if d >= umbral else 'MAL'
            ok &= d >= umbral
            print(f'  {marca} {nom:22s} {h}  ΔE {d:5.1f}  (más cerca: {web} {n} {s})')
        for a, b, minimo in p.get('pares', []):
            c = contraste(p['colores'][a][0], p['colores'][b][0])
            print(f'  {"ok " if c >= minimo else "MAL"} contraste {a} / {b}: {c:.1f}:1 (mín {minimo})')
            ok &= c >= minimo
    sys.exit(0 if ok else 1)
