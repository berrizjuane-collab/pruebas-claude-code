"""esc_pulgar.py — escena 1, «con el pulgar»: seis brochazos de cal y ya es ella. La mano del que pinta los letreros la mide con el pulgar, y
después corrige el letrero: ni la más alta ni del mundo; la séptima.
"""
import os

import cv2
import numpy as np

import capas as CA
import fondos as FO
import letreros as LT
import motor as MO
import mueve as MV
from base import F32, blur, lum, mix, smooth
from mueve import SS, arranca, c, c_, frena, suave

X0, Y0 = 0, 20                                                                  # el recorte del cuadro del valle
CX, CY = 1200 - X0, 346.6 - Y0                                                  # la cumbre, en pantalla
CAL = (240, 234, 222)
#        los seis brochazos, uno por golpe: las dos crestas, las dos caras y la cresta que sigue hasta el Tukuche (en píxeles del cuadro del valle)
BRO = [([(842, 600), (960, 520), (1046, 414), (1120, 372), (1204, 348)], 74, 0, 0),
       ([(1196, 350), (1290, 392), (1386, 478), (1510, 494)], 78, 0, 2),
       ([(1186, 384), (1130, 470), (1060, 560)], 112, 0, 4),
       ([(1238, 400), (1262, 520), (1330, 640)], 118, 1, 0),
       ([(1500, 500), (1700, 462), (1890, 392), (2075, 316)], 82, 1, 2),
       ([(2070, 318), (2200, 384), (2400, 470)], 92, 1, 4)]


def camino(t):
    """la cámara: un empujón muy lento hacia la cumbre → aumento y centro, en píxeles del recorte"""
    k = suave(c(1), c(7, 2), t)
    z = 1.10 + .10 * k
    return z, 960 / z + 40 * k, 500 - 14 * k


def es_cielo(p):
    d = np.load(MO.CACHE + 'vista_valle.npz')
    k = [q for q in d.files if d[q].ndim == 2]
    D = d['D'] if 'D' in d.files else d[k[0]]
    s = D.shape[1] / 2400
    x, y = np.clip(((p[:, 0] + X0) * s).astype(int), 0, D.shape[1] - 1), np.clip(((p[:, 1] + Y0) * s).astype(int), 0, D.shape[0] - 1)
    return ~(D[y, x] > 0)


def valle():
    """el cuadro del valle y a qué hora nace cada pincelada. La escena del vaso lo recoge en ese mismo orden, para que no cambie nada al pasar"""
    v = MV.Vista('valle').recorta(X0, Y0)
    k = v.R['c0']
    cielo = es_cielo(v.c) | (k[:, 2] > k[:, 0] + 26)                            # en el filo, el pincel gordo del cielo muerde el monte: también es cielo
    r = np.random.default_rng(4)
    dx, dy = v.c[:, 0] - CX, v.c[:, 1] - CY
    f = v.R['fase'].astype(int)
    niv = np.array((0, .10, .24, .40, .55, .7))[np.clip(f - 1, 0, 5)]
    # el monte baja de la cumbre al río; el cielo se abre desde la cumbre hacia los lados
    lad = np.hypot(dx * .52, dy * 1.0) / 700.0
    a = c(0, 3) + 3.05 * lad ** .86 + niv + .16 * r.random(v.n)
    b = c(1, 1) + 1.9 * (np.hypot(dx * .62, dy * 1.1) / 800.0) ** .9 + niv + .20 * r.random(v.n)
    nace = np.minimum(np.where(cielo, b, a), c(2, 6) - .1 + .1 * r.random(v.n))
    return v, nace


