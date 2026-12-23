"""flores.py — el prado en flor y el castillo de cristal: lo que la montaña se quita primero. Dibujo de base que luego recorre el pincel.

Las flores no son una especie concreta: son las de un cuento. Cada pétalo es una lámina curva en el espacio, con su sol y su sombra.
Cada flor lleva su número en el mapa I, para que en el video se abran de una en una.
"""
import cv2
import numpy as np

from base import F32, ruido1d, smooth

SOL = np.array((-0.74, 0.50, -0.45)) / np.linalg.norm((-0.74, 0.50, -0.45))       # derecha, arriba, hacia el ojo: el sol viene de la izquierda y algo de detrás


def _poli(A, P, c, k=8):
    cv2.fillPoly(A, [np.round(np.asarray(P) * k).astype(np.int32)], tuple(float(x) for x in c), cv2.LINE_AA, 3)


def _linea(A, P, c, w):
    cv2.polylines(A, [np.round(np.asarray(P) * 8).astype(np.int32)], False, tuple(float(x) for x in c), max(1, int(round(w))), cv2.LINE_AA, 3)


#            pétalos, ancho, copa (grados), cáliz, color al sol, color a la sombra, centro, tamaño del centro
TIPOS = dict(lana=(8, .30, 26, (238, 228, 208), (134, 130, 172), (222, 158, 76), .20), granada=(5, .46, 44, (182, 62, 50), (80, 28, 46), (60, 32, 34), .16),
             lila=(16, .13, 16, (158, 150, 200), (78, 78, 140), (206, 152, 78), .26), ambar=(6, .38, 50, (230, 164, 92), (142, 76, 54), (128, 66, 40), .15))


def flor(A, I, k, x, y, r, tipo, g, ent=1.0, abierta=1.0):
    n, an, copa, c, so, ojo, ro = TIPOS[tipo]
    c, so = np.array(c, F32) + g.normal(0, 7, 3), np.array(so, F32) + g.normal(0, 5, 3)
    N = np.array((g.normal(-0.18, 0.34), g.uniform(0.35, 1.0), g.uniform(0.25, 0.85)))                 # hacia dónde mira la flor
    N /= np.linalg.norm(N)
    e1 = np.cross(N, (0.1, 0.0, 1.0)); e1 /= np.linalg.norm(e1)
    e2 = np.cross(N, e1)
    al = lambda q: np.stack([x + q[:, 0], y - q[:, 1]], 1)
    f0, cu = g.uniform(0, 6.28), np.radians(copa * g.uniform(0.7, 1.25) + 38 * (1 - abierta))
    L = []
    for i in range(n):
        a = f0 + i * 2 * np.pi / n + g.normal(0, 0.10)
        d, l = np.cos(a) * e1 + np.sin(a) * e2, -np.sin(a) * e1 + np.cos(a) * e2
        cc = cu * g.uniform(0.7, 1.3)
        lar, m = r * g.uniform(0.86, 1.10), g.uniform(-0.10, 0.10)
        t = np.linspace(0, 1, 13)
        ab = cc * (1 - 1.15 * t)                                                                       # la copa se abre hacia la punta
        ds = np.cumsum(np.r_[0, np.cos(ab[1:])]) * lar / 12
        hs = np.cumsum(np.r_[0, np.sin(ab[1:])]) * lar / 12
        w = an * lar * np.clip(t, 0, 1) ** 0.62 * np.sqrt(np.clip(1 - t ** 5, 0, 1)) * (1 + 0.06 * np.sin(9 * t + a))
        eje = ds[:, None] * d + hs[:, None] * N + (m * lar * t ** 2)[:, None] * l
        L.append((float(eje[:, 2].mean()), eje, w, l, d, cc))
    L.sort(key=lambda q: q[0])
    for z, eje, w, l, d, cc in L:
        no = N * np.cos(cc * 0.3) - d * np.sin(cc * 0.3)
        cara = no @ SOL
        luz = np.clip(0.50 + 0.62 * cara + (0.26 if no[2] * cara < 0 else 0.0) + g.normal(0, 0.05), 0.04, 1.0)      # a contraluz el pétalo se enciende
        B, D = eje + w[:, None] * l, eje - w[:, None] * l
        base = so + (c - so) * luz
        _poli(A, np.r_[al(B), al(D)[::-1]], base * 0.90 * ent)
        s = 1 if (l @ SOL) > 0 else -1
        M = eje + (0.10 * s * w)[:, None] * l
        _poli(A, np.r_[al(eje + (s * w)[:, None] * l), al(M)[::-1]], np.clip(so + (c - so) * min(1.05, luz + 0.20), 0, 255) * ent)
        _poli(A, np.r_[al(eje + (0.55 * w)[:, None] * l)[:5], al(eje - (0.55 * w)[:, None] * l)[:5][::-1]], base * 0.66 * ent)      # la garganta, en sombra
        if r > 26:
            for q in (-0.45, 0.0, 0.42):
                _linea(A, al(eje + (q * w)[:, None] * l)[2:11], base * 0.80 * ent, r * 0.018)
        if I is not None:
            _poli(I, np.r_[al(B), al(D)[::-1]], (k,))
    o, ce = np.array(ojo, F32), N * r * 0.10
    t = np.linspace(0, 6.28, 20)[:-1]
    for s, m, h in ((1.0, .55, 0), (.78, .85, .05), (.45, 1.15, .10)):
        q = ce + (np.cos(t)[:, None] * e1 + np.sin(t)[:, None] * e2) * r * ro * s + N * r * h - (SOL * (1, 1, 0)) * r * ro * (1 - s) * -0.35
        _poli(A, al(q), np.clip(o * m * ent, 0, 255))
    if r > 26:
        for _ in range(16):                                                                            # estambres
            a = g.uniform(0, 6.28); b = (np.cos(a) * e1 + np.sin(a) * e2) * r * ro * g.uniform(0.7, 1.5) + N * r * g.uniform(.12, .26)
            cv2.circle(A, tuple(np.round(al(b[None])[0] * 8).astype(int).tolist()), int(r * 0.030 * 8), tuple(float(q) for q in np.clip(o * g.uniform(.8, 1.4) * ent, 0, 255)), -1, cv2.LINE_AA, 3)
    return N


