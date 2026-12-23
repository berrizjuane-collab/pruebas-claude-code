"""Utilería vectorial (README §5): carpas domo, comedor, banderas de oración, escaladores, yaks, piedras,
cuerdas fijas, frontales, estrellas y luna.  Todo se coloca en coordenadas del mundo (se proyecta con
la cámara de la escena), se ordena de atrás hacia adelante y se dibuja en el lienzo a SS×.
dibujar_utileria() registra cada objeto en una máscara para el re-pincelado (§5.4); las estrellas,
los frontales y su halo no se repintan."""
import math
import numpy as np
from PIL import Image, ImageDraw
import render3d as R3

COLORES_CARPA = [(222, 168, 44), (214, 104, 38), (196, 58, 44), (226, 196, 70), (64, 112, 168), (92, 140, 70),
                 (230, 122, 30)]
BANDERAS = [(46, 84, 170), (236, 236, 228), (196, 52, 44), (52, 140, 74), (232, 192, 46)]


def _tono(c, k):
    return tuple(int(np.clip(v * k, 0, 255)) for v in c)


class Proxy:
    """Dibuja a la vez en el lienzo y en la máscara de rebrush (README §5.4)."""

    def __init__(self, lienzo, mascara):
        self.d = ImageDraw.Draw(lienzo)
        self.da = ImageDraw.Draw(lienzo, 'RGBA')      # para velos translúcidos (humo), sin máscara
        self.m = ImageDraw.Draw(mascara) if mascara is not None else None

    def polygon(self, pts, fill):
        self.d.polygon(pts, fill=fill)
        if self.m: self.m.polygon(pts, fill=255)

    def ellipse(self, box, fill):
        self.d.ellipse(box, fill=fill)
        if self.m: self.m.ellipse(box, fill=255)

    def line(self, pts, fill, width):
        self.d.line(pts, fill=fill, width=max(1, int(round(width))), joint='curve')
        if self.m: self.m.line(pts, fill=255, width=max(1, int(round(width))))

    def chord(self, box, a0, a1, fill):
        self.d.chord(box, a0, a1, fill=fill)
        if self.m: self.m.chord(box, a0, a1, fill=255)

    def pieslice(self, box, a0, a1, fill):
        self.d.pieslice(box, a0, a1, fill=fill)
        if self.m: self.m.pieslice(box, a0, a1, fill=255)


def _lado_sol(esc, cam):
    """+1 si el sol ilumina el lado derecho de los objetos en pantalla, -1 si el izquierdo."""
    az = math.radians(esc['sol'][0])
    s = math.sin(az - cam.rumbo)
    return 1.0 if s >= 0 else -1.0


def _visible(info, u, v, d, cam, tol=0.04):
    H, W = info['prof'].shape
    ui, vi = int(np.clip(u, 0, W - 1)), int(np.clip(v - 1, 0, H - 1))
    p = info['prof'][vi, ui]
    return (not np.isfinite(p)) or p > d * (1 - tol) - 3


def suelo(x, y):
    import escena as E
    return E.altura_suelo(x, y)


def carpa(P, u, v, esc_px, color, lado, rng, tipo='domo'):
    """Carpa domo: semielipse, mitad en sombra (×0.62), gajo de luz y puerta oscura."""
    w = 2.3 * esc_px * rng.uniform(0.9, 1.15)
    h = 1.25 * esc_px * rng.uniform(0.9, 1.1)
    box = [u - w / 2, v - h, u + w / 2, v + h]
    sombra = _tono(color, 0.62)
    # (Cho Oyu) sombra de contacto en la nieve, hacia el lado opuesto al sol, y vientos tensados
    for k in range(6):
        e = 1 + 0.12 * k
        P.da.ellipse([u - w * 0.62 * e - lado * w * 0.22, v - 0.10 * h * e, u + w * 0.62 * e - lado * w * 0.22,
                      v + 0.16 * h * e], fill=(40, 46, 80, 26))
    P.d.line([u - w * 0.42, v - h * 0.55, u - w * 0.85, v + 0.05 * h], fill=_tono(color, 0.5), width=max(1, int(0.02 * esc_px)))
    P.d.line([u + w * 0.42, v - h * 0.55, u + w * 0.85, v + 0.05 * h], fill=_tono(color, 0.5), width=max(1, int(0.02 * esc_px)))
    P.chord(box, 180, 360, fill=sombra)
    if lado > 0:
        P.pieslice(box, 270, 360, fill=color)
        P.pieslice([u - w * 0.12, v - h * 0.95, u + w * 0.42, v + h * 0.95], 270, 330, fill=_tono(color, 1.12))
    else:
        P.pieslice(box, 180, 270, fill=color)
        P.pieslice([u - w * 0.42, v - h * 0.95, u + w * 0.12, v + h * 0.95], 210, 270, fill=_tono(color, 1.12))
    # varillas
    P.line([u - w / 2, v, u - w * 0.05, v - h, u + w / 2, v], fill=_tono(color, 0.45), width=max(1, 0.05 * esc_px))
    # puerta
    pw = w * 0.22; ph = h * 0.62
    P.chord([u - pw / 2 - lado * w * 0.12, v - ph, u + pw / 2 - lado * w * 0.12, v + ph], 180, 360, fill=(36, 30, 34))
    # base / nieve apilada
    P.line([u - w * 0.55, v + 0.02 * esc_px, u + w * 0.55, v + 0.02 * esc_px], fill=(230, 232, 236), width=0.12 * esc_px)


def comedor(P, u, v, esc_px, color, lado, rng):
    """Tienda comedor de campo base: cuerpo trapecial con techo a dos aguas."""
    w = 4.8 * esc_px; h = 2.2 * esc_px; hr = 0.8 * esc_px
    cuerpo = [(u - w / 2, v), (u + w / 2, v), (u + w / 2 - 0.1 * esc_px, v - h), (u - w / 2 + 0.1 * esc_px, v - h)]
    P.polygon(cuerpo, fill=_tono(color, 0.75 if lado < 0 else 0.95))
    techo = [(u - w / 2 + 0.1 * esc_px, v - h), (u + w / 2 - 0.1 * esc_px, v - h), (u + w * 0.15, v - h - hr), (u - w * 0.15, v - h - hr)]
    P.polygon(techo, fill=_tono(color, 1.08))
    P.polygon([(u - 0.5 * esc_px, v), (u + 0.5 * esc_px, v), (u + 0.45 * esc_px, v - 1.5 * esc_px), (u - 0.45 * esc_px, v - 1.5 * esc_px)], fill=(40, 34, 36))


def banderas(P, pts_uv, ancho_px, rng):
    """Banderas de oración en catenaria entre dos puntos de pantalla."""
    (u0, v0), (u1, v1) = pts_uv
    L = math.hypot(u1 - u0, v1 - v0)
    n = max(6, int(L / (ancho_px * 1.25)))
    comba = 0.10 * L
    cuerda = []
    for k in range(41):
        t = k / 40
        cuerda += [u0 + (u1 - u0) * t, v0 + (v1 - v0) * t + comba * 4 * t * (1 - t)]
    P.line(cuerda, fill=(60, 56, 52), width=max(1, ancho_px * 0.06))
    for i in range(n):
        t = (i + 0.5) / n
        x = u0 + (u1 - u0) * t
        y = v0 + (v1 - v0) * t + comba * 4 * t * (1 - t)
        c = BANDERAS[i % 5]
        c = _tono(c, rng.uniform(0.85, 1.05))
        w = ancho_px * rng.uniform(0.75, 0.95); h = ancho_px * rng.uniform(0.85, 1.1)
        sway = rng.uniform(-0.25, 0.25) * w
        P.polygon([(x - w / 2, y), (x + w / 2, y), (x + w / 2 + sway, y + h), (x - w / 2 + sway, y + h)], fill=c)


