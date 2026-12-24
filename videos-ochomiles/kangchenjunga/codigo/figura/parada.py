"""parada.py — 25 de mayo de 1955. Joe Brown y George Band, a pocos pasos de la cima, se paran. La cámara es la cima.

    python3 parada.py arcilla SALIDA.png                       la postura, sin ropa ni pintura
    python3 parada.py telas brown|band [anorak|pantalon]       cose y simula (se guarda en cache/)
    python3 parada.py render ANCHO SALIDA.exr [muestras] [cara]

Interpretación, no retrato: ninguna de las dos caras sale de una fotografía.
"""
import os
import sys

from equipo import *
from equipo import _bola, _cadera, _color, _hebras, _mat, _ojos, _pie, _tronco
from mathutils import Matrix, Vector
from piezas import barba, botella, corre, correa, cuerda, goma, mascara, pases, puno, roca

K = 'expression/units/caucasian/'
# dónde está cada uno, en metros (mundo), y cuánto se vuelve: + hacia la derecha del cuadro
SITIO = dict(brown=(np.array((0, 0, 0)), -9), band=(np.array((.58, .62, -.36)), -26))


def _rot(g):
    a = np.radians(g)
    return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])


def local(p, quien):
    """de la nieve (m) a los ejes de cada cuerpo (dm, y arriba)"""
    q, g = SITIO[quien]
    return DM((np.asarray(p, float) - q) @ _rot(g))


def vira(d, quien):
    return DM(np.asarray(d, float) @ _rot(SITIO[quien][1]))


def a_mundo(p, quien):
    q, g = SITIO[quien]
    return np.asarray(p, float) @ _rot(g).T + q


def planta(objs, quien):
    p, g = SITIO[quien]
    T = Matrix.Translation(Vector([float(x) for x in p])) @ Matrix.Rotation(np.radians(g), 4, 'Z')
    for o in objs:
        o.matrix_world = T @ o.matrix_world


EJE = np.array((.055, 1.0, -.10)) / np.linalg.norm((.055, 1.0, -.10))     # el piolet, casi a plomo
PEND = .34                                               # la ladera sube hacia la cámara


def suelo(y):
    return -.785 - PEND * np.asarray(y, float)


def brown():
    """24 años. El pie derecho ya había subido el paso siguiente. El peso vuelve atrás, sobre la pierna izquierda; el piolet se queda clavado delante"""
    o = edad(27, 'caucasian', 'male', .66, .42, .46)
    o.update({'head/head-oval': .35, 'chin/chin-width-incr': .25, 'chin/chin-prominent-incr': .10, 'cheek/l-cheek-bones-incr': .5, 'cheek/r-cheek-bones-incr': .42, 'head/head-fat-decr': .45,
              'nose/nose-scale-vert-incr': .10, 'nose/nose-hump-incr': .30, K + 'nose-left-dilatation': .3, K + 'nose-right-dilatation': .3})
    # el gesto: los ojos entornados por la luz, las cejas un punto altas por dentro, la boca que acaba de soltar el aire
    for l, q in (('left', 1.0), ('right', .85)):
        o.update({K + f'eye-{l}-slit': .30 * q, K + f'eyebrows-{l}-inner-up': .55 * q, K + f'eyebrows-{l}-down': .30, K + f'nose-{l}-elevation': .15})
    o.update({K + 'mouth-open': .10, K + 'mouth-parling': .22, K + 'mouth-corner-puller': .30})
    c = Cuerpo(o)
    _cadera(c, -5, -9, 4)
    _tronco(c, (2, 4, 3), giro_=12, lado=-6, cuello=(3, 1), cabeza=(-8, 4, -4))
    _ojos(c, 3, 2)
    _pie(c, 'R', (-.40, -7.05, 3.05), (-.20, .15, 1), (-.30, .20, 1))
    _pie(c, 'L', (.40, -8.15, -.35), (.20, 0, 1), (.50, -.12, 1))
    # la derecha descansa en la cruz del piolet: apoyada, sin fuerza
    c.apunta('clavicle.R', c.dir('clavicle.R') + np.array((0, .06, .15)))
    c.cruz = c.pos('upperarm01.R') + np.array((-.75, -4.75, 2.35))                                              # la cruz del piolet
    alcanza(c, 'R', c.cruz + np.array((-.10, .62, -.98)), (-1, -.35, -.7), (.18, -.30, 1), (.10, -1, -.22))
    curva_dedos(c, 'R', {2: (34, 52, 30, 4), 3: (38, 56, 32, 0), 4: (42, 56, 32, -3), 5: (44, 54, 32, -7)})
    # la izquierda ya ha bajado la máscara: la sostiene delante del pecho, y la cara queda libre
    c.apunta('clavicle.L', c.dir('clavicle.L') + np.array((-.08, .10, .22)))
    R = c.R['head']
    c.masc = c.pos('spine01') + np.array((.62, -.52, 2.75))                                                    # la máscara, recién quitada, bajo la barbilla
    alcanza(c, 'L', c.masc + np.array((1.02, -.62, -.10)), (.70, -1, -.25), (-.88, .34, .26), (-.22, .55, .80))
    curva_dedos(c, 'L', {2: (30, 44, 26, 5), 3: (36, 48, 28, 0), 4: (42, 50, 28, -4), 5: (48, 52, 30, -8)})
    for l in 'LR':
        n = CU.normal_palma(c, l)
        c.apunta(f'finger1-1.{l}', c.dir(f'finger1-1.{l}') * .55 + c.dir(f'metacarpal1.{l}') * .75 + n * .45)
        c.apunta(f'finger1-2.{l}', c.dir(f'finger1-2.{l}') * .5 + c.dir(f'metacarpal1.{l}') * .6 + n * .5)
    return c.posa()


