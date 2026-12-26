"""19,5–36 s · Cruza un pueblo, y luego alguien que no pudo. Un solo lienzo muy alto: arriba, la cresta por la que asoman las familias; la misma ladera, vista
desde abajo, es la barrera de hielo de 1952. La cámara también intenta subirla, y también se da la vuelta."""
import cv2
import numpy as np

import aire
import rio
from gentes import Andante, figura, tinte
from taller import *

ALTO = 3300
BAJA = 2220.0                                              # de la cresta al pie del muro


def cresta(x):
    x = np.asarray(x, float)
    return 792 - 150 * smooth(500, 1850, x) + 26 * np.sin(x / 210 + .7) + 11 * np.sin(x / 77) + 5 * np.sin(x / 31 + 2)


def _cielo():
    y, x = np.mgrid[0:H, 0:W].astype(F32)
    g = Ctx(W, H, 31)
    solido = y > cresta(x)
    psi = aire.corriente(solido, onda=.03)
    q = np.clip(psi / psi.max(), 0, 1)
    f = cv2.remap(g.fbm(2.4, 4, .22, 3.2), x, np.clip(q * H * .96, 0, H - 1).astype(F32), cv2.INTER_LINEAR)
    sol = np.exp(-(((x - 1480) / 760) ** 2 + ((y - 640) / 330) ** 2))
    e = np.clip(1.02 * (1 - q) ** 1.5 * (.42 + .58 * smooth(300, 1500, x)) + .55 * sol + .42 * (f - .5), 0, 1.1)
    T = ((c_(58, 24, 26) + (c_(146, 60, 34) - c_(58, 24, 26)) * smooth(.0, .38, e)[..., None]))
    T = T + (c_(224, 134, 58) - T) * smooth(.34, .70, e)[..., None]
    T = T + (c_(252, 218, 148) - T) * smooth(.66, 1.02, e)[..., None]
    # y una hebra turquesa: del otro lado sigue estando el Tíbet
    T = T + (c_(74, 142, 134) - T) * (.55 * smooth(.60, .74, g.fbm(3.1, 3, .2, 3.0)) * smooth(.9, .3, e))[..., None]
    th = orientacion(g, T.astype(F32), np.zeros((H, W), np.uint8), aire.rumbo(psi), np.full((H, W), 3.0, F32))
    r, _ = rio.pinta(g, np.clip(T, 0, 255).astype(F32), np.zeros((H, W), np.uint8), th, diente(), mascara=y < cresta(x) + 90)
    m = r.medio()
    k = np.random.default_rng(3)
    n = len(r)
    fr = np.interp(m[:, 1], np.linspace(0, H, 44), k.random(44))
    r.nace = (19.02 + .52 * (m[:, 0] / W) + .30 * fr + .07 * r.niv + k.exponential(.10, n)).astype(F32)
    r.pinta = np.full(n, .22, F32)
    return r


