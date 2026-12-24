"""vestuario.py — ropa y equipo. Se corta sobre el mismo cuerpo de referencia (figuras.referencia), así un patrón vale para cualquiera.

  Sastre.corte / cose     tela de verdad: se simula mientras el cuerpo pasa de la postura de reposo a la suya
  plumas                  plumón acolchado: cámaras entre costuras, con sus arrugas de tirón
  guantes, botas, gorro, capucha, bufanda, gafas, piolet, mochila, cuerda…
"""
import hashlib
import inspect
import os

import numpy as np

import figuras as FI
from cuerpo import giro

M = FI.M
HOMBRO, CODO, MUN = np.array((1.44, 3.70, .37)), np.array((2.89, 2.15, .46)), np.array((3.92, 1.08, 1.76))


def _E():
    import estudio
    return estudio


def brazo(r):
    """0 en el hombro, 1 en el codo, 2 en la muñeca (más allá, la mano); y distancia al eje"""
    x = r * np.where(r[:, :1] < 0, (-1, 1, 1), (1, 1, 1))
    out, dm = np.zeros(len(r)), np.full(len(r), 9.)
    for k, (a, b) in enumerate(((HOMBRO, CODO), (CODO, MUN))):
        t = ((x - a) @ (b - a)) / ((b - a) @ (b - a))
        t = np.clip(t, 0 if k else -9, 9 if k else 1)
        d = np.linalg.norm(x - a - t[:, None] * (b - a), axis=1)
        m = d < dm
        out[m], dm[m] = k + t[m], d[m]
    return out, dm


def es_brazo(r):
    return (np.abs(r[:, 0]) > 1.42 + .16 * np.clip(r[:, 1] - 2.6, 0, 2) + 1.5 * np.clip(1.6 - r[:, 1], 0, 1)) & (r[:, 1] > -.9)      # y las piernas, no


_PATRON = {}


class Sastre:
    def __init__(self, c, nombre):
        self.c, self.nombre, self.r0 = c, nombre, FI.referencia()
        self.tights = [c.F[k] for k in c.caras('helper-tights')]
        self.body = [c.F[k] for k in c.caras('body')]
        self._P, self._S = None, {}

    def tramos(self):
        if self._P is None:
            self._P = {f: self.c.tramo(t) for f, t in ((1, 0.0), (8, .2), (15, .4), (22, .6), (29, .8), (36, 1.0))}
        return self._P

    def corte(self, filtro, sobra, veces=1, liso=3, de='tights', quieta=False, alisa=4, orilla=40):
        """filtro(r de los vértices de la cara) → bool. → (r fina, {fotograma: V}, caras)"""
        E = _E()
        clave = (de, veces)
        # el patrón no depende de la postura: se corta una vez y vale para todos los fotogramas
        f_ = filtro
        patron = (self.nombre, len(self.r0), clave, orilla, f_.__code__.co_code, repr([c for c in f_.__code__.co_consts if not hasattr(c, 'co_code')]), f_.__code__.co_names, repr([x.cell_contents for x in f_.__closure__ or ()]), repr(f_.__defaults__))
        if any(callable(x.cell_contents) for x in f_.__closure__ or ()):
            patron = None
        if patron not in _PATRON and clave not in self._S:                                                # se corta sobre la malla ya fina: la tijera no hace escalones
            ids, F = E.recorta(self.r0, getattr(self, de))
            S, G = E.subdivide(len(ids), F, veces)
            self._S[clave] = ids, S.tocsr(), G, S @ self.r0[ids]
        if patron in _PATRON:
            ids, S, G = _PATRON[patron]
            G = [list(f) for f in G]
        else:
            ids, S, G, r = self._S[clave]
            u, G = E.recorta(r, [f for f in G if filtro(r[f])])
            S = S[u]
            if orilla:
                S = E.orillas(S.shape[0], G, orilla) @ S
            if patron is not None:
                _PATRON[patron] = ids, S, [list(f) for f in G]
        r = S @ self.r0[ids]
        ex = np.broadcast_to(sobra(r) if callable(sobra) else sobra, (len(r),))
        out = {}
        for f, V in ({36: self.c.V} if quieta else self.tramos()).items():
            v = E.suaviza(S @ V[ids], G, alisa) if alisa else S @ V[ids]
            n = E.normales(v, G)
            if f == 36 and not out:
                pass
            v = v + n * ex[:, None]
            out[f] = E.suaviza(v, G, liso) if liso else v
        return r, out, G

    def cose(self, nombre, prenda, peso, sobre=(), n=60, quieto=False, **k):
        """simula la prenda y la guarda. peso(r): 1 donde va prendida del cuerpo. sobre: otras prendas ya cosidas [(V, F)] con las que choca"""
        E = _E()
        r, P, G = prenda
        w = np.clip(peso(r), 0, 1)
        h = hashlib.md5(repr((nombre, len(r), float(np.abs(P[36]).sum().round(3)), float(P[min(P)].sum().round(3)), float(w.sum().round(3)), n, sorted(k.items()), [float(np.abs(v).sum().round(3)) for v, _ in sobre])).encode()).hexdigest()[:10]
        ruta = os.path.join(FI.CACHE, f'{self.nombre}_{nombre}_{h}.npy')
        if not os.path.exists(ruta):
            sc = E.nuevo(n)
            PT = self.tramos()
            idb, Fb = E.recorta(self.r0, self.body)
            cu = E.malla('cuerpo', M(PT[1 if not quieto else 36][idb]), Fb)
            if not quieto:
                E.anima(cu, [(f, M(V[idb])) for f, V in PT.items()])
            E.choca(cu, .004)
            for v, f in sobre:
                E.choca(E.malla('otra', v, f), .004)
            o = E.malla(nombre, M(P[1 if not quieto else 36]), G)
            if not quieto:
                E.anima(o, [(f, M(v)) for f, v in P.items()])
            E.tela(o, {i: x for i, x in enumerate(w) if x > 0}, **k)
            print(f' {self.nombre}: {nombre}, {len(r)} vértices', flush=True)
            E.simula(sc, n)
            np.save(ruta, E.vertices(o))
        return np.load(ruta)


