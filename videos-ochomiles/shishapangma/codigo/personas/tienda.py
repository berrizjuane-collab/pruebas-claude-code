"""tienda.py — la orilla: la estepa con su hierba, la tienda negra de los drokpa (una membrana de verdad: mástiles, cumbrera, vientos sobre horcas y estacas),
el cordón de banderas, y los yaks que pacen a lo lejos.

    python3 tienda.py campo salida.npz.exr   → la orilla vacía, con su tienda, tal como la ve la escena
"""
import json
import os
import sys
import time

from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve

from comun import *
from pastora import _haz, trenza
from yak import CA, Yak, pace

HOR, F_ = 404.0, 1873.0
#         a 8 m del agua, el ojo a medio metro: la orilla cae en la fila 540 y el horizonte, más arriba
CAM_O = dict(W=1920, H=1080, ojo=(0, .551, 8.0), mira=(0, .551, -10.0), lente=F_ / 1920 * 36, corr=(0.0, (HOR - 540) / 1920))


def ruido(P, esc, seed=1, oct_=4):
    """ruido suave en el plano, −1..1"""
    q = np.random.default_rng(seed)
    o = np.zeros(len(P))
    am = 1.0
    for k in range(oct_):
        for _ in range(5):
            a = q.uniform(0, 6.28)
            f = 2 ** k / esc * q.uniform(.6, 1.5)
            o += am * np.sin((P[:, 0] * np.cos(a) + P[:, 1] * np.sin(a)) * 6.28 * f + q.uniform(0, 6.28) + 1.3 * np.sin(P[:, 1] * f * 2.1 + k))
        am *= .55
    return o / 7.0


def suelo_y(x, z):
    """la altura de la estepa: un escalón de grava en la orilla y después casi llana"""
    x, z = np.asarray(x, float), np.asarray(z, float)
    P = np.stack([x.ravel(), z.ravel()], 1)
    d = np.maximum(-z.ravel(), 0)
    y = .045 * (1 - np.exp(-d / .5)) + .24 * (1 - np.exp(-d / 26)) + (.030 + .0022 * np.minimum(d, 60)) * ruido(P, 9, 3) * np.minimum(d / 2, 1) + .010 * ruido(P, 1.3, 5) * np.minimum(d / .8, 1)
    return y.reshape(x.shape)


