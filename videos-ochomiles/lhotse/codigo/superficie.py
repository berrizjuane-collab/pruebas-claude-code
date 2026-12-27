"""superficie.py — la piel del Lhotse: malla de 5 m, con la cresta en su sitio, los canales de la cara sur y el color del satélite.

La cara oeste y el corredor son relieve medido a 4 m (Pléiades) y apenas se tocan. La cresta al este de la cumbre y la cara sur solo están a 30 m,
y ahí el relieve sale romo y rebajado: se le devuelven las alturas de la web (8 516 la cumbre, 8 414 el Lhotse Medio, 8 383 el Lhotse Shar) y,
siguiendo la caída real de la ladera, los canales y espolones que esa resolución no ve. Es detalle inventado sobre una forma verdadera.
La Banda Amarilla se pinta donde la sitúa la web, hacia los 7 500 m de la cara oeste; su ondulación es interpretación.
Color: Sentinel-2 L2A, tesela 45RVL, 3 de diciembre de 2023. Contiene datos modificados de Copernicus Sentinel 2023.
"""
import concurrent.futures as cf
import os

import cv2
import numpy as np
from numba import njit, prange

import relieve as R
from base import F32, Ctx, blur, smooth

S2 = 'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/45/R/VL/2023/12/S2A_45RVL_20231203_0_L2A/%s.tif'
P, X0, Y0, X1, Y1, NX, NY = R.P, R.FX0, R.FY0, R.FX1, R.FY1, R.FNX, R.FNY

# la arista, de la cumbre hacia el este: (latitud, longitud, altura). Las tres alturas grandes son las de la web; las demás, de paso
CRESTA = [(27.96125, 86.93150, 8455), (27.96130, 86.93228, 8516), (27.96118, 86.93300, 8478), (27.96100, 86.93380, 8372), (27.96100, 86.93450, 8318), (27.96106, 86.93530, 8330),
          (27.96110, 86.93620, 8372), (27.96108, 86.93720, 8414), (27.96085, 86.93800, 8318), (27.96030, 86.93895, 8205), (27.95960, 86.94010, 8138), (27.95915, 86.94130, 8192),
          (27.95885, 86.94250, 8300), (27.95865, 86.94350, 8383), (27.95845, 86.94430, 8318), (27.95800, 86.94530, 8200), (27.95720, 86.94640, 8085), (27.95620, 86.94760, 7960)]
CUMBRE = CRESTA[1]


def _norma(a):
    return (a - a.mean()) / (a.std() + 1e-9)


def _arista():
    q = np.array([(*R.utm(lo, la), h) for la, lo, h in CRESTA])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))])
    t = np.arange(0, s[-1], 3.0)
    from scipy.interpolate import PchipInterpolator
    p = [PchipInterpolator(s, q[:, k])(t) for k in range(3)]
    r = np.random.default_rng(1956)
    pica = np.interp(t, np.arange(0, s[-1] + 40, 26.0), r.normal(0, 1, int((s[-1] + 40) / 26) + 1)[:len(np.arange(0, s[-1] + 40, 26.0))])
    lejos = np.min([np.abs(t - s[k]) for k, c in enumerate(CRESTA) if c[2] in (8516, 8414, 8383)], 0)
    p[2] = p[2] + 13 * pica * smooth(15, 90, lejos)                    # agujas y muescas entre cima y cima
    return np.stack(p, 1)


