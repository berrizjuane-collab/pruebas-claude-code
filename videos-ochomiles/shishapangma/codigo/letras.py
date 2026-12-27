"""letras.py — lo que se lee: el relato en Piazzolla, las fechas y las cotas en DM Mono, los nombres en Gloock. Las mismas tres letras de la web.

Los textos y sus horas están en guion.py. Aquí, dónde va cada uno y cómo entra: la pintura moja el papel desde la orilla. Lo que está encima se
escribe de abajo arriba; lo que está en el agua, de arriba abajo; y se va por donde vino.
"""
import functools
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, features

import guion as GU
from base import F32, smooth

FU = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fuentes') + '/'
KHATA, KHATA2, TINTA, LUNGTA, PANGDEN = (242, 240, 234), (201, 204, 214), (19, 37, 77), (176, 203, 250), (240, 141, 187)
K = 3
RAQM = features.check('raqm')
ARCH = dict(P='Piazzolla.ttf', G='Gloock.ttf', M='DMMono-Medium.ttf')
#               fuente, cuerpo, ejes, espaciado (em), interlínea, color
ESTILOS = dict(
    frase=('P', 50, (500,), .000, 1.20, KHATA),
    dato=('M', 28, (), .040, 1.35, LUNGTA),
    nombre=('G', 56, (), .000, 1.06, KHATA),
    titular=('G', 214, (), -.008, .94, KHATA),
    lista=('G', 92, (), .000, 1.2, KHATA),
    ano=('G', 190, (), .000, 1.0, TINTA),
)


@functools.lru_cache(maxsize=32)
def fuente(f, cu, ejes=()):
    F = ImageFont.truetype(FU + ARCH[f], cu, layout_engine=ImageFont.Layout.RAQM if RAQM else ImageFont.Layout.BASIC)
    if ejes:
        F.set_variation_by_axes(list(ejes))
    return F


@functools.lru_cache(maxsize=96)
def linea(s, f, cu, ejes=(), esp=0.0, k=K):
    """un renglón compuesto → alfa a k, ancho en px, margen. La línea de base cae a 1,25 cuerpos del borde de arriba"""
    F = fuente(f, cu * k, ejes)
    op = dict(font=F, features=['lnum', 'kern']) if RAQM else dict(font=F)
    d = ImageDraw.Draw(Image.new('L', (8, 8)))
    p = np.array([d.textlength(s[:i], **op) / k + i * esp * cu for i in range(len(s) + 1)])
    m = int(cu * .35)
    im = Image.new('L', (int((p[-1] + 2 * m) * k), int(cu * 1.75 * k)), 0)
    d = ImageDraw.Draw(im)
    if esp == 0:
        d.text((m * k, cu * 1.25 * k), s, fill=255, anchor='ls', **op)
    else:
        for i, c in enumerate(s):
            if c != ' ':
                d.text(((m + p[i]) * k, cu * 1.25 * k), c, fill=255, anchor='ls', **op)
    return np.asarray(im, F32) / 255, p[-1] - esp * cu, m


def ancho(s, est, cuerpo=None):
    f, cu, ejes, esp, *_ = ESTILOS[est]
    return linea(s, f, cuerpo or cu, ejes, esp)[1]


@functools.lru_cache(maxsize=4)
def _tela(semilla=3):
    """el papel, visto por la brocha: por dónde agarra antes la pintura"""
    r = np.random.default_rng(semilla)
    g = cv2.GaussianBlur(r.standard_normal((1080, 1920)).astype(F32), (0, 0), 1.1)
    h = cv2.GaussianBlur(r.standard_normal((1080, 1920)).astype(F32), (0, 0), sigmaX=26, sigmaY=1.3)
    q = .6 * g / g.std() + .8 * h / h.std()
    return np.clip(.5 + .22 * q, 0, 1).astype(F32)


