"""serie.py — animación pintada: una secuencia de posturas, y cada una se pinta a trazos encima de la anterior, como en un cristal.

El pincel solo toca lo que cambia: lo que no se mueve no parpadea, y lo que se mueve hierve un poco, porque está vuelto a pintar a mano.
"""
import os
import pickle

import cv2
import numpy as np

from base import F32, Ctx, blur, lum
from motor import MONT, SS, H, U, W, Acto, Fajos, centros, elige, une
from pintor import RUMBO, Registro, dibuja, pasada, reduce_caja

PASADAS = [(15, 60, 17), (8.5, 52, 13), (4.6, 46, 12), (3.0, 40, 12)]
PUNTA = [(2.0, 34, 8.5, .5)]                                                          # y desde cuánto foco se usa


class _C:
    """lo justo de un contexto para que la pasada siembre en un recorte"""

    def __init__(self, sem):
        self.U, self.rng = U, np.random.default_rng(sem)


_N = {}


def _ruido():
    if not _N:
        g = Ctx(W, H, 31)
        _N.update(a=g.fbm(3, 3) - .5, b=g.fbm(4, 2) * 7, c=g.fbm(5, 2) - .5)
    return _N


def orienta(T, reg, rumbo, y0, x0):
    n = _ruido()
    a, b, c = (n[k][y0:y0 + T.shape[0], x0:x0 + T.shape[1]] for k in 'abc')
    l = blur(lum(T), 1.4 * U)
    gy, gx = np.gradient(l)
    xx, yy, xy = blur(gx * gx, 3.2 * U), blur(gy * gy, 3.2 * U), blur(gx * gy, 3.2 * U)
    ang = .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2
    d = np.where(reg == 1, b, RUMBO[reg] + a * .9)
    if rumbo is not None:
        q = np.nan_to_num(rumbo.astype(F32), nan=9)
        d = np.where(q < 8, q + c * .5, d)
    return np.where(np.sqrt(np.maximum(xx + yy, 0)) > 1.3 / U, ang, d).astype(F32)


def repinta(C, diente, T, reg, rumbo, m, sem, R, pasadas=PASADAS, foco=None, punta=PUNTA):
    """pinta sobre C (a SS) lo que falta para parecerse a T dentro de m, y lo apunta en R"""
    y, x = np.nonzero(m)
    if not len(y):
        return
    q = int(24 * U)
    y0, y1, x0, x1 = max(0, y.min() - q), min(H, y.max() + q), max(0, x.min() - q), min(W, x.max() + q)
    s = np.s_[y0:y1, x0:x1]
    t, g, mk = T[s].astype(F32), reg[s], m[s]
    c = C[y0 * SS:y1 * SS, x0 * SS:x1 * SS]
    th = orienta(t, g, None if rumbo is None else rumbo[s], y0, x0)
    k = _C(sem)
    todo = [(p, mk, f) for f, p in enumerate(pasadas, 2)] + ([(p[:3], mk & (foco[s] > p[3]), 6) for p in punta] if foco is not None else [])
    for (w, tol, thr), mm, fase in todo:
        if not mm.any():
            continue
        p = pasada(k, c, SS, t, g, th, w, tol, thr, None, mm)
        if p is None:
            continue
        P = p['P'] + np.array((x0, y0), F32)
        q0 = R.np
        R.anade(P, p['cnt'], p['w'], p['w'], p['col'], p['col'], 0, fase, p['sem'], .10 if w < 6 else .28, 1)
        b = R.bloques[-1]
        d = {z: b[z] for z in Registro.CAMPOS}
        d['ini'], d['P'] = d['ini'] - q0, R.P[-1]
        dibuja(C, d, 0, len(p['cnt']), diente, SS, U)


def _guarda(f, *q):
    with open(f + '.tmp', 'wb') as h:
        pickle.dump(q, h, 4)
    os.replace(f + '.tmp', f)


def _abre(f):
    with open(f, 'rb') as h:
        return pickle.load(h)


