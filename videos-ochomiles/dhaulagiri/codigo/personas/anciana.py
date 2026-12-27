"""anciana.py — la mujer que ha estado siempre ahí. Primero son dos ojos detrás de la celosía; después abre el chal y es la montaña.

    python anciana.py cara ../../salida/an_cara.exr W H muestras        estudio de la cara sola
    python anciana.py chal                                              deja caer la tela → ../../cache/chal.npz
    python anciana.py monta ../../salida/anciana.exr W H muestras [ojos]

El borde de arriba del chal es, punto por punto, el contorno del G I de monte.py: la cabeza cae debajo de la cima y el pico pequeño de la
izquierda es la mano que levanta la tela. Es una mujer inventada: la web no nombra ni retrata a ninguna.
"""
import os
import sys

from comun import *
from cara import _rasteriza, _uv, con_uv, deb, m_foto
from mantos import cuerpo_posado, deblender

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

A = 'macrodetails/'
QUIEN['anciana'] = dict(
    formas={**mb(asian_female_old=.50, caucasian_female_old=.35, asian_female_young=.05, caucasian_female_young=.10, universal_female_old_averagemuscle_averageweight=.62, universal_female_old_averagemuscle_minweight=.23, universal_female_young_averagemuscle_averageweight=.15),
            'head/head-oval': .70, 'head/head-fat-decr': .20, **lados('cheek/%s-cheek-bones-incr', .62), **lados('eyes/%s-eye-bag-incr', .35), 'nose/nose-scale-horiz-decr': .35, 'nose/nose-hump-incr': .15,
            **lados('eyes/%s-eye-height2-incr', .40), 'chin/chin-width-decr': .55, 'chin/chin-prominent-incr': .12, 'mouth/mouth-lowerlip-volume-incr': .35, 'mouth/mouth-upperlip-volume-incr': .25, **lados('eyes/%s-eye-scale-incr', .42)},
    gesto=gesto(**par('MouthPullUp', .52, .08), **par('CheekUp', .46, -.08), **par('LowerLidUp', .30), **par('UpperLidClosed', float(os.environ.get('PARPADO', .04))), **par('InnerBrowUp', .20), NasolabialDeepener=.35),
    piel=dict(foto='old_lightskinned_female_diffuse.png', tinte=(.80, .585, .44), sangre=.85, relieve=.0021), iris=(.120, .062, .022), edad=1.25)
OJOS_Y, ZC, ESC, PX = 640.0, 1.62, 2250.0, 1920                          # fila de los ojos, distancia de la cámara, píxeles por metro en z = 0
FPX = ESC * ZC
YC = (OJOS_Y - 540) / FPX * ZC


def mundo(x, y, z):
    """del píxel (en 1920 × 1080) al punto que cae ahí a la profundidad z. Los ojos están en el origen"""
    k = (ZC - np.asarray(z, float)) / FPX
    return np.stack(np.broadcast_arrays((np.asarray(x, float) - 960) * k, YC - (np.asarray(y, float) - 540) * k, np.asarray(z, float)), -1)


def linea():
    """el contorno S de la película, seguido por la caída del chal sobre el hombro → (n, 2) en píxeles, a pasos iguales"""
    import monte as M
    s = M.contorno(1920, 1080, suave=1.6)
    x = np.arange(0, 1454, 3.0)
    p = np.c_[x, np.interp(x, np.arange(1920), s)]
    p = np.r_[[(-150, 720), (-90, 655), (-40, 600)], p, suaviza([(1453, 610, 0), (1512, 672, 0), (1566, 770, 0), (1630, 890, 0), (1720, 1010, 0), (1840, 1130, 0)], 10)[1:, :2]]
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    q = np.arange(0, d[-1], 9.0)
    p = np.c_[np.interp(q, d, p[:, 0]), np.interp(q, d, p[:, 1])]
    # en la mano, la tela pasa por dentro del puño: ahí el contorno lo hacen los nudillos
    k = ss(118, 172, p[:, 0]) * ss(318, 272, p[:, 0])
    p[:, 1] += 52 * k
    return p


def fondo_de(x):
    """a qué profundidad va el borde: sobre la coronilla, y hacia nosotros donde lo lleva la mano"""
    return np.interp(x, (-150, 60, 120, 165, 205, 290, 345, 385, 470, 760, 960, 1180, 1453, 1600, 1840), (.085, .090, .093, .099, .104, .107, .108, .088, .030, -.055, -.080, -.070, -.050, -.030, .0))


