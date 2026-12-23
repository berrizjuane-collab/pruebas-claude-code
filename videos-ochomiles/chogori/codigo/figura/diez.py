"""diez.py — 16 de enero de 2021, 16:58. Diez personas y ninguna primera.

    python3 diez.py arcilla SALIDA.png
    python3 diez.py render ANCHO SALIDA.exr [muestras]             los diez, hombro con hombro, vistos desde la cima
    python3 diez.py lejos ANCHO SALIDA.exr [muestras]              los mismos, pequeños, en la arista: unos esperan y otros llegan

Nadie es nadie en concreto: caras tapadas por gafas, máscaras y hielo, como en cualquier foto de invierno a esa altura.
"""
from schoening import *
from equipo import _bola, _cadera, _color, _hebras, _mat, _ojos, _pie, _tronco

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from base import smooth

K = 'expression/units/caucasian/'
# cada uno: (edad, músculo, peso, alto, tronco (inclinación, giro, lado), cabeza (asentir, girar, ladear), pie que va delante, color del traje, pantalón, gorro, capucha, cara)
G = [dict(e=34, m=.62, t=(9, 10, 3), h=(-3, 12, 5), paso='L', col=(.62, .20, .045), pant=(.050, .052, .060), gorro=None, cap=True, cara='gafas'),
     dict(e=38, m=.60, t=(13, 6, -2), h=(4, 4, -6), paso='R', col=(.055, .080, .150), pant=(.045, .055, .090), gorro=(.46, .10, .05), cap=False, cara='gafas'),
     dict(e=31, m=.70, t=(7, -4, 2), h=(-6, -8, 3), paso='L', col=(.70, .43, .06), pant=(.055, .055, .060), gorro=None, cap=True, cara='mascara'),
     dict(e=29, m=.55, t=(15, 3, 4), h=(6, 10, 8), paso='R', col=(.42, .055, .045), pant=(.42, .055, .045), gorro=None, cap=True, cara='gafas'),
     dict(e=36, m=.66, t=(8, 5, -1), h=(-5, 3, -3), paso='L', col=(.050, .055, .070), pant=(.045, .048, .055), gorro=(.60, .44, .12), cap=False, cara='abierta'),
     dict(e=33, m=.60, t=(11, -5, -3), h=(-2, -6, -5), paso='R', col=(.66, .27, .05), pant=(.050, .055, .065), gorro=None, cap=True, cara='mascara'),
     dict(e=41, m=.58, t=(12, -3, 2), h=(1, -4, 6), paso='L', col=(.060, .115, .165), pant=(.050, .080, .115), gorro=None, cap=True, cara='abierta'),
     dict(e=30, m=.68, t=(9, -7, -4), h=(-4, -12, -4), paso='R', col=(.68, .40, .06), pant=(.060, .056, .052), gorro=(.10, .12, .18), cap=False, cara='gafas'),
     dict(e=35, m=.55, t=(14, -8, 3), h=(5, -9, 5), paso='L', col=(.45, .065, .045), pant=(.050, .050, .058), gorro=None, cap=True, cara='mascara'),
     dict(e=32, m=.64, t=(10, -10, -3), h=(-3, -14, -6), paso='R', col=(.055, .070, .105), pant=(.050, .058, .080), gorro=None, cap=True, cara='gafas')]
PASO = .455                                              # de hombro a hombro, en metros
SUBE = .52                                              # la pendiente por la que llegan


