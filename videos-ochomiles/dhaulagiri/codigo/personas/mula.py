"""mula.py — la mula que tapa la montaña: la guía de la reata, con su penacho rojo de pelo de yak, su cabezada de lana y sus cascabeles.

    python mula.py gris                              salida/p.jpg: la escultura, en gris y al momento
    python mula.py toma <ruta> W H muestras [clave] [px,py,z]

Se esculpe con una función de distancia (huesos, músculos y piel fundidos con uniones suaves): ningún modelo de nadie.
Ejes de la cabeza: x hacia el morro, y hacia arriba, z hacia su derecha. Unidad: el largo de la cabeza.
"""
import json
import os
import sys
import time

import numpy as np

L = .80                                                                       # metros de la nuca al labio: es grande y está pegada al cristal
V3 = lambda *a: np.array(a, float)


def su(a, b, k):
    """unión suave"""
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def sr(a, b, k):
    """resta suave: quita b de a"""
    h = np.clip(.5 - .5 * (a + b) / k, 0, 1)
    return a + (-b - a) * h + k * h * (1 - h)


def elip(P, c, r, R=None):
    q = P - c
    if R is not None:
        q = q @ R
    k0 = np.sqrt(((q / r) ** 2).sum(-1))
    k1 = np.sqrt(((q / np.square(r)) ** 2).sum(-1))
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def cono(P, a, b, ra, rb, ap=1.0):
    """cápsula de radio variable; ap: cuánto se aplasta a lo ancho (z)"""
    S = V3(1, 1, 1 / ap)
    P, a, b = P * S, V3(*a) * S, V3(*b) * S
    d = b - a
    t = np.clip(((P - a) @ d) / (d @ d), 0, 1)
    return (np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)) * min(ap, 1.0)


def giro(eje, g):
    e = np.asarray(eje, float) / np.linalg.norm(eje)
    a = np.radians(g)
    K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


OJO = V3(.350, -.122, .118)                                                      # el centro del globo (y su gemelo en −z)
R_OJO = .041
G_OJO = giro((0, 1, 0), 16) @ giro((1, 0, 0), -8) @ giro((0, 0, 1), -16)          # mira de lado y un poco adelante; el lagrimal cae


def cabeza(P, parpado=0.0):
    """distancia a la piel; simétrica en z"""
    Q = P.copy()
    Q[..., 2] = np.abs(Q[..., 2])
    # cráneo y perfil: frente ancha y llana, hueso de la nariz algo acarnerado, como en las mulas
    d = elip(Q, V3(.15, -.115, 0), V3(.20, .120, .122))
    d = su(d, cono(Q, (.18, -.088, .030), (.60, -.112, .018), .086, .080), .05)
    d = su(d, cono(Q, (.58, -.110, 0), (.90, -.156, 0), .082, .068, 1.12), .05)
    # la cara por los lados: del pómulo al ollar, y el carrillo de dentro, que llena hasta la quijada
    d = su(d, cono(Q, (.40, -.190, .058), (.84, -.200, .036), .080, .062), .06)
    d = su(d, cono(Q, (.36, -.265, .040), (.84, -.245, .022), .074, .052), .05)
    # carrillo y quijada
    d = su(d, elip(Q, V3(.215, -.262, .066), V3(.165, .160, .056), giro((0, 0, 1), 18)), .045)
    d = su(d, cono(Q, (.165, -.350, .066), (.50, -.330, .050), .052, .042), .05)
    d = su(d, cono(Q, (.50, -.326, .038), (.86, -.288, .020), .042, .034), .05)
    # arco del ojo, pómulo y cresta de la cara
    d = su(d, elip(Q, V3(.340, -.078, .098), V3(.088, .040, .046), giro((0, 0, 1), -10)), .040)
    d = su(d, elip(Q, V3(.350, -.150, .104), V3(.080, .036, .036), giro((0, 0, 1), -14)), .035)
    d = su(d, cono(Q, (.30, -.140, .116), (.13, -.135, .112), .026, .020), .040)
    d = su(d, cono(Q, (.42, -.186, .112), (.64, -.212, .080), .016, .009), .030)
    # morro: ollares, labio de arriba, labio de abajo y barbilla
    d = su(d, elip(Q, V3(.920, -.192, 0), V3(.095, .098, .080)), .05)
    d = su(d, elip(Q, V3(.925, -.146, .054), V3(.062, .046, .034), giro((0, 0, 1), -24)), .030)
    d = su(d, elip(Q, V3(.978, -.228, .010), V3(.046, .050, .054)), .035)
    d = su(d, elip(Q, V3(.930, -.300, 0), V3(.056, .030, .046), giro((0, 0, 1), 8)), .030)
    d = su(d, elip(Q, V3(.860, -.316, 0), V3(.046, .030, .038)), .030)
    # la boca: una línea que sube un poco hacia la comisura
    y0 = -.266 - .05 * (Q[..., 0] - .90)
    boca = np.maximum(np.maximum(np.abs(Q[..., 1] - y0) - .0032, .800 - Q[..., 0]), .030 - Q[..., 2] - .05)
    d = sr(d, boca, .012)
    d = su(d, elip(Q, V3(.800, -.262, .062), V3(.016, .010, .008)), .014)                   # la comisura
    # ollar: una coma abierta hacia delante
    n = elip(Q, V3(.948, -.154, .088), V3(.036, .018, .032), giro((0, 0, 1), -40))
    n = su(n, elip(Q, V3(.920, -.130, .090), V3(.022, .011, .022), giro((0, 0, 1), 12)), .012)
    d = sr(d, n, .010)
    d = su(d, cono(Q, (.982, -.158, .070), (.940, -.116, .080), .010, .008), .012)          # el borde del ollar
    # hondura detrás del ojo
    d = sr(d, elip(Q, V3(.225, -.058, .118), V3(.055, .026, .022)), .035)
    # el cuello
    d = su(d, cono(Q, (.06, -.17, 0), (-.40, -.68, 0), .160, .285, .62), .09)
    d = su(d, cono(Q, (-.04, -.040, 0), (-.56, -.47, 0), .060, .085, .9), .06)              # la crin
    d = su(d, cono(Q, (-.38, -.70, 0), (-.74, -1.45, 0), .285, .46, .70), .12)              # y el pecho
    # la cuenca, y los párpados por encima del globo
    o = Q - OJO
    r = np.linalg.norm(o, axis=-1)
    d = sr(d, np.maximum(r - R_OJO - .001, .30 - 9 * 0 - 1), .004)
    e = o @ G_OJO
    u, v = e[..., 0] / .047, e[..., 1]
    ab = np.sqrt(np.clip(1 - u ** 2, 0, 1)) * (1 - .18 * u)
    sup, inf = (.0235 - .037 * parpado) * ab ** .8 - .0005, -.0165 * ab ** .9 - .0005
    tapa = np.minimum(sup - v, v - inf)                                              # > 0: abierto
    par = np.maximum(np.abs(r - R_OJO - .0052) - .0046, np.where(np.abs(u) < 1, tapa, -.01))
    par = np.maximum(par, .012 - e[..., 2])
    d = su(d, par, .007)
    for rr, h in ((.034, .0030), (.044, .0024)):                                     # los pliegues de encima del párpado
        ar = np.hypot(np.hypot(e[..., 0] * .70, v + .006) - rr, np.minimum(r - R_OJO - .011, 0) * 0) - h
        ar = np.maximum(np.maximum(ar, .004 - v), .012 - e[..., 2])
        ar = np.maximum(ar, -d - .0045)
        d = sr(d, ar, .005)
    return d


