"""figuras.py — de los estudios modelados (personas/*.py) a imágenes objetivo con la paleta de la serie, y de ahí al cuadro.

    python3 figuras.py cuenco 1920 1080 ../salida/cuenco.png [--objetivo]
"""
import os
import sys

import cv2
import numpy as np

import superficie as S
from base import F32, Ctx, blur, lum, mix, mixc, ramp, smooth
from cuadro import Cuadro, camino, guarda
from paisajes import CERCANO, CIELO, LEJANO, MONTANA, NUBE, ROCA, c_, material
from personajes import AQUI
from revela import lee, tono

SAL = os.path.join(AQUI, '..', 'salida')


def trae(exr, W, H, expo=1.0):
    """→ color 0..255 sin premultiplicar, alfa, índice de objeto"""
    A, I, _ = lee(os.path.join(SAL, exr))
    A, I = cv2.resize(A.astype(F32), (W, H), interpolation=cv2.INTER_AREA), cv2.resize(I.astype(F32), (W, H), interpolation=cv2.INTER_NEAREST)
    a = np.clip(A[..., 3], 0, 1)
    return tono(A / np.maximum(a, 1e-3)[..., None], expo), a, np.where(a > 0.5, np.round(I), 0).astype(int)


def paleta(F, sombra=(34, 40, 78), luz=(255, 226, 180), ks=0.30, kl=0.12, donde=1.0):
    """las sombras hacia el azul, las luces hacia el ámbar: la misma mano en toda la pieza"""
    l = lum(F) / 255
    return F + ((c_(*sombra) - F) * (ks * smooth(0.42, 0.05, l))[..., None] + (c_(*luz) - F) * (kl * smooth(0.6, 0.95, l))[..., None]) * (donde if np.ndim(donde) == 0 else donde[..., None])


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


def cuenco(W, H, modo='vacio'):
    """la lámpara, la mano y el cuenco: lo único encendido en un lienzo a oscuras"""
    ctx = Ctx(W, H, 21)
    u, v = ctx.uv()
    F, a, I = trae(f'cuenco_{modo}.exr', W, H, 1.25)
    # el fondo: la imprimación, con un halo cálido detrás del montón
    T = ramp([(0, (20, 21, 32)), (0.6, (36, 32, 42)), (1, (30, 26, 34))], v)
    T = mixc(T, (112, 66, 48), 0.55 * np.exp(-(((u - 0.60) / 0.30) ** 2 + ((v - 0.50) / 0.42) ** 2)))
    T = T * (0.84 + 0.32 * ctx.fbm(3, 4))[..., None]
    F = paleta(F, (30, 32, 60), (255, 230, 180), 0.22, 0.10)
    F = np.where((I == 5)[..., None], F * c_(1.14, 1.06, 0.92), F)             # el arroz, recién hecho
    az = (smooth(0.60, 0.95, u) * (I == 6))[..., None]
    F = F + (F * c_(0.80, 0.62, 0.55) - F) * az                                # el reflejo frío, solo insinuado
    a = a * (1 - smooth(0.968, 0.985, u) * smooth(0.30, 0.26, v))
    # la mesa se funde con el fondo: no hay horizonte
    me = (I == 6).astype(F32)
    ho = smooth(0.42, 0.66, v)
    F = np.where((I == 6)[..., None], T + (F * 1.05 - T) * ho[..., None], F)
    T = T + (F - T) * a[..., None]
    reg = np.full((H, W), CERCANO, np.uint8)
    reg[(I == 0) | (I == 6)] = CIELO
    fo, pr = focos(ctx, I, (1,), (2, 4, 5))
    pl = np.zeros((H, W), np.uint8)
    for i, q in ((6, 0), (2, 1), (5, 2), (4, 4), (1, 3)):
        pl[I == i] = q
    cam = {0: camino([(.95, .1), (.1, .15), (.1, .5), (.9, .5), (.9, .95), (.1, .95)]), 1: camino([(.42, .68), (.72, .68), (.6, .95)]),
           2: camino([(.45, .70), (.72, .70), (.60, .62), (.60, .48)], 0.05, 0.02), 3: camino([(1, .2), (.75, .15)]), 4: camino([(.75, .05), (.68, .4), (.6, .5), (.85, .2)])}
    ru = np.where(np.isin(I, (0, 6)), np.nan, forma(ctx, T, 9)).astype(F32)
    return ctx, T, reg, ru, pl, cam, dict(protege=pr, foco=fo, tiza=c_(248, 226, 190), k_tiza=0.55), I



