"""acto1.py — la celosía, 1856 y 1892. Cada clase es un trozo de película: `a`, `b` y `en(t)` → lienzo a SS, pieles y lo que haya que hacerle a la luz."""
import numpy as np

import musica as MU
import talla as TA
from base import ramp
from letras import TINTA, Rotulo
from motor import *

QUINTA = MU.QUINTA


# ------------------------------------------------------------------ la luz de lado: mapas ya calculados y mezcla entre vecinos
class Luces:
    def __init__(self, az, el):
        self.az = np.array(az, float)
        f = os.path.join(CAC, f'luces_{int(az[0])}_{int(az[-1])}_{len(az)}_{el}.npy')
        if not os.path.exists(f):
            z = TA.bajorrelieve(1920, 1080)[1]
            al_disco(f, np.stack([np.clip(TA.rasante(z, a, el) * 120, 0, 255).astype(np.uint8) for a in az]))
        self.L = np.load(f)

    def en(self, a):
        k = np.clip(np.interp(a, self.az[::-1], np.arange(len(self.az))[::-1]) if self.az[0] > self.az[-1] else np.interp(a, self.az, np.arange(len(self.az))), 0, len(self.az) - 1)
        i = min(int(k), len(self.az) - 2)
        l = self.L[i].astype(F32) + (self.L[i + 1].astype(F32) - self.L[i]) * F32(k - i)
        return red(l / 120)


OSCURIDAD, SOL = c_(24, 15, 11), c_(226, 150, 84)
NOGAL_T = c_(118, 80, 52)


def a_la_luz(f, l, k):
    """f: la tabla pintada con luz pareja; l: luz rasante 0..1; k: cuánta (0 = a oscuras)"""
    return f * ((OSCURIDAD * .50 + SOL * np.clip(l * 1.35, 0, 1.15)[..., None] * k) / NOGAL_T)


