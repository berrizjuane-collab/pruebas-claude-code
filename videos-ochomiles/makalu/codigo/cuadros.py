"""cuadros.py — los quince cuadros del video. Cada función devuelve la imagen objetivo y todo lo que el pintor necesita saber de ella.

    python3 cuadros.py <nombre> [ancho]        → ../salida/c_<nombre>.png (terminado) y .npz (el registro de cada trazo)
    python3 cuadros.py <nombre> boceto         → solo la imagen objetivo, para mirar encuadre y luz
"""
import json
import os
import sys

import cv2
import numpy as np

import gran_negro as G
import ilustra as IL
import superficie as S
import tres as T3
from base import F32, Ctx, blur, lum, ramp, smooth
from cuadro import Cuadro, camino
from gran_negro import CIMA, hebras, norma

SAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'salida')
CIELO, NUBE, MONTANA, ROCA, LEJANO, CERCANO = range(6)
c_ = T3.c_
HUESO, NOCHE = c_(234, 227, 212), c_(14, 14, 22)
polar = lambda az, km: (CIMA[0] + km * np.sin(np.radians(az)) / 98.4, CIMA[1] + km * np.cos(np.radians(az)) / 110.8)

# ------------------------------------------------------------------ 1955: cada día, su luz
LIMON = [(0, (20, 26, 46)), (.18, (34, 48, 88)), (.34, (58, 82, 128)), (.50, (116, 132, 152)), (.64, (186, 176, 150)), (.80, (234, 208, 150)), (1.05, (250, 234, 190))]
CLARO = [(0, (16, 30, 66)), (.18, (24, 54, 108)), (.34, (42, 90, 150)), (.50, (92, 138, 176)), (.64, (156, 180, 188)), (.80, (216, 210, 192)), (1.05, (246, 238, 218))]
D15 = dict(rampa=LIMON, sol_az=(239, 21), luces=((36, 44, 80), (88, 104, 150), (110, 92, 84), (238, 208, 160)), nubes=((146, 150, 170), (236, 214, 176)), aire=(132, 138, 160))
D17 = dict(rampa=CLARO, sol_az=(103, 26), luces=((34, 48, 86), (92, 118, 164), (112, 98, 92), (240, 224, 200)), nubes=((150, 166, 188), (240, 232, 214)), aire=(130, 152, 182), brillo=1.06)


def dos(W, H):
    return T3.pinta(W, H, 'f_dos.exr', 1.0, 1505, az=100, inc=3.0, hfov=32.4, cierra=620, **D15, luz=dict(centro=(.52, .45), hunde=.30))


def tres(W, H):
    return T3.pinta(W, H, 'f_tres.exr')


def cuatro(W, H):
    return T3.pinta(W, H, 'f_cuatro.exr', 1.0, 1705, az=250, inc=2.8, hfov=32.4, **D17, luz=dict(centro=(.5, .45), hunde=.45))


def n2(W, H):
    return T3.pinta(W, H, 'f_n2.exr', 1.05, 21, az=126, inc=1.0, hfov=19.8, cierra=620, **D15, luz=dict(hunde=.45))


def n3(W, H):
    return T3.pinta(W, H, 'f_n3.exr', 1.02, 22, az=295, inc=5.0, hfov=16.7, luz=dict(hunde=.45))


def n4(W, H):
    return T3.pinta(W, H, 'f_n4.exr', 1.05, 23, az=200, inc=-2.0, hfov=19.3, **D17, luz=dict(hunde=.45))