def arrozal(W, H):
    """lo que la montaña da: el agua baja, se detiene en cada bancal y alguien la siembra"""
    import montes as M
    F, a, I = trae('arrozal.exr', W, H, 1.45)
    M.VISTAS['bancales'] = ((83.905, 28.285, 1600), (83.8935, 28.53, 3350), 50, 235, 24)
    ctx, V, T, hay, lit, t = M.monte('bancales', W, H, 5, [(0, (62, 92, 146)), (.55, (142, 158, 186)), (1, (250, 212, 164))], ((116, 128, 182), (255, 234, 204)),
                                     ((58, 62, 100), (168, 124, 104)), ((52, 74, 84), (128, 140, 104)), ((190, 184, 200), 42000, .55), roca_u=(1.20, 1.50))
    u, v = ctx.uv()
    # lejos, los bancales se aclaran con la bruma del valle
    F = paleta(F, (30, 44, 74), (255, 228, 172), 0.32, 0.14)
    F = F * (1 + 0.55 * (I == 1) * smooth(0.60, 0.56, v))[..., None]            # la cara queda a la sombra: el agua le devuelve luz
    cab = np.exp(-(((u - 0.458) / 0.05) ** 2 + ((v - 0.49) / 0.09) ** 2) * 1.2)
    F = F + (F - blur(F, 5 * ctx.U)) * (1.1 * cab * (I == 1))[..., None]        # y los rasgos, un punto más dibujados
    pa = (I == 2) & (u > 0.41) & (u < 0.4935) & (v < 0.53) & (F[..., 1] > 0.58 * F[..., 0]) & ~((u > 0.4845) & (v < 0.4705))
    su = pa & (u > 0.476) & (v > 0.4965)                                         # el pico del pañuelo que atravesaba el cuello es cuello
    F = np.where(cv2.dilate(su.astype(np.uint8), np.ones((5, 5), np.uint8))[..., None] > 0, cv2.inpaint(np.clip(F, 0, 255).astype(np.uint8), cv2.dilate(su.astype(np.uint8), np.ones((5, 5), np.uint8)), 6, cv2.INPAINT_TELEA).astype(F32), F)
    I = np.where(su, 1, I)
    lp = np.clip(lum(F) / 178, 0, 1)
    F = np.where((pa & ~su)[..., None], c_(74, 78, 128) + (c_(222, 214, 198) - c_(74, 78, 128)) * smooth(0.18, 1.0, lp)[..., None], F)      # pañuelo de algodón blanco: sombra azul, luz tibia
    lejos = smooth(0.52, 0.33, v) * np.isin(I, (6, 7, 8))
    l = lum(F)
    fil = (l - blur(l, 12 * ctx.U)) * smooth(0.60, 0.45, v) * np.isin(I, (6, 8))           # el filo de cada bancal
    F = F * (1 + 1.6 * fil / 100)[..., None] * (1 + 0.16 * (ctx.fbm(9, 3, sx=2.0, sy=0.8) - 0.5) * (I == 6))[..., None]
    F = F + (c_(178, 178, 176) - F) * (0.42 * lejos)[..., None]
    ni = smooth(0.40, 0.70, ctx.fbm(4, 4, sx=0.5, sy=1.8))
    T0 = T + (c_(226, 210, 192) - T) * (0.42 * smooth(0.24, 0.42, v) * (0.4 + 0.6 * ni))[..., None]
    Q = T0 + (F - T0) * a[..., None]
    # el agua quieta devuelve la montaña: se refleja el propio cuadro alrededor del horizonte
    hz = 0.355
    fila = np.clip(((2 * hz - v) * H), 0, H - 1).astype(F32)
    col = np.clip(u * W + (ctx.fbm(60, 2, sx=0.3, sy=2.5) - 0.5) * 16 * ctx.U, 0, W - 1).astype(F32)
    ref = cv2.remap(blur(T0, 1.5 * ctx.U), col, fila, cv2.INTER_LINEAR)
    ag = (I == 7).astype(F32) * 0.62
    Q = Q + (ref * c_(0.86, 0.88, 0.92) - Q) * ag[..., None]
    # la hora dorada: todo lo que toca el sol se calienta
    l = lum(Q)[..., None] / 255
    Q = Q * (1 + (c_(1.16, 1.04, 0.80) - 1) * smooth(0.25, 0.75, l)) * 1.06
    reg = np.full((H, W), CIELO, np.uint8)
    reg[hay] = LEJANO
    reg[I == 6], reg[I == 8] = ROCA, ROCA
    reg[(I == 7) | ((I > 0) & (I < 6))] = CERCANO
    fo, pr = focos(ctx, I, (1,), (2, 3))
    pl = np.zeros((H, W), np.uint8)
    pl[hay] = 1
    for i, q in ((6, 2), (8, 2), (7, 3), (5, 4), (3, 5), (2, 5), (1, 6)):
        pl[I == i] = q
    cam = {0: camino([(0, .05), (1, .05), (1, .2), (0, .25)]), 1: camino([(0, .2), (.6, .2), (.6, .35), (0, .35)]), 2: camino([(1, .15), (.6, .3), (0, .35), (.4, .45), (1, .5)]),
           3: camino([(0, .4), (.5, .45), (1, .6), (.3, .7), (0, .95), (1, .95)]), 4: camino([(1, .6), (.3, .6), (.55, .75), (1, .95)])}
    fo_ = forma(ctx, Q, 9)
    ru = np.where(np.isin(I, (1, 2, 3)), fo_, np.where(I == 5, -np.pi / 2, np.where(I == 7, 0.0, np.where(hay & (I == 0), V.caida(), np.nan)))).astype(F32)
    return ctx, Q, reg, ru, pl, cam, dict(protege=pr, foco=fo, tiza=c_(250, 232, 196), k_tiza=0.5, k_hueco=0.32), I


