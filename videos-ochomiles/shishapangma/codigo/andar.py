"""andar.py — gente que anda, y lo que lleva encima.

`Banda` es una fila de instantes clave puestos en el tiempo; las claves salen de un cajón y se pueden repetir, así que ocho claves bastan para
andar todo lo que haga falta. `Rigida` es la carga: una sola pintura pegada a un bulto que no se dobla y que se bambolea con el paso.
"""
import json
import os

import cv2
import numpy as np

import piel as PI
import raster as RA
from base import F32, blur, smooth

ss = lambda a, b, x: smooth(a, b, x)
TC = 4 / 3
#            cada carga, apoyada a su manera: lo mismo que en personas/porteador.py
LLEVA = dict(monte={}, bidon=dict(cima=(0, 1.678, -.225), echa=21), fardo=dict(cima=(0, 1.672, -.222), echa=22), caja=dict(cima=(0, 1.690, -.232), echa=20), doble=dict(cima=(0, 1.700, -.225), echa=21))


def rot(e, g):
    g = np.radians(g)
    k = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]], float)
    return np.eye(3) + np.sin(g) * k + (1 - np.cos(g)) * k @ k


def bulto(t, cima=(0.0, 1.680, -.600), lag=.045, echa=8.0, hunde=.026, vence=.030, k=1.0):
    """dónde está la carga: el mismo bamboleo que en personas/porteador.py. k: cuánto se mueve"""
    X_, Y_, Z_ = np.eye(3)
    w, f = 2 * np.pi, ((t - lag) / TC) % 1.0
    lat, dob = np.cos(w * (f - .30)) * k, np.cos(2 * w * (f - .055)) * k
    g = rot(Z_, 2.9 * lat) @ rot(X_, echa + 1.1 * k * np.cos(2 * w * (f - .13))) @ rot(Y_, 2.6 * k * np.cos(w * f))
    pie = np.array((vence * lat, -hunde * 1.25 * dob, .004 * k * np.cos(2 * w * (f - .2))))
    eje = np.array((0, cima[1] - 1.45, cima[2] + .06))
    return g, eje + g @ (np.array(cima) - eje) + pie


def lee(ruta, con_malla=True):
    d = np.load(ruta + '.npz')
    m = {q: d[q] for q in d.files}
    t = np.load(ruta + '_t.npz')
    return m, {q: t[q] for q in t.files}


class Banda(PI.Actor):
    """cajon: {nombre: (malla, trazos)} · fila: [(t, nombre), …] · finas: [(t, V), …] mallas intermedias, si las hay"""
    por_dentro = imprime = True

    def __init__(self, cajon, fila, finas=None):
        noms = list(dict.fromkeys(n for _, n in fila))
        super().__init__(range(len(noms)), [cajon[n][0] for n in noms], [{k: (v.copy() if k in ('tri', 'bar', 'des') else v) for k, v in cajon[n][1].items()} for n in noms])
        self.c0 = [PI._puntos3(self.V[0], self.F, z['tri'], z['bar'])[:, PI.N // 2] + 50.0 * self.I[z['tri'][:, PI.N // 2]][:, None] for z in self.S]
        self.ar = [PI.cKDTree(q) if len(q) else None for q in self.c0]
        self.S0, self.V0, self.L0, self.r0, self._par = self.S, self.V, self.L, self.r, {}
        ix = {n: i for i, n in enumerate(noms)}
        self.noms_ = ix
        self.pon_fila(fila, finas)

    def vira(self, k=10):
        pass

    def par(self, a, b):
        """cuánto cambia el color en cada pincelada de la clave a para llegar al de la clave b"""
        if (a, b) not in self._par:
            if a == b or not len(self.c0[a]) or not len(self.c0[b]):
                self._par[a, b] = np.zeros((len(self.c0[a]), 3), F32)
            else:
                def media(j, q, k=10):
                    d, i = self.ar[j].query(q, k=min(k, len(self.c0[j])), workers=1)
                    d, i = d.reshape(len(q), -1), i.reshape(len(q), -1)
                    w = np.exp(-(d / .045) ** 2) + 1e-9
                    return (self.S0[j]['col'][i] * w[..., None]).sum(1) / w.sum(1)[:, None], np.exp(-(d[:, 0] / .05) ** 2)[:, None]
                (x, p), (y, _) = media(b, self.c0[a]), media(a, self.c0[a])
                self._par[a, b] = ((x - y) * p).astype(F32)
        return self._par[a, b]

    def pon_fila(self, fila, finas=None):
        q = [self.noms_[n] for _, n in fila]
        self.t = np.array([t for t, _ in fila], float)
        self.S, self.V, self.L, self.r = [self.S0[i] for i in q], [self.V0[i] for i in q], [self.L0[i] for i in q], [self.r0[i] for i in q]
        self.va = [self.par(a, b) for a, b in zip(q, q[1:])] + [self.par(q[-1], q[-1])]
        self.vi = [self.par(q[0], q[0])] + [self.par(b, a) for a, b in zip(q, q[1:])]
        self.finas = None
        if finas is not None:
            self.finas = np.array([t for t, _ in finas], float), [v for _, v in finas]

    def malla(self, t):
        k, u, V = super().malla(t)
        if self.finas is not None:
            T, W = self.finas
            i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2))
            v = float(np.clip((t - T[i]) / (T[i + 1] - T[i]), 0, 1))
            a, b, c, d = W[max(i - 1, 0)], W[i], W[i + 1], W[min(i + 2, len(T) - 1)]
            v2, v3 = v * v, v * v * v
            V = a * (-.5 * v3 + v2 - .5 * v) + b * (1.5 * v3 - 2.5 * v2 + 1) + c * (-1.5 * v3 + 2 * v2 + .5 * v) + d * (.5 * v3 - .5 * v2)
        return k, u, V


