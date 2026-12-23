"""figuras.py — las escenas con personas: la figura modelada (personas/*.py) entra en un paisaje real y todo se pinta junto.

    python3 figuras.py noche 1920 1080 ../salida/noche.png [--objetivo]
"""
import os
import sys

import cv2
import numpy as np

import superficie as S
from base import F32, Ctx, blur, lum, mix, ramp, smooth
from cuadro import Cuadro, camino, guarda, lienzo
from montes import km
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
    B = blur(lienzo(W, H), 14 * ctx.U) * (0.70 + 0.62 * ctx.fbm(14, 5, sx=1.6, sy=0.8))[..., None] * c_(0.80, 0.86, 1.14)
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


ESCENAS = dict(noche=noche)

if __name__ == '__main__':
    nom, W, H, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    ctx, T, reg, rumbo, pl, cam, ac, I = ESCENAS[nom](W, H)
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        cv2.imwrite(out, c.final()[..., ::-1])
        guarda(out.replace('.png', '_limpio.jpg'), c.limpio())
        c.guarda(out.replace('.png', '.npz'))
