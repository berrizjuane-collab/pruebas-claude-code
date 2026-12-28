"""cose26.py — la ropa de los diez: tres cuerpos, dos prendas, un ciclo de dos pasos. Se simula durante dos ciclos y se guarda el segundo.

    python cose26.py h|g|m _p|_a
"""
import sys

import bpy

import sastre as SA
from marcha26 import *

N24 = 24                                                   # instantes por ciclo: uno cada cuatro fotogramas


def ruta(q, pieza):
    return f'{CA}anda_{q}{pieza}.npz'


def patrones(q, c):
    # la chaqueta ciñe en el puño, en el cinturón del arnés y en el cuello; el pantalón, en la cintura y dentro de la bota
    cint = lambda V, s, es: np.where(es, .9 * ss(.455, .490, s), np.maximum(np.exp(-((V[:, 1] - .165) / .018) ** 2), .85 * ss(.618, .655, V[:, 1])))
    cp = lambda V, s, es: np.maximum(np.exp(-((V[:, 1] - .165) / .030) ** 2), .97 * ss(-.535, -.575, V[:, 1]))
    return {'_p': (SA.patron(c, 'pantalon', paso=0, holgura=1.55, cinta=cp), dict(infla=.7, suelto=.10, crece=.11, dobla=.16, calidad=5, toma=22, reposa=8)),
            '_a': (SA.patron(c, 'chaqueta', paso=0, bajo=-.105, holgura=1.35, cinta=cint), dict(infla=.7, suelto=.060, crece=.09, dobla=.16, masa=.26, calidad=5, toma=22, reposa=8))}


if __name__ == '__main__':
    q, pz = sys.argv[1:3]
    pa = hace(q)
    pt_, o = patrones(q, pa.fig.c)[pz]
    SA.cose(pa.fig, ruta(q, pz), pt_, [round(CICLO / N24 * i, 5) for i in range(2 * N24)], **o)
