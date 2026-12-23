"""cumbre.py — 3 de julio de 1953, al anochecer: el piolet clavado en la última nieve, con su sombra.

    python3 cumbre.py monta ../../salida/cumbre.exr W H muestras
"""
import sys

from alpinista import *

PIE = np.array((0.30, -0.30, 0.0))
EJE = np.array((0.055, 1.0, 0.030))


def forma(x, z):
    """la última joroba de nieve: cae por todos lados"""
    return -0.050 * (x - 0.1) ** 2 - 0.115 * np.maximum(-z - 0.1, 0) ** 1.7 - 0.02 * np.maximum(z, 0) ** 1.4 - 0.10 * np.maximum(-x - 0.9, 0) ** 1.6


CAM = dict(ojo=(-0.05, 0.52, 1.95), mira=(-0.05, 0.33, 0.0), foco=33)


def monta(W, H, ruta, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (0.20, 0.27, 0.62, 1), 0.42
    m = []
    for k in range(11):                                                         # la huella: llega desde abajo y se para a un paso del piolet
        t = 0.24 * k
        m.append((-0.34 - 0.30 * t + 0.080 * (-1) ** k, 0.02 + 0.62 * t, 0.046, 0.115, -0.42, 0.042))
    m += [(-0.17, 0.02, 0.046, 0.115, 0.9, 0.042), (-0.20, -0.17, 0.046, 0.115, 1.1, 0.040)]
    K.nieve(0.0, m, [], (), x=(-3.4, 3.4), z=(-2.6, 1.75), paso=0.0095, forma=forma, seed=53, rug=0.30)
    e = EJE / np.linalg.norm(EJE)
    K.piolet(PIE, e, (0.80, 0, 0.62))
    sol((-0.50, -0.185, 0.85), 5.4, (1.0, 0.54, 0.26), 0.6)                       # el sol, ya en el horizonte, detrás y a la derecha
    camara(**CAM, W=W, H=H)
    from bpy_extras.object_utils import world_to_camera_view
    import mathutils
    bpy.context.view_layer.update()
    pr = lambda q: (lambda p: (p.x, 1 - p.y))(world_to_camera_view(sc, sc.camera, mathutils.Vector(bl(q))))
    np.save('../../salida/cumbre_eje.npy', np.array([pr(PIE + e * 0.30), pr(PIE + e * 0.875)]))
    pases(ruta, muestras)


if __name__ == '__main__':
    monta(int(sys.argv[3]), int(sys.argv[4]), sys.argv[2], int(sys.argv[5]))
