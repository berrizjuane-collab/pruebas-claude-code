"""noche.py — la noche del 7 de octubre: el azul del lago, que sube y tapa el cielo con las mismas pinceladas tumbadas del agua. Las estrellas son papel sin pintar."""
import os

import cv2
import numpy as np

import fondos as FO
import motor as MO
from base import F32, Ctx, blur, lum, mix, smooth

SS, U, CACHE = MO.SS, MO.U, MO.CACHE
c_ = lambda *a: np.array(a, F32)
NIV = [(46, 150, None, 9.5), (25, 90, 6.5, 8.5), (13.5, 74, 7.5, 7.5), (7.4, 60, 9.0, 6.5)]


def boceto(alto=540, seed=21, arriba=(9, 19, 54), orilla=(24, 60, 128)):
    """media pantalla de noche contada desde la orilla (fila 0) hacia fuera"""
    g = Ctx(1920, 540, seed)
    y, x = np.mgrid[0:540, 0:1920].astype(F32)
    v = smooth(0, 1, np.clip(y / 540, 0, 1)) ** .8
    n = (g.fbm(2.2, 4) - .5)[..., None]
    lar = blur(g.rng.standard_normal((540, 1920), dtype=F32), 130, 5.5)
    lar = (lar / lar.std())[..., None]
    c = np.abs(x - 960) / 960
    T = mix(c_(*orilla), c_(*arriba), v[..., None]) * (1 + .50 * n + .10 * lar) * (1 - .22 * c[..., None] ** 2)
    return np.clip(T, 2, 255)[:alto].astype(F32)


def pinta():
    """→ trazos de la mitad de arriba (en filas 0..540, la 540 en la orilla) y de la de abajo (desde la orilla)"""
    for n, sd in (('noche_a', 31), ('noche_b', 32)):
        if not os.path.exists(f'{CACHE}v_{n}.npz'):
            A = boceto(seed=sd)
            R, C = FO.pinta_agua(A, seed=sd, mano=NIV)
            if n == 'noche_a':                                                  # la de arriba es la de abajo, vista desde el otro lado
                R['P'][:, 1] = 540 - R['P'][:, 1]
            FO.guarda(n, R)
    return FO.trazos('noche_a'), FO.trazos('noche_b')


def estrellas(n=150, seed=77, quita=(84, 76, 740, 214)):
    """motas de papel sin pintar: pocas, y más juntas arriba. Ninguna donde se lee: junto a una letra parecerían signos. → x, y, tamaño, luz"""
    r = np.random.default_rng(seed)
    x, y = r.uniform(20, 1900, n * 3), 500 * r.random(n * 3) ** 1.6 + 10
    k = r.random(n * 3) < 1 - .85 * smooth(250, 500, y)
    x, y = x[k][:n], y[k][:n]
    s, l = np.exp(r.normal(.15, .38, len(x))), r.uniform(.45, 1.0, len(x))
    x0, y0, x1, y1 = quita
    k = ~((x > x0) & (x < x1) & (y > y0) & (y < y1))
    return tuple(q[k].astype(F32) for q in (x, y, s, l))


def pon_estrellas(C, est, t=0.0, k=1.0, luz=(216, 224, 240)):
    """cada una, un toque de tiza de dos o tres poros; titilan despacio"""
    x, y, s, l = est
    r = np.random.default_rng(5)
    f = r.random(len(x)) * 6.28
    a = np.clip(k * l * (.80 + .20 * np.sin(1.7 * t + f)), 0, 1)
    P = np.zeros((len(x), 3, 2), F32)
    an = r.uniform(-.5, .5, len(x))
    for j in range(3):
        P[:, j, 0], P[:, j, 1] = x + (j - 1) * s * 1.1 * np.cos(an), y + (j - 1) * s * 1.1 * np.sin(an)
    import agua as AG
    b = AG.muestrea(C, (x * SS).astype(F32), (y * SS).astype(F32))
    R = MO.registro(P, s * 1.5, mix(b, c_(*luz), a[:, None]), seco=.25, seed=9)
    MO.dibuja(C, R, 0, len(R['cnt']), MO.diente(), SS, U)
    return C


def lienzo(estre=True):
    """la noche entera, ya pintada, a SS"""
    f = f'{CACHE}noche.npy'
    if not os.path.exists(f):
        a, b = pinta()
        C = np.repeat(np.repeat(FO.lienzo(1920, 1080, (12, 24, 62)), SS, 0), SS, 1).astype(F32)
        MO.dibuja(C, a, 0, len(a['cnt']), MO.diente(), SS, U)
        b['P'][:, 1] += 540
        MO.dibuja(C, b, 0, len(b['cnt']), MO.diente(), SS, U)
        np.save(f, np.clip(C + .5, 0, 255).astype(np.uint8))
    C = np.load(f).astype(F32)
    return pon_estrellas(C, estrellas()) if estre else C


if __name__ == '__main__':
    import sys
    cv2.imwrite(sys.argv[1], np.clip(MO.acaba(MO.reduce2(lienzo())), 0, 255)[..., ::-1].astype(np.uint8), [1, 93])
