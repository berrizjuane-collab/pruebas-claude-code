"""objetivo.py — la imagen objetivo T y el mapa de regiones (README §2): qué hay en el cuadro.

Nanga Parbat desde Fairy Meadows, 7 de la mañana de un día de julio: el sol entra bajo por la
izquierda (el este), la cara Raikot arde en las aristas y el valle del glaciar sigue en sombra azul.
Todo lo que está más allá del prado sale del relieve real (terreno.py); el prado en primer plano es
una loma pintada a mano, como pide el §2.5.
"""
import cv2
import numpy as np

import terreno
from base import F32, Ctx, blur, lum, mix, mixc, ramp, ridged, ruido1d, smooth

# encuadre: cámara a nivel, 48,5° de campo, mirando a 177,6° (casi sur exacto)
AZ, HFOV, V_OJO, ALZA = 177.6, 48.5, 0.712, 62.0
AZ_SOL, EL_SOL = 76.0, 19.0

# regiones (§2)
CIELO, NUBE, MONTANA, ROCA, LEJANO, CERCANO = range(6)

NIEVE = ((122, 144, 198), (255, 246, 226))
PIEDRA = ((54, 58, 92), (162, 134, 114))
BRUMA = (190, 202, 224)


def _luz_malla(m):
    """iluminación de la malla con el sol de la escena; se guarda porque tarda unos segundos"""
    import os
    import datos
    f = os.path.join(datos.CACHE, f'luz_{AZ_SOL:.0f}_{EL_SOL:.0f}.npz')
    if os.path.exists(f):
        d = np.load(f)
        return {k: d[k] for k in d.files}
    lam, sh, pend, gx, gy = terreno.luz(m, AZ_SOL, EL_SOL)
    ao = np.clip((blur(m['z'], 13.4) - m['z']) / 300.0, 0, 1)
    ao2 = np.clip((blur(m['z'], 4.0) - m['z']) / 60.0, 0, 1)
    l = lum(m['rgb'])
    r = np.random.default_rng(1953)                     # año de la primera ascensión
    nz = cv2.resize(r.random((160, 180)).astype(F32), (l.shape[1], l.shape[0]), interpolation=cv2.INTER_CUBIC)
    h = m['z'] / 95.0 + 5.0 * nz
    k = np.floor(h).astype(int)
    t = h - k
    tab = r.random(512).astype(F32)
    estr = tab[k & 511] * (1 - t) + tab[(k + 1) & 511] * t
    out = dict(lam=lam, sh=sh, pend=pend, gx=gx, gy=gy, ao=ao.astype(F32), ao2=ao2.astype(F32),
               ls_loc=np.clip(l - blur(l, 9.0), -0.25, 0.25).astype(F32), estratos=estr.astype(F32))
    # corriente del glaciar: ruido arrastrado a lo largo del valle (franjas) y a través (grietas y ogivas)
    zs = blur(m['z0'], 14.0)
    gyf, gxf = np.gradient(zs)
    r1 = blur(r.standard_normal(l.shape).astype(F32), 2.2)
    r2 = blur(r.standard_normal(l.shape).astype(F32), 1.0)
    fl = terreno._lic(r1, gxf.astype(F32), gyf.astype(F32), 90)
    gr = terreno._lic(r2, -gyf.astype(F32), gxf.astype(F32), 9)
    # el glaciar como río: máscara (llano, sin verde, conectado) y coordenada a lo ancho c ∈ [−1, 1]
    from scipy import ndimage as ndi
    pl = np.hypot(gxf, gyf) / terreno.PASO
    mg = (blur(m['ndvi'], 1.5) < 0.17) & (pl < 0.42) & (m['z0'] < 4650) & (m['z0'] > 2850)
    mg = ndi.binary_opening(mg, iterations=2)
    et, _ = ndi.label(mg)
    mg = ndi.binary_fill_holes(ndi.binary_closing(et == et[900, 1435], iterations=4))
    c, ancho = np.zeros(l.shape, F32), np.zeros(l.shape[0], F32)
    xi, xd = np.full(l.shape[0], np.nan), np.full(l.shape[0], np.nan)
    prev = 1428
    for i in range(596, 1330):                          # filas del frente a la cascada de hielo
        f_ = np.nonzero(mg[i])[0]
        if len(f_) == 0:
            continue
        cortes = np.split(f_, np.nonzero(np.diff(f_) > 3)[0] + 1)
        tramo = min(cortes, key=lambda q: 0 if q[0] <= prev <= q[-1] else min(abs(q[0] - prev), abs(q[-1] - prev)))
        a, b_ = tramo[0], min(tramo[-1], tramo[0] + 105)
        a = max(a, prev - 60)
        xi[i], xd[i] = a, b_
        prev = int(0.7 * prev + 0.3 * 0.5 * (a + b_)) + (1 if i > 900 else 0)
    ii = np.arange(l.shape[0])
    ok = np.isfinite(xi)
    xi = ndi.gaussian_filter1d(np.interp(ii, ii[ok], xi[ok]), 14)
    xd = ndi.gaussian_filter1d(np.interp(ii, ii[ok], xd[ok]), 14)
    jj = np.arange(l.shape[1])[None, :]
    c = (2 * (jj - xi[:, None]) / np.maximum(xd - xi, 12)[:, None] - 1).astype(F32)
    fil = (ii >= 590) & (ii <= 1335)
    out['gl_c'] = np.where(fil[:, None], np.clip(c, -1.6, 1.6), 1.6).astype(F32)
    out['gl_m'] = blur((mg & fil[:, None] & (np.abs(c) < 1.12)).astype(F32), 1.0)
    out['fx'], out['fy'] = gxf.astype(F32), gyf.astype(F32)
    nor = lambda x: np.clip(0.5 + 0.28 * (x - blur(x, 30.0)) / (x - blur(x, 30.0)).std(), 0, 1).astype(F32)
    out['flujo'], out['grietas'] = nor(fl), nor(gr)
    np.savez(f, **out)
    return out


