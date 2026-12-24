"""esc_cruce.py — 9 de junio de 1957. Primero solo uno que baja; después, a la izquierda, el que sube; y la media vuelta."""
import sys

import cv2
import numpy as np

import guion as GU
import motor as MO
import piel
import raster as RA
from base import F32, blur, lum, mix, smooth
from motor import H, SALIDA, CACHE, SS, U, W, c_

CAM = dict(ojo=(0.0, 1.42, 7.6), mira=(0.0, .80, 0), lente=49.5, corr=(0, -.0104))      # el sitio de personas/cruce.py, algo más abierto
SOL = (.85, -.27, -.45)
CLAVE = .475


def suelo(x, z):
    h = .235 * x + .035 * np.sin(1.7 * x + .6) + .018 * np.sin(4.1 * x + 1.3 * z)
    return h - .26 * np.log1p(np.exp((z - .75) * 3.2)) / 3.2 * 1.6 - 1.25 * np.log1p(np.exp((-.62 - z) * 6.0)) / 6.0


class Cruce(MO.Escena):
    nombre = 'cruce'

    def __init__(self, claves=range(25)):
        super().__init__()
        z = np.load(CACHE + 'cuadro_cruce.npz')
        R = {k: z[k] for k in MO.CAMPOS + ('P',)}
        self.reg = np.load(CACHE + 'reg_cruce.npy')
        a = self.t0

        def donde(x, y):
            """la zona pintada: una columna alrededor de quien baja, que se va corriendo hacia la izquierda"""
            u = x / W
            t = a + .02 + .75 * np.abs(u - .80) / .20
            t = np.where(u < .66, a + 1.0 + 3.0 * (.66 - u) / .14, t)
            return np.where(u < .52, a + 3.75 + 1.55 * (np.maximum(.52 - u, 0) / .52) ** .85, t)
        w = R['w0']
        self.quietas = [MO.Quieta(R, MO.oleada(R, donde, dura=.22), tarda=np.clip(.05 + w / 130, .05, .30))]
        # nieve: los mismos trazos, en sombra, para lo que tapan los cuerpos
        c = MO.centro(R)
        r = self.reg[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)]
        self.N = MO.toma(R, (r == 5) & (R['fase'] >= 2))
        self.Nc = MO.centro(self.N)
        l = lum(self.N['c0'])[:, None]
        az = np.random.default_rng(57)
        so = c_(82, 107, 158) * (.62 + .50 * l / 200) + (self.N['c0'] - l) * .22
        so = so * az.uniform(.90, 1.10, (len(l), 1)) + az.normal(0, 4, (len(l), 3))
        so = np.where(az.random((len(l), 1)) < .10, mix(so, self.N['c0'], .55), so)             # la nieve al sol asoma entre la sombra
        self.N['c0'] = self.N['c1'] = np.clip(so, 0, 255).astype(F32)
        self.claves = list(claves)
        self.A = piel.carga([f'{SALIDA}cruce_{k:02d}' for k in self.claves], [k * CLAVE for k in self.claves])
        self.cam = RA.CamaraB(W, H, **CAM)
        self.pz = np.array([not n[0].startswith('crampon') for n in self.A.noms])      # las púas van clavadas en la nieve
        self.palo = np.array([.22 if n[0].startswith(('mango', 'cruz')) else 0.0 for n in self.A.noms])

    def vista(self, t):
        """encuadre: cerca del que baja; se abre cuando aparece el otro"""
        a = self.t0
        k = float(smooth(a + 3.1, a + 5.9, t))
        z = 1.34 - .05 * float(smooth(a, a + 3.3, t)) + (1.0 - 1.29) * k + .035 * float(smooth(a + 7, a + 11.4, t))
        return (.735 - .035 * float(smooth(a, a + 3.3, t))) * (1 - k) + .5 * k, (.40 + .04 * float(smooth(a + .8, a + 3.3, t))) * (1 - k) + .5 * k, z

    def encima(self, C, t):
        q = t - self.t0
        nk, nb = self.t0 + .45, self.t0 + 4.15                              # cuándo se empieza a pintar a cada uno (0 = Buhl, 1 = Diemberger)
        if t < nk:
            return C
        nace = lambda x, y, niv, r, quien: np.where(quien == 1, nk, nb) + .085 * niv + .30 * r < t
        reg, V, Z = self.A.en(q, self.cam, nace=nace if t < nb + 1.2 else None, piezas=self.pz, delante=self.palo if 7.7 < q < 9.0 else None)      # en la media vuelta, el piolet pasa por delante de la rodilla
        # las sombras. La de Buhl entra en el cuadro antes que él
        F = self.A.F
        m = np.zeros((H // 2, W // 2), bool)
        if t > nk + .55:
            m |= piel.sombra(self.cam, V, F[self.A.Q == 1], SOL, suelo)
        if t > self.t0 + 2.3:
            b = piel.sombra(self.cam, V, F[self.A.Q == 0], SOL, suelo)
            u = (t - self.t0 - 2.3) / .9
            if u < 1:                                                        # se pinta de su lado hacia Diemberger
                b[:, :max(0, int(W / 2 * (1.0 - u)))] = False
            m |= b
        cx, cy = np.clip((self.Nc[:, 0] / 2).astype(int), 0, W // 2 - 1), np.clip((self.Nc[:, 1] / 2).astype(int), 0, H // 2 - 1)
        s = MO.toma(self.N, m[cy, cx])
        if len(s['cnt']):
            MO.dibuja(C, s, 0, len(s['cnt']), MO.diente(), SS, U)
        self.A.mancha(C, reg)
        MO.dibuja(C, reg, 0, len(reg['cnt']), MO.diente(), SS, U)
        return C


if __name__ == '__main__':
    import time
    ks = range(int(sys.argv[1]), int(sys.argv[2]) + 1)
    e = Cruce(ks)
    e.empieza(MO.lee_base('punta'))
    f = []
    for t in [float(x) for x in sys.argv[3:]]:
        i = time.time()
        C = e.lienzo(t)
        im = MO.encuadra(C, *e.vista(t))
        im = MO.acaba(im)
        print(t, round(time.time() - i, 2), 's', flush=True)
        cv2.imwrite(f'{SALIDA}v_cruce_{t:05.2f}.jpg', np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), [1, 92])
