"""cuadros.py — los demás cuadros del video. Cada función convierte su escena en 3D en un objetivo para el pincel.

    python cuadros.py objetivo <nombre> [W H]       solo la imagen de referencia, para mirarla
    python cuadros.py pinta <nombre>                 el cuadro entero y el registro de sus trazos

Cada cuadro devuelve lo mismo que vecinos(): (ctx, T, regiones, rumbo, planos, caminos, acabado) y, además, qué trazos son el hilo de cada
giro y a qué distancia está cada cosa, para que al moverse la mirada lo de cerca corra más que lo de lejos.
"""
import os
import sys

import cv2
import numpy as np

import mani as MA
from base import F32, Ctx, blur, lum, mixc, ramp, smooth
from cuadro import Cuadro, camino, guarda
from paisajes import CERCANO, LEJANO, MONTANA, NUBE, ROCA, c_
from samagaon import NIEBLA, abetos, tono
from vecinos import lee

AQUI = os.path.dirname(os.path.abspath(__file__))
SAL = os.path.join(AQUI, '..', 'salida')
L1, L2 = (.40, .30), (.30, .50)                                                    # las dos luces que no se mueven: lámpara-farol-sol, y frontal-sol


def viva(C, A, ex, sat=1.0, con=1.0, piv=110):
    M = tono(C / np.maximum(A, 1e-3)[..., None], ex)
    l = lum(M)[..., None]
    return np.clip(piv + (l + (M - l) * sat - piv) * con, 0, 255)


