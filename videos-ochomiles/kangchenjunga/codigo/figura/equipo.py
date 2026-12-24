"""equipo.py — paños, cuellos, bolsillos, nieve prendida y posturas: lo que comparten las figuras del Chogori."""
import bpy  # antes que mathutils
import numpy as np

import cuerpo as CU
import estudio as E
import figuras as FI
import vestuario as VE
from cuerpo import Cuerpo, alcanza, curva_dedos, edad, giro, pisa
from figuras import M, _bola, _color, _hebras, _mat
from vestuario import Sastre, barrido, brazo, elipse, es_brazo, tubo

X, Y, Z = np.eye(3)
DM = lambda v: np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1) * 10            # de metros (z arriba) a los ejes del cuerpo
PUNO = {2: (62, 78, 45, 0), 3: (66, 80, 45, 0), 4: (70, 80, 45, 0), 5: (74, 80, 45, 0)}
FLOJA = {2: (18, 26, 14, 4), 3: (22, 30, 16, 0), 4: (26, 33, 18, -4), 5: (30, 36, 20, -8)}


def _E():
    return E


def _tronco(c, incl=(0, 0, 0), giro_=0, lado=0, cuello=(0, 0), cabeza=(0, 0, 0)):
    """columna: inclinación hacia delante repartida (baja, media, alta), torsión, caída lateral; cabeza = (asentir, girar, ladear)"""
    for b, a in zip(('spine05', 'spine03', 'spine01'), incl):
        c.gira(b, giro(X, a) @ giro(Y, giro_ / 3) @ giro(Z, lado / 3))
    for b, a in zip(('neck01', 'neck02'), cuello):
        c.gira(b, giro(X, a))
    a, g, l = cabeza
    c.gira('head', giro(Y, g) @ giro(X, a) @ giro(Z, l))


def _cadera(c, incl=0, gira=0, lado=0):
    c.gira('root', giro(Y, gira) @ giro(X, incl) @ giro(Z, lado))


def _ojos(c, arriba, lado):
    for s in 'LR':
        c.gira(f'eye.{s}', giro(X, -arriba) @ giro(Y, lado))


def _pie(c, lado, d, rodilla, pie):
    s = 1 if lado == 'L' else -1
    pisa(c, lado, c.pos(f'upperleg01.{lado}') + np.array(d, float), rodilla, pie)


def tejer(mat, escala=260, hondo=.5, dist=.0012):
    """la trama de un paño: dos ondas cruzadas en el relieve, encima del grano"""
    import bpy
    nt = mat.node_tree
    b = nt.nodes['Principled BSDF']
    co, w1, w2, ad, bu = (nt.nodes.new(k) for k in ('ShaderNodeTexCoord', 'ShaderNodeTexWave', 'ShaderNodeTexWave', 'ShaderNodeMath', 'ShaderNodeBump'))
    w1.bands_direction, w2.bands_direction = 'DIAGONAL', 'Z'
    for w in (w1, w2):
        w.inputs['Scale'].default_value, w.inputs['Distortion'].default_value, w.inputs['Detail'].default_value = escala, 1.2, 2
        nt.links.new(co.outputs['Object'], w.inputs['Vector'])
    nt.links.new(w1.outputs['Fac'], ad.inputs[0])
    nt.links.new(w2.outputs['Fac'], ad.inputs[1])
    bu.inputs['Strength'].default_value, bu.inputs['Distance'].default_value = hondo, dist
    nt.links.new(ad.outputs[0], bu.inputs['Height'])
    nt.links.new(bu.outputs['Normal'], b.inputs['Normal'])
    return mat


