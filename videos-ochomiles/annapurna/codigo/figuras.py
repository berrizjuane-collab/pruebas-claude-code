"""figuras.py — de los estudios modelados (personas/*.py) a imágenes objetivo con la paleta de la serie, y de ahí al cuadro.

    python3 figuras.py cuenco 1920 1080 ../salida/cuenco.png [--objetivo]
"""
import os
import sys

import cv2
import numpy as np

import superficie as S
from base import F32, Ctx, blur, lum, mix, mixc, ramp, smooth
from cuadro import Cuadro, camino, guarda
from paisajes import CERCANO, CIELO, LEJANO, MONTANA, NUBE, ROCA, c_, material
from personajes import AQUI
from revela import lee, tono

SAL = os.path.join(AQUI, '..', 'salida')


def trae(exr, W, H, expo=1.0):
    """→ color 0..255 sin premultiplicar, alfa, índice de objeto"""
    A, I, _ = lee(os.path.join(SAL, exr))
    A, I = cv2.resize(A.astype(F32), (W, H), interpolation=cv2.INTER_AREA), cv2.resize(I.astype(F32), (W, H), interpolation=cv2.INTER_NEAREST)
    a = np.clip(A[..., 3], 0, 1)
    return tono(A / np.maximum(a, 1e-3)[..., None], expo), a, np.where(a > 0.5, np.round(I), 0).astype(int)


def paleta(F, sombra=(34, 40, 78), luz=(255, 226, 180), ks=0.30, kl=0.12, donde=1.0):
    """las sombras hacia el azul, las luces hacia el ámbar: la misma mano en toda la pieza"""
    l = lum(F) / 255
    return F + ((c_(*sombra) - F) * (ks * smooth(0.42, 0.05, l))[..., None] + (c_(*luz) - F) * (kl * smooth(0.6, 0.95, l))[..., None]) * (donde if np.ndim(donde) == 0 else donde[..., None])


def forma(ctx, T, k=13):
    """el pincel sigue la forma: el eje largo de los pliegues, visto a una escala mayor"""
    q = blur(lum(T), 3 * ctx.U)
    gy, gx = np.gradient(q)
    x2, y2, xy = blur(gx * gx, k * ctx.U), blur(gy * gy, k * ctx.U), blur(gx * gy, k * ctx.U)
    return (0.5 * np.arctan2(2 * xy, x2 - y2) + np.pi / 2).astype(F32)


