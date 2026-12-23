"""herzog.py — 3 de junio de 1950, en la bajada: la mano abierta y los guantes que se van ladera abajo.

    python3 herzog.py pose ../../salida/pose.png        → la pose, en arcilla
"""
import sys

import bpy
import numpy as np

from anorak import *
from cuerpo import Cuerpo, dedos, ik
import piezas as K

FORMAS = {'macrodetails/caucasian-male-young': 0.8, 'macrodetails/caucasian-male-old': 0.2,
          'macrodetails/universal-male-young-averagemuscle-averageweight': 0.6, 'macrodetails/universal-male-young-averagemuscle-minweight': 0.4,
          'expression/units/caucasian/mouth-open': 0.35, 'expression/units/caucasian/eyebrows-left-inner-up': 0.8,
          'expression/units/caucasian/eyebrows-right-inner-up': 0.8, 'nose/nose-hump-incr': 0.5, 'cheek/l-cheek-volume-decr': 0.5,
          'cheek/l-cheek-bones-incr': 0.5}
LADERA = np.tan(np.radians(24))
X, Y, Z = np.eye(3)


def pose(c):
    p = {
        'root': [('g', X, 16), ('g', Y, -10)],
        'spine05': [('g', X, 7)], 'spine04': [('g', X, 6), ('g', Y, -4)], 'spine03': [('g', X, 6), ('g', Y, -5)],
        'spine02': [('g', X, 4), ('g', Y, -5), ('g', Z, -3)], 'spine01': [('g', X, 3), ('g', Y, -4)],
        'neck01': [('g', X, -5), ('g', Y, 8)], 'neck02': [('g', X, -6), ('g', Y, 14)], 'neck03': [('g', X, -5), ('g', Y, 14)], 'head': [('g', X, 2), ('g', Y, 13), ('g', Z, -7)],
        # rodilla izquierda en la nieve; pie derecho plantado ladera abajo
        'upperleg01.L': [('a', (0.16, -0.97, 0.10))], 'upperleg02.L': [('a', (0.16, -0.97, 0.10))],
        'lowerleg01.L': [('a', (0.08, 0.34, -0.94))], 'foot.L': [('a', (0.04, -0.72, -0.58))],
        'upperleg01.R': [('a', (-0.36, -0.28, 0.90))], 'upperleg02.R': [('a', (-0.36, -0.28, 0.90))],
        'lowerleg01.R': [('a', (-0.06, -1.0, 0.06))], 'foot.R': [('a', (-0.18, -0.74, 0.64))],
        # el brazo que se estira
        'clavicle.L': [('g', Y, -14), ('g', Z, 4)], 'shoulder01.L': [('g', Y, -10)],
        'upperarm01.L': [('a', (0.36, -0.30, 0.88))], 'lowerarm01.L': [('a', (0.22, -0.16, 0.96))], 'lowerarm02.L': [('t', -30)],
        'wrist.L': [('t', -28), ('a', (0.16, -0.02, 0.98))],
        # la otra mano, apoyada en el muslo
        'clavicle.R': [('g', Z, 3)],
        'upperarm01.R': [('a', (-0.52, -0.78, 0.36))], 'lowerarm01.R': [('a', (0.30, -0.42, 0.86))], 'lowerarm02.R': [('t', -20)],
        'wrist.R': [('t', -20), ('a', (0.10, -0.36, 0.92))],
    }
    d, *_ = dedos(c, 'L', {2: (-6, 6, 4), 3: (2, 10, 6), 4: (8, 14, 8), 5: (2, 12, 8)}, abre=(0, 8, 1, -6, -15), pulgar=(-10, 0, 2))
    p.update(d)
    d, *_ = dedos(c, 'R', {2: (24, 26, 14), 3: (28, 28, 14), 4: (30, 30, 16), 5: (30, 30, 16)}, abre=(0, 3, 0, -3, -7), pulgar=(4, 10, 8))
    p.update(d)
    for q in ('upperarm01', 'lowerarm01'):
        p.pop(q + '.L', None), p.pop(q + '.R', None)
    r = raiz(c, p)
    c.posa(p, 1.0, r)
    for l, mano, codo in (('L', (0.30, 0.52, 0.93), (0.5, -0.8, 0)), ('R', c.punto('lowerleg01.R') + (0.015, 0.150, -0.135), (-0.9, 0.1, -0.5))):
        a, b = ik(c, f'upperarm01.{l}', f'lowerarm01.{l}', f'wrist.{l}', mano, codo)
        p[f'upperarm01.{l}'], p[f'lowerarm01.{l}'] = [('a', a)], [('a', b)]
    return p


