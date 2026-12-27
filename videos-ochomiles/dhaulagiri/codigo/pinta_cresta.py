"""pinta_cresta.py — la nieve de la escena 5: el filo por el que sube la cordada, hasta la cumbre. Las pinceladas viven en el suelo (metros, en 3D) y la cámara las mira de pasada.

    python pinta_cresta.py [boceto]        → cache/cresta.npz: P (n, 4, 3), ancho en metros, color, y a qué hora del dibujo pertenece

x crece hacia abajo (la derecha); suben hacia la izquierda. La pendiente es la misma con la que andan los cuerpos (personas/seis.py): 27°.
El dibujo del filo es inventado; la forma del monte, cuando la cámara se aleja, es la real (vistas.py).
"""
import sys

import cv2
import numpy as np

import fondos as FO
import motor as MO
from base import F32, Ctx, blur, mix, smooth
from pinta_vuelo import ruido, sastrugi

PEND = np.tan(np.radians(27.0))
CUMBRE = -20.9                                                                     # x donde acaba la cuesta
SEP, PASO = 3.5, .62                                                               # metros entre uno y otro al empezar; lo que sube cada uno por compás
SOL = np.array((.62, .60, .30)) / np.linalg.norm((.62, .60, .30))
c_ = lambda *a: np.array(a, F32)
PXM = 100.0
A = dict(x0=-27.5, z0=-2.9, W=3700, H=930, k=100.0)
B = dict(x0=-62.0, z0=5.2, W=2300, H=900, k=25.0)


def suelo(x, z):
    """la ladera de los cuerpos, que se acaba en la cumbre, cae por detrás del filo y se empina hacia nosotros"""
    x, z = np.asarray(x, float), np.asarray(z, float)
    h = -x * PEND - .16 * z
    d = CUMBRE - x
    s = np.where(d > -1.2, (np.maximum(d + 1.2, 0)) ** 2 / (np.maximum(d + 1.2, 0) + 1.6), 0)         # a la izquierda de la cumbre, baja
    h = h - s * (PEND + .52)
    h = h - np.where(z > 3.2, .085 * (z - 3.2) ** 2 / (1 + .06 * (z - 3.2)), 0)
    return h - np.where(z < -1.9, 1.15 * np.maximum(-1.9 - z, 0) ** 1.5, 0)


def hondo(q):
    x, z = np.meshgrid((np.arange(q['W']) + .5) / q['k'] + q['x0'], (np.arange(q['H']) + .5) / q['k'] + q['z0'])
    return x.astype(F32), z.astype(F32)


def huellas(x, z, h):
    """la traza: dos hileras de pasos y los agujeros de los piolets, hasta donde está el primero"""
    r = np.random.default_rng(3)
    so, cl = np.zeros(x.shape, F32), np.zeros(x.shape, F32)
    for lado, f in ((-.105, 0.0), (.105, .31)):
        for i in range(60):
            cx, cz = -17.2 + f + i * .62 + r.normal(0, .035), lado + r.normal(0, .022)
            g, l, a = r.normal(0, .16), r.uniform(.15, .20), r.uniform(.062, .088)
            u, w = (x - cx) * np.cos(g) + (z - cz) * np.sin(g), (z - cz) * np.cos(g) - (x - cx) * np.sin(g)
            d = np.sqrt((u / l) ** 2 + (w / a) ** 2)
            so = np.maximum(so, smooth(1.10, .82, d) * smooth(-.80, -.25, u / l + .25 * w / a))                       # el sol entra por la derecha: solo toca la pared de la izquierda
            cl = np.maximum(cl, np.exp(-((d - 1.18) / .16) ** 2) * (u < 0) + .5 * np.exp(-((d - 1.3) / .25) ** 2))
    for i in range(30):
        cx, cz = -17.0 + i * .62 + r.normal(0, .05), -.26 + r.normal(0, .02)
        so = np.maximum(so, smooth(1.2, .7, np.hypot((x - cx) / 1.5, z - cz) / .032))
    return so, cl


