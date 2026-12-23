"""letras.py — las palabras se inscriben: letra a letra, de un golpe seco, como en una placa; y al irse, el viento las lija de izquierda a derecha.

Las frases y sus tiempos salen de guion.py; aquí solo se decide dónde van, a qué tamaño y en cuántas líneas.
Cinzel para lo que se graba (fechas, la hora); Spectral para lo que se cuenta. Son las letras de la web del K2.
"""
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from base import F32, Ctx, blur, smooth
from guion import ESCENAS

AQUI = os.path.dirname(os.path.abspath(__file__))
FU = os.path.join(AQUI, '..', '..', '..', 'ochomiles-web', 'k2', 'assets', 'fuentes')
CA = os.path.join(AQUI, '..', 'cache')
W, H = 1920, 1080
ATRIBUCION = ('Relieve: producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, '
              'facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados')
_c = ATRIBUCION.index('facilitado')
NIEVE, NIEBLA, TINTA = (232, 237, 242), (172, 184, 204), (24, 30, 44)
TIPOS = {'l': 'spectral-300', 'li': 'spectral-300i', 'r': 'spectral-400', 'ri': 'spectral-400i', 'm': 'spectral-500', 'c': 'cinzel-var'}


def _ttf(nom):
    """de woff2 a ttf, una sola vez"""
    o = os.path.join(CA, nom + '.ttf')
    if not os.path.exists(o):
        from fontTools.ttLib import TTFont
        f = TTFont(os.path.join(FU, nom + '.woff2'))
        f.flavor = None
        f.save(o + f'.{os.getpid()}')
        os.replace(o + f'.{os.getpid()}', o)
    return o


_F = {}


def letra(estilo, cuerpo):
    k = (estilo, cuerpo)
    if k not in _F:
        e = estilo.rstrip('0123456789')
        f = ImageFont.truetype(_ttf(TIPOS[e]), cuerpo, layout_engine=ImageFont.Layout.RAQM)
        if e == 'c':
            f.set_variation_by_axes([int(estilo[1:] or 500)])
        _F[k] = f
    return _F[k]