def cuello_alto(c, V, r, G, objs, mat, alto=.62, abre=.18, grueso=.045, abierto=.35, seed=0):
    """un cuello de chaqueta: nace del borde del escote y sube abriéndose; por delante deja un hueco"""
    E = _E()
    ib = VE.borde(V, G, lambda b: r[b, 1].mean() > 3.6)
    P, q = V[ib], r[ib]
    an = np.arctan2(q[:, 0], q[:, 2] - .15)
    i0 = np.argsort(an)
    P, an = P[i0], an[i0]
    f = np.linspace(-np.pi, np.pi, 97)
    B = np.stack([np.interp(f, np.r_[an - 2 * np.pi, an, an + 2 * np.pi], np.tile(P[:, k], 3)) for k in range(3)], -1)
    B = E.suaviza(B, [[i, i + 1] for i in range(96)], 6)
    R, t = c.R['neck01'], c.t['neck01']
    up = R @ np.array((0, 1, .10))
    ce = B.mean(0)
    out = B - ce
    out -= np.outer(out @ up, up)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    m = 9
    V_, k = [], np.linspace(0, 1, m)
    h = alto * (1 - .30 * np.exp(-(f / .5) ** 2)) * (1 + .05 * np.sin(3 * f + seed))
    for q_ in k:
        V_.append(B + up * (h * q_)[:, None] + out * (abre * np.sin(q_ * 2.2) - .06 * q_) - up * .03 + out * (.018 * np.sin(9 * f + 3 * q_ + seed) * q_)[:, None])
    V_ = np.concatenate(V_)
    ok = [i for i in range(96) if abs(f[i] + .03) > abierto * .5]
    F = [[a * 97 + i, a * 97 + i + 1, (a + 1) * 97 + i + 1, (a + 1) * 97 + i] for a in range(m - 1) for i in ok]
    o = E.malla('cuello', M(V_), F, mat, sub=1)
    o.modifiers.new('g', 'SOLIDIFY').thickness = grueso * .1
    objs.append(o)
    return V_, F


def parche(arbol, desde, dir_, lado, alto_, ejes, mat, nombre='bolsillo', bulto=.006, objs=None, n=14):
    """una pieza cosida encima: se proyecta sobre la prenda. ejes = (derecha, arriba) en metros"""
    from mathutils import Vector
    E = _E()
    V = []
    for b in np.linspace(-1, 1, n):
        for a in np.linspace(-1, 1, n):
            p = desde + ejes[0] * a * lado + ejes[1] * b * alto_
            h = arbol.ray_cast(Vector(p), Vector(dir_), .6)
            q = np.array(h[0]) if h[0] is not None else (V[-1] if V else p)
            V.append(q - np.asarray(dir_) * (bulto * (1 - max(abs(a), abs(b)) ** 6) + .0025))
    V = E.suaviza(np.array(V), [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(n - 1) for i in range(n - 1)], 2)
    F = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(n - 1) for i in range(n - 1)]
    o = E.malla(nombre, V, F, mat, sub=1)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .0025
    if objs is not None:
        objs.append(o)
    return V


def botones(arbol, pts, dir_, r, mat, objs):
    from mathutils import Vector
    for p in pts:
        h = arbol.ray_cast(Vector(p), Vector(dir_), .6)
        if h[0] is not None:
            objs.append(_bola('boton', np.array(h[0]) - np.asarray(dir_) * .002, r, mat, (1, 1, .35), Vector(-np.asarray(dir_)).to_track_quat('Z', 'Y')))


