"""anfitrion.py — el dueño del lodge: un hombre thakali mayor, con su topi, que lleva toda la vida mirando la misma montaña por la ventana.

    python anfitrion.py cara ../../salida/af_cara.exr W H muestras      estudio de la cara sola
    python anfitrion.py cose <postura>                                  camisa y chaleco, simulados en esa postura

Es un hombre inventado: la web no nombra ni retrata a ninguno. Ejes: x a la derecha del cuadro, y arriba, z hacia nosotros. Metros.
"""
import os
import sys

from comun import *
from cara import _uv, con_uv, deb, m_foto
from anciana import ojos_c, surcos

A = 'macrodetails/'
QUIEN['anfitrion'] = dict(
    formas={**mb(asian_male_old=.62, asian_male_young=.12, caucasian_male_old=.18, african_male_old=.08, universal_male_old_averagemuscle_averageweight=.70, universal_male_old_averagemuscle_minweight=.30),
            'head/head-oval': .25, 'head/head-fat-decr': .35, **lados('cheek/%s-cheek-bones-incr', .85), **lados('cheek/%s-cheek-volume-decr', .30), **lados('eyes/%s-eye-bag-incr', .55),
            'nose/nose-scale-horiz-incr': .20, 'nose/nose-hump-incr': .25, 'chin/chin-width-decr': .15, 'mouth/mouth-scale-horiz-incr': .20},
    gesto=gesto(**par('MouthPullUp', .62, .10), **par('CheekUp', .62, -.06), **par('LowerLidUp', .42), **par('UpperLidClosed', .22), **par('InnerBrowUp', .12), NasolabialDeepener=.45),
    piel=dict(foto='old_lightskinned_male_diffuse.png', tinte=(.66, .455, .325), sangre=.80, relieve=.0020), iris=(.055, .028, .012), edad=1.3, vello=(.42, .011, (.52, .50, .47)))

BASE = '../../cache/'


def topi(c, idx=2):
    """el gorro de Nepal, de tela dhaka: un tubo blando que sube, se hunde por el medio y se vence un poco hacia un lado"""
    n, m = 160, 34
    d = ojo_ref(c) - np.array((0.031, 0.8115, 0.120))
    ce = np.array((0, 0.832, 0.045)) + (0, d[1], d[2])
    P = c.V[np.unique([i for f in c.G['body'] for i in f])]
    P = P[(P[:, 1] > ce[1] + .025) & (P[:, 1] < ce[1] + .060)]
    az = np.arange(n) / n * 2 * np.pi                                                     # 0 = la frente
    u = np.stack([np.sin(az), np.cos(az)], 1)
    R0 = (u @ (P[:, [0, 2]] - ce[[0, 2]]).T).max(1)                                        # la cabeza, a la altura del borde
    R0 = np.convolve(np.r_[R0[-6:], R0, R0[:6]], np.ones(13) / 13, 'valid') + .0065
    V, uv = [], []
    y0 = .030 + .010 * np.cos(az) - .004 * np.cos(2 * az)                                   # el borde: más alto en la frente que en la nuca
    alto = .088 + .010 * np.cos(az) + .012 * np.sin(az)                                     # vencido hacia su izquierda
    r_ = np.random.default_rng(4)
    ar = sum(a * np.sin(k * az + f)[None] for k, a, f in ((3, .0011, 1.0), (5, .0010, 2.1), (8, .0007, .4), (13, .0004, 5)))[0]
    for i in range(m):
        s = i / (m - 1)
        if s < .60:                                                                         # la pared
            h = s / .60
            r = R0 * (1 - .085 * h ** 1.5) + ar * (.4 + 2.2 * h) + .0022 * np.sin(np.pi * h) * np.sin(7 * az + 3 * h)
            y = y0 + alto * h
            q = h * .72
        else:                                                                                # la copa: hacia dentro, y hundida por el medio, de delante atrás
            h = (s - .60) / .40
            k = np.cos(h * np.pi / 2) ** .75
            r = (R0 * .915 + ar * 2.6) * k
            y = y0 + alto + .010 * np.sin(np.pi * min(1, h * 1.8)) * (h < .56)
            hx = r * np.sin(az)
            y = y - .034 * np.exp(-(hx / .020) ** 2) * smooth_(h) + .004 * smooth_(h)
            q = .72 + .28 * h
        V.append(np.stack([r * u[:, 0], y, r * u[:, 1] * 1.0], 1) + ce)
        uv.append(np.stack([az / (2 * np.pi), np.full(n, q)], 1))
    V, uv = np.concatenate(V), np.concatenate(uv)
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)]
    o = nueva('topi', bl(V @ c.Rg['head'].T + c.Tg['head'] + c.raiz), F)
    l = o.data.uv_layers.new(name='uv')
    U = uv[np.array(F)]                                                                     # la costura de atrás
    U[..., 0] = np.where((U[..., 0].max(1) - U[..., 0].min(1) > .5)[:, None] & (U[..., 0] < .5), U[..., 0] + 1, U[..., 0])
    l.data.foreach_set('uv', U.reshape(-1, 2).astype(np.float32).ravel())
    ma = m_foto('topi', dhaka(), (1, 1, 1), rug=.92, brillo=.08, relieve=.0007, grano=((700, .0006), (90, .0016)))
    o.modifiers.new('g', 'SOLIDIFY').thickness = .0022
    return K.pon(o, ma, idx, 1)


