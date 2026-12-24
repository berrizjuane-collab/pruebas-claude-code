"""ilustra.py — pinta en pincel seco las dos ilustraciones de la propuesta y guarda el registro de cada trazo.

    python3 ilustra.py paisaje|personas [ancho]        → ../salida/<nombre>.png y .npz
"""
import os
import sys

import cv2
import numpy as np

from base import F32, blur, lum, smooth
from cuadro import Cuadro, camino

SAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'salida')
HUESO, NOCHE = np.array((234, 227, 212), F32), np.array((14, 14, 22), F32)


def paisaje(W, H):
    import gran_negro as G
    o = G.pinta(W, H)
    u, v = o['ctx'].uv()
    cx, cy = o['cima']
    # se mira la pirámide: el pincel de punta va a la cima, al pilar oeste y a las dos aristas
    foco = o['roca'] & (np.hypot((u * W - cx) / 0.36 / W, (v * H - cy) / 0.55 / H) < 1) | (o['d'] > 0) & (o['d'] < 16)
    x, y = cx / W, cy / H
    c = {0: camino([(x, y), (x + .1, y + .1), (1, .5), (1, .2), (.6, .05), (.3, .05), (0, .2), (0, .5)]), 1: camino([(0, .5), (x, y), (1, .75), (.5, .6), (0, .8)]), 2: camino([(0, .9), (1, .9)]), 3: camino([(0, .9), (1, 1)])}
    claro = 0.78 * smooth(70, 170, blur(lum(o['T']), 6 * o['ctx'].U)) * ~o['roca']      # en lo encendido, el fondo negro apenas asoma: si no, son motas
    return dict(ctx=o['ctx'], T=o['T'], reg=o['reg'], rumbo=o['rumbo'], planos=o['planos'], firme=o['firme'], caminos=c, foco=foco.astype(F32), fondo=NOCHE, tiza=HUESO, k_tiza=0.72, k_hueco=0.95, protege=claro)


def personas(W, H):
    import tres
    return tres.pinta(W, H)


if __name__ == '__main__':
    k, W = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1920
    os.makedirs(SAL, exist_ok=True)
    e = globals()[k](W, W * 9 // 16)
    q = Cuadro(e.pop('ctx'), e.pop('T'), e.pop('reg'), **e)
    cv2.imwrite(os.path.join(SAL, k + '.png'), q.final()[..., ::-1])
    q.guarda(os.path.join(SAL, k + '.npz'))
