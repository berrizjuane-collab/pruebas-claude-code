"""cuadros.py — las ilustraciones con personas: el render de la figura se vuelve objetivo del pincel, con su tormenta alrededor.

    python3 cuadros.py cuerda W H FIGURA.exr SALIDA.png [--objetivo]
"""
import os
import sys

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.join(AQUI, 'figura')]
from base import F32, Ctx, blur, lum, mix, mixc, ramp, ridged, smooth
from cuadro import Cuadro, camino, guarda
from revela import lee, tono

c_ = lambda *a: np.array(a, F32)
SENAL = c_(217, 87, 43)


def figura(exr, W, H, exposicion):
    C, I, Z = lee(exr)
    C, I, Z = (np.asarray(q, F32) for q in (C, I, Z))
    a = np.clip(C[..., 3], 0, 1)
    rgb = tono(C / np.maximum(a, 1e-3)[..., None] * [1, 1, 1, 0], exposicion)
    f = lambda q, m=cv2.INTER_AREA: q if q.shape[:2] == (H, W) else cv2.resize(q, (W, H), interpolation=m if q.shape[1] > W else cv2.INTER_CUBIC)
    p = np.load(exr.replace('.exr', '.npz'))
    idx = np.stack([f(((np.round(I) == k) & (a > .5)).astype(F32)) for k in range(8)])
    return f(rgb), np.clip(f(a), 0, 1), idx, f(np.minimum(Z, 200)), {k: (float(p[k][0]), 1 - float(p[k][1])) for k in p.files if p[k].shape == (2,)}


def rachas(ctx, ang, largo, fino, seed):
    """ruido peinado por el viento: hilachas largas en la dirección del aire"""
    r = np.random.default_rng(seed)
    n = r.random((ctx.H, ctx.W)).astype(F32)
    L = max(3, int(largo * ctx.U))
    k = np.zeros((L, L), F32)
    d = np.array((np.cos(ang), np.sin(ang))) * L / 2
    m = L / 2
    cv2.line(k, (int(m - d[0]), int(m - d[1])), (int(m + d[0]), int(m + d[1])), 1.0, 1, cv2.LINE_AA)
    n = cv2.filter2D(blur(n, fino * ctx.U), -1, k / k.sum(), borderType=cv2.BORDER_REFLECT)
    n = (n - n.mean()) / n.std()
    return np.clip(.5 + .22 * n, 0, 1)


def abismo(W, H):
    """el Broad Peak desde el Espolón de los Abruzos, a unos 7 700 m: Copernicus DEM, con luz de tormenta"""
    import paisajes as P
    ctx, V, T, hay, lit, t = P.monte(((76.5225, 35.8655, 7700), (76.5735, 35.8290, 7150), 40, 60, 24), W, H, 7700, [(0, (24, 32, 50)), (1, (58, 74, 102))],
                                     ((26, 36, 58), (138, 156, 184)), ((9, 13, 23), (52, 62, 82)), ((9, 13, 23), (50, 60, 80)), ((50, 64, 92), 9000, .72), umbral=(.05, .6))
    return T, hay.astype(F32), V.caida()


CUERDA = os.path.join(AQUI, '..', 'cache', 'figuras', 'schoening.exr')


