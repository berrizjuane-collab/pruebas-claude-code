"""fondos_cuadro.py — pinta el fondo de cada escena y guarda sus trazos en orden: python3 fondos_cuadro.py cruce"""
import sys

import cv2
import numpy as np

import fondos as FO
import motor as MO
import piel
from base import F32, Ctx, blur, lum, mix, smooth
from cuadro import Cuadro, guarda

W, H = MO.W, MO.H
c_ = FO.c_


def suelo(ruta, luz, sombra, expo=1.0, clave=None, tono_=(1.0, 1.0, 1.0)):
    """la nieve de primer término: el modelado viene del render; el color, de la paleta (sombra → luz)"""
    import revela
    C, I, Z = revela.lee(ruta)
    a = C[..., 3] > .5
    l = lum(C[..., :3])
    lo, hi = np.percentile(l[a], (2, 98)) if clave is None else clave
    q = np.clip((l - lo) / (hi - lo), 0, 1) ** .8
    q = np.clip(.5 + (q - .5) * 1.15, 0, 1)
    T = np.zeros(l.shape + (3,), F32)
    ts = np.linspace(0, 1, len(sombra) if isinstance(sombra[0], tuple) else 2)
    return mix(c_(*sombra), c_(*luz), q[..., None]).astype(F32), a, Z


def cruce():
    T, reg, ru = FO.cruce(W, H)
    G, a, Z = suelo(MO.SALIDA + 'cruce_suelo.exr', (255, 219, 188), (68, 98, 160))
    g = Ctx(W, H, 31)
    G = G * (1 + .10 * (g.fbm(4, 4, .5, 2.2) - .5) * 2)[..., None]
    T = np.where(a[..., None], G, T)
    reg = np.where(a, 5, reg).astype(np.uint8)
    ru = np.where(a, -.20 + .25 * (g.fbm(3, 2) - .5), ru)
    planos = np.where(a, 2, np.where(reg == 4, 1, 0)).astype(np.uint8)
    return T, reg, ru, planos, {}


def cima57():
    T, reg, ru = FO.cima57(W, H)
    return T, reg, ru, (reg == 4).astype(np.uint8), {}


def cima84():
    T, reg, ru = FO.cima84(W, H)
    return T, reg, ru, (reg == 4).astype(np.uint8), {}


def vuelo22():
    T, reg, ru = FO.vuelo22(W, H)
    return T, reg, ru, (reg == 4).astype(np.uint8), {}


def mapa_arista():
    """para cada píxel del cuadro de la arista: a cuántos metros del Rocky Summit está (s), a cuánto del filo (t) y a qué altura (y)"""
    import os
    f = MO.CACHE + 'arista_mapa.npz'
    if os.path.exists(f):
        z = np.load(f)
        return z['s'], z['t'], z['y'], z['hay']
    import arista as AR
    import raster as RA
    x, y, z, F = AR.malla_polar(1500, 1300)
    V = np.stack([x, y, z], -1).reshape(-1, 3)
    F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    cam = RA.CamaraB(W, H, **AR.CAM)
    Z, T = RA.traza(cam, V, F)
    ij = np.stack(np.nonzero(T >= 0), -1)
    t, b = RA.baricentros(cam, V, F, T, ij)
    p = (V[F[t]] * b[..., None]).sum(1)
    q = AR._cerca(p[:, 0], p[:, 2])
    o = [np.zeros((H, W), F32) for _ in range(3)]
    for a, v in zip(o, (*q, p[:, 1])):
        a[ij[:, 0], ij[:, 1]] = v
    np.savez(f, s=o[0], t=o[1], y=o[2], hay=T >= 0)
    return (*o, T >= 0)


def _doble(*pares):
    """mezcla rumbos sin que se anulen: (ángulo, peso)…"""
    x = sum(w * np.cos(2 * a) for a, w in pares)
    y = sum(w * np.sin(2 * a) for a, w in pares)
    return (.5 * np.arctan2(y, x)).astype(F32)


