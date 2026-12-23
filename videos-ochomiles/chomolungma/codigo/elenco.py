"""elenco.py — las personas del video: edad, rasgos y postura de cada una. Ninguna cara es un retrato fiel: no hay foto de referencia en el repositorio.

Unidades de MakeHuman: decímetros, y arriba, mira hacia +z, su izquierda es +x. Las posiciones de manos y pies se dan respecto a hombros y caderas,
para que valgan con cualquier estatura.
"""
import numpy as np

from cuerpo import Cuerpo, alcanza, curva_dedos, edad, giro, pisa, pinza

X, Y, Z = np.eye(3)


def _tronco(c, incl=(0, 0, 0), giro_=0, lado=0, cuello=(0, 0), cabeza=(0, 0, 0)):
    """columna: inclinación hacia delante repartida (baja, media, alta), torsión, caída lateral; cabeza = (asentir, girar, ladear)"""
    for b, a in zip(('spine05', 'spine03', 'spine01'), incl):
        c.gira(b, giro(X, a) @ giro(Y, giro_ / 3) @ giro(Z, lado / 3))
    for b, a in zip(('neck01', 'neck02'), cuello):
        c.gira(b, giro(X, a))
    a, g, l = cabeza
    c.gira('head', giro(Y, g) @ giro(X, a) @ giro(Z, l))


def _cadera(c, incl=0, gira=0, lado=0):
    c.gira('root', giro(Y, gira) @ giro(X, incl) @ giro(Z, lado))


def _ojos(c, arriba, lado):
    for s in 'LR':
        c.gira(f'eye.{s}', giro(X, -arriba) @ giro(Y, lado))


PUNO = {2: (62, 78, 45, 0), 3: (66, 80, 45, 0), 4: (70, 80, 45, 0), 5: (74, 80, 45, 0)}
FLOJA = {2: (18, 26, 14, 4), 3: (22, 30, 16, 0), 4: (26, 33, 18, -4), 5: (30, 36, 20, -8)}


def mallory():
    """37 años. Mira la foto un momento antes de guardarla: la mano derecha a la altura del bolsillo del pecho"""
    o = edad(35, 'caucasian', 'male', .58, .42, .6)
    o.update({'head/head-oval': .5, 'chin/chin-width-incr': .25, 'chin/chin-cleft-incr': .35, 'chin/chin-prominent-incr': .15, 'nose/nose-scale-vert-incr': .25, 'nose/nose-width2-decr': .3, 'nose/nose-hump-incr': .12,
              'cheek/l-cheek-bones-incr': .45, 'cheek/r-cheek-bones-incr': .45, 'head/head-fat-decr': .35,
              'expression/units/caucasian/eye-left-closure': .30, 'expression/units/caucasian/eye-right-closure': .30, 'expression/units/caucasian/mouth-corner-puller': .16,
              'expression/units/caucasian/eyebrows-left-inner-up': .25, 'expression/units/caucasian/eyebrows-right-inner-up': .25})
    c = Cuerpo(o)
    _tronco(c, (2, 3, 4), giro_=-8, cuello=(6, 5), cabeza=(14, 7, 4))
    _ojos(c, -12, 1)
    # la sostiene delante del pecho: los dedos por detrás, el pulgar por su lado. Nosotros solo vemos el reverso
    h = c.pos('upperarm01.R')
    alcanza(c, 'R', h + np.array((1.25, -2.55, 2.75)), (-1, -.9, .05), (.74, .62, .16), (-.12, .42, -.90))
    curva_dedos(c, 'R', {2: (24, 28, 14, 5), 3: (26, 32, 16, 0), 4: (29, 36, 18, -8), 5: (33, 40, 22, -18)})
    c.apunta('finger1-1.R', c.dir('finger1-1.R') * .55 + c.dir('metacarpal1.R') * .9 + np.array((-.02, .22, -.30)))
    c.apunta('finger1-2.R', c.dir('finger1-2.R') * .5 + c.dir('metacarpal1.R') * .9)
    h = c.pos('upperarm01.L')
    alcanza(c, 'L', h + np.array((.85, -4.4, 1.35)), (.7, -.2, -1), (-.05, -1, .35), (-.9, 0, .2))
    curva_dedos(c, 'L', PUNO)
    return c.posa()


