"""comprueba.py — cada texto y cada cifra de la pantalla, contra la web del Shishapangma (ochomiles-web/shishapangma/index.html), que es la única fuente.
La lista de nombres del principio se contrasta, además, con la fecha de la primera ascensión que da la web de cada montaña de la serie.

    python3 comprueba.py      → una línea por texto; termina con error si algo no está en la web
"""
import html
import os
import re
import sys

import guion as GU

WEBS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'ochomiles-web', '')


def limpio(s):
    s = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)\b.*?</\1>', ' ', s, flags=re.S)))
    s = re.sub(r'[\u00a0\u202f\u2009\u2007\s]+', ' ', s)
    return re.sub(r'\s+([.,;:»)])', r'\1', s).replace('« ', '«')


def lee(carpeta):
    return limpio(open(f'{WEBS}{carpeta}/index.html', encoding='utf-8').read()).lower()


# texto en pantalla → frases literales de la web que lo sostienen
PRUEBAS = {
    'El último de los catorce en ser escalado.': ['Es el último de los catorce ochomiles en ser escalado'],
    'El Tíbet estaba cerrado a los extranjeros.': ['Por eso fue el último en escalarse: el Tíbet estaba cerrado a los extranjeros'],
    'Paiku Tso · a unos 4 590 m': ['El Paiku Tso es un lago cerrado, sin salida al mar, a unos 4 590 m'],
    'Un lago sin salida al mar. Lo que llega, se queda.': ['un lago cerrado, sin salida al mar'],
    'Los drokpa, pastores nómadas, viven en tiendas negras de pelo de yak.': ['los drokpa, los pastores nómadas de la meseta, que viven en tiendas negras tejidas con pelo de yak'],
    '2 de mayo de 1964': ['1964 2 de mayo. Primera ascensión'],
    'Diez alpinistas de una expedición china llegan a la cima. Según Explorersweb, seis chinos y cuatro tibetanos.':
        ['El 2 de mayo llegó a la cima una cordada de diez alpinistas: según Explorersweb, seis chinos y cuatro tibetanos', 'la hizo una expedición china'],
    '18 de septiembre de 1987': ['el 18 de septiembre de 1987, Jerzy Kukuczka y Artur Hajzer'],
    'Con esta cima, Jerzy Kukuczka completa los catorce.': ['Con este cierra Kukuczka sus catorce ochomiles', 'el segundo hombre en subir los catorce'],
    '5 de octubre de 1999': ['1999 5 de octubre. Un alud sepulta'],
    'Un alud sepulta a Alex Lowe y a David Bridges. Conrad Anker sobrevive.': ['Un alud sepulta a Alex Lowe y a David Bridges', 'Conrad Anker sobrevive'],
    '27 de abril de 2016': ['2016 27 de abril. David Göttler y Ueli Steck'],
    'David Göttler y Ueli Steck los encuentran: el glaciar los había devuelto.': ['David Göttler y Ueli Steck', 'encuentran los cuerpos de Lowe y Bridges: el glaciar los había devuelto'],
    'Dos estadounidenses compiten por ser la primera de su país en subir los catorce. A las dos solo les falta este.':
        ['Las dos estadounidenses competían por ser la primera de su país en subir los catorce ochomiles; este era el último que les faltaba'],
    '7 de octubre de 2023': ['7 de octubre de 2023'],
    'Dos aludes barren la ruta.': ['Dos aludes barrieron la ruta'],
    'Anna Gutu': ['Murieron Anna Gutu y su guía Mingmar Sherpa'],
    'Mingmar Sherpa': ['Anna Gutu y su guía Mingmar Sherpa'],
    'Gina Marie Rzucidlo': ['y Gina Marie Rzucidlo y su guía Tenjen Lama Sherpa'],
    'Tenjen Lama Sherpa': ['Gina Marie Rzucidlo y su guía Tenjen Lama Sherpa'],
    'La khata, la seda blanca, se ofrece al llegar y al partir.': ['La khata, la seda blanca, se ofrece al llegar y al partir'],
    'Shishapangma': ['Shishapangma'],
    'La cresta sobre los pastos.': ['Toni Hagen leyó Shishapangma como pangma, «pradera», y shisha, «cresta» o «peine»: la cresta sobre los pastos'],
    '8 027 m': ['8 027 m · cima principal'],
}
# lo que es poema y no dato: tiene que estar dicho en el README
POEMA = ['Lo que llega, se queda']

