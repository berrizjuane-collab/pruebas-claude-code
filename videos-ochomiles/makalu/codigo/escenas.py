"""escenas.py — dónde está cada cosa en el trazo, cómo se abre cada hueco y por dónde va la cámara.

El trazo es un sitio (negro.py). Cada escena ocupa un trozo de él y tiene su manera de abrirse, que no se repite:

    Kāla       rendijas sueltas, una por golpe de metal, y al final los dos ojos
    el Barun   el pincel se queda sin pintura y el negro se clarea entero
    1954       el viento tumba las cerdas; lo que se ve, se ve en diagonal, y el negro se lo traga
    dos        un desgarrón de arriba abajo
    tres       ese desgarrón sigue bajando hecho un hilo de luz, y dos manos invisibles apartan las cerdas
    cuatro     el pincel da tres pasadas sobre los tres y quedan cuatro tiras; se sigue la cuerda, y cada una sube hasta su cara
    nueve      todo se cierra de golpe y todo se abre a la vez
    1961       el negro cruza de lado a lado; la rendija crece desde abajo, desde la luz del campamento
    1981       la cámara se va de lado y un pelo de luz se ensancha
    1990       caída libre; la luz entra por arriba, como el sol
    1997       la rendija se cierra sobre un casco y, cuando se abre, hay otros dos
    2009       a contraviento: las cerdas dan latigazos y la rendija no para de estrecharse

El primer plano y el final están en monte.py.
"""
import numpy as np

import letras
from base import F32, blur, lum, smooth
from guion import FIN, GOLPE, LATIDO, g
from motor import H, W, Pieza, acerca, arrastra, lee, mascara, vuela
from negro import Trazo, malla

T_ = None


def trazo():
    global T_
    if T_ is None:
        T_ = Trazo()
    return T_


def ss(a, b, x):
    return smooth(a, b, x)


def pasa(k, a=2.0, b=2.0):
    """de 0 a 1 sin velocidad constante: a manda en el arranque, b en la frenada"""
    k = float(np.clip(k, 0, 1))
    return k ** a / (k ** a + (1 - k) ** b) if 0 < k < 1 else k


def muelle(x, w=9.0, a=4.2):
    """llega pasándose un poco y se asienta"""
    return 0.0 if x <= 0 else 1 - np.exp(-a * x) * np.cos(w * x)


def rendija(X, Y, cx, hw, y0, y1, bx=26, by=300, tiembla=1.0):
    """0 cerrado … 1 abierto. Los extremos se deshacen en cerdas largas"""
    c = cx + tiembla * (15 * np.sin(Y / 310 + cx) + 8 * np.sin(Y / 121 + 2.1 * cx))
    d = np.abs(X - c)
    return smooth(hw + bx, max(hw - bx, 0), d) * smooth(y0 - by * .5, y0 + by * .5, Y) * smooth(y1 + by * .5, y1 - by * .5, Y)


def golpes(t):
    """cuánto hace del último golpe, y cuál fue"""
    c = int(np.floor(t / GOLPE + 1e-6))
    return t - c * GOLPE, c


class Escena:
    viento = False
    a = b = 0.0                                                          # entre qué horas puede verse
    des = None

    def abierto(self, t, X, Y):
        """0..1 en cada punto del trazo"""
        raise NotImplementedError

    def toma(self, t, cam):
        raise NotImplementedError

    def encima(self, im, t, cam):
        return im


def aleteo(M, amp, largo, vel, ang=0.0, amp2=.45):
    """ondas que corren por la tela o por el fuego. M: dónde"""
    def f(t):
        def d(x, y):
            m = lee(M, x, y)
            s = x * np.cos(ang) + y * np.sin(ang)
            q = np.sin(2 * np.pi * (s - vel * t) / largo + .9 * np.sin(y / 97) + .6 * np.sin(x / 151))
            r = np.sin(2 * np.pi * (s - 1.31 * vel * t) / (.47 * largo) + y / 61)
            o = m * amp * (q + amp2 * r)
            return -np.sin(ang) * o + .25 * o * np.cos(ang), np.cos(ang) * o + .25 * o * np.sin(ang)
        return d
    return f


