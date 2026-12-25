"""letras.py — los rótulos se ven primero por los huecos de una celosía, y la celosía se abre.

Young Serif y Figtree, las dos de la web (licencia OFL, en fuentes/).
"""
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from base import F32, blur, smooth

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = dict(Y='YoungSerif-Regular', f='Figtree-Regular', m='Figtree-Medium', s='Figtree-SemiBold', i='Figtree-Italic')
LANA, CLARA, OREJON, CEBADA, TINTA, NOGAL = (232, 221, 199), (245, 240, 230), (231, 194, 161), (231, 220, 195), (42, 26, 16), (90, 58, 38)
K, ENTRA, SALE = 3, .46, .34                                                         # aumento al que se dibujan; cuánto tardan en abrirse y en cerrarse


def _huecos(w, h, paso=15.0):
    """distancia al centro del hueco más cercano de una celosía de estrellas de seis, 0 en el centro y 1 en los listones"""
    y, x = np.mgrid[0:h, 0:w].astype(F32)
    d = np.full((h, w), 9.0, F32)
    a, b = paso, paso * np.sqrt(3)
    for ox, oy in ((0, 0), (a / 2, b / 2)):
        u, v = (x - ox + a / 2) % a - a / 2, (y - oy + b / 2) % b - b / 2
        q = np.stack([np.abs(u), np.abs(.5 * u + .866 * v), np.abs(.5 * u - .866 * v)]).max(0)
        d = np.minimum(d, q / (a / 2))
    return np.clip(d, 0, 1.2)


