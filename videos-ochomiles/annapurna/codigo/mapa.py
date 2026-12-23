"""mapa.py — el papel de 1950: curvas de nivel del relieve real sobre un mapa plegado, visto en escorzo.

Las curvas salen del Copernicus DEM. Primero se pintan donde no son (el papel miente) y luego se corrigen.
"""
import cv2
import numpy as np

import relieve as R
import superficie as S
from base import F32, Ctx, blur, mixc, ramp, smooth
from cuadro import camino
from paisajes import CERCANO, c_

W, H = 1920, 1080
U = float(np.sqrt(W * H)) / 1946.0
# lon, lat → papel → pantalla: cuatro esquinas del encuadre, en km UTM
ESQ = np.array([(765.6, 3180.2), (793.4, 3174.6), (786.9, 3157.6), (765.2, 3162.4)], F32)      # arriba izq, arriba der, abajo der, abajo izq
G = cv2.getPerspectiveTransform(ESQ, np.array([(0, 0), (W, 0), (W, H), (0, H)], F32))
CIMA = (83.820, 28.596)


def pone(x, y):
    """km → píxeles"""
    p = np.stack([np.asarray(x, float), np.asarray(y, float), np.ones(np.shape(x))], -1) @ G.T
    return p[..., :2] / p[..., 2:]


def lonlat(ll):
    q = np.array([R.utm(*p) for p in ll]) / 1000
    return pone(q[:, 0], q[:, 1])


BUENA = [(83.700, 28.575), (83.725, 28.590), (83.752, 28.612), (83.778, 28.632), (83.802, 28.634), (83.815, 28.618), (83.8195, 28.604), CIMA]
MALA = [(83.700, 28.575), (83.712, 28.612), (83.742, 28.640), (83.760, 28.668), (83.788, 28.676), (83.806, 28.662), (83.812, 28.645)]


