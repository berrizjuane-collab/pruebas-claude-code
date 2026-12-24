"""escenario.py — Mahakala, el chorten del Barun y el hombre solo de 1981.

    python3 escenario.py mahakala|barun|solo ../../salida/x.exr W H muestras

Mahakala, con respeto: solo los atributos que cuenta la web (piel azul oscura, aureola de llamas, ornamentos de oro, corona de cráneos), más el tercer ojo de la
iconografía tibetana. No copia ninguna thangka ni ninguna estatua. En el video no se le ve nunca entero.
"""
from expedicion import *

FURIA = gesto(**par('InnerBrowUp', 0), **{k: v for k, v in dict(LeftUpperLidOpen=1.0, RightUpperLidOpen=1.0, LeftLowerLidUp=.0, RightLowerLidUp=.0, NoseWrinkler=1.0, NasolabialDeepener=.8, UpperLipUp=.75, JawDrop=.95,
                                                                               LeftBrowDown=.45, RightBrowDown=.45, lowerLipDown=.5, UpperLipStretched=.4).items() if k in musculos()})
MA = F_ + 'universal-male-young-maxmuscle-maxweight'
QUIEN['mahakala'] = dict(formas={F_ + 'caucasian-male-young': .2, F_ + 'asian-male-old': .8, MA: 1.0, 'head/head-round': .7, 'head/head-fat-incr': .5, 'nose/nose-flaring-incr': 1.0, 'nose/nose-scale-horiz-incr': .7, 'nose/nose-volume-incr': .4,
                                 'eyebrows/eyebrows-trans-forward': .9, 'eyebrows/eyebrows-angle-down': .8, 'chin/chin-width-incr': .6, 'eyes/r-eye-scale-incr': .9, 'eyes/l-eye-scale-incr': .9, 'mouth/mouth-scale-horiz-incr': .7},
                         gesto=FURIA, piel=dict(foto='middleage_lightskinned_male_diffuse.png', tinte=(.040, .150, .78), sangre=.0, sombra=0, relieve=.0022), vello=(0, .004, (.55, .16, .02)), iris=(.55, .30, .04),
                         anorak=(.03, .05, .15), pantalon=(.1, .1, .1), gorro=(.1, .1, .1), guante=(.03, .05, .15))


def p_maha(c):
    p = {'neck01': [('g', X, 4)], 'neck02': [('g', X, 3)], 'head': [('g', X, 4), ('g', Z, 2)]}
    p.update(QUIEN['mahakala']['gesto'])
    c.posa(p)
    r = np.array((0, .70, 0)) - c.punto('head')
    c.posa(p, 1.0, r)
    return p, r


def craneo(ce, R, t, m, m2):
    """un cráneo pequeño, tallado: función radial, con órbitas, nariz, pómulos y dientes"""
    a, e = np.meshgrid(np.linspace(-np.pi, np.pi, 181)[:-1], np.linspace(-1.35, 1.50, 130))
    g = lambda a0, e0, sa, se: np.exp(-((np.angle(np.exp(1j * (a - a0))) / sa) ** 2 + ((e - e0) / se) ** 2))
    fr = np.clip(np.cos(a), 0, 1)
    r = 1.0 + .10 * ss(-.2, .8, e) - .06 * ss(-.25, -.9, e) * (1 - .5 * fr) + .06 * np.clip(-np.cos(a), 0, 1)
    r -= .34 * ss(-.25, -.60, e) * (1 - fr ** .35)                            # la mandíbula, solo por delante
    for s in (-1, 1):
        r -= .46 * np.minimum(1, 1.5 * g(.44 * s, -.02, .25, .22) ** 1.6)
        r += .10 * g(.80 * s, -.26, .16, .09) - .07 * g(.95 * s, .10, .14, .2)
    r += .08 * g(0, .26, .6, .07) - .34 * np.minimum(1, 1.6 * g(0, -.33, .075, .13))
    di = ss(-.50, -.56, e) * ss(-.92, -.86, e) * ss(.62, .50, np.abs(a))
    r += .035 * di + di * (-.05 * np.exp(-((np.mod(a * 8.5, 1) - .5) / .11) ** 2) - .09 * np.exp(-((e + .705) / .018) ** 2))
    P = np.stack([.86 * np.cos(e) * np.sin(a), .98 * np.sin(e), 1.02 * np.cos(e) * np.cos(a)], -1) * r[..., None]
    P = P.reshape(-1, 3) * t @ np.asarray(R).T + ce
    o = nueva('craneo', bl(P), rejilla(130, 180, True))
    h = np.clip((1.0 - r.ravel()) * 3.2, 0, 1)
    K.colorea(o, np.array((.70, .58, .40)) * (1 - .93 * h[:, None]) + np.array((.03, .015, .01)) * h[:, None])
    return K.pon(o, m, 5)