def _muro():
    """la ladera y la barrera: 1920 × 3300. Primero tierra ocre que cuelga como el pelo del yak; más abajo, hielo acanalado"""
    g = Ctx(W, ALTO, 41)
    y, x = np.mgrid[0:ALTO, 0:W].astype(F32)
    yc = cresta(x).astype(F32)
    d = y - yc
    on = 40 * (g.fbm(5, 3) - .5) * 2
    # la ladera
    f1, f2 = g.fbm(26, 3, 3.6, .42), g.fbm(7, 4, 1.3, .8)
    l = np.clip(.46 + 1.05 * (f1 - .5) + .95 * (f2 - .5) - .16 * smooth(0, 700, d) + .34 * np.exp(-np.clip(d, 0, 999) / 26), 0, 1.1)
    L = c_(44, 24, 20) + (c_(150, 76, 40) - c_(44, 24, 20)) * smooth(.05, .55, l)[..., None]
    L = L + (c_(232, 166, 88) - L) * smooth(.52, 1.0, l)[..., None]
    L = L * (.82 + .30 * smooth(100, 1500, x))[..., None]
    # el hielo: canales verticales de anchos distintos, balcones, y grietas donde el azul se hace hondo
    u = x + 46 * (g.fbm(3, 3, 1.0, .35) - .5) * 2 + on
    r_ = np.random.default_rng(8)
    ca = np.zeros_like(x)
    for lam, a in ((330, .50), (171, .34), (83, .27), (39, .16)):
        ph = r_.random() * 6.3
        s = np.sin(u / lam * 2 * np.pi + ph + 1.4 * np.sin(y / (lam * 5.2) + ph))
        ca += a * (1 - 2 * np.abs(s) ** 1.3)
    # los seracs: pisos rotos en bloques; cada bloque tiene su altura, una visera de nieve y su sombra debajo
    bal, tapa_ = np.zeros_like(x), np.zeros_like(x)
    xu = x[0]
    for y0, h, amp in ((1290, 40, 40), (1560, 52, 84), (1860, 38, 70), (2170, 62, 110), (2520, 44, 80), (2800, 36, 60)):
        cor = np.cumsum(r_.uniform(58, 250, 40)) - 120
        al, inc = r_.normal(0, amp, 41), r_.normal(0, .10, 41)
        i = np.searchsorted(cor, xu)
        c0 = np.r_[-120, cor][i]
        e1 = y0 + al[i] + inc[i] * (xu - c0) + 9 * np.sin(xu / 23 + y0) + 5 * np.sin(xu / 9.0 + i)
        e1 = cv2.GaussianBlur(e1.astype(F32)[None], (0, 0), 1.6)[0]
        e = y - e1[None]
        largo_ = np.interp(xu, np.arange(0, W + 60, 24), r_.uniform(.5, 1.9, len(np.arange(0, W + 60, 24))))[None]
        bal -= 1.15 * np.exp(-np.clip(e, 0, 999) / (h * largo_)) * (e >= 0)
        tapa_ = np.maximum(tapa_, np.exp(-(np.clip(-e, 0, 999) / (13 + 9 * largo_)) ** 2) * (e < 0))
        # la junta entre bloque y bloque: una grieta que baja
        for k_, xc in enumerate(cor):
            if 0 < xc < W:
                pr = r_.uniform(60, 330)
                bal -= .75 * np.exp(-((x - xc - 14 * np.sin(y / 70 + k_)) / 7.0) ** 2) * (e > 0) * np.exp(-np.clip(e, 0, 999) / pr)
    lz = np.clip(.50 + .25 * ca + .40 * bal + .62 * tapa_ + .50 * (g.fbm(9, 4, 2.2, .7) - .5) + .30 * (g.fbm(3, 3) - .5) - .17 * smooth(900, 80, x) - .10 * smooth(1500, 1920, x), 0, 1.1)
    I = c_(8, 44, 62) + (c_(40, 122, 138) - c_(8, 44, 62)) * smooth(.04, .40, lz)[..., None]
    I = I + (c_(142, 202, 194) - I) * smooth(.36, .68, lz)[..., None]
    I = I + (c_(238, 244, 228) - I) * smooth(.66, 1.0, lz)[..., None]
    gr = smooth(.80, .90, 1 - np.abs(2 * g.fbm(5, 3, 1.5, .30) - 1)) * smooth(1200, 1500, y)
    I = I + (c_(6, 32, 52) - I) * (.80 * gr)[..., None]
    k = smooth(1010, 1290, y + 190 * (g.fbm(6, 3, .7, 2.2) - .5) * 2)
    T = L + (I - L) * k[..., None]
    # el pie: nieve amontonada, en sombra azul
    yp = 3110 + 26 * np.sin(x / 330 + 1) + 12 * np.sin(x / 90)
    p = smooth(-10, 14, y - yp)
    a = np.clip(.60 + .9 * (g.fbm(7, 4, .35, 1.6) - .5) + .0006 * (x - 700), 0, 1)
    N = c_(70, 142, 152) + (c_(228, 240, 228) - c_(70, 142, 152)) * a[..., None]
    T = T + (N - T) * p[..., None]
    cae = np.arctan2(1.0, .16 * np.sin(x / 300 + 1) + .30 * smooth(300, 0, d) - .05)
    th = np.where(p > .5, .06 * np.sin(x / 200), np.where(tapa_ > .45, .06 * np.sin(x / 90), cae)).astype(F32)
    reg = np.where(p > .5, 5, np.where(k > .5, 2, 3)).astype(np.uint8)
    di = np.vstack([diente()] * 4)[:ALTO]
    g.U = U
    m = y > yc
    r, _ = rio.pinta(g, np.clip(T, 0, 255).astype(F32), reg, th, np.ascontiguousarray(di), mascara=m)
    c = r.medio()
    n = len(r)
    h = np.random.default_rng(12)
    dd = c[:, 1] - cresta(c[:, 0])
    # la ladera nace encima del lomo del yak, colgando de la cresta; el muro ya estaba allí cuando llega la cámara: se pinta mientras se baja
    r.nace = np.where(c[:, 1] < 1250, 19.12 + .50 * (c[:, 0] / W) + .00022 * dd + .07 * r.niv + h.exponential(.10, n), 28.02 + .00024 * (c[:, 1] - 1250) + .05 * r.niv + h.exponential(.09, n)).astype(F32)
    r.pinta = np.full(n, .16, F32)
    r.corre = (r.corre * np.where(c[:, 1] < 1250, .16, .10)).astype(F32)
    return r


