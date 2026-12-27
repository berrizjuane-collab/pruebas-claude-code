"""esc_sombra.py — escena 6, «con la sombra» (compases 35–41). 1969 y 1985.

El sol baja detrás del monte y la sombra de verdad (cada pincelada sabe a qué altura del sol se lo quita el relieve) cruza el valle. La última luz se recoge en
siete copas, en la mesa de la ventana. La sombra llega a la mesa y las apaga, una a una, al paso cojo de la canción que ya no suena. Después, el frío:
la escarcha tapa el cristal, y una mano lo limpia dando vueltas. Detrás es enero, y arriba hay dos luces.
"""
import cv2
import numpy as np

import capas as CA
import fondos as FO
import guion as GU
import ilustra as IL
import migra as MG
import motor as MO
import mueve as MV
import piel as PI
import raster as RA
from base import F32, lum, mix, smooth
from capas import da
from esc_vaso import camara_de
from mueve import arranca, frena, suave
from pinta_helada import CY7, F7, FILA, OJO7, SX, registro

SS, U, W, H = MO.SS, MO.U, MO.W, MO.H
c = GU.c
c_ = lambda *a: np.array(a, F32)
T0, T1 = c(35), c(42)
SOL0, SOL1 = T0 + .12, c(36, 4)                                                       # el sol baja de 41° a 5°
APAGA = [c(36, 5) + k * GU.CORCHEA for k in (0, 2, 4, 7, 9, 11, 14)]                    # dos, dos, tres
VA0, VA1 = c(38, 2), c(39, 1.4)                                                       # la cámara se acerca al cristal
HI0, HI1 = c(38, 4.4), c(39, 2.7)                                                     # crece la escarcha
FR0, FR1 = c(39, 2.8), c(40, 1.6)                                                     # la mano
PV = np.array((960.0, CY7))                                                           # el punto de fuga del comedor
NOCHE = c_(.50, .55, .66)
O7 = np.array((1160.0, 515.0))                                                        # el centro de la espiral
VUELTAS, R0, R1, ANCHA, BR = 2.3, 16.0, 372.0, 1.30, 86.0
CORRE = 170                                                                            # enero, corrido a la derecha para dejar sitio a lo escrito
TOCA = np.array((1122.0, 446.0))                                                      # dónde tocan las yemas en el retrato de la mano


def altura(t):
    return 41 - 36.5 * suave(SOL0, SOL1, t)


def hora_sol(ho):
    """a qué hora pierde el sol lo que lo pierde a esa altura"""
    t = np.linspace(SOL0, SOL1, 200)
    return np.interp(-np.asarray(ho, float), -altura(t), t)


def espiral(u):
    """por dónde va la mano, u de 0 a 1"""
    u = np.asarray(u, float)
    a = -2.2 + 2 * np.pi * VUELTAS * u
    r = R0 + (R1 - R0) * u ** .92
    return np.stack([O7[0] + ANCHA * r * np.cos(a), O7[1] + r * np.sin(a)], -1)


def avance(t):
    """la mano arranca despacio y coge ritmo"""
    v = np.clip((t - FR0) / (FR1 - FR0), 0, 1)
    return .55 * v ** 1.5 + .45 * v * v * (3 - 2 * v)


def acerca(t):
    """metros que la cámara ha andado hacia el cristal"""
    return .035 * float(np.clip((t - c(36)) / (VA0 - c(36)), 0, 1)) + .685 * float(suave(VA0, VA1, t))


