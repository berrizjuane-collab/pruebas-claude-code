"""nieve.py — Itbu-moo, la Madre Creadora: solo sus manos, y en ellas, de un puñado de nieve, la primera pareja (relato lepcha).

    python3 nieve.py cuadro 16.0 960 SALIDA.exr [muestras]
    python3 nieve.py todo 1440 CARPETA i n
"""
import sys

import baile as BA
from cuerpo import normal_palma
from baile import *
from danza import LENTE, MIRA, OJO, SUELO, Traje, _s, fina, lin
from equipo import _mat
from piezas import pases
from scipy.ndimage import gaussian_filter

T0, T1 = 12.0, 20.0
_r = np.random.default_rng(12)
_n = gaussian_filter(_r.standard_normal((48,) * 3), 1.5, mode='wrap')
_n /= _n.std()


def ruido3(p, f):
    from scipy.ndimage import map_coordinates
    q = (np.asarray(p) * f) % 48
    return map_coordinates(_n, q.T, order=1, mode='wrap')


def mat_nieve():
    m = _mat('nieve', (.80, .85, .95), .62, sss=.25, brillo=.4)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    t, u = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeBump')
    t.inputs['Scale'].default_value, t.inputs['Detail'].default_value = 26, 5
    u.inputs['Strength'].default_value, u.inputs['Distance'].default_value = .5, .03
    c = nt.nodes.new('ShaderNodeNewGeometry')
    nt.links.new(c.outputs['Position'], t.inputs['Vector'])
    nt.links.new(t.outputs['Fac'], u.inputs['Height'])
    nt.links.new(u.outputs['Normal'], b.inputs['Normal'])
    return m


# ------------------------------------------------------------------ las manos
ESC = 1.38                                                                       # un dm de mano, en metros del plató


class Mano:
    """una mano con su antebrazo, en su propio marco: x hacia los dedos, z por donde sale la palma"""

    def __init__(self):
        self.c = Cuerpo(edad(45, 'asian', 'female', .45, .42, .5))
        c = self.c
        q = c.caras('body')
        r0 = c.V0
        cod, mun = c.cabeza['lowerarm01.R'], c.cabeza['wrist.R']
        e = mun - cod
        e /= np.linalg.norm(e)
        s = (r0 - cod) @ e
        lej = np.linalg.norm(np.cross(r0 - cod, e), axis=1)
        self.F = [c.F[i] for i in q if s[c.F[i]].min() > .55 and (lej[c.F[i]].max() < 1.6 or s[c.F[i]].min() > 2)]
        self.ids, self.G = E.recorta(r0, self.F)

    def en(self, dedos, pulgar, dobla=0.0):
        """dedos: {2..5: (nudillo, media, punta, separación)}. pulgar: (cierra, media, punta). dobla: la muñeca hacia la palma"""
        c = clon(self.c)
        s = '.R'
        pal = normal_palma(c, 'R')
        ej = np.cross(c.dir('lowerarm02' + s), pal)
        ej /= np.linalg.norm(ej)
        c.gira('wrist' + s, giro(ej, dobla))
        curva_dedos(c, 'R', dedos)
        pal = normal_palma(c, 'R')
        d = c.dir('finger1-1' + s)
        e = np.cross(d, pal)
        e /= np.linalg.norm(e)
        ax = c.dir('finger3-1' + s)
        c.gira('finger1-1' + s, giro(e, pulgar[0]))
        for f, k in ((2, pulgar[1]), (3, pulgar[2])):
            h = f'finger1-{f}{s}'
            z = np.cross(c.dir(h), c.pos('metacarpal3' + s, True) - c.pos(h))
            c.gira(h, giro(z / np.linalg.norm(z), k))
        V = c.posa().V[self.ids]
        m, k = c.pos('wrist' + s), (c.pos('metacarpal2' + s, True) + c.pos('metacarpal3' + s, True)) / 2
        x = k - m
        x /= np.linalg.norm(x)
        z = pal - (pal @ x) * x
        z /= np.linalg.norm(z)
        return (V - m) @ np.stack([x, np.cross(z, x), z], 1)


def mundo(V, muneca, hacia, palma, espejo):
    """del marco de la mano al plató"""
    x = np.asarray(hacia, float)
    x /= np.linalg.norm(x)
    z = np.asarray(palma, float)
    z = z - (z @ x) * x
    z /= np.linalg.norm(z)
    P = (V @ np.stack([x, np.cross(z, x), z])) * ESC + np.asarray(muneca)
    return P * ((-1, 1, 1) if espejo else (1, 1, 1))


