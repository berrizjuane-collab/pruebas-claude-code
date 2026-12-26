"""pelicula.py — la película entera. Cada fotograma es función del instante t y de nada más: se pueden pintar en cualquier orden y a la vez.

    python3 pelicula.py prepara               pinta una vez cada cuadro y guarda sus carriles en ../cache (unos minutos)
    python3 pelicula.py mira 14.2 76.9 …      fotogramas sueltos → ../salida/f_TT.TT.jpg
    python3 pelicula.py hoja 0 89.5 .5        hojas de contactos → ../salida/hoja_N.jpg
    python3 pelicula.py todo [procesos] [t0 t1]   los 2 685, por tramos y a la vez (se salta los que ya estén)
    python3 pelicula.py monta                 los junta con la música → ../cho-oyu.mp4
"""
import os
import subprocess
import sys
import time

import cv2
import numpy as np

import guion as GU
from base import F32

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, '..', 'salida') + '/'
FO = SALIDA + 'fotogramas/'
N = int(round(GU.TOTAL * GU.FPS))
ORDEN = ('viento', 'sal', 'pueblo', 'tienda', 'vuelta', 'cima', 'paso', 'otro')
_M = {}


def _escenas():
    if not _M:
        import importlib
        for k in ORDEN:
            _M[k] = importlib.import_module('esc_' + k)
    return _M


def cuadro(t):
    """el fotograma del instante t, RGB float32"""
    import letras
    import taller as TA
    M = _escenas()
    C = np.zeros((TA.H, TA.W, 3), F32) + TA.FONDO
    C = M['vuelta'].fondo(C, t)
    for k in ORDEN:
        C = M[k].pinta(C, t)
    return letras.pon(TA.alma(C), t)


def guarda(im, f, q=96):
    cv2.imwrite(f, np.clip(im + .5, 0, 255)[..., ::-1].astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])


def tramo(a, b):
    for i in range(a, min(b, N)):
        f = f'{FO}{i:05d}.jpg'
        if not os.path.exists(f):
            guarda(cuadro(i / GU.FPS), FO + f'_{i:05d}.jpg')
            os.replace(FO + f'_{i:05d}.jpg', f)


def _varios(ordenes, n):
    from concurrent.futures import ThreadPoolExecutor
    i = time.time()

    def uno(o):
        r = subprocess.run([sys.executable, os.path.abspath(__file__)] + [str(x) for x in o], capture_output=True, text=True, env=dict(os.environ, NUMBA_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1'))
        print(' '.join(map(str, o[:3])), f'{(time.time() - i) / 60:5.1f} min', 'ok' if r.returncode == 0 else 'MAL ' + r.stderr[-600:], flush=True)
    with ThreadPoolExecutor(n) as p:
        list(p.map(uno, ordenes))


def todo(n=4, t0=0.0, t1=GU.TOTAL, largo=45):
    a, b = int(round(t0 * GU.FPS)), min(int(round(t1 * GU.FPS)), N)
    o = [(x, min(x + largo, b)) for x in range(a, b, largo)]
    _varios([('tramo', x, y) for x, y in o if not all(os.path.exists(f'{FO}{j:05d}.jpg') for j in range(x, y))], n)


def hoja(t0, t1, paso, n=4, col=5, fil=6, an=384):
    """hojas de contactos"""
    ts = np.arange(t0, t1 - 1e-6, paso)
    d = SALIDA + 'hoja/'
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.remove(d + f)
    _varios([('chicos', an, *[f'{x:.3f}' for x in q]) for q in np.array_split(ts, max(n, len(ts) // 12))], n)
    for k in range(0, len(ts), col * fil):
        F = [cv2.imread(f'{d}{x:.3f}.png') for x in ts[k:k + col * fil]]
        for x, f in zip(ts[k:], F):
            cv2.putText(f, f'{x:.2f}', (6, f.shape[0] - 8), 0, .5, (0, 0, 0), 3)
            cv2.putText(f, f'{x:.2f}', (6, f.shape[0] - 8), 0, .5, (255, 255, 255), 1)
        while len(F) % col:
            F.append(np.zeros_like(F[0]))
        cv2.imwrite(f'{SALIDA}hoja_{k // (col * fil) + 1}.jpg', np.vstack([np.hstack(F[i:i + col]) for i in range(0, len(F), col)]), [1, 88])


def monta(salida='../cho-oyu.mp4', mbps='8.3'):
    """dos pasadas: la primera mide dónde hace falta detalle y la segunda reparte el peso sin llegar a los 100 MB"""
    falta = [i for i in range(N) if not os.path.exists(f'{FO}{i:05d}.jpg')]
    if falta:
        sys.exit(f'faltan {len(falta)} fotogramas: {falta[:8]}…')
    v = float(mbps)
    c = ['-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high', '-b:v', f'{v}M', '-maxrate', f'{3 * v:.1f}M', '-bufsize', f'{4 * v:.1f}M', '-x264-params', 'aq-mode=3:deblock=-1,-1', '-pix_fmt', 'yuv420p',
         '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-passlogfile', SALIDA + 'pasada']
    e = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(GU.FPS), '-i', FO + '%05d.jpg']
    subprocess.run(e + c + ['-pass', '1', '-an', '-f', 'null', '-'], check=True)
    subprocess.run(e + ['-i', SALIDA + 'musica.wav'] + c + ['-pass', '2', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', '-t', f'{N / GU.FPS:.3f}', salida], check=True)


if __name__ == '__main__':
    os.chdir(AQUI)
    os.makedirs(FO, exist_ok=True)
    q, r = (sys.argv[1] if len(sys.argv) > 1 else 'mira'), sys.argv[2:]
    if q == 'prepara':
        for t in (2.0, 12.0, 24.0, 40.0, 53.0, 60.0, 67.0, 79.0, 83.0):
            i = time.time()
            cuadro(t)
            print(t, round(time.time() - i, 1), 's', flush=True)
    elif q == 'mira':
        for t in map(float, r):
            i = time.time()
            guarda(cuadro(t), f'{SALIDA}f_{t:05.2f}.jpg', 92)
            print(t, round(time.time() - i, 2), 's', flush=True)
    elif q == 'chicos':
        for x in r[1:]:
            cv2.imwrite(f'{SALIDA}hoja/{x}.png', cv2.resize(np.clip(cuadro(float(x)), 0, 255)[..., ::-1].astype(np.uint8), (int(r[0]), int(r[0]) * 9 // 16), interpolation=cv2.INTER_AREA))
    elif q == 'hoja':
        hoja(*map(float, r[:3]))
    elif q == 'tramo':
        tramo(int(r[0]), int(r[1]))
    elif q == 'todo':
        todo(int(r[0]) if r else 4, *map(float, r[1:3]))
    elif q == 'monta':
        monta(*r)
