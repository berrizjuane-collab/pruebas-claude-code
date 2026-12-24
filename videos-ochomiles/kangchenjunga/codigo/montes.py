"""montes.py — los paisajes de la pieza, sobre el relieve real y con ningún encuadre de la web.

    python3 montes.py luces 1920 1080 ../salida/luces.png [--objetivo]
"""
import sys

import cv2
import numpy as np

import relieve as R
import superficie as S
from base import F32, Ctx, blur, lum, mixc, ramp, smooth
from cuadro import Cuadro, camino, guarda
from paisajes import LEJANO, MONTANA, NUBE, c_, material

CUMBRE = (88.1475, 27.7028)
ORO = c_(255, 212, 122)


def desde(az, d, centro=(88.138, 27.703)):
    """un punto a d km del macizo, en el rumbo az"""
    a = np.radians(az)
    return centro[0] + d * np.sin(a) / 98.6, centro[1] + d * np.cos(a) / 110.8


#              ojo                      mira                     campo  dónde queda el centro
VISTAS = dict(
    luces=((*desde(43, 14.5), 6850), (88.138, 27.703, 7000), 40, (0.012, -0.060)))


def nubes(ctx, V, z0, z1, f=5.0, sx=.5, sy=1.9):
    """un mar de nubes que llena los valles: cuánto tapa a cada punto según su altura, con el borde deshilachado"""
    n = ctx.fbm(f, 5, sx=sx, sy=sy)
    return smooth(z1, z0, V.z + 900 * (n - .5)), n


