"""escenas.py — las ocho escenas y las siete maneras de que una imagen nazca de lo que pierde la anterior.

Todo va en segundos de la pieza (guion.py). Cada escena empieza en `entra`, que es cuando la pintura empieza a moverse, no cuando empieza el compás.
"""
import cv2
import numpy as np

from base import F32, Ctx, blur, lum, smooth
from motor import (FPS, H, MONT, U, W, Acto, Lamina, Trazo, Vuelo, acabado_suelo, c_, centros, elige, entra, goma, haz, limpia, remuestrea, sale, suelo, vaiven)
from trazos31 import treintayuno

OFF = np.array([0, 0.0, 0.16, 0.34, 0.54, 0.74, 0.92, 1.08, 1.2])
rng = np.random.default_rng
LANA, ALBA = c_(239, 230, 210), c_(231, 182, 126)


# ------------------------------------------------------------------ herramientas
def pix(c):
    return np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)


def frente(r, campo, off=OFF, cola=0.35, ruido=0.04, fondo=0.08, seed=0):
    """el segundo de cada trazo según un frente que recorre el cuadro: campo(u, v) + lo que tarda cada pasada en seguirlo"""
    g, c, f = rng(seed), centros(r), r['fase']
    n = len(f)
    ra = np.empty(n)
    for k in np.unique(f):
        q = f == k
        ra[q] = np.linspace(0, 1, q.sum())
    t = campo(c[:, 0] / W, c[:, 1] / H) + off[np.minimum(f, 8)] * off_k(off) + fondo * ra + g.normal(0, ruido, n)
    return t + cola * (f >= 4) * g.random(n) ** 1.5


off_k = lambda off: 1.0


def tras(r, tau, dentro, t_dentro, radio=26, off=OFF):
    """lo que se pinta tarde (dentro) ensucia lo que ya tenía al lado: los trazos finos del borde se vuelven a dar después"""
    d = cv2.distanceTransform((~dentro).astype(np.uint8), cv2.DIST_L2, 5)
    _, e = cv2.distanceTransformWithLabels((~dentro).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    y, x = np.nonzero(dentro)
    val = np.zeros(e.max() + 1, F32)
    val[e[y, x]] = t_dentro[y, x]
    fy, fx = pix(centros(r))
    k = (r['fase'] >= 3) & (d[fy, fx] > 0) & (d[fy, fx] < radio * U)
    t = tau.copy()
    t[k] = np.maximum(t[k], val[e[fy, fx]][k] + off[np.minimum(r['fase'][k], 8)] + 0.03)
    return t


def curva(pts, n=200):
    """una línea suave que pasa por los puntos (en u, v) → n puntos en píxeles, equiespaciados"""
    from scipy.interpolate import CubicSpline
    p = np.array(pts, float) * (W, H)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    q = CubicSpline(d, p)(np.linspace(0, d[-1], 900))
    return iguales(q, n)


def iguales(q, n):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    t = np.linspace(0, s[-1], n)
    return np.c_[np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])]


class Viento:
    """partículas que viven, corren y se gastan: nieve, pétalos, vaho. Cada una es un trazo corto en la dirección en que va"""
    hereda = True

    def __init__(self, n, nace, vel, vida, ancho, color, a, b, seed=0, largo=0.05, turb=26.0, g=0.0, seco=0.6):
        r = rng(seed)
        self.p = nace(r, n)
        self.v = vel(r, n, self.p)
        self.L = r.uniform(*vida, n)
        self.t0 = a + (b - a) * r.random(n)
        self.w = ancho * U * r.uniform(0.5, 1.4, n) ** 1.3
        c = np.asarray(color, F32)
        c = c[r.integers(0, len(c), n)] if c.ndim == 2 else np.broadcast_to(c, (n, 3))
        self.c = np.clip(c + r.normal(0, 9, (n, 1)), 0, 255)
        self.f = r.random((n, 2)) * 6.28
        self.k, self.turb, self.n, self.g, self.seco = largo, turb, n, g, seco

    def en(self, t):
        q = (t - self.t0) / self.L
        k = np.flatnonzero((q > 0) & (q < 1))
        if not len(k):
            return None
        q, s = q[k], (t - self.t0[k])[:, None] + np.linspace(-self.k, self.k, 4)[None]
        z = self.turb * U
        P = self.p[k][:, None] + self.v[k][:, None] * s[..., None] * U
        P = P + np.stack([z * np.sin(self.f[k, :1] + 2.3 * s), z * 0.6 * np.sin(self.f[k, 1:] + 3.1 * s) + 0.5 * self.g * U * np.maximum(s, 0) ** 2], -1)
        return haz(P, self.w[k] * np.sin(np.pi * q) ** 0.7, self.c[k], sem=k * 97 + 5, seco=self.seco)


def brisa(L, m, a, b, v=(0, 0), n=1500, fases=(3, 4, 5), jit=1.4, seed=0, r=None, vaiven_=0.0):
    """el pintor no suelta el pincel: donde diga m, sigue repintando con los mismos trazos, llevados por el viento (v, en píxeles por segundo)
    vaiven_: en vez de irse, los trazos se mecen esa cantidad de píxeles"""
    g = rng(seed + 500)
    r = L.r if r is None else r
    m = cv2.erode(np.asarray(m).astype(np.uint8), np.ones((7, 7), np.uint8), borderValue=1)

    def dentro(P, ini):
        i = P.astype(int)
        f = (i[:, 0] >= 0) & (i[:, 0] < W) & (i[:, 1] >= 0) & (i[:, 1] < H)
        z = np.zeros(len(P), np.uint8)
        z[f] = m[i[f, 1], i[f, 0]]
        return np.minimum.reduceat(z, ini) > 0
    # solo los que ya son del color que se ve ahí: un acento oscuro repintado encima sería una mancha
    casa = np.abs(r['c0'] - L.T.astype(F32)[pix(centros(r))]).max(1) < 20
    q = np.flatnonzero(np.isin(r['fase'], fases) & casa & dentro(r['P'], r['ini']))
    if not len(q):
        return Acto(elige(r, np.zeros(0, int)), np.zeros(0))
    N = int(n * (b - a))
    ta = np.sort(a + (b - a) * (np.arange(N) + g.random(N)) / N)
    d = elige(r, g.choice(q, N))
    x = centros(d)
    of = np.asarray(v, float)[None] * U * (ta - a)[:, None] + g.normal(0, jit * U, (N, 2))
    if vaiven_:
        of = of * 0 + g.normal(0, jit * U, (N, 2)) + np.c_[vaiven_ * U * np.sin(2.1 * ta + x[:, 0] / W * 9), 0 * ta]
    d['P'] = (d['P'] + np.repeat(of, d['cnt'], 0)).astype(F32)
    k = np.flatnonzero(dentro(d['P'], d['ini']))
    d = elige(d, k)
    z = g.normal(0, 3.0, (len(k), 1))
    d['c0'], d['c1'] = np.clip(d['c0'] + z, 0, 255).astype(F32), np.clip(d['c1'] + z, 0, 255).astype(F32)
    d['sem'] = g.integers(0, 2 ** 31, len(k)).astype(np.uint32)
    return Acto(d, ta[k])


def muestra(L, n, donde=None, fases=(3, 4), seed=0, r=None):
    """n trazos del cuadro, tal como se pintaron: los que se van a caer. → (P, w, c), centros"""
    r = L.r if r is None else r
    g = rng(seed)
    q = np.flatnonzero(np.isin(r['fase'], fases))
    c = centros(r)[q]
    if donde is not None:
        k = donde[pix(c)]
        q, c = q[k > 0.5], c[k > 0.5]
    k = g.choice(len(q), min(n, len(q)), replace=False)
    d = elige(r, q[k])
    return (remuestrea(d, 0, len(k), 5), d['w0'].copy(), d['c0'].copy()), c[k]


class Suelta:
    """trazos que pierden agarre: se despegan en s0, caen por donde tira la pendiente (dir) o se los lleva el viento, y se gastan"""
    hereda = True

    def __init__(self, A, s0, vida=1.1, dir=None, g=900.0, v0=30.0, viento=(0.0, 0.0), giro=1.6, estira=1.2, seed=0, fin=0.25, tiembla=0.0, color=None):
        r = rng(seed)
        self.P, self.w, self.c = A
        n = len(self.w)
        self.s0 = np.asarray(s0)
        self.L = vida * r.uniform(0.65, 1.3, n)
        d = np.tile((0.0, 1.0), (n, 1)) if dir is None else np.c_[np.cos(dir), np.sin(dir)]
        d = d * np.where(d[:, 1] < 0, -1, 1)[:, None]
        self.d, self.g, self.v0 = d, g * r.uniform(0.7, 1.25, n), v0 * r.uniform(0.3, 1.6, n)
        self.vi = np.asarray(viento, float)[None] * r.uniform(0.6, 1.4, (n, 1))
        self.om, self.estira, self.fin, self.tiembla, self.color = r.normal(0, giro, n), estira, fin, tiembla, color
        self.f = r.random(n) * 6.28
        self.sem = r.integers(0, 2 ** 31, n)

    def en(self, t):
        s = t - self.s0
        k = np.flatnonzero((s > -self.tiembla) & (s < self.L))
        if not len(k):
            return None
        z = np.maximum(s[k], 0)
        q = z / self.L[k]
        x = (self.v0[k] * z + 0.5 * self.g[k] * z ** 2)[:, None] * self.d[k] + self.vi[k] * (z ** 1.6)[:, None]
        vel = (self.v0[k] + self.g[k] * z)[:, None] * self.d[k] + self.vi[k] * (1.6 * z ** 0.6)[:, None]
        ce = self.P[k].mean(1)
        f = self.P[k] - ce[:, None]
        # al caer, el trazo se pone en la dirección en que cae y se alarga
        a0 = np.arctan2(*(f[:, -1] - f[:, 0])[:, ::-1].T)
        a1 = np.arctan2(vel[:, 1], vel[:, 0] + 1e-6)
        a1 = a1 + np.pi * np.round((a0 - a1) / np.pi)
        a = (a1 - a0) * smooth(0, 0.22, z) + self.om[k] * z * 0.12
        c, s_ = np.cos(a)[:, None], np.sin(a)[:, None]
        f = np.stack([f[..., 0] * c - f[..., 1] * s_, f[..., 0] * s_ + f[..., 1] * c], -1) * (1 + self.estira * z)[:, None, None]
        if self.tiembla:
            x = x + (np.sin(46 * (t + self.f[k])) * 1.6 / U * smooth(-self.tiembla, 0, s[k]) * (z == 0))[:, None]
        w = self.w[k] * (1 - (1 - self.fin) * q) * smooth(1, 0.8, q)
        co = self.c[k]
        if self.color is not None:
            co = co + (np.asarray(self.color, F32) - co) * smooth(0.05, 0.6, q)[:, None]
        return haz(f + (ce + x * U)[:, None], w, co, sem=self.sem[k], seco=0.45)


class Escena:
    entra = 0.0

    def __init__(self, est):
        self.est, self.actos, self.vuelos, self.cortes = est, [], [], []
        self.prepara()

    def paso(self, t0, t1):
        """avanza de fotograma en fotograma, aunque se le pida un salto: así el lienzo sale idéntico se mire lo que se mire"""
        v = [a.t for a in self.actos if len(a.t)]
        lo = min([x.min() for x in v] + [c[0] for c in self.cortes] + [1e9])
        i0, i1 = int(np.floor(max(t0, lo - 0.1) * FPS + 0.5)), int(np.floor(t1 * FPS + 0.5))
        antes = t0
        for i in range(i0, i1 + 1):
            t = i / FPS
            if t <= antes:
                continue
            for tc, ac in self.cortes:                                 # aquí empieza otro cuadro, con su grano
                if antes < tc <= t:
                    self.est.acabado(ac)
            for a in self.actos:
                a.cae(self.est, antes, t)
            antes = t

    def encima(self, t):
        return [v.en(t) for v in self.vuelos]