def pose(c):
    p = {'root': [('g', Y, -7)], 'spine03': [('g', X, 4)], 'spine02': [('g', X, 5)], 'spine01': [('g', X, 5), ('g', Z, 2)], 'neck01': [('g', X, 3), ('g', Y, 3)], 'neck02': [('g', X, -2), ('g', Y, 3), ('g', Z, 2)],
         'neck03': [('g', X, -6), ('g', Z, 2)], 'head': [('g', X, -7), ('g', Y, 2), ('g', Z, 3)], 'clavicle.R': [('g', Z, -12), ('g', Y, 8)]}
    p.update(dict(QUIEN['anciana']['gesto']))
    d, rep, _ = dedos(c, 'R', {2: (62, 78, 40), 3: (66, 80, 42), 4: (68, 80, 42), 5: (66, 74, 40)}, abre=(0, 3, 0, -2, -5), pulgar=(18, 26, 22))
    p.update(d)
    c.posa(p)
    o = .5 * (c.punto('eye.L') + c.punto('eye.R')) if 'eye.L' in c.orden else ojos_c(c)
    r = -o
    c.posa(p, 1.0, r)
    # la mano derecha, a la altura de la frente, con la palma hacia nosotros: la tela pasa entre los dedos y la palma
    p = brazos(c, p, r, {'R': (mundo(262, 716, .078), (-.50, -1.0, -.10))})
    p = orienta(c, p, r, 'R', (-.20, 1.0, .10), (.12, .12, -1.0), rep)
    c.posa(p, 1.0, r)
    return p, r


def ojos_c(c):
    v = [c.piel(np.unique([k for f in c.G[f'helper-{l}-eye'] for k in f])).mean(0) for l in 'lr']
    return .5 * (v[0] + v[1])


def figura():
    c = Cuerpo(QUIEN['anciana']['formas'])
    c.nombre = 'anciana'
    return c, *pose(c)


# ------------------------------------------------------------------ el chal
def delante(x):
    """cuánto cuelga por delante (m): corto sobre la frente, recogido en la mano, largo sobre el hombro izquierdo"""
    return np.interp(x, (-150, 60, 150, 205, 262, 380, 560, 760, 880, 990, 1060, 1120, 1170, 1230, 1300, 1560, 1840), (.24, .20, .165, .150, .155, .165, .140, .088, .052, .050, .072, .165, .330, .45, .50, .46, .40))


def cose_chal():
    c, p, r = figura()
    L = linea()
    n = len(L)
    z0 = fondo_de(L[:, 0])
    C = mundo(L[:, 0], L[:, 1], z0)                                       # la línea de la que cuelga todo
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    nf, nb = 56, 62
    q = np.r_[-np.linspace(1, 0, nf, endpoint=False), np.linspace(0, 1, nb)]    # −1 el ribete de delante, 0 la línea, 1 el final de la espalda
    lf, lb = delante(L[:, 0]), np.interp(L[:, 0], (-150, 300, 960, 1500, 1840), (.50, .62, .60, .52, .40))
    r_ = np.random.default_rng(4)
    fa = np.cumsum(np.interp(np.arange(n), np.linspace(0, n - 1, 14), r_.uniform(.060, .135, 14)))   # pliegues de ancho desigual
    puno = ss(100, 130, L[:, 0]) * ss(384, 350, L[:, 0])                  # lo que agarra la mano, del meñique al pulgar
    P = np.zeros((len(q), n, 3))
    D = np.zeros((len(q), n))
    for k, u in enumerate(q):
        d = -u * lf if u < 0 else u * lb
        D[k] = u * (lf if u < 0 else lb)
        lado = 1 if u < 0 else -1                                         # delante / detrás de la línea
        cae = np.clip(d / .03, 0, 1)
        a = (.0004 + .026 * np.clip(d / .09, 0, 1) ** .8) * np.interp(L[:, 0], (700, 860, 1060, 1200), (1, .35, .35, 1))
        ab = lado * (.030 * np.sin(np.clip(d / .045, 0, 1) * np.pi / 2) + (.10 if u < 0 else np.interp(L[:, 0], (1300, 1600), (.55, .20))) * d)
        if u < 0:                                                         # en el puño: por debajo de los dedos, y sale por delante de la palma
            ab = ab * (1 - puno) + np.interp(L[:, 0], (230, 300), (.020, .026)) * ss(0, .060, d) * puno
            a = a * (1 - .82 * puno * ss(.110, .060, d))
        P[k] = C + np.stack([0 * d, -d + .012 * np.clip(d / .03, 0, 1), ab + a * (np.sin(fa * 2 * np.pi) + .35 * np.sin(fa * 4.6 * np.pi + 1))], -1)
        P[k, :, 0] += .5 * a * np.cos(fa * 2 * np.pi)
    P = P.reshape(-1, 3)
    g = np.arange(len(q) * n).reshape(len(q), n)
    F = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4)
    sc = vacia()
    o = nueva('chal', bl(P), F.tolist())
    i, V, Fc = cuerpo_posado(c)
    ma_ = peso(c, [b for b in c.orden if b.endswith('.R') and b.startswith(('finger', 'metacarpal', 'wrist', 'lowerarm02'))])[i] > .4
    Fc = [f for f in Fc if not any(ma_[k] for k in f)]
    V[V[:, 1] > .045] += normales(V, Fc)[V[:, 1] > .045] * .010           # el pelo y el gorro
    cu = nueva('cuerpo', bl(V), Fc)
    cu.modifiers.new('c', 'COLLISION')
    cu.collision.thickness_outer, cu.collision.cloth_friction = .004, 30
    Pt, Ft, _ = lee_tela('../../cache/an_tunica.npz')
    tu = nueva('tunica', bl(Pt), Ft)
    tu.modifiers.new('c', 'COLLISION')
    tu.collision.thickness_outer, tu.collision.cloth_friction = .007, 20
    pin = np.where((np.abs(D) < .004) | ((puno[None] > .6) & (D < 0) & (D > -.060)), 1.0, 0.0).ravel()
    tela(o, pin, masa=.42, tenso=17, dobla=.22, crece=.035, calidad=6, propio=0, fin=52)
    simula(52)
    np.savez('../../cache/chal.npz', P=resultado(o), F=F, s=np.tile(s, len(q)), d=D.ravel(), n=n, m=len(q))
    print('chal', len(P))