def rayas(ctx, ang, largo, grueso, seed):
    """ruido peinado en una dirección: viento, nieve que corre, haces de luz. → 0..1"""
    W, H, U = ctx.W, ctx.H, ctx.U
    D = int(np.hypot(W, H)) + 8
    k = 4
    n = np.random.default_rng(seed).standard_normal((D // k + 2, D // k + 2)).astype(F32)
    n = cv2.GaussianBlur(n, (0, 0), max(.6, largo * U / k), sigmaY=max(.35, grueso * U / k))
    n = (n - n.mean()) / n.std()
    a = np.radians(ang)
    x, y = np.meshgrid(np.arange(W, dtype=F32) - W / 2, np.arange(H, dtype=F32) - H / 2)
    u, v = (x * np.cos(a) - y * np.sin(a) + D / 2) / k, (x * np.sin(a) + y * np.cos(a) + D / 2) / k
    return np.clip(.5 + .22 * cv2.remap(n, u.astype(F32), v.astype(F32), cv2.INTER_CUBIC), 0, 1)


def halo(ctx, c, r):
    u, v = ctx.uv()
    return np.hypot((u - c[0]) * ctx.W, (v - c[1]) * ctx.H) / (r * ctx.unit)


_TECHO = {}


def _techo(seed, n=2048):
    """la cara de arriba de las nubes: bultos sobre bultos. Se repite sin costura cada n píxeles"""
    if seed not in _TECHO:
        g = np.random.default_rng(seed)
        fx, fy = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)
        k = np.hypot(fx, fy)
        def banda(k0, s):
            q = np.fft.ifft2(np.fft.fft2(g.standard_normal((n, n))) * np.exp(-(np.log(np.maximum(k, .5) / k0) / s) ** 2)).real
            return (q / q.std()).astype(F32)
        gr = banda(9, .55)
        bul = lambda k0: np.sqrt(np.minimum(np.abs(banda(k0, .40)) * .60, 1.3) + .012)              # lomos redondos, valles en pliegue
        me = np.clip(.5 + .35 * gr, 0, 1.4)
        _TECHO[seed] = (1.15 * me ** 1.2 + (.60 * bul(24) + .26 * bul(56) + .10 * bul(130) + .035 * bul(300)) * (.35 + .75 * me)).astype(F32)
    return _TECHO[seed]


def mar(ctx, vh, f, altura, sol, luz, sombra, lejos, seed=3, bulto=.40, tam=30.0):
    """mar de nubes con volumen: cada rayo avanza hasta chocar con los bultos. altura del ojo sobre el techo medio = 1"""
    W, H = ctx.W, ctx.H
    u, v = ctx.uv()
    v0 = max(0, int((vh - .004) * H))
    e, a = ((v[v0:] - vh) * H / W / f).astype(F32), ((u[v0:] - .5) / f).astype(F32)
    t = _techo(seed)
    n = t.shape[0]
    med = float(t.mean())
    lee_ = lambda x, z: (cv2.remap(t, ((x / tam * n) % n).astype(F32), ((z / tam * n) % n).astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) - med) * bulto
    ds = np.concatenate([np.geomspace(.9, 90, 330)]).astype(F32) * altura
    D = np.full(e.shape, 1e3, F32)
    an, da = np.full(e.shape, 9.0, F32), 0.0
    viva_ = np.ones(e.shape, bool)
    for d in ds:
        h = -e * d + 1 - lee_(a * d, np.full_like(a, d))
        c = viva_ & (h <= 0)
        D[c] = (da + (d - da) * an / np.maximum(an - h, 1e-6))[c] if da else d
        viva_ &= ~c
        an, da = h, d
        if not viva_.any():
            break
    x, z = a * D, D
    k = np.maximum(D * 1.6 / (f * W), .02).astype(F32)
    hx, hz = (lee_(x + k, z) - lee_(x - k, z)) / (2 * k), (lee_(x, z + k) - lee_(x, z - k)) / (2 * k)
    N = np.stack([-hx, np.ones_like(hx), -hz], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    q = np.array((sol[0], .30, sol[1]), F32)
    q /= np.linalg.norm(q)
    h0 = lee_(x, z)
    som = np.ones_like(h0)
    for i in range(1, 15):                                                          # sombra de unos bultos en otros
        s = .055 * i
        som = np.minimum(som, np.clip(1 - 7 * (lee_(x + q[0] / .95 * s, z + q[2] / .95 * s) - h0 - .27 * s), 0, 1))
    li = np.clip((N @ q) * .95 + .16, 0, 1) * (.30 + .70 * som)
    hue = np.clip((h0 / bulto + .75) / 1.7, 0, 1)
    li = np.clip(.80 * li + .26 * hue, 0, 1)
    C = c_(*sombra) * (.80 + .34 * hue)[..., None] + (c_(*luz) - c_(*sombra)) * li[..., None]
    b = (~viva_) | (e > 0)
    k = np.clip(1 - np.exp(-(D / altura) / 26), 0, 1)[..., None]
    C = C + (c_(*lejos) - C) * k
    R, B = np.zeros((H, W, 3), F32), np.zeros((H, W), bool)
    R[v0:], B[v0:] = C, b
    return R, None, B


def _capa(C, I, Z, NZ):
    A = np.clip(C[..., 3], 0, 1)
    return A, A > .5


# ------------------------------------------------------------------ 2 · las piedras
def piedras(W, H, exr='piedras_sin.exr'):
    ctx = Ctx(W, H, 1955)
    u, v = ctx.uv()
    C, I, Z, NZ = lee(exr, W, H)
    A, q = _capa(C, I, Z, NZ)
    n1, n2, n3 = ctx.fbm(3.0, 5, sx=.55, sy=1.5), ctx.fbm(7.5, 4, sx=.45, sy=1.8), ctx.fbm(1.5, 3)
    N = ramp([(0, (146, 154, 166)), (.22, (184, 185, 184)), (.40, NIEBLA), (1, (198, 197, 192))], v + .10 * (n1 - .5))
    N = N * (.90 + .12 * n3 + .08 * n1)[..., None]
    N = N + (c_(234, 214, 170) - N) * (.46 * np.exp(-((u - .02) / .36) ** 2 - ((v - .20) / .24) ** 2) * (.6 + .8 * n1))[..., None]
    T = N.copy()
    reg, pl, ru = np.ones((H, W), np.uint8), np.zeros((H, W), np.uint8), (-.04 + .5 * (n1 - .5)).astype(F32)
    ab = abetos(ctx, [(.035, .33, .34, .34), (.115, .325, .25, .24), (.20, .33, .30, .20), (.31, .325, .22, .15), (.385, .33, .26, .13), (.52, .32, .20, .08)], 21) * (.95 + .35 * n2)
    T = T + (c_(86, 96, 104) - T) * np.clip(ab, 0, 1)[..., None]
    reg[ab > .14], pl[ab > .14] = LEJANO, 1
    M = viva(C, A, 1.22)
    l = lum(M)[..., None]
    sue, mur, per = I == 21, I == 20, (I > 0) & (I < 20)
    M = np.where((mur | sue)[..., None], l + (M - l) * .86, M)
    wx = .02 + (u - .5) / (43 / 36) * Z
    p1, p2 = MA.ruido(wx + 60, Z + 9, .8, 31, 4), MA.ruido(wx + 60, Z * .7 + 9, 4.5, 32, 3)
    sen = np.exp(-((wx - .10) / .60) ** 2)
    pz = smooth(.26, .60, sen + .55 * (p2 - .5) + .3 * (p1 - .5))
    g = c_(192, 196, 204) * (.84 + .24 * p1 + .16 * (p2 - .5))[..., None]
    g = g + (c_(118, 102, 72) * (.6 + .8 * p2)[..., None] - g) * (.70 * smooth(.54, .68, .5 * p1 + .5 * p2) * (1 - sen))[..., None]
    g = g + (c_(88, 77, 66) * (.62 + .76 * p2)[..., None] - g) * (.88 * pz)[..., None]
    pie = np.abs(lum(M) - blur(lum(M), 14 * ctx.U)) > 16                                       # los guijarros que ya trae la escena
    som = np.clip(lum(M) / 122, .40, 1.18)[..., None]
    M = np.where((sue & ~pie)[..., None], g * som, M)
    nie = smooth(.60, .86, NZ + .42 * (p2 - .5) + .30 * (ctx.fbm(50, 2) - .5)) * mur
    M = M + (c_(210, 215, 224) * np.clip(lum(M) / 100, .70, 1.15)[..., None] - M) * (.80 * nie)[..., None]
    l = lum(M)[..., None]
    M = np.where(per[..., None], np.clip(118 + (l + (M - l) * 1.05 - 118) * 1.12, 0, 255), M)
    nb = np.clip(1 - np.exp(-np.maximum(Z - 4.7, 0) / 5.2) + .20 * (n2 - .5) * smooth(5, 9, Z), 0, .985)
    lam = per & (I >= 9) & (u > .40) & (u < .58)
    nb = np.where(per, .10 * lam, nb)
    M = np.clip(M, 0, 255)
    M = M + (N - M) * nb[..., None]
    T = T + (M - T) * A[..., None]
    ru = np.where(q, np.nan, ru)
    ru = np.where(sue & q, .3 * (p1 - .5), ru)
    niebla = smooth(.40, .85, np.where(q, nb, 1 - np.clip(ab * 2, 0, 1)))
    reg[sue & q], pl[sue & q] = np.where(nb[sue & q] > .75, 1, CERCANO), 2
    reg[mur & q], pl[mur & q] = np.where(nb[mur & q] > .8, 1, ROCA), 3
    vie, muj = per & (u < .40), per & (u > .68)
    reg[per] = CERCANO
    pl[lam], pl[muj], pl[vie] = 4, 5, 6
    foco = np.zeros((H, W), F32)
    foco[per & np.isin(I, (1, 5, 8, 4))] = 1
    foco[lam] = 1
    foco = cv2.dilate(foco, np.ones((5, 5), np.uint8))
    foco[mur & q & (Z < 5.5)] = 1
    pr = np.clip(np.maximum(.72 * niebla, .86 * blur((per & (I == 1)).astype(F32), 2 * ctx.U)), 0, .9)
    pr = np.maximum(pr, .45 * per)
    cam = {0: camino([(0, .05), (1, .1), (1, .3), (0, .3), (0, .5), (1, .5)]), 1: camino([(0, .2), (.6, .2)]), 2: camino([(.5, .35), (.1, .5), (.6, .6), (.2, .8), (.8, .95), (0, 1)], .05),
           3: camino([(.52, .25), (.7, .2), (1, .1), (.8, .4), (1, .6), (.85, .9)], .05), 4: camino([(.49, .2), (.49, .6)], .035, .03), 5: camino([(.88, .15), (.77, .2), (.8, .4), (.78, .8)], .035, .03),
           6: camino([(.24, .55), (.24, .65), (.15, .75), (.28, .85), (.24, 1)], .035, .03)}
    return ctx, T, reg, ru.astype(F32), pl, cam, dict(tiza=c_(244, 234, 212), k_tiza=.60, k_hueco=.42, foco=foco, protege=pr.astype(F32)), dict(hilos=[lam, muj, vie], Z=np.where(q, Z, 60))


def maza(W, H):
    """la maza, sola, para que pueda golpear"""
    ctx, T, reg, ru, pl, cam, ac, ex = piedras(W, H, 'piedras.exr')
    I = lee('piedras.exr', W, H)[1]
    m = I == 15
    foco = m.astype(F32)
    ac = dict(ac, foco=foco)
    return ctx, T, np.full((H, W), CERCANO, np.uint8), ru, pl, cam, ac, dict(hilos=[], Z=ex['Z'], solo=m)


# ------------------------------------------------------------------ 4 · la cuerda
def casa(W, H):
    ctx = Ctx(W, H, 1956)
    u, v = ctx.uv()
    C, I, Z, NZ = lee('casa.exr', W, H)
    A = np.clip(C[..., 3], 0, 1)
    M = viva(C, A, 1.12, 1.02, 1.0)
    n1, n2 = ctx.fbm(3.0, 5), ctx.fbm(9, 4, sx=.5, sy=1.6)
    per = np.isin(I, (1, 2, 3, 4))
    pap, luzb, lam, mesa, mad, sho, pared = I == 6, I == 7, I == 5, I == 20, I == 21, I == 22, I == 23
    # el aire de la habitación: la luz se abre alrededor de la bombilla
    h = halo(ctx, (.399, .300), .36)
    lz = np.exp(-(h * 1.7) ** 1.25)
    M = M + c_(255, 176, 84) * (.34 * lz * (~per) * (~pap) + .05 * lz)[..., None] * (.75 + .5 * n1)[..., None]
    M = np.where(pared[..., None], M * (.80 + .5 * n1)[..., None] + c_(10, 9, 14) * (n2)[..., None], M)
    ma = (I == 1) & (u > .33) & (u < .43) & (v > .60) & (v < .76)                              # la mano que toca la cuerda, a contraluz del papel
    M = np.where(ma[..., None], np.clip(M, 0, 255) * c_(.80, .60, .46), M)
    pelo = I == 3                                                                         # pelo negro: brilla, pero no clarea
    l = lum(M)
    M = np.where(pelo[..., None], c_(1.06, 1.0, .96) * (62 * (1 - np.exp(-l / 62)) * (.62 + .55 * ctx.fbm(70, 2)))[..., None] + c_(4, 5, 10), M)
    nina_ = (I == 1) & (u < .30)
    l = lum(M)[..., None]
    M = np.where(nina_[..., None], l + (M - l) * .70, M)
    M = np.where(sho[..., None], M * (.86 + .30 * n1)[..., None], M)
    M = np.where(mesa[..., None], M * (.84 + .34 * ctx.fbm(10, 3, sx=.18, sy=3.0))[..., None], M)
    M = M + c_(14, 18, 34) * (.55 * smooth(70, 5, lum(M)))[..., None]                       # lo oscuro no es negro: es azul
    T = np.clip(M, 0, 252)
    reg, pl = np.full((H, W), CERCANO, np.uint8), np.zeros((H, W), np.uint8)
    reg[sho | pared] = LEJANO
    pl[mad], pl[mesa], pl[per], pl[pap], pl[lam | luzb] = 1, 2, 3, 4, 6
    nin = per & (u < .37)
    mano = per & (u > .30) & (u < .42) & (v > .62) & (v < .74)
    pl[nin | mano] = 5
    ru = np.where(sho, np.pi / 2 + .3 * (n1 - .5), np.where(pared, .25 + .6 * (n2 - .5), np.where(mesa, .12 * (n1 - .5), np.nan))).astype(F32)
    foco = (per | lam | luzb | pap).astype(F32)
    pr = np.clip(np.maximum.reduce([.86 * blur((I == 1).astype(F32), 2 * ctx.U), .45 * per, .60 * pap, .80 * blur((lam | luzb).astype(F32), 4 * ctx.U)]), 0, .9)
    cam = {0: camino([(.4, .3), (0, .2), (0, .7), (.4, .6), (.7, .2), (1, .1), (1, .7)], .05), 1: camino([(0, .1), (.55, .1), (.55, .7)], .05), 2: camino([(.4, .97), (0, .95), (1, .95)], .05),
           3: camino([(.52, .30), (.51, .40), (.45, .47), (.62, .45), (.7, .7)], .035, .03), 4: camino([(.36, .52), (.45, .65), (.36, .75), (.6, .5), (.6, .9), (.4, .9)], .04, .04), 5: camino([(.16, .42), (.20, .55), (.12, .7), (.3, .72), (.38, .68), (.2, .95)], .035, .03), 6: camino([(.4, .28), (.4, .1)], .03)}
    cu = lee_cuerda(W, H, I)
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(252, 214, 160), k_tiza=.40, k_hueco=.34, foco=foco, protege=pr.astype(F32)), dict(hilos=[lam | luzb], Z=np.where(A > .5, Z, 9), cuerda=cu)


def lee_cuerda(W, H, I):
    """por dónde pasa la cuerda en la foto del periódico, en píxeles: el camino claro entre las dos cinturas"""
    return np.array([(716, 637), (742, 664), (772, 693), (806, 717), (840, 732), (872, 741)], F32) * (W / 1920)


# ------------------------------------------------------------------ 5 · la noche
def noche(W, H):
    ctx = Ctx(W, H, 1972)
    u, v = ctx.uv()
    C, I, Z, NZ = lee('noche.exr', W, H)
    A, q = _capa(C, I, Z, NZ)
    ys, xs = np.nonzero(I == 6)
    lu = (xs.mean() / W, ys.mean() / H)
    n1, n2 = ctx.fbm(2.2, 5, sx=.7, sy=1.3), ctx.fbm(6.0, 4, sx=.5, sy=1.7)
    N = ramp([(0, (17, 22, 38)), (.45, (27, 35, 56)), (.80, (41, 51, 74)), (1, (52, 62, 84))], v + .22 * (n1 - .5) + .06 * (u - .5))
    r1, r2, r3 = rayas(ctx, -21, 95, 5.0, 1), rayas(ctx, -17, 48, 2.6, 2), rayas(ctx, -25, 170, 13, 3)
    cal = 1 - .62 * smooth(.42, .22, u) * smooth(.30, .50, v)                                    # abajo a la izquierda la ventisca es más honda: ahí se lee
    N = N * (.62 + .50 * r3 + .26 * n2)[..., None] + c_(58, 70, 98) * (cal * (1.0 * smooth(.58, .92, r1) + .55 * smooth(.62, .92, r2)))[..., None]
    h = halo(ctx, lu, .30)
    lz = np.exp(-(h * 2.0) ** 1.15)
    calor = c_(255, 158, 62) * (.92 * lz * (.55 + .55 * r3 + .55 * smooth(.52, .85, r1)))[..., None]
    T = N + calor
    T = T + (c_(255, 222, 150) - T) * np.clip(.95 * np.exp(-(h / .115) ** 2), 0, 1)[..., None]
    M = viva(C, A, 1.30, .98, 1.05, 90)
    M = M + c_(16, 22, 42) * (.62 * smooth(80, 5, lum(M)))[..., None]
    # la nieve que se le pega por el lado del viento
    per = q & (I < 5)
    bo = np.clip(blur(per.astype(F32), 7 * ctx.U), 0, 1)
    pega = per * smooth(.98, .55, bo) * smooth(.42, .70, n2 * .5 + r2 * .5) * (I != 1)
    M = M + (c_(150, 150, 158) * (.55 + .9 * lz)[..., None] - M) * (.60 * pega)[..., None]
    T = T + (np.clip(M, 0, 255) - T) * A[..., None]
    v2 = smooth(.52, .86, r1) * smooth(.45, .75, r3) * .34                                      # y la que pasa por delante
    T = T + (c_(120, 126, 146) + c_(120, 74, 20) * (2.0 * lz)[..., None] - T) * (v2 * np.where(I == 1, .25, 1.0) * np.where(np.isin(I, (5, 6)), .1, 1))[..., None]
    T = np.clip(T, 0, 252)
    reg, pl = np.ones((H, W), np.uint8), np.zeros((H, W), np.uint8)
    reg[q] = CERCANO
    far = np.isin(I, (5, 6)) & q
    pl[per], pl[far] = 2, 3
    pl[(h < .35) & ~q] = 1
    ru = np.where(q, np.nan, np.radians(20.0) + .35 * (n1 - .5)).astype(F32)
    foco = cv2.dilate((far | (I == 1)).astype(F32), np.ones((5, 5), np.uint8))
    pr = np.clip(np.maximum.reduce([.86 * blur((I == 1).astype(F32), 2 * ctx.U), .45 * per, .85 * np.exp(-(h / .5) ** 2), .55 * (~q)]), 0, .9)
    cam = {0: camino([(0, .05), (1, .1), (1, .5), (0, .4), (0, .8), (1, 1)], .06), 1: camino([(.42, .32), (.30, .3), (.42, .5), (.5, .3)], .05), 2: camino([(.60, .38), (.56, .25), (.68, .5), (.75, .9), (.6, .85)], .035, .03), 3: camino([(.42, .33), (.42, .12), (.42, .4)], .03)}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(214, 214, 222), k_tiza=.42, k_hueco=.30, foco=foco, protege=pr.astype(F32)), dict(hilos=[far], Z=np.where(q, Z, 7), luz=lu)


