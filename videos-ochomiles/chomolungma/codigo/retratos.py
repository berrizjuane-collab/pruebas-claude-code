"""retratos.py — las figuras del video, vestidas, iluminadas y encuadradas. Cada una es un estudio aparte.

    python3 retratos.py NOMBRE telas
    python3 retratos.py NOMBRE render ANCHO SALIDA.png [muestras]
"""
import os
import sys

import bpy  # antes que mathutils
import numpy as np

import cuerpo as CU
import elenco as EL
import figuras as FI
import vestuario as VE
from cuerpo import giro
from figuras import M, _bola, _color, _hebras, _mat
from vestuario import Sastre, barrido, brazo, elipse, es_brazo, tubo

DM = lambda v: np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1) * 10            # de metros (z arriba) a los ejes del cuerpo


def _E():
    import estudio
    return estudio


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


# ------------------------------------------------------------------ Mallory, 1924
def ropa_mallory(c=None):
    c = c or FI.con_memoria(EL.mallory)
    s = Sastre(c, 'mallory')
    def sobra(r):
        t, _ = brazo(r)
        b = es_brazo(r)
        return np.where(b, .26 + .10 * np.clip(t - .3, 0, 1.5), .34 + .10 * np.clip(2 - r[:, 1], 0, 2))
    p = s.corte(VE.torso_y_brazos(-1.0, 4.62, .05), sobra, 1)
    def peso(r):
        t, _ = brazo(r)
        return np.maximum(np.clip((r[:, 1] - 3.95) / .35, 0, 1) * (~es_brazo(r)), es_brazo(r) * np.clip((t - 1.80) / .10, 0, 1) * .6)
    v = s.cose('chaqueta', p, peso, n=64, masa=.28, tension=14, flexion=.55, holgura=.07, dist=.005, calidad=5)
    return c, s, dict(chaqueta=(v, p[0], p[2]))


CAMARAS = dict(mallory=dict(az=10, alt=1, dist=2.95, lente=88))


