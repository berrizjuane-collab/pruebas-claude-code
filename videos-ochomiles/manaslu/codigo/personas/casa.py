"""casa.py — mayo de 1956, una casa cualquiera de Japón: alguien mayor lee el periódico y una niña se acerca a la foto de la portada.

    python casa.py cose abuelo|nina
    python casa.py monta ../../salida/casa.exr W H muestras [abuelo|nina]

Escena inventada. La web dice que la ascensión dio valor y esperanza a un Japón desmoralizado por la derrota; esto es una manera de
verlo. En el papel no hay nada escrito: las columnas son manchas, para no fingir japonés ni un titular que nadie publicó.
"""
import os
import sys

from comun import *
from mantos import ribete, sobre

QUIEN['abuelo'] = dict(
    formas={**mb(asian_male_old=.80, asian_male_young=.20, universal_male_old_averagemuscle_averageweight=.80, universal_male_young_averagemuscle_minweight=.20),
            'head/head-oval': .35, 'head/head-fat-decr': .45, **lados('cheek/%s-cheek-bones-incr', .5), **lados('eyes/%s-eye-bag-incr', .5)},
    gesto=gesto(**par('InnerBrowUp', .75, .1), **par('LowerLidUp', .55), **par('CheekUp', .45), **par('MouthPullUp', .42, .10), **par('UpperLidClosed', .12), NasolabialDeepener=.65, JawDrop=.06),
    piel=dict(foto='old_lightskinned_male_diffuse.png', tinte=(.80, .62, .48), sangre=.45, sombra=.12, relieve=.0016), edad=1.15,
    vello=(.0, .004, (.20, .19, .18)), iris=(.036, .020, .012), giro=-16, cab=(.050, .765, -.30))
QUIEN['nina'] = dict(
    formas={**mb(asian_female_child=1.0, universal_female_child_averagemuscle_averageweight=1.0), 'head/head-round': .35},
    gesto=gesto(**par('InnerBrowUp', .55), **par('OuterBrowUp', .50), **par('UpperLidOpen', .45), JawDrop=.34, **par('MouthPullUp', .25)),
    piel=dict(foto='young_lightskinned_female_diffuse2.png', tinte=(.84, .66, .53), sangre=.8, relieve=.0006), edad=0.0,
    vello=(.0, .004, (.02, .014, .011)), iris=(.030, .015, .009), giro=100, cab=(-.520, .575, .20))
CAM = dict(ojo=(0.0, .72, 3.20), mira=(0.0, .610, 0.0), foco=68)
LUZ = np.array((-.165, .795, .10))                                        # el mismo punto del cuadro que el farol de noche.py
MESA = .205


def hoja(s, t):
    """la hoja abierta: s de −1 a 1 (el lomo en 0), t de 0 abajo a 1 arriba"""
    s, t = np.asarray(s, float), np.asarray(t, float)
    x = .025 + .302 * s * (1 - .02 * np.cos(3 * s))
    y = MESA + .025 + .405 * t * (1 - .012 * s * s) + .006 * np.sin(4 * s + 1)
    z = .035 + .055 * (1 - np.abs(s)) ** 1.3 - .115 * t + .008 * np.sin(7 * s + 2 * t) + .010 * np.sin(3.2 * t + 2 * s)
    return np.stack([x, y, z], -1)


def pose(c, q):
    s = QUIEN[q]
    if q == 'abuelo':
        p, r = planta(c, s['cab'], s['giro'], 0, 2.6, (15, -20, 3))
        rl, rr = (mano(c, p, l, (22, 30, 20), pulgar=(16, 20, 14)) for l in 'LR')
        L_, R_ = hoja(1.0, .52), hoja(-1.0, .60)
        p = brazos(c, p, r, {'L': (L_ + (.040, -.055, -.040), (.9, -.7, -.2)), 'R': (R_ + (-.040, -.055, -.040), (-.9, -.7, -.2))})
        p = orienta(c, p, r, 'L', (-.55, .55, .62), (.80, .05, .60), rl)
        p = orienta(c, p, r, 'R', (.55, .55, .62), (-.80, .05, .60), rr)
    else:
        p, r = planta(c, s['cab'], s['giro'], 0, 3.4, (-2, -40, 0))
        p.update({'clavicle.R': [('g', Y, 16)]})
        rl = mano(c, p, 'L', (30, 40, 24))
        d, rr, _ = dedos(c, 'R', {2: (6, 10, 6), 3: (38, 54, 30), 4: (48, 62, 34), 5: (52, 64, 36)}, abre=(4, 4, 0, -2, -4), pulgar=(16, 26, 20))
        p.update(d)
        toca = hoja(-.52, .555) + (0, 0, .012)                                        # el dedo, a un pelo de la cuerda
        mu, p0 = toca + (-.09, -.09, .09), p
        for _ in range(4):
            p = brazos(c, dict(p0), r, {'R': (mu, (-.3, -.9, .5)), 'L': (np.array((-.36, MESA + .06, .16)), (-.2, -.5, -.8))})
            p = orienta(c, p, r, 'R', (.66, .62, -.42), (-.40, .72, .55), rr)
            p = orienta(c, p, r, 'L', (.9, -.05, .1), (0, 1, 0), rl)
            c.posa(p, 1.0, r)
            mu = mu + toca - c.punto('finger2-3.R', True)
    c.posa(p, 1.0, r)
    return p, r


