"""cordadas.py — quienes pasan por encima de la orilla: los diez de 1964, los dos de 1987, los tres de 1999 y los dos de 2016.

Son interpretaciones, no retratos. La web dice quiénes fueron, qué hicieron y qué día; no cómo iban vestidos. A los de 1999 y 2016 solo se los ve de espaldas.

    python cordadas.py huesos cual t1,t2…  salida.jpg       la postura, en gris y al momento
    python cordadas.py cose cual [pantalon|anorak]          la ropa, simulada durante todo el gesto
    python cordadas.py mira cual t salida.jpg [acimut]      una prueba de cerca, a la luz de su escena
    python cordadas.py tomas cual [muestras]                 las claves de su cinta: malla y color
"""
import os
import sys
import time

from montanero import *

AS, AV = F_ + 'asian-male-young', F_ + 'asian-male-old'
CARA_A = {'head/head-round': .25, **lados('cheek/%s-cheek-bones-incr', .60), 'nose/nose-scale-horiz-incr': .25, 'nose/nose-flaring-incr': .20, **lados('eyes/%s-eye-epicanthus-in', .35), **lados('eyes/%s-eye-eyefold-down', .30)}
PIEL_A = dict(foto=f_('middleage'), tinte=(.690, .455, .320), sangre=1.1, sombra=.35, relieve=.0014)
VELLO_A = (.30, .0040, (.030, .022, .018))
as_ = lambda j, u=.8, **k: {AS: j, AV: 1 - j, UM: u, UV_: 1 - u, **CARA_A, **k}
base_a = dict(edad=.55, piel=PIEL_A, vello=VELLO_A, iris=(.045, .026, .015), gesto=FRIO(JawDrop=.10), bufanda=None)
# 1964: trajes acolchados y anoraks de loneta, gorros de lana, gafas redondas, piolet de madera y mochila de lona
QUIEN['c64a'] = dict(base_a, formas=as_(.8), ropa='pluma', anorak=(.060, .100, .230), pantalon=(.050, .075, .165), gorro=(.42, .07, .05), guante=(.27, .17, .09), polaina=(.34, .30, .21), piolet='madera', mochila='lona', gafas=0.0)
QUIEN['c64b'] = dict(base_a, formas=as_(.45, .5), ropa='algodon', anorak=(.150, .150, .085), pantalon=(.085, .080, .070), gorro=(.17, .115, .070), bufanda=(.40, .075, .045), guante=(.25, .16, .09), polaina=(.30, .27, .20), piolet='madera', mochila='lona', gafas=0.0)
QUIEN['c64c'] = dict(base_a, formas=as_(.65, .9), ropa='pluma', anorak=(.300, .095, .045), pantalon=(.075, .060, .055), gorro=(.33, .31, .26), guante=(.27, .17, .09), polaina=(.24, .22, .17), piolet='madera', mochila='lona', gafas=0.0)
QUIEN['c64d'] = dict(base_a, formas=as_(.55, .7), ropa='algodon', anorak=(.115, .170, .260), pantalon=(.12, .10, .08), gorro=(.10, .12, .16), bufanda=(.42, .33, .18), guante=(.22, .14, .08), polaina=(.36, .31, .22), piolet='madera', mochila='lona', gafas=0.0)
# 1987: pluma de los ochenta, capucha puesta, gafas de ventisca
_k = dict(QUIEN['kurt57'], ropa='pluma', bufanda=None, vello=(.95, .009, (.075, .050, .032)), edad=.9)
QUIEN['p87a'] = dict(_k, anorak=(.420, .055, .040), pantalon=(.050, .075, .200), gorro=(.05, .05, .07), guante=(.035, .040, .055), polaina=(.07, .09, .22), piolet=(.34, .05, .04), mochila=(.060, .080, .210), mascara=(.05, .10, .16), capucha=True, gafas=0.0)
QUIEN['p87b'] = dict(_k, formas=dict(QUIEN['buhl57']['formas']), anorak=(.055, .120, .330), pantalon=(.045, .060, .120), gorro=(.40, .30, .08), guante=(.16, .06, .04), polaina=(.36, .10, .05), piolet=(.06, .10, .30), mochila=(.360, .100, .040), mascara=(.30, .10, .03), capucha=True, gafas=0.0)
# 1999: de espaldas, con los esquís a cuestas
_e = dict(QUIEN['kurt57'], ropa='algodon', bufanda=None)
QUIEN['e99a'] = dict(_e, anorak=(.400, .260, .050), pantalon=(.045, .050, .065), gorro=(.05, .08, .20), guante=(.04, .04, .05), polaina=(.05, .055, .07), mochila=(.060, .110, .280), esquis=(.38, .07, .05), baston=True, gafas=1.0)
QUIEN['e99b'] = dict(_e, formas=dict(QUIEN['buhl57']['formas']), anorak=(.055, .150, .300), pantalon=(.050, .055, .070), gorro=(.42, .10, .05), guante=(.05, .05, .06), polaina=(.05, .055, .07), mochila=(.330, .075, .040), esquis=(.07, .20, .34), baston=True, gafas=1.0)
QUIEN['e99c'] = dict(_e, anorak=(.330, .060, .050), pantalon=(.050, .055, .070), gorro=(.30, .28, .22), guante=(.05, .05, .06), polaina=(.05, .055, .07), mochila=(.080, .085, .095), esquis=(.40, .30, .07), baston=True, gafas=1.0)
# 2016
QUIEN['s16a'] = dict(_e, anorak=(.430, .130, .035), pantalon=(.040, .045, .060), gorro=(.05, .06, .08), guante=(.04, .04, .05), polaina=(.045, .05, .065), mochila=(.070, .080, .100), baston=True, gafas=1.0)
QUIEN['s16b'] = dict(_e, formas=dict(QUIEN['buhl57']['formas']), anorak=(.045, .230, .260), pantalon=(.045, .050, .065), gorro=(.40, .07, .05), guante=(.04, .04, .05), polaina=(.045, .05, .065), mochila=(.300, .080, .040), baston=True, gafas=1.0)

