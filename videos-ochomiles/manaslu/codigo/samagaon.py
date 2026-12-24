"""samagaon.py — «Las dos puntas». El Manaslu desde el valle, a la primera luz.

Relieve real (ver superficie.py y cumbre.py). Desde aquí el Pináculo Este, 7992 m, se ve más alto que la cumbre, 8163 m:
el ojo se equivoca de punta antes de que nadie dé un paso. El muro mani, los abetos y la senda son interpretación.

    python samagaon.py W H ../salida/samagaon.png [--objetivo]
"""
import os
import sys

import cv2
import numpy as np

import cumbre as CU
import mani as MA
import relieve as R
import superficie as S
from base import F32, Ctx, blur, lum, mixc, ramp, smooth
from cuadro import Cuadro, camino, guarda
from paisajes import CERCANO, LEJANO, MONTANA, ROCA, c_, material

AQUI = os.path.dirname(os.path.abspath(__file__))
F, HOR = 1520 / 1920, 0.790                                     # la misma cámara que mani.py
AZ, DIST, ALT, GIRO = 61.0, 9000.0, 3700.0, 5.0                 # el ojo, medido desde la cumbre; GIRO deja la montaña a la izquierda del centro
SOL = (118, 5)
CAPAS = ((7700, 1e9, 0, .97), (5600, 7700, .20, .98), (3400, 5600, .11, .99), (0, 3400, .08, 1.0))          # distancias, caída de la niebla, tope
TINTAS = {5600: (120, 126, 136), 3400: (108, 115, 123), 0: (92, 99, 107)}
NIEBLA = (206, 203, 194)


def ojo():
    a = np.radians(AZ)
    return CU.CUMBRE[0] + DIST * np.sin(a), CU.CUMBRE[1] + DIST * np.cos(a)


def vista(W, H):
    x, y = ojo()
    a = np.radians(AZ + 180 + GIRO)
    inv = lambda px, py: tuple(q[0] for q in _wgs(px, py))
    return S.Vista(W, H, (*inv(x, y), ALT), (*inv(x + 9000 * np.sin(a), y + 9000 * np.cos(a)), ALT), 2 * np.degrees(np.arctan(0.5 / F)), 60000, desv=(0, HOR - 0.5))


def _wgs(x, y):
    from rasterio.warp import transform
    return transform('EPSG:32645', 'EPSG:4326', [x], [y])


def en_pantalla(V, p):
    d = np.array(p, float) - V.o
    d[2] -= (d[0] ** 2 + d[1] ** 2) / (2 * R.R_EF)
    c = d @ V.M
    return V.cx + V.f * c[0] / c[2], V.cy - V.f * c[1] / c[2]


def abetos(ctx, lista, seed):
    """abetos del Himalaya a pincel: un tronco apenas y las ramas caídas, a golpes. lista: (u, v_pie, alto en px/H, fuerza)"""
    W, H = ctx.W, ctx.H
    r = np.random.default_rng(seed)
    q = 2
    A = np.zeros((H * q, W * q), np.uint8)
    B = np.zeros((H, W), F32)
    for u, vp, h, fu in sorted(lista, key=lambda e: e[3]):
        A[:] = 0
        x0, y0, L = u * W * q, vp * H * q, h * H * q
        la = r.normal(0, .035)
        an = r.uniform(.15, .21) * L
        cv2.line(A, (int(x0), int(y0)), (int(x0 + la * L), int(y0 - L)), 255, max(1, int(.012 * L)), cv2.LINE_AA)
        n = int(70 + 110 * h)
        hueco = r.uniform(.2, .85, 5)
        for i in range(n):
            t = 1 - (i + r.random()) / n * .86                           # 1 la punta
            if np.abs(hueco - t).min() < .018:
                continue
            lar = an * (1 - t) ** r.uniform(.6, .95) * r.uniform(.25, 1.22) * (1 + .35 * np.sin(9 * t + x0)) + .012 * L
            for s in (-1, 1):
                if r.random() < .10:
                    continue
                l = lar * r.uniform(.7, 1.1)
                x, y = x0 + la * L * t, y0 - L * t
                ts = np.linspace(0, 1, 7)
                cae = r.uniform(.05, .80)
                px = x + s * l * ts
                py = y + l * (cae * ts ** 1.4 - .16 * np.sin(np.pi * ts)) + r.normal(0, .003 * L, 7)
                cv2.polylines(A, [np.stack([px, py], -1).astype(np.int32)], False, int(r.uniform(170, 255)), max(1, int(r.uniform(.008, .017) * L)), cv2.LINE_AA)
                for k in range(3):                                         # ramillas que cuelgan
                    j = r.integers(2, 7)
                    cv2.line(A, (int(px[j]), int(py[j])), (int(px[j] - s * .10 * l), int(py[j] + r.uniform(.12, .30) * l)), int(r.uniform(130, 230)), max(1, int(.008 * L)), cv2.LINE_AA)
        a = cv2.resize(A, (W, H), interpolation=cv2.INTER_AREA).astype(F32) / 255
        v = ctx.uv()[1]
        a *= smooth(vp + .01, vp - .42 * h, v)                           # el pie se deshace en la niebla
        B = np.maximum(B, a * fu)
    return B


