"""relieve.py — el Dhaulagiri real y el valle del Kali Gandaki: Copernicus DEM GLO-30 en una malla UTM.

    python3 relieve.py                 → descarga (una vez) y prepara la malla

Relieve: Copernicus DEM GLO-30, teselas N27 a N29, E082 a E084. © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
2014-2018, proporcionado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
"""
import os
import urllib.request

import numpy as np
from numba import njit

F32 = np.float32
AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('DH_CACHE', os.path.join(AQUI, '..', 'cache'))
TESELAS = ('N28_00_E083', 'N28_00_E084', 'N28_00_E082', 'N29_00_E083', 'N27_00_E083', 'N27_00_E084', 'N29_00_E084')
EPSG = 32644                                              # UTM 44N
PASO = 40.0
X0, Y0, X1, Y1 = 690000.0, 3080000.0, 850000.0, 3240000.0
NX, NY = int((X1 - X0) / PASO), int((Y1 - Y0) / PASO)
R_EF = 6371000.0 / (1 - 0.13)                             # curvatura con refracción

# sitios en longitud y latitud; las alturas son las de la web
SITIOS = {'cima': (83.48944, 28.69806, 8167), 'tukuche': (83.5578, 28.7450, 6920), 'nilgiri': (83.7439, 28.6894, 7061), 'annapurna': (83.8267, 28.5961, 8091),
          'dh2': (83.3875, 28.7633, 7751), 'collado': (83.5292, 28.7103, 5850), 'base': (83.502, 28.746, 4700), 'larjung': (83.620, 28.690, 2550)}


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
    for k, c in SITIOS.items():
        x, y = utm(*c[:2])
        j, i = int((x - X0) / PASO), int((Y1 - y) / PASO)
        w = z[i - 6:i + 7, j - 6:j + 7]
        q = np.unravel_index(w.argmax(), w.shape)
        print(f'{k:9s} utm {x:.0f} {y:.0f} · {z[i, j]:.0f} m en el punto; máximo cerca {w.max():.0f} m en ({(q[1]-6)*PASO:+.0f} E, {(6-q[0])*PASO:+.0f} N)')
