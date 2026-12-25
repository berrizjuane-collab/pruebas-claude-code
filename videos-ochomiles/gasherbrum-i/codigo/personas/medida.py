"""medida.py — 1856, en lo alto de una loma: el oficial mira por el teodolito, uno le da sombra y otro apunta. La loma es S(x).

    python medida.py todo k5 W H muestras
"""
import os

from figuras import *

MU = Mundo(150)
_b = dict(gesto=gesto(**par('LowerLidUp', .4)), edad=.7, bota=(.09, .055, .035), abierta=True)
QUIEN['oficial'] = dict(_b, corte='levita', formas={**JOVEN, 'head/head-oval': .35, 'head/head-fat-decr': .3}, piel=dict(foto='young_lightskinned_male_diffuse.png', tinte=(.84, .62, .52), sangre=1.1, relieve=.0012), iris=(.05, .07, .10), vello=(1.2, .018, CASTANO),
                        anorak=(.052, .070, .125), pantalon=(.34, .325, .29))
_i = dict(_b, corte='camisa', formas={**mb(asian_male_young=.3, caucasian_male_young=.5, caucasian_male_old=.2, universal_male_young_averagemuscle_averageweight=.8, universal_male_old_averagemuscle_averageweight=.2)},
          piel=dict(foto='middleage_lightskinned_male_diffuse.png', tinte=(.66, .43, .29), sangre=.9, relieve=.0012), iris=(.035, .02, .014), vello=(1.4, .022, NEGRO))
QUIEN['sombra'] = dict(_i, anorak=(.62, .58, .49), pantalon=(.56, .52, .44))
QUIEN['escriba'] = dict(_i, anorak=(.30, .33, .30), pantalon=(.55, .50, .42), formas={**_i['formas'], 'head/head-round': .3})
PALO = np.array((.26, 1.0, .02)) / np.linalg.norm((.26, 1.0, .02))
TEO = 962                                                                          # la columna del teodolito


def eje_teo():
    return MU.suelo(TEO, .10)


def posa(c, q):
    e = MU.e
    if q == 'oficial':                                                              # doblado sobre el ocular
        x = 846
        su = {'L': MU.suelo(x - 14, -.10), 'R': MU.suelo(x + 22, .22)}
        ca = np.array((x / e - 960 / e - .06, .5 * (su['L'][1] + su['R'][1]) + .845, .06))
        t = eje_teo()
        return plantado(c, ca, 84, 22, 0, 4.0, 0, (-12, 0, 0), {'L': (su['L'], 70, -8), 'R': (su['R'], 96, 6)}, None,
                        {'R': t + (-.20, 1.20, .15), 'L': t + (-.18, 1.13, -.16)}, {'R': np.array((-.3, -.9, .6)), 'L': np.array((-.3, -.9, -.6))}, None, {l: ((34, 40, 24), (0, 0, 0, -1, -1), (18, 20, 12)) for l in 'LR'})
    if q == 'sombra':                                                               # detrás, con el parasol en alto
        x = 752
        su = {'L': MU.suelo(x + 20, -.04), 'R': MU.suelo(x - 22, .16)}
        ca = np.array((x / e - 960 / e, .5 * (su['L'][1] + su['R'][1]) + .862, .06))
        return plantado(c, ca, 58, 2, -2, .8, 0, (-10, 8, 0), {'L': (su['L'], 66, 10), 'R': (su['R'], 34, 8)}, None,
                        {'R': ca + (.31, .30, .20), 'L': ca + np.array((.31, .30, .16)) + .40 * PALO}, {'R': np.array((.2, -.9, .5)), 'L': np.array((.4, -.8, -.5))}, None, {l: ((62, 68, 38), (0, 2, 0, -2, -4), (24, 28, 18)) for l in 'LR'})
    x = 1078                                                                        # el que apunta, sentado sobre una caja a la derecha, mirando la libreta
    s = MU.suelo(x, .30)
    ca = s + (0, .50, .02)
    pl = lambda dx, z: MU.suelo(x + dx * e, z)
    return plantado(c, ca, 40, 12, 0, 5.0, 0, (22, -8, 0), {'L': (pl(.40, .36), 52, -14), 'R': (pl(.16, .66), 26, -8)}, {'L': np.array((.9, .8, .3)), 'R': np.array((.5, .8, .9))},
                    {'L': ca + (.36, .26, .24), 'R': ca + (.18, .29, .38)}, {'L': np.array((.6, -.8, -.2)), 'R': np.array((-.5, -.8, .3))}, {'L': ((-.35, .10, .9), (.1, -1.0, .1))}, {'L': ((26, 30, 20), (0, 0, 0, -1, -1), (10, 10, 6)), 'R': ((46, 50, 30), (0, 2, 0, -2, -4), (22, 24, 16))})