def irvine():
    """22 años. Espera en la arista, apoyado en el piolet, vuelto hacia Mallory"""
    c = Cuerpo(edad(25, 'caucasian', 'male', .75, .55, .6))
    _cadera(c, 0, -14, 3)
    _tronco(c, (3, 3, 3), giro_=16, cuello=(3, 2), cabeza=(4, 24, 2))
    _pie(c, 'L', (.55, -8.55, .9), (.15, 0, 1), (.25, -.18, 1))
    _pie(c, 'R', (-.35, -8.75, -.4), (-.15, 0, 1), (-.35, -.18, 1))
    h = c.pos('upperarm01.R')
    alcanza(c, 'R', h + np.array((-.85, -2.7, 3.0)), (-.8, -1, -.3), (0, -.35, 1), (.2, -1, -.1))
    curva_dedos(c, 'R', PUNO)
    h = c.pos('upperarm01.L')
    alcanza(c, 'L', h + np.array((.9, -4.6, .9)), (.6, 0, -1), (0, -1, .25), (-1, 0, .1))
    curva_dedos(c, 'L', FLOJA)
    return c.posa()


def _pie(c, lado, d, rodilla, pie):
    s = 1 if lado == 'L' else -1
    pisa(c, lado, c.pos(f'upperleg01.{lado}') + np.array(d, float), rodilla, pie)


def doctor():
    """de rodillas en el borde de la grieta, tendiendo la escalera: el peso en la rodilla derecha, los brazos hacia el vacío"""
    c = Cuerpo(edad(36, 'asian', 'male', .7, .5, .45))
    _cadera(c, 20, 0, 0)
    _tronco(c, (12, 14, 12), giro_=0, cuello=(-6, -8), cabeza=(-6, 0, 0))
    _pie(c, 'R', (-.35, -3.55, -3.4), (-.1, -.55, 1), (-.05, -.75, -.35))
    _pie(c, 'L', (.75, -5.2, 2.4), (.25, 1, .6), (.15, -.12, 1))
    for l, s in (('R', -1), ('L', 1)):
        h = c.pos('upperarm01.' + l)
        alcanza(c, l, h + np.array((-s * .05, -3.1, 3.5)), (s * .8, -.6, -.6), (0, -.25, 1), (-s * .75, -.65, 0))
        curva_dedos(c, l, {k: (a + 8, b, d, 0) for k, (a, b, d, _) in PUNO.items()})
    return c.posa()


def tenzing():
    """39 años. Arrodillado en la cima, abre un hueco en la nieve con las dos manos"""
    o = edad(39, 'asian', 'male', .7, .5, .42)
    o.update({'expression/units/asian/mouth-corner-puller': .35, 'expression/units/asian/eye-left-closure': .45, 'expression/units/asian/eye-right-closure': .45, 'cheek/l-cheek-bones-incr': .5, 'cheek/r-cheek-bones-incr': .5})
    c = Cuerpo(o)
    _cadera(c, 24, 0, 0)
    _tronco(c, (13, 14, 12), cuello=(0, -4), cabeza=(-6, 5, 0))
    _ojos(c, -10, 0)
    _pie(c, 'R', (-.75, -3.55, -2.75), (-.35, -.55, 1), (-.02, -.60, -1))
    _pie(c, 'L', (.75, -3.55, -2.75), (.35, -.55, 1), (.02, -.60, -1))
    for l, s in (('R', -1), ('L', 1)):
        h = c.pos('upperarm01.' + l)
        alcanza(c, l, h + np.array((-s * 1.05, -4.0, 2.4)), (s, .1, -.35), (-s * .32, -.75, .62), (-s * .55, -.45, -.65))
        curva_dedos(c, l, {2: (24, 26, 14, 0), 3: (26, 28, 14, 0), 4: (28, 30, 16, 0), 5: (30, 32, 18, 0)})
    return c.posa()