# ================================================================== 1 · el cuento
def perfil(L, n=420):
    """la línea del horizonte de nieve, de lado a lado: el primer trazo de la pieza"""
    hay = L.D > 0
    y = hay.argmax(0).astype(F32)
    y = blur(y[None], 2.2 * U)[0]
    x = np.arange(W)
    q = np.c_[x, y]
    q = np.r_[[(-40, y[0] + 6)], q[::3], [(W + 40, y[-1])]]
    return iguales(q, n)


class Peri:
    """una luz que se desliza sobre la nieve: no se la ve a ella, se ve por dónde ha pasado"""

    def __init__(self, pts, a, b, seed=0, largo=0.20, hebras=15, w=3.0):
        self.L, self.a, self.b, self.k, self.w = curva(pts, 1200), a, b, largo, w
        r = rng(seed)
        self.f, self.d, self.h = r.random(hebras) * 6.28, r.normal(0, 1, hebras), hebras

    def cabeza(self, t):
        q = np.clip((t - self.a) / (self.b - self.a), 0, 1)
        return 0.5 * q + 0.5 * vaiven(q, 1.8)

    def en(self, t):
        if t < self.a or t > self.b + 0.5:
            return None
        q1 = float(self.cabeza(t))
        q0 = float(self.cabeza(t - 0.85))
        q0 = min(q0, q1 - 0.004)
        vida = float(smooth(self.a, self.a + 0.5, t) * smooth(self.b + 0.5, self.b - 0.1, t))
        out = []
        N = 14
        s = np.linspace(q0, q1, N * 3 + 1)
        i = np.clip(s * 1199, 0, 1199)
        C = np.c_[np.interp(i, np.arange(1200), self.L[:, 0]), np.interp(i, np.arange(1200), self.L[:, 1])]
        T = np.gradient(C, axis=0)
        T /= np.hypot(*T.T)[:, None] + 1e-6
        Nn = np.c_[-T[:, 1], T[:, 0]]
        x = np.linspace(0, 1, len(C))
        for h in range(self.h):
            ab = (22 * self.d[h] * (1 - x) ** 0.7 + 10 * (1 - x) * np.sin(self.f[h] + 5 * x * 3.1 + 2.4 * t)) * U
            P = C + Nn * ab[:, None]
            Q = np.stack([P[3 * j:3 * j + 4] for j in range(N)])
            g = np.linspace(0, 1, N)
            out.append((Q, self.w * U * (0.20 + g ** 1.4 * (1 - 0.65 * smooth(0.86, 1.0, g))) * vida * (0.8 if h else 1.6), g))
        Q, w, g = (np.concatenate(z) for z in zip(*out))
        col = c_(222, 196, 176) + (c_(255, 250, 232) - c_(222, 196, 176)) * g[:, None] ** 1.2
        z = haz(Q, w, col, sem=np.arange(len(w)) * 7 + 3, seco=0.55)
        return z


class Destellos:
    """un brillo que se abre y se cierra en cruz"""

    def __init__(self, pos, t0, vida=0.45, r=15, color=(255, 252, 240), seed=0):
        g = rng(seed)
        self.p, self.t0 = np.asarray(pos, F32), np.asarray(t0)
        n = len(self.p)
        self.L, self.r, self.a, self.c = vida * g.uniform(.7, 1.4, n), r * U * g.uniform(.5, 1.4, n), g.normal(0, .12, n), np.asarray(color, F32)

    def en(self, t):
        q = (t - self.t0) / self.L
        k = np.flatnonzero((q > 0) & (q < 1))
        if not len(k):
            return None
        e = np.sin(np.pi * q[k]) ** 1.5
        P, w = [], []
        for an, f in ((0, 1.0), (np.pi / 2, 1.5)):
            a = self.a[k] + an
            d = np.c_[np.cos(a), np.sin(a)] * (self.r[k] * e * f)[:, None]
            P.append(self.p[k][:, None] + np.linspace(-1, 1, 5)[None, :, None] * d[:, None])
            w.append(2.3 * U * e)
        return haz(np.concatenate(P), np.concatenate(w), self.c, seco=0.1)


class Cuento(Escena):
    entra = 0.0

    def prepara(self):
        L, K = Lamina('prado'), Lamina('castillo')
        self.est.acabado(L.ac)
        r, g = L.r, rng(1)
        c = centros(r)
        y, x = pix(c)
        u, v, pl = c[:, 0] / W, c[:, 1] / H, L.pl[y, x]
        yb = (L.D > 0).argmax(0) / H
        # la primera línea ya se está haciendo cuando empieza la pieza
        self.actos.append(Trazo(perfil(L), 8.5 * U, LANA, -0.38, 1.02, ease=lambda q: 0.35 * q + 0.65 * vaiven(q, 1.6), w1=5.0 * U, seco=0.18, masc=0))
        lejos = lambda a, b: np.abs(a - b)
        cielo = 0.92 + 0.95 * lejos(u, .55) + 0.35 * smooth(yb[x], 0, v)
        monte = 1.00 + 1.55 * np.clip((v - yb[x]) / 0.55, 0, 1) ** 0.8 + 0.18 * lejos(u, .55)
        hierba = 2.05 + 0.75 * np.clip((v - 0.70) / 0.30, 0, 1) + 0.12 * np.sin(9 * u)
        off = OFF * 1.25
        t = np.choose(np.minimum(pl, 4), [cielo, monte, monte + 0.05, hierba, hierba]) + off[r['fase']] + g.normal(0, .04, len(u)) + 0.4 * (r['fase'] >= 4) * g.random(len(u)) ** 1.6
        # las flores se abren una a una. Antes de abrirse, su sitio es hierba
        fl = L.I > 0
        nf = int(L.I.max()) + 1
        abre = np.zeros(nf)
        for k, fu, fv, fr, _ in L.mas[-1]:
            abre[k] = 2.75 + 1.5 * (0.62 * g.random() + 0.38 * abs(fu - 0.5) * 2) + 0.25 * (fr > 40)
        n = L.I[y, x]
        esf = (pl == 4) & (n > 0)
        verde = elige(r, esf & (r['fase'] <= 3))
        cv_ = centros(verde)
        base = blur(np.where(fl[..., None], 0, L.T).astype(F32), 26 * U) / np.maximum(blur((~fl).astype(F32), 26 * U), 0.05)[..., None]
        verde['c0'] = np.clip(base[pix(cv_)] * g.uniform(.8, 1.1, (len(cv_), 1)), 0, 255).astype(F32)
        verde['c1'] = verde['c0'].copy()
        self.actos.append(Acto(verde, hierba[esf & (r['fase'] <= 3)] + 0.12 * verde['fase']))
        t[esf] = abre[n[esf]] + 0.09 * np.maximum(r['fase'][esf] - 2, 0) + 0.10 * g.random(esf.sum())
        fuera = esf & (r['fase'] <= 1)
        t[fuera] = 99                                                                     # el pincel gordo no entra en una flor
        tf = np.zeros((H, W), F32)
        tf[fl] = abre[L.I[fl]] + 0.35
        t = tras(r, t, fl, tf, 16, OFF * 0.5)
        q = t < 90
        self.actos.append(Acto(elige(r, q), t[q]))
        # y sigue vivo: el cielo corre, la hierba se mece
        self.actos.append(brisa(L, (L.pl == 0) & ~cv2.dilate((K.I > 0).astype(np.uint8), np.ones((31, 31), np.uint8)).astype(bool), 4.3, 12.6, (20, -2), 1300, seed=2))
        self.actos.append(brisa(L, L.pl >= 3, 4.6, 12.6, n=3400, fases=(4, 5, 6, 7), jit=0.8, seed=3, vaiven_=3.2))
        petalo = [(244, 236, 216), (240, 178, 104), (196, 70, 56), (170, 162, 212)]
        self.vuelos.append(Viento(120, lambda g, n: np.c_[g.uniform(-.1, .9, n) * W, g.uniform(.78, 1.0, n) * H], lambda g, n, p: np.c_[g.uniform(70, 190, n), g.uniform(-75, -12, n)], (1.6, 3.2), 5.4, petalo, 3.6, 12.4, 6, largo=0.035, turb=22, seco=0.1))
        # las peri: cinco luces sobre la nieve. Al final suben todas al mismo sitio
        cx, cy = K.mas[-1][0] / W, K.mas[-1][1] / H
        fin = lambda s: [(cx + .10 * s, cy + .10), (cx + .035 * s, cy + .035), (cx, cy - .03)]
        rut = [([(-.06, .47), (.10, .52), (.22, .44), (.33, .50), (.44, .38)], 5.0, 1), ([(1.06, .42), (.92, .50), (.80, .40), (.70, .47), (.63, .36)], 5.5, 1), ([(.30, .80), (.36, .66), (.47, .70), (.52, .55), (.46, .44)], 6.1, -1),
               ([(-.06, .60), (.12, .66), (.26, .58), (.40, .62), (.49, .47)], 6.9, -1), ([(1.06, .62), (.90, .60), (.76, .66), (.66, .53), (.60, .44)], 7.3, 1)]
        for i, (p, a, s) in enumerate(rut):
            pe = Peri(p + fin(s), a, 9.7 + 0.28 * i, seed=i + 40, w=4.6)
            self.vuelos.append(pe)
            # y detrás de cada una, un polvo de luz que cae despacio
            q = rng(i + 60).uniform(a + 0.3, pe.b, 110)
            m = np.array([pe.L[int(np.clip(pe.cabeza(x), 0, 1) * 1199)] for x in q])
            z = Viento(110, lambda g, n: m + g.normal(0, 7 * U, (n, 2)), lambda g, n, p: g.normal(0, 13, (n, 2)), (0.6, 1.5), 2.6, (255, 246, 222), 0, 1, i + 70, largo=0.03, turb=5, g=26, seco=0.0)
            z.t0 = q
            self.vuelos.append(z)
        # el castillo crece de la nieve: cada cristal, de abajo arriba
        rk = K.r
        cy_, cx_ = pix(centros(rk))
        z = K.I[cy_, cx_] / 250.0
        alto = lambda z, x: 9.25 + 1.75 * np.clip(z, 0, 1) ** 0.85 + 0.22 * np.abs(x / W - cx) / 0.08
        t = np.where(z > 0, alto(z, cx_), 8.95 + 0.25 * rng(8).random(len(z))) + 0.75 * OFF[rk['fase']] + 0.05 * rng(9).random(len(z))
        t = tras(rk, t, K.I > 0, alto(K.I / 250.0, np.arange(W)[None]).astype(F32), 30, OFF * 0.75)
        self.actos.append(Acto(rk, t))
        yy, xx = np.nonzero((K.I > 30))
        g = rng(10)
        i = g.integers(0, len(yy), 90)
        self.vuelos.append(Destellos(np.c_[xx[i], yy[i]], np.sort(g.uniform(9.9, 13.0, 90)), r=17, seed=11))
        # y la nieve que ellas tocan se queda brillando
        yy, xx = np.nonzero((L.pl == 1) & (lum(L.T.astype(F32)) > 165) & (np.arange(H)[:, None] < .72 * H))
        i = g.integers(0, len(yy), 150)
        self.vuelos.append(Destellos(np.c_[xx[i], yy[i]], np.sort(g.uniform(5.6, 12.4, 150)), r=9, seed=12))


