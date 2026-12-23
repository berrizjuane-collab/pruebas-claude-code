"""shiva.py — Shiva, que llamó ilusión al alimento, tiende un cuenco vacío.

    python3 shiva.py cose manto
    python3 shiva.py monta ../../salida/shiva.exr W H muestras [cara|manos]
"""
import sys

from gente import *

FORMAS = {'macrodetails/caucasian-male-young': 0.6, 'macrodetails/asian-male-young': 0.4, 'macrodetails/universal-male-young-averagemuscle-averageweight': 0.45,
          'macrodetails/universal-male-young-maxmuscle-averageweight': 0.25, 'macrodetails/universal-male-young-averagemuscle-minweight': 0.30,
          'expression/units/caucasian/eyebrows-left-inner-up': 0.6, 'expression/units/caucasian/eyebrows-right-inner-up': 0.6,
          'expression/units/caucasian/eye-left-opened-up': 0.45, 'expression/units/caucasian/eye-right-opened-up': 0.45}
TELA = '../../cache/shiva_%s.npz'
CUENCO = np.array((0.03, 0.300, 0.440))


# el cuenco: perfil de torno (por fuera, por el borde y por dentro), su inclinación y dónde se apoya
PERFIL = [(0.001, 0.0), (0.034, 0.001), (0.056, 0.012), (0.074, 0.032), (0.0835, 0.056), (0.0855, 0.068), (0.0825, 0.0715), (0.079, 0.067), (0.076, 0.054), (0.066, 0.033), (0.048, 0.016), (0.028, 0.0085), (0.001, 0.007)]
BASE, INCLINA = CUENCO + (0, -0.045, 0.012), rot((1, 0, 0), 9)


def pose(c):
    p = {'root': [('g', X, 4)], 'spine05': [('g', X, 3)], 'spine04': [('g', X, 3)], 'spine03': [('g', X, 4)], 'spine02': [('g', X, 4)], 'spine01': [('g', X, 4)],
         'neck01': [('g', X, 3)], 'neck02': [('g', X, 0), ('g', Y, -2)], 'neck03': [('g', X, -4), ('g', Y, -3)], 'head': [('g', X, -8), ('g', Y, -4), ('g', Z, 5)],
         'clavicle.L': [('g', Y, -8)], 'clavicle.R': [('g', Y, 8)]}
    rep = {}
    for l in 'LR':
        d, rep[l], _ = dedos(c, l, {k: (10, 10, 6) for k in (2, 3, 4, 5)}, abre=(0, 5, 1, -3, -8), pulgar=(-6, 8, 12))
        p.update(d)
    r = np.zeros(3)
    p = brazos(c, p, r, {'L': (BASE + (0.116, -0.004, -0.088), (0.75, -0.65, -0.25)), 'R': (BASE + (-0.116, -0.004, -0.088), (-0.75, -0.65, -0.25))})
    p = orienta(c, p, r, 'L', (-0.62, -0.10, 0.78), (0.52, -0.84, 0.0), rep['L'])
    p = orienta(c, p, r, 'R', (0.62, -0.10, 0.78), (-0.52, -0.84, 0.0), rep['R'])
    dentro = lambda P: perfil_dentro(P, BASE, INCLINA, PERFIL[:6])
    for l in 'LR':
        p, f = agarra(c, p, r, l, dentro, None, (0, 5, 1, -3, -8), (16, 26, 22), ((46, 42, 24),) * 4)
        pal = np.flatnonzero(sum(c.W[:, c.ib[b]] for b in c.orden if b.startswith(('metacarpal', 'wrist')) and b.endswith(l)) > 0.5)
        print('agarre', l, {k: round(v, 2) for k, v in f.items()}, 'palma dentro', round(dentro(c.piel(pal)).max() * 1000, 1), 'mm')
    c.posa(p, 1.0, r)
    return p, r


def corte(c):
    cu, ci = c.cab['neck01'][1], c.cab['spine05'][1]
    bra = lambda W: peso(c, [f'{b}.{l}' for b in BRAZO for l in 'LR'], W)
    # un paño basto que cruza del hombro izquierdo a la cadera derecha
    dia = lambda V: V[:, 1] - (cu - 0.055) - 1.25 * np.minimum(V[:, 0] - 0.055, 0) * 1.0 - 0.9 * 0
    return dict(manto=dict(quita=lambda V, W: (dia(V) > 0.055 + 0.9 * np.maximum(V[:, 0], 0) * 0 + (V[:, 0] > 0.045) * 0.09) | (V[:, 1] > cu + 0.015) | ((V[:, 0] < 0) & (bra(W) > 0.4)) | ((V[:, 0] > 0) & (peso(c, ['upperarm02.L', 'lowerarm01.L', 'lowerarm02.L', 'wrist.L'], W) > 0.55)) | (V[:, 1] < ci - 0.10),
                           holgura=lambda V, W: 0.020 + 0.012 * bra(W), pin=lambda V, W: ((V[:, 1] < ci - 0.05) | ((V[:, 1] > cu - 0.03) & (V[:, 0] > 0.05))) * 0.9, masa=0.5, dobla=0.5, tenso=16, crece=0.07))


