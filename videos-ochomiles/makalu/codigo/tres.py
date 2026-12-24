"""tres.py — 16 de mayo de 1955: Jean Franco, Guido Magnone y el sirdar Gyalzen Norbu en la cima. El cuadro entero: figuras, relieve y cielo.

La misma aureola de gran_negro.py, pero sin arder: el cielo sigue ahora el contorno de tres personas y no el de la montaña.
El relieve del fondo es el que se ve desde la cima mirando al noroeste: allí casi todo queda por debajo, menos el Everest. Interpretación, no retrato.
"""
import os
import sys

import cv2
import numpy as np

import superficie as S
import relieve as R
from base import F32, Ctx, blur, lum, ramp, smooth
from cuadro import camino
from gran_negro import CIMA, hebras, norma

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, 'personas'))
from revela import lee, tono  # noqa: E402

CIELO, NUBE, MONTANA, ROCA, LEJANO, CERCANO = range(6)
c_ = lambda *a: np.array(a, F32)


def trae(exr, W, H, expo=1.0):
    A, I, _ = lee(os.path.join(AQUI, '..', 'salida', exr))
    A, I = cv2.resize(A.astype(F32), (W, H), interpolation=cv2.INTER_AREA), cv2.resize(I.astype(F32), (W, H), interpolation=cv2.INTER_NEAREST)
    a = np.clip(A[..., 3], 0, 1)
    return tono(A / np.maximum(a, 1e-3)[..., None], expo), a, np.where(a > 0.5, np.round(I), 0).astype(int)


def forma(T, U, k=9):
    """el pincel sigue la forma: el eje largo de los pliegues, visto a una escala mayor"""
    q = blur(lum(T), 3 * U)
    gy, gx = np.gradient(q)
    x2, y2, xy = blur(gx * gx, k * U), blur(gy * gy, k * U), blur(gx * gy, k * U)
    return (0.5 * np.arctan2(2 * xy, x2 - y2) + np.pi / 2).astype(F32)


def fondo(ctx, W, H, a, seed=1955):
    U = ctx.U
    u, v = ctx.uv()
    # ------------------------------------------------- el cielo: índigo de altura arriba, hueso y rosa hacia el horizonte
    k = int(330 * U) | 1
    lleno = cv2.morphologyEx(np.pad((a > 0.5).astype(np.uint8), k), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))[k:-k, k:-k]      # sin los huecos entre ellos
    d = cv2.distanceTransform(1 - lleno, cv2.DIST_L2, 5).astype(F32) / U
    gy, gx = np.gradient(blur(d, 30 * U))
    g = np.hypot(gx, gy) + 1e-4
    py, px = np.gradient(blur(ctx.fbm(2.6, 2), 26 * U))
    pn = np.hypot(px, py).std() * 2.8 + 1e-9
    fx, fy = 0.95 * gx / g - 0.35 + 0.8 * py / pn, 0.95 * gy / g - 0.30 - 0.8 * px / pn
    fx, fy = blur(fx, 30 * U), blur(fy, 30 * U)
    m = np.hypot(fx, fy) + 1e-6
    fx, fy = (fx / m).astype(F32), (fy / m).astype(F32)
    r = np.random.default_rng(seed)
    l1 = norma(hebras(norma(blur(r.standard_normal((H, W), F32), 13 * U)), fx, fy, int(120 * U), 1.6))
    l2 = norma(hebras(norma(blur(r.standard_normal((H, W), F32), 2.6 * U)), fx, fy, int(50 * U), 1.2))
    lengua = 0.8 * l1 + 0.25 * l2
    ab = smooth(0.15, 1.02, v)
    luz = 0.09 + 0.50 * ab ** 1.7
    luz = luz + np.exp(-d / 95.0) * (0.17 + 0.085 * lengua) + 0.034 * lengua * (0.6 + 0.8 * np.exp(-d / 260.0))
    T = ramp([(0, (15, 17, 32)), (0.18, (27, 33, 66)), (0.34, (46, 56, 98)), (0.50, (96, 100, 136)), (0.64, (170, 146, 146)), (0.80, (222, 186, 150)), (1.05, (246, 224, 184))], np.clip(luz, 0, 1.1))
    # ------------------------------------------------- el relieve desde la cima
    az = np.radians(314.5)
    lon, lat = CIMA[0] + 5 * np.sin(az) / 98.4, CIMA[1] + 5 * np.cos(az) / 110.8
    V = S.Vista(W, H, (*CIMA, 8560.0), (lon, lat, 8560.0 + 5000 * np.tan(np.radians(4.2))), 26.7)
    hay = V.D > 1200
    lam = V.lejos(108, 24)
    far = np.clip(1 - np.exp(-np.maximum(V.D - 2000, 0) / 42000), 0, 0.93)
    g = R.malla()
    ey, ex = np.gradient(g, R.PASO)
    pen = np.hypot(ex, ey)
    pen = cv2.remap(pen.astype(F32), ((V.x - R.X0) / R.PASO - .5).astype(F32), ((R.Y1 - V.y) / R.PASO - .5).astype(F32), cv2.INTER_LINEAR)
    nie = smooth(1.15, 0.72, pen + 0.9 * (ctx.fbm(40, 4) - .5))
    som = c_(34, 38, 72) + (c_(82, 90, 138) - c_(34, 38, 72)) * nie[..., None]
    sol = c_(104, 78, 84) + (c_(232, 190, 160) - c_(104, 78, 84)) * nie[..., None]
    C = som + (sol - som) * smooth(0.42, 0.88, lam)[..., None]
    aire = c_(128, 124, 156)
    C = C + (aire - C) * far[..., None]
    # un mar de nubes tapa los valles y se come el horizonte
    nb = smooth(6500, 5500, V.z + 900 * (ctx.fbm(7, 4, .5, 2.4) - .5)) * hay
    nub = c_(150, 142, 166) + (c_(232, 200, 176) - c_(150, 142, 166)) * smooth(0.35, 0.70, ctx.fbm(6, 4, .5, 2.6))[..., None]
    C = C + (nub - C) * (0.94 * nb)[..., None]
    T = np.where(hay[..., None], C, T)
    return T, hay, nb, fx, fy, d