def _cresta(z, w):
    """levanta una tienda de campaña bajo la arista verdadera, solo donde nadie midió a 4 m: cae a unos 64° por el sur y se funde con el relieve"""
    from scipy.spatial import cKDTree
    a = _arista()
    i0, i1 = int((Y1 - a[:, 1].max()) / P) - 170, int((Y1 - a[:, 1].min()) / P) + 230
    j0, j1 = int((a[:, 0].min() - X0) / P) - 170, int((a[:, 0].max() - X0) / P) + 190
    X, Y = np.meshgrid(X0 + (np.arange(j0, j1) + .5) * P, Y1 - (np.arange(i0, i1) + .5) * P)
    g = Ctx(X.shape[1], X.shape[0], 5)
    sur = smooth(60, -60, Y - np.interp(X, a[:, 0], a[:, 1]))
    cae = (1.62 + .50 * sur) * (1 + .30 * (g.fbm(22, 3) - .5))
    # cada punto del suelo busca la cuerda de la tienda que más lo levanta, no la más cercana: así cada cima echa sus espolones
    mejor = np.full(X.shape, -1e4, F32)
    for k in range(0, len(a), 2):
        d = np.hypot(X - a[k, 0], Y - a[k, 1])
        np.maximum(mejor, a[k, 2] - cae * d, out=mejor)
    v = z[i0:i1, j0:j1]
    t, _ = cKDTree(a[:, :2]).query(np.c_[X.ravel(), Y.ravel()])
    t = t.reshape(X.shape)
    m = 26.0                                                            # unión blanda
    q = np.clip(.5 + .5 * (mejor - v) / m, 0, 1) * np.maximum(1 - w[i0:i1, j0:j1], smooth(45, 12, t))
    z[i0:i1, j0:j1] = v + (mejor - v) * q + m * q * (1 - q)
    D = np.full(z.shape, 1e4, F32)
    D[i0:i1, j0:j1] = t
    return z, D


def satelite():
    f = os.path.join(R.CACHE, 's2_20231203.npz')
    if not os.path.exists(f):
        os.environ['GDAL_DISABLE_READDIR_ON_OPEN'] = 'EMPTY_DIR'
        import rasterio
        from rasterio.enums import Resampling
        from rasterio.windows import from_bounds

        def lee(b):
            with rasterio.open('/vsicurl/' + S2 % b) as d:
                return b, d.read(1, window=from_bounds(X0, Y0, X1, Y1, d.transform), out_shape=(NY, NX), resampling=Resampling.bilinear, boundless=True, fill_value=0)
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
    """dict de mapas de 5 m: z, nieve, brillo, vis, pend, vx, vy, veta, banda, medido (0 inventado … 1 medido a 4 m), arista (distancia, m)"""
    f = os.path.join(R.CACHE, 'superficie.npz')
    if os.path.exists(f):
        d = np.load(f)
        return {k: d[k] for k in d.files}
    z, w = R.fina()
    z = z.copy()
    # lo de 30 m viene ablandado: se le devuelve filo antes de esculpir. Lo de 4 m se deja como está, sin el ruido de la correlación
    za = blur(z, 3.2)
    ag = za + .9 * (za - blur(za, 7.0)) + .35 * (za - blur(za, 18.0))
    fino = blur(z, .8)
    fino = fino + .45 * (fino - blur(fino, 5.0))
    z = ag + (fino - ag) * w
    z, D = _cresta(z.astype(F32), w)
    inv = 1 - w                                                         # dónde hay que inventar
    zs = blur(z, 7.0)
    gy, gx = np.gradient(zs, P)
    pend = np.hypot(gx, gy)
    vx, vy = (-gx / (pend + 1e-4)).astype(F32), (-gy / (pend + 1e-4)).astype(F32)
    s = satelite()
    b = {k: s[k].astype(F32) / 10000 for k in s.files}
    ndsi = (b['B03'] - b['B11']) / (b['B03'] + b['B11'] + 1e-4)
    vis = (b['B02'] + b['B03'] + b['B04']) / 3
    nieve = smooth(.30, .62, ndsi) * smooth(.10, .24, vis + .10 * smooth(4800, 5600, z))
    lv = np.log(vis + .03)
    brillo = np.clip(lv - blur(lv, 16.0), -1, 1)
    r = np.random.default_rng(1986)
    n_ = lambda sg: _norma(blur(r.standard_normal(z.shape, F32), sg))
    det = np.zeros_like(z)
    #      ancho, largo, metros, pendiente
    for sg, L, amp, lo, hi in ((15.0, 130, 30.0, .55, 1.3), (6.5, 90, 15.0, .55, 1.3), (2.8, 60, 7.0, .6, 1.3), (1.3, 40, 3.2, .7, 1.4)):
        q = _norma(_lic(n_(sg), vx, vy, L))
        det += amp * smooth(lo, hi, pend) * (1.0 - np.minimum(np.abs(q), 2.0) * 1.15)      # aristas vivas entre canales redondos
    roca = np.clip(1 - nieve, 0, 1)
    det += (n_(1.2) * 1.4 + n_(3.4) * 3.0) * roca * smooth(.25, .8, pend)
    det += 22.0 * np.clip(-brillo, -.7, .7) * smooth(.5, 1.0, pend)        # en la cara sur la roca sale en espolones y la nieve se queda en los canales
    det *= 1 - .80 * np.exp(-(D / 45.0) ** 2)                             # la línea de la cresta no la mueve el cincel
    z = z + det * inv
    z += (n_(1.1) * .5 + n_(2.6) * 1.1) * roca * w * smooth(.5, 1.0, pend)
    # las cimas recuperan su altura; nada de lo esculpido queda por encima
    for la, lo, alt in (CUMBRE, CRESTA[7], CRESTA[13]):
        px, py = R.utm(lo, la)
        q, p = int((px - X0) / P), int((Y1 - py) / P)
        yy, xx = np.mgrid[-40:41, -40:41].astype(F32)
        v, rr = z[p - 40:p + 41, q - 40:q + 41], np.hypot(xx, yy)
        v += (alt - float(v[37:44, 37:44].max())) * np.exp(-rr / 9.0) * smooth(40, 22, rr)
        tope = alt - 5.5 * np.clip(rr - 1.2, 0, None)
        z[p - 40:p + 41, q - 40:q + 41] = np.where((rr < 16) & (v > tope), tope, v)
    # la Banda Amarilla: un estrato, así que su borde lo pone la altura. Sube un poco hacia el norte y ondula
    g = Ctx(NX, NY, 11)
    X, Y = np.meshgrid((X0 + (np.arange(NX) + .5) * P).astype(F32), (Y1 - (np.arange(NY) + .5) * P).astype(F32))
    cx, cy = R.utm(86.92419, 27.96747)                                    # por aquí la cruza la ruta
    base = 7492 + .13 * (Y - cy) + .05 * (X - cx) + 46 * (g.fbm(7, 3) - .5) + 16 * (g.fbm(46, 3) - .5)
    h = (z - base) / 122.0
    banda = smooth(-.06, .05, h) * smooth(1.06, .92, h)
    veta = .6 * _norma(_lic(n_(.8), vx, vy, 16)) + .4 * _norma(_lic(n_(1.9), vx, vy, 30))
    gy, gx = np.gradient(blur(z, 2.2), P)
    out = dict(z=z, nieve=nieve, brillo=brillo, vis=vis, pend=np.hypot(gx, gy), vx=vx, vy=vy, veta=veta, banda=banda, medido=w, arista=D, capa=h)
    out = {k: v.astype(F32) for k, v in out.items()}
    np.savez(f, **out)
    return out


