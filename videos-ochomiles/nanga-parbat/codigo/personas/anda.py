"""anda.py — 3 de julio de 1953: Buhl solo en la Meseta de Plata, visto de lejos. Cuatro momentos del paso.

    python3 anda.py cose 0|1|2|3 anorak|pantalon
    python3 anda.py monta ../../salida/anda_0.exr W H muestras 0
"""
import sys

import buhl as BU
from alpinista import *

# muslo y pierna de cada lado (grados desde la vertical, hacia delante), y la punta del pie. Un paso corto y cansado, de más de siete mil metros
FASE = [dict(L=(24, 10), R=(-13, -26), pie=(-8, 24), mano=(0.05, 0.30)),
        dict(L=(12, -3), R=(6, -44), pie=(0, 30), mano=(-0.04, 0.22)),
        dict(L=(-13, -26), R=(24, 10), pie=(24, -8), mano=(-0.12, 0.10)),
        dict(L=(6, -44), R=(12, -3), pie=(30, 0), mano=(-0.02, 0.22))]
QUIEN['anda'] = dict(BU.QUIEN['buhl'])
PLANTA = 0.0


def pose(c, i):
    f = FASE[i]
    v = lambda g: (0, -np.cos(np.radians(g)), np.sin(np.radians(g)))
    p = {'root': [('g', X, 12), ('g', Y, (6, 0, -6, 0)[i])], 'spine05': [('g', X, 5)], 'spine04': [('g', X, 5)], 'spine03': [('g', X, 5), ('g', Y, (-5, 0, 5, 0)[i])], 'spine02': [('g', X, 5), ('g', Y, (-5, 0, 5, 0)[i])], 'spine01': [('g', X, 4)],
         'neck01': [('g', X, 2)], 'neck02': [('g', X, -3)], 'neck03': [('g', X, -5)], 'head': [('g', X, -5)]}
    for k, l in enumerate('LR'):
        a, b = f[l]
        p[f'upperleg01.{l}'] = p[f'upperleg02.{l}'] = [('a', v(a))]
        p[f'lowerleg01.{l}'] = [('a', v(b))]
        g = np.radians(f['pie'][k] + 20)
        p[f'foot.{l}'] = [('a', (0, -np.sin(g), np.cos(g)))]
    rep = {}
    for l in 'LR':
        d, rep[l], _ = dedos(c, l, {q: (52, 56, 30) for q in (2, 3, 4, 5)}, pulgar=(10, 24, 22))
        p.update(d)
    c.posa(p)
    y = min(c.piel(np.arange(13380))[:, 1])
    r = np.array((0, -y + 0.03, 0))
    c.posa(p, 1.0, r)
    h, k = c.punto('upperarm01.L'), c.punto('upperarm01.R')
    p = brazos(c, p, r, {'L': (h + (0.09, -0.46, 0.16 - f['mano'][0]), (0.5, -0.2, -1)), 'R': (k + (-0.10, -0.40, 0.10 + f['mano'][1]), (-0.6, -0.3, -1))})
    p = orienta(c, p, r, 'R', (0.0, -0.45, 0.88), (-0.5, 0.80, 0.3), rep['R'])
    c.posa(p, 1.0, r)
    return p, r


QUE = {'anda': lambda c: pose(c, int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] == "nada" else 0)}
CAM = dict(ojo=(-9.0, 1.75, -1.2), mira=(0.0, 0.86, 0.05), foco=135)


def monta(W, H, ruta, muestras, i):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.26, 0.42, 0.85, 1), 0.55
    c = Cuerpo(QUIEN['anda']['formas'])
    pose(c, i)
    viste_a(c, 'anda', f'anda_{i}', capucha=False, gaf=0.0, bulto=False, vello=(0.62, 0.0055, (0.105, 0.066, 0.040)))
    m = 0.5 * (c.punto('finger3-1.R') + c.punto('finger3-3.R'))
    pie = np.array((m[0] - 0.02, 0.0, m[2] + (0.16, 0.05, -0.08, 0.05)[i]))
    e = (m - pie) / np.linalg.norm(m - pie)
    K.piolet(m - e * 0.86, e, (0.1, 0, 1))
    sol((0.35, -0.42, -0.84), 4.6, (1.0, 0.90, 0.74), 1.0)
    camara(**CAM, W=W, H=H)
    pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        c = Cuerpo(QUIEN['anda']['formas'])
        p, r = pose(c, int(sys.argv[2]))
        HZ.CINTURA, HZ.HOLGURA, HZ.RECTO = 0.05, 1.12, 1.0
        HZ.TELAS.update(dobla=0.5, tenso=14)
        asentada(c, p, r, 'anda_' + sys.argv[2], sys.argv[3], cuadros=22, sosten=0.08, encoge=0.05)
    elif sys.argv[1] == 'monta':
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]), int(sys.argv[6]))