# ------------------------------------------------------------------ 1. Kāla
class Kala(Escena):
    a, b = g(0, 7), g(2, 1.2)
    R = [(.55, 1.55, 262, 40, -430, 180), (2.0, 1.35, 268, 58, 40, 420), (3.5, 1.45, -6, 62, -420, 40), (5.0, 1.45, -100, 54, 40, 420)]        # latido, cuánto, x, media anchura, desde, hasta

    def __init__(self):
        self.cx, self.cy = 2700, 5200
        self.p = Pieza('mahakala', self.cx, self.cy, .95, g(1, -.6), g(1, 6.2), desde=.10)
        self.M = None

    def abierto(self, t, X, Y):
        x, y = X - self.cx, Y - self.cy
        o = np.zeros_like(X)
        l = (t - g(1)) / LATIDO
        for l0, d, cx, hw, y0, y1 in self.R:
            k = ss(l0 - .04, l0 + .16, l) * ss(l0 + d, l0 + d - .55, l)
            if k > 0:
                o = np.maximum(o, k * rendija(x, y, cx + 26 * (l - l0 - .5), hw * (.55 + .45 * k), y0, y1, 24, 260))
        k = ss(6.46, 6.75, l) * ss(8.9, 8.35, l)                                       # los dos ojos, y por un momento casi todo él entre las cerdas
        if k > 0:
            ojos = np.maximum(rendija(x, y, -102, 74, -520, 330, 24, 300), rendija(x, y, 96, 74, -520, 330, 24, 300))
            q = .50 * ss(6.7, 7.6, l) * smooth(760, 330, np.abs(x)) * smooth(620, 330, np.abs(y))
            o = np.maximum(o, k * np.maximum(ojos, q))
        return o

    def toma(self, t, cam):
        if self.M is None:
            m = mascara('mahakala', (1, 6, 7), 16)
            self.M = 1 - np.clip(m * 1.6, 0, 1)
        v = aleteo(self.M, 8.5, 230, 330, -1.45)(t)
        l = (t - g(1)) / LATIDO
        br = .92 + .35 * sum(np.exp(-max(l - l0, 0) / .5) * (l >= l0) for l0 in (.55, 2.0, 3.5, 5.0, 6.5))
        return np.clip(self.p.toma(t, cam, v) * br, 0, 255)


# ------------------------------------------------------------------ 2. el valle escondido
class Barun(Escena):
    a, b = g(2, -.5), g(3, .9)

    def __init__(self):
        self.cx, self.cy = 2500, 9000
        self.p = Pieza('barun', self.cx, self.cy, .95, g(2, -.55), g(2, 5.4), desde=.04)
        self.M = None

    def abierto(self, t, X, Y):
        x, y = X - self.cx, Y - self.cy
        l = (t - g(2)) / LATIDO
        # el pincel llega cargado y se va secando hacia abajo: primero alguna cerda suelta, luego media, luego casi ninguna
        n = .5 + .25 * np.sin(x / 173 + .6) + .25 * np.sin(x / 71 + 2)
        seco = ss(.05, 1.1, l - .35 * n) * .60 + .62 * ss(1.0, 2.9, l - .9 * n - .5 * np.abs(x) / 960)
        m = smooth(1010, 740, np.abs(x) + 60 * np.sin(y / 260)) * smooth(-720, -330, y + 90 * n) * smooth(395, 285, y + 50 * n)
        o = seco * (.36 + .64 * m) * (1 - smooth(620, 470, np.abs(x + 8) + 40 * np.sin(y / 90)) * smooth(390, 480, y + 40 * n))      # bajo la frase, negro limpio
        # el viento: el negro entra por la izquierda
        f = -1250 + 2700 * pasa((l - 8.05) / .95, 1.9, 1.2)
        return o * smooth(f - 120, f + 330, x + .35 * y + 160 * n)

    def toma(self, t, cam):
        if self.M is None:
            self.M = np.clip(1.5 * mascara('barun', (2,), 12), 0, 1)
        l = (t - g(2)) / LATIDO
        w = 1 + 2.2 * ss(7.4, 8.8, l)
        d0 = aleteo(self.M, 4.2 * w, 118, 210, .35)(t)
        return self.p.toma(t, cam, d0)

    def encima(self, im, t, cam):
        """el humo del enebro"""
        l = (t - g(2)) / LATIDO
        k = ss(3.2, 4.6, l)
        if k <= 0 or l > 9.4:
            return im
        x0, y0 = self.p.en_pantalla(.8125, .868, cam)
        vi = 1 + 4 * ss(7.5, 9, l)

        def lugar(e, f1, f2, b):
            """dónde está el humo a los e segundos de salir"""
            s = 150 * e ** .92
            am = 12 + 40 * e ** 1.15
            return np.stack([x0 + f1 * (4 + 13 * e) + am * np.sin(1.55 * e - 1.35 * (t - e * .25) + f2) * .6 - (26 * vi if vi < 1.5 else -90 * (vi - 1)) * e ** 1.45, y0 - s], -1)
        r = np.random.default_rng(44)
        tr = []
        for i in range(210):
            f1, f2, per, fa, w, tono = r.normal(), r.normal(0, .35), 4.6, r.random(), r.uniform(.6, 1.35), r.random()
            e = ((t / per + fa) % 1) * per
            if t - e < g(2, 3.0):
                continue
            q = np.linspace(max(e - .42, 0), e, 7)
            P = lugar(q, f1, f2, 0)
            c = np.array((206, 208, 204)) * (1 - .30 * tono) + np.array((-10, -4, 10)) * tono
            tr.append((P.astype(F32), w * (5 + 9.5 * e ** .85), c, .46 * k * ss(0, .4, e) * ss(per, per * .45, e), 1000 + i))
        tr.sort(key=lambda z: -z[1])
        return vuela(im, tr)


