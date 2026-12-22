"""primer_plano.py — lo que se pinta encima (README §5): bosque, pinos azules, cabaña, pasto y flores.

Cada función devuelve trazos con una clave de profundidad; al final se ordenan de atrás hacia delante.
  · Los árboles lejanos se plantan donde Sentinel-2 ve bosque, con su tamaño real a esa distancia.
  · Los pinos cercanos siguen la forma del Pinus wallichiana: fuste limpio, verticilos, ramas que caen
    y se levantan en la punta, y manojos de acículas largas y colgantes, verde azulado.
"""
import numpy as np

from base import F32, lum, mix, ramp, ruido1d, smooth
from objetivo import BRUMA, cresta_cercana, cresta_lejana
from pintor import HEBRA, PINCEL, PLANO

SOL = np.array([-0.93, 0.33, 0.19])          # izquierda, arriba, hacia el espectador

FRONDA = [(0.0, (12, 22, 34)), (0.22, (21, 40, 52)), (0.46, (39, 67, 74)), (0.70, (74, 105, 98)), (0.88, (124, 142, 108)),
          (1.0, (190, 184, 130))]
FRONDA_SOMBRA = [(0.0, (13, 22, 36)), (0.5, (26, 42, 56)), (1.0, (54, 76, 86))]


def _pack(P, cnt, w0, w1, c0, c1, tipo, masc, clave, seco=0.0):
    n = len(cnt)
    f = lambda x, t: np.broadcast_to(np.asarray(x, t), (n,)).copy()
    return dict(P=np.asarray(P, F32), cnt=np.asarray(cnt, np.int32), w0=f(w0, F32), w1=f(w1, F32),
                c0=np.broadcast_to(np.asarray(c0, F32), (n, 3)).copy(), c1=np.broadcast_to(np.asarray(c1, F32), (n, 3)).copy(),
                tipo=f(tipo, np.uint8), masc=f(masc, np.int8), clave=f(clave, np.float64), seco=f(seco, F32))


def junta(bloques, K=None):
    """une bloques de trazos rellenando los recorridos a un mismo número de puntos"""
    bloques = [b for b in bloques if b is not None and len(b['cnt'])]
    K = K or max(b['P'].shape[1] for b in bloques)
    P = [b['P'] if b['P'].shape[1] == K else np.concatenate(
        [b['P'], np.repeat(b['P'][:, -1:], K - b['P'].shape[1], 1)], 1) for b in bloques]
    d = {k: np.concatenate([b[k] for b in bloques]) for k in bloques[0] if k != 'P'}
    d['P'] = np.concatenate(P)
    return d


def ordena(d, idx):
    return {k: v[idx] for k, v in d.items()}


def aplana(d):
    """recorridos rellenos → puntos concatenados"""
    K = d['P'].shape[1]
    return d['P'][np.arange(K)[None, :] < d['cnt'][:, None]]


def _curva(p0, p1, p2, k):
    """bézier cuadrática vectorizada con k puntos"""
    t = np.linspace(0, 1, k)[None, :, None]
    return (1 - t) ** 2 * p0[:, None] + 2 * t * (1 - t) * p1[:, None] + t * t * p2[:, None]


