"""copas.py — la mesa del lodge desde el techo: seis copas en corro y un hueco en medio.

Cada expedición que se retira es una copa que se da la vuelta. En la mesa: x a la derecha y hacia abajo en pantalla, como en madera.py.

    python copas.py mesa                 la mesa vacía, 1920×1080 → salida/co_mesa.exr
    python copas.py todas 0,0,0,0,0,0 n  las seis, cada una en su estado → salida/co_todas.exr
    python copas.py vuelta 0,1,2 [n]     lo que cambia con cada copa, en el aire y boca abajo → salida/cg_<copa>_<k>.exr
"""
import os
import sys
import time

sys.path.insert(0, '..')
from lodge import *
import madera as MD
SA = os.path.abspath('../../salida') + '/'

ALTO_C = 1.30                                                                     # la cámara, a esa altura sobre la mesa
F_C = MD.PXM * ALTO_C
CORRO, N_C = .128, 6
CENTRO = (1250.0, 540.0)                                                          # dónde cae en pantalla el hueco del medio
ANG = np.radians(-120 + 60 * np.arange(N_C))                                      # la 0, arriba a la izquierda; y siguen con el reloj
SITIO = np.stack([CORRO * np.cos(ANG), CORRO * np.sin(ANG)], 1)                    # x, y de la mesa
ESTADOS = (0, 1, 3, 5, 7, 9, 11)                                                   # los que se calculan: en el aire, a doses
VUELO, POSA = 8, 3                                                                 # cuadros en el aire y cuadros de repiqueteo
EJE_ = ANG + np.array((.5, -.9, .3, 1.1, -.4, .8)) + np.pi / 2
MEDIO_V = .078                                                                     # el centro de giro, medido desde el pie
VENTANA = (-400, -400, 670, 580)                                                    # lo que alcanzan la copa, el vuelo y su sombra, desde su sitio
M_ = lambda x, y, z=0.0: np.array((x, z, y), float)                               # de la mesa (x, y abajo, z arriba) al mundo del cuerpo (y arriba): la pantalla mira hacia abajo


def centro_px(i):
    return np.array(CENTRO) + SITIO[i] * MD.PXM


def ventana(i):
    """→ x0, y0, x1, y1 del recorte de la copa i, en el cuadro"""
    x, y = np.round(centro_px(i)).astype(int)
    a, b, c, d = VENTANA
    return max(x + a, -20) // 2 * 2, max(y + b, -20) // 2 * 2, min(x + c, 1940) // 2 * 2, min(y + d, 1100) // 2 * 2


def rota(eje, g):
    k = np.array((np.cos(eje), 0, np.sin(eje)))
    a = np.radians(g)
    K_ = np.array(((0, -k[2], k[1]), (k[2], 0, -k[0]), (-k[1], k[0], 0)))
    return np.eye(3) + np.sin(a) * K_ + (1 - np.cos(a)) * K_ @ K_


def estado(i, k):
    """k: 0 de pie; 1..VUELO en el aire; después, boca abajo. → giro y sitio del pie"""
    P = M_(*SITIO[i])
    if k == 0:
        return np.eye(3), P, True
    a = .144 - MEDIO_V
    if k <= VUELO:
        u = k / (VUELO + 1)
        s = u * u * (3 - 2 * u)
        g, h = 180 * (.35 * u + .65 * s), MEDIO_V * (1 - s) + a * s + .115 * 4 * u * (1 - u)
        de = np.zeros(3)
    else:
        q = k - VUELO - 1
        g = 180 + (6.0, -3.0, 0)[min(q, 2)]
        h = a + .026 * np.sin(np.radians(abs(g - 180)))
        de = np.zeros(3)
    R = rota(EJE_[i], g)
    return R, P + (0, h, 0) - R @ np.array((0, MEDIO_V, 0)) + de, False


