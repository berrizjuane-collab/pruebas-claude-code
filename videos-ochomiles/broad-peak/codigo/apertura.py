"""apertura.py — la montaña que engaña: de canto es una punta; al rodearla se abre en cresta. La cámara y los colores de la primera escena."""
import numpy as np

import mundo as M
import relieve as R
import superficie as S
from base import F32, Ctx, blur, lum, mix, ramp, smooth
from cuadro import lienzo
from mundo import c_

SOL = (283, 5)                                             # el sol se pone por el oeste-noroeste (junio)
NIEVE = ((58, 92, 134), (244, 168, 128))                   # hielo azul en sombra; arrebol donde aún da el sol
ROCA = ((25, 39, 66), (150, 78, 58))
ALBA = (7330, 7700)
CENTRO = (*R.utm(76.5652, 35.8158), 7600.0)
CAJA = (636500.0, 3958500.0, 648500.0, 3971500.0)


def ojo(az, W, H, radio=8600.0, alto=7450.0, hfov=25.0, dz=0.0, desv=(0.0, 0.0)):
    a = np.radians(az)
    o = (CENTRO[0] + radio * np.sin(a), CENTRO[1] + radio * np.cos(a), alto)
    return M.Ojo(W, H, o, (CENTRO[0], CENTRO[1], CENTRO[2] + dz), hfov, desv)


def bruma(col, d, z):
    """lo lejano se va al azul del aire"""
    t = (1 - np.exp(-np.clip(d - 6500, 0, None) / 26000.0))[:, None]
    return col + (c_(74, 104, 146) - col) * t * 0.85


def cielo(ojo_, seed=8, dens=1.0):
    """el cielo del este al atardecer: sombra de la Tierra abajo, cinturón de Venus rosado, y azul encima. Trazos clavados en su rumbo"""
    r = np.random.default_rng(seed)
    out = []
    f, W, H = ojo_.f, ojo_.W, ojo_.H
    U = np.sqrt(W * H) / 1946
    az0 = np.degrees(np.arctan2(ojo_.M[0, 2], ojo_.M[1, 2]))
    el0 = np.degrees(np.arcsin(ojo_.M[2, 2]))
    return az0, el0, f, U


if __name__ == '__main__':
    import sys
    import time

    import cv2

    from pintor import dibuja
    W, H, SS = 1920, 1080, 2
    t0 = time.time()
    C, lit, ro = M.tinta(*SOL, NIEVE, ROCA, ALBA)
    h = M.siembra(C, [(62, 0), (31, 9), (15, 9), (8.2, 10), (5.0, 13)], CAJA)
    print('siembra', len(h['w']), [int((h['niv'] == k).sum()) for k in range(1, 6)], round(time.time() - t0, 1), 's', flush=True)
    dien = Ctx(W, H, 7)
    g1, g2 = dien.normal(.75), dien.normal(1.9)
    dd = (.7 * g1 / g1.std() + .6 * g2 / g2.std()).astype(F32)
    dd = np.repeat(np.repeat(dd, SS, 0), SS, 1) if False else dd
    for az in [float(a) for a in sys.argv[1:]] or [350, 268]:
        t0 = time.time()
        o = ojo(az, W, H)
        D = o.fondo(2)
        t1 = time.time()
        reg = M.visibles(o, h, D, bruma=bruma)
        t2 = time.time()
        L = np.ones((H * SS, W * SS, 3), F32) * c_(30, 50, 92)
        dibuja(L, reg, 0, len(reg['cnt']), dd, SS, np.sqrt(W * H) / 1946)
        t3 = time.time()
        im = cv2.resize(L, (W, H), interpolation=cv2.INTER_AREA)
        cv2.imwrite(f'../salida/ap_{az:.0f}.jpg', np.clip(im, 0, 255)[..., ::-1], [1, 92])
        print(az, 'trazos', len(reg['cnt']), 'fondo %.2f · proyecta %.2f · pinta %.2f' % (t1 - t0, t2 - t1, t3 - t2), flush=True)
