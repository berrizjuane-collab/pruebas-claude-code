"""palabra.py — un libro de hojas sueltas a la luz de una lámpara de manteca, y tres manos: las dos de quien lo guarda, y la de quien promete.

    python3 palabra.py cuadro 58.6 960 SALIDA.exr [muestras]
    python3 palabra.py todo 1280 CARPETA i n

La escritura son marcas de pincel: no dice nada, y no imita ningún texto sagrado. Manos y ropas son interpretación.
"""
import sys

import cv2

import baile as BA
import nieve as NV
from baile import *
from danza import _s
from equipo import _mat, tejer
from nieve import mundo, ruido3
from piezas import pases

OJO, MIRA, LENTE = np.array((.0, -.62, .80)), np.array((.0, .035, .0)), 38
LARGO, ANCHO, BASE = .600, .118, .022                                              # una hoja, en metros; y la tabla de debajo
HOJAS, SUELTAS, PASO = 26, 7, .0024
T0, T1 = 56.6, 58.7
CAR = os.path.join(FI.CACHE, 'hoja.png')


def marcas(n=5, sem=8):
    """los renglones de una hoja: (x0, x1, y, y alto, grueso) de cada golpe de pincel, en fracciones de la hoja"""
    g = np.random.default_rng(sem)
    out = []
    for k in range(n):
        y, x = .20 + .60 * k / (n - 1), .062
        while x < .935:
            w = g.uniform(.0045, .0078)
            if g.random() < .13:                                                      # el aire entre palabra y palabra
                x += g.uniform(.004, .008)
                continue
            out.append((x, x + w, y, 0, 1.0))                                         # la barra de arriba
            out.append((x + w * g.uniform(.55, .9), x + w * g.uniform(.3, .9), y, g.uniform(.055, .098), .8))      # la pata
            if g.random() < .6:
                out.append((x + w * .1, x + w * g.uniform(.2, .7), y + .012, g.uniform(.02, .045), .7))
            if g.random() < .22:
                out.append((x + w * .3, x + w * .8, y - .045, .012, .6))
            x += w + g.uniform(.0012, .0026)
    return np.array(out)


def pinta_hoja(w=3600, h=708):
    """el papel de lokta, con sus fibras, y la tinta"""
    sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    from base import Ctx
    g = Ctx(w, h, 77)
    f = .5 * g.fbm(5, 4, sx=.4, sy=1.4) + .5 * g.fbm(60, 3, sx=.2, sy=2)
    im = np.array((214, 194, 152), 'f4') * (.86 + .28 * f)[..., None]
    r = np.random.default_rng(3)
    fib = np.zeros((h, w), 'f4')
    for _ in range(900):
        x, y, a, l = r.uniform(0, w), r.uniform(0, h), r.normal(0, .9), r.uniform(20, 90)
        cv2.line(fib, (int(x), int(y)), (int(x + l * np.cos(a)), int(y + l * np.sin(a))), float(r.uniform(.2, 1)), 1, cv2.LINE_AA)
    im *= (1 - .16 * cv2.GaussianBlur(fib, (0, 0), .8))[..., None]
    bor = np.minimum.reduce([np.arange(w)[None] / h * np.ones((h, 1)), (w - np.arange(w))[None] / h * np.ones((h, 1)), np.arange(h)[:, None] / h * np.ones((1, w)), (h - np.arange(h))[:, None] / h * np.ones((1, w))])
    im *= (.66 + .34 * np.clip(bor / .10 + .5 * (f - .5), 0, 1))[..., None]              # el borde, moreno de manos
    t = np.zeros((h, w), 'f4')
    for x0, x1, y, al, gr in marcas():
        a, b = (x0 * w, y * h), (x1 * w, (y + al) * h)
        cv2.line(t, tuple(int(q * 8) for q in a), tuple(int(q * 8) for q in b), 1.0, max(2, int(round(6.5 * gr))), cv2.LINE_AA, 3)
    t = cv2.GaussianBlur(t, (0, 0), 1.1) * (.80 + .3 * f)
    im += (np.array((34, 26, 26), 'f4') - im) * np.clip(t, 0, 1)[..., None]
    for y in (.085, .915):                                                              # dos filetes de almagre
        q = np.zeros((h, w), 'f4')
        cv2.line(q, (int(.045 * w), int(y * h)), (int(.955 * w), int(y * h)), 1.0, 4, cv2.LINE_AA)
        im += (np.array((138, 50, 40), 'f4') - im) * (.75 * q)[..., None]
    cv2.imwrite(CAR, np.clip(im, 0, 255).astype(np.uint8)[..., ::-1])


