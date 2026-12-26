"""everest.py — lo que aparece al otro lado de la meseta: el Everest a 29 km, con el Changtse a la izquierda y el Lhotse, el Makalu y el Nuptse a la derecha.

Relieve: Copernicus DEM GLO-30, llevado a una malla de 12 m. A 30 m las cimas salen rebajadas: se les devuelve su altura. Los canales finos son
detalle inventado que sigue la caída real de cada ladera. El color no pretende ser el natural: a la izquierda, la cara que mira al Tíbet lleva los fríos
de la película; a la derecha, la que mira a Nepal, los calientes. El sol de la tarde los separa por la arista, y es verdad que los separa por ahí.
"""
import os

import cv2
import numpy as np
from numba import njit, prange

import aire
import relieve as R
from base import F32, Ctx, blur, smooth
from superficie import _lic, _norma

c_ = lambda *a: np.array(a, F32)
P = 12.0
X0, X1, Y0, Y1 = 463000.0, 513000.0, 3081000.0, 3111000.0
NX, NY = int((X1 - X0) / P), int((Y1 - Y0) / P)
CIMAS = dict(everest=(86.9250, 27.9882, 8849), lhotse=(86.9331, 27.9617, 8516), nuptse=(86.8902, 27.9664, 7861), changtse=(86.9142, 28.0247, 7543), makalu=(87.0886, 27.8897, 8485), pumori=(86.8281, 28.0147, 7161))
OJO = (86.6603, 28.0969, 8190.0)
SOL = (232, 27)


def _dem():
    """las cuatro teselas de un grado que hacen falta, juntas y en UTM"""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_bounds
    from rasterio.warp import reproject
    z = np.full((NY, NX), np.nan, F32)
    for la in (27, 28):
        for lo in (86, 87):
            with rasterio.open(f'{R.CACHE}/Copernicus_DSM_COG_10_N{la}_00_E{lo:03d}_00_DEM.tif') as d:
                a = np.full((NY, NX), np.nan, F32)
                reproject(rasterio.band(d, 1), a, dst_transform=from_bounds(X0, Y0, X1, Y1, NX, NY), dst_crs=f'EPSG:{R.EPSG}', dst_nodata=np.nan, resampling=Resampling.cubic)
            z = np.where(np.isfinite(z), z, a)
    q = ~np.isfinite(z)
    if q.any():                                              # la costura entre teselas
        z = np.where(q, 0, z).astype(F32)
        k = blur((~q).astype(F32), 2.0)
        z = np.where(q, blur(z, 2.0) / np.maximum(k, 1e-3), z)
    return z.astype(F32)


def malla():
    f = R.CACHE + '/ev_malla.npz'
    if os.path.exists(f):
        return dict(np.load(f))
    z = _dem()
    za = blur(z, 1.6)
    z = za + .9 * (za - blur(za, 3.0)) + .35 * (za - blur(za, 8.0))
    X, Y = np.meshgrid(X0 + (np.arange(NX) + .5) * P, Y1 - (np.arange(NY) + .5) * P)
    X, Y = X.astype(F32), Y.astype(F32)
    cim = {}
    for k, (lo, la, h) in CIMAS.items():
        x, y = R.utm(lo, la)
        d = np.hypot(X - x, Y - y)
        i = np.unravel_index(np.argmax(np.where(d < 260, z, -1)), z.shape)
        d = np.hypot(X - X[i], Y - Y[i])
        cim[k] = (float(X[i]), float(Y[i]), h, float(z[i]))
        z = z + (h - z[i]) * np.exp(-(d / 330.0) ** 1.2)
    print({k: (round(v[3]), v[2]) for k, v in cim.items()})
    zs = blur(z, 3.0)
    gy, gx = np.gradient(zs, P)
    pend = np.hypot(gx, gy)
    vx, vy = (-gx / (pend + 1e-4)).astype(F32), (-gy / (pend + 1e-4)).astype(F32)
    r = np.random.default_rng(1953)
    det = np.zeros_like(z)
    for sg, L, amp, lo, hi in ((5.0, 40, 34.0, .45, 1.1), (2.2, 30, 17.0, .5, 1.2), (1.0, 18, 8.0, .6, 1.3)):
        q = 1 - np.abs(_norma(_lic(_norma(blur(r.standard_normal(z.shape, F32), sg)).astype(F32), vx, vy, L))) * 1.15
        det += amp * smooth(lo, hi, pend) * q
    q = np.zeros_like(z)
    for x, y, h, _ in cim.values():
        q = np.maximum(q, np.exp(-(np.hypot(X - x, Y - y) / 110.0) ** 2))
    z = (z + det * (1 - .85 * q)).astype(F32)
    veta = (.6 * _norma(_lic(blur(r.standard_normal(z.shape, F32), .8), vx, vy, 12)) + .4 * _norma(_lic(blur(r.standard_normal(z.shape, F32), 1.8), vx, vy, 24))).astype(F32)
    o = dict(z=z, pend=pend.astype(F32), vx=vx, vy=vy, veta=veta)
    np.savez(f, **o)
    return o


