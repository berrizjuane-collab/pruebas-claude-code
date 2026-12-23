"""mujeres.py — 1978: cuatro mujeres de una expedición, de frente, y las camisetas que la pagaron, tendidas al viento.

Interpretaciones, no retratos. Las camisetas llevan el lema tal como lo cita la web.

    python3 mujeres.py cose 0|1|2|3
    python3 mujeres.py tiende 0..4                 → simula una camiseta al viento
    python3 mujeres.py monta ../../salida/mujeres.exr W H muestras [quitan] [cara0..3]
"""
import sys

from alpinista import *
import mathutils

F_ = 'macrodetails/'
CUERPO = {F_ + 'universal-female-young-averagemuscle-averageweight': 1.0}
ELLAS = [
    dict(x=-0.02, z=0.10, giro=10, alto=0.0, formas={F_ + 'caucasian-female-young': 0.9, F_ + 'caucasian-female-old': 0.1, 'head/head-oval': 0.7, CARA + 'mouth-corner-puller': 0.35}, piel='clara',
         prenda='pluma', color=(0.52, 0.060, 0.050), pelo=(0.20, 0.095, 0.040)),
    dict(x=0.52, z=-0.10, giro=2, alto=-0.055, formas={F_ + 'caucasian-female-young': 0.75, F_ + 'asian-female-young': 0.25, 'head/head-round': 0.8, 'nose/nose-hump-incr': 0.2}, piel='curtida',
         prenda='jersey', color=(0.50, 0.43, 0.32), pelo=(0.045, 0.024, 0.016)),
    dict(x=1.05, z=0.08, giro=-6, alto=0.03, formas={F_ + 'caucasian-female-young': 0.45, F_ + 'caucasian-female-old': 0.55, 'head/head-rectangular': 0.6, CARA + 'mouth-corner-puller': 0.15}, piel='clara',
         prenda='pluma', color=(0.050, 0.120, 0.270), pelo=(0.30, 0.25, 0.20)),
    dict(x=1.57, z=-0.06, giro=-13, alto=-0.02, formas={F_ + 'caucasian-female-young': 1.0, 'head/head-diamond': 0.7, 'nose/nose-hump-incr': 0.3, CARA + 'mouth-corner-puller': 0.45}, piel='curtida',
         prenda='pluma', color=(0.62, 0.32, 0.050), pelo=(0.27, 0.145, 0.055))]
TELA = '../../cache/mujer_%s.npz'
LEMA = ('EL LUGAR DE', 'UNA MUJER', 'ESTÁ EN', 'LA CIMA')
TINTES = [('#3F5F9E', '#F0ECE0'), ('#EDE8DA', '#B8343F'), ('#B8343F', '#F0ECE0'), ('#4E8055', '#F0ECE0'), ('#E2B13C', '#22242F')]
SE_VAN = (1, 3)                                         # las dos que se lleva el viento


def formas(q):
    return dict(CUERPO, **ELLAS[int(q)]['formas'])


