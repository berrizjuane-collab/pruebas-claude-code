"""esc_arista2.py — 2013 y el final. El mismo cuadro, vuelto a pintar con otra luz; y el cuadro hecho horizonte."""
import os
import sys

import cv2
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'personas'))
import arista as AR
import guion as GU
import motor as MO
import piel
import raster as RA
from base import F32, blur, lum, mix, ramp, smooth
from esc_arista import CAM, CIMA, ROCKY, SUELO, Anos, cuadro, el88, en88, filo, hielo_de, claro88, sin_puas, tinta, ventisca, _M
from motor import CACHE, H, SALIDA, SS, U, W, c_

T13 = 73.15                                                # el primer paso
C0 = 5                                                     # la primera clave en que ya se le ve
GOLPES = (78.375, 78.85, 79.325, 79.60, 79.80)             # 5, 14, 42, 128 y 256 metros de arista


def res5(R):
    """todos los trazos con seis puntos, para poder llevar uno a otro"""
    n = len(R['cnt'])
    t = np.linspace(0, 1, 6)
    q = t[None] * (R['cnt'][:, None] - 1.001)
    i = q.astype(int)
    f = (q - i)[..., None]
    a = R['ini'][:, None] + i
    return R['P'][a] * (1 - f) + R['P'][a + 1] * f


def el13():
    if '13' not in _M:
        ks = list(range(C0, AR.N13 + 1))
        _M['13'] = piel.carga([f'{SALIDA}arista13_{k:02d}' for k in ks], [k * AR.CLAVE13 for k in ks])
        _M['lejos'] = [piel.carga([f'{SALIDA}lejos13_{k:02d}'], [0.0]) for k in range(5)]
    return _M['13'], _M['lejos']