@njit(fastmath=True, inline='always')
def _zz(a, b, x, y):
    j, i = (x - X0) / P - 0.5, (Y1 - y) / P - 0.5
    if j >= 0 and i >= 0 and j <= a.shape[1] - 2 and i <= a.shape[0] - 2:
        q, p = int(j), int(i)
        u, v = j - q, i - p
        return (a[p, q] * (1 - u) + a[p, q + 1] * u) * (1 - v) + (a[p + 1, q] * (1 - u) + a[p + 1, q + 1] * u) * v
    return R._z(b, x, y)


@njit(parallel=True, fastmath=True, cache=True)
def _mira(a, b, W, H, ox, oy, oz, M, f, cx0, cy0, dmin, dmax, zmax):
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
            t, ant = dmin, dmin
            while t < dmax:
                z = oz + dz * t + h2 * t * t / (2 * R.R_EF)
                if z > zmax and dz >= 0:
                    break
                s = z - _zz(a, b, ox + dx * t, oy + dy * t)
                if s < 0:
                    lo, hi = ant, t
                    for _ in range(14):
                        m = 0.5 * (lo + hi)
                        if oz + dz * m + h2 * m * m / (2 * R.R_EF) < _zz(a, b, ox + dx * m, oy + dy * m):
                            hi = m
                        else:
                            lo = m
                    D[i, j] = hi
                    break
                ant = t
                t += max(7.0, 0.22 * s, 0.0006 * t)
    return D


@njit(parallel=True, fastmath=True, cache=True)
def _sombra(z, sx, sy, tan, n, blando):
    H, W = z.shape
    o = np.zeros_like(z)
    zm = z.max()
    for i in prange(H):
        for j in range(W):
            z0, d, m = z[i, j], 0.0, -1e9
            for k in range(1, n):
                d += 22.0 * (1 + 0.012 * k)
                x, y = j + sx * d / P, i - sy * d / P
                if x < 0 or y < 0 or x >= W - 1 or y >= H - 1 or z0 + d * tan > zm:
                    break
                m = max(m, (z[int(y), int(x)] - z0 - d * tan) / (blando * d + 6.0))
            t = min(max(m + 0.5, 0.0), 1.0)
            o[i, j] = t * t * (3 - 2 * t)
    return o


class Vista:
    def __init__(self, W, H, az, alza, hfov, ojo=OJO):
        self.m, b = malla(), R.malla()
        self.W, self.H, self.f, self.cx, self.cy = W, H, W / 2 / np.tan(np.radians(hfov) / 2), W / 2, H / 2
        x, y = R.utm(*ojo[:2])
        self.o = np.array((x, y, ojo[2]), float)
        a, e = np.radians(az), np.radians(alza)
        d = np.array((np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)))
        r = np.cross(d, (0, 0, 1.0))
        r /= np.linalg.norm(r)
        self.M = np.stack([r, np.cross(r, d), d], 1)
        self.D = _mira(self.m['z'], b, W, H, x, y, ojo[2], self.M, self.f, self.cx, self.cy, 5000.0, 120000.0, 8900.0)
        j, i = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5)
        self.ray = np.stack([(j - self.cx) / self.f, (self.cy - i) / self.f, np.ones_like(j)], -1) @ self.M.T
        self.ray /= np.linalg.norm(self.ray, axis=-1, keepdims=True)
        p = self.o + self.ray * self.D[..., None]
        self.x, self.y = p[..., 0], p[..., 1]
        self.z = (p[..., 2] + (self.ray[..., 0] ** 2 + self.ray[..., 1] ** 2) * self.D ** 2 / (2 * R.R_EF)).astype(F32)
        self.mu, self.mv = ((self.x - X0) / P - .5).astype(F32), ((Y1 - self.y) / P - .5).astype(F32)
        self.dentro = (self.D > 0) & (self.mu > 1) & (self.mv > 1) & (self.mu < NX - 2) & (self.mv < NY - 2)

    def muestra(self, a, fuera=0.0):
        return np.where(self.dentro, cv2.remap(a.astype(F32), self.mu, self.mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), fuera).astype(F32)

    def pixel(self, lon, lat, z):
        x, y = R.utm(lon, lat)
        d = np.array((x, y, z)) - self.o
        d[2] -= (d[0] ** 2 + d[1] ** 2) / (2 * R.R_EF)
        c = d @ self.M
        return self.cx + self.f * c[0] / c[2], self.cy - self.f * c[1] / c[2]

    def caida(self):
        vx, vy, pe = self.muestra(self.m['vx']), self.muestra(self.m['vy']), self.muestra(self.m['pend'])
        t = np.stack([vx, -vy, -pe], -1) @ self.M
        r = self.ray @ self.M
        r = r / r[..., 2:3]
        sx, sy = t[..., 0] - r[..., 0] * t[..., 2], -(t[..., 1] - r[..., 1] * t[..., 2])
        return np.where(self.dentro & (pe > .12), np.arctan2(sy, sx), np.nan).astype(F32)


