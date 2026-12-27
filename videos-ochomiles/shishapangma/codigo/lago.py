"""lago.py — los dos cuadros de siempre: la orilla norte del Paiku Tso, arriba, y lo que el agua devuelve, abajo.

La cámara está dentro del lago y mira a la orilla (rumbo 345°, los cerros de verdad que hay detrás). El agua no refleja eso: refleja lo que queda a la espalda
de quien mira, el macizo, a 60 km y en el rumbo contrario (165,8°). Es lo que está viendo la gente de la orilla.
"""
import os
import sys

import cv2
import numpy as np

import agua as AG
import fondos as FO
import motor as MO
import vista as V
from base import F32, Ctx, blur, lum, mix, smooth

SS, U, CACHE = MO.SS, MO.U, MO.CACHE
c_ = lambda *a: np.array(a, F32)
HOR, F_ = 404.0, 1873.0

LUZ = dict(
    noche=V.dia((300, 26), (196, 214, 246), (52, 80, 150), (8, 20, 60), (44, 74, 142), (40, 66, 130), 110, nieve=.12),
    alba=V.dia((66, 9), (255, 188, 144), (84, 104, 182), (18, 38, 108), (230, 176, 166), (152, 142, 188), 105, nieve=.12),
    dia=V.dia((292, 15), (255, 214, 166), (92, 116, 186), (26, 58, 140), (196, 196, 214), (158, 166, 206), 110, nieve=.12),
    norte=V.dia((66, 10), (255, 200, 152), (92, 112, 180), (20, 46, 122), (222, 200, 200), (150, 154, 196), 60, nieve=.0),
)


def _guarda(f, hace):
    f = f'{CACHE}{f}.npz'
    if not os.path.exists(f):
        os.makedirs(CACHE, exist_ok=True)
        np.savez(f, **hace())
    d = np.load(f)
    return {k: d[k] for k in d.files}


def macizo(luz='noche'):
    """el Shishapangma desde la orilla, derecho: boceto, regiones y rumbo del pincel"""
    def f():
        s = V.Sitio(**V.SITIOS['lago'])
        T, reg, ru = V.pinta_objetivo(s, LUZ[luz])
        return dict(T=T, reg=reg, ru=ru, Z=s.Z, D=s.D, ni=s.ni.astype(F32))
    return _guarda(f'mac_{luz}', f)


def cerros():
    """la orilla norte"""
    def f():
        T, reg, ru = V.pinta_objetivo(V.Sitio((28.876, 85.628, 1.2), 345, 2 * np.degrees(np.arctan(960 / F_)), W=1920, H=540, hor=HOR, dmin=60), LUZ['norte'])
        return dict(T=T, reg=reg, ru=ru)
    return _guarda('cerros', f)


def hundido(luz='noche'):
    """el macizo tal como lo tiene el agua: del revés, las lomas de la estepa hundidas en azul y el hielo encendido. (540, 1920, 3), la fila 0 en la orilla"""
    m = macizo(luz)
    T, reg = m['T'], m['reg']
    s = blur((np.where(m['D'] > 38000, smooth(5450, 5950, m['Z'] + 260 * (m['ni'] - .5)), 0) * (m['D'] > 0)).astype(F32), 1.6)
    sierra, loma = s[..., None], (blur((m['D'] > 0).astype(F32), 1.2) * (1 - s))[..., None]
    y = (np.arange(540, dtype=F32) / 540)[:, None, None]                       # 0 arriba, 1 en la orilla
    l = lum(T)[..., None]
    hondo = {'noche': c_(10, 26, 70), 'alba': c_(20, 36, 92), 'dia': c_(18, 48, 108)}[luz]
    k = {'noche': (.86, .20), 'alba': (.70, .34), 'dia': (.58, .46)}[luz]
    T = mix(T, hondo * (.62 + .60 * l / 120) , loma * k[0])                     # las lomas se apagan hasta quedar en agua honda
    T = mix(T, np.clip(T * 1.10 + 8, 0, 255), sierra * .8)
    A = T[::-1]
    d = (np.arange(540, dtype=F32) / 540)[:, None, None]
    A = A * c_(.88, .94, 1.02) * (1 - .10 * d) + hondo * (.05 + .14 * d)
    return np.clip(A, 0, 255).astype(F32)


