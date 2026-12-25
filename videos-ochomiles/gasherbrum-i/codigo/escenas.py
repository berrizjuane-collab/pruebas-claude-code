"""escenas.py — los cuadros con gente que no es la anciana: 1856, 1892, 1958, 1975 (tres horas del día), 1982 y 2012.

La gente y el suelo que pisan llegan de Blender (personas/); el cielo, los horizontes, la nube y la nieve que vuela se hacen aquí.
Todas devuelven lo mismo que las de cuadros.py.
"""
import cv2
import numpy as np

import monte as M
from alba import peina, vetas
from base import F32, Ctx, blur, lum, mix, mixc, ramp, smooth
from cuadro import camino
from paisajes import CERCANO, CIELO, LEJANO, MONTANA, NUBE, ROCA, c_


def _cu():
    import cuadros as Q
    return Q


def rayas(ctx, ang, largo, grueso, seed):
    """ruido peinado en una dirección: viento, nieve que corre. → 0..1"""
    W, H, U = ctx.W, ctx.H, ctx.U
    D, k = int(np.hypot(W, H)) + 8, 4
    n = np.random.default_rng(seed).standard_normal((D // k + 2, D // k + 2)).astype(F32)
    n = cv2.GaussianBlur(n, (0, 0), max(.6, largo * U / k), sigmaY=max(.35, grueso * U / k))
    n = (n - n.mean()) / n.std()
    a = np.radians(ang)
    x, y = np.meshgrid(np.arange(W, dtype=F32) - W / 2, np.arange(H, dtype=F32) - H / 2)
    u, v = (x * np.cos(a) - y * np.sin(a) + D / 2) / k, (x * np.sin(a) + y * np.cos(a) + D / 2) / k
    return np.clip(.5 + .22 * cv2.remap(n, u.astype(F32), v.astype(F32), cv2.INTER_CUBIC), 0, 1)


def ladera_de(ctx, hondo=.9):
    """la dirección de la pincelada en el suelo: junto al filo sigue a S, y más abajo se tumba"""
    s = M.contorno(ctx.W, ctx.H).astype(F32)
    an = np.arctan(np.gradient(cv2.GaussianBlur(s[None], (0, 0), 22 * ctx.U)[0]))
    y = np.arange(ctx.H, dtype=F32)[:, None] - s[None]
    k = np.exp(-np.clip(y, 0, None) / (260 * ctx.U))
    return (an[None] * (.35 + .65 * k) * hondo + .16 * (ctx.fbm(5, 3) - .5)).astype(F32)


def modela(ctx, l, an, paso=5.0, fuerza=2.2):
    """a lo largo de la forma: la dirección en la que la luz no cambia; donde no hay forma, la de la ladera"""
    U = ctx.U
    g = blur(l, paso * U)
    gy, gx = np.gradient(g)
    a, b, c = (blur(q, 2.4 * paso * U) for q in (gx * gx, gx * gy, gy * gy))
    k = fuerza * U * U
    co, si = np.cos(2 * an), np.sin(2 * an)
    return (.5 * np.arctan2(-2 * b + k * .06 * si, -(a - c) + k * .06 * co)).astype(F32)


def figuras(ctx, q, I, T, manos=()):
    """planos, foco y protección de la gente: 3 = cuerpo, 4 = cara y manos y lo que brilla"""
    Q = _cu()
    f = Q.orlado(q).astype(F32)
    return f, np.clip(.55 * blur(q.astype(F32), 2 * ctx.U), 0, .9)


# ------------------------------------------------------------------ 2 · 1856
def k5(W=1920, H=1080):
    import horizonte as HO
    Q = _cu()
    ctx = Ctx(W, H, 1856)
    u, v = ctx.uv()
    C, I, Z, NZ = Q.lee('k5.exr', W, H)
    A = np.clip(C[..., 3], 0, 1)
    q = A > .5
    D, L, Zh = HO.tira(W, H)
    hz = HO.Y0 / 1080
    n, n2 = ctx.fbm(2.4, 4, sx=.4) - .5, ctx.fbm(9, 4, sx=.25) - .5
    T = ramp([(0, (52, 70, 76)), (.34, (86, 102, 102)), (.66, (156, 148, 126)), (.90, (208, 176, 134)), (1, (220, 188, 148))], np.clip(v / hz + .16 * n, 0, 1))
    h = Q.halo(ctx, (1.03, .26), .46)
    T = T + c_(34, 18, -2) * np.exp(-h ** 2)[..., None]
    k = smooth(.58, .80, ctx.fbm(3, 5, sx=.12) + .34 * (ctx.fbm(24, 4, sx=.12) - .5)) * smooth(.03, .20, v) * smooth(hz, hz - .10, v)
    T = mixc(T, (244, 206, 158), .62 * k)
    # el horizonte de verdad: cada sierra, más clara cuanto más lejos
    ha = D > 0
    d = np.clip((D - 105) / 112, 0, 1)
    B = mix(c_(70, 80, 88), c_(166, 156, 146), smooth(0, 1, d)[..., None])
    B = B * (.80 + .42 * L)[..., None]
    ni = smooth(4600, 5700, Zh) * smooth(.15, .5, d)
    B = B + (mix(c_(136, 136, 150), c_(255, 226, 190), smooth(.34, .72, L)[..., None]) - B) * (.86 * ni)[..., None]
    ciego = ha & (D < 105.3)
    yb = np.where(ciego.any(0), ciego.argmax(0), H).astype(F32)                               # donde acaba el relieve calculado, bruma y lomas que se borran
    yy = np.arange(H, dtype=F32)[:, None]
    br = c_(116, 116, 112) * np.ones((H, W, 1), F32)
    r1 = np.random.default_rng(2)
    for i, (dy, am, col) in enumerate(((26, 16, (104, 104, 100)), (84, 26, (116, 108, 94)), (164, 40, (98, 86, 68)), (270, 46, (80, 66, 48)))):
        g1 = lambda sg: (lambda z: z / z.std())(cv2.GaussianBlur(r1.standard_normal((1, W)).astype(F32), (0, 0), sg * ctx.U)[0])
        w = g1(70 + 34 * i) + .34 * g1(24) + .10 * g1(7)
        w = cv2.GaussianBlur(yb[None], (0, 0), 90 * ctx.U)[0] + (dy + am * w / w.std() * .8) * ctx.U
        som = 1.10 - .34 * smooth(0, 90 * ctx.U, yy - w[None]) + .22 * (ctx.fbm(16 + 6 * i, 4, sy=.6) - .5)
        br = br + (c_(*col) * som[..., None] - br) * smooth(-1.5 * ctx.U, 2.5 * ctx.U, yy - w[None])[..., None]
    B = np.where(ciego[..., None], br, B)
    T = np.where(ha[..., None], B, T)
    P = Q.viva(C, A, 1.30, 1.04, 1.06, 100)
    su = I == 20
    an = ladera_de(ctx)
    P = np.where(su[..., None], P * (1 + .30 * (ctx.fbm(8, 4) - .5))[..., None] * c_(1.04, .94, .82), P)
    T = np.clip(T + (P - T) * A[..., None], 0, 250)
    gen = q & ~su
    reg = np.full((H, W), CIELO, np.uint8)
    reg[ha], reg[q & su], reg[gen] = LEJANO, ROCA, CERCANO
    ru = np.full((H, W), np.nan, F32)
    ru[q & su] = an[q & su]
    ru[~ha & ~q] = -.16
    ru[ciego & ~q] = .02
    pl = np.zeros((H, W), np.uint8)
    pl[ha], pl[q & su], pl[gen] = 1, 2, 3
    pl[gen & np.isin(I, (1, 4, 5))] = 4
    foco, pr = figuras(ctx, gen, I, T)
    ks = ha & ~ciego & (u > .58) & ~q
    foco[Q.orlado(ks, 3)] = 1
    pr = np.maximum(pr, .72 * blur(ks.astype(F32), 2 * ctx.U))
    cam = {0: camino([(0, .1), (1, .06), (1, .2), (0, .22), (0, .33), (1, .33)], .05), 1: camino([(0, .4), (1, .4)], .02, .02), 2: camino([(.0, .5), (.25, .5), (.5, .3), (.75, .55), (1, .75), (.6, .8), (0, .9)], .05),
           3: camino([(.38, .12), (.40, .25), (.44, .2), (.5, .18), (.58, .3)], .03), 4: camino([(.38, .1), (.44, .15), (.5, .12), (.57, .24)], .03)}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(250, 224, 184), k_tiza=.72, k_hueco=.85, foco=foco, protege=pr.astype(F32)), dict(Z=np.where(gen, 1.0, np.where(su, 1.2, np.where(ha, 60, 400))), persona=gen, suelo=su, lejos=ha & ~q)


# ------------------------------------------------------------------ 3 · 1892
def nube_monte(ctx, seed=6, sol=(.74, -.56, .36), luz=(255, 232, 198), sombra=(98, 104, 134), medio=(192, 178, 180), base=598):
    """una nube cuyo borde de arriba es S(x): coliflor de bultos tangentes al filo; por debajo, plana y en sombra. → color, cubrimiento, altura"""
    from nubes import _bultos
    W, H, k, U = ctx.W, ctx.H, ctx.W / 1920, ctx.U
    s = M.contorno(W, H).astype(F32)
    r = np.random.default_rng(seed)
    X, Y, R, Z = [], [], [], []
    def pon(x, y, ra, z):
        X.append(x * k), Y.append(y * k), R.append(ra * k), Z.append(z * k)
    def racimo(x, y, ra, z, n=9, g=(.26, .52)):
        """un bulto grande con sus hijos en la cara que mira al cielo"""
        pon(x, y, ra, z)
        for _ in range(n):
            t = r.uniform(np.pi * .98, np.pi * 2.02)
            q = ra * r.uniform(.62, .92)
            pon(x + q * np.cos(t), y + q * np.sin(t) * .92, ra * r.uniform(*g), z + ra * r.uniform(.05, .45))
    su = lambda x: s[int(np.clip(x * k, 0, W - 1))] / k
    x = -70.0
    while x < 1500:                                                                           # el borde: racimos cuya punta toca S
        ra = r.uniform(17, 30) * (1.0 if 900 < x < 1010 else r.choice((1, 1.35, 1.75), p=(.5, .3, .2)))
        ra = min(ra, max(10, (base - su(x)) * .42))
        pon(x, su(x) + ra * r.uniform(.98, 1.10), ra, r.uniform(0, 22))
        for _ in range(3):
            t = r.uniform(np.pi * 1.1, np.pi * 1.9)
            xx, q = x + ra * .8 * np.cos(t), ra * r.uniform(.34, .55)
            pon(xx, su(xx) + q * r.uniform(.95, 1.1), q, r.uniform(10, 34))
        x += ra * r.uniform(.72, 1.05)
    for x, d, ra, z in ((900, 118, 74, 20), (1010, 120, 70, 30), (820, 150, 80, 44), (960, 212, 104, 60), (1108, 128, 66, 40), (720, 150, 74, 20), (640, 126, 60, 34), (1170, 126, 58, 56), (560, 112, 52, 20), (860, 232, 88, 84), (1070, 214, 78, 82),
                        (470, 92, 44, 30), (760, 214, 70, 72), (1236, 104, 44, 44), (240, 92, 48, 26), (150, 84, 42, 20), (60, 66, 34, 14), (340, 66, 34, 26), (660, 200, 54, 66), (1290, 60, 26, 30), (980, 288, 70, 98), (400, 74, 32, 40)):
        if su(x) + d < base + 10:
            racimo(x + r.uniform(-10, 10), su(x) + d, ra, z, 11)
    for y in range(400, base, 60):
        for x in range(-80, 1420, 96):
            if y > su(x) + 90:
                pon(x + r.uniform(-40, 40), y + r.uniform(-20, 20), r.uniform(60, 96), r.uniform(-40, 0))
    for x, y, ra in ((1560, 470, 20), (1598, 462, 27), (1640, 470, 18), (1512, 480, 11)):      # jirones sueltos delante de la pared
        racimo(x, y, ra, 0, 6)
    X, Y, R, Z = (np.array(q, np.float64) for q in (X, Y, R, Z))
    h = _bultos(H, W, X, Y, R, Z)
    hay = h > -1e5
    h = np.where(hay, h, float(h[hay].min()))
    ru, ru2 = ctx.fbm(24, 5) - .5, ctx.fbm(64, 3) - .5
    h = .74 * blur(h, 2.2 * U) + .16 * blur(h, 9 * U) + .10 * blur(h, 30 * U) + (9 * ru + 4 * ru2) * U
    gy, gx = np.gradient(blur(h, 1.4 * U))
    n = np.stack([-gx, -gy, np.full_like(gx, .95)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    v = np.array(sol, F32)
    li = np.clip((n @ (v / np.linalg.norm(v)) + .30) / 1.30, 0, 1)
    ao = np.clip((blur(h, 26 * U) - h) / (56 * U), 0, 1)
    y = np.arange(H, dtype=F32)[:, None]
    pie = smooth(base * k - 130 * k, base * k + 4 * k, y + 40 * k * ru)                        # la panza, plana y en sombra
    t = smooth(.16, .80, li * (1 - .55 * ao) * (1 - .70 * pie))[..., None]
    so, me, lu = c_(*sombra), c_(*medio), c_(*luz)
    C = np.where(t < .5, so + (me - so) * (2 * t), me + (lu - me) * (2 * t - 1))
    C = C * (1 - .16 * ao)[..., None]
    di = cv2.distanceTransform(hay.astype(np.uint8), cv2.DIST_L2, 5)
    al = smooth(0, 6 * U, di + 5 * U * (ctx.fbm(60, 3) - .62))
    al = al * smooth(base * k + 12 * k, base * k - 10 * k, y + 30 * k * ru + 22 * k * ru2)
    return C.astype(F32), al.astype(F32), h.astype(F32)


def baltoro(W, H):
    """el Baltoro alto, desde (76,600 E, 35,660 N) y mirando al nordeste: el G I está en el centro, entre dos paredes. Relieve y nieve reales"""
    import os
    f = os.path.join(M.CACHE, f'baltoro_{W}.npz')
    if os.path.exists(f):
        d = np.load(f)
        return d['C'], d['D'], d['an']
    import relieve as R
    import superficie as S
    from alba import piedra
    lon, lat, az, hf = 76.600, 35.660, 50.7, 88.0
    x, y = R.utm(lon, lat)
    z = float(R.malla()[int((R.Y1 - y) / R.PASO), int((x - R.X0) / R.PASO)]) + 6
    fo = W / 2 / np.tan(np.radians(hf / 2))
    p, a, k = np.arctan((620 / 1080 * H - H / 2) / fo), np.radians(az), 8000 / 111320
    v = S.Vista(W, H, (lon, lat, z), (lon + np.sin(a) * k / np.cos(np.radians(lat)), lat + np.cos(a) * k, z + 8000 * np.tan(p)), hf)
    print('  el G I, detrás de la nube, en', [round(float(q)) for q in v.pixel(76.6964, 35.7244, 8080.0)[:2]])
    c = Ctx(W, H, 3)
    C, lit, ro = piedra(c, v, az + 55, 36, ((112, 134, 160), (250, 242, 226)), ((38, 40, 50), (146, 126, 104)), (.10, .52))
    an = v.caida()
    np.savez_compressed(f, C=C.astype(np.float16), D=v.D.astype(F32), an=an)
    return C, v.D, an


def hidden(W=1920, H=1080):
    Q = _cu()
    ctx = Ctx(W, H, 1892)
    u, v = ctx.uv()
    k = W / 1920
    C, I, Z, NZ = Q.lee('hidden.exr', W, H)
    A = np.clip(C[..., 3], 0, 1)
    q = A > .5
    n = ctx.fbm(2.2, 4, sx=.4) - .5
    cie = ramp([(0, (28, 46, 60)), (.40, (48, 78, 94)), (.80, (98, 126, 134)), (1, (150, 160, 154))], np.clip(v / .52 + .18 * n, 0, 1))
    ci = smooth(.60, .82, ctx.fbm(3, 5, sx=.10) + .32 * (ctx.fbm(24, 4, sx=.12) - .5)) * smooth(.02, .14, v)
    cie = mixc(cie, (214, 214, 204), .40 * ci)
    B, D, an = baltoro(W, H)
    B = B.astype(F32)
    ti = (D > 0)
    B = B + (c_(122, 144, 158) - B) * (.50 * smooth(2500, 15000, D))[..., None]                      # el aire que hay en medio
    T = np.where(ti[..., None], B, cie)
    N, al, hn = nube_monte(ctx)
    # la sombra de la nube sobre lo que tapa: así se despega del suelo
    yk = np.arange(H, dtype=F32)[:, None] / k
    ce = np.max(al * (yk < 598), 0, keepdims=True) * smooth(1440, 1240, np.arange(W, dtype=F32)[None] / k)
    ce = blur(np.repeat(ce, H, 0), 26 * ctx.U) * smooth(520, 580, yk) * smooth(668, 636, yk + 10 * (ctx.fbm(20, 3) - .5))
    T = T + (c_(40, 48, 62) * (.8 + .5 * ctx.fbm(30, 3, sx=.4))[..., None] - T) * (.80 * ce)[..., None]
    T = T + (N - T) * al[..., None]
    # el hielo, desde la línea del horizonte hasta los pies: rayas de morrena que se van
    y = np.arange(H, dtype=F32)[:, None] / k
    lej = 620 / np.maximum(y - 612, 1.0)
    pi = smooth(.50, .60, ctx.fbm(5, 5, sx=.16) + .34 * (ctx.fbm(44, 3, sx=.4) - .5) + .10 * np.sin(7 * u + 26 * lej ** .5))
    G = mix(c_(118, 140, 158), c_(206, 210, 206), smooth(.32, .68, .6 * ctx.fbm(12, 5, sx=.18) + .4 * ctx.fbm(46, 4, sx=.22))[..., None])
    G = mix(G, c_(86, 80, 74) * (.8 + .5 * ctx.fbm(60, 3))[..., None], (.70 * pi * smooth(.62, .70, v))[..., None])
    piso = smooth(640, 668, y + 10 * (ctx.fbm(20, 3) - .5)) * np.where(D > 0, smooth(9000, 1200, D), 1)
    piso = piso * (1 - .8 * ce)
    T = T + (G - T) * piso[..., None]
    su = I == 6
    P = Q.viva(C, A, .74, 1.05, 1.05, 110)
    bor = smooth(812, 850, y + 24 * (ctx.fbm(14, 4) - .5)) * smooth(0, .10, u + .08 * (v - .8)) * smooth(1, .90, u - .08 * (v - .8))        # la losa de nieve se funde con el hielo
    Ps = P * (1.0 - .16 * pi)[..., None] * c_(.94, .98, 1.0)
    P = np.where(su[..., None], T + (Ps - T) * (.90 * bor)[..., None], P)
    T = np.clip(T + (P - T) * A[..., None], 0, 250)
    gen = q & ~su
    nub, roc = al > .5, ti & (al <= .5) & (piso < .5)
    hie = (piso >= .5) & ~nub | (q & su)
    reg = np.full((H, W), CIELO, np.uint8)
    reg[roc], reg[nub], reg[hie], reg[gen] = MONTANA, NUBE, ROCA, CERCANO
    ru = np.full((H, W), np.nan, F32)
    ru[~nub & ~roc] = -.22
    ru[roc] = an[roc]
    ru[nub] = modela(ctx, hn * 2.0, np.zeros((H, W), F32), 4.0)[nub]                      # la pincelada rodea cada bulto
    ru[hie & ~gen] = -.05
    ru[gen] = np.nan
    pl = np.zeros((H, W), np.uint8)
    pl[roc], pl[hie], pl[nub], pl[gen] = 1, 2, 3, 4
    foco, pr = figuras(ctx, gen, I, T)
    cam = {0: camino([(0, .1), (1, .1), (1, .3), (0, .3)], .06), 1: camino([(0, .4), (.2, .6), (.5, .62), (.8, .6), (1, .4)], .06), 2: camino([(0, .66), (1, .66), (1, .8), (0, .85), (0, 1), (1, 1)], .05),
           3: camino([(0, .55), (.1, .44), (.2, .52), (.35, .42), (.5, .30), (.62, .38), (.75, .56), (1, .62), (.7, .55), (.4, .5), (0, .6)], .05), 4: camino([(.45, .56), (.45, .95), (.55, .6), (.55, .9), (.77, .6), (.77, .95), (.29, .6), (.29, .85)], .03)}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(240, 238, 230), k_tiza=.72, k_hueco=.80, foco=foco, protege=pr.astype(F32)), dict(Z=np.where(q, np.clip(Z, 1, 40), np.where(ti, 60, 200)), persona=gen, nube=nub)


# ------------------------------------------------------------------ 5 · 1958
def cargas(W=1920, H=1080):
    Q = _cu()
    ctx = Ctx(W, H, 1958)
    u, v = ctx.uv()
    C, I, Z, NZ = Q.lee('cargas.exr', W, H)
    A = np.clip(C[..., 3], 0, 1)
    q = A > .5
    s = M.contorno(W, H).astype(F32)
    y = np.arange(H, dtype=F32)[:, None]
    n = ctx.fbm(2.4, 4, sx=.6) - .5
    bu0 = q & (I >= 100)
    top = np.where(bu0.any(0), bu0.argmax(0), H)
    mon = y >= top[None]
    sl = cv2.GaussianBlur(s[None], (0, 0), 260 * ctx.U)[0]
    T = ramp([(0, (24, 42, 46)), (.45, (46, 76, 78)), (.8, (98, 118, 108)), (1, (150, 148, 120))], np.clip((y / sl[None]) * .92 + .20 * n, 0, 1))
    h = Q.halo(ctx, (.50, .24), .30)
    T = T + c_(56, 34, 8) * (np.exp(-(h / .95) ** 2) * .9)[..., None]
    T = np.where(mon[..., None], c_(20, 15, 13) * (.8 + .5 * ctx.fbm(12, 3))[..., None], T)
    P = Q.viva(C, A, 1.06, .96, 1.10, 104)
    P = P * (1.06 - .34 * smooth(.45, 1.0, v))[..., None]                                       # abajo pesa más la sombra
    T = np.clip(T + (P - T) * A[..., None], 0, 250)
    gen, bu = q & (I < 100) & (I > 0), q & (I >= 100)
    reg = np.full((H, W), CIELO, np.uint8)
    reg[mon | q] = CERCANO
    ru = np.full((H, W), np.nan, F32)
    ru[~(mon | q)] = -.25
    pl = np.zeros((H, W), np.uint8)
    pl[mon | bu], pl[gen] = 1, 2
    foco, pr = figuras(ctx, gen, I, T)
    e = np.abs(lum(T) - blur(lum(T), 4 * ctx.U)) > 10
    foco[Q.orlado(bu & e, 3)] = 1
    pr = np.maximum(pr, .30 * blur(bu.astype(F32), 2 * ctx.U))
    cam = {0: camino([(0, .1), (1, .1), (1, .3), (0, .3)], .06), 1: camino([(0, .95), (1, .95), (1, .8), (0, .8), (0, .65), (1, .65), (.8, .5), (.1, .5), (.5, .35)], .04, .03), 2: camino([(.48, .1), (.52, .12), (.5, .3)], .04)}
    it = np.where(bu, I, 0)
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(248, 224, 184), k_tiza=.62, k_hueco=.70, foco=foco, protege=pr.astype(F32)), dict(Z=np.where(q, 1.0, 60), persona=gen, bulto=it)


# ------------------------------------------------------------------ 6 · 1975, tres horas de luz
DIA = {1: dict(cielo=[(0, (22, 40, 66)), (.45, (48, 84, 108)), (.80, (150, 146, 138)), (1, (232, 176, 128))], sol=(-.02, .46), c=(70, 30, -10), ex=.60, tinte=(1.03, .96, .92), hondo=(52, 74, 112), tiza=(250, 224, 196), cumbre=(-.92, .10, .30), sierra=((72, 92, 116), (150, 146, 146), (255, 214, 178))),
       2: dict(cielo=[(0, (18, 54, 84)), (.5, (38, 96, 122)), (.85, (104, 154, 164)), (1, (156, 186, 184))], sol=(.30, -.25), c=(26, 24, 16), ex=.56, tinte=(1.0, .99, .96), hondo=(70, 104, 134), tiza=(250, 244, 230), cumbre=(-.25, .30, .90), sierra=((66, 104, 128), (136, 170, 178), (246, 246, 238))),
       3: dict(cielo=[(0, (36, 34, 58)), (.45, (92, 66, 84)), (.80, (196, 122, 92)), (1, (248, 186, 118))], sol=(1.02, .50), c=(84, 42, 0), ex=.60, tinte=(1.05, .92, .86), hondo=(70, 62, 100), tiza=(255, 226, 184), cumbre=(.92, .06, .24), sierra=((74, 58, 86), (190, 126, 104), (255, 196, 140)))}


def _dos(n, W=1920, H=1080):
    import horizonte as HO
    Q = _cu()
    d = DIA[n]
    ctx = Ctx(W, H, 1975)
    u, v = ctx.uv()
    C, I, Z, NZ = Q.lee(f'dos{n}.exr', W, H)
    A = np.clip(C[..., 3], 0, 1)
    q = A > .5
    s = M.contorno(W, H).astype(F32)
    y = np.arange(H, dtype=F32)[:, None]
    m = ctx.fbm(2.2, 4, sx=.35) - .5
    T = ramp(d['cielo'], np.clip(v / .58 + .16 * m, 0, 1))
    T = T + c_(*d['c']) * np.exp(-Q.halo(ctx, d['sol'], .52) ** 2)[..., None]
    k = smooth(.62, .82, ctx.fbm(3.2, 5, sx=.10) + .30 * (ctx.fbm(24, 4, sx=.12) - .5)) * smooth(.02, .16, v)
    T = mixc(T, tuple(d['tiza']), (.44 if n != 2 else .30) * k)
    # al otro lado del filo, lo que se ve de verdad desde la cima hacia el suroeste
    D, L, Zh = HO.cumbre(W, H, d['cumbre'], f'cumbre{n}')
    ha = D > 0
    l_, m_, c__ = (c_(*q) for q in d['sierra'])
    e = np.clip((D - 5) / 62, 0, 1)
    B = mix(l_, m_, smooth(0, .9, e)[..., None]) * (.74 + .52 * L)[..., None]
    ni = smooth(4700, 5700, Zh) * (1 - .45 * e)
    fr = mix(l_ * 1.35 + c_(4, 8, 22), m_, .55 * e[..., None])                                                             # la nieve a la sombra es azul
    B = B + (mix(fr, c__, smooth(.22, .66, L)[..., None]) - B) * (.86 * ni)[..., None]
    B = B + (T - B) * (.42 * e ** 1.4)[..., None]                                                                          # y lo lejano se disuelve en el cielo
    T = np.where(ha[..., None], B, T)
    ro = I == 21
    su = (I == 20) | ro
    an = ladera_de(ctx, 1.0)
    G = Q.viva(C, A, d['ex'], 1.0, 1.08, 164) * c_(*d['tinte'])
    ho = smooth(30 * ctx.U, 660 * ctx.U, y - s[None] + 120 * ctx.U * (ctx.fbm(4, 4) - .5))
    G = G + (c_(*d['hondo']) * (lum(G) / 128)[..., None] - G) * (.66 * ho)[..., None]                                       # hacia abajo la nieve se va al azul, sin perder el modelado
    P = Q.viva(C, A, .95 if n != 2 else .86, 1.02, 1.06, 104)
    P = np.where(su[..., None], G, P)
    T = np.clip(T + (P - T) * A[..., None], 0, 250)
    gen = q & ~su
    reg = np.full((H, W), CIELO, np.uint8)
    reg[ha], reg[su], reg[ro], reg[gen] = LEJANO, ROCA, MONTANA, CERCANO
    ru = np.full((H, W), np.nan, F32)
    ru[~q & ~ha] = -.20
    # la pincelada de la nieve sigue los surcos y las crestas que ha dejado el viento; donde no hay ninguno, la ladera
    ru[q & (I == 20)] = modela(ctx, lum(T), an)[q & (I == 20)]
    pl = np.zeros((H, W), np.uint8)
    pl[ha], pl[su], pl[ro], pl[gen] = 1, 2, 3, 4
    foco, pr = figuras(ctx, gen, I, T)
    foco[Q.orlado(ro, 3)] = 1
    pr = np.maximum(pr, .25 * su)
    cam = {0: camino([(0, .1), (1, .1), (1, .3), (0, .3), (0, .5), (1, .6)], .06), 1: camino([(.7, .55), (1, .55), (1, .7)], .03, .03), 2: camino([(0, .5), (.25, .5), (.5, .3), (.75, .55), (1, .72), (1, .9), (0, .8)], .05), 3: camino([(.1, .7), (.1, 1), (.6, .6), (.8, .8), (.9, 1)], .04), 4: camino([(.3, .3), (.4, .25), (.5, .1), (.5, .3)], .05)}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(*d['tiza']), k_tiza=.70, k_hueco=.75, foco=foco, protege=pr.astype(F32)), dict(Z=np.where(q, 1.0, 60), persona=gen, suelo=su)


