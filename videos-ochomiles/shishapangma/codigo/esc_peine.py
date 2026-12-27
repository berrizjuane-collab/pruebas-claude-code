"""esc_peine.py — 27–33,6 s. Un peine: la línea blanca es el lomo y las púas, dentro del agua, las catorce cumbres de verdad. Arriba, dos hombres la recorren
hasta la última, y cada púa se enciende con su nota.
"""
import os

import cv2
import numpy as np

import capas as CA
import elenco as EL
import fondos as FO
import guion as GU
import montes as MT
import motor as MO
import puas as PU
from base import F32, Ctx, blur, lum, mix, smooth
from capas import OR, SS, c_, da, suave

T0 = 27.0
PASA = .85                                                                      # lo que tarda el peine en cruzar
ANDA0 = 28.05                                                                   # los dos hombres: cuándo se los ve ya andando
RETRASO = (0.0, .35)                                                            # y cuánto le saca el uno al otro. Se paran a los 32,2
ESC = .74
XK, XH = 1772.0, 1618.0                                                         # dónde se queda cada uno: Kukuczka, sobre la decimocuarta


def llega(x):
    """a qué hora pasa el peine por cada columna"""
    u = np.clip(np.asarray(x, float) / 1920, 0, 1)
    return T0 + PASA * (.62 * u + .38 * (1 - np.sqrt(1 - .98 * u)))


def cielo():
    """el aire limpio de septiembre, peinado de arriba abajo"""
    f = f'{MO.CACHE}v_cielo_peine.npz'
    if not os.path.exists(f):
        g = Ctx(1920, 540, 31)
        y, x = np.mgrid[0:540, 0:1920].astype(F32)
        v = np.clip(y / 540 + .22 * (g.fbm(4, 3) - .5), 0, 1)
        h = np.clip((v - .10) / .90, 0, 1) ** 1.25
        T = mix(c_(18, 46, 122), c_(104, 150, 206), h[..., None])
        T = mix(T, c_(226, 206, 196), (smooth(.62, 1.02, v) * (.40 + .60 * smooth(300, 1700, x)))[..., None])
        T = mix(T, c_(255, 224, 178), (.85 * np.exp(-((x - 1560) / 420) ** 2 - ((y - 545) / 130) ** 2))[..., None])
        T = T * (1 + .05 * (blur(g.rng.standard_normal((540, 1920), dtype=F32), 26, 80) * 100))[..., None].clip(.88, 1.12)
        ru = np.full((540, 1920), np.pi / 2, F32) + .22 * (g.fbm(3, 2) - .5) + .05
        R, C = FO.pinta(np.clip(T, 0, 255).astype(F32), np.full((540, 1920), 2, np.uint8), ru, seed=31, mano=[(42, 84, None), (22, 70, 15), (11.5, 58, 13), (6.2, 50, 13)], base=FO.lienzo(1920, 540, (24, 52, 124)))
        FO.guarda('cielo_peine', CA.abajo(R), C)
    return FO.trazos('cielo_peine')


def peinado():
    R = cielo()
    c = MO.centro(R)
    r = np.random.default_rng(27)
    nv = np.array((0, 0, .05, .11, .17, .22, .24))[R['fase']]
    return MO.Quieta(R, llega(c[:, 0]) + .03 + .20 * c[:, 1] / 540 + nv + .03 * r.random(len(nv)), .13)


def fondo():
    """el lienzo tal como queda, sin nadie"""
    f = MO.CACHE + 'base_peine.npy'
    if not os.path.exists(f):
        import esc_diez
        C = esc_diez.base()
        MO.seca([peinado()], C, 99.0)
        MO.guarda_base('peine', C)
    return MO.lee_base('peine')