def band():
    """26 años, más alto, un paso por debajo. La mano en el hombro del otro no empuja ni sujeta: dice «hasta aquí»"""
    o = edad(29, 'caucasian', 'male', .56, .36, .66)
    o.update({'head/head-oval': .55, 'cheek/l-cheek-bones-incr': .3, 'cheek/r-cheek-bones-incr': .4, 'head/head-fat-decr': .5, 'nose/nose-scale-vert-incr': .40, 'nose/nose-hump-incr': .15, 'chin/chin-prominent-incr': .2,
              K + 'nose-left-dilatation': .2, K + 'nose-right-dilatation': .2})
    for l, q in (('left', .9), ('right', 1.0)):
        o.update({K + f'eye-{l}-slit': .34 * q, K + f'eyebrows-{l}-down': .45, K + f'eyebrows-{l}-inner-up': .35, K + f'nose-{l}-elevation': .20})
    o.update({K + 'mouth-compression': .22, K + 'mouth-corner-puller': .22, K + 'mouth-retraction': .15})
    c = Cuerpo(o)
    _cadera(c, 6, 6, -2)
    _tronco(c, (5, 5, 4), giro_=15, lado=3, cuello=(-1, -2), cabeza=(-9, 4, 5))
    _ojos(c, 0, 0)
    _pie(c, 'R', (-.45, -7.55, 1.75), (-.15, .1, 1), (-.25, .10, 1))
    _pie(c, 'L', (.60, -8.20, -1.35), (.2, 0, 1), (.35, -.12, 1))
    b = FI.con_memoria(brown)
    h = local(a_mundo(M(b.pos('upperarm01.L') + b.R['spine01'] @ np.array((-.05, .62, -.10))), 'brown'), 'band')      # el hombro de Brown
    V = lambda *d: vira(d, 'band')
    c.apunta('clavicle.R', c.dir('clavicle.R') + np.array((.10, .12, .45)))
    print('  mano de Band:', round(float(alcanza(c, 'R', h + V(.050, .105, .036), V(.75, .1, -1), V(-.62, -.78, -.16), V(-.10, -.16, -1))), 3))
    curva_dedos(c, 'R', {2: (22, 26, 14, 6), 3: (24, 28, 16, 1), 4: (26, 30, 18, -4), 5: (28, 32, 20, -9)})
    n = CU.normal_palma(c, 'R')                                                                                  # el pulgar, tumbado hacia el cuello, no tieso
    c.apunta('finger1-1.R', c.dir('finger1-1.R') * .30 + c.dir('metacarpal1.R') * .80 + n * .50)
    c.apunta('finger1-2.R', c.dir('finger1-2.R') * .25 + c.dir('metacarpal1.R') * .80 + n * .75)
    c.apunta('finger1-3.R', c.dir('finger1-3.R') * .2 + c.dir('metacarpal1.R') * .80 + n * .95)
    # la izquierda, abajo, guarda los anillos de cuerda
    alcanza(c, 'L', c.pos('upperarm01.L') + np.array((.75, -4.35, 1.75)), (1, -.1, -.9), (-.15, -.70, .85), (-1, -.15, .10))
    curva_dedos(c, 'L', PUNO)
    n = CU.normal_palma(c, 'L')
    c.apunta('finger1-1.L', c.dir('finger1-1.L') * .5 + c.dir('metacarpal1.L') * .7 + n * .55)
    c.apunta('finger1-2.L', c.dir('finger1-2.L') * .4 + c.dir('metacarpal1.L') * .5 + n * .8)
    return c.posa()


