"""cumbre4.py — cuatro personas en la misma piedra, cada una en su año y con su luz.

Son interpretaciones, no retratos: ni las caras ni los colores de la ropa salen de fotografías. La web dice quién, qué hizo y qué día.
La piedra (aguja3d.py) no se mueve en toda la escena; lo que cambia es la luz y quién se apoya en ella.
"""
from toma import *
from comun import melena, rostro_h
from montanero import piolet_moderno

import aguja3d as AG
import guion as GU

A = GU.AGUJA
VE.BRILLO[0] = .26
SONRISA = lambda k, **m: gesto(**{**par('MouthPullUp', .62 * k, .06), **par('MouthPullSide', .34 * k), **par('CheekUp', .62 * k), **par('LowerLidUp', .45 * k), 'JawDrop': .10 * k, 'UpperLipUp': .16 * k, 'NasolabialDeepener': .30 * k, **m})
QUIEN['jurek79'] = dict(formas={JM: .80, VM: .20, UM: 1.0, 'head/head-round': .30, 'head/head-fat-incr': .10, **lados('cheek/%s-cheek-volume-incr', .22), **rasgos(.8, **{'nose/nose-width1-incr': .15})}, edad=.62,
                        gesto=FRIO(JawDrop=.13, **par('InnerBrowUp', .30)), piel=dict(foto='middleage_lightskinned_male_diffuse2.png', tinte=(.88, .67, .55), sangre=1.25, sombra=.42, relieve=.0013),
                        vello=(1.05, .0082, (.085, .050, .030)), iris=(.055, .075, .095), arriba=(.56, .065, .022), abajo=(.045, .055, .085), gorro=(.12, .13, .20), guante=(.30, .185, .09), polaina=(.10, .11, .16))
QUIEN['reinhold86'] = dict(formas={JM: .48, VM: .52, UM: .9, UV_: .1, 'head/head-oval': .45, 'head/head-fat-decr': .30, **lados('cheek/%s-cheek-bones-incr', .45), **lados('cheek/%s-cheek-volume-decr', .30), **rasgos(1.15, **{'nose/nose-hump-incr': .15})}, edad=1.0,
                           gesto=FRIO(JawDrop=.05, **par('BrowDown', .22)), piel=dict(foto='middleage_lightskinned_male_diffuse.png', tinte=(.80, .59, .46), sangre=1.15, sombra=.40, relieve=.0014),
                           vello=(.92, .0150, (.200, .118, .066)), iris=(.060, .055, .040), arriba=(.52, .262, .026), abajo=(.05, .05, .06), gorro=(.30, .05, .04), guante=(.05, .05, .06), polaina=(.10, .10, .12), pelo=(.270, .160, .088))
QUIEN['krzysztof88'] = dict(formas={JM: .62, VM: .38, UM: .95, UV_: .05, 'head/head-oval': .25, **lados('cheek/%s-cheek-bones-incr', .30), **rasgos(1.0)}, edad=.95,
                            gesto=FRIO(JawDrop=.10, **par('BrowDown', .35), **par('InnerBrowUp', .25)), piel=dict(foto='middleage_lightskinned_male_diffuse2.png', tinte=(.84, .64, .54), sangre=1.35, sombra=.42, relieve=.0013),
                            vello=(1.5, .0120, (.075, .046, .030)), iris=(.050, .060, .070), arriba=(.028, .135, .170), abajo=(.028, .135, .170), gorro=(.10, .10, .12), guante=(.10, .10, .115), polaina=(.10, .10, .12))
QUIEN['chantal96'] = dict(formas={JF: .74, VF: .26, UF: .9, UFV: .1, 'head/head-oval': .42, 'nose/nose-scale-depth-incr': .16, **lados('cheek/%s-cheek-bones-incr', .40), 'mouth/mouth-scale-horiz-incr': .34}, edad=.40,
                          gesto=SONRISA(1.0), piel=dict(foto='young_lightskinned_female_diffuse.png', tinte=(.80, .575, .445), sangre=1.18, relieve=.0010), vello=(.0, .002, (.045, .028, .018)), iris=(.055, .034, .018),
                          arriba=(.185, .040, .165), abajo=(.185, .040, .165), gorro=(.55, .50, .40), guante=(.40, .245, .11), polaina=(.12, .05, .10), pelo=(.055, .031, .018))

