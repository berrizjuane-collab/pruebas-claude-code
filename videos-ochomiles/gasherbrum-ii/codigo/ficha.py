"""ficha.py — la ficha de cartón que cuelga de su cordel, como las que lleva cada carga. Se balancea al paso, se da la vuelta y guarda la cuenta de los días."""
import functools
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw

import fondos as FO
import guion as GU
import letras as LE
import motor as MO
from base import F32, blur, mix, smooth
from capas import SS, U, c_

W, H = 720, 372                                              # px a 1080p
CARTON, CARTON2, TINTA = (214, 203, 180), (176, 160, 132), (30, 31, 38)
COBALTO, COBALTO2 = (44, 72, 164), (28, 48, 122)
OJ = (54, 52)                                                # el ojal


def _cara(tipo, lineas, cuerpo=46, inter=1.30, y0=128):
    """la ficha a 1080p, sin pintar: planos de color, desgaste y letra"""
    r = np.random.default_rng(5 if tipo == 'carton' else 6)
    a, b = (CARTON, CARTON2) if tipo == 'carton' else (COBALTO, COBALTO2)
    im = np.ones((H, W, 3), F32) * c_(*a)
    g = blur(r.standard_normal((H, W), F32), 46)
    im = mix(im, c_(*b), np.clip(.22 + .30 * g / g.std(), 0, .8)[..., None])
    yy, xx = np.mgrid[0:H, 0:W].astype(F32)
    d = np.minimum.reduce([xx, yy, W - 1 - xx, H - 1 - yy])
    im *= (1 - .22 * smooth(30, 0, d))[..., None]
    f = np.full((H, W), 0, F32)
    for q in ((14, 1.6),):                                    # el filete impreso
        f = np.maximum(f, smooth(1.4, .4, np.abs(d - q[0]) - q[1] / 2))
    tin = c_(*TINTA) if tipo == 'carton' else c_(226, 222, 208)
    im = mix(im, tin * (1 if tipo == 'carton' else .9), (f * .55)[..., None])
    # esquinas cortadas, como en una etiqueta de equipaje
    co = np.minimum.reduce([xx + yy - 40, (W - 1 - xx) + yy - 40, xx + (H - 1 - yy) - 26, (W - 1 - xx) + (H - 1 - yy) - 26, d + 2])
    al = smooth(-.8, .8, co)
    hueco = smooth(11.5, 13.0, np.hypot(xx - OJ[0], yy - OJ[1]))
    aro = smooth(23, 21.5, np.hypot(xx - OJ[0], yy - OJ[1])) * hueco
    lu = .5 + .5 * np.cos(np.arctan2(yy - OJ[1], xx - OJ[0]) + 2.3)
    im = mix(im, mix(c_(96, 100, 112), c_(226, 228, 232), lu[..., None]), aro[..., None])
    return im, al * hueco, tin


