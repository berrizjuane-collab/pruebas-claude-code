"""pinta_vuelo.py — los suelos de la escena 4, vistos desde arriba y pintados con la misma fibra que la mesa: el glaciar donde aterriza el «Yeti»
(cada trazo guarda dos colores, el de la madera y el de la nieve) y el collado donde se estrella.

    python pinta_vuelo.py glaciar [boceto]     cache/v_glaciar.npz + T_glaciar.npy + c_madera.npy
    python pinta_vuelo.py paso [boceto]        cache/v_paso.npz + T_paso.npy
    python pinta_vuelo.py calcos               salida/vo_*_t.npz: las pinceladas de la mosca y del avión

Un píxel del suelo es 1/12 de píxel de la mesa. El origen es donde se posa la mosca. 26,5 píxeles = 1 m del glaciar (el avión mide 10,2 m).
El terreno de cerca es inventado: ningún modelo del relieve llega a este detalle.
"""
import sys

import cv2
import numpy as np

import fondos as FO
import madera as MD
import motor as MO
import piel as PI
from base import F32, Ctx, blur, lum, mix, smooth

Z12 = 12.0
MANO = [(60, 104, None), (32, 88, 17), (16.5, 72, 15.5), (9.2, 60, 15.5), (5.2, 46, 19)]              # se ve desde lejos: brocha más gorda
PXS = MD.PXM * Z12
GL = dict(x0=-1500, y0=-1190, W=3900, H=2200)
PS = dict(x0=1750, y0=-1190, W=3300, H=2200)
c_ = lambda *a: np.array(a, F32)
SOL = np.array((-.66, -.52, .54)); SOL = SOL / np.linalg.norm(SOL)                    # de dónde viene la luz (x, y abajo, alto)
NIEVE, SOMBRA, HIELO = c_(240, 232, 216), c_(96, 113, 148), c_(52, 82, 118)


