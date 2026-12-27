"""esc_mar.py — escena 7, «desde el mar» (compases 42–48). La última medida, y la que las pone en duda a todas.

La noche de enero, con el monte dentro, se enrolla sobre sí misma y cae, hecha caracol, en la mano del anfitrión: un shaligram, un amonites negro del río.
¿Sobre qué mar? La escarcha se mece como algas: este valle fue fondo de mar. El puño se cierra, empuja hacia arriba, y el fondo del mar se levanta y es ella.
Amanece. El letrero del principio baja otra vez, por detrás: gracias por subir.
"""
import json
import os

import cv2
import numpy as np

import capas as CA
import fondos as FO
import guion as GU
import ilustra as IL
import letreros as LT
import migra as MG
import motor as MO
import mueve as MV
import piel as PI
import raster as RA
from base import F32, lum, mix, smooth
from capas import da
from esc_sombra import ANCHA, BR, CORRE, NOCHE, O7, R1, Cristal, Sombra
from mueve import arranca, frena, suave
from pinta_helada import registro

SS, U, W, H = MO.SS, MO.U, MO.W, MO.H
c = GU.c
c_ = lambda *a: np.array(a, F32)
T0, T1 = c(42), GU.TOTAL
CAE = T0 + .86                                                                        # la noche ya es piedra
MAR0, MAR1 = c(43, 4.2), c(45, 5)                                                     # la escarcha es mar
CIERRA = c(45, 0)
SUBE = c(45, 3.4)                                                                     # el puño empuja
HECHA = c(46, 3.6)                                                                     # ya está donde está
SOL = c(48, 1)                                                                        # el sol toca la cumbre con el último acorde
LETRERO = c(46, 4)
GIRA0, GIRA1, VUELVE0, VUELVE1 = c(47, 4), c(48, 0), c(48, 2.6), c(48, 5)
MED = .75 * (R1 + BR) * np.array((ANCHA, 1.0))                                         # lo que mide el hueco cuando el hielo ya ha vuelto un poco
EN = (60.0, -46.0)                                                                    # cuánto se corre la mano del retrato
FY = 1135.0                                                                           # por dónde sube el puño


def completa():
    """el puño no enseña la piedra, pero la lleva dentro: así las cuatro posturas tienen las mismas piezas"""
    S = MO.SALIDA + 'pv_'
    a, b, d = np.load(S + 'cierra2.npz'), np.load(S + 'puno.npz'), dict(np.load(S + 'puno_t.npz'))
    na, nb = json.loads(str(a['noms'])), json.loads(str(b['noms']))
    va = np.cumsum([0] + [q[2] for q in na])
    vb = {q[0]: b['V'][k:k + q[2]] for q, k in zip(nb, np.cumsum([0] + [q[2] for q in nb]))}
    ce = vb['mano'].mean(0)
    V, m = [], np.zeros(len(b['F']), np.int64)
    for i, q in enumerate(na):
        X = a['V'][va[i]:va[i + 1]]
        V.append(vb[q[0]] if q[0] in vb else (X - X.mean(0)) * .25 + ce)
    ib = [q[0] for q in nb]
    for i, q in enumerate(na):
        if q[0] in ib:
            m[b['I'] == ib.index(q[0])] = np.nonzero(a['I'] == i)[0]
    d['tri'] = m[d['tri']].astype(d['tri'].dtype)
    np.savez(S + 'puno2_t.npz', **d)
    np.savez(S + 'puno2.npz', V=np.concatenate(V), F=a['F'], I=a['I'], noms=a['noms'], cam=b['cam'])


