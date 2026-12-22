"""vapor.py — el vapor del chai: un fluido 2D (Navier–Stokes incompresible, flotación y vorticidad) visto a contraluz.

    simula(n)  → lista de densidades (alto × ancho), una por fotograma a 30 fps
"""
import os

import cv2
import numba as nb
import numpy as np

import datos
from base import F32, blur, smooth

ANCHO, ALTO = 0.30, 0.60                                   # metros que abarca la rejilla


@nb.njit(parallel=True, fastmath=True, cache=True)
def _adveccion(q, u, v, dt):
    h, w = q.shape
    o = np.empty_like(q)
    for i in nb.prange(h):
        for j in range(w):
            y, x = i - dt * v[i, j], j - dt * u[i, j]
            y = 0.5 if y < 0.5 else h - 1.5 if y > h - 1.5 else y
            x = 0.5 if x < 0.5 else w - 1.5 if x > w - 1.5 else x
            a, b = int(y), int(x)
            fy, fx = y - a, x - b
            o[i, j] = (q[a, b] * (1 - fx) + q[a, b + 1] * fx) * (1 - fy) + (q[a + 1, b] * (1 - fx) + q[a + 1, b + 1] * fx) * fy
    return o


@nb.njit(fastmath=True, cache=True)
def _proyecta(u, v, p, it):
    h, w = u.shape
    for _ in range(it):                                    # Gauss–Seidel rojo-negro con sobrerrelajación
        for c in (0, 1):
            for i in range(1, h - 1):
                for j in range(1 + (i + c) % 2, w - 1, 2):
                    d = 0.5 * (u[i, j + 1] - u[i, j - 1] + v[i + 1, j] - v[i - 1, j])
                    p[i, j] += 1.75 * (0.25 * (p[i, j + 1] + p[i, j - 1] + p[i + 1, j] + p[i - 1, j] - d) - p[i, j])
    for i in range(1, h - 1):
        for j in range(1, w - 1):
            u[i, j] -= 0.5 * (p[i, j + 1] - p[i, j - 1])
            v[i, j] -= 0.5 * (p[i + 1, j] - p[i - 1, j])


def simula(cuadros=1, previos=570, w=150, h=300, seed=3, log=None):
    """filas = altura (0 abajo). Devuelve densidades suavizadas. `previos`: cuadros que humea antes, para que la
    cabeza del primer soplo ya se haya ido."""
    r = np.random.default_rng(seed)
    u, v, p = (np.zeros((h, w), F32) for _ in range(3))
    d, T = np.zeros((h, w), F32), np.zeros((h, w), F32)
    x = np.arange(w, dtype=F32)
    y = np.arange(h, dtype=F32)[:, None]
    px = w / ANCHO
    bx = r.uniform(0, 6.28, 6)
    out = []
    for k in range(previos + cuadros):
        t = k / 30.0
        g = sum(np.exp(-((x - (w / 2 + (a + 0.004 * np.sin(1.7 * t + f)) * px)) / (s * px)) ** 2) * (0.62 + 0.38 * np.sin(fr * t + f))
                for a, s, fr, f in ((-0.021, 0.0032, 2.3, bx[0]), (-0.004, 0.0042, 1.6, bx[1]), (0.012, 0.0030, 2.9, bx[2]), (0.025, 0.0026, 2.0, bx[3])))
        d[:3], T[:3] = 0, 0                                # aire limpio al nivel del borde: solo humea el chai
        src = g[None, :] * ((y >= 2) & (y < 7))
        d = d + 0.42 * src * (1 + 0.5 * r.random((1, w), dtype=F32))
        T = T + 0.42 * src
        v = v + 0.150 * T                                  # flotación
        u, v = blur(u, 0.55), blur(v, 0.55)                # viscosidad: el vapor va en láminas, no en grumos
        # vorticidad: devuelve los remolinos que se come la rejilla
        wz = np.gradient(v, axis=1) - np.gradient(u, axis=0)
        gy, gx = np.gradient(np.abs(wz))
        m = np.sqrt(gx * gx + gy * gy) + 1e-5
        u = u + 0.085 * (gy / m) * wz
        v = v - 0.085 * (gx / m) * wz
        u = u + 0.010 * np.sin(0.9 * t + y / 37.0 + bx[3]) + 0.008 * np.sin(2.1 * t - y / 19.0 + bx[4])     # la corriente de la habitación
        u[:, :1] = u[:, -1:] = 0
        _proyecta(u, v, p, 24)
        u, v = _adveccion(u, u, v, 1.0) * 0.998, _adveccion(v, u, v, 1.0) * 0.996
        d, T = _adveccion(d, u, v, 1.0) * 0.9945, _adveccion(T, u, v, 1.0) * 0.988
        if k >= previos:
            out.append(d.copy())
    return out


def plano(d, escala=6):
    """densidad → velo fino (alto × ancho), con los bordes disueltos"""
    h, w = d.shape
    a = cv2.resize(d, (w * escala, h * escala), interpolation=cv2.INTER_CUBIC)
    a = blur(np.maximum(a, 0), escala * 0.55)
    gy, gx = np.gradient(a)                                # el vapor se ve sobre todo en los pliegues de sus láminas
    a = 0.42 * a + 0.90 * np.minimum(np.hypot(gx, gy) * escala, 1.2)
    yy = np.linspace(0, 1, a.shape[0], dtype=F32)[:, None]
    xx = np.abs(np.linspace(-1, 1, a.shape[1], dtype=F32))[None]
    return a * smooth(1.0, 0.45, yy) * smooth(0.0, 0.03, yy) * smooth(1.0, 0.72, xx)


def pon(cam, prof, base, d, giro=0.0, tam=1.0):
    """proyecta el velo de pie sobre la taza → mapa de densidad en píxeles, tapado por lo que esté delante"""
    a = plano(d)[::-1]                                     # fila 0 = arriba
    h, w = a.shape
    n = np.array([cam.R[0], cam.R[1], 0.0])
    n /= np.linalg.norm(n)
    W2, H2 = ANCHO * tam / 2, ALTO * tam
    b = np.asarray(base, float)
    q = np.array([b - n * W2 + (0, 0, H2), b + n * W2 + (0, 0, H2), b + n * W2, b - n * W2])
    x, y, z = cam.proyecta(q)
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (w, 0), (w, h), (0, h)]), np.float32(np.c_[x, y]))
    r = cv2.warpPerspective(a, M, (cam.W, cam.H), flags=cv2.INTER_AREA if (y[2] - y[1]) < h else cv2.INTER_LINEAR)
    c = float(cam.coc(np.array(z.mean())))
    if c > 1:
        r = blur(r, c * 0.36)
    return r * (prof > z.mean() - 0.06)


if __name__ == '__main__':
    import sys
    import time
    t0 = time.time()
    f = simula(1)
    print(round(time.time() - t0, 1), 's', f[0].max())
    a = plano(f[0], 3)[::-1]
    print('media', a.mean(), 'p99', np.percentile(a, 99))
    cv2.imwrite(sys.argv[1], (255 * (1 - np.exp(-2.0 * a))).astype(np.uint8))