# ---------------------------------------------------------------- pino azul
def pino(rng, U, x, y, h, clave, niveles=40, ramas=10, densidad=1.0, copa=0.30, ancho=0.135, incl=0.0, abierto=0.3,
         luz=1.0, bruma=0.0, col_bruma=BRUMA, claro=1.0):
    """x, y = pie del tronco (px); h = altura (px). `abierto` 0 = aguja estrecha (abeto y pícea del mismo bosque),
    1 = pino azul maduro: pocas ramas largas y horizontales con penachos en las puntas.
    Se pinta como se pinta un pino: ramas de atrás, tronco, ramas de delante; de la punta hacia abajo; y cada rama
    en tres cargas: sombra por debajo, media tinta y luz por encima."""
    curvo = rng.uniform(-0.006, 0.006)
    fas = rng.random() * 6.28
    eje = lambda t: x + incl * h * t + curvo * h * np.sin(3.0 * t + fas)
    # --- verticilos, cada vez más juntos hacia la punta
    i = np.arange(niveles)
    t = copa + (0.975 - copa) * ((i + 0.55 * rng.random(niveles)) / niveles) ** (0.92 - 0.12 * abierto)
    f = (t - copa) / (1 - copa)
    perfil = (1 - f) ** (0.92 - 0.25 * abierto) * smooth(-0.10, 0.16 + 0.10 * abierto, f)
    R = ancho * h * perfil * (1 - 0.35 * smooth(0.55, 1.0, f)) * rng.uniform(0.70, 1.18, niveles) + 0.002 * h
    n = niveles * ramas
    T, F, RR = np.repeat(t, ramas), np.repeat(f, ramas), np.repeat(R, ramas)
    phi = 2 * np.pi * (np.tile(np.arange(ramas), niveles) + rng.random(n)) / ramas + np.repeat(rng.random(niveles) * 6.28, ramas)
    lr = RR * rng.uniform(0.50, 1.15, n) * (1 + 0.45 * abierto * (rng.random(n) < 0.12))
    vive = rng.random(n) > 0.06 + 0.34 * abierto * (1 - F)      # huecos: la copa deja ver el cielo
    T, F, lr, phi = T[vive], F[vive], lr[vive], phi[vive]
    n = len(T)
    cx, sz = np.cos(phi), np.sin(phi)
    sube = mix(-0.10, 0.80, F ** 2.2) + rng.normal(0, 0.09, n)   # abajo cuelgan, arriba apuntan al cielo
    cae = mix(0.42, 0.18, F) * (1 - 0.45 * abierto)
    punta = mix(0.24, 0.10, F)                                  # la punta de la rama se levanta
    ry = lambda s, b: -lr[b] * (sube[b] * s - cae[b] * s ** 2 + punta[b] * s ** 3)

    def manojo(por_rama, dy, dtono, wk, lk, solo=None):
        """trazos a lo largo de las ramas, en abanico alrededor de la dirección de la rama"""
        m = max(1, int(round(por_rama * densidad)))
        b = np.repeat(np.arange(n), m)
        if solo is not None:
            b = b[solo[b]]
        k = len(b)
        if k == 0:
            return None
        s = (rng.random(k) ** (0.85 - 0.35 * abierto)) * (0.86 - 0.10 * abierto) + 0.10 + 0.10 * abierto
        bx = eje(T[b]) + cx[b] * lr[b] * s
        by = y - T[b] * h + ry(s, b) + sz[b] * lr[b] * 0.10 + dy * h
        # tangente de la rama en pantalla
        ds = 0.08
        tx, ty = cx[b] * lr[b] * ds, ry(s + ds, b) - ry(s, b) + sz[b] * lr[b] * 0.10 * ds
        tn = np.hypot(tx, ty) + 1e-6
        lat = np.abs(cx[b])
        tx, ty = tx / tn * (0.35 + 0.65 * lat), ty / tn
        a = rng.normal(0, 0.42 + 0.35 * (1 - lat), k)
        ux = tx * np.cos(a) - ty * np.sin(a)
        uy = tx * np.sin(a) + ty * np.cos(a) + mix(0.34, -0.45, F[b] ** 2.5) * (1 - 0.25 * abierto)
        nn = np.hypot(ux, uy) + 1e-6
        ux, uy = ux / nn, uy / nn
        largo = lk * h * (0.046 * (1 - F[b]) ** 0.85 + 0.0065) * rng.uniform(0.55, 1.30, k)
        largo = np.maximum(largo, 3.4 * U)
        p0 = np.stack([bx, by], -1)
        p2 = p0 + np.stack([ux, uy], -1) * largo[:, None]
        p1 = 0.5 * (p0 + p2) + np.stack([0 * largo, -0.10 * largo], -1)
        P = _curva(p0, p1, p2, 3)
        w = np.maximum(wk * h * mix(0.0066, 0.0036, F[b]) * rng.uniform(0.7, 1.35, k), 1.3 * U)
        nx = cx[b] * s
        lm = 0.34 - 0.62 * nx + 0.12 * sz[b] * s + 0.12 * F[b]
        lm = lm * (0.45 + 0.55 * s) + dtono + rng.normal(0, 0.07, k)
        c = ramp(FRONDA, np.clip(lm, 0, 1)) * luz + ramp(FRONDA_SOMBRA, np.clip(lm + 0.05, 0, 1)) * (1 - luz)
        c = c * claro + rng.normal(0, 3.5, (k, 1))
        c = c + (np.asarray(col_bruma, F32) - c) * bruma
        d = _pack(P, np.full(k, 3), w, 0.40 * w, c, c * 1.08 + np.array((4, 4, 0)), PINCEL, 1, clave)
        d['_b'], d['_s'] = b, s
        return d
    ilum = (cx < 0.35) & (rng.random(n) < 0.85)
    capas = [manojo(5, 0.0085, -0.20, 1.25, 1.05), manojo(6, 0.0, 0.03, 1.0, 1.0), manojo(4, -0.0060, 0.27, 0.72, 0.85, ilum)]
    ks = [np.full(len(c['cnt']), q) for q, c in enumerate(capas) if c is not None]
    capas = [c for c in capas if c is not None]
    q = np.concatenate(ks)
    bb = np.concatenate([c.pop('_b') for c in capas])
    for c in capas:
        c.pop('_s')
    hojas = junta(capas)
    fr = sz[bb] > -0.05
    piso = np.round((1 - T[bb]) * niveles * 1.2)
    o = np.lexsort((rng.random(len(q)), q, np.repeat(0, len(q)) + (sz[bb] * 3).astype(int), piso, fr))
    hojas = ordena(hojas, o)
    nd = int((~fr).sum())
    # --- tronco: sombra, media tinta y luz, corteza y tocones
    tt = np.linspace(0, 1.0, 7)
    ex, ey = eje(tt), y - tt * h
    wt = 0.0185 * h
    vela = lambda c: (lambda q_: q_ + (np.asarray(col_bruma, F32) - q_) * bruma)(np.asarray(c, F32) * (0.55 + 0.45 * luz))

    def tr(dx, w0, w1, col, t1=1.0):
        sel = tt <= t1
        q_ = np.stack([ex + dx * wt * (1 - 0.85 * tt), ey], -1)[None]
        return _pack(q_, [int(sel.sum())], w0 * wt, w1 * wt, vela(col), vela(col) * 0.92, PINCEL, 1, clave)
    tronco = [tr(0.0, 1.0, 0.12, (44, 38, 48)), tr(-0.12, 0.55, 0.07, (98, 78, 72)), tr(-0.32, 0.20, 0.03, (176, 138, 106), 0.75)]
    nc = 60
    tc = rng.random(nc) ** 1.2 * 0.70
    dc = rng.uniform(-0.44, 0.44, nc)
    q0 = np.stack([eje(tc) + dc * wt * (1 - 0.85 * tc), y - tc * h], -1)
    q1 = q0 + np.stack([rng.normal(0, 0.05, nc) * wt, -rng.uniform(0.5, 1.6, nc) * wt], -1)
    cc = np.where((dc < -0.05)[:, None], np.array((158, 122, 96)), np.array((62, 50, 58))) * rng.uniform(0.75, 1.2, (nc, 1))
    cc = cc * (0.55 + 0.45 * luz) + (np.asarray(col_bruma) - cc) * bruma
    tronco.append(_pack(np.stack([q0, 0.5 * (q0 + q1), q1], 1), np.full(nc, 3), 0.13 * wt, 0.06 * wt, cc, cc, PINCEL, 1, clave))
    r_ = np.nonzero(sz < 0.5)[0]
    r_ = r_[: 140]
    r_ = rng.permutation(np.nonzero(np.abs(cx) > 0.3)[0])[:110]
    sr = np.array([0.0, 0.3, 0.6, 0.85])[None, :]
    rx = eje(T[r_])[:, None] + (cx[r_] * lr[r_])[:, None] * sr
    ryy = (y - T[r_] * h)[:, None] - lr[r_][:, None] * (sube[r_][:, None] * sr - cae[r_][:, None] * sr ** 2 + punta[r_][:, None] * sr ** 3)
    tronco.append(_pack(np.stack([rx, ryy], -1), np.full(len(r_), 4), 0.15 * wt, 0.04 * wt, vela((56, 46, 54)), vela((56, 46, 54)), PINCEL, 1, clave))
    nt = 10 + int(8 * abierto)
    ts = rng.uniform(0.10, copa + 0.05, nt)
    sg = rng.choice([-1, 1], nt)
    ls = rng.uniform(0.010, 0.045, nt) * h
    a0 = np.stack([eje(ts), y - ts * h], -1)
    a1 = a0 + np.stack([sg * ls, ls * rng.uniform(-0.10, 0.50, nt)], -1)
    tronco.append(_pack(np.stack([a0, 0.5 * (a0 + a1) + [0, -0.06 * wt], a1], 1), np.full(nt, 3), 0.12 * wt, 0.03 * wt, vela((66, 56, 62)), vela((66, 56, 62)), PINCEL, 1, clave))
    # la guía: la punta fina que remata el árbol
    ng = 16
    tg = rng.uniform(0.950, 1.004, ng)
    sg = rng.choice([-1, 1], ng) * rng.uniform(0.1, 0.8, ng)
    g0 = np.stack([eje(tg), y - tg * h], -1)
    lg = np.maximum(0.016 * h * (1.03 - tg) / 0.06, 2.6 * U)
    g1 = g0 + np.stack([sg * lg * (0.25 + 0.75 * (tg < 0.985)), -lg * rng.uniform(0.6, 1.4, ng)], -1)
    cg = ramp(FRONDA, np.clip(0.42 - 0.25 * sg + rng.normal(0, 0.06, ng), 0, 1)) * (0.55 + 0.45 * luz)
    cg = cg + (np.asarray(col_bruma) - cg) * bruma
    guia = _pack(np.stack([g0, 0.5 * (g0 + g1), g1], 1), np.full(ng, 3), max(0.0036 * h, 1.4 * U), max(0.0014 * h, 0.7 * U), cg, cg, PINCEL, 1, clave)
    return junta([ordena(hojas, np.arange(nd)), junta(tronco), guia, ordena(hojas, np.arange(nd, len(q)))], 7)