def monta_mallory():
    import bpy
    from mathutils import Vector
    E = _E()
    c, s, ropa = ropa_mallory()
    sc = E.nuevo(1)
    objs = {}
    cab = FI.cabeza_y_manos(c, E, objs, arr=.35, base=(.47, .265, .185), manos=(.46, .25, .17), pelo='corto', negro_=(.075, .042, .022), ceja=1.25, barba=.30, frio=.35, canas=0)
    o = objs['ropa'] = []
    gab = tejer(_mat('gabardina', (.205, .180, .118), .72, sheen=.25), 330, .35, .0008)
    v, r, G = ropa['chaqueta']
    ch = E.malla('chaqueta', v, G, gab, sub=2)
    ch.modifiers.new('g', 'SOLIDIFY').thickness = .003
    o.append(ch)
    vd = DM(v)
    cuello_alto(c, vd, r, G, o, gab, .70, .26, .05, .55)
    lana = tejer(_mat('bufanda', (.165, .060, .045), .95, sheen=.6), 34, .45, .003)
    VE.bufanda(c, o, lana, 2.0, .52, .13, 4, .78, (.74, .86))
    # tapeta, botones y bolsillo del pecho
    A = E.arbol([(v, G)])
    R = c.R['spine01']
    der, arr, fre = (M(R[:, k] * 10) for k in range(3))
    pe = M(c.pos('spine01'))
    cu = _mat('cuerno', (.045, .026, .016), .35)
    cent = pe + fre * .5 + der * .010
    parche(A, cent + arr * -.13, -fre, .024, .30, (der, arr), gab, 'tapeta', .003, o, 26)
    botones(A, [cent + arr * q for q in (.085, -.02, -.125, -.23)], -fre, .0095, cu, o)
    bol = pe + fre * .5 + der * .118 + arr * -.055
    parche(A, bol, -fre, .062, .070, (der, arr), gab, 'bolsillo', .010, o)
    # el casco de cuero forrado de piel, abierto por delante
    def casco(q):
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        return ((y > np.where(z > .80, 6.27, np.where(z > .52, 5.95, 4.98))) & (z < np.where(y < 5.95, .62, 9))).all()
    cuero = _mat('cuero', (.115, .058, .030), .48, brillo=.45, tejido=260)
    rr, vv, GG = VE.de_cabeza(c, casco, lambda r: .11 + .05 * np.clip(6.0 - r[:, 1], 0, 1))
    k = E.malla('casco', M(vv), GG, cuero, sub=1)
    k.modifiers.new('g', 'SOLIDIFY').thickness = .006
    objs['casco'] = [k]
    ib = VE.borde(vv, GG)
    fh = c.R['head'] @ np.array((0, 0, 1))
    VE.piel_de_borde(objs['casco'], vv, GG, ib, fh, (.30, .21, .13), .20, 5200, .00026, 2, (0, -.3, 0), (.12, .075, .045))
    cb = VE.Cabeza(c)
    VE.gafas_redondas(cb, objs['casco'], cb.o[1] + .82, .12, .20, .33, .235)
    # la foto: un rectángulo que se dejará sin pintar
    R_ = lambda b_, f=True: c.pos(b_ + '.R', f)
    pal = CU.normal_palma(c, 'R')
    dm_ = R_('finger3-3') - R_('finger3-1', False)
    ar_ = dm_ / np.linalg.norm(dm_) + np.array((0, .55, 0))
    ar_ /= np.linalg.norm(ar_)
    n_ = pal - ar_ * (pal @ ar_)
    n_ /= np.linalg.norm(n_)
    la_ = np.cross(ar_, n_)
    ye = (R_('finger2-3') + R_('finger3-3') + R_('finger4-3')) / 3
    q = ye + n_ * .115 + ar_ * .22
    foto = [M(q + a_ * la_ * .43 + b_ * ar_ * .58) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    ce = M(q)
    objs['foto'] = [E.malla('foto', np.array(foto), [[0, 1, 2, 3]], _mat('papel', (.75, .72, .64), .6))]
    objs['foto'][0].modifiers.new('g', 'SOLIDIFY').thickness = .0006
    # piolet en la mano izquierda
    pi = objs['piolet'] = []
    m = c.pos('finger3-1.L') * .5 + c.pos('finger3-2.L', True) * .5
    VE.piolet(pi, M(m) + np.array((0, 0, .03)), (.03, -.02, -1), .9, (1, -.3, 0))
    cara = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
    # luz de altura velada por la niebla: un sol bajo y tibio a la izquierda, el cielo frío por todas partes, la nieve que devuelve
    E.luz(cara + (-1.7, -1.5, .95), cara + (0, 0, -.2), 105, .55, (1.0, .84, .64))
    E.luz(cara + (1.5, .9, .9), cara, 46, 1.0, (.62, .76, 1.0))
    E.luz(cara + (.4, -1.8, -1.6), cara + (0, 0, -.2), 16, 1.8, (.72, .82, 1.0))
    E.ambiente((.46, .54, .68), .42)
    a = cara + np.array((.165, 0, -.150))
    cam = E.camara(a=a, **CAMARAS['mallory'])
    g = dict(cara=cara, ojo_d=M(c.pos('eye.R', True)), ojo_i=M(c.pos('eye.L', True)), boca=M(c.pos('oris04.L')), mano=M(c.pos('finger3-1.R')), yema=M(ye), bolsillo=bol - fre * .45, **{f'foto{i}': p for i, p in enumerate(foto)})
    return c, sc, objs, cam, g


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


# ------------------------------------------------------------------ Junko Tabei, 1975
CAMARAS['tabei'] = dict(az=-6, alt=-3, dist=1.42, lente=100)


def monta_tabei():
    from mathutils import Vector
    E = _E()
    c = FI.con_memoria(EL.tabei)
    s = Sastre(c, 'tabei')
    sc = E.nuevo(1)
    rng = np.random.default_rng(1975)
    objs = {}
    cab = FI.cabeza_y_manos(c, E, objs, arr=.42, base=(.44, .235, .15), pelo='corto', con_manos=False, ceja=.80, frio=.34, canas=0)
    o = objs['ropa'] = []
    plu = nevada(_mat('plumon', (.30, .030, .038), .42, sheen=.3, brillo=.5), .47, 60, .30)
    ob, r, v, G = plumon(s, E, 'plumon', plu, VE.torso_y_brazos(-.9, 4.40, .10), lambda r: .42 + .10 * es_brazo(r), 2, .62, .17)
    o.append(ob)
    cuello_alto(c, v, r, G, o, plu, .60, .30, .14, .5, 3)
    # la capucha, echada hacia atrás hasta media cabeza, con su ribete de piel
    def capucha(q):
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        return ((y > np.where(z > .30, 6.55, np.where(z > .0, 5.0, 4.35))) & (z < np.where(y > 6.2, .85, np.where(y > 5.2, .42, .30)))).all()
    rr, vv, GG = VE.de_cabeza(c, capucha, lambda r: .40 + .22 * np.clip(.4 - r[:, 2], 0, 1), 2, 8)
    vv = VE.plumas(rr * (1, 1.0, 1), vv, GG, .62, .10, .02, 5)
    k = E.malla('capucha', M(vv), GG, plu, sub=1)
    k.modifiers.new('g', 'SOLIDIFY').thickness = .012
    objs['capucha'] = [k]
    fh = c.R['head'] @ np.array((0, 0, 1))
    VE.piel_de_borde(objs['capucha'], vv, GG, VE.borde(vv, GG), fh, (.33, .25, .17), .52, 11000, .00030, 3, (.10, -.25, 0), (.66, .62, .56))
    # gorro de lana
    def gorro(q):
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        return (y > np.where(z > .85, 6.13, np.where(z > .45, 5.95, 5.55))).all()
    lan = nevada(tejer(_mat('gorro', (.055, .085, .20), .95, sheen=.7), 150, 1.0, .003), .40, 70, .30)
    rr, vg, GG = VE.de_cabeza(c, gorro, .13, 2, 6)
    nn = E.normales(vg, GG)
    an = np.arctan2(rr[:, 0], rr[:, 2] - .35)
    vg = vg + nn * (.020 * np.abs(np.sin(an * 34)) * np.sign(((vg - vg.mean(0)) * nn).sum()))[:, None]
    k = E.malla('gorro', M(vg), GG, lan, sub=1)
    k.modifiers.new('g', 'SOLIDIFY').thickness = .005
    objs['capucha'].append(k)
    cb = VE.Cabeza(c)
    VE.gafas_nieve(cb, objs['capucha'], cb.o[1] + .74, .10, .26, (.42, .40, .36), (.10, .045, .012), (.20, .03, .035), .27, .90)
    # mechones que se escapan del gorro
    p, r_, n_ = cab['p'], cab['r'], cab['n']
    ra = np.nonzero((np.abs(r_[:, 0]) > .50) & (r_[:, 1] > 5.72) & (r_[:, 1] < 6.05) & (r_[:, 2] > .45) & (r_[:, 2] < 1.0))[0]
    R = c.R['head']
    me = []
    for i in rng.choice(ra, 420):
        q = p[i] + n_[i] * .03
        sg = np.sign(r_[i, 0])
        d = R @ np.array((sg * .30, -.85, .28)) + rng.normal(0, .12, 3)
        L_ = rng.uniform(.5, 1.05)
        li = [q]
        for j in range(12):
            d = d + R @ np.array((-.05 * sg, -.05, .02 * np.sin(j * .7 + i))) + rng.normal(0, .03, 3)
            q = q + d / np.linalg.norm(d) * L_ / 12
            li.append(q)
        me.append(M(np.array(li)))
    objs['pelo'].append(_hebras('mechones', me, .00026, _mat('pelo2', (.014, .011, .011), .32, brillo=.6)))
    cara = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
    A = E.arbol([(M(vv), GG if False else [f for f in GG if max(f) < len(vv)]), (M(v), G), (M(vg), GG)])
    escarcha(objs['ropa'], A, cara + (0, .03, .03), .17, 700, .0008, rng, (0, -.2, 1), .05)
    r3 = cab['r']                                                               # en la cara, solo lo que se queda en cejas, pestañas y pómulos
    zo = [q for q in cab['Q'] if (np.abs(np.abs(r3[q, 0]) - .28) < .17).all() and (np.abs(r3[q, 1] - 5.94) < .05).all() and r3[q, 2].min() > .9]
    A2 = E.arbol([(M(cab['p']), zo)])
    escarcha(objs['ropa'], A2, cara, .12, 46, .00045, rng, (0, -1, .2), .0)
    # luz: la nieve abierta encima de ella; todo rebota
    E.luz(cara + (-1.15, -.75, 1.25), cara, 46, .35, (1.0, .93, .82))
    E.luz(cara + (1.5, .3, .5), cara, 22, .8, (.58, .74, 1.0))
    E.luz(cara + (0, -.8, -1.0), cara, 5, 1.2, (.80, .88, 1.0))
    E.ambiente((.50, .62, .84), .24)
    cam = E.camara(a=cara + np.array((.085, 0, .012)), **CAMARAS['tabei'])
    g = dict(cara=cara, ojo_d=M(c.pos('eye.R', True)), ojo_i=M(c.pos('eye.L', True)), boca=M(c.pos('oris04.L')))
    return c, sc, objs, cam, g


# ------------------------------------------------------------------ gente de montaña: plumón, botas, arnés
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


# ------------------------------------------------------------------ la cascada del Khumbu, desde dentro de una grieta
def _ruido(shape, celda, seed, oct=4):
    import cv2
    rng = np.random.default_rng(seed)
    out, a, t = np.zeros(shape, 'f4'), 1.0, 0
    for k in range(oct):
        n = [max(2, int(np.ceil(q / max(celda[i] / 2 ** k, 1.0))) + 3) for i, q in enumerate(shape)]
        g = cv2.resize(rng.random(n).astype('f4'), (int(n[1] * shape[1] / (n[1] - 2)), int(n[0] * shape[0] / (n[0] - 2))), interpolation=cv2.INTER_CUBIC)[:shape[0], :shape[1]]
        out += a * g
        t += a
        a *= .5
    return out / t


CAMARAS['doctor'] = dict(az=0, alt=0, dist=1, lente=34)


def monta_doctor():
    import cv2
    from mathutils import Vector
    E = _E()
    c = FI.con_memoria(EL.doctor)
    s = Sastre(c, 'doctor')
    sc = E.nuevo(1)
    objs = {}
    FI.cabeza_y_manos(c, E, objs, arr=.4, base=(.36, .19, .115), pelo='corto', con_manos=False, canas=0)
    escalador(s, E, objs, (.34, .060, .030), casco=(.62, .60, .56), pant=(.030, .035, .060), arnes=(.03, .16, .30), seed=2, sobra=.30, hondo=.12, paso=.52)
    foco, dfoco = frontal(objs, c, E, 130)
    # la persona, en su sitio: de rodillas en el labio izquierdo, mirando hacia el otro lado (+x)
    pies = min(o[:, 2].min() for o in (M(c.V),))
    rod = M(c.pos('lowerleg01.R'))
    mano = (M(c.pos('finger3-1.R')) + M(c.pos('finger3-1.L'))) / 2
    LABIO, Y0, Z0 = -1.02, 5.2, 4.10
    from mathutils import Matrix
    giro_ = Matrix.Rotation(np.radians(82), 4, 'Z')                             # su −y (delante) pasa a +x
    base = np.array((rod[0], rod[1], pies))
    T = Matrix.Translation(Vector((LABIO - .72, Y0, Z0 + .05))) @ giro_ @ Matrix.Translation(Vector(-base))
    for o in list(bpy.context.scene.objects):
        o.matrix_world = T @ o.matrix_world
    pt = lambda p: np.array(T @ Vector(p))
    mano, cara, foco = pt(mano), pt(M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))), pt(foco)
    # el hielo: dos paredes de láminas, con sus labios de nieve y sus bloques
    ny, nz = 420, 420
    yy, tt = np.meshgrid(np.linspace(-1.5, 30, ny), np.linspace(0, 1, nz), indexing='ij')
    hielo = _mat('hielo', None, .46, 'col', sss=.35, brillo=.45)
    hielo.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value = (.25, .6, 1.0)
    hielo.node_tree.nodes['Principled BSDF'].inputs['Subsurface Scale'].default_value = .30
    objs['hielo'] = []
    for lado in (-1, 1):
        n1, n2, n3 = _ruido((ny, nz), (70, 120), 11 + lado), _ruido((ny, nz), (18, 60), 21 + lado), _ruido((ny, nz), (26, 9), 31 + lado, 3)
        techo = Z0 + (.0 if lado < 0 else -.16) + .85 * (_ruido((ny, 4), (55, 9), 41 + lado, 3)[:, :1] - .5) * np.clip(np.abs(yy[:, :1] - Y0) / 1.6 - .5, 0, 1)
        z = -3.0 + (techo + 3.0) * np.clip(tt / .80, 0, 1)
        fuera = np.clip((tt - .80) / .20, 0, 1)                                 # el labio dobla y sigue hacia fuera, en nieve
        ancho = 1.02 + .035 * (yy - Y0) * 0 + .20 * np.sin(yy * .55 + lado) * np.clip(np.abs(yy - Y0) / 2 - .4, 0, 1) + .30 * np.clip((techo - z) / 7, 0, 1)
        fac = np.abs(n2 - .5) * 2
        x = lado * (ancho + .85 * (n1 - .5) * np.clip((techo - z) / 1.2, 0, 1) + .30 * (fac ** .8 - .4) * np.clip((techo - z) / .5, 0, 1) + .05 * (n3 - .5) + 5.5 * fuera ** 1.3)
        z = z + .16 * np.sin(np.pi * np.clip(fuera * 3, 0, 1)) * (fuera < .34) + (.30 * (n1 - .5) + .25 * (n2 - .5)) * np.clip(fuera * 3, 0, 1) * np.clip(np.abs(yy - Y0) / 1.2 - .3, 0, 1)
        h = np.clip((techo - z) / 6.5, 0, 1)
        capa = .5 + .5 * np.sin(z * 9 + 6 * n1 + 1.5 * n3)                       # las capas de cada año
        col = np.stack([np.interp(h, (0, .06, .25, .6, 1), q) for q in ((.80, .52, .15, .035, .008), (.86, .70, .40, .14, .030), (.92, .84, .62, .32, .085))], -1)
        col = col * (.78 + .34 * capa[..., None] * np.clip(h * 8, 0, 1)[..., None]) * (.75 + .5 * n2[..., None])
        V = np.stack([x, yy, z], -1).reshape(-1, 3)
        F = [[a * nz + b, a * nz + b + 1, (a + 1) * nz + b + 1, (a + 1) * nz + b] for a in range(ny - 1) for b in range(nz - 1)]
        o = E.malla('pared', V, F if lado > 0 else [f[::-1] for f in F], hielo)
        _color(o, col.reshape(-1, 3))
        objs['hielo'].append(o)
    # bloques de serac al fondo, por encima de los labios: ahí se helarán las banderas
    rng = np.random.default_rng(5)
    blo = _mat('serac', (.52, .68, .84), .4, sss=.3, brillo=.5)
    for k in range(30):
        y = rng.uniform(8.5, 26)
        sg = rng.choice((-1, 1))
        t = rng.uniform(.35, 1.15) * (.6 + y / 22)
        a = rng.normal(0, .25, 3)
        R = np.array(Matrix.Rotation(a[2] + rng.uniform(0, 1.5), 3, 'Z') @ Matrix.Rotation(a[0], 3, 'X') @ Matrix.Rotation(a[1], 3, 'Y')).T
        objs['hielo'].append(VE.caja('serac', np.array((sg * rng.uniform(1.15, 3.6) * (.55 + y / 18), y, Z0 + .20 + t * .55)), R, np.array((.55, .5, .95)) * t, blo, 1, .14))
    # la escalera: aluminio, atada con cuerda; cruza de un labio al otro y aún le falta apoyar
    alu = _mat('aluminio', (.62, .64, .67), .32, brillo=.8)
    alu.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .7
    es = objs['escalera'] = []
    a0, d_ = np.array((mano[0] - .25, mano[1], mano[2] - .035)), np.array((.985, -.02, .055))
    lat = np.array((0.02, 1, 0)) * .165
    L_ = 2.55
    for q in (-1, 1):
        p = a0 + lat * q
        V, F = barrido(np.array([p + d_ * t for t in np.linspace(0, L_, 6)]), np.array(((-.010, -.030), (.010, -.030), (.010, .030), (-.010, .030))), np.tile((0., 0., 1.), (6, 1)))
        es.append(E.malla('larguero', V, F, alu, suave=False))
    for t in np.arange(.12, L_, .28):
        es.append(tubo('peldano', [a0 + d_ * t - lat, a0 + d_ * t, a0 + d_ * t + lat], .0145, alu, 10))
    cue = _mat('cuerda', (.72, .22, .04), .8, tejido=900)
    t = np.linspace(0, 1, 40)
    p0, p1 = a0 + d_ * (L_ - .15) - lat, pt(M(c.pos('spine05'))) + np.array((.12, -.12, 0))
    es.append(tubo('cuerda', p0 + np.outer(t, p1 - p0) - np.outer(np.sin(np.pi * t) * .42, (0, 0, 1)), .0055, cue, 8))
    P = p1 + np.outer(t, (.10, -.25, -1.5)) + np.outer(np.sin(np.pi * t), (.25, -.1, -.25))
    es.append(tubo('cuerda', P, .0055, cue, 8))
    # luz: el cielo antes del alba entra por arriba; todo lo demás es la frontal
    E.ambiente((.34, .46, .78), .36)
    E.luz(np.array((.6, 16, 13)), np.array((0, 6, 3)), 900, 8, (.60, .72, 1.0))
    E.luz(np.array((1.2, 9.5, 6.4)), cara, 130, 1.2, (.72, .80, 1.0))
    E.luz(np.array((.2, 1.0, -1.5)), np.array((0, 5, 2.4)), 26, 2.5, (.16, .42, .85))
    cam = E.camara(az=0, alt=0, dist=1, lente=34, a=(0, 0, 0))
    E.mira(cam, np.array((.50, 1.15, 2.05)), np.array((-.10, Y0, 4.02)))
    g = dict(cara=cara, foco=foco, mano=mano, punta=a0 + d_ * L_, escalera0=a0)
    return c, sc, objs, cam, g


