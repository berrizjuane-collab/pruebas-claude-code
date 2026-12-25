"""cordada.py — quienes suben y bajan: los tres de 1956, las dos de 1975, los tres de 2011 y las manos que apartan la nieve.

Son interpretaciones, no retratos: ni las caras ni los colores de la ropa salen de fotografías. La web dice quiénes fueron, qué hicieron y qué día;
no cómo iban vestidos.

    python cordada.py cose halina|anna|ini56|inv11|moro      la ropa, simulada durante todo el gesto
    python cordada.py mira cual t1,t2… [acimut] [distancia]   una prueba a la luz de la escena
    python cordada.py huesos cual t1,t2…                      la postura, en gris y al momento
"""
import os
import sys
import time

import camaras as CM
import guion as GU
from montanero import *

PASO = GU.PASO
AF = lados
QUIEN['halina75'] = dict(formas={JF: .52, VF: .48, UF: .55, UFV: .45, 'head/head-oval': .30, 'head/head-fat-decr': .25, **lados('cheek/%s-cheek-bones-incr', .45), **lados('eyes/%s-eye-bag-incr', .20), 'nose/nose-scale-depth-incr': .25, 'nose/nose-width2-decr': .20},
                         edad=.80, gesto=FRIO(JawDrop=.04, **par('MouthPullUp', .10)), piel=dict(foto='middleage_lightskinned_female_diffuse.png', tinte=(.88, .68, .57), sangre=1.25, relieve=.0011), vello=(.0, .002, (.115, .070, .040)), iris=(.055, .075, .095),
                         ropa='pluma', anorak=(.46, .055, .035), pantalon=(.055, .065, .105), gorro=(.60, .56, .48), guante=(.34, .20, .095), polaina=(.10, .16, .36), pelo=(.150, .090, .050))
QUIEN['anna75'] = dict(formas={JF: .92, VF: .08, UF: .95, UFV: .05, 'head/head-round': .30, 'nose/nose-scale-depth-incr': .12, **lados('cheek/%s-cheek-bones-incr', .25), 'mouth/mouth-scale-horiz-incr': .20},
                       edad=.35, gesto=FRIO(JawDrop=.16, **par('InnerBrowUp', .25)), piel=dict(foto='young_lightskinned_female_diffuse.png', tinte=(.90, .69, .57), sangre=1.35, relieve=.0010), vello=(.0, .002, (.055, .034, .022)), iris=(.050, .035, .020),
                       ropa='pluma', anorak=(.070, .150, .440), pantalon=(.115, .080, .055), gorro=(.50, .080, .050), guante=(.36, .22, .11), polaina=(.42, .15, .05), pelo=(.060, .036, .022))
QUIEN['ini56'] = dict(QUIEN['kurt57'], anorak=(.46, .38, .24), pantalon=(.12, .12, .14), gorro=(.34, .07, .05), polaina=(.26, .24, .19))
QUIEN['inv11'] = dict(QUIEN['kurt57'], ropa='pluma', anorak=(.60, .15, .03), pantalon=(.58, .14, .03), gorro=(.05, .05, .06), guante=(.030, .030, .036), polaina=(.06, .06, .07), vello=(.95, .008, (.07, .045, .03)), mascara=None, bufanda=None)
QUIEN['moro11'] = dict(QUIEN['buhl57'], formas={JM: .42, VM: .58, UM: .7, UV_: .3, 'head/head-oval': .30, **lados('cheek/%s-cheek-bones-incr', .35), **rasgos(1.0)}, edad=1.05, ropa='pluma', anorak=(.60, .15, .03), pantalon=(.58, .14, .03), gorro=(.05, .06, .09), guante=(.46, .275, .105),
                       polaina=(.06, .06, .07), vello=(.85, .0065, (.10, .075, .055)), iris=(.050, .034, .020), bufanda=None, gesto=FRIO(JawDrop=.24, **{**par('UpperLidClosed', .0), **par('LowerLidUp', .22), **par('CheekUp', .14), **par('InnerBrowUp', .50), **par('BrowDown', .50)}))

