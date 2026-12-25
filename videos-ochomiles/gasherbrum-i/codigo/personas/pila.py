"""pila.py — 1958: cajas, sacos, bidones, botellas y cuerdas apilados; el perfil de la pila es S(x). Arriba, dos.

    python pila.py todo cargas W H muestras
    GENTE=0 python pila.py monta cargas RUTA.exr W H muestras      solo la pila
Cada bulto lleva su índice de objeto (100 + k): la película los mueve uno a uno. cache/pila.json guarda dónde está cada cual.
"""
import json
import os

from figuras import *

MU = Mundo(150)
_a = dict(corte='anorak', formas={**JOVEN, 'head/head-square': .25, 'head/head-fat-decr': .2}, gesto=gesto(**par('MouthPullUp', .5), **par('CheekUp', .5)), piel=dict(foto='young_lightskinned_male_diffuse.png', tinte=(.86, .63, .52), sangre=1.1, relieve=.0012),
          iris=(.05, .08, .12), edad=.65, vello=(1.0, .012, CASTANO), bota=(.14, .085, .045), crampones=True, guante=(.16, .10, .055))
QUIEN['pete'] = dict(_a, anorak=(.44, .29, .075), pantalon=(.16, .15, .11), gorro=(.42, .07, .045))
QUIEN['andy'] = dict(_a, anorak=(.36, .055, .035), pantalon=(.10, .11, .12), gorro=(.10, .13, .17), formas={**JOVEN, 'head/head-oval': .3, 'head/head-fat-incr': .1}, vello=(1.2, .014, NEGRO), iris=(.06, .04, .03))


