"""expedicion.py — las demás personas del trazo: los dos del 15 de mayo, los cuatro del 17, la tormenta de 1954, Mulgrew en 1961, Kitty Calhoun en 1990 y
los dos del invierno de 2009.

    python3 expedicion.py pose dos ../../salida/pose.png                en maniquí
    python3 expedicion.py cose terray anorak|pantalon
    python3 expedicion.py monta dos ../../salida/dos.exr W H muestras [cámara]

La web dice quiénes fueron, qué día y qué pasó. No dice cómo iban vestidos ni qué cara pusieron: ropa, gestos y rostros son una interpretación, no un
retrato, y ninguno sale de fotografías.
"""
import os
import sys

from los_tres import *                                                       # noqa: F401,F403
from pelo import melena

UM = F_ + 'universal-male-young-averagemuscle-averageweight'
UF = F_ + 'universal-female-young-averagemuscle-averageweight'
dos_lados = lambda n, w: {n.replace('*', q): w for q in 'lr'}


def hombre(joven, viejo, foto, tinte, sangre, sombra, vello, iris, gesto_, cara_, **ropa):
    f = {F_ + 'caucasian-male-young': joven, F_ + 'caucasian-male-old': viejo, UM: 1.0, **cara_}
    return dict(formas=f, gesto=gesto_, piel=dict(foto=foto + '_lightskinned_male_diffuse' + ('2' if foto.endswith('*') else '') + '.png', tinte=tinte, sangre=sangre, sombra=sombra, relieve=0.0014), vello=vello, iris=iris, **ropa)


RISA = lambda a, b, j, **k: gesto(**{**par('MouthPullUp', a, .08), **par('CheekUp', a), **par('LowerLidUp', .6), **par('UpperLidClosed', b), 'NasolabialDeepener': .9, 'UpperLipStretched': .5, 'JawDrop': j, 'UpperLipUp': .18, **k})
QUIEN['terray'] = hombre(.45, .55, 'middleage', (.92, .75, .62), .75, .5, (.75, .0060, (.075, .046, .028)), (.06, .05, .03), RISA(.95, .28, .34, **par('OuterBrowUp', .2)),
                         {'head/head-square': .55, 'chin/chin-width-incr': .5, 'chin/chin-cleft-incr': .6, 'nose/nose-width1-incr': .3, **dos_lados('cheek/*-cheek-volume-incr', .25)},
                         anorak=(.115, .150, .085), pantalon=(.10, .10, .12), gorro=(.36, .10, .045), bufanda=(.42, .38, .30), guante=(.36, .22, .10))
QUIEN['couzy'] = hombre(.80, .20, 'young', (.93, .80, .70), .85, .4, (.42, .0045, (.055, .035, .024)), (.05, .07, .09), RISA(.75, .02, .55, **par('InnerBrowUp', .5), **par('OuterBrowUp', .4)),
                        {'head/head-oval': .4, 'head/head-fat-decr': .45, 'chin/chin-width-decr': .4, 'nose/nose-point-up': .3, 'nose/nose-scale-horiz-decr': .3},
                        anorak=(.20, .25, .29), pantalon=(.09, .10, .13), gorro=(.050, .085, .150), bufanda=(.40, .13, .06), guante=(.24, .13, .065))
QUIEN['bouvier'] = hombre(.35, .65, 'old', (.90, .76, .65), .75, .3, (.9, .0075, (.125, .078, .045)), (.05, .07, .06), RISA(1.0, .34, .75, UpperLipUp=.3),
                          {'nose/nose-hump-incr': .65, 'head/head-scale-vert-incr': .3, 'head/head-fat-decr': .3, 'chin/chin-prominent-incr': .3},
                          anorak=(.40, .150, .050), pantalon=(.10, .10, .12), gorro=(.10, .13, .11), bufanda=(.10, .13, .24), guante=(.32, .19, .09))
QUIEN['coupe'] = hombre(.55, .45, 'middleage', (.94, .74, .62), 1.0, .5, (.5, .0045, (.05, .03, .02)), (.07, .04, .02), RISA(.8, .25, .62, **par('InnerBrowUp', .7)),
                        {'head/head-round': .5, 'nose/nose-volume-incr': .4, 'cheek/l-cheek-volume-incr': .35, 'cheek/r-cheek-volume-incr': .35},
                        anorak=(.060, .150, .155), pantalon=(.10, .09, .09), gorro=(.42, .30, .11), bufanda=(.36, .33, .27), guante=(.30, .17, .08))
QUIEN['leroux'] = hombre(.70, .30, 'young', (.90, .76, .65), .7, .5, (.6, .0050, (.035, .022, .016)), (.045, .028, .016), RISA(.70, .30, .16, **par('OuterBrowUp', .1)),
                         {'head/head-rectangular': .4, 'nose/nose-greek-incr': .45, 'chin/chin-height-incr': .3, 'eyebrows/eyebrows-trans-down': .3},
                         anorak=(.33, .27, .175), pantalon=(.12, .10, .08), gorro=(.055, .060, .105), bufanda=(.30, .055, .045), guante=(.20, .12, .07))
QUIEN['vialatte'] = hombre(.88, .12, 'young', (.95, .80, .71), .9, .25, (.30, .0040, (.13, .085, .045)), (.07, .09, .08), RISA(.9, .12, .42, **par('InnerBrowUp', .8)),
                           {'head/head-diamond': .4, 'head/head-fat-decr': .4, 'nose/nose-curve-concave': .4, 'nose/nose-point-width-decr': .3},
                           anorak=(.23, .050, .060), pantalon=(.10, .11, .14), gorro=(.33, .31, .26), bufanda=(.055, .10, .12), guante=(.36, .28, .17))
NADA = gesto(**par('LowerLidUp', .2))
QUIEN['delante'] = hombre(.5, .5, 'middleage', (.9, .75, .62), .7, .5, (.6, .005, (.05, .03, .02)), (.06, .04, .02), NADA, {}, anorak=(.20, .17, .12), pantalon=(.09, .10, .12), gorro=(.20, .055, .045), bufanda=(.3, .27, .2), guante=(.24, .14, .07))
QUIEN['detras'] = hombre(.5, .5, 'middleage', (.9, .75, .62), .7, .5, (.6, .005, (.05, .03, .02)), (.06, .04, .02), NADA, {}, anorak=(.13, .155, .20), pantalon=(.10, .09, .09), gorro=(.10, .11, .15), bufanda=(.3, .27, .2), guante=(.24, .14, .07))
QUIEN['mulgrew'] = hombre(.7, .3, 'middleage', (.9, .75, .62), .7, .5, (.6, .005, (.05, .03, .02)), (.06, .04, .02), NADA, {}, anorak=(.21, .24, .22), pantalon=(.10, .10, .12), gorro=(.33, .10, .06), bufanda=(.32, .28, .22), guante=(.22, .13, .07))
QUIEN['kitty'] = dict(formas={F_ + 'caucasian-female-young': .78, F_ + 'caucasian-female-old': .22, UF: 1.0, 'head/head-oval': .3, 'cheek/l-cheek-bones-incr': .35, 'cheek/r-cheek-bones-incr': .35, 'nose/nose-point-up': .2},
                      gesto=gesto(**par('LowerLidUp', .35), **par('UpperLidClosed', .12), **par('MouthPullUp', .28), JawDrop=.16, **par('OuterBrowUp', .25)),
                      piel=dict(foto='middleage_lightskinned_female_diffuse.png', tinte=(.95, .80, .70), sangre=.75, sombra=0.0, relieve=.0012), edad=.22, vello=(0.0, .003, (.20, .13, .070)), iris=(.075, .10, .105),
                      anorak=(.075, .115, .30), pantalon=(.05, .05, .07), gorro=(.60, .17, .05), bufanda=(.30, .10, .20), guante=(.045, .045, .055))