# ------------------------------------------------------------------ 3. la tormenta
def nieve(im, t, ang, vel, n, k, seed, largo=(70, 230), ancho=(1.6, 5.2), color=(214, 218, 224), k_on=60, calma=None):
    r = np.random.default_rng(seed)
    c, s = np.cos(ang), np.sin(ang)
    tr = []
    for i in range(n):
        z = r.random() ** 1.7
        L, w, v = largo[0] + (largo[1] - largo[0]) * z, ancho[0] + (ancho[1] - ancho[0]) * z, vel * (.45 + .75 * z) * r.uniform(.85, 1.15)
        u0, v0, f, a = r.uniform(0, 2700), r.uniform(-300, 1400), r.uniform(0, 6.28), r.uniform(.35, .95)
        u = (u0 + v * t) % 2700 - 350
        q = np.linspace(0, L, 5)
        x, y = u - q * c - (0 if c > 0 else 0), (v0 + np.tan(ang) * (u - 960) * (1 if c > 0 else 1)) % 1400 - 160
        P = np.stack([u + (q - L) * (1 if c > 0 else -1) * abs(c), y + (q - L) * s + 7 * np.sin((q + u) / k_on + f)], -1)
        if c < 0:
            P[:, 0] = W - (u + (q - L) * abs(c))
        if calma is not None:                                                            # alrededor de las letras el viento amaina
            x0, y0, x1, y1 = calma
            d = np.hypot(np.maximum(np.maximum(x0 - P[:, 0], P[:, 0] - x1), 0), np.maximum(np.maximum(y0 - P[:, 1], P[:, 1] - y1), 0)).min()
            a = a * smooth(0, 70, d)
        tr.append((P.astype(F32), w, np.array(color) * r.uniform(.72, 1.05), a * k, seed + i))
    return vuela(im, tr)


class Tormenta(Escena):
    a, b = g(3, -.2), g(4, .2)
    viento = True

    def __init__(self):
        self.cx, self.cy = 3900, 12300
        self.p = Pieza('tormenta', self.cx - 118, self.cy - 6, 1.0, g(3, -.1), g(3, 5.2), desde=.05)       # los dos, con la cabeza dentro
        self.M = None

    def abierto(self, t, X, Y):
        x, y = X - self.cx, Y - self.cy
        l = (t - g(3)) / LATIDO
        w = 1 + .06 * np.sin(5.1 * t) + .05 * np.sin(8.7 * t + 1)                       # las rachas
        ab = 545 * muelle((l - .25) / 1.5, 5.5, 3.6) * w
        ci = pasa((l - 6.2) / 2.7, 1.8, 1.5)
        hw = ab * (1 - ci) + 34 * ci
        cx = -222 + (-285 - -222) * ci
        o = rendija(x, y, cx, max(hw, 1), -600 + 230 * ci, 470 - 130 * ci, 60, 420) * ss(.2, .6, l)
        return o * ss(9.0, 8.5, l)

    def toma(self, t, cam):
        if self.M is None:
            self.M = 1 - np.clip(1.4 * mascara('tormenta', (1, 2, 3, 4, 5, 7), 14), 0, 1)
            self.F = np.clip(1.4 * mascara('tormenta', (2, 3, 4), 8), 0, 1)
        a, b = aleteo(self.M, 9, 330, 900, .245, .6)(t), aleteo(self.F, 1.8, 70, 520, .5)(t)
        return self.p.toma(t, cam, lambda x, y: tuple(p + q for p, q in zip(a(x, y), b(x, y))))

    def encima(self, im, t, cam):
        l = (t - g(3)) / LATIDO
        k = ss(-1.0, .6, l) * ss(9.6, 8.4, l)
        return nieve(im, t, .245, 2500, 230, k, 54, calma=(1330, 230, 1790, 330) if l < 3.1 else (1330, 280, 1790, 500)) if k > 0 else im


# ------------------------------------------------------------------ 4, 5 y 6. los tres días
def cara(x, y, p, u, v, r=(150, 175)):
    return np.exp(-((x - u * p.w) / r[0]) ** 2 - ((y - v * p.h) / r[1]) ** 2)


HILO = (247, 224, 178)


class Dos(Escena):
    a, b = g(4, -.1), g(5, 1.0)
    S = 14                                                                             # el hueco no está en el centro del cuadro, sino entre los dos

    def __init__(self):
        self.cx, self.cy = 2650, 15600
        self.p = Pieza('dos', self.cx, self.cy, 1.0, g(4, -.5), g(4, 5.2), desde=.05, fuera=HILO)

    def abierto(self, t, X, Y):
        x, y = X - self.cx - self.S, Y - self.cy
        l = (t - g(4)) / LATIDO
        if l < .12:
            return np.zeros_like(X)
        yf = -1000 + 2100 * pasa((l - .12) / .85, 2.2, 1.6)                            # por dónde va el desgarrón
        hw = 8 + 440 * muelle((l - .55) / 1.5, 6.5, 4.0)
        fin = pasa((l - 7.9) / .95, 2.4, 1.6)
        hw = hw * (1 - fin) + 5 * fin
        rasga = 46 * np.exp(-max(l - .5, 0) / .9) * (1 - fin)                          # el borde, recién roto, es irregular
        c = rasga * (np.sin(y / 47) + .6 * np.sin(y / 19 + 1))
        o = rendija(x + c * .5, y, 0, hw, -2000, 545, 26 - 20 * fin, 300, 1 - .9 * fin)
        return o * smooth(yf + 170, yf - 170, y + 60 * np.sin(x / 31))

    def toma(self, t, cam):
        l = (t - g(4)) / LATIDO
        sube = 15 * ss(1.0, 7.5, l) + 2.5 * np.sin(2 * np.pi * (l - .3) / 2) * ss(1, 2, l)  # tira de él

        def v(x, y):
            m = cara(x, y, self.p, .345, .70, (330, 330))
            return -.40 * sube * m, sube * m
        lu = lambda x, y: 1 + .20 * np.exp(-max(l, 0) / .9) * cara(x, y, self.p, .69, .29) + .24 * (np.exp(-max(l - 1, 0) / 1.2) if l > 1 else 0) * cara(x, y, self.p, .35, .66)
        return self.p.toma(t, cam, v, lu)