# ------------------------------------------------------------------ la tormenta y el invierno
def ventisca(ctx, W, H, ang, tonos, seed, claro=(.5, .4)):
    """aire lleno de nieve: rachas largas que se cruzan un poco, más densas a trozos"""
    U = ctx.U
    u, v = ctx.uv()
    r = np.random.default_rng(seed)
    a = np.radians(ang) + 0.55 * (ctx.fbm(2.2, 3) - .5) + .25 * (ctx.fbm(6, 2) - .5)
    fx, fy = np.cos(a).astype(F32), np.sin(a).astype(F32)
    l1 = norma(hebras(norma(blur(r.standard_normal((H, W), F32), 16 * U)), fx, fy, int(150 * U), 1.8))
    l2 = norma(hebras(norma(blur(r.standard_normal((H, W), F32), 3.0 * U)), fx, fy, int(80 * U), 1.4))
    k = .42 + .13 * l1 + .055 * l2 + .30 * (ctx.fbm(1.8, 3) - .5) + .20 * np.exp(-(((u - claro[0]) / .33) ** 2 + ((v - claro[1]) / .45) ** 2)) - .16 * smooth(.45, 1.0, v)
    return ramp(tonos, np.clip(k, 0, 1)), fx, fy, l1, l2


GRIS = [(0, (26, 30, 50)), (.25, (48, 56, 84)), (.45, (84, 96, 126)), (.65, (130, 142, 166)), (.85, (182, 188, 200)), (1, (220, 220, 216))]


def remienda(F, x, y, a, b):
    """tapa una mancha pequeña con lo que tiene alrededor"""
    yy, xx = np.mgrid[0:F.shape[0], 0:F.shape[1]]
    m = (((xx - x) / a) ** 2 + ((yy - y) / b) ** 2 < 1).astype(np.uint8)
    k = max(float(F.max()), 1e-6)
    q = cv2.inpaint(np.clip(F / k * 255, 0, 255).astype(np.uint8), m, 5, cv2.INPAINT_TELEA).astype(F32) / 255 * k
    return np.where(blur(m.astype(F32), 2)[..., None] > .05, q, F).astype(F.dtype)


def tormenta(W, H):
    ctx = Ctx(W, H, 1954)
    U = ctx.U
    F, a, I, Z = T3.trae('f_tormenta.exr', W, H, 1.0, True)
    F = remienda(F, W * .3377, H * .7207, W * .0090, H * .037)                                          # un pellizco del faldón que brillaba como el vidrio
    T, fx, fy, l1, l2 = ventisca(ctx, W, H, 14, GRIS, 54, (.62, .30))
    borde = blur((a > .5).astype(F32), 60 * U)
    a = np.where((borde < .64) & (I == 6), 0, a)                                                       # el canto de la malla de nieve no se ve: ahí solo hay viento
    su = (I == 6)
    k = np.clip(1 - np.exp(-np.maximum(Z - 3.1, 0) / 3.4), 0, 1) * np.clip(.78 + .16 * l1, .3, 1.05)
    k = np.where(su, np.maximum(k, .30 + .22 * l1 + .10 * l2), .82 * k)                              # la nieve del suelo también vuela
    k = np.where(su, np.maximum(k, smooth(.98, .66, borde)), k)
    o = T3.viste(ctx, F, a, I, (T, np.zeros((H, W), bool), np.zeros((H, W), F32), fx, fy, None), hunde=.25, sombra=(20, 24, 46), luz=(226, 224, 220), k_luz=.15, k_som=.62, centro=(.42, .45), lejos=(T, np.clip(k, 0, .97)))
    o['rumbo'] = np.where((a > .5) & ~su, o['rumbo'], np.arctan2(fy, fx)).astype(F32)
    o['firme'] = np.where((a > .5) & ~su, 1.0, 2.2).astype(F32)
    return o


HIELO = [(0, (18, 26, 58)), (.25, (32, 50, 100)), (.45, (64, 92, 150)), (.65, (124, 150, 190)), (.85, (190, 202, 214)), (1, (236, 228, 210))]


