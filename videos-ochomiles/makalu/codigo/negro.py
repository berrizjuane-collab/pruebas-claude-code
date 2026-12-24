"""negro.py — la pincelada: un solo trazo de pintura negra, de cinco pantallas de ancho y casi cuarenta de largo, por el que baja la cámara.

El trazo es un lugar. Tiene coordenadas propias (x a lo ancho, y a lo largo, en píxeles de la película) y cada cerda del pincel deja siempre
la misma huella en el mismo sitio. Donde el pincel lleva menos carga las cerdas se separan, y por los huecos se ve lo que hay detrás.

    carga > 0    negro cerrado
    carga ≈ 0    pincel seco: unas cerdas pintan y otras no
    carga < 0    hueco

revela() pone el trazo sobre una imagen: cobertura por cerdas, relieve a luz rasante, la sombra que echa encima del cuadro y el color que
el cuadro le devuelve en los cantos.
"""
import os

import cv2
import numpy as np
from numba import njit, prange

from base import F32, blur

AQUI = os.path.dirname(os.path.abspath(__file__))
CA = os.path.join(AQUI, '..', 'cache')
ANCHO, PERIODO, SY = 5632, 16384, 4                       # ancho del trazo; cada cuánto se repite la huella a lo largo (nunca se ven dos vueltas a la vez)


def _norma(a):
    return (a - a.mean()) / (a.std() + 1e-9)


def huella():
    """(PERIODO/SY, ANCHO, 4) uint8: carga, altura, pendiente a lo ancho y brillo"""
    f = os.path.join(CA, 'huella.npy')
    if not os.path.exists(f):
        r = np.random.default_rng(8485)
        H, W = PERIODO // SY, ANCHO

        def cerdas(ancho, largo):
            """ruido estirado: ancho y largo en píxeles de la película; da la vuelta por abajo"""
            n = max(4, int(round(PERIODO / largo)))
            a = r.standard_normal((n, W), dtype=F32)
            a = np.concatenate([a[-3:], a, a[:3]])
            a = cv2.GaussianBlur(a, (0, 0), ancho, sigmaY=0.6)
            a = cv2.resize(a, (W, int((n + 6) * H / n)), interpolation=cv2.INTER_CUBIC)
            k = int(round(3 * H / n))
            return _norma(a[k:k + H])

        def nubes(ancho, largo):
            n, m = max(4, int(round(PERIODO / largo))), max(4, int(round(W / ancho)))
            a = r.standard_normal((n, m), dtype=F32)
            a = np.concatenate([a[-3:], a, a[:3]])
            a = cv2.resize(a, (W, int((n + 6) * H / n)), interpolation=cv2.INTER_CUBIC)
            k = int(round(3 * H / n))
            return _norma(a[k:k + H])
        # el pulso: la mano oscila entera, cada haz de cerdas va un poco a su aire, y a veces dos haces se juntan o se abren
        pulso = 30 * nubes(2600, 2100) + 17 * nubes(620, 760) + 7 * nubes(170, 330) + 2.2 * nubes(46, 120)
        jj, ii = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))
        dobla = lambda a: cv2.remap(a, (jj + pulso) % (W - 1), ii, cv2.INTER_CUBIC)
        viva = lambda a, an, la, k=0.8: a * np.clip(1 + k * nubes(an, la), 0.05, 2.4)             # cada cerda aprieta y afloja
        haces, grueso = cerdas(17, 1300), cerdas(75, 2300)
        carga = _norma(0.34 * cerdas(1.5, 240) + 0.70 * cerdas(4.5, 620) + 1.0 * haces + 0.85 * grueso + 0.50 * nubes(420, 1300) + 0.42 * nubes(60, 420))
        alto = _norma(0.42 * viva(cerdas(1.4, 380), 60, 260) + 0.85 * viva(cerdas(3.4, 800), 110, 420) + 0.95 * viva(cerdas(9.0, 1300), 220, 700) + 0.55 * viva(cerdas(26.0, 1900), 300, 900))
        carga, alto = _norma(dobla(carga)), _norma(dobla(alto))
        dx = _norma(cv2.GaussianBlur(np.gradient(alto, axis=1), (0, 0), 0.9, sigmaY=0.6))
        g = r.standard_normal((H, W), dtype=F32)                                   # el grano se estira al ampliarlo: se compensa a lo ancho
        g = _norma(nubes(260, 900) + 0.7 * nubes(900, 2600))                       # dónde brilla el negro y dónde se lo traga todo
        a8 = lambda a: np.clip(a * 32 + 128, 0, 255).astype(np.uint8)
        np.save(f, np.stack([a8(carga), a8(alto), a8(dx), a8(g)], -1))
    return np.load(f, mmap_mode='r')


def grano():
    f = os.path.join(CA, 'grano.npy')
    if not os.path.exists(f):
        r = np.random.default_rng(3)
        a = r.standard_normal((1024, 1024), dtype=F32)
        a = np.pad(a, 16, 'wrap')
        a = 0.75 * _norma(cv2.GaussianBlur(a, (0, 0), 0.85)) + 0.65 * _norma(cv2.GaussianBlur(a, (0, 0), 2.1))
        np.save(f, _norma(a[16:-16, 16:-16]).astype(F32))
    return np.load(f)


