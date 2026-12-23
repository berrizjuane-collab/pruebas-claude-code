"""motor.py — un solo lienzo para toda la pieza, y lo que le puede pasar a un trazo.

El lienzo nunca se borra ni se funde: cada cuadro se pinta encima del anterior. Hay tres clases de trazo:
  · los que se quedan (Acto): el registro de un cuadro, con el segundo en que cae cada trazo;
  · los que migran (Vuelo): salen de un cuadro, viajan y aterrizan siendo un trazo del siguiente;
  · los que solo pasan (encima): la línea, la ventisca, los que resbalan, el bloque. Se pintan en cada fotograma sobre una copia.
El motor nació en el video del Annapurna; aquí se le añade lo que pedía el K2: trozos de cuadro que cambian de escala y el temblor del golpe.
"""
import copy
import os

import cv2
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from numba import njit
from PIL import Image

from base import F32, blur, lum, smooth
from cuadro import Cuadro, lienzo
from pintor import PINCEL, dibuja, orientacion

W, H, SS, FPS = 1920, 1080, 2, 30
U = float(np.sqrt(W * H)) / 1946.0
AQUI = os.path.dirname(os.path.abspath(__file__))
MONT = os.path.join(AQUI, '..', 'salida', 'montaje')
os.makedirs(MONT, exist_ok=True)
CAMPOS = ('P', 'ini', 'cnt', 'w0', 'w1', 'c0', 'c1', 'tipo', 'fase', 'sem', 'seco', 'masc')
_hilos = ThreadPoolExecutor(3)
c_ = lambda *q: np.array(q, F32)


# ------------------------------------------------------------------ curvas de ritmo
def entra(q, p=3.0):
    return np.clip(q, 0, 1) ** p


def sale(q, p=3.0):
    return 1 - (1 - np.clip(q, 0, 1)) ** p


def vaiven(q, p=2.6):
    q = np.clip(q, 0, 1)
    return np.where(q < 0.5, 0.5 * (2 * q) ** p, 1 - 0.5 * (2 - 2 * q) ** p)


def pasa(q, rebasa=0.06):
    """llega, se pasa un poco y vuelve: el peso de la mano"""
    q = np.clip(q, 0, 1)
    return sale(q, 3) + rebasa * np.sin(np.pi * q) * np.sin(np.pi * q ** 0.6) * 2 * (1 - q)


# ------------------------------------------------------------------ registros
def haz(P, w, c, w1=None, c1=None, sem=None, seco=0.35, masc=0, tipo=PINCEL):
    """(n, m, 2), ancho y color → registro que entiende el pintor"""
    P = np.asarray(P, F32)
    n, m = P.shape[:2]
    esc = lambda x, t: np.broadcast_to(np.asarray(x, t), (n,)).copy()
    col = lambda x: np.broadcast_to(np.asarray(x, F32), (n, 3)).copy()
    return dict(P=P.reshape(-1, 2), ini=(np.arange(n) * m).astype(np.int64), cnt=np.full(n, m, np.int32), w0=esc(w, F32), w1=esc(w if w1 is None else w1, F32),
                c0=col(c), c1=col(c if c1 is None else c1), tipo=esc(tipo, np.uint8), fase=esc(1, np.uint8),
                sem=(np.arange(n) * 7919 + 13).astype(np.uint32) if sem is None else np.asarray(sem, np.uint32), seco=esc(seco, F32), masc=esc(masc, np.int8))


def elige(r, q):
    """un subconjunto del registro, en su orden"""
    q = np.flatnonzero(q) if np.asarray(q).dtype == bool else np.asarray(q)
    cnt = r['cnt'][q]
    ini = np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype(np.int64) if len(q) else np.zeros(0, np.int64)
    ix = np.repeat(r['ini'][q] - ini, cnt) + np.arange(cnt.sum())
    d = {k: r[k][q] for k in CAMPOS if k not in ('P', 'ini')}
    d.update(P=r['P'][ix], ini=ini)
    return d


def centros(r):
    """punto medio de cada trazo"""
    m = r['ini'] + r['cnt'] // 2
    return r['P'][m]


