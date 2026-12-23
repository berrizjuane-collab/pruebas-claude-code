"""cinco.py — los cinco que resbalan, diminutos: cada uno con su índice (1–5), para poder moverlos por separado.

    python3 cinco.py render ANCHO SALIDA.exr [muestras]
    python3 cinco.py bajan  ANCHO SALIDA.exr [muestras]       los mismos, un momento antes: de pie, bajando

Los de «bajan» están donde los encuentra el tirón: el sitio sale de linea.py, que es quien sabe cuánto ha caído cada uno.
"""
from schoening import *
from equipo import _bola, _cadera, _color, _hebras, _mat, _ojos, _pie, _tronco

CAE = 41.0                                               # grados de ladera
S_ = {'L': 1, 'R': -1}
# (color de la parka, dónde va en la cuerda, giro alrededor de la cuerda, giro sobre sí mismo, postura)
G = [dict(col=(.100, .115, .145), s=0.0, boca='sentado', gira=8), dict(col=(.150, .135, .115), s=2.45, boca='arriba', gira=-160), dict(col=(.070, .080, .105), s=4.75, boca='abajo', gira=14),
     dict(col=(.130, .150, .165), s=7.25, boca='ovillo', gira=70), dict(col=(.090, .085, .085), s=9.75, boca='arriba', gira=24)]


def persona(i):
    g = G[i]
    r = np.random.default_rng(530 + i)
    c = Cuerpo(edad(32, 'caucasian', 'male', .6, .42, .5))
    b = g['boca']
    n = lambda a: r.normal(0, a)
    h = lambda l: c.pos(f'upperarm01.{l}')
    if b == 'sentado':                                                          # clava los talones y no le sirve
        _cadera(c, -18, 0, 0)
        _tronco(c, (12, 12, 8), giro_=14, lado=6, cuello=(4, 6), cabeza=(8, 12, 0))
        _pie(c, 'L', (.7, -3.9, 6.2), (.1, 1, .3), (.1, .7, 1))
        _pie(c, 'R', (-1.1, -2.6, 5.6), (-.2, 1, .3), (-.1, .5, 1))
        alcanza(c, 'L', h('L') + (1.6, 1.9, 3.2), (1, -.3, .3), (.2, .7, .6), (0, -.3, 1))
        alcanza(c, 'R', h('R') + (-2.7, -2.4, -2.2), (-.6, .3, -1), (-.5, -.6, -.4), (0, -1, 0))
    elif b == 'arriba':
        _cadera(c, -4, 0, 5)
        _tronco(c, (6, 8, 8), giro_=n(16), lado=n(10), cuello=(10, 12), cabeza=(14, n(20), 4))
        _pie(c, 'L', (1.5, -5.4, 4.2), (.4, .4, 1), (.3, .1, 1))
        _pie(c, 'R', (-1.2, -7.1, 1.6), (-.3, .3, 1), (-.2, -.2, 1))
        alcanza(c, 'L', h('L') + (3.2, 2.6, 1.0), (.5, -1, .1), (.4, .8, .3), (0, 0, 1))
        alcanza(c, 'R', h('R') + (-3.6, .9, 1.7), (-.3, -1, -.1), (-.8, .3, .4), (0, -.2, 1))
    elif b == 'abajo':                                                          # rasca el hielo con el piolet
        _cadera(c, 6, 0, -4)
        _tronco(c, (-6, -8, -8), giro_=n(12), lado=-8, cuello=(-12, -10), cabeza=(-14, 18, 0))
        _pie(c, 'L', (1.1, -7.4, -.6), (.3, -.1, 1), (.3, -.8, .5))
        _pie(c, 'R', (-1.4, -5.9, 1.8), (-.9, .2, .6), (-.3, -.8, .4))
        alcanza(c, 'L', h('L') + (.5, 3.4, 2.3), (1, .2, -.4), (-.2, .8, .4), (0, -.4, 1))
        alcanza(c, 'R', h('R') + (-.4, 4.3, 1.6), (-1, .1, -.2), (.1, 1, .3), (0, -.4, 1))
    else:
        _cadera(c, 12, 0, 8)
        _tronco(c, (18, 18, 14), giro_=-12, lado=-8, cuello=(12, 12), cabeza=(16, 0, 6))
        _pie(c, 'L', (.8, -3.9, 4.6), (.2, .8, 1), (.1, -.5, 1))
        _pie(c, 'R', (-1.0, -5.4, 3.0), (-.4, .5, 1), (0, -.6, 1))
        alcanza(c, 'L', h('L') + (1.9, 1.4, 3.6), (1, -.5, .1), (-.2, .8, .5), (0, -.3, 1))
        alcanza(c, 'R', h('R') + (-2.6, -1.1, 3.2), (-1, -.4, .1), (-.2, .2, 1), (0, -1, 0))
    for l in 'LR':
        curva_dedos(c, l, FLOJA if b != 'abajo' else PUNO)
    return c.posa()


