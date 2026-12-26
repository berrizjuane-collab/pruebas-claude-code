"""sama.py — 1954: los vecinos de Sama y sus lamas cierran el paso. Tres personas en la senda, junto al muro mani.

Interpretaciones, no retratos: la web no da nombres ni fotos de aquel día. Nadie amenaza a nadie: una palma abierta basta.

    python sama.py cose lama|mujer|viejo
    python sama.py monta ../../salida/sama.exr W H muestras [cara0|cara1|cara2|manos]
"""
import sys

from mantos import *

A = 'macrodetails/'
U_ = 'expression/units/asian/'
QUIEN = dict(
    lama=dict(formas={A + 'asian-male-old': 1.0, A + 'universal-male-old-averagemuscle-averageweight': 1.0, 'head/head-oval': .35, 'head/head-fat-decr': .55, 'cheek/l-cheek-bones-incr': .55, 'cheek/r-cheek-bones-incr': .55,
                      'nose/nose-scale-vert-incr': .25, 'chin/chin-prominent-incr': .25, 'forehead/forehead-temple-decr': .5, U_ + 'eyebrows-left-inner-up': .35, U_ + 'eyebrows-right-inner-up': .35, 'eyes/l-eye-bag-incr': .5, 'eyes/r-eye-bag-incr': .5},
              sitio=(-.10, .14), giro=3, alto=0.0),
    mujer=dict(formas={A + 'asian-female-old': .55, A + 'asian-female-young': .45, A + 'universal-female-old-averagemuscle-averageweight': .5, A + 'universal-female-young-averagemuscle-averageweight': .5, 'head/head-round': .55,
                       'cheek/l-cheek-bones-incr': .7, 'cheek/r-cheek-bones-incr': .7, 'chin/chin-width-incr': .3, 'nose/nose-scale-vert-decr': .2, U_ + 'eyebrows-left-down': .35, U_ + 'eyebrows-right-down': .35},
               sitio=(-.80, -.10), giro=15, alto=0.0),
    viejo=dict(formas={A + 'asian-male-old': .85, A + 'caucasian-male-old': .15, A + 'universal-male-old-averagemuscle-averageweight': 1.0, 'head/head-rectangular': .5, 'head/head-fat-decr': .4, 'cheek/l-cheek-bones-incr': .8, 'cheek/r-cheek-bones-incr': .8,
                       'nose/nose-hump-incr': .5, 'nose/nose-scale-vert-incr': .4, 'chin/chin-width-incr': .4, U_ + 'eyebrows-left-down': .6, U_ + 'eyebrows-right-down': .6, 'eyes/l-eye-bag-incr': .7, 'eyes/r-eye-bag-incr': .7},
               sitio=(.60, -.06), giro=-14, alto=0.0))
QUIEN['anda'] = dict(formas=QUIEN['lama']['formas'], sitio=(-.42, -13.0), giro=176, alto=0.0)       # el que rodea el muro, en el paisaje
TELA = '../../cache/sama_%s.npz'
CAM = dict(ojo=(.14, 1.40, 3.60), mira=(.14, 1.145, 0), foco=54)


def formas(q):
    return QUIEN[q]['formas']


