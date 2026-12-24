"""tienda.py — 1905. Una tienda de lona con la lámpara encendida y, contra la tela, la sombra de un hombre sentado. No se mueve.

    python3 tienda.py lona                       cose y simula la lona (se guarda en cache/)
    python3 tienda.py render ANCHO CARPETA       lampara.exr (solo la luz de dentro) y noche.exr (solo la de fuera)
"""
import sys

import baile as BA
from baile import *
from danza import LENTE, MIRA, OJO, lin
from equipo import _cadera, _mat, _tronco, nevada, tejer
from nieve import mat_nieve, ruido3
from piezas import cuerda, pases

SITIO = np.array((0, 1.35, -.32))
AN, AL, FO = 1.12, 1.72, 2.3                                                      # medio ancho, alto y fondo, en metros


def patron(lado, ns=46, nf=30, nv=44):
    """media tienda de una pieza: el faldón de un lado y su hoja de la puerta. → vértices, caras, (s, v)"""
    P, S = [], []
    for i in range(nv):
        v = i / (nv - 1)
        w = AN * v
        for j in range(ns):
            s = j / (ns - 1)
            P.append((-w, FO * (1 - s), AL - .06 * (1 - s) - (AL - .06 * (1 - s)) * v))
            S.append((s, v))
        for j in range(1, nf):
            s = j / (nf - 1)
            P.append((-w + (w - .016 * v) * s, -.02 * np.sin(np.pi * s) - (.006 if lado < 0 else -.006) * s, AL * (1 - v)))
            S.append((1 + s, v))
    n = ns + nf - 1
    k = (np.arange(nv - 1)[:, None] * n + np.arange(n - 1)[None]).ravel()
    F = np.stack([k, k + 1, k + n + 1, k + n], 1)
    P = np.array(P) * (lado, 1, 1)
    return P, (F if lado > 0 else F[:, ::-1]).tolist(), np.array(S)


GIRO = 21                                                                        # la tienda, vuelta un poco: se le ve un costado


def al_plato(p):
    a = np.radians(GIRO)
    return np.asarray(p, float) @ np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]]) + SITIO


def pliegues(V, S):
    """los tirones de la lona: de la cumbre a cada estaca"""
    s, v = S.T
    f = s > 1
    q = np.where(f, (s - 1), s)
    d = .030 * np.abs(np.sin(q * np.where(f, 7.5, 9.4) + .8 * np.sin(5 * v + 3 * q))) ** 1.6 * np.sin(np.pi * np.clip(v, 0, 1)) ** .7 * v
    n = np.where(f[:, None], (0, 1., 0), np.stack([-np.sign(V[:, 0]), 0 * v, 0 * v - .6], 1))
    return V + n * d[:, None]


def lona():
    out = {}
    for lado in (1, -1):
        sc = E.nuevo(80)
        V, F, S = patron(lado)
        s, v = S.T
        o = E.malla('lona', V, F)
        est = np.maximum.reduce([np.exp(-((s - q) / .035) ** 2) for q in (0, .33, .66, 1.0, 1.55, 2.0)]) * (v > .97)           # las estacas
        poste = np.exp(-(((s - 1.0) / .03) ** 2)) * .8
        lazos = np.exp(-(((s - 2.0) / .03) ** 2)) * np.maximum.reduce([np.exp(-((v - q) / .02) ** 2) for q in (.3, .48, .64, .8)])
        fijo = np.clip(np.maximum.reduce([est, (v < .03) * 1.0, poste, lazos, np.exp(-((s) / .03) ** 2) * .8]), 0, 1)
        E.tela(o, {int(i): float(fijo[i]) for i in np.flatnonzero(fijo > .02)}, masa=.35, tension=14, flexion=.15, holgura=.07, propia=False, calidad=6)
        E.simula(sc, 70)
        out[f'v{lado}'] = E.vertices(o)
    np.savez(os.path.join(FI.CACHE, 'tienda.npz'), **out)