def bultos(seed=11):
    """→ [(tipo, x, y, ancho, alto, giro, z, color)] que llenan lo de debajo de S sin pasarse"""
    f = os.path.join(CAC, 'pila.json')
    if os.path.exists(f) and not os.environ.get('NUEVA'):
        return json.load(open(f))
    r = np.random.default_rng(seed)
    n = 1400
    X = np.linspace(-6.75, 6.75, n)
    d = X[1] - X[0]
    top = (540 - np.interp(np.clip(X * MU.e + 960, 0, 1919), np.arange(1920), MU.s)) / MU.e
    h = np.full(n, -3.98) + .10 * np.sin(X * 1.7)
    TIPOS = [('caja', (.46, .64), (.32, .44), .36), ('larga', (.80, 1.0), (.24, .30), .09), ('saco', (.62, .80), (.28, .38), .20), ('petate', (.34, .42), (.46, .60), .09), ('baul', (.58, .70), (.36, .42), .08),
             ('botellas', (.56, .60), (.24, .26), .07), ('rollo', (.70, .90), (.19, .24), .06), ('cuerda', (.38, .44), (.13, .16), .02), ('bidon', (.30, .34), (.42, .48), .05)]
    pr = np.array([t[3] for t in TIPOS])
    MAD = [(.40, .26, .13), (.46, .33, .19), (.33, .22, .12), (.38, .30, .21), (.29, .18, .10)]
    LON = [(.24, .225, .13), (.36, .29, .165), (.16, .20, .22), (.42, .24, .10), (.30, .30, .25), (.21, .15, .10)]
    MET = [(.20, .24, .19), (.17, .20, .24), (.30, .09, .05)]
    B, cerr, usados = [], np.zeros(n, bool), []
    for _ in range(9000):
        q = np.where(cerr, 9e9, h)
        i = int(np.argmin(q))
        if cerr.all():
            break
        a = b = i                                                                  # el hueco más bajo y lo que mide
        while a > 0 and abs(h[a - 1] - h[i]) < .080 and not cerr[a - 1]:
            a -= 1
        while b < n - 1 and abs(h[b + 1] - h[i]) < .080 and not cerr[b + 1]:
            b += 1
        an = (b - a + 1) * d
        ok = False
        for _ in range(24):
            t = TIPOS[r.choice(len(TIPOS), p=pr / pr.sum())]
            if usados and t[0] == usados[-1] and t[0] in ('petate', 'bidon', 'cuerda') and r.random() < .8:
                continue
            w, al = r.uniform(*t[1]), r.uniform(*t[2])
            if an < w < an + .05:
                w = an
            if t[0] in ('petate', 'bidon') and an > .9 and r.random() < .6:
                continue
            if w > an + 1e-6:
                continue
            if an - w < .16 and t[0] not in ('cuerda', 'botellas'):
                w = min(an, t[1][1] * 1.18)
            k = int(round(w / d))
            j = a if r.random() < .5 or a == 0 else max(a, b - k + 1)
            hu = (top[j:j + k] - h[j:j + k].max())
            m = float(np.sort(hu)[len(hu) // 4]) + .035
            if al > m:
                if m > t[2][0] * .72 and t[0] in ('caja', 'saco', 'rollo', 'larga', 'petate', 'baul'):
                    al = m
                else:
                    continue
            y0 = h[j:j + k].max()
            pal = MAD if t[0] in ('caja', 'larga') else MET if t[0] in ('baul', 'bidon') else LON
            col = np.array(pal[r.integers(len(pal))]) * r.uniform(.75, 1.2)
            if t[0] == 'botellas':
                col = np.array([(.12, .22, .24), (.34, .30, .22), (.36, .10, .06)][r.integers(3)])
            if t[0] == 'cuerda':
                col = np.array((.50, .40, .24))
            B.append((t[0], float(X[j] + w / 2), float(y0 + al / 2), float(w), float(al), float(r.normal(0, .8 if t[0] in ('caja', 'baul', 'larga') else 1.6)), float(r.uniform(-.10, .10)), [float(v) for v in col]))
            h[j:j + k] = y0 + al
            usados.append(t[0])
            ok = True
            break
        if not ok:                                                                 # no cabe nada: se sube el hueco o se da por cerrado
            v = min(h[a - 1] if a > 0 else 9e9, h[b + 1] if b < n - 1 else 9e9)
            if (top[a:b + 1] - h[a:b + 1]).max() < .14 or v > 1e8 or v > top[a:b + 1].max() + .02:
                cerr[a:b + 1] = True
            else:
                h[a:b + 1] = max(v, h[i] + .004)
    # y se remata hasta el filo: donde falte, el bulto que quepa, apoyado en lo que ya hay
    H = np.full(n, -3.98)
    for b in B:
        k = np.abs(X - b[1]) <= b[3] / 2
        H[k] = np.maximum(H[k], b[2] + b[4] / 2)
    no = np.zeros(n, bool)
    for _ in range(400):
        g = np.where(no, -1, top - H)
        i = int(np.argmax(g))
        if g[i] < .085:
            break
        mejor = None
        for _ in range(60):
            w = r.uniform(.30, .66)
            c0 = X[i] + r.uniform(-.5, .5) * w
            k = (X >= c0 - w / 2) & (X <= c0 + w / 2)
            y0 = H[k].max()
            hu = np.sort(top[k] - y0)
            al = min(r.uniform(.30, .46), hu[int(len(hu) * .30)] + .030)
            if al < .10:
                continue
            nota = (y0 - H[k].mean()) + .5 * max(0, y0 + al - top[k].min()) - .25 * al - .10 * w
            if mejor is None or nota < mejor[0]:
                mejor = (nota, c0, w, y0, al, k)
        if mejor is None:
            no[max(0, i - 8):i + 9] = True
            continue
        _, c0, w, y0, al, k = mejor
        t = 'saco' if al > .24 and w > .42 else 'rollo' if al < .20 and w > .42 else 'petate' if al > w * 1.05 else 'cuerda' if al < .16 else 'caja'
        pal = MAD if t == 'caja' else LON
        q = np.interp([c0 - w * .4, c0 + w * .4], X, top)
        B.append((t, float(c0), float(y0 + al / 2), float(w), float(al), float(np.clip(np.degrees(np.arctan2(q[1] - q[0], w * .8)) * (.35 if t in ('saco', 'rollo') else .08), -9, 9)), float(r.uniform(-.06, .06)),
                  [float(v) for v in ((.50, .40, .24) if t == 'cuerda' else np.array(pal[r.integers(len(pal))]) * r.uniform(.8, 1.2))]))
        H[k] = np.maximum(H[k], y0 + al)
    json.dump(B, open(f, 'w'))
    print(len(B), 'bultos')
    return B


def _pon(par, m, k, sub=0):
    V, F = K.une(par)
    return K.pon(nueva('bulto', bl(V), F), m, 100 + k, sub)


def pieza(k, b, r):
    t, x, y, w, h, g, z, col = b
    R = rot(Z, g)
    T = np.array((x, y, z))
    en = lambda V: np.asarray(V, float) @ R.T + T
    D = .42
    if t in ('caja', 'larga'):
        nt = max(2, int(round(h / .115)))
        a = h / nt
        par = [K.caja((0, 0, -.02), (w - .03, h - .03, D - .05))]
        for i in range(nt):                                                        # tablas del frente y de arriba, con sus rendijas
            par.append(K.caja((r.normal(0, .003), -h / 2 + (i + .5) * a, D / 2 - .008), (w, a - .008, .018)))
        for i in range(3):
            par.append(K.caja((0, h / 2 - .008, -D / 2 + (i + .5) * D / 3), (w, .016, D / 3 - .008)))
        for s in ((-1, 1) if t == 'caja' else (-1, 0, 1)):                              # y los listones que las cosen
            par.append(K.caja((s * (w / 2 - .045), 0, D / 2 + .010), (.060, h + .004, .018)))
        o = _pon([(en(V), F) for V, F in par], K.material('madera', col, .8, brillo=.18, relieve=((46, .004), (190, .0014)), tinte=.42), k)
        m = o.modifiers.new('b', 'BEVEL')
        m.width, m.segments = .004, 2
        cl = [K.caja((s * (w / 2 - .045), -h / 2 + (i + .5) * a, D / 2 + .021), (.011, .011, .004)) for s in (-1, 1) for i in range(nt)]
        _pon([(en(V), F) for V, F in cl], K.material('clavo', (.05, .045, .04), .5, metal=.6), k)
        if t == 'caja' and r.random() < .35:                                          # algunas, con soga
            q = np.array([(-w * .2, h / 2 + .006, D / 2 + .024), (-w * .2, -h / 2, D / 2 + .024)])
            _pon([K.tubo(en(q * (s, 1, 1)), .0075, 8) for s in (-1, 1)], K.material('soga', (.46, .38, .24), .9, relieve=((260, .003),)), k)
        return
    if t in ('saco', 'petate', 'rollo'):
        f = lambda v, p: np.sign(v) * np.abs(v) ** p
        a, e = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 34), np.arange(48) / 48 * 2 * np.pi, indexing='ij')
        pe, ph = (.45, .75) if t != 'rollo' else (.18, 1.0)
        V = np.stack([f(np.sin(a), pe) * .5, f(np.cos(a), pe) * f(np.sin(e), ph) * .5, f(np.cos(a), pe) * f(np.cos(e), ph) * .5], -1).reshape(-1, 3)
        L_, A_ = (w, h) if t != 'petate' else (h, w)
        V = V * (L_ * 1.02, A_ * 1.04, min(D, A_ * 1.15))
        q = r.normal(size=(6, 3)) * (9, 14, 14)
        V *= (1 + .045 * sum(np.sin(V @ v + r.random() * 6) for v in q) / 2.4)[:, None]
        ata = (-.27, .27) if t != 'petate' else (.36,)
        for s in ata:
            V[:, 1:] *= (1 - (.13 if t != 'petate' else .34) * np.exp(-((V[:, 0] / L_ - s) / (.030 if t != 'petate' else .045)) ** 2))[:, None]
        if t == 'petate':
            V = V[:, [1, 0, 2]] * (-1, 1, 1)
        F = [[i * 48 + j, i * 48 + (j + 1) % 48, (i + 1) * 48 + (j + 1) % 48, (i + 1) * 48 + j] for i in range(33) for j in range(48)]
        _pon([(en(V), F)], K.material('lona', col, .93, brillo=.10, relieve=((420, .0012), (24, .010), (70, .004)), tinte=.24), k, 1)
        par = []
        th = np.linspace(0, 2 * np.pi, 41)
        for s in ata:
            ra = A_ * .5 * (.93 if t != 'petate' else .72)
            P = np.c_[np.full(41, s * L_), ra * f(np.sin(th), ph), min(D, A_ * 1.15) / A_ * ra * f(np.cos(th), ph)]
            if t == 'petate':
                P = P[:, [1, 0, 2]] * (-1, 1, 1)
            par.append(K.tubo(en(np.vstack([P, P[1:3]])), .009, 8, False))
        _pon(par, K.material('soga', (.50, .41, .26), .9, relieve=((260, .003),)), k)
        return
    if t == 'baul':
        o = _pon([(en(K.caja((0, 0, 0), (w, h, D))[0]), K.caja((0, 0, 0), (w, h, D))[1])], K.material('chapa', col, .5, brillo=.4, metal=.25, relieve=((30, .003), (120, .0012)), tinte=.22), k)
        m = o.modifiers.new('b', 'BEVEL')
        m.width, m.segments = .022, 4
        par = [K.caja((s * w * .30, 0, D / 2 + .004), (.030, h * 1.0, .010)) for s in (-1, 1)] + [K.caja((0, h * .20, D / 2 + .006), (.07, .09, .016)), K.caja((0, h * .22, D / 2 + .002), (w * .99, .012, .008))]
        _pon([(en(V), F) for V, F in par], K.material('herraje', (.42, .34, .20), .4, metal=.7, relieve=((90, .001),)), k)
        return
    if t == 'bidon':
        o = _pon([(en(K.caja((0, -.02, 0), (w, h - .04, .20))[0]), K.caja((0, 0, 0), (1, 1, 1))[1])], K.material('chapa', col, .5, brillo=.4, metal=.25, relieve=((30, .003),), tinte=.22), k)
        m = o.modifiers.new('b', 'BEVEL')
        m.width, m.segments = .030, 4
        par = [K.tubo([(-w * .25, h / 2 - .045, s), (-w * .25, h / 2 - .004, s), (w * .15, h / 2 - .004, s), (w * .15, h / 2 - .045, s)], .010, 8) for s in (-.05, .05)] + [K.tubo([(w * .34, h / 2 - .05, 0), (w * .36, h / 2 + .006, 0)], .028, 12)]
        for s in (-1, 1):                                                           # la equis estampada
            par.append(K.tubo([(-s * w * .30, -h * .32, .102), (s * w * .30, h * .24, .102)], .007, 6))
        _pon([(en(V), F) for V, F in par], K.material('chapa2', tuple(.8 * c for c in col), .5, metal=.3), k)
        return
    if t == 'botellas':                                                            # tres o cuatro botellas de oxígeno tumbadas
        ra = h / 3.75
        par = []
        for (yy, zz) in ((-h / 2 + ra, .10), (-h / 2 + ra, -.10), (-h / 2 + ra * 2.72, .0)):
            u = np.array([(-w / 2, .30), (-w / 2 + .010, .85), (-w / 2 + .03, 1), (w / 2 - .13, 1), (w / 2 - .09, .82), (w / 2 - .065, .40), (w / 2 - .05, .28), (w / 2 - .045, .40), (w / 2, .40)])
            P = np.c_[u[:, 0], np.full(9, yy), np.full(9, zz)]
            par.append(K.tubo(en(P), u[:, 1] * ra, 22))
        return _pon(par, K.material('botella', col, .38, brillo=.5, metal=.35, relieve=((60, .0014),), tinte=.18), k, 1)
    th = np.linspace(0, 2 * np.pi, 60)                                                # un rollo de cuerda visto de canto
    par = []
    for i in range(7):
        q = r.uniform(-.012, .012, 3)
        a_, b_ = w / 2 - .012 * (i % 3), .15 - .010 * (i % 2)
        P = np.c_[a_ * np.cos(th), -h / 2 + .016 + (h - .03) * i / 6 + .006 * np.sin(3 * th + i), b_ * np.sin(th)] + q * (1, .3, 1)
        par.append(K.tubo(en(np.vstack([P, P[1:3]])), .0125, 8, False))
    _pon(par, K.material('soga', col, .9, relieve=((240, .004),), tinte=.2), k)


