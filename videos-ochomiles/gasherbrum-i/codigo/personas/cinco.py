"""cinco.py — 9 de marzo de 2012, la misma tarde. Dos bajan por un lado de la montaña y tres suben por el otro; en medio, S(x) a oscuras.

    python cinco.py todo cinco W H muestras
    PASO=1..3 GRUPO=baja|sube|nadie python cinco.py monta cinco RUTA.exr W H muestras
"""
import os

from figuras import *

MU = Mundo(150)
PASO = int(os.environ.get('PASO', 1))                                            # cuál de los tres momentos
_p = dict(corte='pluma', formas={**JOVEN, 'head/head-oval': .3, 'head/head-fat-decr': .3}, gesto=gesto(**par('LowerLidUp', .6), **par('UpperLidClosed', .35)),
          piel=dict(foto='young_lightskinned_male_diffuse.png', tinte=(.84, .62, .52), sangre=1.1, relieve=.0012), iris=(.06, .05, .04), edad=.6, vello=(.9, .009, CASTANO), guante=(.05, .05, .055), bota=(.60, .30, .05), crampones=True)
QUIEN['b1'] = dict(_p, anorak=(.64, .055, .035), pantalon=(.070, .070, .085), mochila=(.10, .10, .12))
QUIEN['b2'] = dict(_p, anorak=(.66, .33, .035), pantalon=(.055, .060, .080), mochila=(.30, .05, .04), formas={**JOVEN, 'head/head-round': .3})
QUIEN['s1'] = dict(_p, anorak=(.075, .24, .50), pantalon=(.045, .050, .065), mochila=(.55, .20, .05))
QUIEN['s2'] = dict(_p, anorak=(.60, .13, .04), pantalon=(.060, .055, .070), mochila=(.07, .11, .22), formas={**JOVEN, 'head/head-square': .3})
QUIEN['s3'] = dict(_p, anorak=(.13, .36, .20), pantalon=(.060, .060, .060), mochila=(.40, .06, .05), formas={**mb(asian_male_young=.3, caucasian_male_young=.5, caucasian_male_old=.2, universal_male_young_averagemuscle_averageweight=.8, universal_male_old_averagemuscle_averageweight=.2), 'head/head-oval': .3},
                   piel=dict(_p['piel'], foto='middleage_lightskinned_male_diffuse.png', tinte=(.66, .43, .30)), iris=(.035, .02, .014), vello=(1.3, .010, NEGRO))
# tres momentos de la misma tarde: cada ráfaga los encuentra un poco más lejos unos de otros
SITIOS = [dict(b1=1500, b2=1328, s1=596, s2=424, s3=254), dict(b1=1700, b2=1530, s1=742, s2=568, s3=398), dict(b1=1850, b2=1682, s1=868, s2=700, s3=528)]
SITIO = {q if k == 1 else f'{q}_{k}': x for k, m in enumerate(SITIOS, 1) for q, x in m.items()}
for q in SITIO:
    QUIEN.setdefault(q, QUIEN[q[:2]])


def anda(c, x, sube, abre, giro, incl, cad, ade, delante, cuello, palo, otra, z=.03, lado=0, tuerce=0, dedos=((66, 74, 40), (0, 2, 0, -2, -4), (24, 30, 20)), braz='R'):
    e = MU.e
    zl = {'L': -.10, 'R': .11}
    dx = {l: (abre if l == delante else -abre) for l in 'LR'}
    su = {l: MU.suelo(x + dx[l] * e, z + zl[l]) for l in 'LR'}
    pe = lambda x_: np.degrees(np.arctan2(MU.suelo(x_ + 24)[1] - MU.suelo(x_ - 24)[1], 48 / e))
    pies = {l: (su[l], giro + (6 if l == 'L' else 18), pe(x + dx[l] * e) * (1.0 if (l == delante) == sube else .7)) for l in 'LR'}
    ca = np.array((x / e - 960 / e + ade, .5 * (su['L'][1] + su['R'][1]) + cad, z))
    ot = 'L' if braz == 'R' else 'R'
    ma = {braz: MU.suelo(x + palo[0] * e, z + (.24 if braz == 'R' else -.20)) + (0, palo[1], 0), ot: ca + np.array(otra)}
    fr = np.array((np.sin(np.radians(giro)), 0, np.cos(np.radians(giro))))
    return plantado(c, ca, giro, incl, lado, 2.4, tuerce, cuello, pies, {l: fr + (0, .25, .06 if l == 'R' else -.05) for l in 'LR'}, ma, {braz: -.6 * fr + (0, -.7, .4 if braz == 'R' else -.4), ot: -.6 * fr + (0, -.5, -.5 if ot == 'L' else .5)},
                    {braz: (.75 * fr + (0, -.55, .05), (.10, .4, 1.0 if braz == 'R' else -1.0))}, {braz: dedos, ot: ((40, 50, 30),)})


