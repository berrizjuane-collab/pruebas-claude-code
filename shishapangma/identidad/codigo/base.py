"""Herramientas comunes de las plantillas «Paiku»: ruido (también periódico), relieve iluminado a partir de un
mapa de alturas, sombras proyectadas, composición RGBA y trazos a mano alzada.

Todo trabaja en float32 a la resolución final de la pieza (2x de su tamaño CSS) y es determinista: cada pieza
recibe su propio generador con semilla fija.
"""
import math
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFilter

LUZ = np.array([-0.45, -0.62, 0.64], np.float32)        # luz de arriba a la izquierda (x a la derecha, y hacia abajo)
LUZ = LUZ / np.linalg.norm(LUZ)


def ruido(h, w, celda, rng, octavas=1, periodico=False):
    """Ruido de valor (fBm), media ~0 y desviación ~1.  `celda` en px.  `periodico`: la imagen tesela en x e y
    (la rejilla aleatoria se envuelve; conviene que h y w sean múltiplos de la celda de cada octava)."""
    out = np.zeros((h, w), np.float32)
    amp, tot, c = 1.0, 0.0, float(celda)
    for _ in range(octavas):
        gh, gw = max(2, int(round(h / c))), max(2, int(round(w / c)))
        g = rng.standard_normal((gh, gw)).astype(np.float32)
        z = ndi.zoom(g, (h / gh, w / gw), order=3, mode='grid-wrap' if periodico else 'reflect', grid_mode=True)
        if z.shape != (h, w):
            z = np.pad(z, ((0, max(0, h - z.shape[0])), (0, max(0, w - z.shape[1]))), mode='wrap')[:h, :w]
        out += amp * z
        tot += amp * amp
        amp *= 0.5
        c /= 2
    return out / math.sqrt(tot)


def suave(a, b, x):
    t = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def normales(alt, k=1.0, periodico=False):
    modo = 'wrap' if periodico else 'nearest'
    gx = ndi.sobel(alt, axis=1, mode=modo) / 8.0 * k
    gy = ndi.sobel(alt, axis=0, mode=modo) / 8.0 * k
    n = np.stack([-gx, -gy, np.ones_like(alt)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def iluminar(alt, k=1.0, periodico=False, brillo=0.0, dureza=24.0, luz=LUZ):
    """Lambert + especular (Blinn) de un mapa de alturas.  Devuelve (difusa 0..1, especular 0..1)."""
    n = normales(alt, k, periodico)
    lam = np.clip(n @ luz, 0, 1)
    if brillo <= 0:
        return lam.astype(np.float32), np.zeros_like(lam, np.float32)
    hv = luz + np.array([0, 0, 1], np.float32)
    hv = hv / np.linalg.norm(hv)
    esp = np.clip(n @ hv, 0, 1) ** dureza * brillo
    return lam.astype(np.float32), esp.astype(np.float32)


def rgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def mezcla(a, b, t):
    t = np.asarray(t, np.float32)
    if t.ndim == 2:
        t = t[..., None]
    return a + (b - a) * t


def a_rgba(col, alfa):
    out = np.concatenate([np.clip(col, 0, 255), np.clip(alfa, 0, 1)[..., None] * 255], -1)
    return Image.fromarray(out.astype(np.uint8), 'RGBA')


def con_sombra(pieza, desp=(0, 22), difuso=26, opacidad=0.55, margen=64, color=(4, 10, 24)):
    """Pone la pieza sobre un lienzo transparente con margen y su sombra proyectada (para usar sobre la web)."""
    w, h = pieza.size
    W, H = w + 2 * margen, h + 2 * margen
    a = np.zeros((H, W), np.float32)
    a[margen:margen + h, margen:margen + w] = np.asarray(pieza.split()[-1], np.float32) / 255.0
    s = ndi.shift(a, (desp[1], desp[0]), order=1)
    s = ndi.gaussian_filter(s, difuso / 2.0) * opacidad
    capa = np.zeros((H, W, 4), np.uint8)
    capa[..., :3] = color
    capa[..., 3] = np.clip(s * 255, 0, 255).astype(np.uint8)
    lienzo = Image.fromarray(capa, 'RGBA')
    lienzo.alpha_composite(pieza, (margen, margen))
    return lienzo


def borde_irregular(h, w, rng, amp=3.0, celda=26.0, esquina=14.0):
    """Alfa 0..1 de un rectángulo con el borde ligeramente irregular y esquinas suavizadas."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy])
    n = ruido(h, w, celda, rng, 2) * amp
    # esquinas redondeadas
    cx = np.clip(xx, esquina, w - 1 - esquina)
    cy = np.clip(yy, esquina, h - 1 - esquina)
    dc = esquina - np.hypot(xx - cx, yy - cy)
    d = np.minimum(d, dc)
    return np.clip((d + n) / 1.6, 0, 1).astype(np.float32), d


def lineas(img, segs, color, ancho=1.0):
    d = ImageDraw.Draw(img, 'RGBA')
    for s in segs:
        d.line(s, fill=color, width=max(1, int(round(ancho))))
    return img


def capa_trazos(h, w, n, rng, largo=(4, 16), colores=((150, 130, 115),), alfa=(0.05, 0.18), ancho=(0.6, 1.3),
                angulo=None, curva=4.0, periodico=False, mascara=None):
    """Fibras o pelos sueltos dibujados con PIL a 2x (y reducidos) para que el antialias sea fino.  Devuelve RGBA
    float32 (h, w, 4) con alfa premultiplicable."""
    S = 2
    img = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, 'RGBA')
    for _ in range(int(n)):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        if mascara is not None and mascara[int(min(y, h - 1)), int(min(x, w - 1))] < 0.5:
            continue
        L = rng.uniform(*largo)
        a = rng.uniform(-math.pi, math.pi) if angulo is None else angulo + rng.normal(0, 0.35)
        c = colores[rng.integers(len(colores))]
        al = int(255 * rng.uniform(*alfa))
        mx, my = x + L * 0.5 * math.cos(a) + rng.normal(0, curva * 0.4), y + L * 0.5 * math.sin(a) + rng.normal(0, curva * 0.4)
        ex, ey = x + L * math.cos(a), y + L * math.sin(a)
        pts = [(x, y), (mx, my), (ex, ey)]
        offs = [(0, 0)]
        if periodico:
            offs = [(ox, oy) for ox in (-w, 0, w) for oy in (-h, 0, h)]
        for ox, oy in offs:
            q = [((px + ox) * S, (py + oy) * S) for px, py in pts]
            d.line(q, fill=(int(c[0]), int(c[1]), int(c[2]), al), width=max(1, int(round(rng.uniform(*ancho) * S))))
    img = img.resize((w, h), Image.LANCZOS)
    return np.asarray(img).astype(np.float32) / 255.0


def sobre(col, capa):
    """Compone una capa RGBA float (0..1) sobre un color float (0..255)."""
    a = capa[..., 3:4]
    return col * (1 - a) + capa[..., :3] * 255.0 * a


def zona(x, y, w, h, W, H, nota=''):
    """Zona segura en px y en % de la imagen final (con margen de sombra incluido)."""
    return dict(px=[int(x), int(y), int(w), int(h)],
                pct=[round(x / W * 100, 2), round(y / H * 100, 2), round(w / W * 100, 2), round(h / H * 100, 2)], nota=nota)