#        quién, x, cuánto asoma (px de figura bajo la cresta), escala, espejo, hora, tinte
GENTE = [
    # el fondo de la fila: los que ya eran un pueblo
    *[(q, x, .36, .37, e, 24.0 + .13 * k, c) for k, (q, x, e, c) in enumerate((('carga', 1015, 1, 0), ('guia', 905, -1, 1), ('moza', 800, 1, 2), ('abuelo', 700, -1, 3), ('madre', 1100, -1, 1), ('carga', 590, -1, 2), ('guia', 480, 1, 3), ('nina', 645, 1, 0),
                                                                          ('moza', 380, -1, 1), ('carga', 290, 1, 3), ('abuelo', 205, 1, 2), ('madre', 120, 1, 0), ('nina', 335, -1, 3), ('guia', 40, -1, 2)))],
    ('abuelo', 1130, .50, .56, 1, 22.75, None), ('carga', 1735, .50, .60, 1, 20.1, None),
    ('moza', 1850, .56, .80, -1, 22.5, None),
    ('guia', 1560, .58, .90, 1, 19.55, None),
    ('nina', 1395, .62, .92, 1, 21.35, None),
    ('madre', 1262, .56, .92, 1, 21.0, None),
]
TINTES = [None, {2: ((24, 34, 40), (128, 150, 146))}, {2: ((38, 26, 14), (212, 160, 84))}, {2: ((34, 14, 14), (172, 84, 60))}]


def camara(t):
    """→ y de la cámara sobre el lienzo, y escala"""
    y = BAJA * float(suave(27.75, 29.05, t))
    y -= 1040 * float(suave(29.95, 31.7, t)) * (1 - float(acel(32.72, 33.12, t, 2.4)))
    y += 26 * np.sin(max(t - 33.1, 0) * 9.0) * np.exp(-max(t - 33.1, 0) * 4.2) * (t > 33.1)         # se le van los pies al llegar abajo
    return y, 1.0 + .045 * float(np.clip((t - 19.5) / 8.4, 0, 1)) * (1 - float(suave(27.7, 28.8, t)))


_A = {}


def _arranca(mu):
    if 'a' not in _A:
        c = mu.medio()
        g = np.random.default_rng(5)
        _A['a'] = (35.72 + .42 * c[:, 0] / W + g.exponential(.10, len(mu))).astype(F32)
    return _A['a']


def sombra(C, x, y, h, sem, a=1.0):
    """la sombra de uno en la nieve: unas pinceladas secas que salen de los pies y se tumban hacia la derecha"""
    g = np.random.default_rng(sem)
    n = 11
    v = np.linspace(-1, 1, n)[:, None]
    u = np.linspace(0, 1, 7)[None]
    X = x - .13 * h + g.normal(0, .016 * h, (n, 1)) + h * (.60 - .20 * v ** 2) * g.uniform(.82, 1.12, (n, 1)) * u
    Y = y - .010 * h + .030 * h * v - .034 * h * u + .004 * h * np.sin(5 * u + 6 * g.random((n, 1)))
    w = .019 * h * g.uniform(.75, 1.25, n)
    return pon(C, crece(trazos(np.stack([X, Y], -1), w, w * .55, c_(112, 152, 162) + g.normal(0, 5, (n, 3)), c_(176, 202, 202), g.integers(0, 2 ** 31, n), .46), np.full(n, a)))


def hombres(C, t, dy, tapa):
    if 'w' not in _A:
        _A['w'] = Andante(.42, 'baja')
    q = _A['w']
    e = figura('espalda', seed=61, esc=.62, detalle=.8)
    azul, ocre = tinte({2: ((14, 26, 44), (96, 132, 164)), 3: ((26, 28, 30), (126, 122, 110))}), tinte({2: ((40, 30, 18), (206, 172, 112)), 3: ((24, 26, 28), (112, 110, 104))})
    pie = 3176 - dy
    if t < 32.9:
        r = e['r']
        x0 = .5 * (e['caja'][0] + e['caja'][2])
        P = np.stack([1330 + 1.12 * (r.P[:, 0] - x0), pie + 1.12 * (r.P[:, 1] - e['pie'][1])], 1).astype(F32)
        iz = (r.medio()[:, 0] < x0)

        def tn(d, rr):
            i = _A['q'][d['quien']]
            d = dict(d)
            for c in ('c0', 'c1'):
                d[c] = np.where(iz[i][:, None], azul(d[c], e['I'][i]), ocre(d[c], e['I'][i]))
            return d
        g = np.clip((t - 28.75) / .7, 0, 1)
        if g > 0:
            for k, (x, y) in enumerate(((1366, pie - 19), (1279, pie - 5))):
                sombra(C, x, y, 330, 52 + k, float(g))
        v = np.arange(len(r)) / len(r) < g
        ek = np.full(len(r), 1.12, F32)
        v &= a_la_vista(r, P, ek)
        i = np.nonzero(v)[0]
        if len(i):
            _A['q'] = i
            pon(C, tn(rio.tren(r.toma(i), t, None, P[np.repeat(v, r.cnt)], ek[i]), None))
    else:
        dos = ((1330, azul, .0, .74), (1468, ocre, .375, .755))
        for k, (x, _, _, es) in enumerate(dos):
            sombra(C, x - q.va(.747, 4 / 3) * (t - 33.0), pie + 6 * k, 415 * es, 61 + k)
        for k, (x, tn, de, es) in enumerate(dos):
            q.pon(C, t, x - q.va(.747, 4 / 3) * (t - 33.0), pie + 6 * k, es, tono=tn, ciclo=4 / 3, desf=de)
    return C


