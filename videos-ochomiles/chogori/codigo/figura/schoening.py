"""schoening.py — agosto de 1953. Un hombre, un piolet clavado detrás de una roca y cinco al otro lado de la cuerda.

    python3 schoening.py arcilla SALIDA.png      la postura, sin ropa ni pintura
    python3 schoening.py telas                   cose y simula la parka y el pantalón (se guardan en cache/)
    python3 schoening.py render ANCHO SALIDA.png [muestras] [cara|manos]

Interpretación, no retrato: la cara no sale de ninguna fotografía. La cuerda es naranja porque en esta pieza la línea siempre lo es.
"""
import os
import sys

from equipo import *
from equipo import _bola, _cadera, _color, _hebras, _mat, _ojos, _pie, _tronco

PEND = .74                                             # la ladera cae hacia delante (+z del cuerpo)
RODILLA = np.array((-1.95, -2.75, 2.0))                # donde la nieve toca la rodilla derecha
CABEZA = np.array((.25, -1.05, 5.35))                  # la cruz del piolet
EJE = np.array((.03, 1.0, -.16)) / np.linalg.norm((.03, 1.0, -.16))
BAJA = np.array((.05, -.60, 1.0))                     # hacia donde tira la cuerda
BAJA = BAJA / np.linalg.norm(BAJA)


def suelo(x, z):
    """la nieve, en los ejes del cuerpo (dm)"""
    return RODILLA[1] - PEND * (np.asarray(z, float) - RODILLA[2])


VISTO = float((CABEZA[1] - suelo(0, CABEZA[2])) / (EJE[1] + PEND * EJE[2]))
PIE = CABEZA - EJE * VISTO                             # donde el piolet entra en la nieve


def schoening():
    """26 años. La rodilla derecha hundida, la bota izquierda contra la roca, el peso entero sobre la cruz del piolet; la derecha no suelta"""
    o = edad(27, 'caucasian', 'male', .66, .38, .6)
    K = 'expression/units/caucasian/'
    o.update({'head/head-oval': .3, 'chin/chin-width-incr': .30, 'chin/chin-prominent-incr': .20, 'cheek/l-cheek-bones-incr': .45, 'cheek/r-cheek-bones-incr': .45,
              'head/head-fat-decr': .45, 'nose/nose-scale-vert-incr': .15, 'nose/nose-hump-incr': .15,
              K + 'nose-left-dilatation': .5, K + 'nose-right-dilatation': .5, K + 'neck-platysma': .7})
    # el gesto: ojos abiertos contra el viento, ceño hundido, mandíbula cerrada
    for l in ('left', 'right'):
        o.update({K + f'eye-{l}-slit': .22, K + f'eye-{l}-opened-up': .30, K + f'eyebrows-{l}-down': 1.45, K + f'eyebrows-{l}-extern-up': -.55, K + f'nose-{l}-elevation': .85})
    o.update({K + 'mouth-compression': .75, K + 'mouth-retraction': .55, K + 'mouth-depression': .55})
    c = Cuerpo(o)
    _cadera(c, 42, 6, -5)
    _tronco(c, (11, 13, 11), giro_=-16, lado=5, cuello=(-14, -14), cabeza=(-24, -20, 4))
    _ojos(c, 1, -6)
    # la rodilla derecha en la nieve, la espinilla tendida ladera arriba; la bota izquierda, contra la roca
    _pie(c, 'R', (-.50, -1.20, -2.75), (-.12, -.85, .9), (-.05, -1, -.10))
    _pie(c, 'L', (1.35, -5.00, 5.10), (.60, 1, .60), (.20, -.45, 1))
    # la izquierda aplasta la cruz del piolet: brazo casi recto, el hombro encima
    c.apunta('clavicle.L', c.dir('clavicle.L') + np.array((-.05, -.18, .35)))
    alcanza(c, 'L', CABEZA + np.array((.18, .62, -.90)), (1, .15, -.5), (-.24, -.42, 1), (-.10, -1, -.30))
    curva_dedos(c, 'L', {2: (46, 62, 34, 4), 3: (48, 64, 34, 0), 4: (50, 64, 34, -2), 5: (50, 62, 34, -5)})
    # la derecha, cerrada sobre la cuerda que vuelve del mango, atrás, contra la cadera
    c.apunta('clavicle.R', c.dir('clavicle.R') + np.array((0, .15, -.25)))
    alcanza(c, 'R', c.pos('upperarm01.R') + np.array((-.35, -3.75, -.55)), (-.9, .5, -1), (.30, -.62, 1), (.90, .30, -.10))
    curva_dedos(c, 'R', PUNO)
    for l in 'LR':
        n = CU.normal_palma(c, l)
        c.apunta(f'finger1-1.{l}', c.dir(f'finger1-1.{l}') * .5 + c.dir(f'metacarpal1.{l}') * .7 + n * .55)
        c.apunta(f'finger1-2.{l}', c.dir(f'finger1-2.{l}') * .4 + c.dir(f'metacarpal1.{l}') * .5 + n * .8)
    return c.posa()


