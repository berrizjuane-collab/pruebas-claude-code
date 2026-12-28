"""vestir.py — de la piel hacia fuera: el plumífero ya simulado, con sus paños de refuerzo, y encima todo lo demás."""
import bpy
import numpy as np

import equipo as EQ
import sastre as SA
from figura import *


def aprieta(V, s, es):
    """por dónde ciñe el arnés: la cintura y los muslos"""
    b = np.maximum(np.exp(-((V[:, 1] - .165) / .020) ** 2), np.exp(-((V[:, 1] + .052) / .018) ** 2) * (np.abs(V[:, 0]) > .02))
    return np.where(es, 0, b)


def paños(V, s, es):
    """refuerzos sin cámaras: hombros, rodillas y antebrazos"""
    y, z = V[:, 1], V[:, 2]
    a = ss(.563, .575, y) * (~es)
    a = np.maximum(a, ss(.140, .130, s) * es * ss(.0, .02, s))
    a = np.maximum(a, ss(.112, .102, np.abs(y + .315)) * ss(.0, .012, z) * (~es) * (y < .0))
    return a


def corta_mono(c, **k):
    return SA.patron(c, 'mono', cinta=aprieta, liso=paños, holgura=k.pop('holgura', 1.3), pluma=k.pop('pluma', .028), **k)


BRILLO = [.45]                                                                       # cuánto espejea el nailon; de día, menos


def mono(c, ruta, k, col, ref, sub=1):
    """el plumífero de una pieza, puesto. → puntos, caras, reposo, manga"""
    P, F, d = SA.puesta(ruta, k)
    P = alisa(P, F, 1, .4)
    P = alisa_borde(P, F)
    R, s, es = d['R'], d['largo'], d['manga']
    pa = paños(R, s, es)[:, None]
    hi = d['hilo'][:, None] * (1 - pa)
    C = np.array(col) * (1 - pa) + np.array(ref) * pa
    z = np.exp(-(np.abs(R[:, 0]) / .006) ** 2) * (R[:, 2] > 0) * (R[:, 1] > -.02)                      # la cremallera
    C = C * (1 - .62 * hi) * (1 - .7 * z[:, None])
    o = nueva('traje', bl(P), F)
    K.colorea(o, np.clip(C, 0, 1))
    o.modifiers.new('g', 'SOLIDIFY').thickness = .002
    K.pon(o, K.material('nailon', col, .46, atributo='tono', brillo=BRILLO[0], relieve=((760, .0003), (60, .0012)), tinte=.08, pelusa=.18), 2, sub)
    return P, F, R, es


def cabeza(c, quien, mira=None):
    """cara, boca, ojos y cejas; la barba, solo si no va debajo de la capucha"""
    s = QUIEN[quien]
    if s['vello'][0] > 0:
        return rostro_h(c, quien, mira)
    d = ojo_ref(c) - np.array((.031, .8115, .120))
    malla = cara(c, zona=lambda V: (V[:, 1] > .60 + d[1]) & (np.abs(V[:, 0]) < .16), arruga=arrugas(c, quien, s.get('edad', 1.0), seed=len(quien)), **s['piel'])
    boca(c)
    ojo(c, mira, s['iris'], 0.0)
    cejas(c, malla, tuple(.8 * x for x in s['vello'][2]), grueso=.0031, dens=1.5e6, largo=.0088)
    return malla


def altura(fig, ruta, k, enciende=True, fuerza=60.0, casco=True, mirada=None, oxigeno=True, mochila=True, capucha=True, tubo_=True, gafas=None, manos_=None, crampon=True):
    """alguien de hoy a ocho mil metros, entero. → luz: (sitio, dirección), cintura: de dónde cuelga la cuerda"""
    c, q = fig.c, QUIEN[fig.quien]
    cabeza(c, fig.quien, mirada)
    P, F, R, es = mono(c, ruta, k, q['traje'], q['refuerzo'])
    B = EQ.Bulto(P, F)
    if capucha:
        EQ.capucha(c, q['traje'])
    cuello_(c, P, R, q['traje'])
    luz = EQ.casco(c, q['casco'], enciende=enciende, fuerza=fuerza, sube=.012) if casco else None
    cin = EQ.arnes(c, P, F, R, es)
    if mochila:
        o, M = EQ.mochila(c, B, q['mochila'], seed=len(fig.quien) + 3)
    if oxigeno:
        h = c.punto('upperarm01.L') * .45 + c.punto('neck01') * .55
        e = c.Rg['spine01']
        q_ = [c.punto('spine01') + e @ np.array((.035, .02, .20)), c.punto('spine02') + e @ np.array((.10, .0, .215)), c.punto('spine03') + e @ np.array((.20, -.02, .08)), c.punto('spine03') + e @ np.array((.13, -.04, -.12))]
        q_, _ = B.fuera(np.array(q_), .022)
        EQ.mascara_o2(c, tubo_a=q_ if tubo_ else None)
    if gafas is not None:
        EQ.mascara(c, gafas)
    g = K.material('guante', q['guante'], .62, brillo=.35, relieve=((130, .0018), (45, .004)), tinte=.2)
    for l in 'LR':
        (manos_ or EQ.guante)(c, l, g)
        EQ.bota(c, l, q['bota'], crampon=crampon)
    return luz, cin, B


def cuello_(c, P, R, col, mas=0.0):
    """el cuello alto del plumífero, cerrado sobre la barbilla: tapa el hueco entre el traje y la capucha. mas: sitio de más para la barbilla"""
    a = np.arange(56) / 56 * 2 * np.pi
    V = []
    for y, rx, rz, b in ((.655, .115, .105, 0), (.675, .108, .102, .010), (.700, .100, .100, .014), (.722, .096, .102, .004), (.745, .094, .104, .014), (.768, .092, .104, .012), (.785, .086, .098, .0)):
        zc = .014 + (y - .655) * .22
        ar = .0025 * np.sin(17 * a + y * 300) + .002 * np.sin(29 * a)
        V.append(np.stack([(rx + b + ar) * np.cos(a), np.full(56, y) - .030 * np.clip(-np.sin(a), 0, 1) * 0 - .040 * np.clip(np.sin(a), 0, 1) ** 2 * ss(.72, .785, y), zc + (rz + b + ar + mas * np.clip(np.sin(a), 0, 1) * ss(.67, .72, y)) * np.sin(a)], 1))
    V = np.concatenate(V)
    F = [[i * 56 + j, i * 56 + (j + 1) % 56, (i + 1) * 56 + (j + 1) % 56, (i + 1) * 56 + j] for i in range(6) for j in range(56)]
    t = ss(.655, .770, V[:, 1])[:, None]
    f = lambda b: V @ c.Rg[b].T + c.Tg[b] + c.raiz
    o = nueva('cuello', bl(f('spine01') * (1 - t) + (f('neck02') * .5 + f('head') * .5) * t), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .004
    return K.pon(o, K.material('cuello', col, .42, brillo=.4, relieve=((700, .0003), (55, .002)), tinte=.1), 2, 1)


def etiqueta(antes, quien):
    """todo lo que se haya creado desde `antes` es de esta persona"""
    for o in bpy.context.scene.objects:
        if o.name not in antes:
            o['quien'] = quien
