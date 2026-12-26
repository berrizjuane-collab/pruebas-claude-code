"""plantel.py — quién es quién en esta película, y cómo se planta un cuerpo en el mundo.

Son interpretaciones, no retratos: la web dice quiénes fueron y qué hicieron, no cómo eran sus caras ni de qué color iban vestidos.
Mundo: x a la derecha de la cámara, y arriba (0 = suelo), z hacia nosotros. Metros.
"""
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')]
import cv2
import numpy as np

from comun import *

JM, VM, AM, AV = (F_ + q for q in ('caucasian-male-young', 'caucasian-male-old', 'asian-male-young', 'asian-male-old'))
AF, AFV = F_ + 'asian-female-young', F_ + 'asian-female-old'
UM, UV_ = (F_ + q for q in ('universal-male-young-averagemuscle-averageweight', 'universal-male-old-averagemuscle-averageweight'))
UF, UFV = (F_ + q for q in ('universal-female-young-averagemuscle-averageweight', 'universal-female-old-averagemuscle-averageweight'))
foto = lambda q, s='male': q + '_lightskinned_' + s + '_diffuse' + ('2' if q == 'young' else '') + '.png'

HIMALAYA = {**lados('cheek/%s-cheek-bones-incr', .70), 'head/head-round': .25, 'nose/nose-width2-incr': .25, 'nose/nose-scale-depth-decr': .15, **lados('eyes/%s-eye-epicanthus-in', .35)}
ALPES = {'nose/nose-hump-incr': .35, 'nose/nose-scale-vert-incr': .25, 'nose/nose-width2-decr': .25, **lados('eyes/%s-eye-push1-in', .35), **lados('eyes/%s-eye-push2-in', .30), 'eyebrows/eyebrows-trans-forward': .40, 'eyebrows/eyebrows-trans-down': .35,
         'chin/chin-prominent-incr': .25, **lados('eyes/%s-eye-epicanthus-out', .4)}

QUIEN.update(
    tichy=dict(formas={JM: .45, VM: .55, UM: .45, UV_: .55, 'head/head-oval': .30, 'head/head-fat-decr': .55, 'forehead/forehead-scale-vert-incr': .35, **lados('cheek/%s-cheek-volume-decr', .45), **ALPES}, edad=1.05, gesto={},
               piel=dict(foto=foto('middleage'), tinte=(.98, .80, .70), sangre=.85, sombra=.30, relieve=.0013), vello=(.70, .0085, (.115, .075, .045)), iris=(.10, .13, .15),
               anorak=(.46, .43, .33), pantalon=(.105, .125, .125), gorro=(.30, .33, .31), bufanda=(.62, .57, .44), guante=(.30, .25, .17)),
    pasang=dict(formas={AM: .18, AV: .62, VM: .20, UM: .45, UV_: .55, 'head/head-square': .55, 'chin/chin-width-incr': .75, 'chin/chin-height-incr': .25, 'nose/nose-hump-incr': .45, 'nose/nose-scale-vert-incr': .20, 'eyebrows/eyebrows-trans-down': .35,
                            'eyebrows/eyebrows-trans-forward': .45, 'head/head-fat-decr': .45, **lados('eyes/%s-eye-bag-incr', .45), **lados('cheek/%s-cheek-volume-decr', .55), **HIMALAYA}, edad=1.55, gesto={},
                piel=dict(foto=foto('middleage'), tinte=(.60, .40, .285), sangre=.85, sombra=.34, relieve=.0018), vello=(.34, .0056, (.034, .028, .024)), iris=(.030, .016, .009),
                anorak=(.40, .105, .055), pantalon=(.150, .115, .085), gorro=(.50, .37, .17), bufanda=(.16, .30, .30), guante=(.26, .19, .12)),
    angnima=dict(formas={AM: .48, AV: .34, VM: .18, UM: .75, UV_: .25, 'head/head-round': .30, 'head/head-square': .35, 'chin/chin-width-incr': .60, 'mouth/mouth-scale-horiz-incr': .30, 'nose/nose-scale-vert-decr': .10, 'eyebrows/eyebrows-trans-down': .30,
                             'eyebrows/eyebrows-trans-forward': .40, 'head/head-fat-decr': .20, **HIMALAYA}, edad=1.10, gesto={},
                 piel=dict(foto=foto('middleage'), tinte=(.66, .45, .32), sangre=.95, sombra=.26, relieve=.0016), vello=(.20, .0044, (.026, .021, .018)), iris=(.030, .016, .009),
                 anorak=(.42, .29, .085), pantalon=(.110, .100, .095), gorro=(.33, .085, .060), bufanda=(.50, .46, .36), guante=(.24, .18, .11)),
    jochler=dict(formas={JM: .85, VM: .15, UM: .90, UV_: .10, 'head/head-rectangular': .35, 'chin/chin-width-incr': .4, **ALPES}, edad=.55, gesto={},
                 piel=dict(foto=foto('young'), tinte=(.94, .74, .62), sangre=1.0, sombra=.22, relieve=.0012), vello=(.55, .0065, (.085, .052, .030)), iris=(.09, .10, .10),
                 anorak=(.085, .200, .215), pantalon=(.180, .170, .140), gorro=(.60, .55, .42), bufanda=(.34, .10, .06), guante=(.28, .22, .15)))