# ------------------------------------------------------------------ posturas
def cuelga(c, cabeza, giro, vence, dobla, ladea=0, cuello=(0, 0, 0), base=(0, 0)):
    """el cuerpo colgado de su cabeza. giro: a dónde mira el pecho; vence: inclinación de la cadera; dobla: por vértebra; cuello: (baja, gira, ladea)"""
    g = np.radians(giro)
    lat, fre = np.array((np.cos(g), 0, -np.sin(g))), np.array((np.sin(g), 0, np.cos(g)))            # ejes de cabecear y de ladear
    p = {'root': [('g', Y, giro), ('g', lat, vence), ('g', fre, ladea)], **{f'spine0{k}': [('g', lat, dobla)] for k in (5, 4, 3, 2, 1)}}
    for h, k in (('neck01', .20), ('neck02', .22), ('neck03', .23), ('head', .35)):
        p[h] = [('g', Y, k * cuello[1]), ('g', lat, k * cuello[0]), ('g', fre, k * cuello[2])]
    p.update(QUIEN[c.nombre]['gesto'])
    c.posa(p)
    return p, np.asarray(cabeza, float) - c.punto('head')


def manos_a(c, p, r, metas):
    """metas: {lado: (muñeca, codo, hacia, dorso, curva)}"""
    rep = {l: mano(c, p, l, *([m[4]] if len(m) > 4 else [])) for l, m in metas.items()}
    p = brazos(c, p, r, {l: m[:2] for l, m in metas.items()})
    for l, m in metas.items():
        p = orienta(c, p, r, l, m[2], m[3], rep[l])
    c.posa(p, 1.0, r)
    return p


PUNO = (62, 66, 36)
AGARRE = np.array((0.005, 0.665, 0.02))


def p_terray(c):
    p, r = cuelga(c, (0.215, 0.930, -0.03), -62, 26, 7.0, 0, (4, 8, -4))
    p = manos_a(c, p, r, {'R': (AGARRE + (0.075, 0.060, -0.01), (0.1, 0.25, -1.0), (-0.72, -0.68, 0.05), (0.05, 0.25, 0.97), (40, 44, 24)),
                          'L': ((0.300, 0.555, 0.340), (0.75, 0.2, 0.7), (-0.35, -0.72, 0.55), (0.55, 0.45, 0.70), PUNO)})
    p = piernas(c, p, r, {'L': ((0.42, 0.13, 0.26), (-0.75, 0.75, 0.35)), 'R': ((0.98, 0.26, -0.10), (-0.7, -0.4, 0.1))})
    c.posa(p, 1.0, r)
    return p, r


def p_couzy(c):
    p, r = cuelga(c, (-0.255, 0.350, 0.075), 60, 20, 2.5, 0, (-34, 4, 6))
    p.update({'clavicle.L': [('g', Z, 16)]})
    p = manos_a(c, p, r, {'L': (AGARRE + (-0.070, -0.070, 0.02), (0.4, -0.6, -0.8), (0.70, 0.70, -0.02), (-0.1, 0.25, 0.96), (44, 48, 26)),
                          'R': ((0.020, 0.035, 0.300), (-0.6, -0.5, 0.5), (0.72, 0.10, 0.68), (0.1, 0.9, 0.4), PUNO)})
    p = piernas(c, p, r, {'R': ((-0.42, -0.98, 0.20), (0.8, 0.3, 0.5)), 'L': ((-0.10, -0.78, -0.02), (0.9, 0.4, 0.0))})
    c.posa(p, 1.0, r)
    return p, r


def p_bouvier(c):
    p, r = cuelga(c, (-0.800, 0.770, 0.02), 10, -3, 0.5, -3, (-8, 12, 6))
    p.update({'clavicle.R': [('g', Z, -30)]})
    p = manos_a(c, p, r, {'R': ((-1.035, 1.095, 0.12), (-0.8, -0.2, 0.3), (0.10, 0.95, 0.10), (-0.55, 0.0, -0.8), PUNO), 'L': ((-0.560, 0.200, 0.160), (0.9, -0.1, -0.5), (0.25, -0.9, 0.35), (0.9, 0.2, 0.3), (24, 30, 16))})
    return p, r


def p_coupe(c):
    p, r = cuelga(c, (-0.270, 0.600, 0.18), -6, 30, 5.0, 0, (-42, -8, -7))
    p = manos_a(c, p, r, {'L': ((-0.020, 0.075, 0.115), (0.9, 0.1, 0.4), (-0.30, -0.75, 0.55), (0.3, 0.65, 0.7), (26, 30, 16)), 'R': ((-0.500, 0.075, 0.115), (-0.9, 0.1, 0.4), (0.30, -0.75, 0.55), (-0.3, 0.65, 0.7), (26, 30, 16))})
    return p, r


def p_leroux(c):
    p, r = cuelga(c, (0.265, 0.800, -0.02), -8, 0, 1.0, 2, (-4, -16, -4))
    p.update({'clavicle.R': [('g', Z, -12)]})
    p = manos_a(c, p, r, {'R': ((0.075, 0.885, 0.130), (-0.95, -0.35, 0.30), (0.95, 0.10, 0.20), (-0.05, 0.94, 0.30), (8, 10, 6)), 'L': ((0.500, 0.180, 0.180), (0.9, -0.1, -0.5), (-0.05, -0.95, 0.3), (0.9, 0.1, 0.4), (24, 30, 16))})
    return p, r


def p_vialatte(c):
    p, r = cuelga(c, (0.800, 0.755, 0.06), -34, 3, 1.5, 4, (-7, 10, 8))
    p = manos_a(c, p, r, {'R': ((0.665, 0.330, 0.270), (-0.6, -0.8, 0.2), (0.80, 0.42, 0.10), (-0.45, 0.25, 0.86), (38, 44, 26)), 'L': ((0.800, 0.405, 0.300), (0.75, -0.65, 0.3), (-0.72, 0.60, 0.20), (0.42, 0.20, 0.88), (30, 34, 20))})
    return p, r


PEN = 0.42                                                                  # la ladera de la tormenta
SITIO = dict(delante=(0.42, 1.95), detras=(-0.10, 0.0))


CUELLO = {}                                                                 # cuánto levanta cada uno la cabeza en cada escena


