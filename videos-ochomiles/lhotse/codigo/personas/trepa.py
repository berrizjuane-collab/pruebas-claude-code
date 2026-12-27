"""trepa.py — la cara sur, a unos 8 200 m. Una persona sube por la nieve dura con dos piolets cortos, vista por detrás y desde un lado: no se le ve la cara.

Es Jerzy Kukuczka en octubre de 1989; y, con otra ropa (se la cambia la escena), Serguéi Bershov y Vladímir Karatáev un año después. Son
interpretaciones, no retratos: los colores no salen de fotografías; el rojo es el mismo de 1979 para que se le reconozca.
Un ciclo de cuatro golpes (2,6 s, un compás) que se repite. Ejes de la pared: x = este, y = arriba, z = hacia fuera.

    python3 personas/trepa.py boceto|cose|prueba|malla|pinta …
"""
from toma import *

BETA = np.radians(66.0)                                                                  # lo que se inclina la pared
CICLO, SUBE = 2.6, .50                                                                   # cuánto se gana en cada ciclo
ARR = np.array((0, np.sin(BETA), -np.cos(BETA)))                                          # pared arriba
FU = np.array((0, np.cos(BETA), np.sin(BETA)))                                           # hacia fuera
Xe = np.array((1.0, 0, 0))

QUIEN['jurek89'] = dict(formas={JM: .72, VM: .28, UM: 1.0, 'head/head-round': .30, **rasgos(.8)}, edad=.8, gesto=FRIO(JawDrop=.10), piel=dict(foto='middleage_lightskinned_male_diffuse2.png', tinte=(.88, .67, .55), sangre=1.2, relieve=.0013),
                        vello=(.8, .008, (.085, .050, .030)), iris=(.055, .075, .095), arriba=(.56, .055, .020), abajo=(.045, .055, .090), casco=(.62, .60, .55), mochila=(.075, .10, .17), guante=(.28, .17, .08), bota=(.115, .095, .075), gorro=(.10, .11, .17))


def salto(t, t0, du):
    """cuántas veces se ha movido ya un apoyo, y cuánto se levanta ahora"""
    f = (t - t0) / CICLO
    k = np.floor(f)
    u = (f - k) * CICLO / du
    return k + s1(.10, .95, u), float(np.sin(np.pi * np.clip(u, 0, 1))), float(np.clip(u, 0, 1.6))


def trepa(t):
    """pie derecho, piolet derecho, pie izquierdo, piolet izquierdo. Los piolets pegan en la negra"""
    f = 2 * np.pi * t / CICLO
    cu = .060 * np.sin(2 * f - 2.0)                                                       # el cuerpo sube a empujones, después de cada pie
    b0 = lambda b: b                                                                     # la figura sube a paso constante; lo clavado se queda atrás
    en = lambda x, b, n: Xe * x + ARR * b + FU * n
    pesa = np.sin(f - .9)                                                                # de qué pie cuelga: + el derecho
    cad = en(.028 * pesa, cu * SUBE * 1.6, .385 + .015 * np.cos(2 * f))
    e = dict(cadera=cad, rumbo=180 - 5 * np.sin(f - .5), inclina=19 + 2 * np.sin(2 * f), ladea=3.0 * pesa, pecho=(5 + 1.2 * np.sin(2 * f + 1), 7 * np.sin(f + .7), -3 * pesa), pies={}, manos={}, piolets={})
    ho = {}
    for l, sg, t0 in (('R', 1, 0.0), ('L', -1, 1.3)):
        k, al, u = salto(t, t0, .50)
        b = -.47 + SUBE * (k - 1 - (t - t0 - .50) / CICLO)
        ru = 180 - sg * 9
        p = en(sg * (.165 + .02 * al), b, .012 + .15 * al)
        e['pies'][l] = (p - eje(ru) * .185 + (0, -.012 + .02 * al, 0), ru, -3 + 13 * al, np.array((sg * .42, .25, -1.0)))
    for l, sg, t0 in (('R', 1, .86), ('L', -1, 2.16)):
        k, al, u = salto(t, t0, .44)
        b = .965 + SUBE * (k - 1 - (t - t0 - .44) / CICLO)
        va_ = np.sin(np.pi * np.clip(u / .80, 0, 1)) ** .9 if u < .80 else 0.0              # va hacia atrás y pega de golpe
        m = en(sg * (.215 + .05 * al), b + .05 * va_, .115 + .215 * va_)
        a = np.radians(74) * va_
        sh = va(ARR * np.cos(a) + FU * (np.sin(a) + .13) + Xe * sg * .06)                 # el mango: pared arriba, y hacia atrás al coger impulso
        fr = va(-FU * np.cos(a) + ARR * np.sin(a))
        e['manos'][l] = (m, va(fr * .86 + sh * .42 + Xe * -sg * .10), va(Xe * sg * .86 + FU * .42 + sh * .20), np.array((sg * .62, -.78, .62)))
        e['piolets'][l] = (m, sh, fr)
        ho[l] = (4 + 9 * s1(.75, 1.05, (m - cad) @ ARR), 6)
    e['hombros'] = ho
    e['mira'] = cad + ARR * 1.9 + FU * .42 + Xe * (.30 * np.sin(f + 2.2))
    return e


