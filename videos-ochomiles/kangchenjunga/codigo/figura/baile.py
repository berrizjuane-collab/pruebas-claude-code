"""baile.py — cuerpos que se mueven y telas que los siguen: la danza de Pang Lhabsol, y la costura animada que usan también los que suben.

    python3 baile.py cose corro|rojo falda|tunica      simula y guarda en cache/figura
    python3 baile.py mira corro SALIDA.png 0 10 20     unos momentos, en barro

Las máscaras son genéricas de las danzas cham (cráneos en la corona, brocado, mangas de campana); ninguna representa a la deidad.
"""
import copy
import os
import sys

from equipo import *
from equipo import _bola, _cadera, _mat, _pie, _tronco
from scipy.interpolate import CubicSpline

FPS_POSE, SUB = 10, 3                                     # diez posturas por segundo; tres pasos de tela entre postura y postura (30 por segundo: tiempo real)
PRE = 46                                                  # lo que tarda la tela en caer antes de empezar a contar


def clon(c0):
    """el mismo cuerpo, en reposo: para volver a posarlo sin volver a esculpirlo"""
    c = copy.copy(c0)
    c.R = {b: np.eye(3) for b in c0.huesos}
    c.t = {b: np.zeros(3) for b in c0.huesos}
    c.V = c0.V0.copy()
    return c


class SastreVivo(Sastre):
    """corta igual que Sastre, pero el cuerpo no se queda en una postura: recorre una lista de ellas"""

    def __init__(self, cs, nombre):
        super().__init__(cs[0], nombre)
        self.cs = cs

    def tramos(self):
        if self._P is None:
            self._P = {f: self.c.tramo(t) for f, t in ((1, 0.0), (8, .2), (15, .4), (22, .6), (29, .8), (36, 1.0))}
            for k, c in enumerate(self.cs):
                self._P[PRE + SUB * k] = c.V
        return self._P


def cose_viva(s, nombre, prenda, peso, sobre=(), **k):
    """simula una prenda a lo largo de todas las posturas → (posturas, vértices, 3) en metros. prenda: (r, {fotograma: V}, caras). sobre: [(V por postura, caras)]"""
    r, P, G = prenda
    ruta = os.path.join(FI.CACHE, f'{s.nombre}_{nombre}_viva.npy')
    w = np.clip(peso(r) if callable(peso) else peso, 0, 1)
    N = len(s.cs)
    n = PRE + SUB * (N - 1)
    sc = E.nuevo(n)
    sc.render.fps = 30
    PT = s.tramos()
    idb, Fb = E.recorta(s.r0, s.body)
    cu = E.malla('cuerpo', M(PT[1][idb]), Fb)
    E.anima(cu, [(f, M(V[idb])) for f, V in PT.items()])
    E.choca(cu, .006)
    for v, f in sobre:
        o = E.malla('otra', v[0], f)
        E.anima(o, [(1, v[0])] + [(PRE + SUB * i, q) for i, q in enumerate(v)])
        E.choca(o, .004)
    o = E.malla(nombre, M(P[1]), G)
    E.anima(o, [(f, M(v)) for f, v in P.items()])
    E.tela(o, {i: x for i, x in enumerate(w) if x > 0}, **k)
    m = o.modifiers['tela']
    m.point_cache.frame_start, m.point_cache.frame_end = 1, n
    print(f' {s.nombre}: {nombre}, {len(r)} vértices, {n} pasos', flush=True)
    import time
    t, out = time.time(), []
    for f in range(1, n + 1):
        sc.frame_set(f)
        if f >= PRE and (f - PRE) % SUB == 0:
            out.append(E.vertices(o).astype('f4'))
        if f % 20 == 0:
            print(f'  {f}/{n} [{time.time() - t:.0f} s]', flush=True)
    np.save(ruta, np.array(out))
    return np.array(out)


def viva(s, nombre):
    return np.load(os.path.join(FI.CACHE, f'{s.nombre}_{nombre}_viva.npy'))


# ------------------------------------------------------------------ la coreografía
def ciclo(v, dura=5):
    """una curva periódica que pasa por los valores dados en cada pulso"""
    v = np.array([*v, v[0]], float)
    return CubicSpline(np.linspace(0, dura, len(v)), v, bc_type='periodic')


