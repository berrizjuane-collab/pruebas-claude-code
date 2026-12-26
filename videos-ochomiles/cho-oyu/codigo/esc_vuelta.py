"""49,5–57 s · Un hombre cruza al revés. Todo lo que ha pasado por el collado baja en contra de él, y él sube por en medio: la corriente se abre a su alrededor
como en un túnel de viento. En el hito, el aire cambia de color: vuelve a estar del otro lado."""
import cv2
import numpy as np

import aire
import esc_sal as SA
import esc_tienda as TI
import rio
from gentes import Andante, tinte
from taller import *

X0, Y0, E = 1350.0, 1012.0, .80                            # dónde pisa, y a qué escala
PM = 945 * E / 1.72                                        # px por metro
V, PASA, LLEGA, SALE = 556.0, 54.0, 50.22, 56.55            # lo que anda en un segundo; cuándo deja atrás el hito; cuándo echa a andar; cuándo sale


def anda(t):
    """lo que lleva andado"""
    u = np.clip(t - LLEGA, 0, None)
    return V * (u - .35 * (1 - np.exp(-u / .35)))


hito_x = lambda t: X0 + 60 + anda(t) - anda(PASA)


def suelo(x, t):
    """la cuesta: sube hasta el hito y baja al otro lado; la cámara va con él"""
    f = lambda u: np.where(u > 0, .115 * (np.sqrt(u * u + 200 ** 2) - 200), .085 * (np.sqrt(u * u + 200 ** 2) - 200))
    h = hito_x(t)
    return f(np.asarray(x) - h) - f(np.float64(X0 - h))


def _silueta(A):
    m = np.zeros((H, W), np.uint8)
    for f in A.F:
        r = f['r']
        P = np.stack([X0 + E * (r.P[:, 0] - A.x0()), Y0 + E * (r.P[:, 1] - A.pie)], 1)
        for k in range(0, len(r), 3):
            q = P[r.ini[k]:r.ini[k] + r.cnt[k]]
            cv2.polylines(m, [np.round(q).astype(np.int32)], False, 1, max(2, int(r.w[k] * E)))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))
    return m.astype(bool), cv2.dilate(m, np.ones((17, 17), np.uint8)).astype(bool)