# ---------------------------------------------------------------- bosque lejano (Sentinel-2)
def bosque(e, rng, dmin=230, dmax=5200, cobertura=1.15):
    """árboles de 5 a 300 px donde el satélite ve bosque; cada uno, unas decenas de toques"""
    V, m, U = e.V, e.m, e.ctx.U
    W, H = e.ctx.W, e.ctx.H
    d = V.dist
    nd = V.muestra(m['ndvi'])
    s2 = V.muestra(m['rgb'])
    ls = 0.30 * s2[..., 0] + 0.45 * s2[..., 1] + 0.25 * s2[..., 2]
    fm = smooth(0.42, 0.62, nd) * smooth(0.125, 0.070, ls)
    luzp = e.lz
    lit = V.muestra(luzp['lam']) * (1 - V.muestra(luzp['sh']))
    n0 = 420000
    u0, v0 = rng.random(n0), 0.30 + 0.56 * rng.random(n0)
    r1, r2, r3 = rng.random(n0), rng.random(n0), rng.random(n0)
    px, py = u0 * W, v0 * H
    ix, iy = np.minimum(px.astype(int), W - 1), np.minimum(py.astype(int), H - 1)
    dd = d[iy, ix]
    hm = 15 + 15 * r1 ** 0.8                               # altura real, m
    hp = hm * V.f / np.maximum(dd, 1)
    area = W * 0.56 * H / n0                               # px² por candidato
    pr = cobertura * area / (0.30 * np.maximum(hp, 1) ** 2) * fm[iy, ix] ** 1.2
    # el claro del glaciar no se tapa: a la izquierda el bosque cercano se aclara
    uc = e.u_cuadro(u0) if hasattr(e, 'u_cuadro') else u0       # la vista ancha de la ventana usa la misma regla
    vent = smooth(0.03, 0.10, uc) * smooth(0.46, 0.36, uc)
    pr = pr * (1 - 0.97 * vent * smooth(1500, 900, dd))
    ok = (dd > dmin) & (dd < dmax) & (hp > 6.0 * U) & (r2 < pr) & (hp < 190 * U)
    px, py, dd, hp, lt = px[ok], py[ok], dd[ok], hp[ok], lit[iy, ix][ok]
    r3 = r3[ok]
    o = np.argsort(-dd)
    px, py, dd, hp, lt, r3 = px[o], py[o], dd[o], hp[o], lt[o], r3[o]
    n = len(px)
    out = []
    grande = hp > 95 * U
    for i in np.nonzero(grande)[0]:                         # los más próximos, con el pino completo pero más parco
        hz = float(np.clip(0.01 + dd[i] / 14500, 0, 0.32))
        out.append(pino(rng, U, px[i], py[i], hp[i], -dd[i], niveles=18, ramas=7, densidad=0.55,
                        copa=rng.uniform(0.08, 0.24), ancho=rng.uniform(0.11, 0.16), incl=rng.normal(0, 0.012),
                        abierto=rng.random() ** 2, luz=float(smooth(0.05, 0.35, lt[i])), bruma=hz))
    g = np.nonzero(~grande)[0]
    # toques: niveles × (izquierda iluminada, centro, derecha en sombra)
    for niv, sel in ((6, g[hp[g] < 26 * U]), (10, g[hp[g] >= 26 * U])):
        if len(sel) == 0:
            continue
        k = len(sel)
        h, x, y, L = hp[sel], px[sel], py[sel], smooth(0.05, 0.35, lt[sel])
        hz = np.clip(0.015 + dd[sel] / 14500, 0, 0.32)
        esb = rng.uniform(0.150, 0.215, k)
        lev = (np.arange(niv) + 0.4) / niv
        t = np.repeat(lev[None], k, 0) + rng.normal(0, 0.02, (k, niv))
        R = esb[:, None] * h[:, None] * np.maximum(1.03 - t, 0.03) ** 0.95 * rng.uniform(0.75, 1.15, (k, niv))
        bl = []
        for lado, l0, l1, lum_ in ((1, 0.05, 1.0, 0.10), (0, -0.45, 0.45, 0.30), (-1, 0.05, 1.0, 0.64)):
            sg = 1.0 if lado == 0 else float(lado)
            xa = x[:, None] + (l0 if lado else -0.40) * R * sg
            xb = x[:, None] + (l1 if lado else 0.40) * R * sg
            ya = y[:, None] - t * h[:, None]
            cae = 0.40 * R * (1 if lado else 0.25)
            P = np.stack([np.stack([xa, ya], -1), np.stack([0.5 * (xa + xb), ya + 0.35 * cae], -1), np.stack([xb, ya + cae], -1)], 2)
            tono = np.clip(lum_ + rng.normal(0, 0.09, (k, niv)) + 0.10 * t, 0, 1)
            c = ramp(FRONDA, tono) * L[:, None, None] + ramp(FRONDA_SOMBRA, tono) * (1 - L)[:, None, None]
            c = c + (np.asarray(BRUMA) - c) * hz[:, None, None]
            w = np.maximum(0.98 * h[:, None] / niv * rng.uniform(0.7, 1.15, (k, niv)) * (1.20 - 0.95 * t), 1.3 * U)
            bl.append((P, c, w))
        P = np.stack([b[0] for b in bl], 2).reshape(-1, 3, 2)
        c = np.stack([b[1] for b in bl], 2).reshape(-1, 3)
        w = np.stack([b[2] for b in bl], 2).reshape(-1)
        cl = np.repeat(-dd[sel], niv * 3)
        out.append(_pack(P, np.full(len(c), 3), w, 0.55 * w, c, c, PINCEL, 1, cl))
    r = junta(out, 7)
    return ordena(r, np.argsort(r['clave'], kind='stable')), n


