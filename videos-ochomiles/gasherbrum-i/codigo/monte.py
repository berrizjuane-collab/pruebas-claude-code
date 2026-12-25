"""monte.py — el contorno que no se mueve. La cara noreste del G I, la que mira a China, y lo que toda la película esconde.

    python monte.py [W H]      guarda ../cache/monte_<W>.npz: contorno, distancia, normales y bajorrelieve

El ojo está a 9,5 km de la cima, sobre el glaciar de Urdok, y la cima cae en el centro de la pantalla. Cada escena de la película tiene
una línea con esta forma, en este sitio y a este tamaño: S(x). Se mueve todo lo demás.
"""
import os
import sys

import numpy as np

import relieve as R
import superficie as SUP
from base import F32, Ctx, al_disco, blur

AZ, LEJOS, OJO, MIRA, FOCO = 44.0, 9500.0, 6300.0, 6900.0, 54.0
CIMA = (76.69851, 35.72502, 8080.0)
CACHE = R.CACHE


def camara(W, H, desv=(0.0, 0.0), foco=FOCO):
    from rasterio.warp import transform
    cx, cy = R.utm(*CIMA[:2])
    t = np.radians(AZ)
    x, y = transform('EPSG:32643', 'EPSG:4326', [cx + LEJOS * np.sin(t)], [cy + LEJOS * np.cos(t)])
    return SUP.Vista(W, H, (x[0], y[0], OJO), (CIMA[0], CIMA[1], MIRA), foco, desv=desv)


def _hazlo(W, H):
    V = camara(W, H)
    D = V.D
    dentro = D > 0
    # la montaña misma: desde la izquierda del cuadro hasta el collado (Gasherbrum La); más allá empieza otra
    alto = np.where(dentro.any(0), dentro.argmax(0), H).astype(F32)
    px, py = V.pixel(*CIMA)[:2]
    x = np.arange(W)
    col = int(.60 * W) + int(np.argmax(alto[int(.60 * W):int(.76 * W)]))
    # bajorrelieve: la profundidad, comprimida como la comprime un tallista: cuenta el escalón cercano, no los kilómetros
    d = np.where(dentro, D, np.nan)
    lejos = np.nanpercentile(d[:, :col], 99)
    h = np.log(np.where(dentro, D, lejos * 1.35))
    h = -(h - np.nanmin(h)) / (np.nanmax(h) - np.nanmin(h))
    return dict(alto=alto, cima=np.array((px, py), F32), col=np.array(col), D=D.astype(F32), alt=h.astype(F32), z=V.z.astype(F32))


def monte(W=1920, H=1080):
    f = os.path.join(CACHE, f'monte_{W}x{H}.npz')
    if not os.path.exists(f):
        al_disco(f, **_hazlo(W, H))
    return np.load(f)


def contorno(W=1920, H=1080, caida=None, suave=0.0):
    """S(x) en píxeles, de lado a lado. Pasado el collado el monte real sigue en otra montaña; ahí cada escena decide: caida = [(x, y), …] en 0..1"""
    m = monte(1920, 1080)
    a, c = m['alto'].astype(float), int(m['col'])
    k = caida or [(.78, .640), (.88, .700), (1.0, .745)]
    x = np.arange(1920)
    y1 = a[c]
    xs = [c] + [q[0] * 1920 for q in k]
    ys = [y1] + [q[1] * 1080 for q in k]
    from scipy.interpolate import PchipInterpolator
    a = np.where(x <= c, a, PchipInterpolator(xs, ys)(np.maximum(x, c)))
    if suave:
        from scipy.ndimage import gaussian_filter1d
        a = gaussian_filter1d(a, suave)
    return (np.interp((np.arange(W) + .5) / W * 1920 - .5, x, a) * H / 1080).astype(F32)


def dentro(W=1920, H=1080, **k):
    """la máscara del monte: 1 bajo el contorno (con borde de un píxel)"""
    a = contorno(W, H, **k)
    return np.clip(np.arange(H)[:, None] + .5 - a[None], 0, 1).astype(F32)


if __name__ == '__main__':
    W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1920, 1080)
    m = monte(W, H)
    a = contorno(W, H)
    print('cima', m['cima'], 'collado', int(m['col']), a[int(m['col'])])
    print([(round(k / 20, 2), round(float(a[min(W - 1, int(k / 20 * W))]) / H, 3)) for k in range(21)])
