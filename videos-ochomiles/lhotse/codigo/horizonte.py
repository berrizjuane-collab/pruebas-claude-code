"""horizonte.py — lo que se ve desde la cumbre del Lhotse mirando al sureste: el Lhotse Medio y el Shar delante, el Makalu detrás. Relieve real.

    python3 horizonte.py        los cuatro cielos de la aguja, uno debajo de otro

Un cielo por año. Las sierras son las mismas; la luz, la bruma y las nubes, no: esas son del pincel.
"""
import os
import sys

import cv2
import numpy as np

import motor as MO
import mundo as MU
import relieve as R
import superficie as S
from base import F32, Ctx, mix, smooth

c_ = MO.c_
W2, H2, HF = 2720, 1560, 59.0
AZ0 = 116.0                                                                              # hacia dónde mira el eje −z de la escena
OJO = dict(giro=12.0, sube=4.2)                                                          # el centro del panorama, respecto a ese eje

#            sol (acimut, altura); cielo por alturas sobre el horizonte (grados → color); nieve y roca (sombra, luz); bruma (color, metros); nubes
AÑOS = [
    dict(sol=(240, 28), cielo=((-2, (206, 176, 146)), (1.5, (190, 176, 166)), (6, (112, 134, 166)), (13, (56, 82, 132)), (22, (28, 46, 96))), nieve=((66, 82, 124), (246, 214, 170)), roca=((40, 42, 60), (164, 124, 88)), bruma=((150, 152, 170), 36000), nube=.0),
    dict(sol=(195, 50), cielo=((-2, (176, 192, 208)), (2, (134, 162, 198)), (7, (66, 98, 152)), (14, (30, 54, 108)), (22, (16, 30, 72))), nieve=((84, 104, 148), (240, 240, 236)), roca=((44, 48, 66), (142, 128, 116)), bruma=((140, 164, 196), 34000), nube=.35),
    dict(sol=(236, 5), cielo=((-2, (92, 90, 126)), (.8, (122, 98, 128)), (4, (206, 124, 112)), (8, (140, 90, 122)), (14, (62, 54, 100)), (22, (24, 26, 64))), nieve=((58, 60, 104), (255, 164, 104)), roca=((34, 32, 54), (196, 104, 66)), bruma=((104, 92, 126), 34000), nube=.0),
    dict(sol=(238, 44), cielo=((-2, (228, 222, 208)), (2, (196, 208, 214)), (7, (112, 146, 184)), (14, (62, 98, 152)), (22, (40, 70, 126))), nieve=((104, 122, 160), (252, 246, 230)), roca=((58, 60, 76), (166, 146, 126)), bruma=((186, 200, 212), 24000), nube=1.0),
]


def ojo():
    """el ojo del panorama, en ejes del mapa"""
    x, y = R.utm(S.CUMBRE[1], S.CUMBRE[0])
    z = S.CUMBRE[2] + 4.0
    a, e = np.radians(AZ0 + OJO['giro']), np.radians(OJO['sube'])
    return MU.Ojo(W2, H2, (x, y, z), (x + np.sin(a) * 3000, y + np.cos(a) * 3000, z + 3000 * np.tan(e)), HF)


