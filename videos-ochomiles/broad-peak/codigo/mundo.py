"""mundo.py — pinceladas clavadas en la montaña: cada trazo es una curva de tres dimensiones sobre el relieve real.

Un cuadro normal se pinta mirando desde un sitio. Aquí la cámara se mueve, así que cada pincelada vive en la ladera (sigue la
caída del agua, mide metros y no píxeles) y en cada fotograma se proyecta de nuevo. La montaña gira y el pincel gira con ella.
"""
import cv2
import numpy as np
from numba import njit, prange

import relieve as R
import superficie as S
from base import F32, Ctx, blur, lum, mix, smooth
from pintor import LARGO, dibuja

c_ = lambda *a: np.array(a, F32)
K = 6                                                      # puntos de cada curva


# ---------------------------------------------------------------- color del terreno, visto desde arriba
def tinta(az, el, nieve, roca, alba=None, seed=5, frio=0.0, nombre=None):
    """mapa de color de la malla fina con el sol en (az, el). nieve, roca: (sombra, luz). alba: (z0, z1), por debajo de z0 ya no hay sol"""
    m = S.malla_viva()
    l = S.luz(m, az, el)
    g = Ctx(S.NX, S.NY, seed)
    z, pe, ni, br, ve = m['z'], m['pend'], m['nieve'], m['brillo'], m['veta']
    luz = l['lam'] * (1 - 0.95 * l['sh'])
    if alba:
        luz = luz * smooth(alba[0], alba[1], z + 260 * (g.fbm(18, 4) - 0.5))
    lit = smooth(0.06, 0.46, luz)
    fino, med = g.vnoise(700), g.fbm(160, 3)
    cos = np.clip((z - blur(z, 8.0)) / 11.0, -1, 1)
    rs = 0.60 * pe + 0.30 * cos + 0.10 * (0.5 - med) + 0.20 * (0.5 - fino) - 1.0 * br + 0.30 * np.clip(ve, -1.8, 1.8) + 0.25 * smooth(6200, 5000, z)
    ro = np.clip(smooth(1.10, 1.42, rs), 0, 1) * (1 - 0.75 * smooth(0.60, 0.32, pe))
    nv = mix(c_(*nieve[0]), c_(*nieve[1]), lit[..., None])
    nv = nv * (0.90 + 0.40 * (l['cie'] - 0.6) * (1 - lit))[..., None]
    rc = mix(c_(*roca[0]), c_(*roca[1]), lit[..., None]) * (0.80 + 0.40 * fino + 0.25 * np.clip(br, -.5, .5))[..., None]
    C = nv + (rc - nv) * ro[..., None]
    ao = l['ao']
    C = C * (1 - 0.40 * ao)[..., None] + c_(18, 30, 62) * (0.28 * ao)[..., None]
    return C.astype(F32), lit.astype(F32), ro.astype(F32)


@njit(parallel=True, fastmath=True, cache=True)
def _bil(a, u, v, o):
    H, W, n = a.shape[0], a.shape[1], a.shape[2]
    for k in prange(len(u)):
        x, y = min(max(u[k], 0.0), W - 1.001), min(max(v[k], 0.0), H - 1.001)
        j, i = int(x), int(y)
        p, q = x - j, y - i
        for c in range(n):
            o[k, c] = (a[i, j, c] * (1 - p) + a[i, j + 1, c] * p) * (1 - q) + (a[i + 1, j, c] * (1 - p) + a[i + 1, j + 1, c] * p) * q


def _muestra(a, x, y):
    """bilineal en coordenadas UTM"""
    u, v = ((x - S.X0) / S.P - 0.5).ravel().astype(F32), ((S.Y1 - y) / S.P - 0.5).ravel().astype(F32)
    b = a.reshape(a.shape[0], a.shape[1], -1)
    o = np.empty((len(u), b.shape[2]), F32)
    _bil(b, u, v, o)
    return o.reshape(np.shape(x) + a.shape[2:])


