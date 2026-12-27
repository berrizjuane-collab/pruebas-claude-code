"""motor.py — el lienzo de la película: trazos que nacen a su hora, gente que camina encima y el acabado de siempre.

Una escena es una lista de capas. Cada capa sabe cuándo nace cada una de sus pinceladas (en segundos de película):

  · lo que se queda quieto se pinta una vez y ya no se toca: el lienzo lo recuerda;
  · un trazo que está a medio dar se pinta hasta donde va la mano;
  · la gente y todo lo que se mueve se vuelve a pintar en cada fotograma, encima.
"""
import os

import cv2
import numpy as np

import guion as GU
from acabado import Acabado
from base import F32, Ctx

W, H, SS = 1920, 1080, 2
U = float(np.sqrt(W * H) / 1946.0)
AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('LHOTSE_CACHE', os.path.join(AQUI, '..', 'cache')) + '/'
SALIDA = os.path.join(AQUI, '..', 'salida') + '/'
c_ = lambda *a: np.array(a, F32)


def acabado(nieve=.55, hueco=.62, seed=7):
    """un solo papel para toda la película: el grano no cambia de una escena a otra"""
    g = Ctx(2 * W, 2 * H, seed)
    a = Acabado(g, np.full((2 * H, 2 * W), 2, np.uint8), k_tiza=nieve, k_hueco=hueco).reducido(2)
    return a


_AC = []


def papel():
    if not _AC:
        _AC.append(acabado())
    return _AC[0]


def diente():
    return papel().diente


def reduce2(C):
    return cv2.resize(C, (W, H), interpolation=cv2.INTER_AREA)


# ---------------------------------------------------------------- registros
def toma(R, q):
    """los trazos q (índices o máscara) de un registro, en su orden"""
    q = np.nonzero(q)[0] if np.asarray(q).dtype == bool else np.asarray(q)
    cnt = R['cnt'][q]
    n = int(cnt.sum())
    ini = np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype(np.int64) if len(q) else np.zeros(0, np.int64)
    k = np.repeat(R['ini'][q] - ini, cnt) + np.arange(n)
    o = {c: R[c][q] for c in R if c not in ('P', 'ini', 'cnt') and len(R[c]) == len(R['cnt'])}
    o.update(P=R['P'][k], ini=ini, cnt=cnt)
    return o


def junta(*Rs):
    Rs = [r for r in Rs if r is not None and len(r['cnt'])]
    if not Rs:
        return None
    k, out = 0, []
    for r in Rs:
        q = dict(r)
        q['ini'] = r['ini'] + k
        k += len(r['P'])
        out.append(q)
    cl = set(out[0]).intersection(*out[1:]) if len(out) > 1 else set(out[0])
    return {c: np.concatenate([r[c] for r in out]) for c in cl}


def centro(R):
    a = np.add.reduceat(R['P'], R['ini'].astype(np.int64)) if len(R['cnt']) else np.zeros((0, 2), F32)
    return a / R['cnt'][:, None]


def registro(P, w, col, sem=None, seco=.4, fase=1, seed=1):
    """trazos a mano: P (n, k, 2) en píxeles, w ancho, col color"""
    n, k = P.shape[:2]
    r = np.random.default_rng(seed)
    f = lambda x, t: np.broadcast_to(np.asarray(x, t), (n,)).copy()
    c = np.broadcast_to(np.asarray(col, F32), (n, 3)).copy()
    return dict(P=P.reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * k, cnt=np.full(n, k, np.int32), w0=f(w, F32), w1=f(w, F32), c0=c, c1=c.copy(), tipo=np.zeros(n, np.uint8), fase=f(fase, np.uint8),
                sem=r.integers(0, 2 ** 31, n).astype(np.uint32) if sem is None else sem, seco=f(seco, F32), masc=np.zeros(n, np.int8))


# ---------------------------------------------------------------- capas
def seca(capas, C, t):
    """da por secas las capas, de abajo arriba: ninguna se fija hasta que la de debajo está entera. Así el cuadro sale igual se empiece por donde se empiece"""
    for q in capas:
        q.fija(C, t)
        if q.i < len(q.t):
            break


class Escena:
    """base: lienzo de partida (SS). Las clases hijas rellenan self.quietas y pintan lo móvil en `encima`"""
    nombre = ''

    def __init__(self):
        k = [n for n, *_ in GU.ESCENAS].index(self.nombre)
        a, m = GU.ESCENAS[k][1:3]
        self.t0, self.t1 = GU.c(a), GU.c(a + m) if k < len(GU.ESCENAS) - 1 else GU.TOTAL
        self.quietas, self.C = [], None

    def empieza(self, base):
        self.C = base.astype(F32).copy()

    def encima(self, C, t):
        return C

    def lienzo(self, t):
        seca(self.quietas, self.C, t)
        C = self.C.copy()
        for q in self.quietas:
            q.vivos(C, t)
        return self.encima(C, t)

    def fuerza(self, t):
        """parámetros del acabado"""
        return {}


def guarda_base(nombre, C):
    np.save(f'{CACHE}base_{nombre}.npy', np.clip(C + .5, 0, 255).astype(np.uint8))


def lee_base(nombre, color=(34, 36, 48)):
    f = f'{CACHE}base_{nombre}.npy'
    if os.path.exists(f):
        return np.load(f).astype(F32)
    return np.ones((H * SS, W * SS, 3), F32) * c_(*color)


# ---------------------------------------------------------------- hora de nacer
_GR = []


def acaba(im, **k):
    """el toque del papel, a media fuerza: el color manda y el grano acompaña"""
    q = dict(temblor=.5, lavado=.36, hueco=.72, tiza=(.62, .50, .40), borde=.85, tono=.5, enfoque=.7)
    q.update(k)
    return papel().aplica(im, **q)


def grano():
    """el grano del papel como percentil 0..1: qué poros se llenan antes"""
    if not _GR:
        g = np.asarray(diente(), F32)
        o = np.empty(g.size, F32)
        o[np.argsort(g.ravel())] = np.linspace(0, 1, g.size, dtype=F32)
        _GR.append(o.reshape(g.shape))
    return _GR[0]