def oro():
    return K.material('oro', (.83, .50, .13), .30, metal=1.0, relieve=((90, .0016), (420, .0004)), tinte=.12)


def joya(ce, R, t, color, m, forma=(1, 1.25, .55)):
    """cabujón engastado en oro"""
    a, e = np.meshgrid(np.linspace(-np.pi, np.pi, 37)[:-1], np.linspace(-1.5, 1.5, 20))
    P = np.stack([np.cos(e) * np.cos(a), np.sin(e), np.cos(e) * np.sin(a)], -1).reshape(-1, 3)[:, [0, 1, 2]] * forma * t
    K.pon(nueva('joya', bl(P @ R.T + ce), rejilla(20, 36, True)), K.material('joya%.3f' % color[0], color, .12, brillo=1.0, sss=.1), 7)
    q = np.linspace(0, 2 * np.pi, 41)
    an = np.c_[forma[0] * np.cos(q), forma[1] * np.sin(q), 0 * q] * t * 1.12
    V, F = K.une([K.tubo(an @ R.T + ce, t * .20, 8, False)] + [K.tubo((np.array([(1.38 * forma[0] * np.cos(x), 1.38 * forma[1] * np.sin(x), -.05), (1.38 * forma[0] * np.cos(x), 1.38 * forma[1] * np.sin(x), .10)]) * t) @ R.T + ce, t * .15, 7) for x in np.linspace(0, 2 * np.pi, 19)[:-1]])
    K.pon(nueva('engaste', bl(V), F), m, 7)


def base_de(n):
    n = n / np.linalg.norm(n)
    x = np.cross((0, 1, 0), n)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(n, x), n], 1)