def oreja(lado, atras=0.0, abre=0.0, n=40, m=22):
    """una hoja larga y acucharada → V, F (unidades de cabeza)"""
    t = np.linspace(0, 1, n)
    an = .078 * np.sin(np.pi * np.clip(t * .90 + .07, 0, 1) ** .80) ** .62 * (1 - .20 * t) + .003
    a = np.linspace(-1, 1, m)
    T, A = np.meshgrid(t, a, indexing='ij')
    W = an[:, None] * np.ones(m)
    cu = 2.35 - 1.25 * t[:, None]                                                    # cuánto se enrosca: cerrada abajo, abierta arriba
    x = -W * np.cos(A * cu) * 1.0 + W * .3                                              # el lomo mira atrás
    z = W * np.sin(A * cu) * .95
    y = .47 * T - .02 * np.abs(A) ** 3 * (T < .2)
    x = x - .035 * T ** 2 * (1 + abs(0)) + .012 * np.sin(np.pi * T)
    V = np.stack([x, y, z], -1).reshape(-1, 3)
    R = giro((0, 1, 0), -lado * (62 + abre))
    V = V @ R.T
    V = V @ (giro((1, 0, 0), lado * 20) @ giro((0, 0, 1), 20 + atras)).T
    V = V + V3(.035, -.020, lado * .082)
    F = [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(n - 1) for j in range(m - 1)]
    return V, F


def malla(paso=.008, parpado=0.0, cerca=0):
    """cerca: 0, la mula entera; 1, la cara alrededor del ojo; 2, el ojo"""
    from skimage.measure import marching_cubes
    a, b = [(V3(-1.30, -1.55, -.42), V3(1.08, .16, .42)), (V3(-.12, -.52, -.26), V3(1.08, .14, .02)), (V3(.205, -.265, -.215), V3(.495, .025, -.045))][cerca]
    n = np.ceil((b - a) / paso).astype(int) + 1
    ej = [a[i] + np.arange(n[i]) * paso for i in range(3)]
    D = np.empty(n, np.float32)
    from concurrent.futures import ThreadPoolExecutor

    def trozo(i):
        D[i:i + 12] = cabeza(np.stack(np.meshgrid(ej[0][i:i + 12], ej[1], ej[2], indexing='ij'), -1), parpado)
    with ThreadPoolExecutor(4) as p:
        list(p.map(trozo, range(0, n[0], 12)))
    V, F, _, _ = marching_cubes(D, 0.0, spacing=(paso,) * 3)
    return V + a, F[:, ::-1].astype(int)


