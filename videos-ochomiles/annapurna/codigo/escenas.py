"""escenas.py — las catorce escenas y las trece maneras de que una imagen nazca de los trazos de la anterior.

El tiempo de cada escena se cuenta desde su primer compás (guion.py); `ant` dice cuánto antes empieza a moverse la pintura.
"""
import copy

import cv2
import numpy as np

import figuras
import montes
import paisajes
import personajes
from base import F32, Ctx, blur, lum, ruido1d, smooth
from cuadro import camino, lienzo
from guion import DURACION, T, granos_cifra
from motor import (FPS, H, SS, U, W, Acto, Lamina, Vuelo, _cerca, arranca, barrido, borrado, c_, centros, elige, entra, haz, mueve, pasa, sale, tiempos, vaiven)

HACE = {**figuras.ESCENAS, **montes.ESCENAS, **paisajes.ESCENAS, **personajes.ESCENAS}
OFF = {1: 0.0, 2: 0.30, 3: 0.55, 4: 0.85, 5: 1.15, 6: 1.45, 7: 1.75}
rng = np.random.default_rng


def hace(nom, *a, **k):
    return lambda: HACE[nom](W, H, *a, **k)


def frente(r, campo, off=OFF, cola=0.6, ruido=0.05, fondo=0.10, seed=0):
    """el segundo de cada trazo según un frente que recorre el cuadro: campo(u, v) + lo que tarda cada pasada en seguirlo"""
    g = rng(seed)
    c = centros(r)
    f = r['fase']
    n = len(f)
    ra = np.empty(n)
    for k in np.unique(f):
        q = f == k
        ra[q] = np.linspace(0, 1, q.sum())
    t = campo(c[:, 0] / W, c[:, 1] / H) + np.array([off.get(int(k), 1.8) for k in range(9)])[f] + fondo * ra + g.normal(0, ruido, n)
    return t + cola * (f >= 4) * g.random(n) ** 1.5


def curva(pts, n=200):
    """una línea suave que pasa por los puntos (en u, v) → n puntos en píxeles, equiespaciados"""
    from scipy.interpolate import CubicSpline
    p = np.array(pts, float) * (W, H)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    q = CubicSpline(d, p)(np.linspace(0, d[-1], 900))
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    t = np.linspace(0, s[-1], n)
    return np.c_[np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])]


def tramos(L, m=7, solape=1):
    """una línea larga partida en trazos que se pisan → (n, m, 2)"""
    n = (len(L) - 1) // (m - 1)
    return np.stack([L[max(0, i * (m - 1) - 0):i * (m - 1) + m] for i in range(n)]).astype(F32)


class Viento:
    """partículas que viven, corren y se gastan: nieve, polvo, vaho. Cada una es un trazo corto en la dirección en que va"""

    def __init__(self, n, nace, vel, vida, ancho, color, a, b, seed=0, largo=0.05, turb=26.0):
        g = rng(seed)
        self.p = nace(g, n)
        self.v = vel(g, n, self.p)
        self.L = g.uniform(*vida, n)
        self.t0 = a + (b - a) * g.random(n) - 0.0
        self.w = ancho * U * g.uniform(0.5, 1.4, n) ** 1.3
        self.c = np.clip(np.asarray(color, F32) + g.normal(0, 9, (n, 1)), 0, 255)
        self.f = g.random((n, 2)) * 6.28
        self.k, self.turb, self.n = largo, turb, n

    def sigue(self, hasta, cero):
        """las mismas partículas en otro reloj (cero: su segundo 0); las que nacen después de «hasta» ya no nacen"""
        v = copy.copy(self)
        v.t0 = self.t0 - cero
        v.L = np.where(self.t0 < hasta, self.L, 1e-6)
        return v

    def en(self, t):
        q = (t - self.t0) / self.L
        k = np.flatnonzero((q > 0) & (q < 1))
        if not len(k):
            return None
        q, s = q[k], (t - self.t0[k])[:, None] + np.linspace(-self.k, self.k, 4)[None]
        z = self.turb * U
        P = self.p[k][:, None] + self.v[k][:, None] * s[..., None]
        P = P + np.stack([z * np.sin(self.f[k, :1] + 2.3 * s), z * 0.6 * np.sin(self.f[k, 1:] + 3.1 * s)], -1)
        return haz(P, self.w[k] * np.sin(np.pi * q) ** 0.7, self.c[k], sem=k * 97 + 5, seco=0.6)


def brisa(L, m, a, b, v=(26, -3), n=1500, fases=(3, 4, 5), jit=1.4, seed=0, r=None):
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
    q = np.flatnonzero(np.isin(r['fase'], fases) & dentro(r['P'], r['ini']))
    if not len(q):
        return Acto(elige(r, np.zeros(0, int)), np.zeros(0))
    N = int(n * (b - a))
    ta = a + (b - a) * (np.arange(N) + g.random(N)) / N
    d = elige(r, g.choice(q, N))
    of = np.asarray(v, float)[None] * U * (ta - a)[:, None] + g.normal(0, jit * U, (N, 2))
    d['P'] = (d['P'] + np.repeat(of, d['cnt'], 0)).astype(F32)
    ta = np.sort(ta)
    k = np.flatnonzero(dentro(d['P'], d['ini']))
    d = elige(d, k)
    d['c0'] = np.clip(d['c0'] + g.normal(0, 3.0, (len(k), 1)), 0, 255).astype(F32)
    d['c1'] = np.clip(d['c1'] + g.normal(0, 3.0, (len(k), 1)), 0, 255).astype(F32)
    d['sem'] = g.integers(0, 2 ** 31, len(k)).astype(np.uint32)
    return Acto(d, ta[k])


