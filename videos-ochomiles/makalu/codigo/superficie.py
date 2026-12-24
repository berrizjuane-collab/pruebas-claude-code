"""superficie.py — la piel del macizo: malla de 6 m con canales esculpidos y el color real del satélite.

Relieve: Copernicus DEM GLO-30 (ver relieve.py). El DEM tiene 30 m y sale liso como una sábana: aquí se le añaden,
siguiendo la caída real de cada ladera, los canales y espolones que esa resolución no ve. Es detalle inventado
sobre una forma verdadera; las cimas, aristas y valles no se mueven de sitio.
La pirámide cimera: el radar falla en paredes tan empinadas y deja la cima 240 m por debajo de la altura que da la web
(8 485 m). Se le devuelve con un cono ancho, para que siga siendo una pirámide y no un cuerno.
Color: Sentinel-2 L2A, tesela 45RWL, 18 de diciembre de 2022. Contiene datos modificados de Copernicus Sentinel 2022.
"""
import concurrent.futures as cf
import os

import cv2
import numpy as np
from numba import njit, prange

import relieve as R
from base import F32, blur, smooth

S2 = 'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/45/R/WL/2022/12/S2A_45RWL_20221218_0_L2A/'
P = 6.0
X0, Y0, X1, Y1 = 500010.0, 3076002.0, 516000.0, 3094002.0
NX, NY = int((X1 - X0) / P), int((Y1 - Y0) / P)


CIMAS = list(R.LUGARES.values())


def satelite():
    f = os.path.join(R.CACHE, 's2_20221218.npz')
    if not os.path.exists(f):
        os.environ['GDAL_DISABLE_READDIR_ON_OPEN'] = 'EMPTY_DIR'
        import rasterio
        from rasterio.enums import Resampling
        from rasterio.windows import from_bounds

        def lee(b):
            with rasterio.open('/vsicurl/' + S2 + b + '.tif') as d:
                w = from_bounds(X0, Y0, X1, Y1, d.transform)
                return b, d.read(1, window=w, out_shape=(NY, NX), resampling=Resampling.bilinear)
        with cf.ThreadPoolExecutor(5) as ex:
            np.savez(f, **dict(ex.map(lee, ('B02', 'B03', 'B04', 'B08', 'B11'))))
    return np.load(f)


@njit(parallel=True, fastmath=True, cache=True)
def _lic(n, vx, vy, L):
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


def _norma(a):
    return (a - a.mean()) / (a.std() + 1e-9)


@njit(parallel=True, fastmath=True, cache=True)
def _sombra(z, sx, sy, tan, paso, n, blando):
    """1 donde el sol no llega; marcha hacia el sol sobre la malla"""
    H, W = z.shape
    o = np.zeros_like(z)
    zm = z.max()
    for i in prange(H):
        for j in range(W):
            z0, d, m = z[i, j], 0.0, -1e9
            for k in range(1, n):
                d += paso * (1 + 0.012 * k)
                x, y = j + sx * d / P, i - sy * d / P
                if x < 0 or y < 0 or x >= W - 1 or y >= H - 1 or z0 + d * tan > zm:
                    break
                a, b = int(y), int(x)
                u, v = x - b, y - a
                h = (z[a, b] * (1 - u) + z[a, b + 1] * u) * (1 - v) + (z[a + 1, b] * (1 - u) + z[a + 1, b + 1] * u) * v
                m = max(m, (h - z0 - d * tan) / (blando * d + 4.0))
            t = (m + 0.5)
            t = 0.0 if t < 0 else (1.0 if t > 1 else t)
            o[i, j] = t * t * (3 - 2 * t)
    return o