# por pulsos (0 a 4): rodilla arriba, cae, la otra rodilla, cae, y una vuelta entera
PASO = dict(
    baja=[-.05, -1.05, -.05, -1.15, -.30], lado=[.75, 0, -.75, 0, 0], ladea=[8, 0, -8, 0, 0], incl=[3, 13, 3, 11, 0], cab=[-4, 8, -4, 6, -3],
    rx=[-1.35, -1.75, -1.15, -1.45, -1.05], ry=[4.1, 0, 0, 0, 1.0], rz=[2.5, 1.1, -.3, -.6, -1.5],
    lx=[1.15, 1.45, 1.35, 1.75, .85], ly=[0, 0, 4.1, 0, 0], lz=[-.3, -.6, 2.5, 1.1, .1],
    rel=[132, 58, 60, 84, 98], raz=[12, 62, 34, 6, -6], lel=[60, 58, 132, 84, 98], laz=[34, 62, 12, 6, -6], cod=[34, 46, 34, 22, 14])
PASO = {k: ciclo(v) for k, v in PASO.items()}


def danzante():
    o = edad(33, 'asian', 'male', .60, .55, .5)
    return Cuerpo(o)


def postura(c0, p, yaw, abre=0.0, calma=0.0):
    """p: pulso; yaw: cuánto ha girado (grados). calma 0..1: se va quedando quieto, de pie, con los brazos bajando"""
    q = {k: float(f(p % 5)) for k, f in PASO.items()}
    quieto = dict(baja=-.10, lado=0, ladea=0, incl=2, cab=2, rx=-1.0, ry=0, rz=0, lx=1.0, ly=0, lz=0, rel=62 + abre, raz=14, lel=62 + abre, laz=14, cod=20)
    q = {k: v * (1 - calma) + quieto[k] * calma for k, v in q.items()}
    q['ry'], q['ly'] = max(q['ry'], 0), max(q['ly'], 0)
    c = clon(c0)
    suelo = min(c.V0[[i for k in c.caras('body') for i in c.F[k]], 1]) if not hasattr(c0, 'suelo') else c0.suelo
    c0.suelo = suelo
    tob = c.cabeza['foot.L'][1] - suelo
    # la cadera baja y se carga sobre la pierna de apoyo
    for b in c.huesos:
        c.t[b] = c.t[b] + np.array((q['lado'], q['baja'], 0))
    _cadera(c, q['incl'] * .4, 0, q['ladea'] * .4)
    _tronco(c, (q['incl'] * .3, q['incl'] * .3, q['incl'] * .3), giro_=(q['raz'] - q['laz']) * .25, lado=q['ladea'], cuello=(q['cab'] * .3, 0), cabeza=(q['cab'], 0, -q['ladea'] * .6))
    for l, x, y, z in (('R', q['rx'], q['ry'], q['rz']), ('L', q['lx'], q['ly'], q['lz'])):
        s = 1 if l == 'L' else -1
        alza = min(y / 3, 1)
        pisa(c, l, np.array((x, suelo + tob + y, z)), (s * (.55 - .15 * alza), .10, 1), (s * .30, -.10 - .75 * alza * (z > 0) + (-1.2 * min(y, 1) if z < -.8 else 0), 1))
    for l, el, az in (('R', q['rel'], q['raz']), ('L', q['lel'], q['laz'])):
        s = 1 if l == 'L' else -1
        a, b = np.radians(el), np.radians(az)
        d = np.array((s * np.sin(a) * np.cos(b), -np.cos(a), np.sin(a) * np.sin(b)))
        c.apunta(f'clavicle.{l}', c.dir(f'clavicle.{l}') + np.array((0, .28 * max(0, el - 70) / 60, 0)))
        c.apunta(f'upperarm01.{l}', d, f'lowerarm01.{l}')
        up = np.array((0, 1, 0)) * np.sin(np.radians(q['cod'])) * (1 if el > 80 else .3) + np.array((-s * .35, 0, .75)) * np.sin(np.radians(q['cod']))
        c.apunta(f'lowerarm01.{l}', d * np.cos(np.radians(q['cod'])) + up, f'wrist.{l}')
        curva_dedos(c, l, FLOJA)
    c.gira('root', giro(Y, yaw)) if False else None
    G_ = giro(Y, yaw)                                                                                            # la vuelta es alrededor del eje del suelo
    for b in c.huesos:
        c.R[b], c.t[b] = G_ @ c.R[b], G_ @ c.t[b]
    c.yaw = yaw
    return c.posa()