# ------------------------------------------------------------------ 6 · las tres
def tres(W, H):
    ctx = Ctx(W, H, 1974)
    u, v = ctx.uv()
    C, I, Z, NZ = lee('tres.exr', W, H)
    A, q = _capa(C, I, Z, NZ)
    n1, n2 = ctx.fbm(2.4, 5, sx=.4, sy=1.8), ctx.fbm(8, 4, sx=.35, sy=2.2)
    vh, f = .70, 80 / 36
    S = L1
    h = halo(ctx, S, 1.0)
    T = ramp([(0, (46, 72, 122)), (.30, (92, 118, 158)), (.56, (190, 176, 160)), (.70, (238, 200, 146)), (1, (238, 200, 146))], v + .10 * (n1 - .5) - .10 * np.exp(-(h / .35) ** 2) + .16 * np.exp(-(h / .42) ** 2))
    T = T * (.93 + .14 * n1)[..., None]
    T = T + (c_(255, 226, 168) - T) * (.92 * np.exp(-(h / .165) ** 1.25))[..., None]
    T = T + (c_(255, 250, 232) - T) * np.exp(-(h / .044) ** 4)[..., None]
    cir = smooth(.60, .80, n1 * .6 + n2 * .4) * smooth(.62, .25, v)                              # cirros finos
    T = T + (c_(246, 222, 188) - T) * (.45 * cir)[..., None]
    # las nubes, abajo, y dos o tres puntas que sobresalen
    B, h0, b = mar(ctx, vh, f, 1.0, (-.05, 1.0), (255, 224, 176), (104, 116, 158), (240, 206, 158), 5)
    B = B + (c_(255, 236, 196) - B) * (.55 * np.exp(-((u - S[0]) / .16) ** 2) * smooth(.98, .72, v))[..., None]
    T = np.where(b[..., None], B, T)
    import superficie as SU
    import cumbre as CU
    from samagaon import _wgs
    a = np.radians(80)
    inv = lambda x, y: tuple(z[0] for z in _wgs(x, y))
    V = SU.Vista(W, H, (*inv(*CU.CUMBRE[:2]), 8160), (*inv(CU.CUMBRE[0] + 9000 * np.sin(a), CU.CUMBRE[1] + 9000 * np.cos(a)), 8160), 2 * np.degrees(np.arctan(.5 / f)), 70000, desv=(0, vh - .5))
    pu = smooth(5350, 5900, V.z + 500 * (n1 - .5)) * (V.D > 24000)
    T = T + (c_(128, 126, 152) + c_(70, 44, 10) * smooth(.2, .5, V.lejos(75, 8))[..., None] - T) * (.62 * pu * np.exp(-V.D / 90000))[..., None]
    M = viva(C, A, 1.10, 1.02, 1.04, 112)
    M = M + c_(20, 26, 52) * (.35 * smooth(70, 5, lum(M)))[..., None]
    T = T + (M - T) * A[..., None]
    T = np.clip(T, 0, 254)
    reg, pl = np.zeros((H, W), np.uint8), np.zeros((H, W), np.uint8)
    reg[b], pl[b] = NUBE, 1
    reg[q] = CERCANO
    a_, b_, c__ = q & (u < .60), q & (u >= .60) & (u < .80), q & (u >= .80)
    pl[b_], pl[a_], pl[c__] = 2, 3, 4
    sol_ = (h < .052) & ~q
    ru = np.where(q, np.nan, -.05 + .5 * (n1 - .5)).astype(F32)
    gaf = q & (I == 4) & (((u - .468) / .07) ** 2 + ((v - .268) / .05) ** 2 < 1)                       # los cristales de la primera
    foco = np.maximum(np.isin(I, (1, 3, 4)).astype(F32) * q, (b & ~q).astype(F32))
    pr = np.clip(np.maximum.reduce([.88 * blur((I == 1).astype(F32), 2 * ctx.U), .45 * q, .85 * np.exp(-(h / .09) ** 2), .86 * (~q)]), 0, .9)
    cam = {0: camino([(.4, .27), (.1, .2), (.1, .5), (.5, .6), (.6, .05), (1, .1)], .06), 1: camino([(.4, .75), (0, .75), (0, 1), (.4, 1)], .06), 2: camino([(.71, .2), (.71, .33), (.75, .5), (.7, .9)], .035, .03),
           3: camino([(.51, .22), (.51, .38), (.5, .6), (.45, .9), (.6, .9)], .035, .03), 4: camino([(.93, .28), (.93, .42), (.83, .4), (.92, .6), (.92, 1)], .035, .03)}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(255, 236, 200), k_tiza=.50, k_hueco=.34, foco=foco, protege=pr.astype(F32)), dict(hilos=[sol_, gaf], Z=np.where(q, Z, 40), luz=S)


