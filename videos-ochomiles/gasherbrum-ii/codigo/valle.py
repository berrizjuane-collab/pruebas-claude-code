"""valle.py — el camino de la carga: el Baltoro, de Askole a los Gasherbrum, visto a la altura de quien lo anda.

    python3 valle.py               → prepara la malla (una vez)
    python3 valle.py mira a b …    → bocetos sin pintar de esas vistas
    python3 valle.py pinta a b …   → las pinta y guarda cada pincelada

Relieve: Copernicus DEM GLO-30 llevado a 20 m, con canales esculpidos por la caída de cada ladera (detalle inventado sobre forma verdadera).
Color: Sentinel-2 L2A, teselas 43SEV y 43SFV, 30 de agosto de 2023. Contiene datos modificados de Copernicus Sentinel 2023.
"""
import concurrent.futures as cf
import os
import sys

import cv2
import numpy as np
from numba import njit, prange

import relieve as R
from base import F32, Ctx, blur, lum, mix, smooth
from superficie import _lic, _norma

P = 20.0
X0, Y0, X1, Y1 = 560000.0, 3936000.0, 664000.0, 3980000.0
NX, NY = int((X1 - X0) / P), int((Y1 - Y0) / P)
S2 = 'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/43/S/{0}/2023/8/S2A_43S{0}_20230830_0_L2A/{1}.tif'
c_ = lambda *a: np.array(a, F32)


def _alturas():
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_bounds
    from rasterio.warp import reproject
    z = np.full((NY, NX), np.nan, F32)
    for t in R.TESELAS:
        with rasterio.open(os.path.join(R.CACHE, f'Copernicus_DSM_COG_10_{t}_00_DEM.tif')) as d:
            a = np.full((NY, NX), np.nan, F32)
            reproject(rasterio.band(d, 1), a, dst_transform=from_bounds(X0, Y0, X1, Y1, NX, NY), dst_crs=f'EPSG:{R.EPSG}', dst_nodata=np.nan, resampling=Resampling.cubic_spline)
        z = np.where(np.isfinite(z), z, a)
    return np.where(np.isfinite(z), z, np.nanmin(z)).astype(F32)


def _bandas():
    os.environ['GDAL_DISABLE_READDIR_ON_OPEN'] = 'EMPTY_DIR'
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.windows import from_bounds

    def lee(q):
        t, b = q
        with rasterio.open('/vsicurl/' + S2.format(t, b)) as d:
            return q, d.read(1, window=from_bounds(X0, Y0, X1, Y1, d.transform), out_shape=(NY, NX), resampling=Resampling.average, boundless=True, fill_value=0)
    with cf.ThreadPoolExecutor(5) as ex:
        r = dict(ex.map(lee, [(t, b) for t in ('EV', 'FV') for b in ('B02', 'B03', 'B04', 'B08', 'B11')]))
    return {b: np.where(r['FV', b] > 0, r['FV', b], r['EV', b]).astype(F32) / 10000 for b in ('B02', 'B03', 'B04', 'B08', 'B11')}


_M = {}