def m_mahakala():
    cielo_((.05, .07, .18), .25)
    c = Cuerpo(QUIEN['mahakala']['formas'])
    c.nombre = 'mahakala'
    p_maha(c)
    s = QUIEN['mahakala']
    malla = cara(c, zona=lambda V: V[:, 1] > .30, arruga=arrugas(c, 'mahakala', 1.6, seed=4), **s['piel'])
    boca(c)
    ojo(c, None, s['iris'], -.02)
    e = ojo_ref(c)
    H = c.Rg['head']
    # el tercer ojo, vertical, en la frente
    ce = en_cabeza(c, (0, .058, -.004 + .012))
    sup = malla_cabeza(c, np.array([[0.0]]), np.array([[.20]]), 0.0)[0]
    ce = sup - H @ Z * .010
    n = H @ np.array((0, .12, 1.0))
    B = base_de(n)
    a, b = np.meshgrid(np.linspace(0, np.pi, 40), np.arange(56) / 56 * 2 * np.pi, indexing='ij')
    P = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1).reshape(-1, 3)
    o = nueva('ojo3', bl(P * .0135 @ B.T + ce), rejilla(40, 56, True))
    q = a.ravel()[:, None]
    C = np.array((.55, .46, .40)) + (np.array((.55, .28, .03)) - np.array((.55, .46, .40))) * ss(.52, .47, q)
    C = C * (1 - .97 * ss(.24, .20, q)) * (1 - .6 * ss(.42, .47, q) * ss(.54, .5, q))
    K.colorea(o, C)
    ma = K.material('ojo3', rug=.3, atributo='tono', brillo=.5)
    ma.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = .6
    K.pon(o, ma, 1)
    pi = K.material('parpado', (.012, .020, .085), .45, sss=.1, brillo=.4, relieve=((900, .0004), (240, .0009)), tinte=.15)
    t = np.linspace(0, 1, 30)
    for sg in (-1, 1):
        L = np.c_[sg * .0098 * np.sin(np.pi * t) ** .8, .0205 * (2 * t - 1), .0085 + .0045 * np.sin(np.pi * t)]
        V, F = K.tubo(L @ B.T + ce, .0042 + .0022 * np.sin(np.pi * t), 12)
        K.pon(nueva('parpado', bl(V), F), pi, 1)
    # cejas, bigote y barba: llamas de oro
    fuego = K.material('fuego', (.86, .30, .035), .55, brillo=.4, sss=.2, relieve=((300, .0008),), tinte=.35)
    r = np.random.default_rng(8)
    def llama(p0, d0, up, L, g):
        t = np.linspace(0, 1, 18)[:, None]
        la = np.cross(d0, up)
        q = p0 + d0 * L * t + up * L * .55 * t ** 2 + la * L * .26 * np.sin(6.5 * t + r.random() * 6) * t ** .8
        return K.tubo(q, g * (1 - t[:, 0]) ** .8 * (.55 + .9 * np.sin(np.pi * np.clip(t[:, 0] * 1.5, 0, 1))) + .0004, 8)
    par_ = []
    for sg in (-1, 1):
        for x in np.linspace(.10, .74, 11):
            p0 = malla_cabeza(c, np.array([[sg * x]]), np.array([[.035 + .30 * (x - .1) - .24 * (x - .1) ** 2]]), .001)[0]
            par_.append(llama(p0, H @ np.array((sg * (.55 + .5 * x), .35 + .4 * x, .75)), H @ Y, r.uniform(.020, .032), .0036))
        for x in np.linspace(.07, .50, 9):
            p0 = malla_cabeza(c, np.array([[sg * x]]), np.array([[-.735 - .22 * x ** 2]]), .001)[0]
            par_.append(llama(p0, H @ np.array((sg * (1.0 + x), -.15, .55)), H @ Y, r.uniform(.024, .038), .0050))
        for x in np.linspace(.05, .85, 12):
            p0 = malla_cabeza(c, np.array([[sg * x]]), np.array([[-1.20 + .20 * x ** 1.5]]), .001)[0]
            par_.append(llama(p0, H @ np.array((sg * .5 * x, -.75, .65)), H @ np.array((sg * .5, .8, .2)), r.uniform(.024, .040), .0036))
    V, F = K.une(par_)
    K.pon(nueva('llamas', bl(V), F), fuego, 5)
    # los colmillos
    di = K.material('colmillo', (.74, .66, .50), .3, sss=.2, brillo=.5)
    for sg in (-1, 1):
        w0 = .5 * (c.punto('oris03.L' if sg > 0 else 'oris03.R') + c.punto('oris03.L' if sg > 0 else 'oris03.R')) if 'oris03.L' in c.cab else en_cabeza(c, (sg * .016, -.062, -.010))
        w0 = en_cabeza(c, (sg * .0190, -.0560, .0040))
        t = np.linspace(0, 1, 12)[:, None]
        V, F = K.tubo(w0 + H @ np.array((sg * .003, -.020, .003)) * t + H @ Z * .003 * np.sin(np.pi * t), .0048 * (1 - t[:, 0]) ** .6 + .0004, 10)
        K.pon(nueva('colmillo', bl(V), F), di, 5)
    # la corona: aro de oro, cinco cráneos, pétalos y piedras
    m = oro()
    az = np.linspace(-np.pi, np.pi, 145)
    for h, g in ((.385, .0062), (.490, .0048)):
        q = malla_cabeza(c, az, np.full(145, h) - .10 * (1 - np.cos(az)) / 2, .012)
        K.pon(nueva('aro', *(lambda w: (bl(w[0]), w[1]))(K.tubo(q, g, 10, False))), m, 7)
    a2 = np.linspace(-np.pi, np.pi, 73)[:-1]
    q = np.concatenate([malla_cabeza(c, a2, np.full(72, .385 + d) - .10 * (1 - np.cos(a2)) / 2, .010) for d in (0, .035, .07, .105)])
    K.pon(nueva('banda', bl(q), rejilla(4, 72, True)), m, 7)
    hue = K.material('hueso', rug=.55, atributo='tono', brillo=.35, sss=.1, relieve=((500, .0006), (120, .0010)), tinte=.15)
    rojo, turq = (.42, .012, .010), (.02, .30, .30)
    for k, x in enumerate(np.radians((-76, -38, 0, 38, 76))):
        base = malla_cabeza(c, np.array([[x]]), np.array([[.52 - .05 * (1 - np.cos(x))]]), .020)[0]
        n = H @ np.array((np.sin(x), .10, np.cos(x)))
        B = base_de(n)
        t_ = .0300 if k == 2 else .0265
        ck = base + H @ Y * (t_ * 1.10) + B @ np.array((0, 0, -.004))
        craneo(ck, B, t_, hue, None)
        # el florón que lo corona
        for j, (dx, dy, L) in enumerate(((0, 1.05, .034), (.55, .95, .024), (-.55, .95, .024))):
            t = np.linspace(0, 1, 14)[:, None]
            p0 = ck + B @ np.array((dx * t_, dy * t_, -.3 * t_))
            V, F = K.tubo(p0 + B @ np.array((dx * .4, 1, 0)) * L * t + B @ np.array((0, 0, 1)) * .006 * np.sin(np.pi * t), .0058 * np.sin(np.pi * np.clip(.18 + .82 * t[:, 0], 0, 1)) + .0006, 10)
            K.pon(nueva('floron', bl(V), F), m, 7)
        joya(ck + B @ np.array((0, 1.30 * t_, .012)), B, .0060, rojo if k % 2 == 0 else turq, m)
        xj = x + np.radians(19)
        if k < 4:
            nj = H @ np.array((np.sin(xj), .08, np.cos(xj)))
            joya(malla_cabeza(c, np.array([[xj]]), np.array([[.435 - .05 * (1 - np.cos(xj))]]), .016)[0], base_de(nj), .0072, turq if k % 2 == 0 else rojo, m)
    joya(malla_cabeza(c, np.array([[0.0]]), np.array([[.435]]), .017)[0], base_de(H @ np.array((0, .08, 1))), .0090, rojo, m)
    # pendientes y collar
    for sg in (-1, 1):
        w0 = en_cabeza(c, (sg * .088, -.052, -.082))
        t = np.linspace(0, 2 * np.pi, 41)
        K.pon(nueva('aro', *(lambda w: (bl(w[0]), w[1]))(K.tubo(w0 + np.c_[.020 * np.sin(t), -.026 + .026 * np.cos(t), 0 * t] @ rot((0, 1, 0), 38 * sg).T, .0052, 10, False))), m, 7)
        joya(w0 + (0, -.060, .004), base_de(np.array((sg * .5, 0, 1.0))), .0085, turq, m)
    # el pelo, hacia arriba y ardiendo
    par_ = []
    for k in range(230):
        x, h = r.uniform(-2.6, 2.6), r.uniform(.62, 1.45)
        p0 = malla_cabeza(c, np.array([[x]]), np.array([[h]]), .002)[0]
        d = H @ np.array((np.sin(x) * np.cos(h) * 1.2, 1.0, np.cos(x) * np.cos(h) * .5 - .35)) + r.normal(0, .10, 3)
        par_.append(llama(p0, d / np.linalg.norm(d), H @ np.array((np.sin(x) * .3, .7, -.1)), r.uniform(.07, .15), .0088))
    V, F = K.une(par_)
    K.pon(nueva('pelo', bl(V), F), fuego, 5)
    # la luz: las llamas detrás y a los lados, y un resplandor de lámpara desde abajo
    area((0.30, 1.25, -.55), (0, .72, 0), .5, 20.0, (1.0, .42, .12))
    area((-.75, .75, -.25), (0, .72, 0), .5, 17.0, (1.0, .36, .10))
    area((.80, .70, -.10), (0, .72, 0), .5, 15.0, (1.0, .46, .16))
    area((-.25, .25, .95), (0, .74, 0), .35, 2.2, (1.0, .70, .42))
    area((-.45, 1.45, 1.3), (0, .75, 0), .8, 17.0, (.42, .60, 1.0))
    return dict(O=c.punto('head') + (0, .06, 0))


