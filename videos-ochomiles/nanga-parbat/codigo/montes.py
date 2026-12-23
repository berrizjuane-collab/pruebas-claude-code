"""montes.py — los paisajes de la pieza, todos sobre el relieve real y ninguno con un encuadre de la web.

    python3 montes.py rupal 1920 1080 ../salida/rupal.png [--objetivo]
"""
import sys

import cv2
import numpy as np

import flores as FL
import superficie as S
from base import F32, Ctx, blur, lum, mixc, ramp, smooth
from cuadro import Cuadro, camino, guarda, lienzo
from paisajes import CERCANO, LEJANO, MONTANA, ROCA, c_, material

CUMBRE = (74.5892, 35.2375)


def km(x, y, z):
    """km al este y al norte de la cumbre, y altura en metros (los mismos ejes que js/data.js de la web)"""
    return CUMBRE[0] + x / 90.92, CUMBRE[1] + y / 110.94, z


#              ojo                      mira                 campo  sol az, el   dónde queda el centro
VISTAS = dict(
    prado=(km(-2.2, 14.6, 4300), km(.45, 1.0, 5500), 46, 78, 20, (0.0, 0.105)),
    meseta=(km(1.6, 3.3, 7750), km(.35, 1.2, 7760), 52, 96, 21, (0.10, 0.02)),
    oeste=(km(-.02, .20, 8150), km(-5, -1.6, 7000), 60, 292, 5, (0.0, 0.02)),
    rupal=(km(-2.6, -10.8, 5000), km(0.15, 0, 6120), 45, 104, 9, (0.0, 0.0)))


def monte(nom, W, H, seed, cielo, nieve, roca, verde, aire, umbral=(0.10, 0.52), nubes=24, **mat):
    """→ ctx, V, T (cielo + montaña con aire), hay, lit, t. cielo: paradas del degradado; aire: (color, alcance m, máximo)"""
    ctx = Ctx(W, H, seed)
    o, m, f, az, el, dv = VISTAS[nom]
    V = S.Vista(W, H, o, m, f, desv=dv)
    u, v = ctx.uv()
    C, lit, ro, _ = material(ctx, V, az, el, nieve, roca, verde, umbral, **mat)
    hay = V.D > 0
    yb = np.where(hay.any(0), hay.argmax(0), H).astype(F32)
    vb = float(np.percentile(yb, 80)) / H + 0.04
    t = np.clip(v / vb, 0, 1)
    T = ramp(cielo, t)
    T = T + ((ctx.fbm(2.5, 4, sx=0.5) - 0.5) * nubes)[..., None] * c_(1, 1, .9)
    col, al, mx = aire
    k = np.clip(1 - np.exp(-np.maximum(V.D - 3000, 0) / al), 0, mx)
    C = C + (c_(*col) - C) * k[..., None]
    a = blur(hay.astype(F32), 0.6)
    T = T + (C - T) * np.where(hay, np.maximum(a, 0.5), 0)[..., None]
    return ctx, V, T, hay, lit, t


def _reg(V, hay, lejos=26000):
    reg = np.zeros(hay.shape, np.uint8)
    reg[hay] = MONTANA
    reg[hay & (V.D > lejos)] = LEJANO
    return reg


