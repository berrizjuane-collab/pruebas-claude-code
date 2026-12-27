"""suizos.py — 18 de mayo de 1956. Ernst Reiss y Fritz Luchsinger suben por el corredor, vistos desde lo alto: quien pinta ya está arriba y los ve venir.

Anorak de algodón, equipo de oxígeno de circuito abierto, piolet de madera y crampones de correas. Son interpretaciones, no retratos: los colores no
salen de fotografías. La web cuenta quiénes, por dónde y qué día.
Ejes del sitio: z = cuesta arriba, hacia quien mira; x = a la derecha del cuadro.
"""
from toma import *
from montanero import gorro3
from sitio import al_mundo, camara_suizos, hacia_el_sol, piso

_L = {}

PATADA = {'R': (24.0, 26.8, 29.55, 32.4, 35.2), 'L': (25.4, 28.2, 31.0, 33.7, 36.6)}                # los golpes de la música: bota, piolet, bota, piolet
CLAVA = (24.7, 26.1, 27.5, 28.95, 30.35, 31.75, 33.1, 34.5, 35.9)
PASO = .235                                                                              # lo que se gana, en planta, con cada patada

QUIEN['reiss'] = dict(formas={JM: .60, VM: .40, UM: 1.0, 'head/head-oval': .30, **rasgos(1.0)}, edad=.8, gesto=FRIO(**par('BrowDown', .30)), piel=dict(foto='middleage_lightskinned_male_diffuse2.png', tinte=(.84, .62, .50), sangre=1.2, relieve=.0013),
                      vello=(0, .003, (.09, .06, .04)), iris=(.06, .07, .08), arriba=(.060, .082, .125), abajo=(.090, .082, .078), gorro=(.33, .06, .04), guante=(.33, .205, .10), polaina=(.40, .36, .26), bombona=(.50, .36, .07))
QUIEN['luchsinger'] = dict(QUIEN['reiss'], formas={JM: .80, VM: .20, UM: 1.0, 'head/head-round': .25, **rasgos(.9)}, arriba=(.47, .335, .155), abajo=(.13, .125, .13), gorro=(.10, .16, .24), guante=(.24, .14, .07), polaina=(.26, .27, .24), bombona=(.16, .27, .34))


def subida(t, des):
    """cuántas patadas lleva dadas, con lo que tarda el cuerpo en venirse detrás"""
    t = t - des
    ks = sorted([(a, l) for l in 'LR' for a in PATADA[l]])
    return sum(s1(a + .02, a + .78, t) for a, _ in ks) - 4                                   # cero en la patada de 28,2


