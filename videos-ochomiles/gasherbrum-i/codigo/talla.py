"""talla.py — la madera de nogal: una celosía de la familia de las de Khaplu y el bajorrelieve del G I. Todo es un mapa de alturas con luz de verdad.

    python talla.py celosia RUTA.jpg        la celosía al sol, con la sombra del alero
    python talla.py relieve RUTA.jpg        el bajorrelieve con luz rasante

La celosía es nueva (no copia ninguna talla concreta ni la de la web): huecos en cruz, nudos en aspa con su flor y un filo hundido en cada listón.
Su paso es la distancia entre los dos ojos de quien mira por detrás; el listón del centro cae justo bajo la cima.
"""
import os
import sys

import numpy as np
from numba import njit, prange

import monte as M
from base import *

PASO = 124.0                                               # px a 1920: la distancia entre los ojos de la anciana
CX, CY = 898.0, 641.0                                      # el centro de un hueco (a 1920×1080): su ojo derecho
SAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'salida')
c_ = lambda *a: np.array(a, F32)
NOGAL = ((30, 19, 14), (92, 58, 36), (214, 152, 92))        # sombra, medio, sol


@njit(parallel=True, fastmath=True, cache=True)
def sombra(h, dx, dy, dz, n, paso, blando):
    """0 = al sol, 1 = en sombra. (dx, dy): hacia donde está el sol, en píxeles; dz: cuánto sube el rayo por píxel de avance"""
    H, W = h.shape
    o = np.zeros_like(h)
    for i in prange(H):
        for j in range(W):
            z0, s = h[i, j] + .02, 1.0
            for k in range(1, n + 1):
                t = k * paso
                x, y = j + dx * t, i + dy * t
                a, b = int(y), int(x)
                if a < 0 or b < 0 or a >= H - 1 or b >= W - 1:
                    break
                u, v = x - b, y - a
                q = (h[a, b] * (1 - u) + h[a, b + 1] * u) * (1 - v) + (h[a + 1, b] * (1 - u) + h[a + 1, b + 1] * u) * v
                d = z0 + dz * t - q
                r = .5 + d / (blando * t + .35)
                if r < s:
                    s = r
                    if s <= 0:
                        s = 0.0
                        break
            o[i, j] = 1 - s
    return o


@njit(parallel=True, fastmath=True, cache=True)
def cielo_visto(h, radio, nd, ns):
    """cuánto cielo ve cada punto (1 = todo): horizontes en nd direcciones"""
    H, W = h.shape
    o = np.zeros_like(h)
    for i in prange(H):
        for j in range(W):
            t = 0.0
            for d in range(nd):
                a = 6.2831853 * (d + .5) / nd
                ca, sa, m = np.cos(a), np.sin(a), 0.0
                for k in range(1, ns + 1):
                    r = radio * (k / ns) ** 1.5
                    x, y = int(j + ca * r), int(i + sa * r)
                    if x < 0 or y < 0 or x >= W or y >= H:
                        break
                    q = (h[y, x] - h[i, j]) / r
                    if q > m:
                        m = q
                t += 1 - m / np.sqrt(1 + m * m)
            o[i, j] = t / nd
    return o


def _cruz(u, v):
    """distancia (en pasos) al borde del hueco en cruz: negativa dentro del hueco"""
    a, b = np.abs(u), np.abs(v)
    brazo = lambda p, q: np.maximum(np.maximum(p - .412, q - .150), (p + q - .500) * .7071)      # un brazo con las esquinas chaflanadas
    return np.minimum(np.minimum(brazo(a, b), brazo(b, a)), np.maximum(np.maximum(a, b) - .315, (a + b - .505) * .7071))


