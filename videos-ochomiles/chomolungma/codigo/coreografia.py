"""coreografia.py — qué trazo cae, cuándo, y en qué se convierte. Un tramo = un trozo de tiempo con su manera propia de moverse.

    python3 coreografia.py ver TRAMO[,TRAMO] SALIDA.jpg [n]        n fotogramas repartidos, para mirarlos
    python3 coreografia.py tramo TRAMO SALIDA.mkv                  todos sus fotogramas, sin textos y sin pérdida visible

Cada TRAMO devuelve en(t) → imagen de 2112 × 1188 ya acabada. La cámara va aparte (CAMARA) y es continua en todo el video.
"""
import functools
import os
import subprocess
import sys
import time

import cv2
import numpy as np
from scipy.interpolate import PchipInterpolator

import lienzo as L
from animador import (CACHE, FPS, H, K, U, W, Cuadro, Paso, Pintando, Serie, Trazos, acaba, camara, junta, mezcla_capas, reparte, ventana)
from base import F32, smooth
from guion import DURACION, T as TIEMPO
from pintor import PINCEL
from vivos import Vivo

E = {k: v[0] for k, v in TIEMPO.items()}
RESP = [r for k in TIEMPO for r in TIEMPO[k][2]]
q = functools.lru_cache(None)(Cuadro)
vivo_de = functools.lru_cache(None)(lambda n: Vivo(n, q(n)))
KHATA, ROJO, AZUL = np.array((242, 237, 226), F32), np.array((196, 44, 40), F32), np.array((44, 84, 190), F32)


@functools.lru_cache(None)
def mapas(nombre):
    z = np.load(os.path.join(CACHE, nombre + '_mapas.npz'))
    return {k: (z[k].astype(F32) if z[k].dtype == np.float16 else z[k]) for k in z.files}


def mira(M, c):
    """el valor de un mapa en el centro de cada trazo"""
    return M[np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)]


def ease(t, a, b, p=2.0):
    """0→1 que arranca despacio, corre y se posa; p dice cuánto"""
    u = np.clip((t - a) / (b - a), 0, 1)
    return u ** p / (u ** p + (1 - u) ** p)


def dist_a(masc):
    """distancia de cada punto del cuadro a una zona, en alturas de cuadro"""
    return cv2.distanceTransform((~masc).astype(np.uint8), cv2.DIST_L2, 5) / H


def limpio(C, fases, cuadro):
    """el lienzo con el cuadro pintado hasta esas fases"""
    return cuadro.hasta(C, 0, max(cuadro.fin[f] for f in fases if f in cuadro.fin))


def sigue(cuadro, C, desde, plan, pulso=()):
    """seguir pintando un cuadro del que ya está puesto lo grueso"""
    i0 = max([cuadro.fin[f] for f in cuadro.fin if f < desde] or [0])
    t0, du = reparte(cuadro.R['fase'], plan, pulso)
    t0[:i0], du[:i0] = -9, .01
    return Pintando(cuadro, C, t0, du, i0)


def hacer(puntos, w0, w1, col, seco=.2, tipo=PINCEL, seed=0):
    """trazos a mano: (n, K, 2) con su ancho y color"""
    P = np.asarray(puntos, F32)
    n = len(P)
    e = lambda x: np.broadcast_to(np.asarray(x, F32), (n,)).copy()
    c = np.broadcast_to(np.asarray(col, F32), (n, 3)).copy()
    return Trazos(P, w0=e(w0), w1=e(w1), c0=c, c1=c.copy(), tipo=np.full(n, tipo, np.uint8), fase=np.full(n, 20, np.uint8),
                  sem=np.random.default_rng(seed).integers(0, 2 ** 31, n).astype(np.uint32), seco=e(seco), masc=np.zeros(n, np.int8))


def fondo_de(C):
    """el color que hay en cada sitio del lienzo, un poco difuso: de ahí sale el tono de los velos"""
    return cv2.GaussianBlur(cv2.resize(C, (W, H), interpolation=cv2.INTER_AREA), (0, 0), 6)


def _corre(t, T_, fa, ve, largo=.42, entra=1.0):
    """hebras que corren por su recorrido y vuelven a nacer; nunca todas a la vez"""
    f = (fa + ve * t) % 1.0
    a, b = np.clip(f * (1 + largo) - largo, 0, 1), np.clip(f * (1 + largo), 0, 1)
    k = np.sin(np.pi * np.clip(f, 0, 1)) ** .6 * entra
    v = ventana(T_, a, b)
    return v.copia(w0=(v.w0 * k).astype(F32), w1=(v.w1 * k).astype(F32))


def velo(t, sendas, pc, mezcla, largo=.30, entra=1.0):
    """humo, nube o ventisca: brocha ancha y casi seca que toma el color de debajo y lo aclara un poco. mezcla: cuánto"""
    T_, fa, ve = sendas
    f = (fa + ve * t) % 1.0
    v = ventana(T_, np.clip(f * (1 + largo) - largo, 0, 1), np.clip(f * (1 + largo), 0, 1))
    k = (np.sin(np.pi * f) ** 1.2 * mezcla * entra).astype(F32)[:, None]
    a, b = mira(pc, v.P[:, 1]), mira(pc, v.P[:, -2])
    return v.copia(c0=(a + (v.c0 - a) * k).astype(F32), c1=(b + (v.c1 - b) * k).astype(F32))[k[:, 0] > .015]


# ================================================================== la cámara: (t, acercamiento, u, v)
CAMARA = [(0, 1.000, .50, .50), (2.4, 1.035, .47, .47), (5.2, 1.02, .45, .50), (6.4, 1.055, .42, .49), (9.4, 1.012, .52, .50), (12.6, 1.075, .52, .42), (14.6, 1.03, .50, .47),
          (17.8, 1.050, .53, .45), (21.8, 1.015, .50, .47), (25.6, 1.085, .55, .44), (28.0, 1.02, .52, .50), (31.0, 1.045, .46, .47), (35.4, 1.085, .43, .44), (37.4, 1.01, .50, .50), (42.6, 1.060, .47, .44),
          (44.6, 1.09, .50, .50), (47.6, 1.10, .50, .50), (50.6, 1.02, .47, .50), (53.0, 1.075, .42, .49), (55.4, 1.012, .50, .48), (59.0, 1.052, .47, .44), (62.8, 1.10, .46, .56), (64.2, 1.01, .48, .53),
          (70.6, 1.095, .51, .42), (72.0, 1.03, .50, .47), (76.6, 1.085, .53, .53), (79.8, 1.10, .55, .55), (82.6, 1.000, .50, .50), (89.5, 1.055, .53, .53)]
_cam = PchipInterpolator([c[0] for c in CAMARA], np.array([c[1:] for c in CAMARA]))
GOLPES = [(E['mar'] + 6.6, 5.0), (E['hielo'] + .25, 1.6), (E['hielo'] + 2.1, 1.1), (E['hielo'] + 4.4, 1.8), (E['hielo'] + 5.9, 1.2), (E['hielo'] + 7.3, 3.2), (E['nieve'] + .1, 9.0), (E['volver'], 3.0)]


def pecho(t):
    """0 vacío, 1 lleno: la misma respiración que se oye"""
    for a, d in RESP:
        if a <= t < a + d and d < 9:
            u = (t - a) / d
            return np.sin(np.pi / 2 * u / .42) ** 2 if u < .42 else np.cos(np.pi / 2 * (u - .42) / .58) ** 1.6
    return 0.0


def enfoque(t):
    z, cx, cy = _cam(np.clip(t, 0, DURACION))
    z *= 1 + .0045 * pecho(t)                                                   # el cuadro también respira
    for g, a in GOLPES:                                                         # y acusa los golpes
        if t >= g:
            k = a * np.exp(-(t - g) / .20) / 1080
            cx, cy = cx + k * np.sin(61 * (t - g)) * .6, cy + k * np.cos(47 * (t - g))
    return max(z, 1.0), cx, cy


# ================================================================== 1 · la piedra
def piedra():
    A = q('piedra')
    t0, du = reparte(A.R['fase'], {1: (0.0, .60, .16, .2), 2: (.16, 1.0, .14, .3), 3: (.45, 1.5, .12, .3), 4: (.8, 2.0, .10, .3), 5: (1.2, 2.45, .08, .3), 6: (1.8, 2.5, .06, .2), 7: (2.0, 2.5, .06, .2)})
    p = Pintando(A, A.lienzo(), t0, du)
    return lambda t: acaba(p.en(t), A.cap)


