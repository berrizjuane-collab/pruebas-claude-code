"""danza.py — los danzantes de Pang Lhabsol, vestidos: brocado, delantal, mangas de campana y máscara con corona de cráneos.

    python3 danza.py cuadro 24.0 1920 SALIDA.exr [muestras]     un instante de la pieza
    python3 danza.py todo 1920 CARPETA i n                      las posturas que le tocan al trabajador i de n
"""
import sys

import baile as BA
from equipo import _mat
from baile import *
from piezas import pases
from scipy.ndimage import map_coordinates

lin = lambda *h: tuple(((q / 255 + .055) / 1.055) ** 2.4 if q > 10 else q / 255 / 12.92 for q in h)
LACA, TURQ, ORO, PLATA, CEB, NOCHE, HUESO = lin(154, 46, 37), lin(50, 140, 134), lin(201, 156, 66), lin(195, 200, 206), lin(216, 188, 132), lin(28, 34, 62), lin(236, 226, 206)
FRANJAS = np.array([ORO, LACA, HUESO, TURQ, CEB, NOCHE])
SUELO = -.845
#              falda  túnica  collar  máscara  cejas  espejo
TRAJES = dict(
    a=(TURQ, NOCHE, LACA, lin(40, 92, 128), ORO), b=(NOCHE, LACA, TURQ, lin(226, 214, 190), lin(176, 60, 40)), rojo=(LACA, lin(110, 26, 24), NOCHE, lin(168, 48, 34), ORO),
    c=(lin(170, 120, 50), TURQ, LACA, lin(60, 110, 70), ORO), d=(lin(96, 40, 70), lin(170, 120, 50), NOCHE, lin(206, 160, 70), LACA))


def _pinta(o, C):
    from equipo import _color
    _color(o, C)


_m = {}


def tejido(nombre='brocado', rug=.62, sheen=.35, brillo=.35):
    m = _mat(nombre, rug=rug, atributo='col', sheen=sheen, brillo=brillo, tejido=420)
    return m


def fina(V, n=(144, 40), kx=3, ky=3):
    """la falda simulada, más fina: cúbica a lo largo y periódica a lo ancho → (V, θ, s, caras)"""
    A = V.reshape(n[1], n[0], 3)
    ny, nx = (n[1] - 1) * ky + 1, n[0] * kx
    j, i = np.meshgrid(np.arange(nx) / kx, np.arange(ny) / ky)
    A = np.concatenate([A[:, -4:], A, A[:, :4]], 1)
    B = np.stack([map_coordinates(A[..., k], [i, j + 4], order=3, mode='nearest') for k in range(3)], -1)
    k = (np.arange(ny - 1)[:, None] * nx + np.arange(nx)[None]).ravel()
    q = (np.arange(ny - 1)[:, None] * nx + (np.arange(nx)[None] + 1) % nx).ravel()
    return B.reshape(-1, 3), (j / n[0] * 2 * np.pi).ravel(), (i / (n[1] - 1)).ravel(), np.stack([k, q, q + nx, k + nx], 1), (ny, nx)


def rosetas(a, b, col, oro=ORO, k=.75):
    """medallones de brocado, al tresbolillo. a, b: coordenadas en la tela, en medallones"""
    f = np.floor(b)
    x, y = (a + .5 * (f % 2)) % 1 - .5, b - f - .5
    r, t = np.hypot(x, y), np.arctan2(y, x)
    p = np.clip(((.30 + .07 * np.cos(6 * t)) - r) / .05, 0, 1) * np.clip((r - .14) / .05, 0, 1) + np.clip((.08 - r) / .04, 0, 1)
    return np.asarray(col) + (np.asarray(oro) - np.asarray(col)) * (k * np.clip(p, 0, 1))[:, None]


