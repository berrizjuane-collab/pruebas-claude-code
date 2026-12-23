"""video.py — recorre las escenas sobre el mismo lienzo y las graba.

    python3 video.py escena cuenco              → salida/montaje/cuenco.mkv y el lienzo tal como queda
    python3 video.py mira cuenco 1.0 2.0 …      → solo esos segundos, en una hoja (salida/montaje/cuenco_mira.jpg)
    python3 video.py fin [escenas…]             → solo el lienzo con que acaba cada una, que es donde empieza la siguiente
    python3 video.py junta ../annapurna.mp4     → el video entero, con la música
"""
import os
import pickle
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
    s = E.ESCENAS[k](e)
    s.propios = [v for v in s.vuelos if isinstance(v, E.Viento)]
    if i:                                                                # la nieve que estaba en el aire no se corta: termina su vuelo aquí
        with open(os.path.join(MONT, ORDEN[i - 1] + '_aire.pkl'), 'rb') as h:
            s.vuelos[:0] = [v.sigue(corte(k)[0] / FPS, T[k][0]) for v in pickle.load(h)]
    return s


def cierra(k, s):
    """lo que hereda la escena siguiente: el lienzo y lo que quede en el aire (en segundos del video)"""
    s.est.guarda(os.path.join(MONT, k + '_fin.npz'))
    aire(k, s)


def aire(k, s):
    o = os.path.join(MONT, k + '_aire.pkl')
    with open(o + '.tmp', 'wb') as h:
        pickle.dump([v.sigue(1e9, -T[k][0]) for v in s.propios], h)
    os.replace(o + '.tmp', o)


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
        cierra(k, s)


def junta(sale, mbps=8.0):
    """une las escenas, pone la música y cierra el archivo por debajo de 100 MB"""
    lista = os.path.join(MONT, 'lista.txt')
    with open(lista, 'w') as h:
        h.writelines(f"file '{os.path.abspath(os.path.join(MONT, k + '.mkv'))}'\n" for k in ORDEN)
    x = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lista]
    c = ['-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high', '-b:v', f'{mbps}M', '-maxrate', f'{2.6 * mbps}M', '-bufsize', f'{4 * mbps}M', '-x264-params', 'aq-mode=3:deblock=-1,-1',
         '-pix_fmt', 'yuv420p', '-r', str(FPS), '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-passlogfile', os.path.join(MONT, 'pasada')]
    subprocess.run(x + c + ['-pass', '1', '-an', '-f', 'null', '/dev/null'], check=True)
    subprocess.run(x + ['-i', os.path.join(MONT, '..', 'musica.wav')] + c + ['-pass', '2', '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '256k', '-t', str(DURACION), '-movflags', '+faststart',
                   '-metadata', 'title=Annapurna, la diosa de la abundancia', '-metadata', 'language=spa', '-metadata', 'comment=' + letras.ATRIBUCION, sale], check=True)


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
    elif sys.argv[1] == 'fin':                                           # solo el lienzo final de cada escena, sin revelar fotogramas
        for k in sys.argv[2:] or ORDEN:
            s = abre(k)
            s.paso(-99.0, 99.0)
            cierra(k, s)
            print(k, flush=True)
    elif sys.argv[1] == 'junta':
        junta(sys.argv[2])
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
