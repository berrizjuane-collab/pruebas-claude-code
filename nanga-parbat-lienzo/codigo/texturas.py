"""texturas.py — corta todas las maderas y teje las telas de la cabaña; las guarda en cache/tex (una sola vez).

    python3 texturas.py            regenera lo que falte
Alturas en PNG de 16 bits: metros = valor/65535 · 0.020 − 0.014
"""
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

import datos
from base import F32, blur, smooth
from madera import a_srgb, tabla, tronco

DIR = os.path.join(datos.CACHE, 'tex')
ALT0, ALT1 = -0.014, 0.006


def guarda(nombre, t):
    p = os.path.join(DIR, nombre)
    if 'alb' in t:
        cv2.imwrite(p + '_c.png', (a_srgb(t['alb'])[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    if 'alt' in t:
        h = np.clip((t['alt'] - ALT0) / (ALT1 - ALT0), 0, 1)
        cv2.imwrite(p + '_h.png', (h * 65535).astype(np.uint16), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    if 'rug' in t:
        cv2.imwrite(p + '_r.png', (np.clip(t['rug'], 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    if 'radio' in t:
        np.save(p + '_radio.npy', t['radio'][::t['radio'].shape[0] // 128, ::10])


def fb(rng, h, w, celda, octv=4, est=1.0):
    """ruido fractal en una rejilla h × w; celda en px; est = estirado a lo largo (eje x)"""
    out, a, n = np.zeros((h, w), F32), 1.0, 0.0
    for i in range(octv):
        c = celda / 2 ** i
        if c < 1:
            break
        g = rng.random((int(h / c) + 4, int(w / c / est) + 4)).astype(F32)
        mx, my = np.meshgrid(np.arange(w, dtype=F32) / F32(c * est) + 1, np.arange(h, dtype=F32) / F32(c) + 1)
        out += a * cv2.remap(g, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        n += a
        a *= 0.5
    return np.clip(out / n, 0, 1)


def pintada(seed, L=1.9, An=0.20, color=(0.250, 0.345, 0.330)):
    """madera con pintura vieja verdeazulada: cuarteada, saltada en los cantos y donde hay nudos"""
    t = tabla(L, An, seed, envej=1.0, contraste=1.0, grietas=4)
    rng = np.random.default_rng(seed + 1)
    h, w = t['alt'].shape
    n = 0.55 * fb(rng, h, w, 90, 5, 4.0) + 0.45 * fb(rng, h, w, 26, 4, 5.0)
    q = np.minimum(np.arange(h), h - 1 - np.arange(h))[:, None] / 1500.0
    salta = smooth(0.565, 0.600, n + 0.10 * np.exp(-q / 0.006) + 0.10 * t['nudo'] + 60.0 * np.clip(t['alt'], 0, 0.001))
    cua = smooth(0.80, 0.90, 1 - np.abs(2 * fb(rng, h, w, 30, 3, 6.0) - 1)) * 0.6       # cuarteado a favor de la veta
    k = np.clip(1 - salta, 0, 1) * (1 - cua)
    m = fb(rng, h, w, 260, 4, 2.0)
    s = fb(rng, h, w, 60, 4, 5.0)
    c = np.array(color, F32) * (0.70 + 0.55 * m)[..., None] * (0.90 + 0.2 * s)[..., None]
    mugre = smooth(0.48, 0.80, fb(rng, h, w, 200, 5, 2.5))[..., None]
    c = c + (np.array((0.120, 0.105, 0.080), F32) - c) * 0.45 * mugre
    borde = np.clip(blur(k.astype(F32), 2.0) - k, 0, 1)[..., None]                       # canto de la desconchadura
    alb = t['alb'] * 0.75 + (c - t['alb'] * 0.75) * k[..., None]
    alb = alb * (1 - 0.6 * borde)
    return dict(alb=alb, alt=t['alt'] * (1 - 0.55 * k) + 0.00035 * blur(k.astype(F32), 0.8), rug=np.where(k > 0.5, 0.46 + 0.25 * m, t['rug']))


def haya(seed, L=2.2, An=0.20):
    """haya del caballete: grano fino, sin nudos, con manchas de pintura y manos"""
    t = tabla(L, An, seed, anillo=0.0034, envej=0.45, contraste=0.42, grietas=1, nud=np.zeros((0, 7)))
    rng = np.random.default_rng(seed + 3)
    h, w = t['alt'].shape
    a = t['alb'] * np.array((0.92, 0.80, 0.74), F32)
    pecas = smooth(0.70, 0.80, fb(rng, h, w, 7, 2, 5.0))[..., None]
    a = a * (1 - 0.22 * pecas)
    sucio = smooth(0.45, 0.78, fb(rng, h, w, 240, 5, 2.0))[..., None]
    a = a * (1 - 0.42 * sucio)
    col = np.array([(0.55, 0.56, 0.60), (0.06, 0.09, 0.20), (0.36, 0.20, 0.09), (0.10, 0.16, 0.08), (0.62, 0.52, 0.30), (0.18, 0.26, 0.42)], F32)
    for _ in range(46):                                                   # salpicaduras
        x, y, r = rng.integers(0, w), rng.integers(0, h), rng.gamma(1.6, 1.6) + 1
        cv2.ellipse(a, (int(x), int(y)), (int(r * rng.uniform(1, 2.6)), int(r)), 0, 0, 360, [float(q) for q in col[rng.integers(len(col))]], -1, cv2.LINE_AA)
    t['alb'] = a
    t['rug'] = np.clip(t['rug'] - 0.12, 0.3, 0.9)
    return t


def testa(seed, L=0.26, n=700):
    """la testa: anillos cortados de frente, con fendas radiales y oscurecida"""
    from madera import _corta, _viste
    g = (np.arange(n) + 0.5) / n * L - L / 2
    Y, Z = np.meshgrid(g, g)
    A = np.full_like(Y, 0.4)
    T, K, B, F, R_ = (np.empty((n, n)) for _ in range(5))
    _corta(A, Y, Z, np.zeros((0, 7)), seed, 0.0024, 0.0, T, K, B, F, R_)
    alb, alt, rug = np.empty((n, n, 3)), np.empty((n, n)), np.empty((n, n))
    _viste(A, Y + L / 2, T, K, B, F, seed + 50, 0.8, 1.1, alb, alt, rug)
    rng = np.random.default_rng(seed)
    th, r = np.arctan2(Z, Y), np.hypot(Y, Z)
    for _ in range(9):
        a0, r0, r1 = rng.uniform(-np.pi, np.pi), rng.uniform(0, 0.03), rng.uniform(0.05, 0.14)
        d = np.abs(np.angle(np.exp(1j * (th - a0 - 0.12 * np.sin(r * 60 + a0))))) * r
        k = np.clip(1.2 - d / (0.0011 * np.clip(r / 0.05, 0.2, 1.6)), 0, 1) * smooth(r0, r0 + 0.02, r) * smooth(r1 + 0.02, r1, r)
        alb *= (1 - 0.85 * k)[..., None]
        alt -= 0.004 * k
    return dict(alb=alb * 0.62, alt=alt, rug=np.full((n, n), 0.85))


def barro(seed, n=2048, L=2.6):
    """barro con paja entre los troncos"""
    rng = np.random.default_rng(seed)
    a = fb(rng, n, n, 300, 6)
    b = fb(rng, n, n, 24, 4)
    alb = (np.array((0.255, 0.205, 0.155), F32) * (0.55 + 0.75 * a)[..., None]) * (0.80 + 0.4 * b)[..., None]
    alt = 0.010 * (a - 0.5) + 0.0028 * (b - 0.5)
    alb, alt = alb.astype(F32).copy(), alt.astype(F32).copy()
    for _ in range(5200):                                                # paja
        x, y, l_, an = rng.integers(0, n), rng.integers(0, n), rng.uniform(8, 60), rng.normal(0, 0.5)
        p, q = (int(x), int(y)), (int(x + l_ * np.cos(an)), int(y + l_ * np.sin(an)))
        c = rng.uniform(0.5, 1.15)
        cv2.line(alb, p, q, (0.42 * c, 0.33 * c, 0.19 * c), 1 if rng.random() < 0.75 else 2, cv2.LINE_AA)
        cv2.line(alt, p, q, float(alt[y, x] + 0.0016), 1, cv2.LINE_AA)
    return dict(alb=alb, alt=alt, rug=np.full((n, n), 0.93, F32))


def lino(n=1024, hilos=128):
    """lienzo crudo: tafetán con hilos de grosor desigual. Una baldosa = `hilos` hilos por lado"""
    rng = np.random.default_rng(4)
    x = (np.arange(n) + 0.5) / n * hilos
    X, Y = np.meshgrid(x, x)
    gu, gv = rng.uniform(0.80, 1.2, hilos), rng.uniform(0.80, 1.2, hilos)
    iu, iv = X.astype(int) % hilos, Y.astype(int) % hilos
    par = (iu + iv) % 2 == 0
    hu = np.sin(np.pi * (X % 1)) ** 0.7 * gu[iu] * (0.55 + 0.45 * np.where(par, 1, -1) * np.sin(np.pi * (Y % 1)))
    hv = np.sin(np.pi * (Y % 1)) ** 0.7 * gv[iv] * (0.55 - 0.45 * np.where(par, 1, -1) * np.sin(np.pi * (X % 1)))
    h = np.maximum(hu, hv)
    tono = np.where(hu > hv, rng.uniform(0.86, 1.1, hilos)[iu], rng.uniform(0.86, 1.1, hilos)[iv])
    alb = np.array((0.47, 0.385, 0.27), F32) * (tono * (0.55 + 0.45 * np.clip(h, 0, 1)))[..., None]
    return dict(alb=alb, alt=0.00028 * h, rug=np.full((n, n), 0.92, F32))


def lista():
    t = {}
    for i in range(14):
        t[f'tabla_{i:02d}'] = lambda i=i: tabla(2.4, 0.20, 100 + 7 * i, envej=1.0, grietas=4)
    for i in range(9):
        t[f'tronco_{i:02d}'] = lambda i=i: tronco(5.6, 0.115 + 0.004 * ((i * 7) % 5 - 2), 300 + 11 * i)
    for i in range(4):
        t[f'pintada_{i:02d}'] = lambda i=i: pintada(500 + 13 * i)
    for i in range(2):
        t[f'haya_{i:02d}'] = lambda i=i: haya(700 + 5 * i)
        t[f'testa_{i:02d}'] = lambda i=i: testa(800 + 3 * i)
    t['barro'] = lambda: barro(9)
    t['lino'] = lino
    return t


def prepara(log=print):
    os.makedirs(DIR, exist_ok=True)
    falta = [(k, f) for k, f in lista().items() if not os.path.exists(os.path.join(DIR, k + '_c.png'))]
    if falta:
        t0 = time.time()
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(lambda kf: guarda(kf[0], kf[1]()), falta))
        log(f'  {len(falta)} texturas · {time.time() - t0:.0f} s')
    return DIR


if __name__ == '__main__':
    prepara()
