"""montanero.py — alpinistas que caminan: un cuerpo con anatomía real, la ropa de su año y el paso lento de los ocho mil metros.

La ropa se cose sobre el cuerpo y se simula durante toda la marcha; de cada instante clave salen dos cosas: el color (Cycles) y la
malla, siempre con los mismos puntos. Con la malla, las pinceladas se pegan a la tela y caminan con ella (ver ../piel.py).

Son interpretaciones, no retratos: ni las caras ni los colores de la ropa salen de fotografías. La web dice quiénes fueron, qué hicieron y qué
día; no cómo iban vestidos.
"""
import json
import os
import sys
import time

import ropa as HZ
from comun import *

CA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'cache')) + '/'
SA = os.path.abspath(os.path.join(CA, '..', 'salida')) + '/'
JM, VM, UM, UV_ = (F_ + q for q in ('caucasian-male-young', 'caucasian-male-old', 'universal-male-young-averagemuscle-averageweight', 'universal-male-old-averagemuscle-averageweight'))
JF, VF, UF, UFV = (F_ + q for q in ('caucasian-female-young', 'caucasian-female-old', 'universal-female-young-averagemuscle-averageweight', 'universal-female-old-averagemuscle-averageweight'))
FRIO = lambda **k: gesto(**{**par('UpperLidClosed', .34), **par('LowerLidUp', .55), **par('CheekUp', .30), **k})
f_ = lambda q: q + '_lightskinned_male_diffuse' + ('2' if q == 'young' else '') + '.png'
g_ = lambda q: q + '_lightskinned_female_diffuse.png'

# el hueso de la cara: puente de la nariz alto, órbitas hondas y cejas bajas. Y el desgaste de la altura
def rasgos(k, **mas):
    r = {'nose/nose-greek-incr': .55, 'nose/nose-scale-depth-incr': .35, 'nose/nose-width1-decr': .45, 'nose/nose-width2-decr': .35, 'nose/nose-width3-decr': .30, 'eyebrows/eyebrows-trans-down': .55, 'eyebrows/eyebrows-trans-forward': .55,
         **lados('eyes/%s-eye-push1-in', .35), **lados('eyes/%s-eye-push2-in', .35), **lados('eyes/%s-eye-epicanthus-out', .5), **lados('eyes/%s-eye-eyefold-down', .4), **lados('eyes/%s-eye-height2-incr', .3)}
    return {**{a: b * k for a, b in r.items()}, **mas}


# quién es cada cual. ropa: 'algodon' (anorak de los cincuenta) o 'pluma'
QUIEN['kurt57'] = dict(formas={JM: .90, VM: .10, UM: 1.0, 'head/head-oval': .35, **lados('cheek/%s-cheek-bones-incr', .30)}, edad=.30,
                       gesto=FRIO(JawDrop=.06), piel=dict(foto=f_('young'), tinte=(.88, .70, .58), sangre=1.0, sombra=.35, relieve=.0011), vello=(.40, .0042, (.090, .055, .032)), iris=(.07, .06, .04),
                       ropa='algodon', anorak=(.44, .36, .22), pantalon=(.15, .15, .17), gorro=(.30, .055, .040), bufanda=(.34, .30, .24), guante=(.30, .19, .10))
QUIEN['buhl57'] = dict(formas={JM: .62, VM: .38, UM: .8, UV_: .2, 'head/head-fat-decr': .55, 'head/head-oval': .2, **lados('cheek/%s-cheek-volume-decr', .55), **lados('cheek/%s-cheek-bones-incr', .5)}, edad=.75,
                       gesto=FRIO(JawDrop=.14, **par('InnerBrowUp', .35)), piel=dict(foto=f_('middleage'), tinte=(.84, .66, .55), sangre=1.1, sombra=.45, relieve=.0014), vello=(.55, .0048, (.060, .038, .024)), iris=(.06, .05, .03),
                       ropa='algodon', anorak=(.105, .165, .235), pantalon=(.12, .10, .085), gorro=(.42, .40, .36), bufanda=(.36, .10, .05), guante=(.26, .17, .10))

QUIEN['kurt57']['formas'].update(rasgos(1.2))
QUIEN['buhl57']['formas'].update(rasgos(1.2, **lados('eyes/%s-eye-bag-incr', .5), **{'nose/nose-hump-incr': .30}))
QUIEN['kurt57'].update(vello=(.90, .0088, (.075, .046, .028)), edad=.55)
QUIEN['buhl57'].update(vello=(.75, .0068, (.055, .035, .022)), edad=1.15)


# ---------------------------------------------------------------- la marcha
s1 = lambda a, b, x: float(ss(a, b, x))


