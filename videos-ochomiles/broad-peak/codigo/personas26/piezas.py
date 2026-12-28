"""piezas.py — lo que lleva puesto y lo que tiene alrededor: piel, ojos, pelo, gorro, botas, guantes, mochila, piolet y nieve."""
import bpy
import cv2
import numpy as np

from anorak import *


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
        s = o.modifiers.new('s', 'SUBSURF')
        s.render_levels, s.levels = sub, 0                                         # fino para el color; para anclar pinceladas basta la malla sin subdividir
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
def barba(V, boca=None):
    """0..1: dónde crece la barba, en la cara en reposo. boca: (altura de la boca, altura de la base de la nariz), para que el bigote nazca sobre el labio"""
    x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]
    linea = 0.756 + 0.85 * np.clip(x - 0.034, 0, 1)                      # de la comisura a la patilla
    q = ss(linea + 0.012, linea - 0.010, y) * ss(0.676, 0.692, y) * ss(0.030, 0.050, z) * (y > 0.6) * (y < 0.83)
    if boca:
        b, n = boca
        techo = n + 0.001 - 0.30 * np.clip(x - 0.010, 0, 1)
        q = q * (1 - ss(0.026, 0.020, x) * ss(techo - 0.001, techo + 0.002, y))
        bigote = ss(b + 0.002, b + 0.005, y + 0.25 * np.clip(x - 0.018, 0, 1)) * ss(techo + 0.0015, techo - 0.0015, y) * ss(0.040, 0.032, x) * (z > 0.115) * (0.72 + 0.28 * ss(0, 0.003, x))
        labios = np.exp(-(x / 0.024) ** 4 - ((y - b + 0.0015) / 0.0085) ** 4) * (z > 0.115)
    else:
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


# ------------------------------------------------------------------ gorro y bufanda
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
