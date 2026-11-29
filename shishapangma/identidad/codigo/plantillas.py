#!/usr/bin/env python3
"""Plantillas de la identidad «Paiku» (Shishapangma): piezas para los bloques de texto de la web.

Tres familias, cada una con varias piezas, más los acentos:
  tienda negra   el ba de los drokpa: tiras de sarga de pelo de yak cosidas a mano      -> relato
  hielo          el Paiku Tso helado: losas de hielo negro con burbujas y grietas        -> datos y fichas
  khata          la seda blanca de las ofrendas: damasco, flecos, nudos                 -> citas y memoria
  acentos        friso de pangden (separador repetible en x) y banderas lungta (cifras)

Cada pieza se pinta a 2x a partir de un mapa de alturas iluminado (relieve real del tejido, del hielo, de la
seda), con su sombra proyectada y su zona segura para el texto.  Las de 9 cortes tienen el centro y los bordes
periódicos: se estiran a cualquier tamaño con border-image «round» sin costuras.

    python3 plantillas.py <carpeta_png> [familia|pieza ...]     # todas por defecto; escribe piezas.json
"""
import json
import math
import os
import sys
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import (ruido, suave, iluminar, rgb, mezcla, a_rgba, con_sombra, borde_irregular, capa_trazos,  # noqa: E402
                  sobre, zona, LUZ)

MARGEN = 64          # margen transparente alrededor de cada pieza (para la sombra), a 2x

# ================================================================================================ tienda negra
YAK = [(33, 27, 25), (39, 31, 28), (29, 25, 25), (43, 35, 30), (36, 30, 29)]
LANA = (216, 202, 180)
CUERDA = (150, 128, 100)


def ruido1d(n, sigma, rng, periodico=False):
    v = rng.standard_normal(n).astype(np.float32)
    v = ndi.gaussian_filter1d(v, sigma, mode='wrap' if periodico else 'reflect')
    return v / (v.std() + 1e-6)