def _texto(lineas, cuerpo, inter, y0, x0=52):
    A = np.zeros((H, W), F32)
    for j, (est, s, cu) in enumerate(lineas):
        fu, _, ejes, esp, _ = LE.ESTILOS[est]
        al, an, m = LE.linea(s if est == 'frase' else s.upper(), fu, cu, ejes, esp)
        X, Y = x0 - m, y0 + j * inter * cuerpo - 1.25 * cu
        r = cv2.resize(al, (al.shape[1] // LE.K, al.shape[0] // LE.K), interpolation=cv2.INTER_AREA)
        xi, yi = int(round(X)), int(round(Y))
        h, w = min(r.shape[0], H - yi), min(r.shape[1], W - xi)
        A[yi:yi + h, xi:xi + w] = np.maximum(A[yi:yi + h, xi:xi + w], r[:h, :w])
    return A


class Ficha:
    """caras: [(tipo, [(estilo, texto, cuerpo), …], cuándo se da la vuelta y aparece)]"""

    def __init__(self, caras, entra, sale, dias, x=70, y=38):
        self.x, self.y, self.entra, self.sale, self.dias = x, y, entra, sale, dias
        self.ca = []
        for k, (tipo, li, t) in enumerate(caras):
            f = f'{MO.CACHE}ficha_{tipo}.npz'
            im, al, tin = _cara(tipo, li)
            if not os.path.exists(f):
                reg = np.full((H, W), 3, np.uint8)
                R, C = FO.pinta(im, reg, np.full((H, W), .06, F32), seed=9, mano=[(24, 70, None), (12, 50, 9), (6.0, 42, 8), (3.6, 34, 7), (2.2, 28, 6)], log=False)
                np.savez(f, C=np.clip(C, 0, 255).astype(np.uint8))
            C = np.load(f)['C'].astype(F32)
            cu = li[0][2]
            tx = _texto(li, cu, 1.30, 118 if len(li) > 2 else 146, 52)
            self.ca.append((C, np.repeat(np.repeat(al, SS, 0), SS, 1), cv2.resize(tx, (W * SS, H * SS), interpolation=cv2.INTER_CUBIC), tin, t))
        g = np.repeat(np.repeat(MO.grano()[:H, :W], SS, 0), SS, 1)
        self.g = g

    def cara(self, k, t):
        """la cara k con las casillas que ya se han perforado"""
        C, al, tx, tin, _ = self.ca[k]
        C, al = C.copy(), al.copy()
        a = np.clip(tx, 0, 1) * (1 - .22 * smooth(.72, .95, self.g))
        n = sum(t >= d for d in self.dias)
        y, w = 312 * SS, 30 * SS
        for i in range(8):
            x = (68 + i * 82) * SS
            s = slice(int(y - w), int(y + w)), slice(int(x - w), int(x + w))
            yy, xx = np.mgrid[s[0], s[1]].astype(F32)
            d = np.hypot(xx - x, yy - y) / SS
            if i < n:
                al[s] *= smooth(14.5, 16.0, d)
                C[s] *= (1 - .45 * smooth(21, 16, d))[..., None]
            else:
                a[s] = np.maximum(a[s], smooth(1.3, .4, np.abs(d - 17)) * .7)
        C += (tin - C) * (a * .94)[..., None]
        return C, al

    def pon(self, C, t):
        if not self.entra - .02 <= t < self.sale:
            return C
        k = max(i for i, q in enumerate(self.ca) if t >= q[4] or i == 0)
        # la vuelta: gira sobre el cordel
        gi, m = 0.0, k
        for i, q in enumerate(self.ca[1:], 1):
            u = (t - (q[4] - .20)) / .42
            if 0 <= u < 1:
                v = u * u * (3 - 2 * u)
                gi = np.pi * v
                m = i if v > .5 else i - 1
            elif u >= 1:
                gi = gi if u < 1 else .30 * np.exp(-(t - q[4] - .22) * 3.2) * np.sin((t - q[4] - .22) * 11) if t - q[4] < 1.6 else gi
        fx = np.cos(gi) if m == k and gi <= np.pi / 2 else abs(np.cos(gi))
        fx = max(abs(fx), .02)
        # cae, rebota, y se mece al paso
        e = max(t - self.entra, 0)
        cae = -(H + 120) * np.exp(-e * 7.0) * np.cos(e * 11.0)
        s = max(0, t - (self.sale - .30)) / .30
        cae -= (H + 160) * s * s
        an = np.radians(1.5 * np.sin(np.pi * t / GU.PASO + .6) + .5 * np.sin(2 * np.pi * t / GU.PASO) + 5.0 * np.exp(-e * 2.1) * np.sin(e * 6.0))
        im, al = self.cara(m, t)
        if fx < .999:                                          # al darse la vuelta, el cartón se apaga y se enciende
            im = im * (.62 + .38 * fx)
        ox, oy = (self.x + OJ[0]) * SS, (self.y + OJ[1] + cae) * SS
        c, s_ = np.cos(an), np.sin(an)
        # el eje de giro es el centro de la ficha; el del balanceo, el ojal
        cx = W / 2 * SS
        A = np.array([[fx, 0, cx * (1 - fx)], [0, 1, 0], [0, 0, 1]])
        ojx = OJ[0] * SS * fx + cx * (1 - fx)
        B = np.array([[c, -s_, ox + (cx - ojx) * 0 - c * ojx + s_ * OJ[1] * SS], [s_, c, oy - s_ * ojx - c * OJ[1] * SS], [0, 0, 1]])
        M = (B @ A)[:2]
        q = M @ np.array([[0, W * SS, W * SS, 0], [0, 0, H * SS, H * SS], [1, 1, 1, 1]], float)
        x0, x1 = int(max(q[0].min() - 40, 0)), int(min(q[0].max() + 60, C.shape[1]))
        y0, y1 = int(max(q[1].min() - 40, 0)), int(min(q[1].max() + 60, C.shape[0]))
        ox_, oy_ = M @ np.array((OJ[0] * SS, OJ[1] * SS, 1.0))
        if oy_ > 4:                                            # el cordel, del que cuelga
            sube = np.linspace(0, 1, 16)[:, None]
            P = np.array([[ox_ + 26 * SS * np.sin(an * .5), -20.0]]) * sube + np.array([[ox_, oy_ - 4]]) * (1 - sube)
            for dx, w, co in ((3.0, 7.5, (40, 38, 44)), (0, 6.4, (176, 160, 128)), (-1.5, 2.6, (226, 214, 186))):
                R = MO.registro((P / SS + (dx, 0))[None].astype(F32), w, co, np.array([7], np.uint32), .2)
                from pintor import dibuja
                dibuja(C, R, 0, 1, MO.diente(), SS, U)
        if x1 <= x0 or y1 <= y0:
            return C
        N = M.copy()
        N[:, 2] -= (x0, y0)
        t_ = (x1 - x0, y1 - y0)
        a = cv2.warpAffine(al, N, t_, flags=cv2.INTER_AREA if fx < .5 else cv2.INTER_LINEAR)
        i = cv2.warpAffine(im, N, t_, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        d = C[y0:y1, x0:x1]
        so = cv2.GaussianBlur(cv2.warpAffine(al, N + np.array([[0, 0, 9 * SS], [0, 0, 13 * SS]]), t_), (0, 0), 7 * SS)
        d *= (1 - .42 * so * (1 - a))[..., None]
        d += (i - d) * a[..., None]
        return C