def estepa(n_hierba=90000, seed=2):
    r = np.random.default_rng(seed)
    # el suelo, más fino cuanto más cerca
    d = np.r_[0, np.geomspace(.03, 420, 260)] - .0
    u = np.linspace(-1, 1, 420)
    Z_ = -np.repeat(d[:, None], len(u), 1)
    X_ = u[None] * (8.0 + d[:, None]) * .62
    Y_ = suelo_y(X_, Z_)
    Y_[0] -= .03
    V = np.stack([X_, Y_, Z_], -1).reshape(-1, 3)
    m = len(u)
    F = [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(len(d) - 1) for j in range(m - 1)]
    o = nueva('suelo_', bl(V), F)
    q, e = ruido(V[:, [0, 2]], 2.2, 7), ruido(V[:, [0, 2]], 14, 8)
    tierra = np.array((.215, .165, .105)) + np.array((.060, .050, .036)) * q[:, None] + np.array((.030, .026, .012)) * e[:, None]
    grava = np.array((.25, .245, .25)) + .07 * q[:, None]
    k = np.clip(np.exp(V[:, 2] / .38), 0, 1)[:, None]                          # la franja lavada por el agua, más clara
    K.colorea(o, np.clip(tierra * (1 - k) + grava * k, .01, .8))
    K.pon(o, K.material('suelo_', (.15, .12, .08), .95, atributo='tono', brillo=.1, relieve=((22, .02), (90, .006)), tinte=.25), 9)
    # piedras de la orilla
    Vp, Fp, n0 = [], [], 0
    ico = np.array([(np.cos(a) * np.cos(b), np.sin(b), np.sin(a) * np.cos(b)) for b in np.linspace(-1.5, 1.5, 6) for a in np.linspace(0, 6.283, 9)[:-1]])
    fi = [[i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j] for i in range(5) for j in range(8)]
    for _ in range(1500):
        z = -r.exponential(.55) if r.random() < .75 else -r.uniform(0, 14)
        x = r.uniform(-1, 1) * (8 - z) * .56
        s = min(np.exp(r.normal(np.log(.015), .55)), .045) * (1 + .03 * -z)
        P = ico * (1 + .18 * r.normal(size=(len(ico), 1))) * s * r.uniform(.6, 1.4, 3) * (1, .62, 1)
        P = P @ rot(Y, r.uniform(0, 360)).T + (x, float(suelo_y(x, z)) + .15 * s, z)
        Vp.append(P); Fp += [[a + n0 for a in f] for f in fi]; n0 += len(P)
    o = nueva('piedras', bl(np.vstack(Vp)), Fp)
    K.pon(o, K.material('piedras', (.20, .185, .175), .85, brillo=.25, relieve=((60, .004),), tinte=.5), 9)
    # la hierba seca, a matas
    nm = n_hierba // 26
    z = -(.35 + 40 * r.random(nm) ** 2.1)
    x = r.uniform(-1, 1, nm) * (8 - z) * .56
    den = ruido(np.stack([x, z], 1), 3.4, 11)
    ok = den + .35 * r.normal(size=nm) > -.32
    x, z, den = x[ok], z[ok], den[ok]
    B = np.stack([x, suelo_y(x, z), z], 1)
    B = np.repeat(B, 26, 0) + np.c_[r.normal(0, .035, len(B) * 26), np.zeros(len(B) * 26), r.normal(0, .035, len(B) * 26)]
    n = len(B)
    L = (.045 + .075 * r.random(n)) * (.8 + .5 * np.repeat(np.clip(den, -.5, 1.0), 26))
    a, inc = r.uniform(0, 6.283, n), r.uniform(.1, .75, n)
    di = np.stack([np.cos(a) * inc + .35, np.ones(n), np.sin(a) * inc], 1)
    di /= np.linalg.norm(di, axis=1, keepdims=True)
    s = np.linspace(0, 1, 5)[None, :, None]
    Q = B[:, None] + di[:, None] * L[:, None, None] * s + np.array((.30, -.42, 0))[None, None] * L[:, None, None] * s ** 2
    c = np.array((.62, .48, .24)) * r.uniform(.55, 1.25, (n, 1)) + np.array((.05, .02, -.02)) * r.normal(size=(n, 1))
    _haz(Q, .0011 + .00035 * np.abs(B[:, 2]) * .25, np.clip(c, .02, .9), 9, 'hierba', .15, .8)


# ---------------------------------------------------------------- la tienda
MAST, CUMB = 2.02, 1.35                                   # altura de los mástiles y media cumbrera


