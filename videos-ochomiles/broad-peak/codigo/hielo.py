"""hielo.py — las piezas de hielo cuarteado de la web, pintadas a pincel seco y rotas en placas que se mueven.

Una lámina de hielo es un mosaico: placas grandes (las que se separan), facetas dentro de cada placa y grietas claras y oscuras entre ellas.
Los azules son los de la web (h100 a h900). Cada placa se pinta por separado y sus pinceladas viajan con ella.
"""
import cv2
import numpy as np
from scipy.spatial import cKDTree

from base import F32, Ctx, blur, lum, mix, smooth
from pintor import dibuja, orientacion, pasada

RAMPA = np.array([(0xF4, 0xF8, 0xFA), (0xDC, 0xE8, 0xEF), (0xC3, 0xD8, 0xE4), (0xA4, 0xC3, 0xD8), (0x82, 0xA9, 0xC6), (0x5E, 0x8C, 0xB0), (0x3F, 0x6E, 0x96), (0x2A, 0x52, 0x76), (0x1B, 0x3A, 0x57), (0x10, 0x24, 0x3A)], F32)


def tono(v):
    """0 = el hielo más claro (h100), 1 = el más hondo"""
    v = np.clip(v, 0, 1) * (len(RAMPA) - 1)
    a = np.minimum(v.astype(int), len(RAMPA) - 2)
    f = (v - a)[..., None]
    return (RAMPA[a] * (1 - f) + RAMPA[a + 1] * f).astype(F32)


def _celdas(W, H, sitios, ax=1.0, onda=None):
    """índice de la celda de Voronoi de cada píxel y distancia a la frontera; ax > 1 alarga las celdas en horizontal"""
    y, x = np.mgrid[0:H, 0:W].astype(F32)
    if onda is not None:
        x, y = x + onda[0], y + onda[1]
    t = cKDTree(np.c_[sitios[:, 0] / ax, sitios[:, 1]])
    d, i = t.query(np.c_[(x / ax).ravel(), y.ravel()], k=2, workers=-1)
    a, b = np.minimum(i[:, 0], i[:, 1]).astype(np.int64), np.maximum(i[:, 0], i[:, 1]).astype(np.int64)
    return i[:, 0].reshape(H, W), (d[:, 1] - d[:, 0]).reshape(H, W).astype(F32), (((a * 7919 + b * 104729) % 1000) / 1000.0).reshape(H, W).astype(F32)


def lamina(W, H, seed=1, placas=44, ax=1.6, hondo=.55, luz=None, hueco=None):
    """→ T (color), P (placa de cada píxel), borde (distancia a la grieta grande). luz: mapa que aclara; hueco: máscara sin hielo"""
    r = np.random.default_rng(seed)
    g = Ctx(W, H, seed)
    on = (24 * (g.fbm(3, 3) - .5), 24 * (g.fbm(3, 3) - .5))
    s = np.c_[r.uniform(-60, W + 60, placas), r.uniform(-60, H + 60, placas)]
    for _ in range(3):                                      # se reparten un poco: ni rejilla ni grumos
        q = np.c_[r.uniform(0, W, 9000), r.uniform(0, H, 9000)]
        i = cKDTree(np.c_[s[:, 0] / ax, s[:, 1]]).query(np.c_[q[:, 0] / ax, q[:, 1]])[1]
        for k in range(placas):
            if (i == k).any():
                s[k] = .5 * s[k] + .5 * q[i == k].mean(0)
    P, bP, _ = _celdas(W, H, s, ax, on)
    nf = int(placas * 11)
    f = np.c_[r.uniform(-30, W + 30, nf), r.uniform(-30, H + 30, nf)]
    Fc, bF, par = _celdas(W, H, f, 1.25, (on[0] * .3, on[1] * .3))
    # cada placa tiene su hondura; cada faceta, la suya; y dentro de la faceta el hielo gira la luz como un prisma
    vp, vf = r.normal(0, .20, placas), r.normal(0, .085, nf)
    vf = vf + .22 * (r.random(nf) < .10) - .24 * (r.random(nf) < .08)
    an, y, x = r.uniform(0, 6.28, nf), *np.mgrid[0:H, 0:W].astype(F32)
    ap = r.uniform(0, 6.28, placas)
    rel = ((x - f[Fc, 0]) * np.cos(an[Fc]) + (y - f[Fc, 1]) * np.sin(an[Fc])) / np.sqrt(W * H / nf)
    rep = ((x - s[P, 0]) * np.cos(ap[P]) + (y - s[P, 1]) * np.sin(ap[P])) / np.sqrt(W * H / placas)
    v = hondo + vp[P] + vf[Fc] + .13 * rel + .20 * rep + .20 * (g.fbm(2.2, 4) - .5)
    if luz is not None:
        v = v - luz
    # escarcha pegada al borde de cada placa, grieta honda en medio, y unas pocas grietas blancas dentro
    lado = np.clip(rep * 1.6, -1, 1)
    v = v - (.16 + .12 * lado) * np.exp(-bP / 9.0) + .70 * np.exp(-(bP / 3.4) ** 2)
    gr = (par < .26) * np.exp(-(bF / 1.7) ** 2) * (.45 + .55 * smooth(.35, .65, g.fbm(6, 2)))
    v = v - .42 * gr
    T = tono(v)
    # rasguños blancos y burbujas
    ra = g.vnoise(8, 1, 9) * smooth(.62, .74, g.fbm(9, 3, 1, 7))
    T = T + (np.array((236, 243, 247), F32) - T) * (.30 * ra)[..., None]
    if hueco is not None:
        d = cv2.distanceTransform((~hueco).astype(np.uint8), cv2.DIST_L2, 5)
        T = T + (np.array((240, 246, 249), F32) - T) * (.80 * np.exp(-d / 16.0) + .25 * np.exp(-d / 90.0))[..., None]
    return np.clip(T, 0, 255).astype(F32), P.astype(np.int32), (an[Fc] * .5 + ap[P] * .5).astype(F32), s


