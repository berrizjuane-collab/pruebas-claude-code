"""figuras.py — piel, pelo y materiales comunes a todas las personas de la pieza, sobre una cara de referencia.

La malla de MakeHuman es la misma en todos los cuerpos: lo dibujado una vez (surcos, tonos, nacimiento del pelo) vale para cualquiera.
"""
import os

import numpy as np

import cuerpo as CU
from cuerpo import Cuerpo, alcanza, curva_dedos, edad, giro, pinza

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(CU.CACHE, 'figura')
M = Cuerpo.metros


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


def cabeza_y_manos(c, E, objs, arr=1.0, base=(.40, .205, .118), manos=(.36, .175, .10), pelo='raya', negro_=(.012, .009, .008), canas=.055, con_manos=True, ceja=1.0, barba=0.0, frio=0.0, ojo='brown_eye', arco=1.0, ceno=0.0):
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
    piel = _mat('piel', rug=.55, atributo='col', sss=.22, brillo=.22, tejido=900)
    o = E.malla('piel', M(p), Q, piel)
    _color(o, col)
    objs['piel'] = [o]
    # ojos
    P, uv, f, fuv = c.ojos()
    im = bpy.data.images.load(CU.trae(f'eyes/materials/{ojo}.png'))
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
            y = 5.945 + .040 * arco * np.sin(np.pi * u) - .012 * u - ceno * (1 - .45 * u) + rng.normal(0, .013) * (1.1 - .7 * u)
            i = ic[kd.query((x, y))[1]]
            q = p[i] + n[i] * .004
            t_ = lado * s * (.60 + .40 * u) + arr_ * (.45 - .75 * u) * (.35 + .65 * arco) + rng.normal(0, .12, 3)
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


def puntos_en_cuadro(sc, cam, pts):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    import bpy
    bpy.context.view_layer.update()                                           # sin esto la cámara aún no sabe dónde está
    return {k: tuple(world_to_camera_view(sc, cam, Vector(p)))[:2] for k, p in pts.items()}
