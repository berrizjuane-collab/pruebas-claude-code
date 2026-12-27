"""pastora.py — la mujer de la orilla: una pastora drokpa con su chuba de piel, el brazo derecho fuera de la manga y las trenzas recogidas con lana de colores.

    python3 pastora.py cose khata|orilla|camina     deja caer la ropa mientras hace el gesto → ../../cache/pa_*.npz
    python3 pastora.py mira khata|orilla t [zona]   una prueba a la luz de la escena

Es una mujer inventada: la web habla de los drokpa, pero no nombra ni retrata a nadie. El suelo está en y = 0; ella mira hacia +z.
"""
import os
import sys
import time

from scipy.spatial import cKDTree

from comun import *
from cara import _rasteriza, _uv, con_uv, deb, m_foto
from montanero import exporta, marco
from mantos import bordes, cuerpo_posado, deblender, manto, ribete, sobre
from telar import patron, teje
from yak import _curva

CA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'cache')) + '/'
SA = CA + '../salida/'
ALTO = .832                                                                 # de la pelvis al suelo
QUIEN['drokpa'] = dict(
    formas={**mb(asian_female_young=.50, asian_female_old=.50, universal_female_young_averagemuscle_averageweight=.50, universal_female_old_averagemuscle_averageweight=.50),
            'head/head-round': .35, 'head/head-scale-horiz-incr': .10, 'head/head-fat-decr': .20, **lados('cheek/%s-cheek-bones-incr', .80), **lados('cheek/%s-cheek-volume-incr', .10), **lados('cheek/%s-cheek-inner-decr', .25),
            'nose/nose-scale-horiz-incr': .30, 'nose/nose-greek-decr': .15, 'nose/nose-flaring-incr': .25, 'nose/nose-point-width-incr': .25, 'nose/nose-scale-vert-incr': .15,
            **lados('eyes/%s-eye-epicanthus-in', .35), **lados('eyes/%s-eye-eyefold-down', .30), **lados('eyes/%s-eye-corner2-up', .15), **lados('eyes/%s-eye-bag-incr', .20),
            'mouth/mouth-scale-horiz-incr': .20, 'mouth/mouth-lowerlip-volume-incr': .20, 'mouth/mouth-upperlip-volume-incr': .15, 'chin/chin-width-incr': .20, 'chin/chin-jaw-drop-decr': .15, 'neck/neck-scale-horiz-incr': .15},
    gesto=None,
    piel=dict(foto='middleage_lightskinned_female_diffuse.png', tinte=(.700, .455, .315), sangre=1.15, relieve=.0019), iris=(.050, .024, .011), edad=.42)
def animo(k=0.0):
    """0: concentrada en lo que hace; 1: se le aclara la cara"""
    return gesto(**par('MouthPullUp', .17 + .26 * k, .02), **par('CheekUp', .24 + .22 * k, -.03), **par('LowerLidUp', .20 + .08 * k), **par('InnerBrowUp', .15 - .05 * k), NasolabialDeepener=.30 + .10 * k)


QUIEN['drokpa']['gesto'] = animo()
LANA_R, LANA_T = (.52, .045, .175), (.045, .235, .255)                      # la lana de las trenzas: rosa pangden y turquesa


def base_pose():
    p = {'root': [('g', X, 1)], 'spine03': [('g', X, 2)], 'spine02': [('g', X, 2)], 'spine01': [('g', X, 3)], 'neck01': [('g', X, 4)], 'neck02': [('g', X, 3)], 'neck03': [('g', X, 0)], 'head': [('g', X, 1)]}
    p.update(dict(QUIEN['drokpa']['gesto']))
    return p


