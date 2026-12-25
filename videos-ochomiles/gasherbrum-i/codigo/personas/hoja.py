"""hoja.py — 1982, sobre una hoja en blanco: ella, de medio cuerpo. Él, que baja con esquís, está en saudan.py.

    python hoja.py todo hoja W H muestras
"""
import os

from figuras import *
from pelo import melena

QUIEN['mj'] = dict(
    corte='pluma', tabique=(.047, .0062), formas={**mb(caucasian_female_young=.72, caucasian_female_old=.28, universal_female_young_averagemuscle_averageweight=.75, universal_female_old_averagemuscle_averageweight=.25),
                           'head/head-oval': .55, 'head/head-fat-decr': .30, **lados('cheek/%s-cheek-bones-incr', .45), 'chin/chin-width-decr': .15, 'nose/nose-scale-vert-incr': .10, **lados('eyes/%s-eye-scale-incr', .45)},
    gesto=gesto(**par('MouthPullUp', .58, .08), **par('CheekUp', .40, .05), **par('LowerLidUp', .25), NasolabialDeepener=.35, UpperLipStretched=.12),
    piel=dict(foto='young_lightskinned_female_diffuse.png', tinte=(.86, .60, .47), sangre=.95, relieve=.0011), iris=(.055, .085, .075), edad=.42, cejas=(.045, .028, .018),
    anorak=(.010, .088, .098), pantalon=(.05, .055, .09), guante=(.20, .105, .045), gorro=(.60, .235, .040))
QUIEN['saudan'] = dict(
    corte='anorak', formas={**JOVEN, 'head/head-square': .3, 'head/head-fat-decr': .3}, gesto=gesto(**par('LowerLidUp', .5)), piel=dict(foto='young_lightskinned_male_diffuse.png', tinte=(.84, .60, .48), sangre=1.1, relieve=.0012),
    iris=(.05, .06, .07), edad=.6, vello=(.5, .006, CASTANO), anorak=(.60, .055, .035), pantalon=(.040, .050, .095), gorro=(.045, .055, .10), guante=(.05, .045, .045), bota=(.62, .56, .46), mochila=(.045, .05, .07))

OJO, MIRA, LEN = np.array((0, 1.50, 2.75)), np.array((0, 1.50, 0)), 66.0
CARA = (1520, 508)
F_ = LEN / 36 * 1920


def sitio(x, y, z=0.0):
    k = (OJO[2] - z) / F_
    return np.array(((x - 960) * k, OJO[1] - (y - 540) * k, z))


# ------------------------------------------------------------------ él: una bajada en curvas
def esquiador(fase, c=None):
    """fase: 0..1 una curva entera (derecha → izquierda → derecha). Devuelve postura y raíz en su propio suelo (y = 0, pendiente de cara)"""
    a = 2 * np.pi * fase
    g = 74 * np.sin(a)                                                               # hacia dónde apuntan los esquís: 0 = a nosotros
    ca_ = np.cos(a)                                                                  # ±1 en mitad de la curva
    gira = -np.sign(ca_) * np.abs(ca_) ** .8                                          # hacia qué lado se inclina
    enc = .74 + .085 * np.cos(2 * a) * -1                                              # se estira al cambiar de canto, se hunde en la curva
    b = np.radians(g)
    fr, ax = np.array((np.sin(b), 0, np.cos(b))), np.array((np.cos(b), 0, -np.sin(b)))
    inc = 21 * gira                                                                    # la cadera entra en la curva
    cad = np.array((np.sin(np.radians(inc)) * enc * .95, np.cos(np.radians(inc)) * enc, 0)) - .10 * fr
    pend = lambda q: np.array((q[0], -.42 * q[2], q[2]))                               # ladera que baja hacia nosotros
    pie = lambda l: (pend((.115 if l == 'L' else -.115) * ax + (.07 if (l == 'L') == (g < 0) else -.07) * fr), g, 0)
    tor = -.45 * g                                                                    # el tronco sigue mirando ladera abajo
    ta, tf = rot(Y, tor) @ ax, rot(Y, tor) @ fr
    planta_ = max(0, np.cos(a - .5)) ** 6, max(0, -np.cos(a - .5)) ** 6                   # cuándo clava cada bastón
    ma = {}
    for l, sg, k in (('L', 1, planta_[1]), ('R', -1, planta_[0])):
        ma[l] = cad + sg * ta * (.40 - .05 * k) + tf * (.34 + .16 * k) + np.array((0, .16 + .06 * k, 0))
    p, r = plantado(c, cad, g, 30, -inc * .35, 2.2, tor, (-22, -.20 * g, 0), {l: pie(l) for l in 'LR'}, {l: fr * 1.0 + (0, .35, 0) + (.10 if l == 'L' else -.10) * ax for l in 'LR'}, ma,
                    {'L': ta * .9 - tf * .5 + (0, -.2, 0), 'R': -ta * .9 - tf * .5 + (0, -.2, 0)}, {l: (tf * .8 + (0, -.3, 0) - (.3 if l == 'L' else -.3) * ta, (1 if l == 'L' else -1) * ta * .9 + (0, .4, 0)) for l in 'LR'}, {l: ((66, 74, 40), (0, 2, 0, -2, -4), (24, 30, 20)) for l in 'LR'})
    return p, r, dict(g=g, fr=fr, ax=ax, inc=inc, pend=pend, pie=pie, tf=tf, ta=ta, planta=planta_)