# ================================================================== 2 · la desnuda
def alud(L, campo, n, donde=None, fases=(3, 4), seed=0, **k):
    """los trazos del cuadro que se van con el frente: cada uno se suelta cuando le llega"""
    A, c = muestra(L, n, donde, fases, seed)
    y, x = pix(c)
    return Suelta(A, campo(c[:, 0] / W, c[:, 1] / H), dir=L.ru[y, x].astype(F32) if k.pop('ladera', True) else None, seed=seed, **k)


class Desnuda(Escena):
    """el castillo pierde pie; al caer arrastra la nieve, y la nieve, el cuento entero. Debajo estaba la pared"""
    entra = 12.7

    def prepara(self):
        L, K, R, Q = Lamina('prado'), Lamina('castillo'), Lamina('rupal'), Lamina('pelada')
        cx, cy = K.mas[-1][0] / W, K.mas[-1][1] / H
        self.cortes = [(12.72, R.ac)]
        # el frente: el castillo se rompe por arriba; luego la nieve baja y se abre
        n1 = Ctx(W, H, 21).fbm(6, 4, sx=1.6, sy=.5)

        def cae(u, v):
            r = n1[np.clip((np.asarray(v) * H).astype(int), 0, H - 1), np.clip((np.asarray(u) * W).astype(int), 0, W - 1)] - 0.5
            q = np.clip((np.asarray(v) - cy) / (1 - cy), -0.3, 1)
            baja = 13.02 + 1.55 * np.maximum(q, 0) ** 0.62 + 0.55 * np.abs(np.asarray(u) - cx) ** 0.9 + 0.55 * r
            cielo = 13.10 + 0.75 * np.abs(np.asarray(u) - cx) + 0.4 * r + 0.25 * np.maximum(-q, 0)
            return np.where(q > 0, baja, cielo)
        z = K.I / 250.0
        cr = lambda u, v: 12.74 + 0.42 * (1 - z[np.clip((v * H).astype(int), 0, H - 1), np.clip((u * W).astype(int), 0, W - 1)]) + 0.0
        # el castillo: sus propios trazos, uno a uno
        rk = elige(K.r, K.I[pix(centros(K.r))] > 0)
        c = centros(rk)
        q = np.isin(rk['fase'], (3, 4, 5))
        rk, c = elige(rk, q), c[q]
        self.actos.append(limpia(cr, 9, np.full((H, W), np.pi / 2, F32), cv2.dilate((K.I > 0).astype(np.uint8), np.ones((7, 7), np.uint8)), 5, B=L.C, seco=0.0))
        A = muestra(K, 1500, r=rk, fases=(3, 4, 5), seed=6)
        self.vuelos.append(Suelta(A[0], cr(A[1][:, 0] / W, A[1][:, 1] / H) + 0.05 * rng(1).random(len(A[1])), vida=1.5, dir=L.ru[pix(A[1] + (0, 60))].astype(F32), g=560, v0=20, viento=(0, 60), giro=3.0, seed=7, tiembla=0.12))
        # el alud
        self.actos.append(limpia(cae, 34, L.ru.astype(F32), seed=8))
        monte = (L.pl > 0) & (np.arange(H)[:, None] < 0.99 * H)
        self.vuelos.append(alud(L, cae, 5200, monte & (lum(L.T.astype(F32)) > 118), seed=9, vida=0.95, g=1500, v0=60, estira=2.0))
        self.vuelos.append(alud(L, cae, 1600, L.pl == 4, fases=(4, 5, 6), seed=10, vida=0.9, g=900, v0=-90, estira=0.6, giro=4))
        self.vuelos.append(alud(L, cae, 900, L.pl == 0, seed=11, vida=0.7, g=700, v0=20, ladera=False))
        for m, an, largo, co, se in ((1500, 9.0, 0.045, (232, 230, 232), 12), (620, 24.0, 0.030, (214, 218, 236), 13), (260, 40.0, 0.026, (238, 234, 230), 14)):      # el polvo de la nieve, delante
            V = Viento(m, lambda g, n: np.c_[g.uniform(-.02, 1.02, n) * W, np.zeros(n)], lambda g, n, p: np.c_[g.normal(0, 70, n), g.uniform(160, 460, n)], (0.30, 0.75), an, co, 0, 1, se, largo=largo, turb=16)
            q = cy + (0.93 - cy) * rng(se + 700).random(m) ** 0.85
            V.p[:, 1] = q * H
            V.t0 = cae(V.p[:, 0] / W, q) - 0.12
            V.w *= 0.35 + 0.65 * smooth(cy - .02, cy + 0.25, q)
            self.vuelos.append(V)
        # detrás, la pared
        t = frente(R.r, lambda u, v: np.maximum(cae(u, v) + 0.16, 13.15), OFF * 1.1, cola=0.7, seed=14)
        self.actos.append(Acto(R.r, t))
        self.actos.append(brisa(R, R.pl == 0, 15.6, 20.6, (16, 2), 900, seed=15))
        # coladas sueltas: la pared no para quieta
        g = rng(16)
        nieve = (R.T.astype(F32).min(2) > 120) & (R.pl > 0) & (np.arange(H)[:, None] < .72 * H)
        yy, xx = np.nonzero(nieve)
        for i in range(9):
            j = g.integers(0, len(yy))
            m = nieve & (np.hypot(np.arange(W)[None] - xx[j], (np.arange(H)[:, None] - yy[j]) * .6) < 46 * U)
            a = 15.3 + 0.30 * i
            self.vuelos.append(alud(R, lambda u, v, a=a, y0=yy[j] / H: a + 2.2 * np.maximum(v - y0 + .05, 0), 70, m, seed=20 + i, vida=1.2, g=620, v0=20, estira=1.5))
        # «la nieve no se sostiene»: se va, canal a canal, y queda la roca
        n2 = Ctx(W, H, 22).fbm(11, 3, sx=1.5, sy=.25)

        def suelta(u, v):
            r = n2[np.clip((np.asarray(v) * H).astype(int), 0, H - 1), np.clip((np.asarray(u) * W).astype(int), 0, W - 1)]
            return 17.9 + 1.35 * np.clip((np.asarray(v) - 0.12) / 0.62, 0, 1) + 1.9 * (r - 0.35) + 0.25 * np.abs(np.asarray(u) - .5)
        t = frente(Q.r, suelta, OFF * 0.55, cola=0.25, seed=30)
        self.actos.append(Acto(Q.r, np.maximum(t, 17.85)))
        cambia = np.abs(Q.T.astype(F32) - R.T.astype(F32)).max(2) > 26
        self.vuelos.append(alud(R, lambda u, v: np.maximum(suelta(u, v) - 0.02, 17.85), 5200, cambia & (lum(R.T.astype(F32)) > 95), seed=31, vida=1.15, g=1000, v0=30, estira=1.9, tiembla=0.10))


# ================================================================== 3 · treinta y uno
def fila(v=0.62, alto=118):
    """treinta y una marcas en pie: 3 de 1895, 10 de 1934, 16 de 1937 y 2 de 1950. → registro y grupo de cada una"""
    g = rng(31)
    gr = np.repeat([0, 1, 2, 3], [3, 10, 16, 2])
    x = np.arange(31) + 1.7 * gr
    x = (0.5 + (x - x.mean()) / (x.max() - x.min()) * 0.80) * W
    P = []
    for i in range(31):
        s = np.linspace(-0.5, 0.5, 7)
        h = alto * U * g.uniform(0.86, 1.12)
        P.append(np.c_[x[i] + h * (g.normal(0, .035) * s * 2 + g.normal(0, .03) * (1 - 4 * s ** 2)) + g.normal(0, 2), v * H + s * h + g.normal(0, 5)])
    c = np.clip(LANA * g.uniform(0.86, 1.0, (31, 1)) + g.normal(0, 5, (31, 1)), 0, 255)
    return haz(np.array(P), 15 * U * g.uniform(0.85, 1.15, 31), c, sem=np.arange(31) * 131 + 17, seco=0.30, masc=1), gr


class Marcas:
    """marcas que ya no son del lienzo: cada una sigue su camino. donde(i, t) → (x, y, escala, giro, color, ancho) o None"""

    def __init__(self, r, cuales, donde):
        self.P = r['P'].reshape(-1, 7, 2)[cuales]
        self.c0 = self.P.mean(1)
        self.w, self.col, self.sem, self.cu, self.donde = r['w0'][cuales], r['c0'][cuales], r['sem'][cuales], cuales, donde

    def en(self, t):
        P, w, c, s = [], [], [], []
        for j, i in enumerate(self.cu):
            q = self.donde(j, t)
            if q is None:
                continue
            x, y, e, a, co, an = q
            f = (self.P[j] - self.c0[j]) * e
            f = np.c_[f[:, 0] * np.cos(a) - f[:, 1] * np.sin(a), f[:, 0] * np.sin(a) + f[:, 1] * np.cos(a)]
            P.append(f + (x, y)); w.append(self.w[j] * an); c.append(self.col[j] if co is None else co); s.append(self.sem[j])
        return haz(np.array(P), w, np.array(c), sem=s, seco=0.25) if P else None


def nevada(a, b, n, vel=(900, 120), ancho=2.3, color=(168, 180, 212), seed=0, largo=0.050, vida=(0.5, 1.2)):
    """ventisca: trazos largos y casi horizontales, nunca copos (README §8)"""
    vx, vy = vel
    return Viento(n, lambda g, n: np.c_[g.uniform(-.5, 1.0, n) * W, g.uniform(-.1, 1.05, n) * H], lambda g, n, p: np.c_[g.uniform(.6, 1.4, n) * vx, g.normal(vy, abs(vy) * .5 + 20, n)], vida, ancho, color, a, b, seed, largo=largo, turb=14, seco=0.75)


