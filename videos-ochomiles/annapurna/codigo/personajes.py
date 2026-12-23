"""personajes.py — las imágenes objetivo con personas: la figura modelada y posada se pone delante de un fondo real.

    python3 personajes.py guantes 1920 1080 ../salida/guantes.png [--objetivo]

La figura viene de personas/herzog.py (cuerpo, tela simulada, luz); aquí se le da la paleta del cuadro y se pinta a trazos.
"""
import os
import sys

import cv2
import numpy as np

import superficie as S
from base import F32, Ctx, blur, lum, mix, mixc, ramp, smooth
from cuadro import Cuadro, camino, guarda
from paisajes import CIELO, LEJANO, MONTANA, NUBE, ROCA, CERCANO, c_, material

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, 'personas'))


def fondo_cima(ctx, W, H):
    """lo que se ve desde lo alto de la cara norte, mirando al noroeste: los Nilgiri y el valle del Kali Gandaki debajo"""
    V = S.Vista(W, H, (83.8185, 28.5985, 7985), (83.7760, 28.6830, 7985 - 860), 47.4)
    u, v = ctx.uv()
    C, lit, ro, _ = material(ctx, V, 250, 27, nieve=((112, 130, 186), (240, 226, 214)), roca=((48, 54, 92), (132, 104, 104)), verde=((60, 66, 92), (150, 126, 108)))
    hay = V.D > 0
    vb = 0.47
    t = np.clip(v / vb, 0, 1)
    T = ramp([(0, (18, 30, 74)), (0.45, (38, 62, 118)), (0.80, (92, 118, 164)), (1, (172, 178, 192))], t)
    T = T + ((ctx.fbm(2.5, 4, sx=0.5) - 0.5) * 24)[..., None] * c_(1, 1, .9)
    aire = 1 - np.exp(-np.maximum(V.D - 2500, 0) / 21000)
    C = C + (mix(c_(136, 150, 188), c_(196, 186, 190), smooth(0.9, 0.0, u)[..., None] * 0.6) - C) * np.clip(aire, 0, 0.88)[..., None]
    T = np.where(hay[..., None], C, T)
    # nubes que suben del valle: el tiempo se está cerrando
    n = ctx.fbm(3.2, 5, sx=0.6, sy=1.5)
    b = smooth(0.42, 0.66, n + 0.42 * smooth(0.45, 0.85, v) - 0.13) * smooth(0.40, 0.56, v)
    T = mix(T, mix(c_(120, 132, 172), c_(214, 208, 212), smooth(0.40, 0.72, blur(n, 4 * ctx.U))[..., None]), (0.80 * b)[..., None])
    reg = np.zeros((H, W), np.uint8)
    reg[hay] = MONTANA
    reg[b > 0.5] = NUBE
    return T, reg, V


