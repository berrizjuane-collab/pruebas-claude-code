"""enseres.py — lo que va a la espalda y no es una montaña: bidón azul, fardo de rafia atado en cruz y caja con su número.

Ejes de la carga, los mismos que en carga.py: x a lo ancho, y arriba (0 = la cima de la montaña de lona), z hacia la espalda de quien la lleva.
Índices: 14 plástico del bidón, 15 tapa y aro, 16 rafia, 17 caja, 18 esterilla, 12 cuerdas.
"""
import os

import numpy as np

import carga as CG
import piezas as K
from anorak import *
from gente import suaviza, torno

ss = K.ss
FU = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fuentes', 'BigShouldersStencil.ttf')
AZUL, AZUL2, CREMA = (.022, .070, .330), (.016, .045, .225), (.62, .55, .42)
ANCLA = dict(monte=None, bidon=((.150, -.93, .275), (.200, -1.38, .275)), fardo=((.165, -.92, .285), (.215, -1.36, .285)), caja=((.165, -.92, .262), (.205, -1.40, .262)), doble=((.165, -.95, .275), (.215, -1.42, .275)))
BASE = -1.53


def cabo(P, T, r=.0062, m=None):
    return K.tubo(CG.coloca(suaviza(np.array(P, float), 4), T), r, 8, False)


def ata(partes, T):
    m = K.material('cabo', CREMA, .85, brillo=.15, relieve=((500, .0006),), tinte=.15)
    V, F = K.une(partes)
    return K.pon(nueva('cabos', bl(V), F), m, 12)


def eje_x(V):
    """de pie a tumbado: el eje vertical pasa a ser el ancho"""
    return np.stack([V[:, 1], -V[:, 0], V[:, 2]], 1)


def bidon(T, centro=(0, -1.18, .085), R=.185, H=.60, tumbado=False, nombre='bidon'):
    """plástico azul con dos nervios, tapa negra y aro de cierre"""
    h = H / 2
    pe = [(0, -h)] + [(R * k, y) for k, y in ((.90, -h), (.985, -h + .012), (1, -h + .035), (1, -h * .44), (1.035, -h * .40), (1.035, -h * .33), (1, -h * .29), (1, h * .29), (1.035, h * .33), (1.035, h * .40), (1, h * .44), (1, h - .075), (.95, h - .050))]
    V, F = torno([(r, y) for r, y in pe], 72)
    ta = [(R * k, y) for k, y in ((.97, h - .054), (1.06, h - .052), (1.075, h - .040), (1.06, h - .026), (1.0, h - .020), (.96, h - .004), (.90, h), (.55, h - .004), (.50, h + .004), (0, h + .004))]
    Vt, Ft = torno(ta, 72)
    for V_, F_, m, idx, n in ((V, F, K.material('hdpe', AZUL, .46, brillo=.32, relieve=((60, .0010),), tinte=.10), 14, 'bidon'), (Vt, Ft, K.material('tapa', (.030, .032, .040), .5, brillo=.35), 15, 'tapa')):
        P = eje_x(V_) if tumbado else V_
        K.pon(nueva(n, bl(CG.coloca(P + centro, T)), F_), m, idx)
    a = np.linspace(0, 2 * np.pi, 49)
    q = np.stack([R * 1.075 * np.cos(a), np.full(49, h - .040), R * 1.075 * np.sin(a)], 1)
    V, F = K.tubo(CG.coloca((eje_x(q) if tumbado else q) + centro, T), .0085, 8, False)
    K.pon(nueva('aro', bl(V), F), K.material('aro', (.62, .63, .66), .30, metal=.85, brillo=.5), 15)


def cuerpo_blando(T, centro, medidas, m, idx, nombre, n=4.2, arruga=.010, seed=1, panza=.10):
    """un bulto de tela: caja de cantos redondos que se vence y se arruga donde la aprieta la cuerda"""
    r = np.random.default_rng(seed)
    a, b = np.meshgrid(np.linspace(0, np.pi, 70), np.arange(120) / 120 * 2 * np.pi, indexing='ij')
    D = np.stack([np.sin(a) * np.cos(b), np.cos(a), np.sin(a) * np.sin(b)], -1).reshape(-1, 3)
    k = (np.abs(D) ** n).sum(1) ** (-1 / n)
    P = D * k[:, None]
    me = np.asarray(medidas) / 2
    P = P * me
    P[:, [0, 2]] *= (1 + panza * np.sin(np.pi * np.clip((P[:, 1] / me[1] + 1) / 2, 0, 1)) - .04)[:, None]
    q = sum(np.sin(P @ g + p) for g, p in zip(r.normal(0, 1, (6, 3)) * (30, 14, 30), r.random(6) * 6.28)) / 2.4
    ap = np.exp(-(P[:, 0] / .020) ** 2) * (np.abs(P[:, 2]) > .4 * me[2]) + np.exp(-(P[:, 1] / .020) ** 2) + np.exp(-((np.abs(P[:, 1]) - .62 * me[1]) / .016) ** 2)
    P = P + D * (arruga * q - .013 * np.clip(ap, 0, 1))[:, None]
    F = [[i * 120 + j, i * 120 + (j + 1) % 120, (i + 1) * 120 + (j + 1) % 120, (i + 1) * 120 + j] for i in range(69) for j in range(120)]
    o = nueva(nombre, bl(CG.coloca(P + centro, T)), F)
    if m is not None:
        K.pon(o, m, idx)
    return o, P, D