def nevada(mat, k=.5, escala=90, sesgo=.35):
    """nieve prendida: se posa en lo que mira hacia arriba, a manchas"""
    nt = mat.node_tree
    b = nt.nodes['Principled BSDF']
    ge, se, no, ma, ra, mi = (nt.nodes.new(q) for q in ('ShaderNodeNewGeometry', 'ShaderNodeSeparateXYZ', 'ShaderNodeTexNoise', 'ShaderNodeMath', 'ShaderNodeValToRGB', 'ShaderNodeMix'))
    co = nt.nodes.new('ShaderNodeTexCoord')
    no.inputs['Scale'].default_value, no.inputs['Detail'].default_value, no.inputs['Roughness'].default_value = escala, 8, .7
    nt.links.new(co.outputs['Object'], no.inputs['Vector'])
    nt.links.new(ge.outputs['Normal'], se.inputs[0])
    ma.operation = 'MULTIPLY_ADD'
    nt.links.new(se.outputs['Z'], ma.inputs[0])
    ma.inputs[1].default_value = sesgo
    nt.links.new(no.outputs['Fac'], ma.inputs[2])
    e = ra.color_ramp.elements
    e[0].position, e[1].position = 1 - k, min(1 - k + .10, 1)
    nt.links.new(ma.outputs[0], ra.inputs['Fac'])
    mi.data_type = 'RGBA'
    act = b.inputs['Base Color']
    if act.is_linked:
        nt.links.new(act.links[0].from_socket, mi.inputs['A'])
    else:
        mi.inputs['A'].default_value = act.default_value
    mi.inputs['B'].default_value = (.86, .89, .95, 1)
    nt.links.new(ra.outputs['Color'], mi.inputs['Factor'])
    nt.links.new(mi.outputs['Result'], act)
    return mat


def escarcha(objs, arbol, centro, radio, n, r, rng, arriba=(0, 0, 1), sesgo=.25):
    """copos pegados a la ropa, el pelo y las cejas"""
    from mathutils import Vector
    ma = _mat('copo', (.90, .93, .98), .6, sss=.3)
    k = 0
    P = []
    for _ in range(n * 6):
        d = rng.normal(0, 1, 3)
        d /= np.linalg.norm(d)
        p = centro + d * radio * 1.4
        h = arbol.ray_cast(Vector(p), Vector(-d), radio * 2)
        if h[0] is None or np.array(h[1]) @ np.asarray(arriba) < sesgo - rng.random() * .8:
            continue
        P.append((np.array(h[0]), np.array(h[1])))
        k += 1
        if k >= n:
            break
    import bpy
    import bmesh
    m = bpy.data.meshes.new('copos')
    bm = bmesh.new()
    from mathutils import Matrix
    for p, nn in P:
        q = r * rng.lognormal(0, .5)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=q, matrix=Matrix.Translation(Vector(p + nn * q * .3)) @ Matrix.Diagonal((*rng.uniform(.6, 1.4, 3), 1)))
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new('copos', m)
    bpy.context.scene.collection.objects.link(o)
    m.materials.append(ma)
    m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    objs.append(o)


def plumon(s, E, nombre, mat, filtro, sobra, veces=2, paso=.50, hondo=.13, seed=0, de='tights', liso=3):
    r, P, G = s.corte(filtro, sobra, veces, liso, de, True)
    v = VE.plumas(r, P[36], G, paso, hondo, seed=seed)
    o = E.malla(nombre, M(v), G, mat, sub=1)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .003
    return o, r, v, G


