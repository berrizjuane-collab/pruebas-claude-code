"""cima.py — la cumbre que no era. Alguien sentado donde acaba la cuerda fija, de cara a nosotros; a su espalda, la arista que sigue.

    python cima.py cose anorak|pantalon
    python cima.py monta ../../salida/cima.exr W H muestras [cara] [solo] [sin]

El cuadro es alto (1920 × 1900): primero se ve la parte de abajo y luego la mirada sube. Con 'sin' se pinta la montaña sola y con 'solo', la persona.
La persona es inventada y no es nadie: mezcla rasgos de varios sitios a propósito. La forma de la arista es una composición; la web dice que era
afilada, con cornisa, y que faltaban unas decenas de metros.
"""
import sys

from comun import *

QUIEN['cima'] = dict(
    formas={**mb(caucasian_male_young=.25, asian_male_young=.38, african_male_young=.12, asian_male_old=.25, universal_male_young_averagemuscle_averageweight=.8, universal_male_old_averagemuscle_averageweight=.2),
            'head/head-oval': .3, 'head/head-fat-decr': .35, **lados('cheek/%s-cheek-bones-incr', .35)},
    gesto=gesto(**par('MouthPullUp', .62, .12), **par('CheekUp', .70), **par('LowerLidUp', .60), **par('UpperLidClosed', .30), **par('InnerBrowUp', .45), NasolabialDeepener=.45, JawDrop=.05),
    piel=dict(foto='middleage_lightskinned_male_diffuse.png', tinte=(.80, .60, .47), sangre=1.0, sombra=.30, relieve=.0013), edad=.75,
    vello=(.42, .0050, (.030, .022, .018)), iris=(.045, .024, .014),
    anorak=(.56, .34, .045), pantalon=(.56, .34, .045), gorro=(.055, .075, .12), bufanda=(.10, .16, .26), guante=(.055, .05, .055))
X0 = .47                                                                          # dónde está sentado
FOCO, ALTO = 1866 / 1920 * 36, .86                                                 # objetivo y altura del ojo
HOR_Y = 1360 / 1900                                                              # el horizonte, en el cuadro alto
ZC = 3.45                                                                          # la cámara
#        fondo desde la cámara, x, altura sobre la nieve de aquí
CRESTA = np.array([(4.4, .95, .02), (7.0, 2.05, .10), (10.5, 2.95, .95), (15.0, 2.15, 2.30), (20.5, .95, 4.20), (26.5, 1.75, 6.90), (31.0, 3.05, 8.80), (34.0, 3.55, 10.10), (35.5, 3.80, 11.90), (36.6, 3.95, 10.60), (41.0, 4.6, 6.5)])


def pose(c):
    s = QUIEN['cima']
    p = {'root': [('g', X, -16), ('g', Y, -7)], 'spine05': [('g', X, 9)], 'spine03': [('g', X, 10)], 'spine02': [('g', X, 9)], 'spine01': [('g', X, 8)], 'neck01': [('g', X, 2)], 'neck02': [('g', X, -5), ('g', Y, 2)],
         'neck03': [('g', X, -7), ('g', Y, 2)], 'head': [('g', X, -8), ('g', Y, 3), ('g', Z, -4)]}
    rl, rr = mano(c, p, 'L', (26, 34, 20)), mano(c, p, 'R', (30, 38, 22))
    p.update(dict(s['gesto']))
    c.posa(p)
    r = np.array((X0, .155, -.24)) - .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
    c.posa(p, 1.0, r)
    pie = {'L': np.array((X0 + .215, .100, .30)), 'R': np.array((X0 - .20, .100, .37))}
    p = piernas(c, p, r, {'L': (pie['L'], (.22, 1, .25)), 'R': (pie['R'], (-.30, 1, .25))})
    for l, g in (('L', 12), ('R', -14)):                                           # la planta, en el suelo
        c.posa(p, 1.0, r)
        d = c.Rg[f'foot.{l}'] @ (c.col[f'foot.{l}'] - c.cab[f'foot.{l}'])
        p[f'foot.{l}'] = [('a', rot(Y, g) @ np.array((0, -.52, .85)))]
    c.posa(p, 1.0, r)
    ro = {l: c.punto(f'lowerleg01.{l}') for l in 'LR'}
    p = brazos(c, p, r, {'L': (ro['L'] + (-.075, .085, .125), (.9, -.45, -.2)), 'R': (ro['R'] + (.085, .090, .100), (-.9, -.45, -.2))})
    p = orienta(c, p, r, 'L', (-.55, -.42, .72), (.25, .80, .55), rl)
    p = orienta(c, p, r, 'R', (.62, -.35, .70), (-.25, .82, .52), rr)
    c.posa(p, 1.0, r)
    return p, r


