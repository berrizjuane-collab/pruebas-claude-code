"""video.py — recorre los cuadros sobre el mismo lienzo y los graba.

    python3 video.py fin [cuadros…]                → solo el lienzo con que acaba cada uno, que es donde empieza el siguiente
    python3 video.py escena cinco                  → salida/montaje/cinco.mkv
    python3 video.py mira cinco 22 23.5 …          → solo esos segundos del video, en una hoja (salida/montaje/cinco_mira.jpg)
    python3 video.py junta ../chogori.mp4          → el video entero, con la música
"""
import os
import subprocess
import sys
import time

import cv2
import numpy as np

import escenas as E
import letras
from guion import DURACION, FPS, ORDEN, corte
from motor import H, MONT, W, Estudio, sacude


def abre(k):
    e = Estudio()
    i = ORDEN.index(k)
    if i:
        e.abre(os.path.join(MONT, ORDEN[i - 1] + '_fin.npz'))
    return E.ESCENAS[k](e)


def recorre(k, quiero=None):
    """pinta el cuadro entero; quiero: solo esos fotogramas se revelan"""
    a, b = corte(k)
    s = abre(k)
    print(f'{k}: fotogramas {a}–{b}', flush=True)
    let = [x for x in letras.todos() if x.b + .5 > a / FPS and x.a - .2 < b / FPS]
    t_, antes = time.time(), -99.0
    for f in range(a, b):
        t = f / FPS
        if quiero is None or f in quiero:
            s.paso(antes, t)
            antes = t
            im = sacude(s.est.foto(s.encima(t)), s.golpe(t))
            for x in let:
                im = x.pon(im, t)
            yield f, np.clip(im + .5, 0, 255).astype(np.uint8)
        if quiero is None and (f - a) % 30 == 29:
            print(f'  {f - a + 1}/{b - a} · {(time.time() - t_) / (f - a + 1):.2f} s por fotograma', flush=True)


def junta(sale, mbps=8.2):
    """une los cuadros, pone la música y cierra el archivo por debajo de 100 MB"""
    lista = os.path.join(MONT, 'lista.txt')
    with open(lista, 'w') as h:
        h.writelines(f"file '{os.path.abspath(os.path.join(MONT, k + '.mkv'))}'\n" for k in ORDEN)
    x = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lista]
    c = ['-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high', '-b:v', f'{mbps}M', '-maxrate', f'{2.6 * mbps}M', '-bufsize', f'{4 * mbps}M', '-x264-params', 'aq-mode=3:deblock=-1,-1',
         '-pix_fmt', 'yuv420p', '-r', str(FPS), '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-passlogfile', os.path.join(MONT, 'pasada')]
    subprocess.run(x + c + ['-pass', '1', '-an', '-f', 'null', '/dev/null'], check=True)
    subprocess.run(x + ['-i', os.path.join(MONT, '..', 'musica.wav')] + c + ['-pass', '2', '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '256k', '-t', str(DURACION), '-movflags', '+faststart',
                   '-metadata', 'title=K2, la montaña sin nombre', '-metadata', 'language=spa', '-metadata', 'comment=' + letras.ATRIBUCION, sale], check=True)


if __name__ == '__main__':
    if sys.argv[1] == 'escena':
        k = sys.argv[2]
        o = os.path.join(MONT, k + '.mkv')
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '9', '-preset', 'ultrafast', '-g', '15',
                              '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-pix_fmt', 'yuv420p', o + '.tmp.mkv'], stdin=subprocess.PIPE)
        for _, im in recorre(k):
            p.stdin.write(im.tobytes())
        p.stdin.close()
        assert p.wait() == 0
        os.replace(o + '.tmp.mkv', o)
        print('fin', flush=True)
    elif sys.argv[1] == 'fin':                                           # solo el lienzo final de cada cuadro, sin revelar fotogramas
        for k in sys.argv[2:] or ORDEN:
            t_ = time.time()
            s = abre(k)
            s.paso(-99.0, (corte(k)[1] - 1) / FPS)
            s.est.guarda(os.path.join(MONT, k + '_fin.npz'))
            print(f'{k} · {time.time() - t_:.0f} s', flush=True)
    elif sys.argv[1] == 'junta':
        junta(sys.argv[2])
    elif sys.argv[1] == 'mira':
        k = sys.argv[2]
        q = {round(float(x) * FPS) for x in sys.argv[3:]}
        v = []
        for f, im in recorre(k, q):
            cv2.imwrite(os.path.join(MONT, f'{k}_{f:04d}.png'), im[..., ::-1])
            v.append(cv2.resize(im, (800, 450), interpolation=cv2.INTER_AREA))
        while len(v) % 2:
            v.append(v[0] * 0)
        cv2.imwrite(os.path.join(MONT, k + '_mira.jpg'), np.vstack([np.hstack(v[i:i + 2]) for i in range(0, len(v), 2)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
