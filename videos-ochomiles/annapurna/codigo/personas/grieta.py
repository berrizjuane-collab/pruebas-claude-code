"""grieta.py — la noche en la grieta: dos hombres muy juntos en el hielo azul. Uno se echa el aliento en las manos desnudas.

    python3 grieta.py cose herzog|lachenal anorak|pantalon
    python3 grieta.py monta ../../salida/grieta.exr W H muestras [cerca]
"""
import sys

from alpinista import *

XA, XB = -0.215, 0.235                                   # Herzog, a la izquierda del cuadro; su compañero, a la derecha


def formas(q):
    f = dict(QUIEN[q]['formas'])
    if q == 'lachenal':
        f.update({CARA + 'eye-left-closure': 0.75, CARA + 'eye-right-closure': 0.75, CARA + 'mouth-open': 0.10})
    else:
        f.update({CARA + 'mouth-open': 0.30, CARA + 'eye-left-closure': 0.25, CARA + 'eye-right-closure': 0.25})
    return f


def sentado(c, x, giro, tuerce, cuello, rod=(0.15, 0.15)):
    return {'root': [('g', X, -4), ('g', Y, giro), ('g', Z, tuerce)], 'spine05': [('g', X, 9)], 'spine04': [('g', X, 9)], 'spine03': [('g', X, 9)], 'spine02': [('g', X, 8)], 'spine01': [('g', X, 6)],
            'neck01': [('g', X, cuello[0]), ('g', Z, cuello[1])], 'neck02': [('g', X, cuello[0]), ('g', Z, cuello[1])], 'neck03': [('g', X, cuello[0]), ('g', Z, cuello[1])], 'head': [('g', X, cuello[0]), ('g', Z, cuello[1]), ('g', Y, cuello[2])]}


def asienta(c, p, x):
    c.posa(p)
    cad = 0.5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
    return np.array((x, 0.115, 0.0)) - cad


def pose_a(c):
    p = sentado(c, XA, 8, 3, (-5, -2, 5))
    p.update({'clavicle.L': [('g', Y, -16), ('g', Z, -4)], 'clavicle.R': [('g', Y, 16), ('g', Z, 4)]})
    rep = {}
    for l in 'LR':
        d, rep[l], _ = dedos(c, l, {2: (18, 28, 18), 3: (22, 30, 18), 4: (26, 32, 20), 5: (30, 34, 20)}, abre=(0, 1, 0, -1, -2), pulgar=(8, 14, 12))
        p.update(d)
    r = asienta(c, p, XA)
    p = piernas(c, p, r, {'L': ((XA + 0.10, 0.075, 0.44), (0.18, 1, 0.55)), 'R': ((XA - 0.17, 0.075, 0.42), (-0.30, 1, 0.5))})
    p['foot.L'], p['foot.R'] = [('a', (0.06, -0.60, 0.80))], [('a', (-0.18, -0.60, 0.80))]
    c.posa(p, 1.0, r)
    # las manos, delante de la boca
    bo = en_cabeza(c, [(0, -0.062, 0.045)])[0]
    fr = c.Rg['head'] @ Z
    la = c.Rg['head'] @ X
    ab = c.Rg['head'] @ Y
    p = brazos(c, p, r, {'L': (bo + 0.075 * fr + 0.050 * la - 0.135 * ab, (0.55, -0.9, 0.1)), 'R': (bo + 0.085 * fr - 0.050 * la - 0.140 * ab, (-0.55, -0.9, 0.1))})
    p = orienta(c, p, r, 'L', 0.93 * ab - 0.24 * la - 0.02 * fr, 0.80 * la + 0.62 * fr, rep['L'])
    p = orienta(c, p, r, 'R', 0.93 * ab + 0.24 * la - 0.02 * fr, -0.80 * la + 0.62 * fr, rep['R'])
    c.posa(p, 1.0, r)
    return p, r


def pose_b(c):
    p = sentado(c, XB, -14, 8, (-3.5, 6, -9))
    p.update({'clavicle.L': [('g', Y, -14)], 'clavicle.R': [('g', Y, 14)]})
    rep = {}
    for l in 'LR':
        d, rep[l], _ = dedos(c, l, {2: (26, 30, 18), 3: (28, 32, 18), 4: (30, 32, 18), 5: (30, 32, 18)}, pulgar=(8, 14, 12))
        p.update(d)
    r = asienta(c, p, XB)
    p = piernas(c, p, r, {'L': ((XB + 0.13, 0.075, 0.43), (0.22, 1, 0.5)), 'R': ((XB - 0.09, 0.075, 0.45), (-0.10, 1, 0.5))})
    p['foot.L'], p['foot.R'] = [('a', (0.16, -0.60, 0.80))], [('a', (-0.05, -0.60, 0.80))]
    c.posa(p, 1.0, r)
    m = 0.5 * (c.punto('lowerleg01.L') + c.punto('lowerleg01.R'))
    p = brazos(c, p, r, {'L': (m + (0.150, -0.030, 0.135), (1.0, -0.15, 0.15)), 'R': (m + (-0.125, -0.120, 0.095), (-0.9, -0.3, -0.2))})
    p = orienta(c, p, r, 'L', (-0.90, -0.38, 0.05), (0.10, 0.25, 0.95), rep['L'])
    p = orienta(c, p, r, 'R', (0.92, -0.12, 0.25), (-0.20, 0.25, 0.95), rep['R'])
    c.posa(p, 1.0, r)
    return p, r