def ojo_malla(lado, n=64, m=96):
    """globo con la córnea algo abombada → V, F y (u, v) en el plano de la mirada"""
    g, h = np.meshgrid(np.linspace(0, np.pi, n), np.arange(m) / m * 2 * np.pi, indexing='ij')
    D = np.stack([np.sin(g) * np.cos(h), np.sin(g) * np.sin(h), np.cos(g)], -1).reshape(-1, 3)
    k = np.hypot(D[:, 0] / 1.15, D[:, 1])
    r = R_OJO * (1 + .055 * np.clip(1 - (k / .74) ** 2, 0, 1) * (D[:, 2] > 0))
    P = (D * r[:, None]) @ G_OJO.T
    V = (P + OJO) * (1, 1, lado)
    F = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(n - 1) for j in range(m)]
    return V, F, D * R_OJO


def parpadea(V, k):
    """baja el párpado de arriba (k: 0 abierto, 1 cerrado) sin cambiar la malla"""
    if not k:
        return V
    V = V.copy()
    for s in (1, -1):
        o = V * (1, 1, s) - OJO
        r = np.linalg.norm(o, axis=1)
        e = o @ G_OJO
        w = smooth_(R_OJO + .030, R_OJO + .006, r) * smooth_(-.016, .004, e[:, 1]) * smooth_(.062, .030, np.abs(e[:, 0])) * (e[:, 2] > -.01)
        a = np.radians(58) * k * w * smooth_(.075, .018, e[:, 1])
        c, n = np.cos(a), np.sin(a)
        y, z = e[:, 1] * c - e[:, 2] * n * 1.0, e[:, 1] * n + e[:, 2] * c
        e2 = np.c_[e[:, 0], y, z]
        q = w > 0
        V[q] = ((e2 @ G_OJO.T + OJO) * (1, 1, s))[q]
    return V


def smooth_(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def sale(P0, D, lejos=.55, n=120):
    """desde P0 (dentro), por la dirección D: el último cruce con la piel"""
    t = np.linspace(0, lejos, n)
    Q = P0[:, None] + D[:, None] * t[None, :, None]
    d = cabeza(Q)
    den = d < 0
    i = n - 1 - np.argmax(den[:, ::-1], 1)
    i = np.clip(i, 0, n - 2)
    k = np.arange(len(P0))
    a, b = d[k, i], d[k, i + 1]
    f = np.clip(a / np.minimum(a - b, -1e-9), 0, 1)
    return P0 + D * (t[i] + f * (t[1] - t[0]))[:, None]


def cincha(centro, normal, ancho, fuera=.006, n=150, filas=5, base=None):
    """una correa que da la vuelta: V, F, (ángulo, a lo ancho)"""
    c, e = np.asarray(centro, float), np.asarray(normal, float)
    e = e / np.linalg.norm(e)
    u = np.cross(e, (0, 0, 1.0)); u /= np.linalg.norm(u)
    v = np.cross(e, u)
    a = np.arange(n) / n * 2 * np.pi
    D = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v
    V, A = [], []
    for f in np.linspace(-.5, .5, filas):
        P = sale(np.repeat((c + e * f * ancho)[None], n, 0), D)
        V.append(P + D * (fuera + .003 * (1 - (2 * f) ** 2)))
        A.append(np.c_[a, np.full(n, f)])
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(filas - 1) for j in range(n)]
    return np.concatenate(V), F, np.concatenate(A)


def correa(puntos, ancho, lado, fuera=.006, n=90, filas=5):
    """una correa por el costado, siguiendo (x, y)"""
    from scipy.interpolate import PchipInterpolator
    q = np.asarray(puntos, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    t = np.linspace(0, d[-1], n)
    X = np.stack([PchipInterpolator(d, q[:, k])(t) for k in (0, 1)], 1)
    T = np.gradient(X, axis=0)
    T /= np.hypot(*T.T)[:, None]
    N = np.c_[-T[:, 1], T[:, 0]]
    V, A = [], []
    for f in np.linspace(-.5, .5, filas):
        Y = X + N * f * ancho
        P = sale(np.c_[Y, np.zeros(n)], np.tile((0, 0, 1.0), (n, 1)), .4)
        P[:, 2] += fuera + .003 * (1 - (2 * f) ** 2)
        V.append(P * (1, 1, lado))
        A.append(np.c_[t / d[-1], np.full(n, f)])
    F = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(filas - 1) for j in range(n - 1)]
    return np.concatenate(V), F, np.concatenate(A)