class TreintaYUno(Escena):
    entra = 20.7

    def prepara(self):
        Q, G, C = Lamina('pelada'), Lamina('gaylay'), Lamina('campo')
        g = rng(3)
        self.cortes = [(20.72, acabado_suelo()), (26.6, G.ac), (31.0, C.ac), (32.9, acabado_suelo()), (34.1, acabado_suelo())]
        # ---- la pared se suelta por costillas; treinta y una se quedan de pie
        n = Ctx(W, H, 23).fbm(16, 3, sx=1.6, sy=.12)
        campo = lambda u, v: 20.78 + 1.3 * np.clip(1.9 * (n[np.clip((np.asarray(v) * H).astype(int), 0, H - 1), np.clip((np.asarray(u) * W).astype(int), 0, W - 1)] - .24), 0, 1) + 0.22 * np.asarray(v)
        self.actos.append(limpia(campo, 30, np.full((H, W), np.pi / 2, F32), seed=1, largo=(1.8, 3.6)))
        self.actos.append(limpia(lambda u, v: campo(u, v) + 0.35, 40, np.full((H, W), np.pi / 2, F32), seed=2, seco=0.0))
        self.vuelos.append(alud(Q, campo, 5600, fases=(2, 3, 4), seed=3, vida=0.9, g=1700, v0=40, estira=2.4, ladera=False, tiembla=0.10))
        r, gr = fila()
        c = centros(r)
        # cada marca sale de una costilla de la pared, justo encima de donde va a quedarse
        orden = g.permutation(31)
        tau = 21.75 + 0.75 * orden / 30
        P0 = r['P'].reshape(-1, 7, 2) * 1.0
        P0 = (P0 - P0.mean(1, keepdims=True)) * 2.1 + P0.mean(1, keepdims=True) + np.c_[g.normal(0, 40, 31), -g.uniform(.12, .38, 31) * H][:, None]
        col = blur(Q.limpio(), 3)[pix(P0.mean(1))]
        self.vuelos.append(Vuelo(r, 0, 31, tau, 0.95, (P0.astype(F32), r['w0'] * 0.9, col), lambda k, q, a, b: a + (b - a) * q[:, None], ease=lambda q: entra(q, 2.4), estela=0.6, alinea=0.0))
        self.vuelos.append(Marcas(r, np.arange(31), lambda j, t: (*c[j], 1, 0.0, None, 1) if tau[j] < t < 23.0 else None))      # posadas, pero todavía fuera del lienzo: la goma no las toca
        self.actos.append(Acto(r, np.full(31, 23.0)))

        def quita(k, a, ancho=34):
            P = r['P'].reshape(-1, 7, 2)[k]
            m = P.mean(1, keepdims=True)
            return Acto(goma(m + (P - m) * (1.0, 1.35), ancho * U, 0.0), np.atleast_1d(a) + 0 * np.arange(len(k)), suelo())
        # ---- 1895: tres que se van alejando
        k3, ts = np.array([0, 1, 2]), np.array([23.15, 23.95, 24.75])
        self.actos.append(quita(k3, ts + 0.02))

        def lejos(j, t):
            q = (t - ts[j]) / 2.5
            if q < 0 or q > 1:
                return None
            e = float(vaiven(q, 1.5))
            x0, y0 = c[j]
            x, y = x0 + (0.150 + 0.05 * j) * W * e + 6 * U * np.sin(9 * q + j) * (1 - e), y0 - (0.235 - .012 * j) * H * e ** 0.8 - abs(np.sin(11 * q)) * 5 * U * (1 - e)
            f = (1 - 0.86 * e)
            v = float(smooth(1.0, 0.86, q))
            return x + (160 * U) * (1 - v), y, f, 0.10 * np.sin(10 * q) * (1 - e) + 0.5 * (1 - v), LANA * (0.62 + 0.38 * (1 - e)), f * (0.4 + .6 * v)
        self.vuelos.append(Marcas(r, k3, lejos))
        self.vuelos.append(nevada(22.9, 31.0, 420, vel=(620, 70), ancho=15, color=(58, 64, 96), seed=40, largo=0.12, vida=(0.7, 1.5)))      # el aire mismo, a brochazos
        self.vuelos.append(nevada(23.4, 26.6, 260, seed=4))
        # ---- 1934: dos se acercan y son Gaylay y Merkl; a los otros ocho los tapa la nieve; los demás esperan lejos
        k2, k8, k18 = np.array([5, 6]), np.array([3, 4, 7, 8, 9, 10, 11, 12]), np.arange(13, 31)
        to = 26.35 + 0.020 * np.arange(18)
        self.actos += [quita(k2, 26.45), quita(k18, to + 0.02)]
        caras = np.array([(0.465, 0.27), (0.560, 0.30)]) * (W, H)

        def crece(j, t):
            q = (t - 26.42) / 0.60
            if q < 0 or q > 1.2:
                return None
            e = float(vaiven(np.clip(q, 0, 1), 1.9))
            return *(c[k2[j]] + (caras[j] + (0, .22 * H) - c[k2[j]]) * e), 1 + 2.6 * e, 0.10 * (1 if j else -1) * e, LANA + ((c_(150, 164, 140) if j == 0 else c_(176, 180, 190)) - LANA) * e, (1 + 6.0 * e) * float(smooth(1.2, 0.9, q))
        self.vuelos.append(Marcas(r, k2, crece))
        # los que esperan: una fila pequeña en la ventisca, a la derecha
        fx = lambda j: np.array([0.862 + 0.0066 * j, 0.300 + 0.006 * np.sin(3 * j)]) * (W, H)
        self.luces = np.load(MONT + '/../campo_luces.npy') * (W, H)
        por = np.argsort(self.luces[:, 0])                                                 # la de más a la izquierda, a la luz de más a la izquierda
        vu = 30.75 + 0.022 * np.arange(16)

        def espera(j, t):
            if t < to[j]:
                return None
            e = float(vaiven((t - to[j]) / 0.9, 2.0))
            p = c[k18[j]] + (fx(j) - c[k18[j]]) * e
            p = p + (0, -46 * U * np.sin(np.pi * e))
            f, co = 1 - 0.76 * e, LANA * (1 - 0.30 * e)
            if j < 16 and t > vu[j]:                                                      # y dieciséis vuelan a ser luz
                q = (t - vu[j]) / 0.72
                if q > 1:
                    return None
                e = float(vaiven(q, 2.0))
                d = self.luces[por[j]]
                m = 0.5 * (fx(j) + d) + (0, -0.20 * H)
                p = (1 - e) ** 2 * fx(j) + 2 * e * (1 - e) * m + e ** 2 * d
                return *p, 0.24 + 0.05 * e, 1.3 * np.sin(np.pi * e) * -1, co + (c_(255, 206, 128) - co) * e, 0.32 + 0.75 * e
            if j >= 16 and t > 31.2:
                return None
            return *p, f, 0.0, co, f * 1.25
        self.vuelos.append(Marcas(r, k18, espera))
        # ocho bajo la nieve: se borran de arriba abajo, sin ruido
        t8 = 26.55 + 0.10 * rng(5).permutation(8)
        self.actos.append(quita(k8, t8))
        self.vuelos.append(Suelta(((r['P'].reshape(-1, 7, 2)[k8]).astype(F32), r['w0'][k8], r['c0'][k8]), t8 - 0.02, vida=0.55, g=500, v0=10, viento=(700, 0), giro=1.0, seed=6))
        # el cuadro nace de esas dos marcas hacia fuera
        d = lambda u, v: np.minimum(np.hypot((u - caras[0, 0] / W) * 1.78, (v - caras[0, 1] / H) * .62), np.hypot((u - caras[1, 0] / W) * 1.78, (v - caras[1, 1] / H) * .62))
        pe = G.pl[pix(centros(G.r))] > 0
        t = frente(G.r, lambda u, v: 26.92 + 1.25 * d(u, v), OFF * 0.95, cola=0.5, seed=7) + np.where(pe, 0, 0.35)
        self.actos.append(Acto(G.r, t))
        self.vuelos.append(nevada(26.4, 31.2, 520, vel=(1150, 150), seed=8))
        self.vuelos.append(nevada(26.8, 31.1, 60, vel=(900, 110), ancho=6.5, color=(206, 214, 236), seed=9, largo=0.045))
        self.actos.append(brisa(G, G.pl > 0, 29.0, 30.7, n=900, jit=0.7, seed=10))
        # ---- el viento se los lleva, de izquierda a derecha
        n3 = Ctx(W, H, 24).fbm(9, 3, sx=.4, sy=2.2)
        campo3 = lambda u, v: 30.66 + 0.60 * np.asarray(u) + 0.16 * (n3[np.clip((np.asarray(v) * H).astype(int), 0, H - 1), np.clip((np.asarray(u) * W).astype(int), 0, W - 1)] - .4)
        self.actos += [limpia(campo3, 34, np.full((H, W), 0.08, F32), seed=11), limpia(lambda u, v: campo3(u, v) + 0.14, 46, np.full((H, W), 0.08, F32), seed=12, seco=0.0)]
        self.vuelos.append(alud(G, campo3, 3600, (G.pl > 0) | (lum(G.T.astype(F32)) > 80), fases=(3, 4), seed=13, vida=0.8, g=60, v0=0, viento=(1500, 90), estira=2.2, giro=.8, ladera=False))
        # ---- 1937: cada luz pinta su tienda; luego, la noche alrededor
        yy, xx = np.mgrid[0:H, 0:W].astype(F32)
        dl = np.min([np.hypot(xx - x, yy - y) for x, y in self.luces], 0) / U
        lle = np.sort(vu)[-1] + 0.72
        t = frente(C.r, lambda u, v: 31.38 + 0.0017 * dl[np.clip((v * H).astype(int), 0, H - 1), np.clip((u * W).astype(int), 0, W - 1)] + 0.16 * rng(14).random(len(u)), OFF * 0.75, cola=0.35, seed=14)
        t = np.where(t > 32.2, 32.2 + 0.32 * (t - 32.2), t)                                # todo pintado antes de que baje el blanco
        self.actos.append(Acto(C.r, np.minimum(t, 32.8)))
        self.lle = lle
        # ---- el blanco baja sin ruido y las tapa
        self.blanco()
        self.cuenta(r, c)

    def blanco(self):
        g = rng(15)
        for i, (w, a, dens) in enumerate(((58, 0.0, .50), (30, 0.16, .60), (15, 0.34, .95))):
            w_ = w * U
            paso = dens * w_
            gx, gy = np.meshgrid(np.arange(-1, int(W / paso) + 2), np.arange(-1, int(H / paso) + 2))
            p = np.c_[gx.ravel(), gy.ravel()] * paso + g.random((gx.size, 2)) * paso
            if i == 2:
                p = p[g.random(len(p)) < .42]
            m = len(p)
            an = -0.16 + g.normal(0, .13, m)
            s = np.linspace(-1, 1, 5)[None, :, None] * np.stack([np.cos(an), np.sin(an)], -1)[:, None] * (w_ * g.uniform(1.4, 3.2, m))[:, None, None]
            u, v = p[:, 0] / W, p[:, 1] / H
            col = c_(214, 219, 232) + (c_(232, 230, 228) - c_(214, 219, 232)) * smooth(-.6, .6, np.sin(5 * u + 3 * v) + g.normal(0, .5, m))[:, None] + g.normal(0, 3.5, (m, 1))
            baja = 32.86 + a + 1.02 * (1 - (1 - np.clip(v + 0.10 * np.sin(4 * u + 1) + .06 * g.normal(size=m) + .05, 0, 1)) ** 1.15)
            self.actos.append(Acto(haz(p[:, None] + s, w_, col, sem=g.integers(0, 2 ** 31, m), seco=0.12 if i < 2 else .4, masc=1), baja))

    def cuenta(self, r, c):
        """treinta y una marcas sobre el blanco, contadas"""
        d = {k: v.copy() for k, v in r.items()}
        g = rng(16)
        d['c0'] = np.clip(c_(84, 96, 138) * g.uniform(.86, 1.12, (31, 1)), 0, 255).astype(F32)
        d['c1'] = d['c0'].copy()
        self.actos.append(Acto(d, 34.22 + np.arange(31) * 1.62 / 30))


# ================================================================== 4 · uno
def en_mapa(m, u, v):
    return m[np.clip((np.asarray(v) * H).astype(int), 0, H - 1), np.clip((np.asarray(u) * W).astype(int), 0, W - 1)]


def rehace(L, zona, tau_de, ancho=70, seco=0.0):
    """la goma muerde el borde de lo que se queda: esos trazos se vuelven a dar enseguida. zona: lo que se queda; tau_de(u, v): cuándo pasó la goma"""
    d = cv2.distanceTransform(zona.astype(np.uint8), cv2.DIST_L2, 5)
    c = centros(L.r)
    x = d[pix(c)]
    q = (x > 0) & (x < ancho * U) & (L.r['fase'] >= 2)
    return Acto(elige(L.r, q), tau_de(c[q, 0] / W, c[q, 1] / H) + 0.10 + 0.05 * L.r['fase'][q])


