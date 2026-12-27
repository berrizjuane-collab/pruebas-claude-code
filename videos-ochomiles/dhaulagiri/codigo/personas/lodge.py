"""lodge.py — el comedor del lodge: ventana, leña, copa, botella, y el anfitrión que cuenta.

    python lodge.py cose                               camisa y chaleco del anfitrión, por todas sus posturas
    python lodge.py toma <postura> <ruta> W H muestras [todo|gente]    render (exr) y malla (npz)

Ejes: x a la derecha del cuadro, y arriba desde el suelo, z hacia nosotros. Metros.
"""
import json
import os
import sys

from anfitrion import *
from anfitrion import cose_poses, manos_v
from montanero import exporta

CA = '../../cache/'
CAM = dict(W=1920, H=1080, ojo=(0.0, .86, 1.35), mira=(0.0, .86, 0.0), lente=31.9, corr=(0.0, .1146))      # a ras de mesa: desde ahí la copa es tan alta como la montaña
MESA = .78
VEN = (.06, 1.24, .92, 1.90, -1.30)                                                       # la ventana: x0, x1, y0, y1, z
# ---------------------------------------------------------------- la copa: una bola de brandy, que es una lente
COPA = [(.0305, .0000), (.0310, .0012), (.0290, .0028), (.0120, .0050), (.0046, .0090), (.0036, .0180), (.0036, .0480), (.0050, .0555), (.0130, .0600), (.0235, .0660), (.0325, .0750), (.0385, .0870), (.0405, .1000), (.0390, .1130), (.0345, .1260), (.0290, .1370), (.0262, .1440)]
LLENO = .1150                                                                              # hasta dónde llega el licor


def perfil(P, n=7):
    q = suaviza(np.c_[np.asarray(P, float), np.zeros(len(P))], n)[:, :2]
    return q


def copa(T, R=np.eye(3), nombre='copa', lleno=LLENO, idx=7):
    """T: dónde apoya el pie; R: cómo está inclinada"""
    q = perfil(COPA)
    dentro = q[q[:, 1] > .0565].copy()
    dentro[:, 0] = np.maximum(dentro[:, 0] - .0011, 0)
    dentro[0, 0] = 0
    V, F = torno(np.vstack([[(0, 0)], q, dentro[::-1]]), 128)
    o = K.pon(nueva(nombre, bl(V @ np.asarray(R).T + T), F), vidrio(), idx)
    if lleno:
        li = dentro[dentro[:, 1] < lleno]
        li = np.vstack([li, [(np.interp(lleno, dentro[:, 1], dentro[:, 0]), lleno), (0, lleno)]])
        li[:, 0] = np.maximum(li[:, 0] - .0002, 0)
        V, F = torno(li, 128)
        K.pon(nueva('licor', bl(V @ np.asarray(R).T + T), F), licor(), idx + 1)
    return o


def vidrio():
    m = bpy.data.materials.get('vidrio')
    if m is None:
        m = K.material('vidrio', (1, 1, 1), .0)
        q = m.node_tree.nodes['Principled BSDF'].inputs
        q['Transmission Weight'].default_value, q['IOR'].default_value, q['Specular IOR Level'].default_value = 1.0, 1.48, .5
    return m


def licor(color=(.86, .40, .055)):
    m = K.material('licor', color, .0)
    q = m.node_tree.nodes['Principled BSDF'].inputs
    q['Transmission Weight'].default_value, q['IOR'].default_value = 1.0, 1.36
    return m


BOT = [(.0360, .0000), (.0385, .0030), (.0390, .0200), (.0390, .1650), (.0370, .1850), (.0280, .2050), (.0170, .2200), (.0140, .2350), (.0135, .2850), (.0155, .2870), (.0155, .2960), (.0130, .2975)]


