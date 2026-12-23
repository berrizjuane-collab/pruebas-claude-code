"""libreta.py — la libreta de Montgomerie: dos perfiles a lápiz y un orden. K1, K2.

    python3 libreta.py render ANCHO SALIDA.exr [muestras]
    python3 libreta.py pagina SALIDA.png                      solo la hoja dibujada

La hoja se revela en blanco; el lápiz se guarda aparte (libreta.npz: lapiz, ancho, fuerza), trazo a trazo y ya en perspectiva, para que en el video alguien lo escriba.

El croquis es inventado: las dos siluetas salen del relieve real visto desde el Haramukh (horizonte.py), no de un facsímil de la libreta.
"""
from schoening import *
from equipo import _bola, _cadera, _color, _hebras, _mat, _ojos, _pie, _tronco

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PAG = (.150, .205)                                      # media libreta, en metros
RAYA = ((.150, .694), (.620, .682))                     # el subrayado, en la hoja (u, v)


LAPIZ = []                                              # cada trazo: puntos (u, v) en la hoja, ancho y fuerza


def _mano(d, pts, w, rng, k=1.0):
    """un trazo a lápiz: aprieta y afloja, y nunca es del todo recto"""
    from scipy.interpolate import splev, splprep
    pts = np.asarray(pts, float)
    if len(pts) > 2:
        tk, _ = splprep(pts.T, s=0, k=min(3, len(pts) - 1))
        p = np.array(splev(np.linspace(0, 1, 260), tk)).T
    else:
        p = pts[0] + (pts[1] - pts[0]) * np.linspace(0, 1, 260)[:, None]
    p = p + np.cumsum(rng.normal(0, .10, p.shape), 0) * .35
    LAPIZ.append((p[::20], w, k))
    pr = .75 + .35 * np.sin(np.linspace(0, np.pi, 260)) + .12 * np.sin(np.linspace(0, 19, 260) + rng.random() * 6)
    for a, b, q in zip(p[:-1], p[1:], pr):
        d.line([tuple(a), tuple(b)], fill=int(255 * min(1, .62 * q * k)), width=max(1, int(round(w * q))))


