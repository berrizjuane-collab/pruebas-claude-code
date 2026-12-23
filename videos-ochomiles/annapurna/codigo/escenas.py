"""escenas.py — las catorce escenas y las trece maneras de que una imagen nazca de los trazos de la anterior.

El tiempo de cada escena se cuenta desde su primer compás (guion.py); `ant` dice cuánto antes empieza a moverse la pintura.
"""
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


class Escena:
    ant = 0.0

    def __init__(self, est):
        self.est, self.actos, self.vuelos = est, [], []
        self.prepara()

    def paso(self, t0, t1):
        for a in self.actos:
            a.cae(self.est, t0, t1)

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
        arroz = cv2.dilate((ll.I == 5).astype(np.uint8), np.ones((41, 41), np.uint8))[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)] * (c[:, 1] < 0.75 * H) > 0
        x = np.abs(c[:, 0] / W - 0.588) / 0.125                                    # es un cono: sube a la vez en todo el talud
        alto = np.clip((0.735 - c[:, 1] / H - 0.0) / 0.165 + 0.55 * np.clip(x, 0, 1), 0, 1)
        f = np.array([0, 0, .10, .18, .26, .34, .40, .46])[ll.r['fase']]
        tl = 1.75 + 4.2 * alto ** 0.85 + f + 0.06 * g.random(len(c))
        tl = np.where(arroz, tl, 2.6 + 3.6 * g.random(len(c)))
        self.actos = [av, Acto(ll.r, tl)]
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
        rios, trz = [], []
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
            self.actos.append(Acto(haz(P, (4.0 + 8.0 * s) * U * g.uniform(0.6, 1.3, n), np.clip(col, 0, 255), seco=0.45, sem=np.arange(n) * 53 + k), 1.2 * k - 0.30 + 0.95 * s ** 0.8))
            rios.append(L)
            self.vuelos.append(Corriente(L, nor, k, 1.2 * k - 0.30))
        L = Lamina('arrozal', hace('arrozal'), self.con_todo(*self.actos))
        e.acabado(L.ac)
        boca = np.array([.13, .40, .66, .90])

        def campo(u, v):
            """cada río inunda su franja: el agua entra por abajo y el cuadro sube con ella"""
            v = np.clip(v, 0, 1)
            x = u + 0.030 * np.sin(7.0 * v + 9 * u) + 0.012 * np.sin(23 * v + 2)
            d = np.abs(np.asarray(u)[:, None] - boca).min(1)
            return np.interp(x, [-.05, .13, .40, .66, .90, 1.05], [-.15, 0, 1.2, 2.4, 3.55, 3.75]) + 0.50 + 1.05 * (1 - v) ** 0.9 + 0.9 * d
        tau = frente(L.r, campo, off={1: 0.0, 2: .26, 3: .46, 4: .66, 5: .86, 6: 1.0, 7: 1.15}, cola=0.7)
        tau = np.minimum(tau, 6.55 - 0.3 * g.random(len(tau)))
        self.actos.append(Acto(L.r, tau))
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

    def __init__(self, L, nor, k, t0, n=130):
        g = rng(70 + k)
        self.L, self.nor, self.t0 = L, nor, t0
        self.s, self.v, self.la = g.uniform(-1.6, 0.2, n), g.uniform(0.55, 0.95, n), np.clip(g.normal(0, .5, n), -1, 1)
        self.w, self.c = g.uniform(2.0, 5.5, n) * U, np.clip(c_(238, 240, 244) + g.normal(0, 8, (n, 1)), 0, 255)

    def en(self, t):
        s = self.s + self.v * (t - self.t0)
        tope = 1.0 - (t - self.t0 - 0.85) / 1.0                     # el cuadro nuevo sube y se lo va comiendo
        k = np.flatnonzero((s > 0) & (s < min(0.93, tope)) & (s < (t - self.t0) * 1.1))
        if not len(k):
            return None
        i = np.clip(((s[k, None] + np.linspace(0, 0.05, 6)[None]) * 239).astype(int), 0, 239)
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
        G = Lamina('guantes_solos', hace('guantes'), lambda: lienzo(W, H), solo=lambda I: cv2.dilate((I == 4).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
        e.acabado(L.ac)
        # la nieve de la cumbre no agarra: se despega y cae
        n = 3400
        o = barrido(30, seed=4)
        P, w, c = arranca(A, n, ancho=21, largo=110, seed=21)
        v = P[:, 3, 1] / H
        self.s0 = -0.02 + 0.95 * g.random(n) ** 1.3 * (0.45 + 0.55 * (1 - v)) + 0.0
        self.S = P, w, c, g.normal(0, 2.4, n), g.uniform(0.8, 1.25, n)
        co = centros(dict(P=o[0].reshape(-1, 2), ini=np.arange(len(o[1])) * 5, cnt=np.full(len(o[1]), 5)))
        to = 0.02 + 0.80 * g.random(len(co)) ** 1.2 * (0.45 + 0.55 * (1 - co[:, 1] / H))
        self.actos = [Acto(haz(*o, seco=0.5), to)]
        # y el cuadro nuevo cae detrás: cada trazo baja y se clava
        x = self.track(np.linspace(0, 1, 40))
        def campo(u, v):
            d = np.min(np.hypot((np.asarray(u)[:, None] - x[None, :, 0] / W) * 1.6, np.asarray(v)[:, None] - x[None, :, 1] / H) + np.linspace(0, 0.35, 40), 1)
            return 0.62 + 0.95 * d
        tau = frente(L.r, campo, cola=0.9)
        self.actos.append(Acto(L.r, tau))
        b = centros(L.r)[:L.n1]
        h = g.uniform(260, 620, L.n1) * U
        pa = b + np.c_[0.35 * h, -h]
        A2 = arranca(A, L.n1, pos=np.clip(pa, 1, (W - 2, H - 2)), ancho=13, largo=60, seed=22)
        A2 = (A2[0] + (pa - np.clip(pa, 1, (W - 2, H - 2)))[:, None]).astype(F32), A2[1], np.clip(L.r['c0'][:L.n1] * 0.9 + 14, 0, 255)
        self.primera(L, tau, 0.38, A2, lambda k, q, a, b: a + (b - a) * q[:, None], ease=lambda q: q ** 2.0, estela=1.1)
        # los dos guantes, cada uno con sus trazos
        r = G.r
        c = centros(r)
        self.g = []
        for a, b_, ce in ((0, 0.19 * W, (230, 826)), (0.19 * W, W, (521, 860))):
            q = (c[:, 0] >= a) & (c[:, 0] < b_)
            k = elige(r, q)
            k['masc'][:] = 0
            self.g.append((k, np.array(ce, float)))
        self.vuelos.append(Viento(420, lambda g, n: np.c_[g.uniform(0.0, 1.0, n) * W, g.uniform(0.3, 1.0, n) * H], lambda g, n, p: np.c_[g.uniform(-420, -160, n), g.uniform(20, 130, n)], (0.6, 1.5), 2.8, (236, 236, 242), 1.2, 4.7, 23, largo=0.05, turb=14))

    @staticmethod
    def track(q):
        """del aire a la nieve: el primer guante cae, toca y se queda resbalando"""
        q = np.asarray(q, float)
        return np.c_[560 - 330 * q, -120 + 946 * q ** 1.9]

    def encima(self, t):
        P, w, c, om, m = self.S
        s = t - self.s0
        k = np.flatnonzero((s > 0) & (s < 0.95))
        r = []
        if len(k):
            z = s[k]
            d = np.stack([-190 * z - 500 * z ** 2, 60 * z + 1500 * m[k] * z ** 2.2], -1) * U
            ce = P[k, 3]
            a = om[k] * z ** 1.4
            q = P[k] - ce[:, None]
            q = np.stack([q[..., 0] * np.cos(a)[:, None] - q[..., 1] * np.sin(a)[:, None], q[..., 0] * np.sin(a)[:, None] + q[..., 1] * np.cos(a)[:, None]], -1)
            r.append(haz(q * (1 + 0.8 * z)[:, None, None] + (ce + d)[:, None], w[k] * (1 - 0.75 * z / 0.95), c[k], sem=k * 13 + 1, seco=0.5))
        r += super().encima(t)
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


ESCENAS = dict(cuenco=Cuenco, montana=Montana, rios=Rios, shiva=Shiva, mapas=Mapas, cumbre=Cumbre, guantes=Guantes)
