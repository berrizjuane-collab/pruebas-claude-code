"""letras.py — lo que se lee. Zilla Slab para el relato y los nombres, Hanken Grotesk para fechas y datos, como en la web.

La letra está hecha de capas, como la Banda Amarilla: entra partida en estratos que se corren hasta encajar, y se va por el mismo sitio.
Los textos y sus horas están en guion.py; aquí, dónde va cada uno.
"""
import functools
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, features

import guion as GU
from base import F32, smooth

FU = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fuentes') + '/'
MARMOL, OCRE = (239, 232, 218), (226, 190, 122)
K = 3
RAQM = features.check('raqm')
#               fuente, cuerpo, espaciado (em), interlínea, color
ESTILOS = dict(
    frase=('ZillaSlab-500', 57, .000, 1.22, MARMOL),
    fecha=('HankenGrotesk-600', 37, .012, 1.25, OCRE),
    dato=('HankenGrotesk-500', 42, .006, 1.28, MARMOL),
    titular=('ZillaSlab-700', 196, .030, .98, MARMOL),
)


@functools.lru_cache(maxsize=32)
def fuente(f, cu):
    return ImageFont.truetype(FU + f + '.ttf', cu, layout_engine=ImageFont.Layout.RAQM if RAQM else ImageFont.Layout.BASIC)


@functools.lru_cache(maxsize=96)
def linea(s, f, cu, esp, k=K):
    """un renglón compuesto → alfa a k, ancho en px, margen"""
    F = fuente(f, cu * k)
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
def _papel(semilla=3):
    """el grano, visto por la brocha: por dónde agarra antes la pintura"""
    r = np.random.default_rng(semilla)
    g = cv2.GaussianBlur(r.standard_normal((1080, 1920)).astype(F32), (0, 0), 1.0)
    h = cv2.GaussianBlur(r.standard_normal((1080, 1920)).astype(F32), (0, 0), sigmaX=30, sigmaY=1.2)
    q = .6 * g / g.std() + .8 * h / h.std()
    return np.clip(.5 + .22 * q, 0, 1).astype(F32)