def malla():
    """dict de mapas de 6 m: z, nieve, ndvi, brillo (local), roca, vx, vy, pend"""
    f = os.path.join(R.CACHE, 'superficie.npz')
    if os.path.exists(f):
        d = np.load(f)
        return {k: d[k] for k in d.files}
    g = R.malla()
    x = (np.arange(NX) + 0.5) * P + X0
    y = Y1 - (np.arange(NY) + 0.5) * P
    mx, my = np.meshgrid(((x - R.X0) / R.PASO - 0.5).astype(F32), ((R.Y1 - y) / R.PASO - 0.5).astype(F32))
    z = cv2.remap(g, mx, my, cv2.INTER_CUBIC)
    # el DEM viene ablandado: se le devuelve filo antes de esculpir
    z = z + 0.55 * (z - blur(z, 8.0)) + 0.25 * (z - blur(z, 23.0))
    zs = blur(z, 10.0)
    gy, gx = np.gradient(zs, P)
    pend = np.hypot(gx, gy)
    vx, vy = (-gx / (pend + 1e-4)).astype(F32), (-gy / (pend + 1e-4)).astype(F32)
    s = satelite()
    b = {k: s[k].astype(F32) / 10000 for k in s.files}
    ndsi = (b['B03'] - b['B11']) / (b['B03'] + b['B11'] + 1e-4)
    vis = (b['B02'] + b['B03'] + b['B04']) / 3
    nieve = smooth(0.25, 0.55, ndsi) * smooth(0.10, 0.22, vis + 0.10 * smooth(4800, 5600, z))
    ndvi = (b['B08'] - b['B04']) / (b['B08'] + b['B04'] + 1e-4)
    lv = np.log(vis + 0.03)
    brillo = np.clip((lv - blur(lv, 23.0)) * 1.0, -1, 1)
    r = np.random.default_rng(1955)
    # tres escalas de canales: grandes espolones, canales y acanaladuras de nieve
    det = np.zeros_like(z)
    for sg, L, amp, lo, hi in ((16.0, 60, 26.0, 0.45, 1.1), (6.5, 34, 9.0, 0.50, 1.2), (2.4, 14, 3.0, 0.6, 1.3)):
        n = _norma(blur(r.standard_normal(z.shape, F32), sg))
        q = _norma(_lic(n, vx, vy, L))
        q = 1.0 - np.abs(q) * 1.15                                    # aristas vivas entre canales redondos
        det += amp * smooth(lo, hi, pend) * q
    rug = _norma(blur(r.standard_normal(z.shape, F32), 1.2)) * 1.2 + _norma(blur(r.standard_normal(z.shape, F32), 3.0)) * 2.4
    roca = np.clip(1 - nieve, 0, 1)
    det += rug * roca * smooth(0.25, 0.8, pend)
    det += 16.0 * np.clip(brillo, -0.8, 0.8) * smooth(0.5, 1.0, pend)   # lo que el satélite ve más oscuro, más hondo
    z = z + det
    # las cimas: el DEM las recorta; se levantan hasta la altura que da la web, con punta y no con joroba
    for (lon, lat, alt), ancho in zip(CIMAS[:3], (0.0, 170.0, 150.0)):
        px, py = R.utm(lon, lat)
        q, p = int((px - X0) / P), int((Y1 - py) / P)
        m = 60
        w = blur(z, 2.0)[p - m:p + m, q - m:q + m]
        i, j = np.unravel_index(w.argmax(), w.shape)
        i, j = i + p - m, j + q - m
        yy, xx = np.mgrid[:NY, :NX].astype(F32)
        d = np.hypot(xx - j, yy - i) * P
        falta = alt - float(z[i - 2:i + 3, j - 2:j + 3].max())
        if falta > 0:
            e = np.sqrt(d * d + 10.0 ** 2) - 10.0
            z = z + falta * (np.exp(-e / ancho) if ancho else 0.68 * np.exp(-e / 720.0) + 0.32 * np.exp(-e / 210.0)).astype(F32)
    out = dict(z=z.astype(F32), nieve=nieve.astype(F32), ndvi=ndvi.astype(F32), brillo=brillo.astype(F32), vis=vis.astype(F32),
               pend=pend.astype(F32), vx=vx, vy=vy)
    np.savez(f, **out)
    return out