def objetivo(k, seed=60):
    """el cuadro del año k, nítido, y qué hay en cada punto (0 cielo, 1 nube, 2 montaña)"""
    f = MO.CACHE + 'horizonte_z.npz'
    o = ojo()
    if not os.path.exists(f):
        lo, la = R.geo(o.o[0], o.o[1])
        p = o.o + o.M[:, 2] * 3000
        lo2, la2 = R.geo(p[0], p[1])
        v = S.Vista(W2 // 2, H2 // 2, (lo, la, o.o[2]), (lo2, la2, p[2]), HF, dmax=130000)
        L = []
        for q in AÑOS:
            l = S.luz(S.malla_viva(), *q['sol'])
            n = v.muestra(l['lam'] * (1 - .95 * l['sh']), -1)
            L.append(np.where(n >= 0, n, v.lejos(*q['sol'])))
        g = R.malla_viva()
        gy, gx = np.gradient(g, R.PASO)
        u, w = ((v.x - R.X0) / R.PASO - .5).astype(F32), ((R.Y1 - v.y) / R.PASO - .5).astype(F32)
        pe = cv2.remap(np.hypot(gx, gy).astype(F32), u, w, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        np.savez(f, D=v.D, z=v.z, L=np.array(L, F32), pe=pe, e=np.degrees(np.arcsin(np.clip(v.ray[..., 2], -1, 1))).astype(F32), ca=v.caida())
    d = np.load(f)
    D, z, l, pe, e = d['D'], d['z'], d['L'][k], d['pe'], d['e']
    A = AÑOS[k]
    h, w = D.shape
    g = Ctx(w, h, seed + k)
    x = np.array([q[0] for q in A['cielo']], float)
    c = np.array([q[1] for q in A['cielo']], float)
    onda = e + 1.6 * (g.fbm(1.6, 3) - .5) * smooth(0, 6, e)
    T = np.stack([np.interp(onda, x, c[:, i]) for i in range(3)], -1).astype(F32)
    if k == 1:                                                                           # cirros peinados por el viento
        rr = np.random.default_rng(12)
        s = sum(a * (lambda b: b / b.std())(cv2.GaussianBlur(rr.standard_normal((h, w)).astype(F32), (0, 0), sigmaX=x_, sigmaY=y_)) for a, x_, y_ in ((.7, 210, 17), (.6, 130, 5), (.35, 60, 2)))
        s = cv2.warpAffine(s, cv2.getRotationMatrix2D((w / 2, h / 2), 9, 1.25), (w, h), borderMode=cv2.BORDER_REFLECT)
        T = T + (c_(206, 216, 230) - T) * (.50 * smooth(.35, 1.9, s) * smooth(1.0, 4, e) * smooth(17, 9, e))[..., None]
    T = T * (.93 + .14 * g.fbm(3.0, 4))[..., None]
    reg = np.zeros((h, w), np.uint8)
    m = D > 0
    lit = smooth(.10, .72, l)
    if k == 2:
        lit = smooth(.02, .16, l) * smooth(5900, 7300, z)                                  # a esta hora el sol solo toca lo alto
    ro = smooth(.95, 1.55, pe + .5 * (g.fbm(60, 3) - .5)) * smooth(7600, 5600, z - 900 * (D < 3000)) * .8
    ro = np.maximum(ro, smooth(1.35, 2.0, pe + .4 * (g.fbm(90, 2) - .5)) * .75)
    ce = m & (D < 3000)                                                                  # el Lhotse Medio, a un kilómetro: un diente de roca con la nieve agarrada en las repisas
    if ce.any():
        yy, xx = np.mgrid[0:h, 0:w].astype(F32)
        q = np.random.default_rng(8).random(900)                                          # los estratos, inclinados: cada uno guarda la nieve que puede
        s = (yy + .34 * xx) * .20 + 2.6 * (g.fbm(14, 3) - .5) + 40
        q = q[s.astype(int)] + (q[s.astype(int) + 1] - q[s.astype(int)]) * smooth(0, 1, s % 1)
        ro = np.where(ce, .95 * smooth(.30, .44, .62 * q + .38 * g.fbm(60, 3) + .14 * (1 - lit)), ro)
    n = mix(c_(*A['nieve'][0]), c_(*A['nieve'][1]), lit[..., None])
    r = mix(c_(*A['roca'][0]), c_(*A['roca'][1]), lit[..., None])
    M = n + (r - n) * ro[..., None]
    M = M * (.90 + .20 * g.fbm(50, 3))[..., None]
    q = (1 - np.exp(-(D / A['bruma'][1]) ** 1.1)) * (1 - .35 * smooth(6200, 8200, z))
    M = M + (c_(*A['bruma'][0]) - M) * q[..., None]
    T = np.where(m[..., None], M, T)
    reg[m] = 2
    if A['nube'] >= 1:                                                                   # mar de nubes de antes del monzón: tapa los valles, no las cumbres
        a = smooth(5900, 5350, z + 900 * (g.fbm(7, 4) - .5)) * m * smooth(2500, 6000, D)
        b = g.fbm(26, 4)
        nu = mix(c_(150, 166, 194), c_(250, 244, 230), smooth(.30, .66, b)[..., None])
        T = T + (nu - T) * a[..., None]
        reg[a > .5] = 1
    return T.astype(F32), reg, d['ca']


def pinta(k):
    """→ pinceladas del año k clavadas en su dirección (mundo.cielo)"""
    f = f'{MO.CACHE}horizonte_{k}.npz'
    if not os.path.exists(f):
        T, reg, ca = objetivo(k)
        T = cv2.resize(T, (W2, H2), interpolation=cv2.INTER_LINEAR)
        reg = cv2.resize(reg, (W2, H2), interpolation=cv2.INTER_NEAREST)
        ca = cv2.resize(np.nan_to_num(ca, nan=9), (W2, H2), interpolation=cv2.INTER_NEAREST)
        ru = np.where((reg == 2) & (ca < 8), ca, np.nan).astype(F32)
        np.savez(f, **MU.cielo(ojo(), T, [(50, 84, None), (26, 66, 5.0), (14, 56, 7.5), (8, 48, 11), (4.4, 42, 14)], seed=70 + k, reg=reg, rumbo=ru, solo=(4, cv2.dilate((reg > 0).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0)))
    d = np.load(f)
    return {q: d[q] if d[q].ndim else float(d[q]) for q in d.files}


class Camara:
    """una cámara de la escena, vista desde el mapa: solo cuentan los giros, porque todo esto está muy lejos"""

    BAJA = 2.2                                                                           # el ojo se inclina un poco menos de lo que pide la figura: así las sierras entran en el cuadro

    def __init__(self, cam):
        a = np.radians(AZ0)
        r, d = np.array((np.cos(a), -np.sin(a), 0)), np.array((np.sin(a), np.cos(a), 0))             # la derecha y el fondo de la escena, en ejes del mapa
        E = np.stack([r, np.array((0, 0, 1.0)), -d], 1)                                               # columnas: x, y, z de la escena
        b = np.radians(self.BAJA)
        G = np.array(((1, 0, 0), (0, np.cos(b), np.sin(b)), (0, -np.sin(b), np.cos(b))))
        self.M, self.f, self.cx, self.cy, self.W, self.H = E @ G @ cam.M, cam.f, cam.cx, cam.cy, cam.W, cam.H


if __name__ == '__main__':
    import time
    from raster import CamaraB
    fi = []
    for k in [int(x) for x in sys.argv[1:]] or range(4):
        t = time.time()
        r = pinta(k)
        cam = CamaraB(MO.W, MO.H, (-.30, 1.05, 2.62), (.16, 1.27, 0), 46)
        q = MU.pon_cielo(Camara(cam), r)
        C = np.ones((MO.H * 2, MO.W * 2, 3), F32) * c_(30, 32, 46)
        from pintor import dibuja
        dibuja(C, q, 0, len(q['cnt']), MO.diente(), 2, MO.U)
        im = MO.acaba(MO.reduce2(C))
        fi.append(cv2.resize(np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
        print(k, len(q['cnt']), f'{time.time() - t:.0f} s', flush=True)
    fi += [fi[0] * 0] * (-len(fi) % 2)
    cv2.imwrite(os.environ.get('LHOTSE_VER', MO.SALIDA) + '/horizonte.jpg', np.vstack([np.hstack(fi[i:i + 2]) for i in range(0, len(fi), 2)]), [1, 90])
