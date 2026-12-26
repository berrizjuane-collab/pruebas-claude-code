"""piezas.py — lo que lleva puesto y lo que tiene alrededor: piel, ojos, pelo, gorro, botas, guantes, mochila, piolet y nieve."""
import bpy
import cv2
import mathutils
import numpy as np

from anorak import *
from cuerpo import rot


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ materiales
def material(nom, color=(.5, .5, .5), rug=0.7, atributo=None, sss=0.0, brillo=0.3, relieve=(), tinte=0.0, metal=0.0, pelusa=0.0):
    """relieve: [(escala, altura en m)]; tinte: cuánto varía el tono a manchas"""
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = rug, metal
    b.inputs['Specular IOR Level'].default_value = brillo
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.18)
        b.inputs['Subsurface Scale'].default_value = 0.006
    if pelusa:
        b.inputs['Sheen Weight'].default_value = pelusa
    sal = None
    if atributo:
        a = n.new('ShaderNodeAttribute')
        a.attribute_name = atributo
        sal = a.outputs['Color']
    if tinte:
        t = n.new('ShaderNodeTexNoise')
        t.inputs['Scale'].default_value, t.inputs['Detail'].default_value = 9.0, 6.0
        x = n.new('ShaderNodeMix')
        x.data_type, x.blend_type = 'RGBA', 'MULTIPLY'
        x.inputs['Factor'].default_value = 1.0
        r = n.new('ShaderNodeMapRange')
        r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = 1 - tinte, 1 + tinte
        r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = 0.3, 0.7
        l.new(t.outputs[0], r.inputs['Value'])
        if sal is None:
            x.inputs[6].default_value = (*color, 1)
        else:
            l.new(sal, x.inputs[6])
        l.new(r.outputs[0], x.inputs[7])
        sal = x.outputs[2]
    if sal is not None:
        l.new(sal, b.inputs['Base Color'])
    ant = None
    for esc, alt in relieve:
        t = n.new('ShaderNodeTexNoise')
        t.inputs['Scale'].default_value, t.inputs['Detail'].default_value = esc, 4.0
        u = n.new('ShaderNodeBump')
        u.inputs['Distance'].default_value, u.inputs['Strength'].default_value = alt, 1.0
        l.new(t.outputs[0], u.inputs['Height'])
        if ant:
            l.new(ant.outputs[0], u.inputs['Normal'])
        ant = u
    if ant:
        l.new(ant.outputs[0], b.inputs['Normal'])
    return m


def pon(o, m, idx, sub=0):
    o.data.materials.append(m)
    o.pass_index = idx
    if sub:
        o.modifiers.new('s', 'SUBSURF').render_levels = sub
    return o


def colorea(o, C, nom='tono'):
    a = o.data.color_attributes.new(nom, 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.c_[C, np.ones(len(C))].astype(np.float32).ravel())


def remalla(o, voxel, alisado=4, factor=0.5):
    m = o.modifiers.new('r', 'REMESH')
    m.mode, m.voxel_size, m.use_smooth_shade = 'VOXEL', voxel, True
    s = o.modifiers.new('a', 'SMOOTH')
    s.factor, s.iterations = factor, alisado
    d = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(d))
    o.modifiers.clear()
    o.data = me
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    return o


def puntos(o):
    P = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get('co', P)
    return P.reshape(-1, 3)


def une(partes):
    V, F, k = [], [], 0
    for v, f in partes:
        V.append(np.asarray(v))
        F += [[i + k for i in q] for q in f]
        k += len(v)
    return np.concatenate(V), F


def tubo(P, r, n=10, tapas=True):
    """tubo a lo largo de P (m, 3) con radio r (número o por punto)"""
    P = np.asarray(P, float)
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    u = np.cross(T[0], (0.3, 0.9, 0.2))
    V = []
    for i in range(len(P)):
        u = u - T[i] * (u @ T[i])
        u /= np.linalg.norm(u)
        w = np.cross(T[i], u)
        a = np.arange(n) / n * 2 * np.pi
        V.append(P[i] + r[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    V = np.concatenate(V)
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(P) - 1) for j in range(n)]
    if tapas:
        F += [list(range(n))[::-1], list(range((len(P) - 1) * n, len(P) * n))]
    return V, F


