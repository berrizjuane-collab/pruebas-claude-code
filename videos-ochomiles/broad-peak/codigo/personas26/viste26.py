"""viste26.py — los diez, vestidos: chaqueta y pantalón simulados, casco, gafas de ventisca, braga, arnés, mochila, guantes, botas con crampones, piolet y bastón.

Interpretaciones, no retratos: no hay ni una cara, y los colores no salen de fotografías. Diez ropas distintas con el mismo peso.

    python viste26.py prueba k tau salida.png [zoom]        una persona, vista desde la cámara de la escena
    python viste26.py clave i n                             los instantes clave (uno de cada n, empezando en i): color y pinceladas
"""
import json
import os
import sys
import time

import bpy
import cv2
import numpy as np

from marcha26 import *                                     # pone también las carpetas en el camino
import equipo as EQ
import raster as RA
import ropa as HZ
import sastre as SA
import vestir as VE
from cose26 import N24, ruta
from montanero import mascara, piolet_moderno

G_ = dict
GENTE = [                                                    # cuerpo, talla y colores (reflectancias); capucha: del color de la chaqueta, o gorro
    G_(q='h', arriba=(.022, .110, .125), abajo=(.030, .036, .052), casco=(.60, .585, .53), mochila=(.235, .150, .036), bota=(.075, .080, .090), braga=(.030, .044, .066), guante=(.045, .045, .052), hierro=(.10, .30, .34), capucha=True),
    G_(q='g', arriba=(.080, .110, .036), abajo=(.040, .036, .034), casco=(.13, .20, .27), mochila=(.060, .072, .095), bota=(.150, .125, .060), braga=(.180, .170, .140), guante=(.110, .070, .035), hierro=(.34, .30, .10), gorro=(.17, .15, .12)),
    G_(q='m', arriba=(.135, .042, .105), abajo=(.080, .084, .096), casco=(.62, .62, .60), mochila=(.020, .085, .095), bota=(.070, .065, .080), braga=(.045, .070, .110), guante=(.045, .045, .052), hierro=(.30, .12, .24), capucha=True),
    G_(q='h', arriba=(.300, .205, .062), abajo=(.044, .050, .034), casco=(.060, .062, .070), mochila=(.125, .024, .032), bota=(.055, .055, .060), braga=(.050, .055, .040), guante=(.060, .050, .040), hierro=(.10, .22, .12), gorro=(.045, .075, .095)),
    G_(q='g', arriba=(.042, .092, .215), abajo=(.030, .030, .034), casco=(.48, .385, .110), mochila=(.115, .118, .125), bota=(.110, .055, .035), braga=(.060, .066, .078), guante=(.045, .045, .052), hierro=(.12, .22, .42), capucha=True),
    G_(q='m', arriba=(.150, .030, .042), abajo=(.026, .034, .070), casco=(.40, .43, .46), mochila=(.060, .092, .036), bota=(.080, .085, .095), braga=(.260, .240, .205), guante=(.120, .080, .045), hierro=(.36, .10, .10), gorro=(.24, .22, .19)),
    G_(q='h', arriba=(.285, .300, .315), abajo=(.052, .070, .105), casco=(.175, .026, .036), mochila=(.028, .038, .080), bota=(.060, .060, .066), braga=(.040, .062, .090), guante=(.045, .045, .052), hierro=(.34, .35, .38), capucha=True),
    G_(q='g', arriba=(.135, .080, .050), abajo=(.062, .072, .062), casco=(.60, .60, .57), mochila=(.215, .185, .125), bota=(.045, .050, .060), braga=(.050, .085, .075), guante=(.055, .050, .045), hierro=(.10, .30, .34), gorro=(.095, .035, .050)),
    G_(q='h', arriba=(.092, .160, .172), abajo=(.028, .028, .032), casco=(.200, .205, .215), mochila=(.045, .046, .052), bota=(.140, .110, .050), braga=(.160, .150, .125), guante=(.090, .060, .035), hierro=(.34, .30, .10), capucha=True),
    G_(q='g', arriba=(.052, .048, .130), abajo=(.180, .155, .108), casco=(.085, .150, .085), mochila=(.150, .060, .050), bota=(.070, .065, .062), braga=(.120, .120, .125), guante=(.045, .045, .052), hierro=(.12, .22, .42), gorro=(.17, .17, .18)),
]
assert len(GENTE) == FI.N


