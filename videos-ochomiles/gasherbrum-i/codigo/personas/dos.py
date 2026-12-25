"""dos.py — 1975. Dos personas, tres días: una cresta limpia y tres posturas. La cresta es S(x).

    python dos.py todo dos W H muestras              cose las seis figuras
    LUZ=0..2 PAR=0..3 python dos.py monta dos RUTA.exr W H muestras       luz del día y qué pareja (0 = nadie)
"""
import os

from figuras import *

MU = Mundo(138)
_m = dict(corte='anorak', formas={**JOVEN, 'head/head-oval': .3, 'head/head-fat-decr': .4, **lados('cheek/%s-cheek-bones-incr', .3)},
          gesto=gesto(**par('LowerLidUp', .5), **par('UpperLidClosed', .25), JawDrop=.15), piel=dict(foto='young_lightskinned_male_diffuse.png', tinte=(.86, .62, .50), sangre=1.0, relieve=.0012), iris=(.06, .04, .03), edad=.6,
          vello=(1.2, .016, CASTANO), anorak=(.035, .105, .33), pantalon=(.055, .055, .075), gorro=(.50, .075, .045), guante=(.10, .06, .04), bota=(.13, .07, .04), crampones=True, mochila=(.50, .085, .03))
_h = dict(_m, formas={**JOVEN, 'head/head-square': .35, 'head/head-fat-decr': .3, 'chin/chin-width-incr': .2}, vello=(.75, .008, RUBIO), piel=dict(_m['piel'], tinte=(.90, .66, .54)), iris=(.05, .09, .13),
          anorak=(.62, .135, .035), pantalon=(.06, .07, .11), gorro=(.62, .56, .44), guante=(.12, .10, .09), mochila=(.045, .16, .24))
for k in range(1, 4):
    QUIEN[f'm{k}'], QUIEN[f'h{k}'] = dict(_m), dict(_h)


def paso(c, x, abre=.27, giro=68, incl=20, cad=.80, ade=.06, delante='L', cuello=(-14, 4, 0), baston=(.34, .02), otra=(.02, .92, .20), z=.02, lado=0, **k):
    """un paso cuesta arriba hacia la derecha. abre: medio paso en metros; delante: el pie que ya está arriba"""
    e = MU.e
    zl = {'L': -.09, 'R': .10}
    dx = {l: (abre if l == delante else -abre) for l in 'LR'}
    su = {l: MU.suelo(x + dx[l] * e, z + zl[l]) for l in 'LR'}
    pe = lambda x_: np.degrees(np.arctan2(MU.suelo(x_ + 26)[1] - MU.suelo(x_ - 26)[1], 52 / e))
    pies = {l: (su[l], giro + (8 if l == 'L' else 20), pe(x + dx[l] * e) * (1.0 if l == delante else .45)) for l in 'LR'}
    me = .5 * (su['L'] + su['R'])
    ca = np.array((x / e - 960 / e + ade, me[1] + cad, z))
    ma = {'R': MU.suelo(x + (abre + baston[0]) * e, z + .24) + (0, .80 + baston[1], 0), 'L': ca + (otra[0], otra[1] - cad + .10, -otra[2])}
    return plantado(c, ca, giro, incl, lado, 2.2, 0, cuello, pies, {l: np.array((1.0, .25, .10 if l == 'R' else -.05)) for l in 'LR'}, ma, {'R': np.array((-.6, -.7, .5)), 'L': np.array((-.6, -.5, -.6))},
                    {'R': ((.72, -.55, .10), (.15, .35, 1.0))}, {'R': ((66, 74, 40), (0, 2, 0, -2, -4), (24, 30, 20)), 'L': ((40, 50, 30),)}, **k)


