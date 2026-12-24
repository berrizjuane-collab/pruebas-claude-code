"""miniatura.py — la montaña negra del primer plano, con su nombre. → jpg de 1920×1080

    python3 miniatura.py ../miniatura.jpg
"""
import sys

import cv2
import numpy as np

from letras import HUESO, KA, ORO, R, Texto
from video import Pelicula

if __name__ == '__main__':
    im = Pelicula().cuadro(150, texto=False).astype(np.float32)
    x = Texto(0, 9, 960, 905, [('Makalu', R, 400, 236, HUESO, 4), ('EL GRAN NEGRO', KA, 700, 46, ORO, 14)], [92], 'c')
    im = x.pon(im, 5.0)
    cv2.imwrite(sys.argv[1], np.clip(im + .5, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93])
