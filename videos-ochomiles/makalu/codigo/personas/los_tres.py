"""los_tres.py — 16 de mayo de 1955: Jean Franco, Guido Magnone y el sirdar Gyalzen Norbu, en la cima del Makalu.

    python3 cabezas.py ../../salida/cabezas.exr 1500 640 24             → las caras, a prueba
    python3 los_tres.py pose ../../salida/pose.png                      → las posturas, en arcilla
    python3 los_tres.py cose franco|gyalzen|magnone anorak|pantalon
    python3 los_tres.py monta ../../salida/tres.exr W H muestras [cara0|cara1|cara2|manos]

La web dice quiénes subieron, qué día y que todos volvieron. No dice cómo iban vestidos ni qué hicieron arriba: el abrazo, las caras y
los colores son una interpretación, no un retrato, y ninguno sale de fotografías.
"""
import sys

from alpinista import *
from cara import *
from pelo import acolcha, cuero

F_ = 'macrodetails/'
QUIEN['franco'] = dict(
    formas={F_ + 'caucasian-male-young': 0.42, F_ + 'caucasian-male-old': 0.58, F_ + 'universal-male-young-averagemuscle-averageweight': 0.8, F_ + 'universal-male-young-averagemuscle-minweight': 0.2,
            'head/head-rectangular': 0.45, 'head/head-fat-decr': 0.35, 'nose/nose-hump-incr': 0.45, 'nose/nose-scale-vert-incr': 0.25, 'chin/chin-bones-incr': 0.4,
            **{f'cheek/{q}-cheek-bones-incr': 0.5 for q in 'lr'}, **{f'cheek/{q}-cheek-volume-decr': 0.5 for q in 'lr'}},
    gesto=gesto(**par('MouthPullUp', 1.0, .10), **par('CheekUp', 1.0), **par('LowerLidUp', .60), **par('UpperLidClosed', .26), **par('OuterBrowUp', .15), NasolabialDeepener=.95, UpperLipStretched=.50, JawDrop=.30, UpperLipUp=.20),
    piel=dict(foto='old_lightskinned_male_diffuse.png', tinte=(0.92, 0.80, 0.70), sangre=0.75, sombra=0.25, relieve=0.0014),
    vello=(0.42, 0.0052, (0.150, 0.100, 0.066)), iris=(0.10, 0.12, 0.12),
    anorak=(0.36, 0.215, 0.060), pantalon=(0.10, 0.10, 0.12), gorro=(0.060, 0.075, 0.150), bufanda=(0.40, 0.36, 0.29), guante=(0.33, 0.19, 0.09))
QUIEN['gyalzen'] = dict(
    formas={F_ + 'asian-male-young': 0.50, F_ + 'asian-male-old': 0.50, F_ + 'universal-male-young-averagemuscle-averageweight': 0.7, F_ + 'universal-male-young-averagemuscle-maxweight': 0.12, F_ + 'universal-male-young-averagemuscle-minweight': 0.18,
            'head/head-round': 0.25, **{f'cheek/{q}-cheek-bones-incr': 0.8 for q in 'lr'}},
    gesto=gesto(**par('MouthPullUp', .85, -.06), **par('CheekUp', 1.0), **par('LowerLidUp', .6), **par('UpperLidClosed', .12), NasolabialDeepener=.9, UpperLipStretched=.55, JawDropStretched=.46, UpperLipUp=.10, **par('InnerBrowUp', .25)),
    piel=dict(foto='old_lightskinned_male_diffuse2.png', tinte=(0.60, 0.48, 0.385), sangre=0.35, sombra=0.0, relieve=0.0016),
    vello=(0.10, 0.0045, (0.020, 0.015, 0.012)), iris=(0.022, 0.010, 0.006),
    anorak=(0.30, 0.036, 0.026), pantalon=(0.09, 0.085, 0.10), gorro=(0.46, 0.37, 0.24), bufanda=(0.085, 0.105, 0.23), guante=(0.25, 0.14, 0.07))
