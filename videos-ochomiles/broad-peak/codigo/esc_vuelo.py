"""esc_vuelo.py — 19 de julio de 2022: la montaña entera en un compás, y después el aire.

Los dos de 1984 se estiran hacia abajo hasta ser franjas de color: es la caída hasta el campo base. En ese lienzo rayado se abre un corredor
estrecho por el que se sube el espolón oeste sobre el relieve real. Al llegar arriba, el corredor se ensancha de golpe: Concordia y un ala.
"""
import os
import sys

import cv2
import numpy as np

import apertura as AP
import esc_punta as EP
import guion as GU
import motor as MO
import mundo as M
import relieve as R
import superficie as S
from base import F32, Ctx, blur, lum, mix, ramp, smooth
from motor import CACHE, H, SALIDA, SS, U, W, c_

SOL = (228, 47)
A0 = GU.c(13)                                              # 45,6 s
SUBE = (A0 + .95, GU.c(14) + .10)                          # del campo base a la cima
ABRE = GU.c(14)                                            # 49,4 s
DESPEGA = 50.45
XC = 1395                                                  # el eje del corredor
CIELO = [(-20, (176, 200, 220)), (-2, (170, 200, 222)), (6, (112, 162, 206)), (20, (84, 126, 176)), (45, (54, 92, 146)), (80, (38, 68, 120))]
# campo base, los tres campos de altura, el collado, el Rocky Summit y la cima. Los sitios de los campos son aproximados: aquí solo guían la cámara
RUTA = [(76.5060, 35.8050), (76.5240, 35.8080), (76.5305, 35.8100), (76.5428, 35.8115), (76.5560, 35.8142), (76.5622, 35.8150), (76.5656, 35.8166), (76.5652, 35.8136), (76.5661, 35.8118)]


def terreno():
    """los trazos de la montaña a plena luz"""
    f = CACHE + 'siembra_dia.npz'
    if os.path.exists(f):
        d = np.load(f)
        return {k: d[k] for k in d.files}
    m = S.malla_viva()
    l = S.luz(m, *SOL)
    g = Ctx(S.NX, S.NY, 6)
    z, pe, br, ve = m['z'], m['pend'], m['brillo'], m['veta']
    luz = l['lam'] * (1 - .92 * l['sh'])
    fino, med, fr = g.vnoise(700), g.fbm(160, 3), g.fbm(9, 3) - .5
    cos = np.clip((z - blur(z, 8.0)) / 11.0, -1, 1)
    rs = .66 * pe + .34 * cos + .06 * (.5 - med) + .10 * (.5 - fino) - .85 * br + .46 * np.clip(ve, -1.8, 1.8) + .62 * smooth(6000, 4900, z)
    ro = np.clip(smooth(1.00, 1.46, rs), 0, 1) * (1 - .55 * smooth(.60, .32, pe) * smooth(4800, 5300, z))
    q = np.clip(.10 + 1.02 * luz + .18 * (l['cie'] - .6) - .45 * l['ao'], 0, 1.1) + .10 * fr
    nv = ramp([(0, (70, 108, 168)), (.30, (118, 154, 200)), (.60, (196, 214, 228)), (.85, (242, 243, 240)), (1.1, (255, 252, 244))], q)
    rc = ramp([(0, (36, 42, 74)), (.40, (74, 74, 100)), (.75, (124, 116, 124)), (1.1, (182, 168, 158))], q + .30 * (fino - .5))
    C = mix(nv, rc, ro[..., None])
    # el glaciar del pie: hielo y morrena
    gl = smooth(.20, .10, blur(pe, 6)) * smooth(5050, 4900, z)
    fr2 = smooth(.45, .62, g.fbm(26, 4, .8, 3.0))
    C = mix(C, mix(c_(224, 232, 236), c_(116, 108, 108), fr2[..., None]) * (.75 + .3 * luz)[..., None], gl[..., None])
    h = M.siembra(C.astype(F32), [(62, 0), (31, 9), (15, 9), (8.2, 10), (5.0, 13)], AP.CAJA, seed=4)
    np.savez(f, **h)
    return h


def firmamento():
    c = EP.CIELO
    EP.CIELO = CIELO
    try:
        return EP.firmamento(9, (20, 175), (-6, 88))
    finally:
        EP.CIELO = c


