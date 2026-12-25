"""carga.py — la montaña hecha bulto: la pirámide del Gasherbrum II sobre una lona cobalto con ojales, atada con cuerda de cáñamo.

La pirámide sale del relieve real (Copernicus GLO-30, ver ../superficie.py): de la cima, 8 035 m, hasta los 6 950 m, a 1:1 040. De frente, que es
como se la ve casi siempre, es exacta; de fondo está aplastada a poco más de la mitad, porque si no, no habría espalda que la llevara.

Ejes de la carga: x a la derecha de quien la mira, y arriba, z hacia quien la mira. El origen es la cima.
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import superficie as SU
from comun import *

CA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'cache')) + '/'
AZ = 205.0                                                 # desde dónde se la mira: el sursuroeste
ESC, HONDO = 1040.0, .56                                   # metros por metro, y cuánto fondo conserva
BASE, PIE = -.93, -1.55                                    # hasta dónde baja la montaña y hasta dónde el bulto
SITIO = (649402.0, 3958314.0)


def relieve(paso=6.0, ancho=700.0, delante=760.0, detras=420.0):
    """la rejilla de la pirámide, girada hacia quien mira → (n, m, 3) y sus mapas"""
    m = SU.malla()
    a = np.radians(AZ)
    ex, ez = np.array((np.sin(a - np.pi / 2), np.cos(a - np.pi / 2))), np.array((np.sin(a), np.cos(a)))
    u, w = np.arange(-ancho, ancho + 1, paso), np.arange(-detras, delante + 1, paso)
    U, W_ = np.meshgrid(u, w)
    E = SITIO[0] + U * ex[0] + W_ * ez[0]
    Nn = SITIO[1] + U * ex[1] + W_ * ez[1]
    q = lambda M: cv2.remap(M, ((E - SU.X0) / SU.P - .5).astype(np.float32), ((SU.Y1 - Nn) / SU.P - .5).astype(np.float32), cv2.INTER_CUBIC)
    z = q(m['z'])
    P = np.stack([U / ESC, (z - 8035.0) / ESC, W_ / ESC * HONDO], -1)
    return P, {k: q(m[k]) for k in ('nieve', 'veta', 'pend', 'brillo')}, (E, Nn)


IZQ, DER, FRENTE, ATRAS, CENTRO = .55, .66, .335, .33, .10   # la planta redondeada del trozo que se carga


def planta(th, d=1.0):
    """el contorno, por direcciones (0 = hacia quien mira) → x, z"""
    s, c = np.sin(th), np.cos(th)
    f = lambda q: np.sign(q) * np.abs(q) ** .77
    return np.where(s > 0, DER, IZQ) * f(s) * d, CENTRO + np.where(c > 0, FRENTE, ATRAS) * f(c) * d


def contorno(x, z):
    """1 en la orilla del trozo que se carga; menos, dentro"""
    return (np.abs(x) / np.where(x > 0, DER, IZQ)) ** 2.6 + (np.abs(z - CENTRO) / np.where(z > CENTRO, FRENTE, ATRAS)) ** 2.6


_ALT = {}


def talla():
    """el relieve, con el filo que pide un monte de un metro: costillas y canales más marcados, y la punta en punta. → altura (m) y roca (0..1)"""
    if 'talla' not in _ALT:
        P, m, _ = relieve()
        z = (P[..., 1] * ESC + 8035.0).astype(np.float32)
        g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
        pe, ve, br = (m[k].astype(np.float32) for k in ('pend', 'veta', 'brillo'))
        rr = np.hypot(P[..., 0], P[..., 2] / HONDO) * ESC
        em = ss(.40, .85, g(pe, 2))
        r = np.random.default_rng(5)
        ru = g(r.standard_normal(z.shape).astype(np.float32), 1.0)
        ru /= ru.std()
        lejos = 1 - np.exp(-(rr / 45.0) ** 2)
        z2 = z + (1.25 * (z - g(z, 7)) + .9 * (z - g(z, 2.6)) + 6.5 * g(ve, .7) * em + 2.6 * ru * em) * lejos
        cv = (z2 - g(z2, 4.5)) / 9.0
        z2 -= 26.0 * (1 - np.exp(-rr / 26.0))
        z2 = np.minimum(z2, 8035.0 - .55 * rr)
        fr = g(r.standard_normal(z.shape).astype(np.float32), 9)
        fr /= fr.std()
        es = np.sin((z + 14 * fr) / 17.0)                                              # estratos: la roca se agarra a bandas
        ro = ss(.50, .92, .42 * pe + .30 * np.clip(cv, -1, 1.2) + .16 * np.clip(ve, -1.8, 1.8) + .09 * es + .10 * fr - .55 * br - .05) * ss(.50, .85, g(pe, 1.5))
        ro *= ss(10, 40, rr)
        _ALT['talla'] = z2, ro.astype(np.float32), np.clip(cv, -1, 1).astype(np.float32)
    return _ALT['talla']


def _saca(M, x, z):
    u, w = (np.asarray(x) * ESC + 700.0) / 6.0, (np.asarray(z) / HONDO * ESC + 420.0) / 6.0
    return cv2.remap(M.astype(np.float32), np.atleast_2d(u).astype(np.float32), np.atleast_2d(w).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(np.shape(x))


def altura(x, z, liso=0):
    """la altura de la montaña en el punto (x, z) de la carga"""
    if liso not in _ALT:
        P, _, _ = relieve()
        _ALT[liso] = cv2.GaussianBlur(P[..., 1], (0, 0), liso) if liso else P[..., 1]
    return _saca(_ALT[liso], x, z)


def montana(na=760, nr=230):
    """la piel de la montaña, en anillos alrededor de la cima, con un faldón que se mete bajo la lona → V, F, color por punto, cuánta roca"""
    z2, roca, cv = talla()
    th = np.arange(na) / na * 2 * np.pi
    fil, mas = [], []
    for d in np.linspace(.0, 1, nr) ** .92:
        x, z = planta(th, max(d, .0015))
        x, z = x, z - CENTRO * (1 - ss(0, .55, d))                                 # los anillos nacen en la cima y acaban en el contorno
        y = (_saca(z2, x, z) - 8035.0) / ESC
        y = y + (altura(x, z, 1.0) - y) * ss(.975, 1, d)
        fil.append(np.stack([x, y, z], 1))
        mas.append((_saca(roca, x, z), _saca(cv, x, z)))
    x1, z1 = planta(th)
    y1 = fil[-1][:, 1]
    for h in (.012, .05, .12, .22, .34):
        x, z = pared(th, y1 - h)
        fil.append(np.stack([x, y1 - h, z], 1))
        mas.append(mas[-1])
    n = len(fil)
    V = np.vstack(fil)
    ro, hu = (np.concatenate([a[i] for a in mas]) for i in range(2))
    F = [[i * na + j, (i + 1) * na + j, (i + 1) * na + (j + 1) % na, i * na + (j + 1) % na] for i in range(n - 1) for j in range(na)] + [list(range(na))[::-1]]
    r = np.random.default_rng(3)
    ro = np.clip(ro + .10 * r.normal(0, 1, len(V)) * (ro > .05), 0, 1)
    nv = np.array((.80, .80, .82)) * (1 + .10 * np.minimum(hu, 0))[:, None]
    C = nv * (1 - ro)[:, None] + np.array((.150, .112, .098)) * ro[:, None] * (1 + .30 * hu + .22 * r.normal(0, 1, len(V)))[:, None]
    return V, F, np.clip(C, .015, .95), ro


OJALES = 14
AFINA = .80                                                 # el pie del bulto es más estrecho que la montaña


def pared(th, y):
    """el costado del bulto a la altura y"""
    x1, z1 = planta(th)
    y1 = altura(x1, z1, 2.5)
    t = ss(0, 1, np.clip((y1 - y) / (y1 - PIE), 0, 1)) * .55 + .45 * np.clip((y1 - y) / (y1 - PIE), 0, 1)
    k = 1 - t * (1 - AFINA)
    return x1 * k, CENTRO - .04 * t + (z1 - CENTRO) * (1 - t * (1 - .84))


def solido(na=160):
    """lo que choca con la lona: la montaña alisada y los costados del bulto, cerrado"""
    th = np.arange(na) / na * 2 * np.pi
    fil = []
    for d in np.linspace(.02, 1, 34) ** .8:
        x, z = planta(th, d)
        fil.append(np.stack([x, altura(x, z, 2.5), z], 1))
    x1, z1 = planta(th)
    y1 = altura(x1, z1, 2.5)
    for t in np.linspace(0, 1, 22)[1:]:
        y = y1 * (1 - t) + PIE * t
        x, z = pared(th, y)
        fil.append(np.stack([x, y, z], 1))
    n = len(fil)
    V = np.vstack(fil + [[[0, altura(0., CENTRO, 2.5), CENTRO]], [[0, PIE, CENTRO - .04]]])
    F = [[i * na + j, (i + 1) * na + j, (i + 1) * na + (j + 1) % na, i * na + (j + 1) % na] for i in range(n - 1) for j in range(na)]
    F += [[len(V) - 2, j, (j + 1) % na] for j in range(na)] + [[len(V) - 1, (n - 1) * na + (j + 1) % na, (n - 1) * na + j] for j in range(na)]
    return V, F


def borde(th):
    """a qué altura llega la lona en cada dirección: sube en los ojales y entre uno y otro cuelga, como una fila de colinas"""
    f = (th / (2 * np.pi) * OJALES + .5) % 1.0
    k = np.floor(th / (2 * np.pi) * OJALES + .5 + 1e-9).astype(int) % OJALES
    r = np.random.default_rng(12)
    an = (np.arange(OJALES) - .5) / OJALES * 2 * np.pi
    h = np.where(np.cos(an) > .3, -.615, -.50) + .06 * (np.sin(an) < -.6) + r.uniform(-.028, .036, OJALES)
    a, b = h[k], h[(k + 1) % OJALES]
    return a * (1 - f) + b * f - .062 * np.sin(np.pi * f) ** .75, f


CUERDAS = (-1.10, -1.38)


def lona(na=336, n1=42, n2=30, cuadros=30):
    """la lona se cose ya puesta (sube por el costado y se dobla sobre la ladera), se cuelga de sus ojales, se ata y se deja caer"""
    t0 = time.time()
    th = np.arange(na) / na * 2 * np.pi
    x1, z1 = planta(th)
    y1 = altura(x1, z1, 2.5)
    ye, f = borde(th)
    # hasta dónde se mete en la ladera en cada dirección para llegar a la altura del borde
    de = np.full(na, 1.0)
    for d in np.linspace(1, .30, 141):
        x, z = planta(th, d)
        k = (altura(x, z, 2.5) < ye)
        de = np.where(k & (de >= d - .0051), d, de)
    r = np.random.default_rng(4)
    fa = r.random(6) * 6.28
    fil = []
    ho = .022
    for t in np.linspace(0, 1, n1):
        y = (PIE - .010) * (1 - t) + (y1 + ho) * t
        x, z = pared(th, np.minimum(y, y1))
        pl = ho + (.011 * np.sin(21 * th + fa[0] + 4 * t) + .008 * np.sin(34 * th + fa[1] - 5 * t) + .008) * np.sin(np.pi * np.clip(t, .02, 1)) ** .5
        q = np.hypot(x, z - .06)
        fil.append(np.stack([x * (1 + pl / q), y, .06 + (z - .06) * (1 + pl / q)], 1))
    for t in np.linspace(0, 1, n2 + 1)[1:]:
        d = 1.0 + ho * 2.2 * (1 - t) + (de - 1.0) * t
        x, z = planta(th, d)
        x_, z_ = planta(th, np.minimum(d, 1))
        fil.append(np.stack([x, altura(x_, z_, 2.5) + ho + .006 * np.sin(29 * th + fa[2] + 6 * t) * np.sin(np.pi * t), z], 1))
    P = np.concatenate(fil)
    nf = n1 + n2
    g = np.arange(nf * na).reshape(nf, na)
    Q = np.stack([g[:-1], np.roll(g[:-1], -1, 1), np.roll(g[1:], -1, 1), g[1:]], -1).reshape(-1, 4)
    TH, fila, fi = np.broadcast_to(th, (nf, na)).ravel(), np.repeat(np.arange(nf), na), np.broadcast_to(f, (nf, na)).ravel()
    # dos vueltas de cuerda aprietan el bulto
    ce = sum(np.exp(-((P[:, 1] - y) / .010) ** 2) for y in CUERDAS) * (fila < n1)
    P1 = P.copy()
    q = 1 - .030 * np.clip(ce, 0, 1) / np.maximum(np.hypot(P[:, 0], P[:, 2] - .06), .1)
    P1[:, 0], P1[:, 2] = P[:, 0] * q, .06 + (P[:, 2] - .06) * q
    oj = (fila == nf - 1) & (np.minimum(fi, 1 - fi) < .05)
    pin = np.maximum.reduce([oj * 1.0, (ce > .55) * .9, (fila == 0) * .9, .45 * (fila == nf - 1), .06 * (fila >= n1), .012 * np.ones(len(P))])
    vacia()
    o = nueva('lona', bl(P), Q.tolist())
    o.shape_key_add(name='0')
    kb = o.shape_key_add(name='1')
    kb.data.foreach_set('co', bl(P1).astype(np.float32).ravel())
    kb.value = 0
    kb.keyframe_insert('value', frame=1)
    kb.value = 1
    kb.keyframe_insert('value', frame=8)
    Vs, Fs = solido()
    s = nueva('solido', bl(Vs), Fs)
    s.modifiers.new('c', 'COLLISION')
    s.collision.thickness_outer, s.collision.cloth_friction = .006, 20
    mo = tela(o, pin, masa=.40, tenso=15, dobla=.35, crece=.050, calidad=6, choque=.006, propio=0, fin=cuadros)
    mo.settings.pin_stiffness = .8
    simula(cuadros)
    P = resultado(o)
    np.savez(CA + 'lona.npz', P=np.stack([P[:, 0], P[:, 2], -P[:, 1]], -1).astype(np.float32), F=Q, th=TH, fila=fila, f=fi, na=na, nf=nf, n1=n1)
    print('lona', len(P), 'puntos ·', f'{time.time() - t0:.0f} s', flush=True)


_LO = []


def cara_lona(x, y, delante=True):
    """el punto de la lona que queda delante (o detrás) en (x, y)"""
    if not _LO:
        _LO.append(np.load(CA + 'lona.npz')['P'].astype(float))
    P = _LO[0]
    q = P[(P[:, 2] > .06) == delante]
    i = np.argsort(np.hypot(q[:, 0] - x, q[:, 1] - y))[:6]
    return np.array((x, y, q[i, 2].mean()))


def coloca(P, T):
    """de los ejes de la carga a los del cuerpo. T = (giro 3×3, sitio de la cima)"""
    return np.asarray(P, float) @ T[0].T + T[1]


def monta(T, letras=False):
    """la carga entera, puesta en su sitio → lista de objetos. Índices: 10 montaña, 11 lona, 12 cuerda, 13 ojales"""
    V, F, C, ro = montana()
    o = nueva('monte', bl(coloca(V, T)), F)
    K.colorea(o, C)
    K.pon(o, K.material('monte', rug=.62, atributo='tono', sss=0, brillo=.22, relieve=((420, .0006), (120, .0012))), 10)
    d = np.load(CA + 'lona.npz')
    P, Q, fila, th, f = d['P'].astype(float), d['F'], d['fila'], d['th'], d['f']
    nf, na, n1 = int(d['nf']), int(d['na']), int(d['n1'])
    P = alisa(P, Q.tolist(), 3, .5)
    o = nueva('lona', bl(coloca(P, T)), Q.tolist())
    o.modifiers.new('g', 'SOLIDIFY').thickness = .004
    K.pon(o, K.material('lona', (.026, .072, .345), .66, brillo=.24, relieve=((900, .0004), (60, .0016)), tinte=.10, pelusa=.15), 11, 1)
    # las cuerdas: dos vueltas, y de cada ojal baja un cabo hasta la primera
    G = P.reshape(nf, na, 3)
    cab = K.material('cabo', (.62, .55, .42), .85, brillo=.15, relieve=((500, .0006),), tinte=.15)
    par, aros = [], []
    fuera = lambda p, r: p * (1, 1, 1) + (p - (0, p[1], .06)) / max(np.hypot(p[0], p[2] - .06), .05) * r
    for y in CUERDAS:
        q = np.array([G[:n1][np.argmin(np.abs(G[:n1, j, 1] - y)), j] for j in range(0, na, 2)])
        q = np.array([fuera(p, .008) for p in q])
        q = np.vstack([q, q[:2]])
        par.append(K.tubo(coloca(suaviza(q, 3), T), .0085, 8, False))
    ojs = [int(round((k + .5) / OJALES * na)) % na for k in range(OJALES)]
    # por delante, el cabo va de ojal en ojal ceñido a la nieve y deja libre el paño del nombre; por los lados y por detrás, baja
    lazo = [OJALES - 2, OJALES - 1, 0, 1]
    if 1:
        an = [(k + .5) / OJALES * 2 * np.pi for k in lazo]
        an = np.unwrap(an)
        rad = lambda p, a: np.hypot(p[0], p[2]) / max(np.hypot(*planta(a)), 1e-6)
        ds = [rad(G[nf - 2, ojs[k]], a) for k, a in zip(lazo, an)]
        a = np.linspace(0, 3, 90)
        d_ = np.interp(a, range(4), ds) - .020 * np.sin(np.pi * (a % 1.0))
        x, z = planta(np.interp(a, range(4), an), d_)
        L_ = np.stack([x, altura(x, z, 2.5) + .016, z], 1)
        par.append(K.tubo(coloca(suaviza(L_, 3), T), .0062, 8, False))
    for k_, j in enumerate(ojs):
        cam = [] if k_ in (OJALES - 1, 0) else [G[i, j] for i in range(nf - 1, 2, -3) if G[i, j, 1] > CUERDAS[0] - .01 or i >= n1]
        cam = np.array([p + (fuera(p, .010) - p if abs(p[1]) > .85 else np.array((0, .010, .004))) for p in cam])
        if len(cam) > 3:
            par.append(K.tubo(coloca(suaviza(cam, 4), T), .0062, 8, False))
        # el ojal
        p, a, b = G[nf - 2, j], G[nf - 1, (j + 3) % na] - G[nf - 1, (j - 3) % na], G[nf - 1, j] - G[nf - 4, j]
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        n = np.cross(a, b)
        n /= np.linalg.norm(n)
        n = n if n[1] > 0 else -n
        t = np.linspace(0, 2 * np.pi, 21)
        aros.append(K.tubo(coloca(p + n * .006 + .017 * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * np.cross(n, a)), T), .0052, 8, False))
        # y de ahí tira un cabo ladera arriba, hacia la cima
        e = np.linspace(0, 1, 14)[:, None]
        x, z = p[0] * (1 - .30 * e[:, 0]), p[2] + (.02 - p[2]) * .30 * e[:, 0]
        cu = np.stack([x, np.maximum(altura(x, z, 2.5), p[1] * (1 - e[:, 0])) + .010, z], 1)
        if 0:
            par.append(K.tubo(coloca(cu, T), .0045, 8, False))
    Vv, Ff = K.une(par)
    K.pon(nueva('cabos', bl(Vv), Ff), cab, 12)
    Vv, Ff = K.une(aros)
    K.pon(nueva('ojales', bl(Vv), Ff), K.material('ojal', (.55, .56, .58), .35, metal=.7, brillo=.5), 13)


def gris_carga(ruta, azs=(0, 35, 90, 180), W=640, H=720):
    import raster as RA
    V, F, C, ro = montana()
    d = np.load(CA + 'lona.npz')
    tri = lambda F: np.array([t for g in F if len(g) == 4 for t in ((g[0], g[1], g[2]), (g[0], g[2], g[3]))])
    Vv = np.concatenate([V, d['P']]).astype(np.float32)
    fa, fb = tri(F), tri(d['F'].tolist())
    Ff = np.concatenate([fa, fb + len(V)])
    I = np.r_[np.zeros(len(fa), int), np.ones(len(fb), int)]
    im = []
    for a in azs:
        a = np.radians(a)
        cam = RA.CamaraB(W, H, (np.sin(a) * 4, -.35, np.cos(a) * 4), (0, -.76, 0), 80)
        im.append(RA.gris(cam, Vv, Ff, (np.sin(a) * .5 - .6, .6, np.cos(a) * .7 + .2), I))
    cv2.imwrite(ruta, np.clip(np.hstack(im), 0, 255).astype(np.uint8))


if __name__ == '__main__':
    if sys.argv[1] == 'lona':
        lona()
    gris_carga(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'salida', 'carga.jpg'))
