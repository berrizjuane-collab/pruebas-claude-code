"""aguja3d.py — la punta de roca donde caben pocas personas. La forma es inventada; lo que dice la web es que es una aguja de roca.

Un cuerpo tallado a planos, con las capas inclinadas y sus grietas, sacado de un campo de distancias: así las manos saben dónde está la piedra.
"""
import os

import numpy as np

from base import smooth

CAJA = ((.30, 2.25), (-.35, 1.86), (-1.15, .80))


def _ruido(seed=3, n=48):
    r = np.random.default_rng(seed)
    k = r.normal(size=(n, 3))
    k /= np.linalg.norm(k, axis=1, keepdims=True)
    return k, r.random(n) * 6.283, r.random(n)


def _nubes(p, f, seed):
    k, a, _ = _ruido(seed, 14)
    s = 0
    for i in range(14):
        s = s + np.sin((p @ k[i]) * f * (.7 + .05 * i) + a[i])
    return s / 14 ** .5


PLANOS = [((-.93, .30, .22), .10), ((-.70, .28, .66), .16), ((.05, .26, .96), .26), ((.72, .34, .60), .40), ((.90, .42, -.10), .52), ((-.52, .40, -.75), .26), ((.30, .36, -.88), .42), ((-.30, .955, .05), .36), ((.42, .90, .10), .42)]
CIMA = np.array((1.02, 1.40, -.22))
BUZA = np.array((.40, .86, .30)) / np.linalg.norm((.40, .86, .30))                          # la normal de las capas
_r = np.random.default_rng(23)
CAPA = np.cumsum(np.r_[-1.2, _r.choice((.045, .07, .10, .16, .24), 60, p=(.26, .26, .22, .16, .10))])           # ninguna capa tiene el grueso de la de al lado
SALE = (_r.random(64) - .5) * np.r_[np.diff(CAPA), .1, .1, .1, .1][:64].clip(.05, .2) * 1.0
VETA = _r.random(64)


def _capas(p):
    b = p @ BUZA + .035 * _nubes(p, 3.2, 21) + .010 * _nubes(p, 11.0, 24)
    i = np.clip(np.searchsorted(CAPA, b, 'right') - 1, 0, 58)
    f = np.minimum(b - CAPA[i], CAPA[i + 1] - b)
    return b, i, f


def _pasa(v, i, j, f, a):
    """de un bloque al de al lado sin escalón de un solo punto"""
    w = .5 + .5 * smooth(0, a, f)
    return v[i] * w + v[j] * (1 - w)


def sdf(p):
    """distancia, con signo, a la roca: negativa dentro"""
    p = np.asarray(p, float)
    q = p - CIMA
    w = .050 * np.stack([_nubes(p, 3.6, 11), .6 * _nubes(p, 3.6, 12), _nubes(p, 3.6, 13)], -1) + .018 * np.stack([_nubes(p, 11.0, 14), 0 * p[..., 0], _nubes(p, 11.0, 15)], -1)
    q = q + w
    d = -1e9
    for n, o in PLANOS:
        n = np.array(n) / np.linalg.norm(n)
        d = np.maximum(d, q @ n - o * (.56 + .30 * np.clip(-q[..., 1], 0, 2)))
    b, i, f = _capas(p)
    j = np.clip(np.where(b - CAPA[i] < CAPA[i + 1] - b, i - 1, i + 1), 0, 58)
    ro = smooth(-.6, .5, _nubes(p, 4.0, 25))                                                  # unas juntas se abren y otras no
    d = d - _pasa(SALE, i, j, f, .020) * .30 + .011 * ro * np.exp(-(f / .011) ** 2)
    k, a, l = _ruido(77, 9)
    for j in range(9):                                                                        # caras planas y aristas: la piedra rota no tiene curvas
        x = (p @ k[j]) / (.13 + .36 * l[j]) + a[j]
        d = d + (.020 + .062 * l[j]) * (np.abs(x - np.floor(x) - .5) - .25)
    for v, e, k in ((p @ np.array((.55, -.18, .81)), .31, 22), (p @ np.array((.80, .20, -.56)), .43, 26)):       # diaclasas: cortan unos bloques y se pierden en otros
        v = v + .035 * _nubes(p, 4.0, k)
        n = np.floor(v / e).astype(int)
        u = v / e - n
        blo = _pasa(np.random.default_rng(k).random(64), n % 64, (n + np.where(u < .5, -1, 1)) % 64, np.minimum(u, 1 - u) * e, .024)
        d = d - (blo - .5) * .050 + .018 * smooth(-.3, .7, _nubes(p, 3.0, k + 1)) * np.exp(-(np.minimum(u, 1 - u) * e / .012) ** 2)
    return d + .0085 * _nubes(p, 22.0, 31) + .0034 * _nubes(p, 64.0, 32)


