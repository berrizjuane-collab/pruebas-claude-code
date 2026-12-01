#!/usr/bin/env python3
"""Letreros de lodge pintados a mano: las plantillas de la identidad «Thak Khola» (Dhaulagiri).

    python3 letreros.py <carpeta_salida> [pieza,pieza,...]

Cada pieza es un PNG RGBA a 2x del tamaño de uso, con su sombra proyectada; web.py las pasa a WebP y escribe
plantillas.json con la zona segura de cada una (el rectángulo donde puede ir texto) y, en las de 9 cortes, los
cortes para `border-image`.

Familias
  cartel      cartel_portada                    gran letrero de entrada, con tejadillo de pizarra y franjas de chorten
  letrero     letrero_<pintura>_<desgaste>      tabla de tres tablones colgada con alambre (capítulos)
              letrero_<pintura>_chorten         con las franjas roja, blanca y gris en el extremo izquierdo
  tablon      tablon_<pintura>_9                9 cortes para bloques de texto de cualquier tamaño (centro repetible)
  tablilla    tablilla_<pintura>                placa pequeña colgada de un clavo (cifras, altímetro)
  flecha      flecha_<pintura>_<der|izq>        señal de sendero clavada a su poste (navegación)
  pizarra     pizarra_menu                      la pizarra del menú del lodge, con restos de tiza (anécdotas)
  friso       friso_chorten                     viga repetible en x con las franjas de chorten (separadores, barra)

Pinturas: cal (#EEE8DD), pizarra (#45505C), rojo de chorten (#A8322C) y madera sin pintar.
Desgastes: nuevo (poca pintura saltada) y gastado (sol, desconchones, óxido de los clavos).
Todo es determinista: cada pieza tiene su semilla.
"""
import os
import sys
import json
import math
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OUT = sys.argv[1] if len(sys.argv) > 1 else 'letreros_png'
SEL = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None
os.makedirs(OUT, exist_ok=True)


def rgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


CAL, PIZARRA, ROJO, HOLLIN, HUMO, YAK, MANZANO = (rgb(c) for c in
    ('EEE8DD', '45505C', 'A8322C', '2B2320', '1E1917', '8A7B6E', '86963F'))
PINTURAS = {'cal': CAL, 'pizarra': PIZARRA, 'rojo': ROJO}
MADERA = rgb('7A6A5E')          # pino curtido al sol y al humo, gris pardo
MADERA_OSC = rgb('3A302B')
OXIDO = rgb('8A4A2C')
HIERRO = rgb('4A4A50')
LUZ = np.array([-0.48, -0.62, 0.62], np.float32)
LUZ /= np.linalg.norm(LUZ)
SOMBRA = rgb('0E0B0A')


# ============================================================================================ ruido
def ruido(h, w, sy, sx, seed, wrap=False):
    """Ruido gaussiano filtrado (anisótropo), normalizado a desviación 1."""
    r = np.random.default_rng(seed).standard_normal((h, w)).astype(np.float32)
    n = ndi.gaussian_filter(r, (sy, sx), mode='wrap' if wrap else 'reflect')
    return n / (n.std() + 1e-8)


def fbm(h, w, sig, seed, wrap=False, aniso=1.0):
    out = np.zeros((h, w), np.float32)
    a, tot = 1.0, 0.0
    for k, s in enumerate(sig):
        out += a * ruido(h, w, s, s * aniso, seed + 31 * k, wrap)
        tot += a
        a *= 0.55
    return out / tot


def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def mezclar(a, b, t):
    t = np.asarray(t, np.float32)
    if t.ndim == a.ndim - 1:
        t = t[..., None]
    return a + (b - a) * t