def anda(c, x0, z0, paso, giro):
    """un paso cuesta arriba, con el viento en contra. paso: 1 = pie izquierdo delante"""
    A, B = ('L', 'R') if paso > 0 else ('R', 'L')
    sg = {'L': 1, 'R': -1}
    su = lambda x, z: np.array((x, PEN * z, z))
    ca = su(x0 + 0.03, z0 + 0.14) + (0, 1.37, 0.33)
    p, r = cuelga(c, ca, giro, 21, 6.0, -5, (-8, 0, -4))
    if CUELLO:
        p, _ = cuelga(c, ca, giro, 21, 6.0, -5, CUELLO[c.nombre])          # la ropa ya está cosida: la cadera no se mueve
        c.posa(p, 1.0, r)
    p = piernas(c, p, r, {A: (su(x0 + .10 * sg[A], z0 + .34) + (0, .075, -.03), (.10 * sg[A], .5, 1)), B: (su(x0 + .11 * sg[B], z0 - .30) + (0, .115, -.02), (.05 * sg[B], .1, 1))})
    p[f'foot.{A}'], p[f'foot.{B}'] = [('a', (.05 * sg[A], .12, .99))], [('a', (.05 * sg[B], -.25, .95))]
    c.posa(p, 1.0, r)
    return p, r


def p_delante(c):
    x0, z0 = SITIO['delante']
    p, r = anda(c, x0, z0, 1, -8)
    h = c.punto('neck01')
    # un brazo delante de la cara; el otro, en el piolet
    p = manos_a(c, p, r, {'L': (h + (0.080, 0.050, 0.330), (0.95, -0.35, 0.1), (-0.92, 0.35, 0.1), (0.1, 0.4, 0.9), (22, 26, 14)), 'R': (h + (-0.300, -0.330, 0.330), (-0.9, -0.3, -0.4), (0.15, -0.25, 0.95), (-0.35, 0.9, 0.2), PUNO)})
    return p, r


def p_detras(c):
    x0, z0 = SITIO['detras']
    p, r = anda(c, x0, z0, -1, 6)
    h = c.punto('neck01')
    p = manos_a(c, p, r, {'R': (h + (-0.255, -0.360, 0.310), (-0.9, -0.3, -0.5), (0.15, -0.25, 0.95), (-0.35, 0.9, 0.2), PUNO), 'L': (h + (0.215, -0.420, 0.270), (0.9, -0.2, -0.5), (-0.55, 0.05, 0.8), (0.5, 0.8, 0.1), PUNO)})
    return p, r


def p_mulgrew(c):
    p, r = cuelga(c, (0.0, 0.725, 0.0), 176, 10, 6.5, -4, (24, 6, 9))
    p = piernas(c, p, r, {'L': ((-0.16, -0.10, -0.98), (-.1, 1, 0)), 'R': ((0.16, -0.12, -0.95), (.15, 1, 0))})
    p = manos_a(c, p, r, {'L': ((-0.290, 0.050, -0.330), (-0.9, 0.0, 0.5), (0.25, -0.45, -0.85), (-0.3, 0.8, -0.4), (18, 24, 14)), 'R': ((0.300, 0.030, -0.300), (0.9, 0.0, 0.5), (-0.10, -0.55, -0.8), (0.4, 0.8, -0.2), (18, 24, 14))})
    return p, r


def p_kitty(c):
    p, r = cuelga(c, (0.0, 0.720, 0.0), 68, -4, 0.0, 0, (-34, -6, 0))
    p.update({'clavicle.L': [('g', X, 26)], 'clavicle.R': [('g', X, 8)]})
    p = manos_a(c, p, r, {'L': ((0.175, 1.120, -0.050), (0.5, 0.1, -0.9), (0.14, 0.97, 0.10), (-0.75, 0.10, -0.6), PUNO), 'R': ((0.290, 0.640, 0.250), (-0.2, -0.85, 0.7), (0.35, 0.92, 0.0), (-0.85, 0.15, 0.5), (34, 40, 22))})
    p = piernas(c, p, r, {'L': ((0.20, -0.62, -0.10), (1, .3, -.2)), 'R': ((0.18, -0.42, 0.14), (1, .4, .4))})
    c.posa(p, 1.0, r)
    return p, r


POSES = dict(terray=p_terray, couzy=p_couzy, bouvier=p_bouvier, coupe=p_coupe, leroux=p_leroux, vialatte=p_vialatte, delante=p_delante, detras=p_detras, mulgrew=p_mulgrew, kitty=p_kitty)
QUE.update(POSES)
ESCENA = dict(
    dos=(('terray', 'couzy'), dict(ojo=(-0.10, 0.42, 3.4), mira=(0.0, 0.60, 0.0), foco=62)),
    cuatro=(('bouvier', 'coupe', 'leroux', 'vialatte'), dict(ojo=(0.0, 0.42, 4.2), mira=(0.0, 0.625, 0.0), foco=62)),
    tormenta=(('delante', 'detras'), dict(ojo=(-2.75, 0.95, -2.35), mira=(0.12, 1.37, 1.05), foco=40)),
    invierno=(('delante', 'detras'), dict(ojo=(0.80, 5.35, 7.9), mira=(0.36, 1.13, 0.72), foco=62)),
    mulgrew=(('mulgrew',), dict(ojo=(0.45, 1.25, 3.0), mira=(-0.10, 0.52, -0.2), foco=44)),
    kitty=(('kitty',), dict(ojo=(0.25, 0.42, 3.0), mira=(0.10, 0.72, 0.0), foco=62)))


# ------------------------------------------------------------------ vestir
def malla_cabeza(c, az, el, holgura):
    """un trozo de cáscara alrededor de la cabeza, con las mismas direcciones que un casquete → puntos del mundo"""
    d = ojo_ref(c) - np.array((0.031, 0.8115, 0.120))
    ce = np.array((0, 0.832, 0.045)) + (0, d[1], d[2])
    P = c.V[np.unique([i for f in c.G['body'] for i in f])]
    P = P[(P[:, 1] > 0.72 + d[1]) & ((P[:, 1] > 0.85 + d[1]) | (np.abs(P[:, 0]) < 0.08))]
    D = P - ce
    L = np.linalg.norm(D, axis=1)
    dn = D / L[:, None]
    u = np.stack([np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)], -1).reshape(-1, 3)
    w = np.exp((u @ dn.T - 1) * 300)
    r = (w * L).sum(1) / w.sum(1) + np.broadcast_to(holgura, az.shape).ravel()
    return (ce + u * r[:, None]) @ c.Rg['head'].T + c.Tg['head'] + c.raiz


def rejilla(n, m, cierra=False):
    return [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(n - 1) for j in range(m - (0 if cierra else 1))]


def ventisca(c, lente, montura):
    """gafas de ventisca de hoy: una sola lente curva, espuma y cinta"""
    t = np.linspace(0, 2 * np.pi, 73)
    borde = lambda k: (0.80 * k * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .55, -0.115 + k * (0.235 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .62) - 0.075 * k * np.exp(-(np.cos(t) / .20) ** 2) * (np.sin(t) < 0) * -1)
    an = []
    for k, h in ((1.04, .004), (1.04, .024), (0.97, .030), (0.90, .029)):
        a, e = borde(k)
        an.append(malla_cabeza(c, a, e, h))
    n = len(t)
    V = np.concatenate(an)
    K.pon(nueva('montura', bl(V), rejilla(4, n)), K.material('montura', montura, 0.45, brillo=0.4, relieve=((200, .0006),)), 4, 1)
    V = []
    for k in np.linspace(0.93, 0.02, 12):
        a, e = borde(k)
        V.append(malla_cabeza(c, a, e - .115 * 0, .0275 + .004 * (1 - k)))
    K.pon(nueva('lente', bl(np.concatenate(V)), rejilla(12, n)), K.material('lente', lente, 0.06, brillo=1.0, metal=.55), 4)
    a = np.linspace(.78, 2 * np.pi - .78, 50)
    q = np.concatenate([malla_cabeza(c, a, np.full(50, -.115 + d), .030) for d in (-.10, .10)])
    o = nueva('cinta', bl(q), [[i, i + 1, 51 + i, 50 + i] for i in range(49)])
    o.modifiers.new('g', 'SOLIDIFY').thickness = 0.002
    K.pon(o, K.material('cinta', montura, 0.8), 4)


