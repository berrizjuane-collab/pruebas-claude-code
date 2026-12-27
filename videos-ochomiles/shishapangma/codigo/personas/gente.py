"""gente.py — lo común a todas las personas de la pieza: la piel según quién es, y piezas de vestir que se simulan sobre cualquier pose.

Cada figura (pastora.py, cordadas.py) parte de aquí.
"""
import time

import bpy
import numpy as np

import piezas as K
from anorak import *
from cuerpo import Cuerpo, dedos, ik, rot
from ropa import camara, pases, sol, vacia

ss = K.ss
X, Y, Z = np.eye(3)
BRAZO = ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist')
# piel: (base, sangre que asoma, sombra)
PIEL = dict(nepali=((0.36, 0.190, 0.108), (0.40, 0.115, 0.075), (0.15, 0.070, 0.045)),
            ceniza=((0.300, 0.300, 0.330), (0.30, 0.20, 0.22), (0.10, 0.10, 0.135)),
            clara=((0.57, 0.335, 0.225), (0.60, 0.20, 0.145), (0.33, 0.15, 0.115)),
            curtida=((0.50, 0.275, 0.175), (0.56, 0.185, 0.125), (0.27, 0.125, 0.09)))


def peso(c, huesos, W=None):
    W = c.W if W is None else W
    return sum(W[:, c.ib[b]] for b in huesos)


def piel(c, tono='clara', zona=None, frio=0.0, barba=0.0, labios=0.5, sub=2, unas=True, retoca=None):
    """zona(V) → bool: qué vértices del cuerpo se ven. frio: nariz, pómulos y nudillos; barba: sombra de la barba"""
    base, sangre, sombra = (np.array(q) for q in PIEL[tono])
    ve = np.ones(len(c.V), bool) if zona is None else zona(c.V)
    idx, F = recorta(c.V, [f for f in c.G['body'] if all(ve[i] for i in f)], np.zeros(len(c.V), bool))
    V, F, W, _ = subdivide(c.V[idx], F, c.W[idx], np.zeros((len(idx), 1)), 1)
    C = np.tile(base, (len(V), 1))
    mez = lambda col, k: C.__setitem__(slice(None), C + (np.array(col) - C) * np.clip(k, 0, 1)[:, None])
    # la cara se mide desde sus propias articulaciones: sirve para cualquier forma de cabeza
    o = c.V[np.unique([i for f in c.G['helper-l-eye'] for i in f])].mean(0)
    x, y, z = np.abs(V[:, 0]), V[:, 1] - o[1], V[:, 2] - o[2]
    cab = V[:, 1] > c.cab['neck02'][1]
    d = lambda p, s: np.exp(-(((np.c_[x, y, z] - p) / s) ** 2).sum(1))
    ex = o[0] - 0.031
    mez(sangre, cab * (0.25 + 0.5 * frio) * (d((0, -.036, .050), (.014, .014, .022)) + 0.9 * d((.046 + ex, -.027, .012), (.022, .018, .03)) + 0.8 * d((.086, -.010, -.075), (.012, .03, .03))))
    mez(sombra, cab * 0.50 * d((.031 + ex, .0105, .018), (.021, .0045, .02)))
    mez(sombra, cab * 0.30 * d((.030 + ex, -.009, .015), (.018, .006, .02)))
    mez(sangre * (0.72, 0.62, 0.70), cab * (0.55 + labios) * d((0, -.0605, .038), (.021, .0068, .016)))
    if barba:
        mez(sombra, barba * K.barba(V - (ojo_ref(c) - np.array((0.031, 0.8115, 0.120))) * (0, 1, 1)))
    man = ~cab
    nud, un = np.zeros(len(V)), np.zeros(len(V))
    for l in 'LR':
        for f in range(1, 6):
            for k in (1, 2, 3):
                nud += 0.55 * np.exp(-((V - c.cab[f'finger{f}-{k}.{l}']) ** 2).sum(1) / 0.0095 ** 2)
            nud += 0.6 * np.exp(-((V - c.col[f'finger{f}-3.{l}']) ** 2).sum(1) / 0.013 ** 2)
    mez(sangre, man * np.clip(nud, 0, 0.45 + 0.35 * frio))
    if retoca is not None:
        retoca(V, C)
    ob = nueva('piel', bl(c.piel(V=V, W=W)), F)
    colorea_(ob, C)
    return K.pon(ob, K.material('piel', rug=0.50, atributo='tono', sss=0.30, brillo=0.40, relieve=((900, 0.0004), (240, 0.0009), (70, 0.0010)), tinte=0.10), 1, sub), (V, F, W)


