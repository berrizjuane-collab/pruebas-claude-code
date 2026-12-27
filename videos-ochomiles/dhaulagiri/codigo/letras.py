"""letras.py — lo que se lee. Tres manos: Yatra One para el nombre del monte y las cifras, como en los letreros del lodge; Martel para lo que se sabe;
Kalam para lo que comenta el anfitrión. Las palabras también cojean: entran en las corcheas 0, 2 y 4 de cada compás.

Los textos y sus horas están en guion.py. Aquí, dónde va cada uno y cómo entra.
"""
import functools
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, features

import guion as GU
from base import F32, smooth

FU = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fuentes') + '/'
CAL, HOLLIN, ROJO, MANZANA, PIZARRA = (238, 232, 221), (43, 35, 32), (233, 128, 112), (178, 192, 104), (150, 166, 184)
K = 3
RAQM = features.check('raqm')
#               fuente, cuerpo, espaciado (em), interlínea
ESTILOS = dict(
    titulo=('yatraone-400', 214, .000, 1.0),
    cifra=('yatraone-400', 96, .010, 1.0),
    frase=('martel-700', 56, .000, 1.34),
    nota=('kalam-700', 64, .000, 1.22),
    nombre=('yatraone-400', 62, .004, 1.0),
)
ACENTO = ('yatraone-400', 1.20)                                               # años y cifras, dentro de una frase: la otra letra, un punto mayor


@functools.lru_cache(maxsize=64)
def fuente(f, cu):
    return ImageFont.truetype(FU + f + '.ttf', cu, layout_engine=ImageFont.Layout.RAQM if RAQM else ImageFont.Layout.BASIC)


@functools.lru_cache(maxsize=256)
def palabra(s, f, cu, esp=0.0, k=K):
    """una palabra compuesta → alfa a k, avance en px, margen, línea de base"""
    F = fuente(f, cu * k)
    m, b = int(cu * .35), int(cu * 1.30)
    tr = s.split('\u00a0')                                                    # los millares, con su hueco: 8 167
    hu = .17 * cu
    ans = [F.getlength(q) / k + esp * cu * max(len(q) - 1, 0) for q in tr]
    an = sum(ans) + hu * (len(tr) - 1)
    im = Image.new('L', (int((an + 2 * m) * k), int(cu * 1.85 * k)), 0)
    d = ImageDraw.Draw(im)
    x = float(m)
    for q, a in zip(tr, ans):
        if not esp:
            d.text((x * k, b * k), q, fill=255, anchor='ls', font=F)
        else:
            for i, ch in enumerate(q):
                d.text((x * k + F.getlength(q[:i]) + i * esp * cu * k, b * k), ch, fill=255, anchor='ls', font=F)
        x += a + hu
    return np.asarray(im, F32) / 255, an, m, b


@functools.lru_cache(maxsize=4)
def _tela(semilla=3):
    """la pared, vista por la brocha: por dónde agarra antes la cal. → percentil 0..1"""
    r = np.random.default_rng(semilla)
    g = cv2.GaussianBlur(r.standard_normal((1080, 1920)).astype(F32), (0, 0), 1.0)
    h = cv2.GaussianBlur(r.standard_normal((1080, 1920)).astype(F32), (0, 0), sigmaX=22, sigmaY=1.2)
    q = .55 * g / g.std() + .85 * h / h.std()
    return np.clip(.5 + .22 * q, 0, 1).astype(F32)