# ---------------------------------------------------------------- pinos del prado
#        u      v_pie   alto(H)  copa  ancho  incl.  abierto
PINOS = [(0.972, 0.960, 0.900, 0.33, 0.150, -0.012, 0.85),
         (0.893, 0.915, 0.640, 0.26, 0.128, 0.010, 0.15),
         (0.835, 0.876, 0.400, 0.20, 0.140, -0.006, 0.30),
         (0.788, 0.852, 0.245, 0.14, 0.150, 0.010, 0.20),
         (1.015, 0.885, 0.520, 0.22, 0.150, 0.000, 0.30),
         (0.018, 0.948, 0.740, 0.34, 0.150, 0.014, 0.90),
         (0.080, 0.897, 0.455, 0.22, 0.135, -0.008, 0.15),
         (0.128, 0.870, 0.275, 0.15, 0.145, 0.006, 0.35),
         (-0.018, 0.885, 0.480, 0.24, 0.150, 0.004, 0.30),
         (0.742, 0.840, 0.160, 0.10, 0.155, 0.000, 0.10),
         (0.166, 0.858, 0.150, 0.10, 0.160, 0.008, 0.20)]


def pinos(e, rng):
    W, H, U = e.ctx.W, e.ctx.H, e.ctx.U
    out = []
    for (u, v, a, copa, an, inc, ab) in PINOS:
        h = a * H
        g = h / U
        niv = int(np.clip(14 + g / 38, 16, 40))
        out.append(pino(rng, U, u * W, v * H, h, v * H, niveles=niv, ramas=10, densidad=float(np.clip(g / 900, 0.55, 1.0)),
                        copa=copa, ancho=an, incl=inc, abierto=ab, luz=1.0, bruma=float(np.clip(0.05 - g / 20000, 0, 0.05))))
    return junta(out, 7)


