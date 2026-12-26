"""cumbre.py — 19 de octubre de 1954, 15 h. Tichy, Jöchler y Pasang Dawa Lama han cruzado la meseta y miran algo que nosotros no vemos.
El sol de la tarde les llega por detrás, desde el oeste; la nieve les devuelve la luz a la cara.

    python cumbre.py huesos | cose tichy|jochler|pasang | pinta W H muestras
"""
from plantel import *
from alpinista import gafas, guante_puesto, mochila

CAM = dict(ojo=(.10, 1.50, 3.90), mira=(.03, 1.475, 0), lente=88)
ALLI = np.array((-1.9, 2.2, 9.0))                              # lo que miran: por encima de nuestro hombro


def trio():
    p = Persona('pasang', (-.46, 0, .36), 20)
    t = Persona('tichy', (.02, 0, .0), -6)
    j = Persona('jochler', (.52, 0, -.26), -26)
    for g, inc, lad, tu, cab, cad in ((p, 13, 5, -8, (-15, -12, 8), (-.46, .885, .36)), (t, 8, 7, 9, (-9, -4, -9), (.02, .950, .0)), (j, 12, -7, 8, (-8, 6, 5), (.52, .930, -.26))):
        g.tronco(cad, inclina=inc, ladea=lad, tuerce=tu, cabeza=cab, pelvis=3)
        d, iz = g.R @ np.array((0, 0, 1.0)), g.R @ np.array((1.0, 0, 0))
        for l, q in (('L', 1), ('R', -1)):
            pie = np.array(cad) * (1, 0, 1) + iz * q * .135 + d * (.07 * q) + (0, .085, 0)
            g.pierna(l, pie, d + iz * q * .15, d + iz * q * .3 + (0, -.35, 0))
        g.d, g.iz = d, iz
    pu = ((58, 70, 46), (2, 2, 0, -2, -4), (20, 26, 20))
    for g in (p, t, j):
        for l in 'LR':
            g.rep[l] = mano(g.c, g.p, l, *pu)
    # Pasang, las dos manos en la cruz del piolet
    cr = p.donde('spine03') + p.d * .335 + (0, -.10, 0) - p.iz * .03
    p.cruz = cr
    p.brazo('R', cr + (0, .045, 0) - p.d * .085, -p.d * .5 - (0, .8, 0) - p.iz * .75, p.d * .85 + p.iz * .35 + (0, -.35, 0), (0, 1, 0) + p.d * .3)
    p.brazo('L', cr + (0, .085, 0) - p.d * .055 + p.iz * .02, -p.d * .4 - (0, .8, 0) + p.iz * .8, p.d * .75 - p.iz * .55 + (0, -.30, 0), (0, 1, 0) + p.d * .3)
    # Tichy, los brazos caídos y un poco abiertos; no puede cerrar las manos
    flo = ((20, 26, 16), (6, 5, 0, -5, -9), (0, 8, 8))
    for l, q in (('L', 1), ('R', -1)):
        t.rep[l] = mano(t.c, t.p, l, *flo)
    ho = t.donde('upperarm01.L')
    t.brazo('L', ho + t.iz * .075 + t.d * .16 - (0, .490, 0), -t.d * .9 + t.iz * .4 - (0, .2, 0), t.d * .40 + t.iz * .02 - (0, .93, 0), t.iz * .8 + t.d * .5)
    # la mano que le salvaron descansa en el hombro del que se la salvó
    hp = p.donde('upperarm01.L') * .74 + p.donde('neck01') * .26 + (0, .062, .012)
    v = hp - t.donde('upperarm01.R')
    v = v / np.linalg.norm(v)
    t.rep['R'] = mano(t.c, t.p, 'R', (26, 20, 10), (3, 2, 0, -2, -4), (0, 8, 8))
    t.brazo('R', hp - v * .075 + (0, .012, 0), (-.75, -.70, -.2), v * .97 + (0, -.10, .05), np.array((0, 1.0, .10)) + v * .15)
    # Jöchler se hace sombra con la mano: tiene el sol de lado
    ca = j.donde('head') + (0, .115, 0)
    j.rep['R'] = mano(j.c, j.p, 'R', (12, 14, 8), (3, 2, 0, -2, -4), (4, 8, 6))
    j.brazo('R', ca + j.d * .165 - j.iz * .150 + (0, -.040, 0), -j.iz * 1.0 - (0, .85, 0) + j.d * .35, j.iz * .93 + (0, .16, 0) + j.d * .10, j.d * .55 + (0, .85, 0))
    ho = j.donde('upperarm01.L')
    j.brazo('L', ho + j.iz * .13 + j.d * .10 - (0, .49, 0), -j.d * .9 + j.iz * .5, j.d * .30 - (0, .95, 0), j.iz * .85 + j.d * .4)
    return p, t, j


