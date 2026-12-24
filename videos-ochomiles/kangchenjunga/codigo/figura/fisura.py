"""fisura.py — la fisura de seis metros, cerca de la cima. Joe Brown sube por el rincón de dos muros, con el oxígeno a la espalda. Se le ve desde abajo, desde donde lo miraría su compañero de cuerda.

    python3 fisura.py cose pantalon|anorak
    python3 fisura.py cuadro 63.2 960 SALIDA.exr [muestras]
    python3 fisura.py todo 1440 CARPETA i n
"""
import sys

import baile as BA
import parada as PA
from baile import *
from danza import _s
from ellas import a_plato, al_local
from equipo import _cadera, _mat, _tronco, nevada
from nieve import ruido3
from piezas import corre, cuerda, goma, pases

OJO, MIRA, LENTE = np.array((-1.05, -3.30, -.92)), np.array((.02, 0, .17)), 29
FONDO, HUECO, ABRE = .32, .070, .98                                                # dónde se juntan los muros, lo que queda abierto entre ellos y cuánto se separan
T0, T1 = 60.0, 66.4


def _facetas(p, celda, salto, inclina, sem):
    """cada celda del muro es la cara plana de un bloque: su altura y su inclinación; entre una y otra, una arista"""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(sem)
    n = int(6.5 * 7.5 / (celda[0] * celda[1]))
    c = np.c_[r.uniform(-4.5, 2, n), r.uniform(-4.2, 3.3, n)]
    e = np.array(celda)
    d, i = cKDTree(c / e).query(p / e, k=2)
    q = p - c[i[:, 0]]
    h = r.normal(0, salto, n)[i[:, 0]] + (q * r.normal(0, inclina, (n, 2))[i[:, 0]]).sum(1)
    j = d[:, 1] - d[:, 0]
    return h - .6 * salto * np.exp(-(j / .045) ** 2)


def bloque(y, z, k):
    """la piel del muro: bloques de gneis partidos por su foliación, y su grano"""
    q = np.stack([y, z], -1).reshape(-1, 2).astype(float)
    p = np.c_[np.full(len(q), k * 7.3), q]
    w = .10 * np.stack([ruido3(p + 11, 2.0), ruido3(p + 23, 2.0)], -1)                # los bordes no son rectas
    a = np.radians(24 if k else -19)                                                # la foliación cae hacia dentro
    g = (q + w) @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    h = _facetas(g, (.85, .42), .070, .16, 3 + k) + _facetas(g, (.34, .13), .024, .16, 7 + k) + _facetas(g + w * .5, (.12, .045), .008, .14, 9 + k)
    h += .05 * ruido3(p, .9) + .012 * np.abs(ruido3(p * (1, .5, 2.2) + 5, 9)) + .005 * ruido3(p + 4, 30)
    return h.reshape(y.shape) - .02


def smooth_(a, b, x):
    q = np.clip((x - a) / (b - a), 0, 1)
    return q * q * (3 - 2 * q)


def muro(lado, y, z):
    """la x del muro. lado: −1 el de la izquierda, 1 el de la derecha"""
    y, z = np.asarray(y, float), np.asarray(z, float)
    f = np.maximum(FONDO - y, 0)
    d = bloque(y, z, int(lado > 0)) * smooth_(0, .5, f)
    return lado * (HUECO + ABRE * f + d + .012 * np.sin(5 * z + lado))


def cumbre(y, lado):
    return 1.62 + .10 * np.sin(2.3 * y + lado) + .07 * np.sin(6.1 * y + 2 * lado) + .16 * np.clip(-y, 0, 3) * (.6 if lado > 0 else 1.0)


def tramo_(t, *q):
    T, V = zip(*q)
    i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2))
    return V[i] + (V[i + 1] - V[i]) * _s(T[i], T[i + 1], t)


