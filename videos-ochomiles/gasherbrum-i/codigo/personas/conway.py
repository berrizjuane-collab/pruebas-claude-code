"""conway.py — 1892, en el glaciar: cuatro hombres de espaldas que miran una nube.   python conway.py todo hidden W H muestras

Aquí sí hay perspectiva: la cámara va detrás de ellos, a la altura de los ojos. Lo que miran lo pinta cuadros.py.
"""
import os

from figuras import *

_c = dict(corte='tweed', formas={**JOVEN, 'head/head-oval': .3}, gesto=gesto(), piel=dict(foto='young_lightskinned_male_diffuse.png', tinte=(.84, .62, .52), sangre=1.1, relieve=.0012), iris=(.05, .06, .07), edad=.7, vello=(1.1, .014, CASTANO),
          bota=(.10, .055, .03), abierta=False)
QUIEN['conway'] = dict(_c, anorak=(.21, .155, .085), pantalon=(.15, .125, .085), vendas=(.20, .17, .115))
QUIEN['guia'] = dict(_c, anorak=(.090, .082, .080), pantalon=(.075, .070, .068), vendas=(.15, .13, .10), formas={**JOVEN, 'head/head-square': .3, 'stomach/stomach-tone-decr': .2})
QUIEN['pintor'] = dict(_c, anorak=(.145, .150, .155), pantalon=(.12, .105, .085), vendas=(.12, .11, .10))
QUIEN['porteador'] = dict(_c, corte='camisa', formas={**mb(asian_male_young=.3, caucasian_male_young=.5, caucasian_male_old=.2, universal_male_young_averagemuscle_averageweight=.8, universal_male_old_averagemuscle_averageweight=.2)}, anorak=(.36, .31, .235), pantalon=(.33, .285, .215),
                          piel=dict(foto='middleage_lightskinned_male_diffuse.png', tinte=(.62, .40, .27), sangre=.9, relieve=.0012), iris=(.035, .02, .014), vello=(1.3, .02, NEGRO))
#            x, z, giro del cuerpo (180 = de espaldas)
SITIO = dict(conway=(-.28, .98, 172), guia=(.46, -.20, 190), pintor=(2.02, .30, 158), porteador=(-1.92, -1.35, 200))


def posa(c, q):
    x, z, g = SITIO[q]
    a = np.radians(g)
    ax, fr = np.array((np.cos(a), 0, -np.sin(a))), np.array((np.sin(a), 0, np.cos(a)))
    s = np.array((x, 0, z))
    pie = lambda l, sep, ade, gi: (s + (1 if l == 'L' else -1) * sep * ax + ade * fr, g + gi, 0)
    if q == 'conway':                                                              # señala con el bastón plantado; la otra mano, de visera
        return plantado(c, s + (0, .875, 0), g, -2, 1.5, .5, 0, (-16, 4, 0), {'L': pie('L', .13, .05, 16), 'R': pie('R', .15, -.10, -22)}, None,
                        {'R': s - ax * .40 + fr * .26 + (0, 1.16, 0), 'L': s + ax * .085 + fr * .185 + (0, 1.615, 0)}, {'R': -ax * .9 - fr * .3 + (0, -.6, 0), 'L': ax * 1.0 + fr * .2 + (0, .10, 0)},
                        {'L': (-ax * .95 + fr * .25 + (0, .12, 0), np.array((0, 1.0, 0)) + .25 * fr)}, {'R': ((66, 74, 40), (0, 2, 0, -2, -4), (24, 30, 20)), 'L': ((6, 10, 6), (0, 0, 0, -1, -1), (14, 10, 8))}, {'L': (10, 0)})
    if q == 'guia':                                                                 # apoyado con las dos manos en el piolet largo
        m = s + fr * .34 + (0, 1.03, 0)
        return plantado(c, s + (0, .865, 0), g, 5, -2, 1.5, 0, (-10, -8, 2), {'L': pie('L', .15, .02, 18), 'R': pie('R', .14, .10, -20)}, None,
                        {'R': m - ax * .05, 'L': m + ax * .05 + (0, .05, 0)}, {'R': -ax - fr * .3 + (0, -.3, 0), 'L': ax - fr * .3 + (0, -.3, 0)}, None, {l: ((60, 66, 36), (0, 2, 0, -2, -4), (24, 26, 18)) for l in 'LR'})
    if q == 'pintor':                                                               # dibuja: cuaderno en la izquierda, lápiz en la derecha
        return plantado(c, s + (0, .87, 0), g, 2, 2, 1.2, 0, (6, 10, 0), {'L': pie('L', .12, .10, 14), 'R': pie('R', .14, -.05, -24)}, None,
                        {'L': s + ax * .16 + fr * .34 + (0, 1.12, 0), 'R': s - ax * .10 + fr * .36 + (0, 1.16, 0)}, {'L': ax * .8 - fr * .3 + (0, -.8, 0), 'R': -ax * .9 - fr * .2 + (0, -.6, 0)},
                        {'L': (-ax * .6 + fr * .8, np.array((0, -1.0, 0)))}, {'L': ((26, 30, 20), (0, 0, 0, -1, -1), (10, 10, 6)), 'R': ((46, 50, 30), (0, 2, 0, -2, -4), (22, 24, 16))})
    return plantado(c, s + (0, .855, 0), g, 9, 0, 2.0, 0, (-4, 12, 0), {'L': pie('L', .13, .10, 10), 'R': pie('R', .13, -.08, -16)}, None,
                    {'L': s + ax * .17 + fr * .22 + (0, 1.24, 0), 'R': s - ax * .33 + fr * .24 + (0, 1.00, 0)}, {'L': ax * .25 - fr * .5 + (0, -1.0, 0), 'R': -ax * .5 - fr * .6 + (0, -.7, 0)}, None, {l: ((60, 66, 36), (0, 2, 0, -2, -4), (24, 26, 18)) for l in 'LR'})


