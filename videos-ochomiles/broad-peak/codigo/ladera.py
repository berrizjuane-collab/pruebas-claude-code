"""ladera.py — la ladera del 30 de julio de 2026: la costilla oeste, entre el campo 2 y el campo 3, a unos 6 600 m.

El relieve es el de siempre (Copernicus DEM GLO-30); lo que mide menos de treinta metros (ondas, sastrugi, la huella) es inventado sobre esa forma.
Ejes de las personas: x = este, y = arriba, z = sur. El origen está en el centro de la fila.
"""
import os

import cv2
import numpy as np
from scipy.interpolate import RectBivariateSpline

import relieve as R
import superficie as S
from base import F32

SITIO = (76.5483, 35.8111)                                 # aproximado: entre los dos campos, a la cota que dan las fuentes
SUBE = 81.0                                                # hacia dónde sube la fila (acimut)
RUMBO = 180.0 - SUBE                                       # lo mismo, en los ejes de las personas (0 = sur, 90 = este)
SOL = (100.0, 47.0)                                        # 30 de julio, hacia las nueve de la mañana
L_ = 760.0                                                 # medio lado del trozo de ladera, en metros
PASO = 6.0
_K = {}
d_ = np.array([np.sin(np.radians(RUMBO)), 0, np.cos(np.radians(RUMBO))])         # cuesta arriba, en planta
l_ = np.array([d_[2], 0, -d_[0]])                          # a la izquierda de quien sube


def _base():
    if 'b' not in _K:
        x0, y0 = R.utm(*SITIO)
        n = 2 * int(L_ / PASO) + 1
        q = (np.arange(n) - (n - 1) / 2) * PASO
        g = R.malla()
        X, Y = np.meshgrid(x0 + q, y0 + q)                # Y crece hacia el norte
        z = cv2.remap(g, ((X - R.X0) / R.PASO - .5).astype(F32), ((R.Y1 - Y) / R.PASO - .5).astype(F32), cv2.INTER_CUBIC)
        z = cv2.GaussianBlur(z, (0, 0), 5.0)
        _K['O'] = np.array((x0, y0, float(z[n // 2, n // 2])))
        _K['b'] = RectBivariateSpline(q, q, z - _K['O'][2], kx=3, ky=3)       # filas = norte, columnas = este
    return _K['b']


def origen():
    """el centro de la fila, en metros UTM y altura"""
    _base()
    return _K['O']


def utm(P):
    """de los ejes de las personas al mundo"""
    P = np.asarray(P, float)
    o = origen()
    return np.stack([o[0] + P[..., 0], o[1] - P[..., 2], o[2] + P[..., 1]], -1)


ONDAS = [(26.0, .36, 12, 1.10), (9.5, .105, 14, .80), (3.9, .036, 16, .50), (1.55, .014, 18, .42)]        # longitud, amplitud (m), cuántas, cuánto se abren
MENUDA = [(.62, .0065, 16, .55), (.23, .0020, 16, .70)]    # la que solo se ve de cerca: cuenta para la luz, no para la forma


def _ondas(cual='o'):
    if cual not in _K:
        r = np.random.default_rng(3007 if cual == 'o' else 3008)
        o = []
        for la, am, n, ab in (ONDAS if cual == 'o' else MENUDA):
            a = np.radians(RUMBO) + r.normal(0, ab, n) + (r.random(n) < .5) * np.pi        # el viento peina la nieve a lo ancho de la ladera
            k = 2 * np.pi / (la * np.exp(r.normal(0, .28, n)))
            o.append(np.stack([k * np.sin(a), k * np.cos(a), r.random(n) * 2 * np.pi, np.full(n, am * np.sqrt(2 / n))], 1))
        _K[cual] = np.concatenate(o)
    return _K[cual]


def senda(x, z):
    """distancia a la huella: a lo largo (s, cuesta arriba) y de lado (v, a la izquierda de quien sube)"""
    return x * d_[0] + z * d_[2], x * l_[0] + z * l_[2]


def rampa():
    """la huella es una recta que sube: la pendiente media del relieve en sesenta metros"""
    if 'm' not in _K:
        q = np.linspace(-30, 30, 61)
        _K['m'], _K['h0'] = np.polyfit(q, _base().ev(-q * d_[2], q * d_[0]), 1)
    return _K['m'], _K['h0']


def suelo(x, z, fino=True):
    """altura de la nieve. Por la huella, una rampa; a los lados, el relieve y sus ondas"""
    x, z = np.asarray(x, float), np.asarray(z, float)
    s, v = senda(x, z)
    h = _base().ev(-z, x)
    if fino:
        for kx, kz, fa, am in _ondas():
            h = h + am * np.sin(kx * x + kz * z + fa)
    m, h0 = rampa()
    k = np.clip((np.abs(v) - .55) / 2.6, 0, 1)
    k = np.maximum(k * k * (3 - 2 * k), np.clip((np.abs(s) - 34) / 22, 0, 1))
    h = h * k + (h0 + m * s) * (1 - k)
    return h if h.ndim else float(h)


def normal(x, z, corta=0.0):
    """hacia dónde mira la nieve en cada punto. corta: lo que mida menos que esto (metros) no cuenta: un brochazo gordo no ve lo menudo"""
    x, z = np.asarray(x, float), np.asarray(z, float)
    s, v = senda(x, z)
    f = _base()
    gx, gz = f.ev(-z, x, dy=1), -f.ev(-z, x, dx=1)
    m, _ = rampa()
    k = np.clip((np.abs(v) - .55) / 2.6, 0, 1)
    k = np.maximum(k * k * (3 - 2 * k), np.clip((np.abs(s) - 34) / 22, 0, 1))
    ox, oz = np.zeros_like(gx), np.zeros_like(gx)
    for cual in 'on':
        for kx, kz, fa, am in _ondas(cual):
            la = 2 * np.pi / np.hypot(kx, kz)
            q = 1.0 if corta <= 0 else float(np.exp(-(corta / la) ** 2 * 4.0))
            if q < .02:
                continue
            c = am * q * np.cos(kx * x + kz * z + fa) * (k if cual == 'o' else 1.0)
            ox, oz = ox + kx * c, oz + kz * c
    gx, gz = gx * k + m * d_[0] * (1 - k) + ox, gz * k + m * d_[2] * (1 - k) + oz
    n = np.stack([-gx, np.ones_like(gx), -gz], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True), np.stack([ox, oz], -1)


if __name__ == '__main__':
    o = origen()
    print('origen', o, R.geo(o[0], o[1]))
    for s in (-60, -30, -15, 0, 15, 30, 60):
        p = d_ * s
        print(s, round(suelo(p[0], p[2]), 2), 'pendiente', round(np.degrees(np.arctan((suelo(*(p + d_ * 4)[[0, 2]], False) - suelo(*(p - d_ * 4)[[0, 2]], False)) / 8)), 1))