def _sigue(n, th, largo=250, r=4, igual=True):
    """corre una mancha a lo largo de la corriente: el tono va por donde van los trazos y no por la cuadrícula del ruido"""
    h, w = H // r, W // r
    n, th = cv2.resize(n, (w, h), interpolation=cv2.INTER_AREA), cv2.resize(th, (w, h), interpolation=cv2.INTER_AREA)
    y0, x0 = np.mgrid[0:h, 0:w].astype(F32)
    S = n.copy()
    for s in (-1, 1):
        x, y = x0.copy(), y0.copy()
        for _ in range(largo // (3 * r)):
            a = cv2.remap(th, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            x, y = x + s * 3 * np.cos(a), y + s * 3 * np.sin(a)
            S += cv2.remap(n, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    S = .5 + (S - S.mean()) / S.std() * n.std() if igual else S / (1 + 2 * (largo // (3 * r)))
    return cv2.resize(S, (W, H), interpolation=cv2.INTER_CUBIC)


COLORES = np.array([(176, 58, 40), (222, 168, 66), (52, 92, 138), (111, 220, 198), (238, 232, 204), (222, 104, 44), (24, 74, 92), (246, 240, 222)], F32)


def _hace():
    A = Andante(1.0)
    g = Ctx(W, H, 51)
    y, x = np.mgrid[0:H, 0:W].astype(F32)
    cu, si = _silueta(A)
    # el aire no se topa con un hombre, sino con el hombre y lo que él aparta: un lomo de calma que cae despacio a su espalda
    al = np.where(si.any(0), H - si.argmax(0), 0).astype(F32)
    xs = np.arange(W)
    lomo = np.zeros(W, F32)
    for d, k_ in ((np.arange(-60, 260), 1 / 250), (np.arange(0, 620), 1 / 560)):
        for j in d[::4]:
            u = np.roll(al, j if k_ < 1 / 300 else -j)
            lomo = np.maximum(lomo, H - Y0 + (u - (H - Y0)) * np.clip(1 - (abs(j) * k_) ** 1.5, 0, 1) - 0)
    lomo = cv2.GaussianBlur(lomo[None], (0, 0), 22)[0]
    so = (y > Y0) | (y > H - lomo[None])
    psi = aire.corriente(so, onda=.02)
    th = aire.rumbo(psi)
    q = np.clip(psi / psi.max(), 0, 1)
    f1 = cv2.remap(g.fbm(3.0, 4, .16, 3.6), (x * .8).astype(F32), np.clip(q * H * .96, 0, H - 1).astype(F32), cv2.INTER_LINEAR)
    f2 = cv2.remap(g.fbm(7.0, 4, .12, 3.0), (x * .9).astype(F32), np.clip(q * H * .96, 0, H - 1).astype(F32), cv2.INTER_LINEAR)
    bo = np.exp(-cv2.distanceTransform((~so).astype(np.uint8), cv2.DIST_L2, 5) / 80)
    # dentro de la calma, el aire da vueltas flojas, y el tono las sigue
    ca = (.55 * (g.fbm(3.2, 3) - .5) * 4 + .10).astype(F32)
    f3 = _sigue(g.fbm(9, 4), ca)
    cer = np.clip(1.3 * _sigue(blur(cu.astype(F32), 62), ca, 420, igual=False), 0, 1)       # la claridad que lo rodea, deshecha en el aire
    de = .50 + .80 * (f3 - .5) + .40 * (_sigue(g.fbm(4, 3), ca) - .5) + .34 * cer - .12 * smooth(Y0 - 60, Y0 - 700, y)
    fu = .30 + 1.05 * (f1 - .5) + .95 * (f2 - .5) + .30 * bo * (y < Y0) + .16 * smooth(.45, .0, q) - .16 * smooth(700, 100, x)
    k_ = cv2.GaussianBlur(so.astype(F32), (0, 0), 9)
    l = np.clip(fu + (de - fu) * k_, 0, 1.1)
    th = np.where(so, ca, th)
    T = c_(7, 36, 46) + (c_(22, 98, 112) - c_(7, 36, 46)) * smooth(.02, .36, l)[..., None]
    T = T + (c_(92, 172, 166) - T) * smooth(.34, .66, l)[..., None]
    T = T + (c_(240, 246, 232) - T) * smooth(.64, 1.0, l)[..., None]
    r, _ = rio.pinta(g, np.clip(T, 0, 255).astype(F32), np.zeros((H, W), np.uint8), th.astype(F32), diente(), mascara=y < Y0 + 40)
    c = r.medio()
    k = np.random.default_rng(3)
    n = len(r)
    r.nace = (49.02 + .34 * c[:, 0] / W + .05 * r.niv + k.exponential(.05, n)).astype(F32)
    r.pinta = np.full(n, .10, F32)
    r.corre = (r.corre * k.uniform(.8, 1.35, n)).astype(F32)
    # y por encima, sueltas, las hebras de todo lo que cruzó: lana, grano, sal, hielo, lona
    m = 420
    yy = (Y0 - 20) * k.random(m) ** .72
    P, cnt = aire.hebras(th, so, np.full(m, -50.0), yy, 15.0, 150)
    ok = cnt > 24
    P, cnt = P[np.repeat(ok, cnt)], cnt[ok]
    m = len(cnt)
    w = np.exp(k.uniform(np.log(3.2), np.log(15), m))
    h = rio.Rio(P, cnt, w, np.clip(COLORES[k.integers(0, 8, m)] + k.normal(0, 9, (m, 3)), 0, 255), k.integers(0, 2 ** 31, m), 5, k.uniform(520, 1500, m), seco=.5, corre=k.uniform(1.5, 2.9, m), nace=49.35 + k.uniform(0, .5, m), pinta=.35,
                brinco=18, lleno=k.uniform(.10, .26, m))
    # el suelo: placas de nieve y piedra que pasan bajo los pies
    n = 5200
    pro = k.random(n) ** 1.05                                # 0, en la línea; 1, abajo del todo
    pro = np.sort(pro)
    wx = k.uniform(0, 3000, n)
    lar = np.exp(k.uniform(np.log(60), np.log(260), n)) * (.6 + 1.1 * pro)
    s = np.linspace(-.5, .5, 7)[None]
    X = wx[:, None] + s * lar[:, None]
    Y = Y0 - 3 + 285 * pro[:, None] + 5 * np.sin(X / 83 + wx[:, None]) * (.3 + pro[:, None]) + 22 * (s ** 2) * k.normal(0, .5, (n, 1))
    ru = .5 + .5 * np.sin(wx / 3000 * 2 * np.pi * 5 + 3 * pro) * np.cos(wx / 3000 * 2 * np.pi * 11 + 9 * pro)
    e = ru + k.normal(0, .22, n)
    c = np.where((e < .30)[:, None], c_(58, 62, 62) + k.normal(0, 9, (n, 1)), np.where((e < .55)[:, None], c_(112, 158, 156), c_(222, 234, 222)) + k.normal(0, 10, (n, 1)))
    su = dict(X=X.astype(F32), Y=Y.astype(F32), pro=pro.astype(F32), w=((8 + 34 * pro) * k.uniform(.55, 1.3, n)).astype(F32), c=np.clip(c, 0, 255).astype(F32), sem=k.integers(0, 2 ** 31, n), x=wx)
    # la nieve que corre a ras de suelo, por delante
    n = 190
    x = np.linspace(-700, W + 700, 24)[None]
    y0 = Y0 - 210 * k.random(n) ** 2.3 + 86 * k.random(n) * (k.random(n) < .6)
    Y = y0[:, None] + (8 + .05 * (Y0 - y0[:, None])) * np.sin(x / k.uniform(130, 420, n)[:, None] + 6.3 * k.random((n, 1)))
    T_ = k.uniform(600, 1900, n)
    ra = rio.Rio(np.stack([np.broadcast_to(x, Y.shape), Y], -1).reshape(-1, 2), np.full(n, 24), np.exp(k.uniform(np.log(1.6), np.log(9), n)), c_(232, 242, 232) + k.normal(0, 7, (n, 3)), k.integers(0, 2 ** 31, n), 6, T_, seco=.86,
                 corre=k.uniform(2.6, 4.6, n), nace=49.7 + k.uniform(0, .5, n), pinta=.3, brinco=26, lleno=k.uniform(.14, .34, n))
    o = dict(r=r, h=h, suelo=su, ras=ra, vuelo=None)
    o['vuelo'], o['vuela'] = _vuelo(A)
    return o


def _vuelo(A):
    """del Pasang que da calor al Pasang que anda: las mismas pinceladas"""
    e = una_vez('e_tienda', TI._hace)
    r = e['tres']['r']
    s, O = TI.camara(49.2)
    P = ((r.P - O) * s).astype(F32)
    v = np.nonzero(TI.de_pasang(e))[0]
    b = A.F[A.cual(LLEGA)]['r']
    Q = np.stack([X0 + E * (b.P[:, 0] - A.x0()), Y0 + E * (b.P[:, 1] - A.pie)], 1).astype(F32)
    g = np.random.default_rng(4)
    n = min(len(v), len(b), 5200)
    ia, ib = np.sort(v[g.permutation(len(v))[:n]]), np.arange(len(b))[:n]
    a, B = fichas(r, P, s)[ia], fichas(b, Q, E)[ib]
    # de arriba abajo y, dentro de cada franja, de izquierda a derecha: la cara va a la cara y las manos a las manos
    ka = np.lexsort((a[:, 0], np.floor(a[:, 1] / 60)))
    kb = np.lexsort((B[:, 0], np.floor(B[:, 1] / 60)))
    a, ia, B, ib = a[ka], ia[ka], B[kb], ib[kb]
    t0 = 49.22 + .30 * g.random(n) + .12 * (a[:, 0] - a[:, 0].min()) / 500
    t1 = 49.80 + .30 * ib / n + .10 * g.random(n)
    vu = np.full(len(r), 1e9, F32)
    vu[v] = 49.24 + .42 * g.random(len(v))
    vu[ia] = t0
    ca = e['tres']['calida'][ia]
    return Vuelo(a, B, ca, b.col[ib], t0, t1, .22, 6), vu


_A = {}


def _todo():
    if 'A' not in _A:
        e = una_vez('e_vuelta', _hace)
        una_vez('e_tienda', TI._hace)['vuela'] = e['vuela']
        _A['A'], _A['H'] = Andante(1.0), SA.Hito()
    return una_vez('e_vuelta', _hace)


def _mueve(P, t):
    """todo lo que toca el suelo sigue la cuesta; el cielo, no"""
    k = np.clip(P[:, 1] / Y0, 0, 1) ** 1.6
    return np.stack([P[:, 0], P[:, 1] + k * suelo(P[:, 0], t)], 1).astype(F32)


def fondo(C, t):
    """la corriente, la cuesta y el hito. Va debajo de lo que queda de la tienda"""
    if not 49.0 < t < SALE + 1.0:
        return C
    e = _todo()
    xb = hito_x(t) - 30 if t > 50.6 else -400.0
    cam = lambda x: 1.05 * viento(x) + .55 * np.vectorize(anda)(x) if np.ndim(x) else 1.05 * viento(x) + .55 * float(anda(x))
    le = float(suave(49.6, 50.1, t)) * (1 - float(suave(56.9, 57.4, t)))
    ap = lambda d: aparta(d, (80, 90, 800, 262), c_(56, 34, 20) if xb < 420 else c_(8, 44, 54), .80 * le, 130.0)
    tap = lambda d, rr: ap(lado(d, xb, 150.0, .90))
    corre(C, e['r'], t, _mueve(e['r'].P, t), vi=cam, tapa=tap)
    corre(C, e['h'], t, _mueve(e['h'].P, t), vi=cam, tapa=lambda d, rr: ap(d))
    if t > 49.4:
        s = e['suelo']
        d = float(anda(t))
        x = s['x'] + d * (1 + 1.1 * s['pro'])
        dx = np.floor((x + 540) / 3000) * -3000 + (x - s['x']) - 540 + 540
        X = s['X'] + dx[:, None]
        ok = (X.max(1) > -30) & (X.min(1) < W + 30)
        g = np.clip((t - 49.42 - .5 * X.mean(1) / W - .1 * s['pro']) / .12, 0, 1)
        Y = s['Y'] + suelo(X, t)
        q = trazos(np.stack([X, Y], -1)[ok], s['w'][ok], s['w'][ok] * .9, s['c'][ok] * .92, s['c'][ok], s['sem'][ok], .42)
        # el fondo del suelo, para que nunca falte
        b = np.linspace(-60, W + 60, 12)[None] * np.ones((22, 1))
        yb = Y0 + 4 + np.arange(22)[:, None] * 13 + suelo(b, t)
        bb = trazos(np.stack([b, yb], -1), 22.0, 22.0, c_(64, 104, 108), c_(64, 104, 108), np.arange(22) + 3, .2)
        pon(C, lado(crece(bb, np.full(22, np.clip((t - 49.4) / .5, 0, 1))), xb, 90, .85))
        pon(C, lado(crece(q, g[ok]), xb, 90.0, .85))
    X = hito_x(t)
    if -400 < X < W + 400 and t > 50.6:
        h = _A['H']
        P = np.stack([X + h.P[..., 0] * PM, Y0 + 14 + suelo(X, t) - h.P[..., 1] * PM], -1)
        m = P[:, 1, 0] > X + 8 * np.sin(h.P[:, 1, 1] * 9)
        c = np.where(m[:, None], calido(h.c, .62), h.c)
        pon(C, trazos(P, h.w * PM, h.w * PM * .9, c, c, h.sem, .38))
    return C


def pasos(C, t, xb):
    """la nieve que levanta cada paso"""
    P, w, sem = [], [], []
    for k in range(int(np.floor(2 * (t - .5))), int(np.floor(2 * t)) + 1):
        u = t - k * .5
        if k * .5 < LLEGA or not 0 < u < .55:
            continue
        g = np.random.default_rng(900 + k)
        n = 26
        vx, vy = g.uniform(260, 1050, n), g.uniform(-420, -60, n)
        x = X0 - 90 + g.normal(0, 34, n) + anda(t) - anda(k * .5)
        f = lambda v: np.stack([x + vx * v, Y0 - 4 + vy * v + 700 * v * v], -1)
        P.append(np.stack([f(max(u - .07 * j / 3, 0)) for j in range(4)], 1))
        w.append(g.uniform(2, 9, n) * (1 - u / .55) ** .6)
        sem.append(g.integers(0, 2 ** 31, n))
    if P:
        P = np.concatenate(P)
        P[..., 1] += suelo(P[..., 0], t)
        w = np.concatenate(w)
        pon(C, lado(trazos(P, w, w * .5, c_(236, 244, 234), c_(236, 244, 234), np.concatenate(sem), .5), xb, 60, .6))
    return C


def pinta(C, t):
    if not 49.0 < t < SALE + 1.0:
        return C
    e = _todo()
    xb = hito_x(t) - 30 if t > 50.6 else -400.0
    if t < 50.4:
        e['vuelo'].pinta(C, t)
    if t > 49.8:
        tn = lambda c, I: frio(c, .16) if xb > X0 else c
        if t < 56.98:
          _A['A'].pon(C, max(t, LLEGA), X0, Y0, E, ciclo=1.0, pinta=float(np.clip((t - 49.82) / .34, 0, 1)), tono=tn)
        if t < 57.0:
            pasos(C, t, xb)
        corre(C, e['ras'], t, _mueve(e['ras'].P, t), vi=lambda x: 1.0 * viento(x) + 260 * np.asarray(x), tapa=lambda d, rr: lado(d, xb, 60, .5))
    return C
