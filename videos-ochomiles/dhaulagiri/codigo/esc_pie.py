"""esc_pie.py — escena 5, «a pie» (compases 28–34). 13 de mayo de 1960.

La cuerda de banderas que ata el avión a la nieve se tensa y es la cuerda de seis hombres. La cámara la recorre hacia arriba: uno por compás, como entran
las voces del canon, y cada uno echa a andar en el suyo. Cuando el primero no puede subir más, la cámara se va: seis puntos, una cumbre, un monte, un valle.
"""
import cv2
import numpy as np

import capas as CA
import fondos as FO
import guion as GU
import letras as LE
import migra as MG
import motor as MO
import mueve as MV
import piel as PI
import raster as RA
from base import F32, lum, mix, smooth
from capas import da
from mueve import arranca, frena, suave
from pinta_cresta import CUMBRE, PASO, PEND, SEP, suelo
from pintor import dibuja

SS, U, W, H = MO.SS, MO.U, MO.W, MO.H
c = GU.c
c_ = lambda *a: np.array(a, F32)
T0, T1 = c(28), c(35)
CIMA, SALE = c(34), c(34) + .34
ORDEN = ('nima', 'nawang', 'albin', 'ernst', 'peter', 'kurt')
CLAVES = (0.0, 1.0, 2.0, 3.0, 4.5, 6.0, 7.0)
COR = GU.CORCHEA
FPX = 2430.0
LUZ = np.array((-.62, -.60, -.30))                                                      # hacia dónde va el sol
SUBE = np.array((-PASO, PASO * PEND, 0.0))
CAM6 = dict(z=.80, cx=1200.0, cy=675.0)                                                 # con qué cuadro empieza la escena que sigue
AN64 = np.array((1130.0, 712.0))                                                        # la cumbre, en la vista 64 veces más cerca
lerp = lambda a, b, u: a + (b - a) * u


