"""tienda.py — 23 de septiembre de 2012, 4:45. Una tienda medio enterrada, y dentro un frontal que no se apaga.

    python tienda.py monta ../../salida/tienda.exr W H muestras

No hay nadie a la vista, y es a propósito: murieron once personas. Solo hielo roto, unas hojas en el aire y la luz.
La web cuenta que Glen Plake leía la Biblia con el frontal puesto y que se detuvo dentro del saco y de la tienda, con la lámpara encendida.
"""
import sys

from comun import *

CAM = dict(ojo=(0.0, .62, 3.30), mira=(0.0, .325, 0.0), foco=40)
CEN = np.array((-.60, 0, -.10))                                                    # el centro de la tienda, en el suelo
LUZ = CEN + (.055, .34, .335)


def carpa():
    """un iglú de dos varillas, aplastado por la derecha: la tela cuelga entre los arcos y se tensa donde pesa la nieve"""
    a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 420, endpoint=False), np.linspace(0, np.pi / 2, 150))
    x, y, z = np.cos(b) * np.cos(a), np.sin(b), np.cos(b) * np.sin(a)
    p = 2.4                                                                     # planta casi cuadrada
    k = (np.abs(np.cos(a)) ** p + np.abs(np.sin(a)) ** p) ** (-1 / p)
    x, z = x * k, z * k
    ar = np.minimum(np.abs(np.sin(a - np.pi / 4)), np.abs(np.sin(a + np.pi / 4)))                      # distancia a las varillas
    com = (1 - np.exp(-(ar / .20) ** 2)) * np.sin(2 * b) ** .8
    r = 1 - .115 * com
    from cima import ruido2
    ar2 = ruido2(6 * a / 6.28, b * 2.2, 2.2, 3) * .05 + ruido2(14 * a / 6.28 + 2 * b, b * 1.0, 3.0, 4) * .075 * com + .040 * np.abs(ruido2(9 * a / 6.28 - 3 * b, 3 * b, 2.6, 14)) * com
    teso = .017 * np.sin(26 * a + 7 * np.sin(3 * b)) * np.sin(2 * b) ** 2 * com                        # pliegues que tiran hacia las esquinas
    r = r + ar2 + teso
    P = np.stack([x * r * .74, y * r * .60, z * r * .66], -1)
    hun = np.exp(-((P[..., 0] - .50) / .34) ** 2 - ((P[..., 2] - .10) / .55) ** 2)                      # el lado que ha cedido
    P[..., 1] *= 1 - .44 * hun
    P[..., 0] -= .13 * hun * (P[..., 1] / .5)
    g = np.arange(a.size).reshape(a.shape)
    F = np.stack([g[:-1], g[1:], np.roll(g[1:], -1, 1), np.roll(g[:-1], -1, 1)], -1).reshape(-1, 4)
    m = bpy.data.materials.new('tela')
    m.use_nodes = True
    n = m.node_tree
    for q in list(n.nodes):
        n.nodes.remove(q)
    ou, mx, d, t = (n.nodes.new('ShaderNode' + q) for q in ('OutputMaterial', 'MixShader', 'BsdfDiffuse', 'BsdfTranslucent'))
    d.inputs['Color'].default_value, t.inputs['Color'].default_value = (.55, .24, .055, 1), (.95, .52, .16, 1)
    mx.inputs[0].default_value = .62
    n.links.new(d.outputs[0], mx.inputs[1]), n.links.new(t.outputs[0], mx.inputs[2]), n.links.new(mx.outputs[0], ou.inputs[0])
    o = nueva('carpa', bl(P.reshape(-1, 3) + CEN), F.tolist())
    K.pon(o, m, 2)
    # las varillas, por fuera, y las costuras
    va = []
    for s in (np.pi / 4, 3 * np.pi / 4):
        j = int(round(s / (2 * np.pi) * 420))
        arc = np.concatenate([P[:, j], P[::-1, (j + 210) % 420]]) * 1.012 + CEN
        va.append(K.tubo(arc[2:-2:3], .0062, 8))
    V, F = K.une(va)
    K.pon(nueva('varilla', bl(V), F), K.material('varilla', (.10, .055, .03), .5, brillo=.5), 5)
    return P + CEN


def bloque(seed, t):
    """un pedazo de serac: aristas vivas, caras rotas"""
    r = np.random.default_rng(seed)
    u, v = np.meshgrid(np.linspace(0, np.pi, 60), np.linspace(0, 2 * np.pi, 100, endpoint=False), indexing='ij')
    n = np.stack([np.sin(u) * np.cos(v), np.cos(u), np.sin(u) * np.sin(v)], -1)
    N = r.normal(size=(17, 3))
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    d = r.uniform(.62, 1.0, 17)
    q = np.where((n @ N.T) > 1e-3, d / np.maximum(n @ N.T, 1e-3), 9).min(-1)
    q = np.minimum(q, 1.25)
    from cima import ruido2
    q = q * (1 + .10 * ruido2(n[..., 0] * 2 + n[..., 2], n[..., 1] * 2 + seed, 2.4, seed))
    V = (n * q[..., None]).reshape(-1, 3) * t * r.uniform(.7, 1.3, 3)
    g = np.arange(6000).reshape(60, 100)
    F = np.stack([g[:-1], np.roll(g[:-1], -1, 1), np.roll(g[1:], -1, 1), g[1:]], -1).reshape(-1, 4)
    return V @ rot((1, .3, .2), r.uniform(0, 360)).T, F.tolist()


