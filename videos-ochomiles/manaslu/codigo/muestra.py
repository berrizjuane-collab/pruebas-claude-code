"""muestra.py — quince segundos de prueba: se pinta el paisaje, la nube gira y son los que cierran el paso. Con su música.

    python muestra.py prepara
    python muestra.py tramo 0 118 ../salida/m0.mp4        fotogramas [a, b)
    python muestra.py une ../salida/muestra.mp4 m0 m1 …
"""
import json
import os
import pickle
import subprocess
import sys

import cv2
import numpy as np

from base import F32, smooth
from letras import BANDERA, PIZARRA, TINTA, Letrero

SAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'salida')
W, H, FPS = 1920, 1080, 30
PINTA, GIRA, LLEGA, FIN = 4.05, 5.90, 8.96, 15.0                    # la llegada cae en el comienzo de la tercera vuelta
N = int(FIN * FPS)


def prepara():
    from reproduce import ESCENAS, Reproductor
    d = {}
    for k in ('samagaon', 'vecinos'):
        r = Reproductor(k, f'{SAL}/{k}.npz')
        d[k] = r.ac, r.C[::r.SS, ::r.SS], ESCENAS[k](W, H)[4]
    pickle.dump(d, open(f'{SAL}/muestra.pkl', 'wb'))


def vuelta(t):
    """0..1 del giro: cuesta arrancar, corre, y los últimos grados se posan"""
    x = np.clip((t - GIRA) / (LLEGA - GIRA), 0, 1)
    return float(smooth(0, 1, x ** 1.22) * .62 + .38 * (6 * x ** 5 - 15 * x ** 4 + 10 * x ** 3))


def tramo(a, b, sal):
    from giro import Nube
    from pintor import dibuja
    from reproduce import Reproductor
    d = pickle.load(open(f'{SAL}/muestra.pkl', 'rb'))
    zs = {k: dict(np.load(f'{SAL}/{k}.npz')) for k in d}
    reps = {}
    for k, z in zs.items():
        r = Reproductor.__new__(Reproductor)
        r.R, r.W, r.H, r.SS, r.U = z, W, H, int(z['SS']), float(z['U'])
        r.ac = d[k][0]
        r.C = np.repeat(np.repeat(d[k][1], r.SS, 0), r.SS, 1).astype(F32)
        r.i, r.n = 0, len(z['cnt'])
        w = z['w0'] ** 1.15
        r.t = np.cumsum(w) / w.sum()
        reps[k] = r
    A, B = reps['samagaon'], reps['vecinos']
    g = cv2.resize(A.ac.diente.astype(F32), (W, H)) if A.ac.diente.shape != (H, W) else A.ac.diente.astype(F32)
    g = np.argsort(np.argsort(g[::7, ::7].ravel())).size and (g - g.min()) / (g.max() - g.min())
    t1 = Letrero(960, [('Manasa', 'M', 132, 560, TINTA, .10), ('en sánscrito, la mente, el espíritu', 'i', 50, 640, PIZARRA, .012)], 'c', 4)
    t2 = Letrero(92, [('1954', 'M', 92, 122, TINTA, .08), ('Los vecinos de Sama y sus lamas', 'm', 44, 180, TINTA, .008), ('les cerraron el paso', 'm', 44, 230, TINTA, .008)], 'l', 9)
    N_ = None
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', sal], stdin=subprocess.PIPE)
    fija = {}
    for i in range(a, b):
        t = i / FPS
        q = vuelta(t)
        if t < PINTA:
            x = (t + 1 / FPS) / PINTA
            e = min(.20 * x + .80 * x ** 2.3, 1.0)                               # la montaña, en el primer segundo; lo demás, sin prisa
            A.hasta(e)
            f = A.foto(e)
        elif 0 < q < 1:
            if N_ is None:
                N_ = Nube(zs['samagaon'], zs['vecinos'], W, H, (d['samagaon'][2] == 6, d['vecinos'][2] == 7))
            R, w = N_.registro(q), np.sin(q * np.pi / 2) ** 2
            C = np.repeat(np.repeat(d['samagaon'][1] * (1 - w) + d['vecinos'][1] * w, A.SS, 0), A.SS, 1).astype(F32)
            dibuja(C, R, 0, len(R['cnt']), A.ac.diente if w < .5 else B.ac.diente, A.SS, A.U)
            A.C = B.C = C
            k = float(smooth(.15, .85, w))
            f = A.foto(1.0).astype(F32) * (1 - k) + B.foto(1.0).astype(F32) * k
        else:
            k = 'samagaon' if q == 0 else 'vecinos'
            if k not in fija:
                r = reps[k]
                r.i, r.C = 0, np.repeat(np.repeat(d[k][1], r.SS, 0), r.SS, 1).astype(F32)
                r.hasta(1.0)
                fija[k] = r.foto(1.0)
            f = fija[k]
        f = f.astype(F32)
        z = 1 + .028 * float(smooth(LLEGA, FIN + 1.5, t))                         # un paso hacia ellos, muy despacio
        if z > 1:
            f = np.clip(cv2.warpAffine(f, np.array([[z, 0, 745 * (1 - z)], [0, z, 380 * (1 - z)]]), (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT), 0, 255)
        if 2.1 < t and q < .3:
            ll = 1 - (1 - np.clip((t - 2.1) / 1.7, 0, 1)) ** 3
            f = t1.pon(f, -.42 * (1 - ll) + q * np.pi / 2, np.clip((t - 2.1) / 1.2, 0, 1) * (1 - smooth(.05, .30, q)), g)
        if q > .75:
            ll = 1 - (1 - np.clip((t - LLEGA + .35) / 1.6, 0, 1)) ** 3
            f = t2.pon(f, -.42 * (1 - ll), np.clip((t - LLEGA + .35) / 1.4, 0, 1), g, velo=.34)
        p.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close()
    p.wait()


if __name__ == '__main__':
    if sys.argv[1] == 'prepara':
        prepara()
    elif sys.argv[1] == 'tramo':
        tramo(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    else:
        open(f'{SAL}/lista.txt', 'w').write(''.join(f"file '{os.path.abspath(f)}'\n" for f in sys.argv[3:]))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{SAL}/lista.txt', '-i', f'{SAL}/fragmento.wav', '-map', '0:v', '-map', '1:a', '-t', str(FIN), '-af', f'afade=t=out:st={FIN - 1.5}:d=1.45',
                        '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '224k', '-movflags', '+faststart', sys.argv[2]], check=True)
