"""gaylay.py — julio de 1934: Gaylay pudo bajar y se quedó. Dos hombres sentados contra la nieve, en la tormenta.

    python3 gaylay.py cose gaylay|merkl anorak|pantalon
    python3 gaylay.py monta ../../salida/gaylay.exr W H muestras [cara1|cara2|manos]

Interpretaciones, no retratos: ni las caras ni los colores salen de fotografías. Están vivos y juntos; nada más.
"""
import sys

from alpinista import *

XA, XB = -0.225, 0.245                                   # Gaylay, a la izquierda del cuadro; Merkl, apoyado en él
F_ = 'macrodetails/'
QUIEN['gaylay'] = dict(
    formas={F_ + 'asian-male-young': 0.80, F_ + 'asian-male-old': 0.20, F_ + 'universal-male-young-averagemuscle-averageweight': 0.75, F_ + 'universal-male-young-averagemuscle-minweight': 0.25,
            'head/head-rectangular': 0.25, **{f'cheek/{q}-cheek-bones-incr': 0.6 for q in 'lr'}, **{f'cheek/{q}-cheek-volume-decr': 0.35 for q in 'lr'},
            CARA + 'mouth-open': 0.08, CARA + 'eyebrows-left-inner-up': 0.75, CARA + 'eyebrows-right-inner-up': 0.75, CARA + 'eye-left-closure': 0.12, CARA + 'eye-right-closure': 0.12},
    anorak=(0.205, 0.235, 0.150), pantalon=(0.110, 0.090, 0.075), gorro=(0.36, 0.30, 0.20), bufanda=(0.30, 0.085, 0.065), guante=(0.42, 0.37, 0.28))
QUIEN['merkl'] = dict(
    formas={F_ + 'caucasian-male-young': 0.72, F_ + 'caucasian-male-old': 0.28, F_ + 'universal-male-young-averagemuscle-averageweight': 0.6, F_ + 'universal-male-young-averagemuscle-minweight': 0.4,
            'head/head-rectangular': 0.3, 'nose/nose-hump-incr': 0.3, **{f'cheek/{q}-cheek-volume-decr': 0.8 for q in 'lr'}, **{f'eyes/{q}-eye-bag-incr': 0.6 for q in 'lr'},
            CARA + 'mouth-open': 0.14, CARA + 'eye-left-closure': 0.80, CARA + 'eye-right-closure': 0.80, CARA + 'eyebrows-left-inner-up': 0.5, CARA + 'eyebrows-right-inner-up': 0.5},
    anorak=(0.34, 0.33, 0.31), pantalon=(0.105, 0.115, 0.140), gorro=(0.13, 0.15, 0.19), bufanda=(0.33, 0.31, 0.27), guante=(0.20, 0.16, 0.12))


def sentado(x, giro, tuerce, cuello, dobla=9):
    return {'root': [('g', X, -4), ('g', Y, giro), ('g', Z, tuerce)], 'spine05': [('g', X, dobla)], 'spine04': [('g', X, dobla)], 'spine03': [('g', X, dobla)], 'spine02': [('g', X, dobla - 1)], 'spine01': [('g', X, 0.7 * dobla)],
            **{h: [('g', X, cuello[0]), ('g', Y, cuello[2] / 4), ('g', Z, cuello[1])] for h in ('neck01', 'neck02', 'neck03', 'head')}}


def asienta(c, p, x, z=0.0):
    c.posa(p)
    cad = 0.5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
    return np.array((x, 0.115, z)) - cad