def tejido(L, ruta, W=8192, H=2048, D=.70):
    """el dibujo del telar: lana cruda y una cenefa de cruces, la misma cruz de la celosía. u = a lo largo, v = distancia al ribete de delante"""
    r = np.random.default_rng(2)
    a = np.ones((H, W, 3), np.float32) * (.74, .66, .52)
    e = D / H                                                              # metros por fila
    fila = lambda y0, y1, c: a.__setitem__((slice(int(y0 / e), int(y1 / e))), c)
    MAD, NOG, SHI, ORE, CRU = (.36, .062, .030), (.085, .040, .022), (.040, .185, .180), (.56, .215, .045), (.76, .68, .54)
    fila(0, .0035, NOG); fila(.0035, .0075, MAD); fila(.0075, .0090, CRU); fila(.0090, .0330, MAD); fila(.0330, .0345, CRU); fila(.0345, .0385, NOG); fila(.0450, .0466, SHI); fila(.0495, .0508, MAD)
    x = (np.arange(W) + .5) / W * L
    y = (np.arange(H) + .5) * e
    X_, Y_ = np.meshgrid(x, y)
    p = .0230                                                              # una cruz cada 23 mm
    u, v = (X_ / p) % 1 - .5, (Y_ - .0210) / p
    q = lambda k: np.round(k * 13) / 13                                    # escalonada, como la da el hilo
    au, av = np.abs(q(u)), np.abs(q(v))
    cruz = ((au < .11) & (av < .42)) | ((av < .11) & (au < .42)) | (np.maximum(au, av) < .20)
    ban = (Y_ > .0095) & (Y_ < .0325)
    a[ban & cruz] = CRU
    a[ban & (au < .055) & (av < .055)] = SHI
    a[ban & (np.abs(au - .5) < .06) & (av < .10)] = ORE
    # hilos: ninguno igual al de al lado
    a *= (1 + .035 * r.standard_normal((H, 1, 1)) + .025 * r.standard_normal((1, W, 1))) * (1 + .06 * r.standard_normal((H, W, 1)))
    a *= (1 + .10 * cv2.resize(r.standard_normal((8, 40)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC))[..., None]
    b = np.where(np.clip(a, 0, 1) <= .0031308, 12.92 * a, 1.055 * np.clip(a, 1e-9, 1) ** (1 / 2.4) - .055)
    cv2.imwrite(ruta, (np.clip(b, 0, 1) * 255).astype(np.uint8)[::-1, :, ::-1])


def pon_chal():
    d = np.load('../../cache/chal.npz')
    P, F, s, t, m, n = d['P'], d['F'], d['s'], d['d'], int(d['m']), int(d['n'])
    lf = -t.reshape(m, n)[0]
    from scipy.spatial import cKDTree
    s0 = s.reshape(m, n)[0]
    q = np.linspace(0, n - 1, 6 * n)
    B = np.c_[np.interp(q, np.arange(n), s0), np.interp(q, np.arange(n), -lf)]
    la = np.r_[0, np.cumsum(np.hypot(*np.diff(B, axis=0).T))]
    dis, k = cKDTree(B).query(np.c_[s, t])                                  # distancia al ribete de delante, y por dónde va
    al = la[k]
    L = la[-1]
    ru = os.path.join(CU.CACHE, 'tejido.png')
    tejido(L, ru)
    o = nueva('chal', P, F.tolist())
    uv = np.stack([al / L, np.clip(dis / .70, 0, 1)], -1)
    l = o.data.uv_layers.new(name='uv')
    l.data.foreach_set('uv', uv[F].reshape(-1, 2).astype(np.float32).ravel())
    ma = m_foto('chal', ru, (1, 1, 1), rug=.95, brillo=.08, relieve=.0006, grano=((900, .0005), (130, .0012), (26, .0022)))
    nt = ma.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Sheen Weight'].default_value = .5
    # la lana deja pasar el sol: a contraluz se enciende por dentro
    tr, mz, out = nt.nodes.new('ShaderNodeBsdfTranslucent'), nt.nodes.new('ShaderNodeMixShader'), nt.nodes['Material Output']
    nt.links.new(b.inputs['Base Color'].links[0].from_socket, tr.inputs['Color'])
    mz.inputs[0].default_value = .42
    nt.links.new(b.outputs[0], mz.inputs[1]); nt.links.new(tr.outputs[0], mz.inputs[2]); nt.links.new(mz.outputs[0], out.inputs['Surface'])
    o.modifiers.new('g', 'SOLIDIFY').thickness = .0022
    K.pon(o, ma, 6, 2)
    # el fleco: hilos sueltos en el ribete
    r = np.random.default_rng(5)
    E = deblender(P.reshape(m, n, 3)[0])
    N = deblender(P.reshape(m, n, 3)[1])
    k = np.repeat(np.linspace(0, n - 1.001, 1500), 3)
    i, w = k.astype(int), (k % 1)[:, None]
    A_ = E[i] * (1 - w) + E[np.minimum(i + 1, n - 1)] * w + r.normal(0, .0006, (len(k), 3))
    di = (E - N)[i]
    di = di / np.linalg.norm(di, axis=1, keepdims=True)
    LL = r.uniform(.009, .017, len(k))
    u = np.linspace(0, 1, 5)[None, :, None]
    Q = A_[:, None] + LL[:, None, None] * u * (di[:, None] * (1 - .4 * u) + np.array((0, -.6, 0)) * u + (r.normal(0, .22, (len(k), 1, 3))) * u)
    h = bpy.data.hair_curves.new('fleco')
    h.add_curves([5] * len(k))
    h.position_data.foreach_set('vector', bl(Q.reshape(-1, 3)).astype(np.float32).ravel())
    h.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', np.tile(.00050 * np.linspace(1, .6, 5), len(k)).astype(np.float32))
    f = bpy.data.objects.new('fleco', h)
    bpy.context.scene.collection.objects.link(f)
    K.pon(f, K.material('fleco', (.30, .10, .05), .9, brillo=.1, tinte=.4), 6)


# ------------------------------------------------------------------ la cara
def surcos(c, nom, N=4096, seed=11):
    """una vida al sol: además de las patas de gallo, los pliegues de la boca, el entrecejo, las mejillas y el labio. → altura, como imagen"""
    base = cv2.imread(arrugas(c, nom, 1.0, N, seed=seed, mejilla=.06), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    T, F = _uv()
    e = ojo_ref(c)
    F = [f for f in F if all(c.V[i, 1] > e[1] - .16 for i, _ in f)]
    P = np.array([c.V[i] - e * (0, 1, 1) for f in F for i, _ in f], np.float32)
    uv = np.array([T[t] for f in F for _, t in f]) * (N, -N) + (0, N)
    tri = np.array([(k, k + a, k + a + 1) for k in range(0, len(P), 4) for a in (1, 2)])
    M = _rasteriza(tri, uv.astype(np.float64), P.astype(np.float64), N)
    x, y, z = M[..., 0], M[..., 1], M[..., 2]
    r = np.random.default_rng(seed)
    pu = cv2.GaussianBlur(r.standard_normal((N, N)).astype(np.float32), (0, 0), 60)
    pu /= pu.std()
    h = np.zeros((N, N), np.float32)

    def raya(pts, ancho, hondo, tiembla=.0005):
        """una arruga: polilínea (x, y) sobre la cara, en metros desde el centro de los ojos"""
        nonlocal h
        p = suaviza([(*q, 0) for q in pts], 10)[:, :2]
        bx = (x > p[:, 0].min() - .006) & (x < p[:, 0].max() + .006) & (y > p[:, 1].min() - .006) & (y < p[:, 1].max() + .006) & (z > -.075)
        i = np.flatnonzero(bx.ravel())
        if not len(i):
            return
        from scipy.spatial import cKDTree
        q = np.c_[x.ravel()[i], y.ravel()[i]] + pu.ravel()[i][:, None] * tiembla * np.array((.7, .7))
        dd = np.linspace(0, 1, 160)
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        pd = np.c_[np.interp(dd * L[-1], L, p[:, 0]), np.interp(dd * L[-1], L, p[:, 1])]
        d, k = cKDTree(pd).query(q)
        t = k / 159
        f = np.sin(np.pi * np.clip(t, .02, .98)) ** .55
        v = hondo * f * (np.exp(-(d / (ancho * (.5 + .5 * f))) ** 2) - .35 * np.exp(-((d - 2.0 * ancho) / ancho) ** 2))      # surco con su reborde
        o = h.ravel()
        o[i] = np.where(np.abs(v) > np.abs(o[i]), v, o[i])
        h = o.reshape(N, N)
    for s in (-1, 1):
        j = lambda a=.0012: r.normal(0, a)
        raya([(s * .0125, -.030), (s * .0215, -.040), (s * .0290, -.053), (s * .0325, -.068), (s * .0315, -.080)], .0017, .62)      # de la nariz a la boca
        raya([(s * .0300, -.074), (s * .0310, -.086), (s * .0285, -.099)], .0016, .34)                                               # la marioneta
        for k in range(6):                                                                                                          # más patas de gallo, hasta la sien
            an = np.radians(-42 + 17 * k + r.normal(0, 4))
            x0, y0, l_ = .0475, -.002, r.uniform(.020, .034)
            raya([(s * (x0 + .003 * np.cos(an)), y0 + .003 * np.sin(an)), (s * (x0 + .55 * l_ * np.cos(an)), y0 + .55 * l_ * np.sin(an) + .0012 * np.sign(an)), (s * (x0 + l_ * np.cos(an) * .92), y0 + l_ * np.sin(an) * .86)], .00085, r.uniform(.28, .55))
        for k in range(3):                                                                                                          # las ojeras
            raya([(s * .0145, -.0125 - .0045 * k), (s * .0270, -.0190 - .0052 * k), (s * .0425, -.0135 - .0050 * k)], .00095, .42 - .10 * k)
        raya([(s * .0065, .0175), (s * .0085, .0270), (s * .0070, .0370)], .0013, .34)                                              # el entrecejo
        for k in range(6):                                                                                                          # los labios, que han fruncido mucho hilo
            xx = s * (.0030 + .0050 * k + j(.0009))
            raya([(xx * 1.03, -.0560 - .0004 * k + j(.0006)), (xx, -.0590), (xx * .99, -.0618)], .00060, r.uniform(.10, .22), .0003)
        raya([(s * .058, -.052), (s * .054, -.074), (s * .043, -.094), (s * .026, -.104)], .0013, .5)                                 # el borde de la papada
    for k in range(5):                                                                                                              # la frente
        y0 = .036 + .0105 * k
        for a, b in ((-.046 + .003 * k, r.uniform(-.004, .008)), (r.uniform(-.002, .010), .044 - .002 * k)):                         # ninguna cruza la frente entera
            m_ = .5 * (a + b)
            raya([(a, y0 - .0045 + r.normal(0, .001)), (m_, y0 + .0016 + r.normal(0, .0006)), (b, y0 - .0005 + r.normal(0, .001))], .0014, .40 - .04 * k)
    # la malla fina de la piel vieja: rombos muy pequeños, más marcados en mejillas y cuello
    f = lambda a, b, s_: cv2.GaussianBlur(np.random.default_rng(s_).standard_normal((N, N)).astype(np.float32), (0, 0), a, sigmaY=b)
    ma = sum(cv2.warpAffine(g / g.std(), cv2.getRotationMatrix2D((N / 2, N / 2), an, 1.0), (N, N), borderMode=cv2.BORDER_REFLECT) for g, an in ((f(9, 1.6, 21), 28), (f(9, 1.6, 22), -34), (f(7, 1.4, 23), 80)))
    al = np.clip(.5 + .085 * ma, 0, 1)
    base = 1 - .55 * (1 - base)                                              # las del gesto, más suaves: aquí mandan las de los años
    H_ = np.clip(base - .62 * np.nan_to_num(np.clip(h, -.4, 1)) - .10 * (1 - al), 0, 1)
    ru = os.path.join(CU.CACHE, f'surcos_{nom}.png')
    cv2.imwrite(ru, (65535 * cv2.GaussianBlur(H_, (0, 0), 1.0)).astype(np.uint16))
    return ru


def rostro_a(c, mira=None):
    s = QUIEN['anciana']
    d = ojo_ref(c) - np.array((0.031, 0.8115, 0.120))
    malla = cara(c, zona=lambda V: (V[:, 1] > 0.52 + d[1]) & (np.abs(V[:, 0]) < 0.20), arruga=surcos(c, 'anciana'), **s['piel'])
    m = bpy.data.materials['piel'].node_tree
    for n in m.nodes:                                                       # las arrugas de una vida son más hondas que las de un gesto
        if n.type == 'BUMP' and abs(n.inputs['Distance'].default_value - .0011) < 1e-6:
            n.inputs['Distance'].default_value = .0026
    boca(c)
    ojo(c, mira, s['iris'], 0)
    K.pelo('sienes', c, malla, lambda v: cuero(c)(v) * (v[:, 1] < d[1] + 0.90), 1.6e6, 0.024, lambda v: np.c_[np.sign(v[:, 0]) * 0.1, np.full(len(v), -0.8), np.full(len(v), -0.6)], 0.00009, (.36, .33, .30), 1, 0.25)
    cejas(c, malla, (.10, .085, .078), grueso=0.0022, dens=1.0e6, largo=0.0072)
    for o in bpy.data.objects:                                              # pestañas cortas y claras: sin raya negra
        if o.name.startswith('pesta'):
            for m_ in o.data.materials:
                m_.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.10, .075, .060, 1)
                m_.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .45
    return malla


def peinado(c, malla, n=9000, color=(.34, .315, .29), seed=3):
    """raya en medio y el pelo hacia atrás, pegado a la cabeza; dos trenzas finas que caen por delante"""
    from scipy.spatial import cKDTree
    V, F, W = malla
    r = np.random.default_rng(seed)
    e = ojo_ref(c)
    P = c.piel(V=V, W=W)
    N = normales(P, F)
    T = np.array([(f[0], f[k], f[k + 1]) for f in F for k in range(1, len(f) - 1)])
    q = cuero(c)(V)
    T = T[q[T].min(1) > .35]
    a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    t = T[r.choice(len(T), n, p=a / a.sum())]
    u = r.dirichlet((1, 1, 1), n)[..., None]
    p, v0 = (P[t] * u).sum(1), (V[t] * u).sum(1)
    R, o = c.Rg['head'], ojos_c(c)
    la = np.sign(v0[:, 0] - .001 + r.normal(0, .0012, n))
    nudo = o + np.c_[la * .052, np.full(n, -.070), np.full(n, -.128)] @ R.T
    ar = cKDTree(P)
    m = 20
    L = np.linalg.norm(nudo - p, axis=1) * 1.25 / m
    capa = .0012 + .0055 * r.random(n) ** 1.6
    d = np.c_[la * 1.0, np.full(n, .25), np.full(n, -.25)] @ R.T
    pasos = [p]
    for k in range(m):
        h = nudo - p
        h /= np.linalg.norm(h, axis=1, keepdims=True) + 1e-6
        d = .80 * d + .34 * h + .030 * r.normal(size=(n, 3))
        i = ar.query(p)[1]
        d -= N[i] * (d * N[i]).sum(1, keepdims=True)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        p = p + d * L[:, None]
        i = ar.query(p)[1]
        p = p + N[i] * (capa - ((p - P[i]) * N[i]).sum(1))[:, None]
        pasos.append(p)
    Q = [np.stack(pasos, 1)]
    # las trenzas: tres cabos que se cruzan, hechos de pelos
    for s_ in (-1, 1):
        eje = suaviza([o + q for q in ((s_ * .060, -.075, -.085), (s_ * .078, -.115, -.050), (s_ * .088, -.165, .005), (s_ * .083, -.225, .046), (s_ * .076, -.300, .060), (s_ * .073, -.420, .058))], 14)
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(eje, axis=0), axis=1))]
        z = np.linspace(0, l[-1], 150)
        C = np.stack([np.interp(z, l, eje[:, k]) for k in range(3)], 1)
        Tg = np.gradient(C, axis=0)
        Tg /= np.linalg.norm(Tg, axis=1, keepdims=True)
        A1 = np.cross(Tg, (0, 0, 1.0))
        A1 /= np.linalg.norm(A1, axis=1, keepdims=True)
        A2 = np.cross(A1, Tg)
        for k in range(3):
            f = z * 2 * np.pi / .036 + k * 2 * np.pi / 3
            cen = C + (.0062 * np.sin(f))[:, None] * A1 + (.0034 * np.sin(2 * f))[:, None] * A2
            for _ in range(170):
                w, ph = .0046 * np.sqrt(r.random()), r.random() * 6.28
                Q.append((cen + (w * np.cos(ph + .8 * f))[:, None] * A1 + (w * .75 * np.sin(ph + .8 * f))[:, None] * A2 + np.cumsum(r.normal(0, .00005, (150, 3)), 0))[None])
    for k, q in enumerate((Q[0], np.concatenate(Q[1:]))):
        nq, mq = q.shape[:2]
        h = bpy.data.hair_curves.new('pelo')
        h.add_curves([mq] * nq)
        h.position_data.foreach_set('vector', bl(q.reshape(-1, 3)).astype(np.float32).ravel())
        h.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', np.full(nq * mq, .00030 if k == 0 else .00034, np.float32))
        b = bpy.data.objects.new('pelo', h)
        bpy.context.scene.collection.objects.link(b)
        K.pon(b, K.material('pelo', color, .42, brillo=.55, tinte=.35), 3)
    casquete(c, K.material('raiz', tuple(.45 * x for x in color), .8, brillo=.2, relieve=((300, .0015),), tinte=.3), 3, baja=-.14, frente=.80, holgura=.0004, canal=.0004, nuca=.45, grueso=.0012)