def tela_yak(h, w, rng, franja=96, periodico=False, claro=0.0):
    """Paño de tienda negra.  Devuelve (color float32 (h,w,3) 0..255, altura (h,w), y de las costuras)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    p = 8.0
    sarga = np.sin(2 * np.pi * (xx + yy) / p)
    urd = ruido1d(w, 0.8, rng, periodico)[None, :]
    trama = ruido1d(h, 0.8, rng, periodico)[:, None]
    v = (yy % franja) / franja
    bulto = np.sin(np.pi * v) ** 0.55
    d_cost = np.minimum(v, 1 - v) * franja
    surco = np.exp(-(d_cost ** 2) / (2 * 2.6 ** 2))
    pelusa = ruido(h, w, 3, rng, 2, periodico)
    ondul = ruido(h, w, 48, rng, 2, periodico)
    # costura de solape: el borde de la tira de arriba monta sobre la de abajo (reborde y sombra debajo)
    y_rel = yy % franja
    reborde = np.exp(-((franja - y_rel - 5.0) ** 2) / (2 * 2.2 ** 2))
    alt = 2.2 * bulto + 0.42 * sarga + 0.28 * urd + 0.22 * trama + 0.18 * pelusa + 0.5 * ondul - 1.9 * surco + 1.6 * reborde
    lam, esp = iluminar(alt, 1.25, periodico, brillo=0.10, dureza=10)
    sombra_cost = np.exp(-((y_rel - 3.5) ** 2) / (2 * 3.2 ** 2))
    n_fr = int(round(h / franja))
    tiras = np.array([YAK[rng.integers(len(YAK))] for _ in range(n_fr + 1)], np.float32)
    base = tiras[np.clip((yy // franja).astype(int), 0, n_fr)]
    var = 1 + 0.10 * ruido(h, w, 120, rng, 2, periodico)[..., None]
    col = base * var * (0.42 + 1.10 * lam[..., None]) + esp[..., None] * 255 * 0.22
    col = col * (1 - 0.35 * surco[..., None]) * (1 - 0.32 * sombra_cost[..., None])
    # desteñido del sol y del humo: zonas más grises y polvorientas
    destino = suave(0.35, 1.25, ruido(h, w, 160, rng, 3, periodico))
    gris = col * 1.25 + np.array([18, 15, 12], np.float32)
    col = mezcla(col, gris, 0.38 * destino)
    col = col + claro * 40
    # pelo suelto: claro (lana vieja), gris y negro
    cap = capa_trazos(h, w, h * w / 55, rng, largo=(4, 15), colores=((156, 134, 116), (128, 122, 118), (88, 74, 66)),
                      alfa=(0.05, 0.20), ancho=(0.5, 1.1), periodico=periodico)
    col = sobre(col, cap)
    cap2 = capa_trazos(h, w, h * w / 420, rng, largo=(6, 22), colores=((12, 10, 10),), alfa=(0.18, 0.35),
                       ancho=(0.6, 1.0), periodico=periodico)
    col = sobre(col, cap2)
    # trama abierta: algún agujerito por el que pasa la luz
    pinchos = (rng.random((h, w)) < 0.00005).astype(np.float32)
    pinchos = ndi.gaussian_filter(pinchos, 0.7, mode='wrap' if periodico else 'reflect') * 9
    col = mezcla(col, np.array([196, 182, 156], np.float32), np.clip(pinchos, 0, 0.8))
    costuras = [k * franja for k in range(n_fr + 1)]
    return col.astype(np.float32), alt.astype(np.float32), costuras


def puntadas(img, ys, x0, x1, paso, rng, color=LANA, largo=11.0, ancho=3.0, periodico_w=None, evitar=None):
    """Puntadas diagonales de lana sobre las costuras (con su sombrita).  `evitar`: función (x, y) -> bool."""
    d = ImageDraw.Draw(img, 'RGBA')
    for y in ys:
        x = x0 + rng.uniform(0, paso * 0.3) if periodico_w is None else x0
        while x < x1:
            if (periodico_w is None and rng.random() < 0.07) or (evitar is not None and evitar(x, y)):
                x += paso
                continue
            j = rng.normal(0, 0.8)
            L = largo * (rng.uniform(0.85, 1.12) if periodico_w is None else 1.0)
            a = (x, y - L / 2 + j); b = (x + L * 0.55 + rng.normal(0, 0.6), y + L / 2 + j)
            d.line([(a[0] + 1.6, a[1] + 1.8), (b[0] + 1.6, b[1] + 1.8)], fill=(0, 0, 0, 110), width=int(ancho))
            c = tuple(int(np.clip(v * rng.uniform(0.80, 1.0), 0, 255)) for v in color)
            d.line([a, b], fill=c + (210,), width=int(ancho))
            d.line([(a[0] - 0.6, a[1] + 1), (b[0] - 0.6, b[1] - 1)], fill=(255, 250, 238, 70), width=1)
            x += paso if periodico_w is None else paso
    return img


def cuerda(d, pts, grosor=9.0, color=CUERDA, paso=7.0):
    """Cuerda trenzada: trazo base, sombra y marcas de torsión."""
    sombra = [(x + 2.5, y + 3.0) for x, y in pts]
    d.line(sombra, fill=(0, 0, 0, 120), width=int(grosor), joint='curve')
    d.line(pts, fill=tuple(color) + (255,), width=int(grosor), joint='curve')
    oscuro = tuple(int(c * 0.62) for c in color) + (255,)
    claro = tuple(min(255, int(c * 1.22)) for c in color) + (200,)
    acum = 0.0
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 1e-3:
            continue
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = -uy, ux
        t = (paso - acum % paso)
        while t < L:
            cx, cy = x0 + ux * t, y0 + uy * t
            r = grosor * 0.5
            d.line([(cx - nx * r + ux * 2, cy - ny * r + uy * 2), (cx + nx * r - ux * 2, cy + ny * r - uy * 2)], fill=oscuro, width=2)
            d.line([(cx - nx * r * 0.6 + ux * 3.5, cy - ny * r * 0.6 + uy * 3.5), (cx + nx * r * 0.2 + ux * 1.5, cy + ny * r * 0.2 + uy * 1.5)],
                   fill=claro, width=1)
            t += paso
        acum += L


def dobladillo(h, w, rng, ancho=26.0):
    """Altura extra y máscara del dobladillo cosido en el borde del paño."""
    alfa, d = borde_irregular(h, w, rng, amp=2.6, celda=30, esquina=10)
    banda = suave(ancho + 6, ancho - 2, d) * suave(0, 5, d)
    rollo = np.sin(np.clip(d / ancho, 0, 1) * np.pi) * banda - 1.4 * np.exp(-((d - ancho) ** 2) / (2 * 1.6 ** 2))
    return alfa, d, 1.6 * rollo, banda


def flecos_pelo(img, alfa_d, h, w, rng, n=None, color=(70, 58, 52)):
    """Pelos que salen del borde del paño."""
    d = ImageDraw.Draw(img, 'RGBA')
    n = n or int((h + w) * 1.1)
    for _ in range(n):
        lado = rng.integers(4)
        if lado == 0: x, y, ang = rng.uniform(0, w), 1.5, -math.pi / 2
        elif lado == 1: x, y, ang = rng.uniform(0, w), h - 2.5, math.pi / 2
        elif lado == 2: x, y, ang = 1.5, rng.uniform(0, h), math.pi
        else: x, y, ang = w - 2.5, rng.uniform(0, h), 0
        a = ang + rng.normal(0, 0.6); L = rng.uniform(2, 9)
        c = tuple(int(v * rng.uniform(0.7, 1.4)) for v in color)
        d.line([(x + MARGEN, y + MARGEN), (x + MARGEN + L * math.cos(a), y + MARGEN + L * math.sin(a))], fill=c + (int(rng.uniform(90, 200)),), width=1)


def parche(col, alt, x0, y0, s, rng, giro=0.0, tono=(92, 74, 60)):
    """Remiendo de fieltro claro cosido sobre el paño (dibuja en col/alt in situ y devuelve su contorno)."""
    h, w = alt.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    c, sn = math.cos(giro), math.sin(giro)
    u = (xx - x0) * c + (yy - y0) * sn
    v = -(xx - x0) * sn + (yy - y0) * c
    n = ruido(h, w, 18, rng, 2) * 3.5
    dentro = np.minimum.reduce([u + s[0] / 2, s[0] / 2 - u, v + s[1] / 2, s[1] / 2 - v]) + n
    m = suave(-1, 2.5, dentro)
    fieltro = ruido(h, w, 5, rng, 3)
    alt[:] = alt * (1 - m) + m * (2.4 + 0.25 * fieltro + suave(0, 4, dentro) * 0.6)
    lam, _ = iluminar(alt, 1.2)
    tela = np.array(tono, np.float32) * (0.55 + 0.75 * lam[..., None]) * (1 + 0.08 * fieltro[..., None])
    col[:] = mezcla(col, tela, m)
    return (x0, y0, s, giro)


def puntadas_parche(img, info, rng, paso=16.0):
    x0, y0, s, g = info
    d = ImageDraw.Draw(img, 'RGBA')
    c, sn = math.cos(g), math.sin(g)
    hw, hh = s[0] / 2 - 7, s[1] / 2 - 7
    esquinas = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh), (-hw, -hh)]
    for (u0, v0), (u1, v1) in zip(esquinas[:-1], esquinas[1:]):
        L = math.hypot(u1 - u0, v1 - v0); k = int(L / paso)
        for i in range(k):
            t = (i + 0.5) / k
            u, v = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t
            # puntada en cruz perpendicular al borde
            nu, nv = (v1 - v0) / L, -(u1 - u0) / L
            a = (u - nu * 5 - (u1 - u0) / L * 3, v - nv * 5 - (v1 - v0) / L * 3)
            b = (u + nu * 5 + (u1 - u0) / L * 3, v + nv * 5 + (v1 - v0) / L * 3)
            P = lambda q: (MARGEN + x0 + q[0] * c - q[1] * sn, MARGEN + y0 + q[0] * sn + q[1] * c)
            d.line([(P(a)[0] + 1.5, P(a)[1] + 1.5), (P(b)[0] + 1.5, P(b)[1] + 1.5)], fill=(0, 0, 0, 100), width=3)
            d.line([P(a), P(b)], fill=LANA + (230,), width=3)


def zurcido(img, x0, y0, L, rng, ang=0.3):
    """Un desgarro zurcido: zigzag apretado de lana gris."""
    d = ImageDraw.Draw(img, 'RGBA')
    ux, uy = math.cos(ang), math.sin(ang)
    nx, ny = -uy, ux
    pts = []
    k = int(L / 5)
    for i in range(k):
        t = i * 5
        s = (1 if i % 2 else -1) * rng.uniform(6, 9)
        pts.append((MARGEN + x0 + ux * t + nx * s, MARGEN + y0 + uy * t + ny * s))
    d.line([(x + 1.4, y + 1.6) for x, y in pts], fill=(0, 0, 0, 110), width=2)
    d.line(pts, fill=(176, 166, 152, 230), width=2)
    d.line([(MARGEN + x0, MARGEN + y0), (MARGEN + x0 + ux * L, MARGEN + y0 + uy * L)], fill=(10, 8, 8, 200), width=2)


def esquinas_tienda(img, W, H, rng, dd, lado=74):
    """Refuerzo triangular de fieltro en cada esquina, cosido en cruz, con un lazo de cuerda que sale hacia fuera."""
    for (cx, cy, sx, sy) in ((0, 0, 1, 1), (W, 0, -1, 1), (W, H, -1, -1), (0, H, 1, -1)):
        X, Y = MARGEN + cx, MARGEN + cy
        tri = [(X + sx * 3, Y + sy * 3), (X + sx * lado, Y + sy * 3), (X + sx * 3, Y + sy * lado)]
        dd.polygon([(x + 2, y + 3) for x, y in tri], fill=(0, 0, 0, 90))
        dd.polygon(tri, fill=(82, 66, 54, 255))
        # textura de fieltro
        for _ in range(140):
            u, v = rng.random(), rng.random()
            if u + v > 1: u, v = 1 - u, 1 - v
            px = X + sx * (3 + u * (lado - 6)); py = Y + sy * (3 + v * (lado - 6))
            c = int(rng.uniform(60, 120))
            dd.point((px, py), fill=(c, int(c * 0.82), int(c * 0.68), 160))
        dd.line([tri[1], tri[2]], fill=(52, 42, 36, 255), width=2)
        for k in range(1, 6):
            t = k / 6
            ax, ay = tri[1][0] + (tri[2][0] - tri[1][0]) * t, tri[1][1] + (tri[2][1] - tri[1][1]) * t
            bx, by = ax - sx * 7, ay - sy * 7
            dd.line([(ax - sx * 1 + 1.5, ay - sy * 1 + 1.5), (bx + 1.5, by + 1.5)], fill=(0, 0, 0, 100), width=3)
            dd.line([(ax - sx * 1, ay - sy * 1), (bx, by)], fill=LANA + (220,), width=3)
        # lazo: sale de la punta hacia fuera y vuelve
        p = []
        for k in range(17):
            a = k / 16 * 2 * math.pi
            r = 20 + 4 * math.sin(a * 2)
            p.append((X - sx * (10 + r * (1 - math.cos(a)) * 0.55) + sx * 6 * math.sin(a),
                      Y - sy * (10 + r * (1 - math.cos(a)) * 0.55) - sy * 6 * math.sin(a)))
        cuerda(dd, p, grosor=8)
        dd.ellipse([X - 7, Y - 7, X + 7, Y + 7], fill=(110, 92, 72, 255))


def pieza_tienda(nombre, W, H, rng, remiendo=False, franja=96):
    col, alt, costuras = tela_yak(H, W, rng, franja)
    alfa, d, rollo, banda = dobladillo(H, W, rng)
    alt = alt * (1 - 0.6 * banda) + rollo * 2.2
    info = None
    if remiendo:
        info = parche(col, alt, W * 0.80, H * 0.72, (W * 0.17, H * 0.30), rng, giro=-0.12)
    lam, esp = iluminar(alt, 1.25, brillo=0.10, dureza=10)
    # el dobladillo, más claro (más gastado) y con su propio sombreado; sombra en el pliegue
    col = col * (1 + 0.55 * banda[..., None] * (lam[..., None] - 0.5))
    col = col * (1 + 0.22 * banda[..., None])
    col = col * (1 - 0.45 * np.exp(-((d - 27.0) ** 2) / (2 * 2.2 ** 2)))[..., None]
    # viñeta suave hacia los bordes
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx / W - 0.45) * 1.2, (yy / H - 0.45) * 1.4)
    col = col * (1.06 - 0.30 * suave(0.25, 0.85, r))[..., None]
    img = Image.new('RGBA', (W + 2 * MARGEN, H + 2 * MARGEN), (0, 0, 0, 0))
    img.alpha_composite(a_rgba(col, alfa), (MARGEN, MARGEN))
    # puntadas de las costuras (solo dentro del paño, fuera del dobladillo)
    evitar = None
    if info:
        px0, py0, ps, pg = info
        evitar = lambda x, y: abs(x - MARGEN - px0) < ps[0] * 0.62 and abs(y - MARGEN - py0) < ps[1] * 0.58
    puntadas(img, [MARGEN + y for y in costuras[1:-1]], MARGEN + 36, MARGEN + W - 36, 21.0, rng, evitar=evitar)
    # dobladillo: hilván corrido
    dd = ImageDraw.Draw(img, 'RGBA')
    m = 13
    for (xa, ya, xb, yb) in ((m, m, W - m, m), (W - m, m, W - m, H - m), (W - m, H - m, m, H - m), (m, H - m, m, m)):
        L = math.hypot(xb - xa, yb - ya); k = int(L / 14)
        for i in range(k):
            t0, t1 = i / k, (i + 0.55) / k
            p0 = (MARGEN + xa + (xb - xa) * t0, MARGEN + ya + (yb - ya) * t0)
            p1 = (MARGEN + xa + (xb - xa) * t1, MARGEN + ya + (yb - ya) * t1)
            dd.line([(p0[0] + 1.2, p0[1] + 1.4), (p1[0] + 1.2, p1[1] + 1.4)], fill=(0, 0, 0, 110), width=3)
            dd.line([p0, p1], fill=(196, 182, 160, 220), width=3)
    if info:
        puntadas_parche(img, info, rng)
        zurcido(img, W * 0.12, H * 0.80, W * 0.10, rng, ang=-0.25)
    flecos_pelo(img, d, H, W, rng)
    esquinas_tienda(img, W, H, rng, dd)
    img = con_sombra(img, desp=(0, 18), difuso=24, opacidad=0.6, margen=0)
    z = zona(MARGEN + W * 0.08, MARGEN + H * 0.10, W * 0.84, H * 0.80, W + 2 * MARGEN, H + 2 * MARGEN,
             'dentro del dobladillo; el remiendo, si lo hay, queda abajo a la derecha')
    if remiendo:
        z = zona(MARGEN + W * 0.08, MARGEN + H * 0.10, W * 0.66, H * 0.80, W + 2 * MARGEN, H + 2 * MARGEN,
                 'dentro del dobladillo y a la izquierda del remiendo')
    return img, dict(zona_segura=z, nota='paño de tienda negra: relato y anécdotas')


def pieza_faldon(nombre, W, H, rng):
    """El faldón de la puerta: paño colgado de una vara de madera, con sus cuerdas y un tensor de madera."""
    vara = 46
    col, alt, costuras = tela_yak(H - vara, W, rng, franja=104)
    h2 = H - vara
    alfa, d, rollo, banda = dobladillo(h2, W, rng)
    alt = alt * (1 - 0.6 * banda) + rollo * 2.2
    # pliegues verticales del faldón que cuelga
    xx = np.arange(W, dtype=np.float32)[None, :]
    yy = np.arange(h2, dtype=np.float32)[:, None]
    plie = (np.sin(xx / W * 2 * np.pi * 3.2 + 0.7) * 0.6 + np.sin(xx / W * 2 * np.pi * 7.1) * 0.25) * suave(h2 * 0.1, h2 * 0.9, yy)
    alt = alt + plie * 12.0
    lam, esp = iluminar(alt, 1.25, brillo=0.10, dureza=10)
    col = col * (0.78 + 0.45 * (lam[..., None] - 0.5) * suave(h2 * 0.05, h2 * 0.6, yy)[..., None])
    col = col * (1 + 0.18 * banda[..., None])
    col = col * (1 - 0.35 * suave(30, 0, yy))[..., None]          # sombra de la vara
    img = Image.new('RGBA', (W + 2 * MARGEN, H + 2 * MARGEN), (0, 0, 0, 0))
    img.alpha_composite(a_rgba(col, alfa), (MARGEN, MARGEN + vara))
    puntadas(img, [MARGEN + vara + y for y in costuras[1:-1]], MARGEN + 36, MARGEN + W - 36, 21.0, rng)
    flecos_pelo(img, d, h2, W, rng)
    # vara de madera: cilindro con veta
    vw = W + 70
    vy = np.arange(vara, dtype=np.float32)[:, None] / vara
    vx = np.arange(vw, dtype=np.float32)[None, :]
    cil = np.cos((vy - 0.42) * np.pi * 0.95)
    veta = np.sin(vx / 9.0 + ruido(vara, vw, 40, rng, 2) * 6 + vy * 4) * 0.5 + 0.5
    madera = np.array([92, 74, 58], np.float32) * (0.32 + 0.85 * cil[..., None]) * (0.82 + 0.28 * veta[..., None])
    madera = madera + (suave(0.8, 0.99, cil) * 46)[..., None] * np.array([1, 0.95, 0.88], np.float32)
    av = np.ones((vara, vw), np.float32)
    av[:, :6] = np.linspace(0.4, 1, 6)[None, :]; av[:, -6:] = np.linspace(1, 0.4, 6)[None, :]
    img.alpha_composite(a_rgba(madera, av), (MARGEN - 35, MARGEN + 4))
    dd = ImageDraw.Draw(img, 'RGBA')
    # cuerdas de los extremos de la vara hacia arriba y ataduras
    for sx, x in ((-1, MARGEN - 18), (1, MARGEN + W + 18)):
        cuerda(dd, [(x, MARGEN + 26), (x + sx * 10, MARGEN - 10), (x + sx * 24, MARGEN - 60)], grosor=9)
        for k in range(4):
            cuerda(dd, [(x - 12, MARGEN + 12 + k * 6), (x + 12, MARGEN + 18 + k * 6)], grosor=6)
    # lazadas que cosen el paño a la vara
    for k in range(9):
        x = MARGEN + 40 + k * (W - 80) / 8
        cuerda(dd, [(x - 7, MARGEN + vara + 10), (x - 9, MARGEN + 18), (x + 6, MARGEN + 8), (x + 8, MARGEN + vara + 6)], grosor=5)
    # tensor de madera colgando de una cuerda en la esquina inferior derecha
    xb, yb = MARGEN + W - 26, MARGEN + H - 14
    cuerda(dd, [(xb, yb), (xb + 8, yb + 26), (xb + 4, yb + 44)], grosor=6)
    dd.rounded_rectangle([xb - 14, yb + 44, xb + 22, yb + 56], radius=6, fill=(122, 88, 56, 255))
    dd.line([(xb - 10, yb + 47), (xb + 18, yb + 47)], fill=(170, 130, 88, 255), width=2)
    img = con_sombra(img, desp=(0, 20), difuso=26, opacidad=0.6, margen=0)
    z = zona(MARGEN + W * 0.10, MARGEN + vara + h2 * 0.10, W * 0.80, h2 * 0.78, W + 2 * MARGEN, H + 2 * MARGEN,
             'bajo la vara, dentro del dobladillo')
    return img, dict(zona_segura=z, nota='faldón de la puerta de la tienda: apertura de capítulo')


def nueve_cortes(nombre, centro_fn, borde_fn, rng, P=288, C=96):
    """Construye una pieza de 9 cortes: centro periódico P x P y bordes periódicos a lo largo (paso que divide P).
    Imagen de (P + 2C)^2 con el centro alineado en [C, C + P)."""
    tile_col, tile_alt = centro_fn(P, rng)
    N = P + 2 * C
    off = P - C
    col = np.tile(tile_col, (3, 3, 1))[off:off + N, off:off + N].copy()
    alt = np.tile(tile_alt, (3, 3))[off:off + N, off:off + N].copy()
    img, meta = borde_fn(col, alt, N, C, P, rng)
    meta.update(dict(corte=C, margen=0, periodo=P))
    return img, meta


def tienda_centro(P, rng):
    col, alt, _ = tela_yak(P, P, rng, franja=96, periodico=True)
    return col, alt


def tienda_borde(col, alt, N, C, P, rng):
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    d = np.minimum.reduce([xx, N - 1 - xx, yy, N - 1 - yy])
    ancho = 26.0
    banda = suave(ancho + 6, ancho - 2, d) * suave(0, 5, d)
    rollo = np.sin(np.clip(d / ancho, 0, 1) * np.pi) * banda
    alt2 = alt * (1 - 0.6 * banda) + rollo * 3.5
    lam, _ = iluminar(alt2, 1.25)
    col = col * (1 + 0.35 * banda[..., None] * (lam[..., None] - 0.5)) * (1 + 0.18 * banda[..., None])
    alfa = suave(0, 2.2, d + ruido(N, N, 24, rng, 2) * 1.2 * suave(10, 0, d))
    img = a_rgba(col, alfa)
    dd = ImageDraw.Draw(img, 'RGBA')
    m = 13
    paso = P / 20.0
    for lado in range(4):
        t = C - P                       # alinea el hilván con el periodo del centro
        while t < N:
            a, b = t, t + paso * 0.55
            if lado == 0: p0, p1 = (a, m), (b, m)
            elif lado == 1: p0, p1 = (N - m, a), (N - m, b)
            elif lado == 2: p0, p1 = (a, N - m), (b, N - m)
            else: p0, p1 = (m, a), (m, b)
            dd.line([(p0[0] + 1.2, p0[1] + 1.4), (p1[0] + 1.2, p1[1] + 1.4)], fill=(0, 0, 0, 110), width=3)
            dd.line([p0, p1], fill=(196, 182, 160, 220), width=3)
            t += paso
    # puntadas de las costuras del centro (cada 96 px), periódicas
    for y in range(C, N, 96):
        x = C - P + 6.0
        while x < N - 30:
            if x > 30:
                dd.line([(x + 1.6, y - 4), (x + 7.6, y + 7)], fill=(0, 0, 0, 100), width=3)
                dd.line([(x, y - 5.5), (x + 6, y + 5.5)], fill=LANA + (230,), width=3)
            x += P / 14.0
    # esquinas: remiendo cuadrado de fieltro con cruz de puntadas
    for (cx, cy) in ((0, 0), (N - 60, 0), (N - 60, N - 60), (0, N - 60)):
        dd.rectangle([cx + 6, cy + 6, cx + 54, cy + 54], fill=(78, 63, 52, 255))
        dd.rectangle([cx + 6, cy + 6, cx + 54, cy + 54], outline=(52, 42, 36, 255), width=2)
        dd.line([(cx + 12, cy + 12), (cx + 48, cy + 48)], fill=LANA + (220,), width=3)
        dd.line([(cx + 48, cy + 12), (cx + 12, cy + 48)], fill=LANA + (220,), width=3)
    return img, dict(nota='paño de tienda de 9 cortes: bloques de relato de cualquier tamaño',
                     zona_segura=dict(nota='el contenido va en el centro; padding mínimo 24 px CSS'))


# ================================================================================================ hielo
HIELO_HONDO = np.array([4, 14, 40], np.float32)
HIELO_CLARO = np.array([16, 48, 100], np.float32)


def contorno_losa(W, H, rng, mella=7.0, paso=46.0, S=2):
    """Alfa de una losa de hielo de bordes cortados a facetas (polígono con mellas), con antialias."""
    pts = []
    def lado(p0, p1):
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]); k = max(2, int(L / paso))
        for i in range(k):
            t = i / k
            x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            nx, ny = (p1[1] - p0[1]) / L, -(p1[0] - p0[0]) / L
            m = rng.uniform(0, mella) * (0.4 if i == 0 else 1)
            pts.append((x - nx * m, y - ny * m))
    e = 2
    lado((e, e), (W - e, e)); lado((W - e, e), (W - e, H - e)); lado((W - e, H - e), (e, H - e)); lado((e, H - e), (e, e))
    img = Image.new('L', (W * S, H * S), 0)
    ImageDraw.Draw(img).polygon([(x * S, y * S) for x, y in pts], fill=255)
    a = np.asarray(img.resize((W, H), Image.LANCZOS), np.float32) / 255.0
    return a


def burbujas(W, H, rng, n_col, periodico=False, prof=(0.0, 1.0), escala=1.0):
    """Columnas de burbujas de metano atrapadas: discos aplanados apilados, más pequeños y borrosos cuanto más hondo.
    Devuelve una capa RGBA float (H, W, 4)."""
    S = 2
    img = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, 'RGBA')
    capas = []
    for _ in range(int(n_col)):
        z = rng.uniform(*prof)                     # 0 = cerca de la superficie, 1 = hondo
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        n = 3 + int(rng.integers(0, 12))
        r0 = (2.0 + rng.random() ** 2 * 13.0) * (1.0 - 0.55 * z) * escala
        for j in range(n):
            r = r0 * (1 - j / n * 0.7) * rng.uniform(0.7, 1.25)
            yy = y - j * r0 * rng.uniform(1.5, 2.2)
            xx = x + rng.normal(0, 1.2)
            capas.append((z, xx, yy, r))
    capas.sort(key=lambda c: -c[0])
    offs = [(0, 0)] if not periodico else [(ox, oy) for ox in (-W, 0, W) for oy in (-H, 0, H)]
    for z, x, y, r in capas:
        a_borde = int(255 * (0.75 - 0.5 * z)); a_dentro = int(255 * (0.20 - 0.12 * z))
        for ox, oy in offs:
            X, Y, R = (x + ox) * S, (y + oy) * S, r * S
            if X < -R * 2 or Y < -R * 2 or X > W * S + R * 2 or Y > H * S + R * 2:
                continue
            ry = R * 0.52
            d.ellipse([X - R, Y - ry, X + R, Y + ry], fill=(214, 234, 252, a_dentro), outline=(236, 246, 255, a_borde),
                      width=max(1, int(R * 0.16)))
            d.ellipse([X - R * 0.62, Y - ry * 0.62, X + R * 0.62, Y + ry * 0.62], fill=(180, 210, 240, a_dentro // 2))
            d.ellipse([X - R * 0.55, Y - ry * 0.55, X - R * 0.05, Y - ry * 0.05], fill=(255, 255, 255, int(a_borde * 0.9)))
            d.ellipse([X - R * 0.9, Y + ry * 0.4, X + R * 0.9, Y + ry * 1.25], fill=(2, 10, 30, int(70 * (1 - z))))
    img = img.resize((W, H), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32) / 255.0
    return a


def grietas(W, H, rng, n, largo=(0.35, 0.8), ancho=2.2, estrella=0):
    """Grietas ramificadas: línea de fractura blanca con resplandor frío y su sombra desplazada (refracción).
    Devuelve dos capas float (H, W): brillo y sombra."""
    S = 2
    luz = Image.new('L', (W * S, H * S), 0); som = Image.new('L', (W * S, H * S), 0)
    dl, ds = ImageDraw.Draw(luz), ImageDraw.Draw(som)

    def rama(x, y, ang, L, a, prof):
        t = 0.0; pts = [(x, y)]
        while t < L:
            s = rng.uniform(8, 20); ang += rng.normal(0, 0.28); x += math.cos(ang) * s; y += math.sin(ang) * s; t += s
            pts.append((x, y))
            if prof < 3 and rng.random() < 0.07:
                rama(x, y, ang + rng.choice([-1, 1]) * rng.uniform(0.5, 1.2), L * rng.uniform(0.2, 0.45), a * 0.6, prof + 1)
        q = [(px * S, py * S) for px, py in pts]
        dl.line(q, fill=int(255 * min(1, 0.55 + 0.4 / (prof + 1))), width=max(1, int(a * S)), joint='curve')
        ds.line([(px + 2.4 * S, py + 2.0 * S) for px, py in q], fill=170, width=max(1, int(a * S * 1.4)), joint='curve')
    for _ in range(n):
        lado = rng.integers(4)
        x, y = ((rng.uniform(0, W), -5), (W + 5, rng.uniform(0, H)), (rng.uniform(0, W), H + 5), (-5, rng.uniform(0, H)))[lado]
        ang = math.atan2(H / 2 - y, W / 2 - x) + rng.normal(0, 0.6)
        rama(x, y, ang, rng.uniform(*largo) * max(W, H), ancho, 0)
    for _ in range(estrella):
        cx, cy = rng.uniform(W * 0.15, W * 0.85), rng.uniform(H * 0.15, H * 0.85)
        for k in range(rng.integers(5, 9)):
            rama(cx, cy, k / 7 * 2 * math.pi + rng.normal(0, 0.2), rng.uniform(30, 120), ancho * 0.7, 2)
    l = np.asarray(luz.resize((W, H), Image.LANCZOS), np.float32) / 255.0
    s_ = np.asarray(som.resize((W, H), Image.LANCZOS), np.float32) / 255.0
    return l, s_


def escarcha(W, H, rng, n=60, borde=0.3):
    """Plumas de escarcha que crecen desde los bordes hacia dentro (helechos ramificados).  Capa float (H, W)."""
    S = 2
    img = Image.new('L', (W * S, H * S), 0)
    d = ImageDraw.Draw(img)

    def pluma(x, y, ang, L, a, prof):
        k = int(L / 6)
        for i in range(k):
            nx, ny = x + math.cos(ang) * 6, y + math.sin(ang) * 6
            d.line([(x * S, y * S), (nx * S, ny * S)], fill=int(255 * a), width=max(1, int((2.2 - prof * 0.5) * S)))
            if prof < 2 and i % 2 == 0 and i > 1:
                for sg in (-1, 1):
                    pluma(nx, ny, ang + sg * rng.uniform(0.9, 1.15), L * (1 - i / k) * rng.uniform(0.25, 0.45), a * 0.8, prof + 1)
            x, y = nx, ny
            ang += rng.normal(0, 0.06)
    for _ in range(n):
        lado = rng.integers(4)
        if lado == 0: x, y, ang = rng.uniform(0, W), 2, math.pi / 2
        elif lado == 1: x, y, ang = W - 2, rng.uniform(0, H), math.pi
        elif lado == 2: x, y, ang = rng.uniform(0, W), H - 2, -math.pi / 2
        else: x, y, ang = 2, rng.uniform(0, H), 0
        # más plumas y más largas en las esquinas
        esq = 1 - min(min(x, W - x) / W, min(y, H - y) / H) * 2
        pluma(x, y, ang + rng.normal(0, 0.5), rng.uniform(30, 90) + 160 * esq ** 3 * borde * 3, rng.uniform(0.55, 0.95), 0)
    a = np.asarray(img.resize((W, H), Image.LANCZOS), np.float32) / 255.0
    return a


def cuerpo_hielo(W, H, rng, periodico=False):
    """Color base del hielo negro: azul hondo con nubes de luz bajo la superficie y escarcha fina."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if periodico:
        prof = 0.5 + 0.0 * xx
    else:
        prof = suave(-0.2, 1.3, (xx / W) * 0.45 + (yy / H) * 0.7)
    nubes = ruido(H, W, 200, rng, 3, periodico)
    # capas de crecimiento del hielo: bandas alargadas en horizontal
    capas = ruido(H, W * 1, 60, rng, 3, periodico)
    capas = ndi.gaussian_filter(capas, (2.0, 22.0), mode='wrap' if periodico else 'reflect')
    vetas = ruido(H, W, 40, rng, 2, periodico)
    col = mezcla(HIELO_CLARO, HIELO_HONDO, np.clip(prof - 0.10 * nubes, 0, 1))
    col = col * (1 + 0.07 * vetas[..., None] + 0.18 * capas[..., None])
    col = col + suave(0.9, 2.2, nubes)[..., None] * np.array([18, 34, 60], np.float32)
    fino = ruido(H, W, 2.5, rng, 2, periodico)
    col = col + (suave(0.9, 2.4, fino) * 18)[..., None]
    if not periodico:
        # reflejo del cielo: una banda ancha y suave en diagonal, como en un cristal
        t = (xx / W) * 0.8 - (yy / H) * 0.55
        banda = np.exp(-((t - 0.18) ** 2) / (2 * 0.07 ** 2)) * 0.6 + np.exp(-((t - 0.34) ** 2) / (2 * 0.02 ** 2)) * 0.4
        col = col + banda[..., None] * np.array([26, 44, 70], np.float32)
    alt = 0.6 * vetas + 0.25 * fino
    return col.astype(np.float32), alt.astype(np.float32)


