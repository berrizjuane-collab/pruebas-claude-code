"""frances.py — 1950: uno de los franceses mira la montaña con prismáticos. De frente, a pantalla completa.

    python frances.py huesos                     las posturas, en gris y al momento → salida/p.jpg
    python frances.py cose                       el anorak, simulado con los brazos en alto
    python frances.py toma <postura> W H muestras [px,py,z]   → salida/fr_<postura>.exr / .npz

Es una interpretación: ni la cara ni la ropa salen de una fotografía.
"""
import os
import sys
import time

from lodge import *
from montanero import *

QUIEN['frances50'] = dict(bigote=True, formas={JM: .62, VM: .38, UM: .75, UV_: .25, **rasgos(1.15), 'head/head-oval': .30, 'nose/nose-hump-incr': .45, 'head/head-fat-decr': .35, 'chin/chin-height-incr': .20}, edad=1.0,
                          piel=dict(foto='middleage_lightskinned_male_diffuse.png', tinte=(.84, .63, .50), sangre=1.25, sombra=.42, relieve=.0014), vello=(.95, .0075, (.060, .036, .022)), iris=(.055, .048, .030), gesto={})
FR = dict(corr=(0.0, 0.0), lente=62.0)
POSES_F = dict(mira=dict(cabeza=-14, giro=0, abre=.04, rueda=0, sube=.0), pasmo=dict(cabeza=-18, giro=2.5, abre=.42, rueda=16, sube=.004, ladea=2))
#            los prismáticos, en metros. z: hacia donde se mira; y: arriba; 0 entre los dos oculares
SEP_O, SEP_L, LARGO_P, R_L = .0325, .0640, .162, .0250


def sdf_prisma(P, piel=0.0):
    P = np.asarray(P, float)
    x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
    def cil(cx, cy, za, zb, ra, rb, re=.0015):
        t = np.clip((z - za) / (zb - za), 0, 1)
        q = np.hypot(x - cx, y - cy) - (ra + (rb - ra) * t)
        w = np.maximum(za - z, z - zb)
        return np.minimum(np.maximum(q, w), 0) + np.hypot(np.maximum(q, 0), np.maximum(w, 0)) - re
    def su(a, b, k):
        h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
        return b + (a - b) * h - k * h * (1 - h)
    # caja de los prismas, de un eje al otro
    qx, qy, qz = np.abs(x - .049) - .026, np.abs(y) - .0175, np.abs(z - .052) - .021
    caja = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2) + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - .0055
    d = su(caja, cil(SEP_O, 0, .004, .034, .0150, .0170), .006)
    d = np.minimum(d, cil(SEP_O, 0, -.004, .009, .0195, .0172, .001))
    d = su(d, cil(SEP_L, 0, .070, .128, .0205, .0258), .006)
    d = np.minimum(d, cil(SEP_L, 0, .126, LARGO_P, .0282, .0284, .0012))
    d = np.minimum(d, cil(0, 0, .022, .096, .0062, .0062))
    d = np.minimum(d, cil(0, 0, .040, .058, .0125, .0125))
    for a, b in ((.026, .034), (.078, .087)):                                          # las bisagras
        q = np.maximum(np.maximum(np.abs(y) - .0045, x - .045), np.maximum(a - z, z - b))
        d = np.minimum(d, q)
    # el hueco delante de la lente
    h = np.maximum(np.hypot(x - SEP_L, y) - R_L - .0032, LARGO_P - .010 - z)
    return np.maximum(d, -h)