def grietas(ctx, W, H, hz=0.60, dens=1.0, seed=3):
    """barro seco en perspectiva: celdas de Voronoi sobre el plano del suelo → (borde 0..1, tono por celda, distancia)"""
    from scipy.spatial import cKDTree
    u, v = ctx.uv()
    d = np.maximum(v - hz, 1e-3)
    z = 0.16 / d
    x = (u - 0.45) * W / H * z * 1.6
    r = np.random.default_rng(seed)
    P = np.c_[r.uniform(-14, 14, 26000), r.uniform(0, 26, 26000)]
    ru = lambda k: (ctx.fbm(k, 4) - 0.5)
    q = np.c_[(x + 0.10 * z * ru(26)).ravel(), (z + 0.10 * z * ru(27)).ravel()] * dens
    q[:, 1] = np.minimum(q[:, 1], 25)
    di, i = cKDTree(P).query(q, k=2)
    b = (di[:, 1] - di[:, 0]).reshape(H, W)
    return np.where(v > hz, b, 1), (r.random(26000)[i[:, 0]]).reshape(H, W), z


def shiva(W, H):
    """la tierra yerma y el dios que tuvo que pedir"""
    ctx = Ctx(W, H, 31)
    u, v = ctx.uv()
    F, a, I = trae('shiva.exr', W, H, 1.30)
    hz = 0.615 + 0.012 * (ctx.fbm(3, 3)[H // 2] - 0.5)[None]
    T = ramp([(0, (22, 26, 52)), (.35, (44, 46, 78)), (.58, (98, 84, 96)), (.62, (142, 108, 96)), (1, (60, 50, 60))], v)
    # la luz de ella: entra por la izquierda, fuera del cuadro
    T = mixc(T, (232, 168, 104), 0.50 * np.exp(-(((u + 0.04) / 0.42) ** 2 + ((v - 0.46) / 0.42) ** 2)))
    T = T * (0.88 + 0.24 * ctx.fbm(3, 4, sx=0.4))[..., None]
    b, cel, z = grietas(ctx, W, H, 0.612, 0.62)
    su = v > hz
    lej = smooth(9, 1.2, z)
    S_ = ramp([(0, (150, 116, 100)), (.35, (118, 92, 84)), (1, (66, 56, 64))], np.clip((v - 0.612) / 0.388, 0, 1))
    S_ = S_ * (0.86 + 0.30 * cel)[..., None]
    S_ = mixc(S_, (236, 176, 116), 0.42 * np.exp(-((u - 0.02) / 0.38) ** 2) * smooth(1.0, 0.62, v))
    an = 0.011 + 0.0022 * z + 0.016 * smooth(0.45, 0.75, ctx.fbm(3, 3))
    gr = smooth(1.0, 0.35, b / an)
    lu = smooth(3.2, 1.2, b / an) * (1 - gr)
    S_ = S_ + (c_(24, 22, 36) - S_) * (gr * (0.35 + 0.6 * lej))[..., None] + c_(38, 26, 14) * (lu * lej)[..., None]
    T = np.where(su[..., None], S_, T)
    F = paleta(F, (30, 34, 74), (255, 224, 178), 0.26, 0.10)
    a = np.where(I > 0, a, a * 0.6)
    T = T + (F - T) * a[..., None]
    reg = np.full((H, W), CIELO, np.uint8)
    reg[su] = CERCANO
    reg[I > 0] = CERCANO
    fo, pr = focos(ctx, I, (1,), (4,), 3)
    fo = np.maximum(fo, (gr > 0.5) * (z < 1.6) * (I == 0))
    pl = np.zeros((H, W), np.uint8)
    pl[su] = 1
    for i, q in ((3, 2), (1, 3), (2, 4), (4, 5), (5, 6)):
        pl[I == i] = q
    cam = {0: camino([(0, .4), (.4, .1), (1, .1), (1, .5), (.2, .55)]), 1: camino([(0, .65), (1, .65), (.8, .8), (0, .95)]), 2: camino([(.55, .1), (.62, .3), (.55, .7)]),
           3: camino([(.52, .3), (.56, .5), (.75, .6), (.78, .85), (.5, .95)]), 4: camino([(.75, .45), (.62, .95)]), 6: camino([(.44, .85), (.55, .85)])}
    fo_ = forma(ctx, T, 9)
    ru = np.where(I > 0, fo_, np.where(su, np.where(gr + lu > 0.3, fo_, 0.0), np.nan)).astype(F32)
    return ctx, T, reg, ru, pl, cam, dict(protege=pr, foco=fo, tiza=c_(246, 222, 188), k_tiza=0.45, k_hueco=0.45), I


def ventisca(ctx, M, dx, dy, n=110, seed=5):
    """nieve que el viento arranca del filo: la silueta M arrastrada en (dx, dy), deshecha por la turbulencia"""
    H, W = M.shape
    u, v = ctx.uv()
    X, Y = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))
    a, b = ctx.fbm(5, 4) - 0.5, ctx.fbm(6, 4) - 0.5
    filo = np.clip(M - np.roll(blur(M, 2 * ctx.U), int(9 * ctx.U), 0) * 1.0, 0, 1) + 0.35 * np.clip(M - blur(M, 6 * ctx.U), 0, 1)
    s = np.zeros((H, W), F32)
    for k in range(1, n + 1):
        q = k / n
        s += cv2.remap(filo.astype(F32), (X - dx * W * q - a * 90 * ctx.U * q), (Y - dy * H * q - b * 120 * ctx.U * q - 26 * ctx.U * q * np.sin(X / W * 9 + 5 * q)), cv2.INTER_LINEAR) * (1 - q) ** 1.3
    s = blur(s, 3.0 * ctx.U)
    return np.clip(s / max(np.percentile(s, 99.3), 1e-3), 0, 1) ** 0.8 * smooth(0.30, 0.68, ctx.fbm(7, 5, sx=0.45, sy=2.2))


