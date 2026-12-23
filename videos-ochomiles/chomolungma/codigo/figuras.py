"""figuras.py — los estudios de figura: del cuerpo a la imagen objetivo que después se pinta.

    python3 figuras.py puja telas            simula la ropa (se guarda en cache/)
    python3 figuras.py puja render ANCHO SALIDA.png

puja · Una mujer sherpa deja caer enebro sobre las brasas; la mano izquierda toca el antebrazo derecho, que es como se ofrece con respeto.
"""
import os
import sys

import numpy as np

import cuerpo as CU
from cuerpo import Cuerpo, alcanza, curva_dedos, edad, giro, pinza

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(AQUI, 'cache')
M = Cuerpo.metros


# ------------------------------------------------------------------ puja: el cuerpo
def cuerpo_puja():
    o = edad(54, peso=.45)
    for k, p in {'cheek/l-cheek-bones-incr': .6, 'cheek/r-cheek-bones-incr': .6, 'eyes/l-eye-epicanthus-in': .3, 'eyes/r-eye-epicanthus-in': .3,
                 'expression/units/asian/eye-left-closure': .62, 'expression/units/asian/eye-right-closure': .62,
                 'expression/units/asian/mouth-corner-puller': .18, 'mouth/mouth-laugh-lines-in': .5, 'head/head-fat-decr': .25}.items():
        o[k] = p
    c = Cuerpo(o)
    X, Y, Z = np.eye(3)
    G = c.gira
    for b, a in (('spine05', 6), ('spine03', 6), ('spine01', 5), ('neck01', 3), ('neck02', 2)):
        G(b, giro(X, a))
    G('head', giro(X, 3) @ giro(Z, 4) @ giro(Y, -8))
    c.apunta('clavicle.R', (-.92, .10, .30))
    h = c.pos('upperarm01.R')
    alcanza(c, 'R', h + np.array((1.30, -1.0, 3.65)), (-.75, -1, -.2), (.34, -.40, .85), (.62, -.70, -.35))
    print('  pinza:', pinza(c, 'R'))
    curva_dedos(c, 'R', {4: (46, 50, 28, 0), 5: (34, 42, 26, -4)})
    a, b = c.pos('lowerarm01.R'), c.pos('wrist.R')
    q = a + .62 * (b - a)
    alcanza(c, 'L', q + np.array((1.05, -.70, .05)), (.8, -1, -.1), (-.93, .20, .22), (.10, .93, -.28))
    curva_dedos(c, 'L', {2: (16, 26, 14, 6), 3: (15, 29, 16, 0), 4: (18, 32, 18, -7), 5: (22, 35, 20, -16)})
    n = CU.normal_palma(c, 'L')                                                # el pulgar, recogido junto al índice
    c.apunta('finger1-1.L', c.dir('finger1-1.L') * .6 + c.dir('metacarpal1.L') * .75 + n * .35)
    c.apunta('finger1-2.L', c.dir('finger1-2.L') * .5 + c.dir('metacarpal1.L') * .8 + n * .15)
    return c.posa()


def con_memoria(fn):
    """la postura tarda unos segundos en resolverse: se guarda, y se rehace sola si cambia la receta"""
    import hashlib
    import inspect
    import pickle
    h = hashlib.md5((inspect.getsource(fn) + inspect.getsource(CU)).encode()).hexdigest()[:10]
    r = os.path.join(CACHE, f'{fn.__name__}_{h}.pkl')
    if not os.path.exists(r):
        os.makedirs(CACHE, exist_ok=True)
        pickle.dump(fn(), open(r, 'wb'))
    return pickle.load(open(r, 'rb'))


# ------------------------------------------------------------------ puja: la ropa
def telas_puja(etapas=('blusa', 'tunica', 'manto')):
    import estudio as E
    c = con_memoria(cuerpo_puja)
    pasos = [(1, 0.0), (8, .2), (15, .4), (22, .6), (29, .8), (36, 1.0)]
    P = {f: c.tramo(t) for f, t in pasos}
    V0 = c.V0
    tights = [c.F[k] for k in c.caras('helper-tights')]
    codo, mun = c.cabeza['lowerarm01.R'] * (-1, 1, 1), c.cabeza['wrist.R'] * (-1, 1, 1)
    eje = (mun - codo) / np.linalg.norm(mun - codo)

    def prenda(caras, sobra, veces, liso=0):
        """tela fina que envuelve el cuerpo a cierta distancia, en cada postura"""
        ids, F = E.recorta(V0, caras)
        S, G = E.subdivide(len(ids), F, veces)
        S = E.orillas(S.shape[0], G) @ S
        ex = S @ sobra(V0[ids])
        out = {}
        for f, V in P.items():
            v = S @ V[ids]
            v = E.suaviza(v, G, 4)
            v = v + E.normales(v, G) * ex[:, None]
            out[f] = E.suaviza(v, G, liso) if liso else v
        return S @ V0[ids], out, G

    # cuerpo que choca (sin el interior de la boca ni los pies)
    idb, Fb = E.recorta(V0, [f for f in (c.F[k] for k in c.caras('body')) if V0[f, 1].min() > -3])
    # blusa: manga larga, holgada
    def largo(v):
        x = v * np.where(v[:, :1] < 0, (-1, 1, 1), (1, 1, 1))
        return (x - codo) @ eje, x
    fb = [f for f in tights if V0[f, 1].min() > -1.2 and V0[f, 1].max() < 4.75 and not (np.abs(V0[f, 0]).max() > 2.9 and (largo(V0[f])[0] > np.linalg.norm(mun - codo) - .05).any())]
    def sobra_b(v):
        s, x = largo(v)
        brazo = np.clip((x[:, 0] - 1.5) / .5, 0, 1)
        return .07 + brazo * (.17 + .10 * np.clip(s / 1.4 + .4, 0, 1))
    r0, blusa, Gb = prenda(fb, sobra_b, 2)
    # túnica sin mangas, cruzada en V
    def en_v(q):                                                             # el escote: abierto por delante, por encima de dos diagonales
        x, y, z = q.T
        return (z > .3) & (y > 2.55 + np.abs(x) * 1.55)
    ft = [f for f in tights if V0[f, 1].min() > -1.2 and V0[f, 1].max() < 4.35 and np.abs(V0[f, 0]).max() < 1.62 and not en_v(V0[f]).all()]
    r1, tunica, Gt = prenda(ft, lambda v: np.full(len(v), .27), 1, 3)

    vc = M(c.V)
    if 'blusa' in etapas:
        sc = E.nuevo(60)
        cu = E.malla('cuerpo', M(P[1][idb]), Fb)
        E.anima(cu, [(f, M(V[idb])) for f, V in P.items()])
        E.choca(cu, .003)
        ob = E.malla('blusa', M(blusa[1]), Gb)
        E.anima(ob, [(f, M(v)) for f, v in blusa.items()])
        # la blusa va prendida del cuello, el pecho y un poco del hombro; las mangas, libres
        x = np.abs(r0[:, 0])
        peso = np.clip(1 - (x - 1.05) / .5, 0, 1)
        s, _ = largo(r0)
        puno = np.clip((s - np.linalg.norm(mun - codo) + .28) / .1, 0, 1) * (x > 2.9) * .35
        peso = np.maximum(peso, puno)
        E.tela(ob, {i: w for i, w in enumerate(peso) if w > 0}, masa=.18, tension=12, flexion=.25, holgura=.09, dist=.003)
        print(' blusa', len(r0)); E.simula(sc, 60)
        vb = E.vertices(ob)
        np.savez(os.path.join(CACHE, 'puja_blusa.npz'), v=vb, f=np.array(Gb), r=r0)
    vb = np.load(os.path.join(CACHE, 'puja_blusa.npz'))['v']
    if 'tunica' in etapas:
        # túnica sobre la blusa
        sc = E.nuevo(24)
        cu = E.malla('cuerpo', vc[idb], Fb); E.choca(cu, .003)
        bl = E.malla('blusa', vb, Gb); E.choca(bl, .004)
        ot = E.malla('tunica', M(tunica[36]), Gt)
        borde = np.clip((r1[:, 1] - 3.6) / .3, 0, 1) + (r1[:, 1] < -.9)
        E.tela(ot, {i: min(w, 1) for i, w in enumerate(borde) if w > 0}, masa=.45, tension=20, flexion=2.0, holgura=.05, dist=.005, propia=False, calidad=6)
        print(' túnica', len(r1)); E.simula(sc, 24)
        vt = E.vertices(ot)
        np.savez(os.path.join(CACHE, 'puja_tunica.npz'), v=vt, f=np.array(Gt), r=r1)
    vt = np.load(os.path.join(CACHE, 'puja_tunica.npz'))['v']
    if 'manto' in etapas:
        manto_puja(c, idb, Fb, vb, Gb, vt, Gt)