GENTE = dict(brown=brown, band=band)


def ropa(quien, que=('anorak', 'pantalon')):
    """anorak de algodón cortavientos, largo hasta la cadera, y pantalón de lo mismo: se simulan mientras el cuerpo pasa de estar de pie a esta postura"""
    c = FI.con_memoria(GENTE[quien])
    s = Sastre(c, quien)
    out, h = {}, dict(brown=.0, band=.03)[quien]
    if 'pantalon' in que:
        p = s.corte(VE.piernas(.75, -7.3), lambda r: .26 + h + .13 * np.clip((-r[:, 1] - 2.5) / 2, 0, 1), 2)
        v = s.cose('pantalon', p, lambda r: np.maximum(np.clip((r[:, 1] - .35) / .3, 0, 1), np.clip((-6.75 - r[:, 1]) / .3, 0, 1)), n=60, masa=.34, tension=13, flexion=.32, holgura=.11, dist=.0045, calidad=5)
        out['pantalon'] = (v, p[0], p[2])
    if 'anorak' in que:
        def sobra(r):
            t, _ = brazo(r)
            return np.where(es_brazo(r), .34 + h + .14 * np.clip(t - .3, 0, 1.5), .46 + h + .16 * np.clip(1.2 - r[:, 1], 0, 2.4))

        def peso(r):
            t, _ = brazo(r)
            b = es_brazo(r)
            cint = .60 * np.exp(-((r[:, 1] - .70) / .15) ** 2)                                                   # el cordón de la cintura
            return np.maximum.reduce([np.clip((r[:, 1] - 3.95) / .35, 0, 1) * (~b), b * np.clip((t - 1.80) / .10, 0, 1) * .7, cint * (~b)])
        p = s.corte(VE.torso_y_brazos(-2.05, 4.62, .05), sobra, 2)
        v = s.cose('anorak', p, peso, n=64, masa=.22, tension=12, flexion=.11, holgura=.13, dist=.0045, calidad=5)
        out['anorak'] = (v, p[0], p[2])
    return c, s, out
OJO, MIRA, LENTE = np.array((-.42, -3.50, .76)), np.array((-.42, 0, -.03)), 32


def camara(ojo=OJO, mira=MIRA, lente=LENTE):
    k = bpy.data.cameras.new('cam')
    k.lens = lente
    o = bpy.data.objects.new('cam', k)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    E.mira(o, ojo, mira)
    return o


LACA, TURQUESA = (.215, .036, .026), (.026, .098, .102)
TRAJE = dict(
    brown=dict(anorak=LACA, pant=(.072, .066, .056), gorro=(.34, .285, .205), bufanda=(.100, .108, .125), guante=(.115, .100, .080), seed=2,
               cara=dict(arr=.45, base=(.43, .232, .158), negro_=(.050, .030, .018), ceja=1.7, arco=.35, ceno=.012, barba=.45, frio=.24), barba=(4600, .026, (.085, .050, .028), 5)),
    band=dict(anorak=TURQUESA, pant=(.052, .055, .066), gorro=(.040, .050, .078), bufanda=(.33, .235, .110), guante=(.060, .060, .066), seed=9,
              cara=dict(arr=.55, base=(.42, .225, .155), negro_=(.040, .026, .018), ceja=1.9, arco=.30, ceno=.016, barba=.60, frio=.20), barba=(7000, .040, (.060, .034, .020), 8)))


def mate(m):
    """algodón, no plástico: a contraluz no hace espejo"""
    m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .10
    return m