def figura():
    c = Cuerpo(QUIEN['cima']['formas'])
    c.nombre = 'cima'
    return c, *pose(c)


def cose_(cual):
    c, p, r = figura()
    HZ.CINTURA, HZ.HOLGURA, HZ.RECTO = 0.30, 1.05, 0.0
    HZ.TELAS.update(dobla=1.2, tenso=11)
    asentada(c, p, r, 'cima', cual, cuadros=26, sosten=0.16, encoge=-0.02)


def persona(c, mira):
    s = QUIEN['cima']
    rostro_h(c, 'cima', mira)
    gorro3(c, 'cima', s['gorro'])
    mascara(c)
    o = K.bufanda(c, seed=5)
    o.data.materials.clear()
    o.data.materials.append(K.material('bufanda', s['bufanda'], 0.95, brillo=0.08, relieve=((420, 0.0018), (70, 0.003)), tinte=0.2, pelusa=0.5))
    for cual in ('pantalon', 'anorak'):
        P, F, R = lee_tela(f'../../cache/cima_{cual}.npz')
        P = alisa_borde(acolcha(0, P, F, R, c), F)
        if cual == 'anorak':
            mu = np.minimum(*(np.linalg.norm(R - c.cab[f'wrist.{l}'], axis=1) for l in 'LR'))
            F = [f for f in F if min(mu[i] for i in f) > .080]
        else:
            F = [f for f in F if min(R[i, 1] for i in f) > -.680]
        o = nueva(cual, bl(P), F)
        yy = np.where(np.abs(R[:, 0]) > 0.19, np.abs(R[:, 0]), R[:, 1]) / 0.062 if cual == 'anorak' else R[:, 1] / .062
        co = np.tile(np.array(s['anorak']), (len(P), 1)) * (0.42 + 0.58 * ss(0.0, 0.42, np.abs(np.sin(np.pi * yy))))[:, None]
        rod = np.minimum(*(np.linalg.norm(R - c.cab[f'lowerleg01.{l}'], axis=1) for l in 'LR'))
        if cual == 'pantalon':                                                   # rodilleras
            co = co + (np.array((.05, .05, .06)) - co) * ss(.125, .110, rod)[:, None]
        K.colorea(o, np.clip(co, 0, 1))
        o.modifiers.new('g', 'SOLIDIFY').thickness = 0.003
        K.pon(o, K.material(cual, s['anorak'], 0.42, atributo='tono', brillo=0.45, relieve=((800, 0.0003), (38, 0.0016)), tinte=0.10), 2, 1)
    cuello(c, '../../cache/cima_anorak.npz', K.material('cuello', s['anorak'], 0.48, brillo=0.4, relieve=((800, 0.0003), (30, 0.0012)), tinte=0.13), ((-.04, -.012, 0.024), (.02, .004, 0.022)))
    guante_puesto(c, 'L', s['guante']), guante_puesto(c, 'R', s['guante'])
    for l in 'LR':
        antes = set(bpy.data.objects)
        K.bota(c, l)
        for o in set(bpy.data.objects) - antes:
            K.colorea(o, np.tile((.070, .068, .075), (len(o.data.vertices), 1)))
            o.data.materials.clear()
            o.data.materials.append(K.material('bota_', (.070, .068, .075), .5, brillo=.4, relieve=((140, .0012),), tinte=.2))