class Persona:
    """un cuerpo en su sitio. sitio: dónde cae el origen del cuerpo; giro: hacia dónde mira (0, a cámara; + hacia nuestra derecha)"""

    def __init__(self, quien, sitio, giro):
        self.quien, self.c = quien, Cuerpo(QUIEN[quien]['formas'])
        self.c.nombre = quien
        self.R, self.t = rot(Y, giro), np.asarray(sitio, float)

    def mundo(self, P):
        return np.asarray(P, float) @ self.R.T + self.t

    def aqui(self, P):
        """del mundo a los ejes del cuerpo"""
        return (np.asarray(P, float) - self.t) @ self.R

    def dir(self, d):
        return np.asarray(d, float) @ self.R

    def tronco(self, cadera, inclina=0.0, ladea=0.0, tuerce=0.0, cabeza=(0, 0, 0), pelvis=0.0, dedos_=None):
        """de la cadera a la cabeza. inclina: hacia delante; ladea: hacia su izquierda; tuerce: hacia su izquierda. cabeza: (baja, gira, ladea)"""
        c = self.c
        p = {'root': [('g', X, pelvis)]}
        for b, k in (('spine05', .22), ('spine04', .22), ('spine03', .20), ('spine02', .18), ('spine01', .18)):
            p[b] = [('l', X, k * inclina), ('l', Z, -k * ladea), ('l', Y, k * tuerce)]
        for b, k in (('neck01', .22), ('neck02', .22), ('neck03', .22), ('head', .34)):
            p[b] = [('l', X, k * cabeza[0]), ('l', Y, k * cabeza[1]), ('l', Z, -k * cabeza[2])]
        p.update(dict(QUIEN[self.quien]['gesto']))
        self.rep = {l: mano(c, p, l, *(dedos_ or {}).get(l, ((14, 18, 12), (4, 4, 0, -4, -7), (2, 8, 6)))) for l in 'LR'}
        c.posa(p)
        hip = .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
        self.p, self.r = p, self.aqui(cadera) - hip
        c.posa(p, 1.0, self.r)
        return self

    def pierna(self, l, pie, rodilla, punta=None):
        self.p = piernas(self.c, self.p, self.r, {l: (self.aqui(pie), self.dir(rodilla))})
        if punta is not None:
            self.p[f'foot.{l}'] = [('a', self.dir(punta))]
            self.c.posa(self.p, 1.0, self.r)
        return self

    def brazo(self, l, muneca, codo, hacia=None, dorso=None):
        self.p = brazos(self.c, self.p, self.r, {l: (self.aqui(muneca), self.dir(codo))})
        if hacia is not None:
            self.p = orienta(self.c, self.p, self.r, l, self.dir(hacia), self.dir(dorso), self.rep[l])
        return self

    def donde(self, b, cola=False):
        return self.mundo(self.c.punto(b, cola))

    def cuerpo(self):
        return self.mundo(self.c.piel())


