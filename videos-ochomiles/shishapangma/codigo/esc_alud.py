"""esc_alud.py — 33,6–48,2 s. La última púa crece hasta ser la cara sur; llegan tres. Luego, el blanco: arriba no queda nada y abajo el agua los guarda.
Uno vuelve, solo, y se va. Los años caen uno encima de otro sobre el blanco; debajo, el hielo se los lleva hondo y despacio los va devolviendo.
"""
import os

import cv2
import numpy as np

import capas as CA
import elenco as EL
import esc_peine as EP
import fondos as FO
import guion as GU
import letras as LE
import montes as MT
import motor as MO
import puas as PU
from base import F32, Ctx, blur, lum, mix, smooth
from capas import OR, SS, TINTA, c_, da, suave

T0, PINTA = 33.6, 34.80
ESC = .80
XS = (1205.0, 1345.0, 1500.0)                                                   # dónde está cada uno de los tres
VUELVE, GIRA, SIGUE = 38.2, 39.7, 42.1                                           # se pinta el que vuelve; levanta la cabeza y se va; ya es un paso que se repite
PASO, ZANCADA = .9, .54                                                         # segundos y metros de cada paso
BLANCO = c_(238, 240, 243)
RU = np.radians(118.0)
CX, CY, CUA, CEL = 138, 372, 300, 184                                           # las cifras de los años: sitio, cuerpo y ancho de cada una


def reflejo_cara():
    return FO.devuelve(CA.reducido(FO.cuadro('cara').astype(F32), 0, 540) if FO.cuadro('cara').shape[0] == 1080 else FO.cuadro('cara').astype(F32), fondo=(20, 50, 112), hondo=.24, tinte=(.82, .89, .98))


def lago_cara():
    A = reflejo_cara()
    return A, CA.Lamina('agua_cara', A)


# ---------------------------------------------------------------- los lienzos por los que pasa
def capas_cara(t_montana=None):
    """la cara sur en dos manos: el cielo y el monte; y un repaso junto al filo"""
    R = FO.trazos('cara')
    cr = MT.sitio('cara')['cresta']
    c = MO.centro(R)
    d = c[:, 1] - cr[np.clip(c[:, 0], 0, 1919).astype(int)]
    return R, c, d


def fondo_cara():
    f = MO.CACHE + 'base_cara.npy'
    if not os.path.exists(f):
        C = EP.fondo()
        C[:OR * SS] = FO.cuadro('cara').astype(F32)
        MO.guarda_base('cara', C)
    return MO.lee_base('cara')


def blanco():
    """el blanco, a brochazos de lado a lado, y encima una mano más menuda → dos registros y sus horas (desde 0)"""
    f = MO.CACHE + 'v_blanco.npz'
    if not os.path.exists(f):
        o, t = [], []
        r = np.random.default_rng(99)
        for i in range(14):
            y = -4 + i * 42
            a, b = (-60, 1980) if i % 2 else (1980, -60)
            q = CA.brochazo(a, b, y, 74, seed=200 + i, n=22, col=BLANCO * r.uniform(.965, 1.015), seco=.16, cae=r.uniform(-16, 16), k=34, onda=3.4)
            q['w0'], q['w1'] = q['w0'] * 1.5, q['w1'] * 1.5
            o.append(q); t.append(np.full(len(q['cnt']), .020 * i) + .05 * r.random(len(q['cnt'])))
        G = MO.junta(*o)
        G['P'][:, 1] = np.minimum(G['P'][:, 1], 534)
        C = fondo_cara()
        da(C, G)
        g = Ctx(1920, 540, 77)
        n = g.fbm(2.4, 4) - .5
        T = BLANCO * (1 + .10 * n)[..., None]
        T = mix(T, c_(200, 212, 230), (.55 * smooth(.02, .30, n) + .18 * smooth(300, 540, np.arange(540))[:, None])[..., None])
        R2, _ = FO.pinta(T.astype(F32), np.full((540, 1920), 2, np.uint8), .10 * (g.fbm(3, 2) - .5) * np.ones((540, 1920), F32), seed=77, mano=[(26, 84, 5), (14, 70, 6), (7.5, 58, 8)], base=C[:OR * SS])
        y = MO.centro(R2)[:, 1]
        t2 = .20 + .26 * y / 540 + np.array((0, 0, .06, .12, .18))[R2['fase']] + .05 * r.random(len(y))
        np.savez(f, tg=np.concatenate(t), t2=t2, **{'g_' + k: v for k, v in EL.limpio(G).items()}, **{'r_' + k: v for k, v in EL.limpio(R2).items()})
    d = np.load(f)
    return {k[2:]: d[k] for k in d.files if k.startswith('g_')}, d['tg'], {k[2:]: d[k] for k in d.files if k.startswith('r_')}, d['t2']


