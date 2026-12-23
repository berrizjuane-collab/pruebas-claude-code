"""letras.py — la palabra también se deposita: la pintura entra por el grano del lienzo, de izquierda a derecha, y se gasta al irse.

Las frases salen de guion.py; aquí solo se decide dónde van, a qué tamaño y en cuántas líneas.
"""
import glob
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from base import F32, Ctx, blur, smooth
from guion import ESCENAS, T

AQUI = os.path.dirname(os.path.abspath(__file__))
FU = os.path.join(AQUI, '..', '..', '..', 'ochomiles-web', 'annapurna', 'fonts')
CA = os.path.join(AQUI, '..', 'cache')
W, H = 1920, 1080
ATRIBUCION = ('Relieve: Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, '
              'facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados · Color: datos modificados de Copernicus Sentinel 2020')
_c = ATRIBUCION.index('facilitado')
NIEVE, TINTA, AMANECER, BRUMA = (240, 236, 224), (34, 36, 47), (232, 164, 138), (193, 193, 191)


def _ttf(nom):
    """de woff2 a ttf, una sola vez"""
    o = os.path.join(CA, nom + '.ttf')
    if not os.path.exists(o):
        from fontTools.ttLib import TTFont
        f = TTFont(os.path.join(FU, nom + '.woff2'))
        f.flavor = None
        f.save(o)
    return o


_F = {}


def letra(estilo, cuerpo):
    k = (estilo, cuerpo)
    if k not in _F:
        nom = {'r': 'CormorantGaramond-VF', 'i': 'CormorantGaramond-Italic-VF', 'd': 'TiroDevanagariHindi-Regular'}[estilo[0]]
        f = ImageFont.truetype(_ttf(nom), cuerpo, layout_engine=ImageFont.Layout.RAQM)
        if estilo[0] != 'd':
            f.set_variation_by_axes([int(estilo[1:] or 600)])
        _F[k] = f
    return _F[k]


class Texto:
    """lineas: [(cadena, estilo, cuerpo, espaciado entre letras, salto hasta la siguiente)]"""

    def __init__(self, a, b, x, y, lineas, color=NIEVE, ancla='l', velo=0.55, ritmo=1.0, seed=0):
        self.a, self.b, self.color, self.velo = a, b, np.array(color, F32), velo
        K = 2
        im = Image.new('L', (W * K, H * K), 0)
        d = ImageDraw.Draw(im)
        orden = np.zeros((H, W), F32)
        yy, n, x0s, x1s = y, len(lineas), [], []
        for j, (s, est, cu, esp, salto) in enumerate(lineas):
            f = letra(est, int(cu * K))
            fe = ['lnum'] if est[0] != 'd' else None
            an = sum(d.textlength(c, font=f, features=fe) for c in s) + esp * K * (len(s) - 1) if esp else d.textlength(s, font=f, features=fe)
            px = x * K - {'l': 0, 'c': an / 2, 'r': an}[ancla]
            q = px
            if esp:
                for c in s:
                    d.text((q, yy * K), c, font=f, fill=255, anchor='ls', features=fe)
                    q += d.textlength(c, font=f, features=fe) + esp * K
            else:
                d.text((q, yy * K), s, font=f, fill=255, anchor='ls', features=fe)
            xa, xb = px / K, (px + an) / K
            x0s.append(xa); x1s.append(xb)
            r0, r1 = int(max(0, yy - cu * 1.05)), int(min(H, yy + salto - 0.0 if j < n - 1 else H))
            u = np.clip((np.arange(W, dtype=F32) - xa) / max(xb - xa, 1), 0, 1)
            orden[r0:r1] = (0.62 * u + 0.30 * j)[None] * ritmo
            yy += salto
        self.m = np.asarray(im.resize((W, H), Image.LANCZOS), F32) / 255
        self.caja = (min(x0s), y - lineas[0][2], max(x1s), yy)
        if min(x0s) < 40 or max(x1s) > W - 40 or self.m[:24].max() > 0 or self.m[-24:].max() > 0:
            print('¡texto fuera de margen!', lineas, self.caja)
        g = Ctx(W, H, 77 + seed)
        z = g.normal(0.9) / 0.35 + g.normal(3.0) / 0.10
        z = z / z.std()
        self.tau = orden + 0.16 * np.clip(z, -2, 2) + 0.30                      # cuándo agarra cada punto del grano
        self.z = z
        q = cv2.dilate(self.m, np.ones((9, 9), np.uint8))
        self.sombra = np.clip(0.55 * blur(q, 14) + 2.1 * blur(q, 62), 0, 1) ** 1.15 * velo if velo else None      # un velo ancho, sin borde: que no parezca mancha
        self.nace = (blur(q * orden, 40) + 1e-6 * orden) / (blur(q, 40) + 1e-6) + 0.30 if velo else None            # el velo nace con cada palabra, nunca antes
        self.gasta = 0.94 + 0.06 * np.clip(z, -1.5, 1.0)

    def pon(self, a, t):
        if not (self.a - 0.1 < t < self.b + 0.45):
            return a
        s = t - self.a
        k = smooth(-0.07, 0.07, s - self.tau * 0.92)
        f = smooth(-0.10, 0.10, (self.b + 0.16 + 0.10 * np.clip(self.z, -2, 2)) - t)
        if self.sombra is not None:
            v = self.sombra * smooth(-0.05, 0.55, s - self.nace * 0.92) * smooth(self.b + 0.4, self.b, t)
            a = a * (1 - v)[..., None] + np.array((22, 24, 34), F32) * (v * 0.9)[..., None] * 1.0
        m = (self.m * k * f * self.gasta)[..., None]
        return a + (self.color - a) * m


