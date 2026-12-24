"""motor.py — lo que hace falta para vivir dentro de un trazo: cuadros que se pintan solos, una cámara, y pinceladas que se mueven.

Pieza          un cuadro de cuadros.py, a medio pintar o terminado, puesto en un sitio del trazo
Pieza.toma     cómo se ve desde la cámara; lo que está vivo se mueve con un campo suave que arrastra las pinceladas ya dadas
vuela          pinceladas sueltas que cruzan el aire (nieve, humo)
arrastra       el desenfoque de una cámara que corre
"""
import os
import pickle

import cv2
import numpy as np
from PIL import Image

from acabado import Acabado
from base import F32, Ctx, blur, smooth
from cuadro import lienzo
from pintor import PINCEL, Registro, dibuja

AQUI = os.path.dirname(os.path.abspath(__file__))
SAL, CA = os.path.join(AQUI, '..', 'salida'), os.path.join(AQUI, '..', 'cache')
W, H, K = 1920, 1080, 8
_J, _I = np.meshgrid(np.arange(W, dtype=F32) + .5 - W / 2, np.arange(H, dtype=F32) + .5 - H / 2)


def ritmo(x):
    """la mano arranca decidida, corre, y da despacio los últimos toques"""
    x = min(max(x, 0.0), 1.0)
    return float(0.55 * smooth(0, 1, x) + 0.45 * (1 - (1 - x) ** 2.4))


def carga(nombre):
    z = np.load(os.path.join(SAL, f'c_{nombre}.npz'))
    R = {k: z[k] for k in ('P', 'ini', 'cnt', 'w0', 'w1', 'c0', 'c1', 'tipo', 'fase', 'sem', 'seco', 'masc')}
    return z, R


def acabado(nombre):
    """los campos del acabado cuestan veinte segundos: se guardan"""
    f, o = os.path.join(CA, f'ac_{nombre}.pkl'), os.path.join(SAL, f'c_{nombre}.npz')
    if os.path.exists(f) and os.path.getmtime(f) > os.path.getmtime(o):
        return pickle.load(open(f, 'rb'))
    z = np.load(o)
    w, h = int(z['W']), int(z['H'])
    g = Ctx(2 * w, 2 * h, 7)
    k = {q[3:]: z[q] for q in z.files if q.startswith('ac_')}
    k = {q: (float(v) if v.ndim == 0 else v.astype(F32)) for q, v in k.items()}
    if 'protege' in k:
        k['protege'] = cv2.resize(k['protege'], (g.W, g.H))
    a = Acabado(g, cv2.resize(z['reg'], (g.W, g.H), interpolation=cv2.INTER_NEAREST), **k).reducido(2)
    pickle.dump(a, open(f + f'.{os.getpid()}', 'wb'), 4)
    os.replace(f + f'.{os.getpid()}', f)
    return a


def reduce_(C, w, h):
    return np.clip(np.stack([np.asarray(Image.fromarray(C[..., i], 'F').resize((w, h), Image.LANCZOS)) for i in range(3)], -1), 0, 255)