def escalador(P, u, v, esc_px, color, lado, rng, inclinacion=0.25, piolet=True, mochila=(70, 64, 60)):
    """Escalador: piernas, torso inclinado, mochila, casco y piolet (siluetas planas de 2–3 tonos)."""
    h = 1.75 * esc_px
    s = lado
    luz = _tono(color, 1.1); somb = _tono(color, 0.62)
    cadera = (u, v - 0.5 * h)
    # piernas
    P.line([u - 0.10 * h, v, cadera[0], cadera[1]], fill=(46, 44, 52), width=0.11 * h)
    P.line([u + 0.12 * h, v - 0.02 * h, cadera[0] + 0.02 * h, cadera[1]], fill=(60, 58, 66), width=0.11 * h)
    # torso inclinado
    hombro = (cadera[0] + inclinacion * 0.32 * h, cadera[1] - 0.32 * h)
    P.line([cadera[0], cadera[1], hombro[0], hombro[1]], fill=color, width=0.20 * h)
    P.line([cadera[0] + s * 0.03 * h, cadera[1], hombro[0] + s * 0.03 * h, hombro[1]], fill=luz, width=0.07 * h)
    # mochila (detrás)
    mx = (cadera[0] + hombro[0]) / 2 - 0.10 * h; my = (cadera[1] + hombro[1]) / 2 - 0.02 * h
    P.polygon([(mx - 0.08 * h, my - 0.14 * h), (mx + 0.04 * h, my - 0.16 * h), (mx + 0.05 * h, my + 0.12 * h),
               (mx - 0.08 * h, my + 0.12 * h)], fill=mochila)
    # brazo y piolet
    mano = (hombro[0] + 0.16 * h, hombro[1] + 0.20 * h)
    P.line([hombro[0], hombro[1], mano[0], mano[1]], fill=somb, width=0.07 * h)
    if piolet:
        P.line([mano[0], mano[1] - 0.04 * h, mano[0] + 0.05 * h, mano[1] + 0.30 * h], fill=(50, 50, 56), width=0.025 * h)
    # casco
    r = 0.075 * h
    P.ellipse([hombro[0] + 0.02 * h - r, hombro[1] - 0.12 * h - r, hombro[0] + 0.02 * h + r, hombro[1] - 0.12 * h + r],
              fill=(230, 222, 200))


def porteador(P, u, v, esc_px, color, lado, rng, inclinacion=0.42, carga='bidon'):
    """Porteador balti (añadido para la lámina «La caravana»): gorro de lana, tronco inclinado bajo la carga,
    bastón y, a la espalda, un bidón azul o un fardo blanco atado con cuerda."""
    h = 1.7 * esc_px
    f = 1.0 if inclinacion >= 0 else -1.0       # hacia dónde camina
    s = lado                                    # lado iluminado
    luz = _tono(color, 1.12); somb = _tono(color, 0.6)
    cadera = (u, v - 0.5 * h)
    P.line([u - 0.11 * h * f, v, cadera[0], cadera[1]], fill=_tono(color, 0.72), width=0.13 * h)
    P.line([u + 0.10 * h * f, v - 0.02 * h, cadera[0] + 0.02 * h * f, cadera[1]], fill=_tono(color, 0.84), width=0.13 * h)
    hombro = (cadera[0] + f * abs(inclinacion) * 0.34 * h, cadera[1] - 0.30 * h)
    P.line([cadera[0], cadera[1], hombro[0], hombro[1]], fill=color, width=0.21 * h)
    P.line([cadera[0] + s * 0.03 * h, cadera[1], hombro[0] + s * 0.03 * h, hombro[1]], fill=luz, width=0.07 * h)
    bx = (cadera[0] + hombro[0]) / 2 - f * 0.19 * h
    by = hombro[1] - 0.03 * h
    if carga == 'bidon':
        w, hh = 0.30 * h, 0.42 * h
        P.polygon([(bx - w / 2, by - hh / 2), (bx + w / 2, by - hh / 2), (bx + w / 2, by + hh / 2), (bx - w / 2, by + hh / 2)],
                  fill=(38, 69, 176))
        P.ellipse([bx - w / 2, by - hh / 2 - 0.045 * h, bx + w / 2, by - hh / 2 + 0.045 * h], fill=(58, 94, 204))
        for k in (-0.2, 0.2):
            P.line([bx - w / 2, by + hh * k, bx + w / 2, by + hh * k], fill=(24, 44, 122), width=0.026 * h)
        P.line([bx + s * w * 0.3, by - hh / 2, bx + s * w * 0.3, by + hh / 2], fill=(76, 110, 218), width=0.045 * h)
    else:
        w, hh = 0.36 * h, 0.36 * h
        P.polygon([(bx - w / 2, by - hh / 2 + 0.03 * h), (bx - w / 2 + 0.04 * h, by - hh / 2), (bx + w / 2 - 0.04 * h, by - hh / 2),
                   (bx + w / 2, by - hh / 2 + 0.03 * h), (bx + w / 2, by + hh / 2 - 0.03 * h), (bx + w / 2 - 0.04 * h, by + hh / 2),
                   (bx - w / 2 + 0.04 * h, by + hh / 2), (bx - w / 2, by + hh / 2 - 0.03 * h)], fill=(226, 228, 232))
        P.line([bx - w / 2, by - hh * 0.3, bx + w / 2, by - hh * 0.3], fill=(46, 76, 184), width=0.03 * h)
        P.line([bx - w / 2, by + hh * 0.12, bx + w / 2, by + hh * 0.12], fill=(170, 160, 140), width=0.026 * h)
        P.line([bx, by - hh / 2, bx, by + hh / 2], fill=(170, 160, 140), width=0.026 * h)
        P.line([bx + s * w * 0.32, by - hh / 2, bx + s * w * 0.32, by + hh / 2], fill=(246, 246, 248), width=0.04 * h)
    P.line([bx + f * w / 2, by - hh * 0.32, hombro[0], hombro[1]], fill=(86, 72, 58), width=0.032 * h)
    mano = (hombro[0] + f * 0.13 * h, hombro[1] + 0.25 * h)
    P.line([hombro[0], hombro[1], mano[0], mano[1]], fill=somb, width=0.07 * h)
    P.line([mano[0] + f * 0.01 * h, mano[1] - 0.10 * h, mano[0] + f * 0.11 * h, v + 0.01 * h], fill=(96, 80, 62), width=0.024 * h)
    r = 0.07 * h
    hx, hy = hombro[0] + f * 0.06 * h, hombro[1] - 0.105 * h
    P.ellipse([hx - r, hy - r, hx + r, hy + r], fill=(142, 106, 82))
    P.ellipse([hx - r * 1.12, hy - r * 1.3, hx + r * 1.12, hy - r * 0.05], fill=(204, 194, 174))


