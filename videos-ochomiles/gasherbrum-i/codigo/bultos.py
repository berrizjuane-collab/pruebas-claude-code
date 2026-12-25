"""bultos.py — la pila de 1958, suelta: cada bulto se lleva sus trazos, recortados a su silueta, y se mueve como un objeto.

    python bultos.py        → ../cache/bultos.npz
El cuadro entero lo pinta cuadros.py (cargas_f). Aquí cada trazo se da a un bulto, se acorta donde se salía de él
y debajo va una mano de trazos anchos con el color medio de cada zona: así un bulto en el aire no tiene agujeros.
"""
import json
import os
import sys

import cv2
import numpy as np

import haces as HC
from base import F32, blur
from monte import CACHE

CLASES = ('caja', 'larga', 'saco', 'petate', 'baul', 'botellas', 'rollo', 'cuerda', 'bidon')
F = os.path.join(CACHE, 'bultos.npz')


def recorta(h, L, Din):
    """acorta cada trazo a lo que cae dentro de su bulto, y lo adelgaza si está pegado al borde"""
    Q, w = h['Q'], h['w0']
    n = len(Q)
    c = Q.mean(1)
    px = lambda a, P: a[np.clip(P[..., 1].astype(int), 0, 1079), np.clip(P[..., 0].astype(int), 0, 1919)]
    de = px(L, c)
    ok = (px(L, Q) == de[:, None]) & (px(Din, Q) >= np.minimum(w * .36, 9)[:, None] - 1.2)
    a, b = np.full(n, 2), np.full(n, 3)                                                    # la racha que contiene el centro
    cen = ok[:, 2] | ok[:, 3]
    a, b = np.where(ok[:, 2], 2, 3), np.where(ok[:, 3], 3, 2)
    for _ in range(3):
        a = np.where((a > 0) & np.take_along_axis(ok, np.maximum(a - 1, 0)[:, None], 1)[:, 0], a - 1, a)
        b = np.where((b < 5) & np.take_along_axis(ok, np.minimum(b + 1, 5)[:, None], 1)[:, 0], b + 1, b)
    todo = ok.all(1)
    s = np.linspace(0, 1, HC.K, dtype=F32)[None]
    u = a[:, None] + s * (b - a)[:, None]
    k = np.clip(np.floor(u).astype(int), 0, 4)
    f = (u - k)[..., None].astype(F32)
    R = np.take_along_axis(Q, k[..., None], 1) * (1 - f) + np.take_along_axis(Q, k[..., None] + 1, 1) * f
    R = np.where(todo[:, None, None], Q, R)
    solo = (a == b) | ~cen                                                                 # un toque: corto y en su dirección
    d = Q[:, 5] - Q[:, 0]
    d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-3)
    di = px(Din, c)
    R = np.where(solo[:, None, None], c[:, None] + (d * np.clip(di, .8, 6)[:, None])[:, None] * np.linspace(-1, 1, HC.K, dtype=F32)[None, :, None], R)
    wn = np.minimum(w, 2 * di + 2.4)
    g = {k_: v.copy() for k_, v in h.items()}
    g['Q'], g['w0'], g['w1'] = R.astype(F32), wn.astype(F32), (h['w1'] * wn / np.maximum(w, 1e-3)).astype(F32)
    return g, de


def _base(L, hueco, T, nb, rng):
    """la mano de abajo: trazos de 13 px a lo ancho de cada bulto, con el color medio de lo que tapan"""
    P, C, W, D = [], [], [], []
    for k in range(1, nb + 1):
        ys, xs = np.nonzero(L == k)
        if len(ys) == 0:
            continue
        m = (L[ys.min():ys.max() + 1, xs.min():xs.max() + 1] == k)
        y0, x0 = ys.min(), xs.min()
        for y in np.arange(2.5, m.shape[0], 7.0):
            f = m[min(int(y), m.shape[0] - 1)]
            e = np.flatnonzero(np.diff(np.r_[0, f.astype(int), 0]))
            for a, b in zip(e[::2], e[1::2]):
                nseg = max(1, int(round((b - a) / 46)))
                bo = np.linspace(a, b, nseg + 1)
                for i in range(nseg):
                    p, q = bo[i], bo[i + 1]
                    c = T[y0 + int(y), x0 + int(p):x0 + max(int(q), int(p) + 1)].mean(0)
                    w = min(13.0, m.shape[0] * .9, (b - a) * .9)
                    a1, b1 = p + (w * .42 if i == 0 else -3), q - (w * .42 if i == nseg - 1 else -3)
                    if b1 - a1 < 2:
                        a1, b1 = (p + q) / 2 - 1, (p + q) / 2 + 1
                    X = np.linspace(a1, b1, HC.K) + x0
                    Y = np.clip(y, w * .40, max(m.shape[0] - w * .40, w * .40)) + y0 + rng.normal(0, .5, HC.K)
                    P.append(np.c_[X, Y]); C.append(c + rng.normal(0, 3)); W.append(w); D.append(k)
    # los huecos entre bultos: lo de dentro de la pila, a oscuras; viaja con el bulto de al lado
    for y in range(1, 1079, 4):
        f = hueco[y]
        e = np.flatnonzero(np.diff(np.r_[0, f.astype(int), 0]))
        for a, b in zip(e[::2], e[1::2]):
            nseg = max(1, int(round((b - a) / 24)))
            bo = np.linspace(a - 1.5, b + .5, nseg + 1)
            for i in range(nseg):
                p, q = bo[i], bo[i + 1]
                k = L[y, min(int((p + q) / 2 + .5), 1919)]
                if k:
                    P.append(np.c_[np.linspace(p, q, HC.K), np.full(HC.K, y + .5) + rng.normal(0, .3, HC.K)]); W.append(6.0); D.append(k)
                    C.append(np.minimum(T[y, int(max(p, 0)):int(q) + 1].mean(0), 40) * .8 + rng.normal(0, 2))
    n = len(P)
    P, C, W = np.array(P, F32), np.clip(np.array(C, F32), 0, 255), np.array(W, F32)
    return dict(Q=P, w0=W, w1=W * F32(.9), c0=C, c1=C.copy(), seco=np.full(n, .10, F32), tipo=np.zeros(n, np.uint8), fase=np.ones(n, np.uint8), sem=rng.integers(0, 2 ** 31, n).astype(np.uint32), masc=np.zeros(n, np.int8)), np.array(D)