def caja(c, t, R=np.eye(3)):
    s = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * np.asarray(t) / 2
    return s @ np.asarray(R).T + c, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]


# ------------------------------------------------------------------ piel
def piel(c, r):
    fb = [f for f in c.G['body'] if all((c.V[i, 1] > 0.60 and abs(c.V[i, 0]) < 0.12) or abs(c.V[i, 0]) > 0.41 for i in f)]
    idx, F = recorta(c.V, fb, np.zeros(len(c.V), bool))
    V, F, W, _ = subdivide(c.V[idx], F, c.W[idx], np.zeros((len(idx), 1)), 1)
    x, y, z = V.T
    ax = np.abs(x)
    b = np.array((0.57, 0.335, 0.225))
    C = np.tile(b, (len(V), 1))
    mez = lambda col, k: C.__setitem__(slice(None), C + (np.array(col) - C) * np.clip(k, 0, 1)[:, None])
    cab = y > 0.6
    # frío y sol de altura: nariz, pómulos, orejas
    d = lambda p, s: np.exp(-(((np.c_[ax, y, z] - p) / s) ** 2).sum(1))
    mez((0.60, 0.20, 0.145), cab * (0.62 * d((0, .775, .172), (.014, .014, .02)) + 0.55 * d((.045, .785, .125), (.02, .016, .03)) + 0.5 * d((.085, .80, .04), (.012, .03, .03))))
    mez((0.33, 0.15, 0.115), cab * 0.55 * d((.031, .8215, .138), (.021, .0045, .02)))              # párpado
    mez((0.40, 0.20, 0.15), cab * 0.45 * d((.030, .803, .135), (.018, .006, .02)))                 # ojeras
    mez((0.47, 0.25, 0.17), cab * 0.35 * d((.0, .84, .15), (.05, .012, .03)))
    boca = d((0, .7515, .158), (.021, .0068, .014))
    mez((0.42, 0.135, 0.115), cab * 1.25 * boca)
    mez((0.05, 0.012, 0.012), cab * ss(0.150, 0.138, z) * (ax < 0.024) * ss(0.728, 0.735, y) * ss(0.772, 0.764, y) * (z > 0.05) * (ax < 0.028))
    mez((0.27, 0.175, 0.135), 0.72 * barba(V))                                                       # sombra de la barba
    man = ~cab
    nud = np.zeros(len(V))
    for l in 'LR':
        for f in range(1, 6):
            for k in (1, 2, 3):
                h = c.cab[f'finger{f}-{k}.{l}']
                nud += 0.75 * np.exp(-((V - h) ** 2).sum(1) / 0.0095 ** 2)
            nud += 1.0 * np.exp(-((V - c.col[f'finger{f}-3.{l}']) ** 2).sum(1) / 0.013 ** 2)
    mez((0.62, 0.225, 0.165), man * np.clip(nud, 0, 0.75))
    o = nueva('piel', bl(c.piel(V=V, W=W)), F)
    colorea(o, C)
    return pon(o, material('piel', rug=0.52, atributo='tono', sss=0.35, brillo=0.38, relieve=((900, 0.0005), (240, 0.0011), (70, 0.0012)), tinte=0.13), 1, 2), (V, F, W)


def barba(V):
    """0..1: dónde crece la barba, en la cara en reposo"""
    x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]
    linea = 0.756 + 0.85 * np.clip(x - 0.034, 0, 1)                      # de la comisura a la patilla
    q = ss(linea + 0.012, linea - 0.010, y) * ss(0.676, 0.692, y) * ss(0.030, 0.050, z) * (y > 0.6) * (y < 0.83)
    bigote = ss(0.7545, 0.7575, y) * ss(0.7705, 0.7670, y) * ss(0.034, 0.028, x) * (z > 0.13) * ss(0.0015, 0.004, x)
    labios = np.exp(-(x / 0.024) ** 4 - ((y - 0.7495) / 0.0105) ** 4) * (z > 0.13)
    return np.clip(np.maximum(q * (1 - labios), bigote), 0, 1) * (x < 0.1)