# ------------------------------------------------------------------ cortes
def torso_y_brazos(bajo=-1.0, cuello=4.45, puno=.06):
    def f(q):
        t, _ = brazo(q)
        b = es_brazo(q)
        return q[:, 1].max() < cuello and q[:, 1].min() > (bajo if not b.any() else -9) and (not b.any() or t.max() < 2 - puno)
    return f


def piernas(alto=.5, bajo=-7.2):
    return lambda q: q[:, 1].max() < alto and q[:, 1].min() > bajo and np.abs(q[:, 0]).max() < 2.6 and not (es_brazo(q).any() and q[:, 1].min() > .4)


def plumas(r, V, G, paso=.50, hondo=.13, tiron=.022, seed=0, liso=0):
    """las cámaras del plumón: se hincha entre costuras horizontales y la tela frunce al llegar a ellas"""
    E = _E()
    b = es_brazo(r)
    t, _ = brazo(r)
    fase = np.where(b, t * 2.05 / paso, r[:, 1] / paso)
    k = np.abs(np.sin(np.pi * fase))
    u = np.where(b, np.arctan2(r[:, 2] - .5, r[:, 1]), np.arctan2(r[:, 0], r[:, 2] - .3))
    q = np.floor(fase)
    fr = np.sin(u * 34 + q * 2.7 + 2.1 * np.sin(3 * u + q) + seed) * .6 + np.sin(u * 57 - q * 4.1 + seed) * .4
    n = E.normales(V, G)
    h = hondo * k ** .55 + tiron * fr * np.exp(-(k / .55) ** 2) + .020 * np.sin(5 * r[:, 0] + 7 * r[:, 1] + 3 * r[:, 2] + seed) * k
    return V + n * h[:, None]


