"""pelo.py — melenas que nacen del cuero cabelludo y tabiques de pluma. Viene de videos-ochomiles/annapurna/."""
from alpinista import lee_tela
from gente import *


def cuero(c):
    """dónde nace el pelo, en la cabeza en reposo"""
    e = ojo_ref(c)
    zz, yy = (-0.30, -0.150, -0.115, -0.085, -0.055, -0.030, 0.0, 0.04), (-0.060, -0.055, -0.020, 0.012, 0.030, 0.050, 0.070, 0.074)
    return lambda V: ss(-0.004, 0.006, V[:, 1] - e[1] - np.interp(V[:, 2] - e[2], zz, yy)) * (V[:, 1] > e[1] - 0.07) * (np.hypot(V[:, 0], V[:, 2] - 0.045) < 0.2)


def melena(c, malla, ropa, color, largo=0.30, n=15000, raya=0.0, rizo=0.0, viento=(0.10, 0, 0.0), seed=1, grueso=0.00042, vol=0.022, m=22, sin_flequillo=False, bajo=None):
    """mechones que nacen en el cuero cabelludo, resbalan por la cabeza y caen sobre los hombros"""
    from scipy.spatial import cKDTree
    V, F, W = malla
    r = np.random.default_rng(seed)
    P = c.piel(V=V, W=W)
    N = normales(P, F)
    T = np.array([(f[0], f[k], f[k + 1]) for f in F for k in range(1, len(f) - 1)])
    q = cuero(c)(V)
    if sin_flequillo:                                   # asoma por debajo del gorro, no por delante
        q = q * (V[:, 2] < ojo_ref(c)[2] - 0.052)
    if bajo is not None:                                # solo el pelo que nace por debajo del borde del gorro
        q = q * ss(bajo + 0.006, bajo - 0.006, V[:, 1] - ojo_ref(c)[1])
    T = T[q[T].min(1) > 0.35]
    a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    t = T[r.choice(len(T), n, p=a / a.sum())]
    u = r.dirichlet((1, 1, 1), n)[..., None]
    p, v0, no = (P[t] * u).sum(1), (V[t] * u).sum(1), (N[t] * u).sum(1)
    e = ojo_ref(c)
    R = c.Rg['head']
    lado = np.tanh((v0[:, 0] - raya) / 0.012)
    d = np.c_[lado * 0.9, 0.25 * np.ones(n), -0.35 - 2.0 * np.clip(e[1] + 0.10 - v0[:, 1], 0, 0.1)] @ R.T
    d = d - no * (d * no).sum(1, keepdims=True) + 0.25 * no
    # mechones: cada pelo sigue a un guía
    g = r.choice(n, 260, replace=False)
    gi = cKDTree(p[g]).query(p + r.normal(size=(n, 3)) * 0.004)[1]
    ob = [(P, N)]
    for ta in ropa:
        Q, Fq, _ = lee_tela(ta)
        ob.append((Q, normales(Q, Fq)))
    ob = np.concatenate([o[0] for o in ob]), np.concatenate([o[1] for o in ob])
    ar = cKDTree(ob[0])
    capa = 0.004 + vol * r.random(n) ** 1.5
    L = largo * r.uniform(0.78, 1.08, n) / m
    fa, ej = r.random((260, 2)) * 6.28, r.normal(size=(260, 3))
    pasos, vi = [p], np.asarray(viento, float)
    for k in range(m):
        s = k / m
        d = d / np.linalg.norm(d, axis=1, keepdims=True)
        x = np.stack([np.sin(fa[gi, 0] + k * (0.55 + 1.6 * rizo)), 0 * s * np.ones(n), np.cos(fa[gi, 1] + k * (0.5 + 1.5 * rizo))], 1)
        d = 0.70 * d + 0.36 * np.array((0, -1.0, 0)) + vi * s * (0.6 + 0.4 * np.sin(fa[gi, :1])) + (0.09 + 0.75 * rizo) * x + 0.05 * r.normal(size=(n, 3))
        p = p + d / np.linalg.norm(d, axis=1, keepdims=True) * L[:, None]
        di, i = ar.query(p)
        h = ((p - ob[0][i]) * ob[1][i]).sum(1)
        pu = np.clip(capa - h, 0, 0.03) * (di < 0.07)
        p = p + ob[1][i] * pu[:, None]
        pasos.append(p)
    Q = np.stack(pasos, 1)
    s = np.linspace(0, 1, m + 1)[None, :, None]
    Q = Q + (Q[g][gi] + (Q[:, :1] - Q[g][gi][:, :1]) * (1 - 0.5 * s) - Q) * (0.62 * s ** 0.6)          # se juntan hacia la punta
    h = bpy.data.hair_curves.new('melena')
    h.add_curves([m + 1] * n)
    h.position_data.foreach_set('vector', bl(Q.reshape(-1, 3)).astype(np.float32).ravel())
    ra = h.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', np.tile(grueso * np.linspace(1, 0.45, m + 1), n).astype(np.float32))
    o = bpy.data.objects.new('melena', h)
    bpy.context.scene.collection.objects.link(o)
    K.pon(o, K.material('pelo', color, 0.42, brillo=0.55, tinte=0.35), 3)
    # debajo, el cuero cabelludo del mismo color, para que no se vea la piel entre mechones
    casquete(c, K.material('raiz', tuple(0.55 * x for x in color), 0.8, brillo=0.2, relieve=((300, 0.0015),), tinte=0.3), 3, baja=-0.14, frente=0.66, holgura=0.0008, canal=0.0006, nuca=0.45, grueso=0.0015)


def acolcha(i, P, F, R, c):
    """los tabiques de la pluma: la tela se hincha entre costura y costura, cada cámara a su manera, y se frunce junto al hilo"""
    P = alisa(P, F, 5)
    N = normales(P, F)
    bra = (np.abs(R[:, 0]) > 0.19) & (R[:, 1].min() > -.3)                     # en el pantalón no hay mangas: los tabiques dan la vuelta a la pierna
    y = np.where(bra, np.abs(R[:, 0]) * 1.0, R[:, 1]) / 0.062
    k = np.floor(y)
    h = np.abs(np.sin(np.pi * y)) ** 0.55
    ab = R[bra] if bra.any() else R
    fi = np.where(bra, np.arctan2(R[:, 2] - np.median(ab[:, 2]), R[:, 1] - np.median(ab[:, 1])), np.arctan2(R[:, 2] - 0.01, R[:, 0]))
    fr = np.where(bra, 0.45, 1.0)
    pl = np.sin(fi * fr * (21 + 4 * (k % 3)) + 2.4 * k) + 0.7 * np.sin(fi * fr * (33 + 5 * (k % 2)) + 4.1 * k)
    am = 1 + 0.30 * np.sin(fi * (2 + k % 3) + 1.9 * k) + 0.12 * np.sin(fi * 7 + 3.1 * k)
    return P + N * (0.0112 * h * am + 0.0021 * pl * (1.15 - h) - 0.003)[:, None]