def pose_m(c):
    """Merkl: vencido hacia su compañero, con la cabeza en su hombro"""
    p = sentado(XB, -16, 12, (0.6, 7, -14), 8)
    p.update({'clavicle.L': [('g', Y, -14)], 'clavicle.R': [('g', Y, 14)]})
    rep = {}
    for l in 'LR':
        d, rep[l], _ = dedos(c, l, {2: (26, 30, 18), 3: (28, 32, 18), 4: (30, 32, 18), 5: (30, 32, 18)}, pulgar=(8, 14, 12))
        p.update(d)
    r = asienta(c, p, XB, 0.02)
    p = piernas(c, p, r, {'L': ((XB + 0.15, 0.075, 0.47), (0.28, 1, 0.45)), 'R': ((XB - 0.07, 0.075, 0.50), (-0.06, 1, 0.5))})
    p['foot.L'], p['foot.R'] = [('a', (0.20, -0.60, 0.80))], [('a', (-0.03, -0.60, 0.80))]
    c.posa(p, 1.0, r)
    m = 0.5 * (c.punto('lowerleg01.L') + c.punto('lowerleg01.R'))
    p = brazos(c, p, r, {'L': (m + (0.045, -0.115, -0.085), (1.0, -0.35, 0.05)), 'R': (m + (-0.075, -0.165, -0.105), (-0.9, -0.35, -0.2))})
    p = orienta(c, p, r, 'L', (-0.86, -0.35, 0.36), (0.20, 0.55, 0.80), rep['L'])
    p = orienta(c, p, r, 'R', (0.84, -0.30, 0.44), (-0.20, 0.55, 0.80), rep['R'])
    c.posa(p, 1.0, r)
    return p, r


def pose_g(c):
    """Gaylay: el brazo por detrás de los hombros del otro, la cabeza vuelta hacia él"""
    p = sentado(XA, 14, -4, (1.6, -3.5, 30), 6)
    p.update({'clavicle.L': [('g', Z, 10), ('g', Y, 6)], 'clavicle.R': [('g', Y, 12), ('g', Z, 2)]})
    rep = {}
    d, rep['L'], _ = dedos(c, 'L', {2: (18, 26, 14), 3: (20, 28, 14), 4: (22, 28, 14), 5: (24, 28, 14)}, abre=(4, 5, 1, -4, -8), pulgar=(2, 8, 6))
    p.update(d)
    d, rep['R'], _ = dedos(c, 'R', {2: (30, 34, 18), 3: (32, 36, 18), 4: (34, 36, 18), 5: (36, 36, 18)}, abre=(0, 2, 0, -2, -4), pulgar=(8, 16, 14))
    p.update(d)
    r = asienta(c, p, XA, 0.0)
    p = piernas(c, p, r, {'L': ((XA + 0.08, 0.075, 0.46), (0.10, 1, 0.5)), 'R': ((XA - 0.20, 0.075, 0.40), (-0.42, 1, 0.45))})
    p['foot.L'], p['foot.R'] = [('a', (0.05, -0.60, 0.80))], [('a', (-0.24, -0.60, 0.80))]
    c.posa(p, 1.0, r)
    # la izquierda, en el hombro de Merkl; la derecha, sobre las manos de Merkl
    p = brazos(c, p, r, {'L': (np.array((XB + 0.155, 0.560, -0.005)), (0.35, 0.65, -0.75)), 'R': (np.array((XB - 0.055, 0.330, 0.330)), (-0.55, -0.75, 0.10))})
    p = orienta(c, p, r, 'L', (0.62, -0.62, 0.42), (0.55, 0.62, 0.50), rep['L'])
    p = orienta(c, p, r, 'R', (0.90, -0.10, 0.38), (-0.10, 0.88, 0.42), rep['R'])
    c.posa(p, 1.0, r)
    return p, r


CAM = dict(ojo=(0.34, 0.70, 2.95), mira=(0.10, 0.400, 0.0), foco=50)
QUE = dict(gaylay=pose_g, merkl=pose_m)


