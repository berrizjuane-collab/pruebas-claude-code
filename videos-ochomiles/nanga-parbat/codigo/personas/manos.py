"""manos.py — cuarenta y seis años después: dos manos ancianas reciben un piolet gastado.

    python3 manos.py cose manga
    python3 manos.py monta ../../salida/manos.exr W H muestras [izq|der]

De la viuda de Buhl solo se ven las manos: es una interpretación, no un retrato. El piolet, muy trabajado por el sol y el hielo.
"""
import sys

from alpinista import *

F_ = 'macrodetails/'
QUIEN['ella'] = dict(formas={F_ + 'caucasian-female-old': 0.85, F_ + 'caucasian-female-young': 0.15, F_ + 'universal-female-old-averagemuscle-averageweight': 0.75, F_ + 'universal-female-young-averagemuscle-averageweight': 0.25})
# visto con los ojos de ella: los antebrazos entran por abajo y el mango cruza en diagonal; la cruz, arriba a la derecha
PIE = np.array((0.575, 0.158, 0.245))
EJE = np.array((-1.0, 0.03, 0.235)) / np.linalg.norm((-1.0, 0.03, 0.235))


HUECO = np.array((0, -0.0245, 0.0135))


def pose(c):
    p = {'root': [('g', X, 4)], 'spine03': [('g', X, 4)], 'spine02': [('g', X, 5)], 'clavicle.L': [('g', Y, -10)], 'clavicle.R': [('g', Y, 10)]}
    rep = {}
    d, rep['L'], _ = dedos(c, 'L', {2: (50, 66, 40), 3: (54, 68, 42), 4: (56, 70, 42), 5: (52, 70, 44)}, abre=(8, 3, 1, -1, -4), pulgar=(16, 22, 26))
    p.update(d)
    d, rep['R'], _ = dedos(c, 'R', {2: (47, 64, 38), 3: (52, 67, 42), 4: (55, 70, 42), 5: (52, 70, 44)}, abre=(6, 3, 1, -1, -4), pulgar=(14, 24, 26))
    p.update(d)
    c.posa(p)
    r = -c.punto('spine01') + (0, 0.42, 0)
    # las palmas hacia arriba, el mango apoyado en el arranque de los dedos
    en = lambda s: PIE + EJE * s
    # se corrige dos veces: el arranque de los dedos queda tres centímetros por debajo del eje del mango, y los dedos se cierran por encima
    mu = {'L': en(0.440) + (0.004, -0.044, -0.082), 'R': en(0.690) + (-0.004, -0.050, -0.088)}
    p0, ori = p, {'L': [np.array((-0.12, 0.05, 0.97)), np.array((0.10, -0.97, 0.06))], 'R': [np.array((0.16, 0.05, 0.98)), np.array((-0.10, -0.97, 0.06))]}
    for _ in range(4):
        p = brazos(c, dict(p0), r, {'L': (mu['L'], (0.9, -0.7, -0.6)), 'R': (mu['R'], (-0.9, -0.7, -0.6))})
        p = orienta(c, p, r, 'L', *ori['L'], rep['L'])
        p = orienta(c, p, r, 'R', *ori['R'], rep['R'])
        c.posa(p, 1.0, r)
        for l, s in (('L', 0.440), ('R', 0.690)):
            m = 0.5 * (c.punto(f'finger3-1.{l}') + c.punto(f'finger4-1.{l}'))
            q = PIE + EJE * ((m - PIE) @ EJE)
            mu[l] = mu[l] + (q + HUECO - m) + EJE * (s - (m - PIE) @ EJE)
            k = c.punto(f'finger2-1.{l}') - c.punto(f'finger5-1.{l}')                 # la línea de los nudillos, paralela al mango
            k = k / np.linalg.norm(k)
            e = EJE * np.sign(k @ EJE)
            w = np.cross(k, e)
            G = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])
            G = np.eye(3) + G + G @ G / (1 + k @ e)
            ori[l] = [G @ o for o in ori[l]]
    return p, r


QUE = dict(ella=pose)
fuera = lambda V: np.abs(V[:, 0]) < 0.24                                          # del cuerpo solo se ven los brazos
CAM = dict(ojo=(0.0, 0.81, 0.08), mira=(-0.010, 0.15, 0.335), foco=36)