def botella(T, R=np.eye(3), lleno=.150):
    q = perfil(BOT)
    d = q[1:].copy()
    d[:, 0] = np.maximum(d[:, 0] - .0022, .004)
    d[0] = (0, .004)
    R = np.asarray(R)
    V, F = torno(np.vstack([[(0, 0)], q, d[::-1]]), 96)
    m = K.material('botella', (.62, .80, .66), .02)
    z = m.node_tree.nodes['Principled BSDF'].inputs
    z['Transmission Weight'].default_value, z['IOR'].default_value = 1.0, 1.50
    K.pon(nueva('botella', bl(V @ R.T + T), F), m, 6)
    li = d[d[:, 1] < lleno]
    V, F = torno(np.vstack([li, [(li[-1, 0], lleno), (0, lleno)]]), 96)
    K.pon(nueva('licor', bl(V @ R.T + T), F), licor(), 6)
    # la etiqueta: papel y una manzana pintada a mano
    a = np.linspace(-1.15, 1.15, 60)
    y = np.linspace(.055, .130, 12)
    A, Y_ = np.meshgrid(a, y)
    V = np.stack([.0394 * np.sin(A), Y_, .0394 * np.cos(A)], -1).reshape(-1, 3)
    g = np.arange(60 * 12).reshape(12, 60)
    F = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4)
    o = nueva('etiqueta', bl(V @ R.T + T), F.tolist())
    u, v = A.ravel() / 1.15, (Y_.ravel() - .0925) / .0375
    C = np.tile((.62, .57, .46), (len(V), 1))
    man = np.hypot((np.abs(u) * 1.15 - .10) / .27, (v + .10) / .50) < 1
    C[man] = (.36, .045, .030)
    C[(np.abs(u - .02 - .05 * (v - .4)) < .022) & (v > .22) & (v < .66)] = (.10, .06, .03)
    C[np.hypot((u - .14) / .12, (v - .52 - .4 * (u - .14)) / .13) < 1] = (.16, .22, .06)
    C[(np.abs(np.abs(v) - .86) < .05)] = (.36, .045, .030)
    K.colorea(o, C)
    K.pon(o, K.material('papel', rug=.9, atributo='tono', brillo=.1), 5, 2)


def caja_(x0, x1, y0, y1, z0, z1):
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    return V, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]


def bisel(o, w=.006):
    b = o.modifiers.new('b', 'BEVEL')
    b.width, b.segments = w, 3
    return o


def ventana(fuera=True):
    x0, x1, y0, y1, z = VEN
    cal = K.material('cal', (.62, .585, .52), .95, brillo=.1, relieve=((5, .020), (22, .006), (90, .0015)), tinte=.16)
    ma = K.material('madera', (.115, .062, .034), .55, brillo=.35, relieve=((14, .004), (70, .0012)), tinte=.35)
    g = .16                                                                              # el hueco del muro, encalado y abocinado
    for a in ((-3.2, x0 - g, -.2, 3.0), (x1 + g, 3.4, -.2, 3.0), (x0 - g, x1 + g, y1 + g, 3.0), (x0 - g, x1 + g, -.2, y0 - g)):
        K.pon(nueva('muro', bl(caja_(*a, z - .10, z + .26)[0]), caja_(0, 1, 0, 1, 0, 1)[1], False), cal, 12)
    P = lambda x, y, zz: (x, y, zz)
    ab, de = z + .26, z - .02
    V = [P(x0 - g, y0 - g, ab), P(x1 + g, y0 - g, ab), P(x1 + g, y1 + g, ab), P(x0 - g, y1 + g, ab), P(x0, y0, de), P(x1, y0, de), P(x1, y1, de), P(x0, y1, de)]
    K.pon(nueva('alfeizar', bl(np.array(V)), [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], False), cal, 12)
    m = .038
    xm, yt = x0 + .36 * (x1 - x0), y0 + .80 * (y1 - y0)
    for a in ((x0, x0 + m, y0, y1), (x1 - m, x1, y0, y1), (x0, x1, y0, y0 + m), (x0, x1, y1 - m, y1), (x0, x1, yt - m * .4, yt + m * .4)):
        bisel(K.pon(nueva('marco', bl(caja_(*a, z - .03, z + .03)[0]), caja_(0, 1, 0, 1, 0, 1)[1], False), ma, 11))


