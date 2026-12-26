"""64,5–78,3 s · 30 de septiembre de 2006. Una brocha blanca lo tapa todo. La cámara no se mueve. Unas setenta y cinco personas pequeñas cruzan el paso, y una de
ellas es un nombre. No se ve a nadie disparar, ni a nadie caer: se ve una fila que deja de ser una fila, y un nombre que se para."""
import cv2
import numpy as np

import letras as LE
import rio
from gentes import Andante, tinte
from taller import *

CORTA, ROMPE, PARA, VIENTO = 64.42, 68.90, 70.40, 78.30
Y0 = LE.Nombre.Y + 3
N = 74                                                     # con el nombre, unas 75


def senda(x):
    """por dónde va la fila: plana donde se van a leer las palabras"""
    x = np.asarray(x, float)
    return Y0 + 74 * smooth(420, -200, x) - 66 * smooth(1500, 2100, x)


def _campo():
    g = Ctx(W, H, 71)
    y, x = np.mgrid[0:H, 0:W].astype(F32)
    a, b = g.fbm(2.2, 4, .35, 1.6), g.fbm(9, 4, .30, 3.2)
    l = np.clip(.74 + .62 * (a - .5) + .34 * (b - .5) - .20 * smooth(700, 1080, y) - .10 * smooth(260, 0, y), 0, 1)
    T = c_(150, 194, 196) + (c_(214, 228, 222) - c_(150, 194, 196)) * smooth(.30, .56, l)[..., None]
    T = T + (c_(247, 247, 238) - T) * smooth(.52, .86, l)[..., None]
    th = (.10 * np.sin(x / 520 + y / 300) - .03 + .22 * (g.fbm(2, 2) - .5)).astype(F32)
    r, _ = rio.pinta(g, T.astype(F32), np.zeros((H, W), np.uint8), th, diente())
    c = r.medio()
    k = np.random.default_rng(2)
    n = len(r)
    r.nace = (CORTA + .16 + .16 * c[:, 0] / W + .05 * r.niv + k.exponential(.05, n)).astype(F32)
    r.pinta = np.full(n, .09, F32)
    r.corre = (r.corre * .16).astype(F32)
    r.lejos = c
    return r


def _gente():
    g = np.random.default_rng(2006)
    LEn = LE.Nombre(65.6, 78.6, 'Kelsang Namtso', 72.3, 77.2)
    x0, x1 = LEn.x0 + LEn.p[LEn.i], LEn.x0 + LEn.p[LEn.j]
    # delante del nombre, 31; detrás, 43. En grupos: familias, gente que se conoce
    paso = lambda n: np.where(g.random(n) < .16, g.uniform(44, 92, n), g.uniform(13, 27, n))
    de = x1 + 30 + np.cumsum(paso(31)) - 8
    at = x0 - 20 - np.cumsum(paso(43))
    X = np.concatenate([de, at])
    n = len(X)
    nino = g.random(n) < .17
    al = np.where(nino, g.uniform(33, 43, n), g.uniform(52, 61, n))
    co = np.array([(96, 26, 34), (118, 40, 40), (38, 44, 58), (52, 46, 42), (74, 60, 48), (44, 66, 72), (112, 74, 56), (30, 34, 40), (126, 92, 58), (72, 38, 58)], F32)
    i = g.choice(10, n, p=(.17, .10, .14, .12, .10, .09, .07, .11, .05, .05))
    j = g.choice(10, n)
    ca = co[i] * g.uniform(.8, 1.15, (n, 1))
    pan = co[j] * .55 + 14
    # al romperse: unos corren hacia delante, otros hacia atrás; cada uno, por su lado
    de_ = np.arange(n) < 31
    r = g.random(n)
    di = np.where(de_, np.where(r < .72, 1, -1), np.where(r < .30, 1, -1))
    # unos llevan carga y se tapan la cara con el brazo; otros, no. El paso de cada uno sale de su altura: los niños dan más
    baja = np.random.default_rng(77).random(n) < .55
    ciclo = np.array([Andante.ZANCADA['baja' if b else 'anda'] for b in baja]) * Andante.LADO * al / 1.72 / LEn.V
    return dict(X=X, al=al, ca=ca, pan=pan, fase=g.random(n), ciclo=ciclo * g.uniform(.97, 1.03, n), baja=baja, dy=g.normal(0, 2.2, n), di=di, vel=g.uniform(120, 330, n), sube=g.normal(0, 46, n) + 8, re=g.uniform(0, .38, n), va=g.uniform(69.55, PARA - .02, n),
                orden=np.where(de_, 30 - np.arange(n), np.arange(n)), sem=g.integers(0, 2 ** 31, n), V=LEn.V, fil=np.where(de_, np.arange(30, 30 - n, -1), np.arange(n)))


_A = {}


def _nombre_x(t):
    """de dónde a dónde va el nombre en ese momento"""
    if 'n' not in _A:
        import letras
        _A['n'] = letras.Nombre(65.6, 78.6, 'Kelsang Namtso', 72.3, 77.2)
    n = _A['n']
    return n.x0 + n.p[n.i] + n.lleva(t), n.x0 + n.p[n.j] + n.lleva(t)


