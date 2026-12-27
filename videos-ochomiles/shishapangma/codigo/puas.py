"""puas.py — los catorce ochomiles, uno junto a otro y a la misma escala: las púas del peine.

    python3 puas.py        → cache/puas.npz y una hoja para mirarlas

Cada perfil es el de verdad, sacado del relieve Copernicus GLO-30 y mirado desde el lado por el que mejor se le conoce. La altura de cada púa es la suya:
la orilla está a 5 000 m y de ahí a la punta hay 0,11 píxeles por metro, lo mismo a lo ancho que a lo alto.
"""
import os

import cv2
import numpy as np
from numba import njit

from base import F32, blur, mix, smooth

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('SH_CACHE', os.path.join(AQUI, '..', 'cache'))
E, BASE = .11, 5000.0                                                          # píxeles por metro; la altitud de la orilla
X0, DX = 147, 125
c_ = lambda *a: np.array(a, F32)
#        nombre, latitud, longitud, altura, desde dónde se mira (azimut), cuánto se deja ver de lo que tiene detrás (m)
PICOS = [('Annapurna I', 28.5960, 83.8203, 8091, 240, 700), ('Everest', 27.9881, 86.9250, 8849, 240, 700), ('Nanga Parbat', 35.2375, 74.5892, 8125, 180, 900), ('K2', 35.8825, 76.5133, 8611, 200, 900),
         ('Cho Oyu', 28.0942, 86.6608, 8188, 120, 700), ('Makalu', 27.8897, 87.0889, 8485, 270, 700), ('Kangchenjunga', 27.7025, 88.1475, 8586, 320, 900), ('Manaslu', 28.5497, 84.5597, 8163, 125, 900),
         ('Lhotse', 27.9617, 86.9330, 8516, 140, 500), ('Gasherbrum II', 35.7575, 76.6533, 8035, 280, 600), ('Broad Peak', 35.8106, 76.5681, 8051, 150, 700), ('Gasherbrum I', 35.7243, 76.6963, 8080, 290, 700),
         ('Dhaulagiri I', 28.6967, 83.4875, 8167, 240, 800), ('Shishapangma', 28.3522, 85.7814, 8027, 125, 700)]
DEM = os.environ.get('SH_DEM', CACHE)


def tesela(la, lo):
    import relieve
    return relieve._trae(f'N{int(la)}_00_E{int(lo):03d}')


def trozo(la, lo, r=9000, p=20):
    """el relieve alrededor de una cima, en metros y con la cima en el centro"""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_bounds
    from rasterio.warp import reproject
    n = int(2 * r / p)
    z = np.full((n, n), np.nan, F32)
    d = .085
    for t in sorted({tesela(la + i * d, lo + j * d) for i in (-1, 1) for j in (-1, 1) if existe(la + i * d, lo + j * d)}):
        with rasterio.open(t) as f:
            a = np.full((n, n), np.nan, F32)
            reproject(rasterio.band(f, 1), a, dst_transform=from_bounds(-r, -r, r, r, n, n), dst_crs=f'+proj=aeqd +lat_0={la} +lon_0={lo} +units=m +datum=WGS84', dst_nodata=np.nan, resampling=Resampling.cubic_spline)
        z = np.where(np.isfinite(z), z, a)
    return np.where(np.isfinite(z), z, 0).astype(F32)


#   las teselas que usa el video: si el recorte de una cima roza otra, ahí ya no se ve nada
HAY = {(n, e) for n in (27, 28, 29) for e in (84, 85, 86, 87)} | {(28, 83), (27, 88), (35, 74), (35, 76)}


def existe(la, lo):
    return (int(la), int(lo)) in HAY


@njit(fastmath=True, cache=True)
def _barre(z, p, r, ca, sa, U, cerca, lejos, paso, se, ce, base, esc, H):
    """columna a columna, de cerca a lejos: solo se ve lo que asoma por encima de lo que ya hay"""
    W = len(U)
    oz = np.full((H, W), np.nan, np.float32)
    ox, oy, ov = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    n = z.shape[0]
    for j in range(W):
        top = -1.0
        v = -cerca
        primero = True
        while v < lejos:
            # a la cámara se le da la espalda: hacia delante es (−sa, −ca) si ella está en el azimut (sa, ca)
            x, y = -U[j] * ca - v * sa, U[j] * sa - v * ca
            a, b = (x + r) / p - .5, (r - y) / p - .5
            if 0 <= a < n - 1 and 0 <= b < n - 1:
                i, k = int(b), int(a)
                fi, fk = b - i, a - k
                h = (z[i, k] * (1 - fk) + z[i, k + 1] * fk) * (1 - fi) + (z[i + 1, k] * (1 - fk) + z[i + 1, k + 1] * fk) * fi
                q = ((h - base) * ce + v * se) * esc
                if primero:                                                     # lo que ya estaba por debajo del encuadre no se rellena
                    top, primero = max(q, -1.0), False
                if q > top:
                    for m in range(max(0, int(top + 1)), min(H, int(q + 1))):
                        oz[m, j], ox[m, j], oy[m, j], ov[m, j] = h, a, b, v
                    top = q
            v += paso
    return oz, ox, oy, ov