def bota(c, lado, mat, suela, sobra=.16, cana=-6.75):
    """una bota rígida: el casco convexo del pie y del tobillo, fundidos y alisados; debajo, la suela"""
    import bpy
    from scipy.spatial import ConvexHull
    E = _E()
    r0 = c.V0[[i for k in c.caras('body') for i in c.F[k]]]
    sg = 1 if lado == 'L' else -1
    p = r0[(r0[:, 0] * sg > .3) & (r0[:, 1] < -6.3)]
    y0 = p[:, 1].min()
    h_ = y0 + 8.4488                                                            # las estaturas cambian; el pie se mide desde su suelo
    R, t = c.R['foot.' + lado], c.t['foot.' + lado]
    a_mundo = lambda V: M(V @ R.T + t)
    pie, tob = p[p[:, 1] < y0 + .85], p[(p[:, 1] > y0 + .5) & (p[:, 1] < cana + h_)]
    V, F = [], []
    for q in (pie, tob):
        H = ConvexHull(q)
        k = {i: j for j, i in enumerate(H.vertices)}
        ce = q[H.vertices].mean(0)
        w = q[H.vertices]
        n = w - ce
        w = w + n / np.linalg.norm(n, axis=1, keepdims=True) * sobra
        o = sum(len(x) for x in V)
        V.append(w)
        for s, eq in zip(H.simplices, H.equations):
            a, b, d = (q[i] for i in s)
            s = s if np.cross(b - a, d - a) @ eq[:3] > 0 else s[::-1]
            F.append([k[i] + o for i in s])
    V = np.concatenate(V)
    V[:, 1] = np.maximum(V[:, 1], y0 - .06)
    o = E.malla('bota', a_mundo(V), F, mat)
    m = o.modifiers.new('r', 'REMESH')
    m.mode, m.voxel_size, m.use_smooth_shade = 'VOXEL', .0045, True
    m = o.modifiers.new('s', 'SMOOTH')
    m.factor, m.iterations = .5, 14
    H = ConvexHull(pie[:, [0, 2]])
    q = pie[H.vertices][:, [0, 2]]
    ce = q.mean(0)
    a = np.linspace(0, 1, 72, endpoint=False)
    q = np.r_[q, q[:1]]
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    q = np.stack([np.interp(a * l[-1], l, q[:, k]) for k in range(2)], -1)
    for _ in range(3):
        q = (np.roll(q, 1, 0) + 2 * q + np.roll(q, -1, 0)) / 4
    n = q - ce
    q = q + n / np.linalg.norm(n, axis=1, keepdims=True) * (sobra + .05)
    V = np.concatenate([np.stack([q[:, 0], np.full(72, y), q[:, 1]], -1) for y in (y0 - .28, y0 + .05)])
    F = [[i, (i + 1) % 72, 72 + (i + 1) % 72, 72 + i] for i in range(72)] + [list(range(72))[::-1], list(range(72, 144))]
    s = E.malla('suela', a_mundo(V), F, suela, suave=False)
    return [o, s]


# ------------------------------------------------------------------ piezas sueltas
def barrido(pts, perfil, giro_=None, cierra=False, tapa=True):
    """un perfil (m, 2) que recorre una línea (n, 3), en dm. perfil puede cambiar a lo largo: función de t"""
    pts = np.asarray(pts, float)
    n = len(pts)
    T = np.gradient(pts, axis=0) if not cierra else np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    ref = giro_ if giro_ is not None else np.tile((0., 1., 0.), (n, 1))
    B = np.cross(T, ref)
    B /= np.linalg.norm(B, axis=1, keepdims=True) + 1e-9
    N = np.cross(B, T)
    p = np.stack([perfil(i / (n - 1)) for i in range(n)]) if callable(perfil) else np.asarray(perfil, float)[None]
    m = p.shape[1]
    V = (pts[:, None] + p[..., :1] * B[:, None] + p[..., 1:] * N[:, None]).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n if cierra else n - 1), np.arange(m), indexing='ij')
    i2, j2 = (i + 1) % n, (j + 1) % m
    F = np.stack([i * m + j, i * m + j2, i2 * m + j2, i2 * m + j], -1).reshape(-1, 4).tolist()
    if tapa and not cierra:
        F += [list(range(m))[::-1], [(n - 1) * m + j for j in range(m)]]
    return V, F


