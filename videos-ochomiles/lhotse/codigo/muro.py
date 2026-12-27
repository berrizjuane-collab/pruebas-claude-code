"""muro.py — la roca que no se mueve: se pinta una sola vez, pegada a su relieve, y después solo le cambia la luz.

Una pared repintada en cada clave herviría detrás de la gente. Aquí cada pincelada es siempre la misma; lo que cambia es el color, que se
toma de un render de la pared sola en cada instante clave (la gente no se ve, pero su sombra y sus linternas sí).
"""

import cv2
import numpy as np

import motor as MO
import piel as PI
import revela
from base import F32, Ctx, blur, lum, smooth
from pintor import dibuja, orientacion, pasada

HONDO = np.array((20, 22, 36), F32)


def limpia(C, expo=1.0):
    """el render, a color de cuadro; donde no hay nada, el color del borde más cercano"""
    a = np.clip(C[..., 3], 0, 1)
    T = revela.tono(np.where(a[..., None] > .02, C[..., :3] / np.maximum(a, .02)[..., None], 0), expo)
    _, lab = cv2.distanceTransformWithLabels((~(a > .9)).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(a > .9)
    lut = np.zeros(lab.max() + 1, np.int64)
    lut[lab[ys, xs]] = np.arange(len(ys))
    q = lut[lab]
    return np.where((a > .9)[..., None], T, T[ys[q], xs[q]]).astype(F32), a > .5


def toma_en(T, u, v):
    """el color de T en muchos puntos sueltos"""
    n = len(u)
    a = 4096
    m = -(-n // a)
    f = lambda x: np.pad(x.astype(F32), (0, m * a - n)).reshape(m, a)
    return cv2.remap(T, f(u), f(v), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(m * a, -1)[:n]


def noche(T, k=.80, h=(30, 3), hondo=HONDO):
    """ni un negro sin fondo: la sombra más honda es azul de noche"""
    f = smooth(*h, lum(T))[..., None]
    return T + (np.array(hondo, F32) - T) * f * k


def pinta(exr, cam, V, F, ruta, rumbo=None, manos=((46, 90, None), (25, 74, 16), (13, 60, 15), (7.0, 52, 17), (3.8, 44, 23)), seed=5, expo=1.0, largo=5.5):
    """exr: la pared con luz de estudio, vista por cam (algo más ancha que la de la escena). rumbo: mapa de ángulos, hacia dónde corren las capas"""
    C, I, Z = revela.lee(exr)
    T, m = limpia(C, expo)
    H, W = m.shape
    T = .75 * cv2.pyrMeanShiftFiltering(np.clip(T, 0, 255).astype(np.uint8), 6, 14).astype(F32) + .25 * T
    g = Ctx(W, H, seed)
    reg = np.full((H, W), 5, np.uint8)
    th = orientacion(g, T, reg, rumbo, np.full((H, W), 70.0, F32))
    L = np.repeat(np.repeat(blur(T, 10 * g.U), 2, 0), 2, 1).astype(F32)
    d = g.vnoise(500)
    tr = []
    for k, (w, tol, thr) in [(0, (manos[0][0], 210, None))] * 2 + list(enumerate(manos, 1)):              # las dos primeras, tupidas: que no quede ni una rendija
        p = pasada(g, L, 2, T, reg, th, w, tol, thr, None, cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, largo * (1.15 if k < 3 else .8))
        n = len(p['cnt'])
        u = lambda x, t: np.full(n, x, t)
        z = dict(P=p['P'], ini=np.concatenate([[0], np.cumsum(p['cnt'])[:-1]]).astype(np.int64), cnt=p['cnt'], w0=u(p['w'], F32), w1=u(p['w'], F32), c0=p['col'], c1=p['col'], tipo=u(0, np.uint8), sem=p['sem'],
                 seco=u((.25, .88, .80, .66, .52, .40)[k], F32), masc=u(0, np.int8), fase=u(max(k, 1), np.uint8))
        dibuja(L, z, 0, n, d, 2, g.U)
        tr.append(z)
    a = PI.ancla(tr, cam, V.astype(F32), F.astype(np.int32))
    Q = PI._puntos3(V.astype(F32), F.astype(np.int32), a['tri'], a['bar'])
    c = MO.centro(MO.junta(*tr))
    ix, iy = np.clip(c[:, 0], 0, W - 1).astype(int), np.clip(c[:, 1], 0, H - 1).astype(int)
    a['dc'] = np.clip(a['col'] - T[iy, ix], -26, 26)
    np.savez(ruta, Q=Q, **a)
    print('muro', len(a['w']), 'trazos', [len(z['cnt']) for z in tr])


class Muro:
    def __init__(self, ruta, claves, expo=1.0, tinte=(1, 1, 1), blando=.8, **sombras):
        """claves: [(tiempo, exr de la pared sola)] vistos por la cámara guardada en claves[k][2]"""
        d = np.load(ruta)
        self.d = {k: d[k] for k in d.files}
        self.t = np.array([c[0] for c in claves], float)
        n = len(self.d['w'])
        med = self.d['Q'][:, 2].astype(np.float64)
        self.col = np.empty((len(claves), n, 3), F32)
        for k, (_, exr, cam) in enumerate(claves):
            T, m = limpia(revela.lee(exr)[0], expo)
            T = noche(blur(T, blando), **sombras) * np.array(tinte, F32)
            p = cam.pon(med)
            f = T.shape[1] / cam.W
            u, v = np.clip(p[:, 0] * f, 0, T.shape[1] - 1).astype(F32), np.clip(p[:, 1] * f, 0, T.shape[0] - 1).astype(F32)
            s = np.zeros((n, 3), F32)
            for x, y, w in ((0, 0, .4), (-2, 0, .15), (2, 0, .15), (0, -2, .15), (0, 2, .15)):
                s += w * toma_en(T, u + x, v + y)
            self.col[k] = s

    def color(self, t):
        T = self.t
        if len(T) == 1:
            c = self.col[0]
        else:
            k = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2))
            u = float(np.clip((t - T[k]) / (T[k + 1] - T[k]), 0, 1))
            u = u * u * (3 - 2 * u)
            c = self.col[k] * (1 - u) + self.col[k + 1] * u
        l = lum(c)[:, None]
        return np.clip(c + self.d['dc'] * np.clip(.12 + l / 150, .12, 1.1), 0, 252).astype(F32)

    def en(self, t, cam):
        d = self.d
        n = len(d['w'])
        p = cam.pon(d['Q'].reshape(-1, 3).astype(np.float64)).reshape(n, 5, 3)
        e = d['z0'] / p[:, 2, 2] * (cam.f / float(d['f0']))
        P = p[..., :2] + d['des'] * e[:, None, None]
        c = self.color(t)
        return dict(P=P.reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * 5, cnt=np.full(n, 5, np.int32), w0=(d['w'] * e).astype(F32), w1=(d['w'] * e).astype(F32), c0=c, c1=c, tipo=np.zeros(n, np.uint8),
                    fase=d['niv'], sem=d['sem'], seco=d['seco'], masc=np.zeros(n, np.int8))