def focos(ctx, I, piel=(1,), finos=(), borde=5):
    """→ (dónde entra el pincel de punta, dónde el acabado carga menos)"""
    fo = cv2.dilate(np.isin(I, piel + finos).astype(np.uint8), np.ones((borde, borde), np.uint8)).astype(F32)
    pi = cv2.dilate(np.isin(I, piel).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(F32)
    pr = np.clip(blur(np.maximum(0.90 * pi, 0.45 * np.isin(I, piel + finos)), 2.5 * ctx.U), 0, 0.92)
    return fo, pr


def cuenco(W, H, modo='vacio'):
    """la lámpara, la mano y el cuenco: lo único encendido en un lienzo a oscuras"""
    ctx = Ctx(W, H, 21)
    u, v = ctx.uv()
    F, a, I = trae(f'cuenco_{modo}.exr', W, H, 1.25)
    # el fondo: la imprimación, con un halo cálido detrás del montón
    T = ramp([(0, (20, 21, 32)), (0.6, (36, 32, 42)), (1, (30, 26, 34))], v)
    T = mixc(T, (112, 66, 48), 0.55 * np.exp(-(((u - 0.60) / 0.30) ** 2 + ((v - 0.50) / 0.42) ** 2)))
    T = T * (0.84 + 0.32 * ctx.fbm(3, 4))[..., None]
    F = paleta(F, (30, 32, 60), (255, 230, 180), 0.22, 0.10)
    F = np.where((I == 5)[..., None], F * c_(1.14, 1.06, 0.92), F)             # el arroz, recién hecho
    az = (smooth(0.60, 0.95, u) * (I == 6))[..., None]
    F = F + (F * c_(0.80, 0.62, 0.55) - F) * az                                # el reflejo frío, solo insinuado
    a = a * (1 - smooth(0.968, 0.985, u) * smooth(0.30, 0.26, v))
    # la mesa se funde con el fondo: no hay horizonte
    me = (I == 6).astype(F32)
    ho = smooth(0.42, 0.66, v)
    F = np.where((I == 6)[..., None], T + (F * 1.05 - T) * ho[..., None], F)
    T = T + (F - T) * a[..., None]
    reg = np.full((H, W), CERCANO, np.uint8)
    reg[(I == 0) | (I == 6)] = CIELO
    fo, pr = focos(ctx, I, (1,), (2, 4, 5))
    pl = np.zeros((H, W), np.uint8)
    for i, q in ((6, 0), (2, 1), (5, 2), (4, 4), (1, 3)):
        pl[I == i] = q
    cam = {0: camino([(.95, .1), (.1, .15), (.1, .5), (.9, .5), (.9, .95), (.1, .95)]), 1: camino([(.42, .68), (.72, .68), (.6, .95)]),
           2: camino([(.45, .70), (.72, .70), (.60, .62), (.60, .48)], 0.05, 0.02), 3: camino([(1, .2), (.75, .15)]), 4: camino([(.75, .05), (.68, .4), (.6, .5), (.85, .2)])}
    ru = np.where(np.isin(I, (0, 6)), np.nan, forma(ctx, T, 9)).astype(F32)
    return ctx, T, reg, ru, pl, cam, dict(protege=pr, foco=fo, tiza=c_(248, 226, 190), k_tiza=0.55), I



def arrozal(W, H):
    """lo que la montaña da: el agua baja, se detiene en cada bancal y alguien la siembra"""
    import montes as M
    F, a, I = trae('arrozal.exr', W, H, 1.45)
    M.VISTAS['bancales'] = ((83.905, 28.285, 1600), (83.8935, 28.53, 3350), 50, 235, 24)
    ctx, V, T, hay, lit, t = M.monte('bancales', W, H, 5, [(0, (62, 92, 146)), (.55, (142, 158, 186)), (1, (250, 212, 164))], ((116, 128, 182), (255, 234, 204)),
                                     ((58, 62, 100), (168, 124, 104)), ((52, 74, 84), (128, 140, 104)), ((190, 184, 200), 42000, .55), roca_u=(1.20, 1.50))
    u, v = ctx.uv()
    # lejos, los bancales se aclaran con la bruma del valle
    F = paleta(F, (30, 44, 74), (255, 228, 172), 0.32, 0.14)
    lejos = smooth(0.52, 0.33, v) * np.isin(I, (6, 7, 8))
    l = lum(F)
    fil = (l - blur(l, 12 * ctx.U)) * smooth(0.60, 0.45, v) * np.isin(I, (6, 8))           # el filo de cada bancal
    F = F * (1 + 1.6 * fil / 100)[..., None] * (1 + 0.16 * (ctx.fbm(9, 3, sx=2.0, sy=0.8) - 0.5) * (I == 6))[..., None]
    F = F + (c_(178, 178, 176) - F) * (0.42 * lejos)[..., None]
    ni = smooth(0.40, 0.70, ctx.fbm(4, 4, sx=0.5, sy=1.8))
    T0 = T + (c_(226, 210, 192) - T) * (0.42 * smooth(0.24, 0.42, v) * (0.4 + 0.6 * ni))[..., None]
    Q = T0 + (F - T0) * a[..., None]
    # el agua quieta devuelve la montaña: se refleja el propio cuadro alrededor del horizonte
    hz = 0.355
    fila = np.clip(((2 * hz - v) * H), 0, H - 1).astype(F32)
    col = np.clip(u * W + (ctx.fbm(60, 2, sx=0.3, sy=2.5) - 0.5) * 16 * ctx.U, 0, W - 1).astype(F32)
    ref = cv2.remap(blur(T0, 1.5 * ctx.U), col, fila, cv2.INTER_LINEAR)
    ag = (I == 7).astype(F32) * 0.62
    Q = Q + (ref * c_(0.86, 0.88, 0.92) - Q) * ag[..., None]
    # la hora dorada: todo lo que toca el sol se calienta
    l = lum(Q)[..., None] / 255
    Q = Q * (1 + (c_(1.16, 1.04, 0.80) - 1) * smooth(0.25, 0.75, l)) * 1.06
    reg = np.full((H, W), CIELO, np.uint8)
    reg[hay] = LEJANO
    reg[I == 6], reg[I == 8] = ROCA, ROCA
    reg[(I == 7) | ((I > 0) & (I < 6))] = CERCANO
    fo, pr = focos(ctx, I, (1,), (2, 3))
    pl = np.zeros((H, W), np.uint8)
    pl[hay] = 1
    for i, q in ((6, 2), (8, 2), (7, 3), (5, 4), (3, 5), (2, 5), (1, 6)):
        pl[I == i] = q
    cam = {0: camino([(0, .05), (1, .05), (1, .2), (0, .25)]), 1: camino([(0, .2), (.6, .2), (.6, .35), (0, .35)]), 2: camino([(1, .15), (.6, .3), (0, .35), (.4, .45), (1, .5)]),
           3: camino([(0, .4), (.5, .45), (1, .6), (.3, .7), (0, .95), (1, .95)]), 4: camino([(1, .6), (.3, .6), (.55, .75), (1, .95)])}
    fo_ = forma(ctx, Q, 9)
    ru = np.where(np.isin(I, (1, 2, 3)), fo_, np.where(I == 5, -np.pi / 2, np.where(I == 7, 0.0, np.where(hay & (I == 0), V.caida(), np.nan)))).astype(F32)
    return ctx, Q, reg, ru, pl, cam, dict(protege=pr, foco=fo, tiza=c_(250, 232, 196), k_tiza=0.55, k_hueco=0.55), I


ESCENAS = dict(arrozal=arrozal, cuenco=cuenco, lleno=lambda W, H: cuenco(W, H, 'lleno'))

if __name__ == '__main__':
    nom, W, H, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    ctx, T, reg, rumbo, pl, cam, ac, I = ESCENAS[nom](W, H)
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        cv2.imwrite(out, c.final()[..., ::-1])
        c.guarda(out.replace('.png', '.npz'))