def pua(i, W=420, H=460, ss=3):
    """→ (H, W): altura, luz, nieve y máscara de un pico, con la fila 0 en la orilla y la cima hacia abajo (como se ve en el agua)"""
    n, la, lo, alt, az, lejos = PICOS[i]
    r, p = 9000, 20
    z = trozo(la, lo, r, p)
    m = z.shape[0] // 2
    q = z[m - 20:m + 20, m - 20:m + 20]                                         # la cima del relieve, a su altura de verdad
    a, b = np.unravel_index(q.argmax(), q.shape)
    a, b = m - 20 + a, m - 20 + b
    yy, xx = np.mgrid[:z.shape[0], :z.shape[1]]
    d = np.hypot(yy - a, xx - b) * p
    z = blur(z, .6) + .7 * (z - blur(z, 2.5))
    dz = alt - float(z[a, b])
    z = z + F32(dz) * np.exp(-(d / max(150.0, 1.6 * abs(dz))) ** 1.2).astype(F32)
    g = np.radians(az)
    ca, sa = np.cos(g), np.sin(g)
    u0 = -(b - m + .5) * p * ca + (m - a - .5) * p * sa                          # la cima, en el centro de la púa
    U = (np.arange(W * ss) + .5 - W * ss / 2) / (E * ss) + u0
    e = np.radians(5.0)
    oz, ox, oy, ov = _barre(z, p, r, ca, sa, U, 6500.0, float(lejos), 9.0, np.sin(e), np.cos(e), BASE, E * ss, H * ss)
    gy, gx = np.gradient(blur(z, 1.0), p)
    N = np.stack([-gx, gy, np.ones_like(gx)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    M = np.isfinite(oz)
    f = lambda A: cv2.remap(A.astype(F32), ox, oy, cv2.INTER_LINEAR)
    nx, ny, nz = f(N[..., 0]), f(N[..., 1]), f(N[..., 2])
    # luz: por la derecha de quien mira, algo de frente y alta
    R_, F_ = (-ca, sa), (-sa, -ca)
    L = c_(*(.80 * np.array((R_[0], R_[1], 0)) - .34 * np.array((F_[0], F_[1], 0)) + np.array((0, 0, .50))))
    L /= np.linalg.norm(L)
    luz = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    nie = smooth(.36, .74, nz + .05 * f(blur(np.random.default_rng(i).standard_normal(z.shape).astype(F32), .8)))
    k = lambda A: cv2.resize(np.where(M, A, 0).astype(F32), (W, H), interpolation=cv2.INTER_AREA)
    m1 = k(np.ones_like(oz))
    w = np.maximum(m1, 1e-3)
    return dict(M=m1, luz=k(luz) / w, nie=k(nie) / w, alt=k(np.nan_to_num(oz)) / w, v=k(ov) / w)


def orden(Q):
    """de atrás adelante, de modo que ninguna púa le tape la punta a otra"""
    alto = [np.where(q['M'] > .5, np.arange(q['M'].shape[0])[:, None], 0).max(0) for q in Q]
    n, w = len(Q), len(alto[0])
    tapa = np.full((n, n), 999.0)                                                # cuánto le sobra a la punta de j si i pasa por delante
    for i in range(n):
        for j in range(n):
            u = w // 2 + DX * (j - i)
            if i != j and 0 <= u < w:
                tapa[i, j] = (PICOS[j][3] - BASE) * E - alto[i][u]
    quedan, o = list(range(n)), []
    while quedan:
        m = {j: min([tapa[i, j] for i in quedan if i != j] + [999]) for j in quedan}
        j = max(m, key=m.get)
        o.append(j)
        print(PICOS[j][0], round(m[j]), end=' · ')
        quedan.remove(j)
    print()
    return o


def _hace():
    H, W = 540, 1920
    r = np.random.default_rng(14)
    yy, xx = np.mgrid[:H, :W].astype(F32)
    # el agua sin luz: el cielo de septiembre visto del revés
    f = np.clip(yy / 540, 0, 1)[..., None]
    fondo = mix(c_(46, 92, 160), c_(15, 40, 108), f ** .7)
    man = blur(r.standard_normal((H, W)).astype(F32), 90, 10)
    fondo = fondo * (1 + .10 * np.clip(man / man.std(), -2, 2))[..., None]
    osc, luz = fondo.copy(), fondo.copy()
    quien, alt = np.full((H, W), -1, np.int8), np.zeros((H, W), F32)
    Q = [pua(i) for i in range(14)]
    for i in orden(Q):
        q = Q[i]
        h, w = q['M'].shape
        x0 = X0 + DX * i - w // 2
        a, b = max(x0, 0), min(x0 + w, W)
        s = (slice(0, h), slice(a - x0, b - x0))
        M = q['M'][s]
        u = np.arange(a, b) - X0 - DX * i
        M = M * smooth(205, 165, np.abs(u) * ~((i == 0) & (u < 0) | (i == 13) & (u > 0)))[None]      # por los lados se pierde donde ya lo tapan los otros
        l, n = q['luz'][s], q['nie'][s]
        d = np.clip((q['alt'][s] - BASE) / 3400, 0, 1)
        cerca = smooth(700, -1800, q['v'][s])
        at = 0 if i % 2 else 1                                                    # las de detrás, un punto más lejos
        ni = np.where((l > .42)[..., None], mix(c_(214, 206, 214), c_(255, 246, 230), smooth(.42, .85, l)[..., None]), mix(c_(66, 92, 156), c_(140, 158, 204), smooth(.05, .42, l)[..., None]))
        ro = mix(c_(40, 48, 84), c_(150, 122, 112), smooth(.10, .75, l)[..., None])
        A = mix(ro, ni, n[..., None])
        A = mix(A, c_(58, 92, 158), (.12 + .16 * at + .42 * smooth(.42, .02, d))[..., None])
        B = mix(mix(c_(16, 30, 76), c_(30, 50, 104), smooth(.1, .8, l)[..., None]), mix(c_(26, 48, 104), c_(62, 92, 158), smooth(.05, .8, l)[..., None]), n[..., None])
        B = mix(B, c_(30, 62, 128), (.10 + .22 * at + .40 * smooth(.42, .02, d))[..., None])
        t = (slice(0, h), slice(a, b))
        # donde una púa pasa por delante de otra, un filo de aire oscuro que las separa
        A = mix(A, B, smooth(.50, .20, d)[..., None])                              # la raíz de la púa se queda en el agua
        halo = np.clip(blur(M, 5.0) - M, 0, 1)[..., None] * 1.1
        for T, col, os_ in ((luz, A, c_(34, 60, 122)), (osc, B, c_(12, 28, 78))):
            T[t] = mix(T[t], os_, np.clip(halo * (quien[t] >= 0)[..., None], 0, .8))
            T[t] = mix(T[t], col, M[..., None])
        quien[t] = np.where(M > .5, i, quien[t])
        alt[t] = np.where(M > .5, d, alt[t])
    s = blur((quien >= 0).astype(F32), 1.5)[..., None]
    for T in (luz, osc):                                                         # el agua ablanda: las aristas van un punto más marcadas de lo que son
        T += s * (.85 * (T - np.stack([blur(T[..., k], 2.4) for k in range(3)], -1)) + .45 * (T - np.stack([blur(T[..., k], 9) for k in range(3)], -1)))
        np.clip(T, 4, 255, out=T)
    np.savez(os.path.join(CACHE, 'puas.npz'), osc=osc.astype(F32), luz=luz.astype(F32), quien=quien, alt=alt.astype(F32))


def puas():
    f = os.path.join(CACHE, 'puas.npz')
    if not os.path.exists(f):
        _hace()
    d = np.load(f)
    return {k: d[k] for k in d.files}


if __name__ == '__main__':
    _hace()
    d = puas()
    o = np.vstack([d['luz'][::-1], d['osc']])
    cv2.imwrite(os.path.join(CACHE, '..', 'salida', 'puas.jpg'), np.clip(o, 0, 255).astype(np.uint8)[..., ::-1], [1, 92])