class Texto:
    """x: borde o centro según ancla ('l', 'c', 'r'); y: línea de base del primer renglón; cada: segundos entre un renglón y el siguiente"""

    def __init__(self, est, a, b, txt, x, y, ancla='l', color=None, cuerpo=None, sombra=.62, entra=.75, sale=.45, cada=.22, interlinea=None, vira=None, orilla=None):
        self.est, self.a, self.b, self.t = est, a, b, txt.split('\n')
        self.x, self.y, self.an = x, y, ancla
        e = ESTILOS[est]
        self.col = np.array(color or e[5], F32)
        self.cu, self.il = cuerpo or e[1], interlinea or e[4]
        self.so, self.te, self.ts, self.cada = sombra, entra, sale, cada
        self.vi = None if vira is None else np.array(vira, F32)                    # la otra tinta: la que toma donde el fondo se le vuelve claro
        self.sube = (y < GU.ORILLA) if orilla is None else orilla                 # encima de la orilla, la pintura sube; debajo, baja

    def pon(self, f, t):
        if not self.a <= t < self.b:
            return f
        H, W = f.shape[:2]
        fu, _, ejes, esp, *_ = ESTILOS[self.est]
        g = _tela()
        A = np.zeros((H, W), F32)
        for j, s in enumerate(self.t):
            al, an, m = linea(s, fu, self.cu, ejes, esp)
            x = self.x - {'l': 0, 'c': an / 2, 'r': an}[self.an] - m
            y = self.y + j * self.il * self.cu - 1.25 * self.cu
            X, Y = int(np.floor(x)), int(np.floor(y))
            h_, w_ = al.shape[0] // K + 2, al.shape[1] // K + 2
            M = np.array([[K, 0, (X - x) * K + (K - 1) / 2], [0, K, (Y - y) * K + (K - 1) / 2]], np.float64)
            r = cv2.warpAffine(cv2.blur(al, (K, K)), M, (w_, h_), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
            a0, a1, b0, b1 = max(X, 0), min(X + w_, W), max(Y, 0), min(Y + h_, H)
            if a1 <= a0 or b1 <= b0:
                continue
            r = r[b0 - Y:b1 - Y, a0 - X:a1 - X]
            gg = g[b0:b1, a0:a1]
            xx = (np.arange(a0, a1, dtype=F32)[None] - (x + m)) / max(an, 1)
            yy = np.clip((np.arange(b0, b1, dtype=F32)[:, None] - (self.y + j * self.il * self.cu - .86 * self.cu)) / (1.10 * self.cu), 0, 1)      # 0 arriba de la letra, 1 en su base
            lejos = (1 - yy) if self.sube else yy                                # a qué distancia de la orilla queda cada cosa
            ent = (t - self.a - j * self.cada) / self.te                       # la mancha entra por el lado de la orilla y corre un poco de izquierda a derecha
            if ent <= 0:
                continue
            if ent < 1.5:
                fr = np.clip((ent * 1.62 - .62 * xx - .42 * lejos) / .50, 0, 1)
                r = r * np.clip((fr * 1.5 - gg * .55) / .45, 0, 1)
            sal = (self.b - t) / self.ts                                       # y se va como se seca: lo último es lo que agarró el grano
            if sal < 1:
                r = r * np.clip((sal * 1.35 - .30 * lejos - gg * .85) / .25, 0, 1)
            A[b0:b1, a0:a1] = np.maximum(A[b0:b1, a0:a1], r * (1 - .20 * smooth(.74, .96, gg)))
        if A.max() <= 0:
            return f
        y0, y1 = max(0, int(self.y - 2.0 * self.cu)), min(H, int(self.y + (len(self.t) - 1) * self.il * self.cu + 1.3 * self.cu))
        s_ = slice(y0, y1)
        a = A[s_]
        cl = 0.0
        if self.vi is not None:                                          # cada letra mira lo que tiene detrás, no el cuadro entero
            q = cv2.resize(f[s_], None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
            q = cv2.GaussianBlur(q @ np.array([.30, .59, .11], F32), (0, 0), 5)
            cl = cv2.resize(smooth(112, 138, q).astype(F32), (W, y1 - y0), interpolation=cv2.INTER_LINEAR)[..., None]
        if self.so:                                                      # una sombra corta y suave: despega la letra sin ponerle caja
            r = max(4, self.cu * .20)
            so = cv2.GaussianBlur(a, (0, 0), r) * 1.35 + cv2.GaussianBlur(a, (0, 0), max(1.2, self.cu * .035)) * .8
            f[s_] *= 1 - self.so * np.clip(so, 0, 1)[..., None] * (1 - cl)
        col = self.col if self.vi is None else self.col + (self.vi - self.col) * cl
        f[s_] += (col - f[s_]) * (a * .97)[..., None]
        return f


#          (hora de entrada) → dónde
SITIOS = {
    5.70: dict(x=104, y=132),
    8.70: dict(x=104, y=132),
    11.40: dict(x=106, y=84),
    11.60: dict(x=104, y=146),
    15.50: dict(x=104, y=96),
    21.00: dict(x=106, y=62),
    21.30: dict(x=104, y=118),
    28.30: dict(x=106, y=84),
    28.60: dict(x=104, y=146),
    34.60: dict(x=106, y=84, vira=TINTA),
    36.90: dict(x=104, y=164, color=TINTA, sombra=0),
    49.90: dict(x=106, y=62),
    50.40: dict(x=104, y=118),
    56.30: dict(x=104, y=82),
    63.00: dict(x=106, y=84),
    63.30: dict(x=104, y=146),
    66.90: dict(x=220, y=846, ancla='c', cuerpo=46),
    67.25: dict(x=599, y=846, ancla='c', cuerpo=46),
    67.60: dict(x=1082, y=846, ancla='c', cuerpo=46),
    67.95: dict(x=1601, y=846, ancla='c', cuerpo=46),
    75.20: dict(x=104, y=132),
    83.30: dict(x=104, y=214, entra=1.3, sale=.7),
    83.90: dict(x=112, y=292),
    84.50: dict(x=114, y=346),
}


@functools.lru_cache(maxsize=1)
def textos():
    return [Texto(e, a, b, x, **SITIOS[a]) for e, a, b, x in GU.TEXTOS if a in SITIOS]


def pon(f, t, escena=None):
    for q in textos():
        f = q.pon(f, t)
    return f


if __name__ == '__main__':
    for q in textos():
        print(f'{q.a:6.2f}', q.est, [round(ancho(s, q.est, q.cu)) for s in q.t], q.t)