class Texto:
    """lineas: [(cadena, estilo, cuerpo, espaciado entre letras, salto hasta la siguiente)]"""

    def __init__(self, a, b, x, y, lineas, color=NIEVE, ancla='l', velo=.55, ritmo=1.0, seed=0):
        self.a, self.b, self.color, self.velo = a, b, np.array(color, F32), velo
        K = 2
        im = Image.new('L', (W * K, H * K), 0)
        d = ImageDraw.Draw(im)
        orden = np.zeros((H, W), F32)
        yy, n, x0s, x1s, antes = y, len(lineas), [], [], 0
        total = sum(len(l[0]) for l in lineas)
        paso = min(.030, .95 / total) * ritmo                                        # lo que tarda cada letra
        for j, (s, est, cu, esp, salto) in enumerate(lineas):
            f = letra(est, int(cu * K))
            fe = ['lnum'] if est[0] != 'c' else None
            lar = lambda t: d.textlength(t, font=f, features=fe)
            pos = [sum(lar(c) for c in s[:i]) + esp * K * i for i in range(len(s) + 1)] if esp else [lar(s[:i]) for i in range(len(s) + 1)]
            an = pos[-1] - (esp * K if esp else 0)
            px = x * K - {'l': 0, 'c': an / 2, 'r': an}[ancla]
            if esp:
                for c, q in zip(s, pos):
                    d.text((px + q, yy * K), c, font=f, fill=255, anchor='ls', features=fe)
            else:
                d.text((px, yy * K), s, font=f, fill=255, anchor='ls', features=fe)
            xa, xb = px / K, (px + an) / K
            x0s.append(xa), x1s.append(xb)
            r0, r1 = int(max(0, yy - cu * 1.05)), int(min(H, yy + salto if j < n - 1 else H))
            i = np.interp(np.arange(W), (px + np.array(pos)) / K, np.arange(len(pos)))          # a qué letra pertenece cada columna
            orden[r0:r1] = ((antes + np.floor(i) + .35 * (i - np.floor(i))) * paso)[None]
            antes += len(s)
            yy += salto
        self.m = np.asarray(im.resize((W, H), Image.LANCZOS), F32) / 255
        self.caja = (min(x0s), y - lineas[0][2], max(x1s), yy)
        if min(x0s) < 40 or max(x1s) > W - 40 or self.m[:24].max() > 0 or self.m[-14:].max() > 0:
            print('¡texto fuera de margen!', lineas, self.caja)
        g = Ctx(W, H, 177 + seed)
        z = g.normal(.9) / .35 + g.normal(3.0) / .10
        z = z / z.std()
        self.tau = orden + .035 * np.clip(z, -2, 2) + .08
        self.z = z
        q = cv2.dilate(self.m, np.ones((9, 9), np.uint8))
        self.sombra = np.clip(.55 * blur(q, 14) + 2.1 * blur(q, 62), 0, 1) ** 1.15 * velo if velo else None      # un velo ancho, sin borde
        self.nace = (blur(q * orden, 40) + 1e-6 * orden) / (blur(q, 40) + 1e-6) + .05 if velo else None
        self.gasta = .95 + .05 * np.clip(z, -1.5, 1.0)
        xx = (np.arange(W, dtype=F32)[None] - min(x0s)) / max(max(x1s) - min(x0s), 1)
        self.sale = .26 * np.clip(xx, 0, 1) + .07 * np.clip(z, -2, 2)                        # el viento la lija de izquierda a derecha

    def pon(self, a, t):
        if not (self.a - .1 < t < self.b + .5):
            return a
        s = t - self.a
        k = smooth(-.035, .035, s - self.tau)
        k = k * (1 + .22 * np.exp(-np.maximum(s - self.tau, 0) * 9))                          # el golpe: entra un punto más clara y se asienta
        f = smooth(-.05, .05, self.b + .02 + self.sale - t)
        if self.sombra is not None:
            v = self.sombra * smooth(-.05, .40, s - self.nace) * smooth(self.b + .42, self.b, t)
            a = a * (1 - v)[..., None] + np.array((11, 15, 26), F32) * v[..., None]
        m = (self.m * np.clip(k * f * self.gasta, 0, 1.12))[..., None]
        return np.clip(a + (self.color - a) * m, 0, 255)


def frases(k):
    return next(e[4] for e in ESCENAS if e[0] == k)