NIVEL = [(40, 150, None, 9.0), (21, 105, 13, 8.0), (11.5, 84, 12.5, 7.0), (6.6, 64, 12.5, 6.0), (4.2, 56, 16, 5.0)]


def aguas(nombre='agua_noche', A=None):
    """las pinceladas del lago. Se pintan una vez, con el macizo dentro, y ya son siempre las mismas"""
    f = f'{CACHE}v_{nombre}.npz'
    if not os.path.exists(f):
        A = hundido('noche') if A is None else A
        R, C = FO.pinta_agua(A, mano=NIVEL)
        l = lum(A)
        vivo = blur((np.abs(l - blur(l, 9)) > 5).astype(F32), 5) > .12              # donde hay hielo y roca, una mano más, menuda
        R2, _ = FO.pinta_agua(A, seed=10, base=C, mano=[(2.9, 40, 11, 4.4)], solo=vivo)
        FO.guarda(nombre, MO.junta(R, dict(R2, fase=np.full(len(R2['cnt']), 6, np.uint8))))
    return FO.trazos(nombre)


def orilla_t(exr=None):
    """el boceto de la orilla: cielo, cerros, estepa, tienda y yaks. → T, regiones, rumbo, planos {cielo, cerro, suelo, tienda, yaks}"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'personas'))
    import revela
    def f():
        q = cerros()
        T, reg, ru = q['T'].copy(), q['reg'].copy(), q['ru'].copy()
        C, I, Z = revela.lee(exr or f'{CACHE}campo_p.exr')
        C, I = C[:540], I[:540]
        al = np.clip(C[..., 3:4], 0, 1)
        col = revela.tono(np.where(al > .02, C[..., :3] / np.maximum(al, .02), 0), 1.30)
        y, x = np.mgrid[0:540, 0:1920].astype(F32)
        lej = np.clip(np.exp(-(y - HOR) / 9.0), 0, 1)[..., None] * (I == 9)[..., None]
        col = mix(col, c_(150, 136, 146), .62 * lej)                            # la estepa se pierde en el aire
        T = T * (1 - al) + col * al
        pl = np.zeros((540, 1920), np.uint8)
        pl[reg > 0] = 1
        m = al[..., 0] > .5
        pl[m & (I == 9)] = 2
        pl[m & np.isin(I, (10, 11, 12))] = 3
        pl[m & (I > 0) & (I < 9)] = 4
        reg[m & (I == 9)] = 5
        reg[m & (I != 9)] = 3
        ru[m] = np.nan
        ru[m & (I == 9)] = -.03
        return dict(T=np.clip(T, 0, 255).astype(F32), reg=reg.astype(np.uint8), ru=ru.astype(F32), pl=pl, I=I.astype(np.uint8))
    return _guarda('orilla_t', f)


FINA = ((3.0, 40, 9.5), (2.0, 30, 8.0), (1.45, 22, 7.0))


def orilla():
    """la orilla pintada: trazos de cielo, cerros y suelo por un lado; y la tienda con sus yaks, aparte y más fina, por otro"""
    q = orilla_t()
    T, reg, ru, pl = q['T'], q['reg'], q['ru'], q['pl']
    if not os.path.exists(f'{CACHE}v_orilla.npz'):
        # debajo de la tienda y de los yaks se pinta campo: luego se ponen encima
        c = cerros()
        f = np.where((pl >= 3)[..., None], 0, 1).astype(np.uint8)
        hueco = cv2.dilate((pl >= 3).astype(np.uint8), np.ones((5, 5), np.uint8))
        T0 = T.copy()
        alto = hueco.astype(bool) & (np.arange(540)[:, None] < HOR)
        T0[alto] = c['T'][alto]
        bajo = hueco.astype(bool) & ~alto
        T0 = np.where(bajo[..., None], cv2.inpaint(np.clip(T0, 0, 255).astype(np.uint8), bajo.astype(np.uint8), 5, cv2.INPAINT_TELEA).astype(F32), T0)
        reg0 = np.where(alto, c['reg'], np.where(bajo, 5, reg)).astype(np.uint8)
        ru0 = np.where(alto, c['ru'], np.where(bajo, -.03, ru)).astype(F32)
        R, C = FO.pinta(T0, reg0, ru0, seed=5, foco=(pl == 2), punta=((2.4, 30, 9),))
        FO.guarda('orilla', R, C)
    if not os.path.exists(f'{CACHE}v_tienda.npz'):
        C = FO.cuadro('orilla').astype(F32)
        m = cv2.dilate((pl >= 3).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        R, C = FO.pinta(T, np.where(m, 3, reg).astype(np.uint8), np.where(m, np.nan, ru).astype(F32), seed=8, mano=[(9.5, 62, None), (5.6, 50, 9.0)], base=C, solo=m, foco=m, punta=FINA)
        FO.guarda('tienda', R, C)
    return FO.trazos('orilla'), FO.trazos('tienda')


def linea(a=0.0, b=1920.0, y=540.0, seed=7, n=5, col=(236, 238, 240), alto=5.0, seco=.34):
    """la orilla: un trazo blanco de lado a lado, dado con varias cerdas"""
    r = np.random.default_rng(seed)
    k = 40
    x = np.linspace(0, 1, k)[None]
    P = np.zeros((n, k, 2), F32)
    of = np.linspace(-1, 1, n) * alto * .42
    P[..., 0] = a + (b - a) * x + r.normal(0, 6, (n, 1))
    on = sum(np.sin(x * (3 + 4 * j) + r.uniform(0, 6.28, (n, 1))) / (1 + j) for j in range(3)) * .55
    P[..., 1] = y + of[:, None] + on + .5 * np.sin(x * 19 + 1)
    return MO.registro(P, r.uniform(.42, .70, n) * alto, np.clip(c_(*col) * r.uniform(.88, 1.03, (n, 1)), 0, 255), seco=seco, seed=seed)


def humo(C, x0, y0, t=0.0, n=64, alto=150, seed=6, col=(222, 214, 224), fuerza=.42):
    """el humo del hogar: barridos cortos y casi secos que suben derechos y el viento tumba hacia la izquierda"""
    r = np.random.default_rng(seed)
    k = 14
    s = np.linspace(0, 1, k)[None]
    vida = r.uniform(5.0, 8.0, (n, 1))
    b = ((r.random((n, 1)) + t / vida) % 1.0)                                   # cada barrido va subiendo, y cuando se deshace vuelve a nacer abajo
    L = (.10 + .13 * b) * r.uniform(.6, 1.3, (n, 1))
    u = b * .92 + s * L
    fa = r.uniform(-1, 1, (n, 1))
    eje = lambda u: x0 - 190 * u ** 1.7 + 10 * np.sin(4.2 * u - .9 * t) * u
    P = np.zeros((n, k, 2), F32)
    P[..., 0] = eje(u) + fa * (2 + 46 * u ** 1.1) + 4 * np.sin(9 * u + fa * 5 - 1.3 * t) * u
    P[..., 1] = y0 - alto * u ** .88 + 14 * u * fa * np.sin(3 * u + fa * 4)
    b1 = b[:, 0]
    m = P[:, k // 2]
    cie = AG.muestrea(C, (m[:, 0] * SS).astype(F32), (np.maximum(m[:, 1], 0) * SS).astype(F32))      # humo: el mismo cielo, un poco más claro
    viva = np.clip(b1 / .06, 0, 1) * np.clip((1 - b1) / .30, 0, 1)
    R = MO.registro(P, (1.6 + 6.5 * b1) * r.uniform(.6, 1.3, n), np.clip(mix(cie, c_(*col), (fuerza * viva * (1 - .55 * b1) * r.uniform(.7, 1.2, n))[:, None]), 0, 255), seco=np.clip(.62 + .20 * b1, 0, .9), seed=seed)
    return MO.toma(R, np.nonzero(viva > .02)[0])