def trepa(t, des, z0, x0, mira, cansa=1.0):
    s = t - des
    q = subida(t, des)
    zc = z0 + PASO * q
    todos = sorted([(a, l) for l in 'LR' for a in PATADA[l]])
    pies = {}
    alza = 0
    for l, sg in (('L', 1), ('R', -1)):
        m = [k for k, (a, b) in enumerate(todos) if b == l]
        n = [k for k in m if todos[k][0] <= s]
        k = n[-1] if n else m[0] - 2
        sitio = lambda k: np.array((x0 + sg * (.135 + .02 * np.sin(k * 2.3)), 0, z0 + PASO * (k - 4) + .30))
        a, b = sitio(k), sitio(k + 2)
        sig = todos[k + 2][0] if k + 2 < len(todos) else 99
        u = np.clip((s - (sig - .62)) / .62, 0, 1)
        z = a[2] + (b[2] - a[2]) * s1(.0, .72, u) - .055 * np.exp(-((u - .80) / .11) ** 2) * (u < 1)       # carga hacia atrás y golpea
        x = a[0] + (b[0] - a[0]) * u + sg * .035 * np.sin(np.pi * u)
        al = .15 * np.sin(np.pi * np.clip(u / .95, 0, 1)) * (u < .98)
        alza = max(alza, float(np.sin(np.pi * u)))
        pies[l] = ((x, float(piso(x, z)) + al - .035, z), sg * 7, -12 + 30 * np.sin(np.pi * u) * (u < .8), (sg * .30, .35, 1.0))
    kc = [k for k, a in enumerate(CLAVA) if a <= s]
    k = kc[-1]
    zp = lambda k: z0 + PASO * (k - 3) + .62
    sig = CLAVA[k + 1] if k + 1 < len(CLAVA) else 99
    u = float(np.clip((s - (sig - .56)) / .56, 0, 1))
    zh = zp(k) + (zp(k + 1) - zp(k)) * s1(.0, .70, u)
    alto = .30 * np.sin(np.pi * np.clip(u / .93, 0, 1)) ** .8 if u < 1 else 0
    golpe = -.012 * np.exp(-((s - CLAVA[k]) / .06) ** 2)
    xp = x0 - .33
    cabeza = np.array((xp, float(piso(xp, zh)) + .46 + alto + golpe, zh))                      # la cruz del piolet, donde se apoya la mano
    r = resp = np.sin(2 * np.pi * t / 1.45 + des * 3)
    cad = np.array((x0 + .030 * np.sin(np.pi * q), float(piso(x0, zc)) + .885 - .035 * alza * cansa, zc + .045))
    zi = z0 + PASO * (np.floor(q + .15) + s1(.55, 1.0, (q + .15) % 1.0)) + .735
    mi = np.array((x0 + .24, float(piso(x0 + .24, zi)) + .060, zi))                          # la otra mano, en la nieve
    e = dict(cadera=cad, rumbo=-4 + 5 * np.sin(np.pi * q), inclina=23, ladea=2.2 * np.sin(np.pi * q), pecho=(17 + 1.6 * r, 3 * np.sin(np.pi * q), 0), hombros={'L': (5 + 2.4 * r, 16), 'R': (12 + 2.4 * r, 9)}, mira=mira(t, cad), pies=pies,
             manos={'R': (cabeza + (.0, .055, -.045), (.15, -.45, .88), (-.10, .90, .42), (-.95, -.15, -.35)), 'L': (mi, (-.10, .30, .95), (.05, .93, -.36), (.95, -.25, -.20))})
    e['piolet'] = cabeza
    return e


def lidera(t):
    """mira dónde va a poner el pie; dos veces busca la aguja"""
    ar = max(s1(29.0, 29.8, t) * (1 - s1(31.2, 31.9, t)), s1(32.95, 33.7, t))
    return trepa(t, 0.0, -1.62, .50, lambda t, c: c + np.array((-.05, .02, 1.0)) + np.array((-.55, 1.15, .75)) * ar)


def sigue(t):
    return trepa(t, .70, -6.35, -.35, lambda t, c: c + np.array((.12, .25, 1.0)) + np.array((.10, .75, .6)) * s1(30.6, 31.4, t), 1.4)