class Marcha:
    """una persona que sube (o baja) por una ladera. suelo(x, z) → altura. rumbo: 90 = hacia la derecha del cuadro, -90 = hacia la izquierda"""

    def __init__(self, quien, suelo, x0, z0, rumbo, L=.34, T=1.9, t0=0.0, lean=20, cabeza=0, apoyo='R', manos=2, ancho=.095, mira=None, talla=1.0):
        self.quien, self.suelo, self.x0, self.z0, self.rumbo = quien, suelo, x0, z0, rumbo
        self.L, self.T, self.t0, self.lean, self.cabeza, self.apoyo, self.manos, self.ancho = L, T, t0, lean, cabeza, apoyo, manos, ancho
        self.c = Cuerpo(QUIEN[quien]['formas'])
        self.c.nombre = quien
        c = self.c
        self.Lp = np.linalg.norm(c.cab['lowerleg01.L'] - c.cab['upperleg01.L']) + np.linalg.norm(c.cab['foot.L'] - c.cab['lowerleg01.L'])
        self.tob = c.cab['foot.L'][1] + .832 - .034                        # altura del tobillo; la suela se hunde un poco en la nieve
        self.tob_ = c.cab['foot.L'][1] + .832
        self.reps = {}
        p = {}
        self.reps['L'], self.reps['R'] = mano(c, p, 'L', (52, 62, 40), pulgar=(20, 24, 20)), mano(c, p, 'R', (52, 62, 40), pulgar=(20, 24, 20))
        self.puno = p

    def eje(self, g):
        a = np.radians(g)
        return np.array((np.sin(a), 0, np.cos(a)))

    def via(self, s):
        """a s metros de la salida: x, z, rumbo"""
        d = self.eje(self.rumbo)
        return self.x0 + d[0] * s, self.z0 + d[2] * s, self.rumbo

    def estado(self, t):
        """→ dict con pies, cadera, punta del piolet, inclinación. Se puede sobrescribir para posturas que no son andar"""
        n, f = divmod((t - self.t0) / self.T, 1.0)
        n = int(n)
        L = self.L
        u = s1(.10, .50, f)
        def en(s, l):
            x, z, g = self.via(s)
            return np.array((x, 0, z)) + self.eje(g + 90) * l
        gr = lambda s: self.via(s)[2]
        pies = {}
        quieto, vuela = ('L', 'R') if n % 2 == 0 else ('R', 'L')
        la = {'L': self.ancho, 'R': -self.ancho}
        q = en(n * L, la[quieto])
        pies[quieto] = (q + (0, self.suelo(q[0], q[2]), 0), 0.0, gr(n * L))
        q = en((n - 1 + 2 * u) * L, la[vuela])
        alza = np.sin(np.pi * u) * .105
        pies[vuela] = (q + (0, self.suelo(q[0], q[2]) + alza, 0), 26 * np.sin(np.pi * min(1, u * 1.6)) * (u < .62), gr((n - 1 + 2 * u) * L))
        s = (n - .20 + .22 * s1(.05, .45, f) + .98 * s1(.42, .96, f)) * L
        cad = en(s, .018 * np.sin(np.pi * (n + s1(.42, .96, f))) * (1 if n % 2 == 0 else -1))
        h0, h1 = pies[quieto][0][1], self.suelo(*(en((n + 1) * L, 0)[[0, 2]]))
        k = s1(.48, .98, f)
        cad[1] = h0 + (h1 - h0) * k + self.tob + self.Lp * (.945 - .045 * np.sin(np.pi * s1(.05, .95, f)))
        # el piolet se adelanta una vez cada dos pasos
        m = (n // 2) * 2
        g = (n - m) + f
        ade = s1(.0, .30, g)
        sp = (m - 2 + 2 * ade) * L + .50
        q = en(sp, (-1 if self.apoyo == 'R' else 1) * .25)
        pun = q + (0, self.suelo(q[0], q[2]) - .07 + .10 * np.sin(np.pi * ade), 0)
        res = np.sin(2 * np.pi * (t - self.t0) / self.T)
        return dict(pies=pies, cadera=cad, punta=pun, lean=self.lean + 5 * np.sin(np.pi * s1(.10, .85, f)), rumbo=gr(s), res=res)

    def pose(self, t):
        c, e = self.c, self.estado(t)
        d, lat = self.eje(e['rumbo']), self.eje(e['rumbo'] + 90)
        le, cb = e['lean'], e.get('cabeza', self.cabeza)
        p = {'root': [('g', X, .40 * le), ('g', Y, e['rumbo'])]}
        for h, k in (('spine05', .10), ('spine04', .12), ('spine03', .14), ('spine02', .14), ('spine01', .10)):
            p[h] = [('l', X, k * le + .8 * e['res'] * (h in ('spine02', 'spine01'))), ('l', Y, e.get('torso', 0) * .2)]
        for h, k in (('neck01', .2), ('neck02', .22), ('neck03', .23), ('head', .35)):
            p[h] = [('l', X, k * (cb - .55 * le)), ('l', Y, k * e.get('gira', 0)), ('l', Z, k * e.get('ladea', 0))]
        p.update(dict(QUIEN[self.quien]['gesto']))
        p.update(self.puno)
        c.posa(p)
        r = e['cadera'] - .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
        ab = {'L': 1, 'R': -1}
        p = piernas(c, p, r, {l: (e['pies'][l][0] + (0, self.tob, 0) + e['pies'][l][1] / 26 * .05 * (np.array((0, 1, 0)) - self.eje(e['pies'][l][2])), self.eje(e['pies'][l][2]) + (0, .25, 0) + self.eje(e['pies'][l][2] + 90) * .10 * ab[l]) for l in 'LR'})
        for l in 'LR':
            q, df = e['pies'][l][0], self.eje(e['pies'][l][2])
            ade = np.array((df[0] * .1, 0, df[2] * .1))
            pen = (self.suelo(*(q + ade)[[0, 2]]) - self.suelo(*(q - ade)[[0, 2]])) / .2
            v = rot(np.cross(df, (0, 1, 0)), -e['pies'][l][1]) @ np.array((df[0], pen, df[2]))
            p[f'foot.{l}'] = [('a', v / np.linalg.norm(v) + np.array((0, -.42, 0)) + self.eje(e['pies'][l][2] + 90) * .10 * ab[l])]
        c.posa(p, 1.0, r)
        p = self.coge(c, p, r, e, d, lat)
        c.posa(p, 1.0, r)
        return p, r

    def coge(self, c, p, r, e, d, lat):
        """manos: una en la cruz del piolet; la otra, encima (agotado) o en el muslo"""
        ab, le = {'L': 1, 'R': -1}, e['lean']
        a = self.apoyo
        b = 'L' if a == 'R' else 'R'
        ph = c.punto(f'upperarm01.{a}')
        hm = ph + d * (.20 + .10 * le / 30) - (0, .47, 0) + lat * .05 * ab[a]          # donde la mano descansa
        ej = hm - e['punta']
        lar = np.linalg.norm(ej)
        ej = ej / lar
        cruz = e['punta'] + ej * min(lar, .90)                                     # si sobra mango, está hundido en la nieve
        cabo = cruz - ej * .865
        self.piolet = (cabo, ej, d)
        me = {a: (cruz + ej * .035 - d * .075, -d * .6 - (0, .9, 0) + lat * .5 * ab[a])}
        if self.manos == 2:
            me[b] = (cruz + ej * .070 - d * .045 + lat * .012 * ab[b], -d * .4 - (0, .9, 0) + lat * .7 * ab[b])
        else:
            ro = c.punto(f'lowerleg01.{b}') * .42 + c.punto(f'upperleg01.{b}') * .58
            me[b] = (ro + (0, .125, 0) + lat * .055 * ab[b] - d * .02, -d * .8 - (0, .4, 0) + lat * .6 * ab[b])
        p = brazos(c, p, r, me)
        for l in 'LR':
            if l == a or self.manos == 2:
                p = orienta(c, p, r, l, d * .75 - ej * .55 - lat * .25 * ab[l], ej + d * .2, self.reps[l])
            else:
                p = orienta(c, p, r, l, d * .6 - (0, .75, 0), d * .5 + (0, .6, 0) + lat * .3 * ab[l], self.reps[l])
        return p


class DePie(Marcha):
    """alguien parado: respira, y apoya una mano en el piolet y la otra donde se le diga"""

    def __init__(self, quien, suelo, x, z, rumbo, lean=4, cabeza=0, gira=0, ladea=0, torso=0, apoyo='L', piolet=(.34, .10), hombro=None, ciclo=3.8, fase=0.0, alto=.975, altopun=.0):
        super().__init__(quien, suelo, x, z, rumbo, lean=lean, cabeza=cabeza, apoyo=apoyo, manos=1)
        self.g_, self.l_, self.to_, self.pi_, self.hombro, self.ciclo, self.fase, self.alto, self.ap = gira, ladea, torso, piolet, hombro, ciclo, fase, alto, altopun

    def estado(self, t):
        res = np.sin(2 * np.pi * (t / self.ciclo + self.fase))
        o, d, lat = np.array((self.x0, 0, self.z0)), self.eje(self.rumbo), self.eje(self.rumbo + 90)
        pies = {}
        for l, sg, ad in (('L', 1, .05), ('R', -1, -.05)):
            q = o + lat * .125 * sg + d * ad
            pies[l] = (q + (0, self.suelo(q[0], q[2]), 0), 0.0, self.rumbo + 14 * sg)
        cad = .5 * (pies['L'][0] + pies['R'][0])
        cad[1] = min(pies['L'][0][1], pies['R'][0][1]) + self.tob + self.Lp * self.alto + .004 * res
        pun = o + d * self.pi_[0] + lat * self.pi_[1] * (1 if self.apoyo == 'L' else -1)
        pun[1] = self.suelo(pun[0], pun[2]) - .06 + self.ap
        va = lambda q, s: q(t) if callable(q) else q
        return dict(pies=pies, cadera=cad, punta=pun, lean=va(self.lean, 0) + 1.1 * res, rumbo=self.rumbo, res=res * 1.2, cabeza=va(self.cabeza, 0) - .6 * res, gira=va(self.g_, 0), ladea=va(self.l_, 0), torso=self.to_)

    def coge(self, c, p, r, e, d, lat):
        if self.hombro is None:
            return super().coge(c, p, r, e, d, lat)
        otro, l = self.hombro                                              # la mano en el hombro del compañero
        p = super().coge(c, p, r, e, d, lat)
        sg = 1 if l == 'L' else -1
        otro.pose(self._t)
        k = 'L' if np.linalg.norm(otro.c.punto('upperarm01.L') - c.punto(f'upperarm01.{l}')) < np.linalg.norm(otro.c.punto('upperarm01.R') - c.punto(f'upperarm01.{l}')) else 'R'
        ho, cu = otro.c.punto(f'upperarm01.{k}'), otro.c.punto('neck01')
        q = ho * .66 + cu * .34
        ha = q - c.punto(f'upperarm01.{l}')
        ha = ha / np.linalg.norm(ha)
        p = brazos(c, p, r, {l: (q + (0, .088, 0) - ha * .075, (0, -.9, 0) + lat * .35 * sg - d * .5)})
        p = orienta(c, p, r, l, ha * .9 + (0, -.30, 0) + d * .25, np.array((0, 1.0, 0)) + d * .1, self.reps[l])
        return p

    def pose(self, t):
        self._t = t
        return super().pose(t)


# ---------------------------------------------------------------- la tela
def _patron(c, cual):
    """el patrón en reposo, con sus pesos: → {pieza: (V, F, W, pin)}"""
    guarda = {}
    orig = c.piel

    def espia(idx=slice(None), V=None, W=None):
        guarda['W'] = W
        return orig(idx, V, W)
    c.piel = espia
    out = {}
    try:
        for q in ('cuerpo', cual):
            m = HZ.corta(c, {}, (0, 0, 0), cual, [1.0]) if q == cual else None
            if m:
                out[q] = (m[q][0], m[q][1], guarda['W'], m[q][3])
        # el cuerpo de dentro: se corta como un pantalón o un anorak que no se queda la prenda
        m = HZ.corta(c, {}, (0, 0, 0), 'nada', [1.0])
        V, F = m['cuerpo'][0], m['cuerpo'][1]
        if cual == 'anorak':
            V = V + (.020 * K.ss(.20, .12, V[:, 1]))[:, None] * normales(V, F)
        out['cuerpo'] = (V, F, guarda['W'], None)
    finally:
        del c.piel                                                         # vuelve el método de la clase
    return out


def cose_marcha(ma, nombre, cual, t0, t1, paso, sosten=.16, asienta=34, fps=15.0, **mat):
    """simula la prenda desde el cuerpo en reposo hasta el primer instante, la deja asentarse y la lleva de paseo hasta t1. Guarda un estado cada `paso` s"""
    ini = time.time()
    c = ma.c
    pa = _patron(c, cual)
    nt = int(round((t1 - t0) / paso))
    sub = 4                                                               # posturas intermedias entre dos estados guardados
    cua = max(1, int(round(paso * fps)))
    p, r = ma.pose(t0)
    est = [(p, r, s) for s in np.linspace(0, 1, 9)]
    pos = {q: [] for q in pa}
    for p_, r_, s in est:
        c.posa(p_, s, r_)
        for q, (V, F, W, _) in pa.items():
            pos[q].append(c.piel(V=V, W=W))
    tiempos = [1 + 3.0 * k for k in range(9)]
    pausa = tiempos[-1] + 10
    for q in pos:
        pos[q].append(pos[q][-1])
    tiempos.append(pausa)
    guarda = [pausa]
    for k in range(1, nt * sub + 1):
        ma.pose(t0 + k * paso / sub)
        for q, (V, F, W, _) in pa.items():
            pos[q].append(c.piel(V=V, W=W))
        tiempos.append(pausa + k * cua / sub)
        if k % sub == 0:
            guarda.append(pausa + k // sub * cua)
    fin = int(np.ceil(tiempos[-1]))
    vacia()

    def claves_t(o, P):
        o.shape_key_add(name='0')
        sk = o.data.shape_keys
        for k, V in enumerate(P):
            kb = sk.key_blocks[0] if k == 0 else o.shape_key_add(name=str(k))
            kb.data.foreach_set('co', bl(V).astype(np.float32).ravel())
            kb.interpolation = 'KEY_LINEAR'
        sk.use_relative = False
        for kb, f in zip(sk.key_blocks, tiempos):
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
    V, F, W, pin = pa[cual]
    o = nueva(cual, bl(pos[cual][0]), F)
    claves_t(o, pos[cual])
    Vc, Fc, _, _ = pa['cuerpo']
    cu = nueva('cuerpo', bl(pos['cuerpo'][0]), Fc)
    claves_t(cu, pos['cuerpo'])
    cu.modifiers.new('c', 'COLLISION')
    cu.collision.thickness_outer, cu.collision.cloth_friction = 0.004, 10
    m = tela(o, np.maximum(pin, sosten), **{**dict(masa=.30, tenso=13, dobla=.35, crece=.02, calidad=5, choque=.005, propio=0, fin=fin), **mat})
    m.settings.pin_stiffness = .45
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, fin
    res = []
    for f in range(1, fin + 1):
        sc.frame_set(f)
        if f in guarda:
            res.append(resultado(o))
    np.savez(f'{CA}m_{nombre}_{cual}.npz', P=np.array(res, np.float32), F=np.array(F), R=V, t=t0 + paso * np.arange(len(res)), tob=ma.tob)
    print('tela', nombre, cual, len(V), 'puntos ·', fin, 'fotogramas ·', len(res), 'estados ·', f'{time.time() - ini:.0f} s', flush=True)


def asienta_tela(ma, nombre, cual, suelta=None, mira=False):
    """cada estado se compara con la caída media de la prenda en toda la escena, vista desde el propio cuerpo. Lo que la simulación dispara en
    un instante (un faldón que sale volando, una barriga que se hincha) vuelve casi a su sitio; el vaivén y los pliegues se quedan"""
    import shutil
    c, f = ma.c, f'{CA}m_{nombre}_{cual}'
    if not os.path.exists(f + '_crudo.npz'):
        shutil.copy(f + '.npz', f + '_crudo.npz')
    d = dict(np.load(f + '_crudo.npz'))
    V, F, W, _ = _patron(c, cual)[cual]
    assert V.shape == d['R'].shape
    P = np.stack([d['P'][..., 0], d['P'][..., 2], -d['P'][..., 1]], -1).astype(float)      # de Blender al cuerpo
    n, M, D = len(P), [], []
    for k in range(n):
        ma.pose(float(d['t'][k]))
        M.append(np.tensordot(W, np.stack([c.Rg[b] for b in c.orden]), (1, 0)))
        D.append(np.einsum('nji,nj->ni', M[-1], P[k] - c.piel(V=V, W=W)))
    D = np.array(D)
    e = np.array(sorted({tuple(sorted(p)) for q in F for p in zip(q, list(q[1:]) + [q[0]])}))
    gr = np.bincount(e.ravel(), minlength=len(V))[:, None]

    def reparte(x, it):
        for _ in range(it):
            y = np.zeros_like(x)
            np.add.at(y, e[:, 0], x[e[:, 1]])
            np.add.at(y, e[:, 1], x[e[:, 0]])
            x = .5 * x + .5 * y / gr
        return x
    a, b = suelta or ((.014, .040) if cual == 'anorak' else (.010, .030))
    todo = np.median(D, axis=0)
    if cual == 'anorak':                                                       # el bajo cae sobre las caderas: no hace de polisón
        todo = todo * (1 - .55 * ss(.17, .03, V[:, 1]) * (np.abs(V[:, 0]) < .26))[:, None]
    for k in range(n):
        m = .75 * todo + .25 * np.median(D[np.clip(np.arange(k - 2, k + 3), 0, n - 1)], axis=0)
        r = D[k] - m
        q = np.linalg.norm(r, axis=1, keepdims=True)
        g = np.where(q > a, a + (b - a) * (1 - np.exp(-(q - a) / (b - a))), q)
        mu = reparte(r * (g / np.maximum(q, 1e-9) - 1), 6)
        s_ = np.linalg.norm(mu, axis=1)
        if mira:
            print(cual, k, f'se salía {q.max() * 100:5.1f} cm · puntos corregidos más de 1 cm: {(s_ > .01).mean() * 100:4.1f} %')
        if s_.max() < 1e-4:
            continue
        p = P[k] + np.einsum('nij,nj->ni', M[k], mu)
        ma.pose(float(d['t'][k]))
        w = ss(.004, .012, s_)[:, None]
        p = p * (1 - w) + expulsa(c, p, .010) * w                             # sin que el cuerpo asome
        P[k] = p
    d['P'] = np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1).astype(np.float32)
    np.savez(f + '.npz', **d)


# ---------------------------------------------------------------- piezas rígidas que acompañan a un hueso
_MANO = {}
AJUSTE = dict(puno=1.0, polaina=1.0, calza=0.0)                                             # cuánto se ciñen el puño de la manopla y la boca de la polaina


def manopla(c, l, m, idx=4, largo=1.0):
    """manopla grande: se modela una vez con el puño cerrado y después sigue a la muñeca y al antebrazo"""
    k = (c.nombre, l)
    if k not in _MANO:
        import copy
        q = copy.copy(c)
        p = {}
        mano(q, p, l, (46, 52, 30), pulgar=(16, 18, 14))
        q.posa(p)
        sg = 1 if l == 'L' else -1
        ce = c.cab[f'wrist.{l}']
        e = c.cab[f'finger3-1.{l}'] - ce
        e = e / np.linalg.norm(e)
        va = ((c.V - ce) @ e > -.05) & (c.V[:, 0] * sg > .30)
        i, F = recorta(c.V, [f for f in c.G['body'] if all(va[j] for j in f)], np.zeros(len(c.V), bool))
        P = q.piel(i)
        P = P + .013 * normales(P, F)
        an = c.cab[f'finger5-1.{l}'] - c.cab[f'finger2-1.{l}']
        an = an - e * (an @ e)
        an /= np.linalg.norm(an)
        e3 = np.cross(e, an)
        a = np.linspace(0, 2 * np.pi, 33)[:-1]
        aro = []
        for z, rx, ry in ((.030, .046, .038), (-.004, .046, .040), (-.045 * largo, .054, .050), (-.105 * largo, .062, .058), (-.112 * largo, .063, .059), (-.112 * largo, .056, .052), (-.05, .046, .042), (.02, .034, .028)):
            if z < -.03:
                rx, ry = rx * AJUSTE['puno'], ry * AJUSTE['puno']
            aro.append(ce + e * z + np.outer(rx * np.cos(a) * (1 + .05 * np.sin(3 * a + z * 60)), an) + np.outer(ry * np.sin(a) * (1 + .06 * np.sin(2 * a + 1)), e3))
        V, F = K.une([(P, F), (np.concatenate(aro), [[i_ * 32 + j, i_ * 32 + (j + 1) % 32, (i_ + 1) * 32 + (j + 1) % 32, (i_ + 1) * 32 + j] for i_ in range(7) for j in range(32)])])
        o = nueva('tmp', V, F)
        o.modifiers.new('g', 'SOLIDIFY').thickness = .006
        o = K.remalla(o, .0052, 9)
        P, F = K.puntos(o), [list(f.vertices) for f in o.data.polygons]
        bpy.data.objects.remove(o)
        t = ss(.006, -.035, (P - ce) @ e)[:, None]
        _MANO[k] = (P, F, t)
    P, F, t = _MANO[k]
    qm = P @ c.Rg[f'wrist.{l}'].T + c.Tg[f'wrist.{l}'] + c.raiz
    qa = P @ c.Rg[f'lowerarm02.{l}'].T + c.Tg[f'lowerarm02.{l}'] + c.raiz
    return K.pon(nueva('manopla', bl(qm * (1 - t) + qa * t), F), m, idx)


_GUANTE = {}


def guante(c, l, m, idx=4):
    """guante recio de cinco dedos: se modela una vez sobre la mano en reposo y después lo mueven los huesos de los dedos"""
    k = (c.nombre, l)
    if k not in _GUANTE:
        from scipy.spatial import cKDTree
        sg = 1 if l == 'L' else -1
        ce = c.cab[f'wrist.{l}']
        e = c.cab[f'finger3-1.{l}'] - ce
        e = e / np.linalg.norm(e)
        va = ((c.V - ce) @ e > -.05) & (c.V[:, 0] * sg > .30)
        i, F = recorta(c.V, [f for f in c.G['body'] if all(va[j] for j in f)], np.zeros(len(c.V), bool))
        P = c.V[i].copy()
        P = P + .0062 * normales(P, F)
        an = c.cab[f'finger5-1.{l}'] - c.cab[f'finger2-1.{l}']
        an = an - e * (an @ e)
        an /= np.linalg.norm(an)
        e3 = np.cross(e, an)
        a = np.linspace(0, 2 * np.pi, 33)[:-1]
        aro = []
        for z, rx, ry in ((.018, .041, .030), (-.004, .038, .031), (-.026, .039, .034), (-.050, .049, .045), (-.105, .061, .057), (-.112, .063, .059), (-.112, .056, .052), (-.05, .042, .038), (.012, .030, .022)):
            aro.append(ce + e * z + np.outer(rx * np.cos(a) * (1 + .05 * np.sin(3 * a + z * 60)), an) + np.outer(ry * np.sin(a) * (1 + .06 * np.sin(2 * a + 1)), e3))
        n = len(aro)
        V, F = K.une([(P, F), (np.concatenate(aro), [[i_ * 32 + j, i_ * 32 + (j + 1) % 32, (i_ + 1) * 32 + (j + 1) % 32, (i_ + 1) * 32 + j] for i_ in range(n - 1) for j in range(32)])])
        o = nueva('tmp', V, F)
        o.modifiers.new('g', 'SOLIDIFY').thickness = .005
        o = K.remalla(o, .0034, 5)
        P, F = K.puntos(o), [list(f.vertices) for f in o.data.polygons]
        bpy.data.objects.remove(o)
        d, q = cKDTree(c.V[:13380]).query(P, k=5)
        w = 1 / (d + .004) ** 2
        W = (c.W[:13380][q] * (w / w.sum(1, keepdims=True))[..., None]).sum(1)
        _GUANTE[k] = (P, F, W)
    P, F, W = _GUANTE[k]
    return K.pon(nueva('guante', bl(c.piel(V=P, W=W)), F), m, idx, 1)


def expulsa(c, P, m=.008):
    """la tela que la simulación dejó dentro del cuerpo vuelve a salir"""
    from scipy.spatial import cKDTree
    B = c.piel(slice(0, 13380))
    N = normales(B, [f for f in c.G['body'] if max(f) < 13380])
    d, i = cKDTree(B).query(P, k=6)
    w = 1 / (d + .004)
    w /= w.sum(1, keepdims=True)
    s = (((P[:, None] - B[i]) * N[i]).sum(-1) * w).sum(1)
    n = (N[i] * w[..., None]).sum(1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    return P + n * (np.clip(m - s, 0, .09) * (d[:, 0] < .10))[:, None]


def perfil(P, a0, ej, h0, h1, nh=16, nf=48, q=.96):
    """radio de un cuerpo alrededor de un eje, por alturas y por ángulos"""
    from scipy.ndimage import gaussian_filter
    u = np.cross(ej, (0, 0, 1.0))
    u /= np.linalg.norm(u)
    v = np.cross(ej, u)
    w = P - a0
    h = w @ ej
    x, y = w @ u, w @ v
    r, f = np.hypot(x, y), np.arctan2(y, x)
    ih, jf = ((h - h0) / (h1 - h0) * (nh - 1)), ((f + np.pi) / (2 * np.pi) * nf)
    M = np.full((nh, nf), np.nan)
    for a in range(nh):
        for b in range(nf):
            k = (np.abs(ih - a) < .75) & (np.abs((jf - b + nf / 2) % nf - nf / 2) < 1.0)
            if k.sum() > 1:
                M[a, b] = np.quantile(r[k], q)
    ok = np.isfinite(M)
    G = gaussian_filter(np.where(ok, M, 0), (.8, 1.2), mode=('nearest', 'wrap')) / np.maximum(gaussian_filter(ok.astype(float), (.8, 1.2), mode=('nearest', 'wrap')), 1e-6)
    return G, (u, v, ih, jf, r, x, y, h)


def lee_perfil(G, ih, jf):
    nh, nf = G.shape
    a = np.clip(ih, 0, nh - 1.001)
    i, j = a.astype(int), np.floor(jf).astype(int)
    p, q = a - i, jf - j
    return (G[i, j % nf] * (1 - q) + G[i, (j + 1) % nf] * q) * (1 - p) + (G[i + 1, j % nf] * (1 - q) + G[i + 1, (j + 1) % nf] * q) * p


def cinne(c, P, R):
    """el arnés recoge el faldón: la tela no se separa de las caderas más de lo que deja la cinta"""
    k = np.nonzero((np.abs(R[:, 0]) < np.where(R[:, 1] < .10, .34, .22)) & (R[:, 1] < .24))[0]
    a0, a1 = .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R')), c.punto('spine03')
    ej = (a1 - a0) / np.linalg.norm(a1 - a0)
    B = c.piel(slice(0, 13380))[np.abs(c.V[:13380, 0]) < .235]
    G, _ = perfil(B, a0, ej, -.20, .30)
    _, (u, v, ih, jf, r, x, y, h) = perfil(P[k], a0, ej, -.20, .30, 2, 2)
    ih, jf = (h + .20) / .50 * 15, (np.arctan2(y, x) + np.pi) / (2 * np.pi) * 48
    yy = R[k, 1]
    hol = .012 + .030 * ss(.12, .055, yy) + .050 * ss(.135, .24, yy)
    tope = lee_perfil(G, ih, jf) + hol
    f = np.where(r > tope, (tope + (r - tope) * .12 * ss(.10, .24, yy)) / np.maximum(r, 1e-6), 1.0)
    P = P.copy()
    P[k] += (np.outer(x, u) + np.outer(y, v)) * (f - 1)[:, None]
    # y el pecho: la pluma abulta, pero no se infla como un globo
    k = np.nonzero((np.abs(R[:, 0]) < .20) & (R[:, 1] > .13))[0]
    a0, a1 = c.punto('spine03'), c.punto('neck01')
    ej = (a1 - a0) / np.linalg.norm(a1 - a0)
    B = c.piel(slice(0, 13380))[np.abs(c.V[:13380, 0]) < .20]
    G, _ = perfil(B, a0, ej, -.14, .42)
    _, (u, v, ih, jf, r, x, y, h) = perfil(P[k], a0, ej, -.14, .42, 2, 2)
    ih, jf = (h + .14) / .56 * 15, (np.arctan2(y, x) + np.pi) / (2 * np.pi) * 48
    tope = lee_perfil(G, ih, jf) + .040
    q = ss(-.10, .02, h) * ss(.36, .24, h)                                      # ni en la cintura ni en los hombros
    f = np.where(r > tope, (tope + (r - tope) * .22) / np.maximum(r, 1e-6), 1.0)
    f = 1 + (f - 1) * q
    P[k] += (np.outer(x, u) + np.outer(y, v)) * (f - 1)[:, None]
    return P


def cincho(P, a0, a1, h, ancho, m, aire=.004, nombre='arnes', n=56):
    """una cinta alrededor de un miembro, por encima de la tela"""
    ej = (a1 - a0) / np.linalg.norm(a1 - a0)
    G, (u, v, *_) = perfil(P, a0, ej, h - .05, h + .05, 7, 40, .92)
    f = np.linspace(-np.pi, np.pi, n + 1)[:-1]
    V = []
    for dh, dr in ((-.5, -.006), (-.5, 1.0), (.5, 1.0), (.5, -.006)):
        r = lee_perfil(G, np.full(n, 3 + dh * ancho / .10 * 6), (f + np.pi) / (2 * np.pi) * 40) + (aire + .006 if dr == 1.0 else dr)
        V.append(a0 + ej * (h + dh * ancho) + np.outer(r * np.cos(f), u) + np.outer(r * np.sin(f), v))
    V = np.concatenate(V)
    F = [[i * n + j, i * n + (j + 1) % n, ((i + 1) % 4) * n + (j + 1) % n, ((i + 1) % 4) * n + j] for i in range(4) for j in range(n)]
    return K.pon(nueva(nombre, bl(V), F), m, 6, 1)


def arnes(c, tela):
    """cinturón y perneras"""
    m = K.material('arnes', (.030, .034, .045), .8, brillo=.25, relieve=((260, .0012), (90, .001)), tinte=.2)
    Pa, _, Ra = tela['anorak']
    Pp, _, Rp = tela['pantalon']
    ce = .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
    ej = c.punto('spine03')
    h0 = np.median(((Pa - ce) @ ((ej - ce) / np.linalg.norm(ej - ce)))[(np.abs(Ra[:, 0]) < .2) & (np.abs(Ra[:, 1] - .125) < .012)])
    cincho(Pa[np.abs(Ra[:, 0]) < .22], ce, ej, h0, .046, m)
    for l, sg in (('L', 1), ('R', -1)):
        a0, a1 = c.punto(f'upperleg01.{l}'), c.punto(f'lowerleg01.{l}')
        cincho(Pp[(Rp[:, 0] * sg > .02) & (Rp[:, 1] < .02)], a0, a1, .175, .042, m, .002)


def viste_marcha(ma, nombre, t, mira=None, gaf=1.0, capucha=False, crampones=True, pies=True, arn=False, manos=None):
    """la persona entera en el instante t"""
    c, q = ma.c, QUIEN[ma.quien]
    pat = _patron(c, 'pantalon')['pantalon'] if q.get('pierna_llena') else None
    ma.pose(t)
    malla = rostro_h(c, ma.quien, mira)
    pluma = q['ropa'] == 'pluma'
    an = K.material('anorak', q['anorak'], .56 if pluma else .80, atributo='tono' if pluma else None, brillo=.26 if pluma else .20, relieve=((800, .0003), (38, .0016)) if pluma else ((700, .0005), (55, .0035)), tinte=.10 if pluma else .18)
    gorro3(c, ma.quien, q['gorro'])
    if capucha:
        casquete(c, K.material('capucha', q['anorak'], .45 if pluma else .8, brillo=.4 if pluma else .2, relieve=((60, .003),), tinte=.12), 2, baja=-.95, frente=1.42, holgura=.030 if pluma else .025, pliegue=.0035, seed=5, sub=2, grueso=.006,
                 bulto=lambda az, el: .016 * np.exp(-((el - .2) / .5) ** 2) * max(0, -np.cos(az)) + (.008 * abs(np.sin(el * 5.2)) ** .6 if pluma else 0))
    if q.get('mascara'):
        mascara(c, gaf, q['mascara'])
    elif gaf is not None:
        gafas(c, gaf)
    if q.get('bufanda') and not pluma:
        o = K.bufanda(c)
        o.data.materials.clear()
        o.data.materials.append(K.material('bufanda', q['bufanda'], .95, brillo=.1, relieve=((420, .0016), (70, .003)), tinte=.2, pelusa=.4))
    ult = {}
    for cual, idx in (('pantalon', 3), ('anorak', 2)):
        d = np.load(f'{CA}m_{nombre}_{cual}.npz')
        u = np.clip((t - d['t'][0]) / max(1e-6, d['t'][-1] - d['t'][0]) * (len(d['t']) - 1), 0, len(d['t']) - 1) if len(d['t']) > 1 else 0
        a = int(min(u, max(0, len(d['t']) - 2)))
        P = d['P'][a] if len(d['t']) == 1 else d['P'][a] * (1 - (u - a)) + d['P'][a + 1] * (u - a)
        F, R = d['F'].tolist(), d['R']
        P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], -1)                      # de Blender al cuerpo
        P = P + (0, ma.tob - (float(d['tob']) if 'tob' in d else ma.tob_), 0)
        if cual == 'pantalon' and q.get('pierna_llena'):                      # al andar deprisa la tela atraviesa el muslo: el patrón, llevado por el cuerpo, no
            V_, F_, W_, _ = pat
            P, F, R = c.piel(V=V_, W=W_), [list(f) for f in F_], V_
        if arn:
            P = expulsa(c, P, .008 if cual == 'anorak' else .024)                  # el pantalón de pluma tiene cuerpo
            if cual == 'anorak':
                P = cinne(c, P, R)
        P = alisa_borde(acolcha(0, P, F, R, c) if pluma else P, F)
        if cual == 'pantalon':
            falda = np.load(f'{CA}m_{nombre}_anorak.npz')['R'][:, 1].min()
            y = R[:, 1]
            F = [f for f in F if min(y[i] for i in f) > -.572 and max(y[i] for i in f) < falda + .15]
            for l, sg in (('L', 1), ('R', -1)):                            # la pernera se mete dentro de la polaina
                k = np.nonzero((R[:, 0] * sg > 0) & (y < -.40))[0]
                a0, a1 = c.punto(f'lowerleg01.{l}'), c.punto(f'foot.{l}')
                ej = (a1 - a0) / np.linalg.norm(a1 - a0)
                v = P[k] - a0
                h = v @ ej
                ra = v - np.outer(h, ej)
                r = np.linalg.norm(ra, axis=1)
                tope = .120 + (.047 + AJUSTE['calza'] - .120) * ss(-.42, -.515, y[k])
                piso = (.043 + AJUSTE['calza']) * ss(-.40, -.50, y[k]) * (AJUSTE['calza'] > 0)                # medias gordas debajo: la caña de la polaina no queda hueca
                P[k] = a0 + np.outer(h, ej) + ra * (np.clip(r, np.minimum(piso, tope), tope) / np.maximum(r, 1e-6))[:, None]
                b = k[y[k] < -.44]
                P[b] = expulsa(c, P[b], .006)
        else:
            fuera = np.zeros(len(P), bool)
            for l, sg in (('L', 1), ('R', -1)):                            # y la manga, dentro del puño de la manopla
                k = np.nonzero(R[:, 0] * sg > .27)[0]
                a0, a1 = c.punto(f'lowerarm01.{l}'), c.punto(f'wrist.{l}')
                L = np.linalg.norm(a1 - a0)
                ej = (a1 - a0) / L
                v = P[k] - a0
                h = v @ ej
                ra = v - np.outer(h, ej)
                r = np.linalg.norm(ra, axis=1)
                tope = .16 + (.036 - .16) * ss(L - .125, L - .085, h)
                P[k] = a0 + np.outer(h, ej) + ra * (np.minimum(r, tope) / np.maximum(r, 1e-6))[:, None]
                b0, b1 = c.cab[f'lowerarm01.{l}'], c.cab[f'wrist.{l}']             # se corta por el patrón, no por la postura: la malla ha de ser siempre la misma
                Lb = np.linalg.norm(b1 - b0)
                fuera[k[(R[k] - b0) @ ((b1 - b0) / Lb) > Lb - (.050 if manos else .005)]] = True
            F = [f for f in F if not any(fuera[i] for i in f)]
        o = nueva(cual, bl(P), F)
        if pluma:
            yy = np.where((np.abs(R[:, 0]) > .19) & (cual == 'anorak'), np.abs(R[:, 0]), R[:, 1]) / .062
            K.colorea(o, np.clip(np.tile(np.array(q[cual]), (len(P), 1)) * (.45 + .55 * ss(0, .42, np.abs(np.sin(np.pi * yy))))[:, None], 0, 1))
        o.modifiers.new('g', 'SOLIDIFY').thickness = .003
        m = an if cual == 'anorak' else (K.material(cual, q[cual], .56, atributo='tono', brillo=.26, relieve=((800, .0003), (38, .0016)), tinte=.1) if pluma else K.material(cual, q[cual], .9, brillo=.12, relieve=((600, .0008), (60, .003)), tinte=.2, pelusa=.3))
        K.pon(o, m, idx, 1)
        ult[cual] = (P, F, R)
    np.savez(f'{CA}_cuello_{ma.quien}_{os.getpid()}.npz', P=bl(ult['anorak'][0]), F=np.array(ult['anorak'][1]), R=ult['anorak'][2])
    cuello(c, f'{CA}_cuello_{ma.quien}_{os.getpid()}.npz', K.material('cuello', q['anorak'], .5 if pluma else .8, brillo=.3, relieve=((60, .003),), tinte=.14), ((.00, .000, .024), (.10, .016, .026)) if capucha else ((.02, .004, .022), (.20, .014, .026), (.38, .020, .024)))
    if arn:
        arnes(c, ult)
    g = K.material('guante', q['guante'], .65, brillo=.3, relieve=((130, .002), (45, .004)), tinte=.25)
    (manos or manopla)(c, 'L', g), (manos or manopla)(c, 'R', g)
    for l in 'LR' if pies else '':
        K.bota(c, l)
        # polaina: del empeine a media pierna
        polaina(c, l, K.material('polaina', q.get('polaina', (.30, .27, .20)), .85, brillo=.15, relieve=((300, .001), (40, .003)), tinte=.2))
    if ma.piolet is not None:
        K.piolet(*ma.piolet) if q['ropa'] == 'algodon' else piolet_moderno(*ma.piolet, col=q.get('piolet', (.10, .22, .42)))
    return malla


