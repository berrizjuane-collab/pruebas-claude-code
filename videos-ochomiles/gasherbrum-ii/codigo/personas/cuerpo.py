"""cuerpo.py — un cuerpo humano con anatomía y proporciones reales, y un esqueleto para darle peso y gesto.

Malla base, esqueleto, pesos y formas: MakeHuman (hm08), publicados como CC0. Se descargan una vez a cache/mh.
Ejes: x = izquierda del personaje, y = arriba, z = hacia donde mira. Metros.
"""
import json
import os
import urllib.request

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(os.environ.get('G2_CACHE', os.path.join(AQUI, '..', '..', 'cache')), 'mh')
URL = 'https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/'


def trae(ruta):
    f = os.path.join(CACHE, ruta.replace('/', '_'))
    if not os.path.exists(f):
        os.makedirs(CACHE, exist_ok=True)
        p = f'{f}.{os.getpid()}'                                              # cada proceso, su copia: así no se pisan
        urllib.request.urlretrieve(URL + ruta, p)
        os.replace(p, f)
    return f


def rot(eje, g):
    a = np.radians(g)
    k = np.asarray(eje, float)
    k = k / (np.linalg.norm(k) + 1e-12)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def lleva(a, b):
    """giro mínimo que lleva la dirección a hasta la b → (eje, grados)"""
    a, b = a / np.linalg.norm(a), np.asarray(b, float) / np.linalg.norm(b)
    c = np.cross(a, b)
    s = np.linalg.norm(c)
    return (c / s if s > 1e-9 else np.array((1.0, 0, 0))), np.degrees(np.arctan2(s, a @ b))


class Cuerpo:
    def __init__(self, formas):
        """formas: {ruta del target: peso}"""
        V, g, self.G, self.UV, uv = [], None, {}, {}, []
        for l in open(trae('3dobjs/base.obj')):
            p = l.split()
            if not p:
                continue
            if p[0] == 'v':
                V.append([float(x) for x in p[1:4]])
            elif p[0] == 'g':
                g = p[1]
                self.G.setdefault(g, [])
            elif p[0] == 'f':
                self.G[g].append([int(x.split('/')[0]) - 1 for x in p[1:]])
        V = np.array(V)
        for t, w in formas.items():
            for l in open(trae('targets/' + t + '.target')):
                if l[0] != '#' and l.strip():
                    i, x, y, z = l.split()
                    V[int(i)] += w * np.array((float(x), float(y), float(z)))
        self.V = V / 10.0
        y0, y1 = self.V[:13380, 1].min(), self.V[:13380, 1].max()
        if y1 - y0 < 1.68:                                                    # los patrones de la ropa están cortados para una misma talla
            self.V = (self.V - (0, y0, 0)) * (1.748 / (y1 - y0)) - (0, .818, 0)
        d = json.load(open(trae('rigs/default.mhskel')))
        J = {k: self.V[v].mean(0) for k, v in d['joints'].items()}
        self.padre = {b: q['parent'] for b, q in d['bones'].items()}
        self.cab = {b: J[q['head']] for b, q in d['bones'].items()}
        self.col = {b: J[q['tail']] for b, q in d['bones'].items()}
        self.orden, falta = [], list(self.padre)
        while falta:
            for b in list(falta):
                if self.padre[b] is None or self.padre[b] in self.orden:
                    self.orden.append(b)
                    falta.remove(b)
        w = json.load(open(trae('rigs/default_weights.mhw')))['weights']
        self.ib = {b: k for k, b in enumerate(self.orden)}
        self.W = np.zeros((len(V), len(self.orden)), np.float32)
        for b, l in w.items():
            for i, x in l:
                self.W[int(i), self.ib[b]] = x
        s = self.W.sum(1, keepdims=True)
        self.sin = s[:, 0] < 1e-6
        self.W /= np.maximum(s, 1e-6)

    def posa(self, pose, s=1.0, raiz=(0, 0, 0)):
        """pose: {hueso: [('a', direccion) | ('g', eje, grados) | ('t', grados sobre sí mismo) | ('l', eje local tras el padre, grados)]}
        s: fracción de la pose (0 = reposo). → giros y posiciones globales de cada hueso"""
        Rg, Tg = {}, {}
        for b in self.orden:
            p = self.padre[b]
            Rp = Rg[p] if p else np.eye(3)
            c = Rp @ self.cab[b] + (Tg[p] if p else np.zeros(3))
            R = Rp
            for q in pose.get(b, ()):
                d = R @ (self.col[b] - self.cab[b])
                if q[0] == 'a':
                    e, g = lleva(d, q[1])
                elif q[0] == 'g':
                    e, g = np.asarray(q[1], float), q[2]
                elif q[0] == 't':
                    e, g = d, q[1]
                else:
                    e, g = Rp @ np.asarray(q[1], float), q[2]
                R = rot(e, g * s) @ R
            Rg[b], Tg[b] = R, c - R @ self.cab[b]
        self.Rg, self.Tg = Rg, Tg
        self.raiz = np.asarray(raiz, float) * s
        return self

    def piel(self, idx=slice(None), V=None, W=None):
        """vértices posados (mezcla lineal de huesos)"""
        V = self.V[idx] if V is None else V
        W = self.W[idx] if W is None else W
        R = np.stack([self.Rg[b] for b in self.orden])
        T = np.stack([self.Tg[b] for b in self.orden])
        M = np.tensordot(W, R, (1, 0))
        return np.einsum('nij,nj->ni', M, V) + W @ T + self.raiz

    def punto(self, b, cola=False):
        return self.Rg[b] @ (self.col[b] if cola else self.cab[b]) + self.Tg[b] + self.raiz


