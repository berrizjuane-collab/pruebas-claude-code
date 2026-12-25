"""saudan.py — 1982: uno que baja del G I con esquís. La ropa se cose en cuatro momentos del viraje y entre ellos se mezcla.

    python saudan.py cose K                 la ropa en la fase K/4 (K = 0..3)
    python saudan.py rueda SALE.png [n]      n fases de un viraje, en fila, para mirarlo
    python saudan.py baja DIR a b            los dibujos a … b−1 de bajada.cuadros(), cada uno en su recorte
"""
import os
import sys

from hoja import *
import bajada as BJ

CLAVES = 4


def ropa_en(c, cual, fase):
    """la prenda en la postura que tiene ahora c, a partir de las dos posturas cosidas más cercanas"""
    from scipy.spatial import cKDTree
    k = (fase % 1) * CLAVES
    i, f = int(k) % CLAVES, k - int(k)
    out = None
    Rg, Tg, ra = c.Rg, c.Tg, c.raiz
    for j, w in ((i, 1 - f), ((i + 1) % CLAVES, f)):
        P, F, R = lee_tela(os.path.join(CAC, f'saudan{j}_%s.npz' % cual))
        if out is None:
            cu = np.unique([q for g in c.G['helper-tights'] for q in g])
            d, n = cKDTree(c.V[cu]).query(R, k=6)
            p = 1 / (d + .004) ** 2
            W = (c.W[cu][n] * (p / p.sum(1, keepdims=True))[..., None]).sum(1)
            out = np.zeros_like(P)
        esquiador(j / CLAVES, c)
        M = np.tensordot(W, np.stack([c.Rg[b] for b in c.orden]), (1, 0))
        t = W @ np.stack([c.Tg[b] for b in c.orden]) + c.raiz
        out += w * np.linalg.solve(M, (P - t)[..., None])[..., 0]                             # la tela, vuelta a la postura de reposo
    c.Rg, c.Tg, c.raiz = Rg, Tg, ra
    M = np.tensordot(W, np.stack([Rg[b] for b in c.orden]), (1, 0))
    return np.einsum('nij,nj->ni', M, out) + W @ np.stack([Tg[b] for b in c.orden]) + ra, F, R


def esqui(c, l, q, col=(.62, .24, .035), largo=2.02):
    """la tabla, clavada a la bota: sigue la ladera, con canto"""
    g = np.radians(q['g'])
    d = np.array((np.sin(g), -.42 * np.cos(g), np.cos(g)))
    d /= np.linalg.norm(d)
    n = np.array((0, 1.0, .42))
    n /= np.linalg.norm(n)
    n = n - d * (n @ d)
    n /= np.linalg.norm(n)
    n = rot(d, -q['inc'] * 1.15) @ n
    e = np.cross(n, d)
    bo = c.punto(f'foot.{l}')
    o = bo - n * (TOB_(c, l) - .004)
    s = np.r_[np.linspace(-.80, .92, 26), np.linspace(.94, 1.22, 14)]
    sube = np.where(s > .92, ((s - .92) / .30) ** 2 * .135, 0)
    an = np.where(s > 1.05, .046 * np.sqrt(np.clip(1 - ((s - 1.05) / .175) ** 2, .02, 1)), .046)
    V, F = [], []
    for a, z, w in zip(s, sube, an):
        for x_, y_ in ((-w, -.011), (w, -.011), (w, .006), (-w, .006)):
            V.append(o + d * a * largo / 2.02 + n * (z + y_) + e * x_)
    m = len(s)
    for i in range(m - 1):
        for j in range(4):
            F.append([4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j])
    F += [[3, 2, 1, 0], [4 * m - 4, 4 * m - 3, 4 * m - 2, 4 * m - 1]]
    ob = nueva('esqui', bl(np.array(V)), F, suave=False)
    K.pon(ob, K.material('esqui', col, .35, brillo=.5), 9)
    V, F = K.caja(o + n * .022 + d * .02, (.058, .036, .30))                                    # la fijación
    b = np.stack([e, n, d])
    V = (np.asarray(V) - (o + n * .022 + d * .02)) @ b + (o + n * .022 + d * .02)
    K.pon(nueva('fijacion', bl(V), F), K.material('fijacion', (.07, .07, .08), .5), 9)
    return o, d, n, e


def TOB_(c, l):
    return c.cab[f'foot.{l}'][1] + TOB


def baston_e(c, l, q):
    """bastón corto con su roseta; clavado cuando toca, y si no, echado hacia atrás"""
    P, _ = puno(c, l)
    k = q['planta'][1 if l == 'L' else 0]
    sg = 1 if l == 'L' else -1
    atras = -q['tf'] * .62 + (0, -.74, 0) + sg * q['ta'] * .22
    clava = q['tf'] * .10 + (0, -1.0, 0) + sg * q['ta'] * .10
    e = atras * (1 - k) + clava * k
    e /= np.linalg.norm(e)
    t = np.linspace(-.10, 1.10, 10)[:, None]
    V, F = K.tubo(P + e * t, np.linspace(.0105, .0070, 10), 10)
    K.pon(nueva('baston', bl(V), F), K.material('baston', (.42, .42, .44), .35, metal=.6), 5)
    a = np.linspace(0, 2 * np.pi, 26)
    u = np.cross(e, (.3, .2, .9)); u /= np.linalg.norm(u)
    w = np.cross(e, u)
    V, F = K.tubo(P + e * 1.02 + .055 * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w), .006, 8, False)
    K.pon(nueva('roseta', bl(V), F), K.material('roseta', (.05, .05, .055), .6), 5)


