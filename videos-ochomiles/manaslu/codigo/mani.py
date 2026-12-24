"""mani.py — el muro mani: lajas talladas con Om mani padme hum, piedra sobre piedra, en 3D.

Sale de aquí la imagen que luego pinta el pincel. Todo es geometría hecha a mano: ni fotos ni modelos ajenos.
    python mani.py W H salida.npz [muestras]      → color, profundidad y normales con la cámara del paisaje
"""
import os
import sys

import bpy
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
MANTRA = 'ཨོཾ་མ་ཎི་པདྨེ་ཧཱུྃ'
OJO, F, HOR = 1.50, 1520 / 1920, 0.790            # altura del ojo (m); focal en anchos de cuadro; línea del horizonte


def ruido(x, y, f, seed, octv=4):
    """fBm de valor sobre puntos sueltos, 0..1"""
    r = np.random.default_rng(seed)
    t, a, n = 0.0, 1.0, 0.0
    for i in range(octv):
        g = r.random((64, 64)).astype(np.float32)
        u, v = (np.asarray(x) * f * 2 ** i + 17.3) % 64, (np.asarray(y) * f * 2 ** i + 5.1) % 64
        i0, j0 = np.floor(v).astype(int) % 64, np.floor(u).astype(int) % 64
        fu, fv = u - np.floor(u), v - np.floor(v)
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        i1, j1 = (i0 + 1) % 64, (j0 + 1) % 64
        t = t + a * ((g[i0, j0] * (1 - fu) + g[i0, j1] * fu) * (1 - fv) + (g[i1, j0] * (1 - fu) + g[i1, j1] * fu) * fv)
        n += a
        a *= 0.5
    return t / n


def talla(w, h, seed, filas):
    """mapa 0..1 del relieve: las sílabas en resalte dentro de un marco, como se tallan de verdad"""
    r = np.random.default_rng(seed)
    K = 900
    W, H = int(w * K), int(h * K)
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    alto = H * 0.80 / filas
    partes = {1: [MANTRA], 2: ['ཨོཾ་མ་ཎི་', 'པདྨེ་ཧཱུྃ'], 3: ['ཨོཾ་མ་', 'ཎི་པདྨེ་', 'ཧཱུྃ']}[filas]
    for i, p in enumerate(partes):
        tam = 400
        f = ImageFont.truetype(os.path.join(AQUI, 'fuentes', 'NotoSerifTibetan.ttf'), tam)
        b = d.textbbox((0, 0), p, font=f)
        k = min(W * 0.84 / (b[2] - b[0]), alto * 0.96 / (b[3] - b[1]))
        f = ImageFont.truetype(os.path.join(AQUI, 'fuentes', 'NotoSerifTibetan.ttf'), int(tam * k))
        b = d.textbbox((0, 0), p, font=f)
        d.text((W / 2 - (b[0] + b[2]) / 2, H * 0.10 + alto * (i + 0.5) - (b[1] + b[3]) / 2), p, font=f, fill=255, stroke_width=max(1, int(alto * 0.018)), stroke_fill=255)
    a = np.asarray(im, np.float32) / 255
    # la mano que talla: las líneas tiemblan un poco
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = ((ruido(xx / K, yy / K, 9, seed + k, 2) - 0.5).astype(np.float32) * K * 0.014 for k in (1, 2))
    a = cv2.remap(a, xx + dx, yy + dy, cv2.INTER_LINEAR)
    return cv2.GaussianBlur(a, (0, 0), 2.2)


def malla_obj(nom, V, F, col, mat):
    me = bpy.data.meshes.new(nom)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel())
    F = np.asarray(F, np.int32)
    me.loops.add(F.size)
    me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', np.arange(0, F.size, F.shape[1], dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    c = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT')
    c.data.foreach_set('color', np.c_[np.asarray(col, np.float32), np.ones(len(V), np.float32)].ravel())
    me.materials.append(mat)
    me.validate()
    return me