class Desprende:
    """trazos del cuadro que pierden agarre: se despegan en s0, caen (o se los lleva algo) y se gastan. tope: hasta cuándo se ven en cada sitio"""

    def __init__(self, A, s0, vida, va, giro=2.4, estira=0.8, fin=0.25, tope=None, color=None, seed=0, espera=0.0):
        g = rng(seed)
        self.espera = espera
        self.P, self.w, self.c = A
        n = len(self.w)
        self.s0, self.vida, self.va, self.tope = np.asarray(s0), vida, va, tope
        self.om, self.m, self.estira, self.fin, self.color = g.normal(0, giro, n), g.uniform(0.8, 1.25, n), estira, fin, color

    def en(self, t):
        s = t - self.s0
        k = np.flatnonzero((s > -self.espera) & (s < self.vida))
        if not len(k):
            return None
        z, ce = np.maximum(s[k], 0), self.P[k, self.P.shape[1] // 2]
        a = self.om[k] * z ** 1.4
        q = self.P[k] - ce[:, None]
        q = np.stack([q[..., 0] * np.cos(a)[:, None] - q[..., 1] * np.sin(a)[:, None], q[..., 0] * np.sin(a)[:, None] + q[..., 1] * np.cos(a)[:, None]], -1)
        d = ce + self.va(z, self.m[k]) * U
        w = self.w[k] * (1 - (1 - self.fin) * z / self.vida)
        w = w * smooth(self.vida, self.vida - 0.12, z)
        if self.tope is not None:
            w = w * np.clip((self.tope(d[:, 0] / W, d[:, 1] / H) - t) / 0.12, 0, 1)
        v = w > 0.4
        c = self.c[k]
        if self.color is not None:
            c = c + (np.asarray(self.color, F32) - c) * smooth(0.1, 0.7, z / self.vida)[:, None]
        return haz((q * (1 + self.estira * z)[:, None, None] + d[:, None])[v], w[v], c[v], sem=k[v] * 13 + 1, seco=0.5)


def hasta(r, n):
    """los n primeros trazos de un registro"""
    return {k: (v if k == 'P' else v[:n]) for k, v in r.items()}


class Escena:
    ant = 0.0

    def __init__(self, est):
        self.est, self.actos, self.vuelos, self.cortes = est, [], [], []
        self.prepara()

    def paso(self, t0, t1):
        """avanza de fotograma en fotograma, aunque se le pida un salto: así el lienzo sale idéntico se mire lo que se mire"""
        v = [a.t for a in self.actos if len(a.t)]
        lo, hi = min(x[0] for x in v), max(x[-1] for x in v)
        i0, i1 = int(np.floor(max(t0, lo - 0.1) * FPS + 0.5)), int(np.floor(min(t1, hi + 0.1) * FPS + 0.5))
        antes = t0
        for i in range(i0 + 1, i1 + 1):
            t = i / FPS
            for tc, ac in self.cortes:                                 # dentro de una escena también puede empezar otro cuadro, con su grano
                if antes < tc <= t:
                    self.est.acabado(ac)
            for a in self.actos:
                a.cae(self.est, antes, t)
            antes = t
        if t1 > hi:
            for a in self.actos:
                a.cae(self.est, antes, t1)

    def encima(self, t):
        return [v.en(t) for v in self.vuelos]

    def con_todo(self, *actos):
        """el lienzo como quedará después de esos actos (para pintar encima el siguiente cuadro)"""
        def f():
            C = self.est.C.copy()
            from pintor import dibuja
            for a in actos:
                dibuja(C, a.r, 0, len(a.t), self.est.ac.diente, SS, U)
            return C
        return f

    def primera(self, L, tau, dura, A, ruta, **k):
        """la primera pasada del cuadro llega volando; el resto se pinta detrás"""
        self.vuelos.append(Vuelo(L.r, 0, L.n1, tau, dura, A, ruta, **k))


# ================================================================== 1 · el cuenco
class Cuenco(Escena):
    BOCA = (0.604 * W, 0.532 * H)
    VASO, MESA = 2, 6

    def prepara(self):
        e = self.est
        v = Lamina('cuenco', hace('cuenco'), lambda: lienzo(W, H))
        e.nuevo(v.ac)
        e.acabado(v.ac)
        tv = tiempos(v.r, 0.12, 2.9)
        av = Acto(v.r, tv)
        ll = Lamina('lleno', hace('lleno'), self.con_todo(av), solo=lambda I: cv2.dilate((np.abs(np.clip(HACE['lleno'](W, H)[1], 0, 255) - v.T).max(2) > 14).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
        # el montón sube como sube la cuenta de granos
        c, g = centros(ll.r), rng(4)
        arroz = cv2.dilate((ll.I == 5).astype(np.uint8), np.ones((41, 41), np.uint8))[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)] * (c[:, 1] < 0.782 * H) > 0
        x = np.abs(c[:, 0] / W - 0.588) / 0.125                                    # es un cono: sube a la vez en todo el talud
        alto = np.clip((0.735 - c[:, 1] / H - 0.0) / 0.165 + 0.55 * np.clip(x, 0, 1), 0, 1)
        f = np.array([0, 0, .10, .18, .26, .34, .40, .46])[ll.r['fase']]
        tl = 1.75 + 4.2 * alto ** 0.85 + f + 0.06 * g.random(len(c))
        tl = np.where(arroz, tl, 2.6 + 3.6 * g.random(len(c)))
        # la brocha ancha del arroz se sale; detrás, el borde del cuenco y la mesa se vuelven a perfilar con sus propios trazos
        zona = cv2.dilate(cv2.morphologyEx((ll.I == 5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)), np.ones((3, 3), np.uint8))
        zona[:int(0.565 * H)] = 0                                                           # solo el montón: ni el cucharón ni los granos sueltos
        lejos = cv2.distanceTransform(1 - zona, cv2.DIST_L2, 5)
        c, i = centros(v.r), np.clip(v.r['P'].astype(int), 0, (W - 1, H - 1))
        cu = v.I[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)]
        k = np.zeros(len(c), bool)
        for q in (0, self.MESA, self.VASO):                                                            # cada trazo, dentro de lo suyo
            libre = cv2.distanceTransform(((v.I == q) & (zona == 0)).astype(np.uint8), cv2.DIST_L2, 5)
            d = np.minimum.reduceat(libre[i[:, 1], i[:, 0]], v.r['ini'])
            k |= (cu == q) & (d > 0.42 * v.r['w0'])
        d = np.minimum.reduceat(lejos[i[:, 1], i[:, 0]], v.r['ini'])
        k = np.flatnonzero(k & (v.r['fase'] >= 2) & (d < 40 * U) & (c[:, 1] > 0.50 * H))
        c = c[k]
        x = np.abs(c[:, 0] / W - 0.588) / 0.125
        alto = np.clip((0.735 - c[:, 1] / H) / 0.165 + 0.55 * np.clip(x, 0, 1), 0, 1)
        borde = Acto(elige(v.r, k), np.minimum(2.20 + 4.2 * alto ** 0.85 + 0.06 * v.r['fase'][k], 5.75 + 0.06 * v.r['fase'][k]) + 0.02 * g.random(len(k)))
        # y el fondo del cuenco se termina de pintar antes de que el arroz lo tape
        cv_ = centros(v.r)
        alto = np.clip((0.735 - cv_[:, 1] / H) / 0.165 + 0.55 * np.clip(np.abs(cv_[:, 0] / W - 0.588) / 0.125, 0, 1), 0, 1)
        tapa = cv2.dilate(zona, np.ones((9, 9), np.uint8))[np.clip(cv_[:, 1].astype(int), 0, H - 1), np.clip(cv_[:, 0].astype(int), 0, W - 1)] > 0
        tv = np.where(tapa, 0.12 + (tv - 0.12) * (np.minimum(1.78 + 4.2 * alto ** 0.85, 2.9) - 0.12) / 2.78, tv)
        self.actos = [Acto(v.r, tv), Acto(ll.r, tl), borde]
        # los granos que caen: tantos como suenan
        d = np.interp(np.linspace(1.3, 7.0, 900), [1.3, 4.0, 6.8, 7.0], [5, 45, 170, 160]) * 1.6
        n = int(d.mean() * 5.7)
        self.t0 = np.interp((np.arange(n) + g.random(n)) / n, np.cumsum(d) / d.sum(), np.linspace(1.3, 7.0, 900))
        self.g = dict(x=self.BOCA[0] + g.normal(0, 9, n) - 4, vx=g.normal(-14, 16, n), a=g.uniform(0, np.pi, n), va=g.normal(0, 9, n), la=np.sign(g.normal(size=n)), r=g.uniform(0.25, 1.0, n), c=np.clip(c_(238, 206, 150) + g.normal(0, 16, (n, 1)), 0, 255))

    def encima(self, t):
        g, s = self.g, t - self.t0
        k = np.flatnonzero((s > 0) & (s < 1.1))
        if not len(k):
            return []
        s = s[k]
        nivel = 0.735 - 0.165 * np.clip((self.t0[k] - 1.75) / 4.2, 0, 1) ** 1.18                 # dónde está ahora la punta del montón
        y1 = nivel * H
        cae = 1500 * U
        tc = np.sqrt(2 * np.maximum(y1 - self.BOCA[1], 4) / cae)
        x = g['x'][k] + g['vx'][k] * np.minimum(s, tc)
        y = self.BOCA[1] + 0.5 * cae * np.minimum(s, tc) ** 2
        ro = np.maximum(s - tc, 0)                                                          # y rueda talud abajo
        dx = np.minimum(330 * U * ro, 0.10 * W * np.clip((self.t0[k] - 1.75) / 4.2, 0.12, 1) * g['r'][k])
        x, y = x + g['la'][k] * dx, y + dx * 0.62
        viva = (s < tc + 0.42)
        a = np.where(s < tc, np.pi / 2 + 0.25 * np.sin(g['a'][k]), g['la'][k] * 0.55 + 0.4 * np.sin(g['a'][k] + 14 * ro))
        L = np.where(s < tc, 5.0 + 0.010 * cae * s, 5.0) * U
        P = np.stack([x, y], -1)[:, None] + (np.linspace(-1, 1, 3)[None, :, None] * np.stack([np.cos(a), np.sin(a)], -1)[:, None]) * L[:, None, None]
        return [haz(P[viva], 3.6 * U, g['c'][k][viva], sem=k[viva] * 31 + 7, seco=0.0)]


# ================================================================== 2 · la montaña
class Montana(Escena):
    ant = 1.0

    def prepara(self):
        e = self.est
        A = e.limpio()
        L = Lamina('montana', hace('montana'), lambda: e.C)
        e.acabado(L.ac)
        g = rng(2)
        cumbre_v = 0.33
        # primero crece el montón, desde la base; el cielo se enciende detrás cuando la cima ya está
        c = centros(L.r)
        monte = L.reg[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)] != 0
        t1 = frente(L.r, lambda u, v: -0.42 + 1.30 * (1 - v) / (1 - cumbre_v) + 0.35 * np.abs(u - 0.48), cola=1.4)
        t2 = frente(L.r, lambda u, v: 0.70 + 0.9 * np.abs(u - 0.45) + 0.55 * (0.45 - v) / 0.45, cola=1.0)
        tau = np.where(monte, t1, t2)
        self.actos = [Acto(L.r, tau)]
        self.actos.append(brisa(L, L.reg == 0, 2.6, 6.8, (30, -5), 1500, seed=2))
        n = L.n1
        b, m = c[:n], monte[:n]
        # cada trazo de la montaña fue un grano del montón, en el sitio que le tocaba
        pa = np.where(m[:, None], np.c_[(0.588 + (b[:, 0] / W - 0.46) * 0.25) * W, (0.580 + (b[:, 1] / H - cumbre_v) / (1 - cumbre_v) * 0.125) * H], b + np.c_[g.normal(-260, 90, n), g.normal(30, 40, n)])
        P, w, col = arranca(A, n, pos=np.clip(pa, 1, (W - 2, H - 2)), ancho=5.0, largo=13, seed=3)
        w = np.where(m, w, w * 2.2)
        sube = np.where(m, 150 * U, 0)

        def ruta(k, q, a, b):
            c = a + (b - a) * q[:, None]
            c[:, 1] -= sube[k] * np.sin(np.pi * q) ** 1.2                    # el montón se hincha hacia arriba antes de asentarse
            return c
        self.primera(L, tau, np.where(m, 0.95, 0.5), (P, w, col), ruta, ease=lambda q: vaiven(q, 2.2), estela=0.7)
        # una pluma de nieve en la cima, para que respire
        self.vuelos.append(Viento(260, lambda g, n: np.c_[g.normal(0.425, 0.010, n) * W, g.normal(0.335, 0.012, n) * H], lambda g, n, p: np.c_[g.uniform(90, 260, n), g.uniform(-46, 14, n)], (0.7, 1.7), 3.2, (246, 214, 186), 2.2, 6.6, 5))


# ================================================================== 3 · los ríos y el arrozal
class Rios(Escena):
    ant = 0.35
    CAUCES = [[(.285, .50), (.25, .62), (.29, .74), (.17, .86), (.13, 1.06)], [(.425, .38), (.40, .55), (.45, .70), (.37, .84), (.40, 1.06)],
              [(.645, .37), (.60, .52), (.66, .68), (.60, .82), (.66, 1.06)], [(.80, .50), (.84, .64), (.79, .76), (.88, .88), (.90, 1.06)]]

    def prepara(self):
        e, g = self.est, rng(6)
        A = e.limpio()
        rios = []
        boca = np.array([.13, .40, .66, .90])

        def campo(u, v):
            """cada río inunda su franja: el agua entra por abajo y el cuadro sube con ella"""
            v = np.clip(v, 0, 1)
            x = u + 0.030 * np.sin(7.0 * v + 9 * u) + 0.012 * np.sin(23 * v + 2)
            d = np.abs(np.asarray(u)[:, None] - boca).min(1)
            return np.interp(x, [-.05, .13, .40, .66, .90, 1.05], [-.15, 0, 1.2, 2.4, 3.55, 3.75]) + 0.50 + 1.05 * (1 - v) ** 0.9 + 0.9 * d
        self.campo = campo
        for k, q in enumerate(self.CAUCES):
            L = curva(q, 240)
            d = np.gradient(L, axis=0)
            nor = np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1, keepdims=True)
            n = 420
            s = np.sort(g.random(n) ** 0.85) * 0.94
            la = np.clip(g.normal(0, 0.45, n), -1, 1)
            an = (8 + 44 * s ** 1.3) * U * (1 + 0.25 * np.sin(9 * s + k))
            i = (np.clip(s[:, None] + np.linspace(0, 0.055, 7)[None], 0, 1) * 239).astype(int)
            P = L[i] + nor[i] * (la * an)[:, None, None]
            luz = g.random(n)
            col = np.where((luz > 0.35)[:, None], c_(214, 222, 238), c_(120, 146, 204)) + g.normal(0, 9, (n, 1))
            w, ta = (4.0 + 8.0 * s) * U * g.uniform(0.6, 1.3, n), 1.2 * k - 0.30 + 0.95 * s ** 0.8
            v = campo(P[:, 3, 0] / W, P[:, 3, 1] / H) > ta + 0.05                              # donde ya llegó el agua no se pinta cauce
            self.actos.append(Acto(haz(P[v], w[v], np.clip(col, 0, 255)[v], seco=0.45, sem=np.flatnonzero(v) * 53 + k), ta[v]))
            rios.append(L)
            self.vuelos.append(Corriente(L, nor, k, 1.2 * k - 0.30, campo))
        L = Lamina('arrozal', hace('arrozal'), self.con_todo(*self.actos))
        e.acabado(L.ac)
        tau = frente(L.r, campo, off={1: 0.0, 2: .26, 3: .46, 4: .66, 5: .86, 6: 1.0, 7: 1.15}, cola=0.7)
        tau = np.minimum(tau, 6.55 - 0.3 * g.random(len(tau)))
        self.actos.append(Acto(L.r, tau))
        self.actos.append(brisa(L, L.I == 7, 4.6, 6.6, (16, 0), 1300, seed=3))
        self.actos.append(brisa(L, L.reg == 0, 4.4, 6.6, (26, -3), 900, seed=4))
        n = L.n1
        b = centros(L.r)[:n]
        k = np.abs(b[:, :1] / W - boca).argmin(1)
        pa = np.array([rios[i][int(j)] for i, j in zip(k, 150 + 70 * g.random(n))])
        P, w, col = arranca(A, n, pos=np.clip(pa, 1, (W - 2, H - 2)), ancho=7, largo=60, seed=8)
        col = np.where((g.random(n) > 0.4)[:, None], c_(206, 216, 234), c_(124, 150, 204)).astype(F32)

        def ruta(k, q, a, b):
            # baja por el cauce, se remansa y se extiende
            f = c_(0, 1)[None] * (H * 0.98 - a[:, 1])[:, None] * np.sin(np.pi * np.minimum(q * 1.15, 1))[:, None] * 0.55
            return a + (b - a) * smooth(0.12, 1, q)[:, None] + f
        self.primera(L, tau, 0.85, (P, w, col), ruta, ease=lambda q: vaiven(q, 2.0), estela=0.9, color=(0.45, 0.98))
        # el agua sigue moviéndose
        self.vuelos.append(Viento(150, lambda g, n: np.c_[g.uniform(0.0, 1.0, n) * W, g.uniform(0.80, 0.985, n) * H], lambda g, n, p: np.c_[g.uniform(20, 60, n), 0 * p[:, 0]], (0.9, 1.8), 2.0, (176, 184, 206), 4.6, 7.4, 9, largo=0.45, turb=3))


