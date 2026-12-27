"""equipo.py — lo que se lleva a ocho mil metros: casco y frontal, máscara de oxígeno, capucha, arnés, mochila, botas y crampones, cuerdas y puños."""
import bpy
import numpy as np
from scipy.spatial import cKDTree

import piezas as K
from figura import *
from montanero import guante, mascara

NEGRO = (.028, .030, .036)


def cabeza_a(c, V):
    return bl(en_cabeza(c, V))


def lazo(P, r, m, idx, nom, n=9, cerrado=False, sub=0):
    P = np.asarray(P, float)
    if cerrado:
        P = np.vstack([P, P[:2]])
    V, F = K.tubo(P, r, n, not cerrado)
    return K.pon(nueva(nom, bl(V), F), m, idx, sub)


def cinta(P, N, ancho, grueso, m, idx, nom):
    """una correa plana a lo largo de P con la cara hacia N"""
    P, N = np.asarray(P, float), np.asarray(N, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    N = N - T * (N * T).sum(1, keepdims=True)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    B = np.cross(T, N)
    a, g = ancho / 2, grueso
    V = np.stack([P + B * a, P + B * a * .8 + N * g, P - B * a * .8 + N * g, P - B * a], 1).reshape(-1, 3)
    F = [[i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j] for i in range(len(P) - 1) for j in range(4)]
    return K.pon(nueva(nom, bl(V), F), m, idx, 1)


# ---------------------------------------------------------------- la cabeza
def capucha(c, col, abre=1.18, baja=-.98, holgura=.024, pluma=.017, sub=1, paso=.30):
    """la capucha del plumífero: cámaras que rodean la cara, y se cierra en la barbilla"""
    m = K.material('capucha', col, .42, atributo='tono', brillo=.42, relieve=((700, .0003), (55, .0014)), tinte=.08, pelusa=.2)
    r = np.random.default_rng(3).uniform(.8, 1.15, 12)

    def bulto(az, el):
        f = (el + .98) / paso
        return pluma * np.sin(np.pi * (f % 1.0)) ** .6 * r[int(f) % 12] * (1 - .25 * max(0, np.cos(az))) + .0022 * np.sin(az * 23 + 5 * np.sin(f * 3.1)) * abs(np.cos(np.pi * f))
    o = casquete(c, m, 2, baja=baja, frente=abre + .28, holgura=holgura, nuca=.12, seed=5, sub=sub, grueso=.004, bulto=bulto, cerca=.72)
    n = len(o.data.vertices)
    k, w = 44, 96
    e = np.array([baja - .12 * max(0, -np.cos(2 * np.pi * j / w)) + (abre + .28) * max(0, np.cos(2 * np.pi * j / w)) ** .72 for j in range(w)])
    el = np.concatenate([e + (np.pi / 2 - e) * i / (k - 1) for i in range(k)])
    f = ((el + .98) / paso) % 1.0
    K.colorea(o, np.array(col)[None] * (.42 + .58 * ss(0, .16, np.minimum(f, 1 - f)))[:, None])
    return o


def casco(c, col=(.62, .60, .56), luz=(1.0, .86, .62), fuerza=60.0, sube=0.0, enciende=True, idx=4, liso=False):
    """cáscara con nervios y ventanas, cinta, frontal encendido y su pila detrás. → sitio y dirección de la luz, en el mundo"""
    ce, ra = np.array((0, .034 + sube, -.083)), np.array((.131, .125, .156))
    n, k = 96, 30
    V, C = [], []
    for i in range(k):
        for j in range(n):
            az = 2 * np.pi * j / n
            fr = np.cos(az)
            e0 = .02 + .26 * max(0, fr) ** 1.3 - .34 * max(0, -fr) ** 1.2 - .12 * (1 - abs(fr)) ** 2
            el = e0 + (np.pi / 2 - e0) * (i / (k - 1)) ** .92
            u = np.array((np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)))
            ne = .020 * np.cos(az * 5) * np.cos(el) ** 2 * ss(.1, .5, el - e0)                     # nervios de la cáscara
            q = ce + u * ra * (1 + ne + .05 * ss(.10, 0, el - e0))
            V.append(q)
            ve = (abs(((az / (2 * np.pi) * 10 + .5) % 1) - .5) < .16) and .42 < el < .98
            C.append(np.array(col) * (.10 if ve and not liso else 1.0))
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)]
    o = nueva('casco', cabeza_a(c, V), F)
    K.colorea(o, np.array(C))
    o.modifiers.new('g', 'SOLIDIFY').thickness = .004
    K.pon(o, K.material('casco', col, .30, atributo='tono', brillo=.5, relieve=((240, .0004),)), idx, 1)
    lazo(en_cabeza(c, np.array(V[:n])), .0042, K.material('ribete', NEGRO, .6), idx, 'ribete', 8, True)
    # cinta del frontal
    az = np.linspace(0, 2 * np.pi, 73)[:-1]
    el = .30 + .10 * np.cos(az)
    u = np.stack([np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)], 1)
    P = ce + u * ra * 1.028
    cinta(en_cabeza(c, np.vstack([P, P[:2]])), (np.vstack([u, u[:2]])) @ c.Rg['head'].T, .024, .003, K.material('goma', (.05, .05, .06), .8), idx, 'goma')
    # el frontal
    u = np.array((0, np.sin(.40), np.cos(.40)))
    q = ce + u * ra * 1.05
    R = rot(X, 6)
    V1, F1 = K.caja(q + (0, 0, .012), (.064, .044, .034), R)
    o = nueva('frontal', cabeza_a(c, V1), F1, False)
    o.modifiers.new('b', 'BEVEL').width = .008
    K.pon(o, K.material('frontal', (.05, .05, .06), .45, brillo=.4), idx)
    a = np.arange(24) / 24 * 2 * np.pi
    ro = np.concatenate([[0], np.full(24, .015)])
    L = q + (0, -.002, .0305) + np.stack([np.r_[0, np.cos(a)] * ro, np.r_[0, np.sin(a)] * ro, np.zeros(25)], 1) @ R.T
    o = nueva('lente', cabeza_a(c, L), [[0, 1 + j, 1 + (j + 1) % 24] for j in range(24)])
    m = bpy.data.materials.new('lente')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.7, .7, .7, 1)
    if enciende:
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (*luz, 1), fuerza
    K.pon(o, m, idx)
    V1, F1 = K.caja(ce + np.array((0, .02, -1.0)) * (0, 1, ra[2] * 1.06), (.066, .040, .030))
    o = nueva('pila', cabeza_a(c, V1), F1, False)
    o.modifiers.new('b', 'BEVEL').width = .007
    K.pon(o, K.material('pila', (.05, .05, .06), .5), idx)
    s = en_cabeza(c, q + (0, -.002, .040))
    # correas a la barbilla
    for sg in (1, -1):
        P = np.array([(sg * .118, .020, -.095), (sg * .112, -.050, -.070), (sg * .080, -.105, -.035), (sg * .030, -.135, -.018), (0, -.139, -.014)])
        P = suaviza(P, 8)
        N = P - np.array((0, -.02, -.085))
        cinta(en_cabeza(c, P), N @ c.Rg['head'].T, .015, .002, K.material('correa', NEGRO, .8), idx, 'correa')
    return s, c.Rg['head'] @ Z


