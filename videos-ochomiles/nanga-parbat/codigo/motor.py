"""motor.py — un solo lienzo para toda la pieza, y las dos cosas que le pueden pasar: que gane un trazo o que lo pierda.

El lienzo nunca se funde ni se corta. Hay cuatro clases de trazo:
  · los que se quedan (Acto): el registro de un cuadro, con el segundo en que cae cada trazo;
  · los que quitan (Acto con goma): levantan la pintura a lo largo de su recorrido y dejan ver lo que había debajo;
  · los que migran (Vuelo): salen de un cuadro y aterrizan siendo un trazo del siguiente;
  · los que solo pasan (encima): nieve, luces, trazos que caen. Se pintan en cada fotograma sobre una copia.

Nace del motor del Annapurna (videos-ochomiles/annapurna). Lo nuevo es la goma: aquel lienzo solo sabía crecer.
"""
import copy
import os
import pickle

import cv2
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from numba import njit
from PIL import Image

from base import F32, Ctx, blur, lum, smooth
from acabado import Acabado
from cuadro import Cuadro
from montes import lienzo_noche
from pintor import GOMA, PINCEL, dibuja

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

    def nuevo(self):
        self.C = suelo().astype(F32)
        self.ac = acabado_suelo()
        self.a = self._campos(self.ac)

    @staticmethod
    def _campos(ac, k=1.0):
        e = np.ones((H, W, 1), F32)
        return dict(hueco=ac.hueco * k, poros=ac.poros * k, tiza=np.stack(ac.tiza, -1) * k, ctiza=e * np.asarray(ac.ctiza, F32))

    def acabado(self, ac):
        """empieza un cuadro nuevo: su grano entra solo donde caen sus trazos"""
        if self.b is not None:
            self.a = self._mezcla()
        self.ac, self.b = ac, self._campos(ac)
        self.M[:] = 0

    def _mezcla(self):
        if self.b is None:
            return self.a
        m = cv2.resize(self.M, (W, H), interpolation=cv2.INTER_AREA)
        return {k: self.a[k] + (self.b[k] - self.a[k]) * (m if self.a[k].ndim == 2 else m[..., None]) for k in self.a}

    def pinta(self, r, i0, i1, prog=None, B=None):
        if i1 > i0:
            dibuja(self.C, r, i0, i1, self.ac.diente, SS, U, M=self.M, prog=prog, B=B)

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
        np.savez(ruta + '.tmp.npz', C=a8(self.C), diente=self.ac.diente, **{k: v.astype(np.float16) for k, v in m.items()})
        os.replace(ruta + '.tmp.npz', ruta)                 # otra escena puede estar leyéndolo

    def abre(self, ruta):
        z = np.load(ruta)
        self.C = z['C'].astype(F32)
        self.ac = copy.copy(acabado_suelo())
        self.ac.diente = z['diente']                       # el grano del lienzo es siempre el mismo
        self.a, self.b = {k: z[k].astype(F32) for k in ('hueco', 'poros', 'tiza', 'ctiza')}, None


# ------------------------------------------------------------------ el suelo: lo que queda cuando se quita todo
a8 = lambda C: np.clip(C + 0.5, 0, 255).astype(np.uint8)
_S = {}


def suelo():
    """la imprimación, a SS y en uint8: el lienzo B de la goma"""
    if 's' not in _S:
        _S['s'] = np.repeat(np.repeat(a8(lienzo_noche(W, H)), SS, 0), SS, 1)
    return _S['s']


def acabado_suelo():
    if 'a' not in _S:
        f = os.path.join(MONT, 'suelo.pkl')
        if not os.path.exists(f):
            g = Ctx(2 * W, 2 * H, 7)
            ac = Acabado(g, np.zeros((2 * H, 2 * W), np.uint8), tiza=c_(176, 190, 226), k_tiza=0.50, k_hueco=0.55).reducido(2)
            with open(f + str(os.getpid()), 'wb') as h:
                pickle.dump(ac, h, 4)
            os.replace(f + str(os.getpid()), f)
        with open(f, 'rb') as h:
            _S['a'] = pickle.load(h)
    return _S['a']


