"""pala.py — la nieve de la escena del 30 de julio: pinceladas clavadas en la ladera, de seis metros a un centímetro.

La cámara pasa de estar a cuatro metros de una persona a estar a sesenta de diez. Cada trazo mide metros, no píxeles: el que de lejos es un punto,
de cerca es un brochazo, y a cada distancia salen solo los que tienen tamaño de pincelada. La luz es la de verdad: el sol de las nueve roza la nieve.
"""
import os

import numpy as np
from numba import njit, prange

import fila as FI
import ladera as LD
import raster as RA
from base import F32, ramp, smooth
from motor import CACHE

K = 5                                                      # puntos de cada pincelada
ANCHOS = [5.6, 2.8, 1.4, .70, .35, .175, .0875, .044, .022, .011]
RADIO = [700, 520, 330, 200, 130, 100, 70, 0, 0, 0]         # hasta dónde se siembra cada una alrededor de la fila; 0 = solo junto a quien va delante
JUNTO = {7: 13.0, 8: 7.0, 9: 4.2}
_s = np.radians(LD.SOL)
AL_SOL = np.array([np.sin(_s[0]) * np.cos(_s[1]), np.sin(_s[1]), -np.cos(_s[0]) * np.cos(_s[1])])
LUZ = [(.00, (84, 108, 158)), (.09, (112, 138, 184)), (.17, (150, 172, 206)), (.24, (190, 204, 222)), (.30, (218, 224, 228)), (.38, (236, 233, 225)), (.48, (248, 240, 222)), (.62, (254, 246, 226))]
SOMBRA = np.array((92, 120, 184), F32)                     # la nieve a la que solo le da el cielo
F_ = FI.F_


def cuanto(px, nec=1.0):
    """qué parte de las pinceladas de ese ancho hace falta. Las gordas cubren; las finas, solo donde la gorda no llega a decir la forma (nec)"""
    cu = smooth(6.5, 12.0, px) * (.13 + .05 * smooth(12, 20, px))
    fi = smooth(2.2, 3.6, px) * (.012 + .30 * nec ** 1.5)
    return np.maximum(cu, fi) * smooth(72, 46, px)


def _rejilla(n, r):
    w = ANCHOS[n]
    c = .62 * w
    if RADIO[n]:
        a = RADIO[n]
        g = np.arange(-a, a, c)
        x, z = np.meshgrid(g, g)
        x, z = x.ravel(), z.ravel()
    else:
        a, o = JUNTO[n], LD.d_ * FI.sitio(0, 1.0)
        g = np.arange(-a, a, c)
        x, z = np.meshgrid(o[0] + g, o[2] + g)
        x, z = x.ravel(), z.ravel()
    return x + r.uniform(-.55, .55, len(x)) * c, z + r.uniform(-.55, .55, len(x)) * c


