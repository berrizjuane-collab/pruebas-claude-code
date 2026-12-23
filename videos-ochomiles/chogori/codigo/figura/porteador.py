"""porteador.py — un porteador baltí con la carga a la espalda, muy de cerca. Mira hacia arriba, no hacia nosotros.

    python3 porteador.py arcilla SALIDA.png | telas | render ANCHO SALIDA.exr [muestras] [cara|manos]

No es nadie en concreto: la web no da un nombre para él, y tampoco se le inventa.
"""
from schoening import *
from equipo import _bola, _cadera, _color, _hebras, _mat, _ojos, _pie, _tronco


def cuerpo():
    o = edad(56, 'asian', 'male', .68, .34, .45)
    for k in list(o):
        if 'asian' in k:                                                        # rasgos de Baltistán: entre el Tíbet y Asia Central
            o[k.replace('asian', 'caucasian')] = o.get(k.replace('asian', 'caucasian'), 0) + o[k] * .62
            o[k] *= .38
    K = 'expression/units/caucasian/'
    o.update({'head/head-oval': .25, 'cheek/l-cheek-bones-incr': .75, 'cheek/r-cheek-bones-incr': .75, 'head/head-fat-decr': .60, 'nose/nose-hump-incr': .55, 'nose/nose-scale-vert-incr': .45, 'nose/nose-width2-decr': .25, 'chin/chin-width-incr': .35, 'chin/chin-height-incr': .20,
              'chin/chin-prominent-incr': .15})
    # entorna los ojos hacia la luz de arriba; la boca entreabierta, porque sube cargado
    for l in ('left', 'right'):
        o.update({K + f'eye-{l}-slit': .16, K + f'eye-{l}-opened-up': .10, K + f'eyebrows-{l}-down': .75, K + f'eyebrows-{l}-inner-up': .25, K + f'nose-{l}-elevation': .30})
    o.update({K + 'mouth-parling': .16, K + 'mouth-open': .03, K + 'mouth-depression': .25})
    c = Cuerpo(o)
    _cadera(c, 14, 0, 0)
    _tronco(c, (8, 9, 8), giro_=-4, lado=2, cuello=(-12, -14), cabeza=(-26, 9, 3))
    _ojos(c, 9, 3)
    _pie(c, 'L', (.45, -7.6, 2.0), (.05, -.05, 1), (.05, -.25, 1))
    _pie(c, 'R', (-.45, -7.7, -1.6), (-.05, -.05, 1), (-.05, -.35, 1))
    # las dos manos tiran de la cuerda a la altura del pecho, una más alta que la otra
    p = c.pos('spine01')
    R = c.R['spine01']
    alcanza(c, 'L', p + R @ np.array((1.10, 1.05, 2.75)), (1, -1, -.1), (-.62, .68, .12), (-.35, -.15, -1))
    alcanza(c, 'R', p + R @ np.array((-1.05, 1.85, 2.60)), (-1, -1, -.1), (.55, .76, .12), (.35, -.15, -1))
    for l in 'LR':
        curva_dedos(c, l, {2: (66, 80, 44, 2), 3: (68, 84, 46, 0), 4: (71, 84, 46, -1), 5: (74, 84, 46, -3)})
        n = CU.normal_palma(c, l)
        c.apunta(f'finger1-1.{l}', c.dir(f'finger1-1.{l}') * .5 + c.dir(f'metacarpal1.{l}') * .7 + n * .55)
        c.apunta(f'finger1-2.{l}', c.dir(f'finger1-2.{l}') * .4 + c.dir(f'metacarpal1.{l}') * .5 + n * .8)
    return c.posa()


CAM = dict(az=-28, alt=-9, dist=1.52, lente=62)


def camara(c, **k):
    cara = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
    return E.camara(a=cara + np.array((-.165, 0, -.095)), **{**CAM, **k})


def ropa():
    """la túnica de lana casera, ancha, cruzada por el peso"""
    c = FI.con_memoria(cuerpo)
    s = Sastre(c, 'porteador')
    def sobra(r):
        t, _ = brazo(r)
        return np.where(es_brazo(r), .34 + .14 * np.clip(t - .3, 0, 1.5), .40 + .12 * np.clip(1.5 - r[:, 1], 0, 2))
    def peso(r):
        t, _ = brazo(r)
        b = es_brazo(r)
        return np.maximum.reduce([np.clip((r[:, 1] - 3.95) / .35, 0, 1) * (~b), b * np.clip((t - 1.80) / .10, 0, 1) * .7])
    p = s.corte(VE.torso_y_brazos(-1.2, 4.62, .05), sobra, 2)
    v = s.cose('tunica', p, peso, n=64, masa=.34, tension=14, flexion=.30, holgura=.09, dist=.0045, calidad=5)
    return c, s, dict(tunica=(v, p[0], p[2]))


