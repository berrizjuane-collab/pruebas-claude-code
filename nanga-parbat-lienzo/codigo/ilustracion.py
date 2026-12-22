"""ilustracion.py — pinta el cuadro completo y graba el orden real de los trazos.

    python3 ilustracion.py 3240 2160 ../salida/ilustracion.png [SS] [--registro ../salida/registro.npz]

Tubería (README §1): escena → T + regiones → θ → 5 pasadas → primer plano ordenado por profundidad →
re-pincelado → LANCZOS → acabado.
"""
import sys
import time

import numpy as np
from PIL import Image

import primer_plano as pp
from acabado import Acabado
from base import F32, blur, smooth
from objetivo import CERCANO, LEJANO, escena
from pintor import (HEBRA, LARGO, PASADAS, PINCEL, REPASO, SECO, Registro, dibuja, orientacion, pasada, reduce_caja)


# ---------------------------------------------------------------- por dónde va la mano
# El README pide orden aleatorio para que no se vea la rejilla de semillas. Aquí el orden es aleatorio
# *alrededor de un foco que se mueve*, como la atención de un pintor: así, al reproducirlo, se ve pintar
# y no un fundido. El resultado final es el mismo tipo de solape desordenado.
BLOQUEO = [(-0.05, 0.10), (0.30, 0.03), (0.70, 0.02), (1.05, 0.06), (0.95, 0.20), (0.60, 0.13), (0.25, 0.16), (-0.02, 0.27),
           (0.12, 0.34), (0.30, 0.30), (0.48, 0.27), (0.65, 0.33), (0.82, 0.30), (0.98, 0.38), (0.85, 0.52), (0.62, 0.50),
           (0.38, 0.47), (0.14, 0.50), (0.05, 0.66), (0.30, 0.68), (0.58, 0.66), (0.86, 0.68), (1.02, 0.80), (0.70, 0.84),
           (0.35, 0.84), (0.02, 0.86), (0.15, 0.97), (0.50, 0.97), (0.95, 0.96)]
ARISTA = [(0.00, 0.33), (0.08, 0.32), (0.15, 0.28), (0.22, 0.30), (0.29, 0.25), (0.34, 0.215), (0.40, 0.235), (0.445, 0.205),
          (0.48, 0.195), (0.53, 0.22), (0.59, 0.27), (0.66, 0.27), (0.72, 0.24), (0.775, 0.215), (0.83, 0.25), (0.90, 0.28)]
CARA = [(0.96, 0.30), (0.88, 0.38), (0.76, 0.33), (0.64, 0.36), (0.52, 0.32), (0.42, 0.33), (0.31, 0.33), (0.22, 0.36),
        (0.10, 0.38), (0.20, 0.45), (0.33, 0.43), (0.46, 0.42), (0.60, 0.44), (0.73, 0.43), (0.80, 0.52), (0.62, 0.53),
        (0.45, 0.52), (0.28, 0.53)]
VALLE = [(0.10, 0.48), (0.05, 0.60), (0.20, 0.62), (0.36, 0.59), (0.52, 0.60), (0.70, 0.60), (0.88, 0.48), (0.97, 0.36),
         (0.95, 0.62), (0.78, 0.70), (0.58, 0.70), (0.36, 0.68), (0.16, 0.72), (0.06, 0.80), (0.30, 0.79), (0.60, 0.79),
         (0.90, 0.79), (0.60, 0.90), (0.20, 0.92)]
CIELO_ = [(0.95, 0.10), (0.60, 0.08), (0.20, 0.10), (0.02, 0.22)]


def foco(camino, ruido=0.030, sueltos=0.10):
    c = np.array(camino, float)
    d = np.concatenate([[0], np.cumsum(np.hypot(*(np.diff(c, axis=0) * (1.5, 1.0)).T))])
    tt = np.linspace(0, 1, 360)
    X = np.stack([np.interp(tt, d / d[-1], c[:, 0]), np.interp(tt, d / d[-1], c[:, 1])], -1)

    def clave(u, v, reg, rng):
        n = len(u)
        k = np.empty(n)
        for a in range(0, n, 20000):
            q = slice(a, a + 20000)
            dd = ((u[q, None] - X[None, :, 0]) * 1.5) ** 2 + (v[q, None] - X[None, :, 1]) ** 2
            k[q] = tt[dd.argmin(1)]
        k = k + rng.normal(0, ruido, n)
        s = rng.random(n) < sueltos
        k[s] = rng.random(int(s.sum()))
        return k
    return clave


ORDEN = {1: foco(BLOQUEO, 0.022, 0.03), 2: foco(CIELO_ + ARISTA + CARA + VALLE, 0.030, 0.10),
         3: foco(ARISTA + CARA + VALLE + CIELO_, 0.026, 0.10), 4: foco(ARISTA + CARA + VALLE, 0.024, 0.08),
         5: foco(ARISTA + CARA + VALLE, 0.022, 0.07)}


def repinta(ctx, C, M, SS, R, fase, orden, log):
    """§5.4: se repinta solo dentro de la máscara tomando el propio lienzo como objetivo"""
    import cv2
    T2 = reduce_caja(C, SS)
    m = reduce_caja(M[..., None], SS)[..., 0]
    reg = np.full(m.shape, 3, np.uint8)
    th = orientacion(ctx, T2, reg)
    mb = (m > 0.35).astype(np.uint8)
    for (wU, tol) in REPASO:
        er = int(0.30 * wU * ctx.U)
        sm = cv2.erode(mb, np.ones((3, 3), np.uint8), iterations=er) if er else mb
        p = pasada(ctx, C, SS, T2, reg, th, wU, tol, None, orden, sm > 0, 3.0)
        if p is None:
            continue
        i0 = len(R)
        R.anade(p['P'], p['cnt'], p['w'], p['w'], p['col'], p['col'], PINCEL, fase, p['sem'], 0.10, 0)
        yield i0, len(R), f'  repaso {wU} U: {len(p["cnt"])} trazos'