def malla():
    if _M:
        return _M
    f = os.path.join(R.CACHE, 'valle.npz')
    if not os.path.exists(f):
        z, b = _alturas(), _bandas()
        za = blur(z, 1.2)
        zb = blur(z, 3.2)
        gy, gx = np.gradient(zb, P)
        quieto = smooth(.42, .16, np.hypot(gx, gy))
        z = za + (zb - za) * quieto
        z = z + (.9 * (z - blur(z, 2.4)) + .35 * (z - blur(z, 6))) * (1 - quieto)
        gy, gx = np.gradient(blur(z, 1.6), P)
        pe = np.hypot(gx, gy)
        vx, vy = (-gx / (pe + 1e-4)).astype(F32), (-gy / (pe + 1e-4)).astype(F32)
        r = np.random.default_rng(1956)
        for sg, L, amp, lo, hi in ((3.4, 30, 34.0, .5, 1.15), (1.5, 18, 15.0, .55, 1.2)):
            q = 1 - np.abs(_norma(_lic(_norma(blur(r.standard_normal(z.shape, F32), sg)), vx, vy, L))) * 1.15
            z = z + amp * smooth(lo, hi, pe) * q
        veta = _norma(_lic(blur(r.standard_normal(z.shape, F32), .9), vx, vy, 12))
        vis = (b['B02'] + b['B03'] + b['B04']) / 3
        nieve = smooth(.25, .55, (b['B03'] - b['B11']) / (b['B03'] + b['B11'] + 1e-4)) * smooth(.12, .26, vis)
        ndvi = (b['B08'] - b['B04']) / (b['B08'] + b['B04'] + 1e-4)
        lv = np.log(vis + .03)
        tin = np.stack([b['B04'], b['B03'], b['B02']], -1) / (vis[..., None] + .01)
        np.savez(f, z=z.astype(F32), pe=pe.astype(F32), vx=vx, vy=vy, veta=veta.astype(F32), nieve=nieve.astype(F32), ndvi=ndvi.astype(F32), vis=vis.astype(F32), brillo=np.clip(lv - blur(lv, 8), -1, 1).astype(F32),
                 ao=np.clip(np.clip((blur(z, 7) - z) / 170, 0, 1) * .6 + np.clip((blur(z, 2) - z) / 40, 0, 1) * .6, 0, 1).astype(F32), tin=np.clip(blur(tin, 1.5), .3, 2.2).astype(np.float16))
    d = np.load(f)
    _M.update({k: d[k] for k in d.files})
    return _M


@njit(fastmath=True, inline='always')
def _z2(a, b, x, y):
    j, i = (x - X0) / P - .5, (Y1 - y) / P - .5
    if j >= 0 and i >= 0 and j <= a.shape[1] - 2 and i <= a.shape[0] - 2:
        q, p = int(j), int(i)
        u, v = j - q, i - p
        return (a[p, q] * (1 - u) + a[p, q + 1] * u) * (1 - v) + (a[p + 1, q] * (1 - u) + a[p + 1, q + 1] * u) * v
    return R._z(b, x, y)


@njit(parallel=True, fastmath=True, cache=True)
def _mira(a, b, W, H, ox, oy, oz, az0, dpx, hor, dmax, zmax):
    """panorama cilíndrico: cada columna es un rumbo. → distancia (0 = cielo)"""
    D = np.zeros((H, W), np.float32)
    for j in prange(W):
        az = az0 + (j + .5) * dpx
        sx, sy = np.sin(az), np.cos(az)
        # de abajo arriba: la línea de vista solo puede subir, así que se sigue donde se dejó
        t = 30.0
        for i in range(H - 1, -1, -1):
            tan = (hor - i - .5) * dpx
            t = max(30.0, t * .985 - 20)
            ant, dado = t, False
            while t < dmax:
                z = oz + tan * t + t * t / (2 * R.R_EF)
                if z > zmax and tan >= 0:
                    break
                s = z - _z2(a, b, ox + sx * t, oy + sy * t)
                if s < 0:
                    lo, hi = ant, t
                    for _ in range(12):
                        m = .5 * (lo + hi)
                        if oz + tan * m + m * m / (2 * R.R_EF) < _z2(a, b, ox + sx * m, oy + sy * m):
                            hi = m
                        else:
                            lo = m
                    D[i, j] = hi
                    t = lo
                    dado = True
                    break
                ant = t
                t += max(8.0, .20 * s, .0008 * t)
            if not dado:
                break
    return D