def persona(i):
    """uno de los diez: sube el último paso con los brazos sobre los hombros de los de al lado"""
    g = G[i]
    r = np.random.default_rng(100 + i)
    o = edad(g['e'], 'asian', 'male', g['m'], .42, .42 + .16 * r.random())
    for k in list(o):
        if 'asian' in k:
            o[k.replace('asian', 'caucasian')] = o.get(k.replace('asian', 'caucasian'), 0) + o[k] * .35
            o[k] *= .65
    o.update({'cheek/l-cheek-bones-incr': .5, 'cheek/r-cheek-bones-incr': .5, 'head/head-fat-decr': .3})
    for l in ('left', 'right'):
        o.update({K + f'eye-{l}-slit': .25, K + f'nose-{l}-elevation': .25})
    o.update({K + 'mouth-corner-puller': 1.05, K + 'mouth-open': .02, K + 'mouth-parling': .34, K + 'mouth-elevation': .30})
    c = Cuerpo(o)
    inc, gi, la = g['t']
    _cadera(c, inc * .8, gi * .4, la * .4)
    _tronco(c, (inc * .5, inc * .5, inc * .4), giro_=gi * .6, lado=la, cuello=(-inc * .5, -inc * .4), cabeza=(-inc * .6 + g['h'][0], g['h'][1], g['h'][2]))
    _ojos(c, 2, 0)
    a, b = ('L', 'R') if g['paso'] == 'L' else ('R', 'L')
    sg = {'L': 1, 'R': -1}
    _pie(c, a, (sg[a] * .32, -6.75, 2.35), (sg[a] * .10, .1, 1), (sg[a] * .18, .22, 1))                                 # el pie que ya está arriba
    _pie(c, b, (sg[b] * .40, -7.75, -1.3), (sg[b] * .06, 0, 1), (sg[b] * .15, -.22, 1))
    # los brazos por detrás de los vecinos: la mano cae sobre el hombro de al lado
    for l in 'LR':
        s = sg[l]
        fin = (i == 0 and l == 'R') or (i == 9 and l == 'L')
        h = c.pos(f'upperarm01.{l}')
        if fin:                                                                 # los de los extremos: el piolet
            alcanza(c, l, h + np.array((s * .95, -4.1, 1.5)), (s, -.2, -1), (s * .05, -1, .30), (-s, 0, .2))
            curva_dedos(c, l, PUNO)
        else:
            if l == 'L' and i % 3 != 1 or l == 'R' and i % 3 == 1:              # por encima: la mano cae en el hombro del otro
                c.apunta(f'clavicle.{l}', c.dir(f'clavicle.{l}') + np.array((0, .30, -.20)))
                h = c.pos(f'upperarm01.{l}')
                alcanza(c, l, h + np.array((s * 4.25, .35 + .3 * r.random(), -.35)), (s * .1, -.35, -1), (s * .35, -.55, .85), (-s * .3, -1, -.3))
            elif i in (2, 5, 8):                                                # por delante: la palma en el pecho del compañero
                alcanza(c, l, h + np.array((s * 1.5, -1.9 + .4 * r.random(), 3.1)), (s * .3, -1, -.1), (s * .75, .65, .15), (0, 0, -1))
            else:                                                               # o en el propio, donde uno se busca el corazón
                alcanza(c, l, h + np.array((-s * (.6 + .5 * r.random()), -2.5 + .7 * r.random(), 2.95)), (s * .75, -.75, -.1), (-s * .85, .50, .12), (0, 0, -1))
            curva_dedos(c, l, {2: (26, 34, 18, 3), 3: (28, 36, 20, 0), 4: (30, 38, 22, -2), 5: (32, 40, 22, -4)})
    return c.posa()


def quieto(i):
    """los mismos, esperando o llegando: para la arista, de lejos. 0–5 esperan, 6–9 suben"""
    g = G[i]
    c = Cuerpo(edad(g['e'], 'asian', 'male', g['m'], .42, .5))
    r = np.random.default_rng(300 + i)
    sg = {'L': 1, 'R': -1}
    if i < 6:
        inc = 6 + 16 * r.random()
        _cadera(c, inc, 0, 0)
        _tronco(c, (inc * .5, inc * .5, inc * .4), giro_=r.normal(0, 8), cuello=(-3, -3), cabeza=(-6 + r.normal(0, 7), r.normal(0, 18), r.normal(0, 4)))
        _pie(c, 'L', (.70, -7.8, .8), (.1, 0, 1), (.2, -.1, 1))
        _pie(c, 'R', (-.70, -7.85, -.8), (-.1, 0, 1), (-.25, -.1, 1))
        l = 'LR'[i % 2]
        s = sg[l]
        h = c.pos(f'upperarm01.{l}')
        alcanza(c, l, h + np.array((s * .55, -3.5, 2.5)), (s, -.4, -.8), (-s * .1, -.9, .4), (-s, 0, .3))
        curva_dedos(c, l, PUNO)
        m = 'RL'[i % 2]
        h = c.pos(f'upperarm01.{m}')
        alcanza(c, m, h + np.array((-s * .75, -4.4, .8)), (-s, 0, -1), (0, -1, .2), (s, 0, 0))
    else:
        inc = 20 + 8 * r.random()
        _cadera(c, inc, 0, 0)
        _tronco(c, (inc * .5, inc * .5, inc * .3), giro_=r.normal(0, 8), cuello=(-9, -8), cabeza=(-inc * .6, r.normal(0, 8), 0))
        a, b = ('L', 'R') if i % 2 else ('R', 'L')
        _pie(c, a, (sg[a] * .5, -5.6, 2.9), (sg[a] * .1, .2, 1), (0, 0, 1))
        _pie(c, b, (sg[b] * .5, -7.7, -2.0), (0, 0, 1), (0, -.5, 1))
        for l in 'LR':
            s = sg[l]
            h = c.pos(f'upperarm01.{l}')
            alcanza(c, l, h + (np.array((s * .45, -2.7, 3.2)) if l == a else np.array((s * .7, -4.0, 1.9))), (s, -.6, -.6), (0, -.5, 1), (-s, -.3, 0))
            curva_dedos(c, l, PUNO)
    return c.posa()