def smooth_(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def dhaka(W=2400, H=480):
    """la tela dhaka: rombos y dientes escalonados, rojo, naranja y negro sobre crudo"""
    ru = os.path.join(CU.CACHE, 'dhaka.png')
    r = np.random.default_rng(8)
    CR, RO, NA, NE, VE = (.74, .69, .60), (.46, .055, .045), (.68, .23, .045), (.035, .030, .035), (.10, .20, .13)
    a = np.ones((H, W, 3), np.float32) * CR
    x, y = np.meshgrid(np.arange(W) / W * 20, np.arange(H) / H * 4.2)
    q = lambda v, k=9: np.round(v * k) / k                                                 # escalonada, como la da el hilo
    u, v = q((x % 1) - .5), q((y % 1) - .5)
    d = np.abs(u) + np.abs(v)
    im = (np.floor(x) + np.floor(y)).astype(int) % 2 == 0
    for m, c_ in (((d < .50) & (d > .36), RO), ((d <= .36) & (d > .23) & im, NE), ((d <= .36) & (d > .23) & ~im, NA), ((d <= .23) & (d > .10), CR), ((d <= .10) & im, RO), ((d <= .10) & ~im, VE)):
        a[m] = c_
    f = np.abs((y % 1) - .0) < .055
    a[f] = NE
    a[(np.abs((y % 1) - .5) < .02) & (d > .5)] = NA
    a *= (1 + .05 * r.standard_normal((H, 1, 1)) + .04 * r.standard_normal((1, W, 1))) * (1 + .07 * r.standard_normal((H, W, 1)))
    b = np.where(np.clip(a, 0, 1) <= .0031308, 12.92 * a, 1.055 * np.clip(a, 1e-9, 1) ** (1 / 2.4) - .055)
    cv2.imwrite(ru, (np.clip(b, 0, 1) * 255).astype(np.uint8)[::-1, :, ::-1])
    return ru


def rostro(c, q='anfitrion', mira=None, baja=.0):
    """la cara de una vida mirando hacia arriba: surcos hondos, bigote ralo y blanco"""
    s = QUIEN[q]
    d = ojo_ref(c) - np.array((0.031, 0.8115, 0.120))
    malla = cara(c, zona=lambda V: (V[:, 1] > 0.50 + d[1]) & (np.abs(V[:, 0]) < 0.17), arruga=surcos(c, q, seed=17), sombra=.18, **s['piel'])
    for n in bpy.data.materials['piel'].node_tree.nodes:
        if n.type == 'BUMP' and abs(n.inputs['Distance'].default_value - .0011) < 1e-6:
            n.inputs['Distance'].default_value = .0024
    boca(c)
    ojo(c, mira, s['iris'], baja)
    e = ojo_ref(c)
    k, lar, pe = s['vello']
    ba = lambda v: K.barba(v - d * (0, 1, 1))
    r = np.random.default_rng(3)
    G, f = r.normal(size=(9, 3)) * 130, r.random(9) * 6.28
    calva = lambda v: ss(-1.5, 1.0, np.sin(v @ G.T + f).sum(1))
    abajo = lambda v: np.c_[np.sign(v[:, 0]) * .45, np.full(len(v), -1.0), np.full(len(v), .20)]
    big = lambda v: ss(.0040, .0015, np.abs(v[:, 1] - (e[1] - .0505 - .16 * np.clip(np.abs(v[:, 0]) - .012, 0, 1))) - .0030) * ss(.036, .028, np.abs(v[:, 0])) * (v[:, 2] > e[2])
    K.pelo('bigote', c, malla, lambda v: big(v) * (.35 + .65 * calva(v)), 1.5e6, .0125, abajo, .00010, pe, 1, .30)
    K.pelo('barba', c, malla, lambda v: ba(v) * (.3 + .7 * calva(v)) * .8, 9e5 * k, .0042, lambda v: np.c_[np.sign(v[:, 0]) * .18, np.full(len(v), -1.0), np.full(len(v), .30)], .00008, pe, 1, .42)
    K.pelo('perilla', c, malla, lambda v: ss(.016, .009, np.abs(v[:, 0])) * ss(e[1] - .088, e[1] - .098, v[:, 1]) * ss(e[1] - .128, e[1] - .118, v[:, 1]) * (v[:, 2] > e[2] - .01) * (.4 + .6 * calva(v)), 7e5, .024, lambda v: np.c_[np.sign(v[:, 0]) * .05, np.full(len(v), -1.0), np.full(len(v), .15)], .00009, pe, 2, .30)
    K.pelo('sienes', c, malla, lambda v: cuero(c)(v) * (v[:, 1] < d[1] + .875), 1.7e6, .012, lambda v: np.c_[np.sign(v[:, 0]) * .1, np.full(len(v), -.8), np.full(len(v), -.5)], .00009, tuple(.86 * x for x in pe), 1, .25)
    cejas(c, malla, tuple(.55 * x for x in pe), grueso=.0036, dens=1.3e6, largo=.0105)
    for o in bpy.data.objects:                                              # pestañas cortas: sin raya negra
        if o.name.startswith('pesta'):
            for m_ in o.data.materials:
                m_.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.06, .045, .036, 1)
                m_.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .45
    return malla


