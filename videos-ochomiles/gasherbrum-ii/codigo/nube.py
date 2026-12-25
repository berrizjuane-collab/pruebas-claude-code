"""nube.py — una nube de nieve polvo que se nos echa encima: racimos de lóbulos, con una sola luz, y las pinceladas pegadas a cada lóbulo."""
import numpy as np
from numba import njit, prange

import capas as CA
import motor as MO
from base import F32, blur, mix
from capas import c_

M = 4                                                          # la nube se calcula a 1/4 del cuadro
LUZ = np.array((-.52, .66, .54))
LUZ /= np.linalg.norm(LUZ)


@njit(parallel=True, fastmath=True, cache=True)
def _bola(X, Y, D, R, W, H, franjas):
    """qué lóbulo se ve en cada sitio. X, Y, R en px de la rejilla; D: profundidad (menos = más cerca)"""
    Z, I = np.full((H, W), np.float32(1e9)), np.full((H, W), np.int32(-1))
    alto = (H + franjas - 1) // franjas
    for f in prange(franjas):
        a, b = f * alto, min(H, (f + 1) * alto)
        for s in range(len(X)):
            r = R[s]
            y0, y1 = max(a, int(Y[s] - r)), min(b, int(Y[s] + r) + 2)
            if y0 >= y1:
                continue
            x0, x1 = max(0, int(X[s] - r)), min(W, int(X[s] + r) + 2)
            for y in range(y0, y1):
                for x in range(x0, x1):
                    q = ((x - X[s]) ** 2 + (y - Y[s]) ** 2) / (r * r)
                    if q < 1:
                        z = D[s] - np.sqrt(1 - q) * r
                        if z < Z[y, x]:
                            Z[y, x], I[y, x] = z, s
    return Z, I


