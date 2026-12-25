"""miniatura.py — la imagen que resume la pieza: la montaña, atada a la espalda de quien la trajo.

    python miniatura.py ../miniatura.jpg     la miniatura
    python miniatura.py laminas              las dos ilustraciones de la propuesta, un paisaje y una con personas
"""
import sys

import capas as CA
import fondos as FO
import letras as LE
import motor as MO
import pelicula as PE

SUBTITULO = 'La montaña de la caravana'


def cuadro(t, e):
    return MO.acaba(MO.reduce2(e.lienzo(t)), **(e.fuerza(t) if hasattr(e, 'fuerza') else {}))


def miniatura(salida, t=10.86):
    import esc_anda as EA
    EA.Plantilla = lambda lineas, **k: CA.Plantilla([], **k)                    # aquí el nombre va en el cielo: la lona, limpia
    im = cuadro(t, EA.Anda())
    im = LE.Texto('titular', 0, 99, 'Gasherbrum II', 1836, 250, 'r', cuerpo=150, sombra=.62).pon(im, 50)
    im = LE.Texto('frase', 0, 99, SUBTITULO, 1832, 336, 'r', cuerpo=60).pon(im, 50)
    PE.guarda(im, salida, 93)


def laminas(carpeta='../propuesta/'):
    PE.guarda(MO.acaba(MO.reduce2(FO.cuadro('vuelta').astype(MO.F32))), carpeta + 'paisaje.jpg', 93)
    import esc_noche as EN
    PE.guarda(cuadro(31.4, EN.Noche()), carpeta + 'personas.jpg', 93)


if __name__ == '__main__':
    laminas() if sys.argv[1:2] == ['laminas'] else miniatura(sys.argv[1] if len(sys.argv) > 1 else '../miniatura.jpg')