# ------------------------------------------------------------------ 7 · 1982: la hoja
def hoja(W=1920, H=1080, gente=True):
    Q = _cu()
    ctx = Ctx(W, H, 1982)
    u, v = ctx.uv()
    n, n2 = ctx.fbm(2.0, 4) - .5, ctx.fbm(9, 4, sx=.3) - .5
    T = c_(236, 231, 219) * (1 + .055 * n + .040 * n2)[..., None]
    T = T + (c_(196, 208, 216) - T) * (.75 * smooth(.55, 1.05, v + .25 * n))[..., None]
    T = T + (c_(250, 236, 206) - T) * (.55 * np.exp(-Q.halo(ctx, (.5, .22), .40) ** 2))[..., None]
    reg = np.full((H, W), ROCA, np.uint8)
    ru = (-.10 + .30 * n).astype(F32)
    pl = np.zeros((H, W), np.uint8)
    foco, pr, gen, Z = None, np.full((H, W), .35, F32), np.zeros((H, W), bool), np.full((H, W), 9.0, F32)
    if gente:
        C, I, Zc, NZ = Q.lee('hoja.exr', W, H)
        A = np.clip(C[..., 3], 0, 1)
        gen = A > .5
        P = Q.viva(C, A, 1.0, 1.02, 1.05, 112)
        T = T + (P - T) * A[..., None]
        reg[gen], ru[gen] = CERCANO, np.nan
        pl[gen] = 1
        piel = gen & (I == 1)
        pl[piel | (gen & np.isin(I, (3, 4)))] = 2
        foco = Q.orlado(gen & (I != 2)).astype(F32)
        foco[Q.orlado(gen & (np.abs(lum(T) - blur(lum(T), 5 * ctx.U)) > 9), 3)] = 1
        pr = np.maximum(pr, np.clip(np.maximum(.88 * blur(piel.astype(F32), 2 * ctx.U), .5 * gen), 0, .9))
        Z = np.where(gen, 1.0, Z)
    cam = {0: camino([(.5, .29), (.62, .4), (.38, .4), (.25, .5), (.75, .55), (.1, .6), (.95, .7), (.1, .9), (.9, .95)], .05), 1: camino([(.9, .5), (.75, .7), (.75, .95), (.95, .95)], .05), 2: camino([(.79, .35), (.77, .5), (.83, .6), (.92, .4)], .035)}
    return ctx, np.clip(T, 0, 250), reg, ru, pl, cam, dict(tiza=c_(255, 250, 240), k_tiza=.50, k_hueco=.42, foco=foco, protege=pr.astype(F32)), dict(Z=Z, persona=gen)