def fondo_blanco():
    f = MO.CACHE + 'base_blanco.npy'
    if not os.path.exists(f):
        G, tg, R2, t2 = blanco()
        C = fondo_cara()
        MO.seca([MO.Quieta(G, tg, .16), MO.Quieta(R2, t2, .10)], C, 99.0)
        MO.guarda_base('blanco', C)
    return MO.lee_base('blanco')


def cifras():
    """las diez cifras, a pincel y con tinta → {cifra: trazos con el origen en su esquina}"""
    w = [LE.ancho(str(k), 'ano', CUA) for k in range(10)]
    R = CA.rotulo('cifras', [(str(k), 'ano', CUA, 60 + 184 * k + (CEL - w[k]) / 2, CY) for k in range(10)], np.ones((540, 1920, 3), F32) * BLANCO, col=TINTA, mano=((17, 60, None), (9.5, 44, 9)), punta=((5.4, 34, 9), (3.2, 26, 9)))
    o = {}
    x = MO.centro(R)[:, 0]
    de = np.argmin([np.abs(x - 60 - 184 * k - CEL / 2) - w[k] / 2 for k in range(10)], 0)      # de qué cifra es cada pincelada: las anchas se salen un poco de su casilla
    for k in range(10):
        q = MO.toma(R, np.nonzero(de == k)[0])
        q['P'] = q['P'] - c_(60 + 184 * k, 0)
        o[k] = q
    return o


def anos():
    """los años, uno encima de otro: se tapa solo la cifra que cambia → registro, horas y cuáles quedan a la vista al final (2016)"""
    D = cifras()
    w = [LE.ancho(str(k), 'ano', CUA) for k in range(10)]
    r = np.random.default_rng(1999)
    o, t, v = [], [], []
    ant, dueno = '    ', {}
    n = 0
    for k, T in enumerate(GU.ANOS):
        s = str(1999 + k)
        for j in range(4):
            if s[j] == ant[j]:
                continue
            x = CX + CEL * j
            if ant[j] != ' ':
                for z, m in enumerate((10, 9)):                                  # dos manos: la segunda cae en las juntas de la primera, y no asoma nada de lo tapado
                    P = np.zeros((m, 6, 2), F32)
                    a = x + (CEL - w[int(ant[j])]) / 2 - 8 + r.uniform(-3, 3, (m, 1))  # desde donde empieza la tinta: a la de al lado no se la toca
                    P[..., 0] = a + (x + CEL + 8 + r.uniform(-6, 4, (m, 1)) - a) * np.linspace(z, 1 - z, 6)[None]
                    P[..., 1] = (CY - .83 * CUA + (np.arange(m) + .5 + .5 * z) * .90 * CUA / 10)[:, None] + r.normal(0, 1.5, (m, 1)) + r.normal(0, 2, (m, 1)) * np.linspace(-1, 1, 6)[None]
                    q = MO.registro(P, (34 - 6 * z) * r.uniform(.95, 1.1, m), BLANCO * r.uniform(.96, 1.0, (m, 1)), seco=.16 - .06 * z, seed=int(1e4 + 40 * k + j + 2e4 * z))
                    o.append(q); t.append(T - .07 + .04 * z + .045 * np.arange(m) / m); v.append(np.full(m, -1))
                if j and s[j - 1] == ant[j - 1]:                                 # y si aun así le ha comido el canto, se le repasa
                    q = dict(D[int(s[j - 1])])
                    q['P'] = q['P'] + c_(x - CEL, 0)
                    b = np.maximum.reduceat(q['P'][:, 0], q['ini'].astype(int)) + q['w0'] / 2
                    i = np.nonzero(b > a.min() - 4)[0]
                    if len(i):
                        o.append(EL.limpio(MO.toma(q, i))); t.append(T - .005 + .02 * np.arange(len(i)) / len(i)); v.append(np.full(len(i), dueno[j - 1]))
            q = dict(D[int(s[j])])
            q['P'] = q['P'] + c_(x, 0)
            c = MO.centro(q)
            nv = np.searchsorted(np.unique(q['fase']), q['fase'])
            o.append(EL.limpio(q)); t.append(T + .02 + .10 * (c[:, 0] - x) / CEL + .025 * nv + .02 * r.random(len(c))); v.append(np.full(len(c), n))
            dueno[j] = n
            n += 1
        ant = s
    v = np.concatenate(v)
    return MO.junta(*o), np.concatenate(t), np.isin(v, list(dueno.values()))


