"""cuadros.py — los cuadros de la película. Cada función convierte su escena en un objetivo para el pincel.

    python cuadros.py objetivo <nombre>            solo la imagen de referencia, para mirarla
    python cuadros.py mapas <nombre>               qué es cada píxel → ../cache/mapa_<nombre>.npz
    python cuadros.py parpadea <nombre>            los ojos de la anciana, a medio cerrar y cerrados, sobre el cuadro ya pintado
    python cuadros.py pinta <nombre>                el cuadro entero y el registro de sus trazos → ../cache/<nombre>.npz
                                                   si hay gente, dos registros: <nombre>_f (el fondo sin nadie) y <nombre>_g (la gente, encima)

Todos devuelven lo mismo: (ctx, T, regiones, rumbo, planos, caminos, acabado, extra). Y en todos hay una línea que es S(x), la de monte.py.
"""
import os
import sys

import cv2
import numpy as np

import monte as M
from base import F32, Ctx, al_disco, blur, lum, mixc, ramp, smooth
from cuadro import Cuadro, camino, guarda, papel
from paisajes import CERCANO, CIELO, LEJANO, MONTANA, NUBE, ROCA, c_

AQUI = os.path.dirname(os.path.abspath(__file__))
SAL, CAC = os.path.join(AQUI, '..', 'salida'), M.CACHE


# ------------------------------------------------------------------ de Blender al pincel
def tono(C, ex):
    x = np.clip(C[..., :3] * ex, 0, None)
    y = np.where(x < .45, x, .45 + .55 * (1 - np.exp(-(x - .45) / .55)))
    return (np.where(y <= .0031308, 12.92 * y, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055) * 255).astype(F32)


def viva(C, A, ex, sat=1.0, con=1.0, piv=110):
    q = tono(C / np.maximum(A, 1e-3)[..., None], ex)
    l = lum(q)[..., None]
    return np.clip(piv + (l + (q - l) * sat - piv) * con, 0, 255)


PARPADO = None                                                                      # None, 'medio', 'cerrado', 'aparte' (mira a otro lado) o 'aparte_medio': los ojos de la anciana
SIN = False                                                                        # con esto puesto, los renders se leen sin nadie


def lee(nom, W, H):
    import OpenEXR
    f = nom.rstrip('23.exr') + '_f.exr' if nom.startswith('cinco') else nom.replace('.exr', '_f.exr')
    if SIN and os.path.exists(os.path.join(SAL, f)):
        nom = f

    def capas(f):
        d = {k: v.pixels for p in OpenEXR.File(os.path.join(SAL, f)).parts for k, v in p.channels.items()}
        g = lambda *n: np.asarray(next(d[k] for k in d if any(k.endswith(x) for x in n)), F32)
        return g('Combined.RGBA', 'Combined'), g('Object Index.X', 'Object Index', 'IndexOB.X'), g('Depth.Z', 'Depth.V'), g('Normal.Z')
    C, I, Z, N = capas(nom)
    if PARPADO and nom == 'anciana.exr':                                                          # los ojos a medio cerrar o cerrados: un recorte encima
        q = capas(f'an_{PARPADO}.exr')
        h, w = q[0].shape[:2]
        for a, b in zip((C, I, Z, N), q):
            a[540:540 + h, 806:806 + w] = b
    r = lambda a, m: cv2.resize(a, (W, H), interpolation=m)
    return r(C, cv2.INTER_AREA), r(np.round(I), cv2.INTER_NEAREST).astype(int), r(np.minimum(Z, 400), cv2.INTER_NEAREST), r(N, cv2.INTER_AREA)


def halo(ctx, c, r):
    u, v = ctx.uv()
    return np.hypot((u - c[0]) * ctx.W, (v - c[1]) * ctx.H) / (r * ctx.unit)


def orlado(m, k=5):
    return cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)).astype(bool)


# ------------------------------------------------------------------ 1 · la celosía
def _tras(W, H):
    """lo que hay detrás: penumbra, y una cara a la que le da el sol por los mismos huecos"""
    ctx = Ctx(W, H, 31)
    C, I, Z, NZ = lee('anciana.exr', W, H)
    A = np.clip(C[..., 3], 0, 1)
    F = viva(C, A, .95, 1.0, 1.0)
    q = np.isin(I, (1, 3)) & (A > .5)
    h = halo(ctx, (.500, .592), .30)
    k = np.exp(-(h / .52) ** 2.4) * blur(q.astype(F32), 1.2 * ctx.U)
    oj = np.maximum(np.exp(-(halo(ctx, (898 / 1920, 648 / 1080), .042) / 1.0) ** 4), np.exp(-(halo(ctx, (1022 / 1920, 632 / 1080), .042) / 1.0) ** 4))
    luz = .34 + .82 * oj                                                                       # el sol entra justo hasta los ojos
    fo = c_(17, 12, 11) * (.75 + .5 * ctx.fbm(6, 3))[..., None]
    return fo + (np.clip(F * luz[..., None], 0, 235) - fo) * k[..., None], k, oj


