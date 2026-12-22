"""taller.py — herramientas de carpintero para Blender: mallas desde numpy, barridos, barras con canto gastado y materiales.

Todo va en metros. Ejes del mundo: X = oeste (derecha), Y = sur (hacia la montaña), Z = arriba.
"""
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

import texturas

F32 = np.float32
TEX = texturas.DIR


# ---------------------------------------------------------------- mallas
def malla(nombre, V, F4=None, F3=None, uv=None, mats=(), mi=None, suave=True, attr=None, M=None):
    """V (n,3); caras de 4 y de 3 vértices (en ese orden); uv: una por esquina, en el mismo orden"""
    V = np.asarray(V, F32).reshape(-1, 3)
    if M is not None:
        M = np.array(M, float)
        V = (V @ M[:3, :3].T + M[:3, 3]).astype(F32)
    F4 = np.zeros((0, 4), np.int32) if F4 is None else np.asarray(F4, np.int32).reshape(-1, 4)
    F3 = np.zeros((0, 3), np.int32) if F3 is None else np.asarray(F3, np.int32).reshape(-1, 3)
    me = bpy.data.meshes.new(nombre)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.ravel())
    idx = np.concatenate([F4.ravel(), F3.ravel()])
    me.loops.add(len(idx))
    me.loops.foreach_set('vertex_index', idx)
    n = len(F4) + len(F3)
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.concatenate([np.arange(len(F4)) * 4, len(F4) * 4 + np.arange(len(F3)) * 3]).astype(np.int32))
    if mi is not None:
        me.polygons.foreach_set('material_index', np.asarray(mi, np.int32))
    if uv is not None:
        me.uv_layers.new(name='UV').data.foreach_set('uv', np.asarray(uv, F32).ravel())
    for k, a in (attr or {}).items():
        a = np.asarray(a, F32)
        if a.ndim == 1:
            me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', a)
        else:
            me.attributes.new(k, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[a, np.ones(len(a), F32)].astype(F32).ravel())
    me.update(calc_edges=True)
    if suave:
        me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def rejilla(nu, nv, desfase=0, cierra_v=False):
    """caras de una rejilla nu × nv (u = filas)"""
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv if cierra_v else nv - 1), indexing='ij')
    a = i * nv + j
    b = i * nv + (j + 1) % nv
    return np.stack([a, b, b + nv, a + nv], -1).reshape(-1, 4) + desfase


def loft(C, U, V, P, tapas=True, cierra=True, luv=(1.0, 1.0), duv=(0.0, 0.0), testa=0.26):
    """barre la sección P (m,2) o (n,m,2) por los centros C con ejes U, V.
    uv: metros a lo largo / luv[0], metros de perímetro / luv[1]. Las tapas usan el material 1."""
    C, U, V = (np.asarray(x, float) for x in (C, U, V))
    n = len(C)
    P = np.asarray(P, float)
    if P.ndim == 2:
        P = np.repeat(P[None], n, 0)
    m = P.shape[1]
    X = C[:, None] + P[..., :1] * U[:, None] + P[..., 1:] * V[:, None]
    F4 = rejilla(n, m, 0, cierra)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    ref = P[n // 2]
    q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.r_[ref, ref[:1]], axis=0), axis=1))])
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if cierra else m - 1), indexing='ij')
    uv = np.stack([np.stack([s[i], q[j]], -1), np.stack([s[i], q[j + 1]], -1), np.stack([s[i + 1], q[j + 1]], -1), np.stack([s[i + 1], q[j]], -1)], 2)
    uv = uv.reshape(-1, 2) / np.array(luv) + np.array(duv)
    X = X.reshape(-1, 3)
    F3, uv3 = np.zeros((0, 3), int), np.zeros((0, 2))
    if tapas and cierra:
        e = len(X)
        X = np.r_[X, C[:1] + P[0].mean(0)[0] * U[:1] + P[0].mean(0)[1] * V[:1], C[-1:] + P[-1].mean(0)[0] * U[-1:] + P[-1].mean(0)[1] * V[-1:]]
        j = np.arange(m)
        k = (j + 1) % m
        b = (n - 1) * m
        F3 = np.r_[np.stack([np.full(m, e), k, j], -1), np.stack([np.full(m, e + 1), b + j, b + k], -1)]
        c0, c1 = P[0].mean(0), P[-1].mean(0)
        t = lambda p: p / testa + 0.5 + np.array(duv) % 0.13
        uv3 = np.r_[np.stack([t(np.repeat(c0[None], m, 0)), t(P[0][k]), t(P[0][j])], 1), np.stack([t(np.repeat(c1[None], m, 0)), t(P[-1][j]), t(P[-1][k])], 1)].reshape(-1, 2)
    return X, F4, F3, np.r_[uv, uv3], np.r_[np.zeros(len(F4), int), np.ones(len(F3), int)]


