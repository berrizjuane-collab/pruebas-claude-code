"""montes.py — los demás cuadros de la mitad de arriba, todos sobre relieve de verdad: la cara suroeste, la vertiente norte de noche, el horizonte desde la cumbre
y la cresta por donde pasan los diez.

    python3 montes.py cara|cara_n|norte|cresta      pinta uno y lo guarda en cache/
"""
import os
import sys

import cv2
import numpy as np

import fondos as FO
import lago as LA
import motor as MO
import vista as V
from base import F32, Ctx, blur, lum, mix, smooth

c_ = lambda *a: np.array(a, F32)
OR = 540
LUZ = dict(
    cara=V.dia((128, 30), (255, 236, 208), (92, 120, 188), (20, 54, 138), (150, 180, 220), (150, 174, 214), 60),
    norte=V.dia((300, 30), (92, 116, 180), (17, 29, 76), (11, 22, 64), (30, 56, 124), (20, 38, 94), 60, nieve=.05),
    cumbre=V.dia((205, 22), (255, 226, 190), (96, 122, 190), (16, 42, 118), (142, 176, 222), (150, 176, 216), 90, nieve=.1),
)


def sitio(n):
    """boceto de una vista real → T, regiones, rumbo del pincel"""
    def f():
        s = V.Sitio(**V.SITIOS[n])
        T, reg, ru = V.pinta_objetivo(s, LUZ[n])
        return dict(T=T, reg=reg, ru=ru, cresta=s.cresta(), Z=s.Z, D=s.D)
    return LA._guarda(f'vis_{n}', f)


# ---------------------------------------------------------------- la cresta de los diez
CX = (0, 300, 600, 800, 950, 1100, 1240, 1360, 1460, 1540, 1590, 1640, 1700, 1780, 1860, 1920)
CY = (529, 527, 522, 515, 503, 472, 430, 392, 361, 343, 339, 346, 368, 408, 446, 470)


def cresta(x):
    """la altura (fila) del filo de nieve en cada columna"""
    from scipy.interpolate import PchipInterpolator
    x = np.asarray(x, float)
    return PchipInterpolator(CX, CY)(np.clip(x, 0, 1920)) + 1.6 * np.sin(x / 61) + 1.1 * np.sin(x / 23 + 1)


def nieve_cresta(seed=6):
    """la nieve de debajo del filo: barrida por el viento, con el sol rasante de la derecha"""
    g = Ctx(1920, 540, seed)
    y, x = np.mgrid[0:540, 0:1920].astype(F32)
    d = y - cresta(np.arange(1920))[None].astype(F32)
    lar = 6.28 * (g.fbm(3.0, 4) - .5)
    fina = np.sin(d / 4.2 + 1.6 * lar + x / 210) * smooth(6, 26, d) * smooth(.35, .75, g.fbm(5, 3))         # rayas del viento, sueltas y finas
    lomo = blur(g.fbm(2.2, 4) - .5, 14, 5)
    lomo = lomo / lomo.std()
    luz = .66 + .085 * fina + .115 * lomo - .00075 * d
    der = smooth(1575, 1690, x + .55 * d) * smooth(0, 40, d)                           # al otro lado de la cima, sombra
    luz = np.clip(luz * (1 - .42 * der), 0, 1)
    T = mix(c_(92, 118, 186), c_(255, 238, 214), luz[..., None])
    filo = np.exp(-np.maximum(d, 0) / 5.0) * (d >= 0)
    T = mix(T, c_(255, 246, 228), (.75 * filo)[..., None])
    return np.clip(T, 0, 255).astype(F32), d


def cumbre():
    """el cielo de arriba del todo, el horizonte verdadero hacia el este y la cresta delante → T, regiones, rumbo"""
    q = sitio('cumbre')
    T, reg, ru = q['T'].copy(), q['reg'].copy(), q['ru'].copy()
    N, d = nieve_cresta()
    m = d >= 0
    T[m] = N[m]
    reg[m] = 2
    ru[m] = (np.arctan(np.gradient(cresta(np.arange(1920.0))))[None] * np.ones((540, 1), F32) * .8 + .10)[m]
    return T, reg, ru, d


# ---------------------------------------------------------------- pintarlos
def pinta(n):
    f = f'{MO.CACHE}v_{n}.npz'
    if os.path.exists(f):
        return FO.trazos(n)
    if n == 'cara':
        q = sitio('cara')
        fi = (np.arange(540)[:, None] > q['cresta'][None] - 2)
        R, C = FO.pinta(q['T'], q['reg'], q['ru'], seed=12, foco=fi, punta=((2.4, 32, 10),))
    elif n == 'norte':
        q = sitio('norte')
        R, C = FO.pinta(q['T'], q['reg'], q['ru'], seed=14, foco=(np.arange(540)[:, None] > q['cresta'][None] - 2), punta=((2.6, 34, 9),))
    elif n == 'cresta':
        T, reg, ru, d = cumbre()
        R, C = FO.pinta(T, reg, ru, seed=16, foco=(np.abs(d) < 7) | (reg == 4) | ((reg == 2) & (d < 0)), punta=((2.4, 30, 9),))
    FO.guarda(n, R, C)
    return R


if __name__ == '__main__':
    for n in sys.argv[1:]:
        pinta(n)
        C = FO.cuadro(n)
        cv2.imwrite(f'{MO.SALIDA}m_{n}.jpg', cv2.resize(C, (1920, C.shape[0] // 2), interpolation=cv2.INTER_AREA)[..., ::-1], [1, 92])