def altura(paso=6):
    z = S.malla()['z']
    return cv2.resize(blur(z.astype(F32), 7), (z.shape[1] // paso, z.shape[0] // paso), interpolation=cv2.INTER_AREA), paso * S.P / 1000


def papel():
    ctx = Ctx(W, H, 50)
    u, v = ctx.uv()
    z, p = altura()
    Gi = np.linalg.inv(G)
    X, Y = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    q = np.stack([X, Y, np.ones_like(X)], -1) @ Gi.T
    kx, ky = q[..., 0] / q[..., 2], q[..., 1] / q[..., 2]
    mx, my = ((kx - S.X0 / 1000) / p).astype(F32), ((S.Y1 / 1000 - ky) / p).astype(F32)
    dentro = lambda a, b=cv2.BORDER_REPLICATE: cv2.remap(a.astype(F32), mx, my, cv2.INTER_CUBIC, borderMode=b)
    gy, gx = np.gradient(z, p * 1000)
    som = dentro(blur(0.62 * gx * 1.0 + 0.62 * gy, 1.2))                       # sombreado del relieve, a la manera de los mapas viejos
    alt = dentro(z)
    T = ramp([(0, (188, 164, 124)), (.45, (206, 184, 144)), (1, (220, 202, 166))], np.clip(0.5 + 0.9 * (ctx.fbm(2.2, 4) - 0.5) + 0.2 * (0.5 - v), 0, 1))
    T = mixc(T, (150, 150, 104), 0.30 * smooth(3600, 1800, alt))                # valles
    T = mixc(T, (226, 224, 216), 0.62 * smooth(5000, 6600, alt))                # hielo
    T = T * (1 - 0.34 * np.clip(som, -0.55, 0.95))[..., None]
    # pliegues: el papel ha ido en un bolsillo
    for a, b, c, s in ((0.985, 0.17, -773.2 * 0.985 - 0.17 * 3168, 1), (0.985, 0.17, -781.6 * 0.985 - 0.17 * 3168, -1), (-0.17, 0.985, 0.17 * 776 - 0.985 * 3167.9, 1)):
        d = a * kx + b * ky + c
        d = d + 0.05 * (ctx.fbm(9, 3) - 0.5)
        T = T * (1 + s * 0.13 * np.exp(-np.abs(d) / 0.42) * np.sign(d))[..., None]
        T = mixc(T, (244, 232, 206), 0.55 * np.exp(-(d / 0.028) ** 2) * smooth(0.25, 0.6, ctx.fbm(14, 3)))
    T = mixc(T, (142, 104, 70), 0.42 * smooth(0.60, 0.74, ctx.fbm(3, 4)))        # manchas de té y de lluvia
    T = T * (1 - 0.40 * smooth(0.50, 1.10, np.hypot((u - 0.5) * 1.2, v - 0.5) * 1.5))[..., None]
    reg = np.full((H, W), CERCANO, np.uint8)
    ru = np.full((H, W), -0.16, F32)
    return ctx, T, reg, ru, np.zeros((H, W), np.uint8), {0: camino([(0, .1), (.2, .9), (.4, .1), (.6, .9), (.8, .1), (1, .9)], 0.04, 0.03)}, dict(tiza=c_(250, 240, 216), k_tiza=0.40, k_hueco=0.45), np.zeros((H, W), int)


def curvas(paso=250):
    """→ P (n, 7, 2) en su sitio, Q (n, 7, 2) donde las puso el mapa malo, ancho, color"""
    from skimage.measure import find_contours
    z, p = altura()
    P, w, col = [], [], []
    g = np.random.default_rng(3)
    for h in range(1500, 8001, paso):
        for c in find_contours(z, h):
            if len(c) < 14:
                continue
            xy = pone(S.X0 / 1000 + c[:, 1] * p, S.Y1 / 1000 - c[:, 0] * p)
            xy = np.stack([blur(xy[:, i][None].astype(F32), 1.2)[0] for i in (0, 1)], -1)
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
            n = int(s[-1] / 13)
            if n < 6:
                continue
            t = np.linspace(0, s[-1], n)
            L = np.c_[np.interp(t, s, xy[:, 0]), np.interp(t, s, xy[:, 1])]
            for i in range(0, n - 3, 6):
                q = L[i:i + 7]
                if len(q) < 7:
                    q = np.vstack([q, np.repeat(q[-1:], 7 - len(q), 0)])
                m = q[3]
                if -60 < m[0] < W + 60 and -60 < m[1] < H + 60:
                    P.append(q)
                    ma = h % 1000 == 0
                    w.append((3.4 if ma else 2.1) * (0.75 + 0.5 * m[1] / H))
                    col.append((78, 46, 40) if ma else (122, 82, 62))
    P, w, col = np.array(P, F32), np.array(w, F32) * U, np.array(col, F32)
    # la palabra necesita sitio: allí el dibujo se quedó sin hacer
    m = P[:, 3]
    k = ~((m[:, 0] > 1235) & (m[:, 0] < 1850) & (m[:, 1] > 70) & (m[:, 1] < 470)) | (g.random(len(P)) < 0.0)
    P, w, col = P[k], w[k], col[k] + g.normal(0, 7, (k.sum(), 1))
    ctx = Ctx(W, H, 9)
    dx, dy = (ctx.fbm(3.2, 2) - 0.5) * 420 * U, (ctx.fbm(3.2, 2) - 0.5) * 360 * U
    i = np.clip(P.astype(int), 0, (W - 1, H - 1))
    Q = P + np.stack([dx[i[..., 1], i[..., 0]], dy[i[..., 1], i[..., 0]]], -1)
    return P, Q.astype(F32), w, np.clip(col, 0, 255)


if __name__ == '__main__':
    import sys
    T = np.clip(papel()[1], 0, 255).astype(np.uint8).copy()
    P, Q, w, c = curvas()
    print(len(P), 'trazos de curva · cima en', lonlat([CIMA])[0])
    for a, k, s in zip(P, c, w):
        cv2.polylines(T, [a.astype(int)], False, k.tolist(), max(1, int(s)), cv2.LINE_AA)
    for l, k in ((BUENA, (190, 40, 50)), (MALA, (60, 60, 200))):
        cv2.polylines(T, [lonlat(l).astype(int)], False, k, 5, cv2.LINE_AA)
    cv2.imwrite(sys.argv[1], T[..., ::-1])