ZF, TZ = 10.0, (2.5, 5.05)
CF = np.array((.36 * W, .47 * H), F32)                                           # la punta acaba siendo el trilobites grande


def caida():
    """la mirada cae hacia la punta: los trazos crecen hasta que cada uno es un trozo de roca, y entonces son otra cosa"""
    A, B = q('piedra'), q('caliza')
    a, pt = A.trazos(), mapas('piedra')['punta'] * (W, H)
    z = lambda t: np.exp(np.log(ZF) * ease(t, *TZ, 1.9))
    c = lambda t: pt + (CF - pt) * ease(t, *TZ, 1.6)
    M0, M1 = 3.75, 5.45
    f = a.copia(P=((a.P - pt) * ZF + CF).astype(F32), w0=a.w0 * ZF, w1=a.w1 * ZF)
    r0 = z(M0) / ZF
    x, y = ((f.P - CF) * r0 + c(M0)).transpose(2, 0, 1)
    ve = (x.max(1) > -90) & (x.min(1) < W + 90) & (y.max(1) > -90) & (y.min(1) < H + 90)
    f = f[ve]
    paso = Paso(f, B.trazos([1, 2, 3]), lambda ua, va, ub, vb: np.clip(np.hypot((ub - .36) * 1.78, vb - .47) / 1.15, 0, 1), dura=.42, sujeta=False,
                vuelo=lambda ca, cb, s, r: ((ca - CF) * (.10 * np.sin(np.pi * s))[:, None], (r[:, 1] - .5) * 1.1 * np.sin(np.pi * s)))
    base = A.lienzo()

    def en(t):
        if t < M0:
            k = z(t)
            T_ = a.copia(P=((a.P - pt) * k + c(t)).astype(F32), w0=a.w0 * F32(k), w1=a.w1 * F32(k))
            C = base.copy()
            T_.pinta(C, A.diente)
            return acaba(C, A.cap)
        T_, pr = paso.en((t - M0) / (M1 - M0))
        r = z(t) / ZF
        T_ = T_.copia(P=((T_.P - CF) * r + c(t)).astype(F32), w0=T_.w0 * F32(r), w1=T_.w1 * F32(r))
        C = base.copy()
        T_.pinta(C, A.diente, pr)
        return acaba(C, mezcla_capas(A.cap, B.cap, smooth(M0, M1, t)))
    return en


def caliza():
    B = q('caliza')
    p = sigue(B, limpio(B.lienzo(), (1, 2, 3), B), 4, {4: (5.42, 5.95, .10, .2), 5: (5.6, 6.2, .08, .2), 6: (5.8, 6.35, .06, .2)})
    return lambda t: acaba(p.en(t), B.cap)


# ================================================================== 2 · el mar
from paisajes import FOSILES  # noqa: E402


def holgura(sil, t):
    """el ancho que puede tener cada trazo sin salirse de la silueta"""
    si = (sil > .5).astype(np.uint8)
    dn = cv2.distanceTransform(si, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - si, cv2.DIST_L2, 5)
    y, x = np.clip(t.P[..., 1].astype(int), 0, H - 1), np.clip(t.P[..., 0].astype(int), 0, W - 1)
    return 2 * (dn[y, x].min(1) + 2.6 * U)


@functools.lru_cache(None)
def _vivos():
    """los trazos de los fósiles con su color de vivos, y a quién pertenece cada uno"""
    t = q('vivo').trazos()
    m = mapas('vivo')
    c = t.centro()
    ok = mira(m['sil'], c) > .5
    t = t[ok]
    # la brocha gorda no se sale del animal: se estrecha hasta caber, o no se usa
    cabe_ = holgura(m['sil'], t)
    t = t[cabe_ > 1.6 * U]
    f = np.minimum(1, cabe_[cabe_ > 1.6 * U] / np.maximum(t.w0, t.w1)).astype(F32)
    t.w0, t.w1 = t.w0 * f, t.w1 * f
    id_ = mira(m['id'], t.centro()).astype(int)
    for i, fo in enumerate(FOSILES):                                            # en los pequeños, una sombra ancha parece un agujero cuando el animal se deshace
        if fo[0] == 'tri' and fo[3] < .12:
            s = id_ == i
            os_ = s & (t.c0.mean(1) < 62) & (np.maximum(t.w0, t.w1) > .045 * fo[3] * H)
            t.c0[os_] = t.c1[os_] = .45 * t.c0[os_] + .55 * np.median(t.c0[s], 0)
    return t, id_


def nada(t):
    """nadan: el cuerpo ondula de la cabeza a la cola; los lirios de mar se mecen sobre su tallo"""
    T_, id_ = _vivos()
    P = T_.P.copy()
    am = float(smooth(6.9, 8.0, t) * smooth(9.75, 9.2, t))
    ti = float(max(0, t - 6.9))
    for i, (cl, cu, cv, tam, g, sd) in enumerate(FOSILES):
        s = id_ == i
        if not s.any():
            continue
        a, ce, L_ = np.radians(g), np.array((cu * W, cv * H)), tam * H
        co, se = np.cos(a), np.sin(a)
        d = (P[s] - ce) / L_
        x, y = d[..., 0] * co + d[..., 1] * se, -d[..., 0] * se + d[..., 1] * co
        if cl == 'tri':
            w = 2 * np.pi * (1.15 + .12 * i)
            x = x + am * .085 * (.35 + .65 * np.clip(y + 1, 0, 2) / 2) * np.sin(w * ti - 2.6 * y + i)
            y = y + am * .020 * np.sin(2 * w * ti - 5 * y)
            av = smooth(6.9, 9.9, t) * (1.05 if i == 0 else 1.5)                   # avanza con impulsos, no a velocidad constante
            y = y - av - am * .05 * np.sin(2 * w * ti + 1)
            gi = (.30 if i % 2 == 0 else -.38) * float(smooth(7.0, 9.8, t))
            x, y = x * np.cos(gi) - (y + 0) * np.sin(gi), x * np.sin(gi) + y * np.cos(gi)
        else:
            k = np.clip(-y, 0, 1.2)
            x = x + (float(smooth(6.8, 8.2, t)) * .075 * np.sin(2 * np.pi * .22 * (t - 6.8) + i * 1.3) + .012 * am * np.sin(5 * ti + 9 * y)) * k ** 1.8
        P[s] = np.stack([x * co - y * se, x * se + y * co], -1) * L_ + ce
    return T_.copia(P=P.astype(F32))


def moja():
    """la losa se vuelve agua sin moverse del sitio; los fósiles se tiñen de vivos y se sueltan"""
    A, B = q('caliza'), q('mar')
    a, m = A.trazos(), mapas('caliza')
    fs = (mira(m['sil'], a.centro()) > .5) & (holgura(m['sil'], a) > .8 * np.maximum(a.w0, a.w1))      # los brochazos que no caben se quedan debajo
    D = dist_a(m['sil'] > .5)
    V, id_ = _vivos()
    p1 = Paso(a[~fs], B.trazos([1, 2, 3]), lambda ua, va, ub, vb: np.clip(D[np.clip((vb * H).astype(int), 0, H - 1), np.clip((ub * W).astype(int), 0, W - 1)] / .42, 0, 1) * .75 + .25 * vb, dura=.46,
              vuelo=lambda ca, cb, s, r: (np.stack([46 * np.sin(np.pi * s) * np.sin(cb[:, 1] / 70), 10 * np.sin(2 * np.pi * s)], -1), None), color=lambda s: np.clip(s * 1.35, 0, 1))
    # cada fósil resucita con sus propios trazos
    ida = mira(mapas('caliza')['id'], a.centro()).astype(int)
    suyo = []
    for i, (cl, cu, cv, *_) in enumerate(FOSILES):
        va, vb_ = np.flatnonzero(fs & (ida == i)), np.flatnonzero(id_ == i)
        if len(va) and len(vb_):
            p = Paso(a[va], V[vb_], lambda ua, va_, ub, vb: np.clip(np.hypot((ub - .36) * 1.78, vb - .47) / 1.1, 0, 1) * .7, dura=.38, franjas=60 if i else 90)
            suyo.append((p, vb_[p.ib], np.argsort(p.ib)))
    A0, A1 = 6.35, 7.75

    def en(t):
        u = (t - A0) / (A1 - A0)
        C = B.lienzo()
        T1, r1 = p1.en(u)
        T1.pinta(C, B.diente, r1)
        N2 = nada(t)
        for p, ib, iv in suyo:
            mv, r2, s = p.mueve(min(u * 1.2, 1))
            d = (N2.P - V.P)[ib] * s[:, None, None]
            mv.copia(P=(mv.P + d).astype(F32))[iv].pinta(C, B.diente, r2[iv])
        return acaba(C, mezcla_capas(A.cap, B.cap, smooth(0, 1, u)))
    return en