def hace():
    z = np.load(os.path.join(CACHE, 'cargas_f.npz'))
    h = HC.haz(z)
    q = np.load(os.path.join(CACHE, 'mapa_cargas.npz'))
    B, pl = q['bulto'].astype(int), q['pl_f']
    ids = np.unique(B[B >= 100])
    nb = len(ids)
    lab = np.zeros(ids.max() + 1, int)
    lab[ids] = np.arange(1, nb + 1)
    L0 = np.where(B >= 100, lab[np.maximum(B, 0)], 0)
    # los huecos oscuros entre bultos son del bulto más cercano: su sombra viaja con él
    d, i = cv2.distanceTransformWithLabels((L0 == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(L0 > 0)
    v = np.zeros(i.max() + 1, int)
    v[i[ys, xs]] = L0[ys, xs]
    L = np.where(L0 > 0, L0, np.where((pl == 1) & (d < 60), v[i], 0))
    bo = np.zeros(L.shape, bool)
    bo[:, 1:] |= L[:, 1:] != L[:, :-1]
    bo[1:] |= L[1:] != L[:-1]
    Din = cv2.distanceTransform((~bo).astype(np.uint8), cv2.DIST_L2, 5).astype(F32)
    T = np.load(os.path.join(CACHE, 'cargas_f_C.npy')).astype(F32)
    T = T if T.shape[0] == 1080 else cv2.resize(T, (1920, 1080), interpolation=cv2.INTER_AREA)
    T = np.stack([blur(T[..., c], 2.5) for c in range(3)], -1)
    g, de = recorta(h, L, Din)
    s = de > 0
    g, de = HC.toma(g, np.nonzero(s)[0]), de[s]
    a, da = _base(L, (L0 == 0) & (L > 0), T, nb, np.random.default_rng(4))
    g, de = HC.junta(a, g), np.r_[da, de] - 1
    o = np.argsort(de, kind='stable')                                                       # por bulto y, dentro, en el orden del pintor
    g, de = HC.toma(g, o), de[o]
    ini = np.searchsorted(de, np.arange(nb + 1))
    P = json.load(open(os.path.join(CACHE, 'pila.json')))
    cen, caja, cl, fondo = [], [], [], []
    for k in range(nb):
        yy, xx = np.nonzero(L0 == k + 1)
        cen.append((xx.mean(), yy.mean())); caja.append((xx.min(), yy.min(), xx.max(), yy.max()))
        cl.append(CLASES.index(P[ids[k] - 100][0])); fondo.append(P[ids[k] - 100][6])
    np.savez(F, ini=ini, cen=np.array(cen, F32), caja=np.array(caja, F32), clase=np.array(cl, np.uint8), fondo=np.array(fondo, F32), etiqueta=L.astype(np.int16), **g)
    print(nb, 'bultos ·', len(de), 'trazos ·', len(da), 'de la mano de abajo')


class Bultos:
    """los bultos a escala e. pose: por bulto, (dx, dy, giro, escala), en px de 1920"""

    def __init__(self, e=1.0):
        if not os.path.exists(F):
            hace()
        z = np.load(F)
        self.h = {k: z[k] for k in ('Q',) + HC.CAMPOS}
        self.e = F32(e)
        self.ini, self.cen, self.caja, self.clase, self.fondo = z['ini'], z['cen'], z['caja'], z['clase'], z['fondo']
        self.n = len(self.cen)
        self.de = np.repeat(np.arange(self.n), np.diff(self.ini))
        self.et = z['etiqueta']

    def trazos(self, ks):
        """los trazos de los bultos ks, bulto a bulto en ese orden"""
        return np.concatenate([np.arange(self.ini[k], self.ini[k + 1]) for k in ks]) if len(ks) else np.zeros(0, int)

    def puestos(self, i, pose=None):
        """la forma (px de 1920) de los trazos i con su bulto en esa postura; pose: (n_bultos, 4)"""
        Q = self.h['Q'][i]
        if pose is None:
            return Q
        k = self.de[i]
        p, c = pose[k].astype(F32), self.cen[k][:, None]
        co, se = (np.cos(p[:, 2]) * p[:, 3])[:, None], (np.sin(p[:, 2]) * p[:, 3])[:, None]
        q = Q - c
        return np.stack([q[..., 0] * co - q[..., 1] * se + c[..., 0] + p[:, 0][:, None], q[..., 0] * se + q[..., 1] * co + c[..., 1] + p[:, 1][:, None]], -1).astype(F32)


if __name__ == '__main__':
    hace()
