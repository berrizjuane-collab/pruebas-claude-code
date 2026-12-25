"""alba.py — la cara noreste del G I al amanecer, sobre relieve y color de satélite reales. El único cuadro donde la montaña se ve.

    python alba.py prueba RUTA       la imagen de partida
    python cuadros.py pinta alba     el cuadro, trazo a trazo → ../cache/alba.npz y ../salida/alba.jpg

Relieve: Copernicus DEM GLO-30 (© DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, bajo COPERNICUS por la Unión Europea y la ESA).
Color de nieve y roca: contiene datos modificados de Copernicus Sentinel 2021. La luz, el cielo y el pincel son interpretación.
"""
import os
import sys

import numpy as np

import monte as M
import superficie as S
from base import *
from cuadro import camino, guarda
from nubes import cumulo
from numba import njit, prange
from paisajes import CERCANO, CIELO, LEJANO, MONTANA, ROCA, c_

SAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'salida')
AZ_SOL = 101.0
# (sombra, luz)
NIEVE = ((74, 104, 142), (255, 226, 178))
ROCA_ = ((35, 40, 60), (206, 128, 66))


@njit(parallel=True, fastmath=True, cache=True)
def peina(n, an, L):
    """arrastra el ruido n a lo largo de la dirección an, L píxeles a cada lado: vetas que siguen la caída"""
    H, W = n.shape
    o = np.zeros_like(n)
    for i in prange(H):
        for j in range(W):
            s, c = 0.0, 0.0
            for sg in (-1.0, 1.0):
                x, y = float(j), float(i)
                for k in range(L):
                    a, b = int(y + .5), int(x + .5)
                    if a < 0 or b < 0 or a >= H or b >= W:
                        break
                    w = 1.0 - k / L
                    s += n[a, b] * w
                    c += w
                    t = an[a, b]
                    x += sg * np.cos(t)
                    y += sg * np.sin(t)
            o[i, j] = s / max(c, 1e-6)
    return o


def vetas(ctx, an, L, grano, seed):
    r = np.random.default_rng(seed)
    n = blur(r.standard_normal((ctx.H, ctx.W)).astype(F32), grano * ctx.U)
    o = peina(n, np.where(np.isfinite(an), an, np.pi / 2).astype(F32), max(2, int(L * ctx.U)))
    return (o / (o.std() + 1e-9)).astype(F32)


def piedra(ctx, v, az, el, nieve, roca, umbral, alba=None):
    """roca y nieve del relieve real. La nieve se queda en los canales y la roca asoma en las costillas, con vetas a lo largo de la caída"""
    m, l, g = v.m, S.luz(v.m, az, el), v.muestra
    an = v.caida()
    lar, cor = vetas(ctx, an, 95, 1.7, 1), vetas(ctx, an, 34, .9, 2)
    sh = g(l['sh'])
    luz = np.where(v.dentro, g(l['lam']) * (1 - .92 * sh), v.lejos(az, el))
    z, pe, ni, br, vi = v.z, g(m['pend'], .6), g(m['nieve'], 0), g(m['brillo']), g(m['vis'], .3)
    pared = smooth(.45, 1.05, pe)
    # costillas y canales más finos que el satélite: tuercen la luz un poco
    luz = np.clip(luz + pared * (.085 * lar + .055 * cor) * smooth(0, .12, luz), 0, 1)
    if alba:
        luz = luz * smooth(alba[0], alba[1], z + 300 * (ctx.fbm(5, 4) - .5) + 60 * lar)
    lit = smooth(umbral[0], umbral[1], luz)
    ni = np.where(v.dentro, ni, smooth(4900, 5600, z))
    cos = np.clip(g(m['z'] - blur(m['z'], 5.0)) / 11.0, -1, 1)
    rs = .62 * pe + .22 * cos + pared * (.20 * lar + .11 * cor) - 1.0 * br + .42 * (1 - smooth(.35, .9, vi)) + .25 * smooth(6200, 5000, z) + .12 * np.clip(g(m['veta']), -1.8, 1.8)
    ro = np.clip(np.maximum(smooth(1.02, 1.24, rs), smooth(.38, .62, 1 - ni + .16 * (lar + .6 * cor) * smooth(.02, .2, ni))) * (1 - .75 * smooth(.55, .30, pe) * ni), 0, 1)
    nv = mix(c_(*nieve[0]), c_(*nieve[1]), lit[..., None])
    nv = nv * (.90 + .16 * (g(l['cie'], .8) - .6) / .4 * (1 - lit))[..., None]
    # dos rocas: la clara, caliza dorada, y la oscura, en bandas inclinadas como los estratos
    est = smooth(-.5, .9, np.sin((z * .011 + (v.x - v.y) * .0016) + 2.2 * (ctx.fbm(7, 4) - .5)) + .5 * cor)
    rc = mix(c_(*roca[0]), c_(*roca[1]), lit[..., None]) * (.80 + .30 * est + .07 * lar + .20 * np.clip(br, -.5, .5))[..., None]
    C = nv + (rc - nv) * ro[..., None]
    C = C * (1 - (1 - c_(1.0, .84, .76)) * (smooth(0, .35, lit) * smooth(1, .45, lit))[..., None])     # donde el sol solo roza, más rosa
    ao = g(l['ao'])
    C = C * (1 - .42 * ao)[..., None] + c_(20, 30, 54) * (.30 * ao)[..., None]
    return C, lit, ro


