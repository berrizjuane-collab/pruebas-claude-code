"""comun.py — lo que comparten todas las figuras: plantar un cuerpo por la cabeza, manos, gorro, cuerda y un rostro con barba. Viene de videos-ochomiles/makalu/."""
from alpinista import *
from cara import *
from pelo import cuero, melena
import ropa as HZ

F_ = 'macrodetails/'
lados = lambda q, w: {q % 'l': w, q % 'r': w}

def mano(c, p, l, curva=(16, 22, 14), abre=(6, 7, 1, -5, -10), pulgar=(-6, 8, 6)):
    d, rep, _ = dedos(c, l, {k: tuple(np.array(curva) * (1 + .08 * (k - 3))) for k in (2, 3, 4, 5)}, abre=abre, pulgar=pulgar)
    p.update(d)
    return rep


def gorro3(c, q, col):
    """lana gruesa de ocho cabos, con su vuelta"""
    d = 0.018
    lana = K.material('gorro', col, 0.95, brillo=0.08, relieve=((420, 0.0018), (110, 0.0022)), tinte=0.20, pelusa=0.5)
    casquete(c, lana, 2, baja=-0.10, frente=0.44, holgura=0.012, canal=0.0021, nuca=0.30, sub=2,
             bulto=lambda az, el: 0.0085 * ss(0.44 * max(0, np.cos(az)) ** 1.1 - 0.10 + 0.34, 0.44 * max(0, np.cos(az)) ** 1.1 - 0.10 + 0.28, el) + 0.016 * np.exp(-((el - 1.40) / 0.45) ** 2) + 0.004 * np.sin(3 * az + 2) * (el > .5))


def rostro_h(c, q, mira=None, baja=0.0, escarcha=0.0):
    """la cabeza entera, ya posada; con barba si s["vello"] lo pide"""
    s = QUIEN[q]
    d = ojo_ref(c) - np.array((0.031, 0.8115, 0.120))
    malla = cara(c, zona=lambda V: (V[:, 1] > 0.60 + d[1]) & (np.abs(V[:, 0]) < 0.16), arruga=arrugas(c, q, s.get('edad', 1.0), seed=len(q)), labio=s.get('boca'), **s['piel'])
    boca(c)
    ojo(c, mira, s['iris'], baja)
    ba = lambda v: K.barba(v - d * (0, 1, 1), s.get('boca'))
    lado = lambda v: 0.18 + (0.5 * ss(0.741, 0.747, v[:, 1] - d[1]) * ss(0.045, 0.030, np.abs(v[:, 0])) if s.get('boca') else 0)      # el bigote se peina hacia fuera
    abajo = lambda v: np.c_[np.sign(v[:, 0]) * lado(v), np.full(len(v), -1.0), np.full(len(v), 0.30)]
    k, lar, pe = s['vello']
    r = np.random.default_rng(3)
    G = r.normal(size=(9, 3)) * 130
    f = r.random(9) * 6.28
    calva = lambda v: ss(-1.5, 1.0, np.sin(v @ G.T + f).sum(1))                               # ninguna barba de expedición es pareja
    K.pelo('barba', c, malla, lambda v: ba(v - (0, 0.006, 0) * (v[:, 1:2] < 9)) * (0.55 + 0.45 * calva(v)), 2.4e6 * k, lar, abajo, 0.00007, pe, 1, 0.42)
    K.pelo('sienes', c, malla, lambda v: cuero(c)(v) * (v[:, 1] < d[1] + 0.90), 1.6e6, 0.013, lambda v: np.c_[np.sign(v[:, 0]) * 0.1, np.full(len(v), -0.7), np.full(len(v), -0.7)], 0.00008, tuple(0.8 * x for x in pe), 1, 0.25)
    cejas(c, malla, tuple(0.8 * x for x in pe), grueso=0.0031, dens=1.5e6, largo=0.0088)
    if escarcha:
        K.pelo('escarcha', c, malla, lambda v: ba(v) * ss(0.045, 0.012, np.abs(v[:, 0])) * ss(0.715, 0.745, v[:, 1] - d[1]), 3.0e6 * escarcha, 0.55 * lar, abajo, 0.00012, (0.62, 0.66, 0.74), 5, 0.6)
    return malla