class Tres(Escena):
    a, b = g(4, 7.9), g(6, 1.2)

    def __init__(self):
        self.cx, self.cy = 2664, 18500
        self.p = Pieza('tres', self.cx, self.cy, 1.0, g(5, -.4), g(5, 5.0), desde=.05, fuera=HILO)

    def ancho(self, l):
        return 5 + 625 * muelle((l - .1) / 1.9, 5.2, 3.6)

    def abierto(self, t, X, Y):
        x, y = X - self.cx, Y - self.cy
        l = (t - g(5)) / LATIDO
        hw = self.ancho(l)
        ab = ss(0, 1.2, l)
        # el hilo de luz que baja del día anterior; y dentro de él, el hueco: su borde de arriba nunca pasa del borde del cuadro
        o = rendija(x, y, 0, 5, -2560, -2500 + 3250 * pasa((l + .80) / .85, 1.5, 1.3), 8, 300, .1) * (l > -.80) * ss(.42, .12, l)
        o = np.maximum(o, rendija(x, y, 0, hw, -520 - 130 * ss(.6, 1.5, l), 700 - 170 * ab, 8 + 40 * ab, 330, .1 + .9 * ab) * ss(.0, .12, l))
        # el pincel vuelve tres veces, de izquierda a derecha, y deja cuatro tiras
        for i, (bx, w) in enumerate(((-440, 128), (30, 142), (505, 142))):
            if l < 7.65 + .28 * i:
                continue
            yf = -760 + 1700 * pasa((l - 7.65 - .28 * i) / .75, 1.5, 1.4)
            o = o * (1 - smooth(w + 26, w - 22, np.abs(x - self.D - bx + 9 * np.sin(y / 170 + i))) * smooth(yf + 210, yf - 210, y))
        sale = ss(8.2, 8.9, l)
        if sale > 0:
            o = o * (1 - sale * smooth(560, 640, np.abs(x)))
        return o
    D = 0

    def des(self, t, X, Y):
        """las cerdas, apartadas"""
        l = (t - g(5)) / LATIDO
        x = X - self.cx
        k = ss(0, 1.0, l) * (1 - .55 * ss(1.0, 3.0, l))
        return -np.sign(x) * 150 * k * np.exp(-np.maximum(np.abs(x) - self.ancho(l), 0) / 170)

    def toma(self, t, cam):
        l = (t - g(5)) / LATIDO
        ri = ss(1.5, 2.5, l)                                                            # se ríen: los hombros suben y bajan
        o = [2.0 * ri * max(0, np.sin(2 * np.pi * 3.1 * t + f)) * (.55 + .45 * np.sin(1.3 * t + 2 * f)) for f in (0, 2, 4.2)]
        H_ = ((.328, .30), (.503, .26), (.667, .28))

        def v(x, y):
            m = [cara(x, y, self.p, u, w + .10, (190, 330)) for u, w in H_]
            return 0 * x, sum(a * b for a, b in zip(m, o))
        lu = lambda x, y: 1 + sum(.22 * (np.exp(-(l - l0) / 1.3) if l > l0 else 0) * cara(x, y, self.p, *h) for l0, h in zip((2, 3, 4), (H_[0], H_[2], H_[1])))
        return self.p.toma(t, cam, v, lu)


class Cuatro(Escena):
    a, b = g(5, 8.1), g(7)
    E = .93
    XS = [(u - .5) * 2304 * .93 for u in (.176, .385, .612, .835)]
    ARR = [-470, -330, -470, -470]

    def __init__(self):
        self.cx, self.cy = 2664, 21400
        self.p = Pieza('cuatro', self.cx, self.cy, self.E, g(6, -.6), g(6, 5.6), desde=.05, fuera=HILO)

    def abierto(self, t, X, Y):
        x, y = X - self.cx, Y - self.cy
        l = (t - g(6)) / LATIDO
        o = np.zeros_like(X)
        for i, (cx, ar) in enumerate(zip(self.XS, self.ARR)):
            hilo = ss(1.2, .5, l)                                                      # los cuatro hilos que gotean de las cuatro tiras
            if hilo > 0:
                o = np.maximum(o, hilo * rendija(x, y, cx, 5, -2330, 330, 6, 200, .1))
            ab = ss(.35 + .22 * i, 1.6 + .22 * i, l)
            su = muelle((l - 4.78 - i) / .72, 5.5, 4.4)
            hw = 5 + 118 * ab + 74 * su
            o = np.maximum(o, np.maximum(ab, .0) * rendija(x, y, cx, hw, 215 + (ar - 215) * su, 382, 24, 150 + 150 * su))
            ci = ss(8.72, 8.96, l)                                                     # y se cierran las cuatro a la vez, justo antes del golpe
            o = o * (1 - ci * (np.abs(x - cx) < 235))
        return o

    def toma(self, t, cam):
        l = (t - g(6)) / LATIDO
        U = ((.172, .36), (.385, .47), (.608, .34), (.832, .37))
        lu = lambda x, y: 1 + sum(.26 * (np.exp(-(l - 5 - i) / 1.2) if l > 5 + i else 0) * cara(x, y, self.p, *h) for i, h in enumerate(U))

        def v(x, y):
            s = 9 * np.sin(2 * np.pi * (l - 5) / 1.5) * ss(5, 5.6, l) * np.exp(-((x - .08 * 2304) / 170) ** 2 - ((y - 130) / 330) ** 2)     # Bouvier agita el piolet
            m = [cara(x, y, self.p, a, b + .12, (170, 300)) for a, b in U]
            return s, sum(1.8 * max(0, np.sin(2 * np.pi * 2.9 * t + 1.7 * i)) * ss(5.3 + i, 6 + i, l) * q for i, q in enumerate(m))
        return self.p.toma(t, cam, v, lu)


