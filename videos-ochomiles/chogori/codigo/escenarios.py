"""escenarios.py — los demás cuadros del video. Cada función devuelve lo que pide el pintor: (ctx, objetivo, regiones, rumbo, orden, caminos, acabado).

    python3 escenarios.py NOMBRE W H SALIDA.png [--objetivo]
"""
import os
import sys

import cv2
import numpy as np

from cuadros import AQUI, SENAL, c_, cuerda, figura, rachas
from base import F32, Ctx, blur, lum, mix, mixc, ramp, ridged, ruido1d, smooth
from cuadro import Cuadro, camino, guarda

FIG = os.path.join(AQUI, '..', 'cache', 'figuras')
fig = lambda n: os.path.join(FIG, n + '.exr')
PAPEL = c_(224, 229, 235)


def _nada(W, H):
    return np.zeros((H, W), np.uint8), np.full((H, W), np.nan, F32), np.zeros((H, W), np.uint8)


def _sobre(T, F, a):
    return T * (1 - a[..., None]) + F * a[..., None]


def _detalle(ctx, F, k=1.0, s=4):
    """subraya el dibujo de una figura para que el pincel lo encuentre"""
    l = lum(F)
    return F * (1 + (k * (l - blur(l, s * ctx.U)) / 110))[..., None]


def _elipse(ctx, P, k, rx, ry):
    u, v = ctx.uv()
    return ((u - P[k][0]) * ctx.W / ctx.H / rx) ** 2 + ((v - P[k][1]) / ry) ** 2 < 1


# ------------------------------------------------------------------ 1856: el teodolito
DIENTE = (.885, .2475)                                     # dónde asoma el K2 en el cuadro