class Corriente:
    """nieve fundida que corre por un cauce mientras se pinta"""

    def __init__(self, L, nor, k, t0, campo, n=130):
        g = rng(70 + k)
        self.L, self.nor, self.t0, self.campo = L, nor, t0, campo
        self.s, self.v, self.la = g.uniform(-1.6, 0.2, n), g.uniform(0.55, 0.95, n), np.clip(g.normal(0, .5, n), -1, 1)
        self.w, self.c = g.uniform(2.0, 5.5, n) * U, np.clip(c_(238, 240, 244) + g.normal(0, 8, (n, 1)), 0, 255)

    def en(self, t):
        s = self.s + self.v * (t - self.t0)
        tope = 1.0 - (t - self.t0 - 0.85) / 1.0                     # el cuadro nuevo sube y se lo va comiendo
        k = np.flatnonzero((s > 0) & (s < min(0.93, tope)) & (s < (t - self.t0) * 1.1))
        if not len(k):
            return None
        i = np.clip(((s[k, None] + np.linspace(0, 0.05, 6)[None]) * 239).astype(int), 0, 239)
        m = self.L[i[:, 3]]
        v = self.campo(m[:, 0] / W, m[:, 1] / H) > t - 0.30
        k, i = k[v], i[v]
        if not len(k):
            return None
        an = (8 + 44 * np.clip(s[k], 0, 1) ** 1.3) * U
        return haz(self.L[i] + self.nor[i] * (self.la[k] * an)[:, None, None], self.w[k], self.c[k], sem=k * 11 + 3, seco=0.3)


# ================================================================== 4 · Shiva
class Shiva(Escena):
    ant = 0.85
    CUENCO = np.array((0.505 * W, 0.845 * H))

    def prepara(self):
        e, g = self.est, rng(9)
        A = e.limpio()
        L = Lamina('shiva', hace('shiva'), lambda: e.C)
        e.acabado(L.ac)
        ce = self.CUENCO
        rad = lambda u, v: np.hypot((u * W - ce[0]) / W * 1.15, (v * H - ce[1]) / H * 0.75)
        tau = frente(L.r, lambda u, v: -0.10 + 1.45 * np.clip(1 - rad(u, v) / 0.80, 0, 1), cola=1.2)
        self.actos = [Acto(L.r, tau)]
        cielo = (L.I == 0) & (np.indices((H, W))[0] < 0.60 * H)
        self.actos += [brisa(L, cielo, 2.0, 6.7, (44, -7), 2000, seed=5), brisa(L, np.isin(L.I, (2, 3)), 2.4, 6.7, (0, 0), 520, (4, 5, 6, 7), 2.2, seed=6)]
        n = L.n1
        b = centros(L.r)[:n]
        d = b - ce
        r, a = np.hypot(d[:, 0], d[:, 1] * 1.5), np.arctan2(d[:, 1] * 1.5, d[:, 0])
        gi = 1.9 + 0.9 * np.exp(-r / (0.35 * W))                              # cuánto ha girado cada trazo cuando llega
        ra = r * 1.18 + 60 * U
        pa = ce + np.c_[ra * np.cos(a - gi), ra * np.sin(a - gi) / 1.5]
        dentro = (pa[:, 0] > 2) & (pa[:, 0] < W - 2) & (pa[:, 1] > 2) & (pa[:, 1] < H - 2)
        P, w, col = arranca(A, n, pos=np.clip(pa, 2, (W - 3, H - 3)), ancho=15, largo=80, seed=5)
        # los que nacen fuera del cuadro también son verdes: vienen de los bancales
        z = arranca(A, n, pos=np.c_[g.uniform(0, W - 1, n), g.uniform(0.40, 0.80, n) * H], seed=6)[2]
        col = np.where(dentro[:, None], col, z)

        def ruta(k, q, a_, b_):
            x = a[k] - gi[k] * (1 - q)
            ry = (ra[k] + (r[k] - ra[k]) * q) * (1 - 0.30 * np.sin(np.pi * q))
            return ce + np.stack([ry * np.cos(x), ry * np.sin(x) / 1.5], -1)
        self.primera(L, tau, 1.05, (P, w, col), ruta, ease=lambda q: vaiven(q, 1.9), estela=0.7, color=(0.35, 0.95))
        self.vuelos.append(Viento(170, lambda g, n: np.c_[g.uniform(-0.25, 0.9, n) * W, (0.62 + 0.36 * g.random(n) ** 1.6) * H], lambda g, n, p: np.c_[(p[:, 1] / H - 0.5) * 900 * g.uniform(0.7, 1.2, n), g.uniform(-22, 4, n)], (0.8, 1.9), 2.6, (176, 136, 110), 1.6, 6.9, 12, largo=0.07, turb=10))


# ================================================================== 5 · los mapas
def linea(lonlats, m=61):
    """una línea a mano sobre el papel"""
    import mapa
    L = curva(mapa.lonlat(lonlats) / (W, H), m)
    s = np.linspace(0, 1, m)
    d = np.gradient(L, axis=0)
    nor = np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1, keepdims=True)
    return L + nor * ((ruido1d(s, 9, 4) - 0.5) * 16 * U)[:, None]


class Mapas(Escena):
    ant = 0.75
    ROJO = c_(168, 40, 44)

    def prepara(self):
        import mapa
        e, g = self.est, rng(12)
        A = e.limpio()
        L = Lamina('mapas', mapa.papel, lambda: e.C)
        e.acabado(L.ac)
        # el papel se desenrolla: la mano va de izquierda a derecha
        tau = frente(L.r, lambda u, v: -0.42 + 0.95 * u + 0.10 * np.sin(5 * v), off={1: 0, 2: .16, 3: .30, 4: .46, 5: .62}, cola=0.5)
        P, Q, w, c = mapa.curvas()
        self.P, self.Q, self.w, self.c = P, Q, w, c
        n = len(P)
        self.fija = 4.15
        self.actos = [Acto(L.r, tau), Acto(haz(P, w, c, seco=0.35), np.full(n, self.fija))]
        # las grietas del barro: trazos oscuros del suelo de Shiva
        l = blur(lum(A), 1.5)
        gr = (l < 62) & (np.indices(l.shape)[0] > 0.64 * H) & ((np.indices(l.shape)[1] < 0.40 * W) | (np.indices(l.shape)[1] > 0.80 * W))
        pos = arranca(A, n, gr, ancho=5, largo=60, seed=2)
        o = np.argsort(pos[0][:, 3, 0])                                        # se emparejan por columnas: nadie se cruza el cuadro entero
        o2 = np.argsort(Q[:, 3, 0])
        i = np.empty(n, int); i[o2] = o
        self.A = pos[0][i], pos[1][i], np.minimum(pos[2][i], 60)
        self.t0 = -0.60 + 0.55 * g.random(n)
        self.t1 = self.t0 + 0.95 + 0.25 * g.random(n)
        self.f = g.random(n) * 6.28
        self.mala, self.buena = linea(mapa.MALA), linea(mapa.BUENA)

    def encima(self, t):
        q = np.clip((t - self.t0) / (self.t1 - self.t0), 0, 1)
        r = []
        if t < self.fija:
            k = np.flatnonzero(t > self.t0)
            e = vaiven(q, 2.4)[k, None, None]
            m = pasa((t - 2.40 - 0.35 * self.P[k, 3, 0] / W) / 0.75, 0.12)[:, None, None]      # el mapa se corrige: todo da un paso a su sitio
            d = self.Q[k] + (self.P[k] - self.Q[k]) * m
            tr = 0.9 * U * np.sin(6 * t + self.f[k])[:, None, None] * (1 - m)
            x = self.A[0][k] + (d - self.A[0][k]) * e + tr
            x[..., 1] -= 90 * U * np.sin(np.pi * e[..., 0])
            r.append(haz(x, self.A[1][k] + (self.w[k] - self.A[1][k]) * e[:, 0, 0], self.A[2][k] + (self.c[k] - self.A[2][k]) * e[:, 0], sem=k * 17 + 1, seco=0.35))
        # la ruta equivocada avanza, duda, y se despega por donde acabó
        a, b = np.clip((t - 1.05) / 1.15, 0, 1), np.clip((t - 2.36) / 0.55, 0, 1)
        r.append(ruta_roja(self.mala, 0.0, float(vaiven(a, 1.6)) * (1 - float(entra(b, 1.6)))))
        r.append(ruta_roja(self.buena, 0.0, float(vaiven(np.clip((t - 2.85) / 1.15, 0, 1), 1.8))))
        if t > 3.95:                                                            # la cruz en la cima
            s = np.clip((t - 3.95) / 0.14, 0, 1), np.clip((t - 4.07) / 0.14, 0, 1)
            z = self.buena[-1]
            for k, (x, y) in zip(s, ((1, 1), (1, -1))):
                if k > 0:
                    v = np.linspace(-1, -1 + 2 * k, 4)[:, None] * (15 * x, 15 * y) * U
                    r.append(haz((z + v)[None], 7 * U, self.ROJO, seco=0.2, sem=[int(x * 5 + y)]))
        return r


def ruta_roja(L, a, b, w=7.5, c=(168, 40, 44)):
    """el tramo [a, b] de la línea, en trazos de pincel que se pisan"""
    if b - a < 0.01:
        return None
    n = max(1, int(np.ceil((b - a) * 11)))
    s = np.linspace(a, b, n + 1)
    k = np.linspace(0, 1, len(L))
    P = np.stack([np.stack([np.interp(np.linspace(max(a, x - 0.012), y, 7), k, L[:, i]) for i in (0, 1)], -1) for x, y in zip(s[:-1], s[1:])])
    return haz(P, w * U * (0.9 + 0.2 * np.sin(np.arange(n) * 2.1)), c, seco=0.30, sem=np.arange(n) * 71 + 9)


