"""ultima.py — lo último: una mano deja en el muro una piedra sin tallar.

    python ultima.py cose
    python ultima.py monta ../../salida/ultima.exr W H muestras
"""
import sys

import sama as S
import sama_monta as SM
from sama_monta import *

S.TELA = SM.TELA = '../../cache/ultima_%s.npz'
S.QUIEN['deja'] = dict(formas={**S.QUIEN['mujer']['formas']}, sitio=(-.60, -.02), giro=78, alto=0.0)
G_ = rot(Y, 78)
LOSA = np.array((.055, 1.205, .02))                                        # el centro de la piedra, ya apoyada
CAM_ = dict(ojo=(.03, 1.66, 1.36), mira=(.05, 1.320, 0), foco=62)
MITAD = np.array((.185, .021, .130))                                       # media piedra: ancho, grueso, fondo


def pose(c, q='deja'):
    p = {'root': [('g', Y, 78)], 'spine03': [('g', G_ @ X, 6)], 'spine02': [('g', G_ @ X, 8)], 'spine01': [('g', G_ @ X, 6)], 'neck02': [('g', G_ @ X, 10)], 'head': [('g', G_ @ X, 8)]}
    d, rl, _ = dedos(c, 'L', {2: (14, 24, 14), 3: (16, 26, 16), 4: (20, 28, 16), 5: (24, 30, 18)}, abre=(0, 5, 1, -4, -9), pulgar=(4, 12, 10))
    p.update(d)
    d, rr, _ = dedos(c, 'R', {2: (10, 20, 12), 3: (12, 22, 13), 4: (16, 24, 14), 5: (20, 26, 16)}, abre=(0, 6, 1, -4, -10), pulgar=(2, 10, 8))
    p.update(d)
    c.posa(p)
    pies = c.V[np.unique([i for f in c.G['body'] for i in f])][:, 1].min()
    r = np.array((QUIEN['deja']['sitio'][0], -pies + .24, QUIEN['deja']['sitio'][1])) - c.punto('root') * (1, 0, 1)
    c.posa(p, 1.0, r)
    # una mano encima, abierta, que acaba de posarla
    toca = LOSA + (-.010, MITAD[1] + .010, .045)
    mu = toca + (-.155, .055, .045)
    p0 = p
    for _ in range(5):
        p = brazos(c, dict(p0), r, {'R': (mu, (-.35, .10, .95)), 'L': (c.punto('upperarm01.L') + G_ @ np.array((.10, -.42, .10)), G_ @ np.array((.6, -.3, -.8)))})
        p = orienta(c, p, r, 'R', (.95, -.20, -.24), (.18, .97, .10), rr)
        c.posa(p, 1.0, r)
        mu = mu + toca - .5 * (c.punto('finger3-2.R', True) + c.punto('finger3-3.R'))
    c.posa(p, 1.0, r)
    return p, r


S.pose = SM.pose = pose


def lisa(m, seed):
    """una losa plana de pizarra: contorno partido, cara limpia y el canto en capas. Sin una letra"""
    r = np.random.default_rng(seed)
    th = np.linspace(0, 2 * np.pi, 420, endpoint=False)
    p = 5.0
    e = (np.abs(np.cos(th)) ** p + np.abs(np.sin(th)) ** p) ** (-1 / p)
    x, z = e * np.cos(th), e * np.sin(th)
    for k in range(9):
        a = r.uniform(0, 6.28)
        n = np.array((np.cos(a), np.sin(a)))
        q = np.clip(x * n[0] + z * n[1] - r.uniform(.84, 1.10), 0, None)
        x, z = x - q * n[0], z - q * n[1]
    f = 1 + .05 * (MA.ruido(x + 3, z + 3, 2.2, seed) - .5) + .022 * (MA.ruido(x + 3, z + 3, 9, seed + 1) - .5)
    x, z = x * f, z * f
    # de dentro de la cara de arriba hacia el borde y luego canto abajo
    an = [(k, 1.0) for k in np.linspace(.004, .955, 60)] + [(.975, .97), (.988, .90), (.994, .80)]
    ca = [(1.0 + .022 * (r.random() - .5) - .03 * (j % 5 == 0), .80 - 1.75 * j / 26) for j in range(1, 27)]
    V, C = [], []
    for k, (ra, al) in enumerate(an + ca):
        X_, Z_ = x * ra * m[0], z * ra * m[2]
        la = MA.ruido(X_ * 1.0 + 3 + 4 * al * (k >= len(an)), Z_ + 3, 14, seed + 3)
        h = .0042 * (MA.ruido(X_ + 3, Z_ + 3, 9, seed + 7) - .5) + .0018 * (MA.ruido(X_ + 3, Z_ + 3, 46, seed + 8) - .5) if k < len(an) else 0 * X_
        if k >= len(an):
            X_, Z_ = X_ * (1 + .030 * (la - .5)), Z_ * (1 + .030 * (la - .5))
        V.append(np.stack([X_, al * m[1] + h, Z_], 1))
        C.append(np.array((.150, .165, .200))[None] * (.72 + .62 * la)[:, None] * (1.0 if k < len(an) else .82 + .25 * (k % 3 == 0)))
    n, q = len(V), 420
    g = np.arange(n * q).reshape(n, q)
    F = np.stack([g[:-1], np.roll(g[:-1], -1, 1), np.roll(g[1:], -1, 1), g[1:]], -1).reshape(-1, 4)[:, ::-1]
    return np.concatenate(V), F.tolist(), np.clip(np.concatenate(C), 0, 1)