def cumbre(W, H):
    """los últimos pasos: a la derecha, muy abajo, el mundo; al fondo el Dhaulagiri, la otra montaña que habían venido a buscar"""
    import montes as M
    F, a, I = trae('cordada.exr', W, H, 1.22)
    o = (83.8200, 28.5972, 8075)
    M.VISTAS['desde_arriba'] = (o, (o[0] - 0.0510, o[1] + 0.0022, o[2] + 545), 49.6, 238, 34)
    ctx, V, T, hay, lit, t = M.monte('desde_arriba', W, H, 13, [(0, (16, 30, 82)), (.45, (34, 66, 134)), (.80, (92, 132, 184)), (1, (190, 198, 204))], ((116, 132, 186), (250, 236, 218)),
                                     ((52, 58, 96), (140, 112, 106)), ((62, 72, 98), (150, 134, 116)), ((158, 174, 206), 34000, .70))
    u, v = ctx.uv()
    # el mar de bruma de los valles
    n = ctx.fbm(3.5, 5, sx=0.5, sy=2.0)
    b = smooth(0.40, 0.62, n + 0.9 * smooth(0.74, 0.98, v) - 0.22) * smooth(0.70, 0.80, v)
    T = mixc(T, (196, 200, 214), 0.72 * b)
    F = paleta(F, (40, 58, 124), (255, 236, 204), 0.26, 0.10)
    F = F * (1 + 0.42 * (I == 1) + 0.16 * np.isin(I, (2, 3, 4, 5)))[..., None]            # la nieve les devuelve luz
    ni = I == 6
    # la nieve en sombra es azul de verdad; donde rasa el sol, crema
    l = lum(F)[..., None] / 255
    F = np.where(ni[..., None], F * (0.90 + 0.12 * l) + c_(8, 4, -10) * smooth(0.6, 0.9, l), F)
    T = T + (F - T) * a[..., None]
    M_ = (I > 0).astype(F32)
    p = ventisca(ctx, ni.astype(F32), 0.20, -0.075)
    T = mixc(T, (236, 234, 236), 0.62 * p * (1 - 0.72 * np.isin(I, (1, 2, 3, 4, 5))))
    reg = np.full((H, W), CIELO, np.uint8)
    reg[hay] = MONTANA
    reg[hay & (V.D > 26000)] = LEJANO
    reg[b > 0.5] = NUBE
    reg[I > 0] = CERCANO
    reg[ni] = ROCA
    fo, pr = focos(ctx, I, (1,), (2, 3, 4, 5), 3)
    pl = np.zeros((H, W), np.uint8)
    pl[hay | (b > 0.5)] = 1
    for i, q in ((6, 2), (3, 3), (2, 4), (5, 5), (4, 6), (1, 7)):
        pl[I == i] = q
    cam = {0: camino([(1, .1), (.3, .1), (1, .4), (.4, .6)]), 1: camino([(1, .75), (.6, .8), (1, .95)]), 2: camino([(.65, 1), (.4, .75), (.15, .55), (0, .5), (.1, .7), (.3, .95), (0, 1)], 0.02, 0.04)}
    for q in range(3, 8):                                                   # primero el que va delante
        cam[q] = camino([(.2, .2), (.2, .7), (.5, .55), (.6, .95)], 0.02, 0.0)
    ru = np.where(I > 0, forma(ctx, T, 9), np.where(hay, V.caida(), np.nan)).astype(F32)
    return ctx, T, reg, ru, pl, cam, dict(protege=pr, foco=fo, tiza=c_(252, 240, 222), k_tiza=0.5, k_hueco=0.28), I


