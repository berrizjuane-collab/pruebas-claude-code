"""paisajes.py — imágenes objetivo de los paisajes, sobre el relieve real (motor/).

    python3 paisajes.py sombra ANCHO SALIDA.png [--objetivo]

sombra · La sombra del Chomolungma al amanecer, vista desde la cima hacia el oeste. El mar de nubes es una capa más del relieve:
         la sombra que cae sobre él la calcula el mismo trazado de rayos que ilumina las montañas, con el sol a 2° de altura.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.append(os.path.join(AQUI, 'motor'))
import escena as ES
import render3d as R3
import terreno as TR
from base import F32, Ctx, blur, mix, mixc, ramp, ridged, ruido1d, smooth

COL = lambda *c: np.array(c, F32)


def ruido_mundo(x0, y0, c, shape, celda, seed):
    """ruido de valor anclado al terreno: el mismo en todos los niveles del relieve"""
    g = np.random.default_rng(seed).random((512, 512)).astype(F32)
    xs, ys = (x0 + np.arange(shape[1]) * c) / celda + 5000.37, (y0 + np.arange(shape[0]) * c) / celda + 5000.71
    mx, my = np.meshgrid(np.mod(xs, 508).astype(F32) + 1, np.mod(ys, 508).astype(F32) + 1)
    return np.clip(cv2.remap(g, mx, my, cv2.INTER_CUBIC), 0, 1)


def mar(niv, cota, alto, seed=8):
    """sube el relieve hasta el techo de un mar de nubes de cota y relieve dados"""
    out, mask = [], []
    for n in niv:
        z = np.zeros(n.z.shape, F32)
        for k, (celda, a) in enumerate(((9000, .26), (4200, .28), (1900, .24), (850, .14), (380, .08))):
            if celda < 2.5 * n.c:
                z += a * 0.6
                continue
            q = ruido_mundo(n.x0, n.y0, n.c, n.z.shape, celda, seed + k)
            z += a * 1.5 * np.abs(2 * q - 1) ** 0.85                                 # lomos redondos, pliegues estrechos
        zc = cota + alto * (z - 0.5)
        out.append(TR.Nivel(np.maximum(n.z, zc).astype(np.float32), n.x0, n.y0, n.c))
        mask.append(zc > n.z)
    return out, mask


LUNGTA = [(46, 95, 168), (237, 232, 219), (178, 58, 46), (63, 122, 74), (227, 179, 65)]        # azul, blanco, rojo, verde, amarillo


def banderas(T, reg, det, puntos, n, ancho, seed, viento=(-.55, .35), luz=(-.5, -.6, .62), brillo=1.0, sombra_=(70, 74, 128)):
    """una cuerda de lung ta. Cada paño es una superficie que ondea: se sombrea con su normal y se deja ver su tinta de xilografía"""
    H, W = reg.shape
    rng = np.random.default_rng(seed)
    P = np.array(puntos, float) * (W, H)
    tt = np.linspace(0, 1, 400)
    cu = (1 - tt)[:, None] ** 2 * P[0] + 2 * ((1 - tt) * tt)[:, None] * P[1] + tt[:, None] ** 2 * P[2]        # la cuerda, vencida por el peso
    ds = np.r_[0, np.cumsum(np.hypot(*np.diff(cu, axis=0).T))]
    en = lambda s: np.array([np.interp(s, ds, cu[:, k]) for k in (0, 1)])
    SS = 4
    x0, y0 = np.maximum(np.floor(cu.min(0) - ancho * W * 2.2), 0).astype(int)
    x1, y1 = np.minimum(np.ceil(cu.max(0) + ancho * W * 2.2), (W, H)).astype(int)
    im = np.zeros(((y1 - y0) * SS, (x1 - x0) * SS, 3), np.uint8)
    al = np.zeros(im.shape[:2], np.uint8)
    q = lambda p: np.round((np.asarray(p) - (x0, y0)) * SS * 16).astype(np.int32)
    L = np.array(luz) / np.linalg.norm(luz)
    paso = ds[-1] / n
    N, K = 22, 26
    for i in range(n):
        a = i * paso + paso * .06
        an = paso * .86
        lar = an * rng.uniform(1.10, 1.25)
        col = np.array(LUNGTA[(i + seed) % 5], float)
        f0, amp, tir = rng.uniform(0, 6.28), rng.uniform(.10, .20), rng.uniform(.7, 1.25)
        s, t = np.meshgrid(np.linspace(0, 1, N + 1), np.linspace(0, 1, K + 1))
        base = np.stack([np.interp(a + s * an, ds, cu[:, k]) for k in (0, 1)], -1)
        # cae y se la lleva el viento; la onda crece hacia el borde libre
        caida = np.stack([viento[0] * tir * t ** 1.3, (1 - .42 * tir * t * abs(viento[0])) * t], -1) * lar
        onda = amp * t ** .8 * np.sin(5.2 * t + 4.4 * s + f0) + .05 * t * np.sin(11 * s - 7 * t + 2 * f0)
        z = onda * lar
        XY = base + caida + np.stack([.55 * z, -.30 * z], -1)
        G = np.stack([XY[..., 0], XY[..., 1], z * 1.6], -1)
        nn = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))
        nn /= np.linalg.norm(nn, axis=-1, keepdims=True) + 1e-9
        nn *= np.sign(nn[..., 2:3] + 1e-9)
        lz = np.clip(nn @ L, 0, 1)
        gast = .90 + .20 * rng.random((K + 1, N + 1))
        # xilografía: un caballo en el centro y renglones alrededor, solo como manchas de tinta
        tinta = (((np.abs(s - .5) < .16) & (np.abs(t - .48) < .13)) * .5 + ((np.floor(t * 17) % 2 == 0) & (s > .12) & (s < .88) & (t > .10) & (t < .90)) * .30) * (rng.random((K + 1, N + 1)) < .8)
        c = (np.array(sombra_) / 255 * col * .62)[None, None] + (col * brillo - np.array(sombra_) / 255 * col * .62) * (lz ** 1.1)[..., None]
        c = np.clip(c * (gast * (1 - tinta * .55))[..., None], 0, 255)
        for k in range(K):
            for j in range(N):
                pol = q([XY[k, j], XY[k, j + 1], XY[k + 1, j + 1], XY[k + 1, j]])
                cv2.fillConvexPoly(im, pol, c[k, j].tolist(), cv2.LINE_8, 4)
                cv2.fillConvexPoly(al, pol, 255, cv2.LINE_8, 4)
    cv2.polylines(im, [q(cu)], False, (206, 186, 176), max(1, int(.0011 * W * SS)), cv2.LINE_AA, 4)
    cv2.polylines(al, [q(cu)], False, 255, max(1, int(.0011 * W * SS)), cv2.LINE_AA, 4)
    im = cv2.resize(im, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(F32)
    al = cv2.resize(al, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(F32) / 255
    im = np.where(al[..., None] > .02, im / np.maximum(al, .02)[..., None], im)
    z_ = (slice(y0, y1), slice(x0, x1))
    T[z_] = T[z_] + (np.clip(im, 0, 255) - T[z_]) * al[..., None]
    reg[z_] = np.where(al > .4, 5, reg[z_])
    det[z_] = np.maximum(det[z_], cv2.dilate(al, np.ones((3, 3))))


def sombra(W, H, seed=8848, sol=2.1):
    ctx = Ctx(W, H, seed)
    U = ctx.U
    niv0, cum, extra = ES.terreno()
    niv, _ = mar(niv0, 6120.0, 430.0)
    esc = dict(en_cumbre='Everest', ojo=30, rumbo=271, hfov=66, cy=.335, sol=(79.0, sol), paleta='alba', cielo='alba', acabado='alba',
               cielo_E=14.0, bruma_D=150000.0, resplandor_k=0.0, linea_firn=5800.0, nieve_sesgo=11.0, bump=0.4, bruma_valle=0.0, intensidad_luz=1.35, objetos=[], sombra_tmax=170000.0)
    ES._TERR['niv'] = niv
    ES._TERR.pop('g', None)
    cam = ES.camara_de(esc, W, H)
    buf = R3.render(cam, niv, sol=R3.vector_sol(*esc['sol']), pen=0.012, tmax=170000.0)
    T, reg, theta, cam, buf, info = ES.componer_T(esc, W, H, np.random.default_rng(seed), log=lambda *a: None, buf=buf)
    ES._TERR['niv'] = niv0                                                       # el terreno se devuelve sin nubes
    ES._TERR.pop('g', None)
    T, reg = T.astype(F32), reg.astype(np.uint8)
    d, terr = np.where(np.isfinite(buf['dist']), buf['dist'], 1e9), np.isfinite(buf['dist'])
    u, v = ctx.uv()
    # ---- cielo hacia el oeste al salir el sol: arriba lapislázuli; el cinturón de Venus; pegada al horizonte, la sombra de la Tierra
    h = np.clip((cam.cy / H - v) / (cam.cy / H), 0, 1)
    cielo = ramp([(0, (150, 142, 184)), (.07, (180, 150, 184)), (.20, (224, 162, 160)), (.38, (178, 136, 172)), (.62, (94, 92, 154)), (1, (31, 43, 96))],
                 np.clip(h * (1 + .16 * (u - .33)) + 0.13 * (ctx.fbm(1.6, 4, sx=.45) - .5) * smooth(.04, .3, h), 0, 1))
    cirro = smooth(.54, .84, ctx.fbm(3.0, 4, sx=.20, sy=2.8)) * smooth(.12, .5, h) * smooth(1.0, .6, h)
    cielo = mixc(cielo, (250, 196, 176), .42 * cirro)
    T[~terr] = cielo[~terr]
    # ---- nubes: donde el rayo toca por encima del terreno verdadero
    z0 = np.full(d.shape, -1e9, F32)
    for n in reversed(niv0):
        fx, fy = (buf['px'] - n.x0) / n.c, (buf['py'] - n.y0) / n.c
        q = cv2.remap(n.z, fx.astype(F32), fy.astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=-1e9)
        z0 = np.where(q > -1e8, q, z0)
    nube = smooth(2, 45, np.where(terr, buf['pz'] - z0, 0)) * terr
    s = buf['sol']
    ns = buf['nx'] * s[0] + buf['ny'] * s[1] + buf['nz'] * s[2]
    vis = blur(np.where(terr, buf['vis'], 1).astype(F32), 0.8 * U)
    # las nubes dejan pasar luz: se modelan con la normal exagerada, y de lejos se promedia en vez de motear
    e_ = 4.5 * smooth(60000, 9000, np.where(terr, d, 1e6)) + 1.0
    nn = np.stack([buf['nx'] * e_, buf['ny'] * e_, buf['nz']], -1)
    nn /= np.linalg.norm(nn, axis=-1, keepdims=True) + 1e-9
    nn = np.where(terr[..., None], nn, (0, 0, 1))
    nsx = nn[..., 0] * s[0] + nn[..., 1] * s[1] + nn[..., 2] * s[2]
    forma = blur(np.where(nube > .5, nsx, 0).astype(F32), 1.2 * U)
    lejania = smooth(20000, 90000, np.where(terr, d, 1e6))
    lit = vis * mix(.25 + .75 * smooth(-.42, .40, forma), .86 + .4 * forma, lejania)
    cenital = smooth(.55, 1.0, nn[..., 2]) * .55 + .45 * smooth(-.5, .5, nn[..., 0] * -.5 + nn[..., 1] * .8)     # a la sombra modela el cielo
    c = ramp([(0, (84, 92, 146)), (.30, (160, 126, 164)), (.6, (246, 180, 152)), (1, (255, 226, 180))], lit * 1.05)
    copa = np.where(nube > .5, smooth(.10, .62, (buf['pz'] - 6120.0) / 430.0 + .5), .5).astype(F32)          # las copas ven más cielo que los pliegues
    c = c * (1 + (1 - vis) * (.55 * (cenital - .5) + .62 * (copa - .5)) + vis * .20 * (copa - .5) + 0.05 * (ctx.fbm(7, 3, sx=.4, sy=1.6) - .5))[..., None]
    c = mix(blur(c.astype(F32), 1.6 * U), c, .35)
    T = T + (c - T) * nube[..., None]
    reg[nube > .5] = 1
    # ---- la pared en sombra también se modela: recibe el azul de arriba y el rosa del poniente
    roca = terr & (nube < .5)
    m = (.62 * (blur(np.where(terr, buf['nz'], 0).astype(F32), .8 * U) - .45) + .25 * np.where(terr, -buf['nx'], 0)) * (1 - vis)
    T = np.where(roca[..., None], T * (1 + m)[..., None] + (COL(20, 6, 10) * (1 - vis)[..., None] * np.clip(-buf['nx'], 0, 1)[..., None]), T).astype(F32)
    # ---- aire: cuanto más lejos, más del color del horizonte; la sombra también se vela
    k = (1 - np.exp(-np.where(terr, d, 0) / 105000.0)) ** 1.35 * .80
    lejos = COL(252, 196, 166) * vis[..., None] + COL(102, 104, 158) * (1 - vis[..., None])
    T = np.where(terr[..., None], T + (lejos - T) * k[..., None], T)
    # el horizonte no es una línea: se pierde en el aire. Está 3° por debajo de la horizontal, porque desde aquí la Tierra se curva
    hz = float(np.median(terr.argmax(0))) / H
    k = .94 * smooth(.030, .004, np.abs(v - hz - .004) + .030 * (ctx.fbm(6, 4, sx=.30) - .40))
    T = T + (COL(196, 160, 178) - T) * k[..., None]
    reg[(k > .5) & (d > 60000)] = 0
    # ---- la arista de nieve de la cima, a los pies
    x = u[0]
    yl = np.interp(x, [0, .30, .42, .55, .70, .84, 1.0], [1.25, 1.06, .985, .905, .835, .80, .775]) + .010 * (ruido1d(x, 9, 3) - .5) + .004 * (ruido1d(x, 40, 4) - .5)
    dy = v - yl[None, :]
    a = np.clip(dy * H + .5, 0, 1)
    # ondas del viento: lomos largos que bajan hacia la izquierda, con la luz rasante detrás de quien mira
    ang = np.radians(24)
    p, q = (u * W / H) * np.cos(ang) - v * np.sin(ang), (u * W / H) * np.sin(ang) + v * np.cos(ang)
    g = np.random.default_rng(5).random((400, 400)).astype(F32)
    N = lambda fp, fq, o: np.clip(cv2.remap(g, (p * fp + 40 + o).astype(F32), (q * fq + 40 + 2 * o).astype(F32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT), 0, 1)
    warp = .10 * (N(5, 5, 3) - .5)
    N2 = lambda fp, fq, o: np.clip(cv2.remap(g, (p * fp + 40 + o).astype(F32), ((q + warp) * fq + 40 + 2 * o).astype(F32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT), 0, 1)
    rel = .62 * ridged(N2(1.7, 7, 11)) ** 1.3 + .26 * ridged(N2(4.5, 21, 23)) ** 1.4 * smooth(.25, .7, N(3, 3, 71)) + .05 * ridged(N2(13, 70, 31)) + .07 * N2(40, 160, 41)
    loma = N(1.6, 2.4, 57)
    rel = blur(rel, 1.0 * U)
    gy, gx = np.gradient(rel)
    fuerza = .35 + .65 * smooth(0, .22, dy)                                  # de cerca las ondas se ven grandes
    luz = .62 + np.tanh((gy * .9 + gx * .35) * H / 14.0) * .30 * fuerza + .42 * (loma - .5) + .30 * smooth(.035, 0, dy)
    luz = np.clip(luz * smooth(1.45, .80, v + .34 * (1 - u)), 0, 1)
    n_ = ramp([(0, (74, 80, 138)), (.3, (112, 108, 166)), (.55, (188, 150, 172)), (.78, (240, 194, 172)), (1, (255, 228, 194))], luz)
    T = T + (n_ - T) * a[..., None]
    reg[a > .5] = 3
    rumbo = np.full((H, W), np.nan, F32)
    rumbo[a > .5] = -ang
    rumbo[(nube > .5) & (a < .5)] = -.06
    rumbo[(k > .25) & (a < .5)] = -.05
    det = np.zeros((H, W), F32)
    banderas(T, reg, det, [(.565, .93), (.80, .90), (1.04, .40)], 10, .05, 5, viento=(.62, .35))
    rumbo[det > .4] = np.nan
    return dict(T=np.clip(T, 0, 255), reg=reg, rumbo=rumbo, detalle=det, yl=yl, cam=cam, buf=buf, nube=nube, tono='ALBA',
                orden=[(.5, .33), (.2, .34), (.02, .2), (.4, .1), (.9, .1), (.95, .35), (.75, .4), (.5, .4), (.33, .38), (.3, .5), (.1, .5), (.05, .75), (.3, .75), (.55, .6), (.9, .55), (.95, .8), (.7, .9), (.45, 1)])


# ------------------------------------------------------------------ el monte, desde el oeste y desde el norte
def monte(esc, W, H, seed):
    """relieve sombreado de una vista: roca, nieve, luz. Cada escena lo tiñe después con su propia paleta"""
    esc = dict(dict(paleta='alba', cielo='alba', acabado='alba', bruma_D=260000.0, resplandor_k=0.0, bruma_valle=0.0, objetos=[]), **esc)
    ES._TERR.pop('g', None)
    ES._TERR.pop('niv', None)
    cam = ES.camara_de(esc, W, H)
    niv, _, _ = ES.terreno()
    buf = R3.render(cam, niv, sol=R3.vector_sol(*esc['sol']), pen=esc.get('pen', .02), tmax=160000.0)
    T, reg, th, cam, buf, info = ES.componer_T(esc, W, H, np.random.default_rng(seed), log=lambda *a: None, buf=buf)
    d = np.where(np.isfinite(buf['dist']), buf['dist'], 1e9)
    l = T[..., 0] * .299 + T[..., 1] * .587 + T[..., 2] * .114
    # el modelado lo manda el relieve (normal, sombra arrojada, pendiente); las manchas del mapa de roca solo matizan
    U = float(np.sqrt(W * H)) / 1946.0
    terr = np.isfinite(buf['dist'])
    b_ = {k: blur(np.where(terr, buf[k], 0).astype(F32), .9 * U) for k in ('nx', 'ny', 'nz', 'vis')}
    s = R3.vector_sol(*esc['sol'])
    nl = np.clip(b_['nx'] * s[0] + b_['ny'] * s[1] + b_['nz'] * s[2], 0, 1) * b_['vis']
    pared = smooth(.74, .50, b_['nz'])
    l_ = l / 255
    rel = .16 + .16 * b_['nz'] + 1.02 * nl ** .85
    rel = rel * (1 - .34 * pared) + .30 * (blur(l_.astype(F32), 1.2 * U) - blur(l_.astype(F32), 16 * U)) + .16 * (l_ - blur(l_.astype(F32), 3 * U))
    pun = np.unravel_index(np.argmax(np.where(np.isfinite(buf['dist']), buf['pz'], -1)), d.shape)
    return dict(T=T.astype(F32), l=np.clip(rel, 0, 1).astype(F32), l0=l_.astype(F32), pared=pared, reg=reg.astype(np.uint8), rumbo=th, d=d, terr=np.isfinite(buf['dist']), z=np.where(np.isfinite(buf['pz']), buf['pz'], 0).astype(F32),
                roca=np.clip(np.asarray(info['roca'], F32), 0, 1), vis=np.where(np.isfinite(buf['dist']), buf['vis'], 1).astype(F32), buf=buf, cam=cam, punta=(pun[1] / W, pun[0] / H))


def penacho(ctx, u, v, p, largo, sube, ancho, seed=0, abre=1.0):
    """la nieve que el viento arranca de la cima: hilos que salen juntos y se deshacen"""
    W, H = ctx.W, ctx.H
    s = (u - p[0]) / largo                                                     # 0 en la cima, 1 en la punta deshecha
    q = np.clip(s, 0, 1.4)
    eje = p[1] - sube * q ** .8 - .012 * np.sin(5 * q)
    r = (v - eje + .13 * abre * q * (ctx.fbm(3.4, 4) - .5) + .060 * abre * q ** .6 * (ctx.fbm(8, 4) - .5)) / (.010 + ancho * q ** .55)
    cuerpo = np.exp(-np.abs(np.where(r > 0, r * 1.35, r * .85)) ** 2.4) * smooth(-.006, .02, s)
    n = ctx.fbm(5, 5, sx=.30, sy=1.2)
    jir = smooth(-.05, .45, n - .75 * smooth(.25, 1.15, q))                                                                    # sale denso y se rompe en jirones hacia la punta
    hil = ctx.fbm(10, 4, sx=.16, sy=1.5)
    return np.clip(cuerpo * jir * (.42 + .75 * smooth(.30, .72, hil)), 0, 1), np.arctan2(-sube * .8 / np.maximum(q, .05) ** .2 / largo * H / W * np.sign(largo), 1.0) * np.ones_like(u)


VISTA_N = dict(latlon=(28.06, 86.845), z_abs=6600, rumbo=135.0, hfov=30, cy=.93)
VISTA_O = dict(latlon=(27.9617, 86.6830), ojo=30, rumbo=82.6, hfov=23.5, cy=.90)
NORMAL = np.nan


def piedra(W, H, seed=29):
    """de noche, desde el Rongbuk: la cara norte entera y su penacho, a la luz de la luna"""
    ctx = Ctx(W, H, seed)
    U, (u, v) = ctx.U, ctx.uv()
    m = monte(dict(VISTA_N, sol=(262, 30)), W, H, seed)
    k = 1 - np.exp(-np.where(m['terr'], m['d'], 0) / 26000.0)
    luz = np.clip(m['l'] * 1.08 - .10, 0, 1)
    c = ramp([(0, (6, 9, 26)), (.22, (17, 25, 62)), (.42, (44, 58, 112)), (.62, (104, 122, 176)), (.82, (182, 194, 222)), (1, (236, 238, 240))], luz * mix(1.0, .92, m['roca']))
    c = mixc(c, (34, 46, 96), .42 * k)
    ab = smooth(.62, 1.05, v)                                                  # abajo, la noche: ahí van las palabras
    c = mixc(c, (9, 12, 34), .86 * ab)
    luna = np.exp(-(((u - .80) * W / H / .75) ** 2 + ((v - .02) / .55) ** 2))
    cielo = ramp([(0, (9, 14, 42)), (.5, (20, 30, 78)), (1, (48, 64, 124))], np.clip(v * 1.5 + .16 * (ctx.fbm(2.0, 4, sx=.5) - .5) + .42 * luna, 0, 1))
    T = np.where(m['terr'][..., None], c, cielo).astype(F32)
    reg = np.where(m['terr'], np.where(m['d'] < 5500, 3, 2), 0).astype(np.uint8)
    rumbo = np.where(m['terr'], np.nan, -.16).astype(F32)
    a, th = penacho(ctx, u, v, m['punta'], -.42, .060, .085, 2)
    a *= .92
    T = mixc(T, (226, 230, 240), a * (.62 + .38 * ctx.fbm(8, 3)))
    reg[(a > .22) & ~m['terr']] = 1
    rumbo = np.where((a > .12) & ~m['terr'], th + .25 * (ctx.fbm(5, 3) - .5), rumbo)
    det = (np.hypot((u - m['punta'][0]) * W / H, v - m['punta'][1]) < .20).astype(F32) * (m['terr'] | (a > .1))
    return dict(T=np.clip(T, 0, 255), reg=reg, rumbo=rumbo.astype(F32), detalle=det * 1.0, punta=m['punta'], tono='NOCHE',
                orden=[(m['punta'][0], .22), (.40, .40), (.62, .45), (.5, .6), (.2, .55), (.85, .6), (.2, .22), (.05, .2), (.7, .1), (.95, .2), (.9, .9), (.5, .95), (.05, .9)])


def nombres(W, H, cual, seed=1856, corre=0.0):
    """la misma montaña desde el oeste. cual: cumbre (el mar recién hecho roca) · mapa · cielo · cuerpo"""
    ctx = Ctx(W, H, seed)
    U, (u, v) = ctx.U, ctx.uv()
    m = monte(dict(VISTA_O, sol=(252, 11) if cual != 'mapa' else (262, 34)), W, H, seed)
    p, terr, d, l = m['punta'], m['terr'], m['d'], m['l']
    lejos = smooth(12000, 21000, d) * terr                                      # el macizo del Everest, el Lhotse y el Nuptse
    reg = np.where(terr, np.where(d < 9000, 3, 2), 0).astype(np.uint8)
    rumbo = np.where(terr, np.nan, -.08).astype(F32)
    det = (lejos > .5).astype(F32) * (np.hypot((u - p[0]) * W / H, v - p[1]) < .42)
    out = dict(punta=p, m=m, tono='DIA')
    pie = np.interp(u[0], np.linspace(0, 1, W), np.where(terr & (d > 12000), 1, 0).argmax(0) / H)[None, :]
    if cual == 'cumbre':
        T = ramp([(0, (5, 16, 24)), (.3, (14, 52, 62)), (.52, (46, 104, 108)), (.74, (130, 172, 160)), (1, (232, 236, 214))], np.clip(l * .98 - .18 + .12 * smooth(6900, 8700, m['z']) * terr, 0, 1))
        T = mixc(T, (24, 66, 78), .50 * (1 - np.exp(-np.where(terr, d, 0) / 30000.0)))
        T = mixc(T, (5, 16, 24), .80 * smooth(.66, 1.02, v))
        cielo = ramp([(0, (8, 26, 38)), (.55, (28, 72, 84)), (1, (112, 150, 146))], np.clip(v * 2.0 + .5 * (ctx.fbm(1.8, 4, sx=.35) - .5), 0, 1))
        T = np.where(terr[..., None], T, cielo)
        out['tono'] = 'NOCHE'
    elif cual == 'mapa':                                                        # un levantamiento: tinta sepia aguada sobre papel viejo
        papel = ramp([(0, (206, 190, 158)), (1, (236, 226, 202))], np.clip(.55 + 1.1 * (ctx.fbm(2.4, 4) - .5) + .35 * (ctx.fbm(12, 3) - .5), 0, 1))
        agua = np.clip(1.02 - l * 1.12, 0, 1) ** 1.25 * smooth(1.05, .62, v + .10 * (ctx.fbm(3, 3) - .5))
        T = mixc(papel, (86, 64, 48), .62 * agua * mix(.45, 1, lejos) * terr)
        T = mixc(T, (70, 92, 122), .22 * lejos * (l < .5))
        bor = np.abs(cv2.Laplacian(blur(terr.astype(F32), 1.2 * U), cv2.CV_32F))
        T = mixc(T, (58, 40, 30), np.clip(bor / (bor.max() * .5), 0, 1) * .8)
        man = smooth(.06, 0, np.abs(np.hypot((u - .90) * W / H, v - .16) - .13 + .02 * (ctx.fbm(6, 3) - .5))) * .12            # la huella de una taza
        T = mixc(T, (120, 84, 50), man)
        rumbo = np.where(terr, np.nan, .05).astype(F32)
        reg[~terr] = 4
        out['tono'] = 'PAPEL'
    elif cual == 'cielo':                                                       # solo una frente asoma; lo demás es cielo
        h = np.clip((p[1] + .62 - v) / (p[1] + .62), 0, 1)
        cielo = ramp([(0, (226, 226, 226)), (.18, (196, 210, 226)), (.45, (112, 148, 196)), (.75, (56, 92, 158)), (1, (31, 58, 124))],
                     np.clip(h + .30 * (ctx.fbm(1.7, 4, sx=.45) - .5), 0, 1))
        pasa = lambda F, k=1.0: F if not corre else cv2.remap(F.astype(F32), ((u - corre * k) * W - .5).astype(F32), (v * H - .5).astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        ci = smooth(.50, .80, pasa(ctx.fbm(2.6, 5, sx=.28, sy=2.0), .5)) * smooth(0, .25, h)
        cielo = mixc(cielo, (242, 240, 234), .62 * ci)
        roca = ramp([(0, (58, 78, 128)), (.4, (112, 136, 180)), (.7, (196, 208, 224)), (1, (255, 250, 238))], np.clip(l * 1.12 - .06, 0, 1))
        roca = mixc(roca, (150, 176, 210), .28)
        ola = v + .16 * (pasa(ctx.fbm(2.2, 5, sx=.6)) - .5) + .05 * (pasa(ctx.fbm(7, 4), 1.4) - .5)
        nub = smooth(p[1] + .105, p[1] + .235, ola + .03 * np.sin(9 * (u - corre)))                                                        # el mar de nubes que se traga las faldas
        T = np.where(terr[..., None], roca, cielo)
        n_ = pasa(ctx.fbm(3.2, 5, sx=.55, kind='billow'), 1.2)
        cn = ramp([(0, (118, 142, 188)), (.35, (172, 188, 214)), (.65, (224, 226, 230)), (1, (255, 250, 240))], np.clip(.95 - 1.25 * n_ + .42 * smooth(1.05, .4, v), 0, 1))
        cn = mixc(cn, (58, 88, 150), .74 * smooth(.62, 1.0, v))
        T = T + (cn - T) * nub[..., None]
        reg[nub > .5] = 1
        rumbo[nub > .5] = np.nan
        det *= nub < .6
        out['nub'] = nub
    else:                                                                       # el cuerpo: el último sol sobre la piedra, granate y oro
        T = ramp([(0, (30, 9, 20)), (.20, (64, 17, 34)), (.38, (122, 34, 48)), (.56, (186, 74, 52)), (.74, (232, 146, 64)), (.90, (250, 204, 122)), (1, (255, 236, 186))], np.clip(l * .98 - .20 + .26 * smooth(6900, 8700, m['z']) * terr, 0, 1))
        T = mixc(T, (74, 24, 52), .30 * (1 - np.exp(-np.where(terr, d, 0) / 30000.0)))
        som = smooth(.52, .80, v + .10 * (ctx.fbm(2.5, 4) - .5)) * (1 - .55 * lejos)                                             # la sombra ya ha subido por los valles
        T = T + (ramp([(0, (18, 10, 28)), (1, (62, 30, 64))], np.clip(l * 1.2 - .1, 0, 1)) - T) * (.90 * som)[..., None]
        T = mixc(T, (16, 9, 24), .72 * smooth(.74, 1.05, v))
        h = np.clip(v / .62, 0, 1)
        cielo = ramp([(0, (26, 16, 44)), (.35, (66, 28, 62)), (.7, (150, 62, 74)), (1, (226, 138, 88))], np.clip(h ** 1.2 + .32 * (ctx.fbm(1.7, 4, sx=.4) - .5), 0, 1))
        T = np.where(terr[..., None], T, cielo)
        a, th = penacho(ctx, u, v, p, .40, .050, .070, 1)
        T = mixc(T, (255, 196, 132), .85 * a * ~terr)
        reg[(a > .25) & ~terr] = 1
        rumbo = np.where((a > .12) & ~terr, th, rumbo)
        out['tono'], out['penacho'] = 'ORO', a
    out.update(T=np.clip(T, 0, 255).astype(F32), reg=reg, rumbo=rumbo.astype(F32), detalle=det,
               orden=[(p[0], p[1]), (p[0] - .15, .38), (.75, .35), (.9, .45), (.6, .5), (.3, .5), (.05, .5), (.1, .15), (.45, .05), (.9, .1), (.9, .7), (.5, .7), (.1, .7), (.1, .95), (.5, .95), (.95, .95)])
    return out


def curvas_de_nivel(m, W, H, paso=150, desde=5600):
    """las curvas de nivel del relieve de verdad, vistas en perspectiva: lo que un topógrafo pondría sobre el papel. → [(cota, (n, 2))]"""
    z = blur(np.where(m['terr'], m['z'], 0).astype(F32), 1.2)
    ok = m['terr'] & (m['d'] > 11000)
    out = []
    for c in range(desde, 8849, paso):
        k = ((z > c) & ok).astype(np.uint8)
        cs, _ = cv2.findContours(k, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        for q in cs:
            q = q[:, 0].astype(float)
            if len(q) < 90:
                continue
            i = q.astype(int)
            x, y = np.clip(i[:, 0], 2, W - 3), np.clip(i[:, 1], 2, H - 3)
            dentro = ok[y - 2, x] & ok[y, x] & ok[y + 2, x] & (np.abs(z[y - 2, x] - z[y + 2, x]) < 90)                          # sin las siluetas
            t = np.nonzero(np.diff(np.r_[0, dentro.astype(int), 0]))[0]
            for a, b in zip(t[::2], t[1::2]):
                if b - a > 45:
                    out.append((c, q[a:b]))
    return out


def aire(W, H, seed=8000):
    """la arista sureste desde el collado Sur, de noche: una fila de luces. El cuadro no llega a cubrirse"""
    ctx = Ctx(W, H, seed)
    U, (u, v) = ctx.U, ctx.uv()
    m = monte(dict(latlon=(27.966, 86.930), z_abs=8000, rumbo=350.5, hfov=50, cy=.70, sol=(232, 30)), W, H, seed)
    p, terr = m['punta'], m['terr']
    l = np.clip(m['l'] * .80 - .08, 0, 1)
    T = ramp([(0, (4, 5, 12)), (.22, (11, 14, 34)), (.45, (30, 38, 76)), (.75, (74, 88, 136)), (1, (124, 136, 176))], l)
    T = mixc(T, (5, 6, 14), .75 * smooth(.55, 1.0, v))
    cielo = ramp([(0, (5, 7, 20)), (.6, (12, 17, 44)), (1, (26, 34, 74))], np.clip(v * 1.6 + .25 * (ctx.fbm(1.8, 4, sx=.5) - .5), 0, 1))
    T = np.where(terr[..., None], T, cielo).astype(F32)
    reg = np.where(terr, 3, 0).astype(np.uint8)
    rumbo = np.where(terr, np.nan, -.1).astype(F32)
    # por donde sube la fila: del rellano de abajo a la cara triangular, y de ahí a la arista (perfil derecho)
    fila = np.array([(.30, .985), (.335, .90), (.40, .835), (.455, .765), (.50, .690), (.535, .610), (.555, .530), (.565, .455), (.545, .385), (.515, .315), (.492, .245)])
    s = np.linspace(0, 1, 60)
    ds = np.r_[0, np.cumsum(np.hypot(*(np.diff(fila, axis=0) * (W / H, 1)).T))]
    f = np.stack([np.interp(s, ds / ds[-1], fila[:, k]) for k in (0, 1)], -1)
    return dict(T=np.clip(T, 0, 255), reg=reg, rumbo=rumbo, detalle=np.zeros((H, W), F32), punta=p, fila=f, tono='NEGRO', m=m,
                orden=[(.3, .95), (.45, .75), (.55, .5), (p[0], p[1]), (.7, .6), (.9, .8), (.1, .7), (.1, .3), (.8, .2), (.5, .1)])


# ------------------------------------------------------------------ los fósiles: el mismo dibujo, de piedra y vivo
def _capsula(x, y, x0, y0, x1, y1, r0, r1):
    """altura de un cordón redondeado entre dos puntos"""
    dx, dy = x1 - x0, y1 - y0
    t = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
    d = np.hypot(x - x0 - t * dx, y - y0 - t * dy)
    r = r0 + (r1 - r0) * t
    return np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)) * r


def trilobites(x, y, seg=11):
    """altura de un trilobites visto desde arriba. x: −1..1 a lo ancho, y: −1 (cabeza) .. 1 (cola). → (altura, silueta)"""
    ax = np.abs(x)
    # contorno: cabeza en media luna, tórax que se estrecha, pigidio redondo
    an = np.where(y < -.42, np.sqrt(np.clip(1 - ((y + .42) / .58) ** 2, 0, 1)) * .98, np.where(y < .55, .93 - .30 * ((y + .42) / .97) ** 1.6, .635 * np.sqrt(np.clip(1 - ((y - .55) / .45) ** 2, 0, 1))))
    f = np.clip((an - ax) / .035, 0, 1)
    eje = .30 - .11 * (y + 1) / 2                                              # semiancho del raquis
    h = .30 * np.sqrt(np.clip(1 - (ax / np.maximum(an, 1e-3)) ** 2.2, 0, 1)) * f
    raq = np.sqrt(np.clip(1 - (ax / eje) ** 2, 0, 1))
    # tórax: anillos y costillas, curvadas hacia atrás
    tor = smooth(-.44, -.40, y) * smooth(.60, .54, y)
    yy = y - .10 * np.clip(ax - eje, 0, 1) ** 1.3 * 1.8
    k = (yy + .42) / .97 * seg
    cos = np.abs(np.sin(np.pi * k)) ** .55
    h = h + tor * f * (raq * .17 * (.45 + .55 * cos) + (ax > eje) * (.085 * cos - .02) * (1 - .35 * ax))
    surco = np.exp(-((ax - eje) / .030) ** 2)
    h = h - .075 * surco * f * (y > -.86) * (y < .85)
    # pigidio: lo mismo, más apretado y en abanico
    pig = smooth(.54, .60, y)
    kk = ((y - .55) + .20 * np.clip(ax - eje, 0, 1)) / .45 * 6
    h = h + pig * f * (raq * smooth(.92, .70, y) * .13 * (.5 + .5 * np.abs(np.sin(np.pi * kk)) ** .6) + (ax > eje) * .045 * np.abs(np.sin(np.pi * kk)) ** .7)
    # cabeza: glabela con sus surcos, ojos en media luna y borde
    ca = smooth(-.40, -.45, y)
    gl = np.sqrt(np.clip(1 - (ax / (.27 + .10 * (y < -.62))) ** 2 - np.clip((-(y + .66)) / .22, 0, 2) ** 2, 0, 1)) * (y < -.42)
    h = h + ca * gl * .27
    for q in (-.52, -.60, -.68):
        h = h - ca * .035 * np.exp(-((y - q + .10 * ax) / .013) ** 2) * (ax > .12) * (gl > .1)
    oj = np.clip(1 - (((ax - .50) / .085) ** 2 + ((y + .60) / .13) ** 2), 0, 1) ** .5
    h = h + ca * oj * .15 - ca * .05 * np.exp(-((np.hypot((ax - .50) / .13, (y + .60) / .18) - 1) / .22) ** 2)
    bo = np.clip((an - ax) / .10, 0, 1)
    h = h + ca * .06 * np.exp(-((bo - .30) / .22) ** 2) * f
    # espinas genales
    es = np.maximum(_capsula(x, y, .93, -.44, .99, .02, .045, .008), _capsula(x, y, -.93, -.44, -.99, .02, .045, .008))
    h = np.maximum(h, es * 2.2)
    return np.maximum(h, 0), np.maximum(f * (an > .02), (es > .003) * 1.0)


def crinoideo(x, y, abre=1.0, brazos=9, seed=0, mece=0.0):
    """un lirio de mar: tallo de anillos, cáliz y brazos con pínulas. y: 0 (pie) .. 1 (punta de los brazos); x en la misma unidad. → (altura, silueta, parte)"""
    rng = np.random.default_rng(seed)
    cx = lambda q: .035 * np.sin(2.6 * q + .4) + mece * q ** 2
    s = x - cx(y)
    st = (y < .60) & (y > -.2)
    r = .0145 + .0025 * np.sin(y * 9)
    an = np.abs(np.sin(np.pi * y / .0125)) ** .5
    ht = np.sqrt(np.clip(1 - (s / (r * (.86 + .16 * an))) ** 2, 0, 1)) * r * (.62 + .50 * an) * st
    m = (np.abs(s) < r * 1.02) & st
    # cáliz
    q = (y - .585) / .085
    ra = .016 + .036 * np.clip(q, 0, 1) ** .7
    hc = np.sqrt(np.clip(1 - (s / ra) ** 2, 0, 1)) * ra * (q > 0) * (q < 1.15) * (.80 + .20 * np.abs(np.sin(9 * q + 3 * np.abs(s) / ra)))
    h, sil, parte = np.maximum(ht, hc), m | (hc > 0), np.where(hc > ht, 2, np.where(m, 1, 0))
    for i in range(brazos):                                                    # los brazos se abren en copa y las puntas vuelven a cerrarse
        u = (i - (brazos - 1) / 2) / ((brazos - 1) / 2)
        a0, L, N = u * (.50 + .42 * abre) + rng.normal(0, .035), .36 * rng.uniform(.90, 1.06) * (1 - .10 * abs(u)), 22
        p = np.array([cx(.66) + u * .040, .650])
        pts = [p]
        for k in range(N):
            q = k / N
            an_ = a0 * (.55 + 1.35 * np.sin(np.pi * min(q * 1.25, 1)) - 1.15 * q ** 2) + .07 * np.sin(5 * q + 2.1 * i)
            p = p + L / N * np.array([np.sin(an_), np.cos(an_)])
            pts.append(p)
        for k in range(N):
            r0, r1 = .0088 * (1 - .72 * k / N), .0088 * (1 - .72 * (k + 1) / N)
            c = _capsula(x, y, *pts[k], *pts[k + 1], r0, r1)
            parte = np.where(c > h, 3, parte)
            h, sil = np.maximum(h, c), sil | (c > 0)
            t = pts[k + 1] - pts[k]
            t = t / np.linalg.norm(t)
            for g in (-1, 1):                                                   # las pínulas, como las barbas de una pluma
                nn = np.array([-t[1], t[0]]) * g
                e = pts[k + 1] + (.046 - .016 * abs(2 * k / N - .9)) * (nn * .62 + t * .80) * min(1, .35 + k / 5)
                c = _capsula(x, y, *pts[k + 1], *e, .0032, .0014)
                parte = np.where(c > h, 4, parte)
                h, sil = np.maximum(h, c), sil | (c > 0)
    return h, sil, parte


#           clase, u, v, tamaño (fracción del alto), giro en grados, semilla
FOSILES = [('tri', .36, .47, .215, -28, 0), ('tri', .535, .775, .115, -52, 1), ('tri', .155, .755, .090, 74, 2), ('tri', .105, .455, .070, 32, 5),
           ('cri', .815, 1.02, .93, -5, 3), ('cri', .945, 1.03, .70, 7, 4), ('cri', .695, 1.02, .56, -9, 8)]


def fosiles(W, H):
    """alturas, silueta y dueño de cada píxel, para toda la losa"""
    u, v = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H)
    h, sil, id_, parte = np.zeros((H, W), F32), np.zeros((H, W), F32), np.full((H, W), -1), np.zeros((H, W), int)
    loc = np.zeros((H, W, 2), F32)
    for i, (cl, cu, cv_, tam, g, sd) in enumerate(FOSILES):
        a = np.radians(g)
        dx, dy = (u - cu) * W / H / tam, (v - cv_) / tam
        x, y = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)
        if cl == 'tri':
            c = (np.abs(x) < .85) & (np.abs(y) < 1.1)
            q = np.zeros((H, W)), np.zeros((H, W))
            hh, ss = trilobites(x[c] / .70, y[c], 11)
            q[0][c], q[1][c] = hh, ss
            hh, ss, pp = q[0] * tam * .62, q[1], np.where(q[1] > 0, 5, 0)
        else:
            c = (np.abs(x) < .60) & (y < .1) & (y > -1.1)
            q = np.zeros((H, W)), np.zeros((H, W)), np.zeros((H, W), int)
            q[0][c], q[1][c], q[2][c] = crinoideo(x[c], -y[c], seed=sd, brazos=13)
            hh, ss, pp = q[0] * tam * 1.25, q[1].astype(float), q[2]
        n = ss > .5
        h = np.where(n, hh, h)
        sil = np.maximum(sil * (1 - ss), ss)
        id_[n], parte[n] = i, pp[n]
        loc[n] = np.stack([x[n], y[n]], -1)
    return h.astype(F32), sil.astype(F32), id_, parte, loc


def _relieve(h, W, H, luz, fuerza=1.0):
    gy, gx = np.gradient(h * H)
    n = np.stack([-gx * fuerza, -gy * fuerza, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    L = np.array(luz, float) / np.linalg.norm(luz)
    return (n @ L).astype(F32), n.astype(F32)


def fondo_marino(W, H, cual, seed=470):
    """cual: caliza (la losa con sus fósiles) · mar (el agua, sin ellos) · vivo (los mismos fósiles, con su color de vivos)"""
    ctx = Ctx(W, H, seed)
    U, (u, v) = ctx.U, ctx.uv()
    h, sil, id_, parte, loc = fosiles(W, H)
    out = dict(id=id_, parte=parte, loc=loc, sil=sil)
    if cual == 'caliza':
        # caliza gris, en lajas, con grietas finas y luz rasante de luna
        lam = .010 * ridged(ctx.fbm(3.2, 5, sx=.35, sy=1.6)) + .006 * ctx.fbm(12, 4) + .0022 * ctx.fbm(60, 3)
        q = u * 1.3 + v * .55 + .10 * (ctx.fbm(3, 5) - .5)
        gr = np.exp(-((np.mod(q * 2.6 + .3, 1) - .5) / .0065) ** 2) + .7 * np.exp(-((np.mod((v * 1.2 - u * .35 + .07 * (ctx.fbm(4, 5) - .5)) * 2.1, 1) - .5) / .005) ** 2)
        gr = gr * smooth(.42, .62, ctx.fbm(2.4, 3))
        hs = blur(sil, 7 * U)
        hh = lam * (1 - .6 * sil) + .62 * h - .010 * np.clip(hs - sil, 0, 1) - .006 * gr * (1 - sil)
        nl, n = _relieve(blur(hh, .8 * U), W, H, (-.62, -.60, .50), 2.3)
        ao = np.clip(blur(hh, 6 * U) - hh, 0, .02) / .02
        c = np.clip(.13 + .78 * np.clip(nl, 0, 1) ** 1.25 - .34 * ao + .12 * (ctx.fbm(5, 4) - .5) - .30 * gr * (1 - sil), 0, 1)
        T = ramp([(0, (12, 15, 32)), (.25, (48, 52, 78)), (.5, (112, 110, 122)), (.75, (184, 176, 166)), (1, (240, 230, 208))], c)
        T = mixc(T, (150, 118, 84), .26 * smooth(.45, .75, ctx.fbm(3.5, 4)) * (1 - sil) + .10 * sil)                       # óxido
        vi = smooth(1.30, .25, np.hypot((u - .42) * 1.25, (v - .42)))
        T = mixc(T, (10, 13, 32), .72 * (1 - vi))
        reg = np.where(sil > .5, 5, 3).astype(np.uint8)
        rumbo = np.where(sil > .5, np.nan, .20).astype(F32)
        out.update(tono='NOCHE', detalle=(blur(sil, 2 * U) > .05).astype(F32))
    elif cual == 'mar':
        # agua verde y negra: la luz baja en haces desde arriba, el fondo es fango en penumbra
        T = ramp([(0, (78, 146, 132)), (.16, (32, 100, 102)), (.42, (12, 58, 68)), (.75, (6, 30, 42)), (1, (4, 17, 26))], np.clip(v * 1.05 + .15 * np.abs(u - .30) + .14 * (ctx.fbm(1.8, 4, sx=.4) - .5), 0, 1))
        a = (u - .26) * W / H + (v + .35) * -.18
        haz = ctx.fbm(1, 1) * 0
        ph = np.arctan2((u - .22) * W / H, v + .55)
        for f, k, o in ((23, .5, .3), (41, .3, 1.7), (71, .2, 4.1)):
            haz = haz + k * (.5 + .5 * np.sin(f * ph + o))
        T = mixc(T, (150, 206, 180), .34 * smooth(.45, .95, haz) * smooth(.85, .0, v) * smooth(.9, .2, np.abs(ph)))
        on = ridged(ctx.fbm(3.0, 4, sx=.16, sy=2.6)) ** 2.4                                                                      # vetas horizontales: el agua que después se plegará
        T = mixc(T, (96, 168, 156), .30 * on * smooth(.9, .1, v))
        sup = smooth(.075, .0, v + .035 * np.sin(17 * u + 4 * ctx.fbm(2, 2)) + .03 * (ctx.fbm(7, 3, sx=.5) - .5))
        T = mixc(T, (206, 232, 206), .62 * sup)
        yl = .905 + .030 * (ruido1d(u[0], 5, 3) - .5) - .03 * smooth(.55, 1, u[0])
        su = smooth(-.004, .012, v - yl[None])
        fo = ramp([(0, (8, 22, 28)), (.6, (30, 62, 62)), (1, (92, 128, 112))], np.clip(.30 + .95 * (ctx.fbm(8, 4, sx=.45, sy=1.9) - .5) + .42 * smooth(.05, 0, v - yl[None]) - .25 * np.abs(u - .3), 0, 1))
        T = T + (fo - T) * su[..., None]
        reg = np.where(su > .5, 5, 0).astype(np.uint8)
        rumbo = np.where(su > .5, .05, 0.0 + .5 * (ctx.fbm(3, 3) - .5)).astype(F32)
        out.update(tono='MAR', detalle=np.zeros((H, W), F32))
    else:
        nl, n = _relieve(blur(h, .8 * U), W, H, (-.45, -.75, .50), 1.5)
        c = np.clip(.10 + .92 * np.clip(nl, 0, 1), 0, 1)
        tri = ramp([(0, (22, 14, 18)), (.3, (92, 40, 26)), (.6, (190, 104, 46)), (.85, (240, 186, 104)), (1, (255, 236, 184))], c)
        tal = ramp([(0, (28, 14, 22)), (.5, (150, 84, 70)), (1, (246, 208, 168))], c)
        bra = ramp([(0, (40, 10, 24)), (.4, (150, 32, 48)), (.75, (226, 104, 86)), (1, (255, 206, 170))], c)
        T = np.where((parte == 5)[..., None], tri, np.where((parte >= 3)[..., None], bra, tal))
        T = mixc(T, (14, 58, 66), .30 * smooth(.2, 1.0, v))
        reg, rumbo = np.where(sil > .5, 5, 3).astype(np.uint8), np.full((H, W), np.nan, F32)
        out.update(tono='MAR', detalle=(sil > .5).astype(F32))
    out.update(T=np.clip(T, 0, 255).astype(F32), reg=reg, rumbo=rumbo, orden=[(.36, .47), (.55, .3), (.8, .5), (.9, .8), (.6, .75), (.2, .8), (.05, .4), (.2, .1), (.7, .08), (.97, .2)])
    return out


ESCENAS = dict(sombra=sombra, piedra=piedra, aire=aire, **{k: (lambda W, H, k=k: nombres(W, H, k)) for k in ('cumbre', 'mapa', 'cielo', 'cuerpo')},
               **{k: (lambda W, H, k=k: fondo_marino(W, H, k)) for k in ('caliza', 'mar', 'vivo')})

if __name__ == '__main__':
    import lienzo as L
    nom, W, sal = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    H = W * 9 // 16
    e = ESCENAS[nom](W, H)
    Image.fromarray(e['T'].astype(np.uint8)).save(sal.replace('.png', '_objetivo.png'))
    if '--objetivo' not in sys.argv:
        orden = L.camino(e['orden'])
        Image.fromarray(L.pinta(e['T'], e['reg'], 8848, rumbo=e['rumbo'], detalle=e.get('detalle'), protege=e.get('protege'), orden=orden, tono=getattr(L, e.get('tono', 'DIA')))).save(sal)