def figura(q):
    c = Cuerpo(QUIEN[q]['formas'])
    c.nombre = q
    return c, *pose(c, q)


def cose_(q):
    c, p, r = figura(q)
    cu, ci = c.cab['neck01'][1], c.cab['spine05'][1]
    k = 1.0 if q == 'abuelo' else .72
    bra = lambda W: peso(c, [f'{b}.{l}' for b in BRAZO for l in 'LR'], W)
    man = lambda W: peso(c, ['wrist.L', 'wrist.R'] + [b for b in c.orden if b.startswith(('finger', 'metacarpal'))], W)
    qu = lambda V, W: (man(W) > .55) | (V[:, 1] > cu + .035 * k) | ((V[:, 1] < ci - .12 * k) & (bra(W) < .5))
    hol = lambda V, W: k * ((.034 + .022 * np.exp(-((V[:, 1] - ci - .07) / .07) ** 2)) * (1 - bra(W)) * np.clip((cu + .04 - V[:, 1]) / .07, .4, 1) + .040 * bra(W))
    pin = lambda V, W: np.maximum.reduce([(V[:, 1] > cu + .018 * k) * 1.0, ((V[:, 1] < ci - .04 * k) & (bra(W) < .5)) * 1.0, (man(W) > .30) * .8])
    cose(c, p, r, 'hanten', f'../../cache/casa_{q}.npz', qu, hol, pin, masa=.42, dobla=.60, tenso=15, crece=.06, quieto=26, sosten=.12)


def papel():
    """la hoja impresa → imagen: foto y columnas de mancha gris"""
    import cv2
    from revela import lee, tono
    H, W = 1240, 1800
    r = np.random.default_rng(4)
    a = np.full((H, W), 214, np.float32)

    def columnas(x0, x1, y0, y1, paso=21, tinta=118):
        for x in np.arange(x0 + 6, x1 - 6, paso):
            y, fin = y0 + 6, y1 - 6 - (r.random() < .25) * r.uniform(0, .5) * (y1 - y0)
            while y < fin:
                h = r.uniform(7, 13)
                a[int(y):int(y + h), int(x):int(x + 12)] -= tinta * r.uniform(.45, 1)
                y += h + 4.5
    ph = '../../salida/foto56.exr'
    C, _, _ = lee(ph)
    A = np.clip(C[..., 3:4], 0, 1)
    cie = np.linspace(82, 140, C.shape[0])[:, None, None]
    f = (tono(C) * A + cie * (1 - A)).mean(2)
    f = np.clip(12 + (f - 30) * 1.12, 14, 206)
    fh, fw = 720, 660
    f = cv2.resize(f[:, ::-1], (int(fh * f.shape[1] / f.shape[0]), fh), interpolation=cv2.INTER_AREA)
    k = (f.shape[1] - fw) // 2
    a[70:70 + fh, 60:60 + fw] = f[:, k:k + fw]
    a[60:80 + fh, 742:852] = np.where(r.random((20 + fh, 110)) < 2, 226, 0)
    for j in range(5):                                                                 # la cabecera: cinco manchas en vertical
        a[84 + j * 122:84 + j * 122 + 96, 760:838] = 52 + 60 * cv2.GaussianBlur(r.random((96, 78)).astype(np.float32), (0, 0), 9)
    columnas(60, 860, 830, 1010), columnas(60, 860, 1030, 1200)
    for y0, y1 in ((70, 340), (360, 640), (660, 920), (940, 1200)):
        columnas(945, 1745, y0, y1)
    a[380:620, 1180:1500] = 120 + 70 * cv2.GaussianBlur(r.random((240, 320)).astype(np.float32), (0, 0), 14)
    a[70:330, 1660:1730] = 60
    a = cv2.GaussianBlur(np.clip(a, 0, 255), (0, 0), 1.0) * (1 + .05 * (cv2.resize(r.random((40, 58)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) - .5))
    a[:, 898:902] *= .86
    o = os.path.abspath('../../cache/papel.png')
    cv2.imwrite(o, np.clip(a[..., None] * (.80, .93, 1.0), 0, 255).astype(np.uint8))
    return o


def periodico():
    n, m = 121, 81
    s, t = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m))
    V = hoja(s, t).reshape(-1, 3)
    g = np.arange(n * m).reshape(m, n)
    F = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4).tolist()
    o = nueva('papel', bl(V), F)
    T = np.c_[(s.ravel() + 1) / 2, t.ravel()]
    con_uv(o, [[(i, i) for i in f] for f in F], T)
    ma = m_foto('papel', papel(), (1, 1, 1), rug=.85, brillo=.12)
    K.pon(o, ma, 6)


