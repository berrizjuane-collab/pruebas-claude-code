"""seis.py — la cordada del 13 de mayo de 1960: Nima Dorje, Nawang Dorje, Albin Schelbert, Ernst Forrer, Peter Diener y Kurt Diemberger.

Suben al compás: un pie en la primera corchea, el otro en la tercera, el piolet en la quinta y aire hasta el compás siguiente. Todos dan el
mismo paso; ninguno lo da igual.

    python seis.py cose nima [pantalon,anorak]     la ropa, simulada mientras sube
    python seis.py huesos                          las seis posturas, en gris y al momento
    python seis.py toma nima 0,1,2 [muestras]      los instantes clave (en corcheas) → salida/s6_<quién>_<k>.exr / .npz

Son interpretaciones, no retratos: ni las caras, ni la ropa, ni el orden de la cuerda salen de fotografías. La web dice quiénes fueron, qué día
y que subieron sin oxígeno.
"""
import json
import os
import sys
import time

from scipy.interpolate import PchipInterpolator

from montanero import *

CORCHEA = 7 / 30
AJUSTE.update(puno=.78, polaina=.82, calza=.012)
PEND = np.tan(np.radians(27.0))
L = .31                                                                        # medio paso, en metros
CLAVES = (0.0, 1.0, 2.0, 3.0, 4.5, 6.0)                                         # corcheas

SHERPA = lambda **k: {**mb(asian_male_young=.55, asian_male_old=.25, caucasian_male_young=.20, universal_male_young_averagemuscle_averageweight=.75, universal_male_old_averagemuscle_averageweight=.25),
                      **lados('cheek/%s-cheek-bones-incr', .75), 'nose/nose-scale-horiz-incr': .15, **k}
ALPES = lambda j, v, **k: {JM: j, VM: v, UM: j, UV_: v, **rasgos(1.1), **k}
SON = dict(
    nima=dict(formas=SHERPA(**{'head/head-round': .25}), edad=.75, gesto=FRIO(JawDrop=.10, **par('MouthPullUp', .18)), piel=dict(foto='young_lightskinned_male_diffuse.png', tinte=(.66, .455, .34), sangre=1.0, sombra=.10, relieve=.0014),
              vello=(.10, .003, (.030, .020, .016)), iris=(.040, .022, .012), anorak=(.105, .150, .225), pantalon=(.20, .17, .13), gorro=(.36, .055, .040), bufanda=(.42, .34, .20), guante=(.28, .17, .09), polaina=(.30, .27, .21)),
    nawang=dict(formas=SHERPA(**{'head/head-oval': .30, 'nose/nose-hump-incr': .35, 'head/head-fat-decr': .30}), edad=1.0, gesto=FRIO(JawDrop=.16), piel=dict(foto='middleage_lightskinned_male_diffuse.png', tinte=(.62, .425, .315), sangre=1.0, sombra=.15, relieve=.0016),
                vello=(.16, .004, (.035, .024, .018)), iris=(.040, .022, .012), anorak=(.42, .265, .095), pantalon=(.105, .115, .135), gorro=(.50, .46, .38), bufanda=(.14, .20, .28), guante=(.24, .15, .09), polaina=(.13, .16, .20)),
    albin=dict(formas=ALPES(.75, .25, **{'head/head-square': .30, 'chin/chin-height-incr': .25}), edad=.80, gesto=FRIO(JawDrop=.12), piel=dict(foto=f_('young'), tinte=(.86, .66, .54), sangre=1.2, sombra=.40, relieve=.0012),
               vello=(.85, .0090, (.120, .070, .038)), iris=(.055, .075, .095), anorak=(.36, .075, .050), pantalon=(.135, .120, .105), gorro=(.115, .150, .205), bufanda=(.46, .42, .34), guante=(.32, .20, .10), polaina=(.29, .27, .22)),
    ernst=dict(formas=ALPES(.85, .15, **{'head/head-oval': .30, 'nose/nose-hump-incr': .25}), edad=.55, gesto=FRIO(JawDrop=.06, **par('InnerBrowUp', .25)), piel=dict(foto=f_('middleage'), tinte=(.88, .68, .56), sangre=1.1, sombra=.35, relieve=.0011),
               vello=(.70, .0065, (.060, .038, .024)), iris=(.060, .048, .030), anorak=(.165, .185, .085), pantalon=(.26, .23, .18), gorro=(.46, .30, .10), bufanda=(.34, .08, .05), guante=(.27, .17, .10), polaina=(.12, .12, .13)),
    peter=dict(formas=ALPES(.95, .05, **{'head/head-triangular': .20, **lados('cheek/%s-cheek-bones-incr', .25)}), edad=.40, gesto=FRIO(JawDrop=.14), piel=dict(foto=f_('young'), tinte=(.90, .70, .58), sangre=1.2, sombra=.30, relieve=.0010),
               vello=(.55, .0055, (.210, .140, .075)), iris=(.050, .080, .110), anorak=(.50, .42, .28), pantalon=(.115, .130, .160), gorro=(.075, .095, .145), bufanda=(.40, .30, .12), guante=(.30, .19, .10), polaina=(.34, .10, .06)),
    kurt=dict(QUIEN['kurt57'], anorak=(.100, .135, .115), pantalon=(.30, .27, .21), gorro=(.38, .070, .045), bufanda=(.52, .48, .40), guante=(.30, .19, .10), polaina=(.32, .29, .23)),
)
for q, d in SON.items():
    QUIEN[q + '60'] = dict(d, ropa='algodon')