def pose(c, i):
    e = ELLAS[i]
    p = {'root': [('g', Y, e['giro'])], 'spine03': [('g', Y, (-3, 2, 3, -2)[i])], 'spine02': [('g', X, 2), ('g', Z, (1.5, -2, 1, -1.5)[i])],
         'neck01': [('g', X, 2)], 'neck02': [('g', Y, -e['giro'] * 0.4)], 'neck03': [('g', X, -2), ('g', Y, -e['giro'] * 0.3), ('g', Z, (-3, 4, 1, -5)[i])], 'head': [('g', Y, (-6, -3, 0, 3)[i]), ('g', X, (-3, 0, -2, -4)[i])]}
    rep = {}
    for l in 'LR':
        d, rep[l], _ = dedos(c, l, {2: (24, 30, 18), 3: (28, 32, 18), 4: (32, 34, 20), 5: (34, 34, 20)}, abre=(0, 2, 0, -2, -4), pulgar=(8, 14, 12))
        p.update(d)
    c.posa(p)
    r = np.array((e['x'], 0.835 + e['alto'], e['z'])) - c.punto('root') * (1, 0, 1)
    G = rot(Y, e['giro'])
    w = lambda q: G @ np.asarray(q, float) + r * (1, 1, 1) + (0, 0, 0)
    if i == 1:                                          # una taza de metal entre las manos
        met = {'L': (w((0.055, 0.285, 0.285)), G @ (0.7, -0.8, -0.1)), 'R': (w((-0.055, 0.285, 0.285)), G @ (-0.7, -0.8, -0.1))}
        di = {'L': ((-0.55, 0.28, 0.78), (0.72, -0.10, 0.55)), 'R': ((0.55, 0.28, 0.78), (-0.72, -0.10, 0.55))}
    elif i == 3:                                        # una mano en la cadera
        met = {'L': (w((0.235, 0.150, 0.030)), G @ (1.0, -0.1, -0.45)), 'R': (w((-0.255, -0.020, 0.060)), G @ (-0.6, -0.4, -0.7))}
        di = {'L': ((-0.55, -0.62, 0.40), (0.70, 0.30, 0.60)), 'R': ((0.02, -1, 0.10), (-1, 0, 0.1))}
    elif i == 2:                                        # de brazos cruzados
        met = {'L': (w((-0.075, 0.325, 0.262)), G @ (0.8, -0.75, 0.0)), 'R': (w((0.070, 0.275, 0.222)), G @ (-0.8, -0.75, 0.0))}
        di = {'L': ((-0.96, 0.12, -0.22), (-0.15, 0.25, 0.95)), 'R': ((0.96, 0.10, -0.24), (0.15, 0.25, 0.95))}
    else:                                               # los brazos caídos, en paz
        met = {'L': (w((0.250, -0.030, 0.075)), G @ (0.6, -0.4, -0.7)), 'R': (w((-0.245, -0.015, 0.090)), G @ (-0.6, -0.4, -0.7))}
        di = {'L': ((-0.03, -1, 0.12), (1, 0, 0.1)), 'R': ((0.03, -1, 0.14), (-1, 0, 0.1))}
    p = brazos(c, p, r, met)
    for l in 'LR':
        p = orienta(c, p, r, l, G @ di[l][0], G @ di[l][1], rep[l])
    c.posa(p, 1.0, r)
    return p, r


QUE = {str(i): (lambda c, i=i: pose(c, i)) for i in range(4)}


def corte(c, tipo):
    cu, ci = c.cab['neck01'][1], c.cab['spine05'][1]
    man = lambda W: peso(c, ['wrist.L', 'wrist.R'] + [b for b in c.orden if b.startswith(('finger', 'metacarpal'))], W)
    bra = lambda W: peso(c, [f'{b}.{l}' for b in BRAZO for l in 'LR'], W)
    q = lambda V, W: (man(W) > 0.35) | (V[:, 1] > cu + 0.045) | ((V[:, 1] < ci - 0.20) & (bra(W) < 0.5))
    g = dict(pluma=0.030, jersey=0.016)[tipo]
    pin = lambda V, W: np.maximum.reduce([(V[:, 1] > cu + 0.020) * 1.0, ((V[:, 1] < ci - 0.17) & (bra(W) < 0.5)) * 0.9, (man(W) > 0.10) * 1.0])
    return dict(quita=q, holgura=lambda V, W: g * (1 - 0.35 * bra(W)) * np.clip((cu + 0.06 - V[:, 1]) / 0.08, 0.45, 1), pin=pin, masa=0.35 if tipo == 'pluma' else 0.4, dobla=0.9 if tipo == 'pluma' else 0.5, tenso=16, crece=0.05 if tipo == 'pluma' else 0.04, quieto=20, sosten=0.35)


