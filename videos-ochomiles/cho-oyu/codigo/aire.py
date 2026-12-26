"""aire.py — el viento como en un túnel de viento: las líneas de corriente rodean lo que encuentran. Lo que pasa dibuja lo que no se mueve."""
import cv2
import numpy as np
from numba import njit

from base import F32, blur


@njit(fastmath=True, cache=True)
def _relaja(p, fijo, n, w):
    H, W = p.shape
    for _ in range(n):
        for c in range(2):
            for i in range(1, H - 1):
                for j in range(1 + (i + c) % 2, W - 1, 2):
                    if not fijo[i, j]:
                        p[i, j] += w * (.25 * (p[i - 1, j] + p[i + 1, j] + p[i, j - 1] + p[i, j + 1]) - p[i, j])
    return p


def corriente(solido, paso=6, vueltas=900, onda=0.0):
    """solido: máscara (H, W) de lo que el aire no atraviesa. → función de corriente ψ (H, W), 0 en la superficie y creciente hacia arriba"""
    H, W = solido.shape
    h, w = H // paso, W // paso
    s = cv2.resize(solido.astype(F32), (w, h), interpolation=cv2.INTER_AREA) > .5
    # nada flota: por debajo de la primera superficie todo es suelo
    s = np.maximum.accumulate(s, 0)
    cima = np.where(s.any(0), s.argmax(0), h)
    p = np.zeros((h, w), np.float64)
    y = np.arange(h)[:, None]
    alto = float(cima.max())
    p[:] = np.clip((cima[None] - y) / np.maximum(cima[None], 1), 0, None) * alto
    p[s] = 0
    f = s.copy()
    f[0], f[:, 0], f[:, -1], f[-1] = True, True, True, True
    p[0] = alto * 1.0
    p = _relaja(p, f, vueltas, 1.92)
    if onda:                                                 # a sotavento de la cumbre el aire sigue ondulando
        k = int(cima.argmin())
        x = np.arange(w)[None] - k
        q = (x > 0) * np.exp(-np.maximum(x, 0) / (.30 * w)) * np.sin(np.maximum(x, 0) / (.075 * w) * np.pi)
        a = np.clip((cima.min() + .22 * h - y) / (.5 * h), 0, 1) * np.clip(y / (.10 * h), 0, 1)
        p = p + onda * alto * q * a
    return cv2.resize(blur(p.astype(F32), 1.0), (W, H), interpolation=cv2.INTER_CUBIC)


def rumbo(psi):
    """ángulo de las líneas de corriente, hacia la derecha"""
    gy, gx = np.gradient(psi)
    a = np.arctan2(gx, -gy)                                  # a lo largo de ψ = constante
    return np.where(np.cos(a) < 0, a + np.pi, a).astype(F32)


@njit(cache=True)
def _hebra(th, solido, x, y, paso, n, P, cnt):
    H, W = th.shape
    for i in range(len(x)):
        a, b, k = x[i], y[i], 0
        while k < n:
            P[i, k, 0], P[i, k, 1] = a, b
            k += 1
            u, v = min(max(int(a), 0), W - 1), min(max(int(b), 0), H - 1)
            t = th[v, u]
            a += np.cos(t) * paso
            b += np.sin(t) * paso
            if a > W + 60 or b < -60 or b > H + 60:
                break
            if 0 <= int(a) < W and 0 <= int(b) < H and solido[int(b), int(a)]:
                break
        cnt[i] = k


def hebras(th, solido, x, y, paso=14.0, n=220):
    """líneas de corriente enteras desde (x, y) → P plano, cnt"""
    P, cnt = np.zeros((len(x), n, 2), F32), np.zeros(len(x), np.int32)
    _hebra(th.astype(F32), solido, x.astype(F32), y.astype(F32), paso, n, P, cnt)
    return P[np.arange(n)[None] < cnt[:, None]], cnt