def posa(c, q):
    x, k, q = SITIO[q], int(q[3:] or 1), q[:2]
    ot = {'L': 'R', 'R': 'L'}
    d = lambda l: l if k != 2 else ot[l]                                            # el paso siguiente: la otra pierna delante
    if q == 'b1':                                                                  # el primero que baja: rodillas blandas, el peso atrás
        return anda(c, x, False, (.25, .22, .24)[k - 1], 62, (4, 7, 5)[k - 1], (.775, .80, .795)[k - 1], -.07, d('R'), ((20, 0, 2), (26, -4, 0), (14, 6, 3))[k - 1], (.42, .70), (-.18, .10, -.30))
    if q == 'b2':                                                                  # el segundo se apoya en el piolet y baja la cabeza al viento
        return anda(c, x, False, (.23, .25, .22)[k - 1], 70, (10, 7, 11)[k - 1], (.785, .79, .80)[k - 1], -.05, d('L'), ((26, 4, -3), (18, 8, 0), (30, 0, -4))[k - 1], (.36, .76), (.06, .24, -.26), tuerce=4)
    if q == 's1':                                                                  # el que va delante mira arriba
        return anda(c, x, True, (.27, .24, .26)[k - 1], 72, (24, 27, 22)[k - 1], .785, .07, d('L'), ((-18, 4, 0), (-6, 0, 2), (-26, 4, 0))[k - 1], (.60, .82), (.20, .08, -.26))
    if q == 's2':
        return anda(c, x, True, (.24, .27, .25)[k - 1], 66, (28, 24, 27)[k - 1], .79, .07, d('R'), ((0, -4, 3), (-10, 0, 0), (2, -4, 3))[k - 1], (.56, .80), (.16, .02, -.28), tuerce=-4)
    return anda(c, x, True, (.27, .24, .27)[k - 1], 74, (22, 26, 24)[k - 1], .78, .06, d('L'), ((-8, 2, -2), (0, 4, 0), (-12, 2, -2))[k - 1], (.60, .80), (.10, .14, -.28))                     # s3


def persona(c, q):
    s = QUIEN[q]
    rostro_f(c, q)
    capucha(c, s['anorak'], .52)
    gafas_v(c, (.04, .035, .04), (.05, .05, .06))
    bufanda_f(c, (.07, .07, .085), seed=len(q))
    ta = prendas(c, 'cinco', q)
    manos_f(c, q)
    botas_f(c, q)
    mochila_f(c, ta % 'anorak', s['mochila'])
    P, _ = puno(c, 'R')
    x = P[0] * MU.e + 960
    piolet_f(c, 'R', MU.suelo(x + (16 if q[0] == 's' else 10), P[2] - .02), frente=(1.0, 0, .3), mango=(.10, .11, .13))
    return frontal(c)


def monta(W, H, zona=None):
    mundo_luz((.16, .22, .42), .34)
    alt = ladera(MU, nieve_m((.70, .74, .84)), pend=1.10, romo=.20, ruido=nieve_viva(15, huellas=(-80, (190, 330, 460)[PASO - 1]), e=150))
    rocas(alt, [(560, 640, .34, 12, .14, .70, -.4), (170, 700, .32, 10, .16, .60, -.4), (1240, 700, .28, 11, .14, .62, .5), (1580, 850, .34, 10, .20, .50, .5), (770, 520, .20, 6, .10, .34, .4)], 4, 150)
    g = os.environ.get('GRUPO', 'baja sube')
    cu = {}
    for q in SITIO:
        if int(q[3:] or 1) != PASO:
            continue
        if (q[0] == 'b' and 'baja' in g) or (q[0] == 's' and 'sube' in g):
            c = figura('cinco', q)[0]
            o, d = persona(c, q)
            d = d + (0, -.10, .34)
            foco_f(o, d)
            pe = .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
            cu[q[:2]] = pe + (0, .10, .16)
    for a, b in (('b1', 'b2'), ('s1', 's2'), ('s2', 's3')):                          # la cuerda que los une, floja
        if a in cu:
            t = np.linspace(0, 1, 40)[:, None]
            P = cu[a] + (cu[b] - cu[a]) * t - np.array((0, .34, 0)) * (4 * t * (1 - t)) + np.array((0, 0, .12)) * np.sin(np.pi * t)
            cuerda(P, K.material('cuerda', (.62, .30, .10), .85, relieve=((300, .002),)), .0065, 60)
    sol((-.35, -.50, -.80), 1.35, (.62, .74, 1.0), 3.0)
    MU.camara(W, H, zona)


def foco_f(o, d, fuerza=60, ang=74):
    import mathutils
    l = bpy.data.lights.new('foco', 'SPOT')
    l.energy, l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = fuerza, (1, .80, .52), np.radians(ang), 1.0, .02
    b = bpy.data.objects.new('foco', l)
    b.location = mathutils.Vector(bl(o))
    b.rotation_euler = mathutils.Vector(bl(d)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(b)


ESCENA['cinco'] = dict(quien=list(SITIO), posa=posa, monta=monta)
if __name__ == '__main__':
    principal()