def bandas(q, C, m, veces=1.0):
    """cinco colores en franjas, con un hilo de oro entre ellas. q: 0..1 dentro de la cenefa"""
    x = np.clip(q, 0, .999) * 6 * veces
    k = np.floor(x).astype(int) % 6
    B = FRANJAS[k]
    h = (np.abs(x - np.round(x)) < .10)[:, None]
    B = np.where(h, np.array(ORO) * .8, B)
    return np.where(m[:, None], B, C)


def mascara_cham():
    """una máscara de talla, en los ejes de la cabeza (dm, centro en los ojos): cejas de llama, ojos saltones, boca abierta y cinco cráneos"""
    P = []
    n, m = 96, 72
    f, a = np.meshgrid(np.linspace(-np.pi, np.pi, n, endpoint=False), np.linspace(-np.pi / 2 + .02, np.pi / 2 - .02, m))
    q = np.stack([np.sin(f) * np.cos(a), np.sin(a), np.cos(f) * np.cos(a)], -1).reshape(-1, 3)
    p = np.sign(q) * np.abs(q) ** .86 * (1.28, 1.52, 1.22)
    x, y, fr = np.abs(p[:, 0]), p[:, 1], np.clip(q[:, 2] * 2.2, 0, 1)
    g = lambda cx, cy, sx, sy: np.exp(-((x - cx) / sx) ** 2 - ((y - cy) / sy) ** 2)
    ceja = np.exp(-((y - .52 - .42 * np.clip(x - .15, 0, 1) + .55 * np.clip(x - .75, 0, 1)) / .13) ** 2) * np.clip((x - .02) / .15, 0, 1) * np.clip((1.10 - x) / .2, 0, 1)
    boca = np.clip(1.25 - np.hypot(x / .62, (y + .74 - .16 * x ** 2) / .27), 0, 1)
    labio = np.exp(-((np.hypot(x / .74, (y + .74 - .16 * x ** 2) / .38) - 1) / .16) ** 2)
    d = .30 * ceja - .10 * g(.46, .20, .30, .22) + .50 * g(0, -.05, .17, .30) + .26 * g(.20, -.22, .13, .13) + .26 * g(.70, -.22, .26, .24) + .20 * g(0, -1.25, .35, .2) + .13 * labio - .40 * np.clip(boca * 2, 0, 1)
    p = p + q * (d * fr)[:, None]
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)] + [list(range(n))[::-1], [(m - 1) * n + j for j in range(n)]]
    P.append(('cara', p, F, dict(ceja=np.clip(ceja * 1.6 * fr - .25, 0, 1), boca=np.clip(boca * 3 * fr, 0, 1), labio=np.clip(labio * 1.5 - .5, 0, 1) * fr, pelo=np.clip((-q[:, 2] + .05) * 3, 0, 1), mej=g(.70, -.22, .2, .18) * fr)))
    u = np.stack([np.sin(f) * np.cos(a), np.sin(a), np.cos(f) * np.cos(a)], -1)[::3, ::4].reshape(-1, 3)
    nn, mm = 24, 24
    Fe = [[i * nn + j, i * nn + (j + 1) % nn, (i + 1) * nn + (j + 1) % nn, (i + 1) * nn + j] for i in range(mm - 1) for j in range(nn)]
    for s in (-1, 1):
        P.append(('ojo', u * .29 + (s * .47, .20, 1.13), Fe, None))
        P.append(('negro', u * (.165, .165, .12) + (s * .45, .15, 1.325), Fe, None))
        for xx, l in ((.50, .30), (.30, .16)):
            P.append(('hueso', np.array([(s * xx - .06, -.60, 1.22), (s * xx + .06, -.60, 1.22), (s * xx, -.60, 1.34), (s * xx, -.60 - l, 1.30)]), [[0, 1, 2], [0, 3, 1], [1, 3, 2], [2, 3, 0]], None))
    for x0 in np.linspace(-.34, .34, 6):
        P.append(('hueso', u[:, :] * (.055, .07, .05) + (x0, -.585, 1.27), Fe, None))
    # la corona: aro de oro, cinco cráneos y llamas entre ellos
    t = np.linspace(-1.45, 1.45, 40)
    aro = np.stack([1.30 * np.sin(t), .98 + .10 * np.cos(t), 1.20 * np.cos(t)], -1)
    V, G = barrido(aro, elipse(.07, .13, 10), np.tile((0., 1., 0.), (40, 1)))
    P.append(('oro', V, G, None))
    for k in range(5):
        b = (k - 2) * .60
        c0 = np.array((1.32 * np.sin(b), 1.36 + .12 * np.cos(b * 1.2), 1.22 * np.cos(b)))
        R = giro((0, 1, 0), np.degrees(b))
        P.append(('hueso', (u * (.25, .27, .25)) @ R.T + c0, Fe, None))
        P.append(('hueso', (u * (.15, .13, .17) + (0, -.24, .06)) @ R.T + c0, Fe, None))
        for s in (-1, 1):
            P.append(('negro', (u * .072 + (s * .095, .0, .21)) @ R.T + c0, Fe, None))
        c1 = c0 + (0, .30, 0)
        P.append(('oro', np.array([c1 + R @ np.array(v) for v in ((-.13, 0, 0), (.13, 0, 0), (0, 0, .09), (0, .46, 0), (0, 0, -.09))]), [[0, 2, 3], [2, 1, 3], [1, 4, 3], [4, 0, 3]], None))
    return P


