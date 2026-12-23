"""repisa.py — 30 de julio de 1954, más de ocho mil metros. Walter Bonatti y Amir Mehdi pasan la noche al raso.

    python3 repisa.py arcilla SALIDA.png | render ANCHO SALIDA.exr [muestras] [cara|manos]

Interpretación, no retrato: ninguna de las dos caras sale de una fotografía.
"""
from schoening import *
from equipo import _bola, _cadera, _color, _hebras, _mat, _ojos, _pie, _tronco
import vestuario as VE

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

K = 'expression/units/caucasian/'
# dónde se sienta cada uno, en metros (mundo), y cuánto se vuelve hacia el otro
SITIO = dict(bonatti=(np.array((-.335, .03, 0)), 20), mehdi=(np.array((.285, 0, -.015)), -20))
MANOS = np.array((.035, -.400, .345))                    # donde se juntan las cuatro, en metros


def local(p, quien):
    """de la repisa a los ejes de cada cuerpo (dm, y arriba)"""
    q, g = SITIO[quien]
    a = np.radians(-g)
    d = np.asarray(p, float) - q
    return DM(np.array((d[0] * np.cos(a) - d[1] * np.sin(a), d[0] * np.sin(a) + d[1] * np.cos(a), d[2])))


def vira(d, quien):
    a = np.radians(-SITIO[quien][1])
    d = np.asarray(d, float)
    return DM(np.array((d[0] * np.cos(a) - d[1] * np.sin(a), d[0] * np.sin(a) + d[1] * np.cos(a), d[2])))


def bonatti():
    """24 años. Encogido, vuelto hacia Mehdi: le tiene las manos entre las suyas"""
    o = edad(26, 'caucasian', 'male', .70, .40, .55)
    o.update({'head/head-oval': .3, 'cheek/l-cheek-bones-incr': .4, 'cheek/r-cheek-bones-incr': .4, 'head/head-fat-decr': .4, 'chin/chin-width-incr': .3, 'nose/nose-scale-vert-incr': .2, 'nose/nose-hump-incr': .25})
    for l in ('left', 'right'):
        o.update({K + f'eye-{l}-slit': .20, K + f'eyebrows-{l}-down': .55, K + f'eyebrows-{l}-inner-up': .70, K + f'nose-{l}-elevation': .25})
    o.update({K + 'mouth-compression': .45, K + 'mouth-retraction': .25})
    c = Cuerpo(o)
    _cadera(c, -6, 0, 0)
    _tronco(c, (10, 12, 11), giro_=8, lado=-6, cuello=(4, 0), cabeza=(-2, 26, -9))
    _ojos(c, -14, 12)
    _pie(c, 'L', (.10, -3.35, 3.55), (.05, 1, .35), (.05, -.25, 1))
    _pie(c, 'R', (-.95, -3.45, 3.75), (-.35, 1, .25), (-.15, -.25, 1))
    V = lambda *d: vira(d, 'bonatti')
    c.apunta('clavicle.R', c.dir('clavicle.R') + np.array((0, .02, .35)))
    alcanza(c, 'R', local(MANOS + (-.095, -.045, .050), 'bonatti'), V(-.8, .1, -.8), V(1, .10, -.02), V(.05, .25, -1))       # por encima
    alcanza(c, 'L', local(MANOS + (-.055, .060, -.055), 'bonatti'), V(.3, .3, -1), V(1, -.35, .08), V(-.05, -.75, .75))      # por detrás y por debajo
    for l in 'LR':
        curva_dedos(c, l, {2: (34, 40, 22, 3), 3: (38, 44, 24, 0), 4: (42, 47, 26, -2), 5: (46, 50, 28, -5)})
        n = CU.normal_palma(c, l)
        c.apunta(f'finger1-1.{l}', c.dir(f'finger1-1.{l}') * .6 + c.dir(f'metacarpal1.{l}') * .8 + n * .4)
    return c.posa()