def monta(W, H, ruta, muestras, extra=()):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.62, .67, .78, 1), .45
    c = Cuerpo(formas('deja'))
    p, r = pose(c)
    tez(c, 'nepali', None, .8, 9, frio=.9)
    bpy.data.objects.remove(bpy.data.objects['cara'])                             # nunca se ve quién es
    o, P, F, R = prenda('deja_cuerpo', LANA('manga', (.215, .024, .026), tinte=.24, pelusa=.5), 2, .006)
    import bmesh                                                                # solo la manga: el resto de la prenda queda fuera
    b = bmesh.new()
    b.from_mesh(o.data)
    b.verts.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.verts[i] for i in np.flatnonzero(R[:, 0] > -.215)], context='VERTS')
    b.to_mesh(o.data)
    b.free()
    # el remate del muro
    mat = MA.piedra_mat()
    cant = [MA.canto(900 + i, mat) for i in range(18)]
    r_ = np.random.default_rng(12)
    tope = LOSA[1] - MITAD[1]
    for k, (h, za) in enumerate(((.075, 0), (.090, .03), (.080, -.02), (.10, .02), (.09, 0))):
        y1 = tope - sum((.075, .090, .080, .10, .09)[:k])
        x = -2.4 + r_.uniform(0, .3)
        while x < 2.4:
            l = r_.uniform(.26, .60)
            for fo in (0, 1):
                o = MA.pon(cant[r_.integers(18)], (x + l / 2, .05 + za + r_.uniform(-.03, .03) + fo * .50, y1 - h / 2 - .004 - (.020 * r_.random() if k == 0 and abs(x + l / 2 - .05) > .3 else 0)), (r_.normal(0, .025), r_.normal(0, .02), r_.normal(0, .06)), (l * 1.06, r_.uniform(.50, .60), h * 1.12))
                o.pass_index = 20
            x += l
    # otras que ya estaban: dos talladas, apoyadas detrás, y guijarros que alguien dejó
    import mathutils
    for i, (x, z_, w, h, g, inc) in enumerate(((.74, -.30, .40, .30, -12, 17),)):
        me = MA.laja(w, h, .055, 510 + i, 2, mat, 1.0)
        o = MA.pon(me, (x, -z_, tope - .005), (-np.radians(inc), 0, np.radians(g)))
        o.pass_index = 20
    for i in range(0):
        x, z_, t = r_.uniform(-.8, .9), r_.uniform(-.12, .20), r_.uniform(.016, .036)
        if abs(x - LOSA[0]) < .24:
            continue
        o = MA.pon(cant[r_.integers(18)], (x, -z_, tope + t * .25), (0, 0, r_.uniform(0, 6)), (t * 1.6, t * 1.3, t))
        o.pass_index = 20
    # la que deja: lisa, sin una letra
    V, F, C = lisa(MITAD, 5)
    o = nueva('losa', bl(V @ rot(Y, 4).T + LOSA), F)
    K.colorea(o, C)
    K.pon(o, K.material('lisa', rug=.88, atributo='tono', brillo=.12, relieve=((60, .0016), (260, .0006)), tinte=.12), 8)
    if 'sin' in extra:
        for o in list(sc.objects):
            if o.type != 'LIGHT' and o.pass_index in (1, 2, 8):
                bpy.data.objects.remove(o)
    area((-2.4, 2.9, 1.6), (0, 1.2, 0), .7, 150, (1.0, .82, .58))
    area((1.8, 2.8, -1.8), (0, 1.2, 0), 1.4, 60, (.72, .82, 1.0))
    camara(**CAM_, W=W, H=H)
    pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        S.cose_todo('deja', 'cuerpo')
    else:
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]), sys.argv[6:])