def posa(c, q):
    e = MU.e
    s = 1 if q == 'pete' else -1
    x = 960 - s * 42
    # los pies, sobre lo que haya debajo
    B = bultos()
    def alto(px, z):
        X_ = (px - 960) / e
        t = [b[2] + b[4] / 2 for b in B if abs(b[1] - X_) < b[3] / 2 + .02]
        return np.array((X_, max(t) + .012 if t else MU.suelo(px)[1], z))
    su = {'L': alto(x + 14, -.02), 'R': alto(x - 14, .12)}
    ca = np.array(((x - 960) / e, .5 * (su['L'][1] + su['R'][1]) + .868, .05))
    g = 62 * s
    fr, ax = np.array((s * .88, 0, .47)), np.array((.47, 0, -s * .88))
    M_ = np.array((0, ca[1] + .30, .22))                                               # donde se dan la mano
    ma = {'R': M_ - np.array((s * .115, 0, 0)), 'L': (ca + (-.14, .40, -.30)) if q == 'andy' else ca + (.02, -.02, -.32)}
    pal = {'R': (np.array((s * 1.0, .02, .04)), np.array((-s * .1, .25, -1.0 if s > 0 else 1.0)))}
    if q == 'andy':                                                                   # la izquierda, en el hombro del otro
        ma['L'] = np.array((-.10, ca[1] + .52, -.02))
        pal['L'] = (np.array((-1.0, -.12, .30)), np.array((0, 1.0, .2)))
    return plantado(c, ca, g, 2, 0, .8, 0, (-2, -4 * s, 2 * s), {'L': (su['L'], g + 12, 0), 'R': (su['R'], g - 26, 0)}, None, ma,
                    {'R': np.array((-s * .4, -.9, .3)), 'L': np.array((-s * .2, -.8, -.6))}, pal, {'R': ((40, 46, 26), (0, 0, 0, -1, -1), (16, 18, 10)), 'L': ((26, 30, 18),)}, {'R': (0, 6)})


