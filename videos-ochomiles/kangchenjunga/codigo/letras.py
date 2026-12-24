"""letras.py — la palabra escrita: entra como tinta de oro, del hueso de cada letra hacia fuera, y al asentarse se vuelve hueso; se va embebida en el soporte.

Las frases y sus segundos salen de guion.py; aquí solo se decide dónde van, a qué tamaño y en cuántas líneas.
Letras: Eczar y Hind, las de la web (licencia OFL, en su carpeta fonts/).
"""
import os
import re

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from base import F32, Ctx, blur, smooth
from guion import TEXTOS

AQUI = os.path.dirname(os.path.abspath(__file__))
CA = os.path.join(AQUI, '..', 'cache')
W, H = 1920, 1080
ATRIBUCION = ('Relieve: Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, '
              'facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados · Color: datos modificados de Copernicus Sentinel')
HUESO, HUESO2, ORO, TINTA, LACA = (236, 230, 216), (206, 200, 188), (222, 180, 92), (35, 32, 28), (154, 46, 37)
PLATA, TURQ, CEB = (195, 200, 206), (92, 188, 180), (222, 196, 142)
FUENTES = {'e': 'eczar', 'h': 'hind-Medium', 'n': 'hind-Regular'}


def _ttf(k):
    o = os.path.join(CA, FUENTES[k] + '.ttf')
    if not os.path.exists(o):
        from fontTools.ttLib import TTFont
        f = TTFont(os.path.join(AQUI, '..', '..', '..', 'kangchenjunga', 'fonts', FUENTES[k] + '.woff2'))
        f.flavor = None
        f.save(o)
    return o


_F = {}


def letra(estilo, cuerpo):
    """estilo: e600 (Eczar, con su peso), h (Hind)"""
    if (estilo, cuerpo) not in _F:
        f = ImageFont.truetype(_ttf(estilo[0]), cuerpo)
        try:
            f.set_variation_by_axes([int(estilo[1:] or 500)])
        except OSError:
            pass
        _F[estilo, cuerpo] = f
    return _F[estilo, cuerpo]