llano = lambda x, z: 0.0 * x
PM, DI = 180.0, 26.0                                                          # píxeles por metro y distancia de la cámara de cada cinta


def cam_de(x0=0.0, W=620, H=520, alto=1.0):
    f = PM * DI
    return dict(W=W, H=H, ojo=(x0, alto, DI), mira=(x0, alto, 0.0), lente=f / W * 36)


class Anda(Marcha):
    """un ciclo exacto: dos pasos, en llano. gira: hacia dónde vuelve la cabeza mientras anda; pronto: cuánto antes levanta el bastón quien va a zancadas largas"""

    def __init__(self, quien, T=1.4, L=.40, lean=13, rumbo=90, gira=0.0, pronto=0.0, **k):
        super().__init__(quien, llano, 0, 0, rumbo, L=L, T=T, t0=0, lean=lean, **{**dict(cabeza=0, apoyo='R', manos=1), **k})
        self.gira, self.pronto = gira, pronto

    def estado(self, t):
        e = dict(super().estado(t), gira=self.gira)
        if self.pronto:
            g = (t - self.t0) / self.T + self.pronto
            m = np.floor(g / 2) * 2
            ade = s1(0, .30 + self.pronto, g - m)
            x, z, ru = self.via((m - 2 + 2 * ade) * self.L + .50)
            e['punta'] = np.array((x, -.07 + .10 * np.sin(np.pi * ade), z)) + self.eje(ru + 90) * .25 * (-1 if self.apoyo == 'R' else 1)
        return e


class Quieto(DePie):
    """de espaldas, mirando a la pared: respira, y de vez en cuando vuelve un poco la cabeza hacia el otro"""

    def __init__(self, quien, rumbo, mira=0.0, fase=0.0, **k):
        super().__init__(quien, llano, 0.0, 0.0, rumbo, fase=fase, **{**dict(lean=3, cabeza=-9, apoyo='R', piolet=(.26, .22), alto=.985), **k})
        self.g_ = mira if callable(mira) else (lambda t, m=mira: m)