class Cristal:
    """la escarcha: crece, la limpian, vuelve"""

    def __init__(self):
        d = np.load(MO.CACHE + 'escarcha.npz')
        d = {k: d[k] for k in d.files}
        ce = d['P'].mean(1)
        self.d, self.ce = d, ce
        self.nace = HI0 + d['h'] * (HI1 - HI0)
        r = np.random.default_rng(5)
        self.az = r.random(len(ce)).astype(F32)
        # cuándo pasa la mano por cada trazo
        u = np.linspace(0, 1, 620)
        tt = np.linspace(FR0, FR1, 2000)
        self.pt = np.interp(u, avance(tt), tt)
        self.pp = espiral(u).astype(F32)
        self.pasa = self.limpia(ce, BR * (1 + .10 * (self.az - .5)))
        e = (ce - O7) / (ANCHA, 1)
        self.ro = np.hypot(*e.T) / (R1 + BR)
        self.vuelve = np.where(np.isfinite(self.pasa), c(41, .5) + 5.6 * np.maximum(1 - self.ro, 0) + .22 * self.az, np.inf)
        self.enc = (ce[:, 0] > -60) & (ce[:, 0] < W + 60) & (ce[:, 1] > -60) & (ce[:, 1] < H + 60)
        self.rebaba_(r)

    def limpia(self, ce, br, desde=None):
        """la primera vez que la mano pasa a menos de br"""
        o = np.full(len(ce), np.inf)
        cand = np.nonzero(np.hypot(*((ce - O7) / (ANCHA, 1)).T) < R1 + BR + 30)[0]
        for a in range(0, len(cand), 6000):
            i = cand[a:a + 6000]
            D = np.hypot((ce[i, None, 0] - self.pp[None, :, 0]) / ANCHA, ce[i, None, 1] - self.pp[None, :, 1])
            m = D < (br[i, None] if np.ndim(br) else br)
            if desde is not None:
                m &= self.pt[None] > desde[i, None] + .10
            h = m.any(1)
            o[i[h]] = self.pt[m.argmax(1)[h]]
        return o

    def rebaba_(self, r):
        """lo que la mano empuja a los lados, y el velo de agua que deja"""
        P, w, co, se, h, de = [], [], [], [], [], []
        n = len(self.pp)
        for lado, br, m, an, se_, cc in ((1, BR, 900, 6.5, .52, (176, 188, 214)), (-1, BR, 760, 5.0, .58, (160, 174, 206)), (0, 0, 46, 7.0, .972, (70, 84, 126))):
            for q in range(m):
                k = r.integers(4, n - 5)
                fuera = k / n > 1 - .97 / VUELTAS                                                         # la última vuelta deja el borde; las de dentro, apenas una raya
                tarde = lado and not (fuera and lado == -1)
                a, b = self.pp[k - 1], self.pp[k + 1]
                tg = (b - a) / np.hypot(*(b - a))
                no = np.array((-tg[1], tg[0]))
                of = lado * (br + r.normal(0, 5)) if lado else r.uniform(-.8, .8) * BR
                L = r.uniform(26, 64)
                p0 = self.pp[k] + no * of * np.array((ANCHA, 1.0))
                k1 = k + (3 if lado else 6)
                t2 = self.pp[min(k1, n - 1)] - self.pp[max(k1 - 2, 0)]
                t2 = t2 / (np.hypot(*t2) + 1e-6)
                P.append(np.stack([p0 - tg * L * .5, p0 - tg * L * .17, p0 + (tg + .2 * t2) * L * .17, p0 + (tg * .4 + t2 * .6) * L * .5]))
                w.append(an * r.uniform(.5, 1.5)); co.append(np.array(cc) * r.uniform(.72, 1.18)); se.append(se_); h.append(c(41, .2) + 1.35 * (1 - k / n) + .15 * r.random() if tarde else self.pt[k] + .03 + .02 * r.random())
                de.append(self.pt[k] + .03)
        P, h = np.array(P, F32), np.array(h)
        self.re = dict(P=P, w=np.array(w, F32), c=np.array(co, F32), seco=np.array(se, F32), h=h, n=np.full(len(h), 3, np.uint8), sem=r.integers(0, 2 ** 31, len(h)).astype(np.uint32))
        lib = self.limpia(P.mean(1), np.where(self.re['seco'] > .9, BR * .8, BR - 9), desde=np.array(de))
        self.re['fin'] = np.where(self.re['seco'] > .9, np.minimum(lib, h + .30), lib)                  # el agua se va: detrás queda el cristal limpio

    def pon(self, C, t, k=1.0, tinte=NOCHE, mano=True):
        """k: el tamaño del cristal en pantalla (1, cuando la cámara ya llegó)"""
        d = self.d
        q = (self.nace < t) & ~((self.pasa < t) & (self.vuelve > t))
        if k > .985:
            q &= self.enc
        R = registro(d, q)
        i = np.nonzero(q)[0]
        P = R['P'].reshape(-1, 4, 2)
        if k < .999:
            P = (P - PV) * F32(k) + PV
            m = (P[..., 0].max(1) > -20) & (P[..., 0].min(1) < W + 20) & (P[..., 1].max(1) > -20) & (P[..., 1].min(1) < H + 20) & (R['w0'] * k > .6)
            R = registro(d, i[m])
            i, P = i[m], P[m]
            R['w0'] = R['w1'] = R['w0'] * F32(k)
        R['P'] = P.reshape(-1, 2).astype(F32)
        R['c0'] = R['c1'] = (R['c0'] * tinte).astype(F32)
        na = np.where(self.pasa[i] < t, self.vuelve[i], self.nace[i])
        da(C, R, np.clip((t - na) / .09, 0, 1).astype(F32))
        if t > FR0:
            e = self.re
            q = (e['h'] < t) & (e['fin'] > t)
            if t > c(41):                                                                       # al volver el hielo, lo primero que tapa es el borde
                ro = np.hypot(*((e['P'].mean(1) - O7) / (ANCHA, 1)).T) / (R1 + BR)
                q &= c(41, .5) + 5.6 * np.maximum(1 - ro, 0) + .25 > t
            if q.any():
                R = registro(e, q)
                R['c0'] = R['c1'] = (R['c0'] * (tinte * 1.25)).astype(F32)
                da(C, R)
            # y lo que está arrastrando ahora mismo
            u = t - self.pasa
            q = (u > 0) & (u < .13) & (self.az < .55)
            if q.any() and t < FR1 + .2:
                R = registro(d, q)
                j = np.clip(np.searchsorted(self.pt, self.pasa[q]), 1, len(self.pt) - 3)
                a = np.clip(np.searchsorted(self.pt, np.full(len(j), t)), 1, len(self.pt) - 2)
                de = (self.pp[a] - self.pp[j]) * .55
                R['P'] = (R['P'].reshape(-1, 4, 2) + de[:, None]).reshape(-1, 2).astype(F32)
                R['w0'] = R['w1'] = R['w0'] * (1 - u[q] / .15).astype(F32) * F32(.8)
                R['c0'] = R['c1'] = np.clip(R['c0'] * tinte * 1.2, 0, 255).astype(F32)
                da(C, R)


