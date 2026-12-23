"""paisajes.py — las imágenes objetivo de paisaje: qué hay en cada cuadro y con qué luz.

    python3 paisajes.py santuario 1920 1080 ../salida/santuario.png [--objetivo]
"""
import sys

import cv2
import numpy as np

import superficie as S
from base import F32, Ctx, blur, mix, mixc, ramp, ridged, smooth
from cuadro import Cuadro, camino, guarda

CIELO, NUBE, MONTANA, ROCA, LEJANO, CERCANO = range(6)
c_ = lambda *a: np.array(a, F32)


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


def santuario(W, H, seed=1978):
    """El Santuario es un cuenco: amanece en el borde y dentro queda la niebla, como arroz recién servido"""
    ctx = Ctx(W, H, seed)
    u, v = ctx.uv()
    V = S.Vista(W, H, (83.978, 28.440, 8900), (83.872, 28.549, 5250), 53)
    C, lit, ro, _ = material(ctx, V, 100, 11, nieve=((116, 128, 186), (255, 224, 194)), roca=((48, 50, 92), (158, 98, 86)),
                             verde=((44, 52, 82), (150, 116, 84)))
    hay = V.D > 0
    # cielo de amanecer
    yb = np.where(hay.any(0), hay.argmax(0), H).astype(F32)
    vb = float(np.median(yb)) / H + 0.05
    t = np.clip(v / vb, 0, 1)
    T = ramp([(0, (58, 78, 138)), (0.35, (98, 108, 164)), (0.66, (172, 142, 172)), (0.86, (236, 172, 146)), (1, (252, 206, 158))], t)
    T = mixc(T, (255, 214, 168), 0.40 * u ** 1.6 * smooth(0.2, 0.95, t))
    T = T + ((ctx.fbm(2.5, 4, sx=0.5) - 0.5) * 26)[..., None] * c_(1, 1, .9)
    ci = ctx.fbm(3.2, 4, sx=0.22, sy=2.6)
    T = mixc(T, (250, 214, 190), 0.50 * smooth(0.54, 0.80, ci) * smooth(1.0, 0.3, t))
    # aire: cada plano más lejano, más claro y más frío
    aire = 1 - np.exp(-np.maximum(V.D - 5000, 0) / 52000)
    ca = mix(c_(140, 138, 184), c_(236, 190, 170), smooth(0.35, 1.0, u)[..., None] * 0.5)
    C = C + (ca - C) * np.clip(aire * 0.95, 0, 0.80)[..., None]
    # la niebla que llena el cuenco: solo dentro del Santuario y en la garganta del Modi
    n1, n2 = ctx.fbm(5, 4, sx=0.7, sy=1.5), ctx.fbm(16, 3)
    niv = 4420 + 520 * (n1 - 0.5) + 150 * (n2 - 0.5)
    dentro = smooth(1.0, 0.86, np.hypot((V.x - 783600) / 8200, (V.y - 3160500) / 7600)) * V.dentro
    ni = smooth(niv + 170, niv - 230, V.z) * dentro
    ni = np.maximum(ni * (0.80 + 0.20 * n2), 0.55 * blur(ni, 22 * ctx.U) * smooth(0.35, 0.7, n1))
    hon = np.clip((niv - V.z) / 900, 0, 1)
    # lomos de niebla: tumbados en la perspectiva, con la luz por la derecha
    lom = ctx.fbm(9, 4, sx=0.55, sy=1.7, kind='billow')
    rel = blur(1.3 * n1 - 1.5 * lom + 0.4 * n2, 5 * ctx.U)
    gy, gx = np.gradient(rel)
    lam = smooth(0.0, 1.0, 0.50 + 30 * ctx.unit / 1440 * (gx * 0.75 - gy * 0.65))
    cn = ramp([(0, (140, 144, 194)), (0.5, (204, 194, 216)), (1, (255, 236, 216))], np.clip(0.06 + 0.78 * lam + 0.22 * hon, 0, 1))
    C = C + (cn - C) * np.clip(ni * 0.95, 0, 1)[..., None]
    a = blur(hay.astype(F32), 0.6)
    T = T + (C - T) * np.where(hay, np.maximum(a, 0.5), 0)[..., None]
    # el acabado apaga un 20 % y la viñeta oscurece: la luz del alba entra algo más viva
    l = (T @ c_(.299, .587, .114))[..., None]
    vivo = np.where(hay, 1.0, 0.25).astype(F32)[..., None]
    T = l + (T - l) * (1 + 0.11 * vivo)
    T = T * (1 + 0.09 * vivo * smooth(120, 225, l))
    reg = np.zeros((H, W), np.uint8)
    reg[hay] = MONTANA
    reg[hay & (V.D > 30000)] = LEJANO
    reg[hay & (ni > 0.55)] = NUBE
    # orden de la mano: cielo, sierras lejanas, el borde del cuenco, su fondo, la niebla y, al final, el Machapuchare
    pl = np.zeros((H, W), np.uint8)
    pl[hay] = 2
    pl[hay & (V.D > 24000)] = 1
    pl[hay & (V.D < 9500) & (u > 0.45)] = 4
    pl[reg == NUBE] = 3
    cam = {0: camino([(0, .02), (1, .05), (1, .16), (0, .14)]), 1: camino([(1, .2), (0, .2)]),
           2: camino([(0.02, .5), (.10, .26), (.30, .2), (.5, .12), (.75, .2), (.98, .25), (.85, .45), (.6, .4), (.35, .45), (.2, .7), (.05, .95), (.5, .8)]),
           3: camino([(.3, .5), (.6, .55), (.45, .75), (.7, .8)]), 4: camino([(.82, .52), (.7, .75), (.95, .72), (.6, .97), (.98, .97)])}
    return ctx, T, reg, V.caida(), pl, cam, dict(tiza=c_(246, 228, 208), k_tiza=0.9), V


ESCENAS = dict(santuario=santuario)

if __name__ == '__main__':
    nom, W, H, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    ctx, T, reg, rumbo, pl, cam, ac, V = ESCENAS[nom](W, H)
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, foco=None, **ac)
        guarda(out.replace('.png', '_limpio.jpg'), c.limpio())
        cv2.imwrite(out, c.final()[..., ::-1])
        c.guarda(out.replace('.png', '.npz'))
