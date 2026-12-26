"""78,3–89,5 s · El otro lado. El viento vuelve y levanta el nombre. La nieve en la que se había parado es la meseta de la cima: la cruzamos entera, a ras de suelo,
con el nombre por delante. En el borde el suelo se acaba. Todos los colores que han cruzado el paso cruzan también, y donde caen, aparece el Everest."""
import cv2
import numpy as np

import esc_paso as PA
import esc_vuelta as VU
import everest as EV
import letras as LE
import rio
from taller import *

SALE, BORDE, LLEGA = 78.30, 80.72, 82.3
K = .05                                                    # metros por píxel, visto desde arriba
F0 = 1400.0
XE = 560.0                                                 # la meseta, hasta el borde
CUE = np.tan(np.radians(3.6))                              # sube un poco: por eso no se ve lo que hay detrás hasta el final
CW, CH = 2880, 1620
VEN = (497.0, 176.0)                                       # la ventana final dentro del lienzo ancho


# ------------------------------------------------------------------ la cámara
def _rot(M):
    """de matriz a eje·ángulo"""
    a = np.arccos(np.clip((np.trace(M) - 1) / 2, -1, 1))
    v = np.array((M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1])) / (2 * np.sin(a))
    return v, a


def _gira(v, a):
    K_ = np.array([(0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0)])
    return np.eye(3) + np.sin(a) * K_ + (1 - np.cos(a)) * K_ @ K_


R0 = np.array([(1, 0, 0), (0, 1, 0), (0, 0, -1)], float).T                       # columnas: derecha, arriba, al frente. Mira al suelo
_e = np.radians(-1.2)
R1 = np.array([(0, -1, 0), (-np.sin(_e), 0, np.cos(_e)), (np.cos(_e), 0, np.sin(_e))], float).T
_v, _a = _rot(R1 @ R0.T)

suelo = lambda x: CUE * np.where(np.asarray(x) > 60, np.asarray(x) - 60, 0) ** 1.0
# lo recorrido: arranca despacio, vuela, y frena justo antes del borde
_tt = np.arange(SALE, 81.6, 1 / 240)
_vv = np.interp(_tt, [78.3, 78.7, 79.2, 79.7, 80.1, 80.45, 80.72, 81.6], [0, 60, 330, 470, 330, 96, 44, 30])
_xx = np.concatenate([[0], np.cumsum((_vv[1:] + _vv[:-1]) / 480)])
_xx *= (XE - 9.0) / np.interp(BORDE, _tt, _xx)


def camara(t):
    x = float(np.interp(t, _tt, _xx))
    e = float(suave(78.36, 79.75, t))
    alt = 70.0 * (1 - float(suave(78.36, 79.45, t))) ** 1.25 + 2.7
    O = np.array((x, 0.0, float(suelo(min(x, XE))) + alt - 2.7 * (t <= 78.36)))
    f = F0 + (3240 - F0) * float(suave(79.75, 80.80, t))
    return O, _gira(_v, _a * e) @ R0, f


def proyecta(P, t):
    """(n, m, 3) → pantalla (n, m, 2) y fondo"""
    O, R, f = camara(t)
    q = (P - O) @ R
    z = np.maximum(q[..., 2], .05)
    return np.stack([W / 2 + f * q[..., 0] / z, H / 2 - f * q[..., 1] / z], -1), q[..., 2], f


