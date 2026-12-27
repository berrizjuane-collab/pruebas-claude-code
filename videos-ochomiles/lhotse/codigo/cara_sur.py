"""cara_sur.py — la pared que nadie mira. Sus pinceladas, clavadas en el relieve; el sitio de los 8 200 m, pintado de cerca; y a qué altura del
sol le llega la luz a cada trazo.

La forma grande es la del relieve. El detalle de menos de treinta metros (canales, espolones) y toda la pared de cerca los inventa el pincel.
Ejes del sitio: x = a la derecha de quien mira la pared, y = arriba, z = hacia fuera, en metros. La pared se planta ahí con 66 grados.
"""
import os

import cv2
import numpy as np
from numba import njit, prange

import cumbre as CU
import motor as MO
import mundo as MU
import relieve as R
import superficie as S
from base import F32, blur, lum, mix, smooth

c_ = lambda *a: np.array(a, F32)
BETA = np.radians(66.0)
ARR = np.array((0, np.sin(BETA), -np.cos(BETA)))                                          # pared arriba
FU = np.array((0, np.cos(BETA), np.sin(BETA)))                                           # hacia fuera
XE = np.array((1.0, 0, 0))
MIRA = 151.8                                                                             # hacia dónde mira la pared en ese punto, medido en el relieve
SUR = 189.5                                                                              # a cuántos metros al sur de la cumbre baja de los 8 200
SUBE = .50 / 2.6                                                                         # metros por segundo: lo que sube quien sube
DIA = 289                                                                                # 16 de octubre
_L = {}

#        acimut, altura, (nieve, roca, mármol, oclusión): sombra y luz
HORAS = dict(
    sur_frio=(95, 42, (((34, 46, 84), (110, 130, 176)), ((14, 16, 30), (58, 58, 80)), ((38, 32, 40), (92, 78, 76)), (8, 10, 26))),
    sur_sol=(117, 24, (((70, 88, 140), (252, 234, 200)), ((36, 34, 52), (204, 152, 92)), ((104, 74, 42), (236, 176, 88)), (22, 28, 58))),
)


# ---------------------------------------------------------------- el sitio
def _ejes():
    if 'O' not in _L:
        x0, y0 = R.utm(S.CUMBRE[1], S.CUMBRE[0])
        s = CU.Suelo()
        z = blur(s.m['z'], 5.0)
        f = np.radians(MIRA)
        O = np.array((x0, y0 - SUR, float(s.muestra(z, np.array([x0]), np.array([y0 - SUR]))[0])))
        _L.update(O=O, X=np.array((-np.cos(f), np.sin(f), 0.0)), Z=np.array((np.sin(f), np.cos(f), 0.0)))
    return _L


def al_mundo(p):
    q = _ejes()
    p = np.asarray(p, float)
    return q['O'] + p[..., :1] * q['X'] + p[..., 1:2] * np.array((0, 0, 1.0)) + p[..., 2:] * q['Z']


def al_sitio(m):
    q = _ejes()
    d = np.asarray(m, float) - q['O']
    return np.stack([d @ q['X'], d[..., 2], d @ q['Z']], -1)


def en_pared(x, b, h=0.0):
    """x a la derecha, b pared arriba, h hacia fuera → ejes del sitio"""
    x, b, h = np.broadcast_arrays(np.asarray(x, float), np.asarray(b, float), np.asarray(h, float))
    return x[..., None] * XE + b[..., None] * ARR + h[..., None] * FU


def allana(la):
    """alrededor de quien trepa, el relieve de un metro se rinde al plano de la pared"""
    s = la.s
    z = s.m['z']
    O = _ejes()['O']
    j0, i0 = int((O[0] - CU.X0) / CU.P), int((CU.Y1 - O[1]) / CU.P)
    i, j = np.meshgrid(np.arange(i0 - 45, min(i0 + 36, z.shape[0])), np.arange(j0 - 45, j0 + 46), indexing='ij')
    p = al_sitio(np.stack([CU.X0 + (j + .5) * CU.P, CU.Y1 - (i + .5) * CU.P, z[i, j]], -1))
    b = -p[..., 2] / np.cos(BETA)
    d = np.hypot(np.maximum(np.abs(p[..., 0]) - 10, 0), np.maximum(np.abs(b) - 14, 0) * .6)
    n = z.copy()
    n[i, j] += ((-np.tan(BETA) * p[..., 2] - .25 - p[..., 1]) * (1 - smooth(.0, 15, d))).astype(z.dtype)
    x, y = la.h['Q'][..., 0], la.h['Q'][..., 1]
    k = (np.abs(x - O[0]) < 48).all(1) & (np.abs(y - O[1]) < 48).all(1)
    la.h['Q'][k, :, 2] += s.muestra(n - z, x[k], y[k])
    s.m = {**s.m, 'z': n}


