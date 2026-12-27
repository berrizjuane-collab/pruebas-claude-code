"""ropa.py — patrones de anorak y pantalón sobre el cuerpo, y lo común a todas las tomas: cámara, sol y pases."""
import bpy
import numpy as np

from anorak import *
import piezas as K

X, Y, Z = np.eye(3)


def raiz(c, p):
    c.posa(p)
    r = np.array((0, 0.075, 0)) - c.punto('lowerleg01.L')
    return r


def camara(ojo, mira, foco, W, H, corr=(0.0, 0.0)):
    sc = bpy.context.scene
    o = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(o)
    import mathutils
    a, b = mathutils.Vector(bl(ojo)), mathutils.Vector(bl(mira))
    o.location = a
    o.rotation_euler = (b - a).to_track_quat('-Z', 'Y').to_euler()
    o.data.lens, o.data.sensor_width, o.data.sensor_fit = foco, 36, 'HORIZONTAL'                 # la lente manda sobre el ancho, también en vertical
    o.data.shift_x, o.data.shift_y = corr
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


def faldon(V, F, W, y0, anillos, paso):
    """iguala el borde de abajo y le cose un faldón: el anorak de entonces tapaba la cadera"""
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


CINTURA, HOLGURA = 0.62, 1.0                              # cuánto ciñe el cordón de la cintura y cuánta tela sobra: cada figura puede cambiarlo
TELAS, RECTO = {}, 0.0                                    # RECTO: 1 = blusón de corte recto, sin cadera ni bultos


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
        if RECTO:                                                            # el vientre, plano hasta el bajo
            b = (np.abs(V[:, 0]) < 0.12) & (V[:, 2] > 0)
            tope = V[b & (V[:, 1] > 0.15) & (V[:, 1] < 0.20), 2].max()
            q = b & (V[:, 1] < 0.16)
            V[q, 2] = np.minimum(V[q, 2], tope - 0.035 * (nom == 'cuerpo'))
        if nom == 'anorak':
            V, F, W = faldon(V, F, W, 0.035, 3, 0.036)
        V, F, W, _ = subdivide(V, F, W, np.zeros((len(V), 1)), n)
        nn = normales(alisa(V, F, 6), F)
        bz = W[:, [c.ib[f'{b}.{l}'] for b in ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist') for l in 'LR']].sum(1)
        pin = np.zeros(len(V))
        if nom == 'cuerpo':
            V = V + ((0.010 if RECTO else 0.030) * K.ss(0.20, 0.12, V[:, 1]) * (cual == 'anorak') - 0.003)[:, None] * nn
        elif nom == 'anorak':
            mu = np.minimum(np.linalg.norm(V - c.cab['wrist.L'], axis=1), np.linalg.norm(V - c.cab['wrist.R'], axis=1))
            cin = np.exp(-((V[:, 1] - 0.21) / 0.020) ** 2) * (1 - bz)
            g = (0.036 + 0.026 * K.ss(0.16, 0.06, V[:, 1])) * (1 - bz) + 0.026 * bz
            if RECTO:
                g = (0.034 + 0.030 * np.exp(-((V[:, 1] - 0.235) / 0.085) ** 2) * K.ss(0.02, 0.12, np.abs(V[:, 0])) - 0.012 * K.ss(0.12, 0.04, V[:, 1])) * (1 - bz) + 0.026 * bz
            g = g * HOLGURA * (1 - CINTURA * cin) * np.clip(mu / 0.07, 0.35, 1)
            V = alisa(V, F, 5) + g[:, None] * nn
            pin = np.maximum.reduce([(mu < 0.028) * 1.0, (V[:, 1] > 0.655) * 1.0, 0.75 * (cin > 0.72) * (CINTURA > 0.4)])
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