def mascara_o2(c, col=(.10, .115, .13), tubo_a=None, idx=4, escarcha=.5):
    """silicona sobre la nariz y la boca, con sus válvulas, su tubo corrugado y sus gomas"""
    n, k = 64, 18
    a = np.arange(n) / n * 2 * np.pi
    # el contorno que apoya en la cara: del puente de la nariz a la barbilla
    y0 = -.062 + .047 * np.sin(a) - .002 * np.sin(a) * (np.sin(a) < 0)                      # por debajo de los ojos: la mirada queda libre
    x0 = .0480 * np.cos(a) * (1 - .42 * np.clip(np.sin(a), 0, 1) ** 2)
    z0 = .050 - 5.2 * x0 ** 2 * 2.2 - .20 * np.clip(-(y0 + .070), 0, 1) - .10 * np.clip(y0 + .02, 0, 1)
    V = []
    for i in range(k):
        q = i / (k - 1)
        f = np.cos(q * np.pi / 2) ** .62
        g = np.sin(q * np.pi / 2)
        V.append(np.stack([x0 * f, -.066 + (y0 + .066) * f, z0 * (1 - g) + (.050 + .050 * g ** .8) * g], 1))
    V = np.concatenate(V)
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)]
    o = nueva('mascara', cabeza_a(c, V), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .004
    m = K.material('silicona', col, .38, brillo=.45, relieve=((90, .0010),), tinte=.2)
    K.pon(o, m, idx, 1)
    lazo(en_cabeza(c, V[:n] + (0, 0, .003)), .0052, m, idx, 'labio', 8, True)
    ma = K.material('valvula', (.045, .048, .055), .35, brillo=.5)
    par = []
    for p, d, r, h in (((0, -.068, .096), (0, -.16, 1), .020, .018), ((.030, -.058, .076), (.75, .0, .65), .013, .011), ((-.030, -.058, .076), (-.75, .0, .65), .013, .011)):
        d = va(d)
        par.append(K.tubo([np.array(p) - d * .008, np.array(p) + d * h, np.array(p) + d * (h + .001)], [r, r, r * .6], 24))
    V1, F1 = K.une(par)
    K.pon(nueva('valvula', cabeza_a(c, V1), F1), ma, idx)
    if escarcha:                                                                   # el aliento se hiela en los bordes
        r = np.random.default_rng(8)
        j = r.integers(0, n, int(260 * escarcha))
        P = V[j] + r.normal(0, .0035, (len(j), 3)) + (0, -.002, .004)
        par = [K.caja(p, r.uniform(.0016, .0046, 3), rot(r.normal(size=3), r.uniform(0, 180))) for p in P]
        V1, F1 = K.une(par)
        K.pon(nueva('hielo', cabeza_a(c, V1), F1), K.material('hielo', (.80, .84, .90), .5, sss=.2), idx)
    for y1, y2 in ((-.040, .004), (-.078, -.058)):
        for sg in (1, -1):
            P = suaviza(np.array([(sg * .044, y1, .042), (sg * .078, (y1 + y2) / 2 + .004, .005), (sg * .112, y2, -.060), (sg * .100, y2 + .006, -.135)]), 8)
            N = P - np.array((0, -.02, -.085))
            cinta(en_cabeza(c, P), N @ c.Rg['head'].T, .013, .0022, K.material('goma', NEGRO, .75), idx, 'goma')
    if tubo_a is not None:
        A = en_cabeza(c, (0, -.088, .095))
        d0 = c.Rg['head'] @ np.array((0, -1.0, .35))
        q = [np.asarray(x, float) for x in tubo_a]
        P = suaviza(np.array([A, A + d0 * .045, *q]), 26)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        s = np.linspace(0, L[-1], 170)
        P = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1)
        lazo(P, .0095 + .0016 * np.sin(np.arange(170) * 2.1), K.material('corrugado', (.055, .060, .068), .5, brillo=.4), idx, 'corrugado', 12)