# ============================================================================================ madera
def veta(h, w, seed, vertical=False, wrap=False, escala=1.0):
    """Tono (≈0..1) y relieve de la veta de un tablón: anillos ondulados, fibras finas y algún nudo."""
    if vertical:
        t, r = veta(w, h, seed, False, wrap, escala)
        return t.T.copy(), r.T.copy()
    rng = np.random.default_rng(seed)
    yy = np.arange(h, dtype=np.float32)[:, None] * np.ones((1, w), np.float32)
    xx = np.ones((h, 1), np.float32) * np.arange(w, dtype=np.float32)[None, :]
    alab = ruido(h, w, 10 * escala, 160 * escala, seed + 1, wrap) * 9 * escala + ruido(h, w, 3, 40, seed + 2, wrap) * 2.2
    periodo = 7.0 * escala * (1 + 0.25 * ruido(h, w, 30, 200, seed + 3, wrap))
    anillos = 0.5 + 0.5 * np.sin(2 * np.pi * (yy + alab) / periodo)
    anillos = anillos ** 2.2
    fibras = ruido(h, w, 0.7, 26 * escala, seed + 4, wrap)
    poros = ruido(h, w, 0.6, 3.5, seed + 5, wrap)
    tono = 0.52 * anillos + 0.18 * np.tanh(fibras) + 0.06 * poros
    rel = 0.55 * anillos + 0.35 * np.tanh(fibras) + 0.10 * poros
    # nudos: deforman los anillos alrededor y oscurecen el centro
    if not wrap:
        for _ in range(rng.integers(0, 3)):
            cx, cy = rng.uniform(0.12, 0.88) * w, rng.uniform(0.25, 0.75) * h
            rx, ry = rng.uniform(10, 22) * escala, rng.uniform(6, 12) * escala
            d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
            nudo = np.exp(-d * d * 1.2)
            tono = tono * (1 - 0.65 * nudo) + 0.12 * nudo + 0.25 * np.exp(-((d - 1.6) ** 2) * 3) * np.sin(d * 9) * 0.5
            rel = rel - 0.8 * nudo
    tono = (tono - tono.min()) / (np.ptp(tono) + 1e-6)
    return tono.astype(np.float32), rel.astype(np.float32)


def color_madera(tono, sombra=0.0):
    base = mezclar(MADERA_OSC[None, None, :] * np.ones_like(tono)[..., None], MADERA[None, None, :] * np.ones_like(tono)[..., None],
                   0.35 + 0.65 * tono)
    return base * (1 - 0.35 * sombra)


