#!/usr/bin/env python3
"""Perfil del horizonte visto desde la cima del Cho Oyu (para la firma de la identidad «Meseta»): para cada
acimut, el ángulo de elevación del relieve más alto (con curvatura y refracción), y qué cima lo forma.

    python3 horizonte_cima.py salida.json [az0 az1 paso]
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'codigo'))
import numpy as np            # noqa: E402
import escena as E            # noqa: E402
import terreno as TR          # noqa: E402
import render3d as R3         # noqa: E402

salida = sys.argv[1]
az0, az1, paso = (float(v) for v in sys.argv[2:5]) if len(sys.argv) > 4 else (20.0, 200.0, 0.25)
_, cum, _ = E.terreno()
x0, y0, z0 = cum['Cho Oyu']
z0 += 1.7
ds = np.geomspace(60.0, 160000.0, 900)
perfil = []
for az in np.arange(az0, az1 + 1e-6, paso):
    a = math.radians(az)
    mejor = -90.0
    for d in ds:
        h = E.altura_suelo(x0 + d * math.sin(a), y0 + d * math.cos(a))
        el = math.degrees(math.atan2(h - d * d / (2 * R3.R_EF) - z0, d))
        mejor = max(mejor, el)
    perfil.append([round(float(az), 2), round(mejor, 3)])
cimas = []
for nombre, (la, lo, hof) in TR.CUMBRES.items():
    x, y = (float(v) for v in TR.ll2xy(la, lo))
    if nombre in cum:
        x, y, hof = cum[nombre]
    d = math.hypot(x - x0, y - y0)
    if d < 100:
        continue
    az = math.degrees(math.atan2(x - x0, y - y0)) % 360
    el = math.degrees(math.atan2(hof - d * d / (2 * R3.R_EF) - z0, d))
    if az0 <= az <= az1:
        cimas.append(dict(nombre=nombre, az=round(az, 2), el=round(el, 3), km=round(d / 1000, 1), m=int(round(hof))))
json.dump(dict(desde='Cho Oyu, 8 188 m', perfil=perfil, cimas=cimas), open(salida, 'w'), ensure_ascii=False)
print('ok', len(perfil), 'acimutes;', cimas)