def pagina(W=1500, H=2050, seed=1856, escrita=True):
    """la hoja: papel verjurado, amarillento de menos y gastado; el lápiz encima. → rgb"""
    import cv2
    from PIL import Image, ImageDraw
    from horizonte import panorama
    r = np.random.default_rng(seed)
    f = lambda c: cv2.resize(r.random((int(H / c) + 2, int(W / c) + 2)).astype('f4'), (W, H), interpolation=cv2.INTER_CUBIC) - .5
    im = np.zeros((H, W, 3), 'f4') + (.735, .720, .665)
    im *= (1 + .10 * f(420) + .06 * f(90) + .05 * f(9) + .035 * f(3))[..., None]
    v, u = np.mgrid[0:H, 0:W].astype('f4')
    im *= (1 - .012 * (np.sin(v * 2 * np.pi / 9) > .8))[..., None]
    b = np.minimum(np.minimum(u, W - u), np.minimum(v, H - v)) / W
    im *= (1 - .30 * np.exp(-b / .030) - .10 * np.exp(-b / .12))[..., None] * np.array((1, 1, 1))
    for _ in range(9 if escrita else 0):                                       # humedad y dedos
        x, y, q = r.random() * W, r.random() * H, r.uniform(60, 260)
        d = np.hypot(u - x, v - y) / q + .5 * f(60)
        im *= (1 - .05 * np.exp(-((d - 1) / .06) ** 2) - .035 * (d < 1))[..., None]
    K = 2
    L = Image.new('L', (W * K, H * K), 0)
    d = ImageDraw.Draw(L)
    P = lambda *a: [(x * W * K, y * H * K) for x, y in a]
    # el horizonte, tal como sale del relieve real entre las dos cimas
    p = panorama()
    D, az, el = p['D'], p['az'], p['ele']
    n = D.shape[1]
    top = np.argmax(D > 0, 0).astype(float)
    a0, a1 = 39.2, 44.6
    i = np.linspace((a0 - az[0]) / (az[1] - az[0]) * n, (a1 - az[0]) / (az[1] - az[0]) * n, 420)
    y = np.interp(i, np.arange(n), top)
    y = (y - y.min()) / (y.max() - y.min())
    X_ = np.linspace(.10, .92, 420)
    Y_ = .235 + .150 * y
    for s in range(3):
        q = np.arange(0, 420, 1)
        pts = np.c_[X_[q], Y_[q]] + r.normal(0, .0007, (420, 2)) + (0, .0010 * s)
        for j in range(0, 408, 12):
            LAPIZ.append((pts[j:j + 13] * (W * K, H * K), 7 - s, .75))
        for a, c in zip(pts[:-1], pts[1:]):
            d.line([(a[0] * W * K, a[1] * H * K), (c[0] * W * K, c[1] * H * K)], fill=190 + 30 * s, width=7 - s)
    for k in range(150):                                                        # sombreado de las caras
        j = r.integers(10, 410)
        h = (Y_.max() - Y_[j]) * r.uniform(.15, .8)
        if h < .008:
            continue
        _mano(d, P((X_[j], Y_[j] + .004), (X_[j] + h * .22, Y_[j] + h)), 4.0, r, .55)
    k2, k1 = np.argmin(np.where(X_ < .52, Y_, 9)), np.argmin(np.where(X_ > .52, Y_, 9))
    def ka(x, y, h, k=1.0, w=9):
        _mano(d, P((x, y - h), (x - .004, y - h * .5), (x - .006, y)), w, r, 1.15 * k)
        _mano(d, P((x + h * .62, y - h * .97), (x + h * .30, y - h * .66), (x + .002, y - h * .46)), w * .9, r, 1.05 * k)
        _mano(d, P((x + .002, y - h * .48), (x + h * .28, y - h * .30), (x + h * .66, y + h * .03)), w, r, 1.1 * k)
    def uno(x, y, h, k=1.0, w=9):
        _mano(d, P((x - h * .16, y - h * .74), (x, y - h * .97)), w * .7, r, k)
        _mano(d, P((x, y - h), (x - .003, y - h * .5), (x - .005, y)), w, r, 1.15 * k)
    def dos(x, y, h, k=1.0, w=9):
        _mano(d, P((x - h * .20, y - h * .72), (x - h * .06, y - h * .98), (x + h * .20, y - h * .95), (x + h * .22, y - h * .62), (x - h * .05, y - h * .22), (x - h * .24, y - .001)), w, r, 1.1 * k)
        _mano(d, P((x - h * .25, y - .001), (x, y - h * .045), (x + h * .32, y + h * .015)), w, r, 1.1 * k)
    ka(X_[k1] - .012, Y_[k1] - .012, .030, 1.0, 8), uno(X_[k1] + .018, Y_[k1] - .012, .030, 1.0, 8)                  # las marcas sobre cada cima
    ka(X_[k2] - .012, Y_[k2] - .012, .030, 1.0, 8), dos(X_[k2] + .020, Y_[k2] - .012, .030, 1.0, 8)
    ka(.235, .505, .060, 1.15, 15), uno(.330, .505, .060, 1.15, 15)
    ka(.215, .660, .115, 1.3, 26), dos(.400, .660, .115, 1.3, 26)
    for j in range(5):                                                          # y las medidas: renglones que no se llegan a leer
        y0, x, xs = .770 + .042 * j, .150, []
        while x < .60 + .22 * r.random():
            xs.append((x, y0 + r.normal(0, .0045)))
            x += .0095
        for a in range(0, len(xs) - 6, 9):
            if len(xs[a:a + 8]) > 3:
                _mano(d, P(*xs[a:a + 8]), 4.6, r, .62)
    for j, (p_, w_, k_) in enumerate(LAPIZ):
        LAPIZ[j] = (p_ / (W * K, H * K), w_ / (W * K), k_)
    if not escrita:
        return np.clip(im, 0, 1)
    m = np.asarray(L.resize((W, H), Image.LANCZOS), 'f4') / 255
    gr = np.clip(.70 + 1.1 * f(2.2) + .5 * f(5), 0, 1)                          # el grafito agarra en el grano
    m = np.clip(m * (.55 + .75 * gr), 0, .92)[..., None]
    return np.clip(im * (1 - m) + np.array((.070, .072, .085)) * m, 0, 1)


