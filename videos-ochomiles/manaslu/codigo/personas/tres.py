"""tres.py — 4 de mayo de 1974: Naoko Nakaseko, Masako Uchida y Mieko Mori.

    python tres.py caras ../../salida/p_caras.exr W H muestras
    python tres.py cose nombre anorak|pantalon
    python tres.py monta ../../salida/tres.exr W H muestras [cara0|cara1|cara2|manos]

Interpretación, no retrato: la web da los tres nombres y la fecha, y nada de cómo eran ni cómo iban vestidas. Caras, ropa y colores
son inventados y ninguno sale de fotografías suyas. El orden en el cuadro no dice quién es quién.
"""
import sys

from comun import *

QUIEN['a'] = dict(                                                         # la mayor de las tres: cara larga, pómulo alto, mirada quieta
    formas={**mb(asian_female_young=.62, asian_female_old=.38, universal_female_young_averagemuscle_averageweight=.62, universal_female_old_averagemuscle_averageweight=.38),
            'head/head-oval': .55, 'head/head-fat-decr': .35, 'chin/chin-width-decr': .25, **lados('cheek/%s-cheek-bones-incr', .55), **lados('cheek/%s-cheek-volume-decr', .35), 'nose/nose-scale-vert-incr': .15},
    gesto=gesto(**par('MouthPullUp', .28, .12), **par('LowerLidUp', .30), **par('UpperLidClosed', .10), NasolabialDeepener=.35, **par('CheekUp', .25, -.1), JawDrop=.05),
    piel=dict(foto='middleage_lightskinned_female_diffuse.png', tinte=(.80, .62, .50), sangre=1.0, relieve=.0012), iris=(.040, .019, .010), edad=.55,
    anorak=(.52, .125, .022), pantalon=(.05, .055, .09), gorro=(.50, .44, .34), bufanda=(.060, .10, .20), guante=(.30, .17, .08))
QUIEN['b'] = dict(                                                         # la de en medio: cara redonda, la boca entreabierta del que recupera el aire
    formas={**mb(asian_female_young=.95, asian_female_old=.05, universal_female_young_averagemuscle_averageweight=.95, universal_female_old_averagemuscle_averageweight=.05),
            'head/head-round': .60, **lados('cheek/%s-cheek-bones-incr', .35), 'nose/nose-scale-vert-decr': .15, 'chin/chin-width-incr': .15},
    gesto=gesto(**par('MouthPullUp', .60, -.08), **par('CheekUp', .80), **par('LowerLidUp', .55), **par('UpperLidClosed', .10), NasolabialDeepener=.55, UpperLipStretched=.35, JawDropStretched=.18, UpperLipUp=.12, **par('InnerBrowUp', .25)),
    piel=dict(foto='young_lightskinned_female_diffuse2.png', tinte=(.80, .61, .49), sangre=1.0, relieve=.0010), iris=(.032, .015, .009), edad=.30,
    anorak=(.040, .125, .285), pantalon=(.07, .06, .07), gorro=(.46, .050, .040), bufanda=(.55, .50, .42), guante=(.36, .22, .11))
QUIEN['c'] = dict(                                                         # la tercera: mandíbula cuadrada, los ojos hacia lo que aún queda por bajar
    formas={**mb(asian_female_young=.80, asian_female_old=.20, universal_female_young_averagemuscle_averageweight=.80, universal_female_old_averagemuscle_averageweight=.20),
            'head/head-square': .35, 'head/head-fat-decr': .20, **lados('cheek/%s-cheek-bones-incr', .70), 'chin/chin-bones-incr': .25, 'nose/nose-hump-incr': .15},
    gesto=gesto(**par('MouthPullUp', .18, -.2), **par('LowerLidUp', .30), **par('UpperLidClosed', .05), NasolabialDeepener=.25, **par('CheekUp', .20), **par('InnerBrowUp', .35), JawDrop=.08),
    piel=dict(foto='young_lightskinned_female_diffuse.png', tinte=(.76, .57, .45), sangre=1.0, relieve=.0012), iris=(.036, .017, .010), edad=.42,
    anorak=(.42, .040, .034), pantalon=(.06, .06, .08), gorro=(.055, .085, .155), bufanda=(.42, .28, .07), guante=(.28, .15, .07))