# ================================================================== 6 · la cumbre
class Cumbre(Escena):
    ant = 0.62

    def prepara(self):
        import mapa
        e, g = self.est, rng(14)
        L = Lamina('cumbre', hace('cumbre'), lambda: e.C)
        e.acabado(L.ac)
        self.roja = linea(mapa.BUENA)
        # el filo de la nieve
        ni = L.I == 6
        xs = np.arange(0, int(0.725 * W))
        ys = np.where(ni.any(0), ni.argmax(0), H)[xs].astype(F32)
        ys = blur(cv2.medianBlur(ys[None], 5), 7)[0]
        i = np.linspace(0, len(xs) - 1, 61).astype(int)
        self.filo = np.c_[xs[i], ys[i]].astype(float)
        c = centros(L.r)
        yf = np.interp(c[:, 0], xs, ys, right=H * 1.0)
        d = np.abs(c[:, 1] - yf) / H + 0.55 * np.maximum(c[:, 0] / W - 0.70, 0)
        tau = frente(L.r, lambda u, v: 0.36 + 1.05 * d ** 0.75, off={1: 0, 2: .28, 3: .50, 4: .78, 5: 1.05, 6: 1.3, 7: 1.55}, cola=1.3)
        self.actos = [Acto(L.r, tau)]
        self.actos += [brisa(L, (L.I == 0) & (L.reg == 0), 2.2, 7.1, (70, -16), 2100, seed=7), brisa(L, np.isin(L.I, (2, 3)), 2.6, 7.1, (0, 0), 520, (4, 5, 6, 7), 2.4, seed=8)]
        n = L.n1
        b = c[:n]
        x0 = np.clip(b[:, 0] + g.normal(0, 30, n), 0, 0.72 * W)
        pa = np.c_[x0, np.interp(x0, xs, ys)]
        m = 7
        t = np.linspace(-1, 1, m)[None, :, None] * np.c_[np.ones(n), np.gradient(ys)[np.clip(x0.astype(int), 0, len(xs) - 1)]][:, None] * 22 * U
        A = (pa[:, None] + t).astype(F32), np.full(n, 6 * U, F32), np.clip(c_(236, 206, 176) + g.normal(0, 14, (n, 1)), 0, 255).astype(F32)
        self.primera(L, tau, 0.42, A, lambda k, q, a, b: a + (b - a) * q[:, None], ease=lambda q: sale(q, 2.6), estela=1.0, color=(0.05, 0.7))
        # el viento no para: arranca nieve del filo
        f = lambda g, n: (lambda x: np.c_[x, np.interp(x, xs, ys) + g.normal(4, 7, n)])(g.uniform(0, 0.70 * W, n) ** 1.0)
        self.vuelos += [Viento(700, f, lambda g, n, p: np.c_[g.uniform(260, 620, n), g.uniform(-150, 20, n)], (0.5, 1.5), 3.4, (232, 234, 242), 0.9, 7.1, 15, largo=0.045, turb=22)]

    def encima(self, t):
        r = super().encima(t)
        q = float(vaiven(np.clip((t + 0.62) / 0.66, 0, 1), 2.6))
        if t < 1.1:
            L = self.roja + (self.filo - self.roja) * q                        # la ruta corregida era esto: la arista
            L[:, 1] -= 130 * U * np.sin(np.pi * q) * np.sin(np.pi * np.linspace(0, 1, 61))
            c = c_(168, 40, 44) + (c_(250, 232, 206) - c_(168, 40, 44)) * float(smooth(0.35, 1, q))
            r.insert(0, ruta_roja(L, 0, 1, 7.5 + 5 * q * float(smooth(1.1, 0.3, t)), c))
        return r


