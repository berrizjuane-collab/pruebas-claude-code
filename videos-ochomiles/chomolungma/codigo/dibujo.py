"""dibujo.py — «El lápiz»: Tenzing a línea. Los trazos salen de la forma (dónde se dobla cada superficie, dónde acaba cada cosa) y de la luz (rayado).

    python3 dibujo.py SALIDA.png        dibuja, guarda el registro de trazos en cache/cuadros/lapiz y deja una vista
"""
import os
import pickle
import sys

import cv2
import numpy as np
from contourpy import contour_generator
from numba import njit

import lienzo as L
from acabado import Acabado
from animador import CACHE, H, SS, U, W, capas
from base import F32, Ctx, blur, smooth
from estudios import FIG, figura
from pintor import PINCEL, Registro, dibuja

TIZA = np.array((236, 231, 220), F32)
ROJO, AZUL = np.array((206, 48, 40), F32), np.array((62, 104, 206), F32)


@njit(cache=True)
def _sigue(E, minimo):
    """recorre los píxeles de los bordes y los ordena en líneas; en un cruce sigue lo más recto posible"""
    H, W = E.shape
    E = E.copy()
    out, cnt = [], []
    for pasada in range(2):                                                    # primero, desde los cabos; luego, los lazos
        for y0 in range(1, H - 1):
            for x0 in range(1, W - 1):
                if not E[y0, x0]:
                    continue
                v = 0
                for dy in range(-1, 2):
                    for dx in range(-1, 2):
                        v += E[y0 + dy, x0 + dx]
                if pasada == 0 and v != 2:
                    continue
                n0 = len(out)
                y, x = y0, x0
                E[y, x] = 0
                out.append((x, y))
                px, py = 0.0, 0.0
                while True:
                    m, my, mx = -9.0, -1, -1
                    for dy in range(-1, 2):
                        for dx in range(-1, 2):
                            if (dx or dy) and 0 <= y + dy < H and 0 <= x + dx < W and E[y + dy, x + dx]:
                                q = (dx * px + dy * py) / (dx * dx + dy * dy) ** .5 + (.05 if dx * dy == 0 else 0)
                                if q > m:
                                    m, my, mx = q, y + dy, x + dx
                    if my < 0 or (px * px + py * py > .5 and m < -.2):
                        break
                    px, py = .7 * px + .3 * (mx - x), .7 * py + .3 * (my - y)
                    y, x = my, mx
                    E[y, x] = 0
                    out.append((x, y))
                k = len(out) - n0
                if k < minimo:
                    for _ in range(k):
                        out.pop()
                else:
                    cnt.append(k)
    return out, cnt


