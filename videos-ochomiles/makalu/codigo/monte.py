"""monte.py — la montaña entera: el primer plano y el final.

Al principio el pincel levanta la montaña de un tirón: sube por la arista izquierda hasta la cima y cae por la derecha. Al final la cámara se
aleja del trazo donde ha pasado todo, y ese trazo es uno de los que forman la montaña. La escala es de verdad: los 5632 píxeles que mide de ancho
son 20 del cuadro, así que entre el primer fotograma del alejamiento y el último hay 337 veces.
"""
import cv2
import numpy as np

from base import F32, blur, lum, smooth
from cuadro import lienzo
from escenas import FIN, GOLPE, LATIDO, Mundo, aleteo, g, golpes, muelle, pasa, rendija, ss, trazo
from motor import CA, SAL, H, W, acabado, acerca, arrastra, carga, reduce_, ritmo
from negro import ANCHO, INDIGO, NOCHE, huella, malla
from pintor import dibuja


def llamas(reg):
    """dónde hay cielo y a qué distancia del filo: junto a la roca la pintura no se mueve"""
    cie = (reg <= 1).astype(np.uint8)
    d = cv2.distanceTransform(cie, cv2.DIST_L2, 5).astype(F32)
    return cv2.resize(np.clip((d - 8) / 120, 0, 1), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)


