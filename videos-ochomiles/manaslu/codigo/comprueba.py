"""comprueba.py — cada texto del guion, contra el texto de la web cerrada (ochomiles-web/manaslu). Solo lee.   python comprueba.py"""
import html
import os
import re
import sys

from guion import TEXTOS

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'ochomiles-web', 'manaslu', 'index.html')
t = re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', open(WEB, encoding='utf8').read())
t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t))).replace(' ,', ',').replace(' .', '.')

#  empieza así en el guion        lo que lo sostiene en la web, palabra por palabra
PRUEBAS = {
    'MANASLU · La montaña': ['MANASLU', 'La montaña del espíritu'],
    'Manasa: en sánscrito': ['«Manasa: en sánscrito, la mente, el espíritu.'],
    'Las piedras, siempre': ['La costumbre manda dejarlos siempre a la derecha y caminar en el sentido de las agujas del reloj'],
    'Los nubri': ['Los nubri, el pueblo de lengua y tradición tibetanas', 'la tienen por morada de Pungyen, su deidad protectora'],
    '1954.': ['En 1954 los vecinos de Sama y sus lamas les cerraron el paso'],
    'Culpaban': ['culpaban a la expedición anterior de una avalancha y de epidemias de viruela'],
    '9 de mayo de 1956': ['Toshio Imanishi y Gyalzen Norbu, el 9 de mayo'],
    'Valor y esperanza': ['La ascensión dio valor y esperanza a un Japón desmoralizado por la derrota en la Segunda Guerra Mundial'],
    '25 de abril de 1972': ['a las dos de la tarde del 25 de abril', 'En el descenso estalló una ventisca', 'La tormenta de 1972'],
    'Franz Jäger': ['Jäger nunca apareció', 'su compañero Franz Jäger'],
    'Andi Schlick': ['Andi Schlick, que salió a buscarlo, murió esa noche'],
    '4 de mayo de 1974': ['El 4 de mayo, Naoko Nakaseko, Masako Uchida y Mieko Mori'],
    'Por primera vez': ['por primera vez, mujeres en la cima de un ochomil'],
    '23 de septiembre de 2012': ['Hacia las 4:45 del 23 de septiembre de 2012 un serac se desprendió sobre el Campo 3 y murieron once personas'],
    'Glen Plake': ['El esquiador Glen Plake', 'Se detuvo dentro del saco, dentro de la tienda y con el frontal encendido'],
    'MANASLU · 8163': ['8 163 m'],
    'Durante décadas': ['Durante décadas, casi todos se detuvieron en una antecima'],
    'De 35 alpinistas': ['6 de 35 alpinistas de los catorce ochomiles estudiados por Jurgalski pisaron la cima verdadera'],
    'La montaña lleva': ['La montaña lleva el nombre de lo que no se ve.'],
}
PROPIOS = {'Si creíste de buena fe': 'la pregunta de la pieza; no es un dato'}

mal = 0
for a, b, s in TEXTOS:
    k = next((k for k in PRUEBAS if s.startswith(k)), None)
    if k is None:
        p = next((v for q, v in PROPIOS.items() if s.startswith(q)), None)
        print('  --  ' if p else 'FALTA ', s, f'({p})' if p else '')
        mal += p is None
        continue
    f = [q for q in PRUEBAS[k] if q not in t.replace('\u202f', ' ').replace('\xa0', ' ')]
    print('  ok  ' if not f else 'FALLA ', s, *(f'\n         no está en la web: {q}' for q in f))
    mal += bool(f)
print('todo coincide con la web' if not mal else f'{mal} por revisar')
sys.exit(bool(mal))
