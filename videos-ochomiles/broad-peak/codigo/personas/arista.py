"""arista.py — los últimos 256 metros: la arista que va del Rocky Summit (8 028 m) a la cima (8 051 m). El mismo cuadro, en 1988 y en 2013.

    python arista.py vista                         hoja en gris para el encuadre y las poses
    python arista.py cose 88|13 anorak|pantalon
    python arista.py monta 88|13 k W H muestras    k: instante clave
    python arista.py lejos k W H muestras          2013, de espaldas, a los metros LEJOS[k]
    python arista.py suelo 88|13 W H muestras      la arista sola

La longitud, el desnivel y el perfil (una vaguada de unos nueve metros y la subida final) salen de la web y de su relieve; la nieve menuda, las
cornisas, las rocas y las curvas son composición. Ejes: x a la derecha, y arriba, z hacia nosotros; metros; el Rocky Summit está en el origen.
"""
from montanero import *
from scipy.interpolate import PchipInterpolator

RUMBO_CAM = 140.0                                          # hacia dónde mira la cámara (azimut real)
LENTE = 25.7                                               # 70° de campo horizontal
CAM = dict(ojo=(1.05, 1.18, 4.30), mira=(1.05, 1.10, -10.0), lente=LENTE, corr=(0.0, -.035))
#        distancia, altura sobre el Rocky Summit (8 028 m)
PERFIL = np.array([(-40, -9), (-12, -1.6), (-5, -.35), (0, 0), (6, -.25), (14, -1.2), (30, -3.8), (55, -7.6), (80, -8.8), (105, -8.0), (135, -3.0), (165, 3.2), (195, 9.6), (225, 17.0), (245, 21.6), (256, 23.0), (262, 21.5), (285, 12), (340, -14)], float)
SOL13 = (-.846, -.075, -.528)                              # hacia dónde viaja la luz al caer la tarde: el sol, a 262° y casi en el horizonte
# el de 1988 se pinta más de cerca (1,7 veces): su escena empieza encima de él
CERCA88 = dict(CAM, lente=LENTE * 1.7, corr=(-.34, -.112))
LEJOS = (5.0, 14.0, 42.0, 128.0, 256.0)                    # 2013: metros de arista en cada pulso
CLAVE13, N13 = .2375, 22                                   # un paso por pulso (0,95 s), cuatro claves por paso


def rumbo(s):
    """hacia dónde va la arista, en grados del cuadro (90 = a la derecha, 180 = se aleja): entra por la izquierda y se va hacia la cima"""
    a = 122 + 38.5 * ss(-3.5, 6.5, s)
    return a + 15 * np.sin((s - 16) / 13.0) * ss(9, 24, s) * ss(120, 60, s) - 9 * np.sin((s - 70) / 27.0) * ss(60, 90, s) * ss(256, 220, s)


_S = np.r_[np.arange(-40, 0, .05), np.arange(0, 340, .05)]
_A = np.radians(rumbo(_S))
_X, _Z = np.cumsum(np.sin(_A)) * .05, np.cumsum(np.cos(_A)) * .05
_k0 = int(np.abs(_S).argmin())
_X, _Z = _X - _X[_k0], _Z - _Z[_k0]
_PER = PchipInterpolator(PERFIL[:, 0], PERFIL[:, 1])


def ruido_(x, z, f, seed, octv=4):
    from cima_ruido import ruido
    return ruido(np.asarray(x, float) + 400, np.asarray(z, float) + 400, f, seed, octv) - .5


def cresta(s):
    """altura del filo: el perfil, y las jorobas que hace el viento lejos de donde se pisa"""
    s = np.asarray(s, float)
    return _PER(s) + (1.3 * ruido_(s, 0 * s, .045, 1, 3) * ss(18, 50, s) + .35 * ruido_(s, 0 * s, .28, 2, 3) * ss(6, 16, s)) * ss(256, 236, s)


def eje_(s):
    """punto de la arista a la distancia s, y su dirección"""
    x, z, a = np.interp(s, _S, _X), np.interp(s, _S, _Z), np.radians(rumbo(np.asarray(s, float)))
    return x, cresta(s), z, np.sin(a), np.cos(a)