def lineas(E, minimo, paso=5.0, alisa=3):
    o, c = _sigue(E.astype(np.uint8), minimo)
    o, r, i = np.array(o, F32).reshape(-1, 2) + .5, [], 0
    for k in c:
        p = o[i:i + k]
        i += k
        for _ in range(alisa * 2):
            q = p.copy()
            q[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
            p = q
        l = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        n = max(3, int(l[-1] / paso) + 1)
        r.append(np.stack([np.interp(np.linspace(0, l[-1], n), l, p[:, j]) for j in (0, 1)], -1))
    return r


def parte(ls, largo, rng):
    """la mano no hace una línea de un metro: la corta en gestos y los solapa un poco"""
    o = []
    for p in ls:
        l = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        a = 0.0
        while a < l[-1] - 4:
            b = min(a + largo * rng.uniform(.6, 1.5), l[-1])
            if l[-1] - b < largo * .3:
                b = l[-1]
            n = max(3, int((b - a) / 7) + 1)
            q = np.stack([np.interp(np.linspace(max(0, a - 5), b, n), l, p[:, j]) for j in (0, 1)], -1)
            o.append(q + rng.normal(0, .45, q.shape) + rng.normal(0, .5, 2))
            a = b
    return o


def dibuja_tenzing(log=print):
    rng = np.random.default_rng(1953)
    C, a, P = figura('tenzing', W, H)
    lee = lambda s: cv2.imread(os.path.join(FIG, f'tenzing{s}.png'), cv2.IMREAD_UNCHANGED)[..., 2::-1].astype(F32) / 65535
    N, I = lee('_n') * 2 - 1, lee('_id')
    lum = (C @ np.array((.299, .587, .114), F32)) / 255
    v, u = np.meshgrid((np.arange(H) + .5) / H, (np.arange(W) + .5) / W, indexing='ij')
    # qué es nieve: el objeto más grande por abajo
    q = np.round(I * 63).astype(int)
    clave = q[..., 0] * 4096 + q[..., 1] * 64 + q[..., 2]
    ks, n = np.unique(clave[int(H * .9):], return_counts=True)
    nieve = (clave == ks[n.argmax()])
    nieve = cv2.morphologyEx(nieve.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    cuerpo = ~nieve & (a > .5)
    cuerpo = cv2.morphologyEx(cuerpo.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
    _, et, st, _ = cv2.connectedComponentsWithStats(cuerpo.astype(np.uint8))
    cuerpo = np.isin(et, 1 + np.nonzero(st[1:, 4] > .012 * st[1:, 4].max())[0])       # sin las migas del horizonte
    cuerpo &= ~np.isin(et, [i for i in range(1, len(st)) if st[i, 2] > 8 * st[i, 3] and st[i, 4] < .1 * st[1:, 4].max()])
    toca = np.unique(np.concatenate([et[:, :14].ravel(), et[:, -14:].ravel(), et[-14:].ravel(), et[:14].ravel()]))
    cuerpo &= ~np.isin(et, [i for i in toca if i and i != 1 + st[1:, 4].argmax()])        # ni los bordes del cuadro
    cuerpo[:, :14] = cuerpo[:, -14:] = cuerpo[-14:] = False
    lap0, lap1, lapm = (P[k] * (W, H) for k in ('lapiz0', 'lapiz1', 'lapizm'))
    d = lap1 - lap0
    t = ((u * W - lap0[0]) * d[0] + (v * H - lap0[1]) * d[1]) / (d @ d)
    r = np.abs((u * W - lap0[0]) * d[1] - (v * H - lap0[1]) * d[0]) / np.hypot(*d)
    lapiz = (t > -.04) & (t < 1.04) & (r < 9 * U)
    # contornos: donde cambia el objeto; pliegues: donde gira la superficie
    g = lambda x: np.hypot(cv2.Sobel(x, cv2.CV_32F, 1, 0), cv2.Sobel(x, cv2.CV_32F, 0, 1))
    canto = cv2.Canny((cv2.GaussianBlur(I, (0, 0), .8) * 255).astype(np.uint8), 30, 70, L2gradient=True) > 0
    Ns = cv2.GaussianBlur(np.where((a > .5)[..., None], N, 0), (0, 0), 1.9 * U)
    pl = cv2.Canny(((Ns * .5 + .5) * 255).astype(np.uint8), 11, 27, L2gradient=True) > 0
    fuera = cv2.dilate((canto | lapiz).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    pl_c = pl & cuerpo & ~fuera
    canto &= ~lapiz & cv2.dilate(cuerpo.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    _, ec, sc, _ = cv2.connectedComponentsWithStats(cv2.dilate(canto.astype(np.uint8), np.ones((7, 7), np.uint8)))
    man, cara, oj = P['manos'], P['cara'], P['ojo_d']
    for i in range(1, len(sc)):                                                 # motas sueltas, fuera; en la cara y las manos se respetan
        cx, cy = (sc[i, 0] + sc[i, 2] / 2) / W, (sc[i, 1] + sc[i, 3] / 2) / H
        if max(sc[i, 2], sc[i, 3]) < 62 * U and min(np.hypot((cx - q_[0]) * W / H, cy - q_[1]) for q_ in (man, cara)) > .13:
            canto[ec == i] = False
    Nn = cv2.GaussianBlur(N, (0, 0), 6 * U)
    pn = (cv2.Canny(((Nn * .5 + .5) * 255).astype(np.uint8), 7, 16, L2gradient=True) > 0) & nieve & (cv2.dilate(cuerpo.astype(np.uint8), np.ones((9, 9), np.uint8)) == 0)
    cerca = np.exp(-(((u - man[0]) * W / H / .24) ** 2 + ((v - man[1]) / .17) ** 2))
    R = []                                                                      # (recorrido, ancho0, ancho1, color, fase, seco)
    def mete(ls, w, k, fase, seco=.25, azar=.12):
        for p in ls:
            m = p[len(p) // 2]
            f = 1 + rng.normal(0, azar)
            c = TIZA * np.clip(k(m) * f, 0, 1.05) + np.array((10, 12, 24)) * (1 - min(1, k(m) * f))
            R.append((p, w * rng.uniform(.8, 1.25), w * rng.uniform(.45, .9), c, fase, seco))
    # la cara y el hueco también se leen por la luz, no solo por la forma
    lc = cv2.GaussianBlur(lum, (0, 0), 1.5 * U)
    cr = np.hypot((u - cara[0]) * W / H / .085, (v - cara[1]) / .085) < 1
    gorro = cv2.dilate(canto.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    fc = (cv2.Canny((np.clip(lc * 1.6, 0, 1) * 255).astype(np.uint8), 14, 34, L2gradient=True) > 0) & cr & cuerpo & ~gorro
    lh = cv2.GaussianBlur(lum, (0, 0), 5 * U)
    hu = (cv2.Canny((np.clip(lh, 0, 1) * 255).astype(np.uint8), 5, 11, L2gradient=True) > 0) & nieve & (cerca > .12) & (cv2.dilate(cuerpo.astype(np.uint8), np.ones((11, 11), np.uint8)) == 0)
    # primero se tantea la postura con líneas largas y flojas; después, la línea buena
    tant = [p for p in parte(lineas(cv2.Canny((cv2.GaussianBlur(cuerpo.astype(F32), (0, 0), 9 * U) * 255).astype(np.uint8), 20, 60) > 0, 40), 260, rng)]
    mete([p + rng.normal(0, 3.0, 2) for p in tant], 2.6 * U, lambda m: .20, 1, .7)
    mete(parte(lineas(canto, 9), 105, rng), 2.7 * U, lambda m: .96, 2, .20)
    mete(parte(lineas(canto, 26), 150, rng), 1.8 * U, lambda m: .62, 2, .5)
    mete(parte(lineas(pl_c, 11), 70, rng), 1.9 * U, lambda m: .40 + .34 * float(lum[min(H - 1, int(m[1])), min(W - 1, int(m[0]))]), 3, .4)
    mete(parte(lineas(pn, 34), 120, rng), 1.9 * U, lambda m: .16 + .55 * float(cerca[min(H - 1, max(0, int(m[1]))), min(W - 1, max(0, int(m[0])))]), 3, .6)
    mete(parte(lineas(fc, 6), 40, rng), 1.7 * U, lambda m: .80, 3, .25)
    mete(parte(lineas(hu, 22), 90, rng), 2.3 * U, lambda m: .30 + .55 * float(cerca[min(H - 1, max(0, int(m[1]))), min(W - 1, max(0, int(m[0])))]), 3, .4)
    # el rayado: en lo oscuro se dibuja la luz. Rayas paralelas, como las de una mano que no cambia de postura; la forma las curva un poco al pasar
    Nh = cv2.GaussianBlur(N, (0, 0), 9 * U)
    lb = cv2.GaussianBlur(lum, (0, 0), 3 * U)
    lb = np.where(cuerpo, np.clip((lb - np.percentile(lb[cuerpo], 4)) / (np.percentile(lb[cuerpo], 97) - np.percentile(lb[cuerpo], 4)), 0, 1), lb)
    no_ = cv2.dilate(canto.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    yy, xx = np.mgrid[0:H, 0:W].astype(F32)

    def raya(masc, grados, sep, umbral, w, k, fase, largo=(34, 96), comba=26, corre=0.0, prob=None):
        """isolíneas de una función casi lineal: no se cruzan nunca y van a distancia constante"""
        an = np.radians(grados)
        f = (-np.sin(an) * xx + np.cos(an) * yy + comba * U * (Nh[..., 0] * np.cos(an) + Nh[..., 2] * np.sin(an)) + 1.6 * U * np.sin(xx / 37 + yy / 53)) / (sep * U) + corre
        g_ = contour_generator(z=f, line_type='Separate')
        vale = masc & ~no_
        for n_ in range(int(np.floor(f[masc].min())), int(np.ceil(f[masc].max())) + 1):
            for l in g_.lines(n_):
                if len(l) < 12:
                    continue
                p = l[::2]
                ix, iy = np.clip(p[:, 0].astype(int), 0, W - 1), np.clip(p[:, 1].astype(int), 0, H - 1)
                ok = vale[iy, ix] & (lb[iy, ix] > umbral + .05 * np.sin(n_ * 2.4 + p[:, 0] / 90))
                i = 0
                while i < len(p):
                    if not ok[i]:
                        i += 1
                        continue
                    j, tope = i, rng.uniform(*largo) * U
                    d_ = 0.0
                    while j + 1 < len(p) and ok[j + 1] and d_ < tope:
                        d_ += np.hypot(*(p[j + 1] - p[j]))
                        j += 1
                    if d_ > 7 * U:
                        q_ = p[i:j + 1][::max(1, (j - i) // 8)]
                        c_ = iy[(i + j) // 2], ix[(i + j) // 2]
                        if prob is not None and rng.random() > prob[c_]:
                            i = j + 1
                            continue
                        m_ = float(lb[c_])
                        R.append((q_ + rng.normal(0, .5, 2), w * U * rng.uniform(.85, 1.2), w * U * .45, TIZA * min(1.0, k * (.35 + .85 * m_)) * rng.uniform(.86, 1.1) + np.array((8, 10, 20)), fase, .42))
                    i = j + 1 + (int(rng.uniform(1, 4)) if d_ >= tope else 1)
    m = cv2.erode((cuerpo & ~lapiz).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    # cada cosa con su dirección: cambia de tejido, cambia la mano
    for ks_ in np.unique(clave[m]):
        o = m & (clave == ks_)
        o = cv2.morphologyEx(o.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
        if o.sum() < 260 * U * U:
            continue
        a_, b_ = np.percentile(lb[o], (6, 96))                                    # cada tejido se lee entero, sea claro u oscuro
        lb[o] = np.clip(.45 * lb[o] + .55 * (lb[o] - a_) / max(b_ - a_, .05), 0, 1)
        gr_ = -54 + 34 * np.sin(1.7 * float(ks_ % 97))
        raya(o, gr_, 6.0, .16, 1.55, .66, 4)
        raya(o, gr_, 6.0, .42, 1.55, .90, 4, corre=.5)
        raya(o, gr_, 3.0, .68, 1.6, 1.12, 4, corre=.25, largo=(22, 60))
    ns = nieve & ~lapiz
    ns[:, :14] = ns[:, -14:] = ns[-14:] = False
    ru = Ctx(W, H, 7).fbm(5, 4)
    ce_ = np.clip(cerca * 1.25 + .5 * (ru - .5), 0, 1)
    lb = np.where(nieve, lb * (.25 + 1.0 * ce_), lb)
    raya(ns & (cerca > .02), -14, 9.0, .20, 1.5, .85, 4, largo=(30, 120), comba=70, prob=np.clip(ce_ * 2.2 - .05, 0, 1))
    raya(ns & (cerca > .10), -14, 9.0, .50, 1.5, .95, 4, largo=(24, 80), comba=70, corre=.5, prob=np.clip(ce_ * 2.0 - .55, 0, 1))
    # el lápiz: lo único con color. Se marca con ganas, varias pasadas
    e, no = d / np.hypot(*d), np.array((-d[1], d[0])) / np.hypot(*d)
    lar = np.hypot(*d)
    for t0, t1, col in ((0, .47, AZUL), (.47, .89, ROJO)):
        for j in range(9):
            o = no * rng.normal(0, 1.5) * U
            p = np.stack([lap0 + e * lar * (t0 + (t1 - t0) * s) + o + rng.normal(0, .35, 2) for s in np.linspace(0, 1, 8)])
            R.append((p if j % 2 else p[::-1], 3.7 * U, 3.0 * U, col * rng.uniform(.86, 1.16) + rng.normal(0, 5, 3), 6, .12))
    p = np.stack([lap0 + e * lar * s for s in (.885, .94, .985)])
    R.append((p, 5.0 * U, 1.6 * U, np.array((214, 170, 116), F32), 6, .1))
    R.append((np.stack([lap0 + e * lar * s for s in (.965, .985, 1.005)]), 2.4 * U, 1.2 * U, ROJO, 6, 0))
    # ---- orden: la mano va de la cabeza a la espalda, las piernas, los brazos y acaba donde está el hueco
    f = np.array([r_[4] for r_ in R])
    c = np.stack([r_[0].mean(0) for r_ in R]) / (W, H)
    cam = L.camino([tuple(cara), (cara[0] - .10, cara[1] + .02), (cara[0] - .20, cara[1] + .20), (cara[0] - .30, cara[1] + .55), (cara[0] - .12, cara[1] + .50), (cara[0] - .06, cara[1] + .25), (man[0] - .04, man[1] - .15), tuple(man), (man[0] + .2, man[1]), (man[0] - .3, man[1] + .2)], .02, .0)
    k = cam(c[:, 0], c[:, 1], None, rng)
    k[f == 6] = np.arange((f == 6).sum()) / 1e3
    i = np.lexsort((k, f))
    reg = Registro()
    R = [R[j] for j in i]
    for fase in np.unique(f):
        B = [r_ for r_ in R if r_[4] == fase]
        reg.anade(np.concatenate([b[0] for b in B]), [len(b[0]) for b in B], [b[1] for b in B], [b[2] for b in B], np.clip([b[3] for b in B], 0, 255), np.clip([b[3] for b in B], 0, 255), PINCEL, fase,
                  rng.integers(0, 2 ** 31, len(B)).astype(np.uint32), np.array([b[5] for b in B], F32))
        log(f'  fase {fase}: {len(B)} trazos')
    ctx = Ctx(W, H, 1953)
    regi = np.full((H, W), 5, np.uint8)
    prot = np.full((H, W), .55, F32)
    fino = 2
    gr = lambda x: np.repeat(np.repeat(x, fino, 0), fino, 1)
    ac = Acabado(Ctx(W * fino, H * fino, 1954), gr(regi), protege=gr(prot), **dict(L.NEGRO, k_tiza=.22, k_hueco=.5)).reducido(fino)
    base = np.ones((H, W, 3), F32) * np.array((9, 10, 19), F32) * (.8 + .4 * ctx.fbm(3.0, 4))[..., None]
    G = reg.junta()
    Cv = gr(np.clip(base, 0, 255)).astype(F32)
    dibuja(Cv, G, 0, len(G['cnt']), ac.diente, SS, U)
    np.savez(os.path.join(CACHE, 'lapiz.npz'), W=W, H=H, SS=SS, U=U, base=base.astype(np.float16), **G)
    pickle.dump(capas(ac), open(os.path.join(CACHE, 'lapiz.acabado'), 'wb'), protocol=4)
    return ac.aplica(L.reduce_lanczos(Cv, W, H)).astype(np.uint8)


if __name__ == '__main__':
    from PIL import Image
    Image.fromarray(dibuja_tenzing()).save(sys.argv[1])
