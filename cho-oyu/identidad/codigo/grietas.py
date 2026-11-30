#!/usr/bin/env python3
"""Red de grietas de la costra de sal para la demo de la página (etapa 3): un Voronoi recortado a la caja, con
cada arista ordenada por su distancia a un punto de origen, para que la red «crezca» desde ahí.

    python3 grietas.py > ../propuestas/recursos/grietas.json
"""
import json
import numpy as np
from scipy.spatial import Voronoi

W, H = 640.0, 300.0
rng = np.random.default_rng(1954)
pts = rng.random((46, 2)) * [W, H]
espejo = np.concatenate([pts, pts * [-1, 1], pts * [1, -1], [2 * W, 0] + pts * [-1, 1], [0, 2 * H] + pts * [1, -1]])
vor = Voronoi(espejo)
origen = np.array([W * 0.42, H * 0.55])
segs = []
for a, b in vor.ridge_vertices:
    if a < 0 or b < 0:
        continue
    p, q = vor.vertices[a], vor.vertices[b]
    if not (0 <= p[0] <= W and 0 <= p[1] <= H and 0 <= q[0] <= W and 0 <= q[1] <= H):
        continue
    if np.linalg.norm(p - origen) > np.linalg.norm(q - origen):
        p, q = q, p
    # un leve quiebro a mitad de arista: las grietas reales no son rectas
    m = (p + q) / 2 + rng.normal(0, 3.5, 2)
    d = float(np.linalg.norm(p - origen))
    segs.append(dict(d=round(d, 1), p=f'M{p[0]:.1f},{p[1]:.1f} Q{m[0]:.1f},{m[1]:.1f} {q[0]:.1f},{q[1]:.1f}',
                     l=round(float(np.linalg.norm(q - p)) * 1.05, 1)))
segs.sort(key=lambda s: s['d'])
print(json.dumps(dict(w=W, h=H, origen=origen.round(1).tolist(), segs=segs)))