#            vencido, cabeza, gira (hacia nosotros), manos en el piolet, abre los pies, gafas (0 puestas, 1 en el gorro), mochila
COMO = dict(
    nima=(24, 6, -16, 1, .100, 1.0, True),
    nawang=(27, -4, -6, 2, .095, 0.0, True),
    albin=(21, 4, -22, 1, .110, 0.0, True),
    ernst=(25, -8, -4, 2, .090, 1.0, True),
    peter=(22, 2, -26, 1, .105, 0.0, False),
    kurt=(19, 14, -10, 1, .100, 1.0, True),
)
ORDEN = ('nima', 'nawang', 'albin', 'ernst', 'peter', 'kurt')                       # de abajo arriba: como los nombra el guion

ladera = lambda x, z: -x * PEND - .16 * z
_f = PchipInterpolator(*np.array([(e + 7 * b, y + 2 * b) for b in range(-2, 4) for e, y in ((0, .50), (1.15, 1.08), (2, 1.50), (3.3, 1.97), (5.0, 2.03), (5.9, 2.12))]).T)


class Cojo(Marcha):
    """t en corcheas. Un compás, dos pasos; a cada compás todo se repite 2 L más arriba"""

    def __init__(self, cual):
        le, ca, gi, ma, an, ga, mo = COMO[cual]
        super().__init__(cual + '60', ladera, 0, 0, -90, L=L, lean=le, cabeza=ca, apoyo='L' if cual in ('albin', 'peter') else 'R', manos=ma, ancho=an)
        self.gi, self.cual, self.T, self.t0 = gi, cual, 1.0, 0.0

    def estado(self, t):
        e = super().estado(float(_f(t)))
        b, k = divmod(t, 7.0)
        ade = s1(2.5, 3.95, k)                                                 # el piolet, a su hora: se levanta tras el segundo pie y se clava en la quinta corchea
        d, l = self.eje(-90), self.eje(0)
        q = d * ((2 * b + 2 * ade) * self.L + .47) + l * ((-1 if self.apoyo == 'R' else 1) * .25)
        e['punta'] = q + (0, self.suelo(q[0], q[2]) - .07 + .13 * np.sin(np.pi * ade), 0)
        aire = np.sin(np.pi * s1(3.9, 6.6, k) if k > 3.9 else 0) ** 2           # y respira
        e['lean'] = self.lean + 6 * np.sin(np.pi * s1(-1.2, 1.3, k if k < 3.5 else k - 7)) + 4 * np.sin(np.pi * s1(.9, 3.4, k)) + 4.5 * aire
        e['cabeza'] = self.cabeza - 7 * aire + 3 * np.sin(np.pi * s1(.2, 3.0, k))
        e['gira'], e['res'] = self.gi * (1 + .25 * aire), 2.2 * aire
        return e


# la cámara de la película pasa por delante de cada uno: aquí, quieta frente al que toca
DIS, LADO, FPX = 6.2, 20.0, 2430.0


def camara_de(cx=0.0, W=1100, H=1080, dis=DIS, lado=LADO):
    a = np.radians(lado)
    m = np.array((cx, ladera(cx, 0) + .93, 0.0))
    o = m + (-np.sin(a) * dis, .22, np.cos(a) * dis)
    return dict(ojo=tuple(o), mira=tuple(m), lente=FPX / W * 36, W=W, H=H, corr=(0, 0))


def alumbra():
    sol(np.array((-.62, -.60, -.30)), 4.4, (1.0, .93, .82), .6)                    # viene de la derecha, alto y un poco por delante de ellos
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = (.26, .40, .80, 1), .62


def rebote():
    x, z = np.meshgrid(np.linspace(-5, 5, 30), np.linspace(-4, 4, 26))
    V = np.stack([x, ladera(x, z) - .03, z], -1).reshape(-1, 3)
    F = [[i * 30 + j, i * 30 + j + 1, (i + 1) * 30 + j + 1, (i + 1) * 30 + j] for i in range(25) for j in range(29)]
    o = nueva('suelo', bl(V), F)
    K.pon(o, K.material('nieve', (.80, .84, .92), .9, brillo=.1), 0)
    o.visible_camera = False
    return o


