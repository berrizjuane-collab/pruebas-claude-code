"""cuerpo.py — un cuerpo humano con anatomía y proporciones reales, y un esqueleto para darle peso y gesto.

Malla base, esqueleto, pesos y formas: MakeHuman (hm08), publicados como CC0. Salen del paquete makehuman-data 1.1.1 del archivo de Ubuntu,
que se descarga una vez a cache/mh.
Ejes: x = izquierda del personaje, y = arriba, z = hacia donde mira. Metros.
"""
import json
import os
import shutil
import subprocess

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(os.environ.get('BROAD_CACHE', os.path.join(AQUI, '..', '..', 'cache')), 'mh26')
DEB = 'http://archive.ubuntu.com/ubuntu/pool/universe/m/makehuman/makehuman-data_1.1.1-1_all.deb'
SIRVE = ('3dobjs', 'targets.npz', 'rigs', 'poseunits', 'skins/textures', 'teeth', 'tongue', 'hair')


def trae(ruta):
    """una pieza del paquete makehuman-data. La primera vez lo baja (250 MB), saca lo que hace falta y lo tira"""
    if not os.path.isdir(CACHE):
        t = f'{CACHE}.{os.getpid()}'
        os.makedirs(t + '/x')
        subprocess.run(['curl', '-sfL', '-o', t + '/p.deb', DEB], check=True)
        subprocess.run(['dpkg-deb', '-x', t + '/p.deb', t + '/x'], check=True)
        for q in SIRVE:
            os.makedirs(os.path.dirname(f'{t}/y/{q}'), exist_ok=True)
            os.replace(f'{t}/x/usr/share/makehuman/data/{q}', f'{t}/y/{q}')
        os.replace(t + '/y', CACHE)
        shutil.rmtree(t)
    return os.path.join(CACHE, ruta)


_BASE = {}


def base():
    """la malla de partida: vértices, caras por grupo y coordenadas de textura"""
    if not _BASE:
        b = np.load(trae('3dobjs/base.npz'))
        nom = b['fgstr'].tobytes().decode()
        ix = [int(i) for i in b['fgidx']] + [len(nom)]
        ng = [nom[i:j] for i, j in zip(ix, ix[1:])]
        G, UV = {n: [] for n in ng}, {n: [] for n in ng}
        for f, u, g in zip(b['fvert'].tolist(), b['fuvs'].tolist(), b['group']):
            if f[3] == f[0]:
                f, u = f[:3], u[:3]
            G[ng[g]].append(f)
            UV[ng[g]].append(u)
        _BASE.update(V=b['coord'].astype(float), G=G, UV=UV, T=b['texco'].astype(float))
        _BASE['targets'] = np.load(trae('targets.npz'))
    return _BASE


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
        b_ = base()
        V, self.G = b_['V'].copy(), b_['G']
        for t, w in formas.items():
            k = 'targets/' + t
            V[b_['targets'][k + '.index'].astype(int)] += w * 1e-3 * b_['targets'][k + '.vector']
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