def todos():
    """todas las palabras de la pieza, ya compuestas"""
    out = []

    def pon(k, i, x, y, ls, **o):
        a, b, t = frases(k)[i]
        plano = lambda s: ''.join(c for c in s if c not in ' /').lower()
        assert plano(''.join(l[0] for l in ls)) == plano(t), (t, ls)            # lo que se compone es lo que dice el guion
        out.append(Texto(a, b, x, y, ls, seed=len(out), **o))
    N = lambda s, c=54, salto=68: (s, 'r', round(c * 1.07), .3, round(salto * 1.05))
    # 1 · la medida
    pon('medida', 0, 1160, 740, [('1856.', 'c500', 118, 9, 84), N('Un teodolito, a más de', 50, 62), N('doscientos kilómetros.', 50, 0)])
    pon('medida', 1, 110, 400, [('K1, K2.', 'c500', 92, 7, 92), N('No eran nombres:', 52, 66), N('eran el orden', 52, 66), N('de una libreta.', 52, 0)], velo=.4)
    # 2 · ketu
    pon('ketu', 0, 110, 330, [N('Al K1 le devolvieron su nombre.', 54, 92), N('De este, nadie supo decir', 54, 68), N('cuál era.', 54, 0)], velo=.45)
    pon('ketu', 1, 110, 310, [N('«Chogori» apenas se oye', 54, 68), N('en el valle.', 54, 92), N('Los baltís dicen Ketu:', 54, 68), N('«K2», en su voz.', 54, 0)], velo=.45)
    # 3 · la cuerda
    pon('cuerda', 0, 1090, 190, [('Agosto de 1953.', 'c500', 74, 4, 84), N('Bajan a un compañero enfermo,', 50, 64), N('en plena tormenta.', 50, 0)], velo=.72)
    pon('cuerda', 1, 110, 880, [N('Uno resbala', 62, 78), N('y arrastra a los demás.', 62, 0)], velo=.6)
    pon('cuerda', 2, 1000, 230, [('Pete Schoening', 'm', 66, .6, 78), N('detiene él solo a cinco.', 60, 0)], velo=.72)
    pon('cuerda', 3, 1000, 230, [N('Horas después, un alud', 60, 76), N('se lleva a Art Gilkey.', 60, 0)], velo=.72)
    # 4 · la repisa
    pon('repisa', 0, 1100, 150, [('1954.', 'c500', 92, 6, 78), N('Bonatti y Mehdi suben', 50, 64), N('el oxígeno a otros dos.', 50, 0)], velo=.5)
    pon('repisa', 1, 1100, 210, [N('Pasan la noche al raso,', 54, 70), N('a más de ocho mil metros.', 54, 0)], velo=.5)
    pon('repisa', 2, 1100, 210, [N('Mehdi perdió', 54, 70), N('los dedos de los pies.', 54, 0)], velo=.5)
    pon('repisa', 3, 1100, 210, [N('El acuerdo tardó', 54, 70), N('cincuenta años.', 54, 0)], velo=.5)
    # 5 · el serac
    pon('serac', 0, 1130, 800, [('1 de agosto de 2008.', 'c500', 58, 3, 76), N('Cuello de Botella.', 58, 0)], velo=.72)
    pon('serac', 1, 960, 270, [N('Entre ese día y el siguiente', 60, 82), ('murieron once.', 'm', 60, .6, 0)], ancla='c', velo=.5)
    # 6 · los diez
    pon('diez', 0, 120, 150, [('16 de enero de 2021.', 'c500', 68, 4, 84), N('Nadie había llegado en invierno.', 54, 0)], velo=.4)
    pon('diez', 1, 120, 160, [N('A diez metros de la cima,', 58, 76), N('se esperan unos a otros.', 58, 0)], velo=.4)
    pon('diez', 2, 960, 170, [('Diez nepalíes.', 'm', 66, .6, 84), N('Ninguno quiso ser el primero.', 58, 0)], ancla='c', velo=.4)
    pon('diez', 3, 960, 300, [('16:58', 'c500', 210, 30, 0)], ancla='c', velo=.35, ritmo=5.0)
    out[-1].a -= .09                                                                 # para que el primer trazo caiga con la nota, no detrás
    # 7 · la cuenta
    pon('cuenta', 0, 120, 430, [N('Durante medio siglo,', 54, 72), N('por cada cuatro personas', 54, 72), N('en la cumbre', 54, 72), N('moría una.', 54, 0)], velo=.85)
    pon('cuenta', 1, 960, 1000, [N('Hoy ronda una por cada diez, según quién lleve la cuenta.', 54, 0)], ancla='c', velo=.9)
    # 8 · el esqueleto
    a, b, t = frases('esqueleto')[0]
    pon('esqueleto', 0, 960, 905, [('«…solo el esqueleto de un nombre,', 'li', 50, .3, 60), ('todo roca y hielo y tormenta y abismo.»', 'li', 50, .3, 44), ('FOSCO MARAINI', 'c500', 23, 6, 0)], ancla='c', velo=.85, ritmo=1.3)
    # el relieve no es nuestro: se dice en pantalla
    out.append(Texto(a + .5, b, 960, 1050, [(ATRIBUCION, 'r', 17.5, .2, 0)], color=NIEBLA, ancla='c', velo=.85, ritmo=.2, seed=99))
    return out


if __name__ == '__main__':
    import sys
    fondo = np.zeros((H, W, 3), F32) + (40, 50, 72)
    v = [cv2.resize(x.pon(fondo.copy(), x.b - .05)[..., ::-1], (640, 360), interpolation=cv2.INTER_AREA) for x in todos()]
    while len(v) % 3:
        v.append(v[0] * 0)
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(v[i:i + 3]) for i in range(0, len(v), 3)]))
