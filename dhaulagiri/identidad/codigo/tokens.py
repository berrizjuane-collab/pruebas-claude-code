#!/usr/bin/env python3
"""Tokens de la identidad «Thak Khola»: una sola fuente (este archivo) para tokens.json y tokens.css.

    python3 tokens.py <carpeta_identidad>
"""
import os
import sys
import json

T = {
    'nombre': 'Thak Khola · Dhaulagiri I',
    'color': {
        'humo':          {'valor': '#1E1917', 'uso': 'fondo: humo de enebro de las cocinas thakalis'},
        'humo-2':        {'valor': '#2A2321', 'uso': 'superficie oscura, bandas'},
        'cal':           {'valor': '#EEE8DD', 'uso': 'cal de Marpha: letreros claros y texto sobre oscuro'},
        'cal-sombra':    {'valor': '#D8D0C2', 'uso': 'texto secundario sobre oscuro'},
        'hollin':        {'valor': '#2B2320', 'uso': 'texto sobre cal'},
        'rojo':          {'valor': '#A8322C', 'uso': 'rojo de chorten: acento, títulos, la ruta (solo tamaños grandes sobre oscuro)'},
        'rojo-texto':    {'valor': '#E08A80', 'uso': 'rojo legible sobre humo (enlaces, rótulos pequeños)'},
        'pizarra':       {'valor': '#45505C', 'uso': 'pizarra de tejado: marcos, tercera franja del chorten'},
        'manzano':       {'valor': '#86963F', 'uso': 'acento secundario: datos del valle'},
        'yak':           {'valor': '#8A7B6E', 'uso': 'lana de yak: líneas, cuerdas, texto terciario'},
        'madera':        {'valor': '#7A6A5E', 'uso': 'madera curtida de los letreros sin pintar'},
        'oxido':         {'valor': '#8A4A2C', 'uso': 'óxido de los clavos'},
        'pizarra-menu':  {'valor': '#2B3035', 'uso': 'pizarra del menú del lodge'},
        'tiza':          {'valor': '#E9E6DE', 'uso': 'tiza sobre la pizarra del menú'},
    },
    'fuente': {
        'titulo': {'valor': "'Yatra One', 'Martel', Georgia, serif", 'uso': 'títulos: pincel grueso, latín y devanagari'},
        'texto':  {'valor': "'Martel', Georgia, 'Times New Roman', serif", 'uso': 'texto de lectura (400 y 700)'},
        'mano':   {'valor': "'Kalam', 'Segoe Print', cursive", 'uso': 'notas a mano: menús, tiza, cuaderno'},
    },
    'tamano': {
        'xs':  'clamp(0.74rem, 0.70rem + 0.15vw, 0.82rem)',
        's':   'clamp(0.86rem, 0.82rem + 0.2vw, 0.95rem)',
        'm':   'clamp(1.00rem, 0.95rem + 0.3vw, 1.12rem)',
        'l':   'clamp(1.30rem, 1.10rem + 0.9vw, 1.70rem)',
        'xl':  'clamp(1.80rem, 1.30rem + 2.4vw, 3.00rem)',
        'xxl': 'clamp(2.60rem, 1.60rem + 5.0vw, 5.40rem)',
        'cifra': 'clamp(2.20rem, 1.40rem + 4.0vw, 4.60rem)',
    },
    'interlineado': {'texto': '1.78', 'titulo': '1.04', 'mano': '1.35'},
    'espacio': {'1': '4px', '2': '8px', '3': '12px', '4': '16px', '5': '24px', '6': '32px', '7': '48px', '8': '64px', '9': '96px'},
    'radio': {'tabla': '6px', 'chip': '999px'},
    'sombra': {
        'letrero': '0 22px 34px -12px rgba(0,0,0,.55)',
        'texto-sobre-lamina': '0 1px 2px rgba(0,0,0,.65), 0 0 18px rgba(0,0,0,.35)',
    },
    'movimiento': {
        'suave': 'cubic-bezier(.22,.7,.2,1)',
        'balanceo': 'cubic-bezier(.36,.07,.19,.97)',
        'corto': '240ms', 'medio': '600ms', 'largo': '1200ms',
    },
}


def css_var(grupo, k):
    return f'--{grupo}-{k}'


def escribir(d):
    os.makedirs(d, exist_ok=True)
    json.dump(T, open(os.path.join(d, 'tokens.json'), 'w'), ensure_ascii=False, indent=1)
    L = ['/* Tokens de la identidad «Thak Khola» (Dhaulagiri I). Generado por codigo/tokens.py: no editar a mano. */',
         ':root {', '  color-scheme: dark;']
    for g in ('color', 'fuente'):
        for k, v in T[g].items():
            L.append(f'  {css_var(g, k)}: {v["valor"]};  /* {v["uso"]} */')
    for g in ('tamano', 'interlineado', 'espacio', 'radio', 'sombra', 'movimiento'):
        for k, v in T[g].items():
            L.append(f'  {css_var(g, k)}: {v};')
    L.append('}')
    open(os.path.join(d, 'tokens.css'), 'w').write('\n'.join(L) + '\n')
    print('tokens.json, tokens.css')


if __name__ == '__main__':
    escribir(sys.argv[1] if len(sys.argv) > 1 else '..')