class Giro(PI.Actor):
    """al cerrar el puño, el antebrazo gira media vuelta. Si cada punto fuera en línea recta la mano se aplastaría: aquí gira la muñeca de verdad, el codo casi nada y la manga se retuerce entre los dos"""
    TRAMO = 3                                                                         # de la tercera postura (casi cerrada) al puño

    def prepara(self):
        A, B = self.V[self.TRAMO].astype(np.float64), self.V[self.TRAMO + 2].astype(np.float64)
        nom = [q[0] for q in self.noms]
        v = np.cumsum([0] + [q[2] for q in self.noms])
        de = lambda n: slice(v[nom.index(n)], v[nom.index(n) + 1])
        a, b = A[de('mano')], B[de('mano')]
        U_, _, Vt = np.linalg.svd((a - a.mean(0)).T @ (b - b.mean(0)))
        R = Vt.T @ np.diag((1, 1, np.sign(np.linalg.det(Vt.T @ U_.T)))) @ U_.T                    # el giro que mejor lleva una mano a la otra
        w = np.array((R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]))
        g = np.arctan2(np.linalg.norm(w), np.trace(R) - 1)
        if np.linalg.norm(w) < 1e-6 * 1 or g > np.pi - .02:                                    # casi media vuelta: el eje sale de R + 1
            m = R + np.eye(3)
            k = m[:, np.argmax(np.linalg.norm(m, axis=0))]
        else:
            k = w
        k = k / np.linalg.norm(k)
        self.pa, self.pb = A[de('puno')].mean(0), B[de('puno')].mean(0)                       # la muñeca
        d = a.mean(0) - self.pa
        if g * (k @ d) > 0:                                                                     # el pulgar pasa por arriba: así gira una mano derecha
            g -= 2 * np.pi
        e = A[de('camisa')].mean(0) - self.pa
        e = e / np.linalg.norm(e)
        s = 1 - np.clip(((A - self.pa) @ e) / .235, 0, 1)
        self.k, self.ang = k, g * (s * s * (3 - 2 * s))
        self.res = self.gira(B - self.pb, -self.ang) - (A - self.pa)
        print('muñeca: gira', round(np.degrees(g)), 'grados', flush=True)

    def gira(self, X, a):
        k = self.k
        c1, s1 = np.cos(a)[:, None], np.sin(a)[:, None]
        return X * c1 + np.cross(k, X) * s1 + (X @ k)[:, None] * k * (1 - c1)

    def malla(self, t):
        T, V = self.t, self.V
        n = self.TRAMO
        if t <= T[n - 1] or t >= T[n + 2]:
            return super().malla(t)
        if t < T[n]:
            u = float((t - T[n - 1]) / (T[n] - T[n - 1]))
            return n - 1, u, V[n - 1] + (V[n] - V[n - 1]) * F32(u * u * (3 - 2 * u))
        if not hasattr(self, 'res'):
            self.prepara()
        u = float((t - T[n]) / (T[n + 2] - T[n]))
        h = u * u * (3 - 2 * u)
        return n + (u >= .5), 2 * u - (u >= .5), (self.gira(self.V[n] - self.pa + self.res * h, self.ang * h) + self.pa + (self.pb - self.pa) * h).astype(F32)