def yaw_corro(p):
    """la vuelta entera, entre el pulso 2,5 y el 5"""
    n, q = divmod(p, 5)
    x = np.clip((q - 2.45) / 2.5, 0, 1)
    return 360 * (n + x * x * (3 - 2 * x))


def corro():
    """dos compases (el primero, para que la tela entre en calor)"""
    c0 = danzante()
    return [postura(c0, k / FPS_POSE / .8, yaw_corro(k / FPS_POSE / .8)) for k in range(81)]


ROJO = 5.0                                                # segundos que gira el de rojo; se para al final


def yaw_rojo(t):
    """gira de prisa y va frenando: velocidad de 330 grados por segundo a cero. Acaba de frente"""
    v = np.array([330 * (1 - np.clip((x - 1.2) / (ROJO - 1.6), 0, 1) ** 1.15) for x in np.arange(0, ROJO + .5, .01)])
    y = np.r_[0, np.cumsum(v) * .01]
    return float(np.interp(t, np.arange(len(y)) * .01, y - y[-1]))


def rojo():
    c0 = danzante()
    out = []
    for k in range(int(ROJO * FPS_POSE) + 1):
        t = k / FPS_POSE
        out.append(postura(c0, 4.0 + .28 * np.sin(t * 5), yaw_rojo(t), calma=float(np.clip((t - 1.6) / 2.6, 0, 1))))
    return out


# ------------------------------------------------------------------ el traje
def falda(cs, largo=7.3, vuelo=6.4, n=(144, 40), cintura=.95):
    """una falda de mucho vuelo, prendida a la cintura. → prenda como las de Sastre.corte"""
    th = np.linspace(0, 2 * np.pi, n[0], endpoint=False)
    s = np.linspace(0, 1, n[1])
    TH, S = np.meshgrid(th, s)
    g = np.random.default_rng(4)
    rad = 1.62 + (vuelo - 1.62) * S
    hondo = np.sqrt(np.maximum((largo * S) ** 2 - ((vuelo - 1.62) * S) ** 2, 0))
    ond = .10 * S * (np.sin(18 * TH + 1) + .6 * np.sin(31 * TH + 2) + g.normal(0, .15, TH.shape))
    V0 = np.stack([(rad + ond) * np.sin(TH) * 1.02, cintura - hondo, (rad + ond) * np.cos(TH) * .86 + .15], -1).reshape(-1, 3)
    k = (np.arange(n[1] - 1)[:, None] * n[0] + np.arange(n[0])[None]).ravel()
    j = (np.arange(n[1] - 1)[:, None] * n[0] + (np.arange(n[0])[None] + 1) % n[0]).ravel()
    F = np.stack([k, j, j + n[0], k + n[0]], 1).tolist()
    P = {}
    c = cs[0]
    base = V0
    lleva_ = lambda q, c_: q @ c_.R['spine05'].T + c_.t['spine05']
    for f in (1, 36):
        P[f] = base if f == 1 else lleva_(base, c)
    for i, c_ in enumerate(cs):
        P[PRE + SUB * i] = lleva_(base, c_)
    return np.stack([TH, S, 0 * S], -1).reshape(-1, 3), P, F


def tunica(s):
    """el cuerpo de la túnica con sus mangas de campana"""
    def sobra(r):
        t, _ = brazo(r)
        b = es_brazo(r)
        return np.where(b, .36 + 1.9 * np.clip(t - .75, 0, 1.3) ** 1.25, .42)
    return s.corte(VE.torso_y_brazos(-.35, 4.45, -.02), sobra, 1, 3)


def mezcla(c0, A, B, f):
    """una postura a una fracción f del camino entre dos: cada articulación gira lo suyo, y la cadera se desplaza"""
    from scipy.spatial.transform import Rotation as Ro
    c = clon(c0)
    f = float(f)
    for b in c.orden:
        p = c.huesos[b]['parent']
        La, Lb = (A.R[b], B.R[b]) if not p else (A.R[p].T @ A.R[b], B.R[p].T @ B.R[b])
        L = La @ Ro.from_rotvec(Ro.from_matrix(La.T @ Lb).as_rotvec() * f).as_matrix()
        if p:
            c.R[b] = c.R[p] @ L
            c.t[b] = c.R[p] @ c.cabeza[b] + c.t[p] - c.R[b] @ c.cabeza[b]
        else:
            c.R[b] = L
            c.t[b] = (A.pos(b) * (1 - f) + B.pos(b) * f) - L @ c.cabeza[b]
    c.yaw = getattr(A, 'yaw', 0) * (1 - f) + getattr(B, 'yaw', 0) * f
    return c.posa()