class Rotulo:
    """lineas: [(texto, estilo, cuerpo, línea de base, color, espaciado)]; x: borde izquierdo ('l'), centro ('c') o derecho ('r')"""

    def __init__(self, x, lineas, ancla='l', velo=.0, fondo=(14, 12, 14), W=1920, H=1080):
        self.velo, self.fondo = velo, np.array(fondo, F32)
        d = ImageDraw.Draw(Image.new('L', (8, 8)))
        g = []
        for s, est, cu, y, col, esp in lineas:
            f = ImageFont.truetype(os.path.join(AQUI, 'fuentes', FUENTES[est] + '.ttf'), int(round(cu * K)), layout_engine=ImageFont.Layout.RAQM)
            op = dict(font=f, features=['kern', 'lnum'])
            pos = [d.textlength(s[:i], **op) / K + i * esp * cu for i in range(len(s) + 1)]
            an = pos[-1] - esp * cu
            g.append((s, op, cu, y, col, pos, x - {'l': 0, 'c': an / 2, 'r': an}[ancla], an))
        m = 120
        x0, x1 = min(q[6] for q in g) - m, max(q[6] + q[7] for q in g) + m
        y0, y1 = min(q[3] - q[2] for q in g) - m, max(q[3] + .32 * q[2] for q in g) + m
        self.x0, self.y0, self.x1, self.y1 = int(max(x0, 0)), int(max(y0, 0)), int(min(x1, W)), int(min(y1, H))
        w, h = self.x1 - self.x0, self.y1 - self.y0
        A, self.C = np.zeros((h, w), F32), np.zeros((h, w, 3), F32)
        self.fila = np.zeros((h, w), F32)
        for j, (s, op, cu, y, col, pos, xx, an) in enumerate(g):
            im = Image.new('L', (w * K, h * K), 0)
            dr = ImageDraw.Draw(im)
            if lineas[j][5]:
                for i, c in enumerate(s):
                    dr.text(((xx + pos[i] - self.x0) * K, (y - self.y0) * K), c, fill=255, anchor='ls', **op)
            else:
                dr.text(((xx - self.x0) * K, (y - self.y0) * K), s, fill=255, anchor='ls', **op)
            a = np.asarray(im.resize((w, h), Image.LANCZOS), F32) / 255
            q = a > A
            self.C[q] = col
            A = np.maximum(A, a)
            yy = np.arange(h) + self.y0
            self.fila[(yy > y - 1.1 * cu) & (yy <= y + .4 * cu)] = j
        self.A = np.clip(A * 1.06, 0, 1)
        self.h = _huecos(w, h)
        u = (np.arange(w, dtype=F32) / max(w - 1, 1))[None]
        self.r = .34 * u + .30 * self.fila + .12 * np.random.default_rng(3).random((h // 9 + 2, w // 9 + 2)).astype(F32).repeat(9, 0).repeat(9, 1)[:h, :w]
        self.r /= self.r.max()
        # detrás de la letra no hay una sombra lisa, sino pasadas de brocha seca: cada una empieza y acaba donde quiere
        z = np.random.default_rng(5)
        ru = lambda a, b: cv2.resize(z.random((max(3, h // a), max(3, w // b)), F32), (w, h), interpolation=cv2.INTER_CUBIC)
        pelos = .60 * ru(3, 150) + .40 * ru(2, 34)
        px, py = (np.arange(w) + self.x0)[None].astype(F32), (np.arange(h) + self.y0)[:, None].astype(F32)
        v = np.zeros((h, w), F32)
        for s, op, cu, y, col, pos, xx, an in g:
            for k, dy in enumerate((-.86, -.34, .16)):
                al = cu * z.uniform(.40, .56)
                x0, x1 = xx - z.uniform(20, 95), xx + an + z.uniform(10, 105)
                cy = y + dy * cu + 5 * np.sin(px / z.uniform(150, 260) + z.uniform(0, 6))
                li = np.clip((px - x0) / z.uniform(50, 130), -1, 1) if z.random() < .5 else np.clip((px - x0) / 26, -1, 1)
                lf = np.clip((x1 - px) / z.uniform(90, 230), -1, 1)                               # al final se va quedando sin pintura
                q = np.minimum(np.minimum(li, lf), (al - np.abs(py - cy)) / (.55 * al))
                v = np.maximum(v, smooth(.0, .42, q * 1.05 - .74 * pelos) * z.uniform(.72, 1.0))
        self.v = v * (.74 + .36 * pelos)

    def abierto(self, t, a, b):
        """0..1, cuánto de abierta está la celosía en el instante t de un rótulo que vive entre a y b"""
        return min(np.clip((t - a) / ENTRA, 0, 1), np.clip((b - t) / SALE, 0, 1))

    def pon(self, f, q, grano=None):
        if q <= 0:
            return f
        s = np.s_[self.y0:self.y1, self.x0:self.x1]
        p = np.clip(q * 1.75 - .75 * self.r, 0, 1)
        ve = smooth(-.16, .10, p * 1.32 - self.h) if q < 1 else 1.0
        A = self.A * ve
        g = f[s]
        if self.velo:
            v = self.velo * self.v * smooth(0, 1, np.float32(q))
            g = g + (self.fondo - g) * v[..., None]
        if grano is not None:                                                          # la pintura no entra en todos los poros
            A = A * (1 - .16 * smooth(.9, 2.2, grano[s]))
        f = f.copy() if not f.flags.writeable else f
        f[s] = g + (self.C - g) * (A * .97)[..., None]
        return f


# ------------------------------------------------------------------ dónde va cada rótulo del guion
def _dos(x, y, ancla, a, b, ca=54, cb=36, c1=CLARA, c2=LANA, velo=.34, salto=None, **k):
    li = []
    for i, s in enumerate(a if isinstance(a, tuple) else (a,)):
        li.append((s, 'Y', ca, y + i * ca * 1.18, c1, .0))
    y2 = li[-1][3] + (salto or cb * 1.62)
    for i, s in enumerate(b if isinstance(b, tuple) else (b,)):
        if s:
            li.append((s, 'm', cb, y2 + i * cb * 1.36, c2, .004))
    return Rotulo(x, li, ancla, velo, **k)


def rotulo(i, titular, detalle, sitio):
    """el rótulo i del guion, ya colocado"""
    if sitio == 'abajo':
        return _dos(960, 962 if detalle else 990, 'c', titular, detalle, 58 if not detalle else 56, 37, velo=.62)
    if sitio == 'quinta':
        return Rotulo(1846, [(titular, 'Y', 128, 200, TINTA, .0), (detalle, 'm', 37, 254, TINTA, .004)], 'r', .0)
    if sitio == 'sin':
        return Rotulo(1184, [(titular, 'Y', 60, 156, CLARA, .0)], 'l', .0)
    if sitio.startswith('sin'):
        return Rotulo(1184, [(titular, 'Y', 46, 227 + 62 * int(sitio[3]), LANA, .0)], 'l', .0)
    if sitio == 'hoja':
        return _dos(112, 168, 'l', titular, detalle, 54, 37, TINTA, (74, 50, 34), 0.0)
    if sitio == 'centro':
        return _dos(960, 660 if detalle else 676, 'c', titular, detalle, 54, 38, velo=.0)
    if sitio == 'derecha':
        return _dos(1250, 806, 'l', titular, detalle, 40, 34, velo=.45)
    if sitio == 'izquierda':
        return _dos(118, 742, 'l', ('Gerfried Göschl, Cedric Hählen', 'y Nisar Hussain Sadpara'), detalle, 40, 34, velo=.45)
    if sitio == 'pie':
        return _dos(960, 992, 'c', titular, detalle, 50, 34, velo=.0)
    if sitio == 'titulo':
        if titular.startswith('GASH'):
            return Rotulo(960, [(titular, 'Y', 104, 168, CLARA, .055), (detalle, 'm', 42, 238, OREJON, .06)], 'c', .22)
        return Rotulo(960, [(titular, 'Y', 56, 148, CLARA, .0), (detalle, 'Y', 56, 220, OREJON, .0)], 'c', .22)
    if titular.startswith(('Gasherbrum', '1892', 'Hidden')):
        return _dos(960, 128, 'c', titular, detalle, 60, 38, velo=.16)
    if titular.startswith('Dos nombres'):
        return Rotulo(960, [(titular, 'Y', 52, 122, CLARA, .0), (detalle, 'Y', 52, 188, CLARA, .0)], 'c', .30)
    if titular.startswith('5 de julio'):
        return _dos(112, 166, 'l', titular, detalle, 54, 38, velo=.30)
    if titular.startswith('La única'):
        return Rotulo(112, [('La única primera', 'Y', 48, 156, CLARA, .0), ('ascensión estadounidense', 'Y', 48, 215, CLARA, .0), ('de un ochomil.', 'Y', 48, 274, CLARA, .0)], 'l', .30)
    if titular.startswith('Messner'):
        return _dos(1184, 160, 'l', titular, detalle, 56, 38, velo=.0)
    raise ValueError(titular)


if __name__ == '__main__':
    import guion
    im = np.full((1080, 1920, 3), (70, 74, 78), F32)
    hojas = []
    for i, (a, b, t, d, s) in enumerate(guion.TEXTOS):
        r = rotulo(i, t, d, s)
        f = np.full((1080, 1920, 3), (222, 214, 200) if s == 'hoja' else (62, 60, 62), F32)
        r.pon(f, .55 if i % 5 == 4 else 1.0)
        print(f'{a:6.2f} {t[:34]:36s} x {r.x0}-{r.x1}  y {r.y0}-{r.y1}')
        hojas.append(cv2.resize(f, (640, 360), interpolation=cv2.INTER_AREA))
    hojas += [np.zeros_like(hojas[0])] * (-len(hojas) % 5)
    cv2.imwrite(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'salida', 'rotulos.jpg'), np.vstack([np.hstack(hojas[i:i + 5]) for i in range(0, len(hojas), 5)])[..., ::-1])