def celosia(W=1920, H=1080, SS=2, seed=5):
    """→ alturas (px de pantalla), hueco 0..1, dirección de la veta, ruido de la veta (todo a W·SS × H·SS)"""
    w, h = W * SS, H * SS
    k = W / 1920
    x, y = np.meshgrid((np.arange(w, dtype=F32) + .5) / SS / k, (np.arange(h, dtype=F32) + .5) / SS / k)
    ctx = Ctx(w, h, seed)
    # la mano del tallista: nada queda del todo recto
    tx, ty = 5.0 * (ctx.fbm(9, 3) - .5), 5.0 * (ctx.fbm(9, 3) - .5)
    u, v = (x + tx - CX) / PASO, (y + ty - CY) / PASO
    iu, iv = np.round(u), np.round(v)
    a, b = u - iu, v - iv
    d = _cruz(a, b)
    p, q = np.abs(np.abs(a) - .5), np.abs(np.abs(b) - .5)                                 # distancia a los ejes de los listones
    rr, an = np.hypot(p, q) + 1e-6, np.arctan2(q, p)
    ro = (p + q - .046) * .7071                                                             # el hueco pequeño en rombo de cada nudo
    d2 = np.minimum(d, ro)
    hue = smooth(.004, -.006, d2)
    r = np.clip(d2 / .070, 0, 1)
    z = np.sqrt(np.clip(1 - (1 - r) ** 2, 0, 1)) * 11.0                                    # el listón, de lomo redondo
    # la flor del nudo: cuatro pétalos en aspa, con su nervio
    pe = np.exp(-((an - np.pi / 4) / .36) ** 2) * smooth(.050, .085, rr) * smooth(.235, .165, rr)
    ner = np.exp(-((an - np.pi / 4) / .060) ** 2) * smooth(.070, .10, rr) * smooth(.215, .16, rr)
    z = z + 6.5 * pe - 4.2 * ner
    # y en mitad de cada listón, una cuenta entre dos muescas
    li, la = np.minimum(p, q), np.maximum(p, q)
    c = la - .5 + .0
    cu = np.exp(-((la - .5) / .040) ** 4)
    z = z + 3.4 * cu * np.sqrt(np.clip(1 - (li / .075) ** 2, 0, 1)) - 4.0 * np.exp(-((la - .435) / .011) ** 2)
    # veta: sigue al listón
    hor = q < p
    g1 = blur(ctx.rng.standard_normal((h, w)).astype(F32), 30 * SS * k, 1.1 * SS * k)
    g2 = blur(ctx.rng.standard_normal((h, w)).astype(F32), 1.1 * SS * k, 30 * SS * k)
    ve = np.where(hor, g1 / g1.std(), g2 / g2.std())
    z = z + .16 * ve + 1.6 * (ctx.fbm(38, 3) - .5)
    z = np.where(hue > .5, -46.0, np.maximum(z, 0))
    z = blur((z * SS * k).astype(F32), .6 * SS * k)
    dirc = np.where(pe > .35, np.sign(a) * np.sign(b) * np.pi / 4 * -1, np.where(hor, 0.0, np.pi / 2))
    return ctx, z, blur(hue.astype(F32), .5 * SS), dirc.astype(F32), ve.astype(F32)


def normal(h):
    gx, gy = np.gradient(h)[1], np.gradient(h)[0]
    n = 1 / np.sqrt(1 + gx * gx + gy * gy)
    return -gx * n, -gy * n, n


def reduce(a, SS):
    return cv2.resize(a, (a.shape[1] // SS, a.shape[0] // SS), interpolation=cv2.INTER_AREA)


def alero(ctx, W, H, penumbra=7.0, seed=3, motas=True, partes=False):
    """1 donde da el sol. El borde de la sombra es S(x); y por encima y por debajo, las motas de sol de un albaricoquero lo disimulan"""
    U = ctx.U
    y = np.arange(H, dtype=F32)[:, None] + .5
    s = M.contorno(W, H, suave=6 * U)[None]
    t = 7 * U * (ctx.fbm(34, 3) - .5)
    g = smooth(-penumbra * U, penumbra * U, y - s + t)
    if not motas:
        return g
    r = np.random.default_rng(seed)
    lz, so = np.zeros((H, W), F32), np.zeros((H, W), F32)
    xx, yy = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))
    xx, yy = xx + 26 * U * (ctx.fbm(16, 3) - .5), yy + 26 * U * (ctx.fbm(16, 3) - .5)

    def mota(m, x, y, rx, ry, an, k):
        c, d = np.cos(an), np.sin(an)
        R = int(1.4 * max(rx, ry)) + 2
        x0, x1, y0, y1 = max(int(x) - R, 0), min(int(x) + R, W), max(int(y) - R, 0), min(int(y) + R, H)
        if x1 <= x0 or y1 <= y0:
            return
        X, Y = xx[y0:y1, x0:x1] - x, yy[y0:y1, x0:x1] - y
        q = np.hypot((X * c + Y * d) / rx, (-X * d + Y * c) / ry)
        m[y0:y1, x0:x1] = np.maximum(m[y0:y1, x0:x1], k * smooth(1.12, .72, q))
    # racimos de motas: donde la copa clarea hay muchas; donde se cierra, ninguna
    gr = ctx.fbm(3.2, 3)
    gr = (gr - gr.min()) / (gr.max() - gr.min())
    for _ in range(900):
        x, y_ = r.uniform(0, W), r.uniform(0, H)
        q = gr[int(y_), int(x)]
        d = y_ - s[0, int(x)]
        a = r.uniform(9, 34) * U
        if d < -6 * U and q > .40:
            mota(lz, x, y_, a * r.uniform(1.0, 1.7), a, r.uniform(.3, 1.0), r.uniform(.45, 1.0))
        elif d > 6 * U and q < .60:
            mota(so, x, y_, 1.5 * a * r.uniform(1.0, 2.2), 1.35 * a, r.uniform(.3, 1.0), r.uniform(.5, 1.0))
    if partes:                                                                                 # el borde por un lado y las motas por otro, para que se muevan
        return g, lz, so
    return np.clip(np.maximum(g * (1 - .93 * so), lz * (1 - g)), 0, 1)


