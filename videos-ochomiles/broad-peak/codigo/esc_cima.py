"""esc_cima.py — la misma cima, con el mismo encuadre, dos veces: 1957 y 1984. Y entre las dos, el Chogolisa.

1957: el atardecer entra como una franja y se traga a los que subían; en ese cielo suben los dos, primero el bulto y al final la cara; después, por el mismo camino, les sube la sombra de la Tierra.
Chogolisa: la ventisca se lleva a uno y luego al otro. No se ve ninguna caída: se ve romperse la nieve.
1984: sobre ese blanco, Diemberger con el brazo alrededor de nadie; y después, Julie Tullis.
"""
import sys

import cv2
import numpy as np

import guion as GU
import motor as MO
import piel
import raster as RA
from base import F32, Ctx, blur, lum, mix, smooth
from motor import CACHE, H, SALIDA, SS, U, W, c_

CAM = dict(ojo=(0.0, 1.60, 2.95), mira=(0.0, 1.405, 0), lente=70.0, corr=(-.105, 0.0))
CLAVE = 1.9
_A = {}


def actor(cual):
    if cual not in _A:
        _A[cual] = piel.carga([f'{SALIDA}cumbre{cual}_{k:02d}' for k in range(5)], [k * CLAVE for k in range(5)])
    return _A[cual]


def cuadro(nom):
    z = np.load(CACHE + f'cuadro_{nom}.npz')
    return {k: z[k] for k in MO.CAMPOS + ('P',)}


def tinta(reg, k, m):
    """k (por trazo, 0..1): cuánto se va cada pincelada hacia m · color"""
    for c in ('c0', 'c1'):
        reg[c] = reg[c] * (1 + k[:, None] * (c_(*m) - 1))


class Cima57(MO.Escena):
    nombre = 'cima57'
    Y0, AL = 352, 104                                      # por dónde entra el atardecer: una franja, a la altura del horizonte
    GORRO = np.array([115.0, 180.0])                        # hasta dónde llega Diemberger (0) y hasta dónde Buhl (1)
    LLEGAN = .80

    def __init__(self):
        super().__init__()
        self.cam = RA.CamaraB(W, H, **CAM)
        R = cuadro('cima57')
        self.quietas = [MO.Quieta(R, MO.oleada(R, self.donde, niveles=(0, .05, .10, .15, .20), dura=.10), tarda=np.clip(.05 + R['w0'] / 220, .05, .20))]
        self.A = actor('57')

    def donde(self, x, y):
        """el cielo: la franja cruza de un golpe, de la cima hacia atrás, y sin pararse se abre hasta tapar a los que subían"""
        a = self.t0
        d = np.abs(y - self.Y0 - 10 * np.sin(x / 210)) - self.AL
        fr = a - .02 + .42 * (1 - x / W)
        ab = fr + .10 + .62 * np.clip(d / 640, 0, 1) ** .62
        return np.where(d < 0, fr, ab)

    def encima(self, C, t):
        q = t - self.t0
        if q < self.LLEGAN:
            return C

        def nace(x, y, niv, r, quien):                                         # se pintan como llegan: subiendo. De un golpe, el bulto entero; luego suben la luz y el detalle, y la cara es lo último
            h = np.clip((H - y) / (H - self.GORRO[np.clip(quien, 0, 1)]), 0, 1)
            return self.t0 + self.LLEGAN + np.where(niv < 3, .22 * h, .20 + .96 * h ** 1.35 + .05 * (niv - 3.0)) + .09 * r + .02 * np.sin(x / 70.0) + .17 * (quien == 1) < t
        reg, V, Z = self.A.en(q, self.cam, nace=nace if q < 3.4 else None)
        self.dusk(C, reg, q)
        if len(reg['cnt']):
            self.A.mancha(C, reg)
            MO.dibuja(C, reg, 0, len(reg['cnt']), MO.diente(), SS, U)
        return C

    @staticmethod
    def dusk(C, reg, q):
        """la sombra de la Tierra sube: primero la falda del anorak, al final las caras"""
        yl = np.interp(q, (3.6, 7.6), (1240, 330))
        c = reg['P'].reshape(-1, 5, 2)[:, 2]
        k = smooth(yl - 90, yl + 110, c[:, 1] + 22 * np.sin(c[:, 0] / 90))
        l = lum(reg['c0'])[:, None]
        for w in ('c0', 'c1'):
            f = l * .52 * c_(.80, .90, 1.32) * .75 + reg[w] * c_(.40, .47, .68) * .42
            reg[w] = reg[w] + (f - reg[w]) * k[:, None]
        C *= 1 - .22 * float(smooth(3.8, 7.6, q))


