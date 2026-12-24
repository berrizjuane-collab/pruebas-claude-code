"""gran_negro.py — la imagen objetivo del paisaje: el Makalu desde el oeste, al alba, con el sol detrás.

Es lo que la web cuenta de Mahakala, dicho con la montaña y sin dibujar al dios: la piel azul oscura es la cara oeste en sombra, la
aureola de llamas es el cielo, el oro son las aristas que toca el sol y el hueso es la nieve. El relieve es real; la luz y las llamas, no.

El granito no se dibuja con ruido en 2D, que da el «pan rayado» de la §8: cada punto de la pared cae en una faceta de un despiece en
tres dimensiones, a cuatro tamaños, con su propio plano. La nieve se queda donde la faceta hace repisa.
"""
import cv2
import numpy as np
from numba import njit, prange

import relieve as R
import superficie as S
from base import F32, Ctx, blur, mixc, ramp, smooth

MK = dict(noche=(18, 18, 26), indigo=(35, 42, 79), hueso=(234, 227, 212), oro=(201, 160, 74), llama=(200, 69, 44), oro_claro=(213, 183, 122))
CIMA = (87.0889, 27.8897)
VISTA = dict(az=252.0, km=14.0, alto=7250.0, hfov=27.0, desv=(-0.030, 0.045), mira=7350.0)
SOL = (106.0, 9.0)


@njit(fastmath=True, inline='always')
def _h(a, b, c, k):
    n = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791) ^ (k * 2654435761)
    n = (n ^ (n >> 13)) * 1274126177
    return ((n ^ (n >> 16)) & 0xFFFFFF) / 16777216.0


@njit(parallel=True, fastmath=True, cache=True)
def facetas(X, Y, Z, tam, est, sem):
    """despiece 3D: para cada punto, el plano al azar de su bloque y lo cerca que está de la junta (0 = en la junta)"""
    H, W = X.shape
    N, J = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)
    for i in prange(H):
        for j in range(W):
            # los bloques son más altos que anchos y van inclinados, como el diaclasado de una pared de granito
            x = (X[i, j] + 0.35 * Z[i, j]) / tam
            y = (Y[i, j] - 0.22 * Z[i, j]) / tam
            z = Z[i, j] / (tam * est)
            a, b, c = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
            d1 = d2 = 1e9
            q0 = q1 = q2 = 0
            for p in range(a - 1, a + 2):
                for q in range(b - 1, b + 2):
                    for r in range(c - 1, c + 2):
                        u = p + _h(p, q, r, sem) - x
                        v = q + _h(p, q, r, sem + 1) - y
                        w = r + _h(p, q, r, sem + 2) - z
                        d = u * u + v * v + w * w
                        if d < d1:
                            d2, d1, q0, q1, q2 = d1, d, p, q, r
                        elif d < d2:
                            d2 = d
            for k in range(3):
                N[i, j, k] = _h(q0, q1, q2, sem + 3 + k) * 2 - 1
            J[i, j] = d2 ** 0.5 - d1 ** 0.5
    return N, J


@njit(parallel=True, fastmath=True, cache=True)
def hebras(n, vx, vy, L, paso):
    """promedia el ruido a lo largo del campo (vx, vy): lenguas de fuego que siguen el viento"""
    H, W = n.shape
    o = np.zeros_like(n)
    for i in prange(H):
        for j in range(W):
            s, p = n[i, j], 1.0
            for sg in (-1.0, 1.0):
                x, y = float(j), float(i)
                for k in range(1, L + 1):
                    a, b = int(y), int(x)
                    x += sg * vx[a, b] * paso
                    y += sg * vy[a, b] * paso
                    if x < 0 or y < 0 or x >= W - 1 or y >= H - 1:
                        break
                    w = 1.0 - k / (L + 1.0)
                    s += w * n[int(y), int(x)]
                    p += w
            o[i, j] = s / p
    return o


def norma(a):
    return (a - a.mean()) / (a.std() + 1e-9)


def vista(W, H, **k):
    v = dict(VISTA, **k)
    lon = CIMA[0] + v['km'] * np.sin(np.radians(v['az'])) / 98.4
    lat = CIMA[1] + v['km'] * np.cos(np.radians(v['az'])) / 110.8
    return S.Vista(W, H, (lon, lat, v['alto']), (*CIMA, v['mira']), v['hfov'], desv=v['desv'])