def posa(c, q):
    if q == 'm1':
        return paso(c, 640, .28, 66, 22, .79, .08, 'L')
    if q == 'h1':
        return paso(c, 508, .24, 70, 24, .80, .08, 'R', cuello=(-6, -6, 0), baston=(.38, -.04))
    if q == 'm2':
        return paso(c, 838, .25, 64, 24, .80, .07, 'R', cuello=(-4, 0, 3), baston=(.36, .0))
    if q == 'h2':
        return paso(c, 716, .27, 72, 19, .80, .06, 'L', cuello=(-20, 8, 0))
    e = MU.e
    if q == 'm3':                                                                  # arriba: el brazo por encima del otro
        x = 936
        su = {'L': MU.suelo(x + 22, .04), 'R': MU.suelo(x - 22, .10)}
        ca = np.array((x / e - 960 / e, su['R'][1] + .865, .04))
        return plantado(c, ca, 14, 1, -2, .6, 0, (2, 12, -4), {'L': (su['L'], 26, 0), 'R': (su['R'], -14, 0)}, None,
                        {'L': ca + (.50, .535, -.10), 'R': ca + (-.36, -.02, .22)}, {'L': np.array((.4, -.4, -1.0)), 'R': np.array((-1.0, -.3, -.2))},
                        {'L': ((.80, -.42, .42), (.10, .80, .30)), 'R': ((-.25, -.55, .55), (-1.0, .1, .10))}, {'R': ((66, 74, 40), (0, 2, 0, -2, -4), (24, 30, 20)), 'L': ((22, 26, 16),)}, {'L': (10, 0)})
    x = 1004                                                                        # h3: se ríe hacia él, con las gafas en la mano
    su = {'L': MU.suelo(x + 24, .12), 'R': MU.suelo(x - 18, .02)}
    ca = np.array((x / e - 960 / e, .5 * (su['R'][1] + su['L'][1]) + .84, .05))
    return plantado(c, ca, -10, 3, 2, 1.0, 0, (4, -26, 2), {'L': (su['L'], 14, -16), 'R': (su['R'], -20, -6)}, None,
                    {'L': ca + (.33, .02, .16), 'R': ca + (-.16, .22, .26)}, {'L': np.array((1.0, -.3, -.3)), 'R': np.array((-.8, -.8, .1))}, None, {'L': ((30, 36, 22),), 'R': ((34, 40, 24),)})


def persona(c, q):
    s = QUIEN[q]
    rostro_f(c, q)
    gorro3(c, q, s['gorro'])
    gafas_v(c, (.05, .035, .03), (.30, .28, .26), 1.0) if q[1] == '3' else gafas_v(c, (.05, .035, .03), (.30, .28, .26))
    ta = prendas(c, 'dos', q)
    cuello(c, ta % 'anorak', K.material('cuello', s['anorak'], .75, brillo=.2, relieve=((700, .0005), (55, .0035)), tinte=.16))
    manos_f(c, q)
    botas_f(c, q)
    mochila_f(c, ta % 'anorak', s['mochila'])
    if q != 'h3':
        P, _ = puno(c, 'R')
        x = P[0] * MU.e + 960
        piolet_f(c, 'R', MU.suelo(x + (6 if q == 'm3' else 14), P[2] - .02), frente=(1.0, 0, .3) if q != 'm3' else (-.9, 0, .5))


SOL = [((1.0, -.42, -.42), 7.2, (1.0, .74, .50), (.36, .50, .84), .50), ((.22, -1.0, -.62), 6.4, (1.0, .95, .86), (.42, .60, .92), .62), ((-1.0, -.34, -.30), 7.0, (1.0, .56, .36), (.40, .40, .74), .46)]


ROCAS = [(250, 850, .50, 16, .20, 1.15, -.42), (92, 1010, .46, 9, .30, .60, -.3), (1468, 905, .58, 18, .24, 1.05, .46), (1700, 1010, .44, 9, .30, .45, .4), (1176, 655, .26, 6, .10, .40, .5), (1560, 800, .20, 5, .12, .26, .6), (560, 1040, .34, 7, .22, .34, -.2)]


def monta(W, H, zona=None):
    d, f, co, ci, fc = SOL[int(os.environ.get('LUZ', 0))]
    mundo_luz(ci, fc)
    alt = ladera(MU, nieve_m(), pend=1.05, romo=.22, ruido=nieve_viva(5, huellas=(-80, (470, 676, 900)[int(os.environ.get('LUZ', 0))])))
    rocas(alt, ROCAS)
    k = int(os.environ.get('PAR', 1))
    if k:
        for q in (f'm{k}', f'h{k}'):
            persona(figura('dos', q)[0], q)
    sol(d, f, co, .6)
    area((-3, 2.0, 7), (0, 0, 0), 4.0, 120, (.80, .88, 1.0))
    MU.camara(W, H, zona)


ESCENA['dos'] = dict(quien=[f'{a}{k}' for k in (1, 2, 3) for a in 'mh'], posa=posa, monta=monta)
if __name__ == '__main__':
    principal()