# ---------------------------------------------------------------- la cabaña del cuadro
CABANA = (0.392, 0.8480, 0.080)             # u del centro, v del suelo, ancho en W


def cabana(e, rng):
    W, H, U = e.ctx.W, e.ctx.H, e.ctx.U
    u, v, a = CABANA
    S = a * W
    X = lambda x, y: (u * W + (x - 0.5) * S, v * H - y * S)
    cl = v * H
    tr = []

    def raya(p, q, w, col, var=10, w1=None, k=3):
        p, q = np.array(X(*p)), np.array(X(*q))
        t = np.linspace(0, 1, k)[:, None]
        P = p + (q - p) * t + rng.normal(0, 0.004 * S, (k, 2)) * np.sin(np.pi * t)
        c = np.asarray(col, F32) + rng.normal(0, var)
        tr.append(_pack(P[None], [k], w * S, (w if w1 is None else w1) * S, c, c * 0.96, PINCEL, 1, cl))
    al = 0.29                                # alto del muro
    A, B, C = (0.02, 0.0), (0.40, -0.022), (1.0, 0.018)
    ap, fin = (0.215, 0.585), (0.80, 0.560)  # cumbrera
    # basamento de piedra y sombra en el suelo
    for i in range(7):
        x = 0.42 + 0.62 * rng.random()
        raya((x, -0.035 + 0.01 * rng.random()), (x + 0.25, -0.030), 0.040, (52, 68, 58))
    # hastial (al sol) y costado (en sombra), tronco a tronco
    n = 7
    for i in range(n):
        y = (i + 0.5) / n * al
        raya((A[0], A[1] + y), (B[0], B[1] + y), al / n * 1.08, (66, 48, 46), 4)
        raya((A[0], A[1] + y + 0.006), (B[0], B[1] + y + 0.006), al / n * 0.70, (184, 138, 92), 12)
        raya((B[0], B[1] + y), (C[0], C[1] + y), al / n * 1.08, (40, 36, 48), 4)
        raya((B[0], B[1] + y + 0.006), (C[0], C[1] + y + 0.006), al / n * 0.62, (92, 78, 80), 7)
    for i in range(5):                       # triángulo del hastial
        y = al + (i + 0.4) / 5 * (ap[1] - al)
        f = (y - al) / (ap[1] - al)
        raya((A[0] + (ap[0] - A[0]) * f, y), (B[0] + (ap[0] - B[0]) * f, y - 0.01), 0.062, (166, 122, 84), 12)
    # puerta y ventana encendida
    raya((0.145, 0.0), (0.145, 0.205), 0.090, (44, 34, 42), 3)
    for x, y, an, lz_ in ((0.300, 0.180, 0.050, (255, 208, 122)), (0.700, 0.158, 0.076, (252, 194, 108))):
        raya((x - an * 0.72, y), (x + an * 0.72, y), 0.112, (58, 44, 46), 3)             # marco
        raya((x - an * 0.46, y + 0.021), (x + an * 0.46, y + 0.021), 0.036, lz_, 3)      # cristales de arriba
        raya((x - an * 0.46, y - 0.022), (x + an * 0.46, y - 0.022), 0.036, np.array(lz_) * 0.93, 3)
        raya((x, y - 0.046), (x, y + 0.046), 0.010, (74, 54, 50), 3)
    # tejado: tablas de la cumbrera al alero
    m = 15
    for i in range(m):
        f = (i + 0.5) / m
        p = (ap[0] + (fin[0] - ap[0]) * f - 0.01, ap[1] + (fin[1] - ap[1]) * f + 0.012)
        q = (0.455 + (1.075 - 0.455) * f, 0.232 + (0.262 - 0.232) * f)
        raya(p, q, 0.062, (88, 88, 104) if i % 3 else (120, 116, 124), 10)
    raya((ap[0] - 0.015, ap[1] + 0.02), (fin[0] + 0.01, fin[1] + 0.02), 0.026, (206, 190, 166), 8)
    raya((-0.055, 0.225), (ap[0], ap[1] + 0.020), 0.036, (214, 184, 142), 8)       # canto del alero, al sol
    raya((ap[0], ap[1] + 0.015), (0.462, 0.222), 0.030, (112, 96, 92), 6)
    raya((0.62, 0.55), (0.62, 0.68), 0.030, (70, 62, 70), 3)                      # chimenea
    # humo: velos secos que se mezclan con lo que ya hay pintado detrás
    fondo = getattr(e, 'lienzo', e.T)
    for i in range(46):
        f = (i / 46) ** 0.9
        x = 0.62 + 0.05 * f + 0.62 * f ** 1.9 + 0.030 * np.sin(7.5 * f + 0.6) + rng.normal(0, 0.010 + 0.050 * f)
        y = 0.70 + 1.30 * f - 0.22 * f * f + rng.normal(0, 0.012)
        qx, qy = X(x, y)
        ix, iy = int(np.clip(qx, 0, W - 1)), int(np.clip(qy, 0, H - 1))
        c = mix(fondo[iy, ix], np.array((214, 218, 228), F32), 0.58 * (1 - f) ** 1.1 + 0.05)
        r = (0.026 + 0.150 * f) * S
        a_ = np.pi / 2 - 0.9 * f + rng.normal(0, 0.35)
        t = np.linspace(-0.5, 0.5, 4)[:, None]
        P = np.array([qx, qy]) + t * r * 1.5 * np.array([np.cos(a_), -np.sin(a_)]) + rng.normal(0, 0.05 * r, (4, 2))
        tr.append(_pack(P[None], [4], r * 0.85, r * 0.60, c, c, PINCEL, 0, cl, 0.34 + 0.25 * f))
    return junta(tr, 7)


