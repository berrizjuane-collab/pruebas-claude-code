"""danza_fondo.py — el patio de la fiesta y, detrás, el macizo como se ve desde el oeste de Sikkim: el «Buda dormido» de la web, tendido en el horizonte.

    python3 danza_fondo.py SALIDA.jpg [ancho]
"""
import sys

import cv2
import numpy as np

import superficie as S
from base import F32, Ctx, blur, lum, mix, ramp, smooth
from cuadro import camino
from montes import nubes
from paisajes import LEJANO, MONTANA, material

c_ = lambda *q: np.array(q, F32)
OJO, MIRA, LENTE = np.array((0, -5.0, .78)), np.array((0, 0, 1.02)), 32            # la cámara del plató (figura/danza.py)
SOL = np.array((-.80, -.42, .46))
MURO, ALTO = 8.0, .92


def camara(W, H):
    d = MIRA - OJO
    d = d / np.linalg.norm(d)
    r = np.cross(d, (0, 0, 1.0))
    r /= np.linalg.norm(r)
    return np.stack([r, np.cross(r, d), d], 1), W * LENTE / 36


def rayos(W, H):
    M, f = camara(W, H)
    j, i = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5)
    return np.stack([(j - W / 2) / f, (H / 2 - i) / f, np.ones_like(j)], -1) @ M.T


def a_pantalla(P, W, H):
    M, f = camara(W, H)
    q = (P - OJO) @ M
    return W / 2 + f * q[..., 0] / q[..., 2], H / 2 - f * q[..., 1] / q[..., 2]


def losas():
    """el enlosado visto desde arriba, a 1,5 cm por píxel: piedras irregulares, gastadas, con su junta. → tono, junta"""
    n, m = 960, 1000
    g = Ctx(m, n, 41)
    r = np.random.default_rng(6)
    from scipy.spatial import cKDTree
    # piedras de cantero: una hilada tras otra, cada una de su largo, y ningún lado del todo recto
    P = np.array([(x + 24 * (f % 2) + r.normal(0, 9), y + r.normal(0, 3.5)) for f, y in enumerate(range(-30, n + 60, 38)) for x in range(-40, m + 80, 56)])
    y, x = np.mgrid[0:n, 0:m].astype(F32)
    e = np.stack([(x + 7 * (g.fbm(9, 3) - .5)) * .74, y + 7 * (g.fbm(11, 3) - .5)], -1).reshape(-1, 2)
    d, i = cKDTree(P * (.74, 1)).query(e, k=2)
    q = r.random(len(P)).astype(F32)[i[:, 0]].reshape(n, m)
    ju = smooth(3.4, .6, (d[:, 1] - d[:, 0]).reshape(n, m).astype(F32))
    return np.clip(.34 + .40 * q + .5 * (g.fbm(30, 4) - .5) + .3 * (g.fbm(4, 3) - .5), 0, 1), ju


