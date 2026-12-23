"""suben.py — 25 de enero de 2018: dos hombres suben de noche más de mil metros con la luz de la frente.

    python3 suben.py cose bielecki|urubko anorak|pantalon
    python3 suben.py monta ../../salida/suben.exr W H muestras [alto|bajo]

Interpretación, no retrato: ni el color ni la marca de la ropa salen de fotografías.
"""
import sys

import pelo as PL
from alpinista import *

PEND = np.tan(np.radians(47))
F_ = 'macrodetails/'
JOVEN = {F_ + 'caucasian-male-young': 0.8, F_ + 'caucasian-male-old': 0.2, F_ + 'universal-male-young-averagemuscle-averageweight': 1.0}
QUIEN['bielecki'] = dict(formas=JOVEN, anorak=(0.60, 0.265, 0.055), pantalon=(0.085, 0.095, 0.115), casco=(0.62, 0.60, 0.55), guante=(0.055, 0.055, 0.060))
QUIEN['urubko'] = dict(formas=dict(JOVEN, **{F_ + 'caucasian-male-old': 0.45, F_ + 'caucasian-male-young': 0.55}), anorak=(0.070, 0.190, 0.330), pantalon=(0.085, 0.095, 0.115), casco=(0.46, 0.085, 0.060), guante=(0.055, 0.055, 0.060))
SITIO = dict(bielecki=(0.10, 0.86), urubko=(-0.10, -0.92))                       # x, z de la bota de abajo; van por la misma huella

suelo = lambda x, z: PEND * np.asarray(z, float)
hueco = lambda q, h: np.array((0, 0, 0))


def sobre(x, z, sep=0.0):
    """un punto a `sep` metros de la nieve, medidos hacia fuera de la ladera"""
    n = np.array((0, 1.0, -PEND)) / np.hypot(1, PEND)
    return np.array((x, PEND * z, z)) + n * sep


def pose(c, quien):
    x0, z0 = SITIO[quien]
    sube = 1 if quien == 'bielecki' else -1                                     # qué lado va por delante
    A, B = ('L', 'R') if sube > 0 else ('R', 'L')
    sg = {'L': 1, 'R': -1}
    p = {'root': [('g', X, 20), ('g', Y, 6 * sube)], 'spine05': [('g', X, 5)], 'spine04': [('g', X, 5)], 'spine03': [('g', X, 5), ('g', Y, -3 * sube)], 'spine02': [('g', X, 4), ('g', Y, -4 * sube)], 'spine01': [('g', X, 3)],
         'neck01': [('g', X, -4)], 'neck02': [('g', X, -9)], 'neck03': [('g', X, -11)], 'head': [('g', X, -14), ('g', Y, 5 * sube)],
         f'clavicle.{B}': [('g', Z, 14 * sg[B]), ('g', Y, -8 * sg[B])], f'clavicle.{A}': [('g', Y, -10 * sg[A])]}
    rep = {}
    for l in 'LR':
        d, rep[l], _ = dedos(c, l, {2: (58, 62, 34), 3: (60, 64, 34), 4: (62, 64, 34), 5: (62, 64, 34)}, pulgar=(12, 28, 24))
        p.update(d)
    c.posa(p)
    cad = 0.5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
    bajo, alto = sobre(x0 + 0.13 * sg[B], z0, 0.0) + (0, 0.065, -0.150), sobre(x0 + 0.12 * sg[A], z0 + 0.36, 0.0) + (0, 0.065, -0.150)
    r = np.array((x0, bajo[1] + 0.800, z0 + 0.03)) - cad
    p = piernas(c, p, r, {B: (bajo, (0.10 * sg[B], 0.1, 1)), A: (alto, (0.28 * sg[A], 0.35, 1))})
    p[f'foot.{B}'], p[f'foot.{A}'] = [('a', (0.05 * sg[B], -0.30, 0.95))], [('a', (0.10 * sg[A], -0.22, 0.97))]
    c.posa(p, 1.0, r)
    h = c.punto('upperarm01.L') * 0.5 + c.punto('upperarm01.R') * 0.5
    ma = {B: h + (0.17 * sg[B], 0.31, 0.38), A: h + (0.19 * sg[A], -0.03, 0.44)}
    p = brazos(c, p, r, {l: (ma[l], (0.75 * sg[l], -0.7, -0.25)) for l in 'LR'})
    for l in 'LR':
        p = orienta(c, p, r, l, (-0.10 * sg[l], 0.45, 0.88), (0.90 * sg[l], 0.10, 0.10), rep[l])
    c.posa(p, 1.0, r)
    return p, r


QUE = {q: (lambda c, q=q: pose(c, q)) for q in SITIO}
CAM = dict(ojo=(-6.6, 0.70, -1.30), mira=(0.0, 0.84, 0.22), foco=36.5)