class Llega(Marcha):
    """llega andando, junta los pies y se queda. n: pasos; para: cuándo se detiene"""

    def __init__(self, quien, para, n=5, T=.7, L=.52, rumbo=-124, baja=(1.0, 2.2), **k):
        self.cf = k.pop('cabeza_fin', 20)                                       # cómo acaba la cabeza: positivo, baja; negativo, mira arriba
        super().__init__(quien, llano, 0, 0, rumbo, L=L, T=T, t0=para - n * T, **{**dict(lean=9, cabeza=0, apoyo='R', manos=1), **k})
        d = self.eje(rumbo)
        self.x0, self.z0 = -d[0] * n * L, -d[2] * n * L                       # para que acabe en el cero
        self.N, self.para, self.baja = n, para, baja

    def estado(self, t):
        N, L = self.N, self.L
        f_ = (t - self.t0) / self.T
        e = super().estado(min(t, self.para - 1e-4))
        n = int(np.floor(f_))
        f = f_ - n if n <= N else 1.0                                          # el paso N junta los pies
        m = min(n, N)
        tope = lambda s: min(s, N * L)
        la = {'L': self.ancho * 1.15, 'R': -self.ancho * 1.15}

        def en(s, l):
            x, z, g = self.via(s)
            return np.array((x, 0, z)) + self.eje(g + 90) * l
        quieto, vuela = ('L', 'R') if m % 2 == 0 else ('R', 'L')
        u = s1(.10, .62 if m == N else .50, f)
        e['pies'][quieto] = (en(tope(m * L), la[quieto]), 0.0, self.rumbo)
        a, b = (m - 1) * L, tope((m + 1) * L)
        q = en(a + (b - a) * u, la[vuela])
        e['pies'][vuela] = (q + (0, np.sin(np.pi * u) * (.105 if m < N else .06), 0), 26 * np.sin(np.pi * min(1, u * 1.6)) * (u < .62), self.rumbo)
        k = s1(self.para - .9 * self.T, self.para + .35, t)
        res = np.sin(2 * np.pi * t / 3.4)
        fin = en(N * L - .02, 0) + (0, self.tob + self.Lp * .975 + .004 * res, 0)
        e['cadera'] = e['cadera'] * (1 - k) + fin * k
        e['lean'] = e['lean'] * (1 - k) + (3 + 1.2 * res) * k
        c = s1(self.para + self.baja[0], self.para + self.baja[1], t)              # y entonces baja la cabeza
        e['cabeza'] = self.cf * c * k
        e['lean'] += .15 * self.cf * c
        e['res'] = e['res'] * (1 - k) + res * k
        pu = en(N * L + .22, (-1 if self.apoyo == 'R' else 1) * .27) - (0, .05, 0)
        e['punta'] = e['punta'] * (1 - k) + pu * k
        return e


