"""cordada.py — 3 de junio de 1950, los últimos pasos: Herzog delante, mirando arriba; Lachenal, doblado sobre el piolet.

    python3 cordada.py cose herzog|lachenal anorak|pantalon
    python3 cordada.py monta ../../salida/cordada.exr W H muestras [cara1|cara2]
"""
import sys

from alpinista import *

PEND = np.tan(np.radians(27))
ZA, ZB = 0.72, -0.98
CRESTA = 1.75


def forma(x, z):
    """la nieve: sube hacia +z, cae hacia el ojo y, por detrás del filo, se acaba"""
    x, z = np.asarray(x, float), np.asarray(z, float)
    y = -0.30 * np.maximum(x - 0.35, 0) ** 1.15 - 0.85 * np.maximum(-x - 0.42 + 0.05 * np.sin(2.2 * z), 0) ** 1.1
    return y - PEND * 1.05 * 0.55 * np.logaddexp(0, (z - CRESTA) / 0.55)


suelo = lambda x, z: PEND * z + forma(x, z)


def pie(x, z, alto=0.055):
    return np.array((x, suelo(x, z) + alto, z))


def pose_a(c):
    p = {'root': [('g', X, 17), ('g', Y, 5)], 'spine05': [('g', X, 4)], 'spine04': [('g', X, 4)], 'spine03': [('g', X, 4), ('g', Y, 3)], 'spine02': [('g', X, 4), ('g', Y, 3)], 'spine01': [('g', X, 3)],
         'neck01': [('g', X, -6), ('g', Y, 4)], 'neck02': [('g', X, -10), ('g', Y, 5)], 'neck03': [('g', X, -11), ('g', Y, 5)], 'head': [('g', X, -12), ('g', Y, 5), ('g', Z, -3)],
         'clavicle.L': [('g', Y, -12)], 'clavicle.R': [('g', Y, 6)]}
    d, dl, _ = dedos(c, 'L', {2: (50, 58, 34), 3: (54, 60, 34), 4: (56, 62, 34), 5: (58, 62, 34)}, pulgar=(10, 26, 24))
    p.update(d)
    d, dr, _ = dedos(c, 'R', {2: (20, 26, 14), 3: (24, 28, 14), 4: (28, 30, 16), 5: (30, 30, 16)}, abre=(0, 3, 0, -3, -7), pulgar=(4, 10, 8))
    p.update(d)
    c.posa(p)
    cad = 0.5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
    a, b = pie(0.12, ZA - 0.27), pie(-0.10, ZA + 0.25)
    r = np.array((0, a[1] + 0.780, ZA + 0.05)) - cad
    p = piernas(c, p, r, {'L': (a, (0.15, 0.1, 1)), 'R': (b, (-0.2, 0.2, 1))})
    p['foot.L'], p['foot.R'] = [('a', (0.10, -0.42, 0.90))], [('a', (-0.10, -0.40, 0.90))]
    p = brazos(c, p, r, {'L': (cima_a() + (0.015, 0.045, -0.085), (0.75, -0.6, -0.4)), 'R': (c.punto('lowerleg01.R') + (0.03, 0.135, -0.10), (-0.9, 0.0, -0.5))})
    p = orienta(c, p, r, 'L', (-0.05, -0.30, 0.95), (0.55, 0.80, 0.2), dl)
    p = orienta(c, p, r, 'R', (0.10, -0.45, 0.88), (-0.35, 0.85, 0.35), dr)
    c.posa(p, 1.0, r)
    return p, r


EJE_A, EJE_B = np.array((-0.06, 1, -0.10)), np.array((0.03, 1, -0.16))
PIE_A = np.array((0.30, suelo(0.30, ZA + 0.52) - 0.26, ZA + 0.52))
PIE_B = np.array((0.04, suelo(0.04, ZB + 0.56) - 0.40, ZB + 0.56))
cima_ = lambda pie_, e: pie_ + e / np.linalg.norm(e) * 0.875
cima_a = lambda: cima_(PIE_A, EJE_A)
cima_b = lambda: cima_(PIE_B, EJE_B)