# ------------------------------------------------------------------ el principio
class Principio:
    """de 0 a 6,9 s"""

    def __init__(self):
        self.t_ = trazo()
        z, R = carga('paisaje')
        self.w, self.h, self.SS, self.U = int(z['W']), int(z['H']), int(z['SS']), float(z['U'])
        self.ac = acabado('paisaje')
        reg = z['reg']
        self.roca = (reg >= 2)
        # primero el cielo, después lo demás: cada parte, en el orden en que la pintó la mano
        p0 = R['P'][R['ini']]
        ix, iy = np.clip(p0[:, 0].astype(int), 0, self.w - 1), np.clip(p0[:, 1].astype(int), 0, self.h - 1)
        filo = np.argmax(reg >= 1, 0)[ix]
        en = (p0[:, 1] > np.argmax(self.roca, 0)[ix] + 2) | (reg[iy, ix] >= 1)               # todo lo que queda bajo el filo, niebla y sierra del fondo incluidas
        # y al final, como en el cuadro, el pincel fino vuelve al cielo y lo recorta contra la roca
        recorta = ~en & (filo - p0[:, 1] < 46) & (R['w0'] < 9)
        self.sub = {}
        for k, m in (('cielo', ~en), ('monte', en | recorta)):
            q = {c: v[m] for c, v in R.items() if c != 'P'}
            q['P'] = R['P']
            c = q['w0'] ** 1.15
            self.sub[k] = [q, np.cumsum(c) / c.sum(), 0, len(c)]
        self.C = np.repeat(np.repeat(lienzo(self.w, self.h), self.SS, 0), self.SS, 1).astype(F32)
        # la arista, y las coordenadas del trazo que la recorre: s a lo largo, d hacia dentro
        y = np.argmax(self.roca, 0).astype(F32)
        y[~self.roca.any(0)] = self.h
        r1, r2 = (cv2.GaussianBlur(y[None], (0, 0), s, borderType=cv2.BORDER_REPLICATE)[0] for s in (7, 95))
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(F32)
        self.cima = int(np.argmin(r1[self.w // 5:self.w * 4 // 5]) + self.w // 5)
        d0 = yy - r1
        base = r1 + (r2 - r1) * smooth(0, 420, d0)
        pe = np.gradient(cv2.GaussianBlur(r2[None], (0, 0), 40)[0])
        co = 1 / np.sqrt(1 + pe ** 2)
        self.d = (yy - base) * co[None]
        self.filo = (yy - cv2.GaussianBlur(y[None], (0, 0), 1.6, borderType=cv2.BORDER_REPLICATE)[0]) * co[None]     # la cresta de verdad, con su diente
        self.s = np.cumsum(np.hypot(1, pe)).astype(F32)[None].repeat(self.h, 0)
        self.S = float(self.s[0, -1])
        self.sc = float(self.s[0, self.cima])
        T = np.asarray(huella())
        u, v = (1500 + 1.5 * self.d) % (ANCHO - 2), ((self.s + .35 * self.d) / 4 * 1.0 + 900) % (T.shape[0] - 2)
        q = cv2.remap(np.ascontiguousarray(T), u.astype(F32), v.astype(F32), cv2.INTER_LINEAR).astype(F32)
        self.c, self.a, self.dx, self.br = ((q[..., i] - 128) / 32 for i in range(4))
        e = smooth(-1.3, 1.9, self.br)
        r = np.maximum(0, self.dx) * (.55 + .45 * smooth(-.6, 1.4, self.a))
        f = smooth(1.3, 3.0, self.dx) * smooth(0, 1.5, self.a)
        br = np.clip(.05 + .04 * self.a + e * (.27 * r + .62 * f), 0, None)
        self.negro = (NOCHE * (1 + .1 * self.a)[..., None] + INDIGO * br[..., None] * 1.25).astype(F32)
        self.puesto = False
        self.M = llamas(reg)
        self.im = None

    def pinta(self, k, q):
        R, t, i, n = self.sub[k]
        m = int(np.searchsorted(t, q)) if q < 1 else n
        if m > i:
            dibuja(self.C, R, i, m, self.ac.diente, self.SS, self.U)
            self.sub[k][2] = m

    def cobertura(self, t):
        """lo que lleva hecho el pincel: un tirón hasta la cima, un respiro de nada, y la caída"""
        if t < 1.05:
            s = -250 + (self.sc + 250) * pasa(t / 1.05, 1.5, 1.7)
        else:
            s = self.sc + (self.S + 900 - self.sc) * pasa((t - 1.05) / .95, 1.25, 1.5)
        # cada cerda llega cuando puede: las de fuera y las de abajo, más tarde
        fr = s - self.s - 260 * smooth(0, 900, self.d) + 105 * self.c
        L = 2.6 * smooth(-60, 330, fr) - 2.8 * smooth(130, -160, fr)
        L = L - 5.2 * smooth(7, -7, self.filo + 3.0 * self.c)                              # el filo, con alguna cerda de más
        return np.where(self.d < -60, 0, smooth(-.34, .34, self.c + 1.55 * L)).astype(F32)

    def base(self, t):
        if t < 2.05:
            self.pinta('cielo', .035 + .965 * ritmo((t + .04) / 1.75))
            f = float(smooth(.0, 1.9, t))
            a = reduce_(self.C, self.w, self.h)
            c = self.cobertura(t)[..., None]
            a = a * (1 - .35 * blur(c[..., 0], 9 * self.U))[..., None]
            a = a + (self.negro - a) * c
            return self.ac.aplica(a, .8 * f, f, .7 * f, (f, f, f), .4 + .6 * f, f, f)
        if not self.puesto:
            self.pinta('cielo', 1.0)
            c = cv2.resize(self.cobertura(2.05), None, fx=self.SS, fy=self.SS, interpolation=cv2.INTER_CUBIC).clip(0, 1)[..., None]
            n = cv2.resize(self.negro, None, fx=self.SS, fy=self.SS, interpolation=cv2.INTER_CUBIC)
            self.C += (n - self.C) * c
            self.puesto = True
        x = (t - 2.05) / 3.55
        q = ritmo(x)
        if x < 1 or self.im is None:
            self.pinta('monte', q)
            f = float(smooth(.35, 1.0, x))
            self.im = self.ac.aplica(reduce_(self.C, self.w, self.h), .8 + .2 * f, 1.0, .7 + .3 * f, (1, 1, 1), 1.0, 1.0, 1.0)
        return self.im

    def cuadro(self, t, mundo):
        im = self.base(t)
        k = pasa((t - g(0, 7.25)) / (g(1) - g(0, 7.25)), 2.3, 1.0)                       # la cámara cae detrás del pincel
        z = (1 / 1.2) * (1 + .055 * t / GOLPE + .10 * np.exp(-t / .55) * (1 - k)) * np.exp(1.35 * k)
        gi = .86 * k
        x0, y0 = self.w / 2 + 8 * np.sin(.7 * t), self.h / 2
        x1, y1 = self.w * .5 + self.w * .215, self.h * .5 + self.h * .10
        cx, cy = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
        c, s = np.cos(-gi), np.sin(-gi)
        j, i = np.meshgrid(np.arange(W, dtype=F32) + .5 - W / 2, np.arange(H, dtype=F32) + .5 - H / 2)
        mx, my = (j * c - i * s) / z + cx, (j * s + i * c) / z + cy
        q = (slice(4, None, 8),) * 2
        vx, vy = aleteo(self.M, 8.5, 250, 300, -1.15)(t)(mx[q], my[q])
        mx, my = mx + cv2.resize(vx.astype(F32), (W, H)), my + cv2.resize(vy.astype(F32), (W, H))
        o = np.clip(cv2.remap(im, (mx - .5).astype(F32), (my - .5).astype(F32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 255)
        if k > .02:
            o = arrastra(o, 0, 170 * k * (1 - k) * 4 * .5 + 60 * k)
        # detrás del título la roca se oscurece un poco
        l = t / LATIDO
        k = ss(2.6, 3.8, l) * ss(8.7, 8.0, l)
        if k > 0:
            j, i = np.meshgrid(np.arange(W, dtype=F32) - 960, np.arange(H, dtype=F32) - 925)
            o = o * (1 - .52 * k * np.exp(-((j / 430) ** 2 + (i / 135) ** 2) ** 1.3))[..., None]
        # y el pincel llega de arriba, mucho más grande de lo que parecía
        u = (t - g(0, 7.55)) / (g(1) - g(0, 7.55))
        if u > 0:
            cam = mundo.camara(t, False)
            X, Y = malla(cam)
            px, py = np.meshgrid(np.arange(W // 8) * 8 + 4 - W / 2, np.arange(H // 8) * 8 + 4 - H / 2)
            fr = -950 + 2100 * pasa(u, 1.9, 1.15) + 130 * np.sin(px / 210 + 1) + 80 * np.sin(px / 83)
            L = 3.1 - 6.3 * smooth(fr - 330, fr + 250, py)
            o = self.t_.revela(o, L, cam)
            c0, c1 = mundo.camara(t - 1 / 60, False), mundo.camara(t + 1 / 60, False)
            o = o + (arrastra(o, 0, (c1[1] - c0[1]) * .5) - o) * self.t_.cov[..., None]
        return o


# ------------------------------------------------------------------ el final
P0, ANG, ANCHO_P, LARGO_T = (1010.0, 742.0), .16, 20.0, 40000.0                          # el trazo, en el cuadro: centro, inclinación, ancho; y su largo en el trazo
P1 = (1074.0, 780.0)                                                                       # el siguiente
CEN = (2816.0, 20000.0)
KT = ANCHO / ANCHO_P
Z_FIN = 1 / 1.2


class Final:
    """de 75,9 a 88 s"""

    def __init__(self, mundo):
        self.m, self.t_ = mundo, trazo()
        z, self.R = carga('montana')
        self.w, self.h, self.U = int(z['W']), int(z['H']), float(z['U'])
        self.ac = acabado('montana')
        self.M = llamas(z['reg'])
        self.fin = cv2.imread(f'{SAL}/c_montana.png')[..., ::-1].astype(F32)
        P, ini, cnt = self.R['P'], self.R['ini'], self.R['cnt']
        self.x0, self.x1 = np.minimum.reduceat(P[:, 0], ini) - self.R['w0'], np.maximum.reduceat(P[:, 0], ini) + self.R['w0']
        self.y0, self.y1 = np.minimum.reduceat(P[:, 1], ini) - self.R['w0'], np.maximum.reduceat(P[:, 1], ini) + self.R['w0']
        self.limpio = None
        self.maestro = None
        self.pir = {}
        # la cámara: un zoom puro alrededor de un punto de la pantalla
        self.t0 = g(11)
        cam = mundo.camara(self.t0, False)
        self.gi0 = cam[3]
        self.pc0 = self.a_cuadro(cam[0], cam[1])
        self.z0 = KT * cam[2]
        r = self.z0 / Z_FIN
        self.F = np.array((self.w / 2, self.h / 2)) / (1 - r) - self.pc0 * r / (1 - r)

    # el trazo ↔ el cuadro
    def a_cuadro(self, X, Y, p=P0):
        a, b = (X - CEN[0]) / KT, (Y - CEN[1]) / KT
        c, s = np.cos(ANG), np.sin(ANG)
        return np.array((p[0] + a * c - b * s, p[1] + a * s + b * c))

    def camara(self, t):
        """→ centro en el cuadro, zoom (píxeles de pantalla por píxel del cuadro), giro de la pantalla respecto al cuadro"""
        l = (t - self.t0) / LATIDO
        T, Q = (0, .6, 1, 2, 3, 4, 4.8, 5.6, 6.4, 7.2, 8.0, 8.6, 9.0, 10.2, 12.4, 16), (0, .035, .10, .34, .68, 1.12, 1.55, 2.30, 3.30, 4.28, 4.98, 5.27, 5.36, 5.49, 5.72, 5.815)
        from scipy.interpolate import PchipInterpolator
        if not hasattr(self, '_q'):
            self._q = PchipInterpolator(T, np.array(Q) / 5.815 * np.log(self.z0 / Z_FIN))
        q = float(self._q(np.clip(l, 0, 17)))
        z = self.z0 * np.exp(-q)
        # al principio la pantalla está girada como el trazo; al final, derecha
        gi = (ANG + self.gi0) * (1 - ss(1.0, 5.2, q))
        c = self.F + (self.pc0 - self.F) * self.z0 / z
        return c, z, gi

    def en_trazo(self, c, z, gi, p=P0):
        """la misma cámara, vista desde el trazo"""
        d = np.array(c) - p
        co, s = np.cos(ANG), np.sin(ANG)
        return CEN[0] + KT * (d[0] * co + d[1] * s), CEN[1] + KT * (-d[0] * s + d[1] * co), z / KT, gi - ANG

    # la montaña a cualquier tamaño
    def trazos(self, c, z, gi, SS=2):
        """vuelve a dar las pinceladas que caen en la pantalla, a su tamaño de ahora"""
        co, s = np.cos(gi), np.sin(gi)
        r = np.hypot(W, H) / 2 / z + 4
        q = np.nonzero((self.x1 > c[0] - r) & (self.x0 < c[0] + r) & (self.y1 > c[1] - r) & (self.y0 < c[1] + r))[0]
        C = np.zeros((H * SS, W * SS, 3), F32) + (30, 32, 44)
        if len(q):
            R = self.R
            ini, cnt = R['ini'][q], R['cnt'][q]
            de = np.repeat(ini - np.r_[0, np.cumsum(cnt)[:-1]], cnt) + np.arange(cnt.sum())
            P = R['P'][de] - np.array(c, F32)
            P = np.stack([(P[:, 0] * co + P[:, 1] * s) * z + W / 2, (-P[:, 0] * s + P[:, 1] * co) * z + H / 2], 1).astype(F32)
            d = {k: R[k][q] for k in ('c0', 'c1', 'tipo', 'sem', 'seco', 'masc')}
            d.update(P=P, ini=np.r_[0, np.cumsum(cnt)[:-1]].astype(np.int64), cnt=cnt, w0=R['w0'][q] * F32(z), w1=R['w1'][q] * F32(z))
            dibuja(C, d, 0, len(q), self._die(), SS, self.U * z)
        return cv2.resize(C, (W, H), interpolation=cv2.INTER_AREA)

    def _die(self):
        if not hasattr(self, 'die'):
            a = np.random.default_rng(8).standard_normal((H, W)).astype(F32)
            a = blur(a, .8)
            self.die = a / a.std()
        return self.die

    def _acabado(self):
        """lo que el acabado le hace al cuadro, para llevarlo también a los tamaños intermedios"""
        if self.limpio is None:
            S2 = 2
            C = np.repeat(np.repeat(lienzo(self.w, self.h), S2, 0), S2, 1).astype(F32)
            dibuja(C, self.R, 0, len(self.R['cnt']), self.ac.diente, S2, self.U)
            self.limpio = reduce_(C, self.w, self.h)
            self.dif = self.fin - self.limpio
        return self.dif

    def mapa(self, c, z, gi):
        j, i = np.meshgrid(np.arange(W, dtype=F32) + .5 - W / 2, np.arange(H, dtype=F32) + .5 - H / 2)
        co, s = np.cos(gi), np.sin(gi)
        return (j * co - i * s) / z + c[0], (j * s + i * co) / z + c[1]

    def fondo(self, t, c, z, gi):
        mx, my = self.mapa(c, z, gi)
        d, n = golpes(t)
        q = (slice(4, None, 8),) * 2
        x, y = mx[q], my[q]
        fu = np.exp(-d / .7) * min(d / .10, 1) if n >= 12 else 0.0                             # con el último golpe el fuego se levanta
        vx, vy = aleteo(self.M, 8.5 * ss(9, 1.6, z) * (1 + 1.1 * fu), 250, 300, -1.15)(t)(x, y)
        if n >= 12:                                                                          # el golpe corre por la montaña y mueve cada pincelada
            rr = np.hypot(x - P1[0], y - P1[1]) + 1
            on = np.sin((rr - 2600 * d) / 46) * np.exp(-((rr - 2600 * d) / 150) ** 2) * 14 * np.exp(-d / .55)
            vx, vy = vx + on * (x - P1[0]) / rr, vy + on * (y - P1[1]) / rr
        mx, my = mx + cv2.resize(vx.astype(F32), (W, H)), my + cv2.resize(vy.astype(F32), (W, H))
        lee = lambda im, k=1.0: cv2.remap(im, (mx * k - .5).astype(F32), (my * k - .5).astype(F32), cv2.INTER_CUBIC if k * 1 / z <= 1.3 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
        a = lee(self.fin)
        f = ss(1.02, 1.45, z)
        if f > 0:
            b = self.trazos(c, z, gi)
            b = b + lee(self._acabado()) * ss(7, 1.6, z)
            a = a + (b - a) * f
        if fu > .01:
            m = cv2.remap(self.M, (x / 4 - .5).astype(F32), (y / 4 - .5).astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            a = a * (1 + .34 * fu * cv2.resize(np.clip(3 * m, 0, 1), (W, H)))[..., None]
        return np.clip(a, 0, 255)

    def negro(self, A, t, c, z, gi, p, *a, **k):
        """de lejos el trazo mide cuatro dedos: se da más grande y se encoge, para que ni las cerdas ni las luces parpadeen"""
        f = 1100 / (LARGO_T * 1.12 * z / KT)
        f = max([q for q in (2, 3, 4, 5, 6, 8) if q <= f], default=1)
        if f == 1:
            return self._negro(A, t, c, z, gi, p, 1, *a, **k)
        co, s = np.cos(gi), np.sin(gi)
        d = np.array(p) - c
        w, h = W // f, H // f
        x0 = int(np.clip(round((d[0] * co + d[1] * s) * z + W / 2 - w / 2), 0, W - w))
        y0 = int(np.clip(round((-d[0] * s + d[1] * co) * z + H / 2 - h / 2), 0, H - h))
        x, y = (x0 + w / 2 - W / 2) / z, (y0 + h / 2 - H / 2) / z
        B = np.clip(cv2.resize(A[y0:y0 + h, x0:x0 + w], (W, H), interpolation=cv2.INTER_CUBIC), 0, 255)
        o = self._negro(B, t, np.array((c[0] + x * co - y * s, c[1] + x * s + y * co)), z * f, gi, p, f, *a, **k)
        A = A.copy()
        A[y0:y0 + h, x0:x0 + w] += cv2.resize(o - B, (w, h), interpolation=cv2.INTER_AREA)
        return np.clip(A, 0, 255)

    def _negro(self, A, t, c, z, gi, p, f, quien, frente=None, brillo=1.0):
        """pone el trazo, entero, con sus rendijas encendidas"""
        cam = self.en_trazo(c, z, gi, p)
        X, Y = malla(cam)
        x, y = X - CEN[0], Y - CEN[1]
        L = np.full(X.shape, 3.1, F32)
        esc = cam[2]
        lej = esc / f                                                                       # a qué escala se ve de verdad
        pu = float(ss(.055, .012, lej))                                                      # cuánto tiene ya de punto de luz
        if quien:
            o = np.zeros_like(X)
            es = list(self.m.e.values())
            B = None
            for i, e in enumerate(es):
                tr = REP.get(type(e).__name__)
                if tr is None:
                    continue
                pz = e.p[1] if isinstance(e.p, list) else e.p
                rx, ry = 1500 + 480 / esc / 8, 1100 + 480 / esc / 8
                if not ((np.abs(X - pz.cx) < rx) & (np.abs(Y - pz.cy) < ry)).any():
                    continue
                tv = t if type(e).__name__ == 'Invierno' and t < g(11, 1.6) else tr
                a = e.abierto(tv, X, Y) * ((np.abs(X - e.cx) < 1250) & (np.abs(Y - e.cy) < 820))
                if pu > 0:                                                                   # de lejos cada rendija es un punto de luz: no se pierde por ser pequeña
                    ra = 2.1 / lej
                    xm = e.cx + (e.S if type(e).__name__ in ('Kukuczka', 'Invierno') else 0)
                    a = np.maximum(a, pu * smooth(1.15, .55, np.hypot(X - xm, 1.0 * (Y - e.cy)) / ra))
                if a.max() < .02:
                    continue
                q = np.repeat(np.repeat(a > o, 8, 0), 8, 1)
                im = e.toma(tv, cam) if esc > .45 else self._lejos(e, tr, cam, lej, pu)
                A = np.where(q[..., None], im, A)
                o = np.maximum(o, a)
            L = 3.1 - 6.3 * o
        # una pincelada de verdad: algo curva, con más presión en medio, y seca y deshilachada al soltar
        fa, sg = (0.0, 1.0) if quien else (2.3, -.7)
        xc = x - sg * 1700 * (y / 20000) ** 2 + 70 * np.sin(y / 2100 + fa) + 40 * np.sin(y / 800 + 1) + 150 * np.sin(y / 5200 + 2 * fa)
        an = 2760 * (.80 + .20 * smooth(-20000, -13500, y)) * (1 - .30 * smooth(12500, 20500, y))
        bo = smooth(an - 200, an + 90, np.abs(xc))
        he = np.sin(xc / 47 + 2.1 * np.sin(xc / 173 + fa)) + .6 * np.sin(xc / 19.7 + 1.7 * np.sin(xc / 97))
        me = .56 + .17 * np.sin(xc / 610 + 2.2 + fa) + .10 * np.sin(xc / 131 + 2 * fa) + .17 * he      # a cada hebra se le acaba la pintura en un sitio
        ex = np.maximum(smooth(-18700, -19900, y + 1500 * me), smooth(-500, 500, y - 13600 - 8200 * me - 1200 * np.sin(xc / 900 + fa)) * smooth(15100, 15900, y))
        L = L - 6.4 * np.maximum(bo, ex)
        L = np.where((np.abs(x) > 5600) | (np.abs(y) > LARGO_T * .56), -9, L)
        if frente is not None:
            L = L - 6.4 * smooth(frente - 2200, frente + 900, y + 900 * np.sin(x / 420))
        o = self.t_.revela(A, L, cam, brillo=brillo)
        if pu > 0:                                                                            # el lomo de la pintura, que de lejos también brilla
            s = .55 * np.maximum(0, np.sin(xc / 430 + 1.2 + fa) * np.sin(xc / 1010 + .5)) + .9 * smooth(-an + 60, -an + 330, xc) * smooth(-an + 900, -an + 380, xc)
            s = cv2.resize((pu * s * smooth(-20000, -12000, y) * (3.1 - L < 1)).astype(F32), (W, H)) * self.t_.cov
            o = o + INDIGO * (.42 * brillo * s)[..., None]
        return np.where((self.t_.cov > .003)[..., None], o, A)

    def _lejos(self, e, tr, cam, lej, pu):
        """el cuadro de una rendija, ya encogido"""
        k = (type(e).__name__, int(np.floor(np.log2(1 / cam[2]))))
        if isinstance(e.p, list):
            es = [(p, 0) for p in e.p]
        else:
            es = [(e.p, 0)]
        A = np.zeros((H, W, 3), F32) + (240, 200, 140)
        for p, _ in es:
            im = p.terminado()
            q = (p.nombre, k[1])
            if q not in self.pir:
                f = max(2.0 ** -k[1] * 1.0, 8 / im.shape[1])
                self.pir[q] = cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
            r = self.pir[q]
            par, p.par = p.par, 0.0
            mx, my = p.a_mapa(cam)
            p.par = par
            f = r.shape[1] / p.w
            a = cv2.remap(r, (mx * f - .5).astype(F32), (my * f - .5).astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            if len(es) == 1:
                A = a
            else:
                m = (mx > 0) & (mx < p.w)
                A = np.where(m[..., None], a, A)
        A = A * (1 + 1.1 * float(ss(.25, .02, lej))) + 40 * float(ss(.15, .02, lej))         # la luz que queda
        return np.clip(A + (np.array((255, 222, 165), F32) - A) * .72 * pu, 0, 255)

    def cuadro(self, t):
        c, z, gi = self.camara(t)
        x, _, e, w = self.en_trazo(c, z, gi)
        if abs(x - CEN[0]) + (W / 2 * abs(np.cos(w)) + H / 2 * abs(np.sin(w))) / e < 2380:           # todavía no se ve el borde
            A = np.zeros((H, W, 3), F32) + 20
        else:
            A = self.fondo(t, c, z, gi)
        d, n = golpes(t)
        o = self.negro(A, t, c, z, gi, P0, True, brillo=1 + .9 * np.exp(-d / .22) * (n == 11))
        if t >= g(12) - 1e-3:
            k = pasa((t - g(12) + 1 / 60) / .30, 1.1, 1.8)
            o = self.negro(o, t, c, z, gi, P1, False, frente=-LARGO_T * .55 + 1.12 * LARGO_T * k, brillo=1 + 1.2 * np.exp(-d / .3))
            # y alguien enciende una luz en él
            l = (t - g(12)) / LATIDO
            k = ss(1.5, 2.2, l) * (.86 + .14 * np.sin(9 * t) * np.sin(3.7 * t))
            q = self.a_cuadro(CEN[0], CEN[1] - 9000, P1) - c
            x, y = (q[0] * np.cos(gi) + q[1] * np.sin(gi)) * z + W / 2, (-q[0] * np.sin(gi) + q[1] * np.cos(gi)) * z + H / 2
            j, i = np.meshgrid(np.arange(W, dtype=F32) + .5 - x, np.arange(H, dtype=F32) + .5 - y)
            r = np.hypot(j, i)
            o = o + (np.array((255, 206, 130), F32) - o) * (k * (.95 * smooth(3.1, 1.2, r) + .22 * np.exp(-(r / 9) ** 1.2)))[..., None]
        # el alejamiento desenfoca los bordes
        _, z1, _ = self.camara(t + 1 / 60)
        _, z2, _ = self.camara(t - 1 / 60)
        if abs(z1 / z2 - 1) > .003:
            o = acerca(o, float(np.clip(z2 / z1 - 1, -.3, .3)) * .5)
        if n >= 11:
            f = 1.5 if n == 12 else 1.0
            y, s = f * 9 * np.exp(-d / .10) * np.cos(2 * np.pi * 8.5 * d), 1 + f * .012 * np.exp(-d / .16)
            if abs(y) > .05 or s > 1.0003:
                o = cv2.warpAffine(o, np.array([[s, 0, (1 - s) * W / 2], [0, s, (1 - s) * H / 2 - y]], F32), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        # la cama de la última frase: una pasada de negro, para que se lea sobre lo que sea
        return self.cama(o, t)

    def cama(self, o, t):
        l = (t - self.t0) / LATIDO
        k0, k1 = pasa((l - 4.45) / 1.0, 1.6, 1.8), pasa((l - 9.55) / .75, 1.6, 1.8)
        if k0 <= 0 or k1 >= 1:
            return o
        x, y = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))
        T = np.asarray(huella())
        if not hasattr(self, 'cm'):
            q = cv2.remap(np.ascontiguousarray(T), (3300 + 1.35 * (y - 972 + 5 * np.sin(x / 260))) % (ANCHO - 2), ((x + 400) / 4 + 2400) % (T.shape[0] - 2), cv2.INTER_LINEAR).astype(F32)
            self.cm = [(q[..., i] - 128) / 32 for i in range(4)]
        ca, al, dx, br = self.cm
        a, b = 300 - 100 + 1540 * k0, 300 - 200 + 1640 * k1
        L = 2.4 * smooth(64, 40, np.abs(y - 968 + 5 * np.sin(x / 260))) * smooth(a + 90, a - 150, x + 60 * np.sin(y / 17)) * smooth(b - 90, b + 120, x + 60 * np.sin(y / 14 + 1)) * smooth(270, 430, x + 50 * np.sin(y / 11)) - 1.75
        c = smooth(-.34, .34, ca * .8 + 1.55 * L)[..., None]
        v = np.clip(.05 + .04 * al + smooth(-1.3, 1.9, br) * .27 * np.maximum(0, -dx), 0, None)
        return o + (NOCHE + INDIGO * v[..., None] - o) * c


#  a qué hora está más abierta cada una: así se ven al alejarse. La de 1997 no se vuelve a encender
REP = dict(Kala=g(1, 7.7), Barun=g(2, 6), Tormenta=g(3, 5), Dos=g(4, 5), Tres=g(5, 5), Nueve=g(7, 7.9), Mulgrew=g(8, 4), Kukuczka=g(8, 8), Kitty=g(9, 4.4), Invierno=g(10, 8.6), Cuatro=g(6, 8.35))