def objetivo(W, H, seed=8485, V=None):
    ctx = Ctx(W, H, seed)
    U = ctx.U
    V = V or vista(W, H)
    m, L = S.malla(), S.luz(S.malla(), *SOL)
    roca = V.D > 0
    # --------------------------------------------------- la pared: normal del relieve más las facetas del granito
    z = blur(m['z'], 1.2)
    gy, gx = np.gradient(z, S.P)
    n = np.stack([-V.muestra(gx), V.muestra(gy), np.ones((H, W), F32)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    g = R.malla()
    hy, hx = np.gradient(g, R.PASO)
    mu, mv = ((V.x - R.X0) / R.PASO - 0.5).astype(F32), ((R.Y1 - V.y) / R.PASO - 0.5).astype(F32)
    le = lambda a: cv2.remap(a.astype(F32), mu, mv, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    n2 = np.stack([-le(hx), le(hy), np.ones((H, W), F32)], -1)
    n = np.where(V.dentro[..., None], n, n2 / np.linalg.norm(n2, axis=-1, keepdims=True))
    X, Y, Zz = V.x - R.utm(*CIMA)[0], V.y - R.utm(*CIMA)[1], V.z.astype(float)
    pend = 1 - n[..., 2]
    junta = np.zeros((H, W), F32)
    q = n.copy()
    for tam, est, a, k, sem in ((230.0, 1.8, 0.42, 0.10, 11), (95.0, 1.7, 0.40, 0.11, 23), (40.0, 1.6, 0.34, 0.13, 37), (18.0, 1.4, 0.22, 0.16, 53)):
        f, J = facetas(X, Y, Zz, tam, est, sem)
        q += a * smooth(0.12, 0.42, pend)[..., None] * f
        junta = np.maximum(junta, smooth(1.6 * k, 0.0, J) * smooth(0.15, 0.45, pend) * (tam > 90))
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    ao = V.muestra(L['ao'])
    # --------------------------------------------------- la nieve: repisas, corredores y lo que ve el satélite
    sat = V.muestra(m['nieve'], 1.0)
    conc = V.muestra(np.clip((blur(m['z'], 7.0) - m['z']) / 26.0, -1, 1))
    zr = V.z
    k = q[..., 2] + 0.30 * (sat - 0.6) + 0.34 * conc + 0.10 * smooth(6900, 5600, zr) - 0.13 * smooth(7300, 8100, zr) + 0.20 * (ctx.fbm(14, 4) - 0.5)
    nieve = smooth(0.755, 0.85, k) * roca
    # --------------------------------------------------- luz
    s_az, s_el = np.radians(SOL[0]), np.radians(SOL[1])
    ds = np.array((np.sin(s_az) * np.cos(s_el), np.cos(s_az) * np.cos(s_el), np.sin(s_el)))
    lam = np.clip(q @ ds, 0, 1) * (1 - V.muestra(L['sh'], 1.0)) * roca
    # cielo del oeste: la única luz que ve la cara en sombra; viene de arriba a la izquierda y separa las dos caras del pilar
    do = np.array((np.sin(np.radians(318)) * 0.80, np.cos(np.radians(318)) * 0.80, 0.60))
    oeste = np.clip(q @ (do / np.linalg.norm(do)), 0, 1) ** 1.25
    cenit = np.clip(0.5 + 0.5 * q[..., 2], 0, 1)
    abierto = np.clip(1 - 0.85 * ao, 0.08, 1)
    veta = 0.82 + 0.36 * ctx.fbm(30, 4)
    piedra = (np.array((30, 29, 36), F32) * veta[..., None]) * (0.30 + 0.45 * cenit * abierto)[..., None] + np.array((58, 64, 100), F32) * (0.74 * oeste ** 1.3 * abierto * veta)[..., None]
    piedra *= (1 - 0.50 * junta * smooth(0.40, 0.62, ctx.fbm(20, 3)))[..., None]
    hielo = np.array((64, 70, 92), F32) * (0.22 + 0.50 * cenit * abierto)[..., None] + np.array((130, 137, 160), F32) * (0.86 * oeste ** 1.15 * abierto)[..., None]
    T = piedra + (hielo - piedra) * (nieve * (0.62 + 0.38 * smooth(0.35, 0.65, ctx.fbm(11, 4))))[..., None]
    T *= np.where(V.dentro, 1.0, 0.42)[..., None]                          # el primer término, en sombra cerrada
    fuego = ramp([(0, MK['llama']), (0.45, (222, 118, 56)), (1, (250, 214, 150))], smooth(0.05, 0.75, lam))
    T = T + (fuego * (0.62 + 0.38 * nieve)[..., None] - T) * smooth(0.03, 0.30, lam)[..., None]
    T *= (1 - 0.20 * smooth(7000, 7900, V.z) * roca)[..., None]              # arriba, lo más negro del cuadro
    # --------------------------------------------------- aire: cada plano más lejos, más claro y más azul
    dist = np.where(roca, V.D, 60000.0)
    alt = np.where(roca, V.z, 9000.0)
    return dict(ctx=ctx, V=V, T=T, roca=roca, nieve=nieve, lam=lam, dist=dist.astype(F32), alt=alt.astype(F32), n=q)


def silueta(o):
    """distancia (en U) de cada punto del cielo al perfil del macizo"""
    d = cv2.distanceTransform((~o['roca']).astype(np.uint8), cv2.DIST_L2, 5)
    return d.astype(F32) / o['ctx'].U


def pinta(W, H, seed=8485, V=None):
    """→ T, regiones, rumbo de los trazos, planos y la ficha entera"""
    o = objetivo(W, H, seed, V)
    ctx, T, roca = o['ctx'], o['T'], o['roca']
    U = ctx.U
    u, v = ctx.uv()
    cx, cy, _ = o['V'].pixel(*CIMA, 8485.0)
    # ------------------------------------------------- el cielo: la aureola. Los trazos nacen del perfil y se los lleva el viento
    d = silueta(o)
    db = blur(d, 26 * U)
    gy, gx = np.gradient(db)
    g = np.hypot(gx, gy) + 1e-4
    a, b = ctx.fbm(2.6, 4), ctx.fbm(2.6, 4)
    py, px = np.gradient(blur(ctx.fbm(3.0, 2), 20 * U))
    pn = np.hypot(px, py).std() * 2.6 + 1e-9
    fx = 0.62 * gx / g + 0.95 + 1.10 * py / pn * smooth(0, 1, a) + 0.4 * (a - .5)
    fy = 0.72 * gy / g - 0.42 - 1.10 * px / pn * smooth(0, 1, a) + 0.4 * (b - .5)
    fx, fy = blur(fx, 24 * U), blur(fy, 24 * U)
    m = np.hypot(fx, fy) + 1e-6
    fx, fy = (fx / m).astype(F32), (fy / m).astype(F32)
    r = np.random.default_rng(seed)
    len1 = norma(hebras(norma(blur(r.standard_normal((H, W), F32), 11.0 * U)), fx, fy, int(110 * U), 1.6))
    len2 = norma(hebras(norma(blur(r.standard_normal((H, W), F32), 2.4 * U)), fx, fy, int(46 * U), 1.2))
    lengua = 0.80 * len1 + 0.24 * len2
    # cuánto arde: mucho junto al perfil, más hacia donde va a salir el sol; arriba y a la izquierda, noche
    hor = smooth(0.62, 0.10, np.abs(v - 0.60))
    lado = 0.72 + 0.38 * smooth(-0.35, 0.45, u - cx / W)
    cerca = np.exp(-d / 210.0)
    brasa = lado * (0.92 * cerca + 0.34 * np.exp(-d / 520.0)) + 0.10 * hor
    ar = np.clip(0.80 * brasa * (1.0 + 0.30 * lengua) + 0.060 * lengua * smooth(560, 60, d), 0, 1.25)
    cielo = ramp([(0.0, (13, 13, 22)), (0.16, (22, 25, 47)), (0.32, (41, 41, 78)), (0.46, (96, 44, 62)), (0.62, (172, 60, 46)), (0.80, (216, 110, 52)),
                  (0.98, (232, 172, 86)), (1.20, (248, 222, 166))], ar)
    T = np.where(roca[..., None], T, cielo)
    # ------------------------------------------------- el aire entre los planos
    D = o['dist']
    lej = smooth(9000, 24000, D) * roca
    T = T + (np.array((58, 52, 88), F32) - T) * (0.50 * lej)[..., None]
    # el valle, lleno de niebla: la montaña está sola
    al = o['alt'] + 520 * (ctx.fbm(3.2, 4, 0.5, 1.5) - 0.5) + 70 * (ctx.fbm(12, 3, 0.5, 1.4) - 0.5)
    nie = smooth(6260, 5860, al) * smooth(4200, 7600, D) * roca
    niebla = ramp([(0, (34, 38, 70)), (0.45, (66, 68, 110)), (0.75, (98, 82, 118)), (1, (150, 104, 112))], np.clip(0.30 + 1.5 * (ctx.fbm(4, 5, 0.55, 1.5) - 0.5) + 0.62 * (u - 0.40), 0, 1))
    T = T + (niebla - T) * (0.93 * nie)[..., None]
    # el canto: la cresta de nieve a contraluz, una línea de oro que se enciende y se apaga
    dentro = cv2.distanceTransform(roca.astype(np.uint8), cv2.DIST_L2, 5) / U
    canto = smooth(6.5, 1.0, dentro) * smooth(0.30, 0.56, ctx.fbm(22, 3)) * (0.45 + 0.75 * smooth(-0.10, 0.25, u - cx / W)) * (1 - nie) * (D > 9000) * roca
    T = T + (np.array((242, 178, 96), F32) - T) * np.clip(canto, 0, 0.92)[..., None]
    # la nieve que arranca el viento de las aristas y que el sol enciende
    bo = (cv2.dilate(roca.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~roca
    fil = norma(hebras(blur(bo.astype(F32), 1.5 * U) * (0.2 + r.random((H, W), F32)) * smooth(0.30, 0.62, ctx.fbm(9, 3)), fx, fy, int(120 * U), 1.4))
    pol = smooth(0.7, 5.5, fil) * smooth(130, 4, d) * ~roca * smooth(0.55, 0.30, v)
    T = T + (np.array((250, 220, 168), F32) - T) * (0.55 * pol)[..., None]
    # el penacho de la cima: una línea de corriente que se abre
    x, y = float(cx), float(cy) - 1
    pen, k = np.zeros((H, W), F32), 0
    while 0 < x < W - 1 and 0 < y < H - 1 and k < 620 * U:
        t = k / (620 * U)
        cv2.circle(pen, (int(x), int(y)), max(1, int((2 + 46 * t ** 1.15) * U)), float((1 - t) ** 1.4), -1)
        a_, b_ = int(y), int(x)
        x, y, k = x + 1.6 * fx[a_, b_] + 0.9, y + 1.6 * fy[a_, b_] + 0.15, k + 1.6
    pen = blur(pen, 7 * U) * smooth(-0.7, 1.2, len2 + 0.5 * len1) * ~roca
    T = T + (np.array((236, 214, 184), F32) - T) * np.clip(0.80 * pen, 0, 0.85)[..., None]
    reg = np.where(roca, 2, 0).astype(np.uint8)
    reg[nie > 0.5] = 1
    reg[roca & (D < 7000)] = 3
    q, M = o['n'], o['V'].M
    ladea = blur(q @ M[:, 0], 5 * U)                                       # hacia qué lado mira la pared: el trazo cae hacia ahí
    caida = np.pi / 2 - 0.95 * np.clip(ladea * 1.5, -1, 1) + 0.35 * (ctx.fbm(7, 3) - 0.5)
    rumbo = np.where(roca, caida, np.arctan2(fy, fx)).astype(F32)
    rumbo[nie > 0.5] = np.nan
    planos = np.where(roca, 1, 0).astype(np.uint8)
    planos[nie > 0.5] = 2
    planos[roca & (D < 7000)] = 3
    firme = np.where(roca & (nie < 0.5), 2.4, 1.0).astype(F32)             # en la roca manda la caída; en el cielo, las llamas
    o.update(T=np.clip(T, 0, 255), reg=reg, firme=firme, rumbo=rumbo, planos=planos, cima=(cx, cy), d=d)
    return o


if __name__ == '__main__':
    import sys
    W = int(sys.argv[2]) if len(sys.argv) > 2 else 1920
    o = pinta(W, W * 9 // 16)
    cv2.imwrite(sys.argv[1], o['T'][..., ::-1].astype(np.uint8))
    print('cima en', [round(float(x)) for x in o['cima']], '· nieve', round(float(o['nieve'][o['roca']].mean()), 2), '· luz media de la roca', round(float(o['T'][o['roca']].mean())))