def mechas(base, dirs, largos, cae, r0=.0045, n=9, lados=4, seed=1, onda=.012):
    """mechones: tubos finos que nacen en `base`, salen por `dirs` y se vencen → V, F, a (de 0 en la raíz a 1 en la punta)"""
    r = np.random.default_rng(seed)
    t = np.linspace(0, 1, n)
    m = len(base)
    fa = r.random((m, 3)) * 6.28
    P = base[:, None] + dirs[:, None] * (largos[:, None] * t)[..., None] + np.asarray(cae)[None, None] * (largos[:, None] * t ** 2.2)[..., None]
    P = P + onda * np.sin(t[None, :, None] * 7 + fa[:, None]) * t[None, :, None]
    T = np.gradient(P, axis=1)
    T /= np.linalg.norm(T, axis=-1, keepdims=True)
    u = np.cross(T, (.31, .22, .92)); u /= np.linalg.norm(u, axis=-1, keepdims=True)
    w = np.cross(T, u)
    a = np.arange(lados) / lados * 2 * np.pi
    ra = r0 * (1 - .80 * t ** 1.4)
    V = (P[:, :, None] + ra[None, :, None, None] * (np.cos(a)[None, None, :, None] * u[:, :, None] + np.sin(a)[None, None, :, None] * w[:, :, None])).reshape(-1, 3)
    k = np.arange(m)[:, None, None] * n * lados + np.arange(n - 1)[None, :, None] * lados
    j = np.arange(lados)[None, None]
    F = np.stack([k + j, k + (j + 1) % lados, k + lados + (j + 1) % lados, k + lados + j], -1).reshape(-1, 4)
    return V, F.tolist(), np.tile(np.repeat(t, lados), m)


# ---------------------------------------------------------------- la escena
CLAVES = {                                                                      # cabeceo en grados, oreja de este lado, párpado, vaivén de penacho y cascabeles
    'alta': dict(cab=-3.0, oreja=0, parpado=0, mece=-.10),
    'baja': dict(cab=4.5, oreja=6, parpado=0, mece=.16),
    'quieta': dict(cab=0.0, oreja=-4, parpado=0, mece=.02),
    'oreja': dict(cab=0.6, oreja=46, parpado=0, mece=.05),
    'guina': dict(cab=0.3, oreja=4, parpado=1.0, mece=.02),
}
CUE, E_CUE = V3(-.185, -.440, 0), V3(.67, .742, 0) / np.hypot(.67, .742)                 # el collar: dónde y hacia dónde va el cuello
EN = V3(.655, 1.435, -1.60)                                                      # dónde está el ojo, en el comedor (metros): al otro lado del cristal
PITCH, YAW = 33.0, 15.0


def al_mundo(P, cab=0.0):
    """de la cabeza al sitio: mira a la izquierda, algo vencida y un poco vuelta hacia nosotros"""
    q = np.asarray(P, float)
    R0 = np.array([[-1, 0, 0], [0, 1, 0], [0, 0, -1.0]])
    R = giro((0, 1, 0), YAW) @ giro((0, 0, 1), PITCH) @ R0
    e = OJO * (1, 1, -1)
    piv = V3(-.35, -.60, 0)                                                       # cabecea desde la cruz
    q = (q - piv) @ giro((0, 0, 1), -cab).T + piv
    return (q - e) @ R.T * L + EN