def prismaticos(M, o):
    """M: ejes (columnas) de los prismáticos en el mundo; o: el origen"""
    from skimage.measure import marching_cubes
    a, b, p = np.array((-.108, -.040, -.012)), np.array((.108, .040, .176)), .0012
    n = np.ceil((b - a) / p).astype(int) + 1
    D = np.stack(np.meshgrid(*[a[i] + np.arange(n[i]) * p for i in range(3)], indexing='ij'), -1)
    V, F, _, _ = marching_cubes(sdf_prisma(D).astype(np.float32), 0.0, spacing=(p,) * 3)
    V = V + a
    x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]
    cu = ((z > .030) & (z < .074) & (x > .02)) | ((z > .074) & (z < .125) & (x > .03))
    r = np.random.default_rng(5)
    G, f = r.normal(size=(8, 3)) * 160, r.random(8) * 6.28
    gas = ss(.8, 2.6, np.sin(V @ G.T + f).sum(1))
    can = ss(.0, .5, np.abs(np.gradient(sdf_prisma(V * 1.0 + 0)) * 0))                                     # (sin uso: el latón asoma por el gasto)
    C = np.where(cu[:, None], (.020, .018, .017), (.030, .029, .030)) * np.ones((len(V), 1))
    aro = (z > LARGO_P - .006) | ((x < .013) & (z > .039) & (z < .059)) | (np.abs(z - .127) < .0012)
    C = C + (np.array((.42, .29, .12)) - C) * (gas * np.where(aro, .85, .10))[:, None]
    ob = nueva('prisma', bl(V @ M.T + o), F[:, ::-1].tolist())
    K.colorea(ob, C)
    K.pon(ob, K.material('prisma', rug=.42, atributo='tono', brillo=.45, relieve=((1500, .00022), (420, .00016)), tinte=.12), 4)
    # las dos lentes: vidrio abombado con su capa azulada, y el fondo negro
    for s in (1, -1):
        g, h = np.meshgrid(np.linspace(0, 1, 40), np.arange(96) / 96 * 2 * np.pi, indexing='ij')
        ra = g * R_L
        zz = LARGO_P - .0085 + .0062 * (1 - g ** 2)
        L = np.stack([s * SEP_L + ra * np.cos(h), ra * np.sin(h), zz], -1).reshape(-1, 3)
        Fl = [[i * 96 + j, i * 96 + (j + 1) % 96, (i + 1) * 96 + (j + 1) % 96, (i + 1) * 96 + j] for i in range(39) for j in range(96)]
        q = nueva('lente', bl(L @ M.T + o), Fl)
        c2 = np.tile((.006, .008, .014), (len(L), 1)) + np.exp(-((g.ravel() - .86) / .10) ** 2)[:, None] * (.020, .012, .030)
        K.colorea(q, c2)
        m = K.material('lente', rug=.05, atributo='tono', brillo=.5)
        b_ = m.node_tree.nodes['Principled BSDF']
        b_.inputs['Coat Weight'].default_value, b_.inputs['Coat Roughness'].default_value, b_.inputs['Coat IOR'].default_value = 1.0, .012, 2.6
        b_.inputs['Coat Tint'].default_value = (.82, .88, 1.0, 1)
        K.pon(q, m, 5)
        # el aro, torneado: por él se entra en la escena y tiene que ser un círculo limpio
        L_ = LARGO_P
        pf = np.array([(.0246, L_ - .0110), (.0249, L_ - .0030), (.0256, L_ + .0002), (.0268, L_ + .0014), (.0286, L_ + .0014), (.0296, L_ + .0002), (.0299, L_ - .0020), (.0299, L_ - .0125), (.0286, L_ - .0150)])
        pf = np.stack([np.interp(np.linspace(0, 8, 49), np.arange(9), pf[:, i]) for i in (0, 1)], 1)
        n = 240
        h = np.arange(n) / n * 2 * np.pi
        A = np.stack([s * SEP_L + pf[:, :1] * np.cos(h), pf[:, :1] * np.sin(h), np.repeat(pf[:, 1:], n, 1)], -1).reshape(-1, 3)
        G_ = [[i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n] for i in range(48) for j in range(n)]
        r_ = np.random.default_rng(9 + s)
        k_, f_2 = r_.normal(size=(7, 3)) * 95, r_.random(7) * 6.28
        ga = ss(.3, 1.8, np.sin(A @ k_.T + f_2).sum(1)) * np.repeat(np.exp(-((pf[:, 0] - .0294) / .0009) ** 2), n)
        ob = nueva('aro', bl(A @ M.T + o), G_)
        K.colorea(ob, np.array((.024, .022, .023)) + (np.array((.44, .30, .125)) - .024) * ga[:, None])
        K.pon(ob, K.material('aro', rug=.36, atributo='tono', brillo=.5, relieve=((900, .00016),), tinte=.10), 4)