def _apaga(c, q=.80):
    """tela con sol, frío y uso: un color de tienda no se sostiene al lado de esta nieve"""
    c = np.array(c, float)
    g = c @ (.30, .55, .15)
    return tuple(g + (c - g) * q)


for _g in GENTE:
    for _k in list(_g):
        if isinstance(_g[_k], tuple):
            _g[_k] = _apaga(_g[_k], .62 if _k == 'hierro' else .80)
J0, J1 = [1] + [5] * 9, 19                                  # de qué clave a qué clave se ve cada uno
CLA = 8 / 30                                               # una clave cada ocho fotogramas: justo cada dos instantes de la ropa
_S = np.radians(LD.SOL)
AL_SOL = np.array([np.sin(_S[0]) * np.cos(_S[1]), np.sin(_S[1]), -np.cos(_S[0]) * np.cos(_S[1])])


FAENA = [(k, j) for j in range(1, J1 + 1) for k in range(FI.N) if j >= J0[k]]


def braga(c, col, arr=.0035):
    """tela tirante sobre la nariz, la boca y el cuello: la cara no se ve. Cada anillo es la envolvente convexa de la cabeza a esa altura"""
    e = ojo_ref(c)
    V = c.V[:13380] - (0, e[1], e[2])
    V = V[(V[:, 1] > -.26) & (V[:, 1] < .06) & (np.abs(V[:, 0]) < .13)]
    n = 72
    a = np.arange(n) / n * 2 * np.pi
    u = np.stack([np.sin(a), np.cos(a)], 1)
    H_ = np.linspace(-.015, -.205, 26)
    ce = np.array((0, -.075))
    P = []
    for i, y in enumerate(H_):
        yc = y if y > -.150 else -.150 - .35 * (-.150 - y)
        q = V[np.abs(V[:, 1] - yc) < .007][:, [0, 2]] - ce
        h = (q @ u.T).max(0)                                                       # función de apoyo → radio de la envolvente
        r = np.array([np.min(h[k_] / np.maximum(np.cos(a[k_] - x), 1e-3)) for x in a for k_ in [np.nonzero(np.cos(a - x) > .25)[0]]])
        r = np.minimum(r, .118)
        t = i / 25
        ar = arr * (np.sin(5 * a + 16 * t) * .5 + .5 * np.sin(9 * a - 21 * t + 1.3)) * (.25 + 1.2 * t) + .006 * t ** 2
        sube = .022 * np.exp(-(np.angle(np.exp(1j * a)) / .40) ** 2) * (1 - t) ** 2       # monta sobre el puente de la nariz
        P.append(np.stack([(r + .0045 + ar) * np.sin(a), np.full(n, y) + sube, ce[1] + (r + .0045 + ar) * np.cos(a)], 1))
    P = np.concatenate(P)
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(25) for j in range(n)]
    Q = P + (0, e[1], e[2])
    t = ss(-.095, -.20, P[:, 1])[:, None]
    f = lambda b: Q @ c.Rg[b].T + c.Tg[b] + c.raiz
    o = nueva('braga', bl(f('head') * (1 - t) + f('neck02') * t), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .0022
    return K.pon(o, K.material('braga', col, .85, brillo=.12, relieve=((620, .0006), (70, .0022)), tinte=.16, pelusa=.3), 4, 1)


def pasamontanas(c, col):
    """bajo el casco: tapa la frente hasta las gafas"""
    return casquete(c, K.material('gorro', col, .92, brillo=.08, relieve=((420, .0012), (110, .0012)), tinte=.18, pelusa=.4), 2, baja=-.62, frente=.80, holgura=.0050, nuca=.25, sub=1)


def casco26(c, col, idx=4):
    """casco ligero de hoy: bajo, redondo, sin visera, con ventanas y su cinta de barbilla"""
    ce, ra = np.array((0, .030, -.082)), np.array((.1090, .1230, .1400))
    n, k = 112, 34
    V, C = [], []
    for i in range(k):
        for j in range(n):
            az = 2 * np.pi * j / n
            fr = np.cos(az)
            e0 = .215 * max(0, fr) ** 1.6 - .26 * max(0, -fr) ** 1.1 - .20 * (1 - fr * fr) ** 3 * (.75 + .25 * (fr < 0))       # despeja las gafas, baja por las sienes y por la nuca
            q = i / (k - 1)
            el = e0 + (np.pi / 2 - e0) * q ** .92
            u = np.array((np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)))
            ne = .011 * np.cos(az * 6) * np.cos(el) ** 2 * ss(.12, .45, el - e0)
            re = -.030 * ss(.05, .0, q)                                                        # el canto se mete hacia dentro
            V.append(ce + u * ra * (1 + ne + re))
            fv = ((az / (2 * np.pi) * 12 + .5) % 1) - .5
            ve = abs(fv) < .20 and .52 < el < .92 + .10 * abs(fr)
            C.append(np.array(col) * (.07 if ve else (.45 if q < .045 else 1.0)))
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)]
    o = nueva('casco', EQ.cabeza_a(c, V), F)
    K.colorea(o, np.array(C))
    o.modifiers.new('g', 'SOLIDIFY').thickness = -.010
    K.pon(o, K.material('casco', col, .34, atributo='tono', brillo=.45, relieve=((240, .0004),)), idx, 1)
    for sg in (1, -1):
        for z0 in (-.050, -.125):
            P = suaviza(np.array([(sg * .104, .000, z0), (sg * .100, -.055, -.080), (sg * .078, -.105, -.040), (sg * .030, -.138, -.016), (0, -.143, -.012)]), 8)
            EQ.cinta(en_cabeza(c, P), (P - np.array((0, -.02, -.085))) @ c.Rg['head'].T, .013, .002, K.material('correa', EQ.NEGRO, .8), idx, 'correa')