def luz(m, az, el, blando=0.035):
    """lambert, sombra arrojada y oclusión para un sol dado"""
    f = os.path.join(R.CACHE, f'luz_{az:.0f}_{el:.0f}.npz')
    if os.path.exists(f):
        d = np.load(f)
        return {k: d[k] for k in d.files}
    z = m['z']
    gy, gx = np.gradient(z, P)
    a, e = np.radians(az), np.radians(el)
    n = np.sqrt(1 + gx * gx + gy * gy)
    lam = np.clip((-gx * np.sin(a) * np.cos(e) + gy * np.cos(a) * np.cos(e) + np.sin(e)) / n, 0, 1)
    cie = np.clip(0.5 + 0.5 / n - 0.10 * gx / n, 0, 1)                  # cuánto cielo ve cada punto
    sh = _sombra(z, np.sin(a), np.cos(a), np.tan(e), 11.0, 330, blando)
    ao = np.clip((blur(z, 23.0) - z) / 170.0, 0, 1) * 0.6 + np.clip((blur(z, 7.0) - z) / 34.0, 0, 1) * 0.6
    d = dict(lam=lam.astype(F32), sh=sh.astype(F32), ao=np.clip(ao, 0, 1).astype(F32), cie=cie.astype(F32))
    np.savez(f, **d)
    return d


@njit(fastmath=True, inline='always')
def _z2(a, b, x, y):
    j, i = (x - X0) / P - 0.5, (Y1 - y) / P - 0.5
    if j >= 0 and i >= 0 and j <= a.shape[1] - 2 and i <= a.shape[0] - 2:
        q, p = int(j), int(i)
        u, v = j - q, i - p
        return (a[p, q] * (1 - u) + a[p, q + 1] * u) * (1 - v) + (a[p + 1, q] * (1 - u) + a[p + 1, q + 1] * u) * v
    return R._z(b, x, y)


@njit(parallel=True, fastmath=True, cache=True)
def _mira(a, b, W, H, ox, oy, oz, M, f, cx0, cy0, dmax, zmax):
    D = np.zeros((H, W), np.float32)
    for i in prange(H):
        for j in range(W):
            cx, cy = (j + 0.5 - cx0) / f, (cy0 - i - 0.5) / f
            dx = M[0, 0] * cx + M[0, 1] * cy + M[0, 2]
            dy = M[1, 0] * cx + M[1, 1] * cy + M[1, 2]
            dz = M[2, 0] * cx + M[2, 1] * cy + M[2, 2]
            n = (dx * dx + dy * dy + dz * dz) ** 0.5
            dx, dy, dz = dx / n, dy / n, dz / n
            h2 = dx * dx + dy * dy
            t, ant = 20.0, 0.0
            while t < dmax:
                z = oz + dz * t + h2 * t * t / (2 * R.R_EF)
                if z > zmax and dz >= 0:
                    break
                s = z - _z2(a, b, ox + dx * t, oy + dy * t)
                if s < 0:
                    lo, hi = ant, t
                    for _ in range(14):
                        m = 0.5 * (lo + hi)
                        if oz + dz * m + h2 * m * m / (2 * R.R_EF) < _z2(a, b, ox + dx * m, oy + dy * m):
                            hi = m
                        else:
                            lo = m
                    D[i, j] = hi
                    break
                ant = t
                t += max(5.0, 0.22 * s, 0.0008 * t)
    return D


