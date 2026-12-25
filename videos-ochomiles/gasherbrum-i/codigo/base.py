"""base.py — unidad U, ruido de valor y utilidades (README §1)."""
import os

import cv2
import numpy as np

F32 = np.float32


def al_disco(f, a=None, **capas):
    """escribe un archivo de caché de una vez: si dos procesos lo calculan al mismo tiempo, ninguno lee el del otro a medias"""
    t = f'{f}.{os.getpid()}{os.path.splitext(f)[1]}'
    np.savez(t, **capas) if a is None else np.save(t, a)
    os.replace(t, f)


def smooth(a, b, x):
    """smoothstep; con a > b funciona como rampa invertida"""
    t = np.clip((np.asarray(x, F32) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def mixc(A, color, alpha):
    c = np.asarray(color, F32)
    return A + (c - A) * np.asarray(alpha, F32)[..., None]


def ridged(n):
    return 1 - np.abs(2 * np.clip(n, 0, 1) - 1)


def lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def blur(a, s, sy=None):
    """gaussiano; s en píxeles (sx) y sy opcional"""
    sy = s if sy is None else sy
    if max(s, sy) < 0.2:
        return a.astype(F32)
    # para desenfoques enormes se reduce antes (idéntico a la vista, mucho más rápido)
    k = int(max(1, min(s, sy) // 6))
    if k > 1:
        H, W = a.shape[:2]
        b = cv2.resize(a.astype(F32), (max(2, W // k), max(2, H // k)), interpolation=cv2.INTER_AREA)
        b = cv2.GaussianBlur(b, (0, 0), s / k, sigmaY=sy / k, borderType=cv2.BORDER_REFLECT)
        return cv2.resize(b, (W, H), interpolation=cv2.INTER_CUBIC)
    return cv2.GaussianBlur(a.astype(F32), (0, 0), s, sigmaY=sy, borderType=cv2.BORDER_REFLECT)


def ramp(stops, t):
    """degradado por tramos; stops = [(t, (r, g, b)), …]"""
    ts = np.array([s[0] for s in stops], F32)
    cs = np.array([s[1] for s in stops], F32)
    return np.stack([np.interp(t, ts, cs[:, i]) for i in range(3)], -1).astype(F32)


class Ctx:
    """Tamaño, unidad U (§1.1) y ruido de valor (§1.3). Las rejillas de ruido dependen solo de la
    proporción del cuadro: la misma semilla da la misma composición a cualquier resolución."""

    def __init__(self, W, H, seed=1):
        self.W, self.H = W, H
        self.unit = float(np.sqrt(W * H))
        self.U = self.unit / 1946.0
        self.rng = np.random.default_rng(seed)

    def vnoise(self, f, sx=1.0, sy=1.0):
        W, H = self.W, self.H
        cx, cy = self.unit / (f * sx), self.unit / (f * sy)
        gw, gh = int(np.ceil(W / cx)) + 4, int(np.ceil(H / cy)) + 4
        g = self.rng.random((gh, gw)).astype(F32)
        # se muestrea la rejilla con remap cúbico (no hace falta crear una imagen más grande)
        xs = (np.arange(W, dtype=F32) + 0.5) / cx + 1.0
        ys = (np.arange(H, dtype=F32) + 0.5) / cy + 1.0
        mx, my = np.meshgrid(xs, ys)
        return np.clip(cv2.remap(g, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT), 0, 1)

    def fbm(self, f, octv=4, sx=1.0, sy=1.0, kind=None):
        tot, amp, norm = np.zeros((self.H, self.W), F32), 1.0, 0.0
        for i in range(octv):
            n = self.vnoise(f * 2 ** i, sx, sy)
            if kind == 'ridged':
                n = ridged(n)
            elif kind == 'billow':
                n = np.abs(2 * n - 1)
            tot += amp * n
            norm += amp
            amp *= 0.5
        return np.clip(tot / norm, 0, 1)

    def normal(self, sig):
        return blur(self.rng.standard_normal((self.H, self.W), dtype=F32), sig)

    def uv(self):
        u = (np.arange(self.W, dtype=F32) + 0.5) / self.W
        v = (np.arange(self.H, dtype=F32) + 0.5) / self.H
        return np.meshgrid(u, v)


def ruido1d(u, f, seed, octv=3, gain=0.5):
    """fBm de valor en 1D (perfiles de lomas, bordes…), en [0,1]"""
    r = np.random.default_rng(seed)
    tot, amp, norm = 0.0, 1.0, 0.0
    for i in range(octv):
        g = r.random(int(f * 2 ** i) + 6)
        x = np.asarray(u, float) * f * 2 ** i + 1.0
        k = np.floor(x).astype(int)
        t = x - k
        t = t * t * (3 - 2 * t)
        k = np.clip(k, 0, len(g) - 2)
        tot = tot + amp * (g[k] * (1 - t) + g[k + 1] * t)
        norm += amp
        amp *= gain
    return tot / norm