def nado():
    B = q('mar')
    p = sigue(B, limpio(B.lienzo(), (1, 2, 3), B), 4, {4: (7.72, 8.5, .12, .2), 5: (8.1, 9.1, .1, .2)})

    def en(t):
        C = p.en(t)
        C = C.copy() if C is p.C else C
        nada(t).pinta(C, B.diente)
        return acaba(C, B.cap)
    return en


def sube():
    """el mar se levanta: todos los trazos a la vez se inclinan, se pliegan y, al llegar arriba, se endurecen"""
    A, B = q('mar'), q('cumbre')
    A0, A1 = 9.55, 12.62
    a = junta(A.trazos(), nada(A0))
    pt = mapas('cumbre')['punta']
    p = Paso(a, B.trazos([1, 2, 3]), lambda ua, va, ub, vb: np.clip(.30 * np.abs(ub - pt[0]) + .50 * np.clip(1 - vb, 0, 1) + .15 * ua, 0, 1), dura=.60, eje=0, sujeta=False, retira=.25,
             vuelo=lambda ca, cb, s, r: (np.stack([60 * np.sin(2 * np.pi * s + cb[:, 0] / 260) * np.sin(np.pi * s), H * (.17 * np.sin(np.pi * s) * (.55 + .45 * np.sin(ca[:, 0] / 210 + 5 * s)) - .05 * np.sin(2 * np.pi * s))], -1),
                                         .55 * np.sin(np.pi * s) * np.sin(ca[:, 0] / 240 + 4 * s)), color=lambda s: s ** 1.7)
    b0 = limpio(A.lienzo(), (1, 2), A)

    def en(t):
        u = np.clip((t - A0) / (A1 - A0), 0, 1)
        u = .55 * u ** 2.1 + .45 * u                                              # se resiste y luego se arranca
        T_, r = p.en(u)
        C = b0.copy() if u < .97 else B.lienzo()
        T_.pinta(C, A.diente, r)
        return acaba(C, mezcla_capas(A.cap, B.cap, smooth(.3, 1, u)))
    return en


def cumbre():
    B = q('cumbre')
    p = sigue(B, limpio(B.lienzo(), (1, 2, 3), B), 4, {4: (12.6, 13.0, .10, .3), 5: (12.7, 13.35, .08, .3), 6: (12.9, 13.5, .06, .3)})
    return lambda t: acaba(p.en(t), B.cap)


# ================================================================== 3 · tres nombres
@functools.lru_cache(None)
def _tinta():
    """las líneas del topógrafo: curvas de nivel del relieve real, visuales a la cima y el vértice de latón"""
    r = os.path.join(CACHE, 'tinta.npz')
    rng = np.random.default_rng(1856)
    if not os.path.exists(r):
        import paisajes as P
        m = P.nombres(W, H, 'mapa')['m']
        cs = P.curvas_de_nivel(m, W, H, 120, 5600)
        L_, cota = [], []
        for c, p in cs:
            p = p.astype(float)
            for _ in range(6):
                p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
            for i in range(0, len(p) - 20, 88):
                g = p[max(0, i - 3):i + 90]
                L_.append(np.stack([np.interp(np.linspace(0, len(g) - 1, K), np.arange(len(g)), g[:, k]) for k in (0, 1)], -1))
                cota.append(c)
        np.savez(r, P=np.array(L_, F32), cota=np.array(cota))
    z = np.load(r)
    pt = mapas('mapa')['punta'] * (W, H)
    maestra = (z['cota'] - 5600) % 600 == 0
    cu = hacer(z['P'] + rng.normal(0, .5, (len(z['P']), 1, 2)), np.where(maestra, 2.5, 1.55) * U, np.where(maestra, 1.8, 1.1) * U, np.array((96, 58, 40)), .25, seed=1)
    tc = 14.95 + 1.75 * (z['cota'] - 5600) / 3249 + rng.uniform(0, .16, len(z['P']))
    est = np.array([(.075, .775), (.335, .905), (.655, .880), (.945, .735)]) * (W, H)
    seg = [(est[0], est[1]), (est[1], est[2]), (est[2], est[3]), (est[0], pt), (est[1], pt), (est[2], pt), (est[3], pt)]
    G, tg, wg = [], [], []
    for j, (a, b) in enumerate(seg):                                           # cada visual, de un solo gesto, con regla: solo tiembla el pulso
        n = 7
        for i in range(n):
            u = np.linspace(i / n, (i + 1.02) / n, K)[:, None]
            G.append(a + (b - a) * u + rng.normal(0, .35, 2))
            tg.append(15.55 + j * .22 + i * .032)
            wg.append(2.3 if j > 2 else 1.8)
    for j, e in enumerate(est):                                                 # las estaciones: triángulo y punto
        r_ = 13 * U
        v = [e + r_ * np.array((np.sin(k * 2 * np.pi / 3), -np.cos(k * 2 * np.pi / 3))) for k in range(4)]
        for k in range(3):
            G.append(v[k] + (v[k + 1] - v[k]) * np.linspace(-.05, 1.06, K)[:, None])
            tg.append(15.42 + j * .20 + k * .04)
            wg.append(3.0)
    li = hacer(np.array(G), np.array(wg) * U, np.array(wg) * U * .8, np.array((70, 34, 30)), .12, seed=2)
    ve, tv = [], []
    for k in range(10):                                                         # el vértice, en latón
        an = np.linspace(k * .628 - .1, k * .628 + .75, K)
        ve.append(pt + (0, -2 * U) + np.stack([np.cos(an), np.sin(an)], -1) * (11.5 if k % 2 else 9.5) * U)
        tv.append(16.98 + .03 * k)
    for k in range(5):
        ve.append(pt + (0, -2 * U) + np.stack([np.linspace(-5, 5, K), np.full(K, (k - 2) * 2.2)], -1) * U)
        tv.append(17.2 + .02 * k)
    la = hacer(np.array(ve), 4.2 * U, 3.2 * U, np.where(np.arange(15)[:, None] % 3 == 0, (247, 216, 138), (206, 146, 44)), .08, seed=3)
    T_ = junta(cu, li, la)
    return T_, np.concatenate([tc, tg, tv]), np.concatenate([np.full(len(tc), .16), np.where(np.arange(len(tg)) < 49, .05, .05), np.full(len(tv), .08)])


def aplana():
    """la cima recién nacida se aplana: el relieve se tumba, de izquierda a derecha, como un papel que se desenrolla"""
    A, B = q('cumbre'), q('mapa')
    A0, A1 = 13.45, 14.85
    p = Paso(A.trazos(), B.trazos([1, 2, 3]), lambda ua, va, ub, vb: ub * .92 + .08 * vb, dura=.34, retira=.2,
             vuelo=lambda ca, cb, s, r: (np.stack([-70 * np.sin(np.pi * s), -58 * np.sin(np.pi * s) * (1 + r[:, 1])], -1), -.9 * np.sin(np.pi * s) * (1 - s)))

    def en(t):
        u = ease(t, A0, A1, 1.5)
        T_, r = p.en(u)
        C = A.lienzo()
        T_.pinta(C, A.diente, r)
        m = smooth(-.12, .12, u * 1.24 - .12 - (np.arange(W, dtype=F32)[None] / W))
        return acaba(C, mezcla_capas(A.cap, B.cap, np.repeat(m, H, 0)))
    return en


def mapa():
    B = q('mapa')
    p = sigue(B, limpio(B.lienzo(), (1, 2, 3), B), 4, {4: (14.82, 15.4, .10, .3), 5: (14.95, 15.7, .08, .3), 6: (15.1, 15.8, .06, .3)})
    ti, t0, du = _tinta()

    def en(t):
        C = p.en(t)
        C = C.copy() if C is p.C else C
        ti.pinta(C, B.diente, np.clip((t - t0) / du, 0, 1) ** .8)
        return acaba(C, B.cap)
    return en