_ARB = {}


def _cerca(x, z):
    """de un punto del mapa a la arista: (s, t). t > 0: a la derecha de la marcha, la vertiente de Pakistán; t < 0: la de China"""
    if not _ARB:
        from scipy.spatial import cKDTree
        k = slice(0, len(_S), 4)
        _ARB.update(t=cKDTree(np.c_[_X[k], _Z[k]]), s=_S[k])
    d, i = _ARB['t'].query(np.c_[np.ravel(x), np.ravel(z)], workers=-1)
    s = _ARB['s'][i]
    for _ in range(3):                                                      # se afina sobre la tangente: sin costuras entre muestra y muestra
        a = np.radians(rumbo(s))
        dx, dz = np.ravel(x) - np.interp(s, _S, _X), np.ravel(z) - np.interp(s, _S, _Z)
        s = np.clip(s + .8 * np.clip(dx * np.sin(a) + dz * np.cos(a), -.25, .25), _S[0], _S[-1])
    a = np.radians(rumbo(s))
    t = dx * -np.cos(a) + dz * np.sin(a)
    return s.reshape(np.shape(x)), (np.sign(t) * np.hypot(dx, dz)).reshape(np.shape(x))


def nieve_(x, z, fina=True):
    """altura de la nieve en cualquier punto del mapa"""
    s, t = _cerca(x, z)
    y = cresta(s)
    lejos = ss(8, 70, s)
    # Pakistán: un hombro por donde se anda, y la ladera que se va empinando
    pl = 1.55 * (1 - lejos) + 1.1 * lejos + .5 * ruido_(s, 0 * s, .16, 3, 2) * ss(4, 14, s)
    d = t - pl
    m = .70 + .22 * ruido_(s, 0 * s, .035, 8, 2) * 2 * lejos
    f = -.055 * np.clip(t, 0, None) - m * np.log1p(np.exp(np.clip(d * 2.6, -40, 40))) / 2.6 - .0032 * np.clip(d, 0, 90) ** 2 - .50 * np.clip(d - 90, 0, None)
    # China: el labio de la cornisa y, debajo, la pared
    v = np.clip((.45 + 1.3 * np.clip(ruido_(s, 0 * s, .10, 15, 3) + .15, 0, 1) + .35 * ruido_(s, 0 * s, .42, 16, 3)) * (.8 + ss(10, 60, s) * 3.0), .22, 6.0)
    q = np.clip(-t, 0, None)
    fuera = np.clip(q - v, 0, None)
    g = -.10 * np.minimum(q, v) * (1 + (np.minimum(q, v) / v) ** 3) - (1.1 + .22 * v) * ss(0, .35 + .12 * v, fuera) - 1.75 * fuera
    h = np.where(t > 0, f, g)
    if fina:
        pk = ss(0, 1.2, t)
        # olas del viento a lo largo del filo; canales que bajan por la ladera
        h = h + pk * (.10 * ruido_(s * .8, t * 1.7, .8, 5) + .060 * ruido_(s * .55, t * 2.4, 2.6, 6) + .020 * ruido_(s * .6, t * 3.0, 9, 7))
        k = ss(3, 16, t)
        h = h + k * (2.6 * ruido_(s, t * .14, .16, 31, 4) + .9 * ruido_(s, t * .30, .62, 32, 3)) * (.35 + .65 * ss(14, 60, s) + .35 * ss(6, 0, s))
        k = ss(.2, 5, fuera)
        h = h + k * (3.6 * ruido_(s, fuera * .10, .20, 33, 4) + 1.3 * ruido_(s, fuera * .18, .70, 34, 3))
    return y + h