# ------------------------------------------------------------------ un cuadro listo para montarse
class Lamina:
    """el registro de un cuadro, su objetivo, su acabado y su lienzo terminado (C, a SS). Queda en caché.
    Todos se pintan sobre la imprimación, salvo los que se pintan sobre otro (sobre=clave)"""
    GUARDA = ('r', 'ac', 'T', 'I', 'reg', 'pl', 'n1', 'C', 'mas', 'D', 'z', 'ru')

    def __init__(self, clave, hace=None, sobre=None, rehaz=False):
        """hace() → (ctx, T, reg, rumbo, planos, caminos, acabado, I). I puede ser (mapa, lo que haga falta)"""
        f = os.path.join(MONT, clave + '.pkl')
        if hace is None or (os.path.exists(f) and not rehaz):
            with open(f, 'rb') as h:
                self.__dict__.update(pickle.load(h))
            return
        ctx, T, reg, rumbo, pl, cam, ac, I = hace()
        k = dict(ac)
        k.pop('base', None)
        base, solo = suelo(), None
        I = I if isinstance(I, tuple) else (I,)
        V = next((x for x in I if hasattr(x, 'caida')), None)                    # de la cámara solo hace falta lo que ve: distancia y altura
        self.D, self.z = (V.D.astype(F32), V.z.astype(F32)) if V else (None, None)
        self.ru = np.nan_to_num(rumbo, nan=-0.3).astype(np.float16)
        self.mas = [x for x in I if not hasattr(x, 'caida')]
        I = self.mas.pop(0) if self.mas and isinstance(self.mas[0], np.ndarray) else None
        if sobre:
            base, solo = Lamina(sobre).C, k.pop('solo')
        c = Cuadro(ctx, T, reg, rumbo, pl, dict(cam), base=base, solo=solo, log=lambda s: print('   ', clave, s, flush=True), **k)
        self.r, self.ac = c.R.junta(), c.ac
        self.r['masc'][:] = 1
        self.T, self.reg, self.pl, self.C = a8(T), reg, pl, a8(c.C)
        self.I = I.astype(np.int16) if isinstance(I, np.ndarray) else np.zeros((H, W), np.int16)
        self.n1 = int((self.r['fase'] == 1).sum())
        with open(f + '.tmp', 'wb') as h:
            pickle.dump({k: getattr(self, k) for k in self.GUARDA}, h, 4)
        os.replace(f + '.tmp', f)

    def limpio(self):
        return Estudio.reduce(self.C.astype(F32))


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
    """trazos que se quedan, o que quitan (entonces B es lo que dejan ver)"""

    def __init__(self, r, tau, B=None):
        tau = np.asarray(tau)
        o = np.argsort(tau, kind='stable')
        self.r, self.t, self.B = (r if np.array_equal(o, np.arange(len(o))) else elige(r, o)), tau[o], B

    def cae(self, est, t0, t1):
        est.pinta(self.r, int(np.searchsorted(self.t, t0, 'right')), int(np.searchsorted(self.t, t1, 'right')), B=self.B)


class Trazo:
    """un solo gesto largo que se ve hacer: avanza por su recorrido entre a y b"""

    def __init__(self, P, w, c, a, b, ease=None, w1=None, sem=5, seco=0.25, masc=1):
        self.r = haz(np.asarray(P, F32)[None], w, c, w1=w1, sem=[sem], seco=seco, masc=masc)
        self.a, self.b, self.ease = a, b, ease or (lambda q: vaiven(q, 1.7))
        self.t = np.array([a, b])

    def cae(self, est, t0, t1):
        if t1 <= self.a or t0 >= self.b:
            return
        q = float(np.clip((t1 - self.a) / (self.b - self.a), 0, 1))
        est.pinta(self.r, 0, 1, prog=np.full(2, self.ease(q), F32))      # dos, porque con uno solo el pintor entiende «sin progreso»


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
        b = np.maximum(np.sin(np.pi * q), 0) ** 0.8 * self.alinea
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


def goma(P, w, seco=0.12, sem=None):
    """los mismos recorridos, pero levantando pintura"""
    return haz(P, w, (0, 0, 0), sem=sem, seco=seco, masc=1, tipo=GOMA)


def limpia(orden, ancho=30, rumbo=None, donde=None, seed=3, B=None, largo=(1.2, 2.6), seco=0.10):
    """quita un cuadro entero, trazo a trazo, en el orden que diga orden(u, v) → Acto. rumbo: mapa de ángulos por el que tira la mano"""
    r = np.random.default_rng(seed)
    w = ancho * U
    c = 0.52 * w
    gx, gy = np.meshgrid(np.arange(-1, int(W / c) + 2), np.arange(-1, int(H / c) + 2))
    p = np.c_[gx.ravel(), gy.ravel()] * c + r.random((gx.size, 2)) * c
    i = np.clip(p.astype(int), 0, (W - 1, H - 1))
    if donde is not None:
        k = donde[i[:, 1], i[:, 0]] > 0.5
        p, i = p[k], i[k]
    a = (np.full(len(p), -0.30) if rumbo is None else np.nan_to_num(rumbo[i[:, 1], i[:, 0]], nan=-0.3)) + r.normal(0, 0.16, len(p))
    s = np.linspace(-1, 1, 5)[None, :, None] * np.stack([np.cos(a), np.sin(a)], -1)[:, None] * (w * r.uniform(*largo, len(p)))[:, None, None]
    P = (p[:, None] + s).astype(F32)
    return Acto(goma(P, w * r.uniform(0.85, 1.2, len(p)), seco), orden(p[:, 0] / W, p[:, 1] / H), suelo() if B is None else B)


def mueve(r, f):
    """un trozo de cuadro que se mueve entero: f transforma los puntos"""
    d = dict(r)
    d['P'] = f(r['P']).astype(F32)
    return d