# el compás de la subida: una mano, un pie, el cuerpo; la otra mano, el otro pie, el cuerpo. Cada agarre cae en su golpe de arco
MANO = dict(R=[(60.0, .40), (60.95, .40), (61.6, .70), (65.0, .70), (65.65, 1.26), (67, 1.26)], L=[(60.0, .22), (62.5, .22), (63.2, .84), (67, .84)])
PIE = dict(L=[(60.0, -1.12), (61.7, -1.12), (62.3, -.62), (67, -.62)], R=[(60.0, -.92), (63.4, -.92), (64.1, -.30), (67, -.30)])
CUER = [(60.0, -.30), (60.9, -.28), (61.6, -.25), (62.2, -.24), (62.95, .0), (63.5, .03), (64.1, .05), (64.9, .33), (65.6, .38), (67, .40)]
YA = 180


def brown_():
    return Cuerpo_brown()


def Cuerpo_brown():
    b = FI.con_memoria(PA.brown)
    return clon(b)


def postura7(c0, t):
    c = clon(c0)
    z = tramo_(t, *CUER)
    mr, ml, pr, pl = (tramo_(t, *q) for q in (MANO['R'], MANO['L'], PIE['R'], PIE['L']))
    peso = np.clip((pr - pl) / .5, -1, 1)                                          # el pie más bajo es el que carga
    sitio = np.array((.03 * peso, -.30, z))
    _cadera(c, 6, -5 * peso, 6 * peso)
    _tronco(c, (1, 3, 4), giro_=9 * np.clip((mr - ml) / .4, -1, 1), lado=-5 * peso, cuello=(-6, -4), cabeza=(-20 - 5 * (t > 65.2) * _s(65.2, 65.7, t), 9 * np.clip((ml - mr) / .4, -1, 1) - 16, 6))
    dl = lambda d: al_local(np.asarray(d, float), 0, YA) / 10
    # los pies, contra los muros
    for l, h, q in (('R', pr, PIE['R']), ('L', pl, PIE['L'])):
        s = 1 if l == 'R' else -1
        y = -.06 + .03 * s
        x = float(muro(s, y, h - .05))
        va = [(_a, _b) for (_a, u), (_b, v) in zip(q[:-1], q[1:]) if u != v][0]
        q_ = np.clip((t - va[0]) / (va[1] - va[0]), 0, 1)
        sep = .10 * np.sin(np.pi * q_)                                              # para subir, el pie se despega
        w = np.array((x - s * (.12 + sep), y - .12 - sep * .6, h))
        pisa(c, l, al_local(w, sitio, YA), dl((s * 1.0, .75, .55)), dl((s * .62, .76, .18)))
    # las manos, empotradas en la fisura
    for l, h, q in (('R', mr, MANO['R']), ('L', ml, MANO['L'])):
        s = 1 if l == 'R' else -1
        sep = 0
        for (a, u), (b, v) in zip(q[:-1], q[1:]):
            if u != v and a <= t <= b:
                sep = np.sin(np.pi * (t - a) / (b - a))
        c.apunta(f'clavicle.{l}', c.dir(f'clavicle.{l}') + np.array((0, .30 * np.clip((h - z - .25) / .5, 0, 1), .12)))
        if l == 'L':                                                                 # la izquierda, metida en la fisura hasta la muñeca
            w = np.array((-.035 - .10 * sep, FONDO - .12 - .16 * sep, h))
            alcanza(c, l, al_local(w, sitio, YA), dl((-1.0, -.45, -.55)), dl((.12, .62, .80)), dl((1, .1, -.1)))
        else:                                                                        # la derecha, de canto en canto por el muro
            n = np.array((1, ABRE, 0)) / np.hypot(1, ABRE)
            y = -.02
            w = np.array((float(muro(1, y, h + .08)), y, h)) - n * (.095 + .12 * sep)
            alcanza(c, l, al_local(w, sitio, YA), dl((.75, -.55, -.75)), dl((-.05, .20, 1)), dl(n))
        curva_dedos(c, l, {2: (24, 30, 18, 3), 3: (26, 32, 18, 0), 4: (28, 34, 20, -3), 5: (30, 36, 20, -6)} if l == 'L' else {2: (8, 46, 34, 4), 3: (8, 48, 34, 0), 4: (10, 48, 34, -3), 5: (12, 48, 34, -7)})
    c.sitio = sitio
    return c


N7 = int(round((T1 - T0) * 10)) + 1


def _todas():
    c0 = FI.con_memoria(PA.brown)
    return [postura7(c0, T0 + k / 10).posa() for k in range(N7)]