def despinta(zona, orden, rumbo=None, seed=0, ancho=34, otra=.11):
    """quita solo la zona, sin morder lo de al lado: goma ancha por dentro, y junto al borde una fina que lo sigue. → cuatro actos"""
    d = cv2.distanceTransform(zona.astype(np.uint8), cv2.DIST_L2, 5)
    b = blur(np.minimum(d, 60 * U), 4 * U)
    gy, gx = np.gradient(b)
    borde = (np.arctan2(gy, gx) + np.pi / 2).astype(F32)                                # a lo largo del borde
    k = 2.0 * ancho * U
    o2 = lambda u, v: orden(u, v) + otra
    fin = dict(largo=(.6, 1.5), ancho=9)
    return [limpia(orden, ancho, rumbo, d > k, seed=seed), limpia(orden, rumbo=borde, donde=(d > 4.2 * U) & (d < k * 1.5), seed=seed + 1, **fin),
            limpia(o2, ancho * 1.2, rumbo, d > k * 1.2, seed=seed + 2, seco=0.0), limpia(o2, rumbo=borde, donde=(d > 3.8 * U) & (d < k * 1.7), seed=seed + 3, seco=0.0, **fin)]


class Camina:
    """Buhl, pequeño, a trazos. Cuatro posturas que se repintan a mano, doce veces menos que el cine: por eso tiembla como tiembla un dibujo"""
    ALTO = 240

    def __init__(self, desde, hasta_, t0, t1, alto=(236, 176), nace=0.55, paso=0.215):
        from figuras import trae
        self.po = []
        for i in range(4):
            F, a, I = trae(f'../salida/anda_{i}.exr', W, H, 1.55)
            y, x = np.nonzero(a > .5)
            # visto tan pequeño, el bombacho se come las piernas y parece que va de rodillas: del faldón a la bota se estira el dibujo
            y0, al_ = y.min(), y.max() - y.min()
            k0, k1, k = y0 + .53 * al_, y0 + .845 * al_, 1.62
            yo = np.arange(H + 400, dtype=F32)
            yo = np.where(yo < k0, yo, np.where(yo < k0 + (k1 - k0) * k, k0 + (yo - k0) / k, yo - (k1 - k0) * (k - 1)))
            mx, my = np.meshgrid(np.arange(W, dtype=F32), yo.astype(F32))
            F, a = (cv2.remap(q, mx, my, cv2.INTER_LINEAR, borderValue=0) for q in (F.astype(F32), a.astype(F32)))
            y, x = np.nonzero(a > .5)
            y0, y1, x0, x1 = y.min(), y.max(), x.min(), x.max()
            e = self.ALTO / (y1 - y0)
            q = np.s_[y0:y1 + 1, x0:x1 + 1]
            f = lambda z: cv2.resize(z[q].astype(F32), None, fx=e, fy=e, interpolation=cv2.INTER_AREA)
            F, A = f(F), f(a)
            tr = np.median(x[y < y0 + .45 * (y1 - y0)])                                # el tronco es lo que avanza por igual
            self.po.append((F, A, ((tr - x0) * e, (y1 - y0) * e)))
        self.a, self.b, self.t0, self.t1, self.al, self.nace, self.paso = np.array(desde) * (W, H), np.array(hasta_) * (W, H), t0, t1, alto, nace, paso
        self.r = {}

    def _trazos(self, i, sem):
        F, A, (tx, ty) = self.po[i]
        g = rng(sem)
        l = blur(lum(F), 2.5)
        gy, gx = np.gradient(l)
        th = 0.5 * np.arctan2(2 * blur(gx * gy, 5), blur(gx * gx, 5) - blur(gy * gy, 5)) + np.pi / 2
        P, w, c = [], [], []
        for an, pa, la, k in ((7.5, 4.2, 10, 1.0), (4.6, 2.8, 6.5, .9), (2.6, 2.2, 4.5, .6)):
            hh, ww = A.shape
            x, y = np.meshgrid(np.arange(0, ww, pa), np.arange(0, hh, pa))
            p = np.c_[x.ravel(), y.ravel()] + g.uniform(-.5, .5, (x.size, 2)) * pa
            ix = np.clip(p.astype(int), 0, (ww - 1, hh - 1))
            q = (A[ix[:, 1], ix[:, 0]] > .6) & (g.random(len(p)) < k)
            p, ix = p[q], ix[q]
            t = th[ix[:, 1], ix[:, 0]] + g.normal(0, .15, len(p))
            s_ = np.linspace(-1, 1, 4)[None, :, None] * np.stack([np.cos(t), np.sin(t)], -1)[:, None] * (la * g.uniform(.5, 1, len(p)))[:, None, None]
            P.append(p[:, None] + s_ - (tx, ty)); w.append(an * g.uniform(.7, 1.1, len(p)))
            G = blur3(F, 1.6)[ix[:, 1], ix[:, 0]]
            c.append(np.clip(G + g.normal(0, 5, (len(p), 1)), 0, 255))
        return np.concatenate(P), np.concatenate(w), np.concatenate(c)

    def donde(self, t):
        q = np.clip((t - self.t0) / (self.t1 - self.t0), 0, 1)
        k = np.floor(q * (self.t1 - self.t0) / self.paso)
        q = min(k * self.paso / (self.t1 - self.t0), 1.0)
        return self.a + (self.b - self.a) * q, self.al[0] + (self.al[1] - self.al[0]) * q, int(k)

    def en(self, t):
        if t < self.t0 - self.nace or t > self.t1 + 0.12:
            return None
        p, al, k = self.donde(t)
        if k not in self.r:
            self.r[k] = self._trazos(k % 4, k + 11)
        P, w, c = self.r[k]
        n = len(P)
        if t < self.t0:                                                                # nace trazo a trazo, sobre la marca
            n = int(n * np.clip((t - self.t0 + self.nace) / self.nace, 0.02, 1) ** 1.3)
        e = al * U / self.ALTO
        sombra = np.array([[(-80, -3), (.35 * self.ALTO, 5), (.9 * self.ALTO, 13)], [(-52, 4), (.45 * self.ALTO, 11), (.75 * self.ALTO, 16)]], F32)
        S = haz(sombra * e + p, np.array([13, 9]) * e, (150, 158, 200), sem=[k, k + 1], seco=.35)
        return une(S, haz(P[:n] * e + p, w[:n] * e, c[:n], sem=np.arange(n) * 31 + k, seco=.15))

    def huellas(self):
        """los pasos, que se quedan en el lienzo"""
        P, t = [], []
        g = rng(77)
        n = int((self.t1 - self.t0) / self.paso)
        for k in range(1, n):
            if k % 2:
                p, al, _ = self.donde(self.t0 + (k + .5) * self.paso)
                e = al * U / self.ALTO
                y = p[1] + (4 if k % 4 == 1 else -3) * e + g.normal(0, .8)
                x = p[0] - 40 * e
                P.append([(x - 11 * e, y), (x, y + 1.2), (x + 11 * e, y + .5)]); t.append(self.t0 + (k + 1) * self.paso)
        return Acto(haz(np.array(P), 9 * U * .62, (150, 158, 198), sem=np.arange(len(P)) * 5, seco=.3, masc=1), np.array(t))


def blur3(F, s):
    return np.stack([blur(F[..., i], s) for i in range(3)], -1)


def une(a, b):
    """dos registros en uno"""
    d = {k: np.concatenate([a[k], b[k]]) for k in a if k != 'ini'}
    d['ini'] = np.concatenate([a['ini'], b['ini'] + len(a['P'])])
    return d


class Uno(Escena):
    entra = 37.0

    def prepara(self):
        M, C = Lamina('meseta'), Lamina('cumbre')
        self.cortes = [(37.05, M.ac), (42.3, acabado_suelo()), (45.05, C.ac)]
        r, gr = fila()
        g = rng(41)
        # ---- el viento sopla nieve sobre las treinta y una
        n = 1500
        p = np.c_[g.uniform(-.05, 1.05, n) * W, g.normal(.62, .055, n) * H]
        an = -.05 + g.normal(0, .08, n)
        s = np.linspace(-1, 1, 5)[None, :, None] * np.stack([np.cos(an), np.sin(an)], -1)[:, None] * (g.uniform(40, 120, n) * U)[:, None, None]
        T_ = blur3(M.T.astype(F32), 20)
        col = np.clip(0.5 * T_[pix(p)] + 0.5 * c_(222, 224, 232) + g.normal(0, 4, (n, 1)), 0, 255)
        self.actos.append(Acto(haz(p[:, None] + s, 24 * U * g.uniform(.6, 1.2, n), col, sem=np.arange(n) * 9 + 1, seco=.3, masc=1), 37.05 + .62 * p[:, 0] / W + .18 * g.random(n)))
        self.vuelos.append(nevada(36.95, 38.3, 260, vel=(1500, 40), ancho=9, color=(236, 236, 238), seed=42, largo=.05, vida=(.3, .7)))
        d = r['P'].reshape(-1, 7, 2)
        A = d.astype(F32), r['w0'] * .8, np.clip(c_(84, 96, 138) * g.uniform(.86, 1.12, (31, 1)), 0, 255).astype(F32)
        self.vuelos.append(Suelta(A, 37.05 + .62 * A[0].mean(1)[:, 0] / W, vida=.7, g=60, v0=0, viento=(1500, -60), giro=1.0, seed=43, fin=.1, estira=1.5))
        # ---- la meseta: primero el cielo
        cielo = M.pl == 0
        cerca = (M.D > 0) & (M.D < 2450)
        cerca = cv2.morphologyEx(cerca.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)) > 0
        lomo = np.where(cerca.any(0), cerca.argmax(0), H).astype(F32)                      # la loma sigue por la derecha sin el escalón donde acaba la pirámide
        lomo = lomo + (blur(np.maximum(lomo, H * .30)[None], 60)[0] - lomo) * smooth(1430, 1500, np.arange(W))
        cerca = (np.arange(H)[:, None] >= lomo[None]) & ~cielo
        pir = (M.pl == 1) & ~cerca
        c = centros(M.r)
        z = np.where(cielo[pix(c)], 0, np.where(pir[pix(c)], 1, 2))
        u, v = c[:, 0] / W, c[:, 1] / H
        t = np.choose(z, [37.45 + .55 * u + .2 * v, 38.0 + .6 * v + .2 * np.abs(u - .55), 38.2 + .55 * v + .25 * np.abs(u - .3)]) + OFF[M.r['fase']] * .9 + g.normal(0, .04, len(u))
        self.actos.append(Acto(M.r, t))
        self.actos.append(brisa(M, cielo, 39.8, 42.3, (34, -3), 700, seed=44))
        nieve = nevada(39.5, 45.4, 420, vel=(520, -10), ancho=3.0, color=(250, 246, 238), seed=45, largo=.06, vida=(.6, 1.3))
        nieve.p[:, 1] = g.uniform(.62, 1.0, 420) * H
        self.vuelos.append(nieve)
        # ---- y un trazo más, el que hace treinta y dos: ese anda
        ini, fin = (.215, .815), (.600, .662)
        ca = Camina(ini, fin, 39.35, 45.0)
        m = np.array([[(ini[0] * W, ini[1] * H - 118 * U), (ini[0] * W + 3, ini[1] * H - 60 * U), (ini[0] * W - 1, ini[1] * H)]], F32)
        marca = haz(m, 15 * U, (92, 70, 58), sem=[3], seco=.3)

        class Marca:
            def en(self, t):
                if not 38.45 < t < 39.42:
                    return None
                q = float(smooth(38.45, 38.62, t))
                d = {k: x.copy() for k, x in marca.items()}
                d['P'] = np.linspace(m[0, 0], m[0, 0] + (m[0, 2] - m[0, 0]) * q, 3).astype(F32)
                d['w0'] = d['w1'] = (marca['w0'] * smooth(39.42, 39.05, t)).astype(F32)
                return d
        # ---- se le cae el cielo
        n1 = Ctx(W, H, 25).fbm(5, 4, sx=.7, sy=1.4)
        fc = lambda u, v: 42.24 + .62 * np.asarray(u) + .28 * (np.asarray(v)) + .5 * (en_mapa(n1, u, v) - .5)
        self.actos += despinta(cielo, fc, np.full((H, W), 1.5, F32), 46)
        self.vuelos.append(alud(M, fc, 2600, cielo, seed=48, vida=.9, g=1300, v0=20, ladera=False, estira=1.7))
        # ---- se le cae la montaña
        fp = lambda u, v: 43.55 + .75 * np.clip((np.asarray(v) - .33) / .35, 0, 1) + .4 * (en_mapa(n1, u, v) - .5)
        self.actos += despinta(pir | cielo, fp, np.full((H, W), 1.45, F32), 52, 28)
        self.vuelos.append(alud(M, fp, 2300, pir, seed=51, vida=1.0, g=1100, v0=20, estira=1.8))
        self.actos.append(ca.huellas())
        self.vuelos += [Marca(), ca]
        # ---- el trazo que era Buhl crece y es el mástil del piolet
        eje = np.load(MONT + '/../cumbre_eje.npy') * (W, H)
        pie, cab = eje
        p0 = np.array(fin) * (W, H)
        P0, P1 = np.array([p0 - (0, 108 * U), p0]), np.array([cab, pie])

        class Crece:
            def en(self, t):
                if not 44.95 < t < 46.3:
                    return None
                e = float(vaiven(np.clip((t - 44.95) / .62, 0, 1), 2.0))
                Q = P0 + (P1 - P0) * e
                P = np.linspace(Q[0], Q[1], 6)[None]
                w = (17 + 5 * e) * U
                k = float(smooth(46.3, 46.0, t))
                return haz(P, [w * k], c_(120, 88, 68) + (c_(122, 82, 56) - c_(120, 88, 68)) * e, sem=[9], seco=.25)
        # ---- la cumbre se pinta alrededor
        c = centros(C.r)
        z = C.pl[pix(c)]
        dx, dy = (c - pie).T / W
        ro = np.hypot(dx, dy * 1.5)
        t = np.choose(z, [45.30 + .55 * ro + .0 * dx, 45.42 + .75 * ro, 45.36 + .80 * ro, 45.62 - .35 * dy]) + OFF[C.r['fase']] * np.where(z == 3, .75, 1.0) + g.normal(0, .04, len(ro)) + .3 * (C.r['fase'] >= 4) * g.random(len(ro)) ** 1.5
        t = tras(C.r, np.maximum(t, 45.46 + .10 * ro), C.pl == 3, np.full((H, W), 46.3, F32), 18, OFF * .4)      # nada antes de que el piolet toque la nieve
        self.actos.append(Acto(C.r, t))
        self.vuelos.append(alud(M, lambda u, v: 45.25 + .9 * np.hypot(u - .67, v - .77), 900, cerca, seed=52, vida=.8, g=900, v0=20, ladera=False))
        self.vuelos.append(Crece())
        self.actos.append(brisa(C, C.pl == 0, 47.0, 48.25, (22, 1), 600, seed=53))


