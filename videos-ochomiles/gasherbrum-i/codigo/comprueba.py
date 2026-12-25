"""comprueba.py — cada texto del guion, contra el texto de la web cerrada (ochomiles-web/gasherbrum-i). Solo lee.   python comprueba.py"""
import html
import os
import re
import sys

from guion import TEXTOS

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'ochomiles-web', 'gasherbrum-i', 'index.html')
t = re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', open(WEB, encoding='utf8').read())
t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t))).replace('\u202f', ' ').replace('\xa0', ' ')
t = re.sub(r'\s+([,.»])', r'\1', re.sub(r'«\s+', '«', t))

#  empieza así en el guion        lo que lo sostiene en la web, palabra por palabra
PRUEBAS = {
    'Desde aquí no se ve.': ['Desde aquí no se ve'],
    '1856': ['Thomas George Montgomerie', 'divisa el Karakórum desde más de 200 km y numera sus cumbres'],
    'K5': ['Esta es la quinta'],
    '1892': ['casi no se deja ver desde el glaciar'],
    'Hidden Peak': ['Hidden Peak', 'el pico escondido', 'Conway'],
    'Gasherbrum': ['rgasha, «hermosa», y brum, «montaña»'],
    'Dos nombres': ['Dos nombres para la misma piedra, según quién mira'],
    '5 de julio de 1958': ['El 5 de julio, Pete Schoening y Andy Kauffman'],
    'La única primera': ['es la única cuya primera ascensión fue estadounidense'],
    'Sin oxígeno.': ['sin oxígeno, sin porteadores de altura y sin cuerdas fijas'],
    'Sin porteadores': ['sin oxígeno, sin porteadores de altura y sin cuerdas fijas'],
    'Sin cuerdas': ['sin oxígeno, sin porteadores de altura y sin cuerdas fijas'],
    '1975': ['1975 Estilo alpino El 10 de agosto, Reinhold Messner y Peter Habeler suben la cara noroeste en tres días, sin oxígeno, sin porteadores de altura y sin cuerdas fijas'],
    'Messner y Habeler': ['1975 · Messner y Habeler Dos personas, tres días'],
    '27 de julio de 1982': ['El 27 de julio, la francesa Marie-José Vallençant llega a la cumbre sin oxígeno'],
    'Sylvain Saudan': ['Ese mismo verano, Sylvain Saudan baja esquiando desde la cima hasta el campo base'],
    '9 de marzo de 2012': ['El 9 de marzo', 'La misma tarde'],
    'Adam Bielecki': ['Adam Bielecki y Janusz Gołąb', 'Mientras Bielecki y Gołąb bajaban de la primera invernal'],
    'Gerfried Göschl': ['Gerfried Göschl, Cedric Hählen y Nisar Hussain Sadpara seguían subiendo por una variante nueva de la vertiente sur'],
    'Los vieron': ['Los vieron cerca de la cima'],
    'Nunca se encontraron': ['Nunca se encontraron sus cuerpos'],
    'GASHERBRUM I': ['8 080'],
}
PROPIOS = {'En este cuadro': 'es literal: el relieve del monte está debajo de cada fotograma', 'Que no se vea': 'la idea de la pieza; no es un dato',
           'Llevas más de un minuto': 'cierto: a esa altura han pasado 75 segundos', 'Nunca estuvo escondida': 'la frase final; no es un dato'}

mal = 0
for a, b, s, d, _ in TEXTOS:
    k = next((k for k in PRUEBAS if s.startswith(k)), None)
    if k is None:
        p = next((v for q, v in PROPIOS.items() if s.startswith(q)), None)
        print('  --  ' if p else 'FALTA ', s, d, f'({p})' if p else '')
        mal += p is None
        continue
    f = [q for q in PRUEBAS[k] if q not in t]
    print('  ok  ' if not f else 'FALLA ', s, d, *(f'\n         no está en la web: {q}' for q in f))
    mal += bool(f)
print('todo coincide con la web' if not mal else f'{mal} por revisar')
sys.exit(bool(mal))