colorea_ = K.colorea


def coloca(c, p, base):
    """posa y deja el punto `base(c)` en el origen → raíz"""
    c.posa(p)
    return -np.asarray(base(c))


def brazos(c, p, r, metas):
    """metas: {lado: (mano, codo)}: resuelve el brazo entero para que la muñeca llegue a su sitio"""
    c.posa(p, 1.0, r)
    for l, (mano, codo) in metas.items():
        a, b = ik(c, f'upperarm01.{l}', f'lowerarm01.{l}', f'wrist.{l}', mano, codo)
        p[f'upperarm01.{l}'], p[f'lowerarm01.{l}'] = [('a', a)], [('a', b)]
        c.posa(p, 1.0, r)
    return p


def piernas(c, p, r, metas):
    c.posa(p, 1.0, r)
    for l, (pie, rod) in metas.items():
        a, b = ik(c, f'upperleg01.{l}', f'lowerleg01.{l}', f'foot.{l}', pie, rod)
        p[f'upperleg01.{l}'] = p[f'upperleg02.{l}'] = [('a', a)]
        p[f'lowerleg01.{l}'] = [('a', b)]
        c.posa(p, 1.0, r)
    return p


def cose(c, p, r, nom, ruta, quita, holgura, pin, grupo='helper-tights', n=2, cuadros=44, piel_=-0.003, pasos=9, viento=None, extra=None, quieto=0, sosten=0.3, **mat):
    """corta una prenda del cuerpo en reposo y la simula mientras se toma la pose. quita/holgura/pin: funciones de (V, W) en reposo"""
    t0 = time.time()
    S = [1.0] if quieto else np.linspace(0, 1, pasos)
    cuadros = quieto or cuadros

    def pieza(grupo, quita, n, holg, alis):
        q = quita(c.V, c.W)
        F = [f for f in c.G[grupo] if not any(q[i] for i in f)]
        idx = np.unique([i for f in F for i in f])
        m = {int(a): k for k, a in enumerate(idx)}
        F = [[m[i] for i in f] for f in F]
        V, F, W, _ = subdivide(c.V[idx].copy(), F, c.W[idx], np.zeros((len(idx), 1)), n)
        nn = normales(alisa(V, F, 6), F)
        h = holg(V, W)
        V = (alisa(V, F, alis) if alis else V) + (h[:, None] if np.ndim(h) else h) * nn
        ps = []
        for s in S:
            c.posa(p, s, r)
            ps.append(c.piel(V=V, W=W))
        return V, F, W, ps
    Vc, Fc, _, Pc = pieza('body', lambda V, W: np.zeros(len(V), bool), 0, lambda V, W: piel_, 0) if piel_ is not None else (None,) * 4
    V, F, W, P = pieza(grupo, quita, n, holgura, 5)
    if extra is not None:
        P = [extra(q, V) for q in P]
    sc = vacia()
    ob = nueva(nom, bl(P[0]), F)
    if not quieto:
        claves(ob, P, 1, int(cuadros * 0.68))
    if Vc is not None:
        cu = nueva('cuerpo', bl(Pc[0]), Fc)
        if not quieto:
            claves(cu, Pc, 1, int(cuadros * 0.68))
        cu.modifiers.new('c', 'COLLISION')
        cu.collision.thickness_outer, cu.collision.cloth_friction = 0.004, 12
    k = dict(masa=0.30, tenso=14, dobla=0.3, crece=0.04, calidad=5)
    k.update(mat)
    pi_ = pin(V, W)
    if quieto:
        pi_, k['propio'] = np.maximum(pi_, sosten), 0
    mo = tela(ob, pi_, fin=cuadros, **k)
    if quieto:
        mo.settings.pin_stiffness = 0.35
    if viento:
        bpy.ops.object.effector_add(type='WIND', location=(0, 0, 0))
        v = bpy.context.object
        import mathutils
        v.rotation_euler = mathutils.Vector(bl(viento[0])).to_track_quat('Z', 'Y').to_euler()
        v.field.strength, v.field.noise, v.field.flow = viento[1], 2.0, 0.6
    print(nom, 'puntos', len(V), flush=True)
    simula(cuadros)
    np.savez(ruta, P=resultado(ob), F=np.array(F, dtype=object) if len({len(f) for f in F}) > 1 else np.array(F), R=V)
    print('tela', nom, f'{time.time() - t0:.0f} s', flush=True)