class Subida:
    """el camino de la cámara: pegada al espolón, cada vez más rápida, y de pronto el cielo"""

    def __init__(self):
        p = np.array([R.utm(*q) for q in RUTA])
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        s = np.linspace(0, d[-1], 400)
        from scipy.ndimage import gaussian_filter1d
        x, y = (gaussian_filter1d(np.interp(s, d, p[:, k]), 14, mode='nearest') for k in (0, 1))
        m = S.malla_viva()
        z = M._muestra(m['z'], x, y).ravel()
        z = gaussian_filter1d(np.maximum(z, gaussian_filter1d(z, 10)), 7, mode='nearest')
        self.p, self.L = np.stack([x, y, z], -1), d[-1]
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.p, axis=0), axis=1))]

    def en(self, u):
        u = np.clip(u, 0, 1) * self.s[-1]
        return np.array([np.interp(u, self.s, self.p[:, k]) for k in range(3)])

    def crudo(self, u):
        """dónde está la cámara, hacia dónde mira y con qué inclinación, sin contar el cielo"""
        o = self.en(max(0, u - .085)) + (0, 0, 430 * (1 - u) ** 1.5 + 230 + 40 * np.sin(u * 9))
        m = self.en(min(1, u + .10)) + (0, 0, 150 + 260 * (1 - u) ** 2)
        d = m - o
        return o, np.arctan2(d[1], d[0]), np.arctan2(d[2], np.hypot(d[0], d[1]))

    def silueta(self, o, az):
        """a qué altura, en ángulo, se acaba la montaña en esa dirección"""
        m = S.malla_viva()
        d = np.geomspace(90, 9000, 220)
        e = []
        for g in np.radians(np.linspace(-6, 6, 7)):
            z = M._muestra(m['z'], o[0] + d * np.cos(az + g), o[1] + d * np.sin(az + g)).ravel() - d * d / (2 * R.R_EF)
            e.append(np.arctan2(z - o[2], d).max())
        return np.median(e)

    def ojo(self, t):
        if not hasattr(self, 'ts'):                                                    # la mirada se decide entera, y se alisa
            from scipy.ndimage import gaussian_filter1d
            ts, us, az, el = np.linspace(SUBE[0], SUBE[1], 90), [], [], []
            for v in np.linspace(0, 1, 90):
                u = min(1.0, float(.60 * smooth(0, 1, v) + .40 * v ** 1.8))
                o, a, e = self.crudo(u)
                s = self.silueta(o, a) - np.radians(9.5)                               # que nunca haya más de un cuarto de cielo
                us.append(u); az.append(a); el.append(min(e, s))
            self.ts, self.us = ts, np.array(us)
            self.az, self.el = gaussian_filter1d(np.unwrap(az), 4, mode='nearest'), gaussian_filter1d(el, 4, mode='nearest')
        v = np.clip((t - SUBE[0]) / (SUBE[1] - SUBE[0]), 0, 1.6)
        u, az, el = (float(np.interp(t, self.ts, q)) for q in (self.us, self.az, self.el))
        o, _, _ = self.crudo(u)
        ex = max(0.0, v - 1)                                                           # llega con impulso y se asoma por encima de la cima
        d = np.array((np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)))
        o = o + (0, 0, 700 * ex) + np.array((d[0], d[1], 0)) * 900 * ex
        return M.Ojo(W, H, o, o + d * 1000, 58.0 - 6 * u, (XC / W - .5, .02), 5.0 * np.sin(u * 7.5) * (1 - smooth(.80, 1.0, u)))


