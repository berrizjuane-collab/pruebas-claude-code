"""campo.py — 1937, campo IV: las tiendas desde arriba, de noche, con dieciséis luces dentro.

    python3 campo.py monta ../../salida/campo.exr W H muestras

El número de tiendas y su reparto son del pintor; el de luces, no: una por persona.
"""
import sys

from alpinista import *

TIENDAS = [(-2.75, -0.95, 14, 3), (0.35, -1.55, -9, 3), (3.35, -0.85, 21, 3), (-1.35, 1.75, -16, 3), (1.85, 1.65, 8, 2), (4.75, 2.05, -12, 2)]   # x, z, giro, cuántos duermen
LARGO, ANCHO, ALTO = 2.05, 1.62, 1.18


def suelo(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    return 0.10 * np.sin(0.8 * x + 0.5) * np.cos(0.7 * z) - 0.055 * z + 0.30 * np.maximum(np.abs(x) - 5.2, 0) ** 1.2


def tienda(x, z, giro, n, seed):
    """lona a dos aguas sobre dos palos: se hunde entre costura y costura, y la nieve pesa en los bajos"""
    r = np.random.default_rng(seed)
    G = rot(Y, giro)
    a, b = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(-1, 1, 61), indexing='ij')         # a: de un alero al otro; b: a lo largo
    h = ALTO * (1 - np.abs(a) ** 1.0)
    pa = np.cos(np.pi * b / 2 * 0.98)
    h = h - 0.085 * pa * (1 - 0.5 * np.abs(a)) - 0.060 * np.sin(np.pi * np.abs(a)) * (0.6 + 0.4 * pa)
    w = 0.5 * ANCHO * a * (1 - 0.07 * pa)
    s = sum(0.010 * np.sin(q @ np.stack([a.ravel() * 3, b.ravel() * 3]) + f).reshape(a.shape) for q, f in ((r.normal(size=2) * 1.6, 1.0), (r.normal(size=2) * 3.0, 2.0), (r.normal(size=2) * 5.0, 4.0)))
    V = np.stack([w, h + s, 0.5 * LARGO * b], -1).reshape(-1, 3)
    m = 61
    F = [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(40) for j in range(60)]
    par = [(V, F)]
    for s_ in (-1, 1):                                                                       # los frentes
        t = np.linspace(-1, 1, 25)
        T = np.array([(0.5 * ANCHO * q * k, ALTO * (1 - abs(q)) * k + 0 * k, s_ * 0.5 * LARGO * (1 + 0.015 * (1 - k))) for k in np.linspace(1, 0, 9) for q in t])
        T[:, 1] = np.repeat(np.linspace(1, 0, 9), 25) * 0 + ALTO * (1 - np.tile(np.abs(t), 9)) * np.repeat(np.linspace(1, 0, 9), 25)
        T[:, 0] = np.tile(0.5 * ANCHO * t, 9)
        par.append((T, [[i * 25 + j, i * 25 + j + 1, (i + 1) * 25 + j + 1, (i + 1) * 25 + j] for i in range(8) for j in range(24)]))
    V, F = K.une(par)
    y0 = float(suelo(x, z)) - 0.02
    al = lambda q: np.asarray(q) @ G.T + (x, y0, z)
    o = nueva('lona', bl(al(V)), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = 0.002
    mt = K.material('lona', (0.50, 0.40, 0.24), 0.9, brillo=0.1, relieve=((300, 0.001), (30, 0.006)), tinte=0.16)
    nt = mt.node_tree
    pb = nt.nodes['Principled BSDF']
    tr, mx = nt.nodes.new('ShaderNodeBsdfTranslucent'), nt.nodes.new('ShaderNodeMixShader')
    tr.inputs['Color'].default_value, mx.inputs[0].default_value = (0.95, 0.62, 0.28, 1), 0.55
    sa = next(q for q in nt.nodes if q.type == 'OUTPUT_MATERIAL')
    nt.links.new(pb.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], sa.inputs['Surface'])
    K.pon(o, mt, 2, 0)
    # palos y vientos
    par = [K.tubo(al([(0, 0, s_ * 0.5 * LARGO), (0, ALTO + 0.10, s_ * 0.5 * LARGO)]), 0.018, 8) for s_ in (-1, 1)]
    for s_ in (-1, 1):
        for l in (-1, 1):
            par.append(K.tubo(al([(0, ALTO + 0.02, s_ * 0.5 * LARGO), (l * 0.75, -0.03, s_ * (0.5 * LARGO + 0.75))]), 0.007, 6))
            par.append(K.tubo(al([(l * 0.5 * ANCHO, 0.03, s_ * 0.40), (l * (0.5 * ANCHO + 0.55), -0.03, s_ * 0.52)]), 0.006, 6))
    V, F = K.une(par)
    K.pon(nueva('palos', bl(V), F), K.material('palo', (0.13, 0.09, 0.06), 0.8), 3)
    lu = []
    for k in range(n):
        q = al(((-1) ** k * 0.20, 0.50, (k - (n - 1) / 2) * (1.45 / n)))
        l = bpy.data.lights.new('candil', 'POINT')
        l.energy, l.color, l.shadow_soft_size = 7.5, (1.0, 0.56, 0.22), 0.03
        o = bpy.data.objects.new('candil', l)
        o.location = bl(q)
        bpy.context.scene.collection.objects.link(o)
        lu.append(q)
    return lu


def nieve_(paso):
    m, s = [], []
    for x, z, g, n in TIENDAS:
        G = rot(Y, g)
        for k in range(5):
            q = np.array((0.10 * (-1) ** k, 0, 0.5 * LARGO + 0.30 + 0.34 * k)) @ G.T + (x, 0, z)
            m.append((q[0], q[2], 0.09, 0.15, np.radians(g), 0.07))
    s.append((suaviza(np.array([(-2.6, 0.75, 0), (-0.8, 0.10, 0), (1.0, 0.10, 0), (3.0, 0.55, 0), (6.5, 0.9, 0)], float), 8)[:, :2], 0.26, 0.10))
    s.append((suaviza(np.array([(0.1, 0.1, 0), (-0.2, 2.0, 0), (0.3, 4.8, 0)], float), 8)[:, :2], 0.22, 0.09))
    K.nieve(0.0, m, s, (), x=(-7.5, 8.5), z=(-5.5, 5.5), paso=paso, forma=suelo, seed=37)


CAM = dict(ojo=(0.80, 13.4, 3.6), mira=(0.90, 0.0, 0.42), foco=41)


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.13, 0.20, 0.50, 1), 0.22
    nieve_(0.022)
    lu = []
    for i, t in enumerate(TIENDAS):
        lu += tienda(*t, seed=i + 3)
    sol((0.55, -0.62, 0.50), 0.42, (0.50, 0.64, 1.0), 3.0)
    camara(**CAM, W=W, H=H)
    from bpy_extras.object_utils import world_to_camera_view
    import mathutils
    bpy.context.view_layer.update()
    P = [world_to_camera_view(sc, sc.camera, mathutils.Vector(bl(q))) for q in lu]
    np.save('../../salida/campo_luces.npy', np.array([(p.x, 1 - p.y) for p in P]))
    print('luces', len(P))
    pases(ruta, muestras)


if __name__ == '__main__':
    monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