def mascara(c, sube=1.0, espejo=(.30, .10, .025)):
    """gafas de ventisca: un cristal curvo con su marco y su cinta. sube: 1 = sobre el gorro, 0 = en los ojos. Viene de videos-ochomiles/manaslu/"""
    R = rot(X, -30 * sube)
    P = lambda q: en_cabeza(c, np.asarray(q) @ R.T + (0, .072 * sube - .004 * (1 - sube), .010 * sube + .012 * (1 - sube)))
    a, v = np.radians(np.linspace(-66, 66, 45)), np.linspace(-1, 1, 13)
    A, V_ = np.meshgrid(a, v)
    al = .033 * (1 - .16 * (np.abs(A) / 1.15) ** 3) - .010 * np.exp(-(A / .16) ** 2) * (V_ < 0)
    r_ = 1 + .05 * (1 - V_ ** 2)
    Q = np.stack([.083 * np.sin(A) * r_, al * V_, -.052 + .092 * np.cos(A) * r_], -1)
    g = np.arange(A.size).reshape(A.shape)
    F = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4).tolist()
    K.pon(nueva('cristal', bl(P(Q.reshape(-1, 3))), F), K.material('espejo', espejo, .16, brillo=.8, metal=.6), 4, 1)
    bo = np.concatenate([Q[0], Q[:, -1], Q[-1][::-1], Q[:, 0][::-1]])
    V, F = K.tubo(P(np.vstack([bo, bo[:2]])), .0058, 10, False)
    K.pon(nueva('marco', bl(V), F), K.material('marco', (.035, .036, .042), .55, brillo=.35), 4, 1)
    az = np.linspace(1.10, 2 * np.pi - 1.10, 60)
    ba = (1 - sube) * .036
    go = np.array((0, .047 - ba, -.075)) + np.c_[.1015 * np.sin(az), (.020 * np.cos(az) + .012) * (.3 + .7 * sube), .122 * np.cos(az)]
    go = np.concatenate([go + (0, .013, 0), go - (0, .013, 0)])
    o = nueva('goma', bl(en_cabeza(c, go)), [[i, i + 1, 61 + i, 60 + i] for i in range(59)])
    o.modifiers.new('g', 'SOLIDIFY').thickness = .002
    K.pon(o, K.material('goma', (.05, .05, .06), .8, brillo=.1), 4)