def componer_hielo(col, capa_b=None, luz=None, som=None, esc=None):
    if som is not None:
        col = col * (1 - 0.55 * som[..., None]) + som[..., None] * np.array([2, 8, 24], np.float32) * 0.55
    if capa_b is not None:
        col = sobre(col, capa_b)
    if luz is not None:
        glow = ndi.gaussian_filter(luz, 3.0)
        col = col + glow[..., None] * np.array([90, 140, 200], np.float32) * 0.9
        col = mezcla(col, np.array([236, 246, 255], np.float32), np.clip(luz * 0.9, 0, 1))
    if esc is not None:
        g = ndi.gaussian_filter(esc, 1.6)
        col = col + g[..., None] * np.array([70, 100, 130], np.float32)
        col = mezcla(col, np.array([232, 242, 252], np.float32), np.clip(esc * 0.85, 0, 1))
    return col


def bisel_hielo(col, alfa, ancho=24.0):
    """Canto de la losa: bisel iluminado (brillo arriba a la izquierda, sombra abajo a la derecha) y filo claro."""
    d = ndi.distance_transform_edt(alfa > 0.5).astype(np.float32)
    b = np.clip(d / ancho, 0, 1)
    altura = np.sin(b * np.pi / 2) * ancho * 0.6
    lam, esp = iluminar(altura, 1.0, brillo=1.0, dureza=30)
    canto = suave(ancho, 0, d)
    col = col * (1 + (lam[..., None] - 0.62) * 0.9 * canto[..., None])
    col = col + (esp[..., None] * 255 * 0.65 * canto[..., None])
    filo = np.exp(-((d - 2.0) ** 2) / (2 * 1.3 ** 2))
    col = mezcla(col, np.array([170, 210, 245], np.float32), filo * 0.55)
    interior = np.exp(-((d - ancho) ** 2) / (2 * 2.0 ** 2))
    col = col * (1 - 0.25 * interior[..., None])
    return col