QUIEN['magnone'] = dict(
    formas={F_ + 'caucasian-male-young': 0.60, F_ + 'caucasian-male-old': 0.40, F_ + 'universal-male-young-averagemuscle-averageweight': 0.75, F_ + 'universal-male-young-maxmuscle-averageweight': 0.25,
            'head/head-square': 0.35, 'nose/nose-hump-incr': 0.25, 'nose/nose-width1-incr': 0.2, **{f'cheek/{q}-cheek-volume-decr': 0.25 for q in 'lr'}},
    gesto=gesto(**par('MouthPullUp', 1.0, .05), **par('CheekUp', 1.0), **par('LowerLidUp', .7), **par('UpperLidClosed', .34), NasolabialDeepener=1.0, UpperLipStretched=.45, JawDropStretched=.60, UpperLipUp=.12, **par('OuterBrowUp', .3)),
    piel=dict(foto='middleage_lightskinned_male_diffuse.png', tinte=(0.90, 0.74, 0.62), sangre=0.7, sombra=0.35, relieve=0.0014),
    vello=(1.0, 0.0070, (0.045, 0.028, 0.019)), iris=(0.075, 0.040, 0.020),
    anorak=(0.075, 0.095, 0.205), pantalon=(0.13, 0.10, 0.08), gorro=(0.25, 0.032, 0.028), bufanda=(0.34, 0.235, 0.11), guante=(0.38, 0.33, 0.25))


def rostro(c, q, mira=None, baja=0.0, escarcha=0.0):
    """la cabeza entera, ya posada"""
    s = QUIEN[q]
    d = ojo_ref(c) - np.array((0.031, 0.8115, 0.120))
    malla = cara(c, zona=lambda V: (V[:, 1] > 0.60 + d[1]) & (np.abs(V[:, 0]) < 0.16), arruga=arrugas(c, q, s.get('edad', 1.0), seed=len(q)), **s['piel'])
    boca(c)
    ojo(c, mira, s['iris'], baja)
    ba = lambda v: K.barba(v - d * (0, 1, 1))
    abajo = lambda v: np.c_[np.sign(v[:, 0]) * 0.18, np.full(len(v), -1.0), np.full(len(v), 0.30)]
    k, lar, pe = s['vello']
    r = np.random.default_rng(3)
    G = r.normal(size=(9, 3)) * 130
    f = r.random(9) * 6.28
    calva = lambda v: ss(-1.5, 1.0, np.sin(v @ G.T + f).sum(1))                               # ninguna barba de expedición es pareja
    if k:
        K.pelo('barba', c, malla, lambda v: ba(v - (0, 0.006, 0) * (v[:, 1:2] < 9)) * (0.55 + 0.45 * calva(v)), 2.4e6 * k, lar, abajo, 0.00007, pe, 1, 0.42)
    K.pelo('sienes', c, malla, lambda v: cuero(c)(v) * (v[:, 1] < d[1] + 0.90), 1.6e6, 0.013, lambda v: np.c_[np.sign(v[:, 0]) * 0.1, np.full(len(v), -0.7), np.full(len(v), -0.7)], 0.00008, tuple(0.8 * x for x in pe), 1, 0.25)
    cejas(c, malla, tuple(0.8 * x for x in pe), grueso=0.0031, dens=1.5e6, largo=0.0088)
    if escarcha:
        K.pelo('escarcha', c, malla, lambda v: ba(v) * ss(0.045, 0.012, np.abs(v[:, 0])) * ss(0.715, 0.745, v[:, 1] - d[1]), 3.0e6 * escarcha, 0.55 * lar, abajo, 0.00012, (0.62, 0.66, 0.74), 5, 0.6)
    return malla


# ------------------------------------------------------------------ las posturas
def planta(c, cabeza, giro, lado, dobla, cuello):
    """el cuerpo entero colgado de donde tiene que estar la cabeza. giro: hacia dónde mira el pecho; lado: hacia dónde se vence; cuello: (baja, gira, ladea)"""
    p = {'root': [('g', X, 3), ('g', Y, giro), ('g', Z, lado)], **{f'spine0{k}': [('g', Y, 1.0 * np.sign(giro)), ('g', X, dobla * np.cos(np.radians(giro))), ('g', Z, -dobla * np.sin(np.radians(giro)))] for k in (5, 4, 3, 2, 1)}}
    for h, k in (('neck01', .20), ('neck02', .22), ('neck03', .23), ('head', .35)):
        p[h] = [('g', Y, k * cuello[1]), ('g', X, k * cuello[0] * np.cos(np.radians(giro))), ('g', Z, k * cuello[2])]
    p.update(QUIEN_GESTO(c))
    c.posa(p)
    return p, np.asarray(cabeza, float) - c.punto('head')


