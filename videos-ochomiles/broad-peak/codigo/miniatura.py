"""miniatura.py — un fotograma de la película con el título encima: Berbeka en 2013, junto al que se quedó en el hielo en 1988.

    python miniatura.py ../miniatura.jpg [instante]
"""
import sys

import cv2
import numpy as np

import letras as LE
import motor as MO
import pelicula as PE
from letras import HIELO, NIEVE

t = float(sys.argv[2]) if len(sys.argv) > 2 else 77.05
PE.rotula.pon = lambda im, t, e=None: im                                       # sin las letras de la escena
im = PE.foto(t)
LE.ESTILOS['lema'] = ('I', 66, (400, 46), (400, 46), .0, .0, 1.0)
for q in (LE.Texto('titulo', 0, 99, 'BROAD PEAK', 1806, 226, ancla='r', cuerpo=140, color=NIEVE, sombra=.6),
          LE.Texto('lema', 0, 99, 'La montaña de la segunda vez', 1800, 322, ancla='r', color=HIELO, sombra=.7)):
    q.pon(im, 50.0, MO.grano())
cv2.imwrite(sys.argv[1], np.clip(im + .5, 0, 255)[..., ::-1].astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
