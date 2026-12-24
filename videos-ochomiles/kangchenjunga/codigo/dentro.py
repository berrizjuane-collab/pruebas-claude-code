"""dentro.py — lo que se cuenta de cerca: el libro sobre la mesa, la fisura entre dos muros, y la cima desde arriba.

    python3 dentro.py palabra|fisura|cumbre SALIDA.jpg [ancho] [exr]
"""
import os
import sys

import cv2
import numpy as np

import nubes as NU
import superficie as S
from base import F32, Ctx, blur, lum, mix, ramp, smooth
from cuadro import camino
from cuadros import figura, lino, mar

c_ = lambda *q: np.array(q, F32)
EXR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache', 'exr')
_plano = {0: camino([(.5, .5), (.3, .2), (.7, .1)], .1)}


def _satura(F, k):
    l = lum(F)[..., None]
    return np.clip(l + (F - l) * k, 0, 255)


# ------------------------------------------------------------------ el libro
def libro(W, H, f=None):
    """→ T, idx, Z, P. La lámpara es la única luz: lo que no alcanza se queda en tinta azul, no en negro"""
    F, a, idx, Z, P = figura(f or os.path.join(EXR, 'palabra', '520.exr'), W, H, 1.05)
    ctx = Ctx(W, H, 1955)
    u, v = ctx.uv()
    x, y = P['llama']
    d = np.hypot((u - x) * W / H, v - y)
    F = _satura(F, 1.06)
    mx, mn = F.max(-1), F.min(-1)
    pa = blur(idx[5] * (u > .58) * (v > .50) * ((mx - mn < .42 * mx + 3) | (F[..., 2] > .92 * F[..., 0])), 2.0 * ctx.U)[..., None]     # la manga de Evans: el paño, sin contarle los hilos (de lejos hacen aguas)
    F = mix(F, blur(F, 4.5 * ctx.U) * (.90 + .20 * ctx.fbm(60, 2))[..., None], np.clip(1.3 * pa, 0, 1))
    l = lum(F)[..., None]
    F = F * (1 - .24 * smooth(120, 235, l))                                                            # la luz de una lámpara no quema
    ro = blur(idx[5] * (F[..., 0] > 1.25 * F[..., 1]) * (F[..., 1] < 1.9 * F[..., 2] + 14), 1.2 * ctx.U)[..., None]
    F = mix(F, (lum(F)[..., None] + (F - lum(F)[..., None]) * 1.26) * c_(.88, .76, .80), ro)           # el paño, rojo laca
    q = blur(idx[4] * smooth(150, 225, lum(F)), 1.2 * ctx.U)[..., None]                               # la manteca tiene color, no es un agujero blanco
    F = mix(F, ramp([(0, (255, 226, 150)), (.55, (240, 178, 84)), (1, (196, 116, 44))], np.clip(d / .062, 0, 1)), .9 * q)
    F = mix(F, c_(255, 246, 208), blur(idx[3], .8 * ctx.U)[..., None])
    s = 1 - smooth(6, 60, lum(F))
    F = F + c_(17, 18, 34) * (s * (.7 + .6 * ctx.fbm(2.6, 4)))[..., None]
    F = F + c_(58, 32, 10) * (np.exp(-(d / .30) ** 2) * (1 - idx[1]) * (1 - idx[2]))[..., None]        # el halo, en el aire
    return np.clip(F, 0, 255), idx, Z, P, ctx


def palabra(W, H):
    T, idx, Z, P, ctx = libro(W, H)
    u, v = ctx.uv()
    ho, ma, ll, la, ro, me = idx[1:7]
    reg = np.full((H, W), 2, np.uint8)
    reg[ro > .5], reg[ho > .5], reg[ma > .5], reg[(la > .5) | (ll > .5)] = 3, 4, 5, 5
    ru = np.where(ho > .5, .02 * np.sin(9 * u), np.where(ro > .5, np.nan, .25 + .5 * (ctx.fbm(2, 3) - .5)))
    ru = np.where((ma > .5) | (la > .5) | (ll > .5), np.nan, ru).astype(F32)
    pl = np.zeros((H, W), np.uint8)
    pl[ro > .5], pl[ho > .5], pl[(la > .5) | (ll > .5)], pl[ma > .5] = 1, 2, 3, 4
    foco = blur(ma + la + ll, 2) > .3
    foco |= ho > .5
    pr = np.clip(.7 * blur(ho + ma + la, 5 * ctx.U), 0, .8)
    return ctx, T, reg, ru, pl, _plano, dict(foco=foco.astype(F32), protege=pr, tiza=c_(226, 196, 150), k_tiza=.45, k_hueco=.4), dict(P=P, hoja=ho > .5, mano=ma > .5, ropa=ro > .5, lampara=(la > .5) | (ll > .5))


