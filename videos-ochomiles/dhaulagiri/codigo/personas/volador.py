"""volador.py — la mosca de la mesa y el «Yeti», vistos desde arriba y del mismo tamaño en pantalla.

    python volador.py toma mosca p0,f0,f1,v0,v1 [muestras]
    python volador.py toma yeti a0,a1,a2 [muestras]         → salida/vo_<quién>_<k>.exr / .npz

Mosca: largo 1 (del hocico a la punta del abdomen), mirando hacia +x. Avión: 1 = 10,2 m. En la mesa y en el glaciar: x a la derecha, y abajo.
Los colores del avión son una interpretación: la web cuenta su historia, no su pintura.
"""
import os
import sys
import time

sys.path.insert(0, '..')
from lodge import *
from montanero import exporta, marco

SA = os.path.abspath('../../salida') + '/'
E = lambda x, y, z=0.0: np.array((x, z, y), float)                                  # (x, y en pantalla, alto) → mundo del cuerpo
PXU = 560.0                                                                         # píxeles por unidad en estas tomas
ALTO_V = 9.0


def elipsoide(ce, ra, n=(40, 64), g=0.0, inc=0.0):
    """g: giro en el plano; inc: lo que sube la punta delantera"""
    a, b = np.meshgrid(np.linspace(0, np.pi, n[0]), np.arange(n[1]) / n[1] * 2 * np.pi, indexing='ij')
    q = np.stack([np.cos(a) * ra[0], np.sin(a) * np.cos(b) * ra[1], np.sin(a) * np.sin(b) * ra[2]], -1).reshape(-1, 3)
    c1, s1 = np.cos(np.radians(inc)), np.sin(np.radians(inc))
    q = np.c_[q[:, 0] * c1 - q[:, 2] * s1, q[:, 1], q[:, 0] * s1 + q[:, 2] * c1]
    c2, s2 = np.cos(np.radians(g)), np.sin(np.radians(g))
    q = np.c_[q[:, 0] * c2 - q[:, 1] * s2, q[:, 0] * s2 + q[:, 1] * c2, q[:, 2]] + ce
    N = n[1]
    F = [[i * N + j, (i + 1) * N + j, (i + 1) * N + (j + 1) % N, i * N + (j + 1) % N] for i in range(n[0] - 1) for j in range(N)]
    return q, F


def pieza(nom, V, F, m, idx, tono=None, sub=0, liso=True):
    V = np.asarray(V)
    o = nueva(nom, bl(np.stack([V[:, 0], V[:, 2], V[:, 1]], -1)), F, liso)
    if tono is not None:
        K.colorea(o, tono)
    return K.pon(o, m, idx, sub)


def curva(P, n=14):
    from scipy.interpolate import make_interp_spline
    P = np.asarray(P, float)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return make_interp_spline(t / t[-1], P, min(3, len(P) - 1))(np.linspace(0, 1, n))


# ---------------------------------------------------------------- la mosca
#          patas: (cadera, rodilla, tobillo, punta), en la derecha del cuadro de abajo (y > 0); la izquierda es su espejo
PATAS = [((.25, .085, -.07), (.40, .25, .04), (.52, .215, -.13), (.63, .19, -.165)),
         ((.12, .12, -.08), (.12, .36, .05), (.03, .52, -.12), (-.05, .60, -.165)),
         ((.01, .10, -.08), (-.13, .33, .07), (-.40, .42, -.11), (-.53, .47, -.165))]
FROTA = {'f0': ((.42, .16, .05), (.60, .045, .02), (.71, -.004, .05)), 'f1': ((.43, .17, .04), (.565, .040, .06), (.66, -.004, -.01))}


