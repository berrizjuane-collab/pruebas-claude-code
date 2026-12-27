"""bajada.py — por dónde bajan Hilaree Nelson y Jim Morrison: la línea de caída del corredor, sus ejes en el mapa y el viaje de la cámara.

Ejes: z = ladera abajo, hacia quien mira; y = arriba; x = a la derecha del cuadro. En metros. El corredor baja ahí con unos 47 grados de media: se pinta con 48,
liso, y el relieve de alrededor se le arrima.
"""
import numpy as np

import guion as GU

ALFA = np.radians(48.0)
PEND = np.tan(ALFA)
DESDE = (355, -8.0)                                                                      # en qué punto del eje del corredor empieza el plano, y a cuántos metros de él
T0 = GU.c(19)
FASE = .16                                                                               # el salto va un poco antes de la negra: en la negra, los cantos ya muerden
V = 8.4                                                                                  # metros por segundo, por la nieve
SOL = np.array((.74, .60, .32)) / np.linalg.norm((.74, .60, .32))                          # hacia el sol; el mismo de personas/esqui.py
_L = {}


def _ejes(suelo=None):
    if 'O' not in _L:
        import cv2
        import cumbre as CU
        s = suelo or CU.Suelo()
        e = CU.eje()[0]
        z = cv2.GaussianBlur(s.m['z'].astype(np.float32), (0, 0), 5.0)
        h = lambda x, y: float(s.muestra(z, np.array([x]), np.array([y]))[0])
        q = e[min(DESDE[0] + 8, 399)] - e[DESDE[0] - 8]
        x, y = e[DESDE[0], :2] + np.array((q[1], -q[0])) / np.hypot(q[0], q[1]) * DESDE[1]
        a = np.array((x, y, h(x, y)))
        v = None
        for _ in range(224):                                                             # una gota que baja 56 m por el corredor
            g = -np.array((h(x + 1.5, y) - h(x - 1.5, y), h(x, y + 1.5) - h(x, y - 1.5)))
            g /= np.linalg.norm(g)
            v = g if v is None else .92 * v + .08 * g
            v /= np.linalg.norm(v)
            x, y = x + v[0] * .25, y + v[1] * .25
        b = np.array((x, y, h(x, y)))
        d = (b - a)[:2]
        L = np.linalg.norm(d)
        k = np.r_[d / L, 0]
        a[2] += .5 * (PEND * L - (a[2] - b[2]))
        _L.update(O=a, z=k, x=np.array((-k[1], k[0], 0.0)), L=L, rumbo=float(np.degrees(np.arctan2(-k[0], -k[1])) % 360))
    return _L


def al_mundo(p):
    q = _ejes()
    p = np.asarray(p, float)
    return q['O'] + p[..., :1] * q['x'] + p[..., 1:2] * np.array((0, 0, 1.0)) + p[..., 2:] * q['z']


def al_sitio(m):
    q = _ejes()
    d = np.asarray(m, float) - q['O']
    return np.stack([d @ q['x'], d[..., 2], d @ q['z']], -1)


def sol_mapa():
    """acimut y altura del sol de esa tarde"""
    q = _ejes()
    d = SOL[0] * q['x'] + SOL[2] * q['z']
    return float(np.degrees(np.arctan2(d[0], d[1])) % 360), float(np.degrees(np.arcsin(SOL[1])))


def piso(x, z):
    return -PEND * np.asarray(z, float)