def mascara(c):
    """gafas de ventisca de ahora, subidas al gorro: un cristal curvo con su marco y su cinta"""
    R = rot(X, -30)
    P = lambda q: en_cabeza(c, np.asarray(q) @ R.T + (0, .072, .010))
    a = np.radians(np.linspace(-66, 66, 45))
    v = np.linspace(-1, 1, 13)
    A, V_ = np.meshgrid(a, v)
    al = .033 * (1 - .16 * (np.abs(A) / 1.15) ** 3) - .010 * np.exp(-(A / .16) ** 2) * (V_ < 0)
    r_ = 1 + .05 * (1 - V_ ** 2)
    Q = np.stack([.083 * np.sin(A) * r_, al * V_, -.052 + .092 * np.cos(A) * r_], -1)
    g = np.arange(A.size).reshape(A.shape)
    F = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4).tolist()
    K.pon(nueva('cristal', bl(P(Q.reshape(-1, 3))), F), K.material('espejo', (.30, .10, .025), .10, brillo=.9, metal=.75), 4, 1)
    bo = np.concatenate([Q[0], Q[:, -1], Q[-1][::-1], Q[:, 0][::-1]])
    V, F = K.tubo(P(np.vstack([bo, bo[:2]])), .0058, 10, False)
    K.pon(nueva('marco', bl(V), F), K.material('marco', (.035, .036, .042), .55, brillo=.35), 4, 1)
    az = np.linspace(1.10, 2 * np.pi - 1.10, 60)
    go = np.array((0, .047, -.075)) + np.c_[.1015 * np.sin(az), .020 * np.cos(az) + .012, .122 * np.cos(az)]
    go = np.concatenate([go + (0, .015, 0), go - (0, .015, 0)])
    o = nueva('goma', bl(en_cabeza(c, go)), [[i, i + 1, 61 + i, 60 + i] for i in range(59)])
    o.modifiers.new('g', 'SOLIDIFY').thickness = .002
    K.pon(o, K.material('goma', (.05, .05, .06), .8, brillo=.1), 4)


def ruido2(x, z, f, seed, octv=4):
    import sys as _s, os as _o
    _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..'))
    import mani as MA
    return MA.ruido(x + 40, z + 40, f, seed, octv) - .5


def eje(s):
    """la cresta como curva suave: s = fondo desde la cámara → x, altura"""
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(CRESTA[:, 0], CRESTA[:, 1])(s), PchipInterpolator(CRESTA[:, 0], CRESTA[:, 2])(s)


def nieve_m():
    return K.material('nieve', (.80, .83, .88), .82, relieve=((11, .012), (46, .006), (170, .0022)), brillo=.18, sss=.0)