# ---------------------------------------------------------------- cielo (§2.1)
def cielo(ctx, v_base):
    u, v = ctx.uv()
    t = np.clip(v / v_base, 0, 1)
    T = ramp([(0, (84, 112, 158)), (0.55, (146, 174, 204)), (1, (222, 220, 210))], t)
    T = mixc(T, (246, 228, 192), 0.55 * (1 - u) ** 1.3 * smooth(0.25, 0.95, t))
    T = T + ((ctx.fbm(2.5, 4, sx=0.5) - 0.5) * 30)[..., None] * np.array((1, 1, 0.9), F32)
    ci = ctx.fbm(3.2, 4, sx=0.22, sy=2.6)
    # los cirros suben hacia la derecha, como los trazos del cielo, y se peinan con un ruido más fino
    H, W = u.shape
    xx, yy = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))
    ond = (ctx.fbm(4, 3) - 0.5) * 0.10 * H
    ci = cv2.remap(ci, xx, yy + 0.16 * H * (u - 0.5) * 1.5 + ond, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    c = smooth(0.52, 0.80, ci * 0.86 + 0.14 * ctx.fbm(16, 3, sx=0.35, sy=1.6)) * smooth(0.66, 0.22, t)
    return mixc(T, (232, 236, 240), 0.42 * c)


# ---------------------------------------------------------------- cúmulos (§2.2)
def cumulos(ctx, nubes, seed, luz=(-0.58, -0.62, 0.53), calida=True, soft=1.0, corte=(0.06, -0.16), contraste=1.0,
            tonos=None):
    """nubes = [(cu, cv_base, semiancho, alto, n_manchas)], semiancho y alto en fracción de `unit`"""
    W, H, U = ctx.W, ctx.H, ctx.U
    rng = np.random.default_rng(seed)
    Hf, rel = np.zeros((H, W), F32), np.zeros((H, W), F32)
    nz = ctx.fbm(9, 3)
    for (cu, cv, w, hg, nb) in nubes:
        w, hg = w * ctx.unit, hg * ctx.unit
        base = cv * H
        for _ in range(nb):
            fx = rng.normal(0, 0.45)
            fr, rr = rng.random() ** 0.9, rng.random()
            if abs(fx) > 1:
                continue
            px = cu * W + fx * w
            py = base - fr * hg * (1 - fx * fx) ** 0.55
            rad = min(w, 1.5 * hg) * (0.10 + 0.42 * rr ** 2) * (0.45 + 0.75 * (1 - fr))
            x0, x1 = int(max(0, px - rad)), int(min(W, px + rad + 1))
            y0, y1 = int(max(0, py - rad)), int(min(H, py + rad + 1))
            if x1 <= x0 or y1 <= y0:
                continue
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(F32)
            alt = rad * np.sqrt(np.maximum(0, 1 - ((xx - px) ** 2 + (yy - py) ** 2) / (rad * rad)))
            alt = alt * smooth(base + corte[0] * hg, base + corte[1] * hg, yy + (nz[y0:y1, x0:x1] - 0.5) * 0.10 * hg)
            np.maximum(Hf[y0:y1, x0:x1], alt, out=Hf[y0:y1, x0:x1])
            np.maximum(rel[y0:y1, x0:x1], np.clip((base - yy) / hg, 0, 1) * (alt > 0), out=rel[y0:y1, x0:x1])
    yy, xx = np.mgrid[0:H, 0:W].astype(F32)
    dx = (ctx.fbm(6, 3) - 0.5) * 2 * 26 * U + (ctx.fbm(24, 3) - 0.5) * 2 * 17 * U
    dy = (ctx.fbm(6, 3) - 0.5) * 2 * 26 * U + (ctx.fbm(24, 3) - 0.5) * 2 * 13 * U
    Hf = cv2.remap(Hf, xx + dx, yy + dy, cv2.INTER_LINEAR)
    rel = cv2.remap(rel, xx + dx, yy + dy, cv2.INTER_LINEAR)
    Hf = Hf * (0.70 + 0.6 * ctx.fbm(7, 3))
    desh = ctx.fbm(26, 4)
    alfa = smooth(0.6 * U, 15 * U, blur(Hf, 3.0 * U * soft) * (0.30 + 1.35 * desh))
    Hs = blur(Hf * (0.72 + 0.56 * desh), 2.6 * U * soft)
    gy, gx = np.gradient(Hs)
    L = np.array(luz, F32) / np.linalg.norm(luz)
    lam = np.clip((-gx * L[0] - gy * L[1] + L[2]) / np.sqrt(gx * gx + gy * gy + 1), 0, 1)
    lam = lam * (0.45 + 0.55 * smooth(0, 0.5, rel))
    lam = 0.5 + (lam - 0.5) * contraste
    if tonos is None:
        tonos = ((184, 172, 182), (238, 224, 208), (255, 247, 228)) if calida else \
                ((146, 160, 196), (218, 224, 236), (255, 253, 247))
    return ramp([(0, tonos[0]), (0.5, tonos[1]), (1, tonos[2])], np.clip(lam, 0, 1)), alfa.astype(F32)


# ---------------------------------------------------------------- lomas del prado (§2.5)
def cresta_lejana(u):
    """borde del prado contra el bosque: v de la línea en función de u"""
    u = np.asarray(u, float)
    return (0.826 - 0.020 * smooth(0.45, 1.0, u) + 0.018 * smooth(0.36, 0.05, u) - 0.012 * np.exp(-((u - 0.30) / 0.10) ** 2)
            + 0.010 * (ruido1d(u, 5, 11) - 0.5))


def cresta_cercana(u):
    u = np.asarray(u, float)
    return (0.905 + 0.030 * smooth(0.18, 0.52, u) - 0.046 * smooth(0.60, 1.0, u) - 0.020 * smooth(0.20, 0.0, u)
            + 0.014 * (ruido1d(u, 6, 23) - 0.5))


SENDERO = [(0.515, 1.02), (0.500, 0.965), (0.470, 0.925), (0.452, 0.893), (0.436, 0.868), (0.405, 0.851), (0.377, 0.842)]


def sendero(n=200):
    p = np.array(SENDERO)
    t = np.linspace(0, len(p) - 1.001, n)
    i = np.clip(t.astype(int), 0, len(p) - 2)
    f = (t - i)[:, None]
    p0, p1 = p[np.maximum(i - 1, 0)], p[i]
    p2, p3 = p[i + 1], p[np.minimum(i + 2, len(p) - 1)]
    return 0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)


