"""apuntes.py — los papeles clavados en la pared: un mapa de curvas de nivel del macizo (Copernicus GLO-30), un estudio a
lápiz de la arista y una nota de color. Todo sale de los mismos datos que el cuadro."""
import os

import cv2
import numpy as np

import terreno
import texturas
from base import F32, Ctx, blur, lum, smooth
from objetivo import escena
from pintor import HEBRA, Registro, dibuja, orientacion


def papel(ctx, tono=(226, 214, 190)):
    p = np.array(tono, F32) * (0.94 + 0.10 * ctx.fbm(2.2, 4))[..., None] * (0.985 + 0.03 * ctx.vnoise(400))[..., None]
    return np.repeat(np.repeat(p, 1, 0), 1, 1).astype(F32)


def mapa(ruta, W=900, H=1080):
    m = terreno.mallas()
    y0, y1, x0, x1 = 420, 420 + 1920, 700, 700 + 1600           # del prado (N) a la vertiente de Rupal (S)
    z = blur(m['z0'], 2.5)[y0:y1, x0:x1]
    z = cv2.resize(z, (W, H), interpolation=cv2.INTER_AREA)
    nd = cv2.resize(blur(m['ndvi'], 3)[y0:y1, x0:x1], (W, H), interpolation=cv2.INTER_AREA)
    nv = cv2.resize(blur(m['nieve'], 2)[y0:y1, x0:x1], (W, H), interpolation=cv2.INTER_AREA)
    ctx = Ctx(W, H, 7)
    P = papel(ctx, (232, 222, 198))
    P = P * (1 - 0.16 * smooth(0.45, 0.60, nd)[..., None] * np.array((1.0, 0.35, 0.9), F32))
    P = P * (1 - 0.13 * nv[..., None] * np.array((1.0, 0.45, 0.1), F32))
    gy, gx = np.gradient(z)
    P = P * (1 - 0.20 * np.clip((gx * 0.7 + gy * 0.7) / 40, 0, 1))[..., None]     # sombreado
    g = np.hypot(gx, gy) + 1e-3
    for paso, an, k in ((100, 0.55, 0.42), (500, 1.05, 0.80)):
        d = np.abs((z / paso + 0.5) % 1 - 0.5) * paso / g
        P = P + (np.array((120, 72, 44), F32) - P) * (k * np.clip(an + 0.5 - d, 0, 1))[..., None]
    for q in range(1, 6):                                          # cuadrícula
        P[:, W * q // 6] *= 0.86
        P[H * q // 6] *= 0.86
    b = 26
    M = np.ones((H, W), bool)
    M[b:-b, b:-b] = False
    P[M] = papel(ctx, (232, 222, 198))[M]
    cv2.rectangle(P, (b, b), (W - b, H - b), (70, 60, 56), 2, cv2.LINE_AA)
    for f in (0.25, 0.5, 0.75):                                    # pliegues
        P[:, int(W * f) - 1:int(W * f) + 1] *= 0.80
        P[:, int(W * f) + 1:int(W * f) + 4] *= 1.05
    P[H // 2 - 1:H // 2 + 1] *= 0.80
    # una vuelta de lápiz rojo en la cumbre
    i = np.unravel_index(np.argmax(z), z.shape)
    t = np.linspace(0.2, 2 * np.pi + 0.7, 60)
    c = np.stack([i[1] + 30 * np.cos(t) * (1 + 0.05 * t / 6), i[0] + 25 * np.sin(t)], -1)
    cv2.polylines(P, [c.astype(np.int32)], False, (168, 52, 44), 3, cv2.LINE_AA)
    cv2.imwrite(ruta, np.clip(P, 0, 255)[..., ::-1].astype(np.uint8))


def lapiz(ruta, W=1080, H=720):
    e = escena(W, H, log=lambda *a: None)
    ctx, U = e.ctx, e.ctx.U
    rng = np.random.default_rng(3)
    L = blur(lum(e.T), 2 * U) / 255.0
    th = orientacion(ctx, e.T, e.reg, e.dir)
    osc = np.clip(1.10 - L * 1.30, 0, 1) * (e.V.dist > 0)
    v = (np.arange(H, dtype=F32) / H)[:, None]
    u = (np.arange(W, dtype=F32) / W)[None]
    osc = osc * smooth(0.98, 0.66, v) * smooth(0.0, 0.10, u) * smooth(1.0, 0.90, u)
    bor = np.clip((e.V.borde if e.V.borde is not None else 0) * 1.0, 0, 1)
    n = 330000
    x, y = rng.integers(0, W, n), rng.integers(0, H, n)
    ok = rng.random(n) < osc[y, x] ** 1.6 * 0.85 + 0.8 * bor[y, x] * smooth(0.95, 0.70, v[y, 0])
    x, y = x[ok], y[ok]
    a = th[y, x] + rng.normal(0, 0.16, len(x))
    l_ = rng.uniform(7, 22, len(x)) * U * 1.8
    k = np.linspace(-0.5, 0.5, 4)
    P = np.stack([x[:, None] + l_[:, None] * k * np.cos(a)[:, None] + rng.normal(0, 0.5, (len(x), 4)), y[:, None] + l_[:, None] * k * np.sin(a)[:, None] + rng.normal(0, 0.5, (len(x), 4))], -1)
    R = Registro()
    g = rng.uniform(40, 96, len(x))[:, None] * np.array((1.0, 1.0, 1.05))
    R.anade(P.reshape(-1, 2), np.full(len(x), 4), 1.35, 0.9, g, g, HEBRA, 1, rng.integers(0, 2 ** 31, len(x)), 0.5, 0)
    C = papel(ctx, (236, 228, 210))
    z = ctx.normal(0.8)
    D = C.copy()
    dibuja(D, R.junta(), 0, len(R), (z / z.std()).astype(F32), 1, U)
    C = C + (D - C) * 0.70
    cv2.imwrite(ruta, np.clip(C, 0, 255)[..., ::-1].astype(np.uint8))


def color(ruta, W=720, H=480):
    from ilustracion import pinta, reduce_lanczos
    e = pinta(W, H, 1, hasta=2, log=lambda *a: None)
    ctx = e.ctx
    a = np.clip(e.C, 0, 255)
    v, u = np.mgrid[0:H, 0:W].astype(F32)
    d = np.minimum(np.minimum(u, W - u), np.minimum(v, H - v)) / ctx.U - 34 - 40 * (ctx.fbm(9, 3) - 0.5)
    k = smooth(-3, 3, d)[..., None]
    P = papel(ctx, (236, 228, 212))
    cv2.imwrite(ruta, np.clip(P + (a - P) * k, 0, 255)[..., ::-1].astype(np.uint8))


def prepara(log=print):
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(texturas.DIR, exist_ok=True)
    out = []
    for n, f in (('ap_mapa', mapa), ('ap_lapiz', lapiz), ('ap_color', color)):
        r = os.path.join(texturas.DIR, n + '.png')
        if not os.path.exists(r):
            f(r)
            log(f'  {n}')
        out.append(r)
    return out


if __name__ == '__main__':
    prepara()