# ---------------------------------------------------------------- el cuerpo
class Bulto:
    """la superficie de la ropa ya puesta: para que lo que va encima descanse sobre ella y no flote"""

    def __init__(self, P, F):
        self.P, self.N = np.asarray(P), normales(np.asarray(P), F)
        self.a = cKDTree(self.P)

    def fuera(self, Q, m=.004, k=8, lejos=.16):
        """lleva cada punto a m metros por encima de la tela, si está dentro o muy cerca"""
        Q = np.asarray(Q, float)
        for _ in range(3):
            d, i = self.a.query(Q, k=k)
            w = 1 / (d + .004)
            w /= w.sum(1, keepdims=True)
            n = (self.N[i] * w[..., None]).sum(1)
            n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
            s = (((Q[:, None] - self.P[i]) * self.N[i]).sum(-1) * w).sum(1)
            Q = Q + n * (np.clip(m - s, -.0, .12) * (d[:, 0] < lejos))[:, None]
        return Q, n

    def pega(self, Q, m=.004, k=10):
        """proyecta sobre la tela y deja m metros"""
        Q = np.asarray(Q, float)
        for _ in range(4):
            d, i = self.a.query(Q, k=k)
            w = 1 / (d + .006)
            w /= w.sum(1, keepdims=True)
            n = (self.N[i] * w[..., None]).sum(1)
            n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
            s = (((Q[:, None] - self.P[i]) * self.N[i]).sum(-1) * w).sum(1)
            Q = Q + n * (m - s)[:, None]
        return Q, n