def viste(clave, pelos=False, cerca=0, tocado=True):
    from comun import K, bl, nueva
    k = CLAVES[clave]
    r = np.random.default_rng(4)
    mu = lambda V: bl(al_mundo(V, k['cab']))
    ruta = f"{os.environ.get('DH_CACHE', '../../cache')}/mula_{cerca}.npz"
    if not os.path.exists(ruta):
        V, F = malla((.0060, .0028, .0010)[cerca], cerca=cerca)
        np.savez_compressed(ruta, V=V.astype(np.float32), F=F)
    d = np.load(ruta)
    V0, F = d['V'].astype(float), d['F'].tolist()
    # el pelo de invierno: bayo oscuro, bocifuego al revés: el morro y las ojeras, claros
    x, y, z = V0.T
    n1 = np.sin(x * 23 + 3 * np.sin(y * 17)) * np.sin(y * 19 + 2 * z * 11)
    C = np.tile(V3(.092, .038, .017), (len(V0), 1)) * (1 + .16 * n1)[:, None]
    me = lambda C, col, w: C + (V3(*col) - C) * np.clip(w, 0, 1)[:, None]
    C = me(C, (.045, .019, .011), .8 * smooth_(-.02, .03, y) * smooth_(.75, .3, x))                     # el lomo de la nariz, más oscuro
    C = me(C, (.23, .125, .070), .75 * smooth_(-.20, -.36, y) * smooth_(-.1, .15, x))                   # la quijada
    C = me(C, (.46, .33, .225), .95 * smooth_(.74, .90, x + .10 * (y + .2)))                            # el morro harinoso
    o = V0 * np.c_[np.ones(len(V0)), np.ones(len(V0)), np.sign(z)] - OJO
    ro = np.linalg.norm(o, axis=1)
    C = me(C, (.30, .185, .115), .85 * smooth_(.115, .060, ro))                                         # ojera clara
    C = me(C, (.030, .017, .013), smooth_(R_OJO + .014, R_OJO + .007, ro))                              # el borde del párpado, negro
    n_ = np.linalg.norm(V0 * np.c_[np.ones((len(V0), 2)), np.sign(z)] - V3(.945, -.150, .086), axis=1)
    C = me(C, (.055, .036, .032), smooth_(.050, .024, n_))                                              # ollar
    C = me(C, (.115, .080, .072), .8 * smooth_(.018, .004, np.abs(y + .266 + .05 * (x - .90))) * smooth_(.80, .84, x))   # labios
    V = parpadea(V0, k['parpado'])
    ob = nueva('mula', mu(V), F)
    K.colorea(ob, C)
    K.pon(ob, K.material('capa', rug=.62, atributo='tono', brillo=.30, relieve=((420, .0007), (120, .0010), (28, .0016)), tinte=.16, pelusa=.25), 1)
    # orejas
    for s in (1, -1):
        ang = k['oreja'] if s == -1 else -.15 * k['oreja']
        v, f = oreja(s, ang, .35 * ang)
        a = np.tile(np.abs(np.linspace(-1, 1, 22)), 40)
        t = np.repeat(np.linspace(0, 1, 40), 22)
        c = np.tile(V3(.105, .050, .027), (len(v), 1))
        c = me(c, (.035, .020, .015), .9 * np.maximum(smooth_(.80, .97, a), smooth_(.80, 1.0, t)))
        g = nueva('oreja', mu(v), f)
        K.colorea(g, c)
        g.modifiers.new('g', 'SOLIDIFY').thickness = .005
        K.pon(g, K.material('oreja', rug=.7, atributo='tono', brillo=.2, relieve=((300, .0012), (70, .0015)), tinte=.14, pelusa=.3, sss=.05), 1, 1)
        # la pelusa clara de dentro
        i = np.nonzero((a < .62) & (t > .06) & (t < .80))[0]
        i = r.choice(i, 260)
        ce = v.reshape(40, 22, 3).mean(1)[np.minimum((t[i] * 39).astype(int), 39)]
        di = ce - v[i]
        di = di / np.maximum(np.linalg.norm(di, axis=1, keepdims=True), 1e-6) + V3(.1, .9, 0)
        di /= np.linalg.norm(di, axis=1, keepdims=True)
        w, f, a_ = mechas(v[i], di, r.uniform(.04, .085, len(i)), (0, 0, 0), .0022, 5, 3, 3 + s, .004)
        K.pon(nueva('pelusa', mu(w), f), K.material('pelusa', (.33, .245, .17), .8, brillo=.2), 1)
    # ojos
    for s in (1, -1):
        v, f, D = ojo_malla(s)
        u, w, h = D.T / R_OJO
        ri, pu = np.hypot(u / 1.10, w), np.hypot(u / .52, w / .27)
        fib = .5 + .5 * np.sin(np.arctan2(w, u) * 41 + 3 * np.sin(np.arctan2(w, u) * 7))
        c = np.tile(V3(.16, .10, .075), (len(v), 1))                                              # blanco del ojo, tostado
        c = me(c, V3(.075, .032, .014), smooth_(.82, .74, ri))
        c = c * (1 + .5 * fib * smooth_(.35, .6, ri) * (ri < .78))[:, None]
        c = me(c, (.020, .011, .009), smooth_(.10, .0, np.abs(ri - .76)) * .8)
        c = me(c, (.0035, .0040, .0065), smooth_(1.10, .95, pu) * (h > 0))
        g = nueva('ojo', mu(v), f)
        K.colorea(g, c)
        m = K.material('ojo', rug=.30, atributo='tono', brillo=.5)
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Coat Weight'].default_value, b.inputs['Coat Roughness'].default_value = 1.0, .015
        K.pon(g, m, 4)
    # pestañas
    for s in (1, -1):
        nP = 90
        u = r.uniform(-.80, .72, nP)
        e = np.c_[u * .047, .0235 * np.sqrt(1 - u ** 2) ** .8 * (1 - .18 * u) + .0015, np.zeros(nP)]
        e[:, 2] = np.sqrt(np.maximum((R_OJO + .009) ** 2 - e[:, 0] ** 2 - e[:, 1] ** 2, 0))
        if k['parpado']:
            e[:, 1] -= .038 * k['parpado'] * np.sqrt(1 - u ** 2)
        P = (e @ G_OJO.T + OJO) * (1, 1, s)
        di = (np.c_[.45 * u - .25, .05 + .25 * r.random(nP) - .7 * k['parpado'], np.ones(nP)] @ G_OJO.T) * (1, 1, s)
        di /= np.linalg.norm(di, axis=1, keepdims=True)
        w, f, a_ = mechas(P, di, r.uniform(.030, .052, nP), V3(0, -.35, 0), .0010, 6, 3, 9, .001)
        K.pon(nueva('pestanas', mu(w), f), K.material('pestana', (.012, .008, .007), .6), 1)
    if pelos:
        capa(V, F, mu, C, K, pelos)
    if not tocado:
        return
    LANA = dict(roja=(.34, .030, .024), ocre=(.55, .30, .045), cal=(.62, .57, .47), azul=(.035, .085, .17), cuero=(.075, .036, .020), verde=(.05, .12, .05))
    lana = lambda n, q=1.0: K.material('lana', tuple(np.array(LANA[n]) * q), .9, brillo=.1, relieve=((900, .0008), (260, .0012)), tinte=.2, pelusa=.5)

    def tejida(v, f, A, veces, nom='correa', idx=2):
        t, w = A[:, 0], A[:, 1]
        q = np.abs(((t * veces) % 1) - .5) * 2
        c = np.tile(V3(*LANA['roja']), (len(v), 1))
        c = me(c, LANA['ocre'], (np.abs(np.abs(w) * 2 - q) < .22) * 1.0)
        c = me(c, LANA['cal'], (np.abs(w) > .42) * 1.0)
        o_ = nueva(nom, mu(v), f)
        K.colorea(o_, c)
        o_.modifiers.new('g', 'SOLIDIFY').thickness = .004
        return K.pon(o_, K.material('tejido', rug=.9, atributo='tono', brillo=.1, relieve=((900, .0007), (300, .0010)), tinte=.15, pelusa=.4), idx, 1)
    v, f, A = cincha((.63, -.20, 0), (1, .10, 0), .050, n=240, filas=7)
    A[:, 0] /= 2 * np.pi
    tejida(v, f, A, 22)
    v, f, A = cincha((.135, -.16, 0), (1, .34, 0), .046, n=240, filas=7)
    A[:, 0] /= 2 * np.pi
    tejida(v, f, A, 22)
    for s in (1, -1):
        v, f, A = correa([(.63, -.235), (.50, -.245), (.34, -.232), (.21, -.160), (.120, -.065)], .042, s, n=160, filas=7)
        tejida(v, f, A, 13)
    v, f, A = cincha(CUE, E_CUE, .085, .010, n=200, filas=7)                   # el collar de los cascabeles
    o_ = nueva('collar', mu(v), f)
    o_.modifiers.new('g', 'SOLIDIFY').thickness = .008
    K.pon(o_, K.material('cuero', LANA['cuero'], .55, brillo=.35, relieve=((160, .0012), (50, .002)), tinte=.25), 2, 1)
    # borlas de lana
    def borla(c, ra, col, s_):
        g, h = np.meshgrid(np.linspace(0, np.pi, 20), np.arange(30) / 30 * 2 * np.pi, indexing='ij')
        D = np.stack([np.sin(g) * np.cos(h), np.cos(g), np.sin(g) * np.sin(h)], -1).reshape(-1, 3)
        rr = np.random.default_rng(s_)
        q = rr.normal(size=(9, 3)) * 7
        v_ = D * ra * (1 + .07 * np.sin(D @ q.T + rr.random(9) * 6).sum(1) / 3)[:, None] + c
        f_ = [[i * 30 + j, i * 30 + (j + 1) % 30, (i + 1) * 30 + (j + 1) % 30, (i + 1) * 30 + j] for i in range(19) for j in range(30)]
        K.pon(nueva('borla', mu(v_), f_), lana(col), 2)
        nb = 260
        d_ = rr.normal(size=(nb, 3)); d_ /= np.linalg.norm(d_, axis=1, keepdims=True)
        w_, f2, _ = mechas(c + d_ * ra * .7, d_, np.full(nb, ra * .62) * rr.uniform(.7, 1.3, nb), (0, -.25, 0), .0030, 4, 3, s_, .002)
        K.pon(nueva('borla', mu(w_), f2), lana(col, 1.1), 2)
    for s in (1, -1):
        p = sale(np.array([(.63, -.225, 0)]), np.array([(0, 0, s)]).astype(float), .4)[0]
        borla(p + (0, 0, .020 * s), .030, 'ocre', 11)
        p = sale(np.array([(.135, -.075, 0)]), np.array([(0, 0, s)]).astype(float), .4)[0]
        borla(p + (0, 0, .020 * s), .034, 'roja', 12)
        borla(p + (.012, -.062, .018 * s), .024, 'verde', 13)
    for i, (z_, col) in enumerate(((-.075, 'ocre'), (0, 'roja'), (.075, 'ocre'))):
        p = sale(np.array([(.165, -.10, z_)]), np.array([(.12, 1.0, 0)]) / np.hypot(.12, 1), .4)[0]
        borla(p + (0, .014, 0), .026, col, 20 + i)
    # el penacho: pelo de yak teñido, atado en la nuca
    n = 1150
    c0 = V3(.050, .012, 0)
    az, el = r.random(n) * 2 * np.pi, np.abs(r.normal(0, .27, n))
    di = np.stack([np.sin(el) * np.cos(az) * 1.2 + .16, np.cos(el), np.sin(el) * np.sin(az) * .9], -1)
    di /= np.linalg.norm(di, axis=1, keepdims=True)
    w, f, a_ = mechas(c0 + r.normal(0, .012, (n, 3)) * (1, .3, 1), di, r.uniform(.26, .56, n), V3(.16 - 1.6 * k['mece'], -.40, .02), .0050, 11, 4, 6, .016)
    c = np.tile(V3(.36, .028, .022), (len(w), 1)) * (1 - .45 * (1 - a_) ** 2)[:, None] * (1 + .35 * np.repeat(r.normal(0, .6, n), 44))[:, None]
    g = nueva('penacho', mu(w), f)
    K.colorea(g, np.clip(c, .004, 1))
    K.pon(g, K.material('penacho', rug=.55, atributo='tono', brillo=.35, pelusa=.3), 3)
    borla(c0 + (0, .012, 0), .034, 'ocre', 30)
    # la crin, corta y tiesa
    n = 900
    t = r.random(n)
    no = V3(-.64, .77, 0)                                                                 # hacia fuera de la cresta
    p = sale(np.c_[-.04 - .52 * t, -.12 - .43 * t, r.normal(0, .012, n)], np.tile(no, (n, 1)), .6)
    di = np.tile(no, (n, 1)) + np.c_[.22 * r.normal(size=n) - .1, np.zeros(n), .30 * r.normal(size=n) - .30]
    di /= np.linalg.norm(di, axis=1, keepdims=True)
    w, f, a_ = mechas(p - no * .01, di, r.uniform(.08, .15, n), (-.1, -.35, -.35), .0042, 6, 3, 8, .010)
    K.pon(nueva('crin', mu(w), f), K.material('crin', (.022, .013, .010), .5, brillo=.4, tinte=.2), 1)
    # los cascabeles
    e = E_CUE
    u = np.cross(e, (0, 0, 1.0)); w_ = np.cross(e, u)
    a = np.radians((-70, -48, -26, -4, 18, 40, 62))
    for s in (1, -1):
        D = np.cos(a)[:, None] * w_ * s + np.sin(a)[:, None] * u
        P = sale(np.repeat(CUE[None], len(a), 0), D)
        for i, (p, q) in enumerate(zip(P, D)):
            ra = .037
            c = p + q * .042 + V3(.10 * k['mece'], -.030, 0)
            g_, h = np.meshgrid(np.linspace(0, np.pi, 30), np.arange(40) / 40 * 2 * np.pi, indexing='ij')
            B = np.stack([np.sin(g_) * np.cos(h), np.cos(g_), np.sin(g_) * np.sin(h)], -1).reshape(-1, 3)
            rr = ra * (1 + .06 * np.exp(-(B[:, 1] / .10) ** 2))
            ran = (np.abs(B[:, 0]) < .10) & (B[:, 1] < -.35)
            v_ = B * (rr - .010 * ran)[:, None] + c
            f_ = [[i_ * 40 + j, i_ * 40 + (j + 1) % 40, (i_ + 1) * 40 + (j + 1) % 40, (i_ + 1) * 40 + j] for i_ in range(29) for j in range(40)]
            o_ = nueva('cascabel', mu(v_), f_)
            K.colorea(o_, np.where(ran[:, None], V3(.02, .013, .008), V3(.62, .40, .125)))
            K.pon(o_, K.material('laton', rug=.28, atributo='tono', brillo=.6, metal=.85, relieve=((200, .0004), (50, .0010)), tinte=.2), 5)


