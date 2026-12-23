"""figuras.py — las escenas con personas: la figura modelada (personas/*.py) entra en un paisaje real y todo se pinta junto.

    python3 figuras.py noche 1920 1080 ../salida/noche.png [--objetivo]
"""
import os
import sys

import cv2
import numpy as np

import superficie as S
from base import F32, Ctx, blur, lum, mix, ramp, smooth
from cuadro import Cuadro, camino, guarda
from montes import km, lienzo_noche, monte
from paisajes import CERCANO, CIELO, LEJANO, MONTANA, ROCA, c_, material

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, 'personas'))
from revela import lee, tono  # noqa: E402

SAL = os.path.join(AQUI, '..', 'salida')


def trae(exr, W, H, expo=1.0):
    """→ color 0..255 sin premultiplicar, alfa, índice de objeto"""
    A, I, _ = lee(os.path.join(SAL, exr))
    A, I = cv2.resize(A.astype(F32), (W, H), interpolation=cv2.INTER_AREA), cv2.resize(I.astype(F32), (W, H), interpolation=cv2.INTER_NEAREST)
    a = np.clip(A[..., 3], 0, 1)
    return tono(A / np.maximum(a, 1e-3)[..., None], expo), a, np.where(a > 0.5, np.round(I), 0).astype(int)


def forma(ctx, T, k=13):
    """el pincel sigue la forma: el eje largo de los pliegues, visto a una escala mayor"""
    q = blur(lum(T), 3 * ctx.U)
    gy, gx = np.gradient(q)
    x2, y2, xy = blur(gx * gx, k * ctx.U), blur(gy * gy, k * ctx.U), blur(gx * gy, k * ctx.U)
    return (0.5 * np.arctan2(2 * xy, x2 - y2) + np.pi / 2).astype(F32)