def ejes(C, arriba=(0, 0, 1)):
    """marcos de una curva: U a la derecha, V arriba (perpendiculares a la tangente), sin torsión"""
    C = np.asarray(C, float)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    V = np.empty_like(C)
    v = np.asarray(arriba, float)
    for i in range(len(C)):
        v = v - T[i] * (v @ T[i])
        v /= np.linalg.norm(v)
        V[i] = v
    return np.cross(T, V), V


def _ruido(rng, n, nudos_):
    k = max(int(nudos_), 2) + 3
    x = np.linspace(1, k - 2, n)
    g = rng.normal(0, 1, k + 1)
    i = x.astype(int)
    t = x - i
    t = t * t * (3 - 2 * t)
    return g[i] * (1 - t) + g[i + 1] * t


def perfil(a, g, r=0.003):
    """rectángulo a × g con los cantos matados; empieza en la esquina de arriba a la izquierda. → puntos, canto 0..1"""
    r = min(r, 0.3 * min(a, g))
    p = min(r + 0.007, 0.45 * min(a, g))
    P, c = [], []
    esq = [(-a / 2, g / 2, 1, 0, 0, -1), (a / 2, g / 2, 0, -1, -1, 0), (a / 2, -g / 2, -1, 0, 0, 1), (-a / 2, -g / 2, 0, 1, 1, 0)]
    for (x, y, sx, sy, ex, ey) in esq:                    # s = hacia dónde sigue el recorrido, e = de dónde viene
        for d, k in ((p, 0.0), (r, 0.7)):
            P.append((x + ex * d, y + ey * d)); c.append(k)
        P.append((x + (ex + sx) * r * 0.293, y + (ey + sy) * r * 0.293)); c.append(1.0)
        for d, k in ((r, 0.7), (p, 0.0)):
            P.append((x + sx * d, y + sy * d)); c.append(k)
    P, c = np.array(P), np.array(c)
    return np.roll(P, -2, 0), np.roll(c, -2)