def suelo(x, z):
    """un asiento cavado en la ladera: detrás la nieve sube, a los lados se cierra"""
    x, z = np.asarray(x, float), np.asarray(z, float)
    pared = 1.25 * ss(-0.02, -0.62, z + 0.10 * np.sin(2.3 * x + 0.6)) + 0.55 * np.maximum(-z - 0.62, 0)
    lados = 0.42 * ss(0.55, 1.25, x - 0.02) + 0.34 * ss(-0.62, -1.35, x)
    return -0.02 + pared + lados * ss(1.4, 0.2, z) - 0.10 * np.maximum(z - 0.75, 0)


def atrezo():
    K.nieve(0.0, [], [], [(XA, 0.05, 0.34, 0.05), (XB, 0.05, 0.34, 0.05)], x=(-2.6, 2.6), z=(-2.6, 2.3), paso=0.02, forma=suelo, seed=34)


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.26, 0.40, 0.85, 1), 0.13
    K.nieve(0.0, [(XA + 0.08, 0.50, 0.09, 0.17, 0, 0.05), (XA - 0.20, 0.44, 0.09, 0.17, 0.2, 0.05), (XB + 0.15, 0.51, 0.09, 0.17, -0.2, 0.05), (XB - 0.07, 0.54, 0.09, 0.17, 0, 0.05)], [],
            [(XA, 0.05, 0.34, 0.05), (XB, 0.05, 0.34, 0.05)], x=(-2.6, 2.6), z=(-2.6, 2.3), paso=0.011, forma=suelo, seed=34)
    o = bpy.context.scene.collection.objects['nieve']                             # la nieve de noche no rebota luz: así la ropa conserva sus sombras
    o.data.materials.clear(); o.data.materials.append(K.material('nieve_', (0.20, 0.22, 0.27), 0.7, brillo=0.2, relieve=((260, 0.002),)))
    cs = {}
    for q, f in QUE.items():
        c = cs[q] = Cuerpo(QUIEN[q]['formas'])
        f(c)
    G, M = cs['gaylay'], cs['merkl']
    mira = M.punto('head') + (0.0, 0.07, 0.10)
    viste_a(G, 'gaylay', '1934_gaylay', mira=mira, tono='curtida', sombra=0.2, capucha=False, bulto=False, frio=0.5, vello=(0.16, 0.0040, (0.022, 0.016, 0.013)), escarcha=0.05)
    viste_a(M, 'merkl', '1934_merkl', baja=0.5, capucha=True, bulto=False, frio=0.75, vello=(0.60, 0.0062, (0.170, 0.115, 0.070)), escarcha=0.30)
    # la claridad sin sol de una ventisca: alta, por la izquierda; y un poco más tibia solo en las caras, que es lo que hay que ver
    area((-2.3, 1.9, 1.7), (0.05, 0.5, 0.1), 0.8, 150.0, (0.74, 0.84, 1.0))
    area((1.9, 1.1, -0.3), (0.2, 0.6, 0.0), 0.6, 16.0, (0.42, 0.58, 1.0))
    area((-0.35, 1.05, 1.45), (0.03, 0.72, 0.12), 0.30, 6.0, (1.0, 0.80, 0.62))
    o = np.array(CAM['ojo'], float)
    cam = dict(CAM)
    for k, h, f in (('cara1', G.punto('head') + (0, 0.05, 0.05), 110), ('cara2', M.punto('head') + (0, 0.04, 0.05), 110), ('manos', G.punto('wrist.R') + (0.06, 0, 0), 95)):
        if k in sys.argv:
            cam = dict(ojo=h + (o - h) * 0.55, mira=h, foco=f)
    camara(**cam, W=W, H=H)
    pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        c = Cuerpo(QUIEN[sys.argv[2]]['formas'])
        p, r = QUE[sys.argv[2]](c)
        HZ.CINTURA, HZ.HOLGURA = 0.12, 1.05
        HZ.TELAS.update(dobla=0.35, tenso=13)
        asentada(c, p, r, '1934_' + sys.argv[2], sys.argv[3], cuadros=28, sosten=0.12, encoge=0.06)
    elif sys.argv[1] == 'monta':
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