def pinta_celosia(W=1920, H=1080, sol=True, SS=2, dentro=None):
    """la celosía como imagen objetivo. dentro: imagen (H, W, 3) de lo que se ve por los huecos"""
    ctx, z, hue, di, ve = celosia(W, H, SS)
    nx, ny, nz = normal(z)
    # el sol viene de arriba a la izquierda, muy rasante
    s = np.array((-.60, -.52, .60))
    s /= np.linalg.norm(s)
    lam = np.clip(nx * s[0] + ny * s[1] + nz * s[2], 0, 1)
    ho = np.hypot(s[0], s[1])
    so = sombra(z, s[0] / ho, s[1] / ho, s[2] / ho, 70, 1.0, .10)
    ao = cielo_visto(z, 60.0 * W / 1920 * SS / 2, 12, 9)
    luz, ao, hue, ve = reduce(lam * (1 - so), SS), reduce(ao, SS), reduce(hue, SS), reduce(ve, SS)
    ny_, nz_ = reduce(ny, SS), reduce(nz, SS)
    c = Ctx(W, H, 9)
    ga = alero(c, W, H) if sol else np.zeros((H, W), F32)
    v = c.uv()[1]
    tono = (1 + .10 * ve + .30 * (c.fbm(5, 4) - .5) + .16 * (c.fbm(45, 3) - .5))[..., None]
    som, med, cla = (c_(*q) for q in NOGAL)
    # sombra: el cielo frío por arriba y el rebote cálido del suelo por abajo
    amb = (.30 + .95 * ao ** 1.4)[..., None] * (c_(74, 60, 56) * (.55 + .45 * np.clip(-ny_, 0, 1))[..., None] + c_(58, 34, 20) * np.clip(.25 + ny_, 0, 1)[..., None])
    dia = (c_(214, 148, 88) * (luz ** .9)[..., None] + c_(116, 74, 46) * (.62 * ao ** 1.3)[..., None])
    C = (amb * (1 - ga)[..., None] * .92 + dia * ga[..., None] + som * .35) * tono
    C = C * (.80 + .20 * nz_)[..., None]
    F = np.zeros((H, W, 3), F32) + c_(13, 9, 8) if dentro is None else dentro
    T = C * (1 - hue[..., None]) + F * hue[..., None]
    return c, np.clip(T, 0, 255), hue, reduce(di, SS), ga


# ------------------------------------------------------------------ el bajorrelieve
def _poisson(gx, gy):
    """la superficie cuyas pendientes son (gx, gy), con bordes libres"""
    from scipy.fft import dctn, idctn
    H, W = gx.shape
    f = np.zeros((H, W))
    f[:, :-1] += gx[:, :-1]
    f[:, 1:] -= gx[:, :-1]
    f[:-1] += gy[:-1]
    f[1:] -= gy[:-1]
    q = dctn(f, type=2, norm='ortho')
    a, b = np.meshgrid(2 * np.cos(np.pi * np.arange(W) / W) - 2, 2 * np.cos(np.pi * np.arange(H) / H) - 2)
    q /= np.where(a + b == 0, 1, a + b)
    q[0, 0] = 0
    return idctn(q, type=2, norm='ortho')