def manto_puja(c, idb, Fb, vb, Gb, vt, Gt, nx=130, nz=70, n=64, sal='puja_manto'):
    """manto de lana sobre la cabeza: un paño rectangular que cae y se queda donde lo dejan la gravedad y el roce"""
    import estudio as E
    vc = M(c.V)
    sc = E.nuevo(n)
    E.choca(E.malla('cuerpo', vc[idb], Fb, sub=1), .010, 40)
    E.choca(E.malla('blusa', vb, Gb), .004, 30)
    E.choca(E.malla('tunica', vt, Gt), .004, 30)
    R = c.R['head']
    ce = c.pos('head')
    ej = lambda v: M(R @ np.array(v, float) * 10)                              # ejes de la cabeza, en metros
    lado, arriba, frente = ej((1, 0, 0)), ej((0, 1, 0)), ej((0, 0, 1))
    top = M(ce) + arriba * .140
    L, A = 1.62, .88                                         # largo y ancho del paño
    u, w = np.meshgrid(np.linspace(-.5, .5, nx), np.linspace(0, 1, nz))
    u, w = u.ravel(), w.ravel()
    # arranca ya curvado sobre la cabeza, para que no caiga plano sobre la cara
    x = u * L
    r = .125
    ang = np.clip(x / r, -1.25, 1.25)
    px = np.where(np.abs(x) < 1.25 * r, r * np.sin(ang), np.sign(x) * (r * np.sin(1.25) + (np.abs(x) - 1.25 * r) * np.cos(1.25)))
    py = np.where(np.abs(x) < 1.25 * r, r * (np.cos(ang) - 1), r * (np.cos(1.25) - 1) - (np.abs(x) - 1.25 * r) * np.sin(1.25))
    d = w * A                                                                  # de la frente hacia atrás
    r2 = .12
    an2 = np.clip((d - .10) / r2, 0, 1.2)
    pz = np.where(d < .10, .046 - d, -.054 - r2 * np.sin(an2) - np.clip(d - .10 - 1.2 * r2, 0, None) * np.cos(1.2))
    py2 = -np.where(d < .10, 0, r2 * (1 - np.cos(an2)) + np.clip(d - .10 - 1.2 * r2, 0, None) * np.sin(1.2))
    V = top + arriba * .008 + px[:, None] * lado * 1.0 + (py + py2)[:, None] * arriba + pz[:, None] * frente
    F = [[j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i] for j in range(nz - 1) for i in range(nx - 1)]
    o = E.malla('manto', V, F)
    fijos = {i: 1.0 for i in range(len(V)) if abs(x[i]) < .07 and .0 <= d[i] < .13}
    E.tela(o, fijos, masa=.35, tension=14, flexion=.9, holgura=0, dist=.004, aire=2.5)
    print(' manto', len(V)); E.simula(sc, n)
    np.savez(os.path.join(CACHE, sal + '.npz'), v=E.vertices(o), f=np.array(F), uv=np.stack([u + .5, w], -1))


# ------------------------------------------------------------------ piel, arrugas y pelo
SURCOS = [  # (puntos x, y de la cara en reposo, hondura en mm, ancho en mm, ambos lados)
    ([(.165, 5.46), (.22, 5.36), (.280, 5.25), (.302, 5.13)], .85, 1.9, 1),        # del ala de la nariz a la boca
    ([(.250, 5.11), (.275, 5.04), (.265, 4.96)], .60, 1.6, 1),
    ([(.425, 5.775), (.48, 5.81), (.545, 5.86)], .36, 1.0, 1), ([(.43, 5.75), (.50, 5.755), (.575, 5.77)], .40, 1.0, 1), ([(.42, 5.725), (.48, 5.70), (.55, 5.66)], .40, 1.0, 1),
    ([(.40, 5.70), (.45, 5.655), (.50, 5.60)], .40, .9, 1),
    ([(.13, 5.70), (.20, 5.655), (.30, 5.645), (.40, 5.685)], .75, 1.5, 1),          # la bolsa del ojo
    ([(.17, 5.63), (.25, 5.59), (.33, 5.595)], .35, 1.1, 1),
    ([(.385, 5.55), (.435, 5.42), (.425, 5.27), (.385, 5.14)], .38, 2.4, 1),         # la mejilla, de haberse reído
    ([(-.36, 6.075), (-.18, 6.10), (0, 6.085), (.19, 6.105), (.37, 6.07)], .55, 1.4, 0),
    ([(-.40, 6.165), (-.2, 6.19), (.02, 6.175), (.22, 6.195), (.41, 6.16)], .60, 1.5, 0),
    ([(-.33, 6.255), (-.1, 6.275), (.12, 6.265), (.35, 6.25)], .45, 1.4, 0),
    ([(.052, 5.90), (.045, 5.97), (.055, 6.04)], .55, 1.2, 1),
    ([(-.12, 5.015), (0, 5.03), (.12, 5.015)], .6, 1.8, 0),
]