# ------------------------------------------------------------------ la fisura
def roca(W, H, f):
    F, a, idx, Z, P = figura(f, W, H, 1.0)
    F = _satura(F, 1.10)
    U = np.sqrt(W * H) / 1946
    pa = blur(idx[3] * (F[..., 0] - F[..., 1] < 16), 1.0 * U)[..., None]                               # los pantalones, azul de tormenta: si no, se pierden en el gneis
    F = mix(F, F * c_(.60, .70, .98), pa)
    fig = np.clip(idx[1] + idx[3] + idx[4] + idx[5], 0, 1)
    ca = np.clip(blur(fig, 9 * U) * (1 - fig) * 2, 0, 1)[..., None]                                    # y la piedra, un punto más clara alrededor de él
    return np.clip(F * (1 + .34 * ca) + c_(10, 10, 14) * ca, 0, 255), a, idx, Z, P


def fisura(W, H, f=None):
    ctx = Ctx(W, H, 8586)
    F, a, idx, Z, P = roca(W, H, f or os.path.join(EXR, 'fisura', 'muros.exr'))
    u, v = ctx.uv()
    T = mix(ramp([(0, (22, 32, 74)), (1, (92, 110, 160))], v + .10 * (ctx.fbm(2.4, 4) - .5)), F, a[..., None])
    T = T + c_(7, 8, 15)
    izq = idx[6] > .5
    reg = np.where(a > .5, 2, 0).astype(np.uint8)
    n = ctx.fbm(3.2, 4)
    ru = np.where(a > .5, np.where(izq, .55, -.42) + 1.5 * (n - .5), .1).astype(F32)                   # cada muro, con su veta
    pl = np.where(a > .5, 1, 0).astype(np.uint8)
    return ctx, np.clip(T, 0, 255), reg, ru, pl, _plano, dict(tiza=c_(214, 206, 200), k_tiza=.6, k_hueco=.45), dict(P=P, izq=izq, a=a > .5)


# ------------------------------------------------------------------ la cima desde arriba
def dentro_de(P, W, H):
    """lo que nadie pisa: el polígono de la línea, tal como cae en el cuadro"""
    q = np.array([P[f'l{i}'] for i in range(180)]) * (W, H)
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.round(q * 8).astype(np.int32)], 1, cv2.LINE_8, 3)
    return m.astype(bool)


def _nieve(F, idx, ctx):
    """la nieve, en los colores de la última luz"""
    U, l = ctx.U, lum(F)
    q = np.clip(.62 * smooth(40, 238, l) + 1.5 * (l - blur(l, 12 * U)) / 255 + .10 + .30 * (ctx.fbm(3.0, 4, sx=.6, sy=2.2) - .5) + .12 * (ctx.fbm(24, 3) - .5), 0, 1)
    N = ramp([(0, (30, 40, 88)), (.26, (66, 82, 142)), (.48, (124, 130, 178)), (.68, (212, 186, 184)), (.86, (248, 220, 188)), (1, (255, 242, 220))], q)
    return mix(_satura(F, .95), N, idx[1][..., None])


def cima(W, H, que):
    ctx = Ctx(W, H, 88)
    F, a, idx, Z, P = figura(os.path.join(EXR, 'cumbre', que + '.exr'), W, H, .62)
    return _nieve(F, idx, ctx), a, idx, Z, P