def tela_entera(c, nombre, bajo=-1.4, sob=(.30, .38), rodilla=-4.35, n=60):
    """chaqueta y pantalón de tela fina, cosidos y dejados caer: los pliegues salen de la postura"""
    s = Sastre(c, nombre)
    def sobra(r):
        b = es_brazo(r)
        return np.where(b, sob[0], sob[1] + .10 * np.clip(1.5 - r[:, 1], 0, 2.4))
    p = s.corte(VE.torso_y_brazos(bajo, 4.62, .03), sobra, 1)
    def peso(r):
        t, _ = brazo(r)
        return np.maximum(np.clip((r[:, 1] - 3.95) / .35, 0, 1) * (~es_brazo(r)), es_brazo(r) * np.clip((t - 1.80) / .10, 0, 1) * .7)
    q = s.corte(VE.piernas(.45, rodilla), lambda r: .22 + .20 * np.clip(-1.0 - r[:, 1], 0, 2.5) / 2.5, 1)
    def cintura(r):
        return np.maximum(np.clip((r[:, 1] + .05) / .3, 0, 1), np.clip((rodilla + .32 - r[:, 1]) / .18, 0, 1))
    vq = s.cose('pantalon', q, cintura, n=n, masa=.25, tension=14, flexion=.45, holgura=.06, dist=.005, calidad=5)
    v = s.cose('chaqueta', p, peso, n=n, sobre=[(vq, q[2])], masa=.25, tension=14, flexion=.45, holgura=.08, dist=.005, calidad=5)
    return s, dict(chaqueta=(v, p[0], p[2]), pantalon=(vq, q[0], q[2]))


