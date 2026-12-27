"""esc_mosca.py — escena 4, «con una mosca» (compases 21–28).

Una sola toma, a plomo. La cámara cae sobre la mosca que se ha posado en la mesa; la mosca despega y, sin que ella cambie de tamaño, la madera se vuelve
glaciar: las mismas pinceladas, la misma veta. Las suyas se recolocan y son el «Yeti». Se sabe a qué altura vuela por lo lejos que va su sombra; aterrizar
es encontrarse con ella. Un mes de viajes, y el Dhampus Pass, donde se queda, entre banderas de oración.

Coordenadas del suelo: píxeles a 1/12 de los de la mesa, con el origen donde se posa la mosca (ver pinta_vuelo.py).
"""
import numpy as np
import cv2

import fondos as FO
import guion as GU
import migra as MG
import motor as MO
import mueve as MV
from base import F32, lum, mix, smooth
from capas import da
from mueve import arranca, frena, gesto, suave
from pinta_vuelo import GL, PS, SOL
from pintor import dibuja

SS, U, W, H = MO.SS, MO.U, MO.W, MO.H
c = GU.c
c_ = lambda *a: np.array(a, F32)
T0, T1 = c(21), c(28)
DESP, HIELO0 = c(21, 4), c(21, 5)                                                    # la mosca despega; el hielo empieza a correr
TOCA, PARA = c(24), c(24, 5)                                                         # los esquís tocan; el motor al ralentí
PICOS = (c(25, 2), c(25, 6), c(26, 3))                                               # tres viajes, tres acelerones
SALE = c(26, 4)
TOSE = (c(26, 6), c(27, 1), c(27, 2))
CAE = c(27, 3.2)
TAPA = (c(27, 3.7), c(27, 4.3), c(27, 5.2))
UNI = 264.0                                                                          # píxeles de suelo que mide la mosca, y el avión
MET = UNI / 10.2                                                                     # y los que mide un metro
MESA0 = np.array((1250.0, 540.0))                                                    # dónde está posada, con la mesa entera a la vista
PISTA = np.array((330.0, 190.0))
CHOQUE = np.array((3190.0, 96.0))
D_SOL = -SOL[:2] / SOL[2]                                                            # hacia dónde y cuánto cae la sombra, por unidad de altura
RUMBO0 = 10.0
BAND = np.array([(46, 74, 122), (236, 230, 214), (168, 52, 44), (92, 118, 70), (214, 168, 62)], F32)        # azul, blanco, rojo, verde, amarillo


def tramo(ts, xs):
    from scipy.interpolate import PchipInterpolator
    f = PchipInterpolator(ts, xs, axis=0)
    return lambda t: f(np.clip(t, ts[0], ts[-1]))


# ---------------------------------------------------------------- el vuelo
_v = np.array([(DESP, 0, 0, 0), (DESP + .30, 120, 22, 60), (35.95, 460, 74, 210), (36.45, 930, -60, 300), (36.90, 1170, -400, 330), (37.35, 920, -760, 330), (37.82, 330, -850, 320), (38.25, -420, -640, 260),
               (38.60, -860, -240, 170), (38.92, -840, 110, 66), (TOCA, -560, 186, 0), (TOCA + .35, -190, 192, 0), (TOCA + .75, 130, 191, 0), (PARA, 330, 190, 0)])
from scipy.interpolate import CubicSpline, PchipInterpolator
_x = CubicSpline(_v[:, 0], _v[:, 1:3], bc_type=((1, (260.0, 46.0)), (1, (0.0, 0.0))))
_h = PchipInterpolator(_v[:, 0], _v[:, 3])
_s = np.array([(SALE, 330, 190, 0), (SALE + .30, 640, 184, 0), (SALE + .60, 1260, 150, 120), (TOSE[1] - .08, 2060, 40, 300), (TOSE[2], 2560, 10, 210), (CAE - .10, 3000, 70, 40), (CAE, 3130, 90, 0), (CAE + .22, 3190, 96, 0)])
_xs = CubicSpline(_s[:, 0], _s[:, 1:3], bc_type=((1, (260.0, 0.0)), (1, (0.0, 0.0))))
_hs = PchipInterpolator(_s[:, 0], _s[:, 3])


def vuelo(t):
    """→ sitio (suelo), altura, rumbo (grados, 0 = a la derecha, crece hacia abajo), alabeo"""
    if t < DESP:
        return np.zeros(2), 0.0, RUMBO0, 0.0
    if t < PARA:
        p, h, f = _x(t), float(_h(t)), _x
    elif t < SALE:
        k = PARA + .10
        for i, q in enumerate(PICOS):
            va, vu = q - .34, q + .02                                                    # se va por la derecha, vuelve por la izquierda
            if t < va:
                return PISTA.copy(), 0.0, 0.0, 0.0
            if t < q:
                u = (t - va) / .34
                return PISTA + (2300 * u ** 2.3, -16 * u), 150 * max(0, u - .35) / .65, 0.0, 0.0
            if t < vu + .40:
                u = float(frena(vu, vu + .40, t, 2.6))
                return PISTA + (-2300 * (1 - u), 0), 130 * max(0, .5 - u) / .5, 0.0, 0.0
        return PISTA.copy(), 0.0, 0.0, 0.0
    else:
        q = min(t, CAE + .22)
        p, h, f = _xs(q), float(_hs(q)), _xs
        for a in TOSE:                                                                       # cada tos, un bache
            h += -70 * np.exp(-((t - a - .10) / .07) ** 2) * (t < CAE)
        h = max(h, 0.0)
    e = .02
    v0, v1 = (f(max(t - e, f.x[0])) - f(max(t - 2 * e, f.x[0]))), (f(min(t + 2 * e, f.x[-1])) - f(min(t + e, f.x[-1])))
    v = f(min(t + e, f.x[-1])) - f(max(t - e, f.x[0]))
    ru = np.degrees(np.arctan2(v[1], v[0])) if np.hypot(*v) > .8 else 0.0
    if t < DESP + .3:
        k = float(suave(DESP, DESP + .3, t))
        ru = RUMBO0 * (1 - k) + ru * k
    if t < DESP + 1.3 or t > TOCA - .25:
        pass
    g = (np.arctan2(v1[1], v1[0]) - np.arctan2(v0[1], v0[0]) + np.pi) % (2 * np.pi) - np.pi if np.hypot(*v0) > .8 and np.hypot(*v1) > .8 else 0.0
    al = np.clip(g / (3 * e) * 24, -48, 48) * min(1, h / 90)
    if t > CAE:
        u = float(frena(CAE, CAE + .26, t, 2.6))
        ru = 8 + 25 * u + 3 * np.exp(-9 * (t - CAE)) * np.sin(40 * (t - CAE))
        al = 13 * u
        h = 0.0
    elif t > SALE + .5:
        ru += 9 * sum(np.exp(-((t - a - .08) / .06) ** 2) * s for a, s in zip(TOSE, (1, -1, 1)))
    return np.asarray(p, float), h, float(ru), float(al)