@njit(cache=True)
def _remuestrea(P, ini, cnt, m):
    n = len(cnt)
    Q = np.empty((n, m, 2), np.float32)
    for i in range(n):
        a, c = ini[i], cnt[i]
        L = 0.0
        for k in range(1, c):
            L += ((P[a + k, 0] - P[a + k - 1, 0]) ** 2 + (P[a + k, 1] - P[a + k - 1, 1]) ** 2) ** 0.5
        k, s, j = 1, 0.0, 0
        while j < m:
            t = L * j / (m - 1)
            while True:
                d = ((P[a + k, 0] - P[a + k - 1, 0]) ** 2 + (P[a + k, 1] - P[a + k - 1, 1]) ** 2) ** 0.5
                if s + d >= t or k >= c - 1:
                    break
                s += d
                k += 1
            f = (t - s) / d if d > 1e-6 else 0.0
            f = min(max(f, 0.0), 1.0)
            Q[i, j, 0] = P[a + k - 1, 0] + (P[a + k, 0] - P[a + k - 1, 0]) * f
            Q[i, j, 1] = P[a + k - 1, 1] + (P[a + k, 1] - P[a + k - 1, 1]) * f
            j += 1
    return Q


def remuestrea(r, i0, i1, m=7):
    return _remuestrea(r['P'], r['ini'][i0:i1], r['cnt'][i0:i1], m)


# ------------------------------------------------------------------ el lienzo
class Estudio:
    """el lienzo a doble tamaño y el acabado que lleva puesto en cada punto"""
    MEZCLA = ('hueco', 'poros')

    def __init__(self):
        self.C = None                                      # el lienzo
        self.M = np.zeros((H * SS, W * SS), F32)           # dónde ha pintado ya el cuadro nuevo
        self.ac = self.a = self.b = None

    def nuevo(self, ac):
        base = lienzo(W, H)
        self.C = np.repeat(np.repeat(base, SS, 0), SS, 1).astype(F32)
        self.a = self._campos(ac, 0.0)

    @staticmethod
    def _campos(ac, k=1.0):
        e = np.ones((H, W, 1), F32)
        return dict(hueco=ac.hueco * k, poros=ac.poros * k, tiza=np.stack(ac.tiza, -1) * k, ctiza=e * np.asarray(ac.ctiza, F32))

    def acabado(self, ac):
        """empieza un cuadro nuevo: su grano entra solo donde caen sus trazos. ('liso', ac): el papel de ac sin huecos ni tiza, para lo que solo tapa"""
        if isinstance(ac, tuple):
            ac = copy.copy(ac[1])
            ac.hueco, ac.poros, ac.tiza = ac.hueco * 0, ac.poros * 0, [q * 0 for q in ac.tiza]
        if self.b is not None:
            self.a = self._mezcla()
        self.ac, self.b = ac, self._campos(ac)
        self.M[:] = 0

    def _mezcla(self):
        m = cv2.resize(self.M, (W, H), interpolation=cv2.INTER_AREA)
        return {k: self.a[k] + (self.b[k] - self.a[k]) * (m if self.a[k].ndim == 2 else m[..., None]) for k in self.a}

    def pinta(self, r, i0, i1, prog=None):
        if i1 > i0:
            dibuja(self.C, r, i0, i1, self.ac.diente, SS, U, M=self.M, prog=prog)

    @staticmethod
    def reduce(C):
        f = lambda i: np.asarray(Image.fromarray(np.ascontiguousarray(C[..., i]), 'F').resize((W, H), Image.LANCZOS))
        return np.clip(np.stack(list(_hilos.map(f, range(3))), -1), 0, 255)

    def limpio(self):
        return self.reduce(self.C)

    def foto(self, encima=()):
        C = self.C
        encima = [r for r in encima if r is not None and len(r['cnt'])]
        if encima:
            C = C.copy()
            for r in encima:
                dibuja(C, r, 0, len(r['cnt']), self.ac.diente, SS, U)
        k, m = copy.copy(self.ac), self._mezcla()
        k.hueco, k.poros, k.ctiza, k.tiza = m['hueco'], m['poros'], m['ctiza'], [m['tiza'][..., i] for i in range(3)]
        return k.aplica(self.reduce(C))

    def guarda(self, ruta):
        m = self._mezcla()
        np.savez(ruta + '.tmp.npz', C=np.clip(self.C + 0.5, 0, 255).astype(np.uint8), diente=self.ac.diente, **{k: v.astype(np.float16) for k, v in m.items()})
        os.replace(ruta + '.tmp.npz', ruta)                 # otra escena puede estar leyéndolo

    def abre(self, ruta):
        z = np.load(ruta)
        self.C = z['C'].astype(F32)
        self.ac = SimpleNamespace(diente=z['diente'])     # el grano del lienzo es siempre el mismo
        self.a, self.b = {k: z[k].astype(F32) for k in ('hueco', 'poros', 'tiza', 'ctiza')}, None