def _dist(x, y, pts):
    p = np.array(pts, float)
    d = np.full(len(x), 9.)
    t = np.zeros(len(x))
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    for i in range(len(p) - 1):
        a, b = p[i], p[i + 1]
        u = np.clip(((x - a[0]) * (b - a)[0] + (y - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1)
        q = np.hypot(x - a[0] - u * (b - a)[0], y - a[1] - u * (b - a)[1])
        m = q < d
        d[m], t[m] = q[m], ((L[i] + u * (L[i + 1] - L[i])) / L[-1])[m]
    return d, t


def arrugas(r, fuerza=1.0):
    """hundimiento (mm) de cada vértice de la cara en reposo r (dm): surcos con sus dos labios"""
    x, y, z = r.T
    fr = np.clip((z - .75) / .25, 0, 1) * (y > 4.8)
    h = np.zeros(len(r))
    for pts, hondo, ancho, par in SURCOS:
        for s in ((1, -1) if par else (1,)):
            d, t = _dist(x * s, y, pts)
            k = hondo * (1.0 if s > 0 else .88) * np.sin(np.pi * np.clip(t * .86 + .10, 0, 1)) ** .7
            g = d * 100 / ancho
            h += k * (-np.exp(-g ** 2) + .38 * np.exp(-(g - 1.9) ** 2 / .9))
    return h * fr * fuerza


def tono_piel(r, base=(.40, .205, .118), rng=None):
    """color de cada vértice: curtida por la altura, con sangre en pómulos y nariz y sombra en las cuencas"""
    x, y, z = r.T
    x = np.abs(x)
    c = np.tile(np.array(base, float), (len(r), 1))
    def mancha(cx, cy, rx, ry, col, k, zmin=.6):
        g = np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)) * k * (z > zmin)
        c[:] += (np.array(col) - c) * g[:, None]
    mancha(.38, 5.52, .24, .20, (.47, .150, .092), .58)
    mancha(0, 5.43, .13, .12, (.47, .165, .10), .42)
    mancha(.27, 5.79, .17, .09, (.27, .12, .075), .45)
    mancha(.26, 5.64, .13, .05, (.30, .13, .085), .35)
    mancha(0, 6.2, .5, .2, (.43, .23, .135), .5)
    mancha(0, 5.0, .2, .1, (.36, .19, .12), .4)
    lab = np.clip((1 - np.clip(x / .235, 0, 1) ** 2) ** .8 * np.where(y > 5.155, .062, .074) - np.abs(y - 5.155), -.018, .018) / .018
    k = np.clip(lab, 0, 1) * (z > 1.30) * (r[:, 1] > 5)
    c += (np.array((.36, .105, .085)) - c) * (.75 * k)[:, None]
    return c


def pelo_mask(r):
    """1 donde nace el pelo"""
    x, y, z = np.abs(r[:, 0]), r[:, 1], r[:, 2]
    linea = np.where(z > .95, 6.37 - .34 * (x / .55) ** 2.2, np.where(z > .35, 5.98, 5.35))
    ruido = .014 * np.sin(x * 37 + 1.3) + .010 * np.sin(r[:, 0] * 91)
    oreja = (x > .60) & (z > .30) & (z < 1.0) & (y < 5.86)
    return np.clip((y - linea + ruido) / .10, 0, 1) * ~oreja


# ------------------------------------------------------------------ puja: materiales, enseres y render
def _mat(nombre, color=None, rug=.6, atributo=None, sss=0, brillo=.5, emite=None, tejido=0, sheen=0, trans=0):
    import bpy
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    if color is not None:
        b.inputs['Base Color'].default_value = (*color, 1)
    if atributo:
        a = nt.nodes.new('ShaderNodeAttribute')
        a.attribute_name = atributo
        nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rug
    b.inputs['Specular IOR Level'].default_value = brillo
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (1.0, .34, .18)
        b.inputs['Subsurface Scale'].default_value = .006
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen
        b.inputs['Sheen Roughness'].default_value = .45
    if emite is not None:
        b.inputs['Emission Color'].default_value = (*emite[:3], 1)
        b.inputs['Emission Strength'].default_value = emite[3]
    if trans:
        b.inputs['Transmission Weight'].default_value = trans
    if tejido:
        n, bu = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeBump')
        co = nt.nodes.new('ShaderNodeTexCoord')
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = tejido, 6
        bu.inputs['Strength'].default_value, bu.inputs['Distance'].default_value = .35, .002
        nt.links.new(co.outputs['Object'], n.inputs['Vector'])
        nt.links.new(n.outputs['Fac'], bu.inputs['Height'])
        nt.links.new(bu.outputs['Normal'], b.inputs['Normal'])
    return m


def _color(o, C, nombre='col'):
    a = o.data.attributes.new(nombre, 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.c_[C, np.ones(len(C))].astype('f4').ravel())


def _hebras(nombre, lineas, grueso, mat, punta=.25):
    """muchas curvas finas: pelo, ramitas, cuerdas. lineas = [(n, 3)]; grueso en metros (número o uno por línea)"""
    import bpy
    cu = bpy.data.curves.new(nombre, 'CURVE')
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = '3D', 1.0, 1
    cu.use_fill_caps = True
    for k, l in enumerate(lineas):
        g = grueso if np.ndim(grueso) == 0 else grueso[k]
        s = cu.splines.new('POLY')
        s.points.add(len(l) - 1)
        s.points.foreach_set('co', np.c_[l, np.ones(len(l))].astype('f4').ravel())
        s.points.foreach_set('radius', (g * np.linspace(1, punta, len(l)) ** .7).astype('f4'))
    o = bpy.data.objects.new(nombre, cu)
    bpy.context.scene.collection.objects.link(o)
    cu.materials.append(mat)
    return o


def _bola(nombre, p, r, mat, escala=(1, 1, 1), giro_=None, seg=20):
    import bpy
    import bmesh
    m = bpy.data.meshes.new(nombre)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    bm.to_mesh(m)
    bm.free()
    m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    o = bpy.data.objects.new(nombre, m)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.scale = p, escala
    if giro_ is not None:
        o.rotation_mode, o.rotation_quaternion = 'QUATERNION', giro_
    m.materials.append(mat)
    return o


REF = None


def referencia():
    """la cara de la mujer de la puja, sobre la que están dibujados surcos, tonos y pelo. La malla es la misma en todos los cuerpos:
    el vértice 5 000 cae siempre en el mismo lunar, así que cualquier otra persona hereda la receta en su sitio"""
    global REF
    if REF is None:
        REF = con_memoria(cuerpo_puja).V0
    return REF


