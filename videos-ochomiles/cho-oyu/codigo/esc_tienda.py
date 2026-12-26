"""36–49,5 s · Cruza el calor. Los canales del hielo se doblan y son los pliegues de una lona; se rasga; y dentro, tres hombres. El calor no llega: pasa de un
cuerpo a otro, desde las manos, pincelada a pincelada."""
import cv2
import numpy as np

import esc_pueblo as EP
import gente as GE
import lona as LO
import rio
from taller import *

LW, LH, OX, OY = 2600, 1463, 680, 383                      # la tienda entera, y dónde caen los tres dentro de ella
S0 = W / LW
MANOS = np.array([(585 + OX, 690 + OY), (1350 + OX, 680 + OY)], F32)
ROTO1, ROTO2, CALOR, MIRA = 36.15, 38.90, 41.60, 46.70


def _di():
    d = diente()
    d = np.vstack([np.hstack([d, d[:, ::-1]]), np.hstack([d, d[:, ::-1]])[::-1]])
    return np.ascontiguousarray(d[:LH, :LW])


def _lonas():
    g = Ctx(LW, LH, 21)
    di = _di()
    ce, a, b = LO.interior(LW, LH, 0.0, 0.0), LO.interior(LW, LH, 1.0, 0.0, segundo=0.0), LO.interior(LW, LH, 1.0, 0.0)
    fo = (1190, 730)
    ca, cc = LO.interior(LW, LH, 1.0, 1.0, foco=fo), LO.interior(LW, LH, 0.0, 1.0, foco=fo)
    fr = lambda T: np.clip(T * c_(.86, .98, 1.04), 0, 255).astype(F32)
    o, C = {}, None
    k = np.random.default_rng(2)
    for n, q, m in (('cerrada', ce, None), ('uno', a, a['d'] > -34), ('dos', b, (b['d'] > -34) & (np.abs(b['d'] - a['d']) > .5))):
        T = fr(q['T'])
        th = orientacion(g, T, q['reg'], q['rumbo'], np.full((LH, LW), 2.0, F32))
        g.U = U
        r, C = rio.pinta(g, T, q['reg'], th, di, largo=4.6, mascara=m, base=C)
        c = r.medio()
        ix, iy = np.clip(c[:, 0], 0, LW - 1).astype(int), np.clip(c[:, 1], 0, LH - 1).astype(int)
        r.fria = r.col.copy()
        w = cc['T'][iy, ix] - ce['T'][iy, ix] if n == 'cerrada' else ca['T'][iy, ix] - q['T'][iy, ix]
        o[n] = r
        o[n + '_calor'] = np.clip(r.col + np.where(a['fuera'][iy, ix][:, None] & (n != 'cerrada'), 0, w), 0, 255).astype(F32)
        e = c / (LW / 1920)
        if n == 'cerrada':
            r.nace = (36.02 + .30 * c[:, 0] / LW + .085 * r.niv + k.exponential(.09, len(r))).astype(F32)
        elif n == 'uno':
            u = np.clip(((e[:, 0] - 40) * 865 + (e[:, 1] + 60) * 360) / (865 ** 2 + 360 ** 2), 0, 1)
            r.nace = (ROTO1 + .26 + .34 * u + .03 * r.niv + k.exponential(.05, len(r))).astype(F32)
        else:
            r.nace = (ROTO2 + .24 * np.clip(e[:, 1] / 420, 0, 1) + .03 * r.niv + k.exponential(.05, len(r))).astype(F32)
        r.pinta = np.full(len(r), .11, F32)
        r.corre = (r.corre * np.where(a['fuera'][iy, ix] & (n != 'cerrada'), 1.0, .16)).astype(F32)
    return o


def _ojos():
    """los ojos de Tichy, abiertos por fin: el blanco, el iris que busca a Pasang, el párpado que pesa y la sombra de debajo"""
    P, w, c = [], [], []
    for (x0, y0), (x1, y1) in (((800.0, 390.6), (822.5, 380.0)), ((860.5, 363.4), (885.0, 351.8))):
        a, b = np.array((x0, y0)), np.array((x1, y1))
        d = (b - a) / np.hypot(*(b - a))
        nn = np.array((d[1], -d[0]))                              # hacia la ceja
        f = lambda u0, u1, alto, baja=0.0: np.stack([a + (b - a) * u + nn * (alto * 4 * u * (1 - u) - baja) for u in np.linspace(u0, u1, 7)])
        ir = a + (b - a) * .36 + nn * .5
        for q, an, co in ((f(.03, .97, .8), 5.6, (206, 170, 138)), (np.stack([ir + nn * v for v in np.linspace(2.0, -2.0, 7)]), 6.4, (52, 36, 28)), (np.stack([ir + nn * v + d * .2 for v in np.linspace(1.2, -.8, 7)]), 3.0, (18, 12, 12)),
                          (f(-.06, 1.05, 4.4), 3.0, (66, 32, 22)), (f(.02, .98, 6.6), 1.8, (134, 66, 38)), (f(.05, 1.0, -2.9), 1.7, (128, 62, 40)), (np.stack([ir + nn * 1.6 - d * 1.5 + d * v for v in np.linspace(-.5, .5, 7)]), 1.5, (250, 226, 190))):
            P.append(q), w.append(an), c.append(co)
    return dict(P=np.array(P, F32) + (OX, OY), w=np.array(w, F32), c=np.array(c, F32))