def persona(c, q):
    s = QUIEN[q]
    rostro_f(c, q)
    gorro3(c, q, s['gorro'])
    gafas_v(c, (.05, .035, .03), (.36, .30, .20), 1.0)
    ta = prendas(c, 'cargas', q)
    cuello(c, ta % 'anorak', K.material('cuello', s['anorak'], .75, brillo=.2, relieve=((700, .0005), (55, .0035)), tinte=.16))
    manos_f(c, q)
    botas_f(c, q)


def monta(W, H, zona=None):
    mundo_luz((.42, .46, .62), .46)
    r = np.random.default_rng(3)
    for k, b in enumerate(bultos()):
        pieza(k, b, r)
    V, F = K.caja((0, -6.0, -.55), (16, 8.0, .3))
    if os.environ.get('GENTE', '1') != '0':
        for q in ('pete', 'andy'):
            persona(figura('cargas', q)[0], q)
    sol((.62, -.70, -.48), 5.2, (1.0, .84, .60), .8)
    area((-5, 4.0, 6), (0, -1, 0), 3.0, 260, (1.0, .86, .66))
    MU.camara(W, H, zona)


ESCENA['cargas'] = dict(quien=['pete', 'andy'], posa=posa, monta=monta)
if __name__ == '__main__':
    principal()