def yak(P, u, v, esc_px, lado, rng, f=1.0, carga=None, color=(46, 38, 36), cabeza_blanca=False):
    """Yak (añadido para el Shishapangma: las caravanas suben las cargas del campo base chino al avanzado).
    Perfil de lado: giba en la cruz, cabeza baja con cuernos en lira, falda de pelo largo hasta las
    corvas, cola de penacho y, si lleva carga, manta roja con dos bidones o fardos a los costados.
    `esc_px` = píxeles por metro; f = +1 mira a la derecha."""
    L = 2.5 * esc_px * rng.uniform(0.94, 1.06)
    Hs = 1.45 * esc_px * rng.uniform(0.94, 1.06)

    def q(x, y):
        return (u + f * x * L, v - y * Hs)
    oscuro = _tono(color, 0.72); claro = _tono(color, 1.55); pelo = _tono(color, 0.86)
    # patas del lado lejano (más oscuras)
    for x0 in (-0.30, 0.25):
        P.line([*q(x0, 0.42), *q(x0 + 0.015, 0.0)], fill=_tono(color, 0.55), width=0.085 * L)
    # cola
    P.line([*q(-0.46, 0.80), *q(-0.53, 0.44)], fill=oscuro, width=0.035 * L)
    cx, cy = q(-0.535, 0.36)
    P.ellipse([cx - 0.045 * L, cy - 0.11 * Hs, cx + 0.045 * L, cy + 0.10 * Hs], fill=oscuro)
    # cuerpo con giba
    cuerpo = [q(-0.48, 0.46), q(-0.49, 0.74), q(-0.40, 0.86), q(-0.10, 0.91), q(0.12, 1.02), q(0.22, 1.06),
              q(0.33, 0.98), q(0.41, 0.80), q(0.42, 0.58), q(0.30, 0.40), q(-0.10, 0.38), q(-0.40, 0.40)]
    P.polygon(cuerpo, fill=color)
    # falda de pelo largo: borde inferior dentado
    falda = [q(-0.46, 0.50)]
    n = 11
    for k in range(n + 1):
        x = -0.46 + 0.86 * k / n
        y = (0.27 if k % 2 == 0 else 0.20) + rng.uniform(-0.03, 0.03)
        falda.append(q(x, y))
    falda += [q(0.40, 0.55), q(0.0, 0.46)]
    P.polygon(falda, fill=pelo)
    # patas del lado cercano
    for x0 in (-0.36, 0.31):
        P.line([*q(x0, 0.30), *q(x0 - 0.01, 0.0)], fill=oscuro, width=0.095 * L)
        P.line([*q(x0 - 0.03, 0.02), *q(x0 + 0.03, 0.02)], fill=(30, 26, 26), width=0.05 * L)
    # luz en el lomo (del lado del sol)
    if lado * f > 0:
        P.polygon([q(-0.42, 0.84), q(-0.10, 0.90), q(0.12, 1.01), q(0.22, 1.05), q(0.30, 0.99), q(0.20, 0.97),
                   q(0.10, 0.95), q(-0.12, 0.85), q(-0.40, 0.80)], fill=claro)
    else:
        P.polygon([q(-0.49, 0.72), q(-0.46, 0.80), q(-0.40, 0.84), q(-0.44, 0.70), q(-0.45, 0.55)], fill=claro)
    # carga: manta y dos bultos
    if carga:
        P.polygon([q(-0.26, 0.93), q(0.16, 1.02), q(0.18, 0.62), q(-0.24, 0.58)], fill=(168, 44, 40))
        P.line([*q(-0.25, 0.60), *q(0.17, 0.64)], fill=(226, 180, 60), width=0.025 * L)
        if carga == 'bidon':
            for x0, c in ((-0.17, (38, 69, 176)), (0.07, (214, 104, 38))):
                a, b = q(x0, 1.08), q(x0 + 0.14, 0.76)
                P.polygon([(a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1])], fill=c)
                P.line([a[0], (a[1] + b[1]) / 2, b[0], (a[1] + b[1]) / 2], fill=_tono(c, 0.6), width=0.02 * L)
        else:
            a, b = q(-0.22, 1.10), q(0.14, 0.84)
            P.polygon([(a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1])], fill=(222, 214, 196))
            P.line([(a[0] + b[0]) / 2, a[1], (a[0] + b[0]) / 2, b[1]], fill=(120, 100, 80), width=0.02 * L)
    # cabeza baja, morro y cuernos en lira
    P.polygon([q(0.36, 0.88), q(0.47, 0.82), q(0.55, 0.68), q(0.575, 0.52), q(0.52, 0.45), q(0.43, 0.50),
               q(0.37, 0.64)], fill=(232, 228, 220) if cabeza_blanca else _tono(color, 0.9))
    (ma, na), (mb, nb) = q(0.50, 0.56), q(0.585, 0.44)
    P.ellipse([min(ma, mb), min(na, nb), max(ma, mb), max(na, nb)], fill=(60, 50, 48))
    for (x0, y0, x1, y1, x2, y2), c in (((0.46, 0.82, 0.54, 0.90, 0.51, 1.00), (200, 192, 172)),
                                        ((0.41, 0.84, 0.36, 0.92, 0.41, 1.01), (170, 162, 146))):
        P.line([*q(x0, y0), *q(x1, y1), *q(x2, y2)], fill=c, width=0.03 * L)
    # borla roja en la oreja
    ox, oy = q(0.44, 0.78)
    P.ellipse([ox - 0.03 * L, oy - 0.03 * L, ox + 0.03 * L, oy + 0.03 * L], fill=(206, 44, 46))


def piedra(P, u, v, r, lado, rng, base=(58, 56, 62), clara=(150, 138, 124)):
    n = rng.integers(6, 10)
    ang = np.sort(rng.uniform(0, 2 * np.pi, n))
    rad = r * rng.uniform(0.65, 1.0, n)
    pts = [(u + rad[i] * math.cos(ang[i]) * 1.25, v + rad[i] * math.sin(ang[i]) * 0.72 - 0.3 * r) for i in range(n)]
    P.polygon(pts, fill=_tono(base, rng.uniform(0.85, 1.15)))
    # cara clara desplazada hacia el sol y arriba
    k = 0.62
    pts2 = [(u + lado * 0.16 * r + rad[i] * k * math.cos(ang[i]) * 1.2, v - 0.42 * r + rad[i] * k * math.sin(ang[i]) * 0.6)
            for i in range(n)]
    P.polygon(pts2, fill=_tono(clara, rng.uniform(0.85, 1.1)))


