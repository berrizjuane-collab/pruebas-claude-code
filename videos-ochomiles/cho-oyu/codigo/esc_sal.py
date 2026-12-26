"""9–19,5 s · Cruza la sal, y de vuelta el grano. Los yaks están hechos de pelo pintado; el hito del paso es la frontera: a un lado todo es turquesa y sal, al otro
ámbar y musgo, y cada pincelada cambia de color al cruzarlo."""
import cv2
import numpy as np

import monte as MT
import relieve as R
import rio
from taller import *
from yak import Yak

HOR, ALTO = 585.0, .93                                      # el horizonte y la altura del ojo
W2 = 2320
VISTA = dict(ojo=(86.580, 28.120, 5782), acimut=112.0, alza=5.4, hfov=71.9)
piso = lambda s: HOR + ALTO * s                             # dónde pisa lo que mide s px por metro
AVANZA = .633                                               # m/s de un yak

#          la cámara va con la sal; en el hito se para, y vuelve un poco con el grano
_ritmo = [(8.2, 2.4), (9.0, 1.25), (9.8, 1.0), (12.9, 1.0), (14.7, .05), (16.4, -.42), (21, -.42)]
_tt = np.arange(8.0, 21.5, 1 / 120)
_vv = AVANZA * np.interp(_tt, *np.array(_ritmo).T)
_xx = np.concatenate([[0], np.cumsum(_vv[1:] + _vv[:-1]) / 240])
camina = lambda t: float(np.interp(t, _tt, _xx))
pone = lambda t, t0, X0, s, v=AVANZA: W / 2 + s * ((X0 - W / 2) / s + camina(t0) + v * (t - t0) - camina(t))       # quien a la hora t0 está en X0 y anda a v