MASC = None


def pon_mascara(c, col, ceja, mats, T):
    global MASC
    MASC = MASC or mascara_cham()
    o0 = (c.cabeza['eye.L'] + c.cabeza['eye.R']) / 2 + (0, .08, -.62)
    grupos = {}
    for tipo, V, F, a in MASC:
        W_ = T(M((V + o0) @ c.R['head'].T + c.t['head']))
        if tipo == 'cara':
            o = E.malla('mascara', W_, F, mats['laca'], sub=0)
            C = np.tile(np.array(col, float), (len(V), 1))
            for k, q in (('mej', np.array(col) * 1.35), ('pelo', np.array((.012, .010, .012))), ('ceja', np.array(ceja)), ('labio', np.array(ORO) * .9), ('boca', np.array((.05, .006, .006)))):
                C += (q - C) * a[k][:, None]
            _pinta(o, np.clip(C, 0, 1))
            o.pass_index = 2
        else:
            v, f, n = grupos.setdefault(tipo, [[], [], [0]])
            v.append(W_)
            f += [[i + n[0] for i in q] for q in F]
            n[0] += len(V)
    for tipo, (v, f, n) in grupos.items():
        E.malla(tipo, np.concatenate(v), f, mats[tipo], suave=tipo != 'oro').pass_index = 2