def piedra_mat():
    m = bpy.data.materials.new('piedra')
    m.use_nodes = True
    n = m.node_tree
    b = n.nodes['Principled BSDF']
    a = n.nodes.new('ShaderNodeVertexColor')
    a.layer_name = 'col'
    n.links.new(a.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.92
    return m


PIZ, GRI, OCR, LIQ, ALB = (np.array(c, float) for c in ((.115, .135, .175), (.33, .315, .285), (.40, .33, .25), (.56, .40, .10), (.62, .62, .58)))


def tono(x, y, seed, base):
    """color de una piedra: veta, mugre y líquenes (dorado, blanco y verdoso)"""
    r = np.random.default_rng(seed)
    n = ruido(x, y, 5, seed + 3)[..., None]
    c = base * (0.72 + 0.60 * n)
    for col, q, f in ((ALB, .68, 11), (LIQ, .71, 8), (np.array((.13, .15, .12)), .60, 6)):
        k = ruido(x, y, f, seed + int(f * 7), 4)
        c = c + (col * (0.8 + 0.4 * n) - c) * (np.clip((k - q - r.uniform(-.04, .07)) / 0.05, 0, 1) * 0.80)[..., None]
    return c


def laja(w, h, g, seed, filas, mat, fino=1.0):
    """una laja tallada: contorno irregular, canto gastado y el mantra en resalte. Cara hacia -y, apoyada en z=0"""
    r = np.random.default_rng(seed)
    nr, na = int(110 * fino), int(330 * fino)
    th = np.linspace(0, 2 * np.pi, na, endpoint=False)
    p = r.uniform(3.0, 9.0)
    e = (np.abs(np.cos(th)) ** p + np.abs(np.sin(th)) ** p) ** (-1 / p)
    e = e * (1 + 0.10 * (ruido(np.cos(th) + 2, np.sin(th) + 2, 1.7, seed) - 0.5) + 0.035 * (ruido(np.cos(th) + 2, np.sin(th) + 2, 9, seed + 1) - 0.5))
    ox, oz = np.cos(th) * e * w / 2, np.sin(th) * e * h / 2
    for k in range(7):                                                    # esquinas partidas
        a = r.uniform(0, 2 * np.pi)
        m, c = np.array((np.cos(a), np.sin(a))), r.uniform(.80, 1.05)
        q = np.clip((ox / w * 2 * m[0] + oz / h * 2 * m[1]) - c, 0, None) * .9
        ox, oz = ox - q * m[0] * w / 2, oz - q * m[1] * h / 2
    oz = np.maximum(oz, -h / 2 * 0.97)
    rr = np.concatenate([np.linspace(0.004, 0.93, nr - 14), 0.93 + 0.07 * np.sin(np.linspace(0, np.pi / 2, 15)[1:])])
    X, Z = rr[:, None] * ox, rr[:, None] * oz
    T = talla(w, h, seed, filas)
    k = 900
    tx = cv2.remap(T, ((X + w / 2) * k).astype(np.float32), ((h / 2 - Z) * k).astype(np.float32), cv2.INTER_LINEAR, borderValue=0)
    R = np.broadcast_to(rr[:, None], X.shape)
    borde = np.clip((R - 0.90) / 0.02, 0, 1)                              # el marco que se deja sin rebajar
    marco = np.maximum(borde, np.zeros_like(R))
    alto = np.maximum(tx, marco)
    n1, n2 = ruido(X + 3, Z + 3, 6, seed + 11), ruido(X + 3, Z + 3, 60, seed + 12, 3)
    Y = -(g / 2) * np.clip(1 - np.clip((R - 0.93) / 0.07, 0, 1) ** 2, 0, 1) - 0.012 * alto + 0.024 * (n1 - 0.5) + 0.0050 * (n2 - 0.5)
    base = [PIZ * 1.3, GRI * .85, OCR * .62, PIZ * 1.8, GRI * .6][r.integers(5)] * r.uniform(.8, 1.15)
    C = tono(X + 3, Z + 3, seed, base)
    C = C * (1 - 0.50 * (1 - alto))[..., None]
    C = C + (ALB * 0.92 - C) * (0.66 * tx * (.75 + .5 * n1))[..., None]                     # las sílabas, repasadas con cal, gastadas a trozos
    # atrás: un anillo que cierra
    V = np.stack([X, Y, Z + h / 2], -1).reshape(-1, 3)
    col = C.reshape(-1, 3)
    n = len(rr)
    q = np.arange((n - 1) * na).reshape(n - 1, na)
    F = np.stack([q, np.roll(q, -1, 1), np.roll(q, -1, 1) + na, q + na], -1).reshape(-1, 4)
    a = len(V)
    V = np.vstack([V, np.c_[ox * .97, np.full(na, g / 2), oz * .97 + h / 2]])
    col = np.vstack([col, np.repeat((base * .5)[None], na, 0)])
    u = np.arange(na)
    F = np.vstack([F, np.stack([(n - 1) * na + u, (n - 1) * na + np.roll(u, -1), a + np.roll(u, -1), a + u], -1)])
    return malla_obj('laja', V, F, np.clip(col, 0, 1), mat)


def canto(seed, mat):
    """una piedra de las que sostienen: plana, con el filo comido. Tamaño unidad en x, y, z"""
    r = np.random.default_rng(seed)
    n = 34
    u = np.linspace(-1, 1, n)
    Vs, Fs, o = [], [], 0
    for ej in range(3):
        for sg in (-1, 1):
            a, b = np.meshgrid(u, u)
            p = np.zeros((n, n, 3))
            p[..., ej], p[..., (ej + 1) % 3], p[..., (ej + 2) % 3] = sg, a, b
            q = np.arange(n * n).reshape(n, n)
            f = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4)
            Fs.append((f if sg > 0 else f[:, ::-1]) + o)
            Vs.append(p.reshape(-1, 3))
            o += n * n
    V, F = np.vstack(Vs), np.vstack(Fs)
    pp = 9.0
    V = V / (np.abs(V) ** pp).sum(1, keepdims=True) ** (1 / pp)
    # la laja se rompe por planos: se recorta con cortes al azar y se deja el canto vivo
    for k in range(15):
        m = r.normal(0, 1, 3) * (1, 1, .55)
        m /= np.linalg.norm(m)
        c = r.uniform(.80, 1.12)
        V -= np.clip(V @ m - c, 0, None)[:, None] * m * .92
    d = np.zeros(len(V))
    for k, (f, a) in enumerate(((1.1, .20), (4.0, .07), (11.0, .05))):
        d += a * (ruido(V[:, 0] + 2 + V[:, 2] * .7, V[:, 1] + 2 - V[:, 2] * .6, f, seed + k, 2) - .5)
    # capas de pizarra en el canto
    cap = ruido(V[:, 2] * 3 + 9, V[:, 0] * .25 + V[:, 1] * .25 + 4, 2.6, seed + 40, 2) - .5
    V = V * (1 + d)[:, None] * 0.5
    V[:, :2] *= (1 + .16 * cap)[:, None]
    base = [PIZ * 1.5, GRI * .62, GRI * .8, OCR * .55, PIZ * 1.9][r.integers(5)] * r.uniform(.70, 1.2)
    C = tono(V[:, 0] + V[:, 2] + 3, V[:, 1] - V[:, 2] + 3, seed, base)
    return malla_obj('canto', V, F, np.clip(C, 0, 1), mat)