# ================================================================== 5 · la noche
VUELTA = (48.22, 1.62)                                                                # cuándo echa a andar la sombra y cuánto tarda en dar la vuelta


def giro(q):
    """el reloj: arranca despacio, corre y se posa"""
    return 0.25 * q + 0.75 * vaiven(q, 1.9)


class Noche(Escena):
    """la sombra del piolet da la vuelta entera, como la aguja de un reloj, y barre el día"""
    entra = 48.2

    def prepara(self):
        C, N = Lamina('cumbre'), Lamina('noche')
        g = rng(5)
        self.cortes = [(48.25, N.ac)]
        pie = np.load(MONT + '/../cumbre_eje.npy')[0] * (W, H)
        a0 = np.arctan2(.985 * H - pie[1], .487 * W - pie[0])
        qs = np.linspace(0, 1, 500)
        gs = giro(qs)

        def hora(u, v):
            an = np.arctan2(np.asarray(v) * H - pie[1], np.asarray(u) * W - pie[0])
            f = np.mod(an - a0, 2 * np.pi) / (2 * np.pi)
            return VUELTA[0] + VUELTA[1] * np.interp(f, gs, qs)
        yy, xx = np.mgrid[0:H, 0:W].astype(F32)
        rad = np.arctan2(yy - pie[1], xx - pie[0]).astype(F32)
        self.actos += [limpia(hora, 32, rad, seed=1), limpia(lambda u, v: hora(u, v) + .05, 40, rad, seed=2, seco=0.0)]
        self.vuelos.append(alud(C, hora, 3600, fases=(3, 4), seed=3, vida=.55, g=500, v0=40, ladera=False, estira=1.2))

        class Aguja:
            def en(self, t):
                q = (t - VUELTA[0]) / VUELTA[1]
                if q < 0 or q > 1.25:
                    return None
                an = a0 + 2 * np.pi * float(np.interp(min(q, 1), qs, gs))
                la = 1500 * U * float(smooth(-.12, .12, q) * .55 + .45) * float(smooth(1.25, 1.0, q))
                out = []
                for j, (da, w, k) in enumerate(((0, 26, 1.0), (-.018, 17, .96), (.014, 13, .9), (-.045, 9, .8), (-.085, 6, .7))):   # detrás, las hebras del pincel
                    d = np.array([np.cos(an + da), np.sin(an + da)])
                    out.append((pie + np.linspace(6 * U, la * k, 7)[:, None] * d, w * U))
                return haz(np.array([o[0] for o in out]), np.array([o[1] for o in out]), np.array([(38, 52, 118), (46, 60, 128), (30, 42, 98), (60, 74, 140), (70, 84, 150)]), sem=np.arange(5) * 7 + int(t * 12), seco=.35)
        self.vuelos.append(Aguja())
        # ---- la noche se pinta donde ya ha pasado; Buhl, al final
        r = N.r
        c = centros(r)
        z = N.pl[pix(c)]
        f = r['fase']
        yo = (z >= 3) & (z <= 6)
        t = np.minimum(hora(c[:, 0] / W, c[:, 1] / H) + .22, 49.75) + OFF[f] * .95 + g.normal(0, .05, len(f)) + .45 * (f >= 4) * g.random(len(f)) ** 1.5
        fig = (N.pl >= 3) & (N.pl <= 6)
        cerca = cv2.dilate(fig.astype(np.uint8), np.ones((19, 19), np.uint8))[pix(c)] > 0
        z = np.where(cerca & ~yo & (np.abs(r['c0'] - c_(60, 58, 80)).max(1) > 70) & (r['c0'][:, 0] > r['c0'][:, 2] + 30), 4, z)      # lo que ya es suyo aunque caiga fuera
        yo = (z >= 3) & (z <= 6)
        alt = np.clip((c[:, 1] / H - .05) / .95, 0, 1)
        tb = 50.35 + np.choose(np.clip(z - 3, 0, 3), [.45, 0, .32, .55]) + .42 * alt + OFF[f] * .62
        t = np.where(yo, tb, t)
        tf = np.zeros((H, W), F32) + 51.2
        t = tras(r, t, fig, tf, 22, OFF * .4)
        self.actos.append(Acto(r, t))
        # ---- vive: las estrellas laten, la roca respira y él también
        self.actos.append(brisa(N, N.pl == 0, 51.6, 60.2, (10, 1), 380, seed=6))
        self.actos.append(brisa(N, (N.pl == 2) | (N.pl == 1), 51.8, 60.2, n=700, jit=.8, seed=7))
        self.actos.append(brisa(N, fig & ~(cv2.dilate((N.pl == 6).astype(np.uint8), np.ones((21, 21), np.uint8)) > 0), 51.9, 60.2, n=700, jit=.6, seed=8, fases=(4, 5, 6)))
        boca = np.array((.2735, .262)) * (W, H)
        for i, a in enumerate(np.arange(51.7, 60.0, 1.62)):                             # el vaho: seis respiraciones largas
            self.vuelos.append(Viento(34, lambda g, n: boca + g.normal(0, 3 * U, (n, 2)), lambda g, n, p: np.c_[g.uniform(26, 92, n), g.uniform(-30, 2, n)], (.6, 1.25), 7.0, (158, 160, 188), a, a + .5, 60 + i, largo=.10, turb=9, seco=.8))


