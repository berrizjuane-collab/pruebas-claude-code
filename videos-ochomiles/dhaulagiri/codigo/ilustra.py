"""ilustra.py — las dos ilustraciones de muestra: el valle antes de amanecer y el anfitrión en su lodge → ../propuesta/

    python ilustra.py valle | lodge
"""
import sys

import cv2
import numpy as np

import fondos as FO
import motor as MO
from base import F32, blur, mix, smooth

c_ = lambda *a: np.array(a, F32)


def luces(C, x, y, seed=4, k=1.0, esc=1.0):
    """un pueblo despierto en lo hondo del valle: unas pocas ventanas, a toques, y lo que alumbran. C a SS; x, y en píxeles de pantalla"""
    r = np.random.default_rng(seed)
    n = 9
    px, py = x + r.normal(0, 13 * esc, n), y + r.normal(0, 2.2 * esc, n)
    g = np.zeros(C.shape[:2], F32)
    for a, b in zip(px, py):
        cv2.circle(g, (int(a * MO.SS), int(b * MO.SS)), int(3 * MO.SS * esc), 1.0, -1)
    ha = blur(g, 26 * MO.SS * esc, 9 * MO.SS * esc)
    C += c_(255, 150, 62) * (ha / max(ha.max(), 1e-6) * .20 * k)[..., None]
    e = np.linspace(-.5, .5, 4)[None]
    for w, la, col, q in ((3.4, 7, (214, 120, 48), .3), (2.0, 4.2, (255, 214, 130), .15)):
        P = np.stack([px[:, None] + e * la * esc * r.uniform(.6, 1.3, n)[:, None], py[:, None] + e * 1.0 + r.normal(0, .3, (n, 4))], -1)
        R = MO.registro(P.astype(F32), w * esc * r.uniform(.8, 1.25, n), np.array(col, F32) * r.uniform(.85, 1.0, (n, 1)), seco=q, seed=seed)
        MO.dibuja(C, R, 0, n, MO.diente(), MO.SS, MO.U)
    return C


def valle(x0=240, y0=230):
    C = FO.cuadro('alba')[y0 * 2:y0 * 2 + 2 * MO.H, x0 * 2:x0 * 2 + 2 * MO.W].astype(F32)
    luces(C, 1583.5 - x0, 1221.1 - y0)
    return MO.acaba(MO.reduce2(C))


if __name__ == '__main__':
    q = sys.argv[1]
    im = dict(valle=valle)[q]() if q == 'valle' else __import__('esc_vaso').quieto()
    cv2.imwrite(f'../propuesta/{q}.jpg', np.clip(im + .5, 0, 255)[..., ::-1].astype(np.uint8), [1, 93, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
