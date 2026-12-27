"""vistas.py — los paisajes de la película, mirados desde sitios reales: el relieve, la nieve y la roca de verdad, con la luz de cada hora.

    python3 vistas.py boceto <nombre> [ancho]      → salida/b_<nombre>.jpg, sin pintar: para elegir encuadre
    python3 vistas.py pinta <nombre> …             → cache/v_<nombre>.npz (las pinceladas, en su orden) y .npy (el lienzo acabado)

Relieve y color: ver relieve.py y superficie.py.
"""
import os
import sys

import cv2
import numpy as np
from numba import njit, prange

import relieve as R
import superficie as S
from base import F32, Ctx, blur, lum, mix, smooth

AQUI = os.path.dirname(os.path.abspath(__file__))
SAL = os.path.join(AQUI, '..', 'salida') + '/'
c_ = lambda *a: np.array(a, F32)


@njit(parallel=True, fastmath=True, cache=True)
def _luz(a, b, X, Y, D, px, sx, sy, tan, ce, se, lejos):
    """normal, sol y sombra en cada píxel → lam·(1−sombra), pendiente, gradiente x, y"""
    H, W = D.shape
    o = np.zeros((H, W, 5), np.float32)
    for i in prange(H):
        for j in range(W):
            d = D[i, j]
            if d <= 0:
                continue
            x, y = X[i, j], Y[i, j]
            e = max(S.P * .8, d * px * 1.3)
            gx = (S._z2(a, b, x + e, y) - S._z2(a, b, x - e, y)) / (2 * e)
            gy = (S._z2(a, b, x, y + e) - S._z2(a, b, x, y - e)) / (2 * e)
            n = (1 + gx * gx + gy * gy) ** .5
            lam = max(0.0, (-gx * sx * ce - gy * sy * ce + se) / n)
            z0, m, t = S._z2(a, b, x, y) + 6.0, -9.0, 60.0
            if lam > 0:
                while t < lejos:
                    m = max(m, (S._z2(a, b, x + sx * t, y + sy * t) - z0 - t * tan) / (.035 * t + 6))
                    if m > 1:
                        break
                    t *= 1.11
            s = min(max(m + .5, 0.0), 1.0)
            o[i, j, 0], o[i, j, 1], o[i, j, 2], o[i, j, 3], o[i, j, 4] = lam, (gx * gx + gy * gy) ** .5, gx, gy, s * s * (3 - 2 * s)
    return o


@njit(parallel=True, fastmath=True, cache=True)
def _horizonte(a, b, X, Y, D, sx, sy, lejos):
    """a qué altura (tangente) tiene que bajar el sol, yendo hacia (sx, sy), para que el relieve se lo quite a cada píxel"""
    H, W = D.shape
    o = np.zeros((H, W), np.float32)
    for i in prange(H):
        for j in range(W):
            if D[i, j] <= 0:
                continue
            x, y = X[i, j], Y[i, j]
            z0, m, t = S._z2(a, b, x, y) + 6.0, 0.0, 60.0
            while t < lejos:
                m = max(m, (S._z2(a, b, x + sx * t, y + sy * t) - z0) / t)
                t *= 1.03
            o[i, j] = m
    return o


def dia(sol, luz, sombra, cielo, bruma, lejos=42.0, invierno=.0, alba=None, nieve=(244, 243, 240), hondo=None, seca=0.0, blanca=0.0, apaga=None, viento=(-.05, .16), roca=1.0):
    """sol: rumbo y altura en grados. cielo: [(seno de la altura, color)…]. alba: por debajo de esa altura (m) todavía no ha llegado el sol.
    hondo: (color, metros, espesor): la bruma que duerme en el valle. seca: cuánta roca enseña; blanca: cuánta nieve de más.
    apaga: (alto, bajo, cuánto): la ladera se oscurece según baja; viento: rumbo del pincel en el cielo y cuánto ondea. roca: lo clara que es la piedra"""
    return dict(sol=sol, luz=luz, sombra=sombra, cielo=cielo, bruma=bruma, lejos=lejos, invierno=invierno, alba=alba, nieve=nieve, hondo=hondo, seca=seca, blanca=blanca, apaga=apaga, viento=viento, roca=roca)