# ---------------------------------------------------------------- el sol de ese día
def acimut(el):
    """por dónde anda el sol esa mañana cuando está a `el` grados"""
    la, de = np.radians(27.96), np.radians(-23.44 * np.cos(2 * np.pi * (DIA + 10) / 365.25))
    e = np.radians(el)
    return np.degrees(np.arccos(np.clip((np.sin(de) - np.sin(e) * np.sin(la)) / (np.cos(e) * np.cos(la)), -1, 1)))


@njit(parallel=True, fastmath=True, cache=True)
def _tope(z, i0, i1, j0, j1, sx, sy, p, n):
    """tangente de lo más alto que tapa el horizonte hacia (sx, sy)"""
    o = np.empty((i1 - i0, j1 - j0), np.float32)
    H, W = z.shape
    for a in prange(i0, i1):
        for b in range(j0, j1):
            m, d, z0 = -1.0, 1.5 * p, z[a, b]
            for _ in range(n):
                x, y = b + sx * d / p, a - sy * d / p
                if x < 0 or y < 0 or x >= W - 1 or y >= H - 1:
                    break
                u, v = int(x), int(y)
                e, f = x - u, y - v
                h = (z[v, u] * (1 - e) + z[v, u + 1] * e) * (1 - f) + (z[v + 1, u] * (1 - e) + z[v + 1, u + 1] * e) * f
                t = (h - z0) / d
                if t > m:
                    m = t
                d += max(p, .02 * d)
            o[a - i0, b - j0] = m
    return o


def alba():
    """mapa (malla grande) de la altura del sol, en grados, a la que cada sitio de la cara sur recibe la primera luz; 90 = esa mañana, ninguna"""
    f = MO.CACHE + 'alba_sur.npz'
    if not os.path.exists(f):
        z = S.malla_viva()['z']
        x0, y0 = R.utm(S.CUMBRE[1], S.CUMBRE[0])
        j0, j1 = int((x0 - 3600 - S.X0) / S.P), int((x0 + 3000 - S.X0) / S.P)
        i0, i1 = int((S.Y1 - y0 - 500) / S.P), min(int((S.Y1 - y0 + 6200) / S.P), z.shape[0] - 2)
        els = np.array((-1.0, 0, 1, 2, 3, 4.5, 6, 8, 10, 13, 16, 20, 24, 28), float)
        zb = blur(z, .7)
        gy, gx = np.gradient(zb, S.P)
        gx, gy = gx[i0:i1, j0:j1], gy[i0:i1, j0:j1]
        o = np.full((i1 - i0, j1 - j0), 90.0, F32)
        ant = None
        for k, e in enumerate(els):
            a = np.radians(acimut(max(e, 0)))
            tp = np.degrees(np.arctan(_tope(zb.astype(F32), i0, i1, j0, j1, np.sin(a), np.cos(a), S.P, 330)))
            cara = -gx * np.sin(a) * np.cos(np.radians(e)) + gy * np.cos(a) * np.cos(np.radians(e)) + np.sin(np.radians(e)) > .02
            m = np.where(cara, e - tp, -8.0)                                             # cuánto le falta (o le sobra) al sol para asomar
            if ant is not None:
                u = np.clip(-ant / np.maximum(m - ant, 1e-3), 0, 1)
                q = (m > 0) & (o > 89)
                o[q] = (els[k - 1] + (e - els[k - 1]) * u)[q]
            else:
                o[m > 0] = e
            ant = m
        np.savez(f, o=o, i0=i0, j0=j0)
    d = np.load(f)
    M = np.full(S.malla_viva()['z'].shape, 90.0, F32)
    i0, j0, o = int(d['i0']), int(d['j0']), d['o']
    M[i0:i0 + o.shape[0], j0:j0 + o.shape[1]] = o
    return M


# ---------------------------------------------------------------- la pared entera
def grande():
    """la siembra de toda la cara, del filo al glaciar"""
    f = MO.CACHE + 'siembra_sur.npz'
    if not os.path.exists(f):
        C = MU.tinta(*HORAS['sur_sol'])[0]
        B = MU.tinta(*HORAS['sur_frio'])[0]
        x, y = R.utm(S.CUMBRE[1], S.CUMBRE[0])
        h = MU.siembra(.62 * C + .38 * B, [(46, 0), (24, 10), (12.5, 10), (7.0, 11)], (x - 3300, y - 4300, x + 2700, y + 330), seed=61)
        den = (h['Q'][:, 2, 0] > CU.X0 + 12) & (h['Q'][:, 2, 0] < CU.X1 - 12) & (h['Q'][:, 2, 1] > CU.Y0 + 12) & (h['Q'][:, 2, 1] < CU.Y1 - 12)
        h = {k: v[~den] for k, v in h.items()}
        tonos(h, MU.tinta, MU._muestra, .62 * C + .38 * B)
        np.savez(f, **h)
    d = np.load(f)
    h = {k: d[k] for k in d.files}
    h['alba'] = MU._muestra(alba(), h['Q'][:, 2, 0], h['Q'][:, 2, 1])
    return h


