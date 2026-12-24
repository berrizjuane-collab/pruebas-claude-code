"""cumbre.py — la cumbre que el radar no ve.

El Copernicus DEM y el SRTM tienen un agujero justo en la pirámide del Manaslu, tapado con una cúpula lisa. Aquí se
rehace con tres fuentes:
  · ASTER GDEM v3 (NASA/METI), perfiles cada 250 m, dentro del agujero;
  · la sombra de las dos puntas sobre la meseta en imágenes Sentinel-2 de nueve fechas: con el ángulo del sol se
    triangula el Pináculo Este (sale a 7958 m; la web da 7992) y se ve por dónde van las aristas;
  · las dos alturas de la web: 8163 la cumbre, 7992 el Pináculo Este.
"""
import os

import numpy as np
from scipy.interpolate import LinearNDInterpolator, RBFInterpolator
from scipy.ndimage import gaussian_filter

AQUI = os.path.dirname(os.path.abspath(__file__))
CUMBRE = (261240.0, 3160640.0, 8163.0)
PINACULO = (261546.0, 3161123.0, 7992.0)
# aristas (x, y, z): se leen en la imagen, donde cambia la luz de una ladera a otra
ARISTAS = [
    [(259650, 3161050, 7470), (260000, 3161000, 7590), (260300, 3160950, 7705), (260500, 3160860, 7800), (260730, 3160800, 7905), (260950, 3160750, 8010), (261110, 3160700, 8095), CUMBRE],
    [CUMBRE, (261300, 3160750, 8060), (261375, 3160880, 7925), (261450, 3161000, 7850), (261510, 3161075, 7900), PINACULO],
    [PINACULO, (261605, 3161118, 7880), (261720, 3161100, 7735), (261860, 3161105, 7560), (262000, 3161130, 7400), (262300, 3161150, 7120), (262700, 3161150, 6750)],
    [PINACULO, (261500, 3161190, 7850), (261420, 3161290, 7740), (261290, 3161390, 7650), (261088, 3161490, 7600)],
    [CUMBRE, (261290, 3160540, 8020), (261340, 3160380, 7800), (261390, 3160150, 7520), (261450, 3159850, 7180)],
]


def _aster():
    f = os.path.join(AQUI, 'datos', 'coreA.txt')
    P = []
    for l in open(f):
        q = l.split()
        if len(q) > 9:
            P += [(lo, float(q[0]), float(v)) for lo, v in zip(np.linspace(84.50, 84.68, len(q) - 1), q[1:]) if v not in ('null', 'None')]
    return np.array(P)


def _segmentos():
    s = []
    for a in ARISTAS:
        for p, q in zip(a[:-1], a[1:]):
            s.append((*p, *q))
    return np.array(s, float)


def corrige(z, x, y, utm):
    """z: malla regular; x, y: vectores de coordenadas (y decreciente). Devuelve la malla con su cumbre."""
    paso = abs(x[1] - x[0])
    i0, i1 = np.searchsorted(-y, [-3162300, -3158700])
    j0, j1 = np.searchsorted(x, [259700, 263500])
    v = z[i0:i1, j0:j1].astype(float)
    X, Y = np.meshgrid(x[j0:j1], y[i0:i1])
    A = _aster()
    ax, ay = np.array([utm(*q[:2]) for q in A]).T
    k = (ax > 259300) & (ax < 263900) & (ay > 3158300) & (ay < 3162700)
    P = np.c_[ax[k], ay[k]]
    # fuera del agujero manda Copernicus; dentro, ASTER, con una transición ancha
    base = RBFInterpolator(P / 1000, A[k, 2], neighbors=40, smoothing=1e-4, kernel='thin_plate_spline')(np.c_[X.ravel(), Y.ravel()] / 1000).reshape(X.shape)
    base = gaussian_filter(base, 60 / paso)
    r = np.hypot((X - 261300) / 1250, (Y - 3160450) / 1080)
    w = np.clip((1.12 - r) / 0.34, 0, 1)
    w = w * w * (3 - 2 * w)
    # tejado: cada arista cae hacia los lados; al norte y al oeste con suavidad (la rampa), al sur y al este a pico
    T = np.full(X.shape, -1e9)
    D = np.full(X.shape, 1e9)
    for a, b, c, d, e, f in _segmentos():
        ux, uy = d - a, e - b
        L2 = ux * ux + uy * uy
        t = np.clip(((X - a) * ux + (Y - b) * uy) / L2, 0, 1)
        dx, dy = X - (a + t * ux), Y - (b + t * uy)
        dist = np.hypot(dx, dy)
        n = dist + 1e-6
        rampa = np.clip((-0.55 * dx + 0.83 * dy) / n, 0, 1)          # 1 hacia el NNO, donde está la rampa de nieve
        este = np.clip(dx / n, 0, 1)
        pend = 1.45 + 0.35 * este - 0.62 * rampa
        h = c + t * (f - c) - pend * dist - 0.00035 * dist ** 2
        T = np.maximum(T, h)
        D = np.minimum(D, dist)
    g = np.exp(-(D / 330.0) ** 2)                                    # lejos de las aristas vuelve a mandar la base
    n = base * (1 - g) + np.maximum(T, base - 240) * g
    # ninguna loma del relleno puede tapar una arista
    n = np.minimum(n, T + 0.55 * D + 1.0 * np.clip(D - 260, 0, None) + 3)
    o = z.copy()
    o[i0:i1, j0:j1] = v * (1 - w) + n * w
    return o