def pelo(nom, c, malla, mascara, dens, largo, peina, radio, color, seed=1, caos=0.35, puntos_=5):
    """pelos de verdad sobre la piel: cada uno nace en la malla en reposo y se posa con ella"""
    V, F, W = malla
    r = np.random.default_rng(seed)
    T = np.array([(f[0], f[k], f[k + 1]) for f in F for k in range(1, len(f) - 1)])
    pv = mascara(V)
    T = T[pv[T].max(1) > 0.02]
    P = c.piel(V=V, W=W)
    N = normales(P, F)
    a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) / 2
    n = int(a.sum() * dens)
    t = T[r.choice(len(T), n, p=a / a.sum())]
    u = r.random((n, 2))
    u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u)
    w = np.c_[1 - u.sum(1), u][..., None]
    v0, p0, n0 = (V[t] * w).sum(1), (P[t] * w).sum(1), (N[t] * w).sum(1)
    q = r.random(n) < mascara(v0)
    v0, p0, n0 = v0[q], p0[q], n0[q]
    n = len(p0)
    if n == 0:
        return None
    R = c.Rg['head']
    d = peina(v0) @ R.T
    L = largo * r.uniform(0.55, 1.2, n)
    d = d + caos * r.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    s = np.linspace(0, 1, puntos_)[None, :, None]
    Q = p0[:, None] + L[:, None, None] * (0.45 * n0[:, None] * (s - 0.45 * s ** 2) + d[:, None] * (0.35 * s + 0.65 * s ** 2) * 0.9)
    h = bpy.data.hair_curves.new(nom)
    h.add_curves([puntos_] * n)
    h.position_data.foreach_set('vector', bl(Q.reshape(-1, 3)).astype(np.float32).ravel())
    ra = h.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', np.tile(radio * np.linspace(1, 0.35, puntos_), n).astype(np.float32))
    o = bpy.data.objects.new(nom, h)
    bpy.context.scene.collection.objects.link(o)
    return pon(o, material(nom, color, 0.55, brillo=0.25), 1)


def ojos(c, mira):
    for l in 'lr':
        i = np.unique([k for f in c.G[f'helper-{l}-eye'] for k in f])
        P = c.piel(i)
        o0 = P.mean(0)
        R = np.linalg.norm(P - o0, axis=1).max() * 0.985
        g = c.Rg['head'] @ np.array((0, 0, 1.0))
        m = g - 0.34 * (c.Rg['head'] @ np.array((0, 1.0, 0)))                # adonde apunta la cara, y más abajo: ladera abajo
        m /= np.linalg.norm(m)
        a, b = np.meshgrid(np.linspace(0, np.pi, 40), np.arange(48) / 48 * 2 * np.pi, indexing='ij')
        u = np.cross(m, (0, 1, 0))
        u /= np.linalg.norm(u)
        w = np.cross(u, m)
        a, b = a.ravel(), b.ravel()
        V = o0 + R * (np.cos(a)[:, None] * m + np.sin(a)[:, None] * (np.cos(b)[:, None] * u + np.sin(b)[:, None] * w)) * (1 + 0.035 * ss(0.42, 0.2, a))[:, None]
        F = [[i * 48 + j, i * 48 + (j + 1) % 48, (i + 1) * 48 + (j + 1) % 48, (i + 1) * 48 + j] for i in range(39) for j in range(48)]
        C = np.array((0.34, 0.28, 0.255)) + (np.array((0.07, 0.038, 0.022)) - (0.34, 0.28, 0.255)) * ss(0.47, 0.41, a)[:, None]
        C = C + (np.array((0.004, 0.004, 0.005)) - C) * ss(0.21, 0.17, a)[:, None]
        o = nueva('ojo', bl(V), F)
        colorea(o, C)
        pon(o, material('ojo', rug=0.16, atributo='tono', brillo=0.35), 1)
        fb = c.G[f'helper-{l}-eyelashes-1'] + c.G[f'helper-{l}-eyelashes-2']
        i, F = recorta(c.V, fb, np.zeros(len(c.V), bool))
        pon(nueva('pestañas', bl(c.piel(i)), F), material('pestañas', (0.03, 0.018, 0.012), 0.7), 1)