def borde():
    """el primer término (una loma del lado sur, que se queda en sombra) y la cresta del este: solo se ven al final"""
    f = MO.CACHE + 'siembra_borde.npz'
    if not os.path.exists(f):
        C, B = MU.tinta(*HORAS['sur_sol'])[0], MU.tinta(*HORAS['sur_frio'])[0]
        x, y = R.utm(S.CUMBRE[1], S.CUMBRE[0])
        hs = []
        for niv, caja, sem in (([(26, 0), (13, 9), (7, 9), (4.0, 10)], (x - 1000, y - 5500, x + 1250, y - 4290), 62), ([(46, 0), (24, 10), (12.5, 10)], (x + 2690, y - 2100, x + 3700, y - 200), 63)):
            h = MU.siembra(.62 * C + .38 * B, niv, caja, seed=sem)
            tonos(h, MU.tinta, MU._muestra, .62 * C + .38 * B)
            h['alba'] = MU._muestra(alba(), h['Q'][:, 2, 0], h['Q'][:, 2, 1]) if sem == 63 else np.full(len(h['w']), 90, F32)
            hs.append(h)
        np.savez(f, **{k: np.concatenate([h[k] for h in hs]) for k in hs[0]})
    d = np.load(f)
    return {k: d[k] for k in d.files}


def tonos(h, tinta, mu, base):
    """cada trazo, con su color antes del sol y con sol"""
    x, y = h['Q'][:, 0, 0], h['Q'][:, 0, 1]
    c0 = mu(base, x, y)
    de, l0 = h['col'] - c0, lum(c0)[:, None]
    for q in HORAS:
        c = mu(tinta(*HORAS[q])[0], x, y)
        h['c_' + q] = np.clip(c + de * np.clip((lum(c)[:, None] + 20) / (l0 + 20), .3, 1.1), 0, 252).astype(F32)


