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


# ---------------------------------------------------------------------------- piezas (etapa 4: versión final)
def desplazar(a, dy=0, dx=0):
    """Desplaza un campo dy filas abajo y dx columnas a la derecha (rellena con ceros)."""
    out = np.zeros_like(a)
    H, W = a.shape[:2]
    ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
    xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
    out[yd, xd] = a[ys, xs]
    return out


def borde_roto(shape, rng, margen=0.05, rugosidad=0.02, celda=50, migas=0, suavidad=1.0, esquina=0.0):
    """Alfa de una losa de borde roto: distancia al rectángulo interior perturbada con ruido a dos escalas
    (mordiscos grandes y desmoronado fino), esquinas algo romas y, si `migas` > 0, trocitos sueltos junto al
    borde."""
    H, W = shape
    m = int(min(H, W) * margen)
    base = np.zeros(shape, bool)
    base[m:H - m, m:W - m] = True
    d = ndi.distance_transform_edt(base).astype(np.float32) - ndi.distance_transform_edt(~base).astype(np.float32)
    lim = rugosidad * min(H, W)
    r1 = ruido(shape, celda, rng, 3) - 0.5
    r2 = ruido(shape, max(3, celda / 6), rng, 2) - 0.5
    campo = d - lim * (1 + 2.2 * r1) - 0.35 * lim * r2 * 2
    if esquina > 0:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        cx = np.minimum(xx - m, W - m - xx); cy = np.minimum(yy - m, H - m - yy)
        campo = np.minimum(campo, (cx + cy) - esquina * min(H, W))
    alfa = suave(-suavidad, suavidad, campo)
    if migas:
        pts = rng.random((migas, 2)) * [W, H]
        dd = d[pts[:, 1].astype(int).clip(0, H - 1), pts[:, 0].astype(int).clip(0, W - 1)]
        pts = pts[(dd < -lim * 0.2) & (dd > -lim * 2.5)]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        for (px, py) in pts:
            r = rng.uniform(0.15, 0.45) * lim
            alfa = np.maximum(alfa, suave(r, r * 0.6, np.hypot(xx - px, yy - py)))
    return alfa.astype(np.float32)


def canto(alfa, prof, umbral=0.5):
    """La losa vista un poco desde arriba: su canto (el espesor) asoma por debajo.  Devuelve el alfa total, la
    máscara de la cara del canto y la profundidad (0 arriba, 1 abajo) de cada punto del canto."""
    top = alfa > umbral
    total = top.copy()
    t = np.full(alfa.shape, -1.0, np.float32)
    for k in range(1, int(prof) + 1):
        sh = desplazar(top.astype(np.uint8), dy=k).astype(bool)
        nuevo = sh & ~total
        t[nuevo] = k / prof
        total |= sh
    cara = (t >= 0).astype(np.float32)
    total_a = np.maximum(alfa, ndi.gaussian_filter(cara, 0.7))
    return total_a.astype(np.float32), cara, np.clip(t, 0, 1)


def con_sombra(rgb, alfa, dx=0.0, dy=0.012, desenfoque=0.018, opacidad=0.5, margen=0.04, color=(4, 16, 13)):
    """Pone la pieza sobre un lienzo transparente algo mayor, con su sombra proyectada (difusa, desplazada)."""
    H, W = alfa.shape
    M = int(min(H, W) * margen)
    H2, W2 = H + 2 * M, W + 2 * M
    a = np.zeros((H2, W2), np.float32)
    a[M:M + H, M:M + W] = alfa
    s = desplazar(a, int(dy * min(H, W)), int(dx * min(H, W)))
    s = ndi.gaussian_filter(s, desenfoque * min(H, W)) * opacidad
    s2 = ndi.gaussian_filter(desplazar(a, int(dy * 0.3 * min(H, W)), 0), desenfoque * 0.25 * min(H, W)) * opacidad * 0.6
    s = np.maximum(s, s2)
    c = np.zeros((H2, W2, 3), np.float32)
    c[M:M + H, M:M + W] = rgb
    alfa_out = a + s * (1 - a)
    col = (c * a[..., None] + np.array(color, np.float32) * (s * (1 - a))[..., None]) / np.maximum(alfa_out, 1e-4)[..., None]
    return col, alfa_out, M


def periodizar(col, alfa, t, r, b, l, k=60):
    """Quita las costuras de una pieza de 9 cortes con `border-image-repeat: round`.  El tramo que se repite en x
    (columnas l..W-r) y en y (filas t..H-b) se pega a sí mismo y a las esquinas por la misma junta: las bandas de
    ancho 2k alrededor de las dos líneas de corte pasan a ser iguales (la media de las dos), y se funden con el
    original hacia fuera.  Así, al repetir, el final de un tramo empalma con el principio del siguiente igual que
    con la esquina."""
    out_c, out_a = col.astype(np.float32).copy(), alfa.astype(np.float32).copy()
    for eje, (a0, a1) in ((1, (l, out_a.shape[1] - r)), (0, (t, out_a.shape[0] - b))):
        n = out_a.shape[eje]
        d = np.arange(-k, k, dtype=np.float32)
        w = 1.0 - suave(k * 0.3, k * 1.0, np.abs(d + 0.5))           # 1 junto a la junta, 0 a k píxeles
        i0, i1 = np.clip(a0 + d.astype(int), 0, n - 1), np.clip(a1 + d.astype(int), 0, n - 1)
        for arr in (out_c, out_a):
            A = np.take(arr, i0, axis=eje)
            B = np.take(arr, i1, axis=eje)
            G = (A + B) * 0.5
            forma = [1] * arr.ndim
            forma[eje] = 2 * k
            ww = w.reshape(forma)
            nA, nB = A + (G - A) * ww, B + (G - B) * ww
            if eje == 1:
                arr[:, i0] = nA; arr[:, i1] = nB
            else:
                arr[i0] = nA; arr[i1] = nB
    return out_c, out_a
