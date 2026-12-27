"""relieve.py — el macizo del Shishapangma y la meseta hasta el Paiku Tso, en tres mallas UTM encajadas.

    python3 relieve.py             → descarga (una vez) el relieve y el color de satélite y prepara las mallas

  · fina, 6 m: el macizo (24 × 24 km), con los canales y espolones que un relieve de 30 m no ve, esculpidos por la caída real de cada ladera.
    Es detalle inventado sobre una forma verdadera: cimas, aristas y valles no cambian de sitio.
  · media, 20 m: del pie de la cara sur al lago (80 × 94 km).
  · gruesa, 90 m: de Langtang al Everest, para los horizontes.

Relieve: Copernicus DEM GLO-30, teselas N27 a N29, E084 a E087. © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, proporcionado en
el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados. A 30 m las cimas salen rebajadas (y la central, más alta que la
principal): se llevan a la altura de la web.
Color: Sentinel-2 L2A, tesela 45RUM, 26 de noviembre de 2022. Contiene datos modificados de Copernicus Sentinel 2022.
"""
import concurrent.futures as cf
import os
import urllib.request

import cv2
import numpy as np
from numba import njit, prange

from base import F32, blur, smooth

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('SH_CACHE', os.path.join(AQUI, '..', 'cache'))
DEM = os.environ.get('SH_DEM', CACHE)
TESELAS = [f'N{n}_00_E{e:03d}' for n in (27, 28, 29) for e in (84, 85, 86, 87)]
EPSG = 32645                                              # UTM 45N
R_EF = 6371000.0 / (1 - 0.13)                             # curvatura con refracción
S2 = 'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/45/R/UM/2022/11/S2B_45RUM_20221126_0_L2A/%s.tif'
#            x0, y0, x1, y1, paso
MALLAS = dict(fina=(367800.0, 3124800.0, 391800.0, 3148800.0, 6.0), media=(330000.0, 3112000.0, 410000.0, 3206000.0, 20.0), gruesa=(206000.0, 3000000.0, 590000.0, 3310000.0, 90.0))

# latitud y longitud del punto más alto del relieve; las alturas, las de la web
CIMAS = {'principal': (28.3522, 85.7814, 8027), 'central': (28.3556, 85.7778, 8008), 'molamenqing': (28.3564, 85.8086, 7703), 'porong': (28.3897, 85.7211, 7292)}


def utm(lat, lon):
    from rasterio.warp import transform
    x, y = transform('EPSG:4326', f'EPSG:{EPSG}', [float(lon)], [float(lat)])
    return x[0], y[0]


def geo(x, y):
    from rasterio.warp import transform
    lo, la = transform(f'EPSG:{EPSG}', 'EPSG:4326', [float(x)], [float(y)])
    return la[0], lo[0]


def ejes(cual):
    x0, y0, x1, y1, p = MALLAS[cual]
    nx, ny = int(round((x1 - x0) / p)), int(round((y1 - y0) / p))
    return x0 + (np.arange(nx) + .5) * p, y1 - (np.arange(ny) + .5) * p


def _trae(t):
    n = f'Copernicus_DSM_COG_10_{t}_00_DEM'
    g = os.path.join(DEM, n + '.tif')
    if not os.path.exists(g):
        os.makedirs(DEM, exist_ok=True)
        print('descargando', n, flush=True)
        urllib.request.urlretrieve(f'https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif', g + '.part')
        os.replace(g + '.part', g)
    return g


def _crudo(cual):
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_bounds
    from rasterio.warp import reproject
    x0, y0, x1, y1, p = MALLAS[cual]
    nx, ny = int(round((x1 - x0) / p)), int(round((y1 - y0) / p))
    z = np.full((ny, nx), np.nan, F32)
    for t in TESELAS:
        with rasterio.open(_trae(t)) as d:
            a = np.full((ny, nx), np.nan, F32)
            reproject(rasterio.band(d, 1), a, dst_transform=from_bounds(x0, y0, x1, y1, nx, ny), dst_crs=f'EPSG:{EPSG}', dst_nodata=np.nan, resampling=Resampling.cubic_spline if p < 60 else Resampling.average, num_threads=4)
        z = np.where(np.isfinite(z), z, a)
    return np.where(np.isfinite(z), z, np.nanmin(z)).astype(F32)


