"""video.py — junta los tramos, escribe los textos, pone la música y codifica.

    python3 video.py tramos [TRAMO…]          pinta los fotogramas de cada tramo (los que falten) en cache/tramos/
    python3 video.py monta SALIDA.mp4         textos + música + H.264 en dos pasadas, por debajo de 100 MB
    python3 video.py codifica SALIDA.mp4      solo lo último de lo anterior: música + H.264, desde el maestro que ya haya
    python3 video.py miniatura SALIDA.jpg      el cuerpo de la montaña, con su nombre
    python3 video.py boceto SALIDA.mp4 [cada]  versión pequeña para mirar el movimiento: 960 × 540 y uno de cada N fotogramas
"""
import os
import subprocess
import sys
import time

import cv2
import numpy as np

import coreografia as C
import textos as X
from guion import DURACION, FPS

AQUI = os.path.dirname(os.path.abspath(__file__))
TRA = os.path.join(AQUI, 'cache', 'tramos')
MUS = os.path.join(AQUI, 'cache', 'musica.wav')
KBPS = 8300                                                                     # 89,5 s → unos 93 MB de imagen
# Las imágenes completas del H.264 renuevan de golpe el grano del pincel, y en una escena quieta eso se ve como un latido cada dos segundos.
# Por eso no van a intervalos: caen en mitad de las transiciones, donde todo se mueve.
CLAVES = (4.4, 7.2, 10.5, 14.0, 18.6, 22.5, 25.9, 35.9, 43.6, 45.5, 48.4, 53.8, 61.5, 64.1, 71.2, 81.2)
RGB = ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', str(FPS)]
BT709 = ['-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']


def tramos(cuales):
    os.makedirs(TRA, exist_ok=True)
    for n in cuales or [t[0] for t in C.TRAMOS]:
        r = os.path.join(TRA, n + '.mkv')
        if os.path.exists(r):
            continue
        t = time.time()
        subprocess.run([sys.executable, '-W', 'ignore', os.path.join(AQUI, 'coreografia.py'), 'tramo', n, r[:-4] + '_.mkv'], check=True)
        os.replace(r[:-4] + '_.mkv', r)                                         # si se corta a medias, no cuenta como hecho
        print(f'{n}: {len(C.cuadros_de(n))} fotogramas, {time.time() - t:.0f} s', flush=True)


def lee(ruta):
    p = subprocess.Popen(['ffmpeg', '-v', 'quiet', '-i', ruta, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(1920 * 1080 * 3)
        if len(b) < 1920 * 1080 * 3:
            break
        yield np.frombuffer(b, np.uint8).reshape(1080, 1920, 3)
    p.wait()


def con_textos():
    """todos los fotogramas, en orden, con sus textos; comprueba que no falte ni sobre ninguno"""
    f = 0
    for n, _, _ in C.TRAMOS:
        k = 0
        for im in lee(os.path.join(TRA, n + '.mkv')):
            yield X.pinta(im.astype(np.float32), f / FPS)
            f, k = f + 1, k + 1
        assert k == len(C.cuadros_de(n)), f'{n}: {k} fotogramas de {len(C.cuadros_de(n))}'
    assert f == round(DURACION * FPS), f


def monta(sal):
    mae = os.path.join(TRA, 'maestro.mkv')
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', *RGB, '-i', '-', '-c:v', 'libx264rgb', '-preset', 'veryfast', '-qp', '8', mae], stdin=subprocess.PIPE)
    r = np.random.default_rng(3)
    ru = [(r.random((1080, 1920, 3)) - .5).astype(np.float32) for _ in range(4)]     # tramado: los oscuros no hacen escalones al pasar a 8 bits
    for i, im in enumerate(con_textos()):
        ff.stdin.write(np.clip(np.round(im + ru[i % 4]), 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close()
    assert ff.wait() == 0
    codifica(sal)


def codifica(sal):
    mae = os.path.join(TRA, 'maestro.mkv')
    x = ['-c:v', 'libx264', '-preset', 'slower', '-profile:v', 'high', '-b:v', f'{KBPS}k', '-maxrate', '20M', '-bufsize', '30M', '-x264-params', 'aq-mode=3:aq-strength=0.8:deblock=-1,-1:keyint=330:scenecut=0:ipratio=1.2:pbratio=1.15:no-dct-decimate=1', '-force_key_frames', ','.join(f'{t:.3f}' for t in CLAVES), *BT709]
    log = os.path.join(TRA, 'pasada')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', mae, *x, '-pass', '1', '-passlogfile', log, '-an', '-f', 'null', '-'], check=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', mae, '-i', MUS, *x, '-pass', '2', '-passlogfile', log, '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-movflags', '+faststart', '-metadata', 'title=Chomolungma · La ofrenda', sal], check=True)


def boceto(sal, cada=3, desde=0.0, hasta=DURACION):
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '960x540', '-r', str(FPS / cada), '-i', '-', '-ss', str(desde), '-i', MUS, '-c:v', 'libx264', '-crf', '23', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', sal], stdin=subprocess.PIPE)
    os.makedirs(os.path.join(TRA, 'b'), exist_ok=True)
    for n, a, b in C.TRAMOS:
        en = None
        for f in C.cuadros_de(n):
            if f % cada or not desde <= f / FPS < hasta:
                continue
            r = os.path.join(TRA, 'b', f'{f:04d}.jpg')
            if not os.path.exists(r):
                en = en or getattr(C, n)()
                cv2.imwrite(r, C.fotograma(en, f / FPS).astype(np.uint8)[..., ::-1], [1, 95])
            im = X.pinta(cv2.imread(r)[..., ::-1].astype(np.float32), f / FPS)
            ff.stdin.write(cv2.resize(np.clip(im, 0, 255), (960, 540), interpolation=cv2.INTER_AREA).astype(np.uint8).tobytes())
        for k in (C.q, C.vivo_de, C.mapas):
            if en:
                k.cache_clear()
        print(n, flush=True)
    ff.stdin.close()
    ff.wait()


def miniatura(sal):
    t = 24.45
    im = C.fotograma(C.cuerpo(), t)
    r = lambda txt, f, cu, esp, y: dict(renglones=((txt, f, cu, esp, 0),), x=110, y=y, ancla='i', color=(242, 237, 226), en=0, sale=99)
    im = X.pinta(im.astype(np.float32), 9.0, [r('Chomolungma', 'Gotu', 226, 0, 268), dict(r('La ofrenda · 8\u2009848,86 m', 'Mukta-Regular', 72, 1, 382), calma=.2)])
    cv2.imwrite(sal, np.clip(im, 0, 255).astype(np.uint8)[..., ::-1], [1, 94])


if __name__ == '__main__':
    if sys.argv[1] == 'tramos':
        tramos(sys.argv[2:])
    elif sys.argv[1] == 'monta':
        monta(sys.argv[2])
    elif sys.argv[1] == 'codifica':
        codifica(sys.argv[2])
    elif sys.argv[1] == 'miniatura':
        miniatura(sys.argv[2])
    else:
        boceto(sys.argv[2], *(int(a) for a in sys.argv[3:4]))