def pon(me, loc, rot=(0, 0, 0), esc=(1, 1, 1)):
    o = bpy.data.objects.new('o', me)
    o.location, o.rotation_euler, o.scale = loc, rot, esc
    bpy.context.scene.collection.objects.link(o)
    return o


def xm(y):
    """por dónde va la cara del muro que da al camino: se curva hacia la izquierda, para meterse bajo la montaña"""
    return 1.42 - 0.0019 * np.clip(y, 0, None) ** 2


def giro(y):
    return float(np.arctan(0.0038 * max(y, 0)))


def alto_suelo(x, y):
    return 0.10 * (ruido(x + 40, y + 40, .22, 5, 3) - .5) + 0.05 * (ruido(x + 40, y + 40, 1.4, 6, 3) - .5) - 0.035 * np.exp(-((x - xm(y) + 1.55) / .5) ** 2)


def escena(largo=62, y0=0.0, limpia=True):
    if limpia:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine, sc.cycles.device, sc.cycles.use_denoising = 'CYCLES', 'CPU', True
    sc.view_settings.view_transform = 'Standard'
    mat = piedra_mat()
    r = np.random.default_rng(1956)
    cant = [canto(100 + i, mat) for i in range(26)]
    # el cuerpo del muro: hiladas de piedra plana
    z, hil = 0.0, []
    while z < 1.72:
        hil.append((z, r.uniform(.085, .17)))
        z += hil[-1][1] * .93
    for z, h in hil:
        y = y0 + 0.6 + r.uniform(0, .4)
        while y < largo:
            l = r.uniform(.24, .66)
            ret = 0.05 * z / 1.7
            pon(cant[r.integers(26)], (xm(y) + .30 + ret + r.uniform(-.035, .035), y + l / 2, z + h / 2),
                (r.normal(0, .035), r.normal(0, .05), giro(y) + r.normal(0, .05)), (r.uniform(.60, .72), l * 1.06, h * 1.16))
            y += l
    # la espalda, para que no se vea el cielo a través
    for y in np.arange(y0 + .5, largo, 1.0):
        pon(cant[int(y) % 26], (xm(y) + .95, y + .5, .84), (0, 0, giro(y)), (.95, 1.2, 1.76))
    # las lajas talladas: tres filas apoyadas; las de cerca, de verdad; las de lejos, repetidas
    cerca, lejos = [], [laja(r.uniform(.42, .72), r.uniform(.40, .62), .06, 900 + i, int(r.integers(1, 4)), mat, .45) for i in range(12)]
    s = 0
    for z0, hm, hM, inc in ((0.02, .56, .78, .20), (.78, .40, .54, .17), (1.70, .34, .60, .10)):
        y = y0 + 1.35 + r.uniform(0, .3)
        while y < largo:
            w, h = r.uniform(.44, .86) * (.85 if z0 > .5 else 1), r.uniform(hm, hM)
            if y < 12:
                fl = 1 if w / h > 1.45 else 2 if w / h > .85 else 3
                me, e = laja(w, h, r.uniform(.05, .085), 300 + s, fl, mat, 1.0 if y < 5 else .7), (1, 1, 1)
                s += 1
            else:
                me = lejos[r.integers(12)]
                e = (w / .57, 1.1, h / .51)
            sale = .105 if z0 < .5 else .055 if z0 < 1.2 else -.12
            pon(me, (xm(y) - sale - inc * h * .45 + (.30 if z0 > 1.5 else 0) * r.random(), y + w / 2, z0), (-(inc + r.normal(0, .035)), r.normal(0, .045), giro(y) - np.pi / 2 + r.normal(0, .06)), e)
            y += w * r.uniform(.92, 1.10) + (r.uniform(.1, .9) if z0 > 1.5 else r.uniform(0, .10))
    # el suelo: tierra pisada, piedras sueltas
    nx, ny = 420, 900
    gx = np.linspace(-1, 1, nx)
    gx = np.sign(gx) * np.abs(gx) ** 1.7 * 60
    gy = y0 + 0.5 + np.linspace(0, 1, ny) ** 2.2 * 160
    X, Y = np.meshgrid(gx, gy)
    Z = alto_suelo(X, Y)
    n = ruido(X + 60, Y + 60, .9, 21)[..., None]
    n2 = ruido(X + 60, Y + 60, 5.0, 22)[..., None]
    sen = np.exp(-((X - xm(Y) + 1.55) / .62) ** 2)[..., None]                     # la senda, gastada de tanta vuelta
    C = (np.array((.17, .165, .125)) * (1 - sen) + np.array((.36, .32, .27)) * sen) * (.62 + .75 * n * (.6 + .8 * n2))
    q = np.arange(nx * ny).reshape(ny, nx)
    pon(malla_obj('suelo', np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4), np.clip(C, 0, 1).reshape(-1, 3), mat), (0, 0, 0))
    for i in range(1500):
        y = 1.6 + 45 * r.random() ** 1.7
        x = xm(y) - (.14 + abs(r.normal(0, .16)) if r.random() < .45 else r.uniform(.3, 9))
        t = r.uniform(.02, .075) * (1.9 if r.random() < .08 else 1)
        if abs(x - xm(y) + 1.55) < .5 and t > .04:
            continue
        pon(cant[r.integers(26)], (x, y, float(alto_suelo(np.array(x), np.array(y))) + t * .18), tuple(r.uniform(-.4, .4, 2)) + (r.uniform(0, 6),), (t * r.uniform(1, 1.8), t * r.uniform(1, 1.6), t * r.uniform(.5, .9)))
    return sc, mat