def tono(C, ex):
    x = np.clip(C[..., :3] * ex, 0, None)
    y = np.where(x < .45, x, .45 + .55 * (1 - np.exp(-(x - .45) / .55)))
    return (np.where(y <= .0031308, 12.92 * y, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055) * 255).astype(F32)


def lee_muro(W, H):
    import OpenEXR
    f = os.path.join(AQUI, '..', 'salida', 'mani.exr')
    d = {k.split('.', 1)[-1]: v.pixels for p in OpenEXR.File(f).parts for k, v in p.channels.items()}
    C, Z = np.asarray(d['Combined'], F32), np.asarray(d['Depth.Z'], F32)
    k = cv2.INTER_AREA if C.shape[1] >= W else cv2.INTER_LINEAR
    return cv2.resize(C[..., :3], (W, H), interpolation=k), cv2.resize(np.minimum(Z, 400), (W, H), interpolation=cv2.INTER_NEAREST)


def _normal(W, H):
    import OpenEXR
    d = {k.split('.', 1)[-1]: v.pixels for p in OpenEXR.File(os.path.join(AQUI, '..', 'salida', 'mani.exr')).parts for k, v in p.channels.items()}
    return cv2.resize(np.asarray(d['Normal.Z'], F32), (W, H), interpolation=cv2.INTER_AREA)