def sitio(i):
    """en metros: la fila se curva un poco, y nadie va delante"""
    x = (i - 4.5) * PASO
    r = np.random.default_rng(40 + i)
    y = .075 * (x / 2.5) ** 2 + .035 * r.normal()
    return np.array((x, y, 0)), 3.5 * x


CAM = dict(az=0, alt=3, dist=6.6, lente=50)


def camara(**k):
    return E.camara(a=np.array((0, 0, .42)), **{**CAM, **k})


def planta(objs, p, g):
    from mathutils import Matrix, Vector
    T = Matrix.Translation(Vector([float(x) for x in p])) @ Matrix.Rotation(np.radians(g), 4, 'Z')
    for o in objs:
        o.matrix_world = T @ o.matrix_world


def viste(c, i, ob, detalle=2):
    """mono de plumas, botas dobles, guantes; y la cara como se lleva a ese frío"""
    g = G[i]
    s = Sastre(c, f'diez{i}')
    if g['cara'] == 'abierta' or g['cara'] == 'gafas' or detalle > 1:
        FI.cabeza_y_manos(c, E, ob, arr=.8, base=(.335, .180, .112), pelo=None, con_manos=False, negro_=(.018, .014, .012), ceja=1.5, arco=.5, barba=.30, frio=.50, canas=0)
    t = escalador(s, E, ob, g['col'], g['gorro'], False, None, 7 * i + 1, paso=.60, hondo=.15, pant=g['pant'], guantes=(.030, .030, .035) if i % 3 else (.16, .10, .03), botas=(.075, .070, .060) if i % 2 else (.20, .13, .03), sobra=.35, arnes=(.030, .032, .038))
    cb = VE.Cabeza(c)
    if g['cap']:
        capucha_piel(c, ob['tocado'], ob['ropa'][0].data.materials[0], (.24, .19, .13), .20, 2600 if i % 2 else 0, i + 2, (.10, -.15, .10), hondo=.26)
        if not g['gorro']:
            r_, v_, G_ = VE.de_cabeza(c, lambda q: (q[:, 1] > np.where(q[:, 2] > .85, 6.12, np.where(q[:, 2] > .45, 5.90, 5.45))).all(), .10, 1, 6)
            ob['tocado'].append(E.malla('gorro', M(v_), G_, _mat('gorro', (.035, .038, .048), .95, sheen=.6), sub=1))
    y = cb.o[1]
    vid = [(.020, .030, .055), (.10, .035, .012), (.05, .045, .015)][i % 3]
    if g['cara'] == 'abierta':
        VE.gafas_nieve(cb, ob['tocado'], y + .62, .16, .17, (.04, .04, .045), vid, (.05, .05, .06), .27)
    else:
        VE.gafas_nieve(cb, ob['tocado'], y + .02, .10, .17, (.04, .04, .045), vid, (.05, .05, .06), .29)
    if g['cara'] == 'mascara':
        def tapa(q):
            x, y_, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
            return ((y_ < 5.62) & (y_ > 3.95)).all()
        r_, v_, G_ = VE.de_cabeza(c, tapa, lambda q: .10 + .05 * np.exp(-((q[:, 0] / .4) ** 2 + ((q[:, 1] - 5.25) / .3) ** 2)), 2, 10)
        v_ = v_ + E.normales(v_, G_) * (.018 * np.sin(9 * r_[:, 1] + 3 * r_[:, 0] + i))[:, None]
        ob['tocado'].append(E.malla('braga', M(v_), G_, nevada(tejer(_mat('braga', (.055, .060, .075), .92, sheen=.4), 160, .5, .0012), .30, 60, .25), sub=1))
    else:
        VE.bufanda(c, ob['ropa'], _mat('bufanda', (.07, .075, .09), .95, sheen=.5), 1.4, .42, .11, i, .52, (.74, .86))
    return t


