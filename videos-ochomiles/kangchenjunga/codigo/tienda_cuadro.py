"""tienda_cuadro.py — 1905, al caer la noche: la cara suroeste del Kangchenjunga de verdad y, delante, la tienda encendida.

    python3 tienda_cuadro.py SALIDA.jpg [segundo] [ancho]
"""
import os
import sys

import cv2
import numpy as np

import superficie as S
from alud import Alud
from base import F32, Ctx, blur, lum, mix, ramp, smooth
from cuadro import camino
from danza_fondo import LENTE, MIRA, OJO, rayos
from montes import nubes
from paisajes import LEJANO, MONTANA, material

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, 'figura'))
from revela import lee, tono

c_ = lambda *q: np.array(q, F32)
CAR = os.path.join(AQUI, '..', 'cache', 'exr', 'tienda')
SITIO, GIRO, AN, AL = np.array((0, 1.35, -.32)), np.radians(21), 1.12, 1.72
BAJADA = [(1.04, .165), (.93, .245), (.845, .335), (.765, .415), (.69, .475), (.60, .52), (.50, .55)]
CUATRO = [(.862, .322), (.808, .377), (.752, .428), (.695, .474)]                     # Pache y los tres porteadores
GOLPES = (36.8, 37.6, 38.4, 39.2)