def _hilos():
    """la orilla del roto: hebras sueltas y jirones que el viento sacude"""
    g = np.random.default_rng(17)
    o = []
    for se, tn in ((0.0, ROTO1), (1.0, ROTO2)):
        d = LO.roto(LW, LH, 1.0, segundo=se)
        gy, gx = np.gradient(cv2.GaussianBlur(d, (0, 0), 5))
        q = max(cv2.findContours((d > 0).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[:, 0]
        ok = (q[:, 0] > 12) & (q[:, 1] > 12)
        if se:
            ok &= LO.roto(LW, LH, 1.0, segundo=0)[q[:, 1], q[:, 0]] < -3
        q = q[ok]
        nn = np.stack([gx[q[:, 1], q[:, 0]], gy[q[:, 1], q[:, 0]]], 1)
        nn = nn / np.maximum(np.hypot(*nn.T), 1e-3)[:, None]                                  # hacia el hueco
        o.append((q.astype(F32), nn.astype(F32), tn))
    H_ = []
    for (q, nn, tn), n in zip(o, (300, 90)):
        i = g.integers(0, len(q), n)
        H_.append((q[i] - nn[i] * 7, g.lognormal(3.35, .55, n).clip(9, 120), LO.VENTO + g.normal(0, .42, n), np.full(n, tn), g.random(n), g.uniform(1.6, 4.2, n)))
    h = [np.concatenate([a[k] for a in H_]).astype(F32) for k in range(6)]
    J = []
    for (q, nn, tn), n in zip(o, (9, 4)):
        dv = nn @ np.array((np.cos(LO.VENTO), np.sin(LO.VENTO)))
        i = np.nonzero(dv > .25)[0] if tn == ROTO1 else np.arange(len(q))
        for k in range(n):
            j = i[int((k + g.uniform(.2, .8)) / n * len(i))]
            J.append(dict(p=q[j] - nn[j] * 10, t=np.array((-nn[j][1], nn[j][0])), an=g.uniform(24, 62), L=g.uniform(90, 250), fa=g.random() * 6.3, f=g.uniform(1.7, 2.7), to=g.normal(0, .22), n=tn, k=g.random((13, 3)), s=g.integers(0, 2 ** 31, 39)))
    return dict(h=h, c=g.random(len(h[1])), s=g.integers(0, 2 ** 31, len(h[1])), J=J)


OSC, CLA = c_(14, 48, 50), c_(132, 196, 178)


def hilos(e, t, f):
    """→ pinceladas, en coordenadas de la tienda"""
    e = e['hilos']
    b, L, an, tn, r, w = e['h']
    s = np.linspace(0, 1, 6)[None]
    fz = float(np.interp(f, [40, 100, 260, 620], [.45, .8, 1.15, 1.35]))
    on = .30 * L[:, None] * s ** 1.4 * np.sin(2 * np.pi * (3 + 4 * r[:, None]) * t - 3.4 * s + 40 * r[:, None]) * fz
    x, y = b[:, :1] + L[:, None] * s * np.cos(an)[:, None] - on * np.sin(an)[:, None], b[:, 1:] + L[:, None] * s * np.sin(an)[:, None] + on * np.cos(an)[:, None]
    c = OSC + (CLA - OSC) * (.12 + .80 * e['c'][:, None])
    q = [crece(trazos(np.stack([x, y], -1), w, w * .45, c, c * 1.1, e['s'], .30), np.clip((t - tn - .30 - .3 * r) / .14, 0, 1))]
    s = np.linspace(0, 1, 13)
    for j in e['J']:
        g = (t - j['n'] - .34) / .22
        if g <= 0:
            continue
        ph = 2 * np.pi * j['f'] * t - 4.6 * s + j['fa']
        th = LO.VENTO + j['to'] + (.16 + .62 * s) * fz * np.sin(ph) + .22 * np.sin(2 * np.pi * .9 * t + j['fa'] * 2) * s
        p = j['p'] + np.concatenate([[(0, 0)], np.cumsum(np.stack([np.cos(th), np.sin(th)], 1)[1:] * j['L'] / 12, 0)])
        nn = np.stack([-np.sin(th), np.cos(th)], 1)
        me = np.clip(1 - s * 2.2, 0, 1)[:, None]                                                # nace del paño a lo largo de la orilla
        tg = j['t'] * np.sign(j['t'] @ nn[0] or 1)
        ej = nn * (1 - me) + tg * me
        an_ = j['an'] * .5 * (1 - .52 * s ** 1.4)
        lu = .42 + .40 * np.sin(ph + 1.1)
        k = np.linspace(-1, 1, 13)
        # cada hebra del jirón se rompió por un sitio distinto: la punta no es una punta
        su = np.clip(s[None] * (.70 + .30 * j['k'][:, :1]) * 12, 0, 11.999)
        i0 = su.astype(int)
        fr = (su - i0)[..., None]
        I_ = lambda v: v[i0] * (1 - fr) + v[i0 + 1] * fr
        B = I_(p) + I_(ej) * I_(an_[:, None]) * k[:, None, None]
        P, c0, c1 = [], [], []
        for a in range(3):
            P.append(B[:, a * 4:a * 4 + 5])
            v = j['k'][:, a] * .34 - .17 + .12 * k
            c0.append(OSC + (CLA - OSC) * np.clip(lu[a * 4] + v, 0, 1)[:, None])
            c1.append(OSC + (CLA - OSC) * np.clip(lu[a * 4 + 4] + v, 0, 1)[:, None])
        wd = np.repeat([an_[0], an_[4], an_[8]], 13) * .26 + 1.4
        q.append(crece(trazos(np.concatenate(P), wd, wd * .8, np.concatenate(c0), np.concatenate(c1), j['s'], .28), np.clip(g * 1.4 - np.repeat([0, .2, .4], 13), 0, 1)))
    return q


def _tres():
    """los carriles se trazan una vez, con toda la luz; el color se toma de cuatro cuadros: frío y caliente, ojos cerrados y abiertos"""
    f = lambda n: CA + f'trio_{n}.exr'
    T1, m, I, _ = GE.lee(f('frio'), expo=1.0, mas=(f('calor'), 1.0))
    T0 = GE.lee(f('frio'), expo=1.75, sat=.95, k_sombra=.5)[0]
    A1, ma, Ia, _ = GE.lee(f('frio_alivio'), expo=1.0, mas=(f('calor_alivio'), 1.0))
    r, C = GE.carriles(T1, m, I, diente(), seed=5)
    c = r.medio()
    ix, iy = np.clip(c[:, 0], 0, W - 1).astype(int), np.clip(c[:, 1], 0, H - 1).astype(int)
    b0, b1 = cv2.GaussianBlur(T0, (0, 0), 1.2), cv2.GaussianBlur(T1, (0, 0), 1.2)
    fria = np.clip(b0[iy, ix] + (r.col - b1[iy, ix]) * .6, 0, 255).astype(F32)
    # la cara de Tichy cuando abre los ojos: solo se repinta lo que cambia
    d = cv2.GaussianBlur(np.abs(A1 - T1).mean(2), (0, 0), 5)
    z = (d > 5) & ma & (np.hypot(np.arange(W)[None] - 862, np.arange(H)[:, None] - 415) < 125)
    z = cv2.morphologyEx(z.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)).astype(bool) & ma
    a, _ = GE.carriles(A1, z, Ia, diente(), seed=8, base=C)
    k = np.random.default_rng(3)
    n = len(r)
    # se pintan de abajo arriba y de fuera adentro: primero el bulto, al final las caras
    r.nace = (36.85 + .24 * r.niv.clip(1, 6) + .35 * k.random(n) + .25 * np.abs(c[:, 0] - 960) / 960).astype(F32)
    a.nace = (MIRA + .05 * a.niv + .5 * k.random(len(a))).astype(F32)
    r.pinta, a.pinta = np.full(n, .14, F32), np.full(len(a), .12, F32)
    for q in (r, a):
        q.corre = q.corre * .30
        q.P = q.P + np.array((OX, OY), F32)
    c = r.medio()
    dm = np.minimum(*[np.hypot(*(c - h).T) for h in MANOS])
    ojos = _ojos()
    return dict(r=r, fria=fria, calida=r.col.copy(), I=I[iy, ix], dm=dm.astype(F32), a=a, ojos=ojos, cara=cv2.GaussianBlur((I == 1).astype(F32), (0, 0), 40))


def _vuelo(o):
    """las pinceladas del muro que van a ser lona"""
    mu = una_vez('e_muro', EP._muro)
    dy, s = EP.camara(35.75)
    P = zoom(mu.P - (0, dy), s, 1500, 620)
    v = np.nonzero(a_la_vista(mu, P, np.full(len(mu), s, F32), 0) & (mu.w > 8))[0]
    r = o['cerrada']
    b = np.nonzero(r.w > 15)[0]
    g = np.random.default_rng(7)
    n = min(len(b), 4200)
    b = g.permutation(b)[:n]
    A, B = fichas(mu, P, s)[v], fichas(r, r.P * S0, S0)[b]
    # cada una va a la que le queda más a mano, en franjas
    kb = np.lexsort((B[:, 1], np.floor(B[:, 0] / 120)))
    va = v[np.sort(g.integers(0, len(v), n))]
    A = fichas(mu, P, s)[va]
    ka = np.lexsort((A[:, 1], np.floor(A[:, 0] / 120)))
    A, va, B, b = A[ka], va[ka], B[kb], b[kb]
    t0 = 35.70 + .32 * A[:, 0] / W + g.random(n) * .22
    t1 = t0 + g.uniform(.42, .62, n)
    r.nace[b] = np.minimum(r.nace[b], t1)
    return Vuelo(A, B, mu.col[va], r.col[b], t0, t1, .16, 4)


def _hace():
    o = _lonas()
    o['vuelo'] = _vuelo(o)
    o['tres'] = _tres()
    o['nieve'] = LO.rafagas(560, LW, LH)
    o['hilos'] = _hilos()
    o['azar'] = np.random.default_rng(3).random(len(o['nieve']))
    return o


def camara(t):
    k = float(suave(36.5, 49.6, t))
    s = S0 + (.790 - S0) * k
    return s, np.array((84.0, 74.0), F32) * k


def calor(t, dm):
    """de 0 a 1: el calor sale de las manos y va llegando"""
    k = np.clip((t - CALOR - 2.9 * (dm / 900) ** .85) / 1.7, 0, 1)
    k = k * k * (3 - 2 * k)
    return k * (1 + .05 * np.sin(2 * np.pi * (t - CALOR) / 1.5 - dm / 160))


SALE = 49.10


def _ido(e, n, r, P, t):
    """él se va a por víveres, y la tienda, los otros dos y el calor se quedan atrás: el viento se los lleva hacia la derecha"""
    if t < SALE:
        return P, None
    if n + '_t0' not in e:
        c = r.medio()
        g = np.random.default_rng(6)
        e[n + '_t0'] = (SALE + (.02 if n != 'tres' else .16) + .30 * np.hypot(c[:, 0] - 300, c[:, 1] - 300) / 2400 + g.exponential(.07, len(r))).astype(F32)
    t0 = e[n + '_t0']
    P = vendaval(r, t, t0, (1.0, .06), 5200.0, P, tuerce=.92)
    P[:, 0] += 1300 * (t - SALE) ** 2
    return P, t - t0 < .80


def de_pasang(e):
    """qué carriles de los tres son suyos"""
    c = e['tres']['r'].medio() - (OX, OY)
    return c[:, 0] < 668 - .10 * (c[:, 1] - 500)


def pinta(C, t):
    if not 35.6 < t < 50.5:
        return C
    e = una_vez('e_tienda', _hace)
    s, O = camara(t)
    f = fuerza(t)
    amp = float(np.interp(f, [40, 100, 260, 620], [1.6, 3.4, 7.5, 13.0]))

    def tela(P):
        """el paño se sacude: onda que entra por el roto"""
        x, y = P[:, 0], P[:, 1]
        q = np.exp(-np.hypot(x - 640, y - 160) / 1500)
        z = np.sin(.0052 * x + .0085 * y - 9.0 * t) + .6 * np.sin(.013 * x + .004 * y - 14.5 * t + 1)
        return np.stack([x + amp * .7 * z * q * 1.6, y + amp * z * q], 1).astype(F32)
    pan = lambda P: ((P - O) * s).astype(F32)
    k = calor(t, 700.0)
    for n in ('cerrada', 'uno', 'dos'):
        r = e[n]
        if n == 'cerrada' and t < 37.2:
            e['vuelo'].pinta(C, t)
        r2 = r.toma(np.arange(len(r))) if False else r
        if t > CALOR:
            c = r.medio()
            if n + '_dm' not in e:
                e[n + '_dm'] = np.minimum(*[np.hypot(*(c - h).T) for h in MANOS])
            kk = calor(t, e[n + '_dm'] * .8)[:, None]
            r2 = rio.Rio.__new__(rio.Rio)
            r2.__dict__.update(r.__dict__)
            r2.col = r2.col1 = (r.fria + (e[n + '_calor'] - r.fria) * kk).astype(F32)
        P, v_ = _ido(e, n, r, pan(tela(r.P)), t)
        corre(C, r2, t, P, s, vi=lambda x: .5 * viento(x), quien=v_)
    if ROTO1 + .2 < t < SALE + .12:
        for q in hilos(e, t, f):
            q['P'] = pan(tela(q['P']))
            q['w0'], q['w1'] = q['w0'] * s, q['w1'] * s
            pon(C, q)
    # la nieve que entra, por detrás de ellos
    v = e['nieve']
    den = float(np.interp(t, [36.1, 36.35, 37.6, 38.8, 39.05, 40.6, 41.8, 46, 48.6, 49.4], [0, .9, .55, .45, 1, .6, .30, .10, .12, .8]))
    if ROTO1 < t < SALE + .3:
        corre(C, v, t, pan(v.P), s, quien=(e['azar'] < den * .88), vi=lambda x: 3.2 * viento(x) + 260 * np.asarray(x))
    q = e['tres']
    kk = calor(t, q['dm'])
    r, a = q['r'], q['a']
    frio_ = 1 - float(np.clip((t - 42.4) / 2.0, 0, 1))

    def cuerpo(P):
        """respiran; y Tichy, mientras dura el frío, tirita"""
        x, y = P[:, 0] - OX, P[:, 1] - OY
        h = np.clip((980 - y) / 700, 0, 1)
        fa = np.where(x < 700, 0.0, np.where(x < 1230, 1.9, 3.7))
        dy = -2.6 * h * np.sin(2 * np.pi * t / 3.3 + fa)
        ti = np.exp(-((x - 930) / 260) ** 2) * frio_
        dx = 1.5 * ti * np.sin(2 * np.pi * 7.3 * t) * (.5 + .5 * np.sin(2 * np.pi * t / 1.9)) + .8 * h * np.sin(2 * np.pi * t / 5.1 + fa)
        return np.stack([P[:, 0] + dx, P[:, 1] + dy], 1).astype(F32)
    if t > 36.8:
        r2 = rio.Rio.__new__(rio.Rio)
        r2.__dict__.update(r.__dict__)
        r2.col = r2.col1 = np.clip(q['fria'] + (q['calida'] - q['fria']) * kk[:, None], 0, 255).astype(F32)
        P0 = pan(cuerpo(r.P))
        P, v_ = _ido(e, 'tres', r, P0, t)
        if t > SALE:                                          # él no se va: sus pinceladas son las que echan a andar
            su = de_pasang(e)
            P = np.where(np.repeat(su, r.cnt)[:, None], P0, P)
            v_ = np.where(su, e.get('vuela', 1e9) > t, v_)
        corre(C, r2, t, P, s, vi=lambda x: .4 * viento(x), quien=v_)
    if t > MIRA:
        P, v_ = _ido(e, 'a', a, pan(cuerpo(a.P)), t)
        corre(C, a, t, P, s, vi=lambda x: .4 * viento(x), quien=v_)
        g = float(np.clip((t - MIRA - .40) / .22, 0, 1))
        if g > 0 and t < SALE + .14:
            o = q['ojos']
            pon(C, crece(trazos(pan(cuerpo(o['P'].reshape(-1, 2))).reshape(o['P'].shape) + ((1300 * max(t - SALE, 0) ** 2, 0)), o['w'] * s, o['w'] * s * .8, o['c'], o['c'], np.arange(len(o['w'])) + 5, .04), np.full(len(o['w']), g)))
    # y unas pocas por delante, nunca sobre una cara
    if 36.6 < t < SALE + .3:
        ca = q['cara']

        def limpia(d, rr):
            m = centro(d) / s + O - (OX, OY)
            i, j = np.clip(m[:, 1], 0, H - 1).astype(int), np.clip(m[:, 0], 0, W - 1).astype(int)
            return criba(d, (ca[i, j] < .06) | (m[:, 0] < 0) | (m[:, 1] < 0))
        corre(C, v, t, pan(v.P), s, quien=(e['azar'] > 1 - den * .10), vi=lambda x: 3.6 * viento(x) + 300 * np.asarray(x), tapa=limpia)
    return C