def vueltas(P, centro, T, medidas, r=.0062):
    """cuerda en cruz y dos vueltas de través, pegadas a la forma"""
    from scipy.spatial import cKDTree
    me, ar = np.asarray(medidas) / 2, cKDTree(P)
    a = np.linspace(0, 2 * np.pi, 80)
    out = []
    for q in (np.stack([0 * a, np.cos(a) * me[1] * 1.4, np.sin(a) * me[2] * 1.4], 1), np.stack([np.cos(a) * me[0] * 1.4, 0 * a, np.sin(a) * me[2] * 1.4], 1), np.stack([np.cos(a) * me[0] * 1.4, 0 * a + .62 * me[1], np.sin(a) * me[2] * 1.4], 1), np.stack([np.cos(a) * me[0] * 1.4, 0 * a - .62 * me[1], np.sin(a) * me[2] * 1.4], 1)):
        d, i = ar.query(q, k=6)
        p = P[i].mean(1)
        n = p / np.maximum(np.linalg.norm(p, axis=1, keepdims=True), .05)
        q = suaviza(p + n * (r + .002), 3)
        q[-1] = q[0]
        out.append(K.tubo(CG.coloca(q + centro, T), r, 8, False))
    return out


def fardo(T, centro=(0, -1.14, .085), medidas=(.50, .66, .34), seed=1, rayas=True):
    """rafia blanca con franjas azules, atada en cruz"""
    o, P, D = cuerpo_blando(T, centro, medidas, None, 16, 'fardo', seed=seed)
    x = P[:, 0] / (medidas[0] / 2)
    C = np.tile((.56, .54, .49), (len(P), 1))
    if rayas:
        q = np.clip(ss(.50, .54, np.abs(x)) * ss(.80, .76, np.abs(x)) + ss(.055, .035, np.abs(x)), 0, 1)
        C = C + (np.array(AZUL) * 1.2 - C) * q[:, None]
    else:
        C[:] = (.030, .085, .34)
    r = np.random.default_rng(seed)
    C *= (1 + .10 * np.sin(P[:, 1] * 90 + 3 * np.sin(P[:, 0] * 20)) * .5 + r.normal(0, .02, len(P)))[:, None]
    K.colorea(o, np.clip(C, .01, .9))
    K.pon(o, K.material('rafia', rug=.62, atributo='tono', brillo=.28, relieve=((700, .0005), (90, .0016))), 16)
    ata(vueltas(P, centro, T, medidas), T)


def esterilla(T, y=-.76, z=.085, r=.085, ancho=.56, col=(.040, .10, .30)):
    """la colchoneta enrollada, encima de todo"""
    a = np.linspace(0, 5.2 * 2 * np.pi, 240)
    e = r * (.18 + .82 * a / a[-1])
    b = np.stack([0 * a, y + e * np.sin(a), z + e * np.cos(a)], 1)
    V = np.vstack([b + (sx * ancho / 2, 0, 0) for sx in np.linspace(-1, 1, 14)])
    n = len(a)
    F = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(13) for j in range(n - 1)]
    o = nueva('esterilla', bl(CG.coloca(V, T)), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .010
    K.pon(o, K.material('espuma', col, .85, brillo=.12, relieve=((160, .0012),), tinte=.12), 18)
    par = []
    for x in (-.17, .17):
        t = np.linspace(0, 2 * np.pi, 40)
        par.append(K.tubo(CG.coloca(np.stack([0 * t + x, y + (r + .008) * np.cos(t), z + (r + .008) * np.sin(t)], 1), T), .0055, 8, False))
    ata(par, T)


def letrero(lineas, W=640, H=640, fondo=(150, 118, 78), tinta=(20, 22, 30), veta=True, marco=True, seed=2):
    """la cara de una caja, con lo que lleva pintado a esténcil → imagen de Blender"""
    from PIL import Image, ImageDraw, ImageFont
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W] / 100.0
    v = sum(np.sin(yy * f * 6 + 1.3 * np.sin(xx * .8 + p) + p) for f, p in zip((1.0, 2.3, 5.1), r.random(3) * 6)) / 3 if veta else 0 * xx
    im = np.clip(np.array(fondo, float) * (1 + .10 * v + .03 * r.normal(0, 1, (H, W)))[..., None], 0, 255)
    I = Image.fromarray(im.astype(np.uint8))
    d = ImageDraw.Draw(I)
    for tx, cu, y in lineas:
        F = ImageFont.truetype(FU, cu)
        F.set_variation_by_axes([820, 60])
        d.text((W / 2, y), tx, font=F, fill=tinta, anchor='mm')
    a = np.asarray(I).astype(float) / 255
    a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    b = bpy.data.images.new('letrero', W, H, float_buffer=True)
    b.colorspace_settings.name = 'Non-Color'
    q = np.ones((H, W, 4), np.float32)
    q[..., :3] = a[::-1]
    b.pixels.foreach_set(q.ravel())
    return b