def traga():
    """el cielo se come las líneas: baja desde arriba, a remolinos, y deja solo la frente"""
    A, B = q('mapa'), q('cielo')
    A0, A1 = 17.65, 19.35
    p = Paso(junta(A.trazos(), _tinta()[0]), B.trazos([1, 2, 3]), lambda ua, va, ub, vb: np.clip(vb * .90 + .06 * np.sin(7 * ub), 0, 1), dura=.40, retira=.16,
             vuelo=lambda ca, cb, s, r: (np.stack([90 * np.sin(2 * np.pi * s + cb[:, 1] / 130) * np.sin(np.pi * s), 95 * np.sin(np.pi * s) * (.5 + r[:, 1])], -1), 1.3 * np.sin(np.pi * s) * np.cos(cb[:, 0] / 190)),
             color=lambda s: np.clip(1.25 * s, 0, 1))

    def en(t):
        u = ease(t, A0, A1, 1.4)
        T_, r = p.en(u)
        C = A.lienzo()
        T_.pinta(C, B.diente, r)
        m = smooth(-.15, .15, u * 1.3 - .15 - (np.arange(H, dtype=F32)[:, None] / H))
        return acaba(C, mezcla_capas(A.cap, B.cap, np.repeat(m, W, 1)))
    return en


def cielo():
    """mientras se afina, las nubes ya pasan"""
    B, v = q('cielo'), vivo_de('cielo')
    f = B.R['fase']
    t0, du = reparte(f, {1: (0, .1, .1, .1), 2: (0, .1, .1, .1), 3: (0, .1, .1, .1), 4: (19.3, 20.1, .12, .3), 5: (19.6, 20.9, .1, .3), 6: (20.0, 21.0, .08, .3), 7: (20.4, 21.0, .06, .3)})

    def en(t):
        C = B.lienzo()
        v.trazos(t).pinta(C, B.diente, np.clip((t - t0) / du, 0, 1).astype(F32))
        return acaba(C, B.cap)
    return en


def cuerpo():
    """vuelve la materia: aquí no se transforma nada, se pinta encima, a brochazos, desde la cima"""
    A, B = q('cielo'), q('cuerpo')
    C0 = A.lienzo()
    vivo_de('cielo').trazos(TRAMO['cuerpo'][0]).pinta(C0, A.diente)
    t0, du = reparte(B.R['fase'], {1: (21.75, 22.95, .30, .35), 2: (22.1, 23.2, .20, .35), 3: (22.5, 23.7, .15, .4), 4: (22.95, 24.15, .10, .4), 5: (23.4, 24.6, .08, .4), 6: (23.8, 24.7, .06, .3)}, pulso=(22.0,), empuje=1.2)
    p = Pintando(B, C0, t0, du)
    return lambda t: acaba(p.en(t), mezcla_capas(A.cap, B.cap, smooth(21.9, 23.2, t)))


# ================================================================== 4 · el humo
@functools.lru_cache(None)
def _banderas_humo():
    """qué bandera es cada píxel, de izquierda a derecha"""
    from paisajes import banderas
    out, n = np.full((H, W), -1), 0
    for pts, k, an, sd, vi in (([(-.04, .06), (.42, .34), (1.04, -.06)], 13, .06, 3, (.40, .3)), ([(.46, -.05), (.84, .30), (1.05, .30)], 8, .05, 1, (.40, .3))):
        T_, r, d = np.zeros((H, W, 3), F32), np.zeros((H, W), np.uint8), np.zeros((H, W), F32)
        banderas(T_, r, d, pts, k, an, sd, viento=vi)
        _, et = cv2.connectedComponents(cv2.erode((d > .5).astype(np.uint8), np.ones((9, 9), np.uint8)))
        for e in range(1, et.max() + 1):
            m = et == e
            if m.sum() > 900:
                out[cv2.dilate(m.astype(np.uint8), np.ones((17, 17), np.uint8)) > 0] = n
                n += 1
    return out, n


def baja():
    """el penacho de la cumbre se curva, baja y es el humo del enebro; y del humo sale todo lo demás"""
    A, B = q('cuerpo'), q('humo')
    C0 = limpio(A.lienzo(), tuple(A.fin), A)
    a, b = A.trazos(), B.trazos()
    m = mapas('humo')
    hum = m['reg'] == 1
    c = b.centro()
    ih = np.nonzero((mira(hum.astype(np.uint8), c) > 0) & (b.fase <= 5))[0]
    pl = a[(mira(mapas('cuerpo')['penacho'], a.centro()) > .22) & (a.fase <= 5)]
    A0, A1 = 24.85, 26.75
    bh = b[ih]
    # lo que está más cerca de la brasa sale antes: el penacho se vierte
    p = Paso(pl, bh, lambda ua, va, ub, vb: np.clip(1 - vb, 0, 1) * .55 + .30 * (1 - ua), dura=.52, sujeta=False, eje=1, franjas=60,
             vuelo=lambda ca, cb, s, r: (np.stack([W * .13 * np.sin(np.pi * s) * (.7 + .6 * r[:, 1]), -H * .07 * np.sin(2 * np.pi * s)], -1), .9 * np.sin(np.pi * s)))
    p.nuevo[:] = True                                                           # el penacho no se va: se prolonga
    D = dist_a(hum)
    fs = {1: 0, 2: .10, 3: .24, 4: .42, 5: .60, 6: .78, 7: .92}
    rng = np.random.default_rng(4)
    t0 = 25.55 + 1.05 * np.clip(mira(D, c) / .85, 0, 1) ** .75 + np.array([fs.get(int(f), 0) for f in b.fase]) + rng.normal(0, .035, len(b))
    ba, nb = _banderas_humo()
    ib = np.where(mira(m['reg'], c) == 5, -1, mira(ba, c))
    t0 = np.where(ib >= 0, np.maximum(t0, 26.75 + .065 * ib + .14 * (b.fase - 1)), t0)            # las banderas se tensan una a una
    es = np.zeros(len(b), bool)
    es[ih] = True

    def en(t):
        T_ = b.copia(P=b.P.copy(), w0=b.w0.copy(), w1=b.w1.copy(), c0=b.c0.copy(), c1=b.c1.copy())
        pr = np.clip((t - t0) / .17, 0, 1)
        mv, r, s = p.mueve(np.clip((t - A0) / (A1 - A0), 0, 1))
        k = ih[p.ib]
        for x in ('P', 'w0', 'w1', 'c0', 'c1'):
            getattr(T_, x)[k] = getattr(mv, x)
        pr[k] = r
        C = C0.copy()
        T_.pinta(C, B.diente, pr)
        return acaba(C, mezcla_capas(A.cap, B.cap, smooth(25.6, 27.2, t)))
    return en


@functools.lru_cache(None)
def _chispas(n=46, seed=21):
    rng = np.random.default_rng(seed)
    P = []
    for i in range(n):
        h = np.linspace(0, 1, K) ** .9 * rng.uniform(.18, .62)
        P.append(np.stack([(.566 + rng.normal(0, .028) + .10 * h ** 1.4 + .022 * np.sin(8 * h + rng.uniform(0, 6))) * W, (.93 - h) * H], -1))
    return hacer(np.array(P), rng.uniform(1.5, 2.8, n) * U, 1.2 * U, np.array((255, 190, 96)) * rng.uniform(.75, 1.05, (n, 1)), 0, seed=6), rng.uniform(0, 1, n), rng.uniform(.28, .55, n)


@functools.lru_cache(None)
def _humo_vivo():
    """el humo corre por dentro de los trazos; el paño de las banderas ondea, más cuanto más lejos de la cuerda"""
    v = vivo_de('humo')
    b = v.b
    ba, nb = _banderas_humo()
    c = b.centro()
    ib = np.where(mira(mapas('humo')['reg'], c) == 5, -1, mira(ba, c))
    s = np.nonzero(ib >= 0)[0]
    ib = ib[s]
    y0 = np.array([np.nonzero((ba == i).any(1))[0].min() for i in range(nb)])[ib]
    cu = np.clip((b.P[s, :, 1] - y0[:, None]) / (.13 * H), 0, 1.2) ** 1.2
    fx = b.P[s, :, 0] / (.085 * W)

    def trazos(t):
        T_ = v.trazos(t)
        k = float(smooth(28.75, 30.2, t))
        if k > 0:
            P = b.P.copy()
            P[s, :, 0] += 6.0 * U * cu * k * np.sin(2.3 * t + 1.1 * fx + ib[:, None])
            P[s, :, 1] += 4.5 * U * cu * k * np.sin(3.4 * t - 1.7 * fx + 2 * ib[:, None])
            T_ = T_.copia(P=P)
        return T_
    return trazos


