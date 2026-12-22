"""haz.py — el rayo de sol y el polvo que flota en él, calculados aparte de Cycles (sin ruido y animables).

Para cada píxel se camina desde la cámara hasta la profundidad del render y se pregunta en cada paso: ¿este punto ve el
sol a través de algún cristal? Los bordes se ablandan con el tamaño real del disco solar (0,53°).
"""
import cv2
import numba as nb
import numpy as np

from base import F32, blur, smooth

PEN = 0.0046                                              # semidiámetro del sol, en radianes


class Camara:
    """réplica de la cámara de Blender para proyectar fuera de Cycles"""

    def __init__(self, obj, W, H):
        c = obj.data
        M = np.array(obj.matrix_world)
        self.C, self.R, self.U, self.B = M[:3, 3], M[:3, 0], M[:3, 1], M[:3, 2]
        self.W, self.H = W, H
        self.f = c.lens / c.sensor_width * W
        self.cx, self.cy = W / 2 - c.shift_x * W, H / 2 + c.shift_y * W
        self.N = c.dof.aperture_fstop
        self.foco = c.dof.focus_distance
        self.lente = c.lens / 1000.0
        self.sensor = c.sensor_width / 1000.0

    @staticmethod
    def de(d):
        o = Camara.__new__(Camara)
        o.__dict__.update(d)
        return o

    def rayos(self, k=1):
        """direcciones (H/k, W/k, 3) con componente 1 a lo largo del eje óptico"""
        w, h = self.W // k, self.H // k
        x = ((np.arange(w) + 0.5) * k - self.cx) / self.f
        y = (self.cy - (np.arange(h) + 0.5) * k) / self.f
        X, Y = np.meshgrid(x, y)
        return X[..., None] * self.R + Y[..., None] * self.U - self.B

    def proyecta(self, P):
        d = np.asarray(P, float) - self.C
        z = -(d @ self.B)
        zz = np.maximum(z, 1e-4)
        return self.cx + self.f * (d @ self.R) / zz, self.cy - self.f * (d @ self.U) / zz, z

    def coc(self, z):
        """diámetro del círculo de confusión en píxeles a distancia z"""
        A = self.lente / self.N
        return np.abs(z - self.foco) / np.maximum(z, 1e-3) * A * self.lente / np.maximum(self.foco - self.lente, 1e-3) / self.sensor * self.W


@nb.njit(inline='always', fastmath=True)
def _s(x):
    x = 0.0 if x < 0 else 1.0 if x > 1 else x
    return x * x * (3 - 2 * x)


@nb.njit(fastmath=True)
def _visible(px, py, pz, s, paños, cajas, gm, gi):
    """fracción de disco solar que ve el punto. paños: (x0, y0, z0, ux, uy, uz, vx, vy, vz, lu, lv, nx, ny, nz)"""
    v = 0.0
    for q in range(paños.shape[0]):
        p = paños[q]
        dn = s[0] * p[11] + s[1] * p[12] + s[2] * p[13]
        if abs(dn) < 1e-5:
            continue
        t = ((p[0] - px) * p[11] + (p[1] - py) * p[12] + (p[2] - pz) * p[13]) / dn
        if t <= 0:
            continue
        x, y, z = px + s[0] * t - p[0], py + s[1] * t - p[1], pz + s[2] * t - p[2]
        a = x * p[3] + y * p[4] + z * p[5]
        b = x * p[6] + y * p[7] + z * p[8]
        r = PEN * t + 0.002
        if a < -r or b < -r or a > p[9] + r or b > p[10] + r:
            continue
        v += _s(0.5 + 0.5 * a / r) * _s(0.5 + 0.5 * (p[9] - a) / r) * _s(0.5 + 0.5 * b / r) * _s(0.5 + 0.5 * (p[10] - b) / r)
    if v <= 0:
        return 0.0
    if gi.shape[0] > 1:                                   # la sombra de las ramas: (c, u, v, n, k), 5 × 5 m
        dn = s[0] * gm[9] + s[1] * gm[10] + s[2] * gm[11]
        t = ((gm[0] - px) * gm[9] + (gm[1] - py) * gm[10] + (gm[2] - pz) * gm[11]) / dn
        x, y, z = px + s[0] * t - gm[0], py + s[1] * t - gm[1], pz + s[2] * t - gm[2]
        a = ((x * gm[3] + y * gm[4] + z * gm[5]) / 5.0 + 0.5) * gi.shape[1]
        b = (0.5 - (x * gm[6] + y * gm[7] + z * gm[8]) / 5.0) * gi.shape[0]
        ia = 0 if a < 0 else gi.shape[1] - 1 if a > gi.shape[1] - 1 else int(a)
        ib = 0 if b < 0 else gi.shape[0] - 1 if b > gi.shape[0] - 1 else int(b)
        v *= 1.0 - gm[12] * (1.0 - gi[ib, ia])
    for q in range(cajas.shape[0]):                       # cajas orientadas: centro, 3 ejes, 3 semilados
        c = cajas[q]
        t0, t1 = 0.0, 1e9
        dx, dy, dz = c[0] - px, c[1] - py, c[2] - pz
        fuera = False
        for i in range(3):
            ex, ey, ez = c[3 + 3 * i], c[4 + 3 * i], c[5 + 3 * i]
            e = ex * dx + ey * dy + ez * dz
            f = ex * s[0] + ey * s[1] + ez * s[2]
            h = c[12 + i]
            if abs(f) > 1e-6:
                a, b = (e - h) / f, (e + h) / f
                if a > b:
                    a, b = b, a
                t0, t1 = max(t0, a), min(t1, b)
                if t0 > t1:
                    fuera = True
                    break
            elif abs(e) > h:
                fuera = True
                break
        if not fuera and t1 > 0.002:
            return 0.0
    return min(v, 1.0)


