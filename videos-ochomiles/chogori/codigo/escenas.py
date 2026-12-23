"""escenas.py — los doce cuadros y las once maneras de que cada uno nazca del anterior. Todo en segundos del video.

  norte → teodolito      la pirámide retrocede doscientos kilómetros hasta ser un diente del horizonte
  teodolito → libreta    la visual se suelta, cae y arrastra el horizonte: detrás queda el papel
  libreta → porteador    el subrayado se tensa y es la cuerda del fardo
  porteador → cinco      un tirón la cruza en diagonal; el viento se lleva la pintura ladera abajo
  cinco → cuerda         el golpe: una onda que sale del piolet
  cuerda → repisa        el alud lo deja todo en blanco, menos un palmo de línea
  repisa → serac         el mundo gira noventa grados: lo que era suelo es muro
  serac → diez_lejos     el hielo cae, se lleva la pintura, y en lo negro se encienden diez trazos
  diez_lejos → diez      cada trazo crece hasta ser alguien
  diez → cuenta          se quedan de pie, muy quietos, y son palotes
  cuenta → esqueleto     el que tacha se acuesta y es una arista
"""
import copy

import cv2
import numpy as np

import cuadros
import escenarios
import linea as L_
import paisajes
from base import F32, Ctx, blur, lum, ruido1d, smooth
from cuadro import lienzo
from guion import FPS, corte
from linea import BAJA, LADERA, SENAL
from motor import (H, SS, U, W, Acto, Lamina, Vuelo, arranca, barrido, borrado, c_, centros, elige, entra, haz, mueve, pasa, primeros, remuestrea, sale, tiempos, une, vaiven)
from pintor import dibuja

HACE = {**paisajes.ESCENAS, **cuadros.ESCENAS, **escenarios.ESCENAS}
OFF = {1: 0.0, 2: .22, 3: .42, 4: .66, 5: .90, 6: 1.15, 7: 1.40}
rng = np.random.default_rng


def hace(nom, *a, **k):
    def f():
        r = HACE[nom](W, H, *a, **k)
        i = r[7] if len(r) > 7 and isinstance(r[7], np.ndarray) else None
        return (*r[:7], i)
    return f


# ------------------------------------------------------------------ herramientas
def fila(r):
    """el puesto de cada trazo dentro de su pasada, de 0 a 1"""
    f = r['fase']
    ra = np.empty(len(f))
    for k in np.unique(f):
        q = f == k
        ra[q] = np.linspace(0, 1, q.sum())
    return ra


def frente(r, campo, ritmo=1.0, cola=.35, ruido=.035, fondo=.08, seed=0, off=OFF):
    """el segundo de cada trazo según un frente que recorre el cuadro: campo(x, y) en segundos + lo que tarda cada pasada en seguirlo"""
    g = rng(seed)
    c = centros(r)
    f = r['fase']
    n = len(f)
    return campo(c[:, 0], c[:, 1]) + ritmo * (np.array([off.get(int(k), 1.5) for k in range(9)])[f] + fondo * fila(r) + cola * (f >= 4) * g.random(n) ** 1.5) + g.normal(0, ruido, n)


def en_mapa(M, c):
    return M[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)]


def dist_seg(x, y, a, b):
    d = b - a
    s = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(x - a[0] - s * d[0], y - a[1] - s * d[1])


def cerca(x, y, L):
    from scipy.spatial import cKDTree
    return cKDTree(L).query(np.c_[x, y])


class Viento:
    """partículas que viven, corren y se gastan: ventisca, polvo de hielo, vaho. Cada una es un trazo corto en la dirección en que va"""

    def __init__(self, n, nace, vel, vida, ancho, color, a, b, seed=0, largo=.05, turb=26.0, cae=0.0, seco=.6, puertas=None, tarda=1.0):
        g = rng(seed)
        self.t0 = np.sort(a + (b - a) * g.random(n))
        if puertas is not None:                                    # a ráfagas: solo nacen cuando la puerta está abierta
            self.t0 = np.sort(np.concatenate([p + d * g.random(int(n * k)) ** 1.4 for p, d, k in puertas]))
            n = len(self.t0)
        self.p = nace(g, n, self.t0)
        self.v = vel(g, n, self.p)
        self.L = g.uniform(*vida, n)
        self.w = ancho * U * g.uniform(.5, 1.4, n) ** 1.3
        self.c = np.clip(np.asarray(color, F32) + g.normal(0, 9, (n, 1)), 0, 255)
        self.f = g.random((n, 2)) * 6.28
        self.k, self.turb, self.n, self.cae, self.seco, self.tarda = largo, turb, n, cae, seco, tarda

    def en(self, t):
        q = (t - self.t0) / self.L
        k = np.flatnonzero((q > 0) & (q < 1))
        if not len(k):
            return None
        q, s = q[k], (t - self.t0[k])[:, None] + np.linspace(-self.k, self.k, 4)[None]
        z = self.turb * U
        P = self.p[k][:, None] + self.v[k][:, None] * s[..., None]
        P = P + np.stack([z * np.sin(self.f[k, :1] + 2.3 * s), z * .6 * np.sin(self.f[k, 1:] + 3.1 * s) + .5 * self.cae * np.maximum(s, 0) ** 2], -1)
        return haz(P, self.w[k] * np.sin(np.pi * q ** self.tarda) ** .7, self.c[k], sem=k * 97 + 5, seco=self.seco)


class Pasa:
    """cualquier cosa que solo pasa: una función de t que devuelve trazos"""

    def __init__(self, f, a=-1, b=999):
        self.f, self.a, self.b = f, a, b

    def en(self, t):
        return self.f(t) if self.a <= t < self.b else None


def brisa(L, m, a, b, v=(26, -3), n=1500, fases=(3, 4, 5), jit=1.4, seed=0, r=None, vv=3.0):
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
    of = np.asarray(v, float)[None] * U * (.5 * (ta - a) % 1.0)[:, None] + g.normal(0, jit * U, (N, 2))
    d['P'] = (d['P'] + np.repeat(of, d['cnt'], 0)).astype(F32)
    k = np.flatnonzero(dentro(d['P'], d['ini']))
    d = elige(d, k)
    for c in ('c0', 'c1'):
        d[c] = np.clip(d[c] + g.normal(0, vv, (len(k), 1)), 0, 255).astype(F32)
    d['sem'] = g.integers(0, 2 ** 31, len(k)).astype(np.uint32)
    return Acto(d, ta[k])


class Escena:
    """un cuadro del montaje: lo que se queda (actos), lo que pasa (vuelos) y cuándo cambia el grano (cortes)"""
    clave = ''

    def __init__(self, est):
        self.est, self.actos, self.vuelos, self.cortes = est, [], [], []
        self.a, self.b = (x / FPS for x in corte(self.clave))
        self.prepara()

    def paso(self, t0, t1):
        """avanza de fotograma en fotograma, aunque se le pida un salto: así el lienzo sale idéntico se mire lo que se mire"""
        i0, i1 = int(np.floor(max(t0, self.a - 1.0) * FPS + .5)), int(np.floor(min(t1, self.b + .5) * FPS + .5))
        antes = max(t0, -1e9)
        for i in range(i0 + 1, i1 + 1):
            t = i / FPS
            for tc, ac in self.cortes:                                 # dentro de una escena también puede empezar otro cuadro, con su grano
                if antes < tc <= t:
                    self.est.acabado(ac)
            for a in self.actos:
                a.cae(self.est, antes, t)
            antes = t

    def encima(self, t):
        r = [v.en(t) for v in self.vuelos]
        return r + [L_.en(t)] if self.con_linea(t) else r

    def con_linea(self, t):
        return True

    def golpe(self, t):
        return None

    def con_todo(self, *actos):
        """el lienzo como quedará después de esos actos (para pintar encima el siguiente cuadro)"""
        def f():
            C = self.est.C.copy()
            for a in actos:
                dibuja(C, a.r, 0, len(a.t), self.est.ac.diente, SS, U)
            return C
        return f


def temblor(t, t0, amp, caida=6.0, f=11.0):
    """una sacudida que empieza en t0 y se apaga"""
    s = t - t0
    if s < 0 or s > 1.2:
        return None
    e = amp * U * np.exp(-caida * s)
    return e * np.sin(2 * np.pi * f * s + .6), .8 * e * np.sin(2 * np.pi * f * 1.27 * s + 2.1)


# ================================================================== 1 · la pirámide
CIMA = np.array((.4785, .0930)) * (W, H)
ARISTAS = np.array([(.4785, .0930), (.020, .570)]) * (W, H), np.array([(.4785, .0930), (.905, .690)]) * (W, H)


def arista(i, a=0.0, b=1.0, w=7.0, c=(224, 232, 241), n=9, seed=0, tiembla=1.0):
    """una de las dos rectas, a tiza: tres pasadas que no terminan de coincidir"""
    g = rng(seed + i)
    p, q = ARISTAS[i]
    s = np.linspace(a, b, 60)
    d = (q - p) / np.hypot(*(q - p))
    out = []
    for k, (ww, seco) in enumerate(((w, .30), (w * .55, .55), (w * .4, .7))):
        L = p + (q - p) * s[:, None] + np.array((-d[1], d[0])) * (g.normal(0, 1.4 * U) + tiembla * U * np.interp(s, np.linspace(0, 1, 14), g.normal(0, 1.5, 14)))[:, None]
        m = np.stack([L[j:j + 12] for j in range(0, 49, 6)])
        out.append(haz(m, ww * U, np.asarray(c, F32) + g.normal(0, 4, (len(m), 1)), sem=np.arange(len(m)) * 91 + 17 * k + seed, seco=seco))
    return une(*out)


class Norte(Escena):
    clave = 'norte'

    def prepara(self):
        e = self.est
        L = Lamina('norte', hace('norte'), lambda: lienzo(W, H))
        e.nuevo(L.ac)
        e.acabado(L.ac)
        self.L = L
        # dos rectas en los primeros fotogramas; la pared entre ellas, de la cima al pie; el cielo, detrás
        c = centros(L.r)
        mo = np.isin(en_mapa(L.reg, c), (2,))
        ab = lambda x, y: np.clip((y - CIMA[1]) / (H - CIMA[1]), 0, 1)
        t1 = frente(L.r, lambda x, y: -.02 + .55 * ab(x, y) ** .8, .42, cola=.7, seed=1)
        t2 = frente(L.r, lambda x, y: .22 + .55 * np.abs(x / W - .48) + .25 * y / H, .55, cola=.6, seed=2)
        self.actos = [Acto(L.r, np.where(mo, t1, t2))]
        self.vuelos.append(Pasa(lambda t: une(arista(0, 0, float(sale((t + .05) / .30, 2)), seed=3), arista(1, 0, float(sale((t + .02) / .32, 2)), seed=4)), 0, .75))
        # la nieve que el viento le arranca
        self.vuelos.append(Viento(230, lambda g, n, t: CIMA + np.c_[g.normal(-6, 14, n), g.normal(4, 9, n)], lambda g, n, p: np.c_[-g.uniform(90, 300, n), g.uniform(-70, 6, n)], (.6, 1.5), 3.0, (196, 210, 226), .3, 2.0, 5))