# ------------------------------------------------------------------ la meseta
def _meseta():
    """tres tamaños de pincelada: la que pasa bajo los pies, la que se ve venir y la que hace el horizonte"""
    g = np.random.default_rng(80)
    X_, W_, Q_, V_, C_ = [], [], [], [], []
    for n, x0, x1, sy, l0, l1, w0, w1, ve in ((26000, 60, XE, 11, 1.0, 4.2, .05, .26, 60.0), (9000, 100, XE, 34, 3.5, 12, .25, .85, 230.0), (2600, 130, XE, 170, 14, 55, 1.0, 3.6, 2000.0), (5200, 34, 190, 62, 2.6, 10, .30, .95, 2000.0)):
        x = g.uniform(x0, x1, n)
        y = g.normal(0, sy, n)
        L = np.exp(g.uniform(np.log(l0), np.log(l1), n))
        w = np.exp(g.uniform(np.log(w0), np.log(w1), n))
        s = np.linspace(-.5, .5, 6)[None]
        X = np.minimum(x[:, None] + s * L[:, None], XE)
        Y = y[:, None] + .016 * L[:, None] * np.sin(s * 5 + x[:, None]) + .03 * (X - x[:, None])
        X_.append(np.stack([X, Y, suelo(X)], -1)), W_.append(w), Q_.append(x), V_.append(np.full(n, ve))
        # sastrugi: surcos a lo largo del viento, en sombra turquesa
        b = .5 + .5 * np.sin(y * .9 + 2.2 * np.sin(x / 70)) * np.sin(y * .23 + x / 160)
        b = np.clip(.10 + b + g.normal(0, .20, n), 0, 1)
        if x0 == 34:                                          # lo que rodea al campo blanco es del mismo blanco
            b = np.clip(.62 + g.normal(0, .16, n), 0, 1)
        c = c_(118, 178, 186) + (c_(216, 230, 224) - c_(118, 178, 186)) * smooth(.10, .42, b)[:, None]
        C_.append(c + (c_(249, 248, 238) - c) * smooth(.40, .80, b)[:, None] + g.normal(0, 4, (n, 1)))
    P, w, x, v, c = map(np.concatenate, (X_, W_, Q_, V_, C_))
    return dict(P=P, w=w, c=np.clip(c, 0, 255).astype(F32), sem=g.integers(0, 2 ** 31, len(w)), x=x, ve=v)


def _cupula():
    """el cielo del vuelo: pinceladas en ángulos; frío a la izquierda, caliente a la derecha"""
    g = np.random.default_rng(81)
    n = 4600
    az, al = g.uniform(-62, 62, n), 60 * g.random(n) ** 2.1 - 5
    al[3600:] = g.uniform(-6, 7, 1000)
    L = g.uniform(5, 17, n) * np.clip(.35 + al / 16, .35, 1.0)
    L[3600:] *= 1.7
    s = np.linspace(-.5, .5, 7)[None]
    A, E = np.radians(az[:, None] + s * L[:, None]), np.radians(al[:, None] + (.7 * np.sin(np.radians(az[:, None] * 7) + s * 2) + .4 * s) * np.clip(al[:, None] / 9, .15, 1))
    P = np.stack([np.cos(E) * np.cos(A), -np.cos(E) * np.sin(A), np.sin(E)], -1)
    k = smooth(-6, 10, az + g.normal(0, 3, n))[:, None]
    e = np.clip(1 - al / 10.5 + g.normal(0, .10, n), 0, 1)
    q = lambda p: np.stack([np.interp(e, np.linspace(0, 1, len(p)), np.array(p, F32)[:, i]) for i in range(3)], -1)
    c = q([(6, 46, 72), (12, 74, 98), (28, 118, 128), (104, 178, 170), (190, 226, 206)]) * (1 - k) + q([(30, 56, 74), (110, 84, 72), (206, 140, 84), (238, 190, 118), (255, 230, 172)]) * k
    o = np.argsort(-L)
    return dict(P=P[o], c=np.clip(c[o] + g.normal(0, 5, (n, 1)), 0, 255).astype(F32), w=(np.radians(L * .16) * g.uniform(.7, 1.3, n))[o], sem=g.integers(0, 2 ** 31, n), va=(80.44 + .20 * np.clip((al + 5) / 14, 0, 1) + .12 * g.random(n))[o])


