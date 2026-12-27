"""vista.py — lo que se ve desde un sitio de verdad: cámara horizontal sobre las mallas, sol con sombras, aire y cielo.

    python3 vista.py mira lago cara …      → bocetos sin pintar, en salida/

La cámara nunca se inclina: `hor` dice a qué altura del cuadro cae el horizonte. Así cada columna del cuadro es un rumbo, y la mitad de abajo de la
pantalla, que es el agua, sale de darle la vuelta a la de arriba.
"""
import os
import sys

import cv2
import numpy as np
from numba import njit, prange

import relieve as R
from base import F32, Ctx, blur, lum, mix, smooth

c_ = lambda *a: np.array(a, F32)
_F, _MD, _G = (R.MALLAS[k] for k in ('fina', 'media', 'gruesa'))


@njit(fastmath=True, inline='always')
def _bil(a, x0, y1, p, x, y):
    j, i = (x - x0) / p - .5, (y1 - y) / p - .5
    if j < 0 or i < 0 or j > a.shape[1] - 2 or i > a.shape[0] - 2:
        return -1e5
    q, k = int(j), int(i)
    u, v = j - q, i - k
    return (a[k, q] * (1 - u) + a[k, q + 1] * u) * (1 - v) + (a[k + 1, q] * (1 - u) + a[k + 1, q + 1] * u) * v


@njit(fastmath=True, inline='always')
def _alt(f, m, g, x, y):
    if f.shape[0] > 1:
        z = _bil(f, _F[0], _F[3], _F[4], x, y)
        if z > -9e4:
            return z
    z = _bil(m, _MD[0], _MD[3], _MD[4], x, y)
    if z > -9e4:
        return z
    return _bil(g, _G[0], _G[3], _G[4], x, y)


@njit(parallel=True, fastmath=True, cache=True)
def _mira(fi, me, gr, W, H, ox, oy, oz, rum, f, cx, hor, dmax, zmax, dmin):
    """→ distancia horizontal a lo que se ve en cada píxel (0 = cielo)"""
    D = np.zeros((H, W), np.float32)
    for j in prange(W):
        a = (j + .5 - cx) / f
        az = rum + np.arctan(a)
        sx, sy, k = np.sin(az), np.cos(az), (1 + a * a) ** .5
        t = dmin
        for i in range(H - 1, -1, -1):
            tan = (hor - i - .5) / f / k
            t = max(dmin, t * .985 - 20)
            ant, dado = t, False
            while t < dmax:
                z = oz + tan * t + t * t / (2 * R.R_EF)
                if z > zmax and tan >= 0:
                    break
                s = z - _alt(fi, me, gr, ox + sx * t, oy + sy * t)
                if s < 0:
                    lo, hi = ant, t
                    for _ in range(13):
                        m = .5 * (lo + hi)
                        if oz + tan * m + m * m / (2 * R.R_EF) < _alt(fi, me, gr, ox + sx * m, oy + sy * m):
                            hi = m
                        else:
                            lo = m
                    D[i, j], t, dado = hi, lo, True
                    break
                ant = t
                t += max(4.0, .20 * s, .0006 * t)
            if not dado:
                break
    return D


@njit(parallel=True, fastmath=True, cache=True)
def _luz(fi, me, gr, X, Y, D, px, sx, sy, tan, ce, se, blando):
    """normal, sol y sombra en cada píxel → lambert sin sombra, sombra, pendiente, gradiente"""
    H, W = D.shape
    o = np.zeros((H, W, 5), np.float32)
    for i in prange(H):
        for j in range(W):
            d = D[i, j]
            if d <= 0:
                continue
            x, y = X[i, j], Y[i, j]
            e = max(7.0, d * px * 1.0)
            gx = (_alt(fi, me, gr, x + e, y) - _alt(fi, me, gr, x - e, y)) / (2 * e)
            gy = (_alt(fi, me, gr, x, y + e) - _alt(fi, me, gr, x, y - e)) / (2 * e)
            n = (1 + gx * gx + gy * gy) ** .5
            lam = max(0.0, (-gx * sx * ce - gy * sy * ce + se) / n)
            z0, m, t = _alt(fi, me, gr, x, y) + 4.0, -9.0, 30.0
            if lam > 0:
                while t < 16000:
                    m = max(m, (_alt(fi, me, gr, x + sx * t, y + sy * t) - z0 - t * tan) / (blando * t + 5))
                    if m > 1:
                        break
                    t *= 1.10
            s = min(max(m + .5, 0.0), 1.0)
            o[i, j, 0], o[i, j, 1], o[i, j, 2], o[i, j, 3], o[i, j, 4] = lam, s * s * (3 - 2 * s), (gx * gx + gy * gy) ** .5, gx, gy
    return o