# ------------------------------------------------------------------ 0 · un instante de montaña y la celosía encima
class Celosia:
    a, b = 0.0, 6.95
    piel = 'celosia'
    # «desde aquí no se ve»: ella mira un momento a algo que está fuera del cuadro, y vuelve a mirarnos (1 a medio cerrar, 2 cerrados, 3 a otro lado, 4 a otro lado y a medio cerrar)
    OJOS = ((5.19, 5.26, 1), (5.26, 5.36, 2), (5.36, 5.43, 4), (5.43, 6.37, 3), (6.37, 6.43, 4), (6.43, 6.54, 2), (6.54, 6.61, 1))

    def __init__(self):
        self.C, self.M = nuevo(), np.zeros((H * SS, W * SS), F32)
        o = HAZ['oscuro']
        c = centro(o) / E
        r = ruido(len(c), 1)
        d = np.hypot((c[:, 0] - XC) * .62, c[:, 1] - YC) / 900                                 # desde la cima hacia fuera
        dn = c[:, 1] > S(c[:, 0]) - 3
        self.o = Pintando(o, llega=np.where(dn, .05 + .40 * d + .035 * o['fase'] + .10 * r, .0 + .30 * r + .03 * o['fase']) - .05, mano=(.03, .09), U=U)
        self.h = Pintando(HAZ['celosia'], .92, 2.70, mano=(.04, .13), U=U)
        self.z = Luces(np.linspace(200, 140, 9), 15)
        x, y = np.meshgrid((np.arange(W, dtype=F32) + .5) / W, (np.arange(H, dtype=F32) + .5) / H)
        self.cae = smooth(1.45, .10, np.hypot(x - .12, .55 * (y - .55)))                             # la lámpara está a la izquierda, y cerca
        g, lz, so = TA.alero(Ctx(1920, 1080, 9), 1920, 1080, partes=True)
        self.g, self.lz, self.so = g, lz, so
        self.l0 = np.clip(np.maximum(g * (1 - .93 * so), lz * (1 - g)), 0, 1)
        q = Ctx(1920, 1080, 77)
        self.f1, self.f2 = 6.28 * q.fbm(2.2, 2), 6.28 * q.fbm(3.1, 2)
        self.xx, self.yy = np.meshgrid(np.arange(1920, dtype=F32), np.arange(1080, dtype=F32))
        self.hue = TA.pinta_celosia(1920, 1080)[2]

    def sol(self, t):
        """el sol pasa entre las hojas del albaricoquero: las motas se mecen, el borde de la sombra no"""
        k = float(ss(t, 2.3, 3.3)) * (1 - float(ss(t, 6.25, 6.93)))                              # justo antes de caer la red, todo se queda quieto
        dx = k * (13 * np.sin(1.9 * t + self.f1) + 5 * np.sin(4.3 * t + self.f2))
        dy = k * (6 * np.sin(1.5 * t + self.f2))
        m = lambda a: cv2.remap(a, self.xx + dx, self.yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        l = np.clip(np.maximum(self.g * (1 - .93 * m(self.so)), m(self.lz) * (1 - self.g)), 0, 1)
        r = (.30 + .70 * l) / (.30 + .70 * self.l0)
        return red(1 + (np.clip(r, .30, 2.6) - 1) * (1 - self.hue))

    def en(self, t):
        a = (DIENTE, SS, U)
        self.o.deja(self.C, t, *a)
        self.h.deja(self.C, t, *a, M=self.M)
        D = self.C.copy()
        self.o.medias(D, t, *a)
        Mt = self.M
        if self.h.i < self.h.n and t > .9:
            Mt = self.M.copy()
            self.h.medias(D, t, *a, M=Mt)
        for t0, t1, p in self.OJOS:
            if t0 <= t < t1:
                pon(D, HAZ[f'celosia_p{p}'])

        def luz(f):
            m = np.clip(baja(Mt), 0, 1)
            if t < 3.0:
                # dos golpes de nudillo en la madera: la luz entra de lado, y se va
                k = ss(t, .03, .16) * (1 + .40 * np.exp(-max(t - .36, 0) / .12) * (t >= .36)) * (1 - ss(t, 1.05, 1.9)) * self.cae
                f = a_la_luz(f, self.z.en(200 - 56 * float(frena(t / 1.5, 2))), 1.45 * k[..., None]) * (1 - m)[..., None] + f * m[..., None]
            if t > 2.3:
                f = f * self.sol(t)[..., None]
            return f
        return D, 'celosia', dict(antes=luz, monte=.0 if t < 1 else .04 * float(ss(t, 1, 2.5)))


# ------------------------------------------------------------------ 0 → 1 · la celosía cae como una red y se posa en la loma
class Red:
    a, b = 6.95, 8.55

    def __init__(self):
        self.base = en_disco('oscuro', lambda: pon(nuevo(), HAZ['oscuro']))
        self.A, self.B = HAZ['celosia'], HAZ['k5_f']
        A, B = self.A, self.B
        self.qa = A['Q'] / E
        cb, ca = centro(B) / E, self.qa.mean(1)
        self.suelo = cb[:, 1] > S(cb[:, 0]) - 1
        self.sa = 1 + .10 * (ruido(len(ca), 3) - .5)
        # dónde queda cada trazo de la red cuando ya está en el suelo, y de cuál nace cada trazo de la loma
        self.ya = self._cae(np.ones(self.qa.shape[:2], F32), 1.0)
        i = np.nonzero(self.suelo)[0]
        self.de = np.zeros(len(cb), np.int64)
        self.de[i] = cercano(self.ya.mean(1), cb[i], A['w0'] / E, B['w0'][i] / E, ruido=5)
        r, u = ruido(len(cb), 4), np.clip(cb[:, 1] / 1080, 0, 1)
        self.t0 = np.where(self.suelo, self.llega(cb[:, 0]) + .03 + .10 * r + .28 * np.clip((cb[:, 1] - S(cb[:, 0])) / 700, 0, 1) + .012 * B['fase'], 0)
        # el cielo se pinta justo detrás del borde que cae
        k = np.clip(cb[:, 1] / S(cb[:, 0]), 0, 1)
        self.t0 = np.where(self.suelo, self.t0, self.suelta(cb[:, 0]) + self.T * np.sqrt(k) + .02 + .030 * B['fase'] + .07 * r)

    T = .46
    suelta = staticmethod(lambda x: 6.97 + .36 * np.clip(x / 1920, 0, 1))

    def llega(self, x):
        return self.suelta(x) + self.T

    def _cae(self, f, b):
        """f: cuánto ha caído cada punto (1 = posado; algo más = se aplasta y vuelve)"""
        x, y = self.qa[..., 0], self.qa[..., 1]
        u = np.clip(y / 1080, -.02, 1.02)
        o = np.clip(4 * f * (1 - f), 0, 1)
        x2 = x + 17 * o * np.sin(6.28 * (1.9 * u + x / 460))
        s = S(x2)
        d = s + u * (1080 - s)
        return np.stack([x2, y + (d - y) * f - 9 * o * np.sin(6.28 * (x / 330 + 1.3 * u))], -1).astype(F32)

    def en(self, t):
        x, u = self.qa[..., 0], self.qa[..., 1] / 1080
        q = (t - self.suelta(x) - .05 * u) / self.T
        f = np.where(q < 1, np.clip(q, 0, 1) ** 2, 1 + .075 * np.sin(np.pi * np.clip(q - 1, 0, 9) / .42) * np.exp(-3.2 * np.clip(q - 1, 0, 9))).astype(F32)
        P = self._cae(f, 1.0)
        o = np.clip(4 * f * (1 - f), 0, 1).mean(1)
        lu = (1 + .42 * o * np.sin(6.28 * (2.4 * u.mean(1) + x.mean(1) / 380)))[:, None].astype(F32)              # los pliegues
        D, M = self.base.copy(), np.zeros((H * SS, W * SS), F32)
        A, B = self.A, self.B
        pon(D, A, P * F32(E), c0=np.clip(A['c0'] * lu, 0, 255), c1=np.clip(A['c1'] * lu, 0, 255), w0=A['w0'] * (1 - .22 * np.clip(f.mean(1), 0, 1)), w1=A['w1'] * (1 - .22 * np.clip(f.mean(1), 0, 1)))
        # lo de la loma sale de la red; lo del cielo se pinta
        s = ss((t - self.t0) / np.where(self.suelo, .34, .11)).astype(F32)
        i = np.nonzero(t > self.t0)[0]
        if len(i):
            su, k = self.suelo[i], s[i]
            Q = B['Q'][i].copy()
            j = np.nonzero(su)[0]
            kk = k[j][:, None, None]
            Q[j] = self.ya[self.de[i[j]]] * F32(E) * (1 - kk) + Q[j] * kk
            cc = B['c0'][i].copy()
            cc[j] = A['c0'][self.de[i[j]]] * (1 - kk[..., 0]) + cc[j] * kk[..., 0]
            w = B['w0'][i].copy()
            w[j] = A['w0'][self.de[i[j]]] * (1 - k[j]) + w[j] * k[j]
            r = registro(B, Q, None, **{c: B[c][i] for c in HC.CAMPOS if c not in ('c0', 'c1', 'w0', 'w1')}, c0=cc, c1=cc, w0=w, w1=w)
            r['masc'] = np.ones(len(i), np.int8)
            dibuja(D, r, 0, len(i), DIENTE, SS, U, M=M, prog=np.where(su, 1, np.clip(k, .02, 1)).astype(F32))
        m = np.clip(baja(M), 0, 1)
        return D, [('celosia', 1 - m), ('k5', m)], dict(monte=.04)


# ------------------------------------------------------------------ 1 · 1856
MARCAS = [(1349, 359, 'K1'), (1236, 362, 'K2'), (1616, 376, 'K3'), (1674, 375, 'K4'), (1801, 374, 'K5')]


class Viento:
    """la ropa que mueve el viento. Cada zona (x0, x1, y0, y1, px) cuelga de y0 y se mueve más cuanto más abajo"""

    def __init__(self, g, zonas, quitasol=None):
        """g: la gente (un Pintando). quitasol: (x, y, alto, ancho): lo que hay por encima de la mano (x, y) cabecea"""
        self.g, self.qs = g, quitasol
        P = g.h['Q'] / F32(E)
        self.x, self.y = x, y = P[..., 0], P[..., 1]
        self.w = np.zeros(x.shape, F32)
        for x0, x1, y0, y1, a in zonas:
            z = (x > x0) & (x < x1) & (y > y0) & (y < y1)
            self.w = np.maximum(self.w, np.where(z, a * ss(y, y0, y1), 0)).astype(F32)
        if quitasol:
            qx, qy, al, an = quitasol
            self.q = (y < qy) & (y > qy - al) & (np.abs(x - qx) < np.where(y < qy - 30, an, 12))

    @staticmethod
    def racha(t):
        return .5 + .5 * np.sin(1.15 * t + .6) * np.sin(.43 * t + 1.9)

    def pinta(self, D, t, k=1.0):
        g, r = self.g, dict(self.g.R)
        if k > 0:
            a = self.racha(t)
            d = k * self.w * (1.1 * a + (.20 + .45 * a) * np.sin(5.6 * t - self.y / 19 + self.x / 43))
            X, Y = self.x + d, self.y - .16 * np.abs(d)
            if self.qs:
                qx, qy, al, an = self.qs
                th = np.radians(k * (1.5 * np.sin(1.2 * t) + .9 * np.sin(2.7 * t + .7)))
                u, v = self.x - qx, self.y - qy
                b = k * 2.4 * np.sin(6.5 * t + self.x / 21) * (u / an) ** 2                    # el borde de la tela, suelto
                X, Y = np.where(self.q, qx + u * np.cos(th) - v * np.sin(th), X), np.where(self.q, qy + u * np.sin(th) + v * np.cos(th) + b, Y)
            r['P'] = np.ascontiguousarray((np.stack([X, Y], -1) * E).reshape(-1, 2), F32)
        j, m = int(np.searchsorted(g.b, t, 'right')), int(np.searchsorted(g.a, t, 'right'))
        dibuja(D, r, 0, j, DIENTE, SS, U)
        if m > j:
            p = np.clip((t - g.a[j:m]) / np.maximum(g.b[j:m] - g.a[j:m], 1e-3), .02, 1)
            dibuja(D, r, j, m, DIENTE, SS, U, prog=(p * (2 - p)).astype(F32))


class Mil856:
    a, b = 8.55, 14.70

    @staticmethod
    def fondo():
        return en_disco('k5_f', lambda: pon(en_disco('oscuro', lambda: pon(nuevo(), HAZ['oscuro'])), HAZ['k5_f']))

    def __init__(self):
        self.C = self.fondo()
        self.g = Viento(Pintando(HAZ['k5_g'], 8.55, 10.75, U=U), ((716, 814, 238, 331, 6.5), (816, 884, 212, 303, 6.0), (1050, 1154, 322, 388, 3.6)), quitasol=(812, 150, 150, 150))
        self.rot = [Rotulo(x, [(n, 'Y', 31, y - 58 - (16 if n == 'K2' else 0), TINTA, .0)], 'c') for x, y, n in MARCAS[:4]]
        q = Ctx(3400, 1080, 5)
        self.nu = smooth(.51, .62, q.fbm(1.5, 4, sx=.55) + .10 * (q.fbm(9, 3) - .5))
        self.cu = np.clip(np.arange(1080)[:, None] - np.minimum(S1920, 392)[None] + 3, 0, 6).astype(F32) / 6
        self.rx, self.ry = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))
        v = (self.ry + .5) / E
        self.ci = red((blur((MAPA['k5']['pl_f'] > 0).astype(F32), 1.2) * smooth(432, 396, np.arange(1080, dtype=F32)[:, None])).astype(F32))    # las cimas del fondo
        self.te = (smooth(318, 350, v) * (1 - smooth(400, 440, v)) * smooth(2, 22, S((self.rx[0] + .5) / E)[None] - v)).astype(F32)   # solo el horizonte, nunca la loma

    def en(self, t):
        D = self.C.copy()
        self.g.pinta(D, t, float(ss(t, 8.8, 10.2) * (1 - ss(t, 14.0, 14.66))))
        # las marcas: un trazo de tiza sobre cada cima, al ritmo de la quinta
        for i, ((x, y, n), t0) in enumerate(zip(MARCAS, QUINTA)):
            p = float(frena((t - t0 + .02) / .22))
            if p > 0:
                h = (40, 56, 40, 40, 62)[i]
                vivos(D, [[(x, y - 8 - h), (x + 1.2, y - 8 - h * .5), (x, y - 8)]], 4.4, 3.0, TINTA, .25, 11 + i, prog=[p])

        def luz(f):
            # la sombra de una nube cruza la loma y las sierras
            x = int(np.clip(1480 - 204 * (t - 7.5), 0, 1480))
            s = red((self.nu[:, x:x + 1920] * self.cu).astype(F32))
            # doscientos kilómetros de aire: las cimas del fondo tiemblan un poco
            k = float(ss(t, 9.5, 11.0) * (1 - ss(t, 14.2, 14.7)))
            if k > 0:
                f = cv2.remap(f, self.rx + (self.te * k * (1.1 * np.sin(self.ry / (3.1 * E) + 11 * t) + .7 * np.sin(self.rx / (23 * E) - 17 * t)) * E).astype(F32),
                              self.ry + (self.te * k * .8 * np.sin(self.rx / (31 * E) + 13 * t) * E).astype(F32), cv2.INTER_LINEAR)
            # al numerarla, a cada cima le da el sol
            for (x_, y_, n), t0 in zip(MARCAS, QUINTA):
                if t > t0:
                    b = (.60 * np.exp(-(t - t0) / .50) + .22) * float(frena((t - t0) / .09)) * (1 - float(ss(t, 14.2, 14.7)))
                    f = f * (1 + b * self.ci * self.te * np.exp(-(((self.rx + .5) / E - x_) / 62) ** 2))[..., None]
            return f * (1 - .40 * float(ss(t, 8.6, 9.8)) * s)[..., None] * (1 + (c_(.97, .99, 1.05) - 1) * s[..., None] * .8)

        def letras_k(f):
            for (x, y, n), t0, r in zip(MARCAS, QUINTA, self.rot):
                f = r.pon(f, float(ss(t, t0 + .04, t0 + .34))) if t > t0 + .04 else f
            return f
        return D, 'k5', dict(antes=luz, monte=.04, letras=letras_k)


