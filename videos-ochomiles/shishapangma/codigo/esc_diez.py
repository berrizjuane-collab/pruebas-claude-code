"""esc_diez.py — 21–27 s. Arriba, diez alpinistas suben despacio por el filo hasta la cima; abajo, el agua sigue enseñando los pastos."""
import os

import cv2
import numpy as np

import agua as AG
import capas as CA
import elenco as EL
import fondos as FO
import guion as GU
import lago as LA
import montes as MT
import motor as MO
from base import F32, blur, lum, mix, smooth
from capas import OR, SS, c_, da, suave

ESC, PM = .60, 180.0                                                           # las cintas se tomaron a 180 px por metro
PASO = 1.4
QUIEN = [('c64a', .40, 13), ('c64b', .38, 16), ('c64c', .41, 11), ('c64d', .39, 15)]
VEL = .395 * PM * ESC / PASO                                                   # 30,5 px por segundo
PRIMERO, HUECO = 1566.0, 126.0                                                 # el primero pisa la cima cuando acaba la escena; y cuánta cuerda hay entre dos
#        tinte de cada uno sobre su traje: que no haya dos iguales
TINTES = [(1, 1, 1), (1, 1, 1), (1.05, .98, .92), (1, 1, 1), (.86, 1.05, 1.02), (1.04, 1.02, .94), (.90, .95, 1.05), (1.02, .92, .88), (1.08, 1.0, .90), (.94, .96, 1.02)]
ORDEN = [2, 0, 3, 1, 0, 2, 1, 3, 0, 1]
FASE = [0, 19, 52, 31, 66, 8, 44, 74, 26, 58]


def devuelta(U, k=1.0):
    """el cuadro de arriba (540 filas, la última en la orilla) tal como lo da el agua"""
    return FO.devuelve(U, fondo=(16, 44, 98), hondo=.26 * k, tinte=(.80, .87, .97))


def base():
    C = np.repeat(np.repeat(FO.lienzo(1920, 1080, (14, 34, 84)), SS, 0), SS, 1).astype(F32)
    C[:OR * SS] = FO.cuadro('cresta').astype(F32)
    return C


