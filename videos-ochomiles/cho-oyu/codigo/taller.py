"""taller.py — lo que comparten todas las escenas: el papel, el viento que nunca se para (salvo una vez) y las maneras de mover la pintura.

Toda la película es una función de la hora. El viento es una sola cuenta: cuántos píxeles ha recorrido hasta t. Mientras corre, la pintura corre; en 2006 se
para, y se para todo a la vez.
"""
import os
import pickle

import cv2
import numpy as np

import pintor as PT
import rio
from acabado import Acabado
from base import F32, Ctx, blur, lum, mix, smooth
from pintor import orientacion

W, H, U = 1920, 1080, .7401
AQUI = os.path.dirname(os.path.abspath(__file__))
CA = os.path.join(AQUI, '..', 'cache') + '/'
c_ = lambda *a: np.array(a, F32)
FONDO, ABISMO, GRIETA = c_(11, 38, 33), c_(7, 26, 22), c_(18, 56, 47)
NIEVE, TENUE, TURQUESA, CALIZA, COBALTO = c_(220, 239, 229), c_(156, 185, 174), c_(111, 220, 198), c_(215, 222, 166), c_(10, 79, 110)
NARANJA, AMBAR, TERRA = c_(214, 104, 44), c_(226, 168, 78), c_(150, 66, 40)
FIN = dict(temblor=.9, lavado=.46, hueco=1.25, tiza=(1.05, .85, .70), borde=1.0, tono=.4, enfoque=.8)
_P = {}


def papel():
    """el papel y su grano: se hace una vez"""
    if 'p' not in _P:
        f = CA + 'papel.pkl'
        if os.path.exists(f):
            _P['p'] = pickle.load(open(f, 'rb'))
        else:
            _P['p'] = Acabado(Ctx(2 * W, 2 * H, 7), np.full((2 * H, 2 * W), 2, np.uint8), k_tiza=.55, k_hueco=.62).reducido(2)
            pickle.dump(_P['p'], open(f, 'wb'))
    return _P['p']


diente = lambda: papel().diente


def una_vez(nombre, hace):
    """lo que cuesta calcular se guarda: un dict de matrices y ríos"""
    f = CA + nombre + '.pkl'
    if nombre not in _P:
        if os.path.exists(f):
            _P[nombre] = pickle.load(open(f, 'rb'))
        else:
            _P[nombre] = hace()
            pickle.dump(_P[nombre], open(f + f'.{os.getpid()}', 'wb'), 4)
            os.replace(f + f'.{os.getpid()}', f)
    return _P[nombre]


# ------------------------------------------------------------------ el viento
#          hora, px/s
RACHA = [(-60, 40), (0, 46), (.8, 90), (3, 80), (6.8, 60), (9.0, 520), (9.7, 170), (17.6, 170), (19.4, 460), (20.3, 90), (27.9, 80), (28.6, 260), (29.4, 14), (35.4, 14), (36.1, 620),
         (37.2, 120), (38.9, 260), (39.6, 90), (41.6, 46), (48.6, 60), (49.5, 760), (50.6, 330), (56.4, 360), (57.2, 620), (58.2, 300), (61.6, 200), (62.4, 60), (64.3, 40), (64.5, 900),
         (64.9, 110), (68.9, 96), (69.6, 60), (70.4, 0), (78.3, 0), (78.7, 560), (80.4, 700), (81.2, 220), (84.4, 90), (87.6, 90), (89.5, 900), (92, 1200)]
_t = np.arange(-60, 92, 1 / 120)
_v = np.interp(_t, *np.array(RACHA, float).T)
_s = np.concatenate([[0], np.cumsum((_v[1:] + _v[:-1]) / 240)])
viento = lambda t: np.interp(np.asarray(t, float), _t, _s)
fuerza = lambda t: float(np.interp(t, _t, _v))


def suave(a, b, t):
    """0→1 entre a y b, con arranque y frenada"""
    x = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1)
    return x * x * x * (x * (6 * x - 15) + 10)


def acel(a, b, t, n=3.0):
    """0→1, arrancando despacio y llegando lanzado"""
    return np.clip((np.asarray(t, float) - a) / (b - a), 0, 1) ** n


def frena(a, b, t, n=3.0):
    """0→1, saliendo lanzado y llegando despacio"""
    return 1 - np.clip((b - np.asarray(t, float)) / (b - a), 0, 1) ** n


