"""finales.py — los tres fondos del desenlace: el cielo que se abre desde debajo de la nieve, la lona de la carga y el Gasherbrum II de verdad.

    python finales.py hueco|lona|suelta|vuelta [boceto.jpg]     → cache/v_<nombre>.npz y .npy
"""
import sys

import cv2
import numpy as np

import fondos as FO
import motor as MO
import valle as VA
from base import F32, Ctx, blur, mix, smooth

W, H = 1920, 1080
c_ = lambda *a: np.array(a, F32)

# el glaciar al sureste del campo base, mirando al norte. El Gasherbrum II asoma a la derecha del centro. Copernicus DEM
VA.VISTAS['vuelta'] = (76.6681, 35.6774, 14, 343.6, dict(ancho=54.0, W=W, H=H, hor=800, claro=(318, 352)), VA.dia((236, 31), (255, 234, 206), (90, 112, 178), (32, 60, 158), (156, 184, 228), (158, 180, 222), 30, .45))


def campo(seed, *s):
    r = np.random.default_rng(seed)
    o = []
    for q in s:
        q = q if isinstance(q, tuple) else (q, q)
        n = blur(r.standard_normal((H, W)).astype(F32), *q)
        o.append(n / n.std())
    return o


def abierto(x, y, n=0.0):
    """< 1 dentro del hueco que abren las manos"""
    return np.hypot((x - 1235) / np.where(x < 1235, 745, 690), (y - 420) / np.where(y < 420, 640, 520)) + .055 * n