def tecnico(c, l, m, sh, fr, col):
    """piolet corto de tracción: mango recto con goma, pico que cae, maza detrás y su dragonera hasta la muñeca"""
    R = c.Rg[f'wrist.{l}']
    pu = c.punto(f'wrist.{l}') + R @ (c.cab[f'finger3-1.{l}'] - c.cab[f'wrist.{l}']) * .92 + fr * .018                # el hueco del puño
    a, b = pu - sh * .070, pu + sh * .440
    EQ.lazo([a, pu, pu + sh * .10], [.0165, .0165, .0155], K.material('goma_p', (.03, .03, .035), .75), 5, 'goma_p', 12)
    EQ.lazo([pu + sh * .10, b], .0135, K.material('mango_p', col, .35, metal=.3, brillo=.5), 5, 'mango_p', 12)
    ac = K.material('acero_p', (.46, .46, .49), .30, metal=.9, brillo=.6)
    q = np.linspace(0, 1, 14)[:, None]
    EQ.lazo(b + sh * .012 + fr * .190 * q - sh * .078 * q ** 1.7, np.linspace(.0125, .0030, 14), ac, 5, 'pico', 8)
    EQ.lazo([b + sh * .012, b + sh * .010 - fr * .060, b + sh * .008 - fr * .075], [.012, .014, .019], ac, 5, 'maza', 10)
    w = c.punto(f'wrist.{l}')
    P = suaviza(np.array([b - sh * .02, pu + sh * .16 + FU * .035, w + FU * .030 + sh * .02, w - sh * .030 + FU * .012]), 10)
    EQ.lazo(P, .0052, K.material('dragonera', (.10, .11, .14), .8), 5, 'dragonera', 8)