def cresta_np(lienzo, mascara, puntos, rng, U, luz=(250, 246, 236), sombra=(138, 158, 204), sol_izq=True,
              textura=None):
    """Cresta de nieve (o morrena) en primer plano, donde se apoya la cámara: borde superior irregular
    con cornisa, degradado de luz a sombra hacia abajo y ondas de viento (o manchas de piedra).  Se pinta
    en el lienzo con NumPy solo sobre la franja de filas que ocupa y se registra en la máscara."""
    from scipy import ndimage as ndi
    W2, H2 = lienzo.size
    us = np.array([p[0] for p in puntos]) * W2
    vs = np.array([p[1] for p in puntos]) * H2
    xx = np.arange(W2, dtype=np.float32)
    borde = np.interp(xx, us, vs).astype(np.float32)
    # (Cho Oyu) las ventanas del ruido del borde se miden en unidades de lámina, no en píxeles: en las láminas
    # anteriores, a 5120 px el ruido salía cuatro veces más fino que en las pruebas y el borde de la nieve
    # parecía un seto de púas.  Borde de cornisa: ondulación suave y algún escalón de sastrugi
    k_px = max(1.0, W2 / 2560.0)
    n1 = int(61 * k_px) | 1; n2 = int(41 * k_px) | 1; pad = n1 + 10
    ruido = np.convolve(rng.normal(0, 1, W2 + 2 * pad), np.ones(n1) / n1, mode='same')[pad:pad + W2]
    ruido = ruido * np.sqrt(n1 / 61.0)                 # la misma amplitud que a 2560 px
    ruido2 = np.convolve(rng.normal(0, 1, W2 + 2 * pad), np.ones(n2) / n2, mode='same')[pad:pad + W2]
    ruido2 = ruido2 / (ruido2.std() + 1e-6)
    borde = (borde + ruido * 0.030 * H2 + ruido2 * 0.0016 * H2).astype(np.float32)
    y0 = int(max(0, np.floor(borde.min()) - 2))
    if y0 >= H2:
        return borde
    hb = H2 - y0
    Y = (np.arange(y0, H2, dtype=np.float32))[:, None]
    prof = Y - borde[None, :]
    dentro = prof > 0
    L = np.array(luz, np.float32); S_ = np.array(sombra, np.float32)
    k = np.clip(prof / np.float32(0.16 * H2), 0, 1) ** np.float32(0.8)
    i_cima = float(np.argmin(borde))
    t = np.clip((xx - (i_cima - 0.04 * W2)) / (0.16 * W2), 0, 1).astype(np.float32)
    t = t * t * (3 - 2 * t)
    lado = t if sol_izq else 1 - t
    k = np.clip(k * 0.6 + lado[None, :] * 0.38 * np.clip(prof / np.float32(0.03 * H2), 0, 1), 0, 1)
    col = L[None, None, :] * (1 - k[..., None]) + S_[None, None, :] * k[..., None]
    del k
    if textura == 'morrena':
        acc = np.zeros((hb, W2), np.float32)
        for esc, w in ((0.045, 0.55), (0.016, 0.3), (0.006, 0.15)):
            cel = max(3.0, esc * H2 * 3)
            g = rng.random((max(4, int(hb / cel) + 2), max(4, int(W2 / cel) + 2))).astype(np.float32)
            z = ndi.zoom(g, (hb / (g.shape[0] - 1), W2 / (g.shape[1] - 1)), order=1)[:hb, :W2]
            acc[:z.shape[0], :z.shape[1]] += w * np.clip(z, 0, 1)
        manch = np.clip((acc - 0.5) * 2.6, -1, 1)
        hielo = np.clip((acc - 0.62) * 6, 0, 1)[..., None] * np.float32(0.6)
        col *= (1 + 0.28 * manch[..., None])
        col = col * (1 - hielo) + np.array([196, 206, 216], np.float32) * hielo
        del acc, manch, hielo
    else:
        fase = np.cumsum(rng.normal(0, 0.3, W2)).astype(np.float32) * np.float32(0.5)
        ondas = np.sin((Y * 0.9 + fase[None, :]) / np.float32(0.004 * H2)).astype(np.float32)
        col *= (1 + 0.035 * ondas[..., None] * (prof[..., None] > 0.01 * H2))
        del ondas
        # (Cho Oyu) ventisqueros: lomas suaves de nieve venteada que modelan la luz de la franja
        cel = max(4.0, 0.05 * H2)
        g = rng.random((max(4, int(hb / cel) + 3), max(4, int(W2 / (cel * 2.5)) + 3))).astype(np.float32)
        lomas = ndi.zoom(g, (hb / (g.shape[0] - 2), W2 / (g.shape[1] - 2)), order=3)[:hb, :W2]
        lomas = np.pad(lomas, ((0, max(0, hb - lomas.shape[0])), (0, max(0, W2 - lomas.shape[1]))), mode='edge')
        gl = np.gradient(lomas, axis=1) * (cel * 2.5) * (1 if sol_izq else -1)
        col *= (1 - 0.10 * np.clip(gl, -1, 1)[..., None] * np.clip(prof / np.float32(0.02 * H2), 0, 1)[..., None])
        del g, lomas, gl
    bajo = np.exp(-((prof - np.float32(0.008 * H2)) / np.float32(0.004 * H2)) ** 2).astype(np.float32) * np.float32(0.22)
    col = col * (1 - bajo[..., None]) + S_ * bajo[..., None]
    del bajo
    banda = np.asarray(lienzo.crop((0, y0, W2, H2))).astype(np.float32)
    banda = np.where(dentro[..., None], col, banda)
    lienzo.paste(Image.fromarray(np.clip(banda, 0, 255).astype(np.uint8)), (0, y0))
    if mascara is not None:
        m = Image.fromarray((dentro * 255).astype(np.uint8))
        mascara.paste(255, (0, y0), m)
    return borde



# --- utilería añadida para el Cho Oyu: la gente de Tingri y del Nangpa La -------------------------------

def chorten(P, u, v, esc_px, lado, rng, alto_m=6.0, cal=(238, 232, 216)):
    """Chorten (estupa tibetana) encalado: zócalo de tres gradas, cuerpo en jarrón con su hornacina, harmika,
    aguja de trece anillos ocre y, en lo alto, la luna creciente y el disco del sol.  Mitad en sombra."""
    h = alto_m * esc_px
    somb = _tono(cal, 0.58); somb = (int(somb[0] * 0.92), int(somb[1] * 0.95), int(min(255, somb[2] * 1.12)))
    ocre = (176, 120, 62); oro = (214, 170, 72)

    def caja(y0, y1, w0, w1, c_luz, c_somb):
        # trapecio de y0 (abajo) a y1 (arriba), anchos w0 abajo y w1 arriba, partido en luz y sombra
        a = [(u - w0 / 2, v - y0 * h), (u + w0 / 2, v - y0 * h), (u + w1 / 2, v - y1 * h), (u - w1 / 2, v - y1 * h)]
        P.polygon(a, fill=c_somb)
        if lado > 0:
            P.polygon([(u, v - y0 * h), (u + w0 / 2, v - y0 * h), (u + w1 / 2, v - y1 * h), (u, v - y1 * h)], fill=c_luz)
        else:
            P.polygon([(u - w0 / 2, v - y0 * h), (u, v - y0 * h), (u, v - y1 * h), (u - w1 / 2, v - y1 * h)], fill=c_luz)
    W_ = 0.78 * h
    caja(0.00, 0.10, W_, W_, cal, somb)
    caja(0.10, 0.17, W_ * 0.86, W_ * 0.86, cal, somb)
    caja(0.17, 0.23, W_ * 0.74, W_ * 0.74, cal, somb)
    P.line([u - W_ * 0.37, v - 0.20 * h, u + W_ * 0.37, v - 0.20 * h], fill=_tono(ocre, 0.9), width=0.012 * h)
    caja(0.23, 0.27, W_ * 0.56, W_ * 0.50, cal, somb)
    # jarrón (bumpa): ancho en los hombros
    caja(0.27, 0.43, W_ * 0.50, W_ * 0.60, cal, somb)
    P.chord([u - W_ * 0.30, v - 0.52 * h, u + W_ * 0.30, v - 0.36 * h], 180, 360, fill=somb)
    if lado > 0:
        P.pieslice([u - W_ * 0.30, v - 0.52 * h, u + W_ * 0.30, v - 0.36 * h], 270, 360, fill=cal)
    else:
        P.pieslice([u - W_ * 0.30, v - 0.52 * h, u + W_ * 0.30, v - 0.36 * h], 180, 270, fill=cal)
    # hornacina
    P.chord([u - W_ * 0.07, v - 0.40 * h, u + W_ * 0.07, v - 0.30 * h], 180, 360, fill=(70, 52, 50))
    P.polygon([(u - W_ * 0.07, v - 0.35 * h), (u + W_ * 0.07, v - 0.35 * h), (u + W_ * 0.07, v - 0.30 * h),
               (u - W_ * 0.07, v - 0.30 * h)], fill=(70, 52, 50))
    # harmika
    caja(0.51, 0.56, W_ * 0.22, W_ * 0.22, cal, somb)
    P.line([u - W_ * 0.11, v - 0.55 * h, u + W_ * 0.11, v - 0.55 * h], fill=(150, 46, 40), width=0.012 * h)
    # aguja de trece anillos
    for k in range(13):
        y0 = 0.56 + k * 0.022; w = W_ * (0.16 - 0.007 * k)
        P.polygon([(u - w / 2, v - y0 * h), (u + w / 2, v - y0 * h), (u + w * 0.44, v - (y0 + 0.02) * h),
                   (u - w * 0.44, v - (y0 + 0.02) * h)], fill=_tono(ocre, 0.86 + 0.18 * (k % 2)))
    # parasol, luna y sol
    P.chord([u - W_ * 0.10, v - 0.89 * h, u + W_ * 0.10, v - 0.83 * h], 180, 360, fill=_tono(oro, 0.9))
    r = 0.035 * h
    P.ellipse([u - r, v - 0.93 * h - r, u + r, v - 0.93 * h + r], fill=oro)
    P.ellipse([u - r * 0.8, v - 0.93 * h - r * 1.25, u + r * 0.8, v - 0.93 * h + r * 0.2], fill=_tono(oro, 0.5))
    r2 = 0.022 * h
    P.ellipse([u - r2, v - 0.985 * h - r2, u + r2, v - 0.985 * h + r2], fill=(232, 196, 96))