# ------------------------------------------------------------------ pelo
def cuero(c):
    """dónde nace el pelo, en la cabeza en reposo"""
    e = ojo_ref(c)
    zz, yy = (-0.30, -0.150, -0.115, -0.085, -0.055, -0.030, 0.0, 0.04), (-0.060, -0.055, -0.020, 0.012, 0.030, 0.050, 0.070, 0.074)
    return lambda V: ss(-0.004, 0.006, V[:, 1] - e[1] - np.interp(V[:, 2] - e[2], zz, yy)) * (V[:, 1] > e[1] - 0.07) * (np.hypot(V[:, 0], V[:, 2] - 0.045) < 0.2)


def melena(c, malla, ropa, color, largo=0.30, n=15000, raya=0.0, rizo=0.0, viento=(0.10, 0, 0.0), seed=1, grueso=0.00042, vol=0.022, m=22, sin_flequillo=False):
    """mechones que nacen en el cuero cabelludo, resbalan por la cabeza y caen sobre los hombros"""
    from scipy.spatial import cKDTree
    V, F, W = malla
    r = np.random.default_rng(seed)
    P = c.piel(V=V, W=W)
    N = normales(P, F)
    T = np.array([(f[0], f[k], f[k + 1]) for f in F for k in range(1, len(f) - 1)])
    q = cuero(c)(V)
    if sin_flequillo:                                   # asoma por debajo del gorro, no por delante
        q = q * (V[:, 2] < ojo_ref(c)[2] - 0.052)
    T = T[q[T].min(1) > 0.35]
    a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    t = T[r.choice(len(T), n, p=a / a.sum())]
    u = r.dirichlet((1, 1, 1), n)[..., None]
    p, v0, no = (P[t] * u).sum(1), (V[t] * u).sum(1), (N[t] * u).sum(1)
    e = ojo_ref(c)
    R = c.Rg['head']
    lado = np.tanh((v0[:, 0] - raya) / 0.012)
    d = np.c_[lado * 0.9, 0.25 * np.ones(n), -0.35 - 2.0 * np.clip(e[1] + 0.10 - v0[:, 1], 0, 0.1)] @ R.T
    d = d - no * (d * no).sum(1, keepdims=True) + 0.25 * no
    # mechones: cada pelo sigue a un guía
    g = r.choice(n, 260, replace=False)
    gi = cKDTree(p[g]).query(p + r.normal(size=(n, 3)) * 0.004)[1]
    ob = [(P, N)]
    for ta in ropa:
        Q, Fq, _ = lee_tela(ta)
        ob.append((Q, normales(Q, Fq)))
    ob = np.concatenate([o[0] for o in ob]), np.concatenate([o[1] for o in ob])
    ar = cKDTree(ob[0])
    capa = 0.004 + vol * r.random(n) ** 1.5
    L = largo * r.uniform(0.78, 1.08, n) / m
    fa, ej = r.random((260, 2)) * 6.28, r.normal(size=(260, 3))
    pasos, vi = [p], np.asarray(viento, float)
    for k in range(m):
        s = k / m
        d = d / np.linalg.norm(d, axis=1, keepdims=True)
        x = np.stack([np.sin(fa[gi, 0] + k * (0.55 + 1.6 * rizo)), 0 * s * np.ones(n), np.cos(fa[gi, 1] + k * (0.5 + 1.5 * rizo))], 1)
        d = 0.70 * d + 0.36 * np.array((0, -1.0, 0)) + vi * s * (0.6 + 0.4 * np.sin(fa[gi, :1])) + (0.09 + 0.75 * rizo) * x + 0.05 * r.normal(size=(n, 3))
        p = p + d / np.linalg.norm(d, axis=1, keepdims=True) * L[:, None]
        di, i = ar.query(p)
        h = ((p - ob[0][i]) * ob[1][i]).sum(1)
        pu = np.clip(capa - h, 0, 0.03) * (di < 0.07)
        p = p + ob[1][i] * pu[:, None]
        pasos.append(p)
    Q = np.stack(pasos, 1)
    s = np.linspace(0, 1, m + 1)[None, :, None]
    Q = Q + (Q[g][gi] + (Q[:, :1] - Q[g][gi][:, :1]) * (1 - 0.5 * s) - Q) * (0.62 * s ** 0.6)          # se juntan hacia la punta
    h = bpy.data.hair_curves.new('melena')
    h.add_curves([m + 1] * n)
    h.position_data.foreach_set('vector', bl(Q.reshape(-1, 3)).astype(np.float32).ravel())
    ra = h.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', np.tile(grueso * np.linspace(1, 0.45, m + 1), n).astype(np.float32))
    o = bpy.data.objects.new('melena', h)
    bpy.context.scene.collection.objects.link(o)
    K.pon(o, K.material('pelo', color, 0.42, brillo=0.55, tinte=0.35), 3)
    # debajo, el cuero cabelludo del mismo color, para que no se vea la piel entre mechones
    casquete(c, K.material('raiz', tuple(0.55 * x for x in color), 0.8, brillo=0.2, relieve=((300, 0.0015),), tinte=0.3), 3, baja=-0.14, frente=0.66, holgura=0.0008, canal=0.0006, nuca=0.45, grueso=0.0015)


