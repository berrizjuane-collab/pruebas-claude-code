"""fondos.py — lo que hay detrás de la gente: cielo y sierras de verdad, vistas desde el sitio exacto y hacia el rumbo exacto.

El relieve es el de Copernicus. El color (hora, bruma, nieve) es pintura.
"""
import numpy as np

import relieve as R
import superficie as S
from base import F32, Ctx, blur, lum, mix, ramp, smooth

c_ = lambda *a: np.array(a, F32)


def vista(W, H, donde, az, pend, hfov, desv=(0.0, 0.0), dmax=110000.0, salta=350.0):
    """cámara en (lon, lat, altura) que mira al azimut az con la inclinación pend (grados). salta: se adelanta unos metros para no chocar con
    la propia arista, que se modela aparte; a la distancia de las sierras no se nota"""
    a, p = np.radians(az), np.radians(pend)
    x, y = R.utm(donde[0], donde[1])
    x, y = x + salta * np.sin(a), y + salta * np.cos(a)
    donde = (*(float(q) for q in R.geo(x, y)), donde[2])
    lon, lat = R.geo(x + 5000 * np.sin(a), y + 5000 * np.cos(a))
    return S.Vista(W, H, donde, (float(lon), float(lat), donde[2] + 5000 * np.tan(p)), hfov, dmax, desv)


def cielo(v, tramos, seed=8, vaiven=1.0, sol=None, halo=(255, 226, 190), fuerza=.5):
    """tramos: [(elevación en grados, color)…]. El color sube y baja en bandas anchas, como lo mezclaría un pincel grande"""
    g = Ctx(v.W, v.H, seed)
    el = np.degrees(np.arcsin(v.ray[..., 2])).astype(F32)
    k = (tramos[-1][0] - tramos[0][0]) / 30.0
    q = el + vaiven * k * (3.2 * (g.fbm(2.0, 3, .45, 2.2) - .5) + 1.6 * (g.fbm(7, 3, .35, 2.4) - .5))
    T = ramp(tramos, q)
    if sol:
        a, e = np.radians(sol[0]), np.radians(sol[1])
        d = v.ray @ np.array((np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)))
        T = mix(T, c_(*halo), (fuerza * np.exp((d - 1) * 26))[..., None].astype(F32))
    T = T * (1 + .05 * (g.fbm(5, 3, .5, 2.0) - .5) * 2)[..., None]
    return np.clip(T, 0, 255).astype(F32)