# ------------------------------------------------------------------ el nombre, que vuela
def cinta(s, t):
    """por dónde va, delante de nosotros: una banda que ondea"""
    u = t - 79.2
    sube = float(suave(80.15, 80.72, t))
    x = 880 + 640 * s + 46 * np.sin(2 * np.pi * (.42 * t + .7 * s)) + 60 * float(suave(79.2, 80.6, t))
    y = 446 - 40 * s + (30 + 34 * s) * np.sin(2 * np.pi * (.95 * t - 1.25 * s)) + 9 * np.sin(2 * np.pi * (2.1 * t - 2.6 * s)) - 205 * sube
    return np.stack([x, y], -1)


def _nombre(ce):
    """El nombre escrito con pincel: una pincelada por cada trocito de letra, con su grosor y su dirección. Son las mismas de principio a fin: primero son letras,
    luego la tela en la que el viento las convierte, y al final un hilo. Nada tapa el nombre: las letras se levantan enteras y se siguen leyendo mientras vuelan"""
    N = LE.Nombre(65.6, 78.6, 'Kelsang Namtso', 72.3, 77.2)
    A, sue = np.zeros((H, W), F32), np.full((H, W), 99, F32)
    for k in range(N.i, N.j):
        if N.FRASE[k] != ' ':
            r, X, Y, an, x0 = LE.alfa(N.FRASE[k], 'frase', N.x0 + N.p[k], N.Y, 'l', N.CU)
            q = np.s_[Y:Y + r.shape[0], X:X + r.shape[1]]
            A[q] = np.maximum(A[q], r)
            sue[q] = np.where(r > .3, N.suelta(k), sue[q])
    gr = cv2.distanceTransform((A > .5).astype(np.uint8), cv2.DIST_L2, 5)
    ys, xs = np.nonzero((gr >= cv2.dilate(gr, np.ones((3, 3), np.uint8)) - .12) & (gr > .7))     # el eje de cada trazo de la letra
    g = np.random.default_rng(17)
    o, libre = [], np.ones((H, W), bool)
    for i in g.permutation(len(xs)):
        if libre[ys[i], xs[i]]:
            o.append(i)
            libre[ys[i] - 1:ys[i] + 2, xs[i] - 1:xs[i] + 2] = False
    i = np.array(o)[np.argsort(xs[o])]
    n = len(i)
    # hacia dónde va la letra en cada sitio, y hasta dónde llega: ninguna pincelada se sale de ella
    x, y, th, L0 = (np.zeros(n, F32) for _ in range(4))
    pt = np.stack([xs, ys], 1).astype(F32)
    for j, p in enumerate(pt[i]):
        v = pt[np.abs(pt - p).max(1) < 8] - p
        v = v[np.hypot(*v.T) < 7.0]
        d = np.linalg.eigh(v.T @ v)[1][:, 1]
        q = np.array([next((r for r in np.arange(0, 7.6, .5) if A[int(round(p[1] + k * r * d[1])), int(round(p[0] + k * r * d[0]))] < .5), 7.5) for k in (-1, 1)])
        c = p + d * (q[1] - q[0]) / 2
        x[j], y[j], th[j], L0[j] = c[0], c[1], np.arctan2(d[1], d[0]), max(q.sum() - 1.6, 2.5)
    gr = gr[ys[i], xs[i]]
    xa, xb = N.x0 + N.p[N.i], N.x0 + N.p[N.j]
    m = np.arange(n) / n
    e = dict(xa=xa, xb=xb, s0=(x - xa) / (xb - xa), s=np.clip(.96 * m + .04 * g.random(n), 0, 1), y0=y - YM, fi=(th + np.pi / 2) % np.pi - np.pi / 2, sue=sue[ys[i], xs[i]], L0=L0, w0=1.62 * gr + .35)
    # la tela granate, con su ribete azafrán
    lat = np.clip(g.normal(0, 1, n), -2.2, 2.2)
    f = lat > .62
    e.update(latn=lat, filo=f, lat=-lat * (9 + 20 * m[::-1] ** 1.5) * (1 + .5 * np.sin(7 * e['s'])))
    e['c0'] = np.clip(np.array(N.TINTA, F32) * 1.04 + g.normal(0, 5, (n, 1)), 0, 255).astype(F32)
    c = c_(122, 32, 42) + g.normal(0, 9, (n, 3)) + g.normal(0, 15, (n, 1))
    c = np.where(g.random(n)[:, None] < .16, c_(172, 78, 46) + g.normal(0, 9, (n, 3)), c)
    e['c1'] = np.clip(np.where(f[:, None], c_(226, 162, 66) + g.normal(0, 13, (n, 3)), c), 0, 255).astype(F32)
    e['c2'] = np.clip(e['c1'] * 1.05 + c_(8, 0, 2), 0, 255)
    e['L1'], e['w1'] = np.where(f, g.uniform(46, 96, n), np.exp(g.uniform(np.log(26), np.log(110), n))), np.where(f, g.uniform(2.2, 4.6, n), np.exp(g.uniform(np.log(2.4), np.log(8.8), n)))
    # y su sitio: la frontera, con el extremo en la cumbre. El hilo es largo y fino
    e['h'] = HILO * (1 - e['s'])
    e['t2'] = 80.70 + .16 * (1 - e['s']) + .02 * g.random(n)
    e['t3'] = 81.52 + .24 * (1 - e['s']) + .04 * g.random(n)
    e['L2'], e['w2'] = np.where(f, g.uniform(20, 48, n), np.exp(g.uniform(np.log(13), np.log(62), n))), np.where(f, g.uniform(1.8, 3.4, n), np.exp(g.uniform(np.log(1.8), np.log(6.4), n)))
    e['sem'], e['ce'] = g.integers(0, 2 ** 31, n), ce
    return e