class Escena:
    pass


def escena(W, H, seed=8126, log=print):
    ctx = Ctx(W, H, seed)
    U = ctx.U
    m = terreno.mallas()
    lz = _luz_malla(m)
    V = terreno.Vista(W, H, AZ, HFOV, V_OJO, alza=ALZA, malla=m)
    d = V.dist
    hay = d > 0
    u, v = ctx.uv()
    log('  relieve proyectado')

    # ---- 1. cielo
    T = cielo(ctx, 0.60)
    reg = np.zeros((H, W), np.uint8)

    # ---- 2. nubes detrás de la arista
    col, al = cumulos(ctx, [(0.02, 0.312, 0.105, 0.052, 240), (0.105, 0.300, 0.050, 0.018, 110),
                            (0.955, 0.262, 0.085, 0.046, 200), (0.865, 0.252, 0.040, 0.013, 80)], 5, contraste=0.80)
    al = al * 0.86
    T = T + (col - T) * al[..., None]
    reg[al > 0.5] = NUBE

    # ---- 3. el relieve real
    g = lambda k, src=lz: V.muestra(src[k])
    lam, sh, pend, ao, ao2 = g('lam'), g('sh'), g('pend'), g('ao'), g('ao2')
    z, nieve, ndvi = V.muestra(m['z']), V.muestra(m['nieve']), V.muestra(m['ndvi'])
    s2 = V.muestra(m['rgb'])
    ls = lum(s2)
    det = V.muestra(m['roca_det'])
    fino = ctx.vnoise(150)
    luz = lam * (1 - 0.88 * sh)
    lit = smooth(0.16, 0.66, luz)                      # sol bajo: el umbral baja respecto al §2.3

    # roca o nieve: la nieve que ve el satélite, y la pendiente que no la deja agarrarse
    alt = smooth(4300, 5200, z)
    ruido = ctx.fbm(9, 3)
    lsm = V.muestra(lz['ls_loc'])                      # contraste local del satélite: roca frente a nieve
    bandas = np.clip((0.80 - ls) / 0.42, 0, 1)         # bandas de roca visibles en Sentinel-2
    estr = V.muestra(lz['estratos'])                   # estratos casi horizontales
    rs = (0.60 * pend + 0.95 * bandas - 2.4 * lsm + 0.40 * (ruido - 0.5) + 0.95 * (0.52 - det) + 0.40 * (estr - 0.5)
          + 0.30 * (fino - 0.5))
    roca = smooth(1.14, 1.58, rs) * alt + (1 - alt) * (1 - nieve)
    roca = np.clip(np.maximum(roca, (1 - nieve) * smooth(0.2, 0.7, 1 - nieve)), 0, 1)
    roca = roca * (1 - 0.8 * smooth(0.55, 0.30, pend) * alt)     # las repisas y la meseta, siempre nevadas

    nv = mix(np.array(NIEVE[0], F32), np.array(NIEVE[1], F32), lit[..., None])
    rc = mix(np.array(PIEDRA[0], F32), np.array(PIEDRA[1], F32), lit[..., None]) * (0.74 + 0.52 * fino)[..., None]
    C = nv + (rc - nv) * roca[..., None]

    # laderas: vegetación donde el NDVI la ve (§2.4, paredes laterales)
    veg = smooth(0.18, 0.42, ndvi) * (1 - nieve)
    osc = smooth(0.13, 0.055, ls)                       # bosque: verde y oscuro a la vez
    ladera = mix(np.array((66, 68, 90), F32), np.array((168, 142, 112), F32), lit[..., None])
    verde = mix(np.array((52, 72, 70), F32), np.array((150, 154, 92), F32), lit[..., None])
    bosque = mix(np.array((26, 44, 52), F32), np.array((74, 98, 66), F32), lit[..., None])
    vv = mix(verde, bosque, (osc * smooth(0.35, 0.6, ndvi))[..., None])
    lad = ladera + (vv - ladera) * veg[..., None]
    lad = lad * (0.80 + 0.40 * fino)[..., None]
    C = C + (lad - C) * ((1 - alt) * (1 - nieve))[..., None]

    # glaciar: morrena gris, franja de hielo blanco y ogivas (Sentinel-2 manda)
    esglac = np.clip(V.muestra(lz['gl_m']) * 1.25, 0, 1) * (d < 13500)
    cg = V.muestra(lz['gl_c'])
    fl = V.muestra(lz['flujo'])                        # franjas alineadas con la corriente de hielo
    cg = cg + 0.16 * (fl - 0.5) + 0.10 * (ctx.fbm(14, 3) - 0.5)
    # la franja de hielo limpio del centro (la que ve el satélite) y las morrenas que la flanquean
    limpio = np.exp(-((cg + 0.02) / 0.34) ** 2) + 0.45 * np.exp(-((cg - 0.62) / 0.13) ** 2) + 0.38 * np.exp(-((cg + 0.66) / 0.12) ** 2)
    morr = np.exp(-((cg - 0.41) / 0.075) ** 2) + np.exp(-((cg + 0.44) / 0.075) ** 2) + 0.8 * np.exp(-((np.abs(cg) - 0.93) / 0.10) ** 2)
    hielo = np.clip(0.80 * limpio + 1.1 * (ls - 0.20) + 0.75 * (fl - 0.5) - 0.42 * morr + 0.10, 0, 1)
    gl = ramp([(0, (92, 94, 112)), (0.35, (136, 142, 162)), (0.70, (198, 208, 224)), (1, (240, 243, 246))], hielo)
    gr = smooth(0.60, 0.80, V.muestra(lz['grietas'])) * smooth(0.35, 0.8, hielo)
    gl = gl + (np.array((84, 116, 158), F32) - gl) * (0.60 * gr)[..., None]
    gl = gl * (0.80 + 0.30 * smooth(0.05, 0.5, luz))[..., None] * (0.93 + 0.14 * fino)[..., None]
    C = C + (gl - C) * (0.96 * esglac)[..., None]

    # oclusión ambiental y bruma por distancia y por altura (§2.3)
    C = C * (1 - 0.34 * ao - 0.16 * ao2)[..., None] + np.array((20, 28, 60), F32) * (0.34 * ao + 0.16 * ao2)[..., None]
    hs = np.clip((V.cy - (v * H)) / (V.cy - 0.20 * H), 0, 1)
    bruma = 0.05 + 0.40 * (1 - hs) ** 2.2 * smooth(3500, 11000, d) + 0.10 * smooth(2000, 16000, d)
    calida = mix(np.array(BRUMA, F32), np.array((236, 220, 200), F32), (0.55 * smooth(0.55, 0.0, u))[..., None])
    C = C + (calida - C) * np.clip(bruma, 0, 0.6)[..., None]
    T = np.where(hay[..., None], C, T)
    reg[hay] = MONTANA
    reg[hay & ((z < 4500) | (d < 7500))] = LEJANO
    reg[hay & (esglac > 0.5)] = ROCA

    # ---- 4. niebla de la mañana sobre la lengua del glaciar
    v_n = 0.584 + 0.022 * (ruido1d(u[0], 4, 77) - 0.5)
    b = smooth(0.30, 0.66, ctx.fbm(3, 4, sx=0.45, sy=1.6)) * smooth(0.050, 0, np.abs(v - v_n[None, :]))
    b = b * smooth(-0.05, 0.12, u) * smooth(0.86, 0.55, u) * smooth(3300, 5200, d)
    T = mixc(T, (214, 220, 232), 0.70 * b)
    reg[(b > 0.55)] = NUBE

    # ---- 5. el prado: loma lejana y loma cercana, con el sendero entre las dos
    vl, vc = cresta_lejana(u[0]), cresta_cercana(u[0])
    al = np.clip((v - vl[None, :]) * H + 0.5, 0, 1)
    s1 = np.clip((v - vl[None, :]) / (1 - vl[None, :]), 0, 1)
    lej = mix(np.array((126, 146, 84), F32), np.array((74, 108, 56), F32), (s1 ** 0.8)[..., None])
    sol = smooth(0.46, 0.74, ctx.fbm(3.2, 4, sx=0.55, sy=1.8))
    lej = mixc(lej, (184, 182, 104), 0.80 * sol)
    lej = mixc(lej, (212, 206, 130), smooth(0.012, 0, v - vl[None, :]) * 0.65)
    T = T + (lej - T) * al[..., None]
    reg[al > 0.5] = LEJANO
    al = np.clip((v - vc[None, :]) * H + 0.5, 0, 1)
    s = np.clip((v - vc[None, :]) / (1 - vc[None, :]), 0, 1)
    cer = mix(np.array((98, 126, 60), F32), np.array((48, 82, 38), F32), (s ** 0.8)[..., None])
    cer = mixc(cer, (160, 166, 80), smooth(0.48, 0.80, ctx.fbm(3.2, 4)) * 0.85)
    cer = mixc(cer, (186, 196, 104), smooth(0.016, 0, v - vc[None, :]) * 0.6)
    T = T + (cer - T) * al[..., None]
    reg[al > 0.5] = CERCANO

    # sendero (§2.5)
    p = sendero()
    prof = np.clip((p[:, 1] - cresta_lejana(p[:, 0])) / (1 - cresta_lejana(p[:, 0])), 0, 1)
    ancho = (2.6 + 62 * prof ** 1.35) * U
    dist = np.full((H, W), 1e9, F32)
    y0 = int(0.82 * H)
    for (a, b_), w_ in zip(p, ancho):
        dd = np.hypot((u[y0:] - a) * W, (v[y0:] - b_) * H * 2.1) / w_
        dist[y0:] = np.minimum(dist[y0:], dd)
    dist = dist + (ctx.fbm(42, 3) - 0.5) * 0.9
    camino = smooth(1.15, 0.70, dist)
    ct = mix(np.array((150, 128, 98), F32), np.array((214, 192, 152), F32), ctx.fbm(20, 3)[..., None])
    T = T + (ct - T) * (0.88 * camino)[..., None]

    # sombras largas de los pinos sobre el prado (el sol está a la izquierda)
    from primer_plano import sombra_arboles
    k = v > 0.80
    so = np.zeros((H, W), F32)
    so[k] = sombra_arboles(u[k] * W, v[k] * H, W, H)
    so = blur(so, 3 * U) * (v > vl[None, :])
    T = T * (1 - 0.42 * so)[..., None] + np.array((24, 40, 66), F32) * (0.30 * so)[..., None]

    e = Escena()
    e.mancha_pasto = np.clip(0.62 * ctx.fbm(3.2, 4) + 0.40 * sol + 0.05, 0, 1)
    e.mancha_seca = ctx.fbm(5, 3)
    e.ctx, e.T, e.reg, e.V, e.m, e.lz = ctx, np.clip(T, 0, 255).astype(F32), reg, V, m, lz
    e.camino, e.luz, e.dir = camino, luz, None
    # dirección propia: en la montaña los trazos siguen la caída real de la ladera proyectada
    e.dir = direccion_caida(V, lz, reg)
    log('  imagen objetivo lista')
    return e