# ------------------------------------------------------------------ 7 · la lámpara
def tienda(W, H):
    ctx = Ctx(W, H, 2012)
    u, v = ctx.uv()
    C, I, Z, NZ = lee('tienda.exr', W, H)
    A, q = _capa(C, I, Z, NZ)
    n1, n2 = ctx.fbm(2.2, 5, sx=.6, sy=1.4), ctx.fbm(6.0, 4, sx=.5, sy=1.7)
    N = ramp([(0, (28, 36, 60)), (.30, (62, 76, 108)), (1, (92, 106, 136))], v + .30 * (n1 - .5))
    r1, r3 = rayas(ctx, 9, 85, 5.5, 11), rayas(ctx, 14, 170, 15, 13)
    N = N * (.80 + .40 * r3)[..., None] + c_(36, 40, 50) * smooth(.55, .9, r1)[..., None]
    M = viva(C, A, 1.75, .92, 1.06, 92)
    tel, hoj = (I == 2) & q, (I == 6) & q
    M = np.where(tel[..., None], viva(C, A, 1.25, 1.0, 1.05, 110), M)
    M = np.where(hoj[..., None], np.clip(M * 1.35 + 26, 0, 255), M)
    nb = np.clip(1 - np.exp(-np.maximum(Z - 3.6, 0) / 3.8) + .45 * (n1 - .5) * smooth(3.2, 5, Z), 0, .95)
    nb = np.where(tel | hoj | (I == 5), 0, nb)
    M = M + (N - M) * nb[..., None]
    T = N + (np.clip(M, 0, 255) - N) * A[..., None]
    # nieve en polvo, todavía en el aire
    po = smooth(.55, .90, r3 * .6 + n1 * .4) * smooth(1.05, .35, v) * np.where(tel, .15, np.where(hoj, .3, 1.0))
    T = T + (c_(140, 154, 182) - T) * (.50 * po)[..., None]
    h = halo(ctx, L2, .26)
    T = T + c_(255, 170, 74) * (.26 * np.exp(-(h * 1.5) ** 1.3) * (.7 + .6 * n1) * (~tel))[..., None]
    T = T + (c_(255, 246, 212) - T) * (.94 * np.exp(-(h / .115) ** 2.4))[..., None]
    T = np.clip(T, 0, 254)
    reg, pl = np.ones((H, W), np.uint8), np.zeros((H, W), np.uint8)
    reg[q] = np.where(nb[q] > .7, NUBE, ROCA)
    reg[tel | hoj] = CERCANO
    pl[q & (I == 20)], pl[q & (I == 21)], pl[tel | (I == 5)], pl[hoj] = 1, 2, 3, 4
    ter = q & (I == 21) & (u < .52) & (Z < 3.6)
    pl[ter] = 4
    ru = np.where(q, np.nan, -np.radians(10) + .5 * (n1 - .5)).astype(F32)
    M_ = lum(T)
    foco = (tel | hoj | (I == 5) | ter | (q & (Z < 6) & (np.abs(M_ - blur(M_, 9 * ctx.U)) > 7))).astype(F32)
    pr = np.clip(np.maximum.reduce([.55 * tel, .6 * hoj, .85 * np.exp(-(h / .4) ** 2), .5 * (~q)]), 0, .9)
    cam = {0: camino([(0, .05), (1, .05), (1, .3), (0, .3)], .06), 1: camino([(0, .6), (.4, .8), (1, .5), (1, .8), (0, 1), (1, 1)], .06), 2: camino([(0, .4), (.3, .25), (1, .3), (.6, .6), (1, .7)], .06), 3: camino([(.30, .5), (.2, .45), (.4, .6), (.1, .75), (.45, .75)], .05), 4: camino([(.4, .5), (.6, .4), (.9, .05)], .05)}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(226, 230, 240), k_tiza=.50, k_hueco=.34, foco=foco, protege=pr.astype(F32)), dict(hilos=[(h < .20) & tel], Z=np.where(q, Z, 9), luz=L2, hojas=hoj)