# las catorce, en el orden en que se subieron: carpeta de su web y las palabras con que da la fecha
PRIMERAS = [
    ('Annapurna I', 'annapurna', '3 de junio de 1950', (1950, 6, 3)), ('Everest', 'everest', '29 de mayo de 1953', (1953, 5, 29)),
    ('Nanga Parbat', 'nanga-parbat', '3 de julio de 1953', (1953, 7, 3)), ('K2', 'k2', '31 de julio de 1954', (1954, 7, 31)),
    ('Cho Oyu', 'cho-oyu', '19 · X · 1954', (1954, 10, 19)), ('Makalu', 'makalu', '15 de mayo de 1955', (1955, 5, 15)),
    ('Kangchenjunga', 'kangchenjunga', '25 de mayo de 1955', (1955, 5, 25)), ('Manaslu', 'manaslu', '9 de mayo de 1956', (1956, 5, 9)),
    ('Lhotse', 'lhotse', '18 de mayo de 1956', (1956, 5, 18)), ('Gasherbrum II', 'gasherbrum-ii', '7 de julio de 1956', (1956, 7, 7)),
    ('Broad Peak', 'broad-peak', '9 de junio de 1957', (1957, 6, 9)), ('Gasherbrum I', 'gasherbrum-i', '1958 Primera ascensión El 5 de julio', (1958, 7, 5)),
    ('Dhaulagiri I', 'dhaulagiri', '1960 primera ascensión, 13 de mayo', (1960, 5, 13)), ('Shishapangma', 'shishapangma', '1964 primera ascensión, 2 de mayo', (1964, 5, 2)),
]


def nombres():
    """la lista tal como la pinta la primera escena, sin cargar el pintor"""
    s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'esc_lago.py'), encoding='utf-8').read()
    return [n for f in eval(re.search(r'^FILAS = (.+)$', s, re.M)[1]) for n in f]


if __name__ == '__main__':
    mal = 0
    web = lee('shishapangma')
    for e, a, b, x in GU.TEXTOS:
        x = x.replace('\n', ' ')
        fr = PRUEBAS.get(x)
        no = ['(sin prueba)'] if fr is None else [f for f in fr if limpio(f).lower() not in web]
        mal += bool(no)
        print('MAL ' if no else 'bien', f'{x[:80]:80s}', f'no está: {no}' if no else '← «' + '» · «'.join(fr)[:110] + '»')
    todo = ' '.join(t[3] for t in GU.TEXTOS)
    if re.search(r'5 ?6[02]0|18 ?km|km²|8 ?008', todo):                         # altitudes y marchas que la propia web pone en duda, y la otra cima
        print('MAL  sale una cifra que había que dejar fuera'); mal += 1

    print('\nla lista, por orden de primera ascensión')
    if nombres() != [p[0] for p in PRIMERAS]:
        print('MAL  la lista pintada no es esta:', nombres()); mal += 1
    if [p[3] for p in PRIMERAS] != sorted(p[3] for p in PRIMERAS):
        print('MAL  las fechas no van en orden'); mal += 1
    for n, c, f, _ in PRIMERAS:
        ok = f.lower() in lee(c)
        mal += not ok
        print('bien' if ok else 'MAL ', f'{n:14s} «{f}» en la web de {c}')

    leame = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'README.md')
    s = re.sub(r'\s+', ' ', open(leame, encoding='utf-8').read()).lower() if os.path.exists(leame) else ''
    for f in POEMA:
        if f.lower() not in s:
            print(f'MAL  «{f}» no es un dato y el README no lo dice'); mal += 1
    print('\ntodo sale de las webs' if not mal else f'\n{mal} cosas por revisar')
    sys.exit(bool(mal))
