"""relieve.py — el macizo del Kangchenjunga real: Copernicus DEM GLO-30 en una malla UTM, y una cámara libre para mirarlo.

    python3 relieve.py                 → descarga (una vez) y prepara la malla

Relieve: Copernicus DEM GLO-30, teselas N26 a N28, E086 a E088. © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
2014-2018, proporcionado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
"""
import os
import urllib.request

import numpy as np
from numba import njit, prange

F32 = np.float32
AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('KANG_CACHE', os.path.join(AQUI, '..', 'cache'))
TESELAS = tuple(f'N{n}_00_E{e:03d}' for n in (26, 27, 28) for e in (86, 87, 88))
EPSG = 32645                                              # UTM 45N
PASO = 40.0
X0, Y0, X1, Y1 = 470000.0, 2970000.0, 680000.0, 3140000.0
NX, NY = int((X1 - X0) / PASO), int((Y1 - Y0) / PASO)
R_EF = 6371000.0 / (1 - 0.13)                             # curvatura con refracción

# cimas y lugares, en longitud y latitud; alturas de la web (index.html y js/data.js)
LUGARES = {'Principal': (88.1475, 27.7025), 'Yalung Kang': (88.1360, 27.7050), 'Central': (88.1530, 27.6960), 'Sur': (88.1570, 27.6910), 'Kangbachen': (88.1080, 27.7170),
           'Jannu': (88.0444, 27.6825), 'Kabru': (88.1167, 27.6083), 'Talung': (88.1310, 27.6550), 'Pandim': (88.2190, 27.5760), 'Everest': (86.9250, 27.9881), 'Makalu': (87.0889, 27.8897)}


def utm(lon, lat):
    from rasterio.warp import transform
    x, y = transform('EPSG:4326', f'EPSG:{EPSG}', [float(lon)], [float(lat)])
    return x[0], y[0]


def malla():
    f = os.path.join(CACHE, 'malla.npy')
    if os.path.exists(f):
        return np.load(f)
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_bounds
    from rasterio.warp import reproject
    os.makedirs(CACHE, exist_ok=True)
    z = np.full((NY, NX), np.nan, F32)
    for t in TESELAS:
        n = f'Copernicus_DSM_COG_10_{t}_00_DEM'
        g = os.path.join(CACHE, n + '.tif')
        if not os.path.exists(g):
            print('descargando', n)
            urllib.request.urlretrieve(f'https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif', g + '.part')
            os.replace(g + '.part', g)
        with rasterio.open(g) as d:
            a = np.full((NY, NX), np.nan, F32)
            reproject(rasterio.band(d, 1), a, dst_transform=from_bounds(X0, Y0, X1, Y1, NX, NY), dst_crs=f'EPSG:{EPSG}',
                      dst_nodata=np.nan, resampling=Resampling.cubic_spline)
        z = np.where(np.isfinite(z), z, a)
    z = np.where(np.isfinite(z), z, np.nanmin(z)).astype(F32)
    np.save(f, z)
    return z


@njit(fastmath=True, inline='always')
def _z(a, x, y):
    """altura bilineal en coordenadas del mundo"""
    j, i = (x - X0) / PASO - 0.5, (Y1 - y) / PASO - 0.5
    if j < 0 or i < 0 or j > a.shape[1] - 2 or i > a.shape[0] - 2:
        return -1e4
    q, p = int(j), int(i)
    u, v = j - q, i - p
    return (a[p, q] * (1 - u) + a[p, q + 1] * u) * (1 - v) + (a[p + 1, q] * (1 - u) + a[p + 1, q + 1] * u) * v


