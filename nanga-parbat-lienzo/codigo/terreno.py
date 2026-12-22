"""terreno.py — el Nanga Parbat real: Copernicus DEM + Sentinel-2, en perspectiva desde Fairy Meadows.

El DEM se remuestrea a 10 m en UTM 43N y se le añade detalle por debajo de su resolución (30 m):
ruido arrastrado por la línea de máxima pendiente (LIC), que es como se forman de verdad las canales
de avalancha y las costillas de roca. Después se proyecta columna a columna con «horizonte flotante»
(README §2.3), con curvatura terrestre y refracción, y se guarda qué punto del terreno ve cada píxel.
"""
import os

import numpy as np
from numba import njit, prange
from scipy import ndimage as ndi

import datos
from datos import NX, NY, X0, X1, Y0, Y1

F32 = np.float32
PASO = 10.0
R_TIERRA = 6371000.0
K_REFR = 0.13

# el claro de Fairy Meadows, donde el satélite ve los tejados de las cabañas (35.3876 N, 74.5792 E)
PRADO = (461780.0, 3916110.0)

# cimas (UTM 43N, m): nombre → (x, y, altitud oficial). La posición es el máximo local del DEM.
CIMAS = {}


# ---------------------------------------------------------------- mallas
def _a_utm():
    """DEM geográfico → malla UTM de 10 m (fila 0 = norte), con spline cúbico."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_bounds
    from rasterio.warp import reproject
    with rasterio.open(datos.dem()) as d:
        z = np.empty((NY, NX), F32)
        reproject(rasterio.band(d, 1), z, dst_transform=from_bounds(X0, Y0, X1, Y1, NX, NY),
                  dst_crs='EPSG:32643', resampling=Resampling.cubic_spline)
    return z


@njit(parallel=True, fastmath=True, cache=True)
def _lic(ruido, gx, gy, n):
    """integral de línea del ruido a lo largo del gradiente (cuesta abajo y cuesta arriba)"""
    H, W = ruido.shape
    out = np.empty((H, W), np.float32)
    for i in prange(H):
        for j in range(W):
            s, c = 0.0, 0.0
            for sg in (-1.0, 1.0):
                x, y = float(j), float(i)
                for k in range(n):
                    a, b = int(y + 0.5), int(x + 0.5)
                    if a < 0 or b < 0 or a >= H or b >= W:
                        break
                    w = 1.0 - k / n
                    s += w * ruido[a, b]
                    c += w
                    dx, dy = gx[a, b], gy[a, b]
                    m = (dx * dx + dy * dy) ** 0.5
                    if m < 1e-4:
                        break
                    x += sg * dx / m
                    y += sg * dy / m
            out[i, j] = s / max(c, 1e-6)
    return out


def _acanalado(z, rng, ancho, largo):
    """campo en [0,1] con crestas afiladas alineadas con la caída; ancho y largo en celdas"""
    zs = ndi.gaussian_filter(z, 3.0)
    gy, gx = np.gradient(zs)
    r = ndi.gaussian_filter(rng.standard_normal(z.shape).astype(F32), ancho)
    r /= r.std()
    l = _lic(r.astype(F32), gx.astype(F32), gy.astype(F32), largo)
    l = l - ndi.gaussian_filter(l, 14 * ancho)
    l /= l.std() + 1e-6
    return np.clip(1 - np.abs(l) / 1.6, 0, 1).astype(F32)


def mallas(verbose=True):
    """→ dict con z (relieve con detalle), z0 (DEM limpio), nieve, hielo, ndvi, rgb"""
    f = os.path.join(datos.CACHE, 'mallas.npz')
    if os.path.exists(f):
        d = np.load(f)
        return {k: d[k] for k in d.files}
    if verbose:
        print('preparando mallas (una vez)…')
    z0 = _a_utm()
    s = np.load(datos.sentinel())
    b = {k: s[k].astype(F32) / 10000.0 for k in ('B02', 'B03', 'B04', 'B08', 'B11')}
    ndsi = (b['B03'] - b['B11']) / (b['B03'] + b['B11'] + 1e-4)
    lum = 0.30 * b['B04'] + 0.45 * b['B03'] + 0.25 * b['B02']
    ndvi = (b['B08'] - b['B04']) / (b['B08'] + b['B04'] + 1e-4)
    sm = lambda a, c, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (c - a), 0, 1))
    nieve = sm(0.40, 0.62, ndsi) * sm(0.30, 0.52, lum)
    rgb = np.clip(np.stack([b['B04'], b['B03'], b['B02']], -1), 0, 1.3)

    rng = np.random.default_rng(8126)
    gy, gx = np.gradient(ndi.gaussian_filter(z0, 2.0), PASO)
    pend = np.hypot(gx, gy)
    alta = sm(3900, 4700, z0)
    k = sm(0.35, 1.25, pend) * alta
    ac1 = _acanalado(z0, rng, 2.6, 46)       # contrafuertes de ~60 m
    ac2 = _acanalado(z0, rng, 1.3, 30)       # canales de ~30 m
    ac3 = _acanalado(z0, rng, 0.75, 18)      # estrías de ~15 m
    det = 30 * (ac1 - ac1.mean()) + 15 * (ac2 - ac2.mean()) + 7.5 * (ac3 - ac3.mean())
    suelto = sum(a * ndi.gaussian_filter(rng.standard_normal(z0.shape).astype(F32), q) * q * 3.5
                 for q, a in ((1.0, 1.6), (2.2, 2.6), (5.0, 4.0)))
    z = z0 + k * det + (0.25 + 0.75 * alta) * sm(0.05, 0.6, pend) * suelto * 0.55
    # el promedio de 30 m lima las puntas: se devuelve a cada cima su altura oficial
    out = dict(z=z.astype(F32), z0=z0.astype(F32), nieve=nieve.astype(F32), ndvi=ndvi.astype(F32),
               ndsi=ndsi.astype(F32), rgb=rgb.astype(F32), roca_det=(0.5 * ac2 + 0.5 * ac3).astype(F32))
    np.savez(f, **out)
    return out


# ---------------------------------------------------------------- perspectiva
@njit(fastmath=True, cache=True)
def _bil(a, x, y):
    H, W = a.shape
    x = min(max(x, 0.0), W - 1.001)
    y = min(max(y, 0.0), H - 1.001)
    j, i = int(x), int(y)
    fx, fy = x - j, y - i
    return ((a[i, j] * (1 - fx) + a[i, j + 1] * fx) * (1 - fy)
            + (a[i + 1, j] * (1 - fx) + a[i + 1, j + 1] * fx) * fy)


@njit(parallel=True, fastmath=True, cache=True)
def _proyecta(z, W, H, f, cx, cy, az0, xo, yo, zo, dmin, dmax, kdist):
    """horizonte flotante: para cada píxel, distancia horizontal al terreno visible (0 = cielo)"""
    dist = np.zeros((H, W), np.float32)
    borde = np.zeros((H, W), np.float32)     # salto de profundidad (silueta de un plano)
    for j in prange(W):
        t = (j + 0.5 - cx) / f
        az = az0 + np.arctan(t)
        cosr = 1.0 / np.sqrt(1.0 + t * t)
        sa, ca = np.sin(az), np.cos(az)
        fila = H                              # la primera fila libre, desde abajo
        d = dmin
        dp, sp = d, -1e9
        while d < dmax and fila > 0:
            x = xo + sa * d
            y = yo + ca * d
            zz = _bil(z, (x - 448000.0) / 10.0 - 0.5, (3921000.0 - y) / 10.0 - 0.5)
            el = (zz - zo - d * d / (2 * 6371000.0) * (1 - 0.13)) / d
            s = el * f / cosr                 # altura en píxeles sobre la línea del ojo
            if s > sp or sp < -1e8:
                r1 = cy - s                   # fila (subpíxel) que alcanza este punto
                nueva = int(np.ceil(r1 - 0.5))
                if nueva < fila:
                    a, b = cy - sp, r1
                    for r in range(max(nueva, 0), fila):
                        q = r + 0.5
                        w = 0.0 if a - b < 1e-6 else (a - q) / (a - b)
                        if w < 0.0:
                            w = 0.0
                        if w > 1.0:
                            w = 1.0
                        contiguo = (d - dp) < 2.2 * max(3.0, d * kdist)
                        dist[r, j] = dp + (d - dp) * w if contiguo else d
                        borde[r, j] = 0.0 if contiguo else 1.0
                    fila = max(nueva, 0)
                sp, dp = s, d
            d += max(3.0, d * kdist)
    return dist, borde


@njit(parallel=True, fastmath=True, cache=True)
def _muestra(a, dist, f, cx, az0, xo, yo):
    H, W = dist.shape
    o = np.zeros((H, W), np.float32)
    for j in prange(W):
        az = az0 + np.arctan((j + 0.5 - cx) / f)
        sa, ca = np.sin(az), np.cos(az)
        for i in range(H):
            d = dist[i, j]
            if d > 0:
                o[i, j] = _bil(a, (xo + sa * d - 448000.0) / 10.0 - 0.5, (3921000.0 - yo - ca * d) / 10.0 - 0.5)
    return o


@njit(parallel=True, fastmath=True, cache=True)
def _sombras(z, sx, sy, tane, paso, n, blando):
    """sombra arrojada sobre la malla: marcha hacia el sol (README §2.3)"""
    H, W = z.shape
    o = np.zeros((H, W), np.float32)
    for i in prange(H):
        for j in range(W):
            m = 0.0
            h0 = z[i, j]
            for k in range(1, n):
                d = paso * k * (1 + 0.02 * k)
                x, y = j + sx * d / 10.0, i - sy * d / 10.0
                if x < 0 or y < 0 or x > W - 2 or y > H - 2:
                    break
                e = _bil(z, x, y) - (h0 + d * tane)
                if e > 0:
                    v = e / (blando + 0.02 * d)
                    if v > m:
                        m = v
                    if m > 1:
                        m = 1.0
                        break
            o[i, j] = m * m * (3 - 2 * m)
    return o


class Vista:
    """Cámara a nivel (sin cabeceo: las verticales quedan verticales) con desplazamiento de lente."""

    def __init__(self, W, H, az_deg, hfov_deg, v_ojo, pos=PRADO, alza=2.0, malla=None, dmin=40.0, dmax=26000.0,
                 kdist=0.0009, z='z'):
        self.m = malla or mallas()
        self.W, self.H = W, H
        self.f = W / 2 / np.tan(np.radians(hfov_deg) / 2)
        self.cx, self.cy = W / 2, v_ojo * H
        self.az0 = np.radians(az_deg)
        self.xo, self.yo = pos
        g = self.m['z0']
        self.suelo = float(_bil(g, (self.xo - X0) / PASO - 0.5, (Y1 - self.yo) / PASO - 0.5))
        self.zo = self.suelo + alza
        self.dist, self.borde = _proyecta(self.m[z], W, H, self.f, self.cx, self.cy, self.az0, self.xo, self.yo,
                                          self.zo, dmin, dmax, kdist)

    def muestra(self, a):
        """lee un campo de la malla en el punto que ve cada píxel"""
        if a.ndim == 3:
            return np.stack([self.muestra(a[..., c]) for c in range(a.shape[2])], -1)
        return _muestra(np.ascontiguousarray(a, F32), self.dist, self.f, self.cx, self.az0, self.xo, self.yo)

    def proyecta(self, x, y, z):
        """mundo (UTM, m) → píxel (u, v) y distancia"""
        dx, dy = x - self.xo, y - self.yo
        d = np.hypot(dx, dy)
        a = np.arctan2(dx, dy) - self.az0
        a = (a + np.pi) % (2 * np.pi) - np.pi
        el = (z - self.zo - d * d / (2 * R_TIERRA) * (1 - K_REFR)) / d
        return self.cx + self.f * np.tan(a), self.cy - el * self.f / np.cos(a), d


def luz(m, az_sol, el_sol, z='z', paso=14.0, n=420, blando=10.0, suav=0.7):
    """lambert y sombra arrojada en la malla para un sol dado (grados)"""
    a, e = np.radians(az_sol), np.radians(el_sol)
    S = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], F32)
    zz = ndi.gaussian_filter(m[z], suav) if suav else m[z]
    gy, gx = np.gradient(zz, PASO)
    gy = -gy                                  # las filas crecen hacia el sur
    nrm = np.sqrt(gx * gx + gy * gy + 1)
    lam = np.maximum(0, (-gx * S[0] - gy * S[1] + S[2]) / nrm)
    sh = _sombras(m[z], float(np.sin(a)), float(np.cos(a)), float(np.tan(e)), paso, n, blando)
    return lam.astype(F32), sh.astype(F32), np.hypot(gx, gy).astype(F32), gx.astype(F32), gy.astype(F32)