# ------------------------------------------------------------------ un cuadro listo para montarse
class Lamina:
    """el registro de un cuadro pintado sobre lo que hubiera en el lienzo, su objetivo y su acabado. Queda en caché"""

    def __init__(self, clave, hace, base, solo=None, cambia=None, pasadas=None, rehaz=False):
        """hace() → (ctx, T, reg, rumbo, planos, caminos, acabado, I). base: lienzo a SS; cambia: retoca lo que devuelve hace"""
        import pickle
        f = os.path.join(MONT, clave + '.pkl')
        if os.path.exists(f) and not rehaz:
            with open(f, 'rb') as h:
                self.__dict__.update(pickle.load(h))
            return
        ctx, T, reg, rumbo, pl, cam, ac, I = hace()
        if cambia:
            T, reg, rumbo, pl, cam, ac, I = cambia(ctx, T, reg, rumbo, pl, cam, dict(ac), I)
        k = dict(ac)
        if pasadas:
            k['pasadas'] = pasadas
        c = Cuadro(ctx, T, reg, rumbo, pl, dict(cam), base=base() if callable(base) else base, solo=solo(I) if callable(solo) else solo, log=lambda s: print('   ', clave, s, flush=True), **k)
        self.r, self.ac = c.R.junta(), c.ac
        self.r['masc'][:] = 1
        self.T, self.I, self.reg = np.clip(T, 0, 255).astype(np.uint8), (I if isinstance(I, np.ndarray) else np.zeros((H, W), int)).astype(np.uint8), reg
        self.n1 = int((self.r['fase'] == 1).sum())
        with open(f, 'wb') as h:
            pickle.dump({k: getattr(self, k) for k in ('r', 'ac', 'T', 'I', 'reg', 'n1')}, h, 4)


REPARTO = {1: .24, 2: .20, 3: .20, 4: .15, 5: .11, 6: .06, 7: .04}


def tiempos(r, a, b, reparto=None, curva=lambda x: 0.55 * smooth(0, 1, x) + 0.45 * (1 - (1 - x) ** 2.4)):
    """el segundo en que cae cada trazo: las pasadas se reparten el tiempo, y la mano arranca, corre y frena"""
    rep = {**REPARTO, **(reparto or {})}
    f = r['fase']
    w = np.zeros(len(f))
    for k in np.unique(f):
        q = f == k
        w[q] = rep.get(int(k), .05) / q.sum()
    x = np.cumsum(w) / w.sum()
    s = np.linspace(0, 1, 400)
    return a + (b - a) * np.interp(x, curva(s), s)


class Acto:
    """trazos que se quedan"""

    def __init__(self, r, tau):
        o = np.arange(len(tau)) if np.all(np.diff(tau) >= 0) else np.argsort(tau, kind='stable')
        self.r, self.t = (r if len(tau) and o[-1] == len(o) - 1 and np.all(np.diff(o) == 1) else elige(r, o)), np.asarray(tau)[o]

    def cae(self, est, t0, t1):
        est.pinta(self.r, int(np.searchsorted(self.t, t0, 'right')), int(np.searchsorted(self.t, t1, 'right')))


