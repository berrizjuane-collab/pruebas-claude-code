"""cucharon.py — la mano de la diosa, el cucharón de oro y el cuenco que se llena.

    python3 cucharon.py ../../salida/cuenco_vacio.exr W H muestras vacio
    python3 cucharon.py ../../salida/cuenco_lleno.exr W H muestras lleno
"""
import sys

from gente import *

FORMAS = {'macrodetails/caucasian-female-young': 0.55, 'macrodetails/asian-female-young': 0.45, 'macrodetails/universal-female-young-averagemuscle-averageweight': 1.0}

HACIA = (0.10, 0.62, 0.80)                                  # adonde apunta la mano: el mango cae perpendicular, hacia delante y abajo


def pose(c):
    p = {'root': [('g', X, 4)], 'clavicle.R': [('g', Y, 8)], 'lowerarm02.R': [('t', 10)]}
    d, dorso, ancho = dedos(c, 'R', {2: (52, 62, 34), 3: (58, 68, 36), 4: (62, 70, 38), 5: (64, 66, 36)}, abre=(0, 2, 0, -2, -5), pulgar=(16, 24, 26))
    p.update(d)
    r = np.zeros(3)
    p = brazos(c, p, r, {'R': ((-0.17, 0.300, 0.36), (-0.5, -0.8, -0.1))})
    # la muñeca: la palma hacia quien mira y el puño algo caído hacia el meñique, que es como se sirve
    c.posa(p, 1.0, r)
    p['wrist.R'] = [('a', HACIA)]
    c.posa(p, 1.0, r)
    m = lambda b, q=False: c.punto(b + '.R', q)
    an = m('finger5-1') - m('finger2-1')
    e = m('finger3-1') - m('wrist')
    e /= np.linalg.norm(e)
    an -= e * (an @ e)
    an /= np.linalg.norm(an)
    quiere = np.array((0.10, -1.0, 0.3))
    quiere -= e * (quiere @ e)
    quiere /= np.linalg.norm(quiere)
    g = np.degrees(np.arctan2(np.cross(an, quiere) @ e, an @ quiere))
    p['lowerarm02.R'], p['wrist.R'] = [('t', 0.45 * g)], [('a', HACIA), ('t', 0.55 * g)]
    return p, r