def teodolito(W, H, seed=1857):
    """Montgomerie a la izquierda; a la derecha, un mar de cordilleras. El K2, de verdad y a escala: un diente"""
    from horizonte import panorama
    ctx = Ctx(W, H, seed)
    U = ctx.U
    u, v = ctx.uv()
    p = panorama()
    D, Q, az, el = p['D'], p['Q'], p['az'], p['ele']
    ha, wa = D.shape
    # el diente, en la rejilla
    col = slice(int((40.3 - az[0]) / (az[1] - az[0]) * wa), int((41.9 - az[0]) / (az[1] - az[0]) * wa))
    top = np.argmax(D[:, col] > 0, 0)
    x0, y0 = col.start + int(np.argmin(top)), int(top.min())
    kx = 15.5 / (az[1] - az[0]) * wa / W                                        # 15,5 grados de horizonte en todo el ancho
    ky = kx * ha / (el[1] - el[0]) / (wa / (az[1] - az[0])) / 1.30                 # y las alturas, un tercio más: como se ven y no como se miden
    mx = x0 + (u * W - DIENTE[0] * W) * kx
    my = y0 + (v * H - DIENTE[1] * H) * ky
    f = lambda a, m=cv2.INTER_LINEAR: cv2.remap(a, mx.astype(F32), my.astype(F32), m, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    d = f(D, cv2.INTER_NEAREST)
    hay = blur(f((D > 0).astype(F32)), .7 * U)
    q = blur(f(Q), 1.2 * U)
    n = ctx.fbm(3, 5, sx=.6, sy=1.5)
    # cielo de primera hora: frío arriba, un filo claro donde empieza el mundo
    t = np.clip(v / .30, 0, 1)
    T = ramp([(0, (30, 42, 66)), (.45, (66, 86, 116)), (.80, (124, 146, 172)), (1, (176, 192, 208))], np.clip(t + .10 * (n - .5), 0, 1))
    ci = ctx.fbm(2.6, 5, sx=.30, sy=3.4)
    T = mixc(T, (186, 200, 214), .42 * smooth(.50, .80, ci) * smooth(0, .5, t))
    # las cordilleras: cuanto más lejos, más aire; el aire se posa en los valles
    k = 1 - np.exp(-np.maximum(d - 9000, 0) / 70000)
    luz = np.clip(.52 + .62 * q, .06, 1.15)
    osc, cla = c_(17, 24, 40), c_(96, 114, 142)
    C = osc + (cla - osc) * luz[..., None]
    nie = smooth(.50, .86, luz + .30 * (ctx.fbm(9, 4) - .5)) * smooth(60000, 130000, d)
    C = mixc(C, (206, 217, 230), .82 * nie)
    aire = ramp([(0, (58, 74, 102)), (.6, (110, 132, 160)), (1, (150, 170, 192))], np.clip(1 - (v - DIENTE[1]) / .5, 0, 1))
    C = mix(C, aire, (.86 * k * (1 - .42 * nie))[..., None])
    hay = np.maximum(hay, smooth(.33, .35, v) * (hay.max(0) > 0)[None])               # por debajo del alcance del relieve manda la bruma
    # cada cresta, con su bruma detrás
    ld = np.log(np.maximum(d, 1))
    cres = np.clip((blur(ld, 7 * U) - ld) * 1.4, 0, 1) * (d > 0)
    C = mixc(C, (13, 19, 33), .34 * cres * (1 - .6 * k))
    T = _sobre(T, C, hay)
    cor = d > 150000
    pic = np.exp(-((u - DIENTE[0]) / .040) ** 2 - ((v - .31) / .10) ** 2) * cor                                   # el K2: nieve y sombra, como el resto, pero solo
    T = mix(T, c_(214, 224, 235) * smooth(.30, .62, luz)[..., None] + c_(48, 64, 96) * (1 - smooth(.30, .62, luz))[..., None], (.72 * pic * hay)[..., None])
    # por debajo, el mar de nubes y la ladera del Haramukh en sombra
    b = smooth(.50, .715, v + .05 * (n - .5))
    T = mix(T, c_(40, 53, 79) + ((ctx.fbm(3.2, 5, sx=.5, sy=1.8) - .5) * 60)[..., None], (b * hay)[..., None])
    lom = .835 - .05 * np.exp(-((u[0] - .72) / .22) ** 2) + .05 * (ruido1d(u[0], 5, 3) - .5) + .016 * (ruido1d(u[0], 24, 5) - .5)
    s = smooth(-.004, .006, v - lom[None])
    ro = ctx.fbm(7, 5, sx=.55, sy=1.6, kind='ridged')
    S_ = ramp([(0, (10, 14, 25)), (.5, (26, 34, 50)), (1, (86, 100, 124))], np.clip(ro * 1.2 - .25 + .25 * np.exp(-(v - lom[None]) / .02), 0, 1))
    T = mix(T, S_, s[..., None])
    # ---- el hombre y el aparato
    F, a, idx, Z, P = figura(fig('montgomerie'), W, H, .98)
    F = _detalle(ctx, F, .9)
    l = lum(F)
    F = mix(F, l[..., None] * c_(.92, .99, 1.10), (.30 * idx[3] + .22 * idx[1] + .50 * idx[5])[..., None])
    vis = np.exp(-((u - .262) / .034) ** 4 - ((v - .205) / .050) ** 4)                 # el charol de la visera, que no deslumbre
    l = lum(F)
    F = F * mix(np.ones_like(l), np.where(l > 62, (62 + .22 * (l - 62)) / np.maximum(l, 1), 1), vis)[..., None]
    T = _sobre(T, F, a)
    T = T * (1 - .46 * smooth(.12, -.06, u) - .30 * smooth(.80, 1.04, v))[..., None]
    # ---- regiones y orden: el horizonte de un tirón, luego el hombre, luego el latón
    reg, rumbo, pl = _nada(W, H)
    reg[hay > .5], reg[(hay > .5) & cor], reg[s > .5], reg[a > .5] = 3, 4, 3, 5
    rumbo[hay < .5] = -.06
    pl[(hay > .5)] = 1
    pl[(hay > .5) & (d < 60000) & (d > 0)] = 2
    pl[s > .5] = 2
    pl[a > .5] = 3
    pl[idx[5] > .5] = 4
    pl[idx[1] > .5] = 5
    cam = {0: camino([(0, .2), (.6, .02), (1, .2)]), 1: camino([DIENTE, (.70, .32), (.55, .34), (1, .34)], .04, .03), 2: camino([(1, .5), (.5, .5), (1, .75), (.5, .95)]), 3: camino([P['cara'], (.12, .35), (.05, .8), (.3, .7), P['mano_i']], .04, .03),
           4: camino([P['ocular'], P['objetivo'], P['plato'], (.5, .95)], .03, .02), 5: camino([P['cara'], P['ojo_i'], P['mano_i']], .03, .02)}
    foco = ((_elipse(ctx, P, 'cara', .15, .17) & (a > .3)) | (idx[5] > .4) | (_elipse(ctx, P, 'mano_i', .15, .10) & (a > .3)) | (np.abs(u - DIENTE[0]) < .05) & (np.abs(v - .29) < .07) & (hay > .3)).astype(F32)
    prot = np.clip(.45 * blur(a, 5 * U) + .40 * blur(foco, 5 * U), 0, .9)
    return ctx, np.clip(T, 0, 255), reg, rumbo, pl, cam, dict(foco=foco, protege=prot, tiza=c_(208, 219, 232), k_tiza=.7)


# ------------------------------------------------------------------ la libreta
def libreta(W, H, seed=1858):
    """la hoja en blanco, y a la izquierda la piedra a oscuras. Lo que lleva escrito se escribe en el video (figura/libreta.py guarda cada trazo de lápiz)"""
    ctx = Ctx(W, H, seed)
    U = ctx.U
    u, v = ctx.uv()
    F, a, idx, Z, P = figura(fig('libreta'), W, H, 1.30)
    l = lum(F)
    hoja, lapiz, roca = idx[3], idx[5], idx[7]
    n = ctx.fbm(6, 5)
    # la hoja se lleva la luz; la piedra se queda con lo que sobra
    pap = ramp([(0, (12, 16, 28)), (.24, (38, 46, 64)), (.55, (126, 138, 156)), (.80, (196, 205, 216)), (1, (232, 236, 240))], np.clip((l - 18) / 172 + .05 * (n - .5), 0, 1))
    lz = np.clip(1.12 - .62 * np.hypot((u - .60) / .62, (v - .52) / .85), .30, 1.05)
    pap = pap * lz[..., None]
    ro = ctx.fbm(4, 6, sx=.7, sy=1.5, kind='ridged')
    R = ramp([(0, (9, 12, 22)), (.45, (22, 29, 45)), (.8, (46, 57, 80)), (1, (84, 98, 124))], np.clip(.10 + .62 * (ro - .35) + .30 * (n - .5) + .30 * np.exp(-((u - .36) / .16) ** 2 - ((v - .62) / .5) ** 2) + .15 * (l - blur(l, 50 * U)) / 40, 0, 1))
    T = R
    T = _sobre(T, pap, hoja)
    T = _sobre(T, F * c_(.62, .70, .92), lapiz)
    som = blur(np.maximum(hoja, lapiz), 16 * U)                                 # la sombra del canto
    T = T * (1 - .55 * som * (1 - np.maximum(hoja, lapiz)))[..., None]
    reg, rumbo, pl = _nada(W, H)
    reg[:] = 3
    reg[hoja > .5], reg[lapiz > .5] = 2, 5
    rumbo[hoja > .5] = -.16
    pl[hoja > .5] = 1
    pl[lapiz > .5] = 2
    cam = {0: camino([(.4, .5), (.1, .3), (0, .9), (.3, .9)]), 1: camino([(.6, .72), (.5, .6), (.8, .5), (.6, .2), (.9, .1)], .05, .04), 2: camino([(.8, .9), (1, .7)])}
    foco = (lapiz > .4).astype(F32)
    return ctx, np.clip(T, 0, 255), reg, rumbo, pl, cam, dict(foco=foco, protege=np.clip(.55 * hoja + .3 * blur(foco, 4 * U), 0, .9), tiza=c_(214, 221, 230), k_tiza=.6)


# ------------------------------------------------------------------ 1954: la repisa
def repisa(W, H, seed=1954):
    """de noche, a más de ocho mil metros. No hay nada que los tape: solo estrellas, que no calientan"""
    ctx = Ctx(W, H, seed)
    U = ctx.U
    u, v = ctx.uv()
    F, a, idx, Z, P = figura(fig('repisa'), W, H, 1.05)
    nieve, bot = idx[6], idx[5]
    figu = np.clip(idx[1] + idx[3] + idx[4], 0, 1)
    n, m = ctx.fbm(2.2, 5, sx=.7), ctx.fbm(6, 4)
    # el cielo: casi negro arriba, un azul de hielo pegado a la arista
    T = ramp([(0, (6, 9, 19)), (.45, (11, 17, 32)), (.8, (22, 33, 56)), (1, (42, 58, 88))], np.clip(v / .40 + .16 * (n - .5), 0, 1))
    via = np.exp(-(((v - .10) - .34 * (u - .72)) / (.075 + .05 * (n - .5))) ** 2)
    T = T + (via * (.30 + 1.2 * (m - .5)))[..., None] * c_(20, 27, 42)
    g = np.random.default_rng(54)
    est = np.zeros((H, W), F32)
    for _ in range(620):
        x, y = g.random() * W, g.random() ** 1.15 * .42 * H
        if g.random() > .25 + .75 * via[int(y), int(x)] + .2:
            continue
        r = (.7 + 1.5 * g.random() ** 5) * U
        cv2.circle(est, (int(x * 8), int(y * 8)), max(4, int(r * 8)), float(g.uniform(.35, 1)), -1, cv2.LINE_AA, 3)
    T = mixc(T, (214, 226, 242), .95 * np.clip(est, 0, 1))
    # la nieve a la luz de la luna
    l = lum(F)
    r2 = rachas(ctx, -.10, 200, 1.6, 5)
    nn = ramp([(0, (7, 11, 24)), (.30, (22, 33, 58)), (.55, (52, 72, 110)), (.78, (98, 124, 164)), (.93, (156, 180, 212)), (1, (204, 219, 238))],
              np.clip((l - 40) / 226 + .10 * (r2 - .5) + .12 * (m - .5), 0, 1))
    foco_l = np.clip(1.10 - .70 * np.hypot((u - .40) / .75, (v - .52) / .80), .22, 1.05)
    nn = nn * foco_l[..., None]
    # la caída, por delante del borde
    lv = P['labio0'][1] + (P['labio1'][1] - P['labio0'][1]) * (u - P['labio0'][0]) / (P['labio1'][0] - P['labio0'][0])
    cae = smooth(.004, .055, v - lv)
    nn = mixc(nn, (6, 9, 19), .84 * cae)
    F = _detalle(ctx, F, .9)
    F = mix(F, nn, nieve[..., None])
    lf = lum(F)[..., None]
    te = np.clip(idx[3] + idx[4], 0, 1)
    F = mix(F, lf * c_(.80, .94, 1.20) * 1.05, (.42 * te)[..., None])
    F = mix(F, lf * c_(1.02, .97, 1.0) + (F - lf) * .80, (.55 * idx[1])[..., None])
    F = F * (1 + .22 * idx[1])[..., None]                                       # las caras, un punto de luz más
    T = _sobre(T, F, a)
    ne = rachas(ctx, -.16, 260, 1.3, 8)                                          # polvo de nieve que corre por la arista
    ar = blur(nieve, 22 * U) * (1 - blur(nieve, 2 * U)) * 2
    T = mixc(T, (120, 144, 180), np.clip(ar * smooth(.48, .75, ne) * (1 - figu), 0, .5))
    T = T * (1 - .45 * smooth(.20, -.05, u) - .20 * smooth(.85, 1.05, u))[..., None]
    reg, rumbo, pl = _nada(W, H)
    reg[nieve > .5], reg[(figu > .5) | (bot > .5)] = 2, 5
    rumbo[a < .5] = -.12
    rumbo[(nieve > .5) & (v > lv + .01)] = np.pi / 2 - .12
    pl[nieve > .5] = 1
    pl[bot > .5] = 2
    pl[figu > .5] = 3
    pl[(idx[1] > .5) | (idx[4] > .5)] = 4
    cam = {0: camino([(1, .05), (.6, .1), (0, .1), (.2, .3), (1, .3)]), 1: camino([(1, .86), (.6, .85), (0, .85), (.2, .5), (.8, .5), (1, .6)]), 2: camino([P['botella0'], P['botella1']]),
           3: camino([P['bonatti_cara'], (.28, .3), P['mehdi_cara'], (.5, .3), P['manos'], (.2, .55), (.5, .6), (.3, .8)], .04, .03), 4: camino([P['bonatti_cara'], P['mehdi_cara'], P['manos']], .03, .02)}
    foco = (((_elipse(ctx, P, 'bonatti_cara', .10, .10) | _elipse(ctx, P, 'mehdi_cara', .10, .10) | _elipse(ctx, P, 'manos', .15, .09)) & (figu > .3)) | (bot > .5) | (est > .2)).astype(F32)
    prot = np.clip(.45 * blur(nieve, 5 * U) + .5 * blur(figu, 5 * U) + .4 * blur(foco, 4 * U), 0, .9)
    return ctx, np.clip(T, 0, 255), reg, rumbo, pl, cam, dict(foco=foco, protege=prot, tiza=c_(178, 196, 222), k_tiza=.6, k_hueco=.8), np.where(figu > .5, 1, np.where(bot > .5, 2, np.where(nieve > .5, 3, 0))).astype(np.uint8)


# ------------------------------------------------------------------ 2021: los diez
def _cielo_tibio(ctx, u, v, hz, sol, n):
    """la última luz de enero: por primera vez, algo tibio. Hacia el sol, brasa; lejos de él, la noche que ya sube"""
    t = np.clip(v / hz, 0, 1.15)
    T = ramp([(0, (22, 30, 56)), (.35, (52, 62, 98)), (.62, (112, 104, 130)), (.82, (190, 142, 126)), (.95, (232, 172, 120)), (1.10, (244, 196, 140))], np.clip(t + .10 * (n - .5), 0, 1.1))
    d = np.hypot((u - sol[0]) * 1.5, (v - sol[1]) * 1.9)
    T = T + np.exp(-(d / .30) ** 1.4)[..., None] * c_(70, 48, 16) - (.22 * smooth(.35, 1.15, d))[..., None] * (T - c_(26, 36, 66))
    return T


OJO_CIMA = (76.5133, 35.8815, 8640)


def _desde_la_cima(W, H, hacia, hfov, pies, seed, sol=(235, 3)):
    """lo que hay alrededor de la cima del K2 a esa hora: Copernicus DEM. → imagen, dónde hay tierra, rumbo de la caída, distancia"""
    import paisajes as PA
    from relieve import EPSG  # noqa: F401
    a = np.radians(hacia)
    d = 30000.0
    m = (OJO_CIMA[0] + d * np.sin(a) / 90100, OJO_CIMA[1] + d * np.cos(a) / 111000, OJO_CIMA[2] - pies)
    ctx, V, T, hay, lit, t = PA.monte((OJO_CIMA, m, hfov, *sol), W, H, seed, [(0, (0, 0, 0)), (1, (0, 0, 0))], ((64, 66, 104), (255, 206, 158)), ((26, 28, 48), (176, 112, 84)), ((30, 34, 56), (150, 104, 86)),
                                      ((132, 108, 126), 42000, .80), umbral=(.04, .42))
    return T, hay.astype(F32), V.caida(), V.D


def diez_lejos(W, H, seed=2021, llegan=True):
    """la arista, a diez metros de la cima: seis esperan de pie; cuatro llegan"""
    ctx = Ctx(W, H, seed)
    U = ctx.U
    u, v = ctx.uv()
    F, a, idx, Z, P = figura(fig('diez_lejos'), W, H, .95)
    nieve = idx[6]
    figu = np.clip(idx[1] + idx[3] + idx[5], 0, 1)
    n = ctx.fbm(2.0, 5, sx=.5, sy=1.4)
    T = _cielo_tibio(ctx, u, v, .42, (-.04, .36), n)
    ci = ctx.fbm(2.8, 5, sx=.28, sy=3.6)
    T = mixc(T, (238, 184, 142), .34 * smooth(.50, .80, ci) * smooth(.15, .7, v) * smooth(1.1, .1, u))
    # las otras montañas, todas por debajo: el relieve real hacia el noroeste
    B, hay, cai, D = _desde_la_cima(W, H, 283, 44, 3600, 71)
    T = _sobre(T, B, blur(hay, .8 * U))
    T = mixc(T, (190, 146, 140), .50 * hay * smooth(30000, 47000, D))
    l = lum(F)
    luz = np.clip((F[..., 0] - F[..., 2] * .72) / 90, 0, 1)                      # donde pega el sol
    r1 = rachas(ctx, -.30, 160, 1.4, 5)
    k = np.clip((l - 60) / 180 + .16 * (r1 - .5) + .14 * (ctx.fbm(8, 4) - .5), 0, 1)
    fr = ramp([(0, (18, 26, 52)), (.4, (52, 68, 112)), (.75, (112, 128, 170)), (1, (170, 178, 206))], k)
    ca = ramp([(0, (92, 70, 84)), (.4, (188, 132, 116)), (.75, (240, 190, 148)), (1, (255, 228, 192))], k)
    sol = smooth(.42, .02, v - (.62 - .24 * u)) * .9
    N_ = mix(fr, ca, np.clip(sol * smooth(.30, .75, luz + .25 * (r1 - .5)) + .10, 0, 1)[..., None])
    F = _detalle(ctx, F * 1.05, 1.0, 3)
    F = mix(F, N_, nieve[..., None])
    if not llegan:                                                              # la arista sin los cuatro que faltan: se rehace el filo de nieve por detrás de ellos
        q = (cv2.dilate(figu, np.ones((9, 9), np.uint8)) > .02) & (u < .47)
        x = np.arange(W)
        li = ~q.any(0) & (nieve.max(0) > .5)
        y = np.interp(x, x[li], np.argmax(nieve > .5, 0)[li])
        y = cv2.GaussianBlur(y[None].astype(F32), (0, 0), 9 * U)[0]
        b = smooth(-1.2, 1.2, np.arange(H)[:, None] - y[None]).astype(F32)
        w = nieve * ~q
        re = np.stack([blur(F[..., i] * w, 16 * U) for i in range(3)], -1) / (blur(w, 16 * U)[..., None] + 1e-3) * (1 + .12 * (r1 - .5))[..., None]
        F = np.where(q[..., None], re, F)
        nieve, a, figu = np.where(q, b, nieve), np.where(q, b, a), np.where(q, 0, figu)
    T = _sobre(T, F, a)
    T = mixc(T, (255, 214, 168), .55 * np.clip(blur(nieve, 7 * U) * (1 - blur(nieve, 1.2 * U)) * 2.2 * (1 - figu) * smooth(.45, .7, r1), 0, 1))                 # el polvo que el viento levanta, encendido
    T = T * (1 - .30 * smooth(.80, 1.04, v) - .22 * smooth(.88, 1.06, u))[..., None]
    reg, rumbo, pl = _nada(W, H)
    reg[(hay > .5) & (a < .5)] = 4
    reg[nieve > .5], reg[figu > .5] = 2, 5
    rumbo[a < .5] = -.05
    m = (hay > .5) & (a < .5)
    rumbo[m] = cai[m]
    pl[(hay > .5) & (a < .5)] = 1
    pl[nieve > .5] = 2
    pl[figu > .5] = 3
    cam = {0: camino([(0, .7), (.5, .4), (1, .2), (0, .2), (.8, .02)]), 1: camino([(0, .75), (1, .75)]), 2: camino([(.95, .6), (.5, .7), (0, 1), (.6, .9), (1, .9)], .06, .04), 3: camino([P[f'p{i}'] for i in (5, 4, 3, 2, 1, 0, 6, 7, 8, 9)], .02, .01)}
    foco = (figu > .3).astype(F32)
    return ctx, np.clip(T, 0, 255), reg, rumbo, pl, cam, dict(foco=foco, protege=np.clip(.5 * blur(nieve, 5 * U) + .5 * blur(figu, 5 * U) + .62 * smooth(.12, .34, v) * (a < .5), 0, .9), tiza=c_(246, 220, 190), k_tiza=.6), np.where(figu > .5, 1, np.where(nieve > .5, 3, 0)).astype(np.uint8)


def _hunde(F, idx, nieve, figu, P, baja, sube):
    """las figuras bajan y la nieve de delante sube: dos calcos del mismo render, recolocados"""
    H = F.shape[0]
    b, s = int(baja * H), int(sube * H)
    ab = lambda q: np.concatenate([np.repeat(q[:1], b, 0), q[:H - b]], 0)
    ar = lambda q: np.concatenate([q[s:], q[H - s:][::-1]], 0)
    F1, f1, id1 = ab(F), ab(figu), np.stack([ab(q) for q in idx])
    F2, n2 = ar(F), ar(nieve)
    y = np.where(n2.max(0) > .5, (n2 > .5).argmax(0), H)
    n2 = np.where(np.arange(H)[:, None] > y[None] + 2, 1, n2)
    f1 = f1 * (1 - n2)
    F = F2 * n2[..., None] + F1 * (1 - n2[..., None])
    id1 = id1 * (1 - n2)
    return F, np.clip(n2 + f1, 0, 1), n2, f1, id1, {k: (q[0], q[1] + baja) for k, q in P.items()}


def diez(W, H, seed=1658, con_gente=True):
    """desde la cima se les ve llegar: diez, hombro con hombro, y ninguno delante"""
    ctx = Ctx(W, H, seed)
    U = ctx.U
    u, v = ctx.uv()
    F, a, idx, Z, P = figura(fig('diez'), W, H, 1.12)
    F, a, idx = F[:, ::-1].copy(), a[:, ::-1].copy(), idx[:, :, ::-1].copy()     # mirando al sureste, el sol de la tarde queda a la derecha
    P = {k: (1 - q[0], q[1]) for k, q in P.items()}
    nieve = idx[6]
    figu = np.clip(idx[1] + idx[3] + idx[4] + idx[5], 0, 1)
    F, a, nieve, figu, idx, P = _hunde(F, idx, nieve, figu, P, .065, .075)
    n = ctx.fbm(2.0, 5, sx=.5, sy=1.4)
    T = _cielo_tibio(ctx, u, v, .42, (1.05, .34), n)
    ci = ctx.fbm(2.4, 5, sx=.28, sy=3.4)
    T = mixc(T, (240, 186, 142), .36 * smooth(.48, .80, ci) * smooth(.05, .6, v) * smooth(-.2, .9, u))
    B, hay, cai, D = _desde_la_cima(W, H, 150, 46, 3000, 72)                      # hacia el sureste: el Broad Peak y los Gasherbrum, a sus pies
    T = _sobre(T, B, blur(hay, .8 * U))
    T = mixc(T, (190, 146, 140), .45 * hay * smooth(24000, 45000, D))
    l = lum(F)
    r1 = rachas(ctx, -.10, 200, 1.6, 5)
    k = np.clip((l - 70) / 175 + .16 * (r1 - .5) + .16 * (ctx.fbm(7, 4) - .5), 0, 1)
    luz = np.clip((F[..., 0] - F[..., 2] * .78) / 80, 0, 1)
    N_ = mix(ramp([(0, (24, 32, 60)), (.5, (70, 84, 126)), (1, (150, 160, 194))], k), ramp([(0, (120, 86, 92)), (.45, (206, 150, 126)), (.8, (246, 202, 160)), (1, (255, 234, 204))], k), np.clip(smooth(.25, .8, luz + .3 * (r1 - .5)), 0, 1)[..., None])
    F = _detalle(ctx, F, .9)
    F = mix(F, N_, nieve[..., None])
    F = F * (1 + .30 * idx[1])[..., None]
    # el sol entra por la izquierda: un filo de luz en cada uno
    al = blur(figu, 1.2 * U)
    filo = np.clip(-cv2.Sobel(blur(figu, 2.2 * U), cv2.CV_32F, 1, 0) * 1.6, 0, 1) * (figu > .95)
    F = mixc(F, (255, 208, 150), .40 * filo * al)
    if not con_gente:                                                           # el sitio vacío, antes de que lleguen
        a = nieve.copy()
        figu = figu * 0
        idx = idx * 0
    T = _sobre(T, F, a)
    T = mixc(T, (255, 218, 172), .40 * np.clip(smooth(.55, .80, r1) * np.exp(-((v - .80) / .10) ** 2) * (1 - .8 * figu), 0, 1))
    T = T * (1 - .28 * smooth(.84, 1.04, v) - .16 * smooth(.1, -.06, u))[..., None]
    reg, rumbo, pl = _nada(W, H)
    reg[(hay > .5) & (a < .5)] = 4
    reg[nieve > .5], reg[figu > .5] = 2, 5
    rumbo[a < .5] = -.05
    m = (hay > .5) & (a < .5)
    rumbo[m] = cai[m]
    pl[(hay > .5) & (a < .5)] = 1
    pl[figu > .5] = 2
    pl[idx[1] > .5] = 3
    pl[nieve > .5] = 4
    cam = {0: camino([(0, .6), (.5, .4), (1, .2), (0, .2), (.8, .02)]), 1: camino([(0, .7), (1, .7)]), 2: camino([q for i in range(10) for q in (P[f'cara{i}'], (P[f'cara{i}'][0], .68), (P[f'cara{i}'][0], .82))], .02, .02), 3: camino([P[f'cara{i}'] for i in range(10)], .02, .01), 4: camino([(0, .88), (.5, .86), (1, .88), (.5, .97), (0, 1)])}
    foco = np.zeros((H, W), bool)
    for i in range(10):
        foco |= _elipse(ctx, P, f'cara{i}', .075, .085)
    foco = (foco & (figu > .3)).astype(F32)
    return ctx, np.clip(T, 0, 255), reg, rumbo, pl, cam, dict(foco=foco, protege=np.clip(.5 * blur(nieve, 5 * U) + .5 * blur(figu, 5 * U) + .62 * smooth(.12, .34, v) * (a < .5), 0, .9), tiza=c_(248, 222, 190), k_tiza=.6), np.where(figu > .5, 1, np.where(nieve > .5, 3, 0)).astype(np.uint8)


# ------------------------------------------------------------------ el porteador
def porteador(W, H, seed=1902):
    """muy de cerca; la carga le asoma por detrás de la cabeza. Mira hacia arriba, y arriba no hay nadie"""
    ctx = Ctx(W, H, seed)
    U = ctx.U
    u, v = ctx.uv()
    F, a, idx, Z, P = figura(fig('porteador'), W, H, 1.02)
    piel, na, tela, carga = idx[1], idx[2], idx[3], idx[7]
    n = ctx.fbm(1.8, 5, sx=.7)
    # detrás, la pared de un valle en sombra, sin detalle: a él le importa el siguiente paso
    T = ramp([(0, (10, 14, 26)), (.35, (22, 31, 50)), (.65, (48, 63, 90)), (1, (112, 132, 160))], np.clip(.42 + .55 * (n - .5) - .30 * v + .34 * np.exp(-((u - .30) / .26) ** 2 - ((v - .10) / .42) ** 2), 0, 1))
    y = .30 + .62 * (u - .02) + .07 * (ruido1d(u[0], 6, 8)[None] - .5)                                            # una ladera que baja hacia él
    la = smooth(-.01, .05, v - y) * smooth(.62, .50, u)
    ro = ctx.fbm(3, 6, sx=.8, sy=1.4, kind='ridged')
    T = mix(T, ramp([(0, (9, 13, 24)), (.6, (27, 37, 57)), (1, (66, 82, 108))], np.clip(ro - .12 - .45 * (v - y), 0, 1)), (.88 * la)[..., None])
    F = _detalle(ctx, F, 1.0)
    l = lum(F)[..., None]
    F = mix(F, l * c_(.90, .98, 1.14), (.46 * np.clip(tela + carga, 0, 1))[..., None])
    F = mix(F, l * c_(1.10, .98, .90) + (F - l) * .86, (.50 * piel)[..., None])
    F = F * (1 - .42 * carga)[..., None]
    F = mix(F, SENAL * np.clip(lum(F) / 118, .25, 1.45)[..., None] ** .8, (.80 * na)[..., None])
    F = F * (1 + .10 * piel)[..., None]
    T = _sobre(T, F, a)
    T = T * (1 - .46 * smooth(.62, 1.06, v) * (1 - .6 * piel) * (1 - na) - .22 * smooth(.90, 1.05, u))[..., None]
    reg, rumbo, pl = _nada(W, H)
    reg[la > .5], reg[a > .5] = 3, 5
    rumbo[(a < .5) & (la < .5)] = -.20
    pl[carga > .5] = 1
    pl[tela > .5] = 2
    pl[piel > .5] = 3
    pl[cv2.dilate((na > .4).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = 4
    cam = {0: camino([(.3, .1), (0, .3), (.2, .7), (.45, .3)]), 1: camino([(.6, .05), (.95, .2), (.9, .45)]), 2: camino([(.7, .1), (.65, .5), (.9, .6), (.5, .85), (.75, .95)]), 3: camino([P['ojo_d'], P['ojo_i'], P['boca'], (.68, .5), P['mano_d'], P['mano_i']], .03, .02),
           4: camino([(1, .32), (.8, .36), (.86, .45), P['mano_i'], (.62, .98), P['mano_d'], (.69, .95)], .02, .01)}
    foco = ((_elipse(ctx, P, 'cara', .24, .24) | _elipse(ctx, P, 'mano_d', .16, .13) | _elipse(ctx, P, 'mano_i', .16, .13)) & (a > .3)) | (na > .3)
    return ctx, np.clip(T, 0, 255), reg, rumbo, pl, cam, dict(foco=foco.astype(F32), protege=np.clip(.5 * blur(piel, 5 * U) + .35 * blur(a, 5 * U), 0, .9), tiza=c_(206, 214, 226), k_tiza=.65), np.where(a > .5, idx.argmax(0), 0).astype(np.uint8)


# ------------------------------------------------------------------ los cinco
LADERA = 41.0


def cinco(W, H, seed=1954, con_gente=True, cual='cinco'):
    """la ladera entera y, en ella, cinco hombres del tamaño de una uña"""
    ctx = Ctx(W, H, seed)
    U = ctx.U
    u, v = ctx.uv()
    F, a, idx, Z, P = figura(fig('cinco'), W, H, .80)                          # la ladera pasa por sus cinturas
    if cual != 'cinco':
        F, a, idx, _, _ = figura(fig(cual), W, H, .80)
    a = np.clip(idx[1:6].sum(0), 0, 1)
    an = np.arctan2(P['cintura4'][1] * H - P['cintura0'][1] * H, P['cintura4'][0] * W - P['cintura0'][0] * W)
    # distancia (px) a la línea de la ladera: positiva, dentro del hielo
    d = (v * H - P['cintura2'][1] * H) * np.cos(an) - (u * W - P['cintura2'][0] * W) * np.sin(an)
    s = (u * W) * np.cos(an) + (v * H) * np.sin(an)
    q = d / H - .030 + .018 * (ctx.fbm(3, 4) - .5)
    r1, r2, r3 = rachas(ctx, an, 420, 2.4, 3), rachas(ctx, an + .05, 170, 1.2, 5), rachas(ctx, .30, 640, 7, 7)
    m = ctx.fbm(1.7, 5, sx=.6)
    T = ramp([(0, (16, 21, 35)), (.35, (38, 49, 70)), (.65, (78, 94, 122)), (1, (142, 158, 182))], np.clip(.56 + .66 * (m - .5) + .26 * (r3 - .5) + .30 * np.exp(-((u - .72) / .34) ** 2 - ((v - .18) / .40) ** 2) - .20 * smooth(.4, 0, u), 0, 1))
    hi = smooth(-.006, .010, q)
    ro = ctx.fbm(5, 5, sx=.9, sy=.9, kind='ridged')
    k = np.clip(.70 - 1.10 * smooth(.02, .52, q) + .30 * (r1 - .5) + .26 * (r2 - .5) + .30 * (ctx.fbm(3.5, 5) - .5), 0, 1)
    I_ = ramp([(0, (14, 20, 38)), (.30, (40, 56, 88)), (.60, (96, 120, 158)), (.85, (164, 186, 214)), (1, (220, 231, 243))], k)
    pe = smooth(.70, .86, ro + .22 * smooth(.10, .45, q)) * smooth(.05, .16, q)                                      # peñas que rompen el hielo
    I_ = mix(I_, ramp([(0, (10, 14, 26)), (1, (58, 68, 90))], np.clip(r2 * .8 + .1, 0, 1)), (.85 * pe)[..., None])
    T = mix(T, I_, hi[..., None])
    polvo = np.exp(-(np.maximum(-q, 0) / .040) ** 1.2) * (1 - hi) * smooth(.40, .75, r1 + .10)                      # la nieve que levantan
    T = mixc(T, (170, 187, 210), .62 * polvo)
    fondo = T.copy()
    F = _detalle(ctx, F, 1.2, 2)
    F = mix(F, lum(F)[..., None] * c_(.86, .97, 1.16), .4)
    F = F * .72
    if con_gente:
        T = _sobre(T, F, a)
    T = T * (1 - .34 * smooth(.14, -.05, u) - .40 * smooth(.72, 1.05, v) * smooth(.8, .2, u))[..., None]
    reg, rumbo, pl = _nada(W, H)
    reg[hi > .5], reg[(pe > .5) & (hi > .5)] = 2, 3
    rumbo[:] = .30
    rumbo[hi > .5] = an
    if con_gente:
        reg[a > .5] = 5
        rumbo[a > .5] = np.nan
    pl[hi > .5] = 1
    if con_gente:
        pl[a > .5] = 2
    cam = {0: camino([(1, .1), (.6, .1), (1, .5), (.3, 0)]), 1: camino([(.1, 0), (.5, .45), (1, .95), (.4, .7), (0, .5), (.3, 1), (.8, 1)]), 2: camino([P[f'cintura{i}'] for i in range(5)], .01, .01)}
    foco = (a > .3).astype(F32) if con_gente else np.zeros((H, W), F32)
    return ctx, np.clip(T, 0, 255), reg, rumbo, pl, cam, dict(foco=foco, protege=np.clip(.45 * hi + .4 * blur(foco, 4 * U), 0, .9), tiza=c_(206, 218, 232), k_tiza=.7), np.where(a > .35, idx[1:6].argmax(0) + 1, 0).astype(np.uint8)


# ------------------------------------------------------------------ 2008: el serac
def cuerda_fija(W, H):
    """por dónde sube la cuerda: del borde de abajo al pie del muro, por el centro del cuello (px)"""
    P = np.load(fig('serac').replace('.exr', '.npz'))
    q = np.array([(P[f'c{i}'][0] * W, (1 - P[f'c{i}'][1]) * H) for i in range(40)])
    q = q[(q[:, 1] < 1.10 * H)]
    return q


def bloque(W, H):
    """el trozo que se va a caer: donde el muro roto está más hondo que el entero"""
    Z0, Z1 = figura(fig('serac'), W, H, 1.0)[3], figura(fig('serac_roto'), W, H, 1.0)[3]
    m = blur((Z1 - Z0 > .35).astype(F32), 3 * W / 1920) > .5
    n, l, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    return l == 1 + int(np.argmax(st[1:, 4]))


def serac(W, H, seed=2008, roto=False):
    """un muro de hielo que lo ocupa todo; debajo, de pie, la línea. De noche"""
    ctx = Ctx(W, H, seed)
    U = ctx.U
    u, v = ctx.uv()
    F, a, idx, Z, P = figura(fig('serac_roto' if roto else 'serac'), W, H, 1.0)
    muro, ni, ro = idx[2], idx[6], idx[7]
    l = lum(F)
    m, n = ctx.fbm(3, 5), ctx.fbm(12, 4)
    F = mix(F, np.stack([blur(F[..., i], 1.8 * U) for i in range(3)], -1), np.clip(ro + ni, 0, 1)[..., None])
    l = lum(F)
    F = F * (1 + 1.0 * (l - blur(l, 5 * U)) / 110 + .35 * (l - blur(l, 30 * U)) / 110)[..., None]
    F = F * (1 + .16 * (n - .5) + .22 * (m - .5))[..., None]
    l = np.clip(lum(F), 0, 255)
    k = l / 255
    # de día a noche: se hunden los medios, se quedan las aristas
    g = (.15 + .95 * smooth(.14, .88, k)) / np.maximum(k, .05) * k ** .55 * .96
    T = F * np.clip(g, 0, 1.35)[..., None]
    T = mix(T, T * c_(.86, .97, 1.10), (.6 * muro)[..., None])
    fr = np.clip(ni + ro, 0, 1)
    T = mix(T, lum(T)[..., None] * c_(.72, .93, 1.32), (.8 * fr)[..., None])
    T = T * (1 - .36 * fr * smooth(.45, .75, k))[..., None]                         # la nieve de abajo no compite con el muro
    T = T * (1 - .10 * ni - .22 * ro * smooth(.5, .2, k))[..., None] + c_(5, 8, 18)
    lz = np.clip(1.06 - .50 * np.hypot((u - .46) / .60, (v - .44) / .62), .30, 1.05)                # la noche entra por los lados y por abajo
    T = T * lz[..., None] * (1 - .34 * smooth(.70, 1.02, v))[..., None]
    if roto:
        h = blur(bloque(W, H).astype(F32), 1.2 * U)
        T = mix(T, T * c_(.62, .68, .80), h[..., None])                              # la cicatriz: hielo que no había visto la luz
    reg, rumbo, pl = _nada(W, H)
    reg[:], reg[ro > .5] = 2, 3
    rumbo[(ni > .5)] = 1.45
    pl[(muro < .5)] = 1
    if not roto and os.path.exists(fig('serac_roto')):
        pl[bloque(W, H)] = 2
    cam = {0: camino([(.36, .52), (.5, .4), (.8, .3), (1, .1), (.6, .2), (.2, .4), (0, .3), (.2, .1), (.7, 0), (1, 0)], .07, .05), 1: camino([(.42, .62), (.2, .5), (.0, .6), (.6, .6), (.95, .45), (.5, 1), (0, 1), (1, 1)]), 2: camino([(.36, .30), (.44, .5)], .05, .03)}
    g = blur((k - blur(k, 6 * U) < -.08).astype(F32), 1.5 * U) * muro
    return ctx, np.clip(T, 0, 255), reg, rumbo, pl, cam, dict(foco=(g > .45).astype(F32), protege=np.clip(.40 * muro + .30 * ni, 0, .9), tiza=c_(182, 206, 230), k_tiza=.8)


# ------------------------------------------------------------------ el memorial
def palotes(q, r, cinco=True, k=1.0):
    """una cuenta de cinco dentro de un cuadrilátero (4 esquinas, px): [(p0, p1)], cuatro de pie y uno que los cruza"""
    q = np.asarray(q, float)
    f = lambda a, b: (q[0] * (1 - a) + q[1] * a) * (1 - b) + (q[3] * (1 - a) + q[2] * a) * b
    out = [(f(.26 + .16 * i + r.normal(0, .008), .20 + r.normal(0, .02)), f(.25 + .16 * i + r.normal(0, .010), .80 + r.normal(0, .02))) for i in range(4)]
    if cinco:
        out.append((f(.13, .70 + r.normal(0, .02)), f(.88, .30 + r.normal(0, .02))))
    return out


def cuentas(W, H):
    """las cuentas de todas las placas, en orden de lectura desde el centro: [(placa, trazos)]"""
    P = np.load(fig('memorial').replace('.exr', '.npz'))
    n = len({k.split('_')[0] for k in P.files})
    r = np.random.default_rng(14)
    out = []
    for i in range(n):
        q = np.array([(P[f'p{i}_{j}'][0] * W, (1 - P[f'p{i}_{j}'][1]) * H) for j in range(4)])
        out.append((q, palotes(q, r)))
    c = np.array([q.mean(0) for q, _ in out]) / (W, H)
    return [out[i] for i in np.argsort(np.hypot((c[:, 0] - .5), (c[:, 1] - .42) * 1.1))]


def memorial(W, H, seed=1953):
    """piedra, chapa y viento. En las placas, cuentas; ningún nombre"""
    ctx = Ctx(W, H, seed)
    U = ctx.U
    u, v = ctx.uv()
    F, a, idx, Z, P = figura(fig('memorial'), W, H, 1.10)
    ch, al, pi = idx[3], idx[5], idx[7]
    F = F * a[..., None] + c_(5, 7, 14) * (1 - a[..., None])
    l = lum(F)
    m = ctx.fbm(3, 5)
    R = ramp([(0, (6, 9, 17)), (.25, (20, 27, 43)), (.5, (48, 59, 82)), (.75, (96, 112, 138)), (1, (186, 202, 220))], np.clip(.06 + (l + 1.1 * (l - blur(l, 9 * U))) / 150 + .10 * (m - .5), 0, 1))
    C = ramp([(0, (18, 25, 42)), (.35, (64, 80, 108)), (.62, (112, 131, 158)), (.85, (164, 181, 202)), (1, (214, 224, 235))], np.clip((l - 36) / 190 + .22 * (ctx.fbm(6, 5) - .5) + .10 * (ctx.fbm(20, 3) - .5), 0, 1))
    ox = smooth(.60, .78, ctx.fbm(9, 5))                                         # el metal se ha ido comiendo
    C = mixc(C, (44, 54, 76), .50 * ox)
    T = mix(R, C, ch[..., None])
    T = mix(T, F * .8, al[..., None])
    som = blur(ch, 9 * U)
    som = np.roll(som, (int(7 * U), int(8 * U)), (0, 1))
    T = T * (1 - .50 * som * (1 - ch))[..., None]
    lz = np.clip(1.10 - .62 * np.hypot((u - .46) / .62, (v - .36) / .60), .24, 1.05)
    T = T * lz[..., None]
    T = T * (1 - .55 * smooth(.76, .92, v))[..., None]
    reg, rumbo, pl = _nada(W, H)
    reg[:], reg[ch > .5] = 3, 2
    rumbo[ch > .5] = -.22
    pl[ch > .5] = 1
    pl[al > .5] = 2
    cam = {0: camino([(.5, .4), (.2, .3), (.8, .3), (.5, .1), (0, .6), (1, .6), (.5, .95)], .08, .06), 1: camino([(.5, .4), (.35, .3), (.65, .3), (.2, .15), (.8, .15), (.15, .6), (.85, .6), (.5, .75)], .05, .03), 2: camino([(0, .1), (1, .1), (0, .6), (1, .6)])}
    foco = np.clip(blur((cv2.Canny((ch * 255 * .5 + np.clip(l, 0, 255) * .5 * (1 - ch)).astype(np.uint8), 60, 160) > 0).astype(F32), 2.2 * U) * 6, 0, 1)
    return ctx, np.clip(T, 0, 255), reg, rumbo, pl, cam, dict(foco=(foco > .4).astype(F32), protege=np.clip(.45 * ch, 0, .9), tiza=c_(198, 210, 226), k_tiza=.7)


ESCENAS = dict(teodolito=teodolito, libreta=libreta, porteador=porteador, cinco=cinco, cuerda=cuerda, repisa=repisa, serac=serac, diez_lejos=diez_lejos, diez=diez, memorial=memorial)


def pinta(nombre, W, H, out, objetivo=False):
    ctx, T, reg, rumbo, pl, cam, ac = ESCENAS[nombre](W, H)[:7]
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if not objetivo:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        cv2.imwrite(out, c.final()[..., ::-1])


if __name__ == '__main__':
    pinta(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], '--objetivo' in sys.argv)