def _cimas(z, cual):
    """cada cima, a su altura: un abultamiento más agudo que una campana"""
    x, y = ejes(cual)
    p = MALLAS[cual][4]
    for n, (la, lo, h) in CIMAS.items():
        u, v = utm(la, lo)
        j, i = int((u - x[0]) / p + .5), int((y[0] - v) / p + .5)
        r = max(2, int(110 / p))
        if not (r < i < z.shape[0] - r and r < j < z.shape[1] - r):
            continue
        q = z[i - r:i + r + 1, j - r:j + r + 1]
        a, b = np.unravel_index(q.argmax(), q.shape)
        i, j = i - r + a, j - r + b
        dz = h - float(z[i, j])
        s = max(150.0, 1.25 * abs(dz)) if n != 'molamenqing' else 260.0
        k = int(4 * s / p)
        i0, i1, j0, j1 = max(i - k, 0), min(i + k + 1, z.shape[0]), max(j - k, 0), min(j + k + 1, z.shape[1])
        yy, xx = np.mgrid[i0:i1, j0:j1]
        d = np.hypot(yy - i, xx - j) * p
        z[i0:i1, j0:j1] += (dz * np.exp(-(d / s) ** 1.2)).astype(F32)
    return z


def satelite(cual):
    f = os.path.join(CACHE, f's2_{cual}.npz')
    if not os.path.exists(f):
        os.environ['GDAL_DISABLE_READDIR_ON_OPEN'] = 'EMPTY_DIR'
        import rasterio
        from rasterio.enums import Resampling
        from rasterio.windows import from_bounds
        x0, y0, x1, y1, p = MALLAS[cual]
        nx, ny = int(round((x1 - x0) / p)), int(round((y1 - y0) / p))

        def lee(b):
            with rasterio.open('/vsicurl/' + S2 % b) as d:
                return b, d.read(1, window=from_bounds(x0, y0, x1, y1, d.transform), out_shape=(ny, nx), resampling=Resampling.bilinear if p < 10 else Resampling.average, boundless=True, fill_value=0)
        with cf.ThreadPoolExecutor(5) as ex:
            r = dict(ex.map(lee, ('B02', 'B03', 'B04', 'B08', 'B11')))
        np.savez(f, **r)
    d = np.load(f)
    return {k: d[k].astype(F32) / 10000 for k in d.files}


@njit(parallel=True, fastmath=True, cache=True)
def lic(n, vx, vy, L):
    """promedia el ruido a lo largo de la caída de la ladera: de ahí salen los canales"""
    H, W = n.shape
    o = np.zeros_like(n)
    for i in prange(H):
        for j in range(W):
            s, p = n[i, j], 1.0
            for sg in (-1.0, 1.0):
                x, y = float(j), float(i)
                for k in range(1, L + 1):
                    a, b = int(y), int(x)
                    x += sg * vx[a, b]
                    y += sg * vy[a, b]
                    if x < 0 or y < 0 or x >= W - 1 or y >= H - 1:
                        break
                    w = 1.0 - k / (L + 1.0)
                    s += w * n[int(y), int(x)]
                    p += w
            o[i, j] = s / p
    return o


def norma(a):
    return (a - a.mean()) / (a.std() + 1e-9)


