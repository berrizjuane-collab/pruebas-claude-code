"""escarcha.py — helechos de escarcha: el hielo que crece en un cristal, tallo a tallo. Cada rama es una pincelada y sabe a qué hora le llega el frío."""
import numpy as np

import motor as MO
from base import F32
from motor import H, W, c_

FONDO = [(30, 48, 80), (38, 60, 96), (48, 72, 108), (26, 40, 70)]


def _curva(p, a, L, giro, n):
    """un tallo que arranca en p con rumbo a, mide L y se va curvando"""
    s = np.linspace(0, 1, n)
    an = a[:, None] + giro[:, None] * s[None]
    d = np.stack([np.cos(an), np.sin(an)], -1) * (L / (n - 1))[:, None, None]
    return p[:, None] + np.concatenate([np.zeros((len(p), 1, 2)), np.cumsum(d[:, :-1], 1)], 1), an


def _en(P, u):
    """punto y rumbo a una fracción u de cada curva"""
    n = P.shape[1]
    q = np.clip(u, 0, 1) * (n - 1.001)
    i = q.astype(int)
    f = (q - i)[:, None]
    k = np.arange(len(P))
    a, b = P[k, i], P[k, i + 1]
    return a + (b - a) * f, np.arctan2(b[:, 1] - a[:, 1], b[:, 0] - a[:, 0])


def helechos(t0, marco, vel=950.0, seed=8, tallos=46, afuera=False):
    """marco = (x0, y0, x1, y1): la ventana por la que se mira. El frío entra por los bordes y corre hacia dentro.
    → registro de trazos y hora de cada uno"""
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = marco
    w, h = x1 - x0, y1 - y0
    esc = w / W                                            # los helechos se dibujan para verse a este aumento
    per = 2 * (w + h)
    s = (np.arange(tallos) + r.uniform(.15, .85, tallos)) / tallos * per
    p, a = np.empty((tallos, 2)), np.empty(tallos)
    for k, v in enumerate(s):
        if v < w:
            p[k], a[k] = (x0 + v, y0 - 6), np.pi / 2
        elif v < w + h:
            p[k], a[k] = (x1 + 6, y0 + v - w), np.pi
        elif v < 2 * w + h:
            p[k], a[k] = (x1 - (v - w - h), y1 + 6), -np.pi / 2
        else:
            p[k], a[k] = (x0 - 6, y1 - (v - 2 * w - h)), 0.0
    a = a + np.pi * afuera + r.normal(0, .42, tallos)
    p = p - np.stack([np.cos(a), np.sin(a)], -1) * (r.uniform(0, 95, tallos) * esc)[:, None]             # no arrancan todos de la misma raya
    L = np.where(r.random(tallos) < .35, r.uniform(.55, .95, tallos), r.uniform(.22, .5, tallos)) * w * .62
    ini = t0 + r.uniform(0, .22, tallos) + .18 * (r.random(tallos) < .3)
    G, an = _curva(p, a, L, r.normal(0, .55, tallos), 14)
    P, W0, W1, T, D, K = [], [], [], [], [], []

    def mete(C, w0, w1, t, d, k):
        q = np.linspace(0, C.shape[1] - 1, 6)
        i = np.minimum(q.astype(int), C.shape[1] - 2)
        P.append(C[:, i] + (C[:, i + 1] - C[:, i]) * (q - i)[None, :, None]); [q.append(np.broadcast_to(np.asarray(e, float), (len(C),))) for q, e in ((W0, w0), (W1, w1), (T, t), (D, d), (K, k))]
    v = vel * esc
    # el tallo: en tramos, para que se vea avanzar
    for j in range(0, 13, 3):
        C = G[:, j:j + 5] if j + 5 <= 14 else G[:, j:]
        u0, u1 = j / 13, min(1, (j + 4) / 13)
        mete(C, 4.4 * esc * (1.15 - u0), 4.4 * esc * (1.15 - u1), ini + u0 * L / v, (u1 - u0) * L / v, 1)
    # ramas y barbas
    for ti in range(tallos):
        n = int(L[ti] / (11.5 * esc))
        u = (np.arange(n) + r.uniform(.2, .8, n)) / n
        lado = np.where(np.arange(n) % 2, 1, -1)
        b, rum = _en(np.repeat(G[ti:ti + 1], n, 0), u)
        l = (132 * esc) * np.sin(np.pi * np.clip(u * .86 + .14, 0, 1)) ** .8 * r.uniform(.45, 1.15, n) * (.55 + .45 * L[ti] / L.max())
        R, _ = _curva(b, rum + lado * r.normal(1.02, .10, n), l, -lado * r.uniform(.1, .5, n), 7)
        tb = ini[ti] + u * L[ti] / v
        mete(R, 3.0 * esc * np.ones(n), .9 * esc * np.ones(n), tb, l / v * 1.5 + .03, 2)
        m = np.maximum(2, (l / (8.0 * esc)).astype(int))
        k = np.repeat(np.arange(n), m)
        j = np.concatenate([(np.arange(q) + .5) / q for q in m])
        la = np.where(np.concatenate([np.arange(q) % 2 for q in m]), 1, -1)
        b2, ru2 = _en(R[k], j)
        l2 = l[k] * .34 * (1 - j) ** .7 * r.uniform(.5, 1.2, len(k)) + 3 * esc
        S, _ = _curva(b2, ru2 + la * r.normal(.98, .12, len(k)), l2, -la * .2, 4)
        mete(S, 1.9 * esc * np.ones(len(k)), .7 * esc * np.ones(len(k)), tb[k] + j * l[k] / v * 1.5 + .02, np.full(len(k), .07), 3)
    n = sum(len(q) for q in P)
    P, W0, W1, T, D, K = (np.concatenate(q) for q in (P, W0, W1, T, D, K))
    # cuanto más adentro, más callado: ahí van las letras y el hombre
    c = P[:, 3]
    bor = np.minimum.reduce([c[:, 0] - x0, x1 - c[:, 0], (c[:, 1] - y0) * 1.25, (y1 - c[:, 1]) * 1.25]) / (.5 * h)
    if afuera:
        bor = -bor * .8
    q = np.clip(.98 - 1.02 * np.clip(bor, 0, 1) ** .75, .10, 1)[:, None] * r.uniform(.72, 1.05, (n, 1))
    col = c_(52, 78, 116) * (1 - q) + np.where(r.random((n, 1)) < .25, c_(168, 204, 226), c_(228, 238, 243)) * q
    R = MO.registro(P, W0, col, seco=np.where(K == 1, .45, .30), fase=3 + K, seed=seed)
    R['w1'] = W1.astype(F32)
    return R, T, np.maximum(D, .05), ini.min()


