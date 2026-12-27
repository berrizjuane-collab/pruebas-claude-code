"""pinta_helada.py — lo que hay entre nosotros y el monte en la escena 6: la mesa con las siete copas y la escarcha del cristal.

    python pinta_helada.py copas          cache/v_siete.npz (con sol) y v_siete0.npz (sin él); en cada trazo, el sitio de la mesa al que pertenece
    python pinta_helada.py escarcha       cache/escarcha.npz: helechos de hielo que crecen desde los bordes, cada trazo con su hora

La escarcha no es un dibujo: crece. Cada punta avanza, echa ramas a los lados y se para cuando topa con otra, como la de verdad.
"""
import heapq
import sys

import cv2
import numpy as np

import fondos as FO
import migra as MG
import motor as MO
import mueve as MV
from base import F32, Ctx, blur, lum, mix, smooth

c_ = lambda *a: np.array(a, F32)
F7, CY7, OJO7 = 28.54 / 36 * 1920, 540 - .078 * 1920, (0.0, .34, 1.27)                 # la cámara de personas/siete.py
FILA = [((k - 3) * .131 + dx, .262 + dz) for k, (dx, dz) in enumerate([(.004, .012), (-.006, -.020), (.008, .016), (0, -.008), (-.009, .022), (.005, -.014), (.002, .010)])]
SX = .50 / .80                                                                       # la sombra avanza de lado a lado: en la mesa, su filo va en la dirección de la luz


def sitio7(px, py, I):
    """a qué altura del paso de la sombra (metros, de izquierda a derecha) queda cada píxel"""
    z = np.where(py > CY7 + 20, OJO7[2] - OJO7[1] * F7 / np.maximum(py - CY7, 20), 0.0)
    z = np.clip(z, 0, 1.2)
    x = (px - 960) * (OJO7[2] - z) / F7
    s = x - SX * z
    for k, (gx, gz) in enumerate(FILA):
        m = (I >= 30 + 2 * k) & (I <= 31 + 2 * k)
        xg = (px - 960) * (OJO7[2] - gz) / F7
        s = np.where(m, xg - SX * gz, s)
    s = np.where((I == 11) | (I == 12), (px - 960) * OJO7[2] / F7, s)
    return s


