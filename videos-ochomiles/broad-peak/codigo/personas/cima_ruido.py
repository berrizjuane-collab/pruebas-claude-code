"""cima_ruido.py — ruido de valor sobre puntos sueltos, para esculpir nieve y tela sin rejillas."""
import numpy as np


def ruido(x, y, f, seed, octv=4):
    """fBm, 0..1"""
    r = np.random.default_rng(seed)
    t, a, n = 0.0, 1.0, 0.0
    for i in range(octv):
        g = r.random((64, 64)).astype(np.float32)
        u, v = (np.asarray(x) * f * 2 ** i + 17.3) % 64, (np.asarray(y) * f * 2 ** i + 5.1) % 64
        i0, j0 = np.floor(v).astype(int) % 64, np.floor(u).astype(int) % 64
        fu, fv = u - np.floor(u), v - np.floor(v)
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        i1, j1 = (i0 + 1) % 64, (j0 + 1) % 64
        t = t + a * ((g[i0, j0] * (1 - fu) + g[i0, j1] * fu) * (1 - fv) + (g[i1, j0] * (1 - fu) + g[i1, j1] * fu) * fv)
        n += a
        a *= 0.5
    return t / n
