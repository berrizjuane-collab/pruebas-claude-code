"""datos.py — descarga los datos abiertos que hacen falta (una sola vez) y los deja en cache/.

  · Relieve:  Copernicus DEM GLO-30, tesela N35 E074 (AWS Open Data).
              © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, proporcionado en el
              marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
  · Color:    Sentinel-2 L2A, tesela 43SDV, 9 de julio de 2021 (0,1 % de nubes, sol a 70°).
              Contiene datos modificados de Copernicus Sentinel 2021.

Uso:  python3 datos.py
"""
import concurrent.futures as cf
import os
import urllib.request

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('NANGA_CACHE', os.path.join(AQUI, '..', 'cache'))

DEM_URL = ('https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N35_00_E074_00_DEM/'
           'Copernicus_DSM_COG_10_N35_00_E074_00_DEM.tif')
S2 = 'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/43/S/DV/2021/7/S2B_43SDV_20210709_1_L2A/'
BANDAS = ('B02', 'B03', 'B04', 'B08', 'B11')

# ventana de trabajo en UTM 43N (EPSG:32643), metros: 34 × 30 km a 10 m por píxel
X0, Y0, X1, Y1 = 448000, 3891000, 482000, 3921000
NX, NY = 3400, 3000


def dem():
    f = os.path.join(CACHE, 'dem_n35_e074.tif')
    if not os.path.exists(f):
        os.makedirs(CACHE, exist_ok=True)
        print('descargando Copernicus DEM…')
        urllib.request.urlretrieve(DEM_URL, f + '.part')
        os.replace(f + '.part', f)
    return f


def sentinel():
    f = os.path.join(CACHE, 's2_20210709.npz')
    if not os.path.exists(f):
        os.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN', 'EMPTY_DIR')
        os.environ.setdefault('GDAL_HTTP_MAX_RETRY', '4')
        import rasterio
        from rasterio.enums import Resampling
        from rasterio.windows import from_bounds
        print('descargando Sentinel-2 (solo la ventana del macizo)…')

        def lee(b):
            with rasterio.open('/vsicurl/' + S2 + b + '.tif') as d:
                w = from_bounds(X0, Y0, X1, Y1, d.transform)
                return b, d.read(1, window=w, out_shape=(NY, NX), resampling=Resampling.bilinear)
        with cf.ThreadPoolExecutor(5) as ex:
            np.savez_compressed(f, bounds=np.array((X0, Y0, X1, Y1)), **dict(ex.map(lee, BANDAS)))
    return f


if __name__ == '__main__':
    print(dem())
    print(sentinel())