def viste(c, fase, q):
    s = QUIEN['saudan']
    for cual in ('pantalon', 'anorak'):
        P, F, R = ropa_en(c, cual, fase)
        P, F0 = alisa_borde(P, F), F
        col = np.tile(np.array(s[cual]), (len(P), 1))
        if cual == 'anorak':
            mu = np.minimum(*(np.linalg.norm(R - c.cab[f'wrist.{l}'], axis=1) for l in 'LR'))
            F = [f for f in F if min(mu[i] for i in f) > .080]
            f1 = ss(.30, .33, R[:, 1]) * ss(.42, .39, R[:, 1])                                 # una franja clara en el pecho y las mangas
            col = col + (np.array((.74, .70, .60)) - col) * (.85 * f1)[:, None]
            t = os.path.join(CAC, f'_cuello{os.getpid()}.npz')                                 # el cuello alto, cosido a la boca del anorak
            np.savez(t, P=np.stack([P[:, 0], -P[:, 2], P[:, 1]], -1), F=np.array(F0, dtype=object), R=R)
            cuello(c, t, K.material('cuello', s['anorak'], .62, brillo=.30, relieve=((700, .0005), (45, .0035)), tinte=.14))
            os.remove(t)
        else:
            F = [f for f in F if min(R[i, 1] for i in f) > -.690 and max(R[i, 1] for i in f) < -.012]      # bajo el faldón no hace falta
        o = nueva(cual, bl(P), F)
        K.colorea(o, np.clip(col, 0, 1))
        o.modifiers.new('g', 'SOLIDIFY').thickness = .003
        K.pon(o, K.material(cual, s[cual], atributo='tono', rug=.62, brillo=.30, relieve=((700, .0005), (45, .0035)), tinte=.14), 2 if cual == 'anorak' else 3, 1)
    rostro_f(c, 'saudan', None)
    gorro3(c, 'saudan', s['gorro'])
    gafas_v(c, (.30, .16, .03), (.05, .05, .055))
    manos_f(c, 'saudan')
    botas_f(c, 'saudan')
    for l in 'LR':
        esqui(c, l, q)
        baston_e(c, l, q)


def cuadro(fase, e, W, H, pie=(.5, .68), sube=.10):
    """un dibujo: e px por metro; el punto que pisa cae en pie·(W, H)"""
    mundo_luz((.80, .86, 1.0), .85)
    c = Cuerpo(QUIEN['saudan']['formas'])
    c.nombre = 'saudan'
    _, _, q = esquiador(fase, c)
    viste(c, fase, q)
    sol((.62, -.66, -.42), 4.6, (1.0, .90, .74), 1.0)
    area((-2.6, 2.4, 3.0), (0, .9, 0), 40, 2.0, (.86, .92, 1.0))
    D = 9.0
    lente = e * D * 36 / W
    y0 = ((pie[1] - .5) * H) / e
    x0 = -((pie[0] - .5) * W) / e
    camara((x0, y0 - sube * D * .12, D), (x0, y0, 0), lente, W, H)


if __name__ == '__main__':
    os.chdir(AQUI)
    o = sys.argv[1]
    if o == 'cose':
        k = int(sys.argv[2])
        c = Cuerpo(QUIEN['saudan']['formas'])
        c.nombre = 'saudan'
        p, r, _ = esquiador(k / CLAVES, c)
        co = CORTE['anorak']
        for cual in ('pantalon', 'anorak'):
            HZ.CINTURA, HZ.HOLGURA, HZ.RECTO, HZ.FALDA = co[0], co[1], co[2], co[3]
            HZ.TELAS.clear()
            HZ.TELAS.update(co[4])
            asentada(c, p, r, f'saudan{k}', cual, cuadros=24, sosten=.14, encoge=co[5])
    elif o == 'rueda':
        import cv2
        from revela import lee, tono
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 8
        ims = []
        for i in range(n):
            f = i / n
            cuadro(f, 180, 640, 560)
            t = sys.argv[2] + f'.{i}.exr'
            pases(t, 24)
            C, I, Z_ = lee(t)
            a = np.clip(C[..., 3:4], 0, 1)
            im = np.clip(tono(C, 1.1) * a + np.array((226, 220, 208)) * (1 - a), 0, 255).astype(np.uint8)[..., ::-1].copy()
            cv2.putText(im, f'{f:.3f}', (8, 20), 0, .6, (0, 0, 0), 1)
            ims.append(im)
            os.remove(t)
        cv2.imwrite(sys.argv[2], np.vstack([np.hstack(ims[i:i + 4]) for i in range(0, n, 4)]))
    elif o == 'baja':
        d, a, b = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        os.makedirs(d, exist_ok=True)
        ts = BJ.cuadros()
        for i in range(a, min(b, len(ts))):
            f = os.path.join(d, f'{i:03d}.exr')
            if os.path.exists(f):
                continue
            x, y, s, fa = BJ.donde(ts[i])
            e = float(s) / 1.80
            W, H = BJ.medida(e)
            cuadro(float(fa), e, W, H)
            bpy.context.scene.render.threads_mode, bpy.context.scene.render.threads = 'FIXED', 1
            pases(f[:-4] + '.t.exr', 40)
            os.replace(f[:-4] + '.t.exr', f)
