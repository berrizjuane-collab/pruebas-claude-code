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


def trae(exr, W, H, expo=1.0, z=False):
    A, I, Z = lee(os.path.join(AQUI, '..', 'salida', exr))
    if z:
        return *trae(exr, W, H, expo), cv2.resize(np.minimum(Z, 1e4).astype(F32), (W, H), interpolation=cv2.INTER_NEAREST)
    A, I = cv2.resize(A.astype(F32), (W, H), interpolation=cv2.INTER_AREA), cv2.resize(I.astype(F32), (W, H), interpolation=cv2.INTER_NEAREST)
    a = np.clip(A[..., 3], 0, 1)
    return tono(A / np.maximum(a, 1e-3)[..., None], expo), a, np.where(a > 0.5, np.round(I), 0).astype(int)


def forma(T, U, k=9):
    """el pincel sigue la forma: el eje largo de los pliegues, visto a una escala mayor"""
    q = blur(lum(T), 3 * U)
    gy, gx = np.gradient(q)
    x2, y2, xy = blur(gx * gx, k * U), blur(gy * gy, k * U), blur(gx * gy, k * U)
    return (0.5 * np.arctan2(2 * xy, x2 - y2) + np.pi / 2).astype(F32)


AURORA = [(0, (15, 17, 32)), (0.18, (27, 33, 66)), (0.34, (46, 56, 98)), (0.50, (96, 100, 136)), (0.64, (170, 146, 146)), (0.80, (222, 186, 150)), (1.05, (246, 224, 184))]


def fondo(ctx, W, H, a, seed=1955, az=314.5, inc=4.2, alto=8560.0, hfov=26.7, desv=(0.0, 0.0), de=None, sol_az=(108, 24), rampa=AURORA, mar=(6500, 5500), aire=(128, 124, 156), nubes=((150, 142, 166), (232, 200, 176)),
          luces=((34, 38, 72), (82, 90, 138), (104, 78, 84), (232, 190, 160)), brillo=1.0, cierra=330):
    U = ctx.U
    u, v = ctx.uv()
    # ------------------------------------------------- el cielo: índigo de altura arriba, hueso y rosa hacia el horizonte
    k = int(cierra * U) | 1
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
    T = ramp(rampa, np.clip(luz * brillo, 0, 1.1))
    # ------------------------------------------------- el relieve desde la cima
    az = np.radians(az)
    de = de or CIMA
    lon, lat = de[0] + 5 * np.sin(az) / 98.4, de[1] + 5 * np.cos(az) / 110.8
    V = S.Vista(W, H, (*de, alto), (lon, lat, alto + 5000 * np.tan(np.radians(inc))), hfov, desv=desv)
    hay = V.D > 1200
    lam = V.lejos(*sol_az)
    far = np.clip(1 - np.exp(-np.maximum(V.D - 2000, 0) / 42000), 0, 0.93)
    g = R.malla()
    ey, ex = np.gradient(g, R.PASO)
    pen = np.hypot(ex, ey)
    pen = cv2.remap(pen.astype(F32), ((V.x - R.X0) / R.PASO - .5).astype(F32), ((R.Y1 - V.y) / R.PASO - .5).astype(F32), cv2.INTER_LINEAR)
    nie = smooth(1.15, 0.72, pen + 0.9 * (ctx.fbm(40, 4) - .5))
    l0, l1, l2, l3 = (c_(*x) for x in luces)                                 # roca y nieve, en sombra y al sol
    som = l0 + (l1 - l0) * nie[..., None]
    sol = l2 + (l3 - l2) * nie[..., None]
    C = som + (sol - som) * smooth(0.42, 0.88, lam)[..., None]
    C = C + (c_(*aire) - C) * far[..., None]
    # un mar de nubes tapa los valles y se come el horizonte
    nb = smooth(*mar, V.z + 900 * (ctx.fbm(7, 4, .5, 2.4) - .5)) * hay
    n0, n1 = (c_(*x) for x in nubes)
    nub = n0 + (n1 - n0) * smooth(0.35, 0.70, ctx.fbm(6, 4, .5, 2.6))[..., None]
    C = C + (nub - C) * (0.94 * nb)[..., None]
    T = np.where(hay[..., None], C, T)
    return T, hay, nb, fx, fy, d


