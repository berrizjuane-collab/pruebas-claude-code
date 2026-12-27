"""madera.py — la mesa del lodge, vista desde arriba. La misma veta sirve para la mesa entera, para la mesa bajo la mosca… y para el glaciar:
las fibras rodean los nudos como el hielo rodea una isla de roca.

Coordenadas en metros; el origen es donde se posa la mosca; x a la derecha, y hacia abajo.
"""
import numpy as np

PXM = 2590.0                                                                    # píxeles por metro en el plano de la mesa, con la cámara arriba
NUDOS = ((.0125, -.0068, .0024), (-.236, .118, .0100), (.300, -.128, .0120), (.062, .186, .0075), (-.330, -.150, .0085))      # x, y, radio: nudos de la tabla
JUNTAS = (-.205, -.0705, .0915, .235)
_r = np.random.default_rng(12)
_O = [(_r.normal(size=2) * f, _r.random() * 6.28, a) for f, a in ((3, .0060), (6, .0035), (11, .0022), (23, .0011), (60, .00040), (140, .00016))]


def corriente(x, y):
    """la línea de fibra por la que pasa cada punto: recta, ondulada, y abierta alrededor de los nudos"""
    s = y.copy() if hasattr(y, 'copy') else np.array(y, float)
    for f, p, a in _O:
        s = s + a * np.sin(f[0] * x * 1.0 + f[1] * y * 3.0 + p)
    for a, b, r in NUDOS:
        dx, dy = (x - a) * .52, y - b
        d2 = dx * dx + dy * dy
        s = s - dy * r * r / np.maximum(d2, r * r) * 1.0 * np.exp(-d2 / (30 * r * r))
    return s


def _ruido(x, y, f, seed, n=7):
    r = np.random.default_rng(seed)
    k, p = r.normal(size=(n, 2)) * f, r.random(n) * 6.28
    return sum(np.sin(k[i, 0] * x + k[i, 1] * y + p[i]) for i in range(n)) / np.sqrt(n / 2)


def tabla(y, x=0.0):
    return np.searchsorted(np.array(JUNTAS), np.asarray(y) + .0010 * np.sin(17 * x) + .0004 * np.sin(90 * x))


def veta(x, y, cerca=False):
    """→ color (lineal, 0–1), surco (0–1: rendijas entre tablas y grietas), y la corriente"""
    s = corriente(x, y)
    ta = tabla(y, x)
    ton = np.array((.94, .80, 1.06, .88, .98))[ta]
    q = s + ta * .37
    ani = .5 + .5 * np.sin(2 * np.pi * (q / .0058 + .55 * _ruido(x * .25, q * 1.0, 60, 3)))                       # los anillos: la madera de invierno, oscura y estrecha
    ani = ani ** 2.2
    lar = .5 + .5 * np.sin(2 * np.pi * q / .031 + 1.2 * _ruido(x * .3, q, 22, 4))
    fib = _ruido(x * 7, q * 330, 1.0, 5) * .5 + _ruido(x * 16, q * 900, 1.0, 6) * .35
    if cerca:
        fib = fib + _ruido(x * 60, q * 2600, 1.0, 7) * .35 + _ruido(x * 110, q * 6200, 1.0, 8) * .25
    man = _ruido(x, y, 9, 9)
    v = ton * (.80 + .16 * lar + .06 * man) * (1 - .40 * ani) * (1 + .13 * fib)
    c = np.array((.235, .118, .055))
    C = c * v[..., None] * (1 + np.array((-.05, .0, .10)) * (ani[..., None] - .4))
    gri = np.zeros(np.shape(s))
    for j in JUNTAS:
        gri = np.maximum(gri, np.exp(-((y + .0010 * np.sin(17 * x) + .0004 * np.sin(90 * x) - j) / .00115) ** 2))
    r = np.random.default_rng(31)
    for _ in range(26 if cerca else 16):                                                    # grietas de secado, a lo largo de la fibra
        x0, y0, la, an = r.uniform(-.34, .34), r.uniform(-.20, .20), r.uniform(.012, .05), r.uniform(.00022, .00050)
        s0 = float(corriente(np.array(x0), np.array(y0)))
        gri = np.maximum(gri, np.exp(-((s - s0) / an) ** 2) * np.exp(-((x - x0) / la) ** 4) * .9)
    if cerca:                                                                              # y las que hay cerca de la mosca
        for x0, y0, la, an in ((-.013, .0062, .0085, .00016), (.004, -.0118, .0100, .00020), (-.020, -.0060, .0070, .00014), (.021, .0085, .0075, .00018), (.006, .0135, .0095, .00015)):
            s0 = float(corriente(np.array(x0), np.array(y0)))
            gri = np.maximum(gri, np.exp(-((s - s0) / an) ** 2) * np.exp(-((x - x0) / la) ** 4))
    for a, b, ra in NUDOS:                                                                 # los nudos: anillos cerrados y oscuros
        d = np.hypot((x - a) * .72, y - b) / ra
        w = 1 / (1 + np.exp((d - 1.05) * 9))
        an = .5 + .5 * np.sin(d * 15 + 1.5 * np.sin(2 * np.arctan2(y - b, x - a)))
        C = C * (1 - w[..., None]) + np.array((.105, .046, .020)) * (.55 + .75 * an)[..., None] * w[..., None]
        gri = np.maximum(gri, .55 * np.exp(-((d - 1.05) / .14) ** 2))
    C = C * (1 - .86 * gri[..., None])
    return np.clip(C, 0, 1), np.clip(gri, 0, 1), s


def rumbo(x, y, e=2e-5):
    """hacia dónde corre la fibra (radianes, en pantalla)"""
    gx, gy = (corriente(x + e, y) - corriente(x - e, y)), (corriente(x, y + e) - corriente(x, y - e))
    return np.arctan2(-gx, gy)


def ventana(cx, cy, pxm, W=1920, H=1080):
    """los puntos de la mesa que caen en cada píxel de un cuadro centrado en (cx, cy)"""
    X, Y = np.meshgrid((np.arange(W) + .5 - W / 2) / pxm + cx, (np.arange(H) + .5 - H / 2) / pxm + cy)
    return X, Y


if __name__ == '__main__':
    import sys
    import cv2
    v = []
    for z in (1, 12):
        C, g, s = veta(*ventana(-.11 if z == 1 else 0, 0, PXM * z), cerca=z > 1)
        v.append(cv2.resize((255 * np.clip(C, 0, 1) ** (1 / 2.2)).astype(np.uint8)[..., ::-1], (960, 540), interpolation=cv2.INTER_AREA))
    cv2.imwrite(sys.argv[1], np.hstack(v))