def ropa_irvine():
    return tela_entera(FI.con_memoria(EL.irvine), 'irvine', -1.6)


def ropa_tenzing():
    return tela_entera(FI.con_memoria(EL.tenzing), 'tenzing', -1.1, (.34, .40), -7.0)


# ------------------------------------------------------------------ Irvine, 1924: espera en la arista
def gente_1924(s, E, objs, col, seed=0):
    c = s.c
    o = objs.setdefault('ropa', [])
    g = nevada(_mat('gab', col, .75, sheen=.25), .26, 40, .30)
    _, ropa = ropa_irvine()
    b1, b2 = (E.malla(k, ropa[k][0], ropa[k][2], g, sub=2) for k in ('chaqueta', 'pantalon'))
    for q in (b1, b2):
        q.modifiers.new('g', 'SOLIDIFY').thickness = .004
    v, r, G = ropa['chaqueta']
    v = DM(v)
    b3, *_ = plumon(s, E, 'polainas', _mat('polainas', (.20, .165, .115), .9), lambda q: q[:, 1].max() < -4.0 and q[:, 1].min() > -7.4, lambda q: np.full(len(q), .10), 2, .16, .035, 4)
    o += [b1, b2, b3]
    cuello_alto(c, v, r, G, o, g, .62, .22, .05, .4, seed)
    for l in 'LR':
        o += VE.bota(c, l, nevada(_mat('bota', (.045, .028, .018), .5), .30, 60, .3), _mat('suela', (.02, .016, .012), .8), .13, -7.2)
    r3, P3, G3 = s.corte(lambda q: brazo(q)[0].min() > 1.80 and es_brazo(q).all(), .15, 1, 8, 'body', True, 6)
    o.append(E.malla('manoplas', M(P3[36]), G3, _mat('manopla', (.15, .12, .085), .95, sheen=.5), sub=1))
    def casco(q):
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        return ((y > np.where(z > .80, 6.20, np.where(z > .52, 5.95, 4.9))) & (z < np.where(y < 5.95, .62, 9))).all()
    rr, vv, GG = VE.de_cabeza(c, casco, .13)
    k = E.malla('casco', M(vv), GG, _mat('cuero', (.10, .052, .028), .5), sub=1)
    k.modifiers.new('g', 'SOLIDIFY').thickness = .008
    objs.setdefault('tocado', []).append(k)
    VE.gafas_redondas(VE.Cabeza(c), objs['tocado'], VE.Cabeza(c).o[1] + .74, .12, .18, .33, .235)
    return dict(r=r, v=v, G=G)


