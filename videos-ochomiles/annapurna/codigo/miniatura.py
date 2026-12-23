"""miniatura.py — la montaña de la escena 2 con el nombre en grande. → jpg de 1920×1080

    python3 miniatura.py ../miniatura.jpg
"""
import os
import pickle
import sys

import cv2
import numpy as np

from letras import Texto
from motor import MONT, Estudio

if __name__ == '__main__':
    e = Estudio()
    e.abre(os.path.join(MONT, 'montana_fin.npz'))
    with open(os.path.join(MONT, 'montana.pkl'), 'rb') as h:
        e.acabado(pickle.load(h)['ac'])
    e.M[:] = 1
    im = e.foto()
    for x in (Texto(0, 9, 960, 118, [('अन्नपूर्ण', 'd', 92, 0, 0)], ancla='c', velo=0.3, seed=1), Texto(0, 9, 960, 292, [('ANNAPURNA', 'r600', 196, 30, 0)], ancla='c', velo=0.45, seed=2)):
        im = x.pon(im, 5.0)
    cv2.imwrite(sys.argv[1], np.clip(im + 0.5, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
