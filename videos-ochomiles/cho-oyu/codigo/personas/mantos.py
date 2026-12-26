"""mantos.py — ropa que envuelve: faldas, túnicas y el manto del lama. No sigue el cuerpo como un guante: tiende puentes
entre el brazo y el pecho, cae de lo que más sobresale y ahí se arruga. La forma de partida es la envolvente del cuerpo
a cada altura; después cae de verdad, simulada sobre la figura.
"""
import time

import bpy
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import ConvexHull

from gente import *


def cuerpo_posado(c, c_extra=0.0):
    i = np.unique([k for f in c.G['body'] for k in f])
    m = {int(a): k for k, a in enumerate(i)}
    F = [[m[k] for k in f] for f in c.G['body']]
    V = c.piel(i)
    return i, V + c_extra * normales(V, F), F


def envolvente(P, ys, na, centro, cae=0.10, ancho=0.022):
    """radio de la envolvente convexa de los puntos P a cada altura ys (de arriba abajo) y en cada dirección"""
    th = np.arange(na) / na * 2 * np.pi                                      # 0 = al frente (+z), 90° = a la izquierda del personaje (+x)
    u = np.stack([np.sin(th), np.cos(th)], 1)
    R = np.zeros((len(ys), na))
    for k, y in enumerate(ys):
        q = P[np.abs(P[:, 1] - y) < ancho][:, [0, 2]] - centro(y)
        r = np.zeros(na)
        if len(q) > 6:
            h = ConvexHull(q)
            n, d = h.equations[:, :2], -h.equations[:, 2]
            t = d[None] / np.maximum(u @ n.T, 1e-9)
            t[(u @ n.T) <= 1e-6] = np.inf
            r = np.clip(t.min(1), 0, .9)
        if k:
            r = np.maximum(r, R[k - 1] - cae * abs(ys[k - 1] - y))             # la tela cuelga: no vuelve a meterse
        R[k] = r
    R = gaussian_filter1d(R, 2.0, axis=1, mode='wrap')
    return th, gaussian_filter1d(R, 1.5, axis=0)


def manto(c, p, r, ruta, puntos, arriba, abajo, holgura=0.02, pliegue=None, sujeta=None, na=220, ny=90, cae=0.10, cuadros=36, corta_=None, giro=0.0, **mat):
    """puntos(W, V): qué parte del cuerpo empuja la tela. arriba(th), abajo(th): alturas (m) del borde. pliegue(th, y) → metros hacia fuera"""
    t0 = time.time()
    c.posa(p, 1.0, r)
    i, V, F = cuerpo_posado(c)
    q = V[puntos(c.W[i], V)]
    eje = lambda y: np.array((c.punto('spine03')[0], c.punto('spine03')[2])) * (1 - np.clip((1.0 - y) / .4, 0, 1)) + np.array((c.punto('root')[0], c.punto('root')[2])) * np.clip((1.0 - y) / .4, 0, 1)
    ys = np.linspace(q[:, 1].max() + .01, 0.08, 190)
    th, R = envolvente(q, ys, na, eje, cae)
    t = np.linspace(0, 1, ny)[:, None]
    ta, tb = arriba(th - giro)[None], abajo(th - giro)[None]
    Y_ = tb + (ta - tb) * t
    TH = np.broadcast_to(th[None], Y_.shape)
    from scipy.ndimage import map_coordinates
    ri = map_coordinates(R, [np.interp(Y_.ravel(), ys[::-1], np.arange(len(ys))[::-1]), np.broadcast_to(np.arange(na)[None], Y_.shape).ravel()], order=1, mode='nearest').reshape(Y_.shape)
    ri = ri + holgura + (pliegue(TH - giro, Y_, t) if pliegue else 0)
    ce = np.stack([eje(y) for y in Y_.ravel()]).reshape(*Y_.shape, 2)
    P = np.stack([ce[..., 0] + ri * np.sin(TH), Y_, ce[..., 1] + ri * np.cos(TH)], -1).reshape(-1, 3)
    g = np.arange(ny * na).reshape(ny, na)
    Q = np.stack([g[:-1], np.roll(g[:-1], -1, 1), np.roll(g[1:], -1, 1), g[1:]], -1).reshape(-1, 4)
    co = np.stack([(TH - giro + np.pi) % (2 * np.pi) - np.pi, Y_, np.broadcast_to(t, Y_.shape)], -1).reshape(-1, 3)
    if corta_ is not None:
        k = corta_(co)
        Q = Q[~k[Q].any(1)]
    us = np.unique(Q)
    m = np.full(len(P), -1)
    m[us] = np.arange(len(us))
    P, co, Q = P[us], co[us], m[Q]
    sc = vacia()
    ob = nueva('manto', bl(P), Q.tolist())
    if cuadros:
        cu = nueva('cuerpo', bl(V), F)
        cu.modifiers.new('c', 'COLLISION')
        cu.collision.thickness_outer, cu.collision.cloth_friction = 0.004, 25
        k = dict(masa=0.45, tenso=16, dobla=0.5, crece=0.03, calidad=6)
        k.update(mat)
        tela(ob, sujeta(co) if sujeta else (co[:, 2] > .97) * 1.0, fin=cuadros, **k)
        simula(cuadros)
        P = resultado(ob)
    else:
        P = bl(P)
    np.savez(ruta, P=P, F=Q, R=co)
    print('manto', ruta, len(P), f'{time.time() - t0:.0f} s', flush=True)


