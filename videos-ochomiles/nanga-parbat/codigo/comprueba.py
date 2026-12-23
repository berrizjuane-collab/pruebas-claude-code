"""comprueba.py — cada dato que saldrá en pantalla, contra el texto de la web cerrada (ochomiles-web/nanga-parbat). Solo lee.

    python3 comprueba.py
"""
import html
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(AQUI, '..', '..', '..', 'ochomiles-web', 'nanga-parbat', 'index.html')
t = re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', open(WEB, encoding='utf8').read())
t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t))).replace(' ,', ',').replace(' .', '.')

#  lo que dice el guion                                             lo que dice la web
DATOS = [
    ('«el prado de cuento» (Märchenwiese)',                         'lo bautizaron Märchenwiese, «el prado de cuento»'),
    ('las peri viven en sus nieves',                                'peri viven en sus nieves'),
    ('un castillo de cristal en la cumbre (relato)',                'un viejo relato de la región habla incluso de un castillo de cristal en la cumbre'),
    ('nanga, desnuda; parvata, montaña',                            'nanga, desnuda; parvata, montaña'),
    ('8126 m',                                                      '8126 m · novena del mundo'),
    ('4600 m de pared, la más alta del mundo',                      '4600 de pared en la cara Rupal, la más alta del mundo'),
    ('la nieve no se sostiene',                                     'tan empinada que la nieve no se sostiene'),
    ('1895: Mummery, Ragobir Thapa y Goman Singh',                  'desaparece con dos gurkhas, Ragobir Thapa y Goman Singh'),
    ('1895: nunca se les volvió a ver',                             'Nunca se les volvió a ver'),
    ('1934: Gaylay pudo bajar y no quiso',                          'El sherpa Gaylay pudo bajar y no quiso: se quedó con Willy Merkl'),
    ('1937: dieciséis, mientras duermen',                           'mientras duermen: siete alemanes, entre ellos el jefe, Karl Wien, y nueve sherpas'),
    ('treinta y uno antes de la primera ascensión',                 'treinta y un muertos antes de su primera ascensión'),
    ('3 de julio de 1953, Hermann Buhl, en solitario',              '3 de julio de 1953 · Hermann Buhl, en solitario'),
    ('su compañero se queda atrás',                                 'Su compañero Otto Kempter se queda atrás'),
    ('llega al anochecer, sin oxígeno embotellado',                 'llega arriba al anochecer, sin oxígeno embotellado'),
    ('sin cuerda',                                                  'Ni cuerda ni oxígeno'),
    ('deja el piolet arriba, como prueba',                          'Buhl dejó su piolet arriba, como prueba'),
    ('sin tienda ni saco, de pie, agarrado a la roca',              'Sin tienda ni saco, Buhl pasó la noche de pie en una repisa, agarrado a la roca'),
    ('cerca de los 8000 m',                                         'se le hizo de noche cerca de los 8000 m'),
    ('sintió a su lado a un compañero invisible',                   'sintió a su lado a un compañero invisible'),
    ('cuarenta y una horas',                                        'cuarenta y una horas después de haber salido'),
    ('el piolet volvió 46 años después, a su viuda',                'Cuarenta y seis años después lo encontró una expedición japonesa, que se lo devolvió a su viuda'),
    ('1970: Günther muere al pie de la cara',                       'Al pie de la cara, Günther muere en un alud'),
    ('2005: el glaciar devuelve a Günther',                         'En 2005 el glaciar del Diamir devolvió los restos de Günther Messner'),
    ('donde Reinhold siempre dijo',                                 'Estaban donde Reinhold siempre dijo'),
    ('2018: suben de noche más de mil metros',                      'suben de noche más de mil metros para rescatar a Revol'),
    ('2018: a Tomek no se le pudo alcanzar',                        'A Tomek no se le pudo alcanzar'),
    ('unos 7 mm al año',                                            'siete milímetros al año'),
    ('el cierre',                                                   'La montaña desnuda también desnuda a quien la sube'),
]
mal = 0
for g, w in DATOS:
    ok = w in t
    mal += not ok
    print('✓' if ok else '✗', g, '' if ok else f'   ← no está así en la web: «{w}»')
print(f'suma de 1895, 1934, 1937 y 1950: 3 + 10 + 16 + 2 = {3 + 10 + 16 + 2}')
sys.exit(1 if mal else 0)
