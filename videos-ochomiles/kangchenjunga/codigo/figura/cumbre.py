"""cumbre.py — la cima desde arriba. Han subido muchos, en muchos años; todas las huellas se acaban en la misma línea.

    python3 cumbre.py lisa|huellas 1920 SALIDA.exr [muestras]

Las huellas son una imagen de lo que cuenta la web («la mayoría se detiene…»), no un recuento.
"""
import sys

import baile as BA
from baile import *
from equipo import _mat
from piezas import pases

OJO, MIRA, LENTE = np.array((-.9, -11.2, 6.6)), np.array((.10, .60, -1.45)), 34
CIMA, ALTO = np.array((.15, 1.75)), .0
LINEA = 1.75                                                                       # a cuántos pasos de lo más alto se queda todo el mundo


def alto(x, y):
    """la última nieve: un lomo que viene del oeste, otro que se va al este, y tres vertientes"""
    x, y = np.asarray(x, float) - CIMA[0], np.asarray(y, float) - CIMA[1]
    r = np.hypot(x, y) + 1e-9
    a = np.arctan2(y, x)
    lomo = np.cos(a - np.radians(8)) ** 2 * (np.abs(np.cos(a - np.radians(8))) ** 3)
    otro = np.clip(np.cos(a - np.radians(-118)), 0, 1) ** 6                                # y el espolón por el que se llega
    cae = .52 + .46 * (1 - lomo) - .20 * otro + .08 * np.cos(3 * a - .6)
    s = np.sqrt(r * r + .16) - .4
    return -cae * s - .010 * s ** 2


def linea(a):
    """el borde de lo que no se pisa, en metros desde la cima, según hacia dónde se mire"""
    return LINEA * (1 + .10 * np.sin(2 * a + 1) + .07 * np.sin(3 * a + 2.2) + .035 * np.sin(7 * a))


def rutas():
    """[(año, [(x, y, rumbo, pie)…])]: cada cordada llega por donde puede, y se para en la línea"""
    g = np.random.default_rng(1955)
    out = []
    #        ángulo por donde llegan (desde la cima), desde cuán lejos, curva
    for k, (a0, r0, cu) in enumerate([(-118, 9.4, .10), (-172, 8.6, -.22), (-52, 9.4, .20), (-100, 9.6, -.16), (-146, 9.0, .20), (-74, 9.6, -.10), (-20, 8.8, -.25), (-132, 9.4, -.12), (-88, 9.6, .12)]):
        a0 = np.radians(a0)
        L = []
        r1 = linea(a0 + cu * .0) + g.uniform(.10, .30)
        n = int((r0 - r1) / .36)
        for i in range(n + 1):
            q = i / n
            r = r0 + (r1 - r0) * q
            a = a0 + cu * np.sin(np.pi * (1 - q) * .5) * (1 - q)
            L.append((r, a))
        pas = []
        P = np.array([(CIMA[0] + r * np.cos(a), CIMA[1] + r * np.sin(a)) for r, a in L])
        T_ = np.gradient(P, axis=0)
        for i, (p, t) in enumerate(zip(P, T_)):
            t = t / np.linalg.norm(t)
            s = 1 if i % 2 else -1
            pas.append((*(p + np.array((-t[1], t[0])) * s * .105 + g.normal(0, .018, 2)), float(np.arctan2(t[1], t[0]) + s * -.12 + g.normal(0, .06)), s))
        # al llegar, juntan los pies
        t = T_[-1] / np.linalg.norm(T_[-1])
        for s in (-1, 1):
            pas.append((*(P[-1] + t * .20 + np.array((-t[1], t[0])) * s * .12), float(np.arctan2(t[1], t[0]) - s * .14), s))
        out.append((k, pas))
    return out


def nieve_(mat, con):
    x, y = np.meshgrid(np.linspace(-13, 13, 2000), np.concatenate([np.linspace(-6.6, 3.6, 1160), np.linspace(3.62, 9, 120)]))
    p = np.stack([x, y, 0 * x], -1).reshape(-1, 3)
    import cv2
    g = np.random.default_rng(8848)

    def ru(f, k, e=(1, 1, 1)):                                                       # ruido cúbico: sin costuras
        cx, cy = 1 / (f * e[0]), 1 / (f * e[1])
        q = g.random((int(17 / cy) + 6, int(28 / cx) + 6)).astype('f4')
        return cv2.remap(q, ((x + 13.1) / cx + 1.5).astype('f4'), ((y + 6.7) / cy + 1.5).astype('f4'), cv2.INTER_CUBIC) * 2 - 1
    z = alto(x, y) + .15 * ru(.45, 3) + .060 * ru(1.2, 5, (1, 1.8, 1)) + .040 * np.abs(ru(2.4, 8, (.55, 1.9, 1))) + .012 * ru(7, 2) + .004 * ru(22, 6)
    if con:
        for k, L in rutas():
            viejo = 1 - k / 8
            h = .045 + .055 * (1 - viejo)
            for hx, hy, a, s in L:
                j = np.abs(y[:, 0] - hy) < .45
                i = np.abs(x[0] - hx) < .45
                X, Y = x[np.ix_(j, i)] - hx, y[np.ix_(j, i)] - hy
                u, w = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a)
                q = np.hypot(u / (.138 + .02 * viejo), w / (.056 + .012 * viejo - .010 * (u < 0)))
                z[np.ix_(j, i)] += -h * np.exp(-q ** (4.5 - 2 * viejo)) + .10 * h * np.exp(-((q - 1.40) / .45) ** 2) * (1 + .8 * np.sin(5 * np.arctan2(w, u) + 9 * hx))
    n, m = x.shape
    k = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    E.malla('nieve', np.stack([x, y, z], -1).reshape(-1, 3), np.stack([k, k + 1, k + m + 1, k + m], 1).tolist(), mat).pass_index = 1


def plato(que, W, sal, muestras=24):
    E.nuevo(1)
    nieve_(_mat('nieve', (.82, .85, .92), .62, sss=.12, tejido=30), que == 'huellas')
    so = bpy.data.lights.new('sol', 'SUN')
    o = bpy.data.objects.new('sol', so)
    bpy.context.scene.collection.objects.link(o)
    so.energy, so.color, so.angle = 5.4, (1.0, .74, .47), .012
    E.mira(o, np.array((-.88, -.10, .46)), np.zeros(3))
    E.ambiente((.30, .40, .82), .62)
    cam = BA.camara(OJO, MIRA, LENTE)
    an = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    P = {'cima': np.array((*CIMA, 0.))}
    for i, a in enumerate(an):
        r = linea(a)
        x, y = CIMA + r * np.array((np.cos(a), np.sin(a)))
        P[f'l{i}'] = np.array((x, y, float(alto(x, y))))
    for k, L in rutas():
        for j, (x, y, a, s) in enumerate(L):
            P[f'h{k}_{j}'] = np.array((x, y, float(alto(x, y))))
    np.savez(sal.replace('.exr', '.npz'), t=0, **FI.puntos_en_cuadro(bpy.context.scene, cam, P))
    pases(sal, W, W * 9 // 16, muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cuadro':
        plato(('lisa', 'huellas')[int(float(sys.argv[2]))], int(sys.argv[3]), os.path.abspath(sys.argv[4]), int(sys.argv[5]))
    else:
        plato(sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 24)