def escena(estados):
    vacia()
    bg = bpy.context.scene.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.30, .34, .44, 1), .20
    # la ventana, arriba a la izquierda; el resplandor de la estufa, abajo a la derecha
    area((-1.02, .92, -.86), (.02, .0, .02), .15, 44, (1.0, .90, .74))
    area((-.95, .80, -.80), (.02, .0, .02), .85, 5.5, (.72, .84, 1.0))
    area((1.10, .50, .72), (.0, .0, .0), .40, 6.5, (1.0, .50, .22))
    for o in bpy.context.scene.objects:
        if o.type == 'LIGHT':
            o.visible_transmission = False
    # los cuarterones de la ventana: solo existen en el brillo del vidrio
    for a in (-.36, .0, .36):
        for b in (0, 1):
            o = nueva('suelo', bl(np.array([(-1.15 + a * .7, .50 + b * .40, -.95 - a * .7), (-1.15 + (a + .28) * .7, .50 + b * .40, -.95 - (a + .28) * .7), (-1.15 + (a + .28) * .7, .84 + b * .40, -.95 - (a + .28) * .7), (-1.15 + a * .7, .84 + b * .40, -.95 - a * .7)])), [[0, 1, 2, 3]], False)
            mm = bpy.data.materials.new('panel')
            mm.use_nodes = True
            nn = mm.node_tree
            nn.nodes.clear()
            e_, s_ = nn.nodes.new('ShaderNodeEmission'), nn.nodes.new('ShaderNodeOutputMaterial')
            e_.inputs['Color'].default_value, e_.inputs['Strength'].default_value = (.80, .90, 1.0, 1), 17
            nn.links.new(e_.outputs[0], s_.inputs[0])
            o.data.materials.append(mm)
            o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_transmission = False
    # la mesa, con su veta
    ruta = os.path.abspath('../../cache/veta.png')
    if not os.path.exists(ruta):
        import cv2
        C, _, _ = MD.veta(*MD.ventana(0, 0, MD.PXM, 2700, 1700))
        cv2.imwrite(ruta, (65535 * np.clip(C, 0, 1)).astype(np.uint16)[..., ::-1])
    im = bpy.data.images.load(ruta)
    im.colorspace_settings.name = 'Non-Color'
    hx, hy = 1350 / MD.PXM, 850 / MD.PXM
    o = nueva('mesa', bl(np.array([M_(-hx, hy), M_(hx, hy), M_(hx, -hy), M_(-hx, -hy)])), [[0, 1, 2, 3]], False)
    uv = o.data.uv_layers.new(name='uv')
    uv.data.foreach_set('uv', np.array([(0, 0), (1, 0), (1, 1), (0, 1)], np.float32).ravel())
    m = K.material('mesa', rug=.44, brillo=.42)
    nt = m.node_tree
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image, t.interpolation = im, 'Cubic'
    nt.links.new(t.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    bu, rg = nt.nodes.new('ShaderNodeBump'), nt.nodes.new('ShaderNodeRGBToBW')
    bu.inputs['Distance'].default_value, bu.inputs['Strength'].default_value = .0012, .35
    nt.links.new(t.outputs[0], rg.inputs[0]); nt.links.new(rg.outputs[0], bu.inputs['Height']); nt.links.new(bu.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal'])
    K.pon(o, m, 13)
    for i, k in estados.items():
        R, T, llena = estado(i, k)
        copa(T, R, f'copa{i}', lleno=.0735 if llena else 0, idx=7)
    vi = bpy.data.materials.get('vidrio')
    if vi:                                                                             # vidrio de lodge, algo verdoso: que se vea contra la madera
        vi.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.80, .90, .88, 1)


def camara_c(W, H, x, y):
    """de arriba abajo, con el encuadre centrado en el píxel (x, y) del cuadro de 1080p"""
    a = W
    cx, cy = (CENTRO[0] - x) / a, (y - CENTRO[1]) / a
    o = camara((0, ALTO_C, 0), (0, 0, 1e-7), F_C / a * 36, W, H, corr=(-cx, -cy))
    import mathutils
    o.rotation_euler = mathutils.Euler((0, 0, 0))                                       # mirando al suelo, con la x a la derecha y la y del mundo del cuerpo, hacia abajo
    return o


def saca(ruta, mu):
    sc = bpy.context.scene
    im = sc.render.image_settings
    if hasattr(im, 'media_type'):
        im.media_type = 'IMAGE'
    im.file_format, im.color_depth = 'OPEN_EXR', '16'
    sc.cycles.samples, sc.cycles.max_bounces, sc.cycles.transmission_bounces = mu, 10, 10
    sc.cycles.caustics_refractive = sc.cycles.caustics_reflective = True
    sc.cycles.blur_glossy = .6
    sc.render.film_transparent = False
    sc.render.filepath = os.path.abspath(ruta)
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    t0 = time.time()
    if sys.argv[1] == 'mesa':
        escena({})
        camara_c(1920, 1080, 960, 540)
        saca(SA + 'co_mesa.exr', 32)
    elif sys.argv[1] == 'todas':                                                           # las seis, para ver el encuadre
        escena({i: int(k) for i, k in enumerate(sys.argv[2].split(','))})
        camara_c(1920, 1080, 960, 540)
        saca(SA + 'co_todas.exr', int(sys.argv[3]))
    else:
        for i in map(int, sys.argv[2].split(',')):
            for k in ESTADOS[1:]:
                f = SA + f'cg_{i}_{k}.exr'
                if os.path.exists(f):
                    continue
                escena({j: (k if j == i else VUELO + POSA if j < i else 0) for j in range(N_C)})
                x0, y0, x1, y1 = ventana(i)
                camara_c(x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2)
                saca(f, int(sys.argv[3]) if len(sys.argv) > 3 else 64)
    print(sys.argv[1:], f'{time.time() - t0:.0f} s', flush=True)
