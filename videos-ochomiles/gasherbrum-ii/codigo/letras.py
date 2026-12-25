"""letras.py — lo que se lee: el relato en Literata, escrito a pincel renglón a renglón y al paso; fechas y titular, a esténcil, como los fardos.

Los textos y sus horas están en guion.py. Aquí, dónde va cada uno y cómo entra.
"""
import functools
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, features

import guion as GU
import motor as MO
from base import F32, smooth

FU = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fuentes') + '/'
HIELO, LONA, CARTON, COBALTO, NOCHE = (238, 238, 236), (238, 231, 212), (220, 213, 198), (157, 176, 245), (23, 25, 31)
K = 3
RAQM = features.check('raqm')
#               fuente, cuerpo, ejes, espaciado (em), interlínea
TINTA = (18, 28, 72)                                                          # cobalto-900, para cuando amanece
ESTILOS = dict(
    frase=('L', 53, (34, 480), .000, 1.30),
    fecha=('E', 47, (760, 48), .055, 1.2),
    titular=('E', 168, (820, 72), .030, .94),
    ficha=('E', 40, (780, 40), .050, 1.2),
)


@functools.lru_cache(maxsize=32)
def fuente(f, cu, ejes):
    F = ImageFont.truetype(FU + dict(L='Literata.ttf', I='Literata-Italic.ttf', E='BigShouldersStencil.ttf')[f], cu, layout_engine=ImageFont.Layout.RAQM if RAQM else ImageFont.Layout.BASIC)
    F.set_variation_by_axes(list(ejes))
    return F


@functools.lru_cache(maxsize=96)
def linea(s, f, cu, ejes, esp, k=K):
    """un renglón compuesto → alfa a k, ancho en px, margen"""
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


@functools.lru_cache(maxsize=4)
def _tela(semilla=3):
    """el papel, visto por la brocha: por dónde agarra antes la pintura"""
    r = np.random.default_rng(semilla)
    g = cv2.GaussianBlur(r.standard_normal((1080, 1920)).astype(F32), (0, 0), 1.1)
    h = cv2.GaussianBlur(r.standard_normal((1080, 1920)).astype(F32), (0, 0), sigmaX=26, sigmaY=1.3)
    q = .6 * g / g.std() + .8 * h / h.std()
    return (np.argsort(np.argsort(q[::4, ::4].ravel())).reshape(270, 480) / 129600.0).astype(F32), np.clip(.5 + .22 * q, 0, 1).astype(F32)


class Texto:
    """x: borde o centro según ancla ('l', 'c', 'r'); y: línea de base del primer renglón; cada: segundos entre un renglón y el siguiente"""

    def __init__(self, est, a, b, txt, x, y, ancla='l', color=None, cuerpo=None, sombra=.60, entra=.60, sale=.42, cada=GU.PASO / 2, interlinea=None, vira=None):
        self.est, self.a, self.b, self.t = est, a, b, txt.split('\n')
        self.x, self.y, self.an = x, y, ancla
        self.col = np.array(color or (HIELO if est == 'frase' else LONA), F32)
        self.cu, self.il = cuerpo or ESTILOS[est][1], interlinea or ESTILOS[est][4]
        self.so, self.te, self.ts, self.cada = sombra, entra, sale, cada
        self.vi = None if vira is None else np.array(vira, F32)                    # la otra tinta: la que toma donde el fondo se le vuelve claro

    def pon(self, f, t):
        if not self.a <= t < self.b:
            return f
        H, W = f.shape[:2]
        fu, _, ejes, esp, _ = ESTILOS[self.est]
        _, g = _tela()
        A = np.zeros((H, W), F32)
        for j, s in enumerate(self.t):
            if self.est != 'frase':
                s = s.upper()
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
            gg, xx = g[b0:b1, a0:a1], (np.arange(a0, a1, dtype=F32)[None] - (x + m)) / max(an, 1)
            ent = (t - self.a - j * self.cada) / self.te                       # la brocha entra de izquierda a derecha y se engancha en el papel
            if ent <= 0:
                continue
            if ent < 1.4:
                fr = np.clip((ent * 1.42 - xx) / .42, 0, 1)
                r = r * np.clip((fr * 1.5 - gg * .55) / .45, 0, 1)
            sal = (self.b - t) / self.ts                                       # y se va como se seca: lo último es lo que agarró el grano
            if sal < 1:
                r = r * np.clip((sal * 1.35 - gg) / .25, 0, 1)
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


#          (hora de entrada) → dónde. Lo que va pintado en la propia escena (la lona, las fichas) no está aquí
SITIOS = {
    6.90: dict(x=1246, y=164, cada=GU.PASO),
    28.40: dict(x=110, y=152, cada=2 * GU.PASO),
    36.60: dict(x=110, y=150, vira=TINTA),
    37.00: dict(x=110, y=228, vira=TINTA),
    47.00: dict(x=1090, y=108),
    47.40: dict(x=1090, y=184),
    52.70: dict(x=1090, y=184),
    59.40: dict(x=770, y=106),
    59.80: dict(x=770, y=182),
    66.50: dict(x=170, y=806),
    72.20: dict(x=84, y=440, cuerpo=49),
    80.60: dict(x=300, y=96),
    84.70: dict(x=150, y=536, cuerpo=62),
}


@functools.lru_cache(maxsize=1)
def textos():
    return [Texto(e, a, b, x, **SITIOS[a]) for e, a, b, x in GU.TEXTOS if a in SITIOS]


def pon(f, t, escena=None):
    for q in textos():
        f = q.pon(f, t)
    return f
