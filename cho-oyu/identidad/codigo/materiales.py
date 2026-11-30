"""Utilidades de los materiales de las plantillas del Cho Oyu (etapa 3): ruido, Voronoi, relieve y luz.

Todo se pinta a partir de un campo de alturas: las normales salen del gradiente y la luz es lambertiana con
brillo especular (Blinn-Phong) y, para el metal, un reflejo de entorno.  Las imágenes son RGBA (la forma de cada
plantilla es su canal alfa) y deterministas: la misma semilla da los mismos píxeles.
"""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree


def hexa(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mezcla(a, b, t):
    t = np.asarray(t, np.float32)
    if t.ndim == 2:
        t = t[..., None]
    return a + (b - a) * t


def ruido(shape, celda, rng, octavas=4, ganancia=0.5, aniso=(1.0, 1.0)):
    """Ruido de valor fBm en [0, 1].  `celda` en píxeles para la primera octava; aniso = (estira y, estira x)."""
    H, W = shape
    out = np.zeros(shape, np.float32)
    a, tot, c = 1.0, 0.0, float(celda)
    for _ in range(octavas):
        gh = max(3, int(H / (c * aniso[0])) + 3)
        gw = max(3, int(W / (c * aniso[1])) + 3)
        g = rng.random((gh, gw)).astype(np.float32)
        z = ndi.zoom(g, ((H + 4) / (gh - 1), (W + 4) / (gw - 1)), order=3)
        out += a * z[2:H + 2, 2:W + 2]
        tot += a
        a *= ganancia
        c /= 2.0
    return np.clip(out / tot, 0, 1)


def torcer(campo, dx, dy):
    """Deforma un campo con desplazamientos (en píxeles)."""
    H, W = campo.shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return ndi.map_coordinates(campo, [yy + dy, xx + dx], order=1, mode='reflect')


def voronoi(shape, n, rng, puntos=None, torsion=None):
    """Distancias F1, F2 al primer y segundo punto más cercano y el índice de celda.  Con `torsion` = (dx, dy)
    se deforman las coordenadas antes de buscar (celdas de borde irregular)."""
    H, W = shape
    if puntos is None:
        puntos = rng.random((n, 2)) * [W, H]
    arbol = cKDTree(puntos)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if torsion is not None:
        xx = xx + torsion[0]
        yy = yy + torsion[1]
    d, i = arbol.query(np.stack([xx.ravel(), yy.ravel()], -1), k=2)
    return d[:, 0].reshape(H, W).astype(np.float32), d[:, 1].reshape(H, W).astype(np.float32), \
        i[:, 0].reshape(H, W), puntos


def normales(h, escala=1.0):
    gy, gx = np.gradient(h.astype(np.float32) * escala)
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def luz(n, az=135.0, el=30.0):
    """Vector hacia la luz: az en grados desde arriba en sentido horario (0 = arriba, 90 = derecha)."""
    a, e = np.radians(az), np.radians(el)
    return np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], np.float32)


def difusa(n, L):
    return np.clip((n * L).sum(2), 0, 1)


def especular(n, L, brillo=40.0):
    Hv = L + np.array([0, 0, 1], np.float32)
    Hv = Hv / np.linalg.norm(Hv)
    return np.clip((n * Hv).sum(2), 0, 1) ** brillo


def oclusion(h, radio):
    """Oclusión ambiental barata: cuánto más bajo está un punto que su entorno."""
    return np.clip((ndi.gaussian_filter(h, radio) - h) * 4.0, 0, 1)


def borde_irregular(shape, rng, margen=0.04, rugosidad=0.018, celda=40, radio=0.03, suavidad=1.2):
    """Máscara alfa de un rectángulo de bordes irregulares (como una losa cortada): distancia al borde menos
    ruido, con esquinas redondeadas."""
    H, W = shape
    m = int(min(H, W) * margen)
    base = np.zeros(shape, bool)
    base[m:H - m, m:W - m] = True
    d = ndi.distance_transform_edt(base).astype(np.float32)
    r = ruido(shape, celda, rng, 4) - 0.5
    lim = rugosidad * min(H, W)
    alfa = suave(-suavidad, suavidad, d - lim - r * 2 * lim)
    if radio > 0:
        rr = radio * min(H, W)
        alfa = alfa * suave(0, 1.5, ndi.distance_transform_edt(ndi.binary_erosion(base, iterations=1)) - 0.0 + rr * 0)
    return alfa


def guardar(rgb, alfa, ruta, calidad=82):
    from PIL import Image
    a = np.clip(alfa, 0, 1)[..., None] * 255
    im = np.concatenate([np.clip(rgb, 0, 255), a], 2).astype(np.uint8)
    Image.fromarray(im, 'RGBA').save(ruta, 'WEBP', quality=calidad, method=6)