def elipse(a, b, m=16):
    t = np.linspace(0, 2 * np.pi, m, endpoint=False)
    return np.stack([a * np.cos(t), b * np.sin(t)], -1)


def tubo(nombre, pts, r, mat, m=12, sub=0):
    """en metros ya: cuerdas, tubos, varillas"""
    pts = np.asarray(pts, float)
    d = pts[-1] - pts[0]
    ref = np.tile(np.cross(d, (.3, .9, .2)) / np.linalg.norm(np.cross(d, (.3, .9, .2))), (len(pts), 1))
    V, F = barrido(pts, elipse(r, r, m) if np.ndim(r) == 0 else (lambda t: elipse(np.interp(t, np.linspace(0, 1, len(r)), r), np.interp(t, np.linspace(0, 1, len(r)), r), m)), ref)
    return _E().malla(nombre, V, F, mat, sub=sub)


def caja(nombre, c, ejes, medidas, mat, redondo=2, bulto=0):
    """un bulto redondeado: mochila, bolsillo, batería. ejes: 3 vectores; medidas: semilados en m"""
    V = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    E = _E()
    S, G = E.subdivide(8, F, 4)
    q = S @ V
    p = 6.0 if redondo > 1 else 14.
    q = q / (np.abs(q) ** p).sum(1)[:, None] ** (1 / p)
    if bulto:
        q = q * (1 + bulto * (.5 * np.sin(5.1 * q[:, :1] + 2 * q[:, 2:]) * np.cos(4.3 * q[:, 2:] + q[:, 1:2]) + .3 * np.sin(11 * q[:, 2:] + 3 * q[:, :1])))
    return E.malla(nombre, np.asarray(c) + (q * medidas) @ np.asarray(ejes), G, mat)


class Cabeza:
    """lo que va en la cabeza, en los ejes de la cabeza de cada cuerpo"""

    def __init__(self, c):
        self.c = c
        V0 = c.V0
        self.o = (c.cabeza['eye.L'] + c.cabeza['eye.R']) / 2
        ids = np.unique(np.concatenate([c.F[k] for k in c.caras('body')]))
        r = FI.referencia()
        q = ids[r[ids, 1] > 5.2]
        self.V = V0[q]
        self.alto, self.atras, self.frente = self.V[:, 1].max(), self.V[:, 2].min(), self.V[:, 2].max()
        s = np.abs(self.V[:, 1] - self.o[1] - .2) < .12
        self.ancho = np.abs(self.V[s, 0]).max()
        self.arbol = _E().arbol([(V0[ids], [[list(ids).index(i) for i in f] for f in []])]) if False else None

    def a_mundo(self, p):
        """de los ejes en reposo a metros en la postura"""
        return M(np.asarray(p, float) @ self.c.R['head'].T + self.c.t['head'])

    def anillo(self, y, sobra=0.0, incl=0.0, n=72, f0=-np.pi, f1=np.pi):
        """contorno de la cabeza a una altura: puntos (n, 3). incl: cuánto sube hacia delante"""
        f = np.linspace(f0, f1, n)
        zc = (self.atras + self.frente - .28) / 2
        b = (self.frente - .28 - self.atras) / 2
        k = np.sqrt(np.clip(1 - np.clip((y - self.o[1] - .35) / (self.alto - self.o[1] - .30), 0, .98) ** 2.4, 0, 1))
        a = self.ancho * k + sobra
        b = b * k + sobra
        return np.stack([a * np.sin(f), np.full(n, y) + incl * np.cos(f), zc + b * np.cos(f)], -1)