# ---------------------------------------------------------------- la pared, de cerca
def cerca():
    """nieve dura en canales y roca en costillas: la pared a los 8 200 m, para verla a cinco metros"""
    f = MO.CACHE + 'pared_8200.npz'
    if not os.path.exists(f):
        r = np.random.default_rng(1989)
        p, mx, mb = .04, 27.0, 23.0
        nx, nb = int(2 * mx / p), int(2 * mb / p)
        X, B = np.meshgrid((np.arange(nx) + .5) * p - mx, (np.arange(nb) + .5) * p - mb)                      # filas: b (hacia arriba)

        def ru(sx, sb, giro=0.0):
            q = cv2.GaussianBlur(r.standard_normal((nb + 500, nx + 500)).astype(F32), (0, 0), sigmaX=sx / p, sigmaY=sb / p)
            if giro:
                q = cv2.warpAffine(q, cv2.getRotationMatrix2D((nx / 2 + 250, nb / 2 + 250), giro, 1), (nx + 500, nb + 500), borderMode=cv2.BORDER_REFLECT)
            q = q[250:-250, 250:-250]
            return (q - q.mean()) / q.std()
        # costillas de roca que bajan con la pared, cortadas por capas que buzan
        cos = .9 * ru(1.15, 5.0, 6) + .55 * ru(.45, 2.0, 8) + .25 * ru(.16, .55, 6)
        capa = ((B + .26 * X + .35 * ru(2.2, 1.0)) / 1.15) % 1.0
        rep = np.exp(-((capa - .5) / .13) ** 2)                                              # repisas: ahí se agarra la nieve
        libre = np.exp(-((X - .05 - .25 * np.sin(B / 3.1)) / 1.55) ** 4)                      # por donde trepa va nieve dura
        roca = smooth(.15, .75, cos - .75 * rep - 1.6 * libre + .25 * smooth(4, 14, np.abs(X)))
        fl = .75 * ru(.26, 2.6, 2) + .45 * ru(.11, 1.1, 2) + .35 * ru(.70, .22)
        hielo = smooth(.35, 1.25, .8 * ru(.75, 3.2, 3) + .5 * ru(.28, 1.3, 3)) * (1 - roca)            # donde el viento se llevó la nieve asoma hielo gris
        h = (1 - roca) * (.050 * fl + .10 * ru(1.6, 2.6)) + roca * (.30 + .20 * np.clip(cos, -1, 2.5) + .16 * (np.abs(capa * 2 - 1) ** .6 - .5) + .10 * ru(.20, .30) + .05 * ru(.07, .10))
        h = cv2.GaussianBlur(h.astype(F32), (0, 0), 1.0)
        hb, hx = np.gradient(h, p)
        n = np.stack([-hx, -hb, np.ones_like(h)], -1)                                         # en (x, pared arriba, fuera)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        q = _ejes()
        def di(az, el):
            a, e = np.radians(az), np.radians(el)
            v = np.array((np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)))
            v = np.array((v @ q['X'], v[2], v @ q['Z']))
            return np.array((v[0], v @ ARR, v @ FU))
        hue = np.clip((cv2.GaussianBlur(h, (0, 0), 9) - h) / .16, 0, 1)
        fino = np.clip(.5 + .22 * ru(.05, .09) + .16 * ru(.20, .45), 0, 1)
        out = {}
        for nom, l, (ns, nl), (rs, rl), (is_, il), ho in (
                ('sur_frio', .70 * smooth(.35, 1.0, n @ di(150, 70)) + .30 * smooth(.0, .85, n @ di(100, 8)), ((44, 60, 104), (156, 176, 216)), ((17, 19, 34), (78, 74, 94)), ((34, 50, 88), (98, 124, 168)), (10, 12, 28)),
                ('sur_sol', smooth(.10, .86, n @ di(117, 24)), ((88, 108, 162), (255, 243, 218)), ((46, 38, 48), (214, 164, 104)), ((74, 98, 148), (214, 222, 222)), (30, 32, 56))):
            C = mix(c_(*ns), c_(*nl), l[..., None]) * (.94 + .12 * (fino - .5))[..., None]
            K = mix(c_(*rs), c_(*rl), np.clip(l * (.72 + .5 * fino), 0, 1)[..., None]) * (.80 + .4 * fino)[..., None]
            veta = (smooth(.55, .9, fino) * smooth(.35, .75, np.abs(capa * 2 - 1)))[..., None]
            K = K * (1 + veta * c_(.16, .04, -.12))
            C = C + (mix(c_(*is_), c_(*il), l[..., None]) * (.90 + .20 * fino)[..., None] - C) * (.62 * hielo)[..., None]
            C = C + (K - C) * roca[..., None]
            out[nom] = np.clip(C * (1 - .46 * hue)[..., None] + c_(*ho) * (.42 * hue)[..., None], 0, 252).astype(F32)
        # pinceladas: en la nieve bajan con el canal; en la roca, a ratos con la capa y a ratos con la grieta
        def mu(m, x, b):
            x, b = np.ravel(x), np.ravel(b)                                                    # en renglones de mil: cv2 no admite más de 32 767 de una vez
            q = -len(x) % 1000
            u, v = (np.pad((a_ + m_) / p - .5, (0, q)).astype(F32).reshape(-1, 1000) for a_, m_ in ((x, mx), (b, mb)))
            o = cv2.remap(m, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            return o.reshape(u.size, -1)[:len(x)]
        guia = .5 * (out['sur_sol'] + out['sur_frio'])
        Q, w, ni, xy, cs, ro_ = [], [], [], [], {k: [] for k in out}, []
        for k, (an, um, ax, ab) in enumerate(((1.7, 0, 27, 23), (.85, 4.5, 26, 22), (.42, 4.5, 24, 20), (.21, 4.0, 16, 13.5), (.105, 2.0, 6.5, 8.0), (.055, 1.0, 2.8, 4.4))):
            sl, sw = an * 2.4, an * .66
            gx, gb = np.meshgrid(np.arange(-ax, ax, sw), np.arange(-ab, ab, sl))
            x, b = gx.ravel() + r.uniform(-.45, .45, gx.size) * sw, (gb + (np.arange(gb.shape[1]) % 2) * sl / 2).ravel() + r.uniform(-.45, .45, gx.size) * sl
            suav = cv2.GaussianBlur(guia, (0, 0), max(.30 * an / p, .6))
            c = mu(suav, x, b)
            hs = cv2.GaussianBlur(h, (0, 0), max(3.0, .62 * an / p))                            # el pincel ancho no baja a cada grieta
            if k:
                e = np.abs(c - mu(ant, x, b)).mean(1)
                d = np.maximum(np.abs(x) / ax, np.abs(b) / ab)                                 # hacia los bordes se aclara
                q_ = (e > um) & (r.random(len(x)) > smooth(.72, 1.0, d))
                lx, lb = {.85: (27, 23), .42: (16, 13.5), .21: (11, 9.5)}.get(an, (0, 0))              # donde se la ve de cerca está pintada entera a cada pincel: sin huecos
                q_ |= (np.abs(x) < lx) & (np.abs(b) < lb)
                if an == .105:
                    q_ |= (x > -7.8) & (x < 2.4) & (b > -5.8) & (b < 4.6)
                x, b = x[q_], b[q_]
                if len(x) < 2:
                    continue
            ant = suav
            m = len(x)
            ro = mu(roca.astype(F32), x, b)[:, 0]
            cap = (ro > .5) & (mu(rep.astype(F32), x, b)[:, 0] > .42) & (an < .5)                    # en la repisa, a lo largo de la repisa; en lo demás, con la grieta
            th = np.where(cap, -.255 + r.normal(0, .10, m), np.pi / 2 + .05 + r.normal(0, .10, m))
            l_ = an * np.where(ro > .5, np.where(cap, r.uniform(2.6, 4.6, m), r.uniform(3.0, 5.6, m)), r.uniform(3.4, 7.0, m))[:, None]
            u, cu = np.linspace(-.5, .5, MU.K)[None], r.normal(0, .16, m)[:, None]
            px = x[:, None] + l_ * (u * np.cos(th)[:, None] - cu * (u ** 2 - .08) * np.sin(th)[:, None])
            pb = b[:, None] + l_ * (u * np.sin(th)[:, None] + cu * (u ** 2 - .08) * np.cos(th)[:, None])
            z, z0 = mu(hs, px.ravel(), pb.ravel()).reshape(px.shape), mu(hs, x, b)
            Q.append(al_mundo(en_pared(px, pb, z0 + (z - z0) * np.where(ro > .5, .22, .8)[:, None])))       # en la roca, trazos tiesos: la pincelada no sube y baja con cada repisa
            w.append(an * r.uniform(.72, 1.25, m))
            ni.append(np.full(m, min(k + 1, 6)))
            xy.append(np.stack([x, b], 1))
            ro_.append(ro)
            j = r.normal(0, 1, (m, 1)) * 5 + r.normal(0, 2.2, (m, 3))
            for nom in out:
                c = mu(cv2.GaussianBlur(out[nom], (0, 0), max(.22 * an / p, .6)), x, b)
                cs[nom].append(np.clip(c + j * np.clip(.4 + lum(c)[:, None] / 150, 0, 1.2), 0, 252))
        Q = np.concatenate(Q)
        m = len(Q)
        nor = (al_mundo(FU) - al_mundo((0, 0, 0)))[None].repeat(m, 0)
        np.savez(f, Q=Q, w=np.concatenate(w).astype(F32), niv=np.concatenate(ni).astype(np.uint8), nor=nor.astype(F32), sem=r.integers(0, 2 ** 31, m).astype(np.uint32), xb=np.concatenate(xy).astype(F32),
                 roca=np.concatenate(ro_).astype(F32), col=np.concatenate(cs['sur_frio']).astype(F32), **{'m_' + k: cv2.resize(cv2.GaussianBlur(v, (0, 0), 6), None, fx=.2, fy=.2, interpolation=cv2.INTER_AREA) for k, v in out.items()}, **{'c_' + k: np.concatenate(v).astype(F32) for k, v in cs.items()})
        cv2.imwrite(MO.CACHE + 'pared_8200.png', np.clip(np.hstack([out['sur_frio'][::-1], out['sur_sol'][::-1]]), 0, 255)[..., ::-1].astype(np.uint8))
        print('pared de cerca', m, 'trazos')
    d = np.load(f)
    return {k: d[k] for k in d.files}


# ---------------------------------------------------------------- por dónde anda quien mira, de los 54,6 s al final
#        cae con la nieve: t, al este de la cumbre, separación de la pared, altura, acimut, cabeceo, ángulo
CAIDA = [(54.60, 40, 430, 8640, 2, -80, 62), (55.00, 30, 480, 8470, 3, -72, 62), (55.50, -60, 700, 7980, 6, -52, 62), (56.00, -330, 1020, 7250, 12, -25, 61),
         (56.50, -820, 1350, 6620, 17, 0, 60), (57.10, -1330, 1620, 6285, 19.5, 14, 60), (58.00, -1480, 1700, 6205, 20, 17, 60), (61.45, -1430, 1655, 6228, 20.4, 17.5, 60)]
#        en la pared: t, a dónde mira (x, pared arriba), distancia, de lado, por encima, lente, dónde cae en el cuadro
CERCA = [(63.60, .00, .30, 6.3, -46, 9, 40.5, .115), (65.65, .00, .66, 6.7, -46, 9, 40.5, .115), (67.20, .05, .74, 8.8, -45, 8, 40.5, .105), (69.30, .10, .66, 14.0, -43, 7, 40.5, .07), (71.40, .10, .60, 25.0, -40, 5, 40.5, .035),
         (73.25, .10, .60, 35.0, -38, 3, 40.5, .02), (74.75, .50, .72, 16.0, -45, 6, 40.5, .125), (76.80, .50, 1.10, 15.0, -46, 5, 40.5, .125)]
#        y hacia atrás hasta verla entera: t, distancia, acimut desde el que mira, por encima, lente
LEJOS = [(76.80, 15.0, 197.8, 5, 40.5), (77.30, 23, 195, -4, 40.5), (78.00, 175, 188, -30, 38.0), (79.60, 1000, 183, -19, 38.0), (81.20, 3500, 180.6, -11, 41.0), (82.50, 6000, 180.8, -8.6, 42.4), (88.40, 6650, 181.3, -8.7, 42.8)]
SITIOS_L = [(15.0, None), (175.0, (2, -8, 8488)), (6000.0, (330, -600, 7120)), (6650.0, (330, -600, 7110))]      # a qué mira según lo lejos que está (al este y al norte de la cumbre, altura)
SALE, LLEGA = 61.45, 63.60


def _pc(q):
    from scipy.interpolate import PchipInterpolator
    q = np.array(q, float)
    return PchipInterpolator(q[:, 0], q[:, 1:])


def _cumbre():
    return np.array(R.utm(S.CUMBRE[1], S.CUMBRE[0]))


def _rumbo(az, el):
    a, e = np.radians(az), np.radians(el)
    return np.array((np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)))