# ------------------------------------------------------------------ 7. los nueve
class Nueve(Escena):
    a, b = g(7), g(8, .35)
    #      cuadro, centro, media anchura, corrimiento del cuadro, y las caras (nota, u, v)
    V = [('n2', -694, 214, 0, ((0, .69, .27), (1, .36, .64))), ('n3', -138, 298, 14, ((2, .20, .41), (3, .755, .385), (4, .515, .375))),
         ('n4', 560, 352, -14, ((5, .18, .43), (6, .295, .53), (7, .66, .435), (8, .925, .475)))]

    def __init__(self):
        self.cx, self.cy = 2816, 24600
        self.p = [Pieza(n, self.cx + x + dx, self.cy - 60, .80, g(7, -.9), g(7, 3.4), desde=.35, par=.03) for n, x, _, dx, _ in self.V]

    def hueco(self, i, t, x, y):
        l = (t - g(7)) / LATIDO
        _, cx, hw, _, _ = self.V[i]
        k = muelle((l + .02) / 1.25, 6.0, 4.6)
        o = rendija(x, y, cx, max(1, (hw + 9) * k), -900, 338, 20, 170, .55)
        xf = 1350 - 2750 * pasa((l - 8.3) / .85, 1.7, 1.3)                               # el negro cruza de derecha a izquierda
        return o * smooth(xf + 60, xf - 330, x - .22 * y)

    def abierto(self, t, X, Y):
        x, y = X - self.cx, Y - self.cy
        return np.maximum.reduce([self.hueco(i, t, x, y) for i in range(3)])

    def toma(self, t, cam):
        X, Y = malla(cam)
        l = (t - g(7)) / LATIDO
        A = None
        for i, (p, (_, cx, hw, dx, ca)) in enumerate(zip(self.p, self.V)):
            def lu(x, y):
                q = .70 + .10 * np.exp(-max(l, 0) / .8)
                for n, u, v in ca:
                    q = q + (.42 * ss(n - .12, n + .18, l) + .30 * (np.exp(-(l - n) / .9) if l > n else 0)) * np.exp(-((x - u * p.w) / 165) ** 2 - ((y - v * p.h) / 230) ** 2)
                    q = q + .10 * ss(n, n + .4, l)
                return np.minimum(q, 1.32)

            def v(x, y):
                return 0 * x, sum(2.6 * abs(np.sin(np.pi * (l - n))) * ss(n, n + .3, l) * cara(x, y, p, u, w + .10, (130, 260)) for n, u, w in ca)
            a = p.toma(t, cam, v, lu)
            if A is None:
                A = a
            else:
                m = (np.arange(W) + .5 - W / 2) / cam[2] + cam[0] - self.cx
                A = np.where((m > (self.V[i - 1][1] + self.V[i - 1][2] + cx - hw) / 2)[None, :, None], a, A)
        return A


# ------------------------------------------------------------------ 8, 9 y 10. las rendijas
class Mulgrew(Escena):
    a, b = g(8, .3), g(8, 6.0)

    def __init__(self):
        self.cx, self.cy = 1650, 27600
        self.p = Pieza('mulgrew', self.cx, self.cy, .86, g(8, -.2), g(8, 3.6), desde=.10)

    def abierto(self, t, X, Y):
        x, y = X - self.cx - 6, Y - self.cy
        l = (t - g(8)) / LATIDO
        k = pasa((l - .45) / 1.5, 2.2, 1.9)
        yf = 620 - 1500 * k                                                             # crece hacia arriba
        return rendija(x, y, -34 * ss(.45, 2.0, l), 40 + 330 * ss(.45, 2.0, l), -470, 430, 34, 330) * smooth(yf - 160, yf + 240, y) * (l > .4)

    def toma(self, t, cam):
        l = (t - g(8)) / LATIDO
        res = 2.0 * np.sin(2 * np.pi * t / 3.4)
        luz = .85 + .25 * np.sin(7.3 * t) * np.sin(3.1 * t + 1) + .25 * ss(1.0, 2.0, l)
        v = lambda x, y: (0 * x, res * cara(x, y, self.p, .53, .52, (190, 210)))
        lu = lambda x, y: 1 + (luz - .9) * np.exp(-((x - .363 * 2304) / 55) ** 2 - ((y - .505 * 1296) / 55) ** 2)
        return self.p.toma(t, cam, v, lu)