def siembra():
    f = CACHE + 'siembra_ladera26.npz'
    if os.path.exists(f):
        d = np.load(f)
        return {k: d[k] for k in d.files}
    r = np.random.default_rng(730)
    cams = [FI.camino(t)[0] for t in np.arange(0, 5.21, .13)]
    out = []
    for n, w in enumerate(ANCHOS):
        x, z = _rejilla(n, r)
        az = r.random(len(x)).astype(F32)
        va, nec = np.zeros(len(x), bool), np.empty(len(x), F32)
        for a in range(0, len(x), 400000):                                       # solo las que alguna vez se van a ver
            q = slice(a, a + 400000)
            P = np.stack([x[q], LD.suelo(x[q], z[q]), z[q]], -1)
            l1, l2 = (LD.normal(x[q], z[q], e * w)[0] @ AL_SOL for e in (.55, 2.2))
            nec[q] = np.clip(np.abs(l1 - l2) / .11, 0, 1)
            for c in cams:
                p = c.pon(P)
                px = w * c.f / np.maximum(p[:, 2], .05)
                m = 2.2 * px + 6
                va[q] |= (p[:, 2] > .3) & (p[:, 0] > -m) & (p[:, 0] < c.W + m) & (p[:, 1] > -m) & (p[:, 1] < c.H + m) & (az[q] < cuanto(px, nec[q]) + .02)
        x, z, az, nec = x[va], z[va], az[va], nec[va]
        N = len(x)
        nor, on = LD.normal(x, z, .55 * w)
        lam = nor @ AL_SOL
        # el rumbo del pincel: de lejos baja por la ladera; de cerca se cruza, como el viento; y donde la nieve hace forma, la sigue
        g = np.hypot(on[:, 0], on[:, 1])
        cr = np.arctan2(on[:, 0] * LD.d_[0] + on[:, 1] * LD.d_[2], -(on[:, 0] * LD.l_[0] + on[:, 1] * LD.l_[2]))       # la cresta de la onda, medida desde l_ hacia d_
        cae = np.radians(np.interp(np.log2(w), np.log2([.03, .09, .35, 3.0]), [14, 34, 66, 74]))
        cae = cae * np.where(r.random(N) < .82, 1, -1) + r.normal(0, .20, N)
        p = np.clip(g / .11, 0, .62)
        a = .5 * np.arctan2(np.sin(2 * cr) * p + np.sin(2 * cae) * (1 - p), np.cos(2 * cr) * p + np.cos(2 * cae) * (1 - p)) + r.normal(0, .10, N)
        L = w * r.uniform(3.2, 7.0, N)
        t = np.linspace(-.5, .5, K)[None]
        cu = r.normal(0, .10, N)[:, None]
        al, la = (t * np.sin(a)[:, None] + (t * t - .1) * cu * np.cos(a)[:, None]) * L[:, None], (t * np.cos(a)[:, None] - (t * t - .1) * cu * np.sin(a)[:, None]) * L[:, None]
        X = x[:, None] + LD.d_[0] * al + LD.l_[0] * la
        Z = z[:, None] + LD.d_[2] * al + LD.l_[2] * la
        P = np.stack([X, LD.suelo(X.ravel(), Z.ravel()).reshape(X.shape), Z], -1)
        c = ramp(LUZ, lam + r.normal(0, .016, N))
        s, v = LD.senda(x, z)
        c = c * (1 + r.normal(0, .022, (N, 1))) + np.clip(r.normal(0, 3.4, (N, 3)), -7, 7) + r.normal(0, 1, (N, 1)) * np.array((3.2, -.6, -3.4))       # unas tiran a rosa y otras a hielo
        out.append(dict(P=P.astype(F32), nor=nor.astype(F32), w=(w * r.uniform(.8, 1.2, N)).astype(F32), col=np.clip(c, 0, 255).astype(F32), lam=lam.astype(F32), az=az, niv=np.full(N, n, np.uint8), sem=r.integers(0, 2 ** 31, N).astype(np.uint32),
                        rum=a.astype(F32), nec=nec))
        print('   pala', w, N, flush=True)
    h = {k: np.concatenate([o[k] for o in out]) for k in out[0]}
    np.savez(f, **h)
    return h


def malla_polar(o, rmax=900, na=760, nr=330):
    """la ladera alrededor del pie de la cámara, más fina cuanto más cerca: para saber qué tapa a qué"""
    a = np.linspace(0, 2 * np.pi, na + 1)
    r = .30 * np.exp(np.linspace(0, np.log(rmax / .30), nr))
    A, R_ = np.meshgrid(a, r)
    x, z = o[0] + R_ * np.sin(A), o[2] + R_ * np.cos(A)
    lim = LD.L_ - 8
    x, z = np.clip(x, -lim, lim), np.clip(z, -lim, lim)
    V = np.stack([x, LD.suelo(x, z), z], -1).reshape(-1, 3).astype(F32)
    g = np.arange(x.size).reshape(x.shape)
    F = np.concatenate([np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:]], -1).reshape(-1, 3), np.stack([g[:-1, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 3)])
    return V, F.astype(np.int32)