def baja(k=0):
    """dos que bajan: el peso en la pierna de atrás, la de delante busca el escalón"""
    c = Cuerpo(edad(32 + 6 * k, 'asian' if k == 0 else 'caucasian', 'male' if k == 0 else 'female', .62, .5, .5))
    s = 1 if k == 0 else -1
    a, b = ('L', 'R') if k == 0 else ('R', 'L')
    _cadera(c, 4, 5 * s, 0)
    _tronco(c, (6, 6, 5), giro_=-9 * s, cuello=(6, 5), cabeza=(12, 4 * s, 0))
    _pie(c, a, (s * .25, -7.75, 1.8), (s * .1, 0, 1), (s * .08, -.30, 1))
    _pie(c, b, (-s * .20, -6.45, -1.35), (-s * .15, .1, 1), (-s * .10, -.50, 1))
    h = c.pos('upperarm01.' + a)
    alcanza(c, a, h + np.array((s * 1.0, -3.7, 2.1)), (s * .8, -.4, -1), (0, -.35, 1), (-s * .8, -.6, 0))
    curva_dedos(c, a, PUNO)
    h = c.pos('upperarm01.' + b)
    alcanza(c, b, h + np.array((-s * 1.35, -4.0, -.5)), (-s, .1, -.6), (-s * .1, -1, .3), (s * .9, 0, .2))
    curva_dedos(c, b, FLOJA)
    return c.posa()


def baja0():
    return baja(0)


def baja1():
    return baja(1)


def tabei():
    """35 años. Recién salida de la nieve, mira hacia arriba"""
    o = edad(35, 'asian', 'female', .55, .5, .4)
    o.update({'head/head-round': .22, 'head/head-oval': .25, 'head/head-fat-decr': .35, 'chin/chin-width-decr': .35, 'chin/chin-prominent-incr': .10, 'cheek/l-cheek-bones-incr': .25, 'cheek/r-cheek-bones-incr': .25, 'eyes/l-eye-epicanthus-in': .35, 'eyes/r-eye-epicanthus-in': .35,
              'expression/units/asian/eye-left-opened-up': .30, 'expression/units/asian/eye-right-opened-up': .30, 'expression/units/asian/mouth-part-later': .10, 'expression/units/asian/mouth-corner-puller': .10,
              'nose/nose-scale-vert-decr': .15})
    c = Cuerpo(o)
    _tronco(c, (0, -2, -3), giro_=6, cuello=(-3, -3), cabeza=(-7, -12, -5))
    _ojos(c, 13, -5)
    return c.posa()


def lama():
    """sentado con las piernas cruzadas junto al altar, el libro largo en las manos"""
    c = Cuerpo(edad(68, 'asian', 'male', .4, .5, .4))
    _tronco(c, (6, 8, 8), cuello=(6, 5), cabeza=(12, 8, 0))
    _pie(c, 'R', (1.0, -.95, 2.3), (-1, .15, .8), (.6, -.6, .3))
    _pie(c, 'L', (-1.0, -.95, 2.7), (1, .15, .8), (-.6, -.6, .3))
    for l, s in (('R', -1), ('L', 1)):
        h = c.pos('upperarm01.' + l)
        alcanza(c, l, h + np.array((-s * .55, -2.7, 2.6)), (s * .9, -.8, -.4), (-s * .30, .05, 1), (-s * .35, .92, 0))
        curva_dedos(c, l, {k: (26, 26, 12, 0) for k in (2, 3, 4, 5)})
    return c.posa()
