"""ala.py — el parapente: una vela de cajones que se llena del centro a las puntas, sus cordinos y quien va colgado. Todo son pinceladas sobre la tela."""
import os

import cv2
import numpy as np

import guion as GU
import motor as MO
from base import F32, blur, lum, mix, ramp, smooth
from motor import CACHE, H, SALIDA, SS, U, W, c_

T0 = 50.40                                                 # empieza a llenarse
CAJONES = 46
LIN = 6.6                                                  # metros de los hombros a la vela
ENV = 9.6                                                  # envergadura (en planta, ya curvada)


class Ala:
    def __init__(self, seed=5):
        r = np.random.default_rng(seed)
        o = []
        for nv, (n, w, L) in enumerate(((900, .36, 1.0), (2600, .17, .8), (5200, .085, .55), (5200, .045, .40)), 1):
            u = r.uniform(-1, 1, n)
            v = r.uniform(0, 1, n)
            a_lo_largo = r.random(n) < (.35 if nv < 3 else .12)                    # casi todos siguen el cajón; algunos cruzan la vela
            t = np.linspace(-.5, .5, 5)
            l = L * r.uniform(.6, 1.3, n)
            du = np.where(a_lo_largo, l / ENV * 1.3, 0)[:, None] * t
            dv = np.where(a_lo_largo, 0, l / 2.7)[:, None] * t
            cu = u if nv < 3 else (np.floor(u * CAJONES / 2) + r.uniform(.12, .88, n)) / CAJONES * 2
            o.append(dict(u=np.clip(cu[:, None] + du, -1, 1), v=np.clip(v[:, None] + dv, 0, 1), w=np.full(n, w) * r.uniform(.8, 1.2, n), niv=np.full(n, nv, np.uint8), r=r.random(n), sem=r.integers(0, 2 ** 31, n).astype(np.uint32)))
        self.T = {k: np.concatenate([q[k] for q in o]) for k in o[0]}
        f = CACHE + 'piloto.npz'
        self.pil = dict(np.load(f)) if os.path.exists(f) else None

    # ---- la forma. u: de punta a punta (-1..1); v: del borde de ataque (0) al de fuga (1)
    @staticmethod
    def forma(u, v, llena):
        """vista desde atrás y un poco por debajo. → x (derecha), y (arriba), z (hacia delante, lejos de nosotros), en metros desde los hombros"""
        k = np.clip(llena * 1.35 - .35 * np.abs(u), 0, 1)                         # se llena del centro a las puntas
        s = np.sin(u * 1.12) / np.sin(1.12)
        x = s * ENV / 2 * (.16 + .84 * llena)
        y = LIN * (.30 + .70 * smooth(0, .55, llena)) - 2.55 * (1 - np.cos(u * 1.12)) * (.3 + .7 * llena) - .9 * np.abs(u) ** 3
        cu = 2.75 * (1 - .62 * np.abs(u) ** 2.6)                                  # cuerda
        z = (.42 - v) * cu
        caj = np.abs(np.sin(np.pi * u * CAJONES / 2))                              # cada cajón, un poco hinchado
        per = np.sin(np.pi * np.clip(v, 0, 1) ** .55)
        y = y + (.16 * caj ** .6 + .30) * per * k - .52 * v * (1 - k * .6) - .42 * (v - .35)
        arr = (1 - k) * .55                                                        # lo que aún no tiene aire cuelga y se arruga
        x = x + arr * .35 * np.sin(17 * u + 5 * v)
        y = y + arr * (.8 * np.sin(11 * u + 9 * v) - .9 * np.abs(u))
        return x, y, z

    @staticmethod
    def donde(t):
        """dónde está quien vuela, en el cuadro, y a qué escala (píxeles por metro)"""
        q = np.clip((t - 50.80) / (53.2 - 50.80), 0, 1.2)
        e = smooth(-.15, 1.15, q)
        x = 1395 - 330 * e - 34 * np.sin(q * 2.2)
        y = 772 - 120 * smooth(-.2, .5, q) + 96 * e
        p = 150 - 62 * e
        return x, y, p, -5.0 * np.sin(q * 3.0 + .3)                                # y un balanceo

    def pon(self, X, Y, Z, t):
        x, y, p, g = self.donde(t)
        inc = np.radians(17)                                                       # la vemos desde atrás y algo desde abajo
        Yc, Zc = Y * np.cos(inc) + Z * np.sin(inc) * .9, Z * np.cos(inc) - Y * np.sin(inc)
        k = p * 14 / (14 + Zc)
        a = np.radians(g)
        return np.stack([x + (X * np.cos(a) - Yc * np.sin(a)) * k, y - (Yc * np.cos(a) + X * np.sin(a)) * k], -1).astype(F32), k

    def pinta(self, C, t):
        if t < T0:
            return C
        llena = float(smooth(T0, T0 + 1.05, t))
        T = self.T
        nace = T0 + .02 + .75 * np.abs(T['u'][:, 2]) ** .8 + np.array([0, 0, .05, .11, .16])[T['niv']] + .10 * T['r']
        i = np.nonzero(nace < t)[0]
        x, y, z = self.forma(T['u'][i], T['v'][i], llena)
        P, k = self.pon(x, y, z, t)
        # color: tela clara con el sol detrás; cada cajón tiene su sombra
        u, v = T['u'][i, 2], T['v'][i, 2]
        f = (u * CAJONES / 2) % 1.0
        som = smooth(.50, .98, f) * .75 + .35 * smooth(.16, .0, f)
        q = .92 - .42 * som - .20 * smooth(.15, .0, v) - .20 * smooth(.75, 1.0, v) - .16 * np.abs(u) + .10 * (T['r'][i] - .5) - .30 * (1 - llena)
        c = ramp([(0, (74, 96, 140)), (.35, (130, 156, 190)), (.62, (206, 218, 228)), (.85, (250, 247, 236)), (1.1, (255, 253, 246))], q)
        ro = smooth(.60, .64, np.abs(u)) * smooth(.90, .86, np.abs(u))                 # dos franjas de color hacia las puntas
        c = mix(c, c * c_(1.0, .74, .30) + c_(8, 0, 0), ro[:, None])
        n = len(i)
        w = T['w'][i] * k[:, 2]
        reg = dict(P=P.reshape(-1, 2), ini=np.arange(n, dtype=np.int64) * 5, cnt=np.full(n, 5, np.int32), w0=w.astype(F32), w1=w.astype(F32), c0=c.astype(F32), c1=c.astype(F32), tipo=np.zeros(n, np.uint8), fase=T['niv'][i],
                   sem=T['sem'][i], seco=np.array([0, .45, .36, .28, .2], F32)[T['niv'][i]], masc=np.zeros(n, np.int8))
        # cordinos, primero: van por detrás de quien vuela y por delante del paisaje
        if llena > .25:
            us = np.linspace(-.94, .94, 26)
            a, b = [], []
            for fila, vv in ((0, .10), (1, .45), (2, .85)):
                X, Y, Z = self.forma(us, np.full(26, vv), llena)
                sg = np.where(us < 0, -1, 1)
                hx, hy, hz = .23 * sg, np.full(26, .30), np.full(26, .02)
                m = np.stack([X * .55 + hx * .45, Y * .55 + hy * .45, Z * .55 + hz * .45])
                q = np.round((np.abs(us) - .1) / .22) * .22 + .1                        # los cordinos se van juntando
                X2, Y2, Z2 = self.forma(np.clip(q, .05, .9) * sg, np.full(26, vv), llena)
                m = np.stack([X2 * .5 + hx * .5, Y2 * .5 + hy * .5, Z2 * .5 + hz * .5])
                a.append(np.stack([np.stack([X, Y, Z]), (np.stack([X, Y, Z]) + m) / 2, m], 1)); b.append(np.stack([m, (m + np.stack([hx, hy, hz])) / 2, np.stack([hx, hy, hz])], 1))
            L = np.concatenate(a + b, -1)                                              # (3, 3, n)
            Q, _ = self.pon(L[0].T, L[1].T, L[2].T, t)
            ln = MO.registro(Q, max(1.0, 1.5 * self.donde(t)[2] / 120), c_(52, 62, 88), seco=.18, seed=6)
            MO.dibuja(C, ln, 0, len(ln['cnt']), MO.diente(), SS, U)
        self.colgado(C, t)
        o = np.lexsort((np.arange(n), reg['fase']))
        reg = MO.toma(reg, o)
        MO.dibuja(C, reg, 0, n, MO.diente(), SS, U)
        return C

    def colgado(self, C, t):
        """quien vuela: un estudio aparte (personas/piloto.py), en pinceladas"""
        if self.pil is None:
            return
        z = self.pil
        x, y, p, g = self.donde(t)
        a = np.radians(g * 1.5)
        k = p / float(z['ppm'])
        Q = (z['P'] - z['hombros']) * k
        Q = np.stack([Q[:, 0] * np.cos(a) + Q[:, 1] * np.sin(a), -Q[:, 0] * np.sin(a) + Q[:, 1] * np.cos(a)], -1) + (x, y - .10 * p)
        reg = {c: z[c] for c in MO.CAMPOS}
        reg.update(P=Q.astype(F32), w0=(z['w0'] * k).astype(F32), w1=(z['w1'] * k).astype(F32))
        MO.dibuja(C, reg, 0, len(reg['cnt']), MO.diente(), SS, U)