def monta(W, H, sal, muestras=32):
    import cv2
    sc = E.nuevo(1)
    ob = {}
    # ---- la hoja y la libreta
    f = os.path.join(CU.CACHE, 'pagina.png')
    cv2.imwrite(f, (pagina(escrita=False)[..., ::-1] * 255).astype('u1'))
    n = 60
    a, b = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n))
    def hoja(lado):
        x = (a if lado > 0 else a - 1) * PAG[0]
        y = (.5 - b) * PAG[1]
        d = np.abs(x) / PAG[0]
        z = .0115 * np.exp(-((d - .22) / .20) ** 2) - .009 * np.exp(-d / .06) + .0016 * np.sin(4 * d + 3 * b) + .004 * np.clip(d - .8, 0, 1) * (b - .3)
        return np.stack([x, y, z], -1).reshape(-1, 3)
    F = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(n - 1) for i in range(n - 1)]
    for lado in (1,):
        o = E.malla('hoja', hoja(lado), F, None, sub=1)
        m = bpy.data.materials.new('hoja')
        m.use_nodes = True
        nt = m.node_tree
        bs = nt.nodes['Principled BSDF']
        bs.inputs['Roughness'].default_value = .85
        if lado > 0:
            t = nt.nodes.new('ShaderNodeTexImage')
            t.image = bpy.data.images.load(f)
            nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
            l = o.data.uv_layers.new(name='uv')
            uv = np.stack([a, 1 - b], -1).reshape(-1, 2)
            l.data.foreach_set('uv', np.concatenate([uv[q] for q in F]).astype('f4').ravel())
        else:
            bs.inputs['Base Color'].default_value = (.42, .40, .34, 1)
        o.data.materials.append(m)
        o.pass_index = 3
    r = np.random.default_rng(3)
    for k in range(1, 9):                                                       # el canto: hojas debajo
        for lado in (1,):
            V = hoja(lado) * (1 + .004 * r.random(), 1 + .006 * r.random(), 1) - (0, 0, .0011 * k)
            E.malla('canto', V, F, _mat('canto', (.40, .38, .32), .9)).pass_index = 3
    cu = _mat('tapa', (.045, .030, .024), .55, tejido=200)
    VE.caja('tapa', np.array((PAG[0] / 2, 0, -.0145)), np.eye(3), (PAG[0] / 2 + .005, PAG[1] / 2 + .006, .0026), cu, 1).pass_index = 5
    q = lambda u_, v_: np.array((u_ * PAG[0], (.5 - v_) * PAG[1], 0))
    # el lápiz, posado: aquí ya no escribe nadie. El subrayado lo hará la línea
    ma, la_, mi = _mat('madera', (.40, .26, .14), .6), _mat('laca', (.045, .048, .060), .35, brillo=.6), _mat('mina', (.05, .05, .055), .4)
    a0, a1 = q(.70, .845) + (0, 0, .0125), q(1.42, .640) + (0, 0, .0105)
    d = (a1 - a0) / np.linalg.norm(a1 - a0)
    for o in (tubo('mina', [a0, a0 + d * .004], [.0002, .0009], mi, 8), tubo('punta', [a0 + d * .004, a0 + d * .021], [.0009, .0037], ma, 7), tubo('lapiz', [a0 + d * .021, a1], .0037, la_, 7)):
        o.pass_index = 5
    # ---- la piedra donde se apoya, la luz rasante de altura
    roca(_mat('roca', (.075, .080, .095), .8, tejido=30), DM(np.array((.0, -.02, -.118))), (4.6, .84, 3.6), 77).pass_index = 7
    ce = q(.45, .5)
    E.luz(ce + (-.75, .55, .42), ce, 9.5, .10, (1.0, .97, .92))
    E.luz(ce + (.9, -.4, .7), ce, 3.2, .7, (.55, .70, 1.0))
    E.ambiente((.40, .50, .74), .24)
    cam = E.camara(a=q(.18, .50) + (0, 0, .006), az=-5, alt=58, dist=.42, lente=62)
    cam.rotation_euler.rotate_axis('Z', np.radians(7))
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = .40, 5.6
    pts = dict(raya0=q(*RAYA[0]) + (0, 0, .009), raya1=q(*RAYA[1]) + (0, 0, .009), k2=q(.34, .60) + (0, 0, .009), k1=q(.28, .475) + (0, 0, .009))
    q3 = lambda u_, v_: (u_ * PAG[0], (.5 - v_) * PAG[1], .0115 * np.exp(-((u_ - .22) / .20) ** 2) - .009 * np.exp(-u_ / .06) + .0016 * np.sin(4 * u_ + 3 * v_) + .004 * max(u_ - .8, 0) * (v_ - .3))
    tz = {f'{i}_{j}': np.array(q3(*p)) for i, (p_, _, _) in enumerate(LAPIZ) for j, p in enumerate(p_)}
    tz = FI.puntos_en_cuadro(sc, cam, tz)
    np.savez(sal.replace('.exr', '.npz'), lapiz=np.stack([np.stack([tz[f'{i}_{j}'] for j in range(13)]) for i in range(len(LAPIZ))]), ancho=np.array([w for _, w, _ in LAPIZ]), fuerza=np.array([k for _, _, k in LAPIZ]),
             **FI.puntos_en_cuadro(sc, cam, pts))
    pases(sal, W, H, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'pagina':
        import cv2
        cv2.imwrite(sys.argv[2], (pagina()[..., ::-1] * 255).astype('u1'))
    else:
        W = int(sys.argv[2])
        monta(W, W * 9 // 16, os.path.abspath(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 32)
