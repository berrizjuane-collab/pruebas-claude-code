"""pelicula.py — la película entera.

    python3 pelicula.py mira 14.2 76.9 …   fotogramas sueltos, con sus letras → salida/f_TT.TT.jpg
    python3 pelicula.py tramo 300 420      fotogramas seguidos → salida/fotogramas/00300.jpg …
    python3 pelicula.py todo [procesos] [escenas]   los 2 652, por tramos y a la vez (se salta los que ya estén)
    python3 pelicula.py monta              los junta con la música → ../lhotse.mp4
"""
import importlib
import os
import subprocess
import sys
import time

import cv2
import numpy as np

import guion as GU
import letras
import motor as MO
from base import F32

FO = MO.SALIDA + 'fotogramas/'
N = int(round(GU.TOTAL * GU.FPS))
_E = {}


def escena(k):
    """la escena k, ya sobre el último cuadro de la anterior"""
    n = GU.ESCENAS[k][0]
    if n not in _E:
        _E.clear()                                                             # de una en una: pesan
        e = getattr(importlib.import_module('escenas.' + n), n.capitalize())()
        e.empieza(MO.lee_base(n) if k else np.ones((MO.H * MO.SS, MO.W * MO.SS, 3), F32) * MO.c_(13, 14, 25))
        _E[n] = e
    return _E[n]


def bases(cuales=None):
    """el lienzo donde cada escena se queda es el que la siguiente se encuentra"""
    for k in range(len(GU.ESCENAS) - 1):
        n = GU.ESCENAS[k + 1][0]
        if (cuales is None and not os.path.exists(f'{MO.CACHE}base_{n}.npy')) or (cuales and n in cuales):
            e = escena(k)
            MO.guarda_base(n, e.base() if hasattr(e, 'base') else e.lienzo(e.t1 - .5 / GU.FPS))      # nombre.py deja solo el fondo: la gente sigue viva en fila.py
            print('base', n, flush=True)


def foto(t, letra=True):
    """el fotograma del instante t, RGB float32"""
    e = escena(GU.escena(t + 1e-6))
    im = MO.acaba(MO.reduce2(e.lienzo(t)), **e.fuerza(t))
    return letras.pon(im, t) if letra else im


def guarda(im, f, q=96):
    cv2.imwrite(f, np.clip(im + .5, 0, 255)[..., ::-1].astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])


def tramo(a, b):
    os.makedirs(FO, exist_ok=True)
    for i in range(a, min(b, N)):
        f = f'{FO}{i:05d}.jpg'
        if not os.path.exists(f):
            guarda(foto(i / GU.FPS), FO + f'_{i:05d}.jpg')
            os.replace(FO + f'_{i:05d}.jpg', f)


def tramos(largo=48, cuales=None):
    """la película en trozos que no cruzan de escena"""
    o = []
    for n, c0, m, _ in GU.ESCENAS:
        if cuales and n not in cuales:
            continue
        a, b = int(np.ceil(GU.c(c0) * GU.FPS - 1e-6)), int(np.ceil(GU.c(c0 + m) * GU.FPS - 1e-6))
        q = np.linspace(a, b, max(1, round((b - a) / largo)) + 1).round().astype(int)
        o += [(int(x), int(y)) for x, y in zip(q[:-1], q[1:])]
    return o


def todo(n=2, cuales=None):
    from concurrent.futures import ThreadPoolExecutor
    i = time.time()

    def uno(ab):
        a, b = ab
        if all(os.path.exists(f'{FO}{j:05d}.jpg') for j in range(a, b)):
            return
        h = str(max(1, (os.cpu_count() or 4) // n))
        r = subprocess.run([sys.executable, os.path.abspath(__file__), 'tramo', str(a), str(b)], capture_output=True, text=True, env=dict(os.environ, NUMBA_NUM_THREADS=h, OPENBLAS_NUM_THREADS=h, OMP_NUM_THREADS=h))
        print(f'{a:5d}–{b:5d}  {(time.time() - i) / 60:5.1f} min', 'ok' if r.returncode == 0 else 'MAL ' + r.stderr[-400:], flush=True)
    with ThreadPoolExecutor(n) as p:
        list(p.map(uno, tramos(cuales=cuales)))


def monta(salida='../lhotse.mp4', mbps='8.2'):
    """dos pasadas: la primera mide dónde hace falta detalle y la segunda reparte el peso sin llegar a los 100 MB"""
    falta = [i for i in range(N) if not os.path.exists(f'{FO}{i:05d}.jpg')]
    if falta:
        sys.exit(f'faltan {len(falta)} fotogramas: {falta[:8]}…')
    v = float(mbps)
    c = ['-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high', '-b:v', f'{v}M', '-maxrate', f'{3 * v:.1f}M', '-bufsize', f'{4 * v:.1f}M', '-x264-params', 'aq-mode=3:deblock=-1,-1', '-pix_fmt', 'yuv420p',
         '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-passlogfile', MO.SALIDA + 'pasada']
    e = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(GU.FPS), '-i', FO + '%05d.jpg']
    subprocess.run(e + c + ['-pass', '1', '-an', '-f', 'null', '-'], check=True)
    subprocess.run(e + ['-i', MO.SALIDA + 'musica.wav'] + c + ['-pass', '2', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', '-t', f'{N / GU.FPS:.3f}', salida], check=True)


if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(FO, exist_ok=True)
    q, r = sys.argv[1], sys.argv[2:]
    if q == 'mira':
        for t in map(float, r):
            i = time.time()
            guarda(foto(t), f'{MO.SALIDA}f_{t:05.2f}.jpg', 92)
            print(t, round(time.time() - i, 2), 's', flush=True)
    elif q == 'bases':
        bases(r or None)
    elif q == 'tramo':
        tramo(int(r[0]), int(r[1]))
    elif q == 'todo':
        todo(int(r[0]) if r else 2, r[1].split(',') if len(r) > 1 else None)
    elif q == 'monta':
        monta(*r)
