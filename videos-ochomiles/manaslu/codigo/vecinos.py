"""vecinos.py — «Los que cierran el paso», 1954. De la escena en 3D (personas/sama.py) al cuadro pintado.

    python vecinos.py W H ../salida/vecinos.png [--objetivo]
"""
import os
import sys

import cv2
import numpy as np

import mani as MA
from base import F32, Ctx, blur, lum, mixc, ramp, smooth
from cuadro import Cuadro, camino, guarda
from paisajes import CERCANO, LEJANO, ROCA, c_
from samagaon import NIEBLA, abetos, tono

AQUI = os.path.dirname(os.path.abspath(__file__))
F, OX, OY, HOR = 54 / 36, .14, 1.40, .311                         # la cámara de sama.py
PIEL_, TOCADO, MURO, SUELO, LEJOS = 1, 4, 20, 21, 30


def lee(nom, W, H):
    import OpenEXR
    d = {k: v.pixels for p in OpenEXR.File(os.path.join(AQUI, '..', 'salida', nom)).parts for k, v in p.channels.items()}
    g = lambda *n: np.asarray(next(d[k] for k in d if any(k.endswith(x) for x in n)), F32)
    C, I, Z, N = g('Combined.RGBA', 'Combined'), g('Object Index.X', 'Object Index', 'IndexOB.X'), g('Depth.Z', 'Depth.V'), g('Normal.Z')
    r = lambda a, m: cv2.resize(a, (W, H), interpolation=m)
    return r(C, cv2.INTER_AREA), r(np.round(I), cv2.INTER_NEAREST).astype(int), r(np.minimum(Z, 400), cv2.INTER_NEAREST), r(N, cv2.INTER_AREA)