def viste(q, ob, rng, listo=None, cara=True):
    """un hombre vestido de 1955: algodón cortavientos, lana, botas altas y el oxígeno a la espalda. → cuerpo y puntos"""
    c, s, tela = listo or ropa(q)
    t = TRAJE[q]
    cab = FI.cabeza_y_manos(c, E, ob, pelo=None, con_manos=False, canas=0, **t['cara'])
    n, largo, col, sd = t['barba']
    if cara:
        ob['pelo'].append(barba(cab, c, n, largo, col, sd)[0])
    o, oc, me, gu = (ob.setdefault(k, []) for k in ('ropa', 'tocado', 'equipo', 'guantes'))
    lona = nevada(tejer(mate(_mat('lona' + q, t['anorak'], .92, sheen=.22)), 420, .30, .0006), .24, 60, .26)
    v, r, G = tela['anorak']
    pk = E.malla('anorak', v, G, lona, sub=2)
    pk.modifiers.new('g', 'SOLIDIFY').thickness = .003
    o.append(pk)
    pan = nevada(mate(_mat('pant' + q, t['pant'], .92, sheen=.30, tejido=300)), .27, 55, .30)
    v2, r2, G2 = tela['pantalon']
    pt = E.malla('pantalon', v2, G2, pan, sub=2)
    pt.modifiers.new('g', 'SOLIDIFY').thickness = .003
    o.append(pt)
    cuello_alto(c, DM(v), r, G, o, lona, .92, .62, .10, .40, t['seed'])                                          # la capucha, echada atrás
    VE.bufanda(c, o, tejer(_mat('bufanda' + q, t['bufanda'], .95, sheen=.6), 170, .9, .002), 1.8, .50, .13, t['seed'], .52, (.76, .88))
    bo = nevada(_mat('bota' + q, (.070, .045, .030), .55, tejido=160), .33, 60, .30)
    su, ci = _mat('suela', (.018, .018, .020), .8), _mat('cincha', (.150, .125, .085), .85, tejido=500)
    for l in 'LR':
        b = VE.bota(c, l, bo, su, .24, -6.6)
        o += b
    # el gorro de lana, con su vuelta
    lan = tejer(_mat('gorro' + q, t['gorro'], .95, sheen=.7), 150, 1.0, .003)
    rg, vg, Gg = VE.de_cabeza(c, lambda z: (z[:, 1] > np.where(z[:, 2] > .85, 6.05, np.where(z[:, 2] > .45, 5.84, 5.36))).all(), .15, 2, 6)
    an = np.arctan2(rg[:, 0], rg[:, 2] - .35)
    vg = vg + E.normales(vg, Gg) * (.024 * np.abs(np.sin(an * 32)))[:, None]
    ib = VE.borde(vg, Gg)
    ig = E.suaviza(vg[ib], [[i, (i + 1) % len(ib)] for i in range(len(ib))], 20)
    ig = np.stack([np.interp(np.linspace(0, len(ig), 360, endpoint=False), np.arange(len(ig) + 1), np.r_[ig[:, k], ig[:1, k]]) for k in range(3)], -1)
    up = c.R['head'] @ Y
    f = np.arange(360) / 360 * 2 * np.pi
    ig = ig + up * .16 + (ig - ig.mean(0)) * (.030 + .010 * np.abs(np.sin(f * 34)))[:, None]
    Vh, Fh = barrido(ig, elipse(.060, .235, 14), np.tile(up, (360, 1)), cierra=True)
    oc.append(E.malla('vuelta', M(Vh), Fh, lan, sub=1))
    k = E.malla('gorro', M(vg), Gg, lan, sub=1)
    k.modifiers.new('g', 'SOLIDIFY').thickness = .005
    oc.append(k)
    cb = VE.Cabeza(c)
    VE.gafas_nieve(cb, oc, cb.o[1] + .72, .16, .31, (.045, .036, .028), ((.10, .045, .012), (.045, .040, .020))[q == 'band'], (.085, .070, .050), .23, .86)
    # guantes de lana, el puño por encima de la manga
    ga = nevada(tejer(_mat('guante' + q, t['guante'], .92, sheen=.6), 190, .9, .0022), .24, 70, .28)
    r3, P3, G3 = s.corte(lambda z: brazo(z)[0].min() > 1.76 and es_brazo(z).all(), lambda z: .125 + .26 * np.clip(2.08 - brazo(z)[0], 0, .20) / .20, 2, 6, 'body', True, 6)
    x = P3[36]
    x = x + E.normales(x, G3) * (.014 * np.sin(r3[:, 0] * 31 + 2 * np.sin(r3[:, 1] * 17)) * np.sin(r3[:, 2] * 23 + r3[:, 1] * 19))[:, None]
    gu.append(E.malla('guantes', M(x), G3, ga, sub=1))
    gu[0].modifiers.new('g', 'SOLIDIFY').thickness = .003
    # el oxígeno: dos botellas de aleación en un bastidor, los grifos asomando por encima de los hombros
    R = c.R['spine02']
    ej = [M(R[:, k] * 10) for k in range(3)]
    ce = M(c.pos('spine02')) - ej[2] * .205 + ej[1] * .030
    al = nevada(_mat('aleacion', (.46, .47, .47), .30, brillo=.8), .27, 26, .40)
    al.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .55
    la = _mat('laton', (.42, .29, .11), .30, brillo=.8)
    la.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .85
    gr = [botella(me, ce + ej[0] * x_ - ej[1] * .245, ej[1], al, la) for x_ in (-.098, .098)]
    for x_ in (-.165, .165):
        me.append(tubo('bastidor', [ce + ej[0] * x_ + ej[1] * z + ej[2] * .052 for z in (-.30, 0, .27)], .008, al, 10))
    for z in (-.24, .02, .25):
        me.append(tubo('bastidor', [ce + ej[0] * x_ + ej[1] * z + ej[2] * .052 for x_ in (-.165, 0, .165)], .007, al, 10))
    A = E.arbol([(v, G)])
    for x_ in (-1, 1):
        a = np.linspace(.10, .93, 26) * np.pi
        pe = M(c.pos('spine02')) + ej[0] * x_ * np.interp(a, (0, np.pi), (.118, .135))[:, None]
        d = np.cos(a)[:, None] * -ej[2] + np.sin(a)[:, None] * ej[1] * .9 - ej[1] * (.55 * np.clip((a - 2.0) / 1.0, 0, 1))[:, None]
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        correa(A, pe + d * .5, -d, ci, me, .019, .004)
    a = np.linspace(-2.1, 2.1, 60)
    pe = M(c.pos('spine05')) + ej[1] * .015
    d = np.sin(a)[:, None] * ej[0] + np.cos(a)[:, None] * ej[2]
    correa(A, pe + d * .5, -d, ci, me, .020, .004, 'cinturon')
    pts = dict(cara=M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8))), ojo_d=M(c.pos('eye.R', True)), ojo_i=M(c.pos('eye.L', True)), boca=M(c.pos('oris04.L')),
               mano_d=M(c.pos('finger3-1.R')), mano_i=M(c.pos('finger3-1.L')), pie_d=M(c.pos('foot.R', True)), pie_i=M(c.pos('foot.L', True)))
    # escarcha en barba y cejas, y alguna en la ropa
    r_ = cab['r']
    zo = [z for z in cab['Q'] if r_[z, 2].min() > .7 and ((np.abs(r_[z, 1] - 5.94) < .05).all() or ((r_[z, 1] < 5.32) & (r_[z, 1] > 4.75)).all() and not ((np.abs(r_[z, 0]) < .24) & (np.abs(r_[z, 1] - 5.155) < .07)).any())]
    if cara:
        escarcha(ob['pelo'], E.arbol([(M(cab['p'] + cab['n'] * .03), zo)]), pts['cara'], .13, 420, .00032, rng, (0, -1, .2), -.3)
    return c, s, tela, pts, gr, ej, A


