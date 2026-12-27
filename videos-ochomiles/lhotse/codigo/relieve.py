"""relieve.py — el Lhotse real y lo que lo rodea, en dos mallas UTM.

    python3 relieve.py                 → descarga (una vez) y prepara las dos

La gruesa (40 m) sirve para las sierras del fondo. La fina (5 m) mezcla dos relieves: el de Pléiades, a 4 m, en la cara oeste, el corredor y el
valle; y Copernicus GLO-30 en la cara sur y el Lhotse Shar, que Pléiades no llegó a ver. Las dos se llevan a la misma cota antes de coserlas.

Relieve fino: Berthier, E. (2022), modelo Pléiades del 23 de marzo de 2017, Khumbu, doi:10.5281/zenodo.6979691 (CC BY 4.0).
Relieve de 30 m: Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018,
facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
"""
import os
import urllib.request

import cv2
import numpy as np
from numba import njit

F32 = np.float32
AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.abspath(os.environ.get('LHOTSE_CACHE', os.path.join(AQUI, '..', 'cache')))
TESELAS = ('N27_00_E086', 'N27_00_E087', 'N28_00_E086', 'N28_00_E087')
PLEIADES = ('Khumbu_2017-03-23_DEM_4m.tif', 'https://zenodo.org/api/records/6979691/files/Khumbu_2017-03-23_DEM_4m.tif/content')
EPSG = 32645                                              # UTM 45N
PASO = 40.0                                               # la malla gruesa
X0, Y0, X1, Y1 = 408000.0, 3044000.0, 560000.0, 3142000.0
NX, NY = int((X1 - X0) / PASO), int((Y1 - Y0) / PASO)
P = 5.0                                                   # la fina
FX0, FY0, FX1, FY1 = 484500.0, 3084000.0, 501500.0, 3098500.0
FNX, FNY = int((FX1 - FX0) / P), int((FY1 - FY0) / P)
R_EF = 6371000.0 / (1 - 0.13)                             # curvatura con refracción

# longitud, latitud y altura. Las del Lhotse, el Lhotse Medio, el Lhotse Shar y el Collado Sur son las de la web
CIMAS = dict(lhotse=(86.93330, 27.96175, 8516), medio=(86.93830, 27.96060, 8414), shar=(86.94360, 27.95800, 8383), everest=(86.92500, 27.98810, 8849), nuptse=(86.88860, 27.96600, 7861), collado=(86.92930, 27.97340, 7906))


def utm(lon, lat):
    from rasterio.warp import transform
    x, y = transform('EPSG:4326', f'EPSG:{EPSG}', np.atleast_1d(np.asarray(lon, float)).tolist(), np.atleast_1d(np.asarray(lat, float)).tolist())
    return (x[0], y[0]) if np.ndim(lon) == 0 else (np.array(x), np.array(y))


def geo(x, y):
    from rasterio.warp import transform
    lo, la = transform(f'EPSG:{EPSG}', 'EPSG:4326', [float(x)], [float(y)])
    return lo[0], la[0]


def _baja(url, f):
    if not os.path.exists(f):
        os.makedirs(CACHE, exist_ok=True)
        print('descargando', os.path.basename(f), flush=True)
        urllib.request.urlretrieve(url, f + '.part')
        os.replace(f + '.part', f)
    return f


def _lleva(f, x0, y0, x1, y1, nx, ny, como, nada=None):
    import rasterio
    from rasterio.transform import from_bounds
    from rasterio.warp import reproject
    with rasterio.open(f) as d:
        a = np.full((ny, nx), np.nan, F32)
        reproject(rasterio.band(d, 1), a, src_nodata=nada, dst_transform=from_bounds(x0, y0, x1, y1, nx, ny), dst_crs=f'EPSG:{EPSG}', dst_nodata=np.nan, resampling=como)
    return a


def _copernicus(*caja):
    from rasterio.enums import Resampling
    z = None
    for t in TESELAS:
        n = f'Copernicus_DSM_COG_10_{t}_00_DEM'
        a = _lleva(_baja(f'https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif', os.path.join(CACHE, n + '.tif')), *caja, Resampling.cubic_spline)
        z = a if z is None else np.where(np.isfinite(z), z, a)
    return z


