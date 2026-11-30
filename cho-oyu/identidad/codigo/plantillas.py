#!/usr/bin/env python3
"""Las plantillas de la identidad «Meseta» del Cho Oyu (versión final, etapa 4): los fondos de los bloques de
texto de la web, de las tres familias elegidas.

    python3 plantillas.py [--escala 2] [familia ...]     # a ../plantillas/*.webp y ../plantillas/plantillas.json

  sastrugi   la nieve que el viento talla en la meseta cimera: losas de nieve venteada, con su canto estratificado
  turquesa   la piedra de la Diosa Turquesa, pulida, con matriz de limonita en tela de araña
  sal        la costra de sal de los lagos de la meseta, la mercancía del Nangpa La

Cada pieza sale de un campo de alturas (relieve a varias escalas), con luz rasante y sombras arrojadas
(sastrugi), especular y reflejo de entorno (turquesa) o destellos de cristal (sal); su borde está trabajado
(canto, bisel, fractura) y lleva sombra proyectada.  Se pinta a 2x (escala 2) y se guarda en WebP con alfa.  Para
cada pieza se mide su **zona segura** (el rectángulo donde el texto se lee sin tocar el relieve) y, en las de
9 cortes, el corte para `border-image`.  Determinista: la misma semilla da los mismos píxeles.
"""
import argparse
import json
import os
import sys
import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from materiales import (hexa, suave, mezcla, ruido, torcer, voronoi, normales, luz, difusa, especular,  # noqa: E402
                        oclusion, borde_roto, canto, con_sombra, desplazar, guardar, periodizar)

OUT = os.path.join(HERE, '..', 'plantillas')
E = 1.0          # escala global (se fija en main)
META = {}        # por pieza: zona segura, uso, 9 cortes
ALTURAS = {}     # campos de alturas que la web reilumina en vivo


def px(v):
    return int(round(v * E))


def calma(shape, cx=0.5, cy=0.5, rx=0.36, ry=0.32):
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx / W - cx) / rx) ** 2 + ((yy / H - cy) / ry) ** 2)
    return suave(1.15, 0.55, d)


def segura(nombre, caja, uso, nueve=None):
    """caja = (x0, y0, x1, y1) en fracciones de la pieza sin sombra."""
    META[nombre] = dict(zona=[round(v, 4) for v in caja], uso=uso, nueve=nueve)


# =========================================================================================== SASTRUGI
NIEVE_LUZ, NIEVE_MEDIA, NIEVE_SOMBRA, NIEVE_HONDA = hexa('#F7FBF9'), hexa('#D6E9E3'), hexa('#86B0AE'), hexa('#5F8F8F')


def campo_sastrugi(shape, rng, s=1.0, tranquilo=None):
    """Relieve de la nieve venteada: dos sistemas de crestas (el viento dominante del oeste y un rebufo algo
    girado), afiladas, con escalón a barlovento y rampa larga a sotavento; festones, hoyuelos de ablación y
    grano."""
    H, W = shape
    n = ruido(shape, 80 * s * E, rng, 4, 0.5, aniso=(1.0, 7.0))
    n = torcer(n, (ruido(shape, 220 * s * E, rng, 3) - 0.5) * 120 * s * E, (ruido(shape, 260 * s * E, rng, 2) - 0.5) * 50 * s * E)
    c1 = (1 - np.abs(2 * n - 1)) ** 3.0
    m = ruido(shape, 50 * s * E, rng, 3, 0.5, aniso=(1.0, 4.0))
    m = torcer(m, (ruido(shape, 160 * s * E, rng, 2) - 0.5) * 80 * s * E, (ruido(shape, 90 * s * E, rng, 2) - 0.5) * 60 * s * E)
    c2 = (1 - np.abs(2 * m - 1)) ** 4.0 * 0.45
    k = np.exp(-np.arange(0, int(48 * s * E)) / (14.0 * s * E)).astype(np.float32)
    k = np.concatenate([np.zeros(len(k) - 1, np.float32), k]); k /= k.sum()
    h = ndi.convolve1d(c1 + c2, k, axis=1, mode='reflect')
    h += 0.22 * ruido(shape, 30 * s * E, rng, 3, aniso=(1.0, 2.5)) * (0.4 + h)
    hoyos = suave(0.78, 0.92, ruido(shape, 14 * s * E, rng, 2))
    h -= 0.05 * hoyos
    if tranquilo is not None:
        h = h * (1 - 0.9 * tranquilo)
    h += 0.008 * ruido(shape, 2.0 * E, rng, 1) + 0.006 * ruido(shape, 5 * E, rng, 1)
    return h.astype(np.float32)