def dedos(c, lado, curva, abre=(0, 0, 0, 0, 0), pulgar=(0, 0, 0)):
    """flexión de los dedos en grados. curva: {2..5: (nudillo, media, punta)}; abre: separación lateral de 1 a 5"""
    p = {}
    m = lambda n: c.cab[f'{n}.{lado}']
    # normal de la palma en reposo (hacia el dorso) y eje a lo ancho
    ancho = m('finger5-1') - m('finger2-1')
    largo = m('finger3-1') - m('wrist')
    dorso = np.cross(largo, ancho) * (1 if lado == 'L' else -1)
    dorso /= np.linalg.norm(dorso)
    for f in (2, 3, 4, 5):
        d = c.col[f'finger{f}-1.{lado}'] - c.cab[f'finger{f}-1.{lado}']
        e = np.cross(d, dorso)
        e /= np.linalg.norm(e)
        for k in range(3):
            b = f'finger{f}-{k + 1}.{lado}'
            p[b] = [('l', e, -curva[f][k])]
            if k == 0 and abre[f - 1]:
                p[b].insert(0, ('l', dorso, abre[f - 1] * (1 if lado == 'L' else -1)))
    d = c.col[f'finger1-2.{lado}'] - c.cab[f'finger1-2.{lado}']
    e = np.cross(d, ancho)
    e /= np.linalg.norm(e)
    for k in range(3):
        p[f'finger1-{k + 1}.{lado}'] = [('l', e, pulgar[k])]
    if abre[0]:
        p[f'finger1-1.{lado}'].append(('l', dorso, abre[0] * (1 if lado == 'L' else -1)))
    return p, dorso, ancho / np.linalg.norm(ancho)


def ik(c, base, medio, fin, mano, codo):
    """direcciones de los dos huesos para que la punta llegue a `mano`, doblando hacia `codo` (con c ya posado sin ese miembro)"""
    S = c.punto(base)
    a, b = np.linalg.norm(c.cab[medio] - c.cab[base]), np.linalg.norm(c.cab[fin] - c.cab[medio])
    d = np.asarray(mano, float) - S
    L = min(np.linalg.norm(d), (a + b) * 0.995)
    n = d / np.linalg.norm(d)
    k = (a * a - b * b + L * L) / (2 * L)
    h = np.sqrt(max(a * a - k * k, 0))
    q = np.asarray(codo, float) - n * (np.asarray(codo, float) @ n)
    E = S + n * k + q / np.linalg.norm(q) * h
    return E - S, S + n * L - E