def focos(ctx, I, piel=(1,), finos=(), borde=5):
    """→ (dónde entra el pincel de punta, dónde el acabado carga menos)"""
    fo = cv2.dilate(np.isin(I, piel + finos).astype(np.uint8), np.ones((borde, borde), np.uint8)).astype(F32)
    pi = cv2.dilate(np.isin(I, piel).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(F32)
    pr = np.clip(blur(np.maximum(0.90 * pi, 0.45 * np.isin(I, piel + finos)), 2.5 * ctx.U), 0, 0.92)
    return fo, pr


def abismo(ctx, W, H):
    """lo que hay más allá de la repisa: el Silbersattel y la Meseta de Plata que Buhl cruzó, y el Himalaya debajo, justo antes del alba"""
    az = np.radians(38)
    V = S.Vista(W, H, km(0.15, 0.85, 8020), km(0.15 + 5 * np.sin(az), 0.85 + 5 * np.cos(az), 7565), 32.4)
    u, v = ctx.uv()
    C, lit, ro, _ = material(ctx, V, 66, 6, nieve=((50, 62, 116), (178, 140, 140)), roca=((20, 24, 48), (84, 62, 74)), verde=((20, 26, 46), (60, 52, 60)), umbral=(0.12, 0.75))
    hay = V.D > 0
    yb = np.where(hay.any(0), hay.argmax(0), H).astype(F32)
    vb = float(np.median(yb)) / H
    t = np.clip(v / vb, 0, 1)
    T = ramp([(0, (12, 16, 40)), (0.45, (28, 38, 82)), (0.74, (84, 78, 112)), (0.90, (182, 116, 96)), (1, (236, 164, 100))], t)
    T = T + ((ctx.fbm(2.5, 4, sx=0.5) - 0.5) * 16)[..., None] * c_(1, 1, .9)
    k = np.clip(1 - np.exp(-np.maximum(V.D - 1500, 0) / 26000), 0, 0.90)
    # el aire de los valles, tumbado en capas; cuanto más lejos, más tibio
    n = ctx.fbm(3.5, 4, sx=0.35, sy=2.2)
    ca = mix(c_(66, 72, 118), c_(172, 124, 118), (smooth(14000, 90000, V.D) * smooth(0.45, 1.0, u))[..., None])
    C = C + (ca - C) * (k * (0.75 + 0.5 * (n - 0.5)))[..., None]
    T = np.where(hay[..., None], C, T)
    # estrellas: pocas, desiguales, y menos cuanto más cerca del alba
    r = np.random.default_rng(1953)
    E = np.zeros((H, W), F32)
    for _ in range(150):
        x, y, m = r.uniform(0, W), r.uniform(0, vb * H * 0.80), r.random() ** 3
        cv2.circle(E, (int(x * 8), int(y * 8)), int((0.75 + 1.5 * m) * 8 * ctx.U), float(0.45 + 0.55 * m) * (1 - 0.8 * (y / (vb * H)) ** 2), -1, cv2.LINE_AA, 3)
    E = np.where(hay, 0, E)
    T = T + (c_(226, 226, 236) - T) * E[..., None]
    return T, hay, V, E


def noche(W, H):
    """3 de julio de 1953: de pie en una repisa, sin nada; y a su lado, un hueco con forma de hombre que el pincel no ha pintado"""
    ctx = Ctx(W, H, 1953)
    u, v = ctx.uv()
    T, hay, V, E = abismo(ctx, W, H)
    F, a, I = trae('buhl.exr', W, H, 1.30)
    _, an, _ = trae('nadie.exr', W, H)
    an = cv2.warpAffine(an, np.array([[0.95, 0, 0.05 * 0.55 * W], [0, 0.97, 0.03 * 1.4 * H]], np.float64), (W, H), flags=cv2.INTER_LINEAR)
    k = int(58 * ctx.U) | 1
    an = np.where(v > 0.50, cv2.morphologyEx(an, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))), an)      # sin rendijas entre el brazo y el cuerpo
    l = lum(F) / 255
    pe = (I > 0) & (I < 7)
    ro = (I == 7)
    # la noche: lo que no toca el alba se va al azul; lo que toca, al albaricoque
    fr = np.clip((F[..., 0] - F[..., 2]) / 90, 0, 1)                           # cuánto alba lleva cada punto
    G = F + (c_(20, 28, 74) - F) * (np.where(I == 1, 0.18, 0.42) * smooth(0.46, 0.04, l))[..., None]
    G = G + (c_(255, 192, 128) - G) * (0.12 * smooth(0.45, 0.9, l))[..., None]
    G = G + (G - blur(G, 14 * ctx.U)) * 0.40                                  # los pliegues, un punto más dibujados
    # la roca: azul donde duerme, granada y albaricoque donde la roza el alba; la luz se junta detrás de los dos y el resto se hunde
    w = smooth(0.12, 0.60, fr)[..., None]
    Q = lum(F)[..., None] * c_(0.52, 0.64, 1.08) + c_(4, 6, 16)
    Q = Q + (F * c_(1.12, 0.92, 0.78) - Q) * w
    charco = np.exp(-((u - 0.58) / 0.26) ** 2 - ((v - 0.34) / 0.48) ** 2)
    Q = Q * ((0.58 + 0.95 * charco) * (1 - 0.26 * smooth(0.66, 0.84, u)))[..., None]
    Q = np.where((u > 0.60)[..., None], cv2.medianBlur(np.clip(Q, 0, 255).astype(np.uint8), 7).astype(F32), Q)
    # detrás del hombre la roca se apaga, y alrededor del hueco se enciende: por eso se ve a quien no está
    nadie = np.clip(an, 0, 1) * (1 - pe) * smooth(0.95, 0.60, v)
    au = np.clip(blur(nadie, 24 * ctx.U) * 2.2, 0, 1) * (1 - nadie)
    os_ = np.clip(blur(pe.astype(F32), 16 * ctx.U) * 1.8, 0, 1) * (1 - au)
    Q = Q * (1 - 0.34 * os_)[..., None]
    luz = mix(c_(150, 158, 206), c_(246, 186, 132), smooth(0.50, 0.60, u)[..., None]) * (0.52 + 0.55 * np.clip(lum(Q) / 120, 0, 1.2))[..., None]
    Q = Q + (luz - Q) * (0.62 * au)[..., None]
    lq = lum(Q)[..., None]
    Q = Q * np.where(lq > 150, (150 + 0.45 * (lq - 150)) / np.maximum(lq, 1), 1)                      # nada en la roca brilla más que la cara
    F = np.where(ro[..., None], Q, G)
    F = np.where((I == 1)[..., None], F * 1.16 + 5, F)
    T = T + (F - T) * a[..., None]
    # el hueco: nadie. Lienzo sin pintar, que se deshace hacia abajo, y apenas un filo de luz donde el alba tocaría un hombro
    nb = ctx.fbm(7, 4, sx=0.7, sy=1.4)
    baja = smooth(0.93, 0.60, v + 0.34 * (nb - 0.5) + 0.30 * (ctx.fbm(38, 3, sx=0.6, sy=1.5) - 0.5))
    M = np.clip(an, 0, 1) * (1 - blur(pe.astype(F32), 0.7)) * baja
    # la imprimación, igual en todo el cuadro y sin vetas: así, al empezar a pintar, nadie sabe todavía dónde va a faltar pintura
    B = lienzo_noche(W, H)
    T = T + (B - T) * (0.94 * smooth(0.10, 0.75, M))[..., None]
    q = blur(np.clip(an, 0, 1) * (1 - pe), 1.2 * ctx.U)
    gy, gx = np.gradient(q)
    n = np.hypot(gx, gy) + 1e-6
    canto = np.clip(n / np.percentile(n[n > 1e-3], 90), 0, 1) * smooth(-0.1, 0.75, (-gx * 0.90 - gy * 0.42) / n)
    f = canto * smooth(0.34, 0.52, ctx.fbm(16, 3)) * smooth(0.60, 0.30, v) * (M > 0.05)
    T = T + (c_(214, 158, 118) - T) * (0.85 * f)[..., None]
    void = (M > 0.60) & (f < 0.20)
    reg = np.full((H, W), CIELO, np.uint8)
    reg[hay] = LEJANO
    reg[hay & (V.D < 6000)] = MONTANA
    reg[I == 7] = ROCA
    reg[pe] = CERCANO
    fo, pr = focos(ctx, I, (1,), (2, 3, 4))
    fo = np.maximum(fo, (E > 0.2).astype(F32))
    pr = np.maximum(pr, 0.80 * blur(M, 2 * ctx.U))
    pl = np.zeros((H, W), np.uint8)
    pl[hay] = 1
    for i, k in ((7, 2), (3, 3), (2, 4), (4, 5), (1, 6)):
        pl[I == i] = k
    pl[M > 0.60] = 7
    cam = {0: camino([(1, .02), (.7, .05), (1, .12)]), 1: camino([(1, .2), (.75, .25), (1, .4), (.8, .7), (1, .95)]),
           2: camino([(0, .1), (.3, .05), (.8, .1), (.8, .4), (.1, .3), (0, .6), (.8, .65), (.7, .9), (0, .9)], 0.04, 0.05),
           3: camino([(.38, .55), (.32, .85), (.42, .88)]), 4: camino([(.27, .2), (.36, .25), (.45, .35), (.36, .5)]),
           6: camino([(.34, .12), (.38, .2)]), 7: camino([(.58, .08), (.68, .3), (.66, .8)])}
    # la roca se pinta a lo largo de su foliación; la ropa, a lo largo de sus pliegues
    ru = np.where(ro, -0.52 + 0.5 * (ctx.fbm(6, 3) - 0.5), np.where(I > 0, forma(ctx, T, 9), np.where(hay, V.caida(), np.nan))).astype(F32)
    ru = np.where(ro & (v > 0.86 - 0.02 * u) & (u < 0.70), -0.06, ru).astype(F32)
    return ctx, T, reg, ru, pl, cam, dict(protege=pr, foco=fo, sin=void, base=B, firme=np.where(ro, 3.2, np.where(I > 0, 1.0, 2.4)).astype(F32), tiza=c_(176, 190, 226), k_tiza=0.50, k_hueco=0.55), I