def tecnico(c, l):
    """un piolet de hielo de hoy: mango curvo de aluminio y pico clavado en la nieve"""
    m = 0.5 * (c.punto(f'finger3-1.{l}') + c.punto(f'finger3-3.{l}'))
    sg = 1 if l == 'L' else -1
    n, t_ = np.array((0, 1.0, -PEND)) / np.hypot(1, PEND), np.array((0, PEND, 1.0)) / np.hypot(1, PEND)
    sep = m @ n
    k = np.clip((sep - 0.10) / 0.50, 0.05, 0.92)                                  # el mango se inclina lo justo para que el pico llegue a la nieve
    d = t_ * np.sqrt(1 - k * k) - n * k + (-0.04 * sg, 0, 0); d /= np.linalg.norm(d)
    fuera_ = np.array((0, 0.69, -0.72))
    t = np.linspace(0, 1, 30)[:, None]
    q = m - d * 0.045 + d * 0.50 * t + fuera_ * 0.055 * np.sin(np.pi * t)
    par = [K.tubo(q, np.interp(t[:, 0], [0, .28, .32, 1], [.0175, .0165, .0125, .0125]), 12)]
    V, F = K.une(par)
    K.pon(nueva('mango', bl(V), F), K.material('aluminio', (0.10, 0.10, 0.11), 0.4, brillo=0.5, relieve=((200, 0.001),)), 5)
    top = q[-1]
    e = -n + 0.35 * t_; e = e - d * (e @ d) * 0.6; e /= np.linalg.norm(e)
    print('piolet', l, 'mano a', round(float(sep), 2), 'de la nieve; cabeza a', round(float(top @ n), 2))
    pico = np.array([top, top + e * 0.06 + d * 0.012, top + e * 0.12 + d * 0.004, top + e * 0.175 - d * 0.018])
    pico = suaviza(pico, 8)
    par = [K.tubo(pico, np.linspace(0.0105, 0.0030, len(pico)), 8), K.tubo([top, top - e * 0.055], [0.0110, 0.0150], 8)]
    V, F = K.une(par)
    K.pon(nueva('pico', bl(V), F), K.material('acero', (0.40, 0.41, 0.43), 0.3, metal=0.9, relieve=((120, 0.0008),)), 5)


def frontal(c, m_casco, luz, foco_, mira):
    """casco, cinta y una luz de verdad en la frente"""
    casquete(c, m_casco, 2, baja=0.02, frente=0.34, holgura=0.026, nuca=0.30, bulto=lambda az, el: 0.004 * np.sin(8 * az) ** 8 * (el > 0.5) + 0.004 * (el < 0.34 * max(0, np.cos(az)) ** 1.1 + 0.02 - 0.30 * max(0, -np.cos(az)) + 0.10), grueso=0.004)
    e = ojo_ref(c)
    f = en_cabeza(c, [(0, 0.056, 0.052)])[0]
    fr = c.Rg['head'] @ Z
    V, F = K.tubo([f - fr * 0.012, f + fr * 0.022], [0.021, 0.019], 20)
    K.pon(nueva('frontal', bl(V), F), K.material('foco', (0.05, 0.05, 0.05), 0.4), 4)
    V, F = K.tubo([f + fr * 0.0225, f + fr * 0.0245], [0.015, 0.0145], 20)
    m = K.material('bombilla', (1, 1, 1), 0.4)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (1.0, 0.90, 0.72, 1), 60.0
    K.pon(nueva('bombilla', bl(V), F), m, 8)
    import mathutils
    l = bpy.data.lights.new('frontal', 'SPOT')
    l.energy, l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = luz, (1.0, 0.86, 0.64), np.radians(foco_), 0.75, 0.02
    o = bpy.data.objects.new('frontal', l)
    a = f + fr * 0.03
    o.location = bl(a)
    o.rotation_euler = mathutils.Vector(bl(np.asarray(mira) - a)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o)
    return a


def ladera(paso=0.02):
    m = []
    for q, (x0, z0) in SITIO.items():
        for s, dz in ((1, 0.0), (-1, 0.36)):
            m.append((x0 + 0.13 * s * (1 if q == 'urubko' else -1), z0 + dz - 0.03, 0.075, 0.09, 0, 0.09))
    for k in range(14):
        m.append((0.12 * (-1) ** k, -1.45 - 0.36 * k * 0.72, 0.075, 0.09, 0, 0.09))
    for k in range(3):
        m.append((0.12 * (-1) ** k, -0.42 + 0.36 * k, 0.075, 0.09, 0, 0.09))
    K.nieve(-PEND, m, [], (), x=(-2.6, 2.6), z=(-5.5, 5.5), paso=paso, seed=18)


def atrezo():
    ladera(0.05)