def ala(s, abre, alza=0.0, g=0.0):
    """contorno y nervios del ala; abre: ángulo en el plano, 0 = plegada hacia atrás, 90 = extendida"""
    bo = np.array([(0, 0), (.06, -.030), (.18, -.052), (.36, -.066), (.55, -.066), (.70, -.045), (.79, .000), (.80, .045), (.74, .110), (.60, .180), (.44, .222), (.28, .232), (.15, .200), (.07, .130), (.02, .060), (0, 0)])
    from scipy.interpolate import CubicSpline
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(bo, axis=0).T))]
    b = CubicSpline(t, bo, bc_type='periodic')(np.linspace(0, t[-1], 121)[:-1])
    ner = [[(0, 0), (.06, -.027), (.18, -.047), (.36, -.060), (.55, -.060), (.70, -.040), (.79, .002)], [(.03, -.005), (.20, -.020), (.40, -.030), (.60, -.030), (.755, -.014)], [(.03, .0), (.18, .004), (.38, .012), (.56, .014), (.70, -.008), (.752, -.018)],
           [(.03, .012), (.16, .040), (.34, .070), (.52, .090), (.66, .104)], [(.34, .070), (.35, .012)], [(.52, .090), (.56, .150), (.60, .178)], [(.03, .018), (.13, .072), (.27, .128), (.44, .166), (.52, .20)], [(.27, .128), (.30, .062)]]
    def lleva(q):
        q = np.asarray(q, float)
        a = np.radians(180 - (13 + abre))
        x, y = q[:, 0], q[:, 1]                                                                  # y > 0: hacia el cuerpo con el ala plegada
        X_ = x * np.cos(a) + y * np.sin(a) * -1 * -1
        Y_ = x * np.sin(a) - y * np.cos(a) * -1
        X_ = x * np.cos(a) - (-y) * np.sin(a) * -1
        # base: a lo largo del ala u = (cos a, sin a); el borde de salida mira hacia el eje del cuerpo
        u, v = np.array((np.cos(a), np.sin(a))), np.array((np.sin(a), -np.cos(a))) * -1
        p = x[:, None] * u + y[:, None] * v
        z = .105 + .02 * np.sin(np.pi * x / .8) - .030 * x + alza * x + .35 * g * y
        return np.c_[.085 + p[:, 0], s * (.115 + p[:, 1]), z]
    n = len(b)
    V, F = [], []
    ra = (1, .8, .6, .4, .2, .02)
    ce = np.array((.38, .06))
    for r in ra:
        V.append((b - ce) * r + ce)
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(ra) - 1) for j in range(n)]
    V = lleva(np.concatenate(V))
    T = []
    for q in ner:
        P = lleva(curva(np.array(q, float), 26))
        P[:, 2] += .003
        T.append(K.tubo(P, np.linspace(.0062, .0030, 26), 6))
    borde = lleva(b)
    T.append(K.tubo(np.vstack([borde, borde[:1]]), .0026, 6))
    return (V, F), K.une(T)


