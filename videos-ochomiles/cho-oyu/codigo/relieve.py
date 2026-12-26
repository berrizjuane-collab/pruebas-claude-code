"""relieve.py — el Himalaya real alrededor del Cho Oyu, de Tingri al Makalu: Copernicus DEM GLO-30 en una malla UTM.

    python3 relieve.py                 → descarga (una vez) y prepara la malla

Relieve: Copernicus DEM GLO-30, teselas N27 y N28, E085 a E088. © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
2014-2018, proporcionado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
"""
import os
import urllib.request

import numpy as np
from numba import njit

F32 = np.float32
AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('CO_CACHE', os.path.join(AQUI, '..', 'cache'))
TESELAS = tuple(f'N{n}_00_E{e:03d}' for n in (27, 28) for e in (85, 86, 87, 88))
EPSG = 32645                                              # UTM 45N
PASO = 40.0
X0, Y0, X1, Y1 = 400000.0, 3035000.0, 640000.0, 3185000.0
NX, NY = int((X1 - X0) / PASO), int((Y1 - Y0) / PASO)
R_EF = 6371000.0 / (1 - 0.13)                             # curvatura con refracción

# las cimas en longitud y latitud; las alturas son las de la web
CIMAS = {'cho': (86.6603, 28.0969, 8188), 'nangpa': (86.5878, 28.1078, 5716), 'everest': (86.9250, 27.9881, 8849), 'lhotse': (86.9330, 27.9617, 8516), 'makalu': (87.0889, 27.8892, 8485), 'tingri': (86.62, 28.58, 4348)}


def utm(lon, lat):
    from rasterio.warp import transform
    x, y = transform('EPSG:4326', f'EPSG:{EPSG}', [float(lon)], [float(lat)])
    return x[0], y[0]


def geo(x, y):
    from rasterio.warp import transform
    lo, la = transform(f'EPSG:{EPSG}', 'EPSG:4326', [float(x)], [float(y)])
    return lo[0], la[0]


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
            print('descargando', n, flush=True)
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


_VIVA = []


def malla_viva():
    if not _VIVA:
        _VIVA.append(malla())
    return _VIVA[0]


@njit(fastmath=True, inline='always')
def _z(a, x, y):
    """altura bilineal en coordenadas del mundo"""
    j, i = (x - X0) / PASO - 0.5, (Y1 - y) / PASO - 0.5
    if j < 0 or i < 0 or j > a.shape[1] - 2 or i > a.shape[0] - 2:
        return -1e4
    q, p = int(j), int(i)
    u, v = j - q, i - p
    return (a[p, q] * (1 - u) + a[p, q + 1] * u) * (1 - v) + (a[p + 1, q] * (1 - u) + a[p + 1, q + 1] * u) * v


if __name__ == '__main__':
    z = malla()
    print('malla', z.shape, 'de', PASO, 'm · alturas', round(float(z.min())), '–', round(float(z.max())))
    for k, c in CIMAS.items():
        if c:
            x, y = utm(*c[:2])
            j, i = int((x - X0) / PASO), int((Y1 - y) / PASO)
            w = z[i - 6:i + 7, j - 6:j + 7]
            q = np.unravel_index(w.argmax(), w.shape)
            print(f'{k:9s} utm {x:.0f} {y:.0f} · {z[i, j]:.0f} m en el punto; máximo cerca {w.max():.0f} m en ({(q[1]-6)*PASO:+.0f} E, {(6-q[0])*PASO:+.0f} N)')
