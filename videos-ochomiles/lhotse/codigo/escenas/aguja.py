"""aguja.py — de 33,8 a 49,4 s. La punta de roca donde caben pocas personas. No se mueve: pasan los años, y cambian la luz y quien se apoya en ella.

Tres relevos y ninguno igual: a Kukuczka se lo lleva el viento, trazo a trazo; a Messner lo alcanza la sombra, y de su silueta sale otro; y con
la misma pintura de Wielicki, puesta de otra manera, se hace Mauduit. Ella no se borra: sus trazos se vuelven piedra y se quedan en la aguja.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cv2
import numpy as np

import guion as GU
import horizonte as HO
import motor as MO
import muro
import piel as PI
import raster as RA
from base import F32, lum, smooth
from escenas.fila import tiempos
from escenas.ladera import suave
from pintor import dibuja

W, H, SS, U = MO.W, MO.H, MO.SS, MO.U
c_ = MO.c_
G = MO.CACHE + 'gente/'
A = GU.AGUJA
SE_VA = 48.86                                                                            # cuándo empieza a irse la última persona: se queda la roca
EXPO = 1.12
CAMS = [((-.42, 1.00, 2.30), (.12, 1.13, 0), 43), ((-.30, 1.05, 2.62), (.16, 1.27, 0), 46), ((-.46, 1.02, 2.42), (.14, 1.24, 0), 45), ((-.40, .72, 2.42), (.12, .82, 0), 45)]      # las de cumbre4.py
BASE = dict(ojo=(-.38, .95, 2.52), mira=(.14, 1.08, 0), lente=29)

#         t,  ojo, mira, lente. Dentro de cada año la cámara respira; de uno a otro, cruza
VIAJE = [(A[0], (-.62, 1.02, 2.10), (.16, 1.10, 0), 41), (34.7, (-.46, 1.00, 2.28), (.13, 1.12, 0), 42.5), (37.2, (-.37, 1.00, 2.24), (.11, 1.15, 0), 44),
         (38.5, (-.27, 1.04, 2.66), (.17, 1.26, 0), 45), (41.1, (-.36, 1.06, 2.56), (.14, 1.28, 0), 46.5),
         (42.5, (-.44, 1.02, 2.47), (.15, 1.23, 0), 44), (45.1, (-.50, 1.02, 2.34), (.13, 1.25, 0), 45.5),
         (46.4, (-.38, .73, 2.47), (.13, .81, 0), 44), (49.4, (-.44, .71, 2.33), (.10, .84, 0), 46)]


def rumbo_roca(cam, d):
    """por dónde corren los estratos en la pantalla; en la nieve, hacia donde la peina el viento"""
    c = RA.CamaraB(cam.W // 4, cam.H // 4, cam.o, cam.mira, cam.lente, cam.corr)
    V, F = d['V'], d['F']
    Z, T = RA.traza(c, V, F)
    n = RA.normales_t(V, F)
    e = np.where((np.arange(len(F)) < int(d['roca']))[:, None], np.cross(d['buza'][None], n), np.cross(np.cross(n, (1.0, .1, .25)), n))
    e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-6)
    p = V[F].mean(1)
    a, b = cam.pon(p), cam.pon(p + e * .02)
    v = b[:, :2] - a[:, :2]
    v = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
    m = T >= 0
    X, Y = np.where(m, (v[T, 0] ** 2 - v[T, 1] ** 2), 0).astype(F32), np.where(m, 2 * v[T, 0] * v[T, 1], 0).astype(F32)      # ángulo doble: una dirección no tiene punta
    X, Y = cv2.GaussianBlur(X, (0, 0), 3), cv2.GaussianBlur(Y, (0, 0), 3)
    return cv2.resize(.5 * np.arctan2(Y, X), (cam.W, cam.H), interpolation=cv2.INTER_NEAREST).astype(F32)


class Piedra:
    """la aguja y la cresta: las mismas pinceladas los cuatro años; el color de cada una cambia cuando le llega la hora"""

    def __init__(self):
        ru = G + 'cima_roca_t.npz'
        d = np.load(G + 'cima_roca.npz')
        if not os.path.exists(ru):
            cam = RA.CamaraB(W, H, BASE['ojo'], BASE['mira'], BASE['lente'])
            muro.pinta(G + 'cima_roca.exr', cam, d['V'], d['F'], ru, rumbo_roca(cam, d), manos=((40, 90, None), (22, 74, 15), (12, 60, 14), (6.6, 52, 16), (3.7, 44, 21)), expo=EXPO, largo=5.0)
        self.tapa = d['Vb'], d['Fb']
        self.m = []
        for k in range(4):
            o, mi, l = CAMS[k]
            cl = [(t, q) for t, q in tiempos(f'cima{k}_??.??_r.exr')]
            self.m.append(muro.Muro(ru, [(t, q, RA.CamaraB(W, H, o, mi, l)) for t, q in cl], expo=EXPO, blando=2.2, k=.92, h=(54, 10), hondo=((46, 42, 58), (44, 46, 64), (38, 32, 56), (52, 54, 70))[k]))
        self.med = self.m[0].d['Q'][:, 2]

    def en(self, t, cam, cuando):
        """cuando[k]: a qué hora le llega a cada trazo la luz del año k"""
        r = self.m[0].en(t, cam)
        c = self.m[0].color(t)
        for k in (1, 2, 3):
            if t > cuando[k].min():
                c = c + (self.m[k].color(t) - c) * np.clip((t - cuando[k]) / .14, 0, 1)[:, None]
        r['c0'] = r['c1'] = np.clip(c, 0, 252).astype(F32)
        return r


class Aguja(MO.Escena):
    nombre = 'aguja'

    def __init__(self, solo=None):
        super().__init__()
        self.piedra = Piedra()
        self.sk = {}
        self.gente = {}
        self.f = suave([q[0] for q in VIAJE], np.array([np.r_[q[1], q[2], q[3]] for q in VIAJE]))
        r = np.random.default_rng(4)
        n = len(self.piedra.med)
        self.rz = r.random(n)
        niv = np.array((0, 0, .06, .12, .18, .22))[self.piedra.m[0].d['niv']]
        c = lambda t: self.cam(t).pon(self.piedra.med)
        a = c(A[0])
        self.np = A[0] + .02 + .42 * np.clip(np.hypot(a[:, 0] - .80 * W, a[:, 1] - .40 * H) / W, 0, 1) + niv + .06 * self.rz      # la silueta oscura de antes se llena de estratos
        b, d, e = c(A[1]), c(A[2]), c(A[3])
        self.cuando = {1: A[1] - .22 + .55 * np.clip(b[:, 0] / W, 0, 1.2) + .12 * self.rz, 2: A[2] - .42 + .75 * np.clip(d[:, 1] / H, 0, 1.1) + .12 * self.rz, 3: A[3] - .10 + .70 * np.clip(1 - e[:, 0] / W, 0, 1.2) + .12 * self.rz}

    def cam(self, t):
        v = self.f(t)
        return RA.CamaraB(W, H, v[:3], v[3:6], float(v[6]))

    def quien(self, k):
        if k not in self.gente:
            for j in [j for j in self.gente if abs(j - k) > 1]:
                del self.gente[j]
            ks = [t for t, _ in tiempos(f'cima{k}_??.??_t.npz')]
            de = [(t, q[:-4]) for t, q in tiempos(f'cima{k}_??.??.npz')]
            g = PI.carga([f'{G}cima{k}_{t:05.2f}' for t in ks], ks, de if len(de) > len(ks) else None)
            g.imprime, g.tapa = True, self.piedra.tapa
            if k == 2:                                                                # el forro, de lana gris azulada: en rojo parecía el pecho descubierto
                es = np.array([n[0].split('.')[0] == 'forro' for n in g.noms])
                for z in g.S:
                    q = es[g.I[z['tri'][:, 2]]]
                    z['col'][q] = (lum(z['col'][q])[:, None] * c_(.62, .74, .98) * .92).astype(F32)
                self.deshiela(g)
                g.vira()
            self.gente[k] = g
        return self.gente[k]

    @staticmethod
    def deshiela(g):
        """la escarcha del bigote, a esta distancia, parecía pintura de labios: se queda en unas hebras sueltas"""
        nom = [n[0] for n in g.noms]
        boca, piel = np.unique(g.F[g.I == nom.index('teeth_base')]), nom.index('piel')
        a = np.random.default_rng(88)
        for V, z in zip(g.V, g.S):
            tri, c = z['tri'][:, 2], z['col']
            p = (V[g.F[tri]] * z['bar'][:, 2][..., None]).sum(1)
            cerca = (g.I[tri] == piel) & (np.linalg.norm(p - V[boca].mean(0), axis=1) < .055)
            fria = cerca * smooth(.74, .96, c[:, 2] / np.maximum(c[:, 0], 1))
            pelo = np.median(c[cerca & (lum(c) < 60)], 0) * a.uniform(.80, 1.30, (len(c), 1))
            hebra = (a.random((len(c), 1)) < .10) * .55
            c = c + (pelo + (c_(118, 110, 122) - pelo) * hebra - c) * fria[:, None]
            di = g.I[tri] == nom.index('teeth_base')                                      # y los dientes, en penumbra
            c[di] = lum(c[di])[:, None] * c_(.52, .45, .43)
            z['col'] = c.astype(F32)

    # ------------------------------------------------------------ el cielo de cada año
    def cielo(self, k):
        if k not in self.sk:
            for j in [j for j in self.sk if j < k - 1]:
                del self.sk[j]
            r = HO.pinta(k)
            q = MO.centro(MU_pon(self.cam(A[k]), r))
            x, y = q[:, 0] / W, q[:, 1] / H
            z = np.random.default_rng(30 + k).random(len(x))
            nv = np.array((0, .10, .20, .27, .33))[np.clip(r['fase'].astype(int) - 1, 0, 4)]
            n = [A[0] - .02 + .42 * np.clip(np.hypot(x - .74, (y - .35) * .6), 0, 1.3),                                      # crece desde quien había
                 A[1] - .32 + .62 * np.clip(x + .16 * np.sin(7 * y + 1), -.1, 1.3),                                          # llega con el viento
                 A[2] - .50 + .78 * np.clip(y + .10 * np.sin(5 * x), -.1, 1.2),                                              # la noche baja
                 A[3] - .16 + .62 * np.clip(np.hypot(x - .98, (y - .50) * .75), 0, 1.4)][k]                                  # sale de detrás de la piedra
            self.sk[k] = r, n + nv + .10 * z
        return self.sk[k]

    def pinta_cielo(self, C, k, t, cam, cuales=None, n=None):
        r, n = self.cielo(k) if n is None else (self.cielo(k)[0], n)
        q = np.nonzero(n <= t if cuales is None else (n <= t) & cuales)[0]
        if not len(q):
            return
        s = MU_pon(cam, r)
        c = MO.centro(s)[q]
        m = (c[:, 0] > -120) & (c[:, 0] < W + 120) & (c[:, 1] > -120) & (c[:, 1] < H + 120)
        q = q[m]
        dibuja(C, MO.toma(s, q), 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - np.clip((t - n[q]) / .17, 0, 1)) ** 1.6).astype(F32))

    # ------------------------------------------------------------ relevos
    def lienzo(self, t):
        k = min(3, max(j for j in range(4) if A[j] <= t + 1e-6))
        cam = self.cam(t)
        C = self.C.copy()
        if k + 1 < 4 and t > A[k + 1] - .55:
            return self.relevo(C, t, cam, k)
        if k and t < A[k] + 1.15:
            return self.relevo(C, t, cam, k - 1)
        self.pinta_cielo(C, k, t, cam)
        self.pinta_piedra(C, t, cam)
        if t > SE_VA:
            return self.queda(C, t, cam)
        if k == 0 and t < A[0] + 1.5:
            self.persona(C, 0, t, cam, lambda x, y, n, z, g: t > A[0] + .32 + .52 * np.clip(1 - y / H, 0, 1) + .055 * n + .10 * z)
        else:
            self.persona(C, k, t, cam)
        return C

    def pinta_piedra(self, C, t, cam):
        r = self.piedra.en(t, cam, self.cuando)
        q = np.nonzero(self.np <= t)[0]
        dibuja(C, MO.toma(r, q), 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - np.clip((t - self.np[q]) / .15, 0, 1)) ** 1.6).astype(F32))

    def persona(self, C, k, t, cam, nace=None):
        r, V, Z = self.quien(k).en(t, cam)
        ya = True
        if nace is not None:
            c = MO.centro(r)
            ya = nace(c[:, 0], c[:, 1], r['fase'], _azar(r['id']), r['quien'])
            if not ya.all():
                r = MO.toma(r, np.nonzero(ya)[0])
        if np.all(ya):
            self.quien(k).mancha(C, r)
        dibuja(C, r, 0, len(r['cnt']), MO.diente(), SS, U)
        return r

    def relevo(self, C, t, cam, k):
        return (self.viento, self.sombra, self.misma)[k](C, t, cam)

    def viento(self, C, t, cam):
        """el aire de octubre despega a uno, pincelada a pincelada, y con él llega el siguiente"""
        self.pinta_cielo(C, 0, t, cam)
        self.pinta_cielo(C, 1, t, cam)
        self.pinta_piedra(C, t, cam)
        r, *_ = self.quien(0).en(min(t, A[1] + .6), cam)
        P = r['P'].reshape(-1, 5, 2)
        z = _azar(r['id'])
        x = P[:, 2, 0]
        td = A[1] - .34 + .44 * np.clip((x - .52 * W) / (.42 * W), 0, 1) + .20 * z
        u = np.clip((t - td) / (.50 + .25 * z), 0, 1)
        if (u < 1).any():
            q = u < 1
            r0 = MO.toma(r, np.nonzero(u <= 0)[0])
            if (u <= 0).all():
                self.quien(0).mancha(C, r)
            dibuja(C, r0, 0, len(r0['cnt']), MO.diente(), SS, U)
            self._vuela(C, r, P, u, np.nonzero(q & (u > 0))[0], z, 1)
        r, *_ = self.quien(1).en(t, cam)
        P = r['P'].reshape(-1, 5, 2)
        z = _azar(r['id'] + 5)
        tl = A[1] + .22 + .38 * np.clip((P[:, 2, 0] - .42 * W) / (.45 * W), 0, 1) + .05 * r['fase'] + .16 * z                 # a qué hora se posa cada uno
        u = np.clip((tl - t) / .46, 0, 1)
        if (u <= 0).all():
            self.quien(1).mancha(C, r)
        q = np.nonzero(u < 1)[0]
        a = q[u[q] <= 0]
        self._vuela(C, r, P, u, q[u[q] > 0], z, -1)
        dibuja(C, MO.toma(r, a), 0, len(a), MO.diente(), SS, U)
        return C

    def _vuela(self, C, r, P, u, q, z, sentido):
        """las pinceladas q, llevadas por el viento: se estiran, suben un poco y se secan"""
        if not len(q):
            return
        u, z = u[q], z[q]
        e = u ** 1.9
        s = np.linspace(-1, 1, 5)[None]
        X = P[q].copy()
        me = X[:, 2:3]
        an = 70 * (.4 + .9 * z)
        ho = np.stack([s * an[:, None] * (.3 + 1.7 * u[:, None]), 9 * np.sin(s * 1.5 + 9 * z[:, None]) * u[:, None]], -1)                            # la pincelada, tumbada en el aire
        g = np.clip(u * 2.6, 0, 1)[:, None, None]
        X = X * (1 - g) + (me + ho) * g
        X[..., 0] += sentido * (e * (900 + 900 * z))[:, None]
        X[..., 1] += (-e * (150 + 160 * z) * sentido + 40 * np.sin(5 * u + 12 * z) * u)[:, None]
        o = MO.toma(r, q)
        o['P'] = X.reshape(-1, 2).astype(F32)
        o['w0'] = o['w1'] = (o['w0'] * (1 - .55 * u)).astype(F32)
        o['seco'] = np.clip(o['seco'] + .75 * u, 0, .97).astype(F32)
        dibuja(C, o, 0, len(q), MO.diente(), SS, U)

    def sombra(self, C, t, cam):
        """el sol se va y del que estaba queda la silueta; de la silueta sale otro, y el cielo recorta lo que sobra"""
        self.pinta_cielo(C, 1, t, cam)
        r, V, Z = self.quien(1).en(min(t, A[2] + .6), cam)
        sk, n = self.cielo(2)
        c = MO.centro(MU_pon(cam, sk))
        m = cv2.dilate(self.quien(1).debajo[0].astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
        i, j = np.clip(c[:, 1] / 2, 0, m.shape[0] - 1).astype(int), np.clip(c[:, 0] / 2, 0, m.shape[1] - 1).astype(int)
        den = m[i, j]
        self.pinta_cielo(C, 2, t, cam, ~den)
        self.pinta_piedra(C, t, cam)
        y = MO.centro(r)[:, 1] / H
        z = _azar(r['id'])
        os_ = np.clip((t - (A[2] - .52 + .42 * (1 - y) + .10 * z)) / .22, 0, 1)[:, None]                     # la sombra sube desde los pies
        r['c0'] = r['c1'] = (r['c0'] + (c_(26, 26, 46) * (.75 + .5 * z[:, None]) - r['c0']) * .94 * os_).astype(F32)
        va = t > A[2] + .34 + .48 * y + .20 * z + .25 * smooth(.78, .95, y)                                                            # y luego se deshace, ya oscura
        if not va.any():
            self.quien(1).mancha(C, r)
        q = np.nonzero(~va)[0]
        dibuja(C, MO.toma(r, q), 0, len(q), MO.diente(), SS, U)
        roca = RA.traza(RA.CamaraB(W // 2, H // 2, cam.o, cam.mira, cam.lente, cam.corr), *self.piedra.tapa)[1] >= 0
        # el cielo recorta la silueta; y detrás se vuelven a dar los demás trazos, y la roca, para que al acabar todo esté en su orden y nada salte
        self.pinta_cielo(C, 2, t, cam, ~roca[i, j], np.where(den, np.minimum(n + .62, A[2] + .97), A[2] + .62 + .36 * _azar(np.arange(len(n)) * 5 + 2)))
        if t > A[2] + .40:
            r = self.piedra.en(t, cam, self.cuando)
            n = A[2] + .40 + .42 * np.clip(MO.centro(r)[:, 1] / H, 0, 1) + .16 * self.rz
            q = np.nonzero(n <= t)[0]
            dibuja(C, MO.toma(r, q), 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - np.clip((t - n[q]) / .15, 0, 1)) ** 1.6).astype(F32))
        self.persona(C, 2, t, cam, None if t > A[2] + 1.1 else self._luz(t))
        return C

    def _luz(self, t):
        """el último sol lo encuentra de la cabeza a los pies"""
        return lambda x, y, n, z, g: t > A[2] + .10 + .44 * np.clip(y / H, 0, 1) + .055 * n + .14 * z

    def misma(self, C, t, cam):
        """la misma pintura, puesta de otra manera"""
        self.pinta_cielo(C, 2, t, cam)
        self.pinta_cielo(C, 3, t, cam)
        self.pinta_piedra(C, t, cam)
        a, *_ = self.quien(2).en(min(t, A[3] + .6), cam)
        b, *_ = self.quien(3).en(max(t, A[3]), cam)
        Pa, Pb = a['P'].reshape(-1, 5, 2), b['P'].reshape(-1, 5, 2)
        na, nb = len(Pa), len(Pb)
        # cada trazo de ella sale de uno de él: el que ocupa el mismo puesto, de abajo arriba y de lado a lado
        f = lambda P, n: np.lexsort((P[:, 2, 0] + 90 * _azar(np.arange(len(P))), n, np.floor(P[:, 2, 1] / 60)))
        ia, ib = f(Pa, a['fase']), f(Pb, b['fase'])
        de = np.empty(nb, np.int64)
        de[ib] = ia[np.minimum((np.arange(nb) * na / nb).astype(int), na - 1)]
        z = _azar(b['id'])
        yb = Pb[:, 2, 1] / H
        ts = A[3] - .24 + .40 * np.clip(1.05 - yb, 0, 1) + .22 * z                                      # lo de abajo se recoloca antes
        u = np.clip((t - ts) / .62, 0, 1)
        if (u <= 0).all():
            self.quien(2).mancha(C, a)
            dibuja(C, a, 0, na, MO.diente(), SS, U)
            return C
        if (u >= 1).all():
            self.quien(3).mancha(C, b)
            dibuja(C, b, 0, nb, MO.diente(), SS, U)
            return C
        # los de él que aún no se han ido
        sale = np.full(na, 9e9)
        np.minimum.at(sale, de, ts)
        q = np.nonzero(sale > t)[0]
        dibuja(C, MO.toma(a, q), 0, len(q), MO.diente(), SS, U)
        q = np.nonzero(u > 0)[0]
        q = q[np.argsort(u[q] >= 1, kind='stable')]
        e = u[q] * u[q] * (3 - 2 * u[q])
        X0, X1 = Pa[de[q]], Pb[q]
        X0 = np.where((((X0[:, 4] - X0[:, 0]) * (X1[:, 4] - X1[:, 0])).sum(1) < 0)[:, None, None], X0[:, ::-1], X0)
        X = X0 + (X1 - X0) * e[:, None, None]
        d = X1[:, 2] - X0[:, 2]
        X = X + (np.stack([d[:, 1], -d[:, 0]], -1) * (.30 * np.sin(np.pi * e) * np.where(z[q] > .5, 1, -1) * (.4 + z[q]))[:, None])[:, None]      # no van en línea recta
        o = MO.toma(b, q)
        o['P'] = X.reshape(-1, 2).astype(F32)
        o['w0'] = o['w1'] = (a['w0'][de[q]] * (1 - e) + b['w0'][q] * e).astype(F32)
        o['c0'] = o['c1'] = (a['c0'][de[q]] * (1 - e[:, None]) + b['c0'][q] * e[:, None] + 34 * np.sin(np.pi * e)[:, None] * c_(1, .92, .74)).clip(0, 252).astype(F32)
        dibuja(C, o, 0, len(q), MO.diente(), SS, U)
        return C

    def queda(self, C, t, cam):
        """la gente pasa y la roca se queda: sus pinceladas se van a la piedra que está tocando"""
        r, *_ = self.quien(3).en(t, cam)
        P = r['P'].reshape(-1, 5, 2)
        z = _azar(r['id'])
        s = self.piedra.en(t, cam, self.cuando)
        c = MO.centro(s)
        q = np.nonzero((c[:, 0] > .60 * W) & (c[:, 0] < W + 40) & (c[:, 1] > 0) & (c[:, 1] < H) & (s['fase'] > 1))[0]
        a = np.empty(len(P), np.int64)
        for i, j in zip(np.array_split(np.argsort(P[:, 2, 1]), 24), np.array_split(q[np.argsort(c[q, 1])], 24)):     # cada altura va a su altura, y en el mismo orden de izquierda a derecha
            i, j = i[np.argsort(P[i, 2, 0])], j[np.argsort(c[j, 0])]
            a[i] = j[(np.arange(len(i)) * len(j) / len(i)).astype(int)]
        ts = SE_VA + .05 * z                                                                             # de un solo gesto, toda la figura: nadie se deshace por partes
        u = np.clip((t - ts) / .40, 0, 1)
        if (u <= 0).all():
            self.quien(3).mancha(C, r)
        q = np.nonzero(u < 1)[0]
        if not len(q):
            return C
        e = smooth(SE_VA, SE_VA + .40, t)
        S = s['P'].reshape(-1, 5, 2)[a[q]]
        X = P[q]
        S = np.where((((X[:, 4] - X[:, 0]) * (S[:, 4] - S[:, 0])).sum(1) < 0)[:, None, None], S[:, ::-1], S)
        o = MO.toma(r, q)
        d = s['P'].reshape(-1, 5, 2)[a][:, 2] - P[:, 2]
        y = P[:, 2, 1] / H
        d = np.stack([np.polyval(np.polyfit(y, d[:, k], 2), y[q]) for k in (0, 1)], -1)                 # lo que se corre cada altura
        f = smooth(.34, 1, u[q])[:, None, None]                                                         # primero se arrima entera; luego cada pincelada busca su sitio
        X = X + d[:, None] * e + (S - X - d[:, None]) * f
        o['P'] = X.reshape(-1, 2).astype(F32)
        o['w0'] = o['w1'] = (r['w0'][q] * (1 - f[:, 0, 0]) + np.minimum(s['w0'][a[q]], 22) * f[:, 0, 0]).astype(F32)
        v = smooth(.04, .52, u[q])[:, None]                                                          # el color de la piedra llega antes que el sitio
        o['c0'] = o['c1'] = (r['c0'][q] * (1 - v) + s['c0'][a[q]] * v).astype(F32)
        dibuja(C, o, 0, len(q), MO.diente(), SS, U)
        return C

    def fuerza(self, t):
        a = [dict(tiza=(.50, .40, .30), hueco=.70, borde=.85, tono=.45), dict(tiza=(.56, .46, .38), hueco=.72, borde=.85, tono=.42), dict(tiza=(.34, .28, .24), hueco=.78, borde=.9, tono=.35), dict(tiza=(.58, .48, .38), hueco=.68, borde=.85, tono=.5)]
        k = min(3, max(j for j in range(4) if A[j] <= max(t, A[0])))
        u = float(smooth(A[k] - .0, A[k] + .7, t)) if k else 1.0
        x, y = a[max(k - 1, 0)], a[k]
        return {q: tuple(i + (j - i) * u for i, j in zip(x[q], y[q])) if isinstance(x[q], tuple) else x[q] + (y[q] - x[q]) * u for q in x}


def _azar(i):
    """un número fijo entre 0 y 1 para cada trazo"""
    return ((np.asarray(i, np.int64) * 2654435761) % 4294967296 / 4294967296.0).astype(F32)


def MU_pon(cam, r):
    import mundo as MU
    return MU.pon_cielo(HO.Camara(cam), r)


if __name__ == '__main__':
    import time
    import letras
    VER = os.environ.get('LHOTSE_VER', MO.SALIDA)
    e = Aguja()
    e.empieza(MO.lee_base('aguja', (30, 32, 46)))
    tira = []
    for t in [float(x) for x in sys.argv[1].split(',')]:
        a = time.time()
        im = letras.pon(MO.acaba(MO.reduce2(e.lienzo(t)), **e.fuerza(t)), t)
        im = np.clip(im, 0, 255)[..., ::-1].astype(np.uint8)
        cv2.imwrite(f'{VER}/aguja_{t:05.2f}.jpg', im, [1, 92])
        tira.append(cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
        print(t, f'{time.time() - a:.1f} s', flush=True)
    tira += [tira[0] * 0] * (-len(tira) % 2)
    cv2.imwrite(f'{VER}/aguja_tira.jpg', np.vstack([np.hstack(tira[i:i + 2]) for i in range(0, len(tira), 2)]), [1, 90])
