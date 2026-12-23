"""vivos.py — lo que se mueve dentro de un cuadro ya pintado: el humo, las nubes, la niebla, la sombra que se recoge.
Los trazos no se mueven: cambia el color que pasa por ellos. Para eso se calcula el objetivo en varios instantes, a media resolución, y se guarda.

    python3 vivos.py [humo cielo foto volver]
"""
import os
import sys
import time

import cv2
import numpy as np

import animador as N
from base import F32

A, B = N.W // 2, N.H // 2


def _humo(k):
    import figuras as F
    return F.cuadro_puja(os.path.join(N.AQUI, 'cache', 'figuras', 'puja.png'), A, B, corre=k)['T']


def _cielo(k):
    import paisajes as P
    return P.nombres(A, B, 'cielo', corre=k)['T']


def _foto(k):
    import estudios as S
    return S.foto(A, B, corre=k)['T']


def _volver(k):
    import estudios as S
    return S.volver(A, B, sol=2.1 + k)['T']


# nombre: (quién lo pinta, cuándo empieza a moverse, cada cuánto se calcula, valores)
VIVOS = dict(
    humo=(_humo, 28.75, .16, [.105 * .16 * i for i in range(41)]),
    cielo=(_cielo, 19.35, .25, [.030 * .25 * i for i in range(11)]),
    foto=(_foto, 55.9, .25, [.026 * .25 * i for i in range(28)]),
    volver=(_volver, 83.4, .5, list(np.round(2.3 * (np.arange(14) / 13) ** 1.35, 3))))


def calcula(nom):
    t = time.time()
    f, _, _, ks = VIVOS[nom]
    o = []
    for k in ks:
        im = f(float(k))
        o.append(np.clip(np.round(im), 0, 255).astype(np.uint8))
    np.save(os.path.join(N.CACHE, nom + '_vivo.npy'), np.array(o))
    print(f'{nom}: {len(o)} instantes, {time.time() - t:.0f} s', flush=True)


class Vivo:
    """los trazos de un cuadro con el color que les toca en cada momento"""

    def __init__(self, nom, cuadro):
        _, self.t0, self.dt, ks = VIVOS[nom]
        self.b = cuadro.trazos()
        z = np.load(os.path.join(N.CACHE, nom + '_vivo.npy'), mmap_mode='r')
        c = self.b.centro() / 2
        y, x = np.clip(c[:, 1].astype(int), 0, B - 1), np.clip(c[:, 0].astype(int), 0, A - 1)
        # el pincel grueso ve la media de lo que cubre
        niv = np.digitize(np.minimum(self.b.w0, self.b.w1 * 2), (5 * N.U, 12 * N.U, 24 * N.U))
        self.k = np.empty((len(z), len(c), 3), np.int16)
        for i in range(len(z)):
            im = np.asarray(z[i]).astype(F32)
            for n, s in enumerate((0, 1.6, 3.5, 7)):
                m = niv == n
                q = im if not s else cv2.GaussianBlur(im, (0, 0), s * N.U)
                self.k[i, m] = np.round(q[y[m], x[m]])

    def trazos(self, t):
        u = np.clip((t - self.t0) / self.dt, 0, len(self.k) - 1.001)
        i = int(u)
        d = self.k[i] + (self.k[i + 1] - self.k[i]) * F32(u - i) - self.k[0]
        if t <= self.t0:
            return self.b
        return self.b.copia(c0=np.clip(self.b.c0 + d, 0, 255).astype(F32), c1=np.clip(self.b.c1 + d, 0, 255).astype(F32))


if __name__ == '__main__':
    for n in sys.argv[1:] or VIVOS:
        calcula(n)