def aretes(c):
    """dos aros de plata"""
    for l, s_ in (('l', 1), ('r', -1)):
        v = c.V[np.unique([k for f in c.G['body'] for k in f])]
        e = ojo_ref(c)
        lob = np.array((s_ * .0735, e[1] - .040, e[2] - .078))
        t = np.linspace(0, 2 * np.pi, 60, endpoint=False)
        aro = lob + np.c_[.003 * np.sin(t) * s_, -.011 + .0125 * np.cos(t), .0125 * np.sin(t)]
        V, F = K.tubo(en_cabeza(c, np.vstack([aro, aro[:2]]) - e * (0, 1, 1)) if False else c.piel(V=np.vstack([aro, aro[:2]]), W=np.tile(np.eye(len(c.orden))[c.ib['head']], (62, 1))), .0011, 8, False)
        K.pon(nueva('arete', bl(V), F), K.material('plata', (.62, .60, .56), .28, brillo=.7, metal=1.0), 3, 1)


def collar(c):
    """una sarta de turquesa, coral y plata sobre la túnica"""
    from mantos import sobre
    P, F, _ = lee_tela('../../cache/an_tunica.npz')
    o = ojos_c(c)
    for k, (an, ca, ra) in enumerate(((.062, .172, .0046), (.074, .206, .0056))):
        t = np.linspace(-1, 1, 90)
        q = o + np.c_[an * np.sin(t * 1.45), -.135 - (ca - .135) * np.cos(t * 1.45) ** 1.3, .0 * t]
        A_, N_ = sobre(P, F, q, np.array((0, .12, -1.0)), .35)
        if len(A_) < 20:
            continue
        k_ = np.ones(7) / 7
        S_ = np.stack([np.convolve(np.r_[[A_[0, i]] * 3, A_[:, i], [A_[-1, i]] * 3], k_, 'valid') for i in range(3)], 1) + N_ * ra * 1.15
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S_, axis=0), axis=1))]
        z = np.arange(0, L[-1], 2.15 * ra)
        B = np.stack([np.interp(z, L, S_[:, i]) for i in range(3)], 1)
        TU, CO, PL = K.material('turquesa', (.055, .330, .310), .35, brillo=.5, relieve=((260, .0009),), tinte=.3), K.material('coral', (.50, .070, .035), .32, brillo=.5, tinte=.2), K.material('plata2', (.60, .58, .54), .34, brillo=.7, metal=1.0, relieve=((400, .0005),))
        orden = np.array([0, 0, 1, 0, 0, 2] * 40)[:len(B)]
        for j, m in enumerate((TU, CO, PL)):
            for b in B[orden == j]:
                u, v = np.meshgrid(np.linspace(0, np.pi, 9), np.linspace(0, 2 * np.pi, 15)[:-1], indexing='ij')
                V = b + ra * np.stack([np.sin(u) * np.cos(v), np.cos(u) * (.85 if j < 2 else .6), np.sin(u) * np.sin(v)], -1).reshape(-1, 3)
                g = np.arange(9 * 14).reshape(9, 14)
                Q = np.stack([g[:-1], np.roll(g[:-1], -1, 1), np.roll(g[1:], -1, 1), g[1:]], -1).reshape(-1, 4)
                K.pon(nueva('cuenta', bl(V), Q.tolist()), m, 5)