class Hombres:
    """Kukuczka (0) y Hajzer (1)"""

    def __init__(self, andando=True):
        self.p = [EL.actor(q, ciclo=1.4, avance=(1.0, 0, 0)) for q in ('p87a', 'p87b')] if andando else None
        self.f = [EL.actor(q) for q in ('p87a_fin', 'p87b_fin')]
        for A, _ in (self.p or []) + self.f:
            A.chicle = (1.25, .004)                                              # en el cruce de las piernas no quedan hilos de tela

    def pie(self, i, t):
        """dónde está cada uno: a paso constante hasta que se para"""
        return (XK, XH)[i] + 180 * ESC * .5 * min((t - RETRASO[i] - 29.4) / .7 - 4, 0.0)

    def hombre(self, i, t):
        """→ registro, en pantalla, y dónde pisa. Hasta los 30,8, el paso de siempre; luego, los dos últimos"""
        tt = t - RETRASO[i]
        o = []
        u = float(np.clip((tt - 30.80) / .22, 0, 1))
        if u < 1:
            A, cam = self.p[i]
            t0 = 1.4 + ((tt - 29.4) % 1.4)
            R, _, _ = A.en(t0, cam)
            g = cam.pon(np.array([[.5 / .7 * t0, 0.0, 0.0]], F32))[0, :2] - (180 * .5 * ((tt - 29.4) / .7 - 4), 0)
            o.append((R, g, 0))
        if u > 0:
            A, cam = self.f[i]
            R, _, _ = A.en(tt, cam)
            o.append((R, cam.pon(np.array([[0.0, 0.0, 0.0]], F32))[0, :2], 1))
        for R, _, k in o:
            q = R['pieza'] == [n[0] for n in (self.f if k else self.p)[i][0].noms].index('piel')
            R['c0'], R['c1'] = (np.where(q[:, None], EL.tez(R[c]), R[c]) for c in ('c0', 'c1'))
        S = []
        for R, g, k in o:
            R = dict(R, P=((R['P'] - g) * ESC + c_((XK, XH)[i], OR + 2)).astype(F32), w0=R['w0'] * ESC, w1=R['w1'] * ESC)
            if 0 < u < 1:                                                        # una pintura releva a la otra, trazo a trazo
                z = np.random.default_rng(8).random(len(R['cnt']))
                R = MO.toma(R, np.nonzero(z < 1.3 * u if k else z > 1.3 * u - .3)[0])
            S.append(R)
        return MO.junta(*[EL.limpio(R) for R in S]), self.pie(i, t)


