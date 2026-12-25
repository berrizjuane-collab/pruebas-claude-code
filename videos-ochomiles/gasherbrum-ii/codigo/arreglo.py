"""arreglo.py — costura. Al inclinarse, la simulación dejó los bajos de alguna chaqueta vueltos del revés, o al pantalón asomando por encima.
Se toman de una toma en que cuelgan bien, sujetos a las caderas de cada instante, con sus pinceladas.
"""
import json

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import raster as RA
from base import F32


def trozo(m, nombre):
    """qué vértices de la malla son de este objeto"""
    k = 0
    for n, _, c in json.loads(str(m['noms'])):
        if n == nombre:
            return slice(k, k + c)
        k += c
    raise KeyError(nombre)


class Bajos:
    """ref: la malla (en ejes de Blender, z arriba) de la que se toman los bajos"""

    def __init__(self, ref, chaqueta='anorak', pantalon='pantalon', alto=(.17, .31)):
        self.V, F, I = ref['V'].astype(float), ref['F'], ref['I']
        n = [q[0] for q in json.loads(str(ref['noms']))]
        self.ia, self.ip = n.index(chaqueta), n.index(pantalon)
        s, p = trozo(ref, chaqueta), trozo(ref, pantalon)
        z = self.V[:, 2]
        tope = z[p].max()
        self.ca = np.arange(p.start, p.stop)[z[p] > tope - .16]                    # la cintura: lo que no se dobla
        f = F[I == self.ia]
        f = f[(z[f] < tope + .10).all(1)]
        g = coo_matrix((np.ones(2 * len(f)), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (len(z), len(z)))
        _, c = connected_components(g, directed=False)
        u = np.unique(f)
        k = np.bincount(c[u]).argmax()                                             # ni mangas ni puños: el trozo mayor
        u = u[c[u] == k]
        b = np.percentile(z[u], .5)
        self.u, self.b = u, b
        self.w = np.zeros(len(z), F32)
        x = np.clip((b + alto[1] - z[u]) / (alto[1] - alto[0]), 0, 1)
        self.w[u] = x * x * (3 - 2 * x)
        self.tz = (I == self.ia) & (self.w[F] > .5).all(1)
        self.F, self.I = F, I

    def lleva(self, V):
        """cómo pasan las caderas de la toma buena a esta"""
        a, b = self.V[self.ca], V[self.ca].astype(float)
        ca, cb = a.mean(0), b.mean(0)
        U, _, Wt = np.linalg.svd((a - ca).T @ (b - cb))
        R = (U @ np.diag((1, 1, np.sign(np.linalg.det(U @ Wt)))) @ Wt).T
        return R, cb - R @ ca

    def plancha(self, V):
        R, t = self.lleva(V)
        V = V.copy()
        u = self.u[self.w[self.u] > 0]
        w = self.w[u][:, None]
        V[u] = ((self.V[u] @ R.T + t) * w + V[u] * (1 - w)).astype(F32)
        return V

    def trazos(self, S, Sr, V):
        """S: los trazos de la toma que se arregla (V: su malla, ya planchada); Sr: los de la buena"""
        n, nr = len(S['w']), len(Sr['w'])
        k = float(Sr['z0'] / S['z0']) * (float(S['f0'] / Sr['f0']) if 'f0' in S else 1.0)
        c = (V[self.F[S['tri'][:, 2]]] * S['bar'][:, 2][..., None]).sum(1)
        q = ~self.tz[S['tri'][:, 2]]
        # el pantalón que asomaba donde ahora hay tela
        p = np.nonzero(q & (self.I[S['tri'][:, 2]] == self.ip))[0]
        u = self.u[self.w[self.u] > .3]
        d, i = cKDTree(V[u]).query(c[p] - (0, 0, .045), k=1, distance_upper_bound=.055)
        q[p[np.isfinite(d)]] = False
        r = np.nonzero(self.tz[Sr['tri'][:, 2]])[0]
        out = {}
        for x in S:
            if np.ndim(S[x]) and len(S[x]) == n:
                y = Sr[x][r]
                out[x] = np.concatenate([S[x][q], (y * k).astype(y.dtype) if x in ('w', 'des') else y])
            else:
                out[x] = S[x]
        return out


def cinto(ref, n=40, **k):
    """qué vértices de la chaqueta quedan en la cintura, dando la vuelta: por ahí va atada la cuerda"""
    B = Bajos(ref, **k)
    z = B.V[:, 2]
    s = trozo(ref, 'pantalon')
    y = z[s].max() - .05
    u = B.u[np.abs(z[B.u] - y) < .014]
    ce = B.V[u][:, :2].mean(0)
    d = B.V[u][:, :2] - ce
    a, r = np.arctan2(d[:, 1], d[:, 0]), np.hypot(*d.T)
    o = []
    for g in np.linspace(-np.pi, np.pi, n, endpoint=False):
        w = np.abs((a - g + np.pi) % (2 * np.pi) - np.pi)
        q = np.nonzero(w < .09)[0]
        q = q if len(q) else np.array([w.argmin()])
        o.append(u[q[r[q].argmax()]])
    return np.array(o)


def arregla(caj, pares, **k):
    """caj: {toma: (malla, trazos)} · pares: {toma: toma buena}"""
    B = {}
    for q, r in pares.items():
        if r not in B:
            B[r] = Bajos(caj[r][0], **k)
        m, S = caj[q]
        V = B[r].plancha(m['V'])
        caj[q] = (dict(m, V=V), B[r].trazos(S, caj[r][1], V))
    return B


def tabla_lisa(m, T, nombre='caja', madera=(122, 63, 22)):
    """la tabla de delante de una caja, sin el rótulo: a ese tamaño las cifras se confunden. m: malla; T: sus trazos"""
    a = trozo(m, nombre)
    V = RA.cuerpo(m['V'])
    f = T['tri'][:, 2]
    q = np.nonzero((m['F'][f, 0] >= a.start) & (m['F'][f, 0] < a.stop))[0]
    z = (V[m['F'][f[q]], 2] * T['bar'][q, 2]).sum(1)
    q = q[z > V[a][:, 2].max() - .01]
    col = T['col'].copy()
    l = col[q] @ np.array((.299, .587, .114))
    k = np.clip((74 - l) / 22, 0, 1)[:, None]                                  # lo que era tinta
    az = np.random.default_rng(6).uniform(.80, 1.10, (len(q), 1))
    col[q] = np.clip(col[q] * (1 - k) + np.array(madera) * az * k, 0, 255)
    return m, {**T, 'col': col.astype(T['col'].dtype)}


# ---------------------------------------------------------------- las partes de un guante
def partes_guante(V, raja):
    """V: el guante con la mano abierta (los primeros puntos son los del molde); raja: por punto del molde, si mira al dedo de al lado.
    → por punto: manguito (0..1), correa de la muñeca (0..1) y raja (0..1)"""
    from scipy.spatial import cKDTree
    n = len(raja)
    d, i = cKDTree(V[:n]).query(V, k=4)
    w = 1 / (d + 2e-4) ** 2
    raja = (raja[i] * w).sum(1) / w.sum(1)
    c = V.mean(0)
    e = np.linalg.svd((V - c)[::7], full_matrices=False)[2][0]
    if (raja * ((V - c) @ e)).sum() < 0:                                       # los dedos, hacia delante
        e = -e
    s = (V - c) @ e
    a = s.min()
    z, r = np.linspace(a + .06, a + .16, 41), []
    for k in z:                                                                # la muñeca: donde más se estrecha
        q = V[np.abs(s - k) < .004]
        x = q - q.mean(0)
        r.append(np.sqrt(np.mean(np.sum((x - np.outer(x @ e, e)) ** 2, 1))))
    s = s - z[int(np.argmin(r))]
    f = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1)).astype(np.float32)
    return f(s, .004, -.004), f(np.abs(s + .016), .015, .010), raja.astype(np.float32)
