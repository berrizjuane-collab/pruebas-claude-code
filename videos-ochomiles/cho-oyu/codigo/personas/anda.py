"""anda.py — los que cruzan andando. Dos maneras de andar, cada una con su ropa cosida y simulada:

    anda   Pasang Dawa Lama vuelve por el Nangpa La: deprisa, contra el viento, con los víveres a la espalda y el brazo de visera
    baja   los que se dan la vuelta en 1952: despacio, la cabeza baja y los brazos caídos

    python anda.py huesos SERIE | cose SERIE [pantalon] [anorak] | pinta SERIE k,k,k… [muestras]        k: qué dibujos del ciclo
"""
from scipy.interpolate import PchipInterpolator

import plantel
from plantel import *
from montanero import *

for q in QUIEN.values():
    q.setdefault('ropa', 'algodon')
FRUNCE = dict(**par('UpperLidClosed', .30), **par('LowerLidUp', .60), **par('CheekUp', .45), **par('InnerBrowUp', .10))
QUIEN['pasang'].update(ropa='algodon', polaina=(.33, .27, .17), gesto=gesto(**FRUNCE, JawDrop=.18))
QUIEN['jochler'].update(ropa='algodon', polaina=(.33, .27, .17), gesto=gesto(**{**par('UpperLidClosed', .42), **par('LowerLidUp', .25), **par('InnerBrowUp', .35)}, JawDrop=.05))
suelo = lambda x, z: 0.0
CAMA = dict(W=1240, H=1140, lente=70)
RUMBO = -68
SERIES = dict(
    # N: dibujos por ciclo; T: lo que dura un paso; L: lo que avanza; ALTO: altura de la cadera, en largos de pierna; DELANTE: a qué distancia de ella pisa
    anda=dict(quien='pasang', N=15, T=1 / 2, L=.70, lean=23, cabeza=-3, ancho=.075, PISA=.60, DELANTE=.305, ALTO=.950, BRAZO=.235, visera=True, carga=True, brisa=.62),
    baja=dict(quien='jochler', N=20, T=2 / 3, L=.56, lean=9, cabeza=25, ancho=.080, PISA=.64, DELANTE=.245, ALTO=.955, BRAZO=.120, visera=False, carga=False, brisa=.12))