def capa(V, F, mu, C, K, cuantos):
    """el pelo, uno a uno, para mirarla de cerca"""
    import bpy
    r = np.random.default_rng(2)
    F = np.asarray(F)
    ce = V[F].mean(1)
    q = np.linalg.norm(ce - OJO * (1, 1, -1), axis=1) < .30
    F = F[q]
    nn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    ar = np.linalg.norm(nn, axis=1)
    i = r.choice(len(F), cuantos, p=ar / ar.sum())
    b = r.dirichlet((1, 1, 1), cuantos)
    P = (V[F[i]] * b[..., None]).sum(1)
    N = nn[i] / ar[i, None]
    o = P * (1, 1, -1) - OJO
    ro = np.linalg.norm(o, axis=1)
    e = o @ G_OJO
    k = ro > R_OJO + .0125
    P, N, o, ro, e, i, b = P[k], N[k], o[k], ro[k], e[k], i[k], b[k]
    d = np.c_[-.92 * np.ones(len(P)), -.25 - .6 * np.clip(-.12 - P[:, 1], 0, .3) / .3, np.zeros(len(P))]
    rad = o / ro[:, None] * (1, 1, -1)
    w = np.exp(-((ro - R_OJO) / .050) ** 2)[:, None]
    d = d * (1 - .6 * w) + rad * w * .9                                                       # alrededor del ojo, el pelo sale en corona
    d = d - N * (d * N).sum(1)[:, None]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    d = d + .30 * N + .16 * r.normal(size=d.shape)
    la = r.uniform(.014, .030, len(P)) * (1 - .45 * w[:, 0])
    t = np.linspace(0, 1, 4)[None, :, None]
    Q = P[:, None] + d[:, None] * la[:, None, None] * t - N[:, None] * (la[:, None, None] * .12 * t ** 2)
    h = bpy.data.hair_curves.new('capa')
    h.add_curves([4] * len(P))
    h.position_data.foreach_set('vector', mu(Q.reshape(-1, 3)).astype(np.float32).ravel())
    a = h.attributes.new('radius', 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.tile(.00024 * np.array((1, .9, .65, .25)), len(P)).astype(np.float32))
    c = (C[F[i]] * b[..., None]).sum(1) * r.uniform(.65, 1.5, len(P))[:, None]
    a = h.attributes.new('tono', 'FLOAT_COLOR', 'CURVE')
    a.data.foreach_set('color', np.c_[np.clip(c, 0, 1), np.ones(len(c))].astype(np.float32).ravel())
    ob = bpy.data.objects.new('melena', h)
    bpy.context.scene.collection.objects.link(ob)
    K.pon(ob, K.material('pelo', rug=.5, atributo='tono', brillo=.3), 1)