def escalador(s, E, objs, col, gorro_=None, capucha=False, mochila=None, seed=0, paso=.58, hondo=.15, casco=None, botas=(.05, .05, .06), guantes=(.03, .03, .035), pant=None, sobra=.34, arnes=None):
    """un cuerpo vestido de altura sin simular tela: el plumón ya trae sus cámaras. Devuelve las mallas para apoyar cosas encima"""
    c = s.c
    o = objs.setdefault('ropa', [])
    m1 = nevada(_mat('plumon', col, .45, sheen=.3, brillo=.45), .30, 45, .30)
    m2 = nevada(_mat('pantalon', pant or col, .5, sheen=.3), .27, 45, .30)
    b1, r, v, G = plumon(s, E, 'plumon', m1, VE.torso_y_brazos(-1.05, 4.5, .10), lambda q: sobra + .06 * es_brazo(q), 2, paso, hondo, seed)
    b2, r2, v2, G2 = plumon(s, E, 'pantalon', m2, VE.piernas(.35, -7.1), lambda q: sobra * .78, 2, paso * 1.15, hondo * .8, seed + 3)
    o += [b1, b2]
    cuello_alto(c, v, r, G, o, m1, .75, .22, .12, .3, seed)
    gu = _mat('guante', guantes, .6, sheen=.2)
    r3, P3, G3 = s.corte(lambda q: brazo(q)[0].min() > 1.80 and es_brazo(q).all(), lambda q: .13 + .10 * np.clip(2.05 - brazo(q)[0], 0, .3) / .3, 1, 5, 'body', True, 5)
    o.append(E.malla('guantes', M(P3[36]), G3, gu, sub=1))
    bo = nevada(_mat('bota', botas, .55), .30, 60, .30)
    su = _mat('suela', (.018, .018, .020), .8)
    for l in 'LR':
        o += VE.bota(c, l, bo, su, .20, -6.6)
    cabeza = objs.setdefault('tocado', [])
    if gorro_:
        rr, vg, GG = VE.de_cabeza(c, lambda q: (q[:, 1] > np.where(q[:, 2] > .85, 6.13, np.where(q[:, 2] > .45, 5.90, 5.30))).all(), .15, 1, 6)
        k = E.malla('gorro', M(vg), GG, nevada(tejer(_mat('gorro', gorro_, .95, sheen=.7), 110, 1.0, .003), .30, 60, .3), sub=1)
        k.modifiers.new('g', 'SOLIDIFY').thickness = .006
        cabeza.append(k)
    if capucha:
        def f(q):
            x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
            return ((z < np.where(y > 6.3, 1.05, np.where(y > 5.0, .70, .62))) & (y > np.where(z > .2, 4.75, 4.2))).all()
        rr, vv, GG = VE.de_cabeza(c, f, lambda q: .44 + .14 * np.clip(.4 - q[:, 2], 0, 1), 2, 8)
        vv = VE.plumas(rr, vv, GG, .60, .10, .02, seed + 5)
        k = E.malla('capucha', M(vv), GG, m1, sub=1)
        k.modifiers.new('g', 'SOLIDIFY').thickness = .012
        cabeza.append(k)
    if casco:
        rr, vv, GG = VE.de_cabeza(c, lambda q: (q[:, 1] > np.where(q[:, 2] > .85, 6.16, np.where(q[:, 2] > .1, 6.02, 5.70))).all(), .34, 2, 30)
        k = E.malla('casco', M(vv), GG, _mat('casco', casco, .30, brillo=.6), sub=1)
        k.modifiers.new('g', 'SOLIDIFY').thickness = .008
        cabeza.append(k)
    R = c.R['spine02']
    ej = [M(R[:, k] * 10) for k in range(3)]                                    # derecha, arriba, delante
    if arnes:
        ar = _mat('arnes', arnes, .7)
        for b_, alto_ in (('spine05', .42),):
            r5, P5, G5 = s.corte(lambda q: q[:, 1].min() > -.55 and q[:, 1].max() < .45 and not es_brazo(q).any(), sobra + .17, 1, 4, 'tights', True)
            o.append(E.malla('cinturon', M(P5[36]), G5, ar, sub=1))
        for y0 in (-1.55,):
            r5, P5, G5 = s.corte(lambda q: q[:, 1].min() > y0 - .35 and q[:, 1].max() < y0 + .35, sobra * .78 + .16, 1, 3, 'tights', True)
            o.append(E.malla('perneras', M(P5[36]), G5, ar, sub=1))
    if mochila:
        mo = nevada(_mat('mochila', mochila, .7, tejido=300, sheen=.2), .36, 40, .35)
        ce = M(c.pos('spine02')) - ej[2] * .235 + ej[1] * .035
        o.append(VE.caja('mochila', ce, ej, (.150, .245, .105), mo, 2, .06))
        o.append(VE.caja('tapa', ce + ej[1] * .235 + ej[2] * .01, ej, (.150, .070, .115), mo, 2, .05))
        for x in (-.075, .075):
            t = np.linspace(0, 1, 12)
            P = ce + ej[0] * x + np.outer(.27 - .55 * t, ej[1]) - np.outer(.112 + .012 * np.sin(np.pi * t), ej[2])
            V, F = barrido(P, elipse(.012, .003, 8), np.tile(-ej[2], (12, 1)))
            o.append(E.malla('correa', V, F, _mat('correa', (.02, .02, .022), .7)))
    return dict(r=r, v=v, G=G, r2=r2, v2=v2, G2=G2, ej=ej)


