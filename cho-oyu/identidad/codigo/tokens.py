#!/usr/bin/env python3
"""Tokens de la identidad «Meseta» (Cho Oyu): una sola fuente (este archivo) para tokens.json y tokens.css, con los
contrastes WCAG de las parejas de color que usa la web.

    python3 tokens.py <carpeta_identidad>
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from distancias import contraste, mas_cercano, serie   # noqa: E402

T = {
    'nombre': 'Meseta · Cho Oyu',
    'firma': 'el horizonte real visto desde la cima (horizonte_cima.json) como barra de avance: un punto cruza la '
             'meseta hasta el borde donde aparece el Everest',
    'color': {
        'sombra-del-hielo': {'valor': '#0B2621', 'uso': 'fondo: la noche verde azulada del hielo; texto sobre nieve, sal y turquesa'},
        'grieta':           {'valor': '#12382F', 'uso': 'bloques y superficies sobre el fondo'},
        'abismo':           {'valor': '#071A16', 'uso': 'barra, pies de lámina, el fondo más hondo'},
        'nieve':            {'valor': '#DCEFE5', 'uso': 'texto sobre el fondo; la nieve de la meseta'},
        'nieve-tenue':      {'valor': '#9CB9AE', 'uso': 'texto secundario sobre el fondo'},
        'diosa-turquesa':   {'valor': '#6FDCC6', 'uso': 'acento: la cota del momento, enlaces, el punto del horizonte'},
        'caliza':           {'valor': '#D7DEA6', 'uso': 'cotas, filetes y la franja de la banda amarilla'},
        'cobalto':          {'valor': '#0A4F6E', 'uso': 'el cielo de ocho mil: franjas y degradados'},
    },
    'fuente': {
        'titulo': {'valor': "'Unbounded', 'Arial Black', sans-serif", 'uso': 'títulos y cifras grandes: ancha como la meseta (400, 600, 800)'},
        'texto':  {'valor': "'Literata', Georgia, 'Times New Roman', serif", 'uso': 'texto de lectura: 400, 600 y cursiva 400'},
        'cotas':  {'valor': "'Red Hat Mono', ui-monospace, 'SFMono-Regular', Menlo, monospace", 'uso': 'cotas, coordenadas, fichas, rótulos'},
    },
    'tamano': {
        'xs':  'clamp(0.74rem, 0.70rem + 0.15vw, 0.82rem)',
        's':   'clamp(0.88rem, 0.84rem + 0.2vw, 0.97rem)',
        'm':   'clamp(1.02rem, 0.96rem + 0.3vw, 1.15rem)',
        'l':   'clamp(1.30rem, 1.10rem + 0.9vw, 1.70rem)',
        'xl':  'clamp(1.80rem, 1.30rem + 2.4vw, 3.00rem)',
        'xxl': 'clamp(2.60rem, 1.40rem + 5.8vw, 6.40rem)',
        'cifra': 'clamp(2.40rem, 1.40rem + 4.6vw, 5.20rem)',
    },
    'interlineado': {'texto': '1.68', 'titulo': '1.0', 'cotas': '1.45'},
    'espacio': {'1': '4px', '2': '8px', '3': '12px', '4': '16px', '5': '24px', '6': '32px', '7': '48px', '8': '64px', '9': '96px'},
    'radio': {'chip': '999px', 'rotulo': '3px', 'bloque': '6px'},
    'sombra': {
        'bloque': '0 26px 40px -16px rgba(2,12,10,.7)',
        'texto-sobre-lamina': '0 1px 2px rgba(2,12,10,.75), 0 0 20px rgba(2,12,10,.5)',
    },
    'movimiento': {
        'suave': 'cubic-bezier(.22,.7,.2,1)',
        'viento': 'cubic-bezier(.6,.02,.25,1)',
        'grieta': 'cubic-bezier(.3,1.25,.5,1)',
        'corto': '240ms', 'medio': '700ms', 'largo': '1600ms',
    },
}

PAREJAS = [('nieve', 'sombra-del-hielo'), ('nieve', 'grieta'), ('nieve', 'abismo'), ('nieve', 'cobalto'),
           ('nieve-tenue', 'sombra-del-hielo'), ('diosa-turquesa', 'sombra-del-hielo'), ('diosa-turquesa', 'grieta'),
           ('caliza', 'sombra-del-hielo'), ('caliza', 'grieta'), ('sombra-del-hielo', 'nieve'),
           ('sombra-del-hielo', 'diosa-turquesa'), ('sombra-del-hielo', 'caliza')]


def main(dst):
    t = dict(T)
    t['contraste'] = [dict(texto=a, fondo=b, ratio=round(contraste(T['color'][a]['valor'], T['color'][b]['valor']), 2))
                      for a, b in PAREJAS]
    S = serie()
    t['distancia_serie'] = {k: round(mas_cercano(v['valor'], S)[0], 1) for k, v in T['color'].items()}
    json.dump(t, open(os.path.join(dst, 'tokens.json'), 'w'), indent=1, ensure_ascii=False)
    css = ['/* Identidad «Meseta» del Cho Oyu. Generado por codigo/tokens.py: no editar a mano. */', ':root {']
    for k, v in T['color'].items():
        css.append(f"  --color-{k}: {v['valor']};  /* {v['uso']} */")
    for k, v in T['fuente'].items():
        css.append(f"  --fuente-{k}: {v['valor']};")
    for k, v in T['tamano'].items():
        css.append(f'  --tam-{k}: {v};')
    for k, v in T['interlineado'].items():
        css.append(f'  --interlineado-{k}: {v};')
    for k, v in T['espacio'].items():
        css.append(f'  --esp-{k}: {v};')
    for k, v in T['radio'].items():
        css.append(f'  --radio-{k}: {v};')
    for k, v in T['sombra'].items():
        css.append(f'  --sombra-{k}: {v};')
    for k, v in T['movimiento'].items():
        css.append(f'  --mov-{k}: {v};')
    css.append('  color-scheme: dark;')
    css.append('}')
    open(os.path.join(dst, 'tokens.css'), 'w').write('\n'.join(css) + '\n')
    for c in t['contraste']:
        print(f"{c['texto']:18s} sobre {c['fondo']:18s} {c['ratio']}:1")
    print('distancias a la serie', t['distancia_serie'])


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