def persona(c, q, suelo):
    s = QUIEN[q]
    rostro_f(c, q)
    casquete(c, K.material('pelo', s['vello'][2], .7, brillo=.2, relieve=((300, .003),)), 1, baja=-.42, frente=.75, holgura=.010, grueso=.004, canal=.0012, nuca=.10)
    ta = prendas(c, 'hidden', q)
    if q == 'porteador':
        turbante(c, (.50, .44, .34))
        manto_h(c)
    else:
        sombrero(c, dict(conway=(.26, .20, .12), guia=(.075, .065, .06), pintor=(.33, .29, .22))[q], ala=dict(conway=.078, guia=.066, pintor=.090)[q], incl=dict(conway=2, guia=-4, pintor=-8)[q], seed=len(q))
        cuello(c, ta % 'anorak', K.material('cuello', s['anorak'], .95, relieve=((900, .0012),), tinte=.25))
    manos_f(c, q)
    botas_f(c, q)
    # la cuerda, dada dos vueltas a la cintura
    if q != 'porteador':
        P, F, R = lee_tela(ta % 'anorak')
        a0 = .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R')) + c.Rg['spine05'] @ np.array((0, .125, 0))
        t = np.linspace(0, 2 * np.pi, 64)
        for k in range(2):
            ce = a0 + (0, .018 * k, 0)
            T_ = P[(np.abs(P[:, 1] - ce[1]) < .03) & (np.abs(R[:, 0]) < .17) & (R[:, 1] < .42)]
            an = np.arctan2(T_[:, 0] - ce[0], T_[:, 2] - ce[2])
            rr = np.array([np.linalg.norm((T_ - ce)[np.abs(np.angle(np.exp(1j * (an - b)))) < .22][:, [0, 2]], axis=1).max(initial=.10) for b in t]) + .005
            rr = np.minimum(rr, np.median(rr) * 1.35)
            rr = np.convolve(np.r_[rr[-4:-1], rr, rr[1:4]], np.ones(7) / 7, 'valid')
            cuerda(ce + np.c_[rr * np.sin(t), .006 * np.sin(2 * t + k), rr * np.cos(t)], K.material('cuerda', (.55, .46, .30), .9), .0062, 60)
    if q == 'porteador':
        baston_f(c, 'R', suelo(c, 'R', .08), .26, .014)
    if q == 'conway':
        baston_f(c, 'R', suelo(c, 'R', .10), .34, .015)
    if q == 'guia':
        P, _ = puno(c, 'R')
        piolet_f(c, 'R', np.array((P[0] + .02, 0, P[2] - .05)), frente=(1.0, 0, -.2), mango=(.36, .23, .12))
    if q == 'pintor':
        P, _ = puno(c, 'L')
        fr = np.array((np.sin(np.radians(SITIO[q][2])), 0, np.cos(np.radians(SITIO[q][2]))))
        n = np.array((0, .80, 0)) - .6 * fr
        n /= np.linalg.norm(n)
        u = np.cross(n, fr)
        u /= np.linalg.norm(u)
        V, F = K.caja(P + n * .03 + fr * .06, (.26, .012, .19), np.stack([u, n, np.cross(u, n)], 1))
        K.pon(nueva('cuaderno', bl(V), F), K.material('papel', (.72, .66, .52), .9), 5)


