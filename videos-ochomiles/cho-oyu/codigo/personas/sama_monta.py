"""sama_monta.py — viste, ilumina y retrata a los tres de sama.py."""
import os
import sys

from sama import *

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import mani as MA


# ------------------------------------------------------------------ la edad
def arrugas(V, e, fuerza=1.0, seed=1):
    """surcos de una cara vieja, en la cabeza en reposo. → (metros hacia fuera, oscuro 0..1)"""
    r = np.random.default_rng(seed)
    x, y, z = V[:, 0], V[:, 1] - e[1], V[:, 2] - e[2]
    ax, s = np.abs(x), np.sign(x)
    cara = (z > -.045) & (y > -.125) & (y < .10)
    d, o = np.zeros(len(V)), np.zeros(len(V))

    def surco(dist, ancho, hondo, m=1.0):
        nonlocal d, o
        g = np.exp(-(dist / ancho) ** 2) * m
        b = np.exp(-((np.abs(dist) - 2.0 * ancho) / (1.3 * ancho)) ** 2) * m
        d = d - hondo * g + .35 * hondo * b
        o = np.maximum(o, np.clip(hondo / .0016, 0, 1) * g)

    def linea(px, py, ancho, hondo, lado=0):
        """surco a lo largo de una polilínea en (|x|, y)"""
        P = np.c_[px, py]
        q = np.c_[ax if lado == 0 else x, y]
        me, tt = np.full(len(V), 9.0), np.zeros(len(V))
        n = len(P) - 1
        for i in range(n):
            a, b = P[i], P[i + 1]
            t = np.clip(((q - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
            l = np.linalg.norm(q - a - t[:, None] * (b - a), axis=1)
            k = l < me
            me[k], tt[k] = l[k], (i + t[k]) / n
        surco(me, ancho, hondo, np.sin(np.pi * np.clip(.08 + .86 * tt, 0, 1)) ** .6 * cara * (z > -.03))
    # frente
    for k in range(5):
        yk = .043 + .0085 * k + .0022 * np.sin(38 * x + 1.7 * k + r.random() * 6) + .0011 * np.sin(95 * x + r.random() * 6) + 1.2 * x * x
        surco(y - yk, .00125, .00115 * fuerza * (1 - .1 * k), np.clip((.056 - ax) / .018, 0, 1) * (z > -.02) * (.55 + .45 * np.sin(24 * x + 2 * k + r.random() * 6)))
    # entrecejo
    linea([.0065, .0055, .0075], [.018, .028, .038], .0012, .0013 * fuerza)
    # patas de gallo
    for k, a in enumerate((-38, -16, 4, 24, 44)):
        a = np.radians(a + r.normal(0, 4))
        l = r.uniform(.016, .026)
        linea([.0505, .0505 + l * np.cos(a)], [.001 + .0025 * (k - 2), .001 + .0025 * (k - 2) + l * np.sin(a)], .0010, .0012 * fuerza)
    # bolsas de los ojos, dos arcos
    linea([.014, .022, .032, .043], [-.0115, -.0175, -.0185, -.0125], .0014, .0011 * fuerza)
    linea([.017, .026, .037, .049], [-.017, -.0245, -.0255, -.018], .0014, .0009 * fuerza)
    # del ala de la nariz a la comisura, y de la comisura a la barbilla
    linea([.0175, .025, .0315, .0355], [-.031, -.041, -.053, -.068], .0021, .0024 * fuerza)
    linea([.0275, .0300, .0290], [-.066, -.077, -.089], .0017, .0015 * fuerza)
    # mejilla hundida y sus pliegues
    d = d - .0030 * fuerza * np.exp(-((ax - .050) / .013) ** 2 - ((y + .052) / .018) ** 2) * cara
    linea([.044, .049, .050], [-.036, -.052, -.070], .0015, .0010 * fuerza)
    linea([.052, .057, .057], [-.034, -.050, -.066], .0014, .0008 * fuerza)
    # labio de arriba, rayitas verticales
    for k in range(4):
        linea([.004 + .0065 * k] * 2, [-.0545, -.0475], .0007, .0006 * fuerza)
    d += .0004 * fuerza * np.sin(260 * x + 3 * np.sin(170 * y)) * np.sin(240 * y + 3 * np.sin(190 * x)) * cara
    return d, np.clip(o, 0, 1)


def tez(c, tono, zona_cara, fuerza, seed, rapado=None, frio=.5, hombro=False):
    """la piel, con cara de malla fina para que las arrugas sean de verdad"""
    base, sangre, sombra = (np.array(q) for q in PIEL[tono])
    e = ojo_ref(c)
    cu = c.cab['neck01'][1]
    # manos y brazos, con la función común
    bra = c.W[:, [c.ib[b] for b in c.orden if b.startswith(('lowerarm', 'upperarm', 'wrist', 'finger', 'metacarpal') + (('shoulder', 'clavicle') if hombro else ()))]].sum(1) > (.12 if hombro else .5)
    piel(c, tono, lambda V: bra, frio=.6, unas=True)
    ve = c.V[:, 1] > cu - .10
    idx, F = recorta(c.V, [f for f in c.G['body'] if all(ve[i] for i in f)], np.zeros(len(c.V), bool))
    V, F, W, _ = subdivide(c.V[idx], F, c.W[idx], np.zeros((len(idx), 1)), 2)
    V0 = V.copy()
    d, o = arrugas(V, e, fuerza, seed)
    V = V + d[:, None] * normales(V, F)
    C = np.tile(base, (len(V), 1))
    mez = lambda col, k: C.__setitem__(slice(None), C + (np.array(col) - C) * np.clip(k, 0, 1)[:, None])
    x, y, z = np.abs(V0[:, 0]), V0[:, 1] - e[1], V0[:, 2] - e[2]
    g = lambda p, s: np.exp(-(((np.c_[x, y, z] - p) / s) ** 2).sum(1))
    ex = e[0] - .031
    mez(sangre, (.25 + .5 * frio) * (g((0, -.036, .050), (.014, .014, .022)) + 1.1 * g((.046 + ex, -.027, .012), (.022, .018, .03)) + .8 * g((.086, -.010, -.075), (.012, .03, .03))))
    mez(sombra, .50 * g((.031 + ex, .0105, .018), (.021, .0045, .02)) + .32 * g((.030 + ex, -.010, .015), (.018, .007, .02)))
    mez(sangre * (.62, .55, .62), .62 * g((0, -.0605, .038), (.021, .0060, .016)))
    n = MA.ruido(V0[:, 0] + V0[:, 2] * .6 + 3, V0[:, 1] - V0[:, 2] * .5 + 3, 30, seed + 5, 3)
    m2 = MA.ruido(V0[:, 0] + V0[:, 2] * .6 + 3, V0[:, 1] - V0[:, 2] * .5 + 3, 150, seed + 6, 2)
    C *= (.86 + .28 * n)[:, None]                                          # sol de toda una vida: manchas
    mez(sombra, .55 * np.clip((m2 - .72) / .1, 0, 1) * (y > -.09) * fuerza)
    mez(sombra, .55 * o)
    if rapado is not None:                                                  # la cabeza rapada: sombra de canas
        q = cuero_(c, V0)
        mez(rapado, .62 * q * (.7 + .6 * m2))
    ob = nueva('cara', bl(c.piel(V=V, W=W)), F)
    K.colorea(ob, np.clip(C, 0, 1))
    K.pon(ob, K.material('cara', rug=.56, atributo='tono', sss=.22, brillo=.32, relieve=((900, .0004), (300, .0007)), tinte=.06), 1, 0)
    return V, F, W


def cuero_(c, V):
    e = ojo_ref(c)
    zz, yy = (-.30, -.150, -.115, -.085, -.055, -.030, 0., .04), (-.055, -.050, -.012, .022, .046, .066, .084, .090)
    return K.ss(-.008, .010, V[:, 1] - e[1] - np.interp(V[:, 2] - e[2], zz, yy)) * (V[:, 1] > e[1] - .07) * (np.hypot(V[:, 0], V[:, 2] - .045) < .2)


# ------------------------------------------------------------------ prendas
def prenda(nom, mat, idx, grueso=.004, tono=None, sub=1, talle=None):
    """→ objeto; tono(R, P) da el color de cada punto"""
    d = np.load(TELA % nom, allow_pickle=True)
    P, F, R = d['P'], [list(map(int, f)) for f in d['F']], d['R']
    P = alisa_borde(P, F, 24)
    if talle is not None:                                                   # la faja aprieta: la tela entra en la cintura y se abre por debajo
        (ex, ez), y0, k = talle
        g = k * np.exp(-((P[:, 2] - y0) / .075) ** 2) * ((np.abs(R[:, 0]) < .185) if 'cuerpo' in nom else 1)
        P = P.copy()
        P[:, 0] += (ex - P[:, 0]) * g
        P[:, 1] += (-ez - P[:, 1]) * g
    o = nueva('prenda', P, F)
    if tono is not None:
        K.colorea(o, tono(R, deblender(P)))
    o.modifiers.new('g', 'SOLIDIFY').thickness = grueso
    K.pon(o, mat, idx, sub)
    return o, deblender(P), F, R


LANA = lambda nom, col=(.5, .5, .5), **k: K.material(nom, col, .95, brillo=.06, relieve=((420, .0012), (120, .0022), (28, .0045)), tinte=k.pop('tinte', .26), pelusa=k.pop('pelusa', .35), **k)


def borde_de(P, F, cual=0):
    q = bordes(F)[cual]
    N = normales(P, F)
    return P[q], N[q]


def ciñe(P, N, n=7):
    k = np.ones(n) / n
    f = lambda A: np.stack([np.convolve(np.r_[[A[0, i]] * (n // 2), A[:, i], [A[-1, i]] * (n // 2)], k, 'valid') for i in range(3)], 1)
    return f(P), f(N)


def solapa(P, F, c, G, ho, pts, mat, ancho, alto, idx=6):
    """una banda que cruza el pecho: pts en (x, y) desde los hombros"""
    q = suaviza([(a, b, 0) for a, b in pts], 14)
    A, B = sobre(P, F, [ho + G @ np.array((x, y, .0)) for x, y, _ in q], G @ np.array((0, 0, -1.0)), .6)
    A, B = ciñe(*ciñe(A, B))
    V, Q = ribete(A + B * .002, B, ancho, alto)
    return K.pon(nueva('solapa', bl(V), Q), mat, idx, 1), A, B


def tronco(P, F, R):
    """solo las caras del tronco: para que la faja no se enrolle también en las mangas"""
    k = np.abs(R[:, 0]) < .185
    return P, [f for f in F if all(k[i] for i in f)]


def faja(c, P0, F0, y, alto, m, idx=7, vueltas=4, hol=.006, seed=1):
    """una faja de lana enrollada a la cintura"""
    ce = np.array((c.punto('spine05')[0], 0, c.punto('spine05')[2]))
    r = np.random.default_rng(seed)
    pa = []
    for k in range(vueltas):
        th = np.linspace(0, 2 * np.pi, 121)
        yk = y + alto * (k / max(1, vueltas - 1) - .5) + .010 * np.sin(th + r.random() * 6) + .004 * np.sin(3 * th + r.random() * 6)
        A, B = [], []
        for t, yy in zip(th, yk):
            u = np.array((np.sin(t), 0, np.cos(t)))
            a, b = sobre_rapido(P0, F0, ce + (0, yy, 0) + u * .9, -u)
            A.append(a), B.append(u)
        A, B = ciñe(np.array(A), np.array(B), 9)
        A[-1], B[-1] = A[0], B[0]
        V, Q = ribete(A + B * (hol + .003 * r.random()), B, alto / vueltas * 1.75, .010)
        pa.append((V, Q))
    V, Q = K.une(pa)
    return K.pon(nueva('faja', bl(V), Q), m, idx, 1)


_ARB = {}


def sobre_rapido(P, F, desde, d):
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    k = (id(P), len(F))
    if k not in _ARB:
        _ARB[k] = BVHTree.FromPolygons([Vector(q) for q in P], [list(map(int, f)) for f in F])
    h = _ARB[k].ray_cast(Vector(desde), Vector(d))
    if h[0] is None:
        return desde + np.asarray(d) * .72, -np.asarray(d)
    return np.array(h[0]), -np.asarray(d)


# ------------------------------------------------------------------ cada uno
def lama(c, p, r, q='lama'):
    G = rot(Y, QUIEN[q]['giro'])
    malla = tez(c, 'nepali', None, 1.15, 4, rapado=(.20, .175, .16), frio=.45, hombro=True)
    cejas(c, malla, (.32, .30, .28), .0034, 1.5e6)
    ojos(c, np.array(CAM['ojo']) + (0, .02, 0) if q == 'lama' else None, iris=(.045, .026, .017), blanco=(.36, .30, .26))
    # chaleco: granate con el canto dorado
    prenda(f'{q}_cuerpo', LANA('chaleco', (.20, .022, .020), tinte=.2), 2, .004)
    prenda(f'{q}_falda', LANA('falda', (.135, .017, .022)), 2, .005)
    o, P, F, R = prenda(f'{q}_manto', LANA('manto', (.225, .026, .028), tinte=.24, pelusa=.5), 3, .006)
    # el mala: ciento ocho cuentas que cuelgan de la mano izquierda
    a = .5 * (c.punto('finger2-2.L') + c.punto('finger3-2.L'))
    b = c.punto('finger1-2.L')
    ma = K.material('mala', (.23, .085, .035), .42, brillo=.45, tinte=.35)
    top = .55 * a + .45 * b + G @ np.array((0, .004, .016))
    t = np.linspace(0, 1, 40)
    lazo = [top + G @ np.array((.012, .004, .012)), top + G @ np.array((.026, -.06, .030)), top + G @ np.array((.030, -.150, .034)), top + G @ np.array((.004, -.205, .036)), top + G @ np.array((-.024, -.150, .034)), top + G @ np.array((-.020, -.06, .030)), top + G @ np.array((-.008, .004, .012))]
    cuentas(suaviza(lazo, 14), .0050, ma, 5)
    x = lazo[3]
    V, Q = K.tubo(suaviza([x, x - (0, .012, 0), x - (0, .030, 0)], 5), [.0035] * 5 + [.006] * 5 + [.004], 10)
    K.pon(nueva('borla', bl(V), Q), K.material('borla', (.55, .33, .05), .8), 5)
    # y otro, al cuello, medio oculto
    return P, F


def mujer(c, p, r):
    G = rot(Y, QUIEN['mujer']['giro'])
    ho = .5 * (c.punto('upperarm01.L') + c.punto('upperarm01.R'))
    malla = tez(c, 'nepali', None, .55, 9, frio=.75)
    cejas(c, malla, (.025, .016, .012), .0028, 1.8e6)
    ojos(c, np.array(CAM['ojo']) + (-.1, .0, 0), iris=(.05, .028, .018))
    cu = c.cab['neck01'][1]
    blusa, chuba = np.array((.40, .080, .060)), np.array((.060, .052, .060))

    def tono(R, P):
        q = (P - ho) @ G
        x, y = q[:, 0], q[:, 1]
        # cruzada: la solapa izquierda monta sobre la derecha
        dentro = (q[:, 2] > 0) & (y > -.19) & (np.abs(x - .012) < .085 * np.clip((y + .19) / .19, 0, 2) ** .85)
        bra = np.abs(R[:, 0]) > .40
        C = np.where((dentro | bra)[:, None], blusa, chuba)
        return C
    tl = (c.punto('spine05')[[0, 2]], c.punto('spine05')[1] + .040, .17)
    _, P, F, R = prenda('mujer_cuerpo', LANA('chuba', atributo='tono'), 2, .005, tono, talle=tl)
    _, Pf, Ff, Rf = prenda('mujer_falda', LANA('falda_m', tuple(chuba)), 2, .006, talle=tl)
    or_ = LANA('orillo', (.26, .055, .045), tinte=.15)
    solapa(P, F, c, G, ho, [(.098, .062), (.080, -.01), (.040, -.115), (-.020, -.200), (-.075, -.262)], or_, .026, .006)
    solapa(P, F, c, G, ho, [(-.088, .062), (-.070, -.01), (-.035, -.100), (.000, -.165)], or_, .026, .005)
    # el delantal: listas tejidas a mano, tres paños que no casan
    r_ = np.random.default_rng(5)
    pal = [np.array(q) for q in ((.42, .055, .045), (.60, .36, .06), (.045, .085, .19), (.62, .56, .44), (.05, .17, .11), (.30, .03, .10), (.16, .10, .08), (.62, .20, .05))]
    ce = np.array((c.punto('root')[0], 0, c.punto('root')[2]))
    y1, y0 = c.punto('spine05')[1] + .05, .36
    for pa in range(3):
        tr = r_.integers(0, 8, 90)
        an = r_.choice((.008, .012, .018, .026), 90)
        ed = np.cumsum(an)
        ths, ys = np.linspace(-.62 + .41 * pa, -.62 + .41 * (pa + 1) + .012, 34), np.linspace(y0, y1, 150)
        A = []
        for y in ys:
            for t in ths:
                u = G @ np.array((np.sin(t), 0, np.cos(t)))
                a, _ = sobre_rapido(Pf, Ff, ce + (0, min(y, c.punto('spine05')[1] + .045), 0) + u * .9, -u)
                A.append((a[0], y, a[2]) + u * (.011 + .001 * pa))
        A = np.array(A)
        Q = [[i * 34 + j, i * 34 + j + 1, (i + 1) * 34 + j + 1, (i + 1) * 34 + j] for i in range(149) for j in range(33)]
        A = alisa(A, Q, 6)
        o = nueva('delantal', bl(A), Q)
        yy = np.repeat(ys, 34)
        C = np.array([pal[tr[min(89, np.searchsorted(ed, (y1 - v)))]] for v in yy])
        K.colorea(o, C * .80)
        o.modifiers.new('g', 'SOLIDIFY').thickness = .005
        K.pon(o, LANA(f'pangden{pa}', atributo='tono', tinte=.18), 8, 0)
    faja(c, *tronco(P, F, R), c.punto('spine05')[1] + .040, .085, LANA('faja', (.36, .12, .09), tinte=.2), vueltas=5, hol=.013)
    # turquesas y coral
    Vp = c.piel(V=malla[0], W=malla[2])
    ba = ho + G @ np.array((0, .050, .035))
    for ra, ca, rr, col, s in ((.078, .070, .0062, (.055, .30, .29), 1), (.090, .125, .0078, (.50, .055, .030), 2)):
        t = np.linspace(-np.pi * .62, np.pi * .62, 120)
        q = np.c_[ra * np.sin(t), .028 - ca * np.clip(np.cos(t), 0, 1) ** 1.3, .012 + ra * .80 * np.cos(t)] @ G.T + ba
        z = np.array([sobre_rapido(P, F, x + G @ np.array((0, 0, .5)), G @ np.array((0, 0, -1.0)))[0] for x in q])
        ade = ((z - q) @ (G @ Z)) > -.03
        q[ade] = z[ade] + G @ np.array((0, 0, rr * .9))
        q, _ = ciñe(q, q, 9)
        cuentas(q, rr, K.material(f'cuenta{s}', col, .35, brillo=.5, tinte=.35), 5)
    # el pañuelo a la cabeza y las trenzas que asoman
    pe = K.material('trenza', (.030, .021, .018), .45, brillo=.5, relieve=((260, .0018), (90, .003)), tinte=.35)
    casquete(c, pe, 3, baja=-.30, frente=.74, holgura=.0055, pliegue=.0010, canal=.0014, nuca=.40)
    lim = lambda az: -.56 - .22 * max(0, -np.cos(az)) + 1.02 * max(0, np.cos(az)) ** 2.4
    casquete(c, LANA('panuelo', (.33, .050, .042), tinte=.22), 4, baja=-.56, frente=1.02, cerca=2.4, holgura=.013, pliegue=.0036, nuca=.22,
             bulto=lambda az, el: .009 * np.exp(-((el - lim(az) - .05) / .06) ** 2) + .012 * np.exp(-((el - 1.2) / .5) ** 2) + .0035 * np.sin(26 * (el - lim(az)) + 2 * np.sin(3 * az)) * K.ss(.9, .2, el - lim(az)))
    # las puntas del pañuelo, anudadas atrás, caen sobre el hombro
    for sg, la in ((1, .20), (.6, .27)):
        q = suaviza(en_cabeza(c, [(.055 * sg, -.055, -.105), (.088 * sg, -.095, -.075), (.100 * sg, -.150, -.020), (.095 * sg, -.150 - la * .5, .055), (.080 * sg, -.150 - la, .070)]), 12)
        N_ = np.tile(G @ np.array((.35 * sg, .1, 1.0)), (len(q), 1))
        q = pega(c, P, F, None, q, .012, 6)
        V, Q = ribete(q, N_ / np.linalg.norm(N_[0]), .050, .010)
        K.pon(nueva('punta', bl(V), Q), LANA('panuelo2', (.33, .050, .042), tinte=.22), 4, 1)
    return P, F


def viejo(c, p, r):
    G = rot(Y, QUIEN['viejo']['giro'])
    ho = .5 * (c.punto('upperarm01.L') + c.punto('upperarm01.R'))
    malla = tez(c, 'nepali', None, 1.25, 21, frio=.7)
    e = ojo_ref(c)
    cejas(c, malla, (.20, .185, .17), .0040, 1.7e6, .0095)
    ojos(c, np.array(CAM['ojo']) + (.1, .0, 0), iris=(.05, .030, .02), blanco=(.33, .27, .23))
    # barba rala, blanca
    mb = lambda V: K.barba(V - (e - np.array((.031, .8115, .120))) * (0, 1, 1))
    K.pelo('barba', c, malla, lambda V: mb(V) * np.where(np.abs(V[:, 0]) < .028, .90, 0) * np.where(V[:, 1] < e[1] - .058, 1.0, .55), 2.6e5, .046, lambda v: np.c_[v[:, 0] * 1.2 - np.sign(v[:, 0]) * .02, np.full(len(v), -1.0), np.full(len(v), .16)], .00012, (.36, .335, .31), 4, .16)
    sayal, camisa = np.array((.170, .118, .078)), np.array((.40, .36, .29))

    def tono(R, P):
        q = (P - ho) @ G
        x, y = q[:, 0], q[:, 1]
        dentro = (q[:, 2] > 0) & (y > -.21) & (np.abs(x - .012) < .085 * np.clip((y + .21) / .20, 0, 2) ** .85)
        return np.where(dentro[:, None], camisa, sayal)
    tl = (c.punto('spine05')[[0, 2]], c.punto('spine05')[1] + .030, .17)
    _, P, F, R = prenda('viejo_cuerpo', LANA('sayal', atributo='tono', tinte=.32), 2, .006, tono, talle=tl)
    prenda('viejo_falda', LANA('falda_v', tuple(sayal * .92), tinte=.32), 2, .007, talle=tl)
    bo = K.material('borrego', (.42, .36, .27), 1.0, brillo=.03, relieve=((520, .0030), (170, .0085), (60, .0080)), tinte=.35, pelusa=.7)
    solapa(P, F, c, G, ho, [(.104, .066), (.088, -.01), (.045, -.120), (-.020, -.215), (-.085, -.285)], bo, .058, .018)
    solapa(P, F, c, G, ho, [(-.098, .066), (-.080, -.01), (-.045, -.100), (-.005, -.175)], bo, .055, .015)
    faja(c, *tronco(P, F, R), c.punto('spine05')[1] + .030, .100, LANA('faja_v', (.24, .045, .035), tinte=.25), vueltas=5, hol=.013, seed=3)
    # el gorro: fieltro y piel vuelta
    casquete(c, K.material('pelo_v', (.16, .15, .14), .7, relieve=((300, .002),), tinte=.4), 3, baja=-.26, frente=.74, holgura=.004, canal=.0012, nuca=.40)
    casquete(c, LANA('fieltro', (.150, .055, .035), tinte=.25), 4, baja=.10, frente=.46, holgura=.022, pliegue=.0040, nuca=.05, bulto=lambda az, el: .030 * np.exp(-((el - 1.30) / .55) ** 2))
    rz = RNG(6).random((4, 3)) * 6.28
    lana_ = lambda az, el: .0040 * (np.sin(41 * az + 9 * np.sin(17 * el) + rz[0, 0]) * np.sin(33 * el + 5 * np.sin(13 * az)) + .8 * np.sin(23 * az + 31 * el + rz[1, 0]) + .6 * np.sin(67 * az - 29 * el))
    ala = lambda az, el: el - (-.44 - .02 * max(0, -np.cos(az)) + .92 * max(0, np.cos(az)) ** 2.2)
    casquete(c, bo, 4, baja=-.44, frente=.92, cerca=2.2, holgura=.014, pliegue=.0010, nuca=.02, bulto=lambda az, el: .034 * np.exp(-((ala(az, el) - .17) / .19) ** 4) + lana_(az, el) - .034 * K.ss(.36, .50, ala(az, el)), grueso=.004)
    # el bastón, entre las dos manos
    a = np.mean([c.punto(f'finger{k}-2.R') for k in (2, 3, 4)] + [c.punto('metacarpal2.R', True)], 0)
    b = np.mean([c.punto(f'finger{k}-2.L') for k in (2, 3, 4)] + [c.punto('metacarpal2.L', True)], 0)
    d = (b - a) / np.linalg.norm(b - a)
    t = np.linspace(-1.05, .52, 60)
    q = .5 * (a + b) + t[:, None] * d + np.c_[.006 * np.sin(7 * t), 0 * t, .006 * np.sin(5 * t + 1)]
    V, Q = K.tubo(q, .0145 * (1 + .10 * np.sin(23 * t) + .06 * np.sin(51 * t)), 14)
    K.pon(nueva('baston', bl(V), Q), K.material('madera', (.20, .125, .075), .7, brillo=.25, relieve=((70, .003), (260, .001)), tinte=.45), 5, 1)
    return P, F


def anda(c, p, r):
    x = lama(c, p, r, 'anda')
    # un bastón fino en la derecha
    a = np.mean([c.punto(f'finger{k}-2.R') for k in (2, 3, 4)], 0)
    t = np.linspace(0, 1, 30)[:, None]
    q = np.array((a[0] - .03, 0.0, a[2] - .06)) * (1 - t) + (a + (a - np.array((a[0] - .03, 0.0, a[2] - .06))) * .34) * t
    V, Q = K.tubo(q, .012, 10)
    K.pon(nueva('baston', bl(V), Q), K.material('madera', (.16, .10, .065), .7), 5)
    for l in 'LR':                                                              # botas de fieltro
        f, d = c.punto(f'foot.{l}'), c.Rg[f'foot.{l}'] @ (c.col[f'foot.{l}'] - c.cab[f'foot.{l}'])
        q = suaviza([f + (0, .22, 0), f + (0, .10, 0), f + (0, .01, 0) + .3 * d, f + d * 1.0, f + d * 1.5], 8)
        V, Q = K.tubo(q, np.interp(np.linspace(0, 1, len(q)), [0, .4, .7, 1], [.062, .055, .048, .025]), 14)
        K.pon(nueva('bota', bl(V), Q), LANA('bota', (.10, .06, .05)), 5, 1)
    return x


HACE = dict(lama=lama, mujer=mujer, viejo=viejo, anda=anda)
# los que esperan detrás, en la niebla: (quién, x, fondo, giro, tamaño, espejo)
VECINOS = [('mujer', -1.62, 3.3, 14, .97, 1), ('viejo', -1.02, 4.4, 6, .98, -1), ('mujer', -.42, 5.4, -4, 1.0, -1), ('viejo', .34, 4.2, -5, .95, 1), ('mujer', -2.35, 5.0, 16, 1.03, 1), ('viejo', -1.75, 6.6, 9, 1.0, -1), ('mujer', .12, 7.4, 0, .92, 1), ('viejo', -.62, 8.6, 2, 1.0, 1)]


def repite(obs, q, x, y, gi, tam, esp):
    """copia una figura ya vestida (las mallas se comparten)"""
    import mathutils
    e = QUIEN[q]
    c0 = mathutils.Matrix.Translation((-e['sitio'][0], e['sitio'][1], 0))
    M = mathutils.Matrix.Translation((x, y, 0)) @ mathutils.Matrix.Rotation(np.radians(gi), 4, 'Z') @ mathutils.Matrix.Diagonal((tam * esp, tam, tam, 1)) @ c0
    for o in obs:
        if o.name.startswith(('baston', 'barba', 'cejas')):
            continue
        k = o.copy()
        k.matrix_world = M @ o.matrix_world
        k.pass_index = 30
        bpy.context.scene.collection.objects.link(k)


def monta(W, H, ruta, muestras, extra=()):
    extra = list(extra)
    if 'muro' in extra or 'anda' in extra:
        sc = vacia()
        if 'muro' in extra:
            MA.escena(30, -1.0, False)
            for o in sc.objects:
                o.pass_index = 21 if o.data.name.startswith('suelo') else 20
    else:
        sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.60, .66, .78, 1), .40                    # la niebla, que da luz por todos lados
    quien = [q for q in extra if q in QUIEN] or ['lama', 'mujer', 'viejo']
    cs, obs = {}, {}
    for q in quien:
        c = Cuerpo(formas(q))
        p, r = pose(c, q)
        antes = set(sc.objects)
        HACE[q](c, p, r)
        cs[q], obs[q] = c, [o for o in sc.objects if o not in antes]
    if 'muro' in extra:
        for v in VECINOS:
            repite(obs[v[0]], *v)
    if 'anda' in extra:                                                        # la cámara y la luz del paisaje, para que encaje en él
        MA.camara(W, H)
        area((-9, 7, 1), (-.4, 1, -13), 4, 1500, (1.0, .84, .62))
        pases(ruta, muestras)
        return
    # la primera claridad, baja y por la izquierda; y detrás, la niebla encendida que recorta las siluetas
    area((-3.6, 2.5, 2.2), (0, 1.25, 0), .9, 330, (1.0, .80, .55))
    area((2.6, 2.6, -2.6), (0, 1.3, 0), 1.8, 170, (.72, .82, 1.0))
    area((-2.6, 2.8, -2.8), (-.3, 1.3, 0), 1.8, 150, (.85, .88, 1.0))
    cam = dict(CAM)
    for k, q in enumerate(('lama', 'mujer', 'viejo')):
        if f'cara{k}' in extra:
            h = cs[q].punto('head') + (0, .055, .03)
            cam = dict(ojo=h + (np.array(CAM['ojo']) - h) * .42, mira=h, foco=95)
    if 'manos' in extra:
        h = cs['lama'].punto('finger3-1.R')
        cam = dict(ojo=h + (np.array(CAM['ojo']) - h) * .42, mira=h, foco=80)
    camara(**cam, W=W, H=H)
    pases(ruta, muestras)