def sentado():
    """de perfil, sentado en el suelo de la tienda, una rodilla en alto y las manos en ella; la cabeza, un punto baja"""
    c0 = Cuerpo(edad(30, 'caucasian', 'male', .55, .60, .55))
    c = clon(c0)
    su = min(c.V0[[i for k in c.caras('body') for i in c.F[k]], 1])
    d = su + 1.35 - c.pos('spine05')[1]
    for b in c.huesos:
        c.t[b] = c.t[b] + np.array((0, d, 0))
    _cadera(c, -8, 0, 0)
    _tronco(c, (9, 11, 9), 0, 0, (3, -1), (0, 0, 0))
    pisa(c, 'R', np.array((-.9, su + .8, 4.6)), (-.15, 1, .35), (0, -.05, 1))
    pisa(c, 'L', np.array((.9, su + .9, 6.4)), (.3, 1, .1), (.1, .35, 1))
    for l, s, z in (('R', -1, 0), ('L', 1, .1)):
        alcanza(c, l, np.array((s * .55, su + 4.4 + z, 5.15 - z)), (s * .6, -1, -.5), (-s * .5, -.5, .8), (0, -.6, -1))
        curva_dedos(c, l, PUNO)
    return c.posa(), su


def silueta(sal, n=(520, 380)):
    """imagen de 5 mm por píxel, con x = 0 (la costura) en la columna 260 y el suelo en la fila 360"""
    import cv2
    c, su = sentado()
    ids, G = E.recorta(c.V, [c.F[q] for q in c.caras('body')])
    V = M(c.V[ids])
    # la ropa engorda la sombra: chaqueta, cuello y gorro
    V = V + E.normales(V, G) * np.interp(V[:, 2].max() - V[:, 2], (.24, .34), (.002, .030))[:, None]
    X, Z, Yy = -V[:, 1], V[:, 2] - su / 10, V[:, 0]
    X = X - (X.min() + X.max()) / 2
    k = 2.05 / (2.05 - (.55 + .5 * Yy)) * .92
    im = np.zeros((n[1] * 4, n[0] * 4), np.uint8)
    P = np.stack([(X * k - .06) / .005 + 260, 360 - (Z * k) / .005], -1) * 4
    for f in G:
        cv2.fillPoly(im, [np.round(P[f]).astype(np.int32)], 255)
    # la gorra de paño, con su visera, y el cuello subido del abrigo
    q = lambda p: tuple(np.round((np.array([((-M(p)[1]) - x0) * k0 - .06, -(M(p)[2] - su / 10) * k0]) / .005 + (260, 360)) * 4).astype(int))
    x0, k0 = -(V[:, 1].min() + V[:, 1].max()) / 2, 2.05 / (2.05 - .55) * .92
    h, R = c.pos('head'), c.R['head']
    en = lambda y, z: q(h + R @ np.array((0, y, z)))
    r = np.array([(.88, -1.22), (1.25, -1.24), (1.62, -.98), (1.86, -.45), (1.90, .15), (1.76, .70), (1.48, 1.12), (1.20, 1.40), (1.02, 1.86), (.93, 1.84), (1.0, 1.2), (.95, 0)])
    f = np.linspace(0, len(r), 90)
    r = np.stack([cv2.GaussianBlur(np.interp(f, np.arange(len(r) + 1), np.r_[r[:, k], r[0, k]])[None].astype(np.float32), (0, 0), 1.6, borderType=cv2.BORDER_REPLICATE)[0] for k in (0, 1)], 1)
    cv2.fillPoly(im, [np.array([en(*w) for w in r])], 255)
    im = cv2.GaussianBlur(cv2.resize(im, n, interpolation=cv2.INTER_AREA), (0, 0), 1.3)
    cv2.imwrite(sal, im)


