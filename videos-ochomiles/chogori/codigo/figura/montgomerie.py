"""montgomerie.py — 1856, monte Haramukh. Un teniente de 26 años con el ojo en un teodolito y el otro cerrado.

    python3 montgomerie.py arcilla SALIDA.png | telas | render ANCHO SALIDA.exr [muestras] [cara|manos]

Interpretación, no retrato: ropa y aparato son de su tiempo, pero ni la cara ni el modelo exacto del teodolito salen de una fuente.
"""
from schoening import *
from equipo import _bola, _cadera, _color, _hebras, _mat, _ojos, _pie, _tronco


def cuerpo():
    o = edad(28, 'caucasian', 'male', .52, .36, .62)
    K = 'expression/units/caucasian/'
    o.update({'head/head-oval': .45, 'chin/chin-prominent-incr': .25, 'cheek/l-cheek-bones-incr': .35, 'cheek/r-cheek-bones-incr': .35, 'head/head-fat-decr': .40,
              'nose/nose-scale-vert-incr': .30, 'nose/nose-hump-incr': .30, 'nose/nose-point-down': .20})
    # el ojo izquierdo cerrado con fuerza: tira de la ceja, del pómulo y de la comisura
    o.update({K + 'eye-left-closure': 1.12, K + 'eyebrows-left-down': 1.05, K + 'eyebrows-right-down': .45, K + 'nose-left-elevation': .60,
              K + 'eye-right-slit': .25, K + 'mouth-compression': .35, K + 'mouth-corner-puller': .10})
    c = Cuerpo(o)
    _cadera(c, 13, 0, 0)
    _tronco(c, (8, 10, 10), giro_=8, lado=-3, cuello=(-6, -8), cabeza=(-24, 4, -5))
    _pie(c, 'L', (.55, -7.9, 1.1), (.05, -.1, 1), (.10, -.30, 1))
    _pie(c, 'R', (-.55, -7.7, -1.9), (-.05, -.1, 1), (-.20, -.35, 1))
    ojo = c.pos('eye.R', True)
    # la izquierda, en el tornillo de aproximación, debajo del anteojo; la derecha sujeta el plato por su lado
    c.apunta('clavicle.L', c.dir('clavicle.L') + np.array((0, .02, .18)))
    alcanza(c, 'L', ojo + np.array((1.55, -2.55, 2.10)), (.75, -1, -.25), (-.62, .12, .80), (-.45, -.55, -.20))
    curva_dedos(c, 'L', {2: (34, 48, 26, 2), 3: (42, 54, 30, 0), 4: (50, 58, 32, -2), 5: (56, 62, 34, -4)})
    alcanza(c, 'R', ojo + np.array((-1.35, -3.05, 1.95)), (-.9, -1, -.1), (.30, -.05, 1), (.55, -.75, .1))
    curva_dedos(c, 'R', FLOJA)
    for l in 'LR':
        n = CU.normal_palma(c, l)
        c.apunta(f'finger1-1.{l}', c.dir(f'finger1-1.{l}') * .5 + c.dir(f'metacarpal1.{l}') * .9 + n * .45)
        c.apunta(f'finger1-2.{l}', c.dir(f'finger1-2.{l}') * .5 + c.dir(f'metacarpal1.{l}') * .7 + n * .4)
    return c.posa()


CAM = dict(az=113, alt=2, dist=2.45, lente=52)
MIRA = np.array((.02, .035, 1.0))                      # hacia dónde apunta el anteojo