def pieza(q, fino, seed):
    x, z = hondo(q)
    g = Ctx(q['W'], q['H'], seed)
    if fino:
        n = .20 * (ruido(x / 4.2, z / 1.6, seed, 3) - .5) + .0065 * sastrugi((x + .22 * z) * 92, (z - .10 * x) * 100, seed + 5) / 1.6 + .010 * (g.fbm(60, 3) - .5)
    else:
        n = 1.5 * (ruido(x / 14, z / 6, seed, 4) - .5) + .05 * sastrugi((x + .3 * z) * 20, z * 24, seed + 5) / 1.6
    hy = suelo(x, z).astype(F32) + n
    gz, gx = np.gradient(hy, 1 / q['k'])
    nn = np.stack([-gx, np.ones_like(gx), -gz], -1)
    nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    pl = np.stack(np.gradient(suelo(x, z).astype(F32), 1 / q['k'])[::-1], -1)
    n0 = np.stack([-pl[..., 0], np.ones_like(gx), -pl[..., 1]], -1)
    n0 /= np.linalg.norm(n0, axis=-1, keepdims=True)
    L, L0 = (nn @ SOL), (n0 @ SOL)
    v = np.clip(.66 + (L - L0) * 5.2, 0, 1) * np.clip(.35 + .80 * L0, 0, 1)                                    # se exagera el grano, no la cuesta
    v = np.clip(v + .10 * (g.fbm(9, 4) - .5), 0, 1)[..., None]
    T = c_(84, 98, 138) + (c_(238, 230, 214) - c_(84, 98, 138)) * v ** .92
    T = mix(T, c_(150, 160, 190), .30 * smooth(.45, .75, g.fbm(3, 3))[..., None])
    if fino:
        so, cl = huellas(x, z, n)
        T = mix(T, c_(246, 238, 220), (.8 * np.clip(cl, 0, 1) * (1 - so))[..., None])
        T = mix(T, c_(66, 82, 126) * (.92 + .22 * g.fbm(40, 2))[..., None], (.94 * so)[..., None])
    ru = (np.pi * 0 + .10 + .5 * (ruido(x / 3, z / 1.5, seed + 9, 2) - .5)).astype(F32)
    if fino:
        pi = np.zeros(x.shape, bool)
        pi[(np.abs(z) < .34) & (x > -17.6)] = True
    else:
        pi = np.zeros(x.shape, bool)
    mano = [(26, 120, None), (13, 90, 14), (7, 64, 13), (4.2, 44, 14)] if fino else [(30, 110, None), (15, 80, 14), (8, 54, 13)]
    if len(sys.argv) > 1 and sys.argv[1] == 'boceto':
        cv2.imwrite(f'{MO.SALIDA}b_cresta{seed}.jpg', np.clip(T, 0, 255).astype(np.uint8)[..., ::-1])
        return None
    R, C = FO.pinta(T, np.full(x.shape, 2, np.uint8), ru, seed, mano=mano, foco=pi if pi.any() else None, punta=((2.6, 26, 9),), firme=np.full(x.shape, 1.2, F32), base=FO.lienzo(q['W'], q['H'], (74, 84, 116)))
    cv2.imwrite(f'{MO.SALIDA}b_cresta{seed}.jpg', np.clip(cv2.resize(C, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), 0, 255).astype(np.uint8)[..., ::-1])
    import migra as MG
    P = MG.estira(R, 4)
    X, Z = P[..., 0] / q['k'] + q['x0'], P[..., 1] / q['k'] + q['z0']
    i, j = np.clip(P[..., 1].astype(int), 0, q['H'] - 1), np.clip(P[..., 0].astype(int), 0, q['W'] - 1)
    Y = suelo(X, Z) + n[i, j] * (1.0 if fino else .5)
    return dict(P=np.stack([X, Y, Z], -1).astype(F32), w=(R['w0'] / q['k']).astype(F32), c=R['c0'].astype(F32), sem=R['sem'], seco=R['seco'], fase=R['fase'], lejos=np.full(len(X), 0 if fino else 1, np.uint8))


if __name__ == '__main__':
    o = [pieza(A, True, 31), pieza(B, False, 37)]
    if o[0] is not None:
        o = o[::-1]                                                                                     # primero lo de lejos… que aquí es lo más cercano a nosotros
        np.savez(MO.CACHE + 'cresta.npz', **{k: np.concatenate([q[k] for q in o]) for k in o[0]})
        print({k: len(q['w']) for k, q in zip(('falda', 'filo'), o)})