def cose7(que):
    cs = _todas()
    s = SastreVivo(cs, 'fisura')
    if que == 'pantalon':
        p = s.corte(VE.piernas(.75, -7.3), lambda r: .26 + .13 * np.clip((-r[:, 1] - 2.5) / 2, 0, 1), 1)
        return cose_viva(s, 'pantalon', p, lambda r: np.maximum(np.clip((r[:, 1] - .35) / .3, 0, 1), np.clip((-6.75 - r[:, 1]) / .3, 0, 1)), masa=.34, tension=13, flexion=.32, holgura=.11, dist=.0045, calidad=5)

    def sobra(r):
        t, _ = brazo(r)
        return np.where(es_brazo(r), .34 + .14 * np.clip(t - .3, 0, 1.5), .46 + .16 * np.clip(1.2 - r[:, 1], 0, 2.4))

    def peso(r):
        t, _ = brazo(r)
        b = es_brazo(r)
        cint = .60 * np.exp(-((r[:, 1] - .70) / .15) ** 2)
        return np.maximum.reduce([np.clip((r[:, 1] - 3.95) / .35, 0, 1) * (~b), b * np.clip((t - 1.80) / .10, 0, 1) * .7, cint * (~b)])
    p = s.corte(VE.torso_y_brazos(-2.05, 4.62, .05), sobra, 1)
    return cose_viva(s, 'anorak', p, peso, masa=.22, tension=12, flexion=.11, holgura=.13, dist=.0045, calidad=5)


_PIEL = {}


def muros(mat, neg, nie):
    for lado in (-1, 1):
        y = np.concatenate([np.linspace(-3.9, -1.4, 160), np.linspace(-1.39, FONDO, 330), np.linspace(FONDO + .01, 1.1, 24)])
        v = np.linspace(0, 1, 620)
        Yy, V = np.meshgrid(y, v)
        Zz = -3.6 + (cumbre(Yy, lado) + 3.6) * V
        X_ = _PIEL[lado] = _PIEL[lado] if lado in _PIEL else muro(lado, Yy, Zz)
        X_ = X_ + lado * .30 * smooth_(.975, 1.0, V) ** 2                              # el canto de arriba se redondea hacia atrás
        n, m = X_.shape
        k = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
        F = np.stack([k, k + 1, k + m + 1, k + m], 1)
        if lado > 0:
            F = F[:, ::-1]
        o = E.malla('muro', np.stack([X_, Yy, Zz], -1).reshape(-1, 3), F.tolist(), mat)
        o.pass_index = 6 if lado < 0 else 7
        # la nieve que asoma por el canto
        s = np.linspace(-3.9, FONDO + .1, 240)
        P = np.stack([muro(lado, s, cumbre(s, lado) - .03) + lado * .12, s, cumbre(s, lado) + .045], -1)
        g = np.random.default_rng(5 + lado)
        gr = np.interp(s, np.linspace(-4, 1, 30), g.uniform(.028, .075, 30))
        VV, FF = barrido(P, lambda t: elipse(float(np.interp(t, np.linspace(0, 1, 240), gr)) * 1.9, float(np.interp(t, np.linspace(0, 1, 240), gr)), 14), np.tile((0, 0, 1.), (240, 1)))
        E.malla('cornisa', VV, FF, nie, sub=1).pass_index = 2
    o = E.malla('oscuro', np.array([(-.6, 1.0, -4), (.6, 1.0, -4), (.6, 1.0, 1.50), (-.6, 1.0, 1.50)]), [[0, 1, 2, 3]], neg)
    o.pass_index = 6


def _cuerda(*a):
    antes = set(bpy.data.objects)
    cuerda(*a)
    return list(set(bpy.data.objects) - antes)