def gafas_nieve(cb, objs, y, incl=.20, sobra=.14, montura=(.05, .05, .055), vidrio=(.03, .035, .05), cinta=(.10, .11, .12), alto_=.30, medio=.92):
    """gafas de ventisca de una pieza, subidas sobre la frente"""
    E = _E()
    gl = FI._mat('vidrio', vidrio, .06, brillo=.9)
    mo = FI._mat('montura', montura, .45)
    ci = FI._mat('cinta', cinta, .8, tejido=900)
    n = 60
    f = np.linspace(-medio, medio, n)
    P = cb.anillo(y, sobra, incl, n, -medio, medio)
    al = alto_ * np.clip(1 - (np.abs(f) / medio) ** 5, .12, 1) ** .5
    al = al - .055 * np.exp(-(f / .16) ** 2)
    up = np.array((0, 1, 0)) + np.array((0, 0, -.30))
    m = 11
    V = np.concatenate([P + np.outer(al * k, up) + np.stack([np.sin(f), 0 * f, np.cos(f)], -1) * (.075 * (1 - abs(k) ** 2.5))[..., None] for k in np.linspace(-1, 1, m)])
    F = [[a * n + i, a * n + i + 1, (a + 1) * n + i + 1, (a + 1) * n + i] for a in range(m - 1) for i in range(n - 1)]
    objs.append(E.malla('vidrio', cb.a_mundo(V), F, gl, sub=1))
    bo = np.concatenate([V[:n], V[[(a + 1) * n - 1 for a in range(1, m)]], V[(m - 1) * n:][::-1][1:], V[[a * n for a in range(m - 2, 0, -1)]]])
    bo = E.suaviza(bo, [[i, (i + 1) % len(bo)] for i in range(len(bo))], 3)
    W, G = barrido(bo, elipse(.042, .070), np.stack([np.sin(bo[:, 0] * 1.2), 0 * bo[:, 0], np.cos(bo[:, 0])], -1), cierra=True)
    objs.append(E.malla('montura', cb.a_mundo(W), G, mo, sub=1))
    Q = cb.anillo(y, sobra + .012, incl, 90, medio - .06, 2 * np.pi - medio + .06)
    W, G = barrido(Q, elipse(.012, .115, 12), np.tile((0., 1., 0.), (90, 1)))
    objs.append(E.malla('cinta', cb.a_mundo(W), G, ci, sub=1))


def gafas_redondas(cb, objs, y, incl=.10, sobra=.10, x=.33, r=.235):
    """las de 1924: dos vidrios ahumados en aros de latón, cuero a los lados y goma detrás"""
    E = _E()
    gl = FI._mat('ahumado', (.02, .025, .022), .05, brillo=1.0)
    la = FI._mat('laton', (.36, .25, .11), .32, brillo=.8)
    la.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .8
    cu = FI._mat('cuero_g', (.085, .045, .026), .6, tejido=500)
    A = cb.anillo(y, sobra, incl, 721)
    for s in (-1, 1):
        i = np.argmin(np.abs(A[:, 0] - s * x) + 9 * (A[:, 2] < .3))
        p = A[i]
        t = A[i + 3] - A[i - 3]
        t /= np.linalg.norm(t)
        up = np.array((0, 1, -.35)) / np.hypot(1, .35)
        n = np.cross(t, up)
        n *= np.sign(n[2])
        an = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        C = p + n * .05 + r * (np.cos(an)[:, None] * t + np.sin(an)[:, None] * up)
        V, F = barrido(C, elipse(.026, .035, 10), np.tile(n, (40, 1)), cierra=True)
        objs.append(E.malla('aro', cb.a_mundo(V), F, la, sub=1))
        rr = np.linspace(0, 1, 7)[1:]
        V = np.concatenate([[p + n * .085]] + [p + n * (.05 + .035 * (1 - q * q)) + r * q * (np.cos(an)[:, None] * t + np.sin(an)[:, None] * up) for q in rr])
        F = [[0, 1 + j, 1 + (j + 1) % 40] for j in range(40)] + [[1 + a * 40 + j, 1 + (a + 1) * 40 + j, 1 + (a + 1) * 40 + (j + 1) % 40, 1 + a * 40 + (j + 1) % 40] for a in range(5) for j in range(40)]
        objs.append(E.malla('vidrio', cb.a_mundo(V), F, gl))
        V, F = barrido(p - n * .03 + r * 1.10 * (np.cos(an)[:, None] * t + np.sin(an)[:, None] * up), elipse(.06, .05, 10), np.tile(n, (40, 1)), cierra=True)
        objs.append(E.malla('cuero', cb.a_mundo(V), F, cu, sub=1))
    f = np.linspace(.75, 2 * np.pi - .75, 90)
    Q = cb.anillo(y, sobra - .01, incl, 90, .75, 2 * np.pi - .75)
    Q = Q - np.stack([np.sin(f), 0 * f, np.cos(f)], -1) * (.10 * np.sin((f - .75) / (2 * np.pi - 1.5) * np.pi) ** .5)[:, None]
    V, F = barrido(Q, elipse(.012, .060, 12), np.tile((0., 1., 0.), (90, 1)))
    objs.append(E.malla('goma', cb.a_mundo(V), F, cu, sub=1))