def pose_b(c):
    p = {'root': [('g', X, 32), ('g', Y, 6)], 'spine05': [('g', X, 6)], 'spine04': [('g', X, 6)], 'spine03': [('g', X, 6), ('g', Y, 2)], 'spine02': [('g', X, 6), ('g', Y, 2)], 'spine01': [('g', X, 5)],
         'neck01': [('g', X, 0), ('g', Y, 4)], 'neck02': [('g', X, -5), ('g', Y, 6)], 'neck03': [('g', X, -7), ('g', Y, 6)], 'head': [('g', X, -8), ('g', Y, 7), ('g', Z, -5)],
         'clavicle.L': [('g', Y, -14)], 'clavicle.R': [('g', Y, 14)]}
    rep = {}
    for l in 'LR':
        d, rep[l], _ = dedos(c, l, {2: (52, 54, 30), 3: (54, 56, 30), 4: (54, 56, 30), 5: (54, 56, 30)}, pulgar=(8, 22, 20))
        p.update(d)
    c.posa(p)
    cad = 0.5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
    a, b = pie(0.14, ZB + 0.16), pie(-0.12, ZB - 0.28)
    r = np.array((0.01, b[1] + 0.775, ZB - 0.03)) - cad
    p = piernas(c, p, r, {'L': (a, (0.25, 0.1, 1)), 'R': (b, (-0.2, 0.1, 1))})
    p['foot.L'], p['foot.R'] = [('a', (0.14, -0.40, 0.90))], [('a', (-0.12, -0.42, 0.90))]
    t = cima_b()
    p = brazos(c, p, r, {'L': (t + (0.045, 0.040, -0.085), (0.9, -0.35, -0.2)), 'R': (t + (-0.045, 0.062, -0.075), (-0.9, -0.35, -0.2))})
    p = orienta(c, p, r, 'L', (-0.30, -0.28, 0.90), (0.35, 0.90, 0.2), rep['L'])
    p = orienta(c, p, r, 'R', (0.30, -0.25, 0.90), (-0.35, 0.90, 0.2), rep['R'])
    c.posa(p, 1.0, r)
    return p, r


CAM = dict(ojo=(5.3, 0.22, 0.75), mira=(0.0, 0.79, -0.16), foco=39)
SOL = (-0.55, 0.62, 0.42)
QUE = dict(herzog=pose_a, lachenal=pose_b)


def atrezo():
    K.nieve(-PEND, [], [], (), x=(-2.2, 6.2), z=(-5.5, 4.2), paso=0.03, forma=forma)
    K.piolet(PIE_A, EJE_A, (0.15, 0, 1))
    K.piolet(PIE_B, EJE_B, (0.95, 0, 0.3))


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.19, 0.31, 0.66, 1), 0.70
    sol(-np.array(SOL), 5.0, (1.0, 0.88, 0.72), 0.8)
    m = []
    for z0, a, b in ((ZA, (0.12, -0.27), (-0.10, 0.25)), (ZB, (0.14, 0.16), (-0.12, -0.28))):
        for x, dz in (a, b):
            m.append((x, z0 + dz + 0.05, 0.095, 0.20, 0, 0.085))
    for k in range(8):                                                                    # la huella que los trae hasta aquí
        m.append((0.13 * (-1) ** k, ZB - 0.72 - 0.44 * k, 0.09, 0.18, 0, 0.09))
    for k in range(3):
        m.append((0.12 * (-1) ** k, ZA - 0.75 - 0.30 * k + 0.0, 0.09, 0.17, 0, 0.07))
    K.nieve(-PEND, m, [], (), x=(-2.2, 6.2), z=(-5.5, 4.2), paso=0.0145, forma=forma)
    cs = {}
    for q, f in QUE.items():
        c = cs[q] = Cuerpo(QUIEN[q]['formas'])
        f(c)
    A, B = cs['herzog'], cs['lachenal']
    viste_a(A, 'herzog', 'cumbre_herzog', baja=-0.06, gaf=1.0)
    viste_a(B, 'lachenal', 'cumbre_lachenal', baja=0.25, capucha=True, gaf=0.0)
    K.piolet(PIE_A, EJE_A, (0.15, 0, 1))
    K.piolet(PIE_B, EJE_B, (0.95, 0, 0.3))
    o = np.array(CAM['ojo'], float)
    cam = dict(CAM)
    for k, c in (('cara1', A), ('cara2', B)):
        if k in sys.argv:
            h = c.punto('head') + (0, 0.02, 0.05)
            cam = dict(ojo=h + (o - h) * 0.45, mira=h, foco=95)
    camara(**cam, W=W, H=H)
    pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        c = Cuerpo(QUIEN[sys.argv[2]]['formas'])
        p, r = QUE[sys.argv[2]](c)
        cosido(c, p, r, 'cumbre_' + sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'monta':
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
