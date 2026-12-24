"""noche.py — 25 de abril de 1972: alguien levanta un farol en la ventisca y mira hacia donde no se ve nada.

    python noche.py cose anorak
    python noche.py monta ../../salida/noche.exr W H muestras [cara]

Interpretación: la web cuenta que Andi Schlick salió a buscar a Franz Jäger y murió esa noche. No es un retrato suyo, y el farol es
una licencia: es la luz que viene de la escena anterior. No hay heridas ni cuerpos; solo alguien que busca.
"""
import sys

from comun import *

QUIEN['busca'] = dict(
    formas={**mb(caucasian_male_young=.62, caucasian_male_old=.38, universal_male_young_averagemuscle_averageweight=.7, universal_male_young_averagemuscle_minweight=.3),
            'head/head-oval': .35, 'head/head-fat-decr': .45, 'nose/nose-hump-incr': .30, 'nose/nose-scale-vert-incr': .20, **lados('cheek/%s-cheek-volume-decr', .55), **lados('cheek/%s-cheek-bones-incr', .35)},
    gesto=gesto(**par('InnerBrowUp', .85, .1), **par('BrowDown', .25), **par('LowerLidUp', .40), **par('UpperLidOpen', .30), JawDrop=.30, **par('MouthPullDown', .22), NasolabialDeepener=.40),
    piel=dict(foto='middleage_lightskinned_male_diffuse.png', tinte=(.90, .74, .62), sangre=1.0, sombra=.35, relieve=.0014), edad=.9,
    vello=(.95, .0085, (.085, .050, .030)), iris=(.10, .12, .13),
    anorak=(.40, .085, .030), pantalon=(.07, .07, .09), gorro=(.10, .13, .20), bufanda=(.30, .27, .20), guante=(.30, .17, .08))
GIRO = -38
CAB = np.array((.225, .790, 0.0))                                              # la cabeza
LUZ = np.array((-.168, .905, .175))                                          # el centro del farol
CAM = dict(ojo=(.033, .658, 3.10), mira=(.033, .648, 0.0), foco=68)


def pose(c):
    p, r = planta(c, CAB, GIRO, 4, 2.6, (-4, -9, -2))
    p.update({'clavicle.R': [('g', Z, -16), ('g', Y, -8)]})
    rl, rr = mano(c, p, 'L', (24, 32, 20)), mano(c, p, 'R', (62, 84, 46), pulgar=(20, 34, 26))
    G = rot(Y, GIRO)
    # la derecha sube el farol; la izquierda se protege el pecho
    p = brazos(c, p, r, {'R': (LUZ + (.055, .140, -.010), (.15, -.95, -.30)), 'L': (CAB + (.00, -.37, .25), (.75, -.55, .30))})
    p = orienta(c, p, r, 'R', (-.80, .50, .25), (.45, .80, -.35), rr)
    p = orienta(c, p, r, 'L', (-.92, .30, .20), (-.15, .10, .98), rl)
    c.posa(p, 1.0, r)
    return p, r


def figura():
    c = Cuerpo(QUIEN['busca']['formas'])
    c.nombre = 'busca'
    return c, *pose(c)