class Texto:
    """x: borde o centro según ancla ('l', 'c', 'r'); y: línea de base del primer renglón; cada: segundos entre un renglón y el siguiente"""

    def __init__(self, est, a, b, txt, x, y, ancla='l', color=None, cuerpo=None, sombra=.62, entra=.62, sale=.40, cada=GU.NEGRA / 2, interlinea=None):
        self.est, self.a, self.b, self.t = est, a, b, txt.split('\n')
        self.x, self.y, self.an = x, y, ancla
        self.col = np.array(color or ESTILOS[est][4], F32)
        self.cu, self.il = cuerpo or ESTILOS[est][1], interlinea or ESTILOS[est][3]
        self.so, self.te, self.ts, self.cada = sombra, entra, sale, cada

    def _capas(self, r, ent, sal, j, X, Y, g):
        """el renglón, partido en estratos que se corren"""
        h, w = r.shape
        n = 5 if self.est != 'titular' else 8
        yy, xx = np.mgrid[0:h, 0:w].astype(F32)
        gr = self.cu * 1.15 / n
        q = (yy + .07 * (xx - w / 2) + 1.6 * np.sin(xx / 37.0 + j) + .8 * np.sin(xx / 11.0)) / gr
        b = np.clip(np.floor(q - q.min()).astype(int), 0, 39)
        rr = np.random.default_rng(int(self.a * 100) + j)
        s = np.where(np.arange(40) % 2, 1.0, -1.0) * rr.uniform(.7, 1.3, 40)
        re = rr.uniform(0, .28, 40)
        e = np.clip((ent - re) / .72, 0, 1)
        fu = np.clip((1 - sal) if sal < 1 else 0, 0, 1)
        z = np.clip((fu - .6 * re) / .82, 0, 1)
        dx = s * self.cu * (1.15 * (1 - e) ** 3 + .9 * z ** 2.2)
        al = np.clip(e * 1.9, 0, 1) * np.clip((1 - z) * 1.5, 0, 1)
        m = cv2.remap(r, xx - dx[b].astype(F32), yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        a = al[b].astype(F32)
        return m * np.clip((a * 1.35 - g) / .35, 0, 1)

    def pon(self, f, t):
        if not self.a <= t < self.b:
            return f
        H, W = f.shape[:2]
        fu, _, esp, _, _ = ESTILOS[self.est]
        g = _papel()
        A = np.zeros((H, W), F32)
        for j, s in enumerate(self.t):
            al, an, m = linea(s, fu, self.cu, esp)
            x = self.x - {'l': 0, 'c': an / 2, 'r': an}[self.an] - m
            y = self.y + j * self.il * self.cu - 1.25 * self.cu
            X, Y = int(np.floor(x)), int(np.floor(y))
            h_, w_ = al.shape[0] // K + 2, al.shape[1] // K + 2
            M = np.array([[K, 0, (X - x) * K + (K - 1) / 2], [0, K, (Y - y) * K + (K - 1) / 2]], np.float64)
            r = cv2.warpAffine(cv2.blur(al, (K, K)), M, (w_, h_), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
            a0, a1, b0, b1 = max(X, 0), min(X + w_, W), max(Y, 0), min(Y + h_, H)
            if a1 <= a0 or b1 <= b0:
                continue
            ent = (t - self.a - j * self.cada) / self.te
            if ent <= 0:
                continue
            sal = (self.b - t) / self.ts
            gg = np.pad(g[b0:b1, a0:a1], ((b0 - Y, h_ - (b1 - Y)), (a0 - X, w_ - (a1 - X))), 'edge')
            if ent < 1 or sal < 1:
                r = self._capas(r, ent, sal, j, X, Y, gg)
            r = r[b0 - Y:b1 - Y, a0 - X:a1 - X]
            gg = gg[b0 - Y:b1 - Y, a0 - X:a1 - X]
            A[b0:b1, a0:a1] = np.maximum(A[b0:b1, a0:a1], r * (1 - .20 * smooth(.74, .96, gg)))
        if A.max() <= 0:
            return f
        y0, y1 = max(0, int(self.y - 2.0 * self.cu)), min(H, int(self.y + (len(self.t) - 1) * self.il * self.cu + 1.3 * self.cu))
        s_ = slice(y0, y1)
        a = A[s_]
        if self.so:                                                      # una sombra corta y suave: despega la letra sin ponerle caja
            r = max(4, min(self.cu, 90) * .20)
            so = cv2.GaussianBlur(a, (0, 0), r) * 1.35 + cv2.GaussianBlur(a, (0, 0), max(1.2, min(self.cu, 90) * .035)) * .8
            f[s_] *= 1 - self.so * np.clip(so, 0, 1)[..., None]
        f[s_] += (self.col - f[s_]) * (a * .97)[..., None]
        return f


#          (hora de entrada) → dónde. EVEREST no está: lo escriben las linternas; ni LHOTSE: lo escribe el sol
SITIOS = {
    2.50: dict(x=118, y=944),
    5.45: dict(x=118, y=884),
    8.85: dict(x=96, y=858),
    9.20: dict(x=96, y=922),
    12.60: dict(x=96, y=884),
    16.25: dict(x=1240, y=150),
    19.50: dict(x=112, y=276),
    19.90: dict(x=122, y=348),
    20.40: dict(x=120, y=446, cuerpo=48),
    25.50: dict(x=112, y=170),
    28.75: dict(x=112, y=838),
    29.05: dict(x=112, y=904),
    33.90: dict(x=112, y=190),
    34.10: dict(x=112, y=256),
    37.75: dict(x=112, y=190),
    37.95: dict(x=112, y=256),
    41.70: dict(x=112, y=190),
    41.90: dict(x=112, y=256),
    45.60: dict(x=112, y=190),
    45.80: dict(x=112, y=256),
    49.90: dict(x=1096, y=112),
    50.30: dict(x=1096, y=178),
    56.90: dict(x=112, y=850, cuerpo=150),
    57.20: dict(x=116, y=936),
    61.70: dict(x=112, y=170),
    62.00: dict(x=112, y=236),
    65.50: dict(x=112, y=170),
    69.50: dict(x=112, y=170),
    73.60: dict(x=112, y=170),
    73.90: dict(x=112, y=236),
    78.60: dict(x=112, y=170),
    82.70: dict(x=902, y=802, ancla='c'),
    85.80: dict(x=902, y=802, ancla='c'),
}


@functools.lru_cache(maxsize=1)
def textos():
    return [Texto(e, a, b, x, **SITIOS[a]) for e, a, b, x in GU.TEXTOS if a in SITIOS]


def pon(f, t):
    for q in textos():
        f = q.pon(f, t)
    return f
