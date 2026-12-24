"""letras.py — cada letra es una losa a su propia distancia: solo desde un punto del camino forman palabra.

Entran cuando quien mira llega a ese punto y se descolocan cuando sigue andando, con el mismo giro que el cuadro.
Marcellus, Alegreya Sans y Noto Serif Tibetan, las tres de la web (licencia OFL, en fuentes/).
"""
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from base import F32, blur, smooth

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = dict(M='Marcellus-Regular', a='AlegreyaSans-Regular', m='AlegreyaSans-Medium', i='AlegreyaSans-Italic', t='NotoSerifTibetan')
PIZARRA, LIQUEN, BANDERA, NIEVE, TINTA = (59, 66, 80), (201, 166, 70), (168, 67, 47), (238, 240, 242), (30, 34, 44)
K = 3                                                      # las letras se recortan a este aumento


def _letra(s, est, cu):
    f = ImageFont.truetype(os.path.join(AQUI, 'fuentes', FUENTES[est] + '.ttf'), int(cu * K), layout_engine=ImageFont.Layout.RAQM)
    return f, dict(font=f, features=['lnum'] if est in 'Mami' else None)


class Letrero:
    """lineas: [(texto, estilo, cuerpo, y, color, espaciado)]; x: borde izquierdo o centro"""

    def __init__(self, x, lineas, ancla='l', seed=1, hondo=230, W=1920, H=1080):
        self.W, self.H, self.L = W, H, []
        r = np.random.default_rng(seed)
        d = ImageDraw.Draw(Image.new('L', (8, 8)))
        xs = []
        for j, (s, est, cu, y, col, esp) in enumerate(lineas):
            f, op = _letra(s, est, cu)
            pos = [d.textlength(s[:i], **op) / K + i * esp * cu for i in range(len(s) + 1)]
            x0 = x - {'l': 0, 'c': (pos[-1] - esp * cu) / 2, 'r': pos[-1] - esp * cu}[ancla]
            xs += [x0, x0 + pos[-1]]
            for i, c in enumerate(s):
                if c == ' ':
                    continue
                m = int(cu * .5)
                w_, h_ = int((pos[i + 1] - pos[i] + 2 * m) * K), int(cu * 1.9 * K)
                im = Image.new('L', (w_, h_), 0)
                ImageDraw.Draw(im).text((m * K, int(cu * 1.35 * K)), c, fill=255, anchor='ls', **op)
                self.L.append((np.asarray(im, F32) / 255, x0 + pos[i] - m, y - cu * 1.35, col, r.uniform(-hondo, hondo), j, (x0 + pos[i] - x) / 900))
        self.caja = (min(xs), min(l[3] - l[2] for l in lineas), max(xs), max(l[3] for l in lineas))

    def mapa(self, ang, q=1.0):
        """ang: cuánto falta (o sobra) de giro, en radianes; q: cuánta letra ha entrado, 0..1 → (color, alfa)"""
        A, C = np.zeros((self.H, self.W), F32), np.zeros((self.H, self.W, 3), F32)
        co, se = np.cos(ang), np.sin(ang)
        for m, x, y, col, z, j, u in self.L:
            a = float(smooth(0, 1, np.clip(q * 1.9 - .55 * np.clip(u, -.3, 1) - .25 * j, 0, 1)))
            if a <= 0:
                continue
            w = m.shape[1] / K
            s = 1 / (1 + z * co / 2600 * np.sin(2 * abs(ang)))
            cx = self.W / 2 + ((x + w / 2 - self.W / 2) * co - z * se) * s
            cy = self.H / 2 + (y + m.shape[0] / K / 2 - self.H / 2) * s
            ex, ey = max(co, .03) * s / K, s / K
            M = np.array([[ex, 0, cx - m.shape[1] * ex / 2], [0, ey, cy - m.shape[0] * ey / 2]], np.float64)
            x0, x1 = int(np.floor(M[0, 2])) - 1, int(np.ceil(M[0, 2] + m.shape[1] * ex)) + 2
            y0, y1 = int(np.floor(M[1, 2])) - 1, int(np.ceil(M[1, 2] + m.shape[0] * ey)) + 2
            X0, X1, Y0, Y1 = max(x0, 0), min(x1, self.W), max(y0, 0), min(y1, self.H)
            if X1 <= X0 or Y1 <= Y0:
                continue
            M[0, 2] -= X0
            M[1, 2] -= Y0
            g = cv2.GaussianBlur(m, (0, 0), max(.01, .42 * K * max(1, 1 / max(co, .2))))
            t = np.clip(cv2.warpAffine(g, M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR), 0, 1) * a
            p = t > A[Y0:Y1, X0:X1]
            A[Y0:Y1, X0:X1] = np.maximum(A[Y0:Y1, X0:X1], t)
            C[Y0:Y1, X0:X1][p] = col
        return C, A

    def pon(self, f, ang, q, grano=None, velo=0.0, claro=(222, 219, 208)):
        """escribe sobre f (RGB float32). velo: niebla suave detrás, para que se lea"""
        C, A = self.mapa(ang, q)
        if A.max() <= 0:
            return f
        if velo:
            x0, y0, x1, y1 = self.caja
            yy, xx = np.mgrid[0:self.H, 0:self.W].astype(F32)
            d = np.hypot(np.maximum(np.maximum(x0 - xx, xx - x1), 0) / 300, np.maximum(np.maximum(y0 - yy, yy - y1), 0) / 130)
            n = cv2.resize(np.random.default_rng(5).random((5, 9), F32), (self.W, self.H), interpolation=cv2.INTER_CUBIC)      # jirones, no un rectángulo
            v = velo * np.exp(-(d / 1.5) ** 1.4) * (.55 + .75 * n) * min(1, q * 1.6) * np.cos(min(abs(ang) * 2, np.pi / 2))
            f = f + (np.array(claro, F32) - f) * v[..., None]
        if grano is not None:                                                    # la pintura no entra en todos los poros
            A = A * (1 - .30 * smooth(.62, .92, grano))
        return f + (C - f) * (A * .96)[..., None]