def viste(ruta, m, idx, grueso=0.0025, sub=1, quita=None):
    d = np.load(ruta, allow_pickle=True)
    P, F = d['P'], [list(map(int, f)) for f in d['F']]
    if quita is not None:
        q = quita(d['R'])
        F = [f for f in F if not any(q[i] for i in f)]
    P = alisa_borde(P, F)
    o = nueva('prenda', P, F)
    if grueso:
        o.modifiers.new('g', 'SOLIDIFY').thickness = grueso
    return K.pon(o, m, idx, sub)


def torno(perfil, n=96, ruido=None):
    """superficie de revolución. perfil: [(radio, altura)], de abajo adentro… en orden"""
    q = np.asarray(perfil, float)
    a = np.arange(n) / n * 2 * np.pi
    V = np.stack([q[:, None, 0] * np.cos(a), np.repeat(q[:, None, 1], n, 1), q[:, None, 0] * np.sin(a)], -1)
    if ruido is not None:
        V = V * (1 + ruido(a, q))[..., None] if False else V
    F = [[i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n] for i in range(len(q) - 1) for j in range(n)]
    return V.reshape(-1, 3), F


def suaviza(P, n=12):
    """curva de Catmull–Rom por los puntos"""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = Q[i - 1:i + 3]
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])


def grano_arroz(largo=0.0075, ancho=0.0021):
    a, b = np.meshgrid(np.linspace(0, np.pi, 6), np.arange(6) / 6 * 2 * np.pi, indexing='ij')
    V = np.stack([np.cos(a) * largo / 2, np.sin(a) * np.cos(b) * ancho / 2, np.sin(a) * np.sin(b) * ancho / 2], -1).reshape(-1, 3)
    return V, [[i * 6 + j, i * 6 + (j + 1) % 6, (i + 1) * 6 + (j + 1) % 6, (i + 1) * 6 + j] for i in range(5) for j in range(6)]


def granos(P, N, idx, seed=1, tono=(0.80, 0.70, 0.52), caos=0.45, escala=1.0):
    """un grano en cada punto P, tumbado sobre la normal N"""
    r = np.random.default_rng(seed)
    v, f = grano_arroz()
    n = len(P)
    d = r.normal(size=(n, 3))
    d -= N * (d * N).sum(1, keepdims=True) * r.uniform(1 - caos, 1, (n, 1))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    e = np.cross(N, d)
    e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-9
    g = np.cross(d, e)
    B = np.stack([d, e, g], 2) * (r.uniform(0.85, 1.12, n) * escala)[:, None, None]
    V = np.einsum('nij,kj->nki', B, v) + P[:, None]
    F = (np.arange(n)[:, None, None] * len(v) + np.array(f)[None]).reshape(-1, 4)
    me = bpy.data.meshes.new('granos')
    V = bl(V.reshape(-1, 3)).astype(np.float32)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    o = bpy.data.objects.new('granos', me)
    bpy.context.scene.collection.objects.link(o)
    C = np.array(tono) * r.uniform(0.86, 1.10, (n, 1))
    K.colorea(o, np.repeat(np.clip(C, 0, 1), len(v), 0))
    return K.pon(o, K.material('arroz', rug=0.45, atributo='tono', sss=0.25, brillo=0.35), idx)