class Parte(Quieto):
    """alguien parado que se va: levanta la cabeza, abre un pie, gira sobre él y echa a andar. El cuerpo se marcha antes que la mirada.
    sale: cuándo apoya el pie en la nueva dirección; hacia: su rumbo; queda: hacia dónde sigue mirando"""

    def __init__(self, quien, rumbo, sale, hacia, T=.9, L=.54, queda=148.0, **k):
        super().__init__(quien, rumbo, **k)
        self.sale, self.queda = sale, queda
        w = self.w = Anda(quien, T=T, L=L, lean=11, rumbo=hacia, cabeza=5, pronto=.40)
        self.p0 = {l: v[0].copy() for l, v in super().estado(sale)['pies'].items()}
        dw, la = self.eje(hacia), self.eje(hacia + 90)
        self.rp = self.p0['R'] + dw * .17                                      # donde cae el pie que se abre
        c = self.rp + la * w.ancho - dw * L
        w.x0, w.z0, w.t0 = c[0], c[2], sale - T                              # y desde ahí, el andar de siempre

    def estado(self, t):
        ta, w = self.sale, self.w
        e = super().estado(t)
        if t <= ta - 1.15:
            return e
        m = w.estado(max(t, ta + 1e-4))
        k = s1(ta - .55, ta + .30, t)
        r0, r1 = self.rumbo, w.rumbo
        ru = r0 + (r1 - r0) * s1(ta - .55, ta + .25, t)
        # los pies: se abre el derecho; el izquierdo gira sobre la punta y da el primer paso
        u = s1(ta - .50, ta - .02, t)
        R = (self.p0['R'] * (1 - u) + self.rp * u + (0, .075 * np.sin(np.pi * u), 0), 12 * np.sin(np.pi * min(1, u * 1.5)) * (u < .67), (r0 - 14) * (1 - u) + r1 * u)
        g = r0 + 14 + (r1 + 34 - r0 - 14) * s1(ta - .45, ta + .10, t)
        f = (t - ta) / w.T
        if f < 0:
            pies = dict(R=R, L=(self.p0['L'], 5 * s1(ta - .30, ta + .05, t), g))
        elif f < 1:
            u = s1(.10, .50, f)
            q = w.via(2 * w.L)
            fin = np.array((q[0], 0, q[1])) + self.eje(r1 + 90) * w.ancho
            pies = dict(R=m['pies']['R'], L=(self.p0['L'] * (1 - u) + fin * u + (0, .105 * np.sin(np.pi * u), 0), 5 * (1 - u) + 26 * np.sin(np.pi * min(1, u * 1.6)) * (u < .62), g * (1 - u) + r1 * u))
        else:
            pies = m['pies']
        ca = e['cadera'] * (1 - k) + m['cadera'] * k - self.eje(ru + 90) * -.028 * np.sin(np.pi * s1(ta - .75, ta + .05, t))
        pu = e['punta'] * (1 - s1(ta - .45, ta + .05, t)) + m['punta'] * s1(ta - .45, ta + .05, t) + (0, .11 * np.sin(np.pi * s1(ta - .45, ta + .05, t)), 0)
        al = s1(ta - 1.15, ta - .45, t)                                        # primero, la cabeza
        mi = r0 + (self.queda - r0) * s1(ta - .20, ta + 1.1, t)                # la mirada se queda donde estaba
        gi = mi - ru
        gi = 44 * np.tanh(gi / 44)
        return dict(pies=pies, cadera=ca, punta=pu, lean=e['lean'] * (1 - k) + m['lean'] * k, rumbo=ru, res=e['res'] * (1 - k) + m['res'] * k,
                    cabeza=(e['cabeza'] * (1 - al) + 1.0 * al) * (1 - k) + w.cabeza * k, gira=gi, torso=9 * np.sin(np.pi * s1(ta - .55, ta + .9, t)), ladea=e['ladea'])


# ------------------------------------------------------------------ el equipo
def sitio_espalda(c):
    esp = c.V[(np.abs(c.V[:, 0]) < .05) & (np.abs(c.V[:, 1] - .36) < .06)][:, 2].min()
    return c.Rg['spine03'], c.Tg['spine03'] + c.raiz, esp


def macuto(c, col, seed=3):
    """una mochila de montaña: cuerpo, tapa y correas"""
    R, T, esp = sitio_espalda(c)
    r = np.random.default_rng(seed)

    def bulto(ce, t, e, n=(48, 34), arr=.010):
        a, b = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, n[1]), np.arange(n[0]) / n[0] * 2 * np.pi, indexing='ij')
        f = lambda x, p: np.sign(x) * np.abs(x) ** p
        V = np.stack([f(np.cos(a), e) * f(np.cos(b), e), f(np.sin(a), e), f(np.cos(a), e) * f(np.sin(b), e)], -1).reshape(-1, 3)
        q = sum(np.sin(V @ g + r.random() * 6) for g in r.normal(size=(6, 3)) * 11) / 6
        V = V * np.asarray(t) / 2 * (1 + .09 * q[:, None]) + arr * np.abs(np.sin(V[:, 1] * 6 + 3 * q))[:, None] * V * .5
        return V + ce, [[i * n[0] + j, i * n[0] + (j + 1) % n[0], (i + 1) * n[0] + (j + 1) % n[0], (i + 1) * n[0] + j] for i in range(n[1] - 1) for j in range(n[0])]
    lo = lambda V: bl(np.asarray(V) @ rot(Y, 180).T @ R.T + np.array((0, .335, esp - .125)) @ R.T + T)
    m = K.material('macuto', col, .62, brillo=.3, relieve=((600, .0006), (26, .006)), tinte=.16)
    V, F = K.une([bulto((0, 0, 0), (.33, .60, .25), .55), bulto((0, .315, -.01), (.30, .13, .27), .62)])
    K.pon(nueva('macuto', lo(V), F), m, 5, 1)
    ne = K.material('correa', (.030, .032, .040), .7, brillo=.2)
    for y in (-.13, .10):                                                      # las cinchas que aprietan
        a = np.linspace(0, 2 * np.pi, 60)
        P = np.stack([.172 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .6, y + 0 * a, .132 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .6], 1)
        V, F = K.tubo(P, .0075, 6, False)
        K.pon(nueva('cincha', lo(V), F), ne, 5)