class Traje:
    """las telas simuladas de un baile y las mallas para vestirlas"""

    def __init__(self, nombre, falda=None):
        self.cs = baile(nombre)
        s = SastreVivo(self.cs, nombre)
        self.falda, self.tunica = viva(SastreVivo(baile(falda), falda) if falda else s, 'falda'), viva(s, 'tunica')
        r, _, G = tunica(s)
        self.S, self.G = E.subdivide(len(r), G, 1)
        self.r = self.S @ r
        r = self.r
        t, _ = brazo(r)
        b = es_brazo(r)
        self.t, self.b = t, b
        an = np.arctan2(r[:, 0], r[:, 2] - .1)
        d = np.hypot(r[:, 0], (r[:, 2] - .1) * 1.15) + np.clip(3.9 - r[:, 1], 0, 9) * .62
        self.col = d < 2.28 + .26 * np.cos(4 * an)
        self.colb = (d < 2.28 + .26 * np.cos(4 * an)) & (d > 2.06 + .26 * np.cos(4 * an))
        self.colf = [f for f in self.G if d[f].max() < 2.36 + .26 * np.cos(4 * an[f].mean())]
        self.Fb = [self.cs[0].F[q] for q in self.cs[0].caras('body')]
        self.pier = [f for f in self.Fb if s.r0[f, 1].max() < .5 and np.abs(s.r0[f, 0]).max() < 2.6]
        self.manos = [f for f in self.Fb if np.abs(s.r0[f, 0]).max() > 3.6 and s.r0[f, 1].min() > -.6]

    def en(self, k, L):
        """las mallas en la postura k (puede ser fraccionaria) → telas y un cuerpo con sus huesos"""
        k = round(k, 6)                                                               # 58,9999999 es la 59
        i = int(np.floor(k))
        q = k - i
        i0, i1 = i % L if L else i, (i + 1) % L if L else min(i + 1, len(self.tunica) - 1)
        if L:
            i0, i1 = i0 + 40, i1 + 40 if i1 else 80
        m = lambda A, d=0: A[max(i0 - d, 0)] * (1 - q) + A[max(i1 - d, 0)] * q
        return m(self.falda, len(self.tunica) - len(self.falda)).astype(float), m(self.tunica).astype(float), self.cs[i0 if q < .5 else i1], (self.cs[i0].V * (1 - q) + self.cs[i1].V * q)


def danzante_en(tr, k, L, traje, donde, espejo, mats, vuelta=0.0, talla=1.0):
    """pone en el plató a un danzante vestido. donde: (x, y) en metros. vuelta: grados"""
    fal, tun, c, V = tr.en(k, L)
    cf, ct, cc, cm, cj = TRAJES[traje]
    a = np.radians(vuelta)
    Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    e = np.array((-1 if espejo else 1, 1, 1.))
    T = lambda p: ((np.asarray(p, float) - (0, 0, SUELO)) * talla * e) @ Rz.T + (donde[0], donde[1], 0)
    vol = (lambda F: [f[::-1] for f in F]) if espejo else (lambda F: F)
    # la falda
    v, th, s, F, (ny, nx) = fina(fal)
    F = vol(F.tolist())
    C = rosetas(th / (2 * np.pi) * 22, s * 9.5, np.array(cf), k=.55)
    C = bandas((s - .855) / .145, C, s > .855)
    C[(s > .835) & (s <= .855)] = np.array(ORO) * .9
    o = E.malla('falda', T(v), F, mats['brocado'])
    _pinta(o, C)
    o.pass_index = 3
    # el delantal: un paño aparte, por delante
    dt = np.where(th > np.pi, th - 2 * np.pi, th)
    z = (np.abs(dt) < .56) & (s < .74)
    N = E.normales(v, F) * (-1 if espejo else 1)
    N = N * np.sign((N * (v - v.mean(0)) * (1, 1, 0)).sum()) if True else N
    f2 = [q for q in F if z[q].all()]
    u, f2 = E.recorta(v, f2)
    bor = (np.abs(dt[u]) > .46) | (s[u] > .67)
    C = rosetas(dt[u] * 4.2 + .5, s[u] * 7, np.array(cc), k=.8)
    C = np.where(bor[:, None], np.array(ORO) * .85, C)
    C = np.where(((np.abs(dt[u]) > .50) | (s[u] > .705))[:, None], np.array(ct), C)
    o = E.malla('delantal', T(v[u] + N[u] * .014), f2, mats['brocado'])
    _pinta(o, C)
    o.pass_index = 3
    # la túnica y el collar de nubes
    w = tr.S @ tun
    r, t, b = tr.r, tr.t, tr.b
    C = rosetas(np.where(b, r[:, 2] * 1.6, r[:, 0] * 1.5), np.where(b, t * 4.2, r[:, 1] * 1.5), np.array(ct), k=.45)
    C = bandas((t - 1.52) / .50, C, b & (t > 1.52))
    C[(r[:, 1] < .55) & ~b] = np.array(ORO) * .8
    o = E.malla('tunica', T(w), vol(tr.G), mats['brocado'], sub=1)
    _pinta(o, C)
    o.pass_index = 4
    n = E.normales(w, tr.G)
    n *= np.sign(((w - w[~b].mean(0)) * n)[~b].sum()) or 1
    u, f2 = E.recorta(w, tr.colf)
    an, d = np.arctan2(r[u, 0], r[u, 2] - .1), np.hypot(r[u, 0], (r[u, 2] - .1) * 1.15) + np.clip(3.9 - r[u, 1], 0, 9) * .62
    C = rosetas(an * 2.23, d * 1.15, np.array(cc), k=.8)
    C = np.where(tr.colb[u][:, None], np.array(ORO), C)
    q = E.malla('collar', T(E.suaviza(w[u] + n[u] * .016, f2, 4)), vol(f2), mats['brocado'], sub=1)
    _pinta(q, C)
    q.pass_index = 4
    # la faja
    A = fal.reshape(40, 144, 3)[1]
    ce = A.mean(0)
    B = ce + (A - ce) * 1.10 + (0, 0, .012)
    Vb, Fb = barrido(T(B)[::2], elipse(.007 * talla, .042 * talla, 10), np.tile((0., 0., 1.), (72, 1)), cierra=True)
    o = E.malla('faja', Vb, Fb, mats['faja'])
    o.pass_index = 4
    # manos y botas
    ids, G = E.recorta(V, tr.manos)
    o = E.malla('manos', T(M(V[ids])), vol(G), mats['piel'], sub=1)
    o.pass_index = 1
    ids, G = E.recorta(V, tr.pier)
    o = E.malla('calzas', T(M(V[ids] + E.normales(V[ids], G) * .10)), vol(G), mats['calza'], sub=1)
    o.pass_index = 5
    antes = set(bpy.data.objects)
    for l in 'LR':
        VE.bota(c, l, mats['bota'], mats['suela'], .16, -6.4)
    from mathutils import Matrix
    X = Matrix(((*(Rz[0] * talla * e), donde[0]), (*(Rz[1] * talla * e), donde[1]), (*(Rz[2] * talla), -SUELO * talla), (0, 0, 0, 1)))
    for o in set(bpy.data.objects) - antes:
        o.matrix_world = X @ o.matrix_world
        o.pass_index = 5
    pon_mascara(c, cm, cj, mats, T)