def anillos():
    """la testa de un tronco: anillos, radios y la grieta que abre al secarse"""
    m = K.material('testa', rug=.85, brillo=.12, relieve=((160, .0012),))
    n, l = m.node_tree.nodes, m.node_tree.links
    a, w, x = n.new('ShaderNodeAttribute'), n.new('ShaderNodeTexWave'), n.new('ShaderNodeMix')
    a.attribute_name = 'local'
    w.wave_type, w.rings_direction = 'RINGS', 'Z'
    w.inputs['Scale'].default_value, w.inputs['Distortion'].default_value, w.inputs['Detail'].default_value = 31, 9.0, 4.0
    x.data_type = 'RGBA'
    x.inputs[6].default_value, x.inputs[7].default_value = (.43, .255, .125, 1), (.275, .150, .072, 1)
    l.new(a.outputs['Vector'], w.inputs['Vector']); l.new(w.outputs[0], x.inputs['Factor'])
    t = n.new('ShaderNodeAttribute')
    t.attribute_name = 'tono'
    y = n.new('ShaderNodeMix')
    y.data_type, y.blend_type = 'RGBA', 'MULTIPLY'
    y.inputs['Factor'].default_value = 1.0
    l.new(x.outputs[2], y.inputs[6]); l.new(t.outputs['Color'], y.inputs[7]); l.new(y.outputs[2], n['Principled BSDF'].inputs['Base Color'])
    return m


def mesa():
    """tablas viejas, con las marcas redondas de otras copas"""
    m = K.material('mesa', rug=.42, atributo='tono', brillo=.45, relieve=((30, .0016), (240, .0004)), tinte=.12)
    r = np.random.default_rng(2)
    z = np.r_[-.12, np.cumsum(np.r_[r.uniform(.11, .17, 14)]) - .12]
    for k in range(len(z) - 1):
        a, b = z[k] + .0012, z[k + 1] - .0012
        nx, nz = 420, max(6, int((b - a) / .006))
        X_, Z_ = np.meshgrid(np.linspace(-1.7, 1.7, nx), np.linspace(a, b, nz))
        f = r.uniform(0, 9, 4)
        ve = np.sin(520 * (Z_ + .010 * np.sin(2.1 * X_ + f[0]) + .004 * np.sin(7 * X_ + f[1])) + f[2]) * .5 + .5
        C = np.array((.200, .105, .052)) * (r.uniform(.72, 1.15) * (.72 + .42 * ve))[..., None]
        for x0, z0, ra in ((-.10, .70, .031), (.30, .86, .030), (-.02, .56, .032), (.44, .62, .031), (-.62, .80, .033)):
            d = np.hypot(X_ - x0, Z_ - z0)
            C = C * (1 - .42 * np.exp(-((d - ra) / .0016) ** 2) * (np.sin(3 * np.arctan2(Z_ - z0, X_ - x0) + x0 * 40) > -.75))[..., None]
        y = MESA - .0025 * np.exp(-((Z_ - a) / .004) ** 2) - .0025 * np.exp(-((Z_ - b) / .004) ** 2)
        g = np.arange(nx * nz).reshape(nz, nx)
        F = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
        o = nueva('mesa', bl(np.stack([X_, y, Z_], -1).reshape(-1, 3)), F.tolist())
        K.colorea(o, C.reshape(-1, 3))
        K.pon(o, m, 13)