def gente(C, t):
    if 'A' not in _A:
        _A['g'] = _gente()
        for s in ('anda', 'baja'):
            A = _A['A' if s == 'anda' else 'B'] = Andante(.42, s)
            _A[s] = []
            for f in A.F:
                r = f['r']
                i = np.nonzero(r.w * .145 > .75)[0]
                q = r.toma(i)
                _A[s].append((q, f['I'][i], np.repeat(np.arange(len(i)), q.cnt)))
    g = _A['g']
    P, cnt, w, c, s, sc = [], [], [], [], [], []
    PS, wS = [], []
    for k in range(len(g['X'])):
        nace = 65.05 + 2.1 * (k if k < 31 else k) / 74
        if t < nace or t >= g['va'][k]:
            continue
        x = g['X'][k] - g['V'] * (min(PARA, max(t, 0)) * 0 + PARA - t)                        # todos al mismo paso que el nombre
        u = max(0.0, t - ROMPE - g['re'][k])
        esp, ci, an, y = -1, g['ciclo'][k], .0, 0.0
        if u > 0:
            h = u - .25 * (1 - np.exp(-u / .25))
            x = g['X'][k] - g['V'] * (PARA - ROMPE - g['re'][k]) + g['di'][k] * g['vel'][k] * h
            y = g['sube'][k] * h
            esp, ci, an = -g['di'][k], .52, .20 * g['di'][k] * min(u / .2, 1)
        an_ = _A['B' if g['baja'][k] else 'A']
        q, I, rep = _A[an_.serie][an_.cual(t, ci, g['fase'][k])]
        e = g['al'][k] / (945 * .42)
        Y = float(senda(x)) + g['dy'][k] + y
        A, B = esp * e * (q.P[:, 0] - an_.x0()), e * (q.P[:, 1] - an_.pie)
        if u > 0:                                                                             # nadie pisa el nombre: lo rodean
            n0, n1 = _nombre_x(t)
            cerca = float(smooth(110, 16, max(n0 - x, x - n1, 0))) * min(u / .3, 1)
            Y = Y + (min(552 - Y, 0) if g['sube'][k] < 0 else max(646 + g['al'][k] - Y, 0)) * cerca
        X_, Y_ = x + A * np.cos(an) - B * np.sin(an), Y + A * np.sin(an) + B * np.cos(an)
        if x < -60 or x > W + 60:
            continue
        a = min(1.0, (t - nace) / .22)
        # antes de irse, la nieve lo va tapando
        b = np.clip((g['va'][k] - t) / .60, 0, 1)
        m = (np.arange(len(q)) / len(q) < a) & (b > .04)
        if not m.any():
            continue
        l = np.clip(lum(q.col) / 150.0, .25, 1.2)[:, None]
        co = np.where((I == 2)[:, None], g['ca'][k] * (.45 + .85 * l), np.where((I == 3)[:, None], g['pan'][k] * (.4 + .8 * l), q.col * .55))
        co = co + (c_(232, 238, 232) - co) * (1 - b) ** .8                                    # no se rompe nadie: se los traga el blanco
        P.append(np.stack([X_, Y_], 1)[m[rep]])
        sc.append(np.full(int(m.sum()), .10 + .62 * (1 - b)))
        cnt.append(q.cnt[m]), w.append(np.maximum(q.w[m] * e, 1.3)), c.append(co[m]), s.append(q.sem[m] ^ int(g['sem'][k]))
        h = g['al'][k]
        PS.append([(x - 3, Y + 1), (x + .20 * h, Y + 2.0), (x + .46 * h, Y + 3.5)]), wS.append(4.2 * min(a, b))
    if not P:
        return C
    pon(C, trazos(np.array(PS), np.array(wS), np.array(wS) * .6, c_(150, 188, 194), c_(196, 216, 214), np.arange(len(wS)) + 11, .3))
    P, cnt, w, c, s = np.concatenate(P), np.concatenate(cnt), np.concatenate(w), np.concatenate(c), np.concatenate(s)
    n = len(cnt)
    ini = np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype(np.int64)
    c = np.clip(c, 0, 255).astype(F32)
    return pon(C, dict(P=P.astype(F32), ini=ini, cnt=cnt.astype(np.int32), w0=w.astype(F32), w1=(w * .9).astype(F32), c0=c, c1=c, tipo=np.zeros(n, np.uint8), sem=s.astype(np.uint32), seco=np.concatenate(sc).astype(F32), masc=np.zeros(n, np.int8)))


def _brochazo():
    """el gesto que lo tapa todo"""
    g = np.random.default_rng(12)
    n = 26
    y = np.linspace(-40, H + 40, n) + g.normal(0, 16, n)
    x = np.linspace(-160, W + 220, 14)[None]
    Y = y[:, None] + g.normal(0, 26, (n, 1)) * np.sin(x / W * np.pi) + 18 * np.sin(x / 700 + g.random((n, 1)) * 6)
    P = np.stack([np.broadcast_to(x, Y.shape), Y], -1)
    P[::2] = P[::2, ::-1]                                     # va y viene
    o = np.arange(n)
    return trazos(P, g.uniform(74, 112, n), g.uniform(60, 96, n), c_(240, 244, 236) + g.normal(0, 5, (n, 3)), c_(246, 247, 238) + g.normal(0, 4, (n, 3)), g.integers(0, 2 ** 31, n), .34), CORTA + .0075 * o


def pinta(C, t):
    if not CORTA < t < VIENTO:
        return C
    r = una_vez('e_paso', _campo)
    if t < 65.2:
        q, t0 = _brochazo()
        pon(C, crece(q, np.clip((t - t0) / .11, 0, 1) ** .7))
    corre(C, r, t)
    return gente(C, t)