def celosia(W=1920, H=1080):
    import talla as TA
    de, k, oj = _tras(W, H)
    ctx, T, hue, di, ga = TA.pinta_celosia(W, H, dentro=de)
    ho = hue > .5
    reg = np.full((H, W), CERCANO, np.uint8)
    ru = np.where(ho, np.nan, di).astype(F32)
    cara = ho & (k > .12)
    pl = np.where(ho, 0, 1).astype(np.uint8)
    pl[cara] = 2
    foco = np.maximum(((oj > .25) & ho).astype(F32), 0)
    pr = np.clip(.80 * blur((cara & (oj > .2)).astype(F32), 3 * ctx.U), 0, .9)
    cam = {0: camino([(0, .1), (1, .1), (1, .5), (0, .5), (0, .9), (1, .9)], .05), 1: camino([(0, .05), (1, .05), (1, .25), (0, .25), (0, .45), (1, .45), (1, .65), (0, .65), (0, .85), (1, .85), (1, 1), (0, 1)], .02, .03), 2: camino([(.50, .45), (.47, .60), (.53, .59), (.5, .8)], .05)}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(250, 220, 176), k_tiza=.55, k_hueco=.62, foco=foco, protege=pr.astype(F32)), dict(hueco=hue, luz=ga)


# ------------------------------------------------------------------ 4 · Gasherbrum
def anciana(W=1920, H=1080):
    import talla as TA
    ctx = Ctx(W, H, 1892)
    u, v = ctx.uv()
    C, I, Z, NZ = lee('anciana.exr', W, H)
    A = np.clip(C[..., 3], 0, 1)
    q = A > .5
    _, F, hue, di, _ = TA.pinta_celosia(W, H, sol=False)
    n1, n2 = ctx.fbm(2.2, 4), ctx.fbm(7, 4)
    # la misma celosía, ahora por fuera y en sombra; el sol del patio le da un poco de color por la derecha
    F = blur(F, 1.3 * ctx.U)
    F = F * (.86 + .30 * n1 + .34 * smooth(.45, 1.0, u) * smooth(.9, .2, v))[..., None] * c_(1.10, 1.0, .92)
    F = F + c_(36, 25, 18) * (.55 * smooth(.35, .75, n2) * (1 - hue))[..., None]
    P = viva(C, A, 1.26, 1.06, 1.05, 118)
    P = P + c_(14, 16, 30) * (.6 * smooth(70, 5, lum(P)))[..., None]
    T = np.clip(F + (P - F) * A[..., None], 0, 250)
    reg = np.full((H, W), CERCANO, np.uint8)
    ru = np.where(q, np.nan, np.where(hue > .5, np.nan, di)).astype(F32)
    piel, tela, pelo, joy, tun = q & (I == 1), q & (I == 6), q & (I == 3), q & (I == 5), q & (I == 5)
    pl = np.zeros((H, W), np.uint8)
    pl[~q & (hue <= .5)] = 1
    pl[q] = 3
    pl[tela] = 2
    pl[piel | pelo] = 4
    ojos = np.maximum(np.exp(-(halo(ctx, (898 / 1920, 648 / 1080), .035)) ** 4), np.exp(-(halo(ctx, (1022 / 1920, 632 / 1080), .035)) ** 4)) > .3
    pl[ojos] = 5
    foco = orlado(piel | pelo | (q & (I != 6))).astype(F32)
    foco[orlado(tela & (np.abs(lum(T) - blur(lum(T), 5 * ctx.U)) > 9), 3)] = 1                     # la cenefa y los pliegues
    pr = np.clip(np.maximum.reduce([.88 * blur(piel.astype(F32), 2 * ctx.U), .40 * q]), 0, .9)
    cam = {0: camino([(0, .1), (1, .1), (1, .5), (0, .5)], .06), 1: camino([(0, .1), (1, .1), (1, .35), (0, .35), (0, .6), (1, .6)], .04), 2: camino([(.5, .3), (.3, .45), (.1, .55), (.1, .9), (.35, .7), (.62, .45), (.75, .6), (.9, .95), (.65, .95)], .035, .04),
           3: camino([(.2, .9), (.4, .85), (.6, .85), (.5, 1)], .05), 4: camino([(.5, .42), (.44, .55), (.5, .62), (.56, .55), (.5, .78), (.13, .55), (.42, .95), (.6, .95)], .035, .03), 5: camino([(.46, .6), (.54, .58)], .03)}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(250, 236, 208), k_tiza=.50, k_hueco=.45, foco=foco, protege=pr.astype(F32)), dict(Z=np.where(q, Z, 4), persona=q, tela=tela, piel=piel | pelo)