def bombonas(c, B, col):
    """dos botellas largas en su armazón de aluminio, a la espalda"""
    R = c.Rg['spine02']
    o = c.punto('spine02') + R @ np.array((0, -.03, 0))
    q = (B.P - o) @ R
    q = q[(np.abs(q[:, 0]) < .12) & (np.abs(q[:, 1]) < .20) & (q[:, 2] < 0)]
    z = np.quantile(q[:, 2], .06) - .012
    en = lambda *p: o + R @ np.array(p, float)
    al = K.material('aluminio', (.55, .56, .58), .35, metal=.8, brillo=.5)
    bo = K.material('botella', col, .40, metal=.15, brillo=.5, tinte=.12, relieve=((90, .0006),))
    for sg in (-1, 1):
        t = np.linspace(0, 1, 26)
        ra = .052 * np.where(t < .84, np.where(t > .05, 1, .7 + 6 * t), np.sqrt(np.clip(1 - ((t - .84) / .16) ** 2 * .90, 0, 1)))
        EQ.lazo(np.array([en(sg * .060, -.24 + .56 * k, z - .062) for k in t]), ra, bo, 4, 'botella', 28)
        EQ.lazo(np.array([en(sg * .060, .32, z - .062), en(sg * .060, .345, z - .062), en(sg * .060, .346, z - .062), en(sg * .060, .375, z - .062)]), [.014, .014, .022, .020], al, 5, 'grifo', 16)
        EQ.lazo(np.array([en(sg * .135, -.28, z), en(sg * .135, 0, z), en(sg * .125, .30, z)]), .010, al, 5, 'armazon', 12)
    for y in (-.20, .02, .24):
        EQ.lazo(np.array([en(-.135, y, z), en(0, y, z - .004), en(.132, y, z)]), .009, al, 5, 'armazon', 12)
        EQ.lazo(np.array([en(x, y + .03, z - .062 - .055 * np.cos(x / .125 * np.pi / 2) ** .4) for x in np.linspace(-.122, .122, 24)]), .008, K.material('correa', (.16, .10, .05), .7), 5, 'cincho', 8)
    for l, sg in (('L', 1), ('R', -1)):                                                  # correas de cuero, del armazón al hombro y bajo la axila
        ho = c.punto(f'upperarm01.{l}')
        P = suaviza(np.array([en(sg * .09, .24, z + .01), ho * .52 + c.punto('neck01') * .48 + (0, .05, 0), c.punto('spine01') + R @ np.array((sg * .100, -.02, .16)), c.punto('spine02') + R @ np.array((sg * .125, -.09, .15)), c.punto('spine03') + R @ np.array((sg * .165, -.05, .02)), en(sg * .13, -.20, z + .01)]), 12)
        P, N = B.pega(P, .006)
        P = EQ.alisa_curva(P, 4)
        EQ.cinta(P, N, .040, .006, K.material('correa2', (.20, .115, .055), .65, relieve=((150, .002),), tinte=.3), 6, 'tirante')
    return en(.02, .36, z - .03), R


