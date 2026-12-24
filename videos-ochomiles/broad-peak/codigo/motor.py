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
from base import F32, Ctx, blur, lum, mix, smooth
from pintor import dibuja

W, H, SS = 1920, 1080, 2
U = float(np.sqrt(W * H) / 1946.0)
AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('BROAD_CACHE', os.path.join(AQUI, '..', 'cache')) + '/'
SALIDA = os.path.join(AQUI, '..', 'salida') + '/'
CAMPOS = ('ini', 'cnt', 'w0', 'w1', 'c0', 'c1', 'tipo', 'fase', 'sem', 'seco', 'masc')
c_ = lambda *a: np.array(a, F32)


# la mano de esta película: pincel más ancho y menos pasadas finas que en un cuadro quieto; la pincelada se tiene que ver
MANO = [(42, 84, None), (22, 70, 17), (11.5, 58, 15.5), (6.2, 50, 15.5), (3.6, 42, 19)]


def acabado(nieve=.55, hueco=.62, seed=7):
    """un solo papel para toda la película: el grano no cambia de una escena a otra"""
    f = f'{CACHE}papel_{seed}.npz'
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
class Quieta:
    """una pintura fija que se va dando trazo a trazo. nace: hora de cada trazo; tarda: lo que dura la pincelada"""

    def __init__(self, R, nace, tarda=.10):
        o = np.argsort(nace, kind='stable')
        self.R = toma(R, o)
        self.t = np.asarray(nace, float)[o]
        self.d = np.broadcast_to(np.asarray(tarda, float), (len(o),))[o] if np.ndim(tarda) else np.full(len(o), float(tarda))
        self.fin = np.maximum.accumulate(self.t + self.d)
        self.i = 0

    def fija(self, C, t):
        """da por terminados los trazos que ya acabaron"""
        n = int(np.searchsorted(self.fin, t, 'right'))
        if n > self.i:
            dibuja(C, self.R, self.i, n, diente(), SS, U)
            self.i = n

    def vivos(self, C, t):
        """los que están a medio dar"""
        n = int(np.searchsorted(self.t, t, 'right'))
        if n > self.i:
            p = np.clip((t - self.t[self.i:n]) / np.maximum(self.d[self.i:n], 1e-3), 0, 1)
            dibuja(C, self.R, self.i, n, diente(), SS, U, prog=(1 - (1 - p) ** 1.7).astype(F32))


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
def oleada(R, donde, niveles=(0, .10, .20, .30, .38, .44, .50), dura=.10, seed=2):
    """donde(cx, cy) → hora en que la mano llega a cada sitio; a eso se le suma el nivel (lo grueso antes que lo fino) y un poco de azar"""
    r = np.random.default_rng(seed)
    c = centro(R)
    n = np.asarray(niveles)[np.clip(R['fase'].astype(int) - 1, 0, len(niveles) - 1)]
    return donde(c[:, 0], c[:, 1]) + n + r.random(len(c)) * dura


def encuadra(C, cx=.5, cy=.5, z=1.0, giro=0.0, grande=False):
    """una cámara que se mueve sobre el cuadro ya pintado: centro (fracción) y aumento. grande: devuelve un lienzo entero en vez del fotograma"""
    n = SS if grande else 1                                                    # tamaño de salida
    if abs(z - 1) < 1e-4 and abs(cx - .5) < 1e-4 and abs(cy - .5) < 1e-4 and not giro:
        return C if grande else reduce2(C)
    h = .5 / z
    cx, cy = min(max(cx, h), 1 - h), min(max(cy, h), 1 - h)
    k = SS / z / n
    c, s = np.cos(np.radians(giro)) * k, np.sin(np.radians(giro)) * k
    w, a = (W * n - 1) / 2, (H * n - 1) / 2
    M = np.array([[c, -s, cx * W * SS - c * w + s * a - .5], [s, c, cy * H * SS - s * w - c * a - .5]], np.float64)
    if k > 1.25:
        C = cv2.blur(C, (2, 2))                                              # deja el centro medio píxel atrás: se le devuelve, y con z = 1 da lo mismo que reduce2
        M[:, 2] += .5
    return cv2.warpAffine(C, M, (W * n, H * n), flags=(cv2.INTER_CUBIC if grande else cv2.INTER_LINEAR) | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)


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