def barra(nombre, p0, p1, a, g, mats, rng, arriba=(0, 0, 1), r=0.003, desg=0.0012, comba=0.0015, luv=(2.4, 0.20), paso=0.03, M=None, fin=None):
    """listón de p0 a p1, a de ancho y g de grueso (g en la dirección `arriba`), con canto gastado y algo de comba"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    n = max(int(L / paso), 4) + 1
    t = np.linspace(0, 1, n)
    # secciones muy juntas en las puntas, para que la testa también tenga el canto matado
    t = np.r_[0, 0.0015 / L, 0.004 / L, t[1:-1], 1 - 0.004 / L, 1 - 0.0015 / L, 1] if L > 0.05 else t
    n = len(t)
    C = p0 + (p1 - p0) * t[:, None]
    U, V = ejes(C, arriba)
    C = C + U * (comba * _ruido(rng, n, L * 1.2))[:, None] + V * (comba * _ruido(rng, n, L * 1.2))[:, None]
    P, c = perfil(a, g, r)
    P = np.repeat(P[None], n, 0)
    if fin is not None:                                   # estrecha: factor de sección en la punta final
        P = P * (1 + (fin - 1) * t[:, None, None])
    d = np.linalg.norm(P, axis=-1, keepdims=True)
    for e in range(4):                                    # mellas de cada arista
        w = np.zeros(20)
        w[(np.arange(5) + e * 5 - 2) % 20] = (0.15, 0.7, 1.0, 0.7, 0.15)
        m = np.abs(_ruido(rng, n, L * 14)) ** 1.6 * desg + np.abs(_ruido(rng, n, L * 40)) ** 3 * desg * 0.35
        P = P - P / d * (w[None, :] * m[:, None])[..., None]
    if L > 0.05:
        k = np.ones(n)
        k[[0, -1]], k[[1, -2]] = 1 - 2 * 0.7 * r / min(a, g), 1 - 2 * 0.22 * r / min(a, g)
        P = P * k[:, None, None]
    X, F4, F3, uv, mi = loft(C, U, V, P, luv=luv, duv=(rng.random(), rng.random()))
    cc = np.r_[np.tile(c, n), 0, 0]
    cc[:20] = np.maximum(cc[:20], 0.8)
    cc[(n - 1) * 20:n * 20] = np.maximum(cc[(n - 1) * 20:n * 20], 0.8)
    return malla(nombre, X, F4, F3, uv, mats, mi, attr=dict(canto=cc), M=M)


def torno(nombre, R, Z, mats, seg=72, attr=None, M=None, luv=(1.0, 1.0), suave=True, deforma=None, duv=(0, 0)):
    """superficie de revolución del perfil (R, Z)"""
    R, Z = np.asarray(R, float), np.asarray(Z, float)
    n = len(R)
    th = np.arange(seg) / seg * 2 * np.pi
    rr = np.repeat(R[:, None], seg, 1)
    zz = np.repeat(Z[:, None], seg, 1)
    if deforma is not None:
        rr, zz = deforma(rr, zz, th[None, :])
    X = np.stack([rr * np.cos(th), rr * np.sin(th), zz], -1).reshape(-1, 3)
    F4 = rejilla(n, seg, 0, True)[:, ::-1]
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(R), np.diff(Z)))])
    i, j = np.meshgrid(np.arange(n - 1), np.arange(seg), indexing='ij')
    q = np.stack([np.stack([j / seg, s[i] / luv[1]], -1), np.stack([(j + 1) / seg, s[i] / luv[1]], -1),
                  np.stack([(j + 1) / seg, s[i + 1] / luv[1]], -1), np.stack([j / seg, s[i + 1] / luv[1]], -1)], 2)[:, :, ::-1]
    q = q.reshape(-1, 2) * np.array([luv[0], 1.0]) + np.array(duv)
    at = {k: np.repeat(np.asarray(v, float)[:, None], seg, 1).ravel() for k, v in (attr or {}).items()}
    return malla(nombre, X, F4, None, q, mats, None, suave, at, M)


def tubo(nombre, C, r, mats, seg=10, arriba=(0, 0, 1), M=None, luv=(1.0, 1.0), aplasta=1.0, attr=None):
    """tubo de radio r (número o por punto) alrededor de la curva C"""
    C = np.asarray(C, float)
    n = len(C)
    r = np.broadcast_to(np.asarray(r, float), (n,))
    U, V = ejes(C, arriba)
    th = np.arange(seg) / seg * 2 * np.pi
    P = np.stack([np.cos(th), np.sin(th) * aplasta], -1)[None] * r[:, None, None]
    X, F4, F3, uv, mi = loft(C, U, V, P, luv=luv)
    at = {k: np.r_[np.repeat(np.asarray(v, float), seg), v[0], v[-1]] for k, v in (attr or {}).items()}
    return malla(nombre, X, F4, F3, uv, mats, np.zeros_like(mi), attr=at, M=M)


# ---------------------------------------------------------------- nodos
class Nodos:
    """atajos para escribir materiales como fórmulas"""

    def __init__(self, nombre):
        self.mat = bpy.data.materials.new(nombre)
        self.mat.use_nodes = True
        self.t = self.mat.node_tree
        self.t.nodes.clear()
        self.sal = self.t.nodes.new('ShaderNodeOutputMaterial')

    def nodo(self, tipo, ent=None, **kw):
        n = self.t.nodes.new(tipo)
        for k, v in kw.items():
            setattr(n, k, v)
        for k, v in (ent or {}).items():
            self.pon(n.inputs[k], v)
        return n

    def pon(self, e, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, e)
        elif isinstance(v, bpy.types.Node):
            self.t.links.new(v.outputs[0], e)
        elif hasattr(v, '__len__') and len(v) == 3 and e.type == 'RGBA':
            e.default_value = (*v, 1.0)
        else:
            e.default_value = v

    def img(self, ruta, color=True, uv=None, ext='MIRROR', filtro='Linear'):
        im = bpy.data.images.get(ruta) or bpy.data.images.load(ruta, check_existing=True)
        im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
        n = self.nodo('ShaderNodeTexImage', image=im, extension=ext, interpolation=filtro)
        if uv is not None:
            self.pon(n.inputs['Vector'], uv)
        return n.outputs['Color']

    def mat_(self, op, a, b=0.0, c=0.0, tope=False):
        return self.nodo('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op, use_clamp=tope).outputs[0]

    def mezcla(self, t, a, b, modo='MIX'):
        n = self.nodo('ShaderNodeMix', data_type='RGBA', blend_type=modo)
        n.clamp_factor = True
        self.pon(n.inputs[0], t)
        self.pon(n.inputs[6], a)
        self.pon(n.inputs[7], b)
        return n.outputs[2]

    def rango(self, x, a, b, c=0.0, d=1.0, suave=True):
        n = self.nodo('ShaderNodeMapRange', {'Value': x, 'From Min': a, 'From Max': b, 'To Min': c, 'To Max': d})
        n.interpolation_type = 'SMOOTHSTEP' if suave else 'LINEAR'
        n.clamp = True
        return n.outputs[0]

    def ruido(self, escala, det=4.0, coord=None, dist=0.0, rug=0.5, dim='3D'):
        n = self.nodo('ShaderNodeTexNoise', {'Scale': escala, 'Detail': det, 'Distortion': dist, 'Roughness': rug}, noise_dimensions=dim)
        self.pon(n.inputs['Vector'], coord if coord is not None else self.obj())
        return n.outputs[0]

    def obj(self):
        return self.nodo('ShaderNodeTexCoord').outputs['Object']

    def atr(self, k, color=False):
        n = self.nodo('ShaderNodeAttribute', attribute_name=k)
        return n.outputs['Color'] if color else n.outputs['Fac']

    def bump(self, h, dist=1.0, fuerza=1.0, normal=None):
        n = self.nodo('ShaderNodeBump', {'Height': h, 'Distance': dist, 'Strength': fuerza})
        if normal is not None:
            self.pon(n.inputs['Normal'], normal)
        return n.outputs[0]

    def principled(self, **kw):
        nom = dict(color='Base Color', rug='Roughness', metal='Metallic', normal='Normal', ior='IOR', alfa='Alpha', trans='Transmission Weight',
                   spec='Specular IOR Level', capa='Coat Weight', capa_rug='Coat Roughness', brillo='Sheen Weight', brillo_rug='Sheen Roughness',
                   sss='Subsurface Weight', sss_r='Subsurface Radius', sss_e='Subsurface Scale', emite='Emission Color', emite_f='Emission Strength')
        return self.nodo('ShaderNodeBsdfPrincipled', {nom[k]: v for k, v in kw.items()}).outputs[0]

    def fin(self, sh):
        self.pon(self.sal.inputs['Surface'], sh)
        return self.mat


_MATS = {}


def madera(tex, tinte=(1, 1, 1), osc=1.0, spec=0.35, rug=(0.0, 1.0), desgaste=0.5, polvo=0.0, relieve=1.0, sucio=0.25):
    """material de madera cortada por texturas.py; `desgaste` aclara los cantos y mete mugre junto a ellos"""
    k = (tex, tinte, osc, spec, rug, desgaste, polvo, relieve, sucio)
    if k in _MATS:
        return _MATS[k]
    n = Nodos(f'madera {tex}')
    b = os.path.join(TEX, tex)
    c = n.img(b + '_c.png')
    r = n.img(b + '_r.png', False)
    h = n.img(b + '_h.png', False, filtro='Cubic')
    c = n.nodo('ShaderNodeGamma', {'Color': c, 'Gamma': osc}).outputs[0]
    c = n.mezcla(1.0, c, tinte, 'MULTIPLY')
    geo = n.nodo('ShaderNodeNewGeometry')
    pos = geo.outputs['Position']
    if sucio:                                             # manchas grandes, en el espacio de la habitación
        s = n.rango(n.ruido(1.7, 5.0, pos, 0.4), 0.42, 0.72)
        c = n.mezcla(n.mat_('MULTIPLY', s, sucio), c, (0.055, 0.038, 0.026))
    if desgaste:
        ca = n.atr('canto')
        # el roce sigue tramos largos, donde pasa la mano o la escoba; la mugre, otros tramos. Nada de guiones regulares
        otro = n.nodo('ShaderNodeVectorMath', {0: pos, 1: (13.1, 7.7, 3.3)}, operation='ADD').outputs[0]
        roce = n.mat_('MULTIPLY', n.rango(n.ruido(3.1, 7.0, pos, 0.7, 0.58), 0.40, 0.78), n.rango(n.ruido(120.0, 4.0, otro), 0.25, 0.70, 0.45, 1.0))
        c = n.mezcla(n.mat_('MULTIPLY', n.mat_('MULTIPLY', ca, roce), 0.85 * desgaste), c, n.mezcla(0.5, n.mezcla(1.0, c, (1.75, 1.70, 1.60), 'MULTIPLY'), (0.36, 0.25, 0.15)))
        mug = n.mat_('MULTIPLY', n.mat_('MULTIPLY', ca, n.rango(n.ruido(2.3, 7.0, otro, 0.7, 0.6), 0.46, 0.86)), 0.62 * desgaste)
        c = n.mezcla(mug, c, (0.045, 0.032, 0.022))
    r = n.rango(r, 0.0, 1.0, rug[0], rug[1], False)
    if polvo:                                             # el polvo se posa en lo que mira hacia arriba
        z = n.nodo('ShaderNodeSeparateXYZ', {0: geo.outputs['Normal']}).outputs[2]
        p = n.mat_('MULTIPLY', n.rango(z, 0.15, 0.95), n.rango(n.ruido(9.0, 5.0, pos), 0.30, 0.70, 0.35, 1.0))
        p = n.mat_('MULTIPLY', p, polvo)
        c = n.mezcla(p, c, (0.34, 0.30, 0.25))
        r = n.mat_('ADD', r, n.mat_('MULTIPLY', p, 0.35), tope=True)
    nm = n.bump(h, texturas.ALT1 - texturas.ALT0, relieve)
    _MATS[k] = n.fin(n.principled(color=c, rug=r, normal=nm, spec=spec))
    return _MATS[k]


def liso(nombre, color, rug=0.5, metal=0.0, spec=0.5, var=0.0, esc=30.0, bump=0.0, **kw):
    """material sencillo con algo de variación, nunca perfecto"""
    k = (nombre, color, rug, metal, var, bump)
    if k in _MATS:
        return _MATS[k]
    n = Nodos(nombre)
    c, r = color, rug
    extra = {}
    if var:
        z = n.ruido(esc, 6.0)
        c = n.mezcla(n.rango(z, 0.35, 0.70), tuple(q * (1 + var) for q in color), tuple(q * (1 - var) for q in color))
        r = n.rango(z, 0.3, 0.7, max(rug - 0.10, 0.02), min(rug + 0.14, 1.0))
        if bump:
            extra['normal'] = n.bump(n.ruido(esc * 3, 5.0), bump)
    _MATS[k] = n.fin(n.principled(color=c, rug=r, metal=metal, spec=spec, **extra, **kw))
    return _MATS[k]


def matriz(pos=(0, 0, 0), rz=0.0, rx=0.0, ry=0.0, esc=1.0):
    g = np.radians
    return Matrix.Translation(Vector(pos)) @ Matrix.Rotation(g(rz), 4, 'Z') @ Matrix.Rotation(g(rx), 4, 'X') @ Matrix.Rotation(g(ry), 4, 'Y') @ Matrix.Scale(esc, 4)
