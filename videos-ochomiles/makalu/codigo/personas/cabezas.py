"""cabezas.py — estudio de las tres caras: python3 cabezas.py salida.exr W H muestras"""
import sys
from cara import *
import los_tres as T3
import ropa as HZ

if __name__ == '__main__':
    out, W, H, mu = sys.argv[1], *map(int, sys.argv[2:5])
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.20, 0.30, 0.62, 1), 0.55
    for k, q in enumerate(T3.QUIEN):
        c = Cuerpo(T3.QUIEN[q]['formas'])
        p = dict(T3.QUIEN[q]['gesto'])
        p.setdefault('head', []).insert(0, ('g', Y, (24, 0, -24)[k])) if False else None
        p['neck01'] = [('g', Y, (26, -8, -30)[k])]
        c.posa(p)
        c.raiz = np.array(((k - 1) * 0.235, 0, 0)) - (ojo_ref(c) * (0, 1, 1))
        T3.rostro(c, q)
    sol((-0.85, -0.42, -0.42), 4.2, (1.0, 0.78, 0.52), 1.5)
    area((0, -0.9, 0.9), (0, 0, 0), 1.6, 9.0, (1.0, 0.90, 0.80))
    camara((0.0, -0.02, 2.3), (0.0, -0.005, 0), 105, W, H)
    pases(out, mu)
