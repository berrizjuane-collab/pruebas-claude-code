"""fila.py — los que pasan. De noche, en la Banda Amarilla: tres personas de hoy, con plumífero de una pieza, oxígeno y frontal, llegan al anclaje
donde la cuerda se divide y giran a la izquierda. La luz que hay es la que llevan puesta.

    python fila.py boceto t1,t2…          la postura, en gris y al momento
    python fila.py cose 0|1|2             la ropa de cada quien, simulada durante todo el gesto
    python fila.py pinta t1,t2…           color (Cycles), malla y pinceladas de cada instante
"""
import os
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')]
import bpy
import cv2

import equipo as EQ
import raster as RA
import roca
import sastre as SA
import vestir as VE
from figura import *
import ropa as HZ

W, H = 1920, 1080
CAM = dict(W=W, H=H, ojo=(-2.10, .06, 2.10), mira=(.36, -.13, -.22), lente=37, corr=(0, 0))
QUIEN['uno'] = dict(formas={JM: .75, VM: .25, UM: 1.0, 'head/head-oval': .3, **rasgos(1.0)}, edad=.5, gesto=gesto(**par('UpperLidClosed', .10), **par('LowerLidUp', .40), **par('CheekUp', .25), **par('BrowDown', .30)), piel=dict(foto='middleage_lightskinned_male_diffuse2.png', tinte=(.86, .66, .54), sangre=1.0, relieve=.0011), vello=(0, .003, (.06, .04, .03)), iris=(.07, .05, .03),
                    traje=(.60, .155, .018), refuerzo=(.035, .036, .044), casco=(.66, .62, .55), mochila=(.10, .12, .16), guante=(.045, .045, .052), bota=(.60, .30, .03))
QUIEN['dos'] = dict(QUIEN['uno'], formas={JF: .8, VF: .2, UF: 1.0, 'head/head-oval': .3}, traje=(.035, .115, .30), casco=(.70, .14, .05), mochila=(.45, .07, .03), bota=(.08, .09, .10), piel=dict(foto='middleage_lightskinned_female_diffuse.png', tinte=(.84, .62, .50), sangre=1.0, relieve=.0010))
QUIEN['tres'] = dict(QUIEN['uno'], formas={JM: .4, VM: .6, UM: 1.0}, traje=(.42, .035, .030), casco=(.20, .30, .42), mochila=(.09, .10, .12))
LOSA = {}


def losa():
    if not LOSA:
        LOSA['a'] = roca.Losa(canto=lambda y: 1.95 + .30 * y)
    return LOSA['a']


ANCLA = losa().apoyo(-.50, .30, .012)                                                 # donde la cuerda se divide
CLIC, TRAS = 9.72, 2.70                                                                # segundos de película: el primer mosquetón, y lo que tarda en llegar el siguiente


def pista(*k):
    """valores en el tiempo, con salida y llegada suaves: pista((t, valor), …)(t)"""
    T, V = [float(a) for a, _ in k], [np.asarray(b, float) for _, b in k]

    def f(t):
        if t <= T[0]:
            return V[0]
        for i in range(len(T) - 1):
            if t < T[i + 1]:
                u = (t - T[i]) / (T[i + 1] - T[i])
                return V[i] + (V[i + 1] - V[i]) * (u * u * (3 - 2 * u))
        return V[-1]
    return f


Q = pista((-8.1, -3.9), (-5.4, -2.62), (-3.2, -1.55), (-2.7, -1.32), (-1.5, -.66), (-.45, -.04), (.45, .04), (1.6, .56), (2.7, 1.18), (4.1, 1.95), (5.4, 2.70), (8, 4.1))


def senda(q):
    """por dónde va la cadera (x, y de la pared) a q metros del anclaje: antes sube en diagonal, después se va a la izquierda"""
    w = .5 * (q + np.sqrt(q * q + .05))
    return np.array((.05 - .845 * (q - w) - .99 * w, -.20 + .535 * (q - w) + .085 * w))


