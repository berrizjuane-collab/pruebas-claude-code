"""video.py — recorre las escenas sobre el mismo lienzo y las graba.

    python3 video.py escena luces               → salida/montaje/luces.mkv y el lienzo tal como queda
    python3 video.py mira luces 1.0 2.0 …       → solo esos segundos de la pieza, en una hoja (salida/montaje/luces_mira.jpg)
    python3 video.py fin [escenas…]             → solo el lienzo con que acaba cada una, que es donde empieza la siguiente
    python3 video.py miniatura ../miniatura.jpg
    python3 video.py junta ../kangchenjunga.mp4 → el video entero, con la música
"""
import os
import subprocess
import sys
import time

import cv2
import numpy as np

import escenas as E
import letras
from guion import DURACION, FPS
from motor import H, MONT, W, Estudio

ORDEN = list(E.ESCENAS)


def corte(k):
    """fotogramas [a, b) que pinta cada escena"""
    i = ORDEN.index(k)
    return round(E.ESCENAS[k].entra * FPS), (round(E.ESCENAS[ORDEN[i + 1]].entra * FPS) if i + 1 < len(ORDEN) else round(DURACION * FPS))


def abre(k):
    e, i = Estudio(), ORDEN.index(k)
    if i and not E.ESCENAS[k].desde_cero:
        f = os.path.join(MONT, ORDEN[i - 1] + '_fin.npz')
        e.abre(f if os.path.exists(f) or not os.environ.get('PRUEBA') else os.path.join(MONT, 'luces_fin.npz'))
    else:
        e.nuevo()
    return E.ESCENAS[k](e)


def recorre(k, quiero=None):
    a, b = corte(k)
    s = abre(k)
    print(f'{k}: fotogramas {a}–{b}', flush=True)
    let = [x for x in letras.todos() if x.b + 0.9 > a / FPS and x.a - 0.2 < b / FPS]
    t_, antes = time.time(), a / FPS - 1e-3 if a else -99.0
    for f in range(a, b):
        t = f / FPS
        if quiero is None or f in quiero:
            s.paso(antes, t)
            antes = t
            im = s.foto(t)
            for x in let:
                im = x.pon(im, t)
            yield f, np.clip(im + 0.5, 0, 255).astype(np.uint8)
        if quiero is None and (f - a) % 30 == 29:
            print(f'  {f - a + 1}/{b - a} · {(time.time() - t_) / (f - a + 1):.2f} s por fotograma', flush=True)
    if quiero is None:
        s.paso(antes, b / FPS - 1e-3)
        s.cierra()
        s.est.guarda(os.path.join(MONT, k + '_fin.npz'))


def junta(sale, mbps=8.0):
    """une las escenas, pone la música y cierra el archivo por debajo de 100 MB"""
    for k, q in zip(ORDEN, ORDEN[1:]):                                   # una escena grabada antes que el lienzo del que parte daría un salto en la costura
        z = [cv2.VideoCapture(os.path.join(MONT, x + '.mkv')) for x in (k, q)]
        n = [int(v.get(cv2.CAP_PROP_FRAME_COUNT)) for v in z]
        assert n == [b - a for a, b in map(corte, (k, q))], f'{k}/{q}: faltan fotogramas ({n})'
        z[0].set(cv2.CAP_PROP_POS_FRAMES, n[0] - 13)
        u = [z[0].read()[1].astype(float) for _ in range(13)] + [z[1].read()[1].astype(float)]
        *antes, d = [np.abs(x - y).mean() for x, y in zip(u, u[1:])]
        tope = max(3.0, 1.35 * max(antes))                               # si alguien se está moviendo, lo normal es que también se mueva en la costura
        print(f'costura {k} → {q}: {d:.2f} (hasta {tope:.1f})')
        assert d < tope, f'la costura {k} → {q} salta ({d:.2f})'
    lista = os.path.join(MONT, 'lista.txt')
    with open(lista, 'w') as h:
        h.writelines(f"file '{os.path.abspath(os.path.join(MONT, k + '.mkv'))}'\n" for k in ORDEN)
    x = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lista]
    c = ['-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high', '-b:v', f'{mbps}M', '-maxrate', f'{2.6 * mbps}M', '-bufsize', f'{4 * mbps}M', '-x264-params', 'aq-mode=3:deblock=-1,-1',
         '-pix_fmt', 'yuv420p', '-r', str(FPS), '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-passlogfile', os.path.join(MONT, 'pasada')]
    subprocess.run(x + c + ['-pass', '1', '-an', '-f', 'null', '/dev/null'], check=True)
    subprocess.run(x + ['-i', os.path.join(MONT, '..', 'musica.wav')] + c + ['-pass', '2', '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '256k', '-t', str(DURACION), '-movflags', '+faststart',
                   '-metadata', 'title=Kangchenjunga, la palabra guardada', '-metadata', 'language=spa', '-metadata', 'comment=' + letras.ATRIBUCION, sale], check=True)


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
            a, b = corte(k)
            s.paso(a / FPS - 1e-3 if a else -99.0, b / FPS - 1e-3)
            s.cierra()
            s.est.guarda(os.path.join(MONT, k + '_fin.npz'))
            print(k, flush=True)
    elif sys.argv[1] == 'miniatura':                                     # el cuadro de la parada, con el nombre de la montaña
        from base import blur
        im = np.array(list(recorre('parada', {round(74.0 * FPS)}))[0][1], np.float32)
        x = letras.Texto(0, 9, 1010, 190, [('Kangchenjunga', 'e600', 118, None, 88), ('La palabra guardada', 'e500', 58, letras.ORO, 0)], velo=.35, seed=50)
        im = cv2.resize(x.pon(im, 5.0), (1280, 720), interpolation=cv2.INTER_AREA)
        cv2.imwrite(sys.argv[2], np.clip(im, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    elif sys.argv[1] == 'junta':
        junta(sys.argv[2])
    elif sys.argv[1] == 'mira':
        k = sys.argv[2]
        q = sorted({round(float(x) * FPS) for x in sys.argv[3:]})
        v = []
        for f, im in recorre(k, set(q)):
            cv2.imwrite(os.path.join(MONT, f'{k}_{f:04d}.png'), im[..., ::-1])
            v.append(cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA))
        while len(v) % 2:
            v.append(v[0] * 0)
        cv2.imwrite(os.path.join(MONT, k + '_mira.jpg'), np.vstack([np.hstack(v[i:i + 2]) for i in range(0, len(v), 2)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