def fondo_anos():
    """el blanco con todos los años borrados: lo que queda cuando el último se levanta"""
    f = MO.CACHE + 'base_anos.npy'
    if not os.path.exists(f):
        R, t, vis = anos()
        C = fondo_blanco()
        o = np.argsort(t, kind='stable')
        da(C, MO.toma(R, o[~vis[o]]))
        MO.guarda_base('anos', C)
    return MO.lee_base('anos')


# ---------------------------------------------------------------- el hielo
GRUESO = np.array((31, 22, 36, 26, 19, 38, 24, 30), float)                      # lo que dejó cada invierno: ninguno nieva igual
NUEVAS = len(GRUESO)
HONDO = float(GRUESO.sum())


def hielo():
    """300 filas de nieve por venir y, debajo, el hielo de siempre: bandas"""
    g = Ctx(1920, 1080, 88)
    y = np.arange(1080, dtype=F32)[:, None] - 300
    y = y + 9 * (g.fbm(1.3, 3) - .5)[:1080] * 2
    v = np.clip(y / 540, 0, 1)
    A = mix(c_(112, 152, 204), c_(38, 78, 150), smooth(0, .45, v)[..., None])
    A = mix(A, c_(14, 38, 100), smooth(.35, 1.0, v)[..., None])
    b = np.sin(y / 17.0 + 1.4 * np.sin(y / 61.0)) * .5 + .5
    A = A * (.93 + .12 * b)[..., None]
    bor = np.concatenate([[0], np.cumsum(GRUESO), [HONDO + 60, HONDO + 130]])
    k = np.clip(np.searchsorted(bor, -y, 'right') - 1, 0, len(bor) - 2)
    f = np.clip((-y - bor[k]) / (bor[k + 1] - bor[k]), 0, 1).astype(F32)
    to = np.random.default_rng(5).uniform(.90, 1.03, len(bor))[k][..., None].astype(F32)
    N = mix(c_(206, 218, 234), c_(150, 180, 218), smooth(0, 1, f)[..., None]) * to
    N = mix(N, c_(96, 116, 156), (.8 * smooth(.12, .0, f))[..., None])             # la raya de polvo de cada verano
    return np.where((y < 0)[..., None], N, A).astype(F32)


def hunde(t):
    """cuántos píxeles de nieve tienen encima"""
    T = np.array(GU.ANOS)
    e = lambda a: float(suave(a, a + .34, t))
    return sum(g * e(a) for g, a in zip(GRUESO, T[:NUEVAS])) - sum(g * e(a) for g, a in zip(GRUESO[::-1], T[-NUEVAS:]))


def deriva(t):
    """y cuánto los ha llevado el hielo, valle abajo"""
    return -168.0 * float(np.clip((t - 41.6) / 6.6, 0, 1) ** 1.15)