def mehdi():
    """41 años, hunza. La cabeza hundida, los ojos casi cerrados; deja que le sujeten las manos"""
    o = edad(43, 'caucasian', 'male', .66, .38, .55)
    o.update({'head/head-oval': .2, 'cheek/l-cheek-bones-incr': .55, 'cheek/r-cheek-bones-incr': .55, 'head/head-fat-decr': .55, 'nose/nose-scale-vert-incr': .45, 'nose/nose-hump-incr': .60, 'nose/nose-point-down': .25, 'chin/chin-width-incr': .2})
    for l in ('left', 'right'):
        o.update({K + f'eye-{l}-closure': .62, K + f'eyebrows-{l}-down': .95, K + f'eyebrows-{l}-inner-up': .60, K + f'nose-{l}-elevation': .40})
    o.update({K + 'mouth-compression': .30, K + 'mouth-retraction': .65, K + 'mouth-depression': .35})
    c = Cuerpo(o)
    _cadera(c, -4, 0, 0)
    _tronco(c, (12, 14, 12), giro_=-4, lado=5, cuello=(6, 4), cabeza=(4, -4, 11))
    _ojos(c, -20, -4)
    _pie(c, 'L', (.85, -3.45, 3.45), (.30, 1, .25), (.15, -.25, 1))
    _pie(c, 'R', (-.05, -3.35, 3.60), (-.05, 1, .35), (-.05, -.25, 1))
    V = lambda *d: vira(d, 'mehdi')
    alcanza(c, 'R', local(MANOS + (.055, .055, .000), 'mehdi'), V(-.35, .25, -1), V(-.80, -.60, .05), V(.55, -.55, -.45))
    alcanza(c, 'L', local(MANOS + (.095, -.035, -.010), 'mehdi'), V(.8, .2, -.8), V(-1, -.10, .05), V(-.10, .60, -.75))
    for l in 'LR':
        curva_dedos(c, l, {2: (54, 66, 36, 2), 3: (58, 70, 38, 0), 4: (60, 72, 38, -2), 5: (62, 72, 38, -4)})
        n = CU.normal_palma(c, l)
        c.apunta(f'finger1-1.{l}', c.dir(f'finger1-1.{l}') * .5 + c.dir(f'metacarpal1.{l}') * .7 + n * .5)
    return c.posa()


GENTE = dict(bonatti=bonatti, mehdi=mehdi)
CAM = dict(az=-13, alt=4, dist=5.4, lente=70)


def coloca(objs, quien):
    """lleva un cuerpo entero (todas sus mallas) a su sitio en la repisa"""
    from mathutils import Matrix
    p, g = SITIO[quien]
    T = Matrix.Translation(Vector_(p)) @ Matrix.Rotation(np.radians(g), 4, 'Z')
    for o in objs:
        o.matrix_world = T @ o.matrix_world


def Vector_(p):
    from mathutils import Vector
    return Vector([float(x) for x in p])


def a_mundo(p, quien):
    q, g = SITIO[quien]
    a = np.radians(g)
    p = np.asarray(p, float)
    return np.stack([p[..., 0] * np.cos(a) - p[..., 1] * np.sin(a), p[..., 0] * np.sin(a) + p[..., 1] * np.cos(a), p[..., 2]], -1) + q


def camara(**k):
    return E.camara(a=np.array((.35, -.15, .215)), **{**CAM, **k})


LABIO, ASIENTO, BANCO = -.68, -.268, .215                             # el borde de la repisa y su altura


