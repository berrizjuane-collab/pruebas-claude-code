"""buhl.py — la noche del 3 al 4 de julio de 1953: un hombre de pie en una repisa, agarrado a la roca, y un hueco a su lado.

    python3 maniqui.py buhl ../../salida/pose.png        → la pose, en arcilla
    python3 buhl.py cose buhl|nadie anorak|pantalon
    python3 buhl.py monta ../../salida/buhl.exr W H muestras [cara|mano1|mano2|torso|botas]

Lo que la web cuenta y aquí se respeta: sin tienda, sin saco, sin cuerda, sin oxígeno y sin piolet (lo dejó arriba).
Es una interpretación, no un retrato: ni la cara ni los colores salen de fotografías.
"""
import sys

from alpinista import *

QUIEN['buhl'] = dict(
    formas={'macrodetails/caucasian-male-young': 0.62, 'macrodetails/caucasian-male-old': 0.38,
            'macrodetails/universal-male-young-averagemuscle-averageweight': 0.35, 'macrodetails/universal-male-young-averagemuscle-minweight': 0.65,
            'head/head-age-incr': 0.45, 'head/head-fat-decr': 0.8, 'head/head-rectangular': 0.35, 'forehead/forehead-temple-decr': 0.5,
            **{f'cheek/{q}-cheek-volume-decr': 1.0 for q in 'lr'}, **{f'cheek/{q}-cheek-bones-incr': 0.6 for q in 'lr'},
            **{f'eyes/{q}-eye-bag-incr': 0.9 for q in 'lr'}, **{f'eyes/{q}-eye-bag-out': 0.5 for q in 'lr'}, **{f'eyes/{q}-eye-scale-decr': 0.15 for q in 'lr'},
            'mouth/mouth-laugh-lines-in': 0.7, 'mouth/mouth-lowerlip-volume-decr': 0.6, 'mouth/mouth-upperlip-volume-decr': 0.7,
            'nose/nose-hump-incr': 0.55, 'nose/nose-scale-horiz-decr': 0.35, 'chin/chin-bones-incr': 0.4,
            CARA + 'mouth-open': 0.28, CARA + 'eyebrows-left-inner-up': 0.9, CARA + 'eyebrows-right-inner-up': 0.75,
            CARA + 'eye-left-closure': -0.10, CARA + 'eye-right-closure': -0.10},
    anorak=(0.36, 0.30, 0.21), pantalon=(0.125, 0.130, 0.150), gorro=(0.30, 0.075, 0.060), bufanda=(0.40, 0.34, 0.27), guante=(0.30, 0.17, 0.085))

LEAN = 0.16                                                # la pared se echa hacia atrás: metros por metro
SUELO = -0.86


def pared(x, y):
    """profundidad media de la roca en (x, y), sin detalle"""
    return -0.235 - LEAN * (np.asarray(y, float) - 0.3) - 0.10 * np.asarray(x, float)