def monta(W, H, ruta, muestras):
    from cima import ruido2
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.20, .29, .52, 1), .34
    T_ = carpa()
    r = np.random.default_rng(45)
    # la nieve que se ha parado: un oleaje revuelto que se come la tienda por detrás y por la derecha
    x, z = np.meshgrid(np.linspace(-4.2, 4.2, 900), np.linspace(-5.5, 2.9, 700))
    y = .10 + .55 * ruido2(x, z, .55, 5) + .34 * ruido2(x, z, 1.5, 6) + .14 * np.abs(ruido2(x, z, 3.6, 7)) + .07 * ruido2(x, z, 9, 8)
    y += .42 * ss(.0, -3.2, z) + .34 * np.exp(-((x - CEN[0] - .78) / .40) ** 2 - ((z - .05) / .75) ** 2) + .24 * np.exp(-((x - CEN[0] + .80) / .34) ** 2 - ((z + .2) / .7) ** 2)
    de = np.exp(-(((x - CEN[0]) / .60) ** 2 + ((z - CEN[2] - .28) / .62) ** 2) ** 2)
    y = y * (1 - de) + de * (.02 + .10 * ruido2(x, z, 2.5, 9))
    y -= .22 * ss(1.0, 2.6, z)
    g = np.arange(x.size).reshape(x.shape)
    ni = K.material('nieve', (.78, .82, .88), .85, relieve=((16, .012), (70, .006)), brillo=.15)
    K.pon(nueva('nieve', bl(np.stack([x, y, z], -1).reshape(-1, 3)), np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4).tolist()), ni, 20)
    h = lambda a, b: y[np.clip(((b + 5.5) / 8.4 * 699).astype(int), 0, 699), np.clip(((a + 4.2) / 8.4 * 899).astype(int), 0, 899)]
    hi = K.material('hielo', (.60, .72, .84), .45, relieve=((22, .006), (90, .002)), brillo=.45, tinte=.12)
    par_ = {0: [], 1: []}
    for i in range(330):
        a, b = r.uniform(-3.9, 3.9), r.uniform(-4.5, 1.7)
        t = .035 + .20 * r.random() ** 3.2 + .16 * (b < -1.2) * r.random() ** 2
        if abs(a - CEN[0]) < .80 and -.75 < b < .95 and t > .045:
            continue
        if b > .7 and t > .12:
            t = .10
        V, F = bloque(1000 + i, t)
        par_[int(r.random() < .45)].append((V + (a, float(h(np.array(a), np.array(b))) + .25 * t, b), F))
    for k, m in ((0, ni), (1, hi)):
        V, F = K.une(par_[k])
        K.pon(nueva('bloques', bl(V), F, False), m, 21)
    # nieve encima de la tienda
    for i in range(60):
        a, b = CEN[0] + r.uniform(.22, .74), CEN[2] + r.uniform(-.45, .55)
        V, F = bloque(3000 + i, r.uniform(.02, .06))
        K.pon(nueva('terron', bl(V + (a, float(T_[..., 1][np.hypot(T_[..., 0] - a, T_[..., 2] - b) < .05].max(initial=.12)) + .012, b)), F, False), ni, 21)
    # las hojas: nacen junto a la tienda y se las lleva el aire hacia la derecha y arriba
    pap = K.material('papel', (.86, .80, .66), .9, brillo=.05, relieve=((260, .0006),), tinte=.08)
    ca = np.array([(-.02, .42, .55), (.20, .66, .45), (.44, .60, .75), (.62, .90, .35), (.92, 1.02, .55), (1.30, 1.22, .15), (.34, .22, .95), (1.62, 1.06, -.2)])
    for i, c_ in enumerate(ca):
        s, t = np.meshgrid(np.linspace(-1, 1, 24), np.linspace(-1, 1, 30))
        cu = r.uniform(-.9, .9)
        Q = np.stack([.047 * s, .066 * t, .020 * cu * s ** 2 + .016 * np.sin(2.2 * t + i) + .008 * s * t], -1)
        R = rot(Y, r.uniform(-60, 60)) @ rot(X, r.uniform(-65, 65)) @ rot(Z, r.uniform(-80, 80))
        q = np.arange(720).reshape(30, 24)
        K.pon(nueva('hoja', bl(Q.reshape(-1, 3) @ R.T + c_), np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4).tolist()), pap, 6)
    # el frontal, dentro
    def punto(p, w, col, rr):
        l = bpy.data.lights.new('b', 'POINT')
        l.energy, l.color, l.shadow_soft_size = w, col, rr
        o = bpy.data.objects.new('b', l)
        o.location = bl(np.asarray(p)[None])[0]
        sc.collection.objects.link(o)
    punto(CEN + (.0, .22, -.05), 2.2, (1.0, .66, .34), .20)                       # lo que rebota dentro
    punto(LUZ, 3.4, (1.0, .84, .58), .035)
    area((-2.6, 2.4, -1.6), (0, .3, 0), 2.6, 16, (.42, .56, 1.0))
    area((2.2, 2.0, 2.2), (0, .3, 0), 2.6, 5, (.42, .56, 1.0))
    camara(**CAM, W=W, H=H)
    import bpy_extras
    import mathutils
    print('luz', bpy_extras.object_utils.world_to_camera_view(sc, sc.camera, mathutils.Vector(bl(LUZ[None])[0])), flush=True)
    pases(ruta, muestras)


if __name__ == '__main__':
    monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