from camaras import A_, F75, H_, HOR75, LLEGA, OJO75, SOL_E, VIA_, cresta


class Asegura(DePie):
    """Halina: la cuerda le pasa por el hombro. Cada dos pasos recoge un brazo de cuerda; cuando su compañera llega, se vuelve y la abraza"""

    def __init__(self, otra=None):
        super().__init__('halina75', cresta, H_[0], H_[2], 74, lean=9, apoyo='L')
        self.otra = otra
        self.piolet = None

    def vuelta(self, t):
        return s1(LLEGA - .10, LLEGA + 1.45, t)

    def tira(self, t):
        """0 = los brazos alargados hacia la pendiente; 1 = la cuerda recogida. Tira deprisa con el pulso y suelta despacio"""
        f = ((t - 45.333) / (2 * PASO)) % 1.0
        return (s1(0, .34, f) if f < .5 else 1 - s1(.52, .98, f)) * (1 - s1(LLEGA - .5, LLEGA + .1, t))

    def estado(self, t):
        v, k = self.vuelta(t), self.tira(t)
        self.rumbo = 74 - 50 * v
        e = super().estado(t)
        # al girarse, los pies van uno detrás de otro
        g1, g2 = 74 - 50 * s1(LLEGA + .05, LLEGA + .60, t), 74 - 50 * s1(LLEGA + .55, LLEGA + 1.15, t)
        o = np.array((self.x0, 0, self.z0))
        al = {'R': np.sin(np.pi * s1(LLEGA + .05, LLEGA + .60, t)) ** 2 * .06, 'L': np.sin(np.pi * s1(LLEGA + .55, LLEGA + 1.15, t)) ** 2 * .06}
        for l, sg, ad, g in (('L', 1, .17 * (1 - v) + .04, g2), ('R', -1, -.17 * (1 - v) - .03, g1)):
            q = o + self.eje(g + 90) * .125 * sg + self.eje(g) * ad
            e['pies'][l] = (q + (0, cresta(q[0], q[2]) + al[l], 0), 0.0, g + 13 * sg)
        cad = .5 * (e['pies']['L'][0] + e['pies']['R'][0])
        cad = cad - self.eje(self.rumbo) * (.035 + .075 * k) * (1 - v)                       # para tirar se echa atrás
        cad[1] = min(e['pies']['L'][0][1], e['pies']['R'][0][1]) + self.tob + self.Lp * (.945 - .018 * k * (1 - v) + .025 * v)
        e['cadera'] = cad
        mira = s1(LLEGA + 2.0, LLEGA + 2.9, t) * (1 - s1(LLEGA + 3.7, LLEGA + 4.5, t))            # un momento se miran
        e.update(lean=(15 - 13 * k) * (1 - v) + 2 * v + 1.0 * e['res'], rumbo=self.rumbo, cabeza=(9 + 2 * k) * (1 - v) - 2 * v, gira=(14 - 6 * k) * (1 - v) + (4 + 34 * mira) * v, ladea=-3 * (1 - v), torso=6 * (1 - k) * (1 - v))
        self._k, self._v = k, v
        return e

    def coge(self, c, p, r, e, d, lat):
        k, v = self._k, self._v
        ho = {l: c.punto(f'upperarm01.{l}') for l in 'LR'}
        # la izquierda, delante, coge cuerda de abajo y la trae; la derecha, atrás, la saca por la cadera
        il = ho['L'] * .5 + ho['R'] * .5 + d * (.46 - .20 * k) + (0, -.42 + .24 * k, 0) + lat * .05
        dr = ho['R'] + d * (.20 - .30 * k) + (0, -.30 - .22 * k, 0) - lat * .06
        re = {'L': (il, -d * .2 - (0, .9, 0) + lat * .7), 'R': (dr, -d * .8 - (0, .5, 0) - lat * .6)}
        if v > 0:                                                                     # y al final: una mano en el hombro de la otra, la otra en la cuerda
            if self.otra is not None:
                self.otra.pose(self._t)
                a = self.otra.c.punto('upperarm01.L') * .62 + self.otra.c.punto('upperarm01.R') * .38 + (0, .105, 0) - self.eje(self.rumbo) * .095
                ab_ = a
            else:
                ab_ = ho['L'] + lat * .42 + (0, -.02, 0) - d * .05
            u = s1(.45, 1.0, v)
            w = re['L'][0] * (1 - u) + ab_ * u + (0, .16 * np.sin(np.pi * u), 0)
            re['L'] = (w, (-d * .2 - (0, .9, 0) + lat * .7) * (1 - u) + (-(0 * d) + np.array((0, -.55, 0)) + lat * .25 - d * .9) * u)
            q = ho['R'] + d * .20 + (0, -.36, 0) + lat * .09
            re['R'] = (re['R'][0] * (1 - v) + q * v, -d * .4 - (0, .8, 0) - lat * .7)
        p = brazos(c, p, r, re)
        u = s1(.45, 1.0, v)
        p = orienta(c, p, r, 'L', (d * .8 - (0, .35 - .5 * k, 0) - lat * .25) * (1 - u) + (lat * .95 + (0, -.12, 0) + d * .25) * u, (np.array((0, .9, 0)) + lat * .3) * (1 - u) + np.array((0, 1.0, .0)) * u, self.reps['L'])
        p = orienta(c, p, r, 'R', d * (.7 - .4 * k) - (0, .5 + .3 * k, 0) + lat * .2, (np.array((0, .5, 0)) - lat * .9), self.reps['R'])
        self.piolet = None
        return p