def boina(c):
    """de lana, calada hacia un lado"""
    d = ojo_ref(c) - np.array((0.031, 0.8115, 0.120))
    ce = np.array((0, 0.832, 0.045)) + (0, d[1], d[2])
    P = c.V[np.unique([i for f in c.G['body'] for i in f])]
    P = P[(P[:, 1] > ce[1] + .020) & (P[:, 1] < ce[1] + .050)]
    n = 200
    az = np.arange(n) / n * 2 * np.pi
    u = np.stack([np.sin(az), np.cos(az)], 1)
    R0 = (u @ (P[:, [0, 2]] - ce[[0, 2]]).T).max(1)
    R0 = np.convolve(np.r_[R0[-8:], R0, R0[:8]], np.ones(17) / 17, 'valid') + .004
    r = np.random.default_rng(8)
    fa = r.random(9) * 6.28
    V = []
    for k, (q, ex, y) in enumerate(((1, -.002, -.004), (1, .000, .004), (1, .003, .012), (1, .011, .018), (1, .021, .025), (1, .027, .034), (1, .028, .044), (1, .023, .055), (.86, .013, .065), (.66, .004, .072), (.44, 0, .076), (.22, 0, .078), (.05, 0, .078))):
        a = np.clip((k - 2) / 5, 0, 1)
        ond = a * (.0040 * np.sin(5 * az + fa[0]) + .0030 * np.sin(8 * az + fa[1] + k * .5) + .0022 * np.sin(13 * az + fa[2] - k * .4))
        R = R0 * q + ex * (1 + .62 * np.cos(az - 1.9)) + ond * q
        yy = y + a * (-.019 * np.sin(az - .35) * (.4 + .6 * q)) + .010 * np.cos(az) * (k < 4) + ond * .8 + a * .004 * np.sin(4 * az + fa[4])
        V.append(np.stack([u[:, 0] * R, yy + .034, u[:, 1] * R], -1) + ce)
    m = len(V)
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)]
    V = np.concatenate(V)
    c0 = V[-n:].mean(0)
    t = np.linspace(0, 1, 9)[:, None]
    Vt, Ft = K.tubo(c0 + t * np.array((.004, .013, .002)), .0022, 8)
    V, F = K.une([(V, F), (Vt, Ft)])
    o = nueva('boina', bl(V @ c.Rg['head'].T + c.Tg['head'] + c.raiz), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .0035
    K.pon(o, K.material('boina', (.013, .015, .026), .98, brillo=.06, relieve=((1100, .0009), (240, .0014), (60, .0016)), tinte=.25, pelusa=.8), 2, 1)


def empuna(c, p, r, l, s, M, o, rueda=0):
    """la mano, ajustada por mínimos cuadrados: las cuatro yemas sobre la caja de los prismas, el pulgar debajo, y nada dentro de nada"""
    from scipy.optimize import least_squares
    from lodge import yema
    rep = dedos(c, l, {k: (10, 12, 8) for k in (2, 3, 4, 5)})[1]
    ids = np.flatnonzero(sum(c.W[:, c.ib[b]] for b in c.orden if b.endswith('.' + l) and b.startswith(('finger', 'metacarpal', 'wrist'))) > .5)
    meta = np.array([(.034, .0245, .092), (.040, .0245, .068), (.044, .0245, .044), (.052, .0230, .022)])
    if rueda:                                                                       # el índice, en la rueda de enfocar
        meta[0] = (.004, .0140, .052)
    pul = np.array((.046, -.0240, .034))
    x0 = np.array([.118, -.070, .040, -.30, .30, .20, 45, 40, 22, 0, 0, 0, 0, 0, 0, 10, 14, 18, 0], float)
    esc = np.array([.01, .01, .01, .1, .1, .1, 10, 10, 8, 6, 6, 6, 8, 8, 8, 10, 10, 10, 6], float)

    def pon(x):
        w = o + M @ np.array((s * x[0], x[1], x[2]))
        h = M @ np.array((s * x[3], 1.0, x[4]))
        d = M @ np.array((s * 1.0, x[5], .10))
        brazos(c, p, r, {l: (w, (s * .52, -.86, .02))})
        orienta(c, p, r, l, h, d, rep)
        w0 = p[f'wrist.{l}']
        dd = np.r_[0, x[9:12]]
        em = np.r_[0, x[12:15]]
        g, _, _ = dedos(c, l, {k: (x[6] + dd[k - 2], x[7] + em[k - 2], x[8]) for k in (2, 3, 4, 5)}, abre=(x[18], 7, 1, -4, -9), pulgar=tuple(x[15:18]))
        p.update(g)
        p[f'wrist.{l}'] = w0
        c.posa(p, 1.0, r)

    def falta(q):
        x = q * esc
        pon(x)
        P = (c.piel(ids) - o) @ M
        d = sdf_prisma(P)
        y = np.array([(yema(c, f, l) - o) @ M * (s, 1, 1) for f in (2, 3, 4, 5, 1)])
        return np.r_[((y[:4] - meta) / .006).ravel(), (y[4] - pul) / .008, np.minimum(d - .0012, 0) / .0010, (q - x0 / esc) * .10]
    m = least_squares(falta, x0 / esc, diff_step=.02, max_nfev=26, x_scale=1.0)
    x = m.x * esc
    pon(x)
    if os.environ.get('MIDE'):
        P = (c.piel(ids) - o) @ M
        y = np.array([(yema(c, f, l) - o) @ M * (s, 1, 1) for f in (2, 3, 4, 5, 1)])
        print(l, 'coste', round(m.cost, 1), 'se mete', round(-1000 * sdf_prisma(P).min(), 1), 'mm; yemas a', np.round(1000 * np.linalg.norm(y - np.vstack([meta, pul]), axis=1), 1), np.round(x, 2), flush=True)


def postura_f(c, n):
    q = POSES_F[n]
    c.nombre = 'frances50'
    p, r = planta(c, (0, 0, 0), q['giro'], 0, 3.0, (q['cabeza'], 0, q.get('ladea', 0)))
    from cara import gesto as G_, par as PA
    p.update(dict(G_(JawDrop=q['abre'], **PA('InnerBrowUp', .35 + q['abre']), **PA('OuterBrowUp', .2 + .8 * q['abre']))))
    p['clavicle.L'], p['clavicle.R'] = [('g', Y, -10), ('g', Z, 12)], [('g', Y, 10), ('g', Z, -12)]
    c.posa(p, 1.0, r)
    r = r - ojos_c(c)                                                                       # los ojos, en el origen
    c.posa(p, 1.0, r)
    f = c.Rg['head'] @ np.array((0, .02, 1.0))
    f = f / np.linalg.norm(f)
    x = np.cross((0, 1, 0), f); x /= np.linalg.norm(x)
    M = np.stack([x, np.cross(f, x), f], 1)
    o = ojos_c(c) + f * .021 + M[:, 1] * (.001 + q['sube'])
    for l, s in (('L', 1), ('R', -1)):
        empuna(c, p, r, l, s, M, o, q['rueda'] if l == 'L' else 0)
    c.posa(p, 1.0, r)
    return p, r, M, o


def cose_f():
    c = Cuerpo(QUIEN['frances50']['formas'])
    PS = [postura_f(c, n)[:2] for n in POSES_F]
    cu, ci = c.cab['neck01'][1], c.cab['spine05'][1]
    bra = MANGA(c)
    ante = lambda V: np.maximum(*[np.where(V[:, 0] * s > 0, ((V - c.cab[f'lowerarm01.{l}']) @ (c.cab[f'wrist.{l}'] - c.cab[f'lowerarm01.{l}'])) / np.linalg.norm(c.cab[f'wrist.{l}'] - c.cab[f'lowerarm01.{l}']) ** 2, -9) for l, s in (('L', 1), ('R', -1))])
    cose_poses(c, PS, 'anorak', CA + 'fr_anorak.npz', lambda V, W: ((ante(V) > .97) & (bra(V, W) > .4)) | (V[:, 1] > cu + .030) | ((V[:, 1] < ci - .12) & (bra(V, W) < .5)),
               lambda V, W: .024 * (1 - bra(V, W)) + .022 * bra(V, W), lambda V, W: np.maximum.reduce([(V[:, 1] > cu + .012) * 1.0, ((V[:, 1] < ci - .07) & (bra(V, W) < .5)) * 1.0, ((ante(V) > .92) & (bra(V, W) > .5)) * .95]),
               masa=.34, dobla=.55, tenso=18, crece=.06)


def toma_f(n, W, H, mu, acerca=None):
    t0 = time.time()
    c = Cuerpo(QUIEN['frances50']['formas'])
    c.nombre = 'frances50'
    k = list(POSES_F).index(n)
    p, r, M, o = postura_f(c, n)
    vacia()
    bg = bpy.context.scene.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.32, .42, .62, 1), .42
    sol(np.array((.78, -.42, -.46)), 3.3, (1.0, .86, .66), .8)                             # el sol, por la izquierda del cuadro
    rostro_h(c, 'frances50', M[:, 2])
    boina(c)
    manos_v(c, 'LR', 'frances50')
    P, F, R = lee('fr_anorak', k)
    ob = nueva('anorak', bl(alisa_borde(P, F)), F)
    ob.modifiers.new('g', 'SOLIDIFY').thickness = .0026
    an = K.material('anorak', (.36, .245, .115), .85, brillo=.15, relieve=((700, .0005), (55, .0030)), tinte=.18)
    K.pon(ob, an, 2, 1)
    b = K.bufanda(c)
    b.data.materials.clear()
    b.data.materials.append(K.material('bufanda', (.34, .070, .050), .95, brillo=.1, relieve=((420, .0016), (70, .003)), tinte=.2, pelusa=.4))
    prismaticos(M, o)
    # la correa, de cuero, por el cuello
    for s in (1, -1):
        q = [o + M @ np.array((s * .078, .004, .050)), o + M @ np.array((s * .100, -.040, .030)), o + np.array((s * .092, -.120, -.010)), o + np.array((s * .074, -.190, -.075)), c.punto('neck01') + (s * .062, .035, -.02)]
        from scipy.interpolate import make_interp_spline
        P_ = make_interp_spline(np.linspace(0, 1, 5), np.array(q), 3)(np.linspace(0, 1, 50))
        V_, F_ = K.tubo(P_, .0032, 8)
        K.pon(nueva('correa', bl(V_), F_), K.material('cuero', (.085, .040, .020), .5, brillo=.4), 4)
    # la montaña, en las lentes
    im = bpy.data.images.load(os.path.abspath('../../cache/t_valle.png'))
    im_plano(im, o + M[:, 2] * 1.9 + (0, .42, 0), 2.3, 3.2)
    im_plano((.020, .024, .021), o + M[:, 2] * 1.89 + (0, -2.35, .02), 4.0, 3.2)                 # y el suelo del valle, por debajo
    E = np.array((0, -.035, 1.42))
    cam = dict(ojo=tuple(E), mira=tuple(E - (0, 0, 1.0)), lente=FR['lente'], corr=FR['corr'], W=W, H=H)
    if acerca:
        cam = dict(acercada(dict(cam, W=1920, H=1080), *acerca), W=W, H=H)
    camara(cam['ojo'], cam['mira'], cam['lente'], W, H, corr=cam['corr'])
    s = SA + f'fr_{n}' + ('' if not acerca else f'_z{int(round(acerca[2]))}')
    exporta(s + '.npz', cam)
    marco(s + '.npz')
    pases(os.path.abspath(s + '.exr'), mu)
    d = dict(np.load(s + '.npz'))
    np.savez(s + '.npz', **d, M=M, o=o)
    print(n, f'{time.time() - t0:.0f} s', flush=True)