# ------------------------------------------------------------------ el Barun
def lathe(perfil, m, idx, ce=(0, 0, 0), n=72, ruido=.0, sem=1):
    """perfil: [(radio, alto)…]"""
    p = np.asarray(perfil, float)
    r = np.random.default_rng(sem)
    G, f = r.normal(size=(6, 3)) * 5, r.random(6) * 6
    a = np.arange(n) / n * 2 * np.pi
    P = np.concatenate([np.c_[R_ * np.cos(a), np.full(n, y), R_ * np.sin(a)] for R_, y in p])
    P = P * (1 + ruido * np.sin(P @ G.T + f).sum(1)[:, None] * (1, .3, 1)) + ce
    return K.pon(nueva('torno', bl(P), rejilla(len(p), n, True)), m, idx, 1)


def bloque(x0, x1, y0, y1, z0, z1, m, idx, sem=1, ru=.012):
    """un cuerpo de mampostería encalada: caja subdividida con las aristas comidas"""
    r = np.random.default_rng(sem)
    n = 26
    P, F = [], []
    for eje in range(3):
        for sg in (0, 1):
            u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n), indexing='ij')
            q = np.zeros((n, n, 3))
            o = [k for k in range(3) if k != eje]
            q[..., eje], q[..., o[0]], q[..., o[1]] = sg, u, v
            f = rejilla(n, n)
            f = [[i + len(P) * n * n for i in g] for g in f]
            F += f
            P.append(q.reshape(-1, 3))
    P = np.concatenate(P) * (x1 - x0, y1 - y0, z1 - z0) + (x0, y0, z0)
    ce = np.array((x0 + x1, y0 + y1, z0 + z1)) / 2
    G, f = r.normal(size=(9, 3)) * 7, r.random(9) * 6
    h = np.sin(P @ G.T + f).sum(1) / 3
    d = np.abs(P - ce) / (np.array((x1 - x0, y1 - y0, z1 - z0)) / 2)
    ar = np.sort(d, 1)[:, 1]
    P = P + (P - ce) / np.linalg.norm(P - ce, axis=1, keepdims=True) * (ru * h - .030 * ss(.90, 1.0, ar))[:, None]
    return K.pon(nueva('bloque', bl(P), F), m, idx)


