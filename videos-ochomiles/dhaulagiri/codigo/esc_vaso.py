"""esc_vaso.py — escena 2, «con un vaso»: el valle pasa trazo a trazo por un punto, como la luz por el agujero de una cámara oscura, y aterriza boca
abajo en una copa de brandy de manzana. La cámara se aleja y ahí está el anfitrión; cuando va a presumir de ventana, se la tapa una mula. En el ojo
de la mula, la montaña sigue ahí.
"""
import json

import cv2
import numpy as np

import capas as CA
import esc_pulgar as EP
import fondos as FO
import motor as MO
import mueve as MV
import piel as PI
import raster as RA
from base import F32, blur, lum, mix, smooth
from mueve import H, SS, U, W, arranca, c, c_, frena, suave
from pintor import dibuja

SAL = MO.SALIDA
FIJO = c_(1172, 729)                                                              # el punto de la sala que no se mueve al alejarse
NIVEL = dict(macro=((1138.9, 699.4), 6.4), media=((1090.6, 656.5), 2.6), mula5=((1269.9, 448.4), 5.0), mula22=((1329.8, 430.75), 22.0))
A0, A1 = c(8, 5), c(10, 2)                                                        # la cámara se aleja
Z0 = 10.6
PARA = 40.0                                                                       # la mula se queda un poco más a la derecha de donde posó, en píxeles
ZE, E0, E1 = 58.0, c(13, 3.6), c(14, 0) + .06                                       # y la cámara se le mete en el ojo


def _z(t):
    s = .16 * suave(c(7) - .6, A1 + .3, t) + .84 * suave(A0, A1, t)
    return np.exp(np.log(Z0) * (1 - s / (.16 * suave(c(7) - .6, A1 + .3, A1) + .84)).clip(0, 1))


_T = np.linspace(c(7), A1, 900)
_ZT = _z(_T)


def camara(t):
    """→ aumento y el punto de la sala que queda en el centro de la pantalla"""
    if t < A1:
        z = float(_z(t))
        return (z, *(FIJO + (c_(W / 2, H / 2) - FIJO) / z))
    k = float(suave(A1, E0 + .8, t))
    z1 = 1 + .075 * k
    c1 = c_(W / 2, H / 2) + c_(38, -12) * k                                           # un paso hacia la ventana
    if t <= E0:
        return (z1, *c1)
    o = OJO + (PARA, 0)
    q = z1 / ZE
    p = (o - c1 * q) / (1 - q)
    z = float(np.exp(np.log(z1) + np.log(ZE / z1) * suave(E0, E1, t)))
    return (z, *(p + (c1 - p) * z1 / z))


OJO = c_(1340.7, 424.8)                                                         # el reflejo de la montaña en el ojo de la mula, sin contar lo que se ha parado antes


def entra(x, y):
    """a qué hora entra en pantalla cada punto de la sala mientras la cámara se aleja"""
    with np.errstate(divide='ignore'):
        zx = np.where(x < FIJO[0], FIJO[0] / np.maximum(FIJO[0] - x, 1e-3), (W - FIJO[0]) / np.maximum(x - FIJO[0], 1e-3))
        zy = np.where(y < FIJO[1], FIJO[1] / np.maximum(FIJO[1] - y, 1e-3), (H - FIJO[1]) / np.maximum(y - FIJO[1], 1e-3))
    return np.interp(-np.log(np.maximum(np.minimum(zx, zy), 1)), -np.log(_ZT), _T, left=c(7) - 9)


def tele(cam, z, cx, cy):
    """la misma cámara, con el aumento z y (cx, cy) de su cuadro en el centro"""
    a, b = (cam.cx - cx) * z + W / 2, (cam.cy - cy) * z + H / 2
    return RA.CamaraB(W, H, cam.o, cam.mira, cam.lente * z, ((W / 2 - a) / W, (b - H / 2) / W))


def camara_de(ruta):
    d = np.load(ruta + '.npz')
    k = json.loads(str(d['cam']))
    return RA.CamaraB(W, H, k['ojo'], k['mira'], k['lente'], k.get('corr', (0, 0)))


