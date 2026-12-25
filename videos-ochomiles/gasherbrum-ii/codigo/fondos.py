"""fondos.py — los paisajes, pintados una vez y guardados pincelada a pincelada.

    python3 fondos.py d1 d2 abajo …     → cache/v_<nombre>.npz (los trazos, en su orden) y .npy (el lienzo acabado)
"""
import os
import sys
import time

import cv2
import numpy as np

import motor as MO
import valle as VA
from base import F32, Ctx, blur, lum, mix, smooth
from pintor import dibuja, orientacion, pasada

SECO = [0, .78, .62, .46, .30, .18]


def mosaico(W, H):
    """el grano del papel de la película, repetido hasta llenar un lienzo de otra medida"""
    d = MO.diente()
    return np.tile(d, (H // d.shape[0] + 1, W // d.shape[1] + 1))[:H, :W].copy()


def lienzo(W, H, color=(30, 40, 78), seed=11):
    """la imprimación, a brochazos"""
    g = Ctx(W, H, seed)
    a = np.ones((H, W, 3), F32) * np.array(color, F32) * (.80 + .40 * g.fbm(3.0, 4))[..., None]
    n = blur(g.rng.standard_normal((H, W), dtype=F32), 44 * MO.U, 2.2 * MO.U)
    return np.clip(a * (1 + .09 * np.clip(n / n.std(), -2, 2))[..., None], 0, 255)


def pinta(T, reg, ru=None, seed=5, mano=None, base=None, solo=None, foco=None, punta=((2.3, 34, 10),), log=True, firme=None):
    """→ registro de trazos (de grueso a fino, cada pasada barajada) y lienzo a SS"""
    H, W = reg.shape
    t0 = time.time()
    ctx = Ctx(W, H, seed)
    ctx.U = MO.U
    C = np.repeat(np.repeat(lienzo(W, H) if base is None else base, MO.SS, 0), MO.SS, 1).astype(F32) if base is None or base.shape[0] == H else base.astype(F32).copy()
    d = mosaico(W, H)
    th = orientacion(ctx, T, reg, ru, firme)
    out = []
    for k, (w, tol, thr) in enumerate(list(mano or MO.MANO) + (list(punta) if foco is not None else []), 1):
        m = solo if k <= len(mano or MO.MANO) else (foco if solo is None else foco & solo)
        p = pasada(ctx, C, MO.SS, T, reg, th, w, tol, thr, None, m)
        if p is None:
            continue
        n = len(p['cnt'])
        u = lambda x, t: np.full(n, x, t)
        z = dict(P=p['P'], ini=np.concatenate([[0], np.cumsum(p['cnt'])[:-1]]).astype(np.int64), cnt=p['cnt'].astype(np.int32), w0=u(p['w'], F32), w1=u(p['w'], F32), c0=p['col'], c1=p['col'], tipo=u(0, np.uint8), fase=u(k, np.uint8), sem=p['sem'], seco=u(SECO[min(k, 5)], F32), masc=u(0, np.int8))
        dibuja(C, z, 0, n, d, MO.SS, MO.U)
        out.append(z)
    if log:
        print('  trazos', [len(z['cnt']) for z in out], f'{time.time() - t0:.0f} s', flush=True)
    return MO.junta(*out), C


def guarda(nombre, R, C):
    np.savez(f'{MO.CACHE}v_{nombre}.npz', **R)
    np.save(f'{MO.CACHE}v_{nombre}.npy', np.clip(C + .5, 0, 255).astype(np.uint8))
    cv2.imwrite(f'{MO.CACHE}v_{nombre}.jpg', np.clip(cv2.resize(C, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), 0, 255).astype(np.uint8)[..., ::-1])


def trazos(nombre):
    d = np.load(f'{MO.CACHE}v_{nombre}.npz')
    return {k: d[k] for k in d.files}


def cuadro(nombre):
    return np.load(f'{MO.CACHE}v_{nombre}.npy')


def de_noche(T, reg, D=None):
    """el mismo sitio cuando ya solo alumbran las estrellas: la nieve guarda un resto de luz y lo demás es silueta"""
    H, W = reg.shape
    l = lum(T) / 255
    y = (np.arange(H, dtype=F32) / H)[:, None]
    cielo = mix(np.array((9, 12, 34), F32), np.array((27, 38, 84), F32), (smooth(.0, .66, y) ** 1.4)[..., None])
    mon = mix(np.array((11, 14, 32), F32), np.array((74, 92, 146), F32), (np.clip(l * 1.25 - .22, 0, 1) ** 1.7)[..., None])
    q = blur((reg <= 1).astype(F32), 1.2)[..., None]
    return np.clip(mon * (1 - q) + np.broadcast_to(cielo, T.shape) * q, 0, 255).astype(F32)


def de_cerca(nombre):
    """lo lejano del relieve y, delante, la nieve que se pisa → T, regiones, rumbo del pincel"""
    import camaras as CM
    import capas as CA
    import nieve as NI
    T, reg, ru, D = VA.vista(nombre)
    if nombre == 'cima':
        o, m, f, hor, cx = CM.cima75()
        cam = CA.camara(o, f, hor, cx, o + m)
        N, rn, mn, _ = NI.nieve(cam, CM.cresta, (-4.6, 6.0, -11.0, -1.1), .016, CM.SOL_E, (252, 240, 218), (104, 126, 188), (.9, -.42), 3)
    else:
        cam = CA.camara(CM.OJO11, CM.F11, CM.HOR11, 960.0)
        N, rn, mn, _ = NI.nieve(cam, CM.glaciar, (-30, 34, -60, -1.6), .06, (.62, -.47, .10), (212, 212, 220), (96, 112, 160), (.96, -.10), 5, 2.3, 2.8)
        d = smooth(15, 34, _)[..., None]                                       # se funde con el glaciar de verdad
        N = N * (1 - d) + T * d
    a = blur(mn.astype(F32), .7)[..., None]
    T = T * (1 - a) + N * a
    return np.clip(T, 0, 255).astype(F32), np.where(mn, 3, reg).astype(np.uint8), np.where(mn, rn, ru).astype(F32), mn


if __name__ == '__main__':
    if sys.argv[1] in ('cima', 'invierno'):
        T, reg, ru, mn = de_cerca(sys.argv[1])
        if len(sys.argv) > 2:                                                  # solo el boceto
            cv2.imwrite(sys.argv[2], T[..., ::-1].astype(np.uint8))
            sys.exit()
        np.save(f'{MO.CACHE}T_{sys.argv[1]}.npy', T.astype(np.uint8))
        R, C = pinta(T, reg, ru, seed=len(sys.argv[1]) * 31, firme=np.where((reg == 2) | (reg == 4), 3.0, np.where(reg == 3, 1.6, 1.0)).astype(F32))
        guarda(sys.argv[1], R, C)
        sys.exit()
    if sys.argv[1] == 'noche':
        T, reg, ru, D = VA.vista('d8')
        R, C = pinta(de_noche(T, reg, D), np.where(reg == 1, 0, reg).astype(np.uint8), ru, seed=77, firme=np.where((reg == 2) | (reg == 4), 3.0, 1.0).astype(F32), mano=[(30, 60, None), (15, 46, 5), (8, 38, 4.5), (4.6, 32, 4)], base=lienzo(reg.shape[1], reg.shape[0], (16, 21, 50)))
        guarda('noche', R, C)
        sys.exit()
    for n in sys.argv[1:]:
        T, reg, ru, D = VA.vista(n)
        R, C = pinta(T, reg, ru, seed=sum(map(ord, n)), firme=np.where((reg == 2) | (reg == 4), 3.0, 1.0).astype(F32))
        guarda(n, R, C)
        print(n, len(R['cnt']), 'trazos', flush=True)
