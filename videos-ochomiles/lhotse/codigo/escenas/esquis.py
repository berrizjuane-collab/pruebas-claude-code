"""esquis.py — de 49,4 a 54,6 s. Lo que antes era subida. Dos virajes blancos de lado a lado cruzan la aguja y la tapan: esa pintura blanca es la nieve
del corredor, y encima se pintan las paredes y el cielo. Bajan dos personas, un viraje por negra, y la última nieve que levantan se lleva el cuadro.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cv2
import numpy as np

import bajada as BA
import cumbre as CU
import guion as GU
import motor as MO
import mundo as MU
import piel as PI
import raster as RA
from base import F32, Ctx, lum, mix, smooth
from escenas.fila import tiempos
from escenas.ladera import HORAS, Ladera
from escenas.suizos import PI_azar, Suizos
from pintor import dibuja

W, H, SS, U = MO.W, MO.H, MO.SS, MO.U
c_ = MO.c_
G = MO.CACHE + 'gente/'
HORAS['2018'] = (*BA.sol_mapa(), (((70, 94, 150), (214, 214, 216)), ((34, 34, 52), (186, 140, 96)), ((104, 72, 42), (236, 176, 88)), (22, 28, 58)))
LUZ, VELO, FRIA = c_(255, 250, 238), c_(206, 216, 234), c_(142, 162, 206)
N_ = np.array((0, np.cos(BA.ALFA), np.sin(BA.ALFA)))
CAE = np.array((0, -np.sin(BA.ALFA), np.cos(BA.ALFA)))


# ---------------------------------------------------------------- los dos virajes que tapan la aguja
#        la línea: de arriba a la derecha hasta abajo a la derecha, en dos curvas. Se frena en cada curva, que es donde muerden los cantos
CURVA = np.array([(2300, -260), (1500, 60), (560, 190), (-60, 330), (40, 560), (900, 610), (1760, 650), (2030, 830), (1500, 960), (500, 1000), (-420, 1040)], float)


def virajes(t0, seed=18):
    """una brocha de un metro que baja en zigzag. → registro y hora de cada trazo"""
    from scipy.interpolate import CubicSpline
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(CURVA, axis=0), axis=1))]
    f = CubicSpline(d, CURVA)
    s = np.linspace(0, d[-1], 1600)
    p, v = f(s), f(s, 1)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    n = np.stack([-v[:, 1], v[:, 0]], 1)
    n *= np.sign(np.interp(s, [0, d[-1] * .36, d[-1] * .37, d[-1]], [-1, -1, 1, 1]))[:, None]
    n[:, :] = np.where((n[:, 1] < 0)[:, None], -n, n)                                             # siempre hacia abajo de la pantalla
    k = np.r_[0, np.cumsum(.35 + .9 * np.exp(-((s[1:] - d[3]) / 420) ** 2) + .8 * np.exp(-((s[1:] - d[7]) / 380) ** 2))]
    hora = t0 + .62 * (k / k[-1]) ** 1.06
    r = np.random.default_rng(seed)
    P, w, c, na, fa = [], [], [], [], []
    for capa, (m, an, la, me) in enumerate(((120, 118, 780, 300), (260, 62, 620, 330), (520, 30, 420, 360), (420, 13, 300, 430))):
        for _ in range(m):
            a = r.uniform(-.02, 1.0) * d[-1]
            l = la * r.uniform(.7, 1.3)
            q = np.clip(np.linspace(a, a + l, 9), 0, d[-1])
            o = np.clip(r.normal(0, .46), -1.15, 1.15) * me
            i = q / d[-1] * 1599
            j = np.arange(1600)
            pt = np.stack([np.interp(i, j, p[:, e]) + np.interp(i, j, n[:, e]) * (o + 9 * np.sin(q / 90 + 6 * o)) for e in (0, 1)], 1)
            P.append(pt)
            w.append(an * r.uniform(.65, 1.3))
            z = np.clip(.5 + .5 * o / me + r.normal(0, .22), 0, 1)                                    # arriba, al sol; el borde de abajo hace sombra
            c.append(mix(LUZ, VELO, min(1, z * 1.5)) if z < .72 else mix(VELO, FRIA, min(1, (z - .72) * 2.6)))
            na.append(np.interp(a, s, hora) + .022 * capa + .02 * r.random())
            fa.append(1 + capa)
    # y lo que salta por fuera de cada curva
    for _ in range(420):
        g = r.integers(0, 2)
        a = d[3 if g == 0 else 7] + r.normal(0, 330)
        i = np.clip(a, 0, d[-1]) / d[-1] * 1599
        b = np.array([np.interp(i, np.arange(1600), p[:, e]) for e in (0, 1)])
        u = np.array((-1 if g == 0 else 1, -.15)) + r.normal(0, .42, 2)
        l = r.uniform(90, 400)
        q = np.linspace(.35, 1, 9)[:, None]
        P.append(b + u * l * q + np.array((0, 1.0)) * 190 * q ** 2)
        w.append(r.uniform(4, 15))
        c.append(mix(LUZ, VELO, r.random()))
        na.append(np.interp(np.clip(a, 0, d[-1]), s, hora) + .05 + l / 5200)
        fa.append(4)
    P, w, c, na, fa = np.array(P), np.array(w), np.array(c), np.array(na), np.array(fa)
    o = np.lexsort((na, fa))
    o = o[np.argsort(na[o] + .05 * fa[o], kind='stable')]
    return MO.registro(P[o], w[o], c[o], seco=np.array((0, .10, .28, .42, .5))[fa[o]], seed=seed), na[o]


# ---------------------------------------------------------------- la nieve que levantan
class Polvo:
    """cada grano sale del canto cuando el esquí muerde, vuela y cae: una pincelada corta en la dirección en que va"""

    def __init__(self, k, seed, n=5200):
        r = np.random.default_rng(seed)
        t = np.sort(r.uniform(GU.c(19) - .1, 55.0, n * 3))
        u = (t - BA.T0 + BA.FASE + BA.QUIENES[k][1]) % 1.3
        f = 2 * np.pi * u / 1.3
        th = np.radians(66) * np.tanh(2.3 * np.sin(f)) / np.tanh(2.3)
        pe = 1 - np.abs(np.cos(f)) ** 2.6
        q = r.random(len(t)) < pe ** 2.2 * .62
        t, th, pe = t[q], th[q], pe[q]
        m = len(t)
        d = np.cos(th)[:, None] * CAE + np.sin(th)[:, None] * np.array((1.0, 0, 0))
        self.t = t
        self.p = BA.baja(k, t) + d * r.uniform(-.85, .75, (m, 1)) + CAE * r.uniform(0, .22, (m, 1)) + N_ * .02
        g = r.gamma(2.0, .5, (m, 1))
        self.v = d * r.uniform(.8, 4.4, (m, 1)) + CAE * (.8 + 2.3 * g) * pe[:, None] + N_ * r.uniform(.5, 1.0, (m, 1)) * (1.0 + 1.5 * g) + r.normal(0, .55, (m, 3))
        self.vida = r.uniform(.30, .72, m) * (.8 + .25 * g[:, 0])
        self.w = r.uniform(.010, .034, m) * (1 + 1.6 * (r.random(m) < .16))
        self.z = r.random(m)
        self.sem = r.integers(0, 2 ** 31, m).astype(np.uint32)

    def en(self, t, cam, delta=.050):
        a = t - self.t
        q = np.nonzero((a > .004) & (a < self.vida))[0]
        if not len(q):
            return None
        e = np.maximum(a[q][:, None] - np.linspace(0, delta, 5)[None] * np.minimum(1, a[q] / delta)[:, None], 0)[..., None]
        k, g = 1.5, np.array((0, -9.8, 0))
        x = self.p[q][:, None] + (self.v[q][:, None] - g / k) * (1 - np.exp(-k * e)) / k + g * e / k
        c = cam.pon(x)
        z = c[..., 2].min(1)
        b = a[q] / self.vida[q]
        w = self.w[q] * (1 + 2.6 * b) * cam.f / np.maximum(z, .3) * smooth(1.0, .72, b) * smooth(0, .06, b)
        ok = (z > .35) & (w > .5) & ((x[:, 0] @ N_) > -.03) & (np.abs(c[:, 2, 0] - W / 2) < W * .7) & (np.abs(c[:, 2, 1] - H / 2) < H * .8)
        if not ok.any():
            return None
        q, z, w, c = q[ok], z[ok], w[ok], c[ok]
        o = np.argsort(-z)
        co = LUZ + (FRIA - LUZ) * (np.clip(self.z[q] * 1.7 - .8, 0, 1) * .9)[:, None]
        return MO.registro(c[o, :, :2], np.clip(w[o], 1.0, 60), co[o], self.sem[q[o]], .5)


# ---------------------------------------------------------------- la última: tapa el cuadro
def ola(pies, t0, seed=30, tarda=.42):
    """pies(t): por dónde pasan los esquís en la pantalla. Un abanico que crece desde ahí, hacia arriba y hacia quien mira"""
    r = np.random.default_rng(seed)
    P, w, c, na, fa = [], [], [], [], []
    for capa, (m, an, l0, l1) in enumerate(((210, 126, 500, 1500), (560, 68, 300, 1500), (1150, 30, 200, 1400), (1100, 12, 200, 1600))):
        for _ in range(m):
            u = r.random() ** .8
            tt = t0 + u * tarda * .72
            b = pies(tt) + r.normal(0, 46, 2)
            if u > .30 and r.random() < .62:                                                       # el abanico se abre hasta el otro lado del cuadro
                b = np.array((r.uniform(.10, 1.12) * W, r.uniform(.62, 1.10) * H - 200 * (u > .7)))
            g = np.radians(np.clip(r.normal(-92 + 30 * (.5 - u) + 26 * (b[0] / W - .3), 34), -190, 10))
            l = r.uniform(l0, l1) * (.75 + .35 * np.sin(-g))
            q = np.linspace(.02 if capa < 2 else r.uniform(.05, .6), 1, 7)[:, None]
            v = np.array((np.cos(g), np.sin(g)))
            P.append(b + v * l * q + np.array((0, 1.0)) * 260 * q ** 2 * r.uniform(.4, 1.2))
            w.append(an * r.uniform(.6, 1.35))
            z = np.clip(r.beta(1.4, 2.2) + .20 * (np.cos(g) < -.3), 0, 1)
            c.append(mix(LUZ, VELO, min(1, z * 1.7)) if z < .6 else mix(VELO, FRIA, min(1, (z - .6) * 2.0)))
            na.append(tt + .02 * capa + .015 * r.random())
            fa.append(1 + capa)
    P, w, c, na, fa = np.array(P), np.array(w), np.array(c), np.array(na), np.array(fa)
    o = np.argsort(na + .03 * fa, kind='stable')
    return MO.registro(P[o], w[o], c[o], seco=np.array((0, .12, .3, .45, .5))[fa[o]], seed=seed), na[o]


class Esquis(MO.Escena):
    nombre = 'esquis'

    def __init__(self, solo=None):
        super().__init__()
        self.la = Ladera()
        BA.allana(self.la)
        Suizos.hora(self.la.h, CU.tinta, self.la.s.muestra, '2018')
        Suizos.hora(self.la.v, MU.tinta, MU._muestra, '2018')
        self.fi = self.fina()
        self.la_ = self.lado()
        for h in (self.la.h, self.la_):                                                          # por donde bajan ya hay nieve fina: ahí las brochas gordas no pintan nada
            q = BA.al_sitio(h['Q'][:, 2].astype(np.float64))
            k = ~((np.abs(q[:, 0]) < 14) & (q @ CAE > -7) & (q @ CAE < 64))
            for a in h:
                h[a] = h[a][k]
        self.gente = {k: self.quien(k) for k in (1, 0) if solo is None or k in solo}
        self.polvo = {k: Polvo(k, 40 + k) for k in (0, 1)}
        self.vi, self.nv = virajes(self.t0 - .03)
        self.ola, self.no = ola(self.pies, 54.10)
        self.horas()

    def pies(self, t):
        c = BA.camara(t)
        p = c.pon(BA.baja(0, t)[None] + (0, .1, 0))[0]
        return np.array((np.clip(p[0], -500, W + 300), np.clip(p[1], 700, 1220)))

    def fina(self):
        """la nieve por la que bajan: el viento la ha dejado en lomos, y las pinceladas van con él, cruzadas a la pendiente"""
        f = MO.CACHE + 'nieve_2018.npz'
        if not os.path.exists(f):
            r = np.random.default_rng(58)
            p_, nx, nb = .05, 680, 1560                                                    # una casilla cada 5 cm: 34 m de ancho por 78 de bajada
            an = np.radians(-17.0)
            z = 0
            for am, la, co in ((.30, 3.2, .75), (.10, 1.3, .22), (.030, .55, .08)):
                q = r.standard_normal((nb + 800, nx + 800)).astype(F32)
                q = cv2.GaussianBlur(q, (0, 0), sigmaX=la / p_ / 2, sigmaY=co / p_ / 2)
                q = cv2.warpAffine(q, cv2.getRotationMatrix2D((nx / 2 + 400, nb / 2 + 400), -np.degrees(an), 1), (nx + 800, nb + 800))[400:-400, 400:-400]
                z = z + am * q / q.std()
            hb, hx = np.gradient(z, p_)
            n = N_ - hx[..., None] * .42 * np.array((1.0, 0, 0)) - hb[..., None] * .42 * CAE
            l = (n @ BA.SOL) / np.linalg.norm(n, axis=-1)
            to = np.clip((l - l.mean()) / l.std() * .20 + .52, 0, 1).astype(F32)
            nivel = [cv2.GaussianBlur(to, (0, 0), k) for k in (16, 8, 4, 1.6)]
            mu = lambda m, x, y: cv2.remap(m, ((x + nx * p_ / 2) / p_ - .5).astype(F32).reshape(-1, 1), ((y + 9) / p_ - .5).astype(F32).reshape(-1, 1), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, 0]
            Q, w, c, ni = [], [], [], []
            for k, (an_, um, medio) in enumerate(((1.25, 0, 17), (.60, .035, 16), (.30, .05, 13), (.155, .07, 7.5))):
                sl, sw = an_ * 2.6, an_ * .70
                gx, gb = np.meshgrid(np.arange(-medio, medio, sl), np.arange(-9, 68, sw))
                x = (gx + (np.arange(gx.shape[0]) % 2)[:, None] * sl / 2).ravel() + r.uniform(-.4, .4, gx.size) * sl
                y = gb.ravel() + r.uniform(-.45, .45, gx.size) * sw
                v = mu(nivel[k], x, y)
                if k:
                    e = np.abs(v - mu(nivel[k - 1], x, y))
                    q = (e > um) & (np.abs(x) < medio)
                    x, y, v = x[q], y[q], v[q]
                m = len(x)
                th = an + .20 * np.sin(x / 5.1 + 1.3) * np.cos(y / 7.3) + r.normal(0, .10, m)
                u = np.linspace(-.5, .5, 6)[None]
                l_ = an_ * r.uniform(3.6, 7.2, m)[:, None]
                cu = r.normal(0, .16, m)[:, None]
                px, py = x[:, None] + l_ * (u * np.cos(th)[:, None] - cu * (u ** 2 - .08) * np.sin(th)[:, None]), y[:, None] + l_ * (u * np.sin(th)[:, None] + cu * (u ** 2 - .08) * np.cos(th)[:, None])
                M = BA.al_mundo(np.stack([px, -np.sin(BA.ALFA) * py, np.cos(BA.ALFA) * py], -1))
                M[..., 2] = self.la.s.altura(M[..., 0].ravel(), M[..., 1].ravel()).reshape(M.shape[:2]) + .01
                Q.append(M)
                w.append(an_ * r.uniform(.7, 1.25, m))
                t_ = np.clip(v + r.normal(0, .045, m), 0, 1)[:, None]
                co = np.where(t_ < .5, c_(142, 166, 212) + (c_(212, 220, 234) - c_(142, 166, 212)) * t_ * 2, c_(212, 220, 234) + (c_(254, 246, 230) - c_(212, 220, 234)) * (t_ * 2 - 1))
                c.append(co + r.normal(0, 2.2, (m, 3)))
                ni.append(np.full(m, k + 2))
            Q = np.concatenate(Q)
            m = len(Q)
            nor = (BA.al_mundo(N_) - BA.al_mundo((0, 0, 0)))[None].repeat(m, 0)
            np.savez(f, Q=Q, w=np.concatenate(w).astype(F32), col=np.clip(np.concatenate(c), 0, 252).astype(F32), niv=np.concatenate(ni).astype(np.uint8), nor=nor.astype(F32), sem=r.integers(0, 2 ** 31, m).astype(np.uint32))
        d = np.load(f)
        h = {k: d[k] for k in d.files}
        h['c_2018'] = h['col']
        # la de alrededor, del mismo color
        ro = self.la.s.muestra(CU.local()['roca'], self.la.h['Q'][:, 2, 0], self.la.h['Q'][:, 2, 1])
        c = self.la.h['c_2018']
        l = lum(c)[:, None]
        n = np.where(l < 150, c_(84, 106, 164) + (c_(200, 212, 232) - c_(84, 106, 164)) * np.clip((l - 70) / 80, 0, 1), c_(200, 212, 232) + (c_(246, 240, 228) - c_(200, 212, 232)) * np.clip((l - 150) / 70, 0, 1))
        self.la.h['c_2018'] = (c + (n - c) * (.90 * (1 - smooth(.30, .62, ro)))[:, None]).astype(F32)
        return h

    def lado(self):
        """la nieve de los lados, que desde abajo se ve casi de canto: pinceladas más cortas, para que ahí también haya mano"""
        f = MO.CACHE + 'nieve_2018_lado.npz'
        if not os.path.exists(f):
            m, mu = CU.local(), self.la.s.muestra
            x, y, _ = BA.al_mundo(BA.baja(0, 53.0))
            h = MU.siembra(CU.tinta(*HORAS['2018'])[0], [(3.4, 0), (1.8, 0), (.95, 3)], (x - 75, y - 130, x + 75, y + 25), seed=59, tierra=self.la.s)
            u, v = h['Q'][:, 2, 0], h['Q'][:, 2, 1]
            de = BA.ojo(BA.camara(53.0)).pon(h['Q'][:, 2].astype(np.float64))[0][:, 0] > 1350                # a la derecha, también la roca que apenas asoma
            k = de | ((mu(m['roca'], u, v) < .5) & (mu(m['corr'], u, v) > 8))
            h = {q: a[k] for q, a in h.items()}
            r = np.random.default_rng(60)
            c, n = h['col'], len(h['w'])
            g = lum(c)[:, None]
            c = c + (g * c_(.80, .98, 1.42) - c) * np.clip((c[:, 2:] - c[:, :1]) / 60, 0, 1) * .6                                # la sombra, azul y no violeta
            h['col'] = np.clip(c * (1 + r.normal(0, .10, (n, 1))) + r.normal(0, 2, (n, 3)), 0, 250).astype(F32)
            np.savez(f, **h)
        d = np.load(f)
        h = {k: d[k] for k in d.files}
        h['c_2018'] = h['col']
        return h

    @staticmethod
    def quien(k):
        """el ciclo de dos virajes, cerrado sobre sí mismo"""
        n = f'esqui{k}'
        ks = [t for t, _ in tiempos(n + '_??.??_t.npz')]
        de = [(t, q[:-4]) for t, q in tiempos(n + '_??.??.npz')]
        ex = lambda q: round(q * 30) / 30                                              # los nombres llevan dos decimales; el paso es de un treintavo
        ks_ = [ex(t) for t in ks]
        de_ = [(ex(t), q) for t, q in de]
        de_ = [(de_[-1][0] - 1.3, de_[-1][1])] + de_ + [(1.3, de_[0][1]), (de_[1][0] + 1.3, de_[1][1])]
        g = PI.carga([f'{G}{n}_{t:05.2f}' for t in ks] + [f'{G}{n}_{ks[0]:05.2f}'], ks_ + [1.3], de_)
        g.imprime = True
        g.pz = np.array([q[1] not in (0, 20) for q in g.noms])
        return g

    # ------------------------------------------------------------ cuándo nace cada trazo
    def horas(self):
        cam = BA.camara(self.t0)
        o = BA.ojo(cam)
        r = np.random.default_rng(2018)
        m = CU.local()
        self.nace = []
        for h, mas in ((self.la.v, .0), (self.la.h, .10), (self.la_, .12), (self.fi, .16)):
            P, z = o.pon(h['Q'][:, 2].astype(np.float64))
            x, y = np.clip(P[:, 0] / W, -.2, 1.2), np.clip(P[:, 1] / H, -.2, 1.2)
            ro = self.la.s.muestra(m['roca'], h['Q'][:, 2, 0], h['Q'][:, 2, 1]) if h is not self.la.v else np.ones(len(z))
            n = self.t0 + .36 + .42 * y + .20 * np.abs(x - .55) + .30 * (1 - np.clip(ro, 0, 1)) + mas + .05 * h['niv'] + .10 * r.random(len(z))
            n[z < 3] = self.t0
            self.nace.append(n.astype(F32))
        self.cielo(o)

    def cielo(self, o):
        W2, H2 = 2600, 1500
        o2 = MU.Ojo(W2, H2, o.o, o.o + o.M[:, 2] + np.array((0, 0, .22)), 84)
        f = MO.CACHE + 'cielo_2018.npz'
        if not os.path.exists(f):
            jj, ii = np.meshgrid(np.arange(W2, dtype=F32) + .5, np.arange(H2, dtype=F32) + .5)
            v = np.stack([(jj - o2.cx) / o2.f, (o2.cy - ii) / o2.f, np.ones_like(jj)], -1) @ o2.M.T
            v /= np.linalg.norm(v, axis=-1, keepdims=True)
            e = np.degrees(np.arcsin(np.clip(v[..., 2], -1, 1)))
            g = Ctx(W2, H2, 21)
            x = np.array((5, 22, 36, 60), float)
            c = np.array(((150, 174, 204), (92, 126, 176), (54, 84, 142), (30, 50, 102)), float)
            on = e + 5 * (g.fbm(1.8, 3) - .5)
            T = np.stack([np.interp(on, x, c[:, i]) for i in range(3)], -1)
            rr = np.random.default_rng(5)
            s = sum(a * (lambda b: b / b.std())(cv2.GaussianBlur(rr.standard_normal((H2, W2)).astype(F32), (0, 0), sigmaX=x_, sigmaY=y_)) for a, x_, y_ in ((.7, 240, 15), (.6, 120, 6), (.3, 60, 2)))
            s = cv2.warpAffine(s, cv2.getRotationMatrix2D((W2 / 2, H2 / 2), 24, 1.3), (W2, H2), borderMode=cv2.BORDER_REFLECT)
            T = T + (c_(196, 210, 230) - T) * (.42 * smooth(.6, 2.2, s))[..., None]
            T = (T * (.90 + .20 * g.fbm(3.0, 4))[..., None]).astype(F32)
            np.savez(f, **MU.cielo(o2, T, [(46, 84, None), (24, 66, 5.0), (12, 56, 7.0)], seed=22, largo=4.4))
        d = np.load(f)
        self.sk = {k: d[k] if d[k].ndim else float(d[k]) for k in d.files}
        q = MO.centro(MU.pon_cielo(o, self.sk))
        z = np.random.default_rng(6).random(len(q))
        self.nk = self.t0 + .30 + .46 * np.clip(np.hypot(q[:, 0] / W - .62, q[:, 1] / H - .45), 0, 1.3) + .07 * (self.sk['fase'].astype(float) - 1) + .10 * z
        c = BA.camara(self.t0 + .8)                                                       # donde va a haber nieve o roca, el blanco se queda
        D = cv2.dilate((self.la.fondo(BA.ojo(c)) <= 0).astype(np.uint8), np.ones((9, 9), np.uint8))
        q = MO.centro(MU.pon_cielo(BA.ojo(c), self.sk)) / 2
        i, j = np.clip(q[:, 1], 0, D.shape[0] - 1).astype(int), np.clip(q[:, 0], 0, D.shape[1] - 1).astype(int)
        self.nk[(D[i, j] == 0) & (q[:, 1] > 0)] = self.t0 + 1.72

    # ------------------------------------------------------------ el cuadro
    def blanco(self, t):
        """la aguja y los dos virajes que la tapan"""
        fin = self.nv.max() + .16
        if t > fin:
            if not hasattr(self, 'tapado'):
                C = self.C.copy()
                dibuja(C, self.vi, 0, len(self.nv), MO.diente(), SS, U)
                self.tapado = C
            return self.tapado.copy()
        C = self.C.copy()
        q = np.nonzero(self.nv <= t)[0]
        if len(q):
            dibuja(C, MO.toma(self.vi, q), 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - np.clip((t - self.nv[q]) / .15, 0, 1)) ** 1.5).astype(F32))
        return C

    def lienzo(self, t):
        cam = BA.camara(t)
        o = BA.ojo(cam)
        D = self.la.fondo(o)
        ya = t > self.t0 + 1.72
        C = self.C.copy() if ya else self.blanco(t)
        luces = {'2018': 1.0}
        q = np.nonzero(self.nk <= t)[0]
        if len(q):
            r = MU.pon_cielo(o, self.sk)
            c = MO.centro(r)[q]
            q = q[(c[:, 0] > -140) & (c[:, 0] < W + 140) & (c[:, 1] > -140) & (c[:, 1] < H + 140)]
            dibuja(C, MO.toma(r, q), 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - np.clip((t - self.nk[q]) / .15, 0, 1)) ** 1.6).astype(F32))
        if ya:
            self.la.imprime(C, o, D, luces, .92)
        for (h, cerca, wmax, tol, corta), n in zip(((self.la.v, 60, 80, 14.0, .30), (self.la.h, 2.2, 190, 3.5, .12), (self.la_, 2.2, 90, 2.5, .30), (self.fi, 1.2, 150, 1.3, .06)), self.nace):
            r = MU.visibles(o, h, D, 2, wmin=1.2, wmax=wmax, cerca=cerca, tol=tol, corta=corta)
            i = r['id']
            c = self.la.color(h, i, luces)
            if h is self.la.v:
                d = np.linalg.norm(h['Q'][i, 2].astype(np.float64) - o.o, axis=1)
                c = c + (c_(116, 142, 186) - c) * (.40 * (1 - np.exp(-d / 2600)))[:, None]
            elif h is self.fi:
                c = self.sombras(c, h['Q'][i, 2], t, h['niv'][i])
            r['c0'] = r['c1'] = np.clip(c, 0, 252).astype(F32)
            if ya:
                dibuja(C, r, 0, len(i), MO.diente(), SS, U)
            else:
                q = np.nonzero(n[i] <= t)[0]
                dibuja(C, MO.toma(r, q), 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - np.clip((t - n[i[q]]) / .15, 0, 1)) ** 1.6).astype(F32))
        for k in (1, 0):
            if t > self.t0 + (.50 if k == 0 else .62):
                self.huella(C, k, t, cam)
        for k in (1, 0):
            self.persona(C, k, t, cam)
        return self.tapa(C, t)

    def sombras(self, c, Q, t, niv):
        """la sombra de cada quien en la nieve, según el sol"""
        q = BA.al_sitio(Q)
        f = np.zeros(len(c))
        for k, g in self.gente.items():
            p = BA.baja(k, t)
            V = g.malla(BA.ciclo(k, t))[2][np.unique(g.F[g.pz[g.I]])[::2]].astype(np.float64)
            a = V - BA.SOL * ((V @ N_) / (BA.SOL @ N_))[:, None]
            m = np.zeros((160, 160), np.uint8)
            i, j = ((a[:, 0] + 4) / .05).astype(int), ((a @ CAE + 4) / .05).astype(int)
            b = (i >= 0) & (j >= 0) & (i < 160) & (j < 160)
            m[i[b], j[b]] = 1
            m = cv2.GaussianBlur(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(F32), (0, 0), 1.2)
            d = q - p
            i, j = np.clip((d[:, 0] + 4) / .05, 0, 159).astype(int), np.clip((d @ CAE + 4) / .05, 0, 159).astype(int)
            f = np.maximum(f, m[i, j] * (np.abs(d @ N_) < 1.0))
        f = f * np.where(niv == 2, float(smooth(self.t0 + 1.34, self.t0 + 1.72, t)), 1.0)         # mientras se pinta, la brocha gorda no la lleva: sería un borrón
        return c + (c_(92, 114, 166) - c) * (.86 * f * smooth(110, 170, lum(c)))[:, None]

    def huella(self, C, k, t, cam):
        """cada viraje, una pincelada larga en la nieve"""
        de = BA.QUIENES[k][1]
        u1 = t - BA.T0 + BA.FASE + de
        P, w, c, s = [], [], [], []
        for j in range(int(np.floor(u1 / .65)) + 1):
            a, b = j * .65 + .07, min((j + 1) * .65 - .05, u1)
            if b - a < .03:
                continue
            x = np.linspace(a, b, 14)
            p = BA.baja(k, x + BA.T0 - BA.FASE - de)
            for lado, an, co in ((.12, .62, c_(168, 186, 220)), (.42, .20, c_(254, 250, 240)), (-.14, .13, c_(122, 146, 198)), (.10, .22, c_(146, 168, 212))):
                q = cam.pon(p + CAE * (lado + .34 * np.sin(np.pi * np.clip((x - a) / .53, 0, 1)))[:, None])
                if q[:, 2].min() < .5:
                    continue
                P.append(q[:, :2])
                w.append(an * .62 * cam.f / np.median(q[:, 2]))
                c.append(co)
                s.append(1000 * k + 10 * j + len(P) % 4)
        if P:
            r = MO.registro(np.array(P), np.clip(w, 1.2, 150), np.array(c), np.array([PI_azar(x) * 2 ** 31 for x in s]).astype(np.uint32), .62)
            dibuja(C, r, 0, len(P), MO.diente(), SS, U)

    def persona(self, C, k, t, cam):
        if k not in self.gente:
            return
        g, p = self.gente[k], BA.baja(k, t)
        z = float((p + (0, .8, 0) - cam.o) @ cam.M[:, 2])
        if z > .9 and t > self.t0 + .30:
            c2 = RA.CamaraB(W, H, cam.o - p, cam.mira - p, cam.lente, cam.corr)
            r, V, Z = g.en(BA.ciclo(k, t), c2, piezas=g.pz)
            if z > 7:
                r = MO.toma(r, np.nonzero(r['w0'] > .55)[0])
                r['w0'] = r['w1'] = np.maximum(r['w0'], 1.3)
            u = float(smooth(self.t0 + .30, self.t0 + .75, t))                                # salen de detrás del blanco, de arriba abajo
            if u < 1:
                y = MO.centro(r)[:, 1]
                a, b = y.min(), y.max()
                r = MO.toma(r, np.nonzero((y - a) / max(b - a, 1) + .25 * PI_azar(r['id']) < 1.3 * u)[0])
            else:
                g.mancha(C, r, .80)
            dibuja(C, r, 0, len(r['cnt']), MO.diente(), SS, U)
        r = self.polvo[k].en(t, cam)
        if r is not None and t > self.t0 + .5:
            dibuja(C, r, 0, len(r['cnt']), MO.diente(), SS, U)

    def tapa(self, C, t):
        q = np.nonzero(self.no <= t)[0]
        if len(q):
            dibuja(C, MO.toma(self.ola, q), 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - np.clip((t - self.no[q]) / .16, 0, 1)) ** 1.5).astype(F32))
        return C

    def fuerza(self, t):
        return dict(tiza=(.60, .50, .40), hueco=.62, borde=.85, tono=.5)


if __name__ == '__main__':
    import time
    import letras
    VER = os.environ.get('LHOTSE_VER', MO.SALIDA)
    a = time.time()
    e = Esquis()
    print('lista', f'{time.time() - a:.1f} s', [len(x) for x in e.nace], len(e.nk))
    e.empieza(MO.lee_base('esquis', (112, 138, 176)))
    tira = []
    for t in [float(x) for x in sys.argv[1].split(',')]:
        a = time.time()
        im = letras.pon(MO.acaba(MO.reduce2(e.lienzo(t)), **e.fuerza(t)), t)
        im = np.clip(im, 0, 255)[..., ::-1].astype(np.uint8)
        cv2.imwrite(f'{VER}/esquis_{t:05.2f}.jpg', im, [1, 92])
        tira.append(cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
        print(t, f'{time.time() - a:.1f} s', flush=True)
    tira += [tira[0] * 0] * (-len(tira) % 2)
    cv2.imwrite(f'{VER}/esquis_tira.jpg', np.vstack([np.hstack(tira[i:i + 2]) for i in range(0, len(tira), 2)]), [1, 90])