def lampara():
    t = np.linspace(0, 2 * np.pi, 65)[:-1]
    pe = [(.012, .150), (.020, .146), (.026, .118), (.040, .098), (.086, .058), (.122, .020), (.126, .014), (.120, .016), (.084, .052), (.044, .092), (.018, .096)]
    V = np.concatenate([np.c_[a * np.cos(t), np.full(64, b), a * np.sin(t)] for a, b in pe]) + LUZ
    F = [[i * 64 + j, i * 64 + (j + 1) % 64, (i + 1) * 64 + (j + 1) % 64, (i + 1) * 64 + j] for i in range(len(pe) - 1) for j in range(64)]
    o = nueva('pantalla', bl(V), F)
    q = np.repeat(np.arange(len(pe)), 64)
    K.colorea(o, np.where((q > 5)[:, None], (.86, .82, .70), (.030, .075, .062)))
    K.pon(o, K.material('esmalte', rug=.25, atributo='tono', brillo=.6), 5, 0)
    V, F = K.tubo([LUZ + (0, .15, 0), LUZ + (.002, .6, 0), LUZ + (0, 1.2, 0)], .0035, 8)
    K.pon(nueva('cable', bl(V), F), K.material('cable', (.05, .035, .03), .7), 5)
    a, b = np.meshgrid(np.linspace(0, np.pi, 22), np.arange(32) / 32 * 2 * np.pi, indexing='ij')
    R = .030 * (1 - .28 * np.clip(np.cos(a), 0, 1) ** 2)
    V = LUZ + np.stack([R * np.sin(a) * np.cos(b), .036 * np.cos(a) + .010, R * np.sin(a) * np.sin(b)], -1).reshape(-1, 3)
    m = bpy.data.materials.new('bombilla')
    m.use_nodes = True
    e = m.node_tree.nodes['Principled BSDF'].inputs
    e['Emission Color'].default_value, e['Emission Strength'].default_value = (1.0, .74, .40, 1), 26
    ob = nueva('bombilla', bl(V), [[i * 32 + j, i * 32 + (j + 1) % 32, (i + 1) * 32 + (j + 1) % 32, (i + 1) * 32 + j] for i in range(21) for j in range(32)])
    K.pon(ob, m, 7)
    ob.visible_shadow = False
    l = bpy.data.lights.new('b', 'POINT')
    l.energy, l.color, l.shadow_soft_size = 17, (1.0, .70, .38), .028
    o = bpy.data.objects.new('b', l)
    o.location = bl(LUZ[None])[0]
    bpy.context.scene.collection.objects.link(o)