def monta_irvine():
    E = _E()
    c = FI.con_memoria(EL.irvine)
    s = Sastre(c, 'irvine')
    sc = E.nuevo(1)
    objs = {}
    FI.cabeza_y_manos(c, E, objs, arr=.15, base=(.50, .28, .20), pelo='corto', con_manos=False, frio=.5, canas=0, negro_=(.22, .13, .05))
    gente_1924(s, E, objs, (.235, .200, .135), 7)
    # el equipo de oxígeno de 1924: un bastidor con botellas de acero
    R = c.R['spine02']
    ej = [M(R[:, k] * 10) for k in range(3)]
    ce = M(c.pos('spine02')) - ej[2] * .215 + ej[1] * .02
    ac = _mat('botella', (.16, .17, .165), .4, brillo=.7)
    for x in (-.105, 0, .105):
        objs['ropa'].append(tubo('botella', [ce + ej[0] * x - ej[1] * .26, ce + ej[0] * x - ej[1] * .24, ce + ej[0] * x + ej[1] * .20, ce + ej[0] * x + ej[1] * .245, ce + ej[0] * x + ej[1] * .29], [.030, .046, .046, .028, .012], ac, 18))
    m = c.pos('finger3-1.R') * .5 + c.pos('finger3-2.R', True) * .5
    pi = objs['piolet'] = []
    VE.piolet(pi, M(m) + np.array((0, 0, .02)), (.02, -.05, -1), .92, (.3, -1, 0))
    cara = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
    pies = M(c.V)[:, 2].min()
    E.luz(cara + (-2.2, -1.9, 1.4), cara + (0, 0, -.6), 150, .9, (1.0, .86, .68))
    E.luz(cara + (2.0, 1.2, 1.0), cara + (0, 0, -.6), 60, 1.4, (.62, .76, 1.0))
    E.ambiente((.46, .54, .68), .40)
    cam = E.camara(a=np.array((cara[0], cara[1], (cara[2] + pies) / 2 + .02)), **CAMARAS['irvine'])
    return c, sc, objs, cam, dict(cara=cara, pies=np.array((cara[0], cara[1], pies)))


CAMARAS['irvine'] = dict(az=22, alt=-2, dist=7.6, lente=70)