class Suizos(Toma):
    nombre, t0, t1, paso = 'suizos', 26.8, 34.0, .1
    gente = [('reiss', lidera), ('luchsinger', sigue)]
    REVELA = dict(expo=1.10, sat=1.04)

    def claves(self):
        return [round(28.8 + .5 * i, 2) for i in range(11)]

    def cam(self, t):
        return camara_suizos(t)

    def prendas(self, k):
        c = self.figura(k).c
        cint = lambda V, s, es: np.where(es, .75 * ss(.485, .515, s), np.maximum(np.exp(-((V[:, 1] - .165) / .016) ** 2), .85 * ss(.618, .655, V[:, 1])))      # la cuerda en la cintura; el cuello y los puños, abrochados
        return [('_p', SA.patron(c, 'pantalon', paso=0, holgura=1.7, cinta=lambda V, s, es: np.maximum(CINTURA(V, s, es), .95 * ss(-.47, -.54, V[:, 1]))), dict(infla=1.4, suelto=.16, crece=.10, dobla=.20, calidad=5, toma=24, reposa=10)),      # la pernera, metida en la polaina: si no, a cada patada se queda atrás
                ('_a', SA.patron(c, 'chaqueta', paso=0, bajo=-.135, holgura=2.05, cinta=cint), dict(infla=2.0, suelto=.045, crece=.11, dobla=.22, masa=.30, calidad=5, toma=22, reposa=12))]

    def viste(self, k, f, t):
        c, q, e = f.c, QUIEN[f.quien], f.estado(t)
        i = self.i(t)
        VE.cabeza(c, f.quien, e['mira'])
        Pp, Fp, _, _ = prenda(self.ruta(k, '_p'), i, 'pantalon', algodon('pantalon', q['abajo']), q['abajo'], quita=lambda R, es: (R[:, 1] > .16) | (R[:, 1] < -.58), idx=3)
        P, F, R, es = prenda(self.ruta(k, '_a'), i, 'anorak', algodon('anorak', q['arriba']), q['arriba'], debajo=EQ.Bulto(Pp, Fp))
        B = EQ.Bulto(P, F)
        gorro3(c, f.quien, q['gorro'])
        EQ.capucha(c, q['arriba'], abre=1.10, baja=-.96, holgura=.030, pluma=.003)
        VE.cuello_(c, P, R, q['arriba'])
        gafas(c, 0.0)
        sale, R_ = bombonas(c, B, q['bombona'])
        h = c.punto('upperarm01.R') * .40 + c.punto('neck01') * .60
        e1 = c.Rg['spine01']
        q_ = [c.punto('spine01') + e1 @ np.array((-.03, .02, .20)), c.punto('spine02') + e1 @ np.array((-.10, .0, .215)), c.punto('spine03') + e1 @ np.array((-.20, -.02, .08)), c.punto('spine03') + e1 @ np.array((-.14, .02, -.14))]
        q_, _ = B.fuera(np.array(q_), .022)
        EQ.mascara_o2(c, (.075, .062, .055), tubo_a=q_, escarcha=.4)
        g = K.material('guante', q['guante'], .65, brillo=.3, relieve=((130, .002), (45, .004)), tinte=.25)
        for l in 'LR':
            manopla(c, l, g)
            K.bota(c, l)
            polaina(c, l, algodon('polaina', q['polaina'], None))
        # la cuerda, atada a la cintura con un as de guía
        ce, ej = .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R')), c.punto('spine03')
        u = va(ej - ce)
        h0 = np.median(((P - ce) @ u)[~es & (np.abs(R[:, 1] - .165) < .012)])
        cu = K.material('canamo', (.62, .54, .40), .85, brillo=.15, relieve=((420, .0012),), tinte=.2)
        for d in (-.010, .008):
            EQ.cincha(P[~es & (R[:, 1] > .02)], ce, ej, h0 + d, .013, cu, .010, 'canamo')
        d = va(c.Rg['spine05'] @ Z)
        fr = P[~es & (np.abs(R[:, 0]) < .03) & (np.abs(R[:, 1] - .165) < .03) & (R[:, 2] > 0)]
        f.nudo = fr.mean(0) + d * .028 + u * 0
        a = np.linspace(0, 2 * np.pi, 22)[:-1]
        EQ.lazo(f.nudo + np.outer(.020 * np.cos(a), u) + np.outer(.016 * np.sin(a), np.cross(u, d)), .0085, cu, 5, 'nudo', 8, True)
        # el piolet, con el mango hundido en la nieve
        p = e['piolet']
        K.piolet(p - (0, .875, 0) + np.array((0, 0, 0)), (.0, 1, .02), (-.35, 0, 1))

    def decorado(self, t, fs):
        a, b = fs[0], fs[1]
        r = np.random.default_rng(4)
        s = np.linspace(0, 1, 16)
        n0, n1 = a.nudo, b.nudo
        P = n0[None] * (1 - s[:, None]) + n1[None] * s[:, None]
        P[:, 0] += .16 * np.sin(s * np.pi * 2.0 + .4) * np.sin(np.pi * s)
        y = piso(P[:, 0], P[:, 2]) + .022
        cae = n0[1] + (n1[1] - n0[1]) * s - 1.15 * np.sin(np.pi * s) ** .55
        P[:, 1] = np.maximum(cae, y)
        P[0], P[-1] = n0, n1
        EQ.soga(P, .0062, (.62, .54, .40), 'cuerda', 6, 55, (.45, .36, .24))
        V, F = ladera(t)
        self.nieve(V, F)

    def nieve(self, V, F):
        K.pon(malla('nieve', V, F), K.material('nieve', (.80, .83, .88), .62, brillo=.25, sss=.10, relieve=((90, .0016), (30, .004))), 20)
        # la montaña de verdad, alrededor: no se ve, pero su sombra cae donde tiene que caer
        x, z = np.meshgrid(np.arange(-90, 91, 1.0), np.arange(-90, 91, 1.0), indexing='ij')
        import cumbre as CU
        q = al_mundo(np.stack([x, 0 * x, z], -1))
        y = CU.Suelo().altura(q[..., 0], q[..., 1]) - q[..., 2]
        i = np.arange(180 * 181).reshape(180, 181)[:, :-1].ravel()
        f = np.stack([i, i + 1, i + 182, i + 181], 1)
        f = f[(np.hypot(x, z).ravel()[f] > 11).all(1)]
        o = malla('monte', np.stack([x, y - .6, z], -1).reshape(-1, 3), f)
        o.visible_camera = o.visible_diffuse = o.visible_glossy = False

    def luces(self, t):
        sol(-hacia_el_sol(), 5.0, (1.0, .84, .62), 1.0)
        cielo((.26, .38, .68), .60)

    BASE = dict(ojo=(-1.05, 2.35, .95), mira=(.10, -.95, -2.05), lente=21)

    def base(self):
        """la nieve sola, con luz de estudio y un ojo más abierto: de aquí salen sus pinceladas"""
        vacia()
        self.nieve(*ladera(31.0))
        self.luces(0)
        camara(self.BASE['ojo'], self.BASE['mira'], self.BASE['lente'], W, H)
        HZ.pases(CA + 'suizos_nieve.exr', 24)

    def fondo_boceto(self):
        x, z = np.meshgrid(np.linspace(-4, 4, 40), np.linspace(-12, 3, 60), indexing='ij')
        i = np.arange(39 * 60).reshape(39, 60)[:, :-1].ravel()
        return [(np.stack([x, piso(x, z), z], -1).reshape(-1, 3).astype(np.float32), np.stack([i, i + 1, i + 61, i + 60], 1))]


