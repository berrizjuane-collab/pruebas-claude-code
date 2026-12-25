"""dedos.py — una sola vez: de cada punto del molde de los guantes de Moro, si mira al dedo de al lado. Con eso el pintor sabe dónde va la raya entre dedo y dedo, esté la mano como esté.
python dedos.py   →   cache/guante_moro.npz"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.join(AQUI, '..')]
import numpy as np

import cordada as CO
import montanero as MT
from motor import CACHE

if __name__ == '__main__':
    c = CO.crea('moro').c
    m = MT.K.material('guante', (.4, .2, .1), .6)
    out = {}
    for l in 'LR':
        try:
            MT.guante(c, l, m)
        except AttributeError:                                                 # el cuerpo no tiene postura todavía: basta con el molde
            pass
        P = MT._GUANTE[(c.nombre, l)][0]
        an = c.cab[f'finger5-1.{l}'] - c.cab[f'finger2-1.{l}']                 # del índice al meñique
        dist, lat, ade = np.full((5, len(P)), 9.0), np.zeros((5, len(P))), np.zeros((5, len(P)))
        for i in range(1, 6):
            J = [c.cab[f'finger{i}-{j}.{l}'] for j in (1, 2, 3)]
            J.append(J[2] + (J[2] - J[1]) * .95)
            for k in range(3):
                a, b = J[k], J[k + 1]
                L = np.linalg.norm(b - a)
                d = (b - a) / L
                u = (P - a) @ d
                x = P - a - np.outer(np.clip(u, 0 if k else -.012, L if k < 2 else L + .02), d)
                r = np.linalg.norm(x, axis=1)
                o = an - d * (an @ d)
                z = r < dist[i - 1]
                dist[i - 1][z], lat[i - 1][z], ade[i - 1][z] = r[z], (x @ (o / np.linalg.norm(o)) / (r + 1e-9))[z], (k + u / L)[z]
        de, n = dist.argmin(0), np.arange(len(P))
        la, ad, r = lat[de, n], ade[de, n], dist[de, n]
        vecino = (de >= 1) & (((la > 0) & (de < 4)) | ((la < 0) & (de > 1)))
        raja = np.where(vecino & (ad > -.25) & (r < .024), np.clip((np.abs(la) - .60) / .32, 0, 1), 0) * np.clip((ad + .25) / .3, 0, 1)
        out['raja' + l] = raja.astype(np.float32)
    np.savez(CACHE + 'guante_moro.npz', **out)