def humo():
    B, tr = q('humo'), _humo_vivo()
    ch, fc, vc = _chispas()

    def en(t):
        C = B.lienzo()
        tr(t).pinta(C, B.diente)
        k = float(smooth(28.75, 30.2, t) * smooth(35.15, 34.6, t))
        if k > 0:
            _corre(t, ch, fc, vc, .05, k).pinta(C, B.diente)
        return acaba(C, B.cap)
    return en


# ================================================================== 5 · el hielo
def hiela():
    """las banderas pierden el color y ganan peso: cada paño es un bloque de hielo sin moverse de su sitio; el frío se extiende desde ellas"""
    A, B = q('humo'), q('hielo')
    ba, _ = _banderas_humo()
    D = dist_a(ba >= 0)
    fig = cv2.dilate((mapas('humo')['reg'] == 5).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    ca = np.array((.312, .235))                                                 # su cara, y a la vez la cabeza del doctor

    def orden(ua, va, ub, vb):
        """ella se queda hasta el final: el frío le sube por el cuerpo y lo último es el busto entero, que ya es otro con su frontal"""
        p_ = (np.clip((vb * H).astype(int), 0, H - 1), np.clip((ub * W).astype(int), 0, W - 1))
        r = np.hypot((ub - ca[0]) * W / H, vb - ca[1])
        return np.where(fig[p_], .40 + .46 * (1 - smooth(.34, .95, r)), .62 * np.clip(D[p_] / .62, 0, 1) ** .8)      # cara, cuello y hombros van juntos
    A0, A1 = 35.15, 37.0
    p = Paso(_humo_vivo()(TRAMO['hiela'][0]), B.trazos([1, 2, 3]), orden, dura=.30, franjas=90, retira=.22,
             vuelo=lambda ca, cb, s, r: (np.stack([0 * s, 34 * np.sin(np.pi * s) * s], -1), .35 * np.round(np.sin(np.pi * s) * 3) / 3 * (r[:, 1] - .5)), color=lambda s: np.clip(1.9 * s, 0, 1))

    def en(t):
        u = ease(t, A0, A1, 1.25)
        T_, r = p.en(u)
        C = A.lienzo()
        T_.pinta(C, B.diente, r)
        return acaba(C, mezcla_capas(A.cap, B.cap, smooth(.1, .9, u)))
    return en


PELDANOS = [E['hielo'] + 2.55 + .53125 * i for i in range(8)]


@functools.lru_cache(None)
def _escalera():
    """los trazos de la escalera, repartidos en ocho tramos: uno por nota"""
    B, m = q('hielo'), mapas('hielo')
    t = B.trazos([f for f in B.fin if f > 10])
    a, b = m['P_escalera0'] * (W, H), m['P_punta'] * (W, H)
    d = b - a
    k = np.clip((((t.centro() - a) @ d) / (d @ d) * 8).astype(int), 0, 7)
    i = np.lexsort((np.arange(len(t)), k))
    t, k = t[i], k[i]
    f = np.concatenate([(np.arange(n) + .5) / n for n in np.bincount(k, minlength=8) if n])
    return t, np.array(PELDANOS)[k] - .10 + .30 * f, k


def _sin_escalera(B):
    return tuple(f for f in B.fin if f < 10)


def hielo():
    B = q('hielo')
    f_ = {4: (36.95, 37.9, .10, .3), 5: (37.2, 38.3, .08, .3), 6: (37.6, 38.45, .06, .3), 7: (37.9, 38.45, .05, .3)}
    p = sigue(B, limpio(B.lienzo(), (1, 2, 3), B), 4, f_)
    n0 = max(B.fin[f] for f in _sin_escalera(B))
    p.t0, p.fin = p.t0[:n0], p.fin[:n0]
    es, t0, _ = _escalera()
    pe = None

    def en(t):
        nonlocal pe
        if t < 38.53:
            return acaba(p.en(t), B.cap)
        if pe is None:
            p.en(38.53)
            pe = Pintando(Serie(es, B.diente), p.C, t0, np.full(len(t0), .09))
        return acaba(pe.en(t), B.cap)
    return en


def alud():
    """lo claro se suelta y cae por su peso; cae más, y más, hasta que no hay cuadro"""
    A, B = q('hielo'), q('blanco')
    C0 = limpio(A.lienzo(), tuple(A.fin), A)
    a, b = A.trazos([3, 4, 5]), B.trazos([1, 2, 3, 4])
    rng = np.random.default_rng(12)
    cl = np.nonzero(a.c0.mean(1) > 118)[0]
    a = a[np.sort(rng.choice(cl, min(9000, len(cl)), replace=False))]
    ca = a.centro() / (W, H)
    ta = 42.75 + 1.05 * rng.random(len(a)) ** .6 + .25 * (1 - ca[:, 1])
    c = b.centro() / (W, H)
    ini, fin = {1: 44.05, 2: 43.75, 3: 43.30, 4: 43.05}, {1: 44.50, 2: 44.54, 3: 44.58, 4: 44.62}
    i0, i1 = (np.array([d[int(f)] for f in b.fase]) for d in (ini, fin))
    r = .55 * rng.random(len(b)) + .45 * (1 - c[:, 1] + .10 * np.sin(9 * c[:, 0]))
    tb = i0 + (i1 - i0 - .10) * np.clip(r, 0, 1) ** .62                          # cada vez más: el caudal crece hasta el golpe
    du = rng.uniform(.30, .46, len(b))
    vi = rng.normal(.10, .05, len(b))

    def en(t):
        C = C0.copy()
        d = np.maximum(t - ta, 0)
        k = d > 0
        if k.any():
            y = .5 * 3.4 * H * d[k] ** 2
            P = a.P[k] + np.stack([.10 * W * d[k] * np.sin(5 * d[k] + ca[k, 0] * 40), y], -1)[:, None]
            bl = np.clip(d[k] * 3, 0, 1)[:, None]
            f = a[k].copia(P=P.astype(F32))
            f.c0, f.c1 = f.c0 + (KHATA - f.c0) * bl, f.c1 + (KHATA - f.c1) * bl
            f.pinta(C, A.diente)
        s = (t - (tb - du)) / du
        k = s > 0
        if k.any():
            z = np.clip(s[k], 0, 1)
            cae = (1 - z ** 1.7)
            est = 1 + 1.1 * (1 - z) * (z > 0)                                    # al caer se estiran
            ce = b.P[k].mean(1, keepdims=True)
            v = b.P[k] - ce
            g = np.stack([v[..., 0] * z[:, None] + v[..., 1] * 0, v[..., 1] * est[:, None] + (1 - z)[:, None] * np.abs(v[..., 0]) * np.sign(v[..., 0])], -1)
            P = ce + g + np.stack([-vi[k] * W * cae, -(.55 + 2.2 * du[k]) * H * .62 * cae], -1)[:, None]
            b[k].copia(P=P.astype(F32)).pinta(C, B.diente)
        return acaba(C, mezcla_capas(A.cap, B.cap, smooth(43.4, 44.6, t)))
    return en


# ================================================================== 6 · la nieve
def blanco():
    """enterrados. Solo el corazón: a cada latido la sombra aprieta desde los bordes, trazo a trazo"""
    B = q('blanco')
    b = B.trazos()
    c = b.centro() / (W, H)
    rng = np.random.default_rng(1)
    r2 = np.clip(((c[:, 0] - .5) ** 2 + (c[:, 1] - .5) ** 2) * 2.4 + rng.normal(0, .05, len(b)), 0, 1)
    az = np.array((58, 72, 126), F32)

    def en(t):
        k = .22
        for a in (E['nieve'] + .95, E['nieve'] + 1.22, E['nieve'] + 1.9, E['nieve'] + 2.17):
            if t >= a:
                k += .55 * np.exp(-(t - a) / .24) * min(1, (t - a) / .06)
        k *= float(smooth(44.6, 45.3, t) * smooth(47.5, 47.1, t))
        s = np.clip(r2 * k * 2.0, 0, .66).astype(F32)[:, None]
        C = B.lienzo()
        b.copia(c0=b.c0 + (az - b.c0) * s, c1=b.c1 + (az - b.c1) * s).pinta(C, B.diente)
        return acaba(C, B.cap)
    return en


@functools.lru_cache(None)
def _vaho():
    """respira: la nube sale de la boca al soltar el aire y se deshace hacia arriba"""
    from base import Ctx
    b = q('tabei').trazos()
    c = b.centro() / (W, H)
    bo = mapas('tabei')['P_boca'] + (-.004, .004)
    n = Ctx(W // 2, H // 2, 77).fbm(7, 4)

    def trazos(t):
        d = np.zeros(len(b), F32)
        for a, dur in TIEMPO['nieve'][2][1:]:
            for ini, fu in ((a + .42 * dur, 1.0), (a + .42 * dur + .28, .85), (a + .42 * dur + .6, .6)):
                s = (t - ini) / 1.7
                if not 0 < s < 1:
                    continue
                e = s ** .62
                x, y = (c[:, 0] - bo[0] + .085 * e) * W / H, c[:, 1] - bo[1] + .20 * e ** 1.2 - .012
                ra = .016 + .105 * e
                q_ = n[np.clip(((c[:, 1] + .25 * e) % 1 * H / 2).astype(int), 0, H // 2 - 1), np.clip(((c[:, 0] + .12 * e) % 1 * W / 2).astype(int), 0, W // 2 - 1)]
                d = np.maximum(d, fu * np.exp(-(x * x + y * y) / ra ** 2) * smooth(.34, .62, q_) * (1 - s) ** 1.1 * min(1, s * 12))
        if d.max() <= 0:
            return b
        k = (.62 * d)[:, None].astype(F32)
        v = np.array((226, 230, 240), F32)
        return b.copia(c0=b.c0 + (v - b.c0) * k, c1=b.c1 + (v - b.c1) * k)
    return trazos


def aparta():
    """el pincel quita nieve en vez de poner pintura: los trazos se levantan uno a uno, a manotazos, y debajo está ella"""
    A, B = q('blanco'), q('tabei')
    va = _vaho()
    a = A.trazos()
    c = a.centro() / (W, H)
    rng = np.random.default_rng(1975)
    m = mapas('tabei')
    ca = m['P_cara']
    cam = L.camino([tuple(m['P_ojo_i']), tuple(m['P_ojo_d']), (ca[0], ca[1] + .16), (ca[0] + .10, ca[1] - .02), (ca[0] - .04, ca[1] - .30), (ca[0] - .22, ca[1]), (ca[0] - .1, ca[1] + .36), (ca[0] + .26, ca[1] + .30),
                    (ca[0] + .30, ca[1] - .30), (.03, .1), (.04, .9), (.72, .95), (.74, .1), (.97, .3), (.97, .9)], .018, .0)
    k = cam(c[:, 0], c[:, 1], None, rng)
    t0 = 47.55 + 2.75 * np.clip(k, 0, 1) ** .82 + rng.uniform(0, .05, len(a))
    d = (c - ca) * (W / H, 1)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-3)[:, None]

    def en(t):
        s = np.clip((t - t0) / .30, 0, 1)
        vivo = s < 1
        C = B.lienzo()
        va(t).pinta(C, B.diente)
        z = s[vivo] ** 1.6
        f = a[vivo]
        P = f.P + (np.stack([d[vivo, 0], d[vivo, 1] * .7 - .25], -1) * (170 * z)[:, None])[:, None]
        f.copia(P=P.astype(F32)).pinta(C, A.diente, (1 - s[vivo] ** 2.2).astype(F32))
        return acaba(C, mezcla_capas(A.cap, B.cap, smooth(47.7, 49.8, t)))
    return en


@functools.lru_cache(None)
def _copos(n=70, seed=3):
    rng = np.random.default_rng(seed)
    P = []
    for i in range(n):
        h = np.linspace(0, 1, K)
        x0, y0 = rng.uniform(-.1, 1.0), rng.uniform(-.25, .5)
        P.append(np.stack([(x0 + .16 * h + .02 * np.sin(6 * h + i)) * W, (y0 + .60 * h) * H], -1))
    return hacer(np.array(P), rng.uniform(2, 5, n) * U, 1.5 * U, np.array((250, 249, 246)), .5, seed=7), rng.uniform(0, 1, n), rng.uniform(.14, .30, n)


def tabei():
    B, va = q('tabei'), _vaho()
    co, f, v = _copos()

    def en(t):
        C = B.lienzo()
        va(t).pinta(C, B.diente)
        _corre(t, co, f, v, .035, float(smooth(50.7, 51.6, t))).pinta(C, B.diente)
        return acaba(C, B.cap)
    return en


# ================================================================== 7 · la foto
def _bil(Q, u, v):
    return (Q[0] * ((1 - u) * (1 - v))[..., None] + Q[1] * (u * (1 - v))[..., None] + Q[2] * (u * v)[..., None] + Q[3] * ((1 - u) * v)[..., None])


def cabe():
    """toda la nieve cabe en una fotografía: cada trazo vuela a su sitio dentro del papel, y alrededor de él se pinta 1924"""
    A, B = q('tabei'), q('foto')
    m = mapas('foto')
    Q = m['quad'] * (W, H)
    a = _vaho()(TRAMO['cabe'][0])
    fi, a = a[a.fase > 4], a[a.fase <= 4]
    b = B.trazos()
    c = a.centro() / (W, H)
    rng = np.random.default_rng(7)
    ce = Q.mean(0)
    D = np.hypot(*((c * (W, H) - ce) / H).T)
    ts = 52.85 + 1.05 * np.clip(1 - D / D.max(), 0, 1) ** .8 + rng.uniform(0, .16, len(a))
    dst = _bil(Q, np.clip(a.P[..., 0] / W, .03, .97), np.clip(a.P[..., 1] / H, .03, .97))
    k = np.hypot(*(Q[1] - Q[0])) / W
    pap = np.zeros((H, W), np.uint8)
    cv2.fillPoly(pap, [np.round(Q).astype(np.int32)], 1)
    Db = dist_a(pap > 0)
    cb = b.centro()
    fs = {0: 0, 1: 0, 2: .12, 3: .28, 4: .46, 5: .66, 6: .84, 7: 1.0}
    tb = 53.35 + 1.35 * np.clip(mira(Db, cb) / 1.15, 0, 1) ** .85 + np.array([fs[int(f)] for f in b.fase]) + rng.normal(0, .03, len(b))
    tb[b.fase == 0] = 53.45 + .4 * rng.random((b.fase == 0).sum())
    papel = np.array((238, 230, 212), F32)

    def en(t):
        C = B.lienzo()
        pr = np.clip((t - tb) / .16, 0, 1)
        if t > 53.3:
            b.pinta(C, B.diente, pr)
        s = np.clip((t - ts) / .62, 0, 1)
        v = s < 1
        if v.any():
            z = (s[v] ** 2.4)[:, None, None]
            gi = np.sin(np.pi * s[v])[:, None]
            f = a[v]
            P = f.P + (dst[v] - f.P) * z
            n = np.stack([-(ce[1] - f.P.mean(1)[:, 1]), ce[0] - f.P.mean(1)[:, 0]], -1)
            P = P + (n * gi * .16)[:, None]
            w = 1 + (k - 1) * z[:, 0, 0]
            co = np.clip(s[v] * 1.5, 0, 1)[:, None]
            f = f.copia(P=P.astype(F32), w0=np.maximum(f.w0 * w, 1.1).astype(F32), w1=np.maximum(f.w1 * w, 1.1).astype(F32), c0=(f.c0 + (papel - f.c0) * co).astype(F32), c1=(f.c1 + (papel - f.c1) * co).astype(F32))
            f.pinta(C, A.diente)
        if t < 53.3:
            fi.pinta(C, A.diente, np.full(len(fi), 1 - smooth(52.85, 53.15, t), F32) * (mira(Db, fi.centro()) > 0))
        return acaba(C, mezcla_capas(A.cap, B.cap, smooth(53.2, 54.4, t)))
    return en


def foto():
    B, v = q('foto'), vivo_de('foto')

    def en(t):
        C = B.lienzo()
        v.trazos(t).pinta(C, B.diente)
        return acaba(C, B.cap)
    return en


def borra():
    """los trazos se retiran en el orden contrario: primero Irvine, luego la arista, luego él. Solo queda, donde estaba el bolsillo, el papel"""
    B, vi = q('foto'), vivo_de('foto')
    m = mapas('foto')
    b = B.trazos()
    c = b.centro()
    Q = m['quad'] * (W, H)
    pap = np.zeros((H, W), np.uint8)
    cv2.fillPoly(pap, [np.round(Q).astype(np.int32)], 1)
    D = mira(dist_a(pap > 0), c)
    fig, ir = mira(m['fig'].astype(np.uint8), c) > 0, mira(m['irvine'].astype(np.uint8), c) > 0
    rng = np.random.default_rng(99)
    t0 = 59.55 + 1.6 * np.clip(1 - D / 1.25, 0, 1) ** 1.1 + .70 * fig - .45 * ir + rng.uniform(0, .30, len(b)) - .10 * (b.fase - 1)
    t0[b.fase == 0] = 1e9
    d = np.stack([np.full(len(b), .8), -.35 + .5 * rng.random(len(b))], -1)

    def en(t):
        s = np.clip((t - t0) / .42, 0, 1)
        v = s < 1
        f = vi.trazos(t)[v]
        P = f.P + (d[v] * (60 * s[v] ** 1.5)[:, None])[:, None]
        C = B.lienzo()
        f.copia(P=P.astype(F32)).pinta(C, B.diente, (1 - s[v] ** 1.6).astype(F32))
        return acaba(C, B.cap)
    return en


# ================================================================== 8 · el aire
def _fila():
    return mapas('aire')['fila'] * (W, H)


def lampara(p, k, seed=0):
    """una frontal: un punto de luz y unos arrastres secos alrededor. k: 0 apagada, 1 encendida"""
    rng = np.random.default_rng(seed)
    P, w, c, s = [], [], [], []
    for i in range(7):
        an, r = rng.uniform(0, 6.28), rng.uniform(3, 10) * U
        x = np.linspace(-1, 1, K)
        P.append(p + np.stack([np.cos(an) * r + x * rng.uniform(5, 11) * U, np.sin(an) * r * .6 + x * rng.uniform(-2, 2) * U], -1))
        w.append(rng.uniform(3, 6) * U * k)
        c.append((150, 104, 50))
        s.append(1.0)
    for r, col, g in ((3.2, (236, 178, 92), 5.2), (1.2, (255, 240, 206), 4.2)):
        x = np.linspace(-1, 1, K)
        P.append(p + np.stack([x * r * U, .2 * x * U], -1))
        w.append(g * U * k)
        c.append(col)
        s.append(0)
    return P, w, c, s


def _puesto(i, t, n=23):
    """dónde va la luz i: suben, tan despacio que casi no se nota"""
    f = _fila()
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(f, axis=0).T))]
    x = l[-1] * (.035 + .945 * i / (n - 1) + .014 * (t - 63.62) / 7)
    return np.array([np.interp(x, l, f[:, j]) for j in (0, 1)]) + (0, -4 * U + 1.2 * U * np.sin(1.9 * t + i))