class Texto:
    """lineas: [(cadena, estilo, cuerpo, color o None, salto hasta la siguiente)]. pasos: [(desde qué letra, segundo)] para que las palabras entren con la música"""

    def __init__(self, a, b, x, y, lineas, color=HUESO, ancla='l', velo=0.5, seed=0, ritmo=1.0, pasos=None, tinta=ORO, sale=.7, hondo=(16, 18, 28), aire=0):
        self.a, self.b, self.velo, self.tinta, self.dsale, self.hondo = a, b, velo, np.array(tinta, F32), sale, np.array(hondo, F32)
        K = 2
        orden, col = np.zeros((H, W), F32), np.zeros((H, W, 3), F32) + np.array(color, F32)
        m, nu, xs, yy = np.zeros((H, W), F32), np.zeros((H, W), F32), [], y
        n0 = 0
        for j, (s, est, cu, co, salto) in enumerate(lineas):
            f = letra(est, int(cu * K))
            im = Image.new('L', (W * K, H * K), 0)
            d = ImageDraw.Draw(im)
            an = d.textlength(s, font=f) + aire * K * (len(s) - 1)
            px = x * K - {'l': 0, 'c': an / 2, 'r': an}[ancla]
            if aire:
                u = px
                for ch in s:
                    d.text((u, yy * K), ch, fill=255, anchor='ls', font=f)
                    u += d.textlength(ch, font=f) + aire * K
            else:
                d.text((px, yy * K), s, fill=255, anchor='ls', font=f)
            g = np.asarray(im)
            q = np.asarray(im.resize((W, H), Image.LANCZOS), F32) / 255
            # el hueso de la letra: lo más hondo de cada asta va primero, y las finuras, las últimas
            di = cv2.distanceTransform((g > 127).astype(np.uint8), cv2.DIST_L2, 5)
            loc = cv2.dilate(di, np.ones((int(cu * .16) * 2 + 1,) * 2, np.uint8))
            h = cv2.resize(di / np.maximum(loc, 1), (W, H), interpolation=cv2.INTER_AREA)
            z = blur(q, 3) > 1e-3
            xa = px / K
            u = np.clip((np.arange(W, dtype=F32) - xa) / max(an / K, 1), 0, 1)
            o = 0.62 * u * min(1.5, an / K / 700) + 0.30 * j
            if pasos:                                                           # cada palabra, en su golpe
                o = np.zeros(W, F32)
                for i, t in pasos:
                    if n0 <= i < n0 + len(s):
                        o[np.arange(W) >= xa + d.textlength(s[:i - n0], font=f) / K - 6] = t - a - .16
            orden = np.where(z, o[None] * ritmo, orden)
            if co is not None:
                if isinstance(co, list):                                       # una lista de colores: uno por tramo
                    for i, c in co:
                        r = z & (np.arange(W)[None] >= xa + d.textlength(s[:i], font=f) / K - 4)
                        col[r] = np.array(c, F32)
                else:
                    col[z] = np.array(co, F32)
            m, nu = np.maximum(m, q), np.where(z, h, nu)
            xs += [xa, xa + an / K]
            n0 += len(s)
            yy += salto
        self.caja = (min(xs), y - lineas[0][2], max(xs), yy)
        fi, co_ = np.nonzero(m > 0.02)
        if fi.min() < 40 or fi.max() > H - 24 or co_.min() < 60 or co_.max() > W - 60:
            print('¡texto fuera de margen!', lineas, self.caja)
        g = Ctx(W, H, 77 + seed)
        z = g.normal(0.9) / 0.35 + g.normal(3.0) / 0.10
        z = (z / z.std()).astype(F32)
        R = self.R = np.s_[max(0, fi.min() - 14):min(H, fi.max() + 14), max(0, co_.min() - 20):min(W, co_.max() + 20)]
        self.m, self.col, self.z, self.tau = m[R], col[R], z[R], orden[R]
        self.h = np.clip(nu[R] + .07 * np.clip(z[R], -2, 2), 0, 1)
        q = cv2.dilate(m, np.ones((9, 9), np.uint8))
        self.sombra = np.clip(0.55 * blur(q, 14) + 2.1 * blur(q, 62), 0, 1) ** 1.15 * velo if velo else None
        self.nace = (blur(q * orden, 40) + 1e-6 * orden) / (blur(q, 40) + 1e-6) if velo else None
        self.gasta = 0.95 + 0.05 * np.clip(self.z, -1.5, 1.0)

    def pon(self, a, t):
        if not (self.a - 0.1 < t < self.b + self.dsale):
            return a
        s, e = t - self.a, (t - self.b) / self.dsale
        if self.sombra is not None:
            v = self.sombra * smooth(-0.1, 0.6, s - self.nace) * float(smooth(1.0, 0.0, max(e, 0)))
            a = a * (1 - v)[..., None] + self.hondo * (v * 0.9)[..., None]
        else:
            a = a.copy()
        c = s - self.tau                                                          # tiempo desde que la pluma pasó por aquí
        crece = smooth(-.02, .34, c)
        corte = 1 - 1.12 * crece                                                  # del hueso hacia fuera
        if e > 0:
            corte = np.maximum(corte, 1.12 * float(smooth(0, 1, e)) - .06)          # y hacia el hueso otra vez, hasta que la fibra se la bebe
        m = self.m * smooth(corte - .10, corte + .10, self.h) * (c > -.02) * self.gasta
        if e > 0:
            m = m * float(smooth(1.02, .55, e))
        k = smooth(1.05, .30, c)[..., None]
        col = self.col * (1 - k) + self.tinta * k
        z = a[self.R]
        a[self.R] = z + (col - z) * m[..., None]
        return a