def gesto(t):
    """de cerradas sobre el monte a abiertas alrededor de quienes se levantan; con un leve amasar de la nieve"""
    a = _s(13.8, 16.6, t)
    am = np.sin(2 * np.pi * (t - 12) / 1.6) * (1 - _s(14.2, 15.4, t)) + .25 * np.sin(2 * np.pi * (t - 12) / 3.2) * a
    d = {f: (k + am * p * 3.0 - a * 13, m + am * p * 2.4 - a * 15, u - a * 9, sep + a * 1.5) for f, k, m, u, sep, p in
         ((2, 30, 34, 18, 5, 1.0), (3, 36, 38, 20, 1.5, .8), (4, 41, 42, 24, -1.5, .5), (5, 45, 46, 26, -6, .2))}
    return d, (18 + am * 4 - a * 26, 16 - a * 8, 16 - a * 8), 16 - 9 * a, a


# ------------------------------------------------------------------ el puñado
def monton(t, manos=None):
    """la nieve de las manos: un campo de alturas con terrones; en el centro, un bulto que se hunde según se levantan"""
    n = 260
    x, y = np.meshgrid(np.linspace(-3.6, 3.6, 330), np.linspace(-3.0, 1.7, int(n * .86)))
    a = _s(14.5, 16.6, t)
    r = np.hypot(x / 3.4, (y - .35) / 1.9)
    z = .03 - .16 * np.clip(np.abs(x) - 1.1, 0, 9) ** 1.6 - .10 * np.clip(y - .5, 0, 9)
    for s in (-1, 1):
        q = np.hypot((x - s * .50) / .46, (y - .02) / .52)
        z = z + (.80 - .74 * a) * np.exp(-q ** 2.4)
    p = np.stack([x, y, 0 * x], -1).reshape(-1, 3)
    gr = ruido3(p + 3, 6).reshape(x.shape) * .05 + ruido3(p + 9, 17).reshape(x.shape) * .020 + np.abs(ruido3(p + 5, 11)).reshape(x.shape) * .025
    z = z + gr * (.6 + .8 * np.clip(r, 0, 1))
    V = np.stack([x, y, z], -1).reshape(-1, 3)
    m = x.shape[1]
    k = (np.arange(x.shape[0] - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    ok = (y.ravel() < 1.45 + .10 * ruido3(p, 5))
    F = np.stack([k, k + 1, k + m + 1, k + m], 1)
    F = F[ok[F].all(1)]
    u, G = E.recorta(V, F.tolist())
    return V[u], G


# ------------------------------------------------------------------ la pareja
class Pareja:
    def __init__(self):
        self.tr = Traje('pareja', falda='enpie')
        self.otros = {s: Cuerpo(edad(27, 'asian', s, .5, .5, .5)) for s in ('male', 'female')}

    def cabeza(self, c, s):
        """la cabeza y el pelo de otro cuerpo, en la postura de este"""
        o = clon(self.otros[s])
        for b in o.orden:
            p = o.huesos[b]['parent']
            o.R[b] = c.R[b]
            o.t[b] = (o.R[p] @ o.cabeza[b] + o.t[p] if p else c.pos(b)) - o.R[b] @ o.cabeza[b]
        V = o.posa().V
        V = V + c.pos('head') - o.pos('head')
        r = o.V0
        h = o.cabeza['head'][1]
        F = [o.F[i] for i in o.caras('body') if r[o.F[i], 1].min() > h - 1.05 and np.abs(r[o.F[i], 0]).max() < 1.1]
        ey = (o.cabeza['eye.L'] + o.cabeza['eye.R']) / 2
        pel = np.clip((r[:, 1] - ey[1] - .62 + .75 * np.clip(ey[2] - .55 - r[:, 2], 0, 1.4)) * 4, 0, 1) * (r[:, 1] > ey[1] - (.6 if s == 'male' else 1.2))
        V = V + E.normales(V, [o.F[i] for i in o.caras('body')]) * (pel * (.13 if s == 'male' else .19))[:, None]
        ids, G = E.recorta(V, F)
        L = lambda p: o.R['head'] @ (np.asarray(p) + ey) + (o.t['head'] + c.pos('head') - o.pos('head'))
        return V[ids], G, L


def nevado(V, F, sal, sub=0, k=1.0):
    """la superficie se vuelve nieve: terrones y algún resto pegado"""
    n = E.normales(V, F)
    d = (ruido3(V + 7, 26) * .008 + np.abs(ruido3(V + 2, 60)) * .006) * k
    return V + n * d[:, None]


def plato(t, W, sal, muestras=16):
    E.nuevo(1)
    ni = mat_nieve()
    pi = _mat('piel', (.40, .215, .125), .52, sss=.18, brillo=.45)
    una = _mat('una', (.52, .30, .21), .3)
    pts = {}
    # las manos
    global _ma
    _ma = globals().get('_ma') or Mano()
    d, pu, do, a = gesto(t)
    V = _ma.en(d, pu, do)
    for k, es in ((0, 0), (1, 1)):
        ap = .055 * np.sin(2 * np.pi * (t - 12) / 1.6 + 1.2 * k) * (1 - _s(14.2, 15.4, t))
        P = mundo(V, (2.26 + .36 * a + ap, -.75, -.54 - .10 * a), (-.20 + .20 * a, .30, .95), (-1, -.62 - .15 * a, .05), es)
        G = [f[::-1] for f in _ma.G] if es else _ma.G
        o = E.malla('mano', P, G, pi, sub=2)
        o.pass_index = 1
    # el montón
    V, F = monton(t)
    o = E.malla('monton', V, F, ni)
    o.pass_index = 2
    # y ellos
    if t > 13.95:
        global _pa
        _pa = globals().get('_pa') or Pareja()
        k = min((t - 14) * 10, 59.999)
        k = max(k, 0)
        fal, tun, c, B = _pa.tr.en(k, 0)
        if k < 22:                                                                # la falda se cosió de pie: mientras se levantan, sube con la cadera y el resto aún es monte
            fal = fal + M(np.array(c.pos('spine05'))[None] - _pa.tr.cs[22].pos('spine05'))
        x0 = .47 + .55 * _s(18.7, 19.9, t)
        for s, (sx, es) in dict(male=(-x0, 0), female=(x0, 1)).items():
            e = np.array((-1 if es else 1, 1, 1.))
            hun = -.55 * (1 - _s(14.4, 16.2, t))                                  # salen de dentro
            T = lambda p: (np.asarray(p, float) - (0, 0, SUELO)) * e + (sx, 0, hun)
            vol = (lambda F: [f[::-1] for f in F]) if es else (lambda F: F)
            v, th, q, F, _ = fina(fal)
            o = E.malla('falda', nevado(T(v), vol(F.tolist()), 0), vol(F.tolist()), ni)
            o.pass_index = 3
            w = T(_pa.tr.S @ tun)
            o = E.malla('tunica', nevado(w, vol(_pa.tr.G), 0), vol(_pa.tr.G), ni, sub=1)
            o.pass_index = 4
            ids, G = E.recorta(B, _pa.tr.manos)
            o = E.malla('manos', nevado(T(M(B[ids])), vol(G), 0, k=.5), vol(G), ni, sub=1)
            o.pass_index = 5
            if k >= 22:
                ids, G = E.recorta(B, _pa.tr.pier)
                E.malla('piernas', T(M(B[ids])), vol(G), ni).pass_index = 3
            H, G, L = _pa.cabeza(c, s)
            o = E.malla('cabeza', nevado(T(M(H)), vol(G), 0, k=.45), vol(G), ni, sub=1)
            o.pass_index = 5
            if s == 'female':                                                      # la trenza, por delante del hombro
                P = [M(L(p)) for p in ((-.55, .1, -1.35), (-.80, -.75, -1.0), (-.86, -1.55, -.25), (-.80, -2.4, .12), (-.74, -3.5, .16))]
                from scipy.interpolate import CubicSpline
                P = CubicSpline(range(5), np.array(P))(np.linspace(0, 4, 40))
                Vb, Fb = barrido(T(P), elipse(.030, .026, 10), None)
                Vb = Vb + E.normales(Vb, Fb) * (.007 * np.abs(np.sin(np.arange(len(Vb)) // 10 * .8)))[:, None]
                E.malla('trenza', nevado(Vb, Fb, 0, k=.4), Fb, ni).pass_index = 5
            pts[s] = np.array(T(M(c.pos('head'))))
    so = bpy.data.lights.new('sol', 'SUN')
    f = _s(12, 16, t)
    so.energy, so.color, so.angle = 2.2 + 1.7 * f, (1.0, .70, .42), .03
    o = bpy.data.objects.new('sol', so)
    bpy.context.scene.collection.objects.link(o)
    E.mira(o, np.array((-.80, -.42, .46)), np.zeros(3))
    E.luz((2.5, 5.0, 3.6), (0, 0, .8), 230, 3.0, (.42, .54, 1.0))
    E.ambiente((.17, .22, .46), .38)
    cam = BA.camara(OJO, MIRA, LENTE)
    np.savez(sal.replace('.exr', '.npz'), t=t, **FI.puntos_en_cuadro(bpy.context.scene, cam, pts))
    pases(sal, W, W * 9 // 16, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cuadro':
        plato(float(sys.argv[2]), int(sys.argv[3]), os.path.abspath(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 16)
    else:
        W, car, i, n = int(sys.argv[2]), os.path.abspath(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
        os.makedirs(car, exist_ok=True)
        for k in range(int((T1 - T0) * 10) + 1):
            f = os.path.join(car, f'{k:03d}.exr')
            if k % n == i and not os.path.exists(f):
                plato(T0 + k / 10, W, f, int(os.environ.get('MUESTRAS', 14)))
                print(k, flush=True)