def teodolito():
    """un teodolito de tránsito de mediados del XIX: tres patas, limbo horizontal, dos horquillas, limbo vertical y anteojo"""
    lat = K.material('laton', (.52, .33, .11), .30, metal=.85, relieve=((180, .0008),))
    ma = K.material('caoba', (.20, .085, .035), .45, brillo=.4, relieve=((60, .001),), tinte=.3)
    b = eje_teo()
    par = []
    for a in (20, 140, 260):
        d = np.array((np.cos(np.radians(a)), 0, np.sin(np.radians(a))))
        p = b + d * .40
        y = float(MU.suelo(960 + p[0] * MU.e)[1])
        par.append(K.tubo([np.array((p[0], y - .05, p[2])), b + d * .20 + (0, .55, 0), b + d * .07 + (0, 1.04, 0)], [.011, .021, .019], 10))
    V, F = K.une(par)
    K.pon(nueva('patas', bl(V), F), ma, 5)
    o = b + (0, 1.06, 0)
    def rueda(ce, R, r, eje):
        t = np.linspace(0, 2 * np.pi, 41)
        u = np.cross(eje, (0, 1.0, 0) if abs(eje[1]) < .9 else (1.0, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(eje, u)
        P = ce + R * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w)
        return [K.tubo(np.vstack([P, P[1:3]]), r, 8, False)] + [K.tubo([ce, ce + R * (np.cos(a) * u + np.sin(a) * w)], .0035, 6) for a in np.arange(6) * np.pi / 3]
    k = np.array((np.cos(.14), .035, np.sin(.14)))                                   # hacia dónde mira el anteojo: a la derecha y un pelo arriba
    k /= np.linalg.norm(k)
    n = np.cross(k, (0, 1.0, 0))
    n /= np.linalg.norm(n)
    par = [K.tubo([o - (0, .03, 0), o + (0, .05, 0)], [.050, .032], 16)] + rueda(o + (0, .055, 0), .135, .0085, np.array((0, 1.0, 0)))
    for s in (-1, 1):
        par.append(K.tubo([o + (0, .06, 0) + s * n * .045, o + (0, .14, 0) + s * n * .070, o + (0, .245, 0) + s * n * .060], [.011, .009, .010], 10))
    q = o + (0, .245, 0)
    par += rueda(q + n * .042, .090, .0065, n)
    par += [K.tubo([q - k * .20, q - k * .165, q - k * .16, q + k * .13, q + k * .135, q + k * .22], [.012, .012, .017, .021, .027, .028], 18), K.tubo([q - n * .07, q + n * .07], .008, 8)]
    V, F = K.une(par)
    K.pon(nueva('teodolito', bl(V), F), lat, 5)
    return q


def parasol(c):
    """tela clara sobre ocho varillas, un poco vencida"""
    A_, B_ = puno(c, 'R')[0], puno(c, 'L')[0]
    P, e = .5 * (A_ + B_), (B_ - A_) / np.linalg.norm(B_ - A_)
    top = P + e * 1.0
    V, F = K.tubo([P - e * .32, top], .012, 10)
    K.pon(nueva('palo', bl(V), F), K.material('baston', (.30, .19, .10), .6), 5)
    u = np.cross(e, (0, 0, 1.0))
    u /= np.linalg.norm(u)
    w = np.cross(u, e)
    n, k = 97, 16
    a = np.linspace(0, 2 * np.pi, n)[:-1]
    V = []
    for i in range(k):
        t = i / (k - 1)
        R_ = .86 * np.sin(t * 1.32) / np.sin(1.32) * (1 - .055 * t * (1 - np.abs(np.cos(4 * a))) ** 1.0)
        h = -.30 * t ** 2.1 - .035 * t * (1 - np.abs(np.cos(4 * a))) + .012 * np.sin(3 * a + 1) * t
        V.append(top + (R_ * np.cos(a))[:, None] * u + (R_ * np.sin(a))[:, None] * w + h[:, None] * e)
    V = np.concatenate(V)
    F = [[i * 96 + j, i * 96 + (j + 1) % 96, (i + 1) * 96 + (j + 1) % 96, (i + 1) * 96 + j] for i in range(k - 1) for j in range(96)]
    o = nueva('parasol', bl(V), F)
    m = K.material('parasol', (.66, .56, .38), .9, relieve=((500, .0008), (24, .004)), tinte=.16)
    for q in m.node_tree.nodes:
        if q.type == 'BSDF_PRINCIPLED' and 'Transmission Weight' in q.inputs:
            q.inputs['Transmission Weight'].default_value = 0
    o.modifiers.new('g', 'SOLIDIFY').thickness = .002
    K.pon(o, m, 5, 1)
    par = [K.tubo([top - e * .30, top + .55 * (np.cos(t) * u + np.sin(t) * w) - e * .14], .004, 6) for t in np.arange(8) * np.pi / 4]
    V, F = K.une(par)
    K.pon(nueva('varillas', bl(V), F), K.material('baston2', (.22, .14, .08), .6), 5)


def persona(c, q):
    s = QUIEN[q]
    rostro_f(c, q)
    casquete(c, K.material('pelo', s['vello'][2], .7, brillo=.2, relieve=((300, .003),)), 1, baja=-.36, frente=.75, holgura=.009, grueso=.004, canal=.0012, nuca=.08)
    ta = prendas(c, 'k5', q)
    if q == 'oficial':
        salacot(c, (.60, .55, .44), -2)
        cuello(c, ta % 'anorak', K.material('cuello', s['anorak'], .92, relieve=((900, .0008),), tinte=.18))
    else:
        turbante(c, (.62, .56, .44) if q == 'sombra' else (.42, .10, .06), seed=len(q))
    manos_f(c, q)
    botas_f(c, q)
    if q == 'sombra':
        parasol(c)
    if q == 'escriba':
        L_, R_ = puno(c, 'L')[0], puno(c, 'R')[0]
        n = np.array((-.10, .86, .30))
        n /= np.linalg.norm(n)
        u = np.array((.75, 0, -.65))
        u -= n * (u @ n)
        u /= np.linalg.norm(u)
        V, F = K.caja(.5 * (L_ + R_) - (0, .035, 0), (.30, .018, .21), np.stack([u, n, np.cross(u, n)], 1))
        K.pon(nueva('libreta', bl(V), F), K.material('papel', (.78, .72, .58), .9), 5)
        ce = .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R')) - (0, .30, .02)
        V, F = K.caja(ce, (.46, .40, .34), rot(Y, 38) @ np.eye(3))
        K.pon(nueva('caja', bl(V), F), K.material('tabla', (.30, .19, .10), .75, relieve=((40, .003),), tinte=.35), 5)


def piedras(alt, n=420, seed=5):
    """cantos medio enterrados y matas secas: lo que hace que una loma sea una loma"""
    r = np.random.default_rng(seed)
    par, mat = [], []
    for i in range(n):
        z = .10 + 4.6 * r.random() ** .8
        x = r.uniform(-6.6, 6.6)
        t = r.uniform(.025, .085) * (1 + 1.6 * (r.random() < .08)) * (.7 + .2 * z)
        c = np.array((x, float(alt(x, z).ravel()[0]), z))
        a, b = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 7), np.arange(9) / 9 * 2 * np.pi, indexing='ij')
        V = np.stack([np.cos(a) * np.cos(b), np.sin(a), np.cos(a) * np.sin(b)], -1).reshape(-1, 3)
        V = V * (1 + .28 * np.sin(V @ (r.normal(size=3) * 3) + 6 * r.random()))[:, None] * t * (r.uniform(.8, 1.5), r.uniform(.45, .8), 1)
        F = [[k * 9 + j, k * 9 + (j + 1) % 9, (k + 1) * 9 + (j + 1) % 9, (k + 1) * 9 + j] for k in range(6) for j in range(9)]
        par.append((V + c + (0, t * .12, 0), F))
    V, F = K.une(par)
    K.pon(nueva('cantos', bl(V), F), K.material('canto', (.30, .25, .19), .9, relieve=((60, .004), (20, .010)), tinte=.35), 20)
    for i in range(260):
        z = .05 + 4.2 * r.random() ** .9
        x = r.uniform(-6.6, 6.6)
        c = np.array((x, float(alt(x, z).ravel()[0]) - .01, z))
        for _ in range(16):
            d = np.array((r.normal(0, .5), 1.0, r.normal(0, .5)))
            L = r.uniform(.05, .17)
            mat.append(K.tubo([c, c + d * L * .6, c + d * L + (r.normal(0, .02), -.012, 0)], [.0032, .0024, .0008], 4, False))
    V, F = K.une(mat)
    K.pon(nueva('matas', bl(V), F), K.material('mata', (.40, .29, .13), .95, tinte=.3), 20)


def monta(W, H, zona=None):
    mundo_luz((.62, .62, .66), .42)
    m = K.material('loma', (.215, .165, .105), .95, relieve=((7, .030), (26, .016), (90, .006)), tinte=.35)
    r = lambda x, z, h: (.62 * ruido3(x * .9, z * .9, .32, 25) * np.clip(h, 0, 1.4) + .30 * np.abs(ruido3(x + .4 * z, z, 1.1, 26)) * np.clip(h * 1.5, 0, 1) + .10 * ruido3(x, z, 3.2, 27, 4) * np.clip(h * 4, 0, 1))
    alt = ladera(MU, m, pend=.95, romo=.35, ruido=r)
    piedras(alt)
    if os.environ.get('GENTE', '1') != '0':
        for q in ESCENA['k5']['quien']:
            persona(figura('k5', q)[0], q)
        teodolito()
    sol((-.80, -.42, .30), 5.0, (1.0, .82, .58), .7)                                 # la tarde viene de la derecha y de atrás
    MU.camara(W, H, zona)


ESCENA['k5'] = dict(quien=['oficial', 'sombra', 'escriba'], posa=posa, monta=monta)
if __name__ == '__main__':
    principal()