def cumbre(W, H):
    ctx = Ctx(W, H, 2024)
    u, v = ctx.uv()
    # el abismo: el mar de nubes, tres mil metros más abajo, visto con la misma inclinación que la cima
    TE = NU.techo(5850)
    o, az, ab = (88.1475, 27.7032, 8640), np.radians(8), np.radians(17)
    V = S.Vista(W, H, o, (o[0] + 9 * np.sin(az) / 98.6, o[1] + 9 * np.cos(az) / 110.8, o[2] - 9000 * np.tan(ab)), 57.3, techo=TE)
    L = S.luz(V.m, 290, 14)
    nu, lu, al = mar(V, TE, 290, 16)
    lam = np.where(V.dentro, V.muestra(L['lam']) * (1 - .85 * V.muestra(L['sh'])), V.lejos(290, 14))
    M = ramp([(0, (30, 38, 82)), (.5, (92, 98, 150)), (1, (232, 190, 168))], lam)
    b = np.clip(.62 * smooth(.26, .84, lu) + .26 * al + .02 + .22 * (ctx.fbm(2.2, 3) - .5), 0, 1)
    N = ramp([(0, (28, 38, 88)), (.35, (60, 72, 130)), (.65, (128, 124, 170)), (1, (220, 184, 178))], b)
    T = mix(M, N, nu[..., None])
    hay = V.D > 0
    yh = float(np.median(np.where(hay, np.arange(H)[:, None], H).min(0))) / H                         # arriba, el último hilo de luz
    T = mix(T, mix(c_(96, 88, 140), c_(214, 150, 134), smooth(.75, .0, u)[..., None]), (.78 * smooth(12000, 120000, V.D) * hay)[..., None])
    T = np.where(hay[..., None], T, mix(ramp([(0, (92, 84, 138)), (1, (150, 118, 150))], v / yh), ramp([(0, (150, 112, 140)), (1, (246, 178, 132))], v / yh), smooth(.85, .0, u)[..., None])) * .94
    F, a, idx, Z, P = cima(W, H, 'lisa')
    T = mix(T, F, a[..., None])
    sin = dentro_de(P, W, H)
    sin |= (a > .5) & (np.cumsum(sin[::-1], 0)[::-1] > 0)                                             # y de ahí a lo más alto: la cima entera es lino
    cx, cy = P['cima']
    # el borde no es una raya: es donde se acaba cada pincelada, unas antes y otras después
    ang = np.arctan2((v - cy) * H, (u - cx) * W)
    g = np.random.default_rng(1955)
    corte = np.sort(g.uniform(-np.pi, np.pi, 150))
    largo = g.random(152) ** 1.6
    k = np.searchsorted(corte, ang + .05 * (ctx.fbm(9, 3) - .5))
    d = cv2.distanceTransform((~sin).astype(np.uint8), cv2.DIST_L2, 5)
    sin = sin | (d < ctx.U * (58 * largo[k] + 26 * (ctx.fbm(60, 2) - .5))) & (a > .5)
    reg = np.where(a > .5, 3, np.where(nu > .5, 4, 2)).astype(np.uint8)
    ladera = np.arctan2((v - cy) * H, (u - cx) * W)                                                   # la nieve cae desde la cima, y el pincel también
    ru = np.where(idx[2] > .5, np.nan, np.where(a > .5, ladera + .5 * (ctx.fbm(4, 3) - .5), .08 * np.sin(5 * u))).astype(F32)
    pl = np.where(a > .5, 1, 0).astype(np.uint8)
    pr = .5 * blur(a, 4 * ctx.U)
    return ctx, np.clip(T, 0, 255), reg, ru, pl, _plano, dict(sin=sin, base=lino(W, H), protege=pr, tiza=c_(236, 226, 220), k_tiza=.5, k_hueco=.3), dict(P=P, sin=sin, a=a > .5, d=d.astype(np.float16))


if __name__ == '__main__':
    W = int(sys.argv[3]) if len(sys.argv) > 3 else 1920
    H = W * 9 // 16
    f = sys.argv[4] if len(sys.argv) > 4 else None
    if sys.argv[1] == 'palabra':
        T = libro(W, H, f)[0]
    elif sys.argv[1] == 'fisura':
        T = fisura(W, H, f)[1]
    else:
        r = cumbre(W, H)
        T = np.where(r[6]['sin'][..., None], r[6]['base'], r[1])
        if f:
            G, a, *_ = cima(W, H, 'huellas')
            T = np.where((r[6]['sin'] | (a < .5))[..., None], T, G)
    cv2.imwrite(sys.argv[2], np.clip(T, 0, 255).astype(np.uint8)[..., ::-1])