# ---------------------------------------------------------------- pasto (§5.1)
VERDE = np.array([(40, 70, 36), (54, 88, 42), (76, 110, 50), (100, 132, 58), (128, 150, 66), (160, 172, 82), (194, 194, 106),
                  (222, 208, 140)], F32)
SECO_P = np.array([(40, 40, 30), (60, 56, 36), (84, 76, 44), (110, 98, 54), (140, 124, 66), (172, 150, 84), (204, 178, 110),
                   (232, 206, 150)], F32)


def _prof(e, px, py):
    vl = cresta_lejana(px / e.ctx.W)
    return np.clip((py / e.ctx.H - vl) / (1 - vl), 0, 1)


def sombra_arboles(px, py, W, H):
    """1 = a la sombra larga de la mañana de los pinos (hacia la derecha), 0 = al sol"""
    s = np.zeros(len(px), F32)
    for (u, v, a, copa, an, inc, ab) in PINOS:
        dx = px / W - u
        largo = 1.35 * a * H / W
        cen = v * H + dx * W * 0.045
        medio = a * H * (0.018 + 0.040 * np.clip((dx - 0.25 * largo) / largo, 0, 1))
        k = smooth(1.0, 0.45, np.abs(py - cen) / medio) * smooth(-0.004, 0.004, dx) * smooth(largo, 0.75 * largo, dx)
        s = np.maximum(s, k)
    return s