class Vista:
    """cámara libre sobre la malla fina. ojo y mira: (lon, lat, altura)"""

    def __init__(self, W, H, ojo, mira, hfov, dmax=110000.0, desv=(0.0, 0.0), giro=0.0):
        self.m, b = malla(), R.malla()
        self.W, self.H, self.f = W, H, W / 2 / np.tan(np.radians(hfov) / 2)
        self.cx, self.cy = W / 2 + desv[0] * W, H / 2 + desv[1] * H
        x, y = R.utm(*ojo[:2])
        u, v = R.utm(*mira[:2])
        self.o = np.array((x, y, ojo[2]), float)
        d = np.array((u - x, v - y, mira[2] - ojo[2]), float)
        d /= np.linalg.norm(d)
        r = np.cross(d, (0, 0, 1.0))
        r /= np.linalg.norm(r)
        up = np.cross(r, d)
        g = np.radians(giro)
        r, up = r * np.cos(g) + up * np.sin(g), up * np.cos(g) - r * np.sin(g)
        self.M = np.stack([r, up, d], 1)
        self.D = _mira(self.m['z'], b, W, H, x, y, ojo[2], self.M, self.f, self.cx, self.cy, dmax, float(max(self.m['z'].max(), b.max())) + 50)
        j, i = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
        self.ray = (np.stack([(j - self.cx) / self.f, (self.cy - i) / self.f, np.ones_like(j)], -1) @ self.M.T)
        self.ray /= np.linalg.norm(self.ray, axis=-1, keepdims=True)
        p = self.o + self.ray * self.D[..., None]
        h2 = self.ray[..., 0] ** 2 + self.ray[..., 1] ** 2
        self.x, self.y = p[..., 0], p[..., 1]
        self.z = (p[..., 2] + h2 * self.D ** 2 / (2 * R.R_EF)).astype(F32)
        self.mu, self.mv = ((self.x - X0) / P - 0.5).astype(F32), ((Y1 - self.y) / P - 0.5).astype(F32)
        self.dentro = (self.D > 0) & (self.mu > 1) & (self.mv > 1) & (self.mu < NX - 2) & (self.mv < NY - 2)

    def muestra(self, a, fuera=0.0):
        s = cv2.remap(a.astype(F32), self.mu, self.mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return np.where(self.dentro, s, fuera).astype(F32)

    def lejos(self, az, el):
        """luz de lambert sobre la malla gruesa, para las sierras que quedan fuera de la fina"""
        g = R.malla()
        a, e = np.radians(az), np.radians(el)
        gy, gx = np.gradient(g + 1.2 * (g - blur(g, 3.0)), R.PASO)
        lam = np.clip((-gx * np.sin(a) * np.cos(e) + gy * np.cos(a) * np.cos(e) + np.sin(e)) / np.sqrt(1 + gx * gx + gy * gy), 0, 1)
        u, w = ((self.x - R.X0) / R.PASO - 0.5).astype(F32), ((R.Y1 - self.y) / R.PASO - 0.5).astype(F32)
        return cv2.remap(lam.astype(F32), u, w, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def pixel(self, lon, lat, z):
        x, y = R.utm(lon, lat)
        d = np.array((x, y, z)) - self.o
        d[2] -= (d[0] ** 2 + d[1] ** 2) / (2 * R.R_EF)
        c = d @ self.M
        return self.cx + self.f * c[0] / c[2], self.cy - self.f * c[1] / c[2], c[2]

    def caida(self):
        """ángulo en pantalla de la línea de máxima pendiente (y hacia abajo)"""
        vx, vy, pe = self.muestra(self.m['vx']), self.muestra(self.m['vy']), self.muestra(self.m['pend'])
        t = np.stack([vx, -vy, -pe], -1) @ self.M                       # derecha, arriba, fondo
        r = self.ray @ self.M
        r = r / r[..., 2:3]
        sx, sy = t[..., 0] - r[..., 0] * t[..., 2], -(t[..., 1] - r[..., 1] * t[..., 2])
        return np.where(self.dentro & (pe > 0.12), np.arctan2(sy, sx), np.nan).astype(F32)


if __name__ == '__main__':
    m = malla()
    print({k: (float(v.min()), float(v.max())) for k, v in m.items()})