def suelo_de(c0):
    if not hasattr(c0, 'suelo'):
        c0.suelo = min(c0.V0[[i for k in c0.caras('body') for i in c0.F[k]], 1])
    return c0.suelo


def plantado(c0, baja=0.0, adelante=0.0, lado=0.0, cadera=(0, 0, 0), tronco=(0, 0, 0), gira=0, ladea=0, cuello=(0, 0), cabeza=(0, 0, 0), pies=((-1.0, 0, 0), (1.0, 0, 0)), rod=(.35, .35), punta=(.3, .3)):
    """de pie sobre el suelo (en dm): pies = (derecho, izquierdo) en (x, alto, z); los brazos se ponen después"""
    c, su = clon(c0), suelo_de(c0)
    tob = c.cabeza['foot.L'][1] - su
    for b in c.huesos:
        c.t[b] = c.t[b] + np.array((lado, baja, adelante))
    _cadera(c, *cadera)
    _tronco(c, tronco, gira, ladea, cuello, cabeza)
    for l, s, p, r, q in zip('RL', (-1, 1), pies, rod, punta):
        pisa(c, l, np.array((p[0], su + tob + p[1], p[2])), (s * r, .1, 1), (s * q, -.10 - .5 * min(p[1], 1), 1))
    return c


def pareja():
    """de encogidos en la nieve a dar el primer paso de la danza: segundos 14 a 20 de la pieza"""
    c0 = danzante()
    # encogido, como lo que todavía no ha nacido
    A = plantado(c0, -5.2, -1.3, 0, (34, 0, 0), (24, 22, 20), 0, 0, (14, 12), (26, 0, 0), ((-1.1, 0, .2), (1.1, 0, .2)), (.4, .4))
    for l, s in (('R', -1), ('L', 1)):
        alcanza(A, l, np.array((-s * .55, suelo_de(c0) + 2.4, 3.4)), (s, -.2, -.3), (-s * .9, -.2, .3), (0, -.2, -1))
        curva_dedos(A, l, FLOJA)
    # de pie, con la cabeza todavía baja, mirándose las manos
    B = plantado(c0, -.35, 0, 0, (2, 0, 0), (4, 6, 7), 0, 0, (8, 8), (18, 0, 0), ((-.95, 0, .1), (.95, 0, -.1)))
    for l, s in (('R', -1), ('L', 1)):
        alcanza(B, l, B.pos(f'upperarm01.{l}') + np.array((-s * .35, -2.6, 3.0)), (s, -.8, -.4), (-s * .35, .35, .9), (0, .9, -.35))
        curva_dedos(B, l, FLOJA)
    # se vuelve hacia quien tiene al lado y le da la mano (el otro es su espejo)
    C = plantado(c0, -.25, 0, .15, (0, 16, 0), (1, 1, 1), 22, 2, (2, 0), (2, 26, 4), ((-1.0, 0, -.2), (1.0, 0, .3)), (.2, .5), (.0, .6))
    alcanza(C, 'L', np.array((4.0, C.pos('upperarm01.L')[1] - 3.4, 1.4)), (.3, -1, -.5), (1, -.05, .1), (0, -1, .1))
    curva_dedos(C, 'L', {2: (20, 26, 14, 2), 3: (24, 30, 16, 0), 4: (28, 33, 18, -2), 5: (32, 36, 20, -4)})
    alcanza(C, 'R', C.pos('upperarm01.R') + np.array((-.75, -4.7, .9)), (-1, -.4, -.8), (-.1, -1, .15), (1, 0, .1))
    curva_dedos(C, 'R', FLOJA)
    for q in (A, B, C):
        q.yaw = 0
        q.posa()
    sm = lambda a, b, x: float(np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1)))
    out = []
    for k in range(61):
        t = 14 + k / 10
        c = mezcla(c0, A, B, sm(14.7, 16.4, t))
        if t > 16.3:
            c = mezcla(c0, c, C, sm(16.3, 17.9, t))
        if t > 18.9:                                                               # y de la mano, el primer paso: la rodilla sube con el compás
            D = postura(c0, ((t - 20) / .8) % 5, 0)
            c = mezcla(c0, c, D, sm(18.9, 19.9, t))
        c.yaw = 0
        out.append(c)
    return out


