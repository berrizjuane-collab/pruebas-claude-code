"""serac.py — el Cuello de Botella y el muro de hielo que lo cierra por arriba, visto desde abajo, de noche.

    python3 serac.py render ANCHO SALIDA.exr [muestras] [roto]
"""
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter as gf, map_coordinates as mc

from schoening import *
from equipo import _mat

NX, NZ = 1500, 900
XA, XB, ZA, ZB = -9.6, 9.6, 0.0, 9.0                         # metros de muro (de maqueta)


def ruido(sh, f, seed, oc=5, g=.5, ax=1.0, ay=1.0):
    r = np.random.default_rng(seed)
    H, W = sh
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t, a, n = 0, 1.0, 0
    for i in range(oc):
        fx, fy = f * 2 ** i * W / H / ax, f * 2 ** i / ay
        q = r.random((int(fy) + 5, int(fx) + 5))
        t = t + a * mc(q, [y / H * fy + 1, x / W * fx + 1], order=3, mode='reflect')
        n += a
        a *= g
    return t / n - .5


def bloques(x, z, cx, cz, seed, giro):
    """celdas de fractura: cada una un plano con su salida y su inclinación. → salida, distancia a la grieta, número"""
    r = np.random.default_rng(seed)
    g = np.stack(np.meshgrid(np.arange(-3, (XB - XA) / cx + 3), np.arange(-3, (ZB - ZA) / cz + 3)), -1).reshape(-1, 2)
    p = (g + r.uniform(-.40, .40, g.shape)) * (cx, cz) + (XA, ZA)
    e = np.array((1 / cx, 1 / cz))
    di, ix = cKDTree(p * e).query(np.stack([x, z], -1).reshape(-1, 2) * e, k=2)
    i = ix[:, 0].reshape(x.shape)
    b = (di[:, 1] - di[:, 0]).reshape(x.shape)
    sa, gx, gz = r.random(len(p)), r.normal(0, giro, len(p)), r.normal(0, giro * .5, len(p))
    return sa[i] + gx[i] * (x - p[i, 0]) / cx + gz[i] * (z - p[i, 1]) / cz, b, i


def pared(roto=False):
    """la profundidad del muro (y, hacia fuera negativo) y su máscara"""
    x, z = np.meshgrid(np.linspace(XA, XB, NX), np.linspace(ZA, ZB, NZ))
    sh = x.shape
    w1, w2, w3 = ruido(sh, 1.5, 1), ruido(sh, 1.5, 2), ruido(sh, 6, 3)
    xx, zz = x + 1.5 * w1 + .30 * w3 + .16 * (z - 4), z + .9 * w2 + .25 * w3 - .10 * x
    a, ba, ia = bloques(xx, zz, 2.1, 5.2, 11, .30)                              # torres
    b, bb, ib = bloques(xx, zz + .6 * w1, .95, 1.55, 12, .34)                     # tajos
    c, bc, ic = bloques(xx + .2 * w3, zz, .30, .42, 13, .5)                       # astillas
    roto_c = np.clip((ruido(sh, 2.5, 4) + .05) * 6, 0, 1)                         # solo a ratos el hielo está astillado
    d = 1.75 * a + .80 * b * (.4 + .8 * roto_c) + .10 * c * roto_c
    gr = np.exp(-(ba / .045) ** 2) * .55 + np.exp(-(bb / .040) ** 2) * .16 * roto_c
    d = d - gr
    ca = zz * 2.3 + .5 * w2 + .2 * w3                                          # las nevadas de cada año, en estratos
    f = ca - np.floor(ca)
    amp = np.random.default_rng(6).random(60)[(np.floor(ca).astype(int)) % 60]
    vis = np.clip((ruido(sh, 1.8, 14, 4) + .12) * 4, 0, 1)                         # los estratos asoman a ratos; el resto es fractura limpia
    d = d + (.20 * amp ** 2 * f ** 2.6 + .012 * np.sin(2 * np.pi * (ca * 4.1 + 1.5 * w3)) * amp) * vis
    d = d + .30 * ruido(sh, 3, 7, 6, .55) + .10 * ruido(sh, 16, 8, 4, .6)
    lab = .62 + .60 * ruido(sh, 1.1, 9)[0] * 2 + .55 * (np.floor((ruido(sh, 3.2, 10, 2)[0] + .5) * 7) / 7 - .45) - .030 * x[0] - .16 * np.clip((x[0] + 6) / 6, -1, 1)
    des = .115 * z                                                             # el muro se echa encima
    m = np.hypot((x + 2.2) / 1.75, (z - lab - 1.35) / 1.75)
    k = np.bincount(ib.ravel(), (m < 1).ravel().astype(float), ib.max() + 1) / np.maximum(np.bincount(ib.ravel(), minlength=ib.max() + 1), 1)
    blo = (k[ib] > .45) & (z > lab - .2) & (z < 4.6)
    if roto:
        h = gf(blo.astype(float), 1.4)
        lis = .45 * bloques(xx * 1.1, zz + xx * .3, 1.2, .9, 21, .5)[0] + .10 * ruido(sh, 9, 22, 4)
        d = d * (1 - h) + (-1.15 + lis) * h
    else:
        d = d + .42 * gf(blo.astype(float), 2.0)                                # lo que se va a caer es lo que más sobresale
    return x, z, -(d + des * 1.6), z > lab[None], blo