def hombreras26(c, B, o, R, alto, fondo, col):
    """de lo alto de la mochila, por encima del hombro, al costado: descansan en la tela. Y una cinta en el pecho"""
    m = K.material('hombrera', col, .75, relieve=((160, .002),))
    pecho = []
    for l, sg in (('L', 1), ('R', -1)):
        ho, cu = c.punto(f'upperarm01.{l}'), c.punto('neck01')
        e = c.Rg['spine01']
        q = [o + R @ np.array((sg * .080, alto * .36, fondo * .20)), ho * .50 + cu * .50 + e @ np.array((0, .075, -.045)), ho * .52 + cu * .48 + e @ np.array((0, .060, .050)),
             c.punto('spine01') + e @ np.array((sg * .112, .015, .15)), c.punto('spine02') + e @ np.array((sg * .128, -.02, .17)), c.punto('spine03') + e @ np.array((sg * .150, -.02, .13)), c.punto('spine04') + e @ np.array((sg * .185, .02, .02)), o + R @ np.array((sg * .14, -alto * .34, fondo * .20))]
        P = suaviza(np.array(q), 14)
        L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        P = np.stack([np.interp(np.linspace(0, L_[-1], 60), L_, P[:, i]) for i in range(3)], 1)
        a, N = B.pega(P, .010, k=24)
        d = np.linalg.norm(a - P, axis=1)
        k_ = ss(.09, .04, d)[:, None]
        P = P * (1 - k_) + a * k_
        P = EQ.alisa_curva(P, 10)
        P, N = B.fuera(P, .010, k=16)
        P = EQ.alisa_curva(P, 3)
        for _ in range(6):
            N[1:-1] = N[1:-1] * .5 + .25 * (N[:-2] + N[2:])
        EQ.cinta(P, N, .058, .012, m, 6, 'hombrera')
        EQ.cinta(P + N * .013, N, .020, .003, K.material('correa', EQ.NEGRO, .8), 6, 'correa')
        pecho.append(P[27] + N[27] * .012)
    P = np.linspace(pecho[0], pecho[1], 20)
    P, N = B.fuera(P, .012, k=16)
    EQ.cinta(P, N, .018, .003, K.material('correa', EQ.NEGRO, .8), 6, 'correa')