def _caida(t):
    if 'ca' not in _L:
        _L['ca'] = _pc(CAIDA)
    x, sep, z, az, ca, f = _L['ca'](np.clip(t, CAIDA[0][0], CAIDA[-1][0]))
    y = np.interp(z, (5300, 5500, 6000, 7000, 7500, 8000, 8200, 8400, 8516), (2725, 2295, 1534, 685, 459, 279, 191, 68, 0))
    c = _cumbre()
    return np.array((c[0] + x, c[1] - y - sep, z)), _rumbo(az, ca), f


def _cerca(t):
    if 'ce' not in _L:
        q = np.array(CERCA)
        q[:, 3] = np.log(q[:, 3])
        _L['ce'] = _pc(q)
    x, b, d, la, el, le, de = _L['ce'](np.clip(t, CERCA[0][0], CERCA[-1][0]))
    return al_mundo(en_pared(x, b, .30)), float(np.exp(d)), _rumbo(MIRA - la, el), 2 * np.degrees(np.arctan(18 / le)), de


def _lejos(t):
    if 'le' not in _L:
        q = np.array(LEJOS)
        q[:, 1] = np.log(q[:, 1])
        _L['le'] = _pc(q)
        c = _cumbre()
        a = _cerca(LEJOS[0][0])[0]
        _L['lm'] = np.array([k for k, _ in SITIOS_L]), np.array([a if p is None else (c[0] + p[0], c[1] + p[1], p[2]) for _, p in SITIOS_L])
    d, az, el, le = _L['le'](t)
    d = float(np.exp(d))
    ds, T = _L['lm']
    return np.array([np.interp(d, ds, T[:, k]) for k in range(3)]), d, _rumbo(az, el), 2 * np.degrees(np.arctan(18 / le)), .125 * float(smooth(9.0, 2.75, np.log(d)))