class Kukuczka(Escena):
    a, b = g(8, 4.2), g(9, 1.9)
    S = -112

    def __init__(self):
        self.cx, self.cy = 3900, 27900
        self.p = Pieza('kukuczka', self.cx, self.cy, 1.0, g(8, 4.3), g(8, 8.2), desde=.10)

    def abierto(self, t, X, Y):
        x, y = X - self.cx - self.S, Y - self.cy
        l = (t - g(8)) / LATIDO
        hw = 3 + 248 * pasa((l - 5.15) / 1.35, 2.6, 2.0)
        return rendija(x, y, 0, hw, -640, 560, 10 + 16 * ss(5.2, 6, l), 380, .25 + .75 * ss(5.2, 6.2, l)) * ss(4.4, 4.7, l)

    def toma(self, t, cam):
        l = (t - g(8)) / LATIDO
        ps = max(l - 6.0, 0)
        s = 5.2 * (np.floor(ps) + pasa(ps % 1, 3, 3))                                    # un paso por latido, el golpe no lo para

        def v(x, y):
            m = np.exp(-(((x - .423 * 2304) / 62) ** 2 + ((y - .347 * 1296) / 62) ** 2) ** 2)
            return -s * .76 * m, s * .62 * m
        return self.p.toma(t, cam, v)


class Kitty(Escena):
    a, b = g(9, .6), g(9, 6.02)
    HX = -185                                                                            # dónde queda el casco

    def __init__(self):
        self.cx, self.cy = 3650, 31400
        self.p = Pieza('kitty', self.cx, self.cy - 20, 1.0, g(9, .5), g(9, 4.0), desde=.10)
        self.M = None

    def abierto(self, t, X, Y):
        x, y = X - self.cx, Y - self.cy
        l = (t - g(9)) / LATIDO
        yf = -900 + 1700 * pasa((l - 1.05) / 1.0, 1.6, 2.4)                              # la luz entra por arriba
        ci = pasa((l - 5.0) / .92, 2.2, 1.7)
        hw = 282 * (1 - ci) + 5 * ci
        cx = -112 * (1 - ci) + self.HX * ci
        return rendija(x, y, cx, hw, -700 + 420 * ci, 440 - 480 * ci, 26 - 18 * ci, 330 - 120 * ci) * smooth(yf + 260, yf - 200, y) * (l > 1.0)

    def toma(self, t, cam):
        if self.M is None:
            x, y = np.meshgrid(np.arange(576) * 4, np.arange(324) * 4)
            self.M = (np.exp(-((x - 780) / 120) ** 2 - ((y - 700) / 160) ** 2) * smooth(900, 830, x)).astype(F32)
        l = (t - g(9)) / LATIDO
        a = aleteo(self.M, 7.5, 170, 260, 2.0)(t)
        q = 3.0 * np.sin(2 * np.pi * t / 2.6)
        v = lambda x, y: (a(x, y)[0], a(x, y)[1] + q * np.exp(-((x - 1300) / 300) ** 2 - ((y - 700) / 400) ** 2))
        lu = lambda x, y: .80 + .32 * ss(1.2, 3.4, l) * smooth(1500, 500, y + .3 * (1000 - x)) + .08
        return self.p.toma(t, cam, v, lu)


class Cascos(Escena):
    a, b = g(9, 6.02), g(10, 3.5)

    def __init__(self, k):
        self.cx, self.cy = k.cx + k.HX + 0, k.cy + 0
        self.p = Pieza('cascos', self.cx + 5, self.cy - 118, .66, g(9, 4.4), g(9, 8.4), desde=.30, par=0.0)
        self.k = k

    def abierto(self, t, X, Y):
        x, y = X - self.cx, Y - self.cy
        l = (t - g(9)) / LATIDO
        ab = pasa((l - 6.05) / 1.1, 1.7, 2.6)
        ci = ss(9.6, 11.6, l)                                                            # no se cierra: se apaga
        hw = 5 + 158 * ab
        return rendija(x, y, 0, hw, -280 - 90 * ab, -40 + 330 * ab, 8 + 16 * ab, 210 + 60 * ab) * (1 - .62 * ci) * (1 - ss(11.0, 12.2, l))

    def toma(self, t, cam):
        l = (t - g(9)) / LATIDO
        return self.p.toma(t, cam) * (1.12 - .62 * ss(9.4, 11.6, l))


