"""arrozal.py — una mujer trasplanta arroz: doblada por la cadera, los pies en el barro y la mano en el agua.

    python3 arrozal.py cose blusa | falda
    python3 arrozal.py monta ../../salida/arrozal.exr W H muestras
"""
import sys

from gente import *

FORMAS = {'macrodetails/asian-female-young': 0.75, 'macrodetails/caucasian-female-young': 0.25, 'macrodetails/universal-female-young-averagemuscle-averageweight': 1.0}
TELA = '../../cache/arrozal_%s.npz'


def pose(c):
    p = {'root': [('g', X, 50), ('g', Y, -8)],
         'spine05': [('g', X, 8)], 'spine04': [('g', X, 9)], 'spine03': [('g', X, 9), ('g', Y, -4)], 'spine02': [('g', X, 6), ('g', Y, -5)], 'spine01': [('g', X, 4)],
         'neck01': [('g', X, -8)], 'neck02': [('g', X, -10)], 'neck03': [('g', X, -8), ('g', Y, 4)], 'head': [('g', X, -4), ('g', Y, 6), ('g', Z, -5)],
         'clavicle.R': [('g', Y, 14)], 'clavicle.L': [('g', Y, -8)]}
    d, *_ = dedos(c, 'R', {2: (24, 26, 14), 3: (30, 30, 16), 4: (36, 34, 18), 5: (42, 36, 18)}, abre=(0, 2, 0, -2, -5), pulgar=(14, 16, 14))
    p.update(d)
    d, *_ = dedos(c, 'L', {2: (44, 50, 26), 3: (48, 54, 28), 4: (52, 56, 30), 5: (54, 56, 30)}, abre=(0, 2, 0, -2, -5), pulgar=(14, 22, 20))
    p.update(d)
    c.posa(p)
    # los pies en el barro: se resuelven las piernas desde la cadera
    cad = 0.5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
    r = np.array((0, 0.70, -0.10)) - cad
    p = piernas(c, p, r, {'L': ((0.17, 0.015, 0.10), (0.25, 0, 1.0)), 'R': ((-0.15, 0.015, -0.16), (-0.25, 0, 1.0))})
    p['foot.L'], p['foot.R'] = [('a', (0.15, -0.55, 0.85))], [('a', (-0.15, -0.55, 0.85))]
    p = brazos(c, p, r, {'R': ((-0.10, 0.155, 0.62), (-0.7, 0.2, -0.5)), 'L': ((0.24, 0.40, 0.46), (0.9, 0.1, -0.4))})
    p['wrist.R'] = [('a', (0.10, -0.86, 0.30))]
    p['wrist.L'] = [('a', (-0.10, -0.55, 0.75))]
    return p, r


def corte(c):
    ci, cu = c.cab['spine05'][1], c.cab['neck01'][1]
    ante = lambda W: peso(c, [f'{b}.{l}' for b in ('lowerarm01', 'lowerarm02', 'wrist') for l in 'LR'] + [b for b in c.orden if b.startswith(('finger', 'metacarpal'))], W)
    bra = lambda W: peso(c, [f'{b}.{l}' for b in BRAZO for l in 'LR'], W)
    return dict(
        blusa=dict(grupo='helper-tights', n=2, quita=lambda V, W: (ante(W) > 0.45) | (V[:, 1] > cu + 0.012) | ((V[:, 1] < ci - 0.03) & (bra(W) < 0.5)),
                   holgura=lambda V, W: 0.016 + 0.010 * bra(W), pin=lambda V, W: np.maximum((V[:, 1] > cu - 0.02) * 1.0, ((V[:, 1] < ci + 0.0) & (bra(W) < 0.5)) * 1.0),
                   masa=0.22, dobla=0.15, crece=0.04),
        falda=dict(grupo='helper-skirt', n=2, quita=lambda V, W: V[:, 1] < -0.50, holgura=lambda V, W: 0.016 + 0.05 * ss(0.0, -0.4, V[:, 1]),
                   pin=lambda V, W: (V[:, 1] > ci - 0.015) * 1.0, masa=0.35, dobla=0.35, crece=0.05))