def coloca(antes, p, g):
    planta([o for o in set(bpy.data.objects) - antes if o.parent is None], p, g)


def nieve_cima(mat, z=lambda x, y: 0 * x, lado=(9, 7), n=420, seed=8, y0=-3.0):
    import cv2
    r = np.random.default_rng(seed)
    x, y = np.meshgrid(np.linspace(-lado[0], lado[0], n), np.linspace(y0, y0 + lado[1], n))
    def ru(c):
        g = r.random((int(lado[1] / c) + 6, int(2 * lado[0] / c) + 6)).astype('f4')
        return cv2.remap(g, ((x + lado[0]) / c + 1).astype('f4'), ((y - y0) / c + 1).astype('f4'), cv2.INTER_CUBIC) - .5
    h = z(x, y) + .16 * ru(1.4) + .07 * ru(.45) + .03 * ru(.15) + .010 * ru(.05)
    k = np.arange(n - 1)
    i, j = np.meshgrid(k, k, indexing='ij')
    a = (i * n + j).ravel()
    o = E.malla('nieve', np.stack([x, y, h], -1).reshape(-1, 3), np.stack([a, a + 1, a + n + 1, a + n], 1).tolist(), mat)
    o.pass_index = 6
    return o


def monta(W, H, sal, muestras=32):
    sc = E.nuevo(1)
    pts = {}
    for i in range(10):
        antes = set(bpy.data.objects)
        c = persona(i)
        ob = {}
        viste(c, i, ob)
        for k, l in ob.items():
            for o in l:
                o.pass_index = 1 if k in ('piel', 'pelo') else 4 if o.name.startswith('guantes') else 3
        if i in (0, 9):
            l = 'R' if i == 0 else 'L'
            pi = []
            VE.piolet(pi, M(puno(c, l)[0]) + np.array((0, 0, .02)), (0, -.12, -1), .72, (1, 0, 0), 'metal')
            for o in pi:
                o.pass_index = 5
        bpy.context.view_layer.update()
        p, g = sitio(i)
        coloca(antes, p, g)
        cara = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
        a = np.radians(g)
        pts[f'cara{i}'] = np.array((cara[0] * np.cos(a) - cara[1] * np.sin(a), cara[0] * np.sin(a) + cara[1] * np.cos(a), cara[2])) + p
        print('persona', i, flush=True)
    nieve_cima(_mat('nieve', (.84, .86, .90), .7, sss=.15, tejido=55), lambda x, y: -.72 + .56 * smooth(.25, -1.45, y) - .5 * np.clip(y - .25, 0, 9) - .012 * x * x)
    ce = np.array((0, 0, .5))
    # el sol, a dos dedos del horizonte, por la izquierda: 16:58
    L = bpy.data.lights.new('sol', 'SUN')
    L.energy, L.color, L.angle = 4.6, (1.0, .60, .28), .012
    o = bpy.data.objects.new('sol', L)
    bpy.context.scene.collection.objects.link(o)
    E.mira(o, np.array((-4.0, -2.3, 1.15)), np.array((0, 0, 0)))
    E.luz(ce + (3.5, -3.5, 2.0), ce, 60, 3.0, (.50, .64, 1.0))
    E.ambiente((.36, .46, .74), .42)
    cam = camara()
    np.savez(sal.replace('.exr', '.npz'), **FI.puntos_en_cuadro(sc, cam, pts))
    pases(sal, W, H, muestras)