def sierras(v, sol, nieve, roca, aire, vis=52000.0, cota=(5000, 5900), seed=4, niebla=None, contraste=1.0):
    """las montañas lejanas. nieve, roca: (sombra, luz); aire: color de la bruma; niebla: (altura, espesor, color) que llena los valles"""
    g = Ctx(v.W, v.H, seed)
    l = v.lejos(*sol)
    D = v.D
    l = smooth(.16, .72, l + .10 * (g.fbm(60, 3) - .5))
    l = np.clip(.5 + (l - .5) * contraste, 0, 1)
    b = R.malla()
    gy, gx = np.gradient(b, R.PASO)
    import cv2
    u, w = ((v.x - R.X0) / R.PASO - .5).astype(F32), ((R.Y1 - v.y) / R.PASO - .5).astype(F32)
    pe = cv2.remap(np.hypot(gx, gy).astype(F32), u, w, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    ni = smooth(cota[0], cota[1], v.z + 420 * (g.fbm(22, 3) - .5)) * smooth(1.55, .75, pe + .30 * (g.fbm(70, 2) - .5))
    N = mix(c_(*nieve[0]), c_(*nieve[1]), l[..., None])
    C = mix(c_(*roca[0]), c_(*roca[1]), l[..., None]) * (.86 + .28 * g.fbm(40, 3))[..., None]
    C = mix(C, N, ni[..., None])
    t = 1 - np.exp(-np.clip(D - 1500, 0, None) / vis)
    C = mix(C, c_(*aire), (t * .94)[..., None].astype(F32))
    if niebla:
        k = smooth(niebla[0] + niebla[1], niebla[0] - niebla[1], v.z + 500 * (g.fbm(9, 4, .6, 1.8) - .5)) * smooth(2000, 9000, D)
        C = mix(C, c_(*niebla[2]), (.92 * k)[..., None])
    return C.astype(F32), D > 0


def caida(v):
    """rumbo del pincel en las sierras: la línea de máxima pendiente, en pantalla"""
    b = R.malla()
    gy, gx = np.gradient(blur(b, 1.5), R.PASO)
    import cv2
    u, w = ((v.x - R.X0) / R.PASO - .5).astype(F32), ((R.Y1 - v.y) / R.PASO - .5).astype(F32)
    m = lambda a: cv2.remap(a.astype(F32), u, w, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    p = np.hypot(gx, gy) + 1e-6
    vx, vy, pe = m(-gx / p), m(gy / p), m(p)
    t = np.stack([vx, vy, -pe], -1) @ v.M
    r = v.ray @ v.M
    r = r / r[..., 2:3]
    return np.where((v.D > 0) & (pe > .15), np.arctan2(-(t[..., 1] - r[..., 1] * t[..., 2]), t[..., 0] - r[..., 0] * t[..., 2]), np.nan).astype(F32)


def suave(ru, r):
    """el mismo rumbo, promediado con sus vecinos: las laderas lejanas se leen por planos y no hebra a hebra"""
    ok = np.isfinite(ru)
    q = np.where(ok, ru, 0)
    a = blur((np.cos(2 * q) * ok).astype(F32), r), blur((np.sin(2 * q) * ok).astype(F32), r)
    return np.where(ok, .5 * np.arctan2(a[1], a[0]), np.nan).astype(F32)


ANTECIMA = (76.5650, 35.8136, 8029.6)
CUMBRE = (76.5661, 35.8118, 8052.6)
ARISTA = (76.5657, 35.8126, 8034.0)


def cruce(W, H):
    """1957: desde la arista, hacia el estenordeste, al caer la tarde (la misma cámara de personas/cruce.py)"""
    v = vista(W, H, ARISTA, 62, -4.66, 39.96, (0, -.0185))
    T = cielo(v, [(-3.6, (232, 192, 168)), (-1.8, (216, 186, 182)), (.8, (160, 168, 190)), (4, (104, 138, 178)), (9, (62, 100, 154)), (14, (40, 74, 128))], 8, 1.2)
    M, s = sierras(v, (283, 9), ((88, 114, 164), (250, 210, 182)), ((60, 64, 96), (188, 130, 112)), (190, 180, 190), 60000)
    T[s] = M[s]
    reg = np.where(s, 3 if False else 4, 0).astype(np.uint8)
    return T, reg, caida(v)


def cima57(W, H):
    """la cima al atardecer, de espaldas al sol: la sombra de la Tierra sube por el este y encima queda la franja rosada (la misma cámara de personas/cumbre.py)"""
    v = vista(W, H, CUMBRE, 62, -3.78, 28.84, (.105, 0))
    T = cielo(v, [(-3.4, (86, 98, 150)), (-2.4, (98, 100, 154)), (-1.2, (138, 112, 154)), (.2, (196, 132, 146)), (1.7, (204, 150, 152)), (3.2, (140, 134, 170)), (5.2, (86, 110, 162))], 12, .8)
    M, s = sierras(v, (292, 4), ((50, 66, 120), (114, 121, 172)), ((34, 41, 82), (80, 77, 122)), (92, 100, 152), 34000, contraste=1.1)
    T[s] = M[s]
    return T, np.where(s, 4, 0).astype(np.uint8), suave(caida(v), 7)


def cima84(W, H):
    """la misma cima y el mismo rumbo, veintisiete años después, a plena luz"""
    v = vista(W, H, CUMBRE, 62, -3.78, 28.84, (.105, 0))
    T = cielo(v, [(-3.4, (206, 218, 226)), (-2.0, (188, 208, 222)), (.2, (142, 178, 208)), (2.6, (92, 140, 186)), (5.2, (58, 104, 160))], 14, 1.0)
    M, s = sierras(v, (120, 40), ((112, 140, 178), (240, 242, 240)), ((70, 78, 98), (162, 146, 134)), (178, 198, 214), 42000)
    T[s] = M[s]
    return T, np.where(s, 4, 0).astype(np.uint8), caida(v)


def _arista(W, H):
    """desde el Rocky Summit hacia el sudeste (140°): el Gasherbrum IV en medio. La arista de los últimos 256 m se modela aparte (personas/arista.py)"""
    return vista(W, H, ANTECIMA, 140, -.32, 70.0, (0, -.035))


def arista88(W, H):
    """invierno, tormenta: apenas se adivinan los Gasherbrum"""
    v = _arista(W, H)
    T = cielo(v, [(-6, (150, 166, 182)), (-1, (142, 160, 178)), (4, (112, 134, 158)), (11, (78, 101, 130)), (22, (48, 68, 98))], 21, 2.2)
    M, s = sierras(v, (262, 20), ((104, 126, 154), (176, 192, 206)), ((70, 86, 112), (112, 124, 142)), (142, 160, 178), 10500, contraste=.8)
    T[s] = M[s]
    return T, np.where(s, 4, 0).astype(np.uint8), caida(v)


def arista13(W, H):
    """invierno, el sol a punto de irse: la luz pega de lleno en la cara oeste del Gasherbrum IV"""
    v = _arista(W, H)
    T = cielo(v, [(-7, (150, 122, 150)), (-2.5, (214, 152, 146)), (1.0, (226, 162, 140)), (4.5, (194, 150, 160)), (9, (130, 130, 168)), (15, (78, 98, 150)), (24, (40, 62, 112))], 22, 1.6)
    M, s = sierras(v, (258, 7), ((86, 84, 140), (255, 186, 128)), ((72, 58, 98), (226, 124, 78)), (206, 150, 148), 46000, contraste=1.15)
    T[s] = M[s]
    return T, np.where(s, 4, 0).astype(np.uint8), caida(v)


def glaciares():
    """sobre el relieve grueso: dónde hay glaciar (0..1) y las franjas de morrena, que corren paralelas a las orillas del valle"""
    import cv2
    b = R.malla()
    gy, gx = np.gradient(blur(b, 2.0), R.PASO)
    pe = np.hypot(gx, gy)
    m = ((pe < .15) & (b > 3600) & (b < 5700)).astype(np.uint8)
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5) * R.PASO
    g = Ctx(b.shape[1], b.shape[0], 77)
    d_ = blur(d.astype(F32), 4.0)                                              # sin recodos donde se encuentran dos orillas
    q = (d_ + 210 * (g.fbm(10, 3) - .5)) / 270.0
    n, x = np.floor(q).astype(int), q % 1.0
    r = np.random.default_rng(12)
    an, ce, ne = r.uniform(.10, .33, 200), r.uniform(.35, .65, 200), r.uniform(.22, 1.0, 200)      # cada morrena, de su ancho y de su negrura
    k = np.clip(n, 0, 199)
    f = ne[k] * smooth(an[k], an[k] * .35, np.abs(x - ce[k])) * (.80 + .5 * smooth(.38, .60, g.fbm(9, 3)))
    f = np.maximum(f, smooth(230, 70, d + 120 * (g.fbm(30, 3) - .5)))                 # las orillas son de piedra
    return blur(m.astype(F32), 1.2), np.clip(f, 0, 1).astype(F32), blur(b, 6.0)


def vuelo22(W, H):
    """2022: por encima de la cima, hacia el sudoeste (222°): Concordia, donde se juntan los glaciares, y el Masherbrum al fondo"""
    import cv2
    v = vista(W, H, (76.5650, 35.8110, 8260.0), 222, -11.0, 64.0, (0, -.02), salta=0.0)
    T = cielo(v, [(-4, (206, 220, 228)), (-1, (182, 208, 224)), (4, (118, 166, 208)), (12, (60, 110, 172)), (26, (28, 66, 130))], 31, 1.3)
    M, s = sierras(v, (150, 52), ((96, 128, 180), (250, 249, 243)), ((52, 58, 90), (154, 142, 140)), (170, 194, 216), 46000, cota=(4300, 5250), contraste=1.15)
    m, f, _ = glaciares()
    u, w = ((v.x - R.X0) / R.PASO - .5).astype(F32), ((R.Y1 - v.y) / R.PASO - .5).astype(F32)
    r = lambda a: cv2.remap(a, u, w, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    m, f = r(m), r(f)
    l = v.lejos(150, 52)
    g = Ctx(W, H, 78)
    hie = mix(c_(168, 192, 212), c_(234, 239, 240), np.clip(.55 + 1.5 * (g.fbm(40, 4, .35, 2.4) - .5), 0, 1)[..., None])
    G = mix(hie, c_(116, 110, 114), (.88 * smooth(.10, .85, f + .22 * (g.fbm(70, 3) - .5)))[..., None]) * (.74 + .34 * smooth(.35, .85, l))[..., None]
    G = mix(G, c_(170, 194, 216), (.9 * (1 - np.exp(-np.clip(v.D - 1500, 0, None) / 46000)))[..., None])
    M = mix(M, G, (smooth(.35, .75, m) * s)[..., None])
    T[s] = M[s]
    ru = caida(v)
    # en el glaciar, el pincel sigue las franjas
    q = blur(np.where(s, f, 0), 1.6)
    gy, gx = np.gradient(q)
    ru = np.where((m > .5) & s & (np.hypot(gx, gy) > .004), np.arctan2(gx, -gy), ru)
    return T, np.where(s, 4, 0).astype(np.uint8), ru.astype(F32)


if __name__ == '__main__':
    import sys, time
    import cv2
    t = time.time()
    T, reg, ru = globals()[sys.argv[1]](1920, 1080)
    cv2.imwrite(f'../salida/fondo_{sys.argv[1]}.jpg', np.clip(T, 0, 255)[..., ::-1].astype(np.uint8), [1, 92])
    print(round(time.time() - t, 1), 's')