def cincha(P, a0, a1, h, ancho, m, aire=.006, nom='arnes', n=64, tope=1.30, idx=6):
    """una cinta ceñida alrededor de un miembro: radio por sectores, sin picos aunque la tela haga bolsas"""
    e = va(np.asarray(a1) - a0)
    u = va(np.cross(e, (0, 0, 1.0) if abs(e[2]) < .8 else (1.0, 0, 0)))
    v = np.cross(e, u)
    D = np.asarray(P) - a0
    x = D @ e
    r_, an = np.hypot(D @ u, D @ v), np.arctan2(D @ v, D @ u)
    V = []
    f = (np.arange(n) + .5) / n * 2 * np.pi - np.pi
    for dh, dr in ((-.5, -.004), (-.5, aire), (.5, aire), (.5, -.004)):
        q = np.abs(x - h - dh * ancho) < .022
        i = np.clip(((an[q] + np.pi) / (2 * np.pi) * n).astype(int), 0, n - 1)
        r = np.array([np.quantile(r_[q][i == k], .9) if (i == k).sum() > 1 else np.nan for k in range(n)])
        ok = ~np.isnan(r)
        r = np.interp(np.arange(n), np.nonzero(ok)[0], r[ok], period=n)
        r = np.minimum(r, tope * np.median(r))
        w = np.stack([np.roll(r, k) for k in range(-3, 4)])
        r = np.sort(w, 0)[1:6].mean(0)
        r = np.stack([np.roll(r, k) for k in range(-2, 3)]).mean(0)
        V.append(a0 + e * (h + dh * ancho) + np.outer((r + dr) * np.cos(f), u) + np.outer((r + dr) * np.sin(f), v))
    V = np.concatenate(V)
    F = [[i * n + j, i * n + (j + 1) % n, ((i + 1) % 4) * n + (j + 1) % n, ((i + 1) % 4) * n + j] for i in range(4) for j in range(n)]
    return K.pon(nueva(nom, bl(V), F), m, idx, 1)


def arnes(c, P, F, R, manga, col=(.05, .055, .075), hebilla=(.45, .45, .48), y0=.165):
    """cinturón, perneras, anillo de encordarse y portamateriales. → el punto de donde cuelga todo"""
    m = K.material('arnes', col, .8, brillo=.25, relieve=((260, .0012), (90, .001)), tinte=.2)
    ce, ej = .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R')), c.punto('spine03')
    u = (ej - ce) / np.linalg.norm(ej - ce)
    k = ~manga
    h0 = np.median(((P - ce) @ u)[k & (np.abs(R[:, 1] - y0) < .010)])
    cincha(P[k & (R[:, 1] > .02)], ce, ej, h0, .050, m)
    for l, sg in (('L', 1), ('R', -1)):
        a0, a1 = c.punto(f'upperleg01.{l}'), c.punto(f'lowerleg01.{l}')
        cincha(P[k & (R[:, 0] * sg > .012) & (R[:, 1] < .02)], a0, a1, .185, .042, m, .004, tope=1.18)
    d = c.Rg['spine05'] @ Z
    d = d - u * (d @ u)
    q = P[k & (np.abs(R[:, 0]) < .03) & (np.abs(R[:, 1] - y0) < .03) & (R[:, 2] > 0)]
    o = q.mean(0) + va(d) * .018 if len(q) else ce + u * h0 + va(d) * .16
    a = np.linspace(0, 2 * np.pi, 26)[:-1]
    s = np.cross(u, va(d))
    lazo(o + va(d) * .012 + np.outer(.040 * np.cos(a), u) + np.outer(.012 * np.sin(a), va(d)) - u * .02, .0060, m, 6, 'anillo', 8, True)
    return o + va(d) * .03 - u * .045


