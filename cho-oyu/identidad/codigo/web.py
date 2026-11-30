#!/usr/bin/env python3
"""Componente CSS de las piezas (plantillas.css) a partir de plantillas.json, y copia de las piezas a la web.

    python3 web.py                      # escribe ../plantillas/plantillas.css
    python3 web.py ../../plantillas     # además copia piezas y CSS a la carpeta de la web (cho-oyu/plantillas)

Cada pieza es una clase `.pieza.<familia>-<variante>`:
  * las de proporción fija llevan su `aspect-ratio` y la imagen como fondo; su hijo `.pz` lleva el `padding` que
    deja el contenido dentro de la **zona segura**.  Va en el hijo y no en la pieza porque los % de padding se
    miden sobre el ancho del bloque contenedor: en el hijo, ese bloque es la pieza (en la pieza sería la columna
    entera).  Los % verticales también se miden sobre el ancho; por eso se escalan por alto/ancho;
  * las de 9 cortes (`_9`) usan `border-image` con su corte (el centro se repite en mosaico, `round`) y un
    padding fijo; sirven para bloques de cualquier tamaño.
Las imágenes están a 2x: el ancho de los bordes de `border-image` es la mitad del corte, por un factor de
compacidad (`COMPACTO`) para que los bordes no se coman los bloques estrechos.
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'plantillas')
COMPACTO = 0.42


def css(meta):
    out = ['/* Piezas de la identidad «Meseta» (Cho Oyu). Generado por codigo/web.py desde plantillas.json. */',
           '.pieza { position: relative; box-sizing: border-box; container-type: inline-size; }',
           '.pieza > .pz { box-sizing: border-box; height: 100%; }']
    for clave, m in sorted(meta.items()):
        cls = clave.replace('_', '-')
        W, H = m['ancho'], m['alto']
        z = m['zona']
        if m.get('nueve'):
            t, r, b, l = m['nueve']
            k = COMPACTO / m.get('escala', 2)
            # el borde y el padding encogen juntos en pantallas estrechas: el texto nunca pisa el canto roto
            bw = [round(v * k) for v in (t, r, b, l)]
            borde = ' '.join(f'clamp({round(v * .42)}px, {v / 9.2:.1f}vw, {v}px)' for v in bw)
            pad = ' '.join(f'clamp({round(v * .42 * f)}px, {v * f / 9.2:.1f}vw, {round(v * f)}px)'
                           for v, f in zip(bw, (0.92, 1.02, 0.98, 1.02)))
            out.append(f".pieza.{cls} {{ border: solid transparent; border-image: url({m['archivo']}) {t} {r} {b} {l} fill / "
                       f"{borde} / 0 round; padding: {pad}; }}")
        else:
            pt, pb = z[1] * H / W * 100, (1 - z[3]) * H / W * 100
            pl, pr = z[0] * 100, (1 - z[2]) * 100
            out.append(f".pieza.{cls} {{ aspect-ratio: {W} / {H}; background: url({m['archivo']}) center / 100% 100% no-repeat; }}\n"
                       f".pieza.{cls} > .pz {{ padding: {pt:.2f}% {pr:.2f}% {pb:.2f}% {pl:.2f}%; }}")
    return '\n'.join(out) + '\n'


def main():
    meta = json.load(open(os.path.join(SRC, 'plantillas.json')))
    texto = css(meta)
    open(os.path.join(SRC, 'plantillas.css'), 'w').write(texto)
    print('plantillas.css', len(meta), 'piezas')
    if len(sys.argv) > 1:
        dst = sys.argv[1]
        os.makedirs(dst, exist_ok=True)
        for m in meta.values():
            shutil.copy(os.path.join(SRC, m['archivo']), dst)
        shutil.copy(os.path.join(SRC, 'sastrugi_meseta_altura.png'), dst)
        open(os.path.join(dst, 'plantillas.css'), 'w').write(texto)
        print('copiado a', dst)


if __name__ == '__main__':
    main()
