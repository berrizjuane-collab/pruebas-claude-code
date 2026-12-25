"""porteador.py — un porteador balti y su carga: el cuerpo, el paso, la ropa y el peso.

El paso es de quien lleva mucho: corto, con las rodillas dobladas, la espalda echada adelante y la cabeza atrás para ver el suelo. La cadera
cae en cada apoyo y la carga llega un instante después. Dos pasos son un ciclo de 40 fotogramas que se cierra sobre sí mismo.

Ejes del cuerpo: x hacia su izquierda, y arriba, z hacia donde anda. La suela está en y = SUELO.
"""
import json
import os
import sys
import time

import ropa as HZ
from comun import *

AQUI = os.path.dirname(os.path.abspath(__file__))
CA = os.path.abspath(os.path.join(AQUI, '..', '..', 'cache')) + '/'
SA = os.path.abspath(os.path.join(AQUI, '..', '..', 'salida')) + '/'
SUELO = -.832
TC = 4 / 3                                                 # un ciclo: dos pasos, dos pulsos
JM, VM, AM, AV = (F_ + q for q in ('caucasian-male-young', 'caucasian-male-old', 'asian-male-young', 'asian-male-old'))
UM, UV_, UF_ = (F_ + q for q in ('universal-male-young-averagemuscle-averageweight', 'universal-male-old-averagemuscle-averageweight', 'universal-male-young-averagemuscle-minweight'))
f_ = lambda q: q + '_lightskinned_male_diffuse' + ('2' if q == 'young' else '') + '.png'
GESTO = lambda **k: gesto(**{**par('UpperLidClosed', .26), **par('LowerLidUp', .42), **par('CheekUp', .22), **k})


def rasgos(k, **mas):
    """el hueso: nariz alta y recia, pómulos marcados, cejas bajas"""
    r = {'nose/nose-greek-incr': .45, 'nose/nose-scale-depth-incr': .45, 'nose/nose-width2-decr': .20, 'nose/nose-hump-incr': .45, 'nose/nose-scale-vert-incr': .25, 'eyebrows/eyebrows-trans-down': .50, 'eyebrows/eyebrows-trans-forward': .45,
         **lados('eyes/%s-eye-push1-in', .30), **lados('eyes/%s-eye-push2-in', .30), **lados('eyes/%s-eye-epicanthus-out', .35), **lados('eyes/%s-eye-eyefold-down', .45), **lados('cheek/%s-cheek-bones-incr', .60), 'chin/chin-width-incr': .25}
    return {**{a: b * k for a, b in r.items()}, **mas}


# no son nadie en concreto: la web no da nombres para ellos y tampoco se les inventa
QUIEN['balti'] = dict(formas={JM: .30, VM: .36, AM: .16, AV: .18, UM: .45, UV_: .55, 'head/head-oval': .20, 'head/head-fat-decr': .50, **lados('cheek/%s-cheek-volume-decr', .45), **lados('eyes/%s-eye-bag-incr', .45), **rasgos(1.0)}, edad=1.25,
                      gesto=GESTO(JawDrop=.10, **par('InnerBrowUp', .20)), piel=dict(foto=f_('middleage'), tinte=(.70, .50, .38), sangre=.75, sombra=.40, relieve=.0014), vello=(.62, .0085, (.060, .050, .044)), iris=(.030, .018, .010),
                      kameez=(.40, .36, .30), shalwar=(.36, .33, .28), chaleco=(.115, .075, .050), gorro=(.46, .42, .36), panuelo=(.34, .105, .060))


def _otro(cara, edad, tinte, vello, kameez, shalwar, chaleco, gorro, panuelo, iris=(.030, .018, .010)):
    q = dict(QUIEN['balti'])
    q.update(formas={**QUIEN['balti']['formas'], **cara}, edad=edad, piel=dict(QUIEN['balti']['piel'], tinte=tinte), vello=vello, kameez=kameez, shalwar=shalwar, chaleco=chaleco, gorro=gorro, panuelo=panuelo, iris=iris)
    return q


QUIEN['balti2'] = _otro({'head/head-oval': .0, 'head/head-square': .35, 'chin/chin-height-incr': .4, 'nose/nose-hump-incr': .8}, 1.6, (.62, .46, .36), (.75, .016, (.34, .32, .30)), (.30, .32, .33), (.25, .26, .27), (.170, .105, .045), (.12, .11, .12), (.40, .34, .24))
QUIEN['balti3'] = _otro({'head/head-round': .45, 'head/head-oval': 0, 'nose/nose-hump-incr': 0, 'mouth/mouth-scale-horiz-incr': .3}, .7, (.74, .53, .40), (.20, .004, (.030, .024, .020)), (.44, .37, .27), (.20, .19, .19), (.260, .050, .036), (.055, .110, .300), (.075, .12, .30))
QUIEN['balti4'] = _otro({'head/head-triangular': .4, 'cheek/l-cheek-bones-incr': .9, 'cheek/r-cheek-bones-incr': .9}, 1.1, (.66, .48, .36), (.50, .007, (.045, .036, .030)), (.20, .255, .215), (.16, .19, .17), (.060, .066, .085), (.46, .19, .070), (.44, .40, .32))
QUIEN['balti5'] = _otro({'head/head-diamond': .5, 'nose/nose-scale-vert-incr': .6, 'forehead/forehead-scale-vert-incr': .3}, 1.3, (.70, .50, .39), (.65, .011, (.10, .085, .070)), (.42, .34, .23), (.38, .30, .21), (.095, .125, .190), (.52, .50, .46), (.30, .085, .045))
for _q in ('balti2', 'balti3', 'balti4', 'balti5'):
    QUIEN[_q]['formas'] = {k: v for k, v in QUIEN[_q]['formas'].items() if v}