# ------------------------------------------------------------------ Tenzing, 1953: arrodillado, con el lápiz
def nieve_suelo(E, mat, centro, z0, lado=6.0, n=260, hoyo=None, seed=0, baja=None):
    """la nieve de la cima: ondas del viento y, si hace falta, un hueco abierto con las manos"""
    y, x = np.meshgrid(np.linspace(-lado, lado, n), np.linspace(-lado, lado, n), indexing='ij')
    p = np.sign(x) * np.abs(x / lado) ** 1.7 * lado, np.sign(y) * np.abs(y / lado) ** 1.7 * lado
    X_, Y_ = p[0] + centro[0], p[1] + centro[1]
    z = z0 + .05 * (_ruido((n, n), (60, 90), seed) - .5) + .020 * (_ruido((n, n), (16, 34), seed + 1) - .5) + .008 * (_ruido((n, n), (5, 5), seed + 2) - .5)
    if baja:                                                                    # (y donde empieza a bajar, y donde acaba, cuánto)
        q = np.clip((Y_ + .10 * np.sin(5 * X_) - baja[0]) / (baja[1] - baja[0]), 0, 1)
        z = z - baja[2] * q * q * (3 - 2 * q)
    for (hx_, hy_, rx, ry, h) in (hoyo or []):
        d = ((X_ - hx_) / rx) ** 2 + ((Y_ - hy_) / ry) ** 2
        z = z - h * np.exp(-d ** 1.4) + .34 * abs(h) * np.exp(-((np.sqrt(d) - 1.45) / .30) ** 2) * (h > 0) * (.6 + .8 * _ruido((n, n), (14, 14), seed + 5))
    V = np.stack([X_, Y_, z], -1).reshape(-1, 3)
    F = [[a * n + b, a * n + b + 1, (a + 1) * n + b + 1, (a + 1) * n + b] for a in range(n - 1) for b in range(n - 1)]
    return E.malla('nieve', V, F, mat)


CAMARAS['tenzing'] = dict(az=58, alt=11, dist=3.7, lente=62)


def monta_tenzing():
    E = _E()
    c = FI.con_memoria(EL.tenzing)
    s = Sastre(c, 'tenzing')
    sc = E.nuevo(1)
    objs = {}
    FI.cabeza_y_manos(c, E, objs, arr=.55, base=(.40, .21, .125), pelo='corto', con_manos=False, ceja=1.1, canas=0)
    _, ropa = ropa_tenzing()
    o = objs['ropa'] = []
    objs['tocado'] = []
    te = _mat('algodon', (.10, .16, .30), .75, sheen=.2)
    for q in ('chaqueta', 'pantalon'):
        x = E.malla(q, ropa[q][0], ropa[q][2], te, sub=2)
        x.modifiers.new('g', 'SOLIDIFY').thickness = .004
        o.append(x)
    r3, P3, G3 = s.corte(lambda q: brazo(q)[0].min() > 1.72 and es_brazo(q).all(), lambda q: .10 + .16 * np.clip(2.1 - brazo(q)[0], 0, .4) / .4, 1, 5, 'body', True, 5)
    o.append(E.malla('guantes', M(P3[36]), G3, _mat('guante', (.12, .09, .06), .8), sub=1))
    for l in 'LR':
        o += VE.bota(c, l, _mat('bota', (.10, .07, .05), .6), _mat('suela', (.03, .03, .03), .8), .20, -6.6)
    cuello_alto(c, DM(ropa['chaqueta'][0]), ropa['chaqueta'][1], ropa['chaqueta'][2], o, te, .95, .55, .10, .45, 4)       # la capucha, echada atrás
    R = c.R['spine02']
    ej = [M(R[:, k] * 10) for k in range(3)]
    # gorro de lana bajo la capucha, y las gafas subidas
    rr, vg, GG = VE.de_cabeza(c, lambda q: (q[:, 1] > np.where(q[:, 2] > .85, 6.24, np.where(q[:, 2] > .55, 5.95, 5.30))).all(), .10, 1, 4)
    k = E.malla('gorro', M(vg), GG, _mat('gorro', (.16, .05, .04), .95), sub=1)
    objs['tocado'].append(k)
    VE.gafas_redondas(VE.Cabeza(c), objs['tocado'], VE.Cabeza(c).o[1] + .72, .12, .17, .33, .24)
    ce = M(c.pos('spine02')) - ej[2] * .178 + ej[1] * .0
    ac = _mat('botella', (.50, .52, .55), .35, brillo=.7)
    for x in (-.075, .075):                                                     # el equipo abierto de 1953: dos botellas en un bastidor ligero
        objs['ropa'].append(tubo('botella', [ce + ej[0] * x - ej[1] * .27, ce + ej[0] * x - ej[1] * .24, ce + ej[0] * x + ej[1] * .21, ce + ej[0] * x + ej[1] * .255, ce + ej[0] * x + ej[1] * .30], [.034, .058, .058, .034, .013], ac, 20))
    for x in (-.14, .14):
        objs['ropa'].append(tubo('bastidor', [ce + ej[0] * x + ej[1] * q + ej[2] * .055 for q in (-.30, 0, .30)], .009, ac, 8))
    for x in (-.085, .085):                                                     # las correas, por encima del hombro
        t = np.linspace(0, 1, 16)
        A_ = E.arbol([(ropa['chaqueta'][0], ropa['chaqueta'][2])])
        P_ = []
        for q in t:
            an = np.pi * (.02 + .96 * q)
            p = M(c.pos('spine01')) + ej[0] * x * 1.15 + ej[1] * (.02 + .34 * np.sin(an)) - ej[2] * .40 * np.cos(an)
            from mathutils import Vector
            d_ = M(c.pos('spine01')) + ej[0] * x * 1.15 + ej[1] * .02 - p
            h = A_.ray_cast(Vector(p), Vector(d_ / np.linalg.norm(d_)), .5)
            P_.append(np.array(h[0]) - d_ / np.linalg.norm(d_) * .006 if h[0] is not None else p)
        P_ = np.array(P_)
        for _ in range(2):
            P_[1:-1] = (P_[:-2] + 2 * P_[1:-1] + P_[2:]) / 4
        V, F = barrido(P_, elipse(.019, .004, 8), P_ - M(c.pos('spine01')))
        objs['ropa'].append(E.malla('correa', V, F, _mat('correa', (.30, .26, .20), .8)))
    lana = _mat('bufanda', (.30, .05, .04), .95, sheen=.6)
    VE.bufanda(c, objs['ropa'], lana, 1.6, .46, .12, 9, .55, (.80, .92))
    # el suelo, el hueco y lo que deja en él
    man = {l: M((c.pos(f'finger3-1.{l}') + c.pos(f'finger3-3.{l}', True)) / 2) for l in 'LR'}
    med = (man['L'] + man['R']) / 2
    kn = [M(c.pos(f'lowerleg01.{l}')) for l in 'LR']
    rod = min(kn[0][2], kn[1][2]) - .055
    z0 = min(man['L'][2], man['R'][2]) + .015
    ni = _mat('nieve', (.84, .88, .95), .75, sss=.25)
    objs['suelo'] = [nieve_suelo(E, ni, med, z0, 7.0, 320, [(med[0], med[1] - .055, .20, .185, .115)] + [(k_[0], k_[1] - .02, .13, .15, .03) for k_ in kn], 53, (med[1] + .10, max(k_[1] for k_ in kn) - .16, z0 - rod))]
    yema = M((c.pos('finger1-3.R', True) + c.pos('finger2-3.R', True)) / 2)
    lp = med + np.array((.035, -.105, 0))
    pie, d = np.array((lp[0], lp[1], z0 - .062)), np.array((-.10, -.30, 1.0))
    d /= np.linalg.norm(d)
    L_ = .172
    rojo, azul, made = _mat('lapiz_r', (.62, .02, .015), .35), _mat('lapiz_a', (.02, .07, .52), .35), _mat('madera_l', (.62, .42, .22), .6)
    objs['lapiz'] = [tubo('l1', [pie, pie + d * L_ / 2], .0046, azul, 6), tubo('l2', [pie + d * L_ / 2, pie + d * L_], .0046, rojo, 6),
                     tubo('l3', [pie + d * L_, pie + d * (L_ + .016)], [.0046, .0017], made, 6), tubo('l4', [pie + d * (L_ + .016), pie + d * (L_ + .022)], [.0017, .0004], rojo, 6)]
    rng = np.random.default_rng(3)
    dul = [_mat('dulce', q, .4) for q in ((.55, .33, .12), (.60, .50, .38), (.42, .16, .09))]
    objs['dulces'] = [_bola('dulce', np.array((med[0] + rng.uniform(-.05, .05), med[1] - .06 + rng.uniform(-.035, .035), z0 - .078 + rng.uniform(0, .008))), .0095, dul[k % 3], (1.35, .9, .8), seg=12) for k in range(7)]
    cara = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
    E.luz(cara + (-1.9, -1.2, 1.5), cara + (0, 0, -.3), 75, .5, (1, .97, .92))
    E.luz(cara + (1.8, .9, .9), cara + (0, 0, -.3), 18, 1.2, (.8, .88, 1.0))
    E.ambiente((.6, .66, .76), .22)
    cam = E.camara(a=med * .5 + cara * .5 + np.array((-.16, .20, .06)), **CAMARAS['tenzing'])
    g = dict(cara=cara, ojo_d=M(c.pos('eye.R', True)), ojo_i=M(c.pos('eye.L', True)), boca=M(c.pos('oris04.L')), manos=med, lapiz0=pie, lapiz1=pie + d * (L_ + .022), lapizm=pie + d * L_ / 2)
    return c, sc, objs, cam, g


