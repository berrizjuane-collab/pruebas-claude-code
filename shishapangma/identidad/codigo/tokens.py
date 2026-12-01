#!/usr/bin/env python3
"""Tokens de la identidad «Paiku» (Shishapangma): una sola fuente (este archivo) para tokens.json y tokens.css,
con los contrastes WCAG de las parejas de color que usa la web.

    python3 tokens.py <carpeta_identidad>
"""
import os
import sys
import json

T = {
    'nombre': 'Paiku · Shishapangma',
    'color': {
        'lago':          {'valor': '#0E2A5C', 'uso': 'fondo: el Paiku Tso hondo'},
        'lago-2':        {'valor': '#12336D', 'uso': 'superficies y bandas sobre el lago'},
        'noche':         {'valor': '#091833', 'uso': 'noche sobre el lago: barra, pies de lámina, bloques'},
        'hielo':         {'valor': '#071A40', 'uso': 'fondo de las losas de hielo (fichas y datos)'},
        'khata':         {'valor': '#F2F0EA', 'uso': 'la seda de las ofrendas: texto sobre oscuro y fondo de las citas'},
        'khata-sombra':  {'valor': '#C9CCD6', 'uso': 'texto secundario sobre oscuro'},
        'tinta':         {'valor': '#13254D', 'uso': 'texto sobre khata'},
        'pangden':       {'valor': '#C23B7C', 'uso': 'magenta del pangden: capitulares, el campo actual, la ruta (tamaños grandes)'},
        'pangden-texto': {'valor': '#F08DBB', 'uso': 'magenta legible sobre el lago: enlaces y rótulos pequeños'},
        'lungta':        {'valor': '#5C8FE0', 'uso': 'azul de las banderas: cotas, reflejos, líneas'},
        'lungta-texto':  {'valor': '#A4C2F4', 'uso': 'azul legible sobre el lago: datos en DM Mono'},
        'yak':           {'valor': '#2B2321', 'uso': 'pelo de yak: el fondo de la tienda negra'},
        'lana':          {'valor': '#D8CAB4', 'uso': 'lana cruda: puntadas, cuerdas, líneas cálidas'},
        'estepa':        {'valor': '#B4AA80', 'uso': 'la meseta seca: datos de la meseta, acento secundario'},
    },
    'fuente': {
        'titulo': {'valor': "'Gloock', 'Piazzolla', Georgia, serif", 'uso': 'títulos y cifras grandes: corte de piedra mani'},
        'texto':  {'valor': "'Piazzolla', Georgia, 'Times New Roman', serif", 'uso': 'texto de lectura: 400, 600 y cursiva 400'},
        'datos':  {'valor': "'DM Mono', ui-monospace, 'SFMono-Regular', Menlo, monospace", 'uso': 'cotas, coordenadas, fichas, rótulos'},
    },
    'tamano': {
        'xs':  'clamp(0.74rem, 0.70rem + 0.15vw, 0.82rem)',
        's':   'clamp(0.88rem, 0.84rem + 0.2vw, 0.97rem)',
        'm':   'clamp(1.02rem, 0.96rem + 0.3vw, 1.15rem)',
        'l':   'clamp(1.35rem, 1.12rem + 1.0vw, 1.80rem)',
        'xl':  'clamp(1.90rem, 1.35rem + 2.6vw, 3.20rem)',
        'xxl': 'clamp(2.80rem, 1.60rem + 5.6vw, 6.20rem)',
        'cifra': 'clamp(2.20rem, 1.40rem + 4.0vw, 4.40rem)',
    },
    'interlineado': {'texto': '1.72', 'titulo': '1.02', 'datos': '1.45'},
    'espacio': {'1': '4px', '2': '8px', '3': '12px', '4': '16px', '5': '24px', '6': '32px', '7': '48px', '8': '64px', '9': '96px'},
    'radio': {'chip': '999px', 'rotulo': '3px'},
    'sombra': {
        'bloque': '0 24px 36px -14px rgba(2,8,26,.65)',
        'texto-sobre-lamina': '0 1px 2px rgba(2,8,26,.7), 0 0 18px rgba(2,8,26,.45)',
    },
    'movimiento': {
        'suave': 'cubic-bezier(.22,.7,.2,1)',
        'ola': 'cubic-bezier(.45,.05,.25,1)',
        'corto': '240ms', 'medio': '600ms', 'largo': '1400ms',
    },
}

PAREJAS = [('khata', 'lago'), ('khata', 'noche'), ('khata', 'hielo'), ('khata', 'yak'), ('khata-sombra', 'lago'),
           ('tinta', 'khata'), ('lago', 'khata'), ('pangden', 'khata'), ('pangden', 'lago'), ('pangden-texto', 'lago'),
           ('pangden-texto', 'yak'), ('lungta', 'lago'), ('lungta-texto', 'lago'), ('lungta-texto', 'hielo'),
           ('estepa', 'lago'), ('lana', 'yak')]


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contraste(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def escribir(d):
    os.makedirs(d, exist_ok=True)
    C = T['color']
    T['contraste'] = []
    for f, b in PAREJAS:
        r = contraste(C[f]['valor'], C[b]['valor'])
        nivel = 'AAA' if r >= 7 else 'AA' if r >= 4.5 else 'AA grande' if r >= 3 else 'decorativo'
        T['contraste'].append({'texto': f, 'fondo': b, 'ratio': round(r, 2), 'nivel': nivel})
    json.dump(T, open(os.path.join(d, 'tokens.json'), 'w'), ensure_ascii=False, indent=1)
    L = ['/* Tokens de la identidad «Paiku» (Shishapangma). Generado por codigo/tokens.py: no editar a mano. */',
         ':root {', '  color-scheme: dark;']
    for g in ('color', 'fuente'):
        for k, v in T[g].items():
            L.append(f'  --{g}-{k}: {v["valor"]};  /* {v["uso"]} */')
    for g in ('tamano', 'interlineado', 'espacio', 'radio', 'sombra', 'movimiento'):
        for k, v in T[g].items():
            L.append(f'  --{g}-{k}: {v};')
    L.append('}')
    open(os.path.join(d, 'tokens.css'), 'w').write('\n'.join(L) + '\n')
    for c in T['contraste']:
        print(f"  {c['texto']:14s} sobre {c['fondo']:8s} {c['ratio']:5.2f}  {c['nivel']}")
    print('tokens.json, tokens.css')


if __name__ == '__main__':
    escribir(sys.argv[1] if len(sys.argv) > 1 else '..')