def toma(ruta, W, H, muestras, clave='quieta', acerca=None):
    from comun import K, bl, nueva
    import bpy
    import lodge as LO
    from gente import area
    t0 = time.time()
    LO.vacia()
    z = acerca[2] if acerca else 1.0
    viste(clave, pelos=(0, 210000, 150000)[(z > 2) * 1 + (z > 12) * 1], cerca=(z > 2) * 1 + (z > 12) * 1, tocado=z < 12)
    # el sol de la mañana, por la izquierda y desde detrás de la cámara; el cielo rellena de azul
    LO.sol(np.array((.62, -.42, -.66)), 4.2, (1.0, .90, .74), .8)
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = (.30, .42, .70, 1), .75
    # lo que se mira en el ojo: la montaña que la mula tapa
    im = bpy.data.images.load(os.path.abspath('../../cache/t_valle.png'))
    e = al_mundo(np.array([OJO * (1, 1, -1)]))[0]
    cam = dict(LO.CAM, W=W, H=H)
    ojo = np.array(cam['ojo'])
    f = (ojo - e) / np.linalg.norm(ojo - e)
    u = np.cross((0, 1, 0), f); u /= np.linalg.norm(u)
    v = np.cross(f, u)
    c, an = e + f * 1.6 + v * .55, 2.7
    al = an * im.size[1] / im.size[0]
    Q = np.array([c - u * an - v * al, c + u * an - v * al, c + u * an + v * al, c - u * an + v * al])
    o = nueva('espejo', bl(Q), [[0, 1, 2, 3]])
    uv = o.data.uv_layers.new(name='uv')
    uv.data.foreach_set('uv', np.array([(0, 0), (1, 0), (1, 1), (0, 1)], np.float32).ravel())        # el reflejo le da la vuelta: ya va vuelta
    m = bpy.data.materials.new('espejo')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    i_, em, sa = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial')
    i_.image = im
    em.inputs['Strength'].default_value = 5.0
    nt.links.new(i_.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], sa.inputs[0])
    o.data.materials.append(m)
    o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_transmission = False
    if acerca:
        cam = LO.acercada(cam, *acerca)
    LO.camara(cam['ojo'], cam['mira'], cam['lente'], W, H, cam['corr'])
    o.hide_render = False
    o.name = 'suelo'                                                                       # para que no se exporte como parte de ella
    from montanero import exporta, marco
    exporta(ruta + '.npz', cam)
    marco(ruta + '.npz')
    LO.pases(os.path.abspath(ruta + '.exr'), muestras)
    print(ruta, f'{time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__' and sys.argv[1] == 'toma':
    a = sys.argv
    toma(a[2], int(a[3]), int(a[4]), int(a[5]), a[6] if len(a) > 6 else 'quieta', tuple(map(float, a[7].split(','))) if len(a) > 7 else None)

if __name__ == '__main__' and sys.argv[1] == 'gris':
    sys.path.insert(0, '..')
    import cv2
    import raster as RA
    t0 = time.time()
    V, F = malla(.009)
    Vs, Fs = [V], [F]
    k = len(V)
    for s in (1, -1):
        v, f = oreja(s)
        f = np.array([q for g in f for q in ((g[0], g[1], g[2]), (g[0], g[2], g[3]))])
        Vs.append(v); Fs.append(f + k); k += len(v)
    for s in (1, -1):
        g, h = np.meshgrid(np.linspace(0, np.pi, 16), np.arange(24) / 24 * 2 * np.pi, indexing='ij')
        v = OJO * (1, 1, s) + R_OJO * np.stack([np.sin(g) * np.cos(h), np.cos(g), np.sin(g) * np.sin(h)], -1).reshape(-1, 3)
        f = np.array([q for i in range(15) for j in range(24) for q in ((i * 24 + j, i * 24 + (j + 1) % 24, (i + 1) * 24 + (j + 1) % 24), (i * 24 + j, (i + 1) * 24 + (j + 1) % 24, (i + 1) * 24 + j))])
        Vs.append(v); Fs.append(f + k); k += len(v)
    V, F = np.vstack(Vs) * L, np.vstack(Fs)
    print(len(V), f'{time.time() - t0:.1f} s')
    o = []
    m = V3(.22, -.13, 0) * L / .6 * .6
    for az, el, dis, lente in ((90, 0, 2.6, 85), (52, 6, 2.6, 85), (10, 8, 2.6, 85), (72, 10, 1.1, 90)):
        a, e = np.radians(az), np.radians(el)
        tgt = m if dis > 2 else OJO * L + V3(.03, -.01, 0)
        ojo = tgt + dis * V3(np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e))
        cam = RA.CamaraB(900, 760, tuple(ojo), tuple(tgt), lente, (0, 0))
        o.append(np.clip(RA.gris(cam, V.astype(np.float32), F, (.4, .75, .5)), 0, 255).astype(np.uint8))
    cv2.imwrite('../../salida/p.jpg', np.vstack([np.hstack(o[:2]), np.hstack(o[2:])]))