def malla(paso=.0125):
    """→ puntos, triángulos, color"""
    k = round(paso * 1e4)
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache', f'aguja_{k}.npz')
    if not os.path.exists(f):
        from skimage.measure import marching_cubes
        e = [np.arange(a, b, paso) for a, b in CAJA]
        G = np.stack(np.meshgrid(*e, indexing='ij'), -1)
        D = np.concatenate([sdf(G[i:i + 16]) for i in range(0, len(G), 16)]).astype(np.float32)
        V, F, _, _ = marching_cubes(D, 0.0, spacing=(paso,) * 3)
        V = V + [c[0] for c in CAJA]
        # solo el trozo grande
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        n, l = connected_components(coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (len(V), len(V))), False)
        g = np.bincount(l).argmax()
        m = np.cumsum(l == g) - 1
        F = m[F[l[F[:, 0]] == g]]
        V = V[l == g]
        e = coo_matrix((np.ones(len(F) * 6), (np.r_[F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]], np.r_[F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]])), (len(V), len(V))).tocsr()
        w = 1 / np.maximum(np.asarray(e.sum(1)).ravel(), 1)[:, None]
        for q in (.6, -.62) * 5:                                               # lija fina: fuera los escalones de la rejilla, sin encoger la piedra
            V = V + q * ((e @ V) * w - V)
        N = normales(V, F)
        if (N * (V - CIMA + (0, .6, 0))).sum(1).mean() < 0:
            F = F[:, ::-1]
            N = -N
        np.savez(f, V=V.astype(np.float32), F=F.astype(np.int32), N=N.astype(np.float32), C=color(V, N).astype(np.float32))
    d = np.load(f)
    return d['V'], d['F'], d['C']


def normales(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    o = np.zeros_like(V)
    for k in range(3):
        np.add.at(o, F[:, k], n)
    return o / (np.linalg.norm(o, axis=1, keepdims=True) + 1e-12)


def color(V, N):
    """esquisto oscuro con una veta de mármol ocre que se parte, y nieve solo donde hay repisa"""
    _, i, f = _capas(V)
    r = np.random.default_rng(15).random((64, 3))[i]
    C = np.array((.112, .102, .108)) * (.78 + .50 * r[:, :1]) + np.array((.060, .034, .004)) * r[:, 1:2] ** 2
    fi = np.sin((V @ BUZA + .05 * _nubes(V, 3.0, 45)) * 210 + 5 * _nubes(V, 9.0, 46))[:, None] * np.clip(.35 + 1.1 * _nubes(V, 2.2, 47), 0, 1)[:, None]      # el hojaldre fino del esquisto, a rachas
    C = C * (1 + .06 * fi)
    ve = smooth(.80, .86, VETA[i]) * smooth(-.9, .1, _nubes(V, 3.0, 44))
    C = C + (np.array((.30, .215, .125)) * (.90 + .07 * fi) - C) * ve[:, None] * .75
    C = C * (1 + .20 * _nubes(V, 14.0, 41)[:, None]) * (1 + .16 * _nubes(V, 2.4, 47)[:, None])
    C = C * (.62 + .38 * smooth(.0, .012, f))[:, None]
    s = smooth(.70, .90, N[:, 1] + .08 * _nubes(V, 9.0, 42)) * smooth(-.2, .5, _nubes(V, 2.2, 43)) * smooth(1.35, 1.05, V[:, 1])
    return np.clip(C + (np.array((.80, .82, .86)) - C) * s[:, None] * .92, .01, .95)


def apoya(p, m=.02, dir_=None):
    """el punto de la piedra más cercano a p, a m metros de su piel → punto, normal"""
    p = np.asarray(p, float).copy()
    e = np.eye(3) * .012
    for _ in range(14):
        g = np.array([sdf(p + e[i]) - sdf(p - e[i]) for i in range(3)]) / .024
        g /= np.linalg.norm(g) + 1e-9
        p = p - g * np.clip(sdf(p) - m, -.08, .08)
    return p, g


if __name__ == '__main__':
    import sys
    sys.path.insert(0, 'personas')
    import cv2

    import raster as RA
    V, F, C = malla(.0125)
    print(len(V), len(F))
    fig = []
    for o, m, l in (((-.25, 1.45, 2.75), (.18, 1.18, 0), 38), ((-1.2, 1.6, 2.2), (.6, 1.2, -.1), 40)):
        cam = RA.CamaraB(960, 540, o, m, l)
        Z, T = RA.traza(cam, V, F)
        n = normales(V, F)[F].mean(1)
        s = .25 + .9 * np.clip(n @ (np.array((-.55, .55, .62))), 0, 1)
        im = np.where((T >= 0)[..., None], 255 * np.clip(C[F].mean(1)[T] * s[T][..., None] * 1.6, 0, 1) ** .45, 120)
        fig.append(im)
    cv2.imwrite('../salida/aguja3d.jpg', np.hstack(fig)[..., ::-1].astype(np.uint8))
