"""piezas.py — lo que se cuelga de las figuras: barba, cuerda de cordones, botellas y máscara de oxígeno; y los pases del render."""
import os

import cv2

from equipo import *
from equipo import _hebras, _mat
from mathutils import Vector


def puno(c, l):
    """el hueco de la mano cerrada y el eje que la atraviesa"""
    s = '.' + l
    q = np.mean([c.pos(f'finger{k}-2{s}') for k in (2, 3, 4, 5)], 0)
    p = np.mean([c.pos(f'finger{k}-1{s}') for k in (2, 3, 4, 5)], 0)
    n = CU.normal_palma(c, l)
    e = c.pos(f'finger2-1{s}') - c.pos(f'finger5-1{s}')
    return .5 * (p + q) + n * .16, e / np.linalg.norm(e)


def cuerda(nom, P, mat, r=.0062, paso=.045, idx=2):
    """cuerda de tres cordones retorcidos: se ve que es cuerda y no un cable"""
    P = np.asarray(P, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    q = np.arange(0, d[-1], paso / 7)
    C = np.stack([np.interp(q, d, P[:, k]) for k in range(3)], -1)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    u = np.cross(T[0], (.31, .87, .2))
    N = []
    for t in T:
        u = u - t * (u @ t)
        u /= np.linalg.norm(u)
        N.append(u)
    N = np.array(N)
    B = np.cross(T, N)
    for k in range(3):
        a = 2 * np.pi * (q / paso + k / 3)
        L = C + r * .56 * (np.cos(a)[:, None] * N + np.sin(a)[:, None] * B)
        V, F = barrido(L, elipse(r * .60, r * .60, 8), N)
        o = E.malla(nom, V, F, mat)
        o.pass_index = idx


def barba(cab, c, n=5200, largo=.030, color=(.10, .062, .036), seed=4):
    """barba de tres semanas, pelo a pelo"""
    p, r, nn = cab['p'], cab['r'], cab['n']
    x, y, z = np.abs(r[:, 0]), r[:, 1], r[:, 2]
    m = np.clip((5.40 + .55 * np.clip(x - .34, 0, 1) - y) / .10, 0, 1) * np.clip((y - 4.66) / .10, 0, 1) * (z > .42) * (x < .78)
    m = np.maximum(m, np.exp(-(((y - 5.265) / .035) ** 2 + (x / .23) ** 4)) * (z > 1.25) * .42)                   # bigote
    m *= 1 - np.exp(-((x / .215) ** 2 + ((y - 5.155) / .058) ** 2) ** 2) * (z > 1.2)                              # los labios, libres
    g = np.random.default_rng(seed)
    i = g.choice(len(p), n, p=m / m.sum())
    R = c.R['head']
    H = []
    for k in i:
        q = p[k] + g.normal(0, .010, 3)
        q = q - nn[k] * ((q - p[k]) @ nn[k])
        d = R @ np.array((np.sign(r[k, 0]) * .25, -1.0, .10)) + g.normal(0, .35, 3) + nn[k] * .55
        d /= np.linalg.norm(d)
        L = largo * g.uniform(.6, 1.5)
        H.append(M(np.array([q, q + d * L * .5 + nn[k] * L * .10, q + d * L + R @ np.array((0, -.012, 0))])))
    return _hebras('barba', H, .00020, _mat('barba', color, .5, brillo=.3)), m


def pases(sal, W, H, muestras):
    """color con alfa e índice de objeto, en un EXR"""
    sc = bpy.context.scene
    sc.view_layers[0].use_pass_object_index = sc.view_layers[0].use_pass_z = True
    r = sc.render
    if os.environ.get('HILOS'):
        r.threads_mode, r.threads = 'FIXED', int(os.environ['HILOS'])
    r.engine, sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 'CYCLES', muestras, True, 6
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent = W, H, 100, True
    im = r.image_settings
    if hasattr(im, 'media_type'):
        im.media_type = 'MULTI_LAYER_IMAGE'
    im.file_format, im.color_depth = 'OPEN_EXR_MULTILAYER', '16'
    sc.view_settings.view_transform = 'Standard'
    r.filepath = sal
    bpy.ops.render.render(write_still=True)


def corre(P, n=200, s=0.0):
    """una curva suave por unos puntos"""
    from scipy.interpolate import splev, splprep
    t, _ = splprep(np.asarray(P, float).T, s=s, k=min(3, len(P) - 1))
    return np.array(splev(np.linspace(0, 1, n), t)).T


def goma(nom, P, mat, r=.0135, paso=.0085, hondo=.0016, m=14):
    """tubo corrugado de respirar"""
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = int(d[-1] / paso * 6)
    q = np.linspace(0, d[-1], n)
    C = np.stack([np.interp(q, d, P[:, k]) for k in range(3)], -1)
    ref = np.tile((.3, .2, .93), (n, 1))
    V, F = barrido(C, lambda t: elipse(*(2 * (r + hondo * np.sin(2 * np.pi * t * d[-1] / paso),)), m), ref)
    return E.malla(nom, V, F, mat)


def mascara(objs, p, fuera, arriba, goma_, metal, tela_):
    """la máscara: copa de goma más estrecha en la nariz, reborde blando, válvula y dos correas. p: centro de la boca de la copa, en metros"""
    z = np.asarray(fuera, float) / np.linalg.norm(fuera)
    y = np.asarray(arriba, float) - z * (np.asarray(arriba, float) @ z)
    y /= np.linalg.norm(y)
    x = np.cross(y, z)
    pt = lambda a, b, c: p + np.multiply.outer(a, x) + np.multiply.outer(b, y) + np.multiply.outer(c, z)
    an = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    def anillo(k):
        b = .060 * np.sin(an) * (1 + .10 * (np.sin(an) > 0))
        a = .046 * np.cos(an) * (1 - .30 * np.clip(np.sin(an), 0, 1) ** 1.5)
        return a * k, b * k
    L = []
    for t in np.linspace(0, 1, 12):
        k = np.cos(t * np.pi / 2 * .93) ** .62
        a, b = anillo(k)
        L.append(pt(a, b - .012 * t, np.full(48, .050 * np.sin(t * np.pi / 2) ** .85)))
    V = np.concatenate(L)
    F = [[i * 48 + j, i * 48 + (j + 1) % 48, (i + 1) * 48 + (j + 1) % 48, (i + 1) * 48 + j] for i in range(11) for j in range(48)] + [[11 * 48 + j for j in range(48)]]
    o = E.malla('mascara', V, F, goma_, sub=1)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .003
    objs.append(o)
    a, b = anillo(1.0)
    V, F = barrido(pt(a, b, np.zeros(48)), elipse(.0068, .0085, 10), np.tile(z, (48, 1)), cierra=True)
    objs.append(E.malla('reborde', V, F, tela_, sub=1))
    c = lambda q, h: p + z * q + y * h
    objs.append(tubo('valvula', [c(.040, -.016), c(.056, -.018), c(.060, -.018), c(.066, -.018), c(.067, -.018)], [.021, .021, .024, .024, .004], metal, 24))
    objs.append(tubo('salida', [c(.022, -.050), c(.030, -.066), c(.030, -.082)], [.013, .015, .015], metal, 18))
    return c(.030, -.080), x, y, z


def botella(objs, pie, d, mat, laton, largo=.50, r=.055):
    """aleación ligera, cuello corto y grifo de latón"""
    d = np.asarray(d, float) / np.linalg.norm(d)
    t = np.array([0, .02, .06, largo - .13, largo - .085, largo - .055, largo - .035, largo - .02])
    objs.append(tubo('botella', [pie + d * q for q in t], np.array([.45, .86, 1, 1, .80, .42, .33, .33]) * r, mat, 32))
    objs.append(tubo('cuello', [pie + d * q for q in (largo - .02, largo + .012, largo + .035, largo + .037)], [.021, .021, .015, .003], laton, 16))
    lat = np.cross(d, (0, 1, 0))
    objs.append(tubo('grifo', [pie + d * (largo + .010) - lat * .034, pie + d * (largo + .010) + lat * .040], .0085, laton, 10))
    return pie + d * (largo + .010) + lat * .040


def correa(arbol, P, dir_, mat, objs, ancho=.018, grueso=.0032, nom='correa'):
    """una cinta que se apoya sobre la prenda: cada punto se proyecta en la dirección que le toca"""
    Q = []
    for p, d in zip(P, dir_):
        h = arbol.ray_cast(Vector(p), Vector(d), .7)
        Q.append(np.array(h[0]) - np.asarray(d) * .013 if h[0] is not None else (Q[-1] if Q else np.asarray(p)))
    Q = np.array(Q)
    for _ in range(5):                                                            # la cinta va tensa: salta de pliegue en pliegue
        Q[1:-1] = np.where(((Q[1:-1] - (Q[:-2] + Q[2:]) / 2) * -np.asarray(dir_, float)[1:-1]).sum(1, keepdims=True) < 0, (Q[:-2] + Q[2:]) / 2, (Q[:-2] + 6 * Q[1:-1] + Q[2:]) / 8)
    N = -np.asarray(dir_, float)
    V, F = barrido(Q, elipse(ancho, grueso, 10), N)
    objs.append(E.malla(nom, V, F, mat))
    return Q


def roca(mat, centro, medidas, seed=8, n=5):
    """un bloque de gneis encajado en el hielo: caras planas, aristas vivas y piel rota"""
    r = np.random.default_rng(seed)
    V = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    S, G = E.subdivide(8, F, n + 1)
    q = S @ V
    q = q / np.linalg.norm(q, axis=1, keepdims=True)
    ca = r.normal(size=(16, 3))
    ca /= np.linalg.norm(ca, axis=1, keepdims=True)
    h = np.minimum.reduce([np.where(q @ a > .05, d / np.maximum(q @ a, .05), 9) for a, d in zip(ca, r.uniform(.72, .98, 16))] + [np.full(len(q), 1.12)])
    q = q * h[:, None]
    for f, a in ((3.0, .050), (7.0, .026), (17.0, .012), (41.0, .006)):
        w = r.normal(size=(6, 3)) * f
        k = sum(np.sin(q @ b + r.random() * 6.28) for b in w) / 6
        q = q * (1 + a * (1 - 2 * np.abs(k)))[:, None]
    lam = np.sin(q @ np.array((1.2, 7.5, 2.4)) * 3.1 + 1.3 * np.sin(q[:, 0] * 4))                                 # la foliación
    q = q * (1 + .012 * np.sign(lam) * np.abs(lam) ** .4)[:, None]
    return E.malla('roca', M(np.asarray(centro) + q * medidas), G, mat, suave=True)