def pose(c):
    p = {'root': [('g', X, -3), ('g', Y, 20), ('g', Z, -2)], 'spine05': [('g', X, 2), ('g', Z, 1)], 'spine04': [('g', X, 3), ('g', Z, 2)], 'spine03': [('g', X, 6), ('g', Y, 2), ('g', Z, 2)],
         'spine02': [('g', X, 7), ('g', Y, 2), ('g', Z, 1)], 'spine01': [('g', X, 5), ('g', Y, 2)],
         'neck01': [('g', X, 3), ('g', Y, 6)], 'neck02': [('g', X, -2), ('g', Y, 7)], 'neck03': [('g', X, -5), ('g', Y, 8)], 'head': [('g', X, -6), ('g', Y, 9), ('g', Z, 6)],
         'clavicle.R': [('g', Z, -7), ('g', Y, 6)], 'clavicle.L': [('g', Z, 5), ('g', Y, -4)]}
    d, dl, _ = dedos(c, 'L', {2: (14, 24, 16), 3: (16, 28, 18), 4: (20, 28, 18), 5: (22, 28, 18)}, abre=(4, 6, 1, -5, -10), pulgar=(-6, 6, 6))
    p.update(d)
    d, dr, _ = dedos(c, 'R', {2: (34, 58, 30), 3: (36, 60, 30), 4: (38, 60, 30), 5: (40, 58, 30)}, abre=(0, 3, 0, -3, -6), pulgar=(4, 14, 14))
    p.update(d)
    c.posa(p)
    cad = 0.5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
    a, b = np.array((0.125, SUELO + 0.085, 0.085)), np.array((-0.120, SUELO + 0.085, 0.000))
    r = np.array((-0.012, SUELO + 0.085 + 0.768, -0.062)) - cad
    p = piernas(c, p, r, {'L': (a, (0.30, 0.1, 1)), 'R': (b, (-0.25, 0.1, 1))})
    p['foot.L'], p['foot.R'] = [('a', (0.34, -0.46, 0.84))], [('a', (-0.34, -0.46, 0.84))]
    # la mano derecha, en un canto por encima del hombro; la izquierda, abajo, abierta contra la roca, del lado del hueco
    mr, ml = np.array((-0.345, 0.690, 0)), np.array((0.430, 0.115, 0))
    mr[2], ml[2] = pared(*mr[:2]) + 0.115, pared(*ml[:2]) + 0.090
    p = brazos(c, p, r, {'R': (mr, (-0.75, -0.75, 0.45)), 'L': (ml, (0.75, -0.2, 0.35))})
    p = orienta(c, p, r, 'R', (0.10, 0.93, -0.25), (-0.10, 0.20, 1.0), dr)
    p = orienta(c, p, r, 'L', (0.42, -0.86, -0.20), (0.15, 0.12, 1.0), dl)
    c.posa(p, 1.0, r)
    return p, r


CAM = dict(ojo=(0.95, 0.62, 3.75), mira=(0.56, 0.275, -0.05), foco=62)


def pose_nadie(c):
    """el que no estaba: de pie, a su derecha en el cuadro, vuelto hacia él. Solo se usa su contorno"""
    p = {'root': [('g', X, -7), ('g', Y, -14), ('g', Z, 3)], 'spine04': [('g', X, 3), ('g', Z, 2)], 'spine03': [('g', X, 4)], 'spine02': [('g', X, 5)], 'spine01': [('g', X, 4)],
         'neck01': [('g', X, 3), ('g', Y, -12)], 'neck02': [('g', X, 0), ('g', Y, -15)], 'neck03': [('g', X, -2), ('g', Y, -15)], 'head': [('g', X, -2), ('g', Y, -16), ('g', Z, 4)]}
    for l in 'LR':
        d, *_ = dedos(c, l, {k: (22, 28, 16) for k in (2, 3, 4, 5)}, pulgar=(4, 10, 8))
        p.update(d)
    c.posa(p)
    cad = 0.5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
    r = np.array((XN, SUELO + 0.085 + 0.800, -0.120)) - cad
    p = piernas(c, p, r, {'L': ((XN + 0.13, SUELO + 0.085, -0.01), (0.2, 0.1, 1)), 'R': ((XN - 0.12, SUELO + 0.085, 0.03), (-0.2, 0.1, 1))})
    p['foot.L'], p['foot.R'] = [('a', (0.25, -0.46, 0.84))], [('a', (-0.30, -0.46, 0.84))]
    p = brazos(c, p, r, {'R': ((XN - 0.27, 0.02, 0.08), (-0.8, -0.3, -0.5)), 'L': ((XN + 0.30, 0.00, 0.04), (0.8, -0.3, -0.5))})
    c.posa(p, 1.0, r)
    return p, r


XN = 0.665
QUIEN['nadie'] = dict(QUIEN['buhl'], formas={'macrodetails/caucasian-male-young': 1.0, 'macrodetails/universal-male-young-averagemuscle-averageweight': 1.0})
QUE = dict(buhl=pose, nadie=pose_nadie)