# ---------------------------------------------------------------- la cámara
_cz = [(T0, np.log(1 / 12)), (T0 + .22, np.log(1 / 9.0)), (T0 + .62, np.log(.90)), (T0 + .84, np.log(1.60)), (DESP + .12, np.log(1.66)), (36.10, np.log(.98)), (36.9, np.log(.74)), (38.3, np.log(.72)), (TOCA, np.log(.94)), (PARA, np.log(1.04)),
       (PARA + .55, np.log(.80)), (SALE, np.log(.78)), (SALE + .62, np.log(.60)), (TOSE[1], np.log(.60)), (CAE - .05, np.log(.98)), (CAE + .3, np.log(1.06)), (T1 + .4, np.log(1.12))]
_z = tramo([a for a, _ in _cz], np.array([b for _, b in _cz]))


def camara(t):
    """→ aumento sobre el suelo, el punto del suelo que se mira y dónde cae en la pantalla"""
    z = float(np.exp(_z(t)))
    p, h, ru, al = vuelo(t)
    if t < DESP:                                                                          # cae sobre la mosca, que se va corriendo al centro
        k = float(suave(T0, T0 + .85, t))
        q = MESA0 + (np.array((1010.0, 600.0)) - MESA0) * k
        return z, np.zeros(2), q
    quieto = np.array((250.0, -190.0))
    a = float(suave(DESP, DESP + 1.1, t)) * (1 - float(suave(TOCA - .7, TOCA, t)))
    b = float(suave(PARA + .05, PARA + .75, t))
    sigue = p * (1 - .46 * a) + quieto * .46 * a
    sigue = sigue - np.array((215.0, 0)) * float(suave(TOCA - .7, TOCA + .2, t))                # lo escrito, a la izquierda; el avión, a la derecha
    ce = sigue + (np.array((430.0, 170.0)) - sigue) * b
    q = np.array((1010.0, 600.0)) + (np.array((960.0, 540.0)) - (1010.0, 600.0)) * float(suave(DESP, DESP + .9, t))
    if t >= SALE:
        k = float(suave(SALE + .02, SALE + .50, t))
        ade = np.array((190.0, 0)) * float(suave(SALE + .1, SALE + .6, t) * (1 - suave(CAE - .5, CAE + .1, t)))
        ce = np.array((430.0, 170.0)) * (1 - k) + (p + ade) * k
        q = np.array((960.0, 540.0)) + np.array((110.0, 26.0)) * float(suave(CAE - .5, CAE + .3, t))
    # que no se vea el borde del cuadro
    x0, x1 = GL['x0'] + 8, (GL['x0'] + GL['W'] - 8) if t < SALE else PS['x0'] + PS['W'] - 8
    y0, y1 = max(GL['y0'], PS['y0']) + 8, min(GL['y0'] + GL['H'], PS['y0'] + PS['H']) - 8
    if z > .55:
        ce = np.array((np.clip(ce[0], x0 + q[0] / z, x1 - (W - q[0]) / z), np.clip(ce[1], y0 + q[1] / z, y1 - (H - q[1]) / z)))
    return z, ce, q


def lleva(P, t):
    z, ce, q = camara(t)
    return (np.asarray(P, float) - ce) * z + q