def posa(c, q):
    if q == 'saudan':
        p, r, _ = esquiador(.125, c)
        return p, r
    # ella: acaba de subirse las gafas con la izquierda y mira hacia lo alto del monte
    cara_ = sitio(*CARA)
    p, r = planta(c, cara_, -30, 3, 1.4, (-7, -13, 4))
    rl, rr = mano(c, p, 'L', (30, 38, 24), (0, 2, 0, -2, -5), (6, 14, 10)), mano(c, p, 'R')
    p['clavicle.L'] = [('g', Z, 14), ('g', Y, -6)]
    p = brazos(c, p, r, {'L': (cara_ + (.170, .030, .085), (.80, -.62, .15)), 'R': (cara_ + (-.24, -.62, .12), (-.8, .1, -.6))})
    p = orienta(c, p, r, 'L', (-.62, .74, .02), (.42, .30, .86), rl)
    c.posa(p, 1.0, r)
    return p, r


def monta(W, H, zona=None):
    mundo_luz((.80, .86, 1.0), .72)                                                    # la luz de la nieve viene de todas partes
    c = figura('hoja', 'mj')[0]
    s = QUIEN['mj']
    ta = os.path.join(CAC, 'hoja_mj_%s.npz')
    d = ojo_ref(c) - np.array((.031, .8115, .120))
    malla = cara(c, zona=lambda V: (V[:, 1] > .60 + d[1]) & (np.abs(V[:, 0]) < .16), arruga=arrugas(c, 'mj', s['edad'], seed=5, mejilla=.10), **s['piel'])
    boca(c)
    ojo(c, sitio(700, 200, 1.1), s['iris'])
    cejas(c, malla, s['cejas'], grueso=.0024, dens=1.5e6, largo=.0072)
    melena(c, malla, [ta % 'anorak'], (.090, .048, .022), largo=.27, n=12000, rizo=.12, viento=(.22, .03, -.02), seed=4, vol=.012, sin_flequillo=True)
    gorro3(c, 'mj', s['gorro'])
    prendas(c, 'hoja', 'mj')
    cuello(c, ta % 'anorak', K.material('cuello', s['anorak'], .42, brillo=.45, relieve=((800, .0003), (38, .0016)), tinte=.1))
    guante_puesto(c, 'L', s['guante']), guante_puesto(c, 'R', s['guante'])
    gafas_v(c, (.42, .15, .03), (.055, .055, .065), .96)
    # la cinta de las gafas, por encima del pelo
    t = np.radians(np.linspace(62, 298, 60))
    q = np.c_[.1035 * np.sin(t), .064 + .016 * np.cos(t), -.074 + .117 * np.cos(t)]
    V, F = K.tubo(en_cabeza(c, q), .0085, 8)
    K.pon(nueva('cinta', bl(V), F), K.material('cinta', (.05, .05, .06), .85, relieve=((400, .001),)), 6)
    sol((.62, -.66, -.42), 5.2, (1.0, .90, .74), 1.0)
    area((-2.2, 2.4, 2.4), tuple(sitio(*CARA)), 1.6, 40, (.86, .92, 1.0))
    camara(tuple(OJO), tuple(MIRA), LEN, W, H)
    if zona:
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = zona[0], zona[1], 1 - zona[3], 1 - zona[2]


ESCENA['hoja'] = dict(quien=['mj'], posa=posa, monta=monta)
if __name__ == '__main__':
    principal()