BAILES = dict(corro=corro, rojo=rojo, pareja=pareja, enpie=lambda: pareja()[22:])
_c = {}


def baile(nombre):
    """las posturas, con memoria"""
    if nombre not in _c:
        import pickle
        import hashlib
        import inspect
        h = hashlib.md5(''.join(inspect.getsource(f) for f in (BAILES[nombre], postura, danzante, yaw_corro, yaw_rojo) + ((mezcla, plantado, pareja) if nombre not in ('corro', 'rojo') else ())).encode() + repr([f.c.sum() for f in PASO.values()]).encode()).hexdigest()[:8]
        r = os.path.join(FI.CACHE, f'baile_{nombre}_{h}.pkl')
        if not os.path.exists(r):
            cs = BAILES[nombre]()
            with open(r, 'wb') as f:
                pickle.dump((cs[0], [(c.R, c.t, c.V.astype('f4'), c.yaw) for c in cs]), f, 4)
        with open(r, 'rb') as f:
            c0, l = pickle.load(f)
        out = []
        for R_, t, V, y in l:
            c = copy.copy(c0)
            c.R, c.t, c.V, c.yaw = R_, t, V.astype(float), y
            out.append(c)
        _c[nombre] = out
    return _c[nombre]


def cose(nombre, que):
    cs = baile(nombre)
    s = SastreVivo(cs, nombre)
    if que == 'falda':
        p = falda(cs)
        cose_viva(s, 'falda', p, np.where(p[0][:, 1] < .03, 1, np.where(p[0][:, 1] < .06, .3, 0)), masa=.42, tension=16, flexion=.9, holgura=0, dist=.006, calidad=6, aire=1.0, propia=False)
    else:
        p = tunica(s)
        def peso(r):
            t, _ = brazo(r)
            b = es_brazo(r)
            return np.where(b, np.clip((.55 - t) / .3, 0, 1) * .8, np.maximum(np.clip((r[:, 1] - 3.2) / .6, 0, 1), np.clip((1.3 - r[:, 1]) / .3, 0, 1)))
        cose_viva(s, 'tunica', p, peso, masa=.34, tension=13, flexion=.45, holgura=.03, dist=.005, calidad=5, aire=1.0, propia=False)


def camara(ojo, a, lente):
    k = bpy.data.cameras.new('cam')
    k.lens = lente
    o = bpy.data.objects.new('cam', k)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    E.mira(o, ojo, a)
    return o


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        cose(sys.argv[2], sys.argv[3])
    else:
        import cv2
        nom, sal, ks = sys.argv[2], sys.argv[3], [int(x) for x in sys.argv[4:]]
        cs = baile(nom)
        s = SastreVivo(cs, nom)
        F = [cs[0].F[q] for q in cs[0].caras('body')]
        fa = falda(cs)[2]
        tu = tunica(s)[2] if os.path.exists(os.path.join(FI.CACHE, f'{nom}_tunica_viva.npy')) else None
        im = []
        for k in ks:
            E.nuevo(1)
            c = cs[k]
            ids, G = E.recorta(c.V, F)
            E.malla('b', M(c.V[ids]), G, _mat('barro', (.55, .42, .36), .8), sub=0)
            for n, f, col in (('falda', fa, (.4, .05, .04)), ('tunica', tu, (.05, .16, .2))):
                if f is not None and os.path.exists(os.path.join(FI.CACHE, f'{nom}_{n}_viva.npy')):
                    E.malla(n, viva(s, n)[k], f, _mat(n, col, .8), sub=1)
            z = c.suelo * .1 if hasattr(c, 'suelo') else -.845
            E.malla('suelo', [(-4, -4, z), (4, -4, z), (4, 4, z), (-4, 4, z)], [[0, 1, 2, 3]], _mat('s', (.5, .5, .5), .9))
            E.luz((-2.5, -3, 3), (0, 0, 0), 260, 1.5)
            E.ambiente((.5, .6, .8), .6)
            camara((0, -5.2, .5), (0, 0, .02), 50)
            E.render(os.path.join(FI.CACHE, 'postura.png'), 480, 540, 8, transparente=False)
            im.append(cv2.imread(os.path.join(FI.CACHE, 'postura.png')))
        cv2.imwrite(sal, np.hstack(im))