def bajorrelieve(W=1920, H=1080, seed=7, hondo=.62, alfa=.42, escalon=9.0):
    """la montaña tallada en una tabla: alturas en px. Un tallista no copia los kilómetros: aplana los escalones y conserva las costillas.
    Se hace igual: se toman las pendientes del relieve real, se atenúan más cuanto más fuertes son y se vuelve a sumar la superficie."""
    f = os.path.join(M.CACHE, f'bajorrelieve_{W}.npz')
    ctx = Ctx(W, H, seed)
    if not os.path.exists(f):
        V = M.camara(W, H)
        D = np.where(V.D > 0, V.D, np.nan)
        F_ = W / 2 / np.tan(np.radians(M.FOCO / 2))
        den = M.dentro(W, H)
        l = np.log(np.where(np.isfinite(D), D, 1e5)).astype(F32)
        gx, gy = np.zeros_like(l), np.zeros_like(l)
        gx[:, :-1], gy[:-1] = -F_ * np.diff(l, axis=1), -F_ * np.diff(l, axis=0)
        # lo que asoma por detrás del collado no es el G I: se alisa hasta quedar en tabla rebajada
        fuera = den < .5
        m = np.hypot(gx, gy) + 1e-6
        k = hondo * alfa * np.log1p(m / alfa) / m
        gx, gy = gx * k, gy * k
        q = fuera.astype(np.uint8)
        sx, sy = np.zeros_like(q, bool), np.zeros_like(q, bool)
        sx[:, :-1], sy[:-1] = q[:, 1:] != q[:, :-1], q[1:] != q[:-1]
        gx, gy = np.where(fuera, 0, gx), np.where(fuera, 0, gy)
        gx[sx], gy[sy] = 0, 0
        # el escalón del contorno: la tabla rebajada queda por debajo del monte
        gx[:, :-1] += np.where(sx[:, :-1], np.where(q[:, 1:] > q[:, :-1], -escalon, escalon), 0)
        gy[:-1] += np.where(sy[:-1], np.where(q[1:] > q[:-1], -escalon, escalon), 0)
        # la base: que el relieve vuelva a la tabla por abajo, sin precipicio
        z = _poisson(gx, gy).astype(F32)
        z -= np.median(z[fuera])
        z = z - blur(np.where(fuera, 0, z), 210 * ctx.U) * .75 * den
        al_disco(f, z=z, den=den)
    q = np.load(f)
    z, den = q['z'], q['den']
    ve = blur(ctx.rng.standard_normal((H, W)).astype(F32), 70 * ctx.U, 1.2 * ctx.U)
    ve /= ve.std()
    # la gubia: escamas anchas que siguen la caída en el monte y corren a lo largo de la tabla en el cielo
    an = np.arctan2(*np.gradient(blur(z, 7 * ctx.U)))
    from alba import peina
    g = blur(ctx.rng.standard_normal((H, W)).astype(F32), 3.0 * ctx.U)
    g = peina(g, np.where(den > .5, an, .05).astype(F32), int(26 * ctx.U))
    g = np.abs(g / g.std())
    return ctx, (z + (.55 * g + .10 * ve) * ctx.U).astype(F32), den, ve


def rasante(z, az, el, n=150):
    """luz rasante: az en grados de pantalla (0 = desde la derecha, 90 = desde arriba) y elevación → luz 0..1"""
    a, e = np.radians(az), np.radians(el)
    d = np.array((np.cos(a) * np.cos(e), -np.sin(a) * np.cos(e), np.sin(e)))
    nx, ny, nz = normal(z)
    lam = np.clip(nx * d[0] + ny * d[1] + nz * d[2], 0, None)
    ho = np.hypot(d[0], d[1])
    return lam * (1 - sombra(z.astype(F32), d[0] / ho, d[1] / ho, d[2] / ho, n, 1.5, .10))


if __name__ == '__main__':
    import time
    t = time.time()
    if sys.argv[1] == 'celosia':
        c, T, hue, di, ga = pinta_celosia()
        cv2.imwrite(sys.argv[2], T[..., ::-1].astype(np.uint8), [1, 93])
    else:
        ctx, z, den, ve = bajorrelieve()
        l = rasante(z, 158, 20)
        C = (c_(24, 15, 11) + c_(226, 150, 84) * np.clip(l * 1.35, 0, 1.15)[..., None]) * (1 + .10 * ve)[..., None]
        cv2.imwrite(sys.argv[2], np.clip(C, 0, 255)[..., ::-1].astype(np.uint8), [1, 93])
    print(f'{time.time() - t:.1f} s')