def _fondo():
    a = np.radians(VISTA['acimut'])
    lo, la, z = VISTA['ojo']
    x, y = R.utm(lo, la)
    mi = R.geo(x + 8000 * np.sin(a), y + 8000 * np.cos(a))
    v = MT.S.Vista(W2, H, VISTA['ojo'], (*mi, z + 8000 * np.tan(np.radians(VISTA['alza']))), VISTA['hfov'], desv=(0, -.045))
    q = MT.pinta_monte(v, az=250, el=26)
    y_ = np.arange(H, dtype=F32)[:, None]
    m = np.broadcast_to(y_ < HOR + 70, (H, W2)).copy()
    g = Ctx(W2, H, 13)
    d = np.hstack([diente(), diente()[:, ::-1]])[:, :W2]
    th = orientacion(g, q['T'], q['reg'], q['rumbo'], np.where(q['cielo'], 3.0, 1.0).astype(F32))
    g.U = U
    d = np.ascontiguousarray(d)
    ce = q['cielo']
    b, _ = rio.pinta(g, q['T'], q['reg'], th, d, mascara=m & ~ce)
    # el cielo sigue por detrás de los montes: cuando se muevan, no puede quedar hueco
    k = cv2.distanceTransformWithLabels((~ce).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(ce)
    lut = np.zeros(k[1].max() + 1, np.int64)
    lut[k[1][ys, xs]] = np.arange(len(ys))
    i = lut[k[1]]
    Tc, tc = q['T'][ys[i], xs[i]], np.where(ce, th, -.05).astype(F32)
    a, _ = rio.pinta(g, Tc.astype(F32), np.zeros_like(q['reg']), tc, d, mascara=m & (k[0] < 230))
    r = rio.junta(a, b)
    ci = np.arange(len(r)) < len(a)
    me = r.medio()
    n = len(r)
    k = np.random.default_rng(6)
    fr = np.interp(me[:, 1], np.linspace(0, H, 50), k.random(50))
    r.nace = (8.30 + .55 * me[:, 0] / W2 + .45 * fr + .08 * r.niv + k.exponential(.12, n) + .20 * ~ci).astype(F32)
    r.pinta = np.full(n, .20, F32)
    cv2.imwrite(CA + 'sal_T.jpg', q['T'][..., ::-1])
    return dict(r=r, cielo=ci)


class Suelo:
    """la nieve y la sal del paso, pincelada a pincelada, puestas en el suelo de verdad: lo de cerca pasa deprisa y lo de lejos, despacio"""

    def __init__(self, n=7000, seed=3, x1=10.0):
        g = np.random.default_rng(seed)
        s = np.exp(np.log(9) + np.log(680 / 9) * g.random(n) ** .92)
        s = np.sort(s)
        X = g.uniform(-1150 / s - 1.5, 1150 / s + x1)
        a = np.sin(1.3 * X + 2.1 * np.sin(.31 * X + 60 / s)) + np.sin(.47 * X - 90 / s + 1) + .8 * np.sin(3.7 * X + 200 / s)
        luz = np.clip(.62 + .17 * a + .22 * g.normal(0, 1, n), 0, 1)
        c = c_(70, 138, 146) + (c_(236, 242, 226) - c_(70, 138, 146)) * luz[:, None] ** .8
        # la senda: pisada, gris y ocre, por donde van todos
        se = np.exp(-((np.log(s) - np.log(400)) / .10) ** 2) + .8 * np.exp(-((np.log(s) - np.log(212)) / .09) ** 2)
        pi = (se * (.45 + .3 * a) + .10 * (a > 1.3) + .3 * g.random(n) * se > .45)
        c[pi] = c_(74, 78, 74) + (c_(158, 146, 118) - c_(74, 78, 74)) * g.random((pi.sum(), 1)) ** 1.4
        self.s, self.X, self.pi = s, X, pi
        self.L = np.where(pi, g.uniform(.12, .5, n), g.uniform(.45, 1.7, n)) * s + 26
        self.w = np.where(pi, g.uniform(.020, .055, n), g.uniform(.022, .070, n)) * s + 2.6
        self.c = np.clip(c + g.normal(0, 6, (n, 3)), 0, 255).astype(F32)
        self.ca = calido(self.c, .55)
        self.y = g.normal(0, .010, n) * s
        self.q = g.uniform(-.05, .05, n)
        self.sem = g.integers(0, 2 ** 31, n).astype(np.uint32)
        self.f = g.random(n)
        # la mano de fondo: brochazos anchos que tapan el hueco entre pincelada y pincelada
        y = HOR + 8 + (H + 20 - HOR) * np.linspace(0, 1, 26) ** 1.35
        y = np.repeat(y, 7)
        x = np.tile(np.linspace(-150, W + 150, 7), 26) + g.normal(0, 60, len(y))
        an = 14 + 62 * ((y - HOR) / 500)
        kx = np.linspace(-.5, .5, 4)[None]
        self.bP = np.stack([x[:, None] + kx * 520, y[:, None] + g.normal(0, 3, (len(y), 4))], -1)
        self.bw, self.bs = an, g.integers(0, 2 ** 31, len(y)).astype(np.uint32)
        self.bc = c_(118, 172, 170) + g.normal(0, 12, (len(y), 1)) + g.normal(0, 5, (len(y), 3))

    def base(self, t, nace, xb):
        x = self.bP[:, 1, 0]
        g = (t - nace - .5 * np.clip(x / W, 0, 1)) / .25
        ca = x + ((self.bs >> 5) % 200 - 100.0) > xb
        c = np.where(ca[:, None], calido(self.bc, .6), self.bc)
        return crece(trazos(self.bP, self.bw, self.bw * .9, c, c, self.bs, .35), np.clip(g, 0, 1))

    def en(self, t, Xc, nace, xb):
        x = W / 2 + (self.X - Xc) * self.s
        ok = (x > -self.L) & (x < W + self.L)
        g = np.clip((t - nace - .55 * np.clip(x / W, -.2, 1.2) - .30 * self.f - .25 * np.log(self.s / 9) / 4.3) / .22, 0, 1)
        ok &= g > 0
        i = np.nonzero(ok)[0]
        k = np.linspace(-.5, .5, 4)[None]
        X = x[i, None] + k * self.L[i, None]
        Y = (piso(self.s) + self.y)[i, None] + self.q[i, None] * k * self.L[i, None] + 2.0 * np.sin(X / 60 + self.f[i, None] * 9) * np.minimum(self.s[i, None] / 200, 1)
        ca = (x[i] + (self.f[i] - .5) * 90) > xb
        c = np.where(ca[:, None], self.ca[i], self.c[i])
        q = trazos(np.stack([X, Y], -1), self.w[i], self.w[i] * .8, c, c, self.sem[i], .55)
        return crece(q, g[i])


class Hito:
    """el montón de piedras del paso: una la puso cada uno de los que cruzaron"""

    def __init__(self, seed=5):
        g = np.random.default_rng(seed)
        P, W0, C0, B = [], [], [], []
        fi = [(0.0, 7, .60), (.18, 7, .54), (.36, 6, .47), (.54, 5, .40), (.71, 5, .33), (.88, 4, .26), (1.04, 3, .20), (1.19, 3, .14), (1.33, 2, .09), (1.46, 1, .02)]
        for y0, n, an in fi:
            for j in g.permutation(n):
                x = (j - (n - 1) / 2) / max(n, 1) * 2 * an + g.normal(0, .02)
                rx, ry = g.uniform(.070, .150), g.uniform(.070, .115)
                y = y0 + ry * .8 + g.normal(0, .030)
                ba = np.array([(96, 100, 100), (124, 112, 92), (82, 84, 96), (136, 128, 110)], F32)[g.integers(0, 4)]
                gi = g.normal(0, .20)
                u = np.linspace(-1, 1, 4)
                P.append(np.stack([x + u * rx * .97, y - .1 * ry + .0 * u], -1))                       # la junta, en sombra
                W0.append(ry * 1.95)
                C0.append(c_(46, 50, 52))
                for v in np.linspace(-.82, .86, 7):
                    m = np.sqrt(max(0, 1 - abs(v) ** 2.6))
                    u = np.linspace(-1, 1, 4) * m * g.uniform(.86, 1.0)
                    X, Y = u * rx, (v + .10 * (1 - u ** 2)) * ry
                    P.append(np.stack([x + X * np.cos(gi) - Y * np.sin(gi), y + X * np.sin(gi) + Y * np.cos(gi)], -1))
                    lz = .30 + .78 * (v + .82) / 1.68 + g.normal(0, .07)
                    W0.append(ry * .42)
                    C0.append(ba * lz * 1.25 if v < .80 or g.random() < .45 else c_(226, 236, 226))
        self.P, self.w, self.c = np.array(P), np.array(W0), np.clip(np.array(C0), 0, 255)
        self.sem = g.integers(0, 2 ** 31, len(P)).astype(np.uint32)

    def en(self, s, X, g=1.0):
        P = np.stack([X + self.P[..., 0] * s, piso(s) + 3 - self.P[..., 1] * s], -1)
        # la piedra también cambia de lado, justo por la mitad
        m = P[:, 1, 0] > X + 8 * np.sin(self.P[:, 1, 1] * 9)
        c = np.where(m[:, None], calido(self.c, .62), self.c)
        q = trazos(P, self.w * s, self.w * s * .9, c, c, self.sem, .38)
        return q if g >= 1 else crece(q, np.clip((g * 1.3 - np.arange(len(P)) / len(P)) / .3, 0, 1))


def _hace():
    e = _fondo()
    g = np.random.default_rng(9)
    n = 150
    y = np.where(np.arange(n) < 96, HOR + 6 + 250 * g.random(n) ** 1.6, 880 + 230 * g.random(n))
    x = np.linspace(-500, W + 500, 26)[None]
    Y = y[:, None] + 9 * np.sin(x / g.uniform(160, 420, n)[:, None] + g.random(n)[:, None] * 6.3) * ((y - HOR) / 300)[:, None].clip(.2, 1.3)
    P = np.stack([np.broadcast_to(x, Y.shape), Y], -1)
    T = g.uniform(700, 2000, n)
    e['cerca'] = y > 860
    e['nieve'] = rio.Rio(P.reshape(-1, 2), np.full(n, 26), 1.6 + 9 * ((y - HOR) / 500).clip(0, 1.3) * g.uniform(.5, 1.3, n), c_(226, 240, 230) + g.normal(0, 8, (n, 3)), g.integers(0, 2 ** 31, n), 6, T, seco=.92,
                         corre=(1.2 + 3.2 * ((y - HOR) / 500).clip(0, 1.2)) * g.uniform(.8, 1.25, n), nace=8.7 + g.uniform(0, .8, n), pinta=.5, brinco=8, lleno=g.uniform(.05, .17, n))
    return e


_O = {}


def _cosas():
    if not _O:
        _O.update(suelo=Suelo(), hito=Hito(), a=Yak(3, 'negro', 'sal'), b=Yak(8, 'pio', 'sal'), c=Yak(12, 'rubio', 'casa', 2400), d=Yak(15, 'negro', 'sal', 2200), e=Yak(21, 'pardo', 'sal', 2200),
                  g1=Yak(31, 'pardo', 'grano', 2400), g2=Yak(33, 'negro', 'grano', 2300), g3=Yak(35, 'pio', 'grano', 2300), lejos=[Yak(40 + k, p, c, 700, 1.9) for k, (p, c) in enumerate(
                      (('negro', 'sal'), ('pardo', 'sal'), ('negro', 'casa'), ('pio', 'sal'), ('rubio', 'sal'), ('negro', 'sal'), ('pardo', 'casa')))], gran=Yak(50, 'pardo', None, 6200, .70, 5))
    return _O


ESCALA_HITO = 372.0
hito_x = lambda t: pone(t, 10.35, 2010, ESCALA_HITO, 0.0)


def pinta(C, t):
    if not 8.4 < t < 20.6:
        return C
    e, o = una_vez('e_sal', _hace), _cosas()
    Xc, xb = float(camina(t)), float(hito_x(t))
    r = e['r']
    dx = -np.where(e['cielo'], 22.0, 47.0) * (Xc - camina(9.0)) - 90
    P = r.P + np.stack([por_punto(r, dx), por_punto(r, dx) * 0], 1)
    ka = .74 * float(suave(10.3, 11.1, t) * (1 - suave(14.3, 15.0, t)))              # detrás de la frase, el cuadro baja la voz
    corre(C, r, t, P.astype(F32), tapa=lambda q, _: aparta(lado(q, xb), (96, 214, 740, 330), c_(20, 92, 104), ka, 120.0))
    pon(C, o['suelo'].base(t, 8.35, xb))
    pon(C, o['suelo'].en(t, Xc, 8.38, xb))
    luz = (-.30, .80, .52)
    tono = lambda m, c: np.where(((m[:, 0] + 26 * np.sin(m[:, 1] / 17.0)) > xb)[:, None], calido(c * 1.04, .42), frio(c, .16))

    def yak(y, s, X, desf=0.0, espejo=1, nace=-9.0, dur=1.25, giro=.30, **k):
        g = (t - nace) / dur
        if g <= 0 or not -1.7 * s < X < W + 1.7 * s:
            return
        pon(C, y.en(t, s, X, piso(s), espejo=espejo, giro=giro, luz=luz, pinta=min(g, 1.0), tono=tono, viento=.35, desf=desf, **k))
    # la fila del horizonte: tan lejos que apenas son motas
    for k, y in enumerate(o['lejos']):
        yak(y, 86.0, pone(t, 9.0, 330 + 236 * k + 30 * np.sin(k * 2.1), 86.0), k * .37, nace=9.1 + .14 * k, dur=.6)
    # la segunda fila hacia el sur
    for k, (y, d) in enumerate(((o['c'], 0), (o['d'], 1), (o['e'], 2))):
        yak(y, 236.0, pone(t, 9.0, 1420 - 800 * d, 236.0, .70), .31 * k + .1, nace=9.25 + .25 * d)
    # los que vuelven con el grano
    for k, (y, d) in enumerate(((o['g1'], 0), (o['g2'], 1), (o['g3'], 2))):
        yak(y, 300.0, pone(t, 15.6, 1290 + 830 * d, 300.0, -.80), .23 * k, -1)
    if t > 10.0:
        pon(C, o['hito'].en(ESCALA_HITO, xb))
    corre(C, e['nieve'], t, quien=~e['cerca'], tapa=lambda q, _: lado(q, xb, k=.45))
    yak(o['a'], 415.0, pone(t, 9.0, 720, 415.0, .74), 0.0, nace=9.05, dur=1.5)
    corre(C, e['nieve'], t, quien=e['cerca'], tapa=lambda q, _: lado(q, xb, k=.45))
    # el que pasa pegado a nosotros: su lomo acaba siendo la cresta
    if t > 17.2:
        k = float(suave(17.75, 19.45, t))
        s = 800.0 * (1560.0 / 800.0) ** k                                         # viene en diagonal hacia nosotros
        X = -1560 + 2640 * float(suave(17.0, 19.75, t))
        g = o['gran'].en(t, s, X, 560 + 36 * k + 1.464 * s, giro=.10, luz=(.25, .85, .45), tono=lambda m, c: calido(c, .30 + .35 * float(suave(18.6, 19.6, t))), viento=.35, desf=.2,
                       cabeza=.27 - .16 * float(suave(18.1, 18.9, t)))                    # alza la cabeza al pasar
        pon(C, g)
    return C