def rostro(c, q, mira=None, baja=0.0, pelo=(.020, .014, .011)):
    """la cabeza, ya posada: la piel quemada por tres semanas de sol, con la marca clara de las gafas"""
    s = QUIEN[q]
    d = ojo_ref(c) - np.array((0.031, 0.8115, 0.120))
    malla = cara(c, zona=lambda V: (V[:, 1] > 0.60 + d[1]) & (np.abs(V[:, 0]) < 0.16), arruga=arrugas(c, q, s['edad'], seed=3 + len(q)), **s['piel'])
    boca(c)
    ojo(c, mira, s['iris'], baja)
    K.pelo('sienes', c, malla, lambda v: cuero(c)(v) * (v[:, 1] < d[1] + 0.90), 1.8e6, 0.020, lambda v: np.c_[np.sign(v[:, 0]) * 0.1, np.full(len(v), -0.8), np.full(len(v), -0.6)], 0.00008, pelo, 1, 0.22)
    cejas(c, malla, tuple(0.9 * x for x in pelo), grueso=0.0024, dens=1.5e6, largo=0.0070)
    return malla


# ------------------------------------------------------------------ las posturas
A_, B_, C_ = np.array((.045, .752, .16)), np.array((.335, .828, -.10)), np.array((.610, .742, .10))      # dónde está cada cabeza


def pose_a(c):
    p, r = planta(c, A_, 10, 3, 1.6, (-5, -38, 4))
    rl, rr = mano(c, p, 'L'), mano(c, p, 'R')
    p = brazos(c, p, r, {'R': (A_ + (-.215, -.62, .05), (-.8, .1, -.6)), 'L': (A_ + (.20, -.60, .13), (.8, .1, -.6))})
    c.posa(p, 1.0, r)
    return p, r


def pose_b(c):
    p, r = planta(c, B_, -3, -2, 1.5, (-3, -9, -6))
    p.update({'clavicle.L': [('g', Z, 9)], 'clavicle.R': [('g', Z, -9)]})
    rl, rr = mano(c, p, 'L', (20, 26, 16)), mano(c, p, 'R', (20, 26, 16))
    # las dos manos, en los hombros de las otras
    p = brazos(c, p, r, {'R': (A_ + (.128, -.128, -.020), (-.2, .15, -1.0)), 'L': (C_ + (-.105, -.120, -.030), (.4, .1, -1.0))})
    p = orienta(c, p, r, 'R', (-.35, -.55, .76), (-.20, .82, .52), rr)
    p = orienta(c, p, r, 'L', (.35, -.55, .76), (.20, .82, .52), rl)
    c.posa(p, 1.0, r)
    return p, r


def pose_c(c):
    p, r = planta(c, C_, -26, -3, 1.8, (5, -12, 4))
    p.update({'clavicle.R': [('g', Z, -10), ('g', Y, 6)]})
    rl, rr = mano(c, p, 'L'), mano(c, p, 'R', (30, 36, 20), pulgar=(8, 16, 10))
    # la derecha se sube las gafas a la frente
    p = brazos(c, p, r, {'R': (C_ + (-.150, .062, .130), (-.62, -.72, .10)), 'L': (C_ + (.215, -.60, .06), (.8, .1, -.6))})
    p = orienta(c, p, r, 'R', (.62, .74, -.10), (-.42, .30, .86), rr)
    c.posa(p, 1.0, r)
    return p, r


QUE = dict(a=pose_a, b=pose_b, c=pose_c)
CAM = dict(ojo=(.02, .62, 3.20), mira=(.02, .690, 0.0), foco=80)


def figura(q):
    c = Cuerpo(QUIEN[q]['formas'])
    c.nombre = q
    return c, *QUE[q](c)


# ------------------------------------------------------------------ la ropa
def cose_(q, cual):
    c, p, r = figura(q)
    HZ.CINTURA, HZ.HOLGURA, HZ.RECTO = 0.30, 1.12, 0.0                         # pluma y nailon: llena, corta, ceñida abajo
    HZ.TELAS.update(dobla=1.2, tenso=11)
    asentada(c, p, r, 'tres_' + q, cual, cuadros=26, sosten=0.16, encoge=-0.02)