def pieza_hielo(nombre, W, H, rng, modo):
    col, alt = cuerpo_hielo(W, H, rng)
    alfa = contorno_losa(W, H, rng)
    capa_b = luz = som = esc = None
    if modo == 'burbujas':
        capa_b = burbujas(W, H, rng, W * H / 5200, prof=(0.0, 1.0))
        luz, som = grietas(W, H, rng, 2, largo=(0.25, 0.45), ancho=1.6)
    elif modo == 'grietas':
        capa_b = burbujas(W, H, rng, W * H / 26000, prof=(0.3, 1.0))
        luz, som = grietas(W, H, rng, 6, largo=(0.4, 0.9), ancho=2.4, estrella=2)
    elif modo == 'escarcha':
        capa_b = burbujas(W, H, rng, W * H / 14000, prof=(0.4, 1.0), escala=0.8)
        esc = escarcha(W, H, rng, n=int((W + H) / 9), borde=0.35)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.hypot((xx / W - 0.5) * 1.1, (yy / H - 0.5) * 1.5)
        col = col * (1 - 0.25 * suave(0.45, 0.05, r))[..., None]       # ventana más oscura en el centro
    col = componer_hielo(col, capa_b, luz, som, esc)
    col = bisel_hielo(col, alfa)
    img = Image.new('RGBA', (W + 2 * MARGEN, H + 2 * MARGEN), (0, 0, 0, 0))
    img.alpha_composite(a_rgba(col, alfa), (MARGEN, MARGEN))
    img = con_sombra(img, desp=(0, 20), difuso=28, opacidad=0.55, margen=0)
    m = 0.07 if modo != 'escarcha' else 0.14
    z = zona(MARGEN + W * m, MARGEN + H * (m + 0.02), W * (1 - 2 * m), H * (1 - 2 * m - 0.04), W + 2 * MARGEN, H + 2 * MARGEN,
             'dentro del bisel' + ('; la escarcha ocupa los bordes' if modo == 'escarcha' else ''))
    usos = {'burbujas': 'fichas y tablas de datos', 'grietas': 'notas de fidelidad, avisos', 'escarcha': 'una cifra o una cita breve en la ventana'}
    return img, dict(zona_segura=z, nota='losa de hielo del Paiku Tso: ' + usos[modo])