def manos_v(c, lados_='LR', q='anfitrion', hasta=.0, idx=1, cal=0.0):
    """manos y antebrazos de hombre mayor y trabajador: la piel de la fotografía, nudillos gruesos, venas y los pliegues de cada articulación. cal: salpicaduras de pintura"""
    T, Fu = _uv()
    for l_ in lados_:
        bra = peso(c, [b for b in c.orden if b.endswith('.' + l_) and b.startswith(('finger', 'metacarpal', 'wrist', 'lowerarm'))]) > .5
        F = [f for f in Fu if all(bra[i] for i, _ in f)]
        ids = np.unique([i for f in F for i, _ in f])
        m = {int(a): b for b, a in enumerate(ids)}
        V, W = c.V[ids].copy(), c.W[ids]
        dom, C, J = W.argmax(1), np.ones((len(ids), 3)), np.full(len(ids), .05)
        for f in (1, 2, 3, 4, 5):
            for k in (1, 2, 3):
                b = f'finger{f}-{k}.{l_}'
                a_, z_ = c.cab[b], c.col[b]
                l = np.linalg.norm(z_ - a_)
                i = np.flatnonzero(dom == c.ib[b])
                t = np.clip((V[i] - a_) @ (z_ - a_) / l ** 2, -.1, 1.1)
                eje = a_ + t[:, None] * (z_ - a_)
                nudo = np.maximum(np.exp(-(t * l / .0085) ** 2) * (k > 1), np.exp(-((1 - t) * l / .0085) ** 2) * (k < 3))
                V[i] = eje + (V[i] - eje) * (1.00 + .09 * nudo)[:, None]
                C[i] *= 1 + (np.array((.98, .80, .74)) - 1) * (.65 * nudo + .30 * (k == 3) * t.clip(0, 1))[:, None]
                J[i] = np.minimum(t * l if k > 1 else .05, (1 - t) * l if k < 3 else .05)
        o = nueva('mano', bl(c.piel(V=V, W=W)), [[m[i] for i, _ in f] for f in F])
        con_uv(o, F, T)
        K.colorea(o, C, 'mancha')
        s = QUIEN[q]['piel']
        ma = m_foto('piel_mano', deb(s['foto']), tuple(np.array(s['tinte']) * (.95, .93, .90)), rug=.52, sss=.14, brillo=.38, relieve=.0024, mancha='mancha', grano=((1100, .0003), (320, .0005), (150, .0003)))
        a = o.data.attributes.new('junta', 'FLOAT', 'POINT')
        a.data.foreach_set('value', J.astype(np.float32))
        n, l = ma.node_tree.nodes, ma.node_tree.links

        def mate(op, x, y=None):
            z = n.new('ShaderNodeMath')
            z.operation = op
            for k, v in enumerate((x, y)):
                if v is not None:
                    (l.new(v, z.inputs[k]) if hasattr(v, 'links') else setattr(z.inputs[k], 'default_value', v))
            return z.outputs[0]
        at, ru, bu, b = n.new('ShaderNodeAttribute'), n.new('ShaderNodeTexNoise'), n.new('ShaderNodeBump'), n['Principled BSDF']
        at.attribute_name = 'junta'
        ru.inputs['Scale'].default_value = 160
        d = mate('ADD', at.outputs['Fac'], mate('MULTIPLY', mate('SUBTRACT', ru.outputs[0], .5), .0022))
        h = mate('MULTIPLY', mate('COSINE', mate('MULTIPLY', d, 2 * np.pi / .0023)), mate('EXPONENT', mate('MULTIPLY', mate('POWER', mate('DIVIDE', d, .0052), 2.0), -1.0)))
        bu.inputs['Distance'].default_value, bu.inputs['Strength'].default_value = .0005, 1.0
        l.new(h, bu.inputs['Height']); l.new(b.inputs['Normal'].links[0].from_socket, bu.inputs['Normal']); l.new(bu.outputs[0], b.inputs['Normal'])
        if cal:                                                                              # la cal del pintor de letreros, seca en los dedos
            t, r_, x = n.new('ShaderNodeTexNoise'), n.new('ShaderNodeMapRange'), n.new('ShaderNodeMix')
            t.inputs['Scale'].default_value, t.inputs['Detail'].default_value = 46, 7
            r_.inputs['From Min'].default_value, r_.inputs['From Max'].default_value = .66 - .10 * cal, .70 - .10 * cal
            x.data_type = 'RGBA'
            x.inputs[7].default_value = (.78, .74, .66, 1)
            l.new(t.outputs[0], r_.inputs['Value']); l.new(r_.outputs[0], x.inputs['Factor']); l.new(b.inputs['Base Color'].links[0].from_socket, x.inputs[6]); l.new(x.outputs[2], b.inputs['Base Color'])
        K.pon(o, ma, idx, 2)


