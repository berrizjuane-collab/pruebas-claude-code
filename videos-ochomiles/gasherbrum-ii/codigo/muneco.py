"""muneco.py — gente que no anda en ciclo: unas cuantas posturas, y a cada instante la mezcla que toque."""
import numpy as np

import andar as AN
import piel as PI
import raster as RA
from base import F32


class Muneco(AN.Banda):
    """cajon: {clave pintada: (malla, trazos)} · fila: [(t, clave)] · posturas: {nombre: V} (la primera es la base) · mezcla(t) → {nombre: cuánto}"""

    def __init__(self, cajon, fila, posturas, mezcla):
        super().__init__(cajon, fila)
        n = list(posturas)
        self.B0 = posturas[n[0]].astype(F32)
        self.D = {k: (posturas[k] - self.B0).astype(F32) for k in n[1:]}
        self.mezcla = mezcla

    def malla(self, t):
        T = self.t
        k = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, max(len(T) - 2, 0)))
        u = float(np.clip((t - T[k]) / max(T[min(k + 1, len(T) - 1)] - T[k], 1e-6), 0, 1)) if len(T) > 1 else 0.0
        V = self.B0
        for n, w in self.mezcla(t).items():
            if w and n in self.D:
                V = V + self.D[n] * np.float32(w)
        return k, u, V


def _sitio(z, V, F):
    return PI._puntos3(V, F, z['tri'], z['bar'])[:, PI.N // 2]


def injerta(base, *otras, umbral=.030, hueco=.024):
    """la pintura de `base`, y solo donde el cuerpo se ha movido (o donde queda a la vista algo que antes estaba tapado), las pinceladas de `otras`.
    Así, al dar una palmada, cambia la mano y no el cuerpo entero. base y otras: (malla, trazos)"""
    m0, z0 = base
    F, I = m0['F'], m0['I']
    V0 = RA.cuerpo(m0['V']).astype(F32)
    c0, i0 = _sitio(z0, V0, F), I[z0['tri'][:, PI.N // 2]]
    movida, partes = np.zeros(len(c0), bool), []
    for m1, z1 in otras:
        V1 = RA.cuerpo(m1['V']).astype(F32)
        movida |= np.linalg.norm(_sitio(z0, V1, F) - c0, axis=1) > umbral
        c1, i1 = _sitio(z1, V0, F), I[z1['tri'][:, PI.N // 2]]
        mv = np.linalg.norm(_sitio(z1, V1, F) - c1, axis=1) > umbral
        d, _ = PI.cKDTree(c0 + 50.0 * i0[:, None]).query(c1 + 50.0 * i1[:, None], workers=1)
        q = np.nonzero(mv | (d > hueco))[0]
        k = float(z1['z0']) / float(z0['z0']) * float(z0['f0']) / float(z1['f0'])
        o = {c: z1[c][q].copy() for c in z1 if np.ndim(z1[c])}
        o['w'], o['des'] = o['w'] * np.float32(k), o['des'] * np.float32(k)
        partes.append(o)
    q = np.nonzero(~movida)[0]
    a = {c: z0[c][q] for c in z0 if np.ndim(z0[c])}
    out = {c: np.concatenate([a[c]] + [p[c] for p in partes]) for c in a}
    out['z0'], out['f0'] = z0['z0'], z0['f0']
    V = np.mean([RA.cuerpo(m['V']) for m, _ in otras], 0) if len(otras) > 1 else otras[0][0]['V']
    return dict(m0, V=V if len(otras) == 1 else m0['V']), out


def de_quien(malla, trazos):
    """de qué objeto es cada pincelada (nombre), por el sitio que ocupa en la malla"""
    import json
    noms = json.loads(str(malla['noms']))
    fin = np.cumsum([n[2] for n in noms])
    v = malla['F'][trazos['tri'][:, PI.N // 2], 0]
    return np.array([n[0] for n in noms])[np.searchsorted(fin, v, 'right')]


def V_(ruta):
    return RA.cuerpo(np.load(ruta + '.npz')['V']).astype(F32)


def golpea(t, golpes, antes=.13, despues=.17, alto=1.0):
    """una mano: 1 = abajo, tocando; 0 = arriba. golpes: instantes en que toca. Baja deprisa y rebota"""
    g = np.asarray(golpes, float)
    if not len(g):
        return 0.0
    w = 0.0
    i = np.searchsorted(g, t)
    if i < len(g):
        d = g[i] - t                                          # lo que falta para el próximo
        a = min(antes, .62 * (g[i] - g[i - 1]) if i else antes)
        w = max(w, float(np.clip(1 - d / a, 0, 1)) ** 2.2)
    if i:
        d = t - g[i - 1]
        w = max(w, float(np.clip(1 - max(d - .015, 0) / despues, 0, 1)) ** 1.5)
    return w * alto