# ---- de lejos: la arista a diez metros de la cima
ARISTA = [(-1.10, 1.15), (-.35, .75), (.30, 1.35), (.95, .95), (1.65, 1.45), (2.30, 1.00), (-4.1, -1.35), (-5.6, -2.35), (-7.2, -3.55), (-8.9, -4.9)]


def monta_lejos(W, H, sal, muestras=24):
    """vistos de perfil contra el cielo: seis quietos arriba, cuatro que llegan"""
    sc = E.nuevo(1)
    pts = {}
    r = np.random.default_rng(16)
    sube = lambda x: np.where(x < -1.6, .34 * (x + 1.6), .05 * (x + 1.6)) - .012 * np.clip(-x - 1.6, 0, 99) ** 1.5 + .055 * np.clip(x - 2.75, 0, 9) ** 1.8
    for i in range(10):
        antes = set(bpy.data.objects)
        c = quieto(i)
        ob = {}
        viste(c, i, ob, 1)
        for k, l in ob.items():
            for o in l:
                o.pass_index = 1 if k in ('piel', 'pelo') else 3
        l = 'LR'[i % 2]
        pi = []
        VE.piolet(pi, M(puno(c, l)[0]) + np.array((0, 0, .02)), (0, -.10, -1), .75, (1, 0, 0), 'metal')
        for o in pi:
            o.pass_index = 5
        bpy.context.view_layer.update()
        x, y = ARISTA[i]
        y = r.normal(0, .15)
        # los que esperan miran hacia los que llegan (−x); los que llegan, hacia arriba (+x). El cuerpo mira a −y
        g = (-90 + r.normal(0, 24)) if i < 6 else (90 + r.normal(0, 9))
        pies = M(c.V)[:, 2].min()
        z = float(sube(np.array(x))) - pies - .05
        coloca(antes, np.array((x, y, z)), g)
        pts[f'p{i}'] = np.array((x, y, z + .55))
        print('persona', i, flush=True)
    nieve_cima(_mat('nieve', (.84, .86, .90), .7, sss=.15, tejido=55), lambda x, y: sube(x) - .75 * np.clip(np.abs(y) - .5, 0, 9) ** 1.1, (14, 7), 700, 9, -3.5)
    L = bpy.data.lights.new('sol', 'SUN')
    L.energy, L.color, L.angle = 4.4, (1.0, .60, .30), .012
    o = bpy.data.objects.new('sol', L)
    bpy.context.scene.collection.objects.link(o)
    E.mira(o, np.array((-4.0, -1.2, 1.0)), np.array((0, 0, 0)))
    E.ambiente((.34, .44, .74), .40)
    cam = E.camara(a=np.array((-2.75, 0, 1.0)), az=0, alt=-2, dist=17.5, lente=46)
    pts['cima'] = np.array((3.0, 0, .3))
    np.savez(sal.replace('.exr', '.npz'), **FI.puntos_en_cuadro(sc, cam, pts))
    pases(sal, W, H, muestras)


def arcilla(sal, W=960):
    E.nuevo(1)
    for i in range(10):
        c = FI.con_memoria(persona) if False else persona(i)
        ids, H_ = E.recorta(c.V, [c.F[q] for q in c.caras('body')])
        o = E.malla(f'p{i}', M(c.V[ids]), H_, _mat(f'b{i}', tuple(np.clip(np.array(G[i]['col']) * 1.0 + .15, 0, 1)), .8), sub=1)
        planta([o], *sitio(i))
        if i == 0:
            print('hombro', M(c.pos('upperarm01.L')).round(2), 'pies', M(c.V[ids])[:, 2].min().round(2), 'mano', M(c.pos('wrist.L')).round(2))
    E.luz(np.array((-2.2, -3.0, 1.0)), np.array((0, 0, .4)), 330, .8)
    E.ambiente((.5, .6, .8), .5)
    camara()
    E.render(sal, W, W * 9 // 16, 12, transparente=False)


if __name__ == '__main__':
    if sys.argv[1] == 'arcilla':
        arcilla(os.path.abspath(sys.argv[2]))
    elif sys.argv[1] in ('render', 'lejos'):
        W = int(sys.argv[2])
        dict(render=monta, lejos=monta_lejos)[sys.argv[1]](W, W * 9 // 16, os.path.abspath(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 32)
