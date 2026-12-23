"""montes.py — los paisajes de la pieza, todos sobre el relieve real y ninguno con un encuadre de la web.

    python3 montes.py rupal 1920 1080 ../salida/rupal.png [--objetivo]
"""
import sys

import cv2
import numpy as np

import superficie as S
from base import F32, Ctx, blur, lum, mixc, ramp, smooth
from cuadro import Cuadro, camino, guarda
from paisajes import LEJANO, MONTANA, c_, material

CUMBRE = (74.5892, 35.2375)


def km(x, y, z):
    """km al este y al norte de la cumbre, y altura en metros (los mismos ejes que js/data.js de la web)"""
    return CUMBRE[0] + x / 90.92, CUMBRE[1] + y / 110.94, z


#              ojo                      mira                 campo  sol az, el   dónde queda el centro
VISTAS = dict(
    rupal=(km(-2.6, -10.8, 5000), km(0.15, 0, 6120), 45, 104, 9, (0.0, 0.0)))


def monte(nom, W, H, seed, cielo, nieve, roca, verde, aire, umbral=(0.10, 0.52), nubes=24, **mat):
    """→ ctx, V, T (cielo + montaña con aire), hay, lit, t. cielo: paradas del degradado; aire: (color, alcance m, máximo)"""
    ctx = Ctx(W, H, seed)
    o, m, f, az, el, dv = VISTAS[nom]
    V = S.Vista(W, H, o, m, f, desv=dv)
    u, v = ctx.uv()
    C, lit, ro, _ = material(ctx, V, az, el, nieve, roca, verde, umbral, **mat)
    hay = V.D > 0
    yb = np.where(hay.any(0), hay.argmax(0), H).astype(F32)
    vb = float(np.percentile(yb, 80)) / H + 0.04
    t = np.clip(v / vb, 0, 1)
    T = ramp(cielo, t)
    T = T + ((ctx.fbm(2.5, 4, sx=0.5) - 0.5) * nubes)[..., None] * c_(1, 1, .9)
    col, al, mx = aire
    k = np.clip(1 - np.exp(-np.maximum(V.D - 3000, 0) / al), 0, mx)
    C = C + (c_(*col) - C) * k[..., None]
    a = blur(hay.astype(F32), 0.6)
    T = T + (C - T) * np.where(hay, np.maximum(a, 0.5), 0)[..., None]
    return ctx, V, T, hay, lit, t


def _reg(V, hay, lejos=26000):
    reg = np.zeros(hay.shape, np.uint8)
    reg[hay] = MONTANA
    reg[hay & (V.D > lejos)] = LEJANO
    return reg


def rupal(W, H):
    """la pared más alta del mundo, con el primer sol: la montaña desnuda, entera"""
    ctx, V, T, hay, lit, t = monte('rupal', W, H, 4600, [(0, (26, 36, 76)), (0.45, (66, 76, 120)), (0.78, (170, 128, 130)), (1, (240, 178, 126))],
                                   ((90, 106, 164), (255, 224, 180)), ((44, 44, 76), (200, 124, 80)), ((38, 54, 62), (132, 116, 72)), ((150, 134, 160), 36000, 0.7),
                                   roca_u=(1.10, 1.40), mota=0.20, alba=(4560, 4980))
    u, v = ctx.uv()
    # la noche que aún duerme abajo: un velo frío en lo hondo del valle, que deja la pared sola
    n = ctx.fbm(4, 4, sx=0.6, sy=1.6)
    ve = smooth(4500, 3500, V.z + 500 * (n - 0.5)) * (1 - 0.75 * lit) * smooth(3500, 9000, V.D) * hay
    T = mixc(T, (104, 112, 152), 0.50 * ve)
    # la cumbre recibe el sol antes que nadie
    T = T * (1 + 0.10 * lit * smooth(5600, 7600, V.z) * hay)[..., None]
    l = lum(T)[..., None]
    T = l + (T - l) * np.where(hay, 1.12, 1.0)[..., None]
    cam = {0: camino([(0, .05), (1, .05), (1, .22), (0, .25)]),
           1: camino([(.48, .13), (.42, .22), (.55, .3), (.40, .45), (.62, .5), (.45, .7), (.75, .75), (.85, .5), (.98, .7), (.3, .9), (.2, .5), (.02, .4), (.05, .9)], 0.05, 0.04)}
    foco = ((V.D < 11500) & (V.z > 7300) & hay).astype(F32)
    return ctx, T, _reg(V, hay), V.caida(), hay.astype(np.uint8), cam, dict(tiza=c_(246, 228, 208), k_tiza=0.9, foco=foco), V


ESCENAS = dict(rupal=rupal)

if __name__ == '__main__':
    nom, W, H, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    ctx, T, reg, rumbo, pl, cam, ac, V = ESCENAS[nom](W, H)
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        cv2.imwrite(out, c.final()[..., ::-1])
        guarda(out.replace('.png', '_limpio.jpg'), c.limpio())
        c.guarda(out.replace('.png', '.npz'))
