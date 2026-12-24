"""anorak.py — ropa de verdad: se corta sobre el cuerpo, se deja caer y se simula mientras el cuerpo toma la pose.

Los pliegues no están dibujados: salen de la tela al doblarse el codo, cerrarse la cintura o apoyarse la rodilla.
"""
import bpy
import numpy as np


def bl(P):
    """de los ejes del cuerpo a los de Blender (z arriba)"""
    P = np.asarray(P, float)
    return np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)


def nueva(nom, V, F, suave=True):
    me = bpy.data.meshes.new(nom)
    me.from_pydata(np.asarray(V).tolist(), [], [list(f) for f in F])
    me.update()
    o = bpy.data.objects.new(nom, me)
    bpy.context.scene.collection.objects.link(o)
    if suave:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    return o


def recorta(V, F, quita):
    """malla con las caras de F cuyos vértices no estén todos en `quita`; → V, F, índices"""
    F = [f for f in F if not all(quita[i] for i in f)]
    idx = np.unique(np.array([i for f in F for i in f]))
    m = {int(a): k for k, a in enumerate(idx)}
    return idx, [[m[i] for i in f] for f in F]


def subdivide(V, F, W, extra, n):
    """subdivisión lineal suavizada, arrastrando pesos y atributos: la tela necesita puntos para arrugarse"""
    for _ in range(n):
        ar, N = {}, len(V)
        nv, nw, ne = [V], [W], [extra]
        def media(ids):
            nv.append(V[ids].mean(0)[None]); nw.append(W[ids].mean(0)[None]); ne.append(extra[ids].mean(0)[None])
        k, F2 = N, []
        for f in F:
            es = []
            for a, b in zip(f, f[1:] + f[:1]):
                q = (min(a, b), max(a, b))
                if q not in ar:
                    ar[q] = k
                    media([a, b])
                    k += 1
                es.append(ar[q])
            c = k
            media(f)
            k += 1
            for i in range(len(f)):
                F2.append([f[i], es[i], c, es[i - 1]])
        V, W, extra, F = np.concatenate(nv), np.concatenate(nw), np.concatenate(ne), F2
        V = alisa(V, F, 1, 0.35)
    return V, F, W, extra


def vecinos(n, F):
    import scipy.sparse as sp
    a = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))])
    A = sp.coo_matrix((np.ones(len(a)), (a[:, 0], a[:, 1])), shape=(n, n)).tocsr()
    A = ((A + A.T) > 0).astype(float)
    return A


def alisa(V, F, n, k=0.5):
    A = vecinos(len(V), F)
    g = np.asarray(A.sum(1)).ravel()
    for _ in range(n):
        V = V + k * ((A @ V) / g[:, None] - V)
    return V


def normales(V, F):
    N = np.zeros_like(V)
    for f in F:
        a, b, c = V[f[0]], V[f[1]], V[f[2]]
        d = V[f[-1]]
        n = np.cross(c - a, d - b)
        for i in f:
            N[i] += n
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def claves(o, poses, t0, t1):
    """la animación del cuerpo (o de los puntos cosidos de la prenda) como claves de forma absolutas"""
    o.shape_key_add(name='0')
    sk = o.data.shape_keys
    for k, P in enumerate(poses):
        kb = sk.key_blocks[0] if k == 0 else o.shape_key_add(name=str(k))
        kb.data.foreach_set('co', bl(P).astype(np.float32).ravel())
        kb.interpolation = 'KEY_LINEAR'
    sk.use_relative = False
    a, b = sk.key_blocks[0].frame, sk.key_blocks[-1].frame
    sk.eval_time = a
    sk.keyframe_insert('eval_time', frame=t0)
    sk.eval_time = b
    sk.keyframe_insert('eval_time', frame=t1)


def tela(o, pin, masa=0.35, tenso=18, dobla=0.6, crece=0.0, calidad=7, choque=0.006, propio=0.005, fin=60, presion=0.0):
    g = o.vertex_groups.new(name='pin')
    for i in np.nonzero(pin > 0.01)[0]:
        g.add([int(i)], float(pin[i]), 'REPLACE')
    m = o.modifiers.new('tela', 'CLOTH')
    s = m.settings
    s.quality, s.mass, s.air_damping = calidad, masa, 2.0
    s.tension_stiffness = s.compression_stiffness = tenso
    s.shear_stiffness, s.bending_stiffness = tenso * 0.5, dobla
    s.tension_damping = s.compression_damping = 8
    s.vertex_group_mass = 'pin'
    s.pin_stiffness = 1.0
    s.shrink_min = -crece
    if presion:
        s.use_pressure, s.uniform_pressure_force = True, presion
    c = m.collision_settings
    c.collision_quality, c.distance_min = 2, choque
    c.use_self_collision, c.self_distance_min = propio > 0, propio
    m.point_cache.frame_start, m.point_cache.frame_end = 1, fin
    return m


def simula(fin):
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, fin
    import time
    t = time.time()
    for f in range(1, fin + 1):
        sc.frame_set(f)
        if f % 8 == 0:
            print('   fotograma', f, f'{time.time() - t:.0f} s', flush=True)


def resultado(o):
    d = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(d).to_mesh()
    P = np.empty(len(e.vertices) * 3, np.float32)
    e.vertices.foreach_get('co', P)
    return P.reshape(-1, 3)                              # ya en ejes de Blender