CAM = dict(az=60, alt=-10, dist=5.0, lente=68)
CAE = 8                                                # la cámara también pierde el equilibrio


def camara(c):
    a = M(CABEZA) + np.array((.13, -.48, .02))
    k = E.camara(a=a, **CAM)
    k.rotation_euler.rotate_axis('Z', np.radians(-CAE))
    return k


def roca(mat, centro, medidas, seed=8, n=5):
    """un bloque de gneis encajado en el hielo: caras planas, aristas vivas y piel rota"""
    r = np.random.default_rng(seed)
    V = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    S, G = E.subdivide(8, F, n + 1)
    q = S @ V
    q = q / np.linalg.norm(q, axis=1, keepdims=True)
    ca = r.normal(size=(16, 3))
    ca /= np.linalg.norm(ca, axis=1, keepdims=True)
    h = np.minimum.reduce([np.where(q @ a > .05, d / np.maximum(q @ a, .05), 9) for a, d in zip(ca, r.uniform(.72, .98, 16))] + [np.full(len(q), 1.12)])
    q = q * h[:, None]
    for f, a in ((3.0, .050), (7.0, .026), (17.0, .012), (41.0, .006)):
        w = r.normal(size=(6, 3)) * f
        k = sum(np.sin(q @ b + r.random() * 6.28) for b in w) / 6
        q = q * (1 + a * (1 - 2 * np.abs(k)))[:, None]
    lam = np.sin(q @ np.array((1.2, 7.5, 2.4)) * 3.1 + 1.3 * np.sin(q[:, 0] * 4))                                 # la foliación
    q = q * (1 + .012 * np.sign(lam) * np.abs(lam) ** .4)[:, None]
    return E.malla('roca', M(np.asarray(centro) + q * medidas), G, mat, suave=True)


AGARRE = 1.75                                           # a qué altura del mango muerde la cuerda
ROCA = [((2.25, -4.75, 6.85), (1.80, 2.05, 1.60), 40), ((4.3, -4.0, 6.1), (1.8, 1.6, 1.4), 41), ((1.75, -6.05, 8.25), (.75, .70, .80), 42)]


def puno(c, l):
    """el hueco de la mano cerrada y el eje que la atraviesa"""
    s = '.' + l
    q = np.mean([c.pos(f'finger{k}-2{s}') for k in (2, 3, 4, 5)], 0)
    p = np.mean([c.pos(f'finger{k}-1{s}') for k in (2, 3, 4, 5)], 0)
    n = CU.normal_palma(c, l)
    e = c.pos(f'finger2-1{s}') - c.pos(f'finger5-1{s}')
    return .5 * (p + q) + n * .16, e / np.linalg.norm(e)