def nieve(mat, huellas, hondos, n=(560, 620)):
    """la última ladera. Por donde han venido, pisada; delante de las botas, nadie"""
    import cv2
    r = np.random.default_rng(1955)
    x, y = np.meshgrid(np.linspace(-4.2, 4.6, n[0]), np.linspace(-3.4, 5.2, n[1]))
    def ru(cx, cy):
        g = r.random((int(8.6 / cy) + 6, int(8.8 / cx) + 6)).astype('f4')
        return cv2.remap(g, ((x + 4.2) / cx + 1).astype('f4'), ((y + 3.4) / cy + 1).astype('f4'), cv2.INTER_CUBIC) - .5
    z = suelo(y) - .10 * np.clip(y - 1.4, 0, 9) ** 1.7 - .13 * np.clip(np.abs(x + .1) - 1.3, 0, 9) ** 1.5
    z = z + .16 * ru(2.4, 1.5) + .060 * ru(.9, .35) + .030 * ru(.42, .15) + .010 * ru(.12, .07) + .004 * ru(.04, .03)
    s = 1 - np.abs(2 * ru(1.1, .30))
    z += .050 * np.clip(s - .50, 0, 1) * 2 * np.clip(1.6 * ru(1.6, .9) + .7, 0, 1)
    for hx, hy, a, h in huellas:                                                                                  # cada pisada: un hoyo alargado con su labio
        ca, sa = np.cos(a), np.sin(a)
        u, w = (x - hx) * ca + (y - hy) * sa, -(x - hx) * sa + (y - hy) * ca
        q = np.hypot(u / .075, w / .165)
        z = z - h * np.exp(-q ** 4) + .32 * h * np.exp(-((q - 1.35) / .33) ** 2)
    for hx, hy, hz, rx, ry in hondos:                                                                             # las botas, apoyadas de verdad: la nieve llega a la suela y sube por los lados
        q = np.hypot((x - hx) / rx, (y - hy) / ry)
        k = np.exp(-q ** 4)
        z = z * (1 - k) + hz * k + .030 * np.exp(-((q - 1.45) / .35) ** 2)
    k = np.arange(n[1] - 1)[:, None] * n[0] + np.arange(n[0] - 1)[None]
    k = k.ravel()
    o = E.malla('nieve', np.stack([x, y, z], -1).reshape(-1, 3), np.stack([k, k + 1, k + n[0] + 1, k + n[0]], 1).tolist(), mat)
    o.pass_index = 6
    return lambda px, py: float(z[np.abs(y[:, 0] - py).argmin(), np.abs(x[0] - px).argmin()])


