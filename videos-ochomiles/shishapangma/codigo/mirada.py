"""mirada.py — las caras que se ven de cerca: el sol que las roza y los ojos que miran"""
import json

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import piel as PI
from base import F32, lum, mix, smooth
c_ = lambda *a: np.array(a, F32)


def isla(P, r):
    """de cada punto, lo que mide de punta a punta la mancha a la que pertenece"""
    u = PI.cKDTree(P).query_pairs(r, output_type='ndarray')
    g = connected_components(coo_matrix((np.ones(len(u), np.int8), (u[:, 0], u[:, 1])), (len(P), len(P))), False)[1]
    n = g.max() + 1
    hi, lo = np.full((n, 3), -9.0), np.full((n, 3), 9.0)
    np.maximum.at(hi, g, P), np.minimum.at(lo, g, P)
    return (hi - lo).max(1)[g]


def ve(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def ojos(m, z, col, iris=(112, 84, 60), brillo=(.13, .15), centra=0.0, remate=False):
    """pupila, iris, anillo y brillo, trazo a trazo, por donde abulta la córnea. brillo: hacia dónde cae el reflejo; centra: cuánto se arrima la mirada al
    centro de lo que dejan ver los párpados; remate: el ojo se pinta el último, para que el párpado no se lo coma, y el brillo es un solo toque"""
    no = [n[0] for n in json.loads(str(m['noms']))]
    P = PI._puntos3(m['V'], m['F'], z['tri'], z['bar'])[:, PI.N // 2]
    pi = m['I'][z['tri'][:, PI.N // 2]]
    col, an, a = col.copy(), z['w'].copy(), np.random.default_rng(11).random(len(pi)).astype(F32)[:, None]
    if remate:
        z['niv'] = z['niv'].copy()
    for n in ('ojo', 'ojo.001'):
        q = np.nonzero(pi == no.index(n))[0]
        if not len(q):
            continue
        v = m['V'][np.unique(m['F'][m['I'] == no.index(n)])]
        s = np.linalg.lstsq(np.c_[2 * v, np.ones(len(v))], (v ** 2).sum(1), rcond=None)[0]
        c, R = s[:3], np.sqrt(s[3] + (s[:3] ** 2).sum())
        e = ve((v[np.linalg.norm(v - c, axis=1) > 1.02 * R] - c).mean(0))
        u = ve(P[q] - c)
        if centra:
            e = ve(e + np.array([0, 0, centra * (np.median(u[:, 2]) - e[2])]))
        g = np.degrees(np.arccos(np.clip(u @ e, -1, 1)))
        x = c_(*iris) * (.74 + .5 * a[q] + .9 * np.clip(-(u - e)[:, 2:3], -.2, .3))     # el iris, más claro por abajo
        x = mix(x, c_(34, 26, 28), smooth(16.5, 21, g)[:, None])
        x = mix(c_(14, 11, 15), x, smooth(9.0, 11.0, g)[:, None])
        x = mix(x, np.minimum(col[q] * (1.0 if remate else 1.16), 176), smooth(24.5, 28, g)[:, None])
        b = np.degrees(np.arccos(np.clip(u @ ve(e + c_(brillo[0], 0, brillo[1])), -1, 1)))
        an[q] = np.minimum(an[q], 4.2)                                         # en un ojo, solo el pincel fino
        if remate:
            di = 2 * R * .36 * float(z['f0']) / float(z['z0'])                  # lo que mide el iris, en píxeles: de lejos, el brillo es menos
            g_ = float(np.clip(.17 * di, .8, 2.8))
            k = q[np.argsort(b)[:int(np.clip(round(len(q) * .012), 1, 6 if di > 10 else 2))]]
            for t in ('tri', 'bar', 'des'):
                z[t][k] = z[t][k, PI.N // 2][:, None]
            z['des'][k] += np.stack([np.linspace(-.4, .4, PI.N) * g_, np.zeros(PI.N)], -1).astype(F32)
            col[q], col[k] = x, mix(c_(176, 178, 182), c_(226, 232, 240), float(smooth(6, 13, np.float32(di))))
            an[k], z['niv'][q], z['niv'][k] = np.minimum(an[k], g_), 9, 10
        else:
            col[q] = mix(c_(228, 236, 248), x, smooth(4.2, 6.0, b)[:, None])
    return np.clip(col, 0, 255).astype(F32), an


def suyos(banda, no):
    """entre clave y clave, el color de un ojo no se mezcla con el de al lado, y su brillo no parpadea"""
    for z, v0, v1, r in zip(banda.S, banda.va, banda.vi, banda.r):
        q = np.isin(banda.I[z['tri'][:, PI.N // 2]], [k for k, n in enumerate(no) if n[0].startswith('ojo')])
        v0[q] = v1[q] = 0
        r[z['niv'] == 10] = .5


def cara(m, z):
    """una cara de frente no perdona. El sol que roza la piel sigue siendo piel, con su medio tono; las motas de luz sueltas en la pluma se apagan; y los ojos miran (ojos)"""
    no = [n[0] for n in json.loads(str(m['noms']))]
    P = PI._puntos3(m['V'], m['F'], z['tri'], z['bar'])[:, PI.N // 2]
    pi = m['I'][z['tri'][:, PI.N // 2]]
    col, a = z['col'].copy(), np.random.default_rng(11).random(len(pi)).astype(F32)[:, None]
    l = lum(col)
    for n, l0, l1 in (('piel', 126, 186), ('anorak', 120, 176), ('cuello', 96, 140)):
        q = np.nonzero(pi == no.index(n))[0]
        k = smooth(l0, l1, l[q])
        v = np.nonzero(k > .3)[0]
        s = np.arange(0, len(q), 5)                                            # con uno de cada cinco basta para saber qué hay alrededor
        som = s[k[s] < .1]
        if len(som) < 20 or len(v) < 5:
            continue
        i = PI.cKDTree(P[q[som]]).query(P[q], k=14, workers=1)[1]
        base = col[q[som]][i].mean(1) * (.92 + .16 * a[q])                     # de qué color sería sin ese sol
        h = np.zeros(len(q))
        if n == 'piel':
            h[v] = k[v] * (.12 + .88 * smooth(.03, .10, isla(P[q[v]], .007)))   # cuanto más pequeña la mancha, menos se enciende
            d, i = PI.cKDTree(P[q[s]]).query(P[q], k=48, workers=1)
            w = np.exp(-(d / .0075) ** 2) + 1e-7
            h = (w * h[s][i]).sum(1) / w.sum(1)
            col[q] = mix(mix(col[q], base, k[:, None]), c_(240, 184, 140) * (.88 + .22 * a[q]), (.86 * smooth(.06, .92, h))[:, None])
        else:
            h[v] = 1 - smooth(.054, .068, isla(P[q[v]], .009))
            col[q] = mix(col[q], base, h[:, None])
    return ojos(m, z, col)
