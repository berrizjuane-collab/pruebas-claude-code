"""piedras.py — Samagaon de cerca: quien talla, quien sube una laja al muro y quien pasa. Son los mismos tres que en 1954 dirán que no.

    python piedras.py cose viejo|mujer
    python piedras.py monta ../../salida/piedras.exr W H muestras [cara0|cara1]
"""
import sys

import sama as S
import sama_monta as SM
from sama_monta import *

for m in (S, SM):
    m.TELA = '../../cache/piedras_%s.npz'
S.QUIEN['viejo'].update(sitio=(-.93, -.36), giro=30)
S.QUIEN['mujer'].update(sitio=(.93, -.66), giro=66)
CAM_ = dict(ojo=(.02, 1.34, 3.55), mira=(.02, .945, 0), foco=43)
GV, GM = rot(Y, 30), rot(Y, 66)
SUELO_V = .10                                                          # la piedra plana en la que se sienta
LOSA = np.array((-.02, .315, .40))                                     # centro de la laja que talla, desde la vertical de su cadera
INC = 15                                                               # y cuánto se vence hacia nosotros
PUNO = []
MUERDE = np.array((-.035, .012, .02))


def enlosa(q):
    """de los ejes de la laja (x a lo ancho, y fuera, z hacia quien mira) a los del cuerpo de quien talla"""
    return LOSA + rot(X, INC) @ np.asarray(q, float)


def pose(c, q):
    if q not in ('viejo', 'mujer'):
        return POSE0(c, q)
    e, G = QUIEN[q], GV if q == 'viejo' else GM
    puno = {l: {k: (64, 76, 40) for k in (2, 3, 4, 5)} for l in 'LR'}
    if q == 'viejo':
        p = {'root': [('g', Y, e['giro']), ('g', G @ X, -4)], 'spine05': [('g', G @ X, 8)], 'spine03': [('g', G @ X, 10)], 'spine02': [('g', G @ X, 10)], 'spine01': [('g', G @ X, 9)],
             'neck01': [('g', G @ X, 6)], 'neck02': [('g', G @ X, 1)], 'neck03': [('g', G @ X, -2)], 'head': [('g', G @ X, -4), ('g', Y, -6), ('g', G @ Z, 4)]}
        ab, pu = {l: (0, 0, 0, 0, 0) for l in 'LR'}, {l: (26, 34, 26) for l in 'LR'}
    else:
        p = {'root': [('g', Y, e['giro'])], 'spine03': [('g', G @ X, -2)], 'spine02': [('g', G @ X, -4)], 'spine01': [('g', G @ X, -4)], 'neck01': [('g', G @ X, -5)], 'neck02': [('g', G @ X, -6)], 'neck03': [('g', G @ X, -7)],
             'head': [('g', G @ X, -9), ('g', Y, -6)], 'clavicle.L': [('g', G @ Z, 12)], 'clavicle.R': [('g', G @ Z, -12)]}
        puno = {l: {2: (24, 30, 16), 3: (26, 32, 18), 4: (30, 34, 18), 5: (34, 36, 20)} for l in 'LR'}
        ab, pu = {l: (0, 4, 1, -3, -7) for l in 'LR'}, {l: (2, 10, 8) for l in 'LR'}
    rep = {}
    for l in 'LR':
        d, rep[l], _ = dedos(c, l, puno[l], abre=ab[l], pulgar=pu[l])
        p.update(d)
    c.posa(p)
    if q == 'viejo':
        cad = .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
        r = np.array((e['sitio'][0], SUELO_V + .115, e['sitio'][1])) - cad
        B = np.array((e['sitio'][0], 0, e['sitio'][1]))
        f = lambda x, y, z: B + G @ np.array((x, y, z), float)
        p = piernas(c, p, r, {'L': (f(-.13, .085, .27), G @ np.array((1, .16, .55))), 'R': (f(.12, .075, .37), G @ np.array((-1, .16, .55)))})
        g = lambda v: B + G @ np.asarray(v, float)
        toca = enlosa(MUERDE)
        eje = rot(X, INC) @ np.array((.22, 1, -.20))
        eje /= np.linalg.norm(eje)
        ml, mr = toca + eje * .105, toca + eje * .235 + np.array((-.312, -.030, .050))
        p = brazos(c, p, r, {'L': (g(ml + (.085, .01, -.03)), G @ np.array((.8, -.5, -.3))), 'R': (g(mr + (-.03, -.01, -.085)), G @ np.array((-.85, -.45, -.2)))})
        p = orienta(c, p, r, 'L', G @ np.array((-.86, -.18, .35)), G @ np.array((.35, .10, .93)), rep['L'])
        p = orienta(c, p, r, 'R', G @ np.array((.30, .10, .94)), G @ np.array((-.70, .70, .10)), rep['R'])
    else:
        pies = c.V[np.unique([i for f in c.G['body'] for i in f])][:, 1].min()
        r = np.array((e['sitio'][0], -pies + .015, e['sitio'][1])) - c.punto('root') * (1, 0, 1)
        c.posa(p, 1.0, r)
        ho = .5 * (c.punto('upperarm01.L') + c.punto('upperarm01.R'))
        w = lambda x, y, z: ho + G @ np.array((x, y, z), float)
        p = brazos(c, p, r, {'L': (w(.185, .300, .330), G @ np.array((.9, -.45, -.1))), 'R': (w(-.185, .300, .330), G @ np.array((-.9, -.45, -.1)))})
        p = orienta(c, p, r, 'L', G @ np.array((-.12, .72, .68)), G @ np.array((.86, .30, -.40)), rep['L'])
        p = orienta(c, p, r, 'R', G @ np.array((.12, .72, .68)), G @ np.array((-.86, .30, -.40)), rep['R'])
    c.posa(p, 1.0, r)
    return p, r