class Sitio:
    """una cámara plantada en un punto real. ojo: (lat, lon, metros sobre el suelo) o (lat, lon, None, altitud); rumbo en grados; ancho: campo horizontal en grados"""

    def __init__(self, ojo, rumbo, ancho, W=1920, H=540, hor=540, cx=None, dmax=160000.0, dmin=60.0, fina=True):
        self.W, self.H, self.hor = W, H, hor
        self.f = 1920 / 2 / np.tan(np.radians(ancho) / 2)
        self.cx = W / 2 if cx is None else cx
        self.fi = R.malla('fina') if fina else None
        self.me, self.gr = R.malla('media'), R.malla('gruesa')
        z_ = (self.fi['z'] if fina else np.zeros((1, 1), F32), self.me['z'], self.gr['z'])
        self.z_ = z_
        x, y = R.utm(*ojo[:2])
        zs = float(_alt(*z_, x, y))
        self.o = (x, y, ojo[3] if len(ojo) > 3 else zs + ojo[2])
        self.rum = np.radians(rumbo)
        self.D = _mira(*z_, W, H, *self.o, self.rum, self.f, self.cx, float(hor), dmax, 8900.0, dmin)
        a = (np.arange(W) + .5 - self.cx) / self.f
        self.az = self.rum + np.arctan(a)
        self.X, self.Y = x + np.sin(self.az)[None] * self.D, y + np.cos(self.az)[None] * self.D
        self.Z = np.where(self.D > 0, self.o[2] + (hor - np.arange(H)[:, None] - .5) / self.f / np.sqrt(1 + a * a)[None] * self.D + self.D ** 2 / (2 * R.R_EF), 0).astype(F32)

    def muestra(self, k, fuera=0.0):
        """un mapa de las mallas, tal como cae en el cuadro: el fino donde lo hay; el medio, alrededor"""
        o = np.full((self.H, self.W), fuera, F32)
        for m, g in ((self.me, _MD), (self.fi, _F)):
            if m is None:
                continue
            u, v = ((self.X - g[0]) / g[4] - .5).astype(F32), ((g[3] - self.Y) / g[4] - .5).astype(F32)
            ny, nx = m['z'].shape
            q = (self.D > 0) & (u > 1) & (v > 1) & (u < nx - 2) & (v < ny - 2)
            a = m[k].astype(F32)
            s = cv2.remap(a, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            if s.ndim == 3 and o.ndim == 2:
                o = np.repeat(o[..., None], 3, 2)
            o = np.where(q[..., None] if s.ndim == 3 else q, s, o)
        return o.astype(F32)

    def pixel(self, lat, lon, z):
        x, y = R.utm(lat, lon)
        dx, dy = x - self.o[0], y - self.o[1]
        d = np.hypot(dx, dy)
        a = np.arctan2(dx, dy) - self.rum
        a = (a + np.pi) % (2 * np.pi) - np.pi
        return self.cx + self.f * np.tan(a), self.hor - self.f / np.cos(a) * (z - self.o[2] - d * d / (2 * R.R_EF)) / d, d

    def cresta(self):
        """la línea del cielo: fila del primer píxel de tierra en cada columna"""
        t = self.D > 0
        return np.where(t.any(0), t.argmax(0), self.H).astype(F32)


def dia(sol, luz, sombra, alto, bajo, bruma, lejos=42.0, nieve=0.0, rasante=0.0, cielo_k=1.0, claro=0.0):
    """sol: (rumbo, altura) en grados; luz y sombra: el color del sol y el del cielo en la nieve; alto, bajo: el cielo; bruma y lejos (km): el aire"""
    return dict(sol=sol, luz=luz, sombra=sombra, alto=alto, bajo=bajo, bruma=bruma, lejos=lejos, nieve=nieve, rasante=rasante, cielo_k=cielo_k, claro=claro)


def pinta_objetivo(s, di, seed=4, nubes=None):
    """la imagen que el pintor va a mirar → T, regiones, rumbo del pincel"""
    H, W, D = s.H, s.W, s.D
    a, e = np.radians(di['sol'][0]), np.radians(di['sol'][1])
    L = _luz(*s.z_, s.X, s.Y, D, 1 / s.f, np.sin(a), np.cos(a), np.tan(e), np.cos(e), np.sin(e), .035)
    g = Ctx(W, max(H, 540), seed)
    tierra = D > 0
    re = lambda q: q[:H] if q.shape[0] >= H else q
    pe, ve = L[..., 2], s.muestra('veta')
    vis, br, ao = s.muestra('vis', .16), s.muestra('brillo'), s.muestra('ao', .1)
    lej = np.where(s.muestra('vis', -1) < 0, smooth(5400, 6000, s.Z + 500 * (re(g.fbm(9, 3)) - .5)), 0)               # más allá del satélite, la nieve va por altura
    ni = np.maximum(s.muestra('nieve'), lej)
    alt = smooth(6000, 7000, s.Z)
    ni = np.clip(ni + (alt * .55 + di['nieve']) * smooth(2.1, .9, pe - .30 * ve), 0, 1)
    ni = np.clip(ni * smooth(2.7, 1.25, pe - .42 * ve - .25 * br), 0, 1)                                              # en lo empinado la nieve no agarra
    tin = np.where(s.muestra('vis', -1)[..., None] < 0, 1.0, s.muestra('tin', 1.0))
    tin = 1 + (tin - tin.mean(-1, keepdims=True)) * .8
    gr = re(g.fbm(120, 3))
    roca = c_(150, 134, 122) * (.50 + 2.0 * np.clip(vis, .05, .32))[..., None] * tin * (.90 + .20 * gr + .18 * np.clip(br, -.6, .6) + .08 * np.clip(ve, -1.6, 1.6))[..., None]
    pasto = smooth(5350, 4700, s.Z) * smooth(.40, .10, pe)
    roca = mix(roca, c_(186, 168, 120) * (.72 + .5 * gr + .10 * ve)[..., None], (.55 * pasto)[..., None])                   # la estepa seca
    luz, som = c_(*di['luz']) / 255, c_(*di['sombra']) / 255
    lit = (smooth(.03, .60, L[..., 0]) * (1 - L[..., 1]))[..., None]
    A = mix(roca, c_(246, 245, 241), ni[..., None])
    cie = (.52 + .48 / np.sqrt(1 + pe * pe))[..., None]
    T = A * (som * 1.02 * cie * (1 - .50 * ao[..., None]) * (1 - lit) + luz * (.60 + .48 * lit) * lit)
    f = (1 - np.exp(-(D / (di['lejos'] * 1000)) ** 1.3))[..., None]
    T = mix(T, c_(*di['bruma']), np.clip(f * (1.04 - .34 * smooth(4700, 7600, s.Z)[..., None]), 0, .94))                      # el aire pesa abajo: la cima sale limpia
    v = np.clip((s.hor - np.arange(H)) / 540, 0, 1.4)[:, None]
    n = re(g.fbm(1.6, 4, .45, 1.6))
    cielo = mix(c_(*di['bajo']), c_(*di['alto']), np.clip(smooth(.02, 1.0, v + .16 * (n - .5)) ** .85, 0, 1)[..., None])
    reg = np.where(tierra, np.where(D > 9000, np.where(s.Z > 5300, 2, 4), 5), 0).astype(np.uint8)
    if nubes is not None:
        cu, lz = nubes(s, g)
        cielo = mix(cielo, mix(mix(c_(*di['bajo']), c_(*di['alto']), .30) * .98, c_(*di['luz']) * .98, lz[..., None]), (cu * .9)[..., None])
        reg[(cu > .45) & ~tierra] = 1
    T = np.where(tierra[..., None], T, cielo)
    der = (-L[..., 3] / (pe + 1e-4)) * np.cos(s.az)[None] - (-L[..., 4] / (pe + 1e-4)) * np.sin(s.az)[None]
    ru = np.where(tierra, np.where(pe > .30, np.arctan2(pe, der), -.05), np.nan).astype(F32)
    s.L, s.ni = L, ni
    return np.clip(T, 0, 255).astype(F32), reg, ru


# la orilla del Paiku Tso, con el lago por delante: 60 km hasta la cima. No es el sitio desde donde lo pinta la web
ORILLA = (28.876, 85.628, 1.6)
ALBA = dia((112, 9), (255, 196, 150), (92, 116, 186), (24, 48, 122), (214, 170, 160), (150, 146, 186), 95)
MANANA = dia((128, 26), (255, 234, 206), (88, 118, 184), (22, 60, 150), (150, 182, 222), (150, 176, 216), 110)
TARDE = dia((262, 12), (255, 202, 150), (92, 104, 176), (30, 52, 130), (226, 188, 160), (170, 156, 184), 95)
LUNA = dia((250, 34), (150, 172, 226), (24, 34, 78), (8, 14, 40), (22, 36, 84), (22, 34, 78), 95)

SITIOS = dict(
    lago=dict(ojo=ORILLA, rumbo=165.8, ancho=12.6),
    lago2=dict(ojo=ORILLA, rumbo=165.8, ancho=17.5),
    cara=dict(ojo=(28.2742, 85.7590, None, 5900), rumbo=15.0, ancho=52, hor=560, dmin=300),          # la cara suroeste, desde el valle de Nyanang Phu: 1999 y 2016
    norte=dict(ojo=(28.4500, 85.8000, None, 6300), rumbo=190.0, ancho=42, hor=560, dmin=300),        # la vertiente norte, la de la ruta normal: 2023
    cumbre=dict(ojo=(28.3550, 85.7814, None, 8045), rumbo=100.0, ancho=52, hor=404, dmin=1500),      # lo que se ve hacia el este desde arriba del todo: 1964
)

if __name__ == '__main__':
    S = os.path.join(R.AQUI, '..', 'salida', '')
    os.makedirs(S, exist_ok=True)
    for n in sys.argv[2:]:
        n, _, lu = n.partition(':')
        s = Sitio(**SITIOS[n])
        T, reg, ru = pinta_objetivo(s, globals()[lu or 'MANANA'])
        cv2.imwrite(f'{S}b_{n}_{lu or "MANANA"}.jpg', T.astype(np.uint8)[..., ::-1], [1, 93])
        print(n, 'ojo a', round(s.o[2]), 'm ·', {k: tuple(round(float(q)) for q in s.pixel(*c)) for k, c in R.CIMAS.items()}, flush=True)