def samagaon(W, H, caminante=None):
    ctx = Ctx(W, H, 3520)
    u, v = ctx.uv()
    V = vista(W, H)
    hay = V.D > 0
    C, lit, ro, _ = material(ctx, V, *SOL, ((108, 118, 138), (255, 226, 160)), ((46, 52, 66), (188, 146, 88)), ((46, 54, 60), (120, 112, 80)), (0.05, 0.36),
                             roca_u=(1.20, 1.52), mota=0.24, alba=(7050, 7500))
    # cielo: pizarra arriba, y la niebla que lo aclara al bajar
    T = ramp([(0, (82, 92, 110)), (.24, (118, 127, 140)), (.46, (172, 172, 168)), (.70, NIEBLA), (1, NIEBLA)], v)
    n = ctx.fbm(2.2, 5, sx=.45, sy=1.7)
    T = T * (0.90 + 0.22 * n)[..., None]
    # la claridad del amanecer, detrás y a la izquierda
    T = T + (c_(226, 206, 160) - T) * (0.34 * np.exp(-((u - .02) / .36) ** 2 - ((v - .42) / .22) ** 2) * (.6 + .8 * n))[..., None]
    # aire delante de la montaña
    k = np.clip(1 - np.exp(-np.maximum(V.D - 5200, 0) / 21000), 0, .82)
    C = C + (c_(150, 156, 166) - C) * k[..., None]
    a = np.where(hay, np.maximum(blur(hay.astype(F32), .6), .5), 0)
    T = T + (C - T) * a[..., None]
    # la niebla: se come la montaña de abajo arriba, con lenguas que suben por los valles
    n1, n2, n3 = ctx.fbm(3.0, 5, sx=.55, sy=1.5), ctx.fbm(7.5, 4, sx=.40, sy=2.0), ctx.fbm(1.6, 3, sx=.8, sy=1.4)
    z = np.where(hay, V.z, 9000)
    # como en la tinta: cada cresta tiene el filo entero y se deshace hacia abajo, y la siguiente nace de esa nada
    b = np.zeros((H, W), F32)
    filo = np.zeros((H, W), F32)
    for d0, d1, cae, mx in CAPAS:
        q = hay & (V.D >= d0) & (V.D < d1)
        if not q.any():
            continue
        den = hay & (V.D < d1)
        top = np.where(den.any(0), den.argmax(0), H).astype(F32)[None] / H          # por dónde va el filo de esta capa
        top = blur(np.repeat(top, 3, 0), 10 * ctx.U, .1)[:1]
        e = v - top
        f = smooth(-.004, cae, e + .11 * (n1 - .5) * smooth(0, .05, e) + .07 * (n2 - .5) * smooth(0, .05, e))
        if d0 == CAPAS[0][0]:
            f = smooth(6400, 4900, V.z + 1700 * (n1 - .5) + 800 * (n2 - .5))
        b = np.where(q, f * mx, b)
        if d0 < CAPAS[0][0]:                                                             # las lomas de cerca, en tinta: bosque y roca sin sol
            ti = TINTAS[d0]
            tx = .46 * np.clip(lum(T) / 110, .55, 1.6) + .54
            T = np.where(q[..., None], .20 * T + .80 * c_(*ti) * tx[..., None], T)
    # y al pie, la niebla del valle: un mar sin borde
    b = np.maximum(b, smooth(.50, .70, v + .16 * (n1 - .5) + .08 * (n2 - .5)))
    # una faja que cruza a media altura y corta la montaña en dos: arriba, lo que no toca el suelo
    fj = np.exp(-((v - .385 - .055 * np.sin(5.2 * u + .8) - .10 * (n3 - .5)) / (.030 + .030 * n1)) ** 2) * smooth(.40, .60, n1 + .25 * n2 - .02)
    b = np.maximum(b, .80 * fj)
    cn = mixc(np.ones_like(T) * c_(*NIEBLA), (222, 212, 186), .55 * smooth(.55, .30, v) * smooth(.8, .1, u))
    cn = cn * (0.90 + .12 * n3 + .08 * n1)[..., None]
    T = T + (cn - T) * (.965 * b)[..., None]
    reg = np.zeros((H, W), np.uint8)
    reg[hay] = MONTANA
    reg[hay & (V.D > 15500)] = LEJANO
    reg[b > .55] = 1
    pl = np.where(hay, 1, 0).astype(np.uint8)
    pl[b > .5] = 2
    ru = V.caida()
    ru = np.where(b > .45, -.03 + .5 * (n1 - .5), ru)
    # abetos: tres distancias
    r = np.random.default_rng(12)
    li = []
    for d, m, fu, x0, x1 in ((190, 15, .30, .03, .97), (115, 9, .50, -.02, .36), (72, 5, .78, -.05, .20)):
        for x in np.linspace(x0, x1, m) + r.normal(0, .018, m):
            if .30 < x < .56 and d > 100:                                       # nada detrás del que camina
                continue
            al = r.uniform(13, 21) * F * W / d / H
            li.append((x, HOR + (1.5 * F * W / d) / H + r.uniform(0, .012), al, fu * r.uniform(.8, 1.1)))
    ab = np.clip(abetos(ctx, li, 5) * (0.72 + .5 * n2), 0, 1)
    ca = mixc(np.ones_like(T) * c_(52, 62, 70), (118, 124, 128), smooth(.66, .30, ab))
    T = T + (ca - T) * np.clip(ab * 1.08, 0, 1)[..., None]
    q = ab > .22
    reg[q], pl[q] = LEJANO, 3
    ru = np.where(q, np.nan, ru)
    # el muro y el suelo
    M, Z = lee_muro(W, H)
    su = Z < 300
    m = tono(M, 1.18)
    l = lum(m)[..., None]
    m = l + (m - l) * 0.92
    # pasto quemado por la helada: matas al lado de la senda
    dist = np.clip(Z, 1.5, 200)
    muro = _es_muro(M, Z, W, H)
    pas = su & ~muro
    wx = (u - .5) / F * dist
    ce = smooth(26, 5, dist)
    p1, p2, p3 = MA.ruido(wx + 60, dist + 9, .55, 31, 4), .5 + (MA.ruido(wx * 1.0 + 60, dist * .62 + 9, 3.2, 32, 3) - .5) * ce, .5 + (ctx.fbm(70, 3, sx=1.5, sy=.75) - .5) * (.3 + .7 * ce)
    sen = np.exp(-((wx - (1.42 - .0019 * dist ** 2) + 1.62) / (.46 + .10 * (p1 - .5))) ** 2)          # la senda, gastada de tanta vuelta
    ma = smooth(.52, .66, .55 * p1 + .45 * p2) * (1 - sen) * (.4 + .6 * ce)
    g = c_(196, 200, 206) * (.86 + .22 * p1 + .10 * (p2 - .5))[..., None]                                  # nieve fina, de una noche
    g = g + (c_(126, 108, 74) * (.60 + .80 * p3)[..., None] - g) * (.80 * ma)[..., None]                    # el pasto quemado que la rompe
    pz = smooth(.30, .62, sen + .50 * (p2 - .5) + .25 * (p1 - .5))
    g = g + (c_(84, 74, 64) * (.62 + .76 * p2)[..., None] - g) * (.92 * pz)[..., None]                       # la senda: tierra, de tanta vuelta
    oc = np.clip(lum(m) / 96, .50, 1.35)[..., None]
    m = np.where(pas[..., None], .16 * m + .84 * g * oc, m)
    # y nieve en lo que mira hacia arriba
    nz = _normal(W, H)
    nie = smooth(.62, .86, nz + .42 * (p2 - .5) + .30 * (ctx.fbm(60, 2) - .5)) * muro
    m = m + (c_(206, 212, 222) * np.clip(lum(m) / 105, .72, 1.18)[..., None] - m) * (.90 * nie)[..., None]
    nb = 1 - np.exp(-np.maximum(dist - 3.0, 0) / 27.0)                    # la niebla del valle
    nb = np.clip(nb + .22 * (n2 - .5) * smooth(5, 25, dist), 0, .985)
    m = m + (cn - m) * nb[..., None]
    a = blur(su.astype(F32), .5)
    T = np.where(su[..., None], m, T * (1 - a[..., None]) + m * a[..., None])
    reg[su & (nb < .8)], pl[su] = CERCANO, 4
    reg[muro & (nb < .8)], pl[muro] = ROCA, 5
    ru = np.where(pas, np.where(ma > .4, -np.pi / 2 + .9 * (p2 - .5), .30 * (p1 - .5)), ru)
    ru = np.where(muro, np.nan, ru)
    foco = ((V.z > 6900) & hay & (V.D < 14000) & (b < .4)).astype(F32)
    foco[muro & (dist < 14)] = 1
    extra = dict(protege=np.clip(np.maximum(.74 * smooth(.35, .85, np.where(su, nb, b)), .52 * (~hay & ~su)), 0, .8).astype(F32))
    if caminante is not None:
        T, reg, pl, ru, foco, extra = caminante(ctx, T, reg, pl, ru, foco, extra['protege'], cn, W, H)
    cam = {0: camino([(0, .05), (1, .08), (1, .3), (0, .3)]),
           1: camino([(.44, .10), (.38, .2), (.52, .2), (.33, .32), (.6, .34), (.3, .45), (.7, .5), (.95, .45), (.05, .45)], .04, .04),
           2: camino([(1, .42), (0, .5), (1, .6), (0, .7), (1, .75)], .05), 3: camino([(0, .6), (.3, .6), (1, .6)], .05),
           4: camino([(0, .78), (.6, .78), (.5, .9), (0, .9), (.6, 1)], .05), 5: camino([(.42, .75), (.6, .78), (.8, .8), (1, .6), (1, 1), (.7, 1)], .04), 6: camino([(.4, .6), (.42, .9)], .05)}
    return ctx, T, reg, ru.astype(F32), pl, cam, dict(tiza=c_(244, 234, 210), k_tiza=.65, k_hueco=.52, foco=foco, **extra), V