def raiz(c, p):
    c.posa(p)
    r = np.array((0, 0.075, 0)) - c.punto('lowerleg01.L')
    return r


def camara(ojo, mira, foco, W, H):
    sc = bpy.context.scene
    o = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(o)
    import mathutils
    a, b = mathutils.Vector(bl(ojo)), mathutils.Vector(bl(mira))
    o.location = a
    o.rotation_euler = (b - a).to_track_quat('-Z', 'Y').to_euler()
    o.data.lens, o.data.sensor_width = foco, 36
    sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    return o


def vacia():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    return sc


def sol(direccion, fuerza, color, ang=1.0):
    import mathutils
    l = bpy.data.lights.new('sol', 'SUN')
    l.energy, l.color, l.angle = fuerza, color, np.radians(ang)
    o = bpy.data.objects.new('sol', l)
    o.rotation_euler = mathutils.Vector(bl(direccion)).to_track_quat('-Z', 'Y').to_euler()   # direccion: hacia donde viaja la luz
    bpy.context.scene.collection.objects.link(o)


def pinta_en(ruta, muestras):
    sc = bpy.context.scene
    sc.cycles.samples = muestras
    sc.render.filepath = ruta
    bpy.ops.render.render(write_still=True)


CAM = dict(ojo=(1.75, 0.62, 2.55), mira=(0.12, 0.42, 0.22), foco=44)

def faldon(V, F, W, y0, anillos, paso):
    """iguala el borde de abajo y le cose un faldón: el anorak de 1950 tapaba la cadera"""
    from collections import Counter
    n = Counter(tuple(sorted((f[i], f[(i + 1) % len(f)]))) for f in F for i in range(len(f)))
    b = [(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f)) if n[tuple(sorted((f[i], f[(i + 1) % len(f)])))] == 1]
    b = [(i, j) for i, j in b if V[i, 1] < 0.12 and V[j, 1] < 0.12 and abs(V[i, 0]) < 0.25]
    ids = sorted({i for e in b for i in e})
    V = V.copy()
    V[ids, 1] = y0
    ce = V[ids].mean(0)
    pa = np.zeros(W.shape[1])
    ant = {i: i for i in ids}
    for k in range(1, anillos + 1):
        m = {}
        for i in ids:
            q = V[i].copy()
            q[1] = y0 - paso * k
            q[[0, 2]] = ce[[0, 2]] + (V[i] - ce)[[0, 2]] * (1 + 0.035 * k)
            m[i] = len(V)
            V, W = np.vstack([V, q]), np.vstack([W, W[i] * 0.55 + W[ids].mean(0) * 0.45])
        F = F + [[ant[j], ant[i], m[i], m[j]] for i, j in b]
        ant = m
    return V, F, W