def arcilla(sal, W=1280, semilla=None):
    c = schoening()
    sc = E.nuevo(1)
    g = _mat('barro', (.55, .50, .46), .8)
    F = [c.F[k] for k in c.caras('body')]
    ids, G = E.recorta(c.V, F)
    E.malla('cuerpo', M(c.V[ids]), G, g, sub=1)
    n = _mat('nieve', (.8, .82, .86), .9)
    q = 14
    E.malla('nieve', M(np.array([(x, suelo(x, z), z) for x, z in ((-q, -q), (q, -q), (q, q), (-q, q))])), [[3, 2, 1, 0]], n)
    na = _mat('cuerda', (.70, .12, .03), .7)
    ma = _mat('mango', (.3, .18, .08), .6)
    tubo('mango', [M(PIE - EJE), M(CABEZA)], .016, ma)
    f = np.array((0, 0, 1.0))
    tubo('cruz', [M(CABEZA + f * 1.5), M(CABEZA - f * 1.1)], .012, ma)
    m, e = puno(c, 'R')
    a = PIE + EJE * .8
    tubo('cuerda', [M(m), M(a)], .008, na)
    tubo('cuerda', [M(a), M(a + BAJA * 60)], .008, na)
    for i, (ce, me, k) in enumerate(ROCA):
        roca(_mat('roca', (.10, .10, .115), .8), ce, me, k if semilla is None else semilla + i)
    E.luz(M(CABEZA) + np.array((1.2, -2.2, 1.8)), M(CABEZA), 160, .8)
    E.ambiente((.5, .6, .8), .5)
    camara(c)
    for k in ('upperarm01.L', 'wrist.L', 'wrist.R', 'upperarm01.R', 'head', 'lowerleg01.R', 'foot.R', 'foot.L'):
        p = c.pos(k)
        print(f'{k:14s}', p.round(2), 'sobre la nieve', round(float(p[1] - suelo(p[0], p[2])), 2))
    E.render(sal, W, W * 9 // 16, 16, transparente=False)


def ropa(que=('parka', 'pantalon'), c=None):
    """la parka de tela cortavientos y el pantalón de lana gruesa, simulados mientras el cuerpo pasa de estar de pie a esta postura"""
    c = c or FI.con_memoria(schoening)
    s = Sastre(c, 'schoening')
    out = {}
    if 'pantalon' in que:
        p = s.corte(VE.piernas(.75, -7.3), lambda r: .22 + .10 * np.clip((-r[:, 1] - 2.5) / 2, 0, 1), 2)
        v = s.cose('pantalon', p, lambda r: np.maximum(np.clip((r[:, 1] - .35) / .3, 0, 1), np.clip((-6.75 - r[:, 1]) / .3, 0, 1)), n=60, masa=.40, tension=14, flexion=.45, holgura=.09, dist=.0045, calidad=5)
        out['pantalon'] = (v, p[0], p[2])
    if 'parka' in que:
        def sobra(r):
            t, _ = brazo(r)
            return np.where(es_brazo(r), .32 + .12 * np.clip(t - .3, 0, 1.5), .42 + .14 * np.clip(1.2 - r[:, 1], 0, 2))
        def peso(r):
            t, _ = brazo(r)
            b = es_brazo(r)
            cint = .55 * np.exp(-((r[:, 1] - .95) / .16) ** 2)                                                   # el cordón de la cintura
            return np.maximum.reduce([np.clip((r[:, 1] - 3.95) / .35, 0, 1) * (~b), b * np.clip((t - 1.80) / .10, 0, 1) * .7, cint * (~b)])
        p = s.corte(VE.torso_y_brazos(-1.35, 4.62, .05), sobra, 2)
        v = s.cose('parka', p, peso, n=64, masa=.24, tension=12, flexion=.14, holgura=.12, dist=.0045, calidad=5)
        out['parka'] = (v, p[0], p[2])
    return c, s, out


def cuerda(nom, P, mat, r=.0062, paso=.045, idx=2):
    """cuerda de tres cordones retorcidos: se ve que es cuerda y no un cable"""
    P = np.asarray(P, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    q = np.arange(0, d[-1], paso / 7)
    C = np.stack([np.interp(q, d, P[:, k]) for k in range(3)], -1)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    u = np.cross(T[0], (.31, .87, .2))
    N = []
    for t in T:
        u = u - t * (u @ t)
        u /= np.linalg.norm(u)
        N.append(u)
    N = np.array(N)
    B = np.cross(T, N)
    for k in range(3):
        a = 2 * np.pi * (q / paso + k / 3)
        L = C + r * .56 * (np.cos(a)[:, None] * N + np.sin(a)[:, None] * B)
        V, F = barrido(L, elipse(r * .60, r * .60, 8), N)
        o = E.malla(nom, V, F, mat)
        o.pass_index = idx


def ladera(mat, n=420):
    """hielo barrido por el viento, con la nieve amontonada a barlovento de lo que estorba"""
    import cv2
    x, z = np.meshgrid(np.linspace(-26, 22, n), np.linspace(-26, 46, int(n * 1.5)))
    r = np.random.default_rng(1953)
    def ru(cx, cz):
        g = r.random((int(72 / cz) + 6, int(48 / cx) + 6)).astype('f4')
        return cv2.remap(g, ((x + 26) / cx + 1).astype('f4'), ((z + 26) / cz + 1).astype('f4'), cv2.INTER_CUBIC) - .5
    y = suelo(x, z) + 1.1 * ru(16, 12) + .50 * ru(5, 3.2) + .22 * ru(1.6, 1.0) + .08 * ru(.5, .4)
    s = 1 - np.abs(2 * ru(5.5, 1.8))
    y += .45 * np.clip(s - .55, 0, 1) * 2                                                                         # sastrugi
    def bulto(cx, cz, a, h, est=1.0):
        return h * np.exp(-(((x - cx) / a) ** 2 + ((z - cz) / (a * est)) ** 2))
    y += bulto(RODILLA[0], RODILLA[2] - .1, 1.0, .55) + bulto(RODILLA[0] + .1, RODILLA[2] - 2.0, .9, .40, 1.5) + bulto(PIE[0], PIE[2] - .4, .9, .40) + bulto(1.3, 5.9, 1.8, .35) + bulto(1.1, 8.3, 1.0, .55, 1.5) + bulto(2.4, 9.3, 1.6, .75, .8)
    # la cuerda va por el aire: ha segado la nieve que tenía debajo
    A = PIE + EJE * AGARRE
    k = np.clip((z - A[2]) / BAJA[2], 0, None)
    yc = A[1] + k * BAJA[1]
    w = np.exp(-((x - A[0] - k * BAJA[0]) / .55) ** 2) * (z > A[2] - .6)
    y = np.where(w > .02, y - w * np.clip(y - (yc - .16 - .035 * k), 0, None), y)
    V = M(np.stack([x, y, z], -1).reshape(-1, 3))
    h, w = x.shape
    i, j = np.meshgrid(np.arange(h - 1), np.arange(w - 1), indexing='ij')
    k = (i * w + j).ravel()
    o = E.malla('nieve', V, np.stack([k, k + w, k + w + 1, k + 1], 1).tolist(), mat)
    o.pass_index = 6
    return o


def barba(cab, c, n=5200, largo=.030, color=(.10, .062, .036), seed=4):
    """barba de tres semanas, pelo a pelo"""
    p, r, nn = cab['p'], cab['r'], cab['n']
    x, y, z = np.abs(r[:, 0]), r[:, 1], r[:, 2]
    m = np.clip((5.40 + .55 * np.clip(x - .34, 0, 1) - y) / .10, 0, 1) * np.clip((y - 4.66) / .10, 0, 1) * (z > .42) * (x < .78)
    m = np.maximum(m, np.exp(-(((y - 5.265) / .035) ** 2 + (x / .23) ** 4)) * (z > 1.25) * .42)                   # bigote
    m *= 1 - np.exp(-((x / .215) ** 2 + ((y - 5.155) / .058) ** 2) ** 2) * (z > 1.2)                              # los labios, libres
    g = np.random.default_rng(seed)
    i = g.choice(len(p), n, p=m / m.sum())
    R = c.R['head']
    H = []
    for k in i:
        q = p[k] + g.normal(0, .010, 3)
        q = q - nn[k] * ((q - p[k]) @ nn[k])
        d = R @ np.array((np.sign(r[k, 0]) * .25, -1.0, .10)) + g.normal(0, .35, 3) + nn[k] * .55
        d /= np.linalg.norm(d)
        L = largo * g.uniform(.6, 1.5)
        H.append(M(np.array([q, q + d * L * .5 + nn[k] * L * .10, q + d * L + R @ np.array((0, -.012, 0))])))
    return _hebras('barba', H, .00020, _mat('barba', color, .5, brillo=.3)), m


def monta(W, H, sal, muestras=32, plano=None):
    c, s, tela = ropa()
    sc = E.nuevo(1)
    rng = np.random.default_rng(1953)
    ob = {}
    idx = lambda l, k: [setattr(o, 'pass_index', k) for o in l]
    # la cabeza: 26 años, tres semanas de barba, la sangre arriba
    cab = FI.cabeza_y_manos(c, E, ob, arr=.80, base=(.43, .235, .160), pelo=None, con_manos=False, negro_=(.085, .050, .028), ceja=2.0, arco=.10, ceno=.040, barba=.50, frio=.30, canas=0)
    ob['pelo'].append(barba(cab, c)[0])
    idx(ob['piel'] + ob['pelo'], 1)
    # parka
    o = ob['ropa'] = []
    lona = nevada(_mat('lona', (.090, .106, .134), .74, sheen=.25, tejido=420), .33, 60, .32)
    v, r, G = tela['parka']
    pk = E.malla('parka', v, G, lona, sub=2)
    pk.modifiers.new('g', 'SOLIDIFY').thickness = .003
    o.append(pk)
    vd = DM(v)
    cuello_alto(c, vd, r, G, o, lona, .62, .20, .06, .12, 2)
    VE.bufanda(c, o, _mat('bufanda', (.115, .120, .135), .95, sheen=.6, tejido=240), 2.0, .58, .15, 4, .62, (.76, .88))
    pan = nevada(_mat('pantalon', (.046, .048, .056), .92, sheen=.4, tejido=300), .37, 55, .34)
    v2, r2, G2 = tela['pantalon']
    pt = E.malla('pantalon', v2, G2, pan, sub=2)
    pt.modifiers.new('g', 'SOLIDIFY').thickness = .003
    o.append(pt)
    bo = nevada(_mat('bota', (.060, .038, .026), .55, tejido=160), .34, 60, .30)
    su = _mat('suela', (.018, .018, .020), .8)
    for l in 'LR':
        o += VE.bota(c, l, bo, su, .20, -6.6)
    # la capucha, puesta, con su ribete de piel helado
    def cap(q):
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        return ((z < np.where(y > 6.35, 1.12, np.where(y > 5.0, .74, .60))) & (y > np.where(z > .2, 4.70, 4.15))).all()
    rr, vv, GG = VE.de_cabeza(c, cap, lambda q: .30 + .16 * np.clip(.4 - q[:, 2], 0, 1) + .10 * np.clip(q[:, 1] - 6.0, 0, 1), 2, 8)
    nn = E.normales(vv, GG)
    fr = .030 * np.sin(6 * rr[:, 1] + 5 * rr[:, 2] + 1) + .022 * np.sin(11 * rr[:, 2] - 7 * rr[:, 1] + 2 * rr[:, 0]) + .016 * np.sin(17 * rr[:, 1] + 9 * rr[:, 0])
    vv = vv + nn * fr[:, None]
    k = E.malla('capucha', M(vv), GG, lona, sub=1)
    k.modifiers.new('g', 'SOLIDIFY').thickness = .010
    ob['capucha'] = [k]
    fh = c.R['head'] @ np.array((0, 0, 1))
    ib = VE.borde(vv, GG)
    k0 = next(i for i in range(len(ib)) if rr[ib[i], 2] < .1)                                                   # solo el marco de la cara, no el vuelo de atrás
    ib = [i for i in ib[k0:] + ib[:k0] if rr[i, 2] > .30 and rr[i, 1] > 4.95]
    VE.piel_de_borde(ob['capucha'], vv, GG, ib, fh, (.20, .15, .10), .32, 10000, .00024, 3, (-.30, -.05, -.35), (.60, .60, .60))
    # el gorro de lana que asoma debajo
    lan = tejer(_mat('gorro', (.060, .072, .100), .95, sheen=.7), 150, 1.0, .003)
    rg, vg, Gg = VE.de_cabeza(c, lambda q: (q[:, 1] > np.where(q[:, 2] > .85, 6.10, np.where(q[:, 2] > .45, 5.90, 5.45))).all(), .12, 2, 6)
    an = np.arctan2(rg[:, 0], rg[:, 2] - .35)
    vg = vg + E.normales(vg, Gg) * (.020 * np.abs(np.sin(an * 34)))[:, None]
    ig = E.suaviza(vg[VE.borde(vg, Gg)], [[i, (i + 1) % len(VE.borde(vg, Gg))] for i in range(len(VE.borde(vg, Gg)))], 20)
    Vh, Fh = barrido(ig, elipse(.052, .095, 12), np.tile(c.R['head'] @ Y, (len(ig), 1)), cierra=True)
    ob['capucha'].append(E.malla('vuelta', M(Vh), Fh, lan, sub=1))
    k = E.malla('gorro', M(vg), Gg, lan, sub=1)
    k.modifiers.new('g', 'SOLIDIFY').thickness = .005
    ob['capucha'].append(k)
    idx(o + ob['capucha'], 3)
    # manoplas de cuero con dedos, y el puño por encima de la manga
    gu = nevada(_mat('guante', (.082, .058, .042), .58, tejido=70), .31, 70, .30)
    r3, P3, G3 = s.corte(lambda q: brazo(q)[0].min() > 1.74 and es_brazo(q).all(), lambda q: .155 + .30 * np.clip(2.10 - brazo(q)[0], 0, .22) / .22, 2, 6, 'body', True, 6)
    q3 = P3[36]
    P3[36] = q3 + E.normales(q3, G3) * (.020 * np.sin(r3[:, 0] * 31 + 2 * np.sin(r3[:, 1] * 17)) * np.sin(r3[:, 2] * 23 + r3[:, 1] * 19) + .014 * np.sin(r3 @ np.array((47., 61., 29.))))[:, None]
    ob['guantes'] = [E.malla('guantes', M(P3[36]), G3, gu, sub=1)]
    ob['guantes'][0].modifiers.new('g', 'SOLIDIFY').thickness = .003
    idx(ob['guantes'], 4)
    # el piolet, clavado; la roca que lo aguanta; la nieve
    pi = ob['piolet'] = []
    VE.piolet(pi, M(CABEZA), M(-EJE * 10), .82, M(np.array((.10, 0, 1.0)) * 10))
    idx(pi, 5)
    ro = nevada(_mat('roca', (.060, .062, .072), .72, tejido=26), .36, 26, .42)
    for ce, me, sd in ROCA:
        roca(ro, ce, me, sd).pass_index = 7
    ladera(_mat('nieve', (.80, .84, .90), .75, sss=.15, tejido=55))
    # la cuerda: viene de la cintura, pasa por el puño, da vuelta al mango y se va, recta, hacia los otros cinco
    na = _mat('cuerda', (.640, .095, .026), .62, sheen=.2)
    m, e = puno(c, 'R')
    A = PIE + EJE * AGARRE
    lat = np.cross(EJE, BAJA)
    lat /= np.linalg.norm(lat)
    fre = np.cross(lat, EJE)
    llega = (m - A) / np.linalg.norm(m - A)
    a0 = np.arctan2(llega @ lat, llega @ fre)
    t = np.linspace(0, 1, 40)
    ra = .155 + .075
    # entra tangente por fuera del mango, da vuelta y media y sale tangente hacia abajo
    s0, s1 = a0 + np.pi / 2, np.pi / 2 + 2 * np.pi
    th = s0 + (s1 - s0) * t
    vuelta = A + ra * (np.cos(th)[:, None] * fre + np.sin(th)[:, None] * lat) + EJE * (.16 - .32 * t)[:, None]
    P = [m - e * .9 + np.array((.1, .5, -.6)), m - e * .45, m, m + e * .45]
    from scipy.interpolate import splprep, splev
    from mathutils import Vector
    Ap = E.arbol([(v, G)])
    ce, Rp = M(c.pos('spine05') + c.R['spine05'] @ np.array((0, .1, 0))), c.R['spine05']
    cin = []
    for g in np.radians(np.linspace(-62, -262, 26)):                                                             # de la cadera derecha, por la espalda, a la izquierda
        d = M(Rp @ np.array((np.sin(g), .10 * np.sin(g * 2), np.cos(g))) * 10)
        h = Ap.ray_cast(Vector(ce + d * .9), Vector(-d), 1.0)
        cin.append(DM(np.array(h[0]) + d * .008) if h[0] is not None else DM(ce + d * .17))
    cin = np.array(cin)
    tr = np.vstack([cin[::-1], P[0], P[2], P[3]])
    tk, _ = splprep(tr.T, s=.10, k=3)
    tr = np.array(splev(np.linspace(0, 1, 160), tk)).T
    sale = vuelta[-1] + np.linspace(0, 80, 160)[:, None] * BAJA
    cuerda('cuerda', M(np.vstack([tr, vuelta[2:], sale[1:]])), na, .0068)
    # nieve prendida en la barba y las cejas
    A_ = E.arbol([(M(vv), GG), (v, G), (M(vg), Gg)])
    cara = M(c.pos('head') + c.R['head'] @ np.array((0, .3, .8)))
    escarcha(ob['ropa'], A_, cara + (0, .03, .03), .18, 1500, .00050, rng, (-.3, -.4, .8), .05)
    r3_ = cab['r']
    zo = [q for q in cab['Q'] if r3_[q, 2].min() > .7 and ((np.abs(r3_[q, 1] - 5.94) < .05).all() or ((r3_[q, 1] < 5.32) & (r3_[q, 1] > 4.75)).all() and not ((np.abs(r3_[q, 0]) < .24) & (np.abs(r3_[q, 1] - 5.155) < .07)).any())]
    A2 = E.arbol([(M(cab['p'] + cab['n'] * .03), zo)])
    n0 = len(ob['ropa'])
    escarcha(ob['ropa'], A2, cara, .13, 620, .00034, rng, (0, -1, .2), -.3)
    idx(ob['ropa'][n0:], 1)
    # luz: tormenta. Un claro frío a la derecha, por delante, y la nieve que devuelve; detrás, casi nada
    E.luz(cara + (2.3, -1.9, 1.5), cara + (0, 0, -.3), 260, .7, (.92, .96, 1.0))
    E.luz(cara + (-1.9, 1.9, 1.6), cara + (0, 0, -.2), 150, .8, (.55, .70, 1.0))
    E.luz(cara + (.3, -2.0, -1.5), cara + (0, 0, -.2), 16, 1.8, (.70, .80, 1.0))
    E.ambiente((.30, .40, .60), .20)
    cam = camara(c)
    if plano:
        a = cara if plano == 'cara' else .5 * M(CABEZA + m)
        d = np.array(cam.location) - a
        E.mira(cam, a + d * .5, a)
        cam.data.lens = 125 if plano == 'cara' else 85
    g = dict(fuera2=M(A + BAJA * 14), cara=cara, ojo_d=M(c.pos('eye.R', True)), ojo_i=M(c.pos('eye.L', True)), boca=M(c.pos('oris04.L')), mano_d=M(m), mano_i=M(CABEZA), vuelta=M(A), fuera=M(A + BAJA * 6))
    np.savez(sal.replace('.exr', '.npz'), **FI.puntos_en_cuadro(sc, cam, g))
    pases(sal, W, H, muestras)


def pases(sal, W, H, muestras):
    """color con alfa e índice de objeto, en un EXR"""
    sc = bpy.context.scene
    sc.view_layers[0].use_pass_object_index = sc.view_layers[0].use_pass_z = True
    r = sc.render
    r.engine, sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 'CYCLES', muestras, True, 6
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent = W, H, 100, True
    im = r.image_settings
    if hasattr(im, 'media_type'):
        im.media_type = 'MULTI_LAYER_IMAGE'
    im.file_format, im.color_depth = 'OPEN_EXR_MULTILAYER', '16'
    sc.view_settings.view_transform = 'Standard'
    r.filepath = sal
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    if sys.argv[1] == 'arcilla':
        arcilla(os.path.abspath(sys.argv[2]), semilla=int(sys.argv[3]) if len(sys.argv) > 3 else None)
    elif sys.argv[1] == 'telas':
        ropa(sys.argv[2:] or ('parka', 'pantalon'))
    elif sys.argv[1] == 'render':
        W = int(sys.argv[2])
        monta(W, W * 9 // 16, os.path.abspath(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 32, sys.argv[5] if len(sys.argv) > 5 else None)
