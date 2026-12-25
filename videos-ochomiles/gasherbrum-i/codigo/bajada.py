"""bajada.py — por dónde baja Saudan en la hoja: un viraje en cada golpe de la música. Lo usan la figura (personas/saudan.py) y la película."""
import numpy as np

import musica as MU

V = np.array(MU.VIRAJES)
P = np.array([(960, 318), (1052, 402), (770, 476), (1158, 566), (596, 668), (1010, 812), (440, 1010)], float)
CPS = 15                                                                                # dibujos por segundo: cada uno dura dos fotogramas
T0, T1 = V[0] - .001, V[-1] + .34


def alto(y):
    """cuántos píxeles mide de pie cuando pisa a la altura y del cuadro"""
    return 27 + 500 * np.clip((np.asarray(y, float) - 318) / 692, 0, 2) ** 1.55


def donde(t):
    """→ x, y (dónde pisa), alto en px, fase (0..1 es una curva a cada lado)"""
    t = np.asarray(t, float)
    i = np.clip(np.searchsorted(V, t, 'right') - 1, 0, len(V) - 2)
    u = (t - V[i]) / (V[i + 1] - V[i])
    a, b = P[i], P[i + 1]
    x = a[..., 0] + (b[..., 0] - a[..., 0]) * (1 - np.cos(np.pi * np.clip(u, 0, 1))) / 2
    y = a[..., 1] + (b[..., 1] - a[..., 1]) * (u + .45 * np.sin(2 * np.pi * u) / (2 * np.pi))
    s = np.maximum(t - V[-1], 0)                                                            # tras el último, sale por abajo
    x, y = x + 120 * s, y + 420 * s + 900 * s * s
    return x, y, alto(y), i * .5 + .5 * np.clip(u, 0, 1) + .5 * s / .7


def cuadros():
    """los instantes de cada dibujo"""
    return np.arange(int(np.ceil(T0 * CPS)), int(np.floor(T1 * CPS)) + 1) / CPS


def medida(e):
    """el recorte en el que se dibuja cada postura, a e píxeles por metro; pisa en (.5, .68)"""
    return int(np.ceil(3.5 * e / 8) * 8 + 16), int(np.ceil(3.1 * e / 8) * 8 + 16)


def pinta(i):
    """el dibujo i, a pincel, como un haz suelto en su sitio de la hoja (px de 1920)"""
    import os

    import cv2
    import cuadros as Q
    from base import F32, Ctx, blur, lum
    from haces import haz
    from paisajes import CERCANO
    from pintor import PINCEL, SECO, Registro, dibuja, orientacion, pasada
    t = cuadros()[i]
    x, y, s, _ = (float(v) for v in donde(t))
    W, H = medida(s / 1.80)
    C, I, Z, N = Q.lee(f'saudan/{i:03d}.exr', W, H)
    A = np.clip(C[..., 3], 0, 1)
    papel = np.array((232, 228, 216), F32)
    P = Q.viva(C, A, 1.12, 1.06, 1.06, 112)
    P = P + np.array((14, 16, 30), F32) * (.6 * np.clip((70 - lum(P)) / 65, 0, 1))[..., None]        # nada es negro del todo
    T = np.clip(papel + (P - papel) * A[..., None], 0, 250).astype(F32)
    ctx = Ctx(W, H, 1982 + i % 3)
    ctx.U = 1.0
    reg = np.full((H, W), CERCANO, np.uint8)
    m = A > .5
    th = orientacion(ctx, T, reg)
    z = blur(np.random.default_rng(i).standard_normal((H, W)).astype(F32), 1.0)
    z = z / z.std()
    D = np.repeat(np.repeat(np.full((H, W, 3), papel, F32), 2, 0), 2, 1)
    R = Registro()
    pas = [(w, tol, thr) for w, tol, thr, de in ((17, 62, 16, 330), (8.5, 54, 14, 150), (4.6, 46, 12, 62), (3.0, 40, 11, 0), (2.1, 34, 9, 0), (1.45, 30, 8, 0), (1.0, 28, 8, -90)) if (s > de if de >= 0 else s < -de)]
    for k, (w, tol, thr) in enumerate(pas, 1):
        r = max(0, int(round(.40 * w)))
        e = cv2.erode(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(bool) if w > 2.5 else m
        p = pasada(ctx, D, 2, T, reg, th, w, tol, thr, None, e)
        if p is None:
            continue
        i0, q0 = len(R), R.np
        R.anade(p['P'], p['cnt'], p['w'], p['w'], p['col'], p['col'], PINCEL, k, p['sem'], .5 if w > 6 else .22, 0)
        b = R.bloques[-1]
        d = {c: b[c] for c in Registro.CAMPOS}
        d['ini'], d['P'] = d['ini'] - q0, R.P[-1]
        dibuja(D, d, 0, len(p['cnt']), z, 2, 1.0)
    h = haz(R.junta())
    h['Q'] = h['Q'] + np.array((x - .5 * W, y - .68 * H), F32)
    f = os.path.join(Q.CAC, f'saudan_{i:03d}.npz')
    np.savez(f, **h)
    return len(h['Q'])


if __name__ == '__main__':
    import sys
    from concurrent.futures import ProcessPoolExecutor
    n = len(cuadros())
    q = [int(v) for v in sys.argv[2:]] or range(n)
    with ProcessPoolExecutor(4) as ex:
        ns = list(ex.map(pinta, q))
    print(len(ns), 'dibujos ·', sum(ns), 'trazos · el mayor', max(ns))
