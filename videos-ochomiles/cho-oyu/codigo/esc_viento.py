"""0–9 s · Cruza el viento. Antes que la montaña está lo que pasa por encima: las hebras de aire rodean algo que todavía no se ve, y ese hueco es el Cho Oyu."""
import numpy as np

import aire
import monte as MT
import rio
from taller import *

PASO_ = (355.0, 640.0)                                     # un poco por encima del Nangpa La: lo cruzamos volando bajo


def _hace():
    v = MT.vista()
    q = MT.pinta_monte(v)
    r = rio.abre(CA + 'monte_r.npz')
    m = r.medio()
    ix, iy = np.clip(m[:, 0], 0, W - 1).astype(int), np.clip(m[:, 1], 0, H - 1).astype(int)
    cielo = q['cielo'][iy, ix]
    D = np.where(q['cielo'], 1e6, np.maximum(v.D, 300.0))[iy, ix].astype(F32)
    g = np.random.default_rng(4)
    n = len(r)
    # el cielo entra en racha, de izquierda a derecha; el monte espera a la luz
    fr = np.interp(m[:, 1], np.linspace(0, H, 60), np.convolve(g.random(62), [.25, .5, .25], 'valid'))                    # el frente de la racha no es una regla
    n0 = .62 + 1.75 * np.clip(m[:, 0] / W, 0, 1) + 1.05 * (fr - .2) + .12 * r.niv + g.exponential(.16, n)
    n1 = 3.0 + 1.55 * np.clip(m[:, 0] / W, 0, 1) ** .9 + .30 * (m[:, 1] / H) + .17 * r.niv + g.random(n) * .28
    r.nace = np.where(cielo, n0, n1).astype(F32)
    r.pinta = np.where(cielo, .30, .13).astype(F32)
    # las hebras del principio: vienen de fuera y rodean el hueco
    k = 620
    y = np.r_[g.uniform(-40, 760, k)]
    P, cnt = aire.hebras(q['aire'], ~q['cielo'], np.full(k, -40.0), y, 14.0, 160)
    ok = cnt > 12
    P, cnt = P[np.repeat(ok, cnt)], cnt[ok]
    k = len(cnt)
    w = np.exp(g.uniform(np.log(1.8), np.log(8.5), k))
    c = c_(120, 196, 186) + (c_(238, 244, 230) - c_(120, 196, 186)) * g.random((k, 1)) ** 1.2 + g.normal(0, 5, (k, 3))
    L = g.uniform(700, 2100, k)
    h = rio.Rio(P, cnt, w, np.clip(c, 0, 255), g.integers(0, 2 ** 31, k), 7, L, seco=.80, corre=g.uniform(2.2, 4.2, k), nace=np.where(np.arange(k) < 26, g.uniform(0, .5, k), g.uniform(.4, 2.6, k)), pinta=.42, brinco=12,
                lleno=g.uniform(.10, .34, k))
    return dict(r=r, cielo=cielo, D=D, h=h, orden=g.random(k))


def pinta(C, t):
    if t > 9.9:
        return C
    e = una_vez('e_viento', _hace)
    r, ci = e['r'], e['cielo']
    m = 11900.0 * float(acel(6.75, 9.15, t, 3.2)) + 260.0 * float(np.clip((t - 3) / 6, 0, 1))
    if t < 3.0:
        corre(C, r, t, quien=ci)
    else:
        s = e['D'] / np.maximum(e['D'] - m, 1.0)
        k = float(suave(7.0, 9.1, t))
        s = np.where(e['D'] - m < 260, 0, np.minimum(s, 40)).astype(F32)
        s[ci] = 1 + 1.7 * k
        P = (r.P - PASO_) * np.repeat(s, r.cnt)[:, None] + PASO_
        # el paso se viene al centro del cuadro mientras entramos en él
        P = (P + (k * 520, k * -90)).astype(F32)
        quien = s > 0
        if t > 8.9:
            quien = quien & ci
        corre(C, r, t, P, s ** .92, quien=quien)
    # las hebras sueltas siguen por encima, cada vez menos
    q = e['orden'] < np.interp(t, [0, 2.8, 4.0, 6.5, 8.0, 9.2], [1, 1, .16, .10, .5, .9])
    corre(C, e['h'], t, quien=q)
    return C