class Chogolisa(MO.Escena):
    nombre = 'chogolisa'

    def __init__(self):
        super().__init__()
        self.cam = RA.CamaraB(W, H, **CAM)
        self.A = actor('57')
        a, r = self.t0, np.random.default_rng(27)
        cor = GU.CORNISA
        g = Ctx(W, H, 41)
        tono_ = g.fbm(2.2, 4, .35, 1.6)
        # la nieve que se acumula en el lienzo: trazos largos y tumbados, de derecha a izquierda
        rs, ts = [], []
        for nv, (n, w, L) in enumerate(((620, 74, 760), (1500, 36, 480), (3600, 17, 300), (5200, 8.5, 170)), 1):
            x, y = r.uniform(-80, W + 80, n), r.uniform(-30, H + 30, n)
            t = np.linspace(-.5, .5, 7)
            l = L * r.uniform(.6, 1.3, n)
            in_ = np.radians(-5 + 5 * np.sin(y / 170) + r.normal(0, 2.5, n))
            P = np.stack([x[:, None] - t * l[:, None], y[:, None] + t * l[:, None] * np.sin(in_)[:, None] + r.normal(0, .06, n)[:, None] * (t * t * 4 - .33) * w * 3], -1)
            v = tono_[np.clip(y, 0, H - 1).astype(int), np.clip(x, 0, W - 1).astype(int)] + r.normal(0, .10, n) - .10 * (nv > 2)
            c = MO_ramp(v)
            rs.append(MO.registro(P, w * r.uniform(.7, 1.25, n), c, seco=(.55, .5, .42, .3)[nv - 1], fase=nv, seed=nv))
            ts.append(a + .02 + .82 * (1 - x / W) + (.0, .10, .22, .34)[nv - 1] + r.random(n) * .16)
        R1, t1 = MO.junta(*rs), np.concatenate(ts)
        self.quietas = [MO.Quieta(R1, t1, tarda=.13)]
        # la grieta de la cornisa: de derecha a izquierda, tan rápida como el ruido
        xs = np.linspace(W + 20, -20, 150)
        ys = 712 + 34 * np.sin(xs / 330 + 1.1) + np.cumsum(r.normal(0, 3.4, 150)) * .55 - .035 * (xs - 960)
        self.gx, self.gy = xs[::-1], ys[::-1]
        m = np.interp(np.arange(W * SS) / SS, self.gx, self.gy)
        self.baja = (np.arange(H * SS)[:, None] / SS) > m[None]
        # lo que cae se deshace, y encima vuelve a nevar hasta que solo queda el papel
        rs, ts = [], []
        for nv, (n, w, L, v0, an) in enumerate(((1500, 26, 330, .50, 26), (1500, 40, 420, .74, 16), (1000, 80, 560, .90, 5), (1700, 38, 420, .93, 4), (2400, 17, 300, .97, 3)), 1):
            x, y = r.uniform(-80, W + 80, n), r.uniform(-30, H + 40, n)
            t = np.linspace(-.5, .5, 7)
            l = L * r.uniform(.6, 1.3, n)
            tn = tono_[np.clip(y, 0, H - 1).astype(int), np.clip(x, 0, W - 1).astype(int)]
            in_ = np.radians(-3 - an * (tn - .35) * (y < 712) + r.normal(0, 2 + .15 * an, n))       # el polvo sube de la grieta; después, el viento lo tumba
            cu = r.normal(0, .10, n)[:, None] * l[:, None] * (t * t * 4 - .33) * (an > 10) * .35
            P = np.stack([x[:, None] - t * l[:, None], y[:, None] + t * l[:, None] * np.sin(in_)[:, None] + cu], -1)
            v = v0 + .14 * (tn - .5) + r.normal(0, .035, n)
            rs.append(MO.registro(P, w * r.uniform(.6, 1.3, n), MO_ramp(v), seco=(.72, .66, .55, .48, .4)[nv - 1], fase=nv, seed=10 + nv))
            d = np.where(y < 712, .78 * ((712 - y) / 712).clip(0, 1), .50 * (1 - (y - 712) / 400).clip(0, 1))
            ts.append(cor + .34 + d + .10 * np.sin(x / 260 + 1.7) + (.0, .13, .27, .38, .48)[nv - 1] + r.random(n) ** 1.7 * .52)
        self.fin = MO.Quieta(MO.junta(*rs), np.concatenate(ts), tarda=.20)
        # rachas que pasan por delante
        n = 1700
        self.ra = dict(y=r.uniform(-20, H + 20, n), v=r.uniform(1700, 4600, n), f=r.uniform(0, 1, n), w=2.2 + 15 * r.random(n) ** 2.6, L=r.uniform(160, 820, n), h=r.random(n), c=MO_ramp(r.uniform(.45, 1.0, n)), o=r.uniform(0, 6.28, n))
        # el hueco que queda al romperse: azul que se va hundiendo
        n = 2600
        x, y, t = r.uniform(-60, W + 60, n), r.uniform(560, H + 40, n), np.linspace(-.5, .5, 6)
        l = r.uniform(120, 460, n)
        P = np.stack([x[:, None] - t * l[:, None], y[:, None] + t * l[:, None] * .05 + 5 * np.sin(t * 5 + x[:, None])], -1)
        k = np.clip((y - 640) / 420, 0, 1)[:, None]
        q = np.argsort(-l, kind='stable')
        A = MO.registro(P, l * .085, (c_(112, 150, 190) * (1 - k) + c_(34, 62, 104) * k) * (1 + r.normal(0, .06, (n, 1))), seco=.4, fase=2, seed=31)
        self.abismo = np.ones((H * SS, W * SS, 3), F32) * c_(70, 104, 146)
        MO.dibuja(self.abismo, MO.toma(A, q), 0, n, MO.diente(), SS, U)

    def rachas(self, C, t, k):
        """k: qué parte de las rachas va suelta en el aire"""
        s = self.ra
        i = np.nonzero(s['h'] < k)[0]
        if not len(i):
            return
        x = W + 700 - ((s['f'][i] * 3400 + s['v'][i] * (t - self.t0 + 5)) % (W + 1400))
        u = np.linspace(-.5, .5, 7)
        X = x[:, None] - u * s['L'][i][:, None]                                   # cada racha se ondula con el aire que la lleva
        Y = s['y'][i][:, None] + 24 * np.sin(X / 270 + s['o'][i][:, None]) + 9 * np.sin(X / 95 + 2 * s['o'][i][:, None] + 3 * t)
        R = MO.registro(np.stack([X, Y], -1), s['w'][i], s['c'][i], sem=(s['f'][i] * 2 ** 31).astype(np.uint32), seco=.62, seed=3)
        R['w0'] = (.25 * s['w'][i]).astype(F32)                                   # y se deshace por la cola
        MO.dibuja(C, R, 0, len(i), MO.diente(), SS, U)

    def lienzo(self, t):
        cor = GU.CORNISA
        for q in self.quietas:
            q.fija(self.C, min(t, cor - .001))
        C = self.C.copy()
        for q in self.quietas:
            q.vivos(C, min(t, cor - .001))
        q = t - self.t0
        if t < cor:
            fr = W * (1 - (q - .10) / .80)                                          # el frente de la ventisca
            f2 = W * 1.02 - (q - 3.02) / .66 * W * 1.05                               # y la racha que se lleva a Buhl
            def nace(x, y, niv, r, quien):
                a = x < fr + 220 * (r - .5) + 60 * np.sin(y / 70)
                b = x < f2 + 300 * (r - .5) + 80 * np.sin(y / 60)
                return np.where(quien == 0, a, b)
            reg, V, Z = self.A.en(7.6 - .85 * q, self.cam, nace=nace)
            if len(reg['cnt']):
                Cima57.dusk(C[:1, :1], reg, 7.6)
                l = lum(reg['c0'])[:, None]                                         # luz de tormenta: gris azul, casi sin color
                k = float(smooth(.15, 1.0, q)) * (reg['quien'] == 1)[:, None]
                for w in ('c0', 'c1'):
                    n = np.clip(l * 1.30 + 34, 0, 255) * c_(.86, .97, 1.10)
                    reg[w] = np.clip(reg[w] + (n * .74 + (reg[w] * 1.25 + 22) * .26 - reg[w]) * k, 0, 255)
                self.A.mancha(C, reg)
                MO.dibuja(C, reg, 0, len(reg['cnt']), MO.diente(), SS, U)
            self.rachas(C, t, .08 + .17 * float(smooth(.0, .9, q)) + .75 * float(smooth(2.6, 3.6, q)))
            return C
        d = t - cor
        # se rompe: la mitad de abajo se va
        gr = min(1.0, d / .12)
        caida_ = int(SS * 1500 * max(0, d - .10) ** 2.0)
        if caida_ > 0 and d < 1.6:
            fondo = self.abismo.copy()
            if caida_ < H * SS:
                fondo[caida_:][self.baja[:H * SS - caida_]] = C[:H * SS - caida_][self.baja[:H * SS - caida_]]
            C[self.baja] = fondo[self.baja]
        n = int(gr * (len(self.gx) - 1))
        if n > 1 and d < 1.8:
            x, y = self.gx[::-1][:n + 1], self.gy[::-1][:n + 1]
            seg = np.stack([np.stack([x[:-1], y[:-1]], -1), np.stack([(x[:-1] + x[1:]) / 2, (y[:-1] + y[1:]) / 2 + .6], -1), np.stack([x[1:], y[1:]], -1)], 1)
            R = MO.registro(seg, 5.5 + 3.0 * np.abs(np.sin(np.arange(n) * 1.7)), c_(38, 74, 112), seco=.25, seed=8)
            MO.dibuja(C, R, 0, n, MO.diente(), SS, U)
        self.fin.i = 0
        self.fin.fija(C, t)
        self.fin.vivos(C, t)
        self.rachas(C, t, .30 * float(smooth(1.2, .1, d)))
        return C