# ================================================================== 6 · lo que devuelve
class Devuelve(Escena):
    """el alba llena el hueco; todo lo demás se va; y con esa luz se pintan unas manos"""
    entra = 60.25

    def prepara(self):
        N, A, M, G = Lamina('noche'), Lamina('companero'), Lamina('manos'), Lamina('glaciar')
        g = rng(6)
        self.cortes = [(60.3, A.ac), (61.0, acabado_suelo()), (62.35, M.ac), (66.05, acabado_suelo()), (66.5, G.ac)]
        hueco = N.pl == 7
        # ---- el hueco se llena de luz, de arriba abajo
        c = centros(A.r)
        self.actos.append(Acto(A.r, 60.30 + .55 * np.clip(c[:, 1] / H, 0, 1) + OFF[A.r['fase']] * .38 + g.normal(0, .03, len(c))))
        # ---- se va todo lo que no es esa luz
        dh = cv2.distanceTransform((~hueco).astype(np.uint8), cv2.DIST_L2, 5) / U
        yy, xx = np.mgrid[0:H, 0:W].astype(F32)
        qm = 61.02 + .92 * (1 - np.clip(dh / 900, 0, 1)) + .10 * np.sin(9 * xx / W + 5 * yy / H)
        cuerpo = cv2.dilate(((N.pl >= 3) & (N.pl <= 6) & (xx < .48 * W)).astype(np.uint8), np.ones((45, 45), np.uint8)) > 0      # una persona no se borra a trozos: se suelta entera, de una vez
        qm = np.where(cuerpo, 61.12 + .13 * Ctx(W, H, 71).fbm(14, 3), qm).astype(F32)
        q = lambda u, v: en_mapa(qm, u, v)
        self.actos += [limpia(q, 34, N.ru.astype(F32), dh > 70, seed=1), limpia(q, 13, N.ru.astype(F32), (dh > 14) & (dh < 120), seed=2, largo=(.8, 1.5)),
                       limpia(lambda u, v: q(u, v) + .10, 44, donde=dh > 92, seed=3, seco=0.0), limpia(lambda u, v: q(u, v) + .10, 14, donde=(dh > 15) & (dh < 130), seed=4, seco=0.0, largo=(.8, 1.5))]
        self.vuelos.append(alud(N, q, 6200, (dh > 12) & ~(cv2.dilate(((N.pl == 6) & (yy < .4 * H)).astype(np.uint8), np.ones((41, 41), np.uint8)) > 0), fases=(2, 3, 4), seed=5, vida=.85, g=1300, v0=30, ladera=False, estira=1.6, tiembla=.08))
        # ---- y la luz echa a volar: aterriza siendo manos, madera y hierro
        rm = M.r
        f1 = np.flatnonzero(rm['fase'] <= 2)
        f1 = f1[g.permutation(len(f1))[:1500]]
        dst = centros(rm)[f1]
        eje = lambda p: p[:, 0] / W
        f1 = f1[np.argsort(eje(dst))]
        dst = centros(rm)[f1]
        rv = elige(rm, f1)
        n = len(f1)
        dentro = np.isin(A.r['fase'], (3, 4)) & hueco[pix(centros(A.r))]
        qa = np.flatnonzero(dentro)
        qa = qa[g.choice(len(qa), n, replace=len(qa) < n)]
        ca = centros(A.r)[qa]
        qa = qa[np.argsort(ca[:, 0] + .4 * ca[:, 1])]
        da = elige(A.r, qa)
        sale_ = 61.95 + .75 * np.clip((np.arange(n) / n) + g.normal(0, .06, n), 0, 1)
        dur = g.uniform(.62, .95, n)
        tau = sale_ + dur
        lado = g.normal(0, 1, n)

        def ruta(k, e, a, b):
            m = .5 * (a + b) + np.c_[np.zeros(len(k)), -.17 * H * (1 + .4 * lado[k])] + np.c_[-(b - a)[:, 1], (b - a)[:, 0]] * (.16 * lado[k])[:, None]
            e = e[:, None]
            return (1 - e) ** 2 * a + 2 * e * (1 - e) * m + e ** 2 * b
        self.vuelos.append(Vuelo(rv, 0, n, tau, dur, (remuestrea(da, 0, n, 7), da['w0'] * 1.4, da['c0']), ruta))
        self.actos.append(Acto(rv, tau))
        # la luz se gasta a medida que sale
        ca = centros(da)
        orden = np.argsort(ca[:, 0] + .4 * ca[:, 1])
        ks = (ca[:, 0] + .4 * ca[:, 1])[orden]
        gasta = lambda u, v: 61.98 + .75 * np.clip(np.interp(np.asarray(u) * W + .4 * np.asarray(v) * H, ks, np.linspace(0, 1, n)), 0, 1) + .06 * np.sin(np.asarray(v) * 60)
        zona = cv2.dilate(hueco.astype(np.uint8), np.ones((61, 61), np.uint8)) > 0
        self.actos += [limpia(gasta, 24, np.full((H, W), 1.4, F32), zona, seed=7), limpia(lambda u, v: gasta(u, v) + .08, 34, np.full((H, W), 1.4, F32), zona, seed=8, seco=0.0)]
        # el resto de las manos
        ot = np.ones(len(rm['fase']), bool)
        ot[f1] = False
        ro = elige(rm, ot)
        c = centros(ro)
        t = 62.72 + .60 * c[:, 0] / W + .22 * np.abs(c[:, 1] / H - .4) + OFF[ro['fase']] * .62 + g.normal(0, .04, len(c))
        self.actos.append(Acto(ro, np.maximum(t, 62.40)))
        fig = M.I > 0
        self.actos.append(brisa(M, fig & (M.I != 1), 64.2, 66.0, n=700, jit=.6, seed=9, fases=(4, 5, 6)))
        self.manos_a_hielo(M, G, g)

    def manos_a_hielo(self, M, G, g):
        """las manos sueltan; la madera se queda sola un instante, y es ya el filo del hielo"""
        no = np.isin(M.I, (1, 2, 4))
        q = lambda u, v: 66.05 + .42 * np.clip((1.05 - np.asarray(v)) / .9, 0, 1) + .06 * np.sin(40 * np.asarray(u))
        ma = M.I == 5
        z = (cv2.dilate(no.astype(np.uint8), np.ones((29, 29), np.uint8)) > 0) & ~ma
        self.actos += despinta(z, q, M.ru.astype(F32), 20, 26, .08)
        self.vuelos.append(alud(M, q, 1900, no, seed=22, vida=.8, g=1500, v0=30, ladera=False, estira=1.4, tiembla=.08))
        # el filo del glaciar
        hielo = (G.I > 0)
        bota = (G.I == 3) | (G.I == 4)
        filo = np.where(hielo & ~bota, 1, 0).argmax(0).astype(F32)
        xb = np.flatnonzero(bota.any(0))
        k = np.ones(W, bool)
        k[max(xb.min() - 12, 0):xb.max() + 12] = False
        filo = np.interp(np.arange(W), np.flatnonzero(k), filo[k])
        self.filo = filo = blur(filo[None].astype(F32), 8)[0]
        # la vara entera, hebra a hebra: la misma madera, y al llegar ya es hielo
        ym, xm = np.nonzero(ma)
        m_, b_ = np.polyfit(xm, ym, 1)
        for _ in range(3):                                                              # sin contar la cruz del piolet
            k = np.abs(ym - m_ * xm - b_) < 40
            m_, b_ = np.polyfit(xm[k], ym[k], 1)
        x1 = xm[np.abs(ym - m_ * xm - b_) < 30].max() - 20
        medio = .5 * np.median(ma[:, 100:900].sum(0))
        madera, nieve = blur3(M.T.astype(F32), 2), blur3(G.T.astype(F32), 5)

        class Vara:
            n = 110

            def __init__(self):
                h = rng(29)
                lo = h.uniform(.10, .30, self.n)
                self.s = h.random(self.n)[:, None] * (1 - lo)[:, None] + np.linspace(0, 1, 16)[None] * lo[:, None]
                self.d0 = h.uniform(-.92, .92, self.n) * medio
                self.d1 = (3 + 30 * (self.d0 / medio + .92) / 1.84) * U
                self.w = h.uniform(5, 12, self.n) * U
                self.r = h.uniform(-.09, .09, self.n)
                P = self.sitio(np.zeros(self.n))
                q = pix(P[:, 8])
                self.c0 = madera[q]
                es = ma[q]                                                              # donde había una mano, la hebra toma el color de otra que sí es madera
                self.c0[~es] = self.c0[h.choice(np.flatnonzero(es), int((~es).sum()))]
                q = pix(self.sitio(np.ones(self.n))[:, 8] + (0, 8 * U))
                self.c1 = nieve[q]
                es = (cv2.dilate(bota.astype(np.uint8), np.ones((25, 25), np.uint8)) == 0)[q]
                self.c1[~es] = self.c1[h.choice(np.flatnonzero(es), int((~es).sum()))]

            def sitio(self, e):
                e = e[:, None]
                x = self.s * x1
                A = np.stack([x, m_ * x + b_ + self.d0[:, None]], -1)
                x = self.s * (W + 40) - 20
                B = np.stack([x, np.interp(x, np.arange(W), filo) + self.d1[:, None]], -1)
                return A + (B - A) * e[..., None] + np.stack([0 * x, -70 * U * np.sin(np.pi * e) * np.sin(np.pi * self.s)], -1)

            def forma(self, e, vivo=1.0):
                ei = np.clip(e + self.r * np.sin(np.pi * e), 0, 1)
                return haz(self.sitio(ei).astype(F32), self.w * (1 + .4 * np.sin(np.pi * e)) * vivo, self.c0 + (self.c1 - self.c0) * smooth(.45, 1, ei)[:, None], sem=np.arange(self.n) * 13 + 3, seco=.32, masc=1)

            def en(self, t):
                if not 66.52 < t < 67.34:
                    return None
                return self.forma(float(vaiven(np.clip((t - 66.68) / .64, 0, 1), 2.2)), float(smooth(66.52, 66.62, t)))
        va = Vara()
        self.vuelos.append(va)
        self.actos.append(Acto(va.forma(1.0), np.full(va.n, 67.33)))
        z = cv2.dilate(ma.astype(np.uint8), np.ones((29, 29), np.uint8)) > 0
        qm = lambda u, v: 66.63 + .04 * np.asarray(u)
        self.actos += [limpia(qm, 26, np.full((H, W), -.26, F32), z, seed=23), limpia(lambda u, v: qm(u, v) + .04, 32, np.full((H, W), -.26, F32), z, seed=24, seco=0.0)]
        rg = G.r
        # el hielo baja desde el filo; la bota, al final
        ro = rg
        c = centros(ro)
        es = bota[pix(c)]
        db = np.clip((c[:, 1] - filo[np.clip(c[:, 0].astype(int), 0, W - 1)]) / H, 0, 1)
        t = 67.35 + .62 * db ** .8 + .10 * c[:, 0] / W + OFF[ro['fase']] * .66 + g.normal(0, .04, len(c)) + .3 * (ro['fase'] >= 4) * g.random(len(c)) ** 1.5
        t = np.where(es, 67.85 + .30 * c[:, 1] / H + OFF[ro['fase']] * .62, t)
        t = tras(ro, t, bota, np.full((H, W), 68.4, F32), 20, OFF * .4)
        self.actos.append(Acto(ro, np.maximum(t, 67.34)))
        self.actos.append(brisa(G, hielo & ~(cv2.dilate(bota.astype(np.uint8), np.ones((31, 31), np.uint8)) > 0), 68.6, 69.7, n=900, jit=.7, seed=25))


# ================================================================== 7 · los que suben
class Frontal:
    """una luz de frente: un nudo de trazos cálidos y un haz que tantea la nieve"""

    def __init__(self, sitio, apaga, an=-.80, seed=0, r=15):
        self.s, self.f, self.an, self.seed, self.r = sitio, apaga, an, seed, r

    def en(self, t):
        p = self.s(t)
        k = self.f(t)
        if p is None or k <= 0:
            return None
        g = rng(self.seed + int(t * 12))
        n, m = 9, 46
        a = g.uniform(0, np.pi, n)
        d = np.stack([np.cos(a), np.sin(a)], -1)
        la = self.r * U * g.uniform(.5, 1.0, n) * k
        P = p + np.linspace(-1, 1, 5)[None, :, None] * d[:, None] * la[:, None, None]
        # el haz no se ve: se ve la nieve menuda que lo cruza, llevada por el viento
        h = rng(self.seed + 50)
        an, l0, fa, ve = h.normal(0, .19, m), h.random(m), h.random(m), h.uniform(.5, 1.3, m)
        v = np.mod(fa + ve * t, 1.0)
        l0 = (18 + 250 * np.mod(l0 + .15 * v, 1.0)) * U
        an = self.an + an + .30 * (v - .5)
        lu = np.sin(np.pi * v) * np.exp(-l0 / (150 * U)) * k
        d = np.stack([np.cos(an), np.sin(an)], -1)
        Q = p + l0[:, None, None] * d[:, None] + np.linspace(-1, 1, 5)[None, :, None] * np.stack([np.sin(an) * .5 - .7, -np.cos(an) * .5 + .3], -1)[:, None] * (h.uniform(4, 11, m) * U)[:, None, None]
        w = np.r_[np.full(n, 6.5) * k, 4.6 * lu ** .6] * U
        c = np.r_[np.tile(c_(255, 246, 222), (n, 1)), c_(96, 92, 112) + (c_(255, 226, 176) - c_(96, 92, 112)) * np.clip(lu * 1.6, 0, 1)[:, None]]
        return haz(np.r_[P, Q], w, c, sem=np.arange(n + m) * 3 + int(t * 12), seco=np.r_[np.full(n, .1), np.full(m, .35)])


