"""sur.py — de 54,6 a 78 s. El lado de atrás. La nieve que levantaron los esquís cae por la otra cara y quien mira cae con ella: 3 200 metros.
Abajo se da un solo toque de rojo en mitad de la pared; de cerca, es alguien que sube. Cuando se rompe la cuerda no se ve romperse nada: el pincel
sigue pintando pared, y la pared lo tapa. Queda un trazo rojo. Un año después pasan junto a él dos personas, y acaban lo que faltaba.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cv2
import numpy as np

import cara_sur as CS
import guion as GU
import motor as MO
import mundo as MU
import piel as PI
from base import F32, lum, mix, smooth
from escenas.fila import tiempos
from pintor import dibuja

W, H, SS, U = MO.W, MO.H, MO.SS, MO.U
c_ = MO.c_
G = MO.CACHE + 'gente/'
CICLO = 2.6
FASE = 64.35 - 1.212                                                                    # el piolet derecho pega en 64,35; el izquierdo, en 65,65
CUERDA, PAREJA = GU.CUERDA, GU.PAREJA
ROZA = (62.35, 63.05), (77.15, 77.95)                      # al caer hacia él y al subir hacia la cumbre se pasa rozando una arista
VUELVE = GU.c(26.75)                                        # 69,55 s: entra la trompa, y con ella el trazo rojo
ROJO = c_(176, 50, 34)
AL_SOL, VELO, FRIA = c_(252, 247, 236), c_(204, 214, 232), c_(140, 160, 204)


def azar(i):
    return ((np.asarray(i, np.int64) * 2654435761) % 4294967296 / 4294967296.0).astype(F32)


def mechones(r, ancho=24.0):
    """un brochazo de más de un palmo, abierto en mechones: cada uno con su carga de pintura y su propio final"""
    if not len(r['cnt']):
        return r
    P = r['P'].reshape(len(r['cnt']), -1, 2)
    n = np.clip(np.ceil(r['w0'] / ancho), 1, 9).astype(int)
    i = np.repeat(np.arange(len(n)), n)
    j = np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n)
    T = np.gradient(P, axis=1)
    T /= np.maximum(np.linalg.norm(T, axis=2, keepdims=True), 1e-3)
    z, y = azar(r['id'][i].astype(np.int64) * 13 + 7 * j), azar(r['id'][i].astype(np.int64) * 29 + 11 * j + 5)
    varios = n[i] > 1
    o = MO.toma(r, i)
    la = np.stack([-T[..., 1], T[..., 0]], -1)[i] * (((j + .5) / n[i] - .5) * r['w0'][i])[:, None, None]
    o['P'] = (P[i] + la + T[i] * ((y - .5) * varios * 1.1 * r['w0'][i])[:, None, None]).reshape(-1, 2).astype(F32)
    o['w0'] = o['w1'] = (r['w0'][i] / n[i] * np.where(varios, 1.35, 1)).astype(F32)
    o['c0'] = o['c1'] = np.clip(r['c0'][i] * (1 + .34 * (z - .5) * varios)[:, None] + (y - .5)[:, None] * varios[:, None] * c_(7, 1, -8), 0, 252).astype(F32)
    o['sem'] = (r['sem'][i].astype(np.int64) + 7919 * j).astype(np.uint32)
    return o


class Nieve:
    """la que cae con nosotros: cada pincelada va un poco más despacio que quien mira, así que pasa hacia arriba"""

    def __init__(self, t0, seed=54, n=5200):
        r = np.random.default_rng(seed)
        self.a = np.where(r.random(n) < .45, r.uniform(-6, 34, n), r.uniform(10, 225, n))     # a cuánta distancia por delante, en el sentido de la caída
        g, ra = r.uniform(0, 2 * np.pi, n), 1.6 + 30 * r.random(n) ** .8
        self.x, self.y = ra * np.cos(g), ra * np.sin(g)
        self.w = r.uniform(.03, .22, n) * (1 + 2.2 * (r.random(n) < .16))
        self.l, self.z = r.uniform(.6, 1.6, n), r.random(n)
        self.v = r.uniform(.8, 1.25, n)
        self.sem = r.integers(0, 2 ** 31, n).astype(np.uint32)
        self.t0 = t0
        ts = np.arange(t0 - .1, 57.6, 1 / 120)
        p = np.array([CS.vista(max(t, t0))[0].o for t in ts])
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        self.ts, self.s = ts, d / d[-1]
        v = np.gradient(p, axis=0)
        v[:14] = v[14]
        v = np.stack([np.convolve(np.pad(v[:, k], 30, 'edge'), np.ones(61) / 61, 'valid') for k in range(3)], 1)
        self.d = v / np.linalg.norm(v, axis=1, keepdims=True)
        self.ds = np.gradient(self.s, ts)

    def en(self, t, o):
        k = lambda a: np.array([np.interp(t, self.ts, a[:, j]) for j in range(a.shape[1])]) if a.ndim > 1 else float(np.interp(t, self.ts, a))
        s, ds, d = k(self.s), k(self.ds), k(self.d)
        d /= np.linalg.norm(d)
        e = np.cross(d, (0, 1.0, 0))
        e /= np.linalg.norm(e)
        f = np.cross(d, e)
        a = self.a - 250 * s * self.v - 5.0 * (t - self.t0) * self.v
        L = (.7 + 7.5 * ds) * self.l
        q = np.linspace(-.5, .5, 5)[None]
        X = o.o + (a[:, None] + L[:, None] * q)[..., None] * d + self.x[:, None, None] * e + self.y[:, None, None] * f
        P, z = o.pon(X)
        zz = z.min(1)
        w = self.w * o.f / np.maximum(zz, .5) * smooth(57.4, 56.3, t - .5 * (self.z - .5))
        ok = (zz > 1.3) & (w > .8) & (w < 260) & (np.abs(P[:, 2, 0] - W / 2) < W * .8) & (np.abs(P[:, 2, 1] - H / 2) < H * .9)
        i = np.nonzero(ok)[0]
        if not len(i):
            return None
        i = i[np.argsort(-z[i, 2])]
        so = float(smooth(55.7, 54.7, t))                                                       # arriba, al sol; dentro de la sombra de la montaña, azul
        c = mix(AL_SOL, VELO, np.clip(self.z[i] * 1.6, 0, 1)[:, None]) * so + mix(c_(176, 192, 224), c_(112, 132, 180), self.z[i][:, None]) * (1 - so)
        w = np.clip(w[i], 1, 84)
        g = MO.registro(P[i], w, c, self.sem[i], .50 + .34 * smooth(7, 46, w))
        g['w0'], g['w1'] = np.where(self.z[i] < .7, .34 * w, w).astype(F32), np.where(self.z[i] < .7, w, .4 * w).astype(F32)
        return g


class Sur(MO.Escena):
    nombre = 'sur'

    def __init__(self, solo=None):
        super().__init__()
        self.ca = CS.Cara()
        self.nieve = Nieve(self.t0)
        self.g = self.quien()
        self.horas()
        self.xr, self.br = .02, .62
        self.rojo_()

    # ------------------------------------------------------------ quién sube
    @staticmethod
    def quien():
        """el ciclo de dos piolets y dos pies, cerrado sobre sí mismo"""
        ks = [t for t, _ in tiempos('trepa_??.??_t.npz')]
        de = [(t, q[:-4]) for t, q in tiempos('trepa_??.??.npz')]
        ex = lambda q: round(q / (CICLO / 24)) * CICLO / 24                                       # los nombres llevan dos decimales
        d = [(ex(t), q) for t, q in de]
        d = [(d[-1][0] - CICLO, d[-1][1])] + d + [(CICLO, d[0][1]), (d[1][0] + CICLO, d[1][1])]
        g = PI.carga([f'{G}trepa_{t:05.2f}' for t in ks] + [f'{G}trepa_{ks[0]:05.2f}'], [ex(t) for t in ks] + [CICLO], d)
        g.imprime = True
        g.pz = np.array([q[1] not in (0, 20) for q in g.noms])
        n = np.array([q[0].split('.')[0] for q in g.noms])
        g.arr, g.aba = np.isin(n, ('anorak', 'cuello')), np.isin(n, ('pantalon',))
        g.moc, g.cas = np.array([x.startswith(('mochila', 'bulto', 'tapa', 'saco')) for x in n]), np.isin(n, ('casco',))
        return g

    # quién, x, pared arriba en el instante de referencia, instante, desfase del ciclo
    PEDRO = {'jurek': (.0, .25, CUERDA, 0.0), 'bershov': (1.25, 2.45, 75.4, .0), 'karataev': (-.50, -1.30, 75.4, 1.3)}

    def sitio(self, q, t):
        """dónde está (ejes del sitio) y en qué momento del ciclo"""
        x, b, tr, de = self.PEDRO[q]
        if q == 'jurek':
            t = min(t, CUERDA + .06)                                                             # el último golpe; después, nada se mueve
        return CS.en_pared(x, b + CS.SUBE * (t - tr)), (t - FASE + de) % CICLO

    ROPA = dict(bershov=(c_(50, 74, 128), c_(36, 42, 64), c_(148, 130, 98), c_(190, 134, 74)), karataev=(c_(180, 138, 74), c_(60, 58, 70), c_(76, 92, 88), c_(196, 200, 206)))

    def viste(self, r, q):
        """la misma figura, con otra ropa: cada pincelada guarda su luz y cambia de color"""
        if q not in self.ROPA:
            return r
        g, p = self.g, r['pieza']
        c, l = r['c0'].copy(), lum(r['c0'])
        for m, a in zip((g.arr, g.aba, g.moc, g.cas), self.ROPA[q]):
            k = m[p]
            if k.any():
                c[k] = np.clip(a * (l[k] / max(float(np.median(l[k])), 1))[:, None] ** .9, 0, 250)
        r['c0'] = r['c1'] = c.astype(F32)
        return r

    # ------------------------------------------------------------ cuándo nace cada trazo
    def horas(self):
        """la pared se pinta detrás de la nieve, en lo que tarda en abrirse"""
        o, _ = CS.vista(self.t0 + .28)
        r = np.random.default_rng(3200)
        self.nace = {}
        for h in (self.ca.g, self.ca.h):
            P, z = o.pon(h['Q'][:, 2].astype(np.float64))
            d = np.hypot(np.clip(P[:, 0] / W, -.3, 1.3) - .5, np.clip(P[:, 1] / H, -.3, 1.3) - .56)
            n = self.t0 + .04 + .50 * d + .045 * h['niv'] + .13 * r.random(len(z))
            n[z < 3] = self.t0
            self.nace[id(h)] = n.astype(F32)

    # ------------------------------------------------------------ el trazo rojo
    TOQUE = 61.10                                                                              # en la negra

    def rojo_(self):
        """una pincelada en la pared, del color de la chaqueta. Se da al principio, de lejos. Cuando la pared se ha cerrado y no queda nadie, se vuelve a dar"""
        o, _ = CS.vista(67.6)
        p, _c = self.sitio('jurek', 67.6)
        s = CS.al_sitio(o.o)
        v = p + CS.en_pared(-.02, .42, .55) - s                                                  # la espalda, donde se ve desde ahí…
        q = s + v * ((.04 - s @ CS.FU) / (v @ CS.FU))                                            # …llevada a la pared
        self.xr, self.br = float(q[0]), float(q @ CS.ARR)
        r = np.random.default_rng(1989)
        n = 15                                                                                 # una brocha casi seca: cada mechón, por su cuenta
        e = np.linspace(-1, 1, n)
        self.pelos = dict(x=.082 * e + r.normal(0, .004, n), b=r.normal(0, .035, n) - .03 * np.abs(e), l=.66 * (1 - .30 * np.abs(e) ** 2) * r.uniform(.74, 1.0, n), w=r.uniform(.016, .030, n),
                          c=mix(mix(c_(118, 26, 26), ROJO, np.clip(1.2 + e, 0, 1)[:, None]), c_(222, 92, 62), (smooth(.1, .9, -e) * r.uniform(.2, 1, n))[:, None]), o=r.permutation(n), s=r.uniform(.30, .62, n), z=r.integers(0, 2 ** 31, n).astype(np.uint32))

    def rojo(self, C, o, t, donde=None, queda=1.0):
        """donde: ejes del sitio; si no se dice, en su lugar de la pared. queda: qué parte de sus cerdas sigue ahí"""
        nace, cada, dura = (self.TOQUE, .008, .13) if t < CUERDA else (VUELVE, .034, .55)          # la segunda vez, despacio, mechón a mechón, con la trompa
        if t < nace or queda <= 0:
            return
        d0 = CS.en_pared(self.xr, self.br, .05) if donde is None else donde
        d = float(np.linalg.norm(CS.al_mundo(d0) - o.o))
        k = max(1.0, d / o.f * (34.0 - 12 * float(smooth(1500, 5000, d)) * (t > 75)) * float(smooth(45, 130, d)) / .60)                              # de lejos, nunca más pequeño que una mota
        h, L = self.pelos, np.linspace(-.5, .5, 7)[None]
        l = h['l'][:, None] * L
        x = k * (h['x'][:, None] + .13 * l + .05 * (l / .33) ** 2 * .4)
        P, z = o.pon(CS.al_mundo(d0 + CS.en_pared(x, k * (h['b'][:, None] + l), 0 * l)))
        i = h['o']
        r = MO.registro(P[i], np.maximum(h['w'][i] * k * o.f / d, 1.3), h['c'][i], h['z'][i], h['s'][i])
        u = np.clip((t - nace - cada * np.arange(len(i))) / dura, 0, 1)
        if queda < 1:
            u = u * np.clip((queda * 1.2 - azar(np.arange(len(i)) * 7 + 3)) / .2, 0, 1)
        dibuja(C, r, 0, len(i), MO.diente(), SS, U, prog=(1 - (1 - u) ** 1.6).astype(F32))

    # ------------------------------------------------------------ lo que el cuerpo le hace a la pared
    @staticmethod
    def _red(b0, b1, x0, x1, dx, db, sal):
        """sitios fijos en la pared, siempre los mismos: (x, b, azar)"""
        i, j = np.meshgrid(np.arange(int(np.floor(x0 / dx)), int(np.ceil(x1 / dx)) + 1), np.arange(int(np.floor(b0 / db)), int(np.ceil(b1 / db)) + 1))
        i, j = i.ravel(), j.ravel()
        h = (i * 73856093) ^ (j * 19349663) ^ (sal * 83492791)
        a, b, c = azar(h), azar(h * 7 + 11), azar(h * 13 + 5)
        return (i + .5 * (j % 2) + .7 * (a - .5)) * dx, (j + .8 * (b - .5)) * db, c, h

    def sombra(self, C, o, p, V, pz=None):
        """el cuerpo no deja llegar el cielo a la nieve que tiene detrás: pinceladas hondas, clavadas en la pared, que se dan y se quitan según pasa"""
        g = .025
        nx, nb = 120, 190
        v = V if pz is None else V[pz]
        h = v @ CS.FU
        x, b = ((v[:, 0] + 1.5) / g).astype(int), ((v @ CS.ARR + 2.0) / g).astype(int)
        ok = (x >= 0) & (x < nx) & (b >= 0) & (b < nb) & (h < .75)
        m = np.zeros((nb, nx), F32)
        np.maximum.at(m, (b[ok], x[ok]), np.exp(-np.maximum(h[ok] - .03, 0) / .30).astype(F32))
        m = cv2.dilate(m, np.ones((3, 3), np.uint8))
        m = .62 * cv2.GaussianBlur(m, (0, 0), 2.2) + .62 * cv2.GaussianBlur(m, (0, 0), 6.5)
        b0 = float(p @ CS.ARR)
        for ancho, la, dx, db, sal in ((.085, .40, .058, .23, 1), (.040, .22, .036, .125, 2)):
            x, b, z, h = self._red(b0 - 1.9, b0 + 2.6, p[0] - 1.3, p[0] + 1.3, dx, db, sal)
            oc = cv2.remap(m, ((x - p[0] - .05 + 1.5) / g - .5).astype(F32)[:, None], ((b - b0 + .10 + 2.0) / g - .5).astype(F32)[:, None], cv2.INTER_LINEAR)[:, 0]      # la luz viene de arriba y de la izquierda
            u = np.clip((oc - .20 - .22 * z) / .10, 0, 1)
            q = np.nonzero(u > 0)[0]
            if not len(q):
                continue
            L = np.linspace(-.5, .5, 5)[None] * la * (.7 + .6 * azar(h[q] * 3 + 1))[:, None]
            P, zz = o.pon(CS.al_mundo(CS.en_pared(x[q][:, None] + .06 * L, b[q][:, None] + L, .02)))
            c = mix(c_(96, 114, 160), c_(38, 48, 88), smooth(.25, .95, oc[q])[:, None]) * (.92 + .16 * azar(h[q] * 5 + 3))[:, None]
            dibuja(C, MO.registro(P, np.maximum(ancho * o.f / zz.mean(1), 1.2), c, (np.abs(h[q]) % 2 ** 31).astype(np.uint32), .46), 0, len(q), MO.diente(), SS, U, prog=u[q].astype(F32))

    def huellas(self, C, o, q, t, desde=None, sube=None):
        """los agujeros de las puntas y de los picos, desde abajo hasta donde está. desde: no se dibuja nada por debajo de esa altura (ya lo tapó la pintura)"""
        x0, b0, tr, de = self.PEDRO[q]
        t = min(t, CUERDA + .06) if q == 'jurek' else t
        X, B, W_, c = [], [], [], []
        for cae, alto, sx, an, la, pie in ((.50, -.47, .165, .052, .15, True), (1.80, -.47, -.175, .050, .14, True), (1.30, 1.40, .225, .020, .060, False), (2.60, 1.40, -.225, .020, .060, False)):
            n = np.floor((t - (FASE - de + cae)) / CICLO) - np.arange(34)
            ts = FASE - de + cae + n * CICLO
            b = b0 + CS.SUBE * (ts - tr) + alto
            r1, r2 = azar(np.abs(n * 31 + 7 * cae * 10).astype(int) + 3), azar(np.abs(n * 17 + 5 * cae * 10).astype(int) + 9)
            x = x0 + sx + .13 * (r1 - .5)
            b = b + .16 * (r2 - .5) * (n < n.max())
            for dx, db, k, co in ((0, 0, 1.0, c_(46, 58, 102)), (.01, -.75 * an, .50, c_(150, 168, 208))) if pie else ((0, 0, 1.0, c_(52, 64, 108)),):
                e = np.linspace(-.5, .5, 4)[None]
                X.append(x[:, None] + dx + la * e * (1 if pie else .3))
                B.append(b[:, None] + db + (.16 * la * (r1 - .5)[:, None] * e if pie else la * e) - .10 * la * (1 - 4 * e ** 2) * pie)
                W_.append(np.full(len(n), an * k)), c.append(np.tile(co, (len(n), 1)))
        X, B, W_, c = np.concatenate(X), np.concatenate(B), np.concatenate(W_), np.concatenate(c)
        ok = B[:, 1] > (-40 if desde is None else desde)
        if sube is not None:
            ok &= B[:, 1] < sube
        P, z = o.pon(CS.al_mundo(CS.en_pared(X, B, .03)))
        ok &= (z.min(1) > .8) & (np.abs(P[:, 1, 1] - H / 2) < H * .7)
        w = W_ * o.f / np.maximum(z.mean(1), .5)
        ok &= w > .7
        k = np.nonzero(ok)[0]
        if len(k):
            dibuja(C, MO.registro(P[k], np.maximum(w[k], 1.2), c[k], (k * 7919 + 77).astype(np.uint32), .30), 0, len(k), MO.diente(), SS, U)

    # ------------------------------------------------------------ el cuadro
    def lienzo(self, t):
        o, dis = CS.vista(t)
        D = self.ca.fondo(o)
        C = self.C.copy()
        ya = t > self.t0 + .95
        cielo = self.ca.pon_cielo(o)
        if ya:
            dibuja(C, cielo, 0, len(cielo['cnt']), MO.diente(), SS, U)
            self.ca.la.imprime(C, o, D, {'sur_frio': 1.0}, .84)
        if any(a < t < b for a, b in ROZA):                                                    # antes, una mano que también entra en lo que está de canto
            antes, aire = C.copy(), cv2.resize((D > 0).astype(F32), (W * SS, H * SS), interpolation=cv2.INTER_LINEAR) < .5
            for h, cerca, wmax, tol in ((self.ca.g, 40, 150, 16.0), (self.ca.h, 2.2, 190, 3.5)):
                r = MU.visibles(o, h, D, 2, wmin=1.2, wmax=wmax, cerca=cerca, tol=tol, corta=1e9, margen=600)
                l = np.linalg.norm(h['Q'][r['id'], 2].astype(np.float64) - o.o, axis=1)
                r['c0'] = r['c1'] = self.ca.aire(h['c_sur_frio'][r['id']], l).astype(F32)
                q = np.nonzero(l < (max(1.3 * dis, 180) if t < 70 else 500))[0]                          # solo lo que se roza: los perfiles de lejos no se tocan
                r = mechones(MO.toma(r, q))
                dibuja(C, r, 0, len(r['cnt']), MO.diente(), SS, U)
            C[aire] = antes[aire]                                                              # con un pincel tan ancho, sin salirse de la silueta
        ce = None
        for r, i, h in self.ca.capas(o, D, dis):
            c = h['c_sur_frio'][i]
            if h is self.ca.p:
                self.ca.plano(C, o)
                c = c * self.ca.hondo(h['xb'][i, 1], float(np.linalg.norm(o.o - self.ca.c0)))[:, None]
            else:
                c = self.ca.aire(c, np.linalg.norm(h['Q'][i, 2].astype(np.float64) - o.o, axis=1))
            r['c0'] = r['c1'] = c.astype(F32)
            if h is self.ca.p:
                u = self.ca.brota(i, o)
                q = np.nonzero(u > 0)[0]
                r = MO.toma(r, q)
                dibuja(C, r, 0, len(q), MO.diente(), SS, U, prog=u[q])
                ce = r
            elif ya:
                dibuja(C, r, 0, len(i), MO.diente(), SS, U)
            else:
                n = self.nace[id(h)][i]
                q = np.nonzero(n <= t)[0]
                dibuja(C, MO.toma(r, q), 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - np.clip((t - n[q]) / .15, 0, 1)) ** 1.6).astype(F32))
        if t < 57.5:
            r = self.nieve.en(t, o)
            if r is not None:
                dibuja(C, r, 0, len(r['cnt']), MO.diente(), SS, U)
        if self.TOQUE <= t < PAREJA:
            self.jurek(C, o, t, dis, ce)
        elif t >= PAREJA:
            self.rojo(C, o, t)
            self.pareja(C, o, t)
        return C

    # ------------------------------------------------------------ 1989
    TAPA = (CUERDA + .02, 3.05)                                                                # cuándo empieza a subir la pared por encima de él, y cuánto tarda

    def linea(self, t):
        """hasta qué altura (metros de pared arriba, desde donde está él) lo ha tapado ya la pintura"""
        u = (t - self.TAPA[0]) / self.TAPA[1]
        return float(np.interp(u, (0, .30, 1.0), (-3.4, -1.15, 1.95)))

    def jurek(self, C, o, t, dis, ce):
        p, ci = self.sitio('jurek', t)
        if t < CUERDA:                                                                         # el trazo rojo es su chaqueta: de cerca se deshace en él
            self.rojo(C, o, t, p + CS.en_pared(-.02, .46, .20), float(smooth(12, 34, dis)))
        if dis > 130 or t > self.TAPA[0] + self.TAPA[1] + .25:
            if t > CUERDA:
                self.rojo(C, o, t)
            return
        cam = CS.de_sitio(o, p)
        li = self.linea(t) if t > self.TAPA[0] else -40.0
        b0 = float(p @ CS.ARR)
        g = self.g
        k = {}
        if li > -1.3:                                                                          # lo que ya está tapado no hace falta volver a pintarlo
            y = float(cam.pon(CS.en_pared(0, li - .30, .35)[None])[0, 1])
            k['nace'] = lambda x, y_, niv, az, qu: y_ < y + 40 * (az - .5)
        elif dis > 45:
            a = float(smooth(130, 55, dis))
            k['nace'] = lambda x, y_, niv, az, qu: az < a
        r, V, Z = g.en(ci, cam, piezas=g.pz, **k)
        if dis > 16:
            r = MO.toma(r, np.nonzero(r['w0'] > .55)[0])
            r['w0'] = r['w1'] = np.maximum(r['w0'], 1.3)
        if dis < 70:
            self.huellas(C, o, 'jurek', t, b0 + li)
        if dis < 45 and li < 1.0:
            self.sombra(C, o, p, V, self.carne())
        cu = self.cuerda(o, p, t, max(li, -9))
        if cu is not None and dis < 45:
            dibuja(C, cu, 0, len(cu['cnt']), MO.diente(), SS, U)
        if len(r['cnt']):
            g.mancha(C, r, .72)
            dibuja(C, r, 0, len(r['cnt']), MO.diente(), SS, U)
        if li > -9 and ce is not None:
            self.tapa(C, o, p, t, ce, g.debajo[0])

    def carne(self):
        """vértices de quien trepa, sin la pared"""
        if not hasattr(self, '_carne'):
            self._carne = np.unique(self.g.F[self.g.pz[self.g.I]])
        return self._carne

    def cuerda(self, o, p, t, li):
        """la que lo asegura: baja de la cintura, pegada a la pared, hasta fuera del cuadro"""
        b = np.arange(-.04, -11, -.34)
        b = b[b > li - .2]
        if len(b) < 2:
            return None
        x = -.02 + .54 * smooth(-.5, -3.2, b) + .13 * np.sin(b * .8 + .4) * smooth(-.6, -3.6, b)      # se aparta de las pisadas
        h = np.interp(b, (-11, -1.3, -.5, 0), (.05, .06, .13, .24))
        q = np.arange(len(b) - 1)
        e = np.linspace(-.06, 1.06, 5)[None]
        f = lambda a: a[q][:, None] * (1 - e) + a[q + 1][:, None] * e
        P, z = o.pon(CS.al_mundo(p + CS.en_pared(f(x), f(b), f(h))))
        P, z = np.concatenate([P, P]), np.concatenate([z, z])
        n = len(q)
        P[n:, :, 0] -= .0040 * o.f / z[n:]                                                       # el lado de la luz
        w = np.r_[np.full(n, .0125), np.full(n, .0055)] * o.f / z.mean(1)
        return MO.registro(P, np.maximum(w, np.r_[np.full(n, 1.7), np.full(n, .9)]), np.concatenate([np.tile(c_(122, 112, 104), (n, 1)), np.tile(c_(216, 204, 180), (n, 1))]), (np.arange(2 * n) * 7919 + 13).astype(np.uint32), .16)

    def tapa(self, C, o, p, t, ce, m):
        """la pared, otra vez, encima: los mismos trazos que ya estaban debajo, dados de nuevo de abajo arriba"""
        M = cv2.dilate(m.astype(np.uint8), np.ones((9, 9), np.uint8))
        P = ce['P'].reshape(-1, MU.K, 2)
        x, y = np.clip(P[..., 0] / 2, 0, M.shape[1] - 1).astype(int), np.clip(P[..., 1] / 2, 0, M.shape[0] - 1).astype(int)
        i = ce['id']
        xb = self.ca.p['xb'][i] - (p[0], float(p @ CS.ARR))
        n = self.TAPA[0] + self.TAPA[1] * np.interp(xb[:, 1], (-3.4, -1.15, 1.95), (0, .30, 1.0)) + .20 * azar(i) - .05
        calle = (np.abs(xb[:, 0] - .16) < .66) & (xb[:, 1] < .2) & (xb[:, 1] > -14)                       # la cuerda, las huellas y la sombra
        k = np.nonzero(((M[y, x] > 0).any(1) | calle | (np.hypot(xb[:, 0], xb[:, 1] * .55) < .85)) & (n <= t) & (ce['fase'] >= 4))[0]
        if len(k):
            dibuja(C, MO.toma(ce, k), 0, len(k), MO.diente(), SS, U, prog=(1 - (1 - np.clip((t - n[k]) / .17, 0, 1)) ** 1.6).astype(F32))

    # ------------------------------------------------------------ 1990
    def pareja(self, C, o, t):
        g = self.g
        d = {q: self.sitio(q, t) for q in ('bershov', 'karataev')}
        self.entre(C, o, d, t)
        for q, de in (('bershov', .16), ('karataev', .0)):
            p, ci = d[q]
            cam = CS.de_sitio(o, p)
            c = cam.pon(CS.en_pared(0, np.array((-1.0, 1.5)), .3))
            if c[:, 2].min() < .8 or c[0, 1] < -60 or c[1, 1] > H + 500:
                continue
            k, u = {}, (t - PAREJA - de) / .80
            if u < 1:                                                                            # se pintan de abajo arriba
                y0, y1 = float(c[0, 1]), float(c[1, 1])
                k['nace'] = lambda x, y, niv, az, qu: (y0 - y) / max(y0 - y1, 1) + .14 * (niv - 1) / 5 + .16 * az < 1.34 * u
            r, V, Z = g.en(ci, cam, piezas=g.pz, **k)
            if not len(r['cnt']):
                continue
            r = self.viste(MO.toma(r, np.nonzero(r['w0'] > .5)[0]), q)
            r['w0'] = r['w1'] = np.maximum(r['w0'], 1.25)
            self.huellas(C, o, q, t, sube=float(p @ CS.ARR) + 2.0, desde=None if u > .5 else 99)
            if u > .45:
                self.sombra(C, o, p, V, self.carne())
            if u >= .55:
                g.mancha(C, r, .72)
            dibuja(C, r, 0, len(r['cnt']), MO.diente(), SS, U)

    def entre(self, C, o, d, t):
        """la cuerda que los une pasa al lado del trazo rojo"""
        if t < PAREJA + .7:
            return
        a, b = d['bershov'][0] + CS.en_pared(-.02, -.05, .22), d['karataev'][0] + CS.en_pared(.02, .05, .24)
        s = np.linspace(0, 1, 19)[:, None]
        P = a + (b - a) * s + CS.en_pared(.16 * np.sin(np.pi * s[:, 0]) ** 1.2, 0 * s[:, 0], -.15 * np.sin(np.pi * s[:, 0]) ** .5)
        q = np.arange(18)
        e = np.linspace(-.06, 1.06, 5)[None, :, None]
        X, z = o.pon(CS.al_mundo(P[q][:, None] * (1 - e) + P[q + 1][:, None] * e))
        w = np.maximum(.012 * o.f / z.mean(1), 1.5)
        n = len(q)
        dibuja(C, MO.registro(X, w, c_(196, 184, 160), (np.arange(n) * 7919 + 5).astype(np.uint32), .2), 0, n, MO.diente(), SS, U, prog=np.clip((t - PAREJA - .7) / .4 * 1.4 - .4 * np.arange(n)[::-1] / n, 0, 1).astype(F32))

    def fuerza(self, t):
        u = float(smooth(54.6, 55.5, t))
        a, b = dict(tiza=(.60, .50, .40), hueco=.66, borde=.85, tono=.5), dict(tiza=(.40, .34, .27), hueco=.74, borde=.92, tono=.30)
        return {k: tuple(x + (y - x) * u for x, y in zip(a[k], b[k])) if isinstance(a[k], tuple) else a[k] + (b[k] - a[k]) * u for k in a}


if __name__ == '__main__':
    import time
    import letras
    VER = os.environ.get('LHOTSE_VER', MO.SALIDA)
    a = time.time()
    e = Sur()
    print('lista', f'{time.time() - a:.1f} s')
    e.empieza(MO.lee_base('sur', (226, 230, 236)))
    tira = []
    for t in [float(x) for x in sys.argv[1].split(',')]:
        a = time.time()
        im = letras.pon(MO.acaba(MO.reduce2(e.lienzo(t)), **e.fuerza(t)), t)
        im = np.clip(im, 0, 255)[..., ::-1].astype(np.uint8)
        cv2.imwrite(f'{VER}/sur_{t:05.2f}.jpg', im, [1, 92])
        tira.append(cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
        print(t, f'{time.time() - a:.1f} s', flush=True)
    tira += [tira[0] * 0] * (-len(tira) % 2)
    cv2.imwrite(f'{VER}/sur_tira.jpg', np.vstack([np.hstack(tira[i:i + 2]) for i in range(0, len(tira), 2)]), [1, 90])