def luz(h, k=1.0):
    """h en píxeles de suelo → sombreado 0–1"""
    gy, gx = np.gradient(h)
    n = np.stack([-gx * k, -gy * k, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return np.clip((n * SOL).sum(-1), 0, 1).astype(F32)


def arroja(h, paso=6, n=46):
    """la sombra que echa el relieve"""
    d = -SOL[:2] / np.hypot(*SOL[:2])
    ta = SOL[2] / np.hypot(*SOL[:2])
    s = np.full(h.shape, -1e9, F32)
    for i in range(1, n):
        M = np.array([[1, 0, d[0] * paso * i], [0, 1, d[1] * paso * i]], np.float64)
        s = np.maximum(s, cv2.warpAffine(h.astype(F32), M, h.shape[::-1], borderMode=cv2.BORDER_REPLICATE) - ta * paso * i)
    return smooth(-1.5, 3.0, s - h).astype(F32)


_G = {}


def ruido(u, v, seed, octv=4, k=.5):
    """ruido suave en coordenadas cualesquiera (una celda = 1): sirve para alargarlo a lo largo de la corriente"""
    if seed not in _G:
        _G[seed] = np.random.default_rng(seed).random((256, 256)).astype(F32)
    s, a, n = 0.0, 1.0, 0.0
    for i in range(octv):
        q = np.pad(_G[seed], 2, mode='wrap')
        s = s + a * cv2.remap(q, ((u * 2 ** i + 37.3 * i) % 256 + 1.5).astype(F32), ((v * 2 ** i + 11.7 * i) % 256 + 1.5).astype(F32), cv2.INTER_CUBIC)
        n += a
        a *= k
    return (s / n).astype(F32)


def sastrugi(u, v, seed):
    """los lomos que talla el viento: largos, rotos, de filo hacia un lado"""
    a = ruido(u / 330, v / 46, seed, 3)
    b = ruido(u / 120, v / 17, seed + 1, 3)
    m = smooth(.42, .66, ruido(u / 620, v / 260, seed + 2, 3))
    pico = lambda q: np.clip(1 - np.abs(2 * q - 1), 0, 1)
    return pico(a) ** 1.6 * 13 * (.35 + .65 * m) + pico(b) ** 2 * 5.0 * m


def madera_cerca(x0, y0, W, H):
    X, Y = np.meshgrid((np.arange(W) + .5 + x0) / PXS, (np.arange(H) + .5 + y0) / PXS)
    C, gri, s = MD.veta(X, Y, cerca=True)
    ru = MD.rumbo(X, Y).astype(F32)
    T = PI.revela.tono(C.astype(F32) * 1.0)
    # la luz de la mesa entera, para que al acercarse no cambie el color
    Tm = np.load(MO.CACHE + 'T_mesa.npy')
    a = Tm[500:580, 1180:1320].reshape(-1, 3).mean(0)
    q = T[-y0 - 480:-y0 + 480, -x0 - 840:-x0 + 840].reshape(-1, 3).mean(0) if x0 < -840 else T.reshape(-1, 3).mean(0)
    return np.clip(T * (a / q), 0, 255).astype(F32), gri.astype(F32), s, ru, X, Y


def glaciar(k=1.0):
    W, H, x0, y0 = GL['W'], GL['H'], GL['x0'], GL['y0']
    Tw, gri, s, ru, X, Y = madera_cerca(x0, y0, W, H)
    g = Ctx(W, H, 71)
    q = s + 0
    ani = .5 + .5 * np.sin(2 * np.pi * (q / .0058 + .55 * MD._ruido(X * .25, q, 60, 3)))
    # relieve: lomos a lo largo de la corriente, ondas de viento, grietas y la isla de roca
    U_, V_ = X * PXS, q * PXS
    h = 210 * (ruido(U_ / 1500, V_ / 620, 5, 3) - .5) + 52 * (ruido(U_ / 520, V_ / 190, 6, 3) - .5) + 7 * ani + sastrugi(U_, V_, 21) + 2.0 * (g.fbm(60, 3) - .5)
    a, b, r = MD.NUDOS[0]
    d = np.hypot((X - a) * .72, Y - b) / r
    an = np.arctan2(Y - b, X - a)
    d = d * (1 + .16 * np.sin(3 * an + 1) + .10 * np.sin(5 * an) + .10 * (g.fbm(26, 4) - .5) * 4)
    roca = smooth(1.12, .92, d)
    h = h + 74 * np.clip(1.25 - d, 0, 1.25) ** 1.15 * (1 + .55 * (g.fbm(40, 5) - .5)) - 13 * np.exp(-((d - 1.42) / .20) ** 2)
    gr = smooth(.30, .75, gri) * (d > 1.35)
    h = h - 30 * blur(gr, 1.2)
    L = luz(h, 1.15)
    so = arroja(h)
    v = np.clip((L - .30) / .46, 0, 1) * (1 - .92 * so)
    v = np.clip(v + .10 * (g.fbm(7, 3) - .5), 0, 1)[..., None]
    T = SOMBRA + (NIEVE - SOMBRA) * v ** .85
    T = T * (1 - .10 * smooth(.62, .95, ani)[..., None] * smooth(.45, .62, g.fbm(9, 3))[..., None])                     # polvo de roca en las bandas viejas
    T = mix(T, c_(120, 150, 186), (.30 * smooth(.50, .72, g.fbm(6, 4)) * (1 - v[..., 0]))[..., None])
    T = mix(T, HIELO * (.55 + .5 * g.fbm(60, 2))[..., None], gr[..., None] * .95)
    borde = np.clip(blur(gr, 5) * 2.2, 0, 1) * (gr < .2) * (np.roll(blur(gr, 3), (-5, -4), (0, 1)) > .06)
    T = mix(T, c_(252, 246, 232), borde[..., None] * .7)
    es = g.fbm(70, 5)
    Rk = (c_(70, 58, 54) + c_(62, 46, 34) * es[..., None]) * (.42 + 1.05 * np.clip((L - .15) / .55, 0, 1) * (1 - .8 * so))[..., None]
    T = mix(T, Rk, (roca * smooth(.30, .42, es + .35 * (1 - L)))[..., None])
    reg = np.where(roca > .5, 3, 2).astype(np.uint8)
    return np.clip(T, 0, 255).astype(F32), Tw, reg, ru, gr, roca


def paso():
    """una silla de nieve entre dos espolones de roca; a la izquierda, la arista que la separa del glaciar"""
    W, H, x0, y0 = PS['W'], PS['H'], PS['x0'], PS['y0']
    g = Ctx(W, H, 83)
    x, y = np.meshgrid(np.arange(W, dtype=F32) + x0, np.arange(H, dtype=F32) + y0)
    # la arista: una línea quebrada, de arriba abajo
    ar = 2420 + 90 * np.sin(y / 260 + 1) + 46 * np.sin(y / 97) + 190 * (g.fbm(5, 4) - .5)
    da = np.abs(x - ar)
    espA = smooth(-420, -860, y + 150 * (g.fbm(4, 4) - .5) + 60 * np.sin(x / 210))                 # el espolón de arriba
    espB = smooth(470, 850, y + 180 * (g.fbm(5, 4) - .5) + 50 * np.sin(x / 170 + 2))              # y el de abajo
    f = .72 * (1 - np.abs(2 * g.fbm(6, 5) - 1)) + .28 * g.fbm(22, 4)
    h = 230 * np.exp(-(da / 210) ** 1.25) * (.75 + .5 * f) + 230 * espA * (.55 + .9 * f) + 190 * espB * (.55 + .9 * f) + 120 * (g.fbm(3, 3) - .5) + sastrugi(x * .94 + y * .34, y * .94 - x * .34 + 60 * (g.fbm(4, 3) - .5), 41) * (1 - np.clip(espA + espB, 0, 1)) + 2.0 * (g.fbm(70, 3) - .5)
    L = luz(h, .95)
    so = arroja(h, 7, 60)
    gy, gx = np.gradient(blur(h, 2.0))
    pe = np.hypot(gx, gy)
    es = g.fbm(60, 5)
    roca = np.clip(smooth(.85, 1.35, pe + .9 * (es - .5)) * smooth(.05, .35, espA + espB + np.exp(-(da / 200) ** 2)), 0, 1)
    v = np.clip((L - .30) / .46, 0, 1) * (1 - .92 * so)
    v = np.clip(v + .10 * (g.fbm(7, 3) - .5), 0, 1)[..., None]
    T = SOMBRA + (NIEVE - SOMBRA) * v ** .85
    Rk = (c_(74, 60, 54) + c_(66, 46, 32) * es[..., None]) * (.40 + 1.10 * np.clip((L - .15) / .55, 0, 1) * (1 - .8 * so))[..., None]
    T = mix(T, Rk, roca[..., None])
    ru = np.where(roca > .5, np.arctan2(gy, gx), np.arctan2(gx, -gy)).astype(F32)
    ru = np.where((roca < .5) & (pe < .10), .30 + .5 * (g.fbm(3, 2) - .5), ru).astype(F32)
    return np.clip(T, 0, 255).astype(F32), np.where(roca > .5, 3, 2).astype(np.uint8), ru, roca


def calco(n):
    """de una toma a plomo, sus pinceladas en unidades del cuerpo (1 = largo de la mosca = 10,2 m del avión), con el origen en el centro"""
    T, m, I, Z = PI.objetivo(f'{MO.SALIDA}vo_{n}.exr', 1.0, sat=1.08)
    m = m & (I != 20)
    tr, C = PI.pinta(T, m, 3, esc=.86, punta=[(2.6, 32, 7.0, .10), (1.7, 26, 5.6, .06)])
    R = MO.junta(*[MO.toma(r, np.arange(len(r['cnt']))) for r in tr])
    P = np.asarray(MO.centro(R))
    i, j = np.clip(P[:, 1].astype(int), 0, T.shape[0] - 1), np.clip(P[:, 0].astype(int), 0, T.shape[1] - 1)
    k = 560.0
    np.savez(f'{MO.CACHE}vo_{n}.npz', **dict(R, P=((R['P'] - c_(T.shape[1] / 2, T.shape[0] / 2)) / k).astype(F32), w0=R['w0'] / k, w1=R['w1'] / k, pieza=cv2.dilate(I.astype(np.uint8), np.ones((3, 3), np.uint8))[i, j]))
    print(n, len(R['cnt']), flush=True)


def sombras():
    """la sombra de un hombre que anda, de perfil al sol: sale de los cuerpos de la cordada. Unidad: el metro; los pies en el origen, la sombra hacia +x"""
    import json
    import raster as RA
    o = {}
    n = 0
    for q, k in (('ernst', 0), ('albin', 2), ('nima', 4), ('peter', 1), ('nawang', 3), ('ernst', 3)):
        d = np.load(f'{MO.SALIDA}s6_{q}_{k}.npz')
        V, F = RA.cuerpo(d['V']), d['F']
        no = json.loads(str(d['noms']))
        malas = [i for i, x in enumerate(no) if any(z in x[0] for z in ('cuerda', 'suelo'))]
        F = F[~np.isin(d['I'], malas)]
        pi = V[np.unique(F)]
        x0, y0 = np.median(pi[:, 0]), pi[:, 1].min()
        x, y = V[:, 0] - x0, V[:, 1] - y0 + .20 * (V[:, 0] - x0)                        # iba cuesta arriba: se endereza al llano
        im = np.zeros((260, 200), np.uint8)
        Q = np.stack([100 + x * 100, 235 - y * 100], -1)
        cv2.fillPoly(im, [np.round(Q[f] * 8).astype(np.int32) for f in F[::1]], 255, cv2.LINE_AA, 3) if len(F) < 1 else [cv2.fillConvexPoly(im, np.round(Q[f] * 8).astype(np.int32), 255, cv2.LINE_8, 3) for f in F]
        m = cv2.GaussianBlur(im, (0, 0), 1.2) > 110
        ys, xs = np.nonzero(m)
        r = np.random.default_rng(n + 5)
        tr = []
        for w, l, ca in ((13, 46, 90), (7, 30, 200), (3.4, 18, 420)):                    # brochas gordas dentro, finas en los bordes
            e = cv2.erode(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(w) | 1, int(w) | 1))) > 0
            ys, xs = np.nonzero(e)
            if len(ys):
                s = r.integers(0, len(ys), ca)
                a = np.pi / 2 + r.normal(0, .35, ca)
                for i, g in zip(s, a):
                    for v in (l, l * .6, l * .3):
                        q0, q1 = np.array((xs[i], ys[i])) - v / 2 * np.array((np.cos(g), np.sin(g))), np.array((xs[i], ys[i])) + v / 2 * np.array((np.cos(g), np.sin(g)))
                        t = np.linspace(q0, q1, 9).astype(int)
                        if (t >= 0).all() and (t[:, 0] < 200).all() and (t[:, 1] < 260).all() and m[t[:, 1], t[:, 0]].all():
                            tr.append((q0, q1, w))
                            break
        P = np.array([[a, .5 * (a + b), b] for a, b, _ in tr]) - (100, 235)
        P = np.stack([-P[..., 1], P[..., 0]], -1) / 100                                         # lo alto del cuerpo, hacia +x
        o[f'P{n}'], o[f'w{n}'] = P.astype(F32), np.array([x[2] for x in tr], F32) / 100
        cv2.imwrite(f'{MO.SALIDA}b_so{n}.png', im)
        n += 1
    np.savez(MO.CACHE + 'sombras.npz', **o)
    print([len(o[f'w{i}']) for i in range(n)])