def pose(c, q):
    e = QUIEN[q]
    g = e['giro']
    p = {'root': [('g', Y, g)]}
    G0 = rot(Y, g)
    if q == 'lama':
        p.update({'spine05': [('g', X, 2)], 'spine03': [('g', X, 4)], 'spine02': [('g', X, 5)], 'spine01': [('g', X, 5)], 'neck01': [('g', X, 5)], 'neck02': [('g', X, 2)], 'neck03': [('g', X, -5)],
                  'head': [('g', X, -5), ('g', Z, -3), ('g', Y, -2)], 'clavicle.R': [('g', Y, 5)]})
        cur = dict(L={2: (34, 52, 30), 3: (40, 56, 32), 4: (46, 58, 34), 5: (50, 58, 34)}, R={2: (2, 7, 5), 3: (0, 5, 4), 4: (4, 9, 6), 5: (9, 13, 8)})
        ab, pu = dict(L=(0, 2, 0, -2, -4), R=(0, 4, 0, -4, -9)), dict(L=(16, 28, 20), R=(-4, 6, 8))
    elif q == 'anda':
        p.update({'spine05': [('g', G0 @ X, 3)], 'spine03': [('g', G0 @ X, 5)], 'spine02': [('g', G0 @ X, 5)], 'spine01': [('g', G0 @ X, 5)], 'neck02': [('g', G0 @ X, 3)], 'head': [('g', G0 @ X, -6)]})
        cur = {l: {2: (40, 50, 28), 3: (44, 52, 28), 4: (48, 52, 28), 5: (50, 52, 28)} for l in 'LR'}
        ab, pu = {l: (0, 0, 0, 0, 0) for l in 'LR'}, {l: (14, 20, 16) for l in 'LR'}
    elif q == 'mujer':
        p.update({'spine03': [('g', X, 1)], 'spine02': [('g', X, 2)], 'neck02': [('g', Y, -5)], 'neck03': [('g', X, -2), ('g', Y, -5)], 'head': [('g', X, 0), ('g', Y, -4), ('g', Z, 3)]})
        cur = {l: {2: (38, 46, 26), 3: (42, 48, 28), 4: (46, 50, 28), 5: (48, 50, 28)} for l in 'LR'}
        ab, pu = {l: (0, 2, 0, -2, -4) for l in 'LR'}, {l: (14, 16, 14) for l in 'LR'}
    else:
        p.update({'spine05': [('g', X, 3)], 'spine03': [('g', X, 6)], 'spine02': [('g', X, 7)], 'spine01': [('g', X, 6)], 'neck01': [('g', X, 6)], 'neck02': [('g', X, 0), ('g', Y, 5)], 'neck03': [('g', X, -9), ('g', Y, 5)],
                  'head': [('g', X, -9), ('g', Y, 4), ('g', Z, -3)]})
        cur = {l: {2: (62, 74, 40), 3: (64, 76, 40), 4: (66, 76, 40), 5: (68, 76, 40)} for l in 'LR'}
        ab, pu = {l: (0, 0, 0, 0, 0) for l in 'LR'}, dict(L=(26, 34, 26), R=(26, 34, 26))
    rep = {}
    for l in 'LR':
        d, rep[l], _ = dedos(c, l, cur[l], abre=ab[l], pulgar=pu[l])
        p.update(d)
    c.posa(p)
    pies = c.V[np.unique([i for f in c.G['body'] for i in f])][:, 1].min()
    r = np.array((e['sitio'][0], -pies + e['alto'], e['sitio'][1])) - c.punto('root') * (1, 0, 1)
    c.posa(p, 1.0, r)
    G = rot(Y, g)
    ho = 0.5 * (c.punto('upperarm01.L') + c.punto('upperarm01.R'))                     # entre los hombros: de aquí se miden las manos
    w = lambda x, y, z: ho + G @ np.array((x, y, z), float)
    if q == 'lama':
        met = dict(R=(w(-.235, -.140, .300), G @ (-.75, -.80, -.05)), L=(w(.075, -.335, .235), G @ (.85, -.50, -.15)))
        di = dict(R=((-.05, 1, .07), (.10, .05, -1)), L=((-.72, -.22, .62), (.42, .42, .80)))
    elif q == 'anda':
        met = dict(R=(w(-.270, -.400, .200), G @ (-.6, -.5, -.7)), L=(w(.075, -.335, .235), G @ (.85, -.50, -.15)))
        di = dict(R=((.1, -.35, .9), (-.95, .2, .1)), L=((-.72, -.22, .62), (.42, .42, .80)))
    elif q == 'mujer':
        met = dict(R=(w(-.085, -.315, .215), G @ (-.85, -.40, -.35)), L=(w(.090, -.300, .215), G @ (.85, -.40, -.35)))
        di = dict(R=((.86, -.30, .28), (-.10, .42, .90)), L=((-.86, -.32, .30), (.10, .42, .90)))
    else:
        met = dict(R=(w(-.020, -.285, .320), G @ (-.75, -.65, -.15)), L=(w(.225, -.085, .285), G @ (.80, -.60, -.15)))
        di = dict(R=((.74, .02, .52), (-.55, .20, .78)), L=((-.74, .06, .52), (.55, .20, .78)))
    if q == 'anda':                                                          # a medio paso
        pi = lambda l: c.punto(f'foot.{l}')
        p = piernas(c, p, r, dict(L=(pi('L') + G @ np.array((-.02, .015, .20)), G @ (0, 0, 1.0)), R=(pi('R') + G @ np.array((.02, .055, -.21)), G @ (0, 0, 1.0))))
    p = brazos(c, p, r, met)
    for l in 'LR':
        p = orienta(c, p, r, l, G @ di[l][0], G @ di[l][1], rep[l])
    c.posa(p, 1.0, r)
    return p, r


QUE = {q: (lambda c, q=q: pose(c, q)) for q in QUIEN}


RNG = lambda s: np.random.default_rng(s)


def ondas(th, y, seed, n=(7, 13, 23), a=(.6, .5, .3), corre=2.0):
    """pliegues de tela colgada: cresta redonda y valle estrecho, que se mueven un poco con la altura"""
    r = RNG(seed)
    o = 0
    for k, b in zip(n, a):
        f = r.random() * 6.28
        s = np.sin(k * th + f + corre * np.sin(3.1 * y + r.random() * 6) + .5 * np.sin(2 * th + 9 * y))
        o = o + b * (1 - 2 * np.abs(s) ** 1.6)
    return o


BR = lambda c, l: [c.ib[f'{b}.{l}'] for b in BRAZO] + [c.ib[b] for b in c.orden if b.startswith(('finger', 'metacarpal')) and b.endswith(l)]