def rollo(centro, n=6, seed=3):
    """los anillos de cuerda que cuelgan de una mano"""
    r = np.random.default_rng(seed)
    P = []
    for k in range(n):
        a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        w, h, dx, dy = r.uniform(.060, .085), r.uniform(.135, .175), r.normal(0, .010), (k - n / 2) * .013
        P.append(centro + np.stack([dx + w * np.sin(a) * (1 + .15 * np.cos(a)), dy + .010 * np.sin(2 * a + k), -h + h * np.cos(a)], -1))
    P = np.concatenate(P)
    for _ in range(2):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    return P


LUCES = dict(
    tarde=((-.60, .40, .69), 7.5, (1.0, .86, .66)),           # por detrás y de lado, a 50 grados; el cuadro se voltea al pintarlo
    baja=((-.76, .40, .42), 5.6, (1.0, .78, .52)),
    lado=((-.80, .02, .60), 5.2, (1.0, .84, .62)))


def monta(W, H, sal, muestras=32, plano=None, luz_='tarde'):
    sc = E.nuevo(1)
    rng = np.random.default_rng(1955)
    IDX = dict(piel=1, pelo=1, cuerda=2, ropa=3, tocado=3, guantes=4, equipo=5, mascara=7)
    pts, dat = {}, {}
    na = _mat('nylon', (.56, .47, .33), .70, sheen=.3)
    for q in GENTE:
        antes = set(bpy.data.objects)
        ob = {}
        c, s, tela, p, gr, ej, A = viste(q, ob, rng)
        me = ob['equipo']
        gm, hie = nevada(_mat('goma', (.030, .034, .030), .55), .20, 90, .25), _mat('valv', (.34, .33, .30), .35, brillo=.8)
        hie.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .7
        ma = ob['mascara'] = []
        if q == 'brown':
            R = c.R['head']
            fu = np.array((-.34, .20, .92))                                                                       # colgada de los dedos, la copa hacia fuera
            sa, x_, y_, z_ = mascara(ma, M(c.masc), M(fu * 10), M(np.array((.10, .98, -.18)) * 10), gm, hie, _mat('gamuza', (.27, .19, .115), .9, sheen=.5))
            hom, pec = M(c.pos('upperarm01.R')), M(c.pos('spine01'))
            tubo_ = corre([gr[0], gr[0] + ej[1] * .045 + ej[2] * .05, hom + ej[0] * .085 + ej[1] * .115 + ej[2] * .03, pec - ej[0] * .115 + ej[2] * .175 - ej[1] * .035,
                           pec - ej[0] * .095 + ej[2] * .215 - ej[1] * .160, pec - ej[0] * .025 + ej[2] * .265 - ej[1] * .225, sa - np.array((.004, .010, .040)), sa])
            ma.append(goma('manguera', tubo_, gm))
            cin = _mat('cinta', (.16, .135, .095), .85, tejido=500)
            for sg, lar in ((-1, .155), (1, .125)):                                                               # las correas, sueltas, colgando
                a0 = M(c.masc) + x_ * sg * .044 + y_ * .012
                ma.append(tubo('cinta', corre([a0, a0 + x_ * sg * .012 - y_ * .030, a0 + x_ * sg * .014 - y_ * lar * .6 + z_ * .01, a0 + x_ * sg * .004 - y_ * lar, a0 - x_ * sg * .010 - y_ * lar * .72 + z_ * .012], 30), .0040, cin, 8))
            pi = []
            VE.piolet(pi, M(c.cruz), M(-EJE * 10), .86, M(np.array((-.75, 0, 1.0)) * 10))
            me += pi
            p.update(mascara=M(c.masc), cruz=M(c.cruz), punta=M(c.cruz - EJE * 8.6))
        else:                                                                                                     # Band la lleva colgando del pecho
            ce = M(c.pos('spine01')) + ej[2] * .195 - ej[1] * .055 - ej[0] * .02
            sa, x_, y_, z_ = mascara(ma, ce, ej[2] * .8 - ej[1] * .55 - ej[0] * .1, ej[1] * .8 + ej[2] * .5, gm, hie, _mat('gamuza2', (.27, .19, .115), .9, sheen=.5))
            tubo_ = corre([gr[1], gr[1] + ej[1] * .045 + ej[2] * .05, M(c.pos('upperarm01.L')) - ej[0] * .075 + ej[1] * .115 + ej[2] * .03, M(c.pos('spine01')) + ej[0] * .125 + ej[2] * .165 - ej[1] * .09,
                           M(c.pos('spine02')) + ej[0] * .060 + ej[2] * .215 - ej[1] * .02, sa - np.array((-.010, .01, .045)), sa])
            ma.append(goma('manguera', tubo_, gm))
            m, e = puno(c, 'L')
            p['rollo'] = M(m)
        for k, l in ob.items():
            for o in l:
                o.pass_index = IDX[k]
        bpy.context.view_layer.update()
        planta([o for o in set(bpy.data.objects) - antes if o.parent is None], q)
        pts.update({f'{q}_{k}': a_mundo(x, q) for k, x in p.items()})
        dat[q] = (c, A, ej)
        print(' vestido', q, flush=True)
    # la cuerda: de la cintura de Brown a los anillos que guarda Band
    ci = a_mundo(M(dat['brown'][0].pos('spine05')) + np.array((.10, -.165, -.01)), 'brown')
    ro = pts['band_rollo']
    P = np.vstack([corre([ci, ci + (.05, -.035, -.10), .55 * ci + .45 * ro + (.06, -.10, -.34), ro + (-.05, -.09, -.20), ro + (-.01, -.03, -.03), ro], 90), rollo(ro)[2:]])
    n0 = set(bpy.data.objects)
    cuerda('cuerda', P, na, .0052)
    # la nieve
    pies = []
    for q in GENTE:
        c = dat[q][0]
        ids = np.unique(np.concatenate([c.F[k] for k in c.caras('body')]))
        for l in 'LR':
            b, t = a_mundo(M(c.pos('foot.' + l)), q), a_mundo(M(c.pos('foot.' + l, True)), q)
            sg = 1 if l == 'L' else -1
            w = c.V0[ids]
            sel = ids[(w[:, 0] * sg > .3) & (w[:, 1] < w[:, 1].min() + .5)]
            z = a_mundo(M(c.V[sel]), q)
            pies.append((z[:, 0].mean(), z[:, 1].mean(), z[:, 2].min() - .012, .10, .16))
            print('  suela', q, l, z[:, 2].min().round(3), 'ladera', suelo(z[:, 1].mean()).round(3))
    hu = []
    for i in range(9):                                                                                            # han subido desde abajo a la derecha
        y = .95 + .46 * i
        x = .18 + .05 * i + (.13 if i % 2 else -.13)
        hu.append((x, y, .10 + rng.normal(0, .10), .060))
        hu.append((x + .55, y + .25 + rng.normal(0, .05), .12 + rng.normal(0, .10), .055))
    nieve(_mat('nieve', (.80, .83, .88), .72, sss=.18, tejido=55), hu, pies)
    # los últimos metros son de roca: unos bloques de gneis asoman por donde han subido
    ro = nevada(_mat('roca', (.082, .076, .078), .80, tejido=26), .16, 7, .55)
    for x, y, h, me_, sd in ((1.72, .95, -.12, (3.8, 2.2, 3.2), 40), (1.30, 1.7, -.06, (2.6, 2.2, 3.0), 42), (-1.55, .60, -.15, (3.0, 1.6, 2.2), 44), (-2.30, 1.0, -.10, (4.6, 2.4, 3.9), 45), (-2.95, .75, -.12, (3.2, 2.0, 2.6), 48), (-1.95, 1.7, .02, (2.4, 1.8, 3.4), 47)):
        roca(ro, DM(np.array((x, y, float(suelo(y)) - .13 * max(0, abs(x + .1) - 1.3) ** 1.5 + h))), me_, sd).pass_index = 5
    # la luz: sol alto de altura, la nieve que lo devuelve desde la cima, y un cielo casi negro
    d, w, col = LUCES[luz_]
    L = bpy.data.lights.new('sol', 'SUN')
    L.energy, L.color, L.angle = w, col, .010
    so = bpy.data.objects.new('sol', L)
    bpy.context.scene.collection.objects.link(so)
    E.mira(so, np.array(d), np.zeros(3))
    ce = np.array((.1, -.1, .5))
    E.luz(ce + (-.5, -2.5, -.75), ce + (0, 0, -.05), 44, 1.8, (1.0, .87, .68))                                                    # lo que devuelve la cima: la única luz que les llega de ella
    E.ambiente((.20, .29, .58), .40)
    if plano == 'cara':
        cam = camara(np.array((-.28, -1.95, .82)), np.array((.17, 0, .58)), 46)
    else:
        cam = camara()
    np.savez(sal.replace('.exr', '.npz'), **FI.puntos_en_cuadro(sc, cam, pts))
    pases(sal, W, H, muestras)


