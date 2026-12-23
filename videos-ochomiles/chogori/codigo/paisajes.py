"""paisajes.py — las imágenes objetivo de paisaje del Chogori: relieve real (Copernicus DEM), luz fría y aire.

    python3 paisajes.py norte 1920 1080 ../salida/norte.png [--objetivo]
"""
import sys

import cv2
import numpy as np

import superficie as S
from base import F32, Ctx, blur, lum, mix, mixc, ramp, smooth
from cuadro import Cuadro, camino, guarda

CIELO, NUBE, MONTANA, ROCA, LEJANO, CERCANO = range(6)
c_ = lambda *a: np.array(a, F32)

#               ojo (lon, lat, m)        mira                      campo  sol az, el
VISTAS = dict(
    norte=((76.440, 36.050, 5600), (76.5108, 35.8815, 7080), 18.5, 60, 16))


def material(ctx, v, az, el, nieve, roca, verde, umbral=(0.10, 0.52), roca_u=(1.05, 1.34), mota=0.40):
    """color del relieve visto por la cámara v con el sol en (az, el). nieve, roca, verde: (sombra, luz)"""
    m, l = v.m, S.luz(v.m, az, el)
    g = v.muestra
    sh = g(l['sh'])
    luz = np.where(v.dentro, g(l['lam']) * (1 - 0.92 * sh), v.lejos(az, el))
    lit = smooth(umbral[0], umbral[1], luz)
    z, pe, ni, br, vi, nd = v.z, g(m['pend'], 0.6), g(m['nieve'], 0), g(m['brillo']), g(m['vis'], .3), g(m['ndvi'])
    ni = np.where(v.dentro, ni, smooth(4900, 5600, z))
    fino, med = ctx.vnoise(170), ctx.fbm(40, 3)
    cerca = smooth(30000, 9000, v.D)
    # roca: la que ve el satélite, más las paredes donde la nieve no se agarra
    # las costillas salientes asoman; en los canales se queda la nieve
    cos = np.clip(g(m['z'] - blur(m['z'], 5.0)) / 11.0, -1, 1)
    rs = 0.60 * pe + 0.27 * cos + 0.10 * (0.5 - med) + 0.24 * (0.5 - fino) - 1.1 * br + 0.45 * (1 - smooth(0.35, 0.9, vi)) + 0.25 * smooth(6200, 5000, z)
    ro = np.clip(np.maximum(smooth(*roca_u, rs), 1 - ni) * (1 - 0.75 * smooth(0.55, 0.30, pe) * ni), 0, 1)
    nv = mix(c_(*nieve[0]), c_(*nieve[1]), lit[..., None])
    # la nieve en sombra recibe el cielo: más clara cuanto más cielo ve
    nv = nv * (0.90 + 0.16 * (g(l['cie'], .8) - 0.6) / 0.4 * (1 - lit))[..., None]
    rc = mix(c_(*roca[0]), c_(*roca[1]), lit[..., None]) * (0.94 - 0.5 * mota + mota * fino + 0.30 * np.clip(br, -.5, .5) + 0.12)[..., None]
    vg = mix(c_(*verde[0]), c_(*verde[1]), lit[..., None]) * (1.0 - 0.5 * mota + mota * fino)[..., None]
    pasto = smooth(5000, 4300, z) * smooth(1.25, 0.7, pe)
    rc = rc + (vg - rc) * (pasto * 0.85)[..., None]
    C = nv + (rc - nv) * ro[..., None]
    # el sol recién salido: rosa donde roza, crema donde pega de lleno
    C = C * (1 - (1 - c_(1.0, 0.86, 0.80)) * (smooth(0.0, 0.35, lit) * smooth(1.0, 0.45, lit))[..., None])
    ao = g(l['ao'])
    C = C * (1 - 0.42 * ao)[..., None] + c_(20, 26, 58) * (0.30 * ao)[..., None]
    return C, lit, ro, cerca


