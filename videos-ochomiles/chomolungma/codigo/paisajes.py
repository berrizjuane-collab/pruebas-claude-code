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


def sombra(W, H, seed=8848):
    ctx = Ctx(W, H, seed)
    U = ctx.U
    niv0, cum, extra = ES.terreno()
    niv, _ = mar(niv0, 6120.0, 430.0)
    esc = dict(en_cumbre='Everest', ojo=30, rumbo=271, hfov=66, cy=.335, sol=(79.0, 2.1), paleta='alba', cielo='alba', acabado='alba',
               cielo_E=14.0, bruma_D=150000.0, resplandor_k=0.0, linea_firn=5800.0, nieve_sesgo=11.0, bump=0.4, bruma_valle=0.0, intensidad_luz=1.35, objetos=[], sombra_tmax=170000.0)
    ES._TERR['niv'] = niv
    ES._TERR.pop('g', None)
    cam = ES.camara_de(esc, W, H)
    buf = R3.render(cam, niv, sol=R3.vector_sol(*esc['sol']), pen=0.012, tmax=170000.0)
    T, reg, theta, cam, buf, info = ES.componer_T(esc, W, H, np.random.default_rng(seed), log=lambda *a: None, buf=buf)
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
    return dict(T=np.clip(T, 0, 255), reg=reg, rumbo=rumbo, detalle=det, yl=yl, cam=cam, buf=buf, nube=nube)


ESCENAS = dict(sombra=sombra)

if __name__ == '__main__':
    import lienzo as L
    nom, W, sal = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    H = W * 9 // 16
    e = ESCENAS[nom](W, H)
    Image.fromarray(e['T'].astype(np.uint8)).save(sal.replace('.png', '_objetivo.png'))
    if '--objetivo' not in sys.argv:
        orden = L.camino([(.5, .33), (.2, .34), (.02, .2), (.4, .1), (.9, .1), (.95, .35), (.75, .4), (.5, .4), (.33, .38), (.3, .5), (.1, .5), (.05, .75), (.3, .75), (.55, .6), (.9, .55), (.95, .8), (.7, .9), (.45, 1)])
        Image.fromarray(L.pinta(e['T'], e['reg'], 8848, rumbo=e['rumbo'], detalle=e.get('detalle'), orden=orden, tono=L.ALBA)).save(sal)
