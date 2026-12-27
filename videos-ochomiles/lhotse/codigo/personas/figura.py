"""figura.py — quién es cada cual y cómo se planta: una postura se da por sus apoyos (pies, manos, cadera, mirada) y el esqueleto la resuelve.

Son interpretaciones, no retratos: ni las caras ni los colores de la ropa salen de fotografías. La web dice quiénes fueron, qué hicieron y qué
día; no cómo iban vestidos.
Ejes: x = derecha del cuadro, y = arriba, z = hacia quien mira. rumbo: 0 = de frente, 90 = hacia la derecha, -90 = hacia la izquierda, 180 = de espaldas.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *

CA = os.path.abspath(os.environ.get('LHOTSE_CACHE', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'cache'))) + '/gente/'
os.makedirs(CA, exist_ok=True)
VER = os.environ.get('LHOTSE_VER', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'salida')) + '/'      # dónde caen los bocetos y las pruebas
os.makedirs(VER, exist_ok=True)
JM, VM, UM, UV_ = (F_ + q for q in ('caucasian-male-young', 'caucasian-male-old', 'universal-male-young-averagemuscle-averageweight', 'universal-male-old-averagemuscle-averageweight'))
JF, VF, UF, UFV = (F_ + q for q in ('caucasian-female-young', 'caucasian-female-old', 'universal-female-young-averagemuscle-averageweight', 'universal-female-old-averagemuscle-averageweight'))
FRIO = lambda **k: gesto(**{**par('UpperLidClosed', .34), **par('LowerLidUp', .55), **par('CheekUp', .30), **k})
s1 = lambda a, b, x: float(ss(a, b, x))
eje = lambda g: np.array((np.sin(np.radians(g)), 0, np.cos(np.radians(g))))
va = lambda v: np.asarray(v, float) / np.linalg.norm(v)


def rasgos(k, **mas):
    """el hueso de la cara: puente de la nariz alto, órbitas hondas y cejas bajas"""
    r = {'nose/nose-greek-incr': .55, 'nose/nose-scale-depth-incr': .35, 'nose/nose-width1-decr': .45, 'nose/nose-width2-decr': .35, 'nose/nose-width3-decr': .30, 'eyebrows/eyebrows-trans-down': .55, 'eyebrows/eyebrows-trans-forward': .55,
         **lados('eyes/%s-eye-push1-in', .35), **lados('eyes/%s-eye-push2-in', .35), **lados('eyes/%s-eye-epicanthus-out', .5), **lados('eyes/%s-eye-eyefold-down', .4), **lados('eyes/%s-eye-height2-incr', .3)}
    return {**{a: b * k for a, b in r.items()}, **mas}


class Figura:
    """una persona con sus posturas. estado(t) → apoyos; pose(t) → (giros de cada hueso, raíz)"""

    def __init__(self, quien, estado, dedos_=None):
        self.quien, self.estado = quien, estado
        self.c = c = Cuerpo(QUIEN[quien]['formas'])
        c.nombre = quien
        self.Lp = np.linalg.norm(c.cab['lowerleg01.L'] - c.cab['upperleg01.L']) + np.linalg.norm(c.cab['foot.L'] - c.cab['lowerleg01.L'])
        self.tob = c.cab['foot.L'][1] - c.V[:13380, 1].min() + .012                # del suelo al tobillo, con la suela
        self.reps, self.puno = {}, {}
        dd = dedos_ or {}
        for l in 'LR':
            self.reps[l] = mano(c, self.puno, l, **dd.get(l, dict(curva=(52, 62, 40), pulgar=(20, 24, 20))))

    def pose(self, t):
        """apoyos: cadera (x, y, z), rumbo, inclina, ladea; pecho=(dobla, gira, ladea); cabeza=(dobla, gira, ladea) o mira=(x, y, z);
        pies={l: (sitio de la suela, rumbo, cabeceo, rodilla hacia)}; manos={l: (muñeca, dedos hacia, dorso hacia, codo hacia)}"""
        c, e = self.c, self.estado(t)
        ru, inc, lad = e['rumbo'], e.get('inclina', 0), e.get('ladea', 0)
        d, lat = eje(ru), eje(ru + 90)
        p = {'root': [('g', X, inc), ('g', Z, lad), ('g', Y, ru)]}
        a, g, z = e.get('pecho', (0, 0, 0))
        for h, k in (('spine05', .16), ('spine04', .20), ('spine03', .24), ('spine02', .23), ('spine01', .17)):
            p[h] = [('l', Y, k * g), ('l', X, k * a), ('l', Z, k * z)]
        for l, sg in (('L', 1), ('R', -1)):                                       # los hombros también cuentan: suben, bajan y se adelantan
            su, ad = e.get('hombros', {}).get(l, (0, 0))
            p[f'clavicle.{l}'] = [('l', Z, su * sg), ('l', Y, -ad * sg)]
        a, g, z = e.get('cabeza', (0, 0, 0))
        cu = (('neck01', .20), ('neck02', .22), ('neck03', .23), ('head', .35))
        for h, k in cu:
            p[h] = [('l', Y, k * g), ('l', X, k * a), ('l', Z, k * z)]
        p.update(dict(e.get('gesto', QUIEN[self.quien].get('gesto', {}))))
        p.update({k: list(v) for k, v in self.puno.items()})
        c.posa(p)
        r = np.asarray(e['cadera'], float) - .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
        if e.get('mira') is not None:                                              # la cabeza busca un punto; el cuello pone lo que falta
            for _ in range(3):
                c.posa(p, 1.0, r)
                o = c.punto('head') + c.Rg['head'] @ np.array((0, .05, .10))
                q = va(np.asarray(e['mira'], float) - o)
                l_ = c.Rg['spine01'].T @ q
                gi, al = np.degrees(np.arctan2(l_[0], l_[2])), np.degrees(np.arctan2(l_[1], np.hypot(l_[0], l_[2])))
                gi, al = np.clip(gi, -72, 72), np.clip(al, -58, 50)
                f0 = c.Rg['spine01'].T @ (c.Rg['head'] @ Z)
                g0, a0 = np.degrees(np.arctan2(f0[0], f0[2])), np.degrees(np.arctan2(f0[1], np.hypot(f0[0], f0[2])))
                for h, k in cu:
                    y_, x_ = p[h][0][2] + k * (gi - g0), p[h][1][2] - k * (al - a0)
                    p[h] = [('l', Y, y_), ('l', X, x_), ('l', Z, k * z)]
        c.posa(p, 1.0, r)
        ab = {'L': 1, 'R': -1}
        me, suelas = {}, e.get('suelas', {})                                       # suelas={l: (hacia dónde apunta, normal)}: la bota, clavada a su tabla
        for l, (s, gp, cab, rod) in e['pies'].items():
            f = rot(eje(gp + 90), cab) @ eje(gp)                                   # cabeceo > 0: la punta baja
            n = rot(eje(gp + 90), cab) @ np.array((0, 1.0, 0))
            if l in suelas:
                f = va(suelas[l][0])
                n = va(np.asarray(suelas[l][1], float) - f * (np.asarray(suelas[l][1], float) @ f))
            me[l] = (np.asarray(s, float) + n * self.tob - f * .035, np.asarray(rod, float))
        p = piernas(c, p, r, me)
        for l, (s, gp, cab, rod) in e['pies'].items():
            f = rot(eje(gp + 90), cab) @ eje(gp)
            n = rot(eje(gp + 90), cab) @ np.array((0, 1.0, 0))
            p[f'foot.{l}'] = [('a', f - .42 * n + eje(gp + 90) * .06 * ab[l])]
        c.posa(p, 1.0, r)
        for l, (f, n) in suelas.items():
            f = va(f)
            n = va(np.asarray(n, float) - f * (np.asarray(n, float) @ f))
            M = np.stack([np.cross(n, f), n, f], 1) @ c.Rg[c.padre[f'foot.{l}']].T
            a = np.arccos(np.clip((np.trace(M) - 1) / 2, -1, 1))
            p[f'foot.{l}'] = [('g', va(np.array((M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]))), np.degrees(a))]
        c.posa(p, 1.0, r)
        ma = e.get('manos', {})
        p = brazos(c, p, r, {l: (m[0], m[3]) for l, m in ma.items()})
        for l, m in ma.items():
            p = orienta(c, p, r, l, m[1], m[2], self.reps[l])
        c.posa(p, 1.0, r)
        self.estira = {l: (np.linalg.norm(c.punto(f'wrist.{l}') - m[0]), ) for l, m in ma.items()}
        return p, r


# ---------------------------------------------------------------- sacar la malla y el color
FUERA = ('barba', 'cejas', 'sienes', 'escarcha', 'suelo', 'melena', 'pestanas', 'pestañas', 'roca')


def exporta(ruta, cam, fuera=FUERA):
    """todos los objetos menos el pelo, ya evaluados: triángulos del mundo y a qué pieza pertenece cada uno"""
    import bpy
    dg = bpy.context.evaluated_depsgraph_get()
    Vs, Fs, Is, noms, k = [], [], [], [], 0
    for o in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        if o.type != 'MESH' or o.name.split('.')[0] in fuera:
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        V = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', V)
        T = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get('vertices', T)
        M = np.array(o.matrix_world)
        V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        Vs.append(V.astype(np.float32)); Fs.append(T.reshape(-1, 3) + k); Is.append(np.full(len(T) // 3, len(noms), np.int16))
        noms.append((o.name, int(o.pass_index), len(V), int(o.get('quien', 0))))
        k += len(V)
        e.to_mesh_clear()
    np.savez(ruta, V=np.concatenate(Vs), F=np.concatenate(Fs), I=np.concatenate(Is), noms=json.dumps(noms), cam=json.dumps(cam))