CIMA = (83.48944, 28.69806)
MANANA = dia((112, 24), (255, 243, 222), (84, 100, 148), [(-.02, (170, 184, 200)), (.09, (138, 160, 186)), (.20, (86, 112, 152)), (.32, (54, 76, 118)), (.55, (30, 44, 82))], (140, 160, 190), 52, blanca=.45, apaga=(5250, 3300, .56))
# al amanecer, mirando al oeste: abajo la sombra de la Tierra, encima la franja rosa, y solo la cumbre tiene sol
ALBA = dia((104, 3.5), (255, 178, 112), (74, 88, 146), [(-.02, (92, 98, 150)), (.07, (110, 108, 160)), (.135, (196, 140, 158)), (.20, (214, 164, 164)), (.30, (120, 132, 182)), (.55, (44, 62, 128))], (92, 104, 156), 40,
           alba=(6500, 7350), hondo=((100, 112, 166), 2560, 380), blanca=.25, apaga=(5600, 3300, .58))
# mirando al sur desde los altos del Dhampus: el sol está detrás del monte y la cara norte no lo ve nunca
NORTE = dia((172, 38), (255, 244, 226), (50, 56, 84), [(-.05, (176, 190, 204)), (.06, (150, 172, 196)), (.16, (104, 132, 172)), (.28, (66, 90, 138)), (.5, (36, 52, 96))], (150, 168, 196), 60, seca=2.5, nieve=(236, 238, 246), roca=.72)
ESTE = dia((62, 27), (255, 236, 204), (108, 124, 170), [(-.05, (188, 200, 212)), (.06, (160, 182, 204)), (.16, (112, 142, 182)), (.28, (70, 96, 146)), (.5, (36, 52, 96))], (168, 186, 212), 95, blanca=.9)
# la tarde, mirando al oeste: el sol, justo encima del monte; y un rato después, detrás
TARDE = dia((283, 21), (255, 214, 150), (82, 84, 126), [(-.02, (238, 200, 146)), (.09, (232, 186, 132)), (.20, (190, 150, 140)), (.32, (120, 112, 146)), (.55, (62, 66, 112))], (190, 158, 146), 44, blanca=.35, apaga=(5600, 3300, .80))
OCASO = dia((283, 6), (255, 170, 96), (50, 52, 92), [(-.02, (226, 132, 84)), (.09, (222, 128, 88)), (.20, (168, 98, 100)), (.32, (92, 72, 110)), (.55, (36, 38, 76))], (104, 78, 104), 40, blanca=.20, apaga=(5800, 3300, .55), hondo=((58, 56, 92), 2560, 420))
# enero, de noche: la luna, alta y a la izquierda
ENERO = dia((150, 48), (150, 170, 214), (30, 38, 74), [(-.02, (40, 50, 86)), (.09, (34, 44, 80)), (.20, (26, 34, 68)), (.32, (20, 26, 56)), (.55, (14, 18, 42))], (44, 54, 92), 60, invierno=.86, blanca=.6, apaga=(5200, 3300, .62))
# desde la arista noreste, a 7 700 m: lo que se ve por debajo de la cordada
ALTURA = dia((205, 34), (232, 222, 210), (74, 90, 140), [(-.10, (176, 192, 214)), (-.02, (160, 184, 212)), (.05, (104, 138, 184)), (.14, (58, 88, 142)), (.30, (28, 46, 92)), (.6, (16, 26, 58))], (140, 162, 200), 50, blanca=.05, seca=.7)
ANN = (83.8203, 28.5956)
# nombre: ojo (lon, lat, metros sobre el suelo), mira (lon, lat, altura), ancho del campo en grados, medida, corrimiento, día
VISTAS = {
    # la escala de verdad: del lecho del río a la cumbre, en un solo cuadro
    'alba': ((83.660, 28.676, 70), (CIMA[0], CIMA[1], 4640), 73.8, (2400, 1350), (.0, .0), ALBA),
    'valle': ((83.660, 28.676, 70), (CIMA[0], CIMA[1], 4640), 73.8, (2400, 1350), (.0, .0), MANANA),
    'tarde': ((83.660, 28.676, 70), (CIMA[0], CIMA[1], 4640), 73.8, (2400, 1350), (.0, .0), TARDE),
    # la misma tarde y el mismo ojo, con la cumbre 8 y 64 veces más cerca: para salir de ella sin que nada salte
    'tarde8': ((83.660, 28.676, 70), (CIMA[0], CIMA[1], 4640), 10.7230, (2400, 1350), (.0, 1.9460), TARDE),
    'tarde64': ((83.660, 28.676, 70), (CIMA[0], CIMA[1], 4640), 1.34420, (2400, 1350), (.0, 15.5688), TARDE),
    'ocaso': ((83.660, 28.676, 70), (CIMA[0], CIMA[1], 4640), 73.8, (2400, 1350), (.0, .0), OCASO),
    'enero': ((83.660, 28.676, 70), (CIMA[0], CIMA[1], 6500), 40.0, (1920, 1080), (.0, .0), ENERO),
    # la pared norte y, desde el mismo sitio, el Annapurna: 5 530 m, encima del valle Escondido
    'pared': ((83.518, 28.807, 30), (83.4925, 28.698, 6900), 21.0, (2100, 1400), (.0, .0), NORTE),
    'annapurna': ((83.518, 28.807, 30), (ANN[0], ANN[1], 7050), 9.0, (2100, 1400), (.0, .0), ESTE),
    'arista': ((83.4965, 28.7035, 7750), (83.30, 28.80, 6400), 62.0, (2400, 1350), (.0, .0), ALTURA),
}