def vista(t, W=None, H=None):
    """la cámara de ese instante, y a cuántos metros está de lo que mira"""
    W, H = W or MO.W, H or MO.H
    if t <= SALE:
        o, d, f = _caida(t)
        return MU.Ojo(W, H, o, o + 1000 * d, f), 3600.0
    if t < LLEGA:                                                                        # de la pared entera a una persona: la distancia cae por partes iguales
        o0, v0, f0 = _caida(SALE)
        T1, d1, u1, f1, de = _cerca(LLEGA)
        d0 = float(np.linalg.norm(T1 - o0))
        T0 = o0 + v0 * d0
        u = (t - SALE) / (LLEGA - SALE)
        w = u ** 2.0 * (3 - 2 * u) if u < 1 else 1.0
        w = .5 * w + .5 * float(smooth(0, 1, u))
        d = float(np.exp(np.log(d0) * (1 - w) + np.log(d1) * w))
        k = float(smooth(.0, .95, u))
        a = (o0 - T0) / d0
        q = a * (1 - k) + u1 * k
        q /= np.linalg.norm(q)
        T = T1 + (T0 - T1) * (d - d1) / (d0 - d1) * (1 - float(smooth(.0, .55, u)))
        return MU.Ojo(W, H, T + q * d, T, f0 + (f1 - f0) * k, (de * k, 0.0)), d
    T, d, u, f, de = _cerca(t) if t <= LEJOS[0][0] else _lejos(t)
    return MU.Ojo(W, H, T + u * d, T, f, (de, 0.0)), d


def de_sitio(o, p=(0, 0, 0)):
    """la misma cámara en los ejes del sitio, con el origen en p: para la gente"""
    import raster as RA
    m = o.o + o.M[:, 2] * 10
    return RA.CamaraB(o.W, o.H, al_sitio(o.o) - p, al_sitio(m) - p, 18 / np.tan(.5 * 2 * np.arctan(o.W / 2 / o.f)), (-(o.cx - o.W / 2) / o.W, (o.cy - o.H / 2) / o.W))