def cuarto():
    """la mesa baja, dos cuencos de té, los paneles de papel y un pilar"""
    mad = K.material('mesa', (.135, .062, .032), .32, brillo=.55, relieve=((34, .0010), (9, .0020)), tinte=.45)
    par_ = [K.caja((0, MESA - .018, .02), (1.9, .036, .95)), K.caja((0, MESA - .085, .42), (1.8, .075, .03))]
    V, F = K.une(par_)
    K.pon(nueva('mesa', bl(V), F), mad, 20)
    barro = K.material('barro', (.16, .19, .17), .28, brillo=.7, relieve=((60, .0012),), tinte=.35)
    for x, z in ((.415, .16), (-.62, -.05)):
        V, F = torno([(.0, .0), (.026, .0), (.028, .010), (.040, .030), (.045, .062), (.045, .078), (.041, .078), (.040, .060), (.0, .058)], 48)
        K.pon(nueva('cuenco', bl(np.asarray(V) + (x, MESA, z)), F), barro, 19, 1)
        V, F = torno([(.0, .066), (.040, .066)], 48)
        K.pon(nueva('te', bl(np.asarray(V) + (x, MESA, z)), F), K.material('te', (.10, .085, .015), .08, brillo=.9), 19)
    mar = K.material('marco', (.10, .055, .030), .6, brillo=.25, relieve=((30, .002),), tinte=.4)
    pa = K.material('shoji', (.62, .57, .45), .95, brillo=.05, relieve=((300, .0006),), tinte=.06)
    z = -1.55
    V, F = K.caja((-.2, .9, z - .02), (3.6, 2.4, .01))
    K.pon(nueva('shoji', bl(V), F), pa, 22)
    li = [K.caja((-2.0 + .46 * k, .9, z), (.050 if k % 2 == 0 else .016, 2.4, .035)) for k in range(5)] + [K.caja((-2.0 + .23 + .46 * k, .9, z), (.014, 2.4, .03)) for k in range(4)]
    li += [K.caja((-.9, .02 + .235 * k, z), (2.2, .014, .03)) for k in range(9)] + [K.caja((.0, .10, z + .01), (4, .10, .05))]
    V, F = K.une(li)
    K.pon(nueva('liston', bl(V), F), mar, 21)
    V, F = K.une([K.caja((.13, .9, z + .05), (.115, 2.6, .12))])
    K.pon(nueva('pilar', bl(V), F), mar, 21)
    V, F = K.caja((1.35, .9, z + .02), (2.3, 2.4, .02))                                   # la pared de barro, a la derecha
    K.pon(nueva('pared', bl(V), F), K.material('pared', (.23, .17, .105), .95, brillo=.05, relieve=((160, .003), (14, .006)), tinte=.25), 23)


def lentes(c):
    e = ojo_ref(c)
    P = lambda q: en_cabeza(c, np.asarray(q))
    t = np.linspace(0, 2 * np.pi, 41)
    par_ = []
    for s in (-1, 1):
        ce = np.array((s * (e[0] + .002), -.004, .030))
        ar = np.c_[.0205 * np.cos(t), .0185 * np.sin(t), -.004 * np.cos(t) * s] + ce
        par_.append(K.tubo(P(ar), .0011, 8, False))
        par_.append(K.tubo(P([ce + (.0205 * s, .003, -.004), ce + (.036 * s, .006, -.030), ce + (.044 * s, .006, -.095)]), .0010, 6))
    par_.append(K.tubo(P([(-.0125, -.001, .030), (-.004, .003, .034), (.004, .003, .034), (.0125, -.001, .030)]), .0011, 8))
    V, F = K.une(par_)
    K.pon(nueva('lentes', bl(V), F), K.material('lentes', (.10, .08, .06), .3, brillo=.7, metal=.7), 4)