def cose_todo(q, cual):
    c = Cuerpo(formas(q))
    p, r = pose(c, q)
    g = np.radians(QUIEN[q]['giro'])
    ho = .5 * (c.punto('upperarm01.L') + c.punto('upperarm01.R'))[1]
    tronco = lambda W, V: (W[:, BR(c, 'L') + BR(c, 'R')].sum(1) < .3) & (V[:, 1] < ho + .02)
    ta = TELA % f'{q}_{cual}'
    cen = lambda th: (th + np.pi) % (2 * np.pi) - np.pi
    if cual == 'falda':                                                       # de la cintura abajo, recta y pesada
        cin = c.punto('spine05')[1] + (.055 if q == 'mujer' else .02)
        manto(c, p, r, ta, lambda W, V: tronco(W, V) & (V[:, 1] < cin + .05) & (V[:, 1] > (.10 if q == 'anda' else .35)), lambda th: 0 * th + cin, lambda th: 0 * th + (.12 if q == 'anda' else .34), .014,
              lambda th, y, t: (.004 + .026 * np.clip((cin - y) / .35, 0, 1)) * ondas(th, y, 3 + len(q), (5, 9, 14), (.7, .4, .2), 1.2), giro=g, na=190, ny=60, cae=.0, cuadros=16, masa=.5, dobla=.8, crece=.015, calidad=4, propio=0)
    elif cual == 'manto':                                                     # el del lama: del hombro izquierdo a la axila derecha
        mL, mR = BR(c, 'L'), BR(c, 'R')
        hL, aR, mu = c.punto('upperarm01.L')[1], c.punto('upperarm01.R')[1] - .115, c.punto('finger3-1.L')
        root = c.punto('spine03')
        thm = np.arctan2(mu[0] - root[0], mu[2] - root[2]) - g

        def arriba(th):
            x = cen(th)
            k = np.clip((np.sin(x) + .85) / 1.35, 0, 1)
            return aR + (hL + .090 - aR) * (k * k * (3 - 2 * k)) + .012 * np.sin(5 * x)

        def abajo(th):
            x = cen(th)
            return .66 + .03 * np.sin(2 * x + 1) + (mu[1] + .035 - .66) * np.exp(-((cen(th - thm)) / .55) ** 2)

        def pli(th, y, t):
            x = cen(th)
            # los pliegues nacen en el hombro izquierdo y se abren en abanico por el pecho y la espalda
            a = np.arctan2(np.abs(x - .9) * .22 + .02, hL + .10 - y)
            s = 10.5 * a + .9 * np.sin(2.3 * x + 1) + .45 * np.sin(8 * y + 2 * x)
            f = 1 - 2 * np.abs(np.sin(s * 1.45)) ** 1.35
            g_ = 1 - 2 * np.abs(np.sin(s * 3.3 + 1.3 * np.sin(5 * y))) ** 1.5
            return (.017 * f + .006 * g_ + .006 * ondas(th, y, 8, (5, 9), (.6, .4), 1.5)) * np.clip((t - 0) / .1, .4, 1) * np.clip((1 - t) / .06, .15, 1)
        manto(c, p, r, ta, lambda W, V: (W[:, mR].sum(1) < .25) & (V[:, 1] < hL + .115), arriba, abajo, .022, pli, giro=g, na=230, ny=90, cae=.35, cuadros=20, masa=.55, dobla=2.2, crece=.012, calidad=5, propio=0,
              sujeta=lambda co: np.maximum((co[:, 2] > .975) * 1.0, .0))
    elif cual == 'cuerpo':                                                    # la parte de arriba, con mangas (o sin ellas, el chaleco del lama)
        cu, ci = c.cab['neck01'][1], c.cab['spine05'][1]
        bra = lambda W: peso(c, [f'{b}.{l}' for b in BRAZO for l in 'LR'], W)
        man = lambda W: peso(c, ['wrist.L', 'wrist.R'] + [b for b in c.orden if b.startswith(('finger', 'metacarpal'))], W)
        if q in ('lama', 'anda'):
            qu = lambda V, W: (bra(W) > .42) | (V[:, 1] > cu + .035) | (V[:, 1] < ci - .16)
            cose(c, p, r, 'chaleco', ta, qu, lambda V, W: .010, lambda V, W: np.maximum((V[:, 1] > cu) * 1.0, (V[:, 1] < ci - .10) * 1.0), masa=.35, dobla=.4, crece=.02, quieto=14)
        else:
            qu = lambda V, W: (man(W) > .55) | (V[:, 1] > cu + .050) | ((V[:, 1] < ci - .12) & (bra(W) < .5))
            hol = lambda V, W: (.030 + .024 * np.exp(-((V[:, 1] - ci - .07) / .07) ** 2)) * (1 - bra(W)) * np.clip((cu + .05 - V[:, 1]) / .07, .35, 1) + (.034 if q == 'viejo' else .024) * bra(W)
            pin = lambda V, W: np.maximum.reduce([(V[:, 1] > cu + .025) * 1.0, ((V[:, 1] < ci - .02) & (bra(W) < .5)) * 1.0, (man(W) > .25) * .8])
            cose(c, p, r, 'tunica', ta, qu, hol, pin, masa=.42, dobla=.45, tenso=15, crece=.07, quieto=26, sosten=.12)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        cose_todo(*sys.argv[2:4])
    else:
        from sama_monta import monta
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]), sys.argv[6:])
