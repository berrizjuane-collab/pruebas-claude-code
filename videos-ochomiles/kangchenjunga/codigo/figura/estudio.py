"""estudio.py — el taller de las figuras, sobre Blender (módulo bpy): mallas, telas simuladas, luces y render."""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import sparse


def nuevo(fotogramas=120):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, fotogramas
    return sc


def recorta(V, F):
    u = sorted({i for f in F for i in f})
    k = {i: j for j, i in enumerate(u)}
    return np.array(u), [[k[i] for i in f] for f in F]


def subdivide(n, F, veces=1):
    """subdivisión como matriz: vértices finos = S · vértices gruesos (así la misma tela se puede volver a posar)"""
    S = sparse.identity(n, format='csr')
    for _ in range(veces):
        ar, filas, G = {}, [], []
        n0 = S.shape[0]
        def med(a, b):
            k = (min(a, b), max(a, b))
            if k not in ar:
                ar[k] = n0 + len(filas)
                filas.append(k)
            return ar[k]
        for f in F:
            for a, b in zip(f, f[1:] + f[:1]):
                med(a, b)
        for f in F:
            c = n0 + len(filas)
            filas.append(tuple(f))
            m = [med(a, b) for a, b in zip(f, f[1:] + f[:1])]
            G += [[f[i], m[i], c, m[i - 1]] for i in range(len(f))]
        I = np.concatenate([[i] * len(q) for i, q in enumerate(filas)])
        J = np.concatenate(filas)
        W = np.concatenate([[1 / len(q)] * len(q) for q in filas])
        S = sparse.vstack([sparse.identity(n0), sparse.csr_matrix((W, (I, J)), (len(filas), n0))]).tocsr() @ S
        F = G
    return S, F


def suaviza(V, F, veces=10, k=0.5, fijo=None):
    n = len(V)
    a = np.array([(f[i], f[i - 1]) for f in F for i in range(len(f))])
    A = sparse.csr_matrix((np.ones(len(a) * 2), (np.r_[a[:, 0], a[:, 1]], np.r_[a[:, 1], a[:, 0]])), (n, n))
    A.data[:] = 1
    D = sparse.diags(1 / np.maximum(A.sum(1).A1 if hasattr(A.sum(1), 'A1') else np.asarray(A.sum(1)).ravel(), 1)) @ A
    V = V.copy()
    for _ in range(veces):
        W = V + k * (D @ V - V)
        if fijo is not None:
            W[fijo] = V[fijo]
        V = W
    return V


def orillas(n, F, veces=40):
    """matriz que alisa solo los bordes de una tela (puños, cuello, escote): cortar por caras los deja dentados"""
    from collections import Counter
    e = Counter(tuple(sorted((f[i], f[i - 1]))) for f in F for i in range(len(f)))
    b = np.array([k for k, v in e.items() if v == 1])
    A = sparse.csr_matrix((np.ones(len(b) * 2), (np.r_[b[:, 0], b[:, 1]], np.r_[b[:, 1], b[:, 0]])), (n, n))
    g = np.asarray(A.sum(1)).ravel()
    P = sparse.diags((g == 0).astype(float)) + sparse.diags(np.where(g > 0, .5, 0)) + sparse.diags(.5 / np.maximum(g, 1)) @ A
    Q = P
    for _ in range(int(np.log2(veces))):
        Q = Q @ Q
    return Q


def normales(V, F):
    q = np.array([f if len(f) == 4 else (list(f) + [f[-1]])[:4] for f in F])
    n = np.cross(V[q[:, 2]] - V[q[:, 0]], V[q[:, 3]] - V[q[:, 1]])
    N = np.stack([np.bincount(q.ravel(), np.repeat(n[:, k], 4), len(V)) for k in range(3)], -1)
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def malla(nombre, V, F, mat=None, sub=0, suave=True, uv=None):
    m = bpy.data.meshes.new(nombre)
    m.from_pydata(np.asarray(V).tolist(), [], F)
    m.update()
    m.polygons.foreach_set('use_smooth', [suave] * len(m.polygons))
    if uv is not None:
        l = m.uv_layers.new(name='uv')
        i = np.empty(len(m.loops), int)
        m.loops.foreach_get('vertex_index', i)
        l.data.foreach_set('uv', np.asarray(uv, 'f4')[i].ravel())
    o = bpy.data.objects.new(nombre, m)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        m.materials.append(mat)
    if sub:
        s = o.modifiers.new('sub', 'SUBSURF')
        s.levels = s.render_levels = sub
    return o


