"""comprueba.py — cada texto y cada cifra de la pantalla, contra la web del Cho Oyu (ochomiles-web/cho-oyu/index.html), que es la única fuente.

    python3 comprueba.py      → una línea por texto; termina con error si algo no está en la web
"""
import html
import os
import re
import sys

import guion as GU

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'ochomiles-web', 'cho-oyu', 'index.html')


def limpio(s):
    s = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)\b.*?</\1>', ' ', s, flags=re.S)))
    s = re.sub(r'[\u00a0\u202f\u2009\u2007\s]+', ' ', s)
    return re.sub(r'\s+([.,;:»)])', r'\1', s).replace('« ', '«')


web = limpio(open(WEB, encoding='utf-8').read())
esta = lambda f: limpio(f).lower() in web.lower()

# texto en pantalla → frases literales de la web que lo sostienen. 
PRUEBAS = {
    'CHO OYU': ['Cho Oyu'],
    '8 188 m': ['8 188 m'],
    'Se traduce casi siempre como «la Diosa Turquesa».': ['Se traduce casi siempre como «la Diosa Turquesa»'],
    'CRUZA LA SAL': ['el paso de la sal', 'Por él cruzaban'],
    'Nangpa La · 5 716 m': ['Nangpa La', '5 716 m'],
    'Hacia el sur, a lomos de yak, la sal y la lana de la meseta.': ['a lomos de yak la sal y la lana de la meseta', 'caravanas de yaks hacia el sur, con sal y lana'],
    'De vuelta, el grano de los valles.': ['y el grano de los valles del sur'],
    'CRUZA UN PUEBLO': ['los clanes sherpas cruzan desde el Kham', 'fundaron el pueblo sherpa'],
    'Según su tradición oral, por aquí bajaron del Kham los cuatro clanes que fundaron el pueblo sherpa.': ['según su tradición oral, bajaron del Kham', 'los cuatro clanes que fundaron el pueblo sherpa'],
    'siglos XV–XVI': ['entre los siglos XV y XVI'],
    'Primavera de 1952': ['En la primavera de 1952'],
    'Una barrera de hielo. Hillary y Lowe se dan la vuelta.': ['Edmund Hillary y George Lowe', 'una barrera de hielo', 'se dieron la vuelta'],
    '«Casi una sensación de vergüenza por habernos dejado vencer tan fácilmente.»': ['«Casi una sensación de vergüenza por habernos dejado vencer tan fácilmente»'],
    'Otoño de 1954 · unos 7 000 m': ['En el otoño de 1954, a unos 7 000 m'],
    'Una tormenta rasga las tiendas. A Herbert Tichy se le congelan las manos.': ['una tormenta rasgó las tiendas', 'a Herbert Tichy se le congelaron las manos'],
    'Pasang Dawa Lama y Angnima Sherpa se las calientan entre los muslos.': ['Pasang Dawa Lama y Angnima Sherpa se las calentaron entre los muslos'],
    'EL CALOR TAMBIÉN CRUZA': ['se las calentaron entre los muslos'],
    'Pasang baja a por víveres. Los suizos están cerca.': ['bajó a por víveres', 'los suizos estaban cerca'],
    'Vuelve desde Marlung por el Nangpa La en tres días.': ['volvió desde Marlung por el Nangpa La en tres días'],
    '19 de octubre de 1954 · 15 h': ['19 · X · 1954 · 15 h'],
    'Tichy, Jöchler y Pasang Dawa Lama cruzan la meseta de la cima.': ['Herbert Tichy, Sepp Jöchler y Pasang Dawa Lama', 'La meseta cimera es tan ancha que hay que cruzarla hasta el borde del este'],
    'Y en el borde, de pronto…': ['el borde del este', 'de pronto'],
    '30 de septiembre de 2006 · hacia las 10:30': ['30 de septiembre de 2006', 'Hacia las 10:30'],
    'Unos 75 refugiados tibetanos cruzan el paso.': ['un grupo de unos 75 refugiados tibetanos que cruzaban el paso'],
    'La policía armada china abre fuego.': ['la policía armada china abrió fuego'],
    'Kelsang Namtso': ['Murió Kelsang Namtso'],
    'Muere Kelsang Namtso, monja, de 17 años.': ['Murió Kelsang Namtso, monja, de 17 años'],
    '…aparece el Everest.': ['de pronto, aparece el Everest'],
    'EL OTRO LADO': ['un collado de hielo entre el Tíbet y el valle de Thame'],
}

if __name__ == '__main__':
    mal = 0
    for e, a, b, x in GU.TEXTOS:
        x = x.replace('\n', ' ')
        if e == 'credito':                                  # el aviso de licencia del relieve, no un dato de la web
            continue
        fr = PRUEBAS.get(x)
        no = ['(sin prueba)'] if fr is None else [f for f in fr if not esta(f)]
        mal += bool(no)
        print('MAL ' if no else 'bien', f'{x[:84]:84s}', f'no está: {no}' if no else '← «' + '» · «'.join(fr)[:120] + '»')
    print('todo sale de la web' if not mal else f'{mal} cosas por revisar')
    sys.exit(bool(mal))
