"""miniatura.py — la idea del video en una imagen: a la izquierda, la montaña vestida de cuento; a la derecha, lo que queda.
Es el propio lienzo de la primera escena, desnudándose. → jpg de 1920×1080

    python3 miniatura.py ../miniatura.jpg
"""
import os
import sys

import cv2
import numpy as np

import escenas as E
from base import F32, Ctx
from letras import ALBA, Texto
from motor import MONT, Acto, Estudio, H, Lamina, W, centros, elige, limpia
from trazos31 import treintayuno

AHORA = 1.0


class Mini(E.Escena):
    def prepara(self):
        L = Lamina('prado')
        n = Ctx(W, H, 12).fbm(3, 4)
        orden = lambda u, v: AHORA + 1.6 * (.68 - np.asarray(u) + .10 * (np.asarray(v) - .5)) + .34 * (E.en_mapa(n, u, v) - .5)
        ru = L.ru.astype(F32)
        self.actos += [limpia(orden, 30, ru, seed=1), limpia(lambda u, v: orden(u, v) + .10, 44, ru, seed=2, seco=0.0)]
        r = treintayuno()
        c = centros(r)
        self.actos.append(Acto(elige(r, orden(c[:, 0] / W, c[:, 1] / H) < AHORA - .12), np.full(int((orden(c[:, 0] / W, c[:, 1] / H) < AHORA - .12).sum()), AHORA)))
        self.vuelos.append(E.alud(L, orden, 3400, None, fases=(2, 3, 4), seed=5, vida=.55, g=1500, v0=30, ladera=False, estira=1.4))


if __name__ == '__main__':
    e = Estudio()
    e.abre(os.path.join(MONT, 'cuento_fin.npz'))
    s = Mini(e)
    s.paso(-9.0, AHORA + 1e-3)
    im = e.foto(s.encima(AHORA))
    for x in (Texto(0, 9, 96, 900, [('NANGA PARBAT', 'r600', 178, None, 88), ('la montaña desnuda', 'i450', 80, ALBA, 0)], velo=0.62, seed=2),):
        im = x.pon(im, 5.0)
    cv2.imwrite(sys.argv[1], np.clip(im + 0.5, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93])