def siembra(C, niveles, caja, seed=3, tol=95):
    """reparte trazos por el terreno. niveles: [(ancho_m, umbral)] de grueso a fino; caja: (x0, y0, x1, y1) en metros UTM"""
    m, r = S.malla_viva(), np.random.default_rng(seed)
    out = []
    x0, y0, x1, y1 = caja
    ant = None
    for n, (w, thr) in enumerate(niveles, 1):
        cel = 0.72 * w
        nx, ny = int((x1 - x0) / cel), int((y1 - y0) / cel)
        gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
        x = (x0 + (gx + r.random(gx.shape)) * cel).ravel()
        y = (y0 + (gy + r.random(gy.shape)) * cel).ravel()
        pe = _muestra(m['pend'], x, y)
        # en las paredes un metro de mapa son varios de ladera: hacen falta más pinceladas
        extra = np.repeat(np.arange(len(x)), 1 + r.poisson(np.clip(np.sqrt(1 + pe * pe) - 1, 0, 4)))
        x, y = x[extra] + r.normal(0, .3 * cel, len(extra)), y[extra] + r.normal(0, .3 * cel, len(extra))
        c = _muestra(C, x, y)
        if ant is not None:                                # lo fino, solo donde lo grueso se queda corto
            e = np.abs(c - _muestra(ant, x, y)).mean(1)
            k = e > thr
            x, y, c = x[k], y[k], c[k]
        ant = blur(C, 0.42 * w / S.P)
        N = len(x)
        # el pincel baja por la ladera; en lo llano se cruza
        L = w * r.uniform(2.6, 5.6, N) * (1.15 if n < 3 else 1.0)
        sg = r.choice([-1.0, 1.0], N)
        P = np.empty((N, K, 3), F32)
        px, py, vivo, d = x.copy(), y.copy(), np.ones(N, bool), (L / (K - 1))
        gi = r.normal(0, .16, N)
        for k in range(K):
            P[:, k, 0], P[:, k, 1], P[:, k, 2] = px, py, _muestra(m['z'], px, py)
            vx, vy, pp = _muestra(m['vx'], px, py), _muestra(m['vy'], px, py), _muestra(m['pend'], px, py)
            t = smooth(0.18, 0.42, pp)
            ux, uy = vx * t + vy * (1 - t), -(vy * t - vx * (1 - t))      # vy de la malla va hacia abajo en la imagen
            ux, uy = ux * np.cos(gi) - uy * np.sin(gi), ux * np.sin(gi) + uy * np.cos(gi)
            q = d / np.sqrt(1 + (pp * t) ** 2) * sg
            nx_, ny_ = px + ux * q, py + uy * q
            vivo &= np.abs(_muestra(C, nx_, ny_) - c).sum(1) < tol
            px, py = np.where(vivo, nx_, px), np.where(vivo, ny_, py)
        z = m['z']
        ex = 6.0
        nor = np.stack([-(_muestra(z, x + ex, y) - _muestra(z, x - ex, y)) / (2 * ex), -(_muestra(z, x, y + ex) - _muestra(z, x, y - ex)) / (2 * ex), np.ones(N)], -1)
        nor /= np.linalg.norm(nor, axis=1, keepdims=True)
        osc = np.clip(0.40 + lum(c) / 130, 0, 1)[:, None]
        col = np.clip(c + (r.normal(0, 8, (N, 1)) + np.clip(r.normal(0, 4.5, (N, 3)), -7, 7)) * osc, 0, 255)
        out.append(dict(Q=P, w=np.full(N, w, F32) * r.uniform(.85, 1.15, N).astype(F32), col=col.astype(F32), niv=np.full(N, n, np.uint8), nor=nor.astype(F32), sem=r.integers(0, 2 ** 31, N).astype(np.uint32)))
    return {k: np.concatenate([o[k] for o in out]) for k in out[0]}


