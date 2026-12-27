"""pelicula.py — la película entera.

    python pelicula.py mira 14.2 76.9 …   fotogramas sueltos, con sus letras → salida/f_TT.TT.jpg
    python pelicula.py tramo 300 420      fotogramas seguidos → salida/fotogramas/00300.jpg …
    python pelicula.py todo [procesos] [escenas]   los 2 646, por tramos y a la vez (se salta los que ya estén)
    python pelicula.py monta              los junta con la música → shishapangma.mp4
"""
import os
import subprocess
import sys
import time

import cv2
import numpy as np

import guion as GU
import motor as MO
from motor import CACHE, SALIDA

FO = SALIDA + 'fotogramas/'
N = int(round(GU.TOTAL * GU.FPS))
_E = {}
#        qué módulo pinta cada rato: los relevos no siempre caen donde los compases del guion
TURNOS = [('lago', 0.0), ('diez', GU.VUELCO + 1.4), ('peine', 27.0), ('alud', 33.60), ('dos', 48.2), ('luces', 55.3), ('khata', GU.HILOS)]
MODULO = dict(lago='esc_lago.Lago', diez='esc_diez.Diez', peine='esc_peine.Peine', alud='esc_alud.Alud', dos='esc_dos.Dos', luces='esc_luces.Luces', khata='esc_khata.Khata')


def turno(t):
    return max(k for k, (n, a) in enumerate(TURNOS) if a <= t + 1e-6)


def escena(k):
    n = TURNOS[k][0]
    if n not in _E:
        _E.clear()                                                             # una escena a la vez: pesan
        import importlib
        m, c = MODULO[n].split('.')
        _E[n] = getattr(importlib.import_module(m), c)()
    return _E[n]


def foto(t, letras=True):
    """el fotograma del instante t, RGB float32"""
    e = escena(turno(t))
    im = MO.acaba(MO.reduce2(e.lienzo(t)), **(e.fuerza(t) if hasattr(e, 'fuerza') else {}))
    if not letras:
        return im
    import letras as LE
    return LE.pon(im, t, e)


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
    for k, (n, t0) in enumerate(TURNOS):
        if cuales and n not in cuales:
            continue
        a = int(np.ceil(t0 * GU.FPS - 1e-6))
        b = int(np.ceil(TURNOS[k + 1][1] * GU.FPS - 1e-6)) if k < len(TURNOS) - 1 else N
        p = max(1, round((b - a) / largo))
        q = np.linspace(a, b, p + 1).round().astype(int)
        o += [(int(q[j]), int(q[j + 1])) for j in range(p)]
    return o


def todo(n=4, cuales=None):
    from concurrent.futures import ThreadPoolExecutor
    i = time.time()

    def uno(ab):
        a, b = ab
        if all(os.path.exists(f'{FO}{j:05d}.jpg') for j in range(a, b)):
            return
        r = subprocess.run([sys.executable, os.path.abspath(__file__), 'tramo', str(a), str(b)], capture_output=True, text=True,
                           env=dict(os.environ, NUMBA_NUM_THREADS=os.environ.get('NUMBA_NUM_THREADS', '1'), OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1'))
        print(f'{a:5d}–{b:5d}  {(time.time() - i) / 60:5.1f} min', 'ok' if r.returncode == 0 else 'MAL ' + r.stderr[-400:], flush=True)
    with ThreadPoolExecutor(n) as p:
        list(p.map(uno, tramos(cuales=cuales)))


def monta(salida='../shishapangma.mp4', mbps='8.2'):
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
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(FO, exist_ok=True)
    q, r = sys.argv[1], sys.argv[2:]
    if q == 'mira':
        for t in map(float, r):
            i = time.time()
            guarda(foto(t), f'{SALIDA}f_{t:05.2f}.jpg', 92)
            print(t, round(time.time() - i, 2), 's', flush=True)
    elif q == 'tramo':
        tramo(int(r[0]), int(r[1]))
    elif q == 'todo':                                                          # todo 4 lago,diez
        todo(int(r[0]) if r else 4, r[1].split(',') if len(r) > 1 else None)
    elif q == 'monta':
        monta(*r)
