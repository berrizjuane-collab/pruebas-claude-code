"""lona.py — la tienda por dentro: dos paños que cuelgan de la cumbrera, tensos y arrugados, y el rasgón por donde entra la tormenta."""
import cv2
import numpy as np

from base import F32, Ctx, blur, lum, smooth

c_ = lambda *a: np.array(a, F32)
VENTO = np.arctan2(.62, 1.0)                               # por dónde entra la nieve


def _seg(x, y, a, b):
    """distancia con signo a la recta a→b y avance a lo largo"""
    d = np.array(b, float) - np.array(a, float)
    L = np.hypot(*d)
    u, v = (x - a[0]) * d[0] / L + (y - a[1]) * d[1] / L, (x - a[0]) * -d[1] / L + (y - a[1]) * d[0] / L
    return u.astype(F32), v.astype(F32), L


def roto(W, H, abre=1.0, seed=4, segundo=1.0):
    """el rasgón: por dónde se ve la tormenta (0..1) y cuánto falta para la orilla (px). abre: 0, cerrado; 1, entero"""
    g = Ctx(W, H, seed)
    k = W / 1920
    x, y = np.meshgrid(np.arange(W, dtype=F32) / k, np.arange(H, dtype=F32) / k)
    # una raja que nace arriba a la izquierda y baja hacia el centro; los labios se separan
    u, v, L = _seg(x, y, (40, -60), (905, 300))
    q = np.clip(u / L, 0, 1)
    f = 11 * (g.fbm(16, 3) - .5) * 2 + 26 * (g.fbm(5, 2) - .5) * 2
    s = smooth(0, .10, q) * smooth(1.0, .55, q) ** .8
    arr, aba = 168 * s * abre + f * s, 128 * s * abre + f * s
    d = np.minimum(v + arr, aba - v)
    d = np.where((u < 0) | (u > L * (.25 + .75 * abre)), -40, d)
    # un segundo desgarro cruza al primero: los jirones cuelgan
    u2, v2, L2 = _seg(x, y, (330, 20), (205, 420))
    q2 = np.clip(u2 / L2, 0, 1)
    s2 = smooth(0, .15, q2) * smooth(1, .35, q2)
    d2 = np.minimum(v2 + 62 * s2 * abre + .6 * f, 74 * s2 * abre - v2 + .6 * f)
    d2 = np.where((u2 < 0) | (u2 > L2), -40, d2)
    if segundo <= 0:
        d2 = d2 * 0 - 40
    if abre <= 0:                                            # la lona aún entera: tira hacia donde se va a rasgar, pero no se ve nada
        d, d2 = np.minimum(d, -40.0), d2 * 0 - 40
    return np.maximum(d, d2).astype(F32) * k


