"""mueve.py — cuadros que se mueven sin dejar de ser pinceladas.

  · Vista: un cuadro ya pintado que se vuelve a pintar, trazo a trazo, desde más cerca o más lejos: el aumento no estira píxeles, estira gestos;
  · hora de nacer de cada pincelada, según por dónde va la mano;
  · la cartela de cada escena («1 con el pulgar»…), que cae, se balancea y se recoge.
"""
import numpy as np

import fondos as FO
import guion as GU
import letreros as LT
import motor as MO
from base import F32, blur, lum, mix, smooth
from pintor import dibuja

SS, U, W, H = MO.SS, MO.U, MO.W, MO.H
c = GU.c
c_ = lambda *a: np.array(a, F32)


def suave(a, b, t):
    """de 0 a 1 sin arrancar ni frenar en seco"""
    u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1)
    return u * u * u * (u * (6 * u - 15) + 10)


def frena(a, b, t, p=3.0):
    """de 0 a 1: sale lanzado y se posa"""
    u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1)
    return 1 - (1 - u) ** p


def arranca(a, b, t, p=2.4):
    u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1)
    return u ** p


class Vista:
    """R: registro de trazos en píxeles de su propio cuadro"""

    def __init__(self, R, hasta=9):
        if isinstance(R, str):
            R = FO.trazos(R)
        if hasta < 9:
            R = MO.toma(R, R['fase'] <= hasta)
        self.R, self.n = R, len(R['cnt'])
        self.c = MO.centro(R)
        i = R['ini'].astype(np.int64)
        a, b = np.minimum.reduceat(R['P'], i), np.maximum.reduceat(R['P'], i)
        self.a, self.b = a, b

    def recorta(self, x0, y0, w=W, h=H, m=60):
        """solo lo que cae en una ventana, y con el origen en su esquina"""
        q = (self.b[:, 0] > x0 - m) & (self.a[:, 0] < x0 + w + m) & (self.b[:, 1] > y0 - m) & (self.a[:, 1] < y0 + h + m)
        R = MO.toma(self.R, q)
        R['P'] = R['P'] - c_(x0, y0)
        return Vista(R)

    def ve(self, z, cx, cy, px=W / 2, py=H / 2, wmin=.55, solo=None, ancho=1.0):
        """los trazos que se ven con un aumento z, con el punto (cx, cy) del cuadro en el sitio (px, py) de la pantalla"""
        m = self.R['w0'] * z * .6 + 4
        q = ((self.b[:, 0] - cx) * z + px > -m) & ((self.a[:, 0] - cx) * z + px < W + m) & ((self.b[:, 1] - cy) * z + py > -m) & ((self.a[:, 1] - cy) * z + py < H + m) & (self.R['w0'] * z > wmin)
        if solo is not None:
            q &= solo
        R = MO.toma(self.R, q)
        R['P'] = ((R['P'] - c_(cx, cy)) * F32(z) + c_(px, py)).astype(F32)
        R['w0'] = R['w1'] = (R['w0'] * z * ancho).astype(F32)
        R['cual'] = np.nonzero(q)[0]
        return R

    def pinta(self, C, z, cx, cy, tinte=None, prog=None, **k):
        R = self.ve(z, cx, cy, **k)
        if not len(R['cnt']):
            return C
        if tinte is not None:
            R['c0'] = R['c1'] = np.clip(tinte(R), 0, 255).astype(F32)
        dibuja(C, R, 0, len(R['cnt']), MO.diente(), SS, U, prog=None if prog is None else prog[R['cual']])
        return C


def gesto(P, w, col, seco=.78, seed=1, n=26):
    """una brochada: curva suave por los puntos P"""
    P = np.asarray(P, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    from scipy.interpolate import PchipInterpolator
    e = np.linspace(0, d[-1], n)
    Q = np.stack([PchipInterpolator(d, P[:, k])(e) for k in (0, 1)], 1)
    return MO.registro(Q[None].astype(F32), w, col, np.array([seed * 7919 + 13], np.uint32), seco)


class Cartela:
    """la tablilla de la escena: cae del borde de arriba con su golpe, se mece y se va por donde vino"""

    def __init__(self, n, t0, t1, x=1640, y=-26, esc=.86, a0=15.0, mansa=False):
        self.L, self.t0, self.t1, self.x, self.y, self.esc, self.a0 = LT.etiqueta(n, GU.ESCENAS[n - 1][3]), t0, t1, x, y, esc, a0
        self.s = 1 if n % 2 else -1
        self.mansa = mansa                                                               # baja despacio y sin golpe

    def pon(self, C, t):
        if t < self.t0 - .02 or t > self.t1 + .5:
            return C
        u = t - self.t0
        cae = 1 - np.exp(-6.5 * max(u, 0)) * np.cos(9.5 * max(u, 0))                       # el cordel da de sí y rebota
        if self.mansa:
            cae = 1 - np.exp(-3.2 * max(u, 0)) * (1 + 3.2 * max(u, 0))
        sube = arranca(self.t1, self.t1 + .5, t, 2.2)
        y = self.y - 260 * (1 - cae) - 300 * sube
        a = self.s * LT.pendulo(t, self.t0, self.a0, .66, .62, .55)
        return self.L.cuelga(C, 9e9, self.x, y, a, 0, self.esc)