YM = 600.0                                                 # la altura media de las letras


def _eje(e, s0, s, t, w3):
    """por dónde pasa el centro de la banda: del renglón a la tela que ondea, y de ahí a la arista"""
    w = suave(0, .95, t - (SALE + .02 + .34 * (1 - s0)))                                  # tira la última letra; las demás la siguen, así que nunca se amontonan
    b = np.stack([e['xa'] + s0 * (e['xb'] - e['xa']), np.full(np.shape(s0), YM)], -1)
    c = cinta(s, t)
    c = b + (c - b) * w[..., None]
    c[..., 1] += 52 * w * (1 - w) * np.sin(2 * np.pi * (1.5 * (t - SALE) - 1.3 * s))
    if (w3 > 0).any():
        h = _hilo(-HILO * (1 - s), 0 * s, t, e['ce'])
        c = c + (lienzo(h.reshape(-1, 2), t).reshape(h.shape) - c) * w3[..., None]
    return c


def _vuela(e, t):
    """las pinceladas del nombre en el instante t, mientras vuelan"""
    q = np.nonzero((t >= e['sue']) & (t < e['t3']))[0]
    if not len(q):
        return None
    v = lambda k: e[k][q]
    u = t - (SALE + .02 + .34 * (1 - v('s0')))
    w, m = suave(0, .95, u), suave(.42, 1.08, u)                                             # w: cuánto se ha levantado; m: cuánto tiene ya de tela
    pe, al = suave(.36, .84, u), suave(.62, 1.20, u)                                         # primero se peinan con el viento; después se alargan
    w3 = suave(0, 1, (t - v('t2')) / (v('t3') - v('t2')))
    k = escala(t) if t > 80.4 else 1.0
    s0, s = v('s0'), v('s0') + (v('s') - v('s0')) * m
    r3 = lambda a, b, c, m=m: (a + (b - a) * m) * (1 - w3) + c * w3
    L = r3(v('L0') * (1 + .6 * w), v('L1') * (1 + .25 * np.sin(9 * v('s') + 6 * t)), v('L2') * k, al)
    an = r3(v('w0') * (1 + .15 * w), v('w1'), v('w2') * k + .6, al)
    y = r3(v('y0') * (1 + .55 * w), v('lat'), 2.8 * v('latn') * k)
    fi = v('fi') * (1 - pe)
    eje = lambda d: _eje(e, s0[:, None] + d, s[:, None] + d, t, np.broadcast_to(w3[:, None], (len(q), np.shape(d)[1])))
    g = eje(np.full((len(q), 1), .006)) - eje(np.full((len(q), 1), -.006))
    lon = np.hypot(g[..., 0], g[..., 1]) / .012                                               # píxeles por unidad de banda
    p = np.linspace(-.5, .5, 6)[None] * L[:, None]
    d = p * np.cos(fi)[:, None] / np.maximum(lon, 60)
    C0, C1, C2 = eje(d - .004), eje(d), eje(d + .004)
    T = C2 - C0
    T /= np.maximum(np.hypot(T[..., 0], T[..., 1]), 1e-6)[..., None]
    P = C1 + np.stack([-T[..., 1], T[..., 0]], -1) * (y[:, None] + p * np.sin(fi)[:, None])[..., None]
    c = (v('c0') + (v('c1') - v('c0')) * m[:, None]) * (1 - w3)[:, None] + v('c2') * w3[:, None]
    return trazos(P.astype(F32), an * (1 - .3 * m * (1 - w3)), an, c, c, v('sem'), .02 + .30 * m)


