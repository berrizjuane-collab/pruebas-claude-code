"""acto2.py — la lana, Gasherbrum, las cargas y lo que se tira."""
import numpy as np

import musica as MU
import talla as TA
from acto1 import Hidden, Mil856, Viento
from bultos import CLASES, Bultos, recorta
from motor import _Memo
from motor import *


# ------------------------------------------------------------------ 2 → 3 · la nube es vellón: se hila y se teje el chal
def anciana_sobre_nieve():
    """el cuadro de la mujer con una mano de pintura por debajo de la celosía: se pintó sobre un lienzo negro, y aquí debajo hay nieve"""
    h = HAZ['anciana']
    T = cv2.imread(os.path.join(SAL, 'anciana_T.jpg'))[..., ::-1].astype(F32)
    fo, os_ = MAPA['anciana']['persona'] == 0, lum(T) < 34
    libre = sum(cv2.erode((fo & m).astype(np.uint8), np.ones((9, 17), np.uint8)) for m in (os_, ~os_)) > 0        # huecos y madera, cada uno sin pisar al otro
    r = np.random.default_rng(1892)
    y, x = (q.ravel() for q in np.mgrid[4:1080:7, 8:1920:17])
    x, y = np.clip(x + r.integers(-6, 7, len(x)), 0, 1919), np.clip(y + r.integers(-2, 3, len(y)), 0, 1079)
    x, y = x[libre[y, x]], y[libre[y, x]]
    n = len(x)
    di = np.c_[np.ones(n), np.full(n, -.10) + r.normal(0, .06, n)] * r.uniform(15, 24, n)[:, None]
    Q = np.c_[x, y][:, None] + np.linspace(-1, 1, HC.K)[None, :, None] * di[:, None]
    z = np.full(n, 1.0, F32)
    c = np.clip(blur(T, 5)[y, x] * r.uniform(.80, 1.12, n)[:, None], 0, 255).astype(F32)
    m = dict(Q=(Q * E).astype(F32), w0=z * F32(12.5 * E), w1=z * F32(11 * E), c0=c, c1=c, seco=z * F32(.05), tipo=np.full(n, h['tipo'][0], np.uint8), fase=np.zeros(n, np.uint8),
             sem=r.integers(1, 2 ** 31, n).astype(np.uint32), masc=np.full(n, h['masc'][0], np.int8))
    return junta(m, h)


class Lana:
    a, b = 22.30, 24.55
    FILA = 46.0                                                                               # alto de cada vuelta del tejido
    T0, T1 = 22.34, 23.92                                                                     # primera y última vuelta

    def __init__(self):
        self.base = Hidden.lleno()
        A = junta(HAZ['hidden_f'], HAZ['hidden_g'])
        B = self.B = anciana_sobre_nieve()
        self.p = plano(B, 'anciana', 'pl')
        cb = centro(B) / E
        self.cb = cb
        z, z2 = ruido(len(cb), 31), ruido(len(cb), 32)
        # el tejido: de abajo arriba, ida y vuelta, y las vueltas siguen la caída de los hombros
        ch = self.p == 2
        x, y = cb[:, 0], cb[:, 1]
        alt = (1080 - y) / np.maximum(1080 - S(x), 1)                                          # 0 abajo, 1 en el contorno
        nf = 15
        fi = np.clip(alt, 0, 1.06) * nf + .30 * np.sin(x / 210)
        i = np.floor(fi)
        fr = np.clip(x / 1920, 0, 1)
        fr = np.where(i % 2 == 0, fr, 1 - fr)
        k = (i + .92 * fr) / nf
        self.t1 = self.T0 + .24 + (self.T1 - self.T0 - .24) * np.clip(k, 0, 1.05) ** .82 + .02 * z + .016 * B['fase']
        self.dt = .30 + .16 * z2
        # la lana sale de la nube; lo que no cabe en ella, del hielo
        ca = centro(A) / E
        nu = dentro(A, MAPA['hidden']['nube'] > 0, E) & (ca[:, 1] < 602) & (ca[:, 0] < 1310)
        j = np.nonzero(nu & (A['w0'] / E > 2.0))[0]
        self.A = A
        i = np.nonzero(ch)[0]
        xo = 20 + (x[i] - 20) * 1270 / 1900                                                    # el hombro derecho también sale de la nube, aunque le quede lejos
        ob = np.c_[xo, S(xo) + (600 - S(xo)) * np.clip(1 - .9 * alt[i], .06, .96)]
        self.de = np.zeros(len(cb), np.int64)
        self.de[i] = j[cercano(ca[j], ob, A['w0'][j] / E, B['w0'][i] / E, ruido=26, kw=5)]
        # el hilo entra en la vuelta por delante de su sitio y corre por ella
        self.sen = np.where(np.floor(fi) % 2 == 0, 1.0, -1.0)
        self.med = np.c_[np.clip(x - self.sen * (150 + 170 * z), -60, 1980), y - 26 + 20 * z2] * F32(E)
        self.ch = ch
        # detrás, la celosía por fuera; al final, la cara: primero los ojos, que ya los conocemos de la celosía, y a su alrededor lo demás
        f0, f1 = B['fase'], self.p
        self.t1 = np.where(np.isin(f1, (0, 1)), 22.50 + .95 * np.clip((x * .35 + y) / 1750, 0, 1) + .20 * z + .055 * f0 + .10 * (f1 == 1), self.t1)
        self.t1 = np.where(f1 == 3, 23.55 + .35 * z + .05 * f0, self.t1)
        d = np.minimum(np.hypot(x - 897, y - 652), np.hypot(x - 1025, y - 636)) / 230
        self.t1 = np.where(f1 == 4, 23.52 + .27 * np.clip(d, 0, 1.1) + .08 * z + .042 * f0, self.t1)
        self.t1 = np.where(f1 == 5, 23.42 + .07 * z + .026 * f0, self.t1)
        self.dt = np.where(ch, self.dt, .085)

    def en(self, t):
        A, B = self.A, self.B
        D, M = self.base.copy(), np.zeros((H * SS, W * SS), F32)
        i = np.nonzero(t > self.t1 - self.dt)[0]
        if len(i):
            k = np.clip((t - self.t1[i] + self.dt[i]) / self.dt[i], 0, 1).astype(F32)
            Q, c, w = B['Q'][i].copy(), B['c0'][i].copy(), B['w0'][i].copy()
            r = np.nonzero(self.ch[i] & (k < 1))[0]
            g, kk = self.de[i[r]], (k[r] * k[r] * (3 - 2 * k[r]))
            Q[r] = por_camino(A['Q'][g], Q[r], kk, self.med[i[r]].astype(F32), 150 * E, 1.0)
            co = ss(k[r], .45, 1.0).astype(F32)[:, None]
            c[r] = A['c0'][g] * (1 - co) + c[r] * co
            hi = np.clip(np.sin(np.pi * np.clip(kk, 0, 1)), 0, 1) ** .6
            w[r] = (A['w0'][g] * (1 - kk) + w[r] * kk) * (1 - .52 * hi)                          # estirada, la hebra adelgaza
            pr = np.where(self.ch[i], 1, np.clip(k * (2 - k), .02, 1))
            lote(D, B, i, Q, c, w, M, pr)
        m = np.clip(baja(M), 0, 1)
        return D, [('hidden', 1 - m), ('anciana', m)], dict(monte=.04)


