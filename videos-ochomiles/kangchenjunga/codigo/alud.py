"""alud.py — la nube de un alud: bolas de nieve en polvo que ruedan ladera abajo, crecen y se alcanzan unas a otras."""
import numpy as np
from numba import njit

from base import F32, smooth

c_ = lambda *q: np.array(q, F32)


@njit(cache=True)
def _bolas(L, A, B, cx, cy, r, luz, n0, op):
    """pinta esferas de atrás adelante. L: luz; A: cuánto tapa; B: brillo propio"""
    H, W = L.shape
    for k in range(len(cx)):
        x, y, q = cx[k], cy[k], r[k]
        for i in range(max(0, int(y - q)), min(H, int(y + q) + 1)):
            for j in range(max(0, int(x - q)), min(W, int(x + q) + 1)):
                u, v = (j - x) / q, (i - y) / q
                d = u * u + v * v
                b = n0[(i * 3 + k * 37) % n0.shape[0], (j * 3 + k * 91) % n0.shape[1]]
                d = d * (1 + 1.6 * (b - .5))
                if d >= 1:
                    continue
                z = (1 - d) ** .5
                l = max(0., u * luz[0] + v * luz[1] + z * luz[2])
                a = min(1., (1 - d) * 1.9) * op[k]
                L[i, j] += (l * (.75 + .5 * b) - L[i, j]) * a
                A[i, j] += (1 - A[i, j]) * a
                B[i, j] += ((1 - v) * .5 - B[i, j]) * a


class Alud:
    """camino: puntos (u, v) por donde baja; llega: [(fracción del camino, segundo)]; ancho y tamaño de las bolas crecen al bajar"""

    def __init__(self, camino, llega, W, H, n=7000, seed=5):
        g = np.random.default_rng(seed)
        self.W, self.H = W, H
        p = np.array(camino, float)
        d = np.r_[0, np.cumsum(np.hypot(*(np.diff(p, axis=0) * (16 / 9, 1)).T))]
        self.s, self.p = d / d[-1], p
        f, t = np.array(llega, float).T
        self.f, self.t = f, t
        self.nace = np.sort(g.uniform(0, 1.0, n)) ** .85                              # en qué punto del camino nace cada bola
        self.lado, self.fase = g.normal(0, .50, n).clip(-1.5, 1.5), g.random(n)
        # no baja como un tubo: a cada lado echa lenguas, unas largas y otras cortas
        q = self.nace[:, None] * (17, 31, 53) + np.where(self.lado > 0, 2.1, 5.3)[:, None] + (.4, 1.9, 4.2)
        self.lengua = 1 + (np.sin(q) * (.42, .30, .18)).sum(1)
        self.r = g.lognormal(-.30, .60, n).clip(.25, 2.8)
        self.nace = self.nace + .075 * np.abs(np.sin(5.3 * self.lado + 9 * self.nace)) * np.abs(self.lado) + .05 * np.abs(self.lado)      # la lengua va por delante; los bordes, detrás y a jirones
        self.v, self.sub = g.uniform(.03, .09, n), g.uniform(.2, 1.0, n)
        from base import Ctx
        self.ruido = Ctx(512, 512, 9).fbm(9, 4).astype(F32)

    def frente(self, t):
        return float(np.interp(t, self.t, self.f, left=-1, right=self.f[-1]))

    def en(self, t, escala=.5):
        """→ luz, alfa, altura, a la escala pedida"""
        W, H = int(self.W * escala), int(self.H * escala)
        L, A, B = (np.zeros((H, W), F32) for _ in range(3))
        fr = self.frente(t)
        q = np.flatnonzero(self.nace < fr)
        if not len(q):
            return L, A, B
        naci = np.interp(self.nace[q], self.f, self.t)
        e = t - naci                                                                 # edad
        s = np.minimum(self.nace[q] + self.v[q] * (1 - np.exp(-e / .7)), 1.02)
        x, y = np.interp(s, self.s, self.p[:, 0]), np.interp(s, self.s, self.p[:, 1])
        dx, dy = np.interp(np.minimum(s + .02, 1), self.s, self.p[:, 0]) - x + 1e-4, np.interp(np.minimum(s + .02, 1), self.s, self.p[:, 1]) - y
        m = np.hypot(dx * 16 / 9, dy) + 1e-6
        an = (.034 + .20 * s) * (.16 + .84 * smooth(.0, .34, fr - self.nace[q])) * self.lengua[q] * (1 + .45 * (1 - np.exp(-e / 1.6)))      # la punta es estrecha y detrás se abre, y se sigue abriendo
        gira = .012 * np.sin(2.6 * e + 6.28 * self.fase[q])
        x = x + (-dy / m * (self.lado[q] * an + gira)) * 9 / 16
        y = y + dx * 16 / 9 / m * (self.lado[q] * an + gira) * .8 - .15 * self.sub[q] ** 2 * np.maximum(1 - self.lado[q] ** 2, 0) * (1 - np.exp(-e / 1.1)) * (.4 + s) * self.lengua[q]
        r = (.006 + .022 * s) * (.55 + .45 * smooth(.0, .16, fr - self.nace[q])) * self.r[q] * (.40 + .85 * (1 - np.exp(-e / .55))) * (1 - .42 * np.minimum(np.abs(self.lado[q]), 1.2) ** 1.5)
        o = np.argsort(y + .6 * r)
        luz = c_(-.55, -.62, .56)
        _bolas(L, A, B, (x[o] * W).astype(F32), (y[o] * H).astype(F32), (r[o] * H).astype(F32), luz, self.ruido, ((.16 + .84 * smooth(1.15, .30, np.abs(self.lado[q][o]))) * (.10 + .90 * np.exp(-np.maximum(e[o] - .7, 0) / 1.15))).astype(F32))
        return L, A, B
