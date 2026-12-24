"""ellas.py — dos mujeres en la misma arista. 1992: la noche a 8300 metros; una se pone en pie y sigue. 1998: otra llega.

    python3 ellas.py cuadro 43.6 960 SALIDA.exr [muestras]
    python3 ellas.py todo 1440 CARPETA i n
"""
import sys

import baile as BA
from baile import *
from danza import _s
from equipo import _cadera, _mat, _ojos, _tronco, capucha_piel, escalador, frontal, nevada
from nieve import ruido3
from piezas import pases, roca

OJO, MIRA, LENTE = np.array((.10, -5.0, .46)), np.array((.10, 0, .64)), 38
PEND = .46                                                                        # la arista sube hacia la derecha
TR = [(40.4, 46.2), (48.9, 52.4)]                                                 # los dos tramos con alguien en la arista


def suelo(x, y):
    """la arista en metros del plató: sube a la derecha, cae hacia nosotros y cae al otro lado"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    e = .95 + .10 * np.sin(1.3 * x)                                                # por dónde va el filo
    z = -.42 + PEND * x + .05 * np.sin(1.9 * x + .6)
    d = y - e
    z = z - np.where(d < 0, .30 * np.abs(d) ** 1.35, .95 * np.abs(np.maximum(d - .25, 0)) ** 1.15)
    return z - .20 * np.exp(-(((x + .05) / .62) ** 2 + ((y - .72) / .45) ** 2) ** 2)          # el hueco del vivac


def al_local(p, sitio, yaw):
    """del plató (m) a los ejes del cuerpo (dm). yaw: 0 mira a la cámara; 90, a la derecha del cuadro"""
    a = np.radians(yaw)
    q = np.asarray(p, float) - sitio
    x, y = q[0] * np.cos(a) + q[1] * np.sin(a), -q[0] * np.sin(a) + q[1] * np.cos(a)
    return np.array((x, q[2], -y)) * 10


def a_plato(V, sitio, yaw):
    a = np.radians(yaw)
    return np.asarray(V) @ np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]]) + sitio


def crea(quien):
    o = edad(*dict(wanda=(48, 'caucasian', 'female', .48, .42, .50), ginette=(38, 'caucasian', 'female', .50, .42, .52))[quien])
    return Cuerpo(o)


K_ = lambda t, *q: float(np.interp(t, [a for a, _ in q], [b for _, b in q]))


def suave(t, *q):
    """entre claves, arranca y frena"""
    T, V = zip(*q)
    i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2))
    return float(V[i] + (V[i + 1] - V[i]) * _s(T[i], T[i + 1], t))


SENT = np.array((-.05, .74))                                                      # dónde está sentada
YA = 104                                                                           # hacia dónde sube: a la derecha y un poco hacia el fondo


def camino(s):
    """el punto de la arista a s metros del vivac"""
    x = -.05 + s
    return np.array((x, .92 + .10 * np.sin(1.3 * x) - .06))


def pasos(t, claves):
    """claves: [(empieza, acaba, pie, s0, s1)] → dónde está cada pie (s, alto) y cuánto avanza el cuerpo"""
    p = dict(claves['ini'])
    for a, b, l, s1 in claves['pasos']:
        s0, _ = p[l]
        q = np.clip((t - a) / (b - a), 0, 1)
        e = q * q * (3 - 2 * q)
        p[l] = (s0 + (s1 - s0) * e, .20 * np.sin(np.pi * e) ** 1.2 * (0 < q < 1))
    return p


def piolet_en(t, claves):
    """→ punta y cruz, en el plató"""
    a = np.radians(YA)
    f, r = np.array((np.sin(a), -np.cos(a))), np.array((np.cos(a), np.sin(a)))
    cl = claves['piolet']
    i = max(k for k in range(len(cl)) if cl[k][0] <= t)
    s0, hh = cl[i][1], 0
    if i + 1 < len(cl) and t > cl[i + 1][0] - .45:
        q = (t - cl[i + 1][0] + .45) / .45
        q = q * q * (3 - 2 * q)
        s0, hh = s0 + (cl[i + 1][1] - s0) * q, .16 * np.sin(np.pi * q)
    q = camino(s0) - r * .36 * (-1 if r[1] < 0 else 1) * 1.0
    pun = np.array((q[0], q[1], float(suelo(*q)) - .12 + hh))
    return pun, pun + np.array((-.06 * f[0], 0, .80))


def sube(c0, t, claves, incl=17):
    """una postura de la subida, con el peso donde toca"""
    p = pasos(t, claves)
    sg = {'R': -1, 'L': 1}
    # el cuerpo va detrás de los pies: carga sobre el que está quieto
    cen = (p['R'][0] + p['L'][0]) / 2
    ds = abs(p['R'][0] - p['L'][0])
    ap = {l: 1.0 if p[l][1] < .02 else 0. for l in 'RL'}
    peso = (ap['L'] - ap['R'])
    ce = suave(t, *claves['cuerpo'])
    xy = camino(ce)
    c = clon(c0)
    zl = float(suelo(*camino(cen)))
    tob = c.cabeza['foot.L'][1] - suelo_de(c0)
    alto = suave(t, *claves['alto'])
    sitio = np.array((xy[0], xy[1], zl + alto))                                      # el origen del cuerpo
    base = -suelo_de(c0) / 10
    sitio[2] += base
    _cadera(c, incl * .55, 0, -3 * peso)
    _tronco(c, (incl * .5, incl * .4, incl * .35), giro_=6 * peso, lado=4 * peso, cuello=(2, 0), cabeza=(-incl * .8, 0, 0))
    a = np.radians(YA)
    f, r = np.array((np.sin(a), -np.cos(a))), np.array((np.cos(a), np.sin(a)))          # hacia delante y hacia su izquierda, en planta
    for l in 'RL':
        s, h = p[l]
        q = camino(s) + r * sg[l] * .10
        w = np.array((q[0], q[1], float(suelo(*q)) + tob / 10 + h + .01))
        e = al_local(w, sitio, YA)
        lev = min(h / .2, 1)
        pisa(c, l, e, (sg[l] * .20, .25, 1), (sg[l] * .18, .30 - .75 * lev, 1))
    # el piolet, en la mano de este lado; se clava, espera y se vuelve a clavar
    pun, cru = piolet_en(t, claves)
    k = al_local(cru, sitio, YA)
    alcanza(c, 'R', k + np.array((-.1, .62, -.98)), (-1, -.3, -.8), (.05, -.35, 1), (.10, -1, -.2))
    curva_dedos(c, 'R', {2: (34, 52, 30, 4), 3: (38, 56, 32, 0), 4: (42, 56, 32, -3), 5: (44, 54, 32, -7)})
    # la otra se apoya en la rodilla adelantada
    m = c.pos('lowerleg01.L') * .75 + c.pos('upperleg01.L') * .25 + np.array((.30, 1.35, .35))
    suelta = suave(t, *claves.get('suelta', ((0, 0), (999, 0))))
    lib = c.pos('upperarm01.L') + np.array((1.0, -4.3, 1.6))
    alcanza(c, 'L', m * (1 - suelta) + lib * suelta, (1, -.2, -.6), (-.15, -.45, 1), (-.1, -1, -.3))
    curva_dedos(c, 'L', FLOJA)
    return c, sitio, YA, (pun, cru)


def sentada(c0):
    """en el hueco del vivac, las rodillas recogidas, los brazos cruzados sobre ellas y la cara vuelta hacia arriba de la arista"""
    c = clon(c0)
    su = suelo_de(c0)
    d = su + 1.45 - c.pos('spine05')[1]
    for b in c.huesos:
        c.t[b] = c.t[b] + np.array((0, d, 0))
    _cadera(c, -10, 0, 0)
    _tronco(c, (8, 10, 8), 8, 0, (4, 2), (-6, 26, 0))
    pisa(c, 'R', np.array((-.95, su + .7, 4.1)), (-.15, 1, .35), (-.15, -.05, 1))
    pisa(c, 'L', np.array((.95, su + .7, 4.4)), (.2, 1, .3), (.2, -.05, 1))
    for l, s, z in (('R', -1, 0), ('L', 1, .5)):
        alcanza(c, l, np.array((-s * .75, su + 5.15 + z * .3, 3.9 + z)), (s * 1, -.6, -.2), (-s * 1, -.10, .10), (0, -1, -.1))
        curva_dedos(c, l, FLOJA)
    x, y = SENT
    return c, np.array((x, y, float(suelo(x, y)) - su / 10 - .02)), 38


WANDA = dict(ini=dict(R=(.10, 0), L=(-.12, 0)), pasos=[(42.95, 43.55, 'L', .42), (43.85, 44.45, 'R', .88), (44.75, 45.35, 'L', 1.32), (45.6, 46.2, 'R', 1.75)],
             cuerpo=[(42.0, -.04), (42.9, .02), (43.6, .22), (43.9, .28), (44.5, .62), (44.8, .68), (45.4, 1.06), (45.7, 1.12), (46.3, 1.5)],
             alto=[(42.0, -.17), (42.9, -.05), (43.3, -.10), (43.8, -.07), (44.2, -.15), (44.7, -.09), (45.1, -.15), (45.6, -.09), (46.3, -.15)], piolet=[(0, .55), (43.75, .95), (44.7, 1.38), (45.6, 1.82)])
GINETTE = dict(ini=dict(R=(.55, 0), L=(.98, 0)), pasos=[(49.0, 49.7, 'R', 1.42), (50.0, 50.7, 'L', 1.80), (51.0, 51.6, 'R', 1.92)],
               cuerpo=[(48.9, .74), (49.7, 1.10), (50.0, 1.18), (50.7, 1.55), (51.0, 1.62), (51.7, 1.86), (53, 1.86)],
               alto=[(48.9, -.14), (49.4, -.16), (49.9, -.09), (50.4, -.15), (50.9, -.07), (51.7, -.01), (53, -.01)], piolet=[(0, 1.10), (49.2, 1.50), (50.2, 1.92), (51.3, 2.24)], suelta=[(50.9, 0), (51.6, 1), (53, 1)])


def quien(t):
    """→ nombre, cuerpo, sitio, yaw, piolet"""
    if t < 47.5:
        c0 = FI.con_memoria(_wanda)
        A = sentada(c0)
        if t <= 41.7:
            return 'wanda', A[0].posa(), A[1], A[2], piolet_en(t, WANDA)
        B = sube(c0, max(t, 42.0), WANDA, 27)
        if t < 43.05:
            f = _s(41.7, 43.0, t)
            M_ = plantado(c0, -3.4, -.4, 0, (30, 0, 0), (16, 14, 12), 0, 0, (4, 2), (-14, 0, 0), ((-1.0, 0, 1.0), (1.0, 0, 1.0)), (.35, .35))      # a medio levantarse: encogida, las manos en las rodillas
            for l, s in (('R', -1), ('L', 1)):
                alcanza(M_, l, M_.pos(f'lowerleg01.{l}') + np.array((s * .3, .9, .2)), (s, -.1, -.5), (-s * .1, -.6, 1), (0, -1, -.3))
                curva_dedos(M_, l, FLOJA)
            c = mezcla(c0, A[0], M_, f * 2) if f < .5 else mezcla(c0, M_, B[0], f * 2 - 1)
            sM = np.array((*(SENT + (.06, .05)), float(suelo(*(SENT + (.10, .10)))) - suelo_de(c0) / 10))
            si, ya = (A[1] + (sM - A[1]) * f * 2, A[2] + (72 - A[2]) * f * 2) if f < .5 else (sM + (B[1] - sM) * (f * 2 - 1), 72 + (B[2] - 72) * (f * 2 - 1))
            return 'wanda', c, si, ya, piolet_en(t, WANDA)
        return 'wanda', B[0].posa(), *B[1:]
    B = sube(FI.con_memoria(_ginette), t, GINETTE, 25 - 21 * _s(50.8, 51.7, t))
    return 'ginette', B[0].posa(), *B[1:]


def _wanda():
    return crea('wanda')


def _ginette():
    return crea('ginette')


ROPA = dict(wanda=dict(col=(.30, .035, .030), pant=(.035, .045, .105), mochila=(.05, .09, .20), botas=(.35, .30, .08), guantes=(.03, .03, .035)),
            ginette=dict(col=(.62, .36, .035), pant=(.62, .36, .035), mochila=(.03, .15, .16), botas=(.05, .05, .06), guantes=(.03, .03, .035)))


class _S(Sastre):
    """solo cortar: aquí la ropa ya trae su forma"""


def viste_a(n, c, objs):
    s = Sastre(c, n)
    r = ROPA[n]
    escalador(s, E, objs, r['col'], capucha=n == 'wanda', gorro_=None if n == 'wanda' else (.045, .06, .11), mochila=r['mochila'], seed=3 if n == 'wanda' else 8, botas=r['botas'], guantes=r['guantes'], pant=r['pant'], sobra=.27)
    return s


def nieve_(mat, hue):
    x, y = np.meshgrid(np.linspace(-6.5, 6.5, 700), np.concatenate([np.linspace(-3.6, -.6, 200), np.linspace(-.58, 2.2, 300), np.linspace(2.3, 5, 40)]))
    p = np.stack([x, y, 0 * x], -1).reshape(-1, 3)
    ru = lambda f, k: ruido3(p * (1, 1.6, 1) + k, f).reshape(x.shape)
    z = suelo(x, y) + .040 * ru(1.7, 3) + .020 * ru(5, 8) + .008 * ru(15, 5) + .035 * np.abs(ru(2.6, 1)) * (y < .6)
    for hx, hy, h in hue:
        q = np.hypot((x - hx) / .16, (y - hy) / .085)
        z = z - h * np.exp(-q ** 4) + .3 * h * np.exp(-((q - 1.35) / .33) ** 2)
    m = x.shape[1]
    k = (np.arange(x.shape[0] - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    o = E.malla('nieve', np.stack([x, y, z], -1).reshape(-1, 3), np.stack([k, k + 1, k + m + 1, k + m], 1).tolist(), mat)
    o.pass_index = 6


def plato(t, W, sal, muestras=16, sola=False):
    """sola: la arista sin nadie, para pintarla antes"""
    E.nuevo(1)
    n, c, sitio, yaw, pi = quien(t)
    alba = t > 47
    objs = {}
    viste_a(n, c, objs)
    IDX = dict(ropa=3, tocado=4, piel=1, pelo=1, luz=5)
    ca = FI.cabeza_y_manos(c, E, objs, arr=.35, base=(.44, .25, .175), negro_=(.05, .032, .02), pelo=None, con_manos=False, canas=0, ceja=.8, frio=.35)
    if n == 'wanda' and not sola:
        frontal(objs, c, E, 48 if t > 40.9 else 0)
    from mathutils import Matrix
    a = np.radians(yaw)
    X = Matrix(((np.cos(a), -np.sin(a), 0, sitio[0]), (np.sin(a), np.cos(a), 0, sitio[1]), (0, 0, 1, sitio[2]), (0, 0, 0, 1)))
    bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        if o.parent is None:
            o.matrix_world = X @ o.matrix_world
    for k, l in objs.items():
        for o in l:
            o.pass_index = IDX.get(k, 3)
    if sola:
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
    if pi is not None and not sola:
        l = []
        d = pi[0] - pi[1]
        VE.piolet(l, pi[1], d / np.linalg.norm(d), .80, np.array((1, .2, .1)), epoca='metal')
        for o in l:
            o.pass_index = 5
    # las huellas: las que ya ha dado
    hue = []
    cl = WANDA if n == 'wanda' else GINETTE
    r = np.array((np.cos(np.radians(YA)), np.sin(np.radians(YA))))
    if n == 'ginette':
        hue += [(*(camino(s) + r * k * .10), .05) for s, k in ((-1.9, 1), (-1.45, -1), (-1.0, 1), (-.6, -1), (-.2, 1), (.12, -1))]
    for l, k in (('R', -1), ('L', 1)):
        s0 = cl['ini'][l][0]
        if t > 42.6:
            hue.append((*(camino(s0) + r * k * .10), .05))
        for a0, b, q, s1 in cl['pasos']:
            if q == l and t > b - .08:
                hue.append((*(camino(s1) + r * k * .10), .05))
    if sola:
        hue = hue[:6] if n == 'ginette' else []
    ni = _mat('nieve', (.80, .84, .92), .66, sss=.2, tejido=55)
    nieve_(ni, hue)
    ro = nevada(_mat('roca', (.085, .078, .080), .80, tejido=26), .16, 7, .55)
    for x, y, h, me, sd in ((-1.15, 1.10, -.05, (4.2, 2.4, 3.6), 40), (-1.75, .75, -.18, (3.8, 2.2, 2.6), 42), (2.85, .72, -.22, (3.4, 2.2, 2.8), 45), (-.62, 1.28, -.04, (3.0, 2.0, 3.6), 47), (3.6, 1.1, -.1, (4.6, 2.6, 4.2), 49)):
        roca(ro, DM(np.array((x, y, float(suelo(x, y)) + h))), me, sd).pass_index = 7
    so = bpy.data.lights.new('sol', 'SUN')
    o = bpy.data.objects.new('sol', so)
    bpy.context.scene.collection.objects.link(o)
    if alba:                                                                     # el primer sol, bajo, de cara a quien sube
        so.energy, so.color, so.angle = 6.5, (1.0, .62, .33), .012
        E.mira(o, np.array((.80, -.42, .26)), np.zeros(3))
        E.ambiente((.22, .28, .55), .55)
    else:                                                                        # luna alta, por detrás
        so.energy, so.color, so.angle = 1.15, (.55, .68, 1.0), .02
        E.mira(o, np.array((-.35, .55, .62)), np.zeros(3))
        E.ambiente((.10, .14, .34), .32)
    cam = BA.camara(OJO, MIRA, LENTE)
    pts = dict(cabeza=a_plato(M(c.pos('head')), sitio, yaw), pie_d=a_plato(M(c.pos('foot.R')), sitio, yaw), pie_i=a_plato(M(c.pos('foot.L')), sitio, yaw))
    np.savez(sal.replace('.exr', '.npz'), t=t, **FI.puntos_en_cuadro(bpy.context.scene, cam, pts))
    pases(sal, W, W * 9 // 16, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cuadro':
        plato(float(sys.argv[2]), int(sys.argv[3]), os.path.abspath(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 16)
    else:
        W, car, i, n = int(sys.argv[2]), os.path.abspath(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
        os.makedirs(car, exist_ok=True)
        for t, q in ((41.0, 'noche'), (50.0, 'alba')):
            f = os.path.join(car, q + '.exr')
            if i == 0 and not os.path.exists(f):
                plato(t, W, f, 24, True)
        T_ = [round(a + k / 10, 1) for a, b in TR for k in range(int(round((b - a) * 10)) + 1)]
        for j, t in enumerate(T_):
            f = os.path.join(car, f'{round(t * 10):03d}.exr')
            if j % n == i and not os.path.exists(f):
                plato(t, W, f, int(os.environ.get('MUESTRAS', 14)))
                print(t, flush=True)
