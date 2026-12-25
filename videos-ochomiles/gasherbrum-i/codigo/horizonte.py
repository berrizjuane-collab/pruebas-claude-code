"""horizonte.py — el Karakórum de verdad, visto desde más de 200 km: lo que cabe en siete grados de horizonte, sin exagerar la altura.

El punto de mira es el Haramukh (34,40° N 74,90° E, 5142 m), en Cachemira. Relieve: Copernicus DEM GLO-30, con curvatura y refracción.
    python horizonte.py      mide el rumbo, la distancia y la altura aparente de cada cima y guarda una prueba
"""
import os

import cv2
import numpy as np

from relieve import CACHE, R_EF

F32 = np.float32
OJO = (34.4022, 74.9003, 5142.0)
GRADO = 90.0                                                                       # píxeles por grado, a 1920
X_K2, Y0 = 1236.0, 366.0                                                           # dónde cae el K2 y dónde la horizontal
#        nombre: longitud, latitud, altura — en el orden en que los numeró
KAS = dict(K1=(76.3056, 35.6406, 7821), K2=(76.5133, 35.8825, 8611), K3=(76.6164, 35.7606, 7925), K4=(76.6533, 35.7583, 8035), K5=(76.6964, 35.7244, 8080))


def rumbo(lon, lat):
    a, b = np.radians(OJO[0]), np.radians(lat)
    d = np.radians(lon - OJO[1])
    y, x = np.sin(d) * np.cos(b), np.cos(a) * np.sin(b) - np.sin(a) * np.cos(b) * np.cos(d)
    c = np.arccos(np.sin(a) * np.sin(b) + np.cos(a) * np.cos(b) * np.cos(d))
    return np.degrees(np.arctan2(y, x)), 6371000 * c


AZ_K2 = rumbo(*KAS['K2'][:2])[0]


def a_pixel(az, ang, esc=1.0):
    return (X_K2 + (az - AZ_K2) * GRADO) * esc, (Y0 - ang * GRADO) * esc


def altura(lat, lon):
    import rasterio
    z = np.full(lat.shape, np.nan, F32)
    for n in (35, 36):
        for e in (75, 76, 77):
            q = (lat >= n) & (lat < n + 1) & (lon >= e) & (lon < e + 1)
            f = os.path.join(CACHE, f'Copernicus_DSM_COG_10_N{n}_00_E{e:03d}_00_DEM.tif')
            if q.any() and os.path.exists(f):
                with rasterio.open(f) as d:
                    a = d.read(1)
                    c, r = ~d.transform * (lon[q], lat[q])
                from scipy.ndimage import map_coordinates
                z[q] = map_coordinates(a, [np.asarray(r) - .5, np.asarray(c) - .5], order=1, mode='nearest', output=F32)
    return z


def vista(nom, ojo, az0, x0, y0, grado, d0, d1, paso, sol, W=1920, H=1080):
    """panorama de rayos desde `ojo` (lat, lon, altura): az0 cae en la columna x0 y la horizontal en la fila y0 (a 1920).
    → D (km, 0 = cielo), luz 0..1 y altura, por píxel. sol: (derecha, hacia nosotros, arriba)"""
    f = os.path.join(CACHE, f'{nom}_{W}.npz')
    firma = repr((ojo, az0, x0, y0, grado, d0, d1, paso, sol))
    if os.path.exists(f):
        d = np.load(f)
        if 'firma' in d and str(d['firma']) == firma:
            return d['D'], d['L'], d['Z']
    k, SX = W / 1920, 3
    n = W * SX
    az = az0 + ((np.arange(n) + .5) / SX / k - x0) / grado
    ds = np.arange(d0, d1, paso)
    Dq, Lq, Zq = (np.zeros((H, n), F32) for _ in range(3))
    an = (y0 - (np.arange(H) + .5) / k) / grado
    s = np.array(sol, float)
    s /= np.linalg.norm(s)
    for a in range(0, n, 480):                                                       # a trozos, que son muchos rayos
        q = slice(max(a - 2, 0), min(a + 482, n))
        A, Dd = np.meshgrid(np.radians(az[q]), ds)
        la0, c = np.radians(ojo[0]), Dd / 6371000
        la = np.arcsin(np.sin(la0) * np.cos(c) + np.cos(la0) * np.sin(c) * np.cos(A))
        lo = np.radians(ojo[1]) + np.arctan2(np.sin(A) * np.sin(c) * np.cos(la0), np.cos(c) - np.sin(la0) * np.sin(la))
        z = altura(np.degrees(la), np.degrees(lo))
        z = np.where(np.isfinite(z), z, 0)
        ang = np.degrees((z - ojo[2] - Dd ** 2 / (2 * R_EF)) / Dd)
        mx = np.maximum.accumulate(ang, 0)
        zr = np.gradient(z, paso, axis=0)
        zt = np.gradient(z, axis=1) / (np.radians(1 / (grado * k * SX)) * Dd)
        lz = np.clip((-zt * s[0] + zr * s[1] + s[2]) / np.sqrt(1 + zr ** 2 + zt ** 2), 0, 1)
        for j in range(a, min(a + 480, n)):
            jj = j - q.start
            i = np.searchsorted(mx[:, jj], an)
            v = i < len(ds)
            Dq[v, j], Lq[v, j], Zq[v, j] = ds[i[v]] / 1000, lz[i[v], jj], z[i[v], jj]
    D = np.median(Dq.reshape(H, W, SX), -1)
    L, Z = (cv2.resize(q, (W, H), interpolation=cv2.INTER_AREA) for q in (Lq, Zq))
    np.savez_compressed(f, D=D, L=L, Z=Z, firma=firma)
    return D, L, Z


def tira(W=1920, H=1080):
    """el Karakórum desde el Haramukh"""
    return vista('horizonte', OJO, AZ_K2, X_K2, Y0, GRADO, 105e3, 262e3, 55.0, (-.80, .30, .52), W, H)


CIMA = (35.7244, 76.6964, 8082.0)


def cumbre(W=1920, H=1080, sol=(-.8, .3, .5), nom='cumbre'):
    """lo que se ve desde la cima del G I hacia el suroeste: el Masherbrum, el Chogolisa y las sierras del Baltoro"""
    return vista(nom, CIMA, 236.0, 960.0, 556.0, 34.0, 5e3, 84e3, 26.0, sol, W, H)


if __name__ == '__main__':
    D, L, Z = tira()
    for n, (lo, la, h) in KAS.items():
        a, d = rumbo(lo, la)
        x, y = a_pixel(a, np.degrees((h - OJO[2] - d ** 2 / (2 * R_EF)) / d))
        col = np.flatnonzero(D[:, int(x)] > 0)
        print(f'{n}: rumbo {a:.2f}°, a {d / 1000:.0f} km → ({x:.0f}, {y:.0f}) px; lo más alto del relieve en esa columna: {col.min()} px, a {D[col.min(), int(x)]:.0f} km')
    im = np.where(D > 0, 235 - (D - 105) / 157 * -0 - 150 * np.clip((262 - D) / 157, 0, 1) + 60 * (L - .5), 250)
    cv2.imwrite(os.path.join(CACHE, '..', 'salida', 'horizonte.jpg'), np.clip(im, 0, 255)[300:560])