def cabeza_y_manos(c, E, objs, arr=1.0, base=(.40, .205, .118), manos=(.36, .175, .10), pelo='raya', negro_=(.012, .009, .008), canas=.055, con_manos=True, ceja=1.0, barba=0.0, frio=0.0, ojo='brown_eye'):
    """la piel a la vista, subdividida, con arrugas, tono, cejas, pestañas y pelo. → datos para colocar lo demás"""
    import bpy
    V0, V = referencia(), c.V
    F = [c.F[k] for k in c.caras('body')]
    F = [f for f in F if V0[f, 1].min() > 3.1 and np.abs(V0[f, 0]).max() < 1.1 or con_manos and np.abs(V0[f, 0]).max() > 3.2 and V0[f, 1].min() > -.6]
    ids, G = E.recorta(V0, F)
    S = [E.malla('r', V0[ids], G, sub=2), E.malla('p', V[ids], G, sub=2)]
    r, p = (E.vertices(o) for o in S)
    d = S[0].evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    Q = np.empty(len(d.loops), int)
    d.loops.foreach_get('vertex_index', Q)
    Q = Q.reshape(-1, 4).tolist()
    for o in S:
        bpy.data.objects.remove(o)
    n = E.normales(p, Q)
    n *= np.sign(((p - p[(r[:, 1] > 5)].mean(0)) * n)[r[:, 1] > 5].sum()) or 1
    rng = np.random.default_rng(3)
    p = p + n * (arrugas(r, arr) / 100)[:, None]
    col = tono_piel(r) * (np.array(base) / (.40, .205, .118))
    pm = pelo_mask(r)
    if pelo:
        col += (np.array(negro_) - col) * pm[:, None]
    if barba:                                                                   # barba de días: sombra en mandíbula, bigote y mentón
        x, y, z = np.abs(r[:, 0]), r[:, 1], r[:, 2]
        b_ = np.clip((5.50 - y - .55 * np.clip(.62 - x, 0, 1) * 0 + .25 * np.clip(x - .30, 0, 1)) / .14, 0, 1) * np.clip((y - 4.72) / .12, 0, 1) * (z > .35)
        b_ *= 1 - np.exp(-((x / .235) ** 2 + ((y - 5.155) / .075) ** 2) ** 2) * (z > 1.2)
        b_ *= 1 - np.clip(1 - np.hypot((x - .40) / .22, (y - 5.52) / .20), 0, 1)
        col += (np.array(negro_) * 1.4 + .02 - col) * (barba * b_)[:, None]
    if frio:                                                                    # la sangre en nariz y pómulos
        g = np.exp(-(((np.abs(r[:, 0]) - .34) / .20) ** 2 + ((r[:, 1] - 5.50) / .17) ** 2)) + np.exp(-((r[:, 0] / .13) ** 2 + ((r[:, 1] - 5.42) / .12) ** 2))
        col += (np.array((.50, .14, .10)) - col) * (frio * np.clip(g, 0, 1) * (r[:, 2] > .6))[:, None]
    dedos = np.abs(r[:, 0]) > 3.2
    col[dedos] = np.array(manos) * (1 + .10 * np.sin(r[dedos] * 23).sum(1) / 3)[:, None]
    piel = _mat('piel', rug=.46, atributo='col', sss=.22, brillo=.42, tejido=900)
    o = E.malla('piel', M(p), Q, piel)
    _color(o, col)
    objs['piel'] = [o]
    # ojos
    P, uv, f, fuv = c.ojos()
    im = bpy.data.images.load(f'{CU.MH}/eyes/materials/{ojo}.png')
    mo = bpy.data.materials.new('ojo')
    mo.use_nodes = True
    nt = mo.node_tree
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = im
    b = nt.nodes['Principled BSDF']
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = .08
    b.inputs['Coat Weight'].default_value = 1.0
    oj = E.malla('ojos', M(P), f, mo, sub=1)
    l = oj.data.uv_layers.new(name='uv')
    l.data.foreach_set('uv', np.concatenate([uv[q] for q in fuv]).astype('f4').ravel())
    objs['piel'].append(oj)
    negro = _mat('pelo', negro_, .34, brillo=.6)
    cana = _mat('canas', (.30, .28, .27), .4)
    A = E.arbol([(p, Q)])
    centro = p[r[:, 1] > 5].mean(0)
    R = c.R['head']
    lado, arr_, fre = R[:, 0], R[:, 1], R[:, 2]
    # pelo: raya en medio, peinado hacia los lados y atrás
    k = np.nonzero((pm > .5) & (r[:, 1] > 5.7))[0]
    k = rng.choice(k, 9000 if pelo == 'raya' else 0)
    from mathutils import Vector
    hebras, blancas, frec = [], [], canas
    for i in k:
        q = p[i] + n[i] * .01
        s = np.sign(r[i, 0]) or 1.
        al = rng.uniform(.03, .11)
        li = [q - n[i] * .02]
        dr = s * lado * .80 - arr_ * .30 - fre * .62 + rng.normal(0, .05, 3)
        for j in range(12):
            q = q + dr / np.linalg.norm(dr) * .075
            h, nn, _, _ = A.find_nearest(Vector(q))
            nn = np.array(nn) * (1 if np.array(nn) @ (np.array(h) - centro) > 0 else -1)
            q = np.array(h) + nn * al * min(1, .35 + j / 5)
            li.append(q)
        (blancas if rng.random() < frec + 2 * frec * (abs(r[i, 0]) > .38) else hebras).append(M(np.array(li)))
    objs['pelo'] = [_hebras('pelo', hebras, .00022, negro), _hebras('canas', blancas, .00020, cana)] if hebras else []
    # cejas y pestañas
    ce = []
    cara = (r[:, 2] > 1.0)
    from scipy.spatial import cKDTree
    kd = cKDTree(r[cara][:, :2])
    ic = np.nonzero(cara)[0]
    for s in (1, -1):
        for _ in range(int(170 * ceja)):
            u = rng.beta(1.4, 1.5)
            x = s * (.115 + .33 * u)
            y = 5.945 + .040 * np.sin(np.pi * u) - .012 * u + rng.normal(0, .013) * (1.1 - .7 * u)
            i = ic[kd.query((x, y))[1]]
            q = p[i] + n[i] * .004
            t_ = lado * s * (.60 + .40 * u) + arr_ * (.45 - .75 * u) + rng.normal(0, .12, 3)
            t_ = t_ - n[i] * (t_ @ n[i]) + n[i] * .22
            L = rng.uniform(.045, .075)
            ce.append(M(np.array([q + t_ * L * ceja ** .5 * a - n[i] * .10 * L * a * a * 2 for a in (0, .5, 1)])))
    objs['pelo'].append(_hebras('cejas', ce, .00017 * ceja ** .5, negro))
    pe = []
    for g in ('helper-l-eyelashes-1', 'helper-r-eyelashes-1'):
        for k in c.caras(g):
            v = V[c.F[k]]
            raiz = np.argsort((v - c.pos('eye.L' if '-l-' in g else 'eye.R')) @ fre)
            a, b_ = v[raiz[:2]], v[raiz[2:]]
            if (a[0] - a[1]) @ (b_[0] - b_[1]) < 0:
                b_ = b_[::-1]
            for u in rng.random(7):
                q0, q1 = a[0] + (a[1] - a[0]) * u, b_[0] + (b_[1] - b_[0]) * u
                pe.append(M(np.array([q0, q0 + (q1 - q0) * .4, q0 + (q1 - q0) * .75])))
    objs['pelo'].append(_hebras('pestanas', pe, .00014, negro))
    return dict(p=p, r=r, n=n, Q=Q)


