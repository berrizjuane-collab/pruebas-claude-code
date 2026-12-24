"""letras.py — las palabras están pintadas con el mismo pincel: entran y salen cerda a cerda, de arriba abajo.

Las frases y sus segundos salen de guion.py; aquí solo se decide dónde van, a qué tamaño y en cuántas líneas.
Letras: Rozha One y Karla, las dos de la web (licencia OFL), tomadas de los paquetes de Fontsource.
"""
import io
import os
import tarfile
import urllib.request

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from base import F32, smooth
from guion import FIN, TEXTOS, g
from negro import huella

AQUI = os.path.dirname(os.path.abspath(__file__))
CA = os.path.join(AQUI, '..', 'cache')
W, H = 1920, 1080
ATRIBUCION = ('Relieve: Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, facilitado en el marco de COPERNICUS '
              'por la Unión Europea y la ESA; todos los derechos reservados · Color: datos modificados de Copernicus Sentinel 2022')
HUESO, ORO, GRIS = (238, 231, 216), (213, 170, 92), (178, 173, 164)
FUENTES = dict(r='rozha-one', k='karla')
VER = {'rozha-one': '5.2.5', 'karla': '5.2.6'}


def _ttf(k, sub, peso=400):
    nom = f'{FUENTES[k]}-{sub}-{peso}-normal'
    o = os.path.join(CA, nom + '.ttf')
    if not os.path.exists(o):
        from fontTools.ttLib import TTFont
        p = FUENTES[k]
        with urllib.request.urlopen(f'https://registry.npmjs.org/@fontsource/{p}/-/{p}-{VER[p]}.tgz', timeout=60) as h:
            t = tarfile.open(fileobj=io.BytesIO(h.read()))
        f = TTFont(io.BytesIO(t.extractfile(f'package/files/{nom}.woff2').read()))
        f.flavor = None
        f.save(o)
    return o


_F, _C = {}, {}


def letra(k, peso, cu):
    """[(fuente, letras que tiene)]: latin y, para la ā, latin-ext"""
    if (k, peso, cu) not in _F:
        from fontTools.ttLib import TTFont
        q = []
        for sub in ('latin', 'latin-ext'):
            r = _ttf(k, sub, peso)
            if r not in _C:
                _C[r] = set(TTFont(r).getBestCmap())
            q.append((ImageFont.truetype(r, cu), _C[r]))
        _F[k, peso, cu] = q
    return _F[k, peso, cu]


def _trozos(s, k, peso, cu):
    out = []
    for ch in s:
        f = next((f for f, c in letra(k, peso, cu) if ord(ch) in c), None)
        if f is None:
            raise ValueError(f'a la letra le falta {ch!r}')
        if out and out[-1][0] is f:
            out[-1][1] += ch
        else:
            out.append([f, ch])
    return out


def ancho(s, k, peso, cu, tr=0):
    return sum(f.getlength(x) for f, x in _trozos(s, k, peso, cu)) + tr * len(s)


def escribe(d, x, y, s, k, peso, cu, tr=0):
    for f, x_ in _trozos(s, k, peso, cu):
        if tr:
            for ch in x_:
                d.text((x, y), ch, fill=255, font=f, anchor='ls')
                x += f.getlength(ch) + tr
        else:
            d.text((x, y), x_, fill=255, font=f, anchor='ls')
            x += f.getlength(x_)


