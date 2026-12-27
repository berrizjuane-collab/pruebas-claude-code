"""miniatura.py — la mano que mide y la montaña que no se entera, con el título ya escrito.

    python miniatura.py ../miniatura.jpg
"""
import sys

import cv2
import numpy as np

import letras
import motor as MO
from esc_pulgar import Pulgar

if __name__ == '__main__':
    e = Pulgar()
    e.cart.pon = lambda C, t: C                                                # sin la tablilla
    im = MO.acaba(MO.reduce2(e.lienzo(4.66)))                                  # la mano, en su sitio
    im = letras.pon(im, 3.95)                                                  # y las letras, enteras
    cv2.imwrite(sys.argv[1], np.clip(im + .5, 0, 255)[..., ::-1].astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