def cielo(ctx, vb=.56):
    """la hora en que la sombra de la Tierra baja por el oeste: arriba aún es de noche, y sobre ella una franja rosada"""
    u, v = ctx.uv()
    T = ramp([(0, (22, 44, 66)), (.30, (40, 78, 98)), (.58, (96, 128, 136)), (.78, (190, 164, 146)), (.90, (214, 172, 142)), (1, (170, 150, 148))], np.clip(v / vb + .05 * (ctx.fbm(2.2, 3, sx=.35) - .5), 0, 1))
    # cirros: tres pinceladas finas, no un velo
    n = ctx.fbm(3.0, 5, sx=.10) + .30 * (ctx.fbm(24, 4, sx=.12) - .5)
    k = smooth(.60, .82, n) * smooth(.04, .22, v) * smooth(vb, .34, v)
    return mixc(T, (236, 190, 152), .55 * k)


def cuadro(W=1920, H=1080, el=11.0, seed=5, alba=(5750, 6450), nubes=True):
    ctx = Ctx(W, H, seed)
    V = M.camara(W, H)
    u, v = ctx.uv()
    C, lit, ro = piedra(ctx, V, AZ_SOL, el, NIEVE, ROCA_, (.07, .46), alba)
    hay = V.D > 0
    # el aire: azul en la sombra del valle, dorado donde da el sol
    k = np.clip(1 - np.exp(-np.maximum(V.D - 7000, 0) / 26000), 0, .72)
    C = C + (np.where((lit > .4)[..., None], c_(196, 164, 146), c_(112, 128, 148)) - C) * k[..., None]
    niebla = smooth(5900, 5150, V.z) * (.35 + .65 * ctx.fbm(4, 4, sx=.4)) * hay * smooth(2500, 7000, V.D)
    C = mixc(C, (120, 144, 164), .62 * niebla)
    # lo de aquí cerca, todavía de noche: así la luz es de la montaña
    cerca = smooth(6200, 2500, V.D) * hay
    C = C * (1 - .30 * cerca)[..., None]
    a = np.maximum(blur(hay.astype(F32), .6), .5) * hay
    T = cielo(ctx)
    T = T + (C - T) * a[..., None]
    # esta vez se esconden las otras: nubes sobre las vecinas de los dos lados, y el G I solo
    ctx.nube = np.zeros((H, W), F32)
    if nubes:
        X = lambda *q: [(x * W, y * H, r * ctx.unit) for x, y, r in q]
        for ce, n_, sd, ba in ((X((.86, .50, .085), (.94, .42, .085), (1.0, .50, .11), (.80, .58, .055), (.90, .57, .09), (1.02, .36, .06)), 260, 3, .70 * H + .10 * H * np.sin(6 * u)),
                               (X((-.01, .52, .085), (.045, .56, .060), (.095, .600, .036), (-.02, .43, .045)), 150, 8, .67 * H + 0 * u)):
            c, al = cumulo(ctx, ce, n_, luz=(255, 226, 184), medio=(206, 168, 144), sombra=(98, 120, 146), seed=sd, base=ba)
            T = T + (c - T) * (al * .97)[..., None]
            ctx.nube = np.maximum(ctx.nube, al)
    return ctx, V, np.clip(T, 0, 255), hay, lit, ro


CALMA = .5


def objetivo(W=1920, H=1080, el=11.0):
    ctx, V, T, hay, lit, ro = cuadro(W, H, el)
    reg = np.where(hay, np.where(V.D > 30000, LEJANO, np.where(V.D < 5200, ROCA, MONTANA)), CIELO).astype(np.uint8)
    cai = V.caida()
    ru = np.where(np.isfinite(cai), cai, np.nan).astype(F32)
    pl = np.where(hay, np.where(V.D > 14000, 1, np.where(V.D < 6200, 3, 2)), 0).astype(np.uint8)
    cam = {0: camino([(0, .05), (1, .04), (1, .25), (0, .22), (0, .45), (1, .45)]), 1: camino([(0, .4), (1, .4)]),
           2: camino([(.5, .28), (.42, .40), (.62, .45), (.25, .50), (.72, .60), (.40, .62), (.15, .62), (.55, .78), (.30, .85), (.80, .80), (1, .7)]), 3: camino([(0, .8), (.35, .95), (.7, .95), (1, .75)])}
    foco = ((V.D > 0) & (V.D < 14000) & (np.abs(ctx.uv()[0] - .5) < .24) & (ctx.uv()[1] < .62))
    limpio = blur(1.0 - hay, 4) * (1 - ctx.nube)                                                   # en el cielo la tiza va a media carga: que se vea el pincel y no parezca que nieva
    return ctx, T, reg, ru, pl, cam, dict(foco=foco.astype(F32), tiza=(246, 228, 208), k_tiza=.8, k_hueco=.9, protege=CALMA * limpio)


if __name__ == '__main__':
    guarda(sys.argv[2], cuadro(1920, 1080)[2])