# ============================================================================================ geometría
def rrect(w, h, x0, y0, x1, y1, rad, aa=1.2):
    """Máscara antialias de un rectángulo redondeado."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    qx = np.maximum(np.maximum(x0 + rad - xx, xx - (x1 - rad)), 0)
    qy = np.maximum(np.maximum(y0 + rad - yy, yy - (y1 - rad)), 0)
    dist = np.sqrt(qx * qx + qy * qy) - rad
    inside = (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)
    d = np.where(inside, dist, np.maximum(dist, np.maximum(np.maximum(x0 - xx, xx - x1), np.maximum(y0 - yy, yy - y1))))
    return np.clip(0.5 - d / aa, 0, 1).astype(np.float32)


def poligono(w, h, pts, ss_=3):
    from PIL import ImageDraw
    im = Image.new('L', (w * ss_, h * ss_), 0)
    ImageDraw.Draw(im).polygon([(x * ss_, y * ss_) for x, y in pts], fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255


def dist_borde(m):
    """Distancia (px) al borde de una máscara binaria, hacia dentro."""
    return ndi.distance_transform_edt(m > 0.5).astype(np.float32)


def sombreado(rel, k=1.0):
    gy, gx = np.gradient(rel * k)
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    lam = np.clip((n @ LUZ) / LUZ[2], 0, 2)
    return lam


# ============================================================================================ pintura
def pintar(col_madera, rel, area, pintura, desgaste, seed, bordes=None, wrap=False, desvaido=0.0, grano=None):
    """Capa de pintura sobre la madera: pinceladas horizontales, desconchones (más en los bordes, en las juntas y
    siguiendo la veta), decoloración por el sol arriba y suciedad abajo.  Devuelve color, relieve y máscara."""
    h, w = area.shape
    pinc = ruido(h, w, 1.6, 70, seed + 11, wrap) * 0.6 + ruido(h, w, 0.8, 18, seed + 12, wrap) * 0.3
    c = pintura[None, None, :] * (1 + 0.05 * pinc[..., None])
    # desconchones: alargados según la veta, concentrados en cantos y juntas, y en las vetas blandas
    salto = fbm(h, w, (4, 9, 20), seed + 13, wrap, aniso=4.5) + 0.3 * ruido(h, w, 0.8, 12, seed + 14, wrap)
    if grano is not None:
        salto = salto + 0.9 * (grano - 0.5)
    if bordes is not None:
        salto = salto + 2.1 * np.exp(-bordes / 10.0) + 0.7 * np.exp(-bordes / 34.0)
    umbral = {'nuevo': 2.6, 'gastado': 1.55, 'muy': 0.9}[desgaste]
    chip = ss(umbral, umbral + 0.18, salto) * area
    pint = area * (1 - chip)
    # escalón del borde de la pintura (relieve) y sombra fina al pie del desconchón
    rel = rel + 0.9 * pint
    # decoloración: arriba más clara (sol), abajo polvo; algo de churretes verticales
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    sol = (1 - yy) * (0.10 if desgaste != 'nuevo' else 0.04) + desvaido
    churre = np.clip(ruido(h, w, 90, 7, seed + 15, wrap) - 1.7, 0, None) * (0.10 if desgaste != 'nuevo' else 0.0)
    c = mezclar(c, np.array([0.92, 0.90, 0.86], np.float32)[None, None, :] * np.ones_like(c), sol * 0.6)
    c = c * (1 - churre[..., None]) * (1 - 0.10 * yy[..., None] * (desgaste != 'nuevo'))
    col = mezclar(col_madera, c, pint)
    return col, rel, pint


# ============================================================================================ salida
def componer(col, alpha, nombre, extra=None, sombra=(14, 22, 26, 0.62), margen=None):
    """Añade la sombra proyectada (desplazada y difusa) por debajo y guarda el PNG RGBA."""
    h, w = alpha.shape
    dx, dy, sig, op = sombra
    sh = ndi.shift(alpha, (dy, dx), order=1, mode='constant')
    sh = ndi.gaussian_filter(sh, sig) * op
    a = alpha + sh * (1 - alpha)
    c = (col * alpha[..., None] + SOMBRA[None, None, :] * (sh * (1 - alpha))[..., None]) / np.maximum(a, 1e-4)[..., None]
    rgba = np.concatenate([np.clip(c, 0, 1), np.clip(a, 0, 1)[..., None]], -1)
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(OUT, nombre + '.png'))
    meta = dict(ancho=w, alto=h)
    if extra:
        meta.update(extra)
    META[nombre] = meta
    print('ok', nombre, w, 'x', h, flush=True)


META = {}


def alambre(col, alpha, p0, p1, grosor=3.0, color=HIERRO):
    """Alambre de colgar, con brillo en un costado."""
    h, w = alpha.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    (x0, y0), (x1, y1) = p0, p1
    vx, vy = x1 - x0, y1 - y0
    L2 = vx * vx + vy * vy
    t = np.clip(((xx - x0) * vx + (yy - y0) * vy) / L2, 0, 1)
    d = np.hypot(xx - (x0 + t * vx), yy - (y0 + t * vy))
    m = np.clip(grosor / 2 + 0.6 - d, 0, 1)
    brillo = np.clip(1 - np.abs(d - grosor * 0.15) / (grosor * 0.35), 0, 1) * 0.35
    c = color[None, None, :] * (1 + brillo[..., None])
    col[:] = mezclar(col, c, m)
    alpha[:] = np.maximum(alpha, m)


def clavo(col, rel, alpha, cx, cy, r, oxido=0.5, seed=0):
    h, w = alpha.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(xx - cx, yy - cy)
    m = np.clip(r + 0.7 - d, 0, 1)
    cabeza = np.clip(1 - d / r, 0, 1)
    rel += 3.0 * np.sqrt(np.maximum(cabeza, 0)) * m
    tono = HIERRO * (0.8 + 0.5 * np.clip(-(xx - cx) / r - (yy - cy) / r, -1, 1)[..., None] * 0.4)
    col[:] = mezclar(col, tono, m)
    # chorretón de óxido hacia abajo
    if oxido > 0:
        rng = np.random.default_rng(seed)
        largo = r * rng.uniform(5, 11) * oxido
        ancho = r * rng.uniform(0.7, 1.1)
        f = np.exp(-((xx - cx - rng.uniform(-1, 1) * 0.15 * (yy - cy)) / ancho) ** 2) * ss(cy - r * 0.2, cy + r, yy) * \
            np.exp(-np.maximum(yy - cy, 0) / max(largo, 1))
        f *= (0.7 + 0.3 * ruido(h, w, 2, 1, seed + 9)) * (1 - m)
        col[:] = mezclar(col, OXIDO[None, None, :] * np.ones_like(col), np.clip(f * 0.55 * oxido, 0, 1))
        anillo = np.exp(-((d - r * 1.5) / (r * 0.8)) ** 2) * 0.25 * oxido
        col[:] = mezclar(col, OXIDO[None, None, :] * np.ones_like(col), anillo * (1 - m))


# ============================================================================================ tabla genérica
def tabla(W, H, seed, pintura='cal', desgaste='gastado', tablones=3, marco=44, pintar_marco=False, chorten=None,
          clavos=True, radio=10, contorno=None, veta_vertical_marco=True, oxido=1.0, junta_k=1.0):
    """Tabla de tablones horizontales con marco.  Devuelve (col, rel, alpha, panel) donde `panel` es la máscara del
    campo pintado (para calcular la zona segura).  `chorten`: None, 'izq', 'der' o 'ambos'."""
    rng = np.random.default_rng(seed)
    alpha = rrect(W, H, 0, 0, W - 1, H - 1, radio) if contorno is None else contorno
    # contorno irregular: bordes mordidos
    mord = fbm(H, W, (2, 6), seed + 1)
    db = dist_borde(alpha)
    alpha = alpha * ss(-0.2, 0.6, db - 1.6 * np.clip(mord - 0.6, 0, None))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # tablones
    ph = (H - 2 * marco) / tablones
    tono = np.zeros((H, W), np.float32); rel = np.zeros((H, W), np.float32)
    for k in range(tablones):
        y0 = int(marco + k * ph) - 2; y1 = int(marco + (k + 1) * ph) + 2
        y0 = max(0, y0); y1 = min(H, y1)
        t, r = veta(y1 - y0, W, seed + 100 + k, escala=1.0)
        tono[y0:y1] = t * rng.uniform(0.85, 1.1) + rng.uniform(-0.06, 0.06)
        rel[y0:y1] = r * 0.9 + rng.uniform(-0.6, 0.6)
    # juntas entre tablones
    for k in range(1, tablones):
        yj = marco + k * ph
        junta = np.exp(-((yy - yj) / 2.6) ** 2)
        rel -= 5.0 * junta * junta_k
        tono = tono * (1 - 0.6 * junta * junta_k)
    # marco: travesaños (veta horizontal) y largueros (veta vertical)
    interior = ((xx >= marco) & (xx <= W - 1 - marco) & (yy >= marco) & (yy <= H - 1 - marco)).astype(np.float32)
    interior = ndi.gaussian_filter(interior, 0.8)
    en_marco = 1 - interior
    if marco > 0:
        tv, rv = veta(H, marco + 4, seed + 7, vertical=True)
        tv2, rv2 = veta(H, marco + 4, seed + 8, vertical=True)
        th_, rh_ = veta(marco + 4, W, seed + 9)
        th2, rh2 = veta(marco + 4, W, seed + 10)
        T = tono.copy(); Rr = rel.copy()
        T[:marco + 4] = th_; Rr[:marco + 4] = rh_
        T[H - marco - 4:] = th2; Rr[H - marco - 4:] = rh2
        lado = (xx < marco) | (xx > W - 1 - marco)
        diag = (np.minimum(xx, W - 1 - xx) < np.minimum(yy, H - 1 - yy))     # inglete: el larguero manda en las esquinas
        usa_v = lado & diag | (lado & (yy > marco) & (yy < H - 1 - marco))
        T[:, :marco + 4] = np.where(usa_v[:, :marco + 4], tv, T[:, :marco + 4])
        Rr[:, :marco + 4] = np.where(usa_v[:, :marco + 4], rv, Rr[:, :marco + 4])
        T[:, W - marco - 4:] = np.where(usa_v[:, W - marco - 4:], tv2, T[:, W - marco - 4:])
        Rr[:, W - marco - 4:] = np.where(usa_v[:, W - marco - 4:], rv2, Rr[:, W - marco - 4:])
        tono = tono * interior + T * en_marco * 0.82
        # el marco sobresale, con bisel hacia fuera y hacia dentro
        dmi = ndi.distance_transform_edt(en_marco > 0.5).astype(np.float32)
        bisel = ss(0, 14, dmi) * ss(0, 12, db)
        rel = rel * interior + (Rr * en_marco) + en_marco * (16.0 * bisel)
        # sombra del marco sobre el campo (ambiente)
        ao = ndi.gaussian_filter(en_marco, 9) * interior
        tono = tono * (1 - 0.55 * ao)
    col = color_madera(tono)
    # pintura
    panel = interior.copy() if not pintar_marco else alpha.copy()
    bordes = np.minimum(dist_borde(panel), dist_borde(alpha) + 4)
    for k in range(1, tablones):
        bordes = np.minimum(bordes, (np.abs(yy - (marco + k * ph)) + 1) / max(junta_k, 0.2))
    if pintura in PINTURAS:
        col, rel, pint = pintar(col, rel, panel, PINTURAS[pintura], desgaste, seed + 20, bordes, grano=tono)
    else:
        pint = np.zeros_like(panel)
        col = col * (1 + 0.08 * ruido(H, W, 1, 30, seed + 21)[..., None])     # aceite y polvo
    # franjas de chorten (rojo, cal, pizarra) en los extremos del campo
    zona_chorten = np.zeros_like(panel)
    if chorten:
        bw = (W - 2 * marco) * 0.042
        lados = ['izq', 'der'] if chorten == 'ambos' else [chorten]
        for ld in lados:
            for j, c in enumerate((ROJO, CAL, PIZARRA)):
                if ld == 'izq':
                    x0 = marco + j * bw; x1 = x0 + bw
                else:
                    x1 = W - 1 - marco - j * bw; x0 = x1 - bw
                fr = ((xx >= x0) & (xx < x1)).astype(np.float32) * panel
                fr = ndi.gaussian_filter(fr, 0.7)
                col, rel, _ = pintar(col, rel, fr, c, 'nuevo' if desgaste == 'nuevo' else 'gastado', seed + 40 + j + (7 if ld == 'der' else 0),
                                     np.minimum(bordes, np.minimum(np.abs(xx - x0), np.abs(xx - x1)) + 2))
                zona_chorten = np.maximum(zona_chorten, fr)
    # clavos en las puntas de cada tablón
    if clavos:
        for k in range(tablones):
            yc = marco + (k + 0.5) * ph
            for xc in (marco + 22, W - 1 - marco - 22):
                if chorten and ((chorten in ('izq', 'ambos') and xc < W / 2) or (chorten in ('der', 'ambos') and xc > W / 2)):
                    xc = xc + (1 if xc < W / 2 else -1) * (W - 2 * marco) * 0.042 * 3
                clavo(col, rel, alpha, xc + rng.uniform(-3, 3), yc + rng.uniform(-4, 4), 6.5,
                      oxido=oxido * (0.4 if desgaste == 'nuevo' else 1.0), seed=seed + 60 + k * 2 + (xc > W / 2))
    # luz
    lam = sombreado(rel, 0.55)
    ao = 1 - 0.35 * np.clip(ndi.gaussian_filter(rel, 6) - rel, 0, 6) / 6
    col = col * (0.62 + 0.42 * lam[..., None]) * ao[..., None]
    # canto exterior en sombra
    col = col * (0.72 + 0.28 * ss(0, 6, db))[..., None]
    return np.clip(col, 0, 1), rel, alpha, panel * (1 - zona_chorten)


def zona_segura(panel, pad):
    """Rectángulo (en px) del campo pintado menos un margen."""
    ys, xs = np.nonzero(panel > 0.9)
    x0, x1, y0, y1 = xs.min() + pad, xs.max() - pad, ys.min() + pad, ys.max() - pad
    return [int(x0), int(y0), int(x1 - x0), int(y1 - y0)]


def con_margen(col, alpha, panel, m_lados, m_arriba, m_abajo):
    """Coloca la tabla en un lienzo mayor (para alambres y sombra)."""
    h, w = alpha.shape
    H, W = h + m_arriba + m_abajo, w + 2 * m_lados
    C = np.zeros((H, W, 3), np.float32); A = np.zeros((H, W), np.float32); P = np.zeros((H, W), np.float32)
    C[m_arriba:m_arriba + h, m_lados:m_lados + w] = col
    A[m_arriba:m_arriba + h, m_lados:m_lados + w] = alpha
    P[m_arriba:m_arriba + h, m_lados:m_lados + w] = panel
    return C, A, P


def pct(rect, W, H):
    x, y, w, h = rect
    return dict(px=rect, pct=[round(100 * x / W, 2), round(100 * y / H, 2), round(100 * w / W, 2), round(100 * h / H, 2)])


# ============================================================================================ piezas
def quiero(n):
    return SEL is None or n in SEL or n.split('_')[0] in SEL


def tejadillo(W, H, seed):
    """Tejadillo de lajas de pizarra sobre el cartel (alero con canto y lajas solapadas)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    pts = [(0, H - 1), (W - 1, H - 1), (W - 1 - H * 0.55, 0), (H * 0.55, 0)]
    m = poligono(W, H, pts)
    filas = 3
    rel = np.zeros((H, W), np.float32); tono = np.zeros((H, W), np.float32)
    for f in range(filas):
        y0 = f * H / filas; y1 = (f + 1) * H / filas
        anchos = []
        x = -rng.uniform(0, 60)
        while x < W:
            a = rng.uniform(70, 130); anchos.append((x, x + a)); x += a
        for (a0, a1) in anchos:
            sel = (xx >= a0) & (xx < a1) & (yy >= y0) & (yy < y1 + 6)
            t = rng.uniform(0.75, 1.15)
            tono = np.where(sel, t, tono)
            rel = np.where(sel, (yy - y0) / (y1 - y0) * 4 + rng.uniform(0, 2), rel)
    rel += ruido(H, W, 1.5, 4, seed + 3) * 0.6
    col = PIZARRA[None, None, :] * 0.78 * tono[..., None] * (1 + 0.06 * ruido(H, W, 3, 9, seed + 4)[..., None])
    lam = sombreado(rel, 0.7)
    col = col * (0.6 + 0.45 * lam[..., None])
    canto = ss(H - 14, H - 4, yy) * m
    col = mezclar(col, PIZARRA[None, None, :] * 0.45 * np.ones_like(col), canto)
    return np.clip(col, 0, 1), m


