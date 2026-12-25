"""esc_amarres.py — 76–88 s. La carga toca el suelo. La misma cuerda, ahora en la mano de quien la trajo: tira, el nudo salta y la lona cae.
Lo que tapaba la carga se queda arriba y es el cielo. De la montaña vienen ellos, sin peso, y el primero llega hasta nosotros."""
import json
import os

import cv2
import numpy as np

import andar as AN
import camaras as CM
import capas as CA
import finales as FN
import fondos as FO
import guion as GU
import letras as LE
import mirada as MI
import motor as MO
import piel as PI
import raster as RA
import tomas as TO
from base import F32, blur, lum, mix, smooth
from capas import SS, U, Suelo, c_, camara, figura, paleta, suave, suerte
from esc_cordada import cable
from tomas import TC, TOMAS

K0 = GU.SUELTA                                                                 # 76,0: el golpe de la carga en el suelo
SALTA = 116 * GU.PASO                                                          # 77,33: salta el nudo
CAE = 80.30                                                                    # cae la lona
RESPIRA = [k * GU.PASO for k in range(117, 121)]                               # 78,0 · 78,67 · 79,33 · 80,0: los golpes que la hacen vibrar
CLARO, OSCURO, GRUESO = (232, 220, 192), (112, 104, 116), 27.0
NU = np.array((836.0, 700.0))                                                  # el nudo, en pantalla
TITULO = [(a, b, x) for e, a, b, x in GU.TEXTOS if e == 'titular'][0]

abre = lambda p: (1 - (1 - np.clip(p, 0, 1)) ** 1.7).astype(F32)


def surco(x):
    """por dónde pasa la cuerda en la lona"""
    x = np.asarray(x, float)
    return 740 - .055 * (x - 960) - 30 * np.exp(-((x - FN.NUDO[0]) / 260) ** 2)


# ---------------------------------------------------------------- la cuerda y su nudo
def tiro(t):
    """cuánto lleva recogido la mano: dos tirones, cada uno acaba en su golpe"""
    a, b = K0 + GU.PASO, SALTA
    return .44 * suave(a - .34, a + .02, t) + .56 * suave(b - .40, b + .02, t) - .035 * np.sin(np.pi * np.clip((t - 76.10) / .30, 0, 1))


def amarre(C, t, puno, crece=1.0):
    """la cuerda que ata la carga, el nudo con su lazada y el cabo que va a la mano. puno: por dónde la agarra. crece: cuánto se ha tendido ya"""
    if t < SALTA:
        k = max(tiro(t), 0.0)
        te = np.exp(-max(t - K0, 0) / .16) * np.sin(2 * np.pi * 9 * (t - K0)) if t >= K0 else 0.0
        for x0, x1, s in ((-60, NU[0] - 14, -1), (NU[0] + 14, 1990, 1)):
            n = 40
            x = np.linspace(NU[0], x0 if s < 0 else x1, n)
            x = NU[0] + (x - NU[0]) * crece
            y = surco(x) + (NU[1] + 4 - surco(NU[0])) * np.exp(-((x - NU[0]) / 90) ** 2) + 9 * te * np.sin((x - NU[0]) / 210.0)
            cable(C, np.stack([x, y], -1), GRUESO, CLARO, OSCURO, seed=11 + s, t=t)
        if crece < .3:
            return
        lazada(C, 1 - k, t)
        a = NU + (16, -4)
        L = puno - a
        s = np.linspace(0, 1, 18)[:, None]
        no = np.array((-L[1], L[0])) / (np.hypot(*L) + 1e-6)
        fl = 10 * (1 - suave(76.36, 76.62, t))
        cable(C, a + L * s + F32((0, 1)) * fl * np.sin(np.pi * s) + no * 7 * te * np.sin(2 * np.pi * s), GRUESO, CLARO, OSCURO, seed=8, t=t)
        vueltas(C, k)
        return
    u = t - SALTA
    # las dos mitades, sueltas: el latigazo se va por los lados y lo que queda cae
    for s, x1 in ((-1, -60.0), (1, 1990.0)):
        v = max(u - .03 * (s > 0), 0)
        p = v / .46
        if p >= 1:
            continue
        x0 = NU[0] + s * 16 + s * (abs(x1 - NU[0]) + 160) * (p ** 1.55)
        x = np.linspace(x0, x1 + s * 60, 44)
        d = np.abs(x - x0)
        w = np.exp(-d / 330) * np.sin(d / 62 - 21 * v) * 74 * min(v / .07, 1) * (1 - p) ** .5
        cable(C, np.stack([x, surco(x) + w + 620 * v * v * np.exp(-d / 900)], -1), GRUESO, CLARO, OSCURO, seed=11 + s, t=t)