# ------------------------------------------------------------------ lo que hay al otro lado
def escala(t):
    """del lienzo ancho a la ventana final"""
    return float(np.interp(t, _te, _se))


_te = np.arange(80.0, 90.0, 1 / 60)
_se = np.array([camara(min(x, 81.6))[2] / (CW / 2 / np.tan(np.radians(33.0) / 2)) if x < 81.0 else 0 for x in _te])
_i = np.searchsorted(_te, 81.0)
_se[_i:] = _se[_i - 1] + (1.0 - _se[_i - 1]) * (1 - np.exp(-(_te[_i:] - _te[_i - 1]) / .95)) + .0065 * (_te[_i:] - 81.0)


def lienzo(P, t):
    """del lienzo ancho a la pantalla"""
    s = escala(t)
    k = np.clip((s - .6667) / .3333, 0, 1.3)
    cx, cy = CW / 2 + (VEN[0] + W / 2 - CW / 2) * k, CH / 2 + (VEN[1] + H / 2 - CH / 2) * k
    return ((P - (cx, cy)) * s + (W / 2, H / 2)).astype(F32)


def _everest():
    q = EV.cuadro(CW, CH)
    g = Ctx(CW, CH, 82)
    d = diente()
    d = np.vstack([np.hstack([d, d[:, ::-1]]), np.hstack([d, d[:, ::-1]])[::-1]])[:CH, :CW]
    r, _ = rio.pinta(g, q['T'], q['reg'], q['rumbo'], np.ascontiguousarray(d))
    c = r.medio()
    ix, iy = np.clip(c[:, 0], 0, CW - 1).astype(int), np.clip(c[:, 1], 0, CH - 1).astype(int)
    ci = q['cielo'][iy, ix]
    k = np.random.default_rng(6)
    n = len(r)
    ce = np.array(q['cimas']['everest'])
    dd = np.hypot(*(c - ce).T)
    r.nace = np.where(ci, 80.44 + .26 * np.abs(c[:, 0] - ce[0]) / 1500 + .08 * k.random(n) + .03 * r.niv, 81.15 + .85 * (dd / 1500) ** .8 + .10 * r.niv + k.exponential(.10, n)).astype(F32)
    r.pinta = np.where(ci, .08, .13).astype(F32)
    r.corre = np.where(ci, r.corre * .9, r.corre * .34).astype(F32)
    r.cielo = ci
    r.azar = k.random(n)
    # se acaba: se cierran las fuentes, de izquierda a derecha, y la cumbre es lo último que se seca
    return r, q