class Sube(Marcha):
    """Anna: seis pasos por la pendiente, a la cuerda de su compañera. El último, el que la deja a su lado"""
    PASOS = 6

    def __init__(self):
        g = np.degrees(np.arctan2(-VIA_[0], -VIA_[2]))
        super().__init__('anna75', cresta, 0, 0, g, L=.40, T=2 * PASO, t0=LLEGA - 6 * 2 * PASO, lean=27, cabeza=-3, apoyo='R', manos=1, ancho=.10)
        self.g0 = g
        self.lon = self.L * 6

    def via(self, s):
        s = min(s, self.lon)
        d = self.eje(self.g0)
        x, z = A_[0] - d[0] * (self.lon - s), A_[2] - d[2] * (self.lon - s)
        return x, z, self._rum if hasattr(self, '_rum') and s >= self.lon - 1e-6 else self.g0

    def estado(self, t):
        v = s1(LLEGA - .15, LLEGA + 1.30, t)
        self._rum = self.g0
        tt = min(t, LLEGA + 2 * PASO * .98)
        e = super().estado(tt)
        a = s1(LLEGA - .55, LLEGA + .75, t)                                         # se endereza
        g = self.g0 * (1 - v) + (-6) * v
        res = np.sin(2 * np.pi * t / 3.4)
        if v > 0:
            g1, g2 = self.g0 + (-6 - self.g0) * s1(LLEGA + .10, LLEGA + .65, t), self.g0 + (-6 - self.g0) * s1(LLEGA + .60, LLEGA + 1.20, t)
            o = np.array((A_[0], 0, A_[2]))
            u = s1(LLEGA - .02, LLEGA + .10, t)
            for l, sg, ad, gg, k in (('L', 1, .04, g1, s1(LLEGA + .10, LLEGA + .65, t)), ('R', -1, -.03, g2, s1(LLEGA + .60, LLEGA + 1.20, t))):
                q = o + self.eje(gg + 90) * .115 * sg + self.eje(gg) * ad
                w = u if l == 'L' else s1(LLEGA + .30, LLEGA + 1.0, t)
                P = e['pies'][l][0] * (1 - w) + (q + (0, cresta(q[0], q[2]), 0)) * w
                P[1] += np.sin(np.pi * k) ** 2 * .05
                e['pies'][l] = (P, e['pies'][l][1] * (1 - w), gg + 12 * sg)
            cad = .5 * (e['pies']['L'][0] + e['pies']['R'][0])
            cad[1] = min(e['pies']['L'][0][1], e['pies']['R'][0][1]) + self.tob + self.Lp * (.935 + .035 * v)
            e['cadera'] = e['cadera'] * (1 - v) + cad * v
        mira = s1(LLEGA + 1.7, LLEGA + 2.6, t) * (1 - s1(LLEGA + 3.9, LLEGA + 4.7, t))
        e['rumbo'] = g
        e['lean'] = e['lean'] * (1 - a) + (3 + 1.4 * res) * a
        e['cabeza'] = -4 * (1 - a) + (-3 * a)
        e['gira'] = 16 * (1 - v) + (-8 - 30 * mira) * v
        e['res'] = res
        pu = np.array((A_[0], 0, A_[2])) + self.eje(-6) * .30 + self.eje(84) * .30 * 1.0
        pu[1] = cresta(pu[0], pu[2]) - .05
        e['punta'] = e['punta'] * (1 - v) + pu * v + (0, .16 * np.sin(np.pi * v), 0)
        self.apoyo = 'L' if self.__dict__.get('zurda') else 'R'
        return e