# ------------------------------------------------------------------ 8 · la cumbre, y lo que quedaba
CH = 1900                                                                      # el cuadro alto; el primer encuadre es de 820 a 1900
VH, FC = 1360 / 1900, 1866 / 1920


def _ctx_alto(W, seed):
    ctx = Ctx(W, int(CH * W / 1920), seed)
    ctx.U = float(np.sqrt(W * W * 1080 / 1920)) / 1946                                 # el pincel es el mismo que en los demás
    return ctx


def cresta(W, H=None):
    """lo de detrás: el cielo, el mar de nubes con el Ganesh y el Himalchuli en su sitio, y la arista que sigue"""
    ctx = _ctx_alto(W, 8163)
    H = ctx.H
    u, v = ctx.uv()
    C, I, Z, NZ = lee('cresta.exr', W, H)
    A, q = _capa(C, I, Z, NZ)
    n1, n2 = ctx.fbm(2.4, 5, sx=.4, sy=1.8), ctx.fbm(8, 4, sx=.35, sy=2.2)
    S = (.30, VH)
    h = halo(ctx, S, 1.0)
    T = ramp([(0, (20, 34, 74)), (.22, (36, 60, 112)), (.45, (74, 104, 152)), (.60, (150, 160, 176)), (.70, (236, 196, 142)), (1, (236, 196, 142))], v + .07 * (n1 - .5) + .05 * np.exp(-(h / .55) ** 2))
    T = T * (.93 + .14 * n1)[..., None]
    T = T + (c_(255, 220, 158) - T) * (.90 * np.exp(-(h / .20) ** 1.2))[..., None]
    cir = smooth(.60, .80, n1 * .6 + n2 * .4) * smooth(.70, .45, v) * smooth(.10, .45, v)
    T = T + (c_(244, 216, 184) - T) * (.40 * cir)[..., None]
    B, h0, b = mar(ctx, VH, FC, 1.0, (-.2, 1.0), (255, 224, 176), (104, 116, 154), (242, 206, 156), 8)
    B = B + (c_(255, 236, 194) - B) * (.62 * np.exp(-((u - S[0]) / .13) ** 2) * smooth(.98, .73, v))[..., None]
    T = np.where(b[..., None], B, T)
    import superficie as SU
    import cumbre as CU
    from samagaon import _wgs
    a = np.radians(128)
    inv = lambda x, y: tuple(z[0] for z in _wgs(x, y))
    V = SU.Vista(W, H, (*inv(*CU.CUMBRE[:2]), 8168), (*inv(CU.CUMBRE[0] + 9000 * np.sin(a), CU.CUMBRE[1] + 9000 * np.cos(a)), 8168), 2 * np.degrees(np.arctan(.5 / FC)), 75000, desv=(0, VH - .5))
    pu = smooth(5900, 6350, V.z + 500 * (n1 - .5) + 260 * (n2 - .5)) * (V.D > 11500)
    li = np.where(V.dentro, V.lejos(112, 6), V.lejos(112, 6))
    mo = c_(92, 100, 138) + (c_(250, 198, 138) - c_(92, 100, 138)) * smooth(.10, .42, li)[..., None]
    ai = np.exp(-V.D / 60000)
    T = T + (mo - T) * (pu * np.clip(.25 + .85 * ai, 0, 1))[..., None]
    T = T + (c_(255, 246, 220) - T) * np.exp(-(h / .036) ** 4)[..., None]
    M = viva(C, A, 1.10, 1.0, 1.05, 130)
    # la ladera en sombra no es un plano: el viento la ha peinado
    som = q & (blur(lum(M), 3 * ctx.U) < 190)
    e1, e2 = rayas(ctx, 40, 120, 7, 21), rayas(ctx, 52, 60, 4, 22)
    M = np.where(som[..., None], M * (.80 + .07 * e1 + .07 * e2 + .34 * ctx.fbm(9, 5, sx=.8, sy=1.4))[..., None] + c_(10, 14, 26) * n2[..., None], M)
    ai = np.where(som, .05, np.clip((Z - 9) / 60, 0, .22))
    M = M + (c_(150, 160, 188) - M) * ai[..., None]
    T = T + (np.clip(M, 0, 255) - T) * A[..., None]
    T = np.clip(T, 0, 254)
    reg, pl = np.zeros((H, W), np.uint8), np.zeros((H, W), np.uint8)
    reg[b], pl[b] = NUBE, 1
    reg[pu > .5], pl[pu > .5] = LEJANO, 1
    reg[q], pl[q] = MONTANA, 2
    ru = np.where(q, np.nan, -.05 + .5 * (n1 - .5)).astype(F32)
    ru = np.where(som, np.radians(48) + 1.5 * (ctx.fbm(5, 3) - .5), ru)
    ru = np.where(q & ~som, np.radians(-72) + .3 * (n1 - .5), ru).astype(F32)
    foco = (q & (np.abs(lum(M) - blur(lum(M), 12 * ctx.U)) > 8)).astype(F32)
    foco = np.maximum(foco, (b & ~q).astype(F32))
    pr = np.clip(np.maximum.reduce([.85 * np.exp(-(h / .08) ** 2), .35 * q, .86 * (~q)]), 0, .9)
    cam = {0: camino([(.3, .7), (0, .6), (1, .6), (1, .3), (0, .3), (0, 0), (1, 0)], .06), 1: camino([(.3, .74), (0, .75), (1, .75), (0, 1), (1, 1)], .06), 2: camino([(.7, .85), (.55, .65), (.5, .57), (.60, .41), (.7, .6), (.9, .9)], .06)}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(255, 238, 206), k_tiza=.55, k_hueco=.34, foco=foco, protege=pr.astype(F32)), dict(hilos=[(h < .05) & ~q], Z=np.where(q, Z, 400), luz=S)