def pasto(e, rng, viento=(0.30, 0.28)):
    W, H, U = e.ctx.W, e.ctx.H, e.ctx.U
    ctx = e.ctx
    y0 = 0.795 * H
    n = int(W * (H * 1.03 - y0) / (1.55 * U * U))
    px, py = rng.random(n) * W * 1.04 - 0.02 * W, y0 + rng.random(n) * (H * 1.03 - y0)
    dentro = py > cresta_lejana(px / W) * H
    px, py = px[dentro], py[dentro]
    s = _prof(e, px, py)
    al = (7.5 + 64 * s ** 1.4) * U * rng.uniform(0.55, 1.35, len(px))
    ok = rng.random(len(px)) < (9.5 * U / al) ** 1.62
    ix, iy = np.clip(px.astype(int), 0, W - 1), np.clip(py.astype(int), 0, H - 1)
    ok &= (e.camino[iy, ix] < 0.45) | (rng.random(len(px)) < 0.015)
    px, py, s, al, ix, iy = px[ok], py[ok], s[ok], al[ok], ix[ok], iy[ok]
    n = len(px)
    # el valle entre las dos lomas: la hierba de la loma lejana no pisa la cercana
    w = (0.9 + 2.5 * s) * U * rng.uniform(0.7, 1.3, n)
    inc = rng.normal(viento[0], viento[1], n)
    nl = e.mancha_pasto[iy, ix]
    idx = nl * 5.6 - 0.2 + rng.normal(0.35, 1.35, n) - 1.5 * smooth(0.40, 1.0, s)
    somb = sombra_arboles(px, py, W, H)
    idx = np.clip(idx - 2.6 * somb, 0, 6.999)
    i0 = idx.astype(int)
    f = (idx - i0)[:, None]
    c = VERDE[i0] * (1 - f) + VERDE[i0 + 1] * f
    cs = SECO_P[i0] * (1 - f) + SECO_P[i0 + 1] * f
    seco = (rng.random(n) < 0.10 + 0.22 * smooth(0.55, 0.85, e.mancha_seca[iy, ix]))[:, None]
    c = np.where(seco, cs, c)
    g = lum(c)[:, None]
    c = c + (g * np.array((1.00, 1.02, 0.86)) - c) * 0.20       # verde de altura, menos limón
    c = c * (1 - 0.34 * somb[:, None]) + np.array((30, 46, 70)) * (0.34 * somb[:, None])
    # lejos hay aire de por medio
    c = c + (np.array((168, 176, 150)) - c) * (0.20 * smooth(0.22, 0.0, s))[:, None]
    punta = np.clip(c * 1.16 + np.array((14, 12, 0)), 0, 255)
    base = c * 0.80
    ax, ay = px, py + 0.12 * al
    curva = rng.normal(0, 0.10, n) + 0.35 * inc
    mx, my = ax + al * 0.5 * (inc * 0.55 - 0.2 * curva), ay - al * 0.55
    bx, by = ax + al * (inc + 0.45 * curva), ay - al * (1.0 - 0.18 * np.abs(inc))
    P = _curva(np.stack([ax, ay], -1), np.stack([2 * mx - 0.5 * (ax + bx), 2 * my - 0.5 * (ay + by)], -1), np.stack([bx, by], -1), 4)
    hebras = _pack(P, np.full(n, 4), w, 0.42 * w, base, punta, HEBRA, -1, py)
    # empastes cortos y gruesos bajo las hebras: la masa de la hierba (lo que el §9 echa de menos)
    m = int(W * (H * 1.02 - y0) / (30 * U * U))
    qx, qy = rng.random(m) * W, y0 + rng.random(m) * (H * 1.02 - y0)
    k = qy > cresta_lejana(qx / W) * H
    qx, qy = qx[k], qy[k]
    s2 = _prof(e, qx, qy)
    k = rng.random(len(qx)) < 1.0 / (1 + 5.0 * s2)
    qx, qy, s2 = qx[k], qy[k], s2[k]
    ix, iy = np.clip(qx.astype(int), 0, W - 1), np.clip(qy.astype(int), 0, H - 1)
    k = e.camino[iy, ix] < 0.4
    qx, qy, s2, ix, iy = qx[k], qy[k], s2[k], ix[k], iy[k]
    m = len(qx)
    ll = (10 + 34 * s2 ** 1.1) * U * rng.uniform(0.6, 1.3, m)
    ww = (3.4 + 7.0 * s2) * U * rng.uniform(0.7, 1.3, m)
    an = rng.normal(0.34, 0.30, m)
    so = sombra_arboles(qx, qy, W, H)
    id2 = np.clip(e.mancha_pasto[iy, ix] * 4.6 - 0.5 + rng.normal(0, 0.9, m) - 1.6 * so - 1.1 * smooth(0.40, 1.0, s2), 0, 6.999)
    j0 = id2.astype(int)
    f = (id2 - j0)[:, None]
    c = (VERDE[j0] * (1 - f) + VERDE[j0 + 1] * f) * 0.86
    c = c + (lum(c)[:, None] * np.array((1.00, 1.02, 0.86)) - c) * 0.20
    c = c + (np.array((168, 176, 150)) - c) * (0.20 * smooth(0.22, 0.0, s2))[:, None]
    # en la loma lejana los toques son casi horizontales; cerca, de pie
    vert = smooth(0.05, 0.40, s2)
    dx = ll * mix(0.95, np.sin(an), vert)
    dy = -ll * mix(0.10, np.cos(an), vert)
    P = _curva(np.stack([qx, qy], -1), np.stack([qx + 0.4 * dx, qy + 0.6 * dy], -1), np.stack([qx + dx, qy + dy], -1), 4)
    masa = _pack(P, np.full(m, 4), ww, 0.55 * ww, c * 0.88, c * 1.10 + np.array((8, 7, 0)), PINCEL, -1, qy - 0.35 * ll, 0.35)
    return masa, hebras