for q_ in ('jurek79', 'reinhold86', 'krzysztof88'):
    QUIEN[q_]['boca'] = .739, .757                                                       # barbas de expedición: el bigote nace sobre el labio y cierra bajo la nariz


def cuello_abierto(c, col, k):
    """el cuello de la chaqueta, desabrochado: se ve la garganta y no tapa la cara"""
    a = np.arange(60) / 60 * 2 * np.pi
    V = []
    for y, rx, rz, b in ((.640, .118, .108, 0), (.655, .112, .106, .012), (.676, .108, .106, .016), (.698, .106, .108, .012), (.712, .100, .104, .004), (.708, .094, .098, .0), (.680, .090, .092, .0)):
        d = np.exp(-(np.angle(np.exp(1j * (a - np.pi / 2))) / .42) ** 2)                               # delante se abre y baja
        ar = .0030 * np.sin(13 * a + y * 300 + k) + .0022 * np.sin(23 * a + 2 * k)
        V.append(np.stack([(rx + b + ar) * np.cos(a) * (1 + .0 * d), y - .050 * d * ss(.645, .705, y), .012 + (y - .640) * .10 + (rz + b + ar + .012 * d) * np.sin(a)], 1))
    V = np.concatenate(V)
    F = [[i * 60 + j, i * 60 + (j + 1) % 60, (i + 1) * 60 + (j + 1) % 60, (i + 1) * 60 + j] for i in range(6) for j in range(60)]
    t = ss(.640, .760, V[:, 1])[:, None]
    f = lambda b: V @ c.Rg[b].T + c.Tg[b] + c.raiz
    o = nueva('cuello', bl(f('spine01') * (1 - t) + f('neck02') * t), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .006
    K.colorea(o, np.tile(np.array(col), (len(V), 1)) * (.72 + .28 * np.abs(np.sin(V[:, 1:2] * 95))))
    return K.pon(o, nailon('cuello', col), 2, 1)


def forro(c, col, alto=.698, chaqueta=False):
    """lo que asoma por el cuello abierto: un forro polar que abriga la garganta"""
    a = np.arange(56) / 56 * 2 * np.pi
    V = []
    for y, rx, rz, z0 in ((.560, .150, .118, .0), (.600, .140, .112, .006), (.636, .108, .100, .012), (.665, .092, .094, .014), (alto - .012, .087, .092, .014), (alto, .084, .089, .014), (alto - .004, .079, .084, .014), (alto - .03, .078, .083, .014)):
        ar = .0022 * np.sin(17 * a + y * 200) + .0014 * np.sin(29 * a)
        if chaqueta and y < .63:                                                           # bajo una chaqueta abrochada solo asoma el cuello
            y, rx, rz = .628 - .004 * (y < .58), .106, .098
        V.append(np.stack([(rx + ar) * np.cos(a), np.full(56, y) - .012 * np.exp(-(np.angle(np.exp(1j * (a - np.pi / 2))) / .6) ** 2) * ss(.62, .69, y), z0 + (rz + ar) * np.sin(a)], 1))
    V = np.concatenate(V)
    F = [[i * 56 + j, i * 56 + (j + 1) % 56, (i + 1) * 56 + (j + 1) % 56, (i + 1) * 56 + j] for i in range(7) for j in range(56)]
    t = ss(.640, .760, V[:, 1])[:, None]
    f = lambda b: V @ c.Rg[b].T + c.Tg[b] + c.raiz
    o = nueva('forro', bl(f('spine01') * (1 - t) + f('neck02') * t), F)
    return K.pon(o, K.material('forro', col, .92, brillo=.10, relieve=((520, .0012), (60, .0025)), tinte=.25, pelusa=.6), 2, 2)


resp = lambda t, d=2.6, f=0.0: np.sin(2 * np.pi * t / d + f)


def suelo(x, z):
    """la cresta de nieve en la que caben: cae hacia los dos lados"""
    return -.02 + .10 * np.asarray(x) - .55 * np.maximum(np.abs(np.asarray(z) + .12) - .30, 0) ** 1.25 + .015 * np.sin(5 * np.asarray(x) + 2 * np.asarray(z))


def pie(x, z, ru, cab=0, rod=None):
    y = float(suelo(x, z))
    return ((x, y, z), ru, cab, eje(ru) + (0, .3, 0) if rod is None else rod)


PLANA, SUELTA = dict(curva=(12, 18, 12), pulgar=(-4, 10, 8)), dict(curva=(26, 32, 22), pulgar=(4, 14, 12))


def palma(p, m, dedos_, codo):
    """la mano abierta sobre la piedra: el dorso, hacia donde mira la roca; los dedos, pegados a ella"""
    q, n = AG.apoya(p, m)
    n = va(n)
    d = np.asarray(dedos_, float)
    d = va(d - n * (d @ n) - .10 * n)
    return q, d, n, codo


def jurek(t):
    """acaba de llegar: los antebrazos sobre la piedra, la frente en la manga; después levanta la cara y no se lo cree"""
    s = t - A[0]
    al = s1(1.25, 2.25, s)
    r = resp(t, 1.45) * (1 - .45 * al)
    m0, m1 = np.array((.86, .80, .22)), np.array((-.55, 1.52, 2.9))
    return dict(cadera=(.33, .870 + .006 * r, -.05), rumbo=74, inclina=19 - 3 * al, ladea=0, pecho=(24 + 2.2 * r - 10 * al, -18, 4), hombros={'L': (12 + 3 * r, 12), 'R': (10 + 3 * r, 10)}, mira=m0 + (m1 - m0) * al,
                pies={'L': pie(.10, -.27, 74), 'R': pie(.36, .06, 80)},
                manos={'L': palma((.80, 1.20, -.02), .035, (.35, .55, .70), (-.1, -.9, -.6)), 'R': palma((.735, 1.045, .13), .035, (.45, .60, -.55), (-.25, -.95, .35))},
                gesto={**FRIO(JawDrop=.22 - .10 * al, **par('InnerBrowUp', .45), **par('UpperLidClosed', .75 - .42 * al)), **(SONRISA(.40 * s1(1.9, 3.0, s)) if s > 1.9 else {})})


def reinhold(t):
    """de pie, una mano en lo más alto. Mira lejos, hacia lo que ya no le queda por subir"""
    s = t - A[1]
    r = resp(t, 3.1)
    q = s1(.9, 2.9, s)
    return dict(cadera=(.33 + .006 * np.sin(t * 1.3), .955, -.10), rumbo=-12 - 8 * q, inclina=2, ladea=-1.5, pecho=(2 + 1.2 * r, 6, -2), hombros={'L': (6 + 2 * r, 2), 'R': (1.5 * r, -2)}, mira=np.array((.35, 1.75, 3.6)) + (np.array((-3.4, 1.95, 2.0)) - (.35, 1.75, 3.6)) * q,
                pies={'L': pie(.47, -.14, 6), 'R': pie(.20, .03, -26)},
                manos={'L': palma((.905, 1.36, -.14), .030, (.62, .30, .30), (.35, -.90, -.25)), 'R': (np.array((.045, .985, .115)) + (0, .004 * r, 0), (.10, -.72, .68), (-.85, .45, .25), (-.85, -.35, -.4))})


def krzysztof(t):
    """el corsé no lo deja doblarse: baja la cabeza, no la espalda. Una mano en la piedra y la otra donde duele"""
    s = t - A[2]
    r = resp(t, 1.9)
    q = s1(1.5, 2.6, s)
    return dict(cadera=(.27, .93 + .004 * r, -.10), rumbo=34 - 6 * q, inclina=1, ladea=2, pecho=(1.0 * r, -4, 0), hombros={'L': (9 + 4 * r, 5), 'R': (7 + 4 * r, -8)}, mira=np.array((.75, .85, 1.25)) + (np.array((-.6, 1.42, 3.0)) - (.75, .85, 1.25)) * q,
                pies={'L': pie(.36, -.30, 40), 'R': pie(.22, .05, 22)},
                manos={'L': palma((.80, 1.24, -.06), .032, (.55, .45, .45), (.2, -.95, -.2)), 'R': (np.array((.115, 1.055, -.225)), (.55, -.55, -.60), (-.30, .10, -.95), (-.95, .0, -.35))})


def chantal(t):
    """de rodillas, riéndose. Sin máscara: el aire que respira es el que hay"""
    s = t - A[3]
    r = resp(t, 1.7)
    q = s1(.8, 1.7, s) * (1 - .6 * s1(2.6, 3.4, s))
    y0 = float(suelo(.22, .05))
    return dict(cadera=(.26, y0 + .345 + .006 * r, -.08), rumbo=6, inclina=2, ladea=-2, pecho=(3 + 2 * r - 5 * q, 4, -3), hombros={'L': (10 + 3 * r, 4), 'R': (6 + 3 * r, 2)}, mira=np.array((.05, 1.10, 3.0)) + (np.array((-.85, 1.85, 2.4)) - (.05, 1.10, 3.0)) * q,
                pies={'L': ((.40, float(suelo(.40, -.40)) + .02, -.40), 12, 62, (.25, -.35, 1.0)), 'R': ((.10, float(suelo(.10, -.42)) + .02, -.42), -4, 62, (-.25, -.35, 1.0))},
                manos={'L': palma((.70, .84, .12), .030, (.40, .75, .20), (.35, -.90, -.1)), 'R': (np.array((.075, y0 + .335, .235)) + (0, .003 * r, 0), (.20, -.55, .80), (-.35, .80, .45), (-.85, -.3, -.3))},
                gesto=SONRISA(.85 + .25 * q, JawDrop=.14 + .10 * q, **par('UpperLidClosed', .18 + .20 * q)))


def cresta(pies=()):
    """la nieve de la cresta; cede donde pisan"""
    x, z = np.meshgrid(np.linspace(-2.6, 3.0, 420), np.linspace(-2.2, 1.9, 320), indexing='ij')
    r = np.random.default_rng(2)
    f = lambda s: cv2.GaussianBlur(r.standard_normal(x.shape), (0, 0), s)
    y = suelo(x, z) + .108 * f(6) + .016 * f(1.6)
    for q in (p[0] for p in pies):
        y = y - .045 * np.exp(-(((x - q[0]) / .10) ** 2 + ((z - q[2]) / .10) ** 2) ** 2)
    i = np.arange(419 * 320).reshape(419, 320)[:, :-1].ravel()
    return np.stack([x, y, z], -1).reshape(-1, 3), np.stack([i, i + 1, i + 321, i + 320], 1)


PASO = .0085                                                                             # la rejilla de la piedra
#           ojo, mira, lente: dónde se pone quien pinta en cada año. Bajo: el horizonte les queda por la cintura y la cara, contra el cielo
CAMS = [((-.42, 1.00, 2.30), (.12, 1.13, 0), 43), ((-.30, 1.05, 2.62), (.16, 1.27, 0), 46), ((-.46, 1.02, 2.42), (.14, 1.24, 0), 45), ((-.40, .72, 2.42), (.12, .82, 0), 45)]


class Cumbre4(Toma):
    nombre, t0, t1, paso = 'cima', A[0], A[4] + .6, .15
    gente = [('jurek79', jurek, None, dict(L=PLANA, R=PLANA)), ('reinhold86', reinhold, None, dict(L=PLANA)), ('krzysztof88', krzysztof, None, dict(L=PLANA, R=PLANA)), ('chantal96', chantal, None, dict(L=PLANA, R=SUELTA))]
    REVELA = dict(expo=1.12, sat=1.04, cara=1.15)

    def tramo(self, k):
        return A[k], A[k + 1] + .6

    CLAVES = ((34.55, 35.75, 37.10), (38.30, 39.20, 40.40), (42.20, 43.10, 44.30), (46.10, 47.00, 48.50))

    def ruta(self, k, pieza=''):
        return f'{CA}cima_{k}{pieza}.npz'

    def densos(self):
        return self.tiempos(self.solo)

    def claves(self):
        return self.CLAVES[self.solo]

    BASE = dict(ojo=(-.38, .95, 2.52), mira=(.14, 1.08, 0), lente=29)

    def formas(self):
        """la piedra y la cresta, sin nadie, para quien pinta (sin Blender)"""
        V, F, _ = AG.malla(PASO)
        Vn, Fn = cresta()
        T = lambda F: np.concatenate([F[:, :3], F[:, [0, 2, 3]]]) if F.shape[1] == 4 else F
        Vb, Fb, _ = AG.malla(.0125)
        np.savez(CA + 'cima_roca.npz', V=np.concatenate([V, Vn]).astype(np.float32), F=np.concatenate([T(F), T(Fn) + len(V)]).astype(np.int32), roca=len(T(F)), Vb=Vb.astype(np.float32), Fb=T(Fb).astype(np.int32), buza=AG.BUZA)

    def base(self):
        """la piedra y la cresta solas, con luz de estudio"""
        self.formas()
        vacia()
        self.decorado(A[0], None)
        sol(va((-.62, -.55, -.55)), 3.4, (1, .95, .88), 5)
        cielo((.62, .72, .95), .75)
        camara(self.BASE['ojo'], self.BASE['mira'], self.BASE['lente'], W, H)
        HZ.pases(CA + 'cima_roca.exr', 24)

    def tiempos(self, k):
        a, b = self.tramo(k)
        return [round(a + self.paso * i, 2) for i in range(int(round((b - a) / self.paso)) + 1)]

    def quien(self, t):
        return min(3, max(k for k in range(4) if A[k] <= t + 1e-6))

    def quienes(self, t):
        return [self.solo if self.solo is not None else self.quien(t)]

    solo = None

    def cam(self, t):
        """cada persona se pinta desde su sitio; el viaje de uno a otro lo hace la escena"""
        k = self.solo if self.solo is not None else self.quien(t)
        o, m, l = CAMS[k]
        return dict(ojo=o, mira=m, lente=l, corr=(0, 0))

    def prendas(self, k):
        c = self.figura(k).c
        if k >= 2:
            return [('', VE.corta_mono(c, paso=.074 if k == 2 else .062, pluma=.028 if k == 2 else .024), dict(infla=12, crece=.09, dobla=.25, calidad=4, toma=20, reposa=10))]
        cint = lambda V, s, es: np.where(es, 0, np.exp(-((V[:, 1] + .085) / .016) ** 2)) * .8                                # el bajo de la chaqueta, con su cordón
        return [('_p', SA.patron(c, 'pantalon', paso=0, holgura=1.45, cinta=CINTURA), dict(infla=1.2, crece=.07, dobla=.22, calidad=4, toma=20, reposa=10)),
                ('_a', SA.patron(c, 'chaqueta', paso=.078 if k == 0 else .066, bajo=-.115, holgura=1.55, pluma=.028, cinta=cint), dict(infla=12, crece=.09, dobla=.25, calidad=4, toma=20, reposa=10))]

    def viste(self, k, f, t):
        c, q, e = f.c, QUIEN[f.quien], f.estado(t)
        i = self.tiempos(k).index(round(t, 2))                                               # solo instantes de la rejilla: la tela no se adivina
        mira = e['mira']
        cara_ = VE.cabeza(c, f.quien, mira) if k == 3 else rostro_h(c, f.quien, mira, escarcha=(0, 0, .9)[k])
        if k < 2:
            Pp, Fp, _, _ = prenda(self.ruta(k, '_p'), i, 'pantalon', algodon('pantalon', q['abajo']), q['abajo'], quita=lambda R, es: R[:, 1] > .16, idx=3)
            P, F, R, es = prenda(self.ruta(k, '_a'), i, 'anorak', nailon('anorak', q['arriba']), q['arriba'], debajo=EQ.Bulto(Pp, Fp), pluma=True)
        else:
            P, F, R, es = VE.mono(c, self.ruta(k), i, q['arriba'], tuple(.55 * x for x in q['abajo']))
        B = EQ.Bulto(P, F)
        cuello_abierto(c, q['arriba'], k)
        forro(c, ((.10, .11, .16), (.06, .06, .075), (.34, .09, .05), (.62, .56, .44))[k], chaqueta=k < 2)
        if k == 0:
            gorro3(c, f.quien, q['gorro'])
        elif k == 1:
            melena(c, cara_, [], q['pelo'], largo=.125, n=19000, raya=.012, rizo=.75, viento=(.20, .06, -.70), seed=4, vol=.040)
        elif k == 2:
            EQ.capucha(c, q['arriba'], abre=1.02, baja=-.90)
            EQ.arnes(c, P, F, R, es)
        else:
            melena(c, cara_, [], q['pelo'], largo=.30, n=17000, raya=-.010, rizo=.22, viento=(.26, .14, -.66), seed=7, vol=.022)
            EQ.arnes(c, P, F, R, es)
        g = K.material('guante', q['guante'], .62, brillo=.35, relieve=((130, .0018), (45, .004)), tinte=.2)
        for l in 'LR':
            (manopla if k in (0, 2) else EQ.guante)(c, l, g)
            EQ.bota(c, l, (.30, .16, .06) if k == 0 else (.09, .09, .10), crampon=False)
        if k == 1:                                                                          # el piolet, de bastón
            m = c.punto('wrist.R') + c.Rg['wrist.R'] @ va(c.cab['finger3-1.R'] - c.cab['wrist.R']) * .085
            piolet_moderno(m + np.array((.0, -.840, .02)), (.0, 1, -.04), (.6, 0, .8), col=(.10, .10, .12), largo=.74)

    def decorado(self, t, fs):
        V, F, C = AG.malla(PASO)
        K.pon(malla('roca', V, F, C), K.material('roca', rug=.86, atributo='tono', brillo=.16, relieve=((160, .0012), (520, .0005)), tinte=.10), 20)
        V, F = cresta(next(iter(fs.values())).estado(t)['pies'].values() if fs else ())
        K.pon(malla('nieve', V, F), K.material('nieve', (.80, .83, .88), .62, brillo=.25, sss=.10, relieve=((90, .0016), (30, .004))), 20)

    def luces(self, t):
        k = self.solo if self.solo is not None else self.quien(t)
        d, w, col, ce, fu, pa = [
            ((-.73, -.47, -.49), 4.6, (1.0, .80, .56), (.32, .43, .70), .72, ((-1.9, 1.3, 2.0), 22, (1.0, .90, .78))),                                          # octubre, media tarde. Se mira al sureste: el sol solo puede venir por la derecha
            ((-.63, -.766, .12), 5.2, (1.0, .94, .82), (.36, .47, .70), 1.05, ((-1.9, 1.3, 2.0), 62, (1.0, .96, .92))),         # octubre, mediodía: alto y algo por detrás; el canto se enciende
            ((-.89, -.12, -.435), 4.8, (1.0, .50, .24), (.20, .26, .56), .55, None),                                         # el último sol del año, a ras: la sombra de la piedra le llega al pecho
            ((-.55, -.64, -.53), 4.4, (1.0, .95, .86), (.44, .54, .76), .85, None)][k]                                       # mayo, mañana
        sol(va(d), w, col, 1.2)
        cielo(ce, fu)
        if pa:
            panel(pa[0], (.2, 1.3, 0), pa[1], pa[2], 1.6)

    def fondo_boceto(self):
        V, F, _ = AG.malla(.0125)
        x, z = np.meshgrid(np.linspace(-1.6, 2.2, 60), np.linspace(-1.2, 1.6, 60), indexing='ij')
        S_ = np.stack([x, suelo(x, z), z], -1).reshape(-1, 3)
        i = np.arange(59 * 60).reshape(59, 60)[:, :-1].ravel()
        return [(V, F), (S_.astype(np.float32), np.stack([i, i + 1, i + 61, i + 60], 1))]


if __name__ == '__main__':
    m = Cumbre4()
    if sys.argv[1] in ('0', '1', '2', '3'):                                                # cada persona, en sus ficheros: en los relevos coinciden dos a la misma hora
        m.solo = int(sys.argv.pop(1))
        m.nombre = f'cima{m.solo}'
    m.formas() if sys.argv[1] == 'formas' else m.main()