def llano():
    """la antecima: un rellano que se cae por los lados y se estrecha hacia la arista; con la huella y el hueco de quien se sienta"""
    x, z = np.meshgrid(np.linspace(-9, 9, 1000), np.linspace(-3.2, 3.3, 560))
    xe = eje(np.clip(ZC - z, 4.4, 9))[0]
    k = ss(-.5, -3.0, z)
    ce, an = .15 * (1 - k) + xe * k, 2.6 * (1 - k) + .35 * k
    d = np.maximum(np.abs(x - ce + .35 * ruido2(x, z, .35, 4)) - an, 0)
    y = -.95 * d - .10 * d ** 2 * (x < ce) + .02
    y += .16 * ruido2(x, z, .55, 5) + .07 * ruido2(x * 1.0, z * 2.4, 1.6, 6) + .022 * ruido2(x, z * 2.2, 6, 7)
    y -= .055 * ss(.62, .25, np.hypot((x - X0) / 1.0, (z + .22) / .75))
    # por donde ha llegado: una huella que sube desde la derecha y se para donde se sienta
    sen = [(2.05, 3.2), (1.75, 2.4), (1.42, 1.6), (1.12, .95), (.92, .50)]
    r = np.random.default_rng(3)
    for a, b in zip(sen[:-1], sen[1:]):
        for t in np.linspace(0, 1, 3)[:-1]:
            c_ = np.array(a) * (1 - t) + np.array(b) * t
            la = .10 * (1 if r.random() < .5 else -1)
            g = np.hypot((x - c_[0] - la) / .085, (z - c_[1]) / .155)
            y += -.085 * ss(1.1, .7, g) + .022 * np.exp(-((g - 1.3) / .22) ** 2)
    g = np.arange(x.size).reshape(x.shape)
    K.pon(nueva('llano', bl(np.stack([x, y, z], -1).reshape(-1, 3)), np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4).tolist()), nieve_m(), 20)
    return lambda a, b: float(y[np.abs(z[:, 0] - b).argmin(), np.abs(x[0] - a).argmin()])


def arista():
    """un filo que sube en ese: ladera a la derecha, cornisa y vacío a la izquierda"""
    s = 4.4 + 36.4 * np.linspace(0, 1, 1500) ** 1.25
    cx, cy = eje(s)
    n1 = lambda f, k: ruido2(s, 0 * s + k * 3.3, f, 11 + k, 3)
    cy = cy + .30 * n1(.55, 1) * np.clip((s - 5) / 4, 0, 1) + .10 * n1(2.2, 2)
    cx = cx + .35 * n1(.40, 3) + .12 * n1(1.6, 4)
    vuelo = np.clip((s - 5.5) / 5, .10, 1) * (.62 + 1.3 * np.clip(n1(.35, 5) + .15, 0, 1) + .55 * n1(1.3, 6)) * np.clip((36.4 - s) / 4.0, .12, 1)
    # el corte: (desplazamiento lateral, altura) de derecha abajo a izquierda abajo
    u = np.r_[np.linspace(-1, 0, 150)[:-1], np.linspace(0, 1, 130)]
    U, S_ = np.meshgrid(u, s)
    L, Hh = np.zeros_like(U), np.zeros_like(U)
    q = U <= 0
    a = np.abs(U) ** 1.7
    L = np.where(q, 16 * a, 0)
    Hh = np.where(q, -(1.38 * 16 * a - .30 * (1 - np.exp(-16 * a / .45))) , 0)
    v = vuelo[:, None] * np.ones_like(U)
    t = np.clip(U / .30, 0, 1)                                                          # la visera
    Lc = -v * np.sin(t * np.pi / 2) ** .9
    Hc = -.34 * v * t ** 2.2 - .05 * t
    t2 = np.clip((U - .30) / .18, 0, 1)                                                 # vuelve por debajo
    Lc = Lc + v * .72 * t2 ** .8
    Hc = Hc - (.18 + .42 * v) * t2 ** 1.4
    t3 = np.clip((U - .48) / .52, 0, 1) ** 1.6                                           # y la pared
    Lc, Hc = Lc - 5.5 * t3, Hc - 17 * t3
    L, Hh = np.where(q, L, Lc), np.where(q, Hh, Hc)
    XX, ZZ, YY = cx[:, None] + L, ZC - S_ - .10 * L, cy[:, None] + Hh
    # estrías del viento y canales en la ladera
    m = np.clip(np.abs(L) / 1.2, 0, 1)
    can = ruido2(S_ * 1.0 + .12 * L, .10 * L, .9, 31, 4)
    YY += (.85 * can * np.clip(np.abs(L) / 5, 0, 1) + .30 * ruido2(S_, L * .7, 1.7, 32, 4) * m + .07 * ruido2(S_ * 2.0, L * 1.2, 4.0, 33, 3)) * np.where(q, 1, .5)
    XX += np.where(q, 0, .5 * ruido2(S_ * 1.2, Hh * .25, .8, 34, 4) * t3 * 3)
    g = np.arange(XX.size).reshape(XX.shape)
    K.pon(nueva('arista', bl(np.stack([XX, YY, ZZ], -1).reshape(-1, 3)), np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4).tolist()), nieve_m(), 21)
    k = np.abs(s - 35.5).argmin()
    return np.array((cx[k], cy[k], ZC - s[k]))