class Anda56(Marcha):
    """uno de los tres de 1956, cuesta arriba. Un ciclo exacto: dos pasos"""

    def __init__(self):
        self.m = np.tan(np.radians(33))
        super().__init__('ini56', lambda x, z: -x * self.m, 0, 0, -90, L=.36, T=PASO, t0=0, lean=30, cabeza=-4, apoyo='R', manos=1)


class Baja11(Marcha):
    """uno de los tres de 2011, glaciar abajo, con la capucha puesta. Un ciclo exacto: dos pasos"""

    def __init__(self):
        super().__init__('inv11', lambda x, z: -CM.PEND11 * (x * CM.D11[0] + z * CM.D11[2]), 0, 0, CM.RUMBO11, L=.40, T=PASO, t0=0, lean=13, cabeza=-2, apoyo='L', manos=1)


class Aparta(DePie):
    """Moro, visto desde debajo de la nieve: cada pasada del guante abre cielo; después busca la cuerda y cierra la mano. Mira hacia +z, que es hacia nosotros"""
    #     cuándo, dónde está la muñeca, hacia dónde apuntan los dedos, hacia dónde mira el dorso
#     las palmas, hacia nosotros, como quien limpia un cristal
    IZQ = [(69.60, (.20, 1.20, .40), (-.1, .9, .3), (.1, .3, -1)), (70.42, (.12, 1.20, .40), (-.30, .92, .24), (.05, .25, -1)), (70.64, (.02, 1.08, .42), (-.42, .88, .20), (.0, .20, -1)), (71.00, (.33, 1.17, .38), (.10, .96, .16), (.30, .15, -1)),
           (71.40, (.36, 1.14, .36), (.05, .85, .5), (.4, .5, -.8)), (72.05, (.16, 1.14, .40), (-.30, .9, .3), (.1, .3, -1)), (72.32, (.02, .96, .42), (-.45, .86, .20), (.0, .2, -1)), (72.66, (.34, .98, .38), (.12, .95, .18), (.3, .15, -1)),
           (72.98, (.24, 1.10, .40), (-.15, .92, .3), (.2, .3, -1)), (73.30, (.06, 1.13, .43), (-.35, .92, .18), (.0, .2, -1)), (73.70, (.36, 1.10, .37), (.25, .92, .18), (.35, .15, -1)), (74.15, (.32, 1.00, .36), (-.05, .1, 1), (.45, .85, -.2)),
           (74.62, (.20, 1.08, .42), (-.35, -.3, 1), (.55, .75, -.2)), (75.02, (.06, 1.10, .44), (-.62, -.18, .62), (.30, .90, .30)), (75.33, (.06, 1.11, .44), (-.70, -.10, .55), (.30, .90, .35)), (76.00, (.07, 1.12, .42), (-.72, -.04, .50), (.28, .92, .35)), (76.4, (.07, 1.12, .42), (-.72, -.04, .50), (.28, .92, .35))]
    DER = [(69.60, (-.24, 1.10, .42), (.1, .9, .3), (-.1, .3, -1)), (71.20, (-.24, 1.10, .42), (.1, .9, .4), (-.1, .4, -1)), (71.72, (-.14, 1.16, .42), (.30, .92, .24), (-.05, .25, -1)), (71.97, (.00, 1.04, .42), (.42, .88, .20), (.0, .20, -1)), (72.32, (-.31, 1.10, .40), (-.10, .96, .16), (-.30, .15, -1)),
           (72.72, (-.30, 1.08, .38), (-.02, .85, .5), (-.4, .5, -.8)), (73.05, (-.16, 1.14, .42), (.25, .92, .3), (-.1, .3, -1)), (73.30, (-.05, 1.13, .43), (.35, .92, .18), (.0, .2, -1)), (73.70, (-.34, 1.13, .37), (-.25, .92, .18), (-.35, .15, -1)), (74.20, (-.30, .96, .37), (-.05, .55, .8), (-.4, .7, -.5)), (76.4, (-.29, .95, .38), (.0, .5, .85), (-.4, .75, -.45))]

    def __init__(self):
        super().__init__('moro11', lambda x, z: 0.0 * x, 0.0, 0.0, 0.0)
        p = {}
        self.abierta = {l: mano(self.c, p, l, (-6, 5, 3), abre=(16, 11, 2, -8, -17), pulgar=(-10, 2, 2)) for l in 'LR'}
        self.ab_ = {k: v for k, v in p.items()}

    def estado(self, t):
        res = np.sin(2 * np.pi * t / 2.6)
        pies = {'L': (np.array((.15, 0, -.16)), 0.0, 12.0), 'R': (np.array((-.15, 0, -.30)), 0.0, -12.0)}
        ac = s1(73.45, 74.5, t)                                                       # se inclina a mirar
        gol = sum(np.exp(-((t - q) / .16) ** 2) for q in (70.82, 72.15, 72.50, 73.50))
        ti = s1(75.35, 75.95, t)
        self.gol, self.ti = gol, ti
        return dict(pies=pies, cadera=np.array((.0, self.tob + self.Lp * .86, -.30)), punta=np.zeros(3), lean=47 + 5 * ac + 2.5 * gol - 7 * ti + .8 * res, rumbo=0.0, res=res,
                    cabeza=-17 - 2 * ac + 3 * gol + 5 * ti, gira=-3 + 5 * s1(73.6, 74.4, t) - 4 * s1(74.5, 75.1, t), ladea=7 * (1 - s1(73.5, 74.4, t)) - 5 * s1(74.4, 75.2, t), torso=9 * (np.exp(-((t - 70.75) / .25) ** 2) - np.exp(-((t - 72.05) / .22) ** 2) + np.exp(-((t - 72.45) / .22) ** 2)))

    @staticmethod
    def curva(K, t):
        """Hermite por los puntos, sin pasarse"""
        T = np.array([k[0] for k in K])
        t = float(np.clip(t, T[0], T[-1] - 1e-6))
        i = int(np.searchsorted(T, t, 'right') - 1)
        X = np.array([np.r_[k[1], k[2], k[3]] for k in K], float)
        g = lambda j: np.zeros(9) if j in (0, len(T) - 1) else np.where((X[j] - X[j - 1]) * (X[j + 1] - X[j]) > 0, .5 * ((X[j] - X[j - 1]) / (T[j] - T[j - 1]) + (X[j + 1] - X[j]) / (T[j + 1] - T[j])), 0)
        h, u = T[i + 1] - T[i], (t - T[i]) / (T[i + 1] - T[i])
        x = (2 * u ** 3 - 3 * u ** 2 + 1) * X[i] + (u ** 3 - 2 * u ** 2 + u) * h * g(i) + (3 * u ** 2 - 2 * u ** 3) * X[i + 1] + (u ** 3 - u ** 2) * h * g(i + 1)
        return x[:3], x[3:6], x[6:]

    def coge(self, c, p, r, e, d, lat):
        t = self._t
        cie = s1(74.96, 75.22, t)                                                     # la izquierda se cierra
        p = dict(p)
        for k in self.puno:
            if k.endswith('.R') or cie == 0:
                p[k] = self.ab_[k]
        self.cierra = cie
        a, b = self.curva(self.IZQ, t), self.curva(self.DER, t)
        p = brazos(c, p, r, {'L': (a[0], np.array((1.0, -.75, -.1))), 'R': (b[0], np.array((-1.0, -.75, -.1)))})
        for l, q in (('L', a), ('R', b)):
            p = orienta(c, p, r, l, q[1], q[2], (self.reps if l == 'L' and cie > 0 else self.abierta)[l])
        self.piolet = None
        return p