class Diez(MO.Escena):
    nombre = 'diez'

    def __init__(self, lam=None):
        super().__init__()
        self.lam = lam or CA.Lamina()
        self.empieza(base())
        self.cin = [EL.anda(q, L, PASO) for q, L, _ in QUIEN]
        self.filo = self.nieve_encima()
        self.r = np.random.default_rng(12)

    def nieve_encima(self):
        """las pinceladas del filo que tapan las botas: la nieve les llega al tobillo"""
        R = FO.trazos('cresta')
        c = MO.centro(R)
        d = c[:, 1] - MT.cresta(c[:, 0])
        return MO.toma(R, np.nonzero((d > 1.0) & (d < 9) & (R['fase'] >= 4))[0])

    def donde(self, t):
        """x del pie de cada uno; el primero es el 0"""
        return PRIMERO - HUECO * np.arange(10) + VEL * (t - 27.0) + np.array((0, 7, -9, 12, -4, 10, -12, 5, -7, 9))

    def gente(self, t):
        """→ registros, de atrás adelante, y las caderas de donde sale la cuerda"""
        x = self.donde(t)
        o, ca = [], []
        f0 = int(round(t * 30))
        for i in range(10):
            k, ci = ORDEN[i], self.cin[ORDEN[i]]
            y = float(MT.cresta(x[i])) + 5.0
            f = (f0 + FASE[i]) % ci.n
            ti = c_(*TINTES[i])
            # cada cinta avanza por su cuenta: su pie de referencia ya está quieto en (0, 0)
            pi = [n[0] for n in ci.noms].index('piel')
            R = ci.en(f, x[i], y, ESC, tinte=lambda c, p, ti=ti, pi=pi: np.where((p == pi)[:, None], EL.tez(c, .80, (1.02, .95, .84)), np.clip(c * ti, 0, 255)).astype(F32))
            c = MO.centro(R)
            o.append(MO.toma(R, np.nonzero(c[:, 1] < MT.cresta(c[:, 0]) + 2.5)[0]))     # las suelas, dentro de la nieve
            ca.append((x[i] + 4, y - 104 + 1.5 * np.sin(2 * np.pi * (f / 42.0))))
        return o, ca

    def sombra(self, t, cuales=range(10)):
        """azul, sobre la nieve: sale de las botas y baja hacia nosotros por la ladera, con su mochila y su cabeza"""
        x = self.donde(t)
        r = np.random.default_rng(3)
        #    cada pincelada: desplazada hacia un lado y a qué altura de la sombra (0, las botas; 1, la cabeza), donde empieza y donde acaba; y su ancho
        T = np.array([(-9, .00, -3, .46, 3.0), (9, .00, 4, .46, 3.0), (-4, .34, -5, .80, 4.4), (2, .30, 1, .86, 5.0), (6, .40, 5, .76, 3.8), (-11, .46, -12, .76, 4.8), (1, .84, 1, 1.0, 4.2)], F32)
        n = len(T)
        e = np.linspace(0, 1, 5)[None]
        q = np.tile(T, (10, 1))
        k = np.repeat(np.arange(10), n)
        u = q[:, 1:2] + (q[:, 3:4] - q[:, 1:2]) * e + r.normal(0, .02, (n * 10, 1))
        P = np.zeros((n * 10, 5, 2), F32)
        P[..., 0] = x[k][:, None] + 3 + q[:, 0:1] + (q[:, 2:3] - q[:, 0:1]) * e + r.normal(0, 1.2, (n * 10, 1)) - 58 * u
        y = MT.cresta(P[..., 0])
        P[..., 1] = y + 2.5 + np.clip(.50 * (OR - y), 2, 34) * u + r.normal(0, .8, (n * 10, 1))
        R = MO.registro(P, q[:, 4] * r.uniform(.85, 1.15, n * 10), c_(118, 136, 190) * r.uniform(.92, 1.08, (n * 10, 1)), seco=.40, seed=4)
        return R if len(cuales) == 10 else MO.toma(R, np.nonzero(np.isin(k, cuales))[0])

    def soga(self, a, b, i):
        """la cuerda de cadera a cadera: su sombra y el cabo"""
        s = np.linspace(0, 1, 17)
        P = np.stack([a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s + 4 * (15 + 4 * np.sin(i * 2.1)) * s * (1 - s)], 1).astype(F32)
        k = np.stack([P[j:j + 5] for j in range(0, 13, 3)])
        return [MO.registro(k + (0, .8), 2.5, (70, 62, 78), seco=.15, seed=i), MO.registro(k - (0, .4), 1.7, (214, 178, 124), seco=.22, seed=i + 20)]

    def piezas(self, t):
        """todo lo que anda por la cresta, en el orden en que se pinta"""
        o, ca = self.gente(t)
        L = []
        for i in range(9, -1, -1):
            if i < 9:
                L += self.soga(ca[i + 1], ca[i], i)
            L.append(o[i])
        return L + [self.filo, self.sombra(t)]

    def pon_gente(self, C, t):
        for R in self.piezas(t):
            da(C, R)
        return C

    def reflejo(self):
        """la cresta, vista en el agua antes de que nadie la pise"""
        if not hasattr(self, 're'):
            self.re = devuelta(CA.reducido(self.C))
        return self.re

    # -------------------------------------------------------------- lo que guarda el agua
    def pasto(self):
        """la orilla de antes, tal como se quedó → lo que refleja y los trazos de su gente"""
        if not hasattr(self, 'pa'):
            f = MO.CACHE + 'orilla_19.npz'
            if not os.path.exists(f):
                import esc_lago
                esc_lago.recuerda(f)
            d = np.load(f)
            self.pa = devuelta(d['U'].astype(F32))
            self.pg = {k[2:]: d[k] for k in d.files if k.startswith('g_')}
        return self.pa, self.pg

    def lago(self):
        if not hasattr(self, 'la'):
            self.la = CA.Lamina('agua_pasto', self.pasto()[0])
        return self.la

    def agua(self, C, t, gente=True):
        A, G = self.pasto()
        la = self.lago()
        la.pinta(C, la.colores(t, A, .85))
        if gente:
            da(C, EL.al_agua(G, t, viento=.8))
        return C

    def arriba(self, C, t):
        return self.pon_gente(C, t)

    def encima(self, C, t):
        C = self.arriba(C, t)
        D = C[:OR * SS].copy()
        C = self.agua(C, t)
        CA.tapa_borde(C, D)
        return CA.orilla(C, t=t)