# ------------------------------------------------------------------ mover carriles
def por_punto(r, x):
    """un valor por carril, repartido a sus puntos"""
    return np.repeat(np.asarray(x, F32), r.cnt, 0)


def a_la_vista(r, P, ek, margen=30):
    """qué carriles tocan el cuadro"""
    x, y = P[:, 0], P[:, 1]
    m = margen + r.w * (1 if ek is None else ek)
    a, b = np.minimum.reduceat(x, r.ini), np.maximum.reduceat(x, r.ini)
    c, d = np.minimum.reduceat(y, r.ini), np.maximum.reduceat(y, r.ini)
    return (b > -m) & (a < W + m) & (d > -m) & (c < H + m)


def corre(C, r, t, P=None, ek=None, sale=900.0, vi=viento, quien=None, tapa=None):
    """pinta los carriles r en la hora t. P: ya en pantalla; ek: escala por carril (o número); quien: máscara de carriles; tapa: función del dict del tren"""
    if r is None or not len(r):
        return C
    v = (r.nace < t)
    if quien is not None:
        v = v & quien
    if ek is not None and np.ndim(ek) == 0:
        ek = np.full(len(r), ek, F32)
    v &= a_la_vista(r, r.P if P is None else P, ek)
    if not v.any():
        return C
    if v.mean() < .8:
        q = np.nonzero(v)[0]
        if P is not None:
            k = np.repeat(v, r.cnt)
            P = P[k]
        r, ek = r.toma(q), None if ek is None else ek[q]
    else:
        n = r.nace
        r2 = rio.Rio.__new__(rio.Rio)
        r2.__dict__.update(r.__dict__)
        r2.nace = np.where(v, n, rio.NADA).astype(F32)
        r = r2
    q = rio.tren(r, t, vi, P, ek, sale)
    if q is None or not len(q['cnt']):
        return C
    if tapa is not None:
        q = tapa(q, r)
    pon(C, q)
    return C


def pon(C, q):
    n = len(q['cnt'])
    if n:
        PT.dibuja(C, q, 0, n, diente(), 1, U, franjas=32)
    return C


def criba(q, ok):
    """del tren de un instante, solo las pinceladas ok"""
    return {k: (x[ok] if k != 'P' else x) for k, x in q.items()}


def centro(q):
    """el punto medio de cada pincelada"""
    k = q['ini'] + q['cnt'] // 2
    return q['P'][k]


def zoom(P, s, fx, fy, dx=0.0, dy=0.0):
    return ((P - (fx, fy)) * s + (fx + dx, fy + dy)).astype(F32)