def s1(a, b, t):
    u = np.clip((t - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------ lo que hace
CAM_K = dict(W=1920, H=1080, ojo=(0.0, 1.344, 2.60), mira=(0.0, 1.344, 0.0), lente=2600 / 1920 * 36)      # la seda, de canto, cae justo en la fila 540: es la orilla
YL = 1.344
SUELTA, LEVANTA, OFRECE, POSA_, FIN_K = 74.35, 75.55, 77.05, 79.05, 80.65            # cuándo la línea empieza a pesar, cuándo la alza, cuándo la ofrece y cuándo la deja


class Khata:
    """de frente, con la seda en las dos manos. La línea la coge, le pesa, la ofrece y la deja"""
    t0, t1, paso = 73.0, FIN_K + .15, .20

    def __init__(self):
        c = self.c = Cuerpo(QUIEN['drokpa']['formas'])
        c.nombre = 'drokpa'
        self.reps, self.puno = {}, {}
        for l in 'LR':
            self.reps[l] = mano(c, self.puno, l, (10, 16, 11), abre=(3, 1.2, 0, -1.4, -2.6), pulgar=(8, 6, 4))

    cam = CAM_K

    def mira(self, t, o):
        """primero a la seda; cuando la ofrece, a quien la mira; después, otra vez a lo que deja"""
        a, b = np.array((0, YL + self.alza(t) - .10, .75)), np.array(CAM_K['ojo']) + (0, .02, 0)
        return tuple(a * (1 - self.mi) + b * self.mi)

    def alza(self, t):
        """metros que sube la seda respecto a la orilla"""
        cede = -.018 * s1(SUELTA, SUELTA + .45, t) * (1 - s1(LEVANTA - .1, LEVANTA + .5, t))
        res = .003 * np.sin(2 * np.pi * (t - SUELTA) / 3.6) * s1(SUELTA, SUELTA + 1, t)
        return cede + res + .088 * s1(LEVANTA, OFRECE, t) - .335 * s1(POSA_, FIN_K, t)

    def pose(self, t):
        c = self.c
        o, d = s1(LEVANTA + .1, OFRECE, t), s1(POSA_, FIN_K, t)
        mi = s1(OFRECE - .35, OFRECE + .35, t) * (1 - s1(POSA_ - .1, POSA_ + .7, t))              # cuándo alza la vista
        baja = s1(LEVANTA - .3, LEVANTA + .7, t) * (1 - s1(OFRECE - .45, OFRECE + .4, t))          # antes, inclina la cabeza
        self.mi = mi
        res = np.sin(2 * np.pi * t / 3.6)
        p = {'root': [('g', X, 1 + 2.5 * d)], 'spine04': [('g', X, 1.2 * d)], 'spine03': [('g', X, 2 - .8 * o + 2.2 * d + .25 * res)], 'spine02': [('g', X, 2 - .8 * o + 2.2 * d - .35 * res)], 'spine01': [('g', X, 2.5 - .5 * o + 2.0 * d)],
             'neck01': [('g', X, 3.5 + 1.5 * baja + 1.5 * d)], 'neck02': [('g', X, 3.0 + 1.5 * baja - 1.0 * mi + 1.5 * d)], 'neck03': [('g', X, 1.0 + 1.5 * baja - 1.5 * mi + 1.5 * d), ('g', Z, 1.2)], 'head': [('g', X, 4.0 + 3.0 * baja - 5.0 * mi + 2.0 * d), ('g', Z, 1.6)],
             'clavicle.L': [('g', Z, 2 + 3 * o)], 'clavicle.R': [('g', Z, -2 - 3 * o)]}
        p.update(animo(mi))
        p.update(self.puno)
        r = np.array((0, ALTO, 0.0))
        y = YL + self.alza(t)
        z = .455 + .105 * o + .015 * d
        w = .292 - .012 * o
        me = {'L': (np.array((w, y - .046, z - .085)), np.array((.42, -1.0, -.45))), 'R': (np.array((-w, y - .046, z - .085)), np.array((-.42, -1.0, -.45)))}
        p = brazos(c, p, r, me)
        for l, sg in (('L', 1), ('R', -1)):
            p = orienta(c, p, r, l, (-sg * .60, .04 + .03 * o, .80), (sg * .04, -1.0, .22), self.reps[l])
        c.posa(p, 1.0, r)
        self.t = t
        return p, r


class Orilla:
    """de pie en la orilla, la mano derecha en la grupa del yak. Mira el monte, luego al animal que bebe, y otra vez el monte"""
    t0, t1, paso = 9.6, 10.2, .30
    X_, Z_, RU = 2.56, -.66, -14.0                                            # dónde está en la escena y hacia dónde se vuelve
    MIRA = (15.7, 16.5, 18.3, 19.2)                                          # baja la vista, y la vuelve a alzar

    def __init__(self):
        from tienda import CAM_O, suelo_y
        c = self.c = Cuerpo(QUIEN['drokpa']['formas'])
        c.nombre = 'drokpa'
        self.reps, self.puno = {}, {}
        self.reps['R'] = mano(c, self.puno, 'R', (20, 26, 16), abre=(5, 1.5, 0, -2, -4), pulgar=(6, 6, 4))
        self.reps['L'] = mano(c, self.puno, 'L', (24, 30, 20), abre=(2, .6, 0, -1, -2), pulgar=(10, 8, 6))
        self.P0 = np.array((self.X_, float(suelo_y(self.X_, self.Z_)), self.Z_))
        g = rot(Y, -self.RU)
        self.cam = dict(CAM_O, ojo=tuple(g @ (np.array(CAM_O['ojo'], float) - self.P0)), mira=tuple(g @ (np.array(CAM_O['mira'], float) - self.P0)))
        self.g = g

    def abajo(self, t):
        a, b, d, e = self.MIRA
        return s1(a, b, t) * (1 - s1(d, e, t))

    def mira(self, t, o):
        k = self.abajo(t)
        lejos, yak = np.array((.4, 2.9, 9.0)), np.array((-1.6, .55, .9))
        return tuple(lejos * (1 - k) + yak * k)

    def pose(self, t):
        c, k = self.c, self.abajo(t)
        res = np.sin(2 * np.pi * t / 3.6)
        p = {'root': [('g', Z, -2.0)], 'spine04': [('g', Z, 1.0)], 'spine03': [('g', X, .5 + .25 * res), ('g', Z, 1.5)], 'spine02': [('g', X, 1.0 - .35 * res), ('g', Z, 1.5)], 'spine01': [('g', X, 2.0), ('g', Y, -3.0 * k)],
             'neck01': [('g', X, 2.0 + 3.5 * k), ('g', Y, -7 * k)], 'neck02': [('g', X, 1.0 + 3.5 * k), ('g', Y, -8 * k)], 'neck03': [('g', X, -1.0 + 4.0 * k), ('g', Y, -8 * k)], 'head': [('g', X, -5.0 + 11.0 * k), ('g', Y, 4 - 15 * k), ('g', Z, 2.0 - 5 * k)],
             'clavicle.R': [('g', Z, -5)], 'clavicle.L': [('g', Z, 0)]}
        p.update(animo(.55 + .45 * k))
        p.update(self.puno)
        r = np.array((.012, ALTO, 0.0))
        me = {'R': (np.array((-.430, 1.292, .050)), np.array((-.55, -1.0, -.30))), 'L': (np.array((.232, .800, .070)), np.array((.55, -.45, -.9)))}
        p = brazos(c, p, r, me)
        p = orienta(c, p, r, 'R', (-.93, -.24, .22), (-.20, 1.0, .04), self.reps['R'])
        p = orienta(c, p, r, 'L', (.06, -1.0, .10), (.90, .05, .42), self.reps['L'])
        pi_ = {'L': (np.array((.092, .060, .060)), np.array((.12, 0, 1.0))), 'R': (np.array((-.100, .060, -.020)), np.array((-.35, 0, 1.0)))}
        p = piernas(c, p, r, pi_)
        for l, v in (('L', (.12, 0, 1.0)), ('R', (-.35, 0, 1.0))):
            p[f'foot.{l}'] = [('a', np.array(v) + (0, -.42, 0))]
        c.posa(p, 1.0, r)
        self.t = t
        return p, r


class Camina:
    """por la orilla, sin prisa, con el ronzal del yak en la mano izquierda. Anda sobre el sitio: quien avanza es la escena"""
    T, ZAN = 1.75, .80 * 1.75 / 2.1                                          # el mismo paso que los yaks: ,38 m por segundo
    t0, t1, paso = 0.0, 3.5, .175
    RU, PM, DI = 78.0, 190.0, 26.0

    def __init__(self):
        c = self.c = Cuerpo(QUIEN['drokpa']['formas'])
        c.nombre = 'drokpa'
        self.reps, self.puno = {}, {}
        self.reps['R'] = mano(c, self.puno, 'R', (24, 30, 20), abre=(2, .6, 0, -1, -2), pulgar=(10, 8, 6))
        self.reps['L'] = mano(c, self.puno, 'L', (52, 62, 40), abre=(1, .3, 0, -.6, -1.2), pulgar=(16, 14, 10))
        g = self.g = rot(Y, -self.RU)
        W, H = 440, 420
        self.cam = dict(W=W, H=H, ojo=tuple(g @ np.array((0, .85, self.DI))), mira=tuple(g @ np.array((0, .85, 0.0))), lente=self.PM * self.DI / W * 36)

    def mira(self, t, o):
        return tuple(o + np.array((.2, -.12, 4.0)))

    def pie(self, f):
        """→ z, alto, cabeceo. f: fase del pie; toca el suelo en 0 y lo deja en ,62"""
        f, ap = f % 1.0, .62
        am = self.ZAN * ap
        if f < ap:
            u = f / ap
            return am * (.5 - u), .035 * s1(.74, 1.0, u), -9 * (1 - s1(0, .16, u)) + 24 * s1(.70, 1.0, u)
        u = (f - ap) / (1 - ap)
        return am * (s1(0, 1, u) - .5), .035 * (1 - s1(0, .5, u)) + .055 * np.sin(np.pi * u), 24 * (1 - s1(0, .55, u)) - 9 * s1(.55, 1, u)

    def pose(self, t):
        c = self.c
        f = t / self.T
        w = 2 * np.pi
        zL, yL, gL = self.pie(f)
        zR, yR, gR = self.pie(f + .5)
        self.pies = dict(L=zL, R=zR)
        lat, bal = np.cos(w * (f - .31)), np.cos(2 * w * (f - .06))                    # sobre qué pie carga; y el sube y baja
        gi = np.cos(w * (f - .02))                                                   # la cadera acompaña a la pierna que adelanta
        p = {'root': [('g', X, 3.5), ('g', Y, -4.5 * gi), ('g', Z, 2.2 * lat)], 'spine04': [('g', Z, -1.6 * lat), ('g', Y, 2.5 * gi)], 'spine03': [('g', X, 1.5), ('g', Y, 3.0 * gi), ('g', Z, -1.2 * lat)],
             'spine02': [('g', X, 1.5), ('g', Y, 2.0 * gi)], 'spine01': [('g', X, 2.0)], 'neck01': [('g', X, 2.5), ('g', Y, -1.5 * gi)], 'neck02': [('g', X, 1.0), ('g', Y, -1.5 * gi)], 'head': [('g', X, -3.0 + .8 * bal), ('g', Z, 1.0 * lat)]}
        p.update(animo(.45))
        p.update(self.puno)
        r = np.array((.020 * lat, ALTO - .022 - .010 * bal, .012))
        me = {'R': (np.array((-.270 + r[0], .815 + .012 * np.abs(gi), .050 + .120 * gi)), np.array((-.55, -.35, -1.0))),
              'L': (np.array((.205 + r[0], .965 - .008 * bal, .215 - .012 * gi)), np.array((.75, -.60, -.55)))}
        p = brazos(c, p, r, me)
        p = orienta(c, p, r, 'R', (-.10, -1.0, .16 + .10 * gi), (-.92, .02, .36), self.reps['R'])
        p = orienta(c, p, r, 'L', (-.42, .10, .90), (.55, .72, .20), self.reps['L'])
        pi_ = {'L': (np.array((.082, .062 + yL, zL + .02)), np.array((.10, 0, 1.0))), 'R': (np.array((-.082, .062 + yR, zR + .02)), np.array((-.10, 0, 1.0)))}
        p = piernas(c, p, r, pi_)
        for l, g_, v in (('L', gL, .10), ('R', gR, -.10)):
            a = np.radians(g_ + 23)
            p[f'foot.{l}'] = [('a', np.array((v, -np.sin(a), np.cos(a))))]
        c.posa(p, 1.0, r)
        self.t, self.r = t, r
        return p, r

    def falda(self, P, R):
        """la falda pesa y no se despega: el bajo va adonde van los pies. P en ejes de Blender; R: ángulo, altura y tanto de alto"""
        B = deblender(P)
        th, h = R[:, 0], (1 - R[:, 2]) ** 1.25
        co, se = np.cos(th), np.sin(th)
        am = self.ZAN * .31
        z1, z0 = max(self.pies.values()), min(self.pies.values())
        # por delante la empuja el pie que adelanta; por detrás, la sujeta el que se queda. Cada lado, con su pierna
        lado = .5 + .5 * np.tanh(se * 3)
        zl = self.pies['L'] * lado + self.pies['R'] * (1 - lado)
        dz = np.where(co > 0, (.55 * z1 + .45 * zl) * co, 0) + np.where(co < 0, (.45 * z0 + .55 * zl) * -co, 0) + .55 * zl * (1 - np.abs(co))
        B[:, 2] += h * dz * .92
        B[:, 0] += self.r[0] * (1 - .6 * h) + .010 * h * np.sin(2 * np.pi * self.t / self.T - 1.1)
        B[:, 1] += (self.r[1] - self.y_falda) * (1 - h) + .012 * h * np.clip(np.abs(dz) / am, 0, 1.4)
        return bl(B)


POSES = dict(khata=Khata, orilla=Orilla, camina=Camina)



def huesos(cual, ts, jpg, cam=None, W=960, H=540):
    """la postura, en gris y al momento"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    import raster as RA
    q = POSES[cual]()
    F = np.array([k for f in q.c.G['body'] for k in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))])
    k = cam or q.cam
    if k['W'] < 1000:
        W, H = 2 * k['W'], 2 * k['H']
    fil = []
    for t in ts:
        q.pose(t)
        ca = RA.CamaraB(W, H, k['ojo'], k['mira'], k['lente'], k.get('corr', (0, 0)))
        im = np.clip(RA.gris(ca, q.c.piel().astype(np.float32), F, (-.5, .6, .6)), 0, 255).astype(np.uint8).copy()
        cv2.putText(im, f'{t:.2f}', (8, 24), 0, .7, (255, 255, 255), 2)
        fil.append(im)
    while len(fil) % 2:
        fil.append(np.zeros_like(fil[0]))
    cv2.imwrite(jpg, np.vstack([np.hstack(fil[i:i + 2]) for i in range(0, len(fil), 2)]))


def ojos_c(c):
    v = [c.piel(np.unique([k for f in c.G[f'helper-{l}-eye'] for k in f])).mean(0) for l in 'lr']
    return .5 * (v[0] + v[1])


# ------------------------------------------------------------------ la cara y el pelo
def rostro_p(c, mira=None):
    s = QUIEN['drokpa']
    d = ojo_ref(c) - np.array((0.031, 0.8115, 0.120))
    malla = cara(c, zona=lambda V: (V[:, 1] > 0.585 + d[1]) & (np.abs(V[:, 0]) < 0.17), arruga=arrugas(c, 'drokpa', s['edad'], 4096, seed=8), **s['piel'])
    boca(c)
    ojo(c, mira, s['iris'], 0)
    K.pelo('sienes', c, malla, lambda v: cuero(c)(v) * (v[:, 1] < d[1] + 0.90), 1.4e6, 0.022, lambda v: np.c_[np.sign(v[:, 0]) * 0.1, np.full(len(v), -0.6), np.full(len(v), -0.8)], 0.00009, (.018, .014, .013), 1, 0.25)
    cejas(c, malla, (.016, .012, .011), grueso=0.0026, dens=1.5e6, largo=0.0070)
    return malla


def _haz(q, radio, color, idx, nom='pelo', brillo=.55, rug=.40):
    """un haz de pelos: q (n, m, 3) en el mundo; color, uno por pelo"""
    n, m = q.shape[:2]
    h = bpy.data.hair_curves.new(nom)
    h.add_curves([m] * n)
    h.position_data.foreach_set('vector', bl(q.reshape(-1, 3)).astype(np.float32).ravel())
    h.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', np.repeat(np.broadcast_to(radio, n), m).astype(np.float32))
    h.attributes.new('tono', 'FLOAT_COLOR', 'CURVE').data.foreach_set('color', np.c_[np.broadcast_to(color, (n, 3)), np.ones(n)].astype(np.float32).ravel())
    b = bpy.data.objects.new(nom, h)
    bpy.context.scene.collection.objects.link(b)
    return K.pon(b, K.material(nom, tuple(np.asarray(color).reshape(-1, 3)[0]), rug, atributo='tono', brillo=brillo), idx)


def trenza(eje, r, seed=1, paso=.040, gordo=1.0, lanas=(LANA_R, None, LANA_T), n=150, m=260):
    """tres cabos que se cruzan; en cada uno, pelo negro y, si toca, hebras de lana"""
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(eje, axis=0), axis=1))]
    z = np.linspace(0, l[-1], m)
    C = np.stack([np.interp(z, l, eje[:, k]) for k in range(3)], 1)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    A, u = [], np.cross(T[0], (.3, .1, .95))
    for t in T:
        u = u - t * (u @ t)
        u /= np.linalg.norm(u)
        A.append(u)
    A = np.array(A)
    B = np.cross(T, A)
    g = gordo * (.55 + .45 * np.minimum(1, np.minimum(z, l[-1] - z) / .03))
    Q, col, ra = [], [], []
    for k in range(3):
        f = z * 2 * np.pi / paso + k * 2 * np.pi / 3
        cen = C + (.0072 * g * np.sin(f))[:, None] * A + (.0042 * g * np.sin(2 * f))[:, None] * B
        for i in range(n):
            w, ph = .0056 * np.sqrt(r.random()), r.random() * 6.28
            lana = lanas[k] is not None and i < n * .30
            w = .0060 if lana else w                                            # la lana va por fuera
            ph = (i / (n * .30)) * 2.6 + k if lana else ph
            Q.append(cen + (w * g * np.cos(ph + .8 * f))[:, None] * A + (w * .78 * g * np.sin(ph + .8 * f))[:, None] * B + np.cumsum(r.normal(0, .00005, (m, 3)), 0))
            col.append(np.array(lanas[k]) * r.uniform(.75, 1.2) if lana else np.array((.016, .012, .011)) * r.uniform(.6, 1.6))
            ra.append(.00050 if lana else .00030)
    return np.array(Q), np.array(col), np.array(ra)


def peinado(c, malla, n=9000, seed=3):
    """raya en medio, el pelo pegado a las sienes y una trenza que da la vuelta a la cabeza como una corona"""
    V, F, W = malla
    r = np.random.default_rng(seed)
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
    la = np.sign(v0[:, 0] - .001 + r.normal(0, .0010, n))
    nudo = o + np.c_[la * .062, np.full(n, -.050), np.full(n, -.135)] @ R.T
    ar = cKDTree(P)
    m = 20
    L = np.linalg.norm(nudo - p, axis=1) * 1.25 / m
    capa = .0012 + .0060 * r.random(n) ** 1.6
    e_ = ojo_ref(c)
    fr = ss(e_[2] - .075, e_[2] - .025, v0[:, 2]) * ss(.0, .012, np.abs(v0[:, 0]))              # los de delante, primero hacia abajo: enmarcan la frente
    d = np.c_[la * 1.0, .10 - .85 * fr, -.35 + .55 * fr] @ R.T
    pasos = [p]
    for k in range(m):
        h = nudo - p
        h /= np.linalg.norm(h, axis=1, keepdims=True) + 1e-6
        d = (.80 + .10 * fr[:, None]) * d + (.34 - .16 * fr[:, None] * (k < 7)) * h + .030 * r.normal(size=(n, 3))
        i = ar.query(p)[1]
        d -= N[i] * (d * N[i]).sum(1, keepdims=True)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        p = p + d * L[:, None]
        i = ar.query(p)[1]
        p = p + N[i] * (capa - ((p - P[i]) * N[i]).sum(1))[:, None]
        pasos.append(p)
    _haz(np.stack(pasos, 1), .00030, np.array((.016, .012, .011)) * r.uniform(.6, 1.7, (n, 1)), 3)
    casquete(c, K.material('raiz', (.010, .008, .007), .8, brillo=.2, relieve=((300, .0015),), tinte=.3), 3, baja=-.14, frente=.80, holgura=.0004, canal=.0004, nuca=.45, grueso=.0012)
    # la corona: un aro inclinado, más alto delante, apoyado en el cráneo
    def aro(a, alza, fuera):
        q = o + np.stack([.086 * np.sin(a), .058 + alza * np.cos(a), -.092 + .092 * np.cos(a)], -1) @ R.T
        i = ar.query(q)[1]
        return P[i] + N[i] * fuera
    a = np.linspace(-np.pi * 1.06, np.pi * .98, 60)
    E = aro(a, .056, .0125)
    E = np.stack([np.convolve(np.r_[[E[0, i]] * 4, E[:, i], [E[-1, i]] * 4], np.ones(9) / 9, 'valid') for i in range(3)], 1)
    Q, C, ra = trenza(E, r, gordo=1.12, paso=.043)
    _haz(Q, ra, C, 3, 'trenza')
    # y la punta, que asoma por detrás de la oreja izquierda: lana suelta, atada
    lado = o + np.array((.083, -.040, -.095)) @ R.T
    B = []
    for k in range(150):
        q = lado + r.normal(0, .0035, 3)
        l_ = r.uniform(.050, .085)
        s = np.linspace(0, 1, 14)[:, None]
        B.append(q + np.array((.004, -l_, .012)) * s + np.array((r.normal(0, .005), 0, r.normal(0, .007))) * s ** 1.5 + .0015 * np.sin(s * 9 + k))
    _haz(np.array(B), .00055, np.where((np.arange(150) % 3 == 0)[:, None], np.array(LANA_T), np.array(LANA_R)) * r.uniform(.7, 1.2, (150, 1)), 3, 'borla', .1, .9)
    # pelos sueltos que el viento no perdona
    k = r.choice(n, 260, replace=False)
    q0 = np.stack(pasos, 1)[k, 0]
    k = k[(v0[k, 2] > ojo_ref(c)[2] - .075)][:170]
    q0 = np.stack(pasos, 1)[k, 0]
    s = np.linspace(0, 1, 12)[None, :, None]
    di = (np.c_[np.full(len(k), .55), r.normal(.05, .3, len(k)), r.normal(.25, .25, len(k))] * r.uniform(.02, .06, (len(k), 1))) @ R.T
    _haz(q0[:, None] + di[:, None] * s + np.array((0, -.012, 0)) * s ** 2 + .0015 * np.sin(s * 7 + np.arange(len(k))[:, None, None]), .00012, (.020, .015, .013), 3, 'suelto')


def pendientes(c):
    """turquesa engastada en plata, con una gota de coral"""
    PL, TU, CO = K.material('plata', (.60, .58, .54), .30, brillo=.7, metal=1.0), K.material('turquesa', (.050, .330, .320), .35, brillo=.5, relieve=((260, .0009),), tinte=.3), K.material('coral', (.50, .060, .030), .32, brillo=.5, tinte=.2)
    e = ojo_ref(c)
    for s_ in (1, -1):
        lob = np.array((s_ * .0800, e[1] - .040, e[2] - .070))
        W = lambda n: np.tile(np.eye(len(c.orden))[c.ib['head']], (n, 1))
        for ce, ra, m in (((0, -.006, .004), (.0030, .0050, .0060), PL), ((0, -.018, .005), (.0042, .0085, .0078), TU), ((0, -.018, .005), (.0036, .0100, .0092), PL), ((0, -.033, .005), (.0050, .0062, .0050), CO)):
            u, v = np.meshgrid(np.linspace(0, np.pi, 13), np.linspace(0, 2 * np.pi, 21)[:-1], indexing='ij')
            V = lob + np.array(ce) + np.stack([np.sin(u) * np.cos(v), np.cos(u), np.sin(u) * np.sin(v)], -1).reshape(-1, 3) * ra
            g = np.arange(13 * 20).reshape(13, 20)
            F = np.stack([g[:-1], np.roll(g[:-1], -1, 1), np.roll(g[1:], -1, 1), g[1:]], -1).reshape(-1, 4)
            K.pon(nueva('arete', bl(c.piel(V=V, W=W(len(V)))), F.tolist()), m, 3, 1)


# ------------------------------------------------------------------ la ropa
CU_, CI_ = .664, .105                                                       # el cuello y la cintura, en el cuerpo en reposo
bra = lambda c, W, l='LR': peso(c, [f'{b}.{k}' for b in BRAZO for k in l], W)
man = lambda c, W: peso(c, ['wrist.L', 'wrist.R'] + [b for b in c.orden if b.startswith(('finger', 'metacarpal'))], W)


def orilla_chuba(V):
    """a qué altura va el borde de la chuba sobre cada punto: cruza del hombro izquierdo a la cadera derecha, por delante y por detrás"""
    de_ = ss(-.02, .05, V[:, 2] - .03)
    return np.interp(V[:, 0], (-.175, -.10, .0, .055, .075), (.150, .245, .480, .640, .700)) * de_ + np.interp(V[:, 0], (-.200, -.10, .0, .06, .08), (.300, .440, .560, .655, .700)) * (1 - de_)


def quieta(q):
    """de pie, con los pies juntos: la postura en la que se deja caer la falda antes de echar a andar"""
    c = q.c
    r = np.array((0, ALTO - .022, .012))
    p = piernas(c, {'root': [('g', X, 3.5)]}, r, {'L': (np.array((.100, .062, .02)), np.array((.10, 0, 1.0))), 'R': (np.array((-.100, .062, .02)), np.array((-.10, 0, 1.0)))})
    c.posa(p, 1.0, r)
    return p, r


def cose(cual, que=None):
    q = POSES[cual]()
    c = q.c
    ts = np.arange(q.t0, q.t1 + .001, q.paso)
    if que in (None, 'blusa'):
        V, F, W = patron(c, lambda V, W: (man(c, W) > .55) | (V[:, 1] > CU_ + .035) | ((V[:, 1] < CI_ - .04) & (bra(c, W) < .5)), lambda V, W: .013 * (1 - bra(c, W)) + .024 * bra(c, W))
        pin = np.maximum.reduce([(V[:, 1] > CU_ + .012) * 1.0, ((V[:, 1] < CI_ + .05) & (bra(c, W) < .5)) * 1.0, (man(c, W) > .25) * .8, np.full(len(V), .07)])
        teje(q, 'blusa', V, F, W, pin, ts, f'{CA}pa_{cual}_blusa.npz', masa=.22, dobla=.12, tenso=11, crece=.05)
    if que in (None, 'chuba'):
        def fuera(V, W):
            return (man(c, W) > .55) | ((V[:, 1] < CI_ - .035) & (bra(c, W) < .5)) | (bra(c, W, 'R') > .30) | (V[:, 1] > orilla_chuba(V) + .012 + .2 * (bra(c, W, 'L') > .4))
        V, F, W = patron(c, fuera, lambda V, W: .030 + .034 * bra(c, W, 'L') + .012 * ss(.45, .25, V[:, 1]) * (1 - bra(c, W)), alis=7, n=2)
        bo = np.zeros(len(V), bool)
        for cam in bordes(F):
            bo[cam] = True
        dg = bo & (bra(c, W, 'L') < .45) & (V[:, 1] > CI_ + .03)                          # el borde que cruza
        d = cKDTree(V[dg]).query(V)[0]
        pin = np.maximum.reduce([.75 * np.exp(-(d / .012) ** 2), ((V[:, 1] < CI_ + .05) & (bra(c, W) < .5)) * 1.0, (man(c, W) > .30) * .7, np.full(len(V), .10)])
        teje(q, 'chuba', V, F, W, pin, ts, f'{CA}pa_{cual}_chuba.npz', masa=.75, dobla=1.6, tenso=20, crece=.03, choque=.008)
    if que in (None, 'seda') and cual == 'khata':
        cose_seda(q)
    if que in (None, 'falda'):
        p, r = q.pose(ts[0]) if cual != 'camina' else quieta(q)
        cin = r[1] + CI_ + .035
        R0 = np.random.default_rng(6)
        fa = np.cumsum(np.interp(np.arange(220), np.linspace(0, 219, 26), R0.uniform(.55, 1.5, 26)))
        fa = fa / fa[-1] * 2 * np.pi * 21
        pli = lambda th, y, t: (.004 + .016 * (1 - t)) * np.sin(np.interp((th % (2 * np.pi)) / (2 * np.pi) * 220, np.arange(220), fa)) * (1 - .75 * np.exp(-(((th + np.pi) % (2 * np.pi) - np.pi) / .55) ** 2))
        manto(c, p, r, f'{CA}pa_{cual}_falda.npz', lambda W, V: (bra(c, W) + man(c, W) < .3) & (V[:, 1] < cin + .06), lambda th: 0 * th + cin, lambda th: 0 * th + .115, .030, pli, na=300, ny=100, cae=.13, cuadros=34, masa=.8, dobla=1.4, crece=-.01, propio=0,
              sujeta=lambda co: (co[:, 2] > .955) * 1.0)


LARGO_S, NX_S, NZ_S = 2.50, 250, 31                                          # la khata: metros y puntos de la malla


def palma(c, l):
    """dónde se apoya la seda en una mano: el hueco de la palma → (x, y de la piel, z)"""
    b = .45 * c.punto(f'wrist.{l}') + .55 * c.punto(f'finger3-1.{l}')
    P = c.piel(slice(0, 13380))
    k = np.hypot(P[:, 0] - b[0], P[:, 2] - b[2]) < .022
    return np.array((b[0], np.quantile(P[k & (np.abs(P[:, 1] - b[1]) < .05), 1], .97), b[2]))


def seda_lisa(z0):
    """tensa y de canto, con los pliegues de haber estado doblada: vista de frente es una línea"""
    x = np.linspace(-LARGO_S / 2, LARGO_S / 2, NX_S)
    u = np.linspace(0, 1, NZ_S)
    f = u * 5.0                                                              # cinco dobleces
    zig = np.abs((f % 2) - 1) * 2 - 1
    r = np.random.default_rng(3)
    abre = ss(.95, 1.25, np.abs(x))                                          # hacia las puntas, más suelta
    X_, U_ = np.meshgrid(x, u, indexing='ij')
    z = z0 + (U_ - .5) * (.030 + .10 * abre[:, None]) + zig[None] * (.024 + .006 * np.sin(x * 5)[:, None]) * (1 - .6 * abre[:, None])
    y = YL + (U_ - .5) * .012 + .0015 * np.sin(X_ * 23 + U_ * 9)
    P = np.stack([X_, y, z], -1).reshape(-1, 3)
    g = np.arange(NX_S * NZ_S).reshape(NX_S, NZ_S)
    F = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
    return P, F.tolist()


def cose_seda(q, fps=25.0):
    from telar import _anima, choca
    ini = time.time()
    c = q.c
    ts = np.arange(SUELTA, q.t1 + .001, .1)
    idx, Fc = recorta(c.V, c.G['body'], np.zeros(len(c.V), bool))
    brz = bra(c, c.W[idx]) + man(c, c.W[idx]) > .3                            # solo hacen falta los brazos y las manos
    q.pose(SUELTA)
    pa = {l: palma(c, l) for l in 'LR'}
    print('palmas', {l: v.round(3) for l, v in pa.items()}, flush=True)
    P, F = seda_lisa(.5 * (pa['L'][2] + pa['R'][2]))
    pin = np.zeros(len(P))
    for l in 'LR':
        pin = np.maximum(pin, ss(.034, .020, np.abs(P[:, 0] - pa[l][0])))
    pos, cu_, cuando = [], [], []
    w = ss(-.12, .12, P[:, 0])[:, None]
    tt = np.arange(SUELTA, q.t1 + .001, .08)
    for t in tt:
        q.pose(t)
        d = {l: palma(c, l) - pa[l] for l in 'LR'}
        for l in 'LR':
            d[l][1] = q.alza(t) - q.alza(SUELTA)
        pos.append(P + d['L'] * w + d['R'] * (1 - w))
        cu_.append(c.piel(idx)); cuando.append(1 + (t - SUELTA) * fps)
    vacia()
    o = nueva('seda', bl(pos[0]), F)
    _anima(o, pos, cuando)
    Fb = [f for f in Fc if all(brz[i] for i in f)]
    choca('brazos', cu_, Fb, cuando, .003, 30)
    guarda = [int(round(1 + (t - SUELTA) * fps)) for t in ts]
    fin = guarda[-1]
    m = tela(o, pin, masa=.16, tenso=9, dobla=.035, crece=0, calidad=6, choque=.004, propio=.0025, fin=fin)
    m.settings.pin_stiffness, m.settings.air_damping = 1.0, 3.2
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, fin
    res = []
    for f in range(1, fin + 1):
        sc.frame_set(f)
        res += [resultado(o)] * guarda.count(f)
    np.savez(f'{CA}pa_khata_seda.npz', P=np.array(res, np.float32), F=np.array(F), R=P, t=ts)
    print('seda', len(P), 'puntos ·', fin, 'fotogramas ·', f'{time.time() - ini:.0f} s', flush=True)


def pon_seda(q, t):
    from telar import de
    P, F, R = de(f'{CA}pa_khata_seda.npz', max(t, SUELTA))
    o = nueva('seda', P, F)
    ma = K.material('seda', (.80, .785, .74), .34, brillo=.5, relieve=((1500, .00012), (160, .0005)), tinte=.03, pelusa=.5)
    nt = ma.node_tree
    b = nt.nodes['Principled BSDF']
    tr, mz, out = nt.nodes.new('ShaderNodeBsdfTranslucent'), nt.nodes.new('ShaderNodeMixShader'), nt.nodes['Material Output']
    tr.inputs['Color'].default_value = (.80, .80, .80, 1)
    mz.inputs[0].default_value = .35
    nt.links.new(b.outputs[0], mz.inputs[1]); nt.links.new(tr.outputs[0], mz.inputs[2]); nt.links.new(mz.outputs[0], out.inputs['Surface'])
    return K.pon(o, ma, 7, 1)


def _borde_chuba(P, F, R, c):
    """el camino del borde que cruza el pecho y la espalda, en el mundo, y sus normales"""
    cam = max((k for k in bordes(F) if R[k, 1].max() > .45), key=lambda k: np.ptp(R[k, 1]))
    P = deblender(P)
    N = normales(P, F)
    k = np.array(cam)
    return P[k], N[k], R[k]


def borrego(P, N, ancho, largo, n, seed=1, color=(.72, .64, .52)):
    """piel de cordero a lo largo de un camino: rizos cortos y apretados"""
    r = np.random.default_rng(seed)
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    k = np.interp(r.random(n) * l[-1], l, np.arange(len(P)))
    i, w = np.minimum(k.astype(int), len(P) - 2), (k % 1)[:, None]
    q = lambda A: A[i] * (1 - w) + A[i + 1] * w
    p, nn, t = q(P), q(N), q(T)
    nn = nn / (np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9)
    b = np.cross(nn, t)
    u = r.uniform(-1, 1, n)
    p = p + b * (u * ancho)[:, None] + nn * (.010 * np.sqrt(np.clip(1 - u ** 2, 0, 1)))[:, None]
    d = nn * (.35 + .65 * np.sqrt(np.clip(1 - u ** 2, 0, 1)))[:, None] + b * (u * .9)[:, None] + r.normal(0, .35, (n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    e = np.cross(d, r.normal(size=(n, 3)))
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    f = np.cross(d, e)
    s = np.linspace(0, 1, 12)[None, :, None]
    L = (r.uniform(.7, 1.25, n) * largo)[:, None, None]
    # los rizos van a mechones: los vecinos giran juntos
    fa = (np.sin(p @ np.array((210., 160., 190.))) * 3 + np.sin(p @ np.array((-140., 230., 120.))) * 3)[:, None, None]
    rz = .0042
    Q = p[:, None] + d[:, None] * s * L + rz * np.sqrt(s) * (np.cos(s * 9 + fa) * e[:, None] + np.sin(s * 9 + fa) * f[:, None]) + np.array((0, -.25, 0)) * s ** 2 * L
    _haz(Q, .00042, np.array(color) * r.uniform(.72, 1.18, (n, 1)), 5, 'borrego', .15, .9)


def _tira(P, N, ancho, alto, m, nom, idx=5):
    V, F = ribete(P, N, ancho, alto)
    return K.pon(nueva(nom, bl(V), F), m, idx, 1)


def viste_p(q, cual, t, manos=True):
    from telar import de
    c = q.c
    s = QUIEN['drokpa']
    seda = K.material('blusa', (.47, .040, .150), .42, brillo=.45, relieve=((900, .0003), (60, .0012)), tinte=.14, pelusa=.35)
    P, F, R = de(f'{CA}pa_{cual}_blusa.npz', t)
    P = alisa_borde(P, F)
    bajo = (R[:, 1] < orilla_chuba(R) - .030) & (np.abs(R[:, 0]) < .19)                       # lo que tapa la chuba no hace falta coserlo
    mu = np.linalg.norm(R - c.cab['wrist.L'], axis=1)
    bajo |= (R[:, 0] > .155) & (mu > .085)
    F = [f for f in F if not all(bajo[i] for i in f)]
    o = nueva('blusa', P, F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .002
    K.pon(o, seda, 4, 1)
    # el cuello de la blusa, vuelto, y el puño derecho
    cu = c.punto('neck01')
    a = np.linspace(0, 2 * np.pi, 61)
    pi_ = c.piel(slice(0, 13380))
    ar = cKDTree(pi_)
    eje = c.punto('neck02') - cu
    eje /= np.linalg.norm(eje)
    u = np.cross(eje, X); u /= np.linalg.norm(u)
    lat = np.cross(u, eje)
    aro = []
    for h, ra in ((.030, .004), (.052, .010), (.060, .015), (.048, .024), (.018, .030)):
        d_ = np.stack([np.sin(k) * lat - np.cos(k) * u for k in a])
        b = cu + eje * h
        rr = []
        for v in d_:
            w = pi_ - b
            k = (np.abs(w @ eje) < .010) & ((w @ v) > .75 * np.linalg.norm(w, axis=1)) & (np.linalg.norm(w, axis=1) < .13)
            rr.append((w[k] @ v).max() if k.any() else .06)
        rr = np.convolve(np.r_[rr[-9:-1], rr, rr[1:9]], np.ones(9) / 9, 'same')[8:-8]
        aro.append(b + d_ * (rr + ra)[:, None] + eje * (.006 * np.sin(a * 2 + 1)[:, None] - (.012 * np.exp(-((a - np.pi) / .35) ** 2))[:, None]))
    V = np.concatenate(aro)
    n = len(a)
    Fq = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(4) for j in range(n - 1)]
    o = nueva('cuello', bl(V), Fq)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .0022
    K.pon(o, seda, 4, 2)
    # la chuba, su borde de cordero y la manga con la vuelta
    cuero_ = K.material('chuba', (.082, .050, .036), .88, brillo=.12, relieve=((700, .0006), (120, .0018), (24, .005)), tinte=.24, pelusa=.55)
    P, F, R = de(f'{CA}pa_{cual}_chuba.npz', t)
    torso = deblender(P)[np.abs(R[:, 0]) < .24]
    o = nueva('chuba', P, F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .007
    K.pon(o, cuero_, 5, 1)
    Pb, Nb, Rb = _borde_chuba(P, F, R, c)
    k = np.nonzero((Rb[:, 1] > CI_ + .040) & (Rb[:, 0] < .20))[0]
    k = np.split(k, np.nonzero(np.diff(k) > 3)[0] + 1)
    k = max(k, key=len)
    L_ = suave(Pb[k], 9)
    Nn = suave(Nb[k], 9)
    hun = -.085 * ss(CI_ + .150, CI_ + .095, Rb[k, 1])[:, None]                                 # al llegar a la faja se mete por debajo
    borrego(L_ + Nn * (.006 + hun), Nn, .019, .015, 26000, 2)
    _tira(L_ + Nn * (.002 + hun), Nn, .050, .010, K.material('vuelta', (.60, .52, .42), .95, brillo=.05), 'vuelta')
    # la vuelta de la manga izquierda: por donde de verdad acaba la manga
    cam = max((k for k in bordes(F) if R[k, 0].min() > .30), key=len)
    M_ = deblender(P)[cam]
    M_ = suave_c(M_, 7)
    ce = M_.mean(0)
    e = c.punto('wrist.L') - c.punto('lowerarm02.L')
    e /= np.linalg.norm(e)
    Na = M_ - ce
    Na -= e * (Na @ e)[:, None]
    ra = np.linalg.norm(Na, axis=1, keepdims=True)
    Na /= ra
    M_ = ce + Na * (.45 * ra + .55 * np.minimum(ra, .062)) + e * ((M_ - ce) @ e)[:, None] * .6
    M_, Na = np.vstack([M_, M_[:2]]), np.vstack([Na, Na[:2]])
    borrego(M_ - e * .012 + Na * .004, Na, .027, .014, 22000, 5)
    _tira(M_ - e * .012 + Na * .001, Na, .066, .009, K.material('vuelta', (.60, .52, .42), .95, brillo=.05), 'vuelta')
    # la falda, la faja y el pangden
    d = np.load(f'{CA}pa_{cual}_falda.npz')
    P, F, R = d['P'], d['F'].tolist(), d['R']
    if hasattr(q, 'falda'):
        q.y_falda = ALTO - .022
        P = q.falda(P, R)
    o = nueva('falda', P, F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .006
    K.pon(o, cuero_, 6, 1)
    pangden(P, F, R)
    faja(c, P, R, torso)
    if manos:
        manos_p(c, 'lowerarm' if cual == 'khata' else 'lowerarm02')


def manga_vacia(c):
    """la manga derecha de la chuba, que nadie usa: cuelga por detrás desde la faja, con su vuelta de cordero"""
    a = c.punto('spine05') + np.array((-.150, .030, -.085))
    P = _curva([a, a + (-.075, -.060, -.045), a + (-.115, -.210, -.050), a + (-.100, -.400, -.020), a + (-.110, -.560, .010)], (.052, .066, .070, .066, .072), 40, 28)
    V, F = P if isinstance(P, tuple) else (P, None)
    V = np.asarray(V) + .006 * np.sin(np.asarray(V)[:, 1:2] * 46 + np.asarray(V)[:, :1] * 30) * np.array((1.0, 0, .8))
    o = nueva('manga', bl(V), F)
    K.pon(o, K.material('chuba', (.082, .050, .036), .88, brillo=.12, relieve=((700, .0006), (120, .0018), (24, .005)), tinte=.24, pelusa=.55), 5, 1)
    b = a + np.array((-.110, -.545, .008))
    t = np.linspace(0, 2 * np.pi, 40)
    N = np.stack([np.cos(t), 0 * t, np.sin(t)], 1)
    L = b + N * .070
    borrego(L, N, .030, .015, 9000, 8)
    _tira(L, N, .070, .010, K.material('vuelta', (.60, .52, .42), .95, brillo=.05), 'vuelta')


def suave_c(P, n):
    """lo mismo, en un camino cerrado"""
    k = np.ones(n) / n
    return np.stack([np.convolve(np.r_[P[-(n // 2):, i], P[:, i], P[:n // 2, i]], k, 'valid') for i in range(P.shape[1])], 1)


def suave(P, n):
    k = np.ones(n) / n
    return np.stack([np.convolve(np.r_[[P[0, i]] * (n // 2), P[:, i], [P[-1, i]] * (n // 2)], k, 'valid') for i in range(P.shape[1])], 1)


def faja(c, P, R, bajo=None):
    """varias vueltas de seda azul que ciñen la chuba. bajo: lo que tiene que quedar debajo"""
    B = deblender(P)
    k = np.nonzero(R[:, 2] > .97)[0]
    k = k[np.argsort(R[k, 0])]
    k = k[np.argsort(R[k, 0], kind='stable')]
    y0 = B[k, 1].mean()
    cen = np.array((B[k, 0].mean(), y0, B[k, 2].mean()))
    th = np.linspace(-np.pi, np.pi, 121)
    ra = np.interp(th, R[k, 0], np.linalg.norm((B[k] - cen)[:, [0, 2]], axis=1), period=2 * np.pi)
    if bajo is not None:                                                       # la vuelta pasa por encima de lo que más abulte
        q = bajo - cen
        q = q[(q[:, 1] > -.03) & (q[:, 1] < .115)]
        a_, d_ = np.arctan2(q[:, 0], q[:, 2]), np.hypot(q[:, 0], q[:, 2])
        for i, x in enumerate(th):
            w = np.abs((a_ - x + np.pi) % (2 * np.pi) - np.pi) < .07
            if w.any():
                ra[i] = max(ra[i], min(np.percentile(d_[w], 90), ra[i] + .014))
        ra = np.maximum(ra, np.convolve(np.r_[ra[-7:-1], ra, ra[1:7]], np.ones(7) / 7, 'same')[6:-6])
    ra = np.convolve(np.r_[ra[-13:-1], ra, ra[1:13]], np.ones(13) / 13, 'same')[12:-12]
    di = np.stack([np.sin(th), 0 * th, np.cos(th)], 1)
    m = K.material('faja', (.075, .195, .440), .45, brillo=.4, relieve=((800, .0003), (70, .0015)), tinte=.16, pelusa=.3)
    _tira(cen + di * (ra + .007)[:, None] + Y * .046, di, .168, .004, m, 'faja', 6)          # la primera vuelta, ancha, que no deja ver lo de debajo
    for j, (h, an, f, al) in enumerate(((-.016, .040, .012, 0), (.016, .044, .017, 1.7), (.050, .044, .018, 3.1), (.084, .040, .015, 4.4), (.108, .030, .008, 5.2))):
        L = cen + di * (ra + f + .004)[:, None] + Y * (h + .007 * np.sin(th + al) + .003 * np.sin(3 * th + al * 2))[:, None]
        _tira(L, di, an, .011, m, 'faja', 6)


def pangden(P, F, R, ancho=.60, largo=.56):
    """el delantal de las casadas: tres tiras tejidas y cosidas a lo largo, cuyas franjas no casan de una a otra"""
    B = deblender(P)
    ny, na = 100, 300
    G = B.reshape(ny, na, 3)
    th = R[:, 0].reshape(ny, na)[0]
    o_ = np.argsort(th)
    G, th = G[:, o_], th[o_]
    N = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    from scipy.ndimage import gaussian_filter, map_coordinates
    G = gaussian_filter(G, (3, 6, 0))
    y = R[:, 1].reshape(ny, na)[:, 0]
    u, v = np.meshgrid(np.linspace(-ancho, ancho, 150), np.linspace(0, 1, 160))                    # v: 0 arriba, 1 abajo
    hy = y.max() - .02 - v * largo
    a, b = np.interp(hy, y, np.arange(ny)), np.interp(u * (1 + .10 * v), th, np.arange(na))
    q = np.stack([map_coordinates(G[..., k], [a, b], order=1) for k in range(3)], -1)
    n = np.stack([map_coordinates(N[..., k], [a, b], order=1) for k in range(3)], -1)
    n = n * np.sign((n * np.array((0, 0, 1.0))).sum(-1, keepdims=True) + 1e-9)
    n = np.stack([gaussian_filter(n[..., k], 4) for k in range(3)], -1)
    q = q + n * (.011 + .002 * np.sin(u * 21 + v * 3))[..., None]
    f = np.arange(160 * 150).reshape(160, 150)
    F = np.stack([f[:-1, :-1], f[1:, :-1], f[1:, 1:], f[:-1, 1:]], -1).reshape(-1, 4)
    o = nueva('pangden', bl(q.reshape(-1, 3)), F.tolist())
    ru = os.path.join(CA, 'mh', 'pangden.png')
    franjas(ru)
    uv = np.stack([(u / ancho + 1) / 2, 1 - v], -1).reshape(-1, 2)
    l = o.data.uv_layers.new(name='uv')
    l.data.foreach_set('uv', uv[F].reshape(-1, 2).astype(np.float32).ravel())
    ma = m_foto('pangden', ru, (1, 1, 1), rug=.92, brillo=.10, relieve=.0007, grano=((900, .0004), (120, .0010)))
    ma.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = .4
    o.modifiers.new('g', 'SOLIDIFY').thickness = .003
    K.pon(o, ma, 6, 1)


def franjas(ruta, W=900, H=2400, seed=5):
    """la lana del pangden: franjas finas, ninguna del mismo ancho"""
    r = np.random.default_rng(seed)
    co = np.array([(.54, .044, .20), (.33, .020, .045), (.080, .215, .60), (.030, .090, .32), (.62, .56, .44), (.045, .250, .215), (.62, .235, .040), (.115, .030, .115), (.70, .33, .40), (.040, .045, .070)])
    a = np.zeros((H, W, 3), np.float32)
    # una sola pieza larga de telar, cortada en tres: por eso los colores son los mismos y no casan
    y, L = 0, []
    while y < H * 3.4:
        h = int(r.choice([16, 24, 34, 50, 72], p=[.28, .27, .22, .15, .08]))
        L.append((y, y + h, int(r.choice(len(co), p=np.array((.20, .13, .14, .09, .13, .09, .08, .05, .05, .04))))))
        y += h
    pieza = np.zeros((int(H * 3.4), 3), np.float32)
    ant = -1
    for y0, y1, k in L:
        k = (k + 1) % len(co) if k == ant else k
        pieza[y0:y1] = co[k]
        ant = k
    for j, d in enumerate((0, int(H * 1.13), int(H * 2.29))):
        x0, x1 = W * j // 3, W * (j + 1) // 3
        a[:, x0:x1] = pieza[d:d + H][:, None]
    a *= (1 + .10 * r.standard_normal((H, 1, 1)) + .05 * r.standard_normal((1, W, 1))) * (1 + .10 * r.standard_normal((H, W, 1)))
    for j in (1, 2):
        x = W * j // 3
        a[:, x - 3:x + 3] *= .30
    a[:, :10] = a[:, -10:] = co[0] * .8
    b = np.where(np.clip(a, 0, 1) <= .0031308, 12.92 * a, 1.055 * np.clip(a, 1e-9, 1) ** (1 / 2.4) - .055)
    cv2.imwrite(ruta, (np.clip(b, 0, 1) * 255).astype(np.uint8)[..., ::-1])


def manos_p(c, hasta='lowerarm'):
    """las dos manos: piel fotografiada, nudillos y pliegues; manos que ordeñan, hilan y atan"""
    T, Fu = _uv()
    s = QUIEN['drokpa']['piel']
    for l in 'LR':
        b_ = peso(c, [b for b in c.orden if b.endswith('.' + l) and b.startswith(('finger', 'metacarpal', 'wrist', hasta))]) > .5
        F = [f for f in Fu if all(b_[i] for i, _ in f)]
        ids = np.unique([i for f in F for i, _ in f])
        q = {int(a): k for k, a in enumerate(ids)}
        V, W = c.V[ids].copy(), c.W[ids]
        dom, C = W.argmax(1), np.ones((len(ids), 3))
        for f in (1, 2, 3, 4, 5):
            for k in (1, 2, 3):
                b = f'finger{f}-{k}.{l}'
                a_, z_ = c.cab[b], c.col[b]
                L = np.linalg.norm(z_ - a_)
                i = np.flatnonzero(dom == c.ib[b])
                t = np.clip((V[i] - a_) @ (z_ - a_) / L ** 2, -.1, 1.1)
                eje = a_ + t[:, None] * (z_ - a_)
                nudo = np.maximum(np.exp(-(t * L / .0085) ** 2) * (k > 1), np.exp(-((1 - t) * L / .0085) ** 2) * (k < 3))
                V[i] = eje + (V[i] - eje) * (.97 + .06 * nudo)[:, None]
                C[i] *= 1 + (np.array((1.00, .80, .74)) - 1) * (.65 * nudo + .35 * (k == 3) * t.clip(0, 1))[:, None]
        o = nueva('mano', bl(c.piel(V=V, W=W)), [[q[i] for i, _ in f] for f in F])
        con_uv(o, F, T)
        K.colorea(o, C, 'mancha')
        K.pon(o, m_foto('piel_mano', deb(s['foto']), tuple(np.array(s['tinte']) * (.98, .95, .92)), rug=.52, sss=.18, brillo=.36, relieve=.0020, mancha='mancha', grano=((1100, .0003), (320, .0005))), 2, 3)


def collar_p(c, cual, t):
    """ámbar, coral y turquesa: lo que se lleva puesto es lo que se tiene"""
    from telar import de
    P, F, _ = de(f'{CA}pa_{cual}_blusa.npz', t)
    P2, F2, _ = de(f'{CA}pa_{cual}_chuba.npz', t)
    A = np.vstack([deblender(P), deblender(P2)])
    G = F + [[i + len(P) for i in f] for f in F2]
    o = c.punto('neck01') + np.array((0, .03, .06))
    TU, CO, PL, AM = K.material('turquesa', (.050, .330, .320), .35, brillo=.5, relieve=((260, .0009),), tinte=.3), K.material('coral', (.50, .060, .030), .32, brillo=.5, tinte=.2), K.material('plata', (.60, .58, .54), .30, brillo=.7, metal=1.0, relieve=((400, .0005),)), K.material('ambar', (.58, .270, .050), .30, brillo=.5, tinte=.25, sss=.2)
    for an, ca, serie in ((.066, .105, 'ccctccccpccctcccc'), (.082, .185, 'cctaccaPaccatcc')):
        a = np.linspace(-1, 1, 110)
        q = o + np.c_[an * np.sin(a * 1.5), -ca * np.cos(a * 1.5) ** 1.25 + .030, 0 * a]
        S_, N_ = sobre(A, G, q, np.array((0, .15, -1.0)), .30)
        if len(S_) < 20:
            continue
        S_, N_ = suave(S_, 9), suave(N_, 9)
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S_, axis=0), axis=1))]
        ra = dict(c=.0042, t=.0062, p=.0050, a=.0100, P=.0135)
        an_ = np.array([ra[k] * (1.9 if k != 'P' else 2.0) for k in serie])
        esc = min(1.25, l[-1] / an_.sum())
        z = (np.cumsum(an_) - an_ / 2) * esc + (l[-1] - an_.sum() * esc) / 2
        V0, F0 = [], []
        for zz, k in zip(z, serie):
            b = np.array([np.interp(zz, l, S_[:, i]) for i in range(3)])
            n = np.array([np.interp(zz, l, N_[:, i]) for i in range(3)])
            b = b + n * ra[k] * 1.0
            u, v = np.meshgrid(np.linspace(0, np.pi, 13), np.linspace(0, 2 * np.pi, 21)[:-1], indexing='ij')
            es = dict(c=(1, 1.05, 1), t=(1.05, .85, .8), p=(1, .7, 1), a=(1.02, .92, .95), P=(1.0, 1.0, .32))[k]
            V = b + ra[k] * np.stack([np.sin(u) * np.cos(v), np.cos(u), np.sin(u) * np.sin(v)], -1).reshape(-1, 3) * es
            g = np.arange(13 * 20).reshape(13, 20)
            Fq = np.stack([g[:-1], np.roll(g[:-1], -1, 1), np.roll(g[1:], -1, 1), g[1:]], -1).reshape(-1, 4)
            K.pon(nueva('cuenta', bl(V), Fq.tolist()), dict(c=CO, t=TU, p=PL, a=AM, P=PL)[k], 5, 1)
            if k == 'P':                                                       # la caja de plata, con su turquesa
                V = b + n * .004 + ra['t'] * .9 * np.stack([np.sin(u) * np.cos(v), np.cos(u), np.sin(u) * np.sin(v)], -1).reshape(-1, 3) * (1, 1, .6)
                K.pon(nueva('cuenta', bl(V), Fq.tolist()), TU, 5, 1)


# ------------------------------------------------------------------ la luz
def luces(q='cara', g=None):
    if g is not None:                                                          # en la orilla manda el sol de la escena, girado a los ejes de ella
        from tienda import LUZ_O
        bg = bpy.context.scene.world.node_tree.nodes['Background'].inputs
        bg[0].default_value, bg[1].default_value = LUZ_O['cielo']
        sol(g @ np.array(LUZ_O['d'], float), LUZ_O['fuerza'], LUZ_O['color'], .8)
        sol(g @ np.array((.2, .55, -.8)), .55, (.62, .76, 1.0), 20.0)             # lo que devuelve el agua
        return
    bg = bpy.context.scene.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.26, .40, .72, 1), .42
    sol((-.62, -.50, -.60), 4.4, (1.0, .82, .62), 1.0)                          # el sol bajo de la tarde, desde arriba a la derecha del cuadro
    sol((.75, -.10, .65), 1.6, (.55, .72, 1.0), 8.0)                            # el lago, por detrás, a la izquierda
    sol((.30, .60, -.75), .7, (.72, .82, 1.0), 20.0)                            # y desde abajo, lo que devuelve la seda


def ensena(ruta_exr, jpg, expo=1.15, fondo=(24, 34, 62)):
    import revela
    C, I, Z_ = revela.lee(ruta_exr)
    al = np.clip(C[..., 3:4], 0, 1)
    cv2.imwrite(jpg, np.clip(revela.tono(np.where(al > .02, C[..., :3] / np.maximum(al, .02), 0), expo) * al + np.array(fondo) * (1 - al), 0, 255)[..., ::-1].astype(np.uint8), [1, 92])


def arma(q, cual, t):
    """la escena de Blender en el instante t"""
    q.pose(t)
    vacia()
    luces(cual, getattr(q, 'g', None))
    o = ojos_c(q.c)
    malla = rostro_p(q.c, q.mira(t, o))
    peinado(q.c, malla)
    pendientes(q.c)
    viste_p(q, cual, t)
    collar_p(q.c, cual, t)
    if cual == 'khata':
        pon_seda(q, t)
    else:
        from piezas import bota
        for l in 'LR':
            bota(q.c, l)
        for x in [x for x in bpy.data.objects if x.name.startswith('crampon')]:                 # las botas, sin los hierros
            bpy.data.objects.remove(x, do_unlink=True)
        manga_vacia(q.c)
    k = q.cam
    camara(k['ojo'], k['mira'], k['lente'], k['W'], k['H'], k.get('corr', (0, 0)))
    return malla


def toma_p(cual, t, ruta, muestras=20):
    """malla (.npz) y, si hay muestras, color (.exr) de un instante"""
    t0 = time.time()
    q = POSES[cual]()
    arma(q, cual, t)
    exporta(ruta + '.npz', q.cam)
    if muestras:
        marco(ruta + '.npz')
        pases(ruta + '.exr', muestras)
    print(os.path.basename(ruta), f'{time.time() - t0:.0f} s', flush=True)


def nombre(cual, t):
    return f'{CA}tomas/{cual}_{int(round(t * (1000 if cual == "camina" else 100))):05d}'


def tomas(cual, ts, muestras=0, quita=()):
    """muchos instantes seguidos, sin volver a arrancar"""
    q = POSES[cual]()
    for t in ts:
        r = nombre(cual, t)
        if os.path.exists(r + ('.exr' if muestras else '.npz')):
            continue
        i = time.time()
        arma(q, cual, t)
        exporta(r + '.npz', q.cam)
        if muestras:
            marco(r + '.npz')
            pases(r + '_.exr', muestras)
            os.replace(r + '_.exr', r + '.exr')
        print(os.path.basename(r), f'{time.time() - i:.0f} s', flush=True)


if __name__ == '__main__':
    t0 = time.time()
    if sys.argv[1] == 'tomas':                                                  # tomas khata 72.2:80.8:.2 [muestras]
        a, b, d = (float(x) for x in sys.argv[3].split(':')) if ':' in sys.argv[3] else (0, 0, 0)
        tomas(sys.argv[2], np.arange(a, b + 1e-6, d) if d else [float(x) for x in sys.argv[3].split(',')], int(sys.argv[4]) if len(sys.argv) > 4 else 0)
    elif sys.argv[1] == 'cara':
        c = Cuerpo(QUIEN['drokpa']['formas'])
        c.nombre = 'drokpa'
        p = base_pose()
        c.posa(p, 1.0, np.array((0, ALTO, 0)))
        o = ojos_c(c)
        vacia()
        luces()
        malla = rostro_p(c, tuple(o + np.array((-.15, -.10, 2.0))))
        peinado(c, malla)
        pendientes(c)
        a = np.radians(float(sys.argv[3]) if len(sys.argv) > 3 else 0)
        camara(tuple(o + np.array((np.sin(a) * 1.7, -.02, np.cos(a) * 1.7))), tuple(o + (0, -.015, 0)), 175, 900, 900)
        pases(CA + 'pa_cara.exr', 24)
        ensena(CA + 'pa_cara.exr', sys.argv[2])
    elif sys.argv[1] == 'cose':
        cose(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    elif sys.argv[1] == 'mira':
        cual, t = sys.argv[2], float(sys.argv[3])
        arma(POSES[cual](), cual, t)
        bpy.context.scene.render.resolution_percentage = int(os.environ.get('ESC', 60))
        print('vestida', round(time.time() - t0), 's', flush=True)
        pases(CA + f'pa_mira_{cual}_{t:.2f}.exr', 16)
        ensena(CA + f'pa_mira_{cual}_{t:.2f}.exr', sys.argv[4])
    elif sys.argv[1] == 'toma':
        toma_p(sys.argv[2], float(sys.argv[3]), sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 20)
    elif sys.argv[1] == 'huesos':
        huesos(sys.argv[2], [float(x) for x in sys.argv[3].split(',')], sys.argv[4])
    print('hecho', round(time.time() - t0), 's')