def MO_ramp(v):
    """0 = sombra azul de la nieve, 1 = el blanco del papel"""
    from base import ramp
    return ramp([(0, (138, 164, 192)), (.35, (178, 199, 217)), (.62, (212, 224, 234)), (.85, (234, 239, 242)), (1.0, (244, 245, 243))], np.asarray(v, F32))


class Cima84(MO.Escena):
    nombre = 'cima84'
    ELLA = GU.c(12)                                        # 41,8 s

    def __init__(self):
        super().__init__()
        self.cam = RA.CamaraB(W, H, **CAM)
        self.A = actor('84')
        R = cuadro('cima84')
        # el sitio de Julie Tullis: su silueta, y todo lo que queda a su izquierda, se deja en blanco
        k, u, V = self.A.malla(3.8)
        F = self.A.F[self.A.Q == 1]
        Z, T = RA.traza(RA.CamaraB(W // 2, H // 2, **CAM), V, F)
        m = cv2.morphologyEx((T >= 0).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        x1 = np.array([(np.nonzero(l)[0].max() if l.any() else 0) for l in m])
        y1 = np.nonzero(x1)[0]
        x1[:y1[0]] = x1[y1[0]:y1[0] + 40].min() * .92 + np.arange(y1[0])[::-1] * .25                   # por encima del gorro, el borde se va hacia la derecha
        self.bl = cv2.GaussianBlur(np.repeat(x1.astype(F32) * 2, 2)[:, None], (1, 0), 0, sigmaY=9)[:, 0] + 26 * np.sin(np.arange(H) / 47)
        self.quietas = [MO.Quieta(R, MO.oleada(R, self.donde, niveles=(0, .10, .20, .29, .36), dura=.16), tarda=np.clip(.05 + R['w0'] / 170, .05, .24))]

    def donde(self, x, y):
        b = self.bl[np.clip(y, 0, H - 1).astype(int)]
        de = self.t0 + .02 + .95 * (1 - np.clip((x - b) / np.maximum(W - b, 1), 0, 1))
        iz = self.ELLA - .10 + .85 * (1 - np.clip(x / np.maximum(b, 1), 0, 1))
        return np.where(x > b, de, iz)

    def encima(self, C, t):
        q = t - self.t0
        nace = lambda x, y, niv, r, quien: np.where(quien == 0, self.t0 + .55, self.ELLA + .05) + .11 * niv + .32 * r < t
        reg, V, Z = self.A.en(q, self.cam, nace=nace if t < self.ELLA + 1.4 else None)
        for w in ('c0', 'c1'):                                                    # el color de la pluma, un punto más callado
            l = lum(reg[w])[:, None]
            reg[w] = l + (reg[w] - l) * np.where(reg['quien'] == 0, .80, .88)[:, None]
        if len(reg['cnt']):
            self.A.mancha(C, reg)
            MO.dibuja(C, reg, 0, len(reg['cnt']), MO.diente(), SS, U)
        return C


if __name__ == '__main__':
    import time
    cl = globals()[sys.argv[1]]
    e = cl()
    e.empieza(MO.lee_base(sys.argv[2]))
    for t in [float(x) for x in sys.argv[3:]]:
        i = time.time()
        im = MO.acaba(MO.reduce2(e.lienzo(t)))
        print(t, round(time.time() - i, 2), 's', flush=True)
        cv2.imwrite(f'{SALIDA}v_{e.nombre}_{t:05.2f}.jpg', np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), [1, 92])
    MO.guarda_base(e.nombre, e.C)