def trenza(P, r0, m, idx=3):
    """tres cabos que se cruzan"""
    P = np.asarray(P, float)
    n = len(P)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    u = np.cross(T, (0, 0, 1.0)); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9
    w = np.cross(T, u)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    f = np.interp(d / d[-1], [0, .08, .82, .90, 1], [.8, 1, .72, .45, .75])[:, None] * r0
    par = []
    for k in range(3):
        a = d / (r0 * 4.6) * 2 * np.pi + k * 2 * np.pi / 3
        q = P + u * f * 0.95 * np.sin(a)[:, None] + w * f * 0.50 * np.sin(2 * a)[:, None]
        par.append(K.tubo(q, 0.72 * f[:, 0], 10))
    V, F = K.une(par)
    return K.pon(nueva('trenza', bl(V), F), m, idx, 1)


# ------------------------------------------------------------------ camisetas
def patron(nx=64, ny=70):
    """una camiseta plana, delantera y espalda unidas por las costuras → V (reposo), caras, uv"""
    x, y = np.linspace(-0.40, 0.40, nx), np.linspace(-0.68, 0.0, ny)
    XX, YY = np.meshgrid(x, y)
    ax = np.abs(XX)
    hombro = -0.16 * np.maximum(ax - 0.09, 0)
    cuerpo_ = (ax < 0.245) & (YY < hombro)
    t = (ax - 0.20) * 0.88 + (-YY) * -0.47
    manga = (ax >= 0.20) & (YY < hombro) & (YY > -0.235 - 0.05 * 0 + 0.55 * (ax - 0.245)) & (ax < 0.385 + 0.35 * (YY + 0.12))
    cuello = (XX / 0.085) ** 2 + (YY / 0.060) ** 2 < 1
    den = (cuerpo_ | manga) & ~cuello
    id_ = -np.ones((2,) + den.shape, int)
    id_[0][den] = np.arange(den.sum())
    q = den[:-1, :-1] & den[1:, :-1] & den[:-1, 1:] & den[1:, 1:]
    usa = np.zeros(den.shape, bool)
    for a in (0, 1):
        for b in (0, 1):
            usa[a:den.shape[0] - 1 + a, b:den.shape[1] - 1 + b] |= q
    id_[0] = -1; id_[0][usa] = np.arange(usa.sum())
    n = usa.sum()
    id_[1][usa] = np.arange(usa.sum()) + n
    F = []
    for i, j in zip(*np.nonzero(q)):
        f = [id_[0][i, j], id_[0][i, j + 1], id_[0][i + 1, j + 1], id_[0][i + 1, j]]
        F += [f, [k + n for k in f[::-1]]]
    # costuras: los bordes laterales y los hombros se cosen; bajo, bocamangas y cuello quedan abiertos
    from collections import Counter
    cu = Counter(tuple(sorted((f[i], f[(i + 1) % 4]))) for f in F[::2] for i in range(4))
    uv = np.c_[XX[usa], YY[usa]]
    uv = alisa_borde(np.c_[uv, np.zeros(n)], F[::2], 9)[:, :2]
    for a, b in [k for k, v in cu.items() if v == 1]:
        mx, my = np.abs(uv[[a, b], 0]).mean(), uv[[a, b], 1].mean()
        abierto = my < -0.665 or ((uv[[a, b], 0].mean() / 0.085) ** 2 + (my / 0.060) ** 2 < 1.35 and mx < 0.1) or mx > 0.335 + 0.35 * (my + 0.12)
        if not abierto:
            F.append([a, b, b + n, a + n])
    V = np.concatenate([np.c_[uv, np.full(n, 0.010)], np.c_[uv, np.full(n, -0.010)]])
    return V, F, np.concatenate([uv, uv])