def andando(i):
    """bajando de costado por el hielo: la pierna de abajo tantea, la de arriba se dobla y aguanta; el piolet, en la mano de la montaña"""
    r = np.random.default_rng(830 + i)
    c = Cuerpo(edad(32, 'caucasian', 'male', .6, .42, .5))
    h = lambda l: c.pos(f'upperarm01.{l}')
    n = lambda a: r.normal(0, a)
    k = (0, 1, 2, 3, 4)[i]
    if k == 2:                                                                  # este baja de cara a la pared
        _cadera(c, 10, 0, 0)
        _tronco(c, (12, 10, 8), giro_=6, lado=3, cuello=(8, 10), cabeza=(6, 24, 0))
        _pie(c, 'L', (1.2, -7.9, -1.4), (.3, .2, 1), (.15, -.2, 1))
        _pie(c, 'R', (-1.1, -6.3, 1.5), (-.3, .3, 1), (-.1, .2, 1))
        alcanza(c, 'R', h('R') + (-.3, -1.2, 4.0), (-1, -.5, 0), (0, .3, 1), (0, -1, 0))
        alcanza(c, 'L', h('L') + (-.6, -2.6, 3.4), (1, -.4, .1), (-.3, .2, 1), (0, -1, 0))
    else:
        do = (14, 20, 0, 24, 10)[i]
        _cadera(c, do * .5, 0, n(3))
        _tronco(c, (do * .5, do * .6, do * .5), giro_=(-14, 10, 0, -8, -16)[i], lado=(5, -4, 0, 6, 4)[i], cuello=(6, 8), cabeza=((10, -46, 0), (16, 12, 4), (0, 0, 0), (22, -6, -4), (18, 8, 3))[i])
        ad = (2.3, 1.5, 0, 2.6, 2.0)[i]
        _pie(c, 'L', (1.1, -7.6, ad), (.25, .2, 1), (.2, -.35, 1))
        _pie(c, 'R', (-1.1, -7.6 + .80 * (ad + 1.0), -1.0), (-.35, .2, 1), (-.25, -.3, 1))
        alcanza(c, 'R', h('R') + (-2.2, -3.0 + .4 * n(1), -1.4), (-.5, .1, -1), (-.2, -.8, .4), (1, 0, 0))
        alcanza(c, 'L', h('L') + (.7, -3.7, 2.3 + .4 * n(1)), (1, -.2, -.3), (-.6, .1, 1), (0, -1, 0))
    for l in 'LR':
        curva_dedos(c, l, PUNO if l == 'R' else FLOJA)
    return c.posa()