def polaina(c, l, m):
    """lona del empeine a media pantorrilla; se arruga en el tobillo"""
    n, a = 40, np.arange(40) / 40 * 2 * np.pi
    pi = c.V[:13380]
    sg = 1 if l == 'L' else -1
    pi = pi[(pi[:, 1] < -.30) & (pi[:, 0] * sg > 0)]
    ys = np.linspace(-.775, -.52, 26)
    V = []
    for y in ys:
        q = pi[(np.abs(pi[:, 1] - np.clip(y, -.70, -.45)) < .042) & (pi[:, 2] < .10)]
        x0, x1, z0, z1 = q[:, 0].min(), q[:, 0].max(), q[:, 2].min(), q[:, 2].max()
        abre = 1 + .55 * ss(-.70, -.785, y)
        rx, rz = .5 * (x1 - x0) + .017, .5 * (z1 - z0) + .018
        ar = .0045 * np.sin(y * 150 + 1.7 * np.sin(2 * a)) * ss(-.60, -.70, y)
        ex = .009 * ss(-.62, -.57, y) * ss(-.52, -.55, y) + .012 * ss(-.62, -.68, y)                 # se ciñe arriba, con su cordón
        rx, rz = rx + ex, rz + ex
        ce_ = 1 - (1 - AJUSTE['polaina']) * ss(-.66, -.54, y)
        rx, rz = rx * ce_, rz * ce_
        V.append(np.c_[.5 * (x0 + x1) + (rx + ar) * np.cos(a), np.full(n, y), .5 * (z0 + z1) + (rz * np.where(np.sin(a) > 0, abre, 1.0) + ar) * np.sin(a)])
    V = np.concatenate(V)
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(25) for j in range(n)]
    t = ss(-.735, -.66, V[:, 1])[:, None]
    f = lambda b: V @ c.Rg[b].T + c.Tg[b] + c.raiz
    o = nueva('polaina', bl(f(f'foot.{l}') * (1 - t) + f(f'lowerleg02.{l}') * t), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .003
    return K.pon(o, m, 3, 1)


def piolet_moderno(pie, eje, frente, col=(.10, .22, .42), largo=.70):
    e = np.asarray(eje, float) / np.linalg.norm(eje)
    f = np.asarray(frente, float) - e * (np.asarray(frente, float) @ e)
    f /= np.linalg.norm(f)
    top = np.asarray(pie, float) + e * .865
    pie = top - e * largo
    ld = np.cross(e, f)
    ma_ = K.caja(pie + e * largo * .5, (.013, largo, .024), np.stack([ld, e, f], 1))
    K.pon(nueva('mango', bl(ma_[0]), ma_[1]), K.material('mango', col, .4, metal=.4, brillo=.5), 5)
    t = np.linspace(0, 1, 16)[:, None]
    par = [K.tubo(top + f * .175 * t - e * .055 * t ** 2.2, np.linspace(.010, .0025, 16), 8), K.tubo(top - f * .105 * t - e * .014 * t ** 2, np.linspace(.010, .006, 16), 8), K.tubo([pie, pie - e * .05], [.010, .002], 8)]
    par.append(K.caja(top - f * .106 - e * .014, (.060, .006, .03), np.stack([ld, e, f], 1)))
    V, F = K.une(par)
    K.pon(nueva('cruz', bl(V), F), K.material('acero', (.42, .42, .45), .32, metal=.9), 5)


# ---------------------------------------------------------------- sacar la malla y el color
def exporta(ruta, cam):
    """todos los objetos menos el pelo, ya evaluados: triángulos del mundo y a qué pieza pertenece cada uno"""
    dg = bpy.context.evaluated_depsgraph_get()
    Vs, Fs, Is, noms, k = [], [], [], [], 0
    for o in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        if o.type != 'MESH' or o.name.split('.')[0] in ('barba', 'cejas', 'sienes', 'escarcha', 'suelo', 'melena', 'pestanas'):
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


def marco(npz, aire=.02):
    """solo se calcula el rectángulo donde hay gente: el resto del cuadro no hace falta"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    import raster as RA
    d = np.load(npz)
    cam = json.loads(str(d['cam']))
    q = RA.CamaraB(cam['W'], cam['H'], cam['ojo'], cam['mira'], cam['lente'], cam.get('corr', (0, 0))).pon(RA.cuerpo(d['V'][::7]))
    q = q[q[:, 2] > .05]
    r = bpy.context.scene.render
    r.use_border, r.use_crop_to_border = True, False
    f = lambda v: float(np.clip(v, 0, 1))
    r.border_min_x, r.border_max_x = f(q[:, 0].min() / cam['W'] - aire), f(q[:, 0].max() / cam['W'] + aire)
    r.border_min_y, r.border_max_y = f(1 - q[:, 1].max() / cam['H'] - aire), f(1 - q[:, 1].min() / cam['H'] + aire)