def atrezo():
    n = 40
    x, y = np.meshgrid(np.linspace(-2.2, 1.6, n), np.linspace(SUELO, 2.2, n))
    V = np.stack([x, y, pared(x, y)], -1).reshape(-1, 3)
    F = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(n - 1) for j in range(n - 1)]
    K.pon(nueva('pared', bl(V), F), K.material('p', (.35, .3, .3), .9), 7)
    V = np.array([(-2.2, SUELO, -0.3), (1.6, SUELO, -0.3), (1.6, SUELO, 0.26), (-2.2, SUELO, 0.26), (1.6, SUELO - 1, 0.3), (-2.2, SUELO - 1, 0.3)])
    K.pon(nueva('repisa', bl(V), [[0, 3, 2, 1], [3, 5, 4, 2]], False), K.material('p', (.5, .5, .55), .9), 7)


# ------------------------------------------------------------------ la roca
def _rejilla(X_, Y_, cx, cy, r):
    g = r.random((int(np.ptp(Y_) / cy) + 6, int(np.ptp(X_) / cx) + 6)).astype(np.float32)
    import cv2
    return cv2.remap(g, ((X_ - X_.min()) / cx + 1.5).astype(np.float32), ((Y_ - Y_.min()) / cy + 1.5).astype(np.float32), cv2.INTER_CUBIC) - 0.5


def _lajas(X_, Y_, tam, est, inc, sube, r):
    """bloques de gneis: celdas alargadas según la foliación, cada una con su plano → (altura, junta 0..1)"""
    from scipy.spatial import cKDTree
    c_, s_ = np.cos(inc), np.sin(inc)
    a, b = (X_ * c_ + Y_ * s_) / (tam * est), (-X_ * s_ + Y_ * c_) / tam
    a = a + 0.22 * _rejilla(X_, Y_, tam * 1.1, tam * 0.7, r) * 2
    b = b + 0.22 * _rejilla(X_, Y_, tam * 0.9, tam * 0.8, r) * 2
    n = int((np.ptp(a) + 2) * (np.ptp(b) + 2))
    P = np.c_[r.uniform(a.min() - 1, a.max() + 1, n), r.uniform(b.min() - 1, b.max() + 1, n)]
    d, i = cKDTree(P).query(np.c_[a.ravel(), b.ravel()], k=2)
    i0 = i[:, 0]
    al, gx, gy = r.uniform(-1, 1, n), r.normal(0, 0.75, n), r.normal(0, 0.75, n)
    h = al[i0] + gx[i0] * (a.ravel() - P[i0, 0]) + gy[i0] * (b.ravel() - P[i0, 1])
    return (sube * h).reshape(X_.shape).astype(np.float32), ss(0.11, 0.0, d[:, 1] - d[:, 0]).reshape(X_.shape).astype(np.float32)


