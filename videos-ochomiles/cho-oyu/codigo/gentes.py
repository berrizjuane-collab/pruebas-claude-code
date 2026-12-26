"""gentes.py — las figuras ya pintadas, listas para entrar en cualquier escena: se leen del estudio (cache/*.exr), se pasan a carriles una vez y se guardan"""
import os

import cv2
import numpy as np

import gente as GE
import rio
from taller import *


def figura(nombre, seed=5, esc=1.0, expo=1.0, sat=1.10, detalle=1.0, sombra=(20, 40, 44), **k):
    """→ dict: r (carriles), pieza de cada carril, caja (x0, y0, x1, y1) y centro de los pies"""
    def hace():
        T, m, I, Z = GE.lee(CA + nombre + '.exr', expo=expo, sat=sat, sombra=sombra)
        if esc != 1:
            h, w = int(m.shape[0] * esc), int(m.shape[1] * esc)
            T = cv2.resize(T, (w, h), interpolation=cv2.INTER_AREA)
            I = cv2.resize(I, (w, h), interpolation=cv2.INTER_NEAREST)
            m = cv2.resize(m.astype(F32), (w, h), interpolation=cv2.INTER_AREA) > .5
        d = diente()
        while d.shape[0] < m.shape[0] or d.shape[1] < m.shape[1]:
            d = np.vstack([np.hstack([d, d[:, ::-1]]), np.hstack([d, d[:, ::-1]])[::-1]])
        r, _ = GE.carriles(T, m, I, np.ascontiguousarray(d[:m.shape[0], :m.shape[1]]), seed=seed, esc=detalle, **k)
        me = r.medio()
        ys, xs = np.nonzero(m)
        pi = I[np.clip(me[:, 1], 0, m.shape[0] - 1).astype(int), np.clip(me[:, 0], 0, m.shape[1] - 1).astype(int)]
        ab = ys > ys.max() - .04 * (ys.max() - ys.min())
        return dict(r=r, I=pi, caja=(xs.min(), ys.min(), xs.max(), ys.max()), pie=(float(xs[ab].mean()), float(ys.max())), forma=m.shape)
    return una_vez(f'g_{nombre}_{int(esc * 100)}', hace)


class Andante:
    """gente que anda: los dibujos de un ciclo de dos pasos, cada uno con sus trazos. 'anda': deprisa, contra el viento y con carga; 'baja': despacio y con la
    cabeza baja. Son los de personas/anda.py; con otros colores, cualquiera de los que cruzaron"""
    DIBUJOS, ZANCADA = dict(anda=15, baja=20), dict(anda=1.40, baja=1.12)
    PX_M = 536.0                                             # px por metro en el estudio
    LADO = .927                                              # andan un poco hacia nosotros: lo que se ve de cada metro

    def __init__(self, esc=1.0, serie='anda'):
        self.N, self.esc, self.serie = self.DIBUJOS[serie], esc, serie
        self.F = [figura(f'{serie}_{k:02d}', seed=30 + k, esc=esc) for k in range(self.N)]
        self.pie = float(np.median([f['pie'][1] for f in self.F]))         # el suelo, el mismo para todos: el cuerpo sube y baja él solo

    def cual(self, t, ciclo=1.0, desf=0.0):
        """qué dibujo toca"""
        return int(((t / ciclo + desf) % 1.0) * self.N + 1e-4) % self.N

    def va(self, e, ciclo):
        """px por segundo para que el pie que pisa no patine"""
        return self.ZANCADA[self.serie] * self.LADO * self.PX_M * self.esc * e / ciclo

    def pon(self, C, t, X, Y, e, espejo=1, tono=None, ciclo=1.0, desf=0.0, quien=None, pinta=None, tapa=None):
        """(X, Y): dónde pisa; e: escala; espejo −1: anda hacia la derecha"""
        f = self.F[self.cual(t, ciclo, desf)]
        r = f['r']
        P = np.stack([X + espejo * e * (r.P[:, 0] - self.x0()), Y + e * (r.P[:, 1] - self.pie)], 1).astype(F32)
        q = None if pinta is None else (np.arange(len(r)) / len(r) < pinta)

        def tp(d, rr):
            if tono is not None:
                pi = f['I'][self._q][d['quien']] if self._q is not None else f['I'][d['quien']]
                d = dict(d)
                d['c0'], d['c1'] = tono(d['c0'], pi), tono(d['c1'], pi)
            return d if tapa is None else tapa(d, rr)
        v = (r.nace < t) & a_la_vista(r, P, np.full(len(r), e, F32))
        if q is not None:
            v &= q
        if not v.any():
            return C
        i = np.nonzero(v)[0]
        self._q = i
        r2 = r.toma(i)
        d = rio.tren(r2, t, lambda x: .25 * viento(x), P[np.repeat(v, r.cnt)], np.full(len(i), e, F32), 900.0)
        return pon(C, tp(d, r2))

    def x0(self):
        c = [.5 * (f['caja'][0] + f['caja'][2]) for f in self.F]
        return float(np.mean(c))


def tinte(piezas):
    """piezas: {índice: (color oscuro, color claro)} → función que cambia la ropa y deja la luz"""
    def f(c, I):
        o = c.copy()
        l = np.clip(lum(c) / 190.0, 0, 1.15)[:, None]
        for k, (a, b) in piezas.items():
            q = I == k
            o[q] = (np.array(a, F32) + (np.array(b, F32) - np.array(a, F32)) * l[q])
        return o
    return f