def esquis(c, col, largo=1.78):
    """a los lados de la mochila, y las puntas juntas por encima de la cabeza"""
    R, T, esp = sitio_espalda(c)
    lo = lambda V: bl(np.asarray(V) @ rot(Y, 180).T @ R.T + np.array((0, .335, esp - .125)) @ R.T + T)
    m = K.material('esqui', col, .35, brillo=.5, tinte=.08)
    ne = K.material('fijacion', (.05, .05, .06), .5, brillo=.4)
    s = np.linspace(0, 1, 46)
    for sg in (-1, 1):
        an = np.interp(s, (0, .02, .12, .5, .88, .97, 1), (.052, .072, .080, .064, .094, .074, .018)) / 2     # cola, cintura, espátula
        cu = np.interp(s, (0, .86, .94, 1), (0, 0, .020, .072)) + .012 * np.sin(np.pi * s)                    # la espátula se vuelve hacia arriba
        ce = np.stack([sg * (.195 - .150 * s), -.62 + largo * s, -.02 + cu], 1)
        e = np.gradient(ce, axis=0)
        e /= np.linalg.norm(e, axis=1, keepdims=True)
        la = np.array((sg * .25, 0, 1.0))                                       # de canto casi: la suela mira hacia fuera
        la = la - e * (e @ la)[:, None]
        la /= np.linalg.norm(la, axis=1, keepdims=True)
        no = np.cross(e, la)
        V = np.stack([ce - la * an[:, None] - no * .006, ce + la * an[:, None] - no * .006, ce + la * an[:, None] + no * .006, ce - la * an[:, None] + no * .006], 1).reshape(-1, 3)
        F = [[4 * i + a, 4 * i + (a + 1) % 4, 4 * i + 4 + (a + 1) % 4, 4 * i + 4 + a] for i in range(45) for a in range(4)] + [[0, 1, 2, 3], [180, 183, 182, 181]]
        K.pon(nueva('esqui', lo(V), F), m, 5)
        for a, b in ((.40, .47), (.555, .60)):
            q = ce[int(a * 45)] + no[20] * sg * .025
            V, F = K.caja(q + e[20] * (b - a) * .5 * largo, (.055, (b - a) * largo, .055))
            K.pon(nueva('fijacion', lo(V), F), ne, 5)


def baston(pie, eje, frente):
    """un bastón de esquí: tubo fino, puño y roseta"""
    pie, eje = np.asarray(pie, float), np.asarray(eje, float) / np.linalg.norm(eje)
    m, n = K.material('baston', (.30, .31, .34), .35, brillo=.5, metal=.5), K.material('puno', (.04, .04, .05), .7, brillo=.2)
    V, F = K.tubo(pie + eje * np.linspace(0, .98, 8)[:, None], .0085, 8)
    K.pon(nueva('mango', bl(V), F), m, 5)
    V, F = K.tubo(pie + eje * np.linspace(.86, 1.02, 5)[:, None], .017, 10)
    K.pon(nueva('mango', bl(V), F), n, 5)
    a = np.linspace(0, 2 * np.pi, 24)
    u = np.cross(eje, (0, 0, 1.0)); u /= np.linalg.norm(u)
    v = np.cross(eje, u)
    V, F = K.tubo(pie + eje * .07 + .045 * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v), .004, 6, False)
    K.pon(nueva('mango', bl(V), F), n, 5)