def baston(tip, v, largo, col):
    """bastón de trekking: tubo de aluminio en dos tramos, puño de espuma, roseta y punta"""
    al = K.material('tubo', col, .34, metal=.45, brillo=.5)
    EQ.lazo([tip + v * .10, tip + v * largo * .55], .0062, K.material('tubo_b', (.42, .43, .45), .32, metal=.7, brillo=.5), 5, 'tubo', 10)
    EQ.lazo([tip + v * largo * .53, tip + v * (largo - .10)], .0085, al, 5, 'tubo', 10)
    EQ.lazo([tip + v * largo * .53, tip + v * largo * .57], .0115, K.material('goma_p', (.03, .03, .035), .7), 5, 'cierre', 10)
    P = np.array([tip + v * (largo + z) for z in (-.105, -.09, -.05, -.01, .035, .050, .056)])
    EQ.lazo(P, [.0125, .0150, .0165, .0160, .0170, .0200, .0140], K.material('goma_p', (.035, .035, .040), .8), 5, 'puno', 12)
    EQ.lazo([tip - v * .01, tip + v * .10], [.0020, .0062], K.material('acero_p', (.44, .44, .47), .3, metal=.9), 5, 'punta', 8)
    u = va(np.cross(v, (.3, .2, .9)))
    w = np.cross(v, u)
    a = np.linspace(0, 2 * np.pi, 25)[:-1]
    EQ.lazo(tip + v * .075 + .030 * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w), .0045, K.material('goma_p', (.03, .03, .035), .7), 5, 'roseta', 6, True)
    for x in (0, np.pi / 2):
        d = np.cos(x) * u + np.sin(x) * w
        EQ.lazo([tip + v * .075 - d * .03, tip + v * .075 + d * .03], .0028, K.material('goma_p', (.03, .03, .035), .7), 5, 'roseta', 5)


def viste(pa, g, i):
    """la persona g, en el instante i (de 24) del ciclo, en el sitio donde la dejó la costura"""
    f, c = pa.fig, pa.fig.c
    from toma import nailon, prenda
    Pp, Fp, Rp, ep = prenda(ruta(g['q'], '_p'), N24 + i, 'pantalon', nailon('pantalon', g['abajo']), g['abajo'], quita=lambda R, es: (R[:, 1] > .16) | (R[:, 1] < -.645), idx=3)
    la = np.load(ruta(g['q'], '_a'))['largo']
    P, F, R, es = prenda(ruta(g['q'], '_a'), N24 + i, 'anorak', nailon('anorak', g['arriba']), g['arriba'], debajo=EQ.Bulto(Pp, Fp), quita=lambda R, es: es & (la > .462))
    B = EQ.Bulto(P, F)
    if g.get('capucha'):
        EQ.capucha(c, tuple(.9 * x for x in g['arriba']), holgura=.014, pluma=.0035, paso=.42)
    else:
        gorro3(c, None, g['gorro'])
    pasamontanas(c, tuple(.8 * x for x in g['braga']) if g.get('capucha') else g['gorro'])
    VE.cuello_(c, P, R, g['arriba'], .006)
    braga(c, g['braga'])
    mascara(c, 0, (.045, .050, .060))
    casco26(c, g['casco'])
    antes = {o.name for o in bpy.context.scene.objects}
    o_, M_ = EQ.mochila(c, B, g['mochila'], alto=.52, ancho=.30, fondo=.21, botella=None, seed=8, tapa=tuple(.45 * x + .012 for x in g['mochila']))
    for o in list(bpy.context.scene.objects):
        if o.name not in antes and o.name.startswith('hombrera'):
            bpy.data.objects.remove(o)
    hombreras26(c, B, o_, M_, .52, .21, tuple(.5 * x + .014 for x in g['mochila']))
    cin = EQ.arnes(c, P, None, R, es, y0=.155)
    e = c.Rg['spine05']
    for sx, dy, co in ((.115, -.02, (.55, .56, .60)), (.150, -.03, tuple(np.clip(np.array(g['hierro']) * 1.4, 0, 1))), (-.120, -.02, (.50, .51, .55))):
        q, _ = B.pega((cin + e @ np.array((sx, dy + .03, -.05)))[None], .014)
        EQ.mosqueton(q[0] - Y * .045, -Y, e @ X * .4 + e @ Z * .6)
    m = K.material('guante', g['guante'], .62, brillo=.35, relieve=((130, .0018), (45, .004)), tinte=.2)
    for l in 'LR':
        EQ.guante(c, l, m)
        antes = {o.name for o in bpy.context.scene.objects}
        EQ.bota(c, l, g['bota'], crampon=True, alto=-.520)
        for o in list(bpy.context.scene.objects):                                     # las correas del crampón no se ajustan: las botas de hoy van sin ellas
            if o.name not in antes and o.name.startswith('correa'):
                bpy.data.objects.remove(o)
    for l, (hacha, tip, v, largo, d_) in pa.util.items():
        if hacha:
            top = tip + v * largo
            piolet_moderno(top - v * .865, v, d_, g['hierro'], .70)
        else:
            baston(tip, v, largo, g['hierro'])