def bordes(F):
    """los caminos del borde libre de una malla, como listas de índices"""
    from collections import Counter
    e = Counter()
    for f in F:
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            e[(min(a, b), max(a, b))] += 1
    v = {}
    for (a, b), n in e.items():
        if n == 1:
            v.setdefault(a, []).append(b)
            v.setdefault(b, []).append(a)
    sal, vis = [], set()
    for s in v:
        if s in vis:
            continue
        cam, x = [s], s
        vis.add(s)
        while True:
            q = [k for k in v[x] if k not in vis]
            if not q:
                break
            x = q[0]
            vis.add(x)
            cam.append(x)
        sal.append(cam)
    return sorted(sal, key=len, reverse=True)


def ribete(P, N, ancho, alto, tapa=0.5):
    """una tira de tela o piel a lo largo de P (n, 3) con normales N: para solapas, cenefas y fajas"""
    P, N = np.asarray(P, float), np.asarray(N, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    L = np.cross(N, T)
    L /= np.linalg.norm(L, axis=1, keepdims=True) + 1e-9
    s = np.linspace(-1, 1, 11)
    pe = np.sqrt(np.clip(1 - np.abs(s) ** 3, 0, 1))
    V = P[:, None] + L[:, None] * (s * ancho / 2)[None, :, None] + N[:, None] * (alto * pe)[None, :, None]
    n, m = V.shape[:2]
    g = np.arange(n * m).reshape(n, m)
    F = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
    return V.reshape(-1, 3), F.tolist()


def sobre(P, F, pasos, direccion, desde):
    """proyecta un camino de puntos sobre una prenda (en ejes del cuerpo): rayos desde fuera hacia dentro → puntos y normales"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    t = BVHTree.FromPolygons([Vector(q) for q in P], [list(map(int, f)) for f in F])
    A, B = [], []
    for q in pasos:
        d = direccion(q) if callable(direccion) else direccion
        d = np.asarray(d, float) / np.linalg.norm(d)
        h = t.ray_cast(Vector(np.asarray(q) - d * desde), Vector(d))
        if h[0] is not None:
            n = np.array(h[1])
            A.append(np.array(h[0])), B.append(n if n @ d < 0 else -n)
    return np.array(A), np.array(B)


def deblender(P):
    """de los ejes de Blender a los del cuerpo"""
    P = np.asarray(P, float)
    return np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1)