def mochila(c, B, col=(.42, .05, .03), alto=.50, ancho=.30, fondo=.19, botella=(.80, .32, .04), seed=5, tapa=(.05, .05, .06)):
    """mochila de altura con la botella de oxígeno asomando; las correas descansan sobre la tela. B: Bulto"""
    R = c.Rg['spine02'] @ rot(X, -4)
    o = c.punto('spine02') + R @ np.array((0, -.02, 0))
    q = (B.P - o) @ R                                                              # la espalda ya vestida manda dónde se apoya
    q = q[(np.abs(q[:, 0]) < .12) & (np.abs(q[:, 1]) < alto * .36) & (q[:, 2] < 0)]
    o = o + R @ np.array((0, 0, np.quantile(q[:, 2], .12) - fondo * .275))
    n, k = 64, 34
    r = np.random.default_rng(seed)
    f = r.random(12) * 6.28
    V, C = [], []
    for i in range(k):
        t = i / (k - 1)
        y = alto * (t - .48)
        g = (1 - abs(2 * t - 1) ** 5.0) ** .45 if 0 < i < k - 1 else .02
        for j in range(n):
            a = 2 * np.pi * j / n
            ca, sa = np.cos(a), np.sin(a)
            x = np.sign(ca) * abs(ca) ** .62 * ancho / 2 * g * (1 + .10 * (1 - t))
            z = np.sign(sa) * abs(sa) ** .68 * fondo / 2 * g * (1.05 - .12 * t)
            ar = .0060 * np.sin(y * 62 + 2.4 * np.sin(2 * a + f[0]) + f[1]) + .0045 * np.sin(5 * a + y * 25 + f[2]) + .0030 * np.sin(11 * a - y * 48 + f[3])
            ap = .014 * (np.exp(-((t - .34) / .025) ** 2) + np.exp(-((t - .70) / .025) ** 2))              # donde ciñen las correas
            q = np.array((x, y, z))
            q = q * (1 + (ar - ap) / (np.hypot(x, z) + .05) * np.array((1.0, 0, 1.0)))
            V.append(q)
            C.append(np.array(tapa if t > .84 else col) * (.92 + .16 * np.sin(3 * a + 9 * t)))
    V = np.array(V)
    V[:, 2] = np.where(V[:, 2] > 0, V[:, 2] * .55, V[:, 2])                         # la espalda, plana
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)] + [list(range(n))[::-1], list(range((k - 1) * n, k * n))]
    ob = nueva('mochila', bl(V @ R.T + o), F)
    K.colorea(ob, np.clip(C, 0, 1))
    K.pon(ob, K.material('mochila', col, .62, atributo='tono', brillo=.3, relieve=((520, .0006), (42, .003)), tinte=.12), 4, 1)
    m = K.material('correa', NEGRO, .8, brillo=.2, relieve=((300, .001),))
    for t in (.34, .70):
        i = int(t * (k - 1))
        P = V[i * n:(i + 1) * n]
        N = P * (1, 0, 1)
        cinta(np.vstack([P, P[:2]]) @ R.T + o, np.vstack([N, N[:2]]) @ R.T, .020, .003, m, 4, 'correa')
    if botella is not None:
        t = np.linspace(0, 1, 26)
        ra_ = .054 * np.where(t < .86, 1, np.sqrt(np.clip(1 - ((t - .86) / .14) ** 2 * .86, 0, 1)))
        P = np.array([(-.055, .02 + .34 * q, -.018) for q in t]) @ R.T + o
        lazo(P, ra_, K.material('botella', botella, .38, metal=.25, brillo=.5, tinte=.08), 4, 'botella', 28)
        A = (np.array((-.055, .365, -.018))) @ R.T + o
        u = R @ Y
        lazo([A, A + u * .022, A + u * .023, A + u * .048], [.015, .015, .022, .022], K.material('regulador', (.50, .48, .42), .35, metal=.8), 5, 'regulador', 18)
    # correas de los hombros: de lo alto de la mochila, sobre el hombro y bajo la axila
    for l, sg in (('L', 1), ('R', -1)):
        ho = c.punto(f'upperarm01.{l}')
        q = [o + R @ np.array((sg * .075, alto * .34, fondo * .28)), ho * .52 + c.punto('neck01') * .48 + (0, .05, 0), c.punto('spine01') + R @ np.array((sg * .100, -.02, .16)), c.punto('spine02') + R @ np.array((sg * .125, -.09, .15)), c.punto('spine03') + R @ np.array((sg * .170, -.03, .03)), o + R @ np.array((sg * .13, -alto * .30, fondo * .25))]
        P = suaviza(np.array(q), 12)
        P, N = B.pega(P, .006)
        P = alisa_curva(P, 4)
        cinta(P, N, .052, .012, K.material('hombrera', NEGRO, .75, relieve=((160, .002),)), 6, 'hombrera')
    return o, R


def alisa_curva(P, n):
    P = P.copy()
    for _ in range(n):
        P[1:-1] = .5 * P[1:-1] + .25 * (P[:-2] + P[2:])
    return P


