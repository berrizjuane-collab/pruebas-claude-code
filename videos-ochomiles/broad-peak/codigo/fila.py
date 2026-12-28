"""fila.py — la escena del 30 de julio de 2026, contada en números: quién va dónde, a qué paso y desde dónde se mira.

De frente se ve a una sola persona; la cámara gira los mismos 83 grados con los que se abrió la montaña al principio y son diez.
Los diez pesan lo mismo: nadie de la fila es nadie en concreto, y ninguna ropa sale de una fotografía.
Ejes: los de ladera.py (x = este, y = arriba, z = sur). tau = segundos desde que empieza la escena.
"""
import numpy as np

import ladera as LD
import raster as RA

W, H, FPS = 1920, 1080, 30
N, HUECO = 10, 4.0                                         # diez personas, a cuatro metros una de otra
T, L = 1.6, .35                                            # un paso lento: 1,6 s y 35 cm
CICLO = 2 * T                                              # 96 fotogramas: la ropa se cose para un ciclo y se repite
V_ = L / T                                                 # 22 cm por segundo
FASE = [0, 13, 5, 19, 9, 22, 3, 15, 7, 18]                 # en veinticuatroavos de ciclo: nadie lleva el paso de otro
TALLA = [1.00, 1.03, .950, .985, 1.01, .940, 1.02, .975, 1.00, 1.025]
GIRA = (1.30, 3.35)
D0, D1, A0, GIRO, E0, E1, LENTE = 3.75, 62.0, 81.0, 83.0, 30.0, 22.0, 38.6
F_ = LENTE / 36 * W


def sua(u):
    u = np.clip(u, 0, 1)
    return u * u * u * (u * (6 * u - 15) + 10)


def sitio(k, tau):
    """a cuántos metros de la huella va cada cual, sin contar el vaivén"""
    return (N - 1) / 2 * HUECO - HUECO * k + V_ * TALLA[k] * (tau - 2.4)


def en(s, alto=0.0, lado=0.0):
    p = LD.d_ * s + LD.l_ * lado
    m, h0 = LD.rampa()
    return p + np.array((0, h0 + m * s + alto, 0))


def _mira(o, d):
    return RA.CamaraB(W, H, o, o + d, LENTE)


def _dir(yaw, pit):
    return np.array([np.sin(yaw) * np.cos(pit), np.sin(pit), -np.cos(yaw) * np.cos(pit)])


def _apunta(o, p, uv):
    """hacia dónde hay que mirar desde o para que p caiga en el punto uv del cuadro"""
    d = (p - o) / np.linalg.norm(p - o)
    y, q = np.arctan2(d[0], -d[2]), np.arcsin(d[1])
    for _ in range(8):
        c = _mira(o, _dir(y, q))
        x = c.pon(p[None])[0]
        y -= (uv[0] - x[0]) / F_ / np.cos(q)
        q += (uv[1] - x[1]) / F_
    return _dir(y, q)


def camino(tau):
    """→ cámara y cuánto se ha abierto el cuadro (0 de frente, 1 toda la ladera)"""
    u = np.clip((tau - GIRA[0]) / (GIRA[1] - GIRA[0]), 0, 1)
    w = float(sua(u ** .86))
    D = D0 * (D1 / D0) ** (w ** .92)
    D *= 1 - .010 * np.clip(tau - GIRA[1], 0, 4)
    D *= 1 + .045 * np.clip(GIRA[0] - tau, 0, 2)
    A, E, k = np.radians(A0 + GIRO * w), np.radians(E0 + (E1 - E0) * w), float(sua(w))
    p0, ce = en(sitio(0, tau), 1.08), en(0.0, .9)
    m = p0 * (1 - k) + ce * k
    o = m + D * np.array([np.sin(A) * np.cos(E), np.sin(E), -np.cos(A) * np.cos(E)])
    d1 = ce - o
    x = _mira(o, d1).pon(p0[None])[0, :2] if w > .5 else np.array((1610.0, 240.0))
    q = float(sua(np.clip((w - .5) / .5, 0, 1)))
    x = np.array((1610.0, 240.0)) * (1 - q) + np.clip(x, -4000, 6000) * q
    uv = np.array((960.0, 538.0)) * (1 - w) + x * w
    return _mira(o, _apunta(o, p0, uv)), w