def solo(W, H=None):
    """lo de delante: la antecima, quien está sentado y el final de la cuerda fija"""
    ctx = _ctx_alto(W, 6350)
    H = ctx.H
    u, v = ctx.uv()
    C, I, Z, NZ = lee('solo.exr', W, H)
    A, q = _capa(C, I, Z, NZ)
    ctx2, T, *_ = cresta(W)
    n1 = ctx.fbm(5, 4, sx=.4, sy=2.2)
    M = viva(C, A, 1.12, 1.02, 1.05, 125)
    nie, per = q & (I == 20), q & (I < 20)
    M = np.where(nie[..., None], M * (.90 + .20 * n1)[..., None], M)
    M = M + c_(16, 22, 44) * (.35 * smooth(70, 5, lum(M)))[..., None]
    T = T + (np.clip(M, 0, 255) - T) * A[..., None]
    T = np.clip(T, 0, 254)
    reg, pl = np.full((H, W), CERCANO, np.uint8), np.zeros((H, W), np.uint8)
    pl[per] = 1
    ru = np.where(nie, -.04 + .4 * (n1 - .5), np.nan).astype(F32)
    foco = per.astype(F32)
    pr = np.clip(np.maximum(.88 * blur(((I == 1) & q).astype(F32), 2 * ctx.U), .45 * per), 0, .9)
    cam = {0: camino([(0, .92), (1, .88), (1, 1), (0, 1)], .06), 1: camino([(.64, .72), (.64, .77), (.56, .82), (.7, .84), (.6, .95), (.72, .97), (.85, .93)], .035, .03)}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(255, 238, 206), k_tiza=.55, k_hueco=.34, foco=foco, protege=pr.astype(F32)), dict(hilos=[], Z=Z, solo=A > .5)