def roca_(x, z):
    """cuánto asoma la roca por encima de la nieve (negativo: tapada). El Rocky Summit se llama así por algo"""
    s, t = _cerca(x, z)
    r = 1 - 2 * np.abs(ruido_(x * .9 + .35 * z, z * 1.6, .55, 51, 4))                      # lomos afilados
    r = r + .45 * ruido_(x * 1.4 - z, z * .8 + x * .3, 1.7, 52, 3)
    cerca = ss(-13, -7.5, s) * ss(9.5, 5.0, s) * ss(1.75, 3.0, t) * ss(13, 5.5, t)
    r2 = 1 - 2 * np.abs(ruido_(s * .35, t * 1.5, .12, 53, 4))
    ladera = ss(30, 52, s) * ss(7, 18, t) * (.62 + .9 * ruido_(s, t, .045, 54, 3))
    cima = ss(212, 226, s) * ss(268, 256, s) * ss(4, 8, t) * ss(30, 14, t) * .95
    return np.maximum((r - 1.02 + .30 * cerca) * 1.15 * cerca - .5 * (1 - cerca), np.maximum((r2 - 1.0 + .22 * ladera) * 5.0 * ladera - 1.0 * (1 - ladera), (r2 - .90) * 4.0 * cima - 1.0 * (1 - cima)))


def suelo(x, z):
    """altura de la nieve donde se pisa: la pisada la alisa"""
    x, z = np.asarray(x, float), np.asarray(z, float)
    r = nieve_(x, z, False)
    return float(r) if r.ndim == 0 else r


def malla_polar(na=1500, nd=1300, d0=1.2, d1=430.0, abre=39.5):
    """el terreno en abanico desde la cámara: la misma finura en pantalla cerca que lejos"""
    a = np.radians(np.linspace(-abre, abre, na))
    d = np.geomspace(d0, d1, nd)
    A, D = np.meshgrid(a, d)
    x, z = CAM['ojo'][0] + D * np.sin(A), CAM['ojo'][2] - D * np.cos(A)
    y = nieve_(x, z)
    g = np.arange(A.size).reshape(A.shape)
    F = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4)
    return x, y, z, F


# ---------------------------------------------------------------- la gente
g88, g13 = f_('young'), f_('middleage')
_CARA = {'head/head-oval': .15, 'head/head-square': .25, **lados('cheek/%s-cheek-bones-incr', .35)}
QUIEN['maciej88'] = dict(formas={JM: .72, VM: .28, UM: .8, UV_: .2, **_CARA}, edad=.55, gesto=FRIO(JawDrop=.16, **par('InnerBrowUp', .30)),
                         piel=dict(foto=g88, tinte=(.86, .70, .62), sangre=.9, sombra=.35, relieve=.0012), vello=(.75, .0062, (.10, .065, .042)), iris=(.06, .07, .07),
                         ropa='pluma', anorak=(.56, .150, .045), pantalon=(.56, .150, .045), gorro=(.10, .12, .17), guante=(.060, .055, .062), polaina=(.10, .10, .115), piolet=(.36, .38, .42), mascara=(.12, .10, .09))
QUIEN['maciej13'] = dict(pierna_llena=True, formas={JM: .10, VM: .90, UM: .5, UV_: .5, **_CARA}, edad=1.2, gesto=FRIO(JawDrop=.20, **par('InnerBrowUp', .25)),
                         piel=dict(foto=g13, tinte=(.86, .68, .58), sangre=.9, sombra=.40, relieve=.0016), vello=(.85, .0065, (.36, .33, .30)), iris=(.06, .07, .07),
                         ropa='pluma', anorak=(.62, .175, .045), pantalon=(.62, .175, .045), gorro=(.055, .060, .075), guante=(.055, .05, .055), polaina=(.075, .075, .085), piolet=(.36, .38, .42), mascara=(.34, .13, .04))


class Antes(DePie):
    """6 de marzo de 1988: de pie en lo más alto que se ve, apoyado en el piolet. La arista sigue a su espalda; él no la mira"""

    def __init__(self):
        super().__init__('maciej88', suelo, .02, .10, -44, lean=13, cabeza=-2, gira=-8, ladea=4, apoyo='R', piolet=(.30, .06), alto=.955)


class Despues(Marcha):
    """5 de marzo de 2013: entra por la izquierda, pasa por delante del que fue y sigue la arista"""

    def __init__(self):
        super().__init__('maciej13', suelo, -2.05, .98, 97, L=.365, T=.95, lean=17, cabeza=4, manos=1, apoyo='R')


