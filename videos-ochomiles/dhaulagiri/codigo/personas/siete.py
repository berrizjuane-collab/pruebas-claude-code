"""siete.py — la mesa de la ventana, al ponerse el sol, con siete copas servidas y nadie.

    python siete.py <sol|umbra> <ruta> W H muestras

Dos luces para el mismo cuadro: con el último sol, que entra por la ventana y se queda en el brandy, y sin él. La sombra del monte irá de una a otra.
Ejes: x a la derecha, y arriba desde la mesa, z hacia nosotros desde el cristal. Metros.
"""
import os
import sys

from lodge import *

CAM7 = dict(ojo=(0.0, .34, 1.27), mira=(0.0, .34, 0.0), lente=28.54, corr=(0.0, -.078))
SOL7 = (.50, -.36, .80)                                                                     # hacia dónde va la luz
r_ = np.random.default_rng(77)
FILA = [((k - 3) * .131 + dx, .262 + dz) for k, (dx, dz) in enumerate([(.004, .012), (-.006, -.020), (.008, .016), (0, -.008), (-.009, .022), (.005, -.014), (.002, .010)])]
LLENO7 = (.093, .101, .089, .098, .104, .091, .097)                                       # a ojo, claro


def mesa7():
    """tablas a lo largo de la ventana"""
    m = K.material('mesa', rug=.38, atributo='tono', brillo=.5, relieve=((30, .0016), (240, .0004)), tinte=.12)
    r = np.random.default_rng(6)
    z = np.r_[.035, .035 + np.cumsum(r.uniform(.125, .17, 7))]
    for k in range(len(z) - 1):
        a, b = z[k] + .0012, z[k + 1] - .0012
        nx, nz = 520, max(6, int((b - a) / .004))
        X_, Z_ = np.meshgrid(np.linspace(-1.5, 1.5, nx), np.linspace(a, b, nz))
        f = r.uniform(0, 9, 4)
        ve = np.sin(470 * (Z_ + .010 * np.sin(2.1 * X_ + f[0]) + .004 * np.sin(7 * X_ + f[1])) + f[2]) * .5 + .5
        C = np.array((.205, .108, .054)) * (r.uniform(.74, 1.15) * (.72 + .42 * ve))[..., None]
        y = -.0025 * np.exp(-((Z_ - a) / .004) ** 2) - .0025 * np.exp(-((Z_ - b) / .004) ** 2)
        g = np.arange(nx * nz).reshape(nz, nx)
        F = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
        o = nueva('mesa', bl(np.stack([X_, y, Z_], -1).reshape(-1, 3)), F.tolist())
        K.colorea(o, C.reshape(-1, 3))
        K.pon(o, m, 13)


def marco7():
    ma = K.material('madera', (.120, .064, .035), .50, brillo=.38, relieve=((14, .004), (70, .0012)), tinte=.35)
    cal = K.material('cal', (.62, .585, .52), .95, brillo=.1, relieve=((5, .020), (22, .006), (90, .0015)), tinte=.16)
    I = caja_(0, 1, 0, 1, 0, 1)[1]
    for a in ((-.826, -.778, -.05, 1.0), (.778, .826, -.05, 1.0), (-.826, .826, -.045, .012)):
        bisel(K.pon(nueva('marco', bl(caja_(*a, -.035, .028)[0]), I, False), ma, 11), .007)
    for a in ((-2.2, -.826, -.6, 1.4), (.826, 2.2, -.6, 1.4)):
        K.pon(nueva('muro', bl(caja_(*a, -.06, .20)[0]), I, False), cal, 12)


def fuera7(img, w=5.2):
    V = np.array([(-w, .30 - w * .60, -5.5), (w, .30 - w * .60, -5.5), (w, .30 + w * .526, -5.5), (-w, .30 + w * .526, -5.5)])
    o = nueva('fuera', bl(V), [[0, 1, 2, 3]], False)
    l = o.data.uv_layers.new(name='uv')
    l.data.foreach_set('uv', np.array([(0, 0), (1, 0), (1, 1), (0, 1)], np.float32).ravel())
    m = bpy.data.materials.new('fuera')
    m.use_nodes = True
    n, k = m.node_tree.nodes, m.node_tree.links
    n.clear()
    i, e, s = n.new('ShaderNodeTexImage'), n.new('ShaderNodeEmission'), n.new('ShaderNodeOutputMaterial')
    i.image, i.extension = bpy.data.images.load(os.path.abspath(img)), 'EXTEND'
    e.inputs[1].default_value = 1.35
    k.new(i.outputs[0], e.inputs[0]); k.new(e.outputs[0], s.inputs[0])
    K.pon(o, m, 20)
    o.visible_shadow = o.visible_diffuse = False


def escena7(luz):
    vacia()
    bg = bpy.context.scene.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.19, .20, .34, 1), .16
    area((.0, .75, -.75), (0, .0, .35), 1.5, 9.0, (.56, .60, 1.0))                                   # el cielo que queda
    area((-1.3, .85, 1.5), (0, .05, .3), .8, 2.6, (1.0, .52, .26))                                     # la estufa, detrás de nosotros
    for o in bpy.context.scene.objects:
        if o.type == 'LIGHT':
            o.visible_transmission = o.visible_glossy = False
    if luz == 'sol':
        sol(SOL7, 9.0, (1.0, .60, .27), 1.6)
    marco7()
    mesa7()
    fuera7(CA + ('v_tarde.jpg' if luz == 'sol' else 'v_ocaso.jpg'))
    for k, (x, z) in enumerate(FILA):
        copa((x, 0, z), np.eye(3), f'copa{k}', LLENO7[k], idx=30 + k * 2)


if __name__ == '__main__':
    luz, ruta, W, H, mu = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6])
    escena7(luz)
    sc = bpy.context.scene
    sc.cycles.caustics_refractive = sc.cycles.caustics_reflective = True
    sc.cycles.blur_glossy = .5
    camara(CAM7['ojo'], CAM7['mira'], CAM7['lente'], W, H, corr=CAM7['corr'])
    pases(os.path.abspath(ruta), mu)