def monta(c, p, r, W, H, ruta, muestras):
    c.posa(p, 1.0, r)
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.14, 0.18, 0.36, 1), 0.42
    ob, malla = piel(c, 'ceniza', labios=0.25)
    # ceniza a manchas y las tres rayas en la frente, con el tercer ojo cerrado
    V, F, We = malla
    e = ojo_ref(c)
    n = len(V)
    co = np.empty(n * 4, np.float32)
    at = ob.data.color_attributes['tono']
    at.data.foreach_get('color', co)
    C = co.reshape(-1, 4)[:, :3].copy()
    x, y, z = V[:, 0], V[:, 1] - e[1], V[:, 2] - e[2]
    for k in range(3):
        s = np.exp(-((y - 0.046 - 0.0088 * k + 2.2 * x * x) / 0.0026) ** 4) * (np.abs(x) < 0.036 + 0.004 * k) * (z > -0.02)
        C += (np.array((0.72, 0.70, 0.68)) - C) * (0.85 * s)[:, None]
    s = np.exp(-(x / 0.0045) ** 2 - ((y - 0.0545) / 0.0125) ** 2) * (z > -0.02)
    C += (np.array((0.42, 0.05, 0.03)) - C) * (0.9 * s)[:, None]
    for l in 'LR':                                                          # y en los brazos
        a, b = c.cab[f'upperarm02.{l}'], c.cab[f'lowerarm01.{l}']
        t = ((V - a) @ (b - a)) / ((b - a) @ (b - a))
        for k in range(3):
            s = np.exp(-((t - 0.30 - 0.11 * k) / 0.030) ** 4) * (np.linalg.norm(V - a - np.outer(t, b - a), axis=1) < 0.08)
            C += (np.array((0.62, 0.60, 0.60)) - C) * (0.7 * s)[:, None]
    at.data.foreach_set('color', np.c_[C, np.ones(n)].astype(np.float32).ravel())
    cejas(c, malla, (0.020, 0.013, 0.012), 0.0040)
    ojos(c, c.punto('head') + (0.30, 0.0, 1.6), blanco=(0.40, 0.37, 0.37))
    Vp = c.piel(V=V, W=We)
    # el paño
    viste(TELA % 'manto', K.material('manto', (0.40, 0.17, 0.055), 0.92, brillo=0.08, relieve=((340, 0.0014), (45, 0.004)), tinte=0.28, pelusa=0.3), 2, 0.004)
    # el pelo: casquete tirante, moño de rastas enrolladas y mechones que caen
    pe = K.material('jata', (0.055, 0.030, 0.020), 0.75, brillo=0.25, relieve=((260, 0.0016), (70, 0.0045)), tinte=0.45)
    casquete(c, pe, 3, baja=-0.12, frente=0.74, holgura=0.004, pliegue=0.0006, canal=0.0010, nuca=0.55)
    g = np.random.default_rng(12)
    par = []
    for k in range(5):                                                      # el moño
        t = np.linspace(0, 2 * np.pi * 1.15, 40)
        R, h = 0.041 - 0.0072 * k, 0.108 + 0.0165 * k
        q = np.c_[R * np.cos(t + k), h + 0.010 * t / 7 + 0.003 * np.sin(5 * t), -0.088 + R * np.sin(t + k)]
        par.append(K.tubo(en_cabeza(c, q), 0.0118 * (1 + 0.10 * np.sin(t * 9 + k)), 10))
    cu = c.cab['neck01'][1] - e[1]
    for k in range(26):                                                     # los mechones: nacen en la nuca y bajan por hombros y espalda
        a = np.pi + (k / 25 - 0.5) * 3.3 + g.normal() * 0.06
        dx, dz = np.sin(a), np.cos(a)
        la = 0.20 + 0.16 * g.random() + 0.05 * np.abs(dx)
        s0 = en_cabeza(c, [(0.075 * dx, 0.035 + 0.02 * g.random(), -0.075 + 0.085 * dz), (0.092 * dx, -0.035, -0.078 + 0.098 * dz)])
        ho = s0[1] + np.array([(0.030 * dx, -0.10, 0.018 * dz - 0.012), (0.075 * dx, -0.10 - la * 0.45, 0.03 * dz + 0.015 * abs(dx)), (0.085 * dx, -0.10 - la, 0.02 * dz + 0.050 * abs(dx))])
        q = suaviza(np.vstack([s0, ho]), 10)
        q += np.cumsum(g.normal(size=q.shape), 0) * 0.0011
        q[8:] = pega(c, Vp, F, None, q[8:], 0.011)
        s = np.linspace(0, 1, len(q))
        par.append(K.tubo(q, np.interp(s, [0, .1, .8, 1], [.008, .0098, .0078, .003]) * (1 + 0.13 * np.sin(s * 55 + k)) * g.uniform(0.8, 1.15), 9))
    V_, F_ = K.une(par)
    K.pon(nueva('jata', bl(V_), F_), pe, 3, 1)
    # la luna creciente, prendida en el moño
    t = np.linspace(-2.2, 2.2, 30)
    q = np.c_[0.026 * np.sin(t), -0.026 * np.cos(t), 0 * t] @ rot((0, 1, 0), 35).T
    V_, F_ = K.tubo(en_cabeza(c, q + (0.030, 0.150, -0.046)), 0.0060 * np.cos(t / 2.2 * np.pi / 2) ** 0.8 + 0.0006, 10)
    K.pon(nueva('luna', bl(V_), F_), K.material('plata', (0.80, 0.78, 0.70), 0.25, metal=0.9), 4)
    # rudraksha
    ru = K.material('rudraksha', (0.20, 0.065, 0.030), 0.6, brillo=0.35, relieve=((420, 0.0018),), tinte=0.35)
    ba = c.cab['neck01']
    for ra, ca, rr in ((0.074, 0.020, 0.0062), (0.090, 0.115, 0.0072), (0.105, 0.195, 0.0078)):
        t = np.linspace(-np.pi, np.pi, 160)
        fr = np.clip(np.cos(t), 0, 1) ** 1.4
        q = ba + np.c_[ra * np.sin(t), 0.030 - ca * fr - 0.01, 0.010 + (ra * 1.05) * np.cos(t)]
        w = np.zeros((len(q), len(c.orden)), np.float32)
        w[:, c.ib['spine01']] = 1
        q = pega(c, Vp, F, None, c.piel(V=q, W=w), rr * 0.95, 8)
        q = np.stack([np.convolve(np.r_[q[-4:-1, i], q[:, i], q[1:4, i]], np.ones(7) / 7, 'valid') for i in range(3)], 1)
        cuentas(q, rr, ru, 4)
    for l in 'LR':
        a, b = c.punto(f'wrist.{l}'), c.punto(f'lowerarm02.{l}')
        d = (b - a) / np.linalg.norm(b - a)
        u = np.cross(d, Y); u /= np.linalg.norm(u)
        v = np.cross(d, u)
        t = np.linspace(0, 2 * np.pi, 60)
        cuentas(a + d * 0.040 + 0.034 * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v * 0.92), 0.0060, ru, 4)
    # el cuenco de barro, vacío
    V_, F_ = torno(suaviza(PERFIL, 6), 96)
    an = np.arctan2(V_[:, 2], V_[:, 0])
    V_ = V_ * (1 + 0.016 * np.sin(2 * an + 1) + 0.008 * np.sin(5 * an))[:, None] + (0, 1, 0) * (0.0022 * np.sin(3 * an + 2) * (V_[:, 1] > 0.05))[:, None]
    V_ = V_ @ INCLINA.T
    K.pon(nueva('cuenco', bl(V_ + BASE), F_), K.material('barro', (0.27, 0.115, 0.055), 0.85, brillo=0.15, relieve=((60, 0.0022), (15, 0.004)), tinte=0.4), 5, 1)
    # la única luz cálida viene de la izquierda del cuadro, donde estaría ella; detrás, luna fría
    area(CUENCO + (-0.10, 0.55, 1.35), CUENCO + (0, 0.18, -0.2), 0.45, 24.0, (1.0, 0.70, 0.40))
    area(CUENCO + (0.55, 0.9, -1.35), CUENCO + (0, 0.35, -0.3), 0.5, 22.0, (0.48, 0.62, 1.0))
    area(CUENCO + (1.6, 0.3, 0.5), CUENCO + (0, 0.1, -0.2), 1.2, 4.0, (0.55, 0.60, 0.95))
    cam = CAM
    if 'cara' in sys.argv:
        h = c.punto('head') + (0, 0.06, 0)
        cam = dict(ojo=h + (np.array(CAM['ojo']) - h) * 0.55, mira=h + ((0.03, -0.03, 0.08) if 'zoom' in sys.argv else 0), foco=150 if 'zoom' in sys.argv else 95)
    if 'manos' in sys.argv:
        cam = dict(ojo=CUENCO + (np.array(CAM['ojo']) - CUENCO) * 0.6, mira=CUENCO, foco=70)
    camara(**cam, W=W, H=H)
    pases(ruta, muestras)


CAM = dict(ojo=(1.18, 0.86, 1.62), mira=(-0.10, 0.535, 0.33), foco=46)

if __name__ == '__main__':
    c = Cuerpo(FORMAS)
    p, r = pose(c)
    if sys.argv[1] == 'cose':
        cose(c, p, r, sys.argv[2], TELA % sys.argv[2], **corte(c)[sys.argv[2]])
    else:
        monta(c, p, r, int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