def hielo_centro(P, rng):
    col, alt = cuerpo_hielo(P, P, rng, periodico=True)
    capa = burbujas(P, P, rng, P * P / 6000, periodico=True, prof=(0.2, 1.0), escala=0.85)
    return componer_hielo(col, capa), alt


def hielo_borde(col, alt, N, C, P, rng):
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    d = np.minimum.reduce([xx, N - 1 - xx, yy, N - 1 - yy])
    # mellas periódicas a lo largo de cada borde (periodo P/6), para que el canto también tesele
    fase = lambda t: np.sin((t - C) / (P / 6.0) * 2 * np.pi) * 1.6 + np.sin((t - C) / (P / 12.0) * 2 * np.pi + 1.3) * 0.9
    dd = d.copy()
    dd = np.where(yy == np.minimum.reduce([yy, xx, N - 1 - xx, N - 1 - yy]), d + fase(xx), dd)
    alfa = np.clip((dd - 2.0) / 1.5, 0, 1)
    col = bisel_hielo(col, alfa, ancho=22.0)
    img = a_rgba(col, alfa)
    return img, dict(nota='losa de hielo de 9 cortes: fichas y tablas de cualquier tamaño',
                     zona_segura=dict(nota='el contenido va en el centro; padding mínimo 22 px CSS'))


