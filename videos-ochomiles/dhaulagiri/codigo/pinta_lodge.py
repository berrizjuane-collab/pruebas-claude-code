"""pinta_lodge.py — del render al cuadro: el comedor del lodge, la copa de cerca y el anfitrión en cada postura.

    python pinta_lodge.py sala            cache/v_lodge.npz: la sala con la botella y la copa, sin nadie
    python pinta_lodge.py media           cache/v_media.npz: a medio camino, aumento 2,6
    python pinta_lodge.py macro           cache/v_macro.npz: el brandy a toda pantalla, con el valle boca abajo
    python pinta_lodge.py mula            cache/v_mula5.npz y v_mula22.npz: la cara y el ojo
    python pinta_lodge.py gente <n> …     salida/lo_<n>_t.npz: las pinceladas del anfitrión, pegadas a su cuerpo
"""
import os
import sys

import cv2
import numpy as np

import fondos as FO
import motor as MO
import piel as PI
from base import F32, blur, lum, mix, smooth

SAL = MO.SALIDA


def objeto(ruta, expo=1.0, sat=1.0):
    """el render entero (con su fondo) en luz de cuadro → T, índice, distancia"""
    C, I, Z = PI.revela.lee(ruta)
    T = PI.revela.tono(C[..., :3], expo)
    l = lum(T)[..., None]
    T = l + (T - l) * sat
    f = smooth(40, 4, lum(T))[..., None]                                       # ni un negro sin fondo
    T = T + (np.array((34, 27, 26), F32) - T) * f * .75
    return T.astype(F32), np.round(I).astype(np.int16), Z


def etiqueta(T, x0=79, y0=642, x1=243, y1=819):
    """la etiqueta de la botella, a mano: una manzana entre dos franjas. El papel ya trae su luz; aquí va la tinta"""
    k = 4
    h, w = (y1 - y0) * k, (x1 - x0) * k
    y, x = np.mgrid[0:h, 0:w].astype(F32) / k
    s = np.repeat(np.clip(T[y0 + 140:y0 + 148, x0:x1].mean(0, keepdims=True), 0, 255), y1 - y0, 0)      # la luz del cristal, a lo ancho: se toma de debajo de la manzana
    s = cv2.GaussianBlur(s, (0, 0), 5)
    cx, cy, r = 57.0, 100.0, 29.0                                                 # la manzana: dos lóbulos y el hoyuelo del rabo
    a = np.arctan2(y - cy, x - cx)
    q = np.hypot((x - cx) * .98, y - cy)
    bo = r * (1.0 + .07 * np.cos(2 * a) - .20 * np.exp(-((a + np.pi / 2) / .34) ** 2) - .08 * np.exp(-((a - np.pi / 2) / .30) ** 2))
    man = smooth(.8, -.8, q - bo)
    rab = smooth(1.0, -1.0, np.abs(x - cx - 5.0 * ((cy - 22 - y) / 22) ** 2) - 1.9) * (y < cy - 20) * (y > cy - 42)
    u, v = (x - cx - 15) * .80 + (y - cy + 37) * .60, -(x - cx - 15) * .60 + (y - cy + 37) * .80
    hoj = smooth(.8, -.8, np.hypot(u / 14.5, v / 5.6) * 6 - 6)
    c = lambda m: cv2.resize(m.astype(F32), None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA)[..., None]
    br = np.exp(-((x - cx + 11) / 8) ** 2 - ((y - cy + 9) / 11) ** 2)
    f = s.copy()
    for m, col in ((man, (176, 46, 38)), (br * man * .55, (232, 128, 104)), (rab, (70, 48, 36)), (hoj, (112, 132, 56))):
        f = mix(f, np.array(col, F32) * (s / 236.0), c(m))
    fr = lambda a_, b_: smooth(a_ - .8, a_ + .8, y) * smooth(b_ + .8, b_ - .8, y)
    for a_, b_ in ((5, 12), (h / k - 13, h / k - 6)):
        f = mix(f, np.array((176, 46, 38), F32) * (s / 236.0), c(fr(a_, b_)))
    T[y0 + 1:y1 - 1, x0 + 1:x1 - 1] = f[1:-1, 1:-1]
    return T


BRILLO = np.array([(1079.2, 656.7), (1100.2, 653.3), (1098.3, 691.9), (1077.5, 691.4)])       # el reflejo de la pared en la copa, en píxeles de la sala


