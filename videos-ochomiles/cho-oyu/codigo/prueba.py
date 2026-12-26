"""prueba.py — mira fotogramas sueltos: python3 prueba.py escena t1 t2 … [--g ancho] [--l]  (con --l, con letras y acabado final)"""
import importlib
import sys
import time

import cv2
import numpy as np

from taller import *

if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    op = [x for x in sys.argv[1:] if x.startswith('--')]
    an = int(next((x[3:] for x in op if x.startswith('--g')), 640))
    es = [importlib.import_module('esc_' + x) for x in a[0].split('+')] if a[0] != 'todo' else None
    ts = [float(x) for x in a[1:]]
    F = []
    for t in ts:
        t0 = time.time()
        if es is None:
            import pelicula
            f = pelicula.cuadro(t)
        else:
            C = np.zeros((H, W, 3), F32) + FONDO
            for e in es:
                C = e.fondo(C, t) if hasattr(e, 'fondo') else C
            for e in es:
                C = e.pinta(C, t)
            f = alma(C)
            if '--l' in op:
                import letras
                f = letras.pon(f, t)
        f = np.clip(f, 0, 255).astype(np.uint8)
        co = next((x[3:] for x in op if x.startswith('--c')), None)
        if co:                                                  # --cx0,y0,x1,y1: solo ese trozo, a su tamaño
            x0, y0, x1, y1 = map(int, co.split(','))
            f = f[y0:y1, x0:x1]
            f = np.ascontiguousarray(f)
            cv2.putText(f, f'{t:.2f}', (6, f.shape[0] - 8), 0, .6, (255, 255, 255), 2)
            F.append(f)
            print(f'{t:.2f}: {time.time() - t0:.2f} s', flush=True)
            continue
        F.append(cv2.resize(f, (an, an * 9 // 16), interpolation=cv2.INTER_AREA) if an < W else f)
        print(f'{t:.2f}: {time.time() - t0:.2f} s', flush=True)
    n = int(next((x[3:] for x in op if x.startswith('--n')), 1 if len(F) == 1 else 2 if len(F) < 5 else 3))
    while len(F) % n:
        F.append(np.zeros_like(F[0]))
    cv2.imwrite(CA + 'v.jpg', np.vstack([np.hstack(F[i:i + n]) for i in range(0, len(F), n)])[..., ::-1], [1, 90])