CAM = dict(ojo=(0.10, 0.62, 2.70), mira=(-0.02, 0.585, 0.0), foco=38)
QUE = dict(herzog=pose_a, lachenal=pose_b)


def hielo(sg, seed):
    """una pared: capas de años, flautas verticales y salientes; se cierra hacia arriba"""
    import cv2
    r = np.random.default_rng(seed)
    y, z = np.linspace(-0.4, 7.5, 560), np.concatenate([np.linspace(-14, -1.5, 380, endpoint=False), np.linspace(-1.5, 2.2, 420)])
    Yy, Zz = np.meshgrid(y, z, indexing='ij')
    def ru(cy, cz):
        g = r.random((int(np.ptp(y) / cy) + 6, int(np.ptp(z) / cz) + 6)).astype(np.float32)
        m = [((Zz + 14) / cz + 1).astype(np.float32), ((Yy + 0.4) / cy + 1).astype(np.float32)]
        return cv2.remap(g, *m, cv2.INTER_CUBIC) - 0.5
    an = 0.95 - 0.115 * Yy + 0.05 * np.maximum(Zz, 0) + 0.10 * np.maximum(-Zz - 1, 0) * 0.35
    eje_ = 0.42 * np.sin(Zz * 0.42 + 0.35) - 0.42 * np.sin(0.35)
    a = sg * np.maximum(an, 0.10) + eje_ + sg * (0.42 * ru(1.6, 1.3) + 0.20 * ru(2.4, 0.38) + 0.10 * ru(0.45, 0.6) + 0.040 * ru(0.5, 0.10) + 0.020 * np.sin(Yy * 21 + 7 * ru(1.5, 1.2)) + 0.012 * ru(0.05, 0.06))
    P = np.stack([a, Yy, Zz], -1).reshape(-1, 3)
    n, m = Yy.shape
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij')
    k = (i * m + j).ravel()
    F = np.stack([k, k + 1, k + m + 1, k + m] if sg > 0 else [k, k + m, k + m + 1, k + 1], 1)
    me = bpy.data.meshes.new('hielo')
    me.vertices.add(len(P)); me.vertices.foreach_set('co', bl(P).astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32))
    me.update(calc_edges=True); me.validate()
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    o = bpy.data.objects.new('hielo', me)
    bpy.context.scene.collection.objects.link(o)
    m_ = K.material('hielo', (0.16, 0.36, 0.62), 0.22, brillo=0.55, relieve=((60, 0.004), (14, 0.012)), tinte=0.25)
    b = m_.node_tree.nodes['Principled BSDF']
    b.inputs['Subsurface Weight'].default_value, b.inputs['Subsurface Scale'].default_value = 0.6, 0.12
    b.inputs['Subsurface Radius'].default_value = (0.15, 0.55, 1.0)
    K.pon(o, m_, 7)


def suelo(x, z):
    return -0.02 + 0.05 * np.maximum(np.abs(x) - 0.35, 0) ** 1.0


def atrezo():
    K.nieve(0.0, [], [], [(XA, 0, 0.3, 0.02), (XB, 0, 0.3, 0.02)], x=(-1.6, 1.6), z=(-6, 2.4), paso=0.02, forma=suelo)
    hielo(1, 4), hielo(-1, 8)


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.30, 0.50, 0.95, 1), 0.55
    atrezo()
    cs = {}
    for q, f in QUE.items():
        c = cs[q] = Cuerpo(formas(q))
        f(c)
    A, B = cs['herzog'], cs['lachenal']
    viste_a(A, 'herzog', 'grieta_herzog', baja=0.42, guantes=False, bulto=False, frio=0.9)
    viste_a(B, 'lachenal', 'grieta_lachenal', baja=0.5, capucha=True, bulto=False, frio=0.8)
    # la luz baja por la rendija: fría y vertical; y un reflejo muy tenue, casi de vela, que solo toca las caras
    area((-0.55, 3.6, 1.5), (-0.05, 0.55, 0.05), 0.55, 190.0, (0.66, 0.82, 1.0))
    area((0.5, 5.5, -4.0), (0.0, 1.5, -3.6), 1.6, 330.0, (0.45, 0.72, 1.0))
    area((0.30, 0.55, 1.5), (0.0, 0.75, 0.2), 0.25, 3.6, (1.0, 0.72, 0.46))
    cam = dict(CAM)
    if 'cerca' in sys.argv:
        cam = dict(ojo=(0.05, 0.86, 1.9), mira=(0.0, 0.80, 0.1), foco=58)
    camara(**cam, W=W, H=H)
    pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        c = Cuerpo(formas(sys.argv[2]))
        p, r = QUE[sys.argv[2]](c)
        asentada(c, p, r, 'grieta_' + sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'monta':
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