# ================================================================== 2 · el teodolito
class Teodolito(Escena):
    clave = 'teodolito'
    A, B = 2.17, 3.36                                           # lo que tarda la montaña en irse

    def lejos(self, t):
        """escala y sitio de la pirámide: retrocede como retrocede lo que uno deja atrás, deprisa al principio y luego casi nada"""
        q = float(vaiven((t - self.A) / (self.B - self.A), 2.3))
        s1 = .052
        s = 1.0 / (1 + (1 / s1 - 1) * q)
        g = (1 - s) / (1 - s1)
        return s, CIMA + (np.array((L_.DIENTE[0], .2475 * H)) - CIMA) * g

    def prepara(self):
        e = self.est
        N = Lamina('norte', None, None)
        L = Lamina('teodolito', hace('teodolito'), lambda: e.C)
        self.cortes = [(self.a - .001, L.ac)]
        # el hueco que va dejando la pirámide: cada punto del lienzo queda libre cuando la silueta pasa de largo
        ts = np.linspace(self.A, self.B, 60)
        sc = [self.lejos(t) for t in ts]

        # lo de fuera no cambia de golpe: el cielo nuevo entra desde los bordes y va cerrándose sobre ella, que es lo que la empuja lejos
        sil = np.zeros((H, W), np.uint8)
        cv2.fillPoly(sil, [np.array([CIMA + (0, -8), ARISTAS[0][1], (ARISTAS[0][1][0], H), (ARISTAS[1][1][0], H), ARISTAS[1][1]], np.int32)], 1)
        lej = cv2.distanceTransform(1 - sil, cv2.DIST_L2, 5)
        q = np.quantile(lej[sil == 0], np.linspace(0, 1, 65))
        lej = np.interp(lej, q, np.linspace(0, 1, 65))

        def libre(x, y):
            i, j = np.clip(y.astype(int), 0, H - 1), np.clip(x.astype(int), 0, W - 1)
            out = np.where(sil[i, j] == 0, self.a + .17 + .20 * (1 - lej[i, j]), self.A - .05)
            for t, (s, p) in zip(ts, sc):
                X, Y = (x - p[0]) / s, (y - p[1]) / s
                izq = Y > -8 - X * (ARISTAS[0][1] - CIMA)[1] / -(ARISTAS[0][1] - CIMA)[0] * 1.0
                der = Y > -8 + X * (ARISTAS[1][1] - CIMA)[1] / (ARISTAS[1][1] - CIMA)[0]
                d = izq & der & (Y < 1050)
                out[d] = t
            return out
        c = centros(L.r)
        hombre = en_mapa(L.reg, c) == 5
        ojo = np.array((.25, .26)) * (W, H)
        r = lambda x, y: np.hypot(x - ojo[0], y - ojo[1]) / W
        t1 = frente(L.r, lambda x, y: libre(x, y) - .13, .46, seed=3)                            # la primera mano entra antes de que se vaya: la tapa la propia montaña
        t2 = frente(L.r, lambda x, y: np.maximum(libre(x, y) + .08, 2.55 + 1.05 * r(x, y)), .62, seed=4)
        self.actos = [Acto(L.r, np.where(hombre, t2, t1)), brisa(L, (L.reg != 5), 3.7, self.b, (42, -5), 4200, seed=1)]
        # la pirámide, entera, alejándose
        cn = centros(N.r)
        ab = [CIMA, ARISTAS[0][1], ARISTAS[1][1]]
        dentro = (en_mapa(N.reg, cn) == 2) & (cn[:, 1] < 1020)
        q = np.flatnonzero(dentro & (N.r['fase'] >= 1))
        g = rng(5)
        pes = np.array([0, 1, 1, .8, .5, .3, .25, .25])[N.r['fase'][q]]
        q = q[g.random(len(q)) < pes]
        self.pir = elige(N.r, q)
        niv = [elige(self.pir, np.flatnonzero(rng(6).random(len(q)) < f)) for f in (.45, .20, .07)]

        def aleja(t):
            s, p = self.lejos(t)
            r = self.pir if s > .55 else niv[0] if s > .3 else niv[1] if s > .13 else niv[2]                              # de lejos se ve menos
            k = s * (1 if s > .55 else 1.25 if s > .3 else 1.6 if s > .13 else 2.0)
            aire = 1 - s
            return mueve(r, lambda P: (P - CIMA) * s + p, k, lambda c: c + (c_(150, 168, 190) - c) * .30 * aire)
        self.vuelos.append(Pasa(aleja, self.a, self.B + .12))
        # el destello donde la visual toca la montaña
        def punto(t):
            s = t - 4.88
            w = 9 * U * np.exp(-3.2 * s) * smooth(0, .05, s) + 3.4 * U * smooth(.1, .4, s) * smooth(7.0, 6.9, t)
            p = L_.DIENTE
            return haz(np.array([[p + (-2, 0), p, p + (2, 0)]]), w, SENAL * 1.12, seco=0)
        self.vuelos.append(Pasa(punto, 4.88, 7.0))


# ================================================================== 3 · la libreta
class Libreta(Escena):
    clave = 'libreta'

    def prepara(self):
        e = self.est
        L = Lamina('hoja', hace('libreta'), lambda: e.C)
        self.cortes = [(self.a - .001, L.ac)]
        # la recta barre al caer: por donde pasa, debajo aparece el papel
        ts = np.linspace(7.0, 7.9, 46)
        ls = [L_.suelta(t) for t in ts]
        a1, b1 = L_.RAYA

        def barre(x, y):
            out = np.full(len(x), 9.0)
            d = ls[0][-1] - ls[0][0]
            yl = ls[0][0, 1] + (x - ls[0][0, 0]) * d[1] / d[0]
            q = yl > y                                                                                # lo que ya estaba por encima: crece desde la línea hacia arriba
            out[q] = 6.98 + .00085 * (yl - y)[q] + .00035 * np.maximum(np.maximum(ls[0][0, 0] - x, x - ls[0][-1, 0]), 0)[q]
            for t, l in zip(ts, ls):
                d = l[-1] - l[0]
                yl = l[0, 1] + (x - l[0, 0]) * d[1] / d[0]
                fuera = np.maximum(np.maximum(l[0, 0] - x, x - l[-1, 0]), 0)
                q = (yl > y) & (out > 8.9)
                out[q] = t + .045 + .00050 * fuera[q]
            q = out > 8.9
            out[q] = 7.88 + .00062 * dist_seg(x[q], y[q], a1, b1)
            return out
        t = frente(L.r, barre, .42, seed=7)
        self.actos = [Acto(L.r, t)]
        # y alguien anota: el perfil, las letras pequeñas, K1; luego K2, más grande
        z = np.load(escenarios.fig('libreta').replace('.exr', '.npz'))
        p, an, fu = np.stack([z['lapiz'][..., 0] * W, (1 - z['lapiz'][..., 1]) * H], -1), z['ancho'] * np.hypot(*(b1 - a1)) / .47, z['fuerza']
        n = len(p)
        i0 = int(np.flatnonzero(z['ancho'] > 25.5 / 3000)[0])
        g = rng(8)
        T0, D = np.zeros(n), np.full(n, .10)
        T0[:102] = 7.50 + .68 * np.tile(np.arange(34) / 34, 3) + np.repeat((0, .05, .10), 34)
        D[:102] = .02
        so = slice(102, i0 - 15)                                                                     # sombra, letras pequeñas, letras grandes, renglones
        T0[so], D[so] = 7.62 + .62 * (p[so, 0, 0] / W - .48) / .50 + .22 * g.random(i0 - 117), .06
        for i, (a, d) in enumerate([(8.20 + .035 * k, .035) for k in range(10)] + [(7.86, .07), (7.94, .05), (8.00, .06), (8.09, .03), (8.12, .06)] + [(8.18, .09), (8.28, .07), (8.35, .08), (8.45, .11), (8.56, .05)]):
            T0[i0 - 15 + i], D[i0 - 15 + i] = a, d
        q = np.arange(n - i0 - 5)
        T0[i0 + 5:], D[i0 + 5:] = 9.25 + 2.2 * q / len(q), .05
        regs, ts = [], []
        for k in range(0, 12, 3):                                                                    # cada trazo se escribe de punta a punta
            for ca, (w, se, of) in enumerate(((1.0, .42, 0), (.55, .60, .22))):
                s_ = p[:, k:k + 4] + (of * an)[:, None, None]
                regs.append(haz(s_, np.maximum(an * w * 1.25, 1.5) * (1.05 - .02 * k), c_(168, 176, 190) + (c_(22, 27, 38) - c_(168, 176, 190)) * np.clip(fu * .92, 0, 1)[:, None], sem=np.arange(n) * 7 + k + ca, seco=se))
                ts.append(T0 + D * k / 12 + .001 * ca)
        self.actos.append(Acto(une(*regs), np.concatenate(ts)))
        m = np.isin(L.reg, (2,)).astype(np.uint8)
        for l in p:
            cv2.polylines(m, [l.astype(np.int32)], False, 0, 22)
        m = m > 0
        self.actos += [brisa(L, m & (L.reg != 3), 9.4, self.b, (10, 4), 1300, seed=3), brisa(L, L.reg == 3, 8.6, self.b, (40, 15), 2600, seed=31)]
        # el suspiro de la mina al apretar
        self.vuelos.append(Viento(90, lambda g, n, t: a1 + (b1 - a1) * np.clip((t[:, None] - 8.62) / .42, 0, 1) + g.normal(0, 3, (n, 2)), lambda g, n, p: np.c_[g.uniform(20, 160, n), g.uniform(-90, 30, n)], (.3, .8), 2.2, (217, 110, 70), 8.64, 9.04, 4, largo=.01, turb=6))


# ================================================================== 4 · el porteador
class Porteador(Escena):
    clave = 'porteador'

    def prepara(self):
        e = self.est
        A = e.limpio()
        L = Lamina('porteador', hace('porteador'), lambda: e.C)
        self.cortes = [(self.a - .001, L.ac)]
        CA = L_.CARGA
        c = centros(L.r)
        i = en_mapa(L.I, c)
        campo = lambda x, y: 12.98 + .00072 * cerca(x, y, CA)[0]
        t = frente(L.r, campo, .55, seed=9)
        # la cuerda es lo que manda: aparece entera, de un tirón, desde el fardo hasta los puños
        pts = np.array([(1, .30), (.80, .355), (.60, .39), (.90, .47), (.85, .45), (.845, .62), (.78, .77), (.66, .65), (.70, .78), (.69, .99), (.62, .98), (.67, .84)]) * (W, H)
        na = i == 2
        dc = np.argmin(((c[:, None] - pts[None]) ** 2).sum(-1), 1)
        t = np.where(na, 13.02 + .055 * dc + .10 * L.r['fase'] ** .8 + .03 * fila(L.r), t)
        self.actos = [Acto(L.r, t)]
        # la hoja se arruga y corre a lo largo de la cuerda: la tela sale del papel
        n = L.n1
        tela = np.flatnonzero(np.isin(i[:n], (1, 3)))
        g = rng(10)
        b = c[tela]
        pa = np.c_[(.36 + .60 * g.random(len(b))) * W, (.10 + .85 * g.random(len(b))) * H]
        F = arranca(A, len(b), pos=pa, ancho=15, largo=80, seed=11)
        s = elige(L.r, tela)
        ts = t[tela]

        def ruta(k, q, a, b):
            m = CA[np.clip(((a[:, 0] / W - .30) / .70 * (len(CA) - 1)).astype(int), 0, len(CA) - 1)]                    # pasan por la cuerda antes de ser él
            q = q[:, None]
            return (1 - q) ** 2 * a + 2 * q * (1 - q) * m + q ** 2 * b
        o = np.argsort(ts)
        s, ts, F = elige(s, o), ts[o], tuple(x[o] for x in F)
        self.vuelos.append(Vuelo(s, 0, len(o), ts, .42, F, ruta, ease=lambda q: entra(q, 1.7), estela=1.1))
        self.actos.append(brisa(L, L.I == 0, 14.8, self.b, (44, -8), 3400, seed=4))
        # respira
        boca = np.array((.668, .374)) * (W, H)                                                      # sale de los labios, fino, y no se abre hasta que deja la cara
        self.vuelos.append(Viento(420, lambda g, n, t: boca + np.c_[g.normal(0, 7, n), g.normal(0, 3, n)], lambda g, n, p: (lambda v: np.c_[-v, -v * g.normal(.20, .13, n)])(g.uniform(150, 330, n)), (.8, 1.7), 2.4, (112, 126, 152), 0, 0, 6, largo=.035, turb=20, seco=.88, tarda=1.9,
                                  puertas=[(x, .80, 1.0) for x in (14.6, 16.9, 19.2)]))
        self.vuelos.append(Viento(420, lambda g, n, t: np.c_[g.uniform(-.1, 1.0, n) * W, g.uniform(-.1, 1.0, n) * H], lambda g, n, p: np.c_[g.uniform(90, 260, n), g.uniform(20, 90, n)], (1.0, 2.4), 2.0, (168, 184, 206), 13.4, self.b, 7, largo=.03))
        self.el = delante(L.I)

    def con_linea(self, t):
        return t < 13.55

    def encima(self, t):
        r = super().encima(t)
        if 13.28 < t < 13.55:                                                                         # la cara se pinta y la cuerda le queda detrás, desde el centro hacia los lados
            r[-1] = L_.detras(r[-1], lambda x, y: en_mapa(self.el, np.c_[x, y]) & (t > 13.28 + .0007 * np.abs(x - 1330 * W / 1920)))
        return r