class Trepa(Toma):
    nombre, t0, t1, paso = 'trepa', 0.0, 2.6, 2.6 / 24
    gente = [('jurek89', trepa)]
    REVELA = dict(expo=1.12, sat=1.04)
    N = 24
    muestras = 18

    def densos(self):
        return [round(self.paso * i, 4) for i in range(self.N)]

    def claves(self):
        return self.densos()[::3]

    def ruta(self, k, pieza=''):
        return f'{CA}trepa{pieza}.npz'

    def tiempos(self, k):
        return [self.paso * i for i in range(2 * self.N)]

    def cam(self, t):
        return dict(ojo=(-3.55, .98, 3.50), mira=(.0, .22, .12), lente=40.5, corr=(0, 0))

    def prendas(self, k):
        c = self.figura(k).c
        cint = lambda V, s, es: np.where(es, .85 * ss(.475, .505, s), np.maximum(np.exp(-((V[:, 1] - .165) / .016) ** 2), .85 * ss(.618, .655, V[:, 1])))
        return [('_p', SA.patron(c, 'pantalon', paso=0, holgura=1.7, cinta=lambda V, s, es: np.maximum(CINTURA(V, s, es), .95 * ss(-.50, -.56, V[:, 1]))), dict(infla=1.4, suelto=.14, crece=.10, dobla=.18, calidad=5, toma=22, reposa=8)),
                ('_a', SA.patron(c, 'chaqueta', paso=0, bajo=-.105, holgura=2.05, cinta=cint), dict(infla=2.2, suelto=.045, crece=.12, dobla=.20, masa=.28, calidad=5, toma=22, reposa=8))]

    def viste(self, k, f, t):
        c, q, e = f.c, QUIEN[f.quien], f.estado(t)
        i = self.N + self.densos().index(round(t, 4))
        rostro_h(c, f.quien, e['mira'])
        Pp, Fp, Rp, ep = prenda(self.ruta(k, '_p'), i, 'pantalon', nailon('pantalon', q['abajo']), q['abajo'], quita=lambda R, es: (R[:, 1] > .16) | (R[:, 1] < -.60), idx=3)
        P, F, R, es = prenda(self.ruta(k, '_a'), i, 'anorak', nailon('anorak', q['arriba']), q['arriba'], debajo=EQ.Bulto(Pp, Fp))
        B = EQ.Bulto(P, F)
        gorro3(c, f.quien, q['gorro'])
        VE.cuello_(c, P, R, q['arriba'], .012)
        EQ.casco(c, q['casco'], enciende=False, sube=.012, liso=True)                         # de los de entonces: una cáscara lisa
        for o in list(bpy.context.scene.objects):
            if o.name.split('.')[0] in ('frontal', 'lente', 'pila', 'goma'):
                bpy.data.objects.remove(o)
        EQ.mochila(c, B, q['mochila'], alto=.46, ancho=.28, fondo=.18, botella=None, seed=8)
        EQ.arnes(c, P, None, R, es, y0=.155)
        g = K.material('guante', q['guante'], .62, brillo=.35, relieve=((130, .0018), (45, .004)), tinte=.2)
        for l in 'LR':
            EQ.guante(c, l, g)
            EQ.bota(c, l, q['bota'], crampon=True, alto=-.555)
            tecnico(c, l, *e['piolets'][l], (.10, .16, .34))

    def decorado(self, t, fs):
        """la pared, lisa: está para la luz que devuelve y la sombra que recibe; la pinta la escena"""
        x, b = np.meshgrid(np.linspace(-6, 6, 60), np.linspace(-6, 6, 60), indexing='ij')
        i = np.arange(59 * 60).reshape(59, 60)[:, :-1].ravel()
        o = malla('nieve', x.reshape(-1, 1) * Xe + b.reshape(-1, 1) * ARR, np.stack([i, i + 1, i + 61, i + 60], 1))
        K.pon(o, K.material('nieve', (.56, .60, .68), .7), 20)
        o.visible_camera = False

    def luces(self, t):
        """antes de que llegue el sol: el cielo por encima y por detrás, frío; por la derecha, el resplandor del este"""
        cielo((.26, .38, .74), .42)
        panel((-2.6, 5.2, 4.2), (0, .3, .2), 260, (.62, .76, 1.0), 2.4)
        panel((5.0, 2.0, 1.2), (0, .3, .2), 230, (1.0, .64, .40), 1.6)

    def fondo_boceto(self):
        x, b = np.meshgrid(np.linspace(-3, 3, 30), np.linspace(-3, 3, 30), indexing='ij')
        i = np.arange(29 * 30).reshape(29, 30)[:, :-1].ravel()
        return [((x.reshape(-1, 1) * Xe + b.reshape(-1, 1) * ARR).astype(np.float32), np.stack([i, i + 1, i + 31, i + 30], 1))]


if __name__ == '__main__':
    Trepa().main()