@njit(fastmath=True, inline='always')
def _s(a, b, x):
    t = (x - a) / (b - a)
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    return t * t * (3 - 2 * t)


@njit(parallel=True, fastmath=True, cache=True)
def _campos(T, G, L, k, H, W, cx, cy, z, ca, sa, on_a, on_l, on_f, tie, des, COV, ALT, DX, BRI, e, gg):
    """por cada píxel: dónde cae en el trazo, cuánta pintura hay y cómo le da la luz. des: desplazamiento a lo ancho (a 1/k), las cerdas apartadas"""
    ny, nx = T.shape[0], T.shape[1]
    for i in prange(H):
        fi = (i + 0.5) / k - 0.5
        fi = 0.0 if fi < 0 else fi
        i0 = min(int(fi), L.shape[0] - 2)
        ti = fi - i0
        for j in range(W):
            px, py = (j + 0.5 - W / 2) / z, (i + 0.5 - H / 2) / z
            x, y = cx + px * ca - py * sa, cy + px * sa + py * ca
            fj = (j + 0.5) / k - 0.5
            fj = 0.0 if fj < 0 else fj
            j0 = min(int(fj), L.shape[1] - 2)
            tj = fj - j0
            l = (L[i0, j0] * (1 - tj) + L[i0, j0 + 1] * tj) * (1 - ti) + (L[i0 + 1, j0] * (1 - tj) + L[i0 + 1, j0 + 1] * tj) * ti
            d = (des[i0, j0] * (1 - tj) + des[i0, j0 + 1] * tj) * (1 - ti) + (des[i0 + 1, j0] * (1 - tj) + des[i0 + 1, j0 + 1] * tj) * ti
            xs = x + d + on_a * np.sin(y / on_l + tie) + 0.35 * on_a * np.sin(y / (0.37 * on_l) - 1.7 * tie)
            u = xs / e - 0.5
            v = y / 4.0 / e - 0.5
            a = int(np.floor(u))
            b = int(np.floor(v))
            fu, fv = u - a, v - b
            a0, a1 = a % nx, (a + 1) % nx
            b0, b1 = b % ny, (b + 1) % ny
            w00, w01, w10, w11 = (1 - fu) * (1 - fv), fu * (1 - fv), (1 - fu) * fv, fu * fv
            c = T[b0, a0, 0] * w00 + T[b0, a1, 0] * w01 + T[b1, a0, 0] * w10 + T[b1, a1, 0] * w11
            h = T[b0, a0, 1] * w00 + T[b0, a1, 1] * w01 + T[b1, a0, 1] * w10 + T[b1, a1, 1] * w11
            s = T[b0, a0, 2] * w00 + T[b0, a1, 2] * w01 + T[b1, a0, 2] * w10 + T[b1, a1, 2] * w11
            g = gg * G[int(y) % 1024, int(x) % 1024]
            c = (c - 128) / 32
            COV[i, j] = _s(-on_f, on_f, c + l * 1.55 + 0.34 * g)
            ALT[i, j] = (h - 128) / 32 + 0.18 * g
            DX[i, j] = (s - 128) / 32
            BRI[i, j] = (T[b0, a0, 3] * (1 - fv) + T[b1, a0, 3] * fv - 128.0) / 32 + 0.55 * g


NOCHE = np.array((13.0, 13.0, 21.0), F32)
INDIGO = np.array((58.0, 63.0, 96.0), F32)


@njit(parallel=True, fastmath=True, cache=True)
def _compone(A, COV, ALT, DX, BRI, SOM, LUZ, luz_x, brillo, ex, OUT):
    H, W = COV.shape
    kh, kw = H // SOM.shape[0], W // SOM.shape[1]
    for i in prange(H):
        fi = max(0.0, (i + 0.5) / kh - 0.5)
        i0 = min(int(fi), SOM.shape[0] - 2)
        ti = fi - i0
        for j in range(W):
            fj = max(0.0, (j + 0.5) / kw - 0.5)
            j0 = min(int(fj), SOM.shape[1] - 2)
            tj = fj - j0
            a00, a01, a10, a11 = (1 - ti) * (1 - tj), (1 - ti) * tj, ti * (1 - tj), ti * tj
            c, h, d = COV[i, j], ALT[i, j], DX[i, j]
            so = SOM[i0, j0] * a00 + SOM[i0, j0 + 1] * a01 + SOM[i0 + 1, j0] * a10 + SOM[i0 + 1, j0 + 1] * a11
            # la cresta que mira a la luz, y el filo húmedo de alguna cerda
            r = max(0.0, luz_x * d) * (0.55 + 0.45 * _s(-0.6, 1.4, h))
            f = _s(1.3, 3.0, luz_x * d) * _s(0.0, 1.5, h)
            e = _s(-1.3, 1.9, BRI[i, j])
            v = brillo * (0.05 + 0.04 * h + e * (0.27 * r + 0.62 * f))
            v = 0.0 if v < 0 else v
            # los cantos de los huecos: pintura más gruesa, que recoge el color de lo que hay detrás
            borde = 4 * c * (1 - c)
            for q in range(3):
                g = LUZ[i0, j0, q] * a00 + LUZ[i0, j0 + 1, q] * a01 + LUZ[i0 + 1, j0, q] * a10 + LUZ[i0 + 1, j0 + 1, q] * a11
                n = NOCHE[q] * (1 + 0.10 * h) + INDIGO[q] * v + g * ex * (0.035 + 0.17 * abs(d) * 0.6 + 0.26 * borde)
                b = A[i, j, q] * (1 - 0.62 * so * (1 - 0.35 * c))
                OUT[i, j, q] = b + (n - b) * c