def mosca(k):
    r = np.random.default_rng(6)
    pose = dict(p0=(0, 0), f0=(0, 0), f1=(0, 0), v0=(62, .30), v1=(86, .05), v2=(74, -.12))[k]
    vuela = k[0] == 'v'
    cu = K.material('cuerpo', rug=.55, atributo='tono', brillo=.35, relieve=((60, .0030), (16, .006)), tinte=.12)
    # tórax: cuatro rayas oscuras sobre polvo gris; abdomen a cuadros
    V, F = elipsoide((.12, 0, .035), (.225, .170, .150))
    ra = sum(np.exp(-((V[:, 1] - y) / .017) ** 2) for y in (-.105, -.040, .040, .105)) * smooth_(np.clip((V[:, 0] + .06) / .08, 0, 1))
    gris = c3(.205, .195, .175)
    C = gris * (1 - .86 * np.clip(ra, 0, 1))[:, None] * np.ones((len(V), 1))
    pieza('torax', V, F, cu, 2, C)
    V, F = elipsoide((-.095, 0, .085), (.075, .100, .060))
    pieza('escudete', V, F, cu, 2, np.tile(c3(.17, .16, .14), (len(V), 1)))
    V, F = elipsoide((-.275, 0, -.005), (.245, .172, .135), inc=-3)
    ani = smooth_(np.clip((np.cos(2 * np.pi * (V[:, 0] + .05) / .125) + .35) / .7, 0, 1))
    cua = np.sign(np.sin(2 * np.pi * (V[:, 0] + .05) / .25) * np.sin(V[:, 1] / .055)) * .5 + .5
    med = np.exp(-(V[:, 1] / .020) ** 2)
    ol = c3(.150, .135, .085) * (1 - .55 * cua * (np.abs(V[:, 1]) < .13))[:, None]
    ol = ol + (c3(.30, .20, .075) - ol) * (smooth_(np.clip((np.abs(V[:, 1]) - .115) / .05, 0, 1)) * (V[:, 0] > -.33))[:, None] * .7
    ol = ol * (1 - .75 * np.exp(-((ani - 0) / .25) ** 2))[:, None] * (1 - .7 * med)[:, None]
    pieza('abdomen', V, F, cu, 2, ol)
    # cabeza y ojos
    V, F = elipsoide((.385, 0, .005), (.085, .150, .110))
    pieza('cabeza', V, F, cu, 2, np.tile(c3(.21, .20, .18), (len(V), 1)) * (1 - .75 * np.exp(-(V[:, 1] / .030) ** 2))[:, None])
    oj = K.material('ojo', (.185, .024, .012), .16, brillo=.7, relieve=((150, .0022),), tinte=.25)
    for s in (1, -1):
        V, F = elipsoide((.395, s * .098, .022), (.086, .072, .100), g=s * -14)
        pieza('ojo', V, F, oj, 4)
        P = curva([(.455, s * .022, .05), (.500, s * .030, .045), (.520, s * .052, .02)], 8)
        pieza('antena', *K.tubo(P, np.linspace(.013, .006, 8), 8), cu, 2, np.tile(c3(.06, .05, .045), (64, 1)))
    # patas
    pa = K.material('pata', (.022, .018, .016), .5, brillo=.45, relieve=((90, .004),), tinte=.2)
    pelos = []
    for i, P in enumerate(PATAS):
        for s in (1, -1):
            Q = np.array(P)
            if i == 0 and k in FROTA:                                                              # se las frota, una sube y la otra baja
                Q[1:] = np.array(FROTA[k if s > 0 else ('f1' if k == 'f0' else 'f0')])
                Q[2:, 1] += .012
            elif vuela:
                Q = np.array([P[0], np.array(P[1]) * (.95, .62, 1) + (.02, 0, -.10), np.array(P[2]) * (.9, .55, 1) + (-.10, 0, -.14), np.array(P[3]) * (.9, .5, 1) + (-.18, 0, -.16)])
            Q = Q * (1, s, 1)
            fe = curva([Q[0], .5 * (Q[0] + Q[1]) + (0, s * .012, .02), Q[1]], 10)
            ti = curva([Q[1], .5 * (Q[1] + Q[2]), Q[2]], 9)
            ta = curva([Q[2], .55 * Q[2] + .45 * Q[3], Q[3]], 9)
            pieza('pata', *K.une([K.tubo(fe, np.linspace(.020, .015, 10), 8), K.tubo(ti, np.linspace(.014, .010, 9), 8), K.tubo(ta, .0078 + .0018 * np.cos(np.arange(9) * 3.1), 8), elipsoide(Q[3], (.014, .012, .008), (8, 10))]), pa, 3)
            for A in (fe, ti, ta):
                for _ in range(10):
                    j = r.integers(1, len(A) - 1)
                    d = r.normal(size=3) + (A[-1] - A[0]) / np.linalg.norm(A[-1] - A[0]) * .8
                    pelos.append((A[j], d / np.linalg.norm(d) * r.uniform(.022, .045)))
    # cerdas
    for ce, ra, n, l in (((.12, 0, .035), (.225, .170, .150), 150, .065), ((-.275, 0, -.005), (.245, .172, .135), 170, .048), ((-.095, 0, .085), (.075, .1, .06), 26, .10), ((.385, 0, .005), (.085, .15, .11), 40, .04)):
        a, b = np.arccos(r.uniform(-1, 1, n)), r.uniform(0, np.pi, n)
        q = np.c_[np.cos(a), np.sin(a) * np.cos(b), np.sin(a) * np.sin(b)]
        P = q * ra + ce
        d = q / np.array(ra)
        d = d / np.linalg.norm(d, axis=1, keepdims=True) + (-1.1, 0, .15)
        for p, v in zip(P, d / np.linalg.norm(d, axis=1, keepdims=True)):
            pelos.append((p, v * l * r.uniform(.6, 1.2)))
    V, F = [], []
    for j, (p, d) in enumerate(pelos):
        u = np.cross(d, (0, 0, 1.0)); u = u / (np.linalg.norm(u) + 1e-9) * .0032
        V += [p - u, p + u, p + d]
        F.append([3 * j, 3 * j + 1, 3 * j + 2])
    pieza('cerdas', np.array(V), F, K.material('cerda', (.015, .012, .012), .6), 3, liso=False)
    # alas
    m = K.material('ala', (.52, .50, .44), .22, brillo=.8, relieve=((9, .010), (40, .003)))
    b_ = m.node_tree.nodes['Principled BSDF'].inputs
    b_['Alpha'].default_value = .30 if not vuela else .42
    b_['Coat Weight'].default_value, b_['Coat Roughness'].default_value = .8, .12
    n_ = K.material('nervio', (.075, .048, .030), .5)
    for s in (1, -1):
        A, N = ala(s, pose[0], pose[1])
        pieza('ala', *A, m, 5)
        pieza('nervios', *N, n_, 6)