def curva(p, q, m, n=20):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * np.asarray(p, float) + 2 * t * (1 - t) * np.asarray(m, float) + t ** 2 * np.asarray(q, float)


def hoja(A, I, k, L, w, c, cl):
    """una lámina estrecha a lo largo de una curva, con un canto al sol"""
    d = np.gradient(L, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    n = np.c_[-d[:, 1], d[:, 0]] * (w * np.sin(np.pi * np.linspace(0.04, 1, len(L)) ** 0.62) ** 0.9)[:, None]
    _poli(A, np.r_[L + n, (L - n)[::-1]], c)
    s = -1 if n[len(L) // 2, 0] > 0 else 1
    _poli(A, np.r_[L + s * n, (L + 0.15 * s * n)[::-1]], cl)
    if I is not None:
        _poli(I, np.r_[L + n, (L - n)[::-1]], (k,))


def prado(W, H, g, suelo):
    """→ (color, alfa, número). suelo(u): a qué altura del cuadro empieza la hierba. Los números de flor van de atrás adelante; la hierba es el −1"""
    S = 2
    A, I = np.zeros((H * S, W * S, 3), F32), np.zeros((H * S, W * S), F32)
    U = np.sqrt(W * H) / 1946 * S
    k, flores = 0, []
    #      cerca  flores  tamaño   hondura     hierba  largo     ancho
    CAPAS = [(.10, 260, (4, 8), (.00, .05), 2600, (26, 54), 1.5), (.35, 120, (9, 17), (.045, .11), 1100, (50, 95), 2.6), (.65, 46, (20, 36), (.10, .19), 620, (95, 170), 4.4), (1.0, 15, (56, 88), (.19, .30), 230, (180, 320), 8.5)]
    tipos = list(TIPOS)
    for ce, n, (r0, r1), (v0, v1), nh, (h0, h1), wh in CAPAS:
        # la hierba de esta capa: a contraluz, oscura abajo y encendida en las puntas
        lo, hi = np.array((26, 42, 42), F32) * (1 - 0.45 * ce), np.array((112, 124, 70), F32) * (1.02 - 0.34 * ce)
        for u in np.sort(g.random(nh)):
            v = suelo(u) + g.uniform(v0 - 0.02, v1 + 0.03)
            la = g.uniform(h0, h1) * U
            x, y = u * W * S, v * H * S
            b = g.normal(0.10, 0.34)
            L = curva((x, y + 0.6 * la), (x + b * la, y - 0.4 * la * g.uniform(.7, 1.2)), (x - 0.10 * b * la, y - 0.05 * la), 14)
            c = lo + (hi - lo) * g.uniform(.10, .75)
            if g.random() < .12:
                c = c * .6 + np.array((150, 122, 78), F32) * .4
            hoja(A, I, -1, L, wh * U * 0.5 * g.uniform(.6, 1.3), c * .80, np.clip(c * 1.45 + (16, 12, 0), 0, 255))
        # las flores, a rodales: cada especie prefiere un sitio
        fase = g.uniform(0, 50, 4)
        us = []
        while len(us) < n:
            u = g.uniform(-.01, 1.01)
            if g.random() < 0.20 + 0.80 * smooth(.46, .66, ruido1d(u, 7, int(fase[0]) + 3)) and not (ce == 1.0 and .33 < u < .62):
                us.append(u)
        fl = sorted([(suelo(u) + g.uniform(v0, v1), u) for u in us])
        for v, u in fl:
            k += 1
            x, y, r = u * W * S, v * H * S, g.uniform(r0, r1) * U
            p = np.array([ruido1d(u, 5, int(f) + 11 * i) for i, f in enumerate(fase)]) ** 6 + 0.004
            ti = tipos[g.choice(4, p=p / p.sum())]
            ent = 0.90 + 0.10 * ce
            pie = (x + g.normal(0, 1.1 * r), y + r * g.uniform(3.2, 5.5))
            L = curva(pie, (x, y), (x + g.normal(0, .5) * r, 0.5 * (pie[1] + y)))
            ct = np.array((78, 92, 62), F32) * (0.95 - 0.25 * ce)
            _linea(A, L, ct * .75, max(1, r * .085)); _linea(A, L - (r * .02, 0), ct * 1.5, max(1, r * .03))
            _linea(I, L, (k,), max(1, r * .10))
            if ce > .3:
                for h in range(int(g.integers(1, 4))):
                    i = int(g.integers(3, 13)); s = g.choice((-1, 1)); la = r * g.uniform(1.3, 2.4)
                    hoja(A, I, k, curva(L[i], L[i] + (s * la, -la * g.uniform(.2, .8)), L[i] + (s * la * .45, -la * .75), 12), r * g.uniform(.10, .17), ct * .82, np.clip(ct * 1.5, 0, 255))
            flor(A, I, k, x, y, r, ti, g, ent, 1.0 if g.random() < .86 else g.uniform(0, .5))
            flores.append((k, u, v, r / S, ti))
    a = (I != 0).astype(F32)
    re = lambda q, m=cv2.INTER_AREA: cv2.resize(q, (W, H), interpolation=m)
    a_ = re(a)
    A = re(A * a[..., None]) / np.maximum(a_, 1e-3)[..., None]
    return A, a_, np.round(re(I, cv2.INTER_NEAREST)).astype(np.int32), flores


def castillo(W, H, filo, x0, alto, g):
    """cristales que crecen de la arista de la cumbre y, juntos, parecen un castillo. filo(x): la altura del horizonte de nieve.
    → color, alfa, altura 0..1 de cada punto"""
    S = 3
    A, a, Z = np.zeros((H // 2 * S, W * S, 3), F32), np.zeros((H // 2 * S, W * S), F32), np.zeros((H // 2 * S, W * S), F32)
    luz, som, bor = np.array((255, 234, 204), F32), np.array((126, 142, 196), F32), np.array((255, 250, 238), F32)
    k = alto * S
    T = []
    # de lejos adentro: (sitio, alto, ancho). Un torreón algo descentrado, dos cuerpos y muchas agujas menores que se apoyan en ellos
    for x, h, w in ((.06, 1.0, .125), (-.12, .78, .105), (.25, .70, .105), (-.30, .50, .100), (.43, .47, .095), (.155, .84, .070), (-.03, .88, .062), (-.215, .62, .066), (.335, .56, .062), (-.42, .33, .075), (.56, .30, .072), (.655, .19, .055), (-.52, .20, .055)):
        T.append((x, h, w, 0 if h < .6 else 1))
    for _ in range(26):
        x = g.normal(0.05, 0.27)
        T.append((x, (0.11 + 0.26 * np.exp(-((x - .06) / .26) ** 2)) * g.uniform(.6, 1.25), g.uniform(.030, .058), 2))
    T.sort(key=lambda t: (t[3], -t[1]))
    for x, h, w, ca in T:
        X = (x0 + x * alto) * S
        Y = (filo(x0 + x * alto) + 0.05 * alto) * S
        h, w = h * k, w * k
        inc = 0.030 * x + g.normal(0, .010)                                                              # se abren un poco, como un cristal de cuarzo
        pun = w * g.uniform(1.5, 2.5)
        cu = h - pun
        P = lambda p, q: (X + p * w + inc * q, Y - q)
        ent = (0.80, 0.93, 1.03)[ca] + g.normal(0, .02)
        q1, q2 = -0.16 + g.normal(0, .05), 0.20 + g.normal(0, .05)
        ap = (0.06 + g.normal(0, .06), h)
        for (p, q, l) in ((-.5, q1, .96), (q1, q2, .52), (q2, .5, .14)):
            for y1, y2, m in ((-.10 * k, cu * .34, -.10), (cu * .34, cu * .70, 0), (cu * .70, cu, .07)):    # más claro hacia arriba
                c = (som + (luz - som) * np.clip(l + m + g.normal(0, .03), 0, 1)) * ent
                _poli(A, [P(p, y1), P(p, y2), P(q, y2), P(q, y1)], np.clip(c, 0, 255))
            c = (som + (luz - som) * np.clip(l + .10, 0, 1)) * ent
            _poli(A, [P(p, cu - .04 * w), P(p, cu), P(*ap), P(q, cu), P(q, cu - .04 * w)], np.clip(c, 0, 255))
        _poli(a, [P(-.5, -.10 * k), P(-.5, cu), P(*ap), P(.5, cu), P(.5, -.10 * k)], (1.0,))
        for i in range(12):
            y1, y2 = -.10 * k + (h + .10 * k) * i / 12, -.10 * k + (h + .10 * k) * (i + 1) / 12
            f = np.clip((h - y1) / pun, .1, 1) * .5
            _poli(Z, [P(-f, y1), P(-f, y2), P(f, y2), P(f, y1)], (np.clip(y1 / k, 0.004, 1),))
        for q in (q1, q2):
            _linea(A, [P(q, 0), P(q, cu), P(*ap)], bor * min(1, ent), S * .55)
        if w > .06 * k:                                                                                  # una luz dentro, arriba
            for j in range(int(cu / (.17 * k))):
                y1 = (0.12 + .17 * j) * k
                if y1 + .07 * k < cu:
                    _poli(A, [P(-.07, y1), P(-.07, y1 + .045 * k), P(.01, y1 + .068 * k), P(.09, y1 + .045 * k), P(.09, y1)], (255, 190, 112))
    re = lambda q: np.concatenate([cv2.resize(q, (W, H // 2), interpolation=cv2.INTER_AREA), np.zeros((H - H // 2, W) + q.shape[2:], F32)])
    a2 = re(a)
    return re(A) / np.maximum(a2, 1e-3)[..., None], np.clip(a2, 0, 1), re(Z)