# ---------------------------------------------------------------- la pared entera, lista para verse desde cualquier sitio
class Cara:
    def __init__(self, sol=True):
        from escenas import ladera as LA
        LA.HORAS.update(HORAS)
        self.la = la = LA.Ladera()
        allana(la)
        f = MO.CACHE + 'color_sur.npz'
        if not os.path.exists(f):
            tonos(la.h, CU.tinta, la.s.muestra, CU.tinta(*LA.HORAS['tarde'])[0])
            np.savez(f, **{'c_' + q: la.h['c_' + q] for q in HORAS})
        d = np.load(f)
        la.h.update({k: d[k] for k in d.files})
        self.h, self.g, self.p, self.b = la.h, grande(), cerca(), borde()
        A = alba()
        for h in (self.h, self.p):
            h['alba'] = MU._muestra(A, h['Q'][:, 2, 0], h['Q'][:, 2, 1])
        self.sk = self.cielo()
        self.c0 = al_mundo((0, 0, 0))

    @staticmethod
    def cielo():
        f = MO.CACHE + 'cielo_sur.npz'
        W2, H2 = 2700, 1560
        if not os.path.exists(f):
            from base import Ctx
            o = MU.Ojo(W2, H2, (0, 0, 0), _rumbo(12, 16), 112)
            jj, ii = np.meshgrid(np.arange(W2, dtype=F32) + .5, np.arange(H2, dtype=F32) + .5)
            v = np.stack([(jj - o.cx) / o.f, (o.cy - ii) / o.f, np.ones_like(jj)], -1) @ o.M.T
            v /= np.linalg.norm(v, axis=-1, keepdims=True)
            e, a = np.degrees(np.arcsin(np.clip(v[..., 2], -1, 1))), np.degrees(np.arctan2(v[..., 0], v[..., 1]))
            g = Ctx(W2, H2, 31)
            r = np.random.default_rng(77)
            s = sum(k * (lambda b: b / b.std())(cv2.GaussianBlur(r.standard_normal((H2, W2)).astype(F32), (0, 0), sigmaX=x_, sigmaY=y_)) for k, x_, y_ in ((.7, 260, 14), (.6, 130, 6), (.3, 60, 2)))
            s = cv2.warpAffine(s, cv2.getRotationMatrix2D((W2 / 2, H2 / 2), -9, 1.2), (W2, H2), borderMode=cv2.BORDER_REFLECT)
            Ts = []
            for x, c, nu, nk, este in (((-6, 8, 22, 40, 64), ((112, 126, 166), (84, 100, 146), (52, 68, 116), (32, 44, 88), (20, 28, 62)), (120, 136, 176), .30, (0, 0, 0)),
                                       ((-6, 8, 22, 40, 64), ((214, 206, 192), (178, 190, 204), (112, 140, 184), (64, 94, 150), (38, 60, 112)), (240, 228, 206), .55, (40, 14, -22))):
                x, c = np.array(x, float), np.array(c, float)
                on = e + 5 * (g.fbm(1.8, 3) - .5)
                T = np.stack([np.interp(on, x, c[:, i]) for i in range(3)], -1)
                T = T + c_(*este) * (smooth(0, 70, a) * smooth(30, 2, e))[..., None]
                T = T + (c_(*nu) - T) * (nk * smooth(.6, 2.2, s))[..., None]
                Ts.append((T * (.92 + .16 * g.fbm(3.0, 4))[..., None]).astype(F32))
            d = MU.cielo(o, Ts[1], [(46, 84, None), (24, 66, 5.0), (12, 56, 7.0)], seed=32, largo=4.4, gira=60)
            P = MU.pon_cielo(o, d)
            m = MO.centro(P)
            i, j = np.clip(m[:, 1], 0, H2 - 1).astype(int), np.clip(m[:, 0], 0, W2 - 1).astype(int)
            re = np.clip(d['c0'] - Ts[1][i, j], -24, 24)
            d['c_sol'], d['c_frio'] = d['c0'], np.clip(Ts[0][i, j] + re * .7, 0, 252).astype(F32)
            np.savez(f, **d)
        d = np.load(f)
        return {k: d[k] if d[k].ndim else float(d[k]) for k in d.files}

    def fondo(self, o):
        """distancia al terreno, hasta la cresta: lo que hay detrás, al norte, no se pinta"""
        D = self.la.fondo(o)
        k = o.W / D.shape[1]
        jj, ii = np.meshgrid((np.arange(D.shape[1]) + .5) * k, (np.arange(D.shape[0]) + .5) * k)
        v = np.stack([(jj - o.cx) / o.f, (o.cy - ii) / o.f, np.ones_like(jj)], -1)
        n = o.o[1] + (v @ o.M[1]) / np.linalg.norm(v, axis=-1) * D
        return np.where(n > _cumbre()[1] + 600, 0, D).astype(D.dtype)

    def pon_cielo(self, o, luz=0.0):
        """→ registro. luz: 0 antes de que salga el sol, 1 de día"""
        r = MU.pon_cielo(o, self.sk)
        c = MO.centro(r)
        q = np.nonzero((c[:, 0] > -140) & (c[:, 0] < o.W + 140) & (c[:, 1] > -140) & (c[:, 1] < o.H + 140))[0]
        r = MO.toma({k: v for k, v in r.items() if k not in ('c_sol', 'c_frio')}, q)
        r['c0'] = r['c1'] = (self.sk['c_frio'][q] * (1 - luz) + self.sk['c_sol'][q] * luz).astype(F32)
        return r

    def capas(self, o, D, dis):
        """[(registro, índices, siembra)] de lejos a cerca. dis: a cuántos metros está de lo que mira"""
        out = []
        for h, cerca_, wmax, tol, corta in ((self.g, 40, 150, 16.0, .30), (self.h, 2.2, 190, 3.5, .12)):
            r = MU.visibles(o, h, D, 2, wmin=1.2, wmax=wmax, cerca=cerca_, tol=tol, corta=corta)
            out.append((r, r['id'], h))
        l = float(np.linalg.norm(o.o - self.c0))
        if l > 4500:
            r = MU.visibles(o, self.b, D, 2, wmin=1.2, wmax=150, cerca=40, tol=12.0, corta=.30)
            out.append((r, r['id'], self.b))
        if l < 190:
            r = MU.visibles(o, self.p, D, 2, wmin=1.1, wmax=170, cerca=1.2, tol=1.4, corta=.08)
            if len(r['id']):
                out.append((r, r['id'], self.p))
        return out

    def plano(self, C, o, k=.80, luz=0.0):
        """debajo de las pinceladas de cerca, una mano de su mismo color, agarrada al grano: por las rendijas se ve pared"""
        l = float(np.linalg.norm(o.o - self.c0))
        a = float(smooth(120, 45, l))
        if a <= 0:
            return
        e = 8
        jj, ii = np.meshgrid((np.arange(o.W // e, dtype=np.float64) + .5) * e, (np.arange(o.H // e, dtype=np.float64) + .5) * e)
        v = np.stack([(jj - o.cx) / o.f, (o.cy - ii) / o.f, np.ones_like(jj)], -1) @ o.M.T
        q = _ejes()
        v = np.stack([v @ q['X'], v[..., 2], v @ q['Z']], -1)
        s = al_sitio(o.o)
        den = v @ FU
        t = np.where(den < -1e-4, (.05 - s @ FU) / np.minimum(den, -1e-4), -1)
        P = s + v * t[..., None]
        x, b = P[..., 0], P @ ARR
        m = self.p['m_sur_frio'] if not luz else self.p['m_sur_frio'] * (1 - luz) + self.p['m_sur_sol'] * luz
        T = cv2.remap(m, ((x + 27) / .2 - .5).astype(F32), ((b + 23) / .2 - .5).astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * (k * self.hondo(b, l))[..., None]
        w = a * smooth(1.0, .84, np.maximum(np.abs(x) / 27, np.abs(b) / 23)) * (t > 0)
        n = (C.shape[1], C.shape[0])
        w = cv2.resize(w.astype(F32), n, interpolation=cv2.INTER_LINEAR)
        g = cv2.resize(MO.grano(), n, interpolation=cv2.INTER_NEAREST) if MO.grano().shape != C.shape[:2] else MO.grano()
        w = np.clip((w * 1.3 - g) * 6, 0, 1)[..., None]
        C += (cv2.resize(T.astype(F32), n, interpolation=cv2.INTER_LINEAR) - C) * w

    @staticmethod
    def hondo(b, l):
        """hacia abajo está el vacío: la pared se oscurece. Solo de cerca"""
        return 1 + (.50 + .64 * smooth(-10, 5, b) - 1) * float(smooth(70, 20, l))

    def brota(self, i, o):
        """la pared de cerca va brotando según nos acercamos: primero donde está quien trepa. → 0..1 de cada trazo"""
        l = float(np.linalg.norm(o.o - self.c0))
        xb = self.p['xb'][i]
        q = np.hypot(xb[:, 0] / 27, xb[:, 1] / 23)
        z = (self.p['sem'][i].astype(np.int64) * 2654435761 % 4294967296) / 4294967296.0
        return np.clip((np.log(190 / max(l, 1e-3)) - .85 * q - .35 * z) / .45, 0, 1).astype(F32)

    @staticmethod
    def aire(c, d, luz=0.0):
        """lo que está lejos se va al azul"""
        k = (1 - np.exp(-np.maximum(d - 300, 0) / 9000))[:, None]
        return c + (c_(104, 124, 170) * (1 - luz) + c_(176, 190, 212) * luz - c) * .55 * k


if __name__ == '__main__':
    import time
    a = time.time()
    print('sitio', _ejes()['O'].round(1), 'sol al salir', round(float(acimut(0)), 1), 'a 24°', round(float(acimut(24)), 1))
    M = alba()
    print('alba', f'{time.time() - a:.0f} s', np.percentile(M[M < 89], (1, 10, 25, 50, 75, 90, 99)).round(1))
    p = cerca()
    print('cerca', f'{time.time() - a:.0f} s', np.bincount(p['niv']))
    h = grande()
    print('grande', f'{time.time() - a:.0f} s', len(h['w']), np.bincount(h['niv']))