def corta(c, p, r, cual, S):
    """el patrón del anorak o del pantalón y el cuerpo que va dentro, en cada punto S de la pose"""
    todos = c.G['helper-tights']
    y, ax = c.V[:, 1], np.abs(c.V[:, 0])
    brazo = sum(c.W[:, c.ib[f'{b}.{l}']] for b in ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist') for l in 'LR') > 0.5
    malla = {}
    for nom, quita, n in (('cuerpo', np.zeros(len(y), bool), 1), ('anorak', ((y < 0.03) & ~brazo) | (y > 0.665), 2), ('pantalon', brazo | (y > 0.17) | (y < -0.735), 2)):
        if nom not in ('cuerpo', cual):
            continue
        F = [f for f in todos if not any(quita[i] for i in f)]
        idx = np.unique([i for f in F for i in f])
        m = {int(a): k for k, a in enumerate(idx)}
        F = [[m[i] for i in f] for f in F]
        V, W = c.V[idx].copy(), c.W[idx]
        if nom == 'anorak':
            V, F, W = faldon(V, F, W, 0.035, 3, 0.036)
        V, F, W, _ = subdivide(V, F, W, np.zeros((len(V), 1)), n)
        nn = normales(alisa(V, F, 6), F)
        bz = W[:, [c.ib[f'{b}.{l}'] for b in ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist') for l in 'LR']].sum(1)
        pin = np.zeros(len(V))
        if nom == 'cuerpo':
            V = V + (0.030 * K.ss(0.20, 0.12, V[:, 1]) * (cual == 'anorak') - 0.003)[:, None] * nn
        elif nom == 'anorak':
            mu = np.minimum(np.linalg.norm(V - c.cab['wrist.L'], axis=1), np.linalg.norm(V - c.cab['wrist.R'], axis=1))
            cin = np.exp(-((V[:, 1] - 0.21) / 0.020) ** 2) * (1 - bz)
            g = (0.036 + 0.026 * K.ss(0.16, 0.06, V[:, 1])) * (1 - bz) + 0.026 * bz
            g = g * (1 - 0.62 * cin) * np.clip(mu / 0.07, 0.35, 1)
            V = alisa(V, F, 5) + g[:, None] * nn
            pin = np.maximum.reduce([(mu < 0.028) * 1.0, (V[:, 1] > 0.655) * 1.0, 0.75 * (cin > 0.72)])
        else:
            g = 0.034 + 0.012 * np.exp(-((V[:, 1] + 0.30) / 0.14) ** 2)
            V = alisa(V, F, 5) + (g * np.clip((V[:, 1] + 0.74) / 0.12, 0.3, 1))[:, None] * nn
            pin = ((V[:, 1] > 0.12) | (V[:, 1] < -0.66)) * 1.0
        poses = []
        for q in S:
            c.posa(p, q, r)
            poses.append(c.piel(V=V, W=W))
        malla[nom] = (V, F, poses, pin)
    return malla


def cose(c, p, r, cual):
    """corta y simula el anorak y el pantalón; guarda la tela ya asentada"""
    import time
    N, t0 = 48, time.time()
    print('empieza', cual, flush=True)
    malla = corta(c, p, r, cual, np.linspace(0, 1, 9))
    sc = vacia()
    o = {}
    for nom, (V, F, poses, pin) in malla.items():
        o[nom] = nueva(nom, bl(poses[0]), F)
        claves(o[nom], poses, 1, 34)
    cm = o['cuerpo'].modifiers.new('c', 'COLLISION')
    o['cuerpo'].collision.thickness_outer, o['cuerpo'].collision.cloth_friction = 0.004, 12
    if cual == 'pantalon':
        tela(o[cual], malla[cual][3], masa=0.45, tenso=15, dobla=0.5, crece=0.045, fin=N, calidad=5)
    else:
        tela(o[cual], malla[cual][3], masa=0.28, tenso=14, dobla=0.22, crece=0.045, fin=N, calidad=5)
    print('puntos', {k: len(v[0]) for k, v in malla.items()}, f'{time.time() - t0:.0f} s', flush=True)
    simula(N)
    np.savez(TELA % cual, P=resultado(o[cual]), F=np.array(malla[cual][1]), R=malla[cual][0])
    print('tela', cual, f'{time.time() - t0:.0f} s')


def arcilla(c, p, r, ruta, tela_=True):
    c.posa(p, 1.0, r)
    sc = vacia()
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.30, 0.38, 0.6, 1)
    P = c.piel()
    fb = [f for f in c.G['body'] if all((c.V[i, 1] > 0.62 and abs(c.V[i, 0]) < 0.12) or abs(c.V[i, 0]) > 0.46 or c.V[i, 1] < -0.68 for i in f)]
    idx, F = recorta(P, fb, np.zeros(len(P), bool))
    nueva('piel', bl(P[idx]), F).modifiers.new('s', 'SUBSURF').render_levels = 1
    if tela_:
        for k in ('anorak', 'pantalon'):
            d = np.load(TELA % k)
            nueva(k, d['P'], d['F']).modifiers.new('s', 'SUBSURF').render_levels = 1
    q = 3.0
    nueva('nieve', bl([(-q, LADERA * q, -q), (q, LADERA * q, -q), (q, -LADERA * q, q), (-q, -LADERA * q, q)]), [[0, 3, 2, 1]], False)
    sol((-0.62, -0.5, -0.25), 3.0, (1, .9, .78))
    camara(**CAM, W=960, H=540)
    pinta_en(ruta, 24)


def pases(ruta, muestras):
    sc = bpy.context.scene
    vl = sc.view_layers[0]
    vl.use_pass_object_index = vl.use_pass_normal = vl.use_pass_z = True
    im = sc.render.image_settings
    if hasattr(im, 'media_type'):
        im.media_type = 'MULTI_LAYER_IMAGE'
    im.file_format, im.color_depth = 'OPEN_EXR_MULTILAYER', '16'
    sc.render.film_transparent = True
    sc.cycles.samples = muestras
    sc.cycles.max_bounces = 6
    sc.render.filepath = ruta
    bpy.ops.render.render(write_still=True)


def suelo(W, H, u, v):
    """punto de la ladera (sin relieve) que cae en la fracción (u, v) del cuadro"""
    o, m = np.array(CAM['ojo'], float), np.array(CAM['mira'], float)
    d = (m - o) / np.linalg.norm(m - o)
    R = np.cross(d, (0, 1, 0))
    R /= np.linalg.norm(R)
    U, k = np.cross(R, d), 36 / CAM['foco']
    q = d + R * (u - 0.5) * k + U * (0.5 - v) * k * H / W
    t = -(o[1] + LADERA * o[2]) / (q[1] + LADERA * q[2])
    return o + q * t


def monta(c, p, r, W, H, ruta, muestras):
    c.posa(p, 1.0, r)
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.19, 0.31, 0.66, 1), 0.62
    sol(-np.array(SOL), 4.6, (1.0, 0.86, 0.68), 0.8)
    g1, g2 = suelo(W, H, 0.285, 0.800), suelo(W, H, 0.130, 0.790)
    # la nieve, con la rodilla y la bota hundidas, las huellas que bajan de la cima y el rastro de los guantes
    kn, an = c.punto('lowerleg01.L'), c.punto('foot.L')
    fr, tr = c.punto('foot.R'), c.punto('foot.R', True)
    m = [(kn[0], kn[2] - 0.02, 0.13, 0.17, 0, 0.075), ((kn[0] + an[0]) / 2, (kn[2] + an[2]) / 2, 0.10, 0.28, 0, 0.055),
         ((fr[0] + tr[0]) / 2, (fr[2] + tr[2]) / 2 + 0.03, 0.125, 0.27, np.arctan2(tr[0] - fr[0], tr[2] - fr[2]), 0.060), (PACK[0], PACK[2], 0.24, 0.19, 0, 0.05)]
    for k in range(6):
        m.append((-0.32 + 0.11 * (-1) ** k - 0.10 * k, -0.95 - 0.52 * k, 0.085, 0.17, 0.25, 0.085))
    o1, o2 = suelo(W, H, 0.40, 0.735)[[0, 2]], suelo(W, H, 0.385, 0.700)[[0, 2]]
    sur = [([o1, 0.5 * (o1 + g1[[0, 2]]) + (0.03, 0.02), g1[[0, 2]]], 0.040, 0.020), ([o2, 0.5 * (o2 + g2[[0, 2]]) + (-0.03, -0.03), g2[[0, 2]]], 0.034, 0.018)]
    hoyos = [(0.5 * (fr[0] + tr[0]), 0.5 * (fr[2] + tr[2]) + 0.03, 0.42, 0.012), (an[0], an[2] - 0.05, 0.30, 0.05)]
    alto = K.nieve(LADERA, m, sur, hoyos)
    # la figura
    _, malla = K.piel(c, r)
    ab = lambda x, y, z: np.array((x, y, z), float)
    f_c = c.Rg['head'].T
    abajo = lambda v: np.c_[np.sign(v[:, 0]) * 0.18, np.full(len(v), -1.0), np.full(len(v), 0.25)]
    K.pelo('barba', c, malla, K.barba, 1.7e6, 0.0062, abajo, 0.00008, (0.075, 0.042, 0.024), 1, 0.45)
    def ceja(v):
        x = np.abs(v[:, 0])
        eje_ = 0.8365 + 0.06 * np.clip(x - 0.012, 0, 0.022) - 0.22 * np.clip(x - 0.036, 0, 1)
        gr = 0.0036 * K.ss(0.054, 0.030, x) + 0.0008
        return 0.8 * K.ss(1.25, 0.55, np.abs(v[:, 1] - eje_) / gr) * K.ss(0.010, 0.017, x) * K.ss(0.054, 0.046, x) * (v[:, 2] > 0.09)
    K.pelo('cejas', c, malla, ceja, 2.6e6, 0.0075, lambda v: np.c_[np.sign(v[:, 0]) * 1.0, np.full(len(v), 0.30), np.full(len(v), -0.2)], 0.00007, (0.05, 0.027, 0.016), 2, 0.25)
    patilla = lambda v: K.ss(0.052, 0.066, np.abs(v[:, 0])) * K.ss(0.795, 0.805, v[:, 1]) * K.ss(0.852, 0.840, v[:, 1]) * K.ss(0.088, 0.066, v[:, 2]) * K.ss(0.030, 0.045, v[:, 2])
    K.pelo('patillas', c, malla, patilla, 4e6, 0.016, abajo, 0.0001, (0.04, 0.022, 0.013), 4, 0.35)
    ga = ab(g1[0], alto(*g1[[0, 2]]), g1[2])
    K.ojos(c, ga)
    K.gorro(c)
    K.bufanda(c)
    for k, m_ in (('anorak', K.material('anorak', (0.50, 0.275, 0.075), 0.78, brillo=0.22, relieve=((700, 0.0005), (55, 0.0035)), tinte=0.16)),
                  ('pantalon', K.material('pantalon', (0.105, 0.115, 0.150), 0.9, brillo=0.12, relieve=((600, 0.0008), (60, 0.003)), tinte=0.2, pelusa=0.3))):
        d = np.load(TELA % k)
        o = nueva(k, d['P'], d['F'])
        o.modifiers.new('g', 'SOLIDIFY').thickness = 0.0025
        K.pon(o, m_, 2 if k == 'anorak' else 3, 1)
    K.bota(c, 'R')
    K.bota(c, 'L')
    # los guantes
    pe = np.arctan(LADERA)
    base = np.stack([(1, 0, 0), (0, np.cos(pe), np.sin(pe)), (0, -np.sin(pe), np.cos(pe))], 1)
    from cuerpo import rot
    # tendidos sobre la nieve, con el dorso hacia el ojo: uno de cara, el otro ya volcando
    mirame = lambda q, g, a: base @ rot((0, 1, 0), g) @ rot((0, 0, 1), a[0]) @ rot((1, 0, 0), a[1])
    K.guante(c, dedos, 'L', ga + (0, 0.050, 0), mirame(ga, -50, (-40, -34)), 4)
    gb = ab(g2[0], alto(*g2[[0, 2]]), g2[2])
    K.guante(c, dedos, 'R', gb + (0, 0.085, 0), mirame(gb, -12, (-48, -44)), 8)
    # detrás: la mochila abierta y el piolet
    K.mochila(ab(PACK[0], alto(PACK[0], PACK[2]) - 0.05, PACK[2]), rot((0, 1, 0), 30) @ rot((1, 0, 0), -14) @ rot((0, 0, 1), -7))
    K.piolet(ab(AXE[0], alto(AXE[0], AXE[1]) - 0.30, AXE[1]), (-0.10, 1, 0.06), (0.8, 0, 0.7))
    cam = CAM
    if 'cara' in sys.argv:
        h = c.punto('head') + (0, 0.05, 0)
        cam = dict(ojo=h + (np.array(CAM['ojo']) - h) * 0.42, mira=h - (0, 0.03, 0), foco=95)
    if 'bota' in sys.argv:
        h = c.punto('foot.R')
        cam = dict(ojo=h + (np.array(CAM['ojo']) - h) * 0.6, mira=h, foco=70)
    if 'guantes' in sys.argv:
        cam = dict(ojo=ga + (np.array(CAM['ojo']) - ga) * 0.8, mira=0.5 * (ga + gb), foco=70)
    if 'mano' in sys.argv:
        h = c.punto('finger3-1.L')
        cam = dict(ojo=h + (np.array(CAM['ojo']) - h) * 0.6, mira=h, foco=95)
    camara(**cam, W=W, H=H)
    pases(ruta, muestras)


CAM = dict(ojo=(2.20, 0.20, 2.62), mira=(-0.10, 0.395, 0.44), foco=41)
SOL = (-0.62, 0.36, 0.46)                                  # hacia dónde está el sol: bajo, a la izquierda del cuadro
PACK, AXE = (0.27, 0.0, -0.74), (-0.22, -1.02)
TELA = '../../cache/herzog_%s.npz'

if __name__ == '__main__':
    c = Cuerpo(FORMAS)
    p = pose(c)
    r = raiz(c, p)
    if sys.argv[1] == 'cose':
        cose(c, p, r, sys.argv[2])
    elif sys.argv[1] == 'monta':
        monta(c, p, r, int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
    else:
        arcilla(c, p, r, sys.argv[2], 'tela' in sys.argv)