@nb.njit(parallel=True, fastmath=True)
def _marcha(D, prof, C, s, paños, cajas, paso, tmax, g3, gk, dgt, gm, gi):
    h, w = prof.shape
    out = np.zeros((h, w), np.float32)
    n0, n1, n2 = g3.shape
    for i in nb.prange(h):
        for j in range(w):
            dx, dy, dz = D[i, j, 0], D[i, j, 1], D[i, j, 2]
            L = np.sqrt(dx * dx + dy * dy + dz * dz)
            T = min(prof[i, j], tmax)
            n = int(T * L / paso) + 1
            st = T / n
            ph = ((i * 0.7548776662 + j * 0.5698402909) % 1.0)      # desfase de baja discrepancia: sin bandas
            ac = 0.0
            for k in range(n):
                t = (k + ph) * st
                x, y, z = C[0] + dx * t, C[1] + dy * t, C[2] + dz * t
                v = _visible(x, y, z, s, paños, cajas, gm, gi)
                if v > 0:                                   # humo leve: densidad con remolinos
                    a, b, c = (x * gk + dgt[0]) % n0, (y * gk + dgt[1]) % n1, (z * gk + dgt[2]) % n2
                    ia, ib, ic = int(a), int(b), int(c)
                    fa, fb, fc = a - ia, b - ib, c - ic
                    ja, jb, jc = (ia + 1) % n0, (ib + 1) % n1, (ic + 1) % n2
                    d0 = (g3[ia, ib, ic] * (1 - fc) + g3[ia, ib, jc] * fc) * (1 - fb) + (g3[ia, jb, ic] * (1 - fc) + g3[ia, jb, jc] * fc) * fb
                    d1 = (g3[ja, ib, ic] * (1 - fc) + g3[ja, ib, jc] * fc) * (1 - fb) + (g3[ja, jb, ic] * (1 - fc) + g3[ja, jb, jc] * fc) * fb
                    ac += v * (d0 * (1 - fa) + d1 * fa)
            out[i, j] = ac * st * L
    return out


@nb.njit(parallel=True, fastmath=True)
def _ve(P, s, paños, cajas, gm, gi):
    o = np.zeros(len(P), np.float32)
    for i in nb.prange(len(P)):
        o[i] = _visible(P[i, 0], P[i, 1], P[i, 2], s, paños, cajas, gm, gi)
    return o


def paños_de(lista, fuera=(-1.0, 0, 0)):
    """[(esquina a, esquina b)] de ventana() → matriz para _visible; `fuera`: normal exterior de la ventana"""
    n = np.asarray(fuera, float)
    out = []
    for a, b in lista:
        a, b = np.asarray(a, float), np.asarray(b, float)
        up = np.array([0, 0, 1.0])
        u = np.cross(up, n)
        lu = (b - a) @ u
        if lu < 0:
            u, lu = -u, -lu
        lv = (b - a) @ up
        o = a.copy()
        if lv < 0:
            up, lv = -up, -lv
        out.append(np.r_[o, u, up, lu, lv, n])
    return np.array(out, float)


def caja(M, lo, hi):
    """caja orientada a partir de una matriz 4×4 y sus límites locales"""
    M = np.asarray(M, float)
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    c = M[:3, :3] @ ((lo + hi) / 2) + M[:3, 3]
    return np.r_[c, M[:3, 0], M[:3, 1], M[:3, 2], (hi - lo) / 2]