# ================================================================== 7 · los guantes
class Guantes(Escena):
    ant = 0.0
    CAIDA = 1.55

    def prepara(self):
        e, g = self.est, rng(16)
        A = e.limpio()

        def sin(ctx, T, reg, rumbo, pl, cam, ac, I):
            self.con = T, I
            m = cv2.dilate((I == 4).astype(np.uint8), np.ones((25, 25), np.uint8))
            y, x = np.nonzero(m)
            for k in (12, 24, 36, 48, 60, 72):                                        # y su sombra, que cae hacia la derecha
                m[np.clip(y + k // 6, 0, H - 1), np.clip(x + k, 0, W - 1)] = 1
            p = cv2.inpaint(cv2.resize(np.clip(T, 0, 255).astype(np.uint8), (W // 2, H // 2), interpolation=cv2.INTER_AREA), cv2.resize(m, (W // 2, H // 2), interpolation=cv2.INTER_NEAREST), 9, cv2.INPAINT_TELEA)
            p = cv2.resize(p, (W, H), interpolation=cv2.INTER_CUBIC).astype(F32) + ((ctx.fbm(40, 3) - 0.5) * 26)[..., None]
            T = np.where(blur(m.astype(F32), 3)[..., None] > 0.4, p, T)
            pl = np.where(pl == 7, 2, pl).astype(np.uint8)
            return T, reg, rumbo, pl, cam, ac, np.where(I == 4, 6, I)
        L = Lamina('guantes', hace('guantes'), lambda: lienzo(W, H), cambia=sin)
        G = Lamina('guantes_solos', hace('guantes'), lambda: lienzo(W, H), solo=lambda I: I == 4)
        e.acabado(L.ac)
        # la nieve de la cumbre no agarra: se despega y cae
        n = 3400
        o = barrido(30, seed=4)
        P, w, c = arranca(A, n, ancho=21, largo=110, seed=21)
        v = P[:, 3, 1] / H
        self.s0 = -0.02 + 0.95 * g.random(n) ** 1.3 * (0.45 + 0.55 * (1 - v)) + 0.0
        co = centros(dict(P=o[0].reshape(-1, 2), ini=np.arange(len(o[1])) * 5, cnt=np.full(len(o[1]), 5)))
        to = 0.02 + 0.80 * g.random(len(co)) ** 1.2 * (0.45 + 0.55 * (1 - co[:, 1] / H))
        self.actos = [Acto(haz(*o, seco=0.5), to)]
        # y el cuadro nuevo cae detrás: cada trazo baja y se clava
        x = self.track(np.linspace(0, 1, 40))
        def campo(u, v):
            d = np.min(np.hypot((np.asarray(u)[:, None] - x[None, :, 0] / W) * 1.6, np.asarray(v)[:, None] - x[None, :, 1] / H) + np.linspace(0, 0.35, 40), 1)
            return 0.62 + 0.95 * d
        self.vuelos.append(Desprende((P, w, c), self.s0, 0.95, lambda z, m: np.stack([-190 * z - 500 * z ** 2, 60 * z + 1500 * m * z ** 2.2], -1), tope=lambda u, v: campo(u, v) + 0.10, seed=31, espera=0.30))
        tau = frente(L.r, campo, cola=0.9)
        self.actos.append(Acto(L.r, tau))
        self.actos += [brisa(L, (L.I == 0) & (L.reg == 0), 2.4, 4.4, (-60, 14), 1800, seed=9), brisa(L, np.isin(L.I, (2, 3)), 2.6, 4.4, (0, 0), 600, (4, 5, 6, 7), 2.0, seed=10)]
        b = centros(L.r)[:L.n1]
        h = g.uniform(260, 620, L.n1) * U
        pa = b + np.c_[0.35 * h, -h]
        A2 = arranca(A, L.n1, pos=np.clip(pa, 1, (W - 2, H - 2)), ancho=13, largo=60, seed=22)
        A2 = (A2[0] + (pa - np.clip(pa, 1, (W - 2, H - 2)))[:, None]).astype(F32), A2[1], np.clip(L.r['c0'][:L.n1] * 0.9 + 14, 0, 255)
        self.primera(L, tau, 0.38, A2, lambda k, q, a, b: a + (b - a) * q[:, None], ease=lambda q: np.maximum(q, 0) ** 2.0, estela=1.1)
        # los dos guantes, cada uno con sus trazos
        r = G.r
        c = centros(r)
        self.g = []
        for a, b_, ce in ((0, 0.19 * W, (230, 826)), (0.19 * W, W, (521, 860))):
            q = (c[:, 0] >= a) & (c[:, 0] < b_) & (lum(r['c0']) < 118) & (r['c0'][:, 0] > r['c0'][:, 2] - 6)      # el pincel del borde recogió nieve: fuera
            k = elige(r, q)
            k['masc'][:] = 0
            self.g.append((k, np.array(ce, float)))
        self.fin = T['guantes'][1] - T['guantes'][0] - 0.36                       # aquí acaba su escena: los guantes se quedan en el lienzo
        for r in self.guantes(self.fin):
            self.actos.append(Acto(r, np.full(len(r['cnt']), self.fin)))
        self.vuelos.append(Viento(420, lambda g, n: np.c_[g.uniform(0.0, 1.0, n) * W, g.uniform(0.3, 1.0, n) * H], lambda g, n, p: np.c_[g.uniform(-420, -160, n), g.uniform(20, 130, n)], (0.6, 1.5), 2.8, (236, 236, 242), 1.2, 4.7, 23, largo=0.05, turb=14))

    @staticmethod
    def track(q):
        """del aire a la nieve: el primer guante cae, toca y se queda resbalando"""
        q = np.asarray(q, float)
        return np.c_[560 - 330 * q, -120 + 946 * q ** 1.9]

    def encima(self, t):
        return super().encima(t) + (self.guantes(t) if t < self.fin else [])

    def guantes(self, t):
        r = []
        for i, (g, ce) in enumerate(self.g):
            t0 = 0.05 + 0.24 * i
            q = np.clip((t - t0) / self.CAIDA, 0, 1)
            if q <= 0:
                continue
            ini = np.array(((640, -140), (880, -190))[i], float)
            fin = ce
            y = ini[1] + (fin[1] - ini[1]) * q ** 1.9
            x = ini[0] + (fin[0] - ini[0]) * q ** 1.05
            a = (5.6, -4.3)[i] * (1 - q) ** 1.2
            su = max(0.0, t - t0 - self.CAIDA)                                     # y luego sigue: resbala ladera abajo, cada vez más despacio
            de = np.array((-1.0, 0.33)) * (95, 70)[i] * U * (1 - np.exp(-su / 1.6))
            es = 1 + 0.35 * (1 - q)
            co, se = np.cos(a), np.sin(a)
            f = lambda p: ((p - ce) * es) @ np.array(((co, se), (-se, co))) + (x, y) + de
            k = mueve(g, f)
            if q >= 1:                                                             # la sombra que arrastra, y el surco que abre
                k0 = haz((np.array([(x, y + 26 * U)]) + de + np.linspace(0.0, 1.0, 7)[:, None] * (120 * U, 4 * U))[None], 20 * U, (112, 126, 178), seco=0.3, sem=[i * 9 + 4])
                r.append(k0)
            r.append(k)
        return r


def blanco():
    ctx = Ctx(W, H, 1951)
    u, v = ctx.uv()
    r = np.hypot((u - 0.505) * 1.5, v - 0.15)
    T_ = c_(238, 238, 236) + (c_(214, 220, 232) - c_(238, 238, 236)) * smooth(0.1, 1.1, r)[..., None] + ((ctx.fbm(4, 4) - 0.5) * 22)[..., None]
    th = np.arctan2(v - 0.15, (u - 0.505) * W / H).astype(F32)
    return ctx, T_, np.full((H, W), 1, np.uint8), th, np.zeros((H, W), np.uint8), {}, dict(k_tiza=0.0, k_hueco=0.10), np.zeros((H, W), int)


def desnudo():
    """el acabado del lienzo sin pintar: casi nada"""
    return Lamina('blanco', blanco, lambda: lienzo_doble()).ac


def lienzo_doble():
    return np.repeat(np.repeat(lienzo(W, H), SS, 0), SS, 1).astype(F32)


# ================================================================== 8 · la bajada
def quebrada(pts, seed, amp=16, m=7, por=10):
    """una línea rota, como rompe la nieve dura"""
    g = rng(seed)
    p = np.array(pts, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = int(d[-1] / por)
    t = np.linspace(0, d[-1], n)
    x = np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]
    q = np.sort(g.random(n // 3)) * n
    z = np.stack([np.interp(np.arange(n), q, g.normal(0, amp, len(q))) for _ in (0, 1)], -1)
    return x + z * U


class Bajada(Escena):
    ant = 0.35
    G, B, N = 2.25, 4.95, 6.95                                                       # la grieta, el blanco, la nada

    def prepara(self):
        e, g = self.est, rng(20)
        A = e.limpio()
        # ---- a) rompe por encima del hombre; las placas bajan enteras y al llegar son el alud
        f = tramos(quebrada([(1945, 215), (1800, 238), (1650, 300), (1500, 306), (1385, 362)], 3))
        n = len(f)
        for k, (w, c, d) in enumerate(((15, (44, 58, 118), 0), (8, (26, 36, 84), 3), (6, (250, 244, 232), -9))):
            self.actos.append(Acto(haz(f + (0, d * U), w * U, c, seco=0.35, sem=np.arange(n) * 7 + k), np.linspace(-0.33, -0.08, n) + 0.03 * k))
        L = Lamina('alud', hace('alud'), lambda: e.C)
        e.acabado(L.ac)
        ce = np.c_[g.uniform(-0.05, 1.05, 90) * W, g.uniform(-0.05, 1.05, 90) * H]
        s_ = lambda x, y: 0.72 * (1 - x / W) + 0.42 * y / H
        c = centros(L.r)
        j = np.concatenate([((c[i:i + 20000, None] - ce[None]) ** 2).sum(-1).argmin(1) for i in range(0, len(c), 20000)])
        sc = s_(ce[:, 0], ce[:, 1]) + g.normal(0, 0.03, len(ce))
        cielo = L.I[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)] == 0
        t1 = 0.16 + 0.80 * sc[j]
        tau = t1 + np.array([0, 0, .26, .42, .58, .72, .86, .95])[L.r['fase']] + g.normal(0, 0.018, len(c)) + 0.10 * g.random(len(c))
        self.actos.append(Acto(L.r, tau))
        n = L.n1
        b = c[:n]
        d = np.array((330, -205)) * U
        pa = np.clip(b + d, 1, (W - 2, H - 2))
        P, w, col = arranca(A, n, pos=pa, ancho=17, largo=60, seed=41)
        P = P + (b + d - pa)[:, None]
        cb = L.r['c0'][:n]
        col = np.where((lum(col) < 120)[:, None], cb, col)                                   # solo baja nieve
        self.primera(L, tau, 0.46, (P.astype(F32), w, col), lambda k, q, a, b: a + (b - a) * q[:, None], ease=lambda q: np.maximum(q, 0) ** 2.1, estela=0.25, alinea=0.0, color=(0.2, 1.0))
        self.vuelos.append(Viento(900, lambda g, n: np.c_[g.uniform(-0.05, 0.75, n) * W, (0.42 + g.normal(0, 0.10, n)) * H], lambda g, n, p: np.c_[g.uniform(-420, -90, n), g.uniform(-190, 60, n)], (0.5, 1.4), 6.5, (222, 228, 244), 0.5, 1.9, 24, largo=0.05, turb=40))
        alud = list(self.actos)

        # ---- b) y caen: las paredes suben a los lados y se cierran
        K = Lamina('grieta', hace('grieta'), self.con_todo(*alud))
        self.cortes.append((self.G - 0.02, K.ac))
        c = centros(K.r)
        q = np.abs(c[:, 0] / W - 0.515) / 0.515
        hom = (K.I[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)] > 0) & (K.I[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)] < 6)
        tau = frente(K.r, lambda u, v: self.G + 0.02 + 0.52 * np.maximum(1 - q, 0) ** 0.8 + 0.16 * (1 - v) + 0.10 * hom, off={1: 0, 2: .16, 3: .30, 4: .46, 5: .62, 6: .78, 7: .9}, cola=0.45)
        self.actos.append(Acto(K.r, tau))
        self.actos.append(brisa(K, (K.I == 0) | (K.I == 7), 3.5, 4.75, (0, 5), 1100, (3, 4, 5), 2.0, seed=11))
        n = K.n1
        b = c[:n]
        lado = np.sign(b[:, 0] - 0.515 * W)
        h = g.uniform(620, 1150, n) * U
        A2 = arranca(A, n, pos=np.clip(b, 1, (W - 2, H - 2)), ancho=16, largo=80, seed=42)
        pa = b + np.c_[lado * 200 * U, h]
        A2 = (A2[0] + (pa - b)[:, None]).astype(F32), A2[1], np.clip(c_(150, 166, 214) + g.normal(0, 22, (n, 1)), 0, 255).astype(F32)
        self.primera(K, tau, 0.34, A2, lambda k, q, a, b: np.stack([a[:, 0] + (b[:, 0] - a[:, 0]) * q ** 2, a[:, 1] + (b[:, 1] - a[:, 1]) * q], -1), ease=lambda q: sale(q, 2.0), estela=1.2, color=(0.0, 0.6))
        # polvo de nieve que entra por la rendija
        self.vuelos.append(Viento(150, lambda g, n: np.c_[g.normal(0.505, 0.02, n) * W, g.uniform(-0.05, 0.3, n) * H], lambda g, n, p: np.c_[g.normal(0, 26, n), g.uniform(50, 130, n)], (1.2, 2.4), 2.4, (214, 226, 240), 2.5, 4.2, 26, largo=0.03, turb=20))

        # ---- c) el blanco sale de la rendija y se lo come todo
        Z = Lamina('blanco', blanco, self.con_todo(*self.actos))
        self.cortes.append((self.B - 0.30, Z.ac))
        radio = lambda u, v: np.hypot((u - 0.505) * 1.5, np.maximum(np.abs(v - 0.12) - 0.10, 0) * 1.0)
        tau = frente(Z.r, lambda u, v: self.B - 0.22 + 0.62 * np.clip(radio(u, v), 0, 1.2) ** 0.7, off={1: 0, 2: .14, 3: .26, 4: .36, 5: .46}, cola=0.25)
        self.actos.append(Acto(Z.r, tau))
        n = Z.n1
        b = centros(Z.r)[:n]
        pa = np.c_[(0.505 + g.normal(0, 0.012, n)) * W, g.uniform(-0.02, 0.22, n) * H]
        A3 = arranca(A, n, pos=np.clip(pa, 1, (W - 2, H - 2)), ancho=9, largo=60, seed=43)
        self.primera(Z, tau, 0.32, (A3[0], A3[1], np.clip(c_(246, 246, 242) + g.normal(0, 5, (n, 1)), 0, 255).astype(F32)), lambda k, q, a, b: a + (b - a) * q[:, None], ease=lambda q: sale(q, 1.8), estela=0.9, color=(0, 0.5))

        # ---- d) la luz se retira y no queda nada: el lienzo sin pintar
        P, w, c = barrido(34, seed=44)
        m = P[:, 2] / (W, H)
        ti = g.random(len(w)) ** 1.1 * (0.55 + 0.45 * np.abs(m[:, 0] - 0.5) * 2)
        ti = self.N - 0.05 + 0.80 * ti ** 0.42                                               # empieza por cuatro claros y se precipita
        self.actos.append(Acto(haz(P, w, c, seco=0.45), ti))
        n = 2600
        P = np.c_[g.uniform(0, W, n), g.uniform(0, H, n)]
        an = g.normal(-0.30, 0.16, n)
        P = P[:, None] + np.linspace(-1, 1, 5)[None, :, None] * np.stack([np.cos(an), np.sin(an)], -1)[:, None] * g.uniform(24, 46, n)[:, None, None] * U
        q = np.abs(P[:, 2, 0] / W - 0.5) * 2
        s0 = self.N - 0.02 + 0.85 * g.random(n) * (0.55 + 0.45 * q)
        self.vuelos.append(Desprende((P.astype(F32), np.full(n, 20 * U, F32), np.clip(c_(228, 230, 234) + g.normal(0, 9, (n, 1)), 0, 255).astype(F32)), s0, 1.25, lambda z, m: np.stack([-24 * z, 26 * z + 95 * m * z ** 2], -1), giro=0.3, estira=-0.72, fin=0.02, color=(120, 134, 172), seed=45, espera=1.0))


# ================================================================== 9 · la cara sur
class Sur(Escena):
    ant = 0.15
    X = 0.552

    @classmethod
    def cuerda(cls, m=61):
        s = np.linspace(0, 1, m)
        return np.c_[cls.X * W + (7 * np.sin(5.1 * s + 0.6) + 4 * np.sin(13 * s)) * U, 1100 - 1125 * s]

    def prepara(self):
        e, g = self.est, rng(30)
        L = Lamina('sur', hace('sur'), lambda: e.C)
        e.acabado(L.ac)
        c = centros(L.r)
        fr = lambda u, v: 0.10 + 1.02 * (1 - v) + 0.10 * np.sin(9 * u) * (1 - v) + 0.20 * np.abs(u - 0.5)
        tau = frente(L.r, fr, off={1: 0, 2: .22, 3: .40, 4: .60, 5: .82, 6: 1.0, 7: 1.2}, cola=0.9)
        self.actos.append(Acto(L.r, tau))
        self.actos.append(brisa(L, L.reg == 0, 2.2, 3.98, (34, -8), 1300, seed=12))
        n = L.n1
        b = c[:n]
        h = g.uniform(520, 1000, n) * U
        pa = b + np.c_[g.normal(0, 16, n), h]
        s = np.linspace(-1, 1, 7)[None, :, None] * np.array((0.0, 1.0)) * 46 * U
        cb = L.r['c0'][:n]
        A = (pa[:, None] + s).astype(F32), np.full(n, 11 * U, F32), np.clip(cb * 0.75 + c_(46, 48, 58), 0, 255)
        self.primera(L, tau, 0.62, A, lambda k, q, a, b: a + (b - a) * q[:, None], ease=lambda q: vaiven(q, 2.4), estela=1.3, color=(0.2, 0.9))
        # nieve suelta que arrastra el viento cara arriba
        self.vuelos.append(Viento(420, lambda g, n: np.c_[g.uniform(0.05, 1.0, n) * W, g.uniform(0.25, 1.0, n) * H], lambda g, n, p: np.c_[g.normal(10, 26, n), g.uniform(-330, -120, n)], (0.6, 1.5), 2.6, (240, 236, 226), 0.9, 4.8, 33, largo=0.06, turb=12))

    def encima(self, t):
        r = super().encima(t)
        q = float(vaiven(np.clip((t - 2.70) / 1.15, 0, 1), 1.8))                             # una cuerda fija, de abajo arriba, largo a largo
        r.append(soga(self.cuerda(), 0, q))
        return r


def soga(L, a, b, w=6.0, c=(214, 186, 132)):
    """una cuerda: el cuerpo, su sombra y la torsión"""
    if b - a < 0.01:
        return None
    n = max(1, int(np.ceil((b - a) * 22)))
    s = np.linspace(a, b, n + 1)
    k = np.linspace(0, 1, len(L))
    P = np.stack([np.stack([np.interp(np.linspace(max(a, x - 0.006), y, 7), k, L[:, i]) for i in (0, 1)], -1) for x, y in zip(s[:-1], s[1:])])
    P = np.concatenate([P + (2.4 * U, 2.0 * U), P, P - (0.9 * U, 1.0 * U)])
    ww = np.repeat([w, w, w * 0.34], n) * U
    cc = np.repeat([(40, 38, 58), c, (250, 232, 196)], n, 0)
    return haz(P, ww, cc, seco=0.25, sem=np.arange(3 * n) * 31 + 5)


# ================================================================== 10 · las mujeres
class Mujeres(Escena):
    ant = 0.80
    VAN = ((11, 4.75), (13, 5.12))
    QUEDA = 1.90

    def prepara(self):
        e, g = self.est, rng(40)
        A = e.limpio()
        _, T1, _, _, _, _, _, I1 = HACE['mujeres'](W, H)
        g_ = lienzo(W, H)
        hue = {i: I1 == i for i, _ in self.VAN}

        pinzas = cv2.morphologyEx((I1 == 9).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 4), np.uint8)) > 0
        cuerda = (cv2.dilate((I1 == 9).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & np.isin(I1, (0, 9)) & ~pinzas

        def sin_cuerda(ctx, T, reg, ru, pl, cam, ac, I):                                    # el cuadro no pinta cuerda: es la misma que venía girando
            T = np.clip(T, 0, 255).astype(np.uint8)
            T = cv2.inpaint(T, cuerda.astype(np.uint8), 5, cv2.INPAINT_TELEA).astype(F32)
            I, reg, pl, ru = I.copy(), reg.copy(), pl.copy(), ru.copy()
            I[cuerda], reg[cuerda], pl[cuerda], ru[cuerda] = 0, 0, 0, np.nan
            return T, reg, ru, pl, cam, {k: (np.where(cuerda, 0, v) if isinstance(v, np.ndarray) and v.shape == (H, W) else v) for k, v in ac.items()}, I
        L = Lamina('mujeres', hace('mujeres', quitan=True), lambda: e.C, cambia=sin_cuerda)
        e.acabado(L.ac)
        self.cordel = self.linea_cordel(I1)
        libre = np.ones((H, W), np.uint8)
        cv2.polylines(libre, [np.round(self.cordel).astype(np.int32)], False, 0, 21)
        # la cuerda gira; por donde pasa, lo vertical se vuelve horizontal
        px = Sur.X * W
        py = np.interp(px, self.cordel[:, 0], self.cordel[:, 1])
        c = centros(L.r)
        an = np.arctan2(c[:, 0] - px, -(c[:, 1] - py))                                     # 0 = arriba; crece hacia la derecha
        an = np.mod(-an, np.pi)                                                            # la cuerda gira hacia la izquierda: 0 … π/2 la barre
        q = an / (np.pi / 2)
        gi = np.interp(np.clip(q, 0, 1), vaiven(np.linspace(0, 1, 80), 2.2), np.linspace(0, 1, 80))
        base = np.where(q <= 1, -0.70 + 0.80 * gi, 0.12 + 0.42 * (2 - q))
        I = L.I[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)]
        prend = np.isin(I, (10, 12, 14))
        ellas = (I > 0) & (I < 9)
        base = np.where(prend, 0.10 + 0.55 * c[:, 0] / W, base)
        base = np.where(ellas, 0.35 + 0.75 * (1 - c[:, 1] / H) + 0.45 * (c[:, 0] / W - 0.6), base)
        cerca = lambda q: cv2.dilate(np.isin(L.I, q).astype(np.uint8), np.ones((71, 71), np.uint8))[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)] > 0
        fino = (I == 0) & (L.r['fase'] >= 2)                                               # el cielo que recorta una silueta va detrás de ella, como en el cuadro
        base = np.where(fino & cerca((10, 12, 14)), np.maximum(base, 0.14 + 0.55 * c[:, 0] / W), base)
        base = np.where(fino & cerca(tuple(range(1, 9))), np.maximum(base, 0.39 + 0.75 * (1 - c[:, 1] / H) + 0.45 * (c[:, 0] / W - 0.6)), base)
        off = np.array([0, 0, .20, .36, .54, .74, .95, 1.1])[L.r['fase']]
        tau = base + off + g.normal(0, 0.025, len(c)) + 0.12 * g.random(len(c)) + 0.55 * (L.r['fase'] >= 4) * g.random(len(c)) ** 1.6
        self.actos.append(Acto(L.r, tau))
        self.actos.append(Acto(soga(self.cordel, 0, 1, 4.6), np.full(3 * 22, self.QUEDA)))    # y ahí se queda
        k = elige(L.r, (cv2.dilate(pinzas.astype(np.uint8), np.ones((3, 3), np.uint8))[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)] > 0) & (L.r['fase'] >= 4))
        self.actos.append(Acto(k, self.QUEDA + 0.02 + 0.25 * np.linspace(0, 1, len(k['cnt']))))  # las pinzas, por encima
        self.actos += [brisa(L, (L.I == 0) & (libre > 0), 2.4, 6.6, (52, -6), 2200, seed=13), brisa(L, L.I == 2, 2.6, 6.6, (0, 0), 620, (4, 5, 6, 7), 1.8, seed=14)]
        n = L.n1
        b = c[:n]
        P, w, col = arranca(A, n, pos=np.clip(b, 1, (W - 2, H - 2)), ancho=13, largo=70, seed=51)
        an = g.normal(np.pi / 2, 0.10, n)                                                  # todavía apuntan arriba
        P = b[:, None] + np.linspace(-1, 1, 7)[None, :, None] * np.stack([np.cos(an), np.sin(an)], -1)[:, None] * 36 * U
        self.primera(L, tau, 0.30, (P.astype(F32), w, col), lambda k, q, a, b: a + (b - a) * q[:, None], ease=lambda q: vaiven(q, 1.8), estela=0.0, alinea=0.0, color=(0.1, 1.0))
        # las dos camisetas que se van, con sus propios trazos
        S = Lamina('mujeres_dos', hace('mujeres'), lambda: np.repeat(np.repeat(np.where(np.isin(I1, (11, 13))[..., None], g_, np.clip(T1, 0, 255)), SS, 0), SS, 1).astype(F32), solo=lambda I: np.isin(I, (11, 13)))
        cs = centros(S.r)
        self.c = []
        for i, sale_ in self.VAN:
            y, x = np.nonzero(hue[i])
            x0, x1, y0, y1 = x.min(), x.max(), y.min(), y.max()
            k = elige(S.r, (cs[:, 0] > x0 - 12) & (cs[:, 0] < x1 + 12) & (cs[:, 1] > y0 - 12))
            k['masc'][:] = 0
            ta = 0.10 + 0.55 * x.mean() / W + np.linspace(0, 0.75, len(k['cnt']))
            self.c.append((k, ta, sale_, (x0, x1, y0, y1)))
        # empieza a nevar
        self.vuelos.append(Viento(520, lambda g, n: np.c_[g.uniform(-0.2, 1.05, n) * W, g.uniform(-0.1, 0.8, n) * H], lambda g, n, p: np.c_[g.uniform(90, 330, n), g.uniform(70, 190, n)], (0.8, 1.9), 3.4, (238, 238, 240), 4.6, 6.9, 52, largo=0.022, turb=22))

    @staticmethod
    def linea_cordel(I):
        m = cv2.morphologyEx((I == 9).astype(np.uint8), cv2.MORPH_OPEN, np.ones((1, 5), np.uint8))
        x = np.arange(0, W, 6)
        y = np.array([np.median(np.nonzero(m[:int(0.25 * H), i])[0]) if m[:int(0.25 * H), i].any() else np.nan for i in x])
        k = ~np.isnan(y)
        p = np.polyfit(x[k], y[k], 3)
        q = np.abs(np.polyval(p, x) - y) < 8
        p = np.polyfit(x[k & q], y[k & q], 5)
        s = np.linspace(-20, W + 20, 61)
        return np.c_[s, np.polyval(p, s)]

    def encima(self, t):
        r = super().encima(t)
        if t < self.QUEDA:
            q = float(vaiven(np.clip((t + 0.74) / 0.80, 0, 1), 2.2))
            a, b = Sur.cuerda()[::-1], self.cordel                                          # arriba → izquierda, abajo → derecha
            px = np.array((Sur.X * W, np.interp(Sur.X * W, b[:, 0], b[:, 1])))
            i = np.interp(np.linspace(0, 1, 61), [0, 0.5, 1], [0, np.argmin(np.abs(a[:, 1] - px[1])), 60])
            a = np.c_[np.interp(i, np.arange(61), a[:, 0]), np.interp(i, np.arange(61), a[:, 1])]
            i = np.interp(np.linspace(0, 1, 61), [0, 0.5, 1], [0, np.argmin(np.abs(b[:, 0] - px[0])), 60])
            b = np.c_[np.interp(i, np.arange(61), b[:, 0]), np.interp(i, np.arange(61), b[:, 1])]
            ra, rb = np.hypot(*(a - px).T), np.hypot(*(b - px).T)
            si = np.where(np.arange(61) < 30.5, 1, -1)
            ta, tb = np.arctan2(*(((a - px) * si[:, None])[:, ::-1].T)), np.arctan2(*(((b - px) * si[:, None])[:, ::-1].T))
            tb = ta + np.mod(tb - ta + np.pi, 2 * np.pi) - np.pi
            th, ra = ta + (tb - ta) * q, (ra + (rb - ra) * q) * (1 + 0.55 * np.sin(np.pi * q))
            y = np.c_[np.cos(th), np.sin(th)] * (ra * si)[:, None]
            la = np.linspace(-1, 1, 61)
            y = y + np.c_[0 * la, 90 * U * np.sin(np.pi * q) * (la ** 2)]                    # el látigo: las puntas llegan tarde
            r.append(soga(px + y, 0, 1, 6.0 - 1.4 * q))
        for k, ta, ts, (x0, x1, y0, y1) in self.c:
            n = int(np.searchsorted(ta, t))
            if n and t < ts + 1.9:
                r.append(hasta(mueve(k, lambda p: self.vuela(p, t - ts, x0, x1, y0, y1)) if t > ts - 0.9 else k, n))
        return r

    @staticmethod
    def vuela(p, s, x0, x1, y0, y1):
        """el viento la hincha, suelta una pinza, luego la otra, y se la lleva"""
        an, al = x1 - x0, y1 - y0
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        u, v = (p[:, 0] - x0) / an, (p[:, 1] - y0) / al
        inf = float(smooth(-0.9, 0.0, s))
        x, y = p[:, 0].copy(), p[:, 1].copy()
        # colgada: ondea desde la cuerda hacia abajo
        w = v * inf
        x += an * w * (0.30 * inf + 0.07 * np.sin(9 * s - 3.0 * v + 1.0))
        y += -al * w * 0.05 * np.sin(11 * s - 4 * v + 2 * u)
        if s > 0:
            suelta = float(smooth(0, 0.45, s))
            a = -0.95 * suelta * (1 - 0.35 * float(smooth(0.5, 1.4, s))) + 0.18 * np.sin(6.0 * s) * suelta
            pl = 1 - 0.42 * suelta * (0.5 + 0.5 * np.sin(8.5 * s + 0.6))                       # gira sobre sí: se ve más estrecha
            dx, dy = x - x0 - an * 0.86, y - y0                                               # pivota en la pinza que aguanta
            dx = dx * pl + an * 0.10 * suelta * np.sin(7 * v + 10 * s)
            dy = dy + al * 0.09 * suelta * np.sin(6 * u + 12 * s)
            c_a, s_a = np.cos(a), np.sin(a)
            x, y = x0 + an * 0.86 + dx * c_a - dy * s_a, y0 + dx * s_a + dy * c_a
            z = max(0.0, s - 0.34)                                                            # y se suelta del todo
            x += (260 * z + 1250 * z ** 2.1) * U
            y += (-150 * z - 160 * z ** 2 + 60 * np.sin(5 * z)) * U
        return np.stack([x, y], -1)


# ================================================================== 11 · la invernal
class Invierno(Escena):
    ant = 0.55

    def prepara(self):
        e, g = self.est, rng(60)
        L = Lamina('invierno', hace('invierno'), lambda: e.C)
        A = e.limpio()
        e.acabado(L.ac)
        tau = frente(L.r, lambda u, v: -0.24 + 0.72 * u + 0.09 * np.sin(11 * v + 2) + 0.05 * np.sin(29 * v), off={1: 0, 2: .14, 3: .26, 4: .40, 5: .56, 6: .70, 7: .8}, cola=0.6)
        self.actos.append(Acto(L.r, tau))
        self.actos.append(brisa(L, L.reg == 0, 1.2, 1.94, (120, 2), 2600, seed=15))
        n = L.n1
        b = centros(L.r)[:n]
        h = g.uniform(500, 900, n) * U
        pa = b - np.c_[h, 0.10 * h * np.sin(b[:, 1] / H * 14)]
        s = np.linspace(-1, 1, 7)[None, :, None] * np.array((1.0, 0.04)) * 60 * U
        z = arranca(A, n, pos=np.clip(b, 1, (W - 2, H - 2)), seed=61)[2]
        self.primera(L, tau, 0.36, ((pa[:, None] + s).astype(F32), np.full(n, 10 * U, F32), np.clip(z * 0.6 + 86, 0, 255)), lambda k, q, a, b: a + (b - a) * q[:, None], ease=lambda q: sale(q, 1.7), estela=1.4, color=(0.1, 0.8))
        self.vuelos.append(Viento(1500, lambda g, n: np.c_[g.uniform(-0.5, 0.95, n) * W, g.uniform(0.05, 1.0, n) * H], lambda g, n, p: np.c_[g.uniform(700, 1500, n), g.uniform(-40, 120, n)], (0.4, 1.0), 2.7, (220, 226, 238), -0.5, 2.0, 62, largo=0.028, turb=16))


# ================================================================== 12 · la cifra
def cuenco_de_granos(n=559, cx=1300, y0=262, y1=846, ax=500):
    """dónde se queda cada grano: juntos dibujan un cuenco. Los primeros, en el fondo"""
    g = rng(559)
    dentro = lambda x, y: np.where(y < y1 - 40, np.abs(x - cx) < ax * np.clip(1 - ((y - y0) / (y1 - 40 - y0 + 26)) ** 2.5, 0, 1) ** 0.5, np.abs(x - cx) < 0.27 * ax) & (y > y0) & (y < y1)

    def malla(s):
        gx, gy = np.meshgrid(np.arange(-30, 31), np.arange(0, 60))
        x, y = cx + (gx + 0.5 * (gy % 2)) * s, y1 - 8 - gy * s * 0.866
        q = dentro(x, y)
        return np.c_[x[q], y[q]]
    a, b = 10.0, 60.0
    for _ in range(40):
        m = (a + b) / 2
        a, b = (m, b) if len(malla(m)) >= n else (a, m)
    p = malla(a)
    p = p[np.argsort(-p[:, 1] + g.normal(0, 3, len(p)))][:n]                                 # si sobra alguno, falta arriba
    o = np.argsort(-p[:, 1] + g.normal(0, 22, n))
    return p[o] + g.normal(0, 2.2, (n, 2)), g.uniform(-1.2, 1.2, n), g.uniform(0.85, 1.2, n), np.clip(c_(240, 212, 158) + g.normal(0, 13, (n, 1)), 0, 255)


def grano(p, a, tam, col, w=8.4, L=10.0, sem=None):
    P = np.asarray(p, F32)[:, None] + np.linspace(-1, 1, 5)[None, :, None] * np.stack([np.cos(a), np.sin(a)], -1)[:, None] * (L * U * np.asarray(tam))[:, None, None]
    return haz(P, w * U * np.asarray(tam), col, seco=0.0, sem=sem)


class Cifra(Escena):
    ant = 0.45
    APAGADO = c_(74, 82, 116)

    def prepara(self):
        e, g = self.est, rng(70)
        A = e.limpio()
        n = 3000
        P, w, c = arranca(A, n, ancho=17, largo=66, seed=71)
        v = P[:, 3, 1] / H
        s0 = -0.44 + 0.85 * g.random(n) ** 1.2 * (0.4 + 0.6 * v)
        self.vuelos.append(Desprende((P, w, c), s0, 1.5, lambda z, m: np.stack([60 * z + 24 * np.sin(5 * z + 9 * m), 40 * z + 420 * m * z ** 1.7], -1), giro=0.9, estira=-0.62, fin=0.14, color=(214, 218, 228), seed=72, espera=0.22))
        e.acabado(desnudo())
        P, w, c = barrido(34, seed=73)
        self.actos.append(Acto(haz(P, w, c, seco=0.45, masc=1), -0.42 + 0.85 * g.random(len(w)) ** 1.2 * (0.4 + 0.6 * P[:, 2, 1] / H)))
        self.p, self.a, self.tam, self.col = cuenco_de_granos()
        self.caen, self.apagan = granos_cifra()
        self.x0 = self.p[:, 0] + g.normal(0, 26, 559)
        self.vuelos.append(Viento(230, lambda g, n: np.c_[g.uniform(0, 1, n) * W, g.uniform(-0.1, 0.8, n) * H], lambda g, n, p: np.c_[g.uniform(-10, 40, n), g.uniform(60, 150, n)], (1.0, 2.2), 2.4, (176, 182, 200), -0.2, 2.6, 74, largo=0.02, turb=18))

    def granos(self, t):
        """→ posición, giro y color de cada grano en el segundo t"""
        s = np.clip((t - self.caen + 0.62) / 0.62, 0, 1)
        y = -30 + (self.p[:, 1] + 30) * s ** 2
        x = self.x0 + (self.p[:, 0] - self.x0) * s
        z = np.clip((t - self.caen) / 0.22, 0, 1)                                             # bota un poco y se acomoda
        y = y - 9 * U * np.sin(np.pi * z) * (1 - z)
        a = np.where(s < 1, np.pi / 2, self.a + (np.pi / 2 - self.a) * (1 - z) ** 2)
        k = smooth(0, 0.40, t - self.apagan)[:, None]
        c = self.col + (self.APAGADO - self.col) * k
        c = np.clip(c + 40 * (np.clip(1 - (t - self.caen) / 0.25, 0, 1) * (s >= 1))[:, None], 0, 255)
        return np.c_[x, y], a, self.tam * (1 - 0.14 * k[:, 0]) * np.where(s < 1, 1.25, 1), c, s > 0

    def encima(self, t):
        p, a, m, c, q = self.granos(t)
        return super().encima(t) + ([grano(p[q], a[q], m[q], c[q], sem=np.flatnonzero(q) * 29 + 3)] if q.any() else [])


# ================================================================== 13 · las banderas
class Lungta(Escena):
    ant = 0.50
    COL = [c_(92, 136, 212), c_(240, 236, 224), c_(190, 56, 64), c_(82, 136, 92), c_(230, 182, 74)]
    NB = 22                                                                                    # 22 banderas de 22 hilos: los 484 que siguen encendidos
    AN, AL, X0, PASO = 68.0, 92.0, 24.0, 86.6

    @classmethod
    def colgada(cls, x, t):
        """el cordel de las banderas y cómo lo mueve el aire"""
        u = np.asarray(x, float) / W
        return 74 + 330 * u * (1 - u) * 0.36 + (5 + 6 * np.sin(np.pi * u)) * np.sin(2.1 * t + 5 * u) * U

    def prepara(self):
        e, g = self.est, rng(80)
        L = Lamina('lungta', hace('lungta'), lambda: e.C)
        e.acabado(L.ac)
        # se teje: una pasada desde la izquierda, otra desde la derecha
        n = L.n1
        c = centros(L.r)
        fila = np.floor(c[:, 1] / H * 26).astype(int)
        lado = np.where(fila % 2 == 0, 1, -1)
        tau = frente(L.r, lambda u, v: 0.02 + 0.62 * np.where(lado > 0, u, 1 - u) + 0.34 * (1 - v), off={1: 0, 2: .34, 3: .54, 4: .76, 5: 1.0, 6: 1.2, 7: 1.4}, cola=0.9, ruido=0.03)
        self.actos.append(Acto(L.r, tau))
        self.actos.append(brisa(L, L.reg == 0, 2.2, 3.88, (38, -7), 1700, seed=16))
        b = c[:n]
        h = g.uniform(420, 760, n) * U * lado[:n]
        pa = b - np.c_[h, 0 * h]
        s = np.linspace(-1, 1, 7)[None, :, None] * np.array((1.0, 0.0)) * 80 * U
        col = np.array(self.COL)[g.integers(0, 5, n)] * 0.55 + L.r['c0'][:n] * 0.45
        self.primera(L, tau, 0.48, ((pa[:, None] + s).astype(F32), np.full(n, 5 * U, F32), np.clip(col, 0, 255).astype(F32)), lambda k, q, a, b: a + (b - a) * q[:, None], ease=lambda q: vaiven(q, 1.8), estela=0.8, color=(0.45, 1.0))
        # de grano a hilo
        self.gr = Cifra.__new__(Cifra)
        self.gr.p, self.gr.a, self.gr.tam, self.gr.col = cuenco_de_granos()
        self.gr.caen, self.gr.apagan = granos_cifra()
        self.gr.x0 = self.gr.p[:, 0]
        viva = np.flatnonzero(np.isinf(self.gr.apagan))
        assert len(viva) == self.NB ** 2
        self.muertos = np.flatnonzero(~np.isinf(self.gr.apagan))
        o = viva[np.argsort(self.gr.p[viva, 0])]
        self.o = np.concatenate([g.permutation(o[i * 22:i * 22 + 22]) for i in range(22)])
        self.b, self.h = np.repeat(np.arange(22), 22), np.tile(np.arange(22), 22)
        self.t0 = -0.48 + 0.42 * np.abs(self.b - 13) / 13 + 0.12 * g.random(484)
        self.dt = 0.62 + 0.10 * g.random(484)
        self.f = g.random(484)
        # el rito: unos hilos se sueltan de abajo, y el viento se los lleva
        borde = np.abs(self.h - 10.5) / 10.5
        self.rompe = np.where(g.random(484) < 0.30 + 0.45 * borde ** 2, 1.3 + 3.2 * g.random(484), 99.0)
        self.queda = g.uniform(0.48, 0.90, 484)

    def hilos(self, t, m=9):
        """los 484 hilos colgando y ondeando → (484, m, 2)"""
        v = np.linspace(0, 1, m)[None]
        l = np.where(t > self.rompe, self.queda, 1.0)[:, None]
        d = v * l
        x0 = self.X0 + self.b * self.PASO + (self.h + 0.5) * self.AN / 22
        y0 = self.colgada(x0, t)
        fa = 3.4 * t - 2.2 * d - 0.55 * self.b[:, None] - 0.05 * self.h[:, None]
        soplo = 0.55 + 0.45 * np.sin(0.9 * t - 0.23 * self.b)[:, None]
        x = x0[:, None] + d ** 1.35 * self.AL * U * (0.34 * soplo + 0.13 * np.sin(fa)) + (self.f[:, None] - 0.5) * 7 * d ** 2 * np.clip(t / 3, 0, 1)
        y = y0[:, None] + d * self.AL * (1 - 0.10 * soplo) + d * 5.0 * np.sin(fa + 1.3 + 0.16 * self.h[:, None])
        luz = 0.84 + 0.22 * np.sin(fa[:, m // 2] + 0.22 * self.h)
        c = np.array(self.COL)[self.b % 5] * luz[:, None]
        return np.stack([x, y], -1), np.clip(c, 0, 255)

    def encima(self, t):
        r = super().encima(t)
        off = 7.2                                                                              # los granos ya están quietos
        k = self.muertos[self.gr.p[self.muertos, 1] > (t + 0.5) * 900 - 900] if t < 1.2 else self.muertos[:0]
        if len(k):                                                                             # los apagados no se ensartan: la tela los va tapando
            z = np.clip((t + 0.35 + 0.0) / 0.9, 0, 1)
            q = np.clip(1 - z * 1.2, 0, 1)
            if q > 0.05:
                r.append(grano(self.gr.p[k] + (0, 26 * z ** 2), self.gr.a[k], self.gr.tam[k] * 0.86 * q, np.repeat(Cifra.APAGADO[None], len(k), 0), sem=k * 29 + 3))
        P, c = self.hilos(t)
        q = np.clip((t - self.t0) / self.dt, 0, 1)
        e = vaiven(q, 2.3)
        a = np.c_[self.gr.p[self.o], self.gr.a[self.o]]
        L = 10.0 * U * self.gr.tam[self.o]
        G = a[:, None, :2] + np.linspace(-1, 1, 9)[None, :, None] * np.stack([np.cos(a[:, 2]), np.sin(a[:, 2])], -1)[:, None] * L[:, None, None]
        X = G + (P - G) * e[:, None, None]
        X[..., 1] -= (80 * np.sin(np.pi * e) * (0.5 + self.f))[:, None]
        w = 8.4 * U * self.gr.tam[self.o] * (1 - e) + 4.6 * U * e
        col = self.gr.col[self.o] + (c - self.gr.col[self.o]) * smooth(0.35, 1, e)[:, None]
        # el cordel
        x = np.linspace(-20, W + 20, 61)
        r.append(soga(np.c_[x, self.colgada(x, t)], 0.0, float(sale(np.clip((t + 0.30) / 0.75, 0, 1), 2)), 3.4, (196, 170, 132)))
        r.append(haz(X, w, col, seco=0.22, sem=self.o * 29 + 3))
        return r + self.cabos(t)

    def cabos(self, t, hasta=99.0):
        """los trozos de hilo que se sueltan y se lleva el aire (hasta: los que se rompen antes de ese momento)"""
        s = t - self.rompe
        k = np.flatnonzero((s > 0) & (s < 1.6) & (self.rompe < hasta))
        if not len(k):
            return []
        P0, c0 = self.hilos(float(t))
        z = s[k][:, None]
        fin = P0[k, -1]
        la = self.AL * (1 - self.queda[k])[:, None] * np.linspace(0, 1, 6)[None]
        an = 0.5 - 0.9 * np.clip(z, 0, 1) + 0.5 * np.sin(5 * z + 6 * self.f[k][:, None])
        fx = fin[:, :1] + 150 * z + 330 * z ** 2 + la * np.cos(an) + 6 * np.sin(la / 9 + 9 * z)
        fy = fin[:, 1:] - 34 * z - 46 * z ** 2 + 22 * np.sin(4 * z + 6 * self.f[k][:, None]) + la * np.sin(an) + 5 * np.cos(la / 9 + 8 * z)
        return [haz(np.stack([fx, fy], -1), 3.6 * U * smooth(1.6, 1.0, s[k]), c0[k], seco=0.3, sem=k * 41)]


# ================================================================== 14 · la cita
class Cita(Escena):
    ant = 0.90
    CU = np.array((0.36 * W, 0.80 * H))                                                         # el centro de la cuenca

    def prepara(self):
        e, g = self.est, rng(90)
        A = e.limpio()
        L = Lamina('santuario', hace('santuario'), lambda: e.C)
        e.acabado(L.ac)
        c = centros(L.r)
        ce = self.CU
        rad = lambda x, y: np.hypot((x - ce[0]) / (0.66 * W), (y - ce[1]) / (0.82 * H))
        tau = frente(L.r, lambda u, v: -0.22 + 1.30 * np.clip(1 - rad(u * W, v * H), 0, 1), cola=1.3)
        self.actos.append(Acto(L.r, tau))
        n = L.n1
        b = c[:n]
        # todo cruza la arista y cae hacia dentro
        d = b - ce
        de = d / np.maximum(np.hypot(*d.T), 1)[:, None]
        pa = b + de * (g.uniform(260, 560, n) * U)[:, None] + np.c_[0 * h_(n), -120 * U * np.ones(n)]
        q = np.clip(pa, 1, (W - 2, H - 2))
        P, w, col = arranca(A, n, pos=q, ancho=13, largo=80, seed=91)
        self.primera(L, tau, 0.62, ((P + (pa - q)[:, None]).astype(F32), w, col), lambda k, q, a, b: a + (b - a) * q[:, None] - np.stack([0 * q, 110 * U * np.sin(np.pi * q)], -1), ease=lambda q: vaiven(q, 1.9), estela=0.9, color=(0.25, 0.95))
        # el alba entra en el cuenco
        m = cv2.GaussianBlur((L.reg == 1).astype(F32), (0, 0), 9)
        self.nie = m

        def luz(ctx, T_, reg, rumbo, pl, cam, ac, I):
            u, v = ctx.uv()
            l = lum(T_)
            k = np.clip(m * 1.25, 0, 1) * smooth(0.40, 0.56, v)
            oro = c_(206, 150, 128) + (c_(255, 238, 200) - c_(206, 150, 128)) * smooth(120, 226, l)[..., None]
            T2 = T_ + (oro - T_) * (0.86 * k)[..., None]
            h = blur(np.clip(k, 0, 1), 60) * (1 - k)                                          # y su reflejo en las laderas
            T2 = T2 + (np.clip(T_ * c_(1.22, 1.10, 0.92) + 12, 0, 255) - T2) * (0.75 * h * smooth(0.35, 0.6, v))[..., None]
            return T2, reg, rumbo, pl, cam, dict(ac), I
        base = self.con_todo(*self.actos)
        Z = Lamina('santuario_luz', hace('santuario'), base, cambia=luz, solo=lambda I: cv2.dilate((blur(np.clip(m * 1.25, 0, 1), 60) > 0.06).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
        cz = centros(Z.r)
        r = np.hypot((cz[:, 0] - ce[0]) / (0.62 * W), (cz[:, 1] - ce[1]) / (0.60 * H))
        f = np.array([0, 0, .35, .6, .85, 1.1, 1.3, 1.5])[Z.r['fase']]
        self.actos.append(Acto(Z.r, 2.5 + 2.1 * np.clip(r, 0, 1.3) ** 0.9 + f * 0.8 + 0.25 * g.random(len(cz))))
        cl = (np.clip(m * 1.25, 0, 1) > 0.5) & (np.indices((H, W))[0] > 0.40 * H)
        self.actos += [brisa(L, L.reg == 0, 2.3, 6.2, (24, -3), 900, seed=17), brisa(L, cl, 1.9, 2.6, (18, -4), 900, seed=18), brisa(Z, cl, 5.0, 6.8, (18, -4), 900, seed=19)]
        # los hilos de las banderas saltan la arista y se pierden en la luz
        self.lu = Lungta.__new__(Lungta)
        self.lu.est, self.lu.actos, self.lu.vuelos, self.lu.cortes = SinLienzo(e), [], [], []
        self.lu.prepara()
        self.t0 = -0.88 + 0.70 * (21 - self.lu.b) / 21 + 0.22 * g.random(484)
        self.fin = np.c_[g.normal(0.36, 0.085, 484) * W, g.normal(0.80, 0.055, 484) * H]
        self.dt = g.uniform(1.0, 1.5, 484)
        # vaho que se enciende
        self.vuelos.append(Viento(330, lambda g, n: np.c_[g.normal(0.33, 0.13, n) * W, g.normal(0.80, 0.07, n) * H], lambda g, n, p: np.c_[g.uniform(-6, 26, n), g.uniform(-34, -8, n)], (1.0, 2.2), 2.8, (255, 236, 200), 3.0, 6.0, 92, largo=0.05, turb=10))
        # y al final el lienzo se cierra hacia dentro, hasta un solo grano
        P, w, c = barrido(34, seed=93)
        m = P[:, 2]
        r = np.hypot((m[:, 0] - 0.5 * W) / (0.5 * W), (m[:, 1] - 0.62 * H) / (0.62 * H)) / 1.414
        # primero se apaga el mundo; el cuenco de luz se queda solo un momento, y luego se va cerrando
        lz = cv2.GaussianBlur(self.nie * (np.indices((H, W))[0] > 0.42 * H), (0, 0), 7)[np.clip(m[:, 1].astype(int), 0, H - 1), np.clip(m[:, 0].astype(int), 0, W - 1)] > 0.42
        rc = np.clip(np.hypot((m[:, 0] - 0.42 * W) / (0.46 * W), (m[:, 1] - 0.76 * H) / (0.36 * H)), 0, 1.1)
        ci = np.where(lz, 6.98 + 0.46 * (1 - rc / 1.1), 6.28 + 0.62 * np.clip(1 - r, 0, 1) ** 0.8)
        self.cortes.append((6.22, desnudo()))
        self.actos.append(Acto(haz(P, w, c, seco=0.45, masc=1), ci + g.normal(0, 0.035, len(w))))
        A_ = None
        self.TG = DURACION - 0.95 - T['cita'][0]                                                # el último grano suena aquí

    def encima(self, t):
        off = T['cita'][0] - T['lungta'][0]
        r = super().encima(t) + (self.lu.cabos(t + off, self.t0 + off) if t < 2.0 else [])
        s = (t + 0) - self.t0
        k = np.flatnonzero(s < self.dt)
        if len(k):
            P, c = self.lu.hilos(t + off)
            q = np.clip(s[k] / self.dt[k], 0, 1)
            e = vaiven(q, 2.0)
            fin = self.fin[k]
            an = -0.4 + 6.0 * self.lu.f[k] + 3 * q
            F = fin[:, None] + np.linspace(-1, 1, 9)[None, :, None] * np.stack([np.cos(an), np.sin(an)], -1)[:, None] * 7 * U
            X = P[k] + (F - P[k]) * e[:, None, None]
            X[..., 0] += (210 * np.sin(np.pi * e) * (0.6 + self.lu.f[k]))[:, None]
            X[..., 1] += (26 * np.sin(np.pi * e) * np.sin(7 * q + 6 * self.lu.f[k]))[:, None]
            col = c[k] + (c_(250, 226, 188) - c[k]) * smooth(0.55, 1, e)[:, None]
            x = np.linspace(-20, W + 20, 61)
            z = float(np.clip((t + 0.75) / 0.75, 0, 1))
            if z < 1:
                r.append(soga(np.c_[x, self.lu.colgada(x, t + off)], 0.0, 1 - float(entra(z, 1.6)), 3.4, (196, 170, 132)))
            r.append(haz(X, 4.6 * U * (1 - 0.35 * e) * smooth(1.0, 0.9, q), col, seco=0.22, sem=self.lu.o[k] * 29 + 3))
        # el último grano
        s = t - self.TG
        if s > -0.80:
            x, y1 = 0.5 * W, 0.62 * H
            q = np.clip((s + 0.80) / 0.80, 0, 1)
            z = np.clip(s / 0.24, 0, 1)
            y = -30 + (y1 + 30) * q ** 2 - 12 * U * np.sin(np.pi * z) * (1 - z)
            a = np.pi / 2 if s < 0 else -0.35 + (np.pi / 2 + 0.35) * (1 - z) ** 2
            r.append(grano(np.array([(x, y)]), np.array([a]), np.array([1.7]), np.clip(c_(244, 216, 160) + 12 * (1 - z), 0, 255)[None], sem=[2700]))
        return r


def h_(n):
    return np.ones(n)


class SinLienzo:
    """para usar los hilos de una escena sin volver a tocar el lienzo"""

    def __init__(self, e):
        self.C, self.ac = e.C, e.ac

    def acabado(self, ac):
        pass

    def limpio(self):
        return np.zeros((H, W, 3), F32)


ESCENAS = dict(cuenco=Cuenco, montana=Montana, rios=Rios, shiva=Shiva, mapas=Mapas, cumbre=Cumbre, guantes=Guantes, bajada=Bajada, sur=Sur, mujeres=Mujeres, invierno=Invierno, cifra=Cifra, lungta=Lungta, cita=Cita)