def ruina(P, u, v, esc_px, lado, rng, largo_m=60.0, alto_m=7.0, tierra=(176, 136, 98)):
    """Ruina de un dzong de tapial en lo alto de un cerro (la fortaleza de Tingri): tramos de muralla de
    alturas desiguales con la cresta desmoronada, torreones, saeteras y grietas.  `u, v` es el pie del
    centro; los tramos se reparten a lo ancho de `largo_m`."""
    L = largo_m * esc_px; h = alto_m * esc_px
    somb = (int(tierra[0] * 0.52), int(tierra[1] * 0.50), int(tierra[2] * 0.62))
    medio = _tono(tierra, 0.78)
    x = u - L / 2
    while x < u + L / 2:
        w = L * rng.uniform(0.06, 0.16)
        torre = rng.random() < 0.28
        hh = h * (rng.uniform(1.15, 1.6) if torre else rng.uniform(0.35, 1.0))
        base_v = v + rng.uniform(-0.04, 0.04) * h
        n = max(5, int(w / (0.04 * L)) + 5)
        top = []
        # cresta desmoronada: pendiente general (el tapial se cae hacia un lado) y mordiscos irregulares
        caida = rng.uniform(-0.45, 0.45) if not torre else rng.uniform(-0.12, 0.12)
        for k in range(n + 1):
            t = k / n
            base = 1 - caida * (t - 0.5) * 2 if caida > 0 else 1 + caida * (t - 0.5) * 2
            mord = rng.random() ** 3 * (0.45 if not torre else 0.12)
            dy = hh * np.clip(base * (1 - mord), 0.15, 1.2)
            top.append((x + w * t, base_v - dy))
        poly = [(x, base_v)] + top + [(x + w, base_v)]
        P.polygon(poly, fill=medio)
        # cara en sombra o en luz (el tapial tiene ligera inclinación: talud)
        if lado > 0:
            P.polygon([(x + w * 0.55, base_v)] + [p for p in top if p[0] >= x + w * 0.55] + [(x + w, base_v)], fill=tierra)
        else:
            P.polygon([(x, base_v)] + [p for p in top if p[0] <= x + w * 0.45] + [(x + w * 0.45, base_v)], fill=somb)
        # hiladas del tapial (bandas horizontales) y saeteras
        for k in range(1, int(hh / (0.18 * h)) + 1):
            yy = base_v - k * 0.18 * h
            P.line([x + w * 0.02, yy, x + w * 0.98, yy], fill=_tono(medio, 0.86), width=max(1, 0.012 * h))
        if torre or rng.random() < 0.4:
            for _ in range(rng.integers(1, 3)):
                sx = x + w * rng.uniform(0.25, 0.75); sy = base_v - hh * rng.uniform(0.45, 0.75)
                P.polygon([(sx - 0.02 * h, sy), (sx + 0.02 * h, sy), (sx + 0.02 * h, sy - 0.14 * h), (sx - 0.02 * h, sy - 0.14 * h)],
                          fill=(46, 34, 34))
        x += w * rng.uniform(0.92, 1.25)


def comerciante(P, u, v, esc_px, lado, rng, f=1.0, chuba=(120, 46, 40), con_baston=True, borlas=True):
    """Comerciante tibetano caminando junto a su caravana: chuba larga cruzada con faja, botas de fieltro,
    el pelo recogido con borlas rojas (a la manera de los de Kham) y bastón.  f = +1 camina a la derecha."""
    h = 1.72 * esc_px
    luz = _tono(chuba, 1.18); somb = _tono(chuba, 0.62)
    cadera = (u, v - 0.48 * h)
    # botas y piernas (asoman bajo la chuba)
    P.line([u - 0.10 * h * f, v, u - 0.03 * h * f, v - 0.22 * h], fill=(60, 44, 40), width=0.09 * h)
    P.line([u + 0.11 * h * f, v - 0.01 * h, u + 0.04 * h * f, v - 0.22 * h], fill=(88, 64, 54), width=0.09 * h)
    P.line([u - 0.12 * h * f, v, u - 0.04 * h * f, v - 0.02 * h], fill=(150, 40, 40), width=0.05 * h)
    P.line([u + 0.09 * h * f, v - 0.01 * h, u + 0.15 * h * f, v - 0.01 * h], fill=(150, 40, 40), width=0.05 * h)
    # chuba: falda acampanada hasta media pierna y tronco
    hombro = (u + 0.05 * h * f, v - 0.80 * h)
    P.polygon([(u - 0.17 * h, v - 0.18 * h), (u + 0.18 * h, v - 0.18 * h), (u + 0.13 * h, cadera[1]),
               (hombro[0] + 0.11 * h, hombro[1] + 0.02 * h), (hombro[0] - 0.11 * h, hombro[1] + 0.02 * h),
               (u - 0.13 * h, cadera[1])], fill=chuba)
    if lado > 0:
        P.polygon([(u + 0.04 * h, v - 0.18 * h), (u + 0.18 * h, v - 0.18 * h), (u + 0.13 * h, cadera[1]),
                   (hombro[0] + 0.11 * h, hombro[1] + 0.02 * h), (hombro[0] + 0.02 * h, hombro[1] + 0.03 * h)], fill=luz)
    else:
        P.polygon([(u - 0.17 * h, v - 0.18 * h), (u - 0.04 * h, v - 0.18 * h), (hombro[0] - 0.02 * h, hombro[1] + 0.03 * h),
                   (hombro[0] - 0.11 * h, hombro[1] + 0.02 * h), (u - 0.13 * h, cadera[1])], fill=luz)
    # ribete de piel en el bajo y faja
    P.line([u - 0.17 * h, v - 0.185 * h, u + 0.18 * h, v - 0.185 * h], fill=(214, 200, 176), width=0.03 * h)
    P.line([u - 0.13 * h, cadera[1] - 0.02 * h, u + 0.13 * h, cadera[1] - 0.02 * h], fill=(204, 150, 52), width=0.045 * h)
    # brazo con la manga larga y bastón
    mano = (hombro[0] + 0.17 * h * f, hombro[1] + 0.30 * h)
    P.line([hombro[0] + 0.04 * h * f, hombro[1] + 0.03 * h, mano[0], mano[1]], fill=somb, width=0.085 * h)
    if con_baston:
        P.line([mano[0] + 0.01 * h * f, mano[1] - 0.12 * h, mano[0] + 0.10 * h * f, v + 0.01 * h], fill=(104, 84, 62), width=0.022 * h)
    # cabeza, pelo recogido y borlas rojas
    r = 0.068 * h
    hx, hy = hombro[0] + 0.02 * h * f, hombro[1] - 0.10 * h
    P.ellipse([hx - r, hy - r, hx + r, hy + r], fill=(132, 92, 68))
    P.chord([hx - r * 1.05, hy - r * 1.15, hx + r * 1.05, hy + r * 0.5], 180, 360, fill=(30, 26, 28))
    if borlas:
        P.ellipse([hx - r * 1.25, hy - r * 1.35, hx + r * 1.25, hy - r * 0.55], fill=(186, 36, 40))
        P.ellipse([hx - r * 0.5, hy - r * 1.55, hx + r * 0.5, hy - r * 0.95], fill=(214, 60, 52))