# ------------------------------------------------------------------ trazos que migran
def arranca(img, n, donde=None, ancho=13.0, largo=70.0, seed=0, pos=None, m=7):
    """trazos cortados del cuadro que hay en el lienzo: siguen su pincelada y llevan su color. → P, w, c"""
    r = np.random.default_rng(seed)
    if pos is None:
        if donde is None:
            pos = r.random((n, 2)) * (W - 1, H - 1)
        else:
            y, x = np.nonzero(donde > 0.5)
            k = r.integers(0, len(x), n)
            pos = np.c_[x[k], y[k]] + r.random((n, 2))
    pos = np.asarray(pos, F32)
    n = len(pos)
    g = cv2.resize(img, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    l = blur(lum(g), 2.0)
    gy, gx = np.gradient(l)
    a, b, c = blur(gx * gx, 5), blur(gy * gy, 5), blur(gx * gy, 5)
    th = 0.5 * np.arctan2(2 * c, a - b) + np.pi / 2
    L = largo * r.uniform(0.6, 1.3, n)
    P = np.empty((n, m, 2), F32)
    h = m // 2
    P[:, h] = pos
    for s in (-1, 1):
        x, d = pos.copy(), None
        for k in range(1, h + 1):
            i = np.clip((x / 2).astype(int), 0, (W // 2 - 1, H // 2 - 1))
            e = np.c_[np.cos(th[i[:, 1], i[:, 0]]), np.sin(th[i[:, 1], i[:, 0]])]
            e = e * s if d is None else e * np.where((e * d).sum(1) < 0, -1, 1)[:, None]
            d = e
            x = x + e * (L / (m - 1))[:, None]
            P[:, h + s * k] = x
    i = np.clip(pos.astype(int), 0, (W - 1, H - 1))
    q = blur(img[..., 0], 2), blur(img[..., 1], 2), blur(img[..., 2], 2)
    col = np.stack([z[i[:, 1], i[:, 0]] for z in q], -1) + r.normal(0, 5, (n, 1))
    return P, ancho * U * r.uniform(0.75, 1.3, n).astype(F32), np.clip(col, 0, 255).astype(F32)


def _angulo(P):
    d = P[:, -1] - P[:, 0]
    return np.arctan2(d[:, 1], d[:, 0] + 1e-6)


def _gira(P, a):
    c, s = np.cos(a)[:, None], np.sin(a)[:, None]
    return np.stack([P[..., 0] * c - P[..., 1] * s, P[..., 0] * s + P[..., 1] * c], -1)


_cerca = lambda a, b: a + np.pi * np.round((b - a) / np.pi)            # el mismo eje, sin media vuelta de más


class Vuelo:
    """n trazos que salen siendo (PA, wa, ca) y aterrizan siendo los trazos [i0, i0+n) del registro r en su segundo tau"""

    def __init__(self, r, i0, n, tau, dura, A, ruta, ease=vaiven, estela=1.0, alinea=1.0, color=(0.30, 0.95), ancho=None, m=7):
        self.PB = remuestrea(r, i0, i0 + n, m)
        self.wb, self.cb, self.sem, self.seco = r['w0'][i0:i0 + n], r['c0'][i0:i0 + n], r['sem'][i0:i0 + n], r['seco'][i0:i0 + n]
        self.t1 = np.asarray(tau[i0:i0 + n], float)
        self.t0 = self.t1 - np.broadcast_to(dura, (n,))
        self.PA, self.wa, self.ca = A
        self.ruta, self.ease, self.estela, self.alinea, self.color, self.ancho = ruta, ease, estela, alinea, color, ancho
        self.a, self.b = self.PA.mean(1), self.PB.mean(1)
        self.angb = _angulo(self.PB)
        self.anga = _angulo(self.PA)
        self.fa, self.fb = _gira(self.PA - self.a[:, None], -self.anga), _gira(self.PB - self.b[:, None], -self.angb)

    def en(self, t):
        k = np.flatnonzero((t > self.t0) & (t < self.t1))
        if not len(k):
            return None
        q = ((t - self.t0[k]) / (self.t1[k] - self.t0[k])).astype(F32)
        e = self.ease(q).astype(F32)
        d = 0.02
        c = self.ruta(k, e, self.a[k], self.b[k])
        v = self.ruta(k, np.minimum(e + d, 1), self.a[k], self.b[k]) - self.ruta(k, np.maximum(e - d, 0), self.a[k], self.b[k])
        dire = np.arctan2(v[:, 1], v[:, 0] + 1e-6)
        b = np.sin(np.pi * q) ** 0.8 * self.alinea
        te = _cerca(dire, self.angb[k])
        ta = _cerca(self.anga[k], te)
        ang = (ta + (self.angb[k] - ta) * e) * (1 - b) + te * b
        f = self.fa[k] + (self.fb[k] - self.fa[k]) * e[:, None, None]
        # la estela: cuanto más corre, más largo y más fino
        rap = np.clip(np.hypot(*v.T) / (2 * d) * np.abs(self.ease(q + 0.02) - self.ease(q - 0.02)) / 0.04 / np.maximum(self.t1[k] - self.t0[k], .1) / 2600, 0, 1.6)
        f = f * np.stack([1 + 1.5 * self.estela * rap, 1 - 0.6 * np.clip(rap, 0, 1)], -1)[:, None]
        w = (self.wa[k] + (self.wb[k] - self.wa[k]) * e) * (1 - 0.30 * self.estela * np.clip(rap, 0, 1))
        if self.ancho is not None:
            w = w * self.ancho(q)
        x = smooth(*self.color, q)[:, None]
        return haz(c[:, None] + _gira(f, ang), w, self.ca[k] + (self.cb[k] - self.ca[k]) * x, sem=self.sem[k], seco=self.seco[k])


def borrado(P, w, tau, k=1.25, seed=9):
    """el hueco que deja cada trazo al despegarse: asoma la imprimación"""
    g = lienzo(W, H)
    c = P[:, P.shape[1] // 2].astype(int)
    col = g[np.clip(c[:, 1], 0, H - 1), np.clip(c[:, 0], 0, W - 1)]
    return Acto(haz(P, w * k, col, seco=0.5, masc=0), tau)


def barrido(ancho=36, seed=3, orden=None):
    """una capa entera de imprimación, en el orden que diga orden(u, v): sirve para devolver el lienzo a la nada. → P, w, c"""
    r = np.random.default_rng(seed)
    w = ancho * U
    c = 0.62 * w
    gx, gy = np.meshgrid(np.arange(-1, int(W / c) + 2), np.arange(-1, int(H / c) + 2))
    p = np.c_[gx.ravel(), gy.ravel()] * c + r.random((gx.size, 2)) * c
    g = lienzo(W, H)
    a = -0.30 + r.normal(0, 0.18, len(p))
    s = np.linspace(-1, 1, 5)[None, :, None] * np.stack([np.cos(a), np.sin(a)], -1)[:, None] * (w * r.uniform(1.0, 2.2, len(p)))[:, None, None]
    i = np.clip(p.astype(int), 0, (W - 1, H - 1))
    return (p[:, None] + s).astype(F32), np.full(len(p), w, F32), g[i[:, 1], i[:, 0]] + r.normal(0, 2.0, (len(p), 1)).astype(F32)


def mueve(r, f, k=1.0, color=None):
    """un trozo de cuadro que se mueve entero: f transforma los puntos; k, el grueso; color(c) los colores"""
    d = dict(r)
    d['P'] = f(r['P']).astype(F32)
    if not np.isscalar(k) or k != 1.0:
        d['w0'], d['w1'] = (r['w0'] * k).astype(F32), (r['w1'] * k).astype(F32)
    if color is not None:
        d['c0'], d['c1'] = np.clip(color(r['c0']), 0, 255).astype(F32), np.clip(color(r['c1']), 0, 255).astype(F32)
    return d


def primeros(r, n):
    """los n primeros trazos, sin copiar los puntos"""
    return {k: (v if k == 'P' else v[:n]) for k, v in r.items()}


def une(*rs):
    """varios registros, uno detrás de otro"""
    rs = [r for r in rs if r is not None and len(r['cnt'])]
    if not rs:
        return None
    d = {k: np.concatenate([r[k] for r in rs]) for k in CAMPOS if k not in ('ini',)}
    of = np.cumsum([0] + [len(r['P']) for r in rs[:-1]])
    d['ini'] = np.concatenate([r['ini'] + o for r, o in zip(rs, of)]).astype(np.int64)
    return d


def sacude(im, d):
    """el golpe llega al lienzo: la imagen entera se desplaza unos píxeles y vuelve"""
    if d is None or max(abs(d[0]), abs(d[1])) < .15:
        return im
    M = np.array([[1, 0, d[0]], [0, 1, d[1]]], F32)
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
