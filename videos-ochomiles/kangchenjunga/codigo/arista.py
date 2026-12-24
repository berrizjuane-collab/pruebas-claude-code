"""arista.py — lo que hay detrás de quien sube, a 8300 metros: el mar de nubes, el Makalu y el Everest a lo lejos. De noche, con luna; y una mañana, seis años después.

    python3 arista.py noche|alba|nube SALIDA.jpg [ancho]
"""
import os
import sys

import cv2
import numpy as np

import nubes as NU
import superficie as S
from base import F32, Ctx, blur, lum, mix, ramp, smooth
from cuadro import camino
from cuadros import figura, mar

c_ = lambda *q: np.array(q, F32)
EXR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache', 'exr', 'ellas')
AZ, HFOV = 292, 50.7
SITIO = (88.1336, 27.7062, 8375)


def vista(W, H, ctx, hora):
    """→ T, dónde hay monte, V"""
    u, v = ctx.uv()
    TE = NU.techo(5850)
    a = np.radians(AZ)
    V = S.Vista(W, H, SITIO, (SITIO[0] + 60 * np.sin(a) / 98.6, SITIO[1] + 60 * np.cos(a) / 110.8, SITIO[2] + 60000 * np.tan(np.radians(2.06))), HFOV, techo=TE)
    hay = V.D > 0
    az, el = (253, 43) if hora == 'noche' else (70, 9)
    L = S.luz(V.m, az, el)
    lam = np.where(V.dentro, V.muestra(L['lam']) * (1 - .85 * V.muestra(L['sh'])), V.lejos(az, el))
    ni = V.muestra(V.m['nieve'], .55)
    ro = np.clip(1 - ni, 0, 1)[..., None]
    k = np.clip(1 - np.exp(-np.maximum(V.D - 3000, 0) / 34000), 0, .90)[..., None]
    nu, lu, al = mar(V, TE, az, max(el, 14))
    yh = float(np.median(np.where(hay, np.arange(H)[:, None], H).min(0))) / H
    q = np.clip(v / yh, 0, 1) + .05 * (ctx.fbm(2.2, 4, sx=.5, sy=1.8) - .5)
    lejos = smooth(9000, 90000, V.D)[..., None]
    b = np.clip(.72 * smooth(.26, .80, lu) + .32 * al + .02 + .16 * (ctx.fbm(2.4, 3, sx=.6, sy=2.4) - .5), 0, 1)
    if hora == 'noche':
        M = mix(ramp([(0, (18, 24, 58)), (.5, (62, 76, 128)), (1, (158, 172, 208))], lam), ramp([(0, (10, 12, 30)), (1, (62, 64, 92))], lam), ro)
        M = mix(M, c_(56, 66, 116), k)
        T = ramp([(0, (12, 15, 42)), (.45, (22, 28, 68)), (.85, (48, 58, 108)), (1, (82, 90, 138))], q)
        lu_ = np.exp(-((u - .16) / .30) ** 2 - ((v - .02) / .42) ** 2)[..., None]        # la luna queda fuera, arriba a la izquierda
        T = T + c_(44, 50, 62) * lu_
        N = ramp([(0, (16, 22, 60)), (.3, (38, 50, 100)), (.6, (84, 100, 152)), (.85, (148, 162, 200)), (1, (196, 206, 230))], b)
        N = mix(N, c_(74, 86, 134), .75 * lejos)
    else:
        M = mix(ramp([(0, (74, 82, 138)), (.45, (150, 128, 162)), (1, (255, 206, 158))], lam), ramp([(0, (38, 40, 74)), (1, (176, 116, 92))], lam), ro)
        M = mix(M, c_(168, 152, 186), k)
        # a poniente, cuando el sol acaba de salir: abajo la sombra azul de la Tierra, encima su cinturón rosa
        T = ramp([(0, (52, 82, 146)), (.40, (112, 138, 186)), (.66, (206, 176, 190)), (.82, (246, 188, 170)), (.93, (196, 164, 188)), (1, (138, 142, 188))], q)
        N = ramp([(0, (70, 78, 136)), (.3, (122, 118, 168)), (.6, (206, 164, 176)), (.85, (252, 208, 174)), (1, (255, 236, 204))], b)
        N = mix(N, c_(172, 156, 190), .70 * lejos)
    T = np.where(hay[..., None], M, T)
    T = mix(T, N, nu[..., None])
    return T, hay, nu, V, yh