# ---------------------------------------------------------------- el paso
def _tramos(x, *pts):
    """curva suave por los puntos (x, y)"""
    xs, ys = np.array(pts, float).T
    k = int(np.clip(np.searchsorted(xs, x, 'right') - 1, 0, len(xs) - 2))
    return ys[k] + (ys[k + 1] - ys[k]) * float(ss(xs[k], xs[k + 1], x))


class Paso:
    """anda en el sitio: el suelo es el que se va hacia atrás, a L metros por paso"""

    def __init__(self, quien, L=.44, lean=25, cara=-2, ancho=.085, hunde=.026, vence=.030, brazos_='cuerda', talla=1.0, baja=.952):
        self.quien, self.L, self.lean, self.cara, self.ancho, self.hunde, self.vence, self.brazos_, self.baja = quien, L, lean, cara, ancho, hunde, vence, brazos_, baja
        c = self.c = Cuerpo(QUIEN[quien]['formas'])
        c.nombre = quien
        self.Lp = np.linalg.norm(c.cab['lowerleg01.L'] - c.cab['upperleg01.L']) + np.linalg.norm(c.cab['foot.L'] - c.cab['lowerleg01.L'])
        self.ht = c.cab['foot.L'][1] - SUELO + .012                         # el tobillo sobre el suelo, con la suela
        self.reps, p = {}, {}
        for l in 'LR':
            self.reps[l] = mano(c, p, l, (74, 88, 50), abre=(4, 3, 0, -3, -6), pulgar=(34, 40, 34)) if brazos_ == 'cuerda' else mano(c, p, l, (22, 30, 18), abre=(3, 3, 0, -3, -5), pulgar=(8, 14, 10))
        self.puno = p
        self.vel = 2 * L / TC
        self.mira = 0.0

    def pie(self, f):
        """f: fase de esta pierna (0 = el talón toca). → (z del tobillo respecto a la cadera, y sobre el suelo, grados: + = talón arriba)"""
        s, L2 = .62, 2 * self.L
        z0 = .53 * L2 * s
        a, b = .050, .120                                                    # del tobillo al talón y a los dedos
        if f < s:
            z = z0 - L2 * f
            g = _tramos(f, (0, -15), (.09, 0), (.36, 0), (.62, 46))
        else:
            u = (f - s) / (1 - s)
            p0, p1, m = z0 - L2 * s, z0, -L2 * (1 - s)
            z = (2 * u ** 3 - 3 * u ** 2 + 1) * p0 + (u ** 3 - 2 * u ** 2 + u) * m + (3 * u ** 2 - 2 * u ** 3) * p1 + (u ** 3 - u ** 2) * m
            g = _tramos(f, (.62, 46), (.72, 40), (.90, -10), (1.0, -15))
        q, h = np.radians(g), self.ht
        if g >= 0:
            y, dz = h * np.cos(q) + b * np.sin(q), h * np.sin(q) - b * np.cos(q) + b
        else:
            y, dz = h * np.cos(q) - a * np.sin(q), h * np.sin(q) + a * np.cos(q) - a
        if f >= s:
            u = (f - s) / (1 - s)
            y += .050 * np.sin(np.pi * u) ** 1.3
        return z + dz, y, g

    def pose(self, t):
        c, f = self.c, (t / TC) % 1.0
        w = 2 * np.pi
        lat, dob = np.cos(w * (f - .30)), np.cos(2 * w * (f - .055))              # hacia qué pierna carga; +1 cuando la cadera está abajo
        le = self.lean + 1.6 * np.cos(2 * w * (f - .10))
        yaw, lista = -4.5 * np.cos(w * f), 3.2 * lat
        p = {'root': [('g', Z, lista), ('g', X, .42 * le), ('g', Y, yaw)]}
        for h, k in (('spine05', .12), ('spine04', .14), ('spine03', .13), ('spine02', .10), ('spine01', .09)):
            p[h] = [('l', X, k * le), ('l', Y, -yaw * .30), ('l', Z, -lista * .28)]
        cb = self.cara + 1.2 * np.cos(2 * w * (f - .16))
        for h, k in (('neck01', .22), ('neck02', .24), ('neck03', .22), ('head', .32)):
            p[h] = [('l', X, k * (cb - .98 * le)), ('l', Y, k * (self.mira - yaw * .5)), ('l', Z, k * lista * .3)]
        p.update(dict(QUIEN[self.quien]['gesto']))
        p.update(self.puno)
        c.posa(p)
        hip = .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
        r = np.array((self.vence * lat, SUELO + self.ht + self.Lp * self.baja - self.hunde * dob, 0.0)) - hip
        me = {}
        for l, sg, g in (('L', 1, f), ('R', -1, (f + .5) % 1.0)):
            z, y, th = self.pie(g)
            me[l] = (np.array((sg * self.ancho, SUELO + y, z)), np.array((sg * .13, .10, 1.0)))
            d = c.col[f'foot.{l}'] - c.cab[f'foot.{l}']
            p[f'foot.{l}'] = [('a', rot(X, th) @ (d + (sg * .010, 0, 0)))]
        pies = {l: p.pop(f'foot.{l}') for l in 'LR'}
        p = piernas(c, p, r, me)
        p.update(pies)
        c.posa(p, 1.0, r)
        if self.brazos_ == 'cuerda':
            p = self.cuerda(c, p, r)
        elif self.brazos_ == 'libres':
            p = self.libres(c, p, r, f)
        c.posa(p, 1.0, r)
        return p, r

    def libres(self, c, p, r, f):
        """los brazos van y vienen al revés que las piernas; la mano llega tarde"""
        w = 2 * np.pi
        me, ori = {}, {}
        for l, sg, g in (('L', 1, f), ('R', -1, f + .5)):
            a = -np.cos(w * (g - .04)) * .92 + .10                                  # +1: la mano delante. Con su talón en el suelo, la mano va atrás
            ho = c.punto(f'upperarm01.{l}')
            me[l] = (ho + np.array((sg * (.055 - .030 * max(a, 0)), -.455 + .045 * a * a, .045 + .20 * a)), np.array((sg * .55, -.25, -1.0)))
            b = -np.cos(w * (g - .10))
            ori[l] = (np.array((-sg * .10, -1.0, .22 + .30 * b)), np.array((sg * 1.0, .05, .25)))
        p = brazos(c, p, r, me)
        for l in 'LR':
            p = orienta(c, p, r, l, *ori[l], self.reps[l])
        return p

    def cuerda(self, c, p, r):
        """los puños en las cuerdas, a la altura del pecho; uno más alto que el otro"""
        R, T = c.Rg['spine02'], c.Tg['spine02'] + c.raiz
        me, ori = {}, {}
        for l, sg, y, x in (('L', 1, .425, .132), ('R', -1, .465, .124)):
            w = np.array((sg * (x + .052), y - .060, .165))                         # la muñeca
            me[l] = (w @ R.T + T, R @ np.array((sg * .42, -1.0, -.28)))
            ori[l] = (R @ np.array((-sg * .55, .80, .10)), R @ np.array((sg * .42, .10, 1.0)))
        p = brazos(c, p, r, me)
        for l in 'LR':
            p = orienta(c, p, r, l, *ori[l], self.reps[l])
        return p


