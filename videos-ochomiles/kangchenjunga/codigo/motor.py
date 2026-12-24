"""motor.py — un solo lienzo para toda la pieza. Solo sabe hacer una cosa: ganar trazos. Nada se borra ni se funde.

Cuatro clases de trazo:
  · Acto     los que se quedan: el registro de un cuadro, con el segundo en que cae cada uno;
  · Serie    los de la animación pintada: cada postura se pinta encima de la anterior, sobre el mismo cristal (serie.py los prepara);
  · Vuelo    los que migran: salen de un cuadro y aterrizan siendo un trazo del siguiente;
  · encima   los que solo pasan (nieve, alud, vaho): se dan en cada fotograma sobre una copia.
Y el lienzo, que es una hoja, se puede acercar, deslizar y pasar como la página de un libro.

Nace del motor del Nanga Parbat (videos-ochomiles/nanga-parbat), sin su goma: aquí nada se despinta.
"""
import copy
import os
import pickle

import cv2
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from numba import njit
from PIL import Image

from acabado import Acabado
from base import F32, Ctx, blur, lum, smooth
from cuadro import Cuadro, lienzo
from cuadros import lino
from pintor import PINCEL, dibuja

W, H, SS, FPS = 1920, 1080, 2, 30
U = float(np.sqrt(W * H)) / 1946.0
AQUI = os.path.dirname(os.path.abspath(__file__))
MONT = os.environ.get('MONTAJE') or os.path.join(AQUI, '..', 'salida', 'montaje')
os.makedirs(MONT, exist_ok=True)
CAMPOS = ('P', 'ini', 'cnt', 'w0', 'w1', 'c0', 'c1', 'tipo', 'fase', 'sem', 'seco', 'masc')
_hilos = ThreadPoolExecutor(3)
c_ = lambda *q: np.array(q, F32)
rng = np.random.default_rng
a8 = lambda C: np.clip(C + 0.5, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ curvas de ritmo
def entra(q, p=3.0):
    return np.clip(q, 0, 1) ** p


def sale(q, p=3.0):
    return 1 - (1 - np.clip(q, 0, 1)) ** p


def vaiven(q, p=2.6):
    q = np.clip(q, 0, 1)
    return np.where(q < 0.5, 0.5 * (2 * q) ** p, 1 - 0.5 * (2 - 2 * q) ** p)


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


def une(*rs):
    """varios registros en uno"""
    d = {k: np.concatenate([r[k] for r in rs]) for k in CAMPOS if k != 'ini'}
    d['ini'] = np.concatenate([[0], np.cumsum(d['cnt'])[:-1]]).astype(np.int64)
    return d


def centros(r):
    """punto medio de cada trazo"""
    return r['P'][r['ini'] + r['cnt'] // 2]


def pix(c):
    return np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)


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


# ------------------------------------------------------------------ los dos suelos: la noche y el lino
_S = {}


def suelo(nombre='noche'):
    """la imprimación, a SS y en uint8"""
    if nombre not in _S:
        a = lienzo(W, H) if nombre == 'noche' else lino(W, H)
        _S[nombre] = np.repeat(np.repeat(a8(a), SS, 0), SS, 1)
    return _S[nombre]


def acabado_suelo():
    if 'a' not in _S:
        f = os.path.join(MONT, 'suelo.pkl')
        if not os.path.exists(f):
            ac = Acabado(Ctx(2 * W, 2 * H, 7), np.zeros((2 * H, 2 * W), np.uint8), tiza=c_(190, 192, 222), k_tiza=.12, k_hueco=.10).reducido(2)
            with open(f + str(os.getpid()), 'wb') as h:
                pickle.dump(ac, h, 4)
            os.replace(f + str(os.getpid()), f)
        with open(f, 'rb') as h:
            _S['a'] = pickle.load(h)
    return _S['a']


# ------------------------------------------------------------------ el lienzo
class Estudio:
    """el lienzo a doble tamaño y el acabado que lleva puesto en cada punto"""

    def __init__(self):
        self.C = None
        self.M = np.zeros((H * SS, W * SS), F32)           # dónde ha pintado ya el cuadro nuevo
        self.ac = self.a = self.b = None

    def nuevo(self, nombre='noche'):
        self.C = suelo(nombre).astype(F32)
        self.ac = acabado_suelo()
        self.a, self.b = self._campos(self.ac), None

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

    def pinta(self, r, i0, i1, prog=None):
        if i1 > i0:
            dibuja(self.C, r, i0, i1, self.ac.diente, SS, U, M=self.M, prog=prog)

    @staticmethod
    def reduce(C):
        f = lambda i: np.asarray(Image.fromarray(np.ascontiguousarray(C[..., i]), 'F').resize((W, H), Image.LANCZOS))
        return np.clip(np.stack(list(_hilos.map(f, range(3))), -1), 0, 255)

    def limpio(self):
        return self.reduce(self.C)

    def foto(self, encima=(), mira=None, sobre=None, mapas=None):
        """encima: registros que solo pasan. mira: matriz 2×3 (del lienzo a la pantalla, en píxeles finales). sobre(C) → C: lo que se le hace a la hoja entera
        mapas(m) → m: para mover también el grano"""
        C = self.C
        encima = [r for r in encima if r is not None and len(r['cnt'])]
        if encima:
            C = C.copy()
            for r in encima:
                dibuja(C, r, 0, len(r['cnt']), self.ac.diente, SS, U)
        if mira is not None:
            A = np.array(mira, float)
            A[:, 2] *= SS
            C = cv2.warpAffine(C, A, (W * SS, H * SS), flags=cv2.INTER_LINEAR if A[0, 0] >= 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
        if sobre is not None:
            C = np.asarray(sobre(C), F32)                  # el pintor lee floats de 32: uno de 64 sería ruido
        k, m = copy.copy(self.ac), self._mezcla()
        if mapas is not None:
            m = mapas(m)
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


# ------------------------------------------------------------------ un cuadro listo para montarse
class Lamina:
    """el registro de un cuadro, su objetivo (T), su acabado y su lienzo terminado (C, a SS). Queda en salida/montaje"""
    GUARDA = ('r', 'ac', 'T', 'reg', 'pl', 'ru', 'C', 'mas')

    def __init__(self, clave, hace=None, base='noche', rehaz=False):
        """hace() → (ctx, T, reg, rumbo, planos, caminos, acabado[, lo que haga falta])"""
        f = os.path.join(MONT, clave + '.pkl')
        if hace is None or (os.path.exists(f) and not rehaz):
            with open(f, 'rb') as h:
                self.__dict__.update(pickle.load(h))
            return
        ctx, T, reg, rumbo, pl, cam, ac, *mas = hace()
        k = dict(ac)
        k.setdefault('base', None)
        if k['base'] is None:
            k['base'] = suelo(base)[::SS, ::SS].astype(F32)
        self.mas = mas[0] if mas else None
        if isinstance(self.mas, tuple):                                          # la cámara pesa mucho y ya no hace falta
            self.mas = tuple(x for x in self.mas if not hasattr(x, 'caida'))
        c = Cuadro(ctx, T, reg, rumbo, pl, dict(cam), log=lambda s: print('   ', clave, s, flush=True), **k)
        self.r, self.ac = c.R.junta(), c.ac
        self.r['masc'][:] = 1
        self.ru = np.nan_to_num(rumbo if rumbo is not None else np.zeros((H, W)), nan=9).astype(np.float16)
        self.T, self.reg, self.pl, self.C = a8(T), reg, pl, a8(c.C)
        with open(f + '.tmp', 'wb') as h:
            pickle.dump({k: getattr(self, k) for k in self.GUARDA}, h, 4)
        os.replace(f + '.tmp', f)

    def limpio(self):
        return Estudio.reduce(self.C.astype(F32))


REPARTO = {1: .24, 2: .20, 3: .20, 4: .15, 5: .11, 6: .06, 7: .04, 8: .12}
mano = lambda x: 0.55 * smooth(0, 1, x) + 0.45 * (1 - (1 - x) ** 2.4)


def tiempos(r, a, b, reparto=None, curva=mano):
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


OFF = np.array([0, 0.0, 0.16, 0.34, 0.54, 0.74, 0.92, 1.08, 1.2])


def frente(r, campo, off=OFF, cola=0.35, ruido=0.04, fondo=0.08, seed=0):
    """el segundo de cada trazo según un frente que recorre el cuadro: campo(u, v) + lo que tarda cada pasada en seguirlo"""
    g, c, f = rng(seed), centros(r), r['fase']
    n = len(f)
    ra = np.empty(n)
    for k in np.unique(f):
        q = f == k
        ra[q] = np.linspace(0, 1, q.sum())
    t = campo(c[:, 0] / W, c[:, 1] / H) + off[np.minimum(f, 8)] + fondo * ra + g.normal(0, ruido, n)
    return t + cola * (f >= 4) * g.random(n) ** 1.5


class Acto:
    """trazos que se quedan"""

    def __init__(self, r, tau):
        tau = np.asarray(tau)
        o = np.argsort(tau, kind='stable')
        self.r, self.t = (r if np.array_equal(o, np.arange(len(o))) else elige(r, o)), tau[o]

    def cae(self, est, t0, t1):
        est.pinta(self.r, int(np.searchsorted(self.t, t0, 'right')), int(np.searchsorted(self.t, t1, 'right')))


class Fajos:
    """millones de trazos que se quedan, guardados a presión: cada fajo, con sus segundos en orden. Solo se despliegan los que caen en este fotograma"""

    def __init__(self, fajos=()):
        self.f = list(fajos)

    @staticmethod
    def prensa(r, t):
        o = np.argsort(t, kind='stable')
        r, t = elige(r, o), np.asarray(t)[o]
        b = lambda x: np.clip(np.round(x), 0, 255).astype(np.uint8)
        return dict(t=t.astype(np.float64), P=np.clip(np.round((r['P'] + 256) * 16), 0, 65535).astype(np.uint16), fin=np.cumsum(r['cnt']).astype(np.int64), cnt=r['cnt'].astype(np.uint8), c=b(r['c0']),
                    w0=r['w0'].astype(np.float16), w1=r['w1'].astype(np.float16), sem=r['sem'], seco=b(r['seco'] * 200), tipo=r['tipo'], fase=r['fase'], masc=r['masc'])

    @staticmethod
    def abre(f, a, b):
        p0, p1 = int(f['fin'][a - 1]) if a else 0, int(f['fin'][b - 1])
        cnt, c = f['cnt'][a:b].astype(np.int32), f['c'][a:b].astype(F32)
        return dict(P=f['P'][p0:p1].astype(F32) / 16 - 256, cnt=cnt, ini=(np.cumsum(cnt) - cnt).astype(np.int64), c0=c, c1=c, w0=f['w0'][a:b].astype(F32), w1=f['w1'][a:b].astype(F32), sem=f['sem'][a:b],
                    seco=f['seco'][a:b].astype(F32) / 200, tipo=f['tipo'][a:b], fase=f['fase'][a:b], masc=f['masc'][a:b])

    def mete(self, r, t):
        if len(t):
            self.f.append(self.prensa(r, t))

    def entre(self, t0, t1):
        rs, ts = [], []
        for f in self.f:
            if f['t'][0] > t1 or f['t'][-1] <= t0:
                continue
            a, b = int(np.searchsorted(f['t'], t0, 'right')), int(np.searchsorted(f['t'], t1, 'right'))
            if b > a:
                rs.append(self.abre(f, a, b))
                ts.append(f['t'][a:b])
        if not rs:
            return None
        t = np.concatenate(ts)
        o = np.argsort(t, kind='stable')
        return rs[0] if len(rs) == 1 else elige(une(*rs), o)

    def cae(self, est, t0, t1):
        while t0 < t1:                                                               # de medio segundo en medio segundo, para que quepan
            x = min(t1, t0 + .5) if t0 > -1 else min(t1, 0.0)
            r = self.entre(t0, x)
            if r is not None:
                est.pinta(r, 0, len(r['cnt']))
            t0 = x


class Trazo:
    """un solo gesto largo que se ve hacer: avanza por su recorrido entre a y b"""

    def __init__(self, P, w, c, a, b, ease=None, w1=None, sem=5, seco=0.25, masc=1):
        self.r = haz(np.asarray(P, F32)[None], w, c, w1=w1, sem=[sem], seco=seco, masc=masc)
        self.a, self.b, self.ease = a, b, ease or (lambda q: vaiven(q, 1.7))

    def cae(self, est, t0, t1):
        if t1 <= self.a or t0 >= self.b:
            return
        q = float(np.clip((t1 - self.a) / (self.b - self.a), 0, 1))
        est.pinta(self.r, 0, 1, prog=np.full(2, self.ease(q), F32))      # dos, porque con uno solo el pintor entiende «sin progreso»


# ------------------------------------------------------------------ trazos que migran
def _angulo(P):
    d = P[:, -1] - P[:, 0]
    return np.arctan2(d[:, 1], d[:, 0] + 1e-6)


def _gira(P, a):
    c, s = np.cos(a)[:, None], np.sin(a)[:, None]
    return np.stack([P[..., 0] * c - P[..., 1] * s, P[..., 0] * s + P[..., 1] * c], -1)


_cerca = lambda a, b: a + np.pi * np.round((b - a) / np.pi)            # el mismo eje, sin media vuelta de más


class Vuelo:
    """n trazos que salen siendo A = (PA, wa, ca) y aterrizan siendo B = (PB, wb, cb) en su segundo t1. ruta(k, e, a, b) → centro"""

    def __init__(self, A, B, t1, dura, ruta=None, ease=vaiven, estela=1.0, alinea=1.0, color=(0.30, 0.95), ancho=None, sem=None, seco=.3):
        (self.PA, self.wa, self.ca), (self.PB, self.wb, self.cb) = A, B
        n = len(self.PA)
        self.t1 = np.broadcast_to(np.asarray(t1, float), (n,))
        self.t0 = self.t1 - np.broadcast_to(dura, (n,))
        self.sem = (np.arange(n) * 7919 + 13).astype(np.uint32) if sem is None else sem
        self.seco = np.broadcast_to(np.asarray(seco, F32), (n,))
        self.ruta = ruta or (lambda k, e, a, b: a + (b - a) * e[:, None])
        self.ease, self.estela, self.alinea, self.color, self.ancho = ease, estela, alinea, color, ancho
        self.a, self.b = self.PA.mean(1), self.PB.mean(1)
        self.angb, self.anga = _angulo(self.PB), _angulo(self.PA)
        self.fa, self.fb = _gira(self.PA - self.a[:, None], -self.anga), _gira(self.PB - self.b[:, None], -self.angb)

    def llegan(self):
        """los mismos trazos, ya posados: para que se queden"""
        return Acto(haz(self.PB, self.wb, self.cb, sem=self.sem, seco=self.seco, masc=1), self.t1)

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
        rap = np.clip(np.hypot(*v.T) / (2 * d) * np.abs(self.ease(q + 0.02) - self.ease(q - 0.02)) / 0.04 / np.maximum(self.t1[k] - self.t0[k], .1) / 2600, 0, 1.6)
        f = f * np.stack([1 + 1.5 * self.estela * rap, 1 - 0.6 * np.clip(rap, 0, 1)], -1)[:, None]          # cuanto más corre, más largo y más fino
        w = (self.wa[k] + (self.wb[k] - self.wa[k]) * e) * (1 - 0.30 * self.estela * np.clip(rap, 0, 1))
        if self.ancho is not None:
            w = w * self.ancho(q)
        x = smooth(*self.color, q)[:, None]
        return haz(c[:, None] + _gira(f, ang), w, self.ca[k] + (self.cb[k] - self.ca[k]) * x, sem=self.sem[k], seco=self.seco[k])


class Viento:
    """partículas que viven, corren y se gastan: nieve, vaho, polvo de alud. Cada una es un trazo corto en la dirección en que va"""

    def __init__(self, n, nace, vel, vida, ancho, color, a, b, seed=0, largo=0.05, turb=26.0, g=0.0, seco=0.6, cuando=None, crece=0.0):
        r = rng(seed)
        self.p = nace(r, n)
        self.v = vel(r, n, self.p)
        self.L = r.uniform(*vida, n)
        self.t0 = a + (b - a) * (r.random(n) if cuando is None else cuando(r, n))
        self.w = ancho * U * r.uniform(0.5, 1.4, n) ** 1.3
        c = np.asarray(color, F32)
        c = c[r.integers(0, len(c), n)] if c.ndim == 2 else np.broadcast_to(c, (n, 3))
        self.c = np.clip(c + r.normal(0, 9, (n, 1)), 0, 255)
        self.f = r.random((n, 2)) * 6.28
        self.k, self.turb, self.n, self.g, self.seco, self.crece = largo, turb, n, g, seco, crece

    def en(self, t):
        q = (t - self.t0) / self.L
        k = np.flatnonzero((q > 0) & (q < 1))
        if not len(k):
            return None
        q, s = q[k], (t - self.t0[k])[:, None] + np.linspace(-self.k, self.k, 4)[None]
        z = self.turb * U
        P = self.p[k][:, None] + self.v[k][:, None] * s[..., None] * U
        P = P + np.stack([z * np.sin(self.f[k, :1] + 2.3 * s), z * 0.6 * np.sin(self.f[k, 1:] + 3.1 * s) + 0.5 * self.g * U * np.maximum(s, 0) ** 2], -1)
        return haz(P, self.w[k] * np.sin(np.pi * q) ** 0.7 * (1 + self.crece * q), self.c[k], sem=k * 97 + 5, seco=self.seco)


def brisa(L, m, a, b, v=(0, 0), n=1500, fases=(3, 4, 5), jit=1.4, seed=0, r=None, mece=0.0):
    """el pintor no suelta el pincel: donde diga m, sigue repintando con los mismos trazos, llevados por el viento (v, en píxeles por segundo)"""
    g = rng(seed + 500)
    r = L.r if r is None else r
    m = cv2.erode(np.asarray(m).astype(np.uint8), np.ones((7, 7), np.uint8), borderValue=1)

    def dentro(P, ini):
        i = P.astype(int)
        f = (i[:, 0] >= 0) & (i[:, 0] < W) & (i[:, 1] >= 0) & (i[:, 1] < H)
        z = np.zeros(len(P), np.uint8)
        z[f] = m[i[f, 1], i[f, 0]]
        return np.minimum.reduceat(z, ini) > 0
    casa = np.abs(r['c0'] - L.T.astype(F32)[pix(centros(r))]).max(1) < 20       # solo los que ya son del color que se ve ahí
    q = np.flatnonzero(np.isin(r['fase'], fases) & casa & dentro(r['P'], r['ini']))
    if not len(q):
        return Acto(elige(r, np.zeros(0, int)), np.zeros(0))
    N = int(n * (b - a))
    ta = np.sort(a + (b - a) * (np.arange(N) + g.random(N)) / N)
    d = elige(r, g.choice(q, N))
    x = centros(d)
    of = np.asarray(v, float)[None] * U * (ta - a)[:, None] + g.normal(0, jit * U, (N, 2))
    if mece:
        of = g.normal(0, jit * U, (N, 2)) + np.c_[mece * U * np.sin(2.1 * ta + x[:, 0] / W * 9), 0 * ta]
    d['P'] = (d['P'] + np.repeat(of, d['cnt'], 0)).astype(F32)
    k = np.flatnonzero(dentro(d['P'], d['ini']))
    d = elige(d, k)
    z = g.normal(0, 3.0, (len(k), 1))
    d['c0'], d['c1'] = np.clip(d['c0'] + z, 0, 255).astype(F32), np.clip(d['c1'] + z, 0, 255).astype(F32)
    d['sem'] = g.integers(0, 2 ** 31, len(k)).astype(np.uint32)
    return Acto(d, ta[k])


def muestra(r, n, donde=None, fases=(3, 4), seed=0, m=5):
    """n trazos del cuadro, tal como se pintaron → (P, w, c), centros"""
    g = rng(seed)
    q = np.flatnonzero(np.isin(r['fase'], fases))
    c = centros(r)[q]
    if donde is not None:
        k = donde[pix(c)]
        q, c = q[k > 0.5], c[k > 0.5]
    k = g.choice(len(q), min(n, len(q)), replace=False)
    d = elige(r, q[k])
    return (remuestrea(d, 0, len(k), m), d['w0'].copy(), d['c0'].copy()), c[k]


def curva(pts, n=200):
    """una línea suave que pasa por los puntos (en u, v) → n puntos en píxeles, equiespaciados"""
    from scipy.interpolate import CubicSpline
    p = np.array(pts, float) * (W, H)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    return iguales(CubicSpline(d, p)(np.linspace(0, d[-1], 900)), n)


def iguales(q, n):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    t = np.linspace(0, s[-1], n)
    return np.c_[np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])]