def gente():
    return {'88': Antes, '13': Despues}


LUZ = {'88': dict(sol=((.30, -.70, -.45), 1.15, (.80, .90, 1.0), 40), cielo=((.42, .55, .80), .75)),
       '13': dict(sol=(SOL13, 6.6, (1.0, .40, .15), .6), cielo=((.20, .30, .66), .50))}


def escena(cual, W, H, cam=CAM):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    s = LUZ[cual]
    bg[0].default_value, bg[1].default_value = (*s['cielo'][0], 1), s['cielo'][1]
    sol(*s['sol'])
    camara(cam['ojo'], cam['mira'], cam['lente'], W, H, cam['corr'])
    return sc


def rebote():
    """la nieve cercana no se ve en la toma de la gente, pero le devuelve la luz"""
    x, z = np.meshgrid(np.linspace(-6, 6, 60), np.linspace(-6, 5, 60))
    g = np.arange(x.size).reshape(x.shape)
    P = np.stack([x, nieve_(x, z, False) - .01, z], -1).reshape(-1, 3)
    o = K.pon(nueva('suelo', bl(P), np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4).tolist()), K.material('nieve', (.82, .85, .90), .9), 20)
    o.visible_camera = False
    return o


def monta(cual, k, W, H, muestras, lejos=False, solo=False):
    cam = CERCA88 if cual == '88' else CAM
    escena(cual, W, H, cam)
    ma = gente()[cual]()
    t = {'88': 3.8 + .95 * k, '13': CLAVE13 * k}[cual] if not lejos else 1.15 + .30 * k
    viste_marcha(ma, f'arista{cual}', t, None, gaf=1.0 if cual == '88' else 0.0, capucha=True, arn=True)
    ruta = f'{SA}arista{cual}_{k:02d}'
    if lejos:                                                                 # la misma persona, llevada arista adelante
        import mathutils
        s = LEJOS[k]
        x, y, z, dx, dz = eje_(s)
        a0, a1 = np.radians(ma.rumbo), np.arctan2(dx, dz)
        q = ma.estado(t)['cadera']
        lx, lz = -dz, dx                                                       # medio metro hacia Pakistán: por el filo no se anda
        ce = np.array((x + .55 * lx, 0, z + .55 * lz))
        ce[1] = nieve_(ce[0], ce[2], False)
        R = mathutils.Matrix.Rotation(a1 - a0, 4, 'Z')
        o0, o1 = mathutils.Vector(bl((q[0], suelo(q[0], q[2]), q[2]))), mathutils.Vector(bl(ce))
        M = mathutils.Matrix.Translation(o1) @ R @ mathutils.Matrix.Translation(-o0)
        for o in bpy.context.scene.objects:
            if o.type not in ('LIGHT', 'CAMERA'):
                o.matrix_world = M @ o.matrix_world
        ruta = f'{SA}lejos13_{k:02d}'
    else:
        rebote()
    exporta(ruta + ('p' if solo else '') + '.npz', dict(cam, W=W, H=H))
    if solo:
        return ruta + 'p.npz'
    marco(ruta + '.npz', .02 if not lejos or k < 2 else .012)
    pases(ruta + '.exr', muestras)


def monta_suelo(cual, W, H, muestras):
    escena(cual, W, H)
    t = time.time()
    x, y, z, F = malla_polar()
    P = np.stack([x, y, z], -1).reshape(-1, 3)
    n = K.material('nieve', (.80, .83, .88), .85, relieve=((5, .020), (19, .010), (60, .004)), brillo=.12)
    o = nueva('suelo', bl(P), F)
    K.pon(o, n, 20)
    q = np.maximum(roca_(x, z), -1.0)
    Q = P.copy()
    Q[:, 1] += np.where(q > -.02, q, -.6).ravel()
    ve = (q.ravel() > -.05)
    F2 = F[ve[F].any(1)]
    u, inv = np.unique(F2, return_inverse=True)
    r = K.material('roca', (.16, .135, .125), .9, relieve=((3, .05), (11, .02), (40, .006)), brillo=.12, tinte=.4)
    if len(u):
        K.pon(nueva('roca', bl(Q[u]), inv.reshape(-1, 4)), r, 21)
    print('malla', len(P), 'roca', len(u), round(time.time() - t, 1), 's', flush=True)
    pases(f'{SA}arista{cual}_suelo.exr', muestras)