def pinta(W, H):
    ctx = Ctx(W, H, 1955)
    U = ctx.U
    u, v = ctx.uv()
    F, a, I = trae('tres.exr', W, H, 1.02)
    T, hay, nb, fx, fy, d = fondo(ctx, W, H, a)
    # ------------------------------------------------- la luz del cuadro: sombras al índigo, luces al oro, pliegues más dibujados
    l = lum(F) / 255
    pi = I == 1
    calor = np.clip((blur(F[..., 0] - F[..., 2], 2 * U) - 8) / 60, 0, 1)[..., None]                  # la sombra de lo cálido es vino, no verde
    som = c_(26, 29, 62) + (c_(52, 24, 38) - c_(26, 29, 62)) * calor
    G = F + (som - F) * (np.where(pi, 0.20, 0.52) * smooth(0.40, 0.03, l))[..., None]
    G = G + (c_(255, 212, 142) - G) * (0.24 * smooth(0.42, 0.92, l))[..., None]
    G = G + (G - blur(G, 14 * U)) * np.where(pi, 0.22, 0.45)[..., None]
    G = G + (G - blur(G, 2.2 * U)) * np.where(pi, 0.45, 0.20)[..., None]
    lg = lum(G)[..., None]
    G = lg + (G - lg) * np.where(pi, 0.92, 1.10)[..., None]
    G = np.where(pi[..., None], G * 1.07 + 3, G * 0.97)
    # abajo se hunden en sombra: lo que importa está arriba
    G = G * (1 - 0.40 * smooth(0.64, 1.05, v))[..., None]
    T = T + (np.clip(G, 0, 255) - T) * a[..., None]
    reg = np.full((H, W), CIELO, np.uint8)
    reg[hay] = LEJANO
    reg[nb > .5] = NUBE
    fi = a > 0.5
    reg[fi] = CERCANO
    pl = np.zeros((H, W), np.uint8)
    pl[hay] = 1
    for i, k in ((2, 2), (5, 3), (4, 4), (1, 5)):
        pl[fi & (I == i)] = k
    ru = np.where(fi, forma(T, U), np.where(hay, np.nan, np.arctan2(fy, fx))).astype(F32)
    fo = cv2.dilate(np.isin(I, (1, 4, 5)).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(F32)
    fo = np.maximum(fo, (fi & (v < 0.56)).astype(F32))
    pp = cv2.dilate(pi.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(F32)
    pr = np.clip(blur(np.maximum(0.92 * pp, 0.62 * fi), 2.5 * U), 0, 0.93)
    pr = np.maximum(pr, 0.7 * smooth(90, 180, blur(lum(T), 6 * U)) * ~fi)
    cam = {0: camino([(.5, 0), (1, .1), (1, .5), (.9, .3), (0, .1), (0, .6), (.1, .3)]), 1: camino([(1, .9), (0, .9)]),
           2: camino([(.4, .5), (.6, .9), (.45, .7), (.2, .5), (.1, .95), (.35, .9), (.8, .5), (.9, .95), (.65, .8)], .04, .05),
           3: camino([(.1, .9), (.33, .97), (.52, .85), (.62, .97), (.88, .9)], .02, .02), 4: camino([(.4, .7), (.55, .7), (.55, .1)]),
           5: camino([(.38, .3), (.62, .3), (.5, .25)])}
    firme = np.where(fi, 1.0, 1.6).astype(F32)
    return dict(ctx=ctx, T=T, reg=reg, rumbo=ru, planos=pl, caminos=cam, foco=fo, firme=firme, protege=pr, fondo=c_(14, 14, 22), tiza=c_(234, 227, 212), k_tiza=0.62, k_hueco=0.75)


if __name__ == '__main__':
    o = pinta(1920, 1080)
    cv2.imwrite(sys.argv[1], o['T'][..., ::-1].astype(np.uint8))
