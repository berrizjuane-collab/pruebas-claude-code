"""video.py — recorre las escenas sobre el mismo lienzo y las graba.

    python3 video.py escena cuenco              → salida/montaje/cuenco.mkv y el lienzo tal como queda
    python3 video.py mira cuenco 1.0 2.0 …      → solo esos segundos, en una hoja (salida/montaje/cuenco_mira.jpg)
    python3 video.py junta ../salida/annapurna.mp4
"""
import os
import subprocess
import sys
import time

import cv2
import numpy as np

import escenas as E
import letras
from guion import DURACION, ESCENAS, FPS, T
from motor import H, MONT, W, Estudio

ORDEN = [e[0] for e in ESCENAS]


def corte(k):
    """fotogramas [a, b) que pinta cada escena: desde que empieza a moverse hasta que empieza la siguiente"""
    i = ORDEN.index(k)
    f = lambda j: round((T[ORDEN[j]][0] - E.ESCENAS[ORDEN[j]].ant) * FPS) if ORDEN[j] in E.ESCENAS else round(T[ORDEN[j]][0] * FPS)
    return max(0, f(i)), (f(i + 1) if i + 1 < len(ORDEN) else round(DURACION * FPS))


def abre(k):
    e = Estudio()
    i = ORDEN.index(k)
    if i:
        e.abre(os.path.join(MONT, ORDEN[i - 1] + '_fin.npz'))
    return E.ESCENAS[k](e)


def recorre(k, quiero=None, graba=None):
    """pinta la escena entera; quiero: solo esos fotogramas se revelan"""
    a, b = corte(k)
    s, t0 = abre(k), T[k][0]
    print(f'{k}: fotogramas {a}–{b}', flush=True)
    let = [x for x in letras.todos() if x.b + 0.5 > a / FPS and x.a - 0.2 < b / FPS]
    t_ = time.time()
    antes = -99.0
    for f in range(a, b):
        t = f / FPS - t0
        if quiero is None or f in quiero:
            s.paso(antes, t)
            antes = t
            im = s.est.foto(s.encima(t))
            for x in let:
                im = x.pon(im, f / FPS)
            yield f, np.clip(im + 0.5, 0, 255).astype(np.uint8)
        if quiero is None and (f - a) % 30 == 29:
            print(f'  {f - a + 1}/{b - a} · {(time.time() - t_) / (f - a + 1):.2f} s por fotograma', flush=True)
    s.paso(antes, 99.0)
    if quiero is None or os.environ.get('FIN'):
        s.est.guarda(os.path.join(MONT, k + '_fin.npz'))


if __name__ == '__main__':
    if sys.argv[1] == 'escena':
        k = sys.argv[2]
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '9', '-preset', 'ultrafast', '-g', '15',
                              '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-pix_fmt', 'yuv420p', os.path.join(MONT, k + '.mkv')], stdin=subprocess.PIPE)
        for _, im in recorre(k):
            p.stdin.write(im.tobytes())
        p.stdin.close()
        p.wait()
        print('fin', flush=True)
    elif sys.argv[1] == 'mira':
        k = sys.argv[2]
        q = sorted({round((T[k][0] + float(x)) * FPS) for x in sys.argv[3:]})
        v = []
        for f, im in recorre(k, set(q)):
            cv2.imwrite(os.path.join(MONT, f'{k}_{f:04d}.png'), im[..., ::-1])
            v.append(cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA))
        while len(v) % 2:
            v.append(v[0] * 0)
        cv2.imwrite(os.path.join(MONT, k + '_mira.jpg'), np.vstack([np.hstack(v[i:i + 2]) for i in range(0, len(v), 2)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