def m_barun():
    cielo_((.30, .42, .62), .75)
    r = np.random.default_rng(2)
    cal = K.material('cal', (.70, .66, .58), .9, brillo=.1, relieve=((60, .010), (260, .003), (14, .02)), tinte=.30)
    tierra = K.material('ocre', (.42, .16, .055), .85, brillo=.1, relieve=((80, .008),), tinte=.35)
    m = oro()
    # chorten: gradas, cuerpo, cúpula, harmika, trece anillos y la sombrilla con la luna y el sol
    bloque(-.95, .95, -.10, .30, -.95, .95, cal, 5, 1)
    bloque(-.76, .76, .28, .56, -.76, .76, cal, 5, 2)
    bloque(-.60, .60, .54, .80, -.60, .60, cal, 5, 3)
    bloque(-.68, .68, .79, .87, -.68, .68, tierra, 5, 4, .006)
    lathe([(.50, .86), (.54, .92), (.60, 1.02), (.645, 1.16), (.655, 1.30), (.62, 1.42), (.53, 1.52), (.38, 1.58), (.05, 1.60)], cal, 5, ruido=.004)
    lathe([(.665, 1.235), (.672, 1.26), (.668, 1.295)], tierra, 5, ruido=.003)
    bloque(-.20, .20, 1.56, 1.76, -.20, .20, cal, 5, 6, .005)
    bloque(-.24, .24, 1.75, 1.79, -.24, .24, tierra, 5, 7, .003)
    pe = []
    for k in range(13):
        R0, y = .150 - .0088 * k, 1.80 + .050 * k
        pe += [(R0 * .86, y), (R0, y + .010), (R0, y + .034), (R0 * .84, y + .046)]
    lathe(pe, m, 7)
    lathe([(.02, 2.46), (.10, 2.47), (.125, 2.50), (.10, 2.535), (.02, 2.56)], m, 7)
    lathe([(.004, 2.55), (.032, 2.59), (.042, 2.63), (.030, 2.67), (.004, 2.72)], m, 7)
    # el nicho
    joya(np.array((0, 1.30, .655)), np.eye(3), .055, (.03, .05, .18), m, (1, 1.15, .4))
    # losas mani apoyadas
    pz = K.material('mani', (.17, .165, .17), .85, brillo=.2, relieve=((38, .010), (120, .004)), tinte=.4)
    for k in range(13):
        x, h, w = -2.3 + .27 * k + r.uniform(-.07, .07), r.uniform(.12, .30), r.uniform(.12, .22)
        if -.2 < x < .35:
            continue
        a, e = np.meshgrid(np.linspace(-np.pi, np.pi, 49)[:-1], np.linspace(-1.5, 1.5, 14))
        P = np.stack([w * np.sign(np.cos(e) * np.cos(a)) * np.abs(np.cos(e) * np.cos(a)) ** .6 * (1 + .16 * np.sin(3 * a + 5 * k) + .10 * np.sin(4 * e + k)), h * np.sign(np.sin(e)) * np.abs(np.sin(e)) ** .6, .035 * np.cos(e) * np.sin(a)], -1).reshape(-1, 3)
        P = P @ (rot((1, 0, 0), -16 + r.normal(0, 4)) @ rot((0, 0, 1), r.normal(0, 7)) @ rot((0, 1, 0), r.normal(0, 8))).T + (x, h * .72 - .06, 1.13 + r.uniform(-.04, .08))
        K.pon(nueva('mani', bl(P), rejilla(14, 48, True)), pz, 6, 1)
    # los piolets de la expedición, una mochila y la cuerda
    K.piolet((-.62, -.08, 1.42), (.10, .95, -.30), (.8, 0, .6))
    K.piolet((-.44, -.09, 1.46), (-.06, .95, -.32), (-.9, 0, .4))
    K.piolet((-.28, -.08, 1.40), (.13, .95, -.28), (.9, 0, .3))
    K.mochila(np.array((.62, .18, 1.32)), rot((0, 1, 0), 24) @ rot((1, 0, 0), -10))
    ca = CANAMO()
    t = np.linspace(0, 1, 40)
    for k in range(5):
        a = 2 * np.pi * t + k
        cuerda(np.c_[.10 + (.15 + .008 * k) * np.cos(a), .02 + .014 * k + .006 * np.sin(4 * a), 1.52 + (.10 + .006 * k) * np.sin(a)][::2], ca, .0060)
    # las banderas de oración: azul, blanco, rojo, verde y amarillo, en ese orden
    cols = ((.045, .11, .38), (.66, .63, .56), (.46, .035, .030), (.035, .20, .090), (.66, .40, .045))
    top = np.array((0, 2.52, 0))
    hilo = K.material('hilo', (.20, .17, .13), .9)
    for (fin, h, vi) in ((np.array((-3.6, 1.05, .9)), .34, .9), (np.array((3.9, 1.35, .5)), .38, 1.1), (np.array((2.9, .70, 2.4)), .30, .8), (np.array((-3.0, 1.6, -1.6)), .34, 1.0)):
        L = comba(top, fin, h, n=80)
        K.pon(nueva('hilo', *(lambda w: (bl(w[0]), w[1]))(K.tubo(L, .006, 6))), hilo, 5)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
        k, x = 0, .16
        while x < s[-1] - .3:
            w, al = .20, .25
            g = np.linspace(0, 1, 14)
            q = np.stack([np.interp(x + w * g, s, L[:, i]) for i in range(3)], 1)
            fase = r.random() * 6
            V = []
            for j, y in enumerate(np.linspace(0, 1, 16)):
                V.append(q + np.array((.30 * vi, 0, .16)) * (al * y * (.55 + .25 * np.sin(fase))) * y ** .4 + np.c_[0 * g, -al * y * (1 - .10 * y) * np.ones(14), .030 * y * np.sin(6 * g + 7 * y + fase)] + np.c_[.020 * y * np.sin(9 * g + 3 * y + fase), 0 * g, 0 * g])
            co = np.array(cols[k % 5]) * r.uniform(.72, 1.05)
            o = nueva('lungta', bl(np.concatenate(V)), rejilla(16, 14))
            o.modifiers.new('g', 'SOLIDIFY').thickness = .0015
            K.pon(o, K.material(f'tela{k % 5}', tuple(co), .85, brillo=.1, sss=.25, relieve=((700, .0006),), tinte=.25), 2)
            x, k = x + w + .05, k + 1
    # el brasero del enebro
    lathe([(.10, .0), (.15, .02), (.17, .10), (.15, .16), (.11, .17)], K.material('barro', (.10, .055, .035), .9, relieve=((90, .004),), tinte=.4), 6, (1.32, -.08, 1.35), ruido=.01)
    me = K.material('brasa', (1, .4, .1), .9)
    b = me.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (1.0, .28, .05, 1), 9.0
    lathe([(.005, .15), (.06, .165), (.10, .15)], me, 7, (1.32, -.08, 1.35), ruido=.05)
    # el prado: hierba corta y piedras
    rr = lambda f, s: cv2.resize(cv2.GaussianBlur(r.random((f, f)).astype(np.float32), (0, 0), s), (900, 700), interpolation=cv2.INTER_CUBIC) - .5
    zz, xx = np.meshgrid(np.linspace(3.2, -7.0, 700), np.linspace(-7.5, 7.5, 900), indexing='ij')
    yy = -.10 + 1.6 * rr(14, 1.2) + .5 * rr(60, 1.0) + .16 * rr(240, .8) + .10 * np.clip(-zz - 1.0, 0, 9) - .10 * np.clip(zz - 1.6, 0, 9)
    q = np.exp(-((xx / 1.9) ** 2 + ((zz - .3) / 1.9) ** 2) ** 2)
    yy = yy * (1 - .85 * q) - .085 * q
    ti = np.clip(.5 + 2.2 * rr(50, 1.2) + 1.4 * rr(220, .9), 0, 1)[..., None]
    o = nueva('prado', bl(np.stack([xx, yy, zz], -1).reshape(-1, 3)), rejilla(700, 900))
    K.colorea(o, (np.array((.060, .080, .030)) * (1 - ti) + np.array((.20, .165, .060)) * ti).reshape(-1, 3))
    K.pon(o, K.material('prado', rug=.95, atributo='tono', brillo=.05, relieve=((300, .010), (90, .025)), tinte=.35), 6)
    sol((-.70, -.42, -.50), 3.6, (1.0, .82, .58), 1.0)
    return dict(H=np.array((1.32, .12, 1.35)))