# ================================================================================================ khata
SEDA = np.array([242, 240, 234], np.float32)
SEDA_AZUL = np.array([206, 222, 242], np.float32)


def motivo_damasco(c=112, S=2):
    """Tesela de damasco: nudo sin fin en diamante con sus lazos, y en la celda vecina una roseta de ocho pétalos.
    Devuelve (2c, 2c) float 0..1."""
    T = 2 * c
    img = Image.new('L', (T * S, T * S), 0)
    d = ImageDraw.Draw(img)
    def nudo(cx, cy, r):
        cx, cy, r = cx * S, cy * S, r * S
        w = max(2, int(r * 0.12))
        dia = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy), (cx, cy - r)]
        d.line(dia, fill=255, width=w, joint='curve')
        for k in (-1, 1):
            for j in (-1, 1):
                d.line([(cx - r * 0.5 + k * r * 0.25, cy - r * 0.5 - k * r * 0.25), (cx + r * 0.5 + k * r * 0.25, cy + r * 0.5 - k * r * 0.25)][::j],
                       fill=255, width=w)
                d.line([(cx + r * 0.5 + k * r * 0.25, cy - r * 0.5 + k * r * 0.25), (cx - r * 0.5 + k * r * 0.25, cy + r * 0.5 + k * r * 0.25)][::j],
                       fill=255, width=w)
        for (ox, oy) in ((-r, 0), (r, 0), (0, -r), (0, r)):
            rr = r * 0.24
            d.ellipse([cx + ox * 1.12 - rr, cy + oy * 1.12 - rr, cx + ox * 1.12 + rr, cy + oy * 1.12 + rr], outline=255, width=w)
    def roseta(cx, cy, r):
        cx, cy, r = cx * S, cy * S, r * S
        for k in range(8):
            a = k / 8 * 2 * math.pi
            px, py = cx + math.cos(a) * r * 0.55, cy + math.sin(a) * r * 0.55
            pts = []
            for t in np.linspace(0, 2 * math.pi, 24):
                u, v = math.cos(t) * r * 0.42, math.sin(t) * r * 0.18
                pts.append((px + u * math.cos(a) - v * math.sin(a), py + u * math.sin(a) + v * math.cos(a)))
            d.line(pts + pts[:1], fill=255, width=max(2, int(r * 0.08)))
        d.ellipse([cx - r * 0.16, cy - r * 0.16, cx + r * 0.16, cy + r * 0.16], fill=255)
    nudo(c / 2, c / 2, c * 0.34); nudo(c * 1.5, c * 1.5, c * 0.34)
    roseta(c * 1.5, c / 2, c * 0.34); roseta(c / 2, c * 1.5, c * 0.34)
    a = np.asarray(img.resize((T, T), Image.LANCZOS), np.float32) / 255.0
    return ndi.gaussian_filter(a, 0.6)