def sitio_hoja(k):
    """dónde descansa la hoja k: (dx, dy, giro, z, cuánto se levanta su borde de este lado)"""
    r = np.random.default_rng(100 + k)
    z = BASE + PASO * k
    s = k >= HOJAS - SUELTAS
    return r.normal(0, .0022) + (.010 if s else 0), r.normal(0, .0011) + (.006 if s else 0), r.normal(0, .0035) - (.012 if s else 0), z + (.0015 if s else 0), .0165 if s else 0


def en_hoja(k, a, b, h=0):
    """un punto de la hoja, en fracciones (a a lo largo, b de lejos a cerca), en metros del plató"""
    dx, dy, g, z, lev = sitio_hoja(k)
    r = np.random.default_rng(300 + k)
    q = r.uniform(-1, 1, 4)
    x, y = (np.asarray(a) - .5) * LARGO, (.5 - np.asarray(b)) * ANCHO
    X, Y = x * np.cos(g) - y * np.sin(g) + dx, x * np.sin(g) + y * np.cos(g) + dy
    al = z + lev * np.asarray(b) ** 1.15 * (1 + .10 * np.sin(5 * a + 1)) + .0010 * (q[0] * np.sin(6 * a + q[1] * 3) + q[2] * np.sin(11 * a + q[3] * 3)) * (.4 + b) + .004 * np.clip(np.abs(np.asarray(a) - .5) * 2 - .86, 0, 1) / .14 * (k >= HOJAS - SUELTAS)
    return np.stack(np.broadcast_arrays(X, Y, al + h), -1)