def suelo(lon, lat):
    import relieve as R
    x, y = R.utm(lon, lat)
    return float(S.malla()['z'][int((S.Y1 - y) / S.P), int((x - S.X0) / S.P)])


def monte(vista, W, H, seed, cielo, nieve, roca, verde, aire, umbral=(0.10, 0.52), **mat):
    """→ ctx, V, T (cielo + montaña con aire), hay, lit, t. cielo: paradas del degradado; aire: (color, alcance m, máximo)"""
    ctx = Ctx(W, H, seed)
    o, m, f, az, el = VISTAS[vista] if isinstance(vista, str) else vista
    if o[2] < 0:                                                             # altura sobre el suelo
        o = (o[0], o[1], suelo(*o[:2]) - o[2])
    V = S.Vista(W, H, o, m, f)
    u, v = ctx.uv()
    C, lit, ro, _ = material(ctx, V, az, el, nieve, roca, verde, umbral, mota=0.22, **mat)
    hay = V.D > 0
    yb = np.where(hay.any(0), hay.argmax(0), H).astype(F32)
    vb = float(np.percentile(yb, 80)) / H + 0.04
    t = np.clip(v / vb, 0, 1)
    T = ramp(cielo, t)
    T = T + ((ctx.fbm(2.5, 4, sx=0.5) - 0.5) * 20)[..., None] * c_(.9, 1, 1.05)
    col, al, mx = aire
    k = np.clip(1 - np.exp(-np.maximum(V.D - 3000, 0) / al), 0, mx)
    C = C + (c_(*col) - C) * k[..., None]
    a = blur(hay.astype(F32), 0.6)
    T = T + (C - T) * np.where(hay, np.maximum(a, 0.5), 0)[..., None]
    return ctx, V, T, hay, lit, t