def tiende(i):
    V, F, uv = patron()
    sc = vacia()
    o = nueva('camiseta', bl(V), F)
    pin = ((V[:, 1] > -0.16 * np.maximum(np.abs(V[:, 0]) - 0.09, 0) - 0.030) & (np.abs(np.abs(V[:, 0]) - 0.165) < 0.020)) * 1.0      # dos pinzas en los hombros
    tela(o, pin, masa=0.11, tenso=9, dobla=0.05, fin=46 + 5 * i, calidad=6, choque=0.003, propio=0.003)
    r = np.random.default_rng(40 + i)
    bpy.ops.object.effector_add(type='WIND', location=(0, 0, 0))
    v = bpy.context.object
    v.rotation_euler = mathutils.Vector(bl((0.62 + 0.3 * r.random(), 0.16, 0.70))).to_track_quat('Z', 'Y').to_euler()
    v.field.strength, v.field.noise, v.field.flow, v.field.seed = 1500 + 900 * r.random(), 5.0, 0.35, 5 + i
    bpy.ops.object.effector_add(type='TURBULENCE', location=(0.3 * i, 0, 0))
    v = bpy.context.object
    v.field.strength, v.field.size, v.field.seed = 260, 0.30, 11 + i
    simula(46 + 5 * i)
    P = resultado(o)
    np.savez(f'../../cache/camiseta_{i}.npz', P=P, F=np.array(F), uv=uv)
    print('camiseta', i, P.min(0), P.max(0))


def estampa(i):
    """el dibujo: una línea de montaña y el lema, a un solo color, como una serigrafía casera"""
    import os
    from PIL import Image, ImageDraw, ImageFont
    f = os.path.abspath(f'../../cache/estampa_{i}.png')
    a, b = TINTES[i]
    im = Image.new('RGB', (1600, 1360), a)
    d = ImageDraw.Draw(im)
    px = lambda x, y: ((x + 0.40) * 2000, -y * 2000)
    mo = [(-.140, -.262), (-.105, -.222), (-.085, -.232), (-.045, -.168), (-.028, -.182), (0.004, -.132), (.030, -.176), (.048, -.166), (.085, -.226), (.105, -.214), (.140, -.262)]
    d.line([px(*q) for q in mo], fill=b, width=15, joint='curve')
    fo = ImageFont.truetype(fuente(), 96)
    fo.set_variation_by_axes([700])
    y = -.292
    for l in LEMA:
        w = d.textlength(l, font=fo)
        d.text((800 - w / 2, -y * 2000), l, font=fo, fill=b, stroke_width=1, stroke_fill=b)
        if 'Á' in l:                                                          # la tilde, marcada: es lo primero que se come el pincel
            x = 800 - w / 2 + d.textlength(l[:l.index('Á')], font=fo) + 0.5 * d.textlength('Á', font=fo)
            d.line([(x - 4, -y * 2000 + 23), (x + 17, -y * 2000 + 2)], fill=b, width=13)
        y -= .054
    im.save(f)
    return f


def fuente():
    """la letra de la web (Cormorant Garamond, OFL), pasada de woff2 a ttf"""
    import glob, os
    o = os.path.abspath('../../cache/cormorant.ttf')
    if not os.path.exists(o):
        from fontTools.ttLib import TTFont
        c = [f for f in glob.glob('../../../../ochomiles-web/annapurna/fonts/*.woff2') if 'ormorant' in f and 'talic' not in f]
        f = TTFont(sorted(c)[0]); f.flavor = None; f.save(o)
    return o