class Alud:
    """racimos que nacen en la ladera y vienen hacia aquí, cada vez más grandes"""

    def __init__(self, nacen, desde, hasta, grande, dura, seed=5, n1=20, n2=5, k=(120, 60, 13)):
        r = np.random.default_rng(seed)
        n = len(nacen)
        self.t, self.p0, self.p1, self.Re, self.du, self.n = nacen, desde, hasta, grande, dura, n
        # cada racimo: un cuerpo, sus lóbulos y los lóbulos de los lóbulos
        def dirs(shape):
            v = r.normal(0, 1, (*shape, 3))
            return v / np.linalg.norm(v, axis=-1, keepdims=True)
        a, b = dirs((n, n1)), dirs((n, n1, n2))
        b = b + 1.1 * a[:, :, None]
        b /= np.linalg.norm(b, axis=-1, keepdims=True)
        ra, rb = r.uniform(.30, .52, (n, n1)), r.uniform(.36, .58, (n, n1, n2))
        ca = a * (.98 - .42 * ra[..., None])
        cb = ca[:, :, None] + b * (ra[:, :, None] * .80)[..., None]
        self.c = np.concatenate([np.zeros((n, 1, 3)), ca, cb.reshape(n, -1, 3)], 1)
        self.r = np.concatenate([np.full((n, 1), .74), ra, (ra[:, :, None] * rb).reshape(n, -1)], 1)
        self.gira = r.uniform(1.6, 3.4, n) * np.where(r.random(n) < .85, 1, -1)
        self.tuerce = r.normal(0, .5, n)
        m = self.c.shape[1]
        # las pinceladas de un racimo: (lóbulo, vuelta, distancia al centro). El cuerpo y los lóbulos grandes llevan más
        de = np.concatenate([np.repeat(0, k[0]), np.repeat(1 + np.arange(n1), k[1]), np.repeat(1 + n1 + np.arange(n1 * n2), k[2])])
        self.de, K = de, len(de)
        self.th, self.ro = r.random((n, K)) * 2 * np.pi, np.sqrt(r.random((n, K))) * .98
        self.va, self.an = r.normal(0, 1, (n, K)), r.uniform(.13, .30, (n, K)) * np.where(de == 0, .55, np.where(de <= n1, .72, 1.0))
        self.la = r.uniform(.6, 1.25, (n, K)) * np.where(de == 0, .62, np.where(de <= n1, .80, 1.0))
        self.sem, self.su = r.integers(0, 2 ** 30, (n, K)).astype(np.uint32), r.random((n, K))
        # y debajo, la primera mano: brochazos anchos que no dejan nada sin pintar
        k = (84, 56, 42)
        df = np.concatenate([np.repeat(0, k[0]), np.repeat(1 + np.arange(n1), k[1]), np.repeat(1 + n1 + np.arange(n1 * n2), k[2])])
        self.capa, F = np.r_[np.ones(K, int), np.zeros(len(df), int)], len(df)
        une = lambda a, b: np.concatenate([a, b], -1)
        self.th, self.ro = une(self.th, r.random((n, F)) * 2 * np.pi), une(self.ro, np.sqrt(r.random((n, F))) * .84)
        self.va, self.an = une(self.va, r.normal(0, .8, (n, F))), une(self.an, r.uniform(.30, .46, (n, F)) * np.where(df == 0, .50, np.where(df <= n1, .76, 1.0)))
        self.la = une(self.la, r.uniform(.60, 1.0, (n, F)) * np.where(df == 0, .60, np.where(df <= n1, .85, 1.0)))
        self.sem, self.su, self.de = une(self.sem, r.integers(0, 2 ** 30, (n, F)).astype(np.uint32)), une(self.su, r.random((n, F))), np.r_[de, df]

    def en(self, t):
        """sitio, tamaño y vuelta de cada racimo que ya ha salido"""
        e = (t - self.t) / self.du
        q = np.nonzero(e > 0)[0]
        k = np.clip(e[q], 0, 1.3)
        R = 13 * (self.Re[q] / 13) ** np.minimum(k, 1.0) * (1 + .5 * np.maximum(k - 1, 0))
        g = ((R / self.Re[q]) ** .60)[:, None]
        x = self.p0[q, 0] + 60 * k
        baja = np.stack([x, np.minimum(self.p0[q, 1] + 1000 * k * k, 735)], -1)              # primero, ladera abajo; luego, por el glaciar
        return q, baja * (1 - g) + self.p1[q] * g, R, k

    def pinta(self, C, t, bruma=(150, 162, 200)):
        q, p, R, k = self.en(t)
        if not len(q):
            return C
        # los racimos ruedan hacia nosotros
        a, b = self.gira[q] * k, self.tuerce[q]
        c = self.c[q]
        co, se = np.cos(a)[:, None], np.sin(a)[:, None]
        y, z = c[..., 1] * co - c[..., 2] * se, c[..., 1] * se + c[..., 2] * co
        cb, sb = np.cos(b)[:, None], np.sin(b)[:, None]
        x, y = c[..., 0] * cb - y * sb, c[..., 0] * sb + y * cb
        Rr = R[:, None]
        X, Y, r_ = p[:, :1] + x * Rr * 1.06, p[:, 1:] - y * Rr * .92, self.r[q] * Rr
        D = -Rr * 7.0 - z * Rr                                                               # cuanto más grande, más cerca
        W, H = 1920 // M, 1080 // M
        m = X.shape[1]
        Z, I = _bola((X / M).ravel().astype(F32), (Y / M).ravel().astype(F32), (D / M).ravel().astype(F32), np.maximum(r_ / M, .6).ravel().astype(F32), W, H, 12)
        yy, xx = np.nonzero(I >= 0)
        if not len(yy):
            return C
        s = I[yy, xx]
        j = s // m
        f = lambda v: v.ravel()[s]
        n1 = np.stack([(xx * M - f(X)) / f(r_), -(yy * M - f(Y)) / f(r_)], -1)
        n0 = np.stack([(xx * M - p[j, 0]) / R[j], -(yy * M - p[j, 1]) / R[j]], -1)
        luz = lambda n: n[:, 0] * LUZ[0] + n[:, 1] * LUZ[1] + np.sqrt(np.clip(1 - (n ** 2).sum(1), 0, 1)) * LUZ[2]
        L = np.zeros((H, W), F32)
        L[yy, xx] = .16 + .46 * luz(n1) + .44 * luz(n0)
        hon = np.where(I >= 0, Z, np.nan)
        me = np.nan_to_num(hon, nan=float(np.nanmax(hon)))
        rr = np.zeros((H, W), F32)
        rr[yy, xx] = R[j] / M
        ao = np.clip((me - blur(me.astype(F32), 5.0)) / np.maximum(.30 * rr, 1.0), 0, 1)      # en las grietas, sombra
        L = np.clip(L - .42 * ao, 0, 1)
        lej = np.zeros((H, W), F32)
        lej[yy, xx] = np.exp(-R[j] / 60.0)
        tono = lambda l: mix(mix(c_(64, 79, 126), c_(152, 166, 204), np.clip(l * 2, 0, 1)), c_(242, 244, 250), np.clip(l * 2 - 1, 0, 1))
        T = tono(L[..., None])
        T = mix(T, c_(*bruma), (lej * .30)[..., None])
        # debajo, la mancha; el borde lo hacen las pinceladas
        import cv2
        ma = cv2.erode((I >= 0).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(F32)
        t2 = (C.shape[1], C.shape[0])
        A = cv2.resize(ma, t2, interpolation=cv2.INTER_LINEAR)[..., None]
        A = np.clip(A * 2 - 1, 0, 1)
        C += (cv2.resize(blur(T, 1.2), t2, interpolation=cv2.INTER_LINEAR) - C) * A
        # las pinceladas: cada lóbulo, las suyas
        th, ro, de = self.th[q], self.ro[q], self.de
        Xs, Ys, rs, Ds = X[:, de], Y[:, de], r_[:, de], D[:, de]
        gx, gy = Xs + rs * ro * np.cos(th), Ys + rs * ro * np.sin(th)
        i, h = (gy / M).astype(int), (gx / M).astype(int)
        den = (i >= 0) & (i < H) & (h >= 0) & (h < W)
        i, h = np.clip(i, 0, H - 1), np.clip(h, 0, W - 1)
        yo = np.arange(X.size).reshape(X.shape)[:, de]
        fina = self.capa[None] == 1
        ve = den & (I[i, h] == yo) & (rs > 2.4) & (self.su[q] < np.where(fina, np.clip(rs / 150.0, .34, 1.0), np.clip(rs / 60.0, .30, 1.0)))             # de cerca hacen falta más
        # y unas cuantas que asoman por fuera de la silueta, deshilachadas
        ve |= den & (I[i, h] < 0) & (self.va[q] > .5) & (rs > 5) & (rs < 130) & fina
        u, v = np.nonzero(ve)
        w_ = np.clip(rs[u, v] * self.an[q][u, v], 1.6, np.where(self.capa[v] == 1, 60, 120))
        o = np.lexsort((-w_, self.capa[v], -Ds[u, v]))                                       # de lejos a cerca; en cada lóbulo, primero la mano ancha
        u, v, w_ = u[o], v[o], w_[o]
        ro_, th_, va, rs = ro[u, v], th[u, v], self.va[q][u, v], rs[u, v]
        # el pincel rodea un punto que cae del lado de la sombra, casi fuera del lóbulo, y nunca se cierra: medias lunas, no rosetones
        e = np.where(self.capa[v] == 1, .84, 1.0)
        px, py = ro_ * np.cos(th_), ro_ * np.sin(th_)
        vx, vy = px - .70 * e, py - .78 * e
        rad = np.hypot(vx, vy) + 1e-6
        cu = np.maximum(rad, .66)
        cx, cy = px - vx / rad * cu, py - vy / rad * cu
        ar = np.linspace(-.5, .5, 7)[None] * np.minimum(self.la[q][u, v] / cu, 1.5)[:, None] + np.arctan2(vy, vx)[:, None]
        ra = cu[:, None] * (1 + .04 * np.sin(ar * 5 + va[:, None]))
        P = np.stack([Xs[u, v][:, None] + rs[:, None] * (cx[:, None] + ra * np.cos(ar)), Ys[u, v][:, None] + rs[:, None] * (cy[:, None] + ra * np.sin(ar))], -1)
        l = np.where(I[i[u, v], h[u, v]] >= 0, L[i[u, v], h[u, v]], .62)
        col = tono(np.clip(l + .085 * va, 0, 1)[:, None])
        col = mix(col, c_(*bruma), (np.exp(-R[u] / 60.0) * .30)[:, None])
        CA.da(C, MO.registro(P, w_, np.clip(col, 0, 255), self.sem[q][u, v], .40))
        return C