def _pie(s, saltos, des):
    """un pie: quieto en su sitio hasta que le toca; entonces se levanta, pasa por fuera y muerde más allá"""
    sitio = lambda k: senda(float(Q(k + .95))) + np.array(des[0]) + (np.array(des[1]) - des[0]) * float(ss(-.4, 1.0, k))
    v = [k for k in saltos if k <= s]
    if not v:
        return sitio(saltos[0] - 1.35), 0.0
    k = v[-1]
    an = sitio(saltos[saltos.index(k) - 1]) if k != saltos[0] else sitio(k - 1.35)
    u = np.clip((s - k) / .52, 0, 1)
    return an + (sitio(k) - an) * (u * u * (3 - 2 * u)), float(np.sin(np.pi * u))


SALTO = {'L': (-7.8, -6.5, -5.2, -3.9, -2.60, -1.25, .75, 2.05, 3.35, 4.65, 5.95), 'R': (-7.15, -5.85, -4.55, -3.25, -1.95, -.80, 1.42, 2.72, 4.0, 5.3, 6.6)}
DES = {'L': ((-.38, -.52), (-.34, -.64)), 'R': ((.16, -.86), (.20, -.84))}


def anda(t, k, cansa=1.0, mira=None):
    """la misma huella para quien pase por ella; k: cuántos van delante"""
    L = losa()
    s = t - CLIC - TRAS * k
    q = float(Q(s))
    gira = s1(.35, 1.9, s)                                                             # cuánto ha girado ya hacia la izquierda
    alto = .5 * (sum(_pie(s - .10, SALTO[l], DES[l])[1] for l in 'LR'))
    x, y = senda(q)
    y = y + .030 * alto - .035 * cansa * s1(.8, .2, abs(np.sin(s * 1.16))) * 0 + .006 * np.sin(2 * np.pi * t / 2.9 + k * 2)
    x = x + .030 * (np.sin((s + .2) * np.pi / .65) * .5)
    cad = np.array((x, y, L.frente(np.clip(x, -3.2, 1.75), y) + .40 + .03 * gira))
    pies = {}
    for l, ab in (('L', -1), ('R', 1)):
        p, up = _pie(s, SALTO[l], DES[l])
        xb = np.clip(p[0], -3.3, 1.95)
        ru = -152 + 34 * gira + (4 if l == 'L' else -4)
        z = L.apoyo(xb, p[1]) + ((p[0] - xb), 0, 0)
        su = z - eje(ru) * (.215 - .10 * gira) - (0, .012, 0) + np.array((0, .10, .13)) * up
        pies[l] = (su, ru, -5 + 26 * up, eje(ru + ab * 14 + 8) + (0, .42, 0))
    # la mano derecha empuja el puño por la cuerda, a tirones; la izquierda busca la roca, y en el anclaje, el mosquetón
    tir = lambda f, d=1.3: float(Q((np.floor((s + f) / d) + s1(.55, 1.0, ((s + f) / d) % 1.0)) * d - f + .25))
    hd = senda(min(tir(.55), .06)) + (.25, .43)
    j = L.apoyo(min(hd[0], 1.8), hd[1], .15) + (max(hd[0] - 1.8, 0), 0, 0)
    hi = senda(min(tir(1.10), -.35)) + (-.36, .28)
    a0 = L.apoyo(min(hi[0], 1.8), hi[1], .10) + (max(hi[0] - 1.8, 0), 0, 0)
    a1 = ANCLA + (.115, -.050, .067)
    va_ = s1(-.95, -.12, s)
    mi = a0 + (a1 - a0) * va_ + np.array((.02, -.02, .13)) * np.sin(np.pi * va_)
    ci = senda(max(tir(.95), .05)) + (-.43, .49)                                        # y luego las dos van por la cuerda de la izquierda
    cd = senda(max(tir(.30), .05)) + (-.06, .52)
    b1, b2 = L.apoyo(ci[0], ci[1], .13), L.apoyo(cd[0], cd[1], .15)
    w1, w2 = s1(.55, 1.05, s), s1(1.05, 1.65, s)
    mi = mi + (b1 - mi) * w1 + np.array((0, 0, .06)) * np.sin(np.pi * w1)
    md = j + (b2 - j) * w2 + np.array((0, -.02, .10)) * np.sin(np.pi * w2)
    tiron = .010 * np.exp(-((s - .02) / .05) ** 2)
    mi = mi + (-tiron, -tiron, 0)
    m0 = cad + np.array((-.75, .42, -.35))
    m1, m2 = a1 + (-.10, -.06, .04), cad + np.array((-1.6, .22 - .10 * cansa, .30))
    mm = m0 + (m1 - m0) * s1(-1.5, -.5, s)
    mm = mm + (m2 - mm) * s1(.35, 1.2, s)
    if mira is not None:
        mm = mira(s, mm)
    f = lambda a, b, w: tuple(np.array(a, float) + (np.array(b, float) - a) * w)
    return dict(cadera=cad, rumbo=-150 + 36 * gira + 4 * np.sin(s * 2.4), inclina=22 - 4 * gira + 3 * cansa * alto, ladea=2 * np.sin(s * 4.8), pecho=f((17, 13, 3), (15, 6, 0), gira), hombros={'L': (10, 10), 'R': (6, 2)}, mira=mm, pies=pies,
                manos={'L': (mi, f((-.80, .32, -.48), (-.86, .20, -.42), w1), f((.12, .82, .58), (.0, .85, .5), w1), (-.05, -.95, .45)), 'R': (md, f((-.35, .62, -.70), (-.80, .22, -.50), w2), f((.75, .15, .62), (.1, .85, .5), w2), (.65, -.80, .30))})


