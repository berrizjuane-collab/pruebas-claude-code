"""tienda.py — otoño de 1954, a unos 7 000 m. La tormenta ha rasgado las tiendas y a Tichy se le han congelado las manos.
Pasang Dawa Lama y Angnima Sherpa se las calientan entre los muslos.

    python tienda.py huesos | cose tichy|pasang|angnima | pinta W H muestras [frio|calor] [alivio]
"""
from plantel import *

CAM = dict(ojo=(.02, .93, 2.70), mira=(-.01, .690, 0), lente=57)


def trio():
    t = Persona('tichy', (0, 0, -.10), 4)
    t.tronco((.01, .285, -.12), inclina=25, ladea=-9, tuerce=0, cabeza=(-9, -17, -24), pelvis=3)
    a = Persona('pasang', (-.55, 0, .02), 54)
    b = Persona('angnima', (.56, 0, .04), -47)
    for g, s, inc, cab in ((a, -1, 40, (-12, 2, 14)), (b, 1, 33, (-6, -4, -9))):
        d, iz = g.R @ np.array((0, 0, 1.0)), g.R @ np.array((1.0, 0, 0))              # hacia dónde mira y su izquierda
        ca = np.array((s * .585, .25, -.03))
        g.tronco(ca, inclina=inc, ladea=0, cabeza=cab, pelvis=-14)
        for l, q in (('L', 1), ('R', -1)):
            g.pierna(l, ca + d * .50 + iz * q * .080 - (0, .17, 0), d * .5 + np.array((0, 1.0, 0)) - iz * q * .10, d + (0, -.25, 0))
        g.d, g.iz, g.ca = d, iz, ca
    # las manos de Tichy, entre los muslos
    for l, g, s in (('R', a, -1), ('L', b, 1)):
        m = g.ca + g.d * .19 + (0, .262, 0)
        t.brazo(l, m, (s * .8, -.6, -.4), g.d * -.25 + np.array((0, -1.0, 0)), g.d * 1.0 + np.array((0, -.3, 0)))
    for l, s in (('L', 1), ('R', -1)):
        t.pierna(l, (s * .11, .07, -.40), (s * .32, .0, 1.0), (0, -.2, -1))
    # y las suyas, apretándolas: la de fuera cruza por encima de los dos muslos; la de dentro le sujeta el antebrazo
    ag = dict(cer=((20, 26, 16), (5, 4, 0, -4, -8), (-4, 10, 8)), lej=((34, 40, 24), (3, 3, 0, -2, -4), (8, 16, 12)))
    for g, s, cer, lej, bt in ((a, -1, 'R', 'L', 'R'), (b, 1, 'L', 'R', 'L')):
        q = -1 if cer == 'R' else 1
        m = g.ca + g.d * .19 + (0, .262, 0)
        for l, k in ((cer, 'cer'), (lej, 'lej')):
            g.rep[l] = mano(g.c, g.p, l, *ag[k])
        g.brazo(cer, g.ca + g.d * .27 + g.iz * q * .115 + (0, .30, 0), g.iz * q * 1.0 + np.array((0, -.55, 0)) - g.d * .45, -g.iz * q * 1.0 + g.d * .12 + np.array((0, .02, 0)), np.array((0, 1.0, 0)) + g.d * .35)
        el = t.donde(f'lowerarm01.{bt}')
        e = (el - m) / np.linalg.norm(el - m)
        w = m + e * .150 - g.iz * q * .055 + (0, .050, 0) - g.d * .01
        g.brazo(lej, w, -g.iz * q * 1.0 + np.array((0, -.3, 0)) - g.d * .2, g.iz * q * .75 + g.d * .55 + np.array((0, -.42, 0)), np.array((0, 1.0, 0)) - g.iz * q * .2 + g.d * .3)
    return t, a, b


def cose(quien):
    g = {x.quien: x for x in trio()}[quien]
    HZ.CINTURA, HZ.HOLGURA = .45, 1.0
    for cual in ('pantalon', 'anorak'):
        asentada(g.c, g.p, g.r, 'tr_' + quien, cual, cuadros=30, sosten=.12, encoge=.03)


PENA = {**par('UpperLidClosed', .92), **par('LowerLidUp', .55), **par('InnerBrowUp', .85), **par('CheekUp', .45), 'JawDrop': .16}
CUIDA = {**par('UpperLidClosed', .12), **par('LowerLidUp', .25), **par('InnerBrowUp', .45)}
MIRA_ = {**par('UpperLidClosed', .02), **par('LowerLidUp', .18), **par('InnerBrowUp', .62), 'JawDrop': .05}
ALIVIO = {**par('UpperLidClosed', .30), **par('LowerLidUp', .34), **par('InnerBrowUp', .55), **par('CheekUp', .20), 'JawDrop': .06}
QUIEN['tichy']['gesto'], QUIEN['pasang']['gesto'], QUIEN['angnima']['gesto'] = gesto(**(ALIVIO if 'alivio' in sys.argv else PENA)), gesto(**CUIDA), gesto(**MIRA_)


def luces(solo=''):
    """solo: 'frio' o 'calor', para tener las dos luces por separado y que el calor pueda pasar de unos a otro"""
    # el frío entra por el roto, arriba a la izquierda; el calor sale de donde se tocan
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = (.10, .28, .34, 1), 0 if solo == 'calor' else .14
    if solo != 'calor':
        sol((.80, -.56, -.10), 2.5, (.55, .94, .98), 7)
    if solo == 'frio':
        return
    for x, y, z, e in ((-.28, .64, .46, 5.0), (.36, .64, .48, 4.2), (.02, .40, .85, 3.4)):
        l = bpy.data.lights.new('calor', 'POINT')
        l.energy, l.color, l.shadow_soft_size = e, (1.0, .64, .36), .10
        o = bpy.data.objects.new('calor', l)
        o.location = bl(np.array([[x, y, z]]))[0]
        bpy.context.scene.collection.objects.link(o)


def pinta(W, H, muestras, ruta, solo='', alivio=False):
    import time
    t0 = time.time()
    t, a, b = trio()
    vacia()
    cara_t = t.donde('head') + (0, .06, .10)
    abrigo(t, 'tr_tichy', manos=True, piel_='alpes', baja=.3, mira=a.donde('head') + (0, .04, .10) if alivio else None)
    abrigo(a, 'tr_pasang', tela_anorak=LANA, mira=cara_t + (0, -.10, .02), piel_='sherpa')
    abrigo(b, 'tr_angnima', tela_anorak=LANA, mira=cara_t, piel_='sherpa2')
    luces(solo)
    camara(CAM['ojo'], CAM['mira'], CAM['lente'], W, H)
    print('montar', round(time.time() - t0), flush=True)
    pases(ruta, muestras)
    print('pintar', round(time.time() - t0), flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'pinta':
        pinta(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), CA + 'trio%s.exr' % ''.join('_' + q for q in sys.argv[5:]), next((q for q in sys.argv[5:] if q in ('frio', 'calor')), ''), 'alivio' in sys.argv)
    if sys.argv[1] == 'cose':
        cose(sys.argv[2])
    if sys.argv[1] == 'huesos':
        g = trio()
        im = gris(g, (960, 540, CAM['ojo'], CAM['mira'], CAM['lente']))
        im2 = gris(g, (480, 540, (2.4, 1.5, 1.9), (0, .55, 0), 62))
        im3 = gris(g, (480, 540, (0, 3.6, .9), (0, .3, .1), 62))
        cv2.imwrite(CA + 'trio_h.jpg', np.hstack([im, im2, im3]))
