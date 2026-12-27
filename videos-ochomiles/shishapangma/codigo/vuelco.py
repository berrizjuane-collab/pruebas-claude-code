"""vuelco.py — 19,6–21 s. La orilla es una bisagra: desde donde bebe el yak, columna a columna, lo de arriba gira hacia el agua y lo del agua gira hacia arriba.

No es una imagen que se dobla: cada pincelada gira por su cuenta, con su ancho de siempre, y por eso al pasar de canto se amontonan todas en la línea blanca.
"""
import numpy as np

import capas as CA
import elenco as EL
import fondos as FO
import guion as GU
import motor as MO
from base import F32, mix
from capas import OR, SS, c_, da

T0, LEJOS, GIRA = GU.VUELCO, .42, .92
NADA = .004                                                                 # por debajo de esto, el giro no se ve
CAMBIA = .20                                                                # lo que tardan las pinceladas del cielo que sube en ir tapando las del agua quieta
BORDE = slice((OR - 24) * SS, OR * SS)                                      # donde asoman las pinceladas del agua


class Vuelco:
    def __init__(self, lago):
        import esc_lago
        self.L, self.d = lago, lago.diez()
        self.x0 = esc_lago.BOCA
        MO.seca(lago.quietas, lago.C, T0)                                       # la orilla, ya terminada
        self.ant = lago.C
        self.fon = np.repeat(np.repeat(FO.lienzo(1920, 1080, (14, 34, 84)), SS, 0), SS, 1).astype(F32)
        self.fon[:OR * SS] = self.fon[OR * SS:][::-1]
        self.A = MO.junta(*[{k: v for k, v in q.R.items() if k in ('P', 'ini', 'cnt', 'w0', 'w1', 'c0', 'c1', 'tipo', 'fase', 'sem', 'seco', 'masc')} for q in lago.quietas[2:]])
        self.B = FO.trazos('cresta')
        self.ca, self.cb = MO.centro(self.A), MO.centro(self.B)
        self.az = np.random.default_rng(64).random(len(self.ca))
        self.sale = T0 + self.lejos(self.cb[:, 0]) + CAMBIA * np.random.default_rng(1987).random(len(self.cb))

    def lejos(self, x):
        return LEJOS * (np.sqrt((np.asarray(x, F32) - self.x0) ** 2 + 260.0 ** 2) - 260.0) / 892

    def s(self, x, t):
        """cuánto ha girado cada columna: 0, nada; 1, del todo"""
        u = np.clip((t - T0 - self.lejos(x)) / GIRA, 0, 1)
        return (u * u * u * (u * (6 * u - 15) + 10)).astype(F32)

    def puntas(self, R, t):
        """el giro de cada trazo en sus dos puntas: el mayor y el menor"""
        i = R['ini'].astype(int)
        a, b = self.s(R['P'][i, 0], t), self.s(R['P'][i + R['cnt'].astype(int) - 1, 0], t)
        return np.maximum(a, b), np.minimum(a, b)

    def gira(self, R, t, baja, sel=None):
        """baja: lo de arriba, que va al agua; si no, lo del agua, que viene arriba (sus trazos están dados por cómo quedan al final)"""
        if sel is not None:
            R = MO.toma(R, sel)
        if not len(R['cnt']):
            return None
        P = R['P'].copy()
        s = self.s(P[:, 0], t)
        co, se = np.cos(np.pi * s), np.sin(np.pi * s)
        h = OR - P[:, 1]
        k = (.17 if baja else -.13) * se * h / OR                                # una mitad pasa por delante; la otra, por detrás
        P[:, 1] = OR - h * co * (1 + k) if baja else OR + h * co * (1 + k)
        P[:, 0] = 960 + (P[:, 0] - 960) * (1 + k)
        m = (R['ini'] + R['cnt'] // 2).astype(int)
        q = s[m] if baja else 1 - s[m]                                           # 1: es agua
        q = (.40 * (.75 + .9 * np.abs(h[m]) / OR) * q)[:, None].clip(0, .9)
        canto = (1 - .30 * se[m] ** 2)[:, None]
        w = q > 0
        o = dict(R, P=P.astype(F32))
        for a in ('c0', 'c1'):
            c_a = R[a] * (1 + (c_(.84, .90, .98) - 1) * (q / .4).clip(0, 1))
            o[a] = np.clip((c_a * (1 - q) + c_(16, 44, 100) * q) * canto, 0, 255).astype(F32)
        return o

    def en(self, t):
        L, d, lam = self.L, self.d, self.L.lam
        xs = np.arange(1920 * SS) / SS
        s = self.s(xs, t)
        C = self.fon.copy()
        q0, q1 = s <= NADA, s >= 1 - NADA
        if q0.any():
            C[:OR * SS, q0] = self.ant[:OR * SS, q0]
        if q1.any():
            C[:OR * SS, q1] = self.d.C[:OR * SS, q1]
        # el agua que aún no se ha movido, o que todavía asoma entre las pinceladas nuevas
        i = lam.fijas[t < T0 + self.lejos(lam.m[lam.fijas, 0]) + CAMBIA]
        if len(i):
            lam.pinta(C, L.colores_agua(t), sel=i)
        # lo del agua sube (va por detrás). Cuentan todos los trazos que pisan la parte que gira, aunque su centro no esté en ella
        ma, mi = self.puntas(self.B, t)
        da(C, self.gira(self.B, t, False, np.nonzero((ma > 0) & (mi < 1) & (t > self.sale))[0]))
        C[:OR * SS, q1] = self.d.C[:OR * SS, q1]
        for R in d.piezas(t):
            sr = self.s(MO.centro(R)[:, 0], t)
            if (sr <= 0).any():
                da(C, EL.al_agua(MO.toma(R, np.nonzero(sr <= 0)[0]), t, viento=.8))
            da(C, self.gira(R, t, False, np.nonzero(sr > 0)[0]))
        sube = C[BORDE].copy()
        # lo de arriba baja
        sa = self.s(self.ca[:, 0], t)
        cae = t < np.where(self.ca[:, 0] > 1640, T0 + 1.20 + .17 * self.az, T0 + self.lejos(self.ca[:, 0]) + GIRA + .30)      # junto al borde se retiran una a una
        E = C.copy() if q0.any() else None
        da(C, self.gira(self.A, t, True, np.nonzero((self.puntas(self.A, t)[0] > 0) & cae)[0]))
        if q0.any():                                                            # donde nada se ha movido aún, solo entra lo que le pasa por delante
            da(E, self.gira(self.A, t, True, np.nonzero((sa > .02) & cae)[0]))
            C[:, q0] = E[:, q0]
        # y donde ya ha caído, el agua vuelve a tener sus pinceladas de siempre
        la = d.lago()
        nace = T0 + self.lejos(la.m[:, 0]) + GIRA - .16 + .20 * la.az
        p = np.clip((t - nace) / .10, 0, 1)
        j = la.fijas[p[la.fijas] > 0]
        if len(j):
            la.pinta(C, la.colores(t, d.pasto()[0], .85), prog=p.astype(F32), sel=j)
        # las pinceladas del agua asoman un poco sobre la orilla: ahí vuelve lo de arriba, lo de antes o lo que ya ha subido
        X = C[BORDE]
        X += (self.ant[BORDE] - X) * (1 - np.clip(s / .05, 0, 1))[None, :, None]
        X += (sube - X) * np.clip((s - .93) / .07, 0, 1)[None, :, None]
        # la pastora y el yak, encima: arriba, los suyos; al girar, los mismos trazos; y ya del revés, el agua empieza a moverlos
        if (s < 1).any():
            m = float(CA.suave(T0 + .92, T0 + 1.33, t))
            S = L.sombras()
            v = np.nonzero(np.random.default_rng(3).random(len(S['cnt'])) >= m)[0]       # la sombra se retira pincelada a pincelada: en el agua ya está
            if len(v):
                da(C, self.gira(S, t, True, v))
            for A, R in L.trazos_gente(T0 - .2 * float(CA.suave(T0, T0 + .9, t))):      # acaban en la postura en que el agua los recuerda (19,4 s)
                if self.s(MO.centro(R)[:, 0], t).max() <= NADA:
                    A.mancha(C, R)
                G = self.gira(R, t, True)
                if m > 0:
                    H = EL.al_agua(R, t, viento=.8)
                    G = dict(G, **{k: (G[k] * (1 - m) + H[k] * m).astype(F32) for k in ('P', 'c0', 'c1')})
                da(C, G)
        else:
            da(C, EL.al_agua(d.pasto()[1], t, viento=.8))
        return CA.orilla(C, t=t)
