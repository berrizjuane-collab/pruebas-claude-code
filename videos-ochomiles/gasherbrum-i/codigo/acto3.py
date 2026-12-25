"""acto3.py — 1982 en una hoja en blanco, la noche que sale de las huellas, los dos lados de 2012 y la montaña que estuvo siempre."""
import numpy as np

import bajada as BJ
import musica as MU
from acto2 import Dias, gente
from motor import _Memo
from motor import *

QUEMA = MU.DIAS[3]
PAPEL, SOMBRA = c_(234, 229, 217), c_(146, 162, 194)


# ------------------------------------------------------------------ 6 · 1982: el tercer sol quema el cuadro y deja una hoja en blanco
class Traza:
    """lo que dejan los esquís: dos surcos y la nieve que salta. Se dibuja según baja, y se queda"""

    def __init__(self):
        n = 620
        self.t = np.linspace(BJ.V[0], BJ.T1, n)
        x, y, s, f = BJ.donde(self.t)
        self.p, self.e = np.c_[x, y], s / 1.80
        d = np.gradient(self.p, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
        self.d, self.n = d, np.c_[-d[:, 1], d[:, 0]]
        self.v = np.gradient(self.p, axis=0) / np.gradient(self.t)[:, None]                 # px por segundo
        r = np.random.default_rng(1982)
        self.i = 0
        P, w, c, t0, se = [], [], [], [], []
        for k in range(2, n - 6, 2):
            e = self.e[k]
            for sg in (-1, 1):
                o = self.n[k] * sg * .115 * e
                q = np.stack([self.p[j] + o + r.normal(0, .012 * e, 2) for j in (k - 2, k + 1, k + 4)])
                P.append(q); w.append(max(.085 * e * r.uniform(.8, 1.3), .9)); c.append(SOMBRA * r.uniform(.86, 1.10)); t0.append(self.t[k + 2]); se.append(.35)
                if e > 28 and r.random() < .75:                                              # el labio del surco, con tiza
                    P.append(q + self.n[k] * .060 * e); w.append(max(.045 * e, .8)); c.append((255, 253, 247)); t0.append(self.t[k + 2]); se.append(.7)
        # en cada giro la nieve se amontona por fuera
        for j, v in enumerate(BJ.V[1:-1], 1):
            k0 = int(np.searchsorted(self.t, v))
            la = np.sign(BJ.P[j, 0] - BJ.P[j - 1, 0])
            for _ in range(46):
                k = int(np.clip(k0 + r.normal(4, 9), 3, n - 4))
                e = self.e[k]
                a = self.p[k] + np.array([la * r.uniform(.05, .75), r.uniform(-.02, .28)]) * e
                di = np.array([la * r.uniform(.10, .34), r.uniform(.02, .16)]) * e
                P.append(np.stack([a - di, a, a + di * .9])); w.append(max(r.uniform(.02, .085) * e, .8))
                c.append(SOMBRA * r.uniform(.95, 1.28) if r.random() < .6 else (255, 253, 246)); t0.append(self.t[k] + .05 + .10 * r.random()); se.append(.85)
        o = np.argsort(t0, kind='stable')
        self.P, self.w, self.c, self.t0, self.se = np.array(P)[o], np.array(w)[o], np.clip(np.array(c), 0, 255)[o], np.array(t0)[o], np.array(se)[o]
        # lo que salta: sale hacia fuera de la curva y cae
        m = 900
        self.sk = np.sort(r.integers(4, n - 4, m))
        self.sr = r.random((m, 5))

    def deja(self, C, t):
        j = int(np.searchsorted(self.t0, t, 'right'))
        if j > self.i:
            q = np.s_[self.i:j]
            vivos(C, self.P[q], self.w[q], self.w[q] * .8, self.c[q], self.se[q], 21 + self.i)
            self.i = j

    def salta(self, D, t, luz=1.0):
        k, r = self.sk, self.sr
        d = t - self.t[k]
        fa = np.abs(((BJ.donde(self.t[k])[3] * 2) % 1) - .5) * 2                              # 1 en el giro, 0 en mitad de la diagonal
        v = (d > 0) & (d < .30 + .34 * r[:, 0]) & (r[:, 1] < .30 + .70 * fa ** 2)
        if not v.any():
            return
        k, r, d = k[v], r[v], d[v]
        e = self.e[k][:, None]
        la = -np.sign(self.v[k, 0] + 1e-6)[:, None]
        dir_ = np.c_[la[:, 0] * -(.7 + 1.5 * r[:, 2]), -(.35 + 1.25 * r[:, 3])]                # hacia delante y arriba
        p = self.p[k] + np.c_[(r[:, 4] - .5) * .3, 0 * d] * e + (dir_ * d[:, None] * 1.9 + np.c_[0 * d, 3.6 * d * d]) * e
        vel = (dir_ * 1.9 + np.c_[0 * d, 7.2 * d]) * e
        u = vel / np.maximum(np.linalg.norm(vel, axis=1, keepdims=True), 1e-6)
        L = (.035 + .10 * r[:, 2:3]) * e
        w = (.018 + .055 * r[:, 3]) * e[:, 0] * (1 - .6 * d / .64)
        co = np.where((r[:, 4] < .55)[:, None], SOMBRA * (1.0 + .25 * r[:, 2:3]), c_(255, 253, 247))
        vivos(D, np.stack([p - u * L, p, p + u * L * .6], 1), np.maximum(w, .8), np.maximum(w * .5, .6), np.clip(co * luz, 0, 255), .8, 33)


class Hoja:
    a, b = 47.02, 56.08
    ELLA = 47.62, 49.62
    NOCHE = 54.36

    @staticmethod
    def papel():
        return en_disco('hoja_papel', lambda: pon(Dias.lleno(2), HAZ['hoja_f']))

    @staticmethod
    def noche():
        """ya no queda nada de la hoja: la ladera a oscuras, sin nadie"""
        def hace():
            C = Hoja.papel() * .10 + c_(8, 10, 17)
            return pon(C, HAZ['cinco_f'])
        return en_disco('noche', hace)

    def __init__(self):
        self.dias, self.ve = Dias(), None
        h = self.h = HAZ['hoja_f']
        x, y = (centro(h) / E).T
        z, z2 = ruido(len(x), 71), ruido(len(x), 72)
        dx, dy = x - XC, y - YC
        d, an = np.hypot(dx, dy), np.arctan2(dy, dx)
        r = np.random.default_rng(7)
        ra = np.interp((an + np.pi) / (2 * np.pi) * 72, np.arange(73), np.r_[(q := r.random(72)), q[:1]])     # unos rayos llegan antes que otros
        self.t1 = QUEMA + .03 + .46 * (d / 1200) ** .80 * (.62 + .85 * ra) + .035 * h['fase'] + .05 * z
        self.dt = (.10 + .09 * z2).astype(F32)
        u = np.c_[dx, dy] / np.maximum(d, 1)[:, None]
        L = np.minimum(70 + 150 * z2, d * .55 + 14)[:, None]
        ce = np.c_[XC + u[:, 0] * d * .62, YC + u[:, 1] * d * .62]
        tt = np.linspace(-.5, .5, HC.K, dtype=F32)
        self.Q0 = ((ce[:, None] + u[:, None] * (L * tt[None])[..., None]) * E).astype(F32)
        self.c0 = np.clip(c_(255, 226, 176) + (z[:, None] - .5) * c_(0, 40, 70), 0, 255).astype(F32)
        self.w0 = (h['w0'] * .42 + 1.2 * E).astype(F32)
        # ella: primero el cuerpo, a manchas; la cara, al final; los ojos, lo último
        g = HAZ['hoja_g']
        p = plano(g, 'hoja', 'pl')
        gx, gy = (centro(g) / E).T
        zz = ruido(len(gx), 73)
        a, b = self.ELLA
        al = np.clip((1080 - gy) / 860, 0, 1)
        fa = g['fase'].astype(float)
        ojo = np.exp(-((gx - 1452) / 62) ** 2 - ((gy - 474) / 22) ** 2)
        k = np.where(fa <= 2, .40 * al + .05 * fa, .26 + .30 * al + .060 * (fa - 3) + .10 * (p == 2) + .20 * ojo)       # las masas de abajo arriba, la cara incluida; luego, el detalle
        k = k + .07 * zz
        ll = a + (b - a - .1) * np.clip(k / 1.14, 0, 1)
        # las puntas del pelo van aparte: se mecen
        R, _, Bl = g['c0'].T
        l = lum(g['c0'])
        suelto = (fa >= 3) & (l < 118) & (R - Bl > 14) & (R - Bl < 75) & (((gx > 1588) & (gx < 1742) & (gy > 505) & (gy < 708)) | ((gx > 1385) & (gx < 1442) & (gy > 505) & (gy < 700)))
        i = np.nonzero(suelto)[0]
        self.pelo, self.pt = toma(g, i), ll[i]
        px, py = gx[i], gy[i]
        self.pa = (np.clip((py - 505) / 190, 0, 1) ** 1.6 * (5.0 + 9.0 * np.clip((px - 1672) / 56, 0, 1))).astype(F32)
        self.pf = (px / 38 + py / 95 + 1.2 * ruido(len(i), 77)).astype(F32)
        i = np.nonzero(~suelto)[0]
        self.ella = Pintando(toma(g, i), llega=ll[i], mano=(.035, .11), U=U)
        self.vi = np.random.default_rng(78)
        n = 300
        self.vi = dict(x=self.vi.uniform(0, 2300, n), y=self.vi.uniform(20, 1075, n), v=self.vi.uniform(330, 1050, n), l=self.vi.uniform(14, 80, n), w=self.vi.uniform(2, 9, n), k=self.vi.random(n))
        self.C, self.M = None, np.zeros((H * SS, W * SS), F32)
        self.Me = np.zeros((H * SS, W * SS), F32)
        self.tr = Traza()
        self.dib = _Memo(self._dibujo)
        # atardece: el sol se va por la izquierda y las sombras de los surcos se alargan hacia la derecha hasta ser la noche
        B = self.B = HAZ['cinco_f']
        cb = centro(B) / E
        z, z2 = ruido(len(cb), 74), ruido(len(cb), 75)
        so, t0, d, j = self._sombra(cb + np.c_[0 * z, 26 * (z - .5)])
        self.n1 = t0 + self.TARDA * np.clip(d / self.LARGA, 0, 1.1) ** self.G + .27 + .10 * z + .026 * B['fase']
        self.nd = .13 + .10 * z2
        ce = cb - self.DE * np.minimum(.6 * d, 46 + 50 * z2)[:, None]
        self.nQ = ((ce[:, None] + self.DE * ((40 + 90 * z2)[:, None] * tt[None])[..., None]) * E).astype(F32)
        self.nw, self.nz = (B['w0'] * .55 + 1.0 * E).astype(F32), z
        m = np.stack(np.meshgrid(np.arange(8, 1920, 16), np.arange(8, 1088, 16)), -1).reshape(-1, 2).astype(float)
        _, t0, d, _ = self._sombra(m)
        q = (t0 + self.TARDA * np.clip(d / self.LARGA, 0, 1.1) ** self.G).astype(F32).reshape(-1, 120)
        self.fr = cv2.resize(blur(q, .8), (W * SS, H * SS), interpolation=cv2.INTER_LINEAR)
        # cada sombra, una pincelada larga que nace en su surco (o entra por el borde izquierdo)
        T, r = self.tr, np.random.default_rng(76)
        k = np.nonzero(T.p[:, 1] < 1085)[0][2::2]
        k = np.r_[k, k]
        o = T.p[k] + T.n[k] * (np.where(np.arange(len(k)) < len(k) // 2, -1, 1) * .115 * T.e[k])[:, None]
        ye = np.arange(-560, 1080, 9.0)
        self.so = np.r_[o, np.c_[0 * ye - 24, ye + r.normal(0, 3, len(ye))]]
        n = len(self.so)
        self.st = np.r_[self._nace(k), np.full(len(ye), self.NOCHE + .10)] + r.uniform(0, .10, n)
        self.sw = np.r_[np.maximum(.075 * T.e[k], 3.2) * r.uniform(.7, 1.6, len(k)), r.uniform(7, 17, len(ye))]
        self.sv = r.uniform(.86, 1.14, n)
        self.sc = r.uniform(.84, 1.12, n)

    LARGA, TARDA, G = 1500.0, .98, .60

    def _pelo(self, D, t):
        v = np.nonzero(t > self.pt)[0]
        if len(v):
            k = float(ss(t, 48.6, 49.8))
            a = self.pa[v] * k * E
            dx = a * (.35 + np.sin(2.3 * t + self.pf[v]) + .45 * np.sin(5.1 * t + 1.7 * self.pf[v]))
            dy = -.22 * a * np.sin(2.3 * t + self.pf[v] + .8)
            lote(D, self.pelo, v, (self.pelo['Q'][v] + np.stack([dx, dy], -1)[:, None]).astype(F32), self.pelo['c0'][v], self.pelo['w0'][v], None, np.clip((t - self.pt[v]) / .07, .05, 1).astype(F32))

    def _viento(self, D, t):
        """polvo de nieve que corre sobre el papel, por detrás de ella"""
        q = self.vi
        k = float(ss(t, 48.1, 49.2) * (1 - ss(t, 54.1, 54.7)))
        if k <= 0:
            return
        x = (q['x'] + q['v'] * (t - 47)) % 2300 - 190
        y = q['y'] - .05 * x + 7 * np.sin(x / 90 + 6 * q['k'])
        if not hasattr(self, 'libre'):
            self.libre = cv2.dilate((MAPA['hoja']['pl'] > 0).astype(np.uint8), np.ones((17, 17), np.uint8)) == 0
        d = lambda x_: self.libre[np.clip(y.astype(int), 0, 1079), np.clip(x_.astype(int), 0, 1919)]
        r = .55 + .45 * np.sin(1.9 * t + x / 420)                                              # a rachas
        v = (q['k'] < .25 + .75 * r) & d(x) & d(x + q['l']) & d(x + .5 * q['l']) & d(x - .5 * q['l']) & d(x - q['l']) & (y > 0) & (y < 1080)
        L = q['l'][v]
        p = np.c_[x, y][v]
        o = debajo(D, p)
        cla = (q['k'][v] * 977 % 1 < .5)[:, None]
        co = o + (np.where(cla, c_(252, 250, 244), c_(176, 188, 214)) - o) * (np.where(cla, .90, .50) * k)
        vivos(D, np.stack([p - np.c_[L, -.06 * L], p, p + np.c_[L, -.09 * L]], 1), q['w'][v] * k, q['w'][v] * .3 * k, co, .93, 79)

    def _nace(self, k):
        """cuándo empieza a alargarse la sombra del punto k de la traza: a la vez en todas, si ya existe"""
        return np.maximum(self.NOCHE + .02 + .10 * np.asarray(k) / len(self.tr.t), self.tr.t[k] + .10)

    DE = c_(.945, .327)                                                                       # hacia dónde caen las sombras

    def _sombra(self, p):
        """de qué surco (o de qué punto del borde izquierdo) es la sombra que llega a p → origen, cuándo nace, distancia, índice"""
        T = self.tr
        o = np.nonzero(T.p[:, 1] < 1090)[0][::3]
        u, v = self.DE, c_(-self.DE[1], self.DE[0])
        a, b = p @ u, p @ v
        ta, tb = T.p[o] @ u, T.p[o] @ v
        mejor, ij = np.full(len(p), 1e9), np.full(len(p), -1)
        for k in range(0, len(p), 4000):
            q = np.s_[k:k + 4000]
            da, db = a[q, None] - ta[None], np.abs(b[q, None] - tb[None])
            c = np.where(da > 0, da, 1e9) + 9 * np.maximum(db - 5, 0)
            i = c.argmin(1)
            mejor[q], ij[q] = c[np.arange(len(i)), i], o[i]
        bo = p[:, 0] / u[0] * .80 + 60                                                             # desde el borde: la sombra de lo que hay fuera
        de = mejor < bo
        so = np.where(de[:, None], T.p[ij], np.c_[0 * a - 20, p[:, 1] - (p[:, 0] + 20) * u[1] / u[0]])
        t0 = np.where(de, self._nace(ij), self.NOCHE + .12)
        return so, t0, np.minimum(np.where(de, a - so @ u, bo), 1900), np.where(de, ij, -1)

    def _dibujo(self, i):
        h = dict(np.load(os.path.join(CAC, f'saudan_{i:03d}.npz')))
        for k in ('Q', 'w0', 'w1'):
            h[k] = h[k] * F32(E)
        return h

    def quema(self, t):
        D = self.dias.en(min(t, 47.19))[0]
        M = np.zeros((H * SS, W * SS), F32)
        i = np.nonzero(t > self.t1 - self.dt)[0]
        if len(i):
            k = np.clip((t - self.t1[i] + self.dt[i]) / self.dt[i], 0, 1).astype(F32)
            k = k * k * (3 - 2 * k)
            lote(D, self.h, i, *desde(self.h, i, self.Q0[i], self.c0[i], self.w0[i], k), M)
        return D, M

    def en(self, t):
        a = (DIENTE, SS, U)
        if t < 48.05:
            D, M = self.quema(t)
            m = np.clip(baja(M), 0, 1)
            pi = [('dos3', 1 - m), ('hoja', m)]
            if t > self.ELLA[0]:
                R = Pintando(self.ella.h, llega=self.ella.a, mano=(.035, .11), U=U)
                R.deja(D, t, *a), R.medias(D, t, *a)
                self._pelo(D, t)
            # el fogonazo: el sol, justo detrás de la cima
            fo = float(ss(t, QUEMA - .10, QUEMA + .10) * (1 - ss(t, QUEMA + .16, QUEMA + .75)))

            def luz(f):
                if fo <= 0:
                    return f
                return f + (c_(255, 244, 218) - f) * (fo * self.sol)[..., None]
            return D, pi, dict(antes=luz, monte=.04)
        if self.C is None:
            self.C = self.papel().copy()
        self.ella.deja(self.C, t, *a)
        self.tr.deja(self.C, t)
        D = self.C.copy()
        self._viento(D, t)
        self.ella.medias(D, t, *a)
        self._pelo(D, t)
        pi, os_ = 'hoja', 1.0
        if t > self.NOCHE:
            v = np.nonzero(t > self.st)[0]
            l = self.LARGA * np.clip((t - self.st[v]) * self.sv[v] / self.TARDA, 0, 1.15) ** (1 / self.G)
            if len(v):
                P = self.so[v][:, None] + self.DE * (l[:, None] * np.array([0, .33, .66, 1.0]))[..., None]
                co = SOMBRA + (c_(26, 32, 50) - SOMBRA) * float(ss(t, 54.50, 55.10))
                w = self.sw[v] * np.clip(.35 + l / 260, 0, 1.25)
                vivos(D, P, w, w * .75, co * self.sc[v][:, None], .55, 81)
            # debajo de los trazos, el papel se va quedando sin luz
            k = np.clip((t - .24 - self.fr) / .16, 0, 1)[..., None]
            D += (D * .10 + c_(8, 10, 17) - D) * k
            B = self.B
            M = np.zeros((H * SS, W * SS), F32)
            i = np.nonzero(t > self.n1 - self.nd)[0]
            if len(i):
                s = np.clip((t - self.n1[i] + self.nd[i]) / self.nd[i], 0, 1).astype(F32)
                s = s * s * (3 - 2 * s)
                kk = ss(s, 0, .6).astype(F32)[:, None]
                Q = self.nQ[i] * (1 - s[:, None, None]) + B['Q'][i] * s[:, None, None]
                c0 = (SOMBRA * .8 + (c_(34, 42, 64) - SOMBRA * .8) * float(ss(t, 54.5, 54.95))) * (.8 + .4 * self.nz[i])[:, None]
                lote(D, B, i, Q.astype(F32), (c0 * (1 - kk) + B['c0'][i] * kk).astype(F32), (self.nw[i] * (1 - s) + B['w0'][i] * s).astype(F32), M)
            m = np.clip(baja(M), 0, 1)
            pi = [('hoja', 1 - m), ('cinco1', m)]
            os_ = 1 - .55 * float(ss(t, 54.55, 55.05))
        if t >= BJ.T0:
            self.tr.salta(D, t, 1 - 1.3 * (1 - os_))
        q = BJ.cuadros()
        if q[0] <= t + 1e-6 and t < q[-1] + 1 / BJ.CPS:
            i = int(np.clip(np.floor((t - q[0]) * BJ.CPS + 1e-3), 0, len(q) - 1))
            h = self.dib[i]
            x, y, s, _ = (float(v) for v in BJ.donde(q[i]))
            # su sombra en la nieve, con los mismos trazos
            R = h['Q'] / F32(E) - c_(x, y)
            R = np.stack([R[..., 0] - .62 * R[..., 1], .16 * R[..., 1] + .03 * R[..., 0]], -1)
            v = np.nonzero(h['w0'] > np.quantile(h['w0'], .35))[0]
            pon(D, h, ((R + c_(x, y)) * F32(E)).astype(F32), v, c0=np.broadcast_to(SOMBRA * F32(.94 * os_), (len(v), 3)).copy(), c1=np.broadcast_to(SOMBRA * F32(.94 * os_), (len(v), 3)).copy())
            pon(D, h, c0=h['c0'] * F32(os_), c1=h['c1'] * F32(os_)) if os_ < 1 else pon(D, h)
        if t > MU.RAFAGAS[0] - .42:                                                             # la primera ráfaga de 2012 entra en la noche recién caída
            if self.ve is None:
                self.ve = Ventisca()
            self.ve.cortina(D, t)
            self.ve.deja(D, t, [])
        return D, pi, dict(monte=.04)

    @property
    def sol(self):
        if not hasattr(self, '_sol'):
            x, y = np.meshgrid((np.arange(W, dtype=F32) + .5) / E, (np.arange(H, dtype=F32) + .5) / E)
            self._sol = np.exp(-(np.hypot(x - XC, y - YC) / 210) ** 1.1).astype(F32)
        return self._sol


# ------------------------------------------------------------------ 7 · 9 de marzo de 2012: dos lados
RUMBO = c_(np.cos(np.radians(-14)), np.sin(np.radians(-14)))                                # el viento, de izquierda a derecha y cuesta arriba
TRAVES = c_(-RUMBO[1], RUMBO[0])
SITIOS = [dict(b=(1500, 1328), s=(596, 424, 254)), dict(b=(1700, 1530), s=(742, 568, 398)), dict(b=(1850, 1682), s=(868, 700, 528))]
FAROS = [dict(b=((1537, 463), (1382, 379)), s=((684, 227), (512, 310), (339, 287))), dict(b=((1740, 551), (1579, 495)), s=((835, 187), (651, 237), (489, 317))),
         dict(b=((1888, 579), (1737, 554)), s=((950, 136), (787, 209), (615, 251)))]                       # la luz de la frente de cada uno, medida en los renders


def racha(t):
    """0..1, cuánto sopla: sube de golpe y se va despacio, como en la música"""
    t = np.asarray(t, float)
    o = np.zeros_like(t)
    for g, f in zip(MU.RAFAGAS, (.8, .8, .95, .85, 1.0)):
        o = np.maximum(o, f * np.where(t < g, np.exp(-((t - g) / .30) ** 2), np.exp(-np.maximum(t - g, 0) / .85)))
    return o


class Ventisca:
    CALMA = 68.2

    def __init__(self):
        r = np.random.default_rng(2012)
        n = 1500
        self.ce = r.uniform(.12, 1.0, n) ** 1.5                                                # lo cerca que pasa
        self.la, self.x0 = r.uniform(-90, 1590, n), r.uniform(0, 2700, n)
        self.v = 620 + 1900 * self.ce + r.uniform(-120, 120, n)
        self.l, self.w = 30 + 230 * self.ce * r.uniform(.5, 1.2, n), 1.3 + 7.0 * self.ce ** 1.8 * r.uniform(.6, 1.2, n)
        self.ra, self.c, self.fa = r.random(n), r.uniform(.50, 1.14, n), r.uniform(0, 6.28, n)
        self.se = r.uniform(.72, 1.0, n)
        g = np.linspace(54, 72, 1801)
        q = .42 + .85 * racha(g)
        q = q * (1 - .72 * ss(g, 67.4, 69.2))
        self.g, self.s = g, np.cumsum(q) * (g[1] - g[0])
        # la cortina: lo que tapa mientras cambia
        m = 1150
        self.cu = dict(la=r.uniform(-110, 1600, m), at=r.beta(1.5, 3.2, m) * 1150, l=r.uniform(90, 360, m), w=r.uniform(3, 21, m) ** 1.0, c=r.uniform(.55, 1.05, m), g=r.random(m))

    def frente(self, t, g):
        """por dónde va la ráfaga g, medido a lo largo del viento"""
        return -420 + 3300 * float(np.clip((t - g + .40) / .95, -1, 2)) ** 1.0

    def deja(self, D, t, luces, fuerza=1.0):
        """luces: [(x, y, radio, cuánta)]: cerca de ellas la nieve se ve cálida"""
        s = np.interp(t, self.g, self.s)
        f = .30 + .70 * float(racha(t))
        f = f * (1 - .55 * float(ss(t, 67.6, 69.4))) * fuerza
        w = self.w * np.clip((f - self.ra) * 5, 0, 1)
        q = np.nonzero(w > .5)[0]
        a = (self.x0[q] + self.v[q] * s) % 2700 - 380
        p = a[:, None] * RUMBO + (self.la[q] + 9 * np.sin(a / 160 + self.fa[q]))[:, None] * TRAVES
        d = RUMBO + TRAVES * (.10 * np.cos(a / 160 + self.fa[q]))[:, None]
        L = self.l[q][:, None] * (.55 + .6 * float(racha(t)))
        co = c_(120, 136, 168) * (self.c[q] * (.62 + .5 * self.ce[q]))[:, None]
        for x, y, r_, k in luces:
            u = np.exp(-(((p[:, 0] - x) ** 2 + ((p[:, 1] - y) * 1.15) ** 2) / r_ ** 2))[:, None] * k
            co = co + (c_(255, 226, 178) - co) * np.clip(u, 0, 1) * .85
        co = np.clip(co, 0, 255)
        for u, sem in ((-.42, 61), (.58, 62)):                                                 # del centro hacia las dos puntas, y la pintura se acaba
            vivos(D, np.stack([p, p + d * L * u * .5, p + d * L * u], 1), w[q], w[q] * .25, co, self.se[q], sem)

    def cortina(self, D, t):
        for g in MU.RAFAGAS:
            if g - .42 < t < g + .75:
                q = self.cu
                a = self.frente(t, g) - q['at'] + 60
                p = a[:, None] * RUMBO + q['la'][:, None] * TRAVES
                L = q['l'][:, None]
                e = np.clip(1 - q['at'] / 1150, .15, 1)
                co = c_(112, 128, 162) * (q['c'] * (.55 + .55 * e))[:, None]
                vivos(D, np.stack([p - RUMBO * L, p, p + RUMBO * L * .5], 1), q['w'] * e, q['w'] * e * .5, co, .80, 62 + int(g * 10))


class DosLados:
    a, b = 56.08, 70.06

    def __init__(self):
        self.C = Hoja.noche().copy()
        self.v = Ventisca()
        F = self.F = HAZ['cinco_f']
        cf = centro(F) / E
        self.pasos, self.gs = [], {}
        for k, g in enumerate(MU.RAFAGAS[1:], 1):
            L, ll = [], []
            if k > 1:                                                                         # lo de antes se apaga
                ant = self._luz(k - 1)
                i = np.nonzero(dentro(F, ant, E) > .02)[0]
                L.append(toma(F, i)); ll.append(self._pasa(cf[i], g) + .012 * F['fase'][i] - .02)
            if k < 4:
                G = HAZ[f'cinco{k}_g']
                c = centro(G) / E
                i = np.nonzero(c[:, 0] > 960)[0] if k == 1 else np.arange(len(c))
                L.append(toma(G, i)); ll.append(self._pasa(c[i], g) + .07 + .030 * G['fase'][i] + .05 * ruido(len(i), 90 + k))
            self.pasos.append(Pintando(junta(*L), llega=np.concatenate(ll), mano=(.03, .08), U=U))
        self.xx, self.yy = np.meshgrid((np.arange(W, dtype=F32) + .5) / E, (np.arange(H, dtype=F32) + .5) / E)
        self.lon = self.xx * RUMBO[0] + self.yy * RUMBO[1]
        # la nieve que al final lo tapa todo es ya la madera sin luz
        o = self.o = HAZ['oscuro']
        co = centro(o) / E
        z, z2 = ruido(len(co), 95), ruido(len(co), 96)
        self.ot = 68.62 + 1.02 * np.clip(.55 * z + .45 * (1 - co[:, 1] / 1080), 0, 1) ** .9 + .030 * o['fase'] + .05 * z2
        self.od = .34 + .22 * z2
        self.oz = z

    @staticmethod
    def _luz(k):
        """dónde llega la luz de los dos grupos en el momento k (px de 1920)"""
        from escenas import GRUPOS
        y, x = np.mgrid[0:1080, 0:1920].astype(F32)
        m = np.zeros((1080, 1920), F32)
        for (cx, cy), r in zip(GRUPOS[k - 1], (.25, .20)):
            m = np.maximum(m, np.exp(-(np.hypot(x - cx, y - cy) / (r * 1440)) ** 2.6))
        return m

    def _pasa(self, c, g):
        """cuándo pasa el frente de la ráfaga g por cada punto"""
        return g - .40 + .95 * (c @ RUMBO + 420) / 3300

    def _gente(self, n, lado):
        """los del momento n en ese lado, a contraluz: → (haz, por dónde se empieza a pintar 0..1)"""
        if (n, lado) not in self.gs:
            h = gente(f'cinco{n}')
            c = centro(h) / E
            i = np.nonzero((c[:, 0] > 960 + 200 * (n == 3)) == (lado == 'b'))[0]
            h, c = toma(h, i), c[i]
            xs = np.array(SITIOS[n - 1][lado], float)
            j = np.abs(c[:, 0, None] - xs[None]).argmin(1)
            fo = np.array(FAROS[n - 1][lado], float)
            d = np.hypot(c[:, 0] - fo[j, 0], c[:, 1] - fo[j, 1]) / 300
            col = (c_(12, 15, 26) + .15 * h['c0']).astype(F32)
            h['c0'], h['c1'] = col, col
            self.gs[n, lado] = h, j * .22 + .55 * d
        return self.gs[n, lado]

    def _sombras(self, D, t, lado, t0, n, g):
        h, k = self._gente(n, lado)
        c = centro(h) / E
        if n == 3:                                                                            # la última ráfaga los deja otra vez a contraluz
            v = t > self._pasa(c, MU.RAFAGAS[4]) + .05
            p = None
        else:
            q = (t - t0 - k) / .10
            v = (q > 0) & (t < self._pasa(c, g))
            p = np.clip(q, .05, 1)
        i = np.nonzero(v)[0]
        if len(i):
            lote(D, h, i, h['Q'][i], h['c0'][i], h['w0'][i], None, None if p is None else p[i])

    def _haz(self, D, t, x, y, j, lado, q):
        """lo que alumbra delante: el aire lleno de nieve, y el suelo por donde va a pisar"""
        z = np.random.default_rng(int(t * 10) * 31 + j)
        n = 9
        an = np.radians((36 if lado == 'b' else 9) + 4 * np.sin(1.7 * t + 2 * j) + np.linspace(-10, 10, n) + z.uniform(-1.5, 1.5, n))
        d = np.c_[np.cos(an), np.sin(an)]
        l0, l1 = z.uniform(6, 60, n)[:, None], (z.uniform(170, 290, n) * (.5 + .5 * q))[:, None]
        P = np.stack([c_(x, y) + d * (l0 + (l1 - l0) * u) for u in (0, .5, 1)], 1)
        vivos(D, P, 4.5, 17, c_(52, 60, 84) + c_(74, 62, 40) * (z.uniform(.5, 1.0, n) * q)[:, None], .98, 300 + j, c1=c_(54, 64, 90))
        n = 34
        xs = x + 26 + z.gamma(2.6, 38, n)
        ys = S(np.clip(xs, 0, 1919)) + 4 + z.gamma(1.6, 12, n)
        an = np.arctan2(S(np.clip(xs + 14, 0, 1919)) - S(np.clip(xs - 14, 0, 1919)), 28)
        e = np.exp(-((xs - x - 105) / 84) ** 2) * np.exp(-((ys - S(np.clip(xs, 0, 1919))) / 46) ** 2)
        dd = np.c_[np.cos(an), np.sin(an)] * (14 + 26 * z.random(n))[:, None]
        p = np.c_[xs, ys]
        v = e * q > .12
        vivos(D, np.stack([p - dd, p, p + dd], 1)[v], (2.2 + 3.4 * e)[v], 1.2, (c_(40, 50, 78) + c_(66, 66, 66) * (e * q * z.uniform(.4, 1, n))[:, None])[v], .85, 340 + j)

    def _frontal(self, D, x, y, j, t, q):
        z = np.random.default_rng(int(t * 10) * 37 + j)
        n = 7
        an = z.uniform(0, 6.28, n)
        p = c_(x, y) + np.c_[np.cos(an), np.sin(an)] * z.uniform(4, 11, n)[:, None]
        vivos(D, np.stack([p - RUMBO * 5, p, p + RUMBO * 6], 1), 3.4 * q, 1.6 * q, c_(226, 188, 136) * z.uniform(.55, 1.0, n)[:, None], .8, 320 + j)
        vivos(D, np.array([[[x - 3, y], [x, y - .5], [x + 3.5, y + .5]]]), 9.5 * q, 8 * q, c_(255, 240, 210), .0, 5 + j)

    def _faros(self, t):
        """las luces de la frente: [(x, y, radio, fuerza, de qué lado)]"""
        G = MU.RAFAGAS
        L = []
        for lado in 'bs':
            n = 0 if t < (G[1] if lado == 'b' else G[2]) else 1 if t < G[3] else 2
            for j, (x, y) in enumerate(FAROS[n][lado]):
                k = float(ss(t, 56.64 + .22 * j, 56.76 + .22 * j))
                if lado == 's':
                    k *= 1 - float(ss(t, 67.85 + .40 * (2 - j), 68.25 + .40 * (2 - j)))
                else:
                    k *= 1 - float(ss(t, G[4] - .1, G[4] + .2))
                if k > 0:
                    L.append((x, y, 150.0, k, lado))
        return L

    def en(self, t):
        a = (DIENTE, SS, U)
        for p in self.pasos:
            p.deja(self.C, t, *a)
        D = self.C.copy()
        for p in self.pasos:
            if p.i < p.n and p.a[p.i] <= t:
                p.medias(D, t, *a)
        G = MU.RAFAGAS
        fa = self._faros(t)
        # quién se ve ya: hasta que la ráfaga los descubre, solo hay luces
        solas = [q for q in fa if (q[4] == 'b' and t < G[1]) or (q[4] == 's' and (t < G[2] or t > G[4]))]
        q = [k * (.86 + .14 * np.sin(23 * t + 5 * j) * np.sin(9 * t + j) - .20 * float(racha(t))) for j, (_, _, _, k, _) in enumerate(solas)]
        for j, (x, y, r, k, lado) in enumerate(solas):
            if q[j] > .02:
                self._haz(D, t, x, y, j, lado, q[j])
        for lado, t0, t1, n in (('b', 56.64, G[1] + .6, 1), ('s', 56.64, G[2] + .6, 1), ('s', G[4] - .4, 99, 3)):
            if t0 < t < t1:
                self._sombras(D, t, lado, t0, n, G[1] if lado == 'b' else G[2] if n == 1 else None)
        self.v.cortina(D, t)
        self.v.deja(D, t, [(x, y, r * 1.5, .55 * k) for x, y, r, k, _ in fa])
        for j, (x, y, r, k, lado) in enumerate(solas):
            if q[j] > .02:
                self._frontal(D, x, y, j, t, q[j])
        # la piel: la del momento que deja ver la última ráfaga
        k = int(np.clip(np.searchsorted(np.array(G) - .40, t, 'right') - 1, 0, 4))
        n0, n1 = f'cinco{min(max(k - 1, 1), 3)}', f'cinco{min(max(k, 1), 3)}'
        m = np.clip((self.v.frente(t, G[k]) - self.lon) / 260, 0, 1).astype(F32)
        pi = [(n0, 1 - m), (n1, m)]
        if t > 68.4:
            M = np.zeros((H * SS, W * SS), F32)
            self._nieva(D, t, M)
            mo = np.clip(baja(M), 0, 1)
            pi = [(n1, 1 - mo), ('oscuro', mo)]

            def luz(f):
                return f * (1 - mo)[..., None] + f * (c_(24, 15, 11) * .50 / c_(118, 80, 52)) * mo[..., None]
            return D, pi, dict(antes=luz, monte=.04 * (1 - float(ss(t, 68.6, 69.6))))
        return D, pi, dict(monte=.04)

    def _nieva(self, D, t, M):
        """los copos caen y, donde caen, ya es de noche"""
        o = self.o
        i = np.nonzero(t > self.ot - self.od)[0]
        if len(i) == 0:
            return
        s = np.clip((t - self.ot[i] + self.od[i]) / self.od[i], 0, 1).astype(F32)
        z = self.oz[i]
        Q1 = o['Q'][i]
        ce = Q1.mean(1)
        cae_ = 1 - s
        of = np.stack([-(26 + 40 * z) * cae_ + 9 * np.sin(5 * s + 6.28 * z), -(70 + 120 * z) * cae_], -1).astype(F32) * E
        k = ss(s, .72, 1.0).astype(F32)
        copo = ((Q1 - ce[:, None]) * F32(.10) + np.linspace(-1.6, 1.6, HC.K, dtype=F32)[None, :, None] * c_(.8, .5) * F32(E))
        Q = ce[:, None] + of[:, None] + copo * (1 - k[:, None, None]) + (Q1 - ce[:, None]) * k[:, None, None]
        w = np.minimum(o['w0'][i], (2.2 + 2.4 * z) * E) * (1 - k) + o['w0'][i] * k
        # la madera se pinta con luz pareja y se apaga después: el copo se aclara lo mismo que se va a apagar
        no = F32(4.2)
        co = c_(74, 74, 92) * no * (.7 + .5 * z)[:, None] * (1 - k[:, None]) + o['c0'][i] * k[:, None]
        v = (s > .02) & ((z * 7919 % 1) < np.where(k > 0, 1.0, .16))                        # en el aire se ven unos cuantos, no todos
        lote(D, o, i[v], Q[v].astype(F32), co[v].astype(F32), w[v].astype(F32), M)


# ------------------------------------------------------------------ 8 · nadie delante
from acto1 import NOGAL_T, OSCURIDAD, a_la_luz  # noqa: E402

APAGADA = OSCURIDAD * F32(.50) / NOGAL_T
RECUERDOS = [('celosia', ('celosia',)), ('k5', ('k5_f', 'k5_g')), ('hidden', ('hidden_f', 'hidden_g')), ('anciana', ('anciana',)), ('cargas', ('cargas_f', 'cargas_g')),
             ('dos1', ('dos1_f', 'dos1_g')), ('hoja', ('hoja_f', 'hoja_g')), ('cinco1', ('cinco_f', 'cinco1_g'))]


def arrepentimientos():
    """lo que queda en relieve de todos los que se pintaron encima: es lo que un restaurador ve con la luz de lado (px de 1920)"""
    f = os.path.join(CAC, 'arrepentimientos.npy')
    if not os.path.exists(f):
        z = np.zeros((1080, 1920), F32)
        for n, k in (('k5', .8), ('hidden', .8), ('anciana', 1.25), ('dos1', .8), ('hoja', 1.0), ('cinco1', .9)):
            im = cv2.imread(os.path.join(SAL, n + '.jpg'))[..., ::-1].astype(F32)
            l = lum(im)
            m = (MAPA[n]['persona'] > 0).astype(F32)
            if n == 'anciana':
                y, x = np.mgrid[0:1080, 0:1920]
                m = m * np.exp(-(np.hypot((x - 950) / 330, (y - 640) / 290)) ** 4)
            h = blur(l, 1.4) - blur(l, 16)
            h = np.clip(h / h[m > .5].std(), -2.2, 2.2)
            z += k * blur(h * m + .9 * (blur(m, 1.2) - blur(m, 9)) * (n != 'anciana'), .8)
        al_disco(f, z.astype(np.float16))
    return np.load(f).astype(F32)


class Vuelta:
    """la lámpara da la vuelta a la tabla: de rasante por la derecha, por arriba, hasta la izquierda, que es por donde sale el sol"""
    N = 21

    def __init__(self):
        f = os.path.join(CAC, 'luces_vuelta.npy')
        if not os.path.exists(f):
            import talla as TA
            m = 240
            z, ar = (np.pad(q, m, mode='edge') for q in (TA.bajorrelieve(1920, 1080)[1], arrepentimientos()))
            L = []
            for u in np.linspace(0, 1, self.N):
                L.append(np.clip(TA.rasante(z + ar * F32(1.15 * (1 - ss(u, .38, .92))), -8 + 166 * u, 10 + 10 * u)[m:-m, m:-m] * 120, 0, 255).astype(np.uint8))
            al_disco(f, np.stack(L))
        self.L = np.load(f, mmap_mode='r')

    def en(self, u):
        k = float(np.clip(u, 0, 1)) * (self.N - 1)
        i = min(int(k), self.N - 2)
        a = self.L[i].astype(F32)
        return red((a + (self.L[i + 1].astype(F32) - a) * F32(k - i)) / 120)


def bajo_S(h):
    """los trazos de h que quedan por debajo del contorno; los que lo cruzan se acaban en él"""
    Q, w = h['Q'] / F32(E), h['w0'] / F32(E)
    def en(s):
        q = np.clip(s, 0, 1) * (HC.K - 1)
        a = np.minimum(q.astype(int), HC.K - 2)
        b = (q - a)[..., None]
        i = np.arange(len(Q))[:, None]
        return Q[i, a] * (1 - b) + Q[i, a + 1] * b
    s = np.linspace(0, 1, 25)
    P = en(np.broadcast_to(s, (len(Q), 25)))
    d = P[..., 1] - S(P[..., 0]) > (.30 * w)[:, None]
    i = np.nonzero(d[:, 12])[0]
    L, R = np.cumprod(d[i][:, 12::-1], 1).sum(1) - 1, np.cumprod(d[i][:, 12:], 1).sum(1) - 1
    s0, s1 = s[12 - L], s[12 + R]
    Q = Q[i]
    g = toma(h, i)
    g['Q'] = (en(s0[:, None] + (s1 - s0)[:, None] * np.linspace(0, 1, HC.K)) * E).astype(F32)
    return toma(g, np.nonzero(s1 - s0 > .12)[0])


class Negro:
    a, b = 70.06, 89.95

    def __init__(self):
        self.osc = en_disco('oscuro', lambda: pon(nuevo(), HAZ['oscuro']))
        self.C = self.osc.copy()
        self.Mo = np.ones((H * SS, W * SS), F32)                                             # dónde se ve la madera
        self.v = Vuelta()
        self.k = -1
        x, y = np.meshgrid((np.arange(W, dtype=F32) + .5) / E, (np.arange(H, dtype=F32) + .5) / E)
        self.xx, self.yy = x, y
        # la lámpara: primero alumbra lo que tiene cerca
        self.cer = smooth(1.5, .15, np.hypot((x - 1920) / 1920, .6 * (y - 420) / 1080))
        self.dc = np.hypot(x - XC, y - YC)
        o = HAZ['oscuro']
        co = centro(o) / E
        self.fu = co[:, 1] - S(co[:, 0])                                                       # cuánto por debajo del contorno
        self.zo = ruido(len(co), 101)
        self.mad = bajo_S(o)
        cm = centro(self.mad) / E
        self.fm, self.zm = cm[:, 1] - S(cm[:, 0]), ruido(len(cm), 102)
        # la lámpara alumbra la montaña; el pie de la tabla se queda en sombra
        self.pie = smooth(815, 975, y + 34 * np.sin(x / 210) + 17 * np.sin(x / 83 + 1))
        self.al = None
        self.fin = None

    # -------------------------------------------------------------- los recuerdos
    def _recuerdo(self, k):
        n, hs = RECUERDOS[k]
        h = junta(*[HAZ[q] for q in hs])
        c = centro(h) / E
        fa = np.concatenate([HAZ[q]['fase'] + (2.5 * j) for j, q in enumerate(hs)])
        if n == 'cinco1':                                                                      # debajo hay papel blanco: los trazos del borde se repiten un poco más afuera
            i = np.nonzero(np.abs(c[:, 0] - 960) > 915)[0]
            g = toma(h, i)
            g['Q'] = g['Q'] + (np.sign(c[i, 0] - 960) * 15 * E)[:, None, None].astype(F32) * np.array([1, 0], F32)
            h, fa = junta(g, h), np.r_[fa[i], fa]
            c = centro(h) / E
        d = np.abs(c[:, 1] - S(c[:, 0]))
        z = ruido(len(d), 110 + k)
        t0 = MU.DESTELLOS[k]
        q, m = (.085, .175) if k < 7 else (.065, .095)                                         # el último va más deprisa: detrás viene el alba
        a = Pintando(h, llega=t0 - .05 + q * np.clip(d / 700, 0, 1.2) + (.008 if k < 7 else .005) * fa + .02 * z, mano=(.02, .035), U=U)
        b = Pintando(self.mad, llega=t0 + m + .12 * np.clip(self.fm / 760, 0, 1) + .008 * self.mad['fase'] + .02 * self.zm, mano=(.02, .035), U=U)
        return n, a, b

    def _pasa(self, k):
        """empieza el recuerdo k; el anterior queda dado del todo"""
        a = (DIENTE, SS, U)
        while self.k < k:
            if self.k >= 0:
                self.p1.deja(self.C, 999., *a, M=self.M1)
                if not self.hecho:                                                             # si ya asomaba la madera, su mapa ya está al día
                    self.Mo *= 1 - np.clip(self.M1, 0, 1)
                self.p2.deja(self.C, 999., *a, M=self.Mo)
                self.ant = self.n
            else:
                self.ant = 'oscuro'
            self.k += 1
            self.n, self.p1, self.p2 = self._recuerdo(self.k)
            self.M1 = np.zeros((H * SS, W * SS), F32)
            self.hecho = False

    def destellos(self, t):
        a = (DIENTE, SS, U)
        k = int(np.clip(np.searchsorted(np.array(MU.DESTELLOS) - .05, t, 'right') - 1, 0, 7))
        self._pasa(k)
        self.p1.deja(self.C, t, *a, M=self.M1)
        if self.p1.i >= self.p1.n and not self.hecho:                                        # ya está todo el cuadro: empieza a asomar la madera
            self.Mo *= 1 - np.clip(self.M1, 0, 1)
            self.hecho = True
        if self.hecho:
            self.p2.deja(self.C, t, *a, M=self.Mo)
        D, M1, Mo = self.C.copy(), self.M1.copy(), self.Mo.copy()
        self.p1.medias(D, t, *a, M=M1)
        if self.hecho:
            self.p2.medias(D, t, *a, M=Mo)
        else:
            Mo = Mo * (1 - np.clip(M1, 0, 1))
        mo, m1 = np.clip(baja(Mo), 0, 1), np.clip(baja(M1), 0, 1)
        if self.ant == 'oscuro':
            pi = [('oscuro', 1 - (1 - mo) * m1), (self.n, (1 - mo) * m1)]
        else:
            pi = [('oscuro', mo), (self.ant, (1 - mo) * (1 - m1)), (self.n, (1 - mo) * m1)]
        return D, pi, mo

    # -------------------------------------------------------------- la montaña
    def _alba(self):
        h = self.al = HAZ['alba']
        c = centro(h) / E
        z = ruido(len(c), 121)
        f = c[:, 1] - S(c[:, 0])
        d = np.hypot((c[:, 0] - XC) * .55, c[:, 1] - YC)
        q = h['Q'] / E
        so_ = (q[..., 1] - S(q[..., 0])).min(1)                                                 # un trazo que se sale del contorno es ya del cielo: no puede llegar vestido de madera
        dentro_ = (f > -2) & (so_ > -7)
        borde = (f > -2) & ~dentro_
        self.at = np.where(dentro_, MU.COLOR - .02 + 1.10 * np.clip(d / 830, 0, 1.1) ** .85 + .030 * h['fase'] + .09 * z, MU.DESTELLOS[8] - .05 + .30 * np.clip(-f / 620, 0, 1) + .016 * h['fase'] + .05 * z)
        self.at = np.where(borde, np.maximum(self.at, MU.COLOR + .16 + 1.10 * np.clip(d / 830, 0, 1.1) ** .85 + .03 * h['fase'] + .05 * z), self.at)
        self.ad = np.where(dentro_, .11 + .09 * np.clip(d / 160, 0, 1), .06).astype(F32)       # la cima, de un golpe; lo demás, más despacio
        self.acy, self.acx = c[:, 1], c[:, 0]
        l = lum(h['c0'])
        self.ac = np.clip(c_(150, 96, 56) * (.55 + .0062 * l)[:, None], 0, 255).astype(F32)     # el mismo trazo, todavía de madera
        self.adn = dentro_

    def amanece(self, t):
        if self.al is None:
            self._alba()
        h = self.al
        D, pi, mo = self.destellos(t)                                                          # el último recuerdo acaba de pintarse mientras llega el sol
        M = np.zeros((H * SS, W * SS), F32)
        i = np.nonzero(t > self.at - self.ad)[0]
        if len(i):
            k = np.clip((t - self.at[i] + self.ad[i]) / self.ad[i], 0, 1).astype(F32)
            kc = np.where(self.adn[i], ss(k, .15, 1), 1).astype(F32)[:, None]
            so = 1 - self._bajo_sol(self.acx[i], self.acy[i], t)[:, None] * c_(.52, .40, .16)          # mientras es madera no le toca la sombra del alba
            co = (self.ac[i] / so * (1 - kc) + h['c0'][i] * kc).astype(F32)
            lote(D, h, i, h['Q'][i], co, h['w0'][i], M, np.clip(k * 2.2, .05, 1).astype(F32))
        m = np.clip(baja(M), 0, 1)
        return D, [(n, p * (1 - m)) for n, p in pi] + [('alba', m)], mo * (1 - m), m

    @staticmethod
    def _bajo_sol(x, y, t):
        """0..1, cuánto le falta al sol para llegar ahí: baja por la pared"""
        al = float(ss(t, 81.0, 84.2))
        li = 250 + 900 * al
        return ss(y + 26 * np.sin(x / 97) + 14 * np.sin(x / 31), li - 150, li + 120).astype(F32) * F32(1 - al)

    @staticmethod
    def lleno():
        return en_disco('alba', lambda: pon(en_disco('oscuro', lambda: pon(nuevo(), HAZ['oscuro'])), HAZ['alba']))

    def _penacho(self, D, t):
        """nieve que el viento arranca de la cima y se lleva a la derecha"""
        if not hasattr(self, 'pe'):
            r = np.random.default_rng(8080)
            n = 620
            self.pe = dict(t=r.random(n), y=r.uniform(-1, 1, n), v=r.uniform(120, 320, n), w=r.uniform(3, 15, n), l=r.uniform(9, 30, n), c=r.uniform(.80, 1.06, n), x=r.gamma(1.4, 14, n), s=r.uniform(.90, 1.0, n))
        q = self.pe
        T_ = 1.9
        d = (t + q['t'] * 37.7) % T_
        x = XC + 2 + q['x'] + q['v'] * d
        y = S(np.clip(XC + q['x'], 0, 1919)) - 3 - (30 * d + 34 * q['y'] * d ** .8 + 7 * np.sin(5 * d + 8 * q['y']))
        e = np.exp(-1.35 * d) * ss(d, 0, .12) * float(ss(t, 81.9, 83.0)) * (1 - float(ss(t, 87.2, 88.8)))
        br = float(ss(t, 86.5, 88.2))
        L = q['l'] * (.7 + .8 * d)
        P = np.stack([np.c_[x - L * .6, y + L * .12], np.c_[x, y], np.c_[x + L * .6, y - L * .05]], 1)
        v = e > .06
        # lejos de la cima la nieve ya es casi del color del cielo
        ci = np.where(y[:, None] < 250, c_(128, 130, 128), c_(166, 152, 142)) * (1 - br) + c_(26, 17, 13) * br
        co = ((c_(250, 226, 196) + (c_(214, 128, 70) - c_(250, 226, 196)) * br) * q['c'][:, None] - ci) * np.clip(e * 1.9, 0, 1)[:, None] ** .8 + ci
        vivos(D, P[v], (q['w'] * (e + .16))[v], (q['w'] * (e * .6 + .05))[v], np.clip(co[v], 0, 255), q['s'][v], 88)

    # -------------------------------------------------------------- y se vuelve a ir
    FRENTE = [(86.30, 1.16), (86.85, .82), (87.55, .45), (88.26, .145), (88.97, .020), (89.22, .020), (89.25, -.2)]

    def _brasas(self):
        """cuándo se apaga cada trazo: primero lo azul, de abajo arriba y de arriba abajo; lo dorado aguanta; lo último, la cima"""
        h = HAZ['alba']
        c = centro(h) / E
        f, z = c[:, 1] - S(c[:, 0]), ruido(len(c), 131)
        l, rb = lum(h['c0']), h['c0'][:, 0] - h['c0'][:, 2]
        g = np.clip((rb + 4) / 66, 0, 1) * np.clip((l - 58) / 80, 0, 1)
        d = np.clip(np.hypot((c[:, 0] - XC) * .46, c[:, 1] - YC) / 760, 0, 1.05)
        q = np.where(f > -2, .56 * d + .44 * (1 - g) * np.clip(24 * d, 0, 1), .27 + .60 * np.clip(-f / 640, 0, 1) + .22 * (1 - g) + .05 * np.sin(c[:, 1] / 13 + 3 * np.sin(c[:, 0] / 170)))
        q = q + (z - .5) * .09 * np.clip(6 * d, .06, 1)
        ts = np.linspace(86.2, 89.4, 641)
        x, y = np.array([p[0] for p in self.FRENTE]), np.array([p[1] for p in self.FRENTE])
        fr = np.zeros_like(ts)
        for j in range(len(x) - 1):
            k = (ts >= x[j]) & (ts <= x[j + 1])
            fr[k] = y[j] + (y[j + 1] - y[j]) * frena((ts[k] - x[j]) / (x[j + 1] - x[j]), 2.0)          # cada nota empuja la sombra, y se frena
        fr[ts < x[0]], fr[ts > x[-1]] = y[0], y[-1]
        fr = np.minimum.accumulate(fr) - np.arange(len(ts)) * 1e-9
        self.fin = np.interp(q, fr[::-1], ts[::-1])
        self.fd = np.where(self.fin > 89.15, .03, .16 + .30 * g + .12 * z).astype(F32)                 # lo dorado tarda más en apagarse
        self.fg = g.astype(F32)
        self.fc = (c_(12, 8, 6) + .034 * h['c0']).astype(F32)                                          # apagada, sigue ahí

    def _cierra(self, t):
        if self.fin is None:
            self._brasas()
        h = HAZ['alba']
        k = np.clip((t - self.fin + self.fd) / self.fd, 0, 1).astype(F32)[:, None]
        br = ss(k, 0, .55).astype(F32) * self.fg[:, None]
        ap = ss(k, .35, 1).astype(F32)
        co = h['c0'] * (1 + (c_(1.05, .62, .36) - 1) * br)
        co = co * (1 - ap) + self.fc * ap
        D = nuevo()
        lote(D, h, np.arange(len(co)), h['Q'], co.astype(F32), h['w0'])
        return D

    def _chispa(self, D, t):
        """lo último con luz"""
        k = float(ss(t, 87.9, 88.7)) * (t < 89.25)
        if k <= 0:
            return
        p = k * (.80 + .55 * np.exp(-max(t - 88.97, 0) / .09) * (t >= 88.97))
        a = np.radians([158, 163, 150, 40, 48, 100])
        l = c_(19, 14, 9, 13, 8, 10) * p
        o = c_(XC, YC + 2.5) + np.array([[0, 0], [-2, 3], [1, 5], [1, 1], [3, 5], [0, 4]], F32)
        d = np.c_[np.cos(a), np.sin(a)] * l[:, None]
        vivos(D, np.stack([o, o + d * .5, o + d], 1), c_(5, 4, 3.5, 4, 3, 4) * p, 1.0, c_(255, 214, 158) * c_(1, .9, .8, .86, .7, .95)[:, None], .5, 9)

    def en(self, t):
        d0 = MU.DESTELLOS[0] - .05
        k = 1.14 * float(ss(t, MU.LUZ - .02, MU.LUZ + 1.6))
        u = float(ss(t, MU.LUZ - .3, d0 + .4)) * .55 + .45 * float(np.clip((t - MU.LUZ + .3) / (d0 + .7 - MU.LUZ), 0, 1))
        if t < d0:
            D, mo, pi = self.C.copy(), None, 'oscuro'
        elif t < MU.COLOR - .22:
            D, pi, mo = self.destellos(t)
        elif t < 82.75:
            D, pi, mo, m = self.amanece(t)
        else:
            D, mo, pi = self.lleno().copy() if t < 86.05 else self._cierra(t), 0.0, 'alba'
        if t >= 81.9:
            self._penacho(D, t)
            self._chispa(D, t)
        ma = m[..., None] if MU.COLOR - .22 <= t < 82.75 else 1.0                              # la sombra de antes del sol, solo donde ya hay alba

        def luz(f):
            if t < 82.75:
                n = (self.cer + (1 - self.cer) * float(ss(t, MU.LUZ + .5, MU.LUZ + 3.2))) * (1 - .86 * self.pie * (1 - float(ss(t, 77.45, 78.6))))
                g = a_la_luz(f, self.v.en(u), k * n[..., None]) if k > 0 else f * APAGADA
                f = g if mo is None else g * mo[..., None] + f * (1 - mo)[..., None]
            if t > MU.COLOR:
                f = f * (1 - self._bajo_sol(self.xx, self.yy, t)[..., None] * c_(.52, .40, .16) * ma)
            return f
        return D, pi, dict(antes=luz, monte=.04 * (1 - float(ss(t, 86.4, 88.4))) if t > 82.75 else 0)