@njit(parallel=True, fastmath=True, cache=True)
def _luz(a, b, X, Y, D, dpx, sx, sy, tan, ce, se):
    """normal, sol y sombra en cada píxel → lam·(1−sombra), pendiente, gradiente x, y"""
    H, W = D.shape
    o = np.zeros((H, W, 4), np.float32)
    for i in prange(H):
        for j in range(W):
            d = D[i, j]
            if d <= 0:
                continue
            x, y = X[i, j], Y[i, j]
            e = max(P * .8, d * dpx * 1.3)
            gx = (_z2(a, b, x + e, y) - _z2(a, b, x - e, y)) / (2 * e)
            gy = (_z2(a, b, x, y + e) - _z2(a, b, x, y - e)) / (2 * e)
            n = (1 + gx * gx + gy * gy) ** .5
            lam = max(0.0, (-gx * sx * ce - gy * sy * ce + se) / n)
            z0, m, t = _z2(a, b, x, y) + 6.0, -9.0, 70.0
            if lam > 0:
                while t < 15000:
                    m = max(m, (_z2(a, b, x + sx * t, y + sy * t) - z0 - t * tan) / (.04 * t + 6))
                    if m > 1:
                        break
                    t *= 1.13
            s = min(max(m + .5, 0.0), 1.0)
            o[i, j, 0], o[i, j, 1], o[i, j, 2], o[i, j, 3] = lam * (1 - s * s * (3 - 2 * s)), (gx * gx + gy * gy) ** .5, gx, gy
    return o


# ---------------------------------------------------------------- los días
def dia(sol, luz, sombra, alto, bajo, bruma, lejos=42.0, nubes=.0, invierno=.0):
    return dict(sol=sol, luz=luz, sombra=sombra, alto=alto, bajo=bajo, bruma=bruma, lejos=lejos, nubes=nubes, invierno=invierno)


# nombre: (lon, lat, metros sobre el suelo, rumbo del centro, día)
VISTAS = {
    # de frente, hacia el oeste, glaciar abajo: el fondo de la apertura y de la vuelta en redondo
    'abajo': (76.4130, 35.7372, 14, 290, dict(ancho=190, W=4560, H=1040, hor=800, claro=(258, 330)), dia((148, 22), (255, 224, 184), (96, 120, 178), (36, 66, 158), (150, 176, 222), (152, 176, 218), 34, .55)),
    'd1': (75.8119, 35.6781, 14, 106, {}, dia((78, 12), (255, 204, 142), (98, 100, 150), (74, 98, 166), (248, 204, 158), (222, 188, 172), 24, .25)),
    'd2': (75.9252, 35.6897, 14, 290, {}, dia((118, 26), (255, 222, 178), (94, 112, 166), (50, 84, 170), (190, 204, 228), (176, 188, 214), 26, .5)),
    'd3': (76.1225, 35.6727, 14, 42, {}, dia((134, 34), (255, 232, 198), (94, 118, 174), (42, 78, 170), (164, 192, 228), (164, 186, 220), 30, .7)),
    'd4': (76.2090, 35.6960, 16, 2, {}, dia((158, 44), (255, 238, 212), (96, 122, 180), (38, 72, 168), (158, 188, 230), (162, 186, 224), 40, .45)),
    'd5': (76.2860, 35.7240, 24, 8, {}, dia((208, 42), (255, 236, 206), (92, 116, 178), (36, 69, 164), (164, 190, 228), (166, 184, 222), 40, .8)),
    'd6': (76.4128, 35.7350, 14, -14, {}, dia((232, 32), (255, 226, 184), (88, 108, 172), (40, 69, 160), (190, 198, 222), (178, 184, 214), 40, .5)),
    'd7': (76.5140, 35.7430, 14, 36, {}, dia((250, 20), (255, 206, 150), (84, 98, 164), (46, 67, 152), (232, 200, 184), (196, 176, 194), 40, .3)),
    # el mismo campamento, a la mañana siguiente: el sol sale por la derecha
    'd8a': (76.5821, 35.7020, 14, 38, dict(ancho=98.0), dia((80, 8), (255, 188, 132), (74, 88, 152), (60, 84, 168), (250, 190, 146), (206, 164, 176), 36, .25)),
    'd8': (76.5821, 35.7020, 14, 38, dict(ancho=98.0), dia((268, 9), (255, 168, 104), (78, 82, 150), (44, 52, 124), (244, 170, 130), (190, 146, 166), 40, .2)),
    # desde la cima, al sureste: el Gasherbrum I de frente. Agosto
    'cima': (76.65358, 35.75795, 9, 121, dict(ancho=73.34, W=1920, H=1080, hor=392), dia((222, 40), (255, 234, 204), (92, 114, 178), (34, 62, 158), (150, 182, 226), (156, 178, 222), 46, .45)),
    # el glaciar Sur de los Gasherbrum, bajo la pared del V. Febrero
    'invierno': (76.6520, 35.7330, 12, 271, dict(ancho=73.34, W=1920, H=1080, hor=770), dia((172, 25), (226, 222, 224), (66, 84, 138), (34, 46, 96), (112, 130, 178), (118, 134, 176), 15, .75, invierno=.92)),
}
MEDIDA = dict(ancho=74.0, W=2240, H=1080, hor=690)