def arista(W, H, hora):
    """la arista vacía, delante de todo eso → como la pide Lamina, y F, a de la arista"""
    ctx = Ctx(W, H, 1992 if hora == 'noche' else 1998)
    u, v = ctx.uv()
    T, hay, nu, V, yh = vista(W, H, ctx, hora)
    if hora == 'noche':                                                             # estrellas, pocas, de punta de pincel
        g = np.random.default_rng(8)
        for _ in range(150):
            x, y, b = g.uniform(0, W), g.uniform(0, yh * .86) * H, g.random() ** 4
            cv2.circle(T, (int(x * 8), int(y * 8)), int(8 * (0.9 + 1.5 * b) * ctx.U), (c_(150, 164, 206) + 90 * b).tolist(), -1, cv2.LINE_AA, 3)
    F, a, idx, Z, P = luz(os.path.join(EXR, hora + '.exr'), W, H, hora)
    T = mix(T, F, a[..., None])
    reg = np.zeros((H, W), np.uint8)
    reg[hay] = 2
    reg[hay & (V.D > 26000)] = 4
    reg[nu > .5] = 4
    reg[a > .5] = 3
    ru = np.where(nu > .5, .05 * np.sin(6 * u), V.caida())
    ru = np.where((a > .5) & (idx[7] < .5), -.40 + .9 * (v - .5) * smooth(.4, .9, v), ru).astype(F32)
    pl = np.zeros((H, W), np.uint8)
    pl[hay] = 1
    pl[nu > .5] = 2
    pl[a > .5] = 3
    ac = dict(tiza=c_(176, 188, 224), k_tiza=.45, k_hueco=.4) if hora == 'noche' else dict(tiza=c_(255, 236, 214), k_tiza=.55, k_hueco=.45)
    return ctx, np.clip(T, 0, 255), reg, ru, pl, {0: camino([(.5, .5), (.3, .2), (.7, .1)], .1)}, ac, dict(yh=yh)


def luz(f, W, H, hora):
    """el 3D, revelado con la luz de su hora"""
    F, a, idx, Z, P = figura(f, W, H, .95 if hora == 'noche' else .80)
    if hora == 'noche':
        l = lum(F)[..., None]
        F = l + (F - l) * .92
        F = F * mix(c_(.86, .93, 1.08), c_(1.04, 1.0, .90), smooth(150, 235, l))         # donde da la frontal, cálido
        fig = blur(np.clip(idx[1] + idx[3] + idx[4], 0, 1), 1.2)[..., None]                # y a ella, un punto más de luna
        F = mix(F, l + (F * 1.5 + c_(7, 5, 8) - l) * 1.12, fig * smooth(200, 120, l))
    else:                                                                              # el gorro, de lana roja
        F = mix(F, np.clip((14 + 1.1 * lum(F)[..., None]) * c_(1.12, .36, .33), 0, 255), blur(idx[4], 1.0)[..., None])
    return np.clip(F, 0, 255), a, idx, Z, P


def nube(W, H):
    """por dentro de la nube: no hay arriba ni abajo, solo vueltas de gris azul que se van aclarando hacia la derecha"""
    ctx = Ctx(W, H, 77)
    u, v = ctx.uv()
    f = ctx.fbm
    dx, dy = (f(2.4, 3) - .5) * .34, (f(2.4, 3) - .5) * .34
    g = f(2.2, 4, sx=.8, sy=1.2)
    X, Y = ((u + dx) * W).astype(F32), ((v + dy) * H).astype(F32)
    h = cv2.remap(g.astype(F32), X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    h = .7 * h + .3 * (1 - np.abs(2 * cv2.remap(f(5, 4).astype(F32), X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) - 1))
    h = blur(h.astype(F32), 11 * ctx.U)
    gy, gx = np.gradient(h * 300 * ctx.U)
    l = np.clip(.42 + (-gx * .8 + gy * .55) * .62 + .55 * (h - .5), 0, 1)
    l = np.clip(l * .80 + .24 * smooth(.2, 1.05, u + .35 * (.5 - v)), 0, 1)
    T = ramp([(0, (34, 42, 84)), (.3, (66, 76, 124)), (.55, (112, 118, 162)), (.8, (172, 168, 196)), (1, (226, 208, 208))], l)
    T = T * (.86 + .14 * smooth(0, .3, np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))))[..., None]
    ru = np.arctan2(gx, -gy).astype(F32)                                               # el pincel sigue el borde de cada vuelta
    return ctx, T, np.full((H, W), 4, np.uint8), ru, np.zeros((H, W), np.uint8), {0: camino([(.2, .9), (.5, .5), (.9, .1)], .15)}, dict(tiza=c_(206, 208, 228), k_tiza=.5, k_hueco=.35), dict(l=l)


if __name__ == '__main__':
    W = int(sys.argv[3]) if len(sys.argv) > 3 else 1920
    H = W * 9 // 16
    r = nube(W, H) if sys.argv[1] == 'nube' else None
    if r is None:
        ctx = Ctx(W, H, 1992)
        T = vista(W, H, ctx, sys.argv[1])[0]
        for f in sys.argv[4:]:
            F, a, *_ = luz(f, W, H, sys.argv[1])
            T = mix(T, F, a[..., None])
    cv2.imwrite(sys.argv[2], np.clip(r[1] if r else T, 0, 255).astype(np.uint8)[..., ::-1])
