"""nubes.py — un mar de nubes con bulto: un segundo relieve por encima del verdadero, hecho de cúmulos.

Cada nivel es una alfombra de medias esferas de un tamaño, y cada tamaño crece sobre el anterior, como una coliflor. La cámara
lo recorre igual que recorre la montaña, así que las nubes se tapan unas a otras y se aplastan con la distancia sin ningún truco.
"""
import os

import numpy as np
from numba import njit, prange

import relieve as R
import superficie as S
from base import F32, blur, smooth

NIVELES = ((2600, 520), (1200, 330), (560, 165), (270, 78), (135, 36))               # radio y altura, en metros


@njit(fastmath=True)
def _alfombra(h, x0, y1, paso, cx, cy, r, al):
    ny, nx = h.shape
    for k in range(len(cx)):
        a, b = (cx[k] - x0) / paso, (y1 - cy[k]) / paso
        q = r[k] / paso
        for i in range(max(0, int(b - q)), min(ny, int(b + q) + 2)):
            for j in range(max(0, int(a - q)), min(nx, int(a + q) + 2)):
                d = ((j + .5 - a) ** 2 + (i + .5 - b) ** 2) / (q * q)
                if d < 1:
                    z = (1 - d) ** .62 * al[k]
                    if z > h[i, j]:
                        h[i, j] = z


def techo(base=5750.0, sem=1955):
    """→ (malla fina, malla gruesa) con la altura de las nubes"""
    f = os.path.join(R.CACHE, f'nubes_{base:.0f}_{sem}.npz')
    if os.path.exists(f):
        d = np.load(f)
        return d['a'], d['b']
    out = []
    for x0, y0, x1, y1, paso in ((S.X0, S.Y0, S.X1, S.Y1, S.P), (R.X0, R.Y0, R.X1, R.Y1, R.PASO)):
        ny, nx = int((y1 - y0) / paso), int((x1 - x0) / paso)
        z = np.full((ny, nx), base, F32)
        for n, (r, al) in enumerate(NIVELES):
            if r < 3.2 * paso:
                continue
            g = np.random.default_rng(sem + n)                                    # los mismos bultos en las dos mallas
            e = .78 * r
            m = (int((R.Y1 - R.Y0) / e), int((R.X1 - R.X0) / e))
            j, i = np.meshgrid(np.arange(m[1]), np.arange(m[0]))
            cx = R.X0 + (j + .5 + g.uniform(-.55, .55, m)) * e
            cy = R.Y0 + (i + .5 + g.uniform(-.55, .55, m)) * e
            ra, a_ = r * g.uniform(.55, 1.25, m), al * g.uniform(.25, 1.15, m) ** 1.3
            q = (cx > x0 - r * 2) & (cx < x1 + r * 2) & (cy > y0 - r * 2) & (cy < y1 + r * 2)
            h = np.zeros((ny, nx), F32)
            _alfombra(h, x0, y1, paso, cx[q], cy[q], ra[q], a_[q])
            z += h
        out.append(blur(z, .9))
    np.savez(f, a=out[0], b=out[1])
    return out


def ilumina(z, paso, az, el, vuelta=.45):
    """luz envolvente: una nube no tiene cara oscura del todo"""
    gy, gx = np.gradient(z, paso)
    a, e = np.radians(az), np.radians(el)
    l = (-gx * np.sin(a) * np.cos(e) + gy * np.cos(a) * np.cos(e) + np.sin(e)) / np.sqrt(1 + gx * gx + gy * gy)
    alto = np.clip((z - blur(z, 260 / paso)) / 200, -1, 1)
    return np.clip((l + vuelta) / (1 + vuelta), 0, 1).astype(F32), alto.astype(F32)