def lhatse(P, u, v, esc_px, lado, rng, alto_m=1.6, mastil_m=4.0):
    """Lhatse: montón de piedras de un collado, con un mástil del que cuelgan banderas (el collado del
    Nangpa La lo tiene, como todos los pasos tibetanos).  Devuelve la punta del mástil (para tender banderas)."""
    h = alto_m * esc_px
    k = 0
    for fila, n in enumerate((5, 4, 3, 2, 1)):
        for i in range(n):
            x = u + (i - (n - 1) / 2) * h * 0.42 + rng.uniform(-0.06, 0.06) * h
            y = v - fila * h * 0.2 - 0.05 * h
            piedra(P, x, y, h * rng.uniform(0.18, 0.26), lado, rng, base=(70, 66, 72), clara=(176, 166, 152))
            k += 1
    # una piedra blanca de cuarzo arriba
    P.ellipse([u - 0.1 * h, v - 1.10 * h, u + 0.1 * h, v - 0.96 * h], fill=(238, 236, 228))
    top = (u, v - mastil_m * esc_px)
    P.line([u, v - 0.9 * h, top[0], top[1]], fill=(88, 72, 58), width=max(1, 0.05 * esc_px))
    # penacho de banderas atadas al mástil
    for j in range(7):
        c = BANDERAS[j % 5]
        yy = top[1] + j * 0.06 * mastil_m * esc_px
        P.polygon([(u, yy), (u + 0.32 * esc_px * (1 if j % 2 else -1), yy + 0.05 * esc_px),
                   (u, yy + 0.2 * esc_px)], fill=c)
    return top


def lhapso(P, u, v, esc_px, lado, rng, alto_m=1.3, mastil_m=6.0, humo=True):
    """Altar de la puja del campo base (lhapso): pila de piedras encalada con escalones, un mástil con
    penacho y, de su punta, las cuerdas de banderas que bajan en abanico; humo de enebro.  Devuelve la
    punta del mástil."""
    h = alto_m * esc_px
    cal = (232, 228, 216); somb = (138, 140, 162)
    for k, (w, hh) in enumerate(((1.7, 0.45), (1.3, 0.35), (0.95, 0.3))):
        y0 = v - sum(x[1] for x in ((1.7, 0.45), (1.3, 0.35), (0.95, 0.3))[:k]) * h
        a = [(u - w * h / 2, y0), (u + w * h / 2, y0), (u + w * h / 2 * 0.94, y0 - hh * h), (u - w * h / 2 * 0.94, y0 - hh * h)]
        P.polygon(a, fill=somb)
        if lado > 0:
            P.polygon([(u, y0), (u + w * h / 2, y0), (u + w * h / 2 * 0.94, y0 - hh * h), (u, y0 - hh * h)], fill=cal)
        else:
            P.polygon([(u - w * h / 2, y0), (u, y0), (u, y0 - hh * h), (u - w * h / 2 * 0.94, y0 - hh * h)], fill=cal)
    # piedras y ofrendas encima
    P.ellipse([u - 0.25 * h, v - 1.3 * h, u + 0.05 * h, v - 1.12 * h], fill=(200, 60, 50))
    P.ellipse([u + 0.05 * h, v - 1.27 * h, u + 0.3 * h, v - 1.1 * h], fill=(236, 190, 70))
    top = (u, v - mastil_m * esc_px)
    P.line([u, v - 1.1 * h, top[0], top[1]], fill=(80, 64, 52), width=max(1, 0.06 * esc_px))
    for j in range(9):
        c = BANDERAS[j % 5]
        yy = top[1] + j * 0.045 * mastil_m * esc_px
        P.polygon([(u, yy), (u + 0.35 * esc_px * (1 if j % 2 else -1), yy + 0.06 * esc_px), (u, yy + 0.22 * esc_px)], fill=c)
    if humo:
        # humo de enebro: cinta gris que sube y se deshace con el viento
        x, y = u + 0.2 * h, v - 1.2 * h
        for k in range(26):
            r = (0.10 + 0.05 * k) * h
            x += 0.12 * h * (1 + 0.05 * k); y -= 0.20 * h
            a = max(0, 70 - 3 * k)
            P.da.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=(214, 214, 222, a))
    return top

def _xy_de_uv(ob, info, cam):
    """Si el objeto trae uv (fracciones del cuadro), devuelve el punto del relieve visible en ese píxel."""
    if 'uv' not in ob:
        return ob['xy']
    H, W = info['prof'].shape
    u = int(np.clip(ob['uv'][0] * W, 0, W - 1)); v = int(np.clip(ob['uv'][1] * H, 0, H - 1))
    if not np.isfinite(info['prof'][v, u]):
        return None
    return float(info['px'][v, u]), float(info['py'][v, u])


def _proy(cam, x, y, z):
    u, v, d = cam.proyectar(np.array([x]), np.array([y]), np.array([z]))
    return float(u[0]), float(v[0]), float(d[0])


def _gente(P, t, ob, u, v, px_m, lado, rng):
    """Utilería añadida para el Cho Oyu, a `px_m` píxeles por metro.  Si trae `abanico` (lista de puntos uv
    de pantalla a SS×), tiende desde la punta del mástil cuerdas de banderas hasta ellos."""
    if t == 'chorten':
        chorten(P, u, v, px_m, lado, rng, ob.get('alto_m', 6.0))
        return None
    if t == 'ruina':
        ruina(P, u, v, px_m, lado, rng, ob.get('largo_m', 60.0), ob.get('alto_m', 7.0), tuple(ob.get('tierra', (176, 136, 98))))
        return None
    if t == 'comerciante':
        comerciante(P, u, v, px_m, lado, rng, ob.get('mira', 1), tuple(ob.get('chuba', (120, 46, 40))),
                    ob.get('baston', True), ob.get('borlas', True))
        return None
    if t == 'lhatse':
        return lhatse(P, u, v, px_m, lado, rng, ob.get('alto_m', 1.6), ob.get('mastil_m', 4.0))
    if t == 'lhapso':
        return lhapso(P, u, v, px_m, lado, rng, ob.get('alto_m', 1.3), ob.get('mastil_m', 6.0), ob.get('humo', True))


ALTO_REF = {'chorten': 6.0, 'ruina': 7.0, 'comerciante': 1.72, 'lhatse': 4.0, 'lhapso': 6.0}