def hielo(mat, n=520):
    """la repisa tallada: un escalón en el hielo, con la pared a la espalda y el vacío delante"""
    import cv2
    r = np.random.default_rng(1954)
    # perfil en el plano (y, z): de abajo a arriba
    pf = np.array([(-2.1, -3.4), (-1.12, -1.35), (-.94, -.95), (LABIO - .10, -.50), (LABIO - .025, ASIENTO - .05), (LABIO, ASIENTO), (LABIO + .10, ASIENTO + .005), (.28, ASIENTO + .02), (.40, ASIENTO + .10), (.50, .02), (.62, .20), (.78, .33), (1.15, .37), (4.0, -.2)])
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(pf, axis=0).T))]
    q = np.sort(np.r_[np.linspace(0, d[-1], n * 2 // 3), np.linspace(d[3], d[9], n // 2)])
    from scipy.interpolate import PchipInterpolator
    P = np.stack([PchipInterpolator(d, pf[:, k])(q) for k in (0, 1)], -1)
    x = np.linspace(-2.2, 3.0, n)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    N = np.stack([T[:, 1] * -1, T[:, 0]], -1)
    X_, Q_ = np.meshgrid(x, q)
    def ru(cx, cq):
        g = r.random((int(d[-1] / cq) + 6, int(5.2 / cx) + 6)).astype('f4')
        return cv2.remap(g, ((X_ + 2.2) / cx + 1).astype('f4'), (Q_ / cq + 1).astype('f4'), cv2.INTER_CUBIC) - .5
    h = .16 * ru(.9, .7) + .10 * ru(.33, .42) + .045 * ru(.10, .12) + .016 * ru(.035, .04)
    h -= .05 * np.clip(np.abs(2 * ru(.26, .8)) - .5, 0, 1)                      # las marcas del piolet con que la tallaron
    liso = np.exp(-((Q_ - d[5]) / .22) ** 2)
    h = h * (1 - .72 * liso)
    V = np.stack([X_, P[:, :1] + N[:, :1] * h, P[:, 1:] + N[:, 1:] * h], -1)
    # el banco donde se sientan, tallado en la misma pared
    from base import smooth
    b = BANCO * smooth(-.20, -.10, V[..., 1] + .05 * ru(.3, .3)) * smooth(.62, .30, V[..., 1]) * smooth(.66, .50, X_ + .10 * ru(.4, .3)) * smooth(-1.1, -.8, X_)
    V[..., 2] += np.where(P[:, 1:] < .06, b, 0)
    # los cuerpos hunden la nieve donde se sientan y donde pisan
    m, k = X_.shape
    i, j = np.meshgrid(np.arange(m - 1), np.arange(k - 1), indexing='ij')
    a = (i * k + j).ravel()
    o = E.malla('nieve', V.reshape(-1, 3), np.stack([a, a + 1, a + k + 1, a + k], 1).tolist(), mat)
    o.pass_index = 6


def monta(W, H, sal, muestras=32, plano=None):
    sc = E.nuevo(1)
    rng = np.random.default_rng(1954)
    pts, todas = {}, {}
    IDX = dict(piel=1, pelo=1, ropa=3, tocado=3, guantes=4)
    TRAJE = dict(bonatti=dict(col=(.150, .180, .225), pant=(.060, .068, .085), gorro=(.075, .085, .115), seed=2),
                 mehdi=dict(col=(.062, .072, .092), pant=(.050, .050, .056), gorro=(.120, .110, .098), seed=11))
    CARA = dict(bonatti=dict(arr=.65, base=(.45, .250, .172), negro_=(.040, .026, .018), ceja=1.9, arco=.30, ceno=.02, barba=.35, frio=.45),
                mehdi=dict(arr=1.10, base=(.335, .175, .108), negro_=(.018, .014, .012), ceja=2.1, arco=.25, ceno=.03, barba=.60, frio=.40))
    for q, f in GENTE.items():
        antes = set(bpy.data.objects)
        c = FI.con_memoria(f)
        s = Sastre(c, q)
        ob = {}
        t = TRAJE[q]
        cab = FI.cabeza_y_manos(c, E, ob, pelo=None, con_manos=False, canas=0, **CARA[q])
        ob['pelo'].append(barba(cab, c, 5200 if q == 'bonatti' else 8800, .030 if q == 'bonatti' else .062, CARA[q]['negro_'], 4 + len(q))[0])
        ropa_ = escalador(s, E, ob, t['col'], t['gorro'], False, None, t['seed'], paso=.62, hondo=.13, pant=t['pant'], guantes=(.085, .068, .052) if q == 'bonatti' else (.105, .098, .090), botas=(.075, .055, .042), sobra=.36)
        capucha_piel(c, ob['tocado'], ob['ropa'][0].data.materials[0], (.17, .13, .09) if q == 'bonatti' else (.10, .085, .07), .24, 7000, t['seed'], hondo=.27)
        VE.bufanda(c, ob['ropa'], _mat('bufanda' + q, (.085, .092, .110) if q == 'mehdi' else (.20, .205, .22), .95, sheen=.6, tejido=240), 1.7, .50, .13, t['seed'], .50, (.76, .88))
        # escarcha en barba, cejas y capucha
        r3 = cab['r']
        zo = [z for z in cab['Q'] if r3[z, 2].min() > .7 and ((np.abs(r3[z, 1] - 5.94) < .05).all() or ((r3[z, 1] < 5.32) & (r3[z, 1] > 4.75)).all() and not ((np.abs(r3[z, 0]) < .24) & (np.abs(r3[z, 1] - 5.155) < .07)).any())]
        cl = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
        n0 = len(ob['ropa'])
        escarcha(ob['ropa'], E.arbol([(M(cab['p'] + cab['n'] * .03), zo)]), cl, .13, 700, .00034, rng, (0, -1, .2), -.3)
        idh = ob['ropa'][n0:]
        for k, l in ob.items():
            for o in l:
                o.pass_index = IDX.get(k, 3)
        for o in ob['ropa']:
            if o.name.startswith('guantes'):
                o.pass_index = 4
        for o in idh:
            o.pass_index = 1
        bpy.context.view_layer.update()
        coloca([o for o in set(bpy.data.objects) - antes if o.parent is None], q)
        for n_, p_ in dict(cara=cl, ojo_d=M(c.pos('eye.R', True)), ojo_i=M(c.pos('eye.L', True)), boca=M(c.pos('oris04.L'))).items():
            pts[f'{q}_{n_}'] = a_mundo(p_, q)
    hielo(_mat('nieve', (.78, .83, .90), .7, sss=.15, tejido=55))
    # las dos botellas, clavadas en la nieve, con su atalaje
    ac = nevada(_mat('botella', (.20, .235, .28), .38, brillo=.75), .36, 26, .40)
    la = _mat('valvula', (.30, .24, .13), .35, brillo=.8)
    co = _mat('correa', (.085, .075, .060), .85)
    for i, (x, y, inc, gi) in enumerate(((.830, -.12, .10, -.06), (1.015, -.165, -.05, -.16))):
        pie, d = np.array((x, y, ASIENTO - .10)), np.array((inc, gi * -1.0 + .10, 1.0))
        d /= np.linalg.norm(d)
        t = [0, .02, .06, .40, .445, .475, .495, .52]
        tubo('botella', [pie + d * q for q in t], [.030, .058, .066, .066, .052, .026, .021, .021], ac, 32).pass_index = 5
        tubo('valvula', [pie + d * q for q in (.52, .55, .575, .58)], [.024, .024, .016, .004], la, 16).pass_index = 5
        lat = np.cross(d, (0, 1, 0))
        tubo('grifo', [pie + d * .553 - lat * .045, pie + d * .553 + lat * .055], .0095, la, 10).pass_index = 5
        for h in (.17, .33):
            an = np.linspace(0, 2 * np.pi, 49)[:-1]
            u_ = np.cross(d, lat)
            P = pie + d * h + .0685 * (np.cos(an)[:, None] * lat + np.sin(an)[:, None] * u_)
            V, F = barrido(P, elipse(.0025, .013, 8), np.tile(d, (48, 1)), cierra=True)
            E.malla('correa', V, F, co).pass_index = 5
        pts[f'botella{i}'] = pie + d * .30
    pts.update(manos=MANOS, labio0=np.array((.50, LABIO, ASIENTO)), labio1=np.array((1.35, LABIO, ASIENTO)))
    # la luna, alta y por detrás a la izquierda; la nieve devuelve un azul casi negro. Ninguna otra luz
    ce = np.array((0, -.2, .5))
    E.luz(ce + (-1.6, -1.35, 1.75), ce + (.05, 0, .05), 80, .30, (.80, .89, 1.0))
    E.luz(ce + (.75, -1.9, .55), ce + (.05, 0, .1), 13, .5, (.72, .84, 1.0))
    E.luz(ce + (1.6, 1.0, 1.5), ce + (.1, 0, 0), 46, .5, (.55, .70, 1.0))
    E.luz(ce + (.3, -1.8, -1.2), ce, 5, 1.8, (.55, .70, 1.0))
    E.ambiente((.26, .36, .62), .11)
    cam = camara()
    if plano:
        a = (pts['mehdi_cara'] * .5 + pts['bonatti_cara'] * .5) if plano == 'cara' else MANOS
        d = np.array(cam.location) - a
        E.mira(cam, a + d * .5, a)
        cam.data.lens = 85
    np.savez(sal.replace('.exr', '.npz'), **FI.puntos_en_cuadro(sc, cam, pts))
    pases(sal, W, H, muestras)


def arcilla(sal, W=960):
    vs = []
    for i, az in enumerate((2, -22)):
        E.nuevo(1)
        for k, f in GENTE.items():
            c = FI.con_memoria(f)
            ids, G = E.recorta(c.V, [c.F[q] for q in c.caras('body')])
            o = E.malla(k, M(c.V[ids]), G, _mat('barro' + k, (.55, .50, .46) if k == 'bonatti' else (.40, .46, .58), .8), sub=1)
            coloca([o], k)
            if i == 0:
                print(k, 'manos', a_mundo(M(c.pos('finger3-1.L')), k).round(3), a_mundo(M(c.pos('finger3-1.R')), k).round(3), 'cara', a_mundo(M(c.pos('head')), k).round(3), 'culo', M(c.V[ids])[:, 2].min().round(2))
        E.luz(np.array((-1.2, -2.0, 1.8)), np.array((0, 0, .4)), 110, .8)
        E.ambiente((.5, .6, .8), .5)
        camara(az=az)
        E.render(sal.replace('.png', f'_{i}.png'), W, W * 9 // 16, 12, transparente=False)


if __name__ == '__main__':
    if sys.argv[1] == 'arcilla':
        arcilla(os.path.abspath(sys.argv[2]))
    elif sys.argv[1] == 'render':
        W = int(sys.argv[2])
        monta(W, W * 9 // 16, os.path.abspath(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 32, sys.argv[5] if len(sys.argv) > 5 else None)