def plato(t, W, sal, muestras=16, sola=False):
    """sola: los muros sin nadie"""
    E.nuevo(1)
    rng = np.random.default_rng(1955)
    k = int(round((t - T0) * 10))
    c = postura7(FI.con_memoria(PA.brown), t).posa()
    s = Sastre(c, 'fisura')
    tela = {}
    for q, corte in (('pantalon', lambda: s.corte(VE.piernas(.75, -7.3), .3, 1, quieta=True)), ('anorak', lambda: s.corte(VE.torso_y_brazos(-2.05, 4.62, .05), .4, 1, quieta=True))):
        r, P, G = corte()
        f = os.path.join(FI.CACHE, f'fisura_{q}_viva.npy')
        tela[q] = (np.load(f, mmap_mode='r')[k].astype(float) if os.path.exists(f) else M(P[36]), r, G)
    ob = {}
    _, _, _, pts, gr, ej, A = PA.viste('brown', ob, rng, listo=(c, s, tela), cara=False)
    # la goma del oxígeno, del grifo a la máscara por encima del hombro izquierdo; y la cuerda, del cinturón hacia abajo, hacia quien le asegura
    neg = _mat('goma', (.03, .03, .032), .6)
    ch = lambda b, d: M(c.pos(b) + c.R['spine01'] @ np.array(d, float))
    ob['equipo'].append(goma('goma', corre([gr[1], gr[1] + ej[1] * .045 - ej[2] * .02, ch('upperarm01.L', (-.75, 1.15, -.3)), ch('upperarm01.L', (-.95, .95, .9)), ch('spine01', (.5, .6, 1.9))], 160), neg))
    ci = M(c.pos('spine05')) + ej[1] * .015
    sit = c.sitio
    lo = lambda p: M(al_local(np.array(p, float), sit, YA))
    cab = [ci + ej[2] * .13, ci + ej[2] * .16 - ej[1] * .16] + [lo((-.02 - .16 * q + .03 * np.sin(1.4 * t + 2 * q), -.42 - .55 * q ** 1.4, -.55 - .95 * q)) for q in (.35, .8, 1.3, 1.9)]
    ob['cuerda'] = _cuerda('cuerda', corre(cab, 400), _mat('nylon', (.56, .47, .33), .70, sheen=.3), .005)
    IDX = dict(piel=1, pelo=1, cuerda=3, ropa=3, tocado=4, guantes=4, equipo=5)
    from mathutils import Matrix
    X = Matrix(((-1, 0, 0, sit[0]), (0, -1, 0, sit[1]), (0, 0, 1, sit[2]), (0, 0, 0, 1)))
    bpy.context.view_layer.update()
    for q, l in ob.items():
        for o in l:
            o.pass_index = IDX.get(q, 3)
            o.matrix_world = X @ o.matrix_world
    if sola:
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
    ro = nevada(_mat('gneis', (.150, .128, .112), .82, tejido=22), .34, 7, .55)
    muros(ro, _mat('hondo', (.004, .004, .006), 1.0), _mat('nieve', (.82, .86, .93), .6, sss=.2, tejido=40))
    so = bpy.data.lights.new('sol', 'SUN')                                          # la tarde: entra por arriba, desde la izquierda, y solo alcanza lo alto del muro derecho
    o = bpy.data.objects.new('sol', so)
    bpy.context.scene.collection.objects.link(o)
    so.energy, so.color, so.angle = 8.5, (1.0, .84, .62), .01
    E.mira(o, np.array((-.50, -.20, .62)), np.zeros(3))
    E.ambiente((.30, .42, .80), .62)
    E.luz((.2, -3.4, -3.2), (0, 0, 0), 26, 3.0, (.62, .74, 1.0))                     # la nieve de abajo devuelve algo
    cam = BA.camara(OJO, MIRA, LENTE)
    np.savez(sal.replace('.exr', '.npz'), t=t, **FI.puntos_en_cuadro(bpy.context.scene, cam, {q: a_plato(p, sit, YA) for q, p in pts.items()}))
    pases(sal, W, W * 9 // 16, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        cose7(sys.argv[2])
    elif sys.argv[1] == 'cuadro':
        plato(float(sys.argv[2]), int(sys.argv[3]), os.path.abspath(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 16)
    else:
        W, car, i, n = int(sys.argv[2]), os.path.abspath(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
        os.makedirs(car, exist_ok=True)
        f = os.path.join(car, 'muros.exr')
        if i == 0 and not os.path.exists(f):
            plato(T0, W, f, 24, True)
        for k in range(N7):
            f = os.path.join(car, f'{k:03d}.exr')
            if k % n == i and not os.path.exists(f):
                plato(round(T0 + k / 10, 1), W, f, int(os.environ.get('MUESTRAS', 14)))
                print(k, flush=True)