# ---------------------------------------------------------------- cámara
class Ojo:
    """cámara libre en metros UTM. mira: punto; hfov en grados; desv: corrimiento del centro (fracción del cuadro)"""

    def __init__(self, W, H, o, mira, hfov, desv=(0.0, 0.0), giro=0.0):
        self.W, self.H, self.f = W, H, W / 2 / np.tan(np.radians(hfov) / 2)
        self.cx, self.cy = W / 2 + desv[0] * W, H / 2 + desv[1] * H
        self.o = np.array(o, float)
        d = np.array(mira, float) - self.o
        d /= np.linalg.norm(d)
        r = np.cross(d, (0, 0, 1.0))
        r /= np.linalg.norm(r)
        u = np.cross(r, d)
        g = np.radians(giro)
        r, u = r * np.cos(g) + u * np.sin(g), u * np.cos(g) - r * np.sin(g)
        self.M = np.stack([r, u, d], 1)

    def pon(self, P):
        """(…, 3) metros → (…, 2) píxeles y profundidad"""
        d = P - self.o
        d[..., 2] -= (d[..., 0] ** 2 + d[..., 1] ** 2) / (2 * R.R_EF)
        c = d @ self.M
        z = np.maximum(c[..., 2], 1.0)
        return np.stack([self.cx + self.f * c[..., 0] / z, self.cy - self.f * c[..., 1] / z], -1).astype(F32), c[..., 2].astype(F32)

    def fondo(self, k=2, dmax=60000.0):
        """distancia al terreno a 1/k de resolución (0 = cielo)"""
        m, b = S.malla_viva(), R.malla_viva()
        return S._mira(m['z'], b, self.W // k, self.H // k, self.o[0], self.o[1], self.o[2], self.M, self.f / k, self.cx / k, self.cy / k, dmax, m['zmax'])


def visibles(ojo, h, D, k=2, bruma=None, wmin=1.2, wmax=60.0, tope=None):
    """proyecta la siembra y se queda con lo que se ve. → registro listo para pintor.dibuja, de lejos a cerca dentro de cada nivel"""
    P, z = ojo.pon(h['Q'].astype(np.float64))
    c = P.mean(1)
    zc = z.mean(1)
    Hk, Wk = D.shape
    ix, iy = (c[:, 0] / k).astype(int), (c[:, 1] / k).astype(int)
    ok = (zc > 50) & (ix >= -40) & (iy >= -40) & (ix < Wk + 40) & (iy < Hk + 40)
    if tope:                                               # de cerca, los brochazos de lejos no son pinceladas sino losas: fuera
        ok &= h['w'] * ojo.f < tope * np.maximum(zc, 1)
    jx, jy = np.clip(ix, 0, Wk - 1), np.clip(iy, 0, Hk - 1)
    d = np.linalg.norm(h['Q'][:, K // 2].astype(np.float64) - ojo.o, axis=1)
    Dm = np.where(D > 0, D, 1e9)
    ok &= d < Dm[jy, jx] * 1.004 + 14
    v = (h['Q'][:, 0].astype(np.float64) - ojo.o)
    ok &= (v * h['nor']).sum(1) < 0.02 * d
    # el pincel gordo no se sale de su silueta: se mide lo que falta hasta el borde
    L = np.log(np.where(D > 0, D, 2e5))
    borde = (np.abs(cv2.Laplacian(L.astype(F32), cv2.CV_32F, ksize=1)) > 0.05).astype(np.uint8)
    dist = cv2.distanceTransform(1 - borde, cv2.DIST_L2, 3) * k
    i = np.nonzero(ok)[0]
    w = h['w'][i] * ojo.f / zc[i]
    qx, qy = np.clip((P[i][..., 0] / k).astype(int), 0, Wk - 1), np.clip((P[i][..., 1] / k).astype(int), 0, Hk - 1)
    libre = dist[qy, qx].min(1)
    w2 = np.minimum(w, 1.7 * libre + 2.6)
    q = w2 > np.maximum(0.30 * w, wmin)
    i, w2 = i[q], np.minimum(w2[q], wmax)
    col = h['col'][i]
    if bruma is not None:
        col = bruma(col, d[i], h['Q'][i, 0, 2])
    o = np.lexsort((-zc[i], h['niv'][i]))
    i, w2, col = i[o], w2[o], col[o]
    n = len(i)
    seco = np.array([0, .75, .55, .40, .28, .15, .1], F32)[h['niv'][i]]
    return dict(P=P[i].reshape(-1, 2), ini=np.arange(n, dtype=np.int64) * K, cnt=np.full(n, K, np.int32), w0=w2.astype(F32), w1=w2.astype(F32), c0=col.astype(F32), c1=col.astype(F32),
                tipo=np.zeros(n, np.uint8), fase=h['niv'][i], sem=h['sem'][i], seco=seco, masc=np.zeros(n, np.int8), id=i)
