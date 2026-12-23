"""bota.py — lo que devuelve el glaciar: una bota de cuero, de las de entonces, asomando del hielo.

    python3 bota.py monta ../../salida/bota.exr W H muestras

Solo la bota: ni restos ni nada que no haga falta enseñar.
"""
import sys

from alpinista import *
import bmesh


def horma():
    """cortes de la bota en reposo: puntera hacia +z, suela en y = 0. Vacía, con la caña abierta y vencida"""
    n = 44
    a = np.arange(n) / n * 2 * np.pi
    su = lambda t, p: np.sign(t) * np.abs(t) ** p
    zs = np.linspace(0, 1, 40)
    V = []
    for q in zs:                                                                # el pie: ancho y alto a lo largo
        z = -0.068 + 0.306 * q
        an = np.interp(q, [0, .06, .25, .45, .68, .86, .96, 1], [.012, .030, .034, .037, .050, .044, .024, .008])
        al = np.interp(q, [0, .06, .25, .45, .62, .80, .95, 1], [.050, .078, .092, .088, .070, .056, .040, .018])
        cx = 0.010 * np.sin(np.pi * q) * (q > .3) + np.interp(q, [0, .5, 1], [0, 0.002, -0.010])
        hu = 0.006 * np.exp(-((q - .60) / .06) ** 2)                            # la arruga del empeine, de tanto andar
        V.append(np.c_[cx + an * su(np.cos(a), .80), 0.016 + 0.5 * al + 0.5 * al * su(np.sin(a), .72) - hu * (np.sin(a) > 0), np.full(n, z)])
    pie = (np.concatenate(V), [[i * n + (j + 1) % n, i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n] for i in range(39) for j in range(n)] + [list(range(n)), list(range(39 * n, 40 * n))[::-1]])
    V = []
    ys = list(np.linspace(0.045, 0.176, 16)) + [0.181, 0.176] + list(np.linspace(0.165, 0.080, 10))
    for k, y in enumerate(ys):
        den = k >= 17
        t = np.clip((y - .045) / .13, 0, 1)
        rx, rz = np.interp(t, [0, .5, 1], [.036, .037, .046]), np.interp(t, [0, .5, 1], [.056, .050, .058])
        cz = np.interp(t, [0, .5, 1], [-.010, -.020, -.022])
        h = 0.0 if not den else 0.0105
        if k == 16:
            h = 0.005
        cae = 0.014 * t ** 2
        q = np.c_[(rx - h) * np.cos(a) + cae + 0.004 * t * np.sin(3 * a + 1), np.full(n, y) - 0.010 * t ** 3 * np.cos(a - .5), cz + (rz - h) * np.sin(a) + 0.005 * t * np.sin(2 * a)]
        V.append(q)
    m = len(ys)
    cana = (np.concatenate(V), [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)] + [list(range(n))[::-1], list(range((m - 1) * n, m * n))])
    # suela gruesa, con cerco
    V = []
    for y, g in ((-0.006, .0035), (0.0, .0055), (0.012, .0060), (0.018, .0050), (0.0185, 0.0)):
        c = []
        for t in np.linspace(0, 2 * np.pi, 90)[:-1]:
            q = 0.5 - 0.5 * np.cos(t)
            z = -0.070 + 0.310 * q
            an = np.interp(q, [0, .03, .10, .25, .45, .68, .86, .96, .99, 1], [.0, .018, .032, .035, .036, .050, .046, .028, .014, 0.0])
            c.append((np.interp(q, [0, .5, 1], [0, 0.004, -0.010]) + np.sign(np.sin(t)) * (an + g * min(1, an / .02)), y, z + g * np.sign(q - .5) * (1 - min(1, an / .03))))
        V.append(np.array(c))
    k = len(V[0])
    suela = (np.concatenate(V), [[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(4) for j in range(k)] + [list(range(k))[::-1], list(range(4 * k, 5 * k))])
    return pie, cana, suela


def cuero_viejo():
    pie, cana, suela = horma()
    V, F = K.une([pie, cana])
    o = nueva('bota', V, F)
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()
    o = K.remalla(o, 0.0038, 6, 0.5)
    return o, suela



def marco(puntera, cana):
    z = np.asarray(puntera, float) / np.linalg.norm(puntera)
    y = np.asarray(cana, float) - z * (np.asarray(cana, float) @ z)
    y /= np.linalg.norm(y)
    return np.stack([np.cross(y, z), y, z], 1)


R = marco((0.84, -0.16, 0.52), (-0.50, 0.80, 0.34))                              # vencida hacia atrás, medio hundida: asoman el empeine, los cordones y la caña abierta
SITIO = np.array((0.02, 0.006, -0.010))
CAM = dict(ojo=(0.0, 0.40, 1.02), mira=(-0.075, 0.068, 0.0), foco=46)


def bota():
    o, suela = cuero_viejo()
    P = K.puntos(o)
    al = P @ R.T + SITIO
    o.data.vertices.foreach_set('co', bl(al).astype(np.float32).ravel())
    r = np.random.default_rng(70)
    f = [(r.normal(size=3) * w, r.random() * 6.28, h) for w, h in ((22, .5), (45, .3), (90, .2), (160, .12))]
    man = sum(h * np.sin(P @ g + z) for g, z, h in f)
    k = np.clip(0.5 + 0.55 * man, 0, 1)[:, None]
    C = np.array((0.115, 0.060, 0.034)) * (1 - k) + np.array((0.30, 0.185, 0.105)) * k
    sal = np.clip(man * 0.9 - 0.45, 0, 1)[:, None]                               # la sal y el hielo han blanqueado el cuero
    C = C + (np.array((0.42, 0.36, 0.29)) - C) * 0.55 * sal
    K.colorea(o, C)
    K.pon(o, K.material('cuero', rug=0.62, atributo='tono', brillo=0.30, relieve=((190, 0.0022), (55, 0.0050), (420, 0.0008)), tinte=0.25), 3, 1)
    V, F = suela
    o = nueva('suela', bl(V @ R.T + SITIO), F)
    K.pon(o, K.material('suela', (0.060, 0.045, 0.036), 0.8, brillo=0.2, relieve=((130, 0.002),), tinte=0.3), 3)
    # tacos de la suela
    par = []
    for z in np.linspace(-0.055, 0.220, 11):
        an = np.interp((z + .07) / .31, [0, .10, .25, .45, .68, .86, .96, 1], [.010, .030, .033, .034, .048, .044, .026, .004]) * 0.86
        for s in (-1, 1):
            par.append(K.caja((s * an * 0.55 + 0.002, -0.0095, z), (an * 0.78, 0.0080, 0.0130), rot(Y, 9 * s)))
    V, F = K.une(par)
    K.pon(nueva('tacos', bl(V @ R.T + SITIO), F), K.material('taco', (0.050, 0.038, 0.032), 0.85, relieve=((130, 0.002),)), 3)
    # ojetes y un cordón deshecho
    from scipy.spatial import cKDTree
    ar = cKDTree(P)
    def en(x, y, z):
        """el punto del cuero más cercano, algo por fuera"""
        i = ar.query((x, y, z))[1]
        return P[i]
    ce = np.array((0.002, 0.07, 0.03))
    oj = [[en(s * 0.017 + 0.003, y, z) for y, z in ((0.075, 0.125), (0.090, 0.098), (0.104, 0.072), (0.120, 0.046), (0.145, 0.036), (0.166, 0.036))] for s in (-1, 1)]
    fu = lambda p: p + 0.004 * (p - ce) / np.linalg.norm(p - ce)
    par, co = [], []
    for s in (0, 1):
        for p in oj[s]:
            d = (p - ce) / np.linalg.norm(p - ce)
            par.append(K.tubo([p - d * 0.001, p + d * 0.0032], [0.0042, 0.0036], 12))
    for i in range(5):
        for s in (0, 1):
            a, b = fu(oj[s][i]), fu(oj[1 - s][i + 1] if i < 4 else oj[1 - s][i])
            m = 0.5 * (a + b); m = m + 0.0055 * (m - ce) / np.linalg.norm(m - ce)
            co.append(K.tubo(suaviza(np.array([a, m, b]), 6), 0.0021, 8))
    sue = suaviza(np.array([fu(oj[1][4]), fu(oj[1][4]) + (0.020, 0.004, 0.018), (0.048, 0.105, 0.036), (0.052, 0.070, 0.050), (0.056, 0.040, 0.078), (0.072, 0.030, 0.090)]), 8)
    co.append(K.tubo(sue, 0.0021, 8))
    V, F = K.une(par)
    K.pon(nueva('ojetes', bl(V @ R.T + SITIO), F), K.material('laton', (0.28, 0.21, 0.13), 0.5, metal=0.7, relieve=((200, 0.001),)), 4)
    V, F = K.une(co)
    K.pon(nueva('cordon', bl(V @ R.T + SITIO), F), K.material('cordon', (0.22, 0.18, 0.13), 0.9, relieve=((600, 0.002),), pelusa=0.3), 4)


def hielo(paso=0.0035):
    """la lengua del glaciar: hielo viejo, en capas, con piedrecillas; la bota queda a medio salir"""
    r = np.random.default_rng(5)
    def forma(x, z):
        d = np.hypot((x - 0.08) / 0.165, (z - 0.020) / 0.105)
        cuna = -0.035 * np.exp(-d ** 2) + 0.022 * np.exp(-((d - 1.25) / 0.30) ** 2)
        capas = 0.010 * np.sin((z * 0.95 + x * 0.25) * 46 + 3 * np.sin(x * 5)) + 0.005 * np.sin((z * 0.95 + x * 0.25) * 103 + 2 * np.sin(x * 9))
        return cuna + capas * np.clip(d - 0.8, 0, 1) - 0.16 * z + 0.24 * x
    K.nieve(0.0, [], [], (), x=(-1.1, 0.9), z=(-0.27, 0.45), paso=paso, forma=lambda x, z: forma(x, z) - 0.0, seed=12)
    o = bpy.context.scene.collection.objects['nieve']
    m = K.material('hielo', (0.30, 0.46, 0.60), 0.20, brillo=0.6, relieve=((90, 0.003), (30, 0.006)), tinte=0.3)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Subsurface Weight'].default_value, b.inputs['Subsurface Scale'].default_value = 0.6, 0.04
    b.inputs['Subsurface Radius'].default_value = (0.15, 0.55, 1.0)
    o.data.materials.clear(); o.data.materials.append(m)
    P = K.puntos(o)
    P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1)
    par = []
    for k in range(46):
        x, z = r.uniform(-0.7, 0.5), r.uniform(-0.24, 0.33)
        if np.hypot((x - 0.08) / 0.17, (z - 0.02) / 0.11) < 1.1:
            continue
        i = np.argmin((P[:, 0] - x) ** 2 + (P[:, 2] - z) ** 2)
        t = r.uniform(0.004, 0.017) * r.random()
        V, F = K.caja(P[i] + (0, 0.2 * t, 0), (t * r.uniform(1, 2), t * r.uniform(.6, 1.2), t * r.uniform(1, 1.8)), rot(r.normal(size=3), r.uniform(0, 180)))
        par.append((V, F))
    V, F = K.une(par)
    o = nueva('grava', bl(V), F)
    o.modifiers.new('b', 'BEVEL').width = 0.0012
    K.pon(o, K.material('grava', (0.16, 0.14, 0.13), 0.8, relieve=((200, 0.002),), tinte=0.4), 7)


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.42, 0.58, 0.90, 1), 0.42
    bota()
    hielo()
    sol((0.72, -0.62, -0.30), 3.4, (1.0, 0.86, 0.68), 1.5)
    camara(**CAM, W=W, H=H)
    pases(ruta, muestras)


if __name__ == '__main__':
    monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