def templa(T, lx=960, ly=540, k=1.0):
    """ese reflejo, del color del brandy: blanco, de cerca parece un papel pegado"""
    P = (BRILLO - (lx, ly)) * k + (960, 540)
    m = np.zeros(T.shape[:2], np.uint8)
    cv2.fillPoly(m, [np.round(P * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    m = blur(cv2.dilate(m, np.ones((3, 3), np.uint8)).astype(F32) / 255, .5 + .10 * k)[..., None] * smooth(120, 190, lum(T))[..., None]
    return T + (T * np.array((.80, .60, .32), F32) - T) * m


def sala():
    T, I, Z = objeto(SAL + 'lo_ofrece.exr')
    Tc, Ic, _ = objeto(SAL + 'lo_cuarto.exr')
    g = cv2.dilate(np.isin(I, (1, 2, 3)).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    vid = cv2.dilate(np.isin(I, (5, 6, 7, 8)).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))).astype(bool)
    g &= ~vid                                                                  # pegado al cristal, el fondo ya es la manga: entre las dos cosas no asoma una raya de luz
    T = np.where(g[..., None], Tc, T)
    J = np.where(g, Ic, I)
    np.savez_compressed(MO.CACHE + 'lodge_i.npz', I=J)
    q = blur((J == 20).astype(F32), .8)[..., None] * smooth(8, 60, T[..., 2:] - T[..., :1])      # el cielo, más de pizarra que de postal
    l = lum(T)[..., None]
    T = T + ((l + (T - l) * .62) * (1.10, 1.06, 1.0) - T) * q
    etiqueta(T)
    T = templa(T)
    H, W = J.shape
    ru = np.zeros((H, W), F32)                                                 # la mesa y el cielo, a lo ancho
    y, x = np.mgrid[0:H, 0:W].astype(F32)
    ru = np.where(J == 12, 1.35 + .25 * np.sin(x / 260 + y / 190), ru)          # el encalado, de arriba abajo
    ru = np.where(J == 11, np.nan, ru)
    ru = np.where((J == 20), .08 * np.sin(x / 150), ru)
    ven, cop = J == 20, np.isin(J, (5, 6, 7, 8))
    foco = cv2.dilate((cop | (ven & (y > 380))).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    firme = np.where(J == 12, 2.4, np.where(J == 13, 1.6, 1.0)).astype(F32)
    R, C = FO.pinta(T, np.full((H, W), 3, np.uint8), ru, 31, base=FO.lienzo(W, H, (40, 31, 30)), foco=foco, firme=firme, punta=((2.3, 32, 9), (1.6, 26, 9)))
    FO.guarda('lodge', R, C)
    np.save(MO.CACHE + 'T_lodge.npy', T.clip(0, 255).astype(np.uint8))


def media():
    """a medio camino entre la copa y la sala: aumento 2,6, con el anfitrión quieto en su gesto"""
    T, I, Z = objeto(SAL + 'lo_media.exr')
    H, W = I.shape
    q = blur((I == 20).astype(F32), .8)[..., None] * smooth(8, 60, T[..., 2:] - T[..., :1])
    l = lum(T)[..., None]
    T = T + ((l + (T - l) * .62) * (1.10, 1.06, 1.0) - T) * q
    T = templa(T, 1090.6, 656.5, 2.6)
    y, x = np.mgrid[0:H, 0:W].astype(F32)
    ru = np.where(I == 12, 1.35 + .25 * np.sin(x / 260 + y / 190), np.where(I == 11, np.nan, 0.0)).astype(F32)
    foco = cv2.dilate(np.isin(I, (1, 5, 6, 7, 8)).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    R, C = FO.pinta(T, np.full((H, W), 3, np.uint8), ru, 35, base=FO.lienzo(W, H, (40, 31, 30)), foco=foco, firme=np.where(I == 12, 2.4, 1.0).astype(F32), punta=((2.3, 32, 9),))
    FO.guarda('media', R, C)


def macro():
    T, I, Z = objeto(SAL + 'lo_macro.exr', 1.12)
    if T.shape[0] != MO.H:
        T, I = cv2.resize(T, (MO.W, MO.H), interpolation=cv2.INTER_CUBIC), cv2.resize(I, (MO.W, MO.H), interpolation=cv2.INTER_NEAREST)
    H, W = I.shape
    T = templa(T, 1138.9, 699.4, 6.4)
    np.save(MO.CACHE + 'T_macro.npy', T.clip(0, 255).astype(np.uint8))
    R, C = FO.pinta(T, np.full((H, W), 3, np.uint8), np.zeros((H, W), F32), 33, base=FO.lienzo(W, H, (46, 28, 16)))
    FO.guarda('macro', R, C)


def mula():
    """la mula, cada vez más cerca: la cara (aumento 5) y el ojo (22). Solo ella: lo que hay detrás es el cuadro de la sala"""
    for n, r, e in (('mula5', 'mu_z5', 1.0), ('mula22', 'mu_z22', 1.12)):
        T, I, Z = objeto(SAL + r + '.exr', e)
        H, W = I.shape
        m = I > 0
        foco = cv2.dilate((I == 4).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))).astype(bool) & m
        R, C = FO.pinta(T, np.full((H, W), 3, np.uint8), None, 37, base=FO.lienzo(W, H, (52, 36, 30)), solo=m, foco=foco)
        FO.guarda(n, R, C)


if __name__ == '__main__':
    q = sys.argv[1]
    if q == 'gente':
        for n in sys.argv[2:]:
            PI.clave(f'{SAL}lo_{n}', cerca=True, sin=(5, 6, 7, 8, 10, 11, 12, 13, 20), cara=1.5, punta=[(2.3, 34, 7.0, .10), (1.55, 26, 5.6, .06), (1.15, 15, 4.2, .04)])
    else:
        dict(sala=sala, media=media, macro=macro, mula=mula)[q]()
