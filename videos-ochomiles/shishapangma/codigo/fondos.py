"""fondos.py — pintar un cuadro: del boceto a la lista de pinceladas, en su orden.

`pinta` sirve para un paisaje entero o para media pantalla; `agua` pinta lo que el lago devuelve, siempre con el pincel tumbado.
"""
import time

import cv2
import numpy as np

import motor as MO
from base import F32, Ctx, blur, lum, mix, smooth
from pintor import dibuja, orientacion, pasada

SECO = [0, .78, .62, .46, .30, .18]
c_ = lambda *a: np.array(a, F32)


def mosaico(W, H):
    """el grano del papel de la película, repetido hasta llenar un lienzo de otra medida"""
    d = MO.diente()
    return np.tile(d, (H // d.shape[0] + 1, W // d.shape[1] + 1))[:H, :W].copy()


def lienzo(W, H, color=(16, 28, 66), seed=11):
    """la imprimación, a brochazos: azul de noche"""
    g = Ctx(W, max(H, 540), seed)
    a = np.ones((max(H, 540), W, 3), F32) * np.array(color, F32) * (.80 + .40 * g.fbm(3.0, 4))[..., None]
    n = blur(g.rng.standard_normal((max(H, 540), W), dtype=F32), 44 * MO.U, 2.2 * MO.U)
    return np.clip(a * (1 + .09 * np.clip(n / n.std(), -2, 2))[..., None], 0, 255)[:H]


def _z(p, k, seco):
    n = len(p['cnt'])
    u = lambda x, t: np.full(n, x, t)
    return dict(P=p['P'], ini=np.concatenate([[0], np.cumsum(p['cnt'])[:-1]]).astype(np.int64), cnt=p['cnt'].astype(np.int32), w0=u(p['w'], F32), w1=u(p['w'], F32), c0=p['col'], c1=p['col'].copy(), tipo=u(0, np.uint8), fase=u(k, np.uint8), sem=p['sem'], seco=u(seco, F32), masc=u(0, np.int8))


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
        z = _z(p, k, SECO[min(k, 5)])
        dibuja(C, z, 0, len(z['cnt']), d, MO.SS, MO.U)
        out.append(z)
    if log:
        print('  trazos', [len(z['cnt']) for z in out], f'{time.time() - t0:.0f} s', flush=True)
    return MO.junta(*out), C


# ---------------------------------------------------------------- el agua
#          ancho, tolerancia, umbral, largo
AGUA = [(40, 150, None, 9.0), (21, 105, 13, 8.0), (11.5, 84, 12.5, 7.0), (6.4, 70, 13.5, 6.5), (3.8, 60, 17.5, 6.0)]


def devuelve(T, fondo=(14, 42, 92), hondo=.20, tinte=(.80, .87, .97), alto=540):
    """lo que el agua refleja: el cuadro de arriba, del revés, más oscuro y más azul cuanto más cerca de quien mira. T: la mitad de arriba"""
    A = T[::-1][:alto].astype(F32)
    y = (np.arange(A.shape[0], dtype=F32) / 540)[:, None, None]
    return A * c_(*tinte) * (1 - hondo * (.35 + .9 * y)) + c_(*fondo) * hondo * (.35 + .9 * y)


def pinta_agua(A, seed=9, base=None, log=True, mano=None, solo=None, corre=None):
    """pinceladas largas y tumbadas. Cada una guarda además cuánto se aparta su color del reflejo, para poder repintarla cuando el agua se mueve"""
    H, W = A.shape[:2]
    t0 = time.time()
    ctx = Ctx(W, max(H, 540), seed)
    ctx.U = MO.U
    C = (np.repeat(np.repeat(lienzo(W, H, seed=seed) if base is None else base, MO.SS, 0), MO.SS, 1) if base is None or base.shape[0] == H else base).astype(F32).copy()
    d = mosaico(W, H)
    g = Ctx(W, max(H, 540), seed + 1)
    th = ((g.fbm(5, 3, .5, 2.0) - .5) * .20).astype(F32)[:H]
    reg = np.full((H, W), 4, np.uint8)
    T = _ondulada(A, ctx) if corre is None else corre
    out = []
    for k, (w, tol, thr, la) in enumerate(mano or AGUA, 1):
        p = pasada(ctx, C, MO.SS, T, reg, th, w, tol, thr, None, solo, la)
        if p is None:
            continue
        z = _z(p, k, SECO[min(k, 5)])
        dibuja(C, z, 0, len(z['cnt']), d, MO.SS, MO.U)
        out.append(z)
    R = MO.junta(*out)
    if log:
        print('  trazos de agua', [len(z['cnt']) for z in out], f'{time.time() - t0:.0f} s', flush=True)
    return R, C


def _ondulada(A, ctx):
    H, W = A.shape[:2]
    q = onda(np.arange(W, dtype=F32)[None] * np.ones((H, 1), F32), np.arange(H, dtype=F32)[:, None] * np.ones((1, W), F32), 0.0)
    y, x = np.mgrid[0:H, 0:W].astype(F32)
    return cv2.remap(A.astype(F32), x + q[0], np.abs(y + q[1]), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


_OL = np.random.default_rng(2005)
_OLAS = np.stack([_OL.uniform(.6, 1.9, 9), _OL.uniform(-.55, .55, 9), _OL.uniform(.55, 1.35, 9), _OL.random(9) * 6.283, _OL.uniform(.6, 1.0, 9)], 1)


def onda(x, d, t, viento=1.0):
    """cuánto se corre el reflejo en cada sitio: x, y de pantalla; d: píxeles por debajo de la orilla. → (dx, dy). Lejos tiembla menudo; cerca, ancho"""
    e = np.sqrt(np.maximum(d, 0) + 6.0)                                        # la perspectiva: junto a la orilla las ondas se aprietan
    s = np.zeros_like(x, F32)
    for a, b, om, fa, am in _OLAS:
        s += am * np.sin(a * 2.35 * e + b * x / (5.5 + .60 * e) + om * 1.15 * t + fa + 1.2 * np.sin(x / 260 + fa * 3 + .11 * t))
    s /= 3.0
    am = viento * (.35 + .030 * np.maximum(d, 0))
    return (am * .55 * np.roll(s, 7, -1) if s.ndim == 2 else am * .55 * s).astype(F32), (am * s).astype(F32)


def guarda(nombre, R, C=None):
    np.savez(f'{MO.CACHE}v_{nombre}.npz', **R)
    if C is not None:
        np.save(f'{MO.CACHE}v_{nombre}.npy', np.clip(C + .5, 0, 255).astype(np.uint8))


def trazos(nombre):
    d = np.load(f'{MO.CACHE}v_{nombre}.npz')
    return {k: d[k] for k in d.files}


def cuadro(nombre):
    return np.load(f'{MO.CACHE}v_{nombre}.npy')