def pinta(T, P, vale, seed=5, pases=((26, 70, None, .62), (13, 58, 12, .50), (7, 50, 12, .34), (4.2, 44, 13, .2)), rumbo=None):
    """las pinceladas de la lámina, placa a placa: ninguna cruza una grieta. → registro con la placa de cada trazo"""
    H, W = P.shape
    ctx = Ctx(W, H, seed)
    U = ctx.U
    # el color de otra placa hace de muro: el trazo se corta en la grieta
    muro = T + ((P * 97) % 7 * 1.0)[..., None] * 0
    reg = np.full((H, W), 2, np.uint8)
    th = orientacion(ctx, T, reg, rumbo)
    C = np.zeros((H, W, 3), F32)
    d = ctx.normal(.8)
    d /= d.std()
    Pv = np.where(vale, P, -9)
    borde = np.zeros((H, W), np.uint8)
    borde[:, 1:] |= (P[:, 1:] != P[:, :-1])
    borde[1:] |= (P[1:] != P[:-1])
    dist = cv2.distanceTransform(((1 - borde) * vale.astype(np.uint8)), cv2.DIST_L2, 5)
    out = []
    for k, (w, tol, thr, seco) in enumerate(pases, 1):
        p = pasada(ctx, C, 1, muro, reg, th, w / U, tol, thr, None, vale & (dist > .28 * w))
        if p is None:
            continue
        ini = np.concatenate([[0], np.cumsum(p['cnt'])[:-1]]).astype(np.int64)
        n = len(ini)
        # se recorta donde cambia de placa
        q = Pv[np.clip(p['P'][:, 1].astype(int), 0, H - 1), np.clip(p['P'][:, 0].astype(int), 0, W - 1)]
        pl = q[ini]
        cnt = p['cnt'].copy()
        for i in range(n):
            a = q[ini[i]:ini[i] + cnt[i]] != pl[i]
            if a.any():
                cnt[i] = max(2, int(a.argmax()))
        z = dict(P=p['P'], ini=ini, cnt=cnt, w0=np.full(n, p['w'], F32), w1=np.full(n, p['w'] * .9, F32), c0=p['col'], c1=p['col'], tipo=np.zeros(n, np.uint8), sem=p['sem'], seco=np.full(n, seco, F32), masc=np.zeros(n, np.int8),
                 fase=np.full(n, k, np.uint8), placa=pl.astype(np.int32))
        dibuja(C, z, 0, n, d, 1, U)
        out.append(z)
    k0, r = 0, {}
    for z in out:
        z['ini'] = z['ini'] + k0
        k0 += len(z['P'])
    return {k: np.concatenate([z[k] for z in out]) for k in out[0]}, C


if __name__ == '__main__':
    import time
    W, H = 1920, 1080
    t = time.time()
    hu = np.zeros((H, W), np.uint8)
    cv2.fillPoly(hu, [np.array([(948, 66), (1004, 236), (1050, 430), (1118, 640), (1090, 860), (1010, 1012), (900, 1030), (812, 880), (786, 668), (858, 440), (902, 232)])], 1)
    hu = hu.astype(bool)
    y, x = np.mgrid[0:H, 0:W]
    lu = .46 * np.exp(-(((x - 950) / 560) ** 2 + ((y - 560) / 620) ** 2)) - .20
    T, P, ru, s = lamina(W, H, 4, 34, 1.9, .56, lu.astype(F32), hu)
    R, C = pinta(T, P, ~hu, rumbo=ru)
    cv2.imwrite('../salida/hielo_T.jpg', T[..., ::-1], [1, 90])
    cv2.imwrite('../salida/hielo.jpg', np.clip(C, 0, 255)[..., ::-1].astype(np.uint8), [1, 90])
    print(len(R['cnt']), 'trazos', round(time.time() - t, 1), 's')
