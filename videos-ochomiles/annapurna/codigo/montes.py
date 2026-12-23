"""montes.py — los paisajes de alta montaña de la pieza, todos sobre el relieve real y ninguno con un encuadre de la web.

    python3 montes.py montana|sur|invierno|lungta 1920 1080 ../salida/montana.png [--objetivo]
"""
import sys

import cv2
import numpy as np

import superficie as S
from base import F32, Ctx, blur, mix, mixc, ramp, smooth
from cuadro import Cuadro, camino, guarda
from paisajes import CIELO, LEJANO, MONTANA, NUBE, ROCA, c_, material

#                 ojo                      mira                      campo  sol az, el
VISTAS = dict(
    montana=((83.690, 28.603, 4700), (83.826, 28.588, 7050), 46, 205, 22),
    sur=((83.842, 28.546, -260), (83.824, 28.594, 6900), 52, 84, 27),
    invierno=((83.765, 28.560, 7600), (83.822, 28.594, 7330), 40, 118, 12),
    lungta=((83.900, 28.526, 4250), (83.945, 28.499, 6150), 54, 215, 15))


def suelo(lon, lat):
    import relieve as R
    x, y = R.utm(lon, lat)
    return float(S.malla()['z'][int((S.Y1 - y) / S.P), int((x - S.X0) / S.P)])


def monte(nom, W, H, seed, cielo, nieve, roca, verde, aire, umbral=(0.10, 0.52), **mat):
    """→ ctx, V, T (cielo + montaña con aire), hay, lit. cielo: paradas del degradado; aire: (color, alcance m, máximo)"""
    ctx = Ctx(W, H, seed)
    o, m, f, az, el = VISTAS[nom]
    if o[2] < 0:                                                             # altura sobre el suelo
        o = (o[0], o[1], suelo(*o[:2]) - o[2])
    V = S.Vista(W, H, o, m, f)
    u, v = ctx.uv()
    C, lit, ro, _ = material(ctx, V, az, el, nieve, roca, verde, umbral, mota=0.22, **mat)
    hay = V.D > 0
    yb = np.where(hay.any(0), hay.argmax(0), H).astype(F32)
    vb = float(np.percentile(yb, 80)) / H + 0.04
    t = np.clip(v / vb, 0, 1)
    T = ramp(cielo, t)
    T = T + ((ctx.fbm(2.5, 4, sx=0.5) - 0.5) * 24)[..., None] * c_(1, 1, .9)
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


def montana(W, H):
    """desde el oeste, a la caída de la tarde: un montón de arroz"""
    ctx, V, T, hay, lit, t = monte('montana', W, H, 8091, [(0, (30, 34, 72)), (0.42, (74, 66, 112)), (0.74, (168, 112, 118)), (1, (246, 184, 128))],
                                   ((112, 116, 172), (255, 232, 190)), ((58, 52, 88), (184, 124, 88)), ((54, 56, 74), (168, 130, 82)), ((206, 150, 140), 42000, 0.72), roca_u=(1.24, 1.56))
    # primero crece el montón, desde la base hasta la punta; el cielo se enciende después, detrás
    cam = {0: camino([(.5, 1.0), (.1, .95), (.95, .95), (.8, .75), (.15, .72), (.75, .55), (.3, .5), (.62, .4), (.42, .33)], 0.04, 0.03), 1: camino([(0, .5), (1, .5), (1, .3), (0, .3), (0, .05), (1, .05)])}
    return ctx, T, _reg(V, hay), V.caida(), (~hay).astype(np.uint8), cam, dict(tiza=c_(248, 230, 204), k_tiza=0.8), V


def sur(W, H):
    """la pared, desde su pie: todo sube"""
    ctx, V, T, hay, lit, t = monte('sur', W, H, 1970, [(0, (22, 40, 88)), (0.5, (54, 86, 142)), (1, (138, 160, 192))],
                                   ((92, 112, 172), (250, 236, 214)), ((40, 48, 82), (150, 116, 100)), ((40, 52, 80), (128, 116, 100)), ((130, 148, 188), 30000, 0.7), roca_u=(1.12, 1.42))
    # un solo gesto, de abajo arriba; el cielo es lo último
    cam = {0: camino([(.45, 1.05), (.5, .8), (.47, .5), (.55, .12)], 0.03, 0.02), 1: camino([(.5, .2), (.5, -.1)], 0.05)}
    return ctx, T, _reg(V, hay), V.caida(), (~hay).astype(np.uint8), cam, {}, V


def invierno(W, H):
    """la arista en invierno: metal, viento y una luz que no calienta"""
    ctx, V, T, hay, lit, t = monte('invierno', W, H, 1987, [(0, (12, 18, 44)), (0.55, (34, 50, 88)), (1, (112, 128, 156))],
                                   ((66, 82, 128), (226, 224, 226)), ((26, 32, 58), (104, 98, 108)), ((36, 44, 66), (100, 96, 100)), ((112, 126, 158), 26000, 0.8), roca_u=(1.12, 1.45))
    # el filo primero, luego lo que cae a cada lado
    cam = {0: camino([(0, .3), (1, .1)]), 1: camino([(.42, .2), (.3, .5), (.6, .5), (.1, .95), (.95, .7), (.6, 1)], 0.05, 0.04)}
    return ctx, T, _reg(V, hay), V.caida(), hay.astype(np.uint8), cam, {}, V


def lungta(W, H):
    """el Machapuchare, que nadie puede pisar, desde dentro del Santuario"""
    ctx, V, T, hay, lit, t = monte('lungta', W, H, 1957, [(0, (44, 58, 110)), (0.5, (112, 112, 156)), (0.82, (206, 156, 158)), (1, (240, 190, 162))],
                                   ((104, 114, 172), (255, 218, 186)), ((44, 46, 80), (160, 104, 88)), ((38, 44, 68), (120, 100, 82)), ((182, 150, 170), 30000, 0.7), roca_u=(1.16, 1.46))
    return ctx, T, _reg(V, hay), V.caida(), hay.astype(np.uint8), {}, dict(tiza=c_(246, 228, 208), k_tiza=0.9), V


ESCENAS = dict(montana=montana, sur=sur, invierno=invierno, lungta=lungta)

if __name__ == '__main__':
    nom, W, H, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    ctx, T, reg, rumbo, pl, cam, ac, V = ESCENAS[nom](W, H)
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        cv2.imwrite(out, c.final()[..., ::-1])
        c.guarda(out.replace('.png', '.npz'))