def luces(W, H, encendidas=(1, 1, 1, 1, 1)):
    """antes del alba, desde el nordeste: el macizo entero duerme y el sol solo ha encontrado las cinco puntas"""
    ctx = Ctx(W, H, 8586)
    o, m, f, dv = VISTAS['luces']
    V = S.Vista(W, H, o, m, f, desv=dv)
    u, v = ctx.uv()
    hay = V.D > 0
    # el macizo dormido: nieve azul, roca casi negra, y solo el resplandor del este para dibujar los planos
    C, lit, ro, _ = material(ctx, V, 75, 14, ((20, 27, 62), (76, 92, 146)), ((12, 14, 33), (42, 45, 76)), ((14, 19, 34), (36, 43, 60)), (.05, .85), roca_u=(1.02, 1.36), mota=.22, veta=.34)
    # el cielo de enfrente del sol: noche arriba, el cinturón rosado y, pegada al suelo, la sombra de la Tierra
    T = ramp([(0, (15, 18, 42)), (.34, (30, 36, 78)), (.60, (72, 70, 118)), (.80, (128, 98, 128)), (1, (92, 92, 132))], np.clip(v / .50, 0, 1))
    n = ctx.fbm(2.6, 5, sx=.45, sy=2.0)
    T = T * (1 + .34 * (n - .5))[..., None]
    ci = smooth(.53, .72, ctx.fbm(3.4, 5, sx=.32, sy=2.8)) * smooth(.02, .14, v)
    T = T + (c_(176, 128, 140) - T) * (.30 * ci)[..., None]
    k = np.clip(1 - np.exp(-np.maximum(V.D - 9000, 0) / 30000), 0, .82)
    C = C + (c_(84, 88, 132) - C) * k[..., None]
    a = blur(hay.astype(F32), .6)
    T = T + (C - T) * np.where(hay, np.maximum(a, .5), 0)[..., None]
    # las cinco luces: cada cima tiene su propio amanecer, de la punta hacia abajo
    L = S.luz(V.m, 62, 7)
    lam = V.muestra(L['lam'], .3)
    oro = np.zeros((H, W), F32)
    rx, ry, borde = V.x, V.y, 90 * (ctx.fbm(38, 3) - .5) + 40 * V.muestra(V.m['veta'], 0)
    for i, ((lo, la, h), baja, radio) in enumerate(zip(S.CIMAS[:5], (215, 150, 165, 120, 170), (420, 330, 330, 200, 420))):
        x, y = R.utm(lo, la)
        d = np.hypot(rx - x, ry - y)
        g = smooth(h - baja - 55, h - baja + 75, V.z + borde) * smooth(radio * 1.5, radio, d) * hay
        oro = np.maximum(oro, g * encendidas[i])
    pleno = smooth(.12, .62, lam)
    sol = mixc(np.ones_like(T) * c_(196, 104, 74), ORO, pleno) * (.86 + .22 * lam)[..., None]
    sol = sol * (1 - .50 * ro[..., None])
    sol = sol + (c_(255, 238, 190) - sol) * (.75 * smooth(.66, .95, lam) * smooth(.55, .95, oro) * (1 - ro))[..., None]
    T = T + (sol - T) * (oro * (.42 + .58 * pleno))[..., None]
    # el resplandor que dejan en la nieve de debajo
    ha = blur(oro, 26 * ctx.U) * hay * (1 - oro)
    T = T + c_(120, 74, 46) * (.75 * ha)[..., None]
    # el mar de nubes que tapa los valles
    nu, nn = nubes(ctx, V, 5550, 6350, 4.2, .42, 2.4)
    nu = np.maximum(nu * smooth(5200, 3200, V.D) * .5, smooth(6750, 5500, V.z + 700 * (nn - .5)) * smooth(4600, 9500, V.D)) * hay
    nc = c_(48, 56, 100) + (c_(142, 132, 172) - c_(48, 56, 100)) * smooth(.36, .68, nn)[..., None]
    T = T + (nc - T) * (.90 * nu)[..., None]
    # la noche se cierra hacia abajo: el ojo solo tiene un sitio adonde ir
    T = T * (1 - .40 * smooth(.62, 1.0, v) - .16 * smooth(.30, .0, u) * smooth(.3, .6, v) * hay)[..., None]
    l = lum(T)[..., None]
    T = l + (T - l) * 1.06
    reg = np.zeros((H, W), np.uint8)
    reg[hay] = MONTANA
    reg[hay & (V.D > 26000)] = LEJANO
    reg[nu > .55] = NUBE
    pl = np.zeros((H, W), np.uint8)
    pl[hay] = 2
    pl[nu > .55] = 3
    pl[oro > .30] = 1                                            # las cinco puntas de oro, lo primero de todo: antes que el cielo
    pl[~hay] = 2
    pl[hay & (oro <= .30) & (nu <= .55)] = 3
    pl[nu > .55] = 4
    ru = V.caida()
    ru = np.where(nu > .45, .10 * np.sin(6 * u + 3 * v), ru).astype(F32)
    P = [V.pixel(lo, la, h) for lo, la, h in S.CIMAS[:5]]
    q = [(p[0] / W, p[1] / H) for p in P]
    cam = {1: camino([q[2], q[3], q[0], q[1], q[4]], .004, 0),
           2: camino([(.55, .22), (.3, .15), (.8, .1), (0, .3), (1, .3)], .05),
           3: camino([q[0], (q[0][0], .40), q[2], (.15, .5), q[1], (.6, .5), q[4], (.9, .5), (.5, .65)], .05, .04),
           4: camino([(0, .75), (1, .70), (1, .9), (0, .95)], .05)}
    foco = (cv2.dilate((oro > .2).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) | (hay & (V.z > 7750) & (V.D < 17500))
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(190, 192, 222), k_tiza=.55, k_hueco=.5, foco=foco.astype(F32), protege=(.8 * blur(oro, 3 * ctx.U)).astype(F32)), (V, q, oro)


ESCENAS = dict(luces=luces)

if __name__ == '__main__':
    nom, W, H, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    ctx, T, reg, rumbo, pl, cam, ac, V = ESCENAS[nom](W, H)
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        cv2.imwrite(out, c.final()[..., ::-1])
        guarda(out.replace('.png', '_limpio.jpg'), c.limpio())
        c.guarda(out.replace('.png', '.npz'))
