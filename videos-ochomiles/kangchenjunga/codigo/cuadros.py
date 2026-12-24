"""cuadros.py — los cuadros con personas: la figura revelada en Blender, puesta en el Kangchenjunga de verdad.

    python3 cuadros.py parada 1920 1080 ../salida/parada_3d.exr ../salida/parada.png [--objetivo]
"""
import os
import sys

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, 'figura'))
import nubes as NU
import relieve as R
import superficie as S
from base import F32, Ctx, blur, lum, mix, mixc, ramp, smooth
from cuadro import Cuadro, camino, guarda
from revela import lee, tono

c_ = lambda *q: np.array(q, F32)
PARADA = os.path.join(AQUI, '..', 'salida', 'parada_3d.exr')


def figura(exr, W, H, exposicion, voltea=False):
    """→ rgb, alfa, máscara de cada índice, distancia y puntos en el cuadro. voltea: el cuadro mira al revés que el plató"""
    C, I, Z = (np.asarray(q, F32) for q in lee(exr))
    p = np.load(exr.replace('.exr', '.npz'))
    P = {k: (float(p[k][0]), 1 - float(p[k][1])) for k in p.files if p[k].shape == (2,)}
    if voltea:
        C, I, Z = (q[:, ::-1] for q in (C, I, Z))
        P = {k: (1 - x, y) for k, (x, y) in P.items()}
    a = np.clip(C[..., 3], 0, 1)
    rgb = tono(C / np.maximum(a, 1e-3)[..., None] * c_(1, 1, 1, 0), exposicion)
    f = lambda q: np.ascontiguousarray(q) if q.shape[:2] == (H, W) else cv2.resize(np.ascontiguousarray(q), (W, H), interpolation=cv2.INTER_AREA if q.shape[1] > W else cv2.INTER_CUBIC)
    idx = np.stack([f(((np.round(I) == k) & (a > .5)).astype(F32)) for k in range(8)])
    return f(rgb), np.clip(f(a), 0, 1), idx, f(np.minimum(Z, 200)), P


def mar(V, techo, az, el):
    """→ dónde hay nube y cuánta luz tiene. V: la vista con el techo puesto"""
    zf, zg = techo
    (lf, af), (lg, ag) = NU.ilumina(zf, S.P, az, el), NU.ilumina(zg, R.PASO, az, el)
    f = lambda a, b: np.where(V.dentro, V.muestra(a), V.gruesa(b))
    es = np.where(V.D > 0, smooth(-8, 8, f(zf, zg) - f(V.m['z'], R.malla())), 0)
    px = 1.0 * V.D / V.f                                                          # lejos, un píxel abarca muchos bultos
    l, al = f(lf, lg), f(af, ag)
    k = smooth(20, 90, px)
    return es.astype(F32), l * (1 - k) + blur(l, 1.2) * k, al


def brochazos(W, H, U, desde, T, nieve, foco=.42, sem=1955):
    """los últimos brochazos: nieve, con la brocha casi seca, en abanico hacia quien mira. Cada uno se acaba donde se le acaba la pintura"""
    g = np.random.default_rng(sem)
    P, cnt, w, col, orden = [], [], [], [], []
    k = (nieve > .7).astype(F32)                                                 # solo se moja en nieve, nunca en las botas
    T = np.stack([blur(T[..., c] * k, 26 * U, 9 * U) for c in range(3)], -1) / np.maximum(blur(k, 26 * U, 9 * U), 1e-3)[..., None]
    for capa, (an, la, paso) in enumerate((((60, 100), 150, .55), ((30, 62), 120, .60), ((12, 26), 105, .95))):
        x = -30 * U
        while x < W + 30 * U:
            a = g.uniform(*an) * U
            cx = x + a / 2
            i = int(np.clip(cx, 0, W - 1))
            cerca = np.exp(-((cx / W - foco) / .17) ** 2)                        # delante de las botas, cortos; a los lados, más sueltos
            L = g.uniform(.45, 1.05) * la * (1 - .62 * cerca) * U
            ang = (cx / W - foco) * 1.25 + g.normal(0, .07)
            d, n = np.array((np.sin(ang), np.cos(ang))), 7
            y0 = max(desde[max(0, i - int(a / 2)):i + int(a / 2) + 1]) + .42 * a
            t = np.linspace(0, 1, n)[:, None]
            q = np.array((cx, y0)) + d * L * t + np.array((d[1], -d[0])) * (g.normal(0, .05) * L * np.sin(np.pi * t))
            j = int(np.clip(np.median(desde) * .3 + desde[i] * .7 - g.uniform(8, 26) * U, 0, H - 1))
            c = T[j, max(0, i - 3):i + 4].mean(0)
            P.append(q)
            cnt.append(n)
            w.append(a)
            col.append(c * g.uniform(.88, 1.04))
            orden.append(capa * 10 + abs(cx / W - foco) * -4 + g.normal(0, .4))
            x += a * g.uniform(.7, 1.3) / (1.6 * paso)
    k = np.argsort(orden)
    col = np.array(col, F32)[k]
    return np.concatenate([P[i] for i in k]).astype(F32), np.array(cnt)[k], np.array(w, F32)[k], .92 * np.array(w, F32)[k], col, np.clip(col * .94, 0, 255), g.integers(1, 60000, len(k)).astype(np.uint32)