def QUIEN_GESTO(c):
    return dict(QUIEN[c.nombre]['gesto'])


def mano(c, p, l, curva=(16, 22, 14), abre=(6, 7, 1, -5, -10), pulgar=(-6, 8, 6)):
    d, rep, _ = dedos(c, l, {k: tuple(np.array(curva) * (1 + .08 * (k - 3))) for k in (2, 3, 4, 5)}, abre=abre, pulgar=pulgar)
    p.update(d)
    return rep


GY = np.array((0.015, 0.775, 0.0))                          # la cabeza del sirdar: el punto más alto de la cima es suyo
FR, MG = np.array((-0.250, 0.722, 0.120)), np.array((0.268, 0.742, 0.085))


def pose_gyalzen(c):
    p, r = planta(c, GY, -4, 3, 1.5, (-4, 10, 7))
    p.update({'clavicle.L': [('g', Z, 14)], 'clavicle.R': [('g', Z, -14)]})
    rl, rr = mano(c, p, 'L'), mano(c, p, 'R')
    p = brazos(c, p, r, {'L': (MG + (0.175, -0.135, -0.100), (0.5, 0.3, -0.9)), 'R': (FR + (-0.170, -0.130, -0.090), (-0.5, 0.3, -0.9))})
    p = orienta(c, p, r, 'L', (0.55, -0.62, 0.50), (0.60, 0.75, 0.15), rl)
    p = orienta(c, p, r, 'R', (-0.55, -0.62, 0.50), (-0.60, 0.75, 0.15), rr)
    c.posa(p, 1.0, r)
    return p, r


def pose_franco(c):
    p, r = planta(c, FR, 44, -7, 2.2, (6, 16, -9))
    p.update({'clavicle.L': [('g', Z, 8)], 'clavicle.R': [('g', Y, -8)]})
    rl, rr = mano(c, p, 'L'), mano(c, p, 'R', (6, 9, 6), abre=(10, 9, 2, -6, -13))
    p = brazos(c, p, r, {'R': ((-0.112, 0.398, 0.232), (-0.70, -0.70, 0.35)), 'L': (GY + (0.150, -0.150, -0.105), (0.2, 0.2, -1.0))})
    p = orienta(c, p, r, 'R', (0.78, 0.62, -0.02), (-0.12, 0.16, 0.98), rr)
    p = orienta(c, p, r, 'L', (0.55, -0.50, 0.62), (0.45, 0.80, 0.25), rl)
    c.posa(p, 1.0, r)
    return p, r


def pose_magnone(c):
    p, r = planta(c, MG, -38, 8, 1.8, (-7, -14, 9))
    p.update({'clavicle.R': [('g', Z, -22)], 'clavicle.L': [('g', Y, 8)]})
    rl, rr = mano(c, p, 'L', (16, 22, 14)), mano(c, p, 'R', (22, 30, 18))
    # la derecha, encima del gorro del sirdar; la izquierda, sobre la mano de Franco
    p = brazos(c, p, r, {'R': (GY + (0.052, 0.212, -0.080), (0.30, 0.45, -0.95)), 'L': ((0.048, 0.380, 0.272), (0.80, -0.62, 0.30))})
    p = orienta(c, p, r, 'R', (-0.42, -0.10, 0.90), (0.02, 0.98, 0.10), rr)
    p = orienta(c, p, r, 'L', (-0.84, 0.52, -0.06), (0.06, 0.20, 0.97), rl)
    c.posa(p, 1.0, r)
    return p, r


QUE = dict(franco=pose_franco, gyalzen=pose_gyalzen, magnone=pose_magnone)
CAM = dict(ojo=(0.06, 0.30, 3.30), mira=(0.010, 0.598, 0.0), foco=76)


def figura(q):
    c = Cuerpo(QUIEN[q]['formas'])
    c.nombre = q
    return c, *QUE[q](c)


# ------------------------------------------------------------------ la ropa
def cose_(q, cual):
    c, p, r = figura(q)
    if q == 'gyalzen':                                                       # chaqueta de pluma: llena, corta, ceñida abajo
        HZ.CINTURA, HZ.HOLGURA, HZ.RECTO = 0.30, 1.12, 0.0
        HZ.TELAS.update(dobla=1.2, tenso=11)
        asentada(c, p, r, 'cima_' + q, cual, cuadros=26, sosten=0.16, encoge=-0.02)
    else:                                                                    # blusón de algodón sobre dos jerséis, atado a la cintura por la cuerda
        HZ.CINTURA, HZ.HOLGURA, HZ.RECTO = 0.80, 1.00, 1.0
        HZ.TELAS.update(dobla=0.10, tenso=13)
        asentada(c, p, r, 'cima_' + q, cual, cuadros=30, sosten=0.05, encoge=-0.06)