POSE0 = S.pose
S.pose = SM.pose = pose


def cose_(q):
    if q == 'mujer':
        S.cose_todo(q, 'cuerpo'), S.cose_todo(q, 'falda')
        return
    S.cose_todo(q, 'cuerpo')
    # sentado, la túnica cae sobre las piernas cruzadas y hace de mesa
    c = Cuerpo(formas(q))
    p, r = pose(c, q)
    g = np.radians(QUIEN[q]['giro'])
    cin = c.punto('spine05')[1] + .03
    B = BR(c, 'L') + BR(c, 'R')
    manto(c, p, r, S.TELA % 'viejo_falda', lambda W, V: (W[:, B].sum(1) < .3) & (V[:, 1] < cin + .04), lambda th: 0 * th + cin, lambda th: 0 * th + .035, .020,
          lambda th, y, t: (.003 + .020 * np.clip((cin - y) / .2, 0, 1)) * ondas(th, y, 9, (5, 9, 14), (.6, .4, .25), 1.6), giro=g, na=230, ny=70, cae=1.6, cuadros=26, masa=.6, dobla=.7, crece=.04, calidad=5, propio=0)


def b_(v):
    return bl(np.asarray(v, float)[None])[0]


def laja_en(me, centro, M, idx):
    """coloca una laja de mani.py: M lleva (ancho, alto de la escritura, cara) a los ejes de la escena"""
    import mathutils
    o = bpy.data.objects.new('losa', me)
    B = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)                       # cuerpo → Blender
    R = B @ np.stack([M[0], -np.asarray(M[2]), M[1]], 1)
    T = np.eye(4)
    T[:3, :3], T[:3, 3] = R, b_(centro)
    o.matrix_world = mathutils.Matrix(T.tolist())
    o.pass_index = idx
    bpy.context.scene.collection.objects.link(o)
    return o


def tubo(pts, r, nom, mat, idx=9, n=14):
    V, F = K.tubo(np.asarray(pts, float), r, n)
    return K.pon(nueva(nom, bl(V), F), mat, idx, 1)