def monta(W, H, sal, muestras=24, bajan=False):
    from mathutils import Matrix, Vector
    sc = E.nuevo(1)
    a = np.radians(CAE)
    baja = np.array((np.cos(a), 0, -np.sin(a)))                                 # hacia abajo, a la derecha del cuadro
    fuera = np.array((np.sin(a), 0, np.cos(a)))                                 # hacia fuera de la ladera
    lado = np.cross(fuera, baja)
    pts = {}
    if bajan:
        sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
        import linea
        ppm = np.hypot(*(linea.CINTURAS[4] - linea.CINTURAS[0])) / (G[4]['s'] - G[0]['s'])
        dx = (165.0 - linea._FIN + 26) / ppm
    for i, g in enumerate(G):
        antes = set(bpy.data.objects)
        c = andando(i) if bajan else persona(i)
        s = Sastre(c, f'cinco{i}')
        ob = {}
        FI.cabeza_y_manos(c, E, ob, arr=.8, base=(.42, .235, .160), pelo=None, con_manos=False, negro_=(.05, .03, .02), ceja=1.5, barba=.5, frio=.4, canas=0)
        escalador(s, E, ob, g['col'], (.10, .10, .12), False, None, i + 2, paso=1.6, hondo=.05, pant=(.040, .042, .050), guantes=(.08, .06, .045), botas=(.05, .035, .025), sobra=.36)
        capucha_piel(c, ob['tocado'], ob['ropa'][0].data.materials[0], (.2, .15, .1), .3, 1500, i, hondo=.28)
        if bajan:
            VE.piolet(ob['ropa'], M(puno(c, 'R')[0]) + np.array((0, 0, .02)), (.02, -.10 if i == 2 else .02, -1), .84 if i == 2 else .56, (0, -1, 0))
        elif g['boca'] == 'abajo':
            VE.piolet(ob['ropa'], M(puno(c, 'R')[0]), (.05, -.12, -1), .80, (0, -1, 0))
        for l in ob.values():
            for o in l:
                o.pass_index = i + 1
        bpy.context.view_layer.update()
        # los pies miran ladera abajo; boca arriba, abajo o como caiga
        eje = {'sentado': 62, 'arriba': 90, 'abajo': -90, 'ovillo': 75}[g['boca']]
        # cuerpo: arriba = z, mira a −y. Se tumba alrededor de x y luego se orienta con los pies hacia «baja»
        R0 = Matrix.Rotation(np.radians(-eje), 4, 'X')                          # tumbado: la cabeza hacia +y o −y
        bpy.context.view_layer.update()
        # base destino: x del cuerpo → lado; hacia la cabeza → −baja; hacia fuera → fuera
        B = np.stack([lado, -baja if g['boca'] != 'abajo' else -baja, fuera], 1)
        up = np.array(R0.to_3x3()) @ np.array((0, 0, 1.0))
        th = np.arctan2(up[0], up[1])
        Rz = Matrix.Rotation(th, 4, 'Z')
        Rg = Matrix(np.vstack([np.hstack([B, np.zeros((3, 1))]), (0, 0, 0, 1)]).tolist()) @ Matrix.Rotation(np.radians(g['gira']), 4, 'Z') @ Rz @ R0
        p = baja * g['s'] + fuera * .22
        T = Matrix.Translation(Vector(p.tolist())) @ Rg
        if bajan:                                                               # de pie: a plomo, mirando ladera abajo (o a la pared) y un poco hacia nosotros
            Rg = Matrix.Rotation(np.radians((62, 74, -118, 66, 78)[i]), 4, 'Z') @ Matrix.Rotation(np.radians((3, -2, 4, -3, 2)[i]), 4, 'Y')
            pie = [np.array(Rg @ Vector(M(c.pos(f'foot.{l}')).tolist())) for l in 'LR']
            baj = min(pie, key=lambda q: q[2] + np.tan(a) * q[0])                 # el que antes toca la ladera
            su = baja * (g['s'] + dx[i])
            z = -np.tan(a) * (su[0]) + .07
            T = Matrix.Translation(Vector((su[0] - baj[0], -baj[1], z - baj[2]))) @ Rg
        for o in [o for o in set(bpy.data.objects) - antes if o.parent is None]:
            o.matrix_world = T @ o.matrix_world
        ci = np.array(T @ Vector(M(c.pos('spine05') + c.R['spine05'] @ np.array((0, .4, .9))).tolist()))
        pts[f'cintura{i}'] = ci
        pts[f'centro{i}'] = np.array(T @ Vector(M(c.pos('spine03')).tolist()))
        print(i, g['boca'], ci.round(2), flush=True)
    ce = baja * 6.5
    E.luz(ce + (4, -7, 7), ce, 2600, 3, (.92, .96, 1.0))
    E.luz(ce + (-5, 5, 6), ce, 900, 3, (.55, .70, 1.0))
    E.ambiente((.40, .52, .74), .55)
    cam = E.camara(a=baja * 4.40 + np.array((0, 0, .22)), az=0, alt=8, dist=25, lente=62)
    np.savez(sal.replace('.exr', '.npz'), **FI.puntos_en_cuadro(sc, cam, pts))
    pases(sal, W, H, muestras)


if __name__ == '__main__':
    W = int(sys.argv[2])
    monta(W, W * 9 // 16, os.path.abspath(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 24, bajan=sys.argv[1] == 'bajan')