def _luces(t):
    n = 23
    P, w, c, s = [], [], [], []
    for i in range(n):
        e = 63.62 + (6.35 * (i / (n - 1)) ** .85 if i else -.27)                     # se encienden de abajo arriba, cada vez más despacio
        k = float(smooth(e, e + .22, t))
        ap = 70.55 + .038 * i                                                    # y se apagan en el mismo orden
        k *= float(smooth(ap + .12, ap, t)) if i < n - 1 else 1.0
        if k <= 0:
            continue
        p = _puesto(i, t)
        k *= .86 + .14 * np.sin(7 * t + 2.3 * i)
        a = lampara(p, k * (1.25 - .45 * i / n), i)
        for x_, y_ in zip((P, w, c, s), a):
            x_ += y_
    return hacer(np.array(P), np.array(w), np.array(w) * .8, np.array(c), np.array(s), seed=1) if P else None


def encoge():
    """el rectángulo se encoge hasta ser un punto, cae hacia la ladera y es la primera frontal"""
    B, A = q('foto'), q('aire')
    b = B.trazos([0])
    ce, de = b.P.mean((0, 1)), _puesto(0, 63.62)
    ba, bb = B.lienzo(), A.lienzo()

    def en(t):
        s = ease(t, 62.75, 63.62, 2.2)
        k = (1 - s) + .030 * s
        p = ce + (de - ce) * ease(t, 62.95, 63.66, 1.8) + (0, -H * .07 * np.sin(np.pi * ease(t, 62.95, 63.66, 1.5)))
        an = 1.9 * s
        d = b.P - ce
        d = np.stack([d[..., 0] * np.cos(an) - d[..., 1] * np.sin(an), d[..., 0] * np.sin(an) + d[..., 1] * np.cos(an)], -1)
        C = ba + (bb - ba) * F32(smooth(62.9, 63.7, t))
        b.copia(P=(d * k + p).astype(F32), w0=np.maximum(b.w0 * F32(k), 1.3), w1=np.maximum(b.w1 * F32(k), 1.3)).pinta(C, B.diente)
        return acaba(C, mezcla_capas(B.cap, A.cap, smooth(62.9, 63.7, t)))
    return en