def rupal(W, H, roca_u=(1.10, 1.40)):
    """la pared más alta del mundo, con el primer sol: la montaña desnuda, entera"""
    ctx, V, T, hay, lit, t = monte('rupal', W, H, 4600, [(0, (26, 36, 76)), (0.45, (66, 76, 120)), (0.78, (170, 128, 130)), (1, (240, 178, 126))],
                                   ((90, 106, 164), (255, 224, 180)), ((44, 44, 76), (200, 124, 80)), ((38, 54, 62), (132, 116, 72)), ((150, 134, 160), 36000, 0.7),
                                   roca_u=roca_u, mota=0.20, alba=(4560, 4980))
    u, v = ctx.uv()
    # la noche que aún duerme abajo: un velo frío en lo hondo del valle, que deja la pared sola
    n = ctx.fbm(4, 4, sx=0.6, sy=1.6)
    ve = smooth(4500, 3500, V.z + 500 * (n - 0.5)) * (1 - 0.75 * lit) * smooth(3500, 9000, V.D) * hay
    T = mixc(T, (104, 112, 152), 0.50 * ve)
    # la cumbre recibe el sol antes que nadie
    T = T * (1 + 0.10 * lit * smooth(5600, 7600, V.z) * hay)[..., None]
    l = lum(T)[..., None]
    T = l + (T - l) * np.where(hay, 1.12, 1.0)[..., None]
    cam = {0: camino([(0, .05), (1, .05), (1, .22), (0, .25)]),
           1: camino([(.48, .13), (.42, .22), (.55, .3), (.40, .45), (.62, .5), (.45, .7), (.75, .75), (.85, .5), (.98, .7), (.3, .9), (.2, .5), (.02, .4), (.05, .9)], 0.05, 0.04)}
    foco = ((V.D < 11500) & (V.z > 7300) & hay).astype(F32)
    return ctx, T, _reg(V, hay), V.caida(), hay.astype(np.uint8), cam, dict(tiza=c_(246, 228, 208), k_tiza=0.9, foco=foco), V