def plato(W, car):
    os.makedirs(car, exist_ok=True)
    for luz_ in ('lampara', 'noche'):
        E.nuevo(1)
        z = np.load(os.path.join(FI.CACHE, 'tienda.npz'))
        lo = bpy.data.materials.new('lona')
        lo.use_nodes = True
        nt = lo.node_tree
        nt.nodes.clear()
        sal, mez, dif, tra = (nt.nodes.new('ShaderNode' + k) for k in ('OutputMaterial', 'MixShader', 'BsdfDiffuse', 'BsdfTranslucent'))
        n1, n2, ra = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeBump'), nt.nodes.new('ShaderNodeValToRGB')
        n1.inputs['Scale'].default_value, n1.inputs['Detail'].default_value = 3.0, 8
        ra.color_ramp.elements[0].color, ra.color_ramp.elements[1].color = (*lin(150, 118, 78), 1), (*lin(214, 188, 142), 1)
        ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = .30, .68
        ge = nt.nodes.new('ShaderNodeNewGeometry')
        L = nt.links.new
        L(ge.outputs['Position'], n1.inputs['Vector'])
        L(n1.outputs['Fac'], ra.inputs['Fac'])
        for b in (dif, tra):
            L(ra.outputs['Color'], b.inputs['Color'])
        mez.inputs[0].default_value = .62
        L(dif.outputs[0], mez.inputs[1])
        L(tra.outputs[0], mez.inputs[2])
        L(mez.outputs[0], sal.inputs['Surface'])
        T = al_plato
        for lado in (1, -1):
            _, F, S = patron(lado)
            o = E.malla('lona', T(pliegues(z[f'v{lado}'], S)), F, lo, sub=1)
            o.pass_index = 1
        # las costuras, los palos y los vientos
        ma, na = _mat('palo', (.16, .10, .055), .6), _mat('viento', (.46, .38, .26), .8)
        for x in (-1, 1):
            tubo('palo', T([(x * (AN + .05) * 1.0, -.05, -.05), (x * .05, -.05, AL + .02), (-x * .055, -.05, AL + .16)]), .018, ma).pass_index = 2
        for x in (-1, 1):
            tubo('viento', T([(0, -.05, AL + .02), (x * 1.15, -1.25, .55), (x * 1.7, -1.85, .02)]), .005, na).pass_index = 2
        for zz in (.35, .62, .89, 1.16):
            for x in (-1, 1):
                tubo('lazo', T([(0, -.035, zz), (x * .03, -.05, zz - .03), (x * .035, -.045, zz - .10)]), .005, na, 6).pass_index = 2
        # la nieve del suelo
        x, y = np.meshgrid(np.linspace(-6.5, 6.5, 520), np.linspace(-4.0, 6.5, 420))
        p = np.stack([x, y, 0 * x], -1).reshape(-1, 3)
        h = ruido3(p + 4, .9).reshape(x.shape) * .06 + ruido3(p + 11, 2.7).reshape(x.shape) * .025 + ruido3(p, 9).reshape(x.shape) * .008
        bor = np.maximum(np.abs(x) - AN, np.maximum(-y, y - FO))
        h = h * np.clip(np.abs(bor) * 2, .3, 1) + .10 * np.exp(-((bor - .10) / .16) ** 2) - .02 + .03 * np.clip(np.abs(x) - 1.6, 0, 9) ** 1.5
        V = np.stack([x, y, h], -1).reshape(-1, 3)
        m = x.shape[1]
        k = (np.arange(x.shape[0] - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
        E.malla('suelo', T(V), np.stack([k, k + 1, k + m + 1, k + m], 1).tolist(), mat_nieve()).pass_index = 6
        if luz_ == 'lampara':
            l = bpy.data.lights.new('lampara', 'POINT')
            l.energy, l.color, l.shadow_soft_size = 120, (1.0, .56, .20), .03
            o = bpy.data.objects.new('lampara', l)
            o.location = T((-.05, 1.95, .60))
            bpy.context.scene.collection.objects.link(o)
        else:
            E.luz((4.5, 7, 6), (0, 1.5, .4), 700, 5.0, (.42, .52, 1.0))
            E.ambiente((.16, .20, .42), .55)
        cam = BA.camara(OJO, MIRA, LENTE)
        f = os.path.join(car, luz_ + '.exr')
        np.savez(f.replace('.exr', '.npz'), **FI.puntos_en_cuadro(bpy.context.scene, cam, dict(cumbre=T((0, 0, AL)), pie=T((0, 0, 0)), izq=T((-AN, 0, 0)), der=T((AN, 0, 0)))))
        pases(f, W, W * 9 // 16, 160 if luz_ == 'lampara' and W > 1000 else 48)


if __name__ == '__main__':
    if sys.argv[1] == 'lona':
        lona()
    elif sys.argv[1] == 'hombre':                                                  # su silueta sobre la lona, en el plano de la puerta: 5 mm por píxel
        silueta(sys.argv[2])
    else:
        plato(int(sys.argv[2]), os.path.abspath(sys.argv[3]))