class Paso(Marcha):
    """andar de verdad. Cada pie: talón, planta, punta y vuelo; en el suelo pasa seis décimas del ciclo. La cadera sube al pasar sobre el pie
    que aguanta y baja cuando los dos pisan; la pelvis gira con la pierna y los hombros, al revés. Todo es continuo y se repite cada dos pasos"""
    # el giro del pie a lo largo del ciclo: negativo, la punta arriba; positivo, el talón arriba
    GIRO = PchipInterpolator((0, .085, .32, .46, .62, .69, .80, .91, 1.0), (-17, 0, 0, 12, 45, 47, 13, -13, -17))
    PUNTA, TALON = .155, -.055                                  # del tobillo a donde rueda la puntera y a donde apoya el talón

    def __init__(self, serie):
        k = self.serie = SERIES[serie]
        super().__init__(k['quien'], suelo, 0, 0, RUMBO, L=k['L'], T=k['T'], lean=k['lean'], cabeza=k['cabeza'], manos=1, ancho=k['ancho'])
        self.PISA, self.DELANTE, self.ALTO, self.BRAZO, self.visera = (k[q] for q in ('PISA', 'DELANTE', 'ALTO', 'BRAZO', 'visera'))
        if self.visera:
            p = {}
            self.reps['R'] = mano(self.c, p, 'R', (22, 26, 16), (3, 2, 0, -2, -4), (8, 14, 10))          # la visera, con los dedos juntos
            self.puno = {**self.puno, **p}
        self.piolet = None

    def tobillo(self, u):
        """u: fase del pie, 0 al clavar el talón → (metros por delante de donde planta el tobillo, altura del tobillo, giro)"""
        h, S, g = self.tob, 2 * self.L, lambda v: float(self.GIRO(v))

        def rueda(a, q):
            a = np.radians(a)
            return q - q * np.cos(a) + h * np.sin(a), q * np.sin(a) + h * np.cos(a)     # el tobillo gira alrededor de un punto del suelo, a q metros
        if u < .20:
            return (*rueda(g(u), self.TALON), g(u))
        if u < self.PISA:
            return (*rueda(g(u), self.PUNTA), g(u))
        # el vuelo empieza con la velocidad que traía y acaba casi quieto sobre el talón
        e, n = 1e-3, 1 - self.PISA
        a, a_, b = rueda(g(self.PISA), self.PUNTA), rueda(g(self.PISA - e), self.PUNTA), rueda(g(1.0), self.TALON)
        x = (u - self.PISA) / n
        h00, h10, h01, h11 = 2 * x ** 3 - 3 * x ** 2 + 1, x ** 3 - 2 * x ** 2 + x, -2 * x ** 3 + 3 * x ** 2, x ** 3 - x ** 2
        return (h00 * a[0] + h10 * n * (a[0] - a_[0]) / e + h01 * (S + b[0]) + h11 * n * .55 * S,
                h00 * a[1] + h10 * n * (a[1] - a_[1]) / e + h01 * b[1] - h11 * n * .10 + .055 * np.sin(np.pi * x) ** 1.5, g(u))

    def pose(self, t):
        c, ab, S = self.c, {'L': 1, 'R': -1}, 2 * self.L
        w = (t - self.t0) / (2 * self.T)                        # ciclos andados; en los enteros, el izquierdo clava el talón
        d, lat = self.eje(self.rumbo), self.eje(self.rumbo + 90)
        o = 2 * np.pi * w
        x, z, _ = self.via(w * S + .010 * np.sin(2 * o + .6))
        cad = np.array((x, 0, z)) + lat * .020 * np.cos(o - .6 * np.pi)
        cad[1] = self.tob + self.Lp * self.ALTO + .017 * np.cos(2 * o - 1.2 * np.pi)
        k_ = self.L / .70
        pel, tor = -6.0 * k_ * np.cos(o), 10.5 * k_ * np.cos(o - .15)
        le, cb = self.lean + 1.8 * np.cos(2 * o - .5), self.cabeza
        p = {'root': [('g', X, .40 * le), ('g', Y, self.rumbo + pel), ('g', d, 2.6 * np.cos(o - .6 * np.pi))]}
        for h, k in (('spine05', .10), ('spine04', .12), ('spine03', .14), ('spine02', .14), ('spine01', .10)):
            p[h] = [('l', X, k * le), ('l', Y, tor * .2)]
        for h, k in (('neck01', .2), ('neck02', .22), ('neck03', .23), ('head', .35)):
            p[h] = [('l', X, k * (cb - .55 * le)), ('l', Y, -k * (tor + pel))]
        p.update(dict(QUIEN[self.quien]['gesto']))
        p.update(self.puno)
        c.posa(p)
        r = cad - .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
        me, gi = {}, {}
        for l, de in (('L', 0.0), ('R', .5)):
            n, u = divmod(w - de, 1.0)
            ax, ay, gi[l] = self.tobillo(u)
            x, z, _ = self.via((n + de) * S + self.DELANTE + ax)
            me[l] = (np.array((x, self.suelo(x, z) + ay, z)) + lat * self.ancho * ab[l], d + (0, .25, 0) + lat * .10 * ab[l])
        p = piernas(c, p, r, me)
        for l in 'LR':
            p[f'foot.{l}'] = [('a', rot(np.cross(d, (0, 1, 0)), -gi[l]) @ (d + (0, -.42, 0)) + lat * .10 * ab[l])]
        c.posa(p, 1.0, r)
        # los brazos: cada uno con la pierna contraria, y llegan un poco tarde
        me, b = {}, {}
        for l in 'LR':
            b[l] = -np.cos(o - .30) * ab[l]
            ho = c.punto(f'upperarm01.{l}')
            me[l] = (ho + d * (.03 + self.BRAZO * b[l]) - (0, (.455 if self.visera else .490) - .32 * self.BRAZO * abs(b[l]) - .21 * self.BRAZO * max(b[l], 0), 0) + lat * .070 * ab[l],
                     -d * .9 - (0, .35, 0) + lat * .45 * ab[l])
        if self.visera:                                         # el antebrazo de fuera hace de visera
            me['R'] = (c.punto('head') + (0, .10, 0) + d * (.185 + .010 * np.sin(2 * o)) - lat * .035 + (0, -.030, 0), d * .75 - (0, .75, 0) - lat * .75)
        p = brazos(c, p, r, me)
        for l in 'LR':
            if self.visera and l == 'R':
                p = orienta(c, p, r, 'R', lat * .97 + (0, .10, 0) - d * .10, d * .62 + (0, .75, 0), self.reps['R'])
            else:
                p = orienta(c, p, r, l, d * (.30 + .3 * b[l]) - (0, .9, 0), lat * .95 * ab[l] + d * .1, self.reps[l])
        c.posa(p, 1.0, r)
        return p, r