if __name__ == '__main__':
    q = sys.argv[1]
    if q == 'cose':
        cual = sys.argv[2]
        ma = gente()[cual]()
        if cual == '88':
            cose_marcha(ma, 'arista88', sys.argv[3], 0.0, 7.6, 1.9)
        else:
            cose_marcha(ma, 'arista13', sys.argv[3], 0.0, CLAVE13 * N13, CLAVE13 / 2)
    elif q == 'monta':
        monta(sys.argv[2], *(int(a) for a in sys.argv[3:7]))
    elif q == 'malla':                                                         # solo la geometría, para un render que ya está hecho
        for k in sys.argv[3:]:
            f = monta(sys.argv[2][:2], int(k), 1920, 1080, 0, lejos=sys.argv[2] == '13l', solo=True)
            os.replace(f, f.replace('p.npz', '.npz'))
    elif q == 'previa':                                                        # en gris y de cerca, para mirar la figura sin esperar al render
        sys.path.insert(0, '..')
        import cv2
        import raster as RA
        for k in sys.argv[3:]:
            d = np.load(monta(sys.argv[2], int(k), 1920, 1080, 0, solo=True))
            V = RA.cuerpo(d['V'])
            ce = .5 * (V.min(0) + V.max(0))
            ima = []
            for az in (0, 90):
                a = np.radians(az)
                cam = RA.CamaraB(620, 820, (ce[0] + 6 * np.sin(a), ce[1] + .25, ce[2] + 6 * np.cos(a)), tuple(ce), 150)
                ima.append(RA.gris(cam, V, d['F'], (-.4, .5, .75) if az == 0 else (.8, .5, .3), d['I']))
            cv2.imwrite(f'{SA}previa_{sys.argv[2]}_{int(k):02d}.jpg', np.concatenate(ima, 1).astype(np.uint8), [1, 88])
    elif q == 'lejos':
        monta('13', *(int(a) for a in sys.argv[2:6]), lejos=True)
    elif q == 'suelo':
        monta_suelo(sys.argv[2], *(int(a) for a in sys.argv[3:6]))
    elif q == 'vista':
        sys.path.insert(0, '..')
        import cv2
        import raster as RA
        from pose57 import malla_rapida, _patron
        x, y, z, F = malla_polar(900, 800)
        G = np.stack([x, y, z], -1).reshape(-1, 3)
        GF = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
        Vs, Fs, k = [G], [GF], len(G)
        q = np.maximum(roca_(x, z), -1.0)
        Q = G.copy()
        Q[:, 1] += np.where(q > -.02, q, -.6).ravel()
        Vs.append(Q); Fs.append(GF[(q.ravel() > -.05)[GF].any(1)] + k); k += len(Q)
        for cual, t in (('88', 0.0), ('13', float(sys.argv[2]) if len(sys.argv) > 2 else 1.6)):
            ma = gente()[cual]()
            v, f = malla_rapida(ma, t, {'p': _patron(ma.c, 'pantalon')['pantalon'], 'a': _patron(ma.c, 'anorak')['anorak']})
            Vs.append(v); Fs.append(f + k); k += len(v)
        cam = RA.CamaraB(1280, 720, **CAM)
        l = np.array(SOL13) * -1
        im = RA.gris(cam, np.concatenate(Vs), np.concatenate(Fs), (.75, .25, .55))
        for m in LEJOS:
            x, y, z, dx, dz = eje_(float(m))
            a = cam.pon(np.array([[x, y, z], [x, y + 1.8, z]]))
            cv2.line(im, tuple(int(v) for v in a[0, :2]), tuple(int(v) for v in a[1, :2]), (60, 60, 255), 2)
        cv2.imwrite(SA + 'arista_vista.jpg', im.astype(np.uint8), [1, 88])