class Texto:
    """lineas: [(cadena, letra, peso, cuerpo, color, espaciado)], x, y de la primera línea de base, salto entre líneas"""

    def __init__(self, a, b, x, y, lineas, salto, ancla='l', entra=.55, sale=.42, deriva=(0, 0), cama=0.0):
        self.a, self.b, self.te, self.ts, self.deriva, self.cama = a, b, entra, sale, deriva, cama
        K = 3
        al, col = np.zeros((H, W), F32), np.zeros((H, W, 3), F32)
        yy, self.cajas = y, []
        for j, (s, k, pe, cu, co, tr) in enumerate(lineas):
            im = Image.new('L', (W * K, H * K), 0)
            an = ancho(s, k, pe, cu * K, tr * K)
            px = x * K - {'l': 0, 'c': an / 2, 'r': an}[ancla]
            escribe(ImageDraw.Draw(im), px, yy * K, s, k, pe, cu * K, tr * K)
            q = np.asarray(im.resize((W, H), Image.LANCZOS), F32) / 255
            al = np.maximum(al, q)
            col[q > 0] = co
            self.cajas.append((px / K, yy - cu * .8, (px + an) / K, yy + cu * .28))
            yy += salto[j] if j < len(salto) else 0
        self.al, self.col = al, col
        x0, x1 = min(c[0] for c in self.cajas), max(c[2] for c in self.cajas)
        y0, y1 = min(c[1] for c in self.cajas), max(c[3] for c in self.cajas)
        self.caja = (x0, y0, x1, y1)
        if x0 < 60 or x1 > W - 60 or y0 < 20 or y1 > H - 8:
            raise ValueError(f'se sale del cuadro: {lineas} {self.caja}')
        # las cerdas: la huella del trazo, a la altura de las letras
        T = huella()
        yi, xi = np.arange(H) // 2 + 700, np.arange(W) + 900
        self.cer = np.clip((np.asarray(T[yi][:, xi, 0], F32) - 128) / 32, -2.6, 2.6)
        self.alt = np.clip((np.asarray(T[yi][:, xi, 1], F32) - 128) / 32, -2, 2)
        self.v = ((np.arange(H, dtype=F32) - y0) / max(y1 - y0, 1))[:, None]

    def fuerza(self, t):
        return float(smooth(self.a, self.a + self.te, t) * smooth(self.b, self.b - self.ts, t))

    def pon(self, im, t):
        if t <= self.a or t >= self.b:
            return im
        # entra de arriba abajo; al salir, el pincel se lleva primero lo de arriba. A cada cerda le llega su momento
        e = (t - self.a) / self.te * 2.1 - 0.5 - .55 * self.v + .16 * self.cer
        s = (self.b - t) / self.ts * 2.1 - 0.5 - .55 * (1 - self.v) + .16 * self.cer
        q = smooth(0, .34, np.minimum(e, s))
        a = self.al * q * (1 - .10 * smooth(.9, 2.2, -self.cer))
        dx, dy = self.deriva[0] * (t - self.a), self.deriva[1] * (t - self.a)
        c = self.col * (1 + .045 * self.alt)[..., None]
        if dx or dy:
            M = np.array([[1, 0, dx], [0, 1, dy]], F32)
            a = cv2.warpAffine(a.astype(F32), M, (W, H), flags=cv2.INTER_LINEAR)
            c = cv2.warpAffine(c.astype(F32), M, (W, H), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
        return im + (c - im) * a[..., None]


_T = None
R, KA = 'r', 'k'


def frase(i, x, y, lineas, cu=58, ancla='l', salto=1.24, **k):
    a, b, s, est, _ = TEXTOS[i]
    q = s if est != 'rendija' else s.split(' · ')[1]
    if ' '.join(lineas) != q:
        raise ValueError(f'no es lo que dice el guion: {lineas} / {q}')
    L = [(l, R, 400, cu, HUESO, 0) for l in lineas]
    sa = [cu * salto] * (len(L) - 1)
    if est == 'rendija':
        L.insert(0, (s.split(' · ')[0], R, 400, 104, ORO, 0))
        sa.insert(0, 76)
    return Texto(a, b, x, y, L, sa, ancla, **k)


def fecha(i, x, y, cu=46, ancla='l', **k):
    a, b, s, _, _ = TEXTOS[i]
    return Texto(a, b, x, y, [(s, R, 400, cu, ORO, 0)], [], ancla, **k)


def todos():
    global _T
    if _T is None:
        t0 = TEXTOS[0]
        n, m = t0[2].split(' · ')
        u = TEXTOS[-1]
        _T = [
            Texto(t0[0], t0[1], 960, 930, [(n, R, 400, 150, HUESO, 2), (m, KA, 700, 44, ORO, 5)], [70], 'c', entra=.8),
            frase(1, 130, 500, ['Mahā Kāla:', 'el gran negro.'], 74),
            frase(2, 130, 480, ['Kāla es negro.', 'Y también es', 'el tiempo.'], 74),
            frase(3, 960, 985, ['El Barun, un valle oculto:'], 60, 'c'),
            frase(4, 960, 985, ['refugio para tiempos difíciles.'], 60, 'c'),
            fecha(5, 1330, 300, 120),
            frase(6, 1330, 330, ['Las tormentas', 'los paran', 'a 7 100 m.'], 62),
            fecha(7, 130, 470, 58),
            frase(8, 130, 560, ['Terray', 'y Couzy.'], 74),
            fecha(9, 120, 470, 58),
            frase(10, 120, 440, ['Franco,', 'Magnone', 'y Gyalzen', 'Norbu.'], 68),
            fecha(11, 960, 1008, 58, 'c'),
            frase(12, 960, 1012, ['Otros cuatro.'], 64, 'c'),
            frase(13, 960, 1010, ['Todos subieron.'], 72, 'c'),
            frase(14, 960, 1010, ['Todos volvieron.'], 72, 'c'),
            frase(15, 130, 500, ['A Mulgrew le cuesta', 'las dos piernas.'], 50),
            frase(16, 1240, 560, ['Kukuczka, solo', 'y sin oxígeno.'], 50),
            frase(17, 130, 520, ['Kitty Calhoun,', 'la primera mujer.'], 50),
            frase(18, 1230, 440, ['Cara oeste.', 'Khabibullin y Bugachevsky', 'no vuelven.'], 46),
            frase(19, 130, 560, ['Moro y Urubko,', 'el primer invierno.'], 50),
            frase(20, 130, 510, ['«Los conquistadores', 'de lo inútil»'], 72),
            frase(21, 960, 985, ['Terray lo llamó inútil. Y le dedicó la vida.'], 54, 'c'),
            Texto(u[0], u[1] + 9, 130, 940, [(u[2], R, 400, 150, HUESO, 2)], [], 'l', entra=.9),
            Texto(g(12, 1.6), FIN + 9, 130, 1012, [(ATRIBUCION[:ATRIBUCION.index(', facilitado') + 1], KA, 400, 17, GRIS, .2), (ATRIBUCION[ATRIBUCION.index('facilitado'):], KA, 400, 17, GRIS, .2)], [24], 'l', entra=.9),
        ]
    return _T


if __name__ == '__main__':
    import sys
    v = []
    for x in todos():
        im = np.zeros((H, W, 3), F32) + (17, 17, 26)
        im = x.pon(im, min(x.b, FIN) - .5)
        v.append(cv2.resize(im, (640, 360), interpolation=cv2.INTER_AREA))
        print([round(c) for c in x.caja])
    v.append(cv2.resize(todos()[1].pon(np.zeros((H, W, 3), F32) + (17, 17, 26), todos()[1].a + .28), (640, 360), interpolation=cv2.INTER_AREA))
    while len(v) % 5:
        v.append(v[0] * 0)
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(v[i:i + 5]) for i in range(0, len(v), 5)])[..., ::-1].clip(0, 255).astype(np.uint8))
