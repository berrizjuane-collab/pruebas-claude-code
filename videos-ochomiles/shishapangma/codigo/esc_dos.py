"""esc_dos.py — 48,2–55,3 s. La tinta del último año se levanta del blanco y son los dos que llegan. Mientras andan, la cara sur vuelve. Se paran donde
el hielo ha devuelto a los otros: pies con pies.
"""
import numpy as np

import capas as CA
import elenco as EL
import esc_alud as AL
import fondos as FO
import guion as GU
import motor as MO
from base import F32, mix
from capas import OR, SS, c_, da, suave

T0, HECHOS = 48.2, 49.05
ESC = .80
XS = (AL.XS[0] - 168.0, AL.XS[1] - 168.0)                                       # donde ha dejado el hielo a los otros dos
CUAL = ('s16a', 's16b')


def horas(R, c, d):
    """la cara vuelve, desde la orilla hacia arriba"""
    r = np.random.default_rng(16)
    nv = np.array((0, 0, .05, .13, .22, .32, .42))[R['fase']]
    return 48.35 + .85 * (540 - c[:, 1]) / 540 + .16 * np.abs(c[:, 0] - 1100) / 1100 + nv + .10 * r.random(len(d))


class Dos(MO.Escena):
    nombre = 'dos'

    def __init__(self):
        super().__init__()
        self.empieza(AL.fondo_anos())
        self.ref, self.lam = AL.lago_cara()
        self.hi = AL.hielo()
        R, c, d = AL.capas_cara()
        self.quietas = [MO.Quieta(R, horas(R, c, d), .12)]
        self.moja = 48.40 + .60 * self.lam.m[:, 1] / 540 + .35 * self.lam.az
        # ---------------------------------------- 2016 son ellos
        self.dos = [EL.Figura(q, ESC) for q in CUAL]
        Q, tt, vis = AL.anos()
        o = np.argsort(tt, kind='stable')
        self.cifras = A = MO.toma(Q, o[vis[o]])
        B = MO.junta(*self.arriba_(HECHOS))
        self.mu = CA.Muda(A, B, lambda a, b, z: T0 + .20 * (1 - (a[:, 0] - AL.CX) / 700) * .6 + .10 * z, lambda a, b, z: HECHOS - T0 - .24 + .02 * z, arco=.20, seed=16)
        self.abajo = [EL.Figura(n, ESC, ciclo=3.8) for n in ('e99a', 'e99b')]

    def arriba_(self, t):
        return [f.en(t, x) for f, x in zip(self.dos, XS)]

    def encima(self, C, t):
        if t < HECHOS:
            self.mu.pasa(C, self.cifras, t)
        else:
            L = self.arriba_(t)
            xs = [float(np.median(R['P'][:, 0])) for R in L]
            AL.Alud.sombra(C, xs, t, float(suave(HECHOS, HECHOS + .5, t)))
            for R in L:
                da(C, R)
        D = C[:OR * SS].copy()
        # ---------------------------------------- abajo, los de siempre
        lam = self.lam
        vi = .12 + .60 * float(suave(48.6, 52.0, t))                             # el hielo se hace agua otra vez
        X = lam.colores(t, self.ref, vi)
        if t < self.moja.max() + .4:
            h = 300.0 - AL.hunde(t)
            Y = lam.colores(t, self.hi, vi, dya=h, dyb=h, brillo=.10)
            X = lam.mezcla(np.clip((t - self.moja) / .35, 0, 1), Y, X)
        lam.pinta(C, X)
        f = 1 - float(suave(48.6, 51.0, t))
        for F_, x in zip(self.abajo, AL.XS):
            q = EL.al_agua(F_.en(t % 3.8, x), t, viento=.8 - .7 * f, azul=(16 + 14 * f, 44 + 26 * f, 104 + 34 * f), k=.42 + .10 * f)
            q['P'] = q['P'] + c_(AL.deriva(t), AL.hunde(t))
            da(C, q)
        CA.tapa_borde(C, D)
        return CA.orilla(C, t=t)