def ruido3(seed=5, n=48, octv=3):
    r = np.random.default_rng(seed)
    from scipy.ndimage import gaussian_filter
    g = sum(a * (lambda x: (x - x.mean()) / x.std())(gaussian_filter(r.standard_normal((n, n, n)), s, mode='wrap')) for a, s in ((1.0, 4.0), (0.6, 2.0), (0.35, 1.0)))
    g = g / g.std()
    return np.clip(1.0 + 0.55 * g, 0.12, 2.8).astype(F32)


NADA = (np.zeros(13), np.zeros((1, 1), F32))


def ramas_de(d):
    """dict de cabana3d.ramas() → (marco, imagen) para las funciones de abajo"""
    if d is None:
        return NADA
    im = cv2.imread(d['ruta'], 0).astype(F32) / 255.0
    return np.r_[d['c'], d['u'], d['v'], d['n'], d['k']].astype(float), im


def rayo(cam, prof, sol, paños, cajas, ram=NADA, k=2, paso=0.035, tmax=9.0, t=0.0, g3=None):
    """luz dispersada por el aire (camino iluminado, en metros), a 1/k de resolución y ampliada sin manchar bordes"""
    g3 = ruido3() if g3 is None else g3
    h, w = prof.shape[0] // k, prof.shape[1] // k
    z = prof[:h * k, :w * k].reshape(h, k, w, k).min((1, 3)).astype(F32)
    D = cam.rayos(k)[:h, :w].astype(F32)
    dg = np.array([t * 0.11 + 7.3, t * 0.05 + 2.1, -t * 0.16 + 4.4])
    r = _marcha(D, z, cam.C, np.asarray(sol, float), paños, cajas, paso, tmax, g3, 5.5, dg, *ram)
    r = cv2.GaussianBlur(r, (0, 0), 0.9)
    return cv2.resize(r, (prof.shape[1], prof.shape[0]), interpolation=cv2.INTER_CUBIC).clip(0)


def fase(cam, sol, k=8, g=0.62):
    """Henyey–Greenstein: el polvo brilla más cuando se mira hacia la luz"""
    D = cam.rayos(k)
    D = D / np.linalg.norm(D, axis=-1, keepdims=True)
    c = D @ np.asarray(sol, float)                        # +1 = mirando al sol
    p = (1 - g * g) / (1 + g * g - 2 * g * c) ** 1.5
    return cv2.resize(p.astype(F32), (cam.W, cam.H), interpolation=cv2.INTER_LINEAR)


def polvo(cam, prof, sol, paños, cajas, ram=NADA, n=9000, t=0.0, seed=2, brillo=1.0, caja_=((-2.7, -4.2, 0.05), (2.5, -0.05, 2.4))):
    """motas: puntos que derivan despacio; solo brillan dentro del rayo. Cada una es un disco del tamaño de su desenfoque"""
    r = np.random.default_rng(seed)
    lo, hi = np.array(caja_[0]), np.array(caja_[1])
    P = lo + (hi - lo) * r.random((n, 3))
    v = r.normal(0, 1, (n, 3)) * (0.012, 0.010, 0.008) + (0.006, 0.0, 0.004)
    ph = r.uniform(0, 6.28, (n, 3))
    P = P + v * t + 0.018 * np.sin(ph + t * r.uniform(0.25, 0.8, (n, 3)))
    P = lo + (P - lo) % (hi - lo)
    vis = _ve(P, np.asarray(sol, float), paños, cajas, *ram)
    x, y, z = cam.proyecta(P)
    U = cam.W / 1920.0
    out = np.zeros((cam.H, cam.W), F32)
    lum = r.gamma(0.75, 1.2, n) * (0.65 + 0.35 * np.sin(ph[:, 0] * 3 + t * 2.1))
    for i in np.nonzero((vis > 0.05) & (z > 0.35))[0]:
        xi, yi = int(x[i]), int(y[i])
        if not (0 <= xi < cam.W and 0 <= yi < cam.H) or z[i] > prof[yi, xi]:
            continue
        ra = 0.5 * np.hypot(cam.coc(z[i]), 1.25 * U)
        e = brillo * vis[i] * lum[i] * (2.2 / z[i]) ** 2 * U * U
        R_ = int(ra + 2)
        if xi - R_ < 0 or yi - R_ < 0 or xi + R_ + 1 > cam.W or yi + R_ + 1 > cam.H:
            continue
        gy, gx = np.mgrid[-R_:R_ + 1, -R_:R_ + 1]
        d = np.hypot(gx + xi + 0.5 - x[i], gy + yi + 0.5 - y[i])
        k = np.clip(ra + 0.5 - d, 0, 1) * (0.75 + 0.25 * np.clip(d / max(ra, 0.5), 0, 1) ** 2)
        out[yi - R_:yi + R_ + 1, xi - R_:xi + R_ + 1] += (e * k / max(k.sum(), 1.0)).astype(F32)
    return out
