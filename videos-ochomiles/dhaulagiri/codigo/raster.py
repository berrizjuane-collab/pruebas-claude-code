"""raster.py — un trazador de triángulos con profundidad: dice qué punto de la malla hay detrás de cada píxel, y qué sombra echa."""
import numpy as np
from numba import njit, prange

F32 = np.float32


class CamaraB:
    """la cámara de Blender en numpy. ojo y mira en ejes del cuerpo (x derecha, y arriba, z hacia nosotros); lente en mm sobre 36"""

    def __init__(self, W, H, ojo, mira, lente, corr=(0.0, 0.0)):
        self.W, self.H, self.f = W, H, W * lente / 36.0
        self.lente, self.corr = lente, corr
        self.o, d = np.array(ojo, float), np.array(mira, float) - np.array(ojo, float)
        d /= np.linalg.norm(d)
        r = np.cross(d, (0, 0, -1.0) if abs(d[1]) > .9999 else (0, 1.0, 0))            # mirando a plomo, el «arriba» del cuadro es el fondo
        r /= np.linalg.norm(r)
        self.M = np.stack([r, np.cross(r, d), d], 1)
        self.mira = np.array(mira, float)
        self.cx, self.cy = W / 2 - corr[0] * W, H / 2 + corr[1] * W      # mismo convenio que shift_x, shift_y

    def pon(self, P):
        c = (np.asarray(P, float) - self.o) @ self.M
        z = np.maximum(c[..., 2], 1e-3)
        return np.stack([self.cx + self.f * c[..., 0] / z, self.cy - self.f * c[..., 1] / z, c[..., 2]], -1).astype(F32)


def cuerpo(P):
    """de los ejes de Blender a los del cuerpo"""
    P = np.asarray(P)
    return np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1)


@njit(parallel=True, fastmath=True, cache=True)
def _ras(S, F, W, H, franjas):
    Z = np.full((H, W), np.float32(1e9))
    T = np.full((H, W), np.int32(-1))
    alto = (H + franjas - 1) // franjas
    n = len(F)
    y0, y1 = np.empty(n, np.float32), np.empty(n, np.float32)
    for t in prange(n):
        a, b, c = S[F[t, 0]], S[F[t, 1]], S[F[t, 2]]
        y0[t] = min(a[1], b[1], c[1]) if min(a[2], b[2], c[2]) > 0.05 else 1e9
        y1[t] = max(a[1], b[1], c[1])
    for q in prange(franjas):
        fa, fb = q * alto, min(H, (q + 1) * alto)
        for t in range(n):
            if y1[t] < fa or y0[t] > fb:
                continue
            a, b, c = S[F[t, 0]], S[F[t, 1]], S[F[t, 2]]
            x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
            if x1 < 0 or x0 > W:
                continue
            d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(d) < 1e-9:
                continue
            for i in range(max(fa, int(y0[t])), min(fb, int(y1[t]) + 2)):
                py = i + 0.5
                for j in range(max(0, int(x0)), min(W, int(x1) + 2)):
                    px = j + 0.5
                    v = ((px - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (py - a[1])) / d
                    w = ((b[0] - a[0]) * (py - a[1]) - (px - a[0]) * (b[1] - a[1])) / d
                    u = 1 - v - w
                    if u < -1e-4 or v < -1e-4 or w < -1e-4:
                        continue
                    z = 1.0 / (u / a[2] + v / b[2] + w / c[2])
                    if z < Z[i, j]:
                        Z[i, j], T[i, j] = z, t
    return Z, T


def traza(cam, V, F, franjas=32):
    """→ profundidad (1e9 = nada) e índice de triángulo (-1 = nada)"""
    return _ras(cam.pon(V), F, cam.W, cam.H, franjas)


def baricentros(cam, V, F, T, ij):
    """coordenadas baricéntricas (en el espacio) de los píxeles ij = (n, 2) (fila, columna), ya con su triángulo"""
    S = cam.pon(V)
    t = T[ij[:, 0], ij[:, 1]]
    a, b, c = S[F[t, 0]], S[F[t, 1]], S[F[t, 2]]
    px, py = ij[:, 1] + .5, ij[:, 0] + .5
    d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    v = ((px - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (py - a[:, 1])) / d
    w = ((b[:, 0] - a[:, 0]) * (py - a[:, 1]) - (px - a[:, 0]) * (b[:, 1] - a[:, 1])) / d
    q = np.stack([(1 - v - w) / a[:, 2], v / b[:, 2], w / c[:, 2]], 1)
    return t, (q / q.sum(1, keepdims=True)).astype(F32)


def normales_t(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def gris(cam, V, F, luz=(-.5, .5, .7), I=None):
    """vista rápida, en gris"""
    Z, T = traza(cam, V, F)
    l = np.array(luz, float) / np.linalg.norm(luz)
    s = np.abs(normales_t(V, F) @ l)
    im = np.where(T >= 0, 40 + 200 * s[T], 70)
    if I is not None:
        im = im * (0.75 + 0.25 * ((I[T] * 0.37) % 1.0))
    return np.repeat(im[..., None], 3, -1).astype(F32)
