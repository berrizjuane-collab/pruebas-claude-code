"""agua.py — el Paiku Tso: la mitad de abajo de la pantalla.

Las pinceladas del agua no se mueven de su sitio: son siempre las mismas, tumbadas, y lo que cambia es lo que cada una refleja. En cada fotograma, cada
pincelada mira a la imagen de arriba (o a otra: ahí está el truco) allí donde la ola se lo manda, y toma ese color. Una pincelada tiene dos colores, el de
sus dos puntas, así que un borde que tiembla se tuerce dentro de ella.
"""
import cv2
import numpy as np
from numba import njit, prange

import motor as MO
from base import F32, Ctx, blur, mix, smooth
from pintor import dibuja

c_ = lambda *a: np.array(a, F32)
OR = 540
AL = 540                                                  # lo que hay por debajo de la orilla


@njit(parallel=True, fastmath=True, cache=True)
def muestrea(T, x, y):
    """el color de T (h, w, 3) en cada punto suelto, sin salirse"""
    n, H, W = len(x), T.shape[0], T.shape[1]
    o = np.empty((n, 3), np.float32)
    for i in prange(n):
        u, v = min(max(x[i], 0.0), W - 1.001), min(max(y[i], 0.0), H - 1.001)
        j, k = int(u), int(v)
        a, b = u - j, v - k
        for c in range(3):
            o[i, c] = (T[k, j, c] * (1 - a) + T[k, j + 1, c] * a) * (1 - b) + (T[k + 1, j, c] * (1 - a) + T[k + 1, j + 1, c] * a) * b
    return o


_r = np.random.default_rng(2005)
_n = 9
_OLAS = np.stack([_r.uniform(.6, 1.9, _n), _r.uniform(-.55, .55, _n), _r.uniform(.55, 1.35, _n), _r.random(_n) * 6.283, _r.uniform(.6, 1.0, _n)], 1).astype(F32)


def onda(x, d, t, viento=1.0):
    """x: columna; d: píxeles por debajo de la orilla. → (dx, dy) de lo que se ve ahí. Lejos tiembla menudo; cerca, ancho y despacio"""
    e = np.sqrt(np.maximum(d, 0) + 6.0)                                        # la perspectiva: junto a la orilla las ondas se aprietan
    s, q = np.zeros_like(x, F32), np.zeros_like(x, F32)
    for a, b, om, fa, am in _OLAS:
        f = a * 2.35 * e + b * x / (5.5 + .60 * e) + om * 1.15 * t + fa + 1.2 * np.sin(x / 260 + fa * 3 + .11 * t)
        s += am * np.sin(f)
        q += am * np.cos(f * .83 + 1.7)
    am = viento * (.35 + .030 * np.maximum(d, 0)) / 3.0
    return (am * .60 * q).astype(F32), (am * s).astype(F32), (s / 3.0).astype(F32)


def anillo(x, d, t, cx, t0, cd=2.0, vel=330.0, freno=.55, alto=26.0):
    """la onda redonda que hace algo al tocar el agua en (cx, orilla). → dx, dy, radio del frente en píxeles"""
    k = 2.6                                                                      # el círculo se ve tumbado
    r = np.hypot(x - cx, (d - cd) * k)
    q = max(t - t0, 0.0)
    R = vel * q / (1 + 0 * freno) * (1 + freno * q)
    u = (R - r) / 26.0
    am = alto * np.exp(-q * .9) * np.exp(-np.maximum(u, 0) * .22) * (u > 0) * np.minimum(u, 1.0)
    s = np.sin(u * 1.35) * am
    return (s * (x - cx) / np.maximum(r, 30)).astype(F32), (s * .5).astype(F32), r - R


class Agua:
    """R: las pinceladas (y de 0 a 540, contadas desde la orilla). `pinta` las reproduce con el color que toque"""

    def __init__(self, R, T, seed=3):
        self.R = {k: np.asarray(v).copy() for k, v in R.items()}
        i0, i1 = R['ini'], R['ini'] + R['cnt'] - 1
        # un poco hacia dentro desde cada punta: el color de una pincelada es el de lo que cubre, no el de su borde
        a, b = R['P'][i0], R['P'][i1]
        self.a, self.b = (a + .18 * (b - a)).astype(F32), (b + .18 * (a - b)).astype(F32)
        m = .5 * (a + b)
        o = muestrea(T.astype(F32), m[:, 0], m[:, 1])
        r = np.random.default_rng(seed)
        n = len(i0)
        l = np.clip(.35 + (o @ c_(.3, .59, .11)) / 150, 0, 1)[:, None]
        self.dev = ((r.normal(0, 7.5, (n, 1)) + np.clip(r.normal(0, 4.0, (n, 3)), -6, 6)) * l).astype(F32)
        self.n = n
        self.az = r.random(n).astype(F32)
        self.m = m.astype(F32)

    def mira(self, T, p, t, viento=1.0, dx=0, dy=0):
        """T: lo que se refleja, ya del revés (540 filas o más, la 0 en la orilla)"""
        ox, oy, s = onda(p[:, 0], p[:, 1], t, viento)
        x = p[:, 0] + ox + dx
        y = np.abs(p[:, 1] + oy + dy)
        return muestrea(T, x.astype(F32), y.astype(F32)), s

    def color(self, T, t, viento=1.0, dxa=0, dya=0, dxb=0, dyb=0, chispa=(150, 176, 214), brillo=.16):
        A, sa = self.mira(T, self.a, t, viento, dxa, dya)
        B, sb = self.mira(T, self.b, t, viento, dxb, dyb)
        # el lomo de la ola coge un poco del cielo; el seno, un poco del fondo
        k = (.5 * (sa + sb))[:, None]
        q = np.clip(k * 1.1 - .2, 0, 1) * brillo * (.4 + .6 * np.clip(self.m[:, 1:] / 300, 0, 1))
        h = np.clip(-k * 1.1 - .2, 0, 1) * brillo * .8
        f = lambda c: np.clip((c + self.dev) * (1 - q - h) + c_(*chispa) * q + c_(12, 30, 74) * h, 0, 255).astype(F32)
        return f(A), f(B)

    def pinta(self, C, a, b, prog=None, sel=None, dy=OR):
        """C: el lienzo entero a SS"""
        R = dict(self.R)
        R['c0'], R['c1'] = a, b
        if dy:
            R['P'] = R['P'] + c_(0, dy)
        if sel is not None:
            R = MO.toma(R, sel)
            prog = None if prog is None else prog[sel]
        dibuja(C, R, 0, len(R['cnt']), MO.diente(), MO.SS, MO.U, prog=prog)
        return C