def luz(o):
    """el sol de las nueve, rozando la ladera; el cielo, azul; y la nieve, que devuelve luz por debajo"""
    HZ.sol(-AL_SOL, 5.3, (1.0, .885, .70), .6)
    t = bpy.context.scene.world.node_tree
    w = t.nodes['Background']
    tc, se, ra = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeSeparateXYZ'), t.nodes.new('ShaderNodeValToRGB')
    mp = t.nodes.new('ShaderNodeMapRange')
    mp.inputs[1].default_value, mp.inputs[2].default_value = -1.0, 1.0
    t.links.new(tc.outputs['Generated'], se.inputs[0])
    t.links.new(se.outputs['Z'], mp.inputs[0])
    t.links.new(mp.outputs[0], ra.inputs[0])
    e = ra.color_ramp.elements                                                     # abajo, la nieve; en el horizonte, la bruma; arriba, el azul hondo de los seis mil metros
    e[0].position, e[0].color = .30, (.50, .60, .80, 1)
    e[1].position, e[1].color = .56, (.52, .68, .98, 1)
    q = ra.color_ramp.elements.new(1.0)
    q.color = (.10, .21, .62, 1)
    q = ra.color_ramp.elements.new(.74)
    q.color = (.24, .42, .90, 1)
    t.links.new(ra.outputs[0], w.inputs[0])
    w.inputs[1].default_value = .60
    from toma import malla
    x, z = np.meshgrid(np.linspace(-9, 9, 37), np.linspace(-9, 9, 37), indexing='ij')
    k = np.arange(36 * 37).reshape(36, 37)[:, :-1].ravel()
    V = np.array([pt(a, b, -.015) for a, b in zip(x.ravel(), z.ravel())]) + o
    n = malla('nieve', V, np.stack([k, k + 1, k + 38, k + 37], 1))
    K.pon(n, K.material('nieve', (.74, .79, .88), .8), 20)
    n.visible_camera = False


