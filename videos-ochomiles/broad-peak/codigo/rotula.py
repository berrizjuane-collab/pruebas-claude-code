"""rotula.py — dónde va cada letra. Los tiempos y las palabras están en guion.py; aquí, el sitio, el color y cómo se ensancha."""
import cv2
import numpy as np

import guion as GU
import letras as LE
import motor as MO
from base import F32, smooth
from letras import ARREBOL, GRAVA, HIELO, HONDO, NIEVE, SERAC
from motor import H, W

A0 = float(GU.ancho(2.05))
CRECE = lambda t: float(np.clip((GU.ancho(t) - A0) / (1 - A0), 0, 1))          # el título gira con la montaña: se ensancha lo que se ensancha ella

# en el mismo orden que guion.TEXTOS
SITIOS = [
    dict(x=960, y=908, ancla='c', anchura=CRECE),
    dict(x=960, y=978, ancla='c', color=HIELO),
    dict(x=150, y=812, color=HIELO),
    dict(x=150, y=884),
    dict(x=130, y=250, color=HIELO),
    dict(x=130, y=324),
    dict(x=130, y=190),
    dict(x=130, y=190),
    dict(x=110, y=318),
    dict(x=110, y=520, color=HIELO),
    dict(x=1130, y=318, color=HONDO, sombra=0),
    dict(x=640, y=430, ancla='c', color=HONDO, sombra=0),                        # donde estaba él
    dict(x=110, y=250, color=HONDO, sombra=0),
    dict(x=110, y=324, color=HONDO, sombra=0),
    dict(x=110, y=178, sombra=.8),                                              # en el azul, por encima de la sierra
    dict(x=110, y=300, color=HONDO, sombra=0),
    dict(x=110, y=374, color=HONDO, sombra=0),
    dict(x=106, y=572, color=HONDO, sombra=0, cuerpo=88),
    dict(x=110, y=150),
    dict(x=1010, y=330, color=HIELO),
    dict(x=1010, y=404),
    dict(x=1810, y=150, ancla='r'),
    dict(x=1810, y=246, ancla='r', cuerpo=66),
    dict(x=800, y=640, sombra=.75),
    dict(x=760, y=170),
    dict(x=760, y=140, color=NIEVE),
    dict(x=760, y=212),
    dict(x=760, y=170),
    dict(x=110, y=140, color=NIEVE, sombra=.7),                                  # 2026: en el azul del valle, hasta que la nieve se lo lleva
    dict(x=110, y=212, sombra=.7),
    dict(x=110, y=282, sombra=.7),
    dict(x=960, y=596, ancla='c', sombra=.35),
]
assert len(SITIOS) == len(GU.TEXTOS), (len(SITIOS), len(GU.TEXTOS))
LETRAS = [LE.Texto(e, a, b, x, **s) for (e, a, b, x), s in zip(GU.TEXTOS, SITIOS)]


PESA = [q for q in LETRAS if q.t[0].startswith('¿Cuánto pesan')][0]


def pon(f, t, e=None):
    """todas las letras que toque en el instante t, sobre el fotograma ya acabado"""
    if e is not None and e.nombre == 'anos':                                    # la pregunta va escrita en una capa de hielo: cada invierno la hunde un poco más
        techo, th, en, S = e.capas(t)
        PESA.y = float(techo[2] + .5 * th[2] + .34 * PESA.cu)
    for q in LETRAS:
        if q.a > GU.c(23) and q.b < GU.c(23) + GU.CALDERON:                         # 2026: cuando llega la nieve, la letra ya es del color de la nieve
            q.so = .7 * float(smooth(88.52, 88.12, t))
        q.pon(f, t, MO.grano())
    return f


def margen(f, t, anos):
    """1989, 1990… cada invierno, escrito en su capa"""
    g = MO.grano()
    sale = float(smooth(GU.c(20) + .05, GU.c(20) - .25, t))
    for s, y, fu, en in anos.rotulos(t):
        cu = 23
        al, an, m = LE._linea(s, 'A', cu, 600, 100, .05)
        x, y0 = 1812 - an - m, y + .36 * cu - 1.22 * cu
        X, Y = int(np.floor(x)), int(np.floor(y0))
        h_, w_ = al.shape[0] // LE.K + 2, al.shape[1] // LE.K + 2
        M = np.array([[LE.K, 0, (X - x) * LE.K + 1], [0, LE.K, (Y - y0) * LE.K + 1]], np.float64)
        r = cv2.warpAffine(cv2.blur(al, (LE.K, LE.K)), M, (w_, h_), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
        a, b = max(Y, 0), min(Y + h_, H)
        if b <= a:
            continue
        k = float(smooth(1.9, 2.7, en))                                        # arriba, tinta oscura sobre la nieve nueva; abajo, clara sobre el hielo hondo
        c = np.array(HONDO, F32) * (1 - k) + np.array(HIELO, F32) * k
        v = r[a - Y:b - Y] * float(smooth(.5, 1, fu)) * sale * (1 - .25 * smooth(.62, .95, g[a:b, X:X + w_])) * .82
        z = f[a:b, X:X + w_]
        z += (c - z) * v[..., None]
    return f