def _arista(cual, nieve, roca, hon):
    import revela
    from base import ramp
    T, reg, ru = getattr(FO, 'arista' + cual)(W, H)
    s, t, y, hay = mapa_arista()
    C, I, Z = revela.lee(MO.SALIDA + f'arista{cual}_suelo.exr')
    a = C[..., 3] > .5
    ro = (np.round(I) == 21) & a
    l = lum(C[..., :3])
    lo, hi = np.percentile(l[a & ~ro], (1.0, 99.0))
    q = np.clip((l - lo) / (hi - lo), 0, 1)
    import arista as AR
    lejos = smooth(40, 90, s)
    q = q + a * (.16 * AR.ruido_(s, np.abs(t) * .07, .30, 61, 3) + .09 * AR.ruido_(s, np.abs(t) * .12, 1.1, 62, 3)).astype(F32) * lejos      # estrías de la nieve colgada
    g = Ctx(W, H, 31)
    q = q + .07 * (g.fbm(4, 4, .5, 2.2) - .5) * 2
    N = ramp(nieve, np.clip(q, 0, 1))
    lr = np.clip(l / np.percentile(l[ro], 97), 0, 1) if ro.any() else l
    R = mix(c_(*roca[0]), c_(*roca[1]), lr[..., None]) * (.85 + .3 * g.fbm(50, 3))[..., None]
    G = np.where(ro[..., None], R, N)
    ha = (smooth(60, 300, s) * hon[1])[..., None]                              # el aire entre él y la cima
    G = mix(G, c_(*hon[0]), ha)
    T = np.where(a[..., None], G, T).astype(F32)
    reg = np.where(a, 5, reg).astype(np.uint8)
    # el pincel va con el filo; en las paredes, cae
    bs, bt = blur(s, 2.5), blur(t, 2.5)
    sy, sx = np.gradient(bs)
    ty, tx = np.gradient(bt)
    filo, cae = np.arctan2(tx, -ty), np.arctan2(sx, -sy)
    k = np.where(t > 0, smooth(5, 15, t) * smooth(12, 45, s), smooth(-1.0, -4.0, t) * smooth(20, 50, s))
    th = _doble((filo, 1 - k), (cae, k)) + .22 * (g.fbm(5, 2) - .5)
    x2, y2 = blur(np.cos(2 * th) * a, 5), blur(np.sin(2 * th) * a, 5)
    ru = np.where(a, .5 * np.arctan2(y2, x2), ru)
    planos = np.where(a, 2, np.where(reg == 4, 1, 0)).astype(np.uint8)
    return T, reg, ru.astype(F32), planos, {}


def arista88():
    return _arista('88', [(0, (72, 96, 130)), (.45, (132, 156, 180)), (.8, (190, 206, 219)), (1, (222, 231, 237))], ((42, 52, 72), (98, 110, 128)), ((150, 170, 188), .42))


def arista13():
    return _arista('13', [(0, (54, 66, 128)), (.28, (92, 84, 146)), (.50, (198, 112, 100)), (.72, (240, 150, 100)), (.90, (255, 192, 138)), (1, (255, 220, 178))], ((50, 36, 58), (186, 98, 66)), ((214, 142, 132), .20))


if __name__ == '__main__':
    nom = sys.argv[1]
    T, reg, ru, pl, k = globals()[nom]()
    guarda(MO.SALIDA + f'T_{nom}.jpg', T)
    ctx = Ctx(W, H, 5)
    q = Cuadro(ctx, T, reg, ru, pl, pasadas=k.pop('pasadas', MO.MANO), **k)
    q.guarda(MO.CACHE + f'cuadro_{nom}.npz')
    np.save(MO.CACHE + f'reg_{nom}.npy', reg)
    guarda(MO.SALIDA + f'cuadro_{nom}.jpg', MO.acaba(q.limpio()))
    np.save(MO.CACHE + f'T_{nom}.npy', T.astype(np.float16))
