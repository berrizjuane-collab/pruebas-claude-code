"""sitio.py — el punto del corredor donde se ve a Reiss y a Luchsinger: sus ejes en el mapa, el sol de esa tarde y el viaje de la cámara.

Ejes del sitio: z = cuesta arriba, hacia quien mira; y = arriba; x = a la derecha del cuadro. En metros.
"""
import numpy as np

PEND = np.tan(np.radians(47.0))
_L = {}
SITIO, RUMBO = 346, 123.0                                                                # en qué punto del eje del corredor están y hacia dónde sube la ladera ahí
SOL_ = (243, 31)                                                                         # acimut y altura: media tarde


def al_mundo(p):
    """de los ejes del sitio a metros UTM"""
    import cumbre as CU
    if 'O' not in _L:
        _L['O'] = CU.eje()[0][SITIO]
    a = np.radians(RUMBO)
    z = np.array((np.sin(a), np.cos(a), 0.0))
    p = np.asarray(p, float)
    return _L['O'] + p[..., :1] * np.array((-z[1], z[0], 0)) + p[..., 1:2] * np.array((0, 0, 1.0)) + p[..., 2:] * z


def hacia_el_sol():
    a, e, r = np.radians(SOL_[0]), np.radians(SOL_[1]), np.radians(RUMBO)
    d = np.array((np.sin(a), np.cos(a)))
    z = np.array((np.sin(r), np.cos(r)))
    return np.array((d @ (-z[1], z[0]) * np.cos(e), np.sin(e), d @ z * np.cos(e)))


def al_sitio(q):
    """de metros UTM a los ejes del sitio"""
    al_mundo((0, 0, 0))
    a = np.radians(RUMBO)
    z = np.array((np.sin(a), np.cos(a), 0.0))
    d = np.asarray(q, float) - _L['O']
    return np.stack([d @ np.array((-z[1], z[0], 0)), d[..., 2], d @ z], -1)


def piso(x, z):
    return PEND * np.asarray(z, float)


#            t,      ojo,                mira,            lente: cae desde lo alto de la aguja y se queda a dos metros
VIAJE = [(26.0, (-5.0, 54.0, 9.0), (.2, -3.4, -3.2), 40), (27.15, (-4.6, 50.0, 8.4), (.2, -3.4, -3.2), 40), (28.05, (-2.2, 13.0, 3.2), (.1, -2.4, -2.6), 36), (28.75, (-1.15, 2.75, .95), (.10, -1.15, -1.90), 32),
         (30.2, (-.98, 2.22, .74), (.10, -1.15, -2.05), 32), (32.4, (-1.0, 2.10, .74), (.16, -.98, -2.05), 32), (33.0, (-.96, 1.96, .78), (.10, -.80, -1.80), 32), (33.8, (-.52, 1.24, .70), (-.22, -.12, -1.00), 32), (34.1, (-.47, 1.18, .67), (-.22, -.09, -1.00), 32)]


def camara_suizos(t):
    from scipy.interpolate import PchipInterpolator as Pc
    if 'v' not in _L:
        T = np.array([k[0] for k in VIAJE])
        C = np.array([[*np.asarray(k[1], float), *np.asarray(k[2], float), k[3]] for k in VIAJE])
        fin = np.array((-1.05, 2.1, .75))                                                 # la caída, en escala logarítmica: rápida lejos, suave al llegar
        d = C[:, :3] - fin
        r = np.linalg.norm(d, axis=1)
        _L['v'] = Pc(T, C[:, :3]), Pc(T, C[:, 3:6]), Pc(T, C[:, 6]), Pc(T, np.log(r + .6)), Pc(T, d / r[:, None]), fin
    a, m, l, lr, di, fin = _L['v']
    if t < 28.75:
        u = di(t)
        o = fin + u / np.linalg.norm(u) * (np.exp(lr(t)) - .6)
    else:
        o = a(t)
    return dict(ojo=tuple(float(x) for x in o), mira=tuple(float(x) for x in m(t)), lente=float(l(t)), corr=(0.0, 0.0))