def escena(W, H):
    """todo lo que no se mueve → dict"""
    ctx = Ctx(W, H, 1905)
    u, v = ctx.uv()
    V = S.Vista(W, H, (88.1185, 27.6850, 6300), (88.1350, 27.7000, 7050), 58.7, desv=(-.02, -.03))
    hay = V.D > 0
    C, lit, ro, _ = material(ctx, V, 238, 13, ((40, 48, 92), (128, 116, 150)), ((14, 16, 34), (58, 50, 66)), ((14, 18, 30), (32, 34, 44)), (.12, .85), roca_u=(1.05, 1.4), mota=.25, veta=.32)
    k = np.clip(1 - np.exp(-np.maximum(V.D - 900, 0) / 6500), 0, .75)
    C = C + (c_(58, 60, 104) - C) * k[..., None]
    T = ramp([(0, (14, 17, 40)), (.5, (34, 36, 76)), (.85, (86, 70, 106)), (1, (132, 96, 112))], np.clip(v / .36, 0, 1) + .08 * (ctx.fbm(2.4, 4, sx=.5, sy=2) - .5))
    l = lum(C)[..., None]
    C = (l + (C - l) * 1.15) * (.74 - .20 * smooth(.30, .0, u) - .14 * smooth(.45, .75, v))[..., None]
    T = np.where(hay[..., None], C, T)
    # la bruma del circo, detrás de la tienda: separa lo cerca de lo lejos
    br = smooth(.46, .74, v + .10 * (ctx.fbm(3, 4, sx=.4, sy=2.2) - .5)) * (.35 + .65 * ctx.fbm(3.4, 4, sx=.35, sy=2.4))
    T = mix(T, c_(66, 66, 112), (.95 * np.clip(br * 1.25, 0, 1))[..., None])
    Q = {}
    for n in ('lampara', 'noche'):
        c, i, z = (np.asarray(q, F32) for q in lee(os.path.join(CAR, n + '.exr')))
        Q[n] = cv2.resize(c, (W, H), interpolation=cv2.INTER_AREA)
        i = cv2.resize(np.round(i), (W, H), interpolation=cv2.INTER_NEAREST)
        Q['z'] = cv2.resize(z, (W, H), interpolation=cv2.INTER_NEAREST)
    a = np.clip(Q['noche'][..., 3], 0, 1)
    # en el filo de la nieve el índice se promedia y parece otra cosa: una raya. Es nieve
    nn, top = i == 6, np.argmax(i == 6, 0)
    cuerpo = cv2.morphologyEx(((i > 0) & (i < 6)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)) > 0
    filo = (np.abs(np.arange(H)[:, None] - top[None]) <= max(3, H // 300)) & ~cv2.dilate(cuerpo.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & nn.any(0)[None]
    i, a = np.where(filo, 6, i), np.where(filo, 0, a)
    # la nieve de cerca se pierde en la ladera, sin raya
    su = (i == 6) & (a > .5)
    fun = np.where(i == 6, a * smooth(11.5, 5.0, Q['z'] + 3.0 * (ctx.fbm(6, 3, sx=.4) - .5)), a)
    # la sombra del hombre sentado, en el plano de la puerta
    R = np.array([[np.cos(GIRO), np.sin(GIRO), 0], [-np.sin(GIRO), np.cos(GIRO), 0], [0, 0, 1]])
    r, o = rayos(W, H) @ R.T, (OJO - SITIO) @ R.T
    t = -o[1] / np.where(np.abs(r[..., 1]) < 1e-6, 1e-6, r[..., 1])
    x, zz = o[0] + r[..., 0] * t, o[2] + r[..., 2] * t
    puerta = (np.abs(x) < AN * (1 - zz / AL) + .02) & (zz > -.05) & (i == 1)
    hom = cv2.imread(os.path.join(CAR, 'hombre.png'), 0).astype(F32) / 255
    som = cv2.remap(hom, ((x - .01) / .005 + 260).astype(F32), (372 - zz / .005).astype(F32), cv2.INTER_LINEAR) * puerta
    cos_ = (np.abs(x) < .016 + .010 * smooth(1.3, .2, zz)) & puerta & (zz < 1.34) & (zz > .02)
    return dict(ctx=ctx, V=V, T=T, a=fun, idx=i, Q=Q, som=blur(som, .8), costura=blur(cos_.astype(F32), .7), su=su, hay=hay, z=Q['z'], u=u, v=v)


def cuadro(e, luz=1.0, costura=1.0, alud=None, noche=1.0):
    """→ el objetivo, con la lámpara a la potencia pedida. alud: (luz, alfa, altura) ya a tamaño"""
    H, W = e['a'].shape
    T, Q = e['T'], e['Q']
    if alud is not None:
        L, A, B = alud
        n = ramp([(0, (38, 42, 86)), (.4, (78, 82, 134)), (.75, (146, 138, 178)), (1, (212, 192, 198))], np.clip(L * 1.0 + .12 * B, 0, 1))
        T = mix(T, c_(96, 96, 142), (.42 * blur(A, .030 * W) * smooth(.62, .50, e['v']))[..., None])      # el polvo que se queda en el aire
        T = mix(T, n, A[..., None])
    q = Q['lampara'][..., :3] * (1 - .90 * e['som'])[..., None] * luz
    C = Q['noche'][..., :3] * c_(.30, .30, .38) * noche + q * 1.35
    al = np.maximum(Q['noche'][..., 3], 1e-3)[..., None]
    F = tono(C / al, 1.0)
    nie = e['su'][..., None]
    F = np.where(nie, F * .92 + c_(4, 2, 0), F)
    T = mix(T, F, e['a'][..., None])
    if alud is not None:                                                             # la bruma que deja llega hasta la tienda, por detrás
        pass
    co = e['costura'][..., None] * costura
    T = T + (c_(255, 226, 150) - T) * co
    return np.clip(T, 0, 255)


def regiones(e):
    H, W = e['a'].shape
    V, u, v = e['V'], e['u'], e['v']
    reg = np.zeros((H, W), np.uint8)
    reg[e['hay']] = MONTANA
    reg[e['a'] > .5] = 3
    tie = (e['idx'] > 0) & (e['idx'] < 3)
    reg[tie] = 5
    ru = np.where(e['a'] > .5, np.where(tie, np.nan, -.03 + .12 * np.sin(4 * u)), V.caida()).astype(F32)
    pl = np.zeros((H, W), np.uint8)
    pl[e['hay']] = 1
    pl[e['a'] > .5] = 2
    pl[tie] = 3
    return reg, ru, pl, tie


def alud_en(W, H):
    return Alud(BAJADA, [(-.02, 33.2), (.0, 33.5), (.30, 35.2), (.42, 36.3)] + [(x, t) for x, t in zip(_fracciones(), GOLPES)] + [(.93, 39.9), (.97, 41)], W, H)


def _fracciones():
    p = np.array(BAJADA)
    d = np.r_[0, np.cumsum(np.hypot(*(np.diff(p, axis=0) * (16 / 9, 1)).T))] / np.hypot(*(np.diff(p, axis=0) * (16 / 9, 1)).T).sum()
    s = np.linspace(0, 1, 2000)
    q = np.stack([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], -1)
    return [float(s[np.hypot((q[:, 0] - x) * 16 / 9, q[:, 1] - y).argmin()]) for x, y in CUATRO]


if __name__ == '__main__':
    W = int(sys.argv[3]) if len(sys.argv) > 3 else 1920
    H = W * 9 // 16
    e = escena(W, H)
    t = float(sys.argv[2]) if len(sys.argv) > 2 else 33
    al = alud_en(W, H)
    f = lambda q: cv2.resize(q, (W, H), interpolation=cv2.INTER_CUBIC)
    T = cuadro(e, 1, 1, [f(q) for q in al.en(t)] if t > 33.3 else None)
    for (x, y), g in zip(CUATRO, GOLPES):
        if t < g:
            cv2.line(T, (int(x * W), int(y * H)), (int(x * W), int(y * H - .017 * H)), (14, 14, 26), max(1, int(.004 * W)), cv2.LINE_AA)
    cv2.imwrite(sys.argv[1], T[..., ::-1])