def hombre(q='anfitrion'):
    c = Cuerpo(QUIEN[q]['formas'])
    c.nombre = q
    return c


def cose_poses(c, poses, nom, ruta, quita, holgura, pin, n=2, va=26, quieto=14, piel_=-0.003, alis=5, propio=.004, **mat):
    """una prenda cortada del cuerpo y simulada mientras pasa por todas las posturas, sin parar: así los pliegues de una vienen de la anterior. poses: [(p, raíz)…]"""
    t0 = time.time()

    def pieza(grupo, quita, n, holg, alis):
        q = quita(c.V, c.W)
        F = [f for f in c.G[grupo] if not any(q[i] for i in f)]
        idx = np.unique([i for f in F for i in f])
        m = {int(a): k for k, a in enumerate(idx)}
        F = [[m[i] for i in f] for f in F]
        V, F, W, _ = subdivide(c.V[idx].copy(), F, c.W[idx], np.zeros((len(idx), 1)), n)
        nn = normales(alisa(V, F, 6), F)
        h = holg(V, W)
        V = (alisa(V, F, alis) if alis else V) + (h[:, None] if np.ndim(h) else h) * nn
        return V, F, W
    Vc, Fc, Wc = pieza('body', lambda V, W: np.zeros(len(V), bool), 0, lambda V, W: piel_, 0)
    V, F, W = pieza('helper-tights', quita, n, holgura, alis)
    pa = 7
    P, B = [], []
    for s in np.linspace(0, 1, pa):                                                       # del reposo a la primera postura
        c.posa(poses[0][0], s, poses[0][1])
        P.append(c.piel(V=V, W=W)); B.append(c.piel(V=Vc, W=Wc))
    for p, r in poses[1:]:
        c.posa(p, 1.0, r)
        P.append(c.piel(V=V, W=W)); B.append(c.piel(V=Vc, W=Wc))
    vacia()
    ob, cu = nueva(nom, bl(P[0]), F), nueva('cuerpo', bl(B[0]), Fc)
    fr = [1 + int(k * 34 / (pa - 1)) for k in range(pa)]
    lee = [fr[-1] + quieto]
    for _ in poses[1:]:
        fr.append(lee[-1] + va)
        lee.append(fr[-1] + quieto)
    for o, Q in ((ob, P), (cu, B)):
        for k, q in enumerate(Q):
            kb = o.shape_key_add(name=str(k))
            kb.data.foreach_set('co', bl(q).astype(np.float32).ravel())
        for k, f in enumerate(fr):
            for j, kb in enumerate(o.data.shape_keys.key_blocks[1:], 1):
                if j in (k - 1, k, k + 1):
                    kb.value = float(j == k)
                    kb.keyframe_insert('value', frame=f)
                    if k >= pa - 1:
                        kb.keyframe_insert('value', frame=lee[k - pa + 1])
    cu.modifiers.new('c', 'COLLISION')
    cu.collision.thickness_outer, cu.collision.cloth_friction = .003, 12
    k = dict(masa=.30, tenso=14, dobla=.3, crece=.04, calidad=5)
    k.update(mat)
    tela(ob, pin(V, W), fin=lee[-1], propio=propio, **k)
    sc, out = bpy.context.scene, []
    sc.frame_start, sc.frame_end = 1, lee[-1]
    for f in range(1, lee[-1] + 1):
        sc.frame_set(f)
        if f in lee:
            out.append(resultado(ob).copy())
    np.savez(ruta, P=np.array(out, np.float32), F=np.array(F), R=V)
    print('tela', nom, len(V), 'puntos', len(poses), 'posturas', f'{time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'cara':
        out, W, H, mu = sys.argv[2], *map(int, sys.argv[3:6])
        c = hombre()
        p = {'neck01': [('g', X, 3)], 'neck02': [('g', X, 3), ('g', Y, 6)], 'neck03': [('g', X, 2), ('g', Y, 8)], 'head': [('g', X, 2), ('g', Y, 10), ('g', Z, -3)]}
        p.update(dict(QUIEN['anfitrion']['gesto']))
        c.posa(p)
        r = -ojos_c(c)
        c.posa(p, 1.0, r)
        vacia()
        bg = bpy.context.scene.world.node_tree.nodes['Background'].inputs
        bg[0].default_value, bg[1].default_value = (.34, .40, .50, 1), .28
        area((-1.1, .35, .75), (0, 0, 0), .9, 26, (.90, .95, 1.0))
        area((1.0, -.2, 1.2), (0, 0, 0), 1.0, 5.5, (1.0, .78, .55))
        rostro(c, mira=(-.5, -.22, .8))
        topi(c)
        camara((0, .015, 1.75), (0, .015, 0), 150, W, H)
        pases(out, mu)
