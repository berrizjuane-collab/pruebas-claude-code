"""nombres.py — los diez nombres, escritos en la nieve.

Van donde iban andando los diez, por orden alfabético: el sitio de cada nombre no dice quién era quién. Todos miden lo mismo y tardan lo mismo.
Cada letra se da como la da una mano: la tinta corre por dentro del trazo (la distancia se mide por dentro de la letra, no en línea recta) y se
engancha en el grano. Al terminar no queda un dibujo parecido a la letra: queda la letra.
Al final nadie los borra: el blanco y los nombres se aplanan juntos hasta ser la línea del horizonte.
"""
import cv2
import numpy as np
from numba import njit
from PIL import Image, ImageDraw

import fila as FI
import guion as GU
import letras as LE
from base import F32, smooth
from letras import HONDO, K, NIEVE

CUERPO, PESO, OPT = 52, 455, 46
W, H = FI.W, FI.H
_M = {}


def sitios():
    """dónde empieza cada renglón: por donde caminaba cada cual cuando la nieve lo cubrió todo"""
    cam = FI.camino(4.55)[0]
    p = cam.pon(np.array([FI.en(FI.sitio(k, 4.55), .95) for k in range(FI.N)]))[:, :2]
    u = np.linspace(0, 1, FI.N)                                                    # los pasos de cada uno son desiguales; la escalera, no
    p = p[0] + (p[-1] - p[0]) * u[:, None]
    return p + (-150, .33 * CUERPO)


@njit(cache=True)
def _corre(m, si, sj, D):
    """distancia por dentro de la letra desde (si, sj): a pasos de rey de ajedrez, con la diagonal a 1,41"""
    H, W = m.shape
    q = np.empty((H * W * 6, 2), np.int32)
    D[si, sj] = 0.0
    a, b = 0, 1
    q[0, 0], q[0, 1] = si, sj
    while a < b:
        i, j = q[a % len(q)]
        a += 1
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                y, x = i + di, j + dj
                if (di == 0 and dj == 0) or y < 0 or x < 0 or y >= H or x >= W or not m[y, x]:
                    continue
                d = D[i, j] + (1.4142 if di and dj else 1.0)
                if d < D[y, x] - 1e-3 and b - a < len(q) - 1:
                    D[y, x] = d
                    q[b % len(q), 0], q[b % len(q), 1] = y, x
                    b += 1


def _letra(al):
    """a qué hora (0..1) llega la tinta a cada punto de una letra, y cuánto camino hay"""
    m = al > .02
    T, tot = np.full(al.shape, 1.0, F32), 0.0
    n, et, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    ks = sorted(range(1, n), key=lambda k: -st[k, 4])                               # primero el cuerpo; después, el punto de la i
    q = []
    for k in ks:
        i, j = np.nonzero((et == k) & (al > .5))
        if not len(i):
            i, j = np.nonzero(et == k)
        z = np.argmin(i * 1.0 + j * .75)                                            # se empieza por arriba a la izquierda
        D = np.full(al.shape, 1e9, np.float64)
        _corre(et == k, int(i[z]), int(j[z]), D)
        d = D[et == k]
        L = max(float(np.percentile(d, 99.5)), 1.0)
        q.append((k, D, tot, L))
        tot += L + 14
    for k, D, a, L in q:
        s = et == k
        T[s] = (a + np.minimum(D[s], L)) / tot
    return T, tot


def _nombre(s):
    """→ alfa a K, hora de cada punto (0..1 a lo largo del nombre), ancho en px, margen"""
    a, an, m = LE._linea(s, 'N', CUERPO, PESO, OPT, .004)
    p = LE._mide(s, 'N', CUERPO, PESO, OPT) + np.arange(len(s) + 1) * .004 * CUERPO
    F = LE._fuente('N', CUERPO, PESO, OPT)
    op = dict(font=F, features=['lnum', 'kern']) if LE.RAQM else dict(font=F)
    T, ls = np.full(a.shape, 9.0, F32), []
    for i, c in enumerate(s):
        if c == ' ':
            continue
        im = Image.new('L', (a.shape[1], a.shape[0]), 0)
        ImageDraw.Draw(im).text(((m + p[i]) * K, CUERPO * 1.22 * K), c, fill=255, anchor='ls', **op)
        g = np.asarray(im, F32) / 255
        x = np.nonzero(g.max(0) > 0)[0]
        x0, x1 = max(x[0] - 2, 0), x[-1] + 3
        t, L = _letra(g[:, x0:x1])
        ls.append((x0, x1, g[:, x0:x1] > .02, t, L ** .6))                         # las letras largas tardan más, pero no el doble
    tot = sum(q[4] for q in ls)
    ac = 0.0
    for x0, x1, g, t, L in ls:
        z = T[:, x0:x1]
        z[g] = np.minimum(z[g], (ac + .96 * t[g] * L) / tot)
        ac += L
    return a, T, an, m