def malla():
    """la gruesa"""
    f = os.path.join(CACHE, 'malla.npy')
    if not os.path.exists(f):
        z = _copernicus(X0, Y0, X1, Y1, NX, NY)
        np.save(f, np.where(np.isfinite(z), z, np.nanmin(z)).astype(F32))
    return np.load(f)


def fina():
    """→ z (m), w (0..1: cuánto viene de Pléiades)"""
    f = os.path.join(CACHE, 'fina.npz')
    if os.path.exists(f):
        d = np.load(f)
        return d['z'], d['w']
    from rasterio.enums import Resampling
    caja = (FX0, FY0, FX1, FY1, FNX, FNY)
    g = _copernicus(*caja)
    a = _lleva(_baja(PLEIADES[1], os.path.join(CACHE, PLEIADES[0])), *caja, Resampling.bilinear, -9999)
    ok = np.isfinite(a)
    # los picos sueltos que la correlación de las fotos deja en las sombras no son montaña
    m = cv2.medianBlur(np.where(ok, a, g).astype(F32), 5)
    ok &= np.abs(np.where(ok, a, m) - m) < 14
    # las dos alturas se comparan donde el suelo es suave: la diferencia no es error, es el cero desde el que mide cada una
    gy, gx = np.gradient(cv2.GaussianBlur(g, (0, 0), 6), P)
    q = ok & (np.hypot(gx, gy) < .35)
    d = (g - a)[q]
    des = float(np.median(d[np.abs(d - np.median(d)) < 25]))
    ok &= np.abs(a + des - g) < 220
    ok = cv2.morphologyEx(ok.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    cerr = cv2.morphologyEx(ok, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))                # los agujeros pequeños se rellenan desde sus bordes
    w = np.clip(cv2.distanceTransform(cerr, cv2.DIST_L2, 5) * P / 110.0, 0, 1)
    w = w * w * (3 - 2 * w)
    falta = (np.where(ok, a + des - g, 0)).astype(F32)
    k = cv2.GaussianBlur(ok.astype(F32), (0, 0), 7) + 1e-4
    rel = cv2.GaussianBlur(falta, (0, 0), 7) / k
    z = g + np.where(ok, falta, rel) * w
    print(f'Pléiades cubre el {ok.mean() * 100:.0f} % · su cero está {des:+.1f} m más abajo')
    np.savez(f, z=z.astype(F32), w=w.astype(F32))
    return z.astype(F32), w.astype(F32)


_VIVA = []


def malla_viva():
    if not _VIVA:
        _VIVA.append(malla())
    return _VIVA[0]


@njit(fastmath=True, inline='always')
def _z(a, x, y):
    """altura bilineal en la malla gruesa"""
    j, i = (x - X0) / PASO - 0.5, (Y1 - y) / PASO - 0.5
    if j < 0 or i < 0 or j > a.shape[1] - 2 or i > a.shape[0] - 2:
        return -1e4
    q, p = int(j), int(i)
    u, v = j - q, i - p
    return (a[p, q] * (1 - u) + a[p, q + 1] * u) * (1 - v) + (a[p + 1, q] * (1 - u) + a[p + 1, q + 1] * u) * v


if __name__ == '__main__':
    z = malla()
    print('gruesa', z.shape, f'{z.min():.0f}–{z.max():.0f} m')
    z, w = fina()
    print('fina', z.shape, f'{z.min():.0f}–{z.max():.0f} m')
    for k, (lo, la, h) in CIMAS.items():
        x, y = utm(lo, la)
        j, i = int((x - FX0) / P), int((FY1 - y) / P)
        v = z[i - 24:i + 25, j - 24:j + 25]
        p, q = np.unravel_index((v.argmin() if k == 'collado' else v.argmax()), v.shape)
        print(f'{k:8s} {z[i, j]:6.0f} m en el punto; {v.max():6.0f} a {np.hypot(p - 24, q - 24) * P:3.0f} m ({(q - 24) * P:+.0f} E, {(24 - p) * P:+.0f} N) · oficial {h} · Pléiades {w[i, j]:.2f}')