def mira_de(q):
    """gira la mirada a la izquierda del cuadro para que ella quede en el tercio derecho"""
    o, m = np.array(q['ojo'], float), np.array(q['mira'], float)
    return o + rot((0, 1, 0), -np.degrees(q['giro'])) @ (m - o)


def tallos(P, alto, seed, n=5, abre=0.28, idx=5, color=(0.16, 0.36, 0.06)):
    """matas de arroz: unas hojas finas por mata"""
    r = np.random.default_rng(seed)
    m = len(P) * n
    b = np.repeat(np.asarray(P, float), n, 0) + r.normal(size=(m, 3)) * (0.010, 0, 0.010)
    d = np.c_[r.normal(size=m) * abre, np.ones(m), r.normal(size=m) * abre]
    L = np.repeat(np.broadcast_to(alto, (len(P),)), n) * r.uniform(0.7, 1.2, m)
    s = np.linspace(0, 1, 6)[None, :, None]
    cae = np.c_[d[:, 0], np.zeros(m), d[:, 2]]
    Q = b[:, None] + L[:, None, None] * (d[:, None] * s + cae[:, None] * 1.3 * s ** 2.2 - np.array((0, 0.25, 0)) * s ** 3)
    h = bpy.data.hair_curves.new('tallos')
    h.add_curves([6] * m)
    h.position_data.foreach_set('vector', bl(Q.reshape(-1, 3)).astype(np.float32).ravel())
    ra = h.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', np.tile(np.array((1, 1.1, 1, .8, .5, .1)) * 0.0026, m).astype(np.float32))
    o = bpy.data.objects.new('tallos', h)
    bpy.context.scene.collection.objects.link(o)
    return K.pon(o, K.material('hoja', color, 0.5, brillo=0.3, tinte=0.35), idx)


def ruido(X, Z, cx, cz, r):
    import cv2
    g = r.random((int(np.ptp(Z) / cz) + 6, int(np.ptp(X) / cx) + 6)).astype(np.float32)
    return cv2.remap(g, ((X - X.min()) / cx + 1).astype(np.float32), ((Z - Z.min()) / cz + 1).astype(np.float32), cv2.INTER_CUBIC) - 0.5


def bancales():
    """la ladera escalonada. El suelo de la mujer está en y = 0; detrás bajan y luego suben los bancales"""
    import cv2
    r = np.random.default_rng(4)
    # coordenadas de cámara: a = hacia el fondo, b = a la derecha
    a = np.concatenate([np.linspace(-6, 30, 720, endpoint=False), np.linspace(30, 260, 900)])
    b = np.linspace(-1, 1, 1100)
    A, T = np.meshgrid(a, b, indexing='ij')
    B = T * (7 + 0.62 * np.maximum(A + 5, 0))
    G = lambda cx, cz: ruido(B, A, cx, cz, r)
    # la forma grande: una vaguada que baja por la izquierda y una loma que sube a la derecha
    f = -0.055 * np.maximum(A - 3, 0) - 0.10 * np.minimum(9 * np.logaddexp(0, (-B - 6) / 9), 60) + 0.30 * 9 * np.logaddexp(0, (B - 12 - 0.02 * A) / 9) + 0.16 * np.maximum(A - 95, 0) + 5.0 * G(38, 34) * K.ss(4, 40, A) + 1.0 * G(9, 9) * K.ss(2, 14, A)
    dh = 0.55 + 0.75 * K.ss(8, 90, A)
    niv = np.floor(f / 0.9)
    q = f / 0.9 - niv
    hum = q > 0.24                                                   # plano inundado; lo demás es el talud
    h = 0.9 * (niv + K.ss(0.0, 0.22, q))
    lomo = np.exp(-((q - 0.25) / 0.045) ** 2) * 0.14                 # el caballón que retiene el agua
    y = h - 0.9 * np.floor(f[0:1, 550:551] / 0.9) - 0.9 + lomo + (~hum) * 0.05 * G(0.5, 0.5)
    return A, B, y.astype(np.float32), hum & (lomo < 0.02), q