def fondo(cam, k=3):
    """distancia a la ladera a 1/k de resolución (0 = no hay)"""
    V, F = malla_polar(cam.o)
    c = RA.CamaraB(cam.W // k, cam.H // k, cam.o, cam.o + cam.M[:, 2], cam.lente, cam.corr)
    Z, T = RA.traza(c, V, F)
    return np.where(T >= 0, Z, 0).astype(F32)


@njit(parallel=True, fastmath=True, cache=True)
def _ve(P, az, w, nor, o, M, f, cx, cy, D, k, W, H, S, z, px, ok):
    n, m = P.shape[0], P.shape[1]
    hk, wk = D.shape
    for i in prange(n):
        ok[i] = False
        c = m // 2
        a, b, e = P[i, c, 0] - o[0], P[i, c, 1] - o[1], P[i, c, 2] - o[2]
        zc = a * M[0, 2] + b * M[1, 2] + e * M[2, 2]
        if zc < .25:
            continue
        d = np.sqrt(a * a + b * b + e * e)
        be = -(a * nor[i, 0] + b * nor[i, 1] + e * nor[i, 2]) / d                  # cuánto mira la nieve hacia nosotros
        if be < .012:
            continue
        x, y = cx + f * (a * M[0, 0] + b * M[1, 0] + e * M[2, 0]) / zc, cy - f * (a * M[0, 1] + b * M[1, 1] + e * M[2, 1]) / zc
        p = w[i] * f / zc
        g = 3.5 * p + 4
        if x < -g or y < -g or x > W + g or y > H + g:
            continue
        for j in range(m):
            q = P[i, j]
            a, b, e = q[0] - o[0], q[1] - o[1], q[2] - o[2]
            zz = max(a * M[0, 2] + b * M[1, 2] + e * M[2, 2], .15)
            S[i, j, 0], S[i, j, 1] = cx + f * (a * M[0, 0] + b * M[1, 0] + e * M[2, 0]) / zz, cy - f * (a * M[0, 1] + b * M[1, 1] + e * M[2, 1]) / zz
        # la tapa otra loma
        ma = 0
        for j in (0, c, m - 1):
            u, v = min(max(int(S[i, j, 0] / k), 0), wk - 1), min(max(int(S[i, j, 1] / k), 0), hk - 1)
            t = D[v, u]
            if t > 0 and zc > t * 1.012 + .10 + .25 * w[i] / max(be, .08):
                ma += 1
        if ma >= 2:
            continue
        # tumbada en la nieve: lo que cruza la mirada se ve más estrecho cuanto más rasante
        dx, dy = S[i, m - 1, 0] - S[i, 0, 0], S[i, m - 1, 1] - S[i, 0, 1]
        ho = abs(dx) / (np.sqrt(dx * dx + dy * dy) + 1e-6)
        pl = np.sqrt(dx * dx + dy * dy)                                            # y de punta, no se hincha
        z[i], px[i] = zc, min(p * (1 - ho * (1 - min(1.0, .30 + 1.25 * be))), .55 * pl + 1.6)
        ok[i] = True


class Pala:
    def __init__(self):
        self.h = siembra()
        n = len(self.h['w'])
        self.S, self.z, self.px, self.ok = np.empty((n, K, 2), F32), np.empty(n, F32), np.empty(n, F32), np.empty(n, np.bool_)

    def en(self, cam, D, k=3):
        """las pinceladas de la ladera que se ven desde cam → registro, e índices"""
        h = self.h
        _ve(h['P'], h['az'], h['w'], h['nor'], cam.o, cam.M, cam.f, cam.cx, cam.cy, D, k, cam.W, cam.H, self.S, self.z, self.px, self.ok)
        i = np.nonzero(self.ok)[0]
        pr = h['w'][i] * cam.f / self.z[i]
        q = cuanto(pr, h['nec'][i])
        ent = np.clip((q - h['az'][i]) / (.02 + .25 * q), 0, 1)                                 # entra creciendo, no de golpe
        j = ent > .02
        i, ent = i[j], ent[j]
        i_ = np.lexsort((-self.z[i], h['niv'][i]))
        i, ent = i[i_], ent[i_]
        n = len(i)
        w = np.clip(self.px[i] * (.35 + .65 * ent), 1.5, 58).astype(F32)
        fa = np.clip(np.digitize(w, [24, 12, 6.5, 3.6]) + 1, 1, 5).astype(np.uint8)
        c = h['col'][i]
        return dict(P=self.S[i].reshape(-1, 2).copy(), ini=np.arange(n, dtype=np.int64) * K, cnt=np.full(n, K, np.int32), w0=w, w1=w, c0=c.copy(), c1=c.copy(), tipo=np.zeros(n, np.uint8), fase=fa, sem=h['sem'][i],
                    seco=np.array([0, .62, .50, .38, .26, .14], F32)[fa], masc=np.zeros(n, np.int8), id=i.astype(np.int64)), i