def alud(W, H):
    """la ladera se desprende"""
    import montes as M
    F, a, I = trae('alud.exr', W, H, 1.0)
    M.VISTAS['tras_el_alud'] = ((83.800, 28.640, 5600), (83.822, 28.594, 6750), 50, 262, 24)
    ctx, V, T, hay, lit, t = M.monte('tras_el_alud', W, H, 50, [(0, (18, 26, 62)), (.5, (44, 62, 108)), (1, (120, 132, 160))], ((78, 94, 146), (206, 200, 204)),
                                     ((34, 40, 72), (104, 92, 98)), ((40, 48, 76), (104, 98, 100)), ((92, 108, 150), 9000, .75))
    u, v = ctx.uv()
    # nieve: la misma escala azul-crema de los guantes, estirada para que se lean los bloques
    l = lum(F) / 255
    q = l[I > 0]
    k = np.clip((l - np.percentile(q, 1)) / (np.percentile(q, 99) - np.percentile(q, 1)), 0, 1)
    k = np.clip(k + 1.1 * (blur(k, 2 * ctx.U) - blur(k, 40 * ctx.U)), 0, 1)
    nube = I == 8
    k = k * np.where(nube, 1.0, 0.94) - 0.30 * smooth(0.55, 1.0, v) * nube - 0.10 * smooth(0.5, 0.0, u) * nube
    N = ramp([(0, (38, 50, 100)), (.28, (70, 90, 150)), (.52, (122, 138, 186)), (.74, (184, 184, 204)), (.90, (230, 214, 202)), (1, (255, 240, 216))], np.clip(k, 0, 1))
    T = T + (N - T) * a[..., None]
    # el polvo que va por delante: se come el pie del cuadro y lo que hay detrás de la nube
    p = blur(nube.astype(F32), 46 * ctx.U) * smooth(0.34, 0.66, ctx.fbm(5, 5))
    T = mixc(T, (196, 198, 214), 0.55 * p * ~nube)
    T = mixc(T, (62, 76, 124), 0.40 * smooth(0.72, 1.05, v + 0.25 * (ctx.fbm(3, 3) - 0.5)) * nube)
    reg = np.full((H, W), CIELO, np.uint8)
    reg[hay] = MONTANA
    reg[I == 6], reg[nube] = ROCA, NUBE
    pl = np.zeros((H, W), np.uint8)
    pl[hay], pl[I == 6], pl[nube] = 1, 2, 3
    cam = {2: camino([(1, .02), (.6, .2), (.4, .3), (1, .2), (.8, .6), (1, .95)], 0.03, 0.03), 3: camino([(.6, .4), (.35, .35), (.5, .6), (.15, .35), (.2, .7), (0, .5), (0, 1), (.5, 1)], 0.04, 0.05)}
    ru = np.where(I > 0, forma(ctx, T, 11), np.where(hay, V.caida(), np.nan)).astype(F32)
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(248, 236, 220), k_tiza=0.5, k_hueco=0.35), I


