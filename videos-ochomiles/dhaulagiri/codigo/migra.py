"""migra.py — una imagen que nace de los trazos de la anterior: cada pincelada nueva sale de una vieja que se le parecía (en sitio, luz, color y gesto),
viaja y se acuesta en su lugar. Cada transición de la película tiene su propia ley de viaje: aquí solo está el parecido y el camino."""
import numpy as np
from scipy.spatial import cKDTree

import motor as MO
from base import F32, lum
from pintor import dibuja


def estira(R, k=6):
    """cada trazo, con k puntos repartidos a lo largo: (n, k, 2)"""
    P, ini, cnt = R['P'].astype(np.float64), R['ini'].astype(np.int64), R['cnt'].astype(np.int64)
    n = len(cnt)
    d = np.zeros(len(P))
    d[1:] = np.hypot(*(P[1:] - P[:-1]).T)
    d[ini] = 0
    s = np.cumsum(d)
    s0 = s[ini]
    L = s[ini + cnt - 1] - s0
    # abscisa global creciente: cada trazo ocupa su propio tramo
    u = s - np.repeat(s0, cnt) + np.repeat(np.arange(n) * 1e5, cnt)
    q = (np.arange(n) * 1e5)[:, None] + L[:, None] * np.linspace(0, 1, k)[None]
    return np.stack([np.interp(q.ravel(), u, P[:, i]) for i in (0, 1)], -1).reshape(n, k, 2)


def rasgos(P, R, sitio=1.0, luz=.9, color=.5, gesto=.35, ancho=.12):
    c = P.mean(1)
    v = P[:, -1] - P[:, 0]
    a = 2 * np.arctan2(v[:, 1], v[:, 0])
    C = R['c0'].astype(np.float64) / 255
    L = lum(R['c0']) / 255
    return np.c_[c / 960 * sitio, L * luz * 2, (C[:, 0] - C[:, 2]) * color * 2, np.cos(a) * gesto, np.sin(a) * gesto, np.log(np.maximum(R['w0'], .5)) * ancho]


def parejas(PA, A, PB, B, seed=1, azar=.10, **k):
    """para cada trazo de B, el de A del que nace"""
    fa, fb = rasgos(PA, A, **k), rasgos(PB, B, **k)
    r = np.random.default_rng(seed)
    _, i = cKDTree(fa).query(fb + r.normal(0, azar, fb.shape), k=1, workers=2)
    return i


def junta(P, B, w, c):
    """registro de trazos de k puntos con las señas de B"""
    n, k = P.shape[:2]
    R = {q: B[q] for q in ('tipo', 'fase', 'sem', 'seco', 'masc')}
    c = np.clip(c, 0, 255).astype(F32)
    return dict(R, P=P.reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * k, cnt=np.full(n, k, np.int32), w0=w.astype(F32), w1=w.astype(F32), c0=c, c1=c)


def viaje(PA, PB, u, giro=0.0, centro=(960.0, 540.0), arco=0.0, vuelta=None):
    """el camino de cada trazo, de A (u = 0) a B (u = 1). giro: lo que gira en grados alrededor de `centro` por el camino; arco: cuánto se levanta de la recta"""
    u = u[:, None, None]
    ce = np.asarray(centro, float)
    a, b = PA - ce, PB - ce
    # en polares respecto al centro, para que gire en vez de cruzar
    if giro:
        g = np.radians(giro)
        ca, sa = np.cos(g * u[:, :, 0]), np.sin(g * u[:, :, 0])
        a = np.stack([a[..., 0] * ca - a[..., 1] * sa, a[..., 0] * sa + a[..., 1] * ca], -1)
        cb, sb = np.cos(g * (u[:, :, 0] - 1)), np.sin(g * (u[:, :, 0] - 1))
        b = np.stack([b[..., 0] * cb - b[..., 1] * sb, b[..., 0] * sb + b[..., 1] * cb], -1)
    P = a * (1 - u) + b * u
    if arco:
        d = (b - a).mean(1, keepdims=True)
        n = np.stack([-d[..., 1], d[..., 0]], -1)
        P = P + n * arco * 4 * u * (1 - u)
    return P + ce


def pinta(C, R):
    if len(R['cnt']):
        dibuja(C, R, 0, len(R['cnt']), MO.diente(), MO.SS, MO.U)
    return C