def cristal(t0, marco, seed=9):
    """debajo de los helechos, el cristal que se empaña: brochazos hondos que entran desde los bordes"""
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = marco
    w, h = x1 - x0, y1 - y0
    esc = w / W
    A, B = [], []
    for nv, (n, an, la) in enumerate(((620, 62, 300), (1500, 34, 210), (2600, 17, 140)), 1):
        # algo más de lo que se ve: cuando la cámara se abra, no puede haber un borde
        x, y = r.uniform(x0 - 60 * esc, x1 + 60 * esc, n), r.uniform(y0 - 60 * esc, y1 + 60 * esc, n)
        bor = np.minimum.reduce([x - x0, x1 - x, y - y0, y1 - y]) / (.5 * h)
        # en los bordes el frío entra; en el centro, el pincel se tumba y se calla
        hacia = np.arctan2(.5 * (y0 + y1) - y, .5 * (x0 + x1) - x)
        k = np.clip(bor * 1.5, 0, 1)
        a = np.where(r.random(n) < 1 - k, hacia + r.normal(0, .45, n), -.16 + r.normal(0, .16, n))
        t = np.linspace(-.5, .5, 5)
        l = la * esc * r.uniform(.6, 1.3, n)
        P = np.stack([x[:, None] + np.cos(a)[:, None] * l[:, None] * t, y[:, None] + np.sin(a)[:, None] * l[:, None] * t], -1) + (6 * esc * np.sin(t * 6 + x[:, None]))[..., None]
        fo = np.array(FONDO, F32)[r.integers(0, 4, n)]
        fo = fo + (c_(33, 53, 88) - fo) * (.72 * k)[:, None]
        q = fo * r.normal(1, .07, (n, 1)) * (1 - .0 * k[:, None]) + c_(26, 30, 34) * np.clip(1 - bor * 1.4, 0, 1)[:, None]
        A.append(MO.registro(P, an * esc * r.uniform(.7, 1.2, n), np.clip(q, 0, 255), seco=.5, fase=nv, seed=seed + nv))
        B.append(t0 + .03 + .62 * np.clip(bor, 0, 1) ** .9 + .09 * nv + r.random(n) * .12)
    return MO.junta(*A), np.concatenate(B)