class Peine(MO.Escena):
    nombre = 'peine'

    def __init__(self):
        super().__init__()
        import esc_diez
        self.d = esc_diez.Diez()
        q = PU.puas()
        self.osc, self.luz = q['osc'], q['luz']
        self.lam = CA.Lamina('agua_puas', self.luz)
        self.empieza(self.d.C)
        self.quietas = [peinado()]
        # ---------------------------------------- las púas
        m = self.lam.m
        iy, ix = np.clip(m[:, 1], 0, 539).astype(int), np.clip(m[:, 0], 0, 1919).astype(int)
        self.k = q['quien'][iy, ix].astype(int)
        PUA = np.array(GU.PUAS)
        punta = np.array([(p[3] - PU.BASE) * PU.E for p in PU.PICOS])
        kk = np.clip(self.k, 0, 13)
        self.enciende = np.where(self.k >= 0, PUA[kk] + .42 * np.clip((punta[kk] - m[:, 1]) / 300, 0, 1) ** .8 + .07 * self.lam.az, 1e9)
        self.mudas()

    # -------------------------------------------------------------- la nieve y los diez se caen al agua y son cumbres
    def mudas(self):
        d = self.d
        N = FO.trazos('cresta')
        c = MO.centro(N)
        nieve = MO.toma(N, np.nonzero((c[:, 1] > MT.cresta(c[:, 0]) - 2) & (N['fase'] >= 2))[0])
        cl = set(nieve)
        ns = lambda R: {k: v for k, v in R.items() if k in cl}
        x = d.donde(T0)
        A = [ns(nieve)]
        self.suelta = llega(x)                                                   # cuándo se suelta cada alpinista
        for i in range(9, 1, -1):                                                # los dos primeros no caen: son los que siguen
            A.append(ns(d.gente(float(self.suelta[i]))[0][i]))
        G = EL.al_agua(d.pasto()[1], T0 + .55, viento=.8)
        A.append(ns(G))
        A = MO.junta(*A)
        self.den = np.nonzero((self.k >= 0) & (self.lam.ag.R['fase'] >= 3) & (self.lam.m[:, 1] > 16))[0]
        B = self.lam.registro(self.lam.colores(28.1, self.osc, .8), self.den)
        nace = lambda a, b, z: llega(a[:, 0]) + .10 * z
        self.mu = CA.Muda(A, B, nace, lambda a, b, z: .52 + .16 * z, arco=.10, pareja='x')
        # cuándo llega su pincelada a cada sitio del agua
        self.cae = llega(self.lam.m[:, 0]) + .30 + .1 * self.lam.az
        self.cae[self.den] = self.mu.posada(len(self.den))
        # ---------------------------------------- los dos primeros de la fila se hacen los dos de 1987
        self.h = Hombres()
        self.mh = []
        for i in (0, 1):
            t = float(self.suelta[i]) - .10
            a = ns(d.gente(t)[0][i])
            b = ns(self.h.hombre(i, ANDA0)[0])
            self.mh.append((t, a, CA.Muda(a, b, lambda p, q, z, t=t: t + .10 * z, lambda p, q, z, t=t: ANDA0 - t - .12 + .02 * z, arco=.14, seed=5 + i)))

    def sombra(self, C, x, t, k=1.0):
        r = np.random.default_rng(int(x) % 7)
        n = 7
        e = np.linspace(0, 1, 8)[None]
        P = np.zeros((n, 8, 2), F32)
        P[..., 0] = x + 16 - r.uniform(80, 170, (n, 1)) * e * k
        P[..., 1] = OR + r.uniform(-3, 3, (n, 1))
        return da(C, MO.registro(P, r.uniform(2.5, 5, n), c_(120, 138, 190), seco=.5, seed=3))

    def arriba(self, C, t):
        d = self.d
        if t < self.suelta.max() + .1:                                           # los que el peine no ha tocado todavía
            o, ca = d.gente(t)
            fin = [self.suelta[i] if i > 1 else self.mh[i][0] for i in range(10)]
            for i in range(9, -1, -1):
                if t < fin[i]:
                    if i < 9 and t < self.suelta[i + 1]:
                        for q in d.soga(ca[i + 1], ca[i], i):
                            da(C, q)
                    da(C, o[i])
            x = MO.centro(d.filo)[:, 0]
            da(C, MO.toma(d.filo, np.nonzero(llega(x) > t)[0]))
            da(C, d.sombra(t, [i for i in range(10) if t < fin[i]]))
        for i in (1, 0):
            t0, a, m = self.mh[i]
            if t0 <= t < ANDA0:
                m.pasa(C, a, t)
            elif t >= ANDA0:
                R, x = self.h.hombre(i, t)
                da(C, R)
        return C

    def agua(self, C, t):
        lam = self.lam
        pone = t < self.cae.max() + .1
        if pone:                                                                 # el lago de antes, y encima el nuevo según va cayendo
            self.d.agua(C, t, gente=False)
            G = EL.al_agua(self.d.pasto()[1], t, viento=.8)
            x = MO.centro(G)[:, 0]
            da(C, MO.toma(G, np.nonzero(llega(x) > t)[0]))
        X = lam.colores(t, self.osc, .8)
        if t > GU.PUAS[0]:
            L = lam.colores(t, self.luz, .8)
            u = np.clip((t - self.enciende) / .16, 0, 1)
            X = lam.mezcla(u, X, L)
            b = np.exp(-np.maximum(t - self.enciende - .10, 0) / .20) * (u >= 1)      # recién encendida, brilla un instante
            X = tuple(mix(x, c_(255, 250, 236), (.42 * b)[:, None].astype(F32)) for x in X)
        if not pone:
            return lam.pinta(C, X)
        p = np.clip((t - self.cae) / .08, 0, 1)
        j = np.nonzero(p > 0)[0]
        return lam.pinta(C, X, prog=p.astype(F32), sel=j) if len(j) else C

    def encima(self, C, t):
        C = self.arriba(C, t)
        D = C[:OR * SS].copy()
        C = self.agua(C, t)
        CA.tapa_borde(C, D)
        if t >= ANDA0:
            for i in (0, 1):
                self.sombra(C, self.h.pie(i, t), t)
        C = CA.orilla(C, t=t)
        if t < self.mu.fin:
            da(C, self.mu.en(t, True))
        return C