def barba_cana(cab, c, n=7600, seed=5):
    """barba corta y desigual, negra con canas; más larga en el mentón"""
    p, r, nn = cab['p'], cab['r'], cab['n']
    x, y, z = np.abs(r[:, 0]), r[:, 1], r[:, 2]
    m = np.clip((5.36 + .62 * np.clip(x - .34, 0, 1) - y) / .12, 0, 1) * np.clip((y - 4.62) / .12, 0, 1) * (z > .34) * (x < .80)
    m = np.maximum(m, np.exp(-(((y - 5.270) / .040) ** 2 + (x / .25) ** 4)) * (z > 1.22) * .75)
    m *= 1 - np.exp(-((x / .215) ** 2 + ((y - 5.155) / .062) ** 2) ** 2) * (z > 1.2)
    g = np.random.default_rng(seed)
    i = g.choice(len(p), n, p=m / m.sum())
    R = c.R['head']
    H = {0: [], 1: []}
    for k in i:
        q = p[k] + g.normal(0, .011, 3)
        q = q - nn[k] * ((q - p[k]) @ nn[k])
        ment = np.exp(-((r[k, 0] / .30) ** 2 + ((r[k, 1] - 4.88) / .20) ** 2))
        d = R @ np.array((np.sign(r[k, 0]) * .18, -1.0, .15)) + g.normal(0, .26, 3) + nn[k] * .42
        d /= np.linalg.norm(d)
        L = (.055 + .19 * ment) * g.uniform(.6, 1.4)
        ca = g.random() < .22 + .30 * ment
        H[int(ca)].append(M(np.array([q, q + d * L * .5 + nn[k] * L * .10, q + d * L + R @ np.array((0, -.02 * (1 + 4 * ment), 0))])))
    return [_hebras('barba', H[0], .00021, _mat('barba', (.022, .017, .015), .42, brillo=.4)), _hebras('canas', H[1], .00021, _mat('cana', (.34, .33, .33), .45, brillo=.3))]