def companero(W, H):
    """el alba llena el hueco: no es una cara ni un hombre, es luz con la forma de alguien"""
    ctx, T, reg, ru, pl, cam, ac, I = noche(W, H)
    u, v = ctx.uv()
    e = int(34 * ctx.U) | 1
    M = cv2.morphologyEx(ac['sin'].astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (e, e)))      # sin hilachas
    M = blur((blur(M.astype(F32), 5 * ctx.U) > .5).astype(F32), 1.5 * ctx.U)
    d = cv2.distanceTransform((M > .5).astype(np.uint8), cv2.DIST_L2, 5) / ctx.U
    n = ctx.fbm(9, 4, sx=1.5, sy=.6)
    L = c_(150, 92, 74) + (c_(255, 214, 156) - c_(150, 92, 74)) * np.clip(smooth(0, 60, d + 40 * (n - .5)) * (1.18 - 0.75 * v) + 0.25 * (n - .5), 0, 1)[..., None]
    T = T + (L - T) * (0.96 * smooth(.25, .75, M))[..., None]
    solo = cv2.dilate((M > .4).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    reg = np.where(solo, CERCANO, reg).astype(np.uint8)
    ru = np.where(solo, np.pi / 2 + 0.9 * (ctx.fbm(5, 3) - .5), ru).astype(F32)
    ac = {k: q for k, q in ac.items() if k not in ('sin', 'base', 'firme')}
    return ctx, T, reg, ru, np.zeros_like(pl), {-1: camino([(.62, 1), (.60, .6), (.62, .1)], .05)}, dict(ac, solo=solo), I


FRIA = dict(tiza=c_(176, 190, 226), k_tiza=0.50, k_hueco=0.55)


def contrasta(ctx, F, k=0.40, r=14):
    return F + (F - blur(F, r * ctx.U)) * k


def gaylay(W, H):
    """julio de 1934: los dos, en la tormenta. Alrededor no se pinta nada: es lo que se ve cuando no se ve"""
    ctx = Ctx(W, H, 1934)
    u, v = ctx.uv()
    B = lienzo_noche(W, H)
    F, a, I = trae('gaylay.exr', W, H, 1.12)
    lado = np.array([[1, 0, 0.105 * W], [0, 1, 0]], np.float64)                       # algo a la derecha: a su izquierda va la palabra
    F, a = (cv2.warpAffine(q, lado, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for q in (F, a))
    I = cv2.warpAffine(I.astype(np.uint8), lado, (W, H), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
    pe = (I > 0) & (I < 6)
    n_, e_, st, _ = cv2.connectedComponentsWithStats(pe.astype(np.uint8))              # fuera los restos sueltos
    I = np.where(pe & (e_ != 1 + np.argmax(st[1:, 4])), 6, I)
    pe = (I > 0) & (I < 6)
    G = contrasta(ctx, F, 0.45)
    l = lum(F) / 255
    G = G + (c_(22, 30, 70) - G) * (np.where(I == 1, 0.10, 0.40) * smooth(0.42, 0.06, l))[..., None]
    G = np.where((I == 1)[..., None], F * 1.12 + 6, G)
    G = G * (1 - 0.42 * smooth(0.62, 1.0, v))[..., None]
    # la nieve solo existe cerca de ellos: el asiento, la espalda y lo que se les va echando encima
    n = ctx.fbm(9, 4, sx=0.6, sy=1.8)
    d = cv2.distanceTransform((~pe).astype(np.uint8), cv2.DIST_L2, 5) / ctx.U
    ce = smooth(215, 10, d + 260 * (n - 0.5) + 330 * smooth(0.62, 0.12, v))
    N = c_(168, 182, 222) * (0.22 + 0.80 * np.clip(l * 1.4, 0, 1))[..., None]
    M = np.clip(ce, 0, 1) * (I == 6) * smooth(1.02, 0.84, v + 0.12 * (n - .5))
    T = B + (N - B) * (0.92 * M)[..., None]
    T = T + (G - T) * (np.clip(a, 0, 1) * blur(pe.astype(F32), 0.6))[..., None]
    # nieve posada en hombros, gorros y rodillas: lo que mira al cielo
    gy = np.gradient(blur(pe.astype(F32), 2.2 * ctx.U), axis=0)
    po = smooth(0.05, 0.13, gy) * smooth(0.44, 0.58, ctx.fbm(24, 3)) * pe * (I != 1) * smooth(.62, .5, v)
    T = T + (c_(226, 230, 240) - T) * (0.85 * po)[..., None]
    pinta = pe | (M > 0.10)
    reg = np.full((H, W), CIELO, np.uint8)
    reg[M > 0.1] = LEJANO
    reg[pe] = CERCANO
    fo, pr = focos(ctx, I, (1,), (2, 4))
    pl = np.zeros((H, W), np.uint8)
    for i, k in ((3, 1), (2, 2), (4, 3), (1, 4)):
        pl[I == i] = k
    cam = {0: camino([(.45, .5), (.2, .8), (.8, .8)]), 2: camino([(.45, .4), (.3, .5), (.6, .5)]), 4: camino([(.35, .3), (.45, .35)])}
    ru = np.where(pe, forma(ctx, T, 9), np.where(M > 0.1, -0.25 + 0.6 * (n - 0.5), np.nan)).astype(F32)
    return ctx, T, reg, ru, pl, cam, dict(FRIA, protege=pr, foco=fo, sin=~pinta, base=B), I


def campo(W, H):
    """1937: el campo IV desde arriba. Dieciséis luces"""
    ctx = Ctx(W, H, 1937)
    u, v = ctx.uv()
    F, a, I = trae('campo.exr', W, H, 1.0)
    l = lum(F)
    ti = I == 2
    N = l[..., None] * c_(0.62, 0.76, 1.22) + c_(2, 6, 20)
    ca = np.clip((F[..., 0] - F[..., 2] + 34) / 60, 0, 1)                    # donde el resplandor de las tiendas toca la nieve
    N = N + (F * c_(1.10, 0.90, 0.80) - N) * (0.85 * ca)[..., None]
    N = contrasta(ctx, N, 0.5, 20)
    G = contrasta(ctx, F, 0.35) * c_(1.04, 0.96, 0.86)
    T = np.where(ti[..., None], G, N)
    T = T * (1 - 0.30 * smooth(0.55, 1.0, np.hypot((u - .5) * 1.25, (v - .5) * 1.35) * 1.5))[..., None]
    reg = np.full((H, W), LEJANO, np.uint8)
    reg[ti] = CERCANO
    pl = np.where(I == 6, 0, np.where(ti, 1, 2)).astype(np.uint8)
    ru = np.where(ti, forma(ctx, T, 7), -0.12 + 0.8 * (ctx.fbm(5, 3) - 0.5)).astype(F32)
    ru = np.where((I == 6) & (np.abs(lum(T) - blur(lum(T), 12 * ctx.U)) > 5), np.nan, ru).astype(F32)
    fo = cv2.dilate((I == 3).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(F32)
    cam = {0: camino([(0, 0), (1, 0), (1, .5), (0, .5), (0, 1), (1, 1)], .06), 1: camino([(.15, .2), (.45, .2), (.7, .25), (.85, .7), (.55, .65), (.3, .7)], .04)}
    return ctx, T, reg, ru, pl, cam, dict(FRIA, foco=fo, protege=(0.7 * blur(ti.astype(F32), 2 * ctx.U)).astype(F32)), I


def cumbre(W, H):
    """3 de julio de 1953, al anochecer, desde la cumbre hacia el oeste: el piolet y su sombra"""
    ctx, V, T, hay, lit, t = monte('oeste', W, H, 1999, [(0, (30, 38, 84)), (0.40, (84, 76, 118)), (0.72, (186, 104, 92)), (0.93, (240, 160, 92)), (1, (252, 200, 128))],
                                   ((66, 74, 128), (222, 150, 124)), ((34, 32, 62), (140, 78, 68)), ((40, 44, 72), (124, 82, 78)), ((150, 104, 112), 30000, 0.86), roca_u=(1.1, 1.4), mota=0.2, nubes=22)
    u, v = ctx.uv()
    so = np.exp(-(((u - 0.86) / 0.30) ** 2 + ((v - 0.375) / 0.11) ** 2))
    T = T + (c_(255, 204, 130) - T) * (0.62 * so * np.where(hay, 0.42, 1))[..., None]
    F, a, I = trae('cumbre.exr', W, H, 1.0)
    l = lum(F)[..., None]
    N = np.where(l > 120, F * c_(1.05, .97, .88), F * c_(0.92, 0.94, 1.06))
    N = contrasta(ctx, N, 0.35, 18)
    pi = I == 5
    F = np.where(pi[..., None], contrasta(ctx, F, .5) * 1.12 + 6, N)
    T = T + (F - T) * a[..., None]
    reg = _regiones(hay, V)
    reg[I == 6], reg[pi] = LEJANO, CERCANO
    pl = hay.astype(np.uint8)
    pl[I == 6], pl[pi] = 2, 3
    ru = np.where(I == 6, -0.06, V.caida()).astype(F32)
    ru = np.where(pi, np.where(v > 0.33, np.pi / 2 + 0.06, 0.1), ru)
    ru = np.where((I == 6) & (np.abs(lum(T) - blur(lum(T), 14 * ctx.U)) > 7), np.nan, ru).astype(F32)
    fo, pr = focos(ctx, I, (), (5,))
    cam = {0: camino([(1, .3), (.6, .35), (0, .3), (0, .05), (1, .05)], .05), 1: camino([(1, .5), (0, .5), (0, .7), (1, .7)]), 2: camino([(1, .75), (0, .75), (0, 1), (1, 1)]), 3: camino([(.68, .75), (.69, .3), (.62, .3), (.77, .33)])}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(236, 206, 196), k_tiza=0.7, k_hueco=0.7, foco=fo, protege=pr), I


def _regiones(hay, V):
    reg = np.zeros(hay.shape, np.uint8)
    reg[hay] = MONTANA
    reg[hay & (V.D > 20000)] = LEJANO
    return reg


def manos(W, H):
    """las manos de la viuda y el piolet, sobre el lienzo desnudo"""
    ctx = Ctx(W, H, 46)
    u, v = ctx.uv()
    B = lienzo_noche(W, H)
    F, a, I = trae('manos.exr', W, H, 1.75)
    pe = I > 0
    G = contrasta(ctx, F, 0.50, 12)
    l = lum(F) / 255
    G = G + (c_(24, 28, 60) - G) * (np.where(I == 1, 0.22, 0.40) * smooth(0.36, 0.04, l))[..., None]
    G = np.where((I == 1)[..., None], G * c_(1.00, 1.04, 1.03) + 4, G)
    G = np.where((I == 5)[..., None], G * 1.10 + 3, np.where((I == 4)[..., None], F * c_(1.0, 1.02, 1.06) * 1.05, G))
    n = ctx.fbm(12, 3, sx=1.6, sy=.7)
    M = np.clip(a, 0, 1) * np.where(I == 2, smooth(1.0, 0.80, v + 0.10 * (n - .5) + 0.13 * smooth(.80, 1.0, u)), 1)
    T = B + (G - B) * M[..., None]
    reg = np.full((H, W), CIELO, np.uint8)
    reg[pe] = CERCANO
    fo, pr = focos(ctx, I, (1, 4), (5,))
    pl = np.where(I == 2, 1, np.where((I == 5) | (I == 4), 2, np.where(I == 1, 3, 0))).astype(np.uint8)
    ru = np.where(I == 5, -0.265, np.where(pe, forma(ctx, T, 8), np.nan)).astype(F32)
    cam = {1: camino([(.2, 1), (.3, .8), (.9, 1), (.65, .7)]), 2: camino([(0, .3), (1, .1)], .02), 3: camino([(.25, .5), (.33, .4), (.55, .4), (.6, .25)])}
    return ctx, T, reg, ru, pl, cam, dict(FRIA, protege=pr, foco=fo, sin=~pe | (M < 0.08), base=B), I


def glaciar(W, H):
    """el glaciar del Diamir devuelve una bota. Solo la bota"""
    ctx = Ctx(W, H, 4300)
    u, v = ctx.uv()
    B = lienzo_noche(W, H)
    F, a, I = trae('bota.exr', W, H, 0.92)
    pe = I > 0
    bo = (I == 3) | (I == 4)
    G = contrasta(ctx, F, 0.40, 14)
    l = lum(F)[..., None]
    G = np.where(bo[..., None], G * 1.12 + 4, l + (G - l) * 0.80)
    # hacia abajo el hielo se hunde en su propio azul; hacia los lados, en el lienzo
    G = np.where(bo[..., None], G, G + (c_(26, 48, 92) - G) * (0.62 * smooth(0.62, 1.04, v))[..., None])
    T = B + (G - B) * np.clip(a, 0, 1)[..., None]
    reg = np.full((H, W), CIELO, np.uint8)
    reg[pe] = LEJANO
    reg[bo] = CERCANO
    fo, pr = focos(ctx, I, (), (3, 4, 7), 3)
    pl = np.where(bo, 1, np.where(I == 7, 2, 0)).astype(np.uint8)
    ru = np.where(bo, forma(ctx, T, 8), np.where(pe, -0.22 + 0.5 * (ctx.fbm(6, 3) - .5), np.nan)).astype(F32)
    ru = np.where((I == 6) & (np.abs(lum(T) - blur(lum(T), 12 * ctx.U)) > 9), np.nan, ru).astype(F32)
    cam = {0: camino([(0, .7), (1, .3), (1, .5), (0, .85), (0, 1), (1, 1)], .05), 1: camino([(.52, .4), (.6, .6), (.75, .7)])}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(206, 222, 240), k_tiza=0.65, k_hueco=0.6, protege=pr, foco=fo, sin=~pe, base=B), I


def suben(W, H):
    """25 de enero de 2018: dos luces en la noche. Solo se pinta lo que alumbran"""
    ctx = Ctx(W, H, 2018)
    u, v = ctx.uv()
    B = lienzo_noche(W, H)
    F, a, I = trae('suben.exr', W, H, 1.45)
    pe = ((I > 0) & (I < 6)) | (I == 8)
    l = lum(F)
    G = contrasta(ctx, F, 0.45, 12)
    G = G + (c_(18, 26, 62) - G) * (0.34 * smooth(70, 8, l))[..., None]
    G = np.where((I == 1)[..., None], F * 1.2 + 8, G)
    N = l[..., None] * c_(0.42, 0.54, 0.92) + c_(4, 8, 24)                        # la nieve que solo ve la luna
    ca = smooth(-0.42, 0.02, (F[..., 0] - F[..., 2]) / (l + 12))[..., None] * smooth(40, 90, l)[..., None]
    N = N + (F * c_(1.16, 1.02, .82) * 1.1 - N) * ca
    luces = [tuple(q * (W, H)) for q in np.load(os.path.join(SAL, 'suben_luces.npy'))]            # la de arriba la tapa la cabeza: se ve lo que alumbra
    # lejos de las luces la nieve se va al lienzo
    d = np.min([np.hypot((u * W - x) / 1.25, v * H - y) for x, y in luces], 0) / ctx.U
    M = np.where(I == 6, np.clip(smooth(620, 150, d + 240 * (ctx.fbm(7, 4) - .5)) + 0.0, 0, 1), 1.0) * np.clip(a, 0, 1)
    T = B + (np.where(pe[..., None], G, N) - B) * M[..., None]
    # el haz de cada frente: aire con nieve menuda, a brochazos
    haz = np.zeros((H, W), F32)
    for (x, y), an, ab, la in ((luces[0], -0.80, .30, 430), (luces[1], -0.72, .27, 470)):
        r, th = np.hypot(u * W - x, v * H - y) / ctx.U, np.arctan2(v * H - y, u * W - x)
        haz = np.maximum(haz, np.exp(-(np.angle(np.exp(1j * (th - an))) / ab) ** 4) * smooth(la, 20, r) * smooth(0, 14, r))
    haz = haz * (0.55 + 0.9 * ctx.fbm(20, 3, sx=.7, sy=1.4)) * ~pe
    T = T + (c_(255, 214, 154) - T) * np.clip(0.40 * haz, 0, .8)[..., None]
    for x, y in luces:
        g = np.exp(-((u * W - x) ** 2 + (v * H - y) ** 2) / (15 * ctx.U) ** 2)
        T = T + (c_(255, 246, 222) - T) * np.clip(1.4 * g, 0, 1)[..., None]
    pinta = pe | (M > .06) | (haz > .05)
    reg = np.full((H, W), CIELO, np.uint8)
    reg[(I == 6) & (M > .06)] = LEJANO
    reg[pe] = CERCANO
    fo, pr = focos(ctx, I, (1, 8), (2, 3, 4, 5), 3)
    pl = np.where(pe, 2, np.where(haz > .05, 1, 0)).astype(np.uint8)
    pl[I == 8] = 3
    ru = np.where(pe, forma(ctx, T, 7), np.where(haz > .05, -0.76, -0.82 + 0.4 * (ctx.fbm(6, 3) - .5))).astype(F32)
    cam = {0: camino([(.45, .85), (.75, .1), (.6, .8), (.9, .2)], .06), 2: camino([(.35, .85), (.4, .6), (.6, .4), (.66, .1)], .05)}
    return ctx, T, reg, ru, pl, cam, dict(FRIA, protege=pr, foco=fo, sin=~pinta, base=B), (I, luces)


ESCENAS = dict(noche=noche, companero=companero, gaylay=gaylay, campo=campo, cumbre=cumbre, manos=manos, glaciar=glaciar, suben=suben)

if __name__ == '__main__':
    nom, W, H, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    ctx, T, reg, rumbo, pl, cam, ac, I = ESCENAS[nom](W, H)
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        cv2.imwrite(out, c.final()[..., ::-1])
        guarda(out.replace('.png', '_limpio.jpg'), c.limpio())
        c.guarda(out.replace('.png', '.npz'))