# ------------------------------------------------------------------ la tabla de nogal: lo primero que se pinta y lo último que se ve
def oscuro(W=1920, H=1080):
    """el monte, tallado y pintado de nogal sobre nogal. Se pinta con luz pareja: la que lo descubre viene después, de lado"""
    import talla as TA
    ctx, z, den, ve = TA.bajorrelieve(W, H)
    g = blur(z, 5 * ctx.U)
    co = np.clip((blur(z, 34 * ctx.U) - z) / (9 * ctx.U), -1, 1)                                  # lo hondo guarda más barniz
    ctx2 = Ctx(W, H, 8080)
    b = 1 + .16 * ve + .30 * (ctx2.fbm(3, 4) - .5) + .20 * (ctx2.fbm(22, 4) - .5) - .22 * co
    T = np.clip(c_(118, 80, 52) * b[..., None] + c_(10, 4, 0) * (ctx2.fbm(5, 3) - .5)[..., None], 0, 250)
    an = np.arctan2(*np.gradient(g)).astype(F32)
    reg = np.where(den > .5, ROCA, CERCANO).astype(np.uint8)
    ru = np.where(den > .5, escenas.modela(ctx, blur(z, 2 * ctx.U) * 9, an, 4.0, 1.2), .04).astype(F32)
    pl = (den > .5).astype(np.uint8)
    cam = {0: camino([(0, .1), (1, .1), (1, .3), (0, .3)], .05), 1: camino([(.5, .29), (.3, .45), (.7, .5), (.1, .6), (.9, .7), (.1, .9), (.9, .95)], .05)}
    return ctx, T, reg, ru, pl, cam, dict(tiza=c_(214, 168, 118), k_tiza=.30, k_hueco=.45, protege=None), dict(z=z, den=den)


import escenas  # noqa: E402  (escenas usa las ayudas de arriba)



def alba(W=1920, H=1080):
    import alba as A
    return (*A.objetivo(W, H), {})


CUADROS = dict(celosia=celosia, anciana=anciana, oscuro=oscuro, alba=alba, **escenas.CUADROS)
CON_GENTE = ('k5', 'hidden', 'cargas', 'dos1', 'dos2', 'dos3', 'hoja', 'cinco1', 'cinco2', 'cinco3')


def guarda_ac(nom, a):
    """lo que cada cuadro tiene de suyo en el acabado (dónde asoma el fondo y dónde agarra la tiza); lo demás es del lienzo, igual en todos"""
    u = lambda x: np.clip(x * 255 + .5, 0, 255).astype(np.uint8)
    np.savez(os.path.join(CAC, f'ac_{nom}.npz'), hueco=u(a.hueco), poros=u(a.poros), t0=u(a.tiza[0]), t1=u(a.tiza[1]), t2=u(a.tiza[2]), ctiza=np.asarray(a.ctiza, F32))
    f = os.path.join(CAC, 'ac_comun.npz')
    if not os.path.exists(f):
        al_disco(f, **{k: getattr(a, k).astype(np.float16) for k in ('dx', 'dy', 'claro', 'velo', 'diente', 'borde', 'vin')})


def mapas(nom, W=1920, H=1080):
    """qué es cada píxel (planos y regiones, con gente y sin ella): con esto la película sabe qué trazo es cielo, nube, loma o persona"""
    import cuadros as yo
    d = {}
    for suf, sin in (('_f', True), ('', False)):
        yo.SIN = sin
        ctx, T, reg, ru, pl, cam, ac, ex = yo.CUADROS[nom](W, H)
        d.update({'pl' + suf: pl.astype(np.uint8), 'reg' + suf: reg.astype(np.uint8)})
    yo.SIN = False
    d.update({k: v.astype(np.int16 if k == 'bulto' else np.uint8) for k, v in ex.items() if k in ('persona', 'nube', 'suelo', 'bulto', 'derecha', 'hueco', 'tela', 'piel')})
    np.savez_compressed(os.path.join(CAC, f'mapa_{nom}.npz'), **d)


def tiza(nom, W=1920, H=1080):
    """rehace solo dónde agarra la tiza, sin volver a pintar"""
    ctx, T, reg, ru, pl, cam, ac, ex = CUADROS[nom](W, H)
    guarda_ac(nom, papel(ctx, reg, **{k: v for k, v in ac.items() if k in ('fondo', 'tiza', 'k_tiza', 'k_hueco', 'protege')}))


