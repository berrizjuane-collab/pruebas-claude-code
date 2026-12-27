"""corredor.py — de 15,6 a 26,0 s. Se han ido las luces. El hueco que queda entre dos personas es una lengua de nieve y sus siluetas son las paredes
de roca: el pincel, que venía detrás de la fila, no gira. Sigue recto y hacia arriba hasta la aguja, y ahí se dice el nombre.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cv2
import numpy as np

import motor as MO
import mundo as MU
from base import F32, Ctx, lum, mix, smooth
from escenas.ladera import Ladera, filo, previa, suave
from pintor import dibuja

W, H, SS, U = MO.W, MO.H, MO.SS, MO.U
c_ = MO.c_

#        t,    por el eje, a qué altura, de lado; mira: por el eje, altura; campo, centro (x, y)
VUELO = [(15.6, 30, 42, 0, 330, 30, 58, -.075, .0),
         (17.3, 33, 44, 0, 332, 32, 58, -.075, .0),
         (19.5, 70, 132, 60, 392, 34, 47, .08, .045),
         (22.3, 92, 168, 106, 399, 30, 42, .13, .05),
         (24.6, 110, 172, 112, 399, 28, 40, .14, .05),
         (25.40, 236, 132, 78, 399, 4, 45, .10, .02)]
FIN = (26.0, 34.0)                                                                      # la embestida: a cuántos metros de la cara en sombra de la aguja se queda


class Vuelo:
    def __init__(self, eje, suelo, claves=VUELO):
        self.eje = eje
        k = np.array(claves, float)
        F = [np.r_[self.en(q[1], q[2], q[3]), self.en(q[4], q[5]), q[6:9]] for q in k]
        o = MU.Ojo(W, H, F[-1][:3], F[-1][3:6], F[-1][6], F[-1][7:9])
        d = np.array(((.76 * W - o.cx) / o.f, (o.cy - .96 * H) / o.f, 1.0)) @ o.M.T                  # la cara oscura, en el último cuadro de la aproximación
        d /= np.linalg.norm(d)
        q = np.arange(20, 420, .5)
        z = suelo.altura(o.o[0] + d[0] * q, o.o[1] + d[1] * q)
        i = np.argmax(z >= o.o[2] + d[2] * q)
        p = o.o + d * q[i]
        self.p, self.d = p, d
        F.append(np.r_[p - d * FIN[1], p + d * 2, 52, 0, 0])
        self.t = np.r_[k[:, 0], FIN[0]]
        self.f = suave(self.t, np.array(F))

    def en(self, k, h, lado=0.0):
        i = np.clip(k, 0, len(self.eje) - 1.001)
        a = int(i)
        p = self.eje[a] + (self.eje[a + 1] - self.eje[a]) * (i - a)
        q = self.eje[min(a + 14, len(self.eje) - 1)] - self.eje[max(a - 14, 0)]
        n = np.array((q[1], -q[0], 0)) / np.hypot(q[0], q[1])                         # a la derecha de quien sube
        return p + n * lado + (0, 0, h)

    def __call__(self, t):
        v = self.f(t)
        return MU.Ojo(W, H, v[:3], v[3:6], v[6], v[7:9])


def color_cielo(v, sol, a, u):
    """v: hacia dónde mira cada trazo; sol: dónde está, detrás de la aguja; a: 0 noche, 1 azul de alba; u: 1 el sol a punto de asomar por la arista"""
    e = np.clip(np.degrees(np.arctan2(v[..., 2], np.hypot(v[..., 0], v[..., 1]))) / 62.0, 0, 1)
    n = mix(c_(34, 44, 82), c_(12, 16, 36), smooth(0, .8, e)[..., None])
    b = mix(c_(92, 110, 152), c_(34, 48, 98), smooth(.05, .75, e)[..., None])
    c = n + (b - n) * a
    g = np.degrees(np.arccos(np.clip(v @ sol, -1, 1)))
    c = c + (c_(196, 178, 158) - c) * (.55 * u * np.exp(-(g / 21.0) ** 2)[..., None])
    return c + (c_(255, 230, 182) - c) * (.95 * u * np.exp(-(g / 11.5) ** 2)[..., None])


class Corredor(MO.Escena):
    nombre = 'corredor'

    def __init__(self):
        super().__init__()
        self.la = Ladera()
        self.vuelo = Vuelo(self.la.eje, self.la.s)
        o = self.vuelo(self.t0)
        h = self.la.h
        P, z = o.pon(h['Q'][:, 2].astype(np.float64))
        r = np.random.default_rng(3)
        n = len(P)
        niv = np.array((0, 0, .10, .22, .34, .44))[h['niv']]
        sube = np.clip(1 - P[:, 1] / H, -.1, 1.1)                                       # de abajo arriba: el pincel no gira, sigue
        lado = np.clip((h['corr'] - 12) / 120, 0, 1)
        self.nace = self.t0 + .02 + .98 * sube + .50 * lado + .42 * (h['roca'] > .5) + niv + .14 * r.random(n)      # primero la nieve, en el hueco; luego la roca, donde había gente
        self.nace[z < 3] = self.t0
        self.cielo(o)

    def sol(self, o):
        """el sol, tapado por la aguja"""
        d = self.la.eje[-1] + (6, -4, -16) - o.o
        return d / np.linalg.norm(d)

    def cielo(self, o):
        """se pinta alrededor de la aguja, que hasta entonces no estaba"""
        W2, H2 = 2 * W, 2700
        o2 = MU.Ojo(W2, H2, o.o, o.o + o.M[:, 2] + np.array((0, 0, .26)), 100)
        f = MO.CACHE + 'cielo_corredor.npz'
        if not os.path.exists(f):
            g = Ctx(W2, H2, 13)
            jj, ii = np.meshgrid(np.arange(W2, dtype=F32) + .5, np.arange(H2, dtype=F32) + .5)
            v = np.stack([(jj - o2.cx) / o2.f, (o2.cy - ii) / o2.f, np.ones_like(jj)], -1) @ o2.M.T
            v /= np.linalg.norm(v, axis=-1, keepdims=True)
            T = (color_cielo(v, self.sol(o), 1.0, 1.0) * (.84 + .32 * g.fbm(3.0, 4))[..., None]).astype(F32)
            np.savez(f, **MU.cielo(o2, T, [(40, 80, None), (21, 66, 4.5), (11.5, 56, 6.0)], seed=9, largo=4.4))
        d = np.load(f)
        self.sk = {k: d[k] if d[k].ndim else float(d[k]) for k in d.files}
        r = np.random.default_rng(8)
        v = self.sk['V'][self.sk['ini'].astype(np.int64)].astype(np.float64)
        self.sv = v / np.linalg.norm(v, axis=1, keepdims=True)
        n = len(v)
        de = np.clip(self.sk['c0'] - color_cielo(self.sv, self.sol(o), 1.0, 1.0), -26, 26)
        l = lum(de)[:, None]
        self.de = l * 1.15 + (de - l) * .30 + r.normal(0, 1.6, (n, 3))                      # el tono casi no cambia de un trazo a otro; el valor, sí
        # hora de cada trazo: primero junto a la silueta
        D = self.la.fondo(o)
        q = MO.centro(MU.pon_cielo(o, self.sk))
        si = cv2.distanceTransform((D <= 0).astype(np.uint8), cv2.DIST_L2, 5) * 2
        a, b = np.clip(q[:, 1] / 2, 0, D.shape[0] - 1).astype(int), np.clip(q[:, 0] / 2, 0, D.shape[1] - 1).astype(int)
        self.nk = 16.45 + .0011 * si[a, b] + .12 * (self.sk['fase'] - 1) + .14 * r.random(n)

    def amanece(self, t):
        return float(smooth(17.4, 21.4, t))

    def asoma(self, t):
        return float(smooth(19.2, 23.6, t))

    def pon_cielo(self, C, o, t, u, s):
        q = np.nonzero(self.nk <= t)[0]
        if not len(q):
            return
        r = MO.toma(MU.pon_cielo(o, self.sk), q)
        c = MO.centro(r)
        k = (c[:, 0] > -160) & (c[:, 0] < W + 160) & (c[:, 1] > -160) & (c[:, 1] < H + 160)
        r, q = MO.toma(r, k), q[k]
        c = color_cielo(self.sv[q], self.sol(o), u, s)
        c = c * (1 + self.de[q] / 90 * (.5 + .5 * u)) + self.de[q] * .30
        r['c0'] = r['c1'] = np.clip(c, 0, 252).astype(F32)
        dibuja(C, r, 0, len(r['cnt']), MO.diente(), SS, U, prog=np.clip((t - self.nk[q]) / .16, 0, 1).astype(F32))

    def lienzo(self, t):
        o = self.vuelo(t)
        D = self.la.fondo(o)
        C = self.C.copy()
        u, s = self.amanece(t), self.asoma(t)
        self.pon_cielo(C, o, t, u, s)
        self.monte(C, o, D, t, {'antes': 1 - u, 'alba': u}, canto=s)
        return C

    def monte(self, C, o, D, t, luces, bruma=None, canto=0.0):
        ya = t > self.t0 + 2.6
        if ya:
            self.la.imprime(C, o, D, luces)
        for r, i, h in self.la.trazos(o, D, luces, bruma):
            if h is self.la.h and not ya:
                q = np.nonzero(self.nace[i] <= t)[0]
                r = MO.toma(r, q)
                p = np.clip((t - self.nace[i[q]]) / .18, 0, 1)
                dibuja(C, r, 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - p) ** 1.6).astype(F32))
            elif h is self.la.h or ya:
                dibuja(C, r, 0, len(i), MO.diente(), SS, U)
        r = filo(o, D, self.sol(o), canto) if canto > 0 else None
        if r is not None:
            dibuja(C, r, 0, len(r['cnt']), MO.diente(), SS, U)

    def fuerza(self, t):
        return acabado(self.amanece(t))


def acabado(u):
    a, b = dict(tiza=(.30, .26, .20), hueco=.8, borde=.9, tono=.3), dict(tiza=(.52, .42, .34), hueco=.74, borde=.85, tono=.42)
    return {k: tuple(x + (y - x) * u for x, y in zip(a[k], b[k])) if isinstance(a[k], tuple) else a[k] + (b[k] - a[k]) * u for k in a}


if __name__ == '__main__':
    import time
    a = time.time()
    if sys.argv[1] == 'previa':
        la = Ladera()
        v = Vuelo(la.eje, la.s)
        previa(la, [v(float(t)) for t in sys.argv[2].split(',')], 'alba', f"{os.environ.get('LHOTSE_VER', MO.SALIDA)}/previa.jpg")
        print(f'{time.time() - a:.0f} s')
        sys.exit()
    e = Corredor()
    print('lista', f'{time.time() - a:.1f} s', len(e.la.h['w']), len(e.la.v['w']))
    e.empieza(MO.lee_base('corredor', (22, 24, 36)))
    tira = []
    for t in [float(x) for x in sys.argv[1].split(',')]:
        a = time.time()
        im = MO.acaba(MO.reduce2(e.lienzo(t)), **e.fuerza(t))
        import letras
        im = letras.pon(im, t)
        tira.append(cv2.resize(np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
        cv2.imwrite(f"{os.environ.get('LHOTSE_VER', MO.SALIDA)}/corredor_{t:05.2f}.jpg", np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), [1, 92])
        print(t, f'{time.time() - a:.1f} s', flush=True)
    tira += [tira[0] * 0] * (-len(tira) % 2)
    cv2.imwrite(f"{os.environ.get('LHOTSE_VER', MO.SALIDA)}/corredor_tira.jpg", np.vstack([np.hstack(tira[i:i + 2]) for i in range(0, len(tira), 2)]), [1, 90])