def braga(c, m, arriba=-0.30, idx=2):
    """la braga de cuello subida hasta la nariz"""
    a, e = np.meshgrid(np.linspace(-np.pi, np.pi, 73)[:-1], np.linspace(-1.15, arriba, 22))
    e = e + 0.10 * np.exp(-(a / .30) ** 2) * (np.linspace(0, 1, 22)[:, None] ** 2)
    h = 0.010 + 0.0025 * np.sin(e * 34 + 1.5 * np.sin(3 * a)) + .004 * np.exp(-((e - arriba) / .06) ** 2)
    o = nueva('braga', bl(malla_cabeza(c, a, e, h)), rejilla(22, 72, True))
    o.modifiers.new('g', 'SOLIDIFY').thickness = 0.003
    return K.pon(o, m, idx, 1)


def casco(c, color, idx=2):
    m = K.material('casco', color, 0.32, brillo=0.55, relieve=((40, 0.0012), (600, .0002)), tinte=.10)
    casquete(c, m, idx, baja=0.10, frente=0.30, holgura=0.024, nuca=0.22, grueso=0.004,
             bulto=lambda az, el: 0.006 * np.clip(np.cos(3 * az), 0, 1) ** 6 * (el > .45) + .010 * np.exp(-((el - 1.2) / .5) ** 2) + .005 * (el < .30 * max(0, np.cos(az)) ** 1.1 + .10 - .22 * max(0, -np.cos(az)) + .09))


def prenda(ta, cual, color, clase, idx, quita=None, nieve_=0.0):
    """algodon: blusón gastado · pluma: tabiques · nailon: chaqueta de los noventa"""
    P, F, R = lee_tela(ta % cual)
    if clase == 'pluma':
        P = acolcha(0, P, F, R, None)
    if quita is not None:
        q = quita(R)
        F = [f for f in F if not any(q[i] for i in f)]
    m_ = np.abs(R[:, 0]) > np.quantile(np.abs(R[:, 0]), .995) - (.052 if 'couzy' in ta else .022)               # el puño de la manga queda dentro del guante
    F = [f for f in F if not any(m_[i] for i in f)] if cual == 'anorak' else F
    P = alisa_borde(P, F)
    co = np.tile(np.array(color, float), (len(P), 1))
    br = np.abs(R[:, 0]) > .19
    if clase == 'pluma':
        yy = np.where(br, np.abs(R[:, 0]), R[:, 1]) / 0.062
        co = co * (0.42 + 0.58 * ss(0.0, 0.42, np.abs(np.sin(np.pi * yy))))[:, None]
    elif clase == 'nailon':                                                  # el canesú, de otro color
        y0 = .47 - .10 * np.abs(R[:, 0]) / .2
        t = ss(-.004, .004, R[:, 1] - y0) * (cual == 'anorak') * (~br | (np.abs(R[:, 0]) < .30))
        co = co + (np.array((.42, .075, .16)) - co) * t[:, None]
        co = co * (1 - .5 * np.exp(-((R[:, 1] - y0) / .004) ** 2) * (cual == 'anorak') * ~br)[:, None]
    elif cual == 'anorak':
        co = co * (1 + 0.22 * ss(0.45, 0.60, R[:, 1]) - 0.20 * np.exp(-((np.abs(R[:, 0]) - 0.36) / 0.07) ** 2))[:, None]
    else:
        co = co * (1 - .18 * np.exp(-((R[:, 1] + .30) / .10) ** 2))[:, None]
    if nieve_:                                                               # la nieve que el viento pega por un lado
        N = normales(P, F)
        r = np.random.default_rng(4)
        G = r.normal(size=(8, 3)) * 60
        f = np.sin(P @ G.T + r.random(8) * 6).sum(1) / 3
        t = ss(.35, .95, (N @ np.array((.80, .45, .30))) + .30 * f) * nieve_
        co = co + (np.array((.78, .82, .90)) - co) * np.clip(t, 0, 1)[:, None]
    o = nueva(cual, bl(P), F)
    K.colorea(o, np.clip(co, 0, 1))
    o.modifiers.new('g', 'SOLIDIFY').thickness = 0.003
    rug, br_, re = dict(algodon=(.82, .15, ((800, .0003), (38, .0030))), pluma=(.50, .35, ((800, .0003), (38, .0016))), nailon=(.55, .32, ((900, .0002), (45, .0022))))[clase]
    return K.pon(o, K.material(cual, color, rug, atributo='tono', brillo=br_, relieve=re, tinte=.10), idx, 1)


def apoya(o, sobre, centro, aire=.006, hondo=.016):
    """la bufanda descansa encima de la capucha: donde casi se tocan, sale; donde va por debajo de verdad, se queda"""
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = sobre.evaluated_get(dg)
    b = bmesh.new()
    b.from_mesh(ev.to_mesh())
    b.transform(sobre.matrix_world)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    T = BVHTree.FromBMesh(b)
    me = o.data
    V = np.empty(3 * len(me.vertices), np.float32)
    me.vertices.foreach_get('co', V)
    V = V.reshape(-1, 3)
    ce = bl(np.asarray(centro)[None])[0]
    D = np.zeros(len(V))
    for i, v in enumerate(V):
        p, n, _, d = T.find_nearest(Vector(v))
        if p is None:
            continue
        x = d if (Vector(v) - p).dot(n) >= 0 else -d
        if -hondo < x < aire:
            D[i] = aire - x
    # el empujón, suave: se reparte entre vecinos para que la tela no haga escalones
    n = 26
    for k in range(0, len(V), 90 * n):
        q = D[k:k + 90 * n].reshape(90, n)
        for _ in range(3):
            q = np.maximum(q, .25 * (np.roll(q, 1, 0) + np.roll(q, -1, 0) + np.roll(q, 1, 1) + np.roll(q, -1, 1)))
        D[k:k + 90 * n] = q.ravel()
    u = V - ce
    u[:, 2] = np.maximum(u[:, 2], 0) + .02                                          # hacia fuera y un poco hacia arriba
    V += (u / np.linalg.norm(u, axis=1)[:, None] * D[:, None]).astype(np.float32)
    me.vertices.foreach_set('co', V.ravel())
    me.update()
    b.free()
    print('bufanda apoyada:', int((D > .0005).sum()), 'puntos, hasta', round(float(D.max()) * 1000, 1), 'mm')