def _hace(cual):
    f = os.path.join(CACHE, f'malla_{cual}.npz')
    if os.path.exists(f):
        d = np.load(f)
        return {k: d[k] for k in d.files}
    os.makedirs(CACHE, exist_ok=True)
    p = MALLAS[cual][4]
    z = _crudo(cual)
    if cual == 'gruesa':
        z = _cimas(z, cual)
        np.savez(f, z=z)
        return dict(z=z)
    u = 6.0 / p                                                                # los desenfoques se piensan en celdas de 6 m
    za, zb = blur(z, 3.2 * u), blur(z, 9.0 * u)
    gy, gx = np.gradient(zb, p)
    quieto = smooth(.95, .40, np.hypot(gx, gy)) * smooth(26, 8, blur(np.abs(z - zb), 9.0 * u))
    lago = blur((np.abs(z - blur(z, 2.5)) < .02).astype(F32), 2) > .9             # el agua es plana de verdad
    z = za + (zb - za) * quieto
    z = z + (.80 * (z - blur(z, 6.0 * u)) + .30 * (z - blur(z, 14.0 * u))) * (1 - quieto)
    z = _cimas(z.astype(F32), cual)
    zs = blur(z, 6.0 * u)
    gy, gx = np.gradient(zs, p)
    pe = np.hypot(gx, gy)
    vx, vy = (-gx / (pe + 1e-4)).astype(F32), (-gy / (pe + 1e-4)).astype(F32)
    b = satelite(cual)
    vis = (b['B02'] + b['B03'] + b['B04']) / 3
    ndsi = (b['B03'] - b['B11']) / (b['B03'] + b['B11'] + 1e-4)
    nieve = smooth(.25, .55, ndsi) * smooth(.08, .20, vis + .12 * smooth(5300, 6300, z))
    ndvi = (b['B08'] - b['B04']) / (b['B08'] + b['B04'] + 1e-4)
    lv = np.log(vis + .03)
    brillo = np.clip(lv - blur(lv, 14.0 * u), -1, 1)
    tin = np.stack([b['B04'], b['B03'], b['B02']], -1) / (vis[..., None] + .01)
    r = np.random.default_rng(1964)
    esc = ((9.0, 70, 26.0, .45, 1.1), (3.6, 46, 11.0, .50, 1.2), (1.5, 30, 4.4, .6, 1.3)) if cual == 'fina' else ((3.4, 30, 30.0, .5, 1.15), (1.5, 18, 13.0, .55, 1.2))
    det = np.zeros_like(z)
    for sg, L, am, lo, hi in esc:
        q = 1 - np.abs(norma(lic(norma(blur(r.standard_normal(z.shape, F32), sg)), vx, vy, L))) * 1.15
        det += am * smooth(lo, hi, pe) * q
    if cual == 'fina':
        rug = norma(blur(r.standard_normal(z.shape, F32), 1.2)) * 1.2 + norma(blur(r.standard_normal(z.shape, F32), 3.0)) * 2.4
        det += rug * np.clip(1 - nieve, 0, 1) * smooth(.25, .8, pe)
        det += 15.0 * np.clip(brillo, -.8, .8) * smooth(.5, 1.0, pe)
        x, y = ejes(cual)
        XX, YY = np.meshgrid(x, y)
        for la, lo_, h in CIMAS.values():                                        # las puntas no las mueve el cincel
            a, c = utm(la, lo_)
            det *= 1 - .8 * np.exp(-(np.hypot(XX - a, YY - c) / 70.0) ** 2)
    z = np.where(lago, z, z + det).astype(F32)
    z = _cimas(z, cual)
    veta = .6 * norma(lic(blur(r.standard_normal(z.shape, F32), .8), vx, vy, 14)) + .4 * norma(lic(blur(r.standard_normal(z.shape, F32), 1.8), vx, vy, 26))
    ao = np.clip((blur(z, 14.0 * u) - z) / 170, 0, 1) * .6 + np.clip((blur(z, 4.0 * u) - z) / (34 if cual == 'fina' else 60), 0, 1) * .6
    o = dict(z=z, nieve=nieve, ndvi=ndvi, vis=vis, brillo=brillo, veta=veta, pe=pe, vx=vx, vy=vy, ao=np.clip(ao, 0, 1), lago=lago.astype(np.uint8), tin=np.clip(blur(tin, 9.0 * u), .3, 2.2).astype(np.float16))
    o = {k: v.astype(F32) if v.dtype == np.float64 else v for k, v in o.items()}
    np.savez(f, **o)
    return o


_M = {}


def malla(cual):
    if cual not in _M:
        _M[cual] = _hace(cual)
    return _M[cual]


if __name__ == '__main__':
    import sys
    for c in sys.argv[1:] or ('gruesa', 'media', 'fina'):
        m = malla(c)
        print(c, m['z'].shape, round(float(m['z'].min())), '–', round(float(m['z'].max())), flush=True)
        x, y = ejes(c)
        p = MALLAS[c][4]
        for n, (la, lo, h) in CIMAS.items():
            u, v = utm(la, lo)
            j, i = int((u - x[0]) / p + .5), int((y[0] - v) / p + .5)
            r = int(300 / p) + 1
            if r < i < m['z'].shape[0] - r and r < j < m['z'].shape[1] - r:
                w = m['z'][i - r:i + r + 1, j - r:j + r + 1]
                print('  ', n, h, 'máximo cerca', round(float(w.max()), 1))