def corredor(m):
    """el corredor de la cumbre: por dónde sube la nieve entre el campo 4 y la aguja. Sale del relieve medido (el surco más hondo y más nevado), no de una línea dibujada.
    → camino (n, 2) en metros UTM, y mapa con la distancia de cada punto a ese camino"""
    f = os.path.join(R.CACHE, 'corredor.npz')
    if not os.path.exists(f):
        from skimage.graph import route_through_array
        a, b = R.utm(86.927570, 27.965592), R.utm(CUMBRE[1], CUMBRE[0])
        x0, x1, y0, y1 = min(a[0], b[0]) - 260, max(a[0], b[0]) + 200, min(a[1], b[1]) - 200, max(a[1], b[1]) + 260
        i0, i1, j0, j1 = int((Y1 - y1) / P), int((Y1 - y0) / P), int((x0 - X0) / P), int((x1 - X0) / P)
        surco = np.clip((blur(m['z'], 5.0) - blur(m['z'], 1.0))[i0:i1, j0:j1] / 9.0, -1, 1)
        coste = np.exp(-2.2 * surco) * (1.4 - m['nieve'][i0:i1, j0:j1])
        ij = lambda q: (int((Y1 - q[1]) / P) - i0, int((q[0] - X0) / P) - j0)
        c, _ = route_through_array(coste.astype(float), ij(a), ij(b), fully_connected=True, geometric=True)
        c = np.array(c, float)
        k = np.linspace(0, len(c) - 1, 26)
        c = np.stack([np.interp(np.linspace(0, 25, 300), np.arange(26), np.interp(k, np.arange(len(c)), blur(np.pad(c[:, q], 6, 'edge').astype(F32)[None], 3.0)[0][6:-6])) for q in (0, 1)], 1)
        cam = np.stack([X0 + (c[:, 1] + j0 + .5) * P, Y1 - (c[:, 0] + i0 + .5) * P], 1)
        v = np.ones(m['z'].shape, np.uint8)
        q = np.stack([(cam[:, 0] - X0) / P - .5, (Y1 - cam[:, 1]) / P - .5], 1)
        cv2.polylines(v, [np.round(q * 16).astype(np.int32)], False, 0, 1, cv2.LINE_8, 4)
        np.savez(f, camino=cam, lejos=cv2.distanceTransform(v, cv2.DIST_L2, 5).astype(F32) * P)
    d = np.load(f)
    return d['camino'], d['lejos']