# ------------------------------------------------------------------ volar: de un sitio de un cuadro a un sitio del siguiente
class Vuelo:
    """pinceladas que dejan un cuadro y van a parar a otro. A, B: (x, y, ángulo, largo, ancho) por pincelada; sale y llega, a su hora. En medio, viento"""
    N = 7

    def __init__(self, A, B, ca, cb, sale, llega, comba=.22, seed=1, seco=.35):
        r = np.random.default_rng(seed)
        self.A, self.B = np.asarray(A, F32), np.asarray(B, F32)
        self.ca, self.cb = np.asarray(ca, F32), np.asarray(cb, F32)
        n = len(self.A)
        self.t0, self.t1 = np.broadcast_to(np.asarray(sale, F32), (n,)).copy(), np.broadcast_to(np.asarray(llega, F32), (n,)).copy()
        self.sem = r.integers(0, 2 ** 31, n).astype(np.uint32)
        self.seco = np.full(n, seco, F32)
        d = np.hypot(*(self.B[:, :2] - self.A[:, :2]).T)
        dir_ = lambda q, s: np.stack([np.cos(q[:, 2]), np.sin(q[:, 2])], 1) * s[:, None]
        a, b = dir_(self.A, np.ones(n)), dir_(self.B, np.ones(n))
        h = self.B[:, :2] - self.A[:, :2]
        a = np.where(((a * h).sum(1) < 0)[:, None], -a, a)
        b = np.where(((b * h).sum(1) < 0)[:, None], -b, b)
        k = (comba * d + 40) * r.uniform(.6, 1.6, n)
        c = r.normal(0, .22, (n, 2)) * d[:, None] * comba * 2
        self.P0, self.P3 = self.A[:, :2], self.B[:, :2]
        self.P1, self.P2 = self.P0 + a * k[:, None] + c, self.P3 - b * k[:, None] + c
        self.d = np.maximum(d, 1.0)

    def en(self, t, quien=None):
        u = (t - self.t0) / (self.t1 - self.t0)
        v = (u > 0) & (u < 1)
        if quien is not None:
            v &= quien
        q = np.nonzero(v)[0]
        if not len(q):
            return None
        u = u[q]
        s = np.where(u < .5, 4 * u ** 3, 1 - (2 - 2 * u) ** 3 / 2)                       # sale y llega despacio; en medio, lanzada
        vel = np.where(u < .5, 12 * u ** 2, 3 * (2 - 2 * u) ** 2)                         # ds/du
        L = self.A[q, 3] + (self.B[q, 3] - self.A[q, 3]) * s + .055 * vel * self.d[q]     # cuanto más corre, más se estira
        ds = .5 * L / self.d[q]
        k = np.linspace(-1, 1, self.N, dtype=F32)
        x = np.clip(s[:, None] + ds[:, None] * k, -.2, 1.2)
        # más allá de los extremos, sigue recta
        y = np.clip(x, 0, 1)[..., None]
        P = (1 - y) ** 3 * self.P0[q, None] + 3 * (1 - y) ** 2 * y * self.P1[q, None] + 3 * (1 - y) * y ** 2 * self.P2[q, None] + y ** 3 * self.P3[q, None]
        e0, e1 = self.P1[q] - self.P0[q], self.P3[q] - self.P2[q]
        e0, e1 = e0 / np.maximum(np.hypot(*e0.T), 1)[:, None], e1 / np.maximum(np.hypot(*e1.T), 1)[:, None]
        P = P + (np.minimum(x, 0) * self.d[q, None])[..., None] * e0[:, None] + (np.maximum(x - 1, 0) * self.d[q, None])[..., None] * e1[:, None]
        w = (self.A[q, 4] + (self.B[q, 4] - self.A[q, 4]) * s) * (1 - .30 * np.minimum(vel / 3, 1))
        c = self.ca[q] + (self.cb[q] - self.ca[q]) * s[:, None]
        n = len(q)
        return dict(P=P.reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * self.N, cnt=np.full(n, self.N, np.int32), w0=(w * .7).astype(F32), w1=w.astype(F32), c0=c.astype(F32), c1=c.astype(F32),
                    tipo=np.zeros(n, np.uint8), sem=self.sem[q], seco=(self.seco[q] + .35 * np.minimum(vel / 3, 1)).astype(F32), masc=np.zeros(n, np.int8), quien=q)

    def pinta(self, C, t, quien=None):
        q = self.en(t, quien)
        return C if q is None else pon(C, q)