def monta(c, p, r, W, H, ruta, muestras):
    c.posa(p, 1.0, r)
    sc = vacia()
    # cielo para los reflejos: claro y cálido abajo, azul arriba
    nt = sc.world.node_tree
    bg = nt.nodes['Background']
    tc, sp, rp = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], rp.inputs[0]); nt.links.new(rp.outputs[0], bg.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0.0, (1.0, 0.72, 0.46, 1), 0.55, (0.12, 0.24, 0.55, 1)
    n = e.new(0.24); n.color = (0.66, 0.60, 0.64, 1)
    bg.inputs[1].default_value = 1.0
    sol(-np.array(SOL), 4.2, (1.0, 0.80, 0.55), 1.2)
    _, malla = piel(c, 'nepali')
    cejas(c, malla)
    ojos(c, c.punto('wrist.R'))
    # ropa: blusa granate, falda estampada, faja amarilla y pañuelo
    ro = viste(TELA % 'blusa', K.material('blusa', (0.40, 0.035, 0.050), 0.8, brillo=0.15, relieve=((500, 0.0006), (50, 0.003)), tinte=0.18, pelusa=0.3), 2)
    d = np.load(TELA % 'falda', allow_pickle=True)['R']
    an = np.arctan2(d[:, 0], d[:, 2])
    fl = 0.5 + 0.5 * np.sin(an * 26) * np.sin(d[:, 1] * 95)
    C = np.array((0.045, 0.075, 0.19)) + (np.array((0.62, 0.42, 0.16)) - (0.045, 0.075, 0.19)) * K.ss(0.78, 0.95, fl)[:, None]
    C = np.where((d[:, 1] < -0.445)[:, None], (0.50, 0.05, 0.06), C)
    fa = viste(TELA % 'falda', K.material('falda', rug=0.85, atributo='tono', brillo=0.12, relieve=((500, 0.0006), (40, 0.003)), tinte=0.15, pelusa=0.2), 3, sub=0)
    K.colorea(fa, C)
    fa.modifiers.new('s', 'SUBSURF').render_levels = 1
    # la faja: tela dada varias vueltas sobre la cintura ya posada
    ci = c.cab['spine05'][1]
    # cada vuelta mide la ropa que tiene debajo (blusa y falda ya caídas) y se ciñe a ella
    ro_ = [np.load(TELA % k, allow_pickle=True)['P'] for k in ('blusa', 'falda')]
    Q = np.concatenate(ro_)
    Q = np.stack([Q[:, 0], Q[:, 2], -Q[:, 1]], -1)
    hu = lambda q: np.asarray(q) @ c.Rg['spine05'].T + c.Tg['spine05'] + c.raiz
    ce, ej = hu((0, ci - 0.005, 0.0)), c.Rg['spine05'] @ Y
    ex, ez = c.Rg['spine05'] @ X, c.Rg['spine05'] @ Z
    D = Q - ce
    al, dx, dz = D @ ej, D @ ex, D @ ez
    cer = (np.abs(al) < 0.10) & (np.hypot(dx, dz) < 0.24)
    al, rq, aq = al[cer], np.hypot(dx, dz)[cer], np.arctan2(dx, dz)[cer]
    t = np.linspace(0, 2 * np.pi, 73)[:-1]
    par = []
    for k in range(8):
        y = -0.050 + 0.0135 * k + 0.008 * np.sin(t + k * 0.8)
        rr = []
        for x, yy in zip(t, y):
            w = (np.abs(np.angle(np.exp(1j * (aq - x)))) < 0.13) & (np.abs(al - yy) < 0.016)
            rr.append(np.percentile(rq[w], 88) if w.sum() > 4 else np.nan)
        rr = np.array(rr)
        ok = ~np.isnan(rr)
        rr = np.interp(t, t[ok], rr[ok], period=2 * np.pi)
        rr = np.convolve(np.r_[rr[-3:], rr, rr[:3]], np.ones(7) / 7, 'valid') + 0.004 + 0.003 * (k % 2)
        aro = ce + np.outer(rr * np.sin(t), ex) + np.outer(rr * np.cos(t), ez) + np.outer(y, ej)
        par.append(K.tubo(np.vstack([aro, aro[:1]]), 0.0125 + 0.002 * np.sin(3 * np.linspace(0, 6.28, 73) + k), 10, False))
    V, F = K.une(par)
    K.pon(nueva('faja', bl(V), F), K.material('faja', (0.66, 0.36, 0.055), 0.9, brillo=0.1, relieve=((300, 0.0012), (45, 0.004)), tinte=0.22, pelusa=0.3), 2, 1)
    pa = K.material('panuelo', (0.70, 0.45, 0.20), 0.88, brillo=0.12, relieve=((450, 0.0007), (45, 0.004)), tinte=0.25, pelusa=0.3)
    casquete(c, pa, 2, baja=-0.22, sube=0.030, holgura=0.012, pliegue=0.0022, nuca=0.75, bulto=lambda az, el: 0.030 * np.exp(-((np.angle(np.exp(1j * (az - np.pi))) / 0.6) ** 2 + ((el - 0.05) / 0.45) ** 2)))
    # el nudo, en la nuca, y dos puntas que cuelgan por su peso
    nu = en_cabeza(c, [(0, -.022, -.172)])[0]
    V, F = K.tubo(suaviza(nu + np.array([(-.022, 0, 0), (0, .006, -.006), (.022, 0, 0)]), 6), [.006] + [.015] * 11 + [.006], 10)
    K.pon(nueva('nudo', bl(V), F), pa, 2, 1)
    for sx, la in ((-1, 0.10), (1, 0.13)):
        q = nu + np.array([(0.004 * sx, 0, -.004), (.016 * sx, -.012, -.020), (.030 * sx, -.45 * la, -.026), (.036 * sx, -la, -.018)])
        q = suaviza(q, 8)
        w = np.interp(np.linspace(0, 1, len(q)), [0, .25, 1], [.006, .018, .030])
        V = np.concatenate([q + np.c_[-w, 0 * w, 0.4 * w], q + np.c_[w, 0 * w, -0.4 * w]])
        ob = nueva('punta', bl(V), [[k, k + 1, len(q) + k + 1, len(q) + k] for k in range(len(q) - 1)])
        ob.modifiers.new('g', 'SOLIDIFY').thickness = 0.004
        K.pon(ob, pa, 2, 1)
    # el manojo de plantones en la izquierda, y la mata que la derecha está clavando
    m = lambda b: c.punto(b + '.L')
    ce = np.mean([m(f'finger{f}-2') for f in (2, 3, 4, 5)], 0) * 0.5 + 0.5 * m('finger3-1')
    r_ = np.random.default_rng(8)
    tallos(ce + r_.normal(size=(60, 3)) * (0.012, 0.0, 0.012) - (0, 0.09, 0), 0.30, 3, 4, 0.10)
    ma = c.punto('finger2-3.R', True) * 0.5 + c.punto('finger1-3.R', True) * 0.5
    tallos(ma + r_.normal(size=(5, 3)) * (0.006, 0, 0.006) - (0, 0.08, 0), 0.27, 4, 4, 0.16)
    # el agua del primer bancal y los demás
    o = np.array(CAM['ojo'], float)
    f = mira_de(CAM) - o
    f[1] = 0
    f /= np.linalg.norm(f)
    de = np.cross(f, Y)
    A, B, y, agua, q = bancales()
    og = o.copy(); og[1] = 0
    PX = og + (A[..., None] * f + B[..., None] * de)
    PX[..., 1] = y
    # el bancal donde trabaja ella es llano
    dl = np.hypot(PX[..., 0], (PX[..., 2] - 0.3))
    cer = K.ss(3.4, 2.7, dl + 0.5 * ruido(B, A, 1.5, 1.5, np.random.default_rng(2)))
    lom = np.exp(-((dl - 3.15) / 0.13) ** 2) * 0.16
    PX[..., 1] = np.where(cer > 0, PX[..., 1] * (1 - cer), PX[..., 1]) + lom * (cer < 1)
    agua = agua & (cer <= 0) | (cer >= 1)
    nz, nx = A.shape
    i, j = np.meshgrid(np.arange(nz - 1), np.arange(nx - 1), indexing='ij')
    k = (i * nx + j).ravel()
    Fq = np.stack([k, k + 1, k + nx + 1, k + nx], 1)
    ag = (agua[:-1, :-1] & agua[1:, 1:] & agua[:-1, 1:] & agua[1:, :-1]).ravel()
    planta = (ruido(B, A, 14, 12, np.random.default_rng(6)) > 0.02)[:-1, :-1].ravel()
    tier = K.material('talud', (0.105, 0.120, 0.030), 0.9, brillo=0.1, relieve=((22, 0.05),), tinte=0.45)
    ma_ = K.material('agua', (0.030, 0.036, 0.030), 0.045, brillo=0.6, relieve=((5, 0.0035), (24, 0.0012)))
    ve = K.material('verde', (0.17, 0.30, 0.045), 0.65, brillo=0.25, relieve=((40, 0.06),), tinte=0.35)
    lej = (A[:-1, :-1] > 11).ravel()
    for nom, sel, mt, ix in (('talud', ~ag, tier, 6), ('agua', ag & ~(planta & lej), ma_, 7), ('verde', ag & planta & lej, ve, 8)):
        Fs = Fq[sel]
        us = np.unique(Fs)
        mp = np.zeros(nz * nx, np.int32)
        mp[us] = np.arange(len(us))
        me = bpy.data.meshes.new(nom)
        me.vertices.add(len(us)); me.vertices.foreach_set('co', bl(PX.reshape(-1, 3)[us]).astype(np.float32).ravel())
        Fs = mp[Fs]
        me.loops.add(Fs.size); me.loops.foreach_set('vertex_index', Fs.ravel().astype(np.int32))
        me.polygons.add(len(Fs)); me.polygons.foreach_set('loop_start', np.arange(0, Fs.size, 4, dtype=np.int32))
        me.update(calc_edges=True); me.validate()
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        ob = bpy.data.objects.new(nom, me)
        bpy.context.scene.collection.objects.link(ob)
        K.pon(ob, mt, ix)
    # las hileras ya plantadas, detrás de ella y hacia nosotros
    gx, gz = np.meshgrid(np.arange(-2.9, 2.9, 0.25), np.arange(-2.7, 3.0, 0.25))
    P = np.c_[gx.ravel(), np.full(gx.size, -0.02), gz.ravel()] + r_.normal(size=(gx.size, 3)) * (0.02, 0, 0.02)
    P = P[(np.hypot(P[:, 0], P[:, 2] - 0.3) < 2.8) & (P[:, 2] < 0.10 - 0.30 * P[:, 0]) & (np.hypot(P[:, 0] - .17, P[:, 2] - .1) > .13) & (np.hypot(P[:, 0] + .15, P[:, 2] + .16) > .13)]
    tallos(P, 0.18, 5, 6, 0.20)
    # y las de los bancales cercanos
    s = (~planta.reshape(nz - 1, nx - 1)) & ag.reshape(nz - 1, nx - 1) & (A[:-1, :-1] > 6.5) & (A[:-1, :-1] < 40)
    Q = PX[:-1, :-1][s]
    Q = Q[r_.random(len(Q)) < 0.10]
    if len(Q):
        tallos(Q - (0, 0.02, 0), 0.26, 6, 5, 0.25)
    camara(CAM['ojo'], mira_de(CAM), CAM['foco'], W, H)
    if 'cerca' in sys.argv:
        h = c.punto('spine01')
        camara(h + (o - h) * 0.55, h + (0, -0.12, 0.1), 60, W, H)
    pases(ruta, muestras)


CAM = dict(ojo=(2.35, 1.02, 2.55), mira=(-0.02, 0.80, -0.22), foco=33, giro=-0.12)
SOL = (-0.72, 0.40, 0.36)

if __name__ == '__main__':
    c = Cuerpo(FORMAS)
    p, r = pose(c)
    if sys.argv[1] == 'cose':
        cose(c, p, r, sys.argv[2], TELA % sys.argv[2], **corte(c)[sys.argv[2]])
    else:
        monta(c, p, r, int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