def invierno(W, H):
    ctx = Ctx(W, H, 2009)
    U = ctx.U
    F, a, I, Z = T3.trae('f_invierno.exr', W, H, 1.0, True)
    T, fx, fy, l1, l2 = ventisca(ctx, W, H, 172, HIELO, 9, (.5, .1))
    su = I == 6
    borde = blur((a > .5).astype(F32), 70 * U)
    a = np.where((borde < .64) & (I == 6), 0, a)
    k = np.clip(1 - np.exp(-np.maximum(Z - 8.2, 0) / 5.5), 0, 1)
    k = np.where(su, np.maximum(k, .22 + .20 * l1 + .08 * l2), .55 * k)
    k = np.where(su, np.maximum(k, smooth(.98, .66, borde)), k)
    o = T3.viste(ctx, F, a, I, (T, np.zeros((H, W), bool), np.zeros((H, W), F32), fx, fy, None), hunde=.20, sombra=(18, 26, 66), luz=(255, 220, 170), k_luz=.18, centro=(.47, .5), lejos=(T, np.clip(k, 0, .97)))
    o['rumbo'] = np.where((a > .5) & ~su, o['rumbo'], np.arctan2(fy, fx)).astype(F32)
    o['firme'] = np.where((a > .5) & ~su, 1.0, 2.0).astype(F32)
    return o


# ------------------------------------------------------------------ 1961
OCASO = [(0, (10, 11, 22)), (.18, (18, 21, 44)), (.34, (32, 34, 68)), (.50, (70, 48, 84)), (.64, (138, 66, 78)), (.80, (206, 108, 70)), (1.05, (240, 176, 110))]
LAMPARA = (.363, .505)


def mulgrew(W, H):
    ctx = Ctx(W, H, 1961)
    U = ctx.U
    u, v = ctx.uv()
    F, a, I = T3.trae('f_mulgrew.exr', W, H, 1.0)
    B = T3.fondo(ctx, W, H, a, 61, az=305, inc=-13.0, alto=7520, hfov=44.5, de=polar(318, 1.6), sol_az=(262, 5), rampa=OCASO, mar=(5150, 4500), aire=(52, 44, 82), nubes=((30, 32, 66), (62, 56, 96)),
                 luces=((14, 16, 34), (38, 44, 84), (70, 40, 58), (190, 104, 92)), brillo=.72)
    T = B[0]
    # abajo, muy lejos, una luz
    lx, ly = LAMPARA
    d = np.hypot((u - lx) * W, (v - ly) * H * 1.15) / U
    T = T + (c_(196, 104, 52) - T) * (.50 * np.exp(-(d / 46) ** 1.3))[..., None]
    T = T + (c_(255, 214, 140) - T) * (1.0 * smooth(10.5, 5.0, d))[..., None]
    o = T3.viste(ctx, F, a, I, (T, *B[1:]), hunde=.45, sombra=(14, 17, 42), luz=(255, 176, 120), k_luz=.22, k_som=.58, centro=(.48, .5))
    o['foco'] = np.maximum(o['foco'], (d < 70).astype(F32))
    o['protege'] = np.maximum(o['protege'], np.exp(-(d / 60) ** 2))
    return o


# ------------------------------------------------------------------ 1981
SOLO = (.4235, 60)                                                     # en qué punto de la arista está y cuánto mide (en U)