class Pieza:
    """entra, sale: cuándo empieza y acaba de pintarse. (cx, cy): dónde está su centro en el trazo; e: a qué tamaño"""

    def __init__(self, nombre, cx, cy, e=1.0, entra=None, sale=None, par=0.08, fuera=(16, 16, 24), desde=0.0):
        self.nombre, self.cx, self.cy, self.e, self.entra, self.sale, self.par, self.fuera, self.desde = nombre, cx, cy, e, entra, sale, par, fuera, desde
        self.C = self.im = self.fin = None

    def _abre(self):
        z, R = carga(self.nombre)
        self.R, self.w, self.h, self.SS, self.U = R, int(z['W']), int(z['H']), int(z['SS']), float(z['U'])
        self.ac, self.i, self.n = acabado(self.nombre), 0, len(R['cnt'])
        self.C = np.repeat(np.repeat(lienzo(self.w, self.h), self.SS, 0), self.SS, 1).astype(F32)
        c = R['w0'] ** 1.15
        self.t = np.cumsum(c) / c.sum()

    def terminado(self):
        if self.fin is None:
            self.fin = cv2.imread(os.path.join(SAL, f'c_{self.nombre}.png'))[..., ::-1].astype(F32)
            self.h, self.w = self.fin.shape[:2]
            if self.e < .8:                                                     # si se va a ver pequeño, se encoge bien una sola vez
                self.fin = cv2.resize(self.fin, None, fx=self.e, fy=self.e, interpolation=cv2.INTER_AREA)
        return self.fin

    def imagen(self, t):
        """el cuadro tal como está a esta hora"""
        if self.entra is None or t >= self.sale:
            self.C = self.im = None
            return self.terminado()
        if self.C is None:
            self._abre()
        x = (t - self.entra) / (self.sale - self.entra)
        q = self.desde + (1 - self.desde) * ritmo(x)
        n = int(np.searchsorted(self.t, q)) if q < 1 else self.n
        if n > self.i or self.im is None:
            if n > self.i:
                dibuja(self.C, self.R, self.i, n, self.ac.diente, self.SS, self.U)
                self.i = n
            f = float(smooth(.30, 1.0, x))
            a = self.ac.aplica(reduce_(self.C, self.w, self.h), f, f, f, (f, f, f), f, f, f)
            self.im = cv2.resize(a, None, fx=self.e, fy=self.e, interpolation=cv2.INTER_AREA) if self.e < .8 else a
        return self.im

    def a_mapa(self, cam):
        """de cada píxel de la pantalla a su punto en el cuadro (en píxeles del cuadro)"""
        x, y, z, g = cam
        c, s = np.cos(g), np.sin(g)
        dx, dy = (x - self.cx) * (1 - self.par), (y - self.cy) * (1 - self.par)
        return ((_J * c - _I * s) / z + dx) / self.e + self.w / 2, ((_J * s + _I * c) / z + dy) / self.e + self.h / 2

    def toma(self, t, cam, vivo=None, luces=None):
        """vivo(mx, my) → (dx, dy): de dónde viene la pintura de cada sitio. luces(mx, my) → ganancia"""
        im = self.imagen(t)
        mx, my = self.a_mapa(cam)
        gan = None
        if vivo is not None or luces is not None:
            q = (slice(K // 2, None, K),) * 2
            sx, sy = mx[q], my[q]
            if luces is not None:
                gan = cv2.resize(luces(sx, sy).astype(F32), (W, H), interpolation=cv2.INTER_LINEAR)
            if vivo is not None:
                dx, dy = vivo(sx, sy)
                mx = mx + cv2.resize(np.asarray(dx, F32), (W, H), interpolation=cv2.INTER_LINEAR)
                my = my + cv2.resize(np.asarray(dy, F32), (W, H), interpolation=cv2.INTER_LINEAR)
        k = im.shape[1] / self.w
        A = cv2.remap(im, ((mx - .0) * k - .5).astype(F32), (my * k - .5).astype(F32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=self.fuera)
        A = np.clip(A, 0, 255)
        return A if gan is None else np.clip(A * gan[..., None], 0, 255)

    def en_pantalla(self, u, v, cam):
        """un punto del cuadro (0..1) → pantalla"""
        x, y, z, g = cam
        c, s = np.cos(g), np.sin(g)
        px = (u - .5) * self.w * self.e - (x - self.cx) * (1 - self.par)
        py = (v - .5) * self.h * self.e - (y - self.cy) * (1 - self.par)
        return (px * c + py * s) * z + W / 2, (-px * s + py * c) * z + H / 2


_IDX = {}


def mascara(nombre, idx, blur_px=10):
    """dónde está cada cosa del render (0..1), a un cuarto de tamaño"""
    k = (nombre, idx, blur_px)
    if k not in _IDX:
        f = os.path.join(SAL, f'i_{nombre}.png')
        I = cv2.imread(f, 0)
        if I is None:
            import tres as T3
            w, h = (907, 1296) if nombre in ('n2', 'n3', 'n4') else (2304, 1296)
            _, a, I = T3.trae(f'f_{nombre}.exr', w, h)
            I = np.where(a > .5, I, 0).astype(np.uint8)
            cv2.imwrite(f, I)
        m = np.isin(I, idx).astype(F32)
        _IDX[k] = blur(cv2.resize(m, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), blur_px / 4)
    return _IDX[k]


def lee(M, x, y):
    return cv2.remap(M, (x / 4 - .5).astype(F32), (y / 4 - .5).astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


_DIE = None


def _diente():
    global _DIE
    if _DIE is None:
        r = np.random.default_rng(5)
        a = blur(r.standard_normal((H, W), F32), .8)
        _DIE = (a / a.std()).astype(F32)
    return _DIE


def vuela(im, trazos, alfa=1.0, semilla=0):
    """da pinceladas sobre el fotograma. trazos: [(puntos (n, 2), ancho, color, alfa, semilla)] ; alfa va por montones"""
    if not trazos:
        return im
    out = im
    q = np.array([round(t[3] * alfa * 5) / 5 for t in trazos])
    for a in np.unique(q):
        if a <= 0:
            continue
        g = [t for t, k in zip(trazos, q) if k == a]
        R = Registro()
        P = np.concatenate([t[0] for t in g])
        w = np.array([t[1] for t in g], F32)
        R.anade(P, np.array([len(t[0]) for t in g]), w, w, np.array([t[2] for t in g], F32), np.array([t[2] for t in g], F32), PINCEL, 3, np.array([t[4] for t in g], np.uint32), .75)
        C = np.ascontiguousarray(out, F32).copy()
        dibuja(C, R.junta(), 0, len(g), _diente(), 1, 1.0)
        out = out + (C - out) * float(min(a, 1))
    return out


def arrastra(im, vx, vy):
    """la cámara corre (vx, vy) píxeles mientras el obturador está abierto"""
    d = float(np.hypot(vx, vy))
    if d < 2.5:
        return im
    d = min(d, 260)
    if abs(vx) < .06 * abs(vy):
        n = int(d) | 1
        return cv2.blur(im, (1, n), borderType=cv2.BORDER_REPLICATE)
    if abs(vy) < .06 * abs(vx):
        n = int(d) | 1
        return cv2.blur(im, (n, 1), borderType=cv2.BORDER_REPLICATE)
    n = int(d) | 1
    k = np.zeros((n, n), F32)
    a = np.arctan2(vy, vx)
    c = n / 2
    p = [(c - np.cos(a) * c, c - np.sin(a) * c), (c + np.cos(a) * c, c + np.sin(a) * c)]
    cv2.line(k, *[(int(round(x * 16)), int(round(y * 16))) for x, y in p], 1.0, 1, cv2.LINE_AA, 4)
    return cv2.filter2D(im, -1, k / k.sum(), borderType=cv2.BORDER_REPLICATE)


def acerca(im, q):
    """desenfoque de zoom: q = cuánto crece la imagen mientras el obturador está abierto (en tanto por uno). Alrededor del centro"""
    for k in (.5, .25, .125):
        s = 1 + q * k
        if abs(s - 1) * 960 < .6:
            break
        M = np.array([[s, 0, (1 - s) * W / 2], [0, s, (1 - s) * H / 2]], F32)
        im = .5 * im + .5 * cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return im