def membrana(nx=121, nz=91, LX=3.7, LZ=2.75, qv=26.0):
    """densidades de fuerza: cada hilo tira de sus vecinos, los mástiles empujan, los vientos estiran. → P (nz, nx, 3), vientos [(amarre, horca, estaca)]"""
    u, v = np.linspace(-1, 1, nx), np.linspace(-1, 1, nz)
    U, W = np.meshgrid(u, v)
    ex = lambda a: np.sign(a) * np.abs(a) ** 1.0
    X0, Z0 = ex(U) * LX, ex(W) * LZ
    n = nx * nz
    ix = np.arange(n).reshape(nz, nx)
    bor = np.zeros((nz, nx), bool)
    bor[0], bor[-1], bor[:, 0], bor[:, -1] = True, True, True, True
    # la planta: un rectángulo de esquinas redondas y borde a ondas entre estaca y estaca
    an = np.arctan2(W, U)
    k = 1 / np.maximum(np.abs(U), np.abs(W)).clip(1e-6)
    red = (np.abs(U) ** 5 + np.abs(W) ** 5 + 1e-12) ** (-1 / 5)
    onda = 1 - .022 * (.5 + .5 * np.cos(an * 26))
    Fx = np.stack([X0 * np.where(bor, red * onda, 1), np.where(bor, 0.0, 0.0), Z0 * np.where(bor, red * onda, 1)], -1)
    fij = bor.copy()
    cu = (np.abs(X0) <= CUMB + 1e-6) & (np.abs(Z0) < LZ / (nz - 1) * 1.01)
    fij |= cu
    Fx[cu, 1] = MAST + .05 * np.abs(X0[cu]) / CUMB
    # vientos: del alero a la horca y de ahí a la estaca
    am = [(-.62, .56), (-.02, .60), (.60, .56), (-.62, -.56), (.0, -.60), (.60, -.56), (-.66, .0), (.66, .0)]
    I, J, S = [], [], []
    def hilo(a, b, q):
        I.extend((a, b)); J.extend((b, a)); S.extend((q, q))
    I += list(ix[:, :-1].ravel()) + list(ix[:, 1:].ravel()) + list(ix[:-1].ravel()) + list(ix[1:].ravel())
    J += list(ix[:, 1:].ravel()) + list(ix[:, :-1].ravel()) + list(ix[1:].ravel()) + list(ix[:-1].ravel())
    S += [1.0] * (2 * nz * (nx - 1) + 2 * (nz - 1) * nx)
    A = coo_matrix((S, (I, J)), (n, n)).tocsr()
    gr = np.asarray(A.sum(1)).ravel()
    car = np.zeros((n, 3))
    car[:, 1] = -.00055                                                        # el peso de la lana
    D = gr.copy()
    vi = []
    for a, b in am:
        i, j = int(round((b + 1) / 2 * (nz - 1))), int(round((a + 1) / 2 * (nx - 1)))
        d = np.array((a * LX, 0, b * LZ))
        d /= np.linalg.norm(d)
        h = np.array((a * LX, 0, b * LZ)) + d * 2.15
        hor = np.array((h[0], 1.72, h[2]))
        D[ix[i, j]] += qv
        car[ix[i, j]] += qv * hor
        vi.append((ix[i, j], hor, np.array((h[0], 0, h[2])) + d * 1.75))
    # la cumbrera tira de sus vecinas a lo largo: el lomo queda recto
    li = ~fij.ravel()
    P = Fx.reshape(-1, 3).copy()
    M = (diags(D) - A).tocsr()
    b = car - M[:, ~li] @ P[~li]
    for c in range(3):
        P[li, c] = spsolve(M[li][:, li].tocsc(), b[li, c])
    P[:, 1] = np.maximum(P[:, 1], 0)
    return P.reshape(nz, nx, 3), [(P[a], h, e) for a, h, e in vi]


