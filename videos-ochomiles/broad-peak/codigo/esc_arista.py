"""esc_arista.py — los últimos doscientos cincuenta y seis metros, dos veces.

Antecima (1988): la escarcha cierra el cuadro y deja sitio a un hombre. Cuando el cuadro se abre, la arista sigue.
Años: veinticinco inviernos caen encima de esa pintura y la hunden. El hombre se queda en el hielo.
Segunda (2013): el hielo salta, el suelo sube y cada trazo de hielo vuelve a su sitio con otro color. El mismo encuadre, ancho desde el principio.
Línea: el cuadro se aplana hasta ser un horizonte. Arriba y abajo desaparecen: quedan dos luces, una al lado de la otra.
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'personas'))
import arista as AR
import escarcha as ES
import guion as GU
import motor as MO
import piel
import raster as RA
from base import F32, blur, lum, mix, ramp, smooth
from motor import CACHE, H, SALIDA, SS, U, W, c_

CAM = RA.CamaraB(W, H, **AR.CAM)
Z0, CX0, CY0 = 1.7, .42, .540                              # el primer encuadre de 1988
MARCO = ((CX0 - .5 / Z0) * W, (CY0 - .5 / Z0) * H, (CX0 + .5 / Z0) * W, (CY0 + .5 / Z0) * H)
ROCKY, CIMA = (.326 * W, .815 * H), (.744 * W, .319 * H)
PIES88 = ((505, 560), (846, 872), 92)                     # dónde pisa el de 1988, y cuánto mide una bota en el cuadro
SUELO = c_(34, 36, 48)
_M = {}


def cuadro(nom):
    if nom not in _M:
        z = np.load(CACHE + f'cuadro_{nom}.npz')
        _M[nom] = {k: z[k] for k in MO.CAMPOS + ('P',)}
    return dict(_M[nom])


def el88():
    if '88' not in _M:
        r = [f'{SALIDA}arista88_{k % 4:02d}' for k in range(5)]
        _M['88'] = piel.carga(r, [k * .95 for k in range(5)])
    return _M['88']


def sin_puas(A):
    """las púas de los crampones van clavadas en la nieve: no se pintan"""
    return np.array([not n[0].startswith('crampon') for n in A.noms])


def en88(t, nace=None):
    A = el88()
    return A.en(t % 3.8, CAM, nace=nace, piezas=sin_puas(A))


def pisa(C, xs, y, ancho, color, seed=3, baja=0.0, cuantas=1.0):
    """lo que oscurece la nieve debajo de unas botas. baja: cuánto se ha hundido el suelo; cuantas: qué parte de los trazos queda"""
    r = np.random.default_rng(seed)
    n = 34
    k = r.integers(0, len(xs), n)
    x, yy = np.asarray(xs)[k] + r.normal(.25, .42, n) * ancho, np.broadcast_to(np.asarray(y, float), (len(xs),))[k] + r.normal(.02, .06, n) * ancho
    t = np.linspace(-.5, .5, 4)
    l = ancho * r.uniform(.3, .8, n)
    P = np.stack([x[:, None] + t * l[:, None], yy[:, None] - .10 * t * l[:, None] + baja], -1)
    MO.dibuja(C, MO.registro(P, ancho * r.uniform(.05, .12, n), c_(*color) * r.uniform(.9, 1.15, (n, 1)), seco=.5, seed=seed), 0, int(round(n * cuantas)), MO.diente(), SS, U)


def filo():
    """la línea de la arista en el cuadro, del Rocky Summit a la cima"""
    if 'filo' not in _M:
        s = np.concatenate([np.linspace(.4, 11.5, 70), np.linspace(76, 256, 220)])          # entre medias la arista baja y se esconde detrás de la loma
        x, y, z, _, _ = AR.eje_(s)
        p = CAM.pon(np.stack([x, y, z], -1))[:, :2]
        l = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        _M['filo'] = p, l / l[-1], s
    return _M['filo']


def junto_al_filo(c):
    """de cada punto del cuadro: a qué altura de la línea queda (0..1) y a cuántos píxeles"""
    from scipy.spatial import cKDTree
    p, u, _ = filo()
    d, i = cKDTree(p).query(c, workers=-1)
    return u[i], d


def tinta(reg, f):
    """cambia el color de cada pincelada: f(color, luz) → color"""
    for c in ('c0', 'c1'):
        reg[c] = f(reg[c], lum(reg[c])).astype(F32)
    return reg


def corre(P0, v, n, semilla, t, vida=.75, cada=None):
    """lo que lleva el viento: n partículas que nacen, vuelan y se deshacen. P0(k, r) → origen en metros; v: velocidad"""
    r = np.random.default_rng(semilla)
    f, L = r.random(n), vida * r.uniform(.6, 1.35, n)
    q = (t / L + f) % 1.0
    ciclo = np.floor(t / L + f).astype(int)
    r2 = np.random.default_rng(semilla + 1).random((64, n, 3))
    a = r2[ciclo % 64, np.arange(n)]
    O = P0(np.arange(n), a)
    ti = q * L
    k = np.array([0, .05, .10, .15])
    s = np.maximum(ti[:, None] - k[None], 0)
    P = O[:, None] + np.asarray(v)[None, None] * s[..., None] * (.65 + .7 * a[:, None, 1:2])
    P[..., 1] += .35 * np.sin(5 * s + 6 * a[:, :1]) * s + .10 * np.sin(17 * s + 9 * a[:, 1:2])
    return P, q, a


def ventisca(C, t, n, color, fuerza=1.0, s0=(6, 250), v=(-24, 2.2, -11), semilla=5, ancho=.42):
    """la nieve que el viento arranca del filo"""
    def P0(k, a):
        s = s0[0] * (s0[1] / s0[0]) ** a[:, 0]
        x, y, z, dx, dz = AR.eje_(s)
        return np.stack([x, y + .05 + .25 * a[:, 2] ** 2, z], -1)
    P, q, a = corre(P0, v, n, semilla, t)
    p = CAM.pon(P.reshape(-1, 3))
    z = p[:, 2].reshape(n, 4)
    p = p[:, :2].reshape(n, 4, 2)
    k = CAM.f / z[:, 0]
    w = np.clip(ancho * k, 1.3, 11) * np.sin(np.pi * np.clip(q, .02, .98)) ** .7 * (.5 + .8 * a[:, 1])
    ok = (z.min(1) > 1) & (w * fuerza > .7)
    if ok.any():
        MO.dibuja(C, MO.registro(p[ok], w[ok] * fuerza, c_(*color) * (1 + .06 * (a[ok, 2:3] - .5)), seco=.62, sem=(a[ok, 0] * 2 ** 31).astype(np.uint32), seed=2), 0, int(ok.sum()), MO.diente(), SS, U)


# ================================================================ 1988
class Antecima(MO.Escena):
    nombre = 'antecima'
    LINEA = (59.30, 60.80)                                 # la línea del filo llega a la cima con el crujido del compás 17

    def __init__(self):
        super().__init__()
        a = self.t0
        el88()
        # el frío: primero el que se ve; después, fuera de cuadro, el resto
        B, tb = ES.cristal(a, MARCO)
        E, te, de, _ = ES.helechos(a + .05, MARCO)
        B2, _ = ES.cristal(a, (0, 0, W, H), seed=19)
        E2, _, _, _ = ES.helechos(a, (0, 0, W, H), seed=18, tallos=40)
        E3, _, _, _ = ES.helechos(a, MARCO, seed=28, tallos=54, afuera=True)
        E2 = MO.junta(E2, E3)

        def fuera(R):                                                              # ni una punta de esos trazos se mete en el encuadre
            g = np.repeat(R['w0'], R['cnt']) * .6 + 12
            P = R['P']
            d = (P[:, 0] > MARCO[0] - g) & (P[:, 0] < MARCO[2] + g) & (P[:, 1] > MARCO[1] - g) & (P[:, 1] < MARCO[3] + g)
            return ~np.logical_or.reduceat(d, R['ini'].astype(np.int64))
        B2, E2 = MO.toma(B2, fuera(B2)), MO.toma(E2, fuera(E2))
        # la arista
        R = cuadro('arista88')
        c = MO.centro(R)
        u, d = junto_al_filo(c)
        r = np.random.default_rng(8).random(len(u))
        nv = np.array([0, 0, .13, .25, .35, .43, .5, .5])[R['fase']]
        pie = np.hypot((c[:, 0] - ROCKY[0]) / 205, (c[:, 1] - ROCKY[1] - 8) / 62)                      # la nieve que pisa
        L0, L1 = self.LINEA
        hora = L0 + .34 + (L1 - L0) * 1.02 * u ** .85 + .72 * (np.clip(d, 0, 900) / 700) ** .75 + nv + .12 * r
        hora = np.where((pie + .35 * (r - .5) < 1) & (c[:, 1] < MARCO[3] - 6), a + .62 + .30 * np.clip(pie, 0, 1) + .8 * nv + .1 * r, hora)
        # y la línea, de un solo gesto: es lo primero que se da
        p, uu, _ = filo()
        tr, tl = [], []
        q = np.linspace(0, 1, 15)
        for k in range(14):
            v = np.linspace(q[k] - .012, q[k + 1] + .012, 6)
            tr.append(np.stack([np.interp(v, uu, p[:, 0]), np.interp(v, uu, p[:, 1])], -1)); tl.append(q[k])
        e = np.array(tl)
        Ln = MO.registro(np.array(tr), np.linspace(13, 5, 14), c_(238, 244, 246), seco=.42, fase=7, seed=4)
        paso = L0 + (L1 - L0) * np.interp(q, [0, .45, 1], [0, .36, 1])                                    # se lanza, y al final sube
        self.quietas = [MO.Quieta(B, tb, .16), MO.Quieta(E, te, de), MO.Quieta(MO.junta(B2, E2), np.full(len(B2['cnt']) + len(E2['cnt']), a + 3.0) + np.linspace(0, 1.2, len(B2['cnt']) + len(E2['cnt'])), .1),
                        MO.Quieta(MO.junta(R, Ln), np.concatenate([hora, paso[:-1]]), np.concatenate([np.clip(.04 + R['w0'] / 260, .05, .16), np.diff(paso)]))]

    def empieza(self, base):
        """el lienzo del vuelo se coloca donde mira la cámara: al empezar no se nota nada"""
        b = base.astype(F32)
        self.C = np.ones((H * SS, W * SS, 3), F32) * c_(44, 66, 100)
        x0, y0, x1, y1 = (int(round(v * SS)) for v in MARCO)
        self.C[y0:y1, x0:x1] = cv2.resize(b, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)

    def vista(self, t):
        k = float(smooth(59.15, 62.1, t))
        k = k * k * (3 - 2 * k) * .35 + k * .65
        z = Z0 + .035 * float(smooth(self.t0, 59.2, t))
        z = 1 / ((1 - k) / z + k / (1.032 - .032 * float(smooth(61.6, self.t1, t))))
        return CX0 + (.5 - CX0) * k, CY0 + (.5 - CY0) * k, z

    def encima(self, C, t):
        a = self.t0 + .85
        if t > 60.1:
            ventisca(C, t, 130, (206, 219, 230), float(smooth(60.1, 61.6, t)), (150, 252), ancho=.34)
        if t > a:
            if t > a + .1:
                pisa(C, *PIES88, (108, 134, 166))
            y0, y1 = 300.0, 900.0
            nace = lambda x, y, niv, r, quien: a + .42 * (y1 - y) / (y1 - y0) + .075 * niv + .22 * r < t      # de las botas a la cara
            reg, V, Z = en88(t - self.t0, nace if t < a + 1.4 else None)
            tinta(reg, claro88)
            el88().mancha(C, reg)
            MO.dibuja(C, reg, 0, len(reg['cnt']), MO.diente(), SS, U)
        return C


def claro88(c, l):
    """la luz de invierno: el naranja, algo más vivo; las sombras, azules"""
    q = l[:, None] + (c - l[:, None]) * 1.0
    return np.clip(q * 1.10 + c_(4, 10, 24) * np.clip(1 - l / 120, 0, 1)[:, None], 0, 255)


def hielo_de(c, l):
    """la misma figura, en hielo"""
    return ramp([(0, (16, 38, 78)), (.30, (44, 92, 146)), (.62, (132, 180, 214)), (1, (232, 243, 248))], np.clip((l - 18) / 165, 0, 1))


# ================================================================ veinticinco inviernos
class Anos(MO.Escena):
    nombre = 'anos'
    N, T1, PASO = 25, 64.93, .272                          # uno cada 0,272 s: los cepillos de la música
    POR = 361                                              # trazos por capa

    def __init__(self):
        super().__init__()
        r = np.random.default_rng(25)
        n, m = self.N, self.POR
        el88()
        self.R = cuadro('arista88')
        self.Rr = np.random.default_rng(3).random(len(self.R['cnt']))
        k = np.repeat(np.arange(n), m)
        nv = np.tile(np.r_[np.ones(46), np.full(110, 2), np.full(m - 156, 3)].astype(int), n)
        q = len(k)
        self.k, self.nv = k, nv
        self.x = r.uniform(-120, W + 120, q)
        self.v = np.where(nv == 1, r.uniform(.25, .75, q), np.where(nv == 2, r.uniform(.08, .92, q), r.uniform(0, 1, q)))
        self.L = np.where(nv == 1, r.uniform(420, 1000, q), np.where(nv == 2, r.uniform(200, 620, q), r.uniform(90, 420, q)))
        self.w = np.where(nv == 1, .56, np.where(nv == 2, .27, .115)) * r.uniform(.75, 1.25, q)
        self.r, self.f = r.random(q), r.uniform(0, 6.28, q)
        self.ton = r.normal(0, 1, (q, 1))
        self.tin = r.normal(0, 1, (q, 3))
        self.sem = r.integers(0, 2 ** 31, q).astype(np.uint32)
        self.orden = np.lexsort((np.arange(q), nv, k))

    # ---- el peso
    def cae(self, t):
        """cuánto ha llegado de cada capa, 0..1"""
        return smooth(0, .24, t - self.T1 - self.PASO * np.arange(self.N) + .03)

    def capas(self, t):
        """→ techo y grosor de cada capa, y dónde empieza lo que queda de la pintura"""
        g = self.cae(t).astype(float)
        encima = np.cumsum(g[::-1])[::-1] - g                                      # cuántos inviernos lleva encima cada uno
        th = (31.0 + 62.0 * np.exp(-encima / 3.2)) * g
        fin = np.cumsum(th[::-1])[::-1]
        return fin - th, th, encima, float(th.sum())

    @staticmethod
    def onda(x, k):
        """cada capa se acuesta sobre la anterior: abajo se nota la montaña, arriba ya casi no"""
        a = 5 + 24 * np.exp(-k / 5.0)
        return a * (.7 * np.sin(x / 392 + .8) + .3 * np.sin(x / 171 + 2.1)) + 2.6 * np.sin(x / 88 + 1.7 * k)

    def estratos(self, t, sube=0.0):
        techo, th, en, S = self.capas(t)
        k = self.k
        ok = th[k] > .5
        s = np.linspace(-.5, .5, 6)
        x = self.x[:, None] + s[None] * self.L[:, None]
        y = techo[k][:, None] + self.v[:, None] * th[k][:, None] + self.onda(x, k[:, None]) + th[k][:, None] * .05 * np.sin(x / 47 + self.f[:, None])
        w = self.w * th[k] * 1.12 + .6
        # el color es el de un glaciar de verdad: cuanto más peso encima, menos aire y más azul
        e = en[k] + 1.2 * (self.v - .5)
        c = ramp([(-1, (247, 248, 246)), (0, (238, 243, 246)), (1.6, (206, 224, 235)), (4, (152, 188, 216)), (8, (98, 144, 188)), (15, (58, 100, 152)), (25, (34, 66, 114))], e)
        ver = smooth(.74, 1.0, self.v)[:, None]                                    # el polvo de cada verano
        c = c * (1 - .20 * ver) + c_(-2, -6, -12) * ver
        c = c * (1 + .055 * self.ton) + 2.6 * self.tin
        # cada capa se posa de un golpe de brocha, una hacia un lado y otra hacia el otro
        lado = np.where(k % 2 == 0, self.x / W, 1 - self.x / W)
        nac = self.T1 + self.PASO * k - .05 + .15 * np.clip(lado, 0, 1) + .05 * self.r + .02 * self.nv
        p = np.clip((t - nac) / .10, 0, 1)
        q = np.nonzero(ok & (p > 0))[0]
        q = self.orden[np.isin(self.orden, q)]
        R = MO.registro(np.stack([x, y], -1)[q], w[q], np.clip(c[q], 0, 255), sem=self.sem[q], seco=np.array([0, .5, .42, .34])[self.nv[q]], fase=self.nv[q])
        return R, p[q], q, S

    def hundida(self, S, fuerza=1.0):
        """la pintura de 1988, aplastada bajo S píxeles de hielo"""
        k = (H - S) / H
        R = dict(self.R)
        q = self.Rr < .22 + .78 * k ** .6
        R = MO.toma(R, q) if k < .985 else R
        P = R['P'].copy()
        mete = 46 * min(1.0, S / 80)                                                # la pintura se mete un poco por debajo del hielo: que no quede hueco
        P[:, 1] = S - mete + P[:, 1] * (H - S + mete) / H
        R['P'] = P
        w = .30 + .70 * k
        R['w0'], R['w1'] = R['w0'] * w, R['w1'] * w
        b = (1 - k) * .75 * fuerza
        return tinta(R, lambda c, l: mix(c, hielo_de(c, l) * .82, b)), k

    def debajo(self, C, S, base, tal_cual=0.0):
        """bajo los trazos aplastados, la misma pintura en borroso: por las rendijas asoma montaña, no el fondo. Al principio, la pintura tal cual estaba"""
        if getattr(self, 'peq', None) is None:
            self.peq = cv2.GaussianBlur(cv2.resize(base, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 2.2).reshape(-1, 3).astype(F32)
        k, mete = (H - S) / H, 46 * min(1.0, S / 80)
        l = lum(self.peq)
        q = mix(self.peq, hielo_de(self.peq, l) * .82, (1 - k) * .75).reshape(H // 4, W // 4, 3).astype(F32) * .94
        y = max(0, int((S - mete) * SS))
        C[y:] = cv2.resize(q, (W * SS, H * SS - y), interpolation=cv2.INTER_LINEAR)
        if tal_cual > 0:
            sy = (H - S + mete) / H
            A = cv2.warpAffine(base, np.float32([[1, 0, 0], [0, sy, (S - mete) * SS + .5 * sy - .5]]), (W * SS, H * SS), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[y:]
            f = A.reshape(-1, 3)
            A = mix(f, hielo_de(f, lum(f)) * .82, (1 - k) * .75).reshape(A.shape).astype(F32)
            C[y:] += (A - C[y:]) * tal_cual

    def hombre(self, C, t, S, frio, k=None):
        """no se aplasta: baja con el suelo"""
        k = (H - S) / H
        ta = min(t - 53.2, 15.0) if t < 66 else 15.0
        ta = (t - 53.2) if t < 65.4 else (65.4 - 53.2) + 1.1 * (1 - np.exp(-(t - 65.4) / 1.1))     # se va quedando quieto
        reg, V, Z = en88(ta)
        n = len(reg['cnt'])
        r = (reg['sem'] % 9973) / 9973.0
        reg = MO.toma(reg, r > .30 * frio * (reg['fase'] > 1))
        P = reg['P'].copy()
        baja = .88 * (S + ROCKY[1] * k - ROCKY[1])
        P[:, 1] += baja
        reg['P'] = P
        tinta(reg, lambda c, l: mix(claro88(c, l), hielo_de(c, l), frio))
        if frio < .97:
            pisa(C, *PIES88, (108, 134, 166), baja=baja, cuantas=1 - frio)
        MO.dibuja(C, reg, 0, len(reg['cnt']), MO.diente(), SS, U)

    def lienzo(self, t):
        R, p, q, S = self.estratos(t)
        C = np.ones((H * SS, W * SS, 3), F32) * SUELO
        C[:int(S * SS)] = c_(214, 226, 234)
        if S < 1:
            C = self.C.copy()
        else:
            h, _ = self.hundida(S)
            z = (t - self.T1) / 1.1
            self.debajo(C, S, self.C, float(smooth(1.5, 1.0, z)))
            if z < 1:                                                              # la tela de la escena anterior se vuelve a dar trazo a trazo, los de encima primero: el cuadro no parpadea
                n = len(h['cnt'])
                h = MO.toma(h, 1 - np.arange(n) / n + .2 * ((h['sem'] // 9973) % 997) / 997.0 < 1.2 * z)
            if len(h['cnt']):
                MO.dibuja(C, h, 0, len(h['cnt']), MO.diente(), SS, U)
        if len(q):
            MO.dibuja(C, R, 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - p) ** 1.7).astype(F32))
        frio = float(smooth(65.2, 69.5, t))
        if t < 65.5:
            ventisca(C, t, 130, (206, 219, 230), float(smooth(65.4, 64.8, t)), (150, 252), ancho=.34)
        self.hombre(C, t, S, frio)
        # unas cuantas vetas le pasan por delante: está dentro
        if frio > .1:
            f = np.nonzero((self.nv[q] == 3) & (self.r[q] < .20 * frio) & (np.abs(self.x[q] - ROCKY[0] - 10) < 210))[0]
            if len(f):
                v = MO.toma(R, f)
                v['w0'], v['w1'] = v['w0'] * .8, v['w1'] * .8
                MO.dibuja(C, v, 0, len(f), MO.diente(), SS, U)
        return C

    def rotulos(self, t):
        """los años, al margen, cada uno en su capa: (texto, y, fuerza)"""
        techo, th, en, S = self.capas(t)
        g = self.cae(t)
        return [(str(1989 + k), techo[k] + th[k] * .5 + float(self.onda(1790.0, k)), float(g[k]), en[k]) for k in range(self.N) if g[k] > .5]


def prueba(cls, base, ts):
    import time
    i = time.time()
    e = cls()
    e.empieza(MO.lee_base(base))
    print('lista', round(time.time() - i, 1), 's', flush=True)
    for t in ts:
        i = time.time()
        C = e.lienzo(t)
        im = MO.encuadra(C, *e.vista(t)) if hasattr(e, 'vista') else MO.reduce2(C)
        im = MO.acaba(im)
        print(t, round(time.time() - i, 2), 's', flush=True)
        cv2.imwrite(f'{SALIDA}v_{e.nombre}_{t:05.2f}.jpg', np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), [1, 92])
    return e


if __name__ == '__main__':
    try:
        import esc_arista2 as E2
    except ImportError:
        E2 = None
    cls = globals().get(sys.argv[1]) or getattr(E2, sys.argv[1])
    e = prueba(cls, sys.argv[2], [float(x) for x in sys.argv[3:]])
    MO.guarda_base(e.nombre, e.C)