def pintar_nieve(h, el=17.0, az=270.0, relieve=60.0, calido=0.7):
    """Luz rasante con sombras arrojadas (cada punto, en sombra si una cresta lo tapa en la dirección del sol),
    sombra azul con dispersión bajo la superficie, caras al sol algo cálidas y destellos de escarcha."""
    H, W = h.shape
    rel = relieve * E
    n = normales(h, rel)
    L = luz(n, az, el)
    s = difusa(n, L) / np.sin(np.radians(el))
    alt = h * rel + np.arange(W, dtype=np.float32)[None, :] * np.tan(np.radians(el)) * (1 if az > 180 else -1)
    tapa = np.maximum.accumulate(alt, axis=1) if az > 180 else np.maximum.accumulate(alt[:, ::-1], axis=1)[:, ::-1]
    sombra = ndi.gaussian_filter(suave(0.0, 1.5, tapa - alt), 0.8 * E)
    ao = oclusion(h * rel, 5 * E) * 0.5
    col = mezcla(NIEVE_MEDIA, NIEVE_LUZ, suave(0.35, 1.0, s))
    col = mezcla(col, hexa('#FFF9F0'), suave(1.3, 2.2, s) * (1 - sombra) * calido)
    som = np.clip(sombra * (0.55 + 0.45 * suave(0.0, 0.6, ao)) + (1 - suave(0.0, 0.35, s)) * 0.45 * (1 - sombra), 0, 1)
    col = mezcla(col, NIEVE_SOMBRA, som)
    col = mezcla(col, hexa('#8CC4C2'), som * suave(0.2, 0.6, ao) * 0.35)        # luz que atraviesa la nieve
    col = col + 30 * especular(n, L, 90)[..., None] * (1 - sombra[..., None])
    escarcha = (np.random.default_rng(9).random(h.shape) > 0.9985).astype(np.float32) * (1 - sombra) * suave(0.9, 1.4, s)
    col = col + 255 * 0.55 * np.clip(ndi.gaussian_filter(escarcha, 0.6 * E) * 4, 0, 1)[..., None]
    return col