# ------------------------------------------------------------------ quién hace qué. claves: los instantes que se pintan
GENTE = {q: dict(clase=lambda q=q, k=k: Anda(q, **k), t0=0.0, t1=5.6, paso=.35, claves=np.arange(2.8, 5.6 - 1e-6, .35), mallas=(5.6,)) for q, k in
         dict(c64a=dict(lean=13), c64b=dict(lean=16, manos=2, L=.38), c64c=dict(lean=11, apoyo='L', L=.41), c64d=dict(lean=15, L=.39)).items()}
GENTE.update({q: dict(clase=lambda q=q, k=k: Anda(q, T=.7, **k), t0=0.0, t1=2.8, paso=.175, claves=np.arange(1.4, 2.8 - 1e-6, .175), mallas=(2.8,)) for q, k in
              dict(p87a=dict(lean=10, L=.50), p87b=dict(lean=13, L=.50, apoyo='L')).items()})
GENTE['e99c_va'] = dict(clase=lambda: Anda('e99c', T=.9, L=.54, lean=11, rumbo=118, cabeza=5, gira=30.0, pronto=.40), t0=0.0, t1=3.6, paso=.225, claves=np.arange(1.8, 3.6 - 1e-6, .225), mallas=(3.6,), quien='e99c')
_mi = lambda a, b, g: (lambda t: g * (s1(a, a + .9, t) - s1(b, b + 1.0, t)))
QT = np.array([0.0, .95, 1.9, 2.85])                                           # una respiración
GENTE['e99a'] = dict(clase=lambda: Quieto('e99a', 172, apoyo='R', cabeza=-12), t0=0.0, t1=3.8, paso=.95, claves=(0.0, 1.9), mallas=QT)
GENTE['e99b'] = dict(clase=lambda: Quieto('e99b', 196, apoyo='L', cabeza=-7, fase=.3), t0=0.0, t1=3.8, paso=.95, claves=(0.0, 1.9), mallas=QT)
GENTE['e99c'] = dict(clase=lambda: Quieto('e99c', 186, apoyo='R', cabeza=-10, fase=.6), t0=0.0, t1=3.8, paso=.95, claves=(0.0, 1.9), mallas=QT)
GENTE['e99s'] = dict(clase=lambda: Quieto('e99c', 176, apoyo='R', cabeza=17, lean=7, fase=.6), t0=0.0, t1=3.8, paso=.95, claves=(0.0, 1.9), mallas=QT, quien='e99c')
GENTE['e99g'] = dict(clase=lambda: Parte('e99c', 176, 40.95, 118, apoyo='R', cabeza=17, lean=7, fase=.6), t0=38.65, t1=42.5, paso=.175, claves=np.arange(39.7, 42.5 + 1e-6, .175), mallas=(), quien='e99c')
GENTE['s16a'] = dict(clase=lambda: Llega('s16a', 51.1, n=5, L=.52, rumbo=-128), t0=47.6, t1=54.6, paso=.175, claves=np.r_[np.arange(47.6, 51.45, .175), 51.8, 52.5, 53.2, 54.2], mallas=np.r_[np.arange(47.6, 53.4, .175), 53.9, 54.4])
GENTE['s16b'] = dict(clase=lambda: Llega('s16b', 51.1 + .33, n=5, L=.50, rumbo=-120, apoyo='L', baja=(.5, 1.5)), t0=47.93, t1=54.6, paso=.175, claves=np.r_[np.arange(47.93, 51.78, .175), 52.1, 52.8, 53.5, 54.4], mallas=np.r_[np.arange(47.93, 53.6, .175), 54.1, 54.5])
#   el final de los dos de 1987: dos pasos más, juntan los pies y se quedan. Kukuczka levanta la cara
for q_, k_ in dict(p87a=dict(lean=10, L=.50, cabeza_fin=-15, baja=(.35, 1.15)), p87b=dict(lean=13, L=.50, apoyo='L', cabeza_fin=7, baja=(.5, 1.3))).items():
    GENTE[q_ + '_fin'] = dict(clase=lambda q=q_, k=k_: Llega(q, 32.2, n=4, T=.7, rumbo=90, **k), t0=29.4, t1=33.9, paso=.175, claves=np.r_[np.arange(30.8, 32.56, .175), 32.9, 33.3, 33.75], mallas=np.r_[np.arange(30.625, 33.5, .175), 33.8], quien=q_)