def delante(I):
    """lo que el porteador tapa: la cara, la barba, el gorro y la túnica"""
    return cv2.dilate(np.isin(I, (1, 3)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0


# ================================================================== 5 · los cinco
VENTISCA = .34


def ventisca(n, a, b, seed, v=(1100, 2100), color=(176, 192, 214), ancho=2.4, ang=VENTISCA, largo=.022):
    e = np.array((np.cos(ang), np.sin(ang)))
    return Viento(n, lambda g, n, t: np.c_[g.uniform(-.55, .95, n) * W, g.uniform(-.45, .95, n) * H], lambda g, n, p: e * g.uniform(*v, n)[:, None] + g.normal(0, 40, (n, 2)), (.35, .8), ancho, color, a, b, seed, largo=largo, turb=14)


class Cinco(Escena):
    clave = 'cinco'

    def prepara(self):
        e = self.est
        A = e.limpio()
        L = Lamina('ladera', hace('cinco', con_gente=False), lambda: e.C)
        self.cortes = [(self.a - .001, L.ac)]
        n_ = np.array((-BAJA[1], BAJA[0]))
        p0 = L_.CINTURAS[2]

        def campo(x, y):
            """el viento entra por arriba a la izquierda y va pegado a la cuerda: primero la diagonal, luego lo demás"""
            s = ((x - p0[0]) * BAJA[0] + (y - p0[1]) * BAJA[1]) / 1100
            d = np.abs((x - p0[0]) * n_[0] + (y - p0[1]) * n_[1]) / 1000
            return 21.62 + .26 * s + .75 * d
        ta = frente(L.r, campo, .55, seed=12)
        self.actos = [Acto(L.r, ta), brisa(L, L.reg != 9, 23.6, 30.0, tuple(-BAJA * 60), 2600, seed=5)]
        # la cuerda se despega: donde estaba queda el fardo, y mientras el porteador siga ahí pasa por detrás de su cabeza
        self.campo, self.el = campo, delante(Lamina('porteador', hace('porteador'), lambda: e.C).I)
        l = L_.equi(L_.CARGA, int(np.hypot(*np.diff(L_.CARGA, axis=0).T).sum() / (5 * U)))
        d = np.gradient(l, axis=0)
        d /= np.hypot(*d.T)[:, None]
        nn, g = np.c_[-d[:, 1], d[:, 0]], rng(19)
        P, c, t = [], [], []
        for v in range(2):
            for of in range(-32, 33, 6):
                lado = 1 if of + g.normal(0, 4) > 0 else -1
                q = l + nn * (of + g.normal(0, 2, len(l)))[:, None] * U
                m = np.clip(l + nn * lado * g.uniform(38, 54, len(l))[:, None] * U, 0, (W - 1, H - 1)).astype(int)
                P.append(q[:, None] + d[:, None] * (np.linspace(-15, 15, 5)[:, None] * U) * g.uniform(.6, 1.3, (len(l), 1, 1)))
                c.append(A[m[:, 1], m[:, 0]]), t.append(21.21 + .16 * np.arange(len(l)) / len(l) + .05 * v + .03 * g.random(len(l)))
        P, c, t = np.concatenate(P), np.concatenate(c).astype(F32), np.concatenate(t)
        na = c[:, 0] > c[:, 2] + 12                                                                   # nada de naranja: eso es la cuerda
        c[na] = np.median(c[~na], 0)
        ok = ~en_mapa(self.el, P.reshape(-1, 2)).reshape(P.shape[:2]).any(1)
        self.actos.insert(0, Acto(haz(P[ok], 9 * U, c[ok] + g.normal(0, 3, (ok.sum(), 1)), sem=np.flatnonzero(ok) * 5, seco=.2), t[ok]))
        # lo que queda de él se va con el viento
        P, w, c = arranca(A, 2600, seed=13, ancho=13, largo=70)
        t0 = campo(*P[:, 3].T) - .16
        e_ = np.array((np.cos(LADERA), np.sin(LADERA)))
        g = rng(14)
        vel = g.uniform(1500, 3000, len(w))

        def vuela(t, P=P, w=w, c=c):
            s = t - t0
            k = np.flatnonzero((s > 0) & (s < .5))
            if not len(k):
                return None
            x = (vel[k] * s[k] ** 1.7 * 1.6)[:, None, None] * e_
            es = 1 + 3.0 * s[k]
            q = P[k] - P[k, 3:4]
            return haz(P[k, 3:4] + q * es[:, None, None] + x, w[k] * (1 - 1.7 * s[k]), c[k], sem=k * 7 + 1, seco=.5)
        self.vuelos.append(Pasa(vuela, 21.2, 23.2))
        # los cinco: cada uno se pinta cuando le llega el tirón, y ya no para
        con = lambda I: cv2.dilate((I > 0).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        G = Lamina('cinco', hace('cinco'), self.con_todo(self.actos[0]), solo=con)
        D = Lamina('bajan', hace('cinco', cual='bajan'), self.con_todo(self.actos[0]), solo=con)
        from scipy.spatial import cKDTree
        self.gente = []
        reparte = []
        for X in (G, D):
            m = cv2.dilate((X.I > 0).astype(np.uint8), np.ones((5, 5), np.uint8))                      # nada que se salga de la figura: va suelta sobre el cuadro
            i = np.clip(X.r['P'].astype(int), 0, (W - 1, H - 1))
            r = elige(X.r, np.flatnonzero(np.add.reduceat(m[i[:, 1], i[:, 0]].astype(float), X.r['ini']) >= .85 * X.r['cnt']))
            c = centros(r)
            ys, xs = np.nonzero(X.I)
            reparte.append((r, c, X.I[ys, xs][cKDTree(np.c_[xs, ys]).query(c)[1]] - 1))
        for i in range(5):
            (rg, cg, qg), (rd, cd, qd) = reparte
            q = np.flatnonzero(qg == i)
            caen = elige(rg, q[np.argsort(rg['fase'][q], kind='stable')])
            q = np.flatnonzero(qd == i)
            pie = elige(rd, q[np.argsort(rd['fase'][q] * 1000.0 + cd[q, 1], kind='stable')])
            # quién es quién: la cabeza sigue siendo cabeza, el pecho pecho y las botas botas
            n = len(caen['cnt'])
            wp, wc = L_.DE_PIE[f'cintura{i}'], L_.CINTURAS[i]
            R = np.array([[BAJA[1], BAJA[0]], [-BAJA[0], BAJA[1]]])                                 # de estar de pie a estar tendido en la ladera: un giro
            nor = lambda P: (P - np.percentile(P, 2, axis=0)) / (np.percentile(P, 98, axis=0) - np.percentile(P, 2, axis=0))
            va = np.flatnonzero(pie['c0'][:, 0] < pie['c0'][:, 2] + 10)                              # el mango del piolet no: ese se pierde
            par = va[cKDTree(nor((centros(pie)[va] - wp) @ R.T)).query(nor(centros(caen) - wc))[1]]
            self.gente.append((pie, caen, remuestrea(caen, 0, n, 5) - wc, remuestrea(pie, 0, len(pie['cnt']), 5)[par] - wp, par))
        self.fi = np.arctan2(BAJA[0], BAJA[1])
        self.vuelos.append(ventisca(4200, 21.6, 30.2, 15, color=(132, 150, 178), ancho=2.0))
        self.vuelos.append(Pasa(self.corre, 26.3, 30.0))
        self.vuelos += [self.estela(i) for i in range(5)]
        self.vuelos.append(Pasa(self.los_cinco, 21.9, 30.0))
        # la nieve que levantan y la que se los traga
        self.vuelos.append(ventisca(1500, 21.8, 30.2, 16, v=(1700, 2900), color=(190, 204, 222), ancho=3.0, largo=.03))

    def encima(self, t):
        r = super().encima(t)
        if t < 22.6:
            r[-1] = L_.detras(r[-1], lambda x, y: en_mapa(self.el, np.c_[x, y]) & (t < self.campo(x, y) + .06))
        return r

    def los_cinco(self, t):
        d, a, m = L_.cuerpos(t), L_.andan(t), L_.muda(t)
        out = []
        for i in (0, 1, 2, 3, 4):
            pie, caen, Pc, Pp, par = self.gente[i]
            if m[i] <= 0:                                                                          # aparecen con el viento, de los pies a la cabeza no: de lo grueso a lo fino
                n = int(len(pie['cnt']) * float(sale((t - 22.0 - .14 * i) / .95, 1.6)))
                if n:
                    out.append(mueve(primeros(pie, n), lambda P, i=i: P + a[i]))
            elif m[i] >= 1:
                out.append(mueve(caen, lambda P, i=i: P + d[i]))
            else:                                                                                  # lo que era un hombre de pie es un hombre cayendo
                q = m[i]
                gi = lambda f: np.array([[np.cos(f), -np.sin(f)], [np.sin(f), np.cos(f)]])               # (fila · M: gira −f en pantalla)
                P = L_.cinturas(t)[i] + (Pp @ gi(self.fi * q)) * (1 - q) + (Pc @ gi(-self.fi * (1 - q))) * q
                s = lambda k: pie[k][par] * (1 - q) + caen[k] * q
                out.append(haz(P, s('w0'), s('c0'), w1=s('w1'), c1=s('c1'), sem=caen['sem'], seco=.3))
        return une(*out)

    def corre(self, t):
        """los seguimos en la caída: es la ladera la que sube, cada vez más deprisa"""
        x = max(t - 26.5, 0)
        s = 330 * x ** 2.5 * U
        v = 825 * x ** 1.5 * U
        if not hasattr(self, 'surcos'):
            g = rng(77)
            n = 2600
            n_ = np.array((-BAJA[1], BAJA[0]))
            k = g.gamma(1.1, 120, n) * U + 4
            self.surcos = g.random(n) * 2600 - 200, k, g.uniform(.6, 1.35, n), g.uniform(.4, 1.5, n), n_, g.random(n)
        z, k, ve, w, n_, az = self.surcos
        z = (z - s * ve) % 2600 - 200
        p = L_.CINTURAS[2] - BAJA * 1300 + BAJA * z[:, None] + n_ * (k + 16 * U)[:, None]
        vis = az < min(1, x / 1.6) * .95
        p, k, ve, w = p[vis], k[vis], ve[vis], w[vis]
        if not len(p):
            return None
        L = (14 + v * ve / 30 * 1.3)[:, None, None] * BAJA * np.linspace(-.5, .5, 4)[:, None]
        lu = np.exp(-k / (190 * U))[:, None]
        return haz(p[:, None] + L, w * 3.4 * U, c_(34, 46, 74) + (c_(176, 196, 222) - c_(34, 46, 74)) * lu * np.clip(.55 + .5 * np.sin(k * 7.7), .15, 1)[:, None], sem=np.arange(len(p)) * 5, seco=.55)

    def estela(self, i):
        t0 = L_.TIRON[i] - .02
        cin = lambda t: np.stack([L_.CINTURAS[i] + L_.cuerpos(x)[i] for x in t])
        n_ = np.array((BAJA[1], -BAJA[0]))
        return Viento(int(420 * (30 - t0)), lambda g, n, t: cin(t) + BAJA * g.uniform(-60, 60, n)[:, None] - n_ * g.uniform(14, 30, n)[:, None],
                      lambda g, n, p: -BAJA * g.uniform(120, 900, n)[:, None] + n_ * g.gamma(1.6, 70, n)[:, None], (.25, .8), 3.4, (178, 195, 218), t0, 30.0, 40 + i, largo=.022, turb=10, cae=160, seco=.6)


# ================================================================== 6 · la cuerda
class Cuerda(Escena):
    clave = 'cuerda'

    def prepara(self):
        e = self.est
        L = Lamina('cuerda', hace('cuerda'), lambda: e.C)
        self.cortes = [(self.a - .001, L.ac)]
        pi = np.array((.353, .761)) * (W, H)
        c = centros(L.r)
        el = en_mapa(L.reg, c) == 5
        TE = L_.TENSA

        def onda(x, y):
            d = np.minimum(np.hypot(x - pi[0], y - pi[1]), .55 * cerca(x, y, TE)[0] + 260)
            return 30.0 + .00066 * d
        t1 = frente(L.r, onda, .60, seed=17)
        t2 = frente(L.r, lambda x, y: 30.03 + .00042 * np.hypot(x - pi[0], y - pi[1]), .60, seed=18)
        t = np.where(el, t2, t1)
        self.actos = [Acto(L.r, t), brisa(L, (L.reg != 5) & (cv2.dilate((L.reg == 5).astype(np.uint8), np.ones((25, 25), np.uint8)) == 0) & (self.lejos_cuerda()), 32.0, 35.4, (60, 20), 2200, seed=6)]
        # los cinco se frenan en seco; la onda, al llegar, se los lleva
        G = Lamina('cinco', None, None)
        m = cv2.dilate((G.I > 0).astype(np.uint8), np.ones((5, 5), np.uint8))
        i = np.clip(G.r['P'].astype(int), 0, (W - 1, H - 1))
        self.g5 = elige(G.r, np.flatnonzero(np.add.reduceat(m[i[:, 1], i[:, 0]].astype(float), G.r['ini']) >= .85 * G.r['cnt']))
        c5 = centros(self.g5) + 165.0 * BAJA
        self.t5 = onda(*c5.T) + .10

        def quietos(t):
            s = t - 30.0
            return mueve(elige(self.g5, np.flatnonzero(self.t5 > t)), lambda P: P + BAJA * (165.0 + 16 * U * np.exp(-8 * s) * np.sin(34 * s)))
        self.vuelos.append(Pasa(quietos, 30.0, 31.2))
        # el hielo que salta del piolet
        self.vuelos.append(Viento(420, lambda g, n, t: pi + g.normal(0, 9, (n, 2)), lambda g, n, p: (lambda a, v: np.c_[np.cos(a) * v, np.sin(a) * v])(g.uniform(-3.0, .35, n), g.gamma(2.0, 260, n)), (.3, 1.0), 4.6, (214, 226, 240), 30.0, 30.14, 19, largo=.012, turb=5, cae=900, seco=.3))
        self.vuelos.append(ventisca(1000, 29.3, 35.6, 20, ang=.30))
        self.vuelos.append(ventisca(330, 29.3, 35.6, 21, v=(1700, 2900), color=(206, 218, 233), ancho=4.2, ang=.30, largo=.03))

    @staticmethod
    def lejos_cuerda():
        m = np.ones((H, W), np.uint8)
        cv2.polylines(m, [L_.TENSA.astype(np.int32)], False, 0, 46)
        return m > 0

    def golpe(self, t):
        return temblor(t, 30.0, 15)


# ================================================================== 7 · la repisa
class Repisa(Escena):
    clave = 'repisa'
    A = 35.12

    def prepara(self):
        e, g = self.est, rng(22)
        # el alud: una nube que hierve desde abajo a la derecha y sube por la cuerda
        ctx = Ctx(W, H, 77)
        bo = np.clip(.5 + 1.1 * (ctx.fbm(3.0, 5) - .5) + .7 * (.5 - np.abs(ctx.fbm(2.0, 4, kind='billow') - .5)) - .2, 0, 1)
        TE = L_.TENSA
        s_ = np.linspace(0, 1, len(TE))

        def nube(x, y):
            i = np.clip(x.astype(int), 0, W - 1), np.clip(y.astype(int), 0, H - 1)
            f = np.maximum((1.0 - x / W) * .62 + (1 - y / H) * .55, 0)
            return self.A + .10 + 1.02 * f ** 1.15 - .26 * (bo[i[1], i[0]] - .5)
        al, ta = [], []
        for an, sd, dt in ((74, 1, 0), (46, 2, .07), (30, 3, .15)):
            P, w, _ = barrido(an, seed=sd)
            m = P[:, 2]
            i = np.clip(m[:, 1].astype(int), 0, H - 1), np.clip(m[:, 0].astype(int), 0, W - 1)
            k = np.clip(bo[i] * 1.1 - .1 + g.normal(0, .07, len(w)), 0, 1)[:, None]
            col = c_(120, 140, 170) + (c_(226, 234, 243) - c_(120, 140, 170)) * k
            q = m[:, None]
            ang = 2.6 * (bo[i] - .5) - .5                                                        # la nube se enrosca
            P = q + (P - q) @ np.array([[1, 0], [0, 1]]) * 1.0
            R = np.stack([np.stack([np.cos(ang), -np.sin(ang)], -1), np.stack([np.sin(ang), np.cos(ang)], -1)], 1)
            P = q + np.einsum('nij,nkj->nki', R, P - q)
            al.append(haz(P, w, col, sem=np.arange(len(w)) * 13 + sd, seco=.35))
            ta.append(nube(*m.T) + dt + g.normal(0, .02, len(w)))
        # la cuerda la borra de abajo arriba; un palmo aguanta
        self.alud = Acto(une(*al), np.concatenate(ta))
        self.actos = [self.alud]
        self.vuelos.append(Viento(1500, lambda g, n, t: (lambda x: np.c_[x, H * (1 - ((np.clip(t - self.A, 0, 2) / 1.02) - (1 - x / W) * .62) / .55) + g.normal(0, 40, n)])(g.uniform(-.05, 1.05, n) * W), lambda g, n, p: np.c_[-g.uniform(60, 520, n), -g.uniform(60, 520, n)],
                                  (.25, .8), 15, (208, 219, 233), self.A, self.A + 1.35, 23, largo=.035, turb=34, cae=500, seco=.80))
        self.vuelos.append(Viento(2600, lambda g, n, t: (lambda x: np.c_[x, H * (1 - ((np.clip(t - self.A, 0, 2) / 1.02) - (1 - x / W) * .62) / .55) + g.normal(-20, 50, n)])(g.uniform(-.05, 1.05, n) * W), lambda g, n, p: np.c_[-g.uniform(60, 760, n), -g.uniform(60, 760, n)],
                                  (.25, .9), 4.5, (226, 234, 243), self.A, self.A + 1.35, 24, largo=.03, turb=20, cae=700, seco=.4))
        # y cae la noche: el cielo baja hasta la nieve, y en la nieve quedan dos
        L = Lamina('repisa', hace('repisa'), self.con_todo(self.alud))
        self.cortes = [(self.a - .001, ('liso', L.ac)), (36.0, L.ac)]
        c = centros(L.r)
        i = en_mapa(L.I, c)
        noche = lambda x, y: np.maximum(36.30 + .55 * y / (.4 * H) + .22 * np.abs(x / W - .35), nube(x, y) + .22)       # la noche espera a que el alud acabe de pasar
        t = np.where(i == 0, frente(L.r, noche, .60, seed=24),
                     np.where(i == 3, frente(L.r, lambda x, y: 36.72 + .55 * np.clip((y / H - .33) / .67, 0, 1) + .25 * np.abs(x / W - .4), .75, seed=25),
                              frente(L.r, lambda x, y: 37.05 + .55 * np.hypot((x / W - .36) * 1.4, y / H - .30), .80, seed=26)))
        P, w, _ = barrido(38, seed=27)                                                            # los bordes del cielo, donde el pincel no llega: una mano ancha debajo
        x, y = P[:, 2].T
        q = (y < .33 * H) & (en_mapa(cv2.erode((L.I == 0).astype(np.uint8), np.ones((61, 61), np.uint8), borderValue=1), np.c_[x, y]) > 0) & ((y < 90) | (x < 90) | (x > W - 90))
        fo = blur(L.T.astype(F32), 20)
        k = np.flatnonzero((i == 0) & (L.r['fase'] <= 3) & (L.r['w0'] > 6) & (L.r['c0'].mean(1) > 50) & (c[:, 1] < .33 * H))        # ninguna estrella se pinta con brocha
        L.r['c0'][k] = L.r['c1'][k] = en_mapa(blur(np.minimum(L.T.astype(F32), 60), 20), c[k])
        self.actos.append(Acto(haz(P[q], w[q] * 1.2, en_mapa(fo, np.c_[x, y])[q] * .9, sem=np.flatnonzero(q) * 3, seco=.12), noche(x, y)[q] - .02))
        self.actos.append(Acto(L.r, t))
        self.L = L
        # las estrellas, que giran: el único reloj que hay allí arriba
        s = lum(L.T.astype(F32))
        cie = cv2.erode((L.I == 0).astype(np.uint8), np.ones((9, 9), np.uint8))
        pk = (s > 105) & (cie > 0) & (s == cv2.dilate(s, np.ones((9, 9), np.uint8)))
        y, x = np.nonzero(pk)
        o = g.permutation(len(x))[:430]
        x, y = x[o].astype(float), y[o].astype(float)
        self.polo = np.array((1.02 * W, -.30 * H))
        d = np.c_[x, y] - self.polo
        self.ra, self.th = np.hypot(*d.T), np.arctan2(d[:, 1], d[:, 0])
        self.br, self.cie = g.uniform(.25, 1, len(x)) ** 1.6, cie
        self.vuelos.append(Pasa(self.estrellas, 40.5, 47.19))
        e_ = self.estrellas(47.2)
        self.actos.append(Acto(e_, np.full(len(e_['cnt']), 47.2)))                                     # el rastro se queda: es lo que va a girar
        # la escarcha se les va posando encima
        fi = L.I == 1
        blanca = fi & (s > 128) & (np.arange(H)[:, None] > 0)
        cerca_ = cv2.dilate(blanca.astype(np.uint8), np.ones((19, 19), np.uint8)) & cv2.erode(fi.astype(np.uint8), np.ones((5, 5), np.uint8))
        caras = np.zeros((H, W), np.uint8)
        for k in ('bonatti_cara', 'mehdi_cara'):
            p = L_._re[k]
            cv2.ellipse(caras, (int(p[0]), int(p[1] + 26)), (58, 78), 0, 0, 360, 1, -1)
        y, x = np.nonzero(cerca_ & (caras == 0))
        n = 13000
        k = g.integers(0, len(x), n)
        p = np.c_[x[k], y[k]] + g.random((n, 2))
        a = g.normal(-.1, .9, n)
        an = g.gamma(3.0, .75, n) * U + .8
        l = (an * g.uniform(.2, .7, n))[:, None, None] * np.linspace(-1, 1, 3)[None, :, None] * np.stack([np.cos(a), np.sin(a)], -1)[:, None]
        lo = en_mapa(blur(L.T.astype(F32), 5), p)
        f = np.clip(g.beta(2.2, 1.6, n), .15, 1)[:, None]                                          # cada grano, a medio camino entre la tela y la nieve
        self.actos.append(Acto(haz(p[:, None] + l, an, lo + (c_(196, 212, 233) - lo) * f, sem=np.arange(n) * 5, seco=.4), np.sort(39.6 + 7.6 * g.random(n) ** .9)))
        self.actos.append(brisa(L, L.I == 3, 38.9, self.b, (30, -2), 1500, seed=7))
        # el viento barre el borde
        self.vuelos.append(Viento(700, lambda g, n, t: np.c_[g.uniform(-.2, 1.0, n) * W, (.335 + g.normal(0, .02, n)) * H], lambda g, n, p: np.c_[g.uniform(220, 560, n), g.uniform(-30, 26, n)], (.5, 1.3), 2.4, (132, 154, 188), 38.0, self.b, 27, largo=.05, turb=9))
        for k, f in (('bonatti_boca', 0), ('mehdi_boca', 1.7)):
            p = L_._re[k]
            self.vuelos.append(Viento(46, lambda g, n, t, p=p: p + g.normal(0, 4, (n, 2)), lambda g, n, p: np.c_[g.uniform(10, 90, n), g.uniform(-60, 6, n)], (.6, 1.2), 6.0, (92, 110, 142), 0, 0, 28, largo=.05, turb=8, seco=.9, puertas=[(x + f, .6, 1.0) for x in (39.0, 42.6, 46.0)]))

    def estrellas(self, t):
        q = float(smooth(40.5, 41.6, t)) * (t - 40.5) / 7.0
        if q < .004:
            return None
        n = 13
        ab = .36 * q
        k = np.linspace(0, 1, n)[None] * ab
        th = self.th[:, None] - k                                                               # alrededor de un punto que no se ve
        P = self.polo + np.stack([np.cos(th), np.sin(th)], -1) * self.ra[:, None, None]
        ok = np.ones(len(th), bool)
        i = P.astype(int)
        den = (i[..., 0] >= 0) & (i[..., 0] < W) & (i[..., 1] >= 0) & (i[..., 1] < H)
        z = np.zeros(den.shape, bool)
        z[den] = self.cie[i[..., 1][den], i[..., 0][den]] > 0
        # tramos de tres puntos, para que el arco se corte donde empieza la nieve o una cabeza
        s = np.stack([P[:, j:j + 5] for j in range(0, n - 4, 2)], 1)
        v = np.stack([z[:, j:j + 5].all(1) for j in range(0, n - 4, 2)], 1)
        m = s.shape[1]
        b = np.repeat(self.br[:, None], m, 1) * np.linspace(.45, 1, m)[None]
        s, b, v = s.reshape(-1, 5, 2), b.reshape(-1), v.reshape(-1)
        v &= ok.repeat(m)
        col = c_(20, 28, 48) + (c_(168, 186, 214) - c_(20, 28, 48)) * b[v][:, None]
        return haz(s[v], (1.0 + .9 * b[v]) * U, col, sem=np.flatnonzero(v) * 3, seco=.35)


# ================================================================== 8 · el serac
class Serac(Escena):
    clave = 'serac'
    CAE, TOCA = 54.70, 55.0

    def prepara(self):
        e, g = self.est, rng(30)
        A = e.limpio()
        L = Lamina('serac', hace('serac'), lambda: e.C)
        self.cortes = [(self.a - .001, L.ac)]
        self.L = L
        self.cable = L_.fija()
        # el mundo gira: la primera pasada son los trazos de la repisa, llevados noventa grados alrededor de la línea
        n = L.n1
        c = centros(L.r)
        pv, p1 = L_.deLabio().mean(0), self.cable.mean(0)
        d = c[:n] - p1
        pa = pv + np.c_[-d[:, 1], d[:, 0]] * .92                                                # a → b: menos noventa grados
        F = arranca(A, n, pos=np.clip(pa, 1, (W - 2, H - 2)), ancho=19, largo=80, seed=31)
        tl = 47.98 + .16 * np.hypot(*d.T) / 1200 + .06 * fila(L.r)[:n]
        t = frente(L.r, lambda x, y: 48.02 + .55 * np.hypot(x - p1[0], y - p1[1]) / 1200, .85, seed=32)
        t[:n] = tl

        def ruta(k, q, a, b):
            w = -np.pi / 2 * q
            o = pv + (p1 - pv) * q[:, None]
            r = (a - pv)
            k_ = (1 + (1 / .92 - 1) * q)[:, None]
            r = np.c_[r[:, 0] * np.cos(w) - r[:, 1] * np.sin(w), r[:, 0] * np.sin(w) + r[:, 1] * np.cos(w)] * k_
            f = smooth(.85, 1.0, q)[:, None]
            return (o + r) * (1 - f) + b * f
        F = (np.clip(pa, -400, (W + 400, H + 400))[:, None] + (F[0] - F[0].mean(1, keepdims=True)), F[1], F[2])
        self.vuelos.append(Vuelo(L.r, 0, n, t, .66, F, ruta, ease=lambda q: vaiven(q, 2.4), estela=.5, alinea=.6))
        self.actos = [Acto(L.r, t)]
        # ---- el bloque
        blo = np.zeros((H, W), bool)
        blo[escenarios.bloque(W, H)] = True
        gr = cv2.dilate(blo.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        R = Lamina('serac_roto', hace('serac', roto=True), self.con_todo(self.actos[0]), solo=lambda I: gr)
        self.actos.append(Acto(R.r, np.linspace(self.CAE - .06, self.CAE - .012, len(R.r['cnt']))))
        self.vuelos.append(Pasa(self.linea_fija, 48.0, 56.2))
        q = np.flatnonzero(en_mapa(blo, c) & (L.r['fase'] >= 2))
        q = q[np.argsort(L.r['fase'][q], kind='stable')]
        r = elige(L.r, q)
        cb = c[q]
        ce = np.array([cb[g.integers(0, len(cb))] for _ in range(9)])
        for _ in range(6):
            k = np.argmin(((cb[:, None] - ce[None]) ** 2).sum(-1), 1)
            ce = np.array([cb[k == j].mean(0) if (k == j).any() else ce[j] for j in range(9)])
        m = cb.mean(0)
        self.trozos = [(elige(r, np.flatnonzero(k == j)), ce[j], (ce[j] - m), g.normal(0, 1.5), g.uniform(.85, 1.2)) for j in range(9)]
        self.pie = cb[:, 1].max()
        self.m = m
        self.vuelos.append(Pasa(self.cae_bloque, self.CAE - .05, 56.0))
        # antes: el muro avisa. Una grieta en el 52, otra más cerca, y polvo de hielo
        co, _ = cv2.findContours(blo.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        co = max(co, key=len)[:, 0].astype(float)
        i0 = int(np.argmin(co[:, 1]))
        co = np.roll(co, -i0, 0)
        for lado, ta, tb, f in ((1, 52.0, 52.32, .34), (-1, 53.25, 53.5, .33), (1, 54.05, 54.25, .62)):
            l = co[::lado][:int(len(co) * f)]
            l = np.stack([np.convolve(np.pad(l[:, j], 6, mode='edge'), np.ones(13) / 13, 'valid') for j in range(2)], -1)
            l = L_.equi(l, 260) + g.normal(0, 1.2, (260, 2))
            tr = np.stack([l[j:j + 9] for j in range(0, 251, 5)])
            x = np.linspace(0, 1, len(tr))
            tt = ta + (tb - ta) * x ** .6
            for dx, w, col in ((2.5, 5.0, c_(142, 170, 206)), (0, 6.5, c_(5, 8, 17))):
                self.actos.append(Acto(haz(tr + dx, w * U * (1.15 - .6 * x), col, sem=np.arange(len(tr)) * 3, seco=.2), tt + .01))
            self.vuelos.append(Viento(70, lambda g, n, t, l=l: l[g.integers(0, len(l), n)], lambda g, n, p: np.c_[g.normal(0, 14, n), g.uniform(30, 120, n)], (.6, 1.4), 2.6, (150, 174, 206), ta, ta + .7, int(ta * 10), largo=.02, turb=5, cae=700))
        # el golpe: hielo en polvo
        pe = self.cable[-1]
        for n_, an, co, vm, se, sd, la in ((520, 44, (92, 114, 150), 1.0, .93, 33, .030), (900, 15, (142, 166, 200), 1.25, .84, 34, .022), (4200, 3.6, (184, 204, 228), 1.6, .3, 35, .014)):
            self.vuelos.append(Viento(n_, lambda g, n, t: np.c_[pe[0] + g.normal(0, 100, n), pe[1] + 30 + g.uniform(-60, 110, n) + 560 * np.clip(t - 55, 0, 1)],
                                      lambda g, n, p, vm=vm: np.c_[(p[:, 0] - pe[0]) * g.uniform(.6, 4.2, n) * vm + g.normal(0, 150, n), g.uniform(-420, 420, n) * vm], (.45, 1.35), an, co, self.TOCA - .02, 55.8, sd, largo=la, turb=46, cae=650, seco=se))
        self.cortes.append((55.52, ('liso', L.ac)))
        # y después, el muro entero se descuelga: la pintura cae y queda la tela, casi negra
        B = e.limpio  # noqa: F841 (el color de lo que cae se toma del cuadro, no de la foto)
        P, w, col = barrido(40, seed=34)
        ne = c_(15, 18, 28)
        x, y = P[:, 2].T
        cae_ = 55.62 + 1.05 * np.clip(y / H, 0, 1) + .30 * ruido1d(np.clip(x / W, 0, 1), 7, 5) + .16 * g.random(len(w))
        lim = haz(P, w * 1.15, ne + (col - ne) * .22, sem=np.arange(len(w)) * 3, seco=.18)
        self.actos.append(Acto(lim, cae_))
        P2, w2, _ = barrido(26, seed=35)
        x2, y2 = P2[:, 2].T
        self.actos.append(Acto(haz(P2, w2 * 1.2, ne + g.normal(0, 2.2, (len(w2), 1)), sem=np.arange(len(w2)) * 7, seco=.12), 55.85 + 1.05 * np.clip(y2 / H, 0, 1) + .30 * ruido1d(np.clip(x2 / W, 0, 1), 7, 5) + .3 * g.random(len(w2))))
        k = g.choice(len(c), 5200, p=(w_ := np.where(L.r['fase'] <= 3, 1.0, .15)) / w_.sum())
        k = k[~en_mapa(blo, c[k])]
        self.sue = elige(L.r, k)
        ck = c[k]
        self.ts = 55.58 + 1.05 * np.clip(ck[:, 1] / H, 0, 1) + .30 * ruido1d(np.clip(ck[:, 0] / W, 0, 1), 7, 5) + .10 * g.random(len(k))
        self.gi, self.ck, self.ve = g.normal(0, 1.8, len(k)), ck, g.uniform(.7, 1.25, len(k))
        self.vuelos.append(Pasa(self.descuelga, 55.5, 58.0))

    def con_linea(self, t):
        return t < 48.0

    def descuelga(self, t):
        s = t - self.ts
        k = np.flatnonzero((s > 0) & (s < .85))
        if not len(k):
            return None
        r = elige(self.sue, k)
        z = np.repeat(s[k], r['cnt'])
        a = np.repeat(self.gi[k] * s[k] ** 1.3, r['cnt'])
        o = np.repeat(self.ck[k], r['cnt'], 0)
        d = r['P'] - o
        ca, sa = np.cos(a), np.sin(a)
        r['P'] = (o + np.c_[d[:, 0] * ca - d[:, 1] * sa, d[:, 0] * sa + d[:, 1] * ca] + np.c_[0 * z, 1350 * U * z ** 2 * np.repeat(self.ve[k], r['cnt'])]).astype(F32)
        f = np.clip(1.05 - s[k] / .85, 0, 1)
        r['w0'], r['w1'] = r['w0'] * f, r['w1'] * f
        return r

    # ---- la cuerda fija y los que suben
    NF = 12

    def linea_fija(self, t):
        q = self.cable
        out = []
        s_cor = .86                                                                             # por dónde la corta el hielo
        if t < self.TOCA:
            vib = np.exp(-(t - 52.0) * 5) * np.sin((t - 52) * 60) * 5 if t > 52 else 0
            out.append(L_.trazo(q + np.c_[vib * np.sin(np.pi * L_.S_), 0 * L_.S_], 5.4 * U, trenza=False, sem=900))
        else:                                                                                    # se afloja y se va por abajo
            s = t - self.TOCA
            l = q[:int(s_cor * len(q))]
            x = np.linspace(0, 1, len(l))
            on = 90 * U * smooth(0, .35, s) * np.sin(7 * x + 9 * s) * x
            l = l + np.c_[on - 60 * s * x, 1500 * U * s ** 2 * (.35 + .65 * x) + 0 * x]
            if s < 1.1:
                out.append(L_.trazo(l, 5.4 * U, trenza=False, sem=900))
        # las luces: se encienden de abajo arriba y siguen subiendo, muy despacio
        for i in range(self.NF):
            on = 48.15 + .17 * i
            if t < on or t > self.TOCA + .06 + .02 * (i % 4):
                continue
            f = .13 + .66 * (i / (self.NF - 1)) ** .92 + .0052 * (min(t, 54.6) - 48.0) + .010 * np.sin(5 * i)
            p = q[int(np.clip(f, 0, .985) * (len(q) - 1))]
            b = float(smooth(0, .16, t - on)) * (1 + .7 * np.exp(-(t - on) * 5)) * (.92 + .08 * np.sin(17 * t + 5 * i))
            hal = [p + (-3, 0), p, p + (3, 0)]
            for w, c, se in ((44, c_(48, 66, 102), .955), (24, c_(74, 100, 144), .90), (14, c_(136, 162, 200), .70), (7.5, c_(240, 246, 252), .1)):
                out.append(haz(np.array([hal]), w * U * b, c, sem=np.array([i * 13 + 5]), seco=se))
        return une(*out)

    def cae_bloque(self, t):
        s = max(t - self.CAE, 0)
        ca = 2 * (self.cable[-1][1] + 60 - self.pie) / (self.TOCA - self.CAE) ** 2
        y = .5 * ca * s ** 2
        u = max(t - self.TOCA, 0)
        out = []
        for r, ce, d, gi, ve in self.trozos:
            yy = y if u == 0 else .5 * ca * (self.TOCA - self.CAE) ** 2 + ve * (900 * u + 1500 * u ** 2) * U
            off = np.array((d[0] * 2.4 * u, yy + d[1] * 1.6 * u))
            if ce[1] + off[1] > H + 260:
                continue
            a = .05 * s / .3 + gi * u * 1.5
            c_a, s_a = np.cos(a), np.sin(a)
            M = np.array([[c_a, s_a], [-s_a, c_a]])
            pv = self.m if u == 0 else ce
            out.append(mueve(r, lambda P, M=M, pv=pv, off=off: (P - pv) @ M + pv + off))
        return une(*out)

    def golpe(self, t):
        if t < 53:
            return temblor(t, 52.0, 4)
        if t < 54:
            return temblor(t, 53.25, 5)
        return temblor(t, self.TOCA, 24, 4.2, 9)


# ================================================================== 9 · los diez, de lejos
_dl = L_._pts('diez_lejos')
ORDEN_LEJOS = [9, 8, 7, 6, 0, 1, 2, 3, 4, 5]                    # de izquierda a derecha


class DiezLejos(Escena):
    clave = 'diez_lejos'
    LUCES = 58.0 + np.arange(10) * .155

    def prepara(self):
        e, g = self.est, rng(40)
        L = Lamina('seis', hace('diez_lejos', llegan=False), lambda: e.C)
        self.cortes = [(self.a - .001, L.ac)]
        izq = np.arange(W)[None] < .47 * W
        G = Lamina('diez_lejos', hace('diez_lejos'), lambda: self.con_todo(Acto(L.r, np.arange(len(L.r['cnt']))))(), solo=lambda I: (cv2.dilate((I == 1).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & izq)
        # dónde está cada uno: el centro de su figura, no el de su cabeza
        self.p = []
        for k in ORDEN_LEJOS:
            q = _dl[f'p{k}']
            y, x = np.nonzero(G.I == 1)
            m = (np.abs(x - q[0]) < 62) & (y > q[1] - 60) & (y < q[1] + 190)
            self.p.append((x[m].mean(), y[m].mean()))
        self.p = np.array(self.p)
        # los cuatro que faltan van llegando
        m = cv2.dilate(((G.I == 1) & izq).astype(np.uint8), np.ones((5, 5), np.uint8))
        i = np.clip(G.r['P'].astype(int), 0, (W - 1, H - 1))
        r = elige(G.r, np.flatnonzero(np.add.reduceat(m[i[:, 1], i[:, 0]].astype(float), G.r['ini']) >= .85 * G.r['cnt']))
        qn = np.argmin(np.abs(centros(r)[:, None, 0] - self.p[None, :4, 0]), 1)
        self.suben = []
        for k in range(4):
            q = np.flatnonzero(qn == k)
            q = q[np.argsort(r['fase'][q], kind='stable')]
            d = self.p[k + 1] - self.p[k]
            self.suben.append((elige(r, q), d / np.hypot(*d)))
        self.vuelos.append(Pasa(self.llegan, 59.2, (corte('diez_lejos')[1] - 1.5) / FPS))
        c = centros(L.r)
        i = en_mapa(L.I, c)
        donde = np.array([self.p[k] + (self.anda(k, 0) if k < 4 else 0) for k in range(10)])
        campo = lambda x, y: 59.45 + .00105 * cerca(x, y, donde)[0]
        t = frente(L.r, campo, .80, seed=41)
        t = np.where(i == 1, frente(L.r, lambda x, y: 59.25 + .0042 * cerca(x, y, donde)[0], .75, seed=42), t)
        self.actos = [Acto(L.r, t), brisa(L, L.I != 1, 62.0, self.b, (34, -6), 1900, seed=8)]
        self.donde = donde
        u_ = (corte('diez_lejos')[1] - 1) / FPS                                                      # en el último fotograma pasan a ser cuadro: de ahí sale el siguiente
        r = self.llegan(u_)
        self.actos.append(Acto(r, np.full(len(r['cnt']), u_ - .001)))
        self.vuelos.append(Pasa(self.luces, 58.0, 60.3))
        # nieve encendida que el viento levanta de la arista
        ar = np.array([(.0, .98), (.16, .87), (.32, .745), (.42, .66), (.55, .628), (.72, .60), (.88, .595), (1.0, .575)]) * (W, H)
        ar = L_.equi(ar, 300)
        self.vuelos.append(Viento(900, lambda g, n, t: ar[g.integers(0, 300, n)] + g.normal(0, 5, (n, 2)), lambda g, n, p: np.c_[g.uniform(90, 330, n), g.uniform(-80, 6, n)], (.6, 1.6), 2.8, (248, 206, 160), 61.0, self.b, 43, largo=.04, turb=13))

    def con_linea(self, t):
        return False

    def anda(self, k, t):
        """paso a paso, cada uno al suyo: suben, se paran a respirar y vuelven a subir"""
        x = np.clip((t - 61.3 - .23 * k) / .90, 0, 5)
        f = np.clip((x - np.floor(x)) / .58, 0, 1)
        z = np.floor(x) + float(vaiven(f, 2.3))
        return self.suben[k][1] * (18.0 * U * z - 36 * U) + np.array((0, -3.4 * U * np.sin(np.pi * f)))

    def llegan(self, t):
        out = []
        for k, (r, _) in enumerate(self.suben):
            n = int(len(r['cnt']) * float(np.clip((t - 59.35 - .05 * k) / 1.15, 0, 1)) ** 1.2)
            if n:
                d = self.anda(k, t)
                out.append(mueve(primeros(r, n), lambda P, d=d: P + d))
        return une(*out)

    def luces(self, t):
        """diez trazos tibios en lo negro"""
        out = []
        ap = float(smooth(60.3, 59.55, t))
        for i, t0 in enumerate(self.LUCES):
            s = t - t0
            if s < 0:
                continue
            h = 34 * U * float(pasa(s / .28, .25))
            p = self.donde[i]
            y = np.linspace(-1, 1, 6)
            P = p + np.c_[2.2 * np.sin(2.4 * y + i), y * h]
            br = 1 + .8 * np.exp(-s * 5)
            for w, c, se in ((40, c_(70, 42, 28), .93), (19, c_(196, 112, 62), .65), (9.5, c_(255, 206, 146), .1)):
                out.append(haz(P[None], w * U * ap * min(br, 1.5), np.clip(c * br, 0, 255), sem=np.array([i * 7 + 3]), seco=se))
        return une(*out)


# ================================================================== 10 · los diez
_dc = {k: np.array((W - v[0], v[1] + .065 * H)) for k, v in L_._pts('diez').items()}
CARAS = np.array(sorted([_dc[f'cara{i}'] for i in range(10)], key=lambda p: p[0]))


class Diez(Escena):
    clave = 'diez'
    SUBE = (69.35, 70.40)

    def altura(self, t):
        """el último paso, todos a la vez: tres apoyos y arriba"""
        q = np.clip((t - self.SUBE[0]) / (self.SUBE[1] - self.SUBE[0]), 0, 1)
        return 96.0 * U * (1 - float(vaiven(q, 2.2))) - 5 * U * float(np.sin(np.pi * q) * np.sin(3 * np.pi * q))

    def prepara(self):
        e, g = self.est, rng(50)
        A = e.limpio()
        F = Lamina('cima', hace('diez', con_gente=False), lambda: e.C)
        self.cortes = [(self.a - .001, F.ac)]
        ce = np.array((.66, .46)) * (W, H)
        t = frente(F.r, lambda x, y: 66.18 + .00058 * np.hypot(x - ce[0], y - ce[1]), .55, seed=51)
        self.actos = [Acto(F.r, t), brisa(F, F.I != 3, 68.2, 70.38, (30, -5), 1500, seed=9)]
        # la montaña se abre desde ellos: la primera pasada viene de más cerca de cada uno
        n = F.n1
        cf = centros(F.r)[:n]
        fA = arranca(A, n, pos=np.clip(ce + (cf - ce) * .55, 1, (W - 2, H - 2)), ancho=12, largo=50, seed=52)
        o = np.argsort(t[:n], kind='stable')
        self.vuelos.append(Vuelo(elige(F.r, o), 0, n, t[:n][o], .40, tuple(x[o] for x in fA), lambda k, q, a, b: a + (b - a) * q[:, None], ease=lambda q: vaiven(q, 2.0), estela=.8))
        G = Lamina('diez', hace('diez'), self.con_todo(self.actos[0]), solo=lambda I: cv2.dilate((I == 1).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
        self.actos.append(brisa(F, (F.I != 3) & (cv2.dilate((G.I == 1).astype(np.uint8), np.ones((15, 15), np.uint8)) == 0), 70.45, self.b, (30, -5), 1100, seed=10))
        m = cv2.dilate((G.I == 1).astype(np.uint8), np.ones((7, 7), np.uint8))
        i = np.clip(G.r['P'].astype(int), 0, (W - 1, H - 1))
        G.r = elige(G.r, np.flatnonzero(np.add.reduceat(m[i[:, 1], i[:, 0]].astype(float), G.r['ini']) >= .85 * G.r['cnt']))
        cg = centros(G.r)
        qn = np.argmin(np.abs(cg[:, None, 0] - CARAS[None, :, 0]), 1)
        d = np.hypot((cg[:, 0] - CARAS[qn, 0]) * 1.2, cg[:, 1] - CARAS[qn, 1])
        tg = 66.46 + .035 * np.abs(qn - 4.5) + .0016 * d + .85 * np.array([OFF.get(k, 1.4) for k in range(9)])[G.r['fase']] + .05 * g.random(len(d)) + .3 * (G.r['fase'] >= 4) * g.random(len(d)) ** 1.5
        o = np.argsort(tg, kind='stable')
        self.gente, self.tg = elige(G.r, o), tg[o]
        self.G = G
        # la nieve de delante, para que suban por detrás de ella
        y0 = np.where(F.I == 3, np.arange(H)[:, None], H).min(0)
        cs = centros(F.r)
        yb = y0[np.clip(cs[:, 0].astype(int), 0, W - 1)]
        k = np.flatnonzero((en_mapa(F.I, cs) == 3) & (cs[:, 1] < yb + 125 * U) & (F.r['fase'] <= 5))
        k = k[np.argsort(F.r['fase'][k], kind='stable')]
        nieve = elige(F.r, k)
        # el pincel ancho se sale del borde: solo lo que cae entero dentro de la nieve
        i = np.clip(nieve['P'].astype(int), 0, (W - 1, H - 1))
        dn = cv2.distanceTransform((F.I == 3).astype(np.uint8), cv2.DIST_L2, 5)
        k = np.minimum.reduceat(dn[i[:, 1], i[:, 0]], nieve['ini']) > .30 * nieve['w0']
        self.nieve = elige(nieve, np.flatnonzero(k))
        # al llegar arriba dejan de moverse: pasan a ser cuadro
        self.actos.append(Acto(self.gente, np.linspace(70.402, 70.42, len(o))))
        self.actos.append(Acto(self.nieve, np.linspace(70.421, 70.43, len(self.nieve['cnt']))))
        self.vuelos.append(Pasa(self.suben, self.a, 70.401))
        self.vuelos.append(Viento(900, lambda g, n, t: np.c_[g.uniform(-.1, 1.0, n) * W, (.86 + g.normal(0, .02, n)) * H], lambda g, n, p: np.c_[-g.uniform(90, 300, n), g.uniform(-110, 4, n)], (.6, 1.8), 2.8, (250, 212, 168), 67.6, self.b, 53, largo=.04, turb=16))
        self.vuelos.append(Viento(260, lambda g, n, t: np.c_[g.uniform(0, 1.0, n) * W, g.uniform(.15, .8, n) * H], lambda g, n, p: np.c_[-g.uniform(20, 90, n), g.uniform(-26, 30, n)], (1.0, 2.6), 3.4, (255, 220, 170), 70.4, self.b, 54, largo=.02, turb=20))

    def con_linea(self, t):
        return False

    def suben(self, t):
        n = int(np.searchsorted(self.tg, t, 'right'))
        if not n:
            return None
        d = self.altura(t)
        cr = float(sale((t - 66.1) / 1.1, 2.4))
        # salen siendo los de lejos: pequeños y juntos, y crecen cada uno hacia su sitio
        r = primeros(self.gente, n)
        m = int(np.searchsorted(self.tg, 66.9, 'right'))
        return une(mueve(r, lambda P: P + (0, d)), self.nieve if t > 67.0 else None)


# ================================================================== 11 · la cuenta
def palote(a, b, w, c, seed=0, q=1.0, n=3):
    """un palote a tiza: baja con peso y levanta al final"""
    g = rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    if q <= .02:
        return None
    d = b - a
    L = np.hypot(*d) + 1e-6
    nn = np.array((-d[1], d[0])) / L
    s = np.linspace(0, q, 14)
    cu = g.normal(0, .012) * L
    P = a + d * s[:, None] + nn * (cu * np.sin(np.pi * s) + .010 * L * np.interp(s, np.linspace(0, 1, 6), g.normal(0, .5, 6)))[:, None]
    P = P + np.array((0, 0))
    k = [(1.0, 0, .30), (.62, .20, .55), (.55, -.22, .6)][:n]
    return une(*[haz((P + nn * of * w)[None], w * kk, np.asarray(c, F32) * (1 + .05 * j), w1=w * kk * .72, sem=np.array([seed * 31 + j]), seco=se) for j, (kk, of, se) in enumerate(k)])


class Cuenta(Escena):
    clave = 'cuenta'
    TIZA = c_(214, 223, 234)
    TACHA = 75.30

    def prepara(self):
        e, g = self.est, rng(60)
        self.A = e.limpio()
        # el calor se apaga desde los bordes: queda pared
        P, w, col = barrido(44, seed=61)
        x, y = P[:, 2].T
        ne = c_(17, 21, 32)
        ta = 73.40 + .62 * np.clip(1 - np.abs(x / W - .5) * 2, 0, 1) * .7 + .30 * np.abs(y / H - .62) + .12 * g.random(len(w))
        P2, w2, _ = barrido(26, seed=62)
        x2, y2 = P2[:, 2].T
        self.pared = Acto(une(haz(P, w * 1.1, ne + (col - ne) * .35, sem=np.arange(len(w)) * 3, seco=.2), haz(P2, w2 * 1.15, ne + g.normal(0, 3, (len(w2), 1)), sem=np.arange(len(w2)) * 7, seco=.15)),
                          np.r_[ta, 73.52 + .62 * np.clip(1 - np.abs(x2 / W - .5) * 2, 0, 1) * .7 + .30 * np.abs(y2 / H - .62) + .12 * g.random(len(w2))])
        self.actos = [self.pared]
        # los diez, que se quedan en un trazo cada uno
        G = Lamina('diez', None, None)
        q = np.flatnonzero((G.r['fase'] >= 2) & (G.r['fase'] <= 4))
        q = q[g.random(len(q)) < .50]
        q = q[np.argsort(G.r['fase'][q], kind='stable')]
        self.g = elige(G.r, q)
        c = centros(self.g)
        self.qn = np.argmin(np.abs(c[:, None, 0] - CARAS[None, :, 0]), 1)
        self.gx = np.repeat(CARAS[self.qn, 0], self.g['cnt'])
        self.gt = 73.32 + .30 * rng(64).random(len(self.g['cnt'])) ** .8                                # se sueltan del cuadro de uno en uno, no todos a la vez
        self.vuelos.append(Pasa(self.adelgazan, 73.30, 74.24))
        # dónde va cada palote después: cuatro se quedan en el centro; los otros seis, a sus placas
        self.cu = escenarios.cuentas(W, H)
        self.cen = self.cu[0]
        L = Lamina('memorial', hace('memorial'), self.con_todo(self.pared))
        self.cortes = [(self.a - .001, ('liso', L.ac)), (76.9, L.ac)]
        self.L = L
        p0 = self.cen[0].mean(0)
        t = frente(L.r, lambda x, y: 77.05 + .00135 * np.hypot(x - p0[0], y - p0[1]), .80, seed=63)
        self.actos += [Acto(L.r, t), brisa(L, L.I == 0, 79.6, self.b, (9, 2), 900, seed=10, jit=1.0, vv=2.0)]
        big = np.array([(1.12 * .5 + .072 * i, 0) for i in range(4)]) * W
        self.grande = [(np.array((.600 + .068 * i, .285 + .006 * (-1) ** i)) * (W, H), np.array((.597 + .068 * i, .700 + .008 * (-1) ** (i + 1))) * (W, H)) for i in range(4)] + [(np.array((.560, .610)) * (W, H), np.array((.850, .375)) * (W, H))]
        # las demás cuentas, cada vez más deprisa. En la fila de abajo, una por cada diez
        rest = self.cu[1:]
        n = len(rest)
        ini = 78.3 + 3.55 * (np.arange(n) / (n - 1)) ** .72
        self.otras = []
        fila_ = np.array([q.mean(0)[1] for q, _ in rest])
        for (qd, tr), t0, yy in zip(rest, ini, fila_):
            alto = np.hypot(*(tr[0][1] - tr[0][0]))
            if yy > .62 * H:
                rr = rng(int(qd[0, 0]))
                f = lambda a, b: (qd[0] * (1 - a) + qd[1] * a) * (1 - b) + (qd[3] * (1 - a) + qd[2] * a) * b
                tr = [(f(.11 + .082 * i + rr.normal(0, .005), .22 + rr.normal(0, .02)), f(.105 + .082 * i + rr.normal(0, .005), .80 + rr.normal(0, .02))) for i in range(10)] + [(f(.06, .68), f(.95, .32))]
            self.otras.append((tr, t0, .055 if len(tr) == 5 else .030))
        self.hechas = 0
        # se quedan pintadas
        regs, ts = [], []
        for j, (tr, t0, d) in enumerate(self.otras):
            for i, (a, b) in enumerate(tr):
                ul = i == len(tr) - 1
                r = palote(a, b, (6.0 if len(tr) == 5 else 4.6) * U * (1.15 if ul else 1), SENAL if ul else self.TIZA * .92, seed=j * 20 + i)
                regs.append(r)
                ts.append(np.full(len(r['cnt']), t0 + d * i + (.10 if ul else 0)))
        for i, (a, b) in enumerate(self.cen[1]):                                                       # y la del centro, cuando termina de encoger
            r = palote(a, b, 6.0 * U * (1.15 if i == 4 else 1), SENAL if i == 4 else self.TIZA * .92, seed=500 + i)
            regs.append(r)
            ts.append(np.full(len(r['cnt']), 79.6))
        self.actos.append(Acto(une(*regs), np.concatenate(ts)))
        self.vuelos.append(Pasa(self.palotes, 74.0, 79.63))
        self.vuelos.append(Viento(420, lambda g, n, t: np.c_[g.uniform(-.2, 1.0, n) * W, g.uniform(0, 1.0, n) * H], lambda g, n, p: np.c_[g.uniform(220, 640, n), g.uniform(-20, 70, n)], (.5, 1.3), 2.2, (164, 180, 204), 78.0, self.b, 64, largo=.03, turb=12))

    def con_linea(self, t):
        return False

    def adelgazan(self, t):
        q = float(vaiven((t - 73.32) / .80, 2.4))
        kx = 1 - .955 * q
        y0, y1 = .43 * H, .84 * H
        f = lambda P: np.c_[self.gx + (P[:, 0] - self.gx) * kx, P[:, 1] * (1 - q) + (y0 + (P[:, 1] - .40 * H) / (.50 * H) * (y1 - y0)) * q]
        n = int(len(self.g['cnt']) * (1 - .80 * smooth(.5, 1, q)))
        r = mueve(primeros(self.g, n), f, 1 - .45 * q, lambda c: c + (self.TIZA * .96 - c) * float(smooth(.35, .95, q)))
        return r if t > self.gt.max() else elige(r, np.flatnonzero(self.gt[:n] <= t))

    def palotes(self, t):
        """los diez de pie → cuatro grandes en el centro y seis que se van a otras placas; el quinto cae desde fuera y tacha"""
        out = []
        q0 = float(smooth(73.98, 74.12, t))
        q = float(vaiven((t - 74.42) / .62, 2.4))
        z = float(vaiven((t - 77.0) / 1.0, 2.5))
        cen = [3, 4, 5, 6]
        ce = self.cen[1]
        for i in range(10):
            a = np.array((CARAS[i, 0], .43 * H))
            b = np.array((CARAS[i, 0] + 3 * np.sin(i), .84 * H))
            if i in cen:
                j = cen.index(i)
                A, B = self.grande[j]
                a, b = a + (A - a) * q, b + (B - b) * q
                a, b = a + (ce[j][0] - a) * z, b + (ce[j][1] - b) * z
                w = (15 + 5 * q) * (1 - z) + 6.0 * z
                out.append(palote(a, b, w * U, self.TIZA * (1 - .08 * z), seed=500 + j))
            else:                                                                                   # los que no hacen falta para la cuenta se van por donde vinieron
                s = -1 if i < 3 else 1
                k = float(entra((t - 74.42 - .03 * abs(i - 4.5)) / .55, 2.0))
                if k < 1:
                    of = np.array((s * 900 * k, 0))
                    out.append(palote(a + of, b + of, 15 * U * (1 - .6 * k), self.TIZA * (1 - .5 * k), seed=520 + i))
        p = float(sale((t - self.TACHA) / .16, 2.0))
        if p > 0:
            A, B = self.grande[4]
            a, b = A + (ce[4][0] - A) * z, B + (ce[4][1] - B) * z
            out.append(palote(a, b, (23 * (1 - z) + 6.9 * z) * U, SENAL, seed=504, q=p))
        return une(*out)

    def golpe(self, t):
        return temblor(t, self.TACHA + .05, 5, 9)


# ================================================================== 12 · el esqueleto
K2 = [[(.4585, .520), (.4555, .620), (.4520, .715)], [(.4960, .522), (.4770, .575), (.4560, .622)], [(.4570, .620), (.4780, .665), (.5000, .716)],
      [(.5150, .562), (.5225, .532), (.5385, .523), (.5530, .545), (.5500, .590), (.5320, .645), (.5130, .702), (.5350, .706), (.5640, .700)]]
RAYA_FIN = np.array([(.432, .772), (.592, .765)]) * (W, H)


class Esqueleto(Escena):
    clave = 'esqueleto'
    VUELVE = 86.30                                                                                # la línea empieza a recoger la pintura

    def prepara(self):
        e, g = self.est, rng(70)
        self.cu = escenarios.cuentas(W, H)[0]
        L = Lamina('norte_fin', hace('norte'), lambda: e.C)
        self.cortes = [(self.a - .001, L.ac), (self.VUELVE - .02, ('liso', L.ac))]
        self.L = L
        ai, ad = ARISTAS
        d2 = lambda x, y: np.minimum(dist_seg(x, y, *ai), dist_seg(x, y, *ad))
        c = centros(L.r)
        t = frente(L.r, lambda x, y: 83.02 + .00085 * d2(x, y), .60, seed=71)
        # y al final la pintura vuelve a las dos rectas de las que salió
        P, w, col = barrido(40, seed=72)
        P2, w2, _ = barrido(25, seed=73)
        ne = c_(13, 16, 25)
        ti = lambda P: self.VUELVE + 1.75 * np.clip(1 - d2(*P[:, 2].T) / 760, 0, 1) ** .85 + .16 * g.random(len(P))
        lim = Acto(une(haz(P, w * 1.1, ne + (col - ne) * .30, sem=np.arange(len(w)) * 3, seco=.2), haz(P2, w2 * 1.2, ne + g.normal(0, 2.4, (len(w2), 1)), sem=np.arange(len(w2)) * 7, seco=.12)), np.r_[ti(P), ti(P2) + .10])
        self.actos = [Acto(L.r, t), lim]
        k = g.choice(len(c), 6500, p=(w_ := np.where(L.r['fase'] <= 3, 1.0, .2)) / w_.sum())
        x, y = c[k].T
        self.ts = self.VUELVE - .06 + 1.75 * np.clip(1 - d2(x, y) / 760, 0, 1) ** .85 + .12 * g.random(len(k))
        o = np.argsort(self.ts)
        k, self.ts = k[o], self.ts[o]
        x, y = c[k].T
        self.r, self.ck = elige(L.r, k), c[k]
        # a qué punto de qué arista va cada uno
        iz = dist_seg(x, y, *ai) < dist_seg(x, y, *ad)
        des = np.empty((len(k), 2))
        for m, (a, b) in ((iz, ai), (~iz, ad)):
            s = np.clip(((np.c_[x, y][m] - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
            des[m] = a + (b - a) * s[:, None]
        self.des = des
        self.an = np.where(iz, np.arctan2(*(ai[1] - ai[0])[::-1]), np.arctan2(*(ad[1] - ad[0])[::-1]))
        self.vuelos += [Pasa(self.huesos, 82.3), Pasa(self.recoge, self.VUELVE - .1, 89), Pasa(self.numero, 86.9)]
        self.vuelos.append(Viento(1500, lambda g, n, t: CIMA + np.c_[g.normal(-8, 16, n), g.normal(4, 7, n)], lambda g, n, p: np.c_[-g.gamma(2.2, 75, n) - 30, g.normal(-26, 17, n)], (.5, 1.5), 1.5, (186, 200, 220), 83.9, 86.7, 5, largo=.022, turb=12, seco=.75))

    def con_linea(self, t):
        return False

    def huesos(self, t):
        """el palote que tacha se acuesta y es la arista derecha; uno de los otros, la izquierda"""
        q = float(vaiven((t - 82.32) / .70, 2.5))
        tr = self.cu[1]
        out = []
        if q < 1:
            for (a, b), (p, r), w0, c0 in ((tr[1], ARISTAS[0], 6.0, Cuenta.TIZA * .92), (tr[4][::-1], ARISTAS[1], 6.9, SENAL)):
                l = L_._rigida(np.asarray(a), np.asarray(b), p, r, q, giro=.25, comba=0)
                if c0 is SENAL:
                    out.append(L_.trazo(l, (w0 * (1 - q) + 8.0 * q) * U, trenza=False, sem=900))
                else:
                    out.append(palote(l[0], l[-1], (w0 * (1 - q) + 8.0 * q) * U, c0, seed=501))
            return une(*out)
        # la naranja se queda hasta que la montaña está pintada; al final vuelve a ser subrayado
        s = float(vaiven((t - 87.35) / .75, 2.5))
        fin = float(smooth(88.75, 89.75, t))
        if t < 84.6 or t > self.VUELVE:
            k = float(smooth(self.VUELVE, 87.4, t)) if t > 85 else float(smooth(84.6, 83.4, t))
            if k > .02:
                out.append(arista(0, w=7.5 * k, seed=6))
                if t > 85:
                    out.append(arista(1, w=7.5 * k, seed=8))
        p, r = ARISTAS[1]
        l = L_._rigida(p, r, RAYA_FIN[0], RAYA_FIN[1], s, giro=.10)
        if s >= 1:                                                                               # se apaga: la tiza naranja se va gastando
            n = np.sin(L_.S_ * 17) * 1.8 + np.sin(L_.S_ * 41 + 2) * 1.1
            l = l + np.c_[0 * n, n]
        l = l[int(.0 * len(l)):]
        w = 8.0 + 1.0 * s
        if fin > 0:
            vivo = rng(5).random(40) > fin * 1.05
            for i in np.flatnonzero(vivo):
                j = int(i * (len(l) - 8) / 40)
                tz = L_.trazo(l[j:j + 8], w * U * (1 - .7 * fin), k=1 - .45 * fin, trenza=False, sem=900 + i)
                out.append(tz)
        else:
            out.append(L_.trazo(l, w * U, trenza=False, sem=900))
        return une(*out)

    def recoge(self, t):
        s = (t - self.ts) / .55
        k = np.flatnonzero((s > 0) & (s < 1))
        if not len(k):
            return None
        q = entra(s[k], 2.0)
        r = elige(self.r, k)
        n = r['cnt']
        Q, o = np.repeat(q, n), np.repeat(self.ck[k], n, 0)
        d = r['P'] - o
        an = np.repeat(self.an[k], n)
        l = d[:, 0] * np.cos(an) + d[:, 1] * np.sin(an)
        d = d * (1 - Q)[:, None] + np.c_[np.cos(an), np.sin(an)] * (l * Q * 1.2)[:, None]
        r['P'] = (o + (np.repeat(self.des[k], n, 0) - o) * Q[:, None] + d).astype(F32)
        f = 1 - .8 * q
        r['w0'], r['w1'] = r['w0'] * f, r['w1'] * f
        return r

    def numero(self, t):
        """K2, a tiza, donde estaba la montaña"""
        out = []
        for i, p in enumerate(K2):
            a = 87.0 + (0, .16, .30, .46)[i]
            q = float(vaiven((t - a) / (.16 if i < 3 else .34), 1.8))
            if q <= .02:
                continue
            l = L_.suave(np.array(p) * (W, H), 80)[:max(4, int(80 * q))]
            m = np.stack([l[j:j + 12] for j in range(0, max(len(l) - 11, 1), 6)]) if len(l) >= 12 else l[None]
            for kk, of, se in ((1.0, 0, .30), (.6, 2.0, .55)):
                out.append(haz(m + of * U, 10.5 * U * kk, Cuenta.TIZA, sem=np.arange(len(m)) * 7 + i * 100, seco=se))
        return une(*out)


ESCENAS = {c.clave: c for c in (Norte, Teodolito, Libreta, Porteador, Cinco, Cuerda, Repisa, Serac, DiezLejos, Diez, Cuenta, Esqueleto)}