@functools.lru_cache(None)
def _calvo():
    """el pincel pierde cerdas: cuanto más arriba y más tarde, menos trazos, más secos y más estrechos. En la cima queda la tercera parte"""
    A = q('aire')
    a = A.trazos()
    c = a.centro()
    y = c[:, 1] / H
    rng = np.random.default_rng(8000)
    p1 = mapas('aire')['punta']
    alto = smooth(1.02, float(p1[1]) + .02, y + .05 * np.sin(c[:, 0] / 170))
    vive = rng.random(len(a)) < 1 - .70 * alto ** .9
    vive |= (a.fase == 1) & (alto < .4)
    a, alto, y = a[vive], alto[vive], y[vive]
    a.seco = np.clip(a.seco + .75 * alto, 0, 1.15).astype(F32)
    f = (1 - .42 * alto).astype(F32)
    a.w0, a.w1 = a.w0 * f, a.w1 * f
    # cada respiración pinta un trozo de ladera, de abajo arriba; la última apenas llega
    cor = [r[0] for r in TIEMPO['aire'][2]]
    dur = [r[1] for r in TIEMPO['aire'][2]]
    cor[0] = 63.64
    k = np.clip(alto * 4.2 - .1 + rng.normal(0, .22, len(a)), 0, 4.3)
    i = k.astype(int)
    fr = np.array([0, 0, .09, .20, .32, .42, .50, .56])[np.minimum(a.fase, 7)]
    t0 = np.array(cor)[i] + np.array(dur)[i] * np.clip(.02 + .40 * (k - i) + fr * np.where(i == 4, .06, .8), 0, .92)
    return a, t0


def aire():
    A = q('aire')
    a, t0 = _calvo()
    o = np.argsort(np.maximum.reduceat(t0, [0]) * 0 + t0, kind='stable')
    s, tt = a[o], t0[o]
    p = Pintando(Serie(s, A.diente), A.lienzo(), tt, np.full(len(tt), .13))

    def en(t):
        C = p.en(t)
        C = C.copy() if C is p.C else C
        lu = _luces(t)
        if lu is not None:
            lu.pinta(C, A.diente)
        return acaba(C, A.cap)
    return en


