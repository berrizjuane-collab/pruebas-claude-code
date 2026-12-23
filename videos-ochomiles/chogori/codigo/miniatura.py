"""miniatura.py — la cara norte con la línea por arista, y el nombre que nunca fue un nombre. → jpg de 1920×1080

    python3 miniatura.py ../miniatura.jpg
"""
import sys

import cv2
import numpy as np

from letras import Texto
from video import abre

T = 86.0                                                  # el segundo del video del que sale

if __name__ == '__main__':
    s = abre('esqueleto')
    s.paso(-99.0, T)
    im = s.est.foto(s.encima(T))
    for x in (Texto(0, 9, 1850, 330, [('K2', 'c600', 330, 6, 0)], ancla='r', velo=.30, seed=1), Texto(0, 9, 90, 985, [('La montaña sin nombre', 'li', 84, .6, 0)], velo=.75, seed=2)):
        im = x.pon(im, 6.0)
    cv2.imwrite(sys.argv[1], np.clip(im + .5, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