# ------------------------------------------------------------------ gorro y bufanda
def gorro(c):
    fb = [f for f in c.G['body'] if all(c.V[i, 1] > 0.80 for i in f)]
    idx, F = recorta(c.V, fb, np.zeros(len(c.V), bool))
    # se quitan las orejas y la cara: sirve la bóveda del cráneo, como un casquete liso
    n, m = 96, 40
    ce = np.array((0, 0.832, 0.045))
    P = c.V[idx]
    P = P[(P[:, 1] > 0.85) | (np.abs(P[:, 0]) < 0.08)]
    D = P - ce
    dn = D / np.linalg.norm(D, axis=1, keepdims=True)
    V = []
    for i in range(m):
        el = -0.32 + (np.pi / 2 + 0.32) * i / (m - 1)
        for j in range(n):
            az = 2 * np.pi * j / n
            u = np.array((np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)))
            k = dn @ u
            w = np.exp((k - 1) * 260)
            rr = (w * np.linalg.norm(D, axis=1)).sum() / w.sum()
            front = max(0, np.cos(az))
            q = 1 - i / (m - 1)
            sub = (0.012 + 0.040 * front ** 1.2) * q ** 2.2                 # sube en la frente
            doblez = 0.0075 * ss(0.30, 0.24, i / (m - 1))
            canal = 0.0016 * np.cos(az * 34) * (1 - i / (m - 1)) ** 0.5
            flojo = 0.012 * ss(0.55, 1.0, i / (m - 1)) + 0.004 * np.sin(3 * az + 5 * el) * ss(0.35, 0.6, i / (m - 1))
            V.append(ce + u * (rr + 0.007 + doblez + canal + flojo) + (0, sub, 0))
    V = np.array(V)
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)]
    Vp = V @ c.Rg['head'].T + c.Tg['head'] + c.raiz
    o = nueva('gorro', bl(Vp), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = 0.004
    return pon(o, material('lana', (0.33, 0.045, 0.055), 0.95, brillo=0.1, relieve=((380, 0.0016), (90, 0.0025)), tinte=0.22, pelusa=0.4), 2, 1)


def bufanda(c, seed=3):
    r = np.random.default_rng(seed)
    a0, a1 = c.punto('neck01'), c.punto('neck03')
    eje = (a1 - a0) / np.linalg.norm(a1 - a0)
    fr = c.Rg['neck01'] @ np.array((0, 0, 1.0))
    fr = fr - eje * (fr @ eje)
    fr /= np.linalg.norm(fr)
    la = np.cross(eje, fr)
    partes = []
    for k, (alt, rx, rz, gr, fas) in enumerate(((0.004, 0.083, 0.088, 0.030, 0.0), (0.040, 0.078, 0.086, 0.026, 1.3))):
        t = np.linspace(0, 2 * np.pi, 91)[:-1]
        n = 26
        V = []
        o1, o2 = r.random(6) * 6.28, r.random(6) * 6.28
        for ti in t:
            c0 = a0 + eje * (alt + 0.010 * np.sin(ti + fas) - 0.014 * np.cos(ti)) + la * np.sin(ti) * rx + fr * (np.cos(ti) * rz + 0.012)
            u = la * np.sin(ti) + fr * np.cos(ti)
            for j in range(n):
                b = 2 * np.pi * j / n + 0.55 * ti                             # la tela va retorcida
                pl = 1 + 0.17 * np.sin(4 * b + 2 * ti + o1[0]) + 0.10 * np.sin(7 * b - 3 * ti + o1[1]) + 0.07 * np.sin(5 * ti + 2 * b + o1[2])
                bb = 2 * np.pi * j / n
                V.append(c0 + gr * pl * (np.cos(bb) * u * 0.72 + np.sin(bb) * eje * 1.0))
        V, m = np.array(V), len(t)
        partes.append((V, [[i * n + j, i * n + (j + 1) % n, ((i + 1) % m) * n + (j + 1) % n, ((i + 1) % m) * n + j] for i in range(m) for j in range(n)]))
    V, F = une(partes)
    return pon(nueva('bufanda', bl(V), F), material('bufanda', (0.38, 0.33, 0.27), 0.95, brillo=0.1, relieve=((420, 0.0016), (70, 0.003)), tinte=0.2, pelusa=0.4), 2, 1)


# ------------------------------------------------------------------ botas con crampones
def bota(c, l):
    sg = 1 if l == 'L' else -1
    # la horma sale del pie: ancho y alto de cada corte, más el cuero; y la caña sube por encima del tobillo
    pi = c.V[:13380]
    pi = pi[(pi[:, 1] < -0.55) & (pi[:, 0] * sg > 0)]
    pl = pi[pi[:, 1] < pi[:, 1].min() + .10]                                   # cada pie, su horma
    zl, zh = pl[:, 2].min(), pl[:, 2].max()
    zs = np.linspace(zl - 0.021, zh + 0.020, 34)
    zm, zr = .5 * (zs[0] + zs[-1]), .5 * (zs[-1] - zs[0])
    n, V = 28, []
    a = np.arange(n) / n * 2 * np.pi
    datos = []
    for z in zs:
        q = pi[(np.abs(pi[:, 2] - np.clip(z, zl + 0.009, zh - 0.016)) < 0.016) & (pi[:, 1] < -0.735)]
        datos.append((q[:, 0].min(), q[:, 0].max(), q[:, 1].max()))
    D = np.array(datos)
    for h in range(3):
        D[:, h] = np.convolve(np.r_[D[:3, h][::-1], D[:, h], D[-3:, h][::-1]], np.ones(7) / 7, 'valid')
    for z, (x0, x1, y1) in zip(zs, D):
        f = np.sqrt(np.clip(1 - np.maximum(0, (abs(z - zm) - zr + 0.039) / 0.0405) ** 2.4, 0.02, 1))   # puntera y talón redondos
        xm, rx = 0.5 * (x0 + x1), (0.5 * (x1 - x0) + 0.010) * f
        yb, yt = -0.828, min(max(y1 + 0.012, -0.770), -0.735)
        ym, ry = 0.5 * (yb + yt), 0.5 * (yt - yb) * (0.55 + 0.45 * f)
        su = lambda t, p: np.sign(t) * np.abs(t) ** p
        V.append(np.c_[xm + rx * su(np.cos(a), 0.75), ym - (0.5 * (yt - yb) - ry) * 0.6 + ry * su(np.sin(a), 0.62), np.full(n, z)])
    par = [(np.concatenate(V), [[i * n + (j + 1) % n, i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n] for i in range(33) for j in range(n)] + [list(range(n)), list(range(33 * n, 34 * n))[::-1]])]
    V, ys = [], np.linspace(-0.800, -0.635, 12)
    for y in ys:
        q = pi[np.abs(pi[:, 1] - max(y, -0.745)) < 0.034]
        q = q[q[:, 2] < 0.070]
        x0, x1, z0, z1 = q[:, 0].min(), q[:, 0].max(), q[:, 2].min(), q[:, 2].max()
        V.append(np.c_[0.5 * (x0 + x1) + (0.5 * (x1 - x0) + 0.013) * np.cos(a), np.full(n, y), 0.5 * (z0 + z1) + (0.5 * (z1 - z0) + 0.013) * np.sin(a)])
    par.append((np.concatenate(V), [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(11) for j in range(n)] + [list(range(n))[::-1], list(range(11 * n, 12 * n))]))
    V, F = une(par)
    o = nueva('bota', V, F)
    bpy.context.view_layer.objects.active = o
    import bmesh
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(o.data)
    b.free()
    o = remalla(o, 0.0055, 7, 0.5)
    P = puntos(o)
    R, T = c.Rg[f'foot.{l}'], c.Tg[f'foot.{l}'] + c.raiz
    mundo = lambda q: bl(np.asarray(q) @ R.T + T)
    o.data.vertices.foreach_set('co', mundo(P).astype(np.float32).ravel())
    s = (P[:, 1] < -0.800)[:, None]
    arr = 0.5 + 0.5 * np.sin(P[:, 2] * 260 + 9 * np.sin(P[:, 1] * 90))
    C = np.where(s, (0.055, 0.045, 0.04), np.array((0.15, 0.075, 0.04)) * (0.75 + 0.45 * arr[:, None]))
    colorea(o, C)
    pon(o, material('cuero', rug=0.5, atributo='tono', brillo=0.45, relieve=((160, 0.0022), (40, 0.004)), tinte=0.3), 3)
    # crampón: marco, diez puntas y correas
    B = P[P[:, 1] < -0.79][:, [0, 2]]
    h = cv2.convexHull(B.astype(np.float32))[:, 0]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[h, h[:1]], axis=0), axis=1))]
    q = np.linspace(0, d[-1], 61)[:-1]
    hx = np.c_[np.interp(q, d, np.r_[h[:, 0], h[0, 0]]), np.interp(q, d, np.r_[h[:, 1], h[0, 1]])]
    pt = np.c_[hx[:, 0], np.full(60, -0.832), hx[:, 1]]
    par = [tubo(np.r_[pt, pt[:2]], 0.0045, 6)]
    for i in range(0, 60, 6):
        par.append(tubo([pt[i] + (0, 0.02, 0), pt[i], pt[i] + (0, -0.048, 0)], [0.006, 0.0055, 0.0008], 6))
    V, F = une(par)
    pon(nueva('crampon', mundo(V), F), material('hierro', (0.20, 0.20, 0.21), 0.42, metal=0.8, relieve=((200, 0.001),)), 3)
    par = []
    for z0, inc in ((0.075, 0.25), (0.125, 0.0)):                             # correas que abrazan el empeine
        sec = P[np.abs(P[:, 2] - z0 - inc * (P[:, 1] + 0.80)) < 0.007]
        if len(sec) < 8:
            continue
        ce = sec.mean(0)
        an = np.arctan2(sec[:, 0] - ce[0], sec[:, 1] - ce[1])
        g = np.linspace(-np.pi, np.pi, 49)[:-1]
        rr = np.array([np.linalg.norm(sec[np.abs(np.angle(np.exp(1j * (an - a)))) < 0.25] - ce, axis=1).max(initial=0.03) for a in g])
        rr = np.convolve(np.r_[rr[-2:], rr, rr[:2]], np.ones(5) / 5, 'valid') + 0.0025
        y_ = ce[1] + rr * np.cos(g)
        L0 = np.c_[ce[0] + rr * np.sin(g), y_, z0 + inc * (y_ + 0.80)]
        V = np.concatenate([L0 + (0, 0, -0.009), L0 + (0, 0, 0.009)])
        par.append((V, [[i, (i + 1) % 48, 48 + (i + 1) % 48, 48 + i] for i in range(48)]))
    if par:
        V, F = une(par)
        o = nueva('correa', mundo(V), F)
        o.modifiers.new('g', 'SOLIDIFY').thickness = 0.004
        pon(o, material('correa', (0.30, 0.22, 0.13), 0.8), 3)