def golpes(a, n, k0=0):
    """a qué hora entra cada palabra: 0, 2, 4, 7, 9, 11…, en corcheas pequeñas: el texto corre más que el baile, y cojea igual"""
    return [a + (7 * (i // 3) + (0, 2, 4)[i % 3]) * GU.CORCHEA * .36 for i in range(k0, k0 + n)]


class Texto:
    """x: borde o centro según ancla ('l', 'c', 'r'); y: línea de base del primer renglón. acento: qué palabras van en Yatra One y de qué color"""

    def __init__(self, est, a, b, txt, x, y, ancla='l', color=None, cuerpo=None, sombra=.66, entra=.34, sale=.36, acento=(), tinta=ROJO, sigue=None):
        self.est, self.a, self.b = est, a, b
        f, cu, esp, il = ESTILOS[est]
        cu = cuerpo or cu
        self.cu, self.il, self.y, self.so, self.te, self.ts, self.sigue = cu, il, y, sombra, entra, sale, sigue
        self.col = np.array(color or CAL, F32)
        self.tin = np.array(tinta, F32)
        n = sum(len(q.split(' ')) for q in txt.split('\n'))
        h = golpes(a, n)
        self.p, i = [], 0
        for j, ren in enumerate(txt.split('\n')):
            ps, x0 = [], 0.0
            for w in ren.split(' '):
                ac = w.strip('.,:;«»¿?¡!') in acento or w in acento
                ff, cc = (ACENTO[0], int(round(cu * ACENTO[1]))) if ac and est in ('frase', 'nota') else (f, cu)
                al, an, m, ba = palabra(w.replace('_', '\u00a0'), ff, cc, esp)
                ps.append([al, x0 - m, y + j * il * cu - ba, h[i], self.tin if ac else self.col, an])
                x0 += an + cu * (.27 if est != 'nota' else .25)
                i += 1
            an = x0 - cu * .26
            for q in ps:
                q[1] += x - {'l': 0, 'c': an / 2, 'r': an}[ancla]
            self.p += ps

    def pon(self, f, t):
        if not self.a <= t < self.b:
            return f
        H, W = f.shape[:2]
        g = _tela()
        A, B = np.zeros((H, W), F32), None
        dx, dy = self.sigue(t) if self.sigue else (0.0, 0.0)
        cajas = []
        for al, x, y, h, col, an in self.p:
            if t < h:
                continue
            x, y = x + dx, y + dy
            X, Y = int(np.floor(x)), int(np.floor(y))
            h_, w_ = al.shape[0] // K + 2, al.shape[1] // K + 2
            a0, a1, b0, b1 = max(X, 0), min(X + w_, W), max(Y, 0), min(Y + h_, H)
            if a1 <= a0 or b1 <= b0:
                continue
            M = np.array([[K, 0, (X - x) * K + (K - 1) / 2], [0, K, (Y - y) * K + (K - 1) / 2]], np.float64)
            r = cv2.warpAffine(cv2.blur(al, (K, K)), M, (w_, h_), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)[b0 - Y:b1 - Y, a0 - X:a1 - X]
            gg = g[b0:b1, a0:a1]
            e = (t - h) / self.te
            if e < 1.3:                                                      # la brocha baja por cada letra mientras avanza por la palabra, y se engancha en el grano
                xx = (np.arange(a0, a1, dtype=F32)[None] - x) / max(an + .4 * self.cu, 1)
                yy = (np.arange(b0, b1, dtype=F32)[:, None] - y) / (1.7 * self.cu)
                fr = np.clip((e * 1.55 - .78 * xx - .30 * yy) / .30, 0, 1)
                r = r * np.clip((fr * 1.5 - gg * .60) / .40, 0, 1)
            s = (self.b - t) / self.ts                                       # y se va como se seca: lo último es lo que agarró el grano
            if s < 1:
                r = r * np.clip((s * 1.35 - gg) / .25, 0, 1)
            r = r * (1 - .22 * smooth(.70, .95, gg))
            cajas.append((a0, a1, b0, b1, r, col))
            A[b0:b1, a0:a1] = np.maximum(A[b0:b1, a0:a1], r)
        if not cajas:
            return f
        y0, y1 = max(0, min(q[2] for q in cajas) - int(.6 * self.cu)), min(H, max(q[3] for q in cajas) + int(.6 * self.cu))
        x0, x1 = max(0, min(q[0] for q in cajas) - int(.8 * self.cu)), min(W, max(q[1] for q in cajas) + int(.8 * self.cu))
        s_ = (slice(y0, y1), slice(x0, x1))
        if self.so:                                                          # una sombra corta y suave: despega la letra sin ponerle caja
            a = A[s_]
            so = cv2.GaussianBlur(a, (0, 0), max(5, self.cu * .24)) * 1.35 + cv2.GaussianBlur(a, (0, 0), max(1.4, self.cu * .045)) * .9
            if self.so > 0:
                f[s_] *= 1 - self.so * np.clip(so, 0, 1)[..., None]
            else:                                                            # sobre la nieve, al revés: un velo de cal, que tape la roca si pasa por debajo
                f[s_] += (np.array((236, 230, 216), F32) - f[s_]) * (-self.so * np.clip(so, 0, 1))[..., None]
        for a0, a1, b0, b1, r, col in cajas:
            f[b0:b1, a0:a1] += (col - f[b0:b1, a0:a1]) * (r * .97)[..., None]
        return f


#          (hora de entrada) → dónde. Lo que va pintado en un letrero o viaja con la cordada no está aquí
c = GU.c
SITIOS = {}


def sitio(t, **k):
    SITIOS[round(t, 3)] = k


sitio(c(0, 4), x=108, y=262)
sitio(c(1, 0), x=118, y=384, color=ROJO)
sitio(c(1, 4), x=118, y=476)
sitio(c(5, 4), x=128, y=800)
sitio(c(7, 5), x=330, y=905)
sitio(c(9, 5), x=1092, y=188, cuerpo=50, acento=('5\u00a0600', 'm', '13', 'km'))
sitio(c(12, 4), x=1250, y=985)
sitio(c(14, 0), x=110, y=180, acento=('1950',))
sitio(c(15, 5), x=960, y=890, ancla='c')
sitio(c(17, 4), x=960, y=890, ancla='c')
sitio(c(18, 6), x=110, y=180, acento=('1953', '1959'))
sitio(c(20, 6), x=110, y=960)
NIEVE = dict(color=(34, 31, 42), tinta=(158, 42, 36), sombra=-.62)                    # sobre nieve, tinta oscura
sitio(c(22, 2), x=110, y=180, acento=('3', '1960', '5\u00a0750', 'm'), **NIEVE)
sitio(c(25, 1), x=110, y=180, **NIEVE)
sitio(c(26, 4), x=110, y=180, acento=('5',), **NIEVE)
sitio(c(33, 2), x=1190, y=180, acento=('13', '1960'))                                    # al otro lado: la cuerda sube hacia la izquierda y pasaría por debajo
sitio(c(35, 4), x=110, y=180, acento=('1969',))
sitio(c(37, 1), x=110, y=180)
sitio(c(39, 4), x=110, y=180, acento=('21', '1985'))
sitio(c(42, 0), x=110, y=200, acento=('8\u00a0167', 'metros'))
sitio(c(43, 5), x=110, y=420, cuerpo=84)
sitio(c(44, 5), x=110, y=200)


@functools.lru_cache(maxsize=1)
def textos():
    return [Texto(e, a, b, _une(x), **SITIOS[round(a, 3)]) for e, a, b, x in GU.TEXTOS if round(a, 3) in SITIOS and e not in ('tabla', 'nombre')]


def _une(x):
    """5 600 m y compañía no se parten entre dos golpes: el espacio de los millares es fijo"""
    import re
    return re.sub(r'(?<=\d) (?=\d{3})', '\u00a0', x)


def pon(f, t, escena=None):
    m = escena.tapa(t) if hasattr(escena, 'tapa') else None                    # si algo de la escena pasa por delante de lo escrito, lo tapa
    a = None if m is None else f.copy()
    for q in textos():
        f = q.pon(f, t)
    return f if m is None else f + (a - f) * m[..., None]


if __name__ == '__main__':                                                    # una prueba sobre un fondo oscuro
    import sys
    for t in map(float, sys.argv[2:]):
        f = np.ones((1080, 1920, 3), F32) * (58, 54, 60)
        cv2.imwrite(sys.argv[1] % t, pon(f, t)[..., ::-1].clip(0, 255).astype(np.uint8))