def cinta(c, sobre, y=.004, alto=.017):
    """la goma de las gafas, ceñida por fuera de la capucha: de espaldas, es lo que dice que ahí hay una cabeza"""
    import bmesh
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    b = bmesh.new()
    b.from_mesh(sobre.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh())
    b.transform(sobre.matrix_world)
    T = BVHTree.FromBMesh(b)
    az = np.linspace(0, 2 * np.pi, 97)[:-1]
    filas = []
    for dy, sa in ((-alto, .001), (-alto * .8, .0055), (alto * .8, .0055), (alto, .001)):
        r = []
        for a in az:
            d = np.array((np.sin(a), 0, np.cos(a)))
            ce = np.array((0, y + dy + .020 * (1 - np.cos(a)) * .5, -.075))
            p0, p1 = en_cabeza(c, ce + d * .30), en_cabeza(c, ce)
            u = (p1 - p0) / np.linalg.norm(p1 - p0)
            h = T.ray_cast(bl(p0), bl(u), .30)
            q = np.array(p1 - u * .10 if h[0] is None else p0 + u * h[3])
            r.append(q - u * sa)
        filas.append(np.array(r))
    b.free()
    V = np.vstack(filas)
    n = len(az)
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(3) for j in range(n)]
    return K.pon(nueva('cinta', bl(V), F), K.material('goma', (.035, .030, .028), .7, brillo=.3, relieve=((900, .0004),)), 4, 1)


def viste_e(c, q, mira=None, baja=0.0, clase='algodon', cabeza='gorro', gaf=None, escarcha=0.0, cara_=True, cuello_=True, bolsillo=True, botas=True, bulto=True, nieve_=0.0, guante_=None, capucha_=None, color=None, pant=None, tiro=.105):
    s = QUIEN[q]
    ta = f'../../cache/exp_{q}_%s.npz'
    col = color or s['anorak']
    malla = rostro(c, q, mira, baja, escarcha) if cara_ else None
    if cabeza in ('gorro', 'capucha', 'casco') and not (cabeza == 'casco' and clase == 'nailon'):
        if cabeza != 'casco':
            gorro3(c, q, s['gorro'])
    if cabeza == 'capucha':
        ca = K.material('capucha', capucha_ or col, 0.7, brillo=0.2, relieve=((700, 0.0005), (45, 0.0045)), tinte=0.14)
        cq = casquete(c, ca, 2, baja=-1.05, frente=1.42, holgura=0.030, pliegue=0.0060, seed=5, sub=1, bulto=lambda az, el: 0.020 * np.exp(-((el - 0.1) / 0.6) ** 2) * max(0, -np.cos(az)) + .006 * np.exp(-((el - (-1.05 + 1.42 * max(0, np.cos(az)) ** 1.1)) / .07) ** 2))
        if capucha_:
            cinta(c, cq)
    if gaf is not None:
        gafas(c, gaf)
    if s.get('bufanda') is not None and cuello_:
        o = K.bufanda(c, seed=len(q))
        o.data.materials.clear()
        o.data.materials.append(K.material('bufanda', s['bufanda'], 0.95, brillo=0.08, relieve=((420, 0.0018), (70, 0.003)), tinte=0.2, pelusa=0.5))
    prenda(ta, 'anorak', col, clase, 2, nieve_=nieve_)
    if os.path.exists(ta % 'pantalon'):
        prenda(ta, 'pantalon', pant or s['pantalon'], 'pluma' if clase == 'pluma' else 'algodon', 3, quita=lambda R: R[:, 1] > tiro, nieve_=nieve_)
    if clase != 'nailon':
        cu = cuello(c, ta % 'anorak', K.material('cuello', col, .82 if clase == 'algodon' else .55, brillo=.15, relieve=((800, .0003), (30, .0012)), tinte=.13), ((-0.10, -.012, 0.019),) if clase == 'algodon' and s.get('bufanda') is not None and cuello_ else ((0.02, 0.004, 0.022), (0.12, 0.004, 0.026)))
        if s.get('bufanda') is not None and cuello_:
            apoya(o, cu, .5 * (c.punto('neck01') + c.punto('neck03')))
            if clase == 'algodon':                                                     # debajo, el jersey: tapa el hueco entre la capucha y el cuello
                cuello(c, ta % 'anorak', K.material('jersey', tuple(.42 * x for x in s['bufanda']), .95, brillo=.05, relieve=((300, .0018),), tinte=.2), ((.16, -.022, .034), (.40, -.016, .036), (.62, -.008, .034)))
    if clase == 'algodon' and bolsillo:
        os_ = K.material('tapeta', tuple(0.80 * x for x in col), 0.82, brillo=0.15, relieve=((700, 0.0004), (55, 0.0030)), tinte=0.13)
        for (x0, x1, y0, y1), g in (((-0.105, 0.105, 0.300, 0.430), 0.0070), ((-0.110, 0.110, 0.392, 0.436), 0.0115), ((-0.020, 0.020, 0.445, 0.62), 0.0075)):
            b = viste(ta % 'anorak', os_, 2, g, 1, lambda R: ~((R[:, 0] > x0) & (R[:, 0] < x1) & (R[:, 1] > y0) & (R[:, 1] < y1) & (R[:, 2] > 0)))
            b.modifiers['g'].offset = 1.0
    if botas:
        K.bota(c, 'L'), K.bota(c, 'R')
    for l in 'LR':
        guante_puesto(c, l, guante_ or s['guante'])
    if bulto:
        mochila(c, ta % 'anorak')
    return malla


CANAMO = lambda: K.material('canamo', (0.46, 0.36, 0.22), 0.85, brillo=0.15, relieve=((900, 0.0006),), tinte=0.25)


def lazo(q, m, vueltas=2, y=.216):
    """la cuerda atada a la cintura → puntos del lazo"""
    P, F, R = lee_tela(f'../../cache/exp_{q}_anorak.npz')
    b = np.flatnonzero((np.abs(R[:, 1] - y) < 0.012) & (np.abs(R[:, 0]) < 0.22))
    ce = P[b].mean(0)
    an = np.arctan2(R[b, 0], R[b, 2] - R[b, 2].mean())
    t = np.linspace(-np.pi, np.pi, 41)
    for k in range(vueltas):
        L = np.array([np.average(P[b], 0, np.exp(-(np.angle(np.exp(1j * (an - x))) / 0.10) ** 2) + 1e-9) for x in t])
        L = L + (L - ce) / np.linalg.norm(L - ce, axis=1, keepdims=True) * 0.012 + (0, 0.010 * (k - .5), 0)
        cuerda(np.vstack([L[:-1], L[:1]]), m)
    return L