# ------------------------------------------------------------------ 8 · 2012
# el centro de cada grupo en los tres momentos de la tarde
GRUPOS = [((424, 400), (1414, 462)), ((569, 330), (1615, 640)), ((699, 268), (1766, 660))]


def cinco(k=1, W=1920, H=1080):
    Q = _cu()
    ctx = Ctx(W, H, 2012)
    u, v = ctx.uv()
    C, I, Z, NZ = Q.lee(f"cinco{k if k > 1 else ''}.exr", W, H)
    A = np.clip(C[..., 3], 0, 1)
    q = A > .5
    s = M.contorno(W, H).astype(F32)
    y = np.arange(H, dtype=F32)[:, None]
    n = ctx.fbm(2.2, 4, sx=.5) - .5
    T = ramp([(0, (15, 19, 32)), (.5, (30, 38, 58)), (1, (58, 68, 90))], np.clip(y / s[None] * .9 + .30 * n, 0, 1))
    vi = rayas(ctx, 14, 60, 2.0, 5)                                                          # nieve que cruza de izquierda a derecha
    vi2 = rayas(ctx, 17, 120, 6, 6)
    ro = I == 21
    su = (I == 20) | ro
    cerca = np.zeros((H, W), F32)                                                            # cuánto se ve: solo alrededor de cada grupo
    for (cx, cy), r in zip(GRUPOS[k - 1], (.25, .20)):
        cerca = np.maximum(cerca, np.exp(-(Q.halo(ctx, (cx / 1920, cy / 1080), r)) ** 2.6))
    if Q.SIN:                                                                                # sin nadie, sin luz
        cerca = cerca * 0
    T = T + c_(40, 46, 58) * (cerca * (.35 + .9 * vi2))[..., None]
    G = Q.viva(C, A, 1.25, .95, 1.10, 96)
    ni = ((I == 20) & q).astype(F32)                                                         # la luz del frontal, en la nieve, no tiene filo: se la come la ventisca
    su_ = blur(G * ni[..., None], 15 * ctx.U) / np.maximum(blur(ni, 15 * ctx.U), .05)[..., None]
    G = np.where(ni[..., None] > 0, su_ + .30 * (G - su_), G)
    an = ladera_de(ctx)
    ve = vetas(ctx, an, 90, 2.2, 8)
    no = c_(13, 17, 28) * (.50 + .80 * lum(G) / 100 + .10 * ve + .4 * (ctx.fbm(8, 4) - .5))[..., None]
    G = no + (G * (1 + .04 * ve)[..., None] - no) * np.clip(cerca * 1.2 * smooth(470 * ctx.U, 60 * ctx.U, y - s[None]), 0, 1)[..., None]
    P = Q.viva(C, A, 1.75, 1.05, 1.08, 88)
    P = np.where(su[..., None], G, P)
    T = np.clip(T + (P - T) * A[..., None], 0, 250)
    gen = q & ~su
    fr = gen & (I == 8)
    T = T + c_(255, 214, 150) * (blur(fr.astype(F32), 5 * ctx.U) * 1.5 + blur(fr.astype(F32), 16 * ctx.U) * 3.0)[..., None]
    T = T + c_(120, 130, 150) * (smooth(.62, .92, vi) * (.07 + .34 * cerca) * np.where(gen, .30, 1))[..., None]
    T = np.clip(T, 0, 250)
    reg = np.full((H, W), CIELO, np.uint8)
    reg[su], reg[ro], reg[gen] = ROCA, MONTANA, CERCANO
    ru = np.full((H, W), np.radians(-14), F32)
    ru[q & su] = modela(ctx, lum(G), an)[q & su]
    ru[gen] = np.nan
    pl = np.zeros((H, W), np.uint8)
    pl[su], pl[gen] = 1, 2
    foco, pr = figuras(ctx, gen, I, T)
    cam = {0: camino([(0, .1), (1, .15), (1, .3), (0, .3)], .06), 1: camino([(0, .5), (.25, .5), (.5, .3), (.75, .55), (1, .72), (1, .9), (0, .8)], .05), 2: camino([(.70, .4), (.78, .5), (.30, .3), (.22, .4), (.13, .45)], .04)}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(176, 190, 226) * .8, k_tiza=.55, k_hueco=.70, foco=foco, protege=pr.astype(F32)), dict(Z=np.where(q, 1.0, 60), persona=gen, suelo=su, derecha=gen & (u > .5))


CUADROS = dict(k5=k5, hidden=hidden, cargas=cargas, dos1=lambda W=1920, H=1080: _dos(1, W, H), dos2=lambda W=1920, H=1080: _dos(2, W, H), dos3=lambda W=1920, H=1080: _dos(3, W, H), hoja=lambda W=1920, H=1080: hoja(W, H, not _cu().SIN), **{f'cinco{k}': (lambda W=1920, H=1080, k=k: cinco(k, W, H)) for k in (1, 2, 3)})