def ciclo(nombres, t0, t1, tc, desde=0.0):
    """las claves de un ciclo, repetidas de t0 a t1. desde: en qué instante la fase es 0"""
    n = len(nombres)
    a, b = int(np.floor((t0 - desde) / tc * n)) - 1, int(np.ceil((t1 - desde) / tc * n)) + 2
    return [(desde + k * tc / n, nombres[k % n]) for k in range(a, b)]


class Rigida(PI.Actor):
    """la carga. claves: [(q, malla, trazos, T en que se pintó)] según un mando q (el ángulo desde el que se mira); T = (giro, sitio)"""

    def __init__(self, claves, elige=None):
        V0 = [(RA.cuerpo(m['V']).astype(float) - T[1]) @ T[0] for _, m, _, T in claves]
        super().__init__([c[0] for c in claves], [c[1] for c in claves], [c[2] for c in claves])
        self.V0, self.elige = V0[0].astype(F32), elige or (lambda t: 0.0)
        self.T = lambda t: (np.eye(3), np.zeros(3))

    def malla(self, t):
        k, u, _ = super().malla(self.elige(t))
        g, p = self.T(t)
        return k, u, (self.V0 @ g.T.astype(F32) + p.astype(F32))

    def lugar(self, t, cam, piezas, medio=2):
        """para cada píxel (a 1/medio), en qué sitio de la carga cae, en metros y en sus propios ejes. → (H, W, 3), máscara"""
        _, _, V = self.malla(t)
        c2 = RA.CamaraB(cam.W // medio, cam.H // medio, cam.o, cam.mira, cam.lente, cam.corr)
        Z, T = RA.traza(c2, V, self.F)
        m = (T >= 0) & piezas[self.I[T]]
        i, j = np.nonzero(m)
        t_, b = RA.baricentros(c2, V, self.F, T, np.stack([i, j], -1))
        X = np.zeros((*T.shape, 3), F32)
        X[i, j] = (b[..., None] * self.V0[self.F[t_]]).sum(1)
        return X, m


def caida(cam, V, F, T):
    """hacia dónde cae el agua en cada píxel de la malla, ya en pantalla (ángulo), y cuánto conviene fiarse"""
    n = RA.normales_t(V, F).astype(float)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    n = np.where(n[:, 1:2] < 0, -n, n)
    d = np.array((0, -1.0, 0)) - (-n[:, 1:2]) * n
    pe = np.linalg.norm(d, axis=1)
    m = T >= 0
    i, j = np.nonzero(m)
    D = d[T[i, j]] @ cam.M
    x, y = (j - cam.cx) / cam.f, (cam.cy - i) / cam.f
    sx, sy = D[:, 0] - x * D[:, 2], -(D[:, 1] - y * D[:, 2])
    a = np.arctan2(sy, sx)
    w = pe[T[i, j]]
    A, B, W_ = (np.zeros(T.shape, F32) for _ in range(3))
    A[i, j], B[i, j], W_[i, j] = np.sin(2 * a) * w, np.cos(2 * a) * w, w
    k = blur(m.astype(F32), 4) + 1e-4
    A, B = blur(A, 4) / k, blur(B, 4) / k
    return (.5 * np.arctan2(A, B)).astype(F32), np.clip(np.hypot(A, B) * 1.3, 0, 1)


MONTE = [(30, 88, None, .66), (17, 74, 12, .56), (9.5, 62, 12, .44), (5.6, 50, 12, .32), (3.4, 42, 10.5, .20), (2.3, 34, 9.5, .10)]


def clave(ruta, esc=1.0, cerca=False, seed=3, expo=1.0, cae=None, sin=(20,), sat=1.12, cara=0.0, aprieta=1.0, finos=(1,)):
    """pinta un instante clave. cae: {índice de pieza: cuánto manda la caída de la ladera en el rumbo del pincel}"""
    d = np.load(ruta + '.npz')
    c = json.loads(str(d['cam']))
    cam = RA.CamaraB(c['W'], c['H'], c['ojo'], c['mira'], c['lente'], c.get('corr', (0, 0)))
    T, m, I, Z = PI.objetivo(ruta + '.exr', expo, sat=sat, cara=cara, aprieta=aprieta)
    for i in sin:
        m = m & (I != i)
    if I[m].size and (I[m] >= 10).mean() > .8 and (I[m] < 10).any():                                  # en una toma de la carga sola no cuentan los pelos sueltos de quien la lleva
        m = m & (I >= 10)
    V, F = RA.cuerpo(d['V']).astype(F32), d['F']
    k, ca = {}, np.isin(I, finos)
    if cae:
        _, Tr = RA.traza(cam, V, F)
        a, w = caida(cam, V, F, Tr)
        q = np.zeros(m.shape, F32)
        for i, v in cae.items():
            q[I == i] = v
        k.update(guia=(a, blur(q, 2.5) * w))
        if 10 in cae:
            k.update(pases=MONTE)
    elif cerca:
        q = cv2.morphologyEx(ca.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        k = dict(pases=PI.CERCA, fino=cv2.GaussianBlur(cv2.dilate(q, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (91, 91))).astype(F32), (0, 0), 9))
    if cara:
        k.update(punta=[(w * cara / esc, a, b, c_) for w, a, b, c_ in PI.CARA])
    tr, C = PI.pinta(T, m, seed, foco=ca.astype(F32) if ca.any() else None, esc=esc, **k)
    a = PI.ancla(tr, cam, V, F, d['I'])
    np.savez(ruta + '_t.npz', **a)
    print(os.path.basename(ruta), len(a['w']), 'trazos', flush=True)


def estarce(C, X, m, letras, color, luz, medio=2, SS=2):
    """pinta una plantilla sobre la carga. letras(x, y) → 0..1, en metros de la propia carga; luz: cuánto sol le da a cada sitio (del propio cuadro)"""
    H, W = C.shape[:2]
    ys, xs = np.nonzero(m)
    if not len(ys):
        return C
    k = H // X.shape[0]
    y0, y1, x0, x1 = max(ys.min() - 1, 0), ys.max() + 2, max(xs.min() - 1, 0), xs.max() + 2
    q = X[y0:y1, x0:x1]
    # fuera de la máscara se alarga el sitio del vecino, para que el borde no tiemble
    mm = m[y0:y1, x0:x1]
    _, lab = cv2.distanceTransformWithLabels((~mm).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    a, b = np.nonzero(mm)
    lut = np.zeros(lab.max() + 1, np.int64)
    lut[lab[a, b]] = np.arange(len(a))
    q = q[a[lut[lab]], b[lut[lab]]]
    t = (q.shape[1] * k, q.shape[0] * k)
    q = cv2.resize(q, t, interpolation=cv2.INTER_LINEAR)
    mk = cv2.resize(cv2.erode(mm.astype(np.uint8), np.ones((3, 3), np.uint8), borderValue=1).astype(F32), t, interpolation=cv2.INTER_LINEAR)
    al = letras(q[..., 0], q[..., 1]) * mk
    d = C[y0 * k:y0 * k + t[1], x0 * k:x0 * k + t[0]]
    al = al[:d.shape[0], :d.shape[1], None]
    d += (np.asarray(color, F32) * luz - d) * al
    return C