def luz(m, az=SOL[0], el=SOL[1]):
    z = m['z']
    gy, gx = np.gradient(z, P)
    a, e = np.radians(az), np.radians(el)
    n = np.sqrt(1 + gx * gx + gy * gy)
    lam = np.clip((-gx * np.sin(a) * np.cos(e) + gy * np.cos(a) * np.cos(e) + np.sin(e)) / n, 0, 1).astype(F32)
    sh = _sombra(z, np.sin(a), np.cos(a), np.tan(e), 240, .035)
    ao = np.clip(np.clip((blur(z, 8.0) - z) / 170.0, 0, 1) * .6 + np.clip((blur(z, 2.4) - z) / 40.0, 0, 1) * .6, 0, 1).astype(F32)
    return lam, sh, ao


_u = np.arange(-600, 1000.0)
_r = np.interp(_u, [-400, -120, 0, 60, 140, 205, 300, 420, 560, 760], [-46, 10, 0, 16, 48, 82, 60, 24, -30, -120])
_g = np.exp(-(np.arange(-60, 61) / 17.0) ** 2 / 2)
_r = np.convolve(np.pad(_r, 60, 'edge'), _g / _g.sum(), 'valid')
_r = _r - _r[600] * np.exp(-(_u / 40) ** 2) + (2.6 * np.sin(_u / 13.0) + 1.8 * np.sin(_u / 5.7 + 1)) * smooth(6, 60, _u)


def raya(y, ce, W):
    """x de la frontera a la altura y: recta por el cielo, la arista oeste por debajo de la cumbre, y luego el valle"""
    k = W / 1920
    return ce[0] + k * np.interp((np.asarray(y, F32) - ce[1]) / k, _u, _r).astype(F32)