def bota(c, l, col=(.62, .33, .035), suela=(.030, .030, .034), idx=3, crampon=True, alto=-.60):
    """bota doble de ocho mil, con la polaina cosida. Se modela en reposo y se reparte entre el pie y la pierna"""
    sg = 1 if l == 'L' else -1
    pi = c.V[:13380]
    pi = pi[(pi[:, 1] < -.30) & (pi[:, 0] * sg > 0)]
    y0 = pi[:, 1].min()
    n, a = 56, np.arange(56) / 56 * 2 * np.pi
    pie = pi[pi[:, 1] < y0 + .05]
    x0, x1, z0, z1 = pie[:, 0].min(), pie[:, 0].max(), pie[:, 2].min(), pie[:, 2].max()
    cx, cz = .5 * (x0 + x1), .5 * (z0 + z1)
    aire = .020
    V, C = [], []
    H = np.r_[np.linspace(y0 - .040, y0 + .012, 6), np.linspace(y0 + .020, y0 + .125, 14), np.linspace(y0 + .14, alto, 18)]
    r = np.random.default_rng(9 + sg)
    f = r.random(6) * 6.28
    t_ = c.cab[f'foot.{l}']
    for y in H:
        h = y - y0
        if h < .125:                                                               # el pie: una suela larga que se cierra hacia el empeine
            k = ss(.018, .125, h)
            zt = z1 + aire + .010 - (z1 - t_[2] - .055) * k ** .85
            zb = z0 - aire - .004 + .004 * np.sin(h * 40)
            rx = (.5 * (x1 - x0) + aire * .8) * (1 - .10 * k)
        else:
            q = pi[(np.abs(pi[:, 1] - max(y, y0 + .14)) < .030) & (pi[:, 2] < .10)]
            zt, zb = q[:, 2].max() + aire + .026, q[:, 2].min() - aire - .012
            rx = .5 * (q[:, 0].max() - q[:, 0].min()) + aire * .7
        m_ = .5 * (zt + zb)
        xc = cx + (t_[0] - cx) * ss(.05, .16, h) if h < .16 else .5 * (pi[np.abs(pi[:, 1] - y) < .03][:, 0].max() + pi[np.abs(pi[:, 1] - y) < .03][:, 0].min())
        ar = (.0055 * np.sin(y * 130 + 1.6 * np.sin(2 * a + f[0]) + f[1]) + .003 * np.sin(5 * a + y * 60 + f[2])) * ss(.05, .12, h)
        s_, c_ = np.sin(a), np.cos(a)
        p = 1.35 if h < .06 else 1.12
        zz = m_ + np.sign(s_) * np.abs(s_) ** (2 / p / 2) * (np.where(s_ > 0, zt - m_, m_ - zb) + ar)
        an = 1 - .22 * np.clip((zz - cz) / (z1 - cz), 0, 1) ** 3 * (h < .10) - .16 * np.clip((cz - zz) / (cz - z0), 0, 1) ** 2 * (h < .10)
        xx = xc + np.sign(c_) * np.abs(c_) ** .86 * (rx + ar) * an
        V.append(np.stack([xx, np.full(n, y), zz], 1))
        C.append(np.tile(np.array(suela if h < .014 else ((.05, .05, .055) if h < .040 else col)), (n, 1)))
    V, C = np.concatenate(V), np.concatenate(C)
    k = len(H)
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)] + [list(range(n))[::-1]]
    t = ss(y0 + .075, y0 + .170, V[:, 1])[:, None]
    g = lambda V, b: V @ c.Rg[b].T + c.Tg[b] + c.raiz
    o = nueva('bota', bl(g(V, f'foot.{l}') * (1 - t) + g(V, f'lowerleg02.{l}') * t), F)
    K.colorea(o, C)
    K.pon(o, K.material('bota', col, .55, atributo='tono', brillo=.35, relieve=((420, .0006), (60, .0022)), tinte=.12), idx, 1)
    # cremallera
    if crampon:
        ys = y0 - .040
        m = K.material('acero', (.50, .50, .53), .30, metal=.9, brillo=.6)
        par = []
        L = z1 - z0
        co = [(.034, .98), (.047, .74), (.040, .50), (.033, .24), (.036, .02)]
        for s_ in (1, -1):
            par.append(K.tubo([np.array((cx + s_ * w, ys - .004, z0 + L * q)) for w, q in co], .0040, 6))
            for w, q in co:
                p = np.array((cx + s_ * w, ys, z0 + L * q))
                par.append(K.tubo([p, p + (s_ * .004, -.034, .004)], [.0075, .0012], 5))
            p = np.array((cx + s_ * .022, ys + .004, z0 + L * 1.02))                     # puntas delanteras
            par.append(K.tubo([p - (0, 0, .02), p + (0, -.004, .022), p + (0, -.020, .050)], [.0065, .0055, .0012], 6))
        for w, q in co[:4]:
            par.append(K.tubo([np.array((cx - w, ys - .003, z0 + L * q)), np.array((cx + w, ys - .003, z0 + L * q))], .0035, 5))
        V1, F1 = K.une(par)
        K.pon(nueva('crampon', bl(g(V1, f'foot.{l}')), F1), m, 5)
        for z_, h_ in ((z0 + L * .80, .052), (z0 + L * .10, .070)):                      # correas
            q = V[(np.abs(V[:, 2] - z_) < .012) & (V[:, 1] < y0 + h_)]
            b = np.linspace(-.15, np.pi + .15, 22)
            w = .5 * (x1 - x0) + aire * .9
            P = np.stack([cx + w * np.cos(b), ys + .006 + (h_ + .046) * np.clip(np.sin(b), 0, 1) ** .7, np.full(22, z_)], 1)
            N = np.stack([np.cos(b), np.sin(b), np.zeros(22)], 1)
            R_ = c.Rg[f'foot.{l}']
            cinta(g(P, f'foot.{l}'), N @ R_.T, .018, .003, K.material('correa', (.10, .02, .02), .7), 3, 'correa')
    return o