def mira_(W, H, ojo, mira, hfov, desv=(0, 0), giro=0.0):
    b = R.malla_viva()
    m = S.malla_viva()
    x, y = R.utm(*ojo[:2])
    z = float(S._z2(m['z'], b, x, y)) + ojo[2] if ojo[2] < 1500 else ojo[2]
    return S.Vista(W, H, (ojo[0], ojo[1], z), mira, hfov, desv=desv, giro=giro)


def paisaje(v, di, seed=4, lejos_sol=30000.0, cielo_y=None):
    """v: superficie.Vista → T, regiones (0 cielo, 1 nube, 2 montaña, 4 lejos), rumbo del pincel, distancia, extras"""
    m, b = S.malla_viva(), R.malla_viva()
    W, H, D = v.W, v.H, v.D
    s = np.radians(di['sol'])
    L = _luz(m['z'], b, v.x, v.y, D, 1 / v.f, np.sin(s[0]), np.cos(s[0]), np.tan(s[1]), np.cos(s[1]), np.sin(s[1]), lejos_sol)
    g = Ctx(W, H, seed)
    tierra = D > 0
    z, pe, den = v.z, L[..., 1], v.dentro
    q = v.muestra
    veta, bri = q(m['veta']), q(m['brillo'])
    alto = smooth(4700, 5600, z + 500 * (g.fbm(9, 3) - .5))
    ni = np.where(den, q(m['nieve']), alto * smooth(1.6, .8, pe))
    se, bl = di['seca'], di['blanca']
    ni = np.clip(ni * smooth(1.95 + .9 * bl - .55 * se, 1.05 + .8 * bl - .40 * se, pe - .35 * veta - .25 * bri) + (.25 + .5 * bl) * alto * smooth(1.3 + .7 * bl, .7 + .5 * bl, pe - .2 * veta), 0, 1)
    if di['invierno']:
        ni = np.maximum(ni, di['invierno'] * smooth(2.6, 1.0, pe - .55 * veta + .3 * bri) * smooth(2900, 3500, z))
    vis = np.where(den, q(m['vis']), .13)
    gr = g.fbm(120, 3)
    roca = c_(150, 138, 132) * di['roca'] * (.42 + 1.9 * np.clip(vis, .04, .34))[..., None] * (.90 + .22 * gr + .20 * np.clip(bri, -.6, .6) + .09 * np.clip(veta, -1.6, 1.6))[..., None]
    nd = np.where(den, q(m['ndvi']), smooth(4300, 3300, z) * .6)
    bosque = (smooth(.28, .55, nd) * smooth(4500, 3900, z))[..., None]
    pasto = (smooth(.10, .28, nd) * smooth(5000, 4300, z))[..., None]
    tex = (1 + .55 * np.clip(bri, -.7, .7) + .14 * np.clip(veta, -1.6, 1.6) + .30 * (gr - .5))[..., None]
    roca = mix(roca, c_(128, 110, 74) * tex, pasto * .8)
    roca = mix(roca, c_(48, 64, 48) * tex, bosque)
    luz, som = c_(*di['luz']) / 255, c_(*di['sombra']) / 255
    lam, sh = L[..., 0], L[..., 4]
    if di['alba'] is not None:                                      # el sol todavía no baja de esa altura
        sh = np.maximum(sh, smooth(di['alba'][1], di['alba'][0], z + 160 * (g.fbm(14, 3) - .5)))
    lit = (smooth(.04, .60, lam) * (1 - sh))[..., None]
    ao = np.where(den, np.clip(q(blur(m['z'], 14.0) - m['z']) / 170.0, 0, 1) * .6 + np.clip(q(blur(m['z'], 4.0) - m['z']) / 34.0, 0, 1) * .6, .1)[..., None]
    A = mix(roca, c_(*di['nieve']), ni[..., None])
    cie = (.5 + .5 / np.sqrt(1 + pe * pe))[..., None]
    T = A * (som * 1.02 * cie * (1 - .45 * np.clip(ao, 0, 1)) * (1 - lit) + luz * (.62 + .46 * lit) * lit)
    f = (1 - np.exp(-D / (di['lejos'] * 1000)))[..., None]
    T = mix(T, c_(*di['bruma']), np.clip(f * (1.06 - .22 * smooth(3500, 7500, z)[..., None]), 0, .92))
    if di['apaga'] is not None:
        a0, a1, k = di['apaga']
        T = mix(T, lum(T)[..., None] * c_(1.0, .99, .96), .30 * smooth(a0, a1, z)[..., None])
        T = T * mix(1.0, c_(k * .92, k * .98, min(1.0, k * 1.10)), (smooth(a0, a1, z) * smooth(22000, 9000, D))[..., None])
    if di['hondo'] is not None:                                     # la bruma del fondo del valle: más espesa cuanto más abajo y más lejos
        co, z0, es = di['hondo']
        T = mix(T, c_(*co), (np.clip(np.exp(-np.maximum(z - z0, 0) / es), 0, 1) * smooth(500, 7000, D) * (.50 + .5 * g.fbm(5, 4, .5, 1.8)))[..., None])
    r = v.ray[..., 2] + .035 * (g.fbm(1.6, 4, .45, 1.6) - .5)       # el cielo, por la altura sobre el horizonte
    st = di['cielo']
    cielo = np.stack([np.interp(r, [q[0] for q in st], [q[1][k] for q in st]) for k in range(3)], -1).astype(F32)
    reg = np.where(tierra, np.where(D > 24000, 4, 2), 0).astype(np.uint8)
    T = np.where(tierra[..., None], T, cielo)
    ru = v.caida()
    vi = di['viento']
    x_ = np.linspace(0, 1, W)[None]
    aire = vi[0] + vi[1] * (1.6 * (g.fbm(1.1, 2, .4) - .5) + .55 * np.sin(5.2 * x_ + .9))
    ru = np.where(tierra, np.where(np.isfinite(ru), ru, -.05), aire).astype(F32)
    return np.clip(T, 0, 255).astype(F32), reg, ru, D, dict(ni=ni, lit=lit[..., 0], z=z, bosque=bosque[..., 0])