def allana(la, ancho=5.0, alla=17.0):
    """el relieve de un metro se rinde al plano por el que bajan"""
    import cumbre as CU
    from base import smooth
    s = la.s
    z = s.m['z']
    c = al_mundo((0, 0, _ejes()['L'] / 2))
    j0, i0 = int((c[0] - CU.X0) / CU.P), int((CU.Y1 - c[1]) / CU.P)
    i, j = np.meshgrid(np.arange(i0 - 60, i0 + 61), np.arange(j0 - 60, j0 + 61), indexing='ij')
    p = al_sitio(np.stack([CU.X0 + (j + .5) * CU.P, CU.Y1 - (i + .5) * CU.P, z[i, j]], -1))
    L = _ejes()['L']
    d = np.hypot(np.maximum(np.abs(p[..., 0]) - ancho, 0), np.maximum(np.abs(p[..., 2] - L / 2) - L / 2, 0))
    n = z.copy()
    n[i, j] += ((piso(p[..., 0], p[..., 2]) - .06 - p[..., 1]) * (1 - smooth(1.0, alla, d))).astype(z.dtype)
    x, y = la.h['Q'][..., 0], la.h['Q'][..., 1]
    k = (np.abs(x - c[0]) < 60).all(1) & (np.abs(y - c[1]) < 60).all(1)
    la.h['Q'][k, :, 2] += s.muestra(n - z, x[k], y[k])
    s.m = {**s.m, 'z': n}


# ---------------------------------------------------------------- quién va por dónde
#          sitio de salida (x, metros de bajada), desfase del ciclo
QUIENES = {0: ((-.4, 7.5), 0.0), 1: ((1.9, .6), .65)}


def ciclo(k, t):
    """en qué momento del ciclo de personas/esqui.py va cada quien"""
    return (t - T0 + FASE + QUIENES[k][1]) % 1.3


def _camino():
    if 'P' not in _L:
        t = np.arange(-1.3, 7.8, 1 / 480)
        f = 2 * np.pi * t / 1.3
        a = np.radians(66.0 * np.tanh(2.3 * np.sin(f)) / np.tanh(2.3))
        x, s = np.cumsum(np.sin(a)) * V / 480, np.cumsum(np.cos(a)) * V / 480
        i0 = int(round(1.3 * 480))
        vm = (s[i0 + int(round(1.3 * 480))] - s[i0]) / 1.3
        x = x - x[i0:i0 + int(round(1.3 * 480))].mean()
        _L['P'] = t, x, s - s[i0], vm
    return _L['P']


def baja(k, t):
    """dónde está quien baja (ejes del sitio)"""
    T, x, s, vm = _camino()
    (x0, s0), de = QUIENES[k]
    u = np.asarray(t, float) - T0 + FASE + de
    a, b = np.interp(u, T, x), np.interp(u, T, s) - vm * (FASE + de)
    b = b + s0
    return np.stack([x0 + a, -np.sin(ALFA) * b, np.cos(ALFA) * b], -1)


def media(t):
    """por dónde va Hilaree, sin los virajes"""
    vm = _camino()[3]
    b = QUIENES[0][0][1] + vm * (t - T0)
    return np.array((0.0, -np.sin(ALFA) * b, np.cos(ALFA) * b))


#          t, distancia a Hilaree, de lado, lente: se la espera, y al final pasa rozando
VIAJE = [(49.4, 14.0, -.20, 27.5), (50.6, 10.2, -.17, 27.5), (52.0, 7.4, -.13, 27.5), (53.2, 5.4, -.10, 27.5), (53.9, 3.9, -.08, 27.5), (54.3, 2.6, -.04, 27.5), (54.6, 1.6, .02, 27.5), (54.9, .8, .05, 27.5)]


def camara(t):
    import raster as RA
    from scipy.interpolate import PchipInterpolator as Pc
    if 'v' not in _L:
        q = np.array(VIAJE)
        _L['v'] = Pc(q[:, 0], np.log(q[:, 1])), Pc(q[:, 0], q[:, 2:])
    d = float(np.exp(_L['v'][0](t)))
    lado, le = _L['v'][1](t)
    u = np.array((lado, -.42, .90))
    p = media(t)
    m = p + (0, .95, .15)
    return RA.CamaraB(1920, 1080, m + u / np.linalg.norm(u) * d, m, float(le), (-.045, .105))


def ojo(cam):
    import mundo as MU
    return MU.Ojo(cam.W, cam.H, al_mundo(cam.o), al_mundo(cam.mira), 2 * np.degrees(np.arctan(18 / cam.lente)), (-cam.corr[0], cam.corr[1] * cam.W / cam.H))
