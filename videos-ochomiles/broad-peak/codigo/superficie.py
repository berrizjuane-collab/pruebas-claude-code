"""superficie.py — la piel del Broad Peak: malla de 6 m con canales esculpidos y el color real del satélite.

Relieve: Copernicus DEM GLO-30 (ver relieve.py). A 30 m la cresta sale roma y rebajada: se le devuelven las alturas de la web
(8 051 la cima, 8 028 el Rocky Summit, 8 011 la Central, 7 800 el collado) y, siguiendo la caída real de cada ladera, los canales
y espolones que esa resolución no ve. Es detalle inventado sobre una forma verdadera; cimas, aristas y valles no cambian de sitio.
Color: Sentinel-2 L2A, tesela 43SFV, 30 de agosto de 2023. Contiene datos modificados de Copernicus Sentinel 2023.
"""
import concurrent.futures as cf
import os

import cv2
import numpy as np
from numba import njit, prange

import relieve as R
from base import F32, blur, smooth

S2 = 'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/43/S/FV/2023/8/S2A_43SFV_20230830_0_L2A/%s.tif'
P = 6.0
X0, Y0, X1, Y1 = 631000.0, 3955000.0, 651000.0, 3975000.0
NX, NY = int((X1 - X0) / P), int((Y1 - Y0) / P)


# la línea de la cresta, de sur a norte: (latitud, longitud, altura). Las cuatro alturas grandes son las de la web; las demás, del relieve
CRESTA = [(35.8050, 76.5723, 7640), (35.8070, 76.5700, 7760), (35.8090, 76.5684, 7900), (35.8106, 76.5670, 8005), (35.8118, 76.5661, 8051),
          (35.8127, 76.5656, 8034), (35.8136, 76.5652, 8028), (35.8147, 76.5653, 7965), (35.8158, 76.5654, 7862), (35.8169, 76.5656, 7800),
          (35.8180, 76.5660, 7828), (35.8192, 76.5661, 7905), (35.8206, 76.5648, 8011), (35.8218, 76.5633, 7950), (35.8230, 76.5620, 7820),
          (35.8250, 76.5612, 7560), (35.8272, 76.5600, 7380), (35.8300, 76.5570, 7400), (35.8327, 76.5556, 7490), (35.8350, 76.5556, 7220)]
CIMAS = [(CRESTA[4], 8051), (CRESTA[6], 8028), (CRESTA[12], 8011)]


def _cresta(z, x, y):
    """levanta la cresta a su altura verdadera sin mover su sitio: la diferencia se reparte a los lados y se apaga a 260 m"""
    from scipy.ndimage import map_coordinates
    q = np.array([(*R.utm(lo, la), h) for la, lo, h in CRESTA])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))])
    t = np.arange(0, s[-1], 4.0)
    px, py, pz = (np.interp(t, s, q[:, k]) for k in range(3))
    i0, i1 = int((Y1 - py.max()) / P) - 90, int((Y1 - py.min()) / P) + 90
    j0, j1 = int((px.min() - X0) / P) - 90, int((px.max() - X0) / P) + 90
    X, Y = np.meshgrid(x[j0:j1], y[i0:i1])
    from scipy.spatial import cKDTree
    d, k = cKDTree(np.c_[px, py]).query(np.c_[X.ravel(), Y.ravel()])
    d, k = d.reshape(X.shape), k.reshape(X.shape)
    base = map_coordinates(z, [(Y1 - py) / P - 0.5, (px - X0) / P - 0.5], order=1)
    falta = (pz - base)[k]
    v = z[i0:i1, j0:j1]
    n = v + falta * np.exp(-(d / 95.0) ** 1.5)
    tope = pz[k] - 0.42 * d + 26 * smooth(200, 500, d) * 8          # nada cerca de la arista puede pasarla
    z[i0:i1, j0:j1] = np.where(d < 420, np.minimum(n, tope), n)
    return z


def _dist_cresta(x, y):
    from scipy.ndimage import distance_transform_edt
    m = np.ones((len(y), len(x)), np.uint8)
    q = np.array([R.utm(lo, la) for la, lo, _ in CRESTA])
    c = np.round(np.c_[(q[:, 0] - X0) / P, (Y1 - q[:, 1]) / P]).astype(np.int32)
    cv2.polylines(m, [c.reshape(-1, 1, 2)], False, 0, 1)
    return (distance_transform_edt(m) * P).astype(F32)