# ------------------------------------------------------------------ 9 · la mano
def _remate(W, H, exr, seed=1955):
    ctx = Ctx(W, H, seed)
    u, v = ctx.uv()
    C, I, Z, NZ = lee(exr, W, H)
    A, q = _capa(C, I, Z, NZ)
    q = q & ~((I == 1) & (u < .10))
    A = A * q
    n1, n2, n3 = ctx.fbm(3.0, 5, sx=.55, sy=1.5), ctx.fbm(7.5, 4, sx=.45, sy=1.8), ctx.fbm(1.5, 3)
    N = ramp([(0, (150, 157, 168)), (.30, (190, 190, 187)), (.55, NIEBLA), (1, NIEBLA)], v + .12 * (n1 - .5))
    N = N * (.92 + .10 * n3 + .07 * n1)[..., None]
    N = N + (c_(236, 216, 172) - N) * (.44 * np.exp(-((u - .05) / .42) ** 2 - ((v - .30) / .30) ** 2) * (.6 + .8 * n1))[..., None]
    M = viva(C, A, 1.16, .98, 1.08, 118)
    sto = q & (I == 20)
    l = lum(M)[..., None]
    M = np.where(sto[..., None], l + (M - l) * .82, M)
    cu = q & (I == 2)
    M = np.where(cu[..., None], M * c_(.80, .74, .80), M)
    nie = smooth(.92, 1.06, NZ + .75 * (n2 - .5) + .55 * (ctx.fbm(26, 3) - .5)) * sto
    M = np.where(sto[..., None], M * (.70 + .30 * n2)[..., None], M)                         # pizarra, no yeso
    M = M + (c_(208, 213, 222) * np.clip(lum(M) / 100, .72, 1.12)[..., None] - M) * (.72 * nie)[..., None]
    nb = np.clip(1 - np.exp(-np.maximum(Z - 1.62, 0) / .62), 0, .92) * sto
    M = np.clip(M, 0, 255)
    M = M + (N - M) * nb[..., None]
    T = N + (M - N) * A[..., None]
    reg, pl = np.ones((H, W), np.uint8), np.zeros((H, W), np.uint8)
    reg[sto], pl[sto] = ROCA, 1
    per = q & ~sto
    reg[per], pl[per] = CERCANO, 2
    ru = np.where(q, np.nan, -.04 + .5 * (n1 - .5)).astype(F32)
    foco = (per | (sto & (nb < .5))).astype(F32)
    pr = np.clip(np.maximum.reduce([.74 * (~q), .7 * nb, .86 * blur(((I == 1) & q).astype(F32), 2 * ctx.U), .45 * per]), 0, .9)
    cam = {0: camino([(0, .1), (1, .1), (1, .4), (0, .4)], .06), 1: camino([(0, .6), (1, .5), (1, .8), (0, .9), (1, 1)], .05), 2: camino([(0, .5), (.35, .65), (.45, .68), (.6, .75)], .035)}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(244, 234, 212), k_tiza=.60, k_hueco=.42, foco=foco, protege=pr.astype(F32)), dict(hilos=[], Z=np.where(q, Z, 9), solo=per)


def muro(W, H):
    r = _remate(W, H, 'ultima_sin.exr')
    r[7].pop('solo')
    return r


def mano(W, H):
    return _remate(W, H, 'ultima.exr')


def bruma(W, H=None):
    """la niebla que tapa la arista: quien está sentado cree que detrás no hay nada"""
    ctx = _ctx_alto(W, 6)
    H = ctx.H
    u, v = ctx.uv()
    _, T, *_ = cresta(W)
    q = _capa(*lee('cresta.exr', W, H))[1]
    n1, n2, n3 = ctx.fbm(3.2, 5, sx=.6, sy=1.5), ctx.fbm(8, 4, sx=.45, sy=1.9), ctx.fbm(1.6, 4)
    h = halo(ctx, (.30, VH), .62)
    N = ramp([(0, (74, 100, 146)), (.34, (92, 116, 156)), (.46, (128, 142, 168)), (.60, (190, 180, 172)), (.70, (226, 200, 164)), (.80, (200, 190, 186)), (1, (184, 186, 200))], v + .12 * (n1 - .5) - .06 * (n3 - .5))
    N = N + (c_(150, 160, 186) - N) * (.55 * smooth(.45, 1.0, u + .2 * (n1 - .5)))[..., None]             # a la derecha ya no llega el sol: la niebla es azul
    N = N * (.88 + .26 * n1 * (.5 + n2))[..., None]
    N = N + (c_(255, 224, 170) - N) * (.62 * np.exp(-h ** 1.3) * (.6 + .8 * n1))[..., None]
    # un banco ancho, sin contorno: si tuviera la forma de la arista, la delataría
    g = smooth(.14, .98, u + .22 * (n3 - .5) + .12 * (n1 - .5) + .10 * (.4 - v))                              # por la izquierda empieza siendo del color del cielo
    fila = T[:, int(.33 * T.shape[1]):int(.36 * T.shape[1])].astype(F32).mean(1, keepdims=True)                             # el cielo de su altura, nunca la arista
    fila = np.repeat(blur(np.repeat(fila, 9, 1), 40 * ctx.U)[:, 4:5], T.shape[1], 1)
    N = N * g[..., None] + fila * (1 - g[..., None])
    cen = smooth(.20, .52, u + .22 * (n3 - .5) + .12 * (n1 - .5)) * (1 - np.exp(-(h / .30) ** 3)) * smooth(.30, .47, v + .10 * (n1 - .5) + .10 * (n3 - .5) + .05 * (u - .5))
    a = smooth(.12, .62, cen + .35 * (n1 - .5) * cen)
    a = np.maximum(a, blur(cv2.dilate(q.astype(F32), np.ones((15, 15))), 16 * ctx.U) * smooth(.36, .405, v))
    T = np.clip(T + (N - T) * a[..., None], 0, 254)
    so = a > .06
    ru = (-.03 + .7 * (n1 - .5)).astype(F32)
    cam = {0: camino([(.4, .9), (1, .9), (.4, .75), (1, .7), (.4, .6), (.9, .55), (.5, .45), (.7, .42)], .08)}
    return ctx, T, np.full((H, W), NUBE, np.uint8), ru, np.zeros((H, W), np.uint8), cam, dict(tiza=c_(255, 238, 206), k_tiza=.4, k_hueco=.3), dict(hilos=[], Z=np.full((H, W), 60, F32), solo=so)