def vecinos(W, H, exr='sama.exr'):
    ctx = Ctx(W, H, 1954)
    u, v = ctx.uv()
    C, I, Z, NZ = lee(exr, W, H)
    A = np.clip(C[..., 3], 0, 1)
    n1, n2, n3 = ctx.fbm(3.0, 5, sx=.55, sy=1.5), ctx.fbm(7.5, 4, sx=.45, sy=1.8), ctx.fbm(1.5, 3)
    # la niebla: detrás de ella está la montaña, y no se ve
    N = ramp([(0, (150, 156, 164)), (.20, (180, 181, 181)), (.42, NIEBLA), (1, (200, 199, 194))], v + .10 * (n1 - .5))
    N = N * (.90 + .12 * n3 + .08 * n1)[..., None]
    N = N + (c_(232, 214, 172) - N) * (.42 * np.exp(-((u - .02) / .34) ** 2 - ((v - .18) / .30) ** 2) * (.6 + .8 * n1))[..., None]
    T = N.copy()
    reg, pl, ru = np.zeros((H, W), np.uint8), np.zeros((H, W), np.uint8), (-.04 + .5 * (n1 - .5)).astype(F32)
    reg[:] = 1
    ab = abetos(ctx, [(.050, .40, .62, .42), (.185, .39, .50, .26), (.275, .385, .43, .20), (.42, .38, .36, .13), (-.02, .40, .55, .25)], 11) * (.95 + .35 * n2) * smooth(.62, .30, v)[...]
    T = T + (c_(84, 92, 98) - T) * np.clip(ab, 0, 1)[..., None]
    reg[ab > .16], pl[ab > .16] = LEJANO, 1
    # lo que hay en la escena
    M = tono(C / np.maximum(A, 1e-3)[..., None], 1.22)
    l = lum(M)[..., None]
    sue, mur, lej, per = I == SUELO, I == MURO, I == LEJOS, (I > 0) & (I < 20)
    M = np.where((mur | sue)[..., None], l + (M - l) * .80, M)
    # suelo: nieve pisada, y la senda de tierra bajo los pies
    wx = OX + (u - .5) / F * Z
    p1, p2 = MA.ruido(wx + 60, Z + 9, .8, 31, 4), MA.ruido(wx + 60, Z * .7 + 9, 4.5, 32, 3)
    sen = np.exp(-((wx + .13) / .62) ** 2)
    pz = smooth(.26, .60, sen + .55 * (p2 - .5) + .3 * (p1 - .5))
    g = c_(190, 194, 202) * (.84 + .24 * p1 + .16 * (p2 - .5))[..., None]
    g = g + (c_(112, 98, 72) * (.6 + .8 * p2)[..., None] - g) * (.65 * smooth(.56, .70, .5 * p1 + .5 * p2) * (1 - sen))[..., None]
    g = g + (c_(84, 74, 64) * (.62 + .76 * p2)[..., None] - g) * (.90 * pz)[..., None]
    som = np.clip(lum(M) / 118, .42, 1.15)[..., None]
    M = np.where(sue[..., None], g * som, M)
    nie = smooth(.60, .86, NZ + .42 * (p2 - .5) + .30 * (ctx.fbm(50, 2) - .5)) * mur
    M = M + (c_(208, 214, 224) * np.clip(lum(M) / 100, .70, 1.15)[..., None] - M) * (.90 * nie)[..., None]
    # la gente de delante: un punto más de contraste y de color en la luz
    l = lum(M)[..., None]
    M = np.where(per[..., None], l + (M - l) * 1.04, M)
    M = np.where(per[..., None], 118 + (M - 118) * 1.10, M)
    nb = np.clip(1 - np.exp(-np.maximum(Z - 4.35, 0) / 3.9) + .20 * (n2 - .5) * smooth(5, 9, Z), 0, .985)
    nb = np.where(per, 0, nb)
    M = np.clip(M, 0, 255)
    M = M + (N - M) * nb[..., None]
    T = T + (M - T) * A[..., None]
    q = A > .5
    ru = np.where(q, np.nan, ru)
    ru = np.where(sue & q, .3 * (p1 - .5), ru)
    niebla = smooth(.40, .85, np.where(q, nb, 1 - np.clip(ab * 2, 0, 1)))
    reg[sue & q], pl[sue & q] = np.where(nb[sue & q] > .75, 1, CERCANO), 1
    reg[mur & q], pl[mur & q] = np.where(nb[mur & q] > .8, 1, ROCA), 2
    reg[lej & q], pl[lej & q] = LEJANO, 3
    reg[per], pl[per] = CERCANO, 4
    izq, der = per & (u < .245), per & (u > .565)
    pl[izq], pl[der] = 5, 6
    cen = per & ~izq & ~der
    pl[cen] = 7
    foco = np.zeros((H, W), F32)
    foco[per & np.isin(I, (1, 5, 8))] = 1
    foco = cv2.dilate(foco, np.ones((5, 5), np.uint8))
    foco[mur & q & (Z < 6.5)] = 1
    foco[lej & q & (Z < 9)] = 1
    pr = np.clip(np.maximum(.72 * niebla, .86 * blur((per & (I == 1)).astype(F32), 2 * ctx.U)), 0, .9)
    pr = np.maximum(pr, .45 * per)
    cam = {0: camino([(0, .05), (1, .1), (1, .3), (0, .3), (0, .5), (1, .5)]), 1: camino([(0, .4), (1, .4), (1, .8), (0, .8), (0, 1), (1, 1)]), 2: camino([(.5, .3), (.7, .2), (1, .1), (.8, .4), (1, .6), (.8, .9)], .05),
           3: camino([(.05, .3), (.2, .4), (.3, .4), (.55, .4)], .04), 5: camino([(.11, .25), (.10, .32), (.1, .5), (.05, .6), (.12, .75), (.1, 1)], .035, .03), 6: camino([(.70, .15), (.70, .28), (.62, .5), (.75, .5), (.68, .7), (.68, 1)], .035, .03),
           7: camino([(.39, .2), (.39, .30), (.45, .45), (.4, .6), (.42, .9), (.27, .50), (.27, .46)], .035, .03)}
    return ctx, T, reg, ru.astype(F32), pl, cam, dict(tiza=c_(244, 234, 212), k_tiza=.60, k_hueco=.42, foco=foco, protege=pr.astype(F32))


if __name__ == '__main__':
    W, H, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    a = vecinos(W, H, sys.argv[4] if len(sys.argv) > 4 and sys.argv[4].endswith('.exr') else 'sama.exr')
    ctx, T, reg, rumbo, pl, cam, ac = a
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        cv2.imwrite(out, c.final()[..., ::-1])
        guarda(out.replace('.png', '_limpio.jpg'), c.limpio())
        c.guarda(out.replace('.png', '.npz'))