class Vuelo(MO.Escena):
    nombre = 'vuelo'

    def __init__(self):
        super().__init__()
        self.h, self.s, self.cam = terreno(), firmamento(), Subida()
        self.h['c'] = self.h['col']
        z = np.load(CACHE + 'cuadro_vuelo22.npz')
        R_ = {k: z[k] for k in MO.CAMPOS + ('P',)}
        self.pan = MO.Quieta(R_, MO.oleada(R_, self.abre, niveles=(0, .06, .12, .17, .22), dura=.10), tarda=np.clip(.05 + R_['w0'] / 220, .05, .2))
        import ala
        self.ala = ala.Ala()

    # ---- la caída: el cuadro de 1984 se estira hacia abajo
    def empieza(self, base):
        super().empieza(base)
        r = np.random.default_rng(22)
        b = cv2.resize(base, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        col = cv2.GaussianBlur(b, (0, 0), sigmaX=2.2, sigmaY=34)
        rs, ts = [], []
        for nv, (n, w, L) in enumerate(((760, 66, 900), (1500, 34, 640), (2600, 17, 420), (2600, 8.5, 260)), 1):
            x, y = r.uniform(-20, W + 20, n), r.uniform(-260, H, n)
            t = np.linspace(0, 1, 7)
            l = L * r.uniform(.6, 1.3, n)
            P = np.stack([x[:, None] + r.normal(0, 7, n)[:, None] * t + 5 * np.sin(t[None] * 5 + x[:, None]), y[:, None] + t * l[:, None]], -1)
            i, j = np.clip(((y + .22 * l) / 4).astype(int), 0, H // 4 - 1), np.clip((x / 4).astype(int), 0, W // 4 - 1)
            k = float(nv > 1) * .55 + .25
            c = b[i, j] * (1 - k) + col[i, j] * k
            cl = smooth(1000, 700, x)[:, None]                                    # a la izquierda se aclara: ahí se va a leer
            c = c + (c_(228, 235, 239) - c) * (.30 + .42 * cl)
            c = c * (1 + r.normal(0, .035, (n, 1))) + r.normal(0, 3, (n, 3))
            rs.append(MO.registro(P, w * r.uniform(.7, 1.25, n), np.clip(c, 0, 255), seco=(.5, .5, .42, .3)[nv - 1], fase=nv, seed=nv))
            ts.append(A0 + .02 + .30 * np.clip(y / H, 0, 1) + (.0, .10, .20, .28)[nv - 1] + r.random(n) * .12)
        self.quietas = [MO.Quieta(MO.junta(*rs), np.concatenate(ts), tarda=.20)]

    # ---- el corredor
    def ancho_(self, t):
        """media anchura del corredor"""
        return 205 + 45 * smooth(SUBE[0], SUBE[1], t)

    def borde(self, y, t, seed):
        return 13 * np.sin(y / 61 + seed) + 9 * np.sin(y / 23 + 2 * seed)

    def corredor(self, C, t):
        o = self.cam.ojo(t)
        a = self.ancho_(t)
        nace = A0 + .42

        def dentro(reg):
            c = MO.centro(reg)
            r = (reg['sem'] % 9973) / 9973.0
            q = np.abs(c[:, 0] - XC) < a + self.borde(c[:, 1], 0, 1 + (c[:, 0] > XC)) - reg['w0'] * .22 + 16 * (r - .5)
            if t < nace + 1.2:
                q &= nace + .42 * (1 - np.clip(c[:, 1] / H, 0, 1)) + .07 * reg['fase'] + .14 * r < t          # se pinta de abajo arriba
            return MO.toma(reg, q)
        D = o.fondo(2)
        s = dentro(EP.ve_cielo(o, self.s))
        if len(s['cnt']):                                                             # el cielo, solo donde hay cielo: que no asome azul entre la nieve
            hay = cv2.dilate((D == 0).astype(np.uint8), np.ones((31, 31), np.uint8))
            c = MO.centro(s)
            i = s['ini'].astype(np.int64)
            fuera = np.maximum(np.maximum.reduceat(s['P'][:, 0], i) - XC, XC - np.minimum.reduceat(s['P'][:, 0], i)) > a + 26
            s = MO.toma(s, (hay[np.clip((c[:, 1] / 2).astype(int), 0, H // 2 - 1), np.clip((c[:, 0] / 2).astype(int), 0, W // 2 - 1)] > 0) & ~fuera)
        if len(s['cnt']):
            MO.dibuja(C, s, 0, len(s['cnt']), MO.diente(), SS, U)
        reg = dentro(M.visibles(o, self.h, D, bruma=self.bruma, wmax=170))
        if len(reg['cnt']):
            MO.dibuja(C, reg, 0, len(reg['cnt']), MO.diente(), SS, U)

    @staticmethod
    def bruma(col, d, z):
        t = (1 - np.exp(-np.clip(d - 900, 0, None) / 15000.0))[:, None]
        return col + (c_(150, 184, 214) - col) * t * .8

    # ---- el corredor se abre
    def abre(self, x, y):
        d = np.abs(x - XC)
        return ABRE + .12 + .95 * np.clip((d - 200) / (XC - 200), 0, 1) ** .62 + .05 * np.sin(y / 90)

    def lienzo(self, t):
        for q in self.quietas:
            q.fija(self.C, min(t, ABRE))
        if t < ABRE + .30:
            C = self.C.copy()
            for q in self.quietas:
                q.vivos(C, t)
            if t > A0 + .42:
                self.corredor(C, t)
            if t >= ABRE:
                self.pan.vivos(C, t)
            self.ult = C if t >= ABRE + .25 else None
            return C
        if getattr(self, 'ult', None) is not None:                                # el último cielo del corredor se queda debajo
            self.C, self.ult, self.pan.i = self.ult.copy(), None, 0
        elif self.pan.i == 0 and not getattr(self, 'ya', False):
            self.corredor(self.C, ABRE + .28)
        self.ya = True
        self.pan.fija(self.C, t)
        C = self.C.copy()
        self.pan.vivos(C, t)
        return self.ala.pinta(C, t)


if __name__ == '__main__':
    import time
    i = time.time()
    e = Vuelo()
    e.empieza(MO.lee_base('cima84'))
    print('lista', round(time.time() - i, 1), 's', len(e.h['w']), flush=True)
    for t in [float(x) for x in sys.argv[1:]]:
        i = time.time()
        im = MO.acaba(MO.reduce2(e.lienzo(t)))
        print(t, round(time.time() - i, 2), 's', flush=True)
        cv2.imwrite(f'{SALIDA}v_vuelo_{t:05.2f}.jpg', np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), [1, 92])
