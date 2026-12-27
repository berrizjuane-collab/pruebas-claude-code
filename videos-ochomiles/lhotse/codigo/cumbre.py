"""cumbre.py — la pirámide de la cumbre y su corredor, de cerca: el relieve medido a 4 m, llevado a 1 m.

La forma grande es la medida (Pléiades). Lo que esa resolución no ve se inventa siguiendo la caída de la ladera: el filo de la roca a los lados del
corredor, sus repisas, la nieve lisa del fondo. Es el detalle que pondría un pincel, no un dato.
"""
import os

import cv2
import numpy as np
from numba import njit, prange

import mundo as MU
import relieve as R
import superficie as S
from base import F32, Ctx, blur, mix, smooth

c_ = lambda *a: np.array(a, F32)
P = 1.0
_a, _b = R.utm(86.927570, 27.965592), R.utm(S.CUMBRE[1], S.CUMBRE[0])
X0, X1 = np.floor(min(_a[0], _b[0]) - 330), np.floor(max(_a[0], _b[0]) + 260)
Y0, Y1 = np.floor(min(_a[1], _b[1]) - 230), np.floor(max(_a[1], _b[1]) + 330)
NX, NY = int((X1 - X0) / P), int((Y1 - Y0) / P)


def _n(a):
    return (a - a.mean()) / (a.std() + 1e-9)


@njit(fastmath=True, inline='always')
def _z(l, x0, y1, p, a, b, x, y):
    u, v = (x - x0) / p - .5, (y1 - y) / p - .5
    if u >= 0 and v >= 0 and u <= l.shape[1] - 2 and v <= l.shape[0] - 2:
        j, i = int(u), int(v)
        u, v = u - j, v - i
        return (l[i, j] * (1 - u) + l[i, j + 1] * u) * (1 - v) + (l[i + 1, j] * (1 - u) + l[i + 1, j + 1] * u) * v
    return S._z2(a, b, x, y)


@njit(parallel=True, fastmath=True, cache=True)
def _mira(l, x0, y1, p, a, b, W, H, ox, oy, oz, M, f, cx0, cy0, dmax, zmax):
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
            t, ant = 1.0, 0.0
            while t < dmax:
                z = oz + dz * t + h2 * t * t / (2 * R.R_EF)
                if z > zmax and dz >= 0:
                    break
                s = z - _z(l, x0, y1, p, a, b, ox + dx * t, oy + dy * t)
                if s < 0:
                    lo, hi = ant, t
                    for _ in range(14):
                        m = 0.5 * (lo + hi)
                        if oz + dz * m + h2 * m * m / (2 * R.R_EF) < _z(l, x0, y1, p, a, b, ox + dx * m, oy + dy * m):
                            hi = m
                        else:
                            lo = m
                    D[i, j] = hi
                    break
                ant = t
                t += max(.45, 0.16 * s, 0.0007 * t)
    return D


@njit(parallel=True, fastmath=True, cache=True)
def _sombra(z, x0, y1, a, b, sx, sy, tan, n, blando, zm):
    H, W = z.shape
    o = np.zeros_like(z)
    for i in prange(H):
        for j in range(W):
            z0, d, m = z[i, j], 0.0, -1e9
            for k in range(1, n):
                d += 1.6 * (1 + 0.03 * k)
                if z0 + d * tan > zm:
                    break
                h = _z(z, x0, y1, P, a, b, x0 + j + .5 + sx * d, y1 - i - .5 + sy * d)
                m = max(m, (h - z0 - d * tan) / (blando * d + 1.0))
            t = min(max(m + 0.5, 0.0), 1.0)
            o[i, j] = t * t * (3 - 2 * t)
    return o


_VIVO = {}