def satelite():
    f = os.path.join(R.CACHE, 's2_20230830.npz')
    if not os.path.exists(f):
        os.environ['GDAL_DISABLE_READDIR_ON_OPEN'] = 'EMPTY_DIR'
        import rasterio
        from rasterio.enums import Resampling
        from rasterio.windows import from_bounds

        def lee(b):
            with rasterio.open('/vsicurl/' + S2 % b) as d:
                w = from_bounds(X0, Y0, X1, Y1, d.transform)
                return b, d.read(1, window=w, out_shape=(NY, NX), resampling=Resampling.bilinear, boundless=True, fill_value=0)
        with cf.ThreadPoolExecutor(5) as ex:
            r = dict(ex.map(lee, ('B02', 'B03', 'B04', 'B08', 'B11')))
        np.savez(f, **r)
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
    """dict de mapas de 10 m: z, nieve, ndvi, brillo (local), roca, vx, vy, pend"""
    f = os.path.join(R.CACHE, 'superficie.npz')
    if os.path.exists(f):
        d = np.load(f)
        return {k: d[k] for k in d.files}
    g = R.malla()
    x = (np.arange(NX) + 0.5) * P + X0
    y = Y1 - (np.arange(NY) + 0.5) * P
    mx, my = np.meshgrid(((x - R.X0) / R.PASO - 0.5).astype(F32), ((R.Y1 - y) / R.PASO - 0.5).astype(F32))
    z = cv2.remap(g, mx, my, cv2.INTER_CUBIC)
    # la rejilla del DEM se nota en los glaciares lisos: allí se alisa; en la roca quebrada, no
    za, zb = blur(z, 3.2), blur(z, 9.0)
    ay, ax = np.gradient(zb, P)
    quieto = smooth(1.05, 0.45, np.hypot(ax, ay)) * smooth(26, 8, blur(np.abs(z - zb), 9.0))
    z = za + (zb - za) * quieto
    # y viene ablandado: se le devuelve filo antes de esculpir
    z = z + (0.80 * (z - blur(z, 6.0)) + 0.30 * (z - blur(z, 14.0))) * (1 - quieto)
    z = _cresta(z.astype(F32), x, y)
    zs = blur(z, 6.0)
    gy, gx = np.gradient(zs, P)
    pend = np.hypot(gx, gy)
    vx, vy = (-gx / (pend + 1e-4)).astype(F32), (-gy / (pend + 1e-4)).astype(F32)
    s = satelite()
    b = {k: s[k].astype(F32) / 10000 for k in s.files}
    ndsi = (b['B03'] - b['B11']) / (b['B03'] + b['B11'] + 1e-4)
    vis = (b['B02'] + b['B03'] + b['B04']) / 3
    nieve = smooth(0.25, 0.55, ndsi) * smooth(0.10, 0.22, vis + 0.10 * smooth(4600, 5400, z))
    ndvi = (b['B08'] - b['B04']) / (b['B08'] + b['B04'] + 1e-4)
    lv = np.log(vis + 0.03)
    brillo = np.clip((lv - blur(lv, 14.0)) * 1.0, -1, 1)
    r = np.random.default_rng(1957)
    # tres escalas de canales: grandes espolones, canales y acanaladuras de nieve
    det = np.zeros_like(z)
    for sg, L, amp, lo, hi in ((9.0, 70, 26.0, 0.45, 1.1), (3.6, 46, 11.0, 0.50, 1.2), (1.5, 30, 4.4, 0.6, 1.3)):
        n = _norma(blur(r.standard_normal(z.shape, F32), sg))
        q = _norma(_lic(n, vx, vy, L))
        q = 1.0 - np.abs(q) * 1.15                                    # aristas vivas entre canales redondos
        det += amp * smooth(lo, hi, pend) * q
    rug = _norma(blur(r.standard_normal(z.shape, F32), 1.2)) * 1.2 + _norma(blur(r.standard_normal(z.shape, F32), 3.0)) * 2.4
    roca = np.clip(1 - nieve, 0, 1)
    det += rug * roca * smooth(0.25, 0.8, pend)
    det += 16.0 * np.clip(brillo, -0.8, 0.8) * smooth(0.5, 1.0, pend)   # lo que el satélite ve más oscuro, más hondo
    det *= 1 - 0.75 * np.exp(-(_dist_cresta(x, y) / 40.0) ** 2)            # la línea de la cresta no la mueve el cincel
    z = z + det
    # las cimas recuperan la altura que da la web; nada de lo esculpido puede quedar por encima de la cumbre
    xs, ys = X0 + (np.arange(NX) + 0.5) * P, Y1 - (np.arange(NY) + 0.5) * P
    for (la, lo, _), alt in CIMAS:
        px, py = R.utm(lo, la)
        q, p = int((px - X0) / P), int((Y1 - py) / P)
        yy, xx = np.mgrid[-40:41, -40:41].astype(F32)
        v = z[p - 40:p + 41, q - 40:q + 41]
        rr = np.hypot(xx, yy)
        v += (alt - float(v[37:44, 37:44].max())) * np.exp(-rr / 9.0) * smooth(40, 22, rr)
        # alrededor de cada punta, ningún grumo la supera
        tope = alt - 4.0 * np.clip(rr - 1.5, 0, None)
        z[p - 40:p + 41, q - 40:q + 41] = np.where((rr < 12) & (v > tope), tope, v)
    # vetas: por dónde se agarra la nieve y por dónde asoma la roca, siguiendo la caída
    veta = 0.6 * _norma(_lic(blur(r.standard_normal(z.shape, F32), 0.8), vx, vy, 14)) + 0.4 * _norma(_lic(blur(r.standard_normal(z.shape, F32), 1.8), vx, vy, 26))
    out = dict(veta=veta.astype(F32), z=z.astype(F32), nieve=nieve.astype(F32), ndvi=ndvi.astype(F32), brillo=brillo.astype(F32), vis=vis.astype(F32),
               pend=pend.astype(F32), vx=vx, vy=vy)
    np.savez(f, **out)
    return out


_VIVA = {}


def malla_viva():
    if not _VIVA:
        _VIVA.update(malla())
        _VIVA['zmax'] = float(_VIVA['z'].max()) + 50
    return _VIVA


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
    sh = _sombra(z, np.sin(a), np.cos(a), np.tan(e), 14.0, 260, blando)
    ao = np.clip((blur(z, 14.0) - z) / 170.0, 0, 1) * 0.6 + np.clip((blur(z, 4.0) - z) / 34.0, 0, 1) * 0.6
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
        self.D = _mira(self.m['z'], b, W, H, x, y, ojo[2], self.M, self.f, self.cx, self.cy, dmax, float(self.m['z'].max()) + 50)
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