def arcilla(sal, W=1280, plano=None):
    E.nuevo(1)
    for k, f in GENTE.items():
        c = FI.con_memoria(f)
        ids, G = E.recorta(c.V, [c.F[q] for q in c.caras('body')])
        o = E.malla(k, M(c.V[ids]), G, _mat('barro' + k, (.55, .42, .36) if k == 'brown' else (.36, .46, .52), .8), sub=1)
        planta([o], k)
        for n in ('foot.L', 'foot.R', 'wrist.L', 'wrist.R', 'head', 'upperarm01.L', 'upperarm01.R'):
            print(f'{k:6s}{n:14s}', c.pos(n).round(2), 'mundo', a_mundo(M(c.pos(n)), k).round(3))
        if k == 'brown':
            ob = []
            VE.piolet(ob, M(c.cruz), M(-EJE * 10), .86, M(np.array((-.75, 0, 1.0)) * 10))
            ob.append(_bola('mascara', M(c.masc), .055, _mat('goma', (.03, .03, .03), .5), (1, .8, 1.1)))
            bpy.context.view_layer.update()
            planta(ob, k)
    q = 6
    E.malla('nieve', [(-q, -q, suelo(-q)), (q, -q, suelo(-q)), (q, q, suelo(q)), (-q, q, suelo(q))], [[0, 1, 2, 3]], _mat('nieve', (.8, .82, .86), .9))
    E.luz(np.array((-2.6, -1.4, 2.0)), np.array((0, 0, .3)), 170, .7)
    E.ambiente((.5, .6, .8), .5)
    if plano == 'cara':
        camara(np.array((-.20, -1.75, .80)), np.array((.14, 0, .60)), 48)
    else:
        camara()
    E.render(sal, W, W * 9 // 16, 12, transparente=False)


if __name__ == '__main__':
    if sys.argv[1] == 'arcilla':
        arcilla(os.path.abspath(sys.argv[2]), plano=sys.argv[3] if len(sys.argv) > 3 else None)
    elif sys.argv[1] == 'render':
        W = int(sys.argv[2])
        monta(W, W * 9 // 16, os.path.abspath(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 32, sys.argv[5] if len(sys.argv) > 5 else None, sys.argv[6] if len(sys.argv) > 6 else 'tarde')
    elif sys.argv[1] == 'telas':
        ropa(sys.argv[2], sys.argv[3:] or ('anorak', 'pantalon'))