class Alud(MO.Escena):
    nombre = 'alud'

    def __init__(self):
        super().__init__()
        self.empieza(EP.fondo())
        q = PU.puas()
        self.osc, self.luz, self.lp = q['osc'], q['luz'], CA.Lamina('agua_puas', q['luz'])
        self.ref, self.lam = lago_cara()
        r = np.random.default_rng(33)
        # ---------------------------------------- la última púa se da la vuelta y crece hasta ser la cara sur
        m = self.lp.m
        k = q['quien'][np.clip(m[:, 1], 0, 539).astype(int), np.clip(m[:, 0], 0, 1919).astype(int)].astype(int)
        i = np.nonzero((k == 13) & (self.lp.ag.R['fase'] >= 3))[0]
        self.enc = (k >= 0).astype(F32)                                          # las del agua de alrededor nunca se encendieron
        A = self.lp.registro(self.lp.colores(T0, self.luz, .8), i)
        R, c, d = capas_cara()
        mon = (d > -4)
        al = np.clip((540 - c[:, 1]) / 448, 0, 1)
        nv = np.array((0, 0, 0, .05, .13, .21, 0))[R['fase']]
        t = np.zeros(len(d))
        cie = ~mon
        lj = np.abs(c[:, 0] - 1500) / 1500
        t[cie] = (33.66 + .42 * lj + .50 * (540 - c[:, 1]) / 540 + np.array((0, 0, .06, .13, .20, .27, .33))[R['fase']] + .06 * r.random(len(d)))[cie]
        v1 = mon & (R['fase'] == 1)
        t[v1] = (33.66 + .45 * al + .16 * lj)[v1]
        v6 = mon & (R['fase'] >= 5)                                              # lo menudo se pinta ya en su sitio
        t[v6] = (34.24 + .36 * al + .20 * lj + .14 * r.random(len(d)) + .17 * (R['fase'] == 6))[v6]
        v = np.nonzero(mon & (R['fase'] >= 2) & (R['fase'] <= 4))[0]
        B = MO.toma(R, v)
        cb, ca = c[v], MO.centro(A)
        T_ = 33.60 + .40 * al[v] + .12 * lj[v] + nv[v]
        orden = {}
        pa = np.stack([(ca[:, 0] - 1772) / 150, (ca[:, 1] - 540) / 333], 1)
        pb = np.stack([(cb[:, 0] - 955) / 900, (540 - cb[:, 1]) / 448], 1)
        self.mu = CA.Muda(A, B, lambda a, b, z: 33.60 + .34 * np.clip((540 - b[:, 1]) / 448, 0, 1) + .16 * np.abs(b[:, 0] - 1500) / 1500 + .05 * z, lambda a, b, z: .52 + .12 * z, arco=.12, pos=(pa, pb))
        # lo menudo aterriza después que lo grueso
        self.mu.t = self.mu.t + np.array((0, 0, 0, .05, .13, .21, 0))[B['fase'][self.mu.ib]]
        t[v] = self.mu.posada(len(v))
        tar = np.where(np.isin(np.arange(len(t)), v), 1e-3, .10)
        rep = np.nonzero(cie & (d > -20) & (R['fase'] >= 3))[0]                    # el cielo, repasado junto al filo
        self.quietas = [MO.Quieta(MO.toma(R, np.nonzero(cie)[0]), t[cie], .12), MO.Quieta(MO.toma(R, np.nonzero(mon)[0]), t[mon], tar[mon]), MO.Quieta(MO.toma(R, rep), 34.95 + .05 * R['fase'][rep] + .06 * r.random(len(rep)), .08)]
        self.moja = 33.70 + .55 * np.abs(self.lam.m[:, 0] - 1772) / 1772 + .16 * self.lam.m[:, 1] / 540 + .14 * self.lam.az + np.array((0, 0, .04, .10, .16, .22, .26))[self.lam.ag.R['fase'].astype(int)]
        # ---------------------------------------- los dos de antes se hacen tres
        self.tres = [EL.Figura(n, ESC, ciclo=3.8) for n in ('e99a', 'e99b', 'e99c')]
        h = EP.Hombres(andando=False)
        self.dos, self.pies = MO.junta(*[h.hombre(i, T0)[0] for i in (1, 0)]), [h.pie(i, T0) for i in (0, 1)]
        self.mg = CA.Muda(self.dos, MO.junta(*self.cordada(PINTA)), lambda a, b, z: T0 + .10 * z, lambda a, b, z: PINTA - T0 - .14 + .04 * z, arco=.16, seed=9)
        # ---------------------------------------- el blanco
        G, tg, R2, t2 = blanco()
        self.bl = [MO.Quieta(G, tg + GU.ALUD, .16), MO.Quieta(R2, t2 + GU.ALUD, .10)]
        self.solo, self.gi = EL.Figura('e99s', ESC, ciclo=3.8), EL.Figura('e99g', ESC)
        self.va = EL.Figura('e99c_va', ESC, ciclo=2 * PASO, avance=(2 * ZANCADA * np.sin(RU), 0, 2 * ZANCADA * np.cos(RU)))
        self.ms = CA.Muda(self.tres[2].en(VUELVE % 3.8, XS[2]), self.solo.en((VUELVE + .8) % 3.8, XS[2]), lambda a, b, z: VUELVE + .2 * z, .6, arco=.03)
        R, t, _ = anos()
        self.an = MO.Quieta(R, t, .07)
        self.hi = hielo()
        self.hiela = 41.35 + .9 * self.lam.az + .55 * (1 - self.lam.m[:, 1] / 540)

    # -------------------------------------------------------------- quién está arriba
    def cordada(self, t):
        return [f.en(t % 3.8, x) for f, x in zip(self.tres, XS)]

    def donde(self, t):
        """el que vuelve, yéndose hacia la derecha y un poco hacia el fondo → su sitio en la nieve (m), el píxel que pisa y cuánto mengua"""
        q = t - 40.05
        v = ZANCADA / PASO
        x, z = -.2501 + np.sin(RU) * v * q, .1484 + np.cos(RU) * v * q
        o = self.gi.cam.pon(np.array([[0, 0, 0], [x, 0, z]], F32))[:, 0]
        return (x, z), XS[2] + ESC * float(o[1] - o[0]), 26.0 / (26.0 - z)

    def vuelve(self, t):
        """está de pie, con la cabeza baja; la levanta, se gira sobre los pies y echa a andar. El cuerpo se va antes que la mirada. La cara no se le ve"""
        S = []
        u1, u2 = float(np.clip((t - GIRA) / .20, 0, 1)), float(np.clip((t - SIGUE) / .22, 0, 1))
        if u1 < 1:
            S.append((self.solo.en(t % 3.8, XS[2]), u1, 0))
        if u1 > 0 and u2 < 1:
            k = self.donde(t)[2]
            S.append((self.gi.en(t, XS[2], 542 + 144 * max(1 - k, 0)), u1 if u1 < 1 else u2, 1 if u1 < 1 else 0))
        if u2 > 0:
            _, x, k = self.donde(t)
            v = ZANCADA / PASO
            t0 = 2 * PASO + (t - 40.05) % (2 * PASO)
            pz = np.cos(RU) * v * t0
            S.append((self.va.en(t0, x, esc=k * (26.0 - pz) / 26.0, pie=(np.sin(RU) * v * t0, pz)), u2, 1))
        if len(S) == 1:
            return S[0][0]
        o = []
        for R, u, k in S:                                                        # una pintura releva a la otra, trazo a trazo
            z = np.random.default_rng(8).random(len(R['cnt']))
            o.append(MO.toma(R, np.nonzero(z < 1.3 * u if k else z > 1.3 * u - .3)[0]))
        return MO.junta(*o)

    def solitario(self, t):
        """→ registro y avance"""
        if t < VUELVE or t > 47.9:
            return None, None
        R = self.vuelve(t)
        return EL.crece(R, (t - VUELVE) / .85) if t < VUELVE + .85 else (R, None)

    @staticmethod
    def sombra(C, xs, t, k=1.0, col=(120, 140, 192)):
        """en la nieve, hacia la izquierda"""
        r = np.random.default_rng(6)
        for j, x in enumerate(xs):
            n = 9
            e = np.linspace(0, 1, 7)[None]
            P = np.zeros((n, 7, 2), F32)
            P[..., 0] = x + 26 - r.uniform(90, 190, (n, 1)) * e * k
            P[..., 1] = OR - 6 + r.uniform(-4, 5, (n, 1)) - 5 * e
            da(C, MO.registro(P, r.uniform(3, 6.5, n), col * r.uniform(.92, 1.06, (n, 1)), seco=.5, seed=70 + j))
        return C

    # -------------------------------------------------------------- pintar
    def lienzo(self, t):
        if t < 37.5:
            MO.seca(self.quietas, self.C, t)
            C = self.C.copy()
            for q in self.quietas:
                q.vivos(C, t)
        else:
            if not hasattr(self, 'cb'):
                self.cb = fondo_blanco()
            self.an.fija(self.cb, t)
            C = self.cb.copy()
            self.an.vivos(C, t)
        return self.encima(C, t)

    def arriba(self, C, t):
        if t < PINTA:
            da(C, self.mu.en(t, True))
            if t > T0 + .9:
                self.sombra(C, XS, t, float(suave(T0 + .9, PINTA, t)))
            return self.mg.pasa(C, self.dos, t)
        if t < 37.5:
            self.sombra(C, XS, t)
            for R in self.cordada(t):
                da(C, R)
            for q in self.bl:                                                    # y el blanco pasa por encima de todo
                q.vivos(C, t)
            return C
        R, p = self.solitario(t)
        if R is not None:
            if t > VUELVE + .4:
                d = (self.donde(t)[1] - XS[2]) / 9.0
                x = XS[2] + 6 + 9.0 * float(np.logaddexp(0, d))                  # quieta mientras gira; luego, con él
                self.sombra(C, (x,), t, float(suave(VUELVE + .4, VUELVE + 1.0, t)), (176, 190, 216))
            da(C, R, p)
        return C

    def agua(self, C, t):
        lam = self.lam
        if t < self.moja.max() + .12:
            self.lp.pinta(C, self.lp.mezcla(self.enc, self.lp.colores(t, self.osc, .8), self.lp.colores(t, self.luz, .8)))
            p = np.clip((t - self.moja) / .10, 0, 1)
            j = np.nonzero(p > 0)[0]
            if len(j):
                lam.pinta(C, lam.colores(t, self.ref, .85), prog=p.astype(F32), sel=j)
        else:
            vi = .85 - .73 * float(suave(41.2, 43.4, t))                          # se va helando: la ola se para
            X = lam.colores(t, self.ref, vi)
            if t > self.hiela.min():
                Y = lam.colores(t, self.hi, vi, dya=300.0 - hunde(t), dyb=300.0 - hunde(t), brillo=.10)
                X = lam.mezcla(np.clip((t - self.hiela) / .30, 0, 1), X, Y)
            lam.pinta(C, X)
        # ---------------------------------------- lo que guarda el agua
        if t > T0 + .75:
            L = self.cordada(t)
            if t >= VUELVE:                                                      # el que vive se lleva su reflejo
                L[2] = self.ms.en(t) if t < VUELVE + .8 else (self.vuelve(t) if t < 47.9 else None)
            for i, R in enumerate(L):
                if R is None:
                    continue
                f = float(suave(41.4, 43.0, t))
                h = hunde(t) if i < 2 else 0.0
                q = EL.al_agua(R, t, viento=.8 - .7 * f, azul=(16 + 14 * f, 44 + 26 * f, 104 + 34 * f), k=.42 + (.10 + .30 * h / HONDO) * f * (i < 2))
                q['P'] = q['P'] + c_(deriva(t) if i < 2 else 0, h)
                if t < T0 + 1.45:
                    q, p = EL.crece(q, (t - T0 - .75) / .7)
                    da(C, q, p)
                else:
                    da(C, q)
        return C

    def encima(self, C, t):
        C = self.arriba(C, t)
        D = C[:OR * SS].copy()
        C = self.agua(C, t)
        CA.tapa_borde(C, D)
        if t < T0 + .4:                                                          # la sombra de los de antes se recoge hacia sus pies
            for x in self.pies:
                EP.Peine.sombra(self, C, x, t, 1 - float(suave(T0, T0 + .4, t)))
        return CA.orilla(C, t=t)