class Andarin(PI.Actor):
    """un hombre que sube: siete corcheas, dos pasos, y vuelta a empezar 62 cm más arriba"""

    @classmethod
    def de(cls, i):
        n = [f'{MO.SALIDA}s6_{ORDEN[i]}_{k}' for k in (0, 1, 2, 3, 4, 5, 0)]
        A = PI.carga(n, CLAVES)
        A.__class__ = cls
        A.base = np.array((-SEP * i, SEP * i * PEND, 0.0))
        A.d = SUBE.astype(F32)
        return A

    def _mezcla(self, X, t):
        """las posturas X[0..5], con lo que se ha subido ya; t en corcheas"""
        n, r = divmod(max(t, 0.0), 7.0)
        k = int(np.clip(np.searchsorted(CLAVES, r, 'right') - 1, 0, 5))
        u = (r - CLAVES[k]) / (CLAVES[k + 1] - CLAVES[k])
        def en(j):
            q, m = divmod(j, 6)
            return X[m] + q * self.d
        a, b, c0, d = en(k - 1), en(k), en(k + 1), en(k + 2)
        # los tiempos no van a la par: tangentes por diferencia
        T = lambda j: CLAVES[j % 6] + 7 * (j // 6)
        h = T(k + 1) - T(k)
        m0, m1 = (c0 - a) / (T(k + 1) - T(k - 1)) * h, (d - b) / (T(k + 2) - T(k)) * h
        u2, u3 = u * u, u * u * u
        V = b * (2 * u3 - 3 * u2 + 1) + m0 * (u3 - 2 * u2 + u) + c0 * (-2 * u3 + 3 * u2) + m1 * (u3 - u2)
        return k, u, V + (self.base + n * SUBE).astype(np.asarray(X[0]).dtype)

    def malla(self, t):
        return self._mezcla(self.V, t)


def reloj(i, t):
    """corcheas que lleva andando el hombre i"""
    return float(np.clip((t - c(28 + i)) / COR, 0, 7 * (6 - i)))


def donde(i, t):
    """su cadera, más o menos: para seguirlo sin temblar"""
    e = reloj(i, t)
    return -SEP * i - PASO * e / 7 - .02


def camara(t):
    s = sum(float(suave(c(28 + i, 4.4), c(29 + i, .5), t)) for i in range(5))
    i, f = int(min(s, 4.999)), s - int(min(s, 4.999))
    x = lerp(donde(i, t), donde(i + 1, t), f)
    vaiven = np.sin(np.pi * f) if s < 5 else 0
    dis, lado = 5.75 + .75 * vaiven, 20 + 5 * np.sin(s * 1.9)
    alto, dx, dy = .16 + .12 * vaiven, -.50, .90
    w = float(suave(c(33, 2.6), CIMA + .10, t))                                              # se aparta para que quepan los seis
    if w > 0:
        x = lerp(x, .5 * (donde(0, CIMA) + donde(5, CIMA)) - 1.3, w)
        dis, lado, alto, dx, dy = np.exp(lerp(np.log(dis), np.log(27.0), w)), lerp(lado, 24, w), lerp(alto, 3.4, w), lerp(dx, 0, w), lerp(dy, 1.6, w)
    a = np.radians(lado)
    m = np.array((x + dx, -x * PEND - dx * PEND * .2 + dy, 0.0))
    o = m + (-np.sin(a) * dis, alto, np.cos(a) * dis)
    return RA.CamaraB(W, H, o, m, FPX / W * 36, (0, 0))


class Pie(MO.Escena):
    nombre = 'pie'

    def __init__(self):
        super().__init__()
        self._a, self._at = {}, {}
        d = np.load(MO.CACHE + 'cresta.npz')
        q = (d['P'][:, 1:3, 2].mean(1) > -2.15) & ((d['P'][:, 1:3, 0].mean(1) > CUMBRE - 1.2) | (d['lejos'] == 1))
        self.g = {k: d[k][q] for k in d.files}
        self.gc = self.g['P'].mean(1)
        self.bg = np.load(MO.CACHE + 'v_arista.npy', mmap_mode='r')
        self.car = MV.Cartela(5, c(28, 1.5), c(29, 5.5))
        r = np.random.default_rng(3)
        self.az = r.random(len(self.g['w'])).astype(F32)
        nom = [q for q in GU.TEXTOS if q[0] == 'nombre']
        self.nom = [LE.Texto('nombre', a, b if i < 4 else c(33, 1.8) if i == 4 else c(34, 1), x, 0, 0, ancla='c', cuerpo=88, color=(34, 31, 44), sombra=-.40, sigue=lambda s, i=i: self.pie_de(i, s)) for i, (_, a, b, x) in enumerate(nom)]
        self._z = None

    def andarin(self, i):
        if i not in self._a:
            self._a[i] = Andarin.de(i)
        return self._a[i]

    def atado(self, i, t):
        """por dónde va atado el hombre i: por delante y por detrás (sin cargar su cuerpo)"""
        if i not in self._at:
            self._at[i] = [np.load(f'{MO.SALIDA}s6_{ORDEN[i]}_{k}.npz')['atado'].astype(float) for k in range(6)]
        z = Andarin.__new__(Andarin)
        z.base, z.d = np.array((-SEP * i, SEP * i * PEND, 0.0)), SUBE
        return z._mezcla(self._at[i], reloj(i, t))[2]

    # ------------------------------------------------------------ lo que hay detrás
    def ventana(self, t):
        """por dónde se mira el fondo: se corre un poco con cada hombre"""
        s = sum(float(suave(c(28 + i, 4.4), c(29 + i, .5), t)) for i in range(5))
        w = float(suave(c(33, 2.6), CIMA + .10, t))
        z = lerp(.98, .86, w)
        return z, 1395 - 46 * s - 60 * w, 726 - 14 * s + 10 * w

    def cielo(self, t):
        z, cx, cy = self.ventana(t)
        x0, y0 = cx - W / 2 / z, cy - H / 2 / z
        M = np.array([[1 / z, 0, x0 * SS], [0, 1 / z, y0 * SS]], np.float64)
        return cv2.warpAffine(np.asarray(self.bg), M, (W * SS, H * SS), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE).astype(F32)

    # ------------------------------------------------------------ la nieve
    def nieve(self, cam, margen=0.0, wmin=.7):
        g = self.g
        P = cam.pon(g['P'].reshape(-1, 3)).reshape(-1, 4, 3)
        z = P[..., 2]
        a, b = P[..., :2].min(1), P[..., :2].max(1)
        w = g['w'] * cam.f / np.maximum(z.mean(1), .1)
        q = (z.min(1) > .5) & (b[:, 0] > -40 - margen) & (a[:, 0] < W + 40 + margen) & (b[:, 1] > -40 - margen) & (a[:, 1] < H + 40 + margen) & (w > wmin)
        i = np.nonzero(q)[0]
        ap = np.clip(.42 + .02 * z[i].mean(1), .42, .9)                                       # se ve de refilón: la brocha se aplasta
        w = np.clip(w[i] * ap, .9, 64)
        n = len(i)
        co = g['c'][i]
        return dict(P=P[i, :, :2].reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * 4, cnt=np.full(n, 4, np.int32), w0=w.astype(F32), w1=w.astype(F32), c0=co, c1=co, tipo=np.zeros(n, np.uint8), fase=g['fase'][i],
                    sem=g['sem'][i], seco=g['seco'][i], masc=np.zeros(n, np.int8), cual=i)

    @staticmethod
    def umbria(co):
        return mix(co * c_(.40, .46, .66), c_(62, 76, 120), .45)

    def sombras(self, C, R, cam, Vs):
        """la sombra de cada uno es la misma nieve, vuelta a pintar en azul"""
        m = None
        for A, V in Vs:
            k = PI.sombra(cam, V, A.F, LUZ, suelo, 2, 4)
            m = k if m is None else m | k
        if m is None or not m.any():
            return
        P = R['P'].reshape(-1, 4, 2)
        x, y = np.clip((P[..., 0] / 2).astype(int), 0, m.shape[1] - 1), np.clip((P[..., 1] / 2).astype(int), 0, m.shape[0] - 1)
        k = m[y, x]
        q = (k[:, 1] | k[:, 2]) & (R['fase'] >= 2) & (k.sum(1) >= 2)
        S = MO.toma(R, q)
        if not len(S['cnt']):
            return
        # la pincelada se corta donde acaba la sombra
        P, k = S['P'].reshape(-1, 4, 2).copy(), k[q]
        P[:, 0] = np.where(k[:, :1], P[:, 0], .5 * (P[:, 0] + P[:, 1]))
        P[:, 3] = np.where(k[:, 3:], P[:, 3], .5 * (P[:, 2] + P[:, 3]))
        S['P'] = P.reshape(-1, 2)
        S['c0'] = S['c1'] = np.clip(self.umbria(S['c0']) * (1 + .20 * (self.az[R['cual'][q]] - .5))[:, None], 0, 255).astype(F32)
        S['w0'] = S['w1'] = S['w0'] * F32(1.18)
        da(C, S)

    # ------------------------------------------------------------ la cuerda
    def cuerda(self, C, t, cam, sombra=False):
        pts = {i: self.atado(i, t) for i in range(6)}
        rec = []
        for i in range(5):
            a, b = pts[i][0], pts[i + 1][1]
            p = cam.pon(np.array([a, b]))
            if min(p[:, 0]) > W + 60 or max(p[:, 0]) < -60:
                continue
            d = np.linalg.norm(b - a)
            L = 3.62 if d < 3.6 else d + .02
            fl = min(np.sqrt(.375 * d * max(L - d, .01)), .95)
            u = np.linspace(0, 1, 25)[:, None]
            P = a + (b - a) * u
            P[:, 1] -= (fl * 4 * u * (1 - u))[:, 0]
            P[:, 1] = np.maximum(P[:, 1], suelo(P[:, 0], P[:, 2]) + .02)
            rec.append(P)
        for j, P in enumerate(rec):
            if sombra:
                k = P[:, 1] - suelo(P[:, 0], P[:, 2])
                X = P + LUZ * (k / (.60 - .62 * PEND * .6))[:, None]
                X[:, 1] = suelo(X[:, 0], X[:, 2]) + .01
            else:
                X = P
            Q = cam.pon(X)
            if (Q[:, 2] < .4).any():
                q = Q[:, 2] >= .4
                Q = Q[q]
                if len(Q) < 5:
                    continue
            n = (len(Q) - 1) // 2
            S = np.stack([Q[:-2:2, :2], Q[1:-1:2, :2], Q[2::2, :2]], 1)
            w = .0145 * cam.f / Q[1:-1:2, 2]
            sm = (np.arange(n) * 211 + 17 * j).astype(np.uint32)
            if sombra:
                da(C, MO.registro(S, np.maximum(w * 1.1, .9), c_(96, 108, 150), sm, .60))
            else:
                da(C, MO.registro(S + (0, 1), np.maximum(w * 1.35, 1.1), c_(66, 50, 44), sm, .30))
                da(C, MO.registro(S - np.c_[0 * w, w * .30][:, None], np.maximum(w * .72, .7), c_(214, 190, 146), sm + 5, .42))

    # ------------------------------------------------------------ los nombres, escritos en la nieve
    def pie_de(self, i, t):
        if i == 5:
            t = min(t, c(33, 2.6))                                                              # al apartarse la cámara, el último se queda en su sitio
        cam = camara(t)
        x = donde(i, t)
        p = cam.pon(np.array([[x, -x * PEND + .9, 0.0]]))[0]
        return float(np.round(p[0] * 2) / 2) - 520, float(np.round(p[1] * 2) / 2) + 440

    def rotula(self, f, t):
        for q in self.nom:
            f = q.pon(f, t)
        return f

    # ------------------------------------------------------------ cómo se dan
    @staticmethod
    def hora(i):
        """de abajo arriba, primero la mancha y luego el dibujo, cuando la cámara llega"""
        a = c(28 + i) - .66 if i else T0 + .06

        def f(reg):
            n = len(reg['cnt'])
            y = reg['P'].reshape(n, -1, 2)[:, 2, 1]
            return a + .20 * np.clip((960 - y) / 860, 0, 1) + (0, .02, .07, .12, .16, .19, .22, .24, .26, .28)[0] + .035 * np.clip(reg['fase'].astype(float) - 1, 0, 8) + .07 * CA.suerte(reg)
        return f

    def quien(self, t):
        """quiénes caben en el cuadro"""
        cam = camara(t)
        o = []
        for i in range(6):
            if t < c(28 + i) - .66:
                continue
            x = donde(i, t)
            p = cam.pon(np.array([[x, -x * PEND + .9, 0.0]]))[0]
            m = 1.05 * cam.f / max(p[2], .3)
            if p[2] > .4 and -m < p[0] < W + m:
                o.append(i)
        return o

    def grupo(self, C, t, cam, figura=None):
        """los hombres, del más lejano al más cercano, con su cuerda"""
        q = self.quien(t)
        q.sort(key=lambda i: -float(cam.pon(np.array([[donde(i, t), 0.0, 0.0]]))[0, 2]))
        for i in q:
            A = self.andarin(i)
            f = figura or CA.figura
            f(C, A, reloj(i, t), cam, hora=self.hora(i) if t < c(28 + i) + .7 else None, ahora=t, mancha=.62)
        return q

    def cuadro(self, C, t):
        cam = camara(t)
        R = self.nieve(cam)
        da(C, R)
        q = self.quien(t)
        self.cuerda(C, t, cam, True)
        self.sombras(C, R, cam, [(self.andarin(i), self.andarin(i).malla(reloj(i, t))[2]) for i in q if t > c(28 + i) - .40])
        self.grupo(C, t, cam)
        self.cuerda(C, t, cam)
        return C

    # ------------------------------------------------------------ entrar: las banderas se hacen cuerda
    def entra_(self):
        d = np.load(MO.CACHE + 'fin_mosca.npz')
        A = {k: d[k] for k in d.files}
        r = np.random.default_rng(12)
        self.fa = A
        t = T0 + .30                                                                         # con qué cuadro se emparejan
        z, cx, cy = self.ventana(t)
        self.vb = MV.Vista('arista')
        B1 = self.vb.ve(z, cx, cy)
        B2 = self.nieve(camara(t))
        self.ids = (B1['cual'], B2['cual'])
        PA = self.fa['P'].astype(float)
        PB = [MG.estira(R, 5) for R in (B1, B2)]
        fa = dict(c0=self.fa['c0'], w0=self.fa['w0'])
        self.par = [MG.parejas(PA, fa, p, dict(c0=R['c0'], w0=R['w0']), 5 + k, .14, sitio=1.5, luz=.8) for k, (p, R) in enumerate(zip(PB, (B1, B2)))]
        # la cremallera: se abre desde la cuerda hacia fuera
        self.eje = lambda P: (P[:, 0] - 960) * np.sin(np.radians(24)) * -1 + (P[:, 1] - 520) * np.cos(np.radians(24)) * 1.0
        self.az5 = r.random(max(len(B1['cual']), len(B2['cual'])))
        self.lut = [np.full(self.vb.n, -1, np.int64), np.full(len(self.g['w']), -1, np.int64)]
        for l, i in zip(self.lut, self.ids):
            l[i] = np.arange(len(i))

    def entra(self, C, t):
        """cada pincelada de la nieve del paso, a su sitio nuevo: las de encima de la cuerda se las lleva el viento y son el cielo; las de abajo se inclinan y son la cuesta"""
        if not hasattr(self, 'fa'):
            self.entra_()
        A = self.fa
        n = len(A['w0'])
        u = float(t - T0)
        # lo que aún no se ha movido
        PA = A['P'].astype(float)
        ce = PA.mean(1)
        e = np.abs(self.eje(ce)) / 900
        h = .02 + .34 * e
        q = (u < h + .20) & (A['g'] != 2)
        MG.pinta(C, MG.junta(PA[q], dict(tipo=np.zeros(q.sum(), np.uint8), fase=A['fase'][q], sem=A['sem'][q], seco=A['seco'][q], masc=np.zeros(q.sum(), np.int8)), A['w0'][q], A['c0'][q]))
        z, cx, cy = self.ventana(t)
        cam = camara(t)
        for k, R in enumerate((self.vb.ve(z, cx, cy), self.nieve(cam))):
            j = self.lut[k][R['cual']]
            ok = j >= 0
            R = MO.toma(R, ok)
            j = j[ok]
            i = self.par[k][j]
            PB = MG.estira(R, 5)
            cb = PB.mean(1)
            hh = .02 + .34 * np.abs(self.eje(ce[i])) / 900 + .10 * self.az5[j]
            v = np.clip((u - hh) / .46, 0, 1)
            s = v > 0
            if not s.any():
                continue
            v = v[s]
            w = v * v * (3 - 2 * v)
            P = MG.viaje(PA[i[s]], PB[s], w, arco=0)
            f = np.sin(np.pi * v)[:, None, None]
            if k == 0:                                                                       # el viento, hacia la derecha y arriba
                P = P + f * np.array((230.0, -130.0)) * (.4 + self.az5[j[s]])[:, None, None]
            else:
                P = P + f * np.array((-60.0, 95.0)) * (.4 + self.az5[j[s]])[:, None, None]
            B = MO.toma(R, s)
            co = A['c0'][i[s]] + (B['c0'] - A['c0'][i[s]]) * smooth(.25, .85, v)[:, None]
            MG.pinta(C, MG.junta(P, B, A['w0'][i[s]] * (1 - w) + B['w0'] * w, co))
        # la cuerda de banderas: gira, se estira y pierde las banderas
        g = A['g'] == 2
        v = float(suave(0, .42, u))
        if v < 1:
            P = PA[g]
            a, b = np.array((905.0, 505.0)), np.array((560.0, 172.0))
            q0 = camara(T0 + .3).pon(np.array([[-.10, 1.28, .0], [-3.4, 1.28 + 3.3 * PEND, 0.0]]))[:, :2]
            d0, d1 = b - a, q0[1] - q0[0]
            s = ((P - a) @ d0) / (d0 @ d0)
            n0 = np.array((-d0[1], d0[0])) / np.hypot(*d0)
            o = (P - a) @ n0
            n1 = np.array((-d1[1], d1[0])) / np.hypot(*d1)
            ax, dx = a + (q0[0] - a) * v, d0 + (d1 - d0) * v
            nx = n0 + (n1 - n0) * v
            X = ax + s[..., None] * dx + (o * (1 - v))[..., None] * nx
            su = A['w0'][g] > 3.4
            X = X + (np.where(su, 1.0, 0)[:, None, None] * np.array((520.0, -240.0)) * v ** 2 * (1 + .6 * np.sin(np.arange(g.sum()) * 1.7))[:, None, None])
            k = ~su | (v < .85)
            m = g.sum()
            MG.pinta(C, MG.junta(X[k], dict(tipo=np.zeros(m, np.uint8)[k], fase=np.ones(m, np.uint8)[k], sem=A['sem'][g][k], seco=A['seco'][g][k], masc=np.zeros(m, np.int8)[k]), (A['w0'][g] * np.where(su, 1 - .5 * v, 1))[k], A['c0'][g][k]))

    # ------------------------------------------------------------ salir: seis puntos, una cumbre, un monte, un valle
    def sale_(self):
        """el último cuadro de cerca, con todo lo que hay fuera del cuadro, para poder alejarse de él"""
        cam = camara(SALE)
        L = []
        R = self.nieve(cam, 2600, .5)
        L.append(R)
        self.cuerda(L, SALE, cam, True)
        self.sombras(L, R, cam, [(self.andarin(i), self.andarin(i).malla(reloj(i, SALE))[2]) for i in range(6)])
        self.grupo(L, SALE, cam)
        self.cuerda(L, SALE, cam)
        P = np.concatenate([MG.estira(q, 5) for q in L])
        self.zs = dict(P=P, **{k: np.concatenate([np.asarray(q[k]) for q in L]) for k in ('w0', 'c0', 'sem', 'seco', 'fase')})
        self.zs['g'] = np.concatenate([np.full(len(q['cnt']), 0 if j == 0 else 1) for j, q in enumerate(L)])
        a = cam.pon(np.array([[CUMBRE + .35, suelo(CUMBRE + .35, 0.0) + .05, 0.0]]))[0, :2]
        self.zs['a'] = a.astype(float)
        r = np.random.default_rng(8)
        c0 = P.mean(1)
        # los bordes no se acaban de golpe
        self.zs['cae'] = np.clip(np.hypot((c0[:, 0] - 900) / 1.7, c0[:, 1] - 560) / 2600 + .35 * r.random(len(P)), 0, 9)
        self.niv = []
        for n, k in (('tarde', 1.0), ('tarde8', 8.0), ('tarde64', 64.0)):
            R = FO.trazos(n)
            cd = R.pop('cd')
            if 'ca' in R:                                                                       # la escena que sigue empieza con el sol todavía alto
                from esc_sombra import dora
                R['c0'] = R['c1'] = dora(R.pop('ca'), R.pop('ti'))
            v = MV.Vista(R)
            self.niv.append((v, cd, k, r.random(v.n).astype(F32)))
        self._z = True

    def lejos(self, C, t):
        if self._z is None:
            self.sale_()
        a = self.zs['a']
        k = float(suave(SALE, T1 + .02, t)) * .55 + .45 * float(suave(SALE + .06, T1 - .02, t))
        px0 = cam_px()
        s1 = CAM6['z'] * TARDE_PXM / px0                                                         # de la escala de los hombres a la del valle
        s = float(np.exp(np.log(s1) * k))
        fin = np.array((W / 2 + (1200 + (AN64[0] - 1200) / 64 - CAM6['cx']) * CAM6['z'], H / 2 + (346.6 + (AN64[1] - 675) / 64 - CAM6['cy']) * CAM6['z']))
        at = a + (fin - a) * float(suave(.05, .95, k))
        luz = float(suave(SALE + .35, T1 - .05, t))
        C[:] = c_(66, 92, 146) * (1 - luz) + c_(120, 104, 128) * luz
        if t < SALE + .45:
            B = self.cielo(t)
            C[:] = B
        for j, (v, cd, q, az) in enumerate(self.niv):
            z = s * px0 / (TARDE_PXM * q)                                                       # aumento de este nivel
            an = np.array((1200 + (AN64[0] - 1200) / 64, 346.6 + (AN64[1] - 675) / 64)) if q == 1 else (np.array((1200, 675)) + (AN64 - (1200, 675)) * q / 64)
            if z > 26 or z < .03:
                continue
            so = None
            if q == 64:                                                                           # el primero entra a brochazos, de fuera adentro
                so = az * .16 + .22 * (1 - np.clip(np.hypot((v.c[:, 0] - an[0]) / 1.7, v.c[:, 1] - an[1]) / 700, 0, 1)) + SALE + .02 < t
            if j < 2 and z > 5.2:                                                                  # y los de fuera, cuando hacen falta
                so = az < (26 - z) / 20
            if j > 0 and z < 1.25:                                                                 # y se pierde por los bordes antes de que se le vean
                r = np.hypot((v.c[:, 0] - an[0]) / 1.6, v.c[:, 1] - an[1]) / 700
                m = r + .30 * az < .30 + 1.05 * max(z - .30, 0) / .95 if z > .30 else r + .30 * az < .30 * z / .30
                so = m if so is None else so & m
            f = luz
            col = lambda R, cd=cd, v=v: self.color(R, cd, v, f)
            v.pinta(C, z, an[0], an[1], px=at[0], py=at[1], solo=so, tinte=col)
        # lo de cerca, cada vez más chico
        q = self.zs
        w = q['w0'] * s
        lim = .16 + 1.5 * max(s - .02, 0) ** .55
        m = (w > .34) & ((q['g'] == 1) | (q['cae'] < lim))
        P = (q['P'] - a) * s + at
        m &= (P[..., 0].max(1) > -20) & (P[..., 0].min(1) < W + 20) & (P[..., 1].max(1) > -20) & (P[..., 1].min(1) < H + 20)
        if m.any() and s > .004:
            z0 = m.sum()
            co = q['c0'][m]
            co = co * (1 - luz * .55) + (co * .5 + c_(118, 106, 138) * .5) * luz * .55
            MG.pinta(C, MG.junta(P[m], dict(tipo=np.zeros(z0, np.uint8), fase=q['fase'][m], sem=q['sem'][m], seco=q['seco'][m], masc=np.zeros(z0, np.int8)), np.maximum(w[m], .75), co))
        return C

    @staticmethod
    def color(R, cd, v, f):
        i = R['cual']
        a = cd[i]
        return a + (v.R['c0'][i] - a) * f

    def lienzo(self, t):
        if t >= SALE:
            C = np.empty((H * SS, W * SS, 3), F32)
            self.lejos(C, t)
        else:
            u = t - T0
            C = self.cielo(t)
            if u < .94:
                self.entra(C, t)
                L = []
                self.persona_(C, t)
            else:
                self.cuadro(C, t)
        self.car.pon(C, t)
        return C

    def persona_(self, C, t):
        """el primero, que se pinta mientras el suelo llega"""
        cam = camara(t)
        if t > T0 + .40:
            R = self.nieve(cam)
            self.sombras(C, R, cam, [(self.andarin(0), self.andarin(0).malla(reloj(0, t))[2])])
        self.grupo(C, t, cam)
        if t > T0 + .30:
            self.cuerda(C, t, cam)


TARDE_PXM = .1229                                                                          # píxeles por metro en la vista de la tarde


def cam_px():
    cam = camara(SALE)
    x = CUMBRE + .35
    p = cam.pon(np.array([[x, 0, 0], [x, 1.0, 0]]) + (0, float(suelo(x, 0.0)), 0))
    return float(abs(p[0, 1] - p[1, 1]))
