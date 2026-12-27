"""nombre.py — de 0 a 9,4 s. La pared aparece como lo que queda sin pintar cuando se pinta el cielo; la raya ocre la cruza; y encima, con linternas
de verdad puestas sobre el relieve, se escribe el nombre de otra montaña. Después las letras se deshacen y se vuelven lo que son: gente que sube
por la cara del Lhotse y, en la Banda Amarilla, gira a la izquierda. El trazado es el de OpenStreetMap; el relieve, el medido.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cv2
import numpy as np
from scipy.spatial import cKDTree

import guion as GU
import motor as MO
import mundo as MU
import raster as RA
import relieve as R
import superficie as S
from base import F32, Ctx, lum, mix, smooth
from escenas.fila import CAM, Fila
from pintor import PLANO, dibuja

W, H, SS, U = MO.W, MO.H, MO.SS, MO.U
c_ = MO.c_
va = lambda v: np.asarray(v, float) / np.linalg.norm(v)
GIRO = (86.924042, 27.967263)                                                       # donde la ruta deja de subir y se va a la izquierda
LUZ, AL = (205, 30), c_(1.0, .74, .40)                                              # luna; color de una linterna sobre la piedra


def altura(x, y):
    return MU._muestra(S.malla_viva()['z'], np.asarray(x, float), np.asarray(y, float)).astype(float)


def utm(lo, la, z):
    return np.array((*R.utm(lo, la), z), float)


def letras(txt, alto, y, separa=17.0, seed=4, ancho=.80):
    """dónde se para cada linterna para que entre todas se lea una palabra: el esqueleto de la Zilla Slab, con pulso de gente cansada"""
    from PIL import Image, ImageDraw, ImageFont
    from skimage.morphology import skeletonize
    f = ImageFont.truetype(os.path.join(MO.AQUI, 'fuentes', 'ZillaSlab-600.ttf'), int(alto / .66))
    x, r, out = 0.0, np.random.default_rng(seed), []
    an = [f.getlength(c) for c in txt]
    ai = (W * ancho - sum(an)) / (len(txt) - 1)                                     # el aire entre letras: lo que falte para llenar el ancho
    an = [a + ai for a in an]
    x0 = W * (1 - ancho) / 2
    for k, c in enumerate(txt):
        im = Image.new('L', (int(f.getlength(c)) + 80, int(alto * 2)), 0)
        ImageDraw.Draw(im).text((40, 0), c, 255, font=f)
        a = skeletonize(np.asarray(im) > 128)
        q = np.argwhere(a)[:, ::-1].astype(float)
        base = np.argwhere(np.asarray(im) > 128)[:, 0]
        q[:, 1] -= .5 * (base.min() + base.max())
        orden = r.permutation(len(q))
        pon = []
        for i in orden:                                                             # reparto parejo, sin dos linternas pegadas
            if all(np.hypot(*(q[i] - p)) > separa for p in pon):
                pon.append(q[i])
        pon = np.array(pon)
        out.append(np.c_[pon[:, 0] - 40 + x0 + x, pon[:, 1] + y, np.full(len(pon), k)])
        x += an[k]
    p = np.concatenate(out)
    p[:, :2] += r.normal(0, 1.6, (len(p), 2))
    return p


OCRE = .80


class Nombre(MO.Escena):
    nombre = 'nombre'

    def __init__(self):
        super().__init__()
        m = S.malla_viva()
        C, lit, ro = MU.tinta(*LUZ, 'noche')
        A, _, _ = MU.tinta(*LUZ, 'dia')
        es = np.clip(m['banda'] * smooth(-40, 60, MU._al_norte()), 0, 1)
        cx, cy = R.utm(86.9270, 27.9660)
        caja = (cx - 2100, cy - 1500, cx + 1300, cy + 1900)
        f = MO.CACHE + 'siembra_noche.npz'
        if not os.path.exists(f):
            h = MU.siembra(C, [(36, 0), (19, 8), (10.5, 7.5), (6, 7)], caja, seed=4, estrato=es)
            gx, gy = R.utm(86.9300, 27.9637)
            fino = MU.siembra(C, [(5.6, 0), (3.2, 9)], (gx - 420, gy - 420, gx + 420, gy + 420), seed=6, estrato=es)      # la pirámide de la cumbre y su corredor, a punta de pincel
            fino = {k: v[fino['niv'] == 2] for k, v in fino.items()}
            fino['niv'][:] = 5
            h = {k: np.concatenate([h[k], fino[k]]) for k in h}
            x, y = h['Q'][:, 0, 0], h['Q'][:, 0, 1]
            h['alb'] = MU._muestra(A, x, y) / 255
            h['capa'], h['ba'] = MU._muestra(m['capa'], x, y), MU._muestra(es, x, y)
            np.savez(f, **h)
            # y las que solo se dan donde cae la luz de una linterna
            h = MU.siembra(C, [(8.5, 0)], caja, seed=9, estrato=es)
            x, y = h['Q'][:, 0, 0], h['Q'][:, 0, 1]
            h['alb'] = MU._muestra(A, x, y) / 255
            np.savez(f.replace('.npz', '_luz.npz'), **h)
        d = np.load(f)
        self.h = {k: d[k] for k in d.files}
        d = np.load(f.replace('.npz', '_luz.npz'))
        self.hl = {k: d[k] for k in d.files}
        self.ban = np.clip(m['banda'] * smooth(-40, 60, MU._al_norte()), 0, 1)
        self.ruta()
        self.sitio_()
        self.fina()
        o = self.ojo(0)
        D = o.fondo(2)
        self.D0 = D
        # cuándo nace cada pincelada: primero la raya, de lado a lado; de ella salen la pared de arriba y la de abajo
        P, _ = o.pon(self.h['Q'][:, 3].astype(np.float64))
        n = len(P)
        r = np.random.default_rng(3)
        lejos = np.clip(np.abs(self.h['capa'] - .5) - .5, 0, None) * 122
        a = np.array((0, .0, .12, .24, .36, .46))[self.h['niv']]
        self.nace = np.where(self.h['ba'] > .4, .34 + .62 * np.clip(P[:, 0] / W, -.1, 1.2) + .5 * a, .74 + .00105 * lejos + a) + .12 * r.random(n)
        self.dura = .16
        self.cielo(o, D)
        # las linternas: cada una sabe en qué letra está y qué sitio le toca en la fila
        p = letras('EVEREST', 250, 606, 15.0, ancho=.875)
        ij = np.clip((p[:, 1] / 2).astype(int), 0, D.shape[0] - 1), np.clip((p[:, 0] / 2).astype(int), 0, D.shape[1] - 1)
        ray = np.stack([(p[:, 0] - o.cx) / o.f, (o.cy - p[:, 1]) / o.f, np.ones(len(p))], -1) @ o.M.T
        ray /= np.linalg.norm(ray, axis=1, keepdims=True)
        self.A = o.o[:2] + ray[:, :2] * D[ij][:, None]
        q = np.argsort(-p[:, 0] + r.normal(0, 60, len(p)))                          # las de la derecha se quedan abajo; las de la izquierda van ya por el flanqueo
        self.sitio = np.empty(len(p))
        e = r.uniform(.6, 1.2, len(p)) * np.where(r.random(len(p)) < .075, r.uniform(4, 9, len(p)), 1)      # la gente va en grupos, con claros entre medio
        e = np.r_[0, np.cumsum(e[1:])]
        self.sitio[q] = -690 + 1570 * e / e[-1]
        # las pinceladas de luz que alguna linterna puede llegar a tocar
        a = cKDTree(np.concatenate([self.A, self.por(np.arange(-720, 1000, 12.0))]))
        k = a.query(self.hl['Q'][:, 2, :2].astype(float), distance_upper_bound=70)[0] < 70
        self.hl = {c: v[k] for c, v in self.hl.items()}
        self.bl = MU._muestra(self.ban, self.hl['Q'][:, 2, 0], self.hl['Q'][:, 2, 1])
        self.letra = p[:, 2].astype(int)
        self.enc = .975 + self.letra * GU.NEGRA / 4 + .16 * r.random(len(p))
        self.sale = 5.0 + .85 * smooth(-690, 880, -self.sitio) + .25 * r.random(len(p))
        self.sem = r.integers(0, 2 ** 31, len(p)).astype(np.uint32)
        self.br = r.uniform(.75, 1.25, len(p))
        # las que caen junto al giro son las de la gente de la escena siguiente: tres personas y las que vienen detrás
        x = np.arange(0, 12, .01)
        v = np.array([7.0 * (self.ojo(q).d_ / self.ojo(0).d_) ** .62 for q in x[::10]])
        self.paseo = x, np.cumsum(np.interp(x, x[::10], v)) * .01                                # de cerca, un paso es un paso
        self.metas()

    def de_noche(self, xy):
        """el color de la ladera en ese sitio, con la luz de las linternas de quienes están junto al giro"""
        a = cKDTree(self.hf['Q'][:, 2, :2])
        q = a.query(xy, k=12, workers=-1)[1]
        P = np.c_[xy, altura(xy[:, 0], xy[:, 1])]
        s = self.calor(P, self.Q_, np.ones(len(self.Q_)), 3.3)[:, None]
        c, al = np.median(self.hf['col'][q] * (1 - OCRE) + self.hf['oc'][q] * OCRE, 1), np.median(self.hf['alb'][q], 1)
        return np.clip(c * (1 - .55 * s / (s + 60)) + s * al * AL, 0, 250)

    def ruta(self):
        d = json.load(open(os.path.join(MO.AQUI, 'datos', 'ruta.json')))
        q = np.array([R.utm(a, b) for a, b, _ in d['subida'] + d['everest'][1:]])
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        t = np.arange(0, s[-1], 8.0)
        c = np.stack([np.interp(t, s, q[:, k]) for k in (0, 1)], 1)
        for _ in range(3):
            c[1:-1] = .5 * c[1:-1] + .25 * (c[:-2] + c[2:])
        g = np.array(R.utm(*GIRO))
        self.rs, self.rc = t - t[np.hypot(*(c - g).T).argmin()], c                    # metros desde el giro: negativos, antes

    def por(self, s):
        return np.stack([np.interp(s, self.rs, self.rc[:, k]) for k in (0, 1)], -1)

    CAE, LLEGA = 5.35, 9.425                                                                 # cuándo empieza a caer hacia las letras y cuándo se posa

    @classmethod
    def sitio_(cls):
        """los ejes de la escena siguiente (x a la derecha, y arriba, z hacia quien mira la pared), puestos en el mapa"""
        gx, gy = R.utm(*GIRO)
        a = np.radians(128)                                                                 # hacia dónde sube ahí la ladera
        cls.O = np.array((gx, gy, float(altura(gx, gy)) + .3))
        cls.E = np.array(((np.sin(a + np.pi / 2), np.cos(a + np.pi / 2), 0), (0, 0, 1), (-np.sin(a), -np.cos(a), 0)))
        cls.fin, cls.mira = cls.O + np.array(CAM['ojo']) @ cls.E, cls.O + np.array(CAM['mira']) @ cls.E

    @classmethod
    def ojo_final(cls):
        cls.sitio_()
        return MU.Ojo(W, H, cls.fin, cls.mira, 2 * np.degrees(np.arctan(18 / CAM['lente'])))

    def ojo(self, t):
        a, b = utm(86.9040, 27.9702, 7520), utm(86.9290, 27.9652, 7790)
        G = self.mira
        a = a + (G - a) * .055 * float(smooth(-1.0, 7.0, t)) * min(t / 5.0, 1.4)
        T, x, su, ba = self.LLEGA - self.CAE, float(np.clip(t - self.CAE, 0, self.LLEGA - self.CAE)), 1.35, 1.5
        c = 1 / (T - su / 2 - ba / 2)                                                       # la distancia cae siempre por partes iguales: coge carrerilla, cae y se posa
        s = .5 * c * x * x / su if x < su else 1 - .5 * c * (T - x) ** 2 / ba if x > T - ba else c * (x - su / 2)
        d0, d1 = float(np.linalg.norm(a - G)), float(np.linalg.norm(self.fin - G))
        d = d0 * np.exp(-np.log(d0 / d1) * s)
        w = float(smooth(.22, .97, s))
        q0, q1 = (a - G) / d0, (self.fin - G) / d1
        g = np.arccos(np.clip(q0 @ q1, -1, 1))                                              # llega siguiendo la fila
        q = (q0 * np.sin(g * (1 - w)) + q1 * np.sin(g * w)) / np.sin(g)
        o = G + q * d + np.array((0, 0, 1.0)) * 90 * np.sin(np.pi * min(s * 1.5, 1)) ** 2 * d / d0          # pasa por encima de los seracs
        mi = b + (G - b) * float(smooth(.0, .30, s))
        if s < .9:
            o[2] = max(o[2], float(altura(o[0], o[1])) + min(14, .3 * d))
        hf = 2 * np.degrees(np.arctan(18 / CAM['lente']))
        o = MU.Ojo(W, H, o, mi, 50 + (hf - 50) * s)
        o.d_, o.s_ = d, s                                                                   # a cuánto está del sitio y cuánto lleva caído
        return o

    def cerca(self, o):
        """la misma cámara, en los ejes de la escena siguiente"""
        l = lambda p: self.E @ (p - self.O)
        return RA.CamaraB(W, H, l(o.o), l(o.o + o.M[:, 2]), o.f * 36 / W)

    def fina(self):
        """alrededor del giro, la Banda Amarilla cada vez más de cerca: siete pinceles, de tres metros y medio a quince centímetros. Las capas las pone el pincel"""
        f = MO.CACHE + 'siembra_giro.npz'
        if not os.path.exists(f):
            m = S.malla_viva()
            C = MU.tinta(*LUZ, 'noche')[0]
            A = MU.tinta(*LUZ, 'dia')[0]
            r = np.random.default_rng(75)
            g = Ctx(1024, 1024, 75)
            no = {k: g.fbm(1024 / g.U / k, 4) - .5 for k in (4, 14, 50)}                    # ruido que se repite cada tantos metros
            ru = lambda k, x, y, e: no[k][(np.asarray(y / e * 1024, int)) % 1024, (np.asarray(x / e * 1024, int)) % 1024]
            esc = (26.0, 12.0, 5.5, 2.5, 1.15, .52, .24)                                     # capas dentro de capas
            va, qu, ne = r.uniform(-1, 1, (7, 4096)), r.integers(0, 4, (7, 4096)), r.random((7, 4096))
            tono = np.array([(1.0, .92, .70), (.86, .95, 1.10), (1.0, 1.0, 1.0), (1.05, .90, .62)])
            mb = m['banda']

            def color(x, y, w):
                """de noche y de día, a la vez: el del mapa, partido en capas tan finas como permita el pincel, con su sombra debajo de cada repisa y la nieve que se queda encima"""
                h = altura(x, y) - self.O[2] + 500 + 4.0 * ru(50, x, y, 90.) + 1.3 * ru(14, x, y, 26.)
                f = np.ones((len(x), 3))
                nv = np.zeros(len(x))
                for k, T in enumerate(esc):
                    if T < 1.3 * w:
                        break
                    q = (h + (.30 * ru(4, x, y, 7.) if T < 6 else 0)) / T + 7.3 * k
                    i = np.floor(q).astype(int) % 4096
                    u = q - np.floor(q)
                    a = (.36, .32, .30, .26, .24, .20, .18)[k] * smooth(-.30, .10, ru(14, x + 31 * k, y, 9.0 * T))      # ninguna capa llega de lado a lado
                    f *= 1 + (a * va[k][i])[:, None] * tono[qu[k][i]]
                    if T > 2.2 * w:
                        f *= (1 - 1.3 * a * np.exp(-((1 - u) * T / (.03 * T + .5 * w)) ** 2))[:, None]
                    if .4 < T < 20:
                        nv = np.maximum(nv, (ne[k][i] > .66) * smooth(.20, .10, u + .12 * ru(4, x, y, 2.2 * T)) * smooth(.02, .16, ru(14, x - 17 * k, y, 7.0 * T)))
                ba = MU._muestra(mb, x, y)[:, None]
                f = 1 + (f - 1) * (.15 + .85 * ba)
                c0, a0, nv = MU._muestra(C, x, y) * f, MU._muestra(A, x, y) * f, (.8 * nv * ba[:, 0])[:, None]
                return c0 + (np.array((96, 110, 146)) - c0) * nv, a0 + (np.array((232, 232, 232)) - a0) * nv
            out, wa = [], 0
            for n, (w, ra) in enumerate(((3.5, 330), (1.9, 185), (1.05, 100), (.58, 54), (.32, 29), (.18, 15.5)), 1):
                c = .70 * w
                k = int(2 * ra / c)
                x, y = np.meshgrid(np.arange(k), np.arange(k))
                x, y = (x.ravel() + r.random(k * k)) * c - ra, (y.ravel() + r.random(k * k)) * c - ra
                q = np.hypot(x, y) < ra * (1 - .22 * r.random(k * k))
                x, y = x[q] + self.O[0], y[q] + self.O[1]
                q = MU._muestra(mb, x, y) > r.random(len(x)) * .9 if n == 1 else np.abs(color(x, y, w)[0] - color(x, y, wa)[0]).mean(1) > 4.5
                x, y = x[q], y[q]
                wa = w
                N = len(x)
                e = max(2.5, w)
                gx, gy = (altura(x + e, y) - altura(x - e, y)) / (2 * e), (altura(x, y + e) - altura(x, y - e)) / (2 * e)
                pe = np.hypot(gx, gy) + 1e-6
                ba = MU._muestra(m['banda'], x, y)
                an = np.where(r.random(N) < ba, 0, np.pi / 2) + r.normal(0, .12, N) + .10            # en la banda, a lo largo de la capa; en la nieve, ladera abajo
                ux, uy = -gy / pe, gx / pe
                ux, uy = ux * np.cos(an) - uy * np.sin(an), ux * np.sin(an) + uy * np.cos(an)
                L = w * r.uniform(5.0, 13.0, N) * (.55 + .45 * ba)
                Q = np.empty((N, 6, 3))
                for j, a in enumerate(np.linspace(-.5, .5, 6)):
                    Q[:, j, 0], Q[:, j, 1] = x + ux * a * L, y + uy * a * L
                    Q[:, j, 2] = altura(Q[:, j, 0], Q[:, j, 1])
                col, al = color(x, y, w)
                col = np.clip(col + r.normal(0, 3.5, (N, 1)) + r.normal(0, 2.5, (N, 3)), 3, 250)
                no_ = np.stack([-gx, -gy, np.ones(N)], -1)
                out.append(dict(Q=Q, w=(w * r.uniform(.7, 1.3, N)).astype(F32), col=col.astype(F32), alb=np.clip(al / 255, .02, 1.1).astype(F32), niv=np.full(N, n, np.uint8),
                                nor=(no_ / np.linalg.norm(no_, axis=1, keepdims=True)).astype(F32), sem=r.integers(0, 2 ** 31, N).astype(np.uint32)))
                print('giro', w, N, flush=True)
            np.savez(f, **{k: np.concatenate([o[k] for o in out]) for k in out[0]})
        d = np.load(f)
        h = self.hf = {k: d[k] for k in d.files}
        q = h['Q'][:, 2].astype(float)
        ba = MU._muestra(self.ban.astype(F32), q[:, 0], q[:, 1])
        l, az = lum(h['col']), h['col'][:, 2] - h['col'][:, 0]
        k = ba * (1 - smooth(20, 44, az))                                                    # la nieve de las repisas no se toca
        h['ba'] = ba
        h['oc'] = (h['col'] + ((20 + .92 * l)[:, None] * c_(1.34, .98, .56) - h['col']) * k[:, None]).astype(F32)
        # las repisas: el escalón a la sombra, de trazos a plomo; su raya, a lo largo de la capa; y encima el canto con luna o con nieve. Sin esto, tanta raya corta parece agua
        r = np.random.default_rng(57)
        ban = self.ban.astype(F32)
        zs = self.O[2] - 330 + np.cumsum(r.uniform(5, 19, 60))                                # a qué altura está cada una

        def gra(x, y, e=5.0):
            gx, gy = (altura(x + e, y) - altura(x - e, y)) / (2 * e), (altura(x, y + e) - altura(x, y - e)) / (2 * e)
            return gx, gy, np.hypot(gx, gy) + 1e-6

        def a_repisa(x, y, z):
            for _ in range(4):
                gx, gy, pe = gra(x, y)
                d_ = np.clip((z - altura(x, y)) / pe, -25, 25)
                x, y = x + gx / pe * d_, y + gy / pe * d_
            return x, y
        out = []
        for n, (w, ra, hueco, m) in enumerate(((1.25, 400, 27, 2600), (.62, 230, 25, 2600), (.32, 120, 23, 1900)), 1):
            for que, cu, an_, c, al in (('cara', 3.4, 1.25, (84, 61, 41), (.46, .33, .20)), ('sombra', .85, .46, (47, 36, 31), (.28, .20, .13)), ('canto', .55, .42, (140, 114, 74), (.86, .68, .42)), ('nieve', .22, .55, (112, 126, 164), (.86, .88, .92))):
                m_ = int(m * cu)
                a_, d_ = r.random(m_) * 6.283, np.sqrt(r.uniform((hueco / ra) ** 2, 1, m_)) * ra
                x, y = self.O[0] + d_ * np.cos(a_), self.O[1] + d_ * np.sin(a_)
                k = np.abs(altura(x, y)[:, None] - zs[None]).argmin(1)
                z = zs[k] + 3.5 * np.sin(x / 61.0 + k) + 1.8 * np.sin(y / 23.0 + 2 * k)              # la capa ondula
                x, y = a_repisa(x, y, z + dict(cara=-.2, sombra=0, canto=.55, nieve=.8)[que] * w)
                k = (MU._muestra(ban, x, y) > .30 + .5 * r.random(m_)) & (np.hypot(x - self.O[0], y - self.O[1]) > hueco)
                x, y = x[k], y[k]
                m_ = len(x)
                Q = np.empty((m_, 6, 3))
                if que == 'cara':
                    gx, gy, pe = gra(x, y)
                    an, L = r.normal(0, .20, m_), w * r.uniform(1.6, 4.6, m_) * .7
                    ux, uy = -(gx * np.cos(an) - gy * np.sin(an)) / pe, -(gx * np.sin(an) + gy * np.cos(an)) / pe
                    for j, a in enumerate(np.linspace(0, 1, 6)):
                        Q[:, j, 0], Q[:, j, 1] = x + ux * a * L, y + uy * a * L
                else:
                    L = w * (r.uniform(8, 30, m_) if que != 'nieve' else r.uniform(5, 13, m_))
                    for lado, js in ((1, (3, 4, 5)), (-1, (2, 1, 0))):                                     # del centro hacia cada punta, sin salirse de la capa
                        px, py = x.copy(), y.copy()
                        for q_, j in enumerate(js):
                            gx, gy, pe = gra(px, py)
                            e = L / 5 * (.5 if q_ == 0 else 1)
                            px, py = px - lado * gy / pe * e, py + lado * gx / pe * e
                            Q[:, j, 0], Q[:, j, 1] = px, py
                Q[:, :, 2] = altura(Q[:, :, 0].ravel(), Q[:, :, 1].ravel()).reshape(m_, 6)
                gx, gy, _ = gra(x, y)
                no = np.stack([-gx, -gy, np.ones(m_)], -1)
                out.append(dict(Q=Q, w=(w * r.uniform(.6, 1.4, m_) * an_).astype(F32), col=(c_(*c) * r.uniform(.72, 1.28, m_)[:, None]).astype(F32),
                                alb=np.tile(c_(*al), (m_, 1)), niv=np.full(m_, ('cara', 'sombra', 'canto', 'nieve').index(que), np.uint8), nor=(no / np.linalg.norm(no, axis=1, keepdims=True)).astype(F32), sem=r.integers(0, 2 ** 31, m_).astype(np.uint32)))
        self.fi = {k: np.concatenate([o[k] for o in out]) for k in out[0]}
        for h in (self.hf, self.fi):                                                          # a cuántos metros se da cada una: la banda se repinta de izquierda a derecha mientras caen las letras
            u = (h['Q'][:, 2] - self.O) @ self.ojo(5.9).M[:, 0] / 660 + .5
            h['toca'] = 1490 - 430 * np.clip(u, 0, 1) - 130 * ((h['sem'].astype(np.uint64) * 40503 >> np.uint64(5)) % 1000) / 1000

    @staticmethod
    def toca(h, i, d):
        return np.clip((h['toca'][i] - d) / (.07 * h['toca'][i]), 0, 1)

    def repisas(self, C, o, D, X, b, luz, cer, le):
        r = MU.visibles(o, self.fi, D, 2, wmin=1.2, wmax=60, cerca=cer, tol=4.0)
        i = r['id']
        if len(i):
            s = (1 - .6 * le) * self.calor(self.fi['Q'][i, 2], X, b, luz)[:, None]
            c = r['c0'] * (1 - le * c_(.46, .44, .30))
            r['c0'] = r['c1'] = np.clip(c * (1 - .4 * s / (s + 60)) + s * self.fi['alb'][i] * AL, 0, 252).astype(F32)
            r['seco'][:] = np.array((.45, .70, .75, .55), F32)[self.fi['niv'][i]]
            az = (self.fi['sem'][i] % 1000) / 1000
            q = np.argsort(self.fi['niv'][i], kind='stable')                                           # primero el escalón, después su raya, después el canto
            dibuja(C, MO.toma(r, q), 0, len(q), MO.diente(), SS, U, prog=(np.clip((r['w0'][q] - 1.7 - 2.0 * az[q]) / 1.8, 0, 1) * self.toca(self.fi, i[q], o.d_)).astype(F32))

    def cielo(self, o, D):
        W2, H2 = 3 * W // 2, 3 * H // 2                                                # un cielo más grande que el cuadro: la cámara se va a mover
        o2 = MU.Ojo(W2, H2, o.o, o.o + o.M[:, 2], 2 * np.degrees(np.arctan(W2 / 2 / o.f)))
        g = Ctx(W2, H2, 3)
        yy = ((np.arange(H2, dtype=F32) + .5 - H / 4) / H)[:, None] * np.ones((1, W2), F32)
        T = mix(c_(15, 20, 42), c_(50, 62, 100), smooth(-.05, .52, yy)[..., None])
        T = T * (.78 + .46 * g.fbm(2.2, 4))[..., None]
        T = T + c_(16, 10, 4) * (smooth(.55, .85, g.fbm(1.6, 3)) * smooth(.1, .5, yy))[..., None]
        gr = MO.CACHE + 'cielo_noche.npz'
        if not os.path.exists(gr):
            k = MU.cielo(o2, T, [(46, 70, None), (25, 60, 4.0), (14, 52, 5.0)], seed=8, largo=2.4)
            np.savez(gr, **k)
        d = np.load(gr)
        self.sk = {k: d[k] if d[k].ndim else float(d[k]) for k in d.files}
        q = MO.centro(MU.pon_cielo(o, self.sk))
        r = np.random.default_rng(2)
        # el pincel rodea la silueta: empieza junto a la cresta y se aleja
        si = cv2.distanceTransform((D <= 0).astype(np.uint8), cv2.DIST_L2, 5) * 2
        i, j = np.clip(q[:, 1] / 2, 0, D.shape[0] - 1).astype(int), np.clip(q[:, 0] / 2, 0, D.shape[1] - 1).astype(int)
        self.nk = .02 + .00072 * si[i, j] + .10 * (self.sk['fase'] - 1) + .08 * r.random(len(q))
        n = 430
        e = np.c_[r.random((n, 2)) * (W * 1.3, H * .75) - (W * .15, H * .1), r.pareto(2.0, n) + .30]
        v = np.stack([(e[:, 0] - o.cx) / o.f, (o.cy - e[:, 1]) / o.f, np.ones(n)], -1) @ o.M.T
        self.es = dict(v=v, m=e[:, 2], t=.9 + 1.4 * r.random(n), s=r.integers(0, 2 ** 31, n).astype(np.uint32), f=r.random(n) * 6.28)

    GRUPOS = [((0, 0, 0), 0.0), ((-5.7, 4.2, -3.1), 1.7), ((-12.8, 9.3, -7.0), 3.1), ((4.6, -4.3, 5.6), 2.4), ((9.9, -9.4, 12.2), .9), ((16.0, -15.1, 19.7), 3.6)]      # quien va delante y quien viene detrás
    LLEGAN = 7.05                                                                           # desde aquí las personas se ven

    def gente(self):
        if not hasattr(self, '_f'):
            self._f = Fila(hasta=13.0)
            self._f.gente.imprime = True
        return self._f

    def metas(self):
        """las linternas que caen junto al giro son las de esa gente: dónde está cada una, en los ejes del sitio"""
        ru = MO.CACHE + 'linternas_fila.npy'
        if not os.path.exists(ru):
            f, o = self.gente(), []
            for g, dt in self.GRUPOS:
                _, _, V = f.gente.malla(8.4 + dt)
                q = [V[np.unique(f.gente.F[f.gente.I == k])].mean(0) + g for k, n in enumerate(f.gente.noms) if n[0].startswith('lente')]
                o += q
            np.save(ru, np.array(o))
        M = np.load(ru)
        q = self.O + M @ self.E
        s = self.rs[cKDTree(self.rc).query(q[:, :2])[1]]
        libre, self.meta = np.ones(len(self.sitio), bool), np.full(len(self.sitio), -1)
        for k in np.argsort(-s):
            i = np.argmin(np.abs(self.sitio - s[k]) + 1e9 * ~libre)
            libre[i], self.meta[i] = False, k
        self.Q_ = q

    def linternas(self, t):
        """→ sitio en el mundo y brillo de cada una"""
        u = np.clip((t - self.sale) / 1.25, 0, 1)
        u = u * u * (3 - 2 * u)
        p = lambda x: np.interp(x, *self.paseo)
        s = self.sitio + np.maximum(0, p(t) - p(self.sale + .8))
        B = self.por(s)
        k = self.meta >= 0
        B[k] = self.Q_[self.meta[k], :2]
        X = self.A + (B - self.A) * u[:, None]
        n = np.stack([-(B - self.A)[:, 1], (B - self.A)[:, 0]], 1)
        X = X + n * (.16 * np.sin(np.pi * u) * np.where(np.arange(len(u)) % 2, 1, -1) * .6)[:, None]
        z = altura(X[:, 0], X[:, 1]) + 2.2
        z[k] += (self.Q_[self.meta[k], 2] - z[k]) * u[k] ** 3
        b = smooth(0, .10, t - self.enc) * self.br * (1 + .10 * np.sin(t * 7 + self.enc * 90))
        return np.c_[X, z], b

    def lienzo(self, t, o=None):
        o = o or self.ojo(t)
        D = o.fondo(2)
        C = self.C.copy()
        self.cielo_(C, o, t)
        # la montaña tapa las estrellas
        X, b = self.linternas(t)
        self.pared(C, o, D, t, X, b)
        self.noche_(C, o, t)
        cerca = t >= self.LLEGAN and o.d_ < 400
        self.luces(C, o, D, X, np.where(self.meta >= 0, 0, b) if cerca else b)
        if cerca:
            self.personas(C, o, t)
        return C

    def cielo_(self, C, o, t):
        q = np.nonzero(self.nk <= t)[0]
        if len(q):
            r = MO.toma(MU.pon_cielo(o, self.sk), q)
            dibuja(C, r, 0, len(q), MO.diente(), SS, U, prog=np.clip((t - self.nk[q]) / .14, 0, 1))
        e = self.es
        c = e['v'] @ o.M
        k = (c[:, 2] > .1) & (e['t'] <= t)
        P = np.stack([o.cx + o.f * c[k, 0] / c[k, 2], o.cy - o.f * c[k, 1] / c[k, 2]], -1)[:, None]
        br = np.clip(.42 + .42 * e['m'][k], .4, 1.7) * (1 + .15 * np.sin(5 * t + e['f'][k]))
        r = MO.registro(P, np.clip(1.5 + 1.0 * e['m'][k], 1.6, 4.6), np.clip(c_(126, 136, 168) * br[:, None], 0, 250), e['s'][k], 0)
        r['tipo'][:] = PLANO
        dibuja(C, r, 0, int(k.sum()), MO.diente(), SS, U)

    def noche_(self, C, o, t):
        """al llegar, lo que queda más allá del canto de la losa se pinta de nuevo: el vacío y las crestas del otro lado"""
        if t < 7.85:
            return
        f = self.gente()
        if not hasattr(self, 'nv'):
            fi = self.ojo_final()
            p = MO.centro(MU.pon_cielo(fi, f.sk))
            y = np.linspace(-2.6, 3.4, 40)                                                      # por dónde se ve el canto cuando empieza a pintarlo
            q = self.O + np.stack([f.canto(y), y, -y / np.tan(np.radians(57))], 1) @ self.E - self.ojo(7.95).o
            q = q @ fi.M
            x, y = fi.cx + fi.f * q[:, 0] / q[:, 2], fi.cy - fi.f * q[:, 1] / q[:, 2]
            k = np.argsort(y)
            g = p[:, 0] - np.interp(p[:, 1], y[k], x[k])                                         # a qué distancia de él queda cada trazo
            self.nv = np.where(g > -60, 7.86 + .80 * np.clip(g / 1500, 0, 1) + .07 * (f.sk['fase'] - 1) + .045 * np.random.default_rng(12).random(len(g)), 99.0)
        f.capa_fondo(C, o, self.nv, t)

    def personas(self, C, o, t):
        """de lejos, seis grupos de tres; al llegar, solo los tres que esperan turno"""
        f, cam = self.gente(), self.cerca(o)
        lejos = 1 - (3.39 / max(o.d_, 3.39)) ** .8 if t < self.LLEGA else 0.0
        f.losa(C, t, cam, lejos, o.d_, self)
        gr = []
        for g, dt in self.GRUPOS:
            c = RA.CamaraB(W, H, cam.o - g, cam.mira - g, cam.lente)
            q = c.pon(np.array([(0, .2, .2)]))[0]
            if not any(g) or (o.d_ > 9 and q[2] > 5 and -300 < q[0] < W + 300 and -300 < q[1] < H + 300):
                gr.append((q[2], dt, c))
        for _, dt, c in sorted(gr, key=lambda x: -x[0]):
            f.grupo(C, t + dt, c, lejos)

    def base(self):
        """lo que se encuentra la escena siguiente: todo lo que hay detrás de la losa y de la gente"""
        t = self.LLEGA
        o = self.ojo(t)
        D = o.fondo(2)
        C = self.C.copy()
        self.cielo_(C, o, t)
        X, b = self.linternas(t)
        self.pared(C, o, D, t, X, b)
        self.noche_(C, o, t + 1)
        return C

    def pared(self, C, o, D, t, X, b):
        luz = 11.0 * (o.d_ / 2000) ** .27                                                               # de lejos la mancha de luz se exagera; de cerca es la de una linterna
        cer = float(np.clip(.3 * o.d_, 1.2, 7))
        r = MU.visibles(o, self.h, D, 2, wmin=1.2, wmax=150, cerca=cer)
        i = r['id']
        q = np.nonzero(self.nace[i] <= t)[0]
        # tapa: lo que hay entre pincelada y pincelada es lienzo, no cielo
        m = cv2.resize(cv2.GaussianBlur((D > 0).astype(F32), (0, 0), 1.0), (W * SS, H * SS), interpolation=cv2.INTER_CUBIC) > .5
        C[m] = np.minimum(C[m], c_(15, 17, 30))
        if not len(q):
            return
        if t < 6.7:
            self.collado(C, o, D, t, m, cer)
        r = MO.toma(r, q)
        i = i[q]
        le = float(smooth(.80, 1.60, t) * (1 - smooth(5.45, 6.75, t)))                                 # mientras se lee el nombre de otra, la raya se queda en sombra
        if le > 0:
            r['c0'] = r['c1'] = (r['c0'] * (1 - le * np.clip(self.h['ba'][i], 0, 1)[:, None] * c_(.46, .44, .30))).astype(F32)
        hay = (b > 0).any()
        if hay:
            k = np.array((0, .10, .30, .75, 1, 1), F32)[self.h['niv'][i]][:, None]                    # el brochazo ancho apenas se entera; la luz se pinta con pincel fino
            r['c0'] = r['c1'] = np.clip(r['c0'] + k * (1 - .6 * le) * self.calor(self.h['Q'][i, 2].astype(np.float64), X, b, luz)[:, None] * self.h['alb'][i] * AL, 0, 252).astype(F32)
        p = np.clip((t - self.nace[i]) / self.dura, 0, 1)
        dibuja(C, r, 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - p) ** 1.6).astype(F32))
        if hay:
            l = MU.visibles(o, self.hl, D, 2, wmin=1.2, wmax=70, cerca=cer)
            i = l['id']
            s = self.calor(self.hl['Q'][i, 2].astype(np.float64), X, b, luz)
            q = np.nonzero(s > 16 + 26 * (i * .618 % 1))[0]                                           # en la penumbra, solo unas cuantas
            if len(q):
                l = MO.toma(l, q[np.argsort(s[q], kind='stable')])
                i = l['id']
                s = self.calor(self.hl['Q'][i, 2].astype(np.float64), X, b, luz)
                al = self.hl['alb'][i]
                al = al + (c_(1.0, .90, .66) * (.80 + .22 * (al.mean(1, keepdims=True) - .5)) - al) * .80 * le
                l['c0'] = l['c1'] = np.clip(l['c0'] * (1 - .62 * s / (s + 45))[:, None] + s[:, None] * al * AL * 1.12, 0, 252).astype(F32)
                l['seco'][:] = np.clip(.75 - s / 260, .12, .75)
                if le > 0:                                                                            # y en la raya, pinceladas cortas: que no se salgan de la letra
                    Q = l['P'].reshape(len(i), -1, 2)
                    m = Q.mean(1, keepdims=True)
                    l['P'] = (m + (Q - m) * (1 - .62 * le * self.bl[i])[:, None, None]).reshape(-1, 2).astype(F32)
                dibuja(C, l, 0, len(i), MO.diente(), SS, U)
        if o.d_ < 1500:                                                                               # la Banda Amarilla de cerca
            r = MU.visibles(o, self.hf, D, 2, wmin=1.0, wmax=120, cerca=cer, tol=4.0)
            i = r['id']
            if len(i):
                s = (1 - .6 * le) * self.calor(self.hf['Q'][i, 2], X, b, luz)[:, None]
                c = r['c0'] + (self.hf['oc'][i] - r['c0']) * float(smooth(3.6, 7.5, o.d_)) * OCRE                 # hasta llegar manda el ocre de la capa; de cerca, cada piedra
                c = c * (1 - le * self.hf['ba'][i][:, None] * c_(.46, .44, .30))
                r['c0'] = r['c1'] = np.clip(c * (1 - .55 * s / (s + 60)) + s * self.hf['alb'][i] * AL, 0, 252).astype(F32)
                az = (self.hf['sem'][i] % 1000) / 1000
                dibuja(C, r, 0, len(i), MO.diente(), SS, U, prog=(np.clip((r['w0'] - 4.2 - 3.4 * az) / 2.6, 0, 1) * self.toca(self.hf, i, o.d_)).astype(F32))
            self.repisas(C, o, D, X, b, luz, cer, le)

    def collado(self, C, o, D, t, m, cer):
        """el de la izquierda se ve tan de canto que el pincel, al encogerse junto a la cresta, no llegaba. Una mano por debajo, sin encogerlo y sin salirse de la silueta"""
        if not hasattr(self, 'co'):
            a = self.ojo(3.3)
            r = MU.visibles(a, self.h, a.fondo(2), 2, wmin=1.2, wmax=150, cerca=cer, corta=1e9)
            c = MO.centro(r)
            self.co = np.sort(r['id'][(c[:, 0] < 330) & (c[:, 1] > 380) & (c[:, 1] < 490)])
        r = MU.visibles(o, {k: v[self.co] for k, v in self.h.items()}, D, 2, wmin=1.2, wmax=150, cerca=cer, corta=1e9)
        n = self.co[r['id']]
        q = np.nonzero(self.nace[n] <= t)[0]
        if len(q):
            antes = C.copy()
            dibuja(C, MO.toma(r, q), 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - np.clip((t - self.nace[n[q]]) / self.dura, 0, 1)) ** 1.6).astype(F32))
            C[~m] = antes[~m]

    @staticmethod
    def calor(Q, X, b, r=11.0, g=215.0):
        """cuánta luz le dan las linternas a la piedra que tienen cerca"""
        a = cKDTree(X)
        d, j = a.query(Q, k=6, distance_upper_bound=8.6 * r, workers=-1)
        w = np.where(np.isfinite(d), 1 / (1 + (d / r) ** 2) ** 1.55, 0) * np.append(b, 0)[j]
        s = w.sum(1)
        return (g * s / (1 + .95 * s)).astype(F32)

    def luces(self, C, o, D, X, b):
        P, z = o.pon(X.copy())
        d = np.linalg.norm(X - o.o, axis=1)
        ix, iy = np.clip((P[:, 0] / 2).astype(int), 0, D.shape[1] - 1), np.clip((P[:, 1] / 2).astype(int), 0, D.shape[0] - 1)
        Dm = np.where(D > 0, D, 1e9)
        k = (z > 3) & (P[:, 0] > -60) & (P[:, 0] < W + 60) & (P[:, 1] > -60) & (P[:, 1] < H + 60) & (d < Dm[iy, ix] * 1.01 + 22) & (b > .02)
        k = np.nonzero(k)[0]
        if not len(k):
            return
        k = k[np.argsort(-z[k])]
        w = np.maximum(3.1, 32 * (3.4 / np.maximum(z[k], 3.4)) ** .416) * np.clip(b[k], .5, 1.2)
        s = self.sem[k]
        an = s % 628 / 100
        q = P[k][:, None] + np.stack([np.cos(an), np.sin(an)], -1)[:, None] * (np.array((-.5, .5))[:, None] * w[:, None, None] * .5)      # cada toque, en su dirección
        dibuja(C, MO.registro(q, w * 2.7, c_(214, 142, 62), s, .90), 0, len(k), MO.diente(), SS, U)
        dibuja(C, MO.registro(q, w * 1.55, c_(250, 196, 112), s + 1, .25), 0, len(k), MO.diente(), SS, U)
        dibuja(C, MO.registro(P[k][:, None], w * .95, c_(255, 246, 222), s + 2, .0), 0, len(k), MO.diente(), SS, U)

    def fuerza(self, t):
        return NOCHE


NOCHE = dict(tiza=(.30, .26, .20), hueco=.8, borde=.9, tono=.3)

if __name__ == '__main__':
    import time
    e = Nombre()
    e.empieza(np.ones((H * SS, W * SS, 3), F32) * c_(13, 14, 25))
    if sys.argv[1] == 'lamina':                                                      # el cuadro quieto de la propuesta: la fila ya en su sitio y la cámara sin moverse
        im = MO.acaba(MO.reduce2(e.lienzo(7.6, e.ojo(0))), **NOCHE)
        cv2.imwrite(sys.argv[2], np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), [1, 95])
        sys.exit()
    for t in [float(x) for x in sys.argv[1].split(',')]:
        a = time.time()
        im = MO.acaba(MO.reduce2(e.lienzo(t)), **NOCHE)
        cv2.imwrite(f"{os.environ.get('LHOTSE_VER', MO.SALIDA)}/nombre_{t:05.2f}.jpg", np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), [1, 92])
        print(t, f'{time.time() - a:.1f} s', flush=True)