def malla_de(nombre, x, z, y, vale, mat, ix):
    H, W = x.shape
    i = np.arange(H * W).reshape(H, W)
    q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    ok = (vale[:-1, :-1] & vale[1:, 1:]).ravel()
    q = q[ok]
    us, inv = np.unique(q, return_inverse=True)
    V = np.stack([x, y, z], -1).reshape(-1, 3)[us]
    o = E.malla(nombre, V, inv.reshape(-1, 4), mat)
    o.pass_index = ix
    return o


def monta(W, H, sal, muestras=32, roto=False):
    sc = E.nuevo(1)
    hielo = _mat('hielo', (.62, .74, .86), .42, brillo=.35, sss=.0)
    x, z, y, v, blo = pared(roto)
    malla_de('muro', x, z, y, v, hielo, 2)
    # el techo del hueco: el canto de abajo del muro, para que no sea una lámina
    bz = np.where(v, z, 99).argmin(0)
    c = np.arange(NX)
    p0 = np.stack([x[bz, c], y[bz, c], z[bz, c]], -1)
    n = 26
    s = np.linspace(0, 1, n)[:, None]
    rr = ruido((n, NX), 8, 31, 4)
    X = np.repeat(p0[None, :, 0], n, 0)
    Y = p0[None, :, 1] + 3.8 * s + .3 * rr * s
    Z_ = p0[None, :, 2] + .55 * np.sin(s * 1.4) + .5 * rr * s
    malla_de('techo', X, Z_, Y, np.ones_like(X, bool), hielo, 2)
    # el embudo: nieve muy inclinada entre dos labios de roca
    nieve = _mat('nieve', (.72, .78, .86), .8)
    roca_ = tejer(nevada(_mat('roca', (.045, .048, .060), .85, tejido=10), .52, 7, .62), 12, .5, .02)
    a, b = np.meshgrid(np.linspace(-9, 9, 900), np.linspace(0, 1, 620))
    sh = a.shape
    eje = -2.05 + 1.1 * (1 - b) + .5 * ruido(sh, 1.2, 41, 3)[:, :1]                              # por dónde va el cuello
    an = .80 + 1.7 * (1 - b) ** 1.2 + .8 * ruido(sh, 3, 42, 4)[:, :1]
    la = np.clip((np.abs(a - eje) - an) / 1.6, 0, 1.4)
    zz = -7.6 + 9.6 * b
    yy = -9.6 + 11.4 * b - .30 * np.clip(np.abs(a - eje) / an, 0, 1.6) ** 2 - .13 * np.abs(ruido(sh, 9, 54, 3, .5, .55, 7)) * 2
    rs = ruido(sh, 4, 43, 6, .6) + .5 * np.abs(ruido(sh, 2.2, 44, 5, .55, 1.4, .8)) * 2
    qq = zz * 1.1 + .5 * a * np.sign(a - eje) + 5.5 * ruido(sh, 1.6, 51, 4) + 1.1 * rs                      # la roca, en repisas rotas: ninguna llega muy lejos
    es = (np.floor(qq * 1.7) / 1.7 - qq) * np.clip(.5 + 3.2 * ruido(sh, 3.1, 52, 3), 0, 1.2)
    di = ruido(sh, 5, 53, 5, .55, .5, 1.6)                                       # y en diedros, de arriba abajo
    yy = yy - la ** 1.1 * (1.5 + 3.0 * rs) - np.clip(la * 3, 0, 1) * (.75 * es + 1.5 * np.abs(di)) - .10 * ruido(sh, 7, 45, 5) - .05 * ruido(sh, 30, 46, 3) - .10 * np.sin(6.5 * a + 5 * ruido(sh, 2, 47)) * (la < .1) * .5
    ro = (la + .35 * ruido(sh, 5, 48, 5) > .10)
    malla_de('nieve', a, zz, yy + .02, gf((~ro).astype(float), 3) > .02, nieve, 6)
    malla_de('roca', a, zz, yy, ro, roca_, 7)
    E.luz(np.array((14, -4.5, 12)), np.array((-1, 0, 2)), 5200, 1.2, (.80, .89, 1.0))
    E.luz(np.array((-13, -8, 2)), np.array((-2, 0, 1)), 240, 5, (.36, .52, 1.0))
    E.ambiente((.20, .32, .62), .16)
    P = np.array
    cam = E.camara(a=P((-.9, 0, 1.45)), az=0, alt=-19, dist=17, lente=39)
    # la cuerda fija: por el centro del cuello hasta la cueva, y de ahí en horizontal bajo el muro
    j = np.linspace(0, 590, 40).astype(int)
    pts = {}
    ce = [P((float(eje[k, 0]) + .12 * np.sin(k / 60), float(yy[k, np.argmin(np.abs(a[k] - eje[k, 0]))]) - .10, float(zz[k, 0]))) for k in j]
    for i, q in enumerate(ce):
        pts[f'c{i}'] = q
    np.savez(sal.replace('.exr', '.npz'), **FI.puntos_en_cuadro(sc, cam, pts))
    pases(sal, W, H, muestras)


if __name__ == '__main__':
    W = int(sys.argv[2])
    monta(W, W * 9 // 16, os.path.abspath(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 32, 'roto' in sys.argv)