class Invierno(Escena):
    a, b = g(10, 2.6), g(11, 9)
    viento = True
    S = 38

    def __init__(self):
        self.cx, self.cy = 4350, 34200
        self.p = Pieza('invierno', self.cx, self.cy, .95, g(10, 2.4), g(10, 6.6), desde=.08)
        self.M = None

    def abierto(self, t, X, Y):
        x, y = X - self.cx - self.S, Y - self.cy
        l = (t - g(10)) / LATIDO
        la = 1 - ss(8.6, 9.5, l)
        azote = la * (26 * np.sin(y / 190 - 8.2 * t) + 12 * np.sin(y / 83 - 13.7 * t))     # el latigazo corre por las cerdas
        hw = 236 * muelle((l - 3.1) / 1.1, 7, 4) * (1 - .30 * ss(4.2, 8.8, l)) * (1 + .10 * la * np.sin(9.1 * t) * np.sin(3.7 * t))
        return rendija(x + azote, y, 0, max(hw, 1), -560, 470, 26, 380) * ss(3.0, 3.3, l)

    def toma(self, t, cam):
        if self.M is None:
            self.M = 1 - np.clip(1.4 * mascara('invierno', (1, 2, 3, 4, 5, 7), 14), 0, 1)
            self.F = np.clip(1.4 * mascara('invierno', (2, 3), 8), 0, 1)
        a, b = aleteo(self.M, 9, 300, 950, 3.0, .6)(t), aleteo(self.F, 2.0, 60, 620, 2.6)(t)
        return self.p.toma(t, cam, lambda x, y: tuple(p + q for p, q in zip(a(x, y), b(x, y))))

    def encima(self, im, t, cam):
        l = (t - g(10)) / LATIDO
        k = ss(2.4, 3.6, l) * ss(10.3, 9.0, l)
        return nieve(im, t, np.pi - .14, 3100, 190, k, 2009, (90, 300), (1.4, 4.6), (222, 224, 226), calma=(130, 460, 600, 700)) if k > 0 else im


# ------------------------------------------------------------------ la cámara
def poses(e):
    """de cada escena, dónde se queda la cámara: función del tiempo → (x, y, zoom, giro). Nunca está quieta del todo"""
    k, b, to, d, tr, cu, n, m, ku, ki, ca, inv = (e[q] for q in ('kala', 'barun', 'tormenta', 'dos', 'tres', 'cuatro', 'nueve', 'mulgrew', 'kukuczka', 'kitty', 'cascos', 'invierno'))
    L = lambda t, c: (t - g(c)) / LATIDO

    def cuerda(t):
        l = L(t, 6)
        q = pasa((l - .2) / 4.9, 1.3, 1.5)
        z = pasa((l - 4.1) / 1.6, 2, 2)
        return cu.cx + (-430 + 860 * q) * (1 - z), cu.cy + 205 * (1 - z) + 8 * z - 5 * max(l - 5, 0), 1.22 - .22 * z, .012 * np.sin(l) * (1 - z)
    return [
        lambda t: (k.cx - 300 + 6 * L(t, 1), k.cy - 60 + 15 * L(t, 1), 1.0 + .006 * L(t, 1), 0.0),
        lambda t: (b.cx + 8 - 4 * L(t, 2), b.cy + 96 - 6 * L(t, 2), 1.0 + .003 * L(t, 2), 0.0),
        lambda t: (to.cx + 95 + 5 * L(t, 3) + 5 * np.sin(6.1 * t), to.cy + 20 + 6 * L(t, 3) + 4 * np.sin(7.7 * t + 1), 1.0 + .004 * L(t, 3), .21 + .006 * np.sin(4.3 * t)),
        lambda t: (d.cx + d.S - 235, d.cy - 40 + 7 * L(t, 4), 1.0 + .004 * L(t, 4), -.004),
        lambda t: (tr.cx - 245, tr.cy + 10 - 3 * L(t, 5), 1.0 + .005 * L(t, 5), .003),
        cuerda,
        lambda t: (n.cx, n.cy - 6, 1.035 - .035 * (1 - np.exp(-max(L(t, 7), 0) / 2.2)) - .001 * L(t, 7), 0.0),
        lambda t: (m.cx - 330 - 4 * L(t, 8), m.cy + 6 * L(t, 8), 1.0 + .006 * L(t, 8), 0.0),
        lambda t: (ku.cx + ku.S + 330 + 4 * (L(t, 8) - 5), ku.cy - 4 * (L(t, 8) - 5) - 105 * pasa((L(t, 8) - 5.2) / 5.2, 1.5, 1.6), 1.0 + .34 * pasa((L(t, 8) - 5.2) / 5.2, 1.5, 1.6), 0.0),
        lambda t: (ki.cx - 262, ki.cy - 6 - 7 * L(t, 9), 1.0 + .004 * L(t, 9), 0.0),
        lambda t: (ca.cx + 230 + 3 * (L(t, 9) - 6), ca.cy + 6 * (L(t, 9) - 6), 1.0 - .003 * (L(t, 9) - 6), 0.0),
        lambda t: (inv.cx + inv.S - 200 - 7 * (L(t, 10) - 3) + 5 * np.sin(7.3 * t), inv.cy - 10 - 6 * (L(t, 10) - 3) + 5 * np.sin(8.9 * t), 1.0 + .010 * (L(t, 10) - 3), -.075 + .007 * np.sin(5.3 * t)),
    ]