def tienda(x=0.0, z=-20.0, giro=0.0, seed=4):
    r = np.random.default_rng(seed)
    P, vi = membrana()
    nz, nx = P.shape[:2]
    G = rot(Y, giro)
    y0 = float(suelo_y(x, z))
    M = lambda Q: np.asarray(Q) @ G.T + (x, y0, z)
    # arruguitas entre estaca y estaca y paños cosidos a lo largo
    u, v = np.linspace(-1, 1, nx), np.linspace(-1, 1, nz)
    U, W = np.meshgrid(u, v)
    pa = 24
    tira = np.floor((W + 1) / 2 * pa).astype(int)
    cos_ = np.abs((W + 1) / 2 * pa % 1 - .5) > .44
    to = r.uniform(.72, 1.35, pa + 1)[np.clip(tira, 0, pa)]
    P = P.copy()
    baja = ss(1.15, .1, P[..., 1])
    P[..., 1] += .020 * cos_ * (P[..., 1] > .1)
    dx = np.stack([P[..., 0], 0 * P[..., 0], P[..., 2]], -1)
    dx /= np.linalg.norm(dx, axis=-1, keepdims=True) + 1e-9
    P += dx * (.030 * baja * np.sin(np.arctan2(W, U) * 26 + 1.0))[..., None]
    F, idx = [], np.arange(nx * nz).reshape(nz, nx)
    for i in range(nz - 1):
        for j in range(nx - 1):
            a, b = .5 * (u[j] + u[j + 1]), .5 * (v[i] + v[i + 1])
            if abs(b) < .020 and abs(a) * 3.7 < 1.05:                          # la abertura del humo, en el lomo
                continue
            if abs(a + .10) < .115 * (1 - .9 * ss(.60, .985, 1.6 - b)) and b > .56:    # la puerta, con el faldón recogido
                continue
            F.append([idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]])
    o = nueva('tienda', bl(M(P.reshape(-1, 3))), F)
    c = np.array((.0165, .0120, .0110)) * to.reshape(-1, 1) * (1 + .25 * r.normal(size=(nx * nz, 1)))
    c = np.where(cos_.reshape(-1, 1), c * .45, c)
    K.colorea(o, np.clip(c, .004, .5))
    m = K.material('tienda', (.03, .022, .019), .95, atributo='tono', brillo=.08, relieve=((420, .004), (60, .010)), tinte=.35, pelusa=.25)
    K.pon(o, m, 10, 1)
    so = o.modifiers.new('g', 'SOLIDIFY')
    so.thickness = .012
    # mástiles, cumbrera, horcas, vientos y estacas
    palo = K.material('palo', (.24, .17, .11), .8, tinte=.3)
    def vara(a, b, ra, nom='palo', mat=palo, comba=0.0):
        a, b = np.asarray(a, float), np.asarray(b, float)
        s = np.linspace(0, 1, 12)[:, None]
        q = a + (b - a) * s - np.array((0, 4 * comba, 0)) * s * (1 - s)
        V_, F_v = K.tubo(M(q), np.full(12, ra), 8)
        K.pon(nueva(nom, bl(V_), F_v), mat, 11)
    for sx in (-1, 1):
        vara((sx * CUMB, 0, 0), (sx * CUMB, MAST + .34, 0), .030)
    vara((-CUMB - .15, MAST + .02, 0), (CUMB + .15, MAST + .02, 0), .028)
    soga = K.material('soga', (.075, .058, .048), .9)
    for a, h, e in vi:
        vara((h[0], 0, h[2]), h + (0, .06, 0), .024)
        vara(a, h, .010, 'soga', soga, .02)
        vara(h, e, .010, 'soga', soga, .05)
        vara(e + (0, -.05, 0), e * (1.012, 1, 1.012) + (0, .20, 0), .018)
    # el faldón de la puerta, echado a un lado
    s, w = np.meshgrid(np.linspace(0, 1, 14), np.linspace(0, 1, 24))
    q = np.stack([-.86 - .42 * s * (1 - .55 * w) - .05 * np.sin(w * 9), 1.10 * (1 - w) + .02, 2.02 + .80 * w + .05 * np.sin(s * 9 + w * 4) + .05], -1)
    F2 = [[i * 14 + j, i * 14 + j + 1, (i + 1) * 14 + j + 1, (i + 1) * 14 + j] for i in range(23) for j in range(13)]
    o = nueva('faldon', bl(M(q.reshape(-1, 3))), F2)
    K.colorea(o, np.tile((.019, .014, .0125), (len(q.reshape(-1, 3)), 1)))
    K.pon(o, m, 10, 1)
    # dentro, el hogar de boñiga: se ve por la puerta
    l = bpy.data.lights.new('hogar', 'POINT')
    l.energy, l.color, l.shadow_soft_size = 160, (1.0, .42, .13), .12
    p = bpy.data.objects.new('hogar', l)
    p.location = bl(M((-.30, .50, .75)))
    bpy.context.scene.collection.objects.link(p)
    hu = M((0, MAST + .15, 0))
    return hu, M((CUMB, MAST + .34, 0))