def camara_(ma, t):
    """la cámara va con él"""
    x, z, _ = ma.via((t - ma.t0) / ma.T * ma.L)
    return dict(ojo=(x + .10, 1.02, z + 4.5), mira=(x + .10, .895, z))


def luz():
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = (.20, .46, .50, 1), .42
    sol((.62, -.50, -.60), 3.6, (1.0, .86, .66), 3)                # detrás y a la izquierda: contraluz bajo
    sol((-.35, -.55, -.75), .55, (.50, .92, .95), 20)


def pinta(serie, k, muestras):
    ma = Paso(serie)
    t = 2 * ma.T * (2 + k / ma.serie['N'])                      # el tercer ciclo: la tela ya va suelta
    ma.pose(t)
    mira = ma.c.punto('head') + ma.eje(ma.rumbo) * 3 + (0, -.55 if ma.visera else -2.2, 0)
    vacia()
    viste_marcha(ma, serie, t, mira=mira, gaf=None, crampones=False)
    if ma.serie['carga']:
        mochila(ma.c, CA + f"_cuello_{ma.quien}_{os.getpid()}.npz")
    luz()
    q = camara_(ma, t)
    camara(q['ojo'], q['mira'], CAMA['lente'], CAMA['W'], CAMA['H'])
    pases(CA + f'{serie}_{k:02d}.exr', muestras)


if __name__ == '__main__':
    que, serie = sys.argv[1:3]
    if que == 'huesos':
        ims = []
        for k in range(16):
            ma = Paso(serie)
            t = 2 * ma.T * k / 16
            ma.pose(t)
            q = camara_(ma, t)

            class G:
                c = ma.c
                cuerpo = lambda s: ma.c.piel()
            ims.append(gris([G()], (620, 540, q['ojo'], q['mira'], CAMA['lente']))[:, 130:460])
        cv2.imwrite(CA + f'{serie}_h.jpg', np.vstack([np.hstack(ims[i:i + 8]) for i in (0, 8)]))
    if que == 'cose':
        k = SERIES[serie]
        for cual in sys.argv[3:] or ('pantalon', 'anorak'):
            ma = Paso(serie)
            cose_marcha(ma, serie, cual, 0.0, (3 * k['N'] + 1) / 15, 1 / 15, fps=30.0, asienta=20, brisa=-ma.eje(ma.rumbo) * k['brisa'])
    if que == 'pinta':
        for k in sys.argv[3].split(','):
            pinta(serie, int(k), int(sys.argv[4]) if len(sys.argv) > 4 else 20)