def estado0(t):
    """quien va delante"""
    return anda(t, 0, .8)


def estado1(t):
    """quien viene detrás levanta la cara: es la única mirada que se ve entera"""
    return anda(t, 1, 1.2, lambda s, m: m + (np.array((-.9, .55, 1.1)) + ANCLA - m) * s1(-3.9, -3.2, s) * s1(-1.0, -1.7, s))


def estado2(t):
    return anda(t, 2, 1.0)


T0, T1 = 8.4, 15.7
DENSO = [round(T0 + .1 * i, 2) for i in range(int(round((T1 - T0) / .1)) + 1)]              # la forma, cada décima; el color, cada medio segundo
CLAVES = DENSO[::5]
ESTADOS = (('uno', estado0), ('dos', estado1), ('tres', estado2))


def figura(k):
    q, e = ESTADOS[k]
    return Figura(q, e)


def viste(k, ruta, i, t, **o):
    """una de las tres personas, con su luz puesta"""
    f = figura(k)
    antes = {x.name for x in bpy.context.scene.objects}
    f.pose(t)
    luz, cin, B = VE.altura(f, ruta, i, mirada=f.estado(t)['mira'], **o)
    VE.etiqueta(antes, k)
    return f, luz, cin, B


def foco(sitio, hacia, fuerza, col=(1.0, .82, .56), abre=66, blando=.55, r=.012):
    l = bpy.data.lights.new('frontal', 'SPOT')
    l.energy, l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = fuerza, col, np.radians(abre), blando, r
    o = bpy.data.objects.new('frontal', l)
    import mathutils
    o.location = bl(sitio)
    o.rotation_euler = mathutils.Vector(bl(hacia)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def rebote(sitio, mira, fuerza, col=(1.0, .70, .38), lado=.34):
    import mathutils
    l = bpy.data.lights.new('rebote', 'AREA')
    l.energy, l.color, l.size = fuerza, col, lado
    o = bpy.data.objects.new('rebote', l)
    o.location = bl(sitio)
    o.rotation_euler = mathutils.Vector(bl(np.asarray(mira, float) - sitio)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False
    bpy.context.scene.collection.objects.link(o)


def pared():
    V, F, C = losa().malla(1)
    me = bpy.data.meshes.new('roca')
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', bl(V).astype(np.float32).ravel())
    me.loops.add(F.size)
    me.loops.foreach_set('vertex_index', F[:, ::-1].ravel().astype(np.int32))
    me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * 4)
    me.polygons.foreach_set('loop_total', np.full(len(F), 4, np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    me.update()
    me.validate()
    o = bpy.data.objects.new('roca', me)
    bpy.context.scene.collection.objects.link(o)
    K.colorea(o, C)
    return K.pon(o, K.material('marmol', rug=.62, atributo='tono', brillo=.35, relieve=((95, .0022), (420, .0007)), tinte=.12), 20)


def cuerdas(fs, t):
    """la cuerda fija sube desde abajo hasta el anclaje; ahí se divide: una sigue recta, la otra se va a la izquierda"""
    L = losa()
    en = lambda x, y, m=.03: L.apoyo(x, y, m)
    col, col2 = (.60, .17, .04), (.10, .30, .42)
    j1, j2 = fs[0].c.punto('wrist.R'), fs[1].c.punto('wrist.R') if len(fs) > 1 else en(.95, -.25, .15)
    d1 = va(ANCLA - j1)
    p1 = fs[0].c.Rg['wrist.R'] @ va(fs[0].c.cab['finger3-1.R'] - fs[0].c.cab['wrist.R'])
    m1 = j1 + p1 * .085
    p2 = fs[1].c.Rg['wrist.R'] @ va(fs[1].c.cab['finger3-1.R'] - fs[1].c.cab['wrist.R']) if len(fs) > 1 else np.zeros(3)
    m2 = j2 + p2 * .085
    EQ.soga([ANCLA + (0, -.03, .01), ANCLA * .45 + m1 * .55 + (0, -.05, .02), m1, (m1 + m2) / 2 + (0, -.05, .03), m2, en(1.75, -1.35, .12), en(2.3, -2.0, .2)], .0056, col)
    EQ.soga([ANCLA + (-.02, 0, .01), en(-1.1, .36, .05), en(-1.9, .36, .04), en(-3.0, .52, .05)], .0056, col)
    EQ.soga([ANCLA + (0, .02, .01), en(-.36, .95, .03), en(-.20, 1.7, .03), en(-.05, 2.6, .03)], .0056, col2)
    EQ.lazo(np.array([ANCLA + (0, .10, -.02), ANCLA + (0, .03, .012), ANCLA + (0, -.02, .014)]), .0045, K.material('clavo', (.42, .42, .45), .35, metal=.9), 5, 'clavo', 8)
    EQ.mosqueton(ANCLA + (0, -.018, .024), (0, -1, .1), (1, 0, .2), .040)
    EQ.soga(np.array([ANCLA + (.0, -.05, .025), ANCLA + (.028, -.02, .032), ANCLA + (0, .015, .03), ANCLA + (-.028, -.02, .032), ANCLA + (0, -.052, .03)]), .0056, col)
    for f, m, d in ((fs[0], m1, d1),) + (((fs[1], m2, va(m1 - m2)),) if len(fs) > 1 else ()):
        EQ.puno_jumar(m, d, f.c.Rg['wrist.R'] @ np.array((0, 0, 1.0)) * 0 + va(np.array(CAM['ojo']) - m) * .4 + np.array((.5, -.3, .3)))


MUESTRAS = 16
REVELA = dict(expo=1.75, hondo=(20, 2, .75), sat=1.06, cara=1.0)                                  # de noche hay que abrir la penumbra: ahí está el color de la ropa


def monta(t):
    """la escena entera en el instante t"""
    vacia()
    fs, ls = [], []
    for k in range(3):
        f, l, cin, B = viste(k, CA + f'fila_{k}.npz', DENSO.index(round(t, 2)), t)
        fs.append(f)
        ls.append(l)
    cuerdas(fs, t)
    pared()
    luces(ls)
    camara(CAM['ojo'], CAM['mira'], CAM['lente'], W, H)
    return fs, ls


def luces(ls, fuerza=(32, 22, 18)):
    for (s, d), w, cara_ in zip(ls, fuerza, (.10, .24, .14)):
        foco(s, d * 1.0 + np.array((0, -.12, 0)), w * .45, abre=58, blando=.9, r=.02)
        foco(s, d * 1.0 + np.array((0, -.20, 0)), w * .85, abre=128, blando=1.0, r=.02)
        q = losa().apoyo(min(s[0] - .42, 1.7), s[1] - .30, .05)
        rebote(q, s + np.array((0, -.09, 0)), w * cara_)                                         # lo que la piedra devuelve a la cara
    sol(va((-.62, -.50, -.42)), .55, (.46, .62, 1.0), 1.5)                                   # la luna, por detrás del hombro derecho
    w = bpy.context.scene.world.node_tree.nodes['Background']
    w.inputs[0].default_value, w.inputs[1].default_value = (.050, .085, .20, 1), .16


if __name__ == '__main__':
    q = sys.argv[1]
    if q == 'boceto':
        V, F, C = losa().malla(3)
        cam = RA.CamaraB(W // 2, H // 2, CAM['ojo'], CAM['mira'], CAM['lente'])
        if len(sys.argv) > 3 and ',' in sys.argv[3]:
            q_ = [float(x) for x in sys.argv[3].split(',')]
            cam = RA.CamaraB(W // 2, H // 2, q_[:3], q_[3:6], q_[6])
        fs = [figura(k) for k in range(3)]
        tira = []
        for t in [float(x) for x in sys.argv[2].split(',')]:
            Vs, Fs, k = [V], [np.concatenate([F[:, :3], F[:, [0, 2, 3]]])], len(V)
            for f in fs:
                f.pose(t)
                B = f.c.piel(slice(0, 13380))
                Fb = np.array([t_ for g in f.c.G['body'] for t_ in ((g[0], g[1], g[2]), (g[0], g[2], g[-1]))])
                Vs.append(B); Fs.append(Fb + k); k += len(B)
                print(t, f.quien, {l: round(float(e[0]), 3) for l, e in f.estira.items() if e[0] > .03})
            V_, F_ = np.concatenate(Vs).astype(np.float32), np.concatenate(Fs).astype(np.int32)
            Z, T = RA.traza(cam, V_, F_)
            n = RA.normales_t(V_, F_)
            l = va((-.45, .75, .5))
            s = np.clip((n @ l) * np.sign((n * (np.array(CAM['ojo']) - V_[F_[:, 0]])).sum(1)), 0, 1)
            im = np.where(T >= 0, 40 + 200 * s[T], 25)
            im = np.repeat(im[..., None], 3, -1)
            im[T >= 2 * len(F)] *= (.75, .9, 1.0)
            tira.append(cv2.resize(im.astype(np.uint8), None, fx=.62, fy=.62, interpolation=cv2.INTER_AREA))
        n = 3
        tira += [tira[0] * 0] * (-len(tira) % n)
        cv2.imwrite(f'{VER}boceto_{sys.argv[4] if len(sys.argv) > 4 else "t"}.jpg', np.vstack([np.hstack(tira[i:i + n]) for i in range(0, len(tira), n)]))
    elif q == 'cose':
        k = int(sys.argv[2])
        f = figura(k)
        SA.cose(f, CA + f'fila_{k}.npz', VE.corta_mono(f.c), DENSO if len(sys.argv) < 4 else [float(x) for x in sys.argv[3].split(',')], infla=12, crece=.09, dobla=.25, calidad=4, toma=20, reposa=10)
    elif q in ('pinta', 'malla'):                                                         # el color y la forma de cada instante
        import piel
        for t in [float(x) for x in sys.argv[2].split(',') if x] if ',' in sys.argv[2] or '.' in sys.argv[2] else {'pinta': CLAVES, 'malla': DENSO}[q][int(sys.argv[2])::int(sys.argv[3])]:
            ru = CA + f'fila_{t:05.2f}'
            if (q == 'malla' and os.path.exists(ru + '.npz')) or (q == 'pinta' and '.' not in sys.argv[2] and os.path.exists(ru + '_t.npz')):
                continue
            ini = time.time()
            monta(t)
            exporta(ru, CAM)
            if q == 'pinta':
                HZ.pases(ru + '.exr', MUESTRAS)
                for o in bpy.context.scene.objects:                                       # la pared sola: la gente no se ve, pero hace sombra
                    if o.type == 'MESH' and o.name.split('.')[0] != 'roca':
                        o.visible_camera = False
                bpy.context.scene.render.resolution_percentage = 50
                HZ.pases(ru + '_r.exr', MUESTRAS)
                print(t, f'render {time.time() - ini:.0f} s', flush=True)
                piel.clave(ru, seed=int(t * 100), **REVELA)
            print(t, f'{time.time() - ini:.0f} s', flush=True)
    elif q == 'repinta':                                                                  # las pinceladas otra vez, sin volver a calcular la luz
        import piel
        for t in [float(x) for x in sys.argv[2].split(',') if x]:
            piel.clave(CA + f'fila_{t:05.2f}', seed=int(t * 100), **REVELA)
    elif q == 'base':                                                                     # la pared con luz de estudio: de aquí salen sus pinceladas
        vacia()
        pared()
        sol(va((.55, -.62, -.55)), 2.2, (1, .96, .9), 6)
        w = bpy.context.scene.world.node_tree.nodes['Background']
        w.inputs[0].default_value, w.inputs[1].default_value = (.8, .85, 1, 1), .55
        camara(CAM['ojo'], CAM['mira'], CAM['lente'] / 1.12, W, H)
        HZ.pases(CA + 'fila_roca.exr', 24)