def _es_muro(M, Z, W, H):
    """qué píxeles son muro: los que quedan por encima del suelo, reconstruyendo el punto 3D"""
    j, i = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5)
    x, z = (j - W / 2) / (F * W) * Z, 1.5 - (i - HOR * H) / (F * W) * Z
    xm = 1.42 - .0019 * Z ** 2
    return (Z < 300) & (z > .13) & (x > xm - .55)


def anda(ctx, T, reg, pl, ru, foco, pr, cn, W, H):
    """el que rodea el muro: va de espaldas, por la senda, con las piedras a su derecha. Lo único rojo del cuadro"""
    from vecinos import lee
    C, I, Z, _ = lee('anda.exr', W, H)
    A = np.clip(C[..., 3], 0, 1)
    M = tono(C / np.maximum(A, 1e-3)[..., None], 1.5)
    l = lum(M)[..., None]
    M = np.clip(l + (M - l) * 1.12, 0, 255)
    M = np.clip(66 + (M - 66) * 1.55, 6, 255)                                 # la luz de lado, más franca
    M = M + (cn - M) * .13                                                  # trece metros de aire
    # la sombra que lo pega al suelo
    j, i = np.meshgrid(np.arange(W) / W, np.arange(H) / H)
    ys, xs = np.where(A > .5)
    px, py = np.median(xs) / W, ys.max() / H
    s_ = np.exp(-((j - px - .012) / .030) ** 2 - ((i - py + .004) / .0075) ** 2)
    T = T * (1 - .55 * s_ * (1 - A))[..., None]
    T = T + (M - T) * A[..., None]
    q = A > .5
    reg[q], pl[q], ru = CERCANO, 6, np.where(q, np.nan, ru)
    foco = np.maximum(foco, cv2.dilate(q.astype(F32), np.ones((3, 3), np.uint8)))
    return T, reg, pl, ru, foco, dict(protege=np.maximum(pr, .5 * q).astype(F32))


if __name__ == '__main__':
    W, H, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    ctx, T, reg, rumbo, pl, cam, ac, V = samagaon(W, H, anda)
    print('cumbre', en_pantalla(V, CU.CUMBRE), 'pináculo', en_pantalla(V, CU.PINACULO))
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        cv2.imwrite(out, c.final()[..., ::-1])
        guarda(out.replace('.png', '_limpio.jpg'), c.limpio())
        c.guarda(out.replace('.png', '.npz'))