def anclaje(alto):
    """la cuerda fija acaba aquí: una estaca de aluminio, un mosquetón y el nudo"""
    b = np.array((X0 + .72, alto(X0 + .72, -.28), -.28))
    al = K.material('alu', (.55, .56, .60), .35, metal=.8, brillo=.6, relieve=((90, .0006),))
    e = np.array((-.18, 1, .10)) / np.linalg.norm((-.18, 1, .10))
    V, F = K.une([K.caja(b + e * .02, (.045, .46, .012), np.stack([X, e, np.cross(X, e)], 1)), K.caja(b + e * .02 + (0, 0, -.018), (.012, .46, .036), np.stack([X, e, np.cross(X, e)], 1))])
    K.pon(nueva('estaca', bl(V), F), al, 5)
    t = np.linspace(0, 2 * np.pi, 33)
    m = b + e * .17 + np.array((0, 0, .02))
    V, F = K.tubo(m + np.c_[.020 * np.cos(t), .036 * np.sin(t) - .02, .012 * np.sin(t)], .0045, 8, False)
    K.pon(nueva('mosqueton', bl(V), F), K.material('mosq', (.60, .12, .06), .3, metal=.7, brillo=.6), 5)
    P = [m + (0, -.052, .004)]
    for x, z in ((X0 + .84, .10), (X0 + .98, .60), (1.72, 1.30), (2.02, 2.1), (2.35, 3.25)):
        P.append(np.array((x, alto(x, z) + .020, z)))
    cu = K.material('cuerda', (.62, .30, .10), .8, brillo=.1, relieve=((300, .001),), tinte=.25)
    cuerda(P, cu, .0062, 70)
    cuerda([m + (0, -.05, .004), m + (-.012, -.09, .02), m + (.012, -.115, .02), m + (.02, -.08, .015), m + (-.004, -.06, .02)], cu, .0062, 70)


def monta(W, H, ruta, muestras, extra=()):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.36, .47, .80, 1), .42
    alto = llano()
    cima_ = arista()
    print('cima', cima_, flush=True)
    c, p, r = figura()
    if 'sin' not in extra:
        antes = set(sc.objects)
        persona(c, np.array((-.35, .95, ZC)))
        anclaje(alto)
    if 'solo' in extra:
        for o in sc.objects:
            if o.name.startswith(('arista',)):
                o.is_holdout = False
                bpy.data.objects.remove(o)
                break
    if 'sin' in extra:
        bpy.data.objects.remove(bpy.data.objects['llano'])
    # el sol, recién salido, bajo y a la izquierda, casi de cara
    sol((.70, -.16, .62), 7.5, (1.0, .72, .42), .7)
    area((-1.7, 1.2, 2.3), (X0, .5, 0), 1.2, 34, (1.0, .82, .60))                    # y lo que devuelven las nubes
    f = FOCO
    camara((0, ALTO, ZC), (0, ALTO, 0), f, W, H)
    cam = sc.camera.data
    cam.sensor_fit = 'HORIZONTAL'
    cam.shift_y = (HOR_Y - .5) * H / W
    cam.clip_end = 500
    if 'cara' in extra:
        cam.shift_y = 0
        h = c.punto('head') + (0, .02, 0)
        import mathutils
        sc.camera.rotation_euler = (mathutils.Vector(bl(h)) - sc.camera.location).to_track_quat('-Z', 'Y').to_euler()
        cam.lens = 150
    pases(ruta, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        cose_(sys.argv[2])
    else:
        monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]), sys.argv[6:])
