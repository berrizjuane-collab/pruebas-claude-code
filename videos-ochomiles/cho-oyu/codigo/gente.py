"""gente.py — del estudio de una figura (render de Cycles) a sus carriles de pintura. El pincel sigue los pliegues y el contorno, y en la cara y las manos se afina."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'personas'))
import revela
import rio
from base import F32, Ctx, blur, lum, smooth
from pintor import orientacion

ROPA = [(26, 84, None, .70, .9), (15, 70, 13, .56, .8), (8.6, 58, 12, .40, .6), (5.0, 48, 12.5, .26, .45), (3.1, 40, 12.0, .14, .3)]
CARNE = [(3.4, 34, 7.5, .10, .16), (2.1, 25, 5.5, .06, .10), (1.45, 17, 4.2, .04, .08)]


def lee(ruta, expo=1.0, sat=1.10, sombra=(20, 40, 44), k_sombra=.8, planos=True, mas=None):
    """→ T, máscara, índice de pieza, profundidad. Las sombras no son negras: son el verde hondo del fondo"""
    C, I, Z = revela.lee(ruta)
    if mas is not None:                                      # otra luz, sumada: (ruta, cuánta)
        C = C.copy()
        C[..., :3] += mas[1] * revela.lee(mas[0])[0][..., :3]
    a = np.clip(C[..., 3], 0, 1)
    T = revela.tono(np.where(a[..., None] > .02, C[..., :3] / np.maximum(a, .02)[..., None], 0), expo)
    den = a > .93
    _, lab = cv2.distanceTransformWithLabels((~den).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(den)
    lut = np.zeros(lab.max() + 1, np.int64)
    lut[lab[ys, xs]] = np.arange(len(ys))
    q = lut[lab]
    T = np.where(den[..., None], T, T[ys[q], xs[q]]).astype(F32)
    I = np.where(den, I, I[ys[q], xs[q]])
    if planos:                                               # planos de color, como los pondría un pintor
        b = cv2.pyrMeanShiftFiltering(np.clip(T, 0, 255).astype(np.uint8), 5, 12).astype(F32)
        T = .62 * blur(b, .8) + .38 * T
    l = lum(T)[..., None]
    T = l + (T - l) * sat
    f = smooth(52, 4, lum(T))[..., None]
    T = T + (np.array(sombra, F32) - T) * f * k_sombra
    return np.clip(T, 0, 255).astype(F32), a > .5, np.round(I).astype(np.int16), Z


def carriles(T, m, I, diente, seed=5, esc=1.0, ropa=ROPA, carne=CARNE, foco=None, log=None, piel_=(1,), base=None):
    """los carriles de una figura dentro de su silueta"""
    H, W = m.shape
    g = Ctx(W, H, seed)
    g.U = .7401 * esc                                        # los anchos, en píxeles
    l = blur(lum(T), 1.4)
    gy, gx = np.gradient(l)
    mf = blur(m.astype(F32), 2) > .97
    J = [blur(q * mf, 11 * esc) + 2.5 * blur(q * mf, 30 * esc) for q in (gx * gx, gy * gy, gx * gy)]
    ru = (.5 * np.arctan2(2 * J[2], J[0] - J[1]) + np.pi / 2).astype(F32)
    reg = np.full((H, W), 3, np.uint8)
    th = orientacion(g, T, reg, ru, None)
    D = blur(cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5), 2.2 * esc)
    gy, gx = np.gradient(D)
    q = smooth(13 * esc, 5 * esc, D)
    a, b = np.arctan2(gx, -gy), th
    b = np.where(np.cos(a - b) < 0, b + np.pi, b)
    th = np.arctan2(np.sin(a) * q + np.sin(b) * (1 - q), np.cos(a) * q + np.cos(b) * (1 - q)).astype(F32)
    if foco is None:
        c = cv2.morphologyEx(np.isin(I, piel_).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        foco = cv2.dilate(c, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype(bool) & m
    # se parte de lo contrario de cada color: así no queda un rincón (una barba, una nuca) que el pintor dé por pintado
    out, C = [], (np.where(lum(T)[..., None] > 118, 0, 255).astype(F32) * np.ones(3, F32) if base is None else base.copy())
    mm = m.astype(np.uint8)
    for k, (w, tol, thr, seco, cor) in enumerate(list(ropa) + list(carne), 1):
        r = max(1, int(round(.36 * w * esc)))
        den = cv2.erode(mm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(bool)
        if k > len(ropa):
            den = den & foco
        elif w > 9:
            den = den & ~foco                                 # la brocha gorda no pisa la cara
        c = rio.carriles(g, C, T, reg, th, w * esc, tol, thr, 2.0, den, 3.4 if k <= len(ropa) else 2.6, ruido=4.0 if k <= len(ropa) else 2.0)
        if c is None:
            continue
        o = rio.Rio(c['P'], c['cnt'], c['w'], c['col'], c['sem'], k, c['tramo'], seco=seco, corre=cor, brinco=7.0 if k <= len(ropa) else 3.0)
        rio.corre(C, o, 0.0, diente, g.U)
        out.append(o)
        if log:
            log(f'   gente, pasada {k}: {len(o)}')
    return rio.junta(*out), C