def detras(P, x0, x1, y0, y1, cuanto):
    """el brazo que tapa la tela, un poco más atrás para que no la atraviese: solo se nota su sombra al trasluz. P en mundo; la zona, en píxeles"""
    k = FPX / (ZC - P[:, 2])
    x, y = 960 + P[:, 0] * k, 540 - (P[:, 1] - YC) * k
    P = P.copy()
    P[:, 2] -= cuanto * ss(x0 - 40, x0, x) * ss(x1 + 60, x1, x) * ss(*y0, y) * ss(*y1, y)
    return P


def mano_a(c):
    """la mano que levanta la tela, con la piel de las fotografías (uñas, pliegues) y los años: dedos finos, nudillos gruesos"""
    T, F = _uv()
    bra = peso(c, [b for b in c.orden if b.endswith('.R') and b.startswith(('finger', 'metacarpal', 'wrist', 'lowerarm'))]) > .5
    F = [f for f in F if all(bra[i] for i, _ in f)]
    ids = np.unique([i for f in F for i, _ in f])
    q = {int(a): b for b, a in enumerate(ids)}
    V, W = c.V[ids].copy(), c.W[ids]
    dom, C, J = W.argmax(1), np.ones((len(ids), 3)), np.full(len(ids), .05)
    for f in (1, 2, 3, 4, 5):
        for k in (1, 2, 3):
            b = f'finger{f}-{k}.R'
            a_, z_ = c.cab[b], c.col[b]
            l = np.linalg.norm(z_ - a_)
            i = np.flatnonzero(dom == c.ib[b])
            t = np.clip((V[i] - a_) @ (z_ - a_) / l ** 2, -.1, 1.1)
            eje = a_ + t[:, None] * (z_ - a_)
            nudo = np.maximum(np.exp(-(t * l / .0085) ** 2) * (k > 1), np.exp(-((1 - t) * l / .0085) ** 2) * (k < 3))
            V[i] = eje + (V[i] - eje) * (.93 + .08 * nudo)[:, None]
            C[i] *= 1 + (np.array((1.00, .82, .76)) - 1) * (.65 * nudo + .30 * (k == 3) * t.clip(0, 1))[:, None]
            J[i] = np.minimum(t * l if k > 1 else .05, (1 - t) * l if k < 3 else .05)              # a cuánto queda la articulación más cercana
    o = nueva('mano', bl(detras(c.piel(V=V, W=W), 100, 400, (600, 670), (2000, 1900), .045)), [[q[i] for i, _ in f] for f in F])
    con_uv(o, F, T)
    K.colorea(o, C, 'mancha')
    s = QUIEN['anciana']['piel']
    ma = m_foto('piel_mano', deb(s['foto']), tuple(np.array(s['tinte']) * (.97, .95, .93)), rug=.54, sss=.16, brillo=.36, relieve=.0024, mancha='mancha', grano=((1100, .0003), (320, .0005), (150, .0003)))
    # en cada articulación, los pliegues de la piel que ha doblado mucho
    a = o.data.attributes.new('junta', 'FLOAT', 'POINT')
    a.data.foreach_set('value', J.astype(np.float32))
    n, l = ma.node_tree.nodes, ma.node_tree.links

    def mate(op, x, y=None):
        m = n.new('ShaderNodeMath')
        m.operation = op
        for k, v in enumerate((x, y)):
            if v is not None:
                (l.new(v, m.inputs[k]) if hasattr(v, 'links') else setattr(m.inputs[k], 'default_value', v))
        return m.outputs[0]
    at, ru, bu, b = n.new('ShaderNodeAttribute'), n.new('ShaderNodeTexNoise'), n.new('ShaderNodeBump'), n['Principled BSDF']
    at.attribute_name = 'junta'
    ru.inputs['Scale'].default_value = 160
    d = mate('ADD', at.outputs['Fac'], mate('MULTIPLY', mate('SUBTRACT', ru.outputs[0], .5), .0022))
    h = mate('MULTIPLY', mate('COSINE', mate('MULTIPLY', d, 2 * np.pi / .0023)), mate('EXPONENT', mate('MULTIPLY', mate('POWER', mate('DIVIDE', d, .0052), 2.0), -1.0)))
    bu.inputs['Distance'].default_value, bu.inputs['Strength'].default_value = .0005, 1.0
    l.new(h, bu.inputs['Height']); l.new(b.inputs['Normal'].links[0].from_socket, bu.inputs['Normal']); l.new(bu.outputs[0], b.inputs['Normal'])
    K.pon(o, ma, 2, 3)


