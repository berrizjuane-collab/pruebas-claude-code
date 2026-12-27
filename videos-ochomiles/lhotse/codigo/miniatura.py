"""miniatura.py — la imagen que resume la pieza: la pared que nadie mira, con su nombre puesto por el sol.

    python3 miniatura.py ../miniatura.jpg
"""
import sys

import letras as LE
import motor as MO
import pelicula as PE
from escenas.cierre import Cierre

SUBTITULO = 'Al fondo'


def miniatura(salida, t=84.6):
    e = Cierre()
    e.empieza(MO.lee_base('cierre'))
    im = MO.acaba(MO.reduce2(e.lienzo(t)), **e.fuerza(t))
    im = LE.Texto('frase', 0, 99, SUBTITULO, 902, 818, 'c', cuerpo=84).pon(im, 50)
    PE.guarda(im, salida, 93)


if __name__ == '__main__':
    miniatura(sys.argv[1] if len(sys.argv) > 1 else '../miniatura.jpg')