class Mar(MO.Escena):
    nombre = 'mar'

    def __init__(self):
        super().__init__()
        self.x = Cristal()
        self.car = MV.Cartela(7, c(42, 2), c(45, 1))
        self.mano_()
        self.noche_()
        self._a = None
        N, P, V = LT.NEGRO, tuple(LT.PIZARRA), tuple(LT.ROJO)
        self.tab = LT.Letrero(690, 560, [('gracias', 'yatraone-400', 142, .5, .455, V, -9), ('por subir', 'yatraone-400', 110, .5, .735, N, -9)],
                              dorso=[('1808–1838', 'yatraone-400', 92, .5, .235, P, -9), ('la más alta', 'yatraone-400', 104, .5, .455, N, -9), ('del mundo', 'yatraone-400', 104, .5, .665, N, -9), ('la séptima', 'yatraone-400', 104, .5, .87, V, -9)],
                              dorso_t=[(.115, .435, .885, .395, 34, V, -9, .26), (.165, .640, .835, .600, 34, V, -9, .26)], tablones=4, seed=3, cordel=250)

    # ------------------------------------------------------------ la mano y la piedra
    def mano_(self):
        S = MO.SALIDA + 'pv_'
        if not os.path.exists(S + 'puno2.npz') or os.path.getmtime(S + 'puno2.npz') < max(os.path.getmtime(S + n) for n in ('puno_t.npz', 'cierra2.npz')):
            completa()
        q = [('palma', T0 - .1), ('palma', CIERRA), ('cierra1', c(45, 1.5)), ('cierra2', c(45, 2.3)), ('gira', c(45, 3.1)), ('puno2', c(45, 3.9)), ('puno2', T1)]
        self.A = PI.carga([S + n for n, _ in q], [t for _, t in q])
        self.A.__class__ = Giro
        k = json.loads(str(np.load(S + 'palma.npz')['cam']))
        self.k = k
        cam = RA.CamaraB(W, H, k['ojo'], k['mira'], k['lente'], (0, 0))
        n = [q[0] for q in self.A.noms]
        v = np.cumsum([0] + [q[2] for q in self.A.noms])
        P = cam.pon(self.A.V[0][v[n.index('piedra')]:v[n.index('piedra') + 1]])[:, :2]
        self.S0, self.sm = .5 * (P.min(0) + P.max(0)), .5 * (P.max(0) - P.min(0))                    # la piedra en el retrato: centro y medio tamaño
        P = cam.pon(self.A.V[4][v[n.index('mano')]:v[n.index('mano') + 1]])[:, :2]
        self.pu = P.min(0), P.max(0)

    def donde(self, t):
        """dónde está la piedra en pantalla, y cuánto aumenta la mano"""
        e = float(frena(T0 + .02, T0 + .70, t, 2.6))
        s = self.S0 + EN + np.array((50.0, 640.0)) * (1 - e)
        g = float(suave(c(43, 4.4), c(43, 6), t)) * (1 - float(suave(c(44, 6), CIERRA + .1, t)))                # «¿qué mar?»: la acerca
        s = s + np.array((-26.0, -62.0)) * g + (5 * np.sin(1.7 * t), 4 * np.sin(2.3 * t + 1))
        k = 1 + .15 * g
        f = max(t - SUBE, 0)
        s = s + np.array((FY - self.S0[0] - EN[0], 0)) * float(suave(CIERRA, SUBE, t)) - np.array((0, 330.0)) * float(arranca(SUBE - .12, SUBE + .62, t, 1.7))
        return s, k

    def camara(self, t):
        s, k = self.donde(t)
        q = self.k
        cx, cy = s[0] - (self.S0[0] - W / 2) * k, s[1] - (self.S0[1] - H / 2) * k
        return RA.CamaraB(W, H, q['ojo'], q['mira'], q['lente'] * k, ((W / 2 - cx) / W, (cy - H / 2) / W))

    def mano(self, C, t, hora=None):
        noms = [q[0] for q in self.A.noms]
        pie = [i for i, n in enumerate(noms) if n in ('amonita', 'piedra')]

        def ho(reg):
            p = np.isin(reg['pieza'], pie) if 'pieza' in reg else np.zeros(len(reg['cnt']), bool)
            return np.where(p, T0 + .50 + .34 * CA.suerte(reg), -9)
        CA.figura(C, self.A, t, self.camara(t), mancha=.60, hora=ho if t < CAE + .15 else hora, tinte=lambda reg: np.clip(reg['c0'] * self.aire(t), 0, 255))

    @staticmethod
    def aire(t):
        s = float(suave(MAR0, c(44, 5), t)) * (1 - float(suave(MAR1, c(46, 0), t)))
        return c_(.86, .84, .88) * (1 - s) + c_(.72, .88, .90) * s

    # ------------------------------------------------------------ la noche se enrolla
    def noche_(self):
        x = self.x
        self.q6 = (x.nace < T0) & ~((x.pasa < T0) & (x.vuelve > T0))                        # la escarcha con la que acaba la escena anterior
        M = np.zeros((H, W), np.uint8)
        for P, w in zip(np.round(x.d['P'][self.q6 & x.enc] * 8).astype(np.int32), x.d['w'][self.q6 & x.enc]):
            cv2.polylines(M, [P], False, 1, max(1, int(round(.85 * w))), cv2.LINE_8, 3)
        hue = cv2.dilate(cv2.morphologyEx(1 - M, cv2.MORPH_OPEN, np.ones((11, 11), np.uint8)), np.ones((9, 9), np.uint8)) > 0
        def asoma(R, dx=0):
            """de cada pincelada, el tramo que se ve por el hueco → cinco puntos, y cuáles se ven"""
            P = MG.estira(R, 11)
            P[..., 0] += dx
            v = hue[np.clip(P[..., 1].astype(int), 0, H - 1), np.clip(P[..., 0].astype(int), 0, W - 1)]
            i0, i1 = v.argmax(1), 10 - v[:, ::-1].argmax(1)
            u = i0[:, None] + (i1 - i0)[:, None] * np.linspace(0, 1, 5)[None]
            k = np.clip(u.astype(int), 0, 9)
            f = (u - k)[..., None]
            n = np.arange(len(P))[:, None]
            return (P[n, k] * (1 - f) + P[n, k + 1] * f).astype(F32), v.sum(1) >= 3
        R = FO.trazos('enero')
        P, q = asoma(R, CORRE)                                                              # solo lo que se ve por el hueco
        q &= np.hypot(*((P.mean(1) - O7) / MED).T) < 1.12
        so = Sombra.__new__(Sombra)                                                        # el penacho y las dos luces, donde los deja enero
        so.enero_()
        L = []
        so.penacho(L, T0)
        self.luz = [(np.array(p) - O7) / MED for p in so.sitio_luz(T0)]
        del so
        Q, v6 = asoma(L[0])
        w, co = R['w0'][q], R['c0'][q]
        e = self.x.re                                                                       # y con ella, la raya de hielo de la espiral, que será el surco
        v = (e['h'] < T0) & (e['fin'] > T0) & (np.hypot(*((e['P'].mean(1) - O7) / MED).T) < 1.36)
        ro = np.hypot(*((e['P'].mean(1) - O7) / (ANCHA, 1)).T) / (R1 + BR)
        v &= c(41, .5) + 5.6 * np.maximum(1 - ro, 0) + .25 > T0
        P2 = MG.estira(registro(e, v), 5)
        G = L[0]
        self.N = dict(P=np.concatenate([P[q], Q[v6], P2]), w=np.r_[w, G['w0'][v6], e['w'][v]], c=np.r_[co, G['c0'][v6], e['c'][v] * NOCHE * 1.25].astype(F32),
                      sem=np.r_[R['sem'][q], G['sem'][v6], e['sem'][v]].astype(np.uint32), seco=np.r_[R['seco'][q], np.broadcast_to(np.asarray(G['seco'], F32), (len(v6),))[v6], e['seco'][v]].astype(F32))
        d = (self.N['P'] - O7) / MED
        self.N['r'], self.N['a'] = np.hypot(d[..., 0], d[..., 1]), np.arctan2(d[..., 1], d[..., 0])

    def disco(self, t):
        """el hueco, que encoge, baja y se tumba → centro y semiejes"""
        u = float(np.clip((t - T0) / (CAE - T0), 0, 1))
        e = u ** 1.6 * (2.6 - 1.6 * u)
        s, k = self.donde(t)
        fin = self.sm * k * .97
        return O7 + (s - O7) * e, MED * (1 - e) + fin * e, u

    def remolino(self, C, t):
        ce, ax, u = self.disco(t)
        if u >= 1:
            return
        n = self.N
        gi = -2 * np.pi * 1.25 * u ** 1.5 * (1.30 - .9 * n['r'].clip(0, 1))
        a = n['a'] + gi
        P = ce + np.stack([n['r'] * np.cos(a) * ax[0], n['r'] * np.sin(a) * ax[1]], -1)
        l = lum(n['c'])[:, None]
        pie = c_(24, 27, 36) + (l / 255) ** 1.2 * c_(92, 100, 124)
        co = n['c'] + (pie - n['c']) * float(smooth(.30, .92, u))
        k = float(np.sqrt(ax[0] * ax[1] / (MED[0] * MED[1])))
        m = len(co)
        luz = [ce + np.array((np.hypot(*l) * np.cos(np.arctan2(l[1], l[0]) - 2 * np.pi * 1.25 * u ** 1.5 * (1.30 - .9 * min(np.hypot(*l), 1))) * ax[0],
                              np.hypot(*l) * np.sin(np.arctan2(l[1], l[0]) - 2 * np.pi * 1.25 * u ** 1.5 * (1.30 - .9 * min(np.hypot(*l), 1))) * ax[1])) for l in self.luz]
        MG.pinta(C, MG.junta(P, dict(tipo=np.zeros(m, np.uint8), fase=np.ones(m, np.uint8), sem=n['sem'], seco=n['seco'], masc=np.zeros(m, np.int8)), np.maximum(n['w'] * k * 1.18, 1.3), co))
        for i, p in enumerate(luz):                                                         # las dos luces se van con la noche
            f = 1 - float(smooth(.12, .55, u))
            if f > .02:
                IL.luces(C, *p, 4 + i, (2.0 + .25 * np.sin(7 * t + 2 * i)) * f, .42)

    # ------------------------------------------------------------ la escarcha, y el mar
    def ola(self, P, t):
        """el vaivén de las algas"""
        A = 25.0 * float(suave(MAR0, c(44, 3), t)) * (1 - float(suave(MAR1, c(46, 0), t)))
        if A < .2:
            return P
        x, y = P[..., 0], P[..., 1]
        q = A * (.45 + .9 * np.clip((1080 - y) / 1080, 0, 1))
        return np.stack([x + q * np.sin(2 * np.pi * (y / 760 + t / 2.6) + 1.6 * np.sin(x / 390)), y + .34 * q * np.sin(2 * np.pi * (x / 610 - t / 3.3))], -1).astype(F32)

    def tinte(self, P, t):
        """de la noche al alba, y por en medio, el agua"""
        x, y = P[:, 0], P[:, 1]
        no = NOCHE + (c_(.62, .60, .74) - NOCHE) * float(suave(T0, c(43, 3), t))
        s = float(suave(MAR0, c(44, 5), t)) * (1 - float(suave(MAR1, c(46, 0), t)))
        if s <= 0:
            return no
        h = np.clip(y / H, 0, 1)
        f = 1.30 - .75 * h
        ray = np.maximum(np.sin(x * .0105 + y * .0046 + .5 * t) * np.sin(x * .0047 + y * .0021 - .35 * t + 1), 0) ** 1.5 * (1 - .75 * h)              # la luz que baja a franjas
        mar = c_(.24, .60, .64)[None] * (f + .75 * ray)[:, None]
        return no + (mar - no) * s

    def helada(self, C, t):
        x = self.x
        q = x.enc.copy()
        if t < CAE + .1:
            ce, ax, _ = self.disco(t)
            d = np.hypot(*((x.ce - ce) / ax).T)
            q &= self.q6 | ((d > 1.0) & (t > T0 + .15 * x.az))
        if t > SUBE:                                                                     # se la lleva por delante lo que sube
            q &= self.quita(x.ce, x.az) > t
        i = np.nonzero(q)[0]
        if not len(i):
            return
        R = registro(x.d, i)
        P = R['P'].reshape(-1, 4, 2)
        R['c0'] = R['c1'] = np.clip(R['c0'] * self.tinte(P.mean(1), t), 0, 255).astype(F32)
        R['P'] = self.ola(P, t).reshape(-1, 2).astype(F32)
        p = None
        if t < CAE + .1:
            p = np.where(self.q6[i], 1, np.clip((d[i] - 1) / .10, .05, 1) * np.clip((t - T0 - .15 * x.az[i]) / .08, .05, 1)).astype(F32)
        da(C, R, p)

    @staticmethod
    def quita(ce, az):
        return SUBE + .30 + .62 * np.abs(ce[:, 0] - FY) / 1200 + .30 * np.clip(1 - ce[:, 1] / 1080, 0, 1) + .22 * az

    # ------------------------------------------------------------ el fondo del mar se levanta
    def alba_(self):
        v = MV.Vista('alba')
        T = np.load(MO.CACHE + 'T_alba.npy').astype(F32)
        reg = np.load(MO.CACHE + 'vista_alba.npz')['reg']
        B = v.ve(.80, 1200, 675)
        ce = MO.centro(B)
        X, Y = ce[:, 0] / .8, ce[:, 1] / .8
        i, j = np.clip(Y.astype(int), 0, 1349), np.clip(X.astype(int), 0, 2399)
        self.tierra = reg[i, j] > 0
        # el sol de la cumbre, antes de que llegue
        co = B['c0']
        q = self.tierra & (Y < 520) & (np.abs(X - 1200) < 330) & (co[:, 0] > co[:, 2]) & (((co[:, 1] - co[:, 2] > 3) & (lum(co) > 58)) | ((co[:, 1] - co[:, 2] > -9) & (lum(co) > 22) & (lum(co) < 150) & (B["w0"] < 15)))
        l = lum(co)[:, None]
        self.frio = np.where(q[:, None], np.clip((l * .56 + 20) * c_(.80, .88, 1.22), 0, 255), co).astype(F32)
        self.sol_i = np.nonzero(q)[0]
        r = np.random.default_rng(3)
        self.sol_h = SOL - .05 + .50 * np.clip((ce[q, 1] - 268) / 130, 0, 1) + .12 * r.random(q.sum())
        self.B, self.PB = B, MG.estira(B, 4)
        # de dónde sale cada pincelada: el monte, del puño y de lo hondo; el cielo, de lo de arriba
        L = []
        self.helada_todo(L)
        nh = sum(len(R['cnt']) for R in L)
        self.mano(L, SUBE)
        A = {k: np.concatenate([np.asarray(R[k]) for R in L]) for k in ('w0', 'c0')}
        PA = np.concatenate([MG.estira(R, 4) for R in L])
        g = np.arange(len(PA)) >= nh                                                       # las de la mano
        ca = PA.mean(1)
        self.de = np.zeros(len(self.PB), np.int64)
        # el perfil del monte y el de la mano, para que los nudillos lleven la cresta
        x0 = np.arange(0, 1921, 24.0)
        cre = np.array([np.percentile(ce[self.tierra & (np.abs(ce[:, 0] - x) < 26), 1], .5) for x in x0])
        ma = ca[g]
        a0, a1 = np.percentile(ma[:, 0], .5), np.percentile(ma[:, 0], 99.5)
        xm = np.linspace(a0, a1, 60)
        nud = np.array([np.percentile(ma[np.abs(ma[:, 0] - x) < 14, 1], .8) if (np.abs(ma[:, 0] - x) < 14).sum() > 4 else np.nan for x in xm])
        bajo = np.array([np.percentile(ma[np.abs(ma[:, 0] - x) < 14, 1], 99) if (np.abs(ma[:, 0] - x) < 14).sum() > 4 else np.nan for x in xm])
        ok = np.isfinite(nud)
        r = np.random.default_rng(3)
        an = 200 + 1.02 * np.maximum(ce[:, 1] - 285, 0)                                      # una falda que se abre hacia abajo
        near = self.tierra & (np.abs(ce[:, 0] - 960) < an * (1 + .10 * r.normal(size=len(ce))))
        lados = self.tierra & ~near
        for m, s, dy in ((near, g, 0.0), (lados, ~g & (ca[:, 1] > 330), 300.0), (~self.tierra, ~g & (ca[:, 1] < 800), -180.0)):
            a, b = np.nonzero(s)[0], np.nonzero(m)[0]
            Q, Z = PA[a] - (0, dy), self.PB[b]
            if m is near:                                                                    # cada sitio de la falda, a su sitio de la mano: de la cresta a los nudillos, y del pie al antebrazo
                p = ce[b]
                u = np.clip((p[:, 0] - 960) / an[b], -1, 1)
                v = np.clip((p[:, 1] - np.interp(p[:, 0], x0, cre)) / (1080 - np.interp(p[:, 0], x0, cre)), 0, 1)
                xx = (a0 + a1) / 2 + u * (a1 - a0) / 2
                yy = np.interp(xx, xm[ok], nud[ok]) + v ** 1.15 * (np.interp(xx, xm[ok], bajo[ok]) - np.interp(xx, xm[ok], nud[ok]))
                Z = Z + (np.stack([xx, yy], -1) - p)[:, None]
            self.de[b] = a[MG.parejas(Q, {k: x[a] for k, x in A.items()}, Z, {k: B[k][b] for k in ('c0', 'w0')}, 5, .10 if m is near else .12, sitio=3.0 if m is near else 1.7, luz=.5)]
        self.gA = g
        self.PA, self.wA, self.cA = PA, A['w0'], A['c0']
        az = r.random(len(ce))
        f = np.array((0, .04, .09, .14, .18, .22, .25))[np.clip(B['fase'].astype(int) - 1, 0, 6)]
        self.h = SUBE + np.where(self.tierra, .06 + .34 * np.abs(ce[:, 0] - 960) / 960 + .14 * np.clip(ce[:, 1] / 1080, 0, 1), .30 + .34 * np.abs(ce[:, 0] - 960) / 960) + f * .7 + .16 * az
        self.az = az
        self.du = np.where(self.tierra, .60, .50)
        self._a = True
        self._fin = None

    def helada_todo(self, L):
        x = self.x
        i = np.nonzero(x.enc)[0]
        R = registro(x.d, i)
        P = R['P'].reshape(-1, 4, 2)
        R['c0'] = R['c1'] = np.clip(R['c0'] * self.tinte(P.mean(1), SUBE), 0, 255).astype(F32)
        R['P'] = self.ola(P, SUBE).reshape(-1, 2).astype(F32)
        L.append(R)

    def levanta(self, C, t):
        u = np.clip((t - self.h) / self.du, 0, 1)
        q = u > 0
        if not q.any():
            return
        u = u[q]
        i = self.de[q]
        A, Z = self.PA[i], self.PB[q]
        A = A + ((self.donde(t)[0] - self.donde(SUBE)[0])[None] * self.gA[i][:, None])[:, None]                 # las de la mano salen de donde va la mano
        g = self.tierra[q]
        ex = np.where(g, .35 * u * u * (3 - 2 * u) + .65 * (1 - (1 - u) ** 2.6), u * u * (3 - 2 * u))              # el monte se abre a la vez que sube: así nunca es un bulto
        s = 1.45
        v = u - 1
        ey = np.where(g, 1 + (s + 1) * v ** 3 + s * v ** 2, 1 - (1 - u) ** 2.4)                        # empuja, se pasa un poco y se asienta
        P = np.stack([A[..., 0] + (Z[..., 0] - A[..., 0]) * ex[:, None], A[..., 1] + (Z[..., 1] - A[..., 1]) * ey[:, None]], -1)
        pl = np.sin(np.pi * u) * np.where(g, 1.0, .3)
        P[..., 1] += (30 * np.sin(P[..., 0] / 58 + 2.2 * np.sin(P[..., 1] / 130))) * pl[:, None]                    # se pliega, como se pliegan las rocas
        B = MO.toma(self.B, np.nonzero(q)[0])
        c0 = self.cA[i] + (self.frio[q] - self.cA[i]) * smooth(.12, .70, u)[:, None]
        w = self.wA[i] * (1 - ex) + B['w0'] * ex
        MG.pinta(C, MG.junta(P, B, w * (1 + .25 * np.sin(np.pi * u)), c0))

    def quieta(self):
        """el valle antes de que salga el sol, ya seco"""
        if self._fin is None:
            C = np.empty((H * SS, W * SS, 3), F32)
            C[:] = c_(34, 40, 74)
            R = dict(self.B, c0=self.frio, c1=self.frio)
            da(C, R)
            self._fin = C
        return self._fin.copy()

    # ------------------------------------------------------------ la despedida
    def tabla(self, C, t):
        if t < LETRERO - .02:
            return
        u = max(t - LETRERO, 0)
        y = -150 - 640 * np.exp(-5.2 * u) * np.cos(6.6 * u)
        a = LT.pendulo(t, LETRERO, 8.0, .47, .80, .30)
        g = 180 * float(suave(GIRA0, GIRA1, t)) + 180 * float(suave(VUELVE0, VUELVE1, t))
        d = max(t - GIRA1, 0)
        g += 16 * np.exp(-3.2 * d) * np.sin(8.5 * d) * (t < VUELVE0) + (13 * np.exp(-3.0 * max(t - VUELVE1, 0)) * np.sin(8.0 * max(t - VUELVE1, 0)) if t > VUELVE1 else 0)
        a += 3.0 * float(suave(GIRA0, GIRA0 + .3, t)) * np.exp(-1.1 * max(t - GIRA0 - .3, 0)) * np.cos(3.2 * max(t - GIRA0 - .3, 0))
        self.tab.cuelga(C, t, 440, y, a, g, .96)

    def lienzo(self, t):
        if t > SUBE - .02 and self._a is None:
            self.alba_()
        if t < HECHA + .1:
            C = np.empty((H * SS, W * SS, 3), F32)
            C[:] = c_(30, 36, 66)
            self.helada(C, t)
            self.remolino(C, t)
            if t <= SUBE:
                self.mano(C, t)
            else:                                                                               # se deshace: cada pincelada que se va deja el hueco
                L = []
                if t < SUBE + .60:
                    self.mano(L, t)
                for R in L:
                    da(C, MO.toma(R, SUBE + .10 + .50 * CA.suerte(R) > t))
                self.levanta(C, t)
        else:
            C = self.quieta()
        if t > SOL - .06:
            q = self.sol_h < t
            if q.any():
                R = MO.toma(self.B, self.sol_i[q])
                R['c0'] = R['c1'] = np.clip(R['c0'] * (1.10, 1.04, .98), 0, 255).astype(F32)
                da(C, R, np.clip((t - self.sol_h[q]) / .12, 0, 1).astype(F32))
        if t > c(46, 1):
            IL.luces(C, 1266.8, 976.9, 4, 1.15 * float(np.clip((t - c(46, 1)) / .25, 0, 1)) * (1 + .06 * np.sin(5 * t)), 1.0)
        if t > c(46):
            z = 1 + .035 * float(suave(c(46), T1 + .6, t))
            if z > 1.0005:
                C = MO.encuadra(C, .5, .40, z, grande=True).copy()
        self.tabla(C, t)
        self.car.pon(C, t)
        return C


def media_vuelta():
    """la malla de la mano a medio girar, para que pov.py la retrate → salida/pv_gira_V.npy"""
    completa()
    S = MO.SALIDA + 'pv_'
    A = Giro.__new__(Giro)
    a, b = np.load(S + 'cierra2.npz'), np.load(S + 'puno2.npz')
    A.noms = json.loads(str(a['noms']))
    A.t = np.arange(6.0)
    A.V = [a['V'].astype(F32)] * 4 + [None, b['V'].astype(F32)]
    np.save(S + 'gira_V.npy', A.malla(4.0)[2])


if __name__ == '__main__':
    media_vuelta()