def comba(a, b, h, sale=(0, 0, 0), n=9):
    t = np.linspace(0, 1, n)[:, None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t + np.c_[0 * t, -4 * h * t * (1 - t), 0 * t] + 4 * t * (1 - t) * np.asarray(sale, float)


def cielo_(color, fuerza):
    bg = bpy.context.scene.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (*color, 1), fuerza


# ------------------------------------------------------------------ las escenas
def m_dos():
    cielo_((0.17, 0.29, 0.72), .34)
    T, C = (figura(q)[0] for q in ('terray', 'couzy'))
    viste_e(T, 'terray', en_cabeza(C, (0, 0, .05)), gaf=1.0)
    viste_e(C, 'couzy', None, -.16, gaf=1.0, bulto=False)
    m = CANAMO()
    a, b = lazo('terray', m), lazo('couzy', m)
    cuerda(comba(a[20], b[20], .10, (0, 0, .10)), m)
    K.piolet((0.330, -0.262, 0.395), (-0.02, 1, -0.03), (-.6, 0, .8))
    K.piolet((0.115, -0.780, 0.330), (-0.10, 1, 0.0), (.9, 0, .3))
    cresta = lambda x: -0.06 + .16 * ss(.10, .40, x) - 1.6 * np.clip(.16 - x, 0, 9) ** 1.0 * ss(.30, -.10, x)
    K.nieve(0.0, [(.42, .28, .09, .16, 0, .05)], [], (), x=(-1.6, 2.4), z=(-1.6, 1.8), paso=.011, forma=lambda X, Z: cresta(X) - .75 * np.clip(np.abs(Z - .02) - .22, 0, 9), rug=1.0)
    sol((-0.62, -0.36, -0.70), 3.7, (1.0, 0.78, 0.52), 0.8)
    area((-0.3, -1.0, 1.9), (0, 0.5, 0), 2.2, 16.0, (1.0, 0.88, 0.78))
    area((-1.9, 1.3, -0.9), (-0.2, 0.6, 0), 0.8, 22.0, (0.50, 0.66, 1.0))
    return dict(T=T.punto('head') + (0, .05, 0), C=C.punto('head') + (0, .05, 0), M=AGARRE)


def m_cuatro():
    cielo_((0.17, 0.29, 0.72), .36)
    cs = {q: figura(q)[0] for q in ESCENA['cuatro'][0]}
    viste_e(cs['bouvier'], 'bouvier', None, 0.0, gaf=1.0, tiro=-.03, botas=False, bulto=False)
    viste_e(cs['coupe'], 'coupe', None, 0.0, tiro=-.03, botas=False, bulto=False)
    viste_e(cs['leroux'], 'leroux', None, 0.02, tiro=-.03, botas=False, gaf=None)
    v = cs['vialatte']
    viste_e(v, 'vialatte', None, 0.05, tiro=-.03, botas=False, bulto=False)
    m = CANAMO()
    la = {q: lazo(q, m) for q in cs}
    for x, y, h_ in (('bouvier', 'coupe', .06), ('coupe', 'leroux', .07), ('leroux', 'vialatte', .06)):
        cuerda(comba(la[x][20], la[y][20], h_, (0, 0, .12)), m)
    b = cs['bouvier']
    g = b.punto('finger3-2.R') * .5 + b.punto('finger3-1.R') * .5
    ax = np.array((.42, .90, .10)) / np.linalg.norm((.42, .90, .10))
    K.piolet(g - ax * .52 + (0, 0, .012), ax, (.9, -.42, 0))
    sol((0.50, -0.42, -0.76), 3.7, (1.0, 0.80, 0.56), 0.8)
    area((0.3, -0.9, 2.2), (0, 0.5, 0), 2.8, 24.0, (1.0, 0.88, 0.78))
    area((1.9, 1.3, -1.1), (0.2, 0.6, 0), 1.0, 26.0, (0.50, 0.66, 1.0))
    return {q[0].upper(): c.punto('head') + (0, .05, 0) for q, c in cs.items()}


def pisadas():
    m = []
    for q, (x0, z0) in SITIO.items():
        p = 1 if q == 'delante' else -1
        m += [(x0 + .10 * p, z0 + .34, .075, .15, 0, .10), (x0 - .11 * p, z0 - .30, .075, .15, 0, .10)]
    return m


def m_tormenta():
    cielo_((.30, .36, .50), .62)
    CUELLO.update(delante=(-40, -14, 4), detras=(-46, -20, 6))                              # de espaldas, la cabeza alta: cada uno busca al otro, y se ve que la tienen
    for q in ('detras', 'delante'):
        c, p, r = figura(q)
        viste_e(c, q, cara_=False, cabeza='capucha', bolsillo=False, nieve_=.55, tiro=-.02, capucha_=dict(detras=(.40, .115, .035), delante=(.42, .27, .07))[q])
        if q == 'delante':
            for l, d in (('R', -1),):
                h = .5 * (c.punto(f'finger3-1.{l}') + c.punto(f'finger3-3.{l}'))
                K.piolet(h - np.array((.06, .96, -.10)) * .80, (.06, .96, -.10), (0, .1, 1))
        else:
            for l in 'R':
                h = .5 * (c.punto(f'finger3-1.{l}') + c.punto(f'finger3-3.{l}'))
                K.piolet(h - np.array((.04, .96, -.08)) * .78, (.04, .96, -.08), (0, .1, 1))
    m = CANAMO()
    a, b = lazo('detras', m), lazo('delante', m)
    cuerda(comba(a[20], b[0], .22, (.18, 0, 0), 13), m)
    cuerda(comba(a[0], a[0] + (-.35, -PEN * 3.0 - .3, -3.4), .25, (.3, 0, 0), 13), m)
    K.nieve(-PEN, pisadas(), [], (), x=(-3.4, 4.6), z=(-3.0, 6.5), paso=.016, seed=54, rug=1.25)
    sol((-0.75, -0.55, 0.05), 1.1, (.86, .90, 1.0), 14)
    area((3.5, 3.0, 2.5), (0, 1, 1), 3.0, 120.0, (.70, .80, 1.0))
    return {}


def piolet_hoy(pie, eje, frente):
    e = np.asarray(eje, float) / np.linalg.norm(eje)
    f = np.asarray(frente, float) - e * (np.asarray(frente, float) @ e)
    f /= np.linalg.norm(f)
    s_ = np.linspace(0, 1, 16)[:, None]
    K.pon(nueva('mango', *(lambda t: (bl(t[0]), t[1]))(K.tubo(np.asarray(pie) + e * .74 * s_, np.full(16, .0125), 12))), K.material('aluminio', (.10, .10, .11), .4, brillo=.5, relieve=((200, .001),)), 5)
    top = np.asarray(pie) + e * .75
    t = np.linspace(0, 1, 14)[:, None]
    par = [K.tubo(top + f * .17 * t - e * .055 * t ** 2, np.linspace(.0095, .002, 14), 8), K.tubo(top - f * .10 * t - e * .010 * t, np.linspace(.0095, .012, 14), 8), K.tubo([top - e * .05, top + e * .012], [.016, .013], 10)]
    V, F = K.une(par)
    K.pon(nueva('cruz', bl(V), F), K.material('acero', (.42, .43, .45), .3, metal=.9, relieve=((120, .0008),)), 5)


def botas_hoy(color):
    """las botas de expedición de ahora: cubrebotas de tela, no cuero"""
    for o in bpy.data.objects:
        if o.name.startswith('bota') and 'hoy' not in o.name:
            o.name = 'hoy_' + o.name
            o.data.materials.clear()
            o.data.materials.append(K.material('cubrebota', color, .6, brillo=.3, relieve=((500, .0006), (50, .004)), tinte=.15))


def m_invierno():
    cielo_((.16, .26, .60), .40)
    CUELLO.update(delante=(-66, -6, 4), detras=(-58, -6, 6))
    pos = dict(delante=np.zeros(3), detras=np.array((.78, -PEN * 1.45 + .05, -1.30)))
    col = dict(delante=((.55, .20, .030), (.050, .055, .07), (.10, .05, .02), (.04, .04, .045)), detras=((.045, .13, .27), (.045, .05, .065), (.09, .02, .025), (.35, .33, .30)))
    lz = []
    for q in ('detras', 'delante'):
        antes = set(bpy.data.objects)
        c, p, r = figura(q)
        a, pa, le, mo = col[q]
        viste_e(c, q, clase='pluma', cabeza='capucha', cuello_=False, bolsillo=False, nieve_=.12, tiro=-.02, escarcha=.8, color=a, pant=pa, guante_=(.05, .05, .055), bulto=False)
        braga(c, K.material('braga', (.06, .065, .085) if q == 'delante' else (.13, .14, .17), .92, brillo=.1, relieve=((420, .0014), (80, .003)), tinte=.2, pelusa=.3))
        ventisca(c, le, mo)
        h = .5 * (c.punto('finger3-1.R') + c.punto('finger3-3.R'))
        piolet_hoy(h - np.array((.05, .96, -.10)) * .66, (.05, .96, -.10), (0, .1, 1))
        botas_hoy(mo if q == 'delante' else (.09, .10, .13))
        m = K.material('cuerda9', (.40, .42, .10) if q == 'delante' else (.40, .42, .10), .7, brillo=.2, relieve=((900, .0005),), tinte=.3)
        ar = K.material('arnes', (.045, .045, .055), .7, relieve=((300, .001),))
        for y in (.205, .216, .227):
            L = lazo(q, ar, 1, y)
        lz.append(L + pos[q])
        d = mathutils_v(pos[q])
        for o in set(bpy.data.objects) - antes:
            if o.parent is None:
                o.location = o.location + d
    cuerda(comba(lz[0][20], lz[1][0], .20, (-.30, 0, .1), 13), m, .0046)
    mk = pisadas()
    mk = [(x + (pos['detras'][0] if i > 1 else 0), z + (pos['detras'][2] if i > 1 else 0), *k) for i, (x, z, *k) in enumerate(mk)]
    K.nieve(-PEN, mk, [], (), x=(-3.4, 3.4), z=(-7.5, 4.0), paso=.016, seed=9, rug=1.2)
    sol((0.80, -0.40, -0.28), 3.0, (1.0, .80, .60), .8)
    area((-2.5, 2.5, 4.5), (0, 1.2, 1), 2.6, 60.0, (.55, .70, 1.0))
    return {}


def mathutils_v(d):
    import mathutils
    return mathutils.Vector(bl(np.asarray(d, float)))


def m_mulgrew():
    cielo_((.10, .16, .40), .34)
    c, p, r = figura('mulgrew')
    viste_e(c, 'mulgrew', cara_=False, bolsillo=False, bulto=False, botas=True, nieve_=.0, tiro=.0)
    m = CANAMO()
    L = lazo('mulgrew', m)
    cuerda(comba(L[2], L[2] + (.95, -.32, .75), .10, (.05, 0, .1), 11), m)
    K.nieve(.10, [], [([(-.14, .20), (-.15, -.9)], .13, .07), ([(.15, .20), (.16, -.9)], .13, .07)], [(0, .42, .42, .16)], x=(-2.6, 2.6), z=(-1.7, 2.6), paso=.012, seed=61, forma=lambda X, Z: -.02 - 1.5 * np.clip(-1.05 - Z + .12 * np.sin(3 * X), 0, 9) - .22 * np.clip(-X - .9, 0, 9))
    K.piolet((.52, -.62, .28), (.30, .95, .10), (.6, 0, .8))
    sol((-0.62, -0.30, 0.62), 1.6, (1.0, .56, .36), 1.5)                       # el último sol, de lado
    area((-1.5, 2.2, 2.6), (0, .4, 0), 2.0, 34.0, (.42, .56, 1.0))
    return {}


def m_kitty():
    cielo_((.20, .34, .80), .40)
    c, p, r = figura('kitty')
    ma = viste_e(c, 'kitty', None, -.10, clase='nailon', cabeza='casco', cuello_=True, bolsillo=False, bulto=False, botas=False)
    melena(c, ma, ['../../cache/exp_kitty_anorak.npz'], (.26, .15, .070), largo=.24, n=13000, rizo=.10, viento=(-.55, .10, .05), vol=.012, m=22, sin_flequillo=True)
    casco(c, QUIEN['kitty']['gorro'])
    h = .5 * (c.punto('finger3-1.L') + c.punto('finger3-3.L'))
    ax = np.array((.34, .93, -.05)) / np.linalg.norm((.34, .93, -.05))
    piolet_hoy(h - ax * .14, ax, (1, -.05, 0))
    roca_pilar()
    sol((-0.44, -0.50, -0.74), 4.0, (1.0, .84, .62), .6)
    area((-.4, -.8, 2.2), (0, .5, 0), 2.0, 14.0, (1.0, .86, .74))
    area((-1.9, .9, -.8), (0, .6, 0), 1.0, 26.0, (.48, .64, 1.0))
    return dict(K=c.punto('head') + (.03, .05, 0))


def roca_pilar():
    """el granito al que se agarra: bloques, fisuras y una veta de hielo"""
    r = np.random.default_rng(90)
    y, z = np.meshgrid(np.linspace(-.9, 1.9, 420), np.linspace(-1.9, .16, 360), indexing='ij')
    x = .46 + .10 * y + .55 * np.clip(z + .10, 0, 1) ** 1.3
    for k, (f, a) in enumerate(((1.1, .16), (2.6, .09), (6, .035))):
        gy, gz = r.random((40, 40)).astype(np.float32), r.random((40, 40)).astype(np.float32)
        u = cv2.remap(gy, ((z + 2) * f * 1.7).astype(np.float32), ((y + 2) * f).astype(np.float32), cv2.INTER_NEAREST if k < 2 else cv2.INTER_CUBIC)
        x = x + a * (cv2.GaussianBlur(u, (0, 0), 1.6 if k < 2 else .1) - .5)
    P = np.stack([x, y, z], -1).reshape(-1, 3)
    K.pon(nueva('roca', bl(P), [f[::-1] for f in rejilla(420, 360)]), K.material('granito', (.20, .185, .19), .85, brillo=.2, relieve=((260, .004), (40, .02), (9, .05)), tinte=.35), 6)


def m_cascos():
    """1997: dos cascos en una repisa de la cara oeste. Sin nadie."""
    cielo_((.12, .18, .42), .34)
    def uno(ce, R, color, seed):
        n, k = 96, 30
        a, e = np.meshgrid(np.arange(n) / n * 2 * np.pi, np.linspace(0.0, np.pi / 2, k))
        f = 1 + .035 * np.clip(np.cos(3 * a), 0, 1) ** 8 * ss(.35, .7, e) - .02 * np.exp(-((np.abs(np.sin(a)) - .75) / .06) ** 2) * ss(.3, .5, e) * ss(1.2, 1.0, e)
        b0 = .018 * np.cos(2 * a) * ss(.35, 0, e)
        P = np.stack([.112 * np.cos(e) ** .8 * np.sin(a) * f, .150 * np.sin(e) ** .92 * f + b0, .142 * np.cos(e) ** .8 * np.cos(a) * f], -1)
        bo = P[0] * (1.05, 1, 1.05) + (0, -.004, 0)
        P = np.concatenate([bo[None], P]).reshape(-1, 3) @ R.T + ce
        o = nueva('casco', bl(P), rejilla(k + 1, n, True))
        o.modifiers.new('g', 'SOLIDIFY').thickness = .005
        K.pon(o, K.material(f'casco{seed}', color, .38, brillo=.5, relieve=((60, .0010), (300, .0005)), tinte=.22), 2, 1)
        cinta = K.material(f'cinta{seed}', (.06, .055, .06), .8, relieve=((300, .001),))
        r = np.random.default_rng(seed)
        for s in (-1, 1):
            q = np.array([(.104 * s, .02, .02), (.112 * s, -.03, .05), (.085 * s, -.052 - .01 * r.random(), .10), (.02 * s, -.060, .125 + .03 * r.random())]) @ R.T + ce
            K.pon(nueva('cinta', *(lambda t: (bl(t[0]), t[1]))(K.tubo(suaviza(q, 10), .005, 8))), cinta, 5)
    uno(np.array((-.115, .062, .02)), rot((0, 1, 0), 28) @ rot((1, 0, 0), 6), (.50, .085, .050), 1)
    uno(np.array((.150, .070, -.06)), rot((0, 1, 0), -24) @ rot((0, 0, 1), -12) @ rot((1, 0, 0), -5), (.66, .62, .52), 2)
    m = K.material('cuerda97', (.13, .20, .40), .7, brillo=.2, relieve=((900, .0006),), tinte=.3)
    t = np.linspace(0, 1, 60)
    r = np.random.default_rng(3)
    for k in range(4):
        a = t * 2 * np.pi + k
        q = np.c_[.02 + (.17 + .012 * k) * np.cos(a), .012 + .010 * k + .004 * np.sin(5 * a + k), .16 + (.060 + .008 * k) * np.sin(a)]
        cuerda(np.vstack([q, q[:1]])[::3], m, .0050)
    cuerda(np.array([(.19, .02, .18), (.27, .015, .20), (.36, .0, .24), (.42, -.10, .30), (.43, -.30, .33), (.42, -.6, .34)]), m, .0050)
    K.nieve(0.0, [], [], [(-.115, .02, .20, .03), (.15, -.06, .20, .03)], x=(-1.1, 1.1), z=(-.75, .50), paso=.005, seed=97, forma=lambda X, Z: -.9 * np.clip(Z - .27 - .05 * np.sin(5 * X), 0, 9) ** .8 + .30 * np.clip(-Z - .30, 0, 9), rug=.32)
    sol((0.66, -0.28, -0.42), 3.6, (1.0, .60, .44), 1.2)
    area((-1.2, 1.2, 1.4), (0, 0, 0), 1.0, 7.0, (.45, .60, 1.0))
    return {}


def m_tres():
    cielo_((0.17, 0.29, 0.72), .34)
    cs = {q: figura(q)[0] for q in ('franco', 'gyalzen', 'magnone')}
    viste_3(cs['gyalzen'], 'gyalzen', None, 0.02, gaf=1.0)
    viste_3(cs['franco'], 'franco', en_cabeza(cs['gyalzen'], (0, 0, .05)), 0)
    viste_3(cs['magnone'], 'magnone', None, 0.10, gaf=1.0)
    encordados(cs)
    sol((-0.40, -0.41, -0.82), 3.7, (1.0, 0.76, 0.48), 0.8)
    area((-0.5, -0.9, 1.6), (0, 0.5, 0), 2.2, 15.0, (1.0, 0.88, 0.78))
    area((-1.9, 1.1, -0.9), (-0.2, 0.6, 0), 0.8, 20.0, (0.50, 0.66, 1.0))
    return {q[0].upper(): c.punto('head') + (0, .05, 0) for q, c in cs.items()}


ESCENA['tres'] = (('franco', 'gyalzen', 'magnone'), CAM)
ESCENA['cascos'] = ((), dict(ojo=(-0.10, 0.52, 1.75), mira=(0.02, 0.30, 0.02), foco=27))
MONTA = dict(tres=m_tres, dos=m_dos, cuatro=m_cuatro, tormenta=m_tormenta, invierno=m_invierno, mulgrew=m_mulgrew, kitty=m_kitty, cascos=m_cascos)


def monta_e(esc, ruta, W, H, muestras, vista=None):
    vacia()
    pts = MONTA[esc]() or {}
    cam = dict(ESCENA[esc][1])
    if vista in OTRA:
        cam = OTRA[vista]
    elif vista:                                                              # un primer plano para comprobar
        h, o = pts[vista], np.array(cam['ojo'], float)
        cam = dict(ojo=h + (o - h) * .55, mira=h, foco=130)
    camara(**cam, W=W, H=H)
    if pts:                                                                  # dónde cae cada cara en la imagen, para encenderlas de una en una
        import json
        import mathutils
        from bpy_extras.object_utils import world_to_camera_view
        bpy.context.view_layer.update()
        sc = bpy.context.scene
        q = {k: world_to_camera_view(sc, sc.camera, mathutils.Vector(bl(np.asarray(v, float)))) for k, v in pts.items()}
        json.dump({k: (v.x, 1 - v.y, v.z) for k, v in q.items()}, open(ruta.replace('.exr', '.json'), 'w'))
    pases(ruta, muestras)


# los nueve, vistos desde otro sitio: tres rendijas altas
OTRA = dict(n2=dict(ojo=(-1.45, 0.62, 2.75), mira=(-.045, 0.640, 0.0), foco=72),
            n3=dict(ojo=(1.05, 0.38, 2.95), mira=(0.012, 0.690, 0.04), foco=86),
            n4=dict(ojo=(3.05, 1.02, 2.55), mira=(0.02, 0.77, 0.05), foco=74))


def cose_exp(q, cual):
    c, p, r = figura(q)
    if q in ('kitty',):
        HZ.CINTURA, HZ.HOLGURA, HZ.RECTO = 0.35, 0.95, 0.0
        HZ.TELAS.update(dobla=0.6, tenso=14)
        asentada(c, p, r, 'exp_' + q, cual, cuadros=26, sosten=0.12, encoge=0.03)
    else:
        HZ.CINTURA, HZ.HOLGURA, HZ.RECTO = (0.35 if q in ('delante', 'detras', 'mulgrew') else 0.80), 1.05, 1.0
        HZ.TELAS.update(dobla=0.10, tenso=13)
        asentada(c, p, r, 'exp_' + q, cual, cuadros=30, sosten=0.05, encoge=-0.05)


def pose(esc, sal):
    if esc == 'invierno':
        CUELLO.update(delante=(-66, -6, 4), detras=(-58, -6, 6))
    sc = vacia()
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.4, 0.45, 0.6, 1)
    sol((-0.4, -0.7, -0.5), 3.0, (1, .95, .9))
    for q in ESCENA[esc][0]:
        c, p, r = figura(q)
        for g, col in (('body', (.55, .5, .48)), ('helper-tights', QUIEN[q]['anorak'])):
            i, F = recorta(c.V, c.G[g], np.zeros(len(c.V), bool))
            K.pon(nueva(g + q, bl(c.piel(i) + (0.004 * normales(c.piel(i), F) if g != 'body' else 0)), F), K.material(g + q, col, 0.9), 1)
        print(q, *(f'{n} {c.punto(b).round(2)}' for n, b in (('cabeza', 'head'), ('hombro L', 'upperarm01.L'), ('R', 'upperarm01.R'), ('mano L', 'wrist.L'), ('R', 'wrist.R'), ('cadera', 'upperleg01.L'), ('rodilla L', 'lowerleg01.L'), ('R', 'lowerleg01.R'), ('pie L', 'foot.L'), ('R', 'foot.R'))))
    camara(**ESCENA[esc][1], W=960, H=540)
    HZ.pinta_en(sal, 12)


if __name__ == '__main__':
    if sys.argv[1] == 'pose':
        pose(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'cose':
        cose_exp(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'monta':
        monta_e(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), *sys.argv[7:8])