def teodolito(c, ob):
    """anteojo de latón sobre dos montantes en A, círculo horizontal graduado, tres tornillos nivelantes y el pie de madera"""
    ojo = c.pos('eye.R', True)
    d = MIRA / np.linalg.norm(MIRA)
    der = np.cross(Y, d)
    der /= np.linalg.norm(der)
    arr = np.cross(d, der)
    la = _mat('laton', (.36, .215, .075), .30, brillo=.8)
    la.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .85
    ne = _mat('negro', (.020, .022, .026), .42, brillo=.5)
    ma = _mat('caoba', (.12, .055, .028), .42, tejido=60, brillo=.5)
    pl = _mat('plata', (.55, .57, .60), .35, brillo=.8)
    pl.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .8
    vi = _mat('vidrio', (.02, .03, .05), .05, brillo=1)
    o = ob['aparato'] = []
    p0 = ojo + d * .07
    pt = lambda s, a=0, b=0: M(p0 + d * s + der * a + arr * b)
    def rev(perfil, mat, eje=d, cen=p0, m=36, n='pieza'):
        """una pieza torneada: [(a lo largo, radio)]"""
        P = [M(cen + eje * s) for s, _ in perfil]
        o.append(tubo(n, P, [r / 10 for _, r in perfil], mat, m))
    # el anteojo: ocular, tubo, anillos, objetivo
    rev([(0, .02), (0, .13), (.05, .15), (.22, .15), (.24, .105), (.62, .105), (.63, .17), (.75, .17), (.76, .14), (1.45, .14), (1.46, .20), (1.60, .20), (1.61, .235)], la)
    rev([(1.61, .235), (3.10, .255), (4.55, .275)], ne)
    rev([(4.55, .275), (4.56, .33), (4.78, .33), (4.79, .30), (5.30, .325), (5.31, .37), (5.42, .37), (5.43, .30)], la)
    rev([(5.40, .30), (5.41, .02)], vi)
    for s in (2.25, 3.75):
        rev([(s, .27), (s + .01, .315), (s + .16, .315), (s + .17, .27)], la)
    eje = p0 + d * 3.0
    # el eje de muñones y los montantes
    rev([(-1.15, .02), (-1.15, .17), (-.95, .17), (-.90, .12), (.90, .12), (.95, .17), (1.15, .17), (1.15, .02)], la, der, eje)
    pla = eje - Y * 2.35
    for s in (-1, 1):
        q = eje + der * s * .82
        for t in (-1, 1):
            a, b = q, pla + der * s * .82 + d * t * .95
            o.append(tubo('montante', [M(a), M(a * .5 + b * .5), M(b)], [.013, .012, .017], la, 12))
        a, b = q * .45 + (pla + der * s * .82) * .55, 0
        o.append(tubo('travesano', [M(a - d * .50), M(a + d * .50)], .0075, la, 10))
    # el círculo vertical, con sus radios
    cv = eje + der * .58
    an = np.linspace(0, 2 * np.pi, 97)
    P = np.array([cv + 1.05 * (np.cos(a) * d + np.sin(a) * arr) for a in an[:-1]])
    V, F = barrido(M(P), elipse(.0028, .0085, 10), np.tile(M(der * 10), (96, 1)), cierra=True)
    o.append(E.malla('limbo', V, F, la, sub=1))
    for a in np.radians((20, 110, 200, 290)):
        o.append(tubo('radio', [M(cv), M(cv + 1.03 * (np.cos(a) * d + np.sin(a) * arr))], .0045, la, 8))
    # plato horizontal, su limbo de plata con las marcas, y el cuerpo
    rev([(.10, .02), (.10, 1.10), (.02, 1.16), (-.02, 1.16)], la, Y, pla, 72)
    rev([(-.02, 1.16), (-.03, 1.55), (-.16, 1.58), (-.20, 1.50), (-.20, .4)], la, Y, pla, 72)
    rev([(-.005, 1.20), (-.006, 1.50)], pl, Y, pla, 72)
    for k in range(180):
        a = 2 * np.pi * k / 180
        u_ = np.cos(a) * d + np.sin(a) * der
        o.append(tubo('marca', [M(pla + Y * .004 + u_ * (1.50 - (.18 if k % 5 == 0 else .10))), M(pla + Y * .004 + u_ * 1.50)], .0008, ne, 4))
    rev([(-.20, .42), (-.75, .36), (-.80, .55), (-1.00, .55), (-1.02, .30), (-1.30, .30)], la, Y, pla, 48)
    for k in range(3):
        a = 2 * np.pi * k / 3 + .5
        u_ = np.cos(a) * d + np.sin(a) * der
        o.append(tubo('brazo', [M(pla - Y * .92), M(pla - Y * .98 + u_ * 1.35)], [.024, .016], la, 10))
        t = pla + u_ * 1.35
        rev([(-1.40, .06), (-.80, .06), (-.79, .02)], la, Y, t, 14)
        rev([(-1.12, .02), (-1.12, .20), (-1.02, .20), (-1.02, .02)], la, Y, t, 24)
    rev([(-1.40, .02), (-1.40, 1.75), (-1.62, 1.80), (-1.64, .3)], ma, Y, pla, 60)
    for k in range(3):
        a = 2 * np.pi * k / 3 + .5
        u_ = np.cos(a) * d + np.sin(a) * der
        o.append(tubo('pata', [M(pla - Y * 1.62 + u_ * 1.35), M(pla - Y * 7.2 + u_ * 3.4)], [.036, .026], ma, 8))
    # el tornillo de aproximación bajo la mano izquierda
    m = c.pos('finger2-3.L', True) * .55 + c.pos('finger1-3.L', True) * .45
    rev([(-.75, .045), (0, .045), (.01, .13), (.18, .13), (.19, .03)], la, der, m - der * .12, 20)
    return dict(ocular=M(p0), objetivo=M(p0 + d * 5.42), eje=M(eje), plato=M(pla), lejos=M(p0 + d * 60))