BAND = ((.035, .12, .44), (.74, .74, .72), (.52, .035, .035), (.045, .25, .085), (.70, .47, .05))   # azul, blanco, rojo, verde y amarillo


def banderas(a, b, n=20, t=0.0, comba=.55, tam=.24, seed=1):
    """el cordón de lungtas, con el viento de lado"""
    r = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    f = lambda s: a + (b - a) * s[..., None] - np.array((0, 4 * comba, 0)) * (s * (1 - s))[..., None]
    s = np.linspace(0, 1, 80)
    V_, F_ = K.tubo(f(s), np.full(80, .006), 6)
    K.pon(nueva('cordon', bl(V_), F_), K.material('cordon', (.35, .33, .30), .9), 12)
    V, F, C, k = [], [], [], 0
    L = np.linalg.norm(b - a)
    e = (b - a) / L
    for i in range(n):
        s0 = (i + .5) / n
        w, h = tam * .86, tam
        su, sv = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 9))
        q = f(s0 + (su - .5) * w / L)
        fa = r.random() * 6.28
        vu = .55 + .25 * np.sin(1.9 * t + fa) + .1 * r.normal()                   # cuánto la levanta el viento
        baja = np.array((0, -np.cos(vu), 0)) + np.array((.55, 0, .85)) * np.sin(vu)
        q = q + baja * h * sv[..., None] + np.array((0, .35, 1.0)) * (.045 * sv * np.sin(7 * sv + 3.0 * su + 5 * t + fa))[..., None]
        V.append(q.reshape(-1, 3))
        F += [[k + p * 7 + j, k + p * 7 + j + 1, k + (p + 1) * 7 + j + 1, k + (p + 1) * 7 + j] for p in range(8) for j in range(6)]
        C.append(np.tile(np.array(BAND[i % 5]) * r.uniform(.75, 1.05), (63, 1)))
        k += 63
    o = nueva('banderas', bl(np.vstack(V)), F)
    K.colorea(o, np.vstack(C))
    K.pon(o, K.material('banderas', (.5, .5, .5), .9, atributo='tono', brillo=.1), 12)


LUZ_O = dict(d=(-.97, -.20, .10), fuerza=5.0, color=(1.0, .70, .44), cielo=((.30, .42, .80, 1), .74))
TIENDA = dict(x=-6.0, z=-17.0, giro=14.0)
LEJOS = [(-1.2, -42, 80, .1, 1), (2.6, -57, 250, .4, 2), (18.6, -39, 285, .7, 3), (28.0, -53, 65, .2, 4), (-24.5, -48, 100, .55, 5)]


def alumbra_o(l=LUZ_O):
    sol(np.array(l['d'], float), l['fuerza'], l['color'], .8)
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = l['cielo']


def campo(ruta, muestras=24, que=('estepa', 'tienda', 'yaks'), n=90000):
    """la orilla sin nadie"""
    t0 = time.time()
    vacia()
    if 'estepa' in que:
        estepa(n)
    if 'tienda' in que:
        h, m = tienda(**TIENDA)
        banderas(m, (m[0] + 8.2, .55, m[2] + 1.0), 26)
    if 'yaks' in que:
        for x, z, ru, fa, sd in LEJOS:
            y = Yak(sd, talla=1.0 + .05 * (sd % 3), careta=float(sd == 2))
            y.posa(dict(pace(0.0, fa), x=x, y=float(suelo_y(x, z)), z=z, rumbo=ru))
            y.viste(n=9000, fino=3.0, ronzal=False)
    c = CAM_O
    camara(c['ojo'], c['mira'], c['lente'], c['W'], c['H'], c['corr'])
    r = bpy.context.scene.render
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0, 1, .44, 1
    alumbra_o()
    r.resolution_percentage = int(os.environ.get('ESC', 100))
    pases(ruta, muestras)
    print('campo', f'{time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    campo(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 24)
    if len(sys.argv) > 4:
        from pastora import ensena
        ensena(sys.argv[2], sys.argv[4], fondo=(150, 156, 196))