def grieta(W, H):
    """el hielo azul, los dos hombres y una sola luz que baja"""
    ctx = Ctx(W, H, 51)
    u, v = ctx.uv()
    F, a, I = trae('grieta.exr', W, H, 1.30)
    T = np.ones((H, W, 3), F32) * c_(196, 214, 232)                                        # la rendija: lo único que queda del día
    T = T * (0.94 + 0.12 * ctx.fbm(4, 4))[..., None]
    F = paleta(F, (10, 22, 62), (240, 238, 236), 0.30, 0.10)
    F = F * (1 + 0.30 * (I == 1))[..., None]
    T = T + (F - T) * a[..., None]
    T = T * (1 - 0.42 * smooth(0.55, 1.15, np.hypot((u - 0.49) * 1.25, (v - 0.55) * 1.0) * 1.35))[..., None]
    reg = np.full((H, W), NUBE, np.uint8)
    reg[I == 7], reg[I == 6] = ROCA, ROCA
    reg[(I > 0) & (I < 6)] = CERCANO
    fo, pr = focos(ctx, I, (1,), (2, 4), 5)
    pl = np.zeros((H, W), np.uint8)
    for i, q in ((7, 1), (6, 2), (3, 3), (2, 4), (4, 5), (1, 6)):
        pl[I == i] = q
    cam = {0: camino([(.5, 0), (.5, .4)]), 1: camino([(.5, 0), (.3, .2), (.6, .3), (.1, .1), (.9, .2), (0, .6), (1, .7), (.1, 1), (.9, 1)], 0.05, 0.05)}
    for q in (3, 4, 5, 6):
        cam[q] = camino([(.38, .35), (.36, .6), (.58, .4), (.6, .65), (.5, 1)], 0.03, 0)
    ru = np.where(I > 0, forma(ctx, T, 10), np.pi / 2).astype(F32)
    return ctx, T, reg, ru, pl, cam, dict(protege=pr, foco=fo, tiza=c_(206, 226, 246), k_tiza=0.45, k_hueco=0.35), I