#        quién, de cuándo a cuándo se simula y cada cuánto se guarda
GENTE = dict(
    halina=dict(clase=Asegura, t0=45.333 - 2 * PASO, t1=58.0, paso=PASO / 4),
    anna=dict(clase=Sube, t0=45.333, t1=58.0, paso=PASO / 4),
    moro=dict(clase=Aparta, t0=70.0, t1=76.0, paso=PASO / 8, fps=36.0),
    ini56=dict(clase=Anda56, t0=0.0, t1=4 * PASO, paso=PASO / 4),
    inv11=dict(clase=Baja11, t0=0.0, t1=4 * PASO, paso=PASO / 4))


def crea(cual):
    if cual == 'halina':
        return Asegura(Sube())
    return GENTE[cual]['clase']()


def melena_(c, malla, q, cual):
    """el pelo que asoma por debajo del gorro"""
    if not q.get('pelo'):
        return
    ta = f'{CA}m_{cual}_anorak.npz'
    melena(c, malla, [], q['pelo'], largo=.15 if 'halina' in cual else .19, n=3200, viento=(.55, .10, -.10), rizo=.16, seed=4, grueso=.00030, vol=.012, m=18, sin_flequillo=True)


def viste(ma, cual, t, **k):
    q = QUIEN[ma.quien]
    malla = viste_marcha(ma, cual, t, **{**dict(gaf=1.0, crampones=True, arn=cual in ('inv11', 'moro'), capucha=cual == 'inv11'), **(dict(pies=False, manos=guante, mira=tuple(CM.bajo70(t)[0])) if cual == 'moro' else {}), **k})
    melena_(ma.c, malla, q, cual)
    if cual in ('ini56', 'inv11'):
        mochila_de(ma.c, cual, q)
    return malla