def luces(dia=True):
    bg = bpy.context.scene.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.30, .40, .52, 1), .20
    sol((.60, -.62, .50), 19.0, (1.0, .74, .44), 1.0)                          # el sol, alto, detrás y a la izquierda: enciende la lana y perfila el borde
    area((-1.0, -.35, 1.30), (0, -.03, 0), .8, 27, (1.0, .84, .66))           # el suelo encalado que lo devuelve
    area((1.3, .5, 1.0), (0, 0, 0), 1.0, 7.0, (.62, .78, .95))
    area((-.10, .12, 1.45), (0, 0, 0), .16, 2.2, (1.0, .92, .80))              # la chispa de los ojos


def camara_a(W, H):
    camara((0, YC, ZC), (0, YC, 0), FPX / PX * 36, W, H)


def monta(W, H, ruta, mu, que):
    c, p, r = figura()
    sc = vacia()
    luces()
    # mira a quien la mira; con MIRADA=x,y (en metros, a la altura de la cámara), a otra parte
    mx, my = (float(q) for q in os.environ.get('MIRADA', '0,0').split(','))
    malla = rostro_a(c, (mx, YC + my, ZC))
    peinado(c, malla)
    aretes(c)
    collar(c)
    P, Ft, R_ = lee_tela('../../cache/an_tunica.npz')
    o = nueva('tunica', bl(detras(P, 100, 400, (560, 600), (850, 790), .045)), Ft)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .003
    K.pon(o, K.material('tunica', (.125, .034, .026), 1.0, brillo=.02, relieve=((900, .0007), (150, .0016), (38, .0035), (14, .006)), tinte=.30, pelusa=.7), 5, 1)
    # la mano y el antebrazo
    mano_a(c)
    pon_chal()
    camara_a(W, H)
    if que and que[0] == 'zona':
        q, e = bpy.context.scene.render, [float(x) for x in que[1:5]]
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = e[0], e[1], 1 - e[3], 1 - e[2]
    pases(ruta, mu)