def monta(W, H, ruta, muestras, extra=()):
    sc = vacia()
    MA.escena(30, -2.2, False)
    for o in list(sc.objects):
        o.pass_index = 21 if o.data.name.startswith('suelo') else 20
        if o.data.name.startswith('laja') and o.location.z > 1.6 and -.45 < o.location.y < 1.30:       # el hueco donde va a caer la suya
            bpy.data.objects.remove(o)
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.60, .66, .78, 1), .42
    mat = bpy.data.materials['piedra']
    # quien talla
    SM.CAM = dict(ojo=(0, 0, 0))
    cs = {}
    for q in ('viejo', 'mujer', 'anda'):
        c = Cuerpo(formas(q))
        if q == 'anda':
            S.TELA = SM.TELA = '../../cache/sama_%s.npz'
        p, r = pose(c, q)
        if q == 'viejo':
            B = np.array((QUIEN[q]['sitio'][0], 0, QUIEN[q]['sitio'][1]))
            SM.CAM = dict(ojo=B + GV @ enlosa(MUERDE) - (.1, 0, 0))
        elif q == 'mujer':
            mu = .5 * (c.punto('finger3-2.L') + c.punto('finger3-2.R'))
            SM.CAM = dict(ojo=mu + (.1, .1, 0))
        antes = set(sc.objects)
        HACE[q](c, p, r)
        nuevos = [o for o in sc.objects if o not in antes]
        for o in nuevos:
            if q == 'viejo' and o.name.startswith('baston'):
                bpy.data.objects.remove(o)
            elif q == 'anda':
                if o.name.startswith('bota'):
                    bpy.data.objects.remove(o)
                    continue
                o.location.x, o.location.y = o.location.x + .42 - .06, o.location.y - 13.0 + 3.9
                o.pass_index = 9 + o.pass_index
        if q == 'anda':                                                          # las botas, vistas por el talón: una plana y la otra a medio despegar
            for l, al in (('L', 0.0), ('R', 26.0)):
                f = c.punto(f'foot.{l}') + (.42 - .06, 0, 13.0 - 3.9 - (.10 if al else 0))
                y0 = .035 + (.055 if al else 0)
                d = rot(X, al) @ np.array((0, 0, -1.0))
                q_ = [np.array((f[0], y0, f[2] + .05)) + d * t for t in (-.02, 0, .05, .11, .17, .20)]
                for ob in (tubo(q_, np.array((.022, .040, .046, .045, .038, .015)), 'bota', LANA('bota', (.10, .06, .05)), 14), tubo([q_[1] + (0, 0, -.02), q_[1] + (0, .10, -.02), q_[1] + (0, .13, -.03)], np.array((.042, .044, .040)), 'cana', LANA('bota', (.10, .06, .05)), 14)):
                    pass
        cs[q] = c
    # la laja a medio tallar: las últimas sílabas todavía son una sombra
    T0 = MA.talla

    def medias(w, h, seed, filas):
        a = T0(w, h, seed, filas)
        x = np.linspace(0, 1, a.shape[1])[None]
        return a * np.clip((.60 - x) / .02, .10, 1)
    MA.talla = medias
    me = MA.laja(.52, .36, .055, 77, 2, mat, 1.0)
    MA.talla = T0
    Ri = rot(X, INC)
    # la cara mira hacia arriba y se vence hacia nosotros; la escritura, al derecho para quien talla
    laja_en(me, B + GV @ (LOSA + Ri @ np.array((0, -.03, -.18)) + Ri @ np.array((0, 0, .36))), (GV @ Ri @ np.array((-1.0, 0, 0)), GV @ Ri @ np.array((0, 0, -1.0)), GV @ Ri @ np.array((0, 1.0, 0))), 8)
    c = cs['viejo']
    hie = K.material('hierro', (.10, .10, .11), .40, brillo=.7, metal=.7, relieve=((200, .001),), tinte=.3)
    pal = K.material('mango', (.22, .13, .075), .65, brillo=.3, relieve=((90, .002),), tinte=.4)
    dd = lambda k, l: c.punto(f'finger{k}-2.{l}')
    a = np.mean([dd(k, 'L') for k in (2, 3, 4)] + [c.punto('metacarpal2.L', True)], 0)
    pu = B + GV @ enlosa(MUERDE)
    v = (a - pu) / np.linalg.norm(a - pu)
    tubo([pu, pu + v * .012, pu + v * .06, pu + v * .22], np.array((.002, .007, .009, .010)), 'cincel', hie)
    h = np.mean([dd(k, 'R') for k in (2, 3, 4)] + [c.punto('metacarpal2.R', True)], 0)
    e = dd(2, 'R') - dd(5, 'R')
    e /= np.linalg.norm(e)
    tubo([h - e * .10, h, h + e * .20], np.array((.013, .012, .011)), 'mango', pal, 15)
    z = np.cross(e, v)
    z = np.cross(z / np.linalg.norm(z), e)
    k_ = h + e * .195
    tubo([k_ - z * .050, k_ - z * .046, k_ + z * .046, k_ + z * .050], np.array((.016, .021, .021, .017)), 'maza', hie, 15, n=20)
    if 'sinmaza' in extra:
        for n_ in ('mango', 'maza'):
            bpy.data.objects.remove(bpy.data.objects[n_])
    # el puño, en el cuadro: alrededor de él gira la maza
    PUNO.append(h)
    # donde se sienta: una piedra plana con una manta doblada
    r_ = np.random.default_rng(8)
    cant = [MA.canto(400 + i, mat) for i in range(6)]
    o = MA.pon(cant[0], (B[0] - .02, -B[2] + .06, .045), (0, 0, .4), (.62, .56, .13))
    o.pass_index = 20
    for i in range(46):                                                          # lascas alrededor de quien talla
        an, di, t = r_.uniform(0, 6.28), abs(r_.normal(.52, .16)), r_.uniform(.012, .042)
        o = MA.pon(cant[r_.integers(6)], (B[0] + di * np.cos(an) + .1, -B[2] - .20 + di * np.sin(an), t * .2 + .01), tuple(r_.uniform(-.4, .4, 2)) + (r_.uniform(0, 6),), (t * 1.5, t, t * .35))
        o.pass_index = 20
    # y tres lajas acabadas que esperan, apoyadas unas en otras
    for i, (x, z_, g, inc) in enumerate(((-1.78, -.70, 26, 22), (-1.70, -.52, 32, 32))):
        me = MA.laja(.50 - .06 * i, .42, .06, 700 + i, 2 + i, mat, .8)
        Gx = rot(Y, g) @ rot(X, -inc)
        laja_en(me, (x, .0, z_), (Gx @ X, Gx @ np.array((0, 1.0, 0)), Gx @ np.array((0, 0, 1.0))), 20)
    # la de la vecina
    c = cs['mujer']
    m1, m2 = (np.mean([c.punto(f'finger{k}-2.{l}') for k in (2, 3, 4)] + [c.punto('finger1-2.' + l)], 0) for l in 'LR')
    an = np.linalg.norm(m1 - m2)
    me = MA.laja(an + .03, .30, .060, 733, 1, mat, 1.0)
    ce = .5 * (m1 + m2)
    f = GM @ np.array((0, .25, -1.0))
    f /= np.linalg.norm(f)
    x_ = (m2 - m1) / an
    u_ = np.cross(f, x_)
    u_ /= np.linalg.norm(u_)
    u_ = u_ if u_[1] > 0 else -u_
    laja_en(me, ce - u_ * .085, (x_, u_, f), 8)
    # la luz, la de aquel amanecer
    area((-3.6, 2.5, 2.2), (0, .9, 0), .9, 360, (1.0, .80, .55))
    area((2.6, 3.2, -2.6), (0, 1.0, 0), 1.8, 150, (.72, .82, 1.0))
    area((-2.6, 2.8, -2.8), (-.3, 1.0, 0), 1.8, 190, (.85, .88, 1.0))
    cam = dict(CAM_)
    for k, q in enumerate(('viejo', 'mujer')):
        if f'cara{k}' in extra:
            h = cs[q].punto('head') + (0, .02, .03)
            if k == 0:
                h = h + (0, -.22, 0)
            cam = dict(ojo=h + (np.array(CAM_['ojo']) - h) * .5, mira=h, foco=70)
    camara(**cam, W=W, H=H)
    import bpy_extras
    import mathutils
    print('puño', *bpy_extras.object_utils.world_to_camera_view(sc, sc.camera, mathutils.Vector(b_(PUNO[0]))), flush=True)
    pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        cose_(sys.argv[2])
    else:
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]), sys.argv[6:])