def mochila_de(c, cual, q):
    """a la espalda, siguiendo a la columna"""
    esp = c.V[(np.abs(c.V[:, 0]) < .05) & (np.abs(c.V[:, 1] - .36) < .06)][:, 2].min()
    R, T = c.Rg['spine03'], c.Tg['spine03'] + c.raiz
    K.mochila(np.array((0, .150, esp - .150)) @ R.T + T, R @ rot((0, 1, 0), 180))


SOL75 = dict(d=tuple(SOL_E), fuerza=4.9, color=(1.0, .90, .76), cielo=(.30, .46, .88), kc=.72)


def alumbra(d, fuerza, color, cielo, kc, blando=.6, relleno=None):
    sol(np.array(d, float), fuerza, color, blando)
    for q in relleno or ():                                                    # lo que devuelve la nieve, y el filo de luz por detrás
        sol(np.array(q[0], float), q[1], q[2], q[3])
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = (*cielo, 1), kc


def rebote(k=.5, y=-.02, suelo=cresta):
    """la nieve devuelve luz desde abajo: una lona blanca que no se ve pero alumbra"""
    x, z = np.meshgrid(np.linspace(-3, 4, 36), np.linspace(-7, -1, 32))
    V = np.stack([x, suelo(x, z) + y, z], -1).reshape(-1, 3)
    F = [[i * 36 + j, i * 36 + j + 1, (i + 1) * 36 + j + 1, (i + 1) * 36 + j] for i in range(31) for j in range(35)]
    o = nueva('suelo', bl(V), F)
    K.pon(o, K.material('nieve', (.82, .85, .92), .9, brillo=.1), 0)
    o.visible_camera = False
    return o