def ropa(que=('levita', 'pantalon')):
    c = FI.con_memoria(cuerpo)
    s = Sastre(c, 'montgomerie')
    out = {}
    if 'pantalon' in que:
        p = s.corte(VE.piernas(.75, -7.3), lambda r: .20 + .12 * np.clip((-r[:, 1] - 2.5) / 2, 0, 1), 1)
        v = s.cose('pantalon', p, lambda r: np.maximum(np.clip((r[:, 1] - .35) / .3, 0, 1), np.clip((-6.9 - r[:, 1]) / .3, 0, 1)), n=56, masa=.35, tension=14, flexion=.45, holgura=.06, dist=.005, calidad=5)
        out['pantalon'] = (v, p[0], p[2])
    if 'levita' in que:
        def sobra(r):
            t, _ = brazo(r)
            return np.where(es_brazo(r), .25 + .10 * np.clip(t - .3, 0, 1.5), .30 + .16 * np.clip(.9 - r[:, 1], 0, 3.2))
        def peso(r):
            t, _ = brazo(r)
            b = es_brazo(r)
            return np.maximum.reduce([np.clip((r[:, 1] - 3.95) / .35, 0, 1) * (~b), b * np.clip((t - 1.80) / .10, 0, 1) * .7, .5 * np.exp(-((r[:, 1] - 1.1) / .16) ** 2) * (~b)])
        p = s.corte(VE.torso_y_brazos(-2.6, 4.62, .05), sobra, 2)
        v = s.cose('levita', p, peso, n=64, masa=.30, tension=14, flexion=.22, holgura=.08, dist=.0045, calidad=5)
        out['levita'] = (v, p[0], p[2])
    return c, s, out


def patillas(cab, c, color, n=11000):
    """las patillas de la época: de la sien al ángulo de la mandíbula, y un bigote que no llega a unirse"""
    p, r, nn = cab['p'], cab['r'], cab['n']
    x, y, z = np.abs(r[:, 0]), r[:, 1], r[:, 2]
    zc = np.interp(y, [4.85, 5.10, 5.45, 5.95], [.97, .84, .70, .66])                                             # delante de la oreja y, abajo, siguiendo la mandíbula
    an = np.interp(y, [4.85, 5.10, 5.45, 5.95], [.22, .21, .13, .09])
    m = np.exp(-((z - zc) / an) ** 4) * np.clip((5.98 - y) / .06, 0, 1) * np.clip((y - 4.80) / .08, 0, 1) * (x > .42) * (x < .86)
    m = np.maximum(m, .55 * np.exp(-(((y - 5.275) / .040) ** 2 + (x / .26) ** 4)) * (z > 1.22))
    g = np.random.default_rng(1856)
    i = g.choice(len(p), n, p=m / m.sum())
    R = c.R['head']
    H = []
    for k in i:
        q = p[k] + g.normal(0, .010, 3)
        q = q - nn[k] * ((q - p[k]) @ nn[k])
        big = r[k, 2] > 1.22
        d = R @ np.array((np.sign(r[k, 0]) * (.9 if big else .05), -.8 if big else -1.0, .05 if big else -.10)) + g.normal(0, .20, 3) + nn[k] * .30
        d /= np.linalg.norm(d)
        L = (.055 if big else .130) * g.uniform(.6, 1.4)
        H.append(M(np.array([q, q + d * L * .5 + nn[k] * L * .16, q + d * L + R @ np.array((0, -.02, 0))])))
    return _hebras('patillas', H, .00020, _mat('patillas', color, .45, brillo=.4))


def cabello(cab, c, color, n=5200):
    """el pelo que asoma bajo la gorra: nuca y sienes, peinado hacia atrás"""
    p, r, nn = cab['p'], cab['r'], cab['n']
    x, y, z = np.abs(r[:, 0]), r[:, 1], r[:, 2]
    m = np.clip((y - 5.35 - .45 * np.clip(z + .1, 0, 1)) / .10, 0, 1) * np.clip((6.55 - y) / .1, 0, 1) * ((z < .30) | ((y > 5.95) & (z < .75))) * ((x < .72) | (y > 5.95) | (z < -.05))
    g = np.random.default_rng(7)
    i = g.choice(len(p), n, p=m / m.sum())
    R = c.R['head']
    H = []
    for k in i:
        q = p[k] + g.normal(0, .012, 3)
        d = R @ np.array((0, -.75, -.75 if r[k, 2] > -.2 else -.1)) + g.normal(0, .10, 3)
        d -= nn[k] * (d @ nn[k]) * .9
        d /= np.linalg.norm(d)
        L = .30 * g.uniform(.6, 1.2)
        H.append(M(np.array([q + nn[k] * L * a * (1 - a) * .55 + d * L * a for a in (0, .3, .6, 1)])))
    return _hebras('cabello', H, .00022, _mat('cabello', color, .38, brillo=.5))