def cose_tunica():
    c, p, r = figura()
    cu, ci = c.cab['neck01'][1], c.cab['spine05'][1]
    bra = lambda W: peso(c, [f'{b}.{l}' for b in BRAZO for l in 'LR'], W)
    man = lambda W: peso(c, ['wrist.L', 'wrist.R'] + [b for b in c.orden if b.startswith(('finger', 'metacarpal'))], W)
    cose(c, p, r, 'tunica', '../../cache/an_tunica.npz', lambda V, W: (man(W) > .55) | (V[:, 1] > cu + .045) | ((V[:, 1] < ci - .05) & (bra(W) < .5)), lambda V, W: .020 * (1 - bra(W)) * np.clip((cu + .05 - V[:, 1]) / .07, .3, 1) + .030 * bra(W),
         lambda V, W: np.maximum.reduce([(V[:, 1] > cu + .02) * 1.0, ((V[:, 1] < ci) & (bra(W) < .5)) * 1.0, (man(W) > .25) * .8]), masa=.40, dobla=.4, tenso=15, crece=.06, quieto=22, sosten=.12)


if __name__ == '__main__':
    if sys.argv[1] == 'chal':
        cose_chal()
    elif sys.argv[1] == 'tunica':
        cose_tunica()
    elif sys.argv[1] == 'cara':
        out, W, H, mu = sys.argv[2], *map(int, sys.argv[3:6])
        c, p, r = figura()
        vacia()
        luces()
        malla = rostro_a(c, (0, YC, ZC))
        camara((0, -.005, ZC), (0, -.005, 0), 175, W, H)
        pases(out, mu)
    else:
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]), sys.argv[6:])