def pinta(W, H, SS=2, seed=8126, log=print, hasta=99, relieve=False):
    e = escena(W, H, seed, log)
    ctx, T, reg, U = e.ctx, e.T, e.reg, e.ctx.U
    ac = Acabado(ctx, reg)
    e.ac = ac
    z = ac.diente
    R = Registro()
    C = np.repeat(np.repeat(np.clip(blur(T, 10 * U), 0, 255), SS, 0), SS, 1).astype(F32)      # §4: base = T desenfocada
    e.base = C[::SS, ::SS].copy()
    M = np.zeros(C.shape[:2], F32)
    G = np.zeros(C.shape[:2], F32) if relieve else None
    e.fases = []

    def ejecuta(i0, i1, msg):
        r = Registro()
        r.P, r.bloques, r.np = R.P, R.bloques, R.np
        # solo hace falta juntar los bloques nuevos
        ult = [b for b in R.bloques if b['ini'][0] >= ejecuta.np0]
        d = {k: np.concatenate([b[k] for b in ult]) for k in Registro.CAMPOS}
        d['ini'] = d['ini'] - ejecuta.np0
        d['P'] = np.concatenate(R.P[ejecuta.nb:])
        dibuja(C, d, 0, i1 - i0, z, SS, U, M, G)
        ejecuta.np0, ejecuta.nb = R.np, len(R.P)
        log(msg + f'   [{time.time() - t0:.0f} s]')
    ejecuta.np0, ejecuta.nb = 0, 0
    t0 = time.time()

    th = orientacion(ctx, T, reg, e.dir)
    for k, (wU, tol, thr) in enumerate(PASADAS, 1):
        if k > hasta:
            break
        p = pasada(ctx, C, SS, T, reg, th, wU, tol, thr, ORDEN[k])
        i0 = len(R)
        R.anade(p['P'], p['cnt'], p['w'], p['w'], p['col'], p['col'], PINCEL, k, p['sem'], SECO[k], 0)
        ejecuta(i0, len(R), f'  pasada {k} ({wU} U): {len(p["cnt"])} trazos')

    if hasta >= 6:
        rng = np.random.default_rng(seed + 6)
        izq_der = lambda u, v, reg, rng: u + rng.normal(0, 0.05, len(u))
        # bosque real, de lejos a cerca
        b, nb = pp.bosque(e, rng)
        i0 = len(R)
        R.anade(pp.aplana(b), b['cnt'], b['w0'], b['w1'], b['c0'], b['c1'], b['tipo'], 6, rng.integers(0, 2 ** 31, len(b['cnt'])), b['seco'], b['masc'])
        ejecuta(i0, len(R), f'  bosque: {nb} árboles, {len(b["cnt"])} trazos')
        for i0, i1, msg in repinta(ctx, C, M, SS, R, 6, izq_der, log):
            ejecuta(i0, i1, msg)
        M[:] = 0
        # prado: hierba, flores, cabaña y pinos en una sola lista ordenada por profundidad
        masa, hebras = pp.pasto(e, rng)
        e.lienzo = reduce_caja(C, SS)
        todo = pp.junta([masa, hebras, pp.flores(e, rng), pp.cabana(e, rng), pp.pinos(e, rng)], 7)
        todo = pp.ordena(todo, np.argsort(todo['clave'], kind='stable'))
        i0 = len(R)
        R.anade(pp.aplana(todo), todo['cnt'], todo['w0'], todo['w1'], todo['c0'], todo['c1'], todo['tipo'], 7,
                rng.integers(0, 2 ** 31, len(todo['cnt'])), todo['seco'], todo['masc'])
        ejecuta(i0, len(R), f'  prado: {len(todo["cnt"])} trazos')
        for i0, i1, msg in repinta(ctx, C, M, SS, R, 8, izq_der, log):
            ejecuta(i0, i1, msg)
    e.C, e.G, e.R, e.M = C, G, R, M
    return e


def reduce_lanczos(C, W, H):
    a = np.stack([np.asarray(Image.fromarray(C[..., i], 'F').resize((W, H), Image.LANCZOS)) for i in range(3)], -1)
    return np.clip(a, 0, 255)


if __name__ == '__main__':
    W, H, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    SS = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4].isdigit() else 2
    t0 = time.time()
    e = pinta(W, H, SS, relieve='--relieve' in sys.argv)
    img = reduce_lanczos(e.C, W, H)
    Image.fromarray(img.astype(np.uint8)).save(out.replace('.png', '_sin_acabado.png'))
    Image.fromarray(e.ac.aplica(img).astype(np.uint8)).save(out)
    print(f'{len(e.R)} trazos en total · {time.time() - t0:.0f} s')
    if '--relieve' in sys.argv:                      # empaste del pincel, 16 bits, para la luz rasante de la cabaña
        import cv2
        g = reduce_caja(e.G[..., None], SS)[..., 0]
        g = np.clip(g / (np.percentile(g, 99.7) + 1e-6), 0, 1)
        cv2.imwrite(out.replace('.png', '_relieve.png'), (g * 65535).astype(np.uint16))
    if '--registro' in sys.argv:
        np.savez(sys.argv[sys.argv.index('--registro') + 1], W=W, H=H, SS=SS, U=e.ctx.U, **e.R.junta())
