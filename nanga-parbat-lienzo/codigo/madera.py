"""madera.py — madera maciza calculada, no fotografiada.

Cada tabla o tronco se corta de un árbol imaginario: la médula, los anillos de crecimiento y las ramas que
nacen de ella (los nudos) son un campo en 3D, y la textura es lo que ese campo enseña en el plano de corte.
Por eso la veta rodea los nudos y la testa casa con la cara.

    tabla(L, An, seed)    → dict(alb, alt, rug)   cara de una tabla  (alt en metros)
    tronco(L, R, seed)    → dict(alb, alt, rug)   piel de un tronco descortezado, abierta en θ
"""
import numba as nb
import numpy as np

F32 = np.float32


# ---------------------------------------------------------------- ruido para coordenadas cualesquiera
@nb.njit(inline='always', fastmath=True)
def _h(i, j, k):
    n = (i * 374761393 + j * 668265263 + k * 2147483647 + 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 16)) * 2246822519) & 0xFFFFFFFF
    return ((n ^ (n >> 15)) & 0xFFFFFF) / 16777215.0


@nb.njit(inline='always', fastmath=True)
def _s(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


@nb.njit(fastmath=True)
def vn2(x, y, s):
    i, j = int(np.floor(x)), int(np.floor(y))
    u, v = _s(x - i), _s(y - j)
    a = _h(i, j, s) + (_h(i + 1, j, s) - _h(i, j, s)) * u
    b = _h(i, j + 1, s) + (_h(i + 1, j + 1, s) - _h(i, j + 1, s)) * u
    return a + (b - a) * v


@nb.njit(fastmath=True)
def vn3(x, y, z, s):
    k = int(np.floor(z))
    w = _s(z - k)
    a = vn2(x, y, s + 7919 * k)
    return a + (vn2(x, y, s + 7919 * (k + 1)) - a) * w


@nb.njit(fastmath=True)
def fb2(x, y, s, o):
    a, t, n = 0.5, 0.0, 0.0
    for q in range(o):
        t += a * vn2(x, y, s + 101 * q)
        n += a
        x, y, a = x * 2.03 + 3.1, y * 2.03 + 1.7, a * 0.5
    return t / n


@nb.njit(fastmath=True)
def fb3(x, y, z, s, o):
    a, t, n = 0.5, 0.0, 0.0
    for q in range(o):
        t += a * vn3(x, y, z, s + 101 * q)
        n += a
        x, y, z, a = x * 2.03 + 3.1, y * 2.03 + 1.7, z * 2.03 + 0.7, a * 0.5
    return t / n


@nb.njit(inline='always', fastmath=True)
def sm(a, b, x):
    t = (x - a) / (b - a)
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return t * t * (3 - 2 * t)


def nudos(L, rng, cada=0.42, por=4, vb=(0.10, 0.23), vivo=0.55):
    """verticilos de un pino: (a0, dir_a, dir_y, dir_z, vb, muerto_desde)"""
    out = []
    a = rng.uniform(-0.3, 0.2)
    while a < L + 0.3:
        w0 = rng.uniform(0, 2 * np.pi)
        n = rng.integers(max(1, por - 2), por + 2)
        for i in range(n):
            w = w0 + 2 * np.pi * i / n + rng.normal(0, 0.35)
            up = np.radians(rng.uniform(8, 32))
            tam = rng.uniform(*vb) * (0.55 if rng.random() < 0.35 else 1.0)
            muerto = 1.0 if rng.random() < vivo else rng.uniform(0.035, 0.075)
            out.append((a + rng.normal(0, 0.025), np.sin(up), np.cos(up) * np.cos(w), np.cos(up) * np.sin(w), tam, muerto, rng.uniform(0, 100)))
        a += cada * rng.uniform(0.55, 1.5)
    return np.array(out, np.float64)


@nb.njit(parallel=True, fastmath=True, cache=True)
def _corta(A, Y, Z, N, seed, anillo, retuerce, T, K, B, F, R_):
    """para cada punto (A a lo largo; Y, Z en la sección): fase de anillo T, cuánto es nudo K, borde de nudo B,
    fibra F, y radio R_"""
    h, w = A.shape
    for i in nb.prange(h):
        for j in range(w):
            a, y, z = A[i, j], Y[i, j], Z[i, j]
            y += 0.012 * (vn2(a * 0.55, 0.3, seed + 1) - 0.5) + 0.0035 * (vn2(a * 2.1, 0.3, seed + 3) - 0.5)
            z += 0.012 * (vn2(a * 0.55, 7.3, seed + 2) - 0.5) + 0.0035 * (vn2(a * 2.1, 7.3, seed + 4) - 0.5)
            r = np.sqrt(y * y + z * z) + 1e-6
            cy, cz = y / r, z / r
            ts = r * (1 + 0.16 * (vn3(cy * 1.3 + 5, cz * 1.3 + 5, a * 0.42, seed + 5) - 0.5))
            ts += 0.0022 * (fb3(a * 2.2, y * 34, z * 34, seed + 6, 2) - 0.5)
            # coordenada a lo ancho de la fibra: el ángulo por el radio (sirve en caras planas y curvas)
            th = np.arctan2(cz, cy) * r + retuerce * a
            psi = th
            t, kn, bo = ts, 0.0, 0.0
            for q in range(N.shape[0]):
                va = a - N[q, 0]
                if va < -0.25 or va > 0.40:
                    continue
                s = va * N[q, 1] + y * N[q, 2] + z * N[q, 3]
                if s < 0.002:
                    continue
                pa, py, pz = va - s * N[q, 1], y - s * N[q, 2], z - s * N[q, 3]
                d = np.sqrt(pa * pa + py * py + pz * pz)
                an = np.arctan2(pa, py * N[q, 3] - pz * N[q, 2])
                d *= 1 + 0.16 * (vn2(np.cos(an) * 1.6 + 3 + N[q, 6], np.sin(an) * 1.6 + s * 14, seed + 9) - 0.5)
                Rk = N[q, 4] * ts                       # radio del nudo a esta profundidad
                if Rk < 1e-4:
                    continue
                x = d / Rk
                # la fibra rodea al nudo como el agua a una piedra
                pt = py * N[q, 3] * -1 + pz * N[q, 2]
                rho = np.sqrt((pa / 1.9) ** 2 + pt * pt + 1e-9) / Rk
                if rho < 7:
                    psi += -pt * (1.0 / max(rho * rho, 0.75)) * (1 - sm(4.0, 7.0, rho)) * -1.0
                rx = np.sqrt((pa / 1.7) ** 2 + (d * d - pa * pa if d * d > pa * pa else 0.0)) / Rk
                if x > 1:
                    e = rx if rx > 1 else 1.0
                    t -= ts * 0.075 * np.exp(-(e - 1) * 1.75)
                    if ts > N[q, 5]:                    # rama muerta: corteza atrapada en el borde
                        bo = max(bo, np.exp(-((d - Rk) / (0.0011 + 0.02 * Rk)) ** 2))
                    bo = max(bo, 0.40 * np.exp(-((d - Rk) / (0.0014 + 0.10 * Rk)) ** 2))
                else:
                    k = sm(1.0, 0.90, x)
                    if k > kn:
                        kn = k
                        t = d / N[q, 4] * 0.34 + 0.35 * s
                    if ts > N[q, 5]:
                        bo = max(bo, np.exp(-((d - Rk) / (0.0011 + 0.02 * Rk)) ** 2))
            T[i, j] = (t + 0.0065 * (vn2(t * 95, 0.5, seed + 11) - 0.5)) / anillo
            K[i, j], B[i, j], R_[i, j] = kn, bo, ts
            F[i, j] = (0.55 * fb2(a * 9, psi * 900, seed + 21, 2) + 0.45 * fb2(a * 26, psi * 2600, seed + 23, 2))


@nb.njit(parallel=True, fastmath=True, cache=True)
def _viste(A, Q, T, K, B, F, seed, envej, contraste, alb, alt, rug):
    """de los campos al color, la altura (m) y la rugosidad. Q: coordenada a lo ancho, en metros"""
    h, w = A.shape
    cl = np.array([0.610, 0.405, 0.205])                # albura clara (lineal)
    os_ = np.array([0.300, 0.140, 0.052])               # madera tardía
    nu = np.array([0.150, 0.060, 0.022])
    gr = np.array([0.235, 0.205, 0.175])                # gris de los años
    for i in nb.prange(h):
        for j in range(w):
            a, q = A[i, j], Q[i, j]
            t = T[i, j]
            n = np.floor(t)
            f = t - n
            tarde = sm(0.25, 0.90, f) * (1 - sm(0.925, 1.0, f))
            amp = (0.45 + 0.55 * _h(int(n), 3, seed)) * contraste
            fi = F[i, j] - 0.5
            m = tarde * amp + 0.42 * fi
            m = 0.0 if m < 0 else 1.0 if m > 1 else m
            m *= 1 - 0.45 * K[i, j]
            g1 = fb2(a * 1.1, q * 3.2, seed + 31, 4)
            g2 = fb2(a * 6.0, q * 26, seed + 33, 3)
            vet = fb2(a * 1.6, q * 48, seed + 35, 3)     # vetas largas de resina y humo
            k = K[i, j]
            osc = (1 - 0.46 * envej * sm(0.35, 0.80, g1)) * (1 - 0.30 * envej * sm(0.45, 0.85, vet)) * (0.90 + 0.20 * g2)
            osc *= 1 + 0.26 * fi
            gris = envej * 0.42 * sm(0.42, 0.72, fb2(a * 0.9 + 9, q * 7, seed + 37, 4))
            for c in range(3):
                v = cl[c] + (os_[c] - cl[c]) * m
                kk = nu[c] * (1.15 - 0.55 * tarde + 0.5 * fi)
                v += (kk - v) * (0.86 * k)
                v *= 1 - 0.86 * B[i, j]
                v += (gr[c] * (1 - 0.35 * m) - v) * gris * (1 - 0.6 * k)
                alb[i, j, c] = v * osc
            alt[i, j] = 0.00022 * tarde * amp + 0.00016 * fi + 0.00095 * sm(0.05, 0.9, k) - 0.0006 * B[i, j] + 0.0010 * (g1 - 0.5) + 0.0005 * (g2 - 0.5)
            r = 0.60 + 0.16 * (g2 - 0.5) - 0.12 * m - 0.16 * k + 0.14 * gris
            rug[i, j] = 0.22 if r < 0.22 else 0.95 if r > 0.95 else r


def _grietas(alb, alt, rug, pxm_a, pxm_q, L, An, rng, n, largo=(0.3, 1.6), ancho=(0.0006, 0.0035), hondo=0.006, periodico=False):
    """fendas de secado: siguen la fibra, se afilan en las puntas"""
    h, w = alt.shape
    for _ in range(n):
        l_ = rng.uniform(*largo)
        a0 = rng.uniform(-0.2 * l_, L - 0.4 * l_)
        q0 = rng.uniform(0, An)
        an = rng.uniform(*ancho) * (0.6 + 0.4 * l_ / largo[1])
        i0, i1 = max(int(a0 * pxm_a), 0), min(int((a0 + l_) * pxm_a), w - 1)
        if i1 - i0 < 20:
            continue
        x = np.arange(i0, i1)
        f = (x / pxm_a - a0) / l_
        k = max(int(l_ / 0.10), 3)
        q = q0 + np.interp(f, np.linspace(0, 1, k), np.cumsum(rng.normal(0, 0.0016, k)))
        q = q + np.interp(f, np.linspace(0, 1, k * 9), rng.normal(0, 0.00045, k * 9))
        wd = an * np.sin(np.pi * np.clip(f, 0.002, 0.998)) ** 0.6 * np.interp(f, np.linspace(0, 1, k * 4), rng.uniform(0.35, 1.2, k * 4))
        R = max(int(np.ceil(an * 3.2 * pxm_q)) + 2, 3)
        for d in range(-R, R + 1):
            yy = np.round(q * pxm_q).astype(int) + d
            dist = np.abs(yy / pxm_q - q)
            if periodico:
                yy = yy % h
                ok = np.ones(len(x), bool)
            else:
                ok = (yy >= 0) & (yy < h)
            m = np.clip(1.15 - dist / np.maximum(wd * 0.5, 0.35 / pxm_q), 0, 1)
            m = m * np.clip(wd * pxm_q * 1.6, 0.25, 1)
            s = np.clip(1 - dist / np.maximum(wd * 2.4, 1.6 / pxm_q), 0, 1) ** 2 * 0.30
            y_, x_ = yy[ok], x[ok]
            alb[y_, x_] *= (1 - 0.90 * np.maximum(m, s)[ok])[:, None]
            alt[y_, x_] = np.minimum(alt[y_, x_], -hondo * m[ok] * np.clip(wd[ok] / 0.002, 0.2, 1.4))
            rug[y_, x_] = np.maximum(rug[y_, x_], 0.9 * m[ok])


def tabla(L, An, seed, pxm=1500, anillo=0.0024, envej=0.8, contraste=0.85, corte=None, grietas=3, nud=None, retuerce=0.0):
    """cara de una tabla de L × An metros. corte = (y0, z0): dónde pasa el plano respecto a la médula"""
    rng = np.random.default_rng(seed)
    w, h = int(L * pxm), int(An * pxm)
    A, Q = np.meshgrid((np.arange(w) + 0.5) / pxm, (np.arange(h) + 0.5) / pxm)
    y0, z0 = corte if corte is not None else (rng.uniform(-0.75, -0.25) * An, rng.uniform(0.018, 0.085))
    Y = Q + y0
    Z = np.full_like(Y, z0) + 0.006 * (A / L - 0.5) * rng.uniform(-1, 1)
    N = nudos(L, rng) if nud is None else nud
    T, K, B, F, R_ = (np.empty((h, w)) for _ in range(5))
    _corta(A, Y, Z, N, int(seed) % 9973, anillo * rng.uniform(0.8, 1.25), retuerce, T, K, B, F, R_)
    alb, alt, rug = np.empty((h, w, 3)), np.empty((h, w)), np.empty((h, w))
    _viste(A, Q, T, K, B, F, int(seed) % 9973 + 50, envej, contraste, alb, alt, rug)
    if grietas:
        _grietas(alb, alt, rug, pxm, pxm, L, An, rng, grietas, (0.15, 0.9), (0.0005, 0.0022), 0.004)
    return dict(alb=alb.astype(F32), alt=alt.astype(F32), rug=rug.astype(F32), nudo=K.astype(F32))


def tronco(L, R, seed, pxa=1150, nq=1024, envej=1.0, grietas=16):
    """piel de un tronco descortezado a cuchilla: facetas largas, nudos en relieve, fendas y restos de corteza.
    Devuelve los mapas abiertos en θ (filas) y a lo largo (columnas), y `radio` en metros."""
    rng = np.random.default_rng(seed)
    w, h = int(L * pxa), nq
    pxq = h / (2 * np.pi * R)
    A, th = np.meshgrid((np.arange(w) + 0.5) / pxa, (np.arange(h) + 0.5) / h * 2 * np.pi)
    a1 = np.arange(w) / pxa
    # facetas de la cuchilla
    r = np.full((h, w), 1e3)
    nf = rng.integers(9, 13)
    for i in range(nf):
        c = 2 * np.pi * i / nf + rng.normal(0, 0.10) + 0.10 * np.interp(a1, np.linspace(0, L, 6), rng.normal(0, 1, 6))
        prof = R * (0.985 + 0.018 * np.interp(a1, np.linspace(0, L, int(L * 3) + 4), rng.random(int(L * 3) + 4)))
        cs = np.cos((th - c[None, :] + np.pi) % (2 * np.pi) - np.pi)
        r = np.minimum(r, np.where(cs > 0.3, prof[None, :] / np.maximum(cs, 0.3), 1e3))
    r = np.minimum(r, R * 1.012)
    for i in range(3):                                   # suaviza las aristas de las facetas
        r = (np.roll(r, 5, 0) + np.roll(r, -5, 0) + 2 * r) / 4
    N = nudos(L, rng, cada=0.36, por=4, vb=(0.10, 0.20))
    s = int(seed) % 9973
    T, K, B, F, R_ = (np.empty((h, w)) for _ in range(5))
    _corta(A, r * np.cos(th), r * np.sin(th), N, s, 0.0021 * rng.uniform(0.85, 1.2), 0.03 * rng.normal(), T, K, B, F, R_)
    alb, alt, rug = np.empty((h, w, 3)), np.empty((h, w)), np.empty((h, w))
    Q = th * R
    _viste(A, Q, T, K, B, F, s + 50, envej, 0.62, alb, alt, rug)
    _corteza(A, th, F, s, alb, alt, rug)
    _grietas(alb, alt, rug, pxa, pxq, L, 2 * np.pi * R, rng, grietas, (0.35, 2.6), (0.0008, 0.0050), 0.011, True)
    import cv2
    hum = cv2.GaussianBlur(K, (0, 0), 0.010 * pxa)       # el tronco se abulta en los nudos
    radio = r + 0.0065 * hum
    return dict(alb=alb.astype(F32), alt=alt.astype(F32), rug=rug.astype(F32), radio=radio.astype(F32), nudo=K.astype(F32))


@nb.njit(parallel=True, fastmath=True, cache=True)
def _corteza(A, th, F, seed, alb, alt, rug):
    """restos de corteza interior: vetas pardas y rojizas, más donde la cuchilla no entró"""
    h, w = A.shape
    for i in nb.prange(h):
        for j in range(w):
            a, c, s = A[i, j], np.cos(th[i, j]), np.sin(th[i, j])
            m = 0.62 * fb3(a * 1.7, c * 2.1 + 5, s * 2.1 + 5, seed + 61, 4) + 0.38 * fb3(a * 5.5, c * 17, s * 17, seed + 63, 3)
            k = sm(0.545, 0.640, m + 0.22 * (F[i, j] - 0.5))
            n = fb3(a * 9, c * 26, s * 26, seed + 65, 2)
            col = (0.120 + 0.060 * n, 0.056 + 0.034 * n, 0.028 + 0.018 * n)
            for q in range(3):
                alb[i, j, q] += (col[q] - alb[i, j, q]) * 0.72 * k
            alt[i, j] += 0.0011 * k * (0.6 + 0.8 * n)
            rug[i, j] += (0.86 - rug[i, j]) * 0.7 * k


def a_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4, where=x > 0, out=np.zeros_like(x)) - 0.055)


if __name__ == '__main__':
    import sys
    import time

    from PIL import Image
    d = sys.argv[1]
    t = time.time()
    a = tabla(2.2, 0.20, 5)
    b = tabla(2.2, 0.20, 12, corte=(-0.10, 0.03))
    c = tronco(3.0, 0.115, 3)
    print('compila + 3 piezas', round(time.time() - t, 1), 's', a['alb'].shape, c['alb'].shape)
    img = np.concatenate([a['alb'], b['alb']], 0)
    Image.fromarray((a_srgb(img) * 255).astype(np.uint8)).resize((1650, 450), Image.LANCZOS).save(d + '/mad_tablas.png')
    Image.fromarray((a_srgb(a['alb'][:, :1000]) * 255).astype(np.uint8)).save(d + '/mad_detalle.png')
    Image.fromarray((a_srgb(c['alb']) * 255).astype(np.uint8)).resize((1650, 490), Image.LANCZOS).save(d + '/mad_tronco.png')
