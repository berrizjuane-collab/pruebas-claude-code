"""estudios.py — los cuadros con personas: la figura (retratos.py) puesta en su sitio, con su aire y su suelo.

    python3 estudios.py NOMBRE ANCHO SALIDA.png [--objetivo]        NOMBRE: hielo · blanco · tabei · foto · volver · lapiz
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(AQUI, 'motor'))

import paisajes as PA
from base import F32, Ctx, blur, mix, mixc, ramp, ridged, ruido1d, smooth

FIG = os.path.join(AQUI, 'cache', 'figuras')
COL = lambda *c: np.array(c, F32)


def figura(nombre, W, H):
    """→ color (0–255, sin premultiplicar), opacidad y puntos con nombre (u, v)"""
    r = os.path.join(FIG, nombre + '.png')
    A = cv2.imread(r, cv2.IMREAD_UNCHANGED)
    A = A.astype(F32) / (65535 if A.dtype == np.uint16 else 255)
    if A.shape[:2] != (H, W):
        A[..., :3] *= A[..., 3:]
        A = cv2.resize(A, (W, H), interpolation=cv2.INTER_AREA if A.shape[1] > W else cv2.INTER_CUBIC)
        A[..., :3] /= np.maximum(A[..., 3:], 1e-3)
    z = np.load(r.replace('_sin', '').replace('.png', '.npz'))
    return np.clip(A[..., [2, 1, 0]], 0, 1) * 255, np.clip(A[..., 3], 0, 1), {k: np.array((z[k][0], 1 - z[k][1])) for k in z.files}


def coloca(T, nombre, W, H, pie, alto, ref='pies', tinte=None, vela=0.0, aire=(0, 0, 0), alarga=1.0):
    """pega una figura de cuerpo entero: `pie` = (u, v) donde apoya; `alto` = altura de la figura en fracción del cuadro"""
    C, a, P = figura(nombre, 2112, 1188)
    ys, xs = np.nonzero(a > .5)
    h0 = (ys.max() - ys.min()) / 1188
    k = alto / h0 * H / 1188
    p = P[ref] * (2112, 1188)
    p[1] = ys.max()
    Mx = np.float32([[k, 0, pie[0] * W - p[0] * k], [0, k, pie[1] * H - p[1] * k]])
    q = cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC
    if k < .6:
        C, a = (cv2.GaussianBlur(x, (0, 0), .42 / k) for x in (C * a[..., None], a))
        C = C / np.maximum(a, 1e-3)[..., None]
    C, a = cv2.warpAffine(C, Mx, (W, H), flags=cv2.INTER_LINEAR), cv2.warpAffine(a, Mx, (W, H), flags=cv2.INTER_LINEAR)
    if tinte is not None:
        C = C * COL(*tinte)
    C = C + (COL(*aire) - C) * np.asarray(vela, F32).reshape(-1, 1, 1) if np.ndim(vela) == 1 else C + (COL(*aire) - C) * vela
    return T * (1 - a[..., None]) + np.clip(C, 0, 255) * a[..., None], a, lambda n: (P[n] * (2112, 1188) * k + Mx[:, 2]) / (W, H)


def elipse_(u, v, c, rx, ry, W, H):
    return ((u - c[0]) * W / H / rx) ** 2 + ((v - c[1]) / ry) ** 2


# ------------------------------------------------------------------ la cascada, desde dentro de la grieta
def hielo(W, H, seed=6065, cual='doctor'):
    ctx = Ctx(W, H, seed)
    U, (u, v) = ctx.U, ctx.uv()
    C, a, P = figura(cual, W, H)
    P = figura('doctor', W, H)[2]
    cielo = ramp([(0, (9, 13, 42)), (.45, (24, 34, 88)), (.8, (62, 76, 138)), (1, (120, 124, 170))], np.clip(v * 1.15 + .14 * (ctx.fbm(2.0, 4, sx=.6) - .5), 0, 1))
    rng = np.random.default_rng(3)
    for _ in range(90):                                                         # aún quedan estrellas
        x, y = rng.uniform(.1, .9), rng.beta(1, 2.4) * .8
        cv2.circle(cielo, (int(x * W), int(y * H)), 0, (150 + 90 * rng.random(),) * 2 + (235,), max(1, int(round(rng.uniform(.8, 1.7) * U))), cv2.LINE_AA)
    # el render ya trae el hielo azul: se le da más noche abajo y más textura de láminas
    l = C.mean(-1) / 255
    n = (ctx.fbm(16, 4, sx=.5, sy=1.4) - .5) * .16 + (ctx.fbm(48, 3, sx=.4, sy=1.8) - .5) * .10
    hi = ramp([(0, (4, 9, 28)), (.18, (12, 34, 82)), (.38, (34, 78, 140)), (.58, (92, 142, 188)), (.78, (170, 196, 220)), (1, (240, 238, 232))], np.clip(l * 1.14 - .05 + n * (l > .06), 0, 1))
    pers = elipse_(u, v, P['cara'], .30, .42, W, H) < 1
    cal = (C[..., 0] > C[..., 2] * .92) | (np.ptp(C, axis=-1) < 34) & pers                 # ropa, cuerda, metal: conservan su color
    m = blur(cal.astype(F32), 1.2 * U)
    X = hi + (255 * np.clip(C / 255 * 1.10, 0, 1) ** .74 * COL(1.02, 1.0, .98) - hi) * np.clip(m * 1.4, 0, 1)[..., None]
    T = cielo * (1 - a[..., None]) + X * a[..., None]
    T = mixc(T, (4, 7, 22), .70 * smooth(.62, 1.08, v))                                    # el fondo de la grieta no se ve
    f = P['foco']
    r = np.hypot((u - f[0]) * W / H, v - f[1])
    d = P['punta'] - f
    an = np.arctan2((v - f[1]), (u - f[0]) * W / H) - np.arctan2(d[1], d[0] * W / H)
    haz = np.exp(-(an / .20) ** 2) * np.exp(-r / .55) * smooth(0, .02, r)
    T = T + (COL(255, 226, 170) - T) * np.clip(.95 * np.exp(-(r / .012) ** 2) + .42 * np.exp(-(r / .045) ** 2) + .14 * np.exp(-(r / .15) ** 2) + .20 * haz, 0, 1)[..., None]
    reg = np.where(a > .5, 3, 0).astype(np.uint8)
    fig = (cal & pers & (a > .5))
    reg[fig] = 5
    rumbo = np.full((H, W), np.nan, F32)
    rumbo[a < .5] = -.12
    det = ((elipse_(u, v, P['cara'], .13, .17, W, H) < 1) & (a > .5)).astype(F32)
    esc = np.abs((v - P['escalera0'][1]) - (u - P['escalera0'][0]) * (P['punta'][1] - P['escalera0'][1]) / (P['punta'][0] - P['escalera0'][0])) < .075
    det[esc & (a > .5) & (u > P['escalera0'][0] - .02) & (u < P['punta'][0] + .02)] = 1
    det[(elipse_(u, v, P['cara'], .045, .060, W, H) < 1) & (a > .5)] = 2
    T = np.clip(T, 0, 255).astype(F32)
    if cual == 'doctor':                                                        # el cuadro empieza sin la escalera: T0; con ella, `luego`
        e0 = hielo(W, H, seed, 'doctor_sin')
        m = blur((np.abs(T - e0['T']).sum(-1) > 26).astype(F32), 2.2 * U) > .16
        m &= esc | ((v > P['punta'][1] - .1) & (u > P['escalera0'][0] - .06))
        e0.update(luego=(T, m), P=P)
        return e0
    return dict(T=T, reg=reg, rumbo=rumbo, detalle=det, protege=blur(fig.astype(F32) * .5, 5 * U), tono='NOCHE', seed=seed, foco=f, punta=P['punta'],
                orden=[(.22, .20), (.30, .28), (.5, .24), (.72, .18), (.88, .2), (.95, .5), (.8, .6), (.7, .9), (.5, .7), (.42, .8), (.2, .7), (.05, .4), (.05, .9), (.5, .1), (.5, .45)])


# ------------------------------------------------------------------ la nieve
def _nieve(ctx, u, v, W, H):
    """nieve removida por un alud: bloques redondeados, polvo, luz alta"""
    n = .5 * ridged(ctx.fbm(3.0, 5)) + .5 * ctx.fbm(7, 4)
    b = blur(n.astype(F32), 2.2 * ctx.U)
    gy, gx = np.gradient(b)
    l = .66 + np.tanh((-gx * .8 - gy * 1.1) * H / 7.0) * .24 + .12 * (ctx.fbm(1.6, 3) - .5)
    return ramp([(0, (92, 106, 156)), (.35, (146, 160, 200)), (.6, (200, 208, 226)), (.82, (234, 236, 240)), (1, (250, 248, 242))], np.clip(l, 0, 1)), l, np.arctan2(gx, -gy)


def blanco(W, H, seed=6400):
    """enterrados: solo nieve, de muy cerca"""
    ctx = Ctx(W, H, seed)
    U, (u, v) = ctx.U, ctx.uv()
    T, l, th = _nieve(ctx, u, v, W, H)
    T = mixc(T, (240, 241, 244), .50)
    rumbo = (.55 + .5 * (ctx.fbm(1.5, 3) - .5)).astype(F32)
    return dict(T=np.clip(T, 0, 255), reg=np.full((H, W), 3, np.uint8), rumbo=rumbo, detalle=np.zeros((H, W), F32), tono='NIEVE', seed=seed, orden=[(.5, .0), (.1, .2), (.9, .3), (.2, .5), (.8, .7), (.1, .9), (.9, 1)])


def ojos_castanos(T, P, u, v, W, H, rx=.055, ry=.030, baja=(.012, .034), luz=(.30, -.35)):
    """el iris, castaño oscuro, con el punto de luz que hace que alguien mire"""
    U = np.sqrt(W * H) / 1946
    for k in ('ojo_d', 'ojo_i'):
        z = elipse_(u, v, P[k] + np.array(baja), rx, ry, W, H) < 1
        ir = z & (T[..., 0] > T[..., 1] * 1.75) & (T.mean(-1) < 105)
        if ir.sum() < 20 * U * U:
            continue
        s = blur(ir.astype(F32), 1.0 * U)[..., None]
        l = T.mean(-1, keepdims=True)
        T = T + (l * COL(1.10, .80, .60) * .80 - T) * s
        yy, xx = np.nonzero(ir)
        cx, cy, r = xx.mean(), yy.mean(), np.sqrt(len(xx) / np.pi)
        b = np.exp(-(((u * W - cx - luz[0] * r) / (1.7 * U)) ** 2 + ((v * H - cy - luz[1] * r) / (1.9 * U)) ** 2) ** 1.6)[..., None]
        T = T + (COL(246, 244, 240) - T) * .9 * b
    return T.astype(F32)


def tabei(W, H, seed=1975):
    ctx = Ctx(W, H, seed)
    U, (u, v) = ctx.U, ctx.uv()
    N, l, th = _nieve(ctx, u, v, W, H)
    C, a, P = figura('tabei', W, H)
    r = np.hypot((u - .36) * W / H, v - .52)
    T = mixc(N, (150, 166, 208), .52 * smooth(.95, .35, r))                                # el hueco del que sale, en sombra azul
    T = mixc(T, (84, 98, 150), .50 * np.exp(-((r - .40) / .16) ** 2) * smooth(.95, .2, v))
    T = T * (1 - a[..., None]) + C * a[..., None]
    T = ojos_castanos(T, P, u, v, W, H)
    # nieve prendida en la piel de la capucha, el pelo, el gorro y las gafas
    lu = blur((C.mean(-1) * a).astype(F32), 2 * U)
    piel = (C[..., 0] > C[..., 2] * 1.22) & (C[..., 0] > 70)
    gr = ctx.fbm(15, 5) + .60 * (ctx.fbm(70, 3) - .5) + .10 * smooth(.75, .1, v)
    ros = smooth(1.0, 1.22, elipse_(u, v, (P['cara'][0] + .012, P['cara'][1] - .005), .150, .245, W, H))      # la cara, despejada: acaba de limpiársela
    pr = smooth(.55, .66, gr) * (a > .5) * (1 - blur(piel.astype(F32), 2.5 * U)) * ros
    cj = np.zeros((H, W), F32)                                                  # y un poco en las cejas y el pómulo
    rg = np.random.default_rng(4)
    for k, dx_, dy_, sx_, sy_, n_ in (('ojo_d', 0, -.056, .017, .004, 30), ('ojo_i', 0, -.056, .017, .004, 30), ('ojo_i', .030, .075, .012, .012, 9), ('ojo_d', -.02, .08, .012, .010, 6)):
        for _ in range(n_):
            q = P[k] + (dx_ + rg.normal(0, sx_), dy_ + rg.normal(0, sy_))
            cv2.circle(cj, (int(q[0] * W), int(q[1] * H)), max(1, int(rg.uniform(.6, 1.9) * U)), float(rg.uniform(.35, .9)), -1, cv2.LINE_AA)
    pr = np.clip(np.maximum(pr, blur(cj, .8 * U)), 0, 1)
    gy_, gx_ = np.gradient(blur(gr.astype(F32), 1.5 * U))
    ni = ramp([(0, (128, 144, 192)), (.45, (186, 196, 222)), (.75, (232, 234, 238)), (1, (253, 251, 246))], np.clip(.72 + (gy_ * .8 - gx_ * .9) * H / 26 + .25 * (lu / 160 - .4), 0, 1))
    T = T + (ni - T) * (pr * .95)[..., None]
    # la nieve que aún la cubre por abajo
    x = u[0]
    yl = np.interp(x, [0, .10, .22, .34, .46, .58, .70, 1], [.80, .815, .86, .925, .895, .84, .80, .77]) + .030 * (ruido1d(x, 7, 3) - .5) + .012 * (ruido1d(x, 26, 4) - .5)
    dy = v - yl[None]
    b = np.clip(dy * H / 2 + .5, 0, 1)
    N2, _, _ = _nieve(Ctx(W, H, seed + 7), u, v, W, H)
    N2 = mixc(N2, (252, 250, 244), .45 * np.exp(-(dy / .018) ** 2))
    N2 = mixc(N2, (150, 164, 206), .55 * smooth(.02, .22, dy))
    T = T * (1 - b[..., None]) + N2 * b[..., None]
    T = T * (1 - (.22 * smooth(-.05, 0, dy) * (dy < 0) * a)[..., None])
    fig = (a > .5) & (b < .5)
    reg = np.where(fig, 5, 3).astype(np.uint8)
    rumbo = np.where(fig, np.nan, .5 + 1.2 * (ctx.fbm(1.5, 3) - .5)).astype(F32)
    det = np.zeros((H, W), F32)
    det[(elipse_(u, v, P['cara'], .20, .25, W, H) < 1) & fig] = 1
    for k, rx, ry in (('ojo_d', .075, .050), ('ojo_i', .075, .050), ('boca', .085, .045)):
        det[(elipse_(u, v, P[k], rx, ry, W, H) < 1) & fig] = 2
    return dict(T=np.clip(T, 0, 255), reg=reg, rumbo=rumbo, detalle=det, protege=np.clip(blur(np.where(fig, .55, 0).astype(F32) + .3 * (det > .5), 6 * U), 0, .9), tono='NIEVE', seed=seed, P=P, fig=fig,
                orden=[(.33, .50), (.30, .30), (.40, .15), (.50, .5), (.3, .8), (.1, .5), (.1, .1), (.6, .1), (.8, .3), (.9, .7), (.6, .9), (.1, .95)])


# ------------------------------------------------------------------ 1924
VISTA_NE = dict(latlon=(27.9985, 86.9370), z_abs=8480, rumbo=213.5, hfov=50, cy=.60, sol=(250, 38))


def foto(W, H, seed=1924, corre=0.0):
    ctx = Ctx(W, H, seed)
    U, (u, v) = ctx.U, ctx.uv()
    pasa = lambda F, k=1.0: F if not corre else cv2.remap(F.astype(F32), ((u + corre * k) * W - .5).astype(F32), (v * H - .5).astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    m = PA.monte(VISTA_NE, W, H, seed)
    luz = np.clip(m['l'] * 1.0 - .02, 0, 1)
    c = ramp([(0, (22, 24, 40)), (.25, (48, 52, 76)), (.5, (92, 96, 118)), (.75, (160, 158, 164)), (1, (222, 214, 200))], luz)
    lejos = 1 - np.exp(-np.where(m['terr'], m['d'], 0) / 900.0)
    niebla = np.clip(.55 * smooth(.36, .72, pasa(ctx.fbm(1.8, 5, sx=.55)) + .22 * (v - .35)) + .30 * smooth(.45, .8, pasa(ctx.fbm(3.5, 4, sx=.4), 1.5)), 0, 1)
    gris = ramp([(0, (74, 78, 104)), (.5, (112, 114, 134)), (1, (164, 158, 158))], np.clip(.95 - v * .9 + .35 * (pasa(ctx.fbm(1.5, 4, sx=.5), .7) - .5), 0, 1))
    T = np.where(m['terr'][..., None], mixc(c, (118, 120, 140), .62 * lejos), gris).astype(F32)
    T = T + (gris * 1.06 - T) * (niebla * np.where(m['terr'], .30 + .55 * lejos, .5))[..., None]
    reg = np.where(m['terr'], 3, 0).astype(np.uint8)
    rumbo = np.where(m['terr'], np.nan, -.08).astype(F32)
    # Irvine, en la arista, ya medio en la niebla
    ys = np.where(m['terr'], np.arange(H)[:, None], H).min(0) / H                          # el perfil
    ui = .845
    pie = (ui, float(np.interp(ui, u[0], ys)) + .034)
    T, ai, Pi = coloca(T, 'irvine', W, H, pie, .235, tinte=(.88, .90, 1.0), vela=.34, aire=(112, 114, 134))
    s = np.exp(-(((u - ui) / .035) ** 2 + ((v - pie[1] + .004) / .012) ** 2)) * m['terr'] * (1 - ai)
    T = T * (1 - .45 * s)[..., None]
    fi = ai > .5
    reg[fi], rumbo[fi] = 5, np.nan
    # donde irá el texto, más noche
    T = mixc(T, (24, 26, 46), .72 * smooth(.66, 1.02, v + .10 * (u - .6)))
    # Mallory
    C, a, P = figura('mallory', W, H)
    C = np.clip(C * COL(1.04, .98, .92), 0, 255)
    T = T * (1 - a[..., None]) + C * a[..., None]
    fig = a > .5
    reg[fig], rumbo[fig] = 5, np.nan
    qd = np.array([P[f'foto{i}'] for i in range(4)])
    papel = np.zeros((H, W), np.uint8)
    cv2.fillPoly(papel, [np.round(qd * (W, H) * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
    claro = (C.min(-1) > 118) & (np.ptp(C, axis=-1) < 70)                                   # sin los dedos que lo sujetan
    papel = cv2.morphologyEx(((papel > 0) & claro).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    det = np.zeros((H, W), F32)
    det[(elipse_(u, v, P['cara'], .15, .22, W, H) < 1) & fig] = 1
    det[(elipse_(u, v, P['mano'], .17, .20, W, H) < 1) & fig] = 1
    det[(elipse_(u, v, Pi('cara'), .05, .06, W, H) < 1) & fi] = 1
    for k, rx, ry in (('ojo_d', .045, .030), ('ojo_i', .045, .030), ('boca', .050, .026), ('yema', .085, .080)):
        det[(elipse_(u, v, P[k], rx, ry, W, H) < 1) & fig] = 2
    # la foto se pinta entera y con el pincel más fino: el borde del papel ha de ser recto. Debajo queda el brochazo blanco que sobrevive al final
    det[cv2.dilate(papel.astype(np.uint8), np.ones((2 * int(7 * U) + 1,) * 2, np.uint8)) > 0] = 2
    e_ = (qd[3] - qd[0]) * (W, H)
    rumbo[papel] = np.arctan2(e_[1], e_[0])
    return dict(T=np.clip(T, 0, 255), reg=reg, rumbo=rumbo, detalle=det, protege=np.clip(blur(np.where(fig, .5, 0).astype(F32) + .3 * (det > .5), 6 * U), 0, .9), tono='ALBA', seed=seed, P=P, papel=papel, quad=qd, fig=fig, irvine=fi,
                orden=[(.45, .60), (.36, .62), (.36, .30), (.30, .15), (.25, .45), (.15, .7), (.5, .8), (.6, .6), (.75, .2), (.85, .3), (.9, .6), (.75, .9), (.1, .1), (.6, .05)])


# ------------------------------------------------------------------ los que bajan
def volver(W, H, seed=8848, sol=2.1):
    e = PA.sombra(W, H, seed, sol)
    U = Ctx(W, H, seed).U
    T, reg, rumbo, det, yl = e['T'], e['reg'], e['rumbo'], e['detalle'], e['yl']
    v = (np.arange(H)[:, None] + .5) / H
    u = (np.arange(W)[None] + .5) / W
    for n, uu, h, tin in (('baja1', .700, .285, (1.0, .96, .92)), ('baja0', .575, .250, (1.0, .92, .92))):
        y = float(np.interp(uu, u[0], yl)) + .040
        T, a, P = coloca(T, n, W, H, (uu, y), h, tinte=tin, vela=.06, aire=(150, 120, 160))
        # la nieve tapa la suela y guarda su sombra larga, cuesta abajo
        x_ = (u - uu) + .55 * (v - y) * H / W
        s = np.exp(-((x_ + .012) / .020) ** 2) * smooth(y - .006, y + .004, v) * smooth(y + .085, y, v)
        T = T + (COL(104, 92, 146) - T) * (.55 * s * (1 - a))[..., None]
        f = a > .5
        reg[f], rumbo[f] = 5, np.nan
        det[f] = np.maximum(det[f], 1)
        q = np.clip((v - (y - .012 + .006 * np.sin(u * 160))) * H / 2, 0, 1) * (np.abs(u - uu) < .03)
        T = T + (COL(236, 190, 176) - T) * (q * a)[..., None]
    e.update(T=np.clip(T, 0, 255).astype(F32), protege=blur((det > .5).astype(F32) * .4, 4 * U), seed=seed)
    return e


def trazos_foto(qd, W, H, seed=1924):
    """el papel, a brochazos: lo primero que se pone en el cuadro y lo último que queda. → bloque para Registro"""
    rng = np.random.default_rng(seed)
    U = float(np.sqrt(W * H)) / 1946.0
    q = qd * (W, H)
    P, w, c = [], [], []
    for n, an, k in ((26, 10.5, .97), (30, 5.5, 1.02), (34, 3.2, 1.05)):
        for i in range(n):
            s = (i + .5) / n + rng.normal(0, .15 / n)
            a0, a1 = q[0] + (q[1] - q[0]) * s, q[3] + (q[2] - q[3]) * s
            g = an * U * .5 / np.hypot(*(a1 - a0))
            t = np.linspace(g + rng.uniform(0, .03), 1 - g - rng.uniform(0, .05), 10)
            if rng.random() < .5:
                t = t[::-1]
            m = np.clip(s, an * U * .5 / np.hypot(*(q[1] - q[0])), 1 - an * U * .5 / np.hypot(*(q[1] - q[0])))
            a0, a1 = q[0] + (q[1] - q[0]) * m, q[3] + (q[2] - q[3]) * m
            P.append(a0 + (a1 - a0) * t[:, None] + rng.normal(0, .5, 2))
            w.append(an * U)
            c.append(np.array((232, 224, 204)) * k * rng.uniform(.93, 1.05))
    n = len(P)
    c = np.clip(np.array(c, F32), 0, 255)
    return dict(P=np.concatenate(P).astype(F32), cnt=np.full(n, 10, np.int32), w0=np.array(w, F32), w1=np.array(w, F32), c0=c, c1=c, tipo=0, fase=0, sem=rng.integers(0, 2 ** 31, n).astype(np.uint32), seco=.12)


def _con_foto(W, H):
    e = foto(W, H)
    e['previo'] = trazos_foto(e['quad'], W, H)
    return e


ESTUDIOS = dict(hielo=hielo, blanco=blanco, tabei=tabei, foto=_con_foto, volver=volver)


if __name__ == '__main__':
    import lienzo as L
    nom, W, sal = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    H = W * 1188 // 2112
    e = ESTUDIOS[nom](W, H)
    Image.fromarray(e['T'].astype(np.uint8)).save(sal.replace('.png', '_objetivo.png'))
    if '--objetivo' not in sys.argv:
        Image.fromarray(L.pinta(e['T'], e['reg'], e['seed'], rumbo=e['rumbo'], detalle=e.get('detalle'), protege=e.get('protege'), orden=L.camino(e['orden']), tono=getattr(L, e['tono']), desnudo=e.get('desnudo'), previo=e.get('previo'), luego=e.get('luego'))).save(sal)