def im_plano(im, ce, an, fuerza):
    """un cartel luminoso que solo existe para los reflejos"""
    liso = isinstance(im, tuple)
    al = 1.55 if liso else an * im.size[1] / im.size[0]
    Q = np.array([ce + (an, -al, 0), ce + (-an, -al, 0), ce + (-an, al, 0), ce + (an, al, 0)])
    o = nueva('suelo', bl(Q), [[0, 1, 2, 3]], False)
    uv = o.data.uv_layers.new(name='uv')
    uv.data.foreach_set('uv', np.array([(1, 0), (0, 0), (0, 1), (1, 1)], np.float32).ravel())
    m = bpy.data.materials.new('espejo')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    i_, em, sa = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial')
    em.inputs['Strength'].default_value = fuerza
    if liso:
        em.inputs['Color'].default_value = (*im, 1)
    else:
        i_.image = im
        nt.links.new(i_.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], sa.inputs[0])
    o.data.materials.append(m)
    o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_transmission = False
    return o


if __name__ == '__main__':
    q = sys.argv[1]
    if q == 'cose':
        cose_f()
    elif q == 'toma':
        toma_f(sys.argv[2], *map(int, sys.argv[3:6]), tuple(map(float, sys.argv[6].split(','))) if len(sys.argv) > 6 else None)
    elif q == 'huesos':
        sys.path.insert(0, '..')
        import cv2
        import raster as RA
        from skimage.measure import marching_cubes
        c = Cuerpo(QUIEN['frances50']['formas'])
        F = np.array([q for f in c.G['body'] for q in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))])
        a, pz = np.array((-.108, -.040, -.012)), .002
        D = np.stack(np.meshgrid(*[a[i] + np.arange(m) * pz for i, m in enumerate((109, 41, 95))], indexing='ij'), -1)
        Vp, Fp, _, _ = marching_cubes(sdf_prisma(D).astype(np.float32), 0.0, spacing=(pz,) * 3)
        im = []
        for n in POSES_F:
            p, r, M, o = postura_f(c, n)
            V = np.vstack([c.piel(), (Vp + a) @ M.T + o]).astype(np.float32)
            G = np.vstack([F, Fp[:, ::-1] + len(c.V)])
            for ojo, mira in (((0, -.035, 1.42), (0, -.035, 0)), ((1.0, .1, 1.0), (0, -.05, 0))):
                cam = RA.CamaraB(800, 450, ojo, mira, FR['lente'], (0, 0))
                im.append(np.clip(RA.gris(cam, V, G, (.5, .6, .6), np.r_[np.zeros(len(F), int), np.ones(len(Fp), int)]), 0, 255).astype(np.uint8))
        cv2.imwrite(SA + 'p.jpg', np.vstack([np.hstack(im[:2]), np.hstack(im[2:])]))
