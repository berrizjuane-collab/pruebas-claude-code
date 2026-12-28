"""sastre.py — ropa que pesa. Se corta sobre el cuerpo, se cose y se simula mientras el cuerpo toma la postura.

El plumífero no son tubos apilados: cada cámara es tela de más, inflada, sujeta por un hilo que tiene menos tela que ella. Las arrugas que salen
de la costura las hace la propia simulación, y donde aprieta un arnés o se dobla un codo la pluma se aplasta de verdad.
"""
import time

import bpy
import numpy as np

import piezas as K
from anorak import *
from ropa import vacia

ss = K.ss
BRAZOS = [f'{b}.{l}' for b in ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist') for l in 'LR']


def _a_lo_largo(c, V):
    """en reposo: cuánto hay desde el hombro hasta cada punto siguiendo el brazo, y a qué distancia de su eje"""
    s, d = np.full(len(V), -1.0), np.full(len(V), 9.0)
    for l, sg in (('L', 1), ('R', -1)):
        J = [c.cab[f'{b}.{l}'] for b in ('upperarm01', 'lowerarm01', 'wrist')]
        a = 0.0
        for k in range(2):
            u = J[k + 1] - J[k]
            L = np.linalg.norm(u)
            u = u / L
            h = (V - J[k]) @ u
            hc = np.clip(h, 0 if k else -.2, L if k == 0 else L + .1)
            r = np.linalg.norm(V - J[k] - hc[:, None] * u, axis=1)
            q = (r < d) & (V[:, 0] * sg > 0)
            d[q], s[q] = r[q], (a + h)[q]
            a += L
    return s, d


def patron(c, corte='mono', paso=.070, n=2, abajo=-.70, alto=.700, puno=.012, bajo=-.02, holgura=1.0, pluma=.024, cinta=None, liso=None):
    """→ dict(V, F, W, hilo 0..1, sitio): la prenda en reposo, ya separada del cuerpo lo que abulta su relleno en la costura.
    corte: 'mono' (de una pieza), 'chaqueta', 'pantalon'. paso: alto de cada cámara; 0 = tela sin guata; pluma: cuánto abulta cada cámara"""
    y = c.V[:, 1]
    bz = c.W[:, [c.ib[b] for b in BRAZOS]].sum(1)
    if corte == 'mono':
        q = (y > alto) | (y < abajo)
    elif corte == 'chaqueta':
        q = (y > alto) | ((y < bajo) & (bz < .5))
    else:
        q = (y > .20) | (y < abajo) | (bz > .5)
    F = [f for f in c.G['helper-tights'] if not any(q[i] for i in f)]
    idx = np.unique([i for f in F for i in f])
    m = {int(a): k for k, a in enumerate(idx)}
    F = [[m[i] for i in f] for f in F]
    V, F, W, _ = subdivide(c.V[idx].copy(), F, c.W[idx], np.zeros((len(idx), 1)), n)
    N = normales(alisa(V, F, 6), F)
    b = W[:, [c.ib[q] for q in BRAZOS]].sum(1)
    s, _ = _a_lo_largo(c, V)
    es = (b > .55) & (s > .035)                                                    # manga
    hilo = np.zeros(len(V))
    if paso:
        x = np.where(es, s, V[:, 1])
        f = (x / paso + (0.5 * es)) % 1.0
        dd = np.minimum(f, 1 - f) * paso
        sg = np.where(f < .5, -1, 1) * dd                                          # hasta la costura más cercana
        k = dd < .0040
        for l, sn in (('L', 1), ('R', -1)):                                        # la fila de puntos más próxima se lleva a la costura: el hilo sale recto
            u = c.cab[f'lowerarm01.{l}'] - c.cab[f'upperarm01.{l}']
            u2 = c.cab[f'wrist.{l}'] - c.cab[f'lowerarm01.{l}']
            L1 = np.linalg.norm(u)
            q = k & es & (V[:, 0] * sn > 0)
            V[q] += np.where((s[q] < L1)[:, None], u / L1, u2 / np.linalg.norm(u2)) * sg[q][:, None]
        q = k & ~es
        V[q, 1] += sg[q]
        hilo = np.where(k, 1.0, np.exp(-(dd / .0050) ** 2) * .55)
    if liso is not None:                                                           # paños de refuerzo, sin cámaras
        hilo = hilo * (1 - liso(V, s, es))
    h = np.full(len(V), .017) * holgura
    h = np.where(es, .015 * holgura, h) + .006 * ss(.10, -.05, np.abs(V[:, 1] - .40)) * (~es)
    if cinta is not None:                                                          # donde aprieta un cinturón, una correa o un arnés
        k = cinta(V, s, es)
        h = h * (1 - k) + .006 * k
    if paso and pluma:                                                             # la cámara nace ya llena: así el hilo la hunde y la tela que sobra se frunce
        x = np.where(es, _a_lo_largo(c, V)[0], V[:, 1])
        f = (x / paso + (0.5 * es)) % 1.0
        r = np.random.default_rng(5).uniform(.75, 1.2, 64)[(np.floor(x / paso + .5 * es).astype(int) + 7 * es) % 64]
        bu = pluma * r * np.sin(np.pi * f) ** .62 * (1 - (0 if liso is None else liso(V, s, es) * .55)) * (1 - (0 if cinta is None else cinta(V, s, es)))
        h = h + bu * np.where(es, .82, 1.0) * ss(.0, .03, np.linalg.norm(V - np.array((0, .11, -.01)), axis=1) - .05)
    mu = np.minimum(np.linalg.norm(V - c.cab['wrist.L'], axis=1), np.linalg.norm(V - c.cab['wrist.R'], axis=1))
    F = [f for f in F if not any(mu[i] < puno for i in f)]
    V = alisa(V, F, 2, .3) + h[:, None] * N
    return dict(V=V, F=F, W=W, hilo=hilo, manga=es, largo=s, cinta=cinta(V, s, es) if cinta is not None else np.zeros(len(V)))


def _claves_t(o, P, tiempos):
    o.shape_key_add(name='0')
    sk = o.data.shape_keys
    for k, V in enumerate(P):
        kb = sk.key_blocks[0] if k == 0 else o.shape_key_add(name=str(k))
        kb.data.foreach_set('co', bl(V).astype(np.float32).ravel())
        kb.interpolation = 'KEY_LINEAR'
    sk.use_relative = False
    for kb, f in zip(sk.key_blocks, tiempos):
        sk.eval_time = kb.frame
        sk.keyframe_insert('eval_time', frame=f)
    an = sk.animation_data.action
    try:
        cu = an.fcurves
    except AttributeError:
        cu = an.layers[0].strips[0].channelbags[0].fcurves
    for u in cu:
        for kp in u.keyframe_points:
            kp.interpolation = 'LINEAR'


def cose(fig, ruta, pt, tiempos, infla=2.2, tira=.80, suelto=.025, crece=.13, frunce=.05, dobla=.12, tenso=11, masa=.28, calidad=5, toma=26, reposa=12, fps=30.0, viento=None, cae=1.0, propio=0.0):
    """viste a la figura con el patrón pt: del reposo a la postura, un respiro, y después toda la escena. Guarda la tela en cada instante de `tiempos`"""
    ini = time.time()
    c = fig.c
    pa = {'tela': (pt['V'], pt['F'], pt['W'])}
    fb = [f for f in c.G['body']]
    pa['cuerpo'] = (c.V - .002 * _nor(c), fb, c.W)
    t0 = tiempos[0]
    p, r = fig.pose(t0)
    P, ti = {q: [] for q in pa}, []
    pasos = 9
    for k, s in enumerate(np.linspace(0, 1, pasos)):
        c.posa(p, float(s), r)
        for q, (V, F, W) in pa.items():
            P[q].append(c.piel(V=V, W=W) if q == 'tela' else c.piel(V=V, W=W)[:13380])
        ti.append(1 + (toma - 1) * k / (pasos - 1))
    base = toma + reposa
    for q in P:
        P[q].append(P[q][-1])
    ti.append(base)
    n = int(round((tiempos[-1] - t0) * fps))
    for k in range(2, n + 2, 2):
        k = min(k, n)
        fig.pose(t0 + k / fps)
        for q, (V, F, W) in pa.items():
            P[q].append(c.piel(V=V, W=W) if q == 'tela' else c.piel(V=V, W=W)[:13380])
        ti.append(base + k)
        if k == n:
            break
    fin = base + n
    vacia()
    o = nueva('tela', bl(P['tela'][0]), pt['F'])
    _claves_t(o, P['tela'], ti)
    cu = nueva('cuerpo', bl(P['cuerpo'][0]), fb)
    _claves_t(cu, P['cuerpo'], ti)
    cu.modifiers.new('c', 'COLLISION')
    cu.collision.thickness_outer, cu.collision.cloth_friction = .004, 10
    h, ci = pt['hilo'], pt['cinta']
    m = tela(o, np.clip(np.maximum(np.maximum(suelto, tira * h), .9 * ci), 0, 1), masa=masa, tenso=tenso, dobla=dobla, crece=0, calidad=calidad, choque=.004, propio=propio, fin=fin, presion=infla)
    g = o.vertex_groups.new(name='frunce')
    ap = np.clip(np.maximum(h, ci), 0, 1)
    for v in np.unique(np.round(ap, 2)):
        g.add(np.nonzero(np.round(ap, 2) == v)[0].tolist(), float(v), 'REPLACE')
    s = m.settings
    s.vertex_group_shrink = 'frunce'
    s.shrink_min, s.shrink_max = -crece, frunce
    s.pin_stiffness = 1.0
    s.effector_weights.gravity = cae
    if viento:
        import mathutils
        bpy.ops.object.effector_add(type='WIND', location=(0, 0, 0))
        v = bpy.context.object
        v.rotation_euler = mathutils.Vector(bl(viento[0])).to_track_quat('Z', 'Y').to_euler()
        v.field.strength, v.field.noise, v.field.flow = viento[1], 2.5, .5
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, fin
    guarda = {int(round(base + (t - t0) * fps)): j for j, t in enumerate(tiempos)}
    R = [None] * len(tiempos)
    for f in range(1, fin + 1):
        sc.frame_set(f)
        if f in guarda:
            R[guarda[f]] = resultado(o)
    np.savez(ruta, P=np.array(R, np.float32), F=np.array([f if len(f) == 4 else [*f, f[0]] for f in pt['F']], np.int32), R=pt['V'], hilo=h, manga=pt['manga'], largo=pt['largo'], cinta=ci, t=np.array(tiempos))
    print('tela', len(pt['V']), 'puntos ·', fin, 'fotogramas ·', f'{time.time() - ini:.0f} s', flush=True)


_N = {}


def _nor(c):
    k = id(c)
    if k not in _N:
        n = np.zeros_like(c.V)
        n[:13380] = normales(c.V[:13380], [f for f in c.G['body'] if max(f) < 13380])
        _N[k] = n
    return _N[k]


def puesta(ruta, k):
    """la prenda guardada en el instante k → puntos en ejes del cuerpo, caras y el resto"""
    d = np.load(ruta)
    P = d['P'][k]
    return np.stack([P[:, 0], P[:, 2], -P[:, 1]], -1), [list(map(int, f)) if f[3] != f[0] else [int(x) for x in f[:3]] for f in d['F']], d