def _hace():
    r, q = _everest()
    g = np.random.default_rng(83)
    o = dict(r=r, meseta=_meseta(), cupula=_cupula(), cimas=q['cimas'])
    # los colores de todo lo que cruzó, desde detrás de nosotros hasta la montaña
    c = r.medio()
    fin = (c - np.array(VEN))
    v = np.nonzero(~r.cielo & (r.niv <= 4) & (r.w > 5) & (fin[:, 0] > -150) & (fin[:, 0] < W + 150) & (fin[:, 1] > 100) & (fin[:, 1] < H + 150))[0]
    m = min(len(v), 6800)
    v = np.sort(g.permutation(v)[:m])
    t1 = 81.05 + .95 * (np.hypot(*(c[v] - np.array(q['cimas']['everest'])).T) / 1500) ** .7 + .22 * g.random(m)
    B = np.zeros((m, 5), F32)
    for a in np.arange(80.9, 82.6, .05):                                                    # cada una cae donde estará su sitio cuando llegue
        i = np.nonzero((t1 >= a) & (t1 < a + .05))[0]
        if len(i):
            s = escala(a + .025)
            B[i] = fichas(r, lienzo(r.P, a + .025), s)[v[i]]
    ca = np.clip(VU.COLORES[g.integers(0, 8, m)] + g.normal(0, 10, (m, 3)), 0, 255)
    t0 = t1 - g.uniform(.55, .90, m)
    an = np.arctan2(B[:, 1] - 480, B[:, 0] - 960) + g.normal(0, .5, m)
    R_, L_, w_ = g.uniform(1250, 1900, m), g.uniform(220, 560, m), g.uniform(26, 86, m)
    for k in range(9):
        A = np.c_[960 + R_ * np.cos(an), 520 + .72 * R_ * np.sin(an), an + np.pi, L_, w_]
        f = Vuelo(A, B, ca, r.col[v], t0, t1, .10, 7, .30)
        mal = np.zeros(m, bool)
        for u in np.linspace(.02, .98, 25):
            p = f.en(t0 + (t1 - t0) * u)['P'].reshape(m, -1, 2)
            mal |= ((p[..., 0] > 70) & (p[..., 0] < 660) & (p[..., 1] > 70) & (p[..., 1] < 215)).any(1)
        if k < 8:
            an = np.where(mal, g.uniform(-.9, 3.6, m), an)
    print('cruzan el texto', int(mal.sum()), 'de', m)
    r.nace[v[~mal]] = np.minimum(r.nace[v[~mal]], t1[~mal].astype(F32))
    o['vuelo'] = Vuelo(A[~mal], B[~mal], ca[~mal], r.col[v[~mal]], t0[~mal], t1[~mal], .10, 7, .30)
    o['ce'] = np.array(o['cimas']['everest'])
    return o


HILO, SUBE, PENACHO = 690.0, 102.0, 640.0                  # largo del hilo, lo que sube por segundo y hasta dónde llega el penacho


def _hilo(q, lat, t, ce):
    """el camino del hilo: por la frontera hasta la cumbre (q < 0) y, desde ahí, viento abajo hacia el otro lado (q > 0)"""
    q, lat = np.asarray(q, float), np.asarray(lat, float)
    y = ce[1] + 4 + np.maximum(-q, 0)
    x = EV.raya(y, ce, CW) + 2.8 * lat
    v = np.maximum(q, 0)
    x = x + v
    y = y - 34 * (1 - np.exp(-v / 170)) + 15 * np.minimum(v / 260, 1.6) * np.sin(2 * np.pi * (v / 250 - 1.15 * t)) + lat * .075 * v
    return np.stack([x, y], -1)


