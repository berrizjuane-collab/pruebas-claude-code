"""piedras.py — piedras de morrena modeladas, puestas al sol y pintadas del natural.

    python3 piedras.py 0 1 2 …      → cache/piedra_<sol>_<k>.npz (las pinceladas, en unidades del radio de la piedra)

Cada piedra se pinta una vez desde la altura de los ojos de quien camina. Luego se reparte por el suelo a la medida que toque.
"""
import os
import sys
import time

import numpy as np

import ropa as HZ
from comun import *

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
CA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'cache')) + '/'
#            hacia dónde va la luz (x derecha, y arriba, z hacia quien mira), fuerza, color, cielo, cuánto cielo
SOLES = dict(a=((.93, -.38, -.20), 4.8, (1.0, .87, .70), (.27, .42, .82), .52),            # el de la apertura: de la izquierda
             m=((-.80, -.50, -.34), 4.6, (1.0, .90, .76), (.27, .42, .82), .55),            # la mañana: de la derecha
             t=((.86, -.30, .42), 4.6, (1.0, .74, .48), (.24, .34, .70), .50))              # la tarde: de la izquierda y por detrás
CUANTAS = 10


def roca(k):
    r = np.random.default_rng(100 + k)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=1.0)
    o = bpy.context.active_object
    V = K.puntos(o).astype(float)
    # cortes planos: la morrena parte la roca, no la redondea
    for _ in range(15):
        n = r.normal(0, 1, 3)
        n /= np.linalg.norm(n)
        d = r.uniform(.50, .86)
        h = V @ n - d
        V -= np.clip(h, 0, None)[:, None] * n * .94
    es = np.array((r.uniform(.95, 1.35), r.uniform(.70, 1.0), r.uniform(.55, .92)))
    V = V * es
    q = np.zeros(len(V))
    for e, a in ((1.6, .10), (3.4, .055), (7.5, .026), (16, .012)):
        G = r.normal(0, 1, (7, 3)) * e
        q += a * sum(np.sin(V @ g + p) for g, p in zip(G, r.random(7) * 6.28)) / 2.2
    V *= (1 + q)[:, None]
    V[:, 2] -= V[:, 2].min() + .22 * es[2]                                   # medio hundida en la grava
    a = r.random() * 6.28
    V[:, :2] = V[:, :2] @ np.array(((np.cos(a), -np.sin(a)), (np.sin(a), np.cos(a))))
    V /= np.abs(V[:, 0]).max()
    o.data.vertices.foreach_set('co', V.astype(np.float32).ravel())
    base = [(.235, .205, .180), (.165, .155, .155), (.330, .285, .235), (.120, .115, .120), (.265, .205, .160)][k % 5]
    ve = sum(np.sin(V @ (r.normal(0, 1, 3) * 5) + p) for p in r.random(4) * 6.28) / 2.4
    C = np.array(base) * (1 + .20 * ve + .10 * r.normal(0, 1, len(V)))[:, None]
    K.colorea(o, np.clip(C, .02, .8))
    K.pon(o, K.material('roca', rug=.86, atributo='tono', brillo=.18, relieve=((9, .05), (30, .02))), 5)
    o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
    return o


def suelta(P, r, m):
    for x, y in P:
        s = r.uniform(.05, .16)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=s, location=(x, y, s * .35))
        o = bpy.context.active_object
        o.scale = (1, r.uniform(.7, 1), r.uniform(.5, .8))
        o.rotation_euler = (0, 0, r.random() * 6)
        K.pon(o, m, 6)


def pinta(k, so):
    import cv2
    import piel as PI
    import motor as MO
    from base import blur, lum
    t0 = time.time()
    HZ.vacia()
    roca(k)
    r = np.random.default_rng(k)
    bpy.ops.mesh.primitive_plane_add(size=60)
    p = bpy.context.active_object
    K.pon(p, K.material('suelo', (.155, .140, .128), .95, brillo=.05), 7)
    d, f, c, ci, kc = SOLES[so]
    HZ.sol(d, f, c, 1.2)
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = (*ci, 1), kc
    W, H, D = 960, 340, 9.0
    HZ.camara((0, 2.5, D), (0, .40, 0), 36 * D / 9.6, W, H)                                        # 100 px por radio
    ru = f'{CA}piedra_{so}_{k}'
    HZ.pases(ru + '.exr', 24)
    T, m, I, Z_ = PI.objetivo(ru + '.exr', 1.0, planos=True)
    gr = np.median(T[(I == 7)][:], 0)
    l = blur(lum(T), 1.2)
    som = (I == 7) & (l < .74 * lum(gr[None])[0])
    m = ((I == 5) | som)
    q, lab, st, ce = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    m = lab == 1 + np.argmax(st[1:, 4])
    pas = [(30, 90, None, .60), (17, 74, 12, .50), (9.5, 60, 11, .40), (5.6, 50, 10.5, .30), (3.4, 42, 10, .20)]
    tr, C = PI.pinta(T, m, 3 + k, pases=pas)
    ori = np.array((W / 2, H / 2 + .40 * 100 * .965))                                            # el pie de la piedra
    z = MO.junta(*tr)
    z['P'] = (z['P'] - ori) / 100.0
    z['w0'] = z['w1'] = z['w0'] / 100.0
    c = MO.centro(z)
    np.savez(ru + '.npz', **z, gris=gr)
    os.remove(ru + '.exr')
    im = np.where(m[..., None], C.reshape(H, 2, W, 2, 3).mean((1, 3)), gr)
    print(k, so, len(z['cnt']), 'trazos', f'{time.time() - t0:.0f} s', flush=True)
    return im


if __name__ == '__main__':
    import cv2
    a = sys.argv[1:]
    for so in a[0]:
        v = [pinta(int(k), so) for k in a[1:]]
        cv2.imwrite(f'{CA}piedras_{so}_{a[1]}.jpg', np.clip(np.vstack(v), 0, 255)[..., ::-1])
