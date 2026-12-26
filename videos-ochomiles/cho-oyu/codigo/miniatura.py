"""miniatura.py — la miniatura: el yak a medio cruzar, con el nombre de la montaña en un lado y el del video en el otro.

    python3 miniatura.py ../miniatura.jpg
"""
import sys

import cv2
import numpy as np

import esc_sal
import letras
import taller as TA
from base import F32

T = 13.55

if __name__ == '__main__':
    C = np.zeros((TA.H, TA.W, 3), F32) + TA.FONDO
    f = TA.alma(esc_sal.pinta(C, T))
    f = letras.Verbo(0, 99, 'CHO OYU', 92, 226, cuerpo=172, seed=1).pon(f, T)
    f = letras.Texto('frase', 0, 99, 'El otro lado', 1836, 216, ancla='r', cuerpo=84, color=(255, 243, 214), sombra=.75).pon(f, T)
    cv2.imwrite(sys.argv[1] if len(sys.argv) > 1 else '../miniatura.jpg', np.clip(f + .5, 0, 255)[..., ::-1].astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