def cubre(clave, L, C0, tau, cola=.25, rehaz=False, hasta=4):
    """un cuadro entero pintado sobre otro lienzo que no es el suyo: sus trazos, con su segundo, y un repaso donde el de debajo se cuele. → Acto"""
    f = os.path.join(MONT, clave + '.pkl')
    if os.path.exists(f) and not rehaz:
        return Acto(*_abre(f))
    C = C0.astype(F32).copy()
    a = Acto(L.r, tau)
    dibuja(C, a.r, 0, len(a.t), L.ac.diente, SS, U)
    T = L.limpio()
    R = Registro()
    m = blur(np.abs(reduce_caja(C, SS) - T).max(-1), 2) > 9
    repinta(C, L.ac.diente, T, L.reg, L.ru, m, 77, R, [(17, 60, 14), (8.5, 52, 12), (4.6, 46, 12)])
    r = R.junta()
    if len(r['cnt']):
        # cada repaso, un poco después de lo último que cayó por ahí
        z = np.full((H // 20 + 1, W // 20 + 1), -99.)
        c = centros(a.r)
        i = (c[:, 1] // 20).astype(int).clip(0, H // 20), (c[:, 0] // 20).astype(int).clip(0, W // 20)
        g = a.r['fase'] <= hasta
        np.maximum.at(z, (i[0][g], i[1][g]), a.t[g])
        c = centros(r)
        t = z[(c[:, 1] // 20).astype(int).clip(0, H // 20), (c[:, 0] // 20).astype(int).clip(0, W // 20)]
        t = np.where(t < 0, a.t.max(), t) + cola * np.random.default_rng(3).random(len(t))
        a = Acto(une(a.r, r), np.concatenate([a.t, t]))
    print(f'    {clave}: {len(a.t)} trazos', flush=True)
    _guarda(f, a.r, a.t)
    return a


def _toca(r, m):
    """qué trazos pisan la máscara (m: bool, W × H)"""
    P = r['P']
    z = m[np.clip(P[:, 1].astype(int), 0, H - 1), np.clip(P[:, 0].astype(int), 0, W - 1)]
    return np.logical_or.reduceat(z, r['ini'])


def pinta_serie(clave, C0, diente, cuadros, fondo=None, rehaz=False, umbral=9, reparte=.05, limpio=None, antes=None, **k):
    """cuadros: iterable de dict(t, pon, [tau, pasadas]). pon(B) → T, reg, rumbo, foco, zona: el objetivo sobre el fondo B y hasta dónde llega lo que se mueve.
    fondo: Acto que se está pintando a la vez, por detrás. limpio: el lienzo de partida sin las figuras que ya hubiera en él; antes: dónde estaban. tau(centros, fase) → segundos, si esa postura no se pinta de golpe. → Acto"""
    f = os.path.join(MONT, clave + '.pkl')
    if cuadros is None or (os.path.exists(f) and not rehaz):
        return Fajos(_abre(f)[0])
    C, F = C0.astype(F32).copy(), Fajos()
    Bc = C.copy() if limpio is None else limpio.astype(F32)
    B, ant, zan, i0 = reduce_caja(Bc, SS), None, np.zeros((H, W), bool) if antes is None else antes, 0
    g = np.random.default_rng(1)
    for i, q in enumerate(cuadros):
        t, j0 = q['t'], i0
        if fondo is not None:
            i1 = int(np.searchsorted(fondo.t, t, 'right'))
            if i1 > i0:
                dibuja(Bc, fondo.r, i0, i1, diente, SS, U)
                B = reduce_caja(Bc, SS)
        T, reg, rumbo, foco, zona = q['pon'](B)
        T = np.clip(T, 0, 255).astype(F32)
        zo = cv2.dilate((zona | zan).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        if fondo is not None:
            if i1 > i0:
                r = elige(fondo.r, np.arange(i0, i1))
                p = _toca(r, zo) & ('tau' not in q)                          # la primera postura espera a que el fondo pase: él va a su aire
                fu, r = elige(r, ~p), elige(r, p)
                F.mete(fu, fondo.t[i0:i1][~p])
                dibuja(C, r, 0, len(r['cnt']), diente, SS, U)
                dibuja(C, fu, 0, len(fu['cnt']), diente, SS, U)
                F.mete(r, np.full(len(r['cnt']), t - 1e-4))
            i0 = i1
        if ant is None or fondo is not None:
            ant = reduce_caja(C, SS) if ant is None else np.where(zo[..., None], ant, T)
        d = blur(np.abs(T - ant).max(-1), 1.2)
        m = cv2.dilate((d > umbral).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) > 0
        m &= zo
        # y lo que se quedó mal: una cola de trazo que ya no tapa nada, o lo que el fondo haya pisado
        e = np.abs(blur(reduce_caja(C, SS) - T, 2.2)).max(-1)
        m |= zo & cv2.dilate((e > 15).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        R = Registro()
        repinta(C, diente, T, reg, rumbo, m, 1000 + (0 if q.get('quieto') else i % 3), R, foco=foco, **{**k, **q.get('op', {})})
        if len(R):
            r = R.junta()
            n = len(r['cnt'])
            if 'tau' in q:
                ts = q['tau'](centros(r), r['fase'])
            elif fondo is not None and i1 > j0 and _toca(elige(fondo.r, np.arange(j0, i1)), zo).any():        # el fondo le ha pasado por encima: se rehace en el mismo fotograma, y no se ve el hueco
                ts = t - 5e-5 + 4e-5 * np.arange(n) / n
            else:                                                                 # si no, en dos fotogramas, y en su orden
                ts = t + reparte * np.arange(n) / n
            F.mete(r, ts)
        ant, zan = T, zona
        if i % 10 == 0:
            print(f'    {clave} {i} · t={t:.2f} · {len(R)} trazos', flush=True)
    if fondo is not None and i0 < len(fondo.t):
        F.mete(elige(fondo.r, np.arange(i0, len(fondo.t))), fondo.t[i0:])
    print(f'    {clave}: {sum(len(x["t"]) for x in F.f)} trazos', flush=True)
    _guarda(f, F.f)
    return F