def ladera(t, paso=.030):
    """la nieve del corredor, con su huella: los escalones que ya han dado"""
    if 'b' not in _L:
        x, z = np.meshgrid(np.arange(-5.0, 5.0, paso), np.arange(-13.0, 3.2, paso), indexing='ij')
        r = np.random.default_rng(6)
        f = lambda s: cv2.GaussianBlur(r.standard_normal(x.shape), (0, 0), s) * s * 3.2
        g = lambda a, b: cv2.GaussianBlur(r.standard_normal(x.shape), (0, 0), sigmaX=b, sigmaY=a) * (a * b) ** .5 * 3.2                       # sigmaX corre por z
        y = piso(x, z) + .055 * f(28) + .012 * f(7) + .020 * g(4, 22) + .0035 * f(1.6)
        _L['b'] = (x, z, y)
    x, z, y = _L['b']
    y = y.copy()
    todos = sorted([(a, l) for l in 'LR' for a in PATADA[l]])
    for des, z0, x0 in ((0.0, -1.62, .50), (.70, -6.35, -.35)):
        for k in range(-44, len(todos)):
            l = 'LR'[(k + 1) % 2] if k < 0 else todos[k][1]
            if k >= 0 and todos[k][0] > t - des:
                continue
            sg = 1 if l == 'L' else -1
            zz = z0 + PASO * (k - 4) + .30
            if zz < -13 or (x0 > 0 and zz < -5.2):                                       # más abajo, quien va detrás pisa la misma huella
                continue
            xx = x0 + sg * (.135 + .02 * np.sin(k * 2.3)) + (0 if x0 < 0 else -.85 * ss(-1.6, -5.2, zz))
            i0, j0 = int((xx + 5.0) / paso), int((zz + 13.0) / paso)
            sl = (slice(max(i0 - 9, 0), i0 + 10), slice(max(j0 - 13, 0), j0 + 14))
            dx, dz = x[sl] - xx, z[sl] - zz
            m = np.exp(-((dx / .085) ** 4 + ((dz + .03) / .17) ** 4))
            y[sl] = y[sl] * (1 - m) + (piso(xx, zz) - .045 + .22 * dz) * m + .028 * np.exp(-(((np.hypot(dx / .10, dz / .19)) - 1.25) / .22) ** 2) * (1 - m)
    n, m = x.shape
    i = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel()
    return np.stack([x, y, z], -1).reshape(-1, 3), np.stack([i, i + 1, i + m + 1, i + m], 1)


if __name__ == '__main__':
    Suizos().main()