def mujeres(W, H, quitan=False):
    """las camisetas que pagaron la expedición, y ellas. quitan: las dos que se llevó el viento"""
    ctx = Ctx(W, H, 78)
    u, v = ctx.uv()
    F, a, I = trae('mujeres.exr', W, H, 1.22)
    if quitan:
        a = np.where((I == 11) | (I == 13), 0, a)
        I = np.where((I == 11) | (I == 13), 0, I)
    # el cielo de altura, con un poco de sol bajo por la izquierda; abajo a la izquierda queda sitio para la palabra
    T = ramp([(0, (30, 56, 112)), (.5, (72, 104, 152)), (.86, (142, 156, 180)), (1, (176, 170, 178))], np.clip(v + 0.10 * (ctx.fbm(2.5, 4, sx=0.5) - 0.5), 0, 1))
    T = mixc(T, (232, 196, 160), 0.30 * np.exp(-(((u + 0.05) / 0.45) ** 2 + ((v - 0.95) / 0.5) ** 2)))
    n = ctx.fbm(3, 5, sx=0.55, sy=2.2)                                    # jirones de nube que marcan el viento
    T = mixc(T, (206, 206, 214), 0.42 * smooth(0.52, 0.74, n) * smooth(0.10, 0.5, v))
    F = paleta(F, (34, 46, 100), (255, 232, 194), 0.26, 0.12)
    F = F * (1 + 0.16 * (I == 1))[..., None]
    T = T + (F - T) * a[..., None]
    reg = np.full((H, W), CIELO, np.uint8)
    reg[I > 0] = CERCANO
    fo, pr = focos(ctx, I, (1,), (3, 4, 9, 10, 11, 12, 13, 14), 3)
    pl = np.zeros((H, W), np.uint8)
    for i, q in ((9, 1), (10, 2), (11, 2), (12, 2), (13, 2), (14, 2), (2, 3), (3, 4), (4, 5), (1, 6)):
        pl[I == i] = q
    cam = {0: camino([(0, .2), (1, .3), (0, .6), (.4, .95)]), 1: camino([(0, .1), (1, .1)], 0.01, 0), 2: camino([(0, .3), (1, .3)], 0.03, 0.02)}
    for q in (3, 4, 5, 6):
        cam[q] = camino([(.35, .5), (.38, 1), (.6, .6), (.6, 1), (.78, .5), (.8, 1), (.95, .55), (.95, 1)], 0.02, 0)
    ru = np.where(I > 0, forma(ctx, T, 9), np.nan).astype(F32)
    return ctx, T, reg, ru, pl, cam, dict(protege=pr, foco=fo, tiza=c_(248, 238, 222), k_tiza=0.45, k_hueco=0.32), I


ESCENAS = dict(mujeres=mujeres, grieta=grieta, alud=alud, cumbre=cumbre, shiva=shiva, arrozal=arrozal, cuenco=cuenco, lleno=lambda W, H: cuenco(W, H, 'lleno'))

if __name__ == '__main__':
    nom, W, H, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    ctx, T, reg, rumbo, pl, cam, ac, I = ESCENAS[nom](W, H)
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        cv2.imwrite(out, c.final()[..., ::-1])
        c.guarda(out.replace('.png', '.npz'))
