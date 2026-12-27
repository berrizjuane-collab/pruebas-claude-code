"""esc_prismaticos.py — escena 3, «con prismáticos»: los trazos del ojo de la mula se van a pintar la lente de unos prismáticos de 1950. Dentro, la
montaña es blanca; a cada golpe, más cerca y más negra. Los prismáticos huyen hacia el Annapurna. Y los dos círculos, vistos desde el techo, son dos
copas de un corro de seis: cada expedición que se retira le da la vuelta a la suya. En el hueco de en medio se posa una mosca.
"""
import os

import cv2
import numpy as np

import capas as CA
import esc_vaso as EV
import fondos as FO
import madera as MD
import migra as MG
import motor as MO
import mueve as MV
import piel as PI
import pinta_prisma as PP
import raster as RA
from base import F32, blur, lum, mix, smooth
from mueve import H, SS, U, W, arranca, c, c_, frena, suave
from pintor import dibuja

SAL = MO.SALIDA
LENTE = c_(*PP.LENTE)
T0, B0, B1 = c(14), c(14) + .10, c(14, 6.2)                                          # la cámara se aleja de la lente…
D0, D1 = c(15, 3), c(16)                                                             # …y vuelve a entrar por ella
GOLPE = [c(16), c(16, 4), c(17), c(17, 4)]
L0, L1 = c(17, 6), c(17, 6) + .50                                                    # el barrido hacia el Annapurna
V0, V1 = c(18, 2.4), c(19, 0) - .12                                                  # los dos círculos se vuelven copas
BR, SEP, RAD = c_(1135, 540), 268.0, 492.0                                           # los prismáticos por dentro
PASO = 2700.0
PARED = [(.86, 1150, 575), (1.28, 1135, 505), (1.95, 1120, 450), (2.9, 1120, 425)]
GIRO_C = [c(19, 0), c(19, 2), c(19, 4), c(20, 0), c(20, 2), c(20, 4)]                  # a cada golpe, una copa boca abajo
VUELO = 8
T0_MOSCA = c(21)
LLEGA, POSA = c(20, 4.6), c(20, 6.2)                                                  # la mosca: entra por la derecha y se posa
RUTA = [(2010, 40), (1700, 250), (1610, 170), (1395, 420), (1500, 640), (1318, 668), (1205, 600), (1250, 540)]
ANG = np.radians(-120 + 60 * np.arange(6))
CENTRO = c_(*PP.CENTRO)
SITIO = np.stack([np.cos(ANG), np.sin(ANG)], 1) * .128 * MD.PXM
Z_M = RAD / (.0405 * MD.PXM * 1.083)                                                 # el aumento con el que la panza de una copa mide lo que el círculo


def _fijo(a, b, z):
    """el punto que no se mueve, para que con aumento z el centro sea a y con aumento 1 sea b"""
    return (a - b / z) / (1 - 1 / z)


P_L = _fijo(LENTE + (3, -14), c_(W / 2, H / 2), 11.0)


def camara(t):
    """la del francés: aumento y centro, en el cuadro entero"""
    z = float(np.exp(np.log(11.0) * (1 - suave(B0, B1, t))))
    z *= 1 + .035 * float(suave(B1 - .5, D0 + .4, t))
    ce = P_L + (c_(W / 2, H / 2) - P_L) / z
    if t > D0:
        k = float(np.exp(np.log(6.5) * arranca(D0, D1, t, 1.9)))
        q = c_(959, 455)
        ce = q + (ce - q) / k
        z *= k
    return z, ce


def camara_m(t):
    """la de la mesa, desde el techo"""
    z = float(np.exp(np.log(Z_M) * (1 - frena(V0, V1, t, 2.6))))
    a = CENTRO + SITIO[:2].mean(0) * 1.083
    p = _fijo(a - (BR - (W / 2, H / 2)) / Z_M, c_(W / 2, H / 2), Z_M)
    return z, p + (c_(W / 2, H / 2) - p) / z


_TZ = np.linspace(T0, B1 + .2, 500)
_ZZ = np.array([camara(t)[0] for t in _TZ])
_CC = np.array([camara(t)[1] for t in _TZ])


