"""letras.py — las letras nacen estrechas y se ensanchan, como la montaña.

Archivo (etiquetas, cifras y título) tiene eje de anchura: va de 62 a 125. Newsreader (el relato) no lo tiene: entra apretada y fina, y se abre.
Entran con una pasada de brocha seca, de izquierda a derecha, y se van igual: lo último que queda es lo que agarró el grano del papel.
"""
import functools
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, features

from base import F32, smooth

AQUI = os.path.dirname(os.path.abspath(__file__))
FU = os.path.join(AQUI, 'fuentes') + '/'
NIEVE, HIELO, ARREBOL, GRAVA, HONDO, SERAC = (242, 240, 234), (201, 214, 220), (217, 115, 63), (28, 29, 33), (27, 58, 87), (143, 166, 179)
K = 3
RAQM = features.check('raqm')

#          fuente, cuerpo, ejes al entrar → ejes ya abierta, espaciado al entrar → abierta (em), interlínea
ESTILOS = dict(
    titulo=('A', 204, (780, 62), (800, 125), .000, .012, 1.0),
    sub=('A', 34, (440, 80), (540, 104), .000, .030, 1.34),
    fecha=('A', 42, (600, 74), (700, 108), .000, .045, 1.30),
    frase=('N', 58, (330, 46), (430, 46), -.040, .000, 1.20),
    cifra=('A', 108, (720, 62), (780, 100), -.004, .000, 1.0),
    estrecha=('A', 74, (560, 62), (620, 62), -.012, .000, 1.02),
    ancha=('A', 58, (420, 62), (620, 125), -.010, .010, 1.0),
)


@functools.lru_cache(maxsize=48)
def _fuente(f, cu, a, b):
    F = ImageFont.truetype(FU + dict(A='Archivo.ttf', N='Newsreader.ttf', I='Newsreader-Italic.ttf')[f], cu * K, layout_engine=ImageFont.Layout.RAQM if RAQM else ImageFont.Layout.BASIC)
    F.set_variation_by_axes([a, b])
    return F


@functools.lru_cache(maxsize=256)
def _mide(s, f, cu, a, b):
    """dónde empieza cada letra, en px, con los ejes en valores enteros"""
    F = _fuente(f, cu, a, b)
    d = ImageDraw.Draw(Image.new('L', (8, 8)))
    op = dict(font=F, features=['lnum', 'kern']) if RAQM else dict(font=F)
    return np.array([d.textlength(s[:i], **op) / K for i in range(len(s) + 1)])


@functools.lru_cache(maxsize=48)
def _linea(s, f, cu, a, b, esp):
    """una línea compuesta: (alfa a K, ancho en px, margen). Pillow solo entiende ejes enteros: entre uno y otro se interpola el sitio de cada letra, y así ensancharse no da tirones"""
    a0, b0 = int(a), int(b)
    p = _mide(s, f, cu, a0, b0)
    pos = p + (a - a0) * (_mide(s, f, cu, a0 + (a > a0), b0) - p) + (b - b0) * (_mide(s, f, cu, a0, b0 + (b > b0)) - p) + np.arange(len(s) + 1) * esp * cu
    F = _fuente(f, cu, int(round(a)), int(round(b)))
    m = int(cu * .35)
    im = Image.new('L', (int((pos[-1] + 2 * m) * K), int(cu * 1.7 * K)), 0)
    d = ImageDraw.Draw(im)
    op = dict(font=F, features=['lnum', 'kern']) if RAQM else dict(font=F)
    for i, c in enumerate(s):
        if c != ' ':
            d.text(((m + pos[i]) * K, cu * 1.22 * K), c, fill=255, anchor='ls', **op)
    return np.asarray(im, F32) / 255, pos[-1] - esp * cu, m


class Texto:
    """x: borde o centro según ancla ('l', 'c', 'r'); y: línea de base del primer renglón"""

    def __init__(self, est, a, b, txt, x, y, ancla='l', color=NIEVE, cuerpo=None, sombra=.55, entra=.62, sale=.46, abre=1.5, anchura=None, velo=None):
        self.est, self.a, self.b, self.t, self.x, self.y, self.an, self.col = est, a, b, txt.split('\n'), x, y, ancla, np.array(color, F32)
        self.cu = cuerpo or ESTILOS[est][1]
        self.so, self.te, self.ts, self.abre, self.anchura, self.velo = sombra, entra, sale, abre, anchura, velo

    def pon(self, f, t, diente):
        """escribe sobre f (RGB float32, 1080p) en el instante t"""
        if not self.a <= t < self.b:
            return f
        H, W = f.shape[:2]
        fu, _, e0, e1, s0, s1, il = ESTILOS[self.est]
        q = (t - self.a) / self.abre
        u = float(self.anchura(t)) if self.anchura else float(1 - (1 - min(max(q, 0), 1)) ** 3)
        u = round(u * 4000) / 4000
        ej = [round(e0[i] + (e1[i] - e0[i]) * u, 3) for i in (0, 1)]
        esp = round(s0 + (s1 - s0) * u, 6)
        A = np.zeros((H, W), F32)
        x0_, x1_ = W, 0
        for j, s in enumerate(self.t):
            al, an, m = _linea(s, fu, self.cu, ej[0], ej[1], esp)
            x = self.x - {'l': 0, 'c': an / 2, 'r': an}[self.an] - m
            y = self.y + j * il * self.cu - 1.22 * self.cu
            X, Y = int(np.floor(x)), int(np.floor(y))
            h_, w_ = al.shape[0] // K + 2, al.shape[1] // K + 2
            M = np.array([[K, 0, (X - x) * K + (K - 1) / 2], [0, K, (Y - y) * K + (K - 1) / 2]], np.float64)
            r = cv2.warpAffine(cv2.blur(al, (K, K)), M, (w_, h_), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
            a0, a1, b0, b1 = max(X, 0), min(X + w_, W), max(Y, 0), min(Y + h_, H)
            if a1 > a0 and b1 > b0:
                A[b0:b1, a0:a1] = np.maximum(A[b0:b1, a0:a1], r[b0 - Y:b1 - Y, a0 - X:a1 - X])
            x0_, x1_ = min(x0_, x + m), max(x1_, x + m + an)
        # la brocha: un frente que corre de izquierda a derecha y que se engancha en el grano
        xx = np.arange(W, dtype=F32)[None]
        L = max(x1_ - x0_, 1)
        g = diente
        ent = (t - self.a) / self.te
        fr = np.clip((ent * 1.45 - (xx - x0_) / L) / .45, 0, 1)
        pasa = np.clip((fr * 1.5 - g * .55) / .45, 0, 1) if ent < 1.35 else np.ones_like(g)
        sal = (self.b - t) / self.ts
        if sal < 1:
            pasa = pasa * np.clip((sal * 1.45 - g) / .22, 0, 1)
        A = A * pasa * (1 - .16 * smooth(.70, .95, g))
        if A.max() <= 0:
            return f
        y0, y1 = max(0, int(self.y - 2.0 * self.cu)), min(H, int(self.y + (len(self.t) - 1) * il * self.cu + 1.3 * self.cu))
        s_ = slice(y0, y1)
        a = A[s_]
        if self.so:                                                      # una sombra corta y suave: despega la letra sin ponerle caja
            r = max(3, self.cu * .16)
            so = cv2.GaussianBlur(a, (0, 0), r) * 1.25 + cv2.GaussianBlur(a, (0, 0), r * .3) * .6
            f[s_] *= 1 - self.so * np.clip(so, 0, 1)[..., None]
        f[s_] += (self.col - f[s_]) * (a * .97)[..., None]
        return f