def vista(nombre, k=1.0, seed=4):
    """la imagen que el pintor va a mirar → T, regiones, rumbo del pincel, distancia"""
    lon, lat, sob, rumbo, med, di = VISTAS[nombre]
    med = {**MEDIDA, **med}
    W, H, hor = int(med['W'] * k), int(med['H'] * k), med['hor'] * k
    m, b = malla(), R.malla_viva()
    dpx = np.radians(med['ancho']) / W
    ox, oy = R.utm(lon, lat)
    oz = float(_z2(m['z'], b, ox, oy)) + sob
    az0 = np.radians(rumbo) - W * dpx / 2
    D = _mira(m['z'], b, W, H, ox, oy, oz, az0, dpx, hor, 95000.0, float(b.max()) + 60)
    az = az0 + (np.arange(W) + .5) * dpx
    X, Y = ox + np.sin(az)[None] * D, oy + np.cos(az)[None] * D
    s = np.radians(di['sol'])
    L = _luz(m['z'], b, X, Y, D, dpx, np.sin(s[0]), np.cos(s[0]), np.tan(s[1]), np.cos(s[1]), np.sin(s[1]))
    mu, mv = ((X - X0) / P - .5).astype(F32), ((Y1 - Y) / P - .5).astype(F32)
    den = (D > 0) & (mu > 0) & (mv > 0) & (mu < NX - 1) & (mv < NY - 1)
    q = lambda a: cv2.remap(np.asarray(a, F32), mu, mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    g = Ctx(W, H, seed)
    tierra = D > 0
    z = np.where(tierra, oz + (hor - np.arange(H)[:, None] - .5) * dpx * D + D ** 2 / (2 * R.R_EF), 0).astype(F32)
    pe = L[..., 1]
    alto = smooth(4900, 5700, z + 500 * (g.fbm(9, 3) - .5))
    ni = np.where(den, q(m['nieve']), alto * smooth(1.5, .8, pe))
    ni = np.clip(ni * smooth(1.75, 1.0, pe - .35 * np.where(den, q(m['veta']), 0)) + .25 * alto * smooth(1.3, .7, pe), 0, 1)
    if di['invierno']:                                                         # en febrero la nieve se agarra también a la roca, menos en lo más empinado
        ni = np.maximum(ni, di['invierno'] * smooth(2.6, 1.0, pe - .55 * np.where(den, q(m['veta']), 0) + .3 * np.where(den, q(m['brillo']), 0)))
    vis = np.where(den, q(m['vis']), .16)
    tin = np.where(den[..., None], cv2.remap(m['tin'].astype(F32), mu, mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), 1.0)
    tin = 1 + (tin - tin.mean(-1, keepdims=True)) * .75
    gr = g.fbm(120, 3)
    roca = c_(164, 152, 144) * (.55 + 1.9 * np.clip(vis, .06, .34))[..., None] * tin * (.90 + .20 * gr + .16 * np.clip(np.where(den, q(m['brillo']), 0), -.6, .6) + .07 * np.clip(np.where(den, q(m['veta']), 0), -1.6, 1.6))[..., None]
    ve = smooth(.18, .42, np.where(den, q(m['ndvi']), 0))[..., None]
    roca = mix(roca, c_(108, 118, 66) * (.7 + .6 * gr)[..., None], ve)
    luz, som = c_(*di['luz']) / 255, c_(*di['sombra']) / 255
    lit = smooth(.05, .62, L[..., 0])[..., None]
    ao = np.where(den, q(m['ao']), .1)[..., None]
    A = mix(roca, c_(244, 243, 240), ni[..., None])
    cie = (.5 + .5 / np.sqrt(1 + pe * pe))[..., None]
    T = A * (som * 1.02 * cie * (1 - .45 * ao) * (1 - lit) + luz * (.62 + .46 * lit) * lit)
    f = (1 - np.exp(-D / (di['lejos'] * 1000)))[..., None]
    T = mix(T, c_(*di['bruma']), np.clip(f * (1.06 - .10 * smooth(4500, 7500, z)[..., None]), 0, .92))
    # el cielo: claro abajo, cobalto arriba, con nubes de base plana sobre las crestas
    v = np.clip((hor - np.arange(H)) / hor, 0, 1)[:, None]
    n = g.fbm(1.6, 4, .45, 1.6)
    cielo = mix(c_(*di['bajo']), c_(*di['alto']), np.clip(smooth(.02, .92, v + .16 * (n - .5)) ** .8, 0, 1)[..., None])
    reg = np.where(tierra, np.where(D > 26000, 4, 2), 0).astype(np.uint8)
    if di['nubes'] > 0:
        a_ = g.fbm(2.6, 5, .55, 1.5)
        a_ = blur(a_, 1.5 * k)
        if 'claro' in med:                                                     # un trozo de cielo sin nubes: ahí van letras
            g_ = np.degrees(az)[None]
            a_ = a_ - .34 * smooth(med['claro'][0] - 14, med['claro'][0], g_) * smooth(med['claro'][1] + 14, med['claro'][1], g_)
        cu = smooth(.60 - .14 * di['nubes'], .72, a_ + .16 * np.exp(-((v - .40) / .16) ** 2) - .10 * smooth(.62, .9, v)) * smooth(.10, .24, v)
        lz = smooth(-.10, .12, a_ - cv2.warpAffine(blur(a_, 14 * k), np.float32([[1, 0, (-30 if di['sol'][0] > 180 else 30) * k], [0, 1, -26 * k]]), (W, H), borderMode=cv2.BORDER_REPLICATE))
        nu = mix(mix(c_(*di['bajo']), c_(*di['alto']), .30) * .98, c_(*di['luz']) * .98, lz[..., None])
        cielo = mix(cielo, nu, (cu * .9)[..., None])
        reg[(cu > .45) & ~tierra] = 1
    T = np.where(tierra[..., None], T, cielo)
    # rumbo del pincel: la caída de la ladera, vista desde aquí
    sx, sy = -L[..., 2] / (pe + 1e-4), -L[..., 3] / (pe + 1e-4)
    der = sx * np.cos(az)[None] - sy * np.sin(az)[None]
    ru = np.where(tierra, np.where(pe > .30, np.arctan2(pe, der), -.05), np.nan).astype(F32)
    return np.clip(T, 0, 255).astype(F32), reg, ru, D


if __name__ == '__main__':
    o = sys.argv[1] if len(sys.argv) > 1 else ''
    if not o:
        m = malla()
        print({k: (v.shape, float(np.min(v)), float(np.max(v))) for k, v in m.items()})
    elif o == 'mira':
        for n in sys.argv[2:]:
            T, reg, ru, D = vista(n, .5)
            cv2.imwrite(os.path.join(R.CACHE, f'boceto_{n}.jpg'), T.astype(np.uint8)[..., ::-1])
            print(n, T.shape, 'cielo', round(float((D == 0).mean()), 2), flush=True)
