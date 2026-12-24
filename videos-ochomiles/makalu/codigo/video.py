"""video.py — graba la película por tramos y la junta con la música.

    python3 video.py mira 1.0 2.5 …             → esos segundos, en una hoja: salida/montaje/mira.jpg
    python3 video.py tramo 7 10                 → los fotogramas de los golpes 7 a 10: salida/montaje/07.mkv …
    python3 video.py junta ../makalu.mp4        → el video, con la música y por debajo de 100 MB
"""
import os
import subprocess
import sys
import time

import cv2
import numpy as np

from guion import FIN, FPS, GOLPE, g
from motor import SAL, H, W

if os.environ.get('OMP_NUM_THREADS') == '1':
    cv2.setNumThreads(1)

MONT = os.path.join(SAL, 'montaje')
#         los tramos se graban por separado; cada uno empieza a pintar sus cuadros desde el lienzo en blanco
TRAMOS = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8), (8, 9), (9, 10), (10, 11), (11, 11.45), (11.45, 11.75), (11.75, 12), (12, FIN / GOLPE)]
F = lambda c: int(round(c * GOLPE * FPS))


class Pelicula:
    def __init__(self):
        from escenas import Mundo
        self.m, self.ini, self.fin = Mundo(), None, None

    def cuadro(self, f, texto=True):
        from escenas import con_letras
        t = f / FPS
        if t < GOLPE - 1e-6:
            from monte import Principio
            self.ini = self.ini or Principio()
            o = self.ini.cuadro(t, self.m)
        elif t < g(11) - 1e-6:
            self.ini = None
            o = self.m.cuadro(t)
        else:
            from monte import Final
            self.fin = self.fin or Final(self.m)
            o = self.fin.cuadro(t)
        if texto:
            o = con_letras(o, t)
        if t > FIN - .75:                                                       # el último apagón, con la última resonancia
            o = o * float(np.clip((FIN - 1 / FPS - t) / .70, 0, 1)) ** 1.3
        # un grano muy fino, distinto en cada fotograma: rompe las bandas de los oscuros
        r = np.random.default_rng(f)
        n = r.integers(-128, 128, (H // 2, W // 2), np.int8).astype(np.float32) / 128
        o = o + (cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR) * 1.6)[..., None]
        return np.clip(o + .5, 0, 255).astype(np.uint8)


def tramo(i):
    a, b = F(TRAMOS[i][0]), F(TRAMOS[i][1])
    os.makedirs(MONT, exist_ok=True)
    o = os.path.join(MONT, f'{i:02d}')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-qp', '8', '-preset', 'veryfast',
                          '-pix_fmt', 'yuv444p', o + '_.mkv'], stdin=subprocess.PIPE)
    P, t0 = Pelicula(), time.time()
    for f in range(a, b):
        p.stdin.write(P.cuadro(f).tobytes())
        if (f - a) % 20 == 19:
            print(f'{i}: {f - a + 1}/{b - a} · {(time.time() - t0) / (f - a + 1):.2f} s por fotograma', flush=True)
    p.stdin.close()
    if p.wait():
        sys.exit('ffmpeg falló')
    os.replace(o + '_.mkv', o + '.mkv')
    print(f'{i}: hecho en {time.time() - t0:.0f} s', flush=True)


def mira(ts, o, col=3, an=960, corre=True):
    """corre: pinta también los fotogramas intermedios que hagan falta (los cuadros se pintan en orden)"""
    P, v = Pelicula(), []
    for t in ts:
        t0 = time.time()
        a = P.cuadro(int(round(t * FPS)))
        print(f'{t:.2f} s: {time.time() - t0:.1f}', flush=True)
        v.append(cv2.resize(a, (an, an * 9 // 16), interpolation=cv2.INTER_AREA) if an < W else a)
    while len(v) % col:
        v.append(v[0] * 0)
    cv2.imwrite(o, np.vstack([np.hstack(v[i:i + col]) for i in range(0, len(v), col)])[..., ::-1])


def junta(sale, mbps=8.2):
    from letras import ATRIBUCION
    lista = os.path.join(MONT, 'lista.txt')
    n = 0
    with open(lista, 'w') as h:
        for i in range(len(TRAMOS)):
            c = cv2.VideoCapture(os.path.join(MONT, f'{i:02d}.mkv'))
            k = int(c.get(cv2.CAP_PROP_FRAME_COUNT))
            if k != F(TRAMOS[i][1]) - F(TRAMOS[i][0]):
                sys.exit(f'al tramo {i} le faltan fotogramas: {k}')
            n += k
            h.write(f"file '{i:02d}.mkv'\n")
    assert n == round(FIN * FPS), n
    base = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lista, '-i', os.path.join(SAL, 'musica.wav'), '-map', '0:v', '-map', '1:a',
            '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-b:v', f'{mbps}M', '-maxrate', '16M', '-bufsize', '24M', '-profile:v', 'high', '-level', '4.1', '-g', '60',
            '-x264-params', 'aq-mode=3:aq-strength=0.9:deblock=-1,-1', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
    log = ['-passlogfile', os.path.join(MONT, 'pasada')]
    subprocess.run(base + ['-pass', '1', *log, '-an', '-f', 'null', '/dev/null'], check=True)
    subprocess.run(base + ['-pass', '2', *log, '-c:a', 'aac', '-b:a', '256k', '-t', f'{FIN}', '-movflags', '+faststart', '-metadata', 'title=Makalu · Un solo trazo', '-metadata', 'comment=' + ATRIBUCION, '-metadata', 'language=es', sale], check=True)
    print(sale, os.path.getsize(sale) / 1e6, 'MB')


if __name__ == '__main__':
    q = sys.argv[1]
    if q == 'mira':
        os.makedirs(MONT, exist_ok=True)
        ts = [float(x) for x in sys.argv[3:]]
        mira(ts, sys.argv[2], 3 if len(ts) > 4 else 2)
    elif q == 'tramo':
        for i in sys.argv[2:]:
            tramo(int(i))
    elif q == 'junta':
        junta(sys.argv[2])