def libro(objs):
    if not os.path.exists(CAR):
        pinta_hoja()
    im = bpy.data.images.load(CAR)
    ho = _mat('hoja', (.7, .6, .45), .85, sheen=.1)
    nt = ho.node_tree
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = im
    nt.links.new(t.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
    r = np.random.default_rng(5)
    a, b = np.meshgrid(np.linspace(0, 1, 90), np.linspace(0, 1, 12))
    n, m = a.shape
    k0 = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    F = np.stack([k0, k0 + m, k0 + m + 1, k0 + 1], 1).tolist()
    for k in range(HOJAS):
        P = en_hoja(k, a, b)
        # el canto está cortado a cuchillo, no a máquina
        P[-1, :, 1] += .0012 * np.interp(np.linspace(0, 1, m), np.linspace(0, 1, 40), r.normal(0, 1, 40))
        P[0, :, 1] += .0012 * np.interp(np.linspace(0, 1, m), np.linspace(0, 1, 40), r.normal(0, 1, 40))
        o = E.malla('hoja', P.reshape(-1, 3), F, ho if k == HOJAS - 1 or k == HOJAS - SUELTAS - 1 else _canto(r), uv=np.stack([a, 1 - b], -1).reshape(-1, 2))
        o.modifiers.new('g', 'SOLIDIFY').thickness = .0013
        o.pass_index = 1
        objs.append(o)


def _canto(r):
    return _mat('canto', tuple(np.array((.50, .40, .24)) * r.uniform(.62, 1.12)), .9)


def manga(eje, radios, mat, sem, largo=.40, arr=.10, sube=.06, desde=-.045, pliegues=5):
    """una manga: del puño hacia el codo, con los pliegues que hace el brazo doblado. eje(s) → punto y direcciones"""
    r = np.random.default_rng(sem)
    s = np.linspace(0, 1, 120)
    an = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    S, A = np.meshgrid(s, an, indexing='ij')
    R = np.interp(S, np.linspace(0, 1, len(radios)), radios)
    fa = r.uniform(0, 6.28, 6)
    pl = sum(np.sin(2 * np.pi * S * pliegues * q + 1.6 * np.sin(A + fa[i]) + fa[i + 3]) / q for i, q in enumerate((1, 1.7, 2.6)))
    R = R * (1 + arr * pl / 1.9 * np.clip(S * 6, .15, 1) + .05 * np.sin(2 * A + fa[0] + 4 * S))
    o, u, v, w = eje
    P = o + (desde - S[..., None] * largo) * u + R[..., None] * (np.cos(A)[..., None] * v + np.sin(A)[..., None] * w) + (sube * S ** 1.6)[..., None] * np.array((0, 0, 1.))
    n, m = S.shape
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij')
    F = np.stack([i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j], -1).reshape(-1, 4).tolist()
    ob = E.malla('manga', P.reshape(-1, 3), F, mat, sub=1)
    ob.modifiers.new('g', 'SOLIDIFY').thickness = .0035
    return ob


class _Mano(NV.Mano):
    def __init__(self, o):
        super().__init__()
        self.c = Cuerpo(o)
        c, r0 = self.c, self.c.V0
        cod, mun = c.cabeza['lowerarm01.R'], c.cabeza['wrist.R']
        e = (mun - cod) / np.linalg.norm(mun - cod)
        s, lej = (r0 - cod) @ e, np.linalg.norm(np.cross(r0 - cod, e), axis=1)
        F = [c.F[i] for i in c.caras('body') if s[c.F[i]].min() > np.linalg.norm(mun - cod) - .62 and lej[c.F[i]].max() < 2.2]      # solo hasta el puño: lo demás va dentro de la manga
        self.ids, self.G = E.recorta(r0, F)


_M = {}


def mano(quien, d, pul, dobla, muneca, hacia, palma, esp, piel):
    if quien not in _M:
        _M[quien] = _Mano(edad(*dict(rey=(63, 'asian', 'male', .42, .46, .5), evans=(36, 'caucasian', 'male', .55, .45, .5))[quien]))
    h = _M[quien]
    NV.ESC, e0 = .1, NV.ESC
    P = mundo(h.en(d, pul, dobla), muneca, hacia, palma, esp)
    NV.ESC = e0
    o = E.malla('mano', P, [f[::-1] for f in h.G] if esp else h.G, piel, sub=2)
    o.pass_index = 2
    m = np.array((-1 if esp else 1, 1, 1.))
    x = np.asarray(hacia, float) / np.linalg.norm(hacia)
    z = np.asarray(palma, float) - (np.asarray(palma, float) @ x) * x
    z /= np.linalg.norm(z)
    return np.asarray(muneca) * m, x * m, np.cross(z, x) * m, z * m


FLOJA_ = {2: (8, 14, 8, 5), 3: (6, 12, 8, 1), 4: (8, 15, 9, -2), 5: (12, 19, 11, -7)}


def plato(t, W, sal, muestras=16):
    E.nuevo(1)
    ob = []
    alto = float(en_hoja(HOJAS - 1, .7, .5)[2])
    # la mesa, el paño y la tabla
    me = _mat('mesa', (.030, .017, .012), .42, brillo=.5, tejido=30)
    o = E.malla('mesa', np.array([(-3, -2, -.004), (3, -2, -.004), (3, 3, -.004), (-3, 3, -.004)]), [[0, 1, 2, 3]], me)
    o.pass_index = 6
    x, y = np.meshgrid(np.linspace(-.41, .41, 260), np.linspace(-.165, .185, 130))
    p = np.stack([x, y, 0 * x], -1).reshape(-1, 3)
    z = .003 + .0045 * np.abs(ruido3(p + 3, 9)).reshape(x.shape) + .010 * np.clip(ruido3(p * (1, 2.5, 1) + 8, 5).reshape(x.shape), 0, 1) * (np.maximum(np.abs(x) / .33, np.abs(y - .01) / .085) > 1)
    m = x.shape[1]
    k = (np.arange(x.shape[0] - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    bo = np.minimum(.41 - np.abs(x), np.minimum(y + .165, .185 - y)).ravel()
    fr = (bo > .010) & (bo < .026)
    col = np.where(fr[:, None], np.array((.50, .32, .10)) * (.55 + .45 * (np.sin(p[:, :1] * 420) * np.sin(p[:, 1:2] * 420) > -.2)), np.array((.200, .028, .022)) * (1 + .25 * (np.sin(p[:, :1] * 130) * np.sin(p[:, 1:2] * 130) > .45)))
    pa = _mat('pano', None, .55, atributo='col', sheen=.4, tejido=600)
    o = E.malla('pano', np.stack([x, y, z], -1).reshape(-1, 3), np.stack([k, k + 1, k + m + 1, k + m], 1).tolist(), pa)
    FI._color(o, col)
    o.pass_index = 5
    ma = _mat('tabla', (.085, .036, .020), .45, brillo=.5, tejido=60)
    hx, hy = LARGO / 2 + .014, ANCHO / 2 + .010
    V = np.array([(sx * (hx - e), sy * (hy - e), z_) for z_, e in ((.004, .0), (.017, .0), (.0215, .004)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    E.malla('tabla', V, [[i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j] for i in range(2) for j in range(4)] + [[8, 9, 10, 11]], ma, suave=False).pass_index = 5
    libro(ob)
    # la lámpara de manteca
    la = _mat('laton', (.62, .40, .13), .26, brillo=.8)
    la.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .9
    L = np.array((-.385, .150, 0))
    for r_, z_ in (((.030, .032, .012, .009, .012, .034, .040, .041), (0, .006, .014, .034, .050, .066, .082, .086)),):
        n_, m_ = 24, 40
        zz = np.linspace(0, 1, n_ * 2)
        R = np.interp(zz, np.linspace(0, 1, len(r_)), r_)
        Z = np.interp(zz, np.linspace(0, 1, len(z_)), z_)
        a = np.linspace(0, 2 * np.pi, m_, endpoint=False)
        V = np.stack([L[0] + R[:, None] * np.cos(a), L[1] + R[:, None] * np.sin(a), np.broadcast_to(Z[:, None], (len(R), m_))], -1).reshape(-1, 3)
        F = [[i * m_ + j, i * m_ + (j + 1) % m_, (i + 1) * m_ + (j + 1) % m_, (i + 1) * m_ + j] for i in range(len(R) - 1) for j in range(m_)]
        E.malla('lampara', V, F, la, sub=1).pass_index = 4
        c = V.reshape(-1, m_, 3)[-1] * (1, 1, 1)
        E.malla('manteca', np.vstack([L + (c - L) * (.95, .95, .955)]), [list(range(m_))], _mat('manteca', (.34, .25, .11), .5, sss=.2, emite=(1.0, .50, .14, .10))).pass_index = 4
    par = 1 + .05 * np.sin(np.floor(t * 5) * 2.399)
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    zz = np.linspace(0, 1, 16)
    ra = .0062 * np.sin(np.pi * zz ** .62) ** .9 + 1e-5
    V = np.stack([L[0] + ra[:, None] * np.cos(a) + .004 * zz[:, None] ** 2, L[1] + ra[:, None] * np.sin(a), np.broadcast_to(.084 + .040 * par * zz[:, None], (16, 20))], -1).reshape(-1, 3)
    F = [[i * 20 + j, i * 20 + (j + 1) % 20, (i + 1) * 20 + (j + 1) % 20, (i + 1) * 20 + j] for i in range(15) for j in range(20)]
    o = E.malla('llama', V, F, _mat('llama', (1, .7, .3), 1, emite=(1.0, .52, .15, 7)))
    o.pass_index = 3
    o.visible_shadow = False
    E.luz(L + (.01, -.01, .175), (0, 0, 0), 9.5, .012, (1.0, .62, .30), 'POINT').visible_camera = False
    E.luz((-.9, -.7, 1.3), (0, 0, 0), 3.4, 1.0, (1.0, .72, .45))                      # el resplandor del cuarto
    E.ambiente((.10, .13, .30), .16)
    # las manos de quien guarda el libro: vienen del otro lado de la mesa
    vie = _mat('piel_rey', (.36, .195, .115), .55, sss=.18, brillo=.35, tejido=700)
    jov = _mat('piel_evans', (.52, .285, .200), .55, sss=.18, brillo=.35, tejido=800)
    seda, oro = tejer(_mat('seda', (.62, .58, .50), .5, sheen=.5), 900, .12, .0003), None
    bro = _mat('brocado', (.135, .062, .018), .48, sheen=.5, tejido=260)
    res = .0016 * np.sin(1.1 * t)                                                       # respiran
    for esp, mx, hx in ((0, -.205, .10), (1, -.215, .16)):
        eje = mano('rey', {f: (k_ + 5, m_ + 5, u_, s_) for f, (k_, m_, u_, s_) in FLOJA_.items()}, (0, 6, 4), 6, (mx, .163, .124 + res), (hx, -.95, -.24), (.10 * (1 if esp else 1), -.18, -1), esp, vie)
        manga(eje, [.036, .040, .047, .058, .070], seda, 20 + esp, .16, .06, .012, -.040, 3).pass_index = 5
        manga(eje, [.052, .060, .074, .092, .112], bro, 22 + esp, .60, .10, .10, -.105, 4).pass_index = 5
    # y la de quien da su palabra: de este lado, llega despacio y se posa
    q = _s(56.75, 58.4, t)
    if t > 56.55:
        e1 = 1 - (1 - q) ** 1.0
        A, B, C = np.array((.330, -.62, .30)), np.array((.215, -.30, .235)), np.array((.135, -.128, alto + .043))
        m_ = A * (1 - e1) ** 2 + 2 * B * e1 * (1 - e1) + C * e1 ** 2
        v = np.clip((q - .55) / .45, 0, 1)
        d = {f: (k_ * (1 - .9 * v) + 7 * (1 - v), m__ * (1 - .35 * v) + 6 * (1 - v), u_ * (1 - .3 * v), s_ * (.8 + .5 * v)) for f, (k_, m__, u_, s_) in FLOJA_.items()}
        eje = mano('evans', d, (-10 - 10 * v, 2, 2), 4 - 12 * v, m_, (-.16 - .10 * (1 - v), .97, -.24 + .06 * v), (.05, -.06, -1), 0, jov)
        cam_ = tejer(_mat('camisa', (.50, .52, .56), .8, sheen=.2), 700, .2, .0004)
        lana = tejer(_mat('lana', (.055, .060, .072), .95, sheen=.6), 300, .8, .0012)
        manga(eje, [.0365, .0385, .042, .047], cam_, 31, .055, .03, .002, -.046, 3).pass_index = 5
        manga(eje, [.045, .049, .056, .066, .076], lana, 32, .50, .08, .03, -.072, 4).pass_index = 5
    cam = BA.camara(OJO, MIRA, LENTE)
    P = {}
    for i, (a_, b_) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        P[f'e{i}'] = en_hoja(HOJAS - 1, a_, b_)
    k = HOJAS - SUELTAS
    for i, a_ in enumerate((.1, .3, .4, .5, .6, .7, .9)):                              # la rendija entre las hojas sueltas y las otras
        P[f'r{i}'] = (en_hoja(k, a_, 1.0) + en_hoja(k - 1, a_, 1.0)) / 2
    P['llama'] = L + (0, 0, .105)
    np.savez(sal.replace('.exr', '.npz'), t=t, **FI.puntos_en_cuadro(bpy.context.scene, cam, P))
    pases(sal, W, W * 9 // 16, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cuadro':
        plato(float(sys.argv[2]), int(sys.argv[3]), os.path.abspath(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 16)
    else:
        W, car, i, n = int(sys.argv[2]), os.path.abspath(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
        os.makedirs(car, exist_ok=True)
        L = [52.0] + [round(T0 + k / 10, 1) for k in range(int(round((T1 - T0) * 10)) + 1)]
        for j, t in enumerate(L):
            f = os.path.join(car, f'{round(t * 10):03d}.exr')
            if j % n == i and not os.path.exists(f):
                plato(t, W, f, int(os.environ.get('MUESTRAS', 14)))
                print(t, flush=True)