def ventana(cam, V, zoom=None, margen=.05):
    """la cámara de la escena, recortada a la persona y ampliada: para pintar a gusto lo que en el cuadro es pequeño → datos de CamaraB"""
    p = cam.pon(V)
    x0, y0, x1, y1 = p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()
    h = y1 - y0
    if zoom is None:
        zoom = 1 / float(np.clip((h / 680) ** .45, .30, 1.0))
    m = max(margen * h, 10 / zoom)
    x0, y0, x1, y1 = x0 - m, y0 - m, x1 + m, y1 + m
    w, a = int(np.ceil((x1 - x0) * zoom / 2)) * 2, int(np.ceil((y1 - y0) * zoom / 2)) * 2
    f = cam.f * zoom
    corr = ((w / 2 - (cam.cx - x0) * zoom) / w, ((cam.cy - y0) * zoom - a / 2) / w)
    return dict(W=w, H=a, ojo=[float(x) for x in cam.o], mira=[float(x) for x in cam.o + cam.M[:, 2]], lente=f * 36 / w, corr=[float(x) for x in corr]), h


def monta(k, tau, zoom=None):
    """la persona del sitio k en el instante tau, delante de la cámara de la escena. → cámara (en el mundo), cómo llevar la malla al mundo, alto en el cuadro"""
    g = GENTE[k]
    HZ.vacia()
    t, a, b, ta = lugar(k, tau)
    i = int(round((t - CICLO) / CICLO * N24)) % N24
    pa = hace(g['q'])
    pa.fig.pose(CICLO + i * CICLO / N24)
    viste(pa, g, i)
    mundo = lambda V: ta * (np.asarray(V) - a) + b
    cam, w = FI.camino(tau)
    B = pa.fig.c.piel(slice(0, 13380))
    U = np.concatenate([[u[1], u[1] + u[2] * u[3]] for u in pa.util.values()])
    c, h = ventana(cam, mundo(np.concatenate([B + 0, U, B + Y * .10, B - Y * .06, B + eje(RU + 90) * .10, B - eje(RU + 90) * .10, B - D * .22])), zoom)
    luz(a)
    al = lambda P: ((np.asarray(P) - b) / ta + a)
    HZ.camara(al(c['ojo']), al(c['mira']), c['lente'], c['W'], c['H'], c['corr'])
    return c, mundo, h


REVELA = dict(expo=1.0, esc=1.16)


def saca(k, tau, ru, muestras=20):
    """color, malla y pinceladas de un instante clave"""
    import piel26 as PI
    c, mundo, h = monta(k, tau)
    exporta(ru, c)
    d = dict(np.load(ru + '.npz'))
    V = RA.cuerpo(d['V'])
    W_ = mundo(V)
    d['V'] = np.stack([W_[:, 0], -W_[:, 2], W_[:, 1]], -1).astype(np.float32)          # la malla, ya en su sitio de la fila
    np.savez(ru, **d)
    HZ.pases(ru + '.exr', muestras)
    PI.clave(ru, seed=int(tau * 100) + 7 * k, **REVELA)
    return h


if __name__ == '__main__':
    q, r = sys.argv[1], sys.argv[2:]
    if q == 'prueba':
        import revela
        ini = time.time()
        k, tau = int(r[0]), float(r[1])
        c, mundo, h = monta(k, tau, float(r[3]) if len(r) > 3 else None)
        HZ.pases(CA + os.environ.get('BROAD_PRUEBA', 'prueba') + '.exr', int(r[4]) if len(r) > 4 else 20)
        C, I, Z = revela.lee(CA + os.environ.get('BROAD_PRUEBA', 'prueba') + '.exr')
        a = np.clip(C[..., 3:], 0, 1)
        im = revela.tono(C[..., :3], REVELA['expo']) * a + np.array((176, 192, 214)) * (1 - a)
        cv2.imwrite(r[2], np.clip(im, 0, 255)[..., ::-1].astype(np.uint8))
        print(k, tau, c['W'], c['H'], f'alto {h:.0f} px', f'{time.time() - ini:.0f} s')
    elif q == 'clave':
        i, n = int(r[0]), int(r[1])
        for k, j in FAENA[i::n]:
            ru = f'{CA}fila_{k}_{j:02d}'
            if os.path.exists(ru + '_t.npz'):
                continue
            ini = time.time()
            h = saca(k, j * CLA, ru)
            print(k, j, f'alto {h:.0f} px · {time.time() - ini:.0f} s', flush=True)