def mochila_60(c):
    esp = c.V[(np.abs(c.V[:, 0]) < .05) & (np.abs(c.V[:, 1] - .36) < .06)][:, 2].min()
    R, T = c.Rg['spine03'], c.Tg['spine03'] + c.raiz
    K.mochila(np.array((0, .150, esp - .150)) @ R.T + T, R @ rot((0, 1, 0), 180))


def cintura(c):
    """dónde va atado: por delante, a la altura del esternón, como se ataban entonces"""
    a = c.punto('spine03') * .5 + c.punto('spine02') * .5
    f = c.Rg['spine03'] @ np.array((0, 0, 1.0))
    return a + f * .135, a - f * .02


def toma(cual, k, muestras=26, W=1100, H=1080):
    t0 = time.time()
    ma = Cojo(cual)
    e = CLAVES[k]
    vacia()
    viste_marcha(ma, 's6_' + cual, e, gaf=COMO[cual][5], crampones=True)
    if COMO[cual][6]:
        mochila_60(ma.c)
    rebote()
    cx = float(ma.estado(e)['cadera'][0])
    cam = camara_de(cx - .10, W, H)
    camara(cam['ojo'], cam['mira'], cam['lente'], W, H, (0, 0))
    alumbra()
    ruta = f'{SA}s6_{cual}_{k}'
    exporta(ruta + '.npz', cam)
    d = dict(np.load(ruta + '.npz'))
    np.savez(ruta + '.npz', atado=np.array(cintura(ma.c)), **d)
    marco(ruta + '.npz')
    pases(ruta + '.exr', muestras)
    print(cual, k, f'{time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    que = sys.argv[1]
    if que == 'cose':
        cual = sys.argv[2]
        for q in sys.argv[3].split(',') if len(sys.argv) > 3 else ('pantalon', 'anorak'):
            # el reloj de la tela va en segundos: se cose con el tiempo real y se guarda en corcheas
            class Real:
                def __init__(self, ma):
                    self.ma, self.c, self.quien, self.tob = ma, ma.c, ma.quien, ma.tob
                def pose(self, t):
                    return self.ma.pose(t / CORCHEA)
            ma = Real(Cojo(cual))
            cose_marcha(ma, 's6_' + cual, q, -7 * CORCHEA, 7 * CORCHEA, .5 * CORCHEA, fps=17.0)
            asienta_tela(ma, 's6_' + cual, q)
            f = f'{CA}m_s6_{cual}_{q}.npz'
            d = dict(np.load(f))
            d['t'] = d['t'] / CORCHEA
            np.savez(f, **d)
    elif que == 'huesos':
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
        import raster as RA
        fil = []
        for cual in ORDEN if len(sys.argv) < 3 else sys.argv[2].split(','):
            ma = Cojo(cual)
            F = np.array([q for f in ma.c.G['body'] for q in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))])
            x, z = np.meshgrid(np.linspace(-3, 3, 60), np.linspace(-2, 2, 40))
            Vs = np.stack([x, ladera(x, z), z], -1).reshape(-1, 3).astype(np.float32)
            Fs = np.array([q for i in range(39) for j in range(59) for q in ((i * 60 + j, i * 60 + j + 1, (i + 1) * 60 + j + 1), (i * 60 + j, (i + 1) * 60 + j + 1, (i + 1) * 60 + j))])
            f = []
            for e in CLAVES:
                ma.pose(e)
                c = camara_de(float(ma.estado(e)['cadera'][0]) - .1, 360, 400)
                cam = RA.CamaraB(360, 400, c['ojo'], c['mira'], FPX * .38 / 360 * 36, (0, 0))
                V = ma.c.piel().astype(np.float32)
                a, m = ma.piolet[0], ma.piolet[0] + ma.piolet[1] * .875
                P = np.vstack([V, Vs, [a, m, m + (.02, 0, .02), a + (.02, 0, .02)]]).astype(np.float32)
                n = len(V)
                G = np.vstack([F, Fs + n, np.array([(0, 1, 2), (0, 2, 3)]) + n + len(Vs)])
                im = np.clip(RA.gris(cam, P, G, (.5, .6, .5)), 0, 255).astype(np.uint8).copy()
                cv2.putText(im, f'{cual} {e:g}', (8, 24), 0, .6, (255, 255, 255), 1)
                f.append(im)
            fil.append(np.hstack(f))
        cv2.imwrite(SA + 'p.jpg', np.vstack(fil))
    else:
        for k in sys.argv[3].split(','):
            toma(sys.argv[2], int(k), int(sys.argv[4]) if len(sys.argv) > 4 else 26)