class Trazo:
    def __init__(self):
        self.T, self.G = np.ascontiguousarray(huella()), grano()
        self.niveles = {1: self.T}

    def nivel(self, z):
        """de lejos, la huella ya promediada: sin esto las cerdas parpadearían"""
        e = 1
        while e * z < 0.75 and e < 256:
            e *= 2
        if e not in self.niveles:
            h, w = self.T.shape[:2]
            self.niveles[e] = np.ascontiguousarray(cv2.resize(self.T, (w // e, h // e), interpolation=cv2.INTER_AREA))
        return self.niveles[e], e

    def revela(self, A, L, cam, des=None, onda=(0.0, 900.0, 0.0), filo=0.34, luz=-1.0, brillo=1.0, rebote=1.0):
        """A: lo que hay detrás, ya en pantalla (H, W, 3) float32 · L: carga a 1/8 de tamaño · cam: (x, y, zoom, giro en radianes) → imagen"""
        H, W = A.shape[:2]
        k = W // L.shape[1]
        L = L.astype(F32)
        des = np.zeros_like(L) if des is None else des.astype(F32)
        COV, ALT, DX, BRI = (np.empty((H, W), F32) for _ in range(4))
        x, y, z, g = cam
        T, e = self.nivel(z)
        _campos(T, self.G, L, k, H, W, x, y, z, np.cos(g), np.sin(g), onda[0], onda[1], filo, onda[2], des, COV, ALT, DX, BRI, e, min(1.0, z / .7) ** 2)
        if L.min() > 2.2:                                                          # negro cerrado: no hay nada que ver detrás
            SOM, LUZ = np.zeros((H // 8, W // 8), F32), np.zeros((H // 8, W // 8, 3), F32)
        else:
            c = cv2.resize(COV, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
            p = cv2.resize(A, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
            s = blur(np.roll(np.roll(c, 1, 1), 1, 0), 2.6)
            SOM = np.clip(1.25 * s - 0.12, 0, 1).astype(F32)
            q = p * (1 - c)[..., None]
            LUZ = np.stack([0.65 * blur(q[..., i], 3.0) + 0.75 * blur(q[..., i], 12.0) for i in range(3)], -1).astype(F32)
        O = np.empty((H, W, 3), F32)
        _compone(A.astype(F32), COV, ALT, DX, BRI, SOM, LUZ, luz, brillo, rebote, O)
        self.cov = COV
        return O


def malla(cam, W=1920, H=1080, k=8):
    """las coordenadas del trazo en cada punto de la rejilla de carga"""
    x, y, z, g = cam
    j, i = np.meshgrid((np.arange(W // k) + 0.5) * k - W / 2, (np.arange(H // k) + 0.5) * k - H / 2)
    return (x + (j * np.cos(g) - i * np.sin(g)) / z).astype(F32), (y + (j * np.sin(g) + i * np.cos(g)) / z).astype(F32)


if __name__ == '__main__':
    import sys
    import time
    from base import smooth
    A = cv2.imread('../salida/personas.png')[..., ::-1].astype(F32)
    P = cv2.imread('../salida/paisaje.png')[..., ::-1].astype(F32)
    t = Trazo()
    v = []
    for q, (B, f) in enumerate(((A, lambda x, y: 3.0 + 0 * x), (P, lambda x, y: 0.10 + 0.0 * x), (A, lambda x, y: 2.6 - 5.6 * smooth(760, 190, np.abs(x)) * smooth(900, 300, np.abs(y))),
                                (A, lambda x, y: 2.6 - 5.2 * smooth(260, 10, np.abs(x + 140)) * smooth(760, 200, np.abs(y))))):
        cam = (0.0 + 700 * q, 3000.0 * q, 1.0, 0.0)
        X, Y = malla(cam)
        L = f(X - cam[0], Y - cam[1])
        t.revela(B, L, cam)
        t0 = time.time()
        o = t.revela(B, L, cam)
        print(round(time.time() - t0, 3), 's')
        cv2.imwrite(f'{sys.argv[1]}/negro{q}.png', np.clip(o, 0, 255).astype(np.uint8)[..., ::-1])
        v.append(cv2.resize(o, (960, 540), interpolation=cv2.INTER_AREA))
    cv2.imwrite(sys.argv[1] + '/negro.png', np.vstack([np.hstack(v[:2]), np.hstack(v[2:])]).clip(0, 255).astype(np.uint8)[..., ::-1])