# ------------------------------------------------------------------ los dos que bajan
CAMARAS['baja0'] = dict(az=196, alt=9, dist=9.0, lente=85)
CAMARAS['baja1'] = dict(az=204, alt=9, dist=9.0, lente=85)


def _monta_baja(k):
    E = _E()
    c = FI.con_memoria((EL.baja0, EL.baja1)[k])
    s = Sastre(c, f'baja{k}')
    sc = E.nuevo(1)
    objs = {}
    FI.cabeza_y_manos(c, E, objs, arr=.2, pelo='corto', con_manos=False, canas=0)
    escalador(s, E, objs, ((.20, .022, .035), (.40, .22, .045))[k], capucha=k == 0, gorro_=None if k == 0 else (.05, .09, .24), mochila=((.055, .075, .20), (.05, .12, .13))[k], seed=11 + k, sobra=.36,
              arnes=(.02, .02, .03), botas=((.40, .24, .03), (.05, .05, .06))[k])
    a = 'LR'[k]
    m = c.pos(f'finger3-1.{a}') * .5 + c.pos(f'finger3-2.{a}', True) * .5
    VE.piolet(objs.setdefault('piolet', []), M(m) + np.array((0, 0, .02)), (.04 * (1 - 2 * k), -.10, -1), .62, (0, -1, 0), 'aluminio')
    cara = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
    V = M(c.V)
    me = np.array((cara[0], cara[1], (V[:, 2].min() + V[:, 2].max()) / 2))
    # el sol recién salido, a la espalda de quien mira y un poco a su derecha; delante, el azul de la sombra
    d = np.array((-np.sin(np.radians(CAMARAS[f'baja{k}']['az'])), -np.cos(np.radians(CAMARAS[f'baja{k}']['az'])), 0))
    lado = np.array((-d[1], d[0], 0))
    E.luz(me + d * 4 + lado * 3.4 + (0, 0, .9), me, 420, .5, (1.0, .62, .34))
    E.luz(me - d * 3 - lado * 2 + (0, 0, 2.5), me, 90, 2.5, (.50, .60, 1.0))
    E.ambiente((.42, .44, .72), .20)
    cam = E.camara(a=me, **CAMARAS[f'baja{k}'])
    ar = M(c.pos('spine05'))
    return c, sc, objs, cam, dict(cara=cara, pies=np.array((me[0], me[1], V[:, 2].min())), cintura=ar, bota=M(c.pos('foot.' + a)))


def monta_baja0():
    return _monta_baja(0)


def monta_baja1():
    return _monta_baja(1)


# ------------------------------------------------------------------ el lama de la puja
CAMARAS['lama'] = dict(az=28, alt=3, dist=5.6, lente=80)


