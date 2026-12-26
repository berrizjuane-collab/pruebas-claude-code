"""57–64,5 s · Tres hombres cruzan la meseta de la cima. La corriente que iba de lado se vuelve hacia nosotros: ahora el viento viene de donde vienen ellos.
Lo último que se ve son sus caras. Lo que ven, todavía no."""
import cv2
import numpy as np

import esc_vuelta as VU
import rio
from gentes import figura
from taller import *

VX, VY = 1150.0, 520.0                                     # de ahí viene todo
SALE = 64.86


def _esc(t):
    """a qué distancia están: andan, y al final se paran. Escala 1 = 3,9 m"""
    u = np.clip(t - 57.05, 0, None)
    v, para = 1.70, 61.75 - 57.05
    d = 13.2 - v * np.where(u < para - .6, u, para - .6 + .9 * (1 - np.exp(-(u - para + .6) / .9)))
    return float(3.9 / d)


def _cuadro():
    g = Ctx(W, H, 61)
    y, x = np.mgrid[0:H, 0:W].astype(F32)
    dx, dy = x - VX, y - VY
    r = np.hypot(dx, dy)
    a = np.arctan2(dy, dx)
    sol = np.exp(-(((x - 700) / 560) ** 2 + ((y - 330) / 300) ** 2))
    # manchas que nacen en el punto de fuga: anchas lejos de él, finas cerca
    pol = lambda f, n, s: cv2.remap(g.fbm(f, 4), ((a / np.pi + 1) * .5 * (W - 1) * n % (W - 1)).astype(F32), (np.log(r + 40) / np.log(1400) * (H - 2) * s % (H - 2)).astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    m1, m2 = pol(26, 1.0, .5), pol(60, 1.0, .35)
    hz = VY + 10 * np.sin(x / 260 + .5) + 5 * np.sin(x / 83)
    cielo = y < hz
    e = np.clip(.10 + .62 * np.exp(-r / 640) + .50 * sol + .42 * (m1 - .5) + .34 * (m2 - .5) - .12 * smooth(300, 0, y), 0, 1.1)
    S = c_(6, 40, 74) + (c_(18, 96, 128) - c_(6, 40, 74)) * smooth(.02, .30, e)[..., None]
    S = S + (c_(98, 178, 178) - S) * smooth(.28, .62, e)[..., None]
    S = S + (c_(246, 240, 214) - S) * smooth(.62, 1.0, e)[..., None]
    n = np.clip(.46 + .62 * (m1 - .5) + .80 * (m2 - .5) + .30 * np.exp(-np.abs(dy) / 120) + .20 * sol - .16 * smooth(200, 560, dy), 0, 1.1)
    N = c_(44, 116, 134) + (c_(132, 190, 188) - c_(44, 116, 134)) * smooth(.10, .42, n)[..., None]
    N = N + (c_(244, 246, 232) - N) * smooth(.40, .86, n)[..., None]
    T = np.where(cielo[..., None], S, N)
    reg = np.where(cielo, 0, 1).astype(np.uint8)
    th = np.where(np.abs(dy) < 30, a * .5, a).astype(F32)
    th = np.where(cielo, a + .10 * np.sin(r / 170), a).astype(F32)
    R, _ = rio.pinta(g, np.clip(T, 0, 255).astype(F32), reg, th, diente())
    # todas corren hacia fuera
    m = R.medio()
    i, j = R.P[R.ini], R.P[R.ini + R.cnt - 1]
    al = np.hypot(*(i - (VX, VY)).T) > np.hypot(*(j - (VX, VY)).T)
    P = R.P.copy()
    for k in np.nonzero(al)[0]:
        P[R.ini[k]:R.ini[k] + R.cnt[k]] = P[R.ini[k]:R.ini[k] + R.cnt[k]][::-1]
    d = np.hypot(*(m - (VX, VY)).T)
    q = np.random.default_rng(3)
    n = len(R)
    R = rio.Rio(P, R.cnt, R.w, R.col, R.sem, R.niv, R.tramo, R.seco, R.corre * np.clip(d / 520, .12, 2.2), nace=56.72 + .52 * (d / 1300) ** .8 + .05 * R.niv + q.exponential(.05, n), pinta=.11)
    R.cielo = reg[np.clip(m[:, 1], 0, H - 1).astype(int), np.clip(m[:, 0], 0, W - 1).astype(int)] == 0
    R.azar = q.random(n)
    # la ventisca a ras de suelo, hacia nosotros
    P, cnt, w, tr, co, c, ll = [], [], [], [], [], [], []
    for n, r0, r1, w0, w1, v, l0, l1 in ((260, 30, 420, 1.4, 4.2, .55, 90, 260), (300, 180, 1100, 4, 13, 1.9, 220, 620), (120, 520, 2300, 12, 40, 5.0, 700, 1700)):
        an = np.where(q.random(n) < .86, q.uniform(.02, np.pi - .02, n), q.uniform(-np.pi, 0, n))
        a0 = r0 * q.uniform(.6, 1.6, n)
        s = np.linspace(0, 1, 20)[None] ** 1.5
        rr = a0[:, None] + (r1 * q.uniform(.7, 1.1, n))[:, None] * s
        aa = an[:, None] + .05 * np.sin(rr / 140 + an[:, None] * 9) + (.10 * np.sin(an * 7))[:, None] * s
        P.append(np.stack([VX + rr * np.cos(aa), VY + rr * np.sin(aa) * np.where(np.sin(aa) > 0, 1, .8)], -1).reshape(-1, 2))
        cnt.append(np.full(n, 20)), w.append(np.exp(q.uniform(np.log(w0), np.log(w1), n))), tr.append(q.uniform(l0, l1, n)), co.append(v * q.uniform(.7, 1.4, n)), ll.append(q.uniform(.16, .42, n))
        c.append(np.array([(246, 248, 236), (206, 234, 224), (150, 214, 206), (255, 246, 220)], F32)[q.choice(4, n, p=(.5, .22, .14, .14))])
    n = sum(map(len, w))
    v = rio.Rio(np.concatenate(P), np.concatenate(cnt), np.concatenate(w), np.concatenate(c), q.integers(0, 2 ** 31, n), 6, np.concatenate(tr), seco=.82, corre=np.concatenate(co), nace=57.0 + .6 * q.random(n), pinta=.3, brinco=30, lleno=np.concatenate(ll))
    v.alto = np.concatenate([np.sin(np.arctan2(p[19::20, 1] - VY, p[19::20, 0] - VX)) < 0 for p in P])
    # y la que cruza de lado, pegada a la nieve, por delante de ellos
    n = 200
    x = np.linspace(-700, W + 700, 22)[None]
    of = np.concatenate([q.normal(20, 32, 174), q.uniform(60, 420, n - 174)])
    Y = of[:, None] + (7 + .03 * np.abs(of[:, None])) * np.sin(x / q.uniform(120, 380, n)[:, None] + 6.3 * q.random((n, 1)))
    w = np.exp(q.uniform(np.log(2.0), np.log(15), n))
    z = rio.Rio(np.stack([np.broadcast_to(x, Y.shape), Y], -1).reshape(-1, 2), np.full(n, 22), w, np.array([(248, 249, 238), (214, 238, 228), (168, 220, 212)], F32)[q.choice(3, n, p=(.55, .27, .18))], q.integers(0, 2 ** 31, n), 6,
                 q.uniform(420, 1500, n), seco=.80, corre=q.uniform(1.6, 3.2, n), nace=57.2 + .5 * q.random(n), pinta=.3, brinco=22, lleno=q.uniform(.26, .56, n))
    return dict(r=R, v=v, z=z)


def _coloca(f, P, t, s=None):
    """del cuadro de la cámara a la pantalla: el horizonte no se mueve; ellos crecen"""
    s = _esc(t) if s is None else s
    an = float(np.clip((61.9 - t) / .7, 0, 1))               # al pararse, dejan de balancearse
    x = P[:, 0]
    fa = np.pi * (t / .75) + 1.25 * smooth(560, 760, x) + 1.1 * smooth(1180, 1420, x)
    dy = -14 * np.abs(np.sin(fa)) * an + 2.2 * np.sin(2 * np.pi * t / 2.9 + x / 500) * (1 - an)
    dx = 9 * np.sin(fa) * an
    return np.stack([VX + 34 + (x - 928 + dx) * s, VY + (P[:, 1] - 540 + dy) * s], 1).astype(F32)


T0 = 57.62                                                 # cuando los trazos de Pasang llegan


def _hace():
    o = _cuadro()
    f = figura('cumbre', seed=5, esc=1.0, sombra=(18, 46, 58), sat=1.12)
    r = f['r']
    g = np.random.default_rng(4)
    c = r.medio()
    su = c[:, 0] < 690
    n = len(r)
    r.nace = np.where(su, T0 - .16 + .30 * np.arange(n) / n, 57.22 + .80 * np.arange(n) / n + .10 * g.random(n) + .12 * (c[:, 0] > 1300)).astype(F32)
    r.pinta = np.full(n, .10, F32)
    r.corre = (r.corre * .5).astype(F32)
    # la manopla que hace de visera es de Jöchler: lleva el color de su anorak, para que nadie se la cuente a Tichy
    q = (f['I'] == 4) & (c[:, 0] > 1000)
    l = lum(r.col[q])[:, None] / 112.0
    r.col[q] = np.clip(c_(36, 74, 76) * (.30 + .60 * l) + c_(84, 74, 44) * np.clip(l - .70, 0, 1), 0, 255)
    # el que anda se vuelve hacia nosotros: sus mismas pinceladas
    VU._todo()
    A = VU._A['A']
    t = 57.0
    b = A.F[A.cual(t)]['r']
    E = VU.E
    Q = np.stack([VU.X0 + E * (b.P[:, 0] - A.x0()), VU.Y0 + E * (b.P[:, 1] - A.pie)], 1).astype(F32)
    s = _esc(T0)
    R = _coloca(f, r.P, T0)
    v = np.nonzero(su & (r.w * s > 1.0))[0][:3200]
    u = np.sort(g.permutation(len(b))[:len(v)])
    v = v[:len(u)]
    a, B = fichas(b, Q, E)[u], fichas(r, R, s)[v]
    ka, kb = np.lexsort((a[:, 0], np.floor(a[:, 1] / 60))), np.lexsort((B[:, 0], np.floor(B[:, 1] / 22)))
    a, u, B, v = a[ka], u[ka], B[kb], v[kb]
    t0 = 56.86 + .24 * g.random(len(u))
    o['vuelo'] = Vuelo(a, B, b.col[u], r.col[v], t0, T0 - .16 + .22 * g.random(len(u)), .20, 3)
    # y las hebras de colores de la corriente giran hasta apuntar al mismo sitio
    h = una_vez('e_vuelta', VU._hace)['h']
    n = 900
    a = np.c_[g.uniform(0, W, n), g.uniform(0, 980, n), g.normal(0, .12, n), g.uniform(60, 190, n), g.uniform(4, 13, n)]
    an = np.arctan2(a[:, 1] - VY, a[:, 0] - VX)
    rr = np.hypot(a[:, 0] - VX, a[:, 1] - VY) * g.uniform(1.0, 1.5, n) + 120
    B = np.c_[VX + rr * np.cos(an), VY + rr * np.sin(an), an, .22 * rr, .010 * rr + 2]
    t0 = 56.62 + .25 * g.random(n)
    o['giro'] = Vuelo(a, B, h.col[g.integers(0, len(h), n)], np.array([(246, 248, 236), (150, 214, 206), (206, 234, 224)], F32)[g.integers(0, 3, n)], t0, t0 + g.uniform(.6, 1.1, n), .16, 5)
    o['f'] = f
    return o


def pinta(C, t):
    if not 56.55 < t < SALE:
        return C
    e = una_vez('e_cima', _hace)
    r, v, f = e['r'], e['v'], e['f']['r']
    le = float(suave(57.3, 57.7, t))
    ap = lambda d, rr=None: aparta(d, (90, 80, 940, 270), c_(10, 56, 84), .72 * le, 120.0)
    cam = lambda x: .55 * viento(x) + 320 * np.asarray(x)
    # cuando se paran, el viento también calla: queda una de cada cinco
    calla = v.lleno * (1 - .82 * float(suave(61.2, 63.0, t)))
    v2 = rio.Rio.__new__(rio.Rio)
    v2.__dict__.update(v.__dict__)
    v2.lleno = calla.astype(F32)
    e['giro'].pinta(C, t) if t < 57.0 else None
    corre(C, r, t, vi=cam, tapa=ap)
    corre(C, v2, t, vi=cam, tapa=ap)
    if t >= 57.0:
        e['giro'].pinta(C, t)
    e['vuelo'].pinta(C, t)
    if t > 57.2:
        s = _esc(t)
        P = _coloca(e['f'], f.P, t)
        k = float(suave(62.0, 64.0, t))                      # la luz de lo que están viendo
        if k > 0:
            f2 = rio.Rio.__new__(rio.Rio)
            f2.__dict__.update(f.__dict__)
            f2.col = f2.col1 = np.clip(f.col * (1 + .30 * k) + k * c_(8, 15, 14), 0, 255).astype(F32)
            f = f2
        corre(C, f, t, P, s, vi=lambda x: .35 * viento(x), quien=f.w * s > .85)
        # la ventisca les tapa las piernas: el mismo suelo, por delante
        yb = VY + 505 * s
        m = r.medio()
        z = yb + 26 * np.sin(m[:, 0] / 120 + 3 * t) + 14 * np.sin(m[:, 0] / 47 - 5 * t) + 46 * (r.azar - .5)
        corre(C, r, t, vi=cam, quien=~r.cielo & (m[:, 1] > z))
        z = e['z']
        Pz = np.stack([z.P[:, 0], yb + z.P[:, 1] * (.35 + .9 * s)], 1).astype(F32)
        corre(C, z, t, Pz, (.35 + .9 * s), vi=lambda x: .9 * viento(x) + 380 * np.asarray(x))
        # las que vienen hacia nosotros, solo por debajo de la cintura o lejos de ellos
        corre(C, v2, t, vi=cam, quien=~v.alto, tapa=lambda d, rr: criba(d, _libre(d, t)))
    return C


def _libre(d, t):
    """nieve sí, pero nunca encima de ellos"""
    s = _esc(t)
    m = centro(d)
    x, y = (m[:, 0] - VX - 34) / s + 928, (m[:, 1] - VY) / s + 540
    return (y > 1010) | (x < -160) | (x > 2000)