def suelo_xyz():
    """qué punto de la nieve se ve en cada píxel (a media resolución)"""
    if 'xyz' not in _M:
        import os
        f = CACHE + 'arista_xyz.npy'
        if not os.path.exists(f):
            x, y, z, F = AR.malla_polar(1500, 1300)
            V = np.stack([x, y, z], -1).reshape(-1, 3)
            F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
            c2 = RA.CamaraB(W // 2, H // 2, **AR.CAM)
            Z, T = RA.traza(c2, V, F)
            ij = np.stack(np.nonzero(T >= 0), -1)
            t, b = RA.baricentros(c2, V, F, T, ij)
            o = np.full((H // 2, W // 2, 3), 1e4, F32)
            o[ij[:, 0], ij[:, 1]] = (V[F[t]] * b[..., None]).sum(1)
            np.save(f, o)
        _M['xyz'] = np.load(f)
    return _M['xyz']


def sombra13(V, F):
    """el sol está casi en el horizonte: se mira la figura desde él y se ve qué nieve tapa"""
    G = suelo_xyz()
    L = np.array(AR.SOL13, float)
    L /= np.linalg.norm(L)
    ce = .5 * (V.min(0) + V.max(0)).astype(float)
    cam = RA.CamaraB(720, 720, ce - L * 150, ce, 36 * 150 / 2.5)
    Z, _ = RA.traza(cam, V.astype(np.float64), F[::2])
    cerca = np.nonzero((np.abs(G - ce).max(-1) < 32).ravel())[0]
    p = cam.pon(G.reshape(-1, 3)[cerca].astype(float))
    x, y = np.round(p[:, 0]).astype(int), np.round(p[:, 1]).astype(int)
    ok = (x >= 0) & (x < 720) & (y >= 0) & (y < 720)
    s = np.zeros(len(cerca), bool)
    s[ok] = Z[y[ok], x[ok]] < p[ok, 2] - .05
    m = np.zeros(G.shape[:2], np.uint8)
    m.ravel()[cerca[s]] = 1
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)


def diminuto(k):
    """a ciento veintiocho y a doscientos cincuenta y seis metros, un hombre son unas pocas pinceladas"""
    x, y, z, _, _ = AR.eje_(AR.LEJOS[k])
    p = CAM.pon(np.array([[x, y, z], [x, y + 1.75, z]], float))
    h = max((p[0, 1] - p[1, 1]) * 1.25, 14.0)                                      # un punto mayor que el natural, para que se le encuentre
    x, y = p[0, 0], p[0, 1] + 1
    cu = [((-.10, 0), (-.05, .45), .13, (120, 44, 34)), ((.12, .02), (.05, .46), .13, (150, 58, 40)), ((.0, .42), (.03, .82), .27, (206, 84, 44)), ((.05, .46), (.08, .80), .16, (255, 146, 74)), ((-.10, .74), (-.17, .46), .09, (150, 58, 40)),
          ((.12, .74), (.25, .50), .10, (240, 124, 62)), ((.05, .88), (.05, .97), .16, (250, 132, 66)), ((.27, .58), (.32, .02), .035, (90, 74, 96))]
    P = np.array([[np.linspace(a[0], b[0], 5), np.linspace(a[1], b[1], 5)] for a, b, _, _ in cu]).transpose(0, 2, 1)
    P = np.stack([x + P[..., 0] * h, y - P[..., 1] * h], -1)
    return MO.registro(P, np.maximum(np.array([w for *_, w, _ in cu]) * h, 1.2), np.array([c for *_, c in cu], F32), seco=.12, seed=7 + k)


def empareja(a, b):
    """a cada pincelada de una figura, la que ocupa el mismo sitio en la otra"""
    ca, cb = MO.centro(a), MO.centro(b)
    nor = lambda c: (c - np.median(c, 0)) / (np.percentile(np.abs(c - np.median(c, 0)), 95, axis=0) + 1e-6)
    return cKDTree(nor(cb)).query(nor(ca), workers=-1)[1]


def calido(c, l):
    """la última luz: lo que da al sol, arrebol; lo que no, violeta"""
    q = l[:, None] + (c - l[:, None]) * .80
    return np.clip(q * 1.06 + c_(8, 2, 16) * np.clip(1 - l / 110, 0, 1)[:, None], 0, 255)


def mapa():
    if 'mapa' not in _M:
        z = np.load(CACHE + 'arista_mapa.npz')
        _M['mapa'] = {k: z[k] for k in z.files}, np.load(CACHE + 'reg_arista13.npy')
    return _M['mapa']


def anochecer():
    """los mismos trazos con el color de la noche, y a qué hora les llega la sombra. Quedan encendidos el Rocky Summit y la cima"""
    if 'noche' in _M:
        return _M['noche']
    R = cuadro('arista13')
    m, reg = mapa()
    c = MO.centro(R)
    ix, iy = np.clip(c[:, 0].astype(int), 0, W - 1), np.clip(c[:, 1].astype(int), 0, H - 1)
    zona, y, s_ = reg[iy, ix], m['y'][iy, ix], m['s'][iy, ix]
    r = np.random.default_rng(13).random(len(c))
    l = lum(R['c0'])
    noche = ramp([(0, (10, 14, 34)), (.35, (28, 38, 78)), (.70, (58, 74, 124)), (1, (100, 118, 166))], np.clip((l - 30) / 200, 0, 1) ** 1.1)
    noche = noche * (1 + .05 * (r[:, None] - .5)) + (R['c0'] - l[:, None]) * .05
    q = np.clip(c[:, 1] / 590, 0, 1)
    cielo = ramp([(0, (12, 17, 42)), (.45, (26, 36, 78)), (.80, (62, 64, 112)), (1, (104, 88, 132))], q) * (1 + .10 * (r[:, None] - .5)) + (R['c0'] - blur_de(R, c)) * .30
    N = np.where((zona == 0)[:, None], cielo, noche)
    N = np.where((R['fase'] <= 2)[:, None], N * .55 + R['c0'] * .45 * c_(.72, .70, .95), N)          # el anochecer entra en dos manos: primero se apaga, luego se hace de noche
    # la hora de la sombra: sube con la altura
    v = np.where(zona == 4, .06 + .40 * np.clip((.90 * H - c[:, 1]) / (.45 * H), 0, 1), .30 + .70 * np.clip((y + 1.5) / 24.0, -.4, 1))
    v = np.where(zona == 0, .25 + .75 * ((1 - q) * .65 + .35 * c[:, 0] / W), v)
    hora = 80.30 + 2.25 * np.clip(v, 0, 1) + .22 * r + np.array([0, 0, .10, .34, .50, .60, .7, .7])[R['fase']]
    R['c0'] = R['c1'] = np.clip(N, 0, 255).astype(F32)
    # las dos luces: la sombra no pisa lo que queda al sol; en esos dos sitios va por debajo
    L1, h1 = ultima_luz(0, 330, 80.86, 81.42)
    L2, h2 = ultima_luz(1, 150, 82.42, 82.74)
    P5 = res5(R)
    g = np.clip(R['w0'] * .32, 0, 14)[:, None]
    for j, h0 in ((0, h1[0]), (1, h2[0])):
        toca = ((lente(P5[..., 0], P5[..., 1] - g, j) > 0) | (lente(P5[..., 0], P5[..., 1] + g, j) > 0) | (lente(P5[..., 0], P5[..., 1], j) > 0))
        q = np.where(R['fase'] <= 2, toca.any(1), toca.sum(1) >= 3) & (zona == 5)
        hora = np.where(q, np.minimum(hora, h0 - .22 + .16 * (hora - 80.3) / 3.2), hora)
    n = len(R['cnt'])
    lu = np.r_[np.zeros(n, np.int8), np.ones(len(h1), np.int8), np.full(len(h2), 2, np.int8)]
    R = MO.junta(R, L1, L2)
    hora = np.r_[hora, h1, h2]
    o = np.argsort(hora, kind='stable')                                            # en el orden en que se dan: el horizonte del final empieza igual que acaba esto
    R = MO.toma(R, o)
    R['luz'] = lu[o]
    _M['noche'] = R, hora[o], MO.centro(R)
    return _M['noche']


def cresta(x):
    """dónde acaba la loma y empieza el aire, en cada columna del cuadro"""
    if 'cresta' not in _M:
        _, reg = mapa()
        y = np.argmax(reg == 5, axis=0).astype(float)
        _M['cresta'] = cv2.GaussianBlur(y[None].astype(F32), (0, 0), 1.2)[0]
    return np.interp(x, np.arange(W), _M['cresta'])


LUCES = ((598.0, 122.0, 33.0), (CIMA[0], 46.0, 19.0))        # centro, media anchura y grueso de lo que queda al sol


def lente(x, y, j, k=1.0):
    """> 0 dentro de la luz que queda en la cresta: ancha en medio, afilada en las puntas"""
    cx, a, g = LUCES[j]
    s = np.clip(np.abs(x - cx) / (a * k), 0, 1)
    d = y - cresta(x)
    fondo = g * k * (1 - s ** (2.0 if j == 0 else 1.0)) ** .8
    return np.where((d > -7) & (s < 1), (fondo - d) / g, -1.0)


def ultima_luz(j, n, h0, h1):
    """las pinceladas del último sol: siguen la cresta, claras arriba y de arrebol abajo"""
    r = np.random.default_rng(230 + j)
    cx, a, g = LUCES[j]
    s = np.clip(r.normal(0, .46, n), -1.12, 1.12)
    x = cx + a * s
    f = g * np.maximum(1 - np.abs(s) ** (2.0 if j == 0 else 1.0), 0) ** .8
    v = r.random(n) ** .8
    d = -1.0 + v * f + (r.random(n) < .14) * r.uniform(0, .45, n) * g             # alguna se sale: el borde de abajo, roto
    l = (r.uniform(20, 78, n) if j == 0 else r.uniform(9, 26, n)) * (1 - .45 * np.abs(s))
    u = np.linspace(-.5, .5, 5)
    X = x[:, None] + u * l[:, None]
    Y = cresta(X) + d[:, None] + (.6 if j == 0 else .3) * r.normal(0, 1, (n, 5)) + u * l[:, None] * r.normal(0, .035, (n, 1))
    q = np.clip(.62 * d / g + .55 * np.abs(s) ** 1.5 + r.normal(0, .09, n), 0, 1)
    c = ramp([(0, (255, 226, 176)), (.30, (250, 186, 122)), (.62, (222, 132, 96)), (1, (150, 88, 104))], q) * r.uniform(.94, 1.06, (n, 1))
    w = r.uniform(3.4, 7.2, n) if j == 0 else r.uniform(2.4, 4.6, n)
    o = np.argsort(-q + r.normal(0, .12, n))                                       # lo claro, lo último
    R = MO.registro(np.stack([X, Y], -1)[o], w[o], np.clip(c[o], 0, 255), seco=.42, seed=231 + j, fase=np.full(n, 6))
    return R, np.linspace(h0, h1, n)


def blur_de(R, c, paso=24):
    """el color medio de alrededor de cada trazo"""
    k = cKDTree(c)
    _, i = k.query(c, k=8, workers=-1)
    return R['c0'][i].mean(1)


class Segunda(MO.Escena):
    nombre = 'segunda'
    VUELO = .56                                            # lo que tarda en volar cada trozo de hielo

    def __init__(self):
        super().__init__()
        a = self.t0
        self.an = Anos()
        self.an.C = None
        R13 = cuadro('arista13')
        c = MO.centro(R13)
        g = np.nonzero(R13['fase'] <= 2)[0]
        E, p, q, S = self.an.estratos(a)
        n = min(len(g), len(q))
        g = g[:n] if len(g) > n else g
        self.S0 = S
        # cada trozo de hielo tiene su sitio en el cuadro nuevo: por filas, y dentro de la fila, de izquierda a derecha
        P0 = E['P'].reshape(-1, 6, 2)[:n]
        P1 = res5(MO.toma(R13, g))
        P1 = np.where((P1[:, -1:, :1] < P1[:, :1, :1]), P1[:, ::-1], P1)

        def filas(P, m=26):
            z = P.mean(1)
            o = np.argsort(z[:, 1], kind='stable')
            return np.concatenate([b[np.argsort(z[b, 0], kind='stable')] for b in np.array_split(o, m)])
        i0, i1 = filas(P0), filas(P1)
        o = np.argsort(i1)                                                         # en el orden en que se pintó el cuadro
        self.P0, self.P1 = P0[i0][o], P1[i1][o]
        G = MO.toma(R13, g)
        self.w0, self.w1 = E['w0'][:n][i0][o], G['w0']
        self.k0, self.k1 = E['c0'][:n][i0][o], G['c0']
        self.meta = {k: G[k] for k in ('sem', 'seco', 'fase')}
        self.m0 = {k: E[k][:n][i0][o] for k in ('sem', 'seco')}                     # mientras es hielo, el grano del hielo
        self.antes = i0[o]                                                         # y su sitio en el montón
        r = np.random.default_rng(6)
        self.r = r.random(n)
        z = self.P0.mean(1)
        self.org = np.array([ROCKY[0], ROCKY[1] - 60])
        d = np.hypot(*(z - self.org).T) / 1500
        self.sale = a + .05 + .46 * np.clip(d, 0, 1) ** .8 + .10 * self.r + .05 * (self.meta['fase'] == 2)
        # lo fino, detrás de lo grueso
        F = MO.toma(R13, R13['fase'] >= 3)
        cf = MO.centro(F)
        df = np.hypot(*(cf - self.org).T) / 1500
        self.fino = MO.Quieta(F, a + .78 + .62 * np.clip(df, 0, 1) ** .8 + np.array([0, 0, 0, 0, .16, .30, .4])[F['fase']] + .22 * r.random(len(cf)), .10)
        # la nieve en sombra, para lo que tapa el cuerpo
        m, reg = mapa()
        zo = reg[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)]
        N = MO.toma(R13, (zo == 5) & (R13['fase'] >= 2))
        l = lum(N['c0'])[:, None]
        r2 = r.random(len(N['cnt']))[:, None]
        N['c0'] = N['c1'] = np.clip(c_(92, 80, 142) * (.62 + .46 * l / 210) * (1 + .12 * (r2 - .5)) + (N['c0'] - l) * .10, 0, 255).astype(F32)
        self.N = MO.toma(N, r2[:, 0] > .07)
        self.Nc = MO.centro(self.N)
        self.huellas()
        R, h, _ = anochecer()
        self.noche = MO.Quieta(R, h, .16)
        self.lista = False

    # ---- el rastro
    def huellas(self):
        ma = _M.setdefault('ma13', AR.Despues())
        P, w, col, t = [], [], [], []
        r = np.random.default_rng(9)
        nieve = cKDTree(self.Nc)

        def da(X, an, c, hora):                                                    # X: puntos (x, z, altura sobre la nieve)
            q = np.stack([X[:, 0], AR.nieve_(X[:, 0], X[:, 1], False) + X[:, 2], X[:, 1]], -1)
            P.append(CAM.pon(q)[:, :2]); w.append(an); col.append(np.clip(c, 0, 255)); t.append(hora)
        for k in range(0, 7):
            x, z, g = ma.via(k * ma.L)
            la = ma.ancho * (1 if k % 2 == 0 else -1)
            f, e = ma.eje(g)[[0, 2]], ma.eje(g + 90)[[0, 2]]
            c = np.array((x, z)) + e * la
            if f[0] * CAM.M[0, 0] < 0:
                f = -f
            cerca = e if (np.array([e[0], 0, e[1]]) @ (np.array(CAM.o) - np.array([c[0], 0, c[1]]))) > 0 else -e
            h = T13 + (k + 1.15) * ma.T
            px = CAM.pon(np.array([[c[0], float(AR.nieve_(np.array([c[0]]), np.array([c[1]]), False)[0]), c[1]]]))[0]
            s0 = float(CAM.f / px[2])                                              # píxeles por metro
            b = self.N['c0'][nieve.query(px[:2], k=24)[1]].mean(0)                 # el color de la nieve de ese sitio
            linea = lambda u0, u1, v, y0, y1, n=5: np.stack([c[0] + f[0] * np.linspace(u0, u1, n) + cerca[0] * v, c[1] + f[1] * np.linspace(u0, u1, n) + cerca[1] * v, np.linspace(y0, y1, n) + r.normal(0, .0016, n)], -1)
            # el reborde de detrás, a terrones
            for j in range(11):
                u = r.uniform(-.17, .17); a_ = r.uniform(.018, .055); y = r.uniform(.002, .026) * (1 - (u / .22) ** 2)
                da(linea(u - a_, u + a_, -.066 - .02 * r.random(), y, y + r.normal(0, .006)), s0 * r.uniform(.009, .017), b * r.uniform(1.10, 1.34) + c_(10, 4, 2), h + .010 * j)
            # el hueco: más hondo en el talón y en la puntera
            for j in range(12):
                v = r.uniform(-.050, .040)
                m = .150 * np.sqrt(max(.05, 1 - (v / .062) ** 2))
                q = r.uniform(-.6, .6) * m
                a_ = r.uniform(.35, .75) * m
                hondo = .66 + .14 * float(np.exp(-((q - .01) / .045) ** 2)) + r.normal(0, .045)
                da(linea(max(q - a_, -m), min(q + a_, m), v, -.012, -.010), s0 * r.uniform(.011, .019), b * hondo + c_(-2, -3, 6), h + .06 + .007 * j)
            # el labio de delante, comido, y los terrones que saltaron
            for j in range(9):
                u = r.uniform(-.16, .17); a_ = r.uniform(.010, .040); y = r.uniform(0, .010)
                da(linea(u - a_, u + a_, .058 + .022 * r.random(), y, y + r.normal(0, .004)), s0 * r.uniform(.008, .015), b * r.uniform(1.0, 1.24) + c_(4, 2, 0), h + .13 + .006 * j)
            for j in range(7):
                u = .15 + abs(r.normal(0, .07)); a_ = r.uniform(.004, .012); v = r.uniform(-.09, .10)
                da(linea(u - a_, u + a_, v, .004, .007), s0 * r.uniform(.007, .014), b * r.choice([.78, 1.18, 1.32]), h + .16 + .005 * j)
            # y el arrastre: ya no levanta los pies
            for j in range(4):
                u = -.15 - r.uniform(0, .06); a_ = r.uniform(.05, .13)
                da(linea(u - a_ * 2, u, r.uniform(-.035, .035), .001, -.006), s0 * r.uniform(.006, .012), b * r.uniform(.80, .94), h + .02 + .01 * j)
        # y después, arista adelante, hasta la cima
        p, u, s = filo()
        self.sf, self.uf = s, u
        n = 64
        q = np.linspace(.04, 1, n + 1)
        for k in range(n):
            v = np.linspace(q[k], q[k] + (q[1] - q[0]) * .66, 5)
            sk = float(np.interp(q[k], u, s))
            dx = 7 if sk < 11.5 else 0
            P.append(np.stack([np.interp(v, u, p[:, 0]), np.interp(v, u, p[:, 1]) + (9 if sk < 11.5 else 2.0)], -1))
            x, y, z, _, _ = AR.eje_(max(sk, .1))
            w.append(float(np.clip(.26 * CAM.f / CAM.pon(np.array([[x, y, z]]))[0, 2], 1.8, 12)))
            col.append(c_(104, 84, 146) * r.uniform(.9, 1.1))
            t.append(float(np.interp(sk, (0,) + AR.LEJOS, (77.9,) + GOLPES)) - .03)
        self.rastro = MO.Quieta(MO.registro(np.array(P), np.array(w), np.array(col), seco=.3, seed=12), np.array(t), .06)

    # ---- el hielo salta
    def salta(self, C, t):
        e = np.clip((t - self.sale) / self.VUELO, 0, 1)
        e = np.where(e < .5, 4 * e ** 3, 1 - (-2 * e + 2) ** 3 / 2)
        s = np.sin(np.pi * e)
        z = self.P0.mean(1) - self.org
        z = z / (np.linalg.norm(z, axis=1, keepdims=True) + 1e-6)
        P = self.P0 * (1 - e)[:, None, None] + self.P1 * e[:, None, None] + (z * (s * (40 + 170 * self.r))[:, None])[:, None] - np.array([0, 60.0]) * s[:, None, None]
        c = self.k0 * (1 - e)[:, None] + self.k1 * e[:, None]
        c = c + (c_(255, 240, 216) - c) * (.55 * s ** 2)[:, None]
        w = self.w0 * (1 - e) + self.w1 * e
        n = len(e)
        R = dict(P=P.reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * 6, cnt=np.full(n, 6, np.int32), w0=w.astype(F32), w1=w.astype(F32), c0=c.astype(F32), c1=c.astype(F32), tipo=np.zeros(n, np.uint8), fase=self.meta['fase'],
                 sem=self.meta['sem'], seco=self.meta['seco'], masc=np.zeros(n, np.int8))
        q = t < self.sale
        R['sem'], R['seco'] = np.where(q, self.m0['sem'], R['sem']), np.where(q, self.m0['seco'], R['seco'])
        # debajo, los que ya han llegado; luego el hielo que queda, en su orden; y por encima, los que vuelan
        o = np.lexsort((np.where(q, self.antes, np.arange(n)), np.where(e >= 1, 0, np.where(q, 1, 2))))
        R = MO.toma(R, o)
        MO.dibuja(C, R, 0, n, MO.diente(), SS, U)

    def grietas(self, C, t):
        """un crujido: el hielo se raja desde el pecho del hombre, como un cristal"""
        if t > self.t0 + .75:
            return
        r = np.random.default_rng(43)
        n, ra = 19, np.array([26, 95, 190, 320, 500, 740, 1060, 1500, 2050.])
        a = (np.arange(n) + r.uniform(-.32, .32, n)) / n * 2 * np.pi
        A = a[:, None] + np.cumsum(r.normal(0, .055, (n, len(ra))), 1)
        Q = self.org + np.stack([np.cos(A), np.sin(A)], -1) * (ra * r.uniform(.86, 1.14, (n, len(ra))))[..., None]
        P, w = [], []

        def raya(p, q, g):
            m = np.linspace(0, 1, 5)[:, None]
            d = np.array([-(q - p)[1], (q - p)[0]])
            P.append(p + (q - p) * m + d * np.r_[0, r.normal(0, .045, 3), 0][:, None]); w.append(g)
        for k in range(n):
            for j in range(len(ra) - 1):
                raya(Q[k, j], Q[k, j + 1], (5.6 - .42 * j) * r.uniform(.6, 1.15))
                if 0 < j < 6 and r.random() < .62:
                    raya(Q[k, j], Q[(k + 1) % n, j], (4.0 - .3 * j) * r.uniform(.6, 1.1))
                if r.random() < .30:
                    raya(.5 * (Q[k, j] + Q[k, j + 1]), .5 * (Q[(k + 1) % n, j + 1] + Q[k, j + 1]), 2.4)
        P, w = np.array(P), np.array(w)
        d = np.hypot(*(P.mean(1) - self.org).T)
        q = (d / 1900 < np.clip((t - self.t0 + .02) / .12, 0, 1)) & (t < self.t0 + .10 + .46 * np.clip(d / 1500, 0, 1) ** .8)
        if q.any():
            m = int(q.sum())
            MO.dibuja(C, MO.registro(P[q] + (2.2, 2.6), w[q] * 1.1, c_(24, 52, 98), seco=.1, seed=3), 0, m, MO.diente(), SS, U)
            MO.dibuja(C, MO.registro(P[q], w[q], c_(240, 246, 249), seco=.16, seed=4), 0, m, MO.diente(), SS, U)

    def fijo(self, t):
        """el fondo en el instante t, sin gente"""
        if t < 73.45:
            u = np.clip((t - self.t0 - .06) / .80, 0, 1)
            S = self.S0 * (1 - (1 - (1 - u) ** 3))                                 # el suelo, sin el peso, vuelve a subir
            C = np.ones((H * SS, W * SS, 3), F32) * SUELO
            C[:int(S * SS)] = c_(60, 96, 146)
            h, _ = self.an.hundida(S)
            if self.an.C is None:
                self.an.C = MO.lee_base('antecima')
            self.an.debajo(C, S, self.an.C)
            MO.dibuja(C, h, 0, len(h['cnt']), MO.diente(), SS, U)
            self.S = S
            self.salta(C, t)
            self.grietas(C, t)
            self.fino.vivos(C, t)
            return C
        if not self.lista:
            self.C = MO.lee_base('antecima')
            self.S = 0.0
            self.salta(self.C, 74.0)
            self.lista = True
        MO.seca((self.fino, self.rastro, self.noche), self.C, t)
        C = self.C.copy()
        for q in (self.fino, self.rastro, self.noche):
            q.vivos(C, t)
        return C

    # ---- los dos
    def de88(self, t):
        A = el88()
        reg, V, Z = en88((65.4 - 53.2) + 1.1)
        r = (reg['sem'] % 9973) / 9973.0
        reg = MO.toma(reg, r > .30 * (reg['fase'] > 1))
        k = (H - self.S) / H
        P = reg['P'].copy()
        P[:, 1] += .88 * (self.S + ROCKY[1] * k - ROCKY[1])
        reg['P'] = P
        return tinta(reg, hielo_de)

    def de13(self, t):
        A, L = el13()
        q = t - T13
        if q < C0 * AR.CLAVE13:
            return None, None
        if t < GOLPES[0] - .15:
            reg, V, Z = A.en(q, CAM, piezas=sin_puas(A))
            return tinta(reg, calido), V
        k = int(np.searchsorted(GOLPES, t + 1e-6, 'right')) - 1                     # en qué punto de la arista está
        d = .15 if k < 2 else .11
        ult = lambda j: diminuto(j) if j >= 3 else tinta(A.en(GOLPES[0] - .15 - T13, CAM, piezas=sin_puas(A))[0], calido) if j < 0 else tinta(L[j].en(0.0, CAM, piezas=sin_puas(L[j]))[0], calido)
        a = _M.get(('st', k)) or _M.setdefault(('st', k), ult(k))
        if k == 4 or t < GOLPES[k + 1] - d:
            return dict(a), None
        # de un sitio al siguiente va como va un brochazo: cada trazo sale de donde estaba y se arrastra hasta donde va
        b = _M.get(('st', k + 1)) or _M.setdefault(('st', k + 1), ult(k + 1))
        p = np.clip((t - GOLPES[k + 1] + d) / d, 0, 1)
        i = empareja(a, b)
        r = (a['sem'] % 9973) / 9973.0
        va = lambda v: (lambda x: x * x * (3 - 2 * x))(np.clip(v * 1.45 - .45 * r, 0, 1))
        e, cola = va(p), va(p ** 2.1)                                              # la punta y la cola: salen y llegan a la vez
        A_, B_ = a['P'].reshape(-1, 5, 2), b['P'].reshape(-1, 5, 2)[i]
        ca, cb = A_.mean(1), B_.mean(1)
        P = A_ * (1 - e)[:, None, None] + B_ * e[:, None, None]
        v = cola[:, None] + (e - cola)[:, None] * np.linspace(0, 1, 5)[None]
        Q = ca[:, None] * (1 - v)[..., None] + cb[:, None] * v[..., None]
        L = np.hypot(*(cb - ca).T) * (e - cola)
        m = (L / (L + 14 * (1 - e) + 5))[:, None, None]                            # si apenas se mueve, conserva su forma
        P = P * (1 - m) + (Q + (P - P.mean(1, keepdims=True)) * .12) * m
        m = m[:, 0, 0]
        o = dict(a)
        o['P'] = P.reshape(-1, 2).astype(F32)
        w = a['w0'] * (1 - e) + b['w0'][i] * e
        o['w0'], o['w1'] = (w * (1 - .72 * m)).astype(F32), (w * (1 + .25 * m)).astype(F32)
        o['seco'] = (a['seco'] * (1 - m) + .82 * m).astype(F32)
        h = ((a['sem'] // 9973) % 997) / 997.0
        return MO.toma(o, h > .58 * m), None                                       # estirado, el pincel no da para tapar: se ve el cuadro entre las cerdas

    def encima(self, C, t):
        reg, V = self.de13(t)
        if V is not None:
            s = sombra13(V, el13()[0].F)
            cx, cy = np.clip((self.Nc[:, 0] / 2).astype(int), 0, W // 2 - 1), np.clip((self.Nc[:, 1] / 2).astype(int), 0, H // 2 - 1)
            q = MO.toma(self.N, s[cy, cx])
            if len(q['cnt']):
                MO.dibuja(C, q, 0, len(q['cnt']), MO.diente(), SS, U)
        u = np.clip((t - 77.45) / .90, 0, 1)
        if u < 1:                                                                  # el de 1988, en hielo, donde se quedó
            h = self.de88(t)
            if u > 0 and reg is not None:                                          # y al pasar, el que vuelve lo recoge
                r = (h['sem'] % 9973) / 9973.0
                e = np.clip(u * 1.4 - .4 * r, 0, 1)
                e = e * e * (3 - 2 * e)
                j = empareja(h, reg)                                               # cabeza con cabeza, mano con mano
                Q = reg['P'].reshape(-1, 5, 2)[j]
                h['P'] = (h['P'].reshape(-1, 5, 2) * (1 - e)[:, None, None] + Q * e[:, None, None]).reshape(-1, 2).astype(F32)
                for c in ('c0', 'c1'):
                    h[c] = (h[c] * (1 - e)[:, None] + reg[c][j] * e[:, None]).astype(F32)
                h['w0'] = h['w1'] = (h['w0'] * (1 - .35 * e)).astype(F32)
                h = MO.toma(h, e < .97 - .5 * r * (u > .5))
            if len(h['cnt']):
                MO.dibuja(C, h, 0, len(h['cnt']), MO.diente(), SS, U)
        if reg is not None:
            if t > 80.9:                                                           # y la luz se lo queda
                r = (reg['sem'] % 9973) / 9973.0
                reg = MO.toma(reg, r > smooth(80.9, 81.9, t))
            if len(reg['cnt']):
                if V is not None:
                    el13()[0].mancha(C, reg)
                MO.dibuja(C, reg, 0, len(reg['cnt']), MO.diente(), SS, U)
        return C

    def lienzo(self, t):
        return self.encima(self.fijo(t), t)


class Linea(MO.Escena):
    nombre = 'linea'
    YL = 636                                               # la altura del horizonte
    XA, XB = .092, .908                                    # dónde quedan las dos luces

    def __init__(self):
        super().__init__()
        self.R, _, self.c = anochecer()
        self.R = dict(self.R)
        r = np.random.default_rng(77)
        self.r = r.random(len(self.c))
        # el fondo: brochazos casi negros
        n = 2600
        x, y, t = r.uniform(-100, W + 100, n), r.uniform(-20, H + 20, n), np.linspace(-.5, .5, 5)
        l = r.uniform(160, 620, n)
        P = np.stack([x[:, None] + t * l[:, None], y[:, None] + 5 * np.sin(t * 4 + x[:, None])], -1)
        k = np.exp(-((y - self.YL) / 210) ** 2)[:, None]
        self.F = MO.registro(P, l * .085, (c_(17, 20, 34) * (1 - k) + c_(27, 34, 58) * k) * r.uniform(.8, 1.2, (n, 1)), seco=.55, seed=78)
        self.fondo = np.ones((H * SS, W * SS, 3), F32) * c_(20, 23, 37)
        MO.dibuja(self.fondo, self.F, 0, n, MO.diente(), SS, U)
        import esc_fila
        self.blanco = esc_fila.nevada()[1]                     # el color de nieve de cada uno de esos mismos trazos: de ahí se viene

    def llano(self, t):
        """cuánto se ha aplanado el mundo: 0 es el lienzo de nieve con los diez nombres; 1, el horizonte"""
        e = float(np.clip((t - self.t0) / 1.25, 0, 1))
        return e * e * e * (e * (6 * e - 15) + 10)

    @staticmethod
    def largo(e):
        """y cuánto se ha ensanchado: primero baja y luego se abre, para que ningún nombre se salga del cuadro"""
        return e ** 5

    def lienzo(self, t):
        e = self.llano(t)
        (xr, yr), (xs, ys) = (ROCKY[0] + 60, ROCKY[1] - 14), CIMA
        b = (self.XB - self.XA) * W / (xs - xr)
        P = self.R['P']
        x, y = P[:, 0], P[:, 1]
        yr_ = yr + (x - xr) * (ys - yr) / (xs - xr)
        ex = self.largo(e)
        X = x + ex * (self.XA * W + (x - xr) * b - x)
        k = .032
        Y = y + e * (self.YL + (y - yr_) * k - y)
        C = self.fondo.copy()
        if e < .62 and self.C is not None:                                         # debajo sigue el lienzo de nieve, que se aplana y se hace de noche con todo
            import nombres
            if not hasattr(self, 'noche'):
                self.noche = MO.lee_base('segunda')
            A = nombres.plano(e)
            A[:, 2] = A[:, 2] * SS + (A[:, :2].sum(1) - 1) * (SS - 1) / 2
            g = float(smooth(.06, .78, 1.25 * e - .125))
            a = cv2.warpAffine(np.full((H * SS, W * SS), 1 - float(smooth(.34, .60, e)), F32), A, (W * SS, H * SS), flags=cv2.INTER_LINEAR)[..., None]
            C = C * (1 - a) + cv2.warpAffine(self.C * (1 - g) + self.noche * g, A, (W * SS, H * SS), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * a
        R = dict(self.R)
        # las dos luces no se estiran con el paisaje: se recogen hasta ser dos destellos
        n_ = R['ini'].astype(np.int64)
        lp = np.repeat(R['luz'], R['cnt'])
        va = []
        for j, cx, cy, an, al in ((1, self.XA * W, self.YL, 26, 3.0), (2, self.XB * W, self.YL - 1, 26, 3.0)):
            q = lp == j
            xc, yc = np.median(x[q]), np.median(y[q])
            sx, sy = np.abs(x[q] - xc).max() + 1e-6, np.abs(y[q] - yc).max() + 1e-6
            gx, gy = (1 - e) * sx + e * an, (1 - e) * sy + e * al
            X[q] = (1 - ex) * xc + ex * cx + (x[q] - xc) / sx * gx
            Y[q] = (1 - e) * yc + e * cy + (y[q] - yc) / sy * gy
            va.append(((1 - ex) * xc + ex * cx, (1 - e) * yc + e * self.YL))
        R['P'] = np.stack([X, Y], -1).astype(F32)
        w = np.where(R['luz'] > 0, 1 - .90 * e, 1 - .74 * e).astype(F32)
        R['w0'], R['w1'] = R['w0'] * w, R['w1'] * w
        # se apaga una; un poco después, la otra
        c = R['c0'] * (1 + .45 * e)
        if e < 1:                                                                  # la nieve se hace de noche mientras se aplana, con un último arrebol; las dos luces se quedan
            g = smooth(.06, .80, np.clip(1.25 * e - .25 * self.r, 0, 1) / np.where(R['luz'] > 0, 1.12, 1.0))[:, None]
            b = self.blanco * (1 - g) + c * g
            c = b + (c_(226, 150, 122) * (.35 + .65 * b.mean(1, keepdims=True) / 255) - b) * (.34 * (4 * g * (1 - g)) ** 1.5)
        for j, h in ((1, GU.LUCES[0]), (2, GU.LUCES[1])):
            if t > h:
                q = np.nonzero(R['luz'] == j)[0]
                a = np.clip((t - h - .30 * self.r[q]) / .10, 0, 1)[:, None]
                c[q] = c[q] * (1 - a) + c_(44, 58, 100) * (.8 + .4 * self.r[q])[:, None] * a
        fin = np.clip((t - (self.t0 + 3.75) - 1.25 * self.r) / .22, 0, 1)[:, None]            # y la línea se va quedando sin trazos
        c = c * (1 - fin) + c_(20, 23, 37) * fin
        R['c0'] = R['c1'] = c.astype(F32)
        q = (np.minimum.reduceat(R['P'][:, 0], R['ini'].astype(np.int64)) < W + 40) & (np.maximum.reduceat(R['P'][:, 0], R['ini'].astype(np.int64)) > -40) & (fin[:, 0] < .99)
        if e > .02:                                                                # las luces, encima de todo
            o = np.r_[np.nonzero(q & (R['luz'] == 0))[0], np.nonzero(q & (R['luz'] > 0))[0]]
        else:
            o = np.nonzero(q)[0]
        if e < .12:                                                                # el lienzo ya está pintado: estos mismos trazos vuelven a darse encima poco a poco, sin que se note el cambio de mano
            o = o[self.r[o] < 1.02 * smooth(0, .12, e)]
        nl = int((R['luz'][o] == 0).sum()) if e > .02 else len(o)
        if not len(o):
            return C
        R = MO.toma(R, o)
        if nl:
            MO.dibuja(C, R, 0, nl, MO.diente(), SS, U)
        if e > .86:                                                                # el resplandor de cada una, que va con ella
            for x, h, (x0, y0) in zip((self.XA * W, self.XB * W), GU.LUCES, va):
                k = float(smooth(.86, 1, e) * smooth(h + .34, h + .02, t))
                if k > .02:
                    r = np.random.default_rng(int(x))
                    n = 46
                    d = r.normal(0, 1, (n, 2)) * (62, 5.5)
                    s = np.linspace(-.5, .5, 4)
                    l = r.uniform(26, 90, n)
                    P = np.stack([x0 + d[:, :1] + s * l[:, None], y0 + d[:, 1:] + 0 * s], -1)
                    f = np.exp(-(d[:, 0] / 62) ** 2 / 2 - (d[:, 1] / 5.5) ** 2 / 2)[:, None] * k
                    q = np.argsort(f[:, 0])
                    g = MO.registro(P[q], r.uniform(2.0, 4.6, n), (c_(46, 44, 74) * (1 - f) + c_(232, 138, 86) * f)[q], seco=.5, seed=5)
                    MO.dibuja(C, g, 0, n, MO.diente(), SS, U)
        if len(o) > nl:
            MO.dibuja(C, R, nl, len(o), MO.diente(), SS, U)
        return C