PIEL.update(alpes=((.62, .40, .30), (.70, .22, .16), (.30, .17, .13)), sherpa=((.44, .255, .165), (.50, .160, .105), (.20, .105, .070)), sherpa2=((.50, .295, .19), (.56, .185, .12), (.23, .12, .08)))
LANA = lambda n, col, **k: K.material(n, col, .93, **{**dict(brillo=.10, relieve=((520, .0010), (60, .0024)), tinte=.18, pelusa=.30), **k})
LONA = lambda n, col, **k: K.material(n, col, .80, **{**dict(brillo=.18, relieve=((700, .0005), (55, .0035)), tinte=.18), **k})


def lleva_a(g, antes):
    """lo recién vestido, a su sitio del mundo"""
    import mathutils
    B = lambda M: np.array([[M[0, 0], -M[0, 2], M[0, 1]], [-M[2, 0], M[2, 2], -M[2, 1]], [M[1, 0], -M[1, 2], M[1, 1]]])          # de los ejes del cuerpo a los de Blender
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = B(g.R), bl(g.t[None])[0]
    M = mathutils.Matrix(M.tolist())
    for o in bpy.data.objects:
        if o not in antes and o.type not in ('CAMERA', 'LIGHT'):
            o.matrix_world = M @ o.matrix_world


def abrigo(g, nombre, tela_anorak=LONA, tela_pantalon=LANA, manos=True, capucha=False, bota=True, mira=None, baja=0.0, escarcha=0.0, piel_='sherpa', guantes=False, gaf=None, bufanda_=True, gorro_=True):
    """de la piel hacia fuera, con la ropa ya cosida en esta postura (ver asentada)"""
    antes = set(bpy.data.objects)
    c, q = g.c, QUIEN[g.quien]
    ta = f'{CA}{nombre}_%s.npz'
    rostro_h(c, g.quien, None if mira is None else g.aqui(mira), baja, escarcha)
    if manos and not guantes:
        piel(c, piel_, lambda V: np.abs(V[:, 0]) > np.abs(c.cab['wrist.L'][0]) - .085, frio=.35, sub=2)
    if gorro_:
        gorro3(c, g.quien, q['gorro'])
    if bufanda_:
        o = K.bufanda(c)
        o.data.materials.clear()
        o.data.materials.append(LANA('bufanda', q['bufanda'], relieve=((420, .0016), (70, .003)), pelusa=.4))
    if gaf is not None:
        gafas(c, gaf)
    cuello(c, ta % 'anorak', tela_anorak('cuello', q['anorak']))
    viste(ta % 'anorak', tela_anorak('anorak', q['anorak']), 2)
    viste(ta % 'pantalon', tela_pantalon('pantalon', q['pantalon']), 3, quita=lambda R: R[:, 1] > .105)
    if bota:
        K.bota(c, 'L'), K.bota(c, 'R')
    if guantes:
        guante_puesto(c, 'L', q['guante']), guante_puesto(c, 'R', q['guante'])
    lleva_a(g, antes)


def caras_cuerpo(c):
    return np.array([q for f in c.G['body'] for q in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))])


def gris(gente, cam, ruta=None, luz=(-.5, .7, .6)):
    """la postura en gris, al momento"""
    import raster as RA
    V, F, I, n = [], [], [], 0
    for k, g in enumerate(gente):
        v, f = g.cuerpo(), caras_cuerpo(g.c)
        V.append(v); F.append(f + n); I.append(np.full(len(f), k)); n += len(v)
    ca = RA.CamaraB(*cam)
    im = RA.gris(ca, np.vstack(V).astype(np.float32), np.vstack(F), luz, np.concatenate(I))
    im = np.clip(im, 0, 255).astype(np.uint8)
    if ruta:
        cv2.imwrite(ruta, im)
    return im