def pinta(nom, W=1920, H=1080):
    ctx, T, reg, ru, pl, cam, ac, ex = CUADROS[nom](W, H)
    guarda(os.path.join(SAL, nom + '_T.jpg'), T)
    q = Cuadro(ctx, T, reg, ru, pl, cam, **ac)
    q.guarda(os.path.join(CAC, nom + '.npz'))
    guarda_ac(nom, q.ac)
    guarda(os.path.join(SAL, nom + '.jpg'), q.final())
    return q


def doble(nom, W=1920, H=1080):
    """el fondo sin nadie y, encima, la gente: dos registros, <nom>_f y <nom>_g, para poder pintarlos en momentos distintos"""
    import cuadros as yo                                                          # el mismo módulo que usa escenas.py, no la copia de __main__
    ff, fC = os.path.join(CAC, (nom if not nom.startswith('cinco') else 'cinco') + '_f.npz'), os.path.join(CAC, (nom if not nom.startswith('cinco') else 'cinco') + '_f_C.npy')
    yo.SIN = True
    ctx, Tf, reg, ru, pl, cam, ac, ex = yo.CUADROS[nom](W, H)
    yo.SIN = False
    if not (os.path.exists(ff) and nom in ('cinco2', 'cinco3')):
        q = Cuadro(ctx, Tf, reg, ru, pl, cam, **ac)
        q.guarda(ff)
        np.save(fC, np.clip(q.C, 0, 255).astype(np.uint8))
        guarda(os.path.join(SAL, nom + '_f.jpg'), q.final())
        C = q.C
    else:
        C = np.load(fC).astype(F32)
    ctx, T, reg, ru, pl, cam, ac, ex = yo.CUADROS[nom](W, H)
    di = np.abs(T - Tf).max(-1)
    z = orlado((blur(di, 1.0) > 7) | (ex['persona'] > 0), 7)
    q = Cuadro(ctx, T, reg, ru, pl, cam, base=C, solo=z, **ac)
    q.guarda(os.path.join(CAC, nom + '_g.npz'))
    guarda_ac(nom, q.ac)
    guarda(os.path.join(SAL, nom + '.jpg'), q.final())
    return q


def parpadea(nom, W=1920, H=1080):
    """los ojos, pintados encima del cuadro ya hecho: <nom>_p1 (a medio cerrar), _p2 (cerrados), _p3 (mira a otro lado) y _p4 (lo mismo, a medio cerrar)"""
    import cuadros as yo
    ctx, T0, reg, ru, pl, cam, ac, ex = yo.CUADROS[nom](W, H)
    from haces import haz, registro
    from cuadro import lienzo
    from pintor import dibuja
    z = np.load(os.path.join(CAC, nom + '.npz'))
    a = np.load(os.path.join(CAC, 'ac_comun.npz'))
    C = np.repeat(np.repeat(lienzo(W, H), 2, 0), 2, 1).astype(F32)
    h = haz(z)
    dibuja(C, registro(h), 0, len(h['Q']), a['diente'].astype(F32), 2, ctx.U)
    for k, p in ((1, 'medio'), (2, 'cerrado'), (3, 'aparte'), (4, 'aparte_medio')):
        yo.PARPADO = p
        ctx, T, reg, ru, pl, cam, ac, ex = yo.CUADROS[nom](W, H)
        yo.PARPADO = None
        m = orlado(blur(np.abs(T - T0).max(-1), 1.0) > 6, 5)
        m[:540], m[770:], m[:, :806], m[:, 1130:] = False, False, False, False
        ac['foco'] = np.maximum(ac['foco'] if ac.get('foco') is not None else 0, m.astype(F32))
        q = Cuadro(ctx, T, reg, ru, pl, cam, base=C, solo=m, **ac)
        q.guarda(os.path.join(CAC, f'{nom}_p{k}.npz'))
        guarda(os.path.join(SAL, f'{nom}_p{k}.jpg'), q.final())


if __name__ == '__main__':
    for nom in sys.argv[2:]:
        if sys.argv[1] == 'objetivo':
            guarda(os.path.join(SAL, nom + '_T.jpg'), CUADROS[nom]()[1])
        elif sys.argv[1] == 'parpadea':
            parpadea(nom)
        elif sys.argv[1] == 'mapas':
            mapas(nom)
        elif sys.argv[1] == 'tiza':
            tiza(nom)
        elif nom in CON_GENTE:
            doble(nom)
        else:
            pinta(nom)