def area(donde, mira, tam, fuerza, color):
    import mathutils
    l = bpy.data.lights.new('area', 'AREA')
    l.energy, l.color, l.size = fuerza, color, tam
    o = bpy.data.objects.new('area', l)
    a, b = mathutils.Vector(bl(donde)), mathutils.Vector(bl(mira))
    o.location, o.rotation_euler = a, (b - a).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o)


def ojo_ref(c):
    return c.V[np.unique([i for f in c.G['helper-l-eye'] for i in f])].mean(0)


def casquete(c, m, idx=2, baja=-0.32, sube=0.0, holgura=0.006, pliegue=0.0, canal=0.0, nuca=0.0, grueso=0.003, seed=2, sub=1, bulto=None, frente=0.0, cerca=1.1):
    """tela o pelo ceñidos al cráneo. baja: hasta qué ángulo desciende; sube: cuánto despeja la frente; nuca: cuánto cae por detrás"""
    n, k = 96, 44
    d = ojo_ref(c) - np.array((0.031, 0.8115, 0.120))
    ce = np.array((0, 0.832, 0.045)) + (0, d[1], d[2])
    P = c.V[np.unique([i for f in c.G['body'] for i in f])]
    P = P[(P[:, 1] > 0.80 + d[1]) & ((P[:, 1] > 0.85 + d[1]) | (np.abs(P[:, 0]) < 0.08))]
    D = P - ce
    L = np.linalg.norm(D, axis=1)
    dn = D / L[:, None]
    r = np.random.default_rng(seed).random(8) * 6.28
    V = []
    for i in range(k):
        q = 1 - i / (k - 1)
        for j in range(n):
            az = 2 * np.pi * j / n
            fr, at = max(0, np.cos(az)), max(0, -np.cos(az))
            e0 = baja - nuca * at + frente * fr ** cerca
            el = e0 + (np.pi / 2 - e0) * i / (k - 1)
            u = np.array((np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)))
            w = np.exp((dn @ u - 1) * 260)
            rr = (w * L).sum() / w.sum()
            pl = pliegue * (np.sin(5 * az + 7 * el + r[0]) + 0.7 * np.sin(9 * az - 6 * el + r[1]) + 0.5 * np.sin(3 * az + 13 * el + r[2])) * (0.3 + 0.7 * at) + canal * np.cos(az * 34)
            b = bulto(az, el) if bulto else 0.0
            V.append(ce + u * (rr + holgura + pl + b) + (0, sube * fr ** 1.2 * q ** 2.2, 0))
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)]
    o = nueva('casquete', bl(np.array(V) @ c.Rg['head'].T + c.Tg['head'] + c.raiz), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = grueso
    return K.pon(o, m, idx, sub)


def en_cabeza(c, P):
    """de coordenadas relativas al centro de los ojos (reposo) al mundo, siguiendo la cabeza"""
    e = ojo_ref(c)
    return (np.asarray(P, float) + (0, e[1], e[2])) @ c.Rg['head'].T + c.Tg['head'] + c.raiz


def o0_reposo(c, l):
    return c.V[np.unique([k for f in c.G[f'helper-{l}-eye'] for k in f])].mean(0)[1]


def ojos(c, mira=None, baja=0.0, iris=(0.07, 0.038, 0.022), blanco=(0.34, 0.28, 0.255)):
    """mira: punto del mundo, o None = al frente de la cara; baja: caída de la mirada (tangente)"""
    for l in 'lr':
        i = np.unique([k for f in c.G[f'helper-{l}-eye'] for k in f])
        P = c.piel(i)
        o0 = P.mean(0)
        R = np.linalg.norm(P - o0, axis=1).max() * 0.985
        g = c.Rg['head'] @ Z
        m = g - baja * (c.Rg['head'] @ Y) if mira is None else np.asarray(mira, float) - o0
        m /= np.linalg.norm(m)
        a, b = np.meshgrid(np.linspace(0, np.pi, 40), np.arange(48) / 48 * 2 * np.pi, indexing='ij')
        u = np.cross(m, Y)
        u /= np.linalg.norm(u)
        w = np.cross(u, m)
        a, b = a.ravel(), b.ravel()
        V = o0 + R * (np.cos(a)[:, None] * m + np.sin(a)[:, None] * (np.cos(b)[:, None] * u + np.sin(b)[:, None] * w)) * (1 + 0.035 * ss(0.42, 0.2, a))[:, None]
        F = [[i * 48 + j, i * 48 + (j + 1) % 48, (i + 1) * 48 + (j + 1) % 48, (i + 1) * 48 + j] for i in range(39) for j in range(48)]
        C = np.array(blanco) + (np.array(iris) - blanco) * ss(0.47, 0.41, a)[:, None]
        C = C + (np.array((0.004, 0.004, 0.005)) - C) * ss(0.21, 0.17, a)[:, None]
        o = nueva('ojo', bl(V), F)
        K.colorea(o, C)
        K.pon(o, K.material('ojo', rug=0.14, atributo='tono', brillo=0.45), 1)
        # solo las de arriba: las de abajo, a esta escala, son ojeras
        fb = max((c.G[f'helper-{l}-eyelashes-{k}'] for k in (1, 2)), key=lambda G: np.mean([c.V[q][1] for f in G for q in f]))
        i, F = recorta(c.V, fb, np.zeros(len(c.V), bool))
        K.pon(nueva('pestañas', bl(c.piel(i)), F), K.material('pestañas', (0.02, 0.012, 0.010), 0.7), 1)


def cejas(c, malla, color=(0.03, 0.018, 0.012), grueso=0.0036, dens=2.6e6, largo=0.0075):
    e = ojo_ref(c)
    def m(v):
        x = np.abs(v[:, 0])
        eje_ = e[1] + 0.025 + 0.06 * np.clip(x - 0.012, 0, 0.022) - 0.22 * np.clip(x - 0.036, 0, 1)
        gr = grueso * ss(0.054, 0.030, x) + 0.0008
        return 0.8 * ss(1.25, 0.55, np.abs(v[:, 1] - eje_) / gr) * ss(0.010, 0.017, x) * ss(0.054, 0.046, x) * (v[:, 2] > e[2] - 0.03)
    K.pelo('cejas', c, malla, m, dens, largo, lambda v: np.c_[np.sign(v[:, 0]), np.full(len(v), 0.30), np.full(len(v), -0.2)], 0.00007, color, 2, 0.25)


def orienta(c, p, r, l, hacia, dorso_a, reposo):
    """gira antebrazo y muñeca para que la mano apunte a `hacia` con el dorso mirando a `dorso_a`. reposo: normal del dorso en reposo"""
    p[f'lowerarm02.{l}'], p[f'wrist.{l}'] = [], [('a', hacia)]
    g = 0.0
    e = np.asarray(hacia, float) / np.linalg.norm(hacia)
    q = np.asarray(dorso_a, float) - e * (np.asarray(dorso_a, float) @ e)
    q /= np.linalg.norm(q)
    for _ in range(4):
        c.posa(p, 1.0, r)
        d = c.Rg[f'wrist.{l}'] @ reposo
        d -= e * (d @ e)
        d /= np.linalg.norm(d)
        g += np.degrees(np.arctan2(np.cross(d, q) @ e, d @ q))
        g = (g + 180) % 360 - 180
        p[f'lowerarm02.{l}'], p[f'wrist.{l}'] = [('t', 0.5 * g)], [('a', hacia), ('t', 0.5 * g)]
    c.posa(p, 1.0, r)
    return p


def cuentas(P, radio, m, idx, paso=None):
    """un hilo de cuentas a lo largo de la curva P"""
    P = np.asarray(P, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(3, int(d[-1] / (paso or radio * 1.92)))
    q = np.linspace(0, d[-1], n)
    C = np.stack([np.interp(q, d, P[:, i]) for i in range(3)], 1)
    a, b = np.meshgrid(np.linspace(0, np.pi, 9), np.arange(12) / 12 * 2 * np.pi, indexing='ij')
    s = np.stack([np.cos(a), np.sin(a) * np.cos(b), np.sin(a) * np.sin(b)], -1).reshape(-1, 3) * radio
    f = [[i * 12 + j, i * 12 + (j + 1) % 12, (i + 1) * 12 + (j + 1) % 12, (i + 1) * 12 + j] for i in range(8) for j in range(12)]
    V, F = K.une([(s * (1 + 0.08 * np.sin(k * 2.4)) + x, f) for k, x in enumerate(C)])
    return K.pon(nueva('cuentas', bl(V), F), m, idx)


def pega(c, V, F, W, P, fuera=0.004, n=3):
    """empuja los puntos P fuera de la piel (V ya posados): para que collares y mechones descansen sobre el cuerpo"""
    from scipy.spatial import cKDTree
    N = normales(V, F)
    t = cKDTree(V)
    P = np.asarray(P, float).copy()
    for _ in range(n):
        d, i = t.query(P)
        h = ((P - V[i]) * N[i]).sum(1)
        P += N[i] * np.clip(fuera - h, 0, None)[:, None] * (d < 0.06)[:, None]
    return P


def perfil_dentro(P, centro, R, perfil):
    """cuánto se mete cada punto P en una pieza de torno (perfil exterior [(radio, altura)…]); positivo = dentro"""
    q = (np.asarray(P) - centro) @ R
    per = np.asarray(perfil, float)
    ra = np.interp(q[:, 1], per[:, 1], per[:, 0], left=-1, right=-1)
    d = ra - np.hypot(q[:, 0], q[:, 2])
    lo = np.where(q[:, 1] < per[0, 1] + 0.004, -1, d)
    return lo


def agarra(c, p, r, l, dentro, dir_, abre, pulgar, topes=((60, 60, 34),) * 4, hol=0.001):
    """cierra cada dedo hasta que toca: búsqueda del último ángulo que no entra en la pieza"""
    we = c.W
    def prueba(f):
        g, _, _ = dedos(c, l, {k: tuple(np.array(topes[k - 2]) * f[k]) for k in (2, 3, 4, 5)}, abre=abre, pulgar=tuple(np.array(pulgar) * f[1]))
        w0 = p.get(f'wrist.{l}')
        p.update(g)
        if w0 is not None:
            p[f'wrist.{l}'] = w0
        c.posa(p, 1.0, r)
    f = {k: 0.0 for k in (1, 2, 3, 4, 5)}
    f[1] = -1.6                                  # el pulgar empieza abierto
    ids = {k: np.flatnonzero(sum(we[:, c.ib[b]] for b in c.orden if b.startswith(f'finger{k}-') and b.endswith(l)) > 0.5) for k in f}
    for paso_ in (0.25, 0.10, 0.04):
        vivo = set(f)
        while vivo:
            for k in vivo:
                f[k] += paso_
            prueba(f)
            for k in list(vivo):
                if dentro(c.piel(ids[k])).max() > -hol or f[k] > 1.4:
                    f[k] -= paso_
                    vivo.discard(k)
    prueba(f)
    return p, f


def alisa_borde(P, F, n=14):
    """quita la sierra que deja el corte de la malla: relaja los bordes libres a lo largo de sí mismos"""
    from collections import Counter
    e = Counter(tuple(sorted((f[i], f[(i + 1) % len(f)]))) for f in F for i in range(len(f)))
    b = np.array([k for k, v in e.items() if v == 1])
    if not len(b):
        return P
    P = P.copy()
    s0 = np.zeros((len(P), 1)); np.add.at(s0, b.ravel(), 1)
    k = s0[:, 0] > 0
    for _ in range(n):
        s = np.zeros_like(P)
        np.add.at(s, b[:, 0], P[b[:, 1]]); np.add.at(s, b[:, 1], P[b[:, 0]])
        P[k] = 0.4 * P[k] + 0.6 * s[k] / s0[k]
    return P
