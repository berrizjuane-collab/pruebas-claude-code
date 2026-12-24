"""maniqui.py — vista rápida de una pose, en maniquí vestido de gris, antes de coser nada: python3 maniqui.py buhl salida.png"""
import importlib, sys
mod, out = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], 'nada'] + sys.argv[3:]
M = importlib.import_module(mod)
from gente import *
import ropa as HZ
sc = vacia()
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.4, 0.45, 0.6, 1)
sol((-0.4, -0.7, -0.5), 3.0, (1, .95, .9))
for q, f in M.QUE.items():
    c = Cuerpo(M.formas(q) if hasattr(M, 'formas') else M.QUIEN[q]['formas'])
    c.nombre = q
    f(c)
    for g, col in (('body', (.55, .5, .48)), ('helper-tights', (.25, .28, .35))):
        i, F = recorta(c.V, c.G[g], M.fuera(c.V) if hasattr(M, 'fuera') else np.zeros(len(c.V), bool))
        K.pon(nueva(g, bl(c.piel(i) + (0.004 * normales(c.piel(i), F) if g != 'body' else 0)), F), K.material(g, col, 0.9), 1)
    print(q, 'cabeza', c.punto('head').round(2), 'hombros', c.punto('upperarm01.L').round(2), c.punto('upperarm01.R').round(2), 'rodillas', c.punto('lowerleg01.L').round(2), c.punto('lowerleg01.R').round(2))
if hasattr(M, 'atrezo'):
    M.atrezo()
camara(**M.CAM, W=960, H=540)
HZ.pinta_en(out, 16)