class Gasherbrum:
    a, b = 24.55, 31.55
    # mientras se habla de la «montaña hermosa», ella la está mirando, y nosotros no; en «según quién mira», parpadea y nos mira a nosotros
    OJOS = ((24.72, 24.79, 1), (24.79, 24.90, 2), (24.90, 24.97, 4), (24.97, 26.90, 3), (26.90, 26.96, 4), (26.96, 27.07, 2), (27.07, 27.14, 4), (27.14, 29.03, 3), (29.03, 29.09, 4), (29.09, 29.20, 2), (29.20, 29.27, 1))

    @staticmethod
    def lleno():
        return en_disco('anciana', lambda: pon(Hidden.lleno(), anciana_sobre_nieve()))

    def __init__(self):
        self.C = self.lleno()
        q = Ctx(1920, 1080, 14)
        self.f = [red(6.28 * q.fbm(f_, 2)) for f_ in (3, 4, 2)]
        m = MAPA['anciana']
        x, y = np.meshgrid(np.arange(1920, dtype=F32), np.arange(1080, dtype=F32))
        # las hojas del mismo árbol que en la celosía: caen sobre la lana y la madera, y a la cara apenas llegan
        so = TA.alero(Ctx(1920, 1080, 9), 1920, 1080, partes=True)[2]
        lej = np.pad(so, ((0, 0), (340, 0)))[:, :1920]                                         # otra rama, más a la izquierda de su sitio
        fu = blur((m['persona'] == 0).astype(F32), 2.0)
        self.hoja = red(blur(np.maximum(so, .8 * np.roll(lej, -430, 0) * smooth(700, 560, y)) * smooth(1920, 1690, x), 2.2))
        self.cae = red((1 - .86 * blur((m['piel'] > 0).astype(F32), 14)) * (1 - .30 * fu))
        # la brisa: el chal se mueve por dentro, y más por el borde suelto y los flecos; el contorno, que es el de la montaña, no
        te = (m['tela'] > 0).astype(np.uint8)
        d = np.clip((cv2.distanceTransform(te, cv2.DIST_L2, 5) - 3) / 42, 0, 1) * smooth(26, 90, y - S1920[None])
        T = cv2.imread(os.path.join(SAL, 'anciana_T.jpg'))[..., ::-1].astype(F32)
        fl = blur(((T[..., 0] - T[..., 2] > 62) & (T[..., 0] > 1.45 * T[..., 1]) & (te > 0)).astype(F32), 15)
        de = np.clip((cv2.distanceTransform(te, cv2.DIST_L2, 5) - 1) / 12, 0, 1)
        self.br = red(np.maximum(3.4 * d, 6.0 * np.clip(1.7 * fl, 0, 1) * de * smooth(26, 90, y - S1920[None])).astype(F32))
        self.xx, self.yy = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))

    def en(self, t):
        D = self.C.copy()
        for t0, t1, p in self.OJOS:
            if t0 <= t < t1:
                pon(D, HAZ[f'anciana_p{p}'])

        def luz(f):
            x, y, a = self.xx / E, self.yy / E, Viento.racha(t - 24.3)
            k = float(ss(t, 24.6, 25.6) * (1 - ss(t, 30.7, 31.45))) * E
            b = k * self.br * (.45 + .75 * a)
            dx = b * (np.sin(2.1 * t - x / 105 - y / 160) + .45 * np.sin(4.9 * t - x / 38 + y / 90))
            dy = b * .55 * np.sin(2.6 * t - x / 85 + y / 140 + 1.0)
            f = cv2.remap(f, self.xx + dx.astype(F32), self.yy + dy.astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            # la sombra de la rama entra con la brisa, se mece y se va
            en, sa = float(frena((t - 24.62) / 1.7, 3)), float(ss(t, 30.55, 31.5))
            dx = (1 - en) * 620 - 260 * sa + (.35 + .8 * a) * (15 * np.sin(1.35 * t + self.f[0]) + 6 * np.sin(3.3 * t + self.f[1])) + 9 * np.sin(.8 * t)
            dy = (1 - en) * 120 + (.35 + .8 * a) * 9 * np.sin(1.1 * t + self.f[1]) - 5 * np.sin(.8 * t + .6)
            h = cv2.remap(self.hoja, self.xx + (dx * E).astype(F32), self.yy + (dy * E).astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            h = h * self.cae * (1 - sa) * float(ss(t, 24.6, 25.0))
            return f * (1 - h[..., None] * c_(.42, .37, .27))
        return D, 'anciana', dict(antes=luz, monte=.04)


# ------------------------------------------------------------------ 3 → 4 · 1958: la imagen se embala
OJOS = c_(945, 640)


class Carga:
    """cada golpe junta unos cuantos bultos con los trazos de lo que van a tapar, los deja caer y suenan. Lo último, los ojos"""
    a, b = 31.55, 40.00
    JUNTA, CAE = .30, .27                                                                     # lo que tarda en hacerse el bulto; lo que tarda en caer

    def __init__(self):
        self.C, self.M = Gasherbrum.lleno(), np.zeros((H * SS, W * SS), F32)
        self.bu = B = Bultos(E)
        n, c = B.n, B.cen
        r = np.random.default_rng(3)
        d = np.maximum(np.abs(c[:, 0] - OJOS[0]) - 70, 0) ** 2 + (c[:, 1] - OJOS[1]) ** 2
        d = np.sqrt(d)
        g = np.full(n, -1)
        g[c[:, 1] > 945] = 0
        g[(g < 0) & (c[:, 1] > 838) & (d > 250)] = 1
        g[(g < 0) & (c[:, 1] < 500) & (np.abs(c[:, 0] - 960) < 270)] = 2
        tapa = (B.caja[:, 0] < 1062) & (B.caja[:, 2] > 832) & (B.caja[:, 1] < 684) & (B.caja[:, 3] > 604)              # los que tapan los ojos
        g[tapa] = 10
        g[(g < 0) & (c[:, 1] < 604) & (np.abs(c[:, 0] - 960) < 300)] = 3                       # la cumbre se apoya en carga, no en ella
        q = np.nonzero(g < 0)[0]
        q = q[np.argsort(-d[q])]
        for j, p in enumerate(np.array_split(q, 6)):
            g[p] = 4 + j
        self.g = g
        self.t1 = np.array(MU.CAJAS)[g] - np.where(g == 10, 0, r.uniform(0, .13, n) * (r.random(n) < .75))
        # de dónde cae: de arriba si arriba no hay nada todavía; si no, de frente
        L = B.et - 1
        libre = np.ones(n, bool)
        for k in range(n):
            x0, y0, x1, _ = B.caja[k].astype(int)
            so = np.unique(L[max(y0 - 26, 0):max(y0 - 4, 1), x0 + 4:max(x1 - 4, x0 + 5)])
            so = so[(so >= 0) & (so != k)]
            libre[k] = not (self.t1[so] < self.t1[k] - .2).any()
        self.p0 = np.where(libre[:, None], np.c_[r.normal(0, 26, n), -r.uniform(120, 230, n), r.normal(0, .22, n), r.uniform(1.0, 1.10, n)],
                           np.c_[r.normal(0, 16, n), -r.uniform(8, 34, n), r.normal(0, .10, n), r.uniform(1.22, 1.42, n)]).astype(F32)
        cara = (np.abs(c[:, 0] - 945) < 230) & (c[:, 1] > 600) & ~tapa                              # por delante de la cara no pasa nada volando
        self.p0[cara, 1] = np.maximum(self.p0[cara, 1], -46)
        self.p0[cara, 3] = np.minimum(self.p0[cara, 3], 1.22)
        self.p0[tapa] = np.c_[r.normal(0, 8, tapa.sum()), -r.uniform(6, 16, tapa.sum()), r.normal(0, .05, tapa.sum()), np.full(tapa.sum(), 1.16)]
        self.cae = np.where(g == 10, .20, self.CAE)
        self.jun = np.where(g == 10, .22, self.JUNTA)
        self.puestos = np.zeros(n, bool)
        # cada trazo del bulto sale de uno de la imagen que hay debajo
        A = self.A = HAZ['anciana']
        j = np.nonzero(A['w0'] / E > 1.8)[0]
        ca = centro(A) / E
        self.de = j[cercano(ca[j], B.h['Q'].mean(1), A['w0'][j] / E, B.h['w0'], ruido=9, kw=4)]
        self.zz = ruido(len(B.de), 41)
        # el cielo, a brochazos de izquierda a derecha, antes de que caiga nada que se recorte en él
        h = HAZ['cargas_f']
        i = np.nonzero(plano(h, 'cargas') == 0)[0]
        h = toma(h, i)
        x, y = (centro(h) / E).T
        self.ci = Pintando(h, llega=32.02 + .95 * np.clip((x + .5 * y) / 2300, 0, 1) + .055 * h['fase'] + .10 * ruido(len(i), 42), mano=(.05, .13), U=U)
        h = HAZ['cargas_g']
        pe = cv2.dilate(MAPA['cargas']['persona'].astype(np.uint8), np.ones((41, 41), np.uint8)) > 0
        self.ge = Pintando(toma(h, np.nonzero(dentro(h, pe, E))[0]), 34.02, 35.60, U=U)
        self.xx, self.yy = np.meshgrid(np.arange(W * SS, dtype=F32), np.arange(H * SS, dtype=F32))
        # el polvo que levanta cada uno
        self.po = r.random((n, 9, 4)).astype(F32)

    @staticmethod
    def lleno():
        def hace():
            o = Carga()
            o.en(39.95)
            return o.C
        return en_disco('cargas', hace)

    def _pinta(self, C, ks, t, M):
        B, A = self.bu, self.A
        u = np.clip((t - (self.t1 - self.cae)) / self.cae, 0, 1)
        q = 1 - cae(u)
        po = self.p0 * q[:, None].astype(F32)
        po[:, 3] = 1 + (self.p0[:, 3] - 1) * q
        i = B.trazos(ks)
        k = B.de[i]
        Q = B.puestos(i, po) * B.e
        s = np.clip((t - (self.t1[k] - self.cae[k] - self.jun[k]) - .10 * self.zz[i]) / (self.jun[k] - .10), 0, 1)
        h = {c: B.h[c][i] for c in HC.CAMPOS}
        w = h['w0'] * B.e
        col = h['c0']
        if (s < 1).any():
            s = ss(s).astype(F32)
            j = self.de[i]
            v = s > 0
            i, k, Q, s, j, w, col = i[v], k[v], Q[v], s[v], j[v], w[v], col[v]
            h = {c: x[v] for c, x in h.items()}
            m = (A['Q'][j].mean(1) + Q.mean(1)) * .5 + np.c_[(self.zz[i] - .5) * 90, -30 - 60 * self.zz[i]].astype(F32) * E
            Q = por_camino(A['Q'][j], Q, s, m)
            w = A['w0'][j] * (1 - s) + w * s
            col = A['c0'][j] * (1 - s[:, None]) + col * s[:, None]
        r = registro(h, Q, None, c0=col.astype(F32), c1=col.astype(F32), w0=w.astype(F32), w1=w.astype(F32))
        r['masc'] = np.ones(len(i), np.int8)
        dibuja(C, r, 0, len(i), DIENTE, SS, U, M=M)

    def en(self, t):
        a = (DIENTE, SS, U)
        self.ci.deja(self.C, t, *a, M=self.M)
        y = np.nonzero((self.t1 <= t) & ~self.puestos)[0]
        if len(y):
            y = y[np.lexsort((self.bu.fondo[y], self.t1[y]))]
            self._pinta(self.C, y, 99.0, self.M)
            self.puestos[y] = True
        self.ge.deja(self.C, t, *a, M=self.M)
        D, M = self.C.copy(), self.M.copy()
        self.ci.medias(D, t, *a, M=M)
        if 38.44 <= t < 39.2 and not self.puestos[self.g == 10].all():                          # cierra los ojos antes de que se los tapen
            pon(D, HAZ['anciana_p1' if t < 38.53 else 'anciana_p2'])
            y = np.nonzero(self.puestos & (np.hypot(self.bu.cen[:, 0] - 945, self.bu.cen[:, 1] - 640) < 230))[0]
            self._pinta(D, y, 99.0, M)
        # el golpe: lo que ya está puesto rebota un poco alrededor de donde cae
        dy = 0
        for g, t0 in enumerate(MU.CAJAS):
            d = t - t0
            if 0 <= d < .30:
                k = self.g == g
                c, sx, sy = self.bu.cen[k].mean(0) * E * SS, max(self.bu.cen[k, 0].std(), 120) * E * SS * 1.5, max(self.bu.cen[k, 1].std(), 60) * E * SS * 1.7
                am = (5.2 if g < 9 else 2.0) * E * SS * np.exp(-d / .075) * np.cos(2 * np.pi * d / .15)
                dy = dy + am * np.exp(-((self.xx[0] - c[0]) / sx) ** 2 / 2)[None] * np.exp(-((self.yy[:, 0] - c[1]) / sy) ** 2 / 2)[:, None]
        if np.ndim(dy):
            yy = self.yy - dy * np.clip((self.yy - (S(self.xx[0] / E / SS) * E * SS)[None]) / (60 * E * SS), 0, 1)
            D, M = (cv2.remap(z, self.xx, yy.astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for z in (D, M))
        y = np.nonzero((self.t1 > t) & (t > self.t1 - self.cae - self.jun))[0]
        if len(y):
            y = y[np.argsort(self.bu.fondo[y], kind='stable')]
            self._pinta(D, y, t, M)
        self.ge.medias(D, t, *a, M=M)
        # polvo
        d = t - self.t1
        y = np.nonzero((d >= 0) & (d < .38) & (self.g < 9))[0]
        if len(y):
            P, w, c = [], [], []
            for k in y:
                x0, y0, x1, y1 = self.bu.caja[k]
                e = float(frena(d[k] / .38, 2.4))
                for u, v, z, z2 in self.po[k]:
                    an = -np.pi * (.02 + .96 * u) if v < .7 else -np.pi / 2
                    lado = 1 if np.cos(an) > 0 else -1
                    ox, oy = (x1 if lado > 0 else x0) - lado * 6, y1 - 4 - 10 * z2
                    R = 12 + 52 * z * e
                    p = np.array([ox + lado * R * (.5 + .7 * v), oy - R * .34 * u - 10 * e * z2])
                    di = np.array([lado * (5 + 9 * z), -3.5 * u - 1])
                    P.append([p - di, p, p + di * .8])
                    w.append(3.4 * (1 - e) + .7); c.append((206, 192, 166) if z2 > .4 else (150, 136, 116))
            vivos(D, P, np.array(w), np.array(w) * .5, np.array(c), .75, 5)
        m = np.clip(baja(M), 0, 1)
        return D, [('anciana', 1 - m), ('cargas', m)], dict(monte=.04)


# ------------------------------------------------------------------ 4 → 5 · sin, sin, sin: la carga rueda ladera abajo y debajo está el monte
def capa(h, i, C, e=1.0):
    """los trazos i de h como una capa suelta: color y cobertura. C: sobre qué se pintan (el color del borde)"""
    C, M = C.copy(), np.zeros(C.shape[:2], F32)
    pon(C, h, None, i, M=M)
    return C, np.clip(M, 0, 1)


def encima(D, L):
    """D: fondo; L: (color, cobertura)"""
    m = L[1][..., None]
    D += (L[0] - D) * m
    return D


def gente(n):
    """solo la gente del cuadro n, con los trazos recortados a su silueta: sin los repasos del cielo de alrededor"""
    h = dict(HAZ[n + '_g'])
    for k in ('Q', 'w0', 'w1'):
        h[k] = h[k] / F32(E)
    p = cv2.erode((MAPA[n]['persona'] > 0).astype(np.uint8), np.ones((3, 3), np.uint8))
    bo = p != cv2.erode(p, np.ones((3, 3), np.uint8))
    h, de = recorta(h, p.astype(int), cv2.distanceTransform((~bo).astype(np.uint8), cv2.DIST_L2, 5))
    h = toma(h, np.nonzero(de > 0)[0])
    for k in ('Q', 'w0', 'w1'):
        h[k] = h[k] * F32(E)
    return h


def cuerpos(A, B):
    """a cada trazo de la pareja B, uno de la pareja A del mismo cuerpo y a la misma altura: así a mitad de camino siguen siendo dos personas"""
    def nor(h):
        c = centro(h) / E
        from scipy.cluster.vq import kmeans2
        w = h['w0'] / E > 1.5
        m = kmeans2(c[w], np.array([[np.percentile(c[w, 0], 20), c[w, 1].mean()], [np.percentile(c[w, 0], 80), c[w, 1].mean()]]), minit='matrix')[0]
        m = m[np.argsort(m[:, 0])]
        g = np.argmin(np.linalg.norm(c[:, None] - m[None], axis=2), 1)
        q = np.empty_like(c)
        for k in (0, 1):
            v = g == k
            y0, y1 = np.percentile(c[v, 1], [.5, 99.5])
            q[v, 1] = np.clip((c[v, 1] - y0) / (y1 - y0), -.05, 1.05) * 260
            q[v, 0] = (c[v, 0] - np.median(c[v, 0])) + (-600 if k == 0 else 600)
        return q
    return cercano(nor(A), nor(B), A['w0'] / E, B['w0'] / E, ruido=3, kw=4)


def cambia(A, B, de, s, arco=-22):
    """la pareja A a medio camino de ser la pareja B: → formas, colores y gruesos"""
    Q0, Q1 = A['Q'][de], B['Q']
    s = np.broadcast_to(np.asarray(s, F32), (len(Q1),))
    kk = s[:, None]
    return por_camino(Q0, Q1, s, (Q0.mean(1) + Q1.mean(1)) / 2 + c_(0, arco) * E), (A['c0'][de] * (1 - kk) + B['c0'] * kk).astype(F32), (A['w0'][de] * (1 - s) + B['w0'] * s).astype(F32)


def limpia(h, n):
    """fuera los trazos sueltos de un color que no es el de su sitio (uno solo se ve en todo el cielo)"""
    i = np.nonzero(plano(h, n) == 0)[0]
    c = centro(h)[i] / E
    from scipy.spatial import cKDTree
    k = cKDTree(c).query(c, k=17, workers=1)[1][:, 1:]
    d = np.abs(h['c0'][i] - np.median(h['c0'][i][k], 1)).max(1)
    return toma(h, np.setdiff1d(np.arange(len(h['Q'])), i[d > 46]))


FUERA = [('botellas', 'bidon'), ('saco', 'petate', 'rollo', 'baul'), ('cuerda', 'caja', 'larga')]
AMANECE = MU.DIAS[0]


def _ang(x, y):
    """0..1: por dónde va la sombra de un reloj de sol clavado en la cima, de izquierda a derecha por abajo"""
    a = np.arctan2(y - YC + 4, x - XC)                                                         # 0 a la derecha, pi/2 abajo
    return np.clip((np.pi + .30 - np.where(a < -np.pi / 2, a + 2 * np.pi, a)) / (np.pi + .60), 0, 1)


def barrido(x, y):
    """0..1: cuándo llega el sol a cada sitio. En la nieve gira alrededor de la cima; en el cielo va de lado a lado"""
    k = ss(y - S(x), -6, 6)
    return _ang(x, y) * k + np.clip(.06 + .88 * x / 1920, 0, 1) * (1 - k)


def noche(t):
    """la nieve de debajo de la carga está en sombra hasta que sale el sol del primer día"""
    x, y = np.meshgrid((np.arange(W, dtype=F32) + .5) / E, (np.arange(H, dtype=F32) + .5) / E)
    a = barrido(x, y)

    def f(im):
        k = ss((t - AMANECE - .50 * a) / .16).astype(F32)[..., None] if t > AMANECE - .01 else F32(0)
        o = im * c_(.50, .60, .80) + c_(2, 4, 10)
        return o + (im - o) * k
    return f


class Suelta:
    a, b = 40.00, 43.98

    def __init__(self):
        self.bu = B = Bultos(E)
        n = B.n
        r = np.random.default_rng(8)
        nom = np.array([CLASES[c] for c in B.clase])
        self.g = np.array([[i for i, q in enumerate(FUERA) if c in q][0] for c in nom])
        self.t0 = np.array(MU.SIN)[self.g] - .03 + r.uniform(0, .20, n) * (r.random(n) < .8)
        x = B.cen[:, 0]
        self.la = np.where(np.abs(x - 960) < 60, np.where(r.random(n) < .5, -1, 1), np.sign(x - 960))
        self.v0, self.ac = r.uniform(120, 330, n), np.where(self.la > 0, r.uniform(2100, 2900, n), r.uniform(1900, 2600, n))
        al, an = B.caja[:, 3] - B.caja[:, 1], B.caja[:, 2] - B.caja[:, 0]
        self.rad = np.where(np.isin(nom, ('saco', 'petate', 'bidon', 'cuerda')), .5 * np.minimum(al, an), .56 * np.hypot(al, an) * .8)
        self.sal, self.per, self.fas = r.uniform(26, 74, n), r.uniform(.24, .36, n), r.uniform(.9, 1.0, n)
        self.ade = r.uniform(0, 46, n)
        # lo que hay debajo: la nieve de 1975; el cielo cambia mientras ruedan
        F = self.F = HAZ['dos1_f']
        p = dentro(F, MAPA['dos1']['suelo'], E) > 0                                             # la nieve; lo demás, cielo y sierras, se pinta mientras ruedan
        su = np.nonzero(p)[0]
        lej = plano(F, 'dos1') > 0
        self.car = Carga.lleno()
        nieve = en_disco('dos1_nieve', lambda: pon(Carga.lleno(), F, None, su))
        self.nieve = nieve
        i = np.nonzero(~p)[0]
        ci = toma(F, i)
        cx, cy = (centro(ci) / E).T
        self.ci = Pintando(ci, llega=40.12 + .90 * np.clip((cx + .35 * cy) / 2250, 0, 1) + .06 * ci['fase'] + .10 * ruido(len(cx), 51) + .12 * lej[i], mano=(.05, .13), U=U)
        self.C, self.M = nieve.copy(), np.zeros((H * SS, W * SS), F32)
        self.sube = None
        self.et = {}
        # la pareja: 1958 de pie en la cima; 1975 subiendo por el filo
        A, G = self.A, self.G = gente('cargas'), gente('dos1')
        self.de = cuerpos(A, G)
        self.et_z = r.random((n, 6, 3))
        self.zg = ruido(len(G['Q']), 53)

    def etapa(self, k):
        """los bultos que siguen puestos cuando ya se han ido k tandas, como capa"""
        if k not in self.et:
            self.et.clear()
            q = np.nonzero(self.g >= k)[0]
            if len(q) == 0:
                self.et[k] = None
            else:
                f = [os.path.join(CAC, f'lz_pila{k}_{c}_{W}.npy') for c in 'cm']
                if not all(map(os.path.exists, f)):
                    B = self.bu
                    i = B.trazos(q[np.argsort(B.fondo[q], kind='stable')])
                    h = {c: B.h[c][i] for c in HC.CAMPOS}
                    C, M = self.car.copy(), np.zeros((H * SS, W * SS), F32)
                    r = registro(h, B.puestos(i) * B.e, None, w0=h['w0'] * B.e, w1=h['w1'] * B.e)
                    r['masc'] = np.ones(len(i), np.int8)
                    dibuja(C, r, 0, len(i), DIENTE, SS, U, M=M)
                    for a, b in zip(f, (np.clip(C + .5, 0, 255).astype(np.uint8), (np.clip(M, 0, 1) * 255 + .5).astype(np.uint8))):
                        al_disco(a, b)
                self.et[k] = np.load(f[0]).astype(F32), np.load(f[1]).astype(F32) / 255
        return self.et[k]

    def _vuela(self, t):
        """postura de cada bulto ya suelto"""
        B = self.bu
        d = np.maximum(t - self.t0, 0)
        s = self.v0 * d + .5 * self.ac * d * d
        x0, y0 = B.cen.T
        x = x0 + self.la * s
        h = y0 - S(np.clip(x0, 0, 1919))
        xs = np.clip(x, 0, 1919)
        suelo = S(xs) + np.maximum(np.abs(x - xs) * .5, 0) + h - self.ade * ss(d, 0, .25)
        # botes: se apagan, y el primero es el que lo saca de su sitio
        bo = np.abs(np.sin(np.pi * d / self.per * self.fas)) * self.sal * np.exp(-1.1 * d) * ss(d, 0, .05)
        y = suelo - bo
        return np.c_[x - x0, y - y0, self.la * s / self.rad * .62, 1 + .10 * ss(d, 0, .3)].astype(F32), d

    def en(self, t):
        a = (DIENTE, SS, U)
        self.ci.deja(self.C, t, *a, M=self.M)
        D, M = (self.C if t > 40.09 else self.car).copy(), self.M.copy()
        self.ci.medias(D, t, *a, M=M)
        if self.sube is None:
            # la nieve por encima de lo que el cielo haya pisado
            F = self.F
            y = centro(F) / E
            self.sube = capa(F, np.nonzero((dentro(F, MAPA['dos1']['suelo'], E) > 0) & (y[:, 1] < S(y[:, 0]) + 46))[0], self.nieve)
        if t > 40.09:
            encima(D, self.sube)
        k = int(np.searchsorted(MU.SIN, t + .03, 'right'))
        Mp = np.zeros((H * SS, W * SS), F32)
        B = self.bu
        po, d = self._vuela(t)
        q = np.nonzero((self.g < k) & (d <= 0))[0]                                              # todavía no le ha tocado: quieto
        L = self.etapa(k)
        if L is not None:
            encima(D, L)
            Mp = L[1].copy()
        v = np.nonzero((self.g < k) & (np.abs(B.cen[:, 0] + po[:, 0] - 960) < 1060) & (B.cen[:, 1] + po[:, 1] < 1160))[0]
        v = np.union1d(v, q)
        if len(v):
            v = v[np.argsort(B.fondo[v], kind='stable')]
            # estelas de pincel seco
            P, w, col = [], [], []
            for j in v[d[v] > .10]:
                co = B.h['c0'][B.ini[j]:B.ini[j + 1]:7].mean(0)
                vx = self.la[j] * (self.v0[j] + self.ac[j] * d[j])
                for u, z, z2 in self.et_z[j]:
                    p1 = B.cen[j] + po[j, :2] + [0, (u - .5) * 1.9 * self.rad[j]]
                    e = np.array([-vx, -abs(vx) * .42]) * (.028 + .060 * z)
                    P.append([p1 + e * 1.4, p1 + e * .7, p1]); w.append(2.5 + 9 * z2 * z2); col.append(co * (.75 + .5 * z))
            if P:
                vivos(D, P, np.array(w) * .6, np.array(w), np.clip(np.array(col), 0, 255), .92, 9)
            i = B.trazos(v)
            h = {c_k: B.h[c_k][i] for c_k in HC.CAMPOS}
            r = registro(h, B.puestos(i, po) * B.e, None, w0=h['w0'] * B.e, w1=h['w1'] * B.e)
            r['masc'] = np.ones(len(i), np.int8)
            dibuja(D, r, 0, len(i), DIENTE, SS, U, M=Mp)
        # los dos de arriba: siguen en pie; luego se deslizan por el filo y ya son otros
        A, G = self.A, self.G
        q = float(ss(t, 42.50, 42.98))                                                          # antes de que acabe el rótulo: lo de «sin» es de estos dos
        if q <= 0:
            pon(D, A, M=Mp)
        else:
            lote(D, G, np.arange(len(G['Q'])), *cambia(A, G, self.de, np.clip(q * 1.12 - .12 * self.zg, 0, 1)), Mp)
        n1 = noche(t)
        # la carga y los dos conservan su luz; lo de debajo está en sombra
        mp = np.clip(baja(Mp), 0, 1)[..., None]
        ci = float(ss(t, 40.1, 41.3))

        def luz(f):
            o = n1(f)
            k = np.maximum(mp, 1 - ci if t < 41.3 else 0)
            return o + (f - o) * k
        m = np.clip(baja(M), 0, 1)
        m = np.maximum(m, float(ss(t, 41.0, 43.0)))
        return D, [('cargas', 1 - m), ('dos1', m)], dict(antes=luz, monte=.04)


# ------------------------------------------------------------------ 5 · 1975: tres días, como en un reloj de sol
class Dias:
    a, b = 43.98, 47.02

    @staticmethod
    def lleno(k):
        """el cuadro del día k, con los dos"""
        if k == 0:
            return en_disco('dia1', lambda: pon(pon(Carga.lleno(), limpia(HAZ['dos1_f'], 'dos1')), gente('dos1')))
        return en_disco(f'dia{k + 1}', lambda: pon(pon(Dias.lleno(k - 1), limpia(HAZ[f'dos{k + 1}_f'], f'dos{k + 1}')), gente(f'dos{k + 1}')))

    @staticmethod
    def solo(k):
        """el cuadro del día k sin nadie"""
        return en_disco(f'dia{k + 1}_f', lambda: pon(Dias.lleno(k), limpia(HAZ[f'dos{k + 1}_f'], f'dos{k + 1}')))

    def __init__(self):
        self.k = None
        self.P = _Memo(lambda k: gente(f'dos{k + 1}'))
        self.de = _Memo(lambda k: cuerpos(self.P[k - 1], self.P[k]))
        r = np.random.default_rng(61)
        n = 900
        self.pol = dict(x=r.uniform(560, 1500, n), t=r.uniform(0, 1.1, n), v=r.uniform(260, 620, n), y=r.uniform(-1, 1, n), w=r.uniform(3, 13, n), l=r.uniform(7, 24, n), s=r.uniform(.86, 1.0, n))

    def _dia(self, k):
        """el día k se pinta: cada trazo, cuando le llega el sol"""
        if self.k != k:
            self.k = k
            h = limpia(HAZ[f'dos{k + 1}_f'], f'dos{k + 1}')
            x, y = (centro(h) / E).T
            self.pi = Pintando(h, llega=MU.DIAS[k] - .04 + .50 * barrido(x, y) + .035 * h['fase'] + .05 * ruido(len(x), 62 + k), mano=(.04, .09), U=U)
            self.C, self.M = Dias.solo(k - 1), np.zeros((H * SS, W * SS), F32)

    def en(self, t):
        a = (DIENTE, SS, U)
        k = int(np.searchsorted(MU.DIAS, t + .05, 'right')) - 1
        k = min(max(k, 0), 2)
        if k == 0:
            D, m = Dias.solo(0), 1.0
            pon(D, self.P[0])
            pi = [('dos1', 1.0)]
        else:
            self._dia(k)
            self.pi.deja(self.C, t, *a, M=self.M)
            D, M = self.C.copy(), self.M.copy()
            self.pi.medias(D, t, *a, M=M)
            q = float(ss(t, MU.DIAS[k] + .02, MU.DIAS[k] + .50))
            B = self.P[k]
            if q < .20:                                                                   # los de ayer no desaparecen de golpe: se van trazo a trazo
                A = self.P[k - 1]
                pon(D, A, None, np.nonzero(ruido(len(A['w0']), 66) > q / .20)[0], M=M)
            if q < 1:
                lote(D, B, np.arange(len(B['Q'])), *cambia(self.P[k - 1], B, self.de[k], q), M)
            else:
                pon(D, B, M=M)
            m = np.clip(baja(M), 0, 1)
            pi = [(f'dos{k}', 1 - m), (f'dos{k + 1}', m)]
        self._polvo(D, t, k, 1.0 if k == 0 else q)
        return D, pi, dict(antes=noche(t), monte=.04)

    def _polvo(self, D, t, k, kc):
        """el viento se lleva la nieve del filo"""
        q = self.pol
        d = (t + q['t'] * 7.3) % 1.1
        x = q['x'] + q['v'] * d
        y = S(np.clip(q['x'], 0, 1919)) + 3 - (26 + 60 * np.abs(q['y'])) * d ** .8 + 10 * np.sin(6 * d + 9 * q['y'])
        y = np.where(q['x'] > 960, y + (S(np.clip(x, 0, 1919)) - S(q['x'])) * .45, y - np.minimum(d, .5) * 26)
        c = np.array([(236, 214, 190), (244, 244, 240), (238, 190, 160)], F32)
        c = c[max(k - 1, 0)] * (1 - kc) + c[k] * kc
        e = np.exp(-2.6 * d) * ss(d, 0, .06)
        L = q['l'] * (.7 + d)
        P = np.stack([np.c_[x - L, y + L * .10], np.c_[x, y], np.c_[x + L, y - L * .06]], 1)
        v = (e > .10) & (x < 1915)
        o = debajo(D, np.c_[x, y][v])
        vivos(D, P[v], (q['w'] * (e * .9 + .22))[v], (q['w'] * (e * .5 + .10))[v], o + (c - o) * np.clip(e[v] * 1.7, 0, 1)[:, None], q['s'][v], 3)