def todos():
    """todas las palabras de la pieza, ya compuestas. Cada una tiene que decir, letra por letra, lo que dice el guion"""
    out, quedan = [], list(TEXTOS)
    plano = lambda s: re.sub(r'[\s·]', '', s)

    def pon(x, y, *ls, **o):
        a, b, t = quedan.pop(0)
        c = [l if len(l) == 5 else (*l[:3], None, l[3]) for l in ls]
        assert plano(''.join(l[0] for l in c)) == plano(t), (t, c)
        sig = quedan[0][0] if quedan else 99
        out.append(Texto(a, b, x, y, c, seed=len(out), sale=min(.7, max(.3, sig - b + .06)), **o))      # y se ha ido antes de que llegue la siguiente
    E, N, A = 'e600', 'e500', 'e700'
    ano = lambda s, cu=92, salto=76: (s, A, cu, ORO, salto)
    # 1 · cinco luces
    pon(960, 962, ('Kangchenjunga', E, 118, 0), ancla='c', velo=.35)
    pon(960, 950, ('Los cinco tesoros de la gran nieve', N, 70, 0), ancla='c', velo=.35)
    s = 'oro · plata · gemas · grano · libros sagrados'
    k = [s.index(q) for q in ('oro', 'plata', 'gemas', 'grano', 'libros')]
    pon(960, 950, (s, N, 70, list(zip(k, (ORO, PLATA, TURQ, CEB, (226, 120, 98)))), 0), ancla='c', velo=.35, pasos=list(zip(k, (8.0, 8.8, 9.6, 10.4, 11.2))))
    # 2 · hechos de nieve
    pon(960, 112, ('Cuentan los lepchas que Itbu-moo hizo con esta nieve a la primera pareja.', N, 54, 0), ancla='c', velo=.40)
    # 3 · el testigo
    pon(960, 120, ('Cada año, en Sikkim, bailan para la montaña.', N, 62, 0), ancla='c', velo=.35)
    pon(960, 118, ('Dos pueblos, lepchas y bhutias, se juraron hermandad.', N, 58, 72), ('Ella fue el testigo.', N, 58, 0), ancla='c', velo=.35)
    # 4 · la tienda
    pon(110, 160, ano('1905.'), ('Una avalancha arrastra a Alexis Pache', N, 56, 68), ('y a tres porteadores.', N, 56, 0), velo=.35)
    pon(110, 160, ('Crowley se queda en su tienda.', N, 62, 0), velo=.35)
    # 5 · ella quiso seguir
    pon(110, 176, ano('1992.'), ('A unos 8300 metros,', N, 56, 68), ('Wanda Rutkiewicz', N, 56, 68), ('quiso seguir subiendo.', N, 56, 68), ('Nadie volvió a verla.', N, 56, 0), velo=.35)
    pon(960, 520, ('Se dijo que la montaña', N, 62, 76), ('no dejaba subir a las mujeres.', N, 62, 0), ancla='c', velo=.35)
    pon(110, 176, ano('1998.'), ('Ginette Harrison llega arriba.', N, 60, 0), velo=.35)
    # 6 · la palabra
    pon(110, 1010, ('Los libros guardan palabras.', N, 60, 0), velo=.45)
    pon(110, 916, ('1955. Charles Evans promete', N, 52, 60), ('al Chogyal de Sikkim', N, 52, 60), ('no pisar lo más alto.', N, 52, 0), velo=.60)
    # 7 · la fisura
    pon(110, 160, ('Cerca de la cima, una fisura', N, 56, 68), ('de unos seis metros.', N, 56, 68), ('Joe Brown la escala.', N, 56, 0), velo=.45)
    # 8 · la parada
    pon(1010, 150, ano('25 de mayo de 1955.', 72, 70), ('Joe Brown y George Band', N, 56, 68), ('se detienen a pocos pasos', N, 56, 68), ('de la cima.', N, 56, 0), velo=.40)
    pon(1010, 176, ('Guardaron la palabra.', E, 80, 0), velo=0)
    # 9 · donde ya no sigue
    pon(960, 118, ('Desde entonces, la mayoría sube hasta donde', N, 58, 72), ('la montaña ya no sigue, y se queda ahí.', N, 58, 0), ancla='c', velo=.35)
    c = ATRIBUCION.index('facilitado')
    out.append(Texto(82.4, 87.0, 960, 1012, [(ATRIBUCION[:c].strip(), 'h', 18, (24, 26, 48), 23), (ATRIBUCION[c:], 'h', 18, (24, 26, 48), 0)], ancla='c', velo=0, seed=99, tinta=(24, 26, 48)))
    assert not quedan, quedan
    return out


if __name__ == '__main__':
    import sys
    v = []
    for x in todos():
        f = np.zeros((H, W, 3), F32) + ((222, 210, 180) if x.col[0, 0, 0] < 60 else (52, 56, 84))
        q = x.pon(f, x.a + float(sys.argv[2])) if len(sys.argv) > 2 else x.pon(f, min(x.b - .1, x.a + 4))
        v.append(cv2.resize(q, (640, 360), interpolation=cv2.INTER_AREA))
    while len(v) % 4:
        v.append(v[0] * 0)
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(v[i:i + 4]) for i in range(0, len(v), 4)])[..., ::-1])
