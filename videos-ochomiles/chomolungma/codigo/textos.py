"""textos.py — los textos: aparecen como los dejaría un pincel seco, de izquierda a derecha y por el grano, sin fundidos.

    python3 textos.py FONDO.png t SALIDA.png       un fotograma de fondo (1920 × 1080) con los textos del segundo t
"""
import functools
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from base import F32, smooth
from guion import T as TIEMPO

AQUI = os.path.dirname(os.path.abspath(__file__))
AN, AL = 1920, 1080
KHATA, TINTA, ORO = (242, 237, 226), (30, 24, 26), (247, 216, 138)
FU = os.path.join(AQUI, 'fuentes')
E0 = {k: v[0] for k, v in TIEMPO.items()}

from sitios import SITIOS  # noqa: E402


@functools.lru_cache(None)
def fuente(n, c):
    return ImageFont.truetype(os.path.join(FU, n + '.ttf'), c, layout_engine=ImageFont.Layout.RAQM)


@functools.lru_cache(None)
def granos():
    """el grano del papel y las vetas del pincel: fijos en la pantalla, para que las letras no tiemblen"""
    r = np.random.default_rng(29)
    g = cv2.resize(r.random((AL // 2, AN // 2)).astype(F32), (AN, AL), interpolation=cv2.INTER_LINEAR)
    v = cv2.GaussianBlur(r.random((AL, AN)).astype(F32), (0, 0), sigmaX=26, sigmaY=.9)
    n = lambda x: np.clip((x - x.mean()) / x.std() / 5 + .5, 0, 1)
    b = cv2.resize(r.random((AL // 40, AN // 40)).astype(F32), (AN, AL), interpolation=cv2.INTER_CUBIC)
    return n(g), n(v), n(b)


def celda(c, f):
    return max(f.getlength(d) for d in '0123456789') if c.isdigit() else f.getlength(c)


def ancho(txt, f, esp):
    if esp < 0:                                                                 # cifras que cambian: cada una en su casilla
        return sum(celda(c, f) for c in txt)
    return f.getlength(txt) if not esp else sum(f.getlength(c) for c in txt) + esp * (len(txt) - 1)


@functools.lru_cache(64)
def mascara(renglones, x, y, ancla):
    """cobertura de las letras (con sobremuestreo de 3) y caja que ocupan"""
    k = 3
    im = Image.new('L', (AN * k, AL * k))
    d = ImageDraw.Draw(im)
    yy, caja = y, [1e9, 1e9, 0, 0]
    for i, (txt, fn, cu, esp, salto) in enumerate(renglones):
        f = fuente(fn, cu * k)
        w = ancho(txt, f, esp * k)
        yy = yy + (salto if i else 0)
        x0 = x * k - {'i': 0, 'c': w / 2, 'd': w}[ancla]
        if esp < 0:
            xx = x0
            for c in txt:
                w_ = celda(c, f)
                d.text((xx + w_ / 2, yy * k), c, font=f, fill=255, anchor='ms')
                xx += w_
        elif esp:
            xx = x0
            for c in txt:
                d.text((xx, yy * k), c, font=f, fill=255, anchor='ls')
                xx += f.getlength(c) + esp * k
        else:
            d.text((x0, yy * k), txt, font=f, fill=255, anchor='ls')
        a, b, c_, e = f.getbbox(txt, anchor='ls')
        caja = [min(caja[0], x0 / k), min(caja[1], yy + b / k), max(caja[2], (x0 + w) / k), max(caja[3], yy + e / k)]
    return cv2.resize(np.asarray(im), (AN, AL), interpolation=cv2.INTER_AREA).astype(F32) / 255, caja


def _u(a, b, t, p):
    u = np.clip((t - a) / (b - a), 0, 1)
    return 1 - (1 - u) ** p


def pinta(im, t, sitios=SITIOS):
    """im: 1920 × 1080 × 3 en coma flotante; devuelve la imagen con lo que haya escrito en el segundo t"""
    for s in sitios:
        if not s['en'] <= t < s['sale']:
            continue
        ren = s['renglones']
        if 'cifra' in s:                                                        # una cifra que sube con la montaña: el ancho no baila
            c0, c1, f0 = s['cifra']
            u = np.clip((t - c0) / (c1 - c0), 0, 1)
            u = .55 * u ** 2.1 + .45 * u
            v = f0 * float(smooth(0, 1, np.array(u)) * .35 + .65 * u)
            e, d = divmod(int(round(v * 100)), 100)
            txt = (f'{e // 1000}\u2009{e % 1000:03d}' if e >= 1000 else str(e)) + f',{d:02d} m'
            f_ = fuente(ren[0][1], ren[0][2])
            dx = s['x'] + ancho(ren[0][0], f_, -1) / 2                              # crece hacia la izquierda, como en un altímetro
            ren = ((txt, *ren[0][1:3], -1, 0),)
            A, (x0, y0, x1, y1) = mascara(ren, dx, s['y'], 'd')
            x0 = dx - ancho(s['renglones'][0][0], f_, -1)
        else:
            A, (x0, y0, x1, y1) = mascara(ren, s['x'], s['y'], s['ancla'])
        X0, X1, Y0, Y1 = int(max(0, x0 - 30)), int(min(AN, x1 + 30)), int(max(0, y0 - 24)), int(min(AL, y1 + 24))
        g, ve, ba = (q[Y0:Y1, X0:X1] for q in granos())
        a = A[Y0:Y1, X0:X1]
        xx = (np.arange(X0, X1, dtype=F32)[None] - x0) / max(x1 - x0, 1)
        de, ds = s.get('de', .85), s.get('ds', .5)
        campo = xx * .62 + .20 * ve + .12 * g + .06 * ba
        pe, ps = _u(s['en'], s['en'] + de, t, 1.7), 1 - _u(s['sale'] - ds, s['sale'], t, 1.0)
        m = smooth(0, .055, pe * 1.12 - campo)
        if ps < 1:                                                              # al irse se seca: primero el borde del trazo, luego la veta
            m = m * smooth(0, .07, (1 - campo) * 0 + ps * 1.14 - (.10 + .55 * (1 - xx) * .45 + .38 * ve + .25 * g))
        m = m * (1 - .20 * smooth(.62, .86, g * .5 + ve * .5))                     # ni acabado del todo es plano: el grano asoma
        if s.get('calma'):                                                      # el cuadro se aparta un poco: la zona baja de contraste, sin placa ni borde visible
            k = s['calma'] * min(pe * 1.6, 1) * ps
            cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + 150, (y1 - y0) / 2 + 95
            bx0, bx1, by0, by1 = int(max(0, cx - rx)), int(min(AN, cx + rx)), int(max(0, cy - ry)), int(min(AL, cy + ry))
            py, px = np.mgrid[by0:by1, bx0:bx1].astype(F32)
            q = np.clip(1 - ((px - cx) / rx) ** 4, 0, 1) * np.clip(1 - ((py - cy) / ry) ** 2, 0, 1) ** 1.5
            im[by0:by1, bx0:bx1] *= 1 + (np.array(s.get('hacia', .42), F32) - 1) * (k * q)[..., None]
        z = im[Y0:Y1, X0:X1]
        im[Y0:Y1, X0:X1] = z + (np.array(s['color'], F32) - z) * (a * m)[..., None]
    return im


if __name__ == '__main__':
    f = np.asarray(Image.open(sys.argv[1]).convert('RGB').resize((AN, AL), Image.LANCZOS)).astype(F32).copy()
    Image.fromarray(np.clip(pinta(f, float(sys.argv[2])), 0, 255).astype(np.uint8)).save(sys.argv[3], quality=93)