class Suben(Escena):
    entra = 69.75

    def prepara(self):
        G, S = Lamina('glaciar'), Lamina('suben')
        g = rng(7)
        self.cortes = [(69.8, acabado_suelo()), (70.35, S.ac), (75.3, acabado_suelo())]
        bota = (G.I == 3) | (G.I == 4)
        hielo = (G.I > 0) & ~bota
        # ---- primero se va lo devuelto; luego, el hielo que lo guardó
        qb = lambda u, v: 69.80 + .26 * (1 - np.asarray(v)) + .05 * np.sin(50 * np.asarray(u))
        self.actos += despinta(cv2.dilate(bota.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0, qb, np.full((H, W), 1.4, F32), 4, 18, .07)
        self.vuelos.append(alud(G, qb, 1300, bota, fases=(3, 4, 5), seed=6, vida=.8, g=1300, v0=20, ladera=False, estira=1.0))
        n1 = Ctx(W, H, 26).fbm(3, 3)
        qh = lambda u, v: 69.96 + .42 * (1 - np.asarray(v)) + .16 * (en_mapa(n1, u, v) - .5)
        self.actos += [limpia(qh, 34, G.ru.astype(F32), seed=1), limpia(lambda u, v: qh(u, v) + .10, 40, seed=2, seco=0.0)]
        self.vuelos.append(alud(G, qh, 4200, hielo, seed=3, vida=.8, g=1500, v0=30, ladera=False, estira=1.6))
        # ---- el filo del hielo se empina: es ya la ladera
        luces = np.load(MONT + '/../suben_luces.npy') * (W, H)
        alto, bajo = luces
        an = np.arctan2(*(alto - bajo)[::-1])
        e_ = np.array([np.cos(an), np.sin(an)])
        r = S.r
        c = centros(r)
        no = cv2.dilate((S.pl >= 2).astype(np.uint8), np.ones((17, 17), np.uint8))[pix(c)] > 0
        s = (c - bajo) @ e_ / U
        lat = (c - bajo) @ np.array([-e_[1], e_[0]]) / U
        bo = np.flatnonzero(bota.any(0))
        x = np.r_[np.arange(0, bo.min() - 14), np.arange(bo.max() + 14, W)]
        filo = np.interp(np.arange(W), x, np.where(hielo, 1, 0).argmax(0)[x])
        filo = blur(filo[None].astype(F32), 10)[0]
        nr = np.array([-e_[1], e_[0]])
        nr = nr if nr[1] > 0 else -nr                                                  # hacia dentro de la ladera
        A0, B0 = np.array((-20.0, filo[0] + 6)), np.array((W + 20.0, filo[-1] - 6))
        A1, B1 = bajo - e_ * 620 * U + nr * 62 * U, alto + e_ * 330 * U + nr * 46 * U

        class Filo:
            """el filo del hielo, un manojo de hebras largas, gira entero y se empina"""
            n = 34

            def __init__(self):
                h = rng(71)
                lo = h.uniform(.16, .42, self.n)
                self.a = h.random(self.n) * (1 - lo)
                self.s = self.a[:, None] + np.linspace(0, 1, 22)[None] * lo[:, None]
                self.d = np.sort(np.abs(h.normal(0, 15, self.n))) * U
                self.w = h.uniform(4, 13, self.n) * U
                self.k = h.uniform(.72, 1.05, (self.n, 1))
                self.r = h.uniform(-.05, .05, self.n)

            def forma(self, e, vivo=1.0):
                ch0, ch1 = B0 - A0, B1 - A1
                t0, t1 = np.arctan2(ch0[1], ch0[0]), np.arctan2(ch1[1], ch1[0])
                ei = np.clip(e + self.r * np.sin(np.pi * e), 0, 1)[:, None]              # unas hebras llegan antes que otras
                th = t0 + (t1 - t0) * ei
                le = np.hypot(*ch0) + (np.hypot(*ch1) - np.hypot(*ch0)) * ei
                ce = .5 * (A0 + B0) + (.5 * (A1 + B1) - .5 * (A0 + B0)) * ei
                base = A0 + self.s[..., None] * ch0
                h = (np.interp(base[..., 0], np.arange(W), filo) - base[..., 1]) * np.cos(t0) * (1 - .8 * ei) + self.d[:, None]
                u_ = (self.s - .5) * le
                P = np.stack([ce[:, :1] + u_ * np.cos(th) - h * np.sin(th), ce[:, 1:] + u_ * np.sin(th) + h * np.cos(th)], -1)
                c = (c_(196, 218, 226) + (c_(66, 80, 146) - c_(196, 218, 226)) * float(smooth(.35, 1, e))) * self.k
                return haz(P, self.w * (1 + .5 * np.sin(np.pi * e)) * vivo, c, sem=np.arange(self.n) * 17 + 5, seco=.35, masc=1)

            def en(self, t):
                if not 69.92 < t < 71.0:
                    return None
                return self.forma(float(vaiven(np.clip((t - 70.10) / .87, 0, 1), 2.3)), float(smooth(69.92, 70.10, t)))
        fi = Filo()
        self.vuelos.append(fi)
        self.actos.append(Acto(fi.forma(1.0), np.full(fi.n, 71.0)))
        # ---- dos luces suben, y lo que alumbran se pinta
        subida = lambda q: .30 * q + .70 * sale(q, 1.9)
        qs = np.linspace(0, 1, 400)

        def camino_(fin, a, b, atras):
            ini = fin - e_ * atras * U + np.array([0, 26 * U])

            def f(t):
                if t < a:
                    return None
                q = float(np.clip((t - a) / (b - a), 0, 1))
                e = float(subida(q))
                b_ = 5 * U * np.sin(q * 34) * (1 - q)                                    # el paso
                return ini + (fin - ini) * e + (0, b_ + 1.6 * U * np.sin(2.2 * t))
            hora = lambda s_, s0: a + (b - a) * np.interp((s_ - (s0 - atras)) / atras, subida(qs), qs)
            return f, hora
        s1 = float((alto - bajo) @ e_ / U)
        f1, h1 = camino_(alto, 70.85, 72.45, 1250)
        f0, h0 = camino_(bajo, 71.05, 72.65, 560)
        pasa = np.minimum(h1(s, s1), np.where(s < 120, h0(s, 0), 99))
        f = r['fase']
        t = pasa + .04 + .0007 * np.abs(lat) + OFF[f] * .80 + g.normal(0, .05, len(s)) + .4 * (f >= 4) * g.random(len(s)) ** 1.5
        t = np.maximum(t, 71.02)
        # las figuras, desde su luz hacia fuera
        dl = np.minimum(np.hypot(*(c - alto).T), np.hypot(*(c - bajo).T) + 60 * U) / U
        t = np.where(no, 72.15 + .0017 * dl + OFF[f] * .68, t)
        t = tras(r, t, S.pl >= 2, np.full((H, W), 72.9, F32), 20, OFF * .4)
        self.actos.append(Acto(r, t))
        # ---- a Tomek no: por encima de ellos, la montaña se despinta
        yy, xx = np.mgrid[0:H, 0:W].astype(F32)
        sm = ((xx - alto[0]) * e_[0] + (yy - alto[1]) * e_[1]) / U
        fig = cv2.dilate((S.pl >= 2).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
        zona = (sm > 26) & ~fig
        qt = lambda u, v: 75.35 + 1.25 * np.clip(1 - en_mapa(sm, u, v) / 620, 0, 1) + .25 * (en_mapa(n1, u, v) - .5)
        self.actos += [limpia(qt, 24, np.full((H, W), an, F32), zona, seed=10), limpia(lambda u, v: qt(u, v) + .10, 24, np.full((H, W), an, F32), zona, seed=11, seco=0.0)]
        self.actos.append(rehace(S, S.pl >= 2, qt, 40))
        self.vuelos.append(alud(S, qt, 700, zona & (S.T.astype(F32).max(2) > 70), seed=12, vida=1.0, g=700, v0=10, ladera=False, estira=1.5))
        self.actos.append(brisa(S, (S.pl == 0) & (S.T.astype(F32).max(2) > 60) & (sm < 0), 73.6, 77.7, n=600, jit=.8, seed=13))
        self.vuelos.append(nevada(71.2, 77.6, 420, vel=(-520, 210), ancho=2.0, color=(150, 164, 204), seed=14, largo=.05))
        self.vuelos[-1].p[:, 0] = g.uniform(.2, 1.4, 420) * W
        vive = lambda t: float(smooth(77.68, 77.50, t))
        self.vuelos += [Frontal(f1, vive, an, 1), Frontal(f0, vive, an, 2)]


# ================================================================== 8 · lo que queda
def orden31():
    """cuándo se posa cada uno de los treinta y un trazos: primero el perfil, de izquierda a derecha; luego las aristas"""
    nh = 14
    return np.r_[79.22 + .072 * np.arange(nh), 79.95 + .062 * rng(80).permutation(31 - nh)]


def caen31():
    """lo que necesita la música: cuándo se posa cada trazo y a qué altura"""
    return orden31(), centros(treintayuno())[:, 1] / H


class Cierre(Escena):
    """se cae todo menos treinta y un trazos"""
    entra = 77.7

    def prepara(self):
        S = Lamina('suben')
        g = rng(8)
        self.cortes = [(77.75, acabado_suelo())]
        luces = np.load(MONT + '/../suben_luces.npy') * (W, H)
        d = lambda u, v: np.min([np.hypot(np.asarray(u) * W - x, np.asarray(v) * H - y) for x, y in luces], 0) / W
        q = lambda u, v: 77.80 + 1.0 * np.clip(d(u, v) * 1.9, 0, 1) + .10 * np.sin(30 * np.asarray(u) + 11 * np.asarray(v))
        ru = S.ru.astype(F32)
        self.actos += [limpia(q, 26, ru, seed=1), limpia(lambda u, v: q(u, v) + .12, 40, ru, seed=2, seco=0.0), limpia(lambda u, v: 79.02 + .08 * np.asarray(u), 48, ru, seed=3, seco=0.0)]
        hay = S.T.astype(F32).max(2) > 58
        self.vuelos.append(alud(S, q, 4600, hay, seed=4, vida=1.1, g=900, v0=15, ladera=False, estira=1.5, tiembla=.10))
        # treinta y uno no caen: suben
        r = treintayuno()
        c = centros(r)
        A, ca = muestra(S, 31, hay, seed=5)
        o = np.argsort(np.argsort(c[:, 0]))
        k = np.argsort(ca[:, 0])[o]
        A = tuple(z[k] for z in A)
        tau = orden31()
        dur = g.uniform(1.25, 1.6, 31)
        lado = g.normal(0, .5, 31)

        def ruta(k, e, a, b):
            m = .5 * (a + b) + np.c_[-(b - a)[:, 1], (b - a)[:, 0]] * (.22 * lado[k])[:, None] + (0, -.10 * H)
            e = e[:, None]
            return (1 - e) ** 2 * a + 2 * e * (1 - e) * m + e ** 2 * b
        self.r31, self.t31 = r, tau
        self.vuelos.append(Vuelo(r, 0, 31, np.array(tau), dur, (estira_a(A[0], 13), np.maximum(A[1], 5 * U), A[2]), ruta, ease=lambda q: vaiven(q, 2.1), m=13))
        assert max(a.t.max() for a in self.actos) < tau.min()                           # después de la última goma, nada vuelve a tocar el lienzo
        self.actos.append(Acto(r, tau))


def estira_a(P, m):
    """los mismos trazos con m puntos"""
    x, y = np.linspace(0, 1, m), np.linspace(0, 1, P.shape[1])
    return np.stack([np.stack([np.interp(x, y, p[:, 0]), np.interp(x, y, p[:, 1])], -1) for p in P]).astype(F32)


ESCENAS = dict(cuento=Cuento, desnuda=Desnuda, treintayuno=TreintaYUno, uno=Uno, noche=Noche, devuelve=Devuelve, suben=Suben, cierre=Cierre)