def lena(x0=-1.75, x1=-.10, y0=.0, y1=2.05, z=-.86, seed=5):
    """la leña apilada contra el muro, con las testas hacia nosotros"""
    r = np.random.default_rng(seed)
    C = np.zeros((0, 3))
    for ra0, ra1, n in ((.050, .066, 5000), (.036, .050, 9000), (.024, .036, 14000), (.013, .024, 26000)):      # primero los gordos; los delgados, en los huecos
        X_, Y_, R_ = r.uniform(x0, x1, n), r.uniform(y0, y1, n), r.uniform(ra0, ra1, n)
        for x, y, ra in zip(X_, Y_, R_):
            if x0 + ra <= x <= x1 - ra and y >= y0 + ra and y <= y1 - ra:
                d = np.hypot(C[:, 0] - x, C[:, 1] - y) - C[:, 2]
                if not len(d) or d.min() > ra0:                                          # cabe; y engorda hasta tocar al vecino
                    C = np.vstack([C, (x, y, min(d.min() if len(d) else ra, ra1 * 1.12))])
    K.pon(nueva('fondo', bl(caja_(x0 - .02, x1 + .01, y0, y1 + .01, z - .30, z - .045)[0]), caja_(0, 1, 0, 1, 0, 1)[1], False), K.material('sombra', (.012, .008, .006), 1.0, brillo=0), 10)
    # los de abajo quedan holgados: se aprietan un poco
    te, co = anillos(), K.material('corteza', (.10, .066, .045), .95, brillo=.1, relieve=((40, .010), (150, .003)), tinte=.4)
    Vt, Ft, Lt, Tt, Vc, Fc = [], [], [], [], [], []
    for x, y, ra in C:
        n = 26
        a = np.arange(n) / n * 2 * np.pi
        f = 1 + .05 * np.sin(2 * a + r.uniform(0, 6)) + .035 * np.sin(3 * a + r.uniform(0, 6)) + .018 * r.normal(size=n)
        if r.random() < .34:                                                             # rajado a hacha: media luna o cuña
            q = r.uniform(0, 6.28)
            f = np.minimum(f, r.uniform(.15, .5) / np.maximum(np.cos(a - q), 1e-3))
        ra *= 1.03
        zz = z + r.uniform(-.05, .035)
        B = np.c_[x + ra * f * np.cos(a), y + ra * f * np.sin(a)]
        k = sum(len(v) for v in Vt)
        cx, cy = r.normal(0, .15, 2) * ra
        anil = [np.c_[(B - (x, y)) * s + (x, y), np.full(n, zz + .004 * (1 - s))] for s in (1.0, .72, .42, .16)]
        Vt += anil
        Lt += [np.c_[(q[:, :2] - (x + cx, y + cy)) , np.full(n, r.uniform(0, 9))] for q in anil]
        Tt.append(np.tile(np.array((1, .96, .90)) * r.uniform(.62, 1.18), (4 * n, 1)))
        Ft += [[k + i * n + j, k + i * n + (j + 1) % n, k + (i + 1) * n + (j + 1) % n, k + (i + 1) * n + j] for i in range(3) for j in range(n)] + [[k + 3 * n + j for j in range(n)]]
        k = sum(len(v) for v in Vc)
        Vc += [np.c_[B, np.full(n, zz)], np.c_[(B - (x, y)) * 1.02 + (x, y), np.full(n, zz - .02)], np.c_[B, np.full(n, zz - .30)]]
        Fc += [[k + i * n + j, k + (i + 1) * n + j, k + (i + 1) * n + (j + 1) % n, k + i * n + (j + 1) % n] for i in range(2) for j in range(n)]
    o = nueva('testas', bl(np.concatenate(Vt)), Ft, False)
    K.colorea(o, np.concatenate(Tt))
    a = o.data.attributes.new('local', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', np.concatenate(Lt).astype(np.float32).ravel())
    K.pon(o, te, 10)
    K.pon(nueva('corteza', bl(np.concatenate(Vc)), Fc), co, 10)
    print('leña', len(C), flush=True)


# ---------------------------------------------------------------- el anfitrión, postura a postura
#   cabeza (dónde), giro del pecho, vencido hacia un lado, encorvado, cuello (baja, gira, ladea); mano: la muñeca izquierda en la mesa y hacia dónde apunta; mira: a dónde
OFRECE = dict(cabeza=(-.215, 1.055, .275), giro=10, lado=-3, dobla=7.0, cuello=(-33, -2, -6), mano=(.215, .822, .470), apunta=(-.30, -.06, 1.0), mira=(.0, .90, 1.35))
COPA_EN, BOT_EN = (.058, MESA, .900), (-.345, MESA, .600)
POSES = {
    'ofrece': OFRECE,
    'acerca': dict(OFRECE, cabeza=(-.205, 1.045, .300), giro=12, dobla=7.6, cuello=(-34, -3, -11), mano=(.205, .822, .490), apunta=(-.36, -.06, 1.0)),
    'vuelve': dict(OFRECE, cabeza=(-.225, 1.065, .250), giro=17, dobla=6.4, cuello=(-27, 44, -2), mano=(.220, .822, .455), apunta=(-.22, -.05, 1.0), mira=(.62, 1.40, -1.2)),
    'encoge': dict(OFRECE, cabeza=(-.218, 1.042, .270), giro=9, dobla=7.4, cuello=(-30, -4, 6), mano=(.222, .824, .462), apunta=(-.18, .02, 1.0)),
}


def inclina(gx, gz):
    return rot(np.array((1., 0, 0)), gx) @ rot(np.array((0, 0, 1.)), gz)


def yema(c, f, l, hondo=.35):
    """la yema del dedo f: un poco dentro de la punta, hacia la palma"""
    return c.punto(f'finger{f}-3.{l}') * hondo + c.punto(f'finger{f}-3.{l}', True) * (1 - hondo)


def toma_de(c, p, r, l, sitio, hacia, dorso, codo, forma, pulgar, abre, dentro, con=(2, 3), hol=.0015, topes=None, arranque=(0, 0, 0), sube=(0, 0, 0)):
    """lleva la mano hasta que el pulgar y los dedos `con` quedan a los lados de `sitio`, y luego los cierra hasta que tocan"""
    rep = dedos(c, l, {k: (10, 12, 8) for k in (2, 3, 4, 5)})[1]
    mu = np.array(sitio) - np.array(hacia) / np.linalg.norm(hacia) * .13 + arranque
    d, _, _ = dedos(c, l, forma, abre=abre, pulgar=pulgar)
    for _ in range(5):
        brazos(c, p, r, {l: (mu, codo)})
        orienta(c, p, r, l, hacia, dorso, rep)
        p.update(d)
        c.posa(p, 1.0, r)
        m = .5 * yema(c, 1, l) + .5 * np.mean([yema(c, f, l) for f in con], 0)
        mu = mu + (np.array(sitio) + sube - m)
    if os.environ.get('MIDE'):
        print(l, 'se queda a', np.round(1000 * (np.array(sitio) + sube - m)), 'mm', flush=True)
    w = p[f'wrist.{l}']
    agarra(c, p, r, l, dentro, None, abre, pulgar, topes=topes or tuple(tuple(1.25 * np.array(forma[k])) for k in (2, 3, 4, 5)), hol=hol)
    p[f'wrist.{l}'] = w
    c.posa(p, 1.0, r)
    return p


def postura(c, n):
    q = POSES[n]
    p, r = planta(c, q['cabeza'], q['giro'], q['lado'], q['dobla'], q['cuello'])
    p['clavicle.L'], p['clavicle.R'] = [('g', Y, -8), ('g', Z, 5)], [('g', Y, 8), ('g', Z, -5)]
    c.posa(p, 1.0, r)
    # la izquierda (a la derecha del cuadro) descansa en la mesa y señala la copa; la derecha, en la botella
    rep = dedos(c, 'L', {k: (10, 12, 8) for k in (2, 3, 4, 5)})[1]
    brazos(c, p, r, {'L': (np.array(q['mano']), (.9, -.30, -.30))})
    orienta(c, p, r, 'L', q['apunta'], q.get('dorso', (.42, -1.0, .10)), rep)
    d, _, _ = dedos(c, 'L', q.get('dedos', {2: (10, 16, 10), 3: (17, 24, 14), 4: (25, 30, 18), 5: (30, 32, 20)}), abre=(12, 6, 0, -5, -11), pulgar=(-10, 8, 10))
    p.update(d)
    B, RB = np.array(BOT_EN), np.eye(3)
    toma_de(c, p, r, 'R', B + RB @ (0, .212, 0), (.62, .10, .78), (-.78, .22, .58), (-.8, -.7, -.1), {2: (46, 44, 22), 3: (48, 44, 22), 4: (50, 44, 22), 5: (52, 42, 20)}, (8, 14, 16), (4, 4, 1, -2, -5),
            lambda P: perfil_dentro(P, B, RB, perfil(BOT)), con=(2, 3, 4), sube=(0, .012, 0))
    return p, r, np.array(COPA_EN), np.eye(3), B


MANGA = lambda c: lambda V, W: peso(c, [f'{b}.{l}' for b in BRAZO for l in 'LR'], W)


def cose(que=('camisa', 'chaleco')):
    c = hombre()
    PS = [postura(c, n)[:2] for n in POSES]
    cu, ci = c.cab['neck01'][1], c.cab['spine05'][1]
    bra = MANGA(c)
    # qué parte del antebrazo queda al aire: la manga, vuelta dos veces
    ante = lambda V: np.maximum.reduce([np.where(np.abs(V[:, 0]) * s > 0, ((V - c.cab[f'lowerarm01.{l}']) @ (c.cab[f'wrist.{l}'] - c.cab[f'lowerarm01.{l}'])) / np.linalg.norm(c.cab[f'wrist.{l}'] - c.cab[f'lowerarm01.{l}']) ** 2, -9) for l, s in (('L', 1), ('R', 1))]) if False else \
        np.where(V[:, 0] > 0, ((V - c.cab['lowerarm01.L']) @ (c.cab['wrist.L'] - c.cab['lowerarm01.L'])) / np.linalg.norm(c.cab['wrist.L'] - c.cab['lowerarm01.L']) ** 2, ((V - c.cab['lowerarm01.R']) @ (c.cab['wrist.R'] - c.cab['lowerarm01.R'])) / np.linalg.norm(c.cab['wrist.R'] - c.cab['lowerarm01.R']) ** 2)
    cue = lambda V: V[:, 1] > cu + .040 - .10 * np.clip(V[:, 2] - .02, 0, .08) * (np.abs(V[:, 0]) < .05)
    if 'camisa' in que:
        cose_poses(c, PS, 'camisa', CA + 'lo_camisa.npz', lambda V, W: ((ante(V) > .62) & (bra(V, W) > .4)) | cue(V) | ((V[:, 1] < ci - .10) & (bra(V, W) < .5)),
                   lambda V, W: .016 * (1 - bra(V, W)) + .017 * bra(V, W), lambda V, W: np.maximum.reduce([(V[:, 1] > cu + .012) * 1.0, ((V[:, 1] < ci - .06) & (bra(V, W) < .5)) * 1.0, ((ante(V) > .52) & (bra(V, W) > .5)) * .95]),
                   masa=.22, dobla=.12, tenso=13, crece=.07)
    if 'chaleco' in que:
        cose_poses(c, PS, 'chaleco', CA + 'lo_chaleco.npz', lambda V, W: (bra(V, W) > .34) | (V[:, 1] > cu + .012) | (V[:, 1] < ci - .10) | ((np.abs(V[:, 0]) < .009 + .40 * np.clip(V[:, 1] - (cu - .135), 0, 1)) & (V[:, 2] > .0)),
                   lambda V, W: .034 + 0 * V[:, 0], lambda V, W: np.maximum((V[:, 1] > cu - .035) * .9, (V[:, 1] < ci - .06) * .9), masa=.55, dobla=3.0, tenso=26, crece=.02)


def lee(nom, k):
    d = np.load(CA + nom + '.npz')
    P = d['P'][k]
    return np.stack([P[:, 0], P[:, 2], -P[:, 1]], -1), [list(map(int, f)) for f in d['F']], d['R']


def capa_sobre(P, F, Q, G, aire=.0075, mete=.004):
    """P (chaleco) por fuera de Q (camisa). → P, Q corregidos"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    def normales(V, C):
        N = np.zeros_like(V)
        T = np.array([t for f in C for t in ((f[0], f[1], f[2]), (f[0], f[2], f[-1]))])
        n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        for i in range(3):
            np.add.at(N, T[:, i], n)
        return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
    P, Q = P.copy(), Q.copy()
    for _ in range(3):
        a = BVHTree.FromPolygons([Vector(v) for v in Q], G)
        NQ = normales(Q, G)
        d = np.zeros(len(P)); D = np.zeros_like(P)
        for i, v in enumerate(P):
            u, n, f, l = a.find_nearest(Vector(v))
            n = NQ[G[f]].mean(0)
            d[i], D[i] = (v - np.array(u)) @ n, n
        em = np.clip(aire - d, 0, .05)[:, None] * D
        A = [[] for _ in P]
        for f in F:
            for i in range(len(f)):
                A[f[i]].append(f[i - 1]); A[f[i - 1]].append(f[i])
        for _ in range(6):                                                                # se reparte: nada de picos
            em = np.maximum(em, 0) * .0 + .5 * em + .5 * np.array([em[j].mean(0) if j else em[i] for i, j in enumerate(A)])
        P += em * 1.25
    return P, Q


def viste_h(c, k):
    P, F, R = lee('lo_camisa', k)
    Pc, Fc, _ = lee('lo_chaleco', k)
    Pc, P = capa_sobre(Pc, Fc, P, F)
    o = nueva('camisa', bl(alisa_borde(P, F)), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .0016
    K.pon(o, K.material('camisa', (.54, .485, .39), .95, brillo=.08, relieve=((700, .0004), (60, .0008)), tinte=.12, pelusa=.25), 2, 1)
    P, F = Pc, Fc
    o = nueva('chaleco', bl(alisa_borde(P, F)), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .0055
    K.pon(o, K.material('chaleco', (.060, .052, .055), 1.0, brillo=.04, relieve=((520, .0010), (90, .0014)), tinte=.35, pelusa=.7), 3, 1)


def puno(c, l):
    """la vuelta de la manga, por debajo del codo"""
    a, b = c.punto(f'lowerarm01.{l}'), c.punto(f'wrist.{l}')
    e = (b - a) / np.linalg.norm(b - a)
    i = np.flatnonzero(peso(c, [f'{q}.{l}' for q in ('lowerarm01', 'lowerarm02')]) > .5)
    P = c.piel(i)
    t = (P - a) @ e / np.linalg.norm(b - a)
    q = P[(t > .42) & (t < .66)]
    ce = q.mean(0)
    u = np.cross(e, Y)
    u /= np.linalg.norm(u)
    w = np.cross(e, u)
    an = np.arange(72) / 72 * 2 * np.pi
    d = np.cos(an)[:, None] * u + np.sin(an)[:, None] * w
    R0 = ((q - ce) @ d.T).max(0)
    r = np.random.default_rng(3 + (l == 'L'))
    V = []
    for s, g in ((-.036, .004), (-.034, .0105), (-.012, .0125), (.014, .0120), (.020, .0085), (.018, .002)):
        V.append(ce + e * (s + .0030 * np.sin(3 * an + 1) + .0016 * np.sin(7 * an))[:, None] + d * (R0 + g + .0018 * np.sin(5 * an + 9 * s * 30) + .0010 * r.normal(size=72))[:, None])
    F = [[i * 72 + j, i * 72 + (j + 1) % 72, (i + 1) * 72 + (j + 1) % 72, (i + 1) * 72 + j] for i in range(5) for j in range(72)]
    K.pon(nueva('puno', bl(np.concatenate(V)), F), K.material('camisa', (.56, .505, .41), .95, brillo=.08, relieve=((700, .0004), (60, .0012)), tinte=.12, pelusa=.25), 2, 2)


def luces(dia=True):
    bg = bpy.context.scene.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.20, .24, .32, 1), .10
    x0, x1, y0, y1, z = VEN
    area((.65, 1.55, -1.02), (-.15, 1.0, .40), .95, 62, (.80, .90, 1.0))                  # la ventana
    for o in bpy.context.scene.objects:                                                   # la copa no ve el foco: ve la ventana y lo que hay detrás
        if o.type == 'LIGHT':
            o.visible_transmission = o.visible_glossy = False
    area((1.05, 1.45, .75), (-.2, 1.05, .35), .55, 9.5, (.84, .91, 1.0))                    # el muro encalado que la devuelve
    area((-1.15, .95, 1.15), (-.25, 1.05, .30), .45, 9.5, (1.0, .58, .30))                  # la estufa, a la izquierda
    area((-1.60, .55, .10), (-.9, 1.0, -.86), .40, 9, (1.0, .50, .20))                     # y su resplandor en la leña


def fuera(img):
    """lo que se ve por la ventana, para que la copa lo doble: un plano que da su propia luz"""
    V = np.array([(-1.6, -.4, -5.5), (4.4, -.4, -5.5), (4.4, 4.66, -5.5), (-1.6, 4.66, -5.5)])      # por arriba, el cielo sigue
    o = nueva('fuera', bl(V), [[0, 1, 2, 3]], False)
    l = o.data.uv_layers.new(name='uv')
    l.data.foreach_set('uv', np.array([(0, 0), (1, 0), (1, 1.5), (0, 1.5)], np.float32).ravel())
    m = bpy.data.materials.new('fuera')
    m.use_nodes = True
    n, k = m.node_tree.nodes, m.node_tree.links
    n.clear()
    i, e, s = n.new('ShaderNodeTexImage'), n.new('ShaderNodeEmission'), n.new('ShaderNodeOutputMaterial')
    i.image, i.extension = bpy.data.images.load(os.path.abspath(img)), 'EXTEND'
    e.inputs[1].default_value = 1.0
    k.new(i.outputs[0], e.inputs[0]); k.new(e.outputs[0], s.inputs[0])
    K.pon(o, m, 20)


def acercada(cam, px, py, z):
    """la misma cámara, con el teleobjetivo puesto en (px, py) del cuadro de 1080p"""
    W, H, (a, b) = cam['W'], cam['H'], cam['corr']
    cx, cy = ((W / 2 - a * W) - px) * z + W / 2, ((H / 2 + b * W) - py) * z + H / 2
    return dict(cam, lente=cam['lente'] * z, corr=((W / 2 - cx) / W, (cy - H / 2) / W))


def toma(n, ruta, W, H, mu, que='todo', cam=CAM, img=None):
    k = list(POSES).index(n)
    c = hombre()
    p, r, T, R, B = postura(c, n)
    vacia()
    luces()
    if que != 'cuarto':
        rostro(c, mira=POSES[n]['mira'])
        topi(c)
        manos_v(c, 'LR')
        viste_h(c, k)
        puno(c, 'L'); puno(c, 'R')
        copa(T, R)
        botella(B)
    if que != 'gente':
        ventana()
        lena()
        mesa()
        if img:
            fuera(img)
    q = dict(cam, W=W, H=H)
    camara(q['ojo'], q['mira'], q['lente'], W, H, corr=q['corr'])
    pases(os.path.abspath(ruta + '.exr'), mu)
    exporta(ruta + '.npz', q)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        cose(sys.argv[2:] or ('camisa', 'chaleco'))
    else:
        toma(sys.argv[2], sys.argv[3], *map(int, sys.argv[4:7]), *sys.argv[7:8], img=sys.argv[8] if len(sys.argv) > 8 else None, cam=CAM if len(sys.argv) < 10 else acercada(CAM, *map(float, sys.argv[9].split(','))))