def farol(cu):
    """un farol de campaña: base, cuatro varillas, cristal, sombrero y asa. Lo que alumbra es la llama"""
    R = rot(Z, 7)
    q = lambda P: np.asarray(P, float) @ R.T + cu
    me = K.material('laton', (.23, .15, .07), .42, brillo=.6, relieve=((240, .0006),), tinte=.3, metal=.7)
    t = np.linspace(0, 2 * np.pi, 33)[:-1]
    aro = lambda r, y: np.c_[r * np.cos(t), np.full(32, y), r * np.sin(t)]
    par_ = []
    def tapa(pe):
        V = np.concatenate([aro(a, b) for a, b in pe])
        return V, [[i * 32 + j, i * 32 + (j + 1) % 32, (i + 1) * 32 + (j + 1) % 32, (i + 1) * 32 + j] for i in range(len(pe) - 1) for j in range(32)]
    par_.append(tapa([(.001, -.086), (.050, -.086), (.054, -.080), (.052, -.062), (.040, -.054), (.020, -.050), (.001, -.050)]))
    par_.append(tapa([(.044, .052), (.048, .056), (.040, .066), (.026, .074), (.024, .086), (.030, .090), (.012, .098), (.001, .099)]))
    for a in np.radians((20, 110, 200, 290)):
        x, z = .047 * np.cos(a), .047 * np.sin(a)
        par_.append(K.tubo([(x, -.062, z), (x * 1.04, 0, z * 1.04), (x, .056, z)], .0028, 8))
    for y in (-.012, .020):
        par_.append(K.tubo(np.vstack([aro(.0495, y), aro(.0495, y)[:2]]), .0018, 7, False))
    b = np.linspace(0, np.pi, 24)
    par_.append(K.tubo(np.c_[.046 * np.cos(b), .060 + .092 * np.sin(b), 0 * b], .0028, 8))
    V, F = K.une([(q(v), f) for v, f in par_])
    K.pon(nueva('farol', bl(V), F), me, 5, 1)
    # la llama
    y = np.linspace(0, 1, 14)
    V, F = tapa([(max(.0006, .0125 * np.sin(np.pi * a ** .62) ** 1.1), -.046 + .060 * a) for a in y])
    m = bpy.data.materials.new('llama')
    m.use_nodes = True
    e = m.node_tree.nodes['Principled BSDF'].inputs
    e['Emission Color'].default_value, e['Emission Strength'].default_value = (1.0, .58, .20, 1), 90
    ob = K.pon(nueva('llama', bl(q(V)), F), m, 6)
    ob = bpy.data.objects[ob.name] if ob is not None and hasattr(ob, 'name') else bpy.data.objects['llama']
    ob.visible_shadow = False
    l = bpy.data.lights.new('llama', 'POINT')
    l.energy, l.color, l.shadow_soft_size = 11, (1.0, .60, .26), .022
    o = bpy.data.objects.new('llama_l', l)
    o.location = bl(q([(0, -.012, 0)]))[0]
    bpy.context.scene.collection.objects.link(o)


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.10, .16, .34, 1), .10
    c, p, r = figura()
    s = QUIEN['busca']
    ta = '../../cache/noche_%s.npz'
    rostro_h(c, 'busca', np.array((-3.2, .85, 2.2)), 0, escarcha=.9)
    lana = K.material('gorro', s['gorro'], .95, brillo=.1, relieve=((380, .0016), (90, .0025)), tinte=.22, pelusa=.4)
    casquete(c, lana, 2, baja=-.30, frente=.62, holgura=.007, canal=.0014)
    an = K.material('capucha', s['anorak'], .78, brillo=.2, relieve=((700, .0005), (55, .0035)), tinte=.16)
    # la capucha, abierta y agitada por el viento que viene de cara
    casquete(c, an, 2, baja=-.95, frente=1.42, holgura=.026, pliegue=.0055, seed=5, bulto=lambda az, el: .016 * np.exp(-((el - .2) / .5) ** 2) * max(0, -np.cos(az)) + .004 * np.sin(5 * az + 3 * el))
    o = K.bufanda(c, seed=8)
    o.data.materials.clear()
    o.data.materials.append(K.material('bufanda', s['bufanda'], .95, brillo=.08, relieve=((420, .0018), (70, .003)), tinte=.2, pelusa=.5))
    cuello(c, ta % 'anorak', an)
    viste(ta % 'anorak', K.material('anorak', s['anorak'], .78, brillo=.22, relieve=((700, .0005), (55, .0035)), tinte=.16), 2)
    guante_puesto(c, 'L', s['guante']), guante_puesto(c, 'R', s['guante'])
    pu = np.mean([c.punto(f'finger{k}-{j}.R') for k in (2, 3, 4) for j in (1, 2, 3)], 0)            # el farol cuelga del puño
    farol(pu - rot(Z, 7) @ (0, .152, 0))
    print('farol', pu - rot(Z, 7) @ (0, .152, 0), flush=True)
    # la noche: un filo azul por detrás, para que la espalda no se pierda del todo
    area((1.5, 1.4, -1.4), (.3, .6, 0), 1.2, 9, (.35, .52, 1.0))
    cam = dict(CAM)
    if 'cara' in sys.argv:
        h, e = c.punto('head') + (-.03, .04, 0), np.array(CAM['ojo'])
        cam = dict(ojo=h + (e - h) * .5, mira=h, foco=120)
    camara(**cam, W=W, H=H)
    pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        c, p, r = figura()
        HZ.CINTURA, HZ.HOLGURA, HZ.RECTO = .45, 1.15, 1.0
        HZ.TELAS.update(dobla=.10, tenso=12)
        asentada(c, p, r, 'noche', sys.argv[2], cuadros=30, sosten=.06, encoge=-.03)
    else:
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