def acerca(s, x, y):
    """la hoja, s veces más grande, con el punto (x, y) quieto → para mira y mapas"""
    A = np.array([[s, 0, x * W * (1 - s)], [0, s, y * H * (1 - s)]], float)

    def mapas(m):
        k = {}
        for z, v in m.items():
            w = v[..., 0] if v.ndim == 3 and v.shape[-1] == 1 else v
            k[z] = cv2.warpAffine(np.asarray(w, F32), A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return k
    return dict(mira=A, mapas=mapas) if s > 1.0005 else {}


class Escena:
    """lo que hace cada escena: actos que se quedan, cosas que pasan por encima y qué se le hace a la hoja"""
    entra = 0.0
    desde_cero = False

    def __init__(self, est):
        self.est, self.actos, self.pasan, self.acs = est, [], [], []
        self.monta()

    def monta(self):
        pass

    def paso(self, t0, t1):
        """todo lo que cae entre dos instantes, en su orden. Los cambios de acabado parten el paso"""
        cortes = sorted(x for x, _ in self.acs if t0 < x <= t1)
        for x in [*cortes, t1]:
            for a in self.actos:
                a.cae(self.est, t0, x)
            t0 = x
            for y, ac in self.acs:
                if y == x and y in cortes:
                    self.est.acabado(ac)

    def encima(self, t):
        return [p.en(t) for p in self.pasan]

    def cierra(self):
        """lo que le quede por hacer a la hoja antes de pasar a la escena siguiente"""

    def foto(self, t):
        return self.est.foto(self.encima(t))