def direccion_caida(V, lz, reg):
    """ángulo (en pantalla, y hacia abajo) de la línea de máxima pendiente del terreno que ve cada píxel"""
    H, W = reg.shape
    gx, gy = V.muestra(lz['gx']), V.muestra(lz['gy'])
    k = V.muestra(lz['gl_m']) > 0.5
    gx = np.where(k, V.muestra(lz['fx']), gx)
    gy = np.where(k, -V.muestra(lz['fy']), gy)
    az = V.az0 + np.arctan((np.arange(W, dtype=F32) + 0.5 - V.cx) / V.f)[None, :]
    m2 = gx * gx + gy * gy
    # bajar un metro por la caída: desplazamiento lateral visto desde la cámara y descenso vertical
    n = np.sqrt(m2) + 1e-6
    dx, dy = -gx / n, -gy / n
    lat = dx * np.cos(az) - dy * np.sin(az)
    prof = dx * np.sin(az) + dy * np.cos(az)
    # al acercarse a la cámara (prof < 0) el punto también baja en pantalla según el ángulo de elevación
    v = np.arange(H, dtype=F32)[:, None] + 0.5
    tan_el = (V.cy - v) / V.f
    baja = n + prof * tan_el
    ang = np.arctan2(baja, lat)
    return np.where((reg >= MONTANA) & (V.dist > 0) & ((n > 0.10) | k), ang, np.nan).astype(F32)


if __name__ == '__main__':
    import sys
    import time
    from PIL import Image
    W, H, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    t0 = time.time()
    e = escena(W, H)
    print(f'{time.time() - t0:.1f} s')
    Image.fromarray(e.T.astype(np.uint8)).save(out)
    pal = np.array([(90, 120, 170), (230, 230, 235), (150, 150, 190), (110, 110, 120), (60, 100, 60), (120, 160, 60)], np.uint8)
    Image.fromarray(pal[e.reg]).save(out.replace('.png', '_reg.png'))