# la luz de cada escena, en ejes de la cámara: hacia dónde va, fuerza, color, cielo
LUZ = dict(c64=dict(d=(-.70, -.42, -.52), fuerza=4.6, color=(1.0, .84, .64), cielo=(.34, .48, .86), kc=.62),
           p87=dict(d=(-.74, -.30, -.40), fuerza=4.6, color=(1.0, .74, .52), cielo=(.36, .46, .84), kc=.60),
           e99=dict(d=(-.64, -.60, -.44), fuerza=4.4, color=(1.0, .92, .80), cielo=(.40, .54, .88), kc=.70),
           s16=dict(d=(-.66, -.54, -.46), fuerza=4.4, color=(1.0, .88, .72), cielo=(.40, .54, .88), kc=.70))


def crea(cual):
    return GENTE[cual]['clase']()


def alumbra(d, fuerza, color, cielo, kc, blando=.8):
    sol(np.array(d, float), fuerza, color, blando)
    sol((.1, .85, -.5), .55, (.72, .82, 1.0), 40.0)                             # lo que devuelve la nieve
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = (*cielo, 1), kc


def viste(ma, cual, t):
    q = QUIEN[ma.quien]
    p = q.get('piolet')
    orig = K.piolet
    malla = None
    # el piolet lo pone cada época: madera, metal o bastón
    ma_piolet = None
    ropa = q['ropa']
    try:
        QUIEN[ma.quien] = dict(q, piolet=p if isinstance(p, tuple) else (.10, .22, .42))
        ma.pose(t)
        guarda = ma.piolet
        real = ma.pose

        def pose_(t_):
            r = real(t_)
            nonlocal ma_piolet
            ma_piolet, ma.piolet = ma.piolet, None
            return r
        ma.pose = pose_
        malla = viste_marcha(ma, cual, t, mira=None, gaf=q.get('gafas', 1.0), capucha=q.get('capucha', False), crampones=False)
    finally:
        QUIEN[ma.quien] = q
        K.piolet = orig
        ma.__dict__.pop('pose', None)
    if ma_piolet is not None:
        if q.get('baston'):
            baston(*ma_piolet)
        elif p == 'madera':
            K.piolet(*ma_piolet)
        else:
            piolet_moderno(*ma_piolet, col=p)
    mo = q.get('mochila')
    if mo == 'lona':
        R, T, esp = sitio_espalda(ma.c)
        K.mochila(np.array((0, .150, esp - .150)) @ R.T + T, R @ rot(Y, 180))
    elif mo:
        macuto(ma.c, mo)
    if q.get('esquis'):
        esquis(ma.c, q['esquis'])
    return malla


def nombre(cual, t):
    return f'{CA}tomas/{cual}_{int(round(t * 1000)):06d}'


def camara_de(cual):
    ma = crea(cual)
    g = GENTE[cual]
    xs = []
    for t in np.r_[g.get('mallas', g['claves']), g['claves']]:
        ma.pose(float(t))
        xs.append(ma.c.punto('root')[0])
    a, b = min(xs), max(xs)
    return cam_de(.5 * (a + b), W=int(np.ceil(((b - a) * PM + 460) / 20) * 20))