def pluma(ta, color, idx, quita=None):
    """traje de pluma: tabiques cosidos que hinchan la tela"""
    P, F, R = lee_tela(ta)
    P = alisa(P, F, 4)
    N = normales(P, F)
    y = np.where(np.abs(R[:, 0]) > 0.19, np.abs(R[:, 0]), R[:, 1]) / 0.070
    P = P + N * (0.020 * np.abs(np.sin(np.pi * y)) ** 0.55 - 0.002)[:, None]
    if quita is not None:
        q = quita(R)
        F = [f for f in F if not any(q[i] for i in f)]
    o = nueva('pluma', bl(alisa_borde(P, F)), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = 0.004
    return K.pon(o, K.material('nailon', color, 0.45, brillo=0.38, relieve=((420, 0.0005), (60, 0.0040)), tinte=0.10), idx, 1)


def viste_hoy(c, q):
    d = QUIEN[q]
    ta = f'../../cache/2018_{q}_%s.npz'
    zona = lambda V: (V[:, 1] > 0.625) & (np.abs(V[:, 0]) < 0.085)
    _, malla = piel(c, 'clara', zona, frio=0.5, barba=0.5)
    cejas(c, malla, (0.04, 0.026, 0.018))
    ojos(c, None, 0.05)
    tela_ = K.material('capucha', d['anorak'], 0.5, brillo=0.3, relieve=((420, 0.0005), (60, 0.004)), tinte=0.10)
    casquete(c, tela_, 2, baja=-0.95, frente=1.42, holgura=0.012, pliegue=0.0025, seed=5)
    o = K.bufanda(c)
    o.data.materials.clear()
    o.data.materials.append(K.material('cuello_', d['anorak'], 0.5, brillo=0.3, relieve=((420, 0.0005), (60, 0.004)), tinte=0.10))
    pluma(ta % 'anorak', d['anorak'], 2)
    pluma(ta % 'pantalon', d['pantalon'], 3, quita=lambda R: R[:, 1] > 0.105)
    K.bota(c, 'L'), K.bota(c, 'R')
    for l in 'LR':
        guante_puesto(c, l, d['guante'])
        tecnico(c, l)
    # el arnés
    ci = c.cab['spine05'][1]
    P, F, R = lee_tela(ta % 'anorak')
    hu = lambda v: np.asarray(v) @ c.Rg['spine05'].T + c.Tg['spine05'] + c.raiz
    D = P - hu((0, ci - 0.02, 0))
    ej, ex, ez = c.Rg['spine05'] @ Y, c.Rg['spine05'] @ X, c.Rg['spine05'] @ Z
    z = (np.abs(D @ ej) < 0.03) & (np.linalg.norm(D, axis=1) < 0.30)
    a = np.arctan2(D[z] @ ex, D[z] @ ez); rr = np.hypot(D[z] @ ex, D[z] @ ez)
    t = np.linspace(-np.pi, np.pi, 61)
    ra = np.array([np.quantile(rr[np.abs(np.angle(np.exp(1j * (a - x)))) < 0.25], 0.9) if (np.abs(np.angle(np.exp(1j * (a - x)))) < 0.25).any() else 0.17 for x in t])
    L = hu((0, ci - 0.02, 0)) + ((ra + 0.012) * np.sin(t))[:, None] * ex + ((ra + 0.012) * np.cos(t))[:, None] * ez
    par = [K.tubo(L + ej * k, 0.011, 8, False) for k in (-0.012, 0.0, 0.012)]
    V, Fv = K.une(par)
    K.pon(nueva('arnes', bl(V), Fv), K.material('arnes', (0.30, 0.06, 0.05), 0.7, relieve=((300, 0.001),)), 5)
    mochila(c, ta % 'anorak')


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.10, 0.17, 0.42, 1), 0.10
    ladera(0.0125)
    cs = {}
    for q in SITIO:
        c = cs[q] = Cuerpo(QUIEN[q]['formas'])
        pose(c, q)
        viste_hoy(c, q)
    cas = lambda q: K.material('casco', QUIEN[q]['casco'], 0.35, brillo=0.5, relieve=((40, 0.001),))
    A, B = cs['bielecki'], cs['urubko']
    lu = [frontal(A, cas('bielecki'), 260.0, 62, A.punto('head') + (0.1, 1.05, 1.15)), frontal(B, cas('urubko'), 320.0, 58, A.punto('spine04') + (0, 0.05, 0))]
    print('luces', lu)
    sol((0.62, -0.55, 0.42), 0.55, (0.46, 0.62, 1.0), 2.0)                       # un filo de luna por detrás
    o = np.array(CAM['ojo'], float)
    cam = dict(CAM)
    for k, c in (('alto', A), ('bajo', B)):
        if k in sys.argv:
            h = c.punto('spine03')
            cam = dict(ojo=h + (o - h) * 0.55, mira=h, foco=62)
    camara(**cam, W=W, H=H)
    from bpy_extras.object_utils import world_to_camera_view
    import mathutils
    bpy.context.view_layer.update()
    P = [world_to_camera_view(sc, sc.camera, mathutils.Vector(bl(np.asarray(q)))) for q in lu]
    if len(cam) == len(CAM) and cam['foco'] == CAM['foco']:
        np.save('../../salida/suben_luces.npy', np.array([(p.x, 1 - p.y) for p in P]))      # las luces, aunque la cabeza las tape
    if muestras > 0:
        pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        c = Cuerpo(QUIEN[sys.argv[2]]['formas'])
        p, r = QUE[sys.argv[2]](c)
        HZ.CINTURA, HZ.HOLGURA = 0.35, 1.15
        HZ.TELAS.update(dobla=0.8, tenso=14)
        asentada(c, p, r, '2018_' + sys.argv[2], sys.argv[3], cuadros=26, sosten=0.10, encoge=0.05)
    elif sys.argv[1] == 'monta':
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