def local():
    """mapas de 1 m: z, pend, vx, vy (caída, en píxeles de imagen), roca 0..1, corr (metros al eje del corredor), fino"""
    if _VIVO:
        return _VIVO
    f = os.path.join(R.CACHE, 'cumbre.npz')
    if not os.path.exists(f):
        m = S.malla_viva()
        x, y = np.meshgrid(X0 + (np.arange(NX) + .5) * P, Y1 - (np.arange(NY) + .5) * P)
        u, v = ((x - S.X0) / S.P - .5).astype(F32), ((S.Y1 - y) / S.P - .5).astype(F32)
        en = lambda a: cv2.remap(blur(a, .6), u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        z, co, nv, br = en(m['z']), en(m['corr']), en(m['nieve']), en(m['brillo'])
        g = Ctx(NX, NY, 77)
        r = np.random.default_rng(8516)
        no = lambda s: _n(blur(r.standard_normal(z.shape, F32), s))
        alto = smooth(7890, 7990, z)
        gy, gx = np.gradient(blur(z, 6), P)
        pe = np.hypot(gx, gy)
        vx, vy = (-gx / (pe + 1e-4)).astype(F32), (-gy / (pe + 1e-4)).astype(F32)
        # el borde del corredor no es una línea: entra y sale
        an = 11 + 8 * smooth(8330, 7930, z)                                          # medio ancho: abajo se abre, arriba se cierra
        bor = co - an + 5.5 * no(9) + 2.8 * no(3.2) + 1.2 * no(1.3)
        nieve = smooth(3.0, -3.0, bor) * alto
        li = lambda s, L: _n(S._lic(no(s), vx, vy, L))
        rep = np.abs(((z + .22 * (y - _b[1]) + 9 * no(40)) / 38.0 % 1.0) * 2 - 1)              # repisas: la nieve se queda en unas capas y resbala de otras
        hom = .62 * li(9, 90) + .42 * li(3.5, 50) + .9 * (nv - .55) - .8 * np.clip(pe - 1.15, -.6, 1.0) + .75 * (rep - .5) + .14 * no(2.2)      # fuera del corredor, la nieve se agarra donde puede
        roca = np.clip(smooth(.42, .10, hom) * (1 - nieve), 0, 1) * smooth(.35, .75, pe)
        roca = np.maximum(roca, smooth(1.0, 5.0, bor) * smooth(52, 26, bor + 6 * no(12)) * alto * smooth(-2.0, -.9, no(15)))
        ce = np.exp(-(np.hypot(x - _b[0], y - _b[1]) / 42) ** 2)
        roca = np.maximum(roca, ce * smooth(1.0, 7.0, bor + 3))
        # la roca se levanta a los lados; repisas y filos bajan con la ladera
        z = z + alto * (19.0 * smooth(-1, 17, bor) * smooth(170, 50, bor) * (1 - .6 * smooth(8390, 8470, z)) - 2.0 * nieve)
        for s, L, a in ((7.0, 60, 5.2), (3.0, 40, 2.6), (1.4, 24, 1.15)):
            q = _n(S._lic(no(s), vx, vy, L))
            z = z + a * roca * (.9 - np.minimum(np.abs(q), 2.0) * 1.1)
        cap = (z + .22 * (y - _b[1]) + 6 * no(30)) / 11.0                             # las capas buzan al norte
        z = z + roca * 1.5 * (np.abs((cap % 1.0) * 2 - 1) ** .5 - .6)
        z = z + (1 - roca) * (.30 * no(10) + .10 * no(3.0))
        z = np.minimum(z, 8493 + 3 * no(4) + 60 * smooth(75, 20, np.hypot(x - _b[0], y - _b[1])))      # ninguna torre le disputa la altura a la cumbre
        # la aguja: la punta es roca y nada sube por encima de ella
        d = np.hypot(x - _b[0], y - _b[1])
        z = np.minimum(z, 8516 - .5 - 1.25 * d ** .92 + 1.4 * no(2.0) * smooth(1, 8, d) + 900 * smooth(20, 60, d))
        bo = np.minimum.reduce([x - X0, X1 - x, y - Y0, Y1 - y])
        z = z + (en(m['z']) - z) * smooth(60, 8, bo)                                  # y en los bordes vuelve a ser la malla grande
        gy, gx = np.gradient(blur(z, 1.6), P)
        pe = np.hypot(gx, gy)
        gsy, gsx = np.gradient(blur(z, 4.0), P)
        ps = np.hypot(gsx, gsy) + 1e-4
        np.savez(f, z=z.astype(F32), pend=pe.astype(F32), vx=(-gsx / ps).astype(F32), vy=(-gsy / ps).astype(F32), roca=roca.astype(F32), corr=co.astype(F32), nieve=nieve.astype(F32), brillo=br.astype(F32), fino=g.vnoise(420).astype(F32), capa=cap.astype(F32))
    d = np.load(f)
    _VIVO.update({k: d[k] for k in d.files})
    _VIVO['zmax'] = float(_VIVO['z'].max()) + 4
    return _VIVO


def luz(az, el, blando=.05):
    f = os.path.join(R.CACHE, f'cumbre_luz_{az:.0f}_{el:.0f}.npz')
    if not os.path.exists(f):
        l, m = local(), S.malla_viva()
        z = l['z']
        gy, gx = np.gradient(blur(z, .8), P)
        a, e = np.radians(az), np.radians(el)
        n = np.sqrt(1 + gx * gx + gy * gy)
        lam = np.clip((-gx * np.sin(a) * np.cos(e) + gy * np.cos(a) * np.cos(e) + np.sin(e)) / n, 0, 1)
        sh = _sombra(z, X0, Y1, m['z'], R.malla_viva(), np.sin(a), np.cos(a), np.tan(e), 150, blando, l['zmax'])
        ao = np.clip((blur(z, 22) - z) / 34, 0, 1) * .5 + np.clip((blur(z, 6) - z) / 8, 0, 1) * .5 + np.clip((blur(z, 2.2) - z) / 2.4, 0, 1) * .35
        np.savez(f, lam=lam.astype(F32), sh=sh.astype(F32), ao=np.clip(ao, 0, 1).astype(F32), cie=np.clip(.5 + .5 / n - .10 * gx / n, 0, 1).astype(F32))
    d = np.load(f)
    return {k: d[k] for k in d.files}


def tinta(az, el, luces='dia', contraste=1.0):
    """el color de cada metro con el sol en (az, el). → color, luz"""
    m, l = local(), luz(az, el)
    nieve, roca, _, hondo = MU.LUCES[luces] if isinstance(luces, str) else luces
    di = l['lam'] * (1 - .96 * l['sh'])
    lit = smooth(.03, .60, di) ** contraste
    nv = mix(c_(*nieve[0]), c_(*nieve[1]), lit[..., None]) * (.93 + .34 * (l['cie'] - .6) * (1 - lit) + .06 * (m['fino'] - .5))[..., None]
    capas = np.abs((m['capa'] * 2.0 % 1.0) * 2 - 1)
    rc = mix(c_(*roca[0]), c_(*roca[1]), lit[..., None]) * (.74 + .40 * m['fino'] + .24 * capas)[..., None]
    calido = smooth(.45, .85, capas) * smooth(.3, .7, m['fino'])                      # vetas ocres
    rc = rc * (1 + calido[..., None] * c_(.20, .06, -.16))
    C = nv + (rc - nv) * np.clip(m['roca'] * 1.15, 0, 1)[..., None]
    C = C * (1 - .42 * l['ao'])[..., None] + c_(*hondo) * (.36 * l['ao'])[..., None]
    return C.astype(F32), lit.astype(F32)


class Suelo:
    """lo que mundo.siembra y mundo.Ojo necesitan saber de un relieve"""
    X0, Y1, P = X0, Y1, P

    def __init__(self):
        self.m = local()

    def muestra(self, a, x, y):
        u, v = ((np.asarray(x) - X0) / P - 0.5).ravel().astype(F32), ((Y1 - np.asarray(y)) / P - 0.5).ravel().astype(F32)
        b = a.reshape(a.shape[0], a.shape[1], -1)
        o = np.empty((len(u), b.shape[2]), F32)
        MU._bil(b, u, v, o)
        return o.reshape(np.shape(x) + a.shape[2:])

    def altura(self, x, y):
        return self.muestra(self.m['z'], x, y).astype(float)

    def fondo(self, ojo, k=2, dmax=60000.0):
        m, b = S.malla_viva(), R.malla_viva()
        return _mira(self.m['z'], X0, Y1, P, m['z'], b, ojo.W // k, ojo.H // k, ojo.o[0], ojo.o[1], ojo.o[2], ojo.M, ojo.f / k, ojo.cx / k, ojo.cy / k, dmax, self.m['zmax'])


def eje(n=400):
    """el eje del corredor, de abajo arriba: (n, 3) en metros, y su longitud acumulada"""
    s = Suelo()
    c = S.malla_viva()['camino']
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    t = np.linspace(0, L[-1], n)
    q = np.stack([np.interp(t, L, c[:, k]) for k in (0, 1)], 1)
    for _ in range(12):
        q[1:-1] = .5 * q[1:-1] + .25 * (q[:-2] + q[2:])
    return np.c_[q, s.altura(q[:, 0], q[:, 1])], t


if __name__ == '__main__':
    import time
    a = time.time()
    m = local()
    e, L = eje()
    print(NX, NY, {k: (round(float(np.min(v)), 2), round(float(np.max(v)), 2)) for k, v in m.items()}, f'{time.time() - a:.0f} s')
    print('eje', e[0].round(0), e[-1].round(0), 'largo en planta', round(L[-1]))
    s = Suelo()
    W, H = 960, 540
    fig = []
    for o, mi, hf, az, el, lu in (((86.9180, 27.9690, 8000), (86.9300, 27.9630, 8180), 50, 118, 30, 'dia'), ((86.9268, 27.9664, 7905), (86.9316, 27.9619, 8330), 58, 118, 30, 'dia'), ((86.93245, 27.96115, 8535), (86.9290, 27.9650, 7900), 70, 205, 40, 'dia'), ((86.9250, 27.9620, 8420), (86.9322, 27.9614, 8400), 45, 118, 30, 'dia')):
        C, lit = tinta(az, el, lu)
        ojo = MU.Ojo(W, H, (*R.utm(o[0], o[1]), o[2]), (*R.utm(mi[0], mi[1]), mi[2]), hf)
        D = s.fondo(ojo, 1)
        jj, ii = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5)
        ray = np.stack([(jj - ojo.cx) / ojo.f, (ojo.cy - ii) / ojo.f, np.ones_like(jj)], -1) @ ojo.M.T
        ray /= np.linalg.norm(ray, axis=-1, keepdims=True)
        p = ojo.o + ray * D[..., None]
        den = (p[..., 0] > X0 + 2) & (p[..., 0] < X1 - 2) & (p[..., 1] > Y0 + 2) & (p[..., 1] < Y1 - 2) & (D > 0)
        im = np.where(den[..., None], s.muestra(C, p[..., 0], p[..., 1]), np.where((D > 0)[..., None], c_(90, 100, 130), c_(60, 84, 140)))
        fig.append(im)
    cv2.imwrite('../salida/cumbre.jpg', np.vstack([np.hstack(fig[:2]), np.hstack(fig[2:])])[..., ::-1], [1, 90])
    print(f'{time.time() - a:.0f} s')