def viste_t(c, q, mira, baja, gaf=None):
    s = QUIEN[q]
    ta = f'../../cache/tres_{q}_%s.npz'
    malla = rostro(c, q, mira, baja)
    # el pelo que se escapa del gorro
    melena(c, malla, [ta % 'anorak'], (.018, .012, .010), largo={'a': .13, 'b': .10, 'c': .17}[q], n=2600, viento=(.75, .30, -.05), rizo=.12, seed=4 + ord(q), grueso=.00026, vol=.010, m=18, sin_flequillo=True)
    gorro3(c, q, s['gorro'])
    if gaf is not None:
        gafas(c, gaf)
    o = K.bufanda(c, seed=ord(q))
    o.data.materials.clear()
    o.data.materials.append(K.material('bufanda', s['bufanda'], 0.95, brillo=0.08, relieve=((420, 0.0018), (70, 0.003)), tinte=0.2, pelusa=0.5))
    P, F, R = lee_tela(ta % 'anorak')
    P = alisa_borde(acolcha(0, P, F, R, c), F)
    mu = np.minimum(*(np.linalg.norm(R - c.cab[f'wrist.{l}'], axis=1) for l in 'LR'))
    F = [f for f in F if min(mu[i] for i in f) > .080]                               # la manga acaba dentro del guante
    tela_ = K.material('anorak', s['anorak'], 0.42, atributo='tono', brillo=0.45, relieve=((800, 0.0003), (38, 0.0016)), tinte=0.10)
    lisa = K.material('cuello', s['anorak'], 0.48, brillo=0.4, relieve=((800, 0.0003), (30, 0.0012)), tinte=0.13)
    o = nueva('anorak', bl(P), F)
    co = np.tile(np.array(s['anorak']), (len(P), 1))
    yy = np.where(np.abs(R[:, 0]) > 0.19, np.abs(R[:, 0]), R[:, 1]) / 0.062        # la costura entre tabique y tabique, más oscura
    co = co * (0.42 + 0.58 * ss(0.0, 0.42, np.abs(np.sin(np.pi * yy))))[:, None]
    K.colorea(o, np.clip(co, 0, 1))
    o.modifiers.new('g', 'SOLIDIFY').thickness = 0.003
    K.pon(o, tela_, 2, 1)
    cuello(c, ta % 'anorak', lisa, ((-.04, -.012, 0.024), (.02, .004, 0.022)))
    # la cremallera y su tapeta: una tira que baja por el pecho pegada a la prenda
    G = c.Rg['spine02']
    ce = c.punto('spine02')
    q_ = suaviza([(.004 * np.sin(9 * y), y, 0) for y in (.17, .08, -.02, -.12, -.24, -.36)], 12)
    from mantos import ribete, sobre
    A, N_ = sobre(P, F, [ce + G @ np.array((x, y, 0)) for x, y, _ in q_], G @ np.array((0, 0, -1.0)), .6)
    k_ = np.ones(9) / 9
    lis = lambda M: np.stack([np.convolve(np.r_[[M[0, i]] * 4, M[:, i], [M[-1, i]] * 4], k_, 'valid') for i in range(3)], 1)
    V_, Q_ = ribete(lis(A) + lis(N_) * .003, lis(N_), .034, .007)
    K.pon(nueva('tapeta', bl(V_), Q_), K.material('tapeta', tuple(0.62 * x for x in s['anorak']), 0.6, brillo=0.3, relieve=((700, 0.0004),), tinte=0.05), 2, 1)
    guante_puesto(c, 'L', s['guante']), guante_puesto(c, 'R', s['guante'])
    return P, F


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.34, .46, .82, 1), .34
    cs = {q: figura(q)[0] for q in QUE}
    lejos = lambda x, y: np.array((x, y, 6.0))
    viste_t(cs['b'], 'b', lejos(-1.2, .75), 0)
    viste_t(cs['a'], 'a', lejos(-4.6, 1.0), 0, gaf=1.0)
    viste_t(cs['c'], 'c', lejos(-3.0, .3), 0, gaf=1.0)
    # el sol, detrás y a la izquierda: perfila de oro; y de frente la nieve, que lo devuelve
    sol((.62, -.34, .70), 11.0, (1.0, .70, .36), 0.8)
    area((-2.2, .95, 1.5), (.3, .7, 0), 1.0, 58, (1.0, .78, .52))
    area((.5, -.7, 1.8), (.3, .6, 0), 2.0, 13, (1.0, .88, .78))
    o, cam = np.array(CAM['ojo'], float), dict(CAM)
    for k, q in enumerate('abc'):
        if f'cara{k}' in sys.argv:
            h = cs[q].punto('head') + (0, .05, 0)
            cam = dict(ojo=h + (o - h) * .55, mira=h, foco=130)
    camara(**cam, W=W, H=H)
    pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'caras':
        out, W, H, mu = sys.argv[2], *map(int, sys.argv[3:6])
        sc = vacia()
        bg = sc.world.node_tree.nodes['Background'].inputs
        bg[0].default_value, bg[1].default_value = (0.20, 0.30, 0.62, 1), 0.55
        for k, q in enumerate('abc'):
            c = Cuerpo(QUIEN[q]['formas'])
            p = dict(QUIEN[q]['gesto'])
            p['neck01'] = [('g', Y, (22, -8, -26)[k])]
            c.posa(p)
            c.raiz = np.array(((k - 1) * 0.225, 0, 0)) - (ojo_ref(c) * (0, 1, 1))
            rostro(c, q)
        sol((-0.75, -0.42, -0.52), 4.2, (1.0, 0.78, 0.52), 1.5)
        area((0, -0.9, 0.9), (0, 0, 0), 1.6, 9.0, (1.0, 0.90, 0.80))
        camara((0.0, -0.02, 2.3), (0.0, -0.005, 0), 105, W, H)
        pases(out, mu)
    elif sys.argv[1] == 'cose':
        cose_(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'monta':
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