def dibujar_utileria(lienzo, esc, cam, info, U, SS, rng):
    objs = esc.get('objetos', [])
    if not objs:
        return None
    W2, H2 = lienzo.size
    mascara = Image.new('L', (W2, H2), 0)
    P = Proxy(lienzo, mascara)
    lado = _lado_sol(esc, cam)
    lista = []   # (v_base, función)
    for ob in objs:
        t = ob['tipo']
        if t in ('estrellas', 'frontales', 'luna', 'resplandor', 'luces'):
            continue
        if t == 'cresta':
            lista.append((cam.H * 2, lambda ob=ob: cresta_np(lienzo, mascara, ob['puntos'], rng, U * SS,
                                                             ob.get('luz', (250, 246, 236)), ob.get('sombra', (138, 158, 204)),
                                                             lado < 0, ob.get('textura'))))
            for sub in ob.get('encima', []):
                if sub['tipo'] == 'piedras':
                    # piedras en pantalla dentro de una banda; más grandes cuanto más abajo
                    u0, u1, v0, v1 = sub['caja']
                    for _ in range(sub.get('n', 200)):
                        u = rng.uniform(u0, u1); v = v0 + (v1 - v0) * rng.random() ** 0.8
                        r = (sub['r'][0] + (sub['r'][1] - sub['r'][0]) * ((v - v0) / max(1e-6, v1 - v0)) ** 1.5) * H2
                        r *= rng.uniform(0.5, 1.4)
                        lista.append((cam.H * 2 + 0.5 + v, lambda u=u, v=v, r=r, sub=sub: piedra(
                            P, u * W2, v * H2, r, lado, rng, sub.get('base', (58, 56, 62)), sub.get('clara', (150, 138, 124)))))
                if sub['tipo'] == 'comedor':
                    u, v = sub['uv'][0] * W2, sub['uv'][1] * H2
                    lista.append((cam.H * 2 + 1 + sub['uv'][1], lambda u=u, v=v, sub=sub: comedor(
                        P, u, v, sub['ancho'] * W2 / 4.8, tuple(sub['color']), lado, rng)))
                if sub['tipo'] == 'mastil_banderas':
                    (ua, va, ha), (ub, vb, hb) = sub['de'], sub['a']
                    lista.append((cam.H * 2 + 0.9 + max(va, vb), lambda ua=ua, va=va, ha=ha, ub=ub, vb=vb, hb=hb, sub=sub: (
                        P.line([ua * W2, va * H2, ua * W2, (va - ha) * H2], (70, 60, 54), 0.0025 * H2),
                        P.line([ub * W2, vb * H2, ub * W2, (vb - hb) * H2], (70, 60, 54), 0.0025 * H2),
                        banderas(P, [(ua * W2, (va - ha) * H2), (ub * W2, (vb - hb) * H2)], sub.get('ancho', 0.012) * H2, rng))))
                if sub['tipo'] == 'carpa':
                    u, v = sub['uv'][0] * W2, sub['uv'][1] * H2
                    lista.append((cam.H * 2 + 1 + sub['uv'][1], lambda u=u, v=v, sub=sub: carpa(
                        P, u, v, sub['ancho'] * W2 / 2.3, tuple(sub['color']), lado, rng)))
                if sub['tipo'] == 'yak':
                    u, v = sub['uv'][0] * W2, sub['uv'][1] * H2
                    lista.append((cam.H * 2 + 1 + sub['uv'][1], lambda u=u, v=v, sub=sub: yak(
                        P, u, v, sub['alto'] * H2 / 1.45, lado, rng, sub.get('mira', 1), sub.get('carga'),
                        tuple(sub.get('color', (46, 38, 36))), sub.get('cabeza_blanca', False))))
                if sub['tipo'] in ALTO_REF:
                    u, v = sub['uv'][0] * W2, sub['uv'][1] * H2
                    alto_m = sub.get('alto_m', sub.get('mastil_m', ALTO_REF[sub['tipo']]))
                    px_m = sub['alto'] * H2 / alto_m

                    def _f(u=u, v=v, sub=sub, px_m=px_m):
                        top = _gente(P, sub['tipo'], sub, u, v, px_m, lado, rng)
                        for (au, av) in sub.get('abanico', []):
                            if top is not None:
                                banderas(P, [top, (au * W2, av * H2)], sub.get('ancho_banderas', 0.010) * H2, rng)
                    lista.append((cam.H * 2 + 1 + sub['uv'][1], _f))
                if sub['tipo'] == 'escalador':
                    u, v = sub['uv'][0] * W2, sub['uv'][1] * H2
                    lista.append((cam.H * 2 + 1, lambda u=u, v=v, sub=sub: escalador(
                        P, u, v, sub['alto'] * H2 / 1.75, sub['color'], lado * sub.get('mira', 1), rng,
                        sub.get('inclinacion', 0.0), sub.get('piolet', True))))
                elif sub['tipo'] == 'banderas':
                    (ua, va), (ub, vb) = sub['de'], sub['a']
                    lista.append((cam.H * 2 + 2, lambda ua=ua, va=va, ub=ub, vb=vb, sub=sub: banderas(
                        P, [(ua * W2, va * H2), (ub * W2, vb * H2)], sub.get('ancho', 0.018) * H2, rng)))
            continue
        if t == 'piedras':
            # piedras esparcidas sobre el terreno cercano, en el sector visible
            n = ob.get('n', 200)
            for _ in range(n):
                dd = ob['dmin'] * (ob['dmax'] / ob['dmin']) ** rng.random()
                az = cam.rumbo + math.radians(rng.uniform(-1, 1) * ob.get('sector', 40))
                x = cam.x + dd * math.sin(az); y = cam.y + dd * math.cos(az)
                z = suelo(x, y)
                u, v, d = _proy(cam, x, y, z)
                if not (np.isfinite(u) and -50 < u < cam.W + 50 and 0 < v < cam.H + 50):
                    continue
                if not _visible(info, u, v, d, cam):
                    continue
                r = ob.get('r', 0.35) * rng.uniform(0.4, 1.6) ** 1.5 * cam.f / d * SS
                if r < 0.9 * U * SS:
                    continue
                lista.append((v, lambda u=u, v=v, r=r: piedra(P, u * SS, v * SS, r, lado, rng,
                                                               ob.get('base', (58, 56, 62)), ob.get('clara', (150, 138, 124)))))
            continue
        if t in ALTO_REF:
            xy = _xy_de_uv(ob, info, cam)
            if xy is None:
                continue
            x, y = xy
            z = suelo(x, y) + ob.get('dz', 0.0)
            u, v, d = _proy(cam, x, y, z)
            if not (np.isfinite(u) and -200 < u < cam.W + 200):
                continue
            if ob.get('oclusion', True) and not _visible(info, u, v, d, cam, 0.06):
                continue
            px_m = cam.f / d * SS * ob.get('escala', 1.0)

            def _g(u=u, v=v, ob=ob, px_m=px_m):
                top = _gente(P, ob['tipo'], ob, u * SS, v * SS, px_m, lado, rng)
                for (au, av) in ob.get('abanico', []):
                    if top is not None:
                        banderas(P, [top, (au * W2, av * H2)], ob.get('ancho_banderas', 0.010) * H2, rng)
            lista.append((v, _g))
            continue
        if t in ('carpa', 'comedor', 'escalador', 'porteador', 'yak'):
            xy = _xy_de_uv(ob, info, cam)
            if xy is None:
                continue
            x, y = xy
            z = suelo(x, y) + ob.get('dz', 0.0)
            u, v, d = _proy(cam, x, y, z)
            if not (np.isfinite(u) and -200 < u < cam.W + 200):
                continue
            if ob.get('oclusion', True) and not _visible(info, u, v, d, cam, 0.06):
                continue
            px_m = cam.f / d * SS
            col = tuple(ob.get('color', COLORES_CARPA[rng.integers(len(COLORES_CARPA))]))
            if t == 'carpa':
                lista.append((v, lambda u=u, v=v, px_m=px_m, col=col: carpa(P, u * SS, v * SS, px_m, col, lado, rng)))
            elif t == 'comedor':
                lista.append((v, lambda u=u, v=v, px_m=px_m, col=col: comedor(P, u * SS, v * SS, px_m, col, lado, rng)))
            elif t == 'yak':
                lista.append((v, lambda u=u, v=v, px_m=px_m, ob=ob: yak(
                    P, u * SS, v * SS, px_m, lado, rng, ob.get('mira', 1), ob.get('carga'),
                    tuple(ob.get('color', (46, 38, 36))), ob.get('cabeza_blanca', False))))
            elif t == 'porteador':
                lista.append((v, lambda u=u, v=v, px_m=px_m, col=col, ob=ob: porteador(
                    P, u * SS, v * SS, px_m, col, lado * ob.get('mira', 1), rng, ob.get('inclinacion', 0.42),
                    ob.get('carga', 'bidon'))))
            else:
                lista.append((v, lambda u=u, v=v, px_m=px_m, col=col, ob=ob: escalador(
                    P, u * SS, v * SS, px_m, col, lado * ob.get('mira', 1), rng, ob.get('inclinacion', 0.25),
                    ob.get('piolet', True))))
            continue
        if t == 'banderas':
            (xa, ya, ha), (xb, yb, hb) = ob['de'], ob['a']
            ua, va, da = _proy(cam, xa, ya, suelo(xa, ya) + ha)
            ub, vb, db = _proy(cam, xb, yb, suelo(xb, yb) + hb)
            if not (np.isfinite(ua) and np.isfinite(ub)):
                continue
            ancho = 0.32 * cam.f / ((da + db) / 2) * SS
            # mástiles
            ua0, va0, _ = _proy(cam, xa, ya, suelo(xa, ya)); ub0, vb0, _ = _proy(cam, xb, yb, suelo(xb, yb))
            lista.append((max(va0, vb0), lambda ua=ua, va=va, ub=ub, vb=vb, ancho=ancho, ua0=ua0, va0=va0, ub0=ub0, vb0=vb0: (
                P.line([ua0 * SS, va0 * SS, ua * SS, va * SS], (70, 60, 54), ancho * 0.12),
                P.line([ub0 * SS, vb0 * SS, ub * SS, vb * SS], (70, 60, 54), ancho * 0.12),
                banderas(P, [(ua * SS, va * SS), (ub * SS, vb * SS)], ancho, rng))))
            continue
        if t == 'cuerda':
            pts = []
            ruta = ob['ruta'] if 'ruta' in ob else [(*xy, ob.get('altura', 0.9) + suelo(*xy)) for xy in
                                                     (_xy_de_uv(dict(uv=q), info, cam) for q in ob['uvs']) if xy is not None]
            for (x, y, z) in ruta:
                u, v, d = _proy(cam, x, y, z if z is not None else suelo(x, y) + 0.5)
                if np.isfinite(u):
                    pts += [u * SS, v * SS]
            if len(pts) >= 4:
                lista.append((max(pts[1::2]) / SS, lambda pts=pts: P.line(pts, ob.get('color', (176, 60, 50)), ob.get('ancho', 0.9) * U * SS)))
            continue
    lista.sort(key=lambda e: e[0])
    for _, f in lista:
        f()
    m = np.asarray(mascara) > 127
    return m if m.any() else None