def seda(h, w, rng, base=SEDA, periodico=False, pliegues=None, damasco=True, celda=112):
    """Seda de khata: pliegues a lo largo, hilo fino con brillo anisótropo y damasco tono sobre tono."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    modo = 'wrap' if periodico else 'reflect'
    if pliegues is None:
        alt = np.zeros((h, w), np.float32)
        for _ in range(int(rng.integers(4, 7))):
            y0, s, a = rng.uniform(0, h), rng.uniform(8, 30), rng.uniform(-10, 15)
            alt += a * np.exp(-((yy - y0) ** 2) / (2 * s * s)) * (1 + 0.25 * np.sin(xx / w * 2 * np.pi * rng.uniform(0.5, 1.5) + rng.uniform(0, 6)))
        alt += 4 * np.sin(yy / h * np.pi * rng.uniform(1, 2.2) + xx / w * rng.uniform(0.5, 1.8))
    else:
        alt = pliegues
    alt = alt + ndi.gaussian_filter(rng.standard_normal((h, w)).astype(np.float32), (3.0, 40.0), mode=modo) * 1.4
    hilo = ndi.gaussian_filter(rng.standard_normal((h, w)).astype(np.float32), (0.5, 7.0), mode=modo)
    hilo = hilo / (hilo.std() + 1e-6)
    lam, esp = iluminar(alt, 0.95, periodico, brillo=0.75, dureza=42)
    col = base * (0.64 + 0.46 * lam[..., None]) + esp[..., None] * 255 * 0.42
    col = col * (1 + 0.010 * hilo[..., None])
    sombra = (1 - lam) ** 1.6
    col = mezcla(col, np.array([140, 150, 178], np.float32), 0.22 * sombra)
    if damasco:
        M = motivo_damasco(celda)
        T = M.shape[0]
        reps = (h // T + 2, w // T + 2)
        M = np.tile(M, reps)[:h, :w]
        col = col * (1 + M[..., None] * (0.045 + 0.16 * (lam[..., None] - 0.62)))
        col = col - M[..., None] * np.array([6, 5, 2], np.float32)
    return col.astype(np.float32), alt.astype(np.float32), lam


def flecos(img, x_borde, y0, y1, sentido, rng, color, largo=(26, 52), paso=2.2, ox=0, oy=0):
    """Flecos de hilo suelto en un extremo de la khata (sentido -1 a la izquierda, +1 a la derecha)."""
    d = ImageDraw.Draw(img, 'RGBA')
    y = y0
    while y < y1:
        L = rng.uniform(*largo)
        pts = [(x_borde, y)]
        x, yy = x_borde, y
        for k in range(6):
            x += sentido * L / 6; yy += rng.normal(0, 1.4) + 0.5
            pts.append((x, yy))
        c = tuple(int(v * rng.uniform(0.82, 1.0)) for v in color)
        d.line([(px + ox + 1.5, py + oy + 2.5) for px, py in pts], fill=(10, 20, 50, 45), width=2)
        d.line([(px + ox, py + oy) for px, py in pts], fill=c + (int(rng.uniform(225, 255)),), width=2)
        d.line([(px + ox, py + oy - 0.6) for px, py in pts[:3]], fill=(255, 255, 255, 120), width=1)
        y += paso * rng.uniform(0.8, 1.25)


def bandas_tejidas(col, x0, x1, rng, oscuro=0.06):
    """Bandas tejidas cerca de un extremo (más densas: más mates y con rayita)."""
    h = col.shape[0]
    for k, f in enumerate(np.linspace(0, 1, 7)):
        xa = int(x0 + (x1 - x0) * f)
        anchura = 3 if k % 2 else 7
        col[:, xa:xa + anchura] *= (1 - oscuro * (1.5 if k % 3 == 0 else 1.0))
    return col


def pieza_khata(nombre, W, H, rng, base=SEDA, fleco=60):
    w = W - 2 * fleco
    yy, xx = np.mgrid[0:H, 0:w].astype(np.float32)
    col, alt, lam = seda(H, w, rng, base)
    for x0 in (int(w * 0.035), int(w * 0.965) - 40):
        col = bandas_tejidas(col, x0, x0 + 40, rng)
    # orillo: borde de arriba y abajo ligeramente ondulado
    ond = ruido(1, w, 60, rng, 2)[0] * 2.2
    alfa = np.clip(np.minimum(yy - 1.5 - ond[None, :], (H - 2.5 + ond[None, :]) - yy), 0, 1)
    img = Image.new('RGBA', (W + 2 * MARGEN, H + 2 * MARGEN), (0, 0, 0, 0))
    img.alpha_composite(a_rgba(col, alfa), (MARGEN + fleco, MARGEN))
    c = tuple(int(v) for v in base * 0.96)
    flecos(img, MARGEN + fleco + 1, MARGEN + 2, MARGEN + H - 2, -1, rng, c, largo=(fleco * 0.55, fleco * 0.98))
    flecos(img, MARGEN + fleco + w - 1, MARGEN + 2, MARGEN + H - 2, 1, rng, c, largo=(fleco * 0.55, fleco * 0.98))
    img = con_sombra(img, desp=(0, 16), difuso=22, opacidad=0.5, margen=0, color=(4, 12, 34))
    z = zona(MARGEN + fleco + w * 0.09, MARGEN + H * 0.13, w * 0.82, H * 0.74, W + 2 * MARGEN, H + 2 * MARGEN,
             'entre las bandas tejidas de los extremos')
    return img, dict(zona_segura=z, nota='khata de seda: citas, testimonios y memoria')


def pieza_khata_cuerda(nombre, W, H, rng):
    """Khata echada sobre una cuerda de banderas: solapa doblada arriba, caída con pliegues verticales, flecos abajo."""
    fleco = 56
    h = H - fleco - 40
    yy, xx = np.mgrid[0:h, 0:W].astype(np.float32)
    # caída: pliegues verticales que se abren hacia abajo, y la solapa doblada arriba
    plie = (np.sin(xx / W * 2 * np.pi * 2.6 + 0.4) * 16 + np.sin(xx / W * 2 * np.pi * 6.3 + 1.1) * 6) * suave(0, h * 0.8, yy)
    solapa = 150
    pl = plie + 6 * np.exp(-((yy - solapa) ** 2) / (2 * 5 ** 2))
    col, alt, lam = seda(h, W, rng, SEDA, pliegues=pl)
    col[:solapa] = col[:solapa] * (0.97 + 0.03 * np.linspace(1, 0, solapa)[:, None, None])
    col = col * (1 - 0.32 * np.exp(-((yy - solapa - 6) ** 2) / (2 * 6 ** 2)))[..., None]   # sombra bajo la solapa
    col = bandas_tejidas(col.transpose(1, 0, 2), h - 70, h - 30, rng).transpose(1, 0, 2)
    # la tela se estrecha un poco hacia la cuerda (está recogida)
    recog = np.clip(1 - np.abs(xx - W / 2) / (W / 2) , 0, 1)
    alfa = np.clip(np.minimum(xx - 2 - 10 * suave(solapa, 0, yy), (W - 3 - 10 * suave(solapa, 0, yy)) - xx), 0, 1)
    alfa = alfa * np.clip(yy - 22 + 6 * np.sin(xx / 37), 0, 1)
    img = Image.new('RGBA', (W + 2 * MARGEN, H + 2 * MARGEN), (0, 0, 0, 0))
    img.alpha_composite(a_rgba(col, alfa), (MARGEN, MARGEN + 40))
    # flecos abajo: rotamos el dibujo de flecos (vertical)
    d = ImageDraw.Draw(img, 'RGBA')
    x = 6.0
    while x < W - 6:
        L = rng.uniform(fleco * 0.5, fleco * 0.95)
        pts = [(MARGEN + x, MARGEN + 40 + h - 1)]
        px, py = pts[0]
        for k in range(6):
            py += L / 6; px += rng.normal(0, 1.2)
            pts.append((px, py))
        cc = tuple(int(v * rng.uniform(0.82, 0.98)) for v in SEDA)
        d.line([(a + 1.5, b + 2) for a, b in pts], fill=(30, 36, 60, 60), width=2)
        d.line(pts, fill=cc + (235,), width=2)
        x += 3.0 * rng.uniform(0.8, 1.25)
    # la cuerda, con nudos, por encima de la solapa
    pts = [(MARGEN - 40 + k * (W + 80) / 30, MARGEN + 48 + 10 * math.sin(k / 30 * math.pi) ** 0.8) for k in range(31)]
    cuerda(d, pts, grosor=11, color=(170, 148, 112))
    for k in (0.18, 0.82):
        x0 = MARGEN + W * k
        d.ellipse([x0 - 9, MARGEN + 48, x0 + 9, MARGEN + 66], fill=(150, 128, 96, 255))
    img = con_sombra(img, desp=(0, 18), difuso=24, opacidad=0.5, margen=0, color=(4, 12, 34))
    z = zona(MARGEN + W * 0.10, MARGEN + 40 + solapa + 26, W * 0.80, h - solapa - 110, W + 2 * MARGEN, H + 2 * MARGEN,
             'bajo la solapa y por encima de las bandas tejidas')
    return img, dict(zona_segura=z, nota='khata echada sobre una cuerda: memoriales')


def khata_centro(P, rng):
    col, alt, lam = seda(P, P, rng, SEDA, periodico=True,
                         pliegues=(lambda yy: 3.0 * np.sin(yy / P * 2 * np.pi * 1) + 1.2 * np.sin(yy / P * 2 * np.pi * 3 + 1))(
                             np.mgrid[0:P, 0:P][0].astype(np.float32)), celda=72)
    return col, alt


def khata_borde(col, alt, N, C, P, rng):
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    fleco = 44
    # extremos (izquierda y derecha): bandas tejidas y flecos; arriba y abajo: orillo
    for x0 in (fleco + 12, N - fleco - 12 - 30):
        col = bandas_tejidas(col, x0, x0 + 30, rng)
    alfa = np.clip(np.minimum(xx - fleco, N - fleco - xx) + 1, 0, 1) * np.clip(np.minimum(yy - 1.5, N - 2.5 - yy), 0, 1)
    img = a_rgba(col, alfa)
    d = ImageDraw.Draw(img, 'RGBA')
    for sentido, xb in ((-1, fleco + 1), (1, N - fleco - 1)):
        y = C - P + 1.5
        while y < N:
            if 2 < y < N - 2:
                L = fleco * (0.62 + 0.3 * math.sin(y * 1.7) ** 2)
                pts = [(xb, y), (xb + sentido * L * 0.5, y + 1.2 * math.sin(y)), (xb + sentido * L, y + 1.6)]
                d.line(pts, fill=(232, 230, 222, 235), width=2)
            y += 3.0
    return img, dict(nota='khata de 9 cortes: citas de cualquier tamaño (flecos a izquierda y derecha)',
                     zona_segura=dict(nota='padding mínimo 30 px CSS a los lados (bandas tejidas) y 16 arriba y abajo'))


# ================================================================================================ acentos
PANGDEN = ['#C23B7C', '#F2F0EA', '#5C8FE0', '#091833', '#E07AA8', '#0E2A5C', '#F2F0EA', '#C23B7C', '#7FA6E8', '#091833']


def friso_pangden(rng, L=576, H=40):
    """Friso repetible en x: las rayas del pangden (delantal tibetano), tejidas en lana, con sus orillos."""
    xx = np.arange(L, dtype=np.float32)[None, :].repeat(H, 0)
    yy = np.arange(H, dtype=np.float32)[:, None].repeat(L, 1)
    anchos = np.array([28, 6, 22, 8, 14, 20, 6, 26, 12, 10], np.float32)
    anchos = anchos / anchos.sum() * (L / 2)
    bordes = np.concatenate([[0], np.cumsum(np.tile(anchos, 2))])
    idx = np.clip(np.searchsorted(bordes, xx[0], side='right') - 1, 0, len(bordes) - 2)
    cols = np.array([rgb(PANGDEN[k % len(PANGDEN)]) for k in range(len(bordes) - 1)], np.float32)
    col = cols[idx][None, :, :].repeat(H, 0)
    # tejido de lana: costillas verticales (urdimbre) y trama, periódico en x
    urd = np.sin(xx / 3.0 * 2 * np.pi) * 0.5
    trama = np.sin(yy / 4.0 * 2 * np.pi + np.sin(xx / 9.0) * 0.6) * 0.5
    pelusa = ruido(H, L, 4, rng, 2, periodico=True)
    alt = urd * 0.6 + trama * 0.5 + pelusa * 0.4 + np.sin(yy / H * np.pi) * 2.0
    lam, _ = iluminar(alt, 1.4, periodico=True)
    col = col * (0.55 + 0.7 * lam[..., None])
    orillo = np.minimum(yy, H - 1 - yy)
    col = col * (1 - 0.35 * suave(4, 0, orillo))[..., None]
    alfa = np.clip(orillo + 0.5 + ruido(H, L, 6, rng, 1, periodico=True) * 0.6, 0, 1)
    img = a_rgba(col, alfa)
    return img, dict(nota='friso de pangden: separador y barra de lectura; se repite en x (periodo ' + str(L) + ' px)',
                     repetir='x', periodo=L)


LUNGTA = {'azul': '#3F6FC2', 'blanca': '#ECE8DE', 'roja': '#B3343C', 'verde': '#3E7A57', 'amarilla': '#D4B44C'}


def bandera_lungta(color, rng, W=360, H=430):
    """Bandera de oración: algodón con estampa de bloque (marco, joya con llamas y renglones sin escritura), tinta
    con grano, desgaste y borde inferior deshilachado; dobladillo arriba por donde pasa la cuerda."""
    c = rgb(color)
    clara = (c @ np.array([0.299, 0.587, 0.114], np.float32)) > 150
    tinta = np.array([40, 34, 44] if clara else [22, 18, 26], np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    alt = ruido(H, W, 60, rng, 2) * 4 + np.sin(xx / W * 2 * np.pi * 1.3 + rng.uniform(0, 6)) * 3 * suave(0, H, yy)
    lam, _ = iluminar(alt, 0.8)
    tejido = np.sin(xx * 2.1) * 0.5 + np.sin(yy * 2.1) * 0.5
    col = c * (0.78 + 0.32 * lam[..., None]) * (1 + 0.03 * tejido[..., None])
    # estampa
    S = 2
    est = Image.new('L', (W * S, H * S), 0)
    d = ImageDraw.Draw(est)
    m = 0.07
    d.rectangle([W * m * S, H * 0.10 * S, W * (1 - m) * S, H * 0.86 * S], outline=255, width=5 * S // 2)
    d.rectangle([W * (m + 0.03) * S, H * 0.125 * S, W * (1 - m - 0.03) * S, H * 0.835 * S], outline=255, width=S)
    for y in np.arange(0.15, 0.82, 0.032):
        if 0.30 < y < 0.64:
            continue
        x = W * 0.13
        while x < W * 0.87:
            L = rng.uniform(4, 16)
            d.line([(x * S, y * H * S), (min(x + L, W * 0.87) * S, y * H * S)], fill=int(rng.uniform(120, 255)), width=int(2.4 * S))
            x += L + rng.uniform(3, 6)
    cx, cy, r = W * 0.5, H * 0.47, W * 0.11
    for k in range(9):
        a = -math.pi / 2 + (k - 4) * 0.28
        p0 = (cx + math.cos(a - 0.13) * r, cy + math.sin(a - 0.13) * r)
        p1 = (cx + math.cos(a) * r * 2.4, cy + math.sin(a) * r * 2.4)
        p2 = (cx + math.cos(a + 0.13) * r, cy + math.sin(a + 0.13) * r)
        d.polygon([(p0[0] * S, p0[1] * S), (p1[0] * S, p1[1] * S), (p2[0] * S, p2[1] * S)], fill=150)
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=110, outline=255, width=3 * S)
    est = np.asarray(est.resize((W, H), Image.LANCZOS), np.float32) / 255.0
    grano = np.clip(0.55 + 0.45 * ruido(H, W, 2, rng, 1) + 0.3 * ruido(H, W, 30, rng, 2), 0, 1)
    col = mezcla(col, tinta, est * grano * 0.62)
    # desgaste: manchas aclaradas por el sol
    gast = suave(0.6, 1.6, ruido(H, W, 90, rng, 2))
    col = mezcla(col, np.array([248, 244, 232], np.float32), gast * 0.11)
    # dobladillo arriba (sombra de la cuerda) y borde inferior deshilachado
    col = col * (1 - 0.35 * suave(26, 4, yy))[..., None]
    fondo = H * 0.92 + ruido(1, W, 14, rng, 2)[0] * H * 0.025
    alfa = np.clip(fondo[None, :] - yy, 0, 1) * np.clip(np.minimum(xx - 1, W - 2 - xx), 0, 1)
    img = Image.new('RGBA', (W + 2 * MARGEN, H + 2 * MARGEN), (0, 0, 0, 0))
    img.alpha_composite(a_rgba(col, alfa), (MARGEN, MARGEN))
    dd = ImageDraw.Draw(img, 'RGBA')
    for x in np.arange(3, W - 3, 2.4):
        if rng.random() < 0.4:
            continue
        y0 = MARGEN + fondo[int(x)] - 1
        L = rng.uniform(5, 22)
        dd.line([(MARGEN + x, y0), (MARGEN + x + rng.normal(0, 2), y0 + L)], fill=tuple(int(v) for v in c * 0.92) + (220,), width=2)
    img = con_sombra(img, desp=(0, 12), difuso=16, opacidad=0.45, margen=0)
    z = zona(MARGEN + W * 0.12, MARGEN + H * 0.16, W * 0.76, H * 0.64, W + 2 * MARGEN, H + 2 * MARGEN,
             'dentro del marco estampado; la joya central queda detrás de la cifra')
    return img, dict(zona_segura=z, nota='bandera lungta: una cifra con su rótulo', tinta='clara' if clara else 'oscura')


# ================================================================================================ registro
PIEZAS = {
    'tienda_pano': lambda r: pieza_tienda('tienda_pano', 1280, 800, r),
    'tienda_remiendo': lambda r: pieza_tienda('tienda_remiendo', 1280, 860, r, remiendo=True),
    'tienda_faldon': lambda r: pieza_faldon('tienda_faldon', 1040, 1240, r),
    'tienda_9': lambda r: nueve_cortes('tienda_9', tienda_centro, tienda_borde, r),
    'hielo_burbujas': lambda r: pieza_hielo('hielo_burbujas', 1280, 820, r, 'burbujas'),
    'hielo_grietas': lambda r: pieza_hielo('hielo_grietas', 1280, 820, r, 'grietas'),
    'hielo_escarcha': lambda r: pieza_hielo('hielo_escarcha', 1200, 880, r, 'escarcha'),
    'hielo_9': lambda r: nueve_cortes('hielo_9', hielo_centro, hielo_borde, r),
    'khata_seda': lambda r: pieza_khata('khata_seda', 1400, 640, r),
    'khata_azul': lambda r: pieza_khata('khata_azul', 1400, 640, r, base=SEDA_AZUL),
    'khata_cuerda': lambda r: pieza_khata_cuerda('khata_cuerda', 1240, 1060, r),
    'khata_9': lambda r: nueve_cortes('khata_9', khata_centro, khata_borde, r),
    'friso_pangden': lambda r: friso_pangden(r),
    **{f'lungta_{k}': (lambda c: (lambda r: bandera_lungta(c, r)))(v) for k, v in LUNGTA.items()},
}
SEMILLA = {}


def familia_de(nombre):
    return nombre.split('_')[0]


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'png'
    pedidas = sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    meta_ruta = os.path.join(out, 'piezas.json')
    meta = json.load(open(meta_ruta)) if os.path.exists(meta_ruta) else {}
    for i, (nombre, fn) in enumerate(PIEZAS.items()):
        if pedidas and nombre not in pedidas and familia_de(nombre) not in pedidas:
            continue
        rng = np.random.default_rng(SEMILLA.get(nombre, 1000 + 37 * i))
        img, m = fn(rng)
        img.save(os.path.join(out, nombre + '.png'), optimize=False, compress_level=6)
        m.update(ancho=img.width, alto=img.height)
        meta[nombre] = m
        print(f'{nombre:22s} {img.width}x{img.height}', flush=True)
    json.dump(meta, open(meta_ruta, 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