@njit(parallel=True, fastmath=True, cache=True)
def _mira(a, W, H, ox, oy, oz, M, f, dmax, zmax):
    """para cada píxel, distancia al terreno (0 = cielo)"""
    D = np.zeros((H, W), np.float32)
    for i in prange(H):
        for j in range(W):
            cx, cy = (j + 0.5 - W / 2) / f, (H / 2 - i - 0.5) / f
            dx = M[0, 0] * cx + M[0, 1] * cy + M[0, 2]
            dy = M[1, 0] * cx + M[1, 1] * cy + M[1, 2]
            dz = M[2, 0] * cx + M[2, 1] * cy + M[2, 2]
            n = (dx * dx + dy * dy + dz * dz) ** 0.5
            dx, dy, dz = dx / n, dy / n, dz / n
            h2 = dx * dx + dy * dy
            t, ant = 30.0, 0.0
            while t < dmax:
                z = oz + dz * t + h2 * t * t / (2 * R_EF)
                if z > zmax and dz >= 0:
                    break
                s = z - _z(a, ox + dx * t, oy + dy * t)
                if s < 0:
                    lo, hi = ant, t
                    for _ in range(12):
                        m = 0.5 * (lo + hi)
                        if oz + dz * m + h2 * m * m / (2 * R_EF) < _z(a, ox + dx * m, oy + dy * m):
                            hi = m
                        else:
                            lo = m
                    D[i, j] = hi
                    break
                ant = t
                t += max(8.0, 0.32 * s, 0.0012 * t)
    return D


class Camara:
    """ojo (lon, lat, altura) y punto al que mira (lon, lat, altura); hfov en grados"""

    def __init__(self, W, H, ojo, mira, hfov, dmax=90000.0):
        self.a = malla()
        self.W, self.H, self.f = W, H, W / 2 / np.tan(np.radians(hfov) / 2)
        x, y = utm(*ojo[:2])
        u, v = utm(*mira[:2])
        z = ojo[2] if ojo[2] > 0 else float(_z(self.a, x, y)) - ojo[2]        # negativa: metros sobre el suelo
        self.o = np.array((x, y, z))
        d = np.array((u - x, v - y, mira[2] - z))
        d /= np.linalg.norm(d)
        r = np.cross(d, (0, 0, 1.0))
        r /= np.linalg.norm(r)
        self.M = np.stack([r, np.cross(r, d), d], 1)
        self.D = _mira(self.a, W, H, x, y, z, self.M, self.f, dmax, float(self.a.max()) + 50)

    def rayos(self):
        j, i = np.meshgrid(np.arange(self.W) + 0.5, np.arange(self.H) + 0.5)
        v = np.stack([(j - self.W / 2) / self.f, (self.H / 2 - i) / self.f, np.ones_like(j)], -1) @ self.M.T
        return v / np.linalg.norm(v, axis=-1, keepdims=True)

    def pixel(self, lon, lat, z=None):
        x, y = utm(lon, lat)
        if z is None:
            z = float(_z(self.a, x, y))
        d = np.array((x, y, z)) - self.o
        d[2] -= (d[0] ** 2 + d[1] ** 2) / (2 * R_EF)
        c = d @ self.M
        return self.W / 2 + self.f * c[0] / c[2], self.H / 2 - self.f * c[1] / c[2], c[2]


def gris(cam, az=125, el=32):
    """el relieve en gris, para buscar encuadres"""
    import cv2
    gy, gx = np.gradient(cam.a, PASO)
    a, e = np.radians(az), np.radians(el)
    lam = (-gx * np.sin(a) * np.cos(e) + gy * np.cos(a) * np.cos(e) + np.sin(e)) / np.sqrt(1 + gx * gx + gy * gy)
    p = cam.o + cam.rayos() * cam.D[..., None]
    u, v = ((p[..., 0] - X0) / PASO - 0.5).astype(F32), ((Y1 - p[..., 1]) / PASO - 0.5).astype(F32)
    s = cv2.remap(np.clip(lam, 0, 1).astype(F32), u, v, cv2.INTER_LINEAR)
    b = np.exp(-cam.D / 60000)
    g = (35 + 205 * s) * b + 120 * (1 - b)
    g = np.where(cam.D > 0, g, 70)
    return np.repeat(np.clip(g, 0, 255).astype(np.uint8)[..., None], 3, -1)


if __name__ == '__main__':
    z = malla()
    print('malla', z.shape, 'de', PASO, 'm · alturas', round(float(z.min())), '–', round(float(z.max())))
    for k, (lo, la) in LUGARES.items():
        x, y = utm(lo, la)
        j, i = int((x - X0) / PASO), int((Y1 - y) / PASO)
        w = z[i - 40:i + 40, j - 40:j + 40]
        q = np.unravel_index(w.argmax(), w.shape)
        print(f'{k:14s} en el punto {z[i, j]:6.0f} m · máximo a menos de 800 m: {w.max():6.0f} m, a {np.hypot(q[0] - 40, q[1] - 40) * PASO:4.0f} m')