def ropa_lama():
    """una capa de lana que cuelga del cuello y cae sobre hombros, brazos y rodillas"""
    E = _E()
    c = FI.con_memoria(EL.lama)
    s = Sastre(c, 'lama')
    ruta = os.path.join(FI.CACHE, 'lama_capa.npz')
    if not os.path.exists(ruta):
        sc = E.nuevo(70)
        ids, F = E.recorta(s.r0, s.body)
        E.choca(E.malla('cuerpo', M(c.V[ids]), F), .012, 30)
        z0 = M(c.V)[:, 2].min()
        su = E.malla('suelo', [(-3, -3, z0), (3, -3, z0), (3, 3, z0), (-3, 3, z0)], [[0, 1, 2, 3]])
        E.choca(su, .01, 60)
        na, nr = 150, 46
        a, q = np.meshgrid(np.linspace(0, 2 * np.pi, na, endpoint=False), np.linspace(0, 1, nr))
        ce = M(c.pos('neck01')) + np.array((0, .0, .045))
        rad = .085 + .98 * q
        V = np.stack([ce[0] + rad * np.sin(a), ce[1] - rad * np.cos(a) * .95, ce[2] - .02 - .30 * q ** 1.2 + .02 * np.sin(9 * a) * q], -1).reshape(-1, 3)
        F = [[j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i] for j in range(nr - 1) for i in range(na)]
        o = E.malla('capa', V, F)
        E.tela(o, {i: 1.0 for i in range(na * 2)}, masa=.35, tension=12, flexion=.7, dist=.006, aire=2.0, propia=False, calidad=6)
        E.simula(sc, 70)
        np.savez(ruta, v=E.vertices(o), f=np.array(F), q=q.ravel())
    return c, s, np.load(ruta)


def monta_lama():
    E = _E()
    c, s, d = ropa_lama()
    sc = E.nuevo(1)
    objs = {}
    FI.cabeza_y_manos(c, E, objs, arr=1.15, base=(.37, .19, .11), pelo='corto', con_manos=False, canas=0, negro_=(.10, .085, .08))
    la = tejer(_mat('capa', (.20, .018, .030), .9, sheen=.5), 90, .5, .002)
    o = E.malla('capa', d['v'], d['f'].tolist(), la, sub=1)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .006
    objs['ropa'] = [o]
    VE.bufanda(c, objs['ropa'], _mat('khata', (.52, .34, .09), .8, sheen=.4), 1.4, .40, .12, 5, .55, (.80, .92))
    cara = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
    E.luz(cara + (.9, -1.3, -.55), cara + (0, 0, -.1), 42, .35, (1.0, .50, .20))
    E.luz(cara + (-1.2, 1.0, 1.0), cara, 60, .8, (.40, .56, 1.0))
    E.ambiente((.10, .14, .30), .30)
    V = M(c.V)
    me = np.array((cara[0], cara[1], cara[2] - .42))
    cam = E.camara(a=me, **CAMARAS['lama'])
    return c, sc, objs, cam, dict(cara=cara, pies=np.array((me[0], me[1], V[:, 2].min())))


def planos(sc, sal, W, H):
    """para dibujar a línea: la orientación de cada superficie y qué objeto es, sin luz"""
    E = _E()
    m = bpy.data.materials.new('normal')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    g, a, e, o = (nt.nodes.new(k) for k in ('ShaderNodeNewGeometry', 'ShaderNodeVectorMath', 'ShaderNodeEmission', 'ShaderNodeOutputMaterial'))
    a.operation = 'MULTIPLY_ADD'
    a.inputs[1].default_value, a.inputs[2].default_value = (.5,) * 3, (.5,) * 3
    nt.links.new(g.outputs['Normal'], a.inputs[0])
    nt.links.new(a.outputs[0], e.inputs['Color'])
    nt.links.new(e.outputs[0], o.inputs['Surface'])
    sc.view_settings.view_transform = 'Raw'
    sc.view_layers[0].material_override = m
    E.render(sal.replace('.png', '_n.png'), W, H, 8)
    sc.view_layers[0].material_override = None
    rng = np.random.default_rng(4)
    for ob in list(sc.objects):
        if ob.type not in ('MESH', 'CURVE'):
            continue
        q = bpy.data.materials.new('id')
        q.use_nodes = True
        q.node_tree.nodes.clear()
        e, o = q.node_tree.nodes.new('ShaderNodeEmission'), q.node_tree.nodes.new('ShaderNodeOutputMaterial')
        e.inputs['Color'].default_value = (*rng.uniform(.05, 1, 3), 1)
        q.node_tree.links.new(e.outputs[0], o.inputs['Surface'])
        ob.data.materials.clear()
        ob.data.materials.append(q)
    E.render(sal.replace('.png', '_id.png'), W, H, 1)


# ------------------------------------------------------------------ órdenes
ROPA = {k[5:]: v for k, v in list(globals().items()) if k.startswith('ropa_')}
MONTA = {k[6:]: v for k, v in list(globals().items()) if k.startswith('monta_')}

if __name__ == '__main__':
    nom, que = sys.argv[1:3]
    if que == 'telas':
        ROPA[nom]()
    else:
        W, sal = int(sys.argv[3]), os.path.abspath(sys.argv[4])
        H = int(sys.argv[6]) if len(sys.argv) > 6 else W * 1188 // 2112
        c, sc, objs, cam, g = MONTA[nom]()
        np.savez(sal.replace('.png', '.npz'), **FI.puntos_en_cuadro(sc, cam, g))
        _E().render(sal, W, H, int(sys.argv[5]) if len(sys.argv) > 5 else 48)
        if nom == 'doctor':
            for o in objs['escalera']:
                o.hide_render = True
            _E().render(sal.replace('.png', '_sin.png'), W, H, int(sys.argv[5]) if len(sys.argv) > 5 else 48)
        if que == 'lineas':
            planos(sc, sal, W, H)
