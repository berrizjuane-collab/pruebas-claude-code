"""roca.py — la Banda Amarilla de cerca: una losa de mármol en capas, con sus repisas, sus grietas y la nieve que se queda en cada escalón.

La losa es interpretación: el color, la pendiente y las capas salen de lo que cuenta la web; el dibujo de cada repisa, no.
z = frente(x, y): la pared vista de frente; x hacia la derecha, y hacia arriba, z hacia quien mira. Metros.
"""
import numpy as np

from base import F32, Ctx, blur, smooth


class Losa:
    def __init__(self, x=(-3.4, 3.4), y=(-2.2, 3.6), paso=.008, pend=57.0, buza=-9.0, seed=21, saliente=1.0, nieve=.5, canto=None):
        """pend: inclinación de la pared; buza: cuánto se tumban las capas (grados, a la derecha del cuadro); canto: x(y) donde la pared se acaba y dobla hacia atrás"""
        self.x, self.y, self.paso, self.t = x, y, paso, np.tan(np.radians(pend))
        fi = paso / 2                                                              # se talla al doble de fino y luego se promedia: ningún canto hace sierra
        nx, ny = int((x[1] - x[0]) / paso) * 2, int((y[1] - y[0]) / paso) * 2
        g = Ctx(nx, ny, seed)
        r = np.random.default_rng(seed)
        X, Y = np.meshgrid(x[0] + (np.arange(nx) + .5) * fi, y[1] - (np.arange(ny) + .5) * fi)
        X, Y = X.astype(F32), Y.astype(F32)
        u = g.unit * fi                                                            # metros que mide el cuadro: para dar el ruido en metros
        no = lambda m, o=3, **k: g.fbm(u / m, o, **k) - .5
        b = Y * np.cos(np.radians(buza)) - X * np.sin(np.radians(buza)) + .16 * no(1.9) + .075 * no(.45) + .020 * no(.12)      # altura dentro del paquete de capas
        gr = np.concatenate([[0], np.cumsum(r.choice([.035, .06, .10, .17, .28, .46], 110, p=[.24, .24, .20, .15, .11, .06]) * r.uniform(.7, 1.3, 110))])
        gr = gr - gr[55]
        k = np.clip(np.searchsorted(gr, b.ravel(), 'right').reshape(b.shape) - 1, 0, len(gr) - 2)
        gk = np.diff(gr)[k]
        t = (b - gr[k]) / gk
        e = r.uniform(-.060, .075, len(gr)) * np.clip(np.diff(np.r_[gr, gr[-1] + .1]) / .12, .30, 1.4)
        la = r.uniform(.22, 1.1, len(gr))
        fa = r.random(len(gr)) * 9
        q = (X + .16 * no(.7) + .05 * no(.2)) / la[k] + fa[k]
        n_ = np.floor(q)
        h = np.sin(n_ * 12.9898 + k * 78.233) * 43758.5453
        h = h - np.floor(h)                                                        # cada bloque, a su aire
        roto = h > .80                                                             # y alguno se ha caído
        ju = np.minimum(q - n_, 1 - q + n_) * la[k]
        D = saliente * (e[k] * np.where(roto, -.5, 1.0) - .030 * roto + .062 * (h - .5) * np.clip(gk / .12, .3, 1) + .022 * (t - .5))
        D = D - .020 * np.exp(-(ju / .010) ** 2) * (h > .30)
        canto_ = np.minimum(t, 1 - t) * gk
        D = D - .010 * np.exp(-(canto_ / .007) ** 2)
        D = (.70 * blur(D.astype(F32), 2.2) + .30 * blur(D.astype(F32), 6.0))
        D = D + .085 * no(1.2, 4) + .034 * no(.30, 4) + .0110 * no(.06, 3)
        # nieve en las repisas: donde lo de arriba se mete y deja sitio; a trozos, que el viento barre
        d_ = max(2, int(.055 / fi))
        rep = blur(np.clip((D - np.roll(D, d_, 0)) / .050, 0, 1).astype(F32), 2.0 * 2)
        ni = smooth(.34, .70, rep * (.35 + 1.5 * smooth(.38, .66, no(.75, 4) + .5)) * (.55 + nieve))
        D = D + .016 * blur(ni, 5.0)
        z = -Y / self.t + D
        if canto is not None:
            c = canto(Y) + .22 * no(.7, 4) + .22 * (h - .5) * np.clip(gk / .15, .3, 1)
            e_ = np.clip(X - c, 0, None)
            z = z - 1.1 * e_ - 7.0 * e_ ** 2
        # color: mármol en tonos de ocre, crema, pardo y miel; vetas blancas
        cl = np.array([(.60, .33, .062), (.51, .265, .045), (.66, .43, .14), (.41, .205, .042), (.62, .37, .085), (.31, .18, .075), (.74, .59, .36), (.23, .145, .080)])
        C = cl[r.integers(0, len(cl), len(gr))][k].astype(F32)
        C = C * (1 + .55 * no(.34, 4)[..., None]) * (1 + .34 * (h - .5))[..., None]
        s_ = X * np.cos(.95) + Y * np.sin(.95) + .30 * no(.8, 4)                    # vetas de calcita: diagonales, finas y con cortes
        ve = np.abs(((s_ / .83 + .5 * np.sin(s_ * 2.3)) % 1.0) - .5) * .83
        C = C + (np.array((.90, .82, .68), F32) - C) * (smooth(.013, .003, ve) * smooth(.02, .14, no(.6)) * .7)[..., None]
        su = np.clip(.5 + 1.6 * no(.9, 4, sx=3.0), 0, 1)                           # chorreones pardos
        C = C * (1 - .42 * smooth(.58, .95, su))[..., None]
        C = C * (1 - .50 * np.exp(-(canto_ / .010) ** 2))[..., None]
        C = np.clip(C + (np.array((.84, .88, .95), F32) - C) * ni[..., None], .02, 1).astype(F32)
        m = lambda a: a.reshape(ny // 2, 2, nx // 2, 2, *a.shape[2:]).mean((1, 3)).astype(F32)
        self.Z, self.X, self.Y, self.D, self.C, self.nieve = m(z), m(X), m(Y), m(D), m(C), m(ni.astype(F32))

    def frente(self, x, y):
        """dónde está la pared a esa altura"""
        i, j = np.clip((self.y[1] - np.asarray(y)) / self.paso - .5, 0, self.Z.shape[0] - 1), np.clip((np.asarray(x) - self.x[0]) / self.paso - .5, 0, self.Z.shape[1] - 1)
        return self.Z[np.round(i).astype(int), np.round(j).astype(int)]

    def apoyo(self, x, y, m=.0):
        return np.array((x, y, float(self.frente(x, y)) + m))

    def malla(self, salto=1):
        X, Y, Z, C = (a[::salto, ::salto] for a in (self.X, self.Y, self.Z, self.C))
        h, w = X.shape
        V = np.stack([X, Y, Z], -1).reshape(-1, 3)
        g = np.arange(h * w).reshape(h, w)
        F = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
        return V, F, C.reshape(-1, 3)
