"""encuadres.py — puntos de vista sobre el relieve real del K2, en gris (no son pintura).

    python3 encuadres.py ../docs/encuadres_relieve.jpg
"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from relieve import Camara, gris

K2 = (76.5133, 35.8815)
#            ojo (lon, lat, altura m; negativa = sobre el suelo), mira, campo°, azimut del sol, título
ENCUADRES = {
    'norte': ((76.478, 36.000, -120), (*K2, 6500), 40, 90, 'Norte · glaciar Qogir'),
    'norte_tele': ((76.440, 36.050, 5600), (*K2, 6900), 22, 80, 'Norte, teleobjetivo'),
    'noroeste': ((76.400, 35.950, 6300), (*K2, 6900), 34, 200, 'Noroeste'),
    'oeste': ((76.400, 35.875, 6400), (*K2, 6900), 38, 180, 'Oeste · glaciar Savoia'),
    'suroeste': ((76.420, 35.800, 6600), (*K2, 6900), 34, 130, 'Suroeste'),
    'broad': ((76.566, 35.822, 7600), (*K2, 7100), 50, 110, 'Desde el Broad Peak'),
    'este': ((76.640, 35.880, 6900), (*K2, 6900), 36, 150, 'Este'),
    'aerea': ((76.560, 35.930, 9600), (*K2, 6900), 44, 100, 'Aérea, nordeste'),
}

if __name__ == '__main__':
    W, H = 960, 540
    cols = 4 if len(sys.argv) < 3 else int(sys.argv[2])
    ims = []
    for k, (o, m, f, az, tit) in ENCUADRES.items():
        c = Camara(W, H, o, m, f)
        g = gris(c, az, 24)
        im = Image.fromarray(g)
        ImageDraw.Draw(im).text((18, H - 38), tit, font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 24), fill=(240, 236, 224), stroke_width=3, stroke_fill=(11, 15, 26))
        ims.append(np.asarray(im))
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(ims[r:r + cols]) for r in range(0, len(ims), cols)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 86])
