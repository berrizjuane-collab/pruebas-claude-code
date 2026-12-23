"""alud.py — la ladera se desprende: la fractura arriba, las placas a medio camino y la nube que ya llega.

    python3 alud.py ../../salida/alud.exr W H muestras
"""
import sys

from gente import *

PEND = np.tan(np.radians(33))


def ruido3(P, r, oct=4, f=1.0):
    """ruido suave en 3D: suma de senos girados al azar (sin costuras)"""
    s, a = np.zeros(len(P)), 1.0
    for o in range(oct):
        for _ in range(5):
            k = r.normal(size=3); k *= f * 2 ** o * 1.6 / np.linalg.norm(k)
            s += a * np.sin(P @ k + r.random() * 6.28) / 5
        a *= 0.55
    return s


def esfera(n=40, m=28):
    a, b = np.meshgrid(np.linspace(0, np.pi, m), np.arange(n) / n * 2 * np.pi, indexing='ij')
    V = np.stack([np.sin(a) * np.cos(b), np.cos(a), np.sin(a) * np.sin(b)], -1).reshape(-1, 3)
    return V, [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)]


fract = lambda x: -6.4 + 0.9 * np.sin(0.5 * x + 1.0) + 0.35 * np.sin(1.9 * x) + 0.55 * np.abs(((0.62 * x) % 1) - 0.5) + 0.22 * np.abs(((1.7 * x + .3) % 1) - 0.5) - 0.10 * x


def forma(x, z):
    """por debajo de la fractura falta una placa entera"""
    d = z - fract(x)
    return -0.72 * ss(0.0, 0.10, d) * (1 - 0.45 * ss(3, 9, d))


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.19, 0.30, 0.66, 1), 0.75
    sol(-np.array((0.42, 0.52, -0.58)), 4.6, (1.0, 0.84, 0.66), 1.0)
    K.nieve(PEND, [], [], (), x=(-24, 24), z=(-15, 9), paso=0.045, forma=forma)
    r = np.random.default_rng(1950)
    y0 = lambda x, z: -PEND * z + forma(x, z)
    # las placas: bloques rotos que resbalan, más grandes arriba
    par = []
    R0 = rot(X, np.degrees(np.arctan(PEND)))
    for k in range(330):
        t = r.random() ** 1.1
        x = r.uniform(-13, 13)
        z = fract(x) + 0.35 + 5.6 * t + r.normal() * 0.2
        s = r.uniform(0.35, 1.0) * (1.15 - 0.75 * t)
        V, F = K.caja((0, 0, 0), (s * r.uniform(0.8, 1.7), s * r.uniform(0.30, 0.55), s * r.uniform(0.7, 1.3)), np.eye(3))
        V = V + r.normal(size=V.shape) * 0.10 * s
        G = R0 @ rot(Y, r.uniform(-70, 70)) @ rot(X, r.normal() * (8 + 45 * t)) @ rot(Z, r.normal() * (6 + 40 * t))
        par.append((V @ G.T + (x, y0(x, z) + 0.12 * s + 0.9 * t * r.random() ** 2, z), F))
    V, F = K.une(par)
    o = nueva('placas', bl(V), F, False)
    b = o.modifiers.new('b', 'BEVEL')
    b.width, b.segments = 0.035, 2
    K.pon(o, K.material('nieve2', (0.86, 0.88, 0.92), 0.6, brillo=0.25, relieve=((40, 0.02), (9, 0.05))), 6)
    # la nube: un volumen de verdad. Bolas fundidas, con el borde hinchado como una coliflor, y su superficie
    from skimage.measure import marching_cubes
    import cv2
    ce, ra = [], []
    for k in range(120):
        t = r.random() ** 0.8
        x = min(r.normal() * (4.2 + 3.0 * t) - 1.0, 4.4 - 2.0 * r.random())
        z = 0.0 + 5.6 * t
        R_ = r.uniform(0.6, 1.0) * (0.55 + 1.25 * t)
        ce.append((x, y0(x, z) + R_ * 0.2 + r.random() ** 1.5 * (0.5 + 2.4 * t) * np.exp(-(x / 8.0) ** 2), z)); ra.append(R_)
    ce, ra = np.array(ce), np.array(ra)
    a0, a1 = np.array((-11.0, -7.4, -3.0)), np.array((9.6, 4.6, 9.4))
    h = 0.065
    n = ((a1 - a0) / h).astype(int)
    ej = [a0[k] + h * np.arange(n[k], dtype=np.float32) for k in range(3)]
    D = np.full(n, 9.0, np.float32)
    for c_, R_ in zip(ce, ra):
        q = [slice(max(0, int((c_[k] - R_ * 2 - a0[k]) / h)), int((c_[k] + R_ * 2 - a0[k]) / h) + 1) for k in range(3)]
        g = np.sqrt(sum((np.expand_dims(ej[k][q[k]], [m for m in range(3) if m != k]) - c_[k]) ** 2 for k in range(3))) - R_
        d = D[tuple(q)]
        w = np.clip(0.5 + 0.5 * (d - g) / 0.35, 0, 1)                        # unión suave
        D[tuple(q)] = d * (1 - w) + g * w - 0.35 * w * (1 - w)
    from scipy.ndimage import zoom
    for paso_, alt in ((1.5, 0.70), (0.72, 0.52), (0.34, 0.26), (0.17, 0.15)):     # |ruido|: lóbulos redondos y surcos hondos
        m = np.maximum((n * h / paso_).astype(int) + 4, 4)
        g = r.normal(size=m).astype(np.float32)
        f_ = zoom(g, (n * 1.0 + 0.01) / (n * h / paso_), order=2, mode='nearest', grid_mode=False)[:n[0], :n[1], :n[2]] if paso_ > 0.3 else zoom(g, h and paso_ / h, order=1)[:n[0], :n[1], :n[2]]
        D[:f_.shape[0], :f_.shape[1], :f_.shape[2]] -= alt * 1.2 * np.tanh(np.abs(f_) / 1.2)
    for k in range(3):
        q = [slice(None)] * 3
        for e in (0, -1):
            q[k] = e
            D[tuple(q)] = 1.0
    V, F, *_ = marching_cubes(D, 0.0)
    V = V * h + a0
    F = np.asarray(F)[:, ::-1]
    print('nube', len(V))
    me = bpy.data.meshes.new('nube')
    me.vertices.add(len(V)); me.vertices.foreach_set('co', bl(V).astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32))
    me.update(calc_edges=True); me.validate()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    o = bpy.data.objects.new('nube', me)
    bpy.context.scene.collection.objects.link(o)
    m = K.material('polvo', (0.90, 0.91, 0.94), 1.0, brillo=0.0, sss=0.5, relieve=((14, 0.05), (40, 0.02)))
    m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value = (1, 1, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Scale'].default_value = 0.25
    K.pon(o, m, 8)
    camara((17.0, -0.2, 10.5), (0.0, 0.5, -1.6), 36, W, H)
    pases(ruta, muestras)


if __name__ == '__main__':
    monta(int(sys.argv[2]), int(sys.argv[3]), sys.argv[1], int(sys.argv[4]))