def _anda(h, u):
    """dónde va cada pincelada del hilo u segundos después de posarse"""
    q = -h + SUBE * (u - .4 * (1 - np.exp(-u / .4)))
    v = np.maximum(q, 0) / SUBE                                                          # desde que pasa la cumbre, el viento la acelera
    return np.where(q > 0, q + 130 * v ** 2, q)


FIN_ = 87.48


def _cierra(r, t):
    """cada carril deja de manar a su hora"""
    x = lienzo(r.medio(), 88.6)[:, 0] / W
    return (FIN_ + .62 * np.clip(x, 0, 1) + .22 * r.azar + np.where(r.cielo, 0, .10)).astype(F32)


def pinta(C, t):
    if t < SALE:
        return C
    e = una_vez('e_otro', _hace)
    r = e['r']
    if t < 81.6:
        O, R, f = camara(t)
    # el cielo del vuelo
    if 78.5 < t < 80.85:
        u = e['cupula']
        q, z, _ = proyecta(O + u['P'] * 1e5, t)
        ok = (t < u['va']) & (z.min(1) > 1e3) & (np.abs(q[..., 0] - 960).min(1) < 1300) & (np.abs(q[..., 1] - 540).min(1) < 800)
        if ok.any():
            pon(C, trazos(q[ok].astype(F32), np.clip(u['w'][ok] * f, 2, 150), np.clip(u['w'][ok] * f, 2, 150) * .9, u['c'][ok], u['c'][ok], u['sem'][ok], .30))
    if t > 80.4:
        s = escala(t)
        v = r.w * s > .8
        r2 = r
        vi = lambda x: .42 * viento(x)
        if t > FIN_ - .1:
            if 'mu' not in e:
                e['mu'] = _cierra(r, t)
            r2 = rio.Rio.__new__(rio.Rio)
            r2.__dict__.update(r.__dict__)
            r2.muere = e['mu']
            r2.corre = np.maximum(r.corre, .55).astype(F32)
            vi = lambda x: .42 * viento(x) + 900 * np.clip(np.asarray(x) - FIN_, 0, None) ** 1.5
        P = lienzo(r.P, t)
        k = float(suave(80.6, 80.9, t)) * (1 - float(suave(88.6, 89.3, t)))
        ap = (lambda d, rr: aparta(d, (90, 70, 1010, 240), c_(12, 78, 98), .62 * k, 150.0))
        corre(C, r2, t, P, s, vi=vi, quien=v, tapa=ap)
    # la nieve de la meseta: la misma en la que se paró el nombre
    if t < 81.4:
        cr = np.array([(XE, -900.0, float(suelo(XE))), (XE, 900.0, float(suelo(XE)))])[None]
        q, z, _ = proyecta(cr, t)
        if z.min() > 1.0 and t > 78.8:                                                     # la línea del horizonte: por debajo, todo es nieve
            a, b = q[0, 1], q[0, 0]
            d = (b - a) / np.hypot(*(b - a))
            nn = np.array((-d[1], d[0]))
            ab = np.array([proyecta(np.array([[(XE - 40.0, 0.0, float(suelo(XE - 40)))]]), t)[0][0, 0]]) - a
            nn = nn * (1 if ab[0] @ nn > 0 else -1)
            m = a + d * ((np.array((960, 540)) - a) @ d)
            j = np.arange(100)
            ce = m + nn * (13 + 24 * j)[:, None]
            L_ = np.linspace(-1500, 1500, 8)
            P = ce[:, None] + d * L_[None, :, None] + nn * (3 * np.sin(L_ / 90 + j[:, None]))[..., None]
            co = c_(214, 230, 224) + (c_(168, 206, 206) - c_(214, 230, 224)) * np.clip(j / 34, 0, 1)[:, None]
            pon(C, trazos(P.astype(F32), 34.0, 34.0, co, co, j + 5, .12))
        elif t < 79.4:                                                                     # aún miramos al suelo
            j = np.arange(46)
            P = np.stack([np.broadcast_to(np.linspace(-60, W + 60, 8), (46, 8)), np.broadcast_to((j * 25 - 20)[:, None], (46, 8))], -1)
            pon(C, trazos(P.astype(F32), 34.0, 34.0, c_(228, 236, 230), c_(228, 236, 230), j + 5, .05))
        # el campo de 2006, tal como estaba, ahora con fondo
        if t < 79.5:
            p = una_vez('e_paso', PA._campo)
            d = rio.tren(p, t, viento)
            d = {k_: (v_.copy() if k_ == 'P' else v_) for k_, v_ in d.items()}
            m = int(d['cnt'].sum())
            Q = d['P'][:m].astype(np.float64)
            X = np.stack([(Q[:, 0] - 960) * K, (540 - Q[:, 1]) * K, np.zeros(m)], -1)
            q, z, _ = proyecta(X, t)
            ini = d['ini']
            zm = np.minimum.reduceat(z, ini)
            es = f * K / np.maximum(z[ini + d['cnt'] // 2], .5)
            d['P'] = q.astype(F32)
            d['w0'], d['w1'] = np.clip(d['w0'] * es, 0, 190), np.clip(d['w1'] * es, 0, 190)
            c = centro(d)
            pon(C, criba(d, (zm > 1.2) & (np.abs(c[:, 0] - 960) < 1500) & (np.abs(c[:, 1] - 540) < 1000)))
        if t > 78.33:
            u = e['meseta']
            a = (u['P'][:, 0, 0] < O[0] + np.maximum(u['ve'], 2.2 * (O[2] - suelo(min(O[0], XE))))) & (u['P'][:, -1, 0] > O[0] - 90)
            q, z, _ = proyecta(u['P'][a], t)
            zm = z[:, 3]
            ok = (z.min(1) > 1.0) & (q[..., 0].max(1) > -100) & (q[..., 0].min(1) < W + 100) & (q[..., 1].max(1) > -100) & (q[..., 1].min(1) < H + 100)
            i = np.nonzero(ok)[0]
            i = i[np.argsort(-zm[i])]
            w = np.clip(u['w'][a][i] * f / zm[i], 1.0, 120)
            c = u['c'][a][i]
            c = c + (c_(232, 238, 228) - c) * np.clip(zm[i] / 420, 0, .6)[:, None]
            g = np.clip((t - 78.32 - .16 * (np.arange(len(i)) * 7919 % 97) / 97) / .10, 0, 1)
            if len(i):
                pon(C, crece(trazos(q[i].astype(F32), w, w * .9, c, c, u['sem'][a][i], .42), g))
    e['vuelo'].pinta(C, t)
    # el nombre
    n = una_vez('e_nombre', lambda: _nombre(e['ce']))
    d = _vuela(n, t)
    if d is not None:
        pon(C, d)
    if t > 81.4:
        s = escala(t)
        q = _anda(n['h'], np.maximum(t - n['t3'], 0))
        i = np.nonzero((t >= n['t3']) & (q < PENACHO))[0]
        if len(i):
            v = np.clip(q[i] / PENACHO, 0, 1)
            k = np.linspace(-.5, .5, 6)
            P = _hilo(q[i, None] + (n['L2'][i] * (1 + 1.1 * v))[:, None] * k, n['latn'][i, None], t, e['ce'])
            P = lienzo(P.reshape(-1, 2), t).reshape(P.shape)
            w = (n['w2'][i] * s * (1 - v ** 1.6) + .6) * (1 - float(suave(89.08, 89.42, t)))            # es lo último que queda
            c = n['c2'][i] + (c_(238, 176, 104) - n['c2'][i]) * (.55 * v)[:, None]
            pon(C, trazos(P.astype(F32), w * .7, w, c, c, n['sem'][i], .30))
    return C
