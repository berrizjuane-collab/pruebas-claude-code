"""lienzo.py — de una imagen objetivo a un cuadro: las etapas 2 a 7 de la especificación «pincel seco sobre fondo oscuro».

Usa el pintor del Nanga Parbat (pintor.py, acabado.py), con dos cambios:
  · se empieza sobre fondo oscuro de verdad y no sobre la imagen desenfocada: en pantalla se ve pintar desde el primer trazo
  · una pasada más, de 2 U, solo donde `detalle` lo pide: ojos, bocas y manos
"""
import time

import numpy as np
from PIL import Image

from acabado import Acabado, FONDO, TIZA
from base import F32, Ctx, blur
from pintor import PASADAS, PINCEL, SECO, Registro, dibuja, orientacion, pasada

NOCHE = dict(fondo=np.array((13, 14, 26), F32), tiza=np.array((190, 200, 228), F32), k_tiza=0.62, k_hueco=0.95)
ALBA = dict(fondo=np.array((34, 36, 48), F32), tiza=np.array((246, 228, 208), F32), k_tiza=0.9)
DIA = dict(fondo=FONDO, tiza=TIZA)


def camino(puntos, ruido=0.028, sueltos=0.08):
    """orden de pintado: al azar, pero alrededor de un foco que recorre `puntos` (u, v), como la atención de quien pinta"""
    c = np.array(puntos, float)
    d = np.concatenate([[0], np.cumsum(np.hypot(*(np.diff(c, axis=0) * (1.7, 1.0)).T))])
    tt = np.linspace(0, 1, 300)
    X = np.stack([np.interp(tt, d / d[-1], c[:, i]) for i in (0, 1)], -1)

    def clave(u, v, reg, rng):
        k = np.empty(len(u))
        for a in range(0, len(u), 20000):
            q = slice(a, a + 20000)
            k[q] = tt[(((u[q, None] - X[None, :, 0]) * 1.7) ** 2 + (v[q, None] - X[None, :, 1]) ** 2).argmin(1)]
        k += rng.normal(0, ruido, len(u))
        s = rng.random(len(u)) < sueltos
        k[s] = rng.random(int(s.sum()))
        return k
    return clave


def reduce_lanczos(C, W, H):
    a = np.stack([np.asarray(Image.fromarray(C[..., i], 'F').resize((W, H), Image.LANCZOS)) for i in range(3)], -1)
    return np.clip(a, 0, 255)


def pinta(T, reg, seed=1, SS=2, rumbo=None, detalle=None, protege=None, orden=None, tono=DIA, desnudo=None, registro=None, fino=2, log=print):
    """T float32 0–255, reg uint8 → cuadro terminado. `desnudo`: máscara donde no se pinta (el lienzo queda a la vista).
    El acabado se calcula `fino` veces más grande y se promedia: con pocos píxeles, el grano parecería nieve (§8)."""
    t0 = time.time()
    H, W = reg.shape
    ctx = Ctx(W, H, seed)
    U = ctx.U
    gr = lambda a: None if a is None else np.repeat(np.repeat(a, fino, 0), fino, 1)
    ac = Acabado(Ctx(W * fino, H * fino, seed + 1), gr(reg), protege=gr(protege), **tono)
    ac = ac.reducido(fino) if fino > 1 else ac
    # el lienzo antes de empezar: fondo oscuro dado a brochazos
    f = np.ones((H, W, 3), F32) * tono['fondo'] * (0.80 + 0.40 * ctx.fbm(3.0, 4))[..., None]
    C = np.repeat(np.repeat(np.clip(f, 0, 255), SS, 0), SS, 1).astype(F32)
    R, n = Registro(), 0
    th = orientacion(ctx, T, reg, rumbo)
    fases = [(k, wU, tol, thr, None if desnudo is None else ~desnudo) for k, (wU, tol, thr) in enumerate(PASADAS, 1)]
    if detalle is not None:
        fases.append((6, 2.0, 34, 9, detalle > 0.5))
        if (detalle > 1.5).any():
            fases.append((7, 1.35, 30, 7, detalle > 1.5))
    for k, wU, tol, thr, m in fases:
        p = pasada(ctx, C, SS, T, reg, th, wU, tol, thr, orden, m)
        if p is None:
            continue
        r = Registro()
        r.anade(p['P'], p['cnt'], p['w'], p['w'], p['col'], p['col'], PINCEL, k, p['sem'], SECO.get(k, 0.08), 0)
        dibuja(C, r.junta(), 0, len(p['cnt']), ac.diente, SS, U)
        n += len(p['cnt'])
        if registro:
            R.anade(p['P'], p['cnt'], p['w'], p['w'], p['col'], p['col'], PINCEL, k, p['sem'], SECO.get(k, 0.08), 0)
        log(f'  pasada {k} ({wU} U): {len(p["cnt"])} trazos [{time.time() - t0:.0f} s]')
    img = ac.aplica(reduce_lanczos(C, W, H))
    if registro:
        np.savez(registro, W=W, H=H, SS=SS, U=U, **R.junta())
    log(f'  {n} trazos · {time.time() - t0:.0f} s')
    return img.astype(np.uint8)