def viste(ctx, F, a, I, B, hunde=0.40, sombra=(26, 29, 62), luz=(255, 212, 142), k_luz=0.24, k_som=0.52, centro=(.5, .45), nieve=None, lejos=None):
    """las figuras del render sobre el fondo B = (T, hay, nb, fx, fy, d): la luz del cuadro, los rumbos del pincel y el orden en que se pinta"""
    W, H, U = ctx.W, ctx.H, ctx.U
    u, v = ctx.uv()
    T, hay, nb, fx, fy, d = B
    # ------------------------------------------------- la luz del cuadro: sombras al índigo, luces al oro, pliegues más dibujados
    l = lum(F) / 255
    pi, su = I == 1, I == 6
    calor = np.clip((blur(F[..., 0] - F[..., 2], 2 * U) - 8) / 60, 0, 1)[..., None]                  # la sombra de lo cálido es vino, no verde
    som = c_(*sombra) + (c_(52, 24, 38) - c_(*sombra)) * calor
    G = F + (som - F) * (np.where(pi, 0.20, np.where(su, .30, k_som)) * smooth(0.40, 0.03, l))[..., None]
    G = G + (c_(*luz) - G) * (k_luz * smooth(0.42, 0.92, l))[..., None]
    G = G + (G - blur(G, 14 * U)) * np.where(pi, 0.22, np.where(su, .15, 0.45))[..., None]
    G = G + (G - blur(G, 2.2 * U)) * np.where(pi, 0.45, 0.20)[..., None]
    lg = lum(G)[..., None]
    G = lg + (G - lg) * np.where(pi, 0.92, 1.10)[..., None]
    G = np.where(pi[..., None], G * 1.07 + 3, G * 0.97)
    G = G * (1 - hunde * smooth(0.64, 1.05, v))[..., None]                                             # abajo se hunden en sombra: lo que importa está arriba
    if nieve is not None:
        G = np.where(su[..., None], nieve(np.clip(G, 0, 255)), G)
    if lejos is not None:                                                                              # el aire que hay delante: (color, 0..1)
        G = G + (lejos[0] - G) * lejos[1][..., None]
    T = T + (np.clip(G, 0, 255) - T) * a[..., None]
    reg = np.full((H, W), CIELO, np.uint8)
    reg[hay] = LEJANO
    reg[nb > .5] = NUBE
    fi = a > 0.5
    reg[fi] = CERCANO
    pl = np.zeros((H, W), np.uint8)
    pl[hay] = 1
    for i, k in ((6, 2), (2, 3), (3, 3), (5, 4), (7, 4), (4, 5), (1, 6)):
        pl[fi & (I == i)] = k
    ru = np.where(fi, forma(T, U), np.where(hay, np.nan, np.arctan2(fy, fx))).astype(F32)
    fo = cv2.dilate(np.isin(I, (1, 4, 5, 7)).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(F32)
    fo = np.maximum(fo, (fi & ~su & (v < 0.56)).astype(F32))
    pp = cv2.dilate(pi.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(F32)
    pr = np.clip(blur(np.maximum(0.92 * pp, 0.62 * fi), 2.5 * U), 0, 0.93)
    pr = np.maximum(pr, 0.7 * smooth(90, 180, blur(lum(T), 6 * U)) * ~fi)
    x, y = centro
    cam = {0: camino([(x, 0), (1, .1), (1, .5), (.9, .3), (0, .1), (0, .6), (.1, .3)]), 1: camino([(1, .9), (0, .9)]), 2: camino([(x, y + .4), (0, .9), (1, .8)]),
           3: camino([(x - .1, y), (x + .1, y + .4), (x - .05, y + .2), (x - .3, y), (.1, .95), (.35, .9), (x + .3, y), (.9, .95), (x + .15, y + .3)], .04, .05),
           4: camino([(.1, .9), (.33, .97), (x, .85), (.62, .97), (.88, .9)], .02, .02), 5: camino([(x - .1, y + .25), (x + .05, y + .25), (x + .05, y - .3)]),
           6: camino([(x - .12, y - .1), (x + .12, y - .1), (x, y - .15)])}
    firme = np.where(fi, 1.0, 1.6).astype(F32)
    return dict(ctx=ctx, T=T, reg=reg, rumbo=ru, planos=pl, caminos=cam, foco=fo, firme=firme, protege=pr, fondo=c_(14, 14, 22), tiza=c_(234, 227, 212), k_tiza=0.62, k_hueco=0.75)


def pinta(W, H, exr='tres.exr', expo=1.02, semilla=1955, luz=None, **k):
    ctx = Ctx(W, H, semilla)
    F, a, I = trae(exr, W, H, expo)
    return viste(ctx, F, a, I, fondo(ctx, W, H, a, **k), **(luz or {}))


if __name__ == '__main__':
    o = pinta(1920, 1080)
    cv2.imwrite(sys.argv[1], o['T'][..., ::-1].astype(np.uint8))