# ------------------------------------------------------------------ quién está dónde en cada segundo de la pieza
_s = lambda a, b, x: float(np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1)))
FRENO = 30.3                                               # desde aquí el tiempo mismo se va parando
KROJO = 28.0                                               # la postura en que la falda es un cono


def k_rojo(t):
    """postura del de rojo: gira a su paso hasta FRENO y luego el tiempo se detiene en el cono"""
    k1 = KROJO - 7.5
    if t < FRENO:
        return max(0.0, k1 - (FRENO - t) * 10)
    x = (t - FRENO) / 1.5
    return k1 + 7.5 * (1 - (1 - min(x, 1)) ** 2)


def reparto(t):
    """→ [(baile, postura, L, traje, (x, y), espejo, vuelta)], de atrás adelante"""
    k = (t - 20.0) * 10
    if t < 19.95:                                                                 # la pareja de nieve, en el momento en que le sube el color
        x = .47 + .55 * _s(18.7, 19.9, t)
        return [('pareja', k + 60, 0, 'a', (-x, 0), 0, 0), ('pareja', k + 60, 0, 'b', (x, 0), 1, 0)]
    ab = _s(26.2, 29.0, t)                                                        # el corro se abre para dejar pasar al de rojo
    G = [('corro', k + 20, 40, 'c', (-3.6 - .3 * ab, 3.6), 0, 14), ('corro', k + 20, 40, 'd', (3.6 + .3 * ab, 3.6), 1, -14),
         ('corro', k, 40, 'a', (-1.02 - 1.55 * ab, .35 * ab), 0, 6 + 14 * ab), ('corro', k, 40, 'b', (1.02 + 1.55 * ab, .35 * ab), 1, -6 - 14 * ab)]
    if t < 28.25:
        G.insert(0, ('corro', k + 20, 40, 'rojo', (0, 5.2), 0, 0))
    else:
        q = _s(28.1, 31.2, t)
        G.insert(3 if q < .7 else 5, ('rojo', k_rojo(t), 0, 'rojo', (0, 5.2 - 6.6 * q), 0, 0))
    return G