def apaga():
    """no queda aire: todos los trazos se recogen a la vez hacia donde nacieron, y solo sigue encendida la luz más alta"""
    A, B = q('aire'), q('lapiz')
    a, t0 = _calvo()
    o = np.argsort(t0, kind='stable')
    s = a[o]
    c = s.centro() / (W, H)
    fi = _puesto(22, 71.0) / (W, H)
    d = np.hypot((c[:, 0] - fi[0]) * W / H, c[:, 1] - fi[1])
    rng = np.random.default_rng(3)
    ts = 70.62 + .55 * (1 - np.clip(d / d.max(), 0, 1)) ** 1.2 + rng.uniform(0, .12, len(s))
    ba, bb = A.lienzo(), B.lienzo()
    ini = _primero()

    def en(t):
        z = smooth(70.7, 71.5, t)
        C = ba + (bb - ba) * F32(z)
        pr = 1 - np.clip((t - ts) / .26, 0, 1) ** 1.3
        s.pinta(C, A.diente, pr.astype(F32))
        lu = _luces(t)
        if lu is not None and t < 71.35:
            lu.pinta(C, A.diente)
        elif t >= 71.35:                                                         # la última luz es ya la punta del lápiz, y va hacia donde empezará la línea
            u = ease(t, 71.35, 71.75, 1.6)
            p0 = _puesto(22, 71.35)
            p = p0 + (ini - p0) * u
            x = np.linspace(-1, 1, K)
            hacer(np.stack([p[0] + x * 2.2 * U, p[1] + 0 * x], -1)[None], 3.6 * U, 3.6 * U, (246, 240, 226), 0).pinta(C, A.diente)
        return acaba(C, mezcla_capas(A.cap, B.cap, z))
    return en


# ================================================================== 9 · el lápiz
def _primero():
    b = q('lapiz')
    return b.R['P'][b.R['ini'][0]].astype(float)


def _color_lapiz():
    B = q('lapiz')
    t = B.trazos([6])
    az = (t.c0[:, 2] > t.c0[:, 0] + 30)
    ma = ~az & (t.c0[:, 1] > 120)
    e = np.zeros(len(t))
    e[az] = 75.22 + .055 * np.arange(az.sum())
    ro = ~az & ~ma
    e[ro] = 76.42 + .055 * np.arange(ro.sum())
    e[ma] = 77.0
    return t, e


def lapiz():
    """un solo pelo. La línea va y vuelve, a ratos, y se para a mirar"""
    B = q('lapiz')
    f = B.R['fase']
    n = max(B.fin[k] for k in B.fin if k != 6)
    t0, du = reparte(f, {1: (71.75, 72.7, .34, .1), 2: (72.0, 74.95, .22, .25), 3: (73.9, 76.2, .16, .3), 4: (74.4, 78.6, .10, .55)}, pulso=(72.6, 73.4, 74.35, 75.25, 76.45, 77.6), empuje=1.5)
    p = Pintando(B, B.lienzo(), t0, du)
    p.t0, p.fin = p.t0[:n], p.fin[:n]
    tc, ec = _color_lapiz()

    def en(t):
        C = p.en(t)
        C = C.copy() if C is p.C else C
        tc.pinta(C, B.diente, np.clip((t - ec) / .16, 0, 1).astype(F32) if t > 75 else np.zeros(len(tc), F32))
        return acaba(C, B.cap)
    return en


# ================================================================== 10 · volver
def abre():
    """el rojo y el azul del lápiz se abren a brochazos hasta los bordes, y de su mezcla salen todos los colores que faltaban"""
    A, B = q('lapiz'), q('volver')
    C0 = limpio(A.lienzo(), tuple(A.fin), A)
    b = B.trazos()
    c = b.centro()
    tc, _ = _color_lapiz()
    ce = tc.P.mean((0, 1))
    az = tc.P[tc.c0[:, 2] > tc.c0[:, 0] + 30].mean((0, 1))
    ej = (ce - az) / np.linalg.norm(ce - az)                                     # hacia el lado rojo
    d = (c - ce) / H
    D = np.hypot(*d.T)
    rng = np.random.default_rng(11)
    lado = d @ ej / np.maximum(D, 1e-3) + .35 * np.sin(5 * np.arctan2(d[:, 1], d[:, 0])) + rng.normal(0, .25, len(b))
    fs = {1: 0, 2: .16, 3: .38, 4: .62, 5: .86, 6: 1.05, 7: 1.15}
    y = np.clip(D / D.max(), 0, 1)
    t0 = 79.55 + np.interp(y, (0, .10, .22, 1), (0, .75, 1.35, 2.15)) + np.array([fs[int(f)] for f in b.fase]) + rng.normal(0, .03, len(b))
    vivo = np.where((lado > 0)[:, None], ROJO, AZUL) * rng.uniform(.75, 1.25, (len(b), 1)).astype(F32)
    vivo = np.clip(vivo * (.55 + .75 * (b.c0.mean(1) / 160))[:, None], 0, 255)
    tz = np.where(b.fase <= 3, t0 + .30, t0 - 1)                                  # solo lo grueso nace rojo o azul

    def en(t):
        s = (t - t0) / .22
        v = s > 0
        C = C0.copy()
        if v.any():
            k = smooth(0, .85, t - tz[v])[:, None]
            f = b[v]
            f.copia(c0=(vivo[v] + (f.c0 - vivo[v]) * k).astype(F32), c1=(vivo[v] + (f.c1 - vivo[v]) * k).astype(F32)).pinta(C, B.diente, np.clip(s[v], 0, 1).astype(F32))
        return acaba(C, mezcla_capas(A.cap, B.cap, smooth(80.6, 82.2, t)))
    return en


def volver():
    """el sol sube: la sombra de la montaña se recoge hacia la montaña"""
    B, v = q('volver'), vivo_de('volver')

    def en(t):
        C = B.lienzo()
        v.trazos(t).pinta(C, B.diente)
        return acaba(C, B.cap)
    return en


# ================================================================== tramos
TRAMOS = [('piedra', 0, 2.5), ('caida', 2.5, 5.45), ('caliza', 5.45, 6.35), ('moja', 6.35, 7.75), ('nado', 7.75, 9.55), ('sube', 9.55, 12.62), ('cumbre', 12.62, 13.45), ('aplana', 13.45, 14.85), ('mapa', 14.85, 17.65),
          ('traga', 17.65, 19.35), ('cielo', 19.35, 21.75), ('cuerpo', 21.75, 24.85), ('baja', 24.85, 28.75), ('humo', 28.75, 35.15), ('hiela', 35.15, 37.0), ('hielo', 37.0, 42.75), ('alud', 42.75, 44.65), ('blanco', 44.65, 47.55),
          ('aparta', 47.55, 50.7), ('tabei', 50.7, 52.85), ('cabe', 52.85, 56.0), ('foto', 56.0, 59.35), ('borra', 59.35, 62.75), ('encoge', 62.75, 63.62), ('aire', 63.62, 70.62), ('apaga', 70.62, 71.75), ('lapiz', 71.75, 79.55),
          ('abre', 79.55, 83.4), ('volver', 83.4, DURACION)]
TRAMO = {n: (a, b) for n, a, b in TRAMOS}


def cuadros_de(n):
    a, b = TRAMO[n]
    return range(int(round(a * FPS)), int(round(b * FPS)))


def fotograma(en, t):
    return np.clip(camara(en(t), *enfoque(t)), 0, 255)


if __name__ == '__main__':
    if sys.argv[1] == 'ver':
        n = int(sys.argv[4]) if len(sys.argv) > 4 else 4
        o = []
        for nom in sys.argv[2].split(','):
            t = time.time()
            en = globals()[nom]()
            t1, fr = time.time(), cuadros_de(nom)
            for i in np.round(np.linspace(0, len(fr) - 1, n)).astype(int):
                o.append(cv2.resize(fotograma(en, fr[i] / FPS), (960, 540), interpolation=cv2.INTER_AREA).astype(np.uint8))
                cv2.putText(o[-1], f'{nom} {fr[i] / FPS:.2f}', (10, 528), 0, .5, (255, 255, 255), 1, cv2.LINE_AA)
            print(f'{nom}: preparar {t1 - t:.1f} s, {(time.time() - t1) / n:.2f} s por fotograma ({len(fr)})', flush=True)
        if len(o) % 2:
            o.append(np.zeros_like(o[0]))
        cv2.imwrite(sys.argv[3], np.vstack([np.hstack(o[i:i + 2]) for i in range(0, len(o), 2)])[..., ::-1], [1, 88])
    else:
        nom, sal = sys.argv[2:4]
        en = globals()[nom]()
        ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', str(FPS), '-i', '-', '-c:v', 'libx264rgb', '-preset', 'veryfast', '-qp', '8', sal + '.tmp.mkv'], stdin=subprocess.PIPE)
        for f in cuadros_de(nom):
            ff.stdin.write(np.round(fotograma(en, f / FPS)).astype(np.uint8).tobytes())
        ff.stdin.close()
        if ff.wait() == 0:
            os.replace(sal + '.tmp.mkv', sal)