def entra(x, y):
    """a qué hora entra en pantalla cada punto del cuadro mientras la cámara se aleja"""
    x, y = np.atleast_1d(x)[:, None], np.atleast_1d(y)[:, None]
    q = (np.abs((x - _CC[None, ::5, 0]) * _ZZ[None, ::5]) < W / 2 + 30) & (np.abs((y - _CC[None, ::5, 1]) * _ZZ[None, ::5]) < H / 2 + 30)
    return np.where(q.any(1), _TZ[::5][q.argmax(1)], _TZ[-1])


def tiembla(t, a=1.0):
    """el pulso de quien mira; y a cada golpe, un respingo"""
    x = c_(3.1 * np.sin(5.3 * t) + 2.0 * np.sin(8.9 * t + 1), 2.7 * np.sin(4.7 * t + 2) + 1.8 * np.sin(10.1 * t))
    for i, g in enumerate(GOLPE):
        if t > g:
            u = t - g
            x = x + c_(np.sin(41 * u + i), np.cos(37 * u + 2 * i)) * 17 * np.exp(-9 * u)
    return x * a


class Prismaticos(MO.Escena):
    nombre = 'prismaticos'

    def __init__(self):
        super().__init__()
        self._mo = None
        r = np.random.default_rng(21)
        self.r = r
        self.papel = np.repeat(np.repeat(FO.lienzo(W, H, (34, 30, 34)), SS, 0), SS, 1).astype(F32)
        # el ojo de la mula, como lo dejó la escena anterior
        self.ojo = {n: MV.Vista(n) for n in ('mula5', 'mula22')}
        z, cx, cy = EV.camara(T0)
        self.papel_v = np.repeat(np.repeat(FO.lienzo(W, H, (40, 31, 30)), SS, 0), SS, 1).astype(F32)
        # el francés, de la lente al cuadro entero
        self.v, self.margen, self.cae, self.nace = {}, {}, {}, {}
        for n, k in (('fr11', 11.0), ('fr4', 4.0)):
            v = self.v[n] = MV.Vista(n)
            f = v.R['fase'].astype(int)
            x, y = v.c.T
            self.margen[n] = np.minimum.reduce([x, W - x, y, H - y]) - v.R['w0'] * .6 - 14 - 190 * r.random(v.n) ** 2.2
            self.cae[n] = np.array((.90, .80, .68, .56, .48, .42))[np.clip(f - 1, 0, 5)] + .09 * (r.random(v.n) - .5)
            self.nace[n] = entra((x - W / 2) / k + LENTE[0], (y - H / 2) / k + LENTE[1]) + EV.Vaso._mano(f, r)
        v = self.v['frf'] = MV.Vista('frf')
        self.nace['frf'] = entra(*v.c.T) + EV.Vaso._mano(v.R['fase'].astype(int), r) - .06
        self.fr = PI.carga([SAL + 'fr_mira', SAL + 'fr_pasmo'], [c(14, 6), c(15, 1)])
        self.camF = EV.camara_de(SAL + 'fr_mira')
        le = [i for i, q in enumerate(self.fr.noms) if q[0].startswith('lente')]
        self.lente = [np.unique(self.fr.F[self.fr.I == i]) for i in le]
        p = [self.camF.pon(self.fr.V[0][q])[:, 0].mean() for q in self.lente]
        self.lente = [self.lente[i] for i in np.argsort(p)]                                  # primero la de la izquierda del cuadro
        self.migra_()
        self.cart = MV.Cartela(3, c(14, 1), c(15, 5))
        # por dentro
        self.val = MV.Vista('valle')
        self.par, self.ann = MV.Vista('pared'), MV.Vista('annapurna')
        f = self.par.R['fase'].astype(int)
        self.h_par = np.where(f <= 2, GOLPE[0], np.where(f == 3, GOLPE[1], np.where(f == 4, GOLPE[2], GOLPE[3]))) + .24 * r.random(self.par.n) ** 1.3 - .05
        self.az_ann, self.az_val = r.random(self.ann.n), r.random(self.val.n)
        self.grano = FO.mosaico(W * SS, H * SS)
        self.tubo_()
        self.mesa_()

    # ------------------------------------------------------------ del ojo a la lente
    def migra_(self):
        z, cx, cy = EV.camara(T0 + .06)
        (lx, ly), k = EV.NIVEL['mula22']
        A = self.ojo['mula22'].ve(z / k, (cx - EV.PARA - lx) * k + W / 2, (cy - ly) * k + H / 2, wmin=2.2)
        v = self.v['fr11']
        z, ce = camara(T0)
        zz = z / 11.0
        cc = (ce - LENTE) * 11.0 + (W / 2, H / 2)
        B = v.ve(zz, *cc, wmin=2.0)
        self.K = 6
        PA, PB = MG.estira(A, self.K), MG.estira(B, self.K)
        i = MG.parejas(PA, A, PB, B, seed=5, sitio=1.0, luz=1.1, color=.7, gesto=.3)
        n = v.n
        self.mA, self.mw, self.mc = np.zeros((n, self.K, 2)), np.zeros(n), np.zeros((n, 3))
        q = B['cual']
        self.mA[q], self.mw[q], self.mc[q] = PA[i], A['w0'][i], A['c0'][i]
        self.mhay = np.zeros(n, bool)
        self.mhay[q] = True
        # la hora: de los párpados hacia dentro; el reflejo de la montaña, que es lo que las une, al final
        x, y = PB.mean(1).T
        d = np.hypot((x - 960) / 960, (y - 480) / 620)
        r = self.r
        f = B['fase'].astype(int)
        self.mh = np.full(n, T0 - .02)
        self.mh[q] = T0 + .02 + .20 * np.clip(1.15 - d, 0, 1) + np.array((0, .02, .05, .09, .13, .17, .2))[np.clip(f - 1, 0, 6)] + .09 * r.random(len(q))
        self.md = .30

    def ojo_(self, C, t):
        z, cx, cy = EV.camara(t)
        for n in ('mula5', 'mula22'):
            (lx, ly), k = EV.NIVEL[n]
            self.ojo[n].pinta(C, z / k, (cx - EV.PARA - lx) * k + W / 2, (cy - ly) * k + H / 2)

    def nivel(self, C, n, k, z, ce, t):
        """un nivel de cerca, con los bordes a jirones; los trazos de la lente llegan volando desde el ojo"""
        zz = z / k
        cc = (ce - LENTE) * k + (W / 2, H / 2)
        solo = self.nace[n] < t
        if zz < 1:
            solo = solo & (self.margen[n] > 0) & (zz > self.cae[n])
        vuela = n == 'fr11' and t < T0 + .75
        if vuela:
            solo = np.where(self.mhay, self.mh < t, solo) & ((zz > self.cae[n]) | (zz >= 1))
        if not solo.any():
            return
        if not vuela:
            p = np.clip((t - self.nace[n]) / .13, 0, 1)
            self.v[n].pinta(C, zz, *cc, solo=solo, prog=(1 - (1 - p) ** 1.7).astype(F32))
            return
        R = self.v[n].ve(zz, *cc, solo=solo)
        i = R['cual']
        u = np.where(self.mhay[i], np.clip((t - self.mh[i]) / self.md, 0, 1), 1.0)
        u = u * u * (3 - 2 * u)
        P = MG.viaje(self.mA[i], MG.estira(R, self.K), u, giro=38.0, centro=(960, 480))
        w = self.mw[i] ** (1 - u) * R['w0'] ** u if self.mhay[i].all() else np.where(self.mhay[i], np.maximum(self.mw[i], .6) ** (1 - u) * R['w0'] ** u, R['w0'])
        co = self.mc[i] * (1 - u)[:, None] + R['c0'] * u[:, None]
        MG.pinta(C, MG.junta(P, R, w, co))

    # ------------------------------------------------------------ el francés
    def frances(self, C, t, z, ce):
        q = self.nace['frf'] < t
        zb = 1 + (z - 1) * .55                                                                # lo de atrás se mueve menos
        cb = c_(W / 2, H / 2) + (ce - (W / 2, H / 2)) * .8
        if q.any():
            p = np.clip((t - self.nace['frf']) / .12, 0, 1)
            self.v['frf'].pinta(C, zb, *cb, solo=q, prog=p.astype(F32))
        cam = EV.tele(self.camF, z, *ce)
        if t < B1 + .55:
            def hora(reg):
                n = len(reg['cnt'])
                m = reg['P'].reshape(n, -1, 2).mean(1)
                x, y = ((m - (W / 2, H / 2)) / z + ce).T
                r = np.random.default_rng(3).random(1 << 20)
                return entra(x, y) + np.array((-.08, 0, .08, .15, .21, .26, .30))[np.clip(reg['fase'].astype(int) - 1, 0, 6)] + .12 * r[reg['id'] % (1 << 20)]
            CA.figura(C, self.fr, t, cam, None, hora=hora, dur=.12, mancha=.62)
        else:
            CA.figura(C, self.fr, t, cam, None, mancha=.62)

    def lentes(self, t):
        z, ce = camara(t)
        cam = EV.tele(self.camF, z, *ce)
        V = self.fr.malla(t)[2]
        out = []
        for q in self.lente:
            p = cam.pon(V[q])
            m = p[:, :2].mean(0)
            out.append((*m, float(np.hypot(*(p[:, :2] - m).T).max())))
        return out

    # ------------------------------------------------------------ los prismáticos por dentro
    def circulos(self, t):
        """los dos círculos: en las lentes del francés, en los ojos de quien mira, o en la panza de dos copas"""
        d = tiembla(t, .55)
        dentro = [(BR[0] - SEP + d[0], BR[1] + d[1], RAD), (BR[0] + SEP + d[0], BR[1] + d[1], RAD)]
        if t < D1:
            w = float(suave(D0 + .12, D1, t))
            return [tuple((1 - w) * a + w * b if j < 2 else float(np.exp((1 - w) * np.log(a) + w * np.log(b))) for j, (a, b) in enumerate(zip(p, q))) for p, q in zip(self.lentes(min(t, D1)), dentro)]
        if t < V0:
            return dentro
        z, ce = camara_m(t)
        w = float(suave(V0, V0 + .34, t))
        cop = [(*((CENTRO + SITIO[i] * 1.083 - ce) * z + (W / 2, H / 2)), .0405 * MD.PXM * 1.083 * z) for i in (0, 1)]
        return [tuple((1 - w) * a + w * b for a, b in zip(p, q)) for p, q in zip(dentro, cop)]

    def tubo_(self):
        """lo negro de alrededor: brochadas en arco, y el canto de la lente"""
        r = self.r
        n = 1500
        self.tj, self.ta = r.integers(0, 2, n), r.random(n) * 2 * np.pi
        self.tf = 1.03 + 2.9 * np.sort(r.random(n) ** 1.25)                                  # a cuántos radios
        self.tl = r.uniform(.16, .42, n) / self.tf ** .5
        g = r.uniform(.6, 1.35, n)[:, None]
        self.tc = np.where(r.random((n, 1)) < .8, c_(19, 16, 19), c_(31, 27, 31)) * g
        m = 170
        self.cj, self.ca = np.repeat((0, 1), m), np.tile(np.arange(m) / m * 2 * np.pi, 2) + r.normal(0, .02, 2 * m)
        self.cf, self.cl = 1.004 + r.normal(0, .0035, 2 * m), r.uniform(.05, .17, 2 * m)
        luz = np.clip(np.cos(self.ca + 2.3), 0, 1) ** 3
        self.cc = c_(17, 15, 18) * r.uniform(.7, 1.3, (2 * m, 1)) + c_(74, 66, 58) * (luz * r.random(2 * m) ** 2)[:, None]
        self.sem = r.integers(0, 2 ** 31, n + 2 * m).astype(np.uint32)

    def tubo(self, C, ci, abre):
        """abre: hasta cuántos radios llega lo negro"""
        q = self.tf < abre
        if not q.any():
            return
        ci = np.array(ci)
        j, k = self.tj[q], np.linspace(-1, 1, 6)[None]
        a = self.ta[q][:, None] + k * self.tl[q][:, None]
        ra = (ci[j, 2] * self.tf[q])[:, None]
        P = np.stack([ci[j, 0][:, None] + ra * np.cos(a), ci[j, 1][:, None] + ra * np.sin(a)], -1)
        R = MO.registro(P, np.clip(.17 * ci[j, 2] * self.tf[q] ** .6, 3, 120), self.tc[q], self.sem[:len(self.tf)][q], .34)
        dibuja(C, R, 0, len(R['cnt']), MO.diente(), SS, U)

    def cantos(self, C, ci, fuerza=1.0):
        ci = np.array(ci)
        j, k = self.cj, np.linspace(-1, 1, 6)[None]
        a = self.ca[:, None] + k * self.cl[:, None]
        ra = (ci[j, 2] * self.cf)[:, None]
        P = np.stack([ci[j, 0][:, None] + ra * np.cos(a), ci[j, 1][:, None] + ra * np.sin(a)], -1)
        o = ci[1 - j]
        q = (np.hypot(P[..., 0] - o[:, None, 0], P[..., 1] - o[:, None, 1]) > o[:, None, 2] * .996).all(1)      # donde un círculo pisa al otro no hay canto
        R = MO.registro(P[q], np.clip(.022 * ci[j, 2][q], 1.6, 12), self.cc[q], self.sem[-len(self.cf):][q], .5)
        if fuerza < 1:
            R = MO.toma(R, (np.arange(q.sum()) * 0.6180339 % 1) < fuerza)
        if len(R['cnt']):
            dibuja(C, R, 0, len(R['cnt']), MO.diente(), SS, U)

    def boca(self, ci, som=1.0):
        """por dónde se ve: los dos círculos, con el borde comido por el grano (a SS)"""
        x, y = np.meshgrid((np.arange(W * SS) + .5) / SS, (np.arange(H * SS) + .5) / SS)
        m = np.zeros((H * SS, W * SS), F32)
        g = self.grano
        for i, (cx, cy, r) in enumerate(ci):
            x0, x1, y0, y1 = [int(np.clip(v, 0, l)) for v, l in ((SS * (cx - r - 8), W * SS), (SS * (cx + r + 8), W * SS), (SS * (cy - r - 8), H * SS), (SS * (cy + r + 8), H * SS))]
            if x1 <= x0 or y1 <= y0:
                continue
            q = (slice(y0, y1), slice(x0, x1))
            d = np.hypot(x[q] - cx, y[q] - cy)
            an = np.arctan2(y[q] - cy, x[q] - cx)
            b = r * (1 + .0035 * np.sin(9 * an + i) + .0025 * np.sin(23 * an + 2 * i)) - d
            m[q] = np.maximum(m[q], np.clip(b / 1.2 + 2.4 * (g[q] - .5) + .5, 0, 1).astype(F32))
        return m

    def dentro(self, D, t):
        d = tiembla(t)
        # la montaña blanca, de lejos: cada ojo ve la suya hasta que las dos se funden en una
        if t < GOLPE[0] + .5:
            ci = self.circulos(t)
            r = ci[0][2]
            w = float(suave(D0 + .12, D1, t))
            z = .134 * ((r if t < D1 else RAD) / 62.0) * (1 + .10 * float(suave(D1 - .3, D1 + .6, t)))
            solo = None if t > D0 + .30 else self.az_val < (t - D0 + .03) / .30
            for j in ((0, 1) if w < .999 or isinstance(D, list) else (0,)):
                cx, cy, _ = ci[j]
                px, py = (1 - w) * cx + w * (BR[0] + d[0]), (1 - w) * cy + w * (BR[1] + d[1])
                self.val.pinta(D[j] if isinstance(D, list) else D, z, 1200, 470 + 90 * w, px=px, py=py, tinte=self.blanca, solo=solo)
        if GOLPE[0] - .05 < t < L1:
            z, x, y = self.golpes(t)
            X, st = self.barrido(t)
            p = np.clip((t - self.h_par) / .10, 0, 1)
            if st < .02:
                for q in (D if isinstance(D, list) else [D]):
                    self.par.pinta(q, z, x - d[0] / z, y - d[1] / z, px=BR[0], py=BR[1], solo=self.h_par < t, prog=(1 - (1 - p) ** 1.7).astype(F32), tinte=self.negra)
            else:
                self.estela(D, self.par, z, x, y, BR[0] - X, BR[1], st, self.negra)
        if t > L0:
            X, st = self.barrido(t)
            z = 1.10 + .05 * (t - L0)
            if st < .02:
                self.ann.pinta(D, z, 930, 520, px=BR[0] + PASO - X + d[0], py=BR[1] + d[1], tinte=self.clara)
            else:
                self.estela(D, self.ann, z, 930, 520, BR[0] + PASO - X, BR[1], st, self.clara)

    @staticmethod
    def blanca(R):
        l = lum(R['c0'])[:, None]
        return R['c0'] + (c_(244, 240, 230) - R['c0']) * smooth(120, 200, l) * .45

    @staticmethod
    def negra(R):
        l = lum(R['c0'])[:, None]
        m = c_(40, 43, 55)
        return m + (R['c0'] * (.80 + .28 * smooth(60, 170, l)) - m) * 1.28

    @staticmethod
    def clara(R):
        return R['c0'] * 1.06 + 4

    @staticmethod
    def golpes(t):
        z, x, y = PARED[0]
        z = z * (1 + .10 * (1 - float(frena(GOLPE[0] - .04, GOLPE[0] + .3, t))))
        for i in (1, 2, 3):
            k = float(frena(GOLPE[i] - .03, GOLPE[i] + .34, t, 3.4))
            a, b = PARED[i - 1], PARED[i]
            if k > 0:
                z = float(np.exp(np.log(z) + np.log(b[0] / a[0]) * k))
                x, y = x + (b[1] - a[1]) * k, y + (b[2] - a[2]) * k
        return z * (1 + .035 * max(0, t - GOLPE[0])), x, y

    @staticmethod
    def barrido(t):
        """cuánto se ha corrido la vista y cuánto se estira cada trazo con la prisa"""
        f = lambda s: PASO * float(1 - (1 - np.clip((s - L0) / (L1 - L0), 0, 1)) ** 3 * (1 + 3 * np.clip((s - L0) / (L1 - L0), 0, 1)) + .020 * np.exp(-7 * max(s - L1 + .1, 0)) * np.sin(16 * max(s - L1 + .1, 0)))
        v = (f(t + .012) - f(t - .012)) / .024
        return f(t), min(abs(v) / 1500.0, 5.0)

    def estela(self, D, v, z, x, y, px, py, st, tinte):
        R = v.ve(z, x, y, px=px, py=py, ancho=1.0)
        if not len(R['cnt']):
            return
        # con la prisa sobran los finos: cada trazo se alarga en horizontal y se tumba
        q = (np.arange(len(R['cnt'])) * .6180339 % 1) < 1 / (1 + .7 * st)
        R = MO.toma(R, q)
        k = np.repeat(np.arange(len(R['cnt'])), R['cnt'])
        m = MO.centro(R)[k]
        d = R['P'] - m
        s = np.where(d[:, :1] >= 0, 1, 1)
        P = np.c_[d[:, 0] * (1 + 1.6 * st) + 0 * s[:, 0], d[:, 1] / (1 + .9 * st)]
        # un trazo vertical no tiene ancho que estirar: se le presta
        n = R['cnt'].astype(int)
        pos = np.arange(len(k)) - np.repeat(R['ini'], n)
        P[:, 0] += (pos / np.maximum(np.repeat(n, n) - 1, 1) - .5) * 60 * st
        R['P'] = (m + P).astype(F32)
        R['c0'] = R['c1'] = np.clip(tinte(R), 0, 255).astype(F32)
        dibuja(D, R, 0, len(R['cnt']), MO.diente(), SS, U)

    # ------------------------------------------------------------ la mesa de las seis copas
    def mesa_(self):
        self.ta_ = MV.Vista('mesa')
        r = self.r
        o = CENTRO + SITIO[:2].mean(0)
        d = np.hypot(*(self.ta_.c - o).T)
        f = self.ta_.R['fase'].astype(int)
        self.h_mesa = V0 + .10 + d / 2300 + np.array((0, .05, .10, .15, .20, .24))[np.clip(f - 1, 0, 5)] + .07 * r.random(self.ta_.n)
        g = np.load(MO.CACHE + 'corro.npz')
        R = {a: g[a] for a in g.files if a != 've'}
        R['w1'], R['c1'] = R['w0'], R['c0']
        self.ret = [MV.Vista(MO.toma(R, R['n'] == n)) for n in range(int(R['n'].max()) + 1)]     # el corro de pie, y los retoques de cada vuelta
        v = self.ret[0]
        o, s = CENTRO + SITIO, c_(437, 366)                                                    # cada trazo es de la copa que lo hace, o de la que le da sombra
        e = np.stack([np.hypot(*(v.c - (q + s * np.clip(((v.c - q) @ s) / (s @ s), 0, 1)[:, None])).T) for q in o])
        i = e.argmin(0)
        self.h_cop = V0 + .22 + .10 * r.random(v.n) + np.where(i < 2, 0, .10 + .06 * i) + .10 * v.R['fase'] / 6
        self._mesa = None

    @staticmethod
    def estado(i, t):
        g = GIRO_C[i]
        if t < g - VUELO / 30 - 1e-6:
            return 0
        if t < g - 1e-6:
            return 1 + 2 * min(3, int((t - g + VUELO / 30) * 15 + 1e-4))
        return 9 if t < g + .099 else 11

    def retoque(self, t):
        """por qué retoque va el corro"""
        n = 0
        for i in range(6):
            k = self.estado(i, t)
            if k:
                n = 1 + 6 * i + (k - 1) // 2
        return n

    def copas(self, C, t, z, ce):
        v = self.ret[0]
        q = self.h_cop < t
        if q.any():
            v.pinta(C, z, *ce, solo=q, prog=np.clip((t - self.h_cop) / .1, 0, 1).astype(F32))
        for n in range(1, self.retoque(t) + 1):
            self.ret[n].pinta(C, z, *ce)

    def corro(self, t):
        """la mesa quieta con las copas como van: cada vuelta se pinta encima de lo que había"""
        n = self.retoque(t)
        if self._mesa is None or self._mesa[0] > n:
            self._mesa = [-1, FO.cuadro('mesa').astype(F32)]
        while self._mesa[0] < n:
            self._mesa[0] += 1
            self.ret[self._mesa[0]].pinta(self._mesa[1], 1.0, W / 2, H / 2)
        return self._mesa[1].copy()

    def mosca(self, C, t):
        """llega a tirones, como vuelan las moscas: tramos rectos y volantazos. Queda igual que la recibe la escena siguiente"""
        import esc_mosca as EM
        if self._mo is None:
            from scipy.interpolate import PchipInterpolator
            v = {k: EM.Mosca.calco(k) for k in ('mosca_p0', 'mosca_v0', 'mosca_v1', 'mosca_v2')}
            p = v['mosca_p0']
            q = (p['pieza'] == 3) & (p['m'][:, 0] > .255) & (np.abs(p['m'][:, 1]) < .34)
            R = np.array(RUTA, float)
            h = np.array((0, .15, .24, .40, .54, .70, .85, 1.0)) * (POSA - LLEGA) + LLEGA
            self._mo = v, [MO.toma(p, ~q), MO.toma(p, q)], PchipInterpolator(h, R, axis=0), np.load(MO.CACHE + 'T_madera.npy', mmap_mode='r')
        v, posada, f, T = self._mo
        z = EM.camara(T0_MOSCA)[0]
        u = min(t, POSA)
        xy = f(u)
        a = f(min(u + .035, POSA)) - f(max(u - .035, LLEGA))
        ru = float(np.degrees(np.arctan2(a[1], a[0])))
        k = float(suave(POSA - .10, POSA, t))
        ru = ru + ((EM.RUMBO0 - ru + 180) % 360 - 180) * k
        alto = 1150.0 * (1 - float(suave(POSA - .30, POSA, t))) + 7.7
        capas = posada if t >= POSA else [v['mosca_' + ('v0', 'v1', 'v2', 'v1')[int(t * 30 + 1e-3) % 4]]]
        s = EM.UNI * z * (1 + (alto - 7.7) / 2100.0)
        for R in capas:
            o = EM.Mosca.calca(R, xy + EM.D_SOL * alto * z, s, ru, wmin=.9, ancho=1.25)
            g = (MO.centro(o) - EM.MESA0) / z
            i, j = np.clip((g[:, 1] - EM.GL['y0']).astype(int), 0, EM.GL['H'] - 1), np.clip((g[:, 0] - EM.GL['x0']).astype(int), 0, EM.GL['W'] - 1)
            o['c0'] = o['c1'] = np.asarray(T[i, j]).astype(F32) * c_(.30, .27, .27)
            o['seco'] = np.full(len(o['cnt']), .55, F32)
            CA.da(C, o)
        for R in capas:
            CA.da(C, EM.Mosca.calca(R, xy, s, ru))

    def lienzo(self, t):
        if t < D1:
            z, ce = camara(t)
            C = self.papel.copy()
            if t < T0 + .62:
                C = self.papel_v.copy()
                self.ojo_(C, t)
            if z < 4.0 and t < D1 - .30 or (t < D1 and z < 3.4):
                self.frances(C, t, z, ce)
            if t < D0:
                if z < 11:
                    self.nivel(C, 'fr4', 4.0, z, ce, t)
                self.nivel(C, 'fr11', 11.0, z, ce, t)
            else:
                k = float((t - D0) / (D1 - D0))
                ci = self.circulos(t)
                self.tubo(C, ci, 1.0 + 3.2 * k ** 1.4)
                D = [C.copy(), C.copy()]                                                        # la montaña de dentro se pinta encima del reflejo
                self.dentro(D, t)
                for j in (0, 1):
                    m = self.boca([ci[j]])[..., None]
                    C += (D[j] - C) * m
                self.cantos(C, ci)
        elif t < V0:
            C = self.papel.copy()
            C[:] = c_(20, 17, 20)
            ci = self.circulos(t)
            self.tubo(C, ci, 9)
            D = np.empty_like(C)
            D[:] = c_(62, 84, 128) if t < L0 else c_(120, 142, 176)
            self.dentro(D, t)
            m = self.boca(ci)[..., None]
            C += (D - C) * m
            self.cantos(C, ci)
        else:
            z, ce = camara_m(t)
            if t < V1 + .55:
                C = self.papel.copy()
                C[:] = c_(20, 17, 20)
                ci = self.circulos(t)
                if t < V0 + .5:
                    self.tubo(C, ci, 9)
                p = np.clip((t - self.h_mesa) / .12, 0, 1)
                self.ta_.pinta(C, z, *ce, solo=self.h_mesa < t, prog=p.astype(F32))
                self.copas(C, t, z, ce)
                k = float(np.clip((t - V0) / .62, 0, 1))
                if k < 1:                                                                    # el Annapurna se queda un momento en el fondo de las copas
                    D = C.copy()
                    d = tiembla(t)
                    zz = (1.10 + .05 * (V0 - L0)) * ci[0][2] / RAD
                    for cx, cy, r_ in ci:
                        E = D.copy() if ci[0] is not None else D
                        self.ann.pinta(E, zz, 930 + (-SEP if cx == ci[0][0] else SEP) / 1.15, 520, px=cx, py=cy, solo=self.az_ann > k ** 1.3 * 1.02, tinte=self.clara)
                        m = self.boca([(cx, cy, r_)])[..., None]
                        C += (E - C) * m
                    self.cantos(C, ci, 1 - k)
            else:
                C = self.corro(t)
                if t > LLEGA:
                    self.mosca(C, t)
        self.cart.pon(C, t)
        return C