def frontal(objs, c, E, enciende=0, col=(1.0, .93, .80)):
    """una linterna frontal, con su haz si está encendida. → (posición, dirección)"""
    import bpy
    cb = VE.Cabeza(c)
    P = cb.anillo(cb.o[1] + .62, .40, .12, 90)
    V, F = barrido(P, elipse(.012, .10, 12), np.tile((0., 1., 0.), (90, 1)), cierra=True)
    objs['tocado'].append(E.malla('cinta', cb.a_mundo(V), F, _mat('cinta', (.02, .02, .025), .8)))
    p = cb.a_mundo(np.array((0, cb.o[1] + .72, cb.frente + .30)))
    d = M(c.R['head'] @ np.array((0, -.50, .87)) * 10)
    ej = [M(c.R['head'][:, k] * 10) for k in range(3)]
    objs['tocado'].append(VE.caja('linterna', p, ej, (.032, .022, .018), _mat('linterna', (.05, .05, .055), .4)))
    objs['luz'] = [_bola('foco', p + ej[2] * .018 - ej[1] * .004, .014, _mat('foco', (1, 1, 1), .2, emite=(*col, 60 if enciende else 0)), (1, .5, 1))]
    if enciende:
        L = bpy.data.lights.new('haz', 'SPOT')
        L.energy, L.color, L.spot_size, L.spot_blend, L.shadow_soft_size = enciende, col, 1.25, .7, .012
        o = bpy.data.objects.new('haz', L)
        bpy.context.scene.collection.objects.link(o)
        E.mira(o, p + d * .045, p + d)
    return p, d


def capucha_piel(c, objs, mat, pelo=(.20, .15, .10), largo=.30, n=9000, seed=3, viento=(-.10, -.25, 0), hondo=.30, abre=.0):
    """la capucha puesta, con sus arrugas y el ribete de piel helado alrededor de la cara"""
    E = _E()
    def cap(q):
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        return ((z < np.where(y > 6.35, 1.12 - abre, np.where(y > 5.0, .74 - abre, .60))) & (y > np.where(z > .2, 4.70, 4.15))).all()
    rr, vv, GG = VE.de_cabeza(c, cap, lambda q: hondo + .16 * np.clip(.4 - q[:, 2], 0, 1) + .10 * np.clip(q[:, 1] - 6.0, 0, 1), 2, 8)
    nn = E.normales(vv, GG)
    fr = .034 * np.sin(6 * rr[:, 1] + 5 * rr[:, 2] + seed) + .024 * np.sin(11 * rr[:, 2] - 7 * rr[:, 1] + 2 * rr[:, 0] + 2 * seed) + .016 * np.sin(17 * rr[:, 1] + 9 * rr[:, 0])
    vv = vv + nn * fr[:, None]
    k = E.malla('capucha', M(vv), GG, mat, sub=1)
    k.modifiers.new('g', 'SOLIDIFY').thickness = .010
    objs.append(k)
    fh = c.R['head'] @ np.array((0, 0, 1))
    ib = VE.borde(vv, GG)
    k0 = next(i for i in range(len(ib)) if rr[ib[i], 2] < .1)
    ib = [i for i in ib[k0:] + ib[:k0] if rr[i, 2] > .30 - abre and rr[i, 1] > 4.95]
    if n:
        VE.piel_de_borde(objs, vv, GG, ib, fh, pelo, largo, n, .00024, seed, viento, (.55, .56, .58))
    return vv, GG