# ------------------------------------------------------------------ 1 → 2 · 200 kilómetros en un segundo
def acercar(Q, s, largo, V, enc=.8):
    """cada trazo se aleja del punto de fuga V (escala s, por trazo) y se estira en la dirección en que corre, `largo` px"""
    c = Q.mean(1)
    d = c - V
    R = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-3)
    s = np.broadcast_to(np.asarray(s, F32), (len(c),))[:, None]
    t = np.linspace(-.5, .5, HC.K, dtype=F32)[None, :, None]
    L = np.broadcast_to(np.asarray(largo, F32), (len(c),))[:, None, None]
    return ((V + d * s)[:, None] + (Q - c[:, None]) * (s ** enc)[..., None] + (d / R)[:, None] * t * L).astype(F32)


class Vuelo:
    a, b = 14.70, 16.10
    V, VG = c_(960, 392), c_(960, 604)                                                   # el punto de fuga, y el del suelo

    def __init__(self):
        self.base = Mil856.fondo()
        A, B = self.A, self.B = HAZ['k5_f'], HAZ['hidden_f']
        G = HAZ['k5_g']
        self.G = toma(G, np.nonzero(dentro(G, MAPA['k5']['persona'] > 0, E))[0])                 # solo la gente, sin los repasos del cielo a su alrededor
        self.pa, self.pb = plano(A, 'k5'), plano(B, 'hidden')
        ca, cb = centro(A) / E, centro(B) / E
        self.pb[(self.pb == 4)] = 2
        self.ca, self.cb = ca, cb
        ra, rb = np.linalg.norm(ca - self.V, axis=1), np.linalg.norm(cb - self.V, axis=1)
        q = self.pb == 2
        rb[q] = np.linalg.norm(cb[q] - self.VG, axis=1)
        self.ra, self.rb = ra, rb
        self.rag = np.linalg.norm(ca - self.VG, axis=1)
        # lenguas: el cuadro nuevo no llega como una ventana, sino a brochazos que se adelantan y se atrasan según la dirección
        g = np.random.default_rng(6).normal(0, 1, 46)
        an = lambda c, v: (np.arctan2(c[:, 1] - v[1], c[:, 0] - v[0]) / (2 * np.pi) % 1) * len(g)
        a_ = np.where(q, an(cb, self.VG), an(cb, self.V))
        k = np.floor(a_).astype(int)
        f_ = a_ - k
        f_ = f_ * f_ * (3 - 2 * f_)
        self.len = (g[k % len(g)] * (1 - f_) + g[(k + 1) % len(g)] * f_).astype(F32)
        z = ruido(len(cb), 21)
        self.za, self.zb = ruido(len(ca), 22), z
        # el cielo cambia de color en su sitio; la loma de arriba se vuelve nube, también en su sitio
        self.de, self.t0 = np.zeros(len(cb), np.int64), np.full(len(cb), 14.9)
        for p, qa in ((0, self.pa == 0), (3, (self.pa == 2) & (ca[:, 1] < 640))):
            i, j = np.nonzero(self.pb == p)[0], np.nonzero(qa)[0]
            self.de[i] = j[cercano(ca[j], cb[i], A['w0'][j] / E, B['w0'][i] / E, ruido=4)]
        self.t0 = np.where(self.pb == 0, 14.98 + .42 * np.clip(rb / 1100, 0, 1) + .10 * z, self.t0)
        self.t0 = np.where(self.pb == 3, 14.94 + .46 * np.clip((600 - cb[:, 1]) / 290, 0, 1) + .10 * z, self.t0)
        self.t0 = np.where(self.pb == 1, 14.92 + .10 * z, self.t0)
        self.t0 = np.where(self.pb == 2, 14.98 + .10 * z, self.t0)
        # cuándo deja de hacer falta cada trazo de la loma: cuando la nube, o el hielo, ya lo ha tapado
        self.ta = np.where(ca[:, 1] < 602, 14.94 + .46 * np.clip((600 - ca[:, 1]) / 290, 0, 1) + .36, 15.30)
        self.ta = np.where((lum(A['c0']) > 128) & (ca[:, 1] < S(ca[:, 0]) + 14), 15.12, self.ta)             # el filo iluminado se va con el cielo viejo

    def en(self, t):
        A, B, G, V = self.A, self.B, self.G, self.V * F32(E)
        M = np.zeros((H * SS, W * SS), F32)
        p = max(t - 14.72, 0)
        # lo que se queda atrás: las sierras se abren desde el punto de fuga, más deprisa cuanto más cerca
        cer = np.clip((self.ca[:, 1] - 366) / 330, 0, 1)
        z = float(np.exp(4.2 * p ** 1.7))
        D = cv2.warpAffine(self.base, np.array([[z, 0, V[0] * SS * (1 - z)], [0, z, V[1] * SS * (1 - z)]]), (W * SS, H * SS), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        e = np.exp((2.2 + 3.4 * cer) * 1.9 * p ** 1.7) * (1 + .10 * self.za * p)
        PA = A['Q']
        i = np.nonzero(self.pa == 0)[0]
        pon(D, A, None, i)
        i = np.nonzero((self.pa == 1) & (e * self.ra < 1500))[0]
        lote(D, A, i, acercar(PA[i], e[i], 46 * E * np.clip(p * 2.4, 0, 1) * self.ra[i] / 500, V), A['c0'][i], A['w0'][i] * np.minimum(e[i], 2.6) ** .6)
        # lo que llega: los muros del Baltoro, desde el punto de fuga
        q = np.clip((t - self.t0) / .84, 0, 1)
        s = (.035 + .965 * (1 - (1 - q) ** 4.0) * (1 + (.30 * (self.zb - .60) + .19 * self.len) * (1 - q) ** 2.0)).astype(F32)
        s = np.maximum(s + (.055 * np.sin(np.pi * q ** 1.3)).astype(F32), .03)                                                    # llega con un poco de carrera y se asienta
        v = ((1 - q) ** 2.4).astype(F32)
        vi = t > self.t0
        fin = t > 15.92
        k0 = ss((t - self.t0) / .30).astype(F32)

        def llegan(i):
            Q, c, w = B['Q'][i].copy(), B['c0'][i].copy(), B['w0'][i].copy()
            for pl_, vf in ((1, V), (2, self.VG * F32(E))):
                r = np.nonzero(self.pb[i] == pl_)[0]
                Q[r] = acercar(Q[r], s[i[r]], 330 * E * v[i[r]] * (self.rb[i[r]] / 700) * s[i[r]], vf)
                w[r] *= np.maximum(s[i[r]], .12) ** .55
            r = np.nonzero(np.isin(self.pb[i], (0, 3)))[0]
            g = self.de[i[r]]
            Q[r], c[r], w[r] = desde(B, i[r], A['Q'][g], A['c0'][g], A['w0'][g], k0[i[r]])
            lote(D, B, i, Q, c, w, M)
        if not fin:
            llegan(np.nonzero(vi & np.isin(self.pb, (0, 1)))[0])
            # la loma: la parte alta no se mueve de su sitio; la de abajo pasa bajo los pies
            ab = np.exp(5.2 * np.maximum(p - .10, 0) ** 1.5) * (1 + .12 * self.za * p)
            i = np.nonzero((self.pa == 2) & (self.ca[:, 1] >= 600) & (ab * self.rag < 1450) & (t < 15.26 + .10 * self.za))[0]
            lote(D, A, i, acercar(PA[i], ab[i], 120 * E * np.clip(p * 1.6, 0, 1) * self.rag[i] / 500, self.VG * F32(E)), A['c0'][i], A['w0'][i] * np.minimum(ab[i], 2.4) ** .6)
            i = np.nonzero((self.pa == 2) & (self.ca[:, 1] < 640) & (t < self.ta))[0]
            pon(D, A, None, i)
            llegan(np.nonzero(vi & (self.pb == 2))[0])
            llegan(np.nonzero(vi & (self.pb == 3))[0])
        else:
            llegan(np.arange(len(B['Q'])))
        # y los de 1856 pasan a los lados: la cámara se cuela entre ellos, por debajo del parasol
        g = np.exp(6.8 * p ** 1.35)
        c = centro(G) / E
        r = np.linalg.norm(c - self.V, axis=1)
        i = np.nonzero(g * r < 1700)[0]
        if len(i) and g < 14:
            lote(D, G, i, acercar(G['Q'][i], np.full(len(i), g, F32), 60 * E * min(p * 3, 1) * r[i] / 400, V, .9), G['c0'][i], G['w0'][i] * min(g, 5) ** .62)
        m = np.clip(baja(M), 0, 1)
        return D, [('k5', 1 - m), ('hidden', m)], dict(monte=.04)


# ------------------------------------------------------------------ 2 · 1892
class Claro:
    """«casi no se deja ver»: con una gota de hielo la nube se abre, y detrás, en su sitio, está el G I; con otra, se cierra a brochazos de nube"""
    T = (17.35, 17.95, 18.36, 19.02)                                                          # empieza a abrirse, abierto, empieza a cerrarse, cerrado
    X, Y, A, B, INC = 1004, 462, 158, 70, np.radians(13)

    def __init__(self, C):
        q = Ctx(1920, 1080, 61)
        x, y = np.meshgrid(np.arange(1920, dtype=F32), np.arange(1080, dtype=F32))
        c, s = np.cos(self.INC), np.sin(self.INC)
        R = np.hypot(((x - self.X) * c + (y - self.Y) * s) / self.A, ((y - self.Y) * c - (x - self.X) * s) / self.B) * (1 + 1.0 * (q.fbm(11, 3) - .5))
        R = np.maximum(R, 1 - (y - S1920[None] - 26) / 30)                                      # nunca toca el contorno
        en = lambda h: R[tuple(np.clip((centro(h) / E)[:, ::-1].astype(int), 0, (1079, 1919)).T)]
        t0, t1, t2, t3 = self.T
        h = HAZ['alba']                                                                       # los mismos trazos que se verán al final, con la luz de este día
        r = en(h)
        i = np.nonzero(r < 1)[0]
        h, r = toma(h, i), r[i]
        l = lum(h['c0'])
        co = ramp([(0, (22, 26, 38)), (70, (50, 57, 78)), (115, (104, 98, 94)), (150, (166, 150, 130)), (200, (240, 235, 220)), (255, (252, 249, 240))], l)
        az = smooth(4, 26, h['c0'][:, 2] - h['c0'][:, 0])[:, None]                              # la nieve en sombra sigue siendo nieve: azul
        co = co + (ramp([(0, (30, 38, 60)), (60, (66, 80, 112)), (110, (118, 134, 168)), (170, (190, 200, 216)), (255, (240, 242, 244))], l) - co) * az
        co = co + (h['c0'] - co) * .16
        ce = np.clip((centro(h) * SS).astype(int), 0, (W * SS - 1, H * SS - 1))
        nube = cv2.blur(C, (25, 25))[ce[:, 1], ce[:, 0]]
        co = co + (nube - co) * (.03 + .85 * ss(r, .66, 1.0))[:, None]                          # hacia el borde, la niebla se lo come
        h['c0'] = h['c1'] = np.clip(co, 0, 255).astype(F32)
        self.p1 = Pintando(h, llega=t0 + (t1 - t0) * r ** .8 + .05 * ruido(len(r), 62) + .02 * h['fase'], mano=(.03, .08), U=U)
        h = HAZ['hidden_f']
        r = en(h)
        i = np.nonzero((r < 1.4) & dentro(h, MAPA['hidden']['nube'] > 0, E))[0]
        self.p2 = Pintando(toma(h, i), llega=t2 + (t3 - t2 - .12) * np.clip(1 - r[i] / 1.3, 0, 1) ** .8 + .06 * ruido(len(i), 63), mano=(.03, .08), U=U)
        self.O, self.x = C.copy(), C.copy()
        self.MA, self.MB = np.zeros(C.shape[:2], F32), np.zeros(C.shape[:2], F32)

    def pinta(self, D, t):
        """→ dónde se ve el monte (0..1), a tamaño de fotograma"""
        if not self.T[0] < t < self.T[3] + .15:
            return None
        a = (DIENTE, SS, U)
        self.p1.deja(self.O, t, *a, M=self.MA)
        self.p2.deja(self.x, t, *a, M=self.MB)
        O, MA, MB = self.O.copy(), self.MA.copy(), self.MB.copy()
        self.p1.medias(O, t, *a, M=MA)
        self.p2.medias(self.x, t, *a, M=MB)
        z = np.s_[int(300 * E * SS):int(620 * E * SS), int(720 * E * SS):int(1320 * E * SS)]
        m = (np.clip(MA[z], 0, 1) * (1 - np.clip(MB[z], 0, 1)))[..., None]
        D[z] += (O[z] - D[z]) * (1 - np.clip(MB[z], 0, 1))[..., None]
        g = np.zeros_like(MA)
        g[z] = m[..., 0]
        return np.clip(baja(g), 0, 1)


class Polvo:
    """nieve en polvo que corre a ras del hielo, a rachas: hebras deshechas, más largas y más rápidas cuanto más cerca. El papel no se mueve:
    la nieve pasa por encima y solo se agarra al diente, como la tiza"""
    N = 2880                                                                                  # la hebra da la vuelta y vuelve a entrar

    def __init__(self, tapa):
        """tapa: dónde no se ve (la gente)"""
        r = np.random.default_rng(5)
        y = np.arange(1080, dtype=F32)[:, None]

        def ru(sx, sy):
            n = cv2.GaussianBlur(np.tile(r.standard_normal((1080, self.N), dtype=F32), 3), (0, 0), sx, sigmaY=sy)[:, self.N:2 * self.N]
            return n / n.std()
        self.c = []
        for y0, y1, la, gr, v in ((622, 775, 44, 1.8, 300), (735, 915, 74, 3.4, 520), (870, 1130, 112, 6.0, 860)):
            h = smooth(.75, 3.0, ru(la, gr) + .80 * ru(170, 30) + .75 * ru(la / 7, gr * 1.1)) * smooth(y0, y0 + 40, y) * smooth(y1, y1 - 50, y)
            self.c.append((h.astype(F32), v))
        self.li = 1 - red(blur(tapa.astype(F32), 2.0))
        q = np.quantile(DIENTE[::4, ::4], np.linspace(0, 1, 65))
        self.d = np.interp(DIENTE, q, np.linspace(0, 1, 65)).astype(F32)                       # el diente, de 0 (hondo) a 1 (cresta)

    def en(self, t):
        a = np.zeros((1080, 1920), F32)
        for h, v in self.c:
            x = int(-v * t) % self.N
            a = np.maximum(a, np.concatenate([h[:, x:], h[:, :x]], 1)[:, :1920])
        a = red(a) * self.li
        return a * smooth(-.10, .22, self.d - (1 - .92 * a))                                  # cuanta más nieve, más hondo llega


class Hidden:
    a, b = 16.10, 22.30

    @staticmethod
    def fondo():
        return en_disco('hidden_f', lambda: pon(Mil856.fondo(), HAZ['hidden_f']))

    @staticmethod
    def lleno():
        return en_disco('hidden', lambda: pon(Hidden.fondo(), HAZ['hidden_g']))

    def __init__(self):
        self.C = self.fondo()
        self.g = Viento(Pintando(HAZ['hidden_g'], llega=self.uno_a_uno(HAZ['hidden_g']), mano=(.035, .11), U=U), ((500, 621, 762, 880, 7.5), (800, 962, 806, 919, 5.0), (1008, 1134, 770, 866, 4.5), (1418, 1566, 782, 886, 5.5)))
        self.claro = Claro(self.C)
        self.po = Polvo(MAPA['hidden']['persona'] > 0)
        n = MAPA['hidden']['nube'].astype(F32)
        d = cv2.distanceTransform((n > .5).astype(np.uint8), cv2.DIST_L2, 5)
        self.d = red(np.clip(d / 60, 0, 1) * (1 - smooth(560, 600, np.arange(1080, dtype=F32)[:, None])))
        q = Ctx(1920, 1080, 4)
        self.f = [red(6.28 * q.fbm(f_, 2)) for f_ in (5, 6, 3)]
        self.xx, self.yy = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))
        q = Ctx(3000, 1080, 8)
        self.nu = smooth(.50, .70, q.fbm(1.6, 4, sx=.5)) * smooth(640, 700, np.arange(1080, dtype=F32)[:, None])

    @staticmethod
    def uno_a_uno(h):
        """cuándo se da cada trazo de la gente: de izquierda a derecha, uno detrás de otro; y cada uno, de la cabeza a los pies: primero la mancha y encima, lo fino"""
        c, f = centro(h) / E, h['fase'].astype(int)
        q = np.searchsorted((700, 1002, 1260), c[:, 0] + .22 * np.clip(c[:, 1] - 900, 0, None))   # las sombras caen hacia la izquierda
        a, b = np.zeros(len(c)), np.zeros(len(c))
        for k in range(4):
            y = c[q == k, 1]
            a[q == k] = (y - y.min()) / (y.max() - y.min())
        e = np.array([(0, .24), (.10, .34), (.20, .48), (.32, .64), (.44, .80), (.58, .98), (.72, 1.12)])
        t0, t1 = e[f - 1].T
        return 16.10 + .10 * q + t0 + (t1 - t0) * np.clip(a + .16 * (ruido(len(a), 71) - .5), 0, 1)

    def en(self, t):
        D = self.C.copy()
        fin = 1 - float(ss(t, 21.55, 22.25))                                                    # antes de hilarse, todo se queda quieto
        g = self.claro.pinta(D, t)
        self.g.pinta(D, t, fin * float(ss(t, 16.4, 17.6)))

        def luz(f):
            # la nube se mueve por dentro; su borde, que es el de la montaña, no. Y donde se abre, la montaña tampoco
            d = self.d if g is None else self.d * (1 - np.clip(1.6 * blur(g, 9 * E), 0, 1))
            k = 9.0 * E * d * float(ss(t, 16.1, 17.4)) * fin
            dx, dy = k * np.sin(1.1 * t + self.f[0]), k * np.sin(.85 * t + self.f[1])
            f = cv2.remap(f, self.xx + dx, self.yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            f = f * (1 + .13 * float(ss(t, 16.1, 17.4)) * fin * d * np.sin(.9 * t + self.f[2]))[..., None]
            x = int(np.clip(1060 - 150 * (t - 16), 0, 1060))
            f = f * (1 - .34 * float(ss(t, 16.2, 17.5)) * fin * red(self.nu[:, x:x + 1920].astype(F32)))[..., None]
            p = self.po.en(t) * (.30 + .40 * float(Viento.racha(t))) * fin * float(ss(t, 16.6, 17.6))
            return f + (c_(222, 229, 238) - f) * p[..., None]
        return D, 'hidden', dict(antes=luz, monte=.04)