# ---------------------------------------------------------------- flores (§5.2)
FLOR = [((247, 246, 238), 0.44), ((242, 208, 72), 0.24), ((92, 122, 206), 0.14), ((208, 62, 52), 0.10), ((198, 150, 206), 0.08)]


def flores(e, rng, total=1250, centros=70):
    W, H, U = e.ctx.W, e.ctx.H, e.ctx.U
    nr = int(0.6 * total)
    cu = rng.random(centros)
    cv = 1 - (1 - cresta_lejana(cu) - 0.02) * rng.random(centros) ** 1.15 * 0.98
    j = rng.integers(0, centros, nr)
    sj = np.clip((cv[j] - 0.82) / 0.18, 0.05, 1)
    pu = np.concatenate([cu[j] + rng.normal(0, 0.022, nr) * (0.35 + sj), rng.random(total - nr)])
    pv = np.concatenate([cv[j] + rng.normal(0, 0.012, nr) * (0.35 + sj), 1 - 0.17 * rng.random(total - nr) ** 1.3])
    tipo = np.concatenate([rng.choice(5, centros, p=[f[1] for f in FLOR])[j], rng.choice(5, total - nr, p=[f[1] for f in FLOR])])
    mez = rng.random(total) < 0.18
    tipo[mez] = rng.choice(5, int(mez.sum()), p=[f[1] for f in FLOR])
    x, y = pu * W, pv * H
    s = _prof(e, x, y)
    ok = (y > cresta_lejana(pu) * H + 4 * U) & (y < 1.01 * H) & (pu > -0.01) & (pu < 1.01)
    ix, iy = np.clip(x.astype(int), 0, W - 1), np.clip(y.astype(int), 0, H - 1)
    ok &= e.camino[iy, ix] < 0.3
    x, y, s, tipo = x[ok], y[ok], s[ok], tipo[ok]
    so = sombra_arboles(x, y, W, H)
    out = []
    for i in range(len(x)):
        r = (1.5 + 5.6 * s[i]) * U * rng.uniform(0.75, 1.2)
        al = (7 + 56 * s[i] ** 1.35) * U * rng.uniform(0.75, 1.10)     # asoman sobre la hierba
        dx = al * rng.normal(0.22, 0.15)
        fx, fy = x[i] + dx, y[i] - al
        col = np.array(FLOR[tipo[i]][0], F32) * (1 - 0.32 * so[i]) + rng.normal(0, 6)
        if r < 3.2 * U:
            P = np.array([[[fx - 0.35 * r, fy], [fx + 0.35 * r, fy + 0.1 * r]]])
            out.append(_pack(P, [2], 1.7 * r, 1.5 * r, col, col, PINCEL, -1, y[i] + 0.1))
            continue
        tall = np.array([[[x[i], y[i]], [x[i] + 0.35 * dx, y[i] - 0.55 * al], [fx, fy]]])
        out.append(_pack(tall, [3], 0.42 * r, 0.30 * r, (58, 88, 44), (98, 128, 60), HEBRA, -1, y[i] + 0.1))
        a0, ach = rng.random() * 6.28, rng.uniform(0.55, 0.9)
        pet = []
        for k in range(5):
            a = a0 + k * 2 * np.pi / 5 + rng.normal(0, 0.12)
            c, q = np.cos(a), np.sin(a) * ach
            pet.append([[fx + 0.25 * r * c, fy + 0.25 * r * q], [fx + r * c * rng.uniform(0.9, 1.15), fy + r * q * rng.uniform(0.9, 1.15)]])
        # pétalos con luz propia: los de la izquierda reciben el sol
        cc = np.stack([np.clip(col * (0.86 + 0.20 * (p[1][0] < fx)) + rng.normal(0, 5), 0, 255) for p in pet])
        out.append(_pack(np.array(pet), np.full(5, 2), 0.78 * r, 0.62 * r, cc * 0.90, cc, PINCEL, -1, y[i] + 0.2))
        cen = (236, 188, 62) if tipo[i] != 1 else (170, 104, 40)
        out.append(_pack(np.array([[[fx - 0.1 * r, fy], [fx + 0.1 * r, fy]]]), [2], 0.55 * r, 0.5 * r, cen, cen, PINCEL, -1, y[i] + 0.3))
    return junta(out, 4)