def monta(W, H, sal, muestras=32, plano=None):
    c, s, tela = ropa()
    sc = E.nuevo(1)
    ob = {}
    idx = lambda l, k: [setattr(o, 'pass_index', k) for o in l]
    PELO = (.060, .036, .022)
    cab = FI.cabeza_y_manos(c, E, ob, arr=.45, base=(.46, .260, .180), manos=(.44, .24, .165), pelo=None, negro_=PELO, ceja=1.5, arco=.35, ceno=.02, barba=.18, frio=.40, canas=0)
    ob['pelo'] += [patillas(cab, c, PELO), cabello(cab, c, PELO)]
    idx(ob['piel'] + ob['pelo'], 1)
    o = ob['ropa'] = []
    pano = tejer(_mat('pano', (.038, .050, .078), .86, sheen=.45), 300, .35, .0009)
    v, r, G = tela['levita']
    lv = E.malla('levita', v, G, pano, sub=2)
    lv.modifiers.new('g', 'SOLIDIFY').thickness = .004
    o.append(lv)
    vd = DM(v)
    cuello_alto(c, vd, r, G, o, pano, .36, .05, .05, .10, 2)
    VE.bufanda(c, o, tejer(_mat('panuelo', (.20, .21, .24), .9, sheen=.5), 90, .5, .002), 1.6, .46, .11, 6, .46, (.72, .84))
    v2, r2, G2 = tela['pantalon']
    pt = E.malla('pantalon', v2, G2, tejer(_mat('pantalon', (.075, .080, .092), .9, sheen=.35), 300, .4, .001), sub=2)
    pt.modifiers.new('g', 'SOLIDIFY').thickness = .003
    o.append(pt)
    bo, su = _mat('bota', (.030, .020, .015), .40), _mat('suela', (.018, .015, .012), .8)
    for l in 'LR':
        o += VE.bota(c, l, bo, su, .13, -5.6)
    # botones de latón y la bocamanga
    A = E.arbol([(v, G)])
    R = c.R['spine01']
    der, arr, fre = (M(R[:, k] * 10) for k in range(3))
    lat = _mat('boton', (.40, .26, .10), .3, brillo=.8)
    pe = M(c.pos('spine01')) + fre * .5
    for lado in (-.045, .045):
        botones(A, [pe + der * lado + arr * q for q in (.09, .01, -.07, -.15)], -fre, .0095, lat, o)
    # la gorra de paño, blanda, de cuartel, con visera de cuero
    def casc(q):
        return (q[:, 1] > np.where(q[:, 2] > .85, 6.20, np.where(q[:, 2] > .2, 6.06, 5.86))).all()
    rr, vv, GG = VE.de_cabeza(c, casc, lambda q: .13 + .34 * np.clip((q[:, 1] - 6.28) / .35, 0, 1) * np.clip((7.2 - q[:, 1]) / .3, .35, 1), 2, 8)
    nn = E.normales(vv, GG)
    an = np.arctan2(rr[:, 0], rr[:, 2] - .35)
    vv = vv + nn * (.028 * np.sin(5 * an + 3 * rr[:, 1]) * np.clip((rr[:, 1] - 6.3) / .3, 0, 1))[:, None] - (c.R['head'] @ np.array((0, .10, .06))) * np.clip((rr[:, 1] - 6.55) / .4, 0, 1)[:, None]
    k = E.malla('gorra', M(vv), GG, tejer(_mat('gorra', (.026, .034, .056), .9, sheen=.5), 280, .4, .001), sub=1)
    k.modifiers.new('g', 'SOLIDIFY').thickness = .006
    ob['gorra'] = [k]
    ib = VE.borde(vv, GG)
    B = E.suaviza(vv[ib], [[i, (i + 1) % len(ib)] for i in range(len(ib))], 160)
    R_ = c.R['head']
    arr_, ade = R_ @ Y, R_ @ Z
    ce_ = B.mean(0)
    B = B - np.outer((B - ce_) @ arr_, arr_) * .55 + arr_ * .07                                                     # la cinta, derecha
    fu = B - ce_
    fu -= np.outer(fu @ arr_, arr_)
    fu /= np.linalg.norm(fu, axis=1, keepdims=True)
    B = B + fu * .03
    Vb, Fb = barrido(B, elipse(.045, .150, 14), np.tile(arr_, (len(B), 1)), cierra=True)
    ob['gorra'].append(E.malla('cinta', M(Vb), Fb, tejer(_mat('cinta', (.014, .017, .026), .8, sheen=.4), 280, .4, .001), sub=1))
    fr_ = [i for i in range(len(B)) if fu[i] @ ade > .42]                                                          # la visera nace de la frente de la cinta
    k0 = next((i for i in range(len(fr_) - 1) if fr_[i + 1] - fr_[i] > 1), None)
    fr_ = fr_ if k0 is None else fr_[k0 + 1:] + fr_[:k0 + 1]
    Q = B[fr_] - arr_ * .10
    t_ = np.linspace(-1, 1, len(fr_))
    Vv = np.concatenate([Q + (fu[fr_] * .35 + ade * .65) * (q * .40 * np.clip(1 - np.abs(t_) ** 3, .04, 1))[:, None] - arr_ * (.16 * q + .20 * q * q) for q in np.linspace(0, 1, 9)])
    n_ = len(fr_)
    Fv = [[a * n_ + i, a * n_ + i + 1, (a + 1) * n_ + i + 1, (a + 1) * n_ + i] for a in range(8) for i in range(n_ - 1)]
    k = E.malla('visera', M(Vv), Fv, _mat('charol', (.014, .012, .012), .22, brillo=.7), sub=1)
    k.modifiers.new('g', 'SOLIDIFY').thickness = .003
    ob['gorra'].append(k)
    idx(o + ob['gorra'], 3)
    g = teodolito(c, ob)
    idx(ob['aparato'], 5)
    cara = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
    # mañana fría de altura: el cielo por delante le da en la cara y en el latón; por detrás, sombra azul
    E.luz(cara + (1.5, -1.9, 1.2), cara + (0, 0, -.2), 120, .7, (1.0, .95, .88))
    E.luz(cara + (-1.2, -1.8, .9), cara + (0, -.2, -.1), 60, .9, (.70, .82, 1.0))
    E.luz(cara + (1.4, 1.7, .6), cara + (0, 0, -.4), 26, 1.4, (.50, .64, .95))
    E.ambiente((.40, .50, .70), .30)
    cam = camara(c)
    if plano:
        a = cara if plano == 'cara' else M(c.pos('finger3-1.L'))
        d = np.array(cam.location) - a
        E.mira(cam, a + d * .55, a)
        cam.data.lens = 110
    g.update(cara=cara, ojo_i=M(c.pos('eye.L', True)), boca=M(c.pos('oris04.L')), mano_i=M(c.pos('finger3-1.L')), mano_d=M(c.pos('finger3-1.R')))
    np.savez(sal.replace('.exr', '.npz'), **FI.puntos_en_cuadro(sc, cam, g))
    pases(sal, W, H, muestras)