def anima(o, posturas):
    """claves de forma: posturas = [(fotograma, vértices)]"""
    o.shape_key_add(name='base')
    ks = []
    for f, V in posturas:
        k = o.shape_key_add(name=str(f))
        k.data.foreach_set('co', np.asarray(V, 'f4').ravel())
        ks.append((f, k))
    for i, (f, k) in enumerate(ks):
        for g, v in ((ks[i - 1][0] if i else f - 1, 0.0), (f, 1.0), (ks[i + 1][0] if i + 1 < len(ks) else f + 1000, 0.0 if i + 1 < len(ks) else 1.0)):
            k.value = v
            k.keyframe_insert('value', frame=g)
    for c in curvas(o.data.shape_keys):
        for p in c.keyframe_points:
            p.interpolation = 'LINEAR'


def curvas(idd):
    a = idd.animation_data.action
    if hasattr(a, 'fcurves'):
        return a.fcurves
    return [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves]


def choca(o, grosor=0.004, roce=15):
    o.modifiers.new('choque', 'COLLISION')
    o.collision.thickness_outer = grosor
    o.collision.thickness_inner = 0.02
    o.collision.cloth_friction = roce
    o.collision.damping = 0.6


def tela(o, fijos=None, masa=0.3, tension=15, flexion=1.0, holgura=0.0, propia=True, calidad=8, dist=0.004, presion=0, aire=1.5):
    if fijos is not None:
        g = o.vertex_groups.new(name='fijos')
        for i, w in fijos.items():
            g.add([int(i)], float(w), 'REPLACE')
    m = o.modifiers.new('tela', 'CLOTH')
    s, k = m.settings, m.collision_settings
    s.quality, s.mass, s.air_damping = calidad, masa, aire
    s.tension_stiffness = s.compression_stiffness = tension
    s.shear_stiffness, s.bending_stiffness = tension / 2, flexion
    s.tension_damping = s.compression_damping = 8
    s.shear_damping, s.bending_damping = 8, 0.8
    s.shrink_min = -holgura
    if fijos is not None:
        s.vertex_group_mass = 'fijos'
        s.pin_stiffness = 1.0
    k.collision_quality, k.distance_min = 4, dist
    k.use_self_collision, k.self_distance_min = propia, dist
    k.self_friction = 8
    return m


def simula(sc, n, aviso=20):
    import time
    t = time.time()
    for m in (m for o in sc.objects for m in o.modifiers if m.type == 'CLOTH'):
        m.point_cache.frame_start, m.point_cache.frame_end = 1, n
    for f in range(1, n + 1):
        sc.frame_set(f)
        if f % aviso == 0:
            print(f'  tela {f}/{n} [{time.time() - t:.0f} s]', flush=True)


def vertices(o):
    d = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = d.to_mesh()
    v = np.empty(len(m.vertices) * 3, 'f4')
    m.vertices.foreach_get('co', v)
    d.to_mesh_clear()
    return v.reshape(-1, 3).astype(float)


def arbol(piezas):
    V, F, n = [], [], 0
    for v, f in piezas:
        V += [tuple(p) for p in v]
        F += [[i + n for i in c] for c in f]
        n += len(v)
    return BVHTree.FromPolygons(V, F)


# --- luz, cámara y render
def mira(o, desde, a):
    o.location = Vector(desde)
    o.rotation_euler = (Vector(a) - Vector(desde)).to_track_quat('-Z', 'Y').to_euler()


def luz(desde, a, vatios, tam, color=(1, 1, 1), tipo='AREA'):
    L = bpy.data.lights.new('luz', tipo)
    L.energy, L.color = vatios, color
    if tipo == 'AREA':
        L.size = tam
    else:
        L.shadow_soft_size = tam
    o = bpy.data.objects.new('luz', L)
    bpy.context.scene.collection.objects.link(o)
    mira(o, desde, a)
    return o


def camara(az, alt, dist, lente, a):
    c = bpy.data.cameras.new('cam')
    c.lens = lente
    o = bpy.data.objects.new('cam', c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    x, e = math.radians(az), math.radians(alt)
    d = np.array((-math.sin(x) * math.cos(e), -math.cos(x) * math.cos(e), math.sin(e))) * dist
    mira(o, np.asarray(a) + d, a)
    return o


def ambiente(color, fuerza=1.0):
    w = bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    w.use_nodes = True
    b = w.node_tree.nodes['Background']
    b.inputs[0].default_value, b.inputs[1].default_value = (*color, 1), fuerza


def render(ruta, W, H, muestras=64, exr=False, transparente=True):
    sc = bpy.context.scene
    r = sc.render
    r.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising = muestras, True
    sc.cycles.max_bounces = 6
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    r.film_transparent = transparente
    sc.view_settings.view_transform = 'Standard'
    r.image_settings.file_format = 'OPEN_EXR' if exr else 'PNG'
    r.image_settings.color_mode = 'RGBA'
    r.image_settings.color_depth = '32' if exr else '16'
    r.filepath = ruta
    bpy.ops.render.render(write_still=True)