def relleno(T, m):
    """lo que habría detrás: el color de alrededor, de fuera hacia dentro"""
    H, W = m.shape
    n = [(np.where(m[..., None], 0, T).astype(F32), (~m).astype(F32))]
    while min(n[-1][1].shape) > 4:
        a, w = n[-1]
        n.append((cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), cv2.resize(w, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)))
    a, w = n[-1]
    f = a / np.maximum(w, 1e-4)[..., None]
    for a, w in n[-2::-1]:
        f = cv2.resize(f, (w.shape[1], w.shape[0]), interpolation=cv2.INTER_CUBIC)
        k = np.clip(w * 1.0, 0, 1)[..., None]
        f = a + f * (1 - k)
    return np.where(m[..., None], f, T)


def _fondo(nom, k):
    """el mismo cuadro sin una de sus figuras, para que pueda moverse"""
    def g(W, H):
        ctx, T, reg, ru, pl, cam, ac, ex = CUADROS[nom](W, H)
        m = ex['hojas'] if k == 'hojas' else np.any(ex['hilos'], 0) if k == 'todos' else ex['hilos'][k]
        m = cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))).astype(bool)
        T2 = relleno(T, m)
        n = ctx.fbm(6, 4, sx=.6, sy=1.5)
        T2 = np.where(m[..., None], T2 * (.93 + .14 * n)[..., None], T2)
        reg = np.where(m, reg[np.clip(np.argmax(~m, 0), 0, H - 1)[None], np.arange(W)[None]], reg).astype(np.uint8)
        ru = np.where(m, np.radians(20) if nom == 'noche' else np.pi / 2 if nom == 'casa' else -.05, ru).astype(F32)
        ac = {a: b for a, b in ac.items() if a not in ('foco',)}
        return ctx, T2, reg, ru, np.zeros_like(pl), {}, ac, dict(hilos=[], Z=ex['Z'], solo=m, de=nom)
    return g


def con_extra(f):
    """los dos cuadros de la propuesta, con sus hilos"""
    def g(W, H):
        import samagaon as SA
        import vecinos as VE
        if f == 'samagaon':
            r = SA.samagaon(W, H, SA.anda)
            return (*r[:7], dict(hilos=[r[4] == 6], Z=np.where(r[4] == 0, 3e4, np.where(np.isin(r[4], (1, 2)), 9000, 20)), solo=None))
        r = VE.vecinos(W, H)
        I, Z = lee('sama.exr', W, H)[1:3]
        return (*r, dict(hilos=[r[4] == 7, r[4] == 5, r[4] == 6], Z=Z))
    return g


CUADROS = dict(samagaon=con_extra('samagaon'), vecinos=con_extra('vecinos'), piedras=piedras, maza=maza, casa=casa, noche=noche, tres=tres, tienda=tienda, cresta=cresta, solo=solo, bruma=bruma, muro=muro, mano=mano)
for _n, _k in (('samagaon', 0), ('piedras', 0), ('casa', 0), ('noche', 0), ('tienda', 'hojas')):
    CUADROS[_n + '_f'] = _fondo(_n, _k)
CUADROS['piedras_ff'], CUADROS['vecinos_ff'] = _fondo('piedras', 'todos'), _fondo('vecinos', 'todos')              # sin nadie: el suelo por el que pasan


def pinta(nom, W=1920, H=1080):
    ctx, T, reg, ru, pl, cam, ac, ex = CUADROS[nom](W, H)
    H = ctx.H
    guarda(f'{SAL}/{nom}_objetivo.jpg', T)
    k = {}
    if ex.get('solo') is not None:                                                # una capa: solo lo suyo, sobre el cuadro de detrás
        de = ex.get('de') or {'maza': 'piedras', 'solo': 'cresta', 'bruma': 'cresta', 'mano': 'muro'}[nom]
        z = np.load(f'{SAL}/{de}_C.npy').astype(F32)
        so = cv2.dilate(ex['solo'].astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        z[np.repeat(np.repeat(so, 2, 0), 2, 1)] = (34, 36, 48)                    # imprimación: la capa ha de sostenerse sola cuando se mueva
        k = dict(base=z, sin=~ex['solo'].astype(bool)) if nom in ('maza', 'solo', 'mano') else dict(base=np.load(f'{SAL}/{de}_C.npy').astype(F32), solo=so)
    if nom == 'bruma':
        from pintor import PASADAS
        k['pasadas'] = PASADAS[:3]
    c = Cuadro(ctx, T, reg, ru, pl, cam, **k, **ac)
    np.save(f'{SAL}/{nom}_C.npy', np.clip(c.C, 0, 255).astype(np.uint8))
    cv2.imwrite(f'{SAL}/{nom}.png', c.final()[..., ::-1])
    c.guarda(f'{SAL}/{nom}.npz')
    np.savez_compressed(f'{SAL}/{nom}_x.npz', hilos=np.array([h.astype(np.uint8) for h in ex['hilos']]) if ex['hilos'] else np.zeros((0, H, W), np.uint8), Z=ex['Z'].astype(np.float16), luz=np.array(ex.get('luz', (0, 0))), reg=reg, hojas=ex.get('hojas', np.zeros((1, 1), bool)))


if __name__ == '__main__':
    if sys.argv[1] == 'objetivo':
        W, H = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 3 else (960, 540)
        guarda(f"{os.environ.get('VER', SAL)}/o_{sys.argv[2]}.jpg", CUADROS[sys.argv[2]](W, H)[1])
    else:
        for n in sys.argv[2:]:
            pinta(n)