def norte(W, H, seed=1856):
    """La cara norte, a la hora en que solo ella tiene luz. Nadie en el cuadro: la montaña no espera a nadie"""
    ctx, V, T, hay, lit, t = monte('norte', W, H, seed, [(0, (9, 13, 25)), (.42, (22, 32, 52)), (.78, (58, 76, 104)), (1, (112, 134, 160))],
                                   ((62, 82, 118), (236, 241, 246)), ((22, 28, 44), (124, 126, 136)), ((24, 30, 44), (92, 98, 110)), ((104, 126, 156), 34000, .62),
                                   umbral=(0.06, 0.46), roca_u=(1.04, 1.36))
    u, v = ctx.uv()
    U = ctx.U
    cer = smooth(15500, 11500, V.D) * hay                                   # las sierras de delante
    # una nube que no se ve les quita el sol: la pirámide se queda sola con él
    l = lum(T)[..., None]
    T = T + (c_(15, 20, 32) + (T - l) * 0.22 + l * c_(.31, .35, .41) - T) * (0.92 * cer)[..., None]
    # la pared: un punto más de contraste donde pega la luz
    pa = hay * (1 - cer)
    l = lum(T)
    # y dibujo: lo que el pincel necesita para que la roca sea roca y no cemento
    f1, f2 = l - blur(l, 5 * U), blur(l, 3 * U) - blur(l, 26 * U)
    T = T * (1 + (0.22 * smooth(105, 205, l) - 0.16 * smooth(100, 40, l) + 1.15 * f1 / 110 + 0.75 * f2 / 110) * pa)[..., None]
    # viento del oeste: la cima suelta nieve hacia el este, que desde aquí es la izquierda
    yb = np.where(hay.any(0), hay.argmax(0), H).astype(F32)
    x0 = int(np.argmin(np.where(np.abs(np.arange(W) / W - .5) < .22, yb, H)))
    y0, x0 = yb[x0] / H, x0 / W
    dx = np.clip(x0 + 0.020 - u, 0, 1)
    w1, w2 = ctx.fbm(5, 4) - 0.5, ctx.fbm(15, 4) - 0.5
    eje = y0 + 0.012 - 0.55 * dx + 1.05 * dx ** 1.7                           # sube con la arista, se dobla y cae
    dy = v - eje + 0.10 * w1 * smooth(0.02, 0.25, dx) + 0.05 * w2 * smooth(0, 0.12, dx)
    an = 0.008 + 0.26 * dx
    hil = ctx.fbm(9, 5, sx=0.5, sy=2.2)                                       # hilachas
    pen = smooth(0.0, 0.015, dx) * smooth(0.34, 0.05, dx + 0.12 * w1) * np.exp(-np.abs(dy / an) ** 1.6) * smooth(0.30, 0.66, hil + 0.30 * smooth(0.14, 0, dx))
    pen = np.maximum(pen, 0.62 * smooth(0.0, 0.012, dx) * smooth(0.16, 0.0, dx) * np.exp(-((v - eje) / (0.012 + 0.10 * dx)) ** 2))
    T = mixc(T, (186, 202, 220), 0.72 * pen)
    # cirros peinados por el mismo viento, casi nada
    ci = ctx.fbm(3.4, 5, sx=0.35, sy=3.0)
    T = mixc(T, (126, 148, 174), 0.30 * smooth(0.54, 0.80, ci) * smooth(0.02, 0.5, t) * (1 - hay))
    # la bruma del glaciar: sube por el pie de la pared y se queda en los collados
    n = ctx.fbm(4, 5, sx=0.6, sy=1.7)
    niv = 5560 + 1000 * (n - 0.5)
    br = smooth(niv + 520, niv - 420, V.z) * hay * smooth(11800, 15500, V.D)
    br = np.maximum(br, .95 * np.exp(-(((u - .775) / .075) ** 2 + ((v - .985) / .065) ** 2) ** 1.5) * (1 - cer) * (.75 + .5 * n))        # una cresta vista de canto parecía un remiendo
    br = np.clip(br, 0, 1)
    T = mix(T, mix(c_(84, 104, 134), c_(158, 176, 196), smooth(0.40, 0.70, blur(n, 3 * U))[..., None]), (0.74 * br)[..., None])
    reg = np.zeros((H, W), np.uint8)
    reg[hay] = MONTANA
    reg[(br > 0.5) | (pen > 0.45)] = NUBE
    reg[cer > 0.5] = ROCA
    # orden de la mano: primero dos rectas (la silueta), luego la pared de arriba abajo, el cielo, la bruma y al final las sierras
    pl = np.zeros((H, W), np.uint8)
    pl[hay] = 1
    pl[br > 0.5] = 2
    pl[pen > 0.45] = 3
    pl[cer > 0.5] = 4
    cam = {0: camino([(.05, .02), (1, .05), (1, .30), (.72, .28), (.35, .28), (0, .35), (0, .5)]), 1: camino([(x0, y0), (.40, .35), (.60, .40), (.30, .60), (.70, .62), (.50, .85)], 0.05, 0.03),
           2: camino([(.3, .8), (.8, .85)]), 3: camino([(x0, y0), (x0 - .4, y0 - .05)], 0.02, 0.02), 4: camino([(0, .4), (.35, 1), (.65, 1), (1, .4)])}
    foco = ((pa > 0.5) & (v < 0.62)).astype(F32)
    return ctx, T, reg, V.caida(), pl, cam, dict(foco=foco, tiza=c_(222, 230, 238), k_tiza=0.8), V


ESCENAS = dict(norte=norte)

if __name__ == '__main__':
    nom, W, H, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    ctx, T, reg, rumbo, pl, cam, ac, V = ESCENAS[nom](W, H)
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        guarda(out.replace('.png', '_limpio.jpg'), c.limpio())
        cv2.imwrite(out, c.final()[..., ::-1])
        c.guarda(out.replace('.png', '.npz'))