_VIVA = {}


def malla_viva():
    if not _VIVA:
        _VIVA.update(malla())
        _VIVA['zmax'] = float(_VIVA['z'].max()) + 50
        _VIVA['camino'], _VIVA['corr'] = corredor(_VIVA)
    return _VIVA


def luz(m, az, el, blando=.035):
    """lambert, sombra arrojada y oclusión para un sol dado"""
    f = os.path.join(R.CACHE, f'luz_{az:.0f}_{el:.0f}.npz')
    if os.path.exists(f):
        d = np.load(f)
        return {k: d[k] for k in d.files}
    z = m['z']
    gy, gx = np.gradient(blur(z, .7), P)
    a, e = np.radians(az), np.radians(el)
    n = np.sqrt(1 + gx * gx + gy * gy)
    lam = np.clip((-gx * np.sin(a) * np.cos(e) + gy * np.cos(a) * np.cos(e) + np.sin(e)) / n, 0, 1)
    cie = np.clip(.5 + .5 / n - .10 * gx / n, 0, 1)                      # cuánto cielo ve cada punto
    sh = _sombra(z, np.sin(a), np.cos(a), np.tan(e), 12.0, 280, blando)
    ao = np.clip((blur(z, 16.0) - z) / 170.0, 0, 1) * .6 + np.clip((blur(z, 5.0) - z) / 34.0, 0, 1) * .6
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
            t, ant = 12.0, 0.0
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
                t += max(3.0, 0.20 * s, 0.0007 * t)
    return D


class Vista:
    """cámara libre sobre la malla fina. ojo y mira: (lon, lat, altura)"""

    def __init__(self, W, H, ojo, mira, hfov, dmax=110000.0, desv=(0.0, 0.0), giro=0.0):
        self.m, b = malla_viva(), R.malla_viva()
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
        self.D = _mira(self.m['z'], b, W, H, x, y, ojo[2], self.M, self.f, self.cx, self.cy, dmax, self.m['zmax'])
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
        return np.where(self.dentro if s.ndim == 2 else self.dentro[..., None], s, fuera).astype(F32)

    def lejos(self, az, el):
        """luz de lambert sobre la malla gruesa, para las sierras que quedan fuera de la fina"""
        g = R.malla_viva()
        a, e = np.radians(az), np.radians(el)
        gy, gx = np.gradient(g + 1.2 * (g - blur(g, 3.0)), R.PASO)
        lam = np.clip((-gx * np.sin(a) * np.cos(e) + gy * np.cos(a) * np.cos(e) + np.sin(e)) / np.sqrt(1 + gx * gx + gy * gy), 0, 1)
        u, w = ((self.x - R.X0) / R.PASO - 0.5).astype(F32), ((R.Y1 - self.y) / R.PASO - 0.5).astype(F32)
        return cv2.remap(lam.astype(F32), u, w, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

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
    print({k: (round(float(v.min()), 2), round(float(v.max()), 2)) for k, v in m.items()})