# ------------------------------------------------------------------ 1981
def m_solo():
    cielo_((.30, .42, .80), .55)
    c, p, r = figura('delante')
    viste_e(c, 'delante', cara_=False, cabeza='capucha', bolsillo=False, clase='pluma', nieve_=.1, tiro=-.02, color=(.52, .075, .030), pant=(.05, .055, .09), guante_=(.05, .05, .055))
    h = .5 * (c.punto('finger3-1.R') + c.punto('finger3-3.R'))
    piolet_hoy(h - np.array((.05, .96, -.10)) * .74, (.05, .96, -.10), (0, .1, 1))
    botas_hoy((.05, .05, .06))
    sol((-.55, -.35, -.35), 3.6, (1.0, .80, .56), .8)
    return {}


ESCENA['mahakala'] = ((), dict(ojo=(0, .70, 1.75), mira=(0, .785, 0), foco=84))
ESCENA['barun'] = ((), dict(ojo=(-1.3, .80, 6.6), mira=(.10, 1.18, 0), foco=43))
ESCENA['solo'] = ((), dict(ojo=(-3.6, 1.9, 2.0), mira=(.42, 1.55, 2.0), foco=44))
MONTA.update(mahakala=m_mahakala, barun=m_barun, solo=m_solo)

if __name__ == '__main__':
    monta_e(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), *sys.argv[6:7])