def enebro(rng, base, dire, largo, cae=(0, 0, -1)):
    """una ramita de enebro: tallo, ramillas que cuelgan y hojas en escama. → (tallos, hojas, bayas)"""
    base, d, cae = np.array(base, float), np.array(dire, float), np.array(cae, float)
    d /= np.linalg.norm(d)
    tallo, hojas, bayas = [], [], []
    def rama(p, d, L, niv):
        n = 12
        pts = [p]
        for i in range(n):
            d = d + cae * .05 * (1 + niv) + rng.normal(0, .05, 3)
            d /= np.linalg.norm(d)
            p = p + d * L / n
            pts.append(p)
            if niv < 2 and i > (2 if niv == 0 else 0):
                for _ in range(2 if niv == 0 else 1):
                    e = np.cross(d, rng.normal(0, 1, 3))
                    e = d * .75 + e / np.linalg.norm(e) * .65
                    rama(p, e / np.linalg.norm(e), L * (.42 if niv == 0 else .40) * rng.uniform(.6, 1.1) * (1.1 - .5 * i / n), niv + 1)
        (tallo if niv == 0 else hojas).append(np.array(pts))
        if niv == 1 and rng.random() < .30:
            bayas.append(pts[int(rng.integers(3, 9))])
    rama(base, d, largo, 0)
    return tallo, hojas, bayas


CAM_PUJA = dict(az=48, alt=1, dist=2.80, lente=80, a=(.205, -.375, .338))