def toma(cual, ruta, t, cam, muestras=16, luz=None, suelo=None, ma=None, **k):
    t0 = time.time()
    ma = ma or crea(cual)
    vacia()
    viste(ma, cual, t, **k)
    if suelo is not None:
        rebote(suelo=suelo)
    camara(cam['ojo'], cam['mira'], cam['lente'], cam['W'], cam['H'], cam.get('corr', (0, 0)))
    alumbra(**(luz or SOL75))
    exporta(ruta + '.npz', cam)
    if muestras:
        marco(ruta + '.npz')
        pases(ruta + '.exr', muestras)
    print(os.path.basename(ruta), f'{time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'salida', '')                      # las pruebas
    que, cual = sys.argv[1], sys.argv[2]
    if que == 'cose':
        g = GENTE[cual]
        for q in sys.argv[3].split(',') if len(sys.argv) > 3 else ('pantalon', 'anorak'):
            ma = crea(cual)
            pl = QUIEN[ma.quien]['ropa'] == 'pluma'
            cose_marcha(ma, cual, q, g['t0'], g['t1'] if (cual, q) != ('moro', 'pantalon') else g['t0'] + g['paso'], g['paso'], fps=g.get('fps', 15.0), **(dict(crece=.045, dobla=.6) if pl else {}))
            asienta_tela(crea(cual), cual, q)
    elif que == 'huesos':
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
        import raster as RA
        quienes = [crea(q) for q in cual.split('+')]
        F = np.array([q for f in quienes[0].c.G['body'] for q in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))])
        x, z = np.meshgrid(np.linspace(-4, 5, 90), np.linspace(-9, -1.4, 90))
        Vs = np.stack([x, cresta(x, z), z], -1).reshape(-1, 3).astype(np.float32)
        Fs = np.array([q for i in range(89) for j in range(89) for q in ((i * 90 + j, i * 90 + j + 1, (i + 1) * 90 + j + 1), (i * 90 + j, (i + 1) * 90 + j + 1, (i + 1) * 90 + j))])
        fil = []
        for t in map(float, sys.argv[3].split(',')):
            Vt, Ft, n = [Vs], [Fs], len(Vs)
            for ma in quienes:
                ma.pose(t)
                V = ma.c.piel().astype(np.float32)
                Vt.append(V); Ft.append(F + n); n += len(V)
            cam = RA.CamaraB(960, 540, tuple(OJO75), tuple(OJO75 + (0, 0, -1)), F75 / 1920 * 36, (0, (HOR75 - 540) / 1920))
            if cual == 'moro':
                o, m, f, hor, cx = CM.bajo70(t)
                cam = RA.CamaraB(960, 540, tuple(o), tuple(o + m), f / 1920 * 36, ((960 - cx) / 1920, (hor - 540) / 1920))
                Vt[0] = Vs * 0 - (0, 0, 99)
            im = np.clip(RA.gris(cam, np.vstack(Vt).astype(np.float32), np.vstack(Ft), (-.5, .6, .5)), 0, 255).astype(np.uint8).copy()
            cv2.putText(im, f'{t:.2f}', (8, 24), 0, .7, (255, 255, 255), 2)
            fil.append(im)
        while len(fil) % 3:
            fil.append(np.zeros_like(fil[0]))
        cv2.imwrite(S + 'p.jpg', np.vstack([np.hstack(fil[k:k + 3]) for k in range(0, len(fil), 3)]))
    elif que == 'mira':
        import revela
        for t in map(float, sys.argv[3].split(',')):
            ma = crea(cual)
            vacia()
            viste(ma, cual, t)
            a, D = np.radians(float(sys.argv[4]) if len(sys.argv) > 4 else 20), float(sys.argv[5]) if len(sys.argv) > 5 else 4.0
            ce = ma.c.punto('spine03')
            camara(tuple(ce + np.array((np.sin(a) * D, .15, np.cos(a) * D))), tuple(ce), 62, 720, 860)
            alumbra(**SOL75)
            pases(S + f'co_{cual}.exr', 12)
            C, I, Z_ = revela.lee(S + f'co_{cual}.exr')
            al = np.clip(C[..., 3:4], 0, 1)
            cv2.imwrite(S + f'co_{cual}_{t:.2f}.jpg', np.clip(revela.tono(np.where(al > .02, C[..., :3] / np.maximum(al, .02), 0)) * al + np.array((92, 118, 170)) * (1 - al), 0, 255)[..., ::-1].astype(np.uint8))