def interior(W=1920, H=1080, abre=1.0, calor=1.0, seed=9, segundo=1.0, foco=(950, 700)):
    g = Ctx(W, H, seed)
    k = W / 1920
    x, y = np.meshgrid(np.arange(W, dtype=F32) / k, np.arange(H, dtype=F32) / k)
    cum = (985.0, -150.0)                                    # de aquí cuelga todo
    dx, dy = x - cum[0], y - cum[1]
    an = np.arctan2(dx, dy)                                  # 0, recto abajo
    r = np.hypot(dx, dy)
    # pliegues que bajan de la cumbrera, y otros, tirantes, hacia el rasgón
    n = g.fbm(3.2, 3)
    pl = (np.sin(an * 23 + 5.2 * n + .0012 * r) * .5 + np.sin(an * 51 + 9 * n + 1.7) * .28 + np.sin(an * 96 + 14 * n) * .16)
    d = roto(W, H, abre, segundo=segundo) / k
    fuera = d > 0
    t2 = np.exp(-np.clip(-d, 0, 400) / 110.0)
    pl = pl * (1 - .45 * t2) + .55 * t2 * np.sin((x * .55 + y * .85) * .045 + 6 * n)
    lado = np.where(an < 0, 1.0, .72)                        # el paño de barlovento recibe la luz de fuera
    luz = .34 + .20 * pl + .22 * (g.fbm(1.6, 3) - .5) + .40 * t2 * lado
    luz = luz * (1.05 - .45 * smooth(250, 1050, r)) * lado
    T = c_(9, 40, 42) + (c_(96, 172, 156) - c_(9, 40, 42)) * np.clip(luz, 0, 1.1)[..., None]
    # la costura de la cumbrera
    cs = np.exp(-(dx / 7) ** 2) * (y < 700)
    T = T * (1 - .45 * cs)[..., None]
    # el calor de los tres se queda en la lona de detrás
    h = np.exp(-(((x - foco[0]) / 820) ** 2 + ((y - foco[1]) / 520) ** 2)) * calor
    T = T + (c_(236, 142, 64) * (.32 + .92 * np.clip(luz, 0, 1))[..., None] - T) * (.88 * h)[..., None]
    # el suelo: mantas y sacos en sombra
    su = smooth(880, 1010, y + 40 * (g.fbm(4, 2) - .5))
    T = T + (c_(24, 40, 38) + 40 * (g.fbm(6, 3, .5, 2.0) - .5)[..., None] * c_(1.2, .9, .6) - T) * (su * .9)[..., None]
    # la tormenta que se ve por el roto: a rachas
    c, s = np.cos(VENTO), np.sin(VENTO)
    u, v = x * c + y * s, -x * s + y * c
    ra = cv2.remap(g.fbm(9, 4, .10, 2.4), np.clip(u * .9, 0, W - 1).astype(F32), np.clip(v + 420, 0, H - 1).astype(F32), cv2.INTER_LINEAR)
    E = c_(58, 140, 146) + (c_(228, 242, 230) - c_(58, 140, 146)) * np.clip(.30 + 1.9 * (ra - .38), 0, 1)[..., None]
    T = np.where(fuera[..., None], E, T)
    # la orilla del roto, deshilachada y a contraluz
    o = np.exp(-(np.clip(-d, 0, 99) / 7.0)) * ~fuera
    T = T + (c_(176, 214, 190) - T) * (.62 * o)[..., None]
    th = np.where(fuera, VENTO, np.arctan2(dy, dx) + .10 * pl)
    th = np.where(su > .5, -.05 + .5 * (n - .5), th)
    reg = np.where(fuera, 0, 4).astype(np.uint8)
    return dict(T=np.clip(T, 0, 255).astype(F32), reg=reg, rumbo=th.astype(F32), fuera=fuera, d=d)


def rafagas(n, W=1920, H=1080, seed=2, lleva=1.0):
    """la nieve que entra por el roto: hebras por las que corren pinceladas sueltas, secas, que se abren al entrar → Rio"""
    import rio
    r = np.random.default_rng(seed)
    k = W / 1920
    q = r.random(n)
    x0, y0 = 40 + 865 * q, -60 + 360 * q + r.uniform(-150, 110, n)
    m = 22
    s = np.linspace(0, 1, m)[None]
    largo = r.uniform(900, 2100, n) * lleva
    a = VENTO + r.normal(0, .05, n)[:, None] + (.55 * s ** 1.3) * r.uniform(-.75, .9, n)[:, None]
    st = (largo / (m - 1))[:, None]
    X = x0[:, None] - 420 * np.cos(VENTO) + np.concatenate([np.zeros((n, 1)), np.cumsum(np.cos(a[:, 1:]) * st, 1)], 1)
    Y = y0[:, None] - 420 * np.sin(VENTO) + np.concatenate([np.zeros((n, 1)), np.cumsum(np.sin(a[:, 1:]) * st, 1)], 1)
    P = np.stack([X, Y], -1).astype(F32) * k
    w = np.exp(r.uniform(np.log(2.2), np.log(9.5), n)) * k
    c = c_(188, 222, 210) + (c_(240, 246, 232) - c_(188, 222, 210)) * r.random((n, 1)) + r.normal(0, 4, (n, 3))
    T = r.uniform(420, 1300, n) * k
    return rio.Rio(P.reshape(-1, 2), np.full(n, m, np.int32), w.astype(F32), np.clip(c, 0, 255), r.integers(0, 2 ** 31, n).astype(np.uint32), 6, T, seco=.92,
                   corre=r.uniform(.75, 1.35, n), nace=-r.uniform(0, 40, n), pinta=1e-3, brinco=10, lleno=np.clip(r.uniform(45, 170, n) * k / T, .02, .5))