def viste_c(c, q, mira):
    s = QUIEN[q]
    ta = f'../../cache/casa_{q}.npz'
    e = ojo_ref(c)
    malla = cara(c, zona=lambda V: ((V[:, 1] > c.cab['neck01'][1] - .09) & (np.abs(V[:, 0]) < .09)) | (peso(c, [b for b in c.orden if b.startswith(('wrist', 'finger', 'metacarpal'))]) > .3), arruga=arrugas(c, q, s['edad'], seed=5) if s['edad'] else None, **s['piel'])
    boca(c)
    ojo(c, mira, s['iris'], 0)
    col = s['vello'][2]
    if q == 'abuelo':
        K.pelo('canas', c, malla, lambda v: cuero(c)(v), 1.5e6, .017, lambda v: np.c_[np.sign(v[:, 0]) * .25, .15 + 0 * v[:, 0], -.9 + 0 * v[:, 0]], .00011, col, 1, .25)
        cejas(c, malla, (.15, .14, .13), grueso=.0032, dens=1.5e6, largo=.0095)
        lentes(c)
    else:
        # media melena por detrás de la oreja, y flequillo recto
        melena(c, malla, [ta], col, largo=.150, n=13000, viento=(-.10, 0, .05), rizo=0, seed=2, grueso=.00034, vol=.012, m=20, sin_flequillo=True)
        fl = lambda v: cuero(c)(v) * (v[:, 2] > ojo_ref(c)[2] - .062) * (np.abs(v[:, 0]) < .070)
        K.pelo('flequillo', c, malla, fl, 3.2e6, .046, lambda v: np.c_[v[:, 0] * 2.0, np.full(len(v), -.75), np.full(len(v), .62)], .00022, col, 6, .10)
        K.pelo('patillas', c, malla, lambda v: cuero(c)(v) * (v[:, 2] > ojo_ref(c)[2] - .105), 2.0e6, .030, lambda v: np.c_[np.sign(v[:, 0]) * .2, np.full(len(v), -.8), np.full(len(v), -.55)], .00020, col, 7, .12)
        cejas(c, malla, col, grueso=.0022, dens=1.4e6, largo=.0060)
    P, F, R = lee_tela(ta)
    P = alisa_borde(P, F, 20)
    cu = c.cab['neck01'][1]
    ho = .5 * (c.punto('upperarm01.L') + c.punto('upperarm01.R'))
    G = c.Rg['spine02']
    k = 1.0 if q == 'abuelo' else .72
    base = np.array((.030, .042, .082)) if q == 'abuelo' else np.array((.40, .050, .035))
    co = np.tile(base, (len(P), 1))
    if q == 'abuelo':                                                          # rayas finas, casi negras sobre índigo
        co = co * (1 + 1.1 * (np.sin(R[:, 0] * 330) > .62) * (np.abs(R[:, 0]) < .19) + 1.1 * (np.sin(R[:, 1] * 330) > .62) * (np.abs(R[:, 0]) >= .19))[:, None]
    else:
        co = co * (1 + .9 * (np.sin(R[:, 0] * 190) > .80) * (np.abs(R[:, 0]) < .13))[:, None]
    q_ = (P - ho) @ G
    dentro = (q_[:, 2] > 0) & (np.abs(q_[:, 0]) < k * .058 * np.clip((q_[:, 1] + .17 * k) / (.17 * k), 0, 2) ** .8) & (q_[:, 1] > -.17 * k)
    dentro &= np.abs(R[:, 0]) < .165 * k
    co[dentro] = (.62, .58, .50) if q == 'abuelo' else (.50, .46, .38)
    o = nueva('hanten', bl(P), F)
    K.colorea(o, np.clip(co, 0, 1))
    o.modifiers.new('g', 'SOLIDIFY').thickness = .007
    K.pon(o, K.material('hanten', rug=.95, atributo='tono', brillo=.06, relieve=((420, .0010), (60, .0030)), tinte=.16, pelusa=.25), 2, 1)
    # el cuello: una banda que baja por los dos lados
    tr = np.abs(R[:, 0]) < .165 * k
    Ft = [f for f in F if all(tr[i] for i in f)]
    for sg in (1, -1):
        q2 = suaviza([(sg * a * k, b * k, 0) for a, b in ((.078, .055), (.070, -.02), (.050, -.10), (.034, -.20), (.028, -.30))], 14)
        A, N_ = sobre(P, Ft, [ho + G @ np.array((x, y, 0)) for x, y, _ in q2], G @ np.array((0, 0, -1.0)), .6)
        if len(A) < 12:
            continue
        ke = np.ones(9) / 9
        lis = lambda M: np.stack([np.convolve(np.r_[[M[0, i]] * 4, M[:, i], [M[-1, i]] * 4], ke, 'valid') for i in range(3)], 1)
        V, Q = ribete(lis(A) + lis(N_) * .002, lis(N_), .046 * k, .012 * k)
        K.pon(nueva('solapa', bl(V), Q), K.material('solapa' + q, (.012, .012, .016) if q == 'abuelo' else (.045, .035, .045), .9, brillo=.1, relieve=((300, .0012),), tinte=.15), 2, 1)
    return P, F


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.20, .24, .40, 1), .05
    cs = {q: figura(q)[0] for q in ('abuelo', 'nina')}
    ojos_ = lambda q: en_cabeza(cs[q], (0, 0, .03))
    viste_c(cs['abuelo'], 'abuelo', ojos_('nina'))
    viste_c(cs['nina'], 'nina', hoja(-.40, .66))
    periodico(), lampara(), cuarto()
    area((-1.9, 1.3, 1.3), (-.4, .5, 0), 1.0, 5.0, (.45, .58, 1.0))                       # lo que entra de la calle: poco y azul
    area((-.16, .47, .16), (-.52, .56, .2), .35, 1.3, (1.0, .82, .58))                          # y la claridad del papel, en la cara de la niña
    cam = dict(CAM)
    for q in cs:
        if q in sys.argv[6:]:
            h, e = cs[q].punto('head') + (0, .04, 0), np.array(CAM['ojo'])
            cam = dict(ojo=h + (e - h) * .5, mira=h, foco=110)
    camara(**cam, W=W, H=H)
    pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        cose_(sys.argv[2])
    else:
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