def frases(k):
    return [(T[k][0] + a, T[k][0] + b, t) for a, b, t in next(e[3] for e in ESCENAS if e[0] == k)]


def todos():
    """todas las palabras de la pieza, ya compuestas"""
    out = []

    def pon(k, i, x, y, comp, **o):
        a, b, t = frases(k)[i]
        ls = comp(t)
        plano = lambda s: ''.join(c for c in s if c not in ' /·')
        assert plano(''.join(l[0] for l in ls)) == plano(t), (t, ls)            # lo que se compone es lo que dice el guion
        out.append(Texto(a, b, x, y, ls, seed=len(out), **o))
    parte = lambda *c: (lambda t: _corta(t, c))
    par = lambda t: [(t.split(' · ')[0], 'i500', 106, 0, 76), (t.split(' · ')[1], 'r500', 50, 1.5, 0)]
    # 1 · el cuenco
    pon('cuenco', 0, 190, 330, par)
    pon('cuenco', 1, 190, 540, par)
    pon('cuenco', 2, 190, 430, parte(('«la que está llena', 'i500', 76, 0, 86), ('de alimento»', 'i500', 76, 0, 0)))
    # 2 · el nombre
    pon('montana', 0, 960, 104, lambda t: [(s, *q) for s, q in zip(t.split(' / '), (('d', 66, 0, 108), ('r600', 122, 26, 54), ('i500', 44, 1, 46), ('d', 32, 2, 0)))], ancla='c', velo=0.35)
    # 3 · los ríos
    pon('rios', 0, 960, 210, parte(('Sus nieves alimentan cuatro ríos', 'i500', 80, 0, 0)), ancla='c')
    pon('rios', 1, 960, 150, parte(('Kali Gandaki · Modi · Seti · Marsyangdi', 'i500', 64, 1, 0)), ancla='c', velo=0.45, ritmo=2.2)
    # 4 · el mito
    pon('shiva', 0, 130, 300, parte(('Cuenta el mito', 'i500', 72, 0, 82), ('que Parvati desapareció', 'i500', 72, 0, 0)))
    pon('shiva', 1, 130, 300, parte(('Y Shiva tuvo que venir', 'i500', 72, 0, 82), ('con su cuenco de mendigo', 'i500', 72, 0, 0)))
    anno = lambda *c: (lambda t: _corta(t.replace(' · ', ' ', 1), c))
    pon('mapas', 0, 1270, 205, anno(('1950', 'r500', 150, 4, 92), ('Mapas equivocados:', 'i600', 62, 0, 68), ('casi un mes solo en', 'i500', 62, 0, 68), ('encontrar el camino', 'i500', 62, 0, 0)), color=TINTA, velo=0)
    pon('cumbre', 0, 1000, 180, anno(('3 de junio', 'r500', 96, 1, 74), ('Maurice Herzog y Louis Lachenal', 'i500', 52, 0, 0)))
    pon('cumbre', 1, 1000, 190, anno(('8091 m', 'r500', 124, 2, 80), ('El primer ochomil,', 'i500', 56, 0, 62), ('sin oxígeno embotellado', 'i500', 56, 0, 0)))
    pon('guantes', 0, 110, 200, parte(('Cerca de la cima,', 'i500', 66, 0, 76), ('Herzog perdió los guantes', 'i500', 66, 0, 0)))
    pon('bajada', 0, 130, 210, parte(('Un alud', 'i500', 96, 0, 0)))
    pon('bajada', 1, 110, 300, parte(('Una noche', 'i500', 80, 0, 88), ('en una grieta', 'i500', 80, 0, 0)))
    pon('bajada', 2, 960, 560, parte(('La ceguera de la nieve', 'i500', 84, 0, 0)), color=(66, 76, 108), ancla='c', velo=0)
    pon('bajada', 3, 960, 560, parte(('El precio: dedos de pies y manos', 'i500', 80, 0, 0)), ancla='c', velo=0.45)
    pon('sur', 0, 110, 146, anno(('1970', 'r500', 128, 4, 66), ('La cara sur: tres', 'i500', 56, 0, 60), ('kilómetros de roca y hielo', 'i500', 56, 0, 0)))
    pon('mujeres', 0, 90, 700, anno(('1978', 'r500', 132, 4, 78), ('Una expedición femenina,', 'i600', 54, 0, 62), ('pagada con camisetas', 'i600', 54, 0, 0)))
    pon('mujeres', 1, 90, 730, parte(('Dos de ellas', 'i600', 58, 0, 66), ('hacen cumbre.', 'i600', 58, 0, 92), ('Otras dos', 'i600', 58, 0, 66), ('no vuelven.', 'i600', 58, 0, 0)))
    pon('invierno', 0, 130, 230, anno(('1987', 'r500', 140, 4, 78), ('La primera invernal', 'i500', 60, 0, 0)), ritmo=0.7)
    pon('cifra', 0, 130, 330, parte(('61 muertes', 'r500', 104, 1, 80), ('por 191 cumbres', 'r500', 64, 0, 66), ('hasta 2012', 'i500', 48, 0, 0)), velo=0)
    pon('cifra', 1, 130, 330, parte(('75 por 559', 'r500', 104, 1, 80), ('a comienzos de 2025', 'i500', 48, 0, 0)), velo=0)
    pon('cifra', 2, 130, 985, parte(('Fuente: Himalayan Database', 'i500', 30, 0.5, 0)), color=BRUMA, velo=0)
    pon('lungta', 0, 960, 980, parte(('Que se deshilachen forma parte del rito', 'i500', 64, 0, 0)), ancla='c')
    pon('cita', 0, 960, 112, lambda t: [(t.split(' / ')[0], 'i500', 70, 0, 56), (t.split(' / ')[1], 'r500', 32, 4, 0)], ancla='c', velo=0.45, ritmo=1.6)
    # el relieve no es nuestro: se dice en pantalla
    out.append(Texto(T['cita'][0] + 1.4, T['cita'][0] + 6.2, 960, 1012, [(ATRIBUCION[:_c], 'r600', 21, 0.3, 26), (ATRIBUCION[_c:], 'r600', 21, 0.3, 0)], color=NIEVE, ancla='c', velo=0.88, ritmo=1.2, seed=99))
    return out


def _corta(t, c):
    return list(c)


if __name__ == '__main__':
    import sys
    fondo = np.zeros((H, W, 3), F32) + (70, 84, 120)
    for i, x in enumerate(todos()):
        cv2.imwrite(sys.argv[1] % i, x.pon(fondo.copy(), min(x.b, x.a + 2.2) - 0.05)[..., ::-1])