c3 = lambda *a: np.array(a, float)


# ---------------------------------------------------------------- el «Yeti»
ROJO, CAL_, GRIS_ = c3(.36, .036, .026), c3(.74, .70, .60), c3(.10, .11, .125)


def yeti(k):
    """Pilatus PC-6 Porter: ala alta y recta de 15,2 m, morro largo de motor de pistón, esquís. 1 = 10,2 m"""
    u = 1 / 10.2
    r = np.random.default_rng(8)
    chapa = K.material('chapa', rug=.42, atributo='tono', brillo=.5, relieve=((14, .0022),), tinte=.08)
    # fuselaje: secciones de caja redondeada a lo largo de x (morro en +)
    xs = np.array((5.05, 4.9, 4.4, 3.7, 3.0, 2.3, 1.6, .6, -.6, -1.8, -3.0, -4.2, -5.1)) * u
    an = np.array((.16, .34, .50, .56, .58, .62, .66, .68, .66, .54, .40, .26, .10)) * u
    al = np.array((.16, .34, .48, .55, .60, .82, .98, 1.0, .92, .74, .56, .42, .30)) * u
    zc = np.array((-.05, -.05, -.04, -.02, .0, .12, .2, .2, .18, .20, .24, .28, .32)) * u
    from scipy.interpolate import PchipInterpolator
    x = np.linspace(xs[0], xs[-1], 300)
    f = lambda q: PchipInterpolator(xs[::-1], q[::-1])(x)
    A, B, Z_ = f(an), f(al), f(zc)
    m = 128
    t = np.arange(m) / m * 2 * np.pi
    ex = .55
    V = np.stack([np.repeat(x, m), (A[:, None] * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** ex).ravel(), (Z_[:, None] + B[:, None] * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** ex).ravel()], -1)
    F = [[i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m] for i in range(299) for j in range(m)] + [list(range(m)), list(range(299 * m, 300 * m))[::-1]]
    X_, Y_ = V[:, 0] / u, V[:, 1] / u
    C = np.tile(CAL_, (len(V), 1))
    raya = (np.abs(np.abs(Y_) - .30 - .02 * X_) < .13) & (X_ < 3.6)
    C[raya] = ROJO
    C[X_ > 3.72] = ROJO                                                                    # el morro, rojo
    C[(X_ > 2.25) & (X_ <= 3.72) & (np.abs(Y_) < .34)] = (.035, .036, .040)                # antirreflejo negro delante del cristal
    pieza('fuselaje', V, F, chapa, 2, C)
    # la cabina: parabrisas y techo de cristal por delante del ala
    vi = K.material('cristal', (.020, .032, .045), .08, brillo=.9)
    q = np.array([(2.42, -.44, .60), (2.42, .44, .60), (1.72, .56, 1.13), (1.72, -.56, 1.13), (1.05, .56, 1.24), (1.05, -.56, 1.24)]) * u
    pieza('cabina', q + (0, 0, .004), [[0, 1, 2, 3], [3, 2, 4, 5]], vi, 4, liso=False)
    pieza('montante', *K.une([K.tubo(np.array([(2.42, y, .62), (1.72, y * 1.2, 1.15), (1.05, y * 1.2, 1.26)]) * u, .0032, 6) for y in (-.45, -.15, .15, .45)]), chapa, 2, np.tile(CAL_ * .8, (4 * 18, 1)))
    # ala: cuerda 1,9; envergadura 15,2; con alerones y franjas
    n = 480
    y = np.linspace(-7.6, 7.6, n) * u
    ci = np.array([(0, .0), (.03, .055), (.12, .095), (.30, .115), (.55, .095), (.80, .045), (1.0, .004), (1.0, -.004), (.5, -.03), (.1, -.03)])          # perfil: x hacia atrás
    fin = np.clip((7.6 * u - np.abs(y)) / (.22 * u), 0, 1) ** .5
    ch = 1.9 * u
    V = np.stack([np.repeat(1.42 * u, n * 10) - np.tile(ci[:, 0], n) * ch, np.repeat(y, 10), (np.repeat(1.24 * u + np.abs(y) * .030, 10) + np.tile(ci[:, 1], n) * ch * np.repeat(.35 + .65 * fin, 10))], -1)
    F = [[i * 10 + j, i * 10 + (j + 1) % 10, (i + 1) * 10 + (j + 1) % 10, (i + 1) * 10 + j] for i in range(n - 1) for j in range(10)] + [list(range(10)), list(range((n - 1) * 10, n * 10))[::-1]]
    Y_, P_ = np.abs(V[:, 1]) / u, np.tile(ci[:, 0], n)
    C = np.tile(ROJO, (len(V), 1))
    C[(Y_ < 1.15)] = CAL_
    C[(Y_ > 4.4) & (Y_ < 5.5)] = CAL_
    C = C * (1 - .55 * np.exp(-((P_ - .80) / .03) ** 2))[:, None]
    pieza('ala', V, F, chapa, 3, C, liso=True)
    li = [np.array([(1.42 - .78 * 1.9, s * a, 1.24 + a * .03 + .11), (1.42 - .78 * 1.9, s * b, 1.24 + b * .03 + .11)]) * u for s in (1, -1) for a, b in ((.8, 3.9), (4.0, 7.35))]
    li += [np.array([(1.42 - .78 * 1.9, s * a, 1.24 + a * .03 + .11), (1.42 - 1.9, s * a, 1.24 + a * .03 + .02)]) * u for s in (1, -1) for a in (.8, 3.95, 7.35)]
    v = K.une([K.tubo(curva(q, 6), .0024, 5) for q in li])
    pieza('junta', *v, chapa, 2, np.tile((.05, .03, .03), (len(v[0]), 1)))
    # riostras, cola y esquís
    v = K.une([K.tubo(np.array([(.35, s * .62, -.45), (.75, s * 3.6, 1.30)]) * u, .0050, 8) for s in (1, -1)])
    pieza('riostra', *v, chapa, 2, np.tile(CAL_ * .85, (len(v[0]), 1)))
    y = np.linspace(-2.58, 2.58, 40) * u
    V = np.stack([np.repeat(-3.95 * u, 400) - np.tile(ci[:, 0], 40) * 1.15 * u, np.repeat(y, 10), np.repeat(.62 * u, 400) + np.tile(ci[:, 1], 40) * .8 * u], -1)
    F = [[i * 10 + j, i * 10 + (j + 1) % 10, (i + 1) * 10 + (j + 1) % 10, (i + 1) * 10 + j] for i in range(39) for j in range(10)] + [list(range(10)), list(range(390, 400))[::-1]]
    C = np.tile(ROJO, (400, 1))
    C[np.abs(V[:, 1]) / u < .7] = CAL_
    C = C * (1 - .55 * np.exp(-((np.tile(ci[:, 0], 40) - .62) / .04) ** 2))[:, None]
    pieza('cola', V, F, chapa, 3, C)
    V, F = K.caja(E(-4.72 * u, 0, 1.18 * u), np.array((1.15, 2.05, .10)) * u)                 # la deriva
    V = np.asarray(V)[:, [0, 2, 1]]
    pieza('deriva', V, F, chapa, 3, np.tile(ROJO, (len(V), 1)), liso=False)
    es = K.material('esqui', (.42, .30, .15), .5, brillo=.4)
    for s in (1, -1):
        P = curva(np.array([(-.55, s * 1.52, -1.62), (.6, s * 1.52, -1.66), (2.3, s * 1.52, -1.66), (2.75, s * 1.52, -1.52), (3.0, s * 1.52, -1.30)]) * u, 24)
        w = np.array((-.5, .5)) * .40 * u
        V = np.concatenate([P + (0, w[0], 0), P + (0, w[1], 0), P + (0, w[0], .006), P + (0, w[1], .006)])
        F = [[a + i, a + i + 1, b + i + 1, b + i] for a, b in ((0, 24), (48, 72), (0, 48), (24, 72)) for i in range(23)]
        pieza('esqui', V, F, es, 5, liso=False)
        v = K.une([K.tubo(np.array([(.9, s * .55, -.55), (1.15, s * 1.52, -1.58)]) * u, .0065, 8), K.tubo(np.array([(.1, s * .55, -.55), (1.0, s * 1.50, -1.55)]) * u, .0045, 8)])
        pieza('pata', *v, chapa, 2, np.tile(CAL_ * .6, (len(v[0]), 1)))
    # hélice: tres palas, y el cono
    V, F = elipsoide((5.12 * u, 0, -.05 * u), (.26 * u, .20 * u, .20 * u), (12, 20))
    pieza('cono', V, F, chapa, 2, np.tile(CAL_, (len(V), 1)))
    if k == 'q0':                                                                                # parada
        he = K.material('helice', (.03, .03, .034), .4, brillo=.5)
        for g in (12, 132, 252):
            a = np.radians(g)
            P = np.array([(5.12, d * np.cos(a), -.05 + d * np.sin(a)) for d in np.linspace(.15, 1.22, 9)]) * u
            pieza('pala', *K.tubo(P, np.array((.012, .016, .019, .020, .019, .017, .014, .011, .005)) * .8, 6), he, 6)