def pelada(W, H):
    """la misma pared cuando la nieve no se sostiene: queda la roca, y nieve solo donde la pendiente la deja quedarse"""
    ctx, T0, *_ = rupal(W, H)
    ctx, T, reg, ru, pl, cam, ac, V = rupal(W, H, (0.52, 0.84))
    z = smooth(4700, 5400, V.z) * (V.D > 0)
    T = T0 + (T * c_(0.92, 0.90, 0.96) - T0) * z[..., None]                     # solo la pared; el valle y el cielo se quedan como estaban
    solo = cv2.morphologyEx((np.abs(T - T0).max(2) > 26).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
    return ctx, T, reg, ru, pl, cam, dict(ac, solo=solo), V


def lienzo_noche(W, H):
    """la imprimación de toda la pieza, igual en todo el cuadro: lo que asoma cada vez que la montaña se quita algo"""
    g = Ctx(W, H, 8126)
    return blur(lienzo(W, H), 14 * g.U) * (0.70 + 0.62 * g.fbm(14, 5, sx=1.6, sy=0.8))[..., None] * c_(0.80, 0.86, 1.14)


def cima(V):
    """dónde cae la cumbre en el cuadro"""
    x, y, _ = V.pixel(*km(-.023, .207, 8126))
    return x, y


def prado(W, H):
    """el prado de cuento, desde el aire: el primer cuadro y el más rico. Todo lo que hay aquí se irá quitando"""
    ctx, V, T, hay, lit, t = monte('prado', W, H, 3300, [(0, (34, 62, 128)), (0.42, (92, 124, 186)), (0.76, (206, 176, 188)), (1, (252, 214, 164))],
                                   ((116, 130, 184), (252, 230, 202)), ((72, 62, 92), (190, 126, 98)), ((44, 66, 60), (126, 138, 82)), ((176, 180, 214), 42000, 0.6), roca_u=(1.12, 1.42), mota=0.18)
    u, v = ctx.uv()
    # nubes largas y altas, encendidas por debajo: brochazos, no algodones
    n = ctx.fbm(3.2, 5, sx=0.42, sy=2.4) + 0.35 * (ctx.fbm(9, 3, sx=0.4, sy=2.6) - 0.5)
    nu = smooth(0.52, 0.74, n - 0.10 * np.exp(-((u - 0.5) / 0.16) ** 2)) * (1 - hay)
    T = T + (mixc(np.full_like(T, 1) * c_(255, 226, 194), (232, 160, 150), 0.6 * smooth(0.05, 0.30, v)) - T) * (0.62 * nu)[..., None]
    # la ladera de hierba, a manchas de flores: vistas desde aquí son color, no pétalos
    ve = hay & (V.z < 4350) & (V.D < 9500)
    ve = ve & (T[..., 1] > T[..., 0] * 0.92)
    f1, f2, f3 = (0.62 * ctx.fbm(q, 3, sx=.8, sy=2.2) + 0.38 * ctx.vnoise(6 * q, sx=.9, sy=1.8) for q in (15, 19, 24))
    for f, c, q in ((f1, (238, 178, 104), .62), (f2, (176, 78, 70), .64), (f3, (240, 230, 212), .63)):
        T = T + (c_(*c) * (0.55 + 0.5 * lit)[..., None] - T) * (0.62 * smooth(q, q + 0.10, f) * ve * smooth(.45, .62, v))[..., None]
    reg = _reg(V, hay)
    pl = hay.astype(np.uint8)
    pl[ve] = 2
    # el primer plano: la hierba desde la que se mira. Baja en el centro, para que se vea el glaciar, y sube a los lados
    su = lambda x: 0.782 - 0.070 * np.exp(-((np.asarray(x) + 0.02) / 0.23) ** 2) - 0.105 * np.exp(-((np.asarray(x) - 1.04) / 0.26) ** 2) + 0.010 * np.sin(15 * np.asarray(x))
    ce = v > su(u) + 0.02
    k = np.clip((v - su(u)) / 0.24, 0, 1)[..., None] ** 0.75
    he = (c_(92, 106, 74) + (c_(18, 30, 32) - c_(92, 106, 74)) * k) * (0.80 + 0.40 * ctx.fbm(80, 3, sx=2.2, sy=.35))[..., None]
    T = np.where(ce[..., None], he, T)
    reg[ce], pl[ce] = CERCANO, 3
    ru = V.caida()
    ru = np.where(ce, np.pi / 2 + 0.7 * (ctx.fbm(9, 3) - 0.5), ru)
    ru = np.where(nu > 0.3, -0.10, ru)
    fo = ((V.D < 17500) & (V.z > 7450) & hay & ~ce).astype(F32)
    A, a, I, fl = FL.prado(W, H, np.random.default_rng(33), su)
    T = T + (A - T) * a[..., None]
    reg[I != 0], pl[I != 0] = CERCANO, 3
    pl[I > 0] = 4
    fo = np.maximum(fo, cv2.dilate((I > 0).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(F32))
    ru = np.where(I != 0, np.nan, ru)
    # la luz de un cuento: un punto más de color en todo
    l = lum(T)[..., None]
    T = l + (T - l) * 1.10
    cam = {0: camino([(0, .05), (.5, .02), (1, .10), (.9, .3), (.1, .3)], 0.05), 1: camino([(.50, .16), (.35, .25), (.62, .28), (.2, .4), (.8, .4), (.5, .55), (.05, .5), (.95, .55)], .05),
           2: camino([(0, .6), (.4, .62), (1, .55), (1, .8), (0, .8)], .05), 3: camino([(0, .8), (1, .8), (1, 1), (0, 1)], .05), 4: camino([(0, .8), (1, .8), (1, 1), (0, 1)], .05)}
    return ctx, T, reg, ru.astype(F32), pl, cam, dict(tiza=c_(248, 232, 210), k_tiza=0.75, k_hueco=0.8, foco=fo), (I, V, fl)


def castillo(W, H):
    """lo que cuentan que hay en la cumbre. Se pinta sobre el prado"""
    ctx, T, reg, ru, pl, cam, ac, (I, V, _) = prado(W, H)
    x, y = cima(V)
    hay = V.D > 0
    fi = blur(np.where(hay.any(0), hay.argmax(0), H).astype(F32)[None], 3 * ctx.U)[0]
    C, a, Z = FL.castillo(W, H, lambda q: fi[int(np.clip(q, 0, W - 1))], x + 0.012 * W, 0.165 * H, np.random.default_rng(7))
    a = a * np.where(hay, 0.55 * smooth(0.016, 0.0, (np.arange(H)[:, None] - fi[None]) / H), 1.0)      # nace de detrás del filo; la nieve apenas lo deja ver
    u, v = ctx.uv()
    # el aire a su alrededor se enciende, a brochazos
    ha = np.exp(-(((u * W - x) / (0.15 * W)) ** 2 + ((v * H - y + 0.05 * H) / (0.13 * H)) ** 2)) * (0.45 + 1.1 * ctx.fbm(7, 4, sx=.5, sy=1.8))
    T = T + (c_(255, 222, 180) - T) * (0.30 * ha * (1 - a) * ~hay)[..., None]
    T = T + (C - T) * (0.95 * a)[..., None]
    reg, pl = reg.copy(), np.zeros_like(pl)
    reg[a > 0.5] = ROCA
    pl[a > 0.5] = 1
    ru = np.where(a > 0.3, np.pi / 2, ru)
    ac = dict(ac, foco=cv2.dilate((a > 0.2).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(F32), protege=(0.85 * blur(a, 2 * ctx.U)).astype(F32))
    solo = (a > 0.02) | ((0.30 * ha > 0.045) & ~hay)
    return ctx, T, reg, ru.astype(F32), pl, cam, dict(ac, solo=solo, firme=np.where(a > .3, 2.5, 1.0).astype(F32)), (np.where(a > 0.3, 1 + (Z * 250).astype(np.int32), 0), (x, y))


def meseta(W, H):
    """la Meseta de Plata: nieve y cielo, y casi nada más. Aquí el cuadro ya tiene pocos colores"""
    ctx, V, T, hay, lit, t = monte('meseta', W, H, 7500, [(0, (120, 134, 172)), (0.55, (176, 180, 200)), (1, (230, 214, 200))],
                                   ((170, 176, 204), (246, 236, 218)), ((92, 92, 122), (164, 140, 128)), ((120, 124, 150), (170, 160, 150)), ((214, 208, 210), 16000, 0.85), roca_u=(1.2, 1.5), mota=0.10, nubes=14)
    u, v = ctx.uv()
    ne = (hay & (V.D < 4200)).astype(F32)
    # el suelo de la meseta: olas de viento larguísimas y apenas marcadas, y la sombra de una nube que se va
    on = ctx.fbm(5, 4, sx=0.30, sy=3.4) - 0.5
    T = T + (on * 30 * ne * smooth(.50, .66, v))[..., None] * c_(1, .98, .92)
    so = smooth(0.50, 0.66, ctx.fbm(1.7, 3, sx=0.6, sy=2.2) + 0.25 * (v - 0.7)) * ne * smooth(.58, .72, v)
    T = T + (c_(176, 178, 206) - T) * (0.40 * so)[..., None]
    l = lum(T)[..., None]
    T = l + (T - l) * 0.86
    ru = V.caida()
    ru = np.where((ne > 0) & (v > 0.56), -0.04 + 0.10 * np.sin(5 * u), ru).astype(F32)
    cam = {0: camino([(0, .05), (1, .1), (1, .35), (0, .35)]), 1: camino([(.2, .5), (.4, .4), (1, .55), (0, .7), (1, .75), (0, .9), (1, 1)], .05)}
    return ctx, T, _reg(V, hay, 9000), ru, hay.astype(np.uint8), cam, dict(tiza=c_(248, 240, 226), k_tiza=0.7, k_hueco=0.7), V


ESCENAS = dict(rupal=rupal, pelada=pelada, prado=prado, castillo=castillo, meseta=meseta)

if __name__ == '__main__':
    nom, W, H, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    ctx, T, reg, rumbo, pl, cam, ac, V = ESCENAS[nom](W, H)
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        cv2.imwrite(out, c.final()[..., ::-1])
        guarda(out.replace('.png', '_limpio.jpg'), c.limpio())
        c.guarda(out.replace('.png', '.npz'))