def pinta(C, t):
    if not 19.0 < t < 36.9:
        return C
    ci, mu = una_vez('e_cielo2', _cielo), una_vez('e_muro', _muro)
    dy, s = camara(t)
    pan = lambda r, k=1.0: zoom(r.P - (0, dy * k), s, 1500, 620)
    if dy < 1000:
        corre(C, ci, t, pan(ci), s)
        for q, x, hu, e, esp, h, tt in GENTE:
            u = t - h
            if u <= 0 or dy > 900:
                continue
            f = figura('clan_' + q, seed=71, esc=1.0 if e > .5 else .5, detalle=1.0 if e > .5 else .8, sombra=(44, 22, 18), sat=1.16)
            r = f['r']
            k = e if e > .5 else e * 2
            alto = (f['caja'][3] - f['caja'][1]) * k
            su = float(frena(0, 1.7 if e > .5 else 1.2, u, 2.4))
            fase = np.pi * (t * 1.18 + x * .013)
            paso = abs(np.sin(fase)) * 9 * (e / .9) * (1 - .55 * float(suave(26.0, 27.5, t)))
            an = np.radians(1.1 * np.sin(fase * 1.0 + .4))
            xx, yy = x + (1 - su) * 46 * esp, float(cresta(x)) + alto * (1 - hu) + (1 - su) * alto * hu * 1.05 - paso + 6
            m0 = .5 * (f['caja'][0] + f['caja'][2])
            A, B = esp * k * (r.P[:, 0] - m0), k * (r.P[:, 1] - f['caja'][3])
            P = np.stack([xx + A * np.cos(an) - B * np.sin(an), yy + A * np.sin(an) + B * np.cos(an)], 1).astype(F32)
            # mientras la cresta se pinta, de quien sube detrás solo se ve lo que ya asoma
            c = P[r.ini + r.cnt // 2]
            asoma = (c[:, 1] < cresta(c[:, 0]) + 10) | (t > 20.6)
            P = zoom(P - (0, dy), s, 1500, 620)
            tn = None if not tt else tinte(TINTES[tt])
            I = f['I']
            # de quién es cada pincelada y si le toca ya
            g = min(1.0, u / .95)
            quien = (np.arange(len(r)) / len(r) < g) & asoma
            lej = 0 if e > .5 else .34

            def tp(d, rr, I=I, tn=tn, lej=lej):
                d = dict(d)
                j = _A['i'][d['quien']]
                for c in ('c0', 'c1'):
                    if tn is not None:
                        d[c] = tn(d[c], I[j])
                    if lej:
                        d[c] = d[c] + (c_(206, 122, 62) - d[c]) * lej
                return d
            v = quien & a_la_vista(r, P, np.full(len(r), k * s, F32))
            i = np.nonzero(v)[0]
            if len(i):
                _A['i'] = i
                pon(C, tp(rio.tren(r.toma(i), t, None, P[np.repeat(v, r.cnt)], np.full(len(i), k * s, F32)), None))
    q = mu.medio()[:, 1] - dy
    v = (q > -400) & (q < H + 400)
    if t > 35.6:                                          # la tormenta arranca el muro: sus canales van a ser los pliegues de una tienda
        t0 = _arranca(mu)
        P = vendaval(mu, t, t0, (1.0, .22), 5200.0, pan(mu), tuerce=.8)
        corre(C, mu, t, P, s, quien=v & (t - t0 < .75))
    else:
        ka = .70 * float(suave(28.9, 29.5, t))                   # detrás de lo que se lee, el hielo baja la voz
        corre(C, mu, t, pan(mu), s, quien=v, tapa=lambda d, _: aparta(aparta(d, (100, 112, 800, 170), c_(12, 60, 80), ka, 70.0), (100, 200, 780, 250), c_(12, 60, 80), .5 * ka, 60.0))
    if dy > 1100 and t < 36.05:
        hombres(C, t, dy, None)
    return C