class Sombra(MO.Escena):
    nombre = 'sombra'

    def __init__(self):
        super().__init__()
        self.car = MV.Cartela(6, c(35, 1.5), c(36, 6), a0=5.0, mansa=True)
        self._t = self._s = self._x = self._f = None
        self._fin = {}

    # ------------------------------------------------------------ el valle y su sombra
    def tarde_(self):
        r = np.random.default_rng(4)
        R = FO.trazos('tarde')
        ca = R.pop('ca')
        R.pop('cd', None)
        T, O = np.load(MO.CACHE + 'T_alta.npy').astype(F32), np.load(MO.CACHE + 'T_ocaso.npy').astype(F32)
        ho = np.load(MO.CACHE + 'horizonte.npy').astype(F32)
        tierra = np.load(MO.CACHE + 'vista_tarde.npz')['reg'] > 0
        self.ca = dora(ca, R.pop('ti'))
        self.vt = MV.Vista(R)
        self.vo = MV.Vista('ocaso')
        i, j = np.clip(self.vo.c[:, 1].astype(int), 0, 1349), np.clip(self.vo.c[:, 0].astype(int), 0, 2399)
        n = self.vo.n
        h, g = ho[i, j], tierra[i, j]
        az = r.random(n)
        x = self.vo.c[:, 0] / 2400
        t = np.where(h < 41, hora_sol(h), SOL0 + .15 + 1.15 * x + .30 * az)
        t = np.where(g, t, SOL0 + .25 + 1.15 * np.clip((520 - self.vo.c[:, 1]) / 520, 0, 1) + .55 * az)
        self.no = t + np.array((0, .02, .05, .08, .11, .13, .15))[np.clip(self.vo.R['fase'].astype(int) - 1, 0, 6)]
        self._t = MO.lee_base('') if False else np.repeat(np.repeat(FO.lienzo(W, H, (30, 34, 60)), SS, 0), SS, 1).astype(F32)
        self.vt.pinta(self._t, .80, 1200, 675, tinte=lambda R: self.ca[R['cual']])
        # las pinceladas que tardan más en perder el sol: de ellas saldrán las copas
        i, j = np.clip(self.vt.c[:, 1].astype(int), 0, 1349), np.clip(self.vt.c[:, 0].astype(int), 0, 2399)
        q = (ho[i, j] < 17) & tierra[i, j] & (self.vt.c[:, 1] > 860) & (lum(self.ca) > 62)
        self.ul = np.nonzero(q)[0]

    def valle(self, t):
        if self._t is None:
            self.tarde_()
        if t > c(36, 6):
            if 'v' not in self._fin:
                C = self._t.copy()
                self.vo.pinta(C, .80, 1200, 675)
                self._fin['v'] = C
            return self._fin['v'].copy()
        C = self._t.copy()
        p = np.clip((t - self.no) / .12, 0, 1)
        self.vo.pinta(C, .80, 1200, 675, solo=self.no < t, prog=(1 - (1 - p) ** 1.7).astype(F32))
        return C

    # ------------------------------------------------------------ la mesa y las siete copas
    def mesa_(self):
        r = np.random.default_rng(9)
        self.S = [FO.trazos('siete'), FO.trazos('siete0')]
        s0, s1 = self.S
        for q in self.S:
            q['ce'] = MO.centro(q)
        x, y = s0['ce'].T
        f = np.array((0, .03, .07, .11, .15, .18, .21, .24))[np.clip(s0['fase'].astype(int) - 1, 0, 7)]
        az = r.random(len(x))
        o = np.abs(x - 960) / 960
        a = c(35, 6)
        post = o > .93
        t = a + .30 * (1 - o) + .34 * np.clip((y - 760) / 320, 0, 1) + f + .10 * az
        t = np.where(post, a - .10 + .45 * np.clip(y / 1080, 0, 1) + f + .06 * az, t)
        gl = s0['que'] >= 30
        self.k7 = np.where(gl, (s0['que'] - 30) // 2, -1)
        self.lle = c(36, 1) + .085 * self.k7 + .50                                                # a qué hora está llena cada una
        t = np.where(gl, self.lle - .04 + f * .8 + .08 * az, t)
        self.n0 = t
        # las que vuelan: los trazos gordos y medianos de cada copa, desde el último sol de las lomas
        self.vu = np.nonzero(gl & (s0['fase'] <= 5))[0]
        R = self.vt.ve(.80, 1200, 675, solo=np.isin(np.arange(self.vt.n), self.ul))
        self.src = MG.estira(R, 4).astype(float)
        self.srcw, self.srcc = R['w0'].copy(), self.ca[R['cual']]
        d = self.src.mean(1)
        j = np.argsort(d[:, 0] + 60 * r.random(len(d)))
        g = np.argsort(s0['ce'][self.vu, 0] + 30 * r.random(len(self.vu)))
        k = np.empty(len(g), int)
        k[g] = j[(np.arange(len(g)) * len(j) / len(g)).astype(int)]
        self.de = k
        self.dst = MG.estira(MO.toma(s0, self.vu), 4).astype(float)
        self.sale = self.lle[self.vu] - .50 - .10 * r.random(len(g))
        # el paso de la sombra por la mesa
        sk = np.array([gx - SX * gz for gx, gz in FILA])
        T, X = [c(36, 3.2)], [-1.3]
        for q, h in zip(sk, APAGA):
            T += [h - .05, h + .20]
            X += [q - .060, q + .058]
        T += [APAGA[-1] + .55]
        X += [1.4]
        X = np.maximum.accumulate(np.array(X) + np.arange(len(X)) * 1e-6)
        f = np.array((0, .02, .05, .08, .10, .12, .14, .16))[np.clip(s1['fase'].astype(int) - 1, 0, 7)]
        self.n1 = np.interp(s1['s'], X, T) + f + .03 * r.random(len(f))
        self._s = True

    def capa(self, C, R, q, prog, d):
        """trazos de la mesa, cada uno a su distancia: al acercarnos, lo de delante se va antes"""
        k = (OJO7[2] - R['z']) / np.maximum(OJO7[2] - R['z'] - d, .06)
        a, b = self._caja(R)
        v = q & ((b[:, 1] - PV[1]) * k + PV[1] > -20) & ((a[:, 1] - PV[1]) * k + PV[1] < H + 20) & ((b[:, 0] - PV[0]) * k + PV[0] > -20) & ((a[:, 0] - PV[0]) * k + PV[0] < W + 20) & (OJO7[2] - R['z'] - d > .08)
        i = np.nonzero(v)[0]
        if not len(i):
            return
        S = MO.toma({x: R[x] for x in ('P', 'ini', 'cnt', 'w0', 'w1', 'c0', 'c1', 'tipo', 'fase', 'sem', 'seco', 'masc')}, i)
        kk = np.repeat(k[i], S['cnt'])[:, None]
        S['P'] = ((S['P'] - PV) * kk + PV).astype(F32)
        S['w0'] = S['w1'] = (S['w0'] * k[i]).astype(F32)
        da(C, S, None if prog is None else prog[i].astype(F32))

    @staticmethod
    def _caja(R):
        if 'a' not in R:
            i = R['ini'].astype(np.int64)
            R['a'], R['b'] = np.minimum.reduceat(R['P'], i), np.maximum.reduceat(R['P'], i)
        return R['a'], R['b']

    def mesa(self, C, t):
        if self._s is None:
            if self._t is None:
                self.tarde_()
            self.mesa_()
        d = acerca(t)
        s0, s1 = self.S
        p = lambda h, du: 1 - (1 - np.clip((t - h) / du, 0, 1)) ** 1.7
        ya = self.n1.min() if t < c(36, 3) else None
        if t < APAGA[-1] + .9:
            self.capa(C, s0, self.n0 < t, p(self.n0, .12), d)
            if t < c(36, 6):
                self.vuela(C, t)
        self.capa(C, s1, self.n1 < t, p(self.n1, .10), d)

    def vuela(self, C, t):
        """la última luz de las lomas se va a las copas"""
        u = np.clip((t - self.sale) / .50, 0, 1)
        q = (u > 0) & (u < 1)
        if not q.any():
            return
        u = u[q]
        e = u * u * (3 - 2 * u)
        i, j = self.de[q], self.vu[q]
        P = MG.viaje(self.src[i], self.dst[q], e, arco=0)
        f = np.sin(np.pi * u)
        P = P + np.stack([0 * f, -150 * f], 1)[:, None]
        s0 = self.S[0]
        co = self.srcc[i] * 1.25 + (s0['c0'][j] * 1.15 - self.srcc[i] * 1.25) * e[:, None]
        w = np.maximum(self.srcw[i] * (1 - e) + s0['w0'][j] * e, 1.6) * (1 - .45 * f)
        n = len(i)
        MG.pinta(C, MG.junta(P, dict(tipo=np.zeros(n, np.uint8), fase=np.ones(n, np.uint8), sem=s0['sem'][j], seco=np.full(n, .45, F32), masc=np.zeros(n, np.int8)), w, np.clip(co, 0, 255)))

    # ------------------------------------------------------------ enero
    def enero_(self):
        self.En = np.roll(FO.cuadro('enero'), CORRE * SS, 1)                                  # lo que da la vuelta queda siempre bajo la escarcha
        reg = np.roll(np.load(MO.CACHE + 'vista_enero.npz')['reg'], CORRE, 1)
        cielo = reg == 0
        self.filo = np.array([np.argmax(~cielo[:, x]) if (~cielo[:, x]).any() else H for x in range(W)])
        r = np.random.default_rng(15)
        n = 190
        self.vi = dict(f=r.random(n), per=r.uniform(.7, 1.5, n), x=r.normal(0, 1, n), y=r.random(n), w=r.uniform(2.0, 7.0, n), c=r.uniform(.75, 1.1, n), s=r.integers(0, 2 ** 31, n).astype(np.uint32), l=r.uniform(.6, 1.4, n))
        self.cima = np.array((np.argmin(self.filo[860 + CORRE:1060 + CORRE]) + 860 + CORRE, self.filo[860 + CORRE:1060 + CORRE].min()), float)

    def sitio_luz(self, t):
        """las dos luces, por la arista de la derecha, llegando"""
        o = []
        for a, b in ((74, 9), (112, 34)):
            x = self.cima[0] + a + (b - a) * float(np.clip((t - c(39, 5)) / (c(42) - c(39, 5)), 0, 1))
            o.append((x, float(self.filo[int(x)]) + 3))
        return o

    def enero(self, C, t):
        if not hasattr(self, 'En'):
            self.enero_()
        C[:] = self.En
        self.penacho(C, t)
        for i, (x, y) in enumerate(self.sitio_luz(t)):
            IL.luces(C, x, y, 4 + i, 2.0 + .25 * np.sin(7 * t + 2 * i), .42)
        return C

    def penacho(self, C, t):
        """la nieve que el viento arranca de la cumbre"""
        v = self.vi
        u = (t / v['per'] + v['f']) % 1.0
        d = u * 460 * v['l']
        x = self.cima[0] - 16 + d
        y = self.cima[1] + 6 - 26 * np.sin(np.minimum(d / 300, 1.5)) + (v['y'] - .5) * (8 + d * .34) + 5 * np.sin(d / 40 + v['x'])
        L = (26 + 60 * u) * v['l']
        a = -.10 + .22 * np.cos(d / 170 + v['x']) * .6
        P = np.stack([np.stack([x + s * L * np.cos(a), y + s * L * np.sin(a)], 1) for s in (-.5, 0, .5)], 1).astype(F32)
        q = np.sin(np.pi * u) > .12
        da(C, MO.registro(P[q], (v['w'] * np.sin(np.pi * u) ** .6 * (1 + u))[q].astype(F32), np.clip(c_(112, 128, 176)[None] * (v['c'] * (1 - .35 * u))[:, None], 0, 255)[q], v['s'][q], (.55 + .42 * u)[q].astype(F32)))

    # ------------------------------------------------------------ la mano
    def tapa(self, t):
        """la mano pasa por delante de lo que se está escribiendo en el cristal"""
        if not (c(39, 3.5) < t < FR1 + .42) or self._f is None:
            return None
        T = RA.traza(self.camara_mano(t), self._f.malla(t)[2], self._f.F)[1]
        return cv2.GaussianBlur((T >= 0).astype(F32), (0, 0), 1.1)

    def camara_mano(self, t):
        p = espiral(avance(t))
        lejos = 1 - float(frena(FR0 - .30, FR0 + .06, t, 2.2)) + float(arranca(FR1 - .02, FR1 + .38, t, 2.0))
        de = p - TOCA + np.array((300.0, 860.0)) * lejos
        o = self.cf
        return RA.CamaraB(W, H, o.o, o.mira, o.lente, (o.corr[0] - de[0] / W, o.corr[1] + de[1] / W))

    def mano(self, C, t):
        if not (FR0 - .32 < t < FR1 + .42):
            return
        if self._f is None:
            ts = [FR0 - .4]
            q = ['pv_frota0']
            v = np.linspace(FR0, FR1, 1200)
            for k in range(int(VUELTAS * 2) + 1):                                                   # la muñeca va y viene, media vuelta cada vez
                ts.append(float(np.interp(k / (VUELTAS * 2), avance(v), v)) + .02)
                q.append(f'pv_frota{k % 2}')
            ts.append(FR1 + .5)
            q.append('pv_frota0')
            self._f = PI.carga([MO.SALIDA + n for n in q], ts)
            self.cf = camara_de(MO.SALIDA + 'pv_frota0')
        CA.figura(C, self._f, t, self.camara_mano(t), mancha=.60, tinte=lambda reg: np.clip(reg['c0'] * (.80, .78, .84), 0, 255))

    # ------------------------------------------------------------
    def lienzo(self, t):
        if self._x is None and t > HI0 - .02:
            self._x = Cristal()
        if t < FR0 - .02:
            if t < VA0:
                C = self.valle(t)
            else:
                self.valle(c(37))
                C = np.empty((H * SS, W * SS, 3), F32)
                C[:] = c_(34, 30, 56)
                z = .80 * (1 + .10 * float(suave(VA0, VA1, t)))
                self.vo.pinta(C, z, 1200, 346.6, px=960, py=277.3)
            if t > HI0:
                self._x.pon(C, t, .55 / (OJO7[2] - acerca(t)))
            if t > c(35, 5.4):
                self.mesa(C, t)
            self.car.pon(C, t)
            self.mano(C, t)                                                                     # entra desde abajo mientras se cierra el hielo
            return C
        C = np.empty((H * SS, W * SS, 3), F32)
        self.enero(C, t)
        self._x.pon(C, t)
        self.mano(C, t)
        return C


def dora(ca, ti=None):
    """el sol de la tarde, un punto más de oro donde da"""
    l = lum(ca)
    q = (smooth(8, 46, ca[:, 0] - ca[:, 2]) * smooth(36, 90, l))[:, None]
    if ti is not None:
        q = q * ti[:, None]                                                                   # al cielo no
    return np.clip(ca * (1 + q * (.42, .30, .06)), 0, 250).astype(F32)