def caja(T, centro=(0, -1.16, .072), medidas=(.46, .58, .34), lineas=(('Nº 061', 190, 235), ('25 KG', 150, 430)), fondo=(158, 124, 82), tinta=(24, 26, 34)):
    """madera contrachapada con sus listones, y el número en las cuatro caras"""
    me = np.asarray(medidas) / 2
    V, F, uv, k = [], [], [], 0
    for ej, sg in ((2, 1), (2, -1), (0, 1), (0, -1), (1, 1), (1, -1)):
        o1 = {2: (0, 1), 0: (2, 1), 1: (0, 2)}[ej]
        q = []
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p = np.zeros(3)
            p[ej], p[o1[0]], p[o1[1]] = sg * me[ej], a * me[o1[0]], b * me[o1[1]]
            q.append(p)
        giro = -1 if (ej == 2 and sg < 0) or (ej == 0 and sg > 0) else 1
        V += q
        F.append([k, k + 1, k + 2, k + 3])
        uv += [((a * giro + 1) / 2, (b + 1) / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        k += 4
    o = nueva('caja', bl(CG.coloca(np.array(V) + centro, T)), F, False)
    l = o.data.uv_layers.new(name='uv')
    l.data.foreach_set('uv', np.array(uv, np.float32).ravel())
    m = K.material('caja', (.4, .3, .2), .72, brillo=.2, relieve=((40, .0010),))
    n = m.node_tree.nodes
    im = n.new('ShaderNodeTexImage')
    im.image = letrero(lineas, fondo=fondo, tinta=tinta)
    m.node_tree.links.new(im.outputs['Color'], n['Principled BSDF'].inputs['Base Color'])
    K.pon(o, m, 17)
    par = []
    for x in (-1, 1):
        for z in (-1, 1):
            par.append(K.caja(np.array((x * (me[0] - .012), 0, z * (me[2] - .004))), (.042, medidas[1] + .012, .022)))
        for y in (-1, 1):
            par.append(K.caja(np.array((x * (me[0] - .002), y * (me[1] - .020), 0)), (.020, .042, medidas[2] + .016)))
    for z in (-1, 1):
        for y in (-1, 1):
            par.append(K.caja(np.array((0, y * (me[1] - .020), z * (me[2] - .002))), (medidas[0] + .012, .042, .020)))
    Vv, Ff = K.une(par)
    b = nueva('listones', bl(CG.coloca(Vv + centro, T)), Ff, False)
    b.modifiers.new('b', 'BEVEL').width = .003
    K.pon(b, K.material('liston', tuple(.80 * (c / 255) ** 2.2 for c in fondo), .75, brillo=.15, relieve=((120, .0008),), tinte=.2), 19)
    a = np.linspace(0, 1, 5)
    ro = lambda e1, e2, x: np.array([x + s1 * e1 + s2 * e2 for s1, s2 in ((-1, -1), (-1, 1), (1, 1), (1, -1), (-1, -1))])
    ex, ey, ez = np.eye(3)
    q = [ro(ey * (me[1] + .010), ez * (me[2] + .012), ex * x) for x in (-.125, .125)]
    ata([K.tubo(CG.coloca(np.vstack([np.linspace(p, q_, 12) for p, q_ in zip(w[:-1], w[1:])]) + centro, T), .0062, 8, False) for w in q], T)


def monta(cual, T):
    """cual: monte, bidon, fardo, caja o doble"""
    if cual == 'monte':
        return CG.monta(T)
    if cual == 'bidon':
        bidon(T)
        esterilla(T, y=-.775, col=(.30, .20, .07))
        t = np.linspace(0, 2 * np.pi, 60)
        ata([K.tubo(CG.coloca(np.stack([.200 * np.cos(t), 0 * t + y, .085 + .200 * np.sin(t)], 1), T), .0062, 8, False) for y in (-1.02, -1.36)], T)
    elif cual == 'fardo':
        fardo(T)
        cuerpo_blando(T, (0, -.735, .085), (.40, .15, .26), K.material('saco', (.20, .040, .030), .85, brillo=.15, relieve=((60, .002),), tinte=.15, pelusa=.2), 18, 'saco', n=3.0, arruga=.008, seed=5)
    elif cual == 'caja':
        caja(T)
        esterilla(T, y=-.785, z=.072, col=(.030, .085, .075))
    elif cual == 'doble':
        bidon(T, (0, -1.345, .085), R=.165, H=.52, tumbado=True)
        fardo(T, (0, -.955, .085), (.50, .40, .32), 7, False)
        t = np.linspace(0, 2 * np.pi, 60)
        ata([K.tubo(CG.coloca(np.stack([0 * t + x, -1.345 + .178 * np.cos(t), .085 + .178 * np.sin(t)], 1), T), .0062, 8, False) for x in (-.13, .13)], T)