def gente_de(A):
    """solo piel y telas: lo demás ya está en el cuadro de la sala"""
    p = np.zeros(int(A.I.max()) + 1, bool)
    p[[i for i, q in enumerate(A.noms) if q[1] in (1, 2, 3)]] = True
    return p


# lo que hace la copa con el paisaje, medido en el render del brandy: dónde cae cada punto del cuadro (término a término: 1, x, y, x², xy, y²…) y el hueco por donde se ve
LENTE_A = np.array([(1152.1488668980355, 699.668488362499), (-124.0404849975093, -4.133871730985071), (-3.6172136828251626, -150.5055368457867), (35.30581917059284, -5.766512555475578),
                    (-9.25631575148485, 26.024503643710823), (2.4396777907533806, -18.43214490459603), (0, 0), (0, 0), (0, 0), (0, 0)])
LENTE_M = np.array([(560, 430), (700, 345), (1482, 352), (1474, 700), (1440, 1045), (690, 1020), (600, 700)], np.int32)


def hueco_copa():
    M = np.zeros((H, W), np.uint8)
    return cv2.fillPoly(M, [LENTE_M], 255)


class Vaso(MO.Escena):
    nombre = 'vaso'

    def __init__(self, solo=None):
        super().__init__()
        r = np.random.default_rng(12)
        self.papel = np.repeat(np.repeat(FO.lienzo(W, H, (40, 31, 30)), SS, 0), SS, 1)
        self.v, self.margen, self.cae, self.nace = {}, {}, {}, {}
        for n in ('macro', 'media'):
            v = self.v[n] = MV.Vista(n)
            (lx, ly), k = NIVEL[n]
            f = v.R['fase'].astype(int)
            x, y = v.c.T
            self.margen[n] = np.minimum.reduce([x, W - x, y, H - y]) - v.R['w0'] * .6 - 14 - 190 * r.random(v.n) ** 2.2       # el borde de cada nivel, a jirones
            self.cae[n] = np.array((.93, .84, .74, .64, .55, .50))[np.clip(f - 1, 0, 5)] + .09 * (r.random(v.n) - .5)       # lo grueso se retira primero
            self.nace[n] = entra((x - W / 2) / k + lx, (y - H / 2) / k + ly) + self._mano(f, r)
        self.azar = {}
        import os
        for n in ('mula5', 'mula22'):                                               # la mula, cada vez más de cerca
            if not os.path.exists(f'{MO.CACHE}v_{n}.npz'):
                continue
            v = self.v[n] = MV.Vista(n)
            x, y = v.c.T
            self.azar[n] = r.random(v.n)
            self.margen[n] = np.minimum.reduce([x, W - x, y, H - y]) - v.R['w0'] * .6 - 14 - 190 * r.random(v.n) ** 2.2
        v = self.v['lodge'] = MV.Vista('lodge')
        self.nace['lodge'] = entra(*v.c.T) + self._mano(v.R['fase'].astype(int), r)
        self.quieto = FO.cuadro('lodge')                                            # la sala entera, ya seca
        self.anfitrion()
        self.cart = MV.Cartela(2, c(7, 5), c(9, 0))
        self.oscura_()
        self.mula_()

    @staticmethod
    def _mano(f, r):
        """la mano corre detrás de la cámara: lo grueso, según asoma; lo fino, un momento después"""
        return np.array((-.10, -.02, .06, .13, .19, .24, .27))[np.clip(f - 1, 0, 6)] + .15 * r.random(len(f))

    # ------------------------------------------------------------ la cámara oscura
    def oscura_(self):
        v, nace = EP.valle()                                                             # en el orden en que lo dejó la escena anterior
        V = MO.toma(v.R, np.argsort(nace, kind='stable'))
        V['P'] = V['P'] + np.array((EP.X0, EP.Y0), F32)
        z, x, y = EP.camino(c(7))
        S = (V['P'] - (EP.X0 + x, EP.Y0 + y)) * z + (W / 2, H / 2)
        i = V['ini'].astype(np.int64)
        a, b = np.minimum.reduceat(S, i), np.maximum.reduceat(S, i)
        q = (b[:, 0] > -40) & (a[:, 0] < W + 40) & (b[:, 1] > -40) & (a[:, 1] < H + 40)
        R = MO.toma(V, q)
        R['S'] = ((R['P'] - (EP.X0 + x, EP.Y0 + y)) * z + (W / 2, H / 2)).astype(F32)
        self.R = R
        R['L'] = self.boca_abajo(R['P'], LENTE_A)
        # el punto por el que pasan todos
        k = np.repeat(np.arange(len(R['cnt'])), R['cnt'])
        self.k = k
        self.cS = np.add.reduceat(R['S'], R['ini'].astype(np.int64)) / R['cnt'][:, None]
        self.cL = np.add.reduceat(R['L'], R['ini'].astype(np.int64)) / R['cnt'][:, None]
        n = len(R['cnt'])
        r = np.random.default_rng(3)
        m = self.cL
        sx = m @ np.zeros(2)
        z1, cx, cy = camara(c(7, 3))
        Lp = (m - (cx, cy)) * z1 + (W / 2, H / 2)
        s = np.linalg.lstsq(np.c_[self.cS.reshape(-1, 1), np.tile(np.eye(2), (n, 1))], Lp.reshape(-1), rcond=None)[0]
        self.F = s[1:] / (1 - s[0])
        self.s = float(-s[0])
        ra = np.hypot(*(self.cS - self.F).T)
        f = R['fase'].astype(int)
        self.sale = c(7) - .05 + .60 * (ra / ra.max()) ** .80 + np.array((.075, .05, .03, .01, 0, 0))[np.clip(f - 1, 0, 5)] + .10 * r.random(n)
        self.tarda = .40 + .08 * r.random(n)
        # dónde se ve de verdad el valle dentro del brandy: lo que cae fuera se queda en nada
        M = hueco_copa()
        X = np.clip(((m[:, 0] - NIVEL['macro'][0][0]) * 6.4 + W / 2).astype(int), 0, W - 1), np.clip(((m[:, 1] - NIVEL['macro'][0][1]) * 6.4 + H / 2).astype(int), 0, H - 1)
        self.cabe = M[X[1], X[0]] > 0
        Q = blur(np.load(MO.CACHE + 'T_macro.npy').astype(F32), 15)[X[1], X[0]]            # el color del brandy en ese sitio, con el claroscuro que ya traía la pincelada
        l = lum(R['c0'])
        g = np.zeros((H // 4 + 1, W // 4 + 1, 2), F32)
        i_, j_ = np.clip((self.cS[:, 1] / 4).astype(int), 0, H // 4), np.clip((self.cS[:, 0] / 4).astype(int), 0, W // 4)
        np.add.at(g, (i_, j_), np.c_[l, np.ones(n)].astype(F32))
        g = blur(g, 7)
        me = (g[..., 0] / np.maximum(g[..., 1], 1e-3))[i_, j_]
        self.col = np.clip(Q * (np.clip(l / np.maximum(me, 12), .40, 1.75) ** 1.05)[:, None], 0, 250).astype(F32)
        self.queda = c(7, 5) + .9 * r.random(n)                                      # hasta cuándo se ve la pincelada que llegó: debajo está ya la del vaso
        v = self.v['macro']
        ra = np.hypot(*(((v.c - (W / 2, H / 2)) / 6.4 + NIVEL['macro'][0] - (cx, cy)) * z1 + (W / 2, H / 2) - self.F).T)
        self.nace['macro'] = np.minimum(self.nace['macro'], 1e9) * 0 + c(7) + .02 + .58 * (ra / 1101.0) ** .80 + self._mano(v.R['fase'].astype(int), r)

    @staticmethod
    def boca_abajo(P, A):
        """del cuadro del valle al vaso, en píxeles de la sala"""
        x, y = (P[:, 0] - 1200) / 1000, (P[:, 1] - 600) / 1000
        return (np.c_[np.ones(len(x)), x, y, x * x, x * y, y * y, x ** 3, x * x * y, x * y * y, y ** 3] @ A).astype(F32)

    def oscura(self, C, t, z, cx, cy):
        """lo que no ha salido, lo que va por el aire y lo que ya llegó"""
        if t > c(7, 5) + .95:
            return
        R, k = self.R, self.k
        u = np.clip((t - self.sale) / self.tarda, 0, 1)
        e = u * u * (3 - 2 * u)
        v = 6 * u * (1 - u) / self.tarda                                             # velocidad, en recorridos por segundo
        L = (R['L'] - (cx, cy)) * z + (W / 2, H / 2)
        cL = (self.cL - (cx, cy)) * z + (W / 2, H / 2)
        ce = self.cS + (cL - self.cS) * e[:, None]
        d = cL - self.cS
        la = np.hypot(*d.T)
        d = d / np.maximum(la, 1)[:, None]
        q = smooth(.05, .5, u) * smooth(.95, .5, u)                                    # en vuelo, el trazo se estira a lo largo de su rayo
        es = np.maximum(np.abs(1 - e * (1 + self.s)), .30)
        dS, dL = R['S'] - self.cS[k], L - cL[k]
        ini = R['ini'].astype(np.int64)
        j = np.arange(len(k)) - ini[k]
        f = (j / np.maximum(R['cnt'][k] - 1, 1) - .5)[:, None]
        ra = np.minimum(la * v * .045, 150.0)
        off = np.where((e < .5)[k][:, None], dS * es[k][:, None], dL * (es / self.s)[k][:, None])
        P = ce[k] + off * (1 - .9 * q[k])[:, None] + d[k] * f * (ra * q)[k][:, None]
        w = R['w0'] * EP.camino(c(7))[0] * es * (1 - .30 * q)
        w = np.where(self.cabe, w, w * (1 - e))
        viva = (w > .5) & (t < self.queda) & ~((u >= 1) & ~self.cabe)
        o = np.nonzero(viva)[0]
        o = o[np.argsort((u[o] > 0) * 1 + (u[o] >= 1) * 1, kind='stable')]                # abajo lo quieto, encima lo que vuela
        col = R['c0'] + (self.col - R['c0']) * smooth(.30, .75, e)[:, None]
        Q = MO.toma(dict(R, P=P.astype(F32), w0=w.astype(F32), w1=w.astype(F32), c0=col.astype(F32), c1=col.astype(F32)), o)
        dibuja(C, Q, 0, len(o), MO.diente(), SS, U)

    # ------------------------------------------------------------ la sala
    def nivel(self, C, n, z, cx, cy, t):
        (lx, ly), k = NIVEL.get(n, ((W / 2, H / 2), 1.0))
        zz = z / k
        h = self.nace.get(n)
        solo = h < t
        if n in self.margen and zz < 1:
            solo = solo & (self.margen[n] > 0) & (zz > self.cae[n])
        if not solo.any():
            return
        p = np.clip((t - h) / .13, 0, 1)
        self.v[n].pinta(C, zz, (cx - lx) * k + W / 2, (cy - ly) * k + H / 2, solo=solo, prog=(1 - (1 - p) ** 1.7).astype(F32))

    def anfitrion(self):
        q = [('ofrece', c(7)), ('ofrece', c(10, 0)), ('acerca', c(10, 5)), ('acerca', c(11, 3)), ('ofrece', c(11, 6)), ('ofrece', c(12, 1)), ('vuelve', c(12, 4)), ('vuelve', c(13, 0)), ('encoge', c(13, 2.4)), ('encoge', c(14))]
        self.A = PI.carga([f'{SAL}lo_{n}' for n, _ in q], [t for _, t in q])
        self.cam = camara_de(SAL + 'lo_ofrece')
        self.pz = gente_de(self.A)

    def pinta_anfitrion(self, C, t, z, cx, cy):
        cam = self.cam if z == 1 else tele(self.cam, z, cx, cy)
        hora = None
        if t < A1 + .5:
            def hora(reg):
                P = MO.centro(reg)
                x, y = (P[:, 0] - W / 2) / z + cx, (P[:, 1] - H / 2) / z + cy
                return entra(x, y) + np.array((-.06, .02, .09, .15, .20, .24, .27))[np.clip(reg['fase'].astype(int) - 1, 0, 6)] + .13 * CA.suerte(reg)
        CA.figura(C, self.A, t, cam, self.pz, mancha=.62, hora=hora)

    # ------------------------------------------------------------ la mula
    def mula_(self):
        q = [('alta', c(11, 6)), ('alta', c(12, 0)), ('baja', c(12, 1)), ('alta', c(12, 2)), ('baja', c(12, 3)), ('alta', c(12, 4)), ('baja', c(12, 5)), ('quieta', c(12, 6.4)), ('quieta', c(13, 1.2)), ('oreja', c(13, 1.5)),
             ('quieta', c(13, 1.9)), ('oreja', c(13, 2.3)), ('quieta', c(13, 2.8)), ('guina', c(13, 3.15)), ('quieta', c(13, 3.5)), ('quieta', c(14, 1))]
        self.M = PI.carga([f'{SAL}mu_{n}' for n, _ in q], [t for _, t in q])
        self.camM = camara_de(SAL + 'mu_quieta')
        J = np.load(MO.CACHE + 'lodge_i.npz')['I']
        y = np.mgrid[0:H, 0:W][0]
        self.hueco = ((J == 20) | ((J == 7) & (y < 619))).astype(F32)                      # por donde se ve la calle: la ventana, y la copa por encima del brandy
        # el cristal de la copa, que va por delante: el borde, las paredes y los brillos
        T = np.load(MO.CACHE + 'T_lodge.npy').astype(F32)
        import pinta_lodge as PL
        Tc = PL.objeto(SAL + 'lo_cuarto.exr')[0]
        dif = np.abs(lum(T) - lum(Tc)) > 20
        g = cv2.dilate((dif & (J == 7) & (y < 640)).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        v = self.v['lodge']
        x, y = np.clip(v.c[:, 0].astype(int), 0, W - 1), np.clip(v.c[:, 1].astype(int), 0, H - 1)
        self.cristal = g[y, x] & (y < 640) & (v.R['fase'] > 2)
        self.Ag, self.Mg = LENTE_A, hueco_copa()

    def anda(self, t):
        """cuánto le falta a la mula para llegar a su sitio, en metros"""
        return (PARA + 740 * float(1 - frena(c(11, 6.2), c(12, 6.2), t, 1.75))) / self.camM.f * 2.95

    def pinta_mula(self, C, t, z, cx, cy):
        dx = self.anda(t)
        o = self.camM
        cam = RA.CamaraB(W, H, o.o - (dx, 0, 0), o.mira - (dx, 0, 0), o.lente, o.corr)
        cz = cam if z == 1 else tele(cam, z, cx, cy)
        D = C.copy()
        reg, V, Z = self.M.en(t, cz)
        self.M.mancha(D, reg, .62)
        CA.da(D, reg, None)
        A = np.array([[z, 0, (W / 2 - cx * z) + (z - 1) / 2], [0, z, (H / 2 - cy * z) + (z - 1) / 2]], np.float64)
        m = self.hueco if z == 1 else cv2.warpAffine(self.hueco, A, (W, H), flags=cv2.INTER_LINEAR)
        T = self.M.debajo[0].astype(F32)
        self.silueta = cv2.resize(T, (W, H), interpolation=cv2.INTER_LINEAR) * m
        m = cv2.GaussianBlur(cv2.resize(m, (W * SS, H * SS), interpolation=cv2.INTER_LINEAR), (0, 0), .8)[..., None]
        C += (D - C) * m
        self.v['lodge'].pinta(C, z, cx, cy, solo=self.cristal)
        # y en el brandy, boca abajo, la misma mula
        if z < 1.6:
            q = (reg['w0'] > 5.5 * z)
            R = MO.toma(reg, q)
            P = (R['P'] - (W / 2, H / 2)) / z + (cx, cy)
            X = ((P[:, 0] - 960) / 1701.33 * 6.85 + 1.6) * 400
            Y = 1350 - (.86 + (760.03 - P[:, 1]) / 1701.33 * 6.85 + .4) * 400.2
            G = self.boca_abajo(np.stack([X, Y], 1), self.Ag)
            ce = np.add.reduceat(G, R['ini'].astype(np.int64)) / R['cnt'][:, None]
            i, j = np.clip(((ce[:, 1] - 699.4) * 6.4 + H / 2).astype(int), 0, H - 1), np.clip(((ce[:, 0] - 1138.9) * 6.4 + W / 2).astype(int), 0, W - 1)
            k = self.Mg[i, j] > 0
            R['P'] = ((G - (cx, cy)) * z + (W / 2, H / 2)).astype(F32)
            R['w0'] = R['w1'] = (R['w0'] * .21).astype(F32)
            l = lum(R['c0'])[:, None]
            R['c0'] = R['c1'] = np.clip((R['c0'] * .35 + l * .65) * (1.02, .66, .26) + (16, 9, 4), 0, 255).astype(F32)
            R = MO.toma(R, k)
            if len(R['cnt']):
                dibuja(C, R, 0, len(R['cnt']), MO.diente(), SS, U)

    def tapa(self, t):
        """lo que la mula tapa de lo escrito: pasa por delante"""
        return getattr(self, 'silueta', None) if c(11, 6) < t < c(12, 4) else None

    def lienzo(self, t):
        z, cx, cy = camara(t)
        if t < A1:
            C = self.papel.copy()
            if z < 2.6:
                self.nivel(C, 'lodge', z, cx, cy, t)
                self.pinta_anfitrion(C, t, z, cx, cy)
            if z < 6.4:
                self.nivel(C, 'media', z, cx, cy, t)
            self.nivel(C, 'macro', z, cx, cy, t)
            self.oscura(C, t, z, cx, cy)
        elif t <= E0:
            C = self.quieto.astype(F32)
            if t > c(11, 6):
                self.pinta_mula(C, t, 1, W / 2, H / 2)
            self.pinta_anfitrion(C, t, 1, W / 2, H / 2)
            C = MO.encuadra(C, cx / W, cy / H, z, grande=True).copy()
        else:                                                                            # al ojo
            C = self.papel.copy()
            if z < 9:
                self.v['lodge'].pinta(C, z, cx, cy)
                self.pinta_mula(C, t, z, cx, cy)
                if z < 3.2:
                    self.pinta_anfitrion(C, t, z, cx, cy)
            for n, a in (('mula5', 1.9), ('mula22', 7.5)):
                if z > a:
                    self.acerca(C, n, z, cx, cy, a)
        self.cart.pon(C, t)
        return C

    def acerca(self, C, n, z, cx, cy, a):
        """al revés que al alejarse: la pintura de más cerca crece desde el ojo hacia fuera"""
        (lx, ly), k = NIVEL[n]
        v = self.v[n]
        x, y = v.c.T
        o = (OJO - (lx, ly)) * k + (W / 2, H / 2)
        d = np.hypot((x - o[0]) / W, (y - o[1]) / H * 1.3)
        q = np.log(z / a) / np.log(k / a) * 1.25
        solo = (d + .16 * self.azar[n] - .05 * v.R['fase'] < q * 1.05) if q < 1.3 else np.ones(v.n, bool)
        if z < k:                                                                     # y su borde, redondo y roto, nunca el del papel
            solo = solo & (self.margen[n] > 0) & (np.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2)) < .98 + .88 * float(smooth(.87, 1.0, z / k)) - .38 * self.azar[n])
        if solo.any():
            v.pinta(C, z / k, (cx - PARA - lx) * k + W / 2, (cy - ly) * k + H / 2, solo=solo)


def quieto():
    """el anfitrión en su comedor, para la propuesta y para el README"""
    A = PI.carga([SAL + 'lo_ofrece'], [0.0])
    C = FO.cuadro('lodge').astype(F32)
    CA.figura(C, A, 0.0, camara_de(SAL + 'lo_ofrece'), gente_de(A), mancha=.62)
    return MO.acaba(MO.reduce2(C))
