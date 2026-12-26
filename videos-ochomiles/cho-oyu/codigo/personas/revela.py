"""revela.py — lee el EXR de Cycles y lo pasa a la luz del cuadro. → rgb 0..255, alfa, índice de objeto, distancia"""
import sys

import numpy as np


def lee(ruta):
    import OpenEXR
    q = OpenEXR.File(ruta).parts
    d = {}
    for p in q:
        for k, v in p.channels.items():
            d[k] = v.pixels
    g = lambda *n: next(d[k] for k in d if any(k.endswith(x) for x in n))
    C = g('Combined.RGBA', 'Combined')
    return C, g('Object Index.X', 'IndexOB.X', 'Object Index', 'IndexOB'), g('Depth.Z', 'Depth.V', 'Depth')


def normal(ruta):
    """hacia dónde mira cada punto, en ejes del cuerpo (x derecha, y arriba, z hacia nosotros)"""
    import OpenEXR
    for p in OpenEXR.File(ruta).parts:
        q = [p.channels[k].pixels for e in 'XYZ' for k in p.channels if k.endswith('Normal.' + e)]
        if len(q) == 3:
            return np.stack([q[0], q[2], -q[1]], -1).astype(np.float32)
        for k, v in p.channels.items():
            if k.endswith('Normal') and v.pixels.ndim == 3:
                a = v.pixels
                return np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1).astype(np.float32)


def tono(C, exposicion=1.0):
    """curva suave con hombro: las luces no se queman y las sombras conservan color"""
    x = np.clip(C[..., :3] * exposicion, 0, None)
    y = np.where(x < 0.45, x, 0.45 + 0.55 * (1 - np.exp(-(x - 0.45) / 0.55)))
    return (np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - 0.055) * 255).astype(np.float32)


if __name__ == '__main__':
    import cv2
    C, I, Z = lee(sys.argv[1])
    a = np.clip(C[..., 3:4], 0, 1)
    im = tono(C) * a + np.array((64, 84, 140)) * (1 - a)
    cv2.imwrite(sys.argv[2], im[..., ::-1])
    print(im.shape, np.unique(np.round(I))[:12])
