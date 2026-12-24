"""montaje.py — lo último: juntar imagen y música, y la miniatura.

    python montaje.py une ../manaslu.mp4             muda.mp4 + musica.wav → H.264 en dos pasadas + AAC, por debajo de 100 MB
    python montaje.py miniatura ../miniatura.jpg
"""
import os
import subprocess
import sys

import cv2
import numpy as np

from pelicula import A_, H, W, SAL, TINTA, PIZARRA, Letrero, mixc

VIDEO, AUDIO = 8000, 320                                                       # kb/s de media: 88 s caben en unos 92 MB; en los giros sube a unos 50


def une(sal):
    ent = ['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{SAL}/muda.mp4']
    x = ['-c:v', 'libx264', '-preset', 'slower', '-tune', 'film', '-b:v', f'{VIDEO}k', '-maxrate', '40000k', '-bufsize', '40000k', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.2', '-refs', '4', '-g', '60',
         '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-passlogfile', f'{SAL}/pasada']
    subprocess.run(ent + x + ['-pass', '1', '-an', '-f', 'null', '-'], check=True)
    subprocess.run(ent + ['-i', f'{SAL}/musica.wav', '-map', '0:v', '-map', '1:a'] + x + ['-pass', '2', '-c:a', 'aac', '-b:a', f'{AUDIO}k', '-ar', '48000', '-movflags', '+faststart', '-metadata', 'title=Manaslu · la vuelta', sal], check=True)


def miniatura(sal):
    """las dos puntas de oro, el muro y la palma que dice que no: los dos cuadros en uno"""
    f = A_['img', 'samagaon_f'].copy()
    g, m = A_['img', 'vecinos'], A_['m', 'vecinos']['hilos'][0]
    a = np.clip(cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.0), 0, 1)
    M = np.array([[1.0, 0, 640], [0, 1.0, 0]])
    a, g = cv2.warpAffine(a, M, (W, H)), cv2.warpAffine(g, M, (W, H))
    so = cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, 26], [0, 1, 14]]), (W, H)), (0, 0), 26)[..., None]
    f = f * (1 - .38 * so * (1 - a[..., None]))
    f = f + (g - f) * a[..., None]
    z = A_['marco', 0][2]
    le = Letrero(560, [('MANASLU', 'M', 176, 486, TINTA, .09), ('La montaña del espíritu', 'i', 66, 580, PIZARRA, .01)], 'c', 4)
    f = le.pon(f.astype(np.float32), 0.0, 1.0, (z - z.min()) / (z.max() - z.min()), .45, (222, 219, 208))
    bo, vi, di, fo = A_['marco', 0]
    f = mixc(f, fo, bo) * (1 - vi)[..., None]
    cv2.imwrite(sal, np.clip(f, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == '__main__':
    {'une': une, 'miniatura': miniatura}[sys.argv[1]](sys.argv[2])