def kukuczka(W, H):
    lon, lat = polar(318, 2.6)
    V = S.Vista(W, H, (lon, lat, 7700.0), (*CIMA, 8270.0), 40.0, desv=(.03, .03))
    G.SOL, sol0 = (122.0, 24.0), G.SOL
    o = G.pinta(W, H, 81, V)
    G.SOL = sol0
    ctx, U = o['ctx'], o['ctx'].U
    u, v = ctx.uv()
    # otra hora: el cielo limpio y alto de octubre; de las llamas no queda más que el canto
    d = np.where(o['roca'], 0, o['d'])
    k = .30 + .62 * smooth(.0, .95, v) + .10 * np.exp(-d / 220.0) + .16 * (ctx.fbm(2.4, 4) - .5) + .10 * smooth(.2, .9, u)
    cie = ramp([(0, (16, 22, 50)), (.25, (26, 40, 86)), (.45, (48, 74, 130)), (.62, (104, 128, 164)), (.80, (190, 186, 176)), (1.0, (244, 222, 180))], np.clip(k, 0, 1))
    R = o['T'] * 1.10                                                                                 # el naranja era de las llamas: aquí es sol
    cal = smooth(1.15, 1.7, R[..., 0] / np.maximum(R[..., 2], 1))[..., None]
    R = R + (lum(R)[..., None] * c_(1.42, 1.28, 1.06) - R) * cal
    T = np.where(o['roca'][..., None], R, cie)
    dentro = cv2.distanceTransform(o['roca'].astype(np.uint8), cv2.DIST_L2, 5) / U
    canto = smooth(30, 3, dentro) * smooth(.30, .55, ctx.fbm(16, 3)) * smooth(.78, .55, v) * o['roca']
    T = T + (c_(246, 224, 188) - T) * (.80 * canto)[..., None]
    # el hombre, sobre la línea
    F, a, I = T3.trae('f_solo.exr', 1100, 1100, 1.15)
    ys, xs = np.nonzero(a > .5)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    h = SOLO[1] * U
    e = h / (y1 - y0)
    w = int((x1 - x0) * e)
    f, m, i6 = (cv2.resize(z[y0:y1, x0:x1].astype(F32), (w, int(h)), interpolation=cv2.INTER_AREA) for z in (F * a[..., None], a, (I == 1)))
    col = int(SOLO[0] * W)
    y = int(np.argmax(o['roca'][:, col])) + int(3 * U)
    mm = np.zeros((H, W), F32)
    ff = np.zeros((H, W, 3), F32)
    mm[y - int(h):y, col - w // 2:col - w // 2 + w] = m
    ff[y - int(h):y, col - w // 2:col - w // 2 + w] = f
    T = T * (1 - mm[..., None]) + ff * 1.0
    fi = mm > .4
    reg, pl = o['reg'].copy(), o['planos'].copy()
    reg[fi], pl[fi] = CERCANO, 5
    print('solo en', col / W, y / H, w, int(h))
    ru = np.where(fi, T3.forma(T, .5 * U, 5), o['rumbo']).astype(F32)
    cerca = cv2.dilate(fi.astype(np.uint8), np.ones((int(9 * U) | 1,) * 2, np.uint8)) > 0
    foco = (cerca | (o['roca'] & (dentro < 26))).astype(F32)
    pr = np.maximum(.75 * smooth(70, 170, blur(lum(T), 6 * U)) * ~o['roca'], blur(cerca.astype(F32), 6 * U) * .9)
    x, y_ = o['cima'][0] / W, o['cima'][1] / H
    c = {0: camino([(.2, 0), (.8, .1), (.9, .5), (.1, .4), (.1, .8)]), 1: camino([(x, y_), (.5, .4), (.2, .7), (.8, .8), (.5, 1)]), 2: camino([(0, .9), (1, .9)]), 3: camino([(0, .9), (1, 1)]), 5: camino([(.4, .5), (.45, .4)])}
    return dict(ctx=ctx, T=T, reg=reg, rumbo=ru, planos=pl, caminos=c, foco=foco, firme=np.where(fi, 1, o['firme']).astype(F32), protege=np.clip(pr, 0, .93), fondo=NOCHE, tiza=HUESO, k_tiza=.65, k_hueco=.8)


# ------------------------------------------------------------------ 1990
COBALTO = [(0, (14, 24, 62)), (.18, (22, 44, 104)), (.34, (38, 74, 146)), (.50, (84, 122, 174)), (.64, (156, 170, 182)), (.80, (226, 204, 164)), (1.05, (252, 236, 196))]


def kitty(W, H):
    ctx = Ctx(W, H, 1990)
    F, a, I = T3.trae('f_kitty.exr', W, H, 1.06)
    B = T3.fondo(ctx, W, H, a, 90, az=2, inc=5.7, alto=7700, hfov=32.4, de=polar(262, .9), rampa=COBALTO, sol_az=(149, 30), aire=(112, 130, 170), brillo=1.0)
    return T3.viste(ctx, F, a, I, B, hunde=.40, centro=(.43, .45), k_luz=.20)


# ------------------------------------------------------------------ 1997
def cascos(W, H):
    lon, lat = polar(258, 4.6)
    V = S.Vista(W, H, (lon, lat, 6750.0), (*CIMA, 7280.0), 30.0)
    o = G.objetivo(W, H, 97, V)
    ctx, U = o['ctx'], o['ctx'].U
    u, v = ctx.uv()
    F, a, I = T3.trae('f_cascos.exr', W, H, .95)
    pared = o['T'] * c_(.92, .98, 1.14) * (1.05 - .25 * smooth(.35, .0, v))[..., None] + c_(5, 6, 13)
    cie = ramp([(0, (10, 12, 26)), (1, (34, 38, 74))], smooth(0, .6, v))
    ni = lambda q: (lum(q)[..., None] + .35 * (q - lum(q)[..., None])) * c_(.70, .72, .90)
    pared = lum(pared)[..., None] * .30 + pared * .40
    T = np.where(o['roca'][..., None], pared, cie)
    o2 = T3.viste(ctx, F, a, I, (T, o['roca'], np.zeros((H, W), F32), np.ones((H, W), F32), np.zeros((H, W), F32), None), hunde=.55, sombra=(18, 20, 48), luz=(255, 196, 160), k_luz=.16, centro=(.52, .55), nieve=ni)
    ladea = blur(o['n'] @ V.M[:, 0], 5 * U)
    caida = np.pi / 2 - .95 * np.clip(ladea * 1.5, -1, 1) + .35 * (ctx.fbm(7, 3) - .5)
    o2['rumbo'] = np.where(a > .5, o2['rumbo'], caida).astype(F32)
    o2['firme'] = np.where(a > .5, 1.0, 2.4).astype(F32)
    o2['reg'][(a < .5) & o['roca']] = MONTANA
    return o2


# ------------------------------------------------------------------ Kāla
def mahakala(W, H):
    ctx = Ctx(W, H, 108)
    U = ctx.U
    u, v = ctx.uv()
    F, a, I = T3.trae('f_mahakala.exr', W, H, .92)
    d = cv2.distanceTransform((a < .5).astype(np.uint8), cv2.DIST_L2, 5).astype(F32) / U
    gy, gx = np.gradient(blur(d, 26 * U))
    g = np.hypot(gx, gy) + 1e-4
    py, px = np.gradient(blur(ctx.fbm(3.2, 2), 20 * U))
    pn = np.hypot(px, py).std() * 2.4 + 1e-9
    fx, fy = blur(.75 * gx / g + 1.0 * py / pn, 20 * U), blur(.55 * gy / g - .95 - 1.0 * px / pn, 20 * U)
    m = np.hypot(fx, fy) + 1e-6
    fx, fy = (fx / m).astype(F32), (fy / m).astype(F32)
    r = np.random.default_rng(108)
    l1 = norma(hebras(norma(blur(r.standard_normal((H, W), F32), 13 * U)), fx, fy, int(120 * U), 1.6))
    l2 = norma(hebras(norma(blur(r.standard_normal((H, W), F32), 2.8 * U)), fx, fy, int(50 * U), 1.2))
    le = .8 * l1 + .24 * l2
    ar = (.86 * np.exp(-d / 330.0) + .10) * (1 + .36 * le) + .07 * le
    T = ramp([(0, (13, 11, 20)), (.18, (34, 16, 26)), (.34, (92, 28, 32)), (.50, (160, 48, 34)), (.66, (208, 88, 40)), (.84, (232, 150, 66)), (1.02, (246, 206, 128)), (1.2, (252, 232, 180))], np.clip(ar, 0, 1.2))
    o = T3.viste(ctx, F, a, I, (T, np.zeros((H, W), bool), np.zeros((H, W), F32), fx, fy, d), hunde=.65, sombra=(10, 14, 48), luz=(255, 206, 120), k_luz=.22, k_som=.40, centro=(.5, .5))
    pi = (I == 1) & (a > .5)                                                                          # la piel, azul oscura
    t = lum(o['T'])[..., None] / 255
    az = ramp([(0, (6, 8, 22)), (.15, (14, 20, 56)), (.32, (26, 40, 100)), (.52, (56, 78, 146)), (.75, (150, 130, 130)), (1, (250, 214, 160))], np.clip(t[..., 0] * 1.05, 0, 1))
    en = lambda x, y, a_, b_: ((u - x) / a_) ** 2 + ((v - y) / b_) ** 2 < 1
    cara = pi
    ojo = pi & (en(.4583, .654, .024, .024) | en(.5430, .652, .024, .024) | en(.4970, .549, .008, .026) & (F[..., 0] > F[..., 2] * .9) | en(.505, .862, .045, .032) & (F[..., 0] > F[..., 2] * 1.05))
    o['T'] = np.where((cara & ~ojo)[..., None], .72 * az + .28 * o['T'], o['T'])
    return o


# ------------------------------------------------------------------ el valle escondido
def barun(W, H):
    ctx = Ctx(W, H, 1955)
    U = ctx.U
    u, v = ctx.uv()
    F, a, I = T3.trae('f_barun.exr', W, H, 1.0)
    V = S.Vista(W, H, (87.19, 27.74, 3750.0), (87.12, 27.80, 4550.0), 45.4, desv=(.02, .06))
    hay = V.D > 60
    lam = V.lejos(118, 34)
    r = np.random.default_rng(3)
    # el bosque sube hasta donde puede; encima, pasto; encima, roca y nieve
    z = V.z + 420 * (ctx.fbm(9, 4) - .5) + 160 * (ctx.fbm(30, 3) - .5)
    copas = norma(blur(r.standard_normal((H, W), F32), 2.6 * U, 5.0 * U))
    bos = ramp([(0, (18, 30, 28)), (.5, (38, 58, 40)), (1, (104, 112, 58))], np.clip(.20 + .75 * smooth(.35, .95, lam) + .16 * copas, 0, 1))
    pas = ramp([(0, (48, 48, 50)), (.5, (102, 88, 60)), (1, (190, 156, 92))], np.clip(.15 + .85 * lam, 0, 1))
    roc = ramp([(0, (46, 50, 78)), (.5, (104, 98, 116)), (1, (206, 178, 156))], np.clip(.1 + .9 * lam, 0, 1))
    nie = ramp([(0, (104, 118, 160)), (.5, (176, 178, 196)), (1, (248, 232, 204))], np.clip(.1 + .95 * lam, 0, 1))
    C = bos + (pas - bos) * smooth(4050, 4250, z)[..., None]
    C = C + (roc - C) * smooth(4550, 4850, z)[..., None]
    C = C + (nie - C) * (smooth(5050, 5350, z) * smooth(.75, .45, ctx.fbm(26, 4)))[..., None]
    far = np.clip(1 - np.exp(-V.D / 17000.0), 0, .92)
    C = C + (c_(150, 158, 172) - C) * far[..., None]
    lz = np.clip(.32 + .62 * smooth(0, .55, v) + .20 * (ctx.fbm(2.4, 4) - .5) + .16 * smooth(.0, 1, u), 0, 1)
    cie = ramp([(0, (46, 70, 112)), (.35, (84, 112, 146)), (.6, (150, 162, 168)), (.8, (220, 204, 168)), (1, (250, 230, 186))], lz)
    T = np.where(hay[..., None], C, cie)
    # la niebla de la mañana, prendida entre los árboles
    ne = smooth(.42, .72, ctx.fbm(3.2, 5, .5, 2.6)) * smooth(.30, .55, v) * smooth(1.0, .62, v)
    T = T + (c_(206, 204, 194) - T) * (.62 * ne)[..., None]
    a_ = .35 * np.sin(6 * u) - .15 + .5 * (ctx.fbm(3, 2) - .5)
    fx, fy = np.cos(a_).astype(F32), np.sin(a_).astype(F32)
    o = T3.viste(ctx, F, a, I, (T, hay, ne * .8, fx, fy, None), hunde=.35, sombra=(28, 34, 58), luz=(255, 226, 170), k_luz=.20, k_som=.42, centro=(.52, .4))
    o['rumbo'] = np.where(hay & (a < .5) & (z < 4150), -np.pi / 2 + .35 * (ctx.fbm(20, 2) - .5), o['rumbo']).astype(F32)
    return o


# ------------------------------------------------------------------ la montaña entera
def paisaje(W, H):
    return IL.paisaje(W, H)


def montana(W, H):
    lon, lat = polar(290, 18.0)
    V = S.Vista(W, H, (lon, lat, 6900.0), (*CIMA, 7080.0), 27.5, desv=(.0, .05))
    G.SOL, sol0 = (106.0, 9.0), G.SOL
    o = G.pinta(W, H, 1961, V)
    G.SOL = sol0
    ctx, U = o['ctx'], o['ctx'].U
    u, v = ctx.uv()
    cx, cy = o['cima']
    x, y = cx / W, cy / H
    foco = o['roca'] & (np.hypot((u * W - cx) / .34 / W, (v * H - cy) / .60 / H) < 1) | (o['d'] > 0) & (o['d'] < 16)
    c = {0: camino([(x, y), (x + .1, y + .1), (1, .5), (1, .2), (.6, .05), (.3, .05), (0, .2), (0, .5)]), 1: camino([(x, y), (.5, .6), (0, .8), (1, .8)]), 2: camino([(0, .9), (1, .9)]), 3: camino([(0, .9), (1, 1)])}
    claro = .78 * smooth(70, 170, blur(lum(o['T']), 6 * U)) * ~o['roca']
    print('cima', x, y)
    return dict(ctx=ctx, T=o['T'], reg=o['reg'], rumbo=o['rumbo'], planos=o['planos'], firme=o['firme'], caminos=c, foco=foco.astype(F32), fondo=NOCHE, tiza=HUESO, k_tiza=.72, k_hueco=.95, protege=claro)


ALTOS = ('n2', 'n3', 'n4')
if __name__ == '__main__':
    k, q = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '2304'
    W = 1152 if q == 'boceto' else int(q)
    H = W * 9 // 16
    if k in ALTOS:
        W = H * 7 // 10
    e = globals()[k](W, H)
    if q == 'boceto':
        cv2.imwrite(os.path.join(SAL, f'b_{k}.png'), np.clip(e['T'], 0, 255)[..., ::-1].astype(np.uint8))
        sys.exit()
    ctx, T, reg = e.pop('ctx'), e.pop('T'), e.pop('reg')
    ac = {x: e[x] for x in ('protege', 'fondo', 'tiza', 'k_tiza', 'k_hueco') if x in e}
    p = Cuadro(ctx, T, reg, **e)
    cv2.imwrite(os.path.join(SAL, f'c_{k}.png'), p.final()[..., ::-1])
    np.savez(os.path.join(SAL, f'c_{k}.npz'), W=W, H=H, SS=2, U=ctx.U, reg=reg, **{'ac_' + x: np.asarray(v, np.float16 if np.ndim(v) > 1 else F32) for x, v in ac.items()}, **p.R.junta())