def camara(W, H):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('cam')
    o = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(o)
    o.location, o.rotation_euler = (0, 0, OJO), (np.pi / 2, 0, 0)
    cam.sensor_width, cam.lens = 36, 36 * F
    cam.sensor_fit = 'HORIZONTAL'
    cam.shift_y = (HOR - 0.5) * H / W
    cam.clip_start, cam.clip_end = .05, 500
    sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100


def luz_alba(sc):
    """antes del sol: un cielo frío que envuelve y, por la izquierda y desde atrás, la claridad que viene"""
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    n = w.node_tree
    bg = n.nodes['Background']
    tc, sx, cr = n.nodes.new('ShaderNodeTexCoord'), n.nodes.new('ShaderNodeSeparateXYZ'), n.nodes.new('ShaderNodeValToRGB')
    n.links.new(tc.outputs['Generated'], sx.inputs[0])
    n.links.new(sx.outputs['Z'], cr.inputs[0])
    n.links.new(cr.outputs[0], bg.inputs[0])
    cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (.62, .60, .56, 1), (.40, .47, .62, 1)
    bg.inputs[1].default_value = 0.85
    a = bpy.data.lights.new('claridad', 'AREA')
    a.energy, a.size, a.color = 1500, 9, (1.0, .84, .62)
    o = bpy.data.objects.new('claridad', a)
    o.location = (-13, -4, 9)
    import mathutils
    o.rotation_euler = (mathutils.Vector((1.5, 9, .6)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)


def rinde(sc, ruta, muestras):
    sc.cycles.samples = muestras
    vl = sc.view_layers[0]
    vl.use_pass_z = vl.use_pass_normal = True
    sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER' if 'OPEN_EXR_MULTILAYER' in sc.render.image_settings.bl_rna.properties['file_format'].enum_items else 'OPEN_EXR'
    sc.render.filepath = ruta
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    W, H, out = int(sys.argv[1]), int(sys.argv[2]), os.path.abspath(sys.argv[3])
    sc, _ = escena()
    camara(W, H)
    luz_alba(sc)
    try:
        sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
    except Exception:
        pass
    rinde(sc, out, int(sys.argv[4]) if len(sys.argv) > 4 else 24)