def estratos_nieve(cara, t, rng, H, W):
    """El canto de la losa: capas de nieve de cada nevada, costras de hielo azuladas, una línea de polvo y las
    marcas verticales del corte."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ond = (ruido((H, W), 160 * E, rng, 2) - 0.5) * 0.25
    q = t + ond
    capas = np.sin(q * 2 * np.pi * 3.2) * 0.5 + 0.5
    col = mezcla(hexa('#AFCFCB'), hexa('#E3F0EC'), capas[..., None] * 0.7)
    costra = suave(0.05, 0.0, np.abs(np.mod(q * 4.0, 1.0) - 0.5) - 0.42)
    col = mezcla(col, hexa('#7FAFB3'), costra * 0.8)
    polvo = suave(0.03, 0.0, np.abs(q - 0.62))
    col = mezcla(col, hexa('#A79F8E'), polvo * 0.5)
    corte = ruido((H, W), 3 * E, rng, 1, aniso=(8.0, 1.0))
    col = col * (0.9 + 0.16 * corte)[..., None]
    col = col * (1 - 0.35 * t)[..., None]                                         # más oscuro hacia abajo
    return col


def losa_nieve(shape, rng, prof=26, tranquilo_c=(0.5, 0.5, 0.38, 0.34), s=1.0, migas=40, rug=0.018, el=17.0):
    H, W = shape
    P = px(prof)
    alfa_top = np.zeros(shape, np.float32)                                       # deja sitio abajo para el canto
    alfa_top[:H - P] = borde_roto((H - P, W), rng, 0.04, rug, px(60), migas=0, suavidad=0.9 * E, esquina=0.02)
    h = campo_sastrugi(shape, rng, s, calma(shape, *tranquilo_c))
    col = pintar_nieve(h, el=el)
    # labio: el borde de la losa redondeado y más brillante, con sombra justo debajo
    d = ndi.distance_transform_edt(alfa_top > 0.5).astype(np.float32)
    labio = suave(px(10), 0, d) * (alfa_top > 0.5)
    col = mezcla(col, hexa('#FFFFFF'), labio * 0.35)
    alfa, cara, t = canto(alfa_top, px(prof))
    est = estratos_nieve(cara, t, rng, H, W)
    col = mezcla(col, est, cara)
    col = mezcla(col, hexa('#3F6B69'), (cara * suave(0.85, 1.0, t)) * 0.6)      # el pie, en sombra
    return col, alfa, h


def sastrugi(rng):
    out = {}
    sh = (px(700), px(1400))
    col, alfa, h = losa_nieve(sh, rng)
    ALTURAS['sastrugi_meseta'] = h
    out['meseta'] = (col, alfa)
    segura('sastrugi_meseta', (0.18, 0.2, 0.82, 0.76), 'texto largo de los capítulos de montaña')

    # cornisa: el labio de nieve colgado; abre los capítulos
    sh = (px(640), px(1400))
    H, W = sh
    col, alfa_l, h = losa_nieve(sh, rng, prof=30, tranquilo_c=(0.5, 0.6, 0.40, 0.28))
    xx = np.arange(W, dtype=np.float32)
    perfil = 0.13 * H + 0.05 * H * np.sin(xx / W * 5.3 + 1.2) + 0.035 * H * (ruido((1, W), px(90), rng, 4)[0] - 0.5) * 2
    yy = np.arange(H, dtype=np.float32)[:, None]
    corte = suave(-1.5 * E, 1.5 * E, yy - perfil[None, :])
    labio = np.exp(-((yy - perfil[None, :] - px(12)) / px(10)) ** 2)
    col = mezcla(col, hexa('#FFFFFF'), labio * 0.5)
    col = col * (1 - 0.3 * np.exp(-((yy - perfil[None, :] - px(40)) / px(18)) ** 2))[..., None]
    # carámbanos que cuelgan del labio
    for x0 in rng.uniform(0.05, 0.95, 26) * W:
        L_ = rng.uniform(8, 34) * E
        y0 = np.interp(x0, xx, perfil) + px(6)
        cuerpo = suave(px(3.5), 0, np.abs(xx[None, :] - x0) + (yy - y0) / L_ * px(3)) * (yy > y0) * (yy < y0 + L_)
        col = mezcla(col, hexa('#CFE8EA'), cuerpo * 0.85)
    out['cornisa'] = (col, alfa_l * corte)
    segura('sastrugi_cornisa', (0.14, 0.34, 0.86, 0.80), 'apertura de capítulo: número, nombre y cota')

    # costra de viento: placas rotas, con la nieve honda en las juntas
    sh = (px(780), px(1200))
    H, W = sh
    col, alfa, h = losa_nieve(sh, rng, s=0.8, tranquilo_c=(0.5, 0.5, 0.42, 0.36))
    tor = ((ruido(sh, px(120), rng, 3) - .5) * px(70), (ruido(sh, px(120), rng, 3) - .5) * px(70))
    f1, f2, idx, _ = voronoi(sh, 9, rng, torsion=tor)
    junta = suave(px(3.2), px(1.0), f2 - f1)
    labio_j = suave(px(7), px(3), f2 - f1) * (1 - junta)
    col = mezcla(col, col * 1.04 + 6, labio_j)
    col = mezcla(col, hexa('#3E6E6C'), junta * 0.9)
    out['costra'] = (col, alfa)
    segura('sastrugi_costra', (0.16, 0.2, 0.84, 0.78), 'datos duros: la tormenta, las congelaciones, los avisos')

    # penacho: vertical; arriba, la nieve barrida en estelas que se deshacen
    sh = (px(1400), px(820))
    H, W = sh
    col, alfa, h = losa_nieve(sh, rng, s=0.9, tranquilo_c=(0.5, 0.58, 0.42, 0.30))
    estela = ruido(sh, px(18), rng, 3, aniso=(1.0, 14.0))
    yy = np.arange(H, dtype=np.float32)[:, None] / H
    polvo = suave(0.6, 0.95, estela) * suave(0.30, 0.0, yy)
    col = mezcla(col, hexa('#F6FBF8'), polvo * 0.85)
    alfa = alfa * suave(0.0, 0.11, yy + (estela - 0.5) * 0.09)
    out['penacho'] = (col, alfa)
    segura('sastrugi_penacho', (0.14, 0.36, 0.86, 0.80), 'columna y móvil')

    # bloque: un bloque cortado de nieve, con mucho canto a la vista: para una cifra o un dato
    sh = (px(720), px(1000))
    col, alfa, h = losa_nieve(sh, rng, prof=120, s=0.7, tranquilo_c=(0.5, 0.42, 0.40, 0.30), migas=25, rug=0.012)
    out['bloque'] = (col, alfa)
    segura('sastrugi_bloque', (0.16, 0.16, 0.84, 0.62), 'una cifra o un dato, con su rótulo')

    # ventisquero: tira larga y baja de nieve acumulada; pies de lámina y separadores
    sh = (px(260), px(1500))
    H, W = sh
    col, alfa, h = losa_nieve(sh, rng, prof=18, s=0.6, tranquilo_c=(0.5, 0.5, 0.42, 0.30), migas=30, rug=0.03)
    xx = np.arange(W, dtype=np.float32) / W
    yy = np.arange(H, dtype=np.float32)[:, None] / H
    cuna = suave(0.0, 0.08, xx)[None, :] * suave(1.0, 0.86, xx)[None, :]
    out['ventisquero'] = (col, alfa * np.maximum(cuna, suave(0.25, 0.75, yy) * 0))
    segura('sastrugi_ventisquero', (0.08, 0.22, 0.92, 0.74), 'pie de lámina, separador')

    # nueve cortes: losa cuadrada con canto; el centro, liso, se estira
    # (la calma cubre todo el tramo que se repite: una calma elíptica, repetida, haría bandas)
    sh = (px(900), px(900))
    col, alfa, h = losa_nieve(sh, rng, prof=26, tranquilo_c=(0.5, 0.5, 0.62, 0.62), migas=30)
    out['meseta_9'] = (col, alfa)
    segura('sastrugi_meseta_9', (0.2, 0.2, 0.8, 0.8), 'bloque de cualquier tamaño (border-image)',
           nueve=[0.25, 0.25, 0.28, 0.25])
    return out


# =========================================================================================== TURQUESA
TQ = [hexa('#2F8F87'), hexa('#4FB8AC'), hexa('#6FD3C3'), hexa('#93E2D2'), hexa('#C3EEE2')]


def piedra_turquesa(shape, rng, celdas=80, tranquilo=None, s=1.0):
    """La turquesa: nubes de tono (de verde azulado hondo a celeste), manchas de tiza, una zona verdosa de hierro
    y, encima, su matriz: una red gruesa de limonita (bordes de un Voronoi deformado, de grosor irregular, con
    halo ocre) y, a parches, la tela de araña fina; motas de pirita y picaduras."""
    H, W = shape
    t = ruido(shape, px(170) * s, rng, 5)
    col = mezcla(TQ[0], TQ[1], suave(0.10, 0.45, t))
    col = mezcla(col, TQ[2], suave(0.42, 0.70, t))
    col = mezcla(col, TQ[3], suave(0.68, 0.92, t))
    verde = suave(0.62, 0.85, ruido(shape, px(260) * s, rng, 3))
    col = mezcla(col, col * np.array([0.84, 1.02, 0.86], np.float32), verde * 0.55)
    tiza = suave(0.70, 0.9, ruido(shape, px(55) * s, rng, 3))
    col = mezcla(col, TQ[4], tiza * 0.65)

    def red(n, ancho_min, ancho_max, escala_t):
        pts = rng.random((n * 3, 2)) * [W, H]
        if tranquilo is not None:
            keep = rng.random(len(pts)) > tranquilo[np.clip(pts[:, 1].astype(int), 0, H - 1), np.clip(pts[:, 0].astype(int), 0, W - 1)] * 0.85
            pts = pts[keep]
        pts = pts[:n]
        tor = ((ruido(shape, px(70) * escala_t, rng, 3) - 0.5) * px(50) * escala_t,
               (ruido(shape, px(70) * escala_t, rng, 3) - 0.5) * px(50) * escala_t)
        f1, f2, _, _ = voronoi(shape, len(pts), rng, puntos=pts, torsion=tor)
        ancho = (ancho_min + (ancho_max - ancho_min) * ruido(shape, px(50), rng, 3) ** 2) * E
        return f2 - f1, ancho
    e, ancho = red(celdas, 0.6, 3.6, s)
    vena = suave(ancho, 0.0, e)
    halo = suave(ancho * 3.4, ancho, e) * (1 - vena)
    vena = vena * (0.4 + 0.6 * suave(0.5, 0.72, ruido(shape, px(30), rng, 2)))
    e2, ancho2 = red(int(celdas * 4.5), 0.35, 1.2, 0.5 * s)
    parche = suave(0.55, 0.75, ruido(shape, px(180), rng, 3))
    if tranquilo is not None:
        parche = parche * (1 - tranquilo)
    fina = suave(ancho2, 0.0, e2) * parche
    col = mezcla(col, hexa('#9A7646'), halo * 0.55)
    col = mezcla(col, hexa('#2B2017'), np.maximum(vena, fina * 0.85))
    pirita = ndi.gaussian_filter((rng.random(shape) > 0.9993).astype(np.float32), 1.0 * E) * 7 * np.maximum(vena, fina)
    col = mezcla(col, hexa('#E6C873'), np.clip(pirita, 0, 1))
    picado = ndi.gaussian_filter((rng.random(shape) > 0.9996).astype(np.float32), 0.8 * E) * 5
    col = mezcla(col, hexa('#1E3A36'), np.clip(picado, 0, 0.8))
    return col, np.maximum(vena, fina)


def pulir(col, h, vena, relieve=50.0, brillo=1.0, ventana=True):
    """Pulido a espejo: la matriz, más blanda, queda un pelo hundida; luz difusa, especular fuerte y el reflejo
    de una ventana (una banda clara en diagonal) en la parte alta de la piedra."""
    h = h - vena * 0.006
    n = normales(h, relieve * E)
    L = luz(n, 315, 48)
    d = difusa(n, L)
    out = col * (0.60 + 0.46 * d[..., None])
    out = out + 255 * 0.55 * brillo * especular(n, L, 70)[..., None]
    if ventana:
        H, W = h.shape
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        u = (xx / W) * 0.8 + (yy / H) * 0.6
        banda = np.exp(-((u - 0.42) / 0.05) ** 2) * suave(0.15, 0.6, n[..., 2]) * 0.10
        out = out + 255 * banda[..., None]
    return out


def bisel(alfa, ancho):
    d = ndi.distance_transform_edt(alfa > 0.5).astype(np.float32)
    return suave(0, ancho, d)


def facetas(alfa, ancho):
    """Chaflán tallado: un plano inclinado de `ancho` px alrededor de la pieza, con el canto brillante."""
    d = ndi.distance_transform_edt(alfa > 0.5).astype(np.float32)
    return np.clip(d / ancho, 0, 1), suave(1.8 * E, 0.4 * E, d)


def rectangulo_redondo(shape, r, margen):
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = np.maximum(np.maximum(r + margen - xx, xx - (W - 1 - margen - r)), 0)
    dy = np.maximum(np.maximum(r + margen - yy, yy - (H - 1 - margen - r)), 0)
    return suave(1.2 * E, -1.2 * E, np.hypot(dx, dy) - r)


def turquesa(rng):
    out = {}
    # tabla: la placa con chaflán; el nombre, las citas, los topónimos
    sh = (px(680), px(1300))
    alfa = rectangulo_redondo(sh, px(40), px(22))
    tr = calma(sh, 0.5, 0.5, 0.36, 0.34)
    col, vena = piedra_turquesa(sh, rng, 70, tr)
    f, filo = facetas(alfa, px(26))
    h = f * 0.55 + bisel(alfa, px(60)) * 0.25
    col = pulir(col, h, vena)
    col = mezcla(col, hexa('#E9FBF5'), filo * 0.55)
    out['tabla'] = (col, alfa)
    segura('turquesa_tabla', (0.17, 0.2, 0.83, 0.8), 'el nombre, las citas, los topónimos')

    # cabujón: la cúpula; una cifra (la cota del momento)
    sh = (px(500), px(740))
    H, W = sh
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    e = ((xx - W / 2) / (W / 2 - px(14))) ** 2 + ((yy - H / 2) / (H / 2 - px(14))) ** 2
    alfa = suave(1.0, 0.985, e)
    col, vena = piedra_turquesa(sh, rng, 24, calma(sh, 0.5, 0.5, 0.33, 0.30), 0.7)
    h = np.sqrt(np.clip(1 - e, 0, 1)) * 0.9
    col = pulir(col, h, vena, relieve=160, brillo=1.4)
    out['cabujon'] = (col, alfa)
    segura('turquesa_cabujon', (0.22, 0.24, 0.78, 0.76), 'una cifra: la cota del momento')

    # teselas: incrustación de piezas irregulares en resina oscura; separador entre capítulos
    sh = (px(250), px(1500))
    H, W = sh
    col, vena = piedra_turquesa(sh, rng, 170)
    f1, f2, idx, pts = voronoi(sh, 60, rng, torsion=((ruido(sh, px(40), rng, 2) - .5) * px(10), (ruido(sh, px(40), rng, 2) - .5) * px(10)))
    junta = suave(px(2.6), px(4.6), f2 - f1)
    tono = np.random.default_rng(5).random(idx.max() + 1).astype(np.float32)
    col = col * (0.86 + 0.24 * tono[idx])[..., None]
    domo = np.clip(f2 - f1, 0, px(30)) / px(30)
    h = junta * (0.5 + 0.5 * domo) * 0.6
    col = pulir(col, h, vena, relieve=26, ventana=False)
    col = mezcla(hexa('#16201C'), col, junta)
    alfa = borde_roto(sh, rng, 0.06, 0.01, px(80), suavidad=0.8 * E)
    out['teselas'] = (col, alfa)
    segura('turquesa_teselas', (0.06, 0.25, 0.94, 0.75), 'separador entre capítulos, pie de lámina')

    # esquirla: fragmento con fractura concoidea mate; notas al margen
    sh = (px(660), px(920))
    H, W = sh
    from PIL import Image, ImageDraw
    ang = np.sort(rng.uniform(0, 2 * np.pi, 10)); rad = rng.uniform(0.80, 1.0, 10)
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([(W / 2 + np.cos(a) * r * W * 0.46, H / 2 + np.sin(a) * r * H * 0.45) for a, r in zip(ang, rad)], fill=255)
    m = ndi.gaussian_filter(np.asarray(m, np.float32) / 255, 4 * E)
    alfa = suave(0.45, 0.55, m + (ruido(sh, px(22), rng, 3) - 0.5) * 0.22)
    col, vena = piedra_turquesa(sh, rng, 44, calma(sh, 0.5, 0.5, 0.34, 0.32), 0.8)
    borde = 1 - bisel(alfa, px(34))
    d = ndi.distance_transform_edt(alfa > 0.5).astype(np.float32)
    concoide = np.sin(d / (4.5 * E) + ruido(sh, px(30), rng, 2) * 6) * borde
    h = (1 - borde) * 0.6 + concoide * 0.07
    col = mezcla(col, col * 0.80 + 24, borde * 0.75)
    col = pulir(col, h, vena, relieve=40)
    out['esquirla'] = (col, alfa)
    segura('turquesa_esquirla', (0.24, 0.26, 0.76, 0.74), 'notas al margen')

    # cuentas: sarta de cuentas de turquesa en cordón rojo, con separadores de hueso; listas y créditos
    sh = (px(220), px(1500))
    H, W = sh
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    col = np.zeros((H, W, 3), np.float32)
    alfa = np.zeros(sh, np.float32)
    hh = np.zeros(sh, np.float32)
    cy = H / 2 + np.sin(xx / W * np.pi) * px(10)
    cordon = suave(px(5), px(3), np.abs(yy - cy))
    col = mezcla(col, mezcla(hexa('#7E1F1C'), hexa('#B23A2E'), 0.5 + 0.5 * np.sin((xx + yy) / (3 * E))), cordon)
    alfa = np.maximum(alfa, cordon)
    piedra, vena = piedra_turquesa(sh, rng, 120)
    x = px(40)
    while x < W - px(40):
        r = rng.uniform(46, 66) * E / 2
        ry = r * rng.uniform(0.92, 1.08)
        c0 = np.interp(x, np.arange(W), cy[0])
        e = ((xx - x) / r) ** 2 + ((yy - c0) / ry) ** 2
        cuenta = suave(1.0, 0.95, e)
        hh = np.maximum(hh, np.sqrt(np.clip(1 - e, 0, 1)) * cuenta)
        alfa = np.maximum(alfa, cuenta)
        col = mezcla(col, piedra * rng.uniform(0.9, 1.08), cuenta)
        x += 2 * r + px(6)
        if rng.random() < 0.35:                                                   # separador de hueso
            ec = ((xx - x - px(6)) / px(7)) ** 2 + ((yy - c0) / px(16)) ** 2
            sep = suave(1.0, 0.9, ec)
            col = mezcla(col, hexa('#E8DCC2'), sep); alfa = np.maximum(alfa, sep)
            hh = np.maximum(hh, np.sqrt(np.clip(1 - ec, 0, 1)) * sep * 0.6)
            x += px(20)
    col = pulir(col, hh * 0.9, vena * (hh > 0.05), relieve=60, ventana=False)
    out['cuentas'] = (col, alfa)
    segura('turquesa_cuentas', (0.02, 0.0, 0.98, 1.0), 'listas, créditos, adorno de cierre')

    # nueve cortes: placa cuadrada con chaflán; bloques de cualquier tamaño
    sh = (px(900), px(900))
    alfa = rectangulo_redondo(sh, px(40), px(22))
    col, vena = piedra_turquesa(sh, rng, 60, calma(sh, 0.5, 0.5, 0.62, 0.62))   # calma en todo el tramo repetido
    f, filo = facetas(alfa, px(26))
    col = pulir(col, f * 0.55 + bisel(alfa, px(60)) * 0.25, vena)
    col = mezcla(col, hexa('#E9FBF5'), filo * 0.55)
    out['tabla_9'] = (col, alfa)
    segura('turquesa_tabla_9', (0.2, 0.2, 0.8, 0.8), 'cita o nota de cualquier tamaño (border-image)', nueve=[0.24, 0.24, 0.24, 0.24])
    return out


# =========================================================================================== SAL
SAL_LUZ, SAL_MEDIA, SAL_SOMBRA = hexa('#F8F7F2'), hexa('#E5E1D8'), hexa('#A7A49B')


def cristales(shape, rng, densidad=0.0016):
    pts = (rng.random(shape) < densidad).astype(np.float32) * rng.random(shape).astype(np.float32)
    brillo = ndi.gaussian_filter(pts, 0.7 * E) * 5
    n = int(9 * E) | 1
    k = np.zeros((n, n), np.float32)
    k[n // 2, :] = np.concatenate([np.linspace(0, 1, n // 2 + 1), np.linspace(1, 0, n // 2 + 1)[1:]])
    k[:, n // 2] = k[n // 2, :]
    cruz = ndi.convolve(pts * (pts > 0.85), k, mode='constant') * 0.5
    return np.clip(brillo + cruz, 0, 1)


def costra_sal(shape, rng, celdas, tranquilo=None):
    """Polígonos de costra: los rebordes crecen levantados en «tejadillos» de cristal; dentro, la costra es casi
    plana con grano de cristal; algunas celdas, rosadas o pardas (barro y algas de la salmuera)."""
    H, W = shape
    tor = ((ruido(shape, px(90), rng, 3) - 0.5) * px(34), (ruido(shape, px(90), rng, 3) - 0.5) * px(34))
    f1, f2, idx, pts = voronoi(shape, celdas, rng, torsion=tor)
    e = f2 - f1
    reborde = suave(px(18), px(2), e)
    cresta = suave(px(5), px(1.2), e)
    surco = suave(px(1.6), 0.0, e)
    h = reborde * 0.9 + cresta * 0.5 - surco * 1.1 + 0.10 * suave(0, px(70), f1)
    h += 0.10 * ruido(shape, px(6), rng, 2) + 0.05 * ruido(shape, px(2), rng, 1)
    if tranquilo is not None:
        h = h * (1 - 0.6 * tranquilo)
    tono = np.random.default_rng(3).random(idx.max() + 1).astype(np.float32)[idx]
    return h.astype(np.float32), surco, tono, reborde


def pintar_sal(h, surco, tono, rng, relieve=14.0, az=300.0, el=40.0, reborde=None):
    n = normales(h, relieve * E)
    L = luz(n, az, el)
    d = difusa(n, L) / np.sin(np.radians(el))
    col = mezcla(SAL_SOMBRA, SAL_MEDIA, suave(0.2, 0.8, d))
    col = mezcla(col, SAL_LUZ, suave(0.8, 1.2, d))
    col = col * (0.965 + 0.06 * tono[..., None])
    col = mezcla(col, hexa('#ECDAD3'), suave(0.72, 1.0, tono) * 0.4)
    col = mezcla(col, hexa('#DCD2BE'), suave(0.3, 0.0, tono) * 0.3)
    polvo = suave(0.6, 0.85, ruido(h.shape, px(120), rng, 3))
    col = mezcla(col, hexa('#CBBFAA'), polvo * 0.25)
    col = mezcla(col, hexa('#57534A'), surco * 0.9)
    if reborde is not None:
        col = mezcla(col, hexa('#FFFFFF'), suave(0.5, 1.0, reborde) * 0.25)
    col = col + 255 * 0.85 * cristales(h.shape, rng)[..., None]
    return col


def corte_sal(H, W, t, rng):
    """El espesor de la costra rota: la capa blanca de cristal arriba y el barro gris pardo debajo, con
    cristales sueltos."""
    capa = suave(0.42, 0.55, t + (ruido((H, W), px(60), rng, 2) - 0.5) * 0.2)
    col = mezcla(hexa('#EDEAE2'), hexa('#7D766A'), capa)
    col = col * (0.88 + 0.2 * ruido((H, W), px(3), rng, 2))[..., None]
    col = col + 255 * 0.6 * cristales((H, W), rng, 0.003)[..., None] * (1 - capa)[..., None]
    return col * (1 - 0.3 * t)[..., None]


def losa_sal(shape, rng, celdas, prof=30, tranquilo=(0.5, 0.5, 0.38, 0.34), rug=0.022):
    H, W = shape
    P = px(prof)
    alfa_top = np.zeros(shape, np.float32)
    alfa_top[:H - P] = borde_roto((H - P, W), rng, 0.04, rug, px(45), suavidad=0.8 * E)
    h, surco, tono, reb = costra_sal(shape, rng, celdas, calma(shape, *tranquilo))
    col = pintar_sal(h, surco, tono, rng, reborde=reb)
    alfa, cara, t = canto(alfa_top, P)
    col = mezcla(col, corte_sal(H, W, t, rng), cara)
    return col, alfa


def cuerda(xx, yy, x0, ancho, rng):
    """Cuerda de pelo de yak de dos cabos retorcidos, con pelos sueltos."""
    dx = xx - x0
    banda = suave(ancho, ancho * 0.82, np.abs(dx))
    fase = (yy / (ancho * 0.9) + dx / ancho * 1.6) * np.pi
    cabos = 0.5 + 0.5 * np.sin(fase)
    sombra = 0.55 + 0.45 * np.cos(np.clip(dx / ancho, -1, 1) * np.pi / 2)
    col = mezcla(hexa('#24190F'), hexa('#6E5641'), (cabos * sombra)[..., None])
    pelos = ndi.convolve((rng.random(xx.shape) > 0.9994).astype(np.float32), np.eye(int(9 * E) | 1, dtype=np.float32), mode='constant')
    col = mezcla(col, hexa('#8A7258'), np.clip(pelos, 0, 1) * 0.7)
    return col, banda


def sal(rng):
    out = {}
    sh = (px(720), px(1400))
    col, alfa = losa_sal(sh, rng, 70)
    out['salar'] = (col, alfa)
    segura('sal_salar', (0.18, 0.2, 0.82, 0.74), 'cronologías y cifras del paso')

    # ladrillo: el bloque de sal de la caravana, cortado a sierra, con aristas mordidas y dos vueltas de cuerda
    sh = (px(640), px(1040))
    H, W = sh
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    alfa = borde_roto(sh, rng, 0.05, 0.012, px(80), suavidad=0.9 * E, esquina=0.035)
    sierra = ruido(sh, px(8), rng, 2, aniso=(1.0, 30.0))
    h = 0.14 * sierra + 0.18 * ruido(sh, px(120), rng, 3) + bisel(alfa, px(26)) * 0.8
    mordida = suave(0.72, 0.85, ruido(sh, px(40), rng, 3)) * (1 - bisel(alfa, px(40)))
    h -= mordida * 0.3
    col = pintar_sal(h, np.zeros(sh, np.float32), np.full(sh, 0.5, np.float32), rng, relieve=30)
    col = mezcla(col, hexa('#C9C1B1'), mordida * 0.5)
    for cx in (0.22, 0.78):
        x0 = cx * W + (ruido((1, H), px(60), rng, 2)[0] - 0.5)[:, None] * px(10)
        cc, banda = cuerda(xx, yy, x0, px(17), rng)
        col = col * (1 - 0.3 * suave(px(30), px(18), np.abs(xx - x0)) * (1 - banda))[..., None]
        col = mezcla(col, cc, banda)
        alfa = np.maximum(alfa, banda * (yy > px(10)) * (yy < H - px(10)))
    out['ladrillo'] = (col, alfa)
    segura('sal_ladrillo', (0.30, 0.22, 0.70, 0.78), 'una cifra grande (la cota del paso)')

    # veta: el corte de la costra en láminas de evaporación; tablas y datos en columnas
    sh = (px(660), px(1300))
    H, W = sh
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    y2 = yy + (ruido(sh, px(260), rng, 3) - 0.5) * px(46)
    lam = np.floor(y2 / px(14))
    tonos = np.random.default_rng(11).random(400).astype(np.float32)
    t = tonos[np.clip(lam.astype(int) + 40, 0, 399)]
    barro = ((t > 0.86) * suave(0.3, 0.55, ruido(sh, px(160), rng, 2, aniso=(1.0, 5.0)))).astype(np.float32)
    col = mezcla(hexa('#E2DDD2'), hexa('#F8F6F0'), t)
    col = mezcla(col, hexa('#978B7B'), barro * 0.85)
    lin = suave(1.2 * E, 0.0, np.mod(y2, px(14))) * 0.15
    hh = 0.12 * ruido(sh, px(5), rng, 2) + lin
    n = normales(hh, 18 * E)
    dd = difusa(n, luz(n, 300, 40)) / np.sin(np.radians(40))
    col = col * (0.86 + 0.16 * np.clip(dd, 0, 1.4))[..., None]
    col = col + 255 * 0.7 * cristales(sh, rng, 0.001)[..., None]
    alfa = borde_roto(sh, rng, 0.04, 0.02, px(60), suavidad=0.8 * E)
    out['veta'] = (col, alfa)
    segura('sal_veta', (0.10, 0.16, 0.90, 0.84), 'tablas y datos en columnas')

    # terrón: un trozo de costra con su espesor; una cifra al margen
    sh = (px(480), px(660))
    col, alfa = losa_sal(sh, rng, 9, prof=36, tranquilo=(0.5, 0.45, 0.32, 0.28), rug=0.05)
    out['terron'] = (col, alfa)
    segura('sal_terron', (0.24, 0.24, 0.76, 0.66), 'una cifra al margen')

    # cristal: halita en tolva (los cubos huecos escalonados que crecen en la salmuera); un número
    sh = (px(560), px(560))
    H, W = sh
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    c = (W / 2, H / 2)
    ang = np.radians(8)
    u = (xx - c[0]) * np.cos(ang) + (yy - c[1]) * np.sin(ang)
    v = -(xx - c[0]) * np.sin(ang) + (yy - c[1]) * np.cos(ang)
    r = np.maximum(np.abs(u), np.abs(v))
    R = px(236)
    alfa = suave(R + 1.5 * E, R - 1.5 * E, r) * (1 - 0.0 * r)
    escalon = np.floor(r / px(26))
    h = -(R - r) / R * 0.6 + escalon * 0.04                                      # tolva: baja hacia el centro
    col = pintar_sal(h.astype(np.float32), np.zeros(sh, np.float32), np.full(sh, 0.5, np.float32), rng, relieve=40, el=35)
    borde_e = suave(1.6 * E, 0, np.abs(np.mod(r, px(26)) - px(13)) - px(11.5))
    col = mezcla(col, hexa('#FFFFFF'), borde_e * 0.5)
    col = mezcla(col, col * 0.86, suave(R * 0.3, 0, r) * 0.5)
    out['cristal'] = (col, alfa)
    segura('sal_cristal', (0.26, 0.26, 0.74, 0.74), 'un número dentro del cristal')

    # nueve cortes
    sh = (px(900), px(900))
    col, alfa = losa_sal(sh, rng, 40, tranquilo=(0.5, 0.5, 0.62, 0.62))   # calma en todo el tramo repetido
    out['salar_9'] = (col, alfa)
    segura('sal_salar_9', (0.2, 0.2, 0.8, 0.8), 'datos de cualquier tamaño (border-image)', nueve=[0.25, 0.25, 0.28, 0.25])
    return out


FAMILIAS = {'sastrugi': sastrugi, 'turquesa': turquesa, 'sal': sal}


def main():
    global E
    ap = argparse.ArgumentParser()
    ap.add_argument('familias', nargs='*')
    ap.add_argument('--escala', type=float, default=2.0)
    ap.add_argument('--salida', default=OUT)
    a = ap.parse_args()
    E = a.escala
    os.makedirs(a.salida, exist_ok=True)
    meta_ruta = os.path.join(a.salida, 'plantillas.json')
    todo = json.load(open(meta_ruta)) if os.path.exists(meta_ruta) else {}
    for i, nom in enumerate(FAMILIAS):
        if a.familias and nom not in a.familias:
            continue
        rng = np.random.default_rng(20261130 + i)
        for var, (rgb, alfa) in FAMILIAS[nom](rng).items():
            clave = f'{nom}_{var}'
            H, W = alfa.shape
            col, al, M = con_sombra(rgb, alfa)
            m = META.get(clave, {})
            if m.get('nueve'):          # el tramo que se repite, sin costuras (ver materiales.periodizar)
                n = m['nueve']
                corte = [int(n[0] * H + M), int(n[1] * W + M), int(n[2] * H + M), int(n[3] * W + M)]
                col, al = periodizar(col, al, *corte, k=px(20))
            ruta = os.path.join(a.salida, f'{clave}.webp')
            guardar(col, al, ruta, calidad=84)
            H2, W2 = al.shape
            z = m.get('zona', [0.2, 0.2, 0.8, 0.8])
            # la zona segura y los cortes, referidos a la imagen con su margen de sombra
            zona = [(z[0] * W + M) / W2, (z[1] * H + M) / H2, (z[2] * W + M) / W2, (z[3] * H + M) / H2]
            todo[clave] = dict(archivo=f'{clave}.webp', ancho=W2, alto=H2, uso=m.get('uso', ''),
                               zona=[round(v, 4) for v in zona],
                               zona_px=[int(zona[0] * W2), int(zona[1] * H2), int(zona[2] * W2), int(zona[3] * H2)],
                               escala=E)
            if m.get('nueve'):
                n = m['nueve']
                todo[clave]['nueve'] = [int(n[0] * H + M), int(n[1] * W + M), int(n[2] * H + M), int(n[3] * W + M)]
            print(f'{clave:28s} {W2}x{H2}  {os.path.getsize(ruta) // 1024} KB', flush=True)
    json.dump(dict(sorted(todo.items())), open(meta_ruta, 'w'), indent=1, ensure_ascii=False)
    from PIL import Image
    for k, h in ALTURAS.items():
        h2 = ndi.zoom(h, 700 / h.shape[1], order=1)
        h2 = (h2 - h2.min()) / (h2.max() - h2.min() + 1e-6)
        Image.fromarray((h2 * 255).astype(np.uint8), 'L').save(os.path.join(a.salida, f'{k}_altura.png'), optimize=True)


if __name__ == '__main__':
    main()