def vista(nombre, k=1.0):
    ojo, mira, hfov, (W, H), desv, di = VISTAS[nombre]
    v = mira_(int(W * k), int(H * k), ojo, mira, hfov, desv)
    return (*paisaje(v, di), v)


def boceto(T, f):
    os.makedirs(SAL, exist_ok=True)
    cv2.imwrite(f, np.clip(T, 0, 255)[..., ::-1].astype(np.uint8), [1, 90])


if __name__ == '__main__':
    if sys.argv[1] == 'boceto':
        T, *_ = vista(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else .5)
        boceto(T, f'{SAL}b_{sys.argv[2]}.jpg')
    elif sys.argv[1] == 'pinta':
        import fondos as FO
        import motor as MO
        for n in sys.argv[2:]:
            T, reg, ru, D, x, v = vista(n)
            np.save(f'{MO.CACHE}T_{n}.npy', T.astype(np.uint8))
            np.savez(f'{MO.CACHE}vista_{n}.npz', D=D.astype(F32), z=x['z'], reg=reg)
            H, W = reg.shape
            y, xx = np.mgrid[0:H, 0:W].astype(F32)
            a, b, _ = v.pixel(*CIMA, 7500)
            foco = (reg > 0) & (np.hypot((xx - a) / 1.5, y - b) < .19 * H)                    # la cumbre, con el pincel más fino
            R_, C = FO.pinta(T, reg, ru, seed=sum(map(ord, n)), firme=np.where((reg == 2) | (reg == 4), 3.0, 1.0).astype(F32), foco=foco, base=FO.lienzo(W, H, (30, 34, 60)))
            FO.guarda(n, R_, C)
            print(n, len(R_['cnt']), 'trazos', flush=True)
    elif sys.argv[1] == 'dia':                                                               # a cada pincelada de la tarde, además, su color por la mañana
        import fondos as FO
        import motor as MO
        for n in sys.argv[2:]:
            if n == 'tarde':
                T = np.load(MO.CACHE + 'T_valle.npy').astype(F32)
            else:
                ojo, mira, hfov, (W, H), desv, _ = VISTAS[n]
                T = paisaje(mira_(W, H, ojo, mira, hfov, desv), MANANA)[0]
            R_ = FO.trazos(n)
            q = np.asarray(MO.centro(R_))
            i, j = np.clip(q[:, 1].astype(int), 0, T.shape[0] - 1), np.clip(q[:, 0].astype(int), 0, T.shape[1] - 1)
            r = np.random.default_rng(6)
            R_['cd'] = np.clip(cv2.GaussianBlur(T.astype(F32), (0, 0), 1.0)[i, j] * (1 + r.normal(0, .05, (len(i), 1))) + r.normal(0, 3, (len(i), 3)), 0, 255).astype(F32)
            np.savez(f'{MO.CACHE}v_{n}.npz', **R_)
            print(n, 'con dos luces', flush=True)
    elif sys.argv[1] == 'sombra':                                                            # el sol de la tarde, bajando: a cada pincelada, su color con el sol alto y a qué altura lo pierde
        import fondos as FO
        import motor as MO
        ojo, mira, hfov, (W, H), desv, _ = VISTAS['tarde']
        v = mira_(W, H, ojo, mira, hfov, desv)
        T = paisaje(v, dict(TARDE, sol=(283, 41), luz=(255, 206, 134)))[0]
        a = np.radians(283)
        ho = np.degrees(np.arctan(_horizonte(S.malla_viva()['z'], R.malla_viva(), v.x, v.y, v.D, np.sin(a), np.cos(a), 30000.0)))
        np.save(MO.CACHE + 'horizonte.npy', ho.astype(np.float16))
        np.save(MO.CACHE + 'T_alta.npy', T.astype(np.uint8))
        R_ = FO.trazos('tarde')
        q = np.asarray(MO.centro(R_))
        i, j = np.clip(q[:, 1].astype(int), 0, H - 1), np.clip(q[:, 0].astype(int), 0, W - 1)
        r = np.random.default_rng(7)
        R_['ca'] = np.clip(cv2.GaussianBlur(T.astype(F32), (0, 0), 1.0)[i, j] * (1 + r.normal(0, .05, (len(i), 1))) + r.normal(0, 3, (len(i), 3)), 0, 255).astype(F32)
        R_['ti'] = (v.D[i, j] > 0).astype(F32)
        np.savez(MO.CACHE + 'v_tarde.npz', **R_)
        print('sombra', np.percentile(ho[v.D > 0], (5, 25, 50, 75, 95)))