def lazada(C, l, t):
    """la lazada: cada tirón la encoge, y al final se la traga el nudo"""
    if l < .03:
        return
    L = 250 * l
    s = np.linspace(0, 1, 30)
    an = np.radians(112 - 10 * (1 - l))
    an_ = 46 * l ** .6 + 5
    x = L * np.sin(np.pi * s) ** .85
    y = an_ * np.sin(2 * np.pi * s) * (.55 + .45 * np.sin(np.pi * s))
    P = NU + (-6, 6) + np.stack([x * np.cos(an) - y * np.sin(an), x * np.sin(an) + y * np.cos(an)], -1)
    P[:, 0] += 5 * np.sin(4.4 * t) * l * np.sin(np.pi * s)
    cable(C, P + (9, 12), GRUESO * .9, (24, 38, 98), (16, 26, 74), seed=14)           # su sombra sobre la lona
    cable(C, P, GRUESO * .92, CLARO, OSCURO, seed=15, t=t)
    # el cabo corto, deshilachado
    b = NU + (8, 8)
    q = np.linspace(0, 1, 9)[:, None]
    P = b + F32((62, 96)) * q + F32((14, -6)) * np.sin(np.pi * q)
    cable(C, P + (8, 10), GRUESO * .86, (24, 38, 98), (16, 26, 74), seed=16)
    cable(C, P, GRUESO * .88, CLARO, OSCURO, seed=17, t=t)
    r = np.random.default_rng(3)
    e = P[-1]
    n = 13
    d = np.radians(58 + r.normal(0, 21, n))
    la = r.uniform(12, 30, n)
    X = e + r.normal(0, 5, (n, 2)) * (1, .5)
    CA.da(C, MO.registro(np.stack([X, X + .5 * la[:, None] * np.stack([np.cos(d), np.sin(d)], -1) + r.normal(0, 2, (n, 2)), X + la[:, None] * np.stack([np.cos(d + .2), np.sin(d + .2)], -1)], 1), r.uniform(2.2, 4.4, n), c_(*CLARO) * r.uniform(.72, 1.02, n)[:, None], r.integers(0, 2 ** 30, n).astype(np.uint32), .3))


def vueltas(C, k):
    """el nudo: dos vueltas cruzadas, apretadas, que se aflojan un poco antes de saltar"""
    z = 1 + .16 * suave(.62, 1.0, k)
    for a, of, la, se in ((74, (-13, 1), 66, 21), (118, (5, -2), 70, 22), (66, (17, 3), 58, 23)):
        a = np.radians(a)
        d = np.array((np.cos(a), np.sin(a)))
        n = np.array((-d[1], d[0]))
        s = np.linspace(-1, 1, 11)[:, None]
        P = NU + np.array(of) * z + d * s * la * .5 * z + n * 9 * (1 - s * s) * (1 if a > 1.5 else -1)
        cable(C, P + (4, 6), GRUESO * 1.02, (30, 36, 70), (22, 26, 58), seed=se + 7)
        cable(C, P, GRUESO * .98, CLARO, OSCURO, seed=se)