def estelas(seed, a, s, na, ns):
    """ruido alargado que sale de un punto: a = ángulo, s = distancia"""
    r = np.random.default_rng(seed)
    n = blur(r.standard_normal((512, 1024)).astype(F32), 3.0, 1.4)
    n = (n / n.std()).astype(F32)
    return cv2.remap(n, ((a / (2 * np.pi) + .5) * na % 1023).astype(F32), (s * ns % 511).astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def hueco():
    """el cielo de febrero visto desde el fondo: el sol, a la derecha y alto; nieve en polvo que vuela; y el borde de la nieve, encendido por donde le da"""
    y, x = np.mgrid[0:H, 0:W].astype(F32)
    n1, n2, n3 = campo(8, 160, 52, 17)
    dx, dy = x - 1610, (y - 30) / .86
    s, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    b = np.arctan2(-dx, dy)                                                                      # el mismo ángulo, con la costura hacia arriba, fuera del cuadro
    T = mix(c_(58, 90, 172), c_(26, 48, 120), smooth(250, 1250, s + 90 * n1)[..., None])
    T = mix(T, c_(150, 178, 226), (np.exp(-(s / 430) ** 2) * .85)[..., None])
    T = mix(T, c_(255, 244, 222), (np.exp(-(s / 165) ** 2))[..., None])
    e = estelas(4, b * .92 + .10 * n1 + s / 2600, s, 1500, .034) * .75 + estelas(9, b * .92 + s / 2600, s, 620, .018)          # la ventisca, a rachas que salen del sol
    nu = smooth(.35, 2.1, e + .4 * n2) * smooth(140, 420, s) * smooth(1500, 700, s)
    T = mix(T, c_(182, 200, 234), (nu * .58)[..., None])
    d = abierto(x, y, n2 * .9 + .7 * n1 + .28 * n3)
    # la pared de nieve: por la izquierda y por abajo mira al sol; por la derecha, no
    an = np.arctan2(y - 420, x - 1235)
    cara = smooth(-.55, .75, -(np.cos(an) * .80 + np.sin(an) * -.60))[..., None]
    hon = smooth(1.0, 1.26, d + .020 * n3)[..., None]
    sol_ = mix(c_(244, 243, 244), c_(104, 134, 200), hon ** .8)
    som = mix(c_(136, 162, 216), c_(46, 68, 138), hon ** .6)
    pared = mix(som, sol_, cara * (.72 + .28 * smooth(-.8, .5, n3))[..., None])
    pared = mix(pared, c_(17, 26, 70), smooth(1.16, 1.46, d)[..., None])
    m = smooth(.985, 1.005, d)[..., None]
    T = T * (1 - .30 * smooth(.86, 1.0, d)[..., None]) * (1 - m) + pared * m
    ru = np.where(d > .985, an + np.pi / 2 + .25 * n2, a + .18 * n1)
    return np.clip(T, 0, 255).astype(F32), np.where(d > .985, 3, np.where(nu > .4, 1, 0)).astype(np.uint8), ru.astype(F32), 1.3


NUDO = (835.0, 640.0)                                                          # dónde aprieta la cuerda


def lona(floja=False):
    """lona cobalto muy usada, tirante alrededor del nudo; la luz entra por la izquierda y arriba. floja: la misma, cuando ya nadie la aprieta"""
    y, x = np.mgrid[0:H, 0:W].astype(F32)
    n1, n2, n3 = campo(21, 230, 84, 26)
    dx, dy = x - NUDO[0] + 26 * n1, (y - NUDO[1]) * 1.15 + 22 * n1
    r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    q = np.random.default_rng(6)
    z = 30 * n1 + 9 * n2 + 1.7 * n3
    for k in range(0 if floja else 15):                                                          # tirantes: del nudo hacia fuera, cada uno a su aire
        a0 = -np.pi + (k + q.uniform(.15, .85)) * 2 * np.pi / 15
        an, la, am = q.uniform(.045, .11), q.uniform(330, 900), q.uniform(.5, 1.0)
        u = (a - a0 - q.normal(0, .10) * (r / 500) ** 1.4 + np.pi) % (2 * np.pi) - np.pi
        w_ = an * (1 + r / 1500)
        z += am * 15 * np.exp(-(u / w_) ** 2) * smooth(30, 170, r) * np.exp(-(r / la) ** 2) * np.minimum(r / 260, 1.5)
    cu = 760 - .055 * (x - 960) - 30 * np.exp(-((x - NUDO[0]) / 260) ** 2)
    z += -(3.5 if floja else 17) * np.exp(-((y - cu) / 52) ** 2)                                                     # el surco de la cuerda
    z += np.sin(x / 118 + 1.1 * n1) * 17 * smooth(cu + 50, cu + 300, y) + np.sin(x / 57 + 1.6 * n1) * 5 * smooth(cu + 60, cu + 200, y)          # por debajo, cuelga
    z += 16 * np.sin((x * .50 + y * .86) / 165 + 1.3 * n1) * (smooth(330, 800, r) * (y < cu) if not floja else 1.0)
    if floja:                                                                                    # cuelga: ondas largas, de arriba abajo
        z += 20 * np.sin(x / 168 + 1.2 * n1 + y / 900) * smooth(120, 420, y)
    z = blur(z.astype(F32), 3.0)
    gx, gy = np.gradient(z, axis=1) * 1.7, np.gradient(z, axis=0) * 1.7
    N = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
    l = np.clip((gx * .52 + gy * .56 + .66) * N, 0, 1.4)                                         # luz de arriba y de la izquierda
    ao = np.clip((blur(z, 50) - z) / 40, 0, 1)
    l = np.clip(l - .22 * ao - .10 * smooth(500, 1080, y) + .06 * smooth(1200, 200, x), 0, 1.3)
    T = mix(c_(15, 26, 76), c_(38, 69, 176), smooth(.20, .70, l)[..., None])
    T = mix(T, c_(112, 140, 232), (smooth(.72, 1.04, l) * .85)[..., None])
    ds = smooth(1.0, 2.6, n3 * .8 + n2 * .7)                                                     # roces y polvo de la morrena
    T = mix(T, c_(150, 150, 158), (ds * .16)[..., None])
    # el dobladillo y sus ojales, arriba
    b = 92 + 7 * n1
    T *= (1 - .42 * np.exp(-((y - b) / 3.2) ** 2) - .22 * np.exp(-((y - b + 58) / 3.0) ** 2))[..., None]
    for k, xo in enumerate((150, 610, 1075, 1545)):
        q = np.hypot(x - xo - 6 * n1, y - 62 - 5 * n1)
        an = np.exp(-((q - 21) / 6.5) ** 2)
        T = mix(T, c_(196, 190, 174) * (.62 + .55 * smooth(-20, 20, -(x - xo) - (y - 62)))[..., None], (an * .95)[..., None])
        T = mix(T, c_(16, 20, 40), smooth(15, 11, q)[..., None])
    ru = np.arctan2(gx, -gy)                                                                     # a lo largo del pliegue
    return np.clip(T, 0, 255).astype(F32), np.full((H, W), 3, np.uint8), ru.astype(F32), 1.4


def vuelta():
    T, reg, ru, D = VA.vista('vuelta')
    return T, reg, ru, np.where((reg == 2) | (reg == 4), 3.0, 1.0).astype(F32)


if __name__ == '__main__':
    n = sys.argv[1]
    T, reg, ru, fi = dict(hueco=hueco, lona=lona, suelta=lambda: lona(True), vuelta=vuelta)[n]()
    if len(sys.argv) > 2:
        cv2.imwrite(sys.argv[2], np.clip(T, 0, 255)[..., ::-1].astype(np.uint8))
        sys.exit()
    np.save(f'{MO.CACHE}T_{n}.npy', np.clip(T, 0, 255).astype(np.uint8))
    R, C = FO.pinta(T, reg, ru, seed=sum(map(ord, n)), firme=np.full((H, W), fi, F32) if np.ndim(fi) == 0 else fi, base=FO.lienzo(W, H, (22, 34, 84)) if n in ('lona', 'suelta') else None)
    FO.guarda(n, R, C)
    print(n, len(R['cnt']), 'trazos', flush=True)
