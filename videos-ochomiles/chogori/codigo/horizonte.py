"""horizonte.py — lo que se ve desde el Haramukh (Cachemira) mirando al Karakórum, a más de doscientos kilómetros. Copernicus DEM.

Una panorámica por rayos: para cada rumbo se avanza hasta 260 km y se apunta qué ladera asoma por encima de lo anterior.
Cuenta la curvatura de la Tierra y la refracción: por eso el K2, con 8 611 m, es solo un diente.
"""
import os
import urllib.request

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('CHOGORI_CACHE', os.path.join(AQUI, '..', 'cache'))
OJO = (74.9000, 34.4050)
R_EF = 6371000.0 / (1 - 0.13)
K2, K1 = (76.5133, 35.8815), (76.3056, 35.6419)              # K1 = Masherbrum


def tesela(la, lo):
    n = f'Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM'
    f = os.path.join(CACHE, n + '.tif')
    if not os.path.exists(f):
        urllib.request.urlretrieve(f'https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif', f + '.part')
        os.replace(f + '.part', f)
    import rasterio
    with rasterio.open(f) as d:
        return d.read(1)


def rumbo(lon, lat):
    """rumbo (grados) y distancia (m) desde el Haramukh, sobre la esfera"""
    a, b, l = np.radians(OJO[1]), np.radians(lat), np.radians(np.asarray(lon) - OJO[0])
    az = np.degrees(np.arctan2(np.sin(l) * np.cos(b), np.cos(a) * np.sin(b) - np.sin(a) * np.cos(b) * np.cos(l)))
    return az, 6371000 * np.arccos(np.clip(np.sin(a) * np.sin(b) + np.cos(a) * np.cos(b) * np.cos(l), -1, 1))


def panorama(az0=26.0, az1=58.0, n=3200, ele=(-3.2, 1.4), alto=2300, sube=40.0):
    """→ dict(D: distancia, Z: altura, P: pendiente hacia el sol) en una rejilla rumbo × elevación, y lo que mide cada cosa"""
    f = os.path.join(CACHE, 'horizonte.npz')
    if os.path.exists(f):
        z = np.load(f)
        return {k: z[k] for k in z.files}
    T = {(la, lo): tesela(la, lo) for la in (34, 35) for lo in (74, 75, 76)}
    M = np.vstack([np.hstack([T[la, lo] for lo in (74, 75, 76)]) for la in (35, 34)]).astype(np.float32)   # 34..36 N, 74..77 E
    H, W = M.shape

    def alt(lon, lat):
        x, y = (lon - 74) / 3 * W - .5, (36 - lat) / 2 * H - .5
        ok = (x > 0) & (x < W - 2) & (y > 0) & (y < H - 2)
        i, j = np.clip(x.astype(int), 0, W - 2), np.clip(y.astype(int), 0, H - 2)
        a, b = x - i, y - j
        z = (M[j, i] * (1 - a) + M[j, i + 1] * a) * (1 - b) + (M[j + 1, i] * (1 - a) + M[j + 1, i + 1] * a) * b
        return np.where(ok, z, -500)
    x, y = (OJO[0] - 74) / 3 * W, (36 - OJO[1]) / 2 * H
    v = M[int(y) - 60:int(y) + 60, int(x) - 60:int(x) + 60]
    j, i = np.unravel_index(v.argmax(), v.shape)
    ojo = (74 + (int(x) - 60 + i + .5) / W * 3, 36 - (int(y) - 60 + j + .5) / H * 2)                            # la cima, donde esté en el modelo
    h = float(v.max()) + sube
    az = np.radians(np.linspace(az0, az1, n))
    la0 = np.radians(ojo[1])
    D, Z, Q = np.zeros((alto, n), np.float32), np.zeros((alto, n), np.float32), np.zeros((alto, n), np.float32)
    top = np.full(n, alto, int)                                                                                  # fila más alta pintada
    fila = lambda e: (ele[1] - e) / (ele[1] - ele[0]) * alto
    d, zant = 1500.0, None
    while d < 262000:
        c = d / 6371000
        lat = np.arcsin(np.sin(la0) * np.cos(c) + np.cos(la0) * np.sin(c) * np.cos(az))
        lon = np.radians(ojo[0]) + np.arctan2(np.sin(az) * np.sin(c) * np.cos(la0), np.cos(c) - np.sin(la0) * np.sin(lat))
        z = alt(np.degrees(lon), np.degrees(lat))
        e = np.degrees(np.arctan2(z - d * d / (2 * R_EF) - h, d))
        y = np.clip(np.ceil(fila(e)), 0, alto).astype(int)
        if zant is not None:
            p = np.gradient(blur1(z, 2)) / (d * (az[1] - az[0]))                                                  # inclinación de izquierda a derecha
            for i in np.flatnonzero(y < top):
                D[y[i]:top[i], i], Z[y[i]:top[i], i], Q[y[i]:top[i], i] = d, z[i], p[i]
            top = np.minimum(top, y)
        zant = z
        d += max(30.0, d * 0.0011)
    out = dict(D=D, Z=Z, Q=Q, az=np.array((az0, az1)), ele=np.array(ele), h=np.array(h), ojo=np.array(ojo))
    np.savez(f, **out)
    return out


def blur1(x, s):
    k = np.exp(-np.arange(-4 * s, 4 * s + 1) ** 2 / (2 * s * s))
    return np.convolve(x, k / k.sum(), 'same')


if __name__ == '__main__':
    import sys

    import cv2
    p = panorama()
    D, az, el = p['D'], p['az'], p['ele']
    print('ojo', p['ojo'], 'a', float(p['h']), 'm')
    k = np.exp(-D / 70000)
    im = np.where(D[..., None] > 0, (1 - k)[..., None] * np.array((190, 170, 150)) + k[..., None] * np.array((60, 45, 35)) * (1 + .5 * np.clip(p['Q'], -1, 1))[..., None], (215, 200, 185)).astype(np.uint8)
    for n, q in (('K1', K1), ('K2', K2)):
        a, d = rumbo(*q)
        x = int((a - az[0]) / (az[1] - az[0]) * im.shape[1])
        col = D[:, x - 12:x + 12]
        print(n, 'rumbo', round(float(a), 2), 'distancia', round(d / 1000, 1), 'km · se ve su ladera:', bool((np.abs(col - d) < 4000).any()), int((np.abs(col - d) < 4000).any(1).sum()), 'filas')
        cv2.line(im, (x, 500), (x, 560), (40, 90, 230), 3)
    cv2.imwrite(sys.argv[1], im[380:1300])