def monta(W, H, sal, muestras=32, plano=None):
    from scipy.interpolate import splev, splprep
    from mathutils import Vector
    c, s, tela = ropa()
    sc = E.nuevo(1)
    rng = np.random.default_rng(2)
    ob = {}
    idx = lambda l, k: [setattr(o, 'pass_index', k) for o in l]
    cab = FI.cabeza_y_manos(c, E, ob, arr=1.25, base=(.345, .180, .112), manos=(.300, .152, .092), pelo=None, negro_=(.020, .015, .013), ceja=1.25, arco=.75, ceno=.010, barba=.35, frio=.32, canas=0)
    ob['pelo'] += barba_cana(cab, c)
    # el pelo que asoma por la nuca y la sien
    p, r, nn = cab['p'], cab['r'], cab['n']
    x, y, z = np.abs(r[:, 0]), r[:, 1], r[:, 2]
    m = np.clip((y - 5.40 - .45 * np.clip(z + .1, 0, 1)) / .10, 0, 1) * np.clip((6.5 - y) / .1, 0, 1) * ((z < .30) | ((y > 5.90) & (z < .72))) * ((x < .72) | (y > 5.95) | (z < -.05))
    H_ = []
    for k in rng.choice(len(p), 3600, p=m / m.sum()):
        d = c.R['head'] @ np.array((0, -.85, -.45 if r[k, 2] > -.2 else -.1)) + rng.normal(0, .16, 3)
        d -= nn[k] * (d @ nn[k]) * .85
        d /= np.linalg.norm(d)
        L = .20 * rng.uniform(.6, 1.3)
        H_.append(M(np.array([p[k] + nn[k] * L * a * (1 - a) * .6 + d * L * a for a in (0, .3, .6, 1)])))
    ob['pelo'].append(_hebras('cabello', H_, .00022, _mat('cabello', (.024, .018, .016), .40, brillo=.45)))
    idx(ob['piel'] + ob['pelo'], 1)
    # la túnica de lana sin teñir, tejida a mano
    o = ob['ropa'] = []
    lana = tejer(_mat('tunica', (.175, .160, .140), .95, sheen=.6), 210, .45, .0011)
    v, rr, G = tela['tunica']
    t = E.malla('tunica', v, G, lana, sub=2)
    t.modifiers.new('g', 'SOLIDIFY').thickness = .005
    o.append(t)
    vd = DM(v)
    cuello_alto(c, vd, rr, G, o, lana, .46, .16, .08, .50, 3)
    VE.bufanda(c, o, tejer(_mat('chal', (.105, .110, .125), .95, sheen=.7), 170, .5, .0014), 1.7, .52, .13, 8, .62, (.76, .88))
    cha = o[-1]
    # el gorro de lana de Baltistán: blando, con el borde enrollado
    gor = tejer(_mat('gorro', (.215, .200, .175), .97, sheen=.7), 170, .5, .0014)
    rg, vg, Gg = VE.de_cabeza(c, lambda q: (q[:, 1] > np.where(q[:, 2] > .80, 6.12, np.where(q[:, 2] > .30, 6.02, 5.80))).all(), lambda q: .15 + .16 * np.clip((q[:, 1] - 6.45) / .3, 0, 1), 2, 8)
    ng = E.normales(vg, Gg)
    an = np.arctan2(rg[:, 0], rg[:, 2] - .35)
    vg = vg + ng * (.022 * np.sin(4 * an + 5 * rg[:, 1]) + .014 * np.sin(9 * an - 7 * rg[:, 1]))[:, None]
    ib = VE.borde(vg, Gg)
    ig = E.suaviza(vg[ib], [[i, (i + 1) % len(ib)] for i in range(len(ib))], 24)
    n = len(ig)
    q = np.linspace(0, 2 * np.pi, n)
    Vh, Fh = barrido(ig + (c.R['head'] @ Y) * .06, lambda s_: elipse(.115 + .016 * np.sin(23 * s_), .135 + .018 * np.sin(17 * s_ + 1), 16), np.tile(c.R['head'] @ Y, (n, 1)), cierra=True)
    ob['gorro'] = [E.malla('rollo', M(Vh), Fh, gor, sub=1), E.malla('gorro', M(vg), Gg, gor, sub=1)]
    ob['gorro'][1].modifiers.new('g', 'SOLIDIFY').thickness = .006
    idx(o + ob['gorro'], 3)
    # la carga: un cajón de madera, un petate de lona y una estera enrollada, por encima de los hombros
    R = c.R['spine02']
    ej = [M(R[:, k] * 10) for k in range(3)]
    ca = ob['carga'] = []
    ce = M(c.pos('spine02')) - ej[2] * .30 + ej[1] * .06
    mad = tejer(_mat('madera', (.115, .082, .056), .8), 26, .6, .003)
    ca.append(VE.caja('cajon', ce - ej[1] * .02, ej, (.225, .200, .145), mad, 1, .012))
    for h in (-.13, .02, .15):
        ca.append(VE.caja('listón', ce + ej[1] * h + ej[2] * .150, ej, (.232, .022, .012), _mat('liston', (.085, .060, .042), .8), 1, .02))
    lon = nevada(tejer(_mat('petate', (.105, .118, .110), .9, sheen=.2), 160, .5, .0015), .24, 30, .25)
    ca.append(VE.caja('petate', ce + ej[1] * .285 + ej[2] * .02, ej, (.255, .105, .150), lon, 2, .13))
    est = tejer(_mat('estera', (.150, .138, .118), .95), 120, .7, .0018)
    P = ce + ej[1] * .44 + ej[2] * .01 + np.outer(np.linspace(-.30, .30, 24), ej[0]) + np.outer(.012 * np.sin(np.linspace(0, 7, 24)), ej[1])
    V, F = barrido(P, lambda s_: elipse(.080 * (1 + .05 * np.sin(20 * s_)), .075, 22), np.tile(ej[1], (24, 1)))
    ca.append(E.malla('estera', V, F, est, sub=1))
    idx(ca, 7)
    # la cuerda: sale de la carga, pasa por encima de cada hombro, baja al puño y sigue
    na = _mat('cuerda', (.640, .095, .026), .62, sheen=.2)
    bpy.context.view_layer.update()
    Ap = E.arbol([(v, G), (np.array([q.co[:] for q in cha.data.vertices]), [list(q.vertices) for q in cha.data.polygons])])
    fuera = {}
    for l, sg in (('L', 1), ('R', -1)):
        m_, e = puno(c, l)
        if e @ Y < 0:
            e = -e
        ho = c.pos(f'upperarm01.{l}') * .66 + c.pos('neck01') * .34
        pts = [DM(ce + ej[1] * .20 + ej[0] * sg * .13 + ej[2] * .13)]
        for a in np.linspace(0, 1, 9):                                          # por encima del hombro, pegada a la tela
            an_ = np.pi * (.12 + .80 * a)
            q_ = ho + R @ np.array((sg * .10, 2.2 * np.sin(an_), -2.2 * np.cos(an_)))
            d = M((ho - q_) / np.linalg.norm(ho - q_) * 10)
            h = Ap.ray_cast(Vector(M(q_)), Vector(d), .6)
            if h[0] is not None:
                pts.append(DM(np.array(h[0]) - d * .010))
        cola = m_ - e * .75 + np.array((-sg * .10, 0, .10))
        pts += [m_ + e * .62, m_, m_ - e * .55, cola, cola + np.array((sg * .05, -1.6, .15)), cola + np.array((sg * .1, -4.5, -.1))]
        tk, _ = splprep(np.array(pts).T, s=.04, k=3)
        tr = np.array(splev(np.linspace(0, 1, 170), tk)).T
        cuerda('cuerda', M(tr), na, .0066)
        fuera[l] = tr
    for h in (.02, .30):                                                        # y las vueltas que amarran el bulto
        an_ = np.linspace(0, 2 * np.pi, 80)
        q_ = np.stack([np.sign(np.cos(an_)) * np.abs(np.cos(an_)) ** .35 * (.245 if h < .2 else .262), 0 * an_ + h, np.sign(np.sin(an_)) * np.abs(np.sin(an_)) ** .35 * (.168 if h < .2 else .160)], -1)
        cuerda('cuerda', ce + ej[2] * (0 if h < .2 else .02) + q_ @ np.array(ej), na, .0066)
    # la luz de arriba: fría y única; detrás, el valle en sombra
    cara = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
    E.luz(cara + (-1.5, -1.1, 1.7), cara + (0, 0, -.1), 120, .45, (.95, .97, 1.0))
    E.luz(cara + (1.4, 1.5, 1.1), cara + (0, 0, -.15), 70, .7, (.55, .70, 1.0))
    E.luz(cara + (.5, -1.8, -1.0), cara + (0, 0, -.2), 7, 1.6, (.75, .82, 1.0))
    E.ambiente((.34, .44, .66), .15)
    cam = camara(c)
    if plano:
        a = cara if plano == 'cara' else M(c.pos('finger3-1.R'))
        d = np.array(cam.location) - a
        E.mira(cam, a + d * .6, a)
        cam.data.lens = 95
    g = dict(cara=cara, ojo_d=M(c.pos('eye.R', True)), ojo_i=M(c.pos('eye.L', True)), boca=M(c.pos('oris04.L')), mano_d=M(puno(c, 'R')[0]), mano_i=M(puno(c, 'L')[0]), hombro_i=M(fuera['L'][60]), hombro_d=M(fuera['R'][60]))
    np.savez(sal.replace('.exr', '.npz'), **FI.puntos_en_cuadro(sc, cam, g))
    pases(sal, W, H, muestras)


def arcilla(sal, W=960):
    c = cuerpo()
    E.nuevo(1)
    ids, G = E.recorta(c.V, [c.F[k] for k in c.caras('body')])
    E.malla('cuerpo', M(c.V[ids]), G, _mat('barro', (.55, .50, .46), .8), sub=1)
    cara = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
    E.luz(cara + np.array((-1.5, -1.6, 1.6)), cara, 90, .8)
    E.ambiente((.5, .6, .8), .5)
    camara(c)
    E.render(sal, W, W * 9 // 16, 12, transparente=False)


if __name__ == '__main__':
    if sys.argv[1] == 'arcilla':
        arcilla(os.path.abspath(sys.argv[2]))
    elif sys.argv[1] == 'telas':
        ropa()
    elif sys.argv[1] == 'render':
        W = int(sys.argv[2])
        monta(W, W * 9 // 16, os.path.abspath(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 32, sys.argv[5] if len(sys.argv) > 5 else None)