def lista():
    if 'l' not in _M:
        o = []
        for i, (s, (x, y)) in enumerate(zip(GU.NOMBRES, sitios())):
            a, T, an, m = _nombre(s)
            o.append(dict(s=s, a=a, T=T, x=x - m, y=y - 1.22 * CUERPO, an=an, t0=GU.ESCRIBE[0] + GU.ESCRIBE[1] * i))
        _M['l'] = o
    return _M['l']


def _pega(A, al, x, y):
    X, Y = int(np.floor(x)), int(np.floor(y))
    h_, w_ = al.shape[0] // K + 2, al.shape[1] // K + 2
    M = np.array([[K, 0, (X - x) * K + (K - 1) / 2], [0, K, (Y - y) * K + (K - 1) / 2]], np.float64)
    r = cv2.warpAffine(cv2.blur(al, (K, K)), M, (w_, h_), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    a0, a1, b0, b1 = max(X, 0), min(X + w_, W), max(Y, 0), min(Y + h_, H)
    A[b0:b1, a0:a1] = np.maximum(A[b0:b1, a0:a1], r[b0 - Y:b1 - Y, a0 - X:a1 - X])


def capa(t, g):
    """lo que hay escrito en el instante t (alfa, 1080p). g: el grano del papel, 0..1"""
    fin = GU.ESCRIBE[0] + GU.ESCRIBE[1] * (len(GU.NOMBRES) - 1) + GU.ESCRIBE[2] + .15
    if t >= fin and 'fin' in _M:
        return _M['fin']
    A = np.zeros((H, W), F32)
    for q in lista():
        u = (t - q['t0']) / GU.ESCRIBE[2]
        if u <= 0:
            continue
        a = q['a']
        if u < 1.12:
            X, Y = int(q['x']), int(q['y'])
            gg = cv2.resize(g[max(Y, 0):Y + a.shape[0] // K + 2, max(X, 0):X + a.shape[1] // K + 2], None, fx=K, fy=K, interpolation=cv2.INTER_LINEAR)
            gg = cv2.copyMakeBorder(gg, 0, max(0, a.shape[0] - gg.shape[0]), 0, max(0, a.shape[1] - gg.shape[1]), cv2.BORDER_REPLICATE)[:a.shape[0], :a.shape[1]]
            a = a * np.clip((u - q['T']) / .035 - .8 * gg, 0, 1)                    # el pincel llega cargado, y el grano tarda un instante en llenarse
        _pega(A, a, q['x'], q['y'])
    A *= .97 * (1 - .15 * smooth(.72, .95, g))
    if t >= fin:
        _M['fin'] = A
    return A


def plano(e):
    """la misma transformación que aplana la montaña hasta hacerla horizonte (esc_arista2.Linea), como matriz"""
    import esc_arista2 as A2
    (xr, yr), (xs, ys) = (A2.ROCKY[0] + 60, A2.ROCKY[1] - 14), A2.CIMA
    L = A2.Linea
    b, m, k = (L.XB - L.XA) * W / (xs - xr), (ys - yr) / (xs - xr), .032
    ex = L.largo(e)
    return np.array([[(1 - ex) + ex * b, 0, ex * (L.XA * W - xr * b)], [-e * k * m, (1 - e) + e * k, e * (L.YL - k * yr + k * m * xr)]])


def pon(f, t, g, e=0.0):
    """los nombres sobre el fotograma ya acabado. e: cuánto se ha aplanado el mundo"""
    if t < GU.ESCRIBE[0] or e >= .73:
        return f
    A, c = capa(t, g), np.array(HONDO, F32)
    if e > 0:
        M = plano(e)
        ky = M[1, 1]
        if ky < .6:
            A = cv2.blur(A, (1, max(1, int(round(.8 / ky)) | 1)))
        A = cv2.warpAffine(A, M, (W, H), flags=cv2.INTER_LINEAR)
        A = A * float(1 - smooth(.50, .73, e))                                     # nadie los borra: es la noche, que llega al color de su tinta
    f += (c - f) * A[..., None]
    return f


if __name__ == '__main__':
    import sys

    import motor as MO
    f = np.ones((H, W, 3), F32) * np.array((246, 245, 240), F32)
    t = float(sys.argv[1]) if len(sys.argv) > 1 else 95.0
    for q in lista():
        print(f"{q['s']:22s} x {q['x'] + .35 * CUERPO:6.0f}–{q['x'] + .35 * CUERPO + q['an']:6.0f}   y {q['y'] + 1.22 * CUERPO:5.0f}   {q['t0']:.2f} s")
    cv2.imwrite(MO.SALIDA + 'nombres.jpg', np.clip(pon(f, t, MO.grano()), 0, 255)[..., ::-1].astype(np.uint8), [1, 93])