def escena(modo, ruta, W, H, muestras):
    c = Cuerpo(FORMAS)
    p, r = pose(c)
    c.posa(p, 1.0, r)
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.13, 0.17, 0.34, 1), 0.35
    piel(c, 'nepali', lambda V: (V[:, 0] < -0.20))
    m = lambda b, q=False: c.punto(b + '.R', q)
    # el mango pasa por el hueco de los dedos
    ce = np.mean([m(f'finger{f}-2') * 0.5 + m(f'finger{f}-1') * 0.0 + m(f'finger{f}-3', True) * 0.5 for f in (2, 3, 4, 5)], 0)
    eje = m('finger5-2') - m('finger2-2')
    eje /= np.linalg.norm(eje)
    oro = K.material('oro', (0.83, 0.52, 0.16), 0.26, metal=1.0, relieve=((60, 0.0012), (14, 0.003)))
    print('eje del mango', eje, 'centro', ce)
    fin = ce + eje * 0.185
    lad = np.array((0, 0, 1.0))
    P = suaviza([ce - eje * 0.085, ce - eje * 0.05, ce, ce + eje * 0.08, ce + eje * 0.14, fin + (0, 0.004, 0.012), fin + (0, 0.0, 0.040)], 10)
    V, F = K.tubo(P, np.interp(np.linspace(0, 1, len(P)), [0, .03, .12, .3, .8, 1], [.004, .010, .0065, .0060, .0062, .0045]), 14)
    K.pon(nueva('mango', bl(V), F), oro, 4)
    # la pala: media esfera achatada que vuelca hacia el cuenco
    cz = np.linspace(0.02, 1, 14)
    per = [(0.048 * np.sin(q * np.pi / 2), -0.030 * np.cos(q * np.pi / 2)) for q in cz] + [(0.050, 0.0015), (0.0475, 0.0018)] + [(0.0455 * np.sin(q * np.pi / 2), -0.0275 * np.cos(q * np.pi / 2)) for q in cz[::-1]]
    V, F = torno(per)
    R = rot((1, 0, 0), 34)
    pc = fin + np.array((0, -0.004, 0.080))
    K.pon(nueva('pala', bl(V @ R.T + pc), F), oro, 4, 1)
    r_ = np.random.default_rng(3)
    a, q = r_.random(700) * 6.283, np.sqrt(r_.random(700))
    L = np.c_[0.042 * q * np.cos(a), 0.004 + 0.013 * (1 - q ** 2) - 0.006 * r_.random(700), 0.042 * q * np.sin(a)]
    granos(L @ R.T + pc, np.tile(R @ (0, 1.0, 0), (700, 1)), 5, 4)
    # pulseras
    w, co = m('wrist'), m('lowerarm01')
    d = (co - w) / np.linalg.norm(co - w)
    u = np.cross(d, (0, 1, 0))
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    t = np.linspace(0, 2 * np.pi, 49)
    for k, (s, rr, gr, met) in enumerate(((0.030, 0.0335, 0.0030, 1), (0.041, 0.0345, 0.0022, 0), (0.049, 0.0350, 0.0022, 0), (0.058, 0.0360, 0.0034, 1), (0.070, 0.0365, 0.0020, 0), (0.079, 0.0370, 0.0030, 1))):
        o = w + d * s + v * 0.002
        V, F = K.tubo(o + rr * (np.cos(t)[:, None] * u * 0.94 + np.sin(t)[:, None] * v * 1.05) + d * 0.004 * np.sin(t + k)[:, None], gr * (1 + 0.18 * np.sin(t * 24) * met), 10, False)
        K.pon(nueva('pulsera', bl(V), F), oro if met else K.material('vidrio', (0.42, 0.025, 0.045), 0.15, brillo=0.7), 4)
    # el cuenco de bronce
    cu = np.array((pc[0] + 0.004, pc[1] - 0.235, pc[2] + 0.055))
    per = [(0.001, -0.004), (0.050, -0.004), (0.054, 0.002), (0.050, 0.010), (0.072, 0.024), (0.105, 0.050), (0.126, 0.082), (0.134, 0.112), (0.139, 0.120), (0.137, 0.1235), (0.131, 0.121), (0.127, 0.110), (0.119, 0.084), (0.098, 0.054), (0.066, 0.030), (0.001, 0.024)]
    V, F = torno(suaviza(per, 6), 128)
    bro = K.material('bronce', (0.34, 0.175, 0.075), 0.36, metal=0.85, relieve=((40, 0.0016), (9, 0.004)), tinte=0.35)
    K.pon(nueva('cuenco', bl(V + cu), F), bro, 2, 1)
    n = 0
    if modo == 'lleno':
        # el montón: ángulo de reposo del arroz, unos 33°, y algún grano que se escapa
        n = 9000
        a, q = r_.random(n) * 6.283, 0.128 * np.sqrt(r_.random(n))
        h = 0.112 + 0.092 * (1 - (q / 0.128)) ** 1.05 + 0.006 * np.sin(3 * a + 1) * q / 0.128
        h = h - 0.004 * np.exp(-(q / 0.02) ** 2) * 3
        pe = 0.092 / 0.128
        N = np.c_[np.cos(a) * pe, np.ones(n), np.sin(a) * pe]
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        granos(np.c_[q * np.cos(a), h - 0.003 * r_.random(n), q * np.sin(a)] + cu, N, 5, 5)
        V, F = torno([(0.0005, 0.180), (0.03, 0.166), (0.064, 0.150), (0.10, 0.126), (0.128, 0.107)], 64)
        K.pon(nueva('masa', bl(V + cu), F), K.material('masa', (0.62, 0.53, 0.38), 0.8), 5)
        a, q = r_.random(60) * 6.283, 0.10 + 0.22 * r_.random(60) ** 1.5
        granos(np.c_[q * np.cos(a), np.full(60, 0.0), q * np.sin(a)] + cu, np.tile((0, 1.0, 0), (60, 1)), 5, 6, caos=0.05)
    # la mesa oscura
    V = np.array([(-1.5, -0.006, -1.5), (1.5, -0.006, -1.5), (1.5, -0.006, 1.5), (-1.5, -0.006, 1.5)]) + cu
    K.pon(nueva('mesa', bl(V), [[0, 3, 2, 1]], False), K.material('mesa', (0.045, 0.036, 0.040), 0.55, brillo=0.3, relieve=((14, 0.004), (90, 0.001)), tinte=0.4), 6)
    ojo = cu + (1.16, 0.42, 0.095)
    mi = cu + (0, 0.232, 0.085)
    area(cu + (0.25, 0.85, 0.75), cu + (0, 0.12, 0), 0.35, 9.0, (1.0, 0.74, 0.46))         # la luz de una lámpara, arriba a la izquierda
    area(cu + (-0.75, 0.45, -0.35), cu + (0, 0.18, 0), 0.5, 5.0, (0.55, 0.68, 1.0))         # contraluz frío
    area(cu + (0.9, 0.45, 0.35), cu + (0, 0.36, -0.12), 0.5, 3.4, (1.0, 0.80, 0.60))
    camara(ojo, mi, 43, W, H)
    pases(ruta, muestras)


if __name__ == '__main__':
    escena(sys.argv[5], sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