def tomas(cual, muestras=16, parte=(0, 1)):
    os.makedirs(CA + 'tomas', exist_ok=True)
    g = GENTE[cual]
    cam = camara_de(cual)
    cl = {round(float(t), 3) for t in g['claves']}
    ts = sorted(cl | {round(float(t), 3) for t in g.get('mallas', ())})
    for t in ts[parte[0]::parte[1]]:
        r = nombre(cual, t)
        color = muestras and t in cl
        if os.path.exists(r + ('.exr' if color else '.npz')):
            continue
        i = time.time()
        ma = crea(cual)
        vacia()
        viste(ma, cual, t)
        camara(cam['ojo'], cam['mira'], cam['lente'], cam['W'], cam['H'], cam.get('corr', (0, 0)))
        alumbra(**LUZ[cual[:3]])
        exporta(r + '.npz', cam)
        if color:
            marco(r + '.npz')
            pases(r + '_.exr', muestras)
            os.replace(r + '_.exr', r + '.exr')
        print(os.path.basename(r), f'{time.time() - i:.0f} s', flush=True)


if __name__ == '__main__':
    import cv2
    que, cual = sys.argv[1], sys.argv[2]
    if que == 'cose':
        g = GENTE[cual]
        for q in sys.argv[3].split(',') if len(sys.argv) > 3 else ('pantalon', 'anorak'):
            ma = crea(cual)
            pl = QUIEN[ma.quien]['ropa'] == 'pluma'
            cose_marcha(ma, cual, q, g['t0'], g['t1'], g['paso'], fps=15.0 if g['paso'] > .3 else 24.0, **(dict(crece=.045, dobla=.6) if pl else {}))
            asienta_tela(crea(cual), cual, q)
    elif que == 'huesos':
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
        import raster as RA
        k = camara_de(cual)
        ma = crea(cual)
        F = np.array([q for f in ma.c.G['body'] for q in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))])
        cam = RA.CamaraB(k['W'], k['H'], k['ojo'], k['mira'], k['lente'])
        fil = []
        for t in map(float, sys.argv[3].split(',')):
            ma.pose(t)
            im = np.clip(RA.gris(cam, ma.c.piel().astype(np.float32), F, (-.5, .6, .6)), 0, 255).astype(np.uint8).copy()
            cv2.line(im, (0, 440), (k['W'], 440), (255, 255, 255), 1)
            if ma.piolet is not None:
                a, e, _ = ma.piolet
                q = cam.pon(np.array([a, a + e * .9]).astype(np.float32))
                cv2.line(im, tuple(int(v) for v in q[0, :2]), tuple(int(v) for v in q[1, :2]), (120, 200, 255), 2)
            cv2.putText(im, f'{t:.2f}', (8, 24), 0, .7, (255, 255, 255), 2)
            fil.append(im)
        n = max(1, 1900 // k['W'])
        while len(fil) % n:
            fil.append(np.zeros_like(fil[0]))
        cv2.imwrite(sys.argv[4], np.vstack([np.hstack(fil[i:i + n]) for i in range(0, len(fil), n)]))
    elif que == 'mira':
        import revela
        t = float(sys.argv[3])
        t0 = time.time()
        ma = crea(cual)
        vacia()
        viste(ma, cual, t)
        print('vestido', round(time.time() - t0), 's', flush=True)
        a, D = np.radians(float(sys.argv[5]) if len(sys.argv) > 5 else 0), 7.0
        ce = ma.c.punto('spine04') + (0, .10, 0)
        camara(tuple(ce + np.array((np.sin(a) * D, .05, np.cos(a) * D))), tuple(ce), 85, 760, 900)
        alumbra(**LUZ[cual[:3]])
        f = f'{CA}mira_{cual}.exr'
        pases(f, 14)
        C, I, Z_ = revela.lee(f)
        al = np.clip(C[..., 3:4], 0, 1)
        cv2.imwrite(sys.argv[4], np.clip(revela.tono(np.where(al > .02, C[..., :3] / np.maximum(al, .02), 0)) * al + np.array((120, 140, 186)) * (1 - al), 0, 255)[..., ::-1].astype(np.uint8), [1, 92])
        print('hecho', round(time.time() - t0), 's')
    elif que == 'tomas':
        tomas(cual, int(sys.argv[3]) if len(sys.argv) > 3 else 16, tuple(map(int, sys.argv[4].split('/'))) if len(sys.argv) > 4 else (0, 1))
