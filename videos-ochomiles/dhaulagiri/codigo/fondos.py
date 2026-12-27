"""fondos.py — cómo se pinta un paisaje: una vez, y guardado pincelada a pincelada. Qué paisajes, en vistas.py."""
import os
import time

import cv2
import numpy as np

import motor as MO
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