def monta_puja():
    import bpy
    import estudio as E
    from mathutils import Vector
    c = con_memoria(cuerpo_puja)
    sc = E.nuevo(1)
    objs = {}
    cab = cabeza_y_manos(c, E, objs)
    d = {k: np.load(os.path.join(CACHE, f'puja_{k}.npz')) for k in ('blusa', 'tunica', 'manto')}
    lana = _mat('manto', rug=.85, atributo='col', sheen=.35, tejido=420)
    seda = _mat('blusa', rug=.62, atributo='col', sheen=.2, tejido=700)
    pano = _mat('tunica', (.020, .022, .040), .85, sheen=.25, tejido=420)
    uv = d['manto']['uv']
    o = E.malla('manto', E.suaviza(d['manto']['v'], d['manto']['f'].tolist(), 2), d['manto']['f'].tolist(), lana, sub=1)
    s = o.modifiers.new('g', 'SOLIDIFY')
    s.thickness = .0035
    col = np.tile((.27, .024, .034), (len(uv), 1)).astype(float)
    w = uv[:, 1]
    lista = ((w > .022) & (w < .034)) | ((w > .050) & (w < .056))                        # la orilla tejida
    col[lista] = (.50, .27, .07)
    u = uv[:, 0]
    fl = (np.abs(u - .06) < .004) | (np.abs(u - .94) < .004) | (np.abs(u - .085) < .012) | (np.abs(u - .915) < .012)
    col[fl] = (.42, .24, .08)
    _color(o, col)
    vb, r = d['blusa']['v'].copy(), d['blusa']['r']
    nb = E.normales(vb, d['blusa']['f'].tolist())
    nb *= np.sign((nb[:, 1] * -1 * (r[:, 2] > .5) * (np.abs(r[:, 0]) < .8)).sum())
    pl = np.clip((r[:, 2] - .1) / .4, 0, 1) * np.clip((1.15 - np.abs(r[:, 0])) / .3, 0, 1) * np.clip((4.6 - r[:, 1]) / .5, 0, 1)
    ab = np.arctan2(r[:, 0], 5.2 - r[:, 1])                                       # pliegues que irradian desde el cuello
    vb += nb * (pl * (.0032 * np.sin(23 * ab + 1.2 * np.sin(3 * r[:, 1])) + .0022 * np.sin(41 * ab + 2 * r[:, 1])))[:, None]
    y_v = lambda x: 3.50 + np.where(x > .06, 1.05, 1.62) * np.abs(x - .06) ** .92
    dv = (r[:, 1] - y_v(r[:, 0])) / 1.8
    vb += nb * (.0045 * np.exp(-(dv / .085) ** 4) * pl)[:, None]
    fb = [f for f in d['blusa']['f'].tolist() if not (r[f, 2].min() > -.1 and np.abs(r[f, 0]).max() < 1.0 and dv[f].min() > .055)]
    ib, fb = E.recorta(vb, fb)
    vb, r, dv = vb[ib], r[ib], dv[ib]
    vb = E.orillas(len(vb), fb, 32) @ vb
    ob = E.malla('blusa', vb, fb, seda, sub=1)
    o_s = ob.modifiers.new('g', 'SOLIDIFY')
    o_s.thickness = .002
    col = np.tile((.46, .37, .25), (len(r), 1)).astype(float)
    codo, mun = c.cabeza['lowerarm01.R'] * (-1, 1, 1), c.cabeza['wrist.R'] * (-1, 1, 1)
    eje = (mun - codo) / np.linalg.norm(mun - codo)
    t = (r * np.where(r[:, :1] < 0, (-1, 1, 1), (1, 1, 1)) - codo) @ eje - np.linalg.norm(mun - codo)
    for a, b, q in ((-.52, -.44, (.20, .022, .04)), (-.42, -.38, (.05, .10, .28)), (-.36, -.28, (.20, .022, .04))):    # franjas del puño
        col[(t > a) & (t < b) & (np.abs(r[:, 0]) > 2.9)] = q
    # el cuello, cruzado: la banda tejida baja en V desde los hombros y el lado derecho monta sobre el izquierdo
    fr = r[:, 2] > .2
    su = lambda x, a=.045: np.clip(x / a + .5, 0, 1)                                # bordes suaves: la malla es de 1 cm y un corte seco dentea
    def tinta(m, c_):
        col[:] += (np.array(c_) - col) * (m * fr * su(1.05 - np.abs(r[:, 0]), .1))[:, None]
    tinta(su(.095 - np.abs(dv)) * su(r[:, 1] - 3.38, .1), (.19, .020, .036))
    tinta(np.exp(-((dv - .085) / .026) ** 2) * .9, (.46, .27, .08))
    tinta(su(.09 - np.abs(r[:, 0] - .06 - (3.50 - r[:, 1]) * .55), .08) * su(3.52 - r[:, 1], .1) * su(r[:, 1] - 1.5, .1), (.19, .020, .036))
    _color(ob, col)
    ot = E.malla('tunica', d['tunica']['v'], d['tunica']['f'].tolist(), pano, sub=1)
    ot.modifiers.new('g', 'SOLIDIFY').thickness = .004
    objs['ropa'] = [o, ob, ot]
    # collar: coral, turquesa y un dzi, colgando sobre el pecho
    pecho = lambda k: [f for f in d[k]['f'].tolist() if np.abs(d[k]['r'][f, 0]).max() < 1.45 and d[k]['r'][f, 1].min() > .8]
    bajo = [q for q in cab['Q'] if cab['r'][q, 1].max() < 4.75 and np.abs(cab['r'][q, 0]).max() < 1.3]
    A = E.arbol([(vb, [f for f in fb if np.abs(r[f, 0]).max() < 1.45 and r[f, 1].min() > .8]), (d['tunica']['v'], pecho('tunica')), (M(cab['p']), bajo)])                    # solo el torso: las manos no llevan collar
    coral, turq, agata, plata = _mat('coral', (.46, .045, .025), .28, sss=.1), _mat('turquesa', (.055, .30, .30), .35), _mat('dzi', (.035, .018, .012), .16), _mat('plata', (.55, .52, .48), .3)
    rng = np.random.default_rng(12)
    cu, joyas = M(c.pos('neck01')), []
    ej = [M(c.R['spine01'][:, k] * 10) for k in range(3)]
    for rad, cae, patron in ((.085, .115, 'ctccctcc'), (.095, .185, 'cctcccdccctcc')):
        ang = np.linspace(-1.35, 1.35, 260)
        pts = []
        for a in ang:
            q = cu + ej[0] * rad * np.sin(a) * 1.0 - ej[1] * (cae * np.cos(a) ** 1.0 - .02) + ej[2] * .5
            h = A.ray_cast(Vector(q), Vector(-ej[2]), .8)[0]
            pts.append(np.array(h) if h is not None else (pts[-1] if pts else q))
        pts = E.suaviza(np.array(pts), [[i, i + 1] for i in range(len(pts) - 1)], 25)
        sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        x, i = .004, 0
        med = sl[-1] / 2
        while x < sl[-1]:
            t = patron[i % len(patron)]
            if abs(x - med) < .012 and 'd' in patron:
                t = 'd'
            elif t == 'd':
                t = 'c'
            R_, m, es = dict(c=(.0046, coral, (1.25, 1, 1)), t=(.0060, turq, (1.05, 1, 1)), d=(.0058, agata, (2.7, 1, 1)))[t]
            R_ *= rng.uniform(.88, 1.12)
            an = R_ * es[0]
            q = np.array([np.interp(x + an, sl, pts[:, k]) for k in range(3)])
            q2 = np.array([np.interp(x + an + .004, sl, pts[:, k]) for k in range(3)])
            joyas.append(_bola('cuenta', q + ej[2] * R_ * .9, R_, m, es, Vector(q2 - q).to_track_quat('X', 'Z')))
            x += 2 * an + .0006
            i += 1
    objs['joyas'] = joyas
    # el enebro en la pinza y lo que ya ha caído
    rng = np.random.default_rng(21)
    yema = M((c.pos('finger1-3.R', True) + c.pos('finger2-3.R', True)) / 2)
    verde, madera, baya = _mat('enebro', (.075, .125, .062), .7), _mat('tallo', (.13, .075, .045), .8), _mat('baya', (.03, .035, .085), .5)
    T_, H_, B_ = [], [], []
    for q, di, L in ((yema + (.0, .0, .018), (.25, -.35, -1), .150), (yema + (.002, 0, .015), (-.25, -.10, -1), .115), (yema + (0, 0, .015), (.05, -.60, -.8), .105)):
        a, b, e = enebro(rng, q, di, L)
        T_, H_, B_ = T_ + a, H_ + b, B_ + e
    # el altar: montón de enebro que empieza a arder sobre las piedras
    brasa = np.array((yema[0] + .015, yema[1] - .035, .062))
    for k in range(34):
        a_ = rng.uniform(0, 6.28)
        ra = rng.uniform(.085, .17)                                             # en corro: el centro queda abierto y se ven las brasas
        q = brasa + (ra * np.cos(a_), ra * np.sin(a_), -.050 + rng.uniform(0, .022))
        a, b, e = enebro(rng, q, (np.cos(a_ + 1), np.sin(a_ + 1), rng.uniform(.05, .5)), rng.uniform(.07, .12), (0, 0, -.6))
        T_, H_, B_ = T_ + a, H_ + b, B_ + e
    objs['enebro'] = [_hebras('tallos', T_, .0014, madera, .5), _hebras('hojas', H_, .00115, verde, .45)]
    objs['enebro'] += [_bola('baya', b, .0033, baya, seg=12) for b in B_]
    ascua = []
    for k, (corte, f) in enumerate(((.50, 9), (.42, 16), (.60, 5))):                # carbón con ceniza: el fuego solo asoma por las grietas
        m = _mat(f'ascua{k}', (.055, .048, .046), .95)
        nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
        co, no, ra, mu = (nt.nodes.new(t) for t in ('ShaderNodeTexCoord', 'ShaderNodeTexNoise', 'ShaderNodeValToRGB', 'ShaderNodeMath'))
        no.inputs['Scale'].default_value, no.inputs['Detail'].default_value = 1.6, 5
        e = ra.color_ramp.elements
        e[0].position, e[0].color = corte, (0, 0, 0, 1)
        e[1].position, e[1].color = min(corte + .16, .99), (1.0, .30, .045, 1)
        e.new(corte + .05).color = (.75, .045, .004, 1)
        mu.operation, mu.inputs[1].default_value = 'MULTIPLY', 1
        oi = nt.nodes.new('ShaderNodeObjectInfo')
        va = nt.nodes.new('ShaderNodeVectorMath')
        va.operation = 'ADD'
        nt.links.new(co.outputs['Generated'], va.inputs[0])
        nt.links.new(oi.outputs['Location'], va.inputs[1])
        sc_ = nt.nodes.new('ShaderNodeVectorMath')
        sc_.operation, sc_.inputs[3].default_value = 'SCALE', 1.0
        nt.links.new(va.outputs[0], sc_.inputs[0])
        nt.links.new(sc_.outputs[0], no.inputs['Vector'])
        nt.links.new(no.outputs['Fac'], ra.inputs['Fac'])
        nt.links.new(ra.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = f
        ascua.append(m)
    objs['brasa'] = []
    for k in range(260):
        a_ = rng.uniform(0, 6.28)
        ra = .15 * np.sqrt(rng.random())
        objs['brasa'].append(_bola('ascua', brasa + (ra * np.cos(a_), ra * np.sin(a_), -.040 - 1.1 * ra ** 2 + rng.uniform(-.008, .012)), rng.uniform(.006, .016), ascua[int(rng.choice(3, p=(.45, .25, .30)))], tuple(rng.uniform(.5, 1.5, 3)), seg=14))
    piedra = _mat('piedra', (.16, .155, .165), .95, tejido=60)
    objs['piedra'] = []
    for k in range(22):
        a_ = 6.28 * k / 22 + rng.uniform(-.1, .1)
        objs['piedra'].append(_bola('piedra', brasa + (.21 * np.cos(a_), .21 * np.sin(a_), -.085 + rng.uniform(-.01, .012)), .045, piedra, tuple(rng.uniform((.8, .7, .5), (1.4, 1.1, .8))), seg=16))
    # luz: el fuego, a la altura de las manos; el cielo antes del alba, frío, por detrás; y un relleno mínimo
    cara = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
    fuego = (1.0, .47, .17)
    E.luz(brasa + (.12, -.30, .20), cara, 8.6, .26, fuego)
    E.luz(brasa + (0, -.02, -.034), brasa + (0, 0, 1), .85, .22, fuego)
    E.luz(cara + (-.9, .75, .75), cara, 34, .7, (.40, .56, 1.0))
    E.luz(cara + (-1.3, -1.2, .8), cara, 4.5, 1.2, (.55, .64, 1.0))
    E.ambiente((.10, .14, .30), .16)
    cam = E.camara(**CAM_PUJA)
    return c, sc, objs, cam, dict(yema=yema, brasa=brasa, cara=cara)


# ------------------------------------------------------------------ puja: del render al objetivo que se pinta
def puntos_en_cuadro(sc, cam, pts):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    import bpy
    bpy.context.view_layer.update()                                           # sin esto la cámara aún no sabe dónde está
    return {k: tuple(world_to_camera_view(sc, cam, Vector(p)))[:2] for k, p in pts.items()}


def fondo_khumbu(W, H, rumbo=62, cy=1.22, hfov=54):
    """el hueco de cielo entre el hombro oeste y el Nuptse, desde el campo base (relieve real)"""
    sys.path.append(os.path.join(AQUI, 'motor'))
    import escena as ES
    import render3d as R3
    r = os.path.join(CACHE, f'fondo_{W}_{rumbo}_{cy}_{hfov}.npz')
    if not os.path.exists(r):
        niv, _, _ = ES.terreno()
        cam = ES.camara_de(dict(latlon=(28.0042, 86.8570), ojo=3, rumbo=rumbo, hfov=hfov, cy=cy, sol=(110, 12)), W, H)
        b = R3.render(cam, niv, sol=R3.vector_sol(110, 12), tmax=60000.0)
        np.savez(r, **{k: np.nan_to_num(b[k], posinf=1e9).astype('f4') for k in ('dist', 'nx', 'ny', 'nz', 'pz')})
    return np.load(r)


def cuadro_puja(fig, W, H, seed=5364, corre=0.0):
    """fig: render RGBA de la figura. → T, regiones, rumbo del trazo y mapa de detalle"""
    import cv2
    from PIL import Image
    from base import F32, Ctx, blur, mixc, ramp, ridged, smooth
    from paisajes import banderas
    A = cv2.imread(fig, cv2.IMREAD_UNCHANGED).astype(F32)
    A = cv2.resize(A / (65535 if A.max() > 255 else 255), (W, H), interpolation=cv2.INTER_AREA if A.shape[1] > W else cv2.INTER_CUBIC)
    A = np.clip(A[..., [2, 1, 0, 3]], 0, 1)
    pt = np.load(fig.replace('.png', '.npz'))
    P = lambda k: np.array((pt[k][0], 1 - pt[k][1]))
    ctx = Ctx(W, H, seed)
    U = ctx.U
    u, v = ctx.uv()
    # ---- fondo: noche que se va
    b = fondo_khumbu(W, H)
    terr = b['dist'] < 1e8
    cielo = ramp([(0, (17, 24, 62)), (.30, (30, 44, 98)), (.62, (72, 88, 148)), (1, (136, 138, 178))], np.clip(v * 1.55 + .10 * (ctx.fbm(2.2, 4, sx=.5) - .5) + .10 * smooth(.45, 0, np.abs(u - .74)), 0, 1))
    luz_ = np.clip(.46 + .55 * b['nz'] - .30 * b['nx'], 0, 1)
    hielo = smooth(.30, .62, ctx.fbm(16, 4, sx=.7)) * smooth(.36, .10, np.abs(u - .74 - .10 * (v - .4))) * smooth(.30, .55, v)
    roca = ramp([(0, (12, 15, 36)), (.5, (28, 35, 74)), (1, (66, 78, 128))], np.clip(luz_ * .85 + .10 * (ctx.fbm(9, 4) - .5) + .34 * hielo, 0, 1))
    k = (1 - np.exp(-np.where(terr, b['dist'], 0) / 9000.0)) * .5
    T = np.where(terr[..., None], mixc(roca, (58, 72, 128), k), cielo).astype(F32)
    T = blur(T[..., 0], 5 * U), blur(T[..., 1], 5 * U), blur(T[..., 2], 5 * U)
    T = np.stack(T, -1)
    reg = np.where(terr, 4, 0).astype(np.uint8)
    # las banderas, detrás y sin foco, colgadas de lado a lado
    F, rf, df = T.copy(), reg.copy(), np.zeros((H, W), F32)
    banderas(F, rf, df, [(-.04, .06), (.42, .34), (1.04, -.06)], 13, .06, 3, viento=(.40, .3), brillo=.34, sombra_=(60, 70, 130))
    banderas(F, rf, df, [(.46, -.05), (.84, .30), (1.05, .30)], 8, .05, 1, viento=(.40, .3), brillo=.27, sombra_=(60, 70, 130))
    m = blur(df, 6.5 * U)[..., None]
    T = T + (np.stack([blur(F[..., c], 6 * U) for c in range(3)], -1) - T) * np.clip(m * 1.1, 0, .92)
    # resplandor de la brasa en el aire
    f0 = P('brasa')
    r = np.hypot((u - f0[0]) * W / H, v - f0[1])
    T = T + (COLF(255, 142, 60) - T) * (.52 * np.exp(-(r / .17) ** 2) + .16 * np.exp(-(r / .46) ** 2))[..., None]
    # ---- la figura
    a = A[..., 3:]
    C = A[..., :3] / np.maximum(a, 1e-3) * 255
    T = T * (1 - a) + np.clip(C, 0, 255) * a
    fig_ = a[..., 0] > .5
    reg[fig_] = 5
    rumbo = np.full((H, W), np.nan, F32)
    rumbo[~fig_ & ~terr] = -.10
    # la luz de las brasas se derrama
    br = np.where((T[..., 0] > 215) & (T[..., 2] < 150) & (v > .86), 1, 0).astype(F32)
    T = T + COLF(255, 120, 40) * (.55 * blur(br, 9 * U) + .5 * blur(br, 26 * U))[..., None]
    # ---- humo: nace en la brasa, sube, se enrosca y se va hacia el hueco del cielo
    sube = lambda F, k=1.0: F if not corre else cv2.remap(F.astype(F32), (u * W - .5).astype(F32), ((v + corre * k) * H - .5).astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    h = np.clip((f0[1] - v) / f0[1], -.2, 1.2)                                                       # altura desde la brasa
    hp = np.clip(h, 0, 1.2)
    eje = lambda q, fase, amp: f0[0] + .012 + .16 * q ** 1.5 + amp * np.sin(6.0 * q + fase) * q ** .8
    warp = sube(ctx.fbm(3.2, 4) - .5)
    warp2 = sube(ctx.fbm(6.0, 3) - .5, 1.25)
    hum = np.zeros((H, W), F32)
    hilos = np.zeros((H, W), F32)
    for fase, amp, an, kk in ((.3, .050, .075, .9), (2.4, .075, .095, .8), (4.4, .045, .055, .75)):
        ancho = .010 + an * hp ** .75 * 1.6
        s = (u - eje(hp, fase, amp) + (.16 * warp + .05 * warp2) * hp ** .7) / ancho
        cuerpo = np.exp(-s ** 2) * smooth(.0, .20, h)
        fil = ridged(np.clip(.5 + .30 * np.sin(3.1 * s + 5 * warp + fase) + .35 * warp2, 0, 1)) ** 2.2
        hum = np.maximum(hum, kk * cuerpo * (.50 + .70 * fil) * smooth(1.35, .60, hp))
        hilos = np.maximum(hilos, cuerpo * fil)
    # una lengua que se queda abajo y le roza el pecho
    s = (v - (f0[1] - .10 - .20 * np.clip(f0[0] - u, 0, 1) ** .8) + .10 * warp + .03 * warp2) / (.018 + .085 * np.clip(f0[0] - u, 0, 1))
    leng = np.exp(-s ** 2) * smooth(0, .04, f0[0] - u) * smooth(.40, .10, f0[0] - u) * (.4 + .6 * smooth(.35, .7, sube(ctx.fbm(7, 3), .6)))
    hum = np.clip(np.maximum(hum, .50 * leng), 0, 1) * .74
    hum *= 1 - .72 * blur(fig_.astype(F32), 1.5 * U) * smooth(.55, .30, h)                                 # abajo, el humo pasa por detrás de la mano y la rama
    calor = np.exp(-(r / .26) ** 2)
    ch = ramp([(0, (92, 104, 156)), (.5, (156, 164, 196)), (1, (214, 214, 226))], np.clip(.25 + .75 * hilos + .3 * (sube(ctx.fbm(8, 3)) - .5), 0, 1))
    ch = ch + (COLF(255, 178, 112) - ch) * (.80 * calor)[..., None]
    T = T + (ch - T) * hum[..., None]
    reg[(hum > .30) & ~fig_] = 1
    # el trazo del humo sigue al humo
    gx, gy = np.gradient(blur(hum, 3 * U), axis=1), np.gradient(blur(hum, 3 * U), axis=0)
    th = np.arctan2(gx, -gy)
    m = (hum > .16) & (np.hypot(gx, gy) > 1e-4)
    rumbo[m & ~fig_] = th[m & ~fig_]
    # chispas
    rng = np.random.default_rng(9)
    for _ in range(26):
        q = rng.beta(1.2, 2.2) * .75
        x, y = eje(q, rng.uniform(0, 6), .06) + rng.normal(0, .03), f0[1] - q * f0[1]
        L = rng.uniform(3, 8) * U
        an = rng.uniform(-.9, .9)
        cv2.line(T, (int(x * W), int(y * H)), (int(x * W + L * np.sin(an)), int(y * H - L * np.cos(an))), (255, 196 + 40 * rng.random(), 110), max(1, int(round(rng.uniform(.8, 1.8) * U))), cv2.LINE_AA)
    # ---- dónde afinar el pincel
    det = np.zeros((H, W), F32)
    el = lambda k, rx, ry: ((u - P(k)[0]) * W / H / rx) ** 2 + ((v - P(k)[1]) / ry) ** 2 < 1
    det[(el('cara', .17, .19) | el('mano', .13, .12) | el('mano_i', .10, .08) | el('collar', .11, .13)) & fig_] = 1
    det[(el('ojo_d', .040, .026) | el('ojo_i', .032, .026) | el('boca', .050, .030) | el('yema', .045, .04)) & fig_] = 2
    prot = blur(np.where(fig_, .55, 0).astype(F32) + np.where(det > .5, .30, 0), 6 * U)
    return dict(T=np.clip(T, 0, 255), reg=reg, rumbo=rumbo, detalle=det, protege=np.clip(prot, 0, .9))


COLF = lambda *c: np.array(c, np.float32)


if __name__ == '__main__':
    os.makedirs(CACHE, exist_ok=True)
    if sys.argv[1:3] == ['puja', 'telas']:
        telas_puja(*([sys.argv[3].split(',')] if len(sys.argv) > 3 else []))
    elif sys.argv[1:3] == ['puja', 'render']:
        import estudio as E
        W = int(sys.argv[3])
        c, sc, objs, cam, pt = monta_puja()
        sal = os.path.abspath(sys.argv[4])
        k = c.pos
        g = {'cara': pt['cara'], 'mano': M((k('wrist.R') + k('finger3-3.R', True)) / 2), 'mano_i': M((k('wrist.L') + k('finger3-3.L', True)) / 2), 'collar': M(k('spine01') + (0, 0, 1.6)),
             'ojo_d': M(k('eye.R', True)), 'ojo_i': M(k('eye.L', True)), 'boca': M(k('oris04.L')), 'yema': pt['yema'], 'brasa': pt['brasa'] - (0, 0, .045)}
        np.savez(sal.replace('.png', '.npz'), **puntos_en_cuadro(sc, cam, g))
        E.render(sal, W, W * 9 // 16, int(sys.argv[5]) if len(sys.argv) > 5 else 48)
    elif sys.argv[1:3] == ['puja', 'pinta']:                                    # pinta RENDER.png ANCHO SALIDA.png [--objetivo]
        from PIL import Image
        import lienzo as L
        W, sal = int(sys.argv[4]), sys.argv[5]
        H = W * 9 // 16
        e = cuadro_puja(sys.argv[3], W, H)
        Image.fromarray(e['T'].astype(np.uint8)).save(sal.replace('.png', '_objetivo.png'))
        if '--objetivo' not in sys.argv:
            orden = L.camino([(.62, .95), (.60, .75), (.72, .4), (.85, .1), (.95, .5), (.9, .9), (.5, .05), (.1, .1), (.05, .5), (.2, .3), (.2, .6), (.15, .9), (.4, .85), (.35, .55), (.35, .35), (.36, .3), (.5, .7), (.58, .75)])
            Image.fromarray(L.pinta(e['T'], e['reg'], 5364, rumbo=e['rumbo'], detalle=e['detalle'], protege=e['protege'], orden=orden, tono=L.NOCHE)).save(sal)
