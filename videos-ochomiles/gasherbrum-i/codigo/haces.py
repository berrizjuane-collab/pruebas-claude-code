"""haces.py — los trazos de un cuadro, sueltos: se pintan uno a uno, se mueven, cambian de color y llegan a ser otro cuadro.

Un «haz» es el registro de pintor.py con cada curva guardada en K puntos: dict con Q (n, K, 2) y un valor por trazo de lo demás.
`Pintando` lo va dejando sobre el lienzo en su orden, con los trazos que están a medias dibujados a medias.
"""
import numpy as np
from scipy.spatial import cKDTree

from base import F32
from pintor import dibuja

K = 6
CAMPOS = ('w0', 'w1', 'c0', 'c1', 'seco', 'tipo', 'fase', 'sem', 'masc')


def ss(x, a=0.0, b=1.0):
    t = np.clip((np.asarray(x) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def haz(z, sel=None, e=1.0):
    """e: escala (1 = 1920 px de ancho)"""
    P, ini, cnt = z['P'], z['ini'], z['cnt']
    if sel is not None:
        ini, cnt = ini[sel], cnt[sel]
    out = np.empty((len(ini), K, 2), F32)
    for j, s in enumerate(np.linspace(0, 1, K)):
        q = s * (cnt - 1)
        a = np.minimum(q.astype(np.int64), np.maximum(cnt - 2, 0))
        f = (q - a)[:, None].astype(F32)
        out[:, j] = P[ini + a] * (1 - f) + P[ini + np.minimum(a + 1, cnt - 1)] * f
    h = dict(Q=out, **{k: (z[k] if sel is None else z[k][sel]) for k in CAMPOS})
    if e != 1:
        h['Q'], h['w0'], h['w1'] = h['Q'] * F32(e), h['w0'] * F32(e), h['w1'] * F32(e)
    return h


def junta(*hs):
    return {k: np.concatenate([h[k] for h in hs]) for k in hs[0]}


def toma(h, i):
    return {k: v[i] for k, v in h.items()}


def registro(h, P=None, i=None, **cambia):
    """lo que entiende `dibuja`; i: cuáles y en qué orden; cambia: c0=…, c1=…, w0=…, w1=… en vez de los suyos"""
    P = h['Q'] if P is None else P
    if i is not None:
        P = P[i]
    n = len(P)
    r = {k: (cambia[k] if k in cambia else h[k] if i is None else h[k][i]) for k in CAMPOS}
    return dict(P=np.ascontiguousarray(P.reshape(-1, 2), F32), ini=np.arange(n, dtype=np.int64) * K, cnt=np.full(n, K, np.int32), **r)


def centro(h):
    return h['Q'].mean(1)


def dentro(h, m, e=1.0):
    """m: una máscara a 1920 (o al tamaño e); → un booleano por trazo"""
    c = centro(h) * (m.shape[1] / (1920 * e))
    return m[np.clip(c[:, 1].astype(int), 0, m.shape[0] - 1), np.clip(c[:, 0].astype(int), 0, m.shape[1] - 1)]


def cercano(pa, pb, wa, wb, kw=9.0, ruido=3.0, seed=1):
    """para cada trazo de B, el de A que tiene más cerca y es de un grueso parecido"""
    r = np.random.default_rng(seed)
    a, b = np.c_[pa, kw * np.sqrt(wa)], np.c_[pb, kw * np.sqrt(wb)]
    return cKDTree(a).query(b + np.c_[r.normal(0, ruido, (len(b), 2)), np.zeros(len(b))], workers=1)[1]


class Pintando:
    """el haz h se pinta entre t0 y t1. orden: una clave por trazo (menor = antes); sin ella, el del pintor.
    llega: en vez de repartir el tiempo, el instante en que se da cada trazo"""

    def __init__(self, h, t0=0.0, t1=1.0, orden=None, llega=None, gama=.55, mano=(.045, .16), aliento=.10, U=1.0):
        n = len(h['Q'])
        if llega is not None:
            o = np.argsort(llega, kind='stable')
            h, a = toma(h, o), np.asarray(llega)[o]
        else:
            if orden is not None:
                h = toma(h, np.argsort(orden, kind='stable'))
            c = np.cumsum(np.maximum(h['w0'], .3) ** gama)
            c = c / max(c[-1], 1e-9) if n else c
            c = c + aliento * np.sin(2 * np.pi * c) / (2 * np.pi) * -1                      # arranca despacio, corre y acaba despacio
            a = t0 + c * (t1 - t0 - mano[1])
        self.h, self.n, self.i = h, n, 0
        d = mano[0] + (mano[1] - mano[0]) * np.clip(h['w0'] / (30 * U), 0, 1)
        self.a, self.b = a, np.maximum.accumulate(a + d) if n else a
        self.R = registro(h)
        self.fin = float(self.b[-1]) if n else t0

    def deja(self, C, t, diente, SS, U, M=None, G=None):
        """lo que ya está dado, al lienzo; no se vuelve a tocar. M: dónde ha pasado ya este haz (0..1)"""
        j = int(np.searchsorted(self.b, t, 'right'))
        if j > self.i:
            if M is not None:
                self.R['masc'][:] = 1
            dibuja(C, self.R, self.i, j, diente, SS, U, M=M, G=G)
            self.i = j

    def medias(self, C, t, diente, SS, U, M=None):
        """lo que está a medias, sobre una copia que se tira"""
        j = int(np.searchsorted(self.a, t, 'right'))
        if j > self.i:
            p = np.clip((t - self.a[self.i:j]) / np.maximum(self.b[self.i:j] - self.a[self.i:j], 1e-3), .02, 1)
            dibuja(C, self.R, self.i, j, diente, SS, U, M=M, prog=(p * (2 - p)).astype(F32))
            return True
        return False


def por_camino(Q0, Q1, s, medio, largo=None, estira=.0):
    """de una forma a otra pasando por un punto de control, por trazo. s: 0..1 por trazo; medio: (n, 2).
    estira: a mitad de camino el trazo se pone a lo largo de su camino, como una hebra, con ese largo (px)"""
    s = np.asarray(s, F32)[:, None]
    a, b = Q0.mean(1), Q1.mean(1)
    c = (1 - s) ** 2 * a + 2 * s * (1 - s) * medio + s * s * b
    f = (1 - s)[..., None] * (Q0 - a[:, None]) + s[..., None] * (Q1 - b[:, None])
    if largo is not None:
        d = 2 * (1 - s) * (medio - a) + 2 * s * (b - medio)
        d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-3)
        k = np.clip(np.sin(np.pi * np.clip(s, 0, 1)), 0, 1) ** .7 * estira
        t = np.linspace(-.5, .5, K, dtype=F32)[None, :, None]
        f = f * (1 - k)[..., None] + (d[:, None] * t * largo) * k[..., None]
    return (c[:, None] + f).astype(F32)