class Mosca(MO.Escena):
    nombre = 'mosca'

    def __init__(self):
        super().__init__()
        r = self.r = np.random.default_rng(44)
        self.mesa = MV.Vista('mesa')
        g = np.load(MO.CACHE + 'corro.npz')
        R = {a: g[a] for a in g.files if a != 've'}
        R['w1'], R['c1'] = R['w0'], R['c0']
        self.cop = MV.Vista(MO.toma(R, g['ve']))
        gl = FO.trazos('glaciar')
        self.cw = gl.pop('cw')
        self.gl = MV.Vista(gl)
        self.gp = self.gl.c + c_(GL['x0'], GL['y0'])                                       # el sitio de cada trazo en el suelo
        d = np.hypot(*(self.gp - (90, 14)).T)
        self.az = r.random(self.gl.n).astype(F32)
        self.vira_ = HIELO0 + (d / 1650.0) ** .86 + .15 * self.az                             # cuándo se hiela cada pincelada
        self.lejos = d
        e = np.hypot((self.gp[:, 0]) / 1.5, self.gp[:, 1])
        self.asoma_ = T0 + .26 + .22 * smooth(0, 700, e) + .16 * r.random(self.gl.n)         # al caer, la fibra fina va saliendo desde la mosca
        self.asoma_ += .30 * (r.random(self.gl.n) > smooth(10, 330, self.gl.c[:, 0]))                       # y el borde izquierdo del cuadro llega a mechones: no hay raya
        self.K = {n: np.load(f'{MO.CACHE}{f}.npy', mmap_mode='r') for n, f in (('nieve', 'v_glaciar'), ('madera', 'v_glmad'), ('paso', 'v_paso'))}
        self.T = {n: np.load(f'{MO.CACHE}{f}.npy', mmap_mode='r') for n, f in (('nieve', 'T_glaciar'), ('madera', 'T_madera'), ('paso', 'T_paso'))}
        self.v = {k: self.calco(k) for k in ('mosca_p0', 'mosca_f0', 'mosca_f1', 'mosca_v0', 'mosca_v1', 'mosca_v2', 'yeti_a0', 'yeti_q0')}
        self.patas_()
        self.nace_yeti()
        self.campo_()
        self.paso_()
        self.papel = np.empty((H * SS, W * SS, 3), F32)
        self.papel[:] = c_(70, 44, 28)
        self.car = MV.Cartela(4, c(21, 1), c(22, 5.5))

    # ------------------------------------------------------------ calcos
    @staticmethod
    def calco(n):
        d = np.load(f'{MO.CACHE}vo_{n}.npz')
        R = {k: d[k] for k in d.files}
        R['m'] = np.add.reduceat(R['P'], R['ini'].astype(np.int64)) / R['cnt'][:, None]
        return R

    def patas_(self):
        """al frotarse solo se mueven las patas de delante: el cuerpo es siempre el mismo"""
        p = self.v['mosca_p0']
        de = lambda R: (R['pieza'] == 3) & (R['m'][:, 0] > .255) & (np.abs(R['m'][:, 1]) < .34)
        self.cuerpo = MO.toma(p, ~de(p))
        self.pat = {'p0': MO.toma(p, de(p))}
        for k in ('f0', 'f1'):
            R = self.v['mosca_' + k]
            self.pat[k] = MO.toma(R, de(R))

    def pose(self, t):
        """los trazos de la mosca, en sus unidades"""
        if t < DESP - .10:
            fr = [(T0 + .30, T0 + .64), (T0 + .72, DESP - .12)]
            k = 'p0'
            for a, b in fr:
                if a <= t < b:
                    k = ('f0', 'f1')[int((t - a) * 15) % 2]
            return [self.cuerpo, self.pat[k]]
        return [self.v['mosca_' + ('v0', 'v1', 'v2', 'v1')[int((t - DESP + .10) * 30 + 1e-3) % 4]]]

    @staticmethod
    def calca(R, xy, s, ru, al=0.0, col=None, tinte=None, prog=None, wmin=.5, ancho=1.0):
        """un calco en pantalla: s = píxeles por unidad, ru = rumbo, al = alabeo (estrecha las alas)"""
        q = R['w0'] * s * ancho > wmin
        if not q.all():
            R = MO.toma(R, q)
        a = np.radians(ru)
        P = R['P'] * c_(1, np.cos(np.radians(al)))
        M = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]], F32)
        o = dict(R, P=(P @ M * F32(s) + np.asarray(xy, F32)).astype(F32), w0=(R['w0'] * s * ancho).astype(F32))
        o['w1'] = o['w0']
        if col is not None:
            o['c0'] = col
        if tinte is not None:
            o['c0'] = np.clip(tinte(o), 0, 255).astype(F32)
        o['c1'] = o['c0']
        return o

    def color_suelo(self, P, t):
        """el color de lo que hay debajo, para que la sombra sea sombra de algo"""
        z, ce, q = camara(t)
        g = (P - q) / z + ce
        o = np.empty((len(g), 3), F32)
        for n, G in (('madera', GL), ('nieve', GL), ('paso', PS)):
            i, j = np.clip((g[:, 1] - G['y0']).astype(int), 0, G['H'] - 1), np.clip((g[:, 0] - G['x0']).astype(int), 0, G['W'] - 1)
            if n == 'madera':
                m = np.ones(len(g), bool) if t < DESP + 2.6 else np.zeros(len(g), bool)
            elif n == 'nieve':
                m = (np.hypot(*(g - (90, 14)).T) < self.radio(t)) & (g[:, 0] < 2100)
            else:
                m = g[:, 0] >= 2100
            if m.any():
                k = c_(.30, .27, .27) if n == 'madera' else c_(.36, .44, .60)
                o[m] = np.asarray(self.T[n])[i[m], j[m]].astype(F32) * k if n == 'madera' else mix(np.asarray(self.T[n])[i[m], j[m]].astype(F32) * k, c_(62, 78, 116), .45)
        return o

    @staticmethod
    def radio(t):
        return 1650.0 * max(t - HIELO0 - .10, 0) ** (1 / .86) if t > HIELO0 else 0.0

    # ------------------------------------------------------------ el suelo
    def llano(self, n, t):
        """un cuadro ya pintado, visto por la cámara"""
        G = GL if n != 'paso' else PS
        z, ce, q = camara(t)
        x0, y0 = ce[0] - q[0] / z - G['x0'], ce[1] - q[1] / z - G['y0']                       # esquina de la pantalla, en píxeles del cuadro
        K = self.K[n]
        a0, a1 = int(np.clip(np.floor(x0 * SS) - 4, 0, K.shape[1] - 2)), int(np.clip(np.ceil((x0 + W / z) * SS) + 4, 2, K.shape[1]))
        b0, b1 = int(np.clip(np.floor(y0 * SS) - 4, 0, K.shape[0] - 2)), int(np.clip(np.ceil((y0 + H / z) * SS) + 4, 2, K.shape[0]))
        s = np.asarray(K[b0:b1, a0:a1])
        M = np.array([[1 / z, 0, x0 * SS - a0], [0, 1 / z, y0 * SS - b0]], np.float64)
        return cv2.warpAffine(s, M, (W * SS, H * SS), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE).astype(F32)

    def suelo(self, C, t):
        z, ce, q = camara(t)
        o = ce - (GL['x0'], GL['y0'])
        if t < T0 + .70:                                                                       # la mesa, y las copas que se salen del cuadro
            zm = z * 12
            if zm < 14:
                self.mesa.pinta(C, zm, *MESA0, px=q[0], py=q[1])
                self.cop.pinta(C, zm, *MESA0, px=q[0], py=q[1])
        if (z > 1.02 and t < DESP + 1.2) or t < T0 + .70:
            s = self.asoma_ < t if t < T0 + .70 else None
            if s is None or s.any():
                f = smooth(self.vira_ - .02, self.vira_ + .16, t).astype(F32)
                self.gl.pinta(C, z, *o, px=q[0], py=q[1], solo=s, tinte=lambda R: self.hiela(R, f), prog=None if s is None else np.clip((t - self.asoma_) / .10, 0, 1).astype(F32))
            return C
        hecho, nada = t > self.vira_.max() + .2, t < HIELO0
        C[:] = self.llano('madera' if nada else 'nieve', t)
        if not hecho and not nada:
            Y, X = np.mgrid[0:H * SS:2, 0:W * SS:2].astype(F32) / SS
            d = np.hypot((X - q[0]) / z + ce[0] - 90, (Y - q[1]) / z + ce[1] - 14)
            r = self.radio(t)
            m = cv2.resize(smooth(r + 30, r - 30, d + 60 * (self.grano() - .5)).astype(F32), (W * SS, H * SS), interpolation=cv2.INTER_LINEAR)[..., None]
            if m.min() < 1:
                M_ = self.llano('madera', t)
                C += (M_ - C) * (1 - m)
            f = np.clip((t - self.vira_ + .06) / .26, 0, 1).astype(F32)
            s = (f > 0) & (f < 1)
            if s.any():
                R = self.gl.ve(z, *o, px=q[0], py=q[1], solo=s)
                if len(R['cnt']):
                    u = f[R['cual']]
                    d = self.gp[R['cual']] - (90, 14)
                    d = d / np.maximum(np.hypot(*d.T), 1)[:, None]
                    R['P'] = R['P'] + np.repeat(d * (30 * z * np.sin(np.pi * u) * (.4 + self.az[R['cual']]))[:, None], R['cnt'], 0).astype(F32)     # el rebufo los levanta
                    R['w0'] = R['w1'] = (R['w0'] * (1 + .7 * np.sin(np.pi * u))).astype(F32)
                    R['c0'] = R['c1'] = np.clip(self.hiela(R, smooth(.25, .6, f)), 0, 255).astype(F32)
                    dibuja(C, R, 0, len(R['cnt']), MO.diente(), SS, U)
        if q[0] + (1750 - ce[0]) * z < W + 40:                                                   # la arista: detrás está el collado
            B = self.llano('paso', t)
            X = ((np.arange(W * SS, dtype=F32) / SS - q[0]) / z + ce[0])[None]
            m = smooth(-60, 60, X - 2010 + 170 * (cv2.resize(self.grano(), (W * SS, H * SS)) - .5))[..., None].astype(F32)
            C += (B - C) * m
        return C

    _g = None

    def grano(self):
        if self._g is None:
            r = np.random.default_rng(5)
            a = cv2.resize(r.random((H // 5, W // 26)).astype(F32), (W, H), interpolation=cv2.INTER_CUBIC)
            self._g = np.clip(.5 + (a - .5) * .9 + (r.random((H, W)).astype(F32) - .5) * .5, 0, 1).astype(F32)
        return self._g

    def hiela(self, R, f):
        i = R['cual']
        a, b, u = self.cw[i], self.gl.R['c0'][i], f[i][:, None]
        m = c_(214, 190, 160) + (a - 120) * .3                                                     # de la madera a la nieve se pasa por la paja, no por el gris
        return np.where(u < .5, a + (m - a) * (u * 2), m + (b - m) * (u * 2 - 1))

    # ------------------------------------------------------------ la mosca y el avión
    def nace_yeti(self):
        """a cada pincelada del avión le toca una de la mosca"""
        A = self.v['mosca_v1']
        B = self.v['yeti_a0']
        PA, PB = MG.estira(A), MG.estira(B)
        s = 380.0
        i = MG.parejas(PA * s + 960, dict(A, w0=A['w0'] * s), PB * s + 960, dict(B, w0=B['w0'] * s), 3, .16, sitio=2.4, luz=.5)
        self.ma = (PA[i], PB, A['w0'][i], A['c0'][i])
        d = np.abs(PB.mean(1)[:, 1])
        self.ma_t = HIELO0 + .02 + .34 * np.clip(d / .75, 0, 1) + .12 * self.r.random(len(PB)) + .10 * (B['pieza'] == 3)                 # del cuerpo a la punta de las alas

    def tamano(self, t):
        z, _, _ = camara(t)
        p, h, ru, al = vuelo(t)
        return UNI * z * (1 + h / 2100.0)

    def aparato(self, C, t):
        """la mosca hasta que despega; después, el avión. Y su sombra, siempre donde le toca"""
        z, ce, q = camara(t)
        p, h, ru, al = vuelo(t)
        xy = (p - ce) * z + q
        s = self.tamano(t)
        if t < DESP:
            h += 14.0 / 1.0 * .55
        else:
            h += 7.7
        so = xy + D_SOL * h * z
        # sobre qué se pinta
        if t < HIELO0:
            capas = self.pose(t)
        else:
            u = np.clip((t - self.ma_t) / .34, 0, 1)
            if (u < 1).any():
                PA, PB, wa, ca = self.ma
                u = (u * u * (3 - 2 * u))
                P = MG.viaje(PA, PB, u, centro=(0, 0), arco=.35)
                B = self.v['yeti_a0']
                R = MG.junta(P, B, np.maximum(wa * (1 - u) + B['w0'] * u, 0) * (1 + .6 * np.sin(np.pi * u)), ca + (B['c0'] - ca) * smooth(.3, .8, u)[:, None])
                capas = [R]
            else:
                capas = [self.v['yeti_a0' if t < CAE else 'yeti_q0']]
        for R in capas:
            o = self.calca(R, so, s / (1 + max(h - 7.7, 0) / 2100.0), ru, al, wmin=.9, ancho=1.25)
            n = len(o['cnt'])
            o['c0'] = o['c1'] = np.clip(self.color_suelo(MO.centro(o), t) * (1 + .16 * (self.az[:n, None] - .5)), 0, 255).astype(F32) if n <= self.gl.n else o['c0']
            o['seco'] = np.full(n, .55, F32)
            da(C, o)
        if t >= CAE:
            return self.roto(C, t, xy, s, ru, al)
        if t > HIELO0 + .5:
            self.helice(C, t, xy, s, ru, 0)
        for R in capas:
            lado = None
            if abs(al) > 1 and t > HIELO0:                                                              # el ala que se levanta coge luz
                k = np.sign(al) * min(abs(al) / 48, 1) * .16
                m = R['m'][:, 1] if 'm' in R else MO.centro(R)[:, 1]
                lado = R['c0'] * (1 + k * np.clip(m / .5, -1, 1))[:, None]
            da(C, self.calca(R, xy, s, ru, al, col=None if lado is None else np.clip(lado, 0, 255).astype(F32)))
        if t > HIELO0 + .3:
            self.helice(C, t, xy, s, ru, 1)
        return C

    def helice(self, C, t, xy, s, ru, capa):
        """de canto, la hélice es una raya que parpadea"""
        k = int(round(t * 30))
        a = np.radians(ru)
        M = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        L = .125 * (1.0 if capa == 0 else abs(np.cos(k * 1.9)) * .8 + .2)
        x = .512
        P = np.array([[(x, -L), (x + .004, 0), (x, L)]]) @ M * s + xy
        da(C, MO.registro(P, (.020 if capa == 0 else .013) * s, c_(206, 206, 200) if capa == 0 else c_(60, 56, 58), np.array([k * 77 + capa], np.uint32), .95 if capa == 0 else .5))

    # ------------------------------------------------------------ el mes: huellas, tiendas y hombres
    def campo_(self):
        r = np.random.default_rng(17)
        #           x, y, giro, viaje en que llega, color
        TI = [(700, 505, 14, 0, (172, 140, 88)), (900, 610, -8, 1, (136, 84, 66)), (560, 660, 32, 1, (108, 112, 84)), (1130, 520, 6, 2, (164, 134, 90)), (1100, 740, -22, 2, (104, 110, 86)), (790, 790, 10, 2, (170, 160, 136))]
        self.tie = TI
        self.caj = []
        for v, n, x0, y0 in ((0, 7, 470, 420), (1, 12, 620, 430), (2, 17, 860, 425)):
            for _ in range(n):
                self.caj.append((x0 + r.normal(0, 58), y0 + r.normal(0, 20), r.uniform(-60, 60), v, r.uniform(11, 19), r.uniform(8, 12), [(128, 92, 58), (150, 112, 70), (92, 98, 76), (70, 66, 70), (160, 60, 46)][r.integers(5)]))
        self.caj.sort(key=lambda q: q[1])
        #  hombres: camino (del avión al campo, dando vueltas por él, y cuesta arriba hacia el collado), viaje, color, fase
        ida = [np.array([(350, 300), (430, 400), (620, 470), (820, 560)]), np.array([(300, 300), (360, 430), (520, 560), (610, 700)]), np.array([(400, 290), (560, 390), (860, 470), (1090, 610)])]
        sube = [np.array([(1000, 470), (1230, 380), (1480, 250), (1790, 60)]), np.array([(1150, 640), (1330, 470), (1560, 290), (1850, 60)])]
        self.hom = []
        col = [(168, 58, 46), (196, 150, 74), (72, 84, 100), (128, 134, 88), (150, 92, 60), (60, 62, 74)]
        for i in range(19):
            v = (0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2)[i]
            su = i % 5 in (3, 4) and v > 0
            cam = (sube if su else ida)[i % (2 if su else 3)] + r.normal(0, 26, 2)
            self.hom.append((cam, v, col[i % 6], (i * .618) % 1, r.integers(6), su))
        g = np.load(MO.CACHE + 'sombras.npz')
        self.som = [(g[f'P{i}'], g[f'w{i}']) for i in range(6)]

    @staticmethod
    def dia(t):
        """el sol de cada uno de los tres días: ángulo y largo de las sombras, y cuánta luz queda"""
        ba = np.degrees(np.arctan2(D_SOL[1], D_SOL[0]))
        la = float(np.hypot(*D_SOL))
        a0, a1 = PARA + .28, SALE - .02
        if t < a0 or t > a1:
            return ba, la, 1.0
        n = 3
        u = (t - a0) / (a1 - a0) * n
        e = u % 1
        k = .5 + e if e < .5 else e - .5                                                         # empieza y acaba a la hora en que aterrizó
        x = 2 * k - 1
        return ba + 62 * (x if e < .5 else x), la * (1 + .9 * x * x), 1 - .62 * float(np.exp(-((e - .5) / .13) ** 2))

    def llega(self, v):
        return PARA + .16 if v == 0 else PICOS[v - 1] + .34 if v else 0

    def huellas(self, C, t):
        if t < TOCA:
            return
        z, ce, q = camara(t)
        L = lambda P: (np.asarray(P, float) - ce) * z + q
        tono = lambda P, k: self.color_suelo(L(P), t) * k
        rr = np.random.default_rng(8)
        viajes = [(TOCA, 0)] + [(p, i + 1) for i, p in enumerate(PICOS)]
        for a, i in viajes:
            if t < a:
                break
            x1 = vuelo(min(t, a + (PARA - TOCA if i == 0 else .44)))[0][0]
            x0 = -560 if i == 0 else -1200
            y0 = (0, 7, -9, 4)[i]
            for s in (-1, 1):
                xs = np.linspace(x0 + s * 6, max(x1, x0 + 30), 13)
                P = np.stack([xs, PISTA[1] + s * .149 * UNI + y0 + 2.2 * np.sin(xs / 170 + i)], -1)
                n = 12
                S = np.stack([P[:-1], .5 * (P[:-1] + P[1:]), P[1:]], 1)
                da(C, MO.registro(L(S), 10.5 * z, np.clip(tono(S[:, 1], 1.45), 0, 255), rr.integers(0, 2 ** 31, n).astype(np.uint32), .62))
                da(C, MO.registro(L(S + (0, -5.0)), 2.6 * z, c_(250, 244, 230), rr.integers(0, 2 ** 31, n).astype(np.uint32), .80))
        # y las que se van por la derecha
        for i, a in enumerate(PICOS):
            if t > a - .30:
                x1 = min(vuelo(min(t, a - .16))[0][0], 1100)
                if x1 > 380:
                    for s in (-1, 1):
                        xs = np.linspace(330, x1, 7)
                        P = np.stack([xs, PISTA[1] + s * .149 * UNI + (3, -5, 8)[i] + 2 * np.sin(xs / 120)], -1)
                        S = np.stack([P[:-1], .5 * (P[:-1] + P[1:]), P[1:]], 1)
                        da(C, MO.registro(L(S), 7.5 * z, np.clip(tono(S[:, 1], 1.45), 0, 255), rr.integers(0, 2 ** 31, 6).astype(np.uint32), .7))
        # senderos de botas
        for j, (cam, v, _, fa, _, su) in enumerate(self.hom):
            a = self.llega(v)
            if t < a:
                continue
            f = tramo([0, .33, .66, 1], cam)
            u = float(np.clip((t - a) / .9, 0, 1))
            n = max(int(26 * u), 1)
            Q = np.array([f(x) for x in np.linspace(0, u, n * 6 + 1)])
            S = np.stack([Q[0:-3:3], Q[1:-2:3], Q[2:-1:3]], 1)                                               # pisadas, no un hilo
            S = S + rr.normal(0, 2.6, (len(S), 1, 2))
            da(C, MO.registro(L(S), rr.uniform(4.0, 8.5, len(S)) * z, np.clip(tono(S[:, 1], 1.55), 0, 255), rr.integers(0, 2 ** 31, len(S)).astype(np.uint32), .86))

    def campo(self, C, t):
        if t < PARA:
            return
        z, ce, q = camara(t)
        L = lambda P: (np.asarray(P, float) - ce) * z + q
        an, la, _ = self.dia(t)
        d = np.array((np.cos(np.radians(an)), np.sin(np.radians(an)))) * la
        rr = np.random.default_rng(9)
        so = lambda P: self.color_suelo(P, t)
        # sombras de cajas y tiendas
        for x, y, g, v, a, b, col in self.caj:
            u = (t - self.llega(v) - .02 * (x % 7)) / .12
            sm = rr.integers(0, 2 ** 31, 8).astype(np.uint32)
            if u <= 0:
                continue
            o = np.array((x, y))
            ca = np.array((np.cos(np.radians(g)), np.sin(np.radians(g)))) * a / 2
            nn = np.array((-ca[1], ca[0])) / (a / 2)
            hh = 12.0
            P = np.array([[o + ca * k, o + ca * k + d * hh * .5, o + ca * k + d * hh] for k in (-.8, 0, .8)])
            R = MO.registro(L(P), b * .8 * z, 0, sm[:3], .45)
            R['c0'] = R['c1'] = so(L(P)[:, 1])
            da(C, R)
            P = np.array([[o - ca + nn * k, o + nn * k, o + ca + nn * k] for k in (-b * .25, b * .25)])
            da(C, MO.registro(L(P), b * .62 * z, np.clip(np.array([1.25, .92])[:, None] * c_(*col), 0, 255), sm[3:5], .35))
            da(C, MO.registro(L(P[:1] - nn * b * .22), 1.7 * z, np.clip(c_(*col) * 1.5 + 40, 0, 255), sm[5:6], .5))
        for x, y, g, v, col in self.tie:
            u = np.clip((t - self.llega(v) - .05) / .30, 0, 1)
            sm = rr.integers(0, 2 ** 31, 90).astype(np.uint32)
            if u <= 0:
                continue
            self.tienda(C, L, so, z, np.array((x, y), float), g, c_(*col), d, u, sm)

    def tienda(self, C, L, so, z, o, g, col, d, u, sm):
        """de dos aguas, vista desde arriba: la cumbrera, una falda al sol y otra en sombra, los vientos y su sombra"""
        a = np.array((np.cos(np.radians(g)), np.sin(np.radians(g))))
        n = np.array((-a[1], a[0]))
        la, an, al = 36.0, 25.0, 34.0
        P, w = [], 6.5
        for k in np.linspace(-.92, .92, 9):                                                              # la sombra: de cada punto de la cumbrera, hacia donde se va el sol
            P.append([o + a * la * k, o + a * la * k + d * al * .5, o + a * la * k * .97 + d * al])
        P = np.array(P)
        R = MO.registro(L(P), 9.5 * z, 0, sm[:9], .40)
        R['c0'] = R['c1'] = so(L(P)[:, 1])
        da(C, R)
        for i, s in enumerate((-1, 1)):
            luz = float(np.clip(.98 - .62 * (n * s) @ (d / np.hypot(*d)), .42, 1.16))
            m = 8
            ks = np.linspace(-.94, .94, m)
            F = np.array([[o + a * la * k + n * s * an * .02, o + a * la * (k * 1.02) + n * s * an * .5, o + a * la * (k * 1.05) + n * s * an] for k in ks])
            q = np.arange(m) < u * m + .5
            v = 1 + .12 * np.sin(np.arange(m) * 2.4 + s)
            da(C, MO.registro(L(F[q]), 10.5 * z, np.clip(col * luz * v[q][:, None], 0, 255), sm[10 + 10 * i:10 + 10 * i + m][q], .38))
        if u > .6:
            da(C, MO.registro(L(np.array([[o - a * la * 1.02, o, o + a * la * 1.02]])), 2.6 * z, np.clip(col * 1.5 + 30, 0, 255), sm[40:41], .4))
            V_ = np.array([[o + a * la * i + n * s * an, o + a * la * i * 1.2 + n * s * an * 1.35, o + a * la * i * 1.4 + n * s * an * 1.7] for i in (-1, 1) for s in (-1, 1)])
            da(C, MO.registro(L(V_), 1.3 * z, c_(70, 64, 66), sm[42:46], .5))

    def hombres(self, C, t):
        if t < PARA + .1 or t > CAE - .3:
            return
        z, ce, q = camara(t)
        L = lambda P: (np.asarray(P, float) - ce) * z + q
        an, la, _ = self.dia(t)
        te = np.floor(t * 10) / 10                                                                       # a saltos, como se ve un mes deprisa
        for j, (cam, v, col, fa, k, su) in enumerate(self.hom):
            a = self.llega(v) + .04
            if t < a:
                continue
            f = tramo([0, .33, .66, 1], cam)
            u = (fa * .55 + (te - a) * (.36 if su else .42)) % 1.0
            p, p2 = f(u), f(min(u + .03, 1))
            ru = np.arctan2(*(p2 - p)[::-1])
            paso = 1 if int(te * 10 + j) % 2 else -1
            self.hombre(C, L, p, ru, z, col, an, la, k, paso, j, t, not (j % 4 == 1))

    def hombre(self, C, L, p, ru, z, col, an, la, k, paso, j, t, carga=True):
        """1,75 m de hombre visto desde arriba: hombros, gorro, mochila… y toda su figura en la sombra"""
        m = MET * 1.12
        a = np.radians(an)
        P, w = self.som[(k + (paso > 0) * 3) % 6]
        S = np.stack([P[..., 0] * la * .92, P[..., 1] * (1 if np.cos(ru - a - np.pi / 2) > 0 else -1)], -1) @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) * m + p
        q = w * m * z > .5
        X = L(S)[q]
        R = MO.registro(X, w[q] * m * z * 1.25, 0, (np.arange(q.sum()) * 97 + j * 1009).astype(np.uint32), .45)
        R['c0'] = R['c1'] = self.color_suelo(X[:, 1], t)
        da(C, R)
        c_o = c_(*col)
        B = [((-.02, -.10), (.20 * paso, -.10), .15, (44, 40, 44)), ((-.02, .10), (-.20 * paso, .10), .15, (44, 40, 44)), ((.02, -.25), (.02, .25), .30, c_o * .72), ((.05, -.25), (.22, -.20), .12, c_o * .6), ((.05, .25), (.22, .20), .12, c_o * .6), ((-.02, -.20), (-.02, .12), .14, c_o * 1.35 + 16)]
        if carga:
            B += [((-.26, -.19), (-.26, .19), .34, (112, 92, 62)), ((-.30, -.17), (-.30, .10), .12, (176, 150, 104))]
        B += [((.05, -.03), (.09, .03), .25, (70, 50, 42)), ((.04, -.05), (.06, .02), .13, (188, 170, 146))]
        M = np.array([[np.cos(ru), np.sin(ru)], [-np.sin(ru), np.cos(ru)]])
        Q = np.array([[b[0], np.mean([b[0], b[1]], 0), b[1]] for b in B]) @ M * m + p
        da(C, MO.registro(L(Q), np.array([b[2] for b in B]) * m * z, np.clip(np.array([b[3] for b in B], F32), 0, 255), (np.arange(len(B)) * 31 + j * 77).astype(np.uint32), .30))

    # ------------------------------------------------------------ el Dhampus Pass
    def paso_(self):
        r = np.random.default_rng(23)
        n = 260
        self.sal = dict(a=r.uniform(-np.pi, np.pi, n), v=r.gamma(2.2, 62, n), w=r.uniform(3, 15, n), t=r.uniform(0, .07, n), l=r.uniform(.25, .8, n), b=r.random(n))
        # las cuerdas de banderas: de dónde a dónde (respecto al avión), cuándo salen y cuántas banderas
        self.cu = [(np.array((-.30, -.02)) * UNI, np.array((-470, 250)), TAPA[0], 13), (np.array((-.44, -.05)) * UNI, np.array((-330, -330)), TAPA[1], 12), (np.array((.36, .05)) * UNI, np.array((430, 300)), TAPA[1] + .10, 12),
                   (np.array((.10, -.72)) * UNI, np.array((330, -400)), TAPA[2], 12), (np.array((-.10, .70)) * UNI, np.array((-90, 470)), TAPA[2] + .08, 11)]

    def rebufo(self, C, t):
        """la nieve que levanta: al tocar, al frenar y al caer"""
        z, ce, q = camara(t)
        L = lambda P: (np.asarray(P, float) - ce) * z + q
        for a, dur, k in [(TOCA, 1.0, 1.0)] + [(p - .34, .30, .8) for p in PICOS] + [(p + .14, .30, .8) for p in PICOS] + [(SALE, .4, 1.0)]:
            if not a <= t < a + dur + .25:
                continue
            r = np.random.default_rng(int(a * 100))
            n = 230
            t0 = a + r.random(n) * dur
            e = (t - t0) / .24
            v = (e > 0) & (e < 1)
            if not v.any():
                continue
            P = np.array([vuelo(x)[0] for x in t0[v]])
            e = e[v][:, None]
            m = v.sum()
            la = np.sign(r.random(n)[v] - .5)
            o = P + np.c_[r.uniform(-60, 40, n)[v], la * r.uniform(30, 56, n)[v]]
            d = np.c_[r.uniform(-90, -10, n)[v], la * r.uniform(8, 70, n)[v]] * k
            A, B = o + d * frena(0, 1, e, 2), o + d * frena(0, 1, np.maximum(e - .22, 0), 2)
            da(C, MO.registro(L(np.stack([B, .5 * (A + B), A], 1)), r.uniform(4, 15, n)[v] * (1 - e[:, 0]) ** .5 * z, c_(250, 246, 236) - r.random((n, 1))[v] * c_(46, 34, 18), r.integers(0, 2 ** 31, n)[v].astype(np.uint32), .72))

    def humo(self, C, t):
        z, ce, q = camara(t)
        for i, a in enumerate(TOSE):
            if not a <= t < a + .75:
                continue
            p, h, ru, al = vuelo(a)
            r = np.random.default_rng(70 + i)
            n = 46 + 20 * i
            bo = r.integers(0, 4, n)                                                              # cuatro borlas, cada una con su rizo
            cb = np.c_[r.uniform(-10, 46, 4), r.uniform(-26, 26, 4)] * (1 + .35 * i)
            e = np.clip((t - a - .05 * bo - r.random(n) * .08) / .60, 0, 1)
            v = (e > 0) & (e < 1)
            if not v.any():
                continue
            g = np.radians(ru)
            f_ = np.array((np.cos(g), np.sin(g)))
            o = p + f_ * UNI * .42 + cb[bo][:, :1] * f_ + cb[bo][:, 1:] * np.array((-f_[1], f_[0])) + f_ * 190 * frena(0, 1, e, 2)[:, None]
            an, ra = r.uniform(0, 6.28, n), r.uniform(5, 25, n) * (.5 + 1.25 * frena(0, 1, e, 2.2)) * (1 + .25 * i)
            gi = r.choice((-1, 1), n) * r.uniform(.5, 1.5, n)
            X = np.stack([o + np.c_[np.cos(an + gi * k), np.sin(an + gi * k)] * (ra * (1 + .25 * k))[:, None] for k in (-.7, 0, .7)], 1)
            X = (X - ce) * z + q
            da(C, MO.registro(X[v], (r.uniform(7, 21, n) * (1 - e ** 1.6))[v] * z, (c_(66, 58, 60) + r.random((n, 1)) ** 2 * 74)[v], r.integers(0, 2 ** 31, n)[v].astype(np.uint32), .88))

    def roto(self, C, t, xy, s, ru, al):
        """de morro en la nieve, con un ala vencida"""
        R = self.v['yeti_q0']
        u = float(frena(CAE, CAE + .24, t, 3))
        m = R['m']
        ala = (R['pieza'] == 3) & (m[:, 1] < -.35) & (m[:, 0] > -.2)
        for sel, g in ((~ala, 0.0), (ala, -15.0 * u)):
            o = MO.toma(R, sel)
            if g:
                e = np.array((.05, -.35))
                a = np.radians(g)
                o['P'] = ((o['P'] - e) @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) * (1, 1 - .10 * u) + e).astype(F32)
            da(C, self.calca(o, xy, s, ru, al))
        # la nieve que le cae encima se queda
        z, ce, q = camara(t)
        r = np.random.default_rng(91)
        n = 60
        P = np.c_[np.r_[r.normal(.47, .06, 40), r.normal(.02, .12, 20)], np.r_[r.normal(0, .07, 40), r.uniform(-.72, -.45, 20)]]
        d = np.c_[r.uniform(.02, .05, n), r.normal(0, .012, n)]
        a = np.radians(ru)
        M = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        X = np.stack([P - d, P, P + d], 1) @ M * s + xy
        v = np.arange(n) % 40 < 40 * frena(CAE + .06, CAE + .5, t, 1.6)
        if v.any():
            da(C, MO.registro(X[v], r.uniform(.016, .034, n)[v] * s, c_(246, 240, 226) - r.random((n, 1))[v] * c_(70, 56, 34), r.integers(0, 2 ** 31, n)[v].astype(np.uint32), .55))
        return C

    def estalla(self, C, t):
        """el golpe, blando: una nube de nieve que se abre y se posa, y los terrones que se quedan"""
        if t < CAE:
            return
        z, ce, o = camara(t)
        r = np.random.default_rng(93)
        ro = CHOQUE + (92, 24)
        n = 90                                                                                       # los terrones, con su sombra
        an, di = r.uniform(-np.pi, np.pi, n), 26 + r.gamma(1.6, 40, n)
        e = np.clip((t - CAE - r.uniform(0, .05, n)) / (.16 + di / 700), 0, 1)
        P = ro + np.stack([np.cos(an) * 1.15, np.sin(an) * .8], 1) * (di * frena(0, 1, e, 2))[:, None]
        al = 60 * 4 * e * (1 - e)
        g, l = r.uniform(0, 3.14, n), r.uniform(4, 11, n)
        d = np.stack([np.cos(g), np.sin(g)], 1) * l[:, None]
        w = r.uniform(5, 13, n) * np.where(di > 120, .7, 1)
        v = e > 0
        for so in (1, 0):
            Q = P + D_SOL * (al + 4.5)[:, None] if so else P
            X = (np.stack([Q - d, Q + .15 * np.c_[-d[:, 1], d[:, 0]], Q + d], 1) - ce) * z + o
            co = self.color_suelo(X[:, 1], t) if so else mix(c_(250, 245, 233), c_(196, 200, 212), r.random((n, 1)))
            da(C, MO.registro(X[v], w[v] * z, co[v], (np.arange(n) * 131 + so)[v].astype(np.uint32), .50))
        n = 170                                                                                      # la nube
        an, di, te = r.uniform(-np.pi, np.pi, n), r.gamma(3.2, 26, n), r.uniform(0, .09, n)
        e = np.clip((t - CAE - te) / r.uniform(.34, .72, n), 0, 1)
        v = (e > 0) & (e < 1)
        if v.any():
            c0 = ro + np.stack([np.cos(an) * 1.25, np.sin(an) * .85], 1) * (di * frena(0, 1, e, 2.6))[:, None] + np.array((60, 10)) * e[:, None]
            gi, ra = r.choice((-1, 1), n) * r.uniform(.5, 1.3, n), r.uniform(9, 30, n) * (.6 + .7 * e)
            f = r.uniform(0, 6.28, n)
            X = (np.stack([c0 + np.c_[np.cos(f + gi * k), np.sin(f + gi * k)] * ra[:, None] for k in (-.8, 0, .8)], 1) - ce) * z + o
            co = mix(c_(252, 248, 238), c_(168, 180, 206), (r.random((n, 1)) ** 1.5) * .9)
            da(C, MO.registro(X[v], (r.uniform(10, 30, n) * (1 - e ** 2.2))[v] * z, co[v], (np.arange(n) * 57 + 9)[v].astype(np.uint32), .80))

    def tapa_(self, C, t):
        """una pala de la hélice que se va rodando sola, como una moneda"""
        a = CAE + .10
        if t < a:
            return
        z, ce, q = camara(t)
        u = float(np.clip((t - a) / (TAPA[2] - a + .16), 0, 1))
        g = 60 + 210 * u
        R_ = 150 * (1 - .45 * u)
        ce0 = CHOQUE + (170, 130)
        p = ce0 + R_ * np.array((np.cos(np.radians(g - 150)), np.sin(np.radians(g - 150))))
        gi = 900 * u ** .7
        an = np.radians(gi)
        l = 32 * (.35 + .65 * abs(np.cos(np.radians(t * 2600 * (1 - u)))) if u < 1 else 1)
        d = np.array((np.cos(an), np.sin(an))) * l
        for o, col, w in (((5, 5), None, 7.0), ((0, 0), (44, 42, 48), 7.0), ((-1.5, -1.5), (196, 190, 180), 1.8)):
            X = (np.array([[p - d, p, p + d]]) + o - ce) * z + q
            da(C, MO.registro(X, w * z, self.color_suelo(X[0, 1:2], t) if col is None else c_(*col), np.array([5], np.uint32), .3))

    def ilesos(self, C, t):
        """salen los dos, se sacuden y echan a andar"""
        a = CAE + .30
        if t < a:
            return
        z, ce, q = camara(t)
        L = lambda P: (np.asarray(P, float) - ce) * z + q
        an, la, _ = self.dia(99)
        for j, (o, d, col) in enumerate((((150, -46), (150, -130), (168, 58, 46)), ((120, 150), (70, 130), (72, 84, 100)))):
            u = float(np.clip((t - a - .10 * j) / 1.5, 0, 1))
            if u <= 0:
                continue
            p = CHOQUE + np.array(o) + np.array(d) * u
            self.hombre(C, L, p, np.arctan2(d[1], d[0]), z, col, an, la, 3 + j, 1 if int(t * 7 + j) % 2 else -1, 40 + j, t, False)

    def banderas(self, C, t, solo=None):
        z, ce, q = camara(t)
        for j, (a, b, h, n) in enumerate(self.cu):
            if t < h or (solo is not None and j != solo):
                continue
            u = float(frena(h, h + .30, t, 2.6))
            ra = np.radians(33)
            A, B = CHOQUE + np.array((a[0] * np.cos(ra) - a[1] * np.sin(ra), a[0] * np.sin(ra) + a[1] * np.cos(ra))), CHOQUE + a * .2 + b
            s = np.linspace(0, 1, 19)
            d = B - A
            nn = np.array((D_SOL[0], D_SOL[1])) / np.hypot(*D_SOL)
            P = A + d * s[:, None] * u + nn * (26 * 4 * s * (1 - s) * u)[:, None] + nn * (3.5 * np.sin(s * 9 - t * 11 + j) * s * (1 - s) * 4)[:, None]
            sm = (np.arange(200) * 37 + j * 977).astype(np.uint32)
            S = np.stack([P[:-1], .5 * (P[:-1] + P[1:]), P[1:]], 1)
            X = (S + nn * 11 - ce) * z + q
            da(C, MO.registro(X, 2.0 * z, self.color_suelo(X[:, 1], t), sm[:18], .5))
            da(C, MO.registro((S - ce) * z + q, 2.0 * z, c_(66, 58, 58), sm[:18], .3))
            k = np.arange(n)
            f = (k + .8) / (n + .6)
            v = f < u + .02
            if not v.any():
                continue
            g = np.stack([np.interp(f, s, P[:, i]) for i in (0, 1)], 1)
            e = d / np.hypot(*d)
            w = 17.0
            on = np.sin(t * 13 + k * 1.7 + j)[:, None]
            V_ = nn * (w * (.86 + .12 * on)) + e * (4.5 * on)
            for so in (1, 0):
                F_ = []
                for x in (-.32, 0, .32):
                    r0 = g + e * w * x
                    F_.append(np.stack([r0, r0 + V_ * .5 + e * 1.6 * on, r0 + V_], 1))
                F_ = np.concatenate([q_[v] for q_ in F_])
                if so:
                    X = (F_ + nn * 12 - ce) * z + q
                    da(C, MO.registro(X, 6.8 * z, self.color_suelo(X[:, 1], t), np.tile(sm[20:20 + v.sum()], 3), .5))
                else:
                    X = (F_ - ce) * z + q
                    co = np.tile(BAND[k % 5][v] * (1 + .13 * on[v]), (3, 1)) * np.repeat((1.10, 1.0, .88), v.sum())[:, None]
                    da(C, MO.registro(X, 6.6 * z, np.clip(co, 0, 255), np.tile(sm[60:60 + v.sum()], 3) + np.repeat((0, 1, 2), v.sum()).astype(np.uint32), .34))

    # ------------------------------------------------------------
    def lienzo(self, t):
        C = self.papel.copy()
        self.suelo(C, t)
        self.huellas(C, t)
        self.campo(C, t)
        self.hombres(C, t)
        self.rebufo(C, t)
        self.banderas(C, t) if t < CAE else None
        if t >= CAE:
            self.estalla(C, t)
        self.aparato(C, t)
        self.humo(C, t)
        if t >= CAE:
            self.tapa_(C, t)
            self.ilesos(C, t)
            self.banderas(C, t)
        l = self.dia(t)[2]
        if l < 1:
            C *= mix(c_(1, 1, 1), c_(.46, .56, .86), 1 - l)
        self.car.pon(C, t)
        return C


def fin():
    """las pinceladas del último instante, para que la escena que sigue nazca de ellas → cache/fin_mosca.npz. grupo: 0 suelo, 1 avión y nieve, 2 la cuerda de banderas que se hará cuerda, 3 las demás"""
    e = Mosca()
    t = T1
    z, ce, q = camara(t)
    v = MV.Vista('paso')
    o = ce - (PS['x0'], PS['y0'])
    L = [v.ve(z, *o, px=q[0], py=q[1])]
    G = [np.zeros(len(L[0]['cnt']), np.uint8)]

    def suma(f, g, **k):
        D = []
        f(D, t, **k)
        for R in D:
            L.append(R)
            G.append(np.full(len(R['cnt']), g, np.uint8))
    suma(e.estalla, 1)
    suma(e.aparato, 1)
    suma(e.tapa_, 1)
    suma(e.ilesos, 1)
    for j in range(5):
        suma(e.banderas, 2 if j == 1 else 3, solo=j)
    P = np.concatenate([MG.estira(R, 5) for R in L]).astype(F32)
    np.savez(MO.CACHE + 'fin_mosca.npz', P=P, g=np.concatenate(G), **{k: np.concatenate([np.asarray(R[k]) for R in L]) for k in ('w0', 'c0', 'sem', 'seco', 'fase')})
    print('fin', [int((np.concatenate(G) == i).sum()) for i in range(4)])


if __name__ == '__main__':
    fin()