#      entre qué horas viaja la cámara a la siguiente, y con qué arranque y qué frenada
VIAJES = [(g(1, 8.25), g(2, 1.1), 3.0, 1.7), (g(2, 8.1), g(3, .9), 2.0, 2.0), (g(3, 8.1), g(4, .5), 2.4, 3.0), (g(4, 8.05), g(5, .9), 2.6, 2.2), (g(5, 8.35), g(6, 1.0), 2.0, 2.4),
          (g(6, 8.70), g(7, 0), 2.2, 2.6), (g(7, 8.75), g(8, .65), 2.0, 2.6), (g(8, 4.45), g(8, 5.75), 2.8, 2.4), (g(9, .55), g(9, 1.75), 3.2, 1.8), (g(9, 5.3), g(9, 7.3), 2.0, 2.0), (g(10, 2.55), g(10, 3.75), 2.6, 3.0)]


class Mundo:
    def __init__(self):
        self.e = dict(kala=Kala(), barun=Barun(), tormenta=Tormenta(), dos=Dos(), tres=Tres(), cuatro=Cuatro(), nueve=Nueve(), mulgrew=Mulgrew(), kukuczka=Kukuczka(), kitty=Kitty())
        self.e['cascos'], self.e['invierno'] = Cascos(self.e['kitty']), Invierno()
        self.e['tres'].D = 0
        self.poses = poses(self.e)
        self.t = trazo()

    def camara(self, t, golpe=True):
        i = 0
        for j, (a, b, _, _) in enumerate(VIAJES):
            if t >= a:
                i = j
        a, b, p, q = VIAJES[i]
        if t < VIAJES[0][0]:
            c = np.array(self.poses[0](t))
            k = 1 - pasa((t - g(0, 7.2)) / (g(1, 2.2) - g(0, 7.2)), .9, 2.6)            # llega cayendo
            c = c + np.array((0, -4300 * k, 0, 0))
        else:
            k = pasa((t - a) / (b - a), p, q)
            c = (1 - k) * np.array(self.poses[i](t)) + k * np.array(self.poses[i + 1](t))
        if golpe:
            d, n = golpes(t)
            f = {2: .5, 7: 1.3, 9: .9}.get(n, 1.0)
            if n >= 1:
                c[1] += f * 11 * np.exp(-d / .10) * np.cos(2 * np.pi * 8.5 * d)
                c[2] *= 1 + f * .014 * np.exp(-d / .16)
        return c

    def carga(self, t, cam, quien=None, X=None, Y=None):
        """→ carga del trazo y qué escena se ve en cada sitio"""
        if X is None:
            X, Y = malla(cam)
        o, q = np.zeros_like(X), np.zeros(X.shape, np.int8) - 1
        for i, e in enumerate(self.e.values()):
            if e.a <= t < e.b if quien is None else i in quien:
                a = e.abierto(t, X, Y)
                m = a > o
                o, q = np.where(m, a, o), np.where(m, i, q)
        return 3.1 - 6.3 * o, q, X, Y

    def cuadro(self, t):
        cam = self.camara(t)
        L, q, X, Y = self.carga(t, cam)
        A = np.zeros((H, W, 3), F32) + (17, 17, 26)
        des, es = np.zeros_like(L), list(self.e.values())
        for i in np.unique(q[L < 2.7]):
            m = np.repeat(np.repeat(q == i, 8, 0), 8, 1)
            e = es[i]
            a = e.toma(t, cam)
            A = a if m.all() else np.where(m[..., None], a, A)
            if e.des is not None:
                des = des + e.des(t, X, Y)
        for e in es:                                                             # un cuadro que ya se está pintando no espera a que lo miren
            for p in (e.p if isinstance(e.p, list) else [e.p]):
                if p.entra is not None and p.entra <= t < p.sale and e.a <= t:
                    p.imagen(t)
        d, n = golpes(t)
        if n >= 1:                                                               # con el golpe, el negro aprieta
            L = L + .55 * np.exp(-d / .16) * (n != 7)
        vi = ss(g(2, 7.6), g(3, .2), t) * ss(g(4, .1), g(3, 8.6), t) * 15 + ss(g(10, 2.6), g(10, 3.4), t) * ss(g(11, .8), g(10, 8.7), t) * 11
        o = self.t.revela(A, L, cam, des, (vi, 640.0, -7.5 * t), brillo=1.0 + .9 * np.exp(-d / .22) * (n >= 1), rebote=1.0)
        for e in es:
            if e.a <= t < e.b and not e.viento:
                o = e.encima(o, t, cam)
        c1 = self.camara(t + 1 / 60, False)
        c0 = self.camara(t - 1 / 60, False)
        v = (c1 - c0) * .55                                                      # medio fotograma largo de obturador
        gi = cam[3]
        vx, vy = (v[0] * np.cos(gi) + v[1] * np.sin(gi)) * cam[2], (-v[0] * np.sin(gi) + v[1] * np.cos(gi)) * cam[2]
        o = arrastra(o, vx, vy)
        if abs(c1[2] / c0[2] - 1) > .004:
            o = acerca(o, (c1[2] / c0[2] - 1) * .55)
        for e in es:                                                             # la nieve va con el aire, no con la cámara: no se arrastra con ella
            if e.a <= t < e.b and e.viento:
                o = e.encima(o, t, cam)
        return o


def con_letras(im, t):
    for x in letras.todos():
        im = x.pon(im, t)
    return im