def cose(quien):
    g = {x.quien: x for x in trio()}[quien]
    HZ.CINTURA, HZ.HOLGURA = .30, 1.0
    for cual in ('pantalon', 'anorak'):
        asentada(g.c, g.p, g.r, 'ci_' + quien, cual, cuadros=30, sosten=.12, encoge=.02)


ASOMBRO = {**par('UpperLidClosed', .05), **par('LowerLidUp', .26), **par('InnerBrowUp', .60), **par('CheekUp', .12), 'JawDrop': .20}
SONRIE = {**par('UpperLidClosed', .16), **par('LowerLidUp', .36), **par('CheekUp', .22), **par('InnerBrowUp', .30), 'JawDrop': .07}
BUSCA = {**par('UpperLidClosed', .18), **par('LowerLidUp', .50), **par('CheekUp', .30), **par('InnerBrowUp', .35), 'JawDrop': .12}
QUIEN['tichy']['gesto'], QUIEN['pasang']['gesto'], QUIEN['jochler']['gesto'] = gesto(**ASOMBRO), gesto(**SONRIE), gesto(**BUSCA)


def luces():
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = (.20, .50, .55, 1), .42
    sol((.90, -.42, .20), 6.2, (1.0, .78, .50), 1.6)                # el sol de las tres, bajo y por detrás a la izquierda
    # la nieve de la meseta: una luz ancha que sube
    area(np.array((-.3, .15, 2.6)), np.array((0, 1.35, 0)), 4.2, 24, (.80, .97, .96))


def pinta(W, H, muestras, ruta):
    p, t, j = trio()
    vacia()
    abrigo(p, 'ci_pasang', mira=ALLI, piel_='sherpa', guantes=True, manos=False)
    abrigo(t, 'ci_tichy', mira=ALLI, piel_='alpes', guantes=True, manos=False)
    abrigo(j, 'ci_jochler', mira=ALLI, piel_='alpes', guantes=True, manos=False)
    antes = set(bpy.data.objects)
    cr = p.aqui(p.cruz)
    K.piolet(cr - np.array((0, .865, 0)) , np.array((0, 1.0, 0)), np.array((0, 0, 1.0)))
    lleva_a(p, antes)
    luces()
    camara(CAM['ojo'], CAM['mira'], CAM['lente'], W, H)
    pases(ruta, muestras)


def espalda(W, H, muestras):
    """dos hombres vistos por detrás, mirando arriba: los de 1952. La ropa es la misma; el color se lo cambia la escena"""
    p, t, j = trio()
    vacia()
    abrigo(t, 'ci_tichy', mira=ALLI, piel_='alpes', guantes=True, manos=False)
    abrigo(j, 'ci_jochler', mira=ALLI, piel_='alpes', guantes=True, manos=False)
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = (.20, .50, .55, 1), .50
    sol((.55, -.60, .55), 3.4, (1.0, .92, .76), 2)
    camara((.36, 1.02, -6.0), (.32, .90, 0), 74, W, H)
    pases(CA + 'espalda.exr', muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'espalda':
        espalda(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    if sys.argv[1] == 'pinta':
        pinta(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), CA + 'cumbre.exr')
    if sys.argv[1] == 'cose':
        cose(sys.argv[2])
    if sys.argv[1] == 'huesos':
        g = trio()
        cv2.imwrite(CA + 'cumbre_h.jpg', gris(g, (960, 540, CAM['ojo'], CAM['mira'], CAM['lente'])))