def gorro3(c, q, col):
    """lana gruesa de ocho cabos, con su vuelta"""
    d = 0.018
    lana = K.material('gorro', col, 0.95, brillo=0.08, relieve=((420, 0.0018), (110, 0.0022)), tinte=0.20, pelusa=0.5)
    casquete(c, lana, 2, baja=-0.10, frente=0.44, holgura=0.012, canal=0.0021, nuca=0.30, sub=2,
             bulto=lambda az, el: 0.0085 * ss(0.44 * max(0, np.cos(az)) ** 1.1 - 0.10 + 0.34, 0.44 * max(0, np.cos(az)) ** 1.1 - 0.10 + 0.28, el) + 0.016 * np.exp(-((el - 1.40) / 0.45) ** 2) + 0.004 * np.sin(3 * az + 2) * (el > .5))


def cuerda(P, m, radio=0.0052, vueltas=95):
    """cuerda de cáñamo de tres cabos"""
    P = suaviza(np.asarray(P, float), 14)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(40, int(L[-1] / 0.0035))
    q = np.linspace(0, L[-1], n)
    P = np.stack([np.interp(q, L, P[:, i]) for i in range(3)], 1)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    u, U_ = np.cross(T[0], (0.3, 0.9, 0.2)), []
    for t in T:
        u = u - t * (u @ t)
        u /= np.linalg.norm(u)
        U_.append(u)
    U_ = np.array(U_)
    W_ = np.cross(T, U_)
    par = []
    for k in range(3):
        a = q * vueltas + k * 2.094
        par.append(K.tubo(P + radio * 0.52 * (np.cos(a)[:, None] * U_ + np.sin(a)[:, None] * W_), radio * 0.62, 7))
    V, F = K.une(par)
    return K.pon(nueva('cuerda', bl(V), F), m, 5)


def viste_3(c, q, mira, baja, gaf=None):
    s = QUIEN[q]
    ta = f'../../cache/cima_{q}_%s.npz'
    rostro(c, q, mira, baja, escarcha={'franco': .07, 'magnone': .05}.get(q, 0))
    gorro3(c, q, s['gorro'])
    if gaf is not None:
        gafas(c, gaf)
    o = K.bufanda(c, seed=len(q))
    o.data.materials.clear()
    o.data.materials.append(K.material('bufanda', s['bufanda'], 0.95, brillo=0.08, relieve=((420, 0.0018), (70, 0.003)), tinte=0.2, pelusa=0.5))
    pluma = q == 'gyalzen'
    P, F, R = lee_tela(ta % 'anorak')
    if pluma:
        P = acolcha(0, P, F, R, c)
    P = alisa_borde(P, F)
    tela_ = K.material('anorak', s['anorak'], 0.50 if pluma else 0.82, atributo='tono', brillo=0.35 if pluma else 0.15, relieve=((800, 0.0003), (38, 0.0016 if pluma else 0.0030)), tinte=0.10)
    lisa = K.material('cuello', s['anorak'], 0.55 if pluma else 0.82, brillo=0.3 if pluma else 0.15, relieve=((800, 0.0003), (30, 0.0012)), tinte=0.13)
    o = nueva('anorak', bl(P), F)
    co = np.tile(np.array(s['anorak']), (len(P), 1))
    if pluma:                                                                 # la costura entre tabique y tabique, más oscura
        yy = np.where(np.abs(R[:, 0]) > 0.19, np.abs(R[:, 0]), R[:, 1]) / 0.062
        co = co * (0.42 + 0.58 * ss(0.0, 0.42, np.abs(np.sin(np.pi * yy))))[:, None]
    else:                                                                     # gastado en los hombros, sucio en los codos
        co = co * (1 + 0.22 * ss(0.45, 0.60, R[:, 1]) - 0.20 * np.exp(-((np.abs(R[:, 0]) - 0.36) / 0.07) ** 2))[:, None]
    K.colorea(o, np.clip(co, 0, 1))
    o.modifiers.new('g', 'SOLIDIFY').thickness = 0.003
    K.pon(o, tela_, 2, 1)
    cuello(c, ta % 'anorak', lisa, ((0.02, 0.004, 0.022), (0.12, 0.004, 0.026)))
    if not pluma:                                                             # el bolsillo del pecho con su solapa, y la tapeta
        os_ = K.material('tapeta', tuple(0.80 * x for x in s['anorak']), 0.82, brillo=0.15, relieve=((700, 0.0004), (55, 0.0030)), tinte=0.13)
        for (x0, x1, y0, y1), g in (((-0.105, 0.105, 0.300, 0.430), 0.0070), ((-0.110, 0.110, 0.392, 0.436), 0.0115), ((-0.020, 0.020, 0.445, 0.62), 0.0075)):
            fuera = lambda R: ~((R[:, 0] > x0) & (R[:, 0] < x1) & (R[:, 1] > y0) & (R[:, 1] < y1) & (R[:, 2] > 0))
            b = viste(ta % 'anorak', os_, 2, g, 1, fuera)
            b.modifiers['g'].offset = 1.0
    guante_puesto(c, 'L', s['guante']), guante_puesto(c, 'R', s['guante'])
    return P, F