class Pulgar(MO.Escena):
    nombre = 'pulgar'

    def __init__(self):
        super().__init__()
        v, nace = valle()
        f = v.R['fase'].astype(int)
        self.fondo = MO.Quieta(v.R, nace, np.where(f <= 2, .22, .13))
        G = MO.junta(*[MV.gesto(np.array(P) - (X0, Y0), w, np.array(CAL) * (1 - .05 * (i % 3)), .92, i + 1) for i, (P, w, _, _) in enumerate(BRO)])
        self.cal = MO.Quieta(G, np.array([max(c(b_, k), .0) - (.10 if i else .06) for i, (_, _, b_, k) in enumerate(BRO)]), .42)
        self.quietas = [self.cal, self.fondo]
        self.empieza(np.repeat(np.repeat(FO.lienzo(MO.W, MO.H, (34, 30, 34)), SS, 0), SS, 1))
        self.cart = MV.Cartela(1, c(2, 0), c(6, 5))
        N, P, V = LT.NEGRO, tuple(LT.PIZARRA), tuple(LT.ROJO)
        self.tab = LT.Letrero(690, 560, [('1808–1838', 'yatraone-400', 92, .5, .235, P, -9), ('la más alta', 'yatraone-400', 104, .5, .455, N, -9), ('del mundo', 'yatraone-400', 104, .5, .665, N, -9), ('la séptima', 'yatraone-400', 104, .5, .905, V, c(5, 3))],
                              [(.115, .435, .885, .395, 34, V, c(5, 0), .26), (.165, .640, .835, .600, 34, V, c(5, 0) + .30, .26)], tablones=4, seed=3, cordel=250)
        self.mano_()

    def tabla(self, C, t):
        """el letrero grande: cae con su golpe en el compás 3 y se recoge al irse"""
        a, b = c(3, 0), c(6, 4.4)                                              # se va entero antes de que empiece la escena siguiente
        if t < a - .02 or t > b + .6:
            return C
        u = max(t - a, 0)
        y = -150 - 620 * np.exp(-5.6 * u) * np.cos(7.0 * u) - 900 * arranca(b, b + .55, t, 2.3)
        return self.tab.cuelga(C, t, 470, y, self.giro(t), 0, 1.0)

    @staticmethod
    def giro(t):
        """cuánto cuelga ladeado el letrero, en grados: lo que se mece y el empujón de la brocha al tachar"""
        u = max(t - c(5, 0), 0)
        return -LT.pendulo(t, c(3, 0), 7.5, .47, .85, .22) + 1.5 * np.exp(-3 * u) * np.sin(9 * u)

    def encima(self, C, t):
        z, x, y = camino(t)
        C = MO.encuadra(C, x / MO.W, y / MO.H, z, grande=True).copy()
        self.tabla(C, t)
        self.cart.pon(C, t)
        return self.mano(C, t)

    # ------------------------------------------------------------ la mano
    def mano_(self):
        import json
        import piel as PI
        import raster as RA
        S = MO.SALIDA + 'pv_'
        self.A = [PI.carga([S + 'mide0', S + 'mide1'], [c(2, 4.2), c(2, 6.2)]),
                  PI.carga([S + n for n in ('pinta0', 'pinta1', 'pinta0', 'pinta1', 'pinta0', 'pinta1', 'pinta0', 'pinta0')], [c(4, 6), c(5, 0) + .24, c(5, 0) + .32, c(5, 0) + .54, c(5, 3), c(5, 3) + .3, c(5, 3) + .6, c(6, 5)])]
        self.p = []
        for n in ('mide0', 'pinta0'):
            d = np.load(S + n + '.npz')
            k = json.loads(str(d['cam']))
            cam = RA.CamaraB(MO.W, MO.H, k['ojo'], k['mira'], k['lente'], (0, 0))
            self.p.append((cam, cam.pon(d['punta'][None])[0, :2]))
        x = lambda *q: self.sitio_tabla(*q)
        a, b = c(5, 0), c(5, 3)
        L = self.tab.caras[0][3]                                                      # «la séptima»: la mano va donde va la pintura
        g = np.linspace(0, 1, 40)
        xx = np.clip((1.15 * g - .12) / .80, 0, 1)
        an = LT.LE.palabra('la séptima', 'yatraone-400', 104, 0.0, 4)[1]
        # la mano, a golpes de brocha: (hora, x, y)
        self.via = [(c(4, 3.6), 980, 1500), (c(4, 6), *x(.13, .52, c(4, 6))), (a - .02, *x(.105, .437, a)), (a + .235, *x(.895, .395, a + .23)), (a + .295, *x(.155, .642, a + .3)), (a + .535, *x(.845, .600, a + .53)), (b, *x(.5 - an / 2 / 690 - .01, .84, b))]
        for i, u in enumerate(xx[1:-1], 1):
            h = b + g[i] * L['d']
            if h > self.via[-1][0] + .02:
                self.via.append((h, *x(.5 + (u - .5) * an / 690, .87 + .032 * np.sin(u * 2 * np.pi * 9.5), h)))
        h = b + L['d']
        self.via += [(h + .22, *x(.80, 1.02, h)), (c(6, 1), 860, 1020), (c(6, 5), 1040, 1560)]
        self.via = np.array(self.via, float)

    def sitio_tabla(self, u, v, t):
        """un punto del letrero (de 0 a 1), en pantalla, con lo que se balancea"""
        a = np.radians(self.giro(t))
        U, V = (u - .5) * 690, 250 + v * 560
        return 470 + U * np.cos(a) - V * np.sin(a), -150 + U * np.sin(a) + V * np.cos(a)

    def mano(self, C, t):
        import raster as RA
        from scipy.interpolate import PchipInterpolator
        if c(2, 0) < t < c(3, 4):                                                       # el pincel en la cumbre, y el pulgar baja hasta donde se acaba la nieve
            z, x, y = camino(t)
            s = np.array(((CX - x) * z + 960, (CY - y) * z + 540 - 6))
            k = 1 - frena(c(2, 0), c(2, 3.4), t, 3.2) + arranca(c(3, 0), c(3, 3.6), t, 2.2)
            s = s + np.array((330, 1120)) * k + (2.2 * np.sin(5.1 * t), 1.8 * np.sin(4.3 * t + 1))
            i = 0
        elif self.via[0, 0] < t < self.via[-1, 0]:
            s = np.array([PchipInterpolator(self.via[:, 0], self.via[:, j])(t) for j in (1, 2)])
            i = 1
        else:
            return C
        cam, p = self.p[i]
        d = s - p
        cam = RA.CamaraB(MO.W, MO.H, cam.o, cam.mira, cam.lente, (-d[0] / MO.W, d[1] / MO.W))
        CA.figura(C, self.A[i], t, cam, None, mancha=.62)
        return C