def cuerda(W, H, exr=CUERDA, seed=1953):
    """Schoening. A la derecha no hay nada que pintar, y es lo que más pesa: la línea entra ahí y sigue tensa"""
    ctx = Ctx(W, H, seed)
    U = ctx.U
    u, v = ctx.uv()
    F, a, idx, Z, P = figura(exr, W, H, .92)
    piel, na, tela, guante, piolet, nieve, roca = idx[1:]
    figu = np.clip(idx[1:6].sum(0), 0, 1)
    VI = .30                                                                                                     # el viento sube por la ladera y le da en la cara
    r1, r2, r3 = rachas(ctx, VI, 330, 2.2, 3), rachas(ctx, VI + .06, 150, 1.1, 5), rachas(ctx, VI - .05, 620, 7, 7)
    masa = ctx.fbm(1.7, 5, sx=.55, sy=1.3)
    # ---- el aire: pizarra arriba, un claro sucio detrás de él, y abajo a la derecha el agujero
    T = ramp([(0, (15, 20, 33)), (.30, (30, 39, 58)), (.60, (62, 77, 104)), (.85, (104, 122, 150)), (1, (140, 157, 181))],
             np.clip(.30 + .52 * np.exp(-((u - .25) / .34) ** 2 - ((v - .36) / .44) ** 2) + .55 * (masa - .5) + .20 * (r3 - .5) - .30 * smooth(.45, 1.0, u) * smooth(.15, .85, v) + .06 * (1 - v)
                     + .30 * np.exp(-((u - .80) / .26) ** 2 - ((v - .20) / .26) ** 2), 0, 1))                     # detrás del Broad Peak, un claro sucio: se recorta él
    hueco = smooth(.50, .92, u) * smooth(.42, .84, v + .12 * (masa - .5))
    T = mixc(T, (10, 14, 25), .62 * hueco)
    # por los rotos de la nube asoma el Broad Peak: tampoco él mira
    B, hay, caida = abismo(W, H)
    B = np.stack([blur(B[..., k], 1.6 * U) for k in range(3)], -1)
    B = mix(c_(8, 12, 24) + .92 * B, T, (.10 + .62 * smooth(.40, .78, v + .10 * (masa - .5)))[..., None])                                                 # el pie se lo come la nube
    roto = smooth(.24, .50, ctx.fbm(2.3, 4, sx=.7) + .30 * smooth(.50, .80, u) - .06 + .16 * (r3 - .5)) * smooth(.46, .70, u) * blur(hay, 1.2 * U)
    T = mix(T, B, (.90 * roto)[..., None])
    T = mixc(T, (150, 167, 192), (.36 - .16 * smooth(.5, .8, u)) * smooth(.56, .86, r1) * smooth(.30, .62, masa + .20 * (1 - u)))
    # ---- la figura y la ladera
    F = F.copy()
    l = lum(F)
    # la nieve, a la luz de la tormenta: gris de pizarra en sombra, escarcha donde da el claro
    nn = ramp([(0, (16, 23, 42)), (.30, (44, 60, 94)), (.58, (92, 116, 158)), (.80, (146, 171, 206)), (.93, (196, 213, 234)), (1, (228, 237, 246))],
              np.clip((l - 46) / 212 + .15 * (r1 - .5) + .17 * (r2 - .5) + .34 * (r3 - .5) + .26 * (ctx.fbm(5, 4, sx=.5, sy=1.6) - .5), 0, 1))
    F = mix(F, nn, nieve[..., None])
    det = (l - blur(l, 4 * U)) / 110
    F = F * (1 + (1.0 * det * (1 - .5 * nieve))[..., None])
    # la cuerda, en su color: la única señal
    ln = np.clip(lum(F) / 120, .25, 1.55)
    F = mix(F, SENAL * ln[..., None] ** .8, (.80 * na)[..., None])
    a_ = a[..., None]
    T = T * (1 - a_) + F * a_
    # la ladera se deshace en ventisca hacia los bordes y por la arista
    borde = blur(nieve, 1.0) * (1 - figu)
    lejos = smooth(P['cara'][0] - .02, -.02, u) * smooth(.60, .20, v)
    T = mixc(T, (126, 145, 172), borde * np.clip(.75 * lejos * (.5 + r3), 0, .85))
    aris = blur(nieve * smooth(.40, .62, u), 26 * U) * (1 - blur(nieve, 3 * U)) * 2.2                             # el viento le arranca nieve al filo
    T = mixc(T, (168, 185, 208), np.clip(aris * smooth(.42, .72, r1) * (1 - figu), 0, .75))
    # viñeta de sombra a la izquierda y abajo: que pese
    T = T * (1 - .40 * smooth(.16, -.05, u) - .34 * smooth(.80, 1.05, v) * (1 - na) * smooth(.75, .30, u))[..., None]
    # la nieve que corre por delante de todo: pasa rozándolo sin taparle la cara ni las manos
    libre = np.zeros((H, W), F32)
    for k, rx, ry in (('cara', .090, .125), ('mano_d', .075, .085), ('mano_i', .075, .085)):
        libre = np.maximum(libre, np.exp(-(((u - P[k][0]) * W / H / (rx * 1.6)) ** 2 + ((v - P[k][1]) / ry) ** 2) ** 2))
    vela = smooth(.60, .90, r1) * smooth(.40, .66, ctx.fbm(2.6, 4, sx=.6)) * (1 - .92 * libre) * (1 - .7 * na) * (1 - .62 * figu)
    T = mixc(T, (190, 204, 222), .46 * vela)
    # copos: trazos cortos, no puntos
    g = np.random.default_rng(12)
    for _ in range(520):
        x, y = g.random() * W, g.random() * H
        if libre[int(y), int(x)] > .35:
            continue
        L, an = g.uniform(5, 26) * U * (1 + 1.6 * (g.random() < .12)), VI + g.normal(0, .10)
        k = g.uniform(.25, .8)
        q0, q1 = (int(x), int(y)), (int(x + L * np.cos(an)), int(y + L * np.sin(an)))
        c = T[int(y), int(x)] * (1 - k) + c_(214, 224, 236) * k
        cv2.line(T, q0, q1, [float(w) for w in c], max(1, int(round(g.uniform(.8, 2.1) * U))), cv2.LINE_AA)
    # la cuerda es lo último que se ve y lo último que se tapa
    T = mix(T, F, (.85 * smooth(.35, .8, na))[..., None])
    # ---- regiones, rumbo y orden
    reg = np.zeros((H, W), np.uint8)
    reg[nieve > .5], reg[roca > .5] = 2, 3
    reg[figu > .5] = 5
    rumbo = np.full((H, W), np.nan, F32)
    rumbo[(a < .5)] = VI
    rumbo[nieve > .5] = VI + .10
    m = (a < .5) & (roto > .45) & (v < .62) & (vela < .30)
    rumbo[m] = caida[m]
    reg[m] = 4
    rumbo[vela > .30] = VI
    pl = np.zeros((H, W), np.uint8)
    pl[(nieve > .5) | (roca > .5)] = 1
    pl[figu > .5] = 2
    pl[(piel > .5) | (guante > .5)] = 3
    pl[cv2.dilate((na > .4).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = 4                                # la línea, al final y de un tirón
    x, y = P['vuelta']
    cam = {0: camino([(1, .1), (.5, .05), (0, .1), (.2, .4), (.7, .4), (1, .6), (1, 1)]), 1: camino([(0, .15), (.2, .5), (0, .8), (.4, .9), (.7, .8), (1, 1)]),
           2: camino([P['cara'], (.12, .35), (.20, .55), P['mano_d'], P['mano_i'], P['vuelta']], .04, .03), 3: camino([P['ojo_d'], P['ojo_i'], P['boca'], P['mano_i'], P['mano_d']], .05, .03),
           4: camino([(P['mano_d'][0] - .1, P['mano_d'][1] - .1), P['mano_d'], P['vuelta'], P['fuera']], .004, 0)}
    el = lambda k, rx, ry: ((u - P[k][0]) * W / H / rx) ** 2 + ((v - P[k][1]) / ry) ** 2 < 1
    foco = ((el('cara', .13, .15) | el('mano_d', .12, .11) | el('mano_i', .12, .12)) & (figu > .3)) | (na > .3) | (piolet > .5)
    prot = np.clip(.50 * blur(nieve, 5 * U) + .45 * blur(figu, 5 * U) + .45 * blur(foco.astype(F32), 5 * U), 0, .9)
    return ctx, np.clip(T, 0, 255), reg, rumbo, pl, cam, dict(foco=foco.astype(F32), protege=prot, tiza=c_(206, 218, 232), k_tiza=.75)


ESCENAS = dict(cuerda=cuerda)

if __name__ == '__main__':
    W, H, exr, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
    ctx, T, reg, rumbo, pl, cam, ac = ESCENAS[sys.argv[1]](W, H, exr)
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        guarda(out.replace('.png', '_limpio.jpg'), c.limpio())
        cv2.imwrite(out, c.final()[..., ::-1])
        c.guarda(out.replace('.png', '.npz'))
