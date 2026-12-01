#!/usr/bin/env python3
"""Proyecciones para la web: dónde cae cada cima, campo, rasgo y punto de la ruta en cada lámina (apaisada y
recorte vertical), con su visibilidad real (oculto o no tras el relieve), y el perfil de la ruta.

    python3 herramientas/proyectar.py <salida.json>

u, v en fracciones de la imagen (0..1).  Visibilidad: el relieve trazado en ese píxel no está más cerca que el punto.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np                     # noqa: E402
import escena as E                     # noqa: E402
import escenas as S                    # noqa: E402
import escenas_extra                   # noqa: E402,F401
import render3d as R3                  # noqa: E402
import terreno as TR                   # noqa: E402

W, H = 1280, 720                 # resolución del trazado de profundidad (misma cámara, proporción 16:9)
WM, HM = 5120, 2880              # master (para el recorte vertical)
WV = HM // 2                     # ancho del recorte vertical en el master

CORTOS = {'Dhaulagiri I': 'dh1', 'Dhaulagiri II': 'dh2', 'Dhaulagiri III': 'dh3', 'Dhaulagiri IV': 'dh4',
          'Dhaulagiri V': 'dh5', 'Dhaulagiri VI': 'dh6', 'Churen Himal': 'churen', 'Churen Himal Este': 'churen_e',
          'Putha Hiunchuli': 'putha', 'Gurja Himal': 'gurja', 'Tukuche Peak': 'tukuche', 'Nilgiri Norte': 'nilgiri',
          'Tilicho': 'tilicho', 'Annapurna I': 'ann1', 'Annapurna Sur': 'ann_sur', 'Gangapurna': 'gangapurna',
          'Annapurna III': 'ann3', 'Machapuchare': 'machapuchare'}
CAMPOS_Z = {'CB': 4700, 'C1': 5850, 'C2': 6500, 'C3': 7300, 'Cima': 8167}
RASGOS = [('chhonbardan', 'Glaciar Chhonbardan', (-200.0, 5630.0)),
          ('cascada', 'Cascada de hielo', (2600.0, 3196.0)),
          ('collado', 'Collado noreste', (3875.0, 1359.0)),
          ('arista', 'Arista noreste', (2249.0, 957.0)),
          ('piramide', 'Pirámide cimera', (700.0, 160.0)),
          ('cara_norte', 'Cara norte', (-350.0, 2600.0))]


def cimas():
    niv, cum, _ = E.terreno()
    out = []
    for nombre, (la, lo, h) in TR.CUMBRES.items():
        if nombre in cum:
            x, y, _ = cum[nombre]
        else:
            x, y = (float(v) for v in TR.ll2xy(la, lo))
        out.append((CORTOS[nombre], nombre, h, x, y, float(h)))
    return out


def ruta_densa(paso=40.0):
    pts = S.CASCADA_NO + S.ARISTA_NE[1:]
    out = []
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / paso))
        for k in range(n):
            t = k / n
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    out.append(pts[-1])
    return out


def proyectar_escena(clave):
    esc = dict(S.ESCENAS[clave])
    cam = E.camara_de(esc, W, H)
    niv, _, _ = E.terreno()
    buf = R3.render(cam, niv, sol=None, dlod=esc.get('dlod', 32000.0))
    prof = buf['dist']
    cv = S.RECORTE_V.get(clave, 0.5) * WM
    x0v = min(max(cv - WV / 2, 0), WM - WV)

    def P(x, y, z):
        u, v, d = cam.proyectar(np.array([x]), np.array([y]), np.array([z]))
        u, v = float(u[0]), float(v[0])
        dh = float(math.hypot(x - cam.x, y - cam.y))
        if not (np.isfinite(u) and np.isfinite(v)):
            return None
        # profundidad más lejana en una ventanita bajo el punto: las cimas que asoman por poco cuentan como visibles
        ui, vi = int(np.clip(u, 1, W - 2)), int(np.clip(v, 1, H - 3))
        ventana = prof[vi - 1:vi + 2, ui - 1:ui + 2]
        p = float(np.max(np.where(np.isfinite(ventana), ventana, 1e12)))
        vis = bool(0 <= u < W and 0 <= v < H and p > dh * 0.94 - 60)
        uh, vh = u / W, v / H
        uv = (uh * WM - x0v) / WV
        return dict(h=[round(uh, 4), round(vh, 4)], v=[round(uv, 4), round(vh, 4)], vis=vis, d=round(dh))

    res = {'cimas': [], 'campos': [], 'rasgos': [], 'ruta': []}
    for cid, nombre, cota, x, y, z in cimas():
        p = P(x, y, z)
        if p and -0.05 < p['h'][0] < 1.05 and -0.05 < p['h'][1] < 1.05:
            res['cimas'].append(dict(id=cid, nombre=nombre, cota=cota, **p))
    for cid, (x, y) in S.CAMPOS.items():
        z = E.altura_suelo(x, y) + 3
        p = P(x, y, z)
        if p and p['d'] > 60:
            res['campos'].append(dict(id=cid, cota=CAMPOS_Z[cid], **p))
    for rid, nombre, (x, y) in RASGOS:
        p = P(x, y, E.altura_suelo(x, y) + 3)
        if p and p['d'] > 60:
            res['rasgos'].append(dict(id=rid, nombre=nombre, **p))
    for (x, y) in ruta_densa():
        p = P(x, y, E.altura_suelo(x, y) + 3)
        if p and p['d'] > 30:
            res['ruta'].append([p['h'][0], p['h'][1], p['v'][0], int(p['vis'])])
    print(clave, len(res['cimas']), 'cimas', sum(c['vis'] for c in res['cimas']), 'visibles;',
          len(res['ruta']), 'puntos de ruta', flush=True)
    return res


def perfil():
    """Distancia acumulada (km) y cota (m) a lo largo de la ruta, con los campos marcados."""
    pts = ruta_densa(60.0)
    out, acc = [], 0.0
    prev = None
    for (x, y) in pts:
        if prev:
            acc += math.hypot(x - prev[0], y - prev[1])
        prev = (x, y)
        out.append([round(acc / 1000, 3), round(E.altura_suelo(x, y))])
    marcas = {}
    for cid, (x, y) in S.CAMPOS.items():
        k = int(np.argmin([math.hypot(x - a, y - b) for a, b in pts]))
        marcas[cid] = out[k][0]
    return dict(puntos=out, campos=marcas, cotas=CAMPOS_Z)


if __name__ == '__main__':
    salida = sys.argv[1] if len(sys.argv) > 1 else 'proyecciones.json'
    datos = dict(laminas={k: proyectar_escena(k) for k in S.ORDEN_WEB}, perfil=perfil(),
                 recorte_v=S.RECORTE_V, nota='u, v en fracciones de cada imagen; h = apaisada 16:9, v = recorte 1:2')
    json.dump(datos, open(salida, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('ok', salida, os.path.getsize(salida) // 1024, 'KB')