def cartel_portada():
    W, H = 2200, 860
    col, rel, alpha, panel = tabla(W, H, 501, 'cal', 'gastado', tablones=3, marco=64, chorten='ambos', radio=12)
    # tejadillo de pizarra encima y dos alambres hasta arriba
    mt, ml, mb = 300, 90, 110
    C, A, P = con_margen(col, alpha, panel, ml, mt, mb)
    th, tw = 150, W + 120
    tc, tm = tejadillo(tw, th, 502)
    y0 = mt - th + 26; x0 = ml - 60
    C[y0:y0 + th, x0:x0 + tw] = mezclar(C[y0:y0 + th, x0:x0 + tw], tc, tm)
    A[y0:y0 + th, x0:x0 + tw] = np.maximum(A[y0:y0 + th, x0:x0 + tw], tm)
    # vigas que sostienen el tejadillo (sombra bajo el alero sobre el cartel)
    sub = ndi.gaussian_filter((A > 0.5).astype(np.float32), 1) * 0
    alero = np.zeros_like(A); alero[mt:mt + 60, :] = 1
    C[mt:mt + 60] *= (0.65 + 0.35 * np.linspace(0, 1, 60)[:, None, None])
    for xa in (ml + 260, ml + W - 260):
        alambre(C, A, (xa, y0 + 10), (xa + (xa - (ml + W / 2)) * 0.08, 0), 4.5)
    seg = zona_segura(P, 60)
    componer(C, A, 'cartel_portada', dict(uso=[W // 2 + ml, (H + mt + mb) // 2], zona_segura=pct(seg, *A.shape[::-1]),
                                          nota='entrada: título, cota y lema'))


def letrero(pintura, desgaste, chorten=None, seed=0):
    W, H = 1500, 720
    col, rel, alpha, panel = tabla(W, H, seed, pintura, desgaste, tablones=3, marco=50, chorten=chorten)
    mt, ml, mb = 230, 70, 90
    C, A, P = con_margen(col, alpha, panel, ml, mt, mb)
    # armellas y alambres
    for xa in (ml + 190, ml + W - 190):
        clavo(C, np.zeros_like(A), A, xa, mt + 20, 9, oxido=0.0)
        alambre(C, A, (xa, mt + 20), (ml + W / 2 + (xa - ml - W / 2) * 0.35, 0), 4.0)
    nombre = f'letrero_{pintura}_{"chorten" if chorten else desgaste}'
    seg = zona_segura(P, 44)
    componer(C, A, nombre, dict(uso=[(W + 2 * ml) // 2, (H + mt + mb) // 2], zona_segura=pct(seg, *A.shape[::-1]),
                                nota='apertura de capítulo: campo, cota y lugar'))


def tablon9(pintura, seed):
    """9 cortes: esquina S = marco + margen; centro repetible de periodo P (dos tablones)."""
    m = 40               # margen exterior para la sombra
    marco = 46
    S = m + marco + 30   # corte
    P = 2 * 150          # periodo del centro (dos tablones de 150 px)
    N = 2 * S + P
    # tabla grande con tablones de 150 px; el centro se hace periódico copiando un periodo
    W = H = N - 2 * m
    col, rel, alpha, panel = tabla(W, H, seed, pintura, 'nuevo', tablones=max(2, round((H - 2 * marco) / 150)),
                                   marco=marco, clavos=False, radio=8, junta_k=0.45)
    C, A, Pn = con_margen(col, alpha, panel, m, m, m)
    # forzar periodicidad del centro: el bloque central [S, S+P) se rellena con un tile envuelto
    tile = C[S:S + P, S:S + P].copy()
    # suaviza las costuras del tile mezclando con su desplazamiento circular
    for eje in (0, 1):
        ramp = np.ones(P, np.float32); k = 40
        ramp[:k] = np.linspace(0, 1, k); ramp[-k:] = np.linspace(1, 0, k)
        sh = np.roll(tile, P // 2, axis=eje)
        w_ = ramp[:, None, None] if eje == 0 else ramp[None, :, None]
        tile = tile * w_ + sh * (1 - w_)
    C[S:S + P, S:S + P] = tile
    corte = S
    componer(C, A, f'tablon_{pintura}_9', dict(corte=corte, margen=m, periodo=P,
                                               css=f'border-image: url(tablon_{pintura}_9.webp) {corte} fill / {corte // 2}px round; '
                                                   f'border-image-outset: {m // 2}px;',
                                               zona_segura=dict(nota='todo el contenido del bloque; el corte ya deja el marco fuera',
                                                                padding_css_px=corte // 2 - m // 2 + 8)),
             sombra=(8, 14, 14, 0.55))


def tablilla(pintura, seed):
    W, H = 640, 470
    col, rel, alpha, panel = tabla(W, H, seed, pintura, 'gastado', tablones=2, marco=30, radio=14, clavos=False)
    mt, ml, mb = 170, 40, 70
    C, A, P = con_margen(col, alpha, panel, ml, mt, mb)
    # cordel en triángulo hasta un clavo
    cx = ml + W / 2
    clavo(C, np.zeros_like(A), A, cx, 26, 10, oxido=0.6, seed=seed + 5)
    for xa in (ml + 120, ml + W - 120):
        clavo(C, np.zeros_like(A), A, xa, mt + 18, 7, oxido=0.2, seed=seed + 6)
        alambre(C, A, (xa, mt + 18), (cx, 30), 3.2, color=YAK * 0.75)
    seg = zona_segura(P, 26)
    componer(C, A, f'tablilla_{pintura}', dict(uso=[(W + 2 * ml) // 2, (H + mt + mb) // 2], zona_segura=pct(seg, *A.shape[::-1]),
                                               nota='una cifra con su rótulo'))


def flecha(pintura, sentido, seed):
    W, H = 1300, 330
    punta = 190
    pts = [(0, 18), (W - punta, 0), (W - 1, H / 2), (W - punta, H - 1), (0, H - 19)]
    contorno = poligono(W, H, pts)
    col, rel, alpha, panel = tabla(W, H, seed, pintura, 'gastado', tablones=1, marco=0, contorno=contorno, clavos=False)
    # el campo pintado deja un borde de madera
    poste_w = 120
    mt, ml, mb = 60, poste_w + 30, 70
    C, A, P = con_margen(col, alpha, panel, ml, mt, mb)
    Hh, Ww = A.shape
    # poste vertical a la izquierda (de arriba abajo), por detrás de la flecha
    tv, rv = veta(Hh, poste_w, seed + 3, vertical=True)
    pc = color_madera(tv) * 0.85
    lam = sombreado(rv * 0.9, 0.6)
    pc = pc * (0.6 + 0.4 * lam[..., None])
    x0 = 30
    pm = np.zeros_like(A); pm[:, x0:x0 + poste_w] = 1
    pm[:, x0:x0 + poste_w] *= ss(0, 4, np.arange(poste_w)[None, :]) * ss(0, 4, poste_w - 1 - np.arange(poste_w)[None, :])
    tras = pm * (1 - A)
    C[:, x0:x0 + poste_w] = mezclar(C[:, x0:x0 + poste_w], pc, tras[:, x0:x0 + poste_w])
    A = np.maximum(A, pm)
    for yc in (mt + H * 0.3, mt + H * 0.7):
        clavo(C, np.zeros_like(A), A, x0 + poste_w * 0.5, yc, 9, oxido=0.9, seed=seed + int(yc))
    if sentido == 'izq':
        C = C[:, ::-1].copy(); A = A[:, ::-1].copy(); P = P[:, ::-1].copy()
    seg = zona_segura(P, 30)
    if sentido == 'der':
        seg[2] -= punta - 60
    else:
        seg[0] += punta - 60; seg[2] -= punta - 60
    componer(C, A, f'flecha_{pintura}_{sentido}', dict(uso=[Ww // 2, Hh // 2], zona_segura=pct(seg, Ww, Hh),
                                                        nota='navegación: destino y cota'))


def pizarra_menu():
    W, H = 1300, 900
    col, rel, alpha, panel = tabla(W, H, 801, 'madera', 'gastado', tablones=4, marco=56, radio=8, clavos=False)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # el campo es pizarra negra con veladuras de tiza borrada
    base = np.array([0.17, 0.19, 0.21], np.float32)
    nube = fbm(H, W, (30, 70, 140), 802)
    rastro = np.clip(ruido(H, W, 2, 90, 803), 0, None) * 0.5 + np.clip(ruido(H, W, 1.2, 30, 804), 0, None) * 0.3
    tiza = np.clip(0.10 + 0.06 * nube + 0.05 * rastro, 0, 0.35)
    pz = base[None, None, :] * (1 + 0.08 * ruido(H, W, 0.7, 0.7, 805)[..., None])
    pz = mezclar(pz, np.array([0.86, 0.85, 0.82], np.float32)[None, None, :] * np.ones_like(pz), tiza)
    ao = ndi.gaussian_filter(1 - panel, 10) * panel
    pz = pz * (1 - 0.5 * ao[..., None])
    col = mezclar(col, pz, panel)
    # repisa para la tiza abajo
    mt, ml, mb = 170, 60, 120
    C, A, P = con_margen(col, alpha, panel, ml, mt, mb)
    Hh, Ww = A.shape
    ry0 = mt + H - 40
    rep = np.zeros_like(A); rep[ry0:ry0 + 44, ml - 20:ml + W + 20] = 1
    rep = ndi.gaussian_filter(rep, 1)
    t, r = veta(Hh, Ww, 806)
    rc = color_madera(t) * (0.55 + 0.45 * sombreado(r, 0.5)[..., None]) * 0.95
    C = mezclar(C, rc, rep); A = np.maximum(A, rep)
    # tiza y borrador encima de la repisa
    tz = rrect(Ww, Hh, ml + 120, ry0 - 16, ml + 230, ry0 + 2, 8)
    C = mezclar(C, np.array([0.95, 0.94, 0.9], np.float32)[None, None, :] * np.ones_like(C), tz); A = np.maximum(A, tz)
    for xa in (ml + 200, ml + W - 200):
        clavo(C, np.zeros_like(A), A, xa, mt + 24, 9, oxido=0.0)
        alambre(C, A, (xa, mt + 24), (ml + W / 2 + (xa - ml - W / 2) * 0.4, 0), 4.0)
    seg = zona_segura(P, 50)
    componer(C, A, 'pizarra_menu', dict(uso=[Ww // 2, Hh // 2], zona_segura=pct(seg, Ww, Hh),
                                        nota='anécdotas en Kalam, a tiza'))


def friso_chorten():
    """Viga repetible en x: madera con bloques de franjas rojo-cal-pizarra cada 400 px (periodo exacto)."""
    W, H, Per = 1600, 140, 400
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t, r = veta(H - 20, Per, 901, wrap=True)
    t = np.tile(t, (1, W // Per)); r = np.tile(r, (1, W // Per))
    tono = np.zeros((H, W), np.float32); rel = np.zeros((H, W), np.float32)
    tono[10:H - 10] = t; rel[10:H - 10] = r
    alpha = np.zeros((H, W), np.float32); alpha[10:H - 10] = 1
    alpha = ndi.gaussian_filter(alpha, (0.8, 0))
    col = color_madera(tono)
    panel = np.zeros_like(alpha); panel[22:H - 22] = 1
    fase = np.mod(xx, Per)
    bw = 34
    bordes = np.minimum(np.abs(yy - 22), np.abs(yy - (H - 22))) + 1
    for j, c in enumerate((ROJO, CAL, PIZARRA)):
        fr = ((fase >= 40 + j * bw) & (fase < 40 + (j + 1) * bw)).astype(np.float32) * panel
        col, rel, _ = pintar(col, rel, fr, c, 'gastado', 910 + j, bordes, wrap=False)
    # la pintura de las franjas se repite con el periodo: copiar el primer periodo
    col = np.tile(col[:, :Per], (1, W // Per, 1)); rel = np.tile(rel[:, :Per], (1, W // Per))
    lam = sombreado(rel, 0.6)
    col = col * (0.62 + 0.42 * lam[..., None])
    canto = ss(10, 18, yy) * ss(H - 10, H - 18, yy)
    col = col * (0.7 + 0.3 * canto[..., None])
    componer(np.clip(col, 0, 1), alpha, 'friso_chorten', dict(periodo=Per, repetir='x',
                                                              css='background: url(friso_chorten.webp) repeat-x center / auto 100%;'),
             sombra=(0, 8, 6, 0.5))


if __name__ == '__main__':
    if quiero('cartel_portada'):
        cartel_portada()
    variantes = [('cal', 'nuevo', None, 101), ('cal', 'gastado', None, 102), ('pizarra', 'nuevo', None, 103),
                 ('pizarra', 'gastado', None, 104), ('rojo', 'gastado', None, 105), ('madera', 'gastado', None, 106),
                 ('cal', 'gastado', 'izq', 107), ('pizarra', 'gastado', 'izq', 108)]
    for p_, d_, ch, sd in variantes:
        if quiero(f'letrero_{p_}_{"chorten" if ch else d_}'):
            letrero(p_, d_, ch, sd)
    for p_, sd in (('cal', 201), ('pizarra', 202), ('madera', 203)):
        if quiero(f'tablon_{p_}_9'):
            tablon9(p_, sd)
    for p_, sd in (('cal', 301), ('pizarra', 302), ('rojo', 303)):
        if quiero(f'tablilla_{p_}'):
            tablilla(p_, sd)
    for p_, sd in (('rojo', 401), ('cal', 402)):
        for s_ in ('der', 'izq'):
            if quiero(f'flecha_{p_}_{s_}'):
                flecha(p_, s_, sd)
    if quiero('pizarra_menu'):
        pizarra_menu()
    if quiero('friso_chorten'):
        friso_chorten()
    previo = {}
    ruta = os.path.join(OUT, 'piezas.json')
    if os.path.exists(ruta):
        previo = json.load(open(ruta))
    previo.update(META)
    json.dump(previo, open(ruta, 'w'), ensure_ascii=False, indent=1)