def de_cabeza(c, filtro, sobra, veces=2, liso=6):
    """una pieza cortada sobre la propia cabeza: gorro, casco de cuero, capucha. → (r, V en dm, caras)"""
    E = _E()
    r0 = FI.referencia()
    caras = [f for f in (c.F[k] for k in c.caras('body')) if np.abs(r0[f, 0]).max() < 1.6 and r0[f, 1].min() > 3.6 and filtro(r0[f])]
    ids, F = E.recorta(r0, caras)
    # solo el trozo grande (fuera el interior de orejas y boca)
    S, G = E.subdivide(len(ids), F, veces)
    S = E.orillas(S.shape[0], G, 64) @ S
    r = S @ r0[ids]
    v = E.suaviza(S @ c.V[ids], G, 14)
    n = E.normales(v, G)
    ce = c.R['head'] @ (c.cabeza['eye.L'] * (0, 1, 0) + (0, .25, .15)) + c.t['head']
    if ((v - ce) * n).sum() < 0:
        n = -n
    ex = sobra(r) if callable(sobra) else np.full(len(r), sobra)
    return r, E.suaviza(v + n * ex[:, None], G, liso), G


def borde(V, F, cerca=None):
    """los vértices del contorno libre de una malla, ordenados (el bucle más largo que cumpla `cerca`)"""
    from collections import Counter, defaultdict
    e = Counter(tuple(sorted((f[i], f[i - 1]))) for f in F for i in range(len(f)))
    v = defaultdict(list)
    for (a, b), k in e.items():
        if k == 1:
            v[a].append(b)
            v[b].append(a)
    vis, bucles = set(), []
    for s in list(v):
        if s in vis:
            continue
        cam, x, ant = [s], s, None
        vis.add(s)
        while True:
            sig = [y for y in v[x] if y != ant and y not in vis]
            if not sig:
                break
            ant, x = x, sig[0]
            vis.add(x)
            cam.append(x)
        bucles.append(cam)
    if cerca is not None:
        bucles = [b for b in bucles if cerca(np.array(b))] or bucles
    return max(bucles, key=len)


def piel_de_borde(objs, V, F, ib, hacia, color, largo=.34, n=5200, grueso=.00030, seed=0, cae=(0, -.2, 0), mezcla=None):
    """el ribete de piel de una capucha: miles de pelos que salen del borde. hacia: dirección media (3,) o (len, 3), en dm"""
    E = _E()
    rng = np.random.default_rng(seed)
    P = V[ib]
    ce = P.mean(0)
    L = []
    for _ in range(n):
        i = rng.integers(len(P))
        u = rng.random()
        p = P[i] * (1 - u) + P[(i + 1) % len(P)] * u
        out = p - ce
        out /= np.linalg.norm(out)
        h = np.asarray(hacia if np.ndim(hacia) == 1 else hacia[i], float)
        d = h * rng.uniform(.25, .95) + out * rng.uniform(-.1, .9) + rng.normal(0, .28, 3)
        d /= np.linalg.norm(d)
        l = largo * rng.uniform(.55, 1.15)
        q = [p]
        for k in range(5):
            d = d + np.asarray(cae) * .16 + rng.normal(0, .07, 3)
            d /= np.linalg.norm(d)
            q.append(q[-1] + d * l / 5)
        L.append(M(np.array(q)))
    a = int(len(L) * .62)
    objs.append(FI._hebras('pelo_a', L[:a], grueso, FI._mat('piel_a', color, .55, sheen=.4), .2))
    objs.append(FI._hebras('pelo_b', L[a:], grueso, FI._mat('piel_b', mezcla or tuple(np.array(color) * .35), .55, sheen=.4), .2))