ALTURA = 2.62
CUERDA = [(-3.2, 2.86, -1.05), (3.6, 2.74, -1.05)]


def cuerda(x):
    a, b = np.array(CUERDA)
    t = (np.asarray(x, float) - a[0]) / (b[0] - a[0])
    return a[1] + (b[1] - a[1]) * t - 0.26 * 4 * t * (1 - t)


def tendedero(faltan=()):
    x = np.linspace(CUERDA[0][0], CUERDA[1][0], 160)
    V, F = K.tubo(np.c_[x, cuerda(x), np.full(160, CUERDA[0][2])], 0.0055, 8)
    K.pon(nueva('cuerda', bl(V), F), K.material('cuerda', (0.55, 0.47, 0.34), 0.9, relieve=((400, 0.002),)), 9)
    ma = K.material('pinza', (0.45, 0.28, 0.14), 0.7, tinte=0.3)
    for i in range(5):
        x0 = -1.60 + 0.83 * i
        y0 = cuerda(x0) - 0.004
        for s in (-1, 1):
            V, F = K.caja((x0 + 0.165 * s, cuerda(x0 + 0.165 * s) - 0.012, CUERDA[0][2]), (0.012, 0.075, 0.018), rot(Z, 4 * s))
            if i not in faltan:
                K.pon(nueva('pinza', bl(V), F, False), ma, 9)
        if i in faltan:
            continue
        d = np.load(f'../../cache/camiseta_{i}.npz')
        P = d['P'] + bl(np.array((x0, y0 + 0.012, CUERDA[0][2])))
        o = nueva('camiseta', P, d['F'].tolist())
        ca = o.data.uv_layers.new(name='uv')
        uv, li = d['uv'], np.empty(len(o.data.loops), np.int32)
        o.data.loops.foreach_get('vertex_index', li)
        n = len(uv) // 2
        U = np.c_[(uv[li, 0] + 0.40) / 0.80, 1 + uv[li, 1] / 0.68]
        U = np.where((li >= n)[:, None], (0.5, 0.02), U)                          # la espalda va lisa
        ca.data.foreach_set('uv', U.astype(np.float32).ravel())
        m = K.material(f'algodon{i}', rug=0.9, brillo=0.1, relieve=((500, 0.0006), (60, 0.0015)), pelusa=0.2)
        nt = m.node_tree
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(estampa(i))
        nt.links.new(t.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
        K.pon(o, m, 10 + i, 1)


def acolcha(i, P, F, R, c):
    """los tabiques de la pluma: la tela se hincha entre costura y costura"""
    P = alisa(P, F, 5)
    N = normales(P, F)
    bra = np.abs(R[:, 0]) > 0.19
    y = np.where(bra, np.abs(R[:, 0]) * 1.0, R[:, 1]) / 0.062
    h = np.abs(np.sin(np.pi * y)) ** 0.55
    return P + N * (0.0115 * h - 0.003)[:, None]


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.34, 0.46, 0.75, 1), 0.75
    sol(-np.array(SOL), 3.9, (1.0, 0.84, 0.64), 1.5)
    if 'quitan' in sys.argv:
        tendedero(SE_VAN)
    else:
        tendedero()
    cs = []
    for i, e in enumerate(ELLAS):
        c = Cuerpo(formas(i))
        cs.append(c)
        pose(c, i)
        ta = TELA % i
        cu = c.cab['neck01'][1]
        _, malla = piel(c, e['piel'], lambda V: (V[:, 1] > cu - 0.06) & (np.abs(V[:, 0]) < 0.15) | (np.abs(V[:, 0]) > 0.36), frio=0.35, labios=0.35)
        cejas(c, malla, tuple(0.45 * x for x in e['pelo']), 0.0026, 1.8e6)
        ojos(c, np.array(CAM['ojo']) + ((-0.25, 0.0, 0.35, 0.1)[i], (0.05, -.02, 0.0, 0.06)[i], 0), iris=((0.10, 0.11, 0.09), (0.05, 0.028, 0.018), (0.09, 0.12, 0.16), (0.08, 0.055, 0.025))[i])
        if not __import__('os').path.exists(ta):
            continue
        P, F, R = lee_tela(ta)
        if e['prenda'] == 'pluma':
            P = acolcha(i, P, F, R, c)
            m = K.material('pluma', e['color'], 0.42, brillo=0.42, relieve=((420, 0.0004), (60, 0.0035)), tinte=0.10)
        else:
            m = K.material('jersey', rug=0.95, atributo='tono', brillo=0.08, relieve=((330, 0.0022), (90, 0.002)), tinte=0.16, pelusa=0.5)
        o = nueva('prenda', bl(alisa_borde(P, F)), F)
        o.modifiers.new('g', 'SOLIDIFY').thickness = 0.004
        K.pon(o, m, 2, 1)
        if e['prenda'] == 'jersey':                                              # una cenefa tejida en el canesú
            q = (R[:, 1] - 0.40) / 0.012
            C = np.tile(e['color'], (len(R), 1))
            an = np.arctan2(R[:, 0], R[:, 2])
            f = (np.sin(an * 22) * np.where(np.floor(q) % 2, 1, -1) > 0) & (q > 0) & (q < 6) | (np.abs(q + 1.2) < 0.5) | (np.abs(q - 7.2) < 0.5)
            C[f] = (0.17, 0.045, 0.045)
            K.colorea(o, C)
        # el cuello de la prenda
        t = np.linspace(0, 2 * np.pi, 61)
        for k in range(4 if e['prenda'] == 'pluma' else 2):
            q = np.c_[(0.077 - 0.003 * k) * np.sin(t), 0.018 + 0.021 * k - 0.030 * np.cos(t), 0.012 + (0.080 - 0.003 * k) * np.cos(t)] + c.cab['neck01']
            q = q @ c.Rg['neck01'].T + c.Tg['neck01'] + c.raiz
            V, Fv = K.tubo(q, 0.0165 if e['prenda'] == 'pluma' else 0.011, 10, False)
            K.pon(nueva('cuello', bl(V), Fv), K.material('cuello', tuple(0.9 * x for x in e['color']), 0.6, brillo=0.3, relieve=((90, 0.003),), tinte=0.1), 2, 1)
        if e['prenda'] == 'pluma':                                               # cremallera
            it = np.flatnonzero((np.abs(R[:, 0]) < 0.010) & (R[:, 2] > 0.02))
            ys = np.linspace(R[it, 1].min() + 0.02, R[it, 1].max(), 46)
            w_ = np.exp(-((R[it, 1][None] - ys[:, None]) / 0.012) ** 2) + 1e-9
            L = (w_ @ P[it]) / w_.sum(1, keepdims=True)
            L = L + (w_ @ normales(P, F)[it]) / w_.sum(1, keepdims=True) * 0.006
            for _ in range(3):
                L[1:-1] = 0.5 * L[1:-1] + 0.25 * (L[:-2] + L[2:])
            V, Fv = K.tubo(L, 0.0040, 8)
            K.pon(nueva('cremallera', bl(V), Fv), K.material('laton', (0.45, 0.36, 0.20), 0.4, metal=0.7), 4)
        # el pelo y lo que lo sujeta
        pe = K.material('trenza', e['pelo'], 0.45, brillo=0.5, relieve=((260, 0.0018), (90, 0.003)), tinte=0.35)
        lana = lambda col: K.material('lana', col, 0.95, brillo=0.1, relieve=((380, 0.0016), (90, 0.0025)), tinte=0.22, pelusa=0.4)
        cae = lambda s, la: pega(c, P, F, None, suaviza(np.vstack([en_cabeza(c, [(0.070 * s, -0.035, -0.105), (0.082 * s, -0.085, -0.085)]), en_cabeza(c, [(0.082 * s, -0.085, -0.085)])[0] + np.array([(0.022 * s, -0.09, 0.085), (0.020 * s, -0.09 - 0.5 * la, 0.125), (0.012 * s, -0.09 - la, 0.120)])]), 14), 0.026, 6)
        if i == 0:
            melena(c, malla, [ta], e['pelo'], 0.36, 15000, 0.012, 0.0, (0.16, 0.0, 0.04), 3)
        elif i == 1:
            casquete(c, pe, 3, baja=-0.30, frente=0.74, holgura=0.0055, pliegue=0.0010, canal=0.0014, nuca=0.40)
            for s in (-1, 1):
                trenza(cae(s, 0.17), 0.0165, pe)
            casquete(c, K.material('panuelo', (0.42, 0.055, 0.060), 0.85, brillo=0.12, relieve=((450, 0.0007), (45, 0.004)), tinte=0.2, pelusa=0.3), 2, baja=0.02, frente=0.54, holgura=0.013, pliegue=0.0028, nuca=0.45)
        elif i == 2:
            melena(c, malla, [ta], e['pelo'], 0.150, 15000, -0.02, 0.10, (0.05, 0.0, -0.05), 5, vol=0.016, m=18, sin_flequillo=True)
            casquete(c, lana((0.50, 0.42, 0.30)), 2, baja=-0.12, frente=0.52, holgura=0.022, canal=0.0016, nuca=0.22, bulto=lambda az, el: 0.007 * (el < 0.52 * max(0, np.cos(az)) ** 1.1 - 0.12 + 0.26) + 0.014 * np.exp(-((el - 1.35) / 0.5) ** 2))
        else:
            casquete(c, pe, 3, baja=-0.30, frente=0.74, holgura=0.0055, pliegue=0.0010, canal=0.0014, nuca=0.40)
            trenza(cae(1, 0.21), 0.0215, pe)
            casquete(c, lana((0.075, 0.13, 0.20)), 2, baja=-0.16, frente=0.60, holgura=0.017, canal=0.0016, nuca=0.22, bulto=lambda az, el: 0.007 * (el < 0.60 * max(0, np.cos(az)) ** 1.1 - 0.16 + 0.26) + 0.014 * np.exp(-((el - 1.35) / 0.5) ** 2))
        if i == 1:                                                               # la taza
            a, b = c.punto('finger2-1.L'), c.punto('finger2-1.R')
            ce = 0.5 * (c.punto('finger3-2.L') + c.punto('finger3-2.R')) - (0, 0.030, 0)
            V, Fv = torno([(0.001, 0), (0.036, 0), (0.0385, 0.004), (0.0385, 0.082), (0.0405, 0.085), (0.037, 0.086), (0.036, 0.080), (0.036, 0.066), (0.001, 0.066)], 48)
            K.pon(nueva('taza', bl(V + ce), Fv), K.material('esmalte', (0.62, 0.64, 0.62), 0.25, brillo=0.6), 4)
    cam = dict(CAM)
    for k in range(4):
        if f'cara{k}' in sys.argv:
            h = cs[k].punto('head') + (0, 0.05, 0.05)
            cam = dict(ojo=h + (np.array(CAM['ojo']) - h) * 0.6, mira=h - (0, 0.05, 0), foco=85)
    camara(**cam, W=W, H=H)
    pases(ruta, muestras)


def atrezo():
    tendedero() if 'tela' in sys.argv else None


CAM = dict(ojo=(0.28, 1.36, 4.15), mira=(0.22, 1.655, 0.0), foco=44)
SOL = (-0.66, 0.50, 0.55)

if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        i = int(sys.argv[2])
        c = Cuerpo(formas(i))
        p, r = pose(c, i)
        cose(c, p, r, f'mujer{i}', TELA % i, **corte(c, ELLAS[i]['prenda']))
    elif sys.argv[1] == 'tiende':
        tiende(int(sys.argv[2]))
    elif sys.argv[1] == 'monta':
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
