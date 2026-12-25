"""nubes.py — nubes hechas de bultos redondos, con base que se deshace: cada bulto es media esfera con su luz y su sombra."""
import cv2
import numpy as np
from numba import njit, prange

from base import F32, blur, smooth


@njit(fastmath=True, parallel=True, cache=True)
def _bultos(H, W, X, Y, R, Z):
    h = np.full((H, W), -1e6, np.float32)
    for i in prange(H):
        for k in range(len(X)):
            dy = i + .5 - Y[k]
            r = R[k]
            if abs(dy) >= r:
                continue
            a = (r * r - dy * dy) ** .5
            j0, j1 = max(0, int(X[k] - a)), min(W, int(X[k] + a) + 2)
            for j in range(j0, j1):
                q = r * r - dy * dy - (j + .5 - X[k]) ** 2
                if q > 0:
                    s = Z[k] + q ** .5
                    if s > h[i, j]:
                        h[i, j] = s
    return h


def siembra(rng, centros, n, abre=1.0, chico=.10, grande=.50):
    """de unas masas grandes (x, y, r) salen n bultos: muchos pequeños en el borde de arriba, pocos y grandes dentro"""
    c = np.array(centros, float)
    p = c[:, 2] ** 2 / (c[:, 2] ** 2).sum()
    k = rng.choice(len(c), n, p=p)
    u = rng.random(n)
    a = rng.uniform(0, 2 * np.pi, n)
    d = np.sqrt(rng.random(n)) * abre
    r = c[k, 2] * (chico + (grande - chico) * u ** 2.2) * (1.15 - .55 * d)
    x, y = c[k, 0] + np.cos(a) * d * c[k, 2] * 1.25, c[k, 1] + np.sin(a) * d * c[k, 2] * .80
    z = -(d ** 2) * c[k, 2] * .5 + rng.normal(0, .12, n) * c[k, 2]
    return x, y, r, z


def cumulo(ctx, centros, n, sol=(-.72, -.45, .53), luz=(255, 232, 200), sombra=(112, 132, 156), medio=None, seed=1, hilacha=.5, base=None, **k):
    """→ color (H, W, 3) y opacidad (H, W). centros en píxeles; base: altura (px) por debajo de la cual se deshace"""
    W, H = ctx.W, ctx.H
    rng = np.random.default_rng(seed)
    x, y, r, z = siembra(rng, centros, n, **k)
    # los bultos no son bolas perfectas: cada uno lleva pegados otros más pequeños
    m = 5
    a = rng.uniform(0, 2 * np.pi, (n, m))
    x2, y2 = x[:, None] + np.cos(a) * r[:, None] * .78, y[:, None] + np.sin(a) * r[:, None] * .70
    r2 = r[:, None] * rng.uniform(.28, .52, (n, m))
    z2 = z[:, None] + r[:, None] * rng.uniform(.0, .45, (n, m))
    X, Y, R, Z = (np.concatenate([p, q.ravel()]).astype(np.float64) for p, q in ((x, x2), (y, y2), (r, r2), (z, z2)))
    h = _bultos(H, W, X, Y, R, Z)
    hay = h > -1e5
    U = ctx.U
    ru = ctx.fbm(26, 5) - .5
    ru2 = ctx.fbm(70, 3) - .5
    piso = float(h[hay].min()) if hay.any() else 0
    h = np.where(hay, h, piso)
    h = .55 * blur(h, 5.0 * U) + .45 * blur(h, 15 * U) + (15 * ru + 3 * ru2) * U
    gy, gx = np.gradient(blur(h, 2.2 * U))
    n_ = np.stack([-gx, -gy, np.full_like(gx, 1.05)], -1)
    n_ /= np.linalg.norm(n_, axis=-1, keepdims=True)
    s = np.array(sol, float)
    s /= np.linalg.norm(s)
    li = np.clip((n_ @ s.astype(F32) + .22) / 1.22, 0, 1)
    # sombra de unos bultos sobre otros, y el hueco entre ellos
    ao = np.clip((blur(h, 26 * U) - h) / (70 * U), 0, 1)
    som = np.zeros_like(h)
    for q in range(1, 9):
        dx, dy = s[0] * q * 9 * U, s[1] * q * 9 * U
        M = np.float32([[1, 0, -dx], [0, 1, -dy]])
        som = np.maximum(som, np.clip((cv2.warpAffine(h, M, (W, H), borderMode=cv2.BORDER_REPLICATE) - h - q * 9 * U * .75) / (30 * U), 0, 1))
    li = li * (1 - .50 * som) * (1 - .30 * ao)
    so, lu = np.array(sombra, F32), np.array(luz, F32)
    me = np.array(medio, F32) if medio is not None else .5 * (so + lu)
    t = smooth(.10, .92, li)[..., None]
    C = np.where(t < .5, so + (me - so) * (2 * t), me + (lu - me) * (2 * t - 1))
    C = C * (1 - .20 * ao)[..., None]
    al = blur(hay.astype(F32), 13 * U)
    al = smooth(.24, .78, al + hilacha * 1.15 * (ru + .45 * ru2) * smooth(.02, .35, al))
    if base is not None:
        b = np.asarray(base, F32)
        yy = np.arange(H, dtype=F32)[:, None]
        al = al * smooth(60 * U, -40 * U, yy - b + 120 * U * ru)
    return C.astype(F32), al.astype(F32)