def roca(paso=0.0075, seed=1953):
    """pared, repisa y vacío: un solo pliegue de roca. La nieve se queda donde puede"""
    import cv2
    r = np.random.default_rng(seed)
    y1 = 2.5
    per = [(y1, 0.0)]                                                        # perfil: baja por la pared, sale por la repisa y cae
    alto = np.arange(y1, SUELO + 0.05, -paso)
    A = np.c_[alto, pared(0, alto)]
    zf = float(pared(0, SUELO + 0.05))
    t = np.linspace(0, np.pi / 2, 14)
    B = np.c_[SUELO + 0.05 - 0.05 * np.sin(t), zf + 0.05 * (1 - np.cos(t))]
    C = np.c_[np.full(int(0.40 / paso), SUELO), zf + 0.05 + np.arange(int(0.40 / paso)) * paso]
    q = np.linspace(0, np.pi / 2, 16)
    D = np.c_[SUELO - 0.07 * (1 - np.cos(q)), C[-1, 1] + 0.07 * np.sin(q)]
    ab = np.arange(0, 2.2, paso)
    E = np.c_[D[-1, 0] - ab, D[-1, 1] + 0.10 * ab]
    pr = np.concatenate([A, B[1:], C[1:], D[1:], E[1:]])
    tg = np.gradient(pr, axis=0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    no = np.c_[tg[:, 1], -tg[:, 0]]                                         # hacia fuera de la roca
    for k in range(30):
        no[1:-1] = (no[1:-1] + no[:-2] + no[2:]) / 3
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]
    x = np.arange(-2.7, 2.7, paso)
    X_, S_ = np.meshgrid(x, -s)
    yy = pr[:, 0][:, None] + 0 * X_
    h1, j1 = _lajas(X_, S_, 0.42, 2.0, 0.50, 0.080, r)
    h2, j2 = _lajas(X_, S_, 0.16, 2.4, 0.55, 0.026, r)
    h3, j3 = _lajas(X_, S_, 0.055, 2.6, 0.60, 0.0075, r)
    d = h1 + h2 + h3 - 0.030 * j1 - 0.012 * j2 + 0.07 * _rejilla(X_, S_, 0.9, 0.8, r) + 0.006 * _rejilla(X_, S_, 0.05, 0.03, r) + 0.004 * _rejilla(X_, S_, 0.018, 0.012, r)
    d = cv2.GaussianBlur(d.astype(np.float32), (0, 0), 0.55)
    xd = 1.07 - 0.22 * np.maximum(yy - 0.15, 0)                             # donde la roca dobla, la malla se estira: menos detalle
    d = d + (cv2.GaussianBlur(d, (0, 0), 7.0) - d) * ss(xd - 0.20, xd - 0.02, X_)
    rep = ss(0.55, 0.95, no[:, 0])[:, None] * np.ones_like(X_)              # la repisa
    d = d * (1 - 0.72 * rep)
    # detrás del hombre la roca se hunde un poco: es donde ha encajado la espalda
    cu = np.exp(-(((X_ + 0.02) / 0.34) ** 4 + ((yy - 0.05) / 0.62) ** 4))
    d = d - (np.maximum(d, -0.02) + 0.02) * cu * 0.85
    Y_ = yy + d * no[:, 0][:, None]
    Z_ = pr[:, 1][:, None] - 0.10 * X_ + d * no[:, 1][:, None]
    # a la derecha la roca dobla y se acaba: más allá solo hay aire
    xc = 1.05 - 0.22 * np.maximum(yy - 0.15, 0) + 0.10 * np.maximum(-yy - 0.9, 0) + 0.34 * _rejilla(X_ * 0, S_, 0.5, 0.34, r)[:, :1] + 0.5 * cv2.GaussianBlur(h1, (0, 0), 9.0)
    Z_ = Z_ - 14.0 * np.maximum(X_ - xc, 0) ** 1.3
    P = np.stack([X_, Y_, Z_], -1)
    du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0)
    N = np.cross(du, -dv)
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    ny = cv2.GaussianBlur(N[..., 1].astype(np.float32), (0, 0), 2.5)
    # nieve: en la repisa, en los rellanos y en las juntas; hielo fino pegado a barlovento
    ru = _rejilla(X_, S_, 0.25, 0.18, r) + 0.5 * _rejilla(X_, S_, 0.07, 0.05, r)
    ni = ss(0.55, 0.63, ny + 0.36 * ru) + 0.20 * ss(0.5, 0.9, j1 + 0.8 * ru) * ss(0.02, 0.25, ny)
    ni = np.clip(np.maximum(ni, ss(0.40, 0.50, rep + 0.40 * ru - 0.25)), 0, 1)
    ni = ni * (1 - ss(0.62, 0.85, X_) * (yy > SUELO + 0.25))                  # hacia el canto el viento no deja nada
    gr = cv2.GaussianBlur(ni.astype(np.float32), (0, 0), 3.0)
    P = P + (0.030 * gr * (0.6 + ru))[..., None] * N * (gr > 0.05)[..., None]
    # el color del gneis: bandas claras y oscuras según la foliación, y óxido
    f = (-X_ * np.sin(0.55) + S_ * np.cos(0.55))
    ba = _rejilla(f, 0 * f + S_ * 0.05, 0.035, 0.4, r) + 0.7 * _rejilla(f, S_ * 0.05, 0.10, 0.4, r)
    ox = ss(0.10, 0.42, _rejilla(X_, S_, 0.5, 0.35, r) + 0.4 * _rejilla(X_, S_, 0.09, 0.07, r))
    C_ = np.array((0.205, 0.180, 0.170)) * (1 + 0.55 * ba)[..., None]
    C_ = C_ + (np.array((0.27, 0.150, 0.090)) - C_) * (0.55 * ox)[..., None]
    C_ = C_ * (1 - 0.55 * np.clip(0.7 * j1 + 0.6 * j2 + 0.3 * j3, 0, 1))[..., None]
    C_ = np.clip(C_, 0.02, 0.9) + (np.array((0.80, 0.83, 0.88)) - C_) * ni[..., None]
    nf, nc = X_.shape
    i, j = np.meshgrid(np.arange(nf - 1), np.arange(nc - 1), indexing='ij')
    k = (i * nc + j).ravel()
    F = np.stack([k, k + nc, k + nc + 1, k + 1], 1)
    me = bpy.data.meshes.new('roca')
    V = bl(P.reshape(-1, 3)).astype(np.float32)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32))
    me.update(calc_edges=True); me.validate()
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    o = bpy.data.objects.new('roca', me)
    bpy.context.scene.collection.objects.link(o)
    K.colorea(o, C_.reshape(-1, 3))
    K.pon(o, K.material('gneis', rug=0.78, atributo='tono', brillo=0.28, relieve=((420, 0.0012), (120, 0.003)), tinte=0.18), 7)
    return P