def piolet_viejo():
    """el mismo de 1953 tras casi medio siglo a la intemperie: madera gris abierta en grietas, acero picado"""
    e = EJE
    f = np.array((0.10, 0.30, 0.95)); f -= e * (f @ e); f /= np.linalg.norm(f)
    ld = np.cross(e, f)
    r = np.random.default_rng(53)
    n, m = 260, 40
    s, a = np.meshgrid(np.linspace(0, 1, n), np.arange(m) / m * 2 * np.pi, indexing='ij')
    ru = np.interp(np.arange(n), np.linspace(0, n, 26), r.normal(size=26))[:, None]
    ra = np.interp(s, [0, .04, .5, 1], [0.0118, 0.0135, 0.0150, 0.0165])
    veta = sum(k * np.sin(q * a + 2.2 * np.sin(s * w + z) + z) for k, q, w, z in ((.5, 7, 9, 1.0), (.35, 13, 14, 2.1), (.25, 22, 21, .4)))
    grieta = 0.0024 * np.clip(veta - 0.62, 0, 1) * 2 + 0.0008 * np.abs(ru)
    R = ra * (1 + 0.012 * ru) - grieta
    P = PIE + e * (0.86 * s)[..., None] + (0.86 * R * np.cos(a))[..., None] * ld + (1.12 * R * np.sin(a))[..., None] * f
    V = P.reshape(-1, 3)
    F = [[i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m] for i in range(n - 1) for j in range(m)]
    o = nueva('mango', bl(V), F)
    k = np.clip(veta.ravel() * 0.5 + 0.5, 0, 1)[:, None]
    C = np.array((0.36, 0.315, 0.255)) * (1 - k) + np.array((0.135, 0.105, 0.080)) * k
    C = C * (0.85 + 0.3 * np.interp(s.ravel() * n, np.linspace(0, n, 40), r.random(40)))[:, None]
    K.colorea(o, C)
    K.pon(o, K.material('madera', rug=0.75, atributo='tono', brillo=0.18, relieve=((260, 0.0004), (60, 0.0005)), tinte=0.25), 5, 1)
    top = PIE + e * 0.875
    t = np.linspace(0, 1, 24)[:, None]
    pico = top + f * 0.185 * t - e * 0.040 * t ** 2.2
    pala = top - f * 0.115 * t - e * 0.012 * t ** 2
    par = [K.tubo(pico, np.linspace(0.0112, 0.0026, 24), 12), K.tubo(pala, np.linspace(0.0108, 0.0062, 24), 12), K.tubo([top - e * 0.105, top - e * 0.055, top + e * 0.014], [0.0150, 0.0180, 0.0140], 16)]
    q = np.linspace(0, 1, 9)                                                     # la pala: una hoja que se abre hacia el filo
    an, gr = 0.011 + 0.021 * q ** 1.3, 0.0052 * (1 - 0.75 * q)
    b = pala[-1] + f * 0.022
    L = [b - f * (0.066 * x + 0.004 * (y / 0.032) ** 2 * x) + ld * y * a_ / 0.032 + e * z * g_ for x, a_, g_ in zip(q, an, gr) for y, z in ((-.032, -1), (-.016, -1), (0, -1), (.016, -1), (.032, -1), (.032, 1), (.016, 1), (0, 1), (-.016, 1), (-.032, 1))]
    par.append((np.array(L), [[i * 10 + j, i * 10 + (j + 1) % 10, i * 10 + 10 + (j + 1) % 10, i * 10 + 10 + j] for i in range(8) for j in range(10)] + [list(range(80, 90))]))
    V, F = K.une(par)
    K.pon(nueva('cruz', bl(V), F), K.material('acero', (0.300, 0.290, 0.290), 0.40, metal=0.85, relieve=((60, 0.0010), (240, 0.0005)), tinte=0.35), 4)
    V, F = K.une([K.tubo([PIE - e * 0.070, PIE - e * 0.02, PIE + e * 0.055], [0.0015, 0.0085, 0.0150], 16)])
    K.pon(nueva('regaton', bl(V), F), K.material('acero2', (0.300, 0.290, 0.290), 0.40, metal=0.85, relieve=((60, 0.0010),), tinte=0.35), 4)


def edad(c):
    """dedos más secos y nudillos más anchos: la mano se adelgaza entre articulación y articulación"""
    V = c.V[:13380]
    N = normales(c.V, c.G['body'])[:13380]
    J = np.array([c.cab[f'finger{f}-{k}.{l}'] for l in 'LR' for f in (1, 2, 3, 4, 5) for k in (2, 3)])
    d = np.linalg.norm(V[:, None] - J[None], axis=2).min(1)
    W = peso(c, [b for b in c.orden if b.startswith(('finger', 'metacarpal'))], c.W)[:13380]
    k = np.exp(-(d / 0.0085) ** 2)
    c.V[:13380] = V + N * (W * (0.0011 * k - 0.0016 * (1 - k)))[:, None]