def fichas(r, P=None, ek=1.0):
    """(x, y, ángulo, largo, ancho) de cada carril, para el vuelo"""
    P = r.P if P is None else P
    a, b = P[r.ini], P[r.ini + r.cnt - 1]
    d = b - a
    m = P[r.ini + r.cnt // 2]
    return np.c_[m, np.arctan2(d[:, 1], d[:, 0]), np.minimum(np.hypot(*d.T), r.tramo * ek), r.w * ek].astype(F32)


def vendaval(r, t, t0, dir_=(1.0, 0.0), acel_=2600.0, P=None, seed=5, tuerce=1.0):
    """la pintura arrancada por el viento: cada pincelada se endereza hacia donde sopla y se va. → P', vivos"""
    P = r.P if P is None else P
    g = np.random.default_rng(seed)
    u = np.clip(t - np.broadcast_to(t0, (len(r),)), 0, None)
    k = np.minimum(u / .35, 1) ** 1.5 * tuerce
    m = P[r.ini + r.cnt // 2]
    d = np.array(dir_, F32)
    d = d / np.hypot(*d)
    s = r.arco - np.repeat(r.arco[r.ini + r.cnt // 2], r.cnt)
    q = .5 * acel_ * g.uniform(.6, 1.5, len(r)) * u ** 2
    lat = g.normal(0, 60, len(r)) * u
    M = m + (q[:, None] * d + lat[:, None] * np.array((-d[1], d[0]))).astype(F32)
    kk = np.repeat(k, r.cnt)[:, None].astype(F32)
    est = 1 + .9 * np.repeat(np.minimum(u * 2.2, 1.6), r.cnt)[:, None]
    P2 = np.repeat(M, r.cnt, 0) + (P - np.repeat(m, r.cnt, 0)) * (1 - kk) + s[:, None] * d * kk * est
    return P2.astype(F32)


def alma(C, letras=None, **k):
    """el acabado: lo último de cada fotograma"""
    return papel().aplica(C, **{**FIN, **k})


# ------------------------------------------------------------------ los dos lados
_FRIO = np.array([(9, 34, 40), (30, 92, 104), (92, 164, 160), (176, 218, 204), (240, 246, 232)], F32)
_CALIDO = np.array([(34, 28, 18), (104, 62, 30), (184, 116, 54), (236, 186, 108), (255, 240, 204)], F32)


def _rampa(c, tabla, k, realce):
    l = np.clip(lum(c) / 255.0 * realce, 0, 1) * (len(tabla) - 1)
    i = np.minimum(l.astype(int), len(tabla) - 2)
    f = (l - i)[..., None]
    r = tabla[i] * (1 - f) + tabla[i + 1] * f
    return c * (1 - k) + r * k


calido = lambda c, k=.72: np.clip(_rampa(c, _CALIDO, k, 1.06), 0, 255).astype(F32)
frio = lambda c, k=.6: np.clip(_rampa(c, _FRIO, k, 1.0), 0, 255).astype(F32)


def lado(q, xb, ancho=46.0, k=.72):
    """a la derecha de xb, el color del otro lado"""
    if q is None or not len(q['cnt']):
        return q
    m = centro(q)[:, 0] + ((q['sem'] >> 4) % 1000 / 500.0 - 1) * ancho
    v = m > xb
    if v.any():
        q = dict(q)
        for c in ('c0', 'c1'):
            a = q[c].copy()
            a[v] = calido(a[v], k)
            q[c] = a
    return q


def aparta(q, caja, col, k=.75, borde=90.0):
    """detrás de lo que se lee, el cuadro baja la voz: las pinceladas dentro de la caja (x0, y0, x1, y1) se acercan a un solo color"""
    if q is None or not len(q['cnt']) or k <= 0:
        return q
    m = centro(q)
    j = ((q['sem'] >> 5) % 997 / 498.0 - 1) * borde * .5
    d = np.hypot(np.maximum(np.maximum(caja[0] - m[:, 0], m[:, 0] - caja[2]), 0), np.maximum(np.maximum(caja[1] - m[:, 1], m[:, 1] - caja[3]), 0)) + j
    w = (np.clip(1 - d / borde, 0, 1) * k)[:, None]
    q = dict(q)
    for c in ('c0', 'c1'):
        q[c] = (q[c] + (np.asarray(col, F32) - q[c]) * w).astype(F32)
    return q


def trazos(P, w0, w1, c0, c1, sem, seco=.4):
    """un puñado de pinceladas sueltas, todas de los mismos puntos: P (n, m, 2)"""
    n, m = P.shape[:2]
    b = lambda v, k=None: np.broadcast_to(np.asarray(v, F32), (n,) if k is None else (n, k)).copy()
    return dict(P=P.reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * m, cnt=np.full(n, m, np.int32), w0=b(w0), w1=b(w1), c0=np.clip(b(c0, 3), 0, 255), c1=np.clip(b(c1, 3), 0, 255),
                tipo=np.zeros(n, np.uint8), sem=np.asarray(sem, np.uint32), seco=b(seco), masc=np.zeros(n, np.int8))


def crece(q, g):
    """cada pincelada, solo su primera fracción g (0..1): así se pinta"""
    g = np.clip(g, 0, 1)
    ok = g > .03
    if ok.all() and (g >= 1).all():
        return q
    cn, ini = q['cnt'], q['ini']
    n = len(cn)
    tot = int(cn.sum())
    k = np.repeat(np.arange(n), cn)
    j = np.arange(tot) - np.repeat(np.concatenate([[0], np.cumsum(cn)[:-1]]), cn)
    ii = np.repeat(ini, cn) + j
    f = g[k] * (cn[k] - 1)
    a = np.minimum(j, np.floor(f)).astype(int)
    b = np.minimum(a + 1, cn[k] - 1)
    u = np.where(j <= f, 0.0, f - np.floor(f))[:, None]
    P = q['P']
    o = dict(q)
    Q = np.empty_like(P[:tot])
    Q[:] = P[ini[k] + a] * (1 - u) + P[ini[k] + b] * u
    o['P'], o['ini'] = Q.astype(F32), np.concatenate([[0], np.cumsum(cn)[:-1]]).astype(np.int64)
    return criba(o, ok)