def encordados(cs):
    """una vuelta a la cintura, como se hacía entonces, y la comba de cuerda que va de uno a otro"""
    m = K.material('canamo', (0.46, 0.36, 0.22), 0.85, brillo=0.15, relieve=((900, 0.0006),), tinte=0.25)
    ata = {}
    for q, c in cs.items():
        P, F, R = lee_tela(f'../../cache/cima_{q}_anorak.npz')
        b = np.flatnonzero((np.abs(R[:, 1] - 0.216) < 0.012) & (np.abs(R[:, 0]) < 0.22))
        ce = P[b].mean(0)
        an = np.arctan2(R[b, 0], R[b, 2] - R[b, 2].mean())
        for k in range(2):
            t = np.linspace(-np.pi, np.pi, 41)
            L = np.array([np.average(P[b], 0, np.exp(-(np.angle(np.exp(1j * (an - x))) / 0.10) ** 2) + 1e-9) for x in t])
            L = L + (L - ce) / np.linalg.norm(L - ce, axis=1, keepdims=True) * 0.012 + (0, 0.010 * (k - .5), 0)
            cuerda(np.vstack([L[:-1], L[:1]]), m)
        ata[q] = L[20]
    for a, b, h in (('franco', 'gyalzen', .045), ('gyalzen', 'magnone', .06)):
        t = np.linspace(0, 1, 9)[:, None]
        cuerda(ata[a] * (1 - t) + ata[b] * t + np.c_[0 * t, -4 * h * t * (1 - t), 0.16 * t * (1 - t) + 0.01], m)


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.17, 0.29, 0.72, 1), 0.34
    cs = {q: figura(q)[0] for q in QUE}
    ojo_de = lambda q: en_cabeza(cs[q], (0, 0, 0.05))
    viste_3(cs['gyalzen'], 'gyalzen', None, 0.02, gaf=1.0)
    viste_3(cs['franco'], 'franco', ojo_de('gyalzen'), 0)
    P, F = viste_3(cs['magnone'], 'magnone', None, 0.10, gaf=1.0)
    encordados(cs)
    # el sol de primera hora, bajo y de oro (acimut 108°, 24° de altura para quien mira al Everest); el cielo de altura, azul; y la nieve, que alumbra desde abajo
    sol((-0.40, -0.41, -0.82), 3.7, (1.0, 0.76, 0.48), 0.8)
    area((-0.5, -0.9, 1.6), (0, 0.5, 0), 2.2, 15.0, (1.0, 0.88, 0.78))
    area((-1.9, 1.1, -0.9), (-0.2, 0.6, 0), 0.8, 20.0, (0.50, 0.66, 1.0))
    o, cam = np.array(CAM['ojo'], float), dict(CAM)
    for k, h in (('cara0', cs['franco'].punto('head')), ('cara1', cs['gyalzen'].punto('head')), ('cara2', cs['magnone'].punto('head')), ('manos', np.array((0.02, 0.42, 0.28)))):
        if k in sys.argv:
            h = h + (0, 0.05 * (k != 'manos'), 0)
            cam = dict(ojo=h + (o - h) * 0.55, mira=h, foco=130)
    camara(**cam, W=W, H=H)
    pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        cose_(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'monta':
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