# ---------------------------------------------------------------- las letras, estarcidas en la lona
class Titular:
    def __init__(self, base=560.0):
        a, b, x = TITULO
        fu, _, ejes, esp, _ = LE.ESTILOS['titular']
        cu = 168
        al, an, m = LE.linea(x.upper(), fu, cu, ejes, esp, k=2)
        self.cu, an0 = cu, an
        if an > 1640:
            cu = int(cu * 1640 / an)
            al, an, m = LE.linea(x.upper(), fu, cu, ejes, esp, k=2)
            self.cu = cu
        H, W = 1080 * SS, 1920 * SS
        self.m, self.t = np.zeros((H, W), F32), np.full((H, W), 1e9, F32)
        x0, y0 = int((960 - an / 2 - m) * SS), int((base - 1.25 * cu) * SS)
        self.caja = (slice(y0, y0 + al.shape[0]), slice(x0, x0 + al.shape[1]))
        self.m[self.caja] = al
        r = np.random.default_rng(4)
        # la brocha pica cada letra a golpes redondos, de izquierda a derecha
        yy, xx = np.mgrid[0:al.shape[0], 0:al.shape[1]].astype(F32)
        col = al.max(0) > .1
        lim = np.flatnonzero(np.diff(np.r_[0, col.astype(int), 0]))
        ini, fin = lim[::2], lim[1::2]
        d = np.full(al.shape, 1e9, F32)
        for i, f in zip(ini, fin):
            h0 = a + .72 * i / al.shape[1]
            for j in range(18):
                bx, by = i + r.random() * (f - i), (1.25 * cu - r.random() * .74 * cu) * SS
                w = .27 * cu * SS
                s = (slice(max(int(by - w), 0), int(by + w) + 1), slice(max(int(bx - w), i - 2, 0), min(int(bx + w) + 1, f + 2)))
                e = np.hypot(xx[s] - bx, yy[s] - by) / w
                d[s] = np.minimum(d[s], np.where(e < 1, h0 + j / 18 * .17 + .02 * e, h0 + .22))
            d[:, max(i - 2, 0):f + 2] = np.minimum(d[:, max(i - 2, 0):f + 2], h0 + .22)
        self.t[self.caja] = d
        g = blur(r.standard_normal((H // 2, W // 2)).astype(F32), 2.6) * 9 + blur(r.standard_normal((H // 2, W // 2)).astype(F32), 13) * 34
        g = cv2.resize(g / g.std(), (W, H), interpolation=cv2.INTER_LINEAR)
        self.g = np.clip(.94 - .24 * smooth(.5, 1.9, g) - .30 * smooth(1.6, 2.4, g), 0, 1).astype(F32)
        self.papel = np.repeat(np.repeat(MO.diente(), 2, 0), 2, 1) if MO.diente().shape[0] == H // 2 else MO.diente()

    def pon(self, C, t, luz, dx=None, dy=None):
        """luz: cuánto sol da en cada sitio de la lona (a tamaño de lienzo). dx, dy: adónde se ha ido la lona, por columnas"""
        a = self.m * self.g
        if t < TITULO[0] + 1.4:
            a = a * smooth(0, .05, t - self.t)
        l = luz
        if dy is not None:
            H, W = a.shape
            x, y = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))
            X, Y = x - dx[None] * SS, y - dy[None] * SS
            a = cv2.remap(a, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            l = cv2.remap(luz, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        ys = np.flatnonzero(a.max(1) > .004)
        if not len(ys):
            return C
        s = slice(ys[0], ys[-1] + 1)
        al = (a[s] * smooth(-2.3, -1.2, self.papel[s]) * .96)[..., None]
        C[s] += (c_(238, 231, 212) * l[s][..., None] - C[s]) * al
        return C


# ---------------------------------------------------------------- el polvo del golpe
class Polvo:
    def __init__(self, n=900, seed=6):
        r = np.random.default_rng(seed)
        self.x = np.stack([r.uniform(-80, 2000, n), r.uniform(1060, 1130, n)], -1)
        self.v = np.stack([r.normal(0, 130, n), -r.uniform(120, 1500, n) * r.random(n) ** .8], -1)
        self.s, self.vi, self.az, self.t0 = 2.2 + 26 * r.random(n) ** 7, r.uniform(.22, .85, n), r.random(n), .05 * r.random(n)

    def pon(self, C, t):
        z = t - K0 - self.t0
        q = np.nonzero((z > 0) & (z < self.vi))[0]
        if not len(q):
            return
        z = z[q, None]
        u = z / self.vi[q, None]
        p = self.x[q] + self.v[q] * (1 - np.exp(-3.2 * z)) / 3.2 + F32((0, 90)) * z * z
        e = self.v[q] / np.hypot(*self.v[q].T)[:, None]
        s = self.s[q, None] * (.6 + 1.5 * u) * (1 - u) ** .7
        c = mix(c_(74, 84, 132), c_(188, 176, 164), self.az[q, None] ** 1.3)
        CA.da(C, MO.registro(np.stack([p - e * (s * .8 + 5), p + (2, 0), p + e * (s * .8 + 5)], 1), np.maximum(s[:, 0], 1.6), c, (q * 11 + 3).astype(np.uint32), .55))


# ---------------------------------------------------------------- los lomos de morrena que cierran el llano
def lomos(hor=808.0, seed=12):
    """escombro amontonado por el hielo, de lejos: rompe la línea del horizonte. La luz viene de la izquierda"""
    r = np.random.default_rng(seed)
    x = np.arange(-60, 1990, 2.0)
    Rs = []
    for q, (alto, base, n, a, b, w) in enumerate(((25, 6, 1500, (118, 128, 158), (190, 190, 196), 4.6), (17, 13, 1700, (84, 80, 92), (172, 152, 130), 5.6))):
        z = sum(k * np.interp(x, np.arange(-200, 2200, L), r.normal(0, 1, len(np.arange(-200, 2200, L)))) for k, L in ((.8, 230), (.45, 74), (.22, 23)))
        y = alto * np.clip(.42 + .30 * blur(z.astype(F32)[None], 2)[0], .06, 1.3)
        g = np.gradient(y, x)
        xs = r.uniform(-50, 1980, n)
        u = r.random(n) ** .8
        i = np.clip(((xs + 60) / 2).astype(int), 0, len(x) - 1)
        ys = hor + base - (y[i] + base) * u
        la = r.uniform(5, 17, n)
        th = np.arctan(-g[i]) * u + r.normal(0, .20, n)
        e = np.stack([np.cos(th), np.sin(th)], -1) * la[:, None]
        l = np.clip(.42 + 1.5 * g[i] + .25 * r.normal(0, 1, n) + .22 * (u - .5), 0, 1)[:, None]
        P = np.stack([xs, ys], -1)
        o = np.argsort(u)
        Rs.append(MO.registro(np.stack([P - e, P + r.normal(0, .8, (n, 2)), P + e], 1)[o], (w * r.uniform(.5, 1.25, n))[o], mix(c_(*a), c_(*b), l)[o], r.integers(0, 2 ** 31, n).astype(np.uint32), .5))
    return MO.junta(*Rs)


# ---------------------------------------------------------------- la escena
class Amarres:
    nombre = 'amarres'

    def __init__(self):
        # la lona, tirante y suelta
        self.L = FO.cuadro('lona').astype(F32)
        S = FO.trazos('suelta')
        c, r = MO.centro(S), np.random.default_rng(7)
        q = (np.abs(c[:, 0] - 1838) < 95) & (np.abs(c[:, 1] - 488) < 60)              # junto al titular, un brochazo claro se leía como un signo más
        m = np.median(S['c0'][q], 0)
        S['c0'][q] = S['c1'][q] = np.where((lum(S['c0'][q]) > lum(m) + 14)[:, None], m * np.random.default_rng(71).uniform(.9, 1.06, q.sum())[:, None], S['c0'][q]).astype(F32)
        d = np.hypot(c[:, 0] - NU[0], (c[:, 1] - NU[1]) * 1.2)
        h = SALTA + .04 + .56 * np.clip(d / 1250, 0, 1.1) + np.array([0, 0, .04, .07, .10, .12])[np.minimum(S['fase'], 5)] + .05 * r.random(len(c))
        self.S = MO.Quieta(S, h, .12)
        self.cS = MO.centro(self.S.R)
        self.titulo = Titular()
        self.polvo = Polvo()
        # la mano
        self.H = PI.Actor([0.0, 1.0], *zip(*[AN.lee(TOMAS + n) for n in ('nud_coge', 'nud_tira')]))
        o, m, f, hor, cx = CM.bajo70(K0)
        self.cH = lambda dx, dy: camara(o, f, hor + dy, cx + dx, o + m)
        ps = np.array([n[0].startswith('piel') for n in self.H.noms])
        self.iP = np.unique(self.H.F[ps[self.H.I]])
        P = self.cH(0, 0).pon(self.H.malla(0.0)[2][self.iP])
        self.iP = self.iP[P[:, 0] < np.percentile(P[:, 0], 45)]                   # los dedos y los nudillos
        self.d0 = np.zeros(2)
        self.d0 = np.array((1100.0, 636.0)) - self.puno(76.0)
        self._mano = None
        # la vuelta
        T, reg, _, _ = FN.vuelta()
        y = np.where(reg > 1, np.arange(1080)[:, None], 5000).min(0).astype(F32)
        self.cresta = np.minimum(cv2.GaussianBlur(y[None], (0, 0), 1.6)[0], 1079)
        self.pinta_cielo(T)
        self.suelo, self.pal, self.lomos = Suelo(sol='a', seed=19), paleta(CA.MORRENA), lomos()
        self.gente = [self.uno(k, *q) for k, q in enumerate(TO.VUE)]
        self.gente = [q for q in self.gente if q]
        self.D = None

    # ------------------------------------------------ la mano
    def puno(self, t):
        """el centro del puño, en pantalla"""
        P = self.cH(*self.va(t)).pon(self.H.malla(max(tiro(t), 0))[2][self.iP])
        return .5 * (P[:, :2].min(0) + P[:, :2].max(0))

    def va(self, t):
        """y, con la cuerda suelta, el brazo se la lleva"""
        u = max(t - SALTA, 0)
        return self.d0 + np.array((150 * suave(0, .22, u) + 1500 * suave(.10, .80, u), 60 * suave(.05, .8, u)))

    def cabo(self, C, t):
        """lo que cuelga de la mano cuando el nudo ya no está"""
        u = t - SALTA
        p = self.puno(t) + (-38, 4)
        s = np.linspace(0, 1, 26)
        an = np.radians(178 - 92 * suave(.0, .55, u))                          # de tirante a colgando
        L = 300.0
        x = p[0] + L * s * np.cos(an) - 60 * s * suave(.1, .5, u)
        y = p[1] + L * s * np.sin(an) * (.35 + .65 * s) + 46 * np.sin(5.2 * s - 19 * u) * s * np.exp(-u / .40)
        cable(C, np.stack([x, y], -1), GRUESO, CLARO, OSCURO, seed=8, t=t)

    def guante(self, C, t):
        """el guante de Moro se deshace en pinceladas; debajo, la mano desnuda"""
        u = (t - K0) / .36
        if u >= 1:
            return
        if self._mano is None:
            import esc_mano as EM
            m = EM.Mano.__new__(EM.Mano)
            n = TO.nom('mor', 76.0) if TO.hecha(TO.nom('mor', 76.0)) else [TO.nom('mor', q) for q in TO.MOR if TO.hecha(TO.nom('mor', q))][-1]
            m.M = PI.Actor([76.0], *zip(AN.lee(TOMAS + n)))
            m.at = EM.partes(np.load(TOMAS + n + '.npz'))
            self._mano = m
        A = self._mano.M
        import json
        no = json.loads(str(np.load(TOMAS + [TO.nom('mor', q) for q in TO.MOR if TO.hecha(TO.nom('mor', q))][-1] + '.npz')['noms']))
        reg, _, Z = A.en(76.0, self._mano.camara(76.0), np.array([q[0] == 'guante' for q in no]))
        if not len(reg['cnt']):
            return
        c, z = MO.centro(reg), suerte(reg)
        import esc_mano as EM
        m, T = A.debajo
        f = PI.pliegues(Z, m, 11.0, .011)[np.clip((c[:, 1] / 2).astype(int), 0, 539), np.clip((c[:, 0] / 2).astype(int), 0, 959)]
        reg['c0'] = reg['c1'] = EM.cuero(reg['c0'], self._mano.at[reg['tri']], f)
        q = z > u * .9
        reg, c, z = MO.toma(reg, q), c[q], z[q]
        e = c - c.mean(0)
        e = e / (np.hypot(*e.T)[:, None] + 1e-3)
        v = (e * (120 + 900 * z[:, None] ** 2) + F32((60, -160))) * (u * .36) ** 1.0 + F32((0, 900)) * (u * .36) ** 2
        reg['P'] = reg['P'] + np.repeat(v, reg['cnt'], 0).astype(F32)
        k = F32(1 - .7 * u)
        reg['w0'], reg['w1'] = reg['w0'] * k, reg['w1'] * k
        CA.da(C, reg)

    # ------------------------------------------------ la caída de la lona
    @staticmethod
    def fuera(x, t):
        """cuánto ha caído la lona en cada columna, y cuánto se ha ido de lado"""
        z = np.maximum(t - CAE - .15 * np.abs(np.asarray(x, float) - NU[0]) / 1100, 0)
        return (.5 * 2900 * z * z + 60 * z).astype(F32), (26 * np.sin(np.asarray(x) / 95.0 + 5 * z) * np.minimum(z / .35, 1)).astype(F32)

    def libre(self, x, y):
        """a qué hora deja de tapar la lona cada sitio de la pantalla"""
        cr = self.cresta[np.clip(x.astype(int), 0, 1919)]
        d = np.maximum(y - cr, 0)
        z = (-60 + np.sqrt(3600 + 2 * 2900 * d)) / 2900
        return CAE + .15 * np.abs(x - NU[0]) / 1100 + z

    def pinta_cielo(self, T):
        """la lona de arriba no cae: se aclara y es el cielo; encima, las pinceladas de verdad"""
        c = self.cS
        arriba = c[:, 1] < self.cresta[np.clip(c[:, 0].astype(int), 0, 1919)] - 6
        S = {k: v for k, v in self.S.R.items()}
        self.A = MO.toma(S, arriba)
        self.B = MO.toma(S, ~arriba)
        self.cB = c[~arriba]
        ca = c[arriba]
        i, j = np.clip(ca[:, 1].astype(int), 0, 1079), np.clip(ca[:, 0].astype(int), 0, 1919)
        self.azul = T[i, j]
        cr = self.cresta[j]
        self.hA = CAE + .02 + .55 * np.clip((cr - ca[:, 1]) / 520, 0, 1) + .12 * np.random.default_rng(2).random(len(ca))
        V = FO.trazos('vuelta')
        cv = MO.centro(V)
        r = np.random.default_rng(8).random(len(cv))
        fa = np.array([0, .0, .07, .14, .20, .24])[np.minimum(V['fase'], 5)]
        cr = self.cresta[np.clip(cv[:, 0].astype(int), 0, 1919)]
        cielo = cv[:, 1] < cr - 3
        h = np.where(cielo, CAE + .34 + .55 * np.clip((cr - cv[:, 1]) / 520, 0, 1) + fa + .16 * r, self.libre(cv[:, 0], cv[:, 1]) - .02 + fa * 1.1 + .10 * r)
        q = cv[:, 1] < 900                                                     # más abajo solo hay morrena
        self.V = MO.Quieta(MO.toma(V, q), h[q], .11)

    # ------------------------------------------------ ellos
    def uno(self, k, quien, x, z, fa):
        ok = lambda n: os.path.exists(f'{TOMAS}{n}.npz')
        g = 'vue0_g' if k == 0 else f'vue{k}_'
        if not all(ok(f'{g}{j}') for j in range(8)):
            return None
        vs = [RA.cuerpo(np.load(f'{TOMAS}{g}{j}.npz')['V']).astype(F32) for j in range(8)]
        fin = .25 + fa
        a = 87.0 + (0, .30, .16, .42, .24)[k]                                   # cada uno se para sobre una pierna, no todos a la vez
        n = np.round((a / TC + fa - .25) * 2) / 2
        para = (n + .25 - fa) * TC
        if k == 0:
            para = 87.0
            ca = {n: AN.lee(TOMAS + n) for n in (f'vue0_{j:02d}' for j in range(22)) if TO.hecha(n)}
            fila = [(TO.RK[int(n[-2:])], n) for n in ca]
        else:
            ca = {f'{g}{j}': AN.lee(f'{TOMAS}{g}{j}') for j in (0, 2, 4, 6) if TO.hecha(f'{g}{j}')}
            if not ca:
                return None
            b = {j: n for n in ca for j in [int(n[-1])]}
            fila = [(m * TC / 4, b.get((m * 2) % 8, next(iter(ca)))) for m in range(int(79 / TC * 4), int(90 / TC * 4))]
        finas = [(m * TC / 8, vs[m % 8]) for m in range(int(78 / TC * 8), int(91 / TC * 8))]
        for m, q in ca.values():
            q['col'], q['w'] = MI.ojos(m, q, q['col'], (96, 68, 48), (-.13, .10), .5, True)
        A = AN.Banda(ca, fila, finas)
        MI.suyos(A, [n[0] for n in json.loads(str(next(iter(ca.values()))[0]['noms']))])
        return dict(A=A, x=x, z=z, fa=fa, k=k, para=para)

    @staticmethod
    def reloj(t, para):
        a = para - .5
        return t if t < a else a + .5 * np.tanh((t - a) / .5)

    def vuelta(self, t):
        o, m, f, hor, cx = CM.vuelta(t)
        cam = camara(o, f, hor, cx, o + m)
        if t < 82.1:                                                           # mientras se hace: la lona de arriba, y encima lo que va naciendo
            C = np.repeat(np.repeat(FO.lienzo(1920, 1080), SS, 0), SS, 1).astype(F32)
            A = dict(self.A)
            k = np.clip((t - self.hA) / .34, 0, 1)[:, None]
            A['c0'] = A['c1'] = (A['c0'] + (self.azul - A['c0']) * (k * k * (3 - 2 * k))).astype(F32)
            CA.da(C, A)
            q = self.V
            n = int(np.searchsorted(q.t, t, 'right'))
            MO.dibuja(C, q.R, 0, n, MO.diente(), SS, U, prog=abre((t - q.t[:n]) / .11))
        else:
            if self.D is None:
                D = np.repeat(np.repeat(FO.lienzo(1920, 1080), SS, 0), SS, 1).astype(F32)
                A = dict(self.A)
                A['c0'] = A['c1'] = self.azul.astype(F32)
                CA.da(D, A)
                CA.da(D, self.V.R)
                self.D = D
            C = self.D.copy()
        nace = None
        if t < 82.1:
            nace = lambda R, m=.10, a=.26: self.libre(*MO.centro(R).T) + m + a * CA.azar()[(R['sem'] % (1 << 20)).astype(np.int64)]

        def pon(R, m=.0, a=.24):
            if R is None:
                return
            if nace is None:
                return CA.da(C, R)
            h = nace(R, m, a)
            q = h < t
            if q.any():
                CA.da(C, MO.toma(R, q), abre((t - h[q]) / .11))
        # las sombras
        sol = TO.LUZ_K['sol_']
        ma = np.zeros((540, 960), bool)
        L = []
        for q in self.gente:
            r = self.reloj(t, q['para'])
            z = CM.anda_k(r) + q['z']
            d = np.array((q['x'], 0, z))
            s = cam.pon((d + (0, .3, 0))[None])[0]
            if s[2] < .3:
                continue
            c2 = camara(o - d, f, hor, cx, o - d + m)
            ti = r + q['fa'] * TC if q['k'] else r
            L.append((s[2], q, c2, ti, d))
            ma |= PI.sombra(c2, q['A'].malla(ti)[2], q['A'].F, sol, lambda x, z: np.full_like(x, -.832), 2, 5)
        br = (166, 182, 214)
        pon(self.lomos, -.05, .22)
        pon(self.suelo.trazos(cam, 0.0, self.pal, bruma=br, sombra=ma.astype(F32)), -.04, .20)
        if ma.any():
            pon(self.suelo.sombras(cam, ma, lambda x: np.tile(c_(40, 40, 56), (len(x), 1)), [(d[0], d[2]) for *_, d in L]), .10, .16)
        pon(self.suelo.piedras(cam, 0.0, bruma=br), .10, .14)
        for _, q, c2, ti, d in sorted(L, key=lambda q: -q[0]):
            figura(C, q['A'], ti, c2, hora=(lambda reg: self.libre(*MO.centro(reg).T) + .10 + .05 * reg['fase'] + .16 * suerte(reg)) if nace else None, ahora=t)
        return C

    def lienzo(self, t):
        C, g = self.cuadro(t), self.golpe(t)
        return C if g is None else MO.encuadra(C, **g, grande=True).astype(F32)

    def cuadro(self, t):
        if t < CAE:
            C = self.L.copy()
            q = self.S
            if t > q.t[0]:
                q.fija(self.L, t)                                              # lo que ya está seco se queda en la lona
                C = self.L.copy()
                q.vivos(C, t)
            if t < SALTA:
                p = self.puno(t)
                amarre(C, t, p + (-34, 2))
            elif t < SALTA + 1.0:
                amarre(C, t, None)
                self.cabo(C, t)
            if t < SALTA + 1.0:
                k = max(tiro(t), 0)
                cam = self.cH(*self.va(t))
                self.sombra_mano(C, cam, k)
                figura(C, self.H, k, cam)
            self.guante(C, t)
            if t > TITULO[0] - .01:
                self.titulo.pon(C, t, self.luz(C if t < SALTA + 1.0 else self.L, t))
            self.polvo.pon(C, t)
            return self.respira(C, t)
        C = self.vuelta(t)
        if t < CAE + 1.05:
            x = np.arange(1920 * SS, dtype=F32) / SS
            dy, dx = self.fuera(self.cB[:, 0], t)
            v = CA.azar()[(self.B['sem'] % (1 << 20)).astype(np.int64)]
            dy = dy * (.93 + .14 * v)
            B = dict(self.B)
            B['P'] = B['P'] + np.repeat(np.stack([dx, dy], -1), B['cnt'], 0).astype(F32)
            l = 1 + .20 * np.sin(self.cB[:, 0] / 70.0 + 9 * (t - CAE)) * min((t - CAE) / .2, 1)             # los pliegues de la caída
            B['c0'] = B['c1'] = np.clip(B['c0'] * l[:, None], 0, 255).astype(F32)
            q = (self.cB[:, 1] + dy) < 1150
            if q.any():
                CA.da(C, MO.toma(B, q))
                dy, dx = self.fuera(x, t)
                self.titulo.pon(C, t, self.luz(None, t), dx, dy)
        return C

    @staticmethod
    def respira(C, t):
        """ya no la sujeta nada: cada golpe de tambor la hace vibrar como a un parche, desde donde estaba el nudo; entre golpe y golpe respira, y antes de caer se hincha"""
        if t <= RESPIRA[0]:
            return C
        H, W = C.shape[:2]
        e = 8 * SS
        x, y = np.meshgrid((np.arange(W // e + 2, dtype=F32) - .5) * 8, (np.arange(H // e + 2, dtype=F32) - .5) * 8)
        ex, ey = x - NU[0], y - NU[1]
        r = np.hypot(ex, ey * 1.1) + 1
        o = np.zeros_like(x)
        for b in RESPIRA:
            u = t - b - r / 2400
            o += np.where(u > 0, np.sin(2 * np.pi * 2.7 * u) * np.exp(-np.maximum(u, 0) / .24), 0) * np.exp(-r / 1500)
        va = 1 - suave(CAE - .24, CAE, t)
        o *= va
        lento = suave(RESPIRA[0], RESPIRA[0] + .7, t) * va * (.25 + .75 * np.clip(y / 1080, 0, 1))
        th = 2 * np.pi * (t - RESPIRA[0]) / 2.1
        dx = 9.0 * o * ex / r + 4.5 * lento * np.sin(th * .8 + y / 230)
        dy = 9.0 * o * ey / r + 6.5 * lento * np.sin(th + x / 330) - 11 * np.sin(np.pi * np.clip((t - CAE + .34) / .34, 0, 1)) * np.clip(y / 700, 0, 1)
        l = 1 + .13 * o + .055 * lento * np.cos(th + x / 330)                      # y la luz resbala por la onda
        g = np.meshgrid((np.arange(W, dtype=F32) / SS + 4.0) / 8, (np.arange(H, dtype=F32) / SS + 4.0) / 8)
        q = lambda m: cv2.remap(m.astype(F32), *g, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        X, Y = g[0] * 8 * SS - 4 * SS - q(dx) * SS, g[1] * 8 * SS - 4 * SS - q(dy) * SS
        return cv2.remap(C, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * q(l)[..., None]

    def luz(self, C, t):
        """el sol que da en cada sitio de la lona"""
        if C is None or t > SALTA + 1.0:
            if not hasattr(self, '_luz'):
                self.S.fija(self.L, 1e9)                                  # la de la lona ya suelta, se empiece a pintar por donde se empiece
                self._luz = self.luz(self.L, 0)
            return self._luz
        l = cv2.resize(lum(C[::4, ::4]), None, fx=1, fy=1)
        l = np.clip(blur(np.minimum(l, 130.0), 5) / 92.0, .60, 1.08)
        return cv2.resize(l, (1920 * SS, 1080 * SS), interpolation=cv2.INTER_LINEAR)

    def sombra_mano(self, C, cam, k):
        """la que echa el brazo sobre la lona, un poco por debajo"""
        V = self.H.malla(k)[2]
        c2 = RA.CamaraB(480, 270, cam.o, cam.mira, cam.lente, cam.corr)
        Z, T = RA.traza(c2, V, self.H.F)
        m = (T >= 0).astype(F32)
        M = np.float32([[1, 0, 9], [0, 1, 13]])
        m = blur(cv2.warpAffine(m, M, (480, 270)), 2.2)
        m = cv2.resize(m, (1920 * SS, 1080 * SS), interpolation=cv2.INTER_LINEAR)[..., None]
        C *= 1 - .52 * m * (1 - .35 * c_(0, .15, .55))

    # ------------------------------------------------ el golpe y el papel
    @staticmethod
    def golpe(t):
        """la carga pesa: el cuadro entero acusa el golpe"""
        u = t - K0
        if not 0 <= u < .75:
            return None
        k = np.exp(-u / .13)
        return dict(cx=.5 + .003 * k * np.cos(41 * u), cy=.5 - .013 * k * np.cos(2 * np.pi * 6.2 * u), z=1 + .034 * np.exp(-u / .20) * (1 - suave(.55, .75, u)), giro=.35 * k * np.sin(33 * u))

    @staticmethod
    def fuerza(t):
        q = suave(CAE, CAE + .9, t)
        return dict(tiza=tuple(np.array((.62, .50, .40)) * (.82 + .10 * q)), hueco=.64 + .04 * q)