def boceto(T, n):
    cv2.imwrite(f'{MO.SALIDA}b_{n}.jpg', cv2.resize(np.clip(T, 0, 255).astype(np.uint8)[..., ::-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), [1, 90])


if __name__ == '__main__':
    q = sys.argv[1]
    if q == 'glaciar':
        T, Tw, reg, ru, gr, roca = glaciar()
        boceto(np.vstack([T, Tw]), 'glaciar')
        if len(sys.argv) < 3:
            R, C = FO.pinta(T, reg, ru, 61, mano=MANO, base=FO.lienzo(GL['W'], GL['H'], (70, 84, 116)), foco=cv2.dilate(((gr > .4) | (roca > .4)).astype(np.uint8), np.ones((13, 13), np.uint8)) > 0, firme=np.full(reg.shape, 2.2, F32))
            # la misma pintura, trazo por trazo, con los colores de la mesa
            q = np.asarray(MO.centro(R))
            i, j = np.clip(q[:, 1].astype(int), 0, GL['H'] - 1), np.clip(q[:, 0].astype(int), 0, GL['W'] - 1)
            r = np.random.default_rng(4)
            R['cw'] = np.clip(cv2.GaussianBlur(Tw, (0, 0), 1.0)[i, j] * (1 + r.normal(0, .055, (len(i), 1))) + r.normal(0, 3.0, (len(i), 3)), 0, 255).astype(F32)
            Cw = np.repeat(np.repeat(FO.lienzo(GL['W'], GL['H'], (72, 44, 28)), MO.SS, 0), MO.SS, 1).astype(F32)
            MO.dibuja(Cw, dict(R, c0=R['cw'], c1=R['cw']), 0, len(R['cnt']), FO.mosaico(GL['W'], GL['H']), MO.SS, MO.U)
            np.save(MO.CACHE + 'v_glmad.npy', np.clip(Cw + .5, 0, 255).astype(np.uint8))
            FO.guarda('glaciar', R, C)
            np.save(MO.CACHE + 'T_glaciar.npy', np.clip(T, 0, 255).astype(np.uint8))
            np.save(MO.CACHE + 'T_madera.npy', np.clip(Tw, 0, 255).astype(np.uint8))
    elif q == 'paso':
        T, reg, ru, roca = paso()
        boceto(T, 'paso')
        if len(sys.argv) < 3:
            R, C = FO.pinta(T, reg, ru, 63, mano=MANO, base=FO.lienzo(PS['W'], PS['H'], (70, 84, 116)), firme=np.where(roca > .5, 1.0, 2.2).astype(F32))
            FO.guarda('paso', R, C)
            np.save(MO.CACHE + 'T_paso.npy', np.clip(T, 0, 255).astype(np.uint8))
    elif q == 'calcos':
        for n in sys.argv[2].split(','):
            calco(n)
    elif q == 'sombras':
        sombras()
