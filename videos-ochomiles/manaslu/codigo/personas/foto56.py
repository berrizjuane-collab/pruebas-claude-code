"""foto56.py — la foto de la portada: dos hombres encordados en una arista. Se ve pequeña, impresa y gris.

    python foto56.py monta ../../salida/foto56.exr W H muestras

Invención, no copia de ninguna foto real: la web dice quiénes subieron el 9 de mayo de 1956, no cómo se retrataron.
"""
import sys

from comun import *

HOMBRE = mb(asian_male_young=1.0, universal_male_young_averagemuscle_averageweight=1.0)
A = np.radians(34)                                                               # la arista sube hacia la derecha
perfil = lambda x: np.tan(A) * x + .05 * np.sin(2.1 * x + .4) + .10 * np.sin(.7 * x + 2) + .02 * np.sin(6 * x)


def anda(x0, giro, zanc, sube, mano_y, mira_):
    c = Cuerpo(HOMBRE)
    G = rot(Y, giro)
    E = lambda v: G @ np.asarray(v, float)
    p = {'root': [('g', Y, giro), ('g', E(X), 12)], 'spine03': [('g', E(X), 9)], 'spine01': [('g', E(X), 8)], 'neck01': [('g', E(X), -4 + mira_)], 'head': [('g', E(X), -8 + mira_)]}
    rep = {}
    for l in 'LR':
        d, rep[l], _ = dedos(c, l, {k: (60, 66, 36) for k in (2, 3, 4, 5)}, pulgar=(14, 24, 18))
        p.update(d)
    c.posa(p)
    cad = .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
    a, b = x0 + zanc, x0 - .22
    pa, pb = np.array((a, perfil(a) + .09, -.07)), np.array((b, perfil(b) + .10, .07))
    r = np.array((x0 - .02, pb[1] + .775 + sube, 0)) - cad
    p = piernas(c, p, r, {'L': (pa, E((.15, .1, 1))), 'R': (pb, E((-.15, .1, 1)))})
    ho = lambda l: c.punto(f'upperarm01.{l}')
    c.posa(p, 1.0, r)
    cl = np.array((x0 + zanc + .16, perfil(x0 + zanc + .16), .16))                      # dónde se clava el piolet
    p = brazos(c, p, r, {'R': (cl + (-.02, .88, 0), (-.5, -.6, .4)), 'L': (ho('L') + (.14, mano_y, -.10), (-.4, -.9, -.3))})
    c.posa(p, 1.0, r)
    return c, cl


def viste_m(c, col):
    V, F = [], []
    m = {}
    q = c.G['helper-tights']
    ids = np.unique([i for f in q for i in f])
    m = {int(a): k for k, a in enumerate(ids)}
    F = [[m[i] for i in f] for f in q]
    R0 = c.V[ids]
    N = normales(R0, F)
    gr = .030 + .016 * np.exp(-((R0[:, 1] - .12) / .12) ** 2) + .012 * (np.abs(R0[:, 0]) < .2) * (R0[:, 1] > .1)
    o = nueva('ropa', bl(c.piel(V=R0 + gr[:, None] * N, W=c.W[ids])), F)
    K.pon(o, K.material('ropa', col, .9, brillo=.05, relieve=((30, .02), (9, .05)), tinte=.3), 2, 2)
    malla = K.piel(c, 0) if 0 else None
    piel(c, 'curtida', lambda V: (V[:, 1] > .60) & (np.abs(V[:, 0]) < .16), frio=.4)
    casquete(c, K.material('gorro', tuple(.6 * x for x in col), .95, relieve=((90, .003),)), 2, baja=-.32, frente=.60, holgura=.012, canal=.0016)
    for l in 'LR':
        f, d = c.punto(f'foot.{l}'), c.Rg[f'foot.{l}'] @ (c.col[f'foot.{l}'] - c.cab[f'foot.{l}'])
        q = suaviza([f + (0, .22, 0), f + (0, .10, 0), f + .3 * d, f + d, f + d * 1.6], 8)
        V, Q = K.tubo(q, np.interp(np.linspace(0, 1, len(q)), [0, .4, .7, 1], [.075, .070, .058, .040]), 14)
        K.pon(nueva('bota', bl(V), Q), K.material('bota', (.06, .045, .04), .7), 5, 1)
        mu = c.punto(f'finger3-1.{l}')
        t = np.linspace(-1, 1, 9)
        V, Q = K.tubo(c.punto(f'wrist.{l}') + (mu - c.punto(f'wrist.{l}')) * (t[:, None] * .9 + .6), .046 * np.sqrt(1 - .8 * t ** 2), 12)
        K.pon(nueva('manopla', bl(V), Q), K.material('manopla', (.12, .09, .07), .9), 5, 1)
    esp = c.V[(np.abs(c.V[:, 0]) < .05) & (np.abs(c.V[:, 1] - .36) < .06)][:, 2].min()
    R, T = c.Rg['spine03'], c.Tg['spine03'] + c.raiz
    K.mochila(np.array((0, .12, esp - .15)) @ R.T + T, R @ rot((0, 1, 0), 180))


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.5, .6, .8, 1), .35
    c1, k1 = anda(1.35, 78, .30, -.10, -.18, -8)
    c2, k2 = anda(-1.35, 82, .20, -.05, -.30, -16)
    viste_m(c1, (.10, .09, .09)), viste_m(c2, (.20, .18, .15))
    for k in (k1, k2):
        K.piolet(k - (0, .04, 0), (-.05, 1, -.02), (1, 0, .1))
    # la cuerda, de cintura a cintura, con su comba
    a, b = c1.punto('spine05') + (-.02, -.02, .15), c2.punto('spine05') + (.05, -.02, .14)
    t = np.linspace(0, 1, 12)[:, None]
    q = a * (1 - t) + b * t - np.c_[0 * t, 1.25 * t * (1 - t), -.1 * t * (1 - t)]
    V, F = K.tubo(suaviza(q, 10), .0125, 8)
    K.pon(nueva('cuerda', bl(V), F), K.material('cuerda', (.78, .70, .52), .8), 6)
    # la arista: un filo que cae a los dos lados
    x, z = np.meshgrid(np.linspace(-6, 6, 520), np.sign(np.linspace(-1, 1, 260)) * np.abs(np.linspace(-1, 1, 260)) ** 1.5 * 6)
    r = np.random.default_rng(3)
    n = sum(np.sin(x * a_ + z * b_ + f) * h for a_, b_, f, h in zip(r.normal(0, 3, 9), r.normal(0, 3, 9), r.random(9) * 6, .05 * r.random(9)))
    y = perfil(x) - np.abs(z + .12 * np.sin(1.3 * x)) * np.where(z > 0, .95, 1.5) + n * np.clip(np.abs(z), 0, 1) - .04
    for c in (c1, c2):                                                          # y la huella
        for l in 'LR':
            f = c.punto(f'foot.{l}')
            y -= .05 * np.exp(-((x - f[0] - .05) / .16) ** 2 - ((z - f[2]) / .10) ** 2)
    g = np.arange(x.size).reshape(x.shape)
    o = nueva('nieve', bl(np.stack([x, y, z], -1).reshape(-1, 3)), np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4).tolist())
    K.pon(o, K.material('nieve', (.82, .84, .88), .8, relieve=((14, .02), (60, .006)), brillo=.2), 7)
    sol((-.62, -.55, -.35), 4.2, (1, .95, .88), .8)
    camara((.2, 1.05, 9.5), (.1, .90, 0), 62, W, H)
    pases(ruta, muestras)


if __name__ == '__main__':
    monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