def guantes(W, H, seed=1950, exr='herzog.exr'):
    """3 de junio de 1950: la mano abierta y los guantes que se van"""
    from revela import lee, tono
    ctx = Ctx(W, H, seed)
    u, v = ctx.uv()
    T, reg, V = fondo_cima(ctx, W, H)
    A, I, Z = lee(os.path.join(AQUI, '..', 'salida', exr))
    A, I = cv2.resize(A.astype(F32), (W, H), interpolation=cv2.INTER_AREA), cv2.resize(I.astype(F32), (W, H), interpolation=cv2.INTER_NEAREST)
    a = np.clip(A[..., 3], 0, 1)
    F = tono(A / np.maximum(a, 1e-3)[..., None], 0.92)
    I = np.where(a > 0.5, np.round(I), 0).astype(int)
    # la nieve lleva la paleta de la serie: sombra azul, luz crema
    ni = blur((I == 6).astype(F32), 0.8)
    l = lum(F) / 255
    # la nieve al sol casi no tiene contraste: se estira lo que hay para que se lean las crestas talladas por el viento
    q = l[I == 6]
    s0, s1 = np.percentile(q, 1), np.percentile(q, 99)
    k = np.clip((l - s0) / (s1 - s0), 0, 1)
    k = k + 1.9 * (blur(k, 2 * ctx.U) - blur(k, 34 * ctx.U)) * smooth(0.45, 0.75, k)
    k = k - 0.20 * smooth(0.55, 1.05, v) * smooth(0.75, 0.05, np.abs(u - 0.38)) * 0 - 0.26 * smooth(0.72, 1.05, v + 0.10 * np.abs(u - 0.4))
    N = ramp([(0, (52, 66, 118)), (0.30, (84, 106, 168)), (0.52, (134, 150, 196)), (0.72, (190, 188, 206)), (0.88, (232, 214, 200)), (1, (255, 238, 212))], np.clip(k, 0, 1))
    N = N * (0.96 + 0.08 * ctx.fbm(60, 2))[..., None]
    F = F + (N - F) * ni[..., None]
    # la figura: sombras hacia el azul, luces hacia el ámbar
    fi = 1 - ni
    F = F + ((c_(34, 40, 78) - F) * (0.30 * smooth(0.42, 0.05, l))[..., None] + (c_(255, 226, 180) - F) * (0.12 * smooth(0.6, 0.95, l))[..., None]) * fi[..., None]
    F = np.where((I == 1)[..., None], F * 1.10 + 5, F)                      # la piel, un punto más de luz: ahí mira el ojo
    T = T + (F - T) * a[..., None]
    reg[I == 6] = ROCA
    reg[(I > 0) & (I < 6)] = CERCANO
    # la ventisca que arranca de la arista
    arr = blur((I == 6).astype(F32), 1.0)
    bor = np.clip(blur(arr, 26 * ctx.U, 16 * ctx.U) * 2, 0, 1) * (1 - arr) * ((I == 0) | (I == 6))
    hu = ctx.fbm(7, 4, sx=0.35, sy=1.8)
    T = mixc(T, (206, 206, 218), 0.62 * bor * smooth(0.40, 0.68, hu))
    # orden: cielo, sierras, nieve, mochila, ropa, piel, guantes
    pl = np.zeros((H, W), np.uint8)
    pl[reg == MONTANA] = 1
    pl[reg == NUBE] = 1
    for k, q in ((6, 2), (5, 3), (3, 4), (2, 5), (1, 6), (4, 7)):
        pl[I == k] = q
    cam = {0: camino([(1, .02), (0, .06), (0, .3), (1, .1)]), 1: camino([(0, .5), (.5, .45), (.2, .6), (0, .75)]),
           2: camino([(1, .15), (.7, .25), (.35, .6), (0, .82), (.3, .9), (.7, .8), (1, .6), (1, 1), (0, 1)]), 4: camino([(.65, .45), (.5, .5), (.42, .75), (.62, .7), (.72, .65)]),
           5: camino([(.5, .1), (.58, .2), (.62, .4), (.5, .3), (.48, .45)]), 6: camino([(.48, .15), (.5, .2), (.45, .3)])}
    # el pincel de punta, donde mira el ojo: cara, manos, guantes y el dibujo de la ropa
    foco = cv2.dilate(((I == 1) | (I == 4) | (I == 2)).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(F32)
    piel = cv2.dilate((I == 1).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(F32)
    prot = np.clip(blur(np.maximum(0.90 * piel, 0.45 * ((I > 0) & (I < 6))), 2.5 * ctx.U), 0, 0.92)
    # sobre la ropa y la piel el pincel sigue la forma: el eje largo de los pliegues, visto a una escala mayor
    q = blur(lum(T), 3 * ctx.U)
    gy, gx = np.gradient(q)
    x2, y2, xy = blur(gx * gx, 13 * ctx.U), blur(gy * gy, 13 * ctx.U), blur(gx * gy, 13 * ctx.U)
    forma = 0.5 * np.arctan2(2 * xy, x2 - y2) + np.pi / 2
    rum = np.where(I == 6, np.nan, V.caida())
    rum = np.where((I > 0) & (I < 6), forma, rum)
    return ctx, T, reg, rum.astype(F32), pl, cam, dict(protege=prot, foco=foco), I


ESCENAS = dict(guantes=guantes)

if __name__ == '__main__':
    nom, W, H, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    ctx, T, reg, rumbo, pl, cam, ac, I = ESCENAS[nom](W, H)
    guarda(out.replace('.png', '_objetivo.jpg'), T)
    if '--objetivo' not in sys.argv:
        c = Cuadro(ctx, T, reg, rumbo, pl, cam, **ac)
        guarda(out.replace('.png', '_limpio.jpg'), c.limpio())
        cv2.imwrite(out, c.final()[..., ::-1])
        c.guarda(out.replace('.png', '.npz'))