def manto_h(c):
    """la manta del porteador sobre los hombros y el fardo a la espalda, sujeto con una cuerda"""
    b = c.Rg['spine02']
    o = c.punto('spine02') + b @ np.array((0, .10, -.235))
    m = K.material('fardo', (.30, .235, .15), .95, brillo=.05, relieve=((260, .003), (22, .012)), tinte=.3)
    r = np.random.default_rng(4)
    a, e = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 40), np.arange(56) / 56 * 2 * np.pi, indexing='ij')
    f = lambda x, p: np.sign(x) * np.abs(x) ** p
    V = np.stack([.24 * f(np.cos(a), .55) * f(np.cos(e), .6), .33 * f(np.sin(a), .6), .165 * f(np.cos(a), .55) * f(np.sin(e), .6)], -1).reshape(-1, 3)
    V = V * (1 + .05 * np.sin(V @ (r.normal(size=3) * 16) + 1))[:, None]
    V *= (1 - .10 * np.exp(-((np.abs(V[:, 1]) - .12) / .016) ** 2) - .08 * np.exp(-((V[:, 0]) / .014) ** 2))[:, None]
    F = [[i * 56 + j, i * 56 + (j + 1) % 56, (i + 1) * 56 + (j + 1) % 56, (i + 1) * 56 + j] for i in range(39) for j in range(56)]
    K.pon(nueva('fardo', bl(V @ b.T + o), F), m, 5, 1)
    cu = K.material('cuerda2', (.42, .34, .20), .9)
    t = np.linspace(0, 2 * np.pi, 50)
    for y in (-.12, .12):
        cuerda(np.c_[.243 * f(np.cos(t), .6), np.full(50, y), .170 * f(np.sin(t), .6)] @ b.T + o, cu, .006, 50)
    for sg in (-1, 1):
        q = np.array([(sg * .12, .26, .12), (sg * .135, .30, .22), (sg * .13, .20, .345), (sg * .15, .05, .33), (sg * .19, -.10, .22), (sg * .20, -.16, .10)])
        cuerda(np.stack([np.interp(np.linspace(0, 5, 40), np.arange(6), q[:, i]) for i in range(3)], 1) @ b.T + o, cu, .009, 40)


def monta(W, H, zona=None):
    mundo_luz((.42, .55, .80), .55)
    n = K.nieve(0.0, [(sx + dx, sz + dz, .07, .15, 0, .05) for sx, sz, _ in SITIO.values() for dx in (-.14, .14) for dz in (.9, 1.7, 2.6, 3.4)], [], x=(-5.5, 5.5), z=(-7, 4.4), paso=.016, seed=12, rug=.7)
    for o in bpy.data.objects:
        if o.name.startswith('nieve'):
            for v in o.data.materials:
                v.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.62, .66, .74, 1)
    su = lambda c, l, d: np.array((puno(c, l)[0][0] - .03, 0, puno(c, l)[0][2] - d))
    if os.environ.get('GENTE', '1') != '0':
        for q in SITIO:
            persona(figura('hidden', q)[0], q, su)
    sol((-.66, -.60, .46), 4.2, (1.0, .87, .70), 1.2)                                   # mirando al este, por la mañana: el sol, a la derecha y de frente
    camara((0, 1.62, 6.05), (0, 1.945, 0), 28, W, H)
    if zona:
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = zona[0], zona[1], 1 - zona[3], 1 - zona[2]


ESCENA['hidden'] = dict(quien=list(SITIO), posa=posa, monta=monta)
if __name__ == '__main__':
    principal()