# ---------------------------------------------------------------- la ropa: patrones sobre el cuerpo en reposo
def _brazo(c, W):
    return sum(W[:, c.ib[f'{b}.{l}']] for b in ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist') for l in 'LR')


def _malla(c, quita):
    F = [f for f in c.G['helper-tights'] if not any(quita[i] for i in f)]
    idx = np.unique([i for f in F for i in f])
    m = {int(a): k for k, a in enumerate(idx)}
    return c.V[idx].copy(), [[m[i] for i in f] for f in F], c.W[idx]


def patron(c, cual):
    """→ V, F, W, cosido (0..1: cuánto obedece cada punto al cuerpo)"""
    y, ax = c.V[:, 1], np.abs(c.V[:, 0])
    bra = _brazo(c, c.W) > .5
    if cual == 'cuerpo':                                                      # lo que hay debajo, para que la tela choque
        V, F, W = _malla(c, np.zeros(len(y), bool))
        V, F, W, _ = subdivide(V, F, W, np.zeros((len(V), 1)), 1)
        nn = normales(alisa(V, F, 6), F)
        return V + (.022 * ss(.16, .02, V[:, 1]) - .002)[:, None] * nn, F, W, None
    if cual == 'kameez':
        V, F, W = _malla(c, ((y < .03) & ~bra) | (y > .655))
        V, F, W = HZ.faldon(V, F, W, .035, 13, .036)
        # las aberturas de los lados: por debajo de la cadera, delantera y espalda van sueltas
        corte = [k for k, f in enumerate(F) if max(V[i, 1] for i in f) < -.02 and min(V[i, 0] for i in f) * max(V[i, 0] for i in f) > 0]
        borde = {s: max(F[k][j] and abs(V[F[k][j], 0]) for k in corte for j in range(len(F[k])) if V[F[k][j], 0] * s > 0) for s in (1, -1)}
        fuera = set()
        for y0 in sorted({round(max(V[i, 1] for i in F[k]), 3) for k in corte}):
            for s in (1, -1):
                q = [k for k in corte if abs(round(max(V[i, 1] for i in F[k]), 3) - y0) < 1e-6 and V[F[k][0], 0] * s > 0]
                if q:
                    fuera.add(max(q, key=lambda k: np.mean([abs(V[i, 0]) for i in F[k]])))
        F = [f for k, f in enumerate(F) if k not in fuera]
        V, F, W, _ = subdivide(V, F, W, np.zeros((len(V), 1)), 2)
        nn = normales(alisa(V, F, 6), F)
        bz = _brazo(c, W)
        mu = np.minimum(np.linalg.norm(V - c.cab['wrist.L'], axis=1), np.linalg.norm(V - c.cab['wrist.R'], axis=1))
        g = (.034 + .020 * ss(.20, .02, V[:, 1]) + .016 * ss(.0, -.35, V[:, 1])) * (1 - bz) + .036 * bz
        V = alisa(V, F, 5) + (g * np.clip(mu / .06, .45, 1))[:, None] * nn
        pin = np.maximum((mu < .030) * .9, (V[:, 1] > .635) * 1.0)
        pin = np.maximum(pin, .34 * ss(.05, .20, V[:, 1]) + .016)
        return V, F, W, pin
    if cual == 'shalwar':
        V, F, W = _malla(c, bra | (y > .17) | (y < -.735))
        V, F, W, _ = subdivide(V, F, W, np.zeros((len(V), 1)), 2)
        nn = normales(alisa(V, F, 6), F)
        g = .040 + .034 * np.exp(-((V[:, 1] + .33) / .20) ** 2)
        V = alisa(V, F, 5) + (g * np.clip((V[:, 1] + .745) / .09, .22, 1))[:, None] * nn
        pin = np.maximum(((V[:, 1] > .10) | (V[:, 1] < -.690)) * 1.0, .10)
        return V, F, W, pin
    if cual == 'chaleco':
        V, F, W = _malla(c, (y < .05) | (y > .635) | (ax > .178))
        V, F, W, _ = subdivide(V, F, W, np.zeros((len(V), 1)), 2)
        F = [f for f in F if not (all(abs(V[i, 0]) < .034 for i in f) and np.mean([V[i, 2] for i in f]) > .02)]                  # abierto por delante
        us = np.unique([i for f in F for i in f])
        m = np.full(len(V), -1)
        m[us] = np.arange(len(us))
        V, W, F = V[us], W[us], [[int(m[i]) for i in f] for f in F]
        nn = normales(alisa(V, F, 6), F)
        x, y_, z = V.T
        # abulta poco en los hombros y más abajo; y se arruga donde el cuerpo se dobla
        ar = .0045 * np.sin(38 * y_ + 7 * x + 2.2 * np.sin(9 * x + 3 * y_)) * ss(.42, .20, y_) + .0035 * np.sin(46 * x + 11 * y_ + 1.5 * np.sin(17 * y_))
        V = alisa(V, F, 7) + (.026 + .016 * ss(.56, .40, y_) + .016 * ss(.24, .06, y_) + ar)[:, None] * nn
        return alisa_borde(V, F), F, W, None


def cose_paso(ma, nombre, piezas=('shalwar', 'kameez'), ciclos=2.0, n=16, fps=24):
    """la ropa entra desde el cuerpo en reposo, se asienta y anda; se guarda el último ciclo, cerrado sobre sí mismo, en n estados"""
    c = ma.c
    cua = int(round(TC * fps))                                               # fotogramas de un ciclo
    ini, pausa = 26, 8
    fin = ini + pausa + int(round(ciclos * cua)) + 2
    p0, r0 = ma.pose(0.0)
    fase = lambda f: max(0.0, (f - ini - pausa) / fps)
    debajo = []
    for cual in piezas:
        t0 = time.time()
        V, F, W, pin = patron(c, cual)
        obs = [patron(c, 'cuerpo')[:3]] if not debajo else debajo
        def anima(V, W):
            P, T = [], []
            for s in np.linspace(0, 1, 9):
                c.posa(p0, s, r0)
                P.append(c.piel(V=V, W=W)); T.append(1 + s * (ini - 1))
            for f in range(ini + pausa, fin + 1):
                ma.pose(fase(f))
                P.append(c.piel(V=V, W=W)); T.append(f)
            return P, T
        PV = anima(V, W)
        PO = [anima(v, w) if w is not None else v for v, f, w in obs] if not debajo else None
        vacia()
        bpy.context.scene.render.fps = fps

        def claves_t(o, P, T):
            o.shape_key_add(name='0')
            sk = o.data.shape_keys
            for k, q in enumerate(P):
                kb = sk.key_blocks[0] if k == 0 else o.shape_key_add(name=str(k))
                kb.data.foreach_set('co', bl(q).astype(np.float32).ravel())
                kb.interpolation = 'KEY_LINEAR'
            sk.use_relative = False
            for kb, f in zip(sk.key_blocks, T):
                sk.eval_time = kb.frame
                sk.keyframe_insert('eval_time', frame=f)
            an = sk.animation_data.action
            try:
                cu = an.fcurves
            except AttributeError:
                cu = an.layers[0].strips[0].channelbags[0].fcurves
            for u in cu:
                for kp in u.keyframe_points:
                    kp.interpolation = 'LINEAR'
        o = nueva(cual, bl(PV[0][0]), F)
        claves_t(o, *PV)
        if not debajo:
            for k, (v, f, w) in enumerate(obs):
                b = nueva('cuerpo', bl(PO[k][0][0]), f)
                claves_t(b, *PO[k])
                b.modifiers.new('c', 'COLLISION')
                b.collision.thickness_outer, b.collision.cloth_friction = .004, 8
        else:                                                               # la prenda de abajo, ya simulada, es ahora el cuerpo
            for v, f, tt in obs:
                b = nueva('debajo', bl(v[0]), f)
                claves_t(b, v, tt)
                b.modifiers.new('c', 'COLLISION')
                b.collision.thickness_outer, b.collision.cloth_friction = .004, 8
        mat = dict(shalwar=dict(masa=.22, tenso=10, dobla=.12, crece=.05), kameez=dict(masa=.40, tenso=12, dobla=.22, crece=.03), chaleco=dict(masa=.42, tenso=18, dobla=.9, crece=.0))[cual]
        mo = tela(o, pin, **{**dict(calidad=6, choque=.004, propio=0, fin=fin), **mat})
        mo.settings.pin_stiffness = .55
        mo.settings.air_damping = 3.0
        sc = bpy.context.scene
        sc.frame_start, sc.frame_end = 1, fin
        S_ = []
        for f in range(1, fin + 1):
            sc.frame_set(f)
            if f >= 1:
                S_.append(resultado(o))
        S_ = np.array(S_, np.float32)
        # el último ciclo; la cola se funde con el ciclo anterior para que el final sea el principio
        a = fin - 2 - cua
        u = np.arange(n) / n * cua
        lee = lambda x: S_[int(np.floor(x)) - 1] * (1 - (x - np.floor(x))) + S_[int(np.floor(x))] * (x - np.floor(x))
        a = ini + pausa + int(round((ciclos - 1) * cua))
        E_ = []
        for x in u:
            w = float(ss(.55, 1.0, x / cua))
            E_.append(lee(a + x) * (1 - w) + lee(a + x - cua) * w)
        f0 = (fase(a) / TC) % 1.0
        np.savez(f'{CA}p_{nombre}_{cual}.npz', P=np.array(E_, np.float32), F=np.array(F), R=V, f0=f0)
        print('tela', nombre, cual, len(V), 'puntos ·', fin, 'fotogramas ·', f'{time.time() - t0:.0f} s', flush=True)
        # lo que choca con la prenda siguiente es esta, tal como ha quedado
        cb = np.stack([S_[..., 0], S_[..., 2], -S_[..., 1]], -1)
        pas = list(range(0, ini, 3)) + list(range(ini - 1, fin))
        if cual == 'shalwar':
            v, f, w = patron(c, 'cuerpo')[:3]
            q = anima(v, w)
            debajo = [(q[0], f, q[1]), ([cb[k] for k in pas], F, [k + 1 for k in pas])]
        else:
            debajo = [([cb[k] for k in pas], F, [k + 1 for k in pas])]


def prenda(nombre, cual, f):
    """la prenda en la fase f (0..1) → P (ejes del cuerpo), F, R"""
    d = np.load(f'{CA}p_{nombre}_{cual}.npz')
    n = len(d['P'])
    x = ((f - float(d['f0'])) % 1.0) * n
    i = int(np.floor(x)) % n
    u = x - np.floor(x)
    a, b, e, g = (d['P'][(i + k) % n] for k in (-1, 0, 1, 2))
    P = a * (-.5 * u ** 3 + u * u - .5 * u) + b * (1.5 * u ** 3 - 2.5 * u * u + 1) + e * (-1.5 * u ** 3 + 2 * u * u + .5 * u) + g * (.5 * u ** 3 - .5 * u * u)
    return np.stack([P[:, 0], P[:, 2], -P[:, 1]], -1), [list(map(int, q)) for q in d['F']], d['R']


LIGERO = dict(L=.56, lean=4, cara=1, ancho=.070, hunde=.022, vence=.024, brazos_='libres', baja=.972)


def esqueleto(ma, fases=8, az=(0, 90), W=300, H=560, ruta=None):
    """vista rápida en gris del cuerpo desnudo: para juzgar el paso"""
    sys.path.insert(0, os.path.join(AQUI, '..'))
    import raster as RA
    c = ma.c
    F = np.array([q for f in c.G['body'] for q in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))])
    fil = []
    for a in az:
        a = np.radians(a)
        o = np.array((np.sin(a) * 6, .25, np.cos(a) * 6))
        cam = RA.CamaraB(W, H, o, (0, .0, 0), 190)
        fi = []
        for k in range(fases):
            ma.pose(k / fases * TC)
            im = RA.gris(cam, c.piel().astype(np.float32), F, (np.sin(a) * .5 - .3, .7, np.cos(a) * .7 + .3))
            y = int(cam.pon(np.array((0, SUELO, 0)))[1])
            im[y:y + 2] = (60, 60, 200)
            fi.append(im)
        fil.append(np.hstack(fi))
    im = np.vstack(fil)
    if ruta:
        cv2.imwrite(ruta, im)
    return im


