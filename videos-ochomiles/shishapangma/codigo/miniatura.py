"""miniatura.py — la imagen que resume la pieza: arriba y abajo, por fin, lo mismo.

    python3 miniatura.py ../miniatura.jpg
"""
import sys

import letras as LE
import pelicula as PE

SUBTITULO = 'Sin salida al mar'


def miniatura(salida, t=84.5):
    im = PE.foto(t, letras=False)
    im = LE.Texto('titular', 0, 99, 'Shishapangma', 104, 214).pon(im, 50)
    im = LE.Texto('frase', 0, 99, SUBTITULO, 114, 304, cuerpo=66).pon(im, 50)
    PE.guarda(im, salida, 93)


if __name__ == '__main__':
    miniatura(sys.argv[1] if len(sys.argv) > 1 else '../miniatura.jpg')