def lino(W, H):
    """la imprimación de este cuadro: tierra parda sobre lino, con su trama. No es noche ni es agua: es lo que hay antes de pintar"""
    g = Ctx(W, H, 12)
    a = np.ones((H, W, 3), F32) * c_(33, 29, 30) * (.78 + .44 * g.fbm(2.4, 4))[..., None]
    y, x = np.mgrid[0:H, 0:W].astype(F32) / g.U
    tr = np.sin(x * 2 * np.pi / 4.4 + 1.2 * g.fbm(20, 2)) * np.sin(y * 2 * np.pi / 4.4 + 1.2 * g.fbm(20, 2))
    pas = blur(g.rng.standard_normal((H, W), dtype=F32), 3 * g.U, 26 * g.U)
    return np.clip(a * (1 + .10 * tr + .06 * np.clip(pas / pas.std(), -2, 2))[..., None], 0, 255)


def parada(W, H, exr=PARADA):
    """25 de mayo de 1955, vistos desde la cima. Detrás, el Jannu. Delante de sus botas no hay nada pintado, ni lo habrá"""
    ctx = Ctx(W, H, 1955)
    U = ctx.U
    u, v = ctx.uv()
    F, a, idx, Z, P = figura(exr, W, H, 1.0, True)
    piel, na, tela, guante, equipo, nieve, masc = idx[1:]
    figu = np.clip(piel + na + tela + guante + masc + equipo * (Z < 9), 0, 1)
    # ---- lo que se ve desde la cima hacia el suroeste, con la cámara del plató
    az, ab = np.radians(243), np.arctan(.79 / 3.5)
    o = (88.1475, 27.7028, 8640)
    TE = NU.techo(5150)
    V = S.Vista(W, H, o, (o[0] + 60 * np.sin(az) / 98.6, o[1] + 60 * np.cos(az) / 110.8, o[2] - 60000 * np.tan(ab)), 58.7, techo=TE)
    L = S.luz(V.m, 262, 40)
    hay = V.D > 0
    lam = np.where(V.dentro, V.muestra(L['lam']) * (1 - .85 * V.muestra(L['sh'])), V.lejos(262, 40))
    ni = V.muestra(V.m['nieve'], .55)
    ro = np.clip(1 - ni, 0, 1)
    M = mix(ramp([(0, (40, 50, 92)), (.35, (84, 98, 142)), (.7, (206, 192, 182)), (1, (252, 236, 204))], lam), ramp([(0, (16, 18, 34)), (.6, (62, 58, 70)), (1, (140, 118, 100))], lam), ro[..., None])
    M = M * (1 + .30 * V.muestra(V.m['veta'], 0))[..., None]
    M = M + (c_(255, 236, 200) - M) * (.80 * smooth(.52, .86, lam) * V.dentro)[..., None]
    k = np.clip(1 - np.exp(-np.maximum(V.D - 3000, 0) / 26000), 0, .93)
    aire = ramp([(0, (74, 88, 136)), (1, (150, 146, 168))], smooth(8000, 70000, V.D))
    M = M + (aire - M) * k[..., None]
    # el sol queda detrás de las crestas: les enciende el canto
    d_ = np.where(hay, V.D, 1e6)
    q = max(1, int(round(2.2 * U)))
    salto = np.minimum(np.roll(d_, (q, -q), (0, 1)), np.roll(d_, (q, 0), (0, 1))) / np.maximum(d_, 1)
    canto = blur((smooth(1.05, 1.35, salto) * (V.D < 24000) * hay).astype(F32), .9 * U)
    M = M + (c_(255, 226, 178) - M) * (.85 * np.clip(canto, 0, 1) * (.35 + .65 * ctx.fbm(30, 2)))[..., None]
    # el cielo de los ocho mil: índigo casi negro arriba y un hilo de luz donde se acaba la Tierra
    yh = float(np.median(np.where(hay, np.arange(H)[:, None], H).min(0))) / H
    T = ramp([(0, (13, 15, 34)), (.40, (24, 29, 62)), (.75, (56, 66, 112)), (.94, (120, 122, 156)), (1, (184, 168, 170))], np.clip(v / yh, 0, 1) + .05 * (ctx.fbm(2.2, 4, sx=.5, sy=1.8) - .5))
    T = np.where(hay[..., None], M, T)
    # el mar de nubes, con bulto y en su sitio: las crestas salen de él como islas
    nu, lu, al = mar(V, TE, 262, 24)
    lejos = smooth(9000, 90000, V.D)
    resol = np.exp(-((u - .97) / .40) ** 2)                                                                       # hacia el sol, todo se dora
    q = np.clip(.70 * smooth(.26, .80, lu) + .34 * al + .02 + .20 * resol + .16 * (ctx.fbm(2.4, 3, sx=.6, sy=2.4) - .5), 0, 1)
    nc = ramp([(0, (36, 46, 94)), (.26, (70, 82, 136)), (.50, (128, 130, 172)), (.70, (206, 186, 184)), (.88, (248, 226, 194)), (1, (255, 244, 224))], q)
    nc = mix(nc, mix(c_(122, 128, 168), c_(214, 186, 172), (.8 * resol)[..., None]), (.70 * lejos)[..., None])
    T = mix(T, nc, nu[..., None])
    # el sol, por detrás y a la derecha, enciende la bruma de ese lado
    T = T + c_(66, 46, 22) * (np.exp(-((u - 1.02) / .40) ** 2 - ((v - yh) / .13) ** 2))[..., None]
    # ---- ellos y el último trozo de ladera (la nieve, revelada con menos luz, para que tenga forma)
    l = lum(F)
    ln = lum(figura(exr, W, H, .26, True)[0])
    n2, n3 = ctx.fbm(9, 4, sx=.5, sy=2.2), ctx.fbm(30, 3, sx=.4, sy=2.0)
    nn = ramp([(0, (22, 30, 66)), (.28, (50, 64, 116)), (.52, (104, 116, 164)), (.76, (196, 186, 190)), (.92, (246, 228, 198)), (1, (255, 243, 220))], np.clip(.58 * smooth(30, 190, ln) + 2.2 * (ln - blur(ln, 14 * U)) / 255 + .13 + .55 * (ctx.fbm(3.2, 4, sx=.45, sy=3.2) - .5) + .30 * (n2 - .5) + .16 * (n3 - .5) - .12 * smooth(60, 30, ln), 0, 1))
    F = mix(F, nn, nieve[..., None])
    det = (l - blur(l, 4 * U)) / 110
    F = F * (1 + (1.0 * det * (1 - .5 * nieve))[..., None])
    # las caras: un poco más de la luz que devuelve la cima, sin que el sol queme la nariz
    pf = F * c_(1.20, 1.15, 1.08)
    pf = mix(pf, c_(214, 160, 122), (.80 * smooth(138, 205, lum(pf)))[..., None])
    F = mix(F, pf, blur(piel, .8 * U)[..., None])
    # la nieve prendida en ropa y roca, en la misma luz que la del suelo
    pren = smooth(150, 215, l) * smooth(60, 25, F.max(-1) - F.min(-1)) * (1 - nieve) * (1 - na) * (1 - piel)
    F = mix(F, ramp([(0, (90, 100, 146)), (.6, (190, 182, 190)), (1, (252, 238, 214))], np.clip((l - 120) / 130, 0, 1)), (.85 * pren)[..., None])
    a_ = a[..., None]
    T = T * (1 - a_) + F * a_
    T = T * (1 - .30 * smooth(.34, 0, v) * (1 - figu) - .28 * smooth(.12, -.05, u) * (1 - figu))[..., None]
    # ---- lo que no se pinta: la nieve se acaba, a brochazos, medio paso por delante de las botas
    pie = max(P[k][1] for k in ('brown_pie_d', 'brown_pie_i'))
    i = np.arange(W) / W
    linea = (pie + .016 + .028 * (n2[int(pie * H)] - .5) + .040 * smooth(.50, 1.0, i) ** 1.5 + .012 * smooth(.25, 0, i)) * H
    sin = (np.arange(H)[:, None] > linea[None]) & (figu < .4) & (equipo < .4)
    cuerpo = (figu > .4) | (equipo > .4)
    bajo = np.where(cuerpo.any(0), H - np.argmax(cuerpo[::-1], 0), 0)                                            # los brochazos nacen por debajo de las suelas
    desde = np.maximum(linea - 12 * U, np.where(bajo > linea - 30 * U, bajo + 2 * U, 0))
    gr = lum(T)[..., None]                                                                                        # la saturación, un punto por debajo de la natural (§0)
    T = gr + (T - gr) * (.80 + .16 * figu)[..., None]
    # ---- regiones, rumbo, orden
    reg = np.zeros((H, W), np.uint8)
    reg[hay] = 2
    reg[hay & (V.D > 26000)] = 4
    reg[nu > .5] = 1
    reg[nieve > .5] = 3
    reg[figu > .5] = 5
    ru = np.where(nu > .45, .06 * np.sin(5 * u + 3 * v), V.caida())
    ru = np.where(a > .5, np.where(nieve > .5, -.05 + .10 * np.sin(4 * u), np.nan), ru).astype(F32)
    pl = np.zeros((H, W), np.uint8)
    pl[hay] = 1
    pl[nu > .5] = 2
    pl[nieve > .5] = 3
    pl[figu > .5] = 4
    pl[(piel > .5) | (guante > .5) | (masc > .5)] = 5
    ca, cb = P['brown_cara'], P['band_cara']
    cam = {0: camino([(1, .22), (.6, .1), (.2, .05), (0, .2)], .05), 1: camino([(1, .3), (.7, .35), (.4, .35), (0, .4)], .05), 2: camino([(1, .5), (.6, .55), (.2, .55), (0, .7)], .05),
           3: camino([(0, .85), (.4, .85), (1, .85)], .04), 4: camino([P['band_pie_i'], cb, P['band_mano_i'], P['brown_pie_i'], P['brown_mano_d'], ca, P['brown_pie_d']], .05, .03),
           5: camino([P['band_mano_i'], P['band_boca'], P['band_ojo_i'], P['brown_mano_d'], P['mascara'] if 'mascara' in P else P['brown_mascara'], P['brown_boca'], P['brown_ojo_d'], P['brown_ojo_i'], P['band_mano_d']], .04, .02)}
    el = lambda k, rx, ry: ((u - P[k][0]) * W / H / rx) ** 2 + ((v - P[k][1]) / ry) ** 2 < 1
    foco = ((el('brown_cara', .10, .12) | el('band_cara', .10, .11) | el('brown_mano_d', .08, .08) | el('brown_mano_i', .13, .11) | el('band_mano_d', .10, .08) | el('band_mano_i', .08, .09)) & (figu > .3)) | (na > .3)
    prot = np.clip(.55 * blur(figu, 4 * U) + .40 * blur(foco.astype(F32), 4 * U) + .35 * blur(nieve, 4 * U), 0, .92)
    return ctx, np.clip(T, 0, 255), reg, ru, pl, cam, dict(foco=foco.astype(F32), protege=prot, sin=sin, base=lino(W, H), sueltos=brochazos(W, H, U, desde, np.clip(T, 0, 255), nieve, P['brown_pie_i'][0]), tiza=c_(214, 214, 226), k_tiza=.6, k_hueco=.35)


ESCENAS = dict(parada=parada)

if __name__ == '__main__':
    W, H, exr, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
    ctx, T, reg, rumbo, pl, cam, ac = ESCENAS[sys.argv[1]](W, H, exr)
    guarda(out.replace('.png', '_objetivo.jpg'), np.where(ac['sin'][..., None], c_(9, 9, 16), T) if ac.get('sin') is not None else T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        guarda(out.replace('.png', '_limpio.jpg'), c.limpio())
        cv2.imwrite(out, c.final()[..., ::-1])
        c.guarda(out.replace('.png', '.npz'))