def toma_v(que, k, mu):
    t0 = time.time()
    vacia()
    bpy.context.scene.view_layers[0].pass_alpha_threshold = 0.0
    bg = bpy.context.scene.world.node_tree.nodes['Background'].inputs
    if que == 'mosca':
        bg[0].default_value, bg[1].default_value = (.50, .52, .60, 1), .30
        sol(E(.62, .52, -.66), 3.6, (1.0, .90, .74), 6)
        area(tuple(E(4, 3, 3.2)), tuple(E(0, 0, 0)), 2.6, 190, (1.0, .52, .24))
        mosca(k)
        o = nueva('suelo', bl(np.array([E(-9, 9, -.175), E(9, 9, -.175), E(9, -9, -.175), E(-9, -9, -.175)])), [[0, 1, 2, 3]], False)
        K.pon(o, K.material('madera', (.215, .108, .050), .5, tinte=.10), 20)
    else:
        bg[0].default_value, bg[1].default_value = (.42, .56, .86, 1), .55
        sol(E(.66, .52, -.48), 3.7, (1.0, .90, .76), .6)
        yeti(k)
    for o in bpy.context.scene.objects:
        if o.type == 'LIGHT':
            o.visible_transmission = False
    W, H = (1100, 1100) if que == 'mosca' else (1200, 1100)
    f = PXU * ALTO_V
    cam = dict(ojo=tuple(E(0, 0, ALTO_V)), mira=tuple(E(0, 0, 0)), lente=f / W * 36, corr=(0.0, 0.0), W=W, H=H)
    o = camara(cam['ojo'], tuple(E(0, 1e-7, 0)), cam['lente'], W, H)
    import mathutils
    o.rotation_euler = mathutils.Euler((0, 0, 0))
    ruta = SA + f'vo_{que}_{k}'
    exporta(ruta + '.npz', dict(cam, arriba='z-'))
    pases(ruta + '.exr', mu)
    print(que, k, f'{time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    for k in sys.argv[3].split(','):
        toma_v(sys.argv[2], k, int(sys.argv[4]) if len(sys.argv) > 4 else 40)