# ------------------------------------------------------------------ un guante, vacío, con la forma de la mano que ya no está
def guante(c, dedos, l, sitio, giro, seed):
    r = np.random.default_rng(seed)
    p, dorso, ancho = dedos(c, l, {f: tuple(r.uniform(4, 24, 3)) for f in (2, 3, 4, 5)}, abre=(0, 11, 2, -8, -19), pulgar=(-12, 4, 6))
    from copy import copy
    g = copy(c)
    g.posa(p)
    sg = 1 if l == 'L' else -1
    fb = [f for f in c.G['body'] if all(c.V[i, 0] * sg > 0.462 for i in f)]
    idx, F = recorta(c.V, fb, np.zeros(len(c.V), bool))
    V = g.piel(idx)
    V = V + 0.0050 * normales(V, F)
    w, m = c.cab[f'wrist.{l}'], c.cab[f'finger3-1.{l}']
    e1 = (m - w) / np.linalg.norm(m - w)                                    # hacia los dedos
    e3 = dorso - e1 * (dorso @ e1)
    e3 /= np.linalg.norm(e3)
    B = np.stack([np.cross(e3, e1), e3, e1], 1)                              # ancho, dorso (arriba), largo
    L = (V - w) @ B
    # el puño acampanado
    a = np.linspace(0, 2 * np.pi, 25)[:-1]
    par, k = [(L, F)], []
    for z, rx, ry in ((0.012, .036, .028), (-0.02, .042, .034), (-0.06, .050, .036), (-0.095, .054, .034), (-0.098, .047, .028), (-0.05, .040, .026), (0.0, .030, .022)):
        k.append(np.c_[rx * np.cos(a) * (1 + .07 * np.sin(3 * a + z * 60)), ry * np.sin(a) * (1 + .10 * np.sin(2 * a + 1)), np.full(24, z)])
    par.append((np.concatenate(k), [[i * 24 + j, i * 24 + (j + 1) % 24, (i + 1) * 24 + (j + 1) % 24, (i + 1) * 24 + j] for i in range(6) for j in range(24)]))
    V, F = une(par)
    o = nueva('guante', V, F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = 0.004
    o = remalla(o, 0.0038, 5)
    P = 1.12 * puntos(o) @ np.asarray(giro).T + np.asarray(sitio)
    o.data.vertices.foreach_set('co', bl(P).astype(np.float32).ravel())
    return pon(o, material('guante', (0.42, 0.20, 0.075), 0.6, brillo=0.35, relieve=((130, 0.002), (45, 0.004)), tinte=0.25), 4)


# ------------------------------------------------------------------ mochila y piolet
def mochila(sitio, R, seed=5):
    r = np.random.default_rng(seed)
    def bulto(ce, t, e, n=(48, 30), arr=0.012):
        a, b = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, n[1]), np.arange(n[0]) / n[0] * 2 * np.pi, indexing='ij')
        f = lambda x, p: np.sign(x) * np.abs(x) ** p
        V = np.stack([f(np.cos(a), e) * f(np.cos(b), e), f(np.sin(a), e), f(np.cos(a), e) * f(np.sin(b), e)], -1).reshape(-1, 3)
        fs = r.normal(size=(7, 3)) * 14
        q = sum(np.sin(V @ g + r.random() * 6) for g in fs) / 7
        V = V * np.asarray(t) / 2 * (1 + 0.10 * q[:, None]) + arr * np.abs(np.sin(V[:, 1] * 9 + 3 * q))[:, None] * V * 0.5
        F = [[i * n[0] + j, i * n[0] + (j + 1) % n[0], (i + 1) * n[0] + (j + 1) % n[0], (i + 1) * n[0] + j] for i in range(n[1] - 1) for j in range(n[0])]
        return V + ce, F
    lona = material('lona', (0.235, 0.22, 0.135), 0.9, brillo=0.15, relieve=((500, 0.0010), (30, 0.007)), tinte=0.28)
    cue = material('cuero2', (0.17, 0.085, 0.04), 0.55, relieve=((150, 0.002),), tinte=0.3)
    m = lambda V: bl(np.asarray(V) @ np.asarray(R).T + sitio)
    V, F = une([bulto((0, 0.20, 0), (0.34, 0.44, 0.22), 0.55), bulto((0, 0.14, 0.13), (0.23, 0.21, 0.11), 0.6), bulto((0.19, 0.15, 0.0), (0.09, 0.22, 0.15), 0.6),
                bulto((0, 0.43, -0.10), (0.32, 0.05, 0.26), 0.6)])
    pon(nueva('mochila', m(V), F), lona, 5, 1)
    t = np.linspace(0, 1, 24)
    par = []
    for x in (-0.085, 0.085):
        q = np.array([(0.452, -0.05), (0.458, 0.03), (0.435, 0.095), (0.37, 0.128), (0.27, 0.178), (0.17, 0.205), (0.08, 0.185), (0.03, 0.12)])
        P = np.c_[np.full(24, x), np.interp(t * 7, np.arange(8), q[:, 0]), np.interp(t * 7, np.arange(8), q[:, 1])]
        V = np.concatenate([P + (-0.011, 0, 0), P + (0.011, 0, 0)])
        par.append((V, [[i, i + 1, 24 + i + 1, 24 + i] for i in range(23)]))
    V, F = une(par)
    o = nueva('correas', m(V), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = 0.005
    pon(o, cue, 5)


def piolet(pie, eje, frente):
    """de los de 1950: mango recto de madera, cruz de acero forjado"""
    e = np.asarray(eje, float) / np.linalg.norm(eje)
    f = np.asarray(frente, float) - e * (np.asarray(frente, float) @ e)
    f /= np.linalg.norm(f)
    pie = np.asarray(pie, float)
    s = np.linspace(0, 1, 12)[:, None]
    V, F = tubo(pie + e * 0.86 * s, np.linspace(0.0125, 0.016, 12), 14)
    pon(nueva('mango', bl(V), F), material('madera', (0.42, 0.25, 0.12), 0.5, relieve=((60, 0.001),), tinte=0.3), 5)
    top = pie + e * 0.875
    t = np.linspace(0, 1, 16)[:, None]
    pico = top + f * 0.185 * t - e * 0.040 * t ** 2.2
    pala = top - f * 0.115 * t - e * 0.012 * t ** 2
    par = [tubo(pico, np.linspace(0.0105, 0.002, 16), 8), tubo(pala, np.linspace(0.0105, 0.006, 16), 8), tubo([top - e * 0.06, top + e * 0.014], [0.0175, 0.0135], 12)]
    ld = np.cross(e, f)
    par.append(caja(pala[-1] - f * 0.004, (0.056, 0.006, 0.03), np.stack([ld, e, f], 1)))
    V, F = une(par)
    pon(nueva('cruz', bl(V), F), material('acero', (0.36, 0.36, 0.38), 0.32, metal=0.9, relieve=((120, 0.0008),)), 5)


# ------------------------------------------------------------------ nieve
def nieve(pend, marcas, surcos, hoyos=(), x=(-3.2, 3.4), z=(-4.5, 3.2), paso=0.012, seed=9, forma=None, rug=1.0):
    """ladera con costra de viento. marcas: [(x, z, rx, rz, giro, hondo)]; surcos: [(puntos xz, ancho, hondo)]"""
    r = np.random.default_rng(seed)
    nx, nz = int((x[1] - x[0]) / paso), int((z[1] - z[0]) / paso)
    X, Z = np.meshgrid(np.linspace(*x, nx), np.linspace(*z, nz))
    def ru(cx, cz):
        g = r.random((int((z[1] - z[0]) / cz) + 5, int((x[1] - x[0]) / cx) + 5)).astype(np.float32)
        return cv2.remap(g, ((X - x[0]) / cx + 1).astype(np.float32), ((Z - z[0]) / cz + 1).astype(np.float32), cv2.INTER_CUBIC) - 0.5
    Y = 0.075 * ru(1.5, 1.2) + 0.040 * ru(0.60, 0.30) + 0.018 * ru(0.22, 0.09) + 0.006 * ru(0.05, 0.035)
    s = 1 - np.abs(2 * ru(0.42, 0.16))                                       # sastrugi: crestas cortas talladas por el viento
    Y += 0.030 * np.clip(s - 0.62, 0, 1) * 2
    Y *= rug
    for cx, cz, rr, h in hoyos:                                              # hondonadas suaves, sin reborde
        Y -= h * np.exp(-((X - cx) ** 2 + (Z - cz) ** 2) / (rr * rr) * 2)
    for (cx, cz, rx, rz, g, h) in marcas:
        a, b = X - cx, Z - cz
        u, v = a * np.cos(g) - b * np.sin(g), a * np.sin(g) + b * np.cos(g)
        d = np.sqrt((u / rx) ** 2 + (v / rz) ** 2) + 0.16 * ru(0.05, 0.05)
        Y += -h * ss(1.12, 0.70, d) + 0.20 * h * np.exp(-((d - 1.28) / 0.20) ** 2)
    for P, an, h in surcos:
        P = np.asarray(P, float)
        d = np.full(X.shape, 1e9)
        for a, b in zip(P[:-1], P[1:]):
            e = b - a
            t = np.clip(((X - a[0]) * e[0] + (Z - a[1]) * e[1]) / (e @ e), 0, 1)
            d = np.minimum(d, np.hypot(X - a[0] - t * e[0], Z - a[1] - t * e[1]))
        d = d / an + 0.25 * ru(0.06, 0.06)
        Y += -h * ss(1.15, 0.45, d) + 0.35 * h * np.exp(-((d - 1.3) / 0.28) ** 2)
    if forma is not None:
        Y = Y + forma(X, Z)
    P = np.stack([X, Y - pend * Z, Z], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nz - 1), np.arange(nx - 1), indexing='ij')
    k = (i * nx + j).ravel()
    me = bpy.data.meshes.new('nieve')
    F = np.stack([k, k + nx, k + nx + 1, k + 1], 1)
    me.vertices.add(len(P)); me.vertices.foreach_set('co', bl(P).astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32))
    me.update(calc_edges=True); me.validate()
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    o = bpy.data.objects.new('nieve', me)
    bpy.context.scene.collection.objects.link(o)
    pon(o, material('nieve', (0.86, 0.88, 0.92), 0.6, brillo=0.25, relieve=((260, 0.002),)), 6)
    alt = lambda a, b: float(cv2.remap((Y - pend * Z).astype(np.float32), np.array([[(a - x[0]) / (x[1] - x[0]) * (nx - 1)]], np.float32),
                                       np.array([[(b - z[0]) / (z[1] - z[0]) * (nz - 1)]], np.float32), cv2.INTER_LINEAR)[0, 0])
    return alt