def sikkim(W, H):
    ctx = Ctx(W, H, 1642)
    u, v = ctx.uv()
    V = S.Vista(W, H, (88.235, 27.300, 2300), (88.150, 27.70, 6500), 21.5, desv=(.0, -.165))
    hay = V.D > 0
    az, el = 232, 27
    C, lit, ro, _ = material(ctx, V, az, el, ((58, 74, 122), (232, 206, 178)), ((30, 32, 52), (128, 100, 88)), ((16, 28, 36), (52, 62, 50)), (.10, .62), roca_u=(1.05, 1.4), mota=.25, veta=.32)
    # cielo de otoño, limpio y hondo arriba, dorado donde toca las cumbres
    T = ramp([(0, (24, 44, 84)), (.45, (56, 88, 126)), (.8, (142, 152, 156)), (1, (206, 184, 158))], np.clip(v / .46, 0, 1) + .06 * (ctx.fbm(2.4, 4, sx=.5, sy=2) - .5))
    k = np.clip(1 - np.exp(-np.maximum(V.D - 7000, 0) / 40000), 0, .8)
    C = C + (ramp([(0, (92, 112, 146)), (1, (172, 164, 160))], smooth(1500, 7500, V.z)) - C) * k[..., None]
    T = np.where(hay[..., None], C, T)
    # la bruma de los valles, entre las sierras
    nu, nn = nubes(ctx, V, 2500, 4700, 4.0, .4, 2.6)
    nu = nu * smooth(7000, 20000, V.D) * hay
    T = mix(T, mix(c_(98, 116, 148), c_(206, 188, 170), smooth(.35, .7, nn)[..., None]), (.80 * nu)[..., None])
    # el pretil del patio, encalado, con su franja de almagre
    r = rayos(W, H)
    t = np.where(r[..., 2] < -1e-4, -OJO[2] / np.minimum(r[..., 2], -1e-4), 1e6)
    X, Y = OJO[0] + r[..., 0] * t, OJO[1] + r[..., 1] * t
    tm = (MURO - OJO[1]) / r[..., 1]
    zm, xm = OJO[2] + r[..., 2] * tm, r[..., 0] * tm
    piso = (Y < MURO)
    muro = ~piso & (zm < ALTO)
    h = np.clip(zm / ALTO, 0, 1)
    n = ctx.fbm(14, 4, sx=.6, sy=2)
    cal = mix(c_(92, 96, 124), c_(196, 172, 148), (.25 + .55 * n)[..., None])
    cal = np.where(((h > .66) & (h < .93))[..., None], mix(c_(70, 26, 26), c_(128, 52, 38), n[..., None]), cal)
    cal = np.where((h >= .93)[..., None], c_(214, 188, 156) * (.8 + .3 * n)[..., None], cal)
    cal = cal * (1 - .35 * smooth(.25, 0, h))[..., None]
    T = np.where(muro[..., None], cal, T)
    q, ju = losas()
    mx, my = ((X + 7.5) / .015).astype(F32), ((Y + 5.4) / .014).astype(F32)
    g = lambda a: cv2.remap(cv2.GaussianBlur(a.astype(F32), (0, 0), .9), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    le = smooth(1.5, 9, t)
    q, ju = g(q) * (1 - .5 * le) + .25 * le, g(ju) * (1 - .55 * le)
    pi = mix(c_(74, 60, 66), c_(206, 168, 132), q[..., None])
    pi = mix(pi, c_(40, 34, 46), (.60 * ju)[..., None])
    pi = pi * (1 - .34 * smooth(3.4, .8, t))[..., None]
    T = np.where(piso[..., None], pi, T)
    T = T * (1 - .16 * smooth(.35, .0, np.minimum(u, 1 - u) * 2.4))[..., None]
    reg = np.zeros((H, W), np.uint8)
    reg[hay] = MONTANA
    reg[hay & (V.D > 60000)] = LEJANO
    reg[muro | piso] = 5
    ru = V.caida()
    ru = np.where(nu > .5, .05, ru)
    ru = np.where(muro | piso, .04 * np.sin(5 * u), ru).astype(F32)
    pl = np.zeros((H, W), np.uint8)
    pl[hay] = 1
    pl[muro] = 2
    pl[piso] = 3
    T = np.where((piso | muro)[..., None], T * 1.16, T * 1.08)
    return ctx, np.clip(T, 0, 255), reg, ru, pl, {0: camino([(.5, .5), (.3, .2), (.7, .1)], .1)}, dict(tiza=c_(214, 214, 226), k_tiza=.5, k_hueco=.45), dict(piso=piso)


def sombras(Z, a, W, H):
    """la sombra de cada cuerpo en el suelo: cada punto que se ve se lleva, por el rayo del sol, hasta la losa. Z: distancia; a: alfa (ambos ya a W × H)"""
    k = 2
    M, f = camara(W, H)
    i, j = np.nonzero((a[::k, ::k] > .5) & (Z[::k, ::k] < 60))
    z = Z[::k, ::k][i, j]
    r = np.stack([(j * k + .5 - W / 2) / f, (H / 2 - i * k - .5) / f, np.ones(len(j))], -1) @ M.T
    P = OJO + r * z[:, None]
    P = P - SOL * (P[:, 2:] / SOL[2])
    x, y = a_pantalla(P, W, H)
    o = np.zeros((H, W), F32)
    q = (x > 0) & (x < W - 1) & (y > 0) & (y < H - 1)
    o[y[q].astype(int), x[q].astype(int)] = 1
    o = cv2.morphologyEx(o, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 11)))
    return np.clip(blur(o, 3.0) * 1.15, 0, 1)


if __name__ == '__main__':
    W = int(sys.argv[2]) if len(sys.argv) > 2 else 1920
    H = W * 9 // 16
    ctx, T, *_ = sikkim(W, H)
    if len(sys.argv) > 3:
        from cuadros import figura
        F, a, idx, Z, P = figura(sys.argv[3], W, H, .8)
        T = T * (1 - .62 * (sombras(Z, a, W, H) * _[-1]['piso']))[..., None]
        T = T * (1 - a[..., None]) + F * a[..., None]
    cv2.imwrite(sys.argv[1], T[..., ::-1])