def surcos(c):
    """las líneas de la palma y los pliegues de los dedos"""
    def f(V, C):
        for l in 'LR':
            sg = 1 if l == 'L' else -1
            w, m, i, q = (c.cab[f'{b}.{l}'] for b in ('wrist', 'finger3-1', 'finger2-1', 'finger5-1'))
            L = np.linalg.norm(m - w)
            e1 = (m - w) / L
            e2 = (i - q) - e1 * ((i - q) @ e1); an = np.linalg.norm(e2); e2 /= an
            u, v = (V - w) @ e1 / L, (V - 0.5 * (i + q)) @ e2 / an
            ma = V[:, 0] * sg > 0.44
            lin = lambda P: np.min([np.hypot(u - a, (v - b) * an / L) for a, b in suaviza(np.array(P, float), 40)], 0)
            k = np.maximum.reduce([np.exp(-(lin(p) / g) ** 2) for p, g in (([(.96, .52), (.80, .20), (.52, .05), (.20, .08), (.04, .16)], .020), ([(.93, .50), (.80, .10), (.66, -.25), (.52, -.45)], .017), ([(1.04, .20), (.93, -.02), (.84, -.30), (.80, -.52)], .017), ([(.50, -.12), (.80, -.06)], .010))])
            J = np.array([c.cab[f'finger{f_}-{h}.{l}'] for f_ in (2, 3, 4, 5) for h in (1, 2, 3)])
            for j in J:
                D = V - j
                k = np.maximum(k, 0.8 * np.exp(-((D @ e1) / 0.0016) ** 2) * (np.linalg.norm(D, axis=1) < 0.014))
            C += (np.array((0.20, 0.085, 0.055)) - C) * (0.62 * k * ma)[:, None]
    return f


def atrezo():
    piolet_viejo()


def corte(c):
    man = lambda W: peso(c, ['wrist.L', 'wrist.R'] + [b for b in c.orden if b.startswith(('finger', 'metacarpal'))], W)
    bra = lambda W: peso(c, [f'{b}.{l}' for b in BRAZO for l in 'LR'], W)
    ci, cu = c.cab['spine05'][1], c.cab['neck01'][1]
    return dict(quita=lambda V, W: (man(W) > 0.30) | (np.abs(V[:, 0]) < 0.100), holgura=lambda V, W: 0.013 + 0.010 * bra(W),
                pin=lambda V, W: np.maximum((np.abs(V[:, 0]) < 0.130) * 1.0, (man(W) > 0.10) * 1.0), masa=0.35, dobla=0.35, tenso=14, crece=0.10)


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.30, 0.38, 0.62, 1), 0.16
    c = Cuerpo(QUIEN['ella']['formas'])
    edad(c)
    pose(c)
    piolet_viejo()
    piel(c, 'curtida', lambda V: np.abs(V[:, 0]) > 0.36, frio=0.30, retoca=surcos(c))
    ta = '../../cache/manos_manga.npz'
    P, F, R = lee_tela(ta)
    o = viste(ta, K.material('punto', (0.070, 0.105, 0.175), 0.95, brillo=0.08, relieve=((330, 0.0024), (90, 0.0022)), tinte=0.18, pelusa=0.5), 2)
    for l in 'LR':                                                              # el puño vuelto
        w, e = c.punto(f'wrist.{l}'), c.punto(f'wrist.{l}') - c.punto(f'lowerarm02.{l}')
        e = e / np.linalg.norm(e)
        q = P[np.abs((P - w) @ e + 0.030) < 0.016]
        q = q[np.linalg.norm(q - w, axis=1) < 0.08]
        ce = q.mean(0) if len(q) else w - 0.03 * e
        u = np.cross(e, (0, 1, 0.2)); u /= np.linalg.norm(u); v = np.cross(e, u)
        rr = np.linalg.norm(q - ce - ((q - ce) @ e)[:, None] * e, axis=1).mean() if len(q) else 0.034
        t = np.linspace(0, 2 * np.pi, 73)
        par = [K.tubo(ce + e * (0.012 * k - 0.010) + (rr + 0.003 + 0.0010 * np.cos(28 * t))[:, None] * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v), 0.0085, 10, False) for k in range(4)]
        V, Fv = K.une(par)
        K.pon(nueva('puño', bl(V), Fv), K.material('puño', (0.078, 0.115, 0.190), 0.95, brillo=0.08, relieve=((330, 0.0024), (90, 0.0022)), tinte=0.18, pelusa=0.5), 2, 1)
    # una ventana a la izquierda, alta; y el aire de la habitación
    area((1.15, 0.80, 1.05), (0.0, 0.10, 0.42), 0.40, 44.0, (1.0, 0.86, 0.68))
    area((-1.3, 0.7, -0.1), (-0.1, 0.10, 0.40), 0.6, 4.5, (0.46, 0.60, 1.0))
    cam = dict(CAM)
    o = np.array(CAM['ojo'], float)
    for k, b in (('izq', 'finger3-1.L'), ('der', 'finger3-1.R')):
        if k in sys.argv:
            h = c.punto(b)
            cam = dict(ojo=h + (o - h) * 0.7, mira=h, foco=85)
    camara(**cam, W=W, H=H)
    pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        c = Cuerpo(QUIEN['ella']['formas'])
        p, r = pose(c)
        cose(c, p, r, 'manga', '../../cache/manos_manga.npz', **corte(c))
    elif sys.argv[1] == 'monta':
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