def dibujar_sin_rebrush(lienzo, esc, cam, info, U, SS, rng):
    """Estrellas, luna y frontales: se dibujan después del rebrush (no se emborronan)."""
    objs = esc.get('objetos', [])
    if not objs:
        return
    W2, H2 = lienzo.size
    d = ImageDraw.Draw(lienzo, 'RGBA')
    for ob in objs:
        t = ob['tipo']
        if t == 'cresta':
            for sub in ob.get('encima', []):
                u, v = sub.get('uv', (0, 0))[0] * W2, sub.get('uv', (0, 0))[1] * H2
                if sub['tipo'] == 'resplandor':
                    r = sub.get('r', 0.05) * H2
                    for k in range(12, 0, -1):
                        rr = r * (0.4 + k * 0.18)
                        d.ellipse([u - rr, v - rr * 0.6, u + rr, v + rr * 0.6], fill=(255, 196, 120, 10))
                elif sub['tipo'] == 'frontal':
                    r = sub.get('r', 0.004) * H2
                    for k in range(10, 0, -1):
                        rr = r * (1 + k * 0.9)
                        d.ellipse([u - rr, v - rr, u + rr, v + rr], fill=(255, 236, 190, 12))
                    d.ellipse([u - r, v - r, u + r, v + r], fill=(255, 250, 232, 255))
                    if 'haz' in sub:     # haz de la linterna hacia un punto
                        hu, hv = sub['haz'][0] * W2, sub['haz'][1] * H2
                        ang = math.atan2(hv - v, hu - u); L = math.hypot(hu - u, hv - v)
                        for k in range(6):
                            a0 = ang + (k - 2.5) * 0.035
                            d.polygon([(u, v), (u + L * math.cos(a0 - 0.05), v + L * math.sin(a0 - 0.05)),
                                       (u + L * math.cos(a0 + 0.05), v + L * math.sin(a0 + 0.05))], fill=(255, 240, 200, 9))
            continue
        if t == 'estrellas':
            sky = ~info['terr']
            n = ob.get('n', 1800)
            us = rng.uniform(0, cam.W, n); vs = rng.uniform(0, cam.H, n) ** 1.0
            mag = rng.random(n) ** 3.2
            for u, v, m in zip(us, vs, mag):
                ui, vi = int(u), int(v)
                if not sky[min(vi, cam.H - 1), min(ui, cam.W - 1)]:
                    continue
                if info['prof'][min(vi, cam.H - 1), min(ui, cam.W - 1)] < np.inf:
                    continue
                r = (0.35 + 1.6 * m) * U * SS
                a = int(90 + 165 * m)
                c = (230, 236, 255, a) if rng.random() < 0.8 else (255, 236, 210, a)
                d.ellipse([u * SS - r, v * SS - r, u * SS + r, v * SS + r], fill=c)
                if m > 0.75:
                    rr = r * 4
                    d.line([u * SS - rr, v * SS, u * SS + rr, v * SS], fill=(230, 236, 255, 70), width=max(1, int(r * 0.5)))
                    d.line([u * SS, v * SS - rr, u * SS, v * SS + rr], fill=(230, 236, 255, 70), width=max(1, int(r * 0.5)))
        elif t == 'luna':
            u = cam.W / 2 + cam.f * math.tan(math.radians(ob['az']) - cam.rumbo)
            v = cam.cy - cam.f * math.tan(math.radians(ob['elev'])) / math.cos(math.radians(ob['az']) - cam.rumbo)
            r = ob.get('r', 9) * U * SS
            for k in range(14, 0, -1):
                rr = r * (1 + k * 0.55)
                d.ellipse([u * SS - rr, v * SS - rr, u * SS + rr, v * SS + rr], fill=(200, 210, 240, 7))
            d.ellipse([u * SS - r, v * SS - r, u * SS + r, v * SS + r], fill=(246, 244, 230, 255))
            d.ellipse([u * SS - r * 0.55, v * SS - r * 0.4, u * SS - r * 0.05, v * SS + r * 0.1], fill=(220, 220, 212, 255))
        elif t == 'frontales':
            ruta = ob['ruta'] if 'ruta' in ob else [(*_xy_de_uv(dict(uv=q), info, cam), None) for q in ob['uvs']
                                                     if _xy_de_uv(dict(uv=q), info, cam) is not None]
            for (x, y, z) in ruta:
                zz = z if z is not None else suelo(x, y) + 1.5
                u, v, dd = _proy(cam, x, y, zz)
                if not np.isfinite(u) or not (0 <= u < cam.W and 0 <= v < cam.H):
                    continue
                if not _visible(info, u, v + 2, dd, cam, 0.08):
                    continue
                r = max(0.9 * U, min(3.2 * U, 900.0 / dd * U)) * SS
                for k in range(10, 0, -1):
                    rr = r * (1 + k * 0.9)
                    d.ellipse([u * SS - rr, v * SS - rr, u * SS + rr, v * SS + rr], fill=(255, 236, 190, 10))
                d.ellipse([u * SS - r, v * SS - r, u * SS + r, v * SS + r], fill=(255, 250, 232, 255))
        elif t == 'luces':
            # (Cho Oyu) luces de un campo lejano de noche: carpas iluminadas por dentro, de tamaño fijo en pantalla
            x0, y0 = ob['xy']
            rl = np.random.default_rng(7)
            for k in range(ob.get('n', 8)):
                x = x0 + rl.normal(0, ob.get('radio_m', 80.0)); y = y0 + rl.normal(0, ob.get('radio_m', 80.0) * 0.6)
                u, v, dd = _proy(cam, x, y, suelo(x, y) + 1.0)
                if not np.isfinite(u) or not (0 <= u < cam.W and 0 <= v < cam.H):
                    continue
                if not _visible(info, u, v + 2, dd, cam, 0.08):
                    continue
                r = ob.get('r', 1.6) * U * SS * rl.uniform(0.7, 1.2)
                for j in range(9, 0, -1):
                    rr = r * (1 + j * 1.1)
                    d.ellipse([u * SS - rr, v * SS - rr, u * SS + rr, v * SS + rr], fill=(255, 196, 120, 9))
                d.ellipse([u * SS - r, v * SS - r * 0.8, u * SS + r, v * SS + r * 0.8], fill=(255, 220, 150, 235))
        elif t == 'resplandor':
            # resplandor interior de carpas de noche
            xy = _xy_de_uv(ob, info, cam)
            if xy is None:
                continue
            x, y = xy
            u, v, dd = _proy(cam, x, y, suelo(x, y) + 0.6)
            if np.isfinite(u):
                r = 2.2 * cam.f / dd * SS
                for k in range(12, 0, -1):
                    rr = r * (0.4 + k * 0.18)
                    d.ellipse([u * SS - rr, v * SS - rr * 0.6, u * SS + rr, v * SS + rr * 0.6], fill=(255, 200, 120, 9))
