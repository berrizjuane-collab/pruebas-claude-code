"""comprueba.py — cada texto y cada cifra de la pantalla, contra la web del Gasherbrum II (ochomiles-web/gasherbrum-ii/index.html), que es la única fuente.

    python3 comprueba.py      → una línea por texto; termina con error si algo no está en la web
"""
import html
import os
import re
import sys

import guion as GU

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'ochomiles-web', 'gasherbrum-ii', 'index.html')


def limpio(s):
    s = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)\b.*?</\1>', ' ', s, flags=re.S)))
    s = re.sub(r'[\u00a0\u202f\u2009\u2007\s]+', ' ', s)
    return re.sub(r'\s+([.,;:»)])', r'\1', s).replace('« ', '«')


web = limpio(open(WEB, encoding='utf-8').read())
esta = lambda f: limpio(f).lower() in web.lower()

# texto en pantalla → frases literales de la web que lo sostienen
PRUEBAS = {
    'GASHERBRUM II': ['Gasherbrum II'],
    '8 035 M': ['8 035'],
    'Todo lo que hay en el campo base ha subido a la espalda de un porteador balti.': ['Todo lo que hay en el campo base', 'ha subido a la espalda de un porteador balti'],
    'Cada porteador carga unos 25 kilos.': ['Cada porteador carga unos 25 kilos'],
    'Cada carga lleva su número. La montaña, también: K4, 1856.': ['Cada carga lleva su número', '1856', 'K4', 'numera desde muy lejos las cumbres del Karakórum. Esta es la cuarta'],
    'Unos ocho días de marcha, casi todos sobre los 63 km del glaciar del Baltoro.': ['unos ocho días de marcha, casi todos sobre los 63 km del glaciar del Baltoro'],
    'Al caer la noche suelen juntarse a cantar. El ritmo lo marcan los bidones vacíos.': ['al caer la noche, los porteadores suelen juntarse a cantar', 'marcar el ritmo golpeando los bidones vacíos'],
    '7 de julio de 1956': ['7 de julio de 1956'],
    'Fritz Moravec, Josef Larch y Hans Willenpart llegan a la cima tras una noche de vivac.': ['Fritz Moravec', 'Josef Larch', 'Hans Willenpart', 'vivac'],
    '12 de agosto de 1975': ['12 de agosto de 1975'],
    'Halina Krüger-Syrokomska y Anna Okopińska': ['Halina Krüger-Syrokomska', 'Anna Okopińska'],
    'El primer ochomil subido por una cordada solo de mujeres.': ['el primer ochomil subido por una cordada solo de mujeres'],
    '2 de febrero de 2011, 11:28': ['2011 Invierno El 2 de febrero, a las 11:28'],
    'Simone Moro, Denis Urubko y Cory Richards. La primera invernal de un ochomil de Pakistán.': ['Simone Moro', 'Denis Urubko', 'Cory Richards', 'Es la primera ascensión invernal de un ochomil de Pakistán'],
    'Al bajar hacia el campo base, un alud los arrastra unos 150 metros.': ['Al bajar hacia el campo base, un alud los arrastra', 'los arrastró unos 150 metros'],
    'Moro logra liberarse y saca de la nieve a los otros dos.': ['logró liberarse y sacó de la nieve a Denis Urubko y a Cory Richards'],
    'SOLTANDO LOS AMARRES': ['Soltando los amarres'],
    'Dejan la carga, recogen su paga y emprenden la vuelta hacia Askole.': ['dejan la carga, recogen su paga y emprenden la vuelta hacia Askole'],
    'Ninguna expedición llega sola.': ['Ninguna expedición llega sola al Gasherbrum II'],
}

if __name__ == '__main__':
    mal = 0
    for e, a, b, x in GU.TEXTOS:
        x = x.replace('\n', ' ')
        fr = PRUEBAS.get(x)
        no = ['(sin prueba)'] if fr is None else [f for f in fr if not esta(f)]
        mal += bool(no)
        print('MAL ' if no else 'bien', f'{x[:80]:80s}', f'no está: {no}' if no else '← «' + '» · «'.join(fr)[:110] + '»')
    todo = ' '.join(t[3] for t in GU.TEXTOS)
    if re.search(r'5 ?120|5 ?030', todo):                  # las webs del G I y del G II dan altitudes distintas para el mismo campo base
        print('MAL  sale la altitud del campo base'); mal += 1
    print('todo sale de la web' if not mal else f'{mal} cosas por revisar')
    sys.exit(bool(mal))