# ---------------------------------------------------------------- cuerdas y hierros
def soga(P, r=.0055, col=(.62, .20, .05), nom='soga', idx=6, vuelta=70, alma=(.85, .80, .70), m=160):
    """cuerda trenzada: funda de color con hilos claros"""
    P = suaviza(np.asarray(P, float), 14)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.linspace(0, L[-1], m)                                                   # siempre los mismos puntos: la malla no cambia de un instante a otro
    P = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1)
    n = 10
    V, F = K.tubo(P, r * (1 + .05 * np.sin(s * 400)), n)
    o = nueva(nom, bl(V), F)
    a = np.tile(np.arange(n) / n * 2 * np.pi, len(P)) + np.repeat(s, n) * vuelta
    q = (np.cos(a) > .55) | (np.cos(a * 1 + np.repeat(s, n) * -2 * vuelta) > .80)
    K.colorea(o, np.where(q[:, None], np.array(alma), np.array(col)))
    return K.pon(o, K.material(nom, col, .7, atributo='tono', brillo=.25, relieve=((800, .0008),)), idx, 1)


def mosqueton(o, eje_, lado, tam=.052, col=(.55, .56, .60), nom='mosqueton'):
    """una pera de aluminio con su cierre. eje_: hacia dónde cae; lado: el plano"""
    e, s = va(eje_), np.asarray(lado, float)
    s = va(s - e * (s @ e))
    a = np.linspace(0, 2 * np.pi, 34)[:-1]
    y = np.cos(a)
    x = np.sin(a) * (.62 + .16 * y)
    P = np.asarray(o, float) + np.outer(y * tam, e) + np.outer(x * tam, s)
    lazo(P, .0052, K.material(nom, col, .28, metal=.9, brillo=.6), 5, nom, 9, True)
    q = [np.asarray(o, float) + e * tam * .45 + s * tam * .70, np.asarray(o, float) - e * tam * .35 + s * tam * .56]
    lazo(q, .0075, K.material('cierre', (.32, .33, .36), .35, metal=.8), 5, 'cierre', 10)


def puno_jumar(o, sube, fuera, col=(.72, .36, .03)):
    """bloqueador: marco de aluminio, empuñadura y leva. sube: a lo largo de la cuerda; fuera: hacia donde sale el asa"""
    u, f = va(sube), np.asarray(fuera, float)
    f = va(f - u * (f @ u))
    o = np.asarray(o, float)
    P = suaviza(np.array([o + u * .100, o + u * .085 + f * .030, o + u * .045 + f * .042, o - u * .040 + f * .042, o - u * .085 + f * .030, o - u * .090 + f * .004]), 8)
    lazo(P, .0085, K.material('jumar', col, .35, metal=.6, brillo=.5), 5, 'jumar', 12)
    lazo([o + u * .100 + f * .004, o + u * .055 + f * .004], .0125, K.material('leva', (.38, .39, .42), .3, metal=.9), 5, 'leva', 12)
    lazo(np.array([o + u * .034 + f * .042, o - u * .050 + f * .042]), .0135, K.material('mango', NEGRO, .7), 5, 'mango', 14)