def bufanda(c, objs, mat, vueltas=2.1, ancho=.62, grueso=.15, seed=0, baja=.35, radio=(.80, .92)):
    """una bufanda de lana enrollada: un barrido ancho y blando, con pliegues, alrededor del cuello"""
    E = _E()
    rng = np.random.default_rng(seed)
    n = int(90 * vueltas)
    t = np.linspace(0, 1, n)
    a = -2.2 + 2 * np.pi * vueltas * t
    b = c.cabeza['neck01'] * .55 + c.cabeza['head'] * .45
    R, tr = c.R['neck02'], c.t['neck02']
    rad = 1 + .10 * np.sin(3 * a + 1) * .4 + .16 * t
    y = -baja + .52 * t + .10 * np.sin(a + .6) + .05 * np.sin(2.3 * a)
    P = np.stack([radio[0] * rad * np.sin(a), y - .28 * np.clip(np.cos(a), 0, 1), .04 + radio[1] * rad * np.cos(a)], -1) + b
    ph = rng.uniform(0, 6, 4)

    def per(q):
        m = 26
        e = np.linspace(0, 2 * np.pi, m, endpoint=False)
        s = np.sign(np.cos(e)) * np.abs(np.cos(e)) ** .7
        k = 6.28 * vueltas * q
        pl = .045 * np.sin(4.2 * s + ph[0] + 1.3 * np.sin(k)) + .030 * np.sin(8.1 * s + ph[1] + 2 * np.sin(1.7 * k))
        return np.stack([grueso * np.sin(e) + pl, ancho / 2 * s * (1 + .12 * np.sin(2.1 * k + ph[2]))], -1)
    V, F = barrido(P, per, np.tile((0., 1., 0.), (n, 1)))
    o = E.malla('bufanda', M(V @ R.T + tr), F, mat, sub=1)
    objs.append(o)
    return V @ R.T + tr, F


def piolet(objs, a, b, largo=.95, frente=(0, 0, 1), epoca='madera'):
    """a: donde se empuña, b: dirección hacia la punta; en metros"""
    b = np.asarray(b, float) / np.linalg.norm(b)
    a = np.asarray(a, float)
    ma = FI._mat('fresno', (.36, .20, .09), .45, tejido=60) if epoca == 'madera' else FI._mat('aluminio', (.25, .10, .05), .35)
    ac = FI._mat('acero', (.32, .33, .35), .35, brillo=.8)
    ac.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .85
    p1 = a + b * largo
    f = np.asarray(frente, float) - b * (np.asarray(frente, float) @ b)
    f /= np.linalg.norm(f)
    objs.append(tubo('mango', [a, a + b * largo * .5, p1], .0155 if epoca == 'madera' else .012, ma, 14))
    objs.append(tubo('regaton', [p1, p1 + b * .03, p1 + b * .075], [.0155, .009, .001], ac, 10))
    E = _E()
    lat = np.cross(b, f)
    for s, L_, fin in ((1, .155, 0), (-1, .115, 1)):                            # el pico, curvo; la azuela, ancha
        t = np.linspace(0, 1, 14)
        P = a + s * np.outer(t * L_, f) + np.outer(.030 * t ** 2, b)
        V, F = barrido(P, lambda q, fin=fin: elipse((.0045 if not fin else .0045 + .020 * q), .011 * (1 - .80 * q) if not fin else .011 * (1 - .75 * q), 10), np.tile(b, (14, 1)))
        objs.append(E.malla('cabeza', V, F, ac))