# ---------------------------------------------------------------- lo que lleva puesto
def remete(P, Q, FQ, hondo=.006, lejos=.055):
    """los puntos P que asoman por encima de la prenda Q vuelven debajo"""
    from scipy.spatial import cKDTree
    N = normales(Q, FQ)
    d, i = cKDTree(Q).query(P, k=4)
    w = 1 / (d + .003)
    w /= w.sum(1, keepdims=True)
    h = (((P[:, None] - Q[i]) * N[i]).sum(-1) * w).sum(1)
    n = (N[i] * w[..., None]).sum(1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    return P - n * (np.clip(h + hondo, 0, .08) * (d[:, 0] < lejos) * ss(lejos, .7 * lejos, d[:, 0]))[:, None]


_ZAP = {}


def zapato(c, l, m, media):
    """bota baja de cuero, sin crampón, y el calcetín de lana por encima del tobillo"""
    antes = set(bpy.data.objects)
    K.bota(c, l)
    for o in set(bpy.data.objects) - antes:
        if o.name.split('.')[0] in ('crampon', 'correa'):
            bpy.data.objects.remove(o)
        else:
            o.name = 'bota'
    sg = 1 if l == 'L' else -1
    ve = (c.V[:, 1] < -.52) & (c.V[:, 1] > -.79) & (c.V[:, 0] * sg > 0)
    i, F = recorta(c.V, [f for f in c.G['body'] if all(ve[j] for j in f)], np.zeros(len(c.V), bool))
    P = c.piel(i)
    y = c.V[i][:, 1]
    P = P + (.011 + .0035 * np.sin(y * 210) * ss(-.62, -.70, y) + .005 * ss(-.66, -.60, y))[:, None] * normales(P, F)
    o = nueva('calcetin', bl(P), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .003
    K.pon(o, media, 3, 1)


def cuerda_fija(P, m, radio, n, idx, vueltas=70, nombre='cuerda'):
    """cuerda de tres cabos con siempre los mismos puntos"""
    P = suaviza(np.asarray(P, float), 10)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    q = np.linspace(0, L[-1], n)
    P = np.stack([np.interp(q, L, P[:, i]) for i in range(3)], 1)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    u, U_ = np.cross(T[0], (.3, .2, .9)), []
    for t in T:
        u = u - t * (u @ t)
        u /= np.linalg.norm(u)
        U_.append(u)
    U_ = np.array(U_)
    W_ = np.cross(T, U_)
    par = []
    for k in range(3):
        a = q / L[-1] * vueltas + k * 2.094
        par.append(K.tubo(P + radio * .50 * (np.cos(a)[:, None] * U_ + np.sin(a)[:, None] * W_), radio * .62, 7))
    V, F = K.une(par)
    return K.pon(nueva(nombre, bl(V), F), m, idx)


import cara as CR_

CR_.BLANCO = (.27, .215, .19)                                # quien vive entre nieve y viento no tiene el ojo blanco
PIEL['balti'] = ((.300, .165, .098), (.36, .115, .075), (.13, .062, .042))


def bulto(ma, t, cima=(0.0, 1.680, -.600), lag=.045, echa=8.0):
    """dónde está la carga en el instante t: sigue a la espalda, llega un poco tarde y se bambolea → (giro, sitio de la cima)"""
    w, f = 2 * np.pi, ((t - lag) / TC) % 1.0
    lat, dob = np.cos(w * (f - .30)), np.cos(2 * w * (f - .055))
    g = rot(Z, 2.9 * lat) @ rot(X, echa + 1.1 * np.cos(2 * w * (f - .13))) @ rot(Y, 2.6 * np.cos(w * f))
    pie = np.array((ma.vence * lat, -ma.hunde * 1.25 * dob, .004 * np.cos(2 * w * (f - .2))))
    eje = np.array((0, cima[1] - 1.45, cima[2] + .06))                                   # gira alrededor de los riñones
    return g, eje + g @ (np.array(cima) - eje) + pie


LLEVA = dict(monte={}, bidon=dict(cima=(0, 1.678, -.225), echa=21), fardo=dict(cima=(0, 1.672, -.222), echa=22), caja=dict(cima=(0, 1.690, -.232), echa=20), doble=dict(cima=(0, 1.700, -.225), echa=21))


def bandolera(c, Vv, Ff, m, vueltas=4, encima=None):
    """la cuerda de la carga, recogida: unas vueltas del hombro izquierdo a la cadera derecha, por encima de la ropa"""
    R, T = c.Rg['spine03'], c.Tg['spine03'] + c.raiz
    r = np.random.default_rng(8)
    for k in range(vueltas):
        a = np.linspace(0, 2 * np.pi, 41)[:-1]
        d = (k - 1.5) * .021
        # una elipse inclinada: pasa por el hombro izquierdo y por la cadera derecha
        x, y = .020 + .150 * np.sin(a) + d * .55, .350 + .265 * np.sin(a) * 1.0 + d * .55 * -1 + .012 * np.sin(2 * a + k)
        z = -.012 + (.165 + .010 * np.sin(3 * a + 2 * k)) * np.cos(a)
        P = np.stack([x, y, z], -1) @ R.T + T
        P = np.vstack([P, P[:1]])
        for _ in range(3):
            P = pega(c, Vv, Ff, None, P, .010 + .0085 * (k % 2) + .003 * r.random(), 3)
            P[1:-1] = .5 * P[1:-1] + .25 * (P[:-2] + P[2:])
            P[0] = P[-1] = .5 * P[0] + .25 * (P[1] + P[-2])
        if encima is not None:                                                 # y que ninguna vuelta se hunda en el chaleco
            for g in (.0165 + .005 * (k % 2), .0150 + .005 * (k % 2)):
                P = pega(c, *encima, None, P, g, 3)
                P[1:-1] = .7 * P[1:-1] + .15 * (P[:-2] + P[2:])
        cuerda_fija(P, m, .0098, 260, 5, 150, 'bandolera')


def viste_paso(ma, nombre, t, mira=None, baja=.0, carga_=True, tirantes=True, lleva='monte', banda=False):
    """la persona entera en el instante t, con su carga"""
    c, q = ma.c, QUIEN[ma.quien]
    f = (t / TC) % 1.0
    ma.pose(t)
    rostro_h(c, ma.quien, mira, baja)
    zona = lambda V: np.abs(V[:, 0]) > np.abs(c.cab['wrist.L'][0]) - .075
    piel(c, 'balti', zona, frio=.25, sub=2)
    gorro3(c, ma.quien, q['gorro'])
    o = K.bufanda(c)
    o.data.materials.clear()
    o.data.materials.append(K.material('bufanda', q['panuelo'], .95, brillo=.1, relieve=((420, .0016), (70, .003)), tinte=.25, pelusa=.4))
    lana = lambda n, col, **k: K.material(n, col, .92, **{**dict(brillo=.10, relieve=((620, .0008), (60, .0022)), tinte=.16, pelusa=.25), **k})
    Vc, Fc, Wc, _ = patron(c, 'chaleco')
    Pc = c.piel(V=Vc, W=Wc)
    for cual, idx in (('shalwar', 3), ('kameez', 2)):
        P, F, R = prenda(nombre, cual, f)
        P = alisa(P, F, 3, .5)
        if cual == 'kameez':
            k = (np.abs(R[:, 0]) < .21) & (R[:, 1] > .0) & (R[:, 1] < .66)
            P[k] = remete(P[k], Pc, Fc)
            tapa = (np.abs(R[:, 0]) < .135) & (R[:, 1] > .13) & (R[:, 1] < .58) & ~((R[:, 2] > .02) & (np.abs(R[:, 0]) < .065))
            tapa |= (R[:, 1] > .598) & (np.abs(R[:, 0]) < .115)
            F = [g for g in F if not all(tapa[i] for i in g)]
            ka = (P, F)
        P = alisa_borde(P, F)
        o = nueva(cual, bl(P), F)
        o.modifiers.new('g', 'SOLIDIFY').thickness = .0025
        K.pon(o, lana(cual, q[cual]), idx, 1)
    o = nueva('chaleco', bl(Pc), Fc)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .007
    K.pon(o, lana('chaleco', q['chaleco'], relieve=((300, .0016), (80, .003)), pelusa=.35), 4, 1)
    cue, med = K.material('media', (.30, .27, .23), .95, brillo=.08, relieve=((500, .0014),), pelusa=.4), K.material('media', (.27, .25, .23), .95, brillo=.08, relieve=((500, .0014),), pelusa=.4)
    for l in 'LR':
        zapato(c, l, cue, med)
    if banda:
        Vv, Ff = K.une([(Pc, Fc), (ka[0], ka[1])])
        bandolera(c, Vv, Ff, K.material('canamo', (.60, .50, .34), .88, brillo=.14, relieve=((700, .0007),), tinte=.18), encima=(Pc, Fc))
    if tirantes:
        canamo = K.material('canamo', (.60, .50, .34), .88, brillo=.14, relieve=((700, .0007),), tinte=.18)
        TT = bulto(ma, t, **LLEVA[lleva])
        Rs, Ts = c.Rg['spine02'], c.Tg['spine02'] + c.raiz
        Vv, Ff = K.une([(Pc, Fc), (ka[0], ka[1])])
        for l, sg in (('L', 1), ('R', -1)):
            pun = np.mean([c.punto(f'finger{k}-2.{l}') for k in (2, 3, 4, 5)] + [c.punto(f'finger{k}-3.{l}', True) for k in (2, 3, 4, 5)] + [c.punto(f'finger{k}-1.{l}') for k in (2, 3, 4, 5)] * 1, 0)
            loc = lambda *p: Rs @ np.array(p) + Ts
            pu = (pun - Ts) @ Rs                                                    # el puño, visto desde la espalda
            import carga as CG
            import enseres as EN
            q1, q2 = [np.array((sg * a_[0], *a_[1:])) + (0, 0, .016) for a_ in EN.ANCLA[lleva]] if lleva != 'monte' else (CG.cara_lona(sg * .165, CG.CUERDAS[0] + .012) + (0, 0, .016), CG.cara_lona(sg * .250, CG.CUERDAS[1] + .012) + (0, 0, .016))
            arr, aba = TT[1] + TT[0] @ q1, TT[1] + TT[0] @ q2
            P = [arr, loc(sg * .122, .652, -.075), loc(sg * .118, .668, .005), loc(sg * .121, .625, .080), loc(*(pu * .45 + np.array((sg * .124, .565, .125)) * .55)), loc(*pu), loc(*(pu * .5 + np.array((sg * .170, .285, .140)) * .5)), loc(sg * .188, .270, .085), loc(sg * .196, .240, -.03), aba]
            P = suaviza(np.array(P), 9)
            lib = np.linalg.norm(P - pun, axis=1) > .055
            for _ in range(4):
                P2 = pega(c, Vv, Ff, None, P, .013, 3)
                P[lib] = P2[lib]
                P[2:-2] = .5 * P[2:-2] + .25 * (P[1:-3] + P[3:-1])
            cuerda_fija(P, canamo, .0125, 150, 5, 78, 'tirante')
            for q in (arr, aba):                                                    # y un nudo donde muerde la cuerda del bulto
                a = np.linspace(0, 2 * np.pi, 30)
                nu = np.stack([np.sin(a) + 2 * np.sin(2 * a), np.cos(a) - 2 * np.cos(2 * a), -1.1 * np.sin(3 * a)], 1) * .0115
                cuerda_fija(q + nu @ TT[0].T, canamo, .0105, 90, 5, 26, 'nudo')
    if carga_:
        import enseres as EN
        EN.monta(lleva, bulto(ma, t, **LLEVA[lleva]))


def luces(sol_=(.80, -.52, -.36), fuerza=3.7, color=(1.0, .88, .72), cielo=(.30, .44, .80), kc=.55):
    sol(sol_, fuerza, color, 1.2)
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = (*cielo, 1), kc


def exporta(ruta, cam):
    """todos los objetos menos el pelo, ya evaluados: triángulos del mundo y a qué pieza pertenece cada uno"""
    dg = bpy.context.evaluated_depsgraph_get()
    Vs, Fs, Is, noms, k = [], [], [], [], 0
    for o in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        if o.type != 'MESH' or not o.visible_camera or o.name.split('.')[0] in ('barba', 'cejas', 'sienes', 'escarcha', 'suelo', 'melena', 'pestañas'):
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
        noms.append((o.name, int(o.pass_index), len(V)))
        k += len(V)
        e.to_mesh_clear()
    np.savez(ruta, V=np.concatenate(Vs), F=np.concatenate(Fs), I=np.concatenate(Is), noms=json.dumps(noms), cam=json.dumps(cam))


def solo(que):
    """lo que no se pinta en esta toma sigue ahí, echando su sombra y su reflejo, pero la cámara no lo ve. que: 'todo', 'gente' o 'carga'"""
    for o in bpy.context.scene.objects:
        if que != 'todo' and o.type not in ('LIGHT', 'CAMERA'):                    # el pelo no es malla, pero también es gente
            o.visible_camera = (o.type == 'MESH' and o.pass_index >= 10) == (que == 'carga')


def toma(ma, nombre, ruta, t, cam, muestras=24, luz={}, que='todo', otras=(), **k):
    """un instante, desde una cámara: malla (.npz) y color (.exr). otras: [(ruta, luz)], lo mismo a otra hora del día"""
    t0 = time.time()
    vacia()
    viste_paso(ma, nombre, t, **k)
    camara(cam['ojo'], cam['mira'], cam['lente'], cam['W'], cam['H'], cam.get('corr', (0, 0)))
    t1 = time.time()
    for ruta, luz in [(ruta, luz), *otras]:
        for o in [o for o in bpy.data.objects if o.type == 'LIGHT']:
            bpy.data.objects.remove(o)
        luces(**luz)
        for q in ([que] if isinstance(que, str) else que):
            solo(q)
            r = ruta if isinstance(que, str) else ruta + '_' + q
            exporta(r + '.npz', cam)
            if muestras:
                pases(r + '.exr', muestras)
    print(os.path.basename(ruta), f'montar {t1 - t0:.0f} s · pintar {time.time() - t1:.0f} s', flush=True)


def telas_gris(ma, nombre, piezas, fases=8, az=(20, 90), W=420, H=760, ruta=None, lente=150):
    sys.path.insert(0, os.path.join(AQUI, '..'))
    import raster as RA
    c, fil = ma.c, []
    for a in az:
        a = np.radians(a)
        cam = RA.CamaraB(W, H, (np.sin(a) * 6, .25, np.cos(a) * 6), (0, .0, 0), lente)
        fi = []
        for k in range(fases):
            f = k / fases
            ma.pose(f * TC)
            Vs, Fs, Is, n = [c.piel()], [np.array([q for f_ in c.G['body'] for q in ((f_[0], f_[1], f_[2]), (f_[0], f_[2], f_[3]))])], [], len(c.V)
            Is.append(np.zeros(len(Fs[0]), int))
            for j, q in enumerate(piezas):
                P, F, R = prenda(nombre, q, f)
                T = np.array([t for g in F for t in ([(g[0], g[1], g[2]), (g[0], g[2], g[3])] if len(g) == 4 else [tuple(g)])])
                Vs.append(P); Fs.append(T + n); Is.append(np.full(len(T), j + 1)); n += len(P)
            im = RA.gris(cam, np.concatenate(Vs).astype(np.float32), np.concatenate(Fs), (np.sin(a) * .5 - .5, .7, np.cos(a) * .7 + .3), np.concatenate(Is))
            fi.append(im)
        fil.append(np.hstack(fi))
    im = np.vstack(fil)
    if ruta:
        cv2.imwrite(ruta, np.clip(im, 0, 255).astype(np.uint8))
    return im


if __name__ == '__main__':
    S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'salida', '')                      # las pruebas
    ma = Paso('balti')
    if sys.argv[1] == 'ligero':
        ma = Paso(sys.argv[3] if len(sys.argv) > 3 else 'balti', **LIGERO)
        if sys.argv[2] == 'huesos':
            esqueleto(ma, az=(20, 90), ruta=S + 'p.jpg')
        elif sys.argv[2] == 'cose':
            cose_paso(ma, 'ligero')
        else:
            import revela
            for f in (.0, .25):
                vacia()
                viste_paso(ma, 'ligero', f * TC, mira=(.1, 1.0, 3), carga_=False, tirantes=False, banda=True)
                camara((.75, .45, 4.2), (0, .02, 0), 50, 760, 1000)
                luces(sol_=(-.55, -.60, -.55), fuerza=4.6, color=(1.0, .92, .80), cielo=(.28, .42, .80), kc=.62)
                pases(S + 'li.exr', 14)
                C, I, Z_ = revela.lee(S + 'li.exr')
                a = np.clip(C[..., 3:4], 0, 1)
                cv2.imwrite(S + f'li_{f:.2f}.jpg', np.clip(revela.tono(np.where(a > .02, C[..., :3] / np.maximum(a, .02), 0)) * a + np.array((120, 140, 180)) * (1 - a), 0, 255)[..., ::-1].astype(np.uint8))
    elif sys.argv[1] == 'paso':
        esqueleto(ma, ruta=S + 'paso.jpg')
    elif sys.argv[1] == 'telas':
        cose_paso(ma, 'balti', *([tuple(sys.argv[2:])] if sys.argv[2:] else []))
    elif sys.argv[1] == 'prueba':
        import revela
        for nom, cam in (('c0', dict(ojo=(0, 1.30, 1.25), mira=(0, 1.30, -1), lente=28.6, W=960, H=540, corr=(0, .05))), ('c1', dict(ojo=(.10, .95, 2.0), mira=(0, .95, -1), lente=28.6, W=960, H=540, corr=(0, .02))), ('c2', dict(ojo=(.06, .92, 1.42), mira=(0, .95, -1), lente=28.6, W=960, H=540, corr=(0, .05))), ('cara', dict(ojo=(.12, .86, 2.05), mira=(0, .80, .20), lente=62, W=1080, H=1080)), ('frente', dict(ojo=(.10, .80, 2.75), mira=(0, .72, -.2), lente=50, W=960, H=1080)), ('perfil', dict(ojo=(5.2, .35, 1.5), mira=(0, .38, -.15), lente=66, W=960, H=1080))):
            if len(sys.argv) > 2 and sys.argv[2] != nom:
                continue
            toma(ma, 'balti', S + 'p_' + nom, .25 * TC, cam, 16)
            C, I, Z_ = revela.lee(S + 'p_' + nom + '.exr')
            a = np.clip(C[..., 3:4], 0, 1)
            cv2.imwrite(S + 'p_' + nom + '.jpg', (revela.tono(np.where(a > .02, C[..., :3] / np.maximum(a, .02), 0)) * a + np.array((58, 84, 150)) * (1 - a))[..., ::-1])
    elif sys.argv[1] == 'gris':
        telas_gris(ma, 'balti', ('shalwar', 'kameez'), fases=4, ruta=S + 'telas.jpg')