def cuadro(W=2880, H=1620, az=112.2, alza=-2.3, hfov=33.0, seed=8):
    """→ T, regiones, rumbo, cielo, y dónde cae cada cima"""
    v = Vista(W, H, az, alza, hfov)
    g = Ctx(W, H, seed)
    m = v.m
    lam, sh, ao = (v.muestra(q) for q in luz(m))
    veta, pend = v.muestra(m['veta']), v.muestra(m['pend'], .5)
    d = np.where(v.D > 0, v.D, 1e6)
    cielo = v.D <= 0
    l = np.clip(1.35 * lam * (1 - .95 * sh), 0, 1.15)
    sol = smooth(.10, .46, l)                                                      # de qué lado cae
    nieve = smooth(1.42, .74, pend + .20 * veta - .10 * smooth(6400, 7600, v.z)) * smooth(5000, 5700, v.z + 260 * (g.fbm(18, 3) - .5))
    a = np.clip(l + .05 * veta - .20 * ao, 0, 1.1)
    fr = np.clip(.40 + .18 * veta - .75 * ao + .60 * (g.fbm(9, 4) - .5) + .22 * smooth(1.2, .3, pend), 0, 1)       # lo que se ve en la sombra
    rampa = lambda q, p: np.stack([np.interp(q, np.linspace(0, 1, len(p)), np.array(p, F32)[:, i]) for i in range(3)], -1).astype(F32)
    man, man2 = smooth(.56, .72, g.fbm(15, 3))[..., None], smooth(.56, .70, g.fbm(11, 3, 1.4, .8))[..., None]
    # el lado del Tíbet: turquesa, cobalto, sal y caliza
    ns, nl = rampa(fr, [(12, 58, 92), (34, 118, 138), (104, 186, 184), (178, 222, 214)]), rampa(a, [(70, 160, 168), (150, 212, 202), (228, 240, 222), (252, 250, 232)])
    rs, rl = rampa(fr, [(8, 26, 50), (22, 54, 84), (56, 92, 118)]), rampa(a, [(28, 62, 88), (84, 128, 142), (168, 186, 168)])
    rs, rl = rs + (c_(60, 40, 78) - rs) * .5 * man, rl + (c_(196, 200, 148) - rl) * .45 * man2
    x, y = R.utm(*CIMAS['everest'][:2])
    q = v.z - 8330 - .10 * (v.y - y)
    am = (np.exp(-(q / 75) ** 2) * (np.hypot(v.x - x, v.y - y) < 2600))[..., None]                                   # la banda amarilla del Everest, que buza al norte
    k = sol[..., None]
    n_ = nieve[..., None]
    FR = (ns * (1 - k) + nl * k) * n_ + ((rs + (c_(120, 132, 112) - rs) * .6 * am) * (1 - k) + (rl + (c_(222, 206, 138) - rl) * .7 * am) * k) * (1 - n_)
    # el lado de Nepal: ámbar, tierra, granate y crema
    ns, nl = rampa(fr, [(92, 44, 50), (150, 78, 58), (206, 134, 84), (236, 186, 128)]), rampa(a, [(214, 134, 70), (244, 184, 100), (253, 226, 164), (255, 246, 218)])
    rs, rl = rampa(fr, [(44, 20, 30), (84, 34, 36), (124, 56, 44)]), rampa(a, [(112, 46, 38), (188, 84, 44), (226, 132, 62)])
    rs, rl = rs + (c_(58, 34, 62) - rs) * .5 * man, rl + (c_(232, 176, 80) - rl) * .45 * man2
    CA = (ns * (1 - k) + nl * k) * n_ + ((rs + (c_(170, 112, 66) - rs) * .6 * am) * (1 - k) + (rl + (c_(250, 206, 116) - rl) * .8 * am) * k) * (1 - n_)
    # la frontera pasa por la cumbre del Everest y baja por su arista
    ce = v.pixel(*CIMAS['everest'])
    yy = np.arange(H, dtype=F32)[:, None] * np.ones((1, W), F32)
    xx = np.arange(W, dtype=F32)[None] * np.ones((H, 1), F32)
    xb = raya(yy, ce, W)
    lado_ = np.where(cielo, smooth(-.055 * W, .085 * W, xx - xb + .10 * W * (g.fbm(3, 3, .3, 2.0) - .5)), smooth(-.006 * W, .006 * W, xx - xb + .014 * W * (g.fbm(30, 2) - .5)))
    T = FR + (CA - FR) * lado_[..., None]
    # el aire: cada sierra que hay detrás, un poco más clara
    b = np.clip((1 - np.exp(-(d - 9000).clip(0) / 60000)) * .86 + .16 * smooth(5800, 4900, v.z), 0, .72)
    az_ = lado_
    B = c_(112, 178, 184) + (c_(240, 200, 142) - c_(112, 178, 184)) * az_[..., None]
    T = T + (B - T) * b[..., None]
    # el cielo: el viento también lo dibuja; frío hacia el Tíbet, dorado hacia Nepal
    psi = aire.corriente(~cielo, paso=8, onda=.05)
    tha = aire.rumbo(psi)
    q = np.clip(psi / psi.max(), 0, 1)
    f = cv2.remap(g.fbm(2.4, 4, .20, 3.4), xx, np.clip(q * H * .96, 0, H - 1).astype(F32), cv2.INTER_LINEAR)
    e = np.clip(1 - q + .60 * (f - .5), 0, 1.1)
    S1 = c_(6, 46, 72) + (c_(24, 112, 126) - c_(6, 46, 72)) * smooth(.05, .50, e)[..., None]
    S1 = S1 + (c_(172, 218, 200) - S1) * smooth(.52, 1.0, e)[..., None]
    S2 = c_(28, 60, 78) + (c_(196, 132, 78) - c_(28, 60, 78)) * smooth(.10, .58, e)[..., None]
    S2 = S2 + (c_(255, 226, 164) - S2) * smooth(.50, .98, e)[..., None]
    kx = lado_[..., None]
    T = np.where(cielo[..., None], S1 * (1 - kx) + S2 * kx, T)
    ca = v.caida()
    th = np.where(cielo, tha, np.where(np.isfinite(ca), ca, -.08)).astype(F32)
    reg = np.where(cielo, 0, np.where(d > 34000, 4, np.where(nieve > .5, 2, 3))).astype(np.uint8)
    return dict(T=np.clip(T, 0, 255).astype(F32), reg=reg, rumbo=th, cielo=cielo, psi=psi, D=v.D, sol=sol, W=W, H=H, cimas={k: v.pixel(*c) for k, c in CIMAS.items()})


if __name__ == '__main__':
    import time
    t = time.time()
    q = cuadro(1920, 1080)
    print({k: tuple(np.round(c).astype(int)) for k, c in q['cimas'].items()}, round(time.time() - t, 1), 's')
    cv2.imwrite('../cache/w.jpg', q['T'][..., ::-1])