def camara(c, **k):
    a = M(c.pos('eye.R', True)) + np.array((.0, -.40, -.23))
    return E.camara(a=a, **{**CAM, **k})


def arcilla(sal, W=960):
    c = cuerpo()
    for i, az in enumerate((113,)):
        sc = E.nuevo(1)
        ids, G = E.recorta(c.V, [c.F[k] for k in c.caras('body')])
        E.malla('cuerpo', M(c.V[ids]), G, _mat('barro', (.55, .50, .46), .8), sub=1)
        ob = {}
        teodolito(c, ob)
        ojo = M(c.pos('eye.R', True))
        E.luz(ojo + np.array((1.5, -1.9, 1.2)), ojo, 120, .8)
        E.ambiente((.5, .6, .8), .5)
        camara(c, az=az)
        E.render(sal.replace('.png', f'_{i}.png'), W, W * 9 // 16, 12, transparente=False)


if __name__ == '__main__':
    if sys.argv[1] == 'arcilla':
        arcilla(os.path.abspath(sys.argv[2]))
    elif sys.argv[1] == 'telas':
        ropa(sys.argv[2:] or ('levita', 'pantalon'))
    elif sys.argv[1] == 'render':
        W = int(sys.argv[2])
        monta(W, W * 9 // 16, os.path.abspath(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 32, sys.argv[5] if len(sys.argv) > 5 else None)
