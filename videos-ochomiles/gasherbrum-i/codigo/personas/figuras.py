"""figuras.py — la gente de la película, menos la anciana. Todos viven en el mismo mundo: el suelo es S(x), el contorno del G I.

    python figuras.py cose <escena> <quién>          corta y simula la ropa de una figura en su postura
    python figuras.py monta <escena> RUTA.exr W H muestras [zona x0 x1 y0 y1]
    python figuras.py todo <escena> W H muestras       las cose (de dos en dos) y las monta

Interpretaciones, no retratos: ni caras, ni ropa, ni colores salen de fotografías de nadie.
Un metro mide lo mismo en toda una escena (E px a 1920) y la cámara no tiene perspectiva: así el contorno es exacto.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from comun import *                                                                 # noqa: E402,F403
import monte as MO                                                                   # noqa: E402
from mantos import ribete, sobre                                                     # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
CAC, SAL = os.path.join(AQUI, '..', '..', 'cache'), os.path.join(AQUI, '..', '..', 'salida')
_S = MO.contorno(1920, 1080).astype(float)


class Mundo:
    """de píxeles a metros. e: px por metro; caida: por dónde sigue el contorno más allá del collado"""

    def __init__(self, e, **k):
        self.e, self.s = float(e), MO.contorno(1920, 1080, **k).astype(float)

    def p(self, x, y, z=0.0):
        return np.array(((x - 960) / self.e, (540 - y) / self.e, z))

    def suelo(self, x, z=0.0, suave=14):
        """el punto del contorno en la columna x (px)"""
        q = np.clip(np.arange(int(x) - suave, int(x) + suave + 1), 0, 1919)
        return self.p(x, self.s[q].mean(), z)

    def camara(self, W, H, zona=None):
        sc = bpy.context.scene
        o = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        sc.collection.objects.link(o)
        import mathutils
        o.location = mathutils.Vector(bl((0, 0, 30.0)))
        o.rotation_euler = (mathutils.Vector(bl((0, 0, -1.0)))).to_track_quat('-Z', 'Y').to_euler()
        o.data.type, o.data.ortho_scale, o.data.clip_end = 'ORTHO', 1920 / self.e, 200
        sc.camera = o
        q = sc.render
        q.resolution_x, q.resolution_y, q.resolution_percentage = W, H, 100
        if zona:
            q.use_border = q.use_crop_to_border = True
            q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = zona[0], zona[1], 1 - zona[3], 1 - zona[2]


# ------------------------------------------------------------------ plantar a alguien
TOB = .828                                                                          # del centro de coordenadas a la suela


def plantado(c, cadera, giro=0.0, incl=6.0, lado=0.0, dobla=1.5, tuerce=0.0, cuello=(0, 0, 0), pies=None, rodillas=None, manos=None, codos=None, palmas=None, curva=None, hombros=None):
    """giro: hacia dónde mira el cuerpo (0 = a cámara, 90 = a la derecha del cuadro). incl: hacia delante. pies: {l: (suelo xyz, giro, cabeceo)}.
    manos: {l: dónde está la muñeca}; codos: {l: hacia dónde}; palmas: {l: (hacia, dorso)}; cuello: (baja, gira, ladea)"""
    a = np.radians(giro)
    ax, fr = np.array((np.cos(a), 0, -np.sin(a))), np.array((np.sin(a), 0, np.cos(a)))
    p = {'root': [('g', X, incl), ('g', Y, giro), ('g', Z, lado)]}
    for k in (5, 4, 3, 2, 1):
        p[f'spine0{k}'] = [('g', ax, dobla), ('g', Y, tuerce / 5)]
    for h, k in (('neck01', .20), ('neck02', .22), ('neck03', .23), ('head', .35)):
        p[h] = [('g', Y, k * cuello[1]), ('g', ax, k * cuello[0]), ('g', fr, k * cuello[2])]
    p.update(dict(QUIEN[c.nombre].get('gesto') or {}))
    if hombros:
        for l, (sube, ade) in hombros.items():
            sg = 1 if l == 'L' else -1
            p[f'clavicle.{l}'] = [('g', fr, sg * sube), ('g', Y, -sg * ade)]
    rep = {}
    for l in 'LR':
        rep[l] = mano(c, p, l, *(curva or {}).get(l, ((16, 22, 14),)))
    c.posa(p)
    r = np.asarray(cadera, float) - .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
    pies, rodillas = pies or {}, rodillas or {}
    tob = {l: c.cab[f'foot.{l}'][1] + TOB for l in 'LR'}
    metas = {}
    for l, (s, g, cab) in pies.items():
        b, sg = np.radians(g), (1 if l == 'L' else -1)
        d = np.array((np.sin(b), 0, np.cos(b)))
        q = np.radians(cab)
        n = np.array((0, 1.0, 0)) * np.cos(q) - d * np.sin(q)                              # la normal de la suela
        metas[l] = (np.asarray(s, float) + n * tob[l], rodillas.get(l, d + .10 * sg * ax + (0, .15, 0)))
    if metas:
        p = piernas(c, p, r, metas)
        for l, (s, g, cab) in pies.items():
            d0 = c.col[f'foot.{l}'] - c.cab[f'foot.{l}']
            d0 = d0 / np.linalg.norm(d0)
            R = rot(Y, g) @ rot(X, -cab)
            p[f'foot.{l}'] = [('a', R @ d0)]
        c.posa(p, 1.0, r)
    if manos:
        p = brazos(c, p, r, {l: (m, (codos or {}).get(l, ((1 if l == 'L' else -1) * ax * .8 - fr * .5 + (0, -.4, 0)))) for l, m in manos.items()})
    for l, (h, d) in (palmas or {}).items():
        p = orienta(c, p, r, l, h, d, rep[l])
    c.posa(p, 1.0, r)
    c.rep = rep
    return p, r


def puno(c, l):
    """el centro del puño y el eje de lo que agarra (del meñique al índice)"""
    a, b, w = c.punto(f'finger2-1.{l}'), c.punto(f'finger5-1.{l}'), c.punto(f'wrist.{l}')
    e = (a - b) / np.linalg.norm(a - b)
    k = .5 * (c.punto(f'finger3-1.{l}') + c.punto(f'finger4-1.{l}'))
    pal = -(c.Rg[f'wrist.{l}'] @ c.rep[l])
    return k + .034 * pal - .004 * (k - w), e


# ------------------------------------------------------------------ la ropa
#   cómo cae cada prenda: (cintura, holgura, recto, falda, telas, encoge)
CORTE = dict(pluma=(.30, 1.10, 0.0, (3, .036), dict(dobla=1.2, tenso=11), -.02), anorak=(.06, .80, .85, (3, .032), dict(dobla=.35, tenso=12), .02),
             tweed=(.30, .74, .35, (4, .034), dict(dobla=.6, tenso=15), .01), levita=(.80, .55, 0.0, (13, .036), dict(dobla=.5, tenso=14), .01), camisa=(.55, .85, 0.0, (12, .036), dict(dobla=.12, tenso=10), .03))


def cose_f(esc, q):
    c, p, r = figura(esc, q)
    co = CORTE[QUIEN[q]['corte']]
    for cual in ('pantalon', 'anorak'):
        HZ.CINTURA, HZ.HOLGURA, HZ.RECTO, HZ.FALDA = co[0], co[1], co[2], co[3]
        HZ.TELAS.clear()
        HZ.TELAS.update(co[4])
        asentada(c, p, r, f'{esc}_{q}', cual, cuadros=24, sosten=.14 if co[3][0] < 8 else .05, encoge=co[5])


def prendas(c, esc, q):
    s = QUIEN[q]
    co = s['corte']
    ta = os.path.join(CAC, f'{esc}_{q}_%s.npz')
    for cual in ('pantalon', 'anorak'):
        P, F, R = lee_tela(ta % cual)
        if co == 'pluma':
            P = acolcha(0, P, F, R, c, *s.get('tabique', (.062, .0115)))
        if co == 'tweed' and cual == 'pantalon':                                            # de la rodilla abajo, la tela va ceñida con vendas
            for l, sg in (('L', 1), ('R', -1)):
                a, b = c.punto(f'lowerleg01.{l}'), c.punto(f'foot.{l}')
                u = (b - a) / np.linalg.norm(b - a)
                k = ss(-.345, -.400, R[:, 1]) * (R[:, 0] * sg > 0)
                t = ((P - a) @ u)[:, None]
                eje_ = a + t * u + np.array((0, 0, 0))
                d = P - eje_
                L_ = np.linalg.norm(d, axis=1)
                q_ = np.clip(t[:, 0] / np.linalg.norm(b - a), 0, 1)
                quiere = np.interp(q_, [0, .30, .60, 1.0], [.066, .066, .053, .046])
                P = P + d * (k * (np.minimum(1, quiere / (L_ + 1e-6)) - 1))[:, None]
        P = alisa_borde(P, F)
        col = np.tile(np.array(s[cual]), (len(P), 1))
        if cual == 'anorak':
            mu = np.minimum(*(np.linalg.norm(R - c.cab[f'wrist.{l}'], axis=1) for l in 'LR'))
            corta_ = .080 if s.get('guante') else .020
            F = [f for f in F if min(mu[i] for i in f) > corta_]
            if co in ('tweed', 'levita') and s.get('abierta', True):                       # la solapa y la raya de los botones
                col *= (1 - .45 * np.exp(-((np.abs(R[:, 0] - .012)) / .006) ** 2) * (R[:, 2] > .02) * (R[:, 1] < .60))[:, None]
        else:
            bajo = .035 - CORTE[co][3][0] * CORTE[co][3][1]                                 # por debajo del faldón no hace falta pantalón: así no asoma
            F = [f for f in F if min(R[i, 1] for i in f) > -.690 and max(R[i, 1] for i in f) < bajo + .035]
            if co == 'tweed':                                                           # calzón hasta la rodilla y vendas en la pantorrilla
                k = ss(-.375, -.395, R[:, 1])
                ven = np.array(s.get('vendas', (.20, .17, .12))) * (.72 + .40 * ss(-.2, .6, np.sin((R[:, 1] + .10 * R[:, 0]) * 2 * np.pi / .052)))[:, None]
                col = col + (ven - col) * k[:, None]
        if co == 'pluma':
            pa = s.get('tabique', (.062,))[0]
            yy = np.where(np.abs(R[:, 0]) > .19, np.abs(R[:, 0]), R[:, 1]) / pa if cual == 'anorak' else R[:, 1] / pa
            col = col * (.42 + .58 * ss(0, .42, np.abs(np.sin(np.pi * yy))))[:, None]
        if s.get('retoca'):
            col = s['retoca'](cual, R, col)
        o = nueva(cual, bl(P), F)
        K.colorea(o, np.clip(col, 0, 1))
        o.modifiers.new('g', 'SOLIDIFY').thickness = .003
        m = dict(pluma=dict(rug=.42, brillo=.45, relieve=((800, .0003), (38, .0016)), tinte=.10), anorak=dict(rug=.75, brillo=.22, relieve=((700, .0005), (55, .0035)), tinte=.16),
                 tweed=dict(rug=.95, brillo=.06, relieve=((900, .0012), (60, .003)), tinte=.28, pelusa=.4), levita=dict(rug=.92, brillo=.08, relieve=((900, .0008), (50, .003)), tinte=.18, pelusa=.3),
                 camisa=dict(rug=.95, brillo=.05, relieve=((700, .0007), (40, .004)), tinte=.22, pelusa=.3))[co]
        K.pon(o, K.material(cual, s[cual], atributo='tono', **m), 2 if cual == 'anorak' else 3, 1)
    return ta


# ------------------------------------------------------------------ lo que llevan en la cabeza
def de_torno(c, perfil, m, idx, incl=0.0, dy=0.0, dz=0.0, deforma=None, n=72):
    """una pieza torneada, puesta en la cabeza. perfil: [(radio, altura sobre los ojos)]"""
    V, F = torno(perfil, n)
    a = np.arctan2(V[:, 0], V[:, 2])
    V = V * (1, 1, 1.18)                                                                 # las cabezas son más largas que anchas
    if deforma is not None:
        V = V + deforma(a, V)
    V = V @ rot(X, incl).T + (0, dy, -.078 + dz)
    o = nueva('sombrero', bl(en_cabeza(c, V)), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .003
    return K.pon(o, m, idx, 1)


def sombrero(c, col, ala=.075, copa=.115, incl=-6, cinta=(.05, .04, .035), seed=1):
    """fieltro de ala ancha, vencido por el uso"""
    m = K.material('fieltro', col, .95, brillo=.05, relieve=((500, .0008), (30, .004)), tinte=.25, pelusa=.5)
    r = np.random.default_rng(seed).random(3) * 6.28
    de = lambda a, V: np.c_[0 * a, (.016 * np.sin(2 * a + r[0]) + .008 * np.sin(3 * a + r[1])) * ss(.10, .16, np.hypot(V[:, 0], V[:, 2])) - .020 * np.exp(-((V[:, 0]) / .03) ** 2) * (V[:, 1] > copa - .012 + .045), 0 * a]
    R0 = .0935
    de_torno(c, [(R0 + ala, .052), (R0 + ala * .55, .046), (R0 + .010, .044), (R0 - .001, .052), (R0 - .004, .080), (R0 - .012, .045 + copa * .75), (R0 - .028, .045 + copa * .96), (.035, .045 + copa), (.0005, .045 + copa)], m, 4, incl, .005, 0, de)
    de_torno(c, [(R0 + .0035, .052), (R0 + .0015, .078)], K.material('cinta', cinta, .8), 4, incl, .005)


def salacot(c, col, incl=-4):
    """el casco de corcho forrado de lona de los topógrafos en la India"""
    m = K.material('salacot', col, .9, brillo=.08, relieve=((300, .0008),), tinte=.12)
    de = lambda a, V: np.c_[0 * a, -.020 * (np.cos(a) ** 2) * ss(.10, .16, np.hypot(V[:, 0], V[:, 2])) , .030 * -np.sign(np.cos(a)) * 0 * a]
    de_torno(c, [(.160, .022), (.128, .046), (.106, .062), (.103, .092), (.094, .130), (.070, .162), (.035, .180), (.0005, .184)], m, 4, incl, .004, 0, de)
    de_torno(c, [(.110, .060), (.107, .084)], K.material('vuelta', tuple(.7 * x for x in col), .9), 4, incl, .004)


def turbante(c, col, vueltas=7, seed=2):
    """una tela larga dada muchas veces alrededor de la cabeza"""
    r = np.random.default_rng(seed)
    m = K.material('turbante', col, .95, brillo=.05, relieve=((600, .0008), (45, .004)), tinte=.15, pelusa=.3)
    t = np.linspace(0, 2 * np.pi, 90)
    par = []
    for k in range(vueltas):
        f = k / (vueltas - 1)
        R_ = .101 + .016 * np.sin(np.pi * (f * .8 + .1)) - .034 * f ** 2.5
        inc, ph = r.uniform(-.24, .24), r.uniform(0, 6.28)
        q = np.c_[R_ * np.sin(t), .058 + .078 * f + inc * R_ * .55 * np.cos(t + ph) + .016 * np.cos(t) * (1 - f), -.078 + 1.16 * R_ * np.cos(t)]
        par.append(K.tubo(en_cabeza(c, np.vstack([q, q[:2]])), .0175 * (1 + .12 * np.sin(5 * np.linspace(0, 6.28, 92) + k)), 10, False))
    V, F = K.une(par)
    K.pon(nueva('turbante', bl(V), F), m, 4, 1)
    casquete(c, m, 4, baja=-.05, frente=.40, holgura=.012, grueso=.004)


def pakol(c, col):
    """gorro de lana con el borde enrollado, el de Baltistán y todo el norte de Pakistán"""
    m = K.material('pakol', col, .97, brillo=.03, relieve=((420, .0014), (40, .003)), tinte=.2, pelusa=.6)
    t = np.linspace(0, 2 * np.pi, 80)
    par = [K.tubo(en_cabeza(c, np.c_[(.0985 + .003 * k) * np.sin(np.r_[t, t[:2]]), np.full(82, .050 + .017 * k), -.078 + 1.17 * (.0985 + .003 * k) * np.cos(np.r_[t, t[:2]])]), .0125, 10, False) for k in range(3)]
    V, F = K.une(par)
    K.pon(nueva('pakol', bl(V), F), m, 4, 1)
    de_torno(c, [(.100, .070), (.107, .098), (.092, .116), (.050, .122), (.0005, .123)], m, 4, -3, 0)


def capucha(c, col, abre=.62):
    an = K.material('capucha', col, .45, brillo=.42, relieve=((800, .0003), (38, .0016)), tinte=.12)
    casquete(c, an, 4, baja=-.95, frente=.95 + abre, holgura=.030, pliegue=.0045, seed=5, bulto=lambda az, el: .014 * np.exp(-((el - .2) / .5) ** 2) * max(0, -np.cos(az)) + .008 * abs(np.sin(6 * el)))


def frontal(c, dy=.052, dz=.020, apagado=False):
    """la linterna de la frente: una cajita, su cinta y el punto de luz → dónde está y hacia dónde alumbra"""
    q = np.array((0, dy, dz + .010))
    V, F = K.caja(q, (.044, .030, .026))
    K.pon(nueva('frontal', bl(en_cabeza(c, V)), F), K.material('plastico', (.05, .05, .055), .5), 7)
    t = np.linspace(0, 2 * np.pi, 21)[:-1]
    d = np.c_[.0125 * np.cos(t), .0125 * np.sin(t), 0 * t] + q + (0, 0, .0145)
    m = K.material('luz', (1, .86, .60), .4)
    if not apagado:
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (1, .85, .60, 1), 60
    K.pon(nueva('foco', bl(en_cabeza(c, d)), [list(range(20))]), m, 8)
    return en_cabeza(c, (q + (0, 0, .03))[None])[0], c.Rg['head'] @ np.array((0, -.22, 1.0))


def gafas_v(c, cristal=(.30, .10, .025), marco=(.035, .036, .042), sube=0.0):
    """gafas de ventisca, puestas o subidas"""
    R = rot(X, -30 * sube)
    P = lambda q: en_cabeza(c, np.asarray(q) @ R.T + (0, .004 + .070 * sube, .002 + .008 * sube))
    A, V_ = np.meshgrid(np.radians(np.linspace(-66, 66, 45)), np.linspace(-1, 1, 13))
    al = .034 * (1 - .16 * (np.abs(A) / 1.15) ** 3) - .010 * np.exp(-(A / .16) ** 2) * (V_ < 0)
    r_ = 1 + .05 * (1 - V_ ** 2)
    Q = np.stack([.083 * np.sin(A) * r_, al * V_, -.052 + .094 * np.cos(A) * r_], -1)
    g = np.arange(A.size).reshape(A.shape)
    F = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4).tolist()
    K.pon(nueva('cristal', bl(P(Q.reshape(-1, 3))), F), K.material('espejo', cristal, .10, brillo=.9, metal=.75), 6, 1)
    bo = np.concatenate([Q[0], Q[:, -1], Q[-1][::-1], Q[:, 0][::-1]])
    V, F = K.tubo(P(np.vstack([bo, bo[:2]])), .0062, 10, False)
    K.pon(nueva('marco', bl(V), F), K.material('marco', marco, .55, brillo=.35), 6, 1)


def rostro_f(c, q, mira=None):
    """la cara entera, con barba si la tiene"""
    s = QUIEN[q]
    if s.get('vello'):
        return rostro_h(c, q, mira)
    d = ojo_ref(c) - np.array((.031, .8115, .120))
    malla = cara(c, zona=lambda V: (V[:, 1] > .60 + d[1]) & (np.abs(V[:, 0]) < .16), arruga=arrugas(c, q, s.get('edad', .6), seed=len(q)), **s['piel'])
    boca(c)
    ojo(c, mira, s['iris'])
    cejas(c, malla, s.get('cejas', (.03, .02, .015)), grueso=.0028, dens=1.5e6, largo=.008)
    return malla


def manos_f(c, q):
    s = QUIEN[q]
    if s.get('guante'):
        guante_puesto(c, 'L', s['guante']), guante_puesto(c, 'R', s['guante'])
    else:
        cara(c, zona=lambda V: np.abs(V[:, 0]) > .41, **{**s['piel'], 'sombra': 0.0} if 'sombra' in s['piel'] else s['piel'])


def botas_f(c, q):
    s = QUIEN[q]
    for l in 'LR':
        antes = set(bpy.data.objects)
        K.bota(c, l)
        for o in set(bpy.data.objects) - antes:
            if not s.get('crampones') and o.name.split('.')[0] in ('crampon', 'correa'):
                bpy.data.objects.remove(o)
            elif s.get('bota') and o.name.split('.')[0] == 'bota':
                K.colorea(o, np.tile(s['bota'], (len(o.data.vertices), 1)))


def mochila_f(c, tela, col, tam=1.0, baja=0.0):
    ant, K.LONA = K.LONA, col
    mochila(c, tela, baja)
    K.LONA = ant


def piolet_f(c, l, punta, largo=None, frente=(1.0, 0, .3), mango=(.40, .26, .13), hunde=.06):
    """el piolet por la cruz, con la punta clavada de verdad en ese sitio del suelo"""
    P, _ = puno(c, l)
    q = np.asarray(punta, float)
    e = (P - q) / np.linalg.norm(P - q)
    K.piolet(q - e * hunde, e, np.asarray(frente, float), largo or float(np.linalg.norm(P - q)) + hunde - .005, mango)


def baston_f(c, l, punta, alto=.30, radio=.013, col=(.34, .21, .11)):
    """un palo largo que pasa por el puño y llega al suelo"""
    P, _ = puno(c, l)
    q = np.asarray(punta, float)
    e = (P - q) / np.linalg.norm(P - q)
    t = np.linspace(0, 1, 14)[:, None]
    L = np.linalg.norm(P - q) + alto
    V, F = K.tubo(q + e * L * t + .004 * np.sin(t * 7) * np.array((1, 0, 1)), np.linspace(radio * .8, radio * 1.1, 14), 12)
    K.pon(nueva('baston', bl(V), F), K.material('baston', col, .7, brillo=.2, relieve=((90, .002),), tinte=.3), 5)
    V, F = K.tubo([q - e * .05, q + e * .06], [.004, radio], 10)
    K.pon(nueva('regaton', bl(V), F), K.material('hierro', (.20, .20, .21), .42, metal=.8), 5)
    return q + e * L


def bufanda_f(c, col, seed=3):
    o = K.bufanda(c, seed=seed)
    o.data.materials.clear()
    o.data.materials.append(K.material('bufanda', col, .95, brillo=.08, relieve=((420, .0018), (70, .003)), tinte=.2, pelusa=.5))


# ------------------------------------------------------------------ el suelo
def ladera(mu, m, idx=20, x=(-60, 1980), fondo=(-1.6, 8.0), pend=1.15, romo=.30, ruido=None, nx=1500, nz=520, hondo=None):
    """una loma cuyo borde, visto de frente, es exactamente S(x). ruido(X, Z, H) → metros hacia fuera de la ladera (cero en el borde)"""
    from scipy.ndimage import gaussian_filter1d
    xs = np.linspace(*x, nx)
    zs = np.r_[np.linspace(fondo[0], 0, 60)[:-1], fondo[1] * np.linspace(0, 1, nz) ** 1.5]
    px = (xs - 960) / mu.e
    XX, ZZ = np.meshgrid(px, zs)
    base = np.interp(np.clip(xs, 0, 1919), np.arange(1920), mu.s)
    # el detalle del filo se queda en el filo: cuanto más abajo, más redonda la loma
    paso, sig = (xs[1] - xs[0]), np.array((0, 12, 34, 72, 130, 200, 280, 360.0))
    Q_ = np.stack([base if q == 0 else gaussian_filter1d(base, q / paso, mode='nearest') for q in sig])
    quiere = np.interp(np.abs(zs), [0, .05, .16, .40, .85, 1.6, 2.8, 5.0], np.arange(8.0))
    i0 = np.clip(quiere.astype(int), 0, 6)
    fr = (quiere - i0)[:, None]
    PF = Q_[i0] * (1 - fr) + Q_[i0 + 1] * fr
    # la espina que baja de cada punta no cae a plomo: serpentea
    desv = (.35 * np.sin(ZZ * 1.3 + 1.0) + .22 * np.sin(ZZ * 2.9)) * np.clip(ZZ / 1.2, 0, 1)
    ii = np.arange(len(zs))[:, None]
    jj = np.clip((XX - desv - px[0]) / (px[1] - px[0]), 0, nx - 1.001)
    j0 = jj.astype(int)
    PF = PF[ii, j0] * (1 - (jj - j0)) + PF[ii, j0 + 1] * (jj - j0)
    cae = pend * (np.sqrt(ZZ ** 2 + romo ** 2) - romo) * np.where(ZZ < 0, 1.6, 1.0)
    Y_ = (540 - PF) / mu.e - cae
    if ruido is not None:
        q = np.clip(ZZ / .25, 0, 1)
        Y_ = Y_ + ruido(XX, ZZ, cae) * np.where(ZZ > 0, q, 0)
    Y_ = np.minimum(Y_, np.tile((540 - base) / mu.e, (len(zs), 1)))
    g = np.arange(XX.size).reshape(XX.shape)
    F = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
    malla_('ladera', np.stack([XX, Y_, ZZ], -1).reshape(-1, 3), F, m, idx)
    from scipy.interpolate import RegularGridInterpolator
    al = RegularGridInterpolator((zs, px), Y_, bounds_error=False, fill_value=None)
    return lambda X_, Z_: al(np.stack([np.asarray(Z_, float), np.asarray(X_, float)], -1))


def malla_(nom, P, F, m, idx):
    """malla de cuadriláteros, deprisa"""
    me = bpy.data.meshes.new(nom)
    me.vertices.add(len(P)); me.vertices.foreach_set('co', bl(P).astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    o = bpy.data.objects.new(nom, me)
    bpy.context.scene.collection.objects.link(o)
    K.pon(o, m, idx)
    return o


def ruido3(x, z, f, seed, octv=4):
    """fBm en metros (centrado en cero)"""
    import cv2
    r = np.random.default_rng(seed)
    t, a, s = np.zeros_like(x), 1.0, 0.0
    for o in range(octv):
        g = r.random((512, 512)).astype(np.float32)
        u, v = x * f * 2 ** o + 256.3, z * f * 2 ** o + 120.9
        t += a * cv2.remap(g, u.astype(np.float32), v.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        s += a
        a *= .5
    return t / s - .5


def nieve_m(col=(.80, .83, .88)):
    return K.material('nieve', col, .82, relieve=((9, .012), (40, .006), (150, .0022)), brillo=.18)


def _cresta(n, k, p=2.0):
    return (1 - np.abs(np.clip(n * k, -1, 1))) ** p


def nieve_viva(seed=5, viento=-.36, huellas=None, e=138, dunas=.52, surcos=.17):
    """nieve de altura: dunas, sastrugis a parches que el viento deja con la cresta afilada, y surcos que bajan por la línea de caída.
    huellas: (x0, x1) en píxeles: la traza que ha dejado quien camina por el filo"""
    def r(x, z, h):
        w1, w2 = ruido3(x, z, .45, seed + 1), ruido3(x + 9, z, .45, seed + 2)
        X, Z = x + 1.3 * w1, z + 1.3 * w2
        co, si = np.cos(viento), np.sin(viento)
        a, b = X * co + Z * si, -X * si + Z * co
        t = dunas * ruido3(x * .8 + .35 * z, z * .8, .22, seed) * np.clip(h, 0, 1.4)
        zo = np.clip((ruido3(x * .7, z, .42, seed + 3) + .05) / .15, 0, 1)
        sa = _cresta(ruido3(a * .34, b * 1.5, 1.0, seed + 4, 3), 4.4) + .40 * _cresta(ruido3(a * .42, b * 1.9, 2.3, seed + 5, 3), 4.2)
        t = t + .085 * sa * (.18 + .82 * zo) * np.clip(h * 2.2, 0, 1)
        su = _cresta(ruido3(X * 1.1 + .5 * Z, Z * .16, 1.0, seed + 6, 3), 3.4, 1.5)
        t = t + surcos * su * np.clip((h - .7) / 1.6, 0, 1) * (1 - .6 * zo)
        if huellas:
            r_ = np.random.default_rng(seed)
            x0, x1 = ((q - 960) / e for q in huellas)
            for i, xx in enumerate(np.arange(x0, x1, .36)):
                zz = (.20 if i % 2 else .37) + r_.normal(0, .02)
                d = ((x - xx - r_.normal(0, .03)) / .120) ** 2 + ((z - zz) / .058) ** 2
                q = d < 9
                t[q] += -.115 * np.exp(-d[q] ** 1.4) + .012 * np.exp(-(np.sqrt(d[q]) - 1.4) ** 2 / .05)
        return t
    return r


def roca_nevada(nom='roca', col=(.105, .088, .076), nieve=(.80, .83, .88)):
    """piedra oscura con la nieve agarrada en todo lo que mira al cielo"""
    m = K.material(nom, col, .88, relieve=((5, .05), (17, .022), (60, .006)), tinte=.45)
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']
    g, se, rn = n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeTexNoise')
    rn.inputs['Scale'].default_value, rn.inputs['Detail'].default_value = 6.0, 5.0
    su, mr, mx = n.new('ShaderNodeMath'), n.new('ShaderNodeMapRange'), n.new('ShaderNodeMix')
    su.operation = 'MULTIPLY_ADD'
    l.new(g.outputs['Normal'], se.inputs[0])
    l.new(rn.outputs[0], su.inputs[0]); su.inputs[1].default_value = .55; l.new(se.outputs['Z'], su.inputs[2])
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = .92, 1.02
    l.new(su.outputs[0], mr.inputs['Value'])
    mx.data_type = 'RGBA'
    l.new(mr.outputs[0], mx.inputs['Factor'])
    vi = b.inputs['Base Color'].links[0].from_socket
    l.new(vi, mx.inputs[6]); mx.inputs[7].default_value = (*nieve, 1)
    l.new(mx.outputs[2], b.inputs['Base Color'])
    return m


def rocas(alt, grupos, seed=3, e=138, idx=21, **k):
    """grupos: (x px, y px del cuadro, tamaño en m, cuántas, cuánto se esparcen). Poliedros tallados por planos, hundidos en la nieve"""
    r = np.random.default_rng(seed)
    zz = np.linspace(.05, 7.6, 400)
    par = []
    a, b = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 47), np.arange(72) / 72 * 2 * np.pi, indexing='ij')
    V0 = np.stack([np.cos(a) * np.cos(b), np.sin(a), np.cos(a) * np.sin(b)], -1).reshape(-1, 3)
    F0 = np.array([[k_ * 72 + j, k_ * 72 + (j + 1) % 72, (k_ + 1) * 72 + (j + 1) % 72, (k_ + 1) * 72 + j] for k_ in range(46) for j in range(72)])
    for xp, yp, tam, n, esp, *cae in grupos:
        lar, inc = cae or (.55 * esp, 0)                                             # espolones: alargados por la línea de caída, con su inclinación
        for i in range(n):
            t = tam * (1 if i == 0 else r.uniform(.22, .80) ** 1.2)
            g_ = 0 if i == 0 else r.uniform(-1, 1) * lar
            x = (xp - 960) / e + (0 if i == 0 else r.normal(0, esp)) + inc * g_
            y = (540 - yp) / e - g_
            yy = alt(np.full_like(zz, x), zz)
            z = float(zz[np.argmin(np.abs(yy - y))])
            c = np.array((x, float(alt(x, z).ravel()[0]), z))
            nn = r.normal(size=(15, 3))
            nn /= np.linalg.norm(nn, axis=1, keepdims=True)
            d = r.uniform(.55, 1.0, 15)
            ra = np.min(np.where(V0 @ nn.T > .05, d / np.maximum(V0 @ nn.T, .05), 9), 1)
            on = sum(np.sin(V0 @ (r.normal(size=3) * q) + 6 * r.random()) / q for q in (7, 11, 19, 31)) * .22
            V = V0 * (np.clip(ra, .3, 1.35) + on)[:, None]
            g = np.radians(r.uniform(-28, 28))
            V = V * (r.uniform(.95, 1.5), r.uniform(.65, 1.05), r.uniform(.7, 1.0)) * t
            V = np.stack([V[:, 0] * np.cos(g) - V[:, 1] * np.sin(g), V[:, 0] * np.sin(g) + V[:, 1] * np.cos(g), V[:, 2]], 1)
            par.append((V + c + (0, .06 * t, -.22 * t), F0 + len(par) * len(V0)))
    V, F = np.concatenate([p[0] for p in par]), np.concatenate([p[1] for p in par])
    malla_('rocas', V, F, roca_nevada(**k), idx)


def mundo_luz(col, f):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (*col, 1), f
    return sc


ESCENA = {}                                                                          # nombre → (quiénes, función que posa, función que monta)


def figura(esc, q):
    c = Cuerpo(QUIEN[q]['formas'])
    c.nombre = q
    return c, *ESCENA[esc]['posa'](c, q)


def principal():
    que, esc = sys.argv[1:3]
    os.chdir(AQUI)
    if que == 'cose':
        cose_f(esc, sys.argv[3])
    elif que == 'monta':
        ru, W, H, mu = sys.argv[3], *map(int, sys.argv[4:7])
        z = [float(v) for v in sys.argv[8:12]] if len(sys.argv) > 7 and sys.argv[7] == 'zona' else None
        ESCENA[esc]['monta'](W, H, z)
        pases(ru, mu)
    elif que == 'todo':
        cola, vivos = list(ESCENA[esc]['quien']), []
        while cola or vivos:
            while cola and len(vivos) < 3:
                q = cola.pop(0)
                vivos.append((q, subprocess.Popen([sys.executable, sys.argv[0], 'cose', esc, q], stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)))
            for x in list(vivos):
                if x[1].poll() is not None:
                    vivos.remove(x)
                    print('cosido', x[0], x[1].returncode, flush=True)
            import time
            time.sleep(.5)
        subprocess.run([sys.executable, sys.argv[0], 'monta', esc, os.path.join(SAL, esc + '.exr'), *sys.argv[3:6]], check=True)


JOVEN = mb(caucasian_male_young=.75, caucasian_male_old=.25, universal_male_young_averagemuscle_averageweight=.8, universal_male_old_averagemuscle_averageweight=.2)
CASTANO, RUBIO, NEGRO = (.055, .032, .018), (.16, .095, .045), (.020, .014, .011)
