"""encuadres.py — los puntos de vista de la pieza sobre el relieve real, en gris (no son pintura).

    python3 encuadres.py ../propuesta/encuadres_relieve.jpg
"""
import sys

import cv2
import numpy as np

from relieve import Camara, gris

#            ojo (lon, lat, altura m; negativa = sobre el suelo), mira, campo°, azimut del sol, título
ENCUADRES = {
    'montana': ((83.700, 28.600, 4600), (83.822, 28.590, 6500), 44, 235, 'La montaña · desde el oeste, como un montón de arroz'),
    'rios': ((83.955, 28.130, 9500), (83.900, 28.500, 3300), 60, 95, 'Los ríos · desde el sur, valles y bancales'),
    'cumbre': ((83.862, 28.598, 7900), (83.822, 28.597, 7800), 40, 150, 'La cumbre · desde la arista este'),
    'sur': ((83.835, 28.555, 5400), (83.823, 28.592, 6900), 60, 215, 'La cara sur · desde su pie, en vertical'),
    'lungta': ((83.905, 28.530, 4300), (83.946, 28.497, 5900), 54, 230, 'El Machapuchare · desde dentro del Santuario'),
    'cita': ((83.990, 28.430, 9800), (83.868, 28.541, 4700), 46, 95, 'El Santuario es un cuenco · desde el sureste'),
}

if __name__ == '__main__':
    W, H = 960, 540
    ims = []
    for k, (o, m, f, az, tit) in ENCUADRES.items():
        c = Camara(W * 2, H * 2, o, m, f)
        g = cv2.resize(gris(c, az), (W, H), interpolation=cv2.INTER_AREA)
        g = np.clip(g * np.array([1.06, 1.0, 0.94]), 0, 255).astype(np.uint8)
        g[-46:] = (g[-46:] * 0.35).astype(np.uint8)
        from PIL import Image, ImageDraw, ImageFont
        im = Image.fromarray(g[..., ::-1])
        ImageDraw.Draw(im).text((18, H - 38), tit, font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 21), fill=(240, 236, 224))
        ims.append(np.asarray(im))
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(ims[r:r + 2]) for r in (0, 2, 4)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