def copas():
    from pinta_lodge import objeto
    for n, luz, exp, se in (('siete', 'sol', 1.30, 51), ('siete0', 'umbra', 1.25, 57)):
        T, I, Z = objeto(f'{MO.SALIDA}si_{luz}.exr', exp)
        H, W = I.shape
        gl = (I >= 30)
        if luz == 'sol':                                                             # el sol se queda en el brandy
            R_, G_, B_ = T[..., 0], T[..., 1], T[..., 2]
            am = gl * smooth(.42, .72, (R_ - B_) / np.maximum(R_, 1)) * smooth(30, 70, R_)
            am = blur(am.astype(F32), 1.2)[..., None]
            oro = c_(255, 176, 62) * (.42 + .95 * smooth(30, 170, lum(T)))[..., None]
            T = mix(T, np.minimum(T * (1.75, 1.60, 1.2) + (22, 10, 0), oro + 40), am * .85)
            me = np.isin(I, (11, 12, 13))[..., None]                                     # el resplandor de la mesa: miel, no papel
            l = lum(T)[..., None]
            q = np.where(l > 118, 118 + (l - 118) * .46, l) / np.maximum(l, 1)
            T = np.where(me, T * q * (1 + smooth(100, 190, l) * (c_(1.10, .97, .70) - 1)), T)
        T = np.clip(T, 0, 252)
        fuera = I == 20
        y, x = np.mgrid[0:H, 0:W].astype(F32)
        ru = np.where(I == 13, .015 * np.sin(x / 300), np.where((I == 11) & (np.abs(x - 960) > 880), np.pi / 2, np.where(gl, np.nan, 0.0))).astype(F32)
        foco = cv2.dilate(gl.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
        fondo = MV.Vista('ocaso').pinta(np.repeat(np.repeat(FO.lienzo(W, H, (34, 28, 34)), 2, 0), 2, 1).astype(F32), .80, 1200, 675)
        k = dict(firme=np.where(I == 13, 1.5, 1.0).astype(F32))
        R0, C = FO.pinta(T, np.full((H, W), 3, np.uint8), ru, se, base=fondo, solo=~fuera & ~gl, punta=((2.3, 32, 9),), **k)
        R1, C = FO.pinta(T, np.full((H, W), 2, np.uint8), ru, se + 1, base=C, solo=gl, foco=foco & gl, mano=[(9.0, 46, 16), (5.0, 40, 14), (3.0, 30, 14)], punta=((2.0, 26, 10), (1.4, 20, 10)), **k)
        # el vidrio no se sale de su sitio
        g3 = cv2.dilate(gl.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        P = MG.estira(R1, 5)
        d = g3[np.clip(P[..., 1].astype(int), 0, H - 1), np.clip(P[..., 0].astype(int), 0, W - 1)].all(1)
        R = MO.junta(R0, MO.toma(R1, d))
        q = MO.centro(R)
        i, j = np.clip(q[:, 1].astype(int), 0, H - 1), np.clip(q[:, 0].astype(int), 0, W - 1)
        J = np.where(fuera, 0, I)
        R['s'] = sitio7(q[:, 0], q[:, 1], J[i, j]).astype(F32)
        R['que'] = J[i, j].astype(np.int16)
        zz = np.where(q[:, 1] > CY7 + 20, OJO7[2] - OJO7[1] * F7 / np.maximum(q[:, 1] - CY7, 20), 0.0)
        for k, (gx, gz) in enumerate(FILA):
            zz = np.where((R['que'] >= 30 + 2 * k) & (R['que'] <= 31 + 2 * k), gz, zz)
        R['z'] = np.where((R['que'] == 11) | (R['que'] == 12), .028, np.clip(zz, 0, 1.0)).astype(F32)
        FO.guarda(n, R, C)
        np.save(f'{MO.CACHE}T_{n}.npy', T.astype(np.uint8))
        print(n, len(R['cnt']), flush=True)
    np.save(MO.CACHE + 'siete_i.npy', I)


# ---------------------------------------------------------------- la escarcha
X0, Y0, AN, AL = -960, -700, 3840, 2400                                               # de sobra: la cámara llega de más lejos
G = 4                                                                                # la rejilla de lo ocupado


def escarcha(seed=8):
    r = np.random.default_rng(seed)
    oc = np.full((AL // G + 2, AN // G + 2), -1, np.int32)
    cola, L, k = [], [], 0

    def nace(t, x, y, a, cu, niv, largo, padre):
        nonlocal k
        L.append(dict(p=[(x, y)], t=[t], niv=niv, padre=padre))
        heapq.heappush(cola, (t, k, x, y, a, cu, niv, largo, 0.0))
        k += 1
    # los tallos: salen del marco, más de abajo y de las esquinas; y unos pocos, de en medio
    for i in range(44):
        l = r.choice(4, p=(.40, .22, .22, .16))
        u = r.random()
        x, y, a = ((X0 + 60 + u * (AN - 120), Y0 + AL - 8, -np.pi / 2), (X0 + 8, Y0 + 60 + u * (AL - 120), 0), (X0 + AN - 8, Y0 + 60 + u * (AL - 120), np.pi), (X0 + 60 + u * (AN - 120), Y0 + 8, np.pi / 2))[l]
        nace(.22 * r.random() + (.10 if l == 3 else 0), x, y, a + r.normal(0, .35), r.normal(0, .0020), 0, r.uniform(800, 1700), -1)
    for i in range(38):
        x, y, a = X0 + r.uniform(.08, .92) * AN, Y0 + r.uniform(.10, .9) * AL, r.uniform(0, 6.28)
        t0 = .22 + .34 * r.random()
        for j in range(r.integers(1, 4)):
            nace(t0 + .06 * j, x, y, a + j * 2.09 + r.normal(0, .35), r.normal(0, .0032), 0, r.uniform(300, 760), -1)
    PASO = 7.0
    vel = (2900.0, 1050.0, 450.0)                                                       # píxeles por unidad de tiempo
    cada = (19.0, 9.5, 1e9)
    lado = {}
    while cola:
        t, i, x, y, a, cu, niv, falta, hecho = heapq.heappop(cola)
        if falta <= 0:
            continue
        x1, y1 = x + PASO * np.cos(a), y + PASO * np.sin(a)
        gx, gy = int((x1 - X0) / G), int((y1 - Y0) / G)
        if not (0 <= gx < oc.shape[1] and 0 <= gy < oc.shape[0]):
            continue
        q = oc[gy, gx]
        if q >= 0 and q != i and not (q == L[i]['padre'] and hecho < 14) and not (niv == 0 and L[q]['niv'] == 2):
            continue
        oc[gy, gx] = i
        mx, my = int((.5 * (x + x1) - X0) / G), int((.5 * (y + y1) - Y0) / G)
        oc[my, mx] = i
        t1 = t + PASO / (vel[niv] * (1.0 if niv else 1 + .5 * np.sin(hecho / 90 + i)))
        L[i]['p'].append((x1, y1)); L[i]['t'].append(t1)
        h1 = hecho + PASO
        a1 = a + cu * PASO + r.normal(0, .016 if niv < 2 else .07)
        cu += r.normal(0, .00016 if niv == 0 else .0003)
        if niv < 2 and h1 % cada[niv] < PASO:
            for s in (-1, 1):
                if niv == 0:
                    la = min(falta * r.uniform(.22, .50), 330) * (.55 + .45 * min(h1 / 120, 1))
                    an = r.uniform(.68, .98)
                    nace(t1 + .012 * r.random(), x1, y1, a1 + s * an, -s * r.uniform(.0004, .0052), 1, la, i)
                elif r.random() < .86:
                    nace(t1 + .015 * r.random(), x1, y1, a1 + s * r.uniform(.45, 1.15), 0, 2, min(falta * .5, r.uniform(9, 50)), i)
        heapq.heappush(cola, (t1, i, x1, y1, a1, cu, niv, falta - PASO, h1))
    # a pinceladas
    P, w, n, h = [], [], [], []
    for l in L:
        p, t = np.array(l['p']), np.array(l['t'])
        if len(p) < 2:
            continue
        m = (7, 5, 7)[l['niv']]
        for a in range(0, len(p) - 1, m - 1):
            q, tt = p[a:a + m], t[a:a + m]
            if len(q) < 2:
                continue
            e = np.linspace(0, len(q) - 1, 4)
            P.append(np.stack([np.interp(e, np.arange(len(q)), q[:, 0]), np.interp(e, np.arange(len(q)), q[:, 1])], 1))
            fin = 1 - .55 * a / max(len(p), 8)
            w.append((5.6, 3.5, 2.5)[l['niv']] * fin * r.uniform(.8, 1.25)); n.append(3 + l['niv']); h.append(tt[-1])
    P, w, n, h = np.array(P, F32), np.array(w, F32), np.array(n, np.uint8), np.array(h, F32)
    print('hielo', len(w), [(n == i).sum() for i in (3, 4, 5)], 'hora', np.percentile(h, (5, 50, 95, 100)).round(2))
    # la dirección y la hora de cada sitio, para lo que hay debajo
    e = 8
    gt = np.zeros((AL // e + 1, AN // e + 1, 5), F32)
    c = P.mean(1)
    d = P[:, -1] - P[:, 0]
    a2 = 2 * np.arctan2(d[:, 1], d[:, 0])
    i, j = np.clip(((c[:, 1] - Y0) / e).astype(int), 0, gt.shape[0] - 1), np.clip(((c[:, 0] - X0) / e).astype(int), 0, gt.shape[1] - 1)
    pe = np.where(n == 5, .5, 1.0)
    np.add.at(gt, (i, j), np.stack([np.cos(a2) * pe, np.sin(a2) * pe, h, np.ones(len(h)), 0 * h], 1).astype(F32))
    gt = blur(gt, 3.2)
    ho = gt[..., 2] / np.maximum(gt[..., 3], 1e-4)
    ho = np.where(gt[..., 3] > 1e-3, ho, h.max())
    ru = .5 * np.arctan2(gt[..., 1], gt[..., 0])
    g = Ctx(gt.shape[1], gt.shape[0], 3)
    man = g.fbm(3.2, 4)                                                                    # más gruesa aquí, más fina allá
    cap = [(P, w, n, h)]
    out = []
    for niv, an, la, paso, se in ((0, 46, 120, 34, 2.4), (1, 21, 70, 19, 1.5), (2, 10, 42, 13, 1.1)):
        x, y = np.meshgrid(np.arange(X0, X0 + AN, paso), np.arange(Y0, Y0 + AL, paso))
        x, y = x.ravel() + r.uniform(-.6, .6, x.size) * paso, y.ravel() + r.uniform(-.6, .6, y.size) * paso
        i, j = np.clip(((y - Y0) / e).astype(int), 0, gt.shape[0] - 1), np.clip(((x - X0) / e).astype(int), 0, gt.shape[1] - 1)
        a = ru[i, j] + r.normal(0, .28, len(x))
        l = la * r.uniform(.6, 1.25, len(x))
        s = np.linspace(-.5, .5, 4)[None]
        cu = r.normal(0, .25, len(x))[:, None]
        q = np.stack([x[:, None] + l[:, None] * s * np.cos(a[:, None] + cu * s), y[:, None] + l[:, None] * s * np.sin(a[:, None] + cu * s)], -1)
        m = np.ones(len(x), bool) if niv < 2 else r.random(len(x)) < .72
        out.append((q[m].astype(F32), (an * r.uniform(.75, 1.25, len(x)))[m].astype(F32), np.full(m.sum(), niv, np.uint8), (ho[i, j] + (.02, .05, .08)[niv] + .05 * r.random(len(x)))[m].astype(F32)))
    P, w, n, h = [np.concatenate(q) for q in zip(*out, *cap)]
    c = P.mean(1)
    i, j = np.clip(((c[:, 1] - Y0) / e).astype(int), 0, gt.shape[0] - 1), np.clip(((c[:, 0] - X0) / e).astype(int), 0, gt.shape[1] - 1)
    k = man[i, j]
    pal = np.array([(66, 80, 128), (96, 112, 158), (126, 142, 184), (204, 214, 234), (172, 186, 217), (188, 200, 226)], F32)[n]
    col = pal * (.70 + .62 * k)[:, None] * (1 + r.normal(0, .055, (len(n), 1))) + r.normal(0, 4.0, (len(n), 3))
    d = P[:, -1] - P[:, 0]                                                                # la luna, arriba a la izquierda: cada cresta tiene su lado claro
    d /= np.hypot(*d.T)[:, None] + 1e-6
    re = np.abs(d @ np.array((.80, -.60)))
    col = col * np.where(n >= 3, 1.12 - .46 * re, 1.06 - .16 * re)[:, None]
    o = np.argsort(n, kind='stable')
    seco = np.array((.62, .72, .74, .46, .42, .36), F32)[n]
    d = dict(P=P, w=w, n=n, h=h / np.percentile(h, 98), c=np.clip(col, 0, 250).astype(F32), seco=seco, sem=r.integers(0, 2 ** 31, len(n)).astype(np.uint32))
    d = {q: v[o] for q, v in d.items()}
    np.savez(MO.CACHE + 'escarcha.npz', **d)
    print('escarcha', len(n), 'trazos')
    return d


def registro(d, q=slice(None)):
    P = d['P'][q]
    n = len(P)
    return dict(P=P.reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * 4, cnt=np.full(n, 4, np.int32), w0=d['w'][q], w1=d['w'][q], c0=d['c'][q], c1=d['c'][q], tipo=np.zeros(n, np.uint8), fase=d['n'][q] + 1, sem=d['sem'][q], seco=d['seco'][q],
                masc=np.zeros(n, np.int8))


if __name__ == '__main__':
    if sys.argv[1] == 'copas':
        copas()
    else:
        d = escarcha()
        from capas import da
        C = np.repeat(np.repeat(FO.lienzo(MO.W, MO.H, (28, 32, 58)), MO.SS, 0), MO.SS, 1).astype(F32)
        o = []
        for u in (.35, .62, 1.2):
            D = C.copy()
            R = registro(d, d['h'] < u)
            R['c0'] = R['c1'] = (R['c0'] * (.52, .56, .66)).astype(F32)
            da(D, R)
            o.append(cv2.resize(np.clip(MO.acaba(MO.reduce2(D)), 0, 255).astype(np.uint8), (960, 540), interpolation=cv2.INTER_AREA) if u < 1 else np.clip(MO.acaba(MO.reduce2(D)), 0, 255).astype(np.uint8))
        cv2.imwrite(MO.SALIDA + 'b_escarcha.jpg', np.vstack([np.hstack(o[:2]), o[2]])[..., ::-1], [1, 90])