OJO, MIRA, LENTE = np.array((0, -5.0, .78)), np.array((0, 0, 1.02)), 32
_tr = {}


def plato(t, W, sal, muestras=20, solo=None):
    E.nuevo(1)
    mats = dict(brocado=tejido(), laca=_mat('laca', rug=.62, atributo='col', brillo=.30), oro=_mat('oro', tuple(np.array(ORO) * 1.1), .34, brillo=.8), hueso=_mat('hueso', HUESO, .5), ojo=_mat('ojo', (.80, .76, .66), .2), negro=_mat('negro', (.01, .008, .01), .3),
                faja=_mat('faja', tuple(np.array(ORO) * .62), .75, tejido=260, sheen=.4), piel=_mat('piel', (.36, .19, .11), .55, sss=.15), bota=_mat('bota', tuple(np.array(LACA) * .75), .8, tejido=300), suela=_mat('suela', (.50, .44, .36), .8), calza=_mat('calza', tuple(np.array(NOCHE) * .8), .85, tejido=300))
    mats['oro'].node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .55
    pts = {}
    for i, (b, k, L, tj, d, es, vu) in enumerate(reparto(t)):
        if solo and tj not in solo:
            continue
        _tr[b] = _tr.get(b) or Traje(b, falda='enpie' if b == 'pareja' else None)
        danzante_en(_tr[b], k, L, tj, d, es, mats, vu)
        pts[tj] = np.array((d[0], d[1], 1.62))
        pts[tj + '_pie'] = np.array((d[0], d[1], 0))
    so = bpy.data.lights.new('sol', 'SUN')
    so.energy, so.color, so.angle = 5.2, (1.0, .74, .47), .02
    o = bpy.data.objects.new('sol', so)
    bpy.context.scene.collection.objects.link(o)
    E.mira(o, np.array((-.80, -.42, .46)), np.zeros(3))
    E.luz((2.5, 5.5, 3.2), (0, 0, 1), 420, 3.0, (.45, .58, 1.0))
    E.ambiente((.20, .27, .50), .75)
    # el suelo devuelve luz cálida, pero no se ve
    s = E.malla('suelo', [(-9, -4, 0), (9, -4, 0), (9, 9, 0), (-9, 9, 0)], [[0, 1, 2, 3]], _mat('patio', (.24, .17, .13), .9))
    s.visible_camera = False
    cam = BA.camara(OJO, MIRA, LENTE)
    np.savez(sal.replace('.exr', '.npz'), t=t, **FI.puntos_en_cuadro(bpy.context.scene, cam, pts))
    pases(sal, W, W * 9 // 16, muestras)


T0, T1 = 20.0, 32.0
if __name__ == '__main__':
    if sys.argv[1] == 'cuadro':
        plato(float(sys.argv[2]), int(sys.argv[3]), os.path.abspath(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 20)
    else:
        W, car, i, n = int(sys.argv[2]), os.path.abspath(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
        os.makedirs(car, exist_ok=True)
        for k in range(-10, int((T1 - T0) * 10) + 1):
            f = os.path.join(car, f'{k:03d}.exr')
            if k % n == i and not os.path.exists(f):
                plato(T0 + k / 10, W, f, 14)
                print(k, flush=True)