def toca(P, x, y, ancho=0.05):
    """profundidad de la roca ya esculpida alrededor de (x, y)"""
    q = (np.abs(P[..., 0] - x) < ancho) & (np.abs(P[..., 1] - y) < ancho)
    return float(np.percentile(P[..., 2][q], 75))


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    q = 'nadie' if 'nadie' in sys.argv else 'buhl'
    c = Cuerpo(QUIEN[q]['formas'])
    QUE[q](c)
    if q == 'nadie':                                                         # solo el contorno
        bg[1].default_value = 1.0
        viste_a(c, q, 'noche_nadie', capucha=False, bulto=False, bufanda=False)
    else:
        bg[0].default_value, bg[1].default_value = (0.15, 0.25, 0.70, 1), 0.24
        if not set(sys.argv) & {"cara", "mano1", "mano2", "torso"}:
            roca()
        viste_a(c, q, 'noche_buhl', mira=(0.66, 0.70, 0.55), capucha=False, gaf=1.0, bulto=False, frio=0.45, vello=(0.62, 0.0055, (0.105, 0.066, 0.040)), escarcha=0.10)
        te = '../../cache/noche_buhl_anorak.npz'
        fuera = lambda R: ~((np.abs(R[:, 0]) < 0.105) & (R[:, 1] > 0.285) & (R[:, 1] < 0.425) & (R[:, 2] > 0))
        for q_, g in ((fuera, 0.0075), (lambda R: fuera(R) | (R[:, 1] < 0.385), 0.012)):      # el bolsillo grande del pecho y su solapa
            b = viste(te, K.material('bolsillo', QUIEN['buhl']['anorak'], 0.78, brillo=0.2, relieve=((700, 0.0005), (55, 0.0035)), tinte=0.16), 2, g, 1, q_)
            b.modifiers['g'].offset = 1.0
        sol((-0.95, -0.03, -0.34), 3.3, (1.0, 0.60, 0.33), 4.0)               # el alba, rasante, desde el lado del hueco
        sol((0.50, -0.72, -0.50), 0.50, (0.50, 0.72, 1.0), 2.0)               # lo que queda de luna
    o = np.array(CAM['ojo'], float)
    cam = dict(CAM)
    for k, b, f in (('cara', 'head', 120), ('mano1', 'finger3-1.R', 120), ('mano2', 'finger3-1.L', 120), ('botas', 'foot.L', 90), ('torso', 'spine02', 60)):
        if k in sys.argv:
            h = c.punto(b) + ((0, 0.03, 0.05) if k == 'cara' else (0, 0, 0))
            cam = dict(ojo=h + (o - h) * 0.55, mira=h, foco=f)
    camara(**cam, W=W, H=H)
    pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        c = Cuerpo(QUIEN[sys.argv[2]]['formas'])
        p, r = QUE[sys.argv[2]](c)
        HZ.CINTURA, HZ.HOLGURA, HZ.RECTO = 0.05, 1.12, 1.0                                  # cotón recio y holgado, sin ceñir
        HZ.TELAS.update(dobla=0.5, tenso=14)
        asentada(c, p, r, 'noche_' + sys.argv[2], sys.argv[3], cuadros=30, sosten=0.06, encoge=0.05)
    elif sys.argv[1] == 'monta':
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
