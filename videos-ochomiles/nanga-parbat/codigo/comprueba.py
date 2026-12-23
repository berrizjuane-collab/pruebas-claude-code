"""comprueba.py — cada texto que sale en pantalla, contra el texto de la web cerrada (ochomiles-web/nanga-parbat). Solo lee.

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
#  cada texto en pantalla, con las filas de DATOS en que se apoya (su principio basta)
APOYO = {
    'Nanga Parbat': ['nanga, desnuda; parvata'],
    'Cuentan que en sus nieves': ['las peri viven'],
    'y que en la cumbre hay': ['un castillo de cristal'],
    'nanga, desnuda': ['nanga, desnuda; parvata'],
    '4600 metros': ['4600 m de pared', 'la nieve no se sostiene'],
    '1895.': ['1895: Mummery', '1895: nunca'],
    '1934.': ['1934: Gaylay'],
    '1937.': ['1937: dieciséis'],
    'Treinta y un muertos': ['treinta y uno antes'],
    '3 de julio de 1953.': ['3 de julio de 1953', 'su compañero se queda atrás'],
    'Sin oxígeno.': ['sin cuerda', 'llega al anochecer'],
    'Arriba deja el piolet': ['deja el piolet arriba'],
    'Sin tienda.': ['sin tienda ni saco'],
    'Contó después': ['sintió a su lado'],
    'Cuarenta y seis años': ['el piolet volvió 46'],
    'El glaciar devolvió': ['2005: el glaciar', 'donde Reinhold siempre dijo'],
    '2018.': ['2018: suben de noche'],
    'A Tomek': ['2018: a Tomek'],
    'La montaña desnuda': ['el cierre'],
}
mal = 0
for g, w in DATOS:
    ok = w in t
    mal += not ok
    print('✓' if ok else '✗', g, '' if ok else f'   ← no está así en la web: «{w}»')
from guion import TEXTOS  # noqa: E402

usados = []
for _, _, x in TEXTOS:
    k = [q for q in APOYO if x.startswith(q)]
    filas = [d for q in k for f in APOYO[q] for d in DATOS if d[0].startswith(f)]
    usados += k
    falta = [c for c in re.findall(r'\d+', x) if not any(c in d[1] or c in d[0] for d in filas)]
    ok = bool(filas) and not falta and len(filas) == sum(len(APOYO[q]) for q in k)
    mal += not ok
    print('✓' if ok else '✗', 'en pantalla:', x, '' if ok else f'   ← sin apoyo {falta or ""}')
mal += sorted(usados) != sorted(APOYO)
try:
    from trazos31 import treintayuno
    n = len(treintayuno()['cnt'])
    ok = n == 31 == 3 + 10 + 16 + 2
    mal += not ok
    print('✓' if ok else '✗', f'el último cuadro tiene {n} trazos')
except FileNotFoundError:
    print('·', 'los trazos del último cuadro se cuentan cuando existe salida/montaje/prado.pkl (python3 laminas.py)')
print(f'{len(TEXTOS)} textos en pantalla y {len(DATOS)} datos · {mal} problemas')
print(f'suma de 1895, 1934, 1937 y 1950: 3 + 10 + 16 + 2 = {3 + 10 + 16 + 2}')
sys.exit(1 if mal else 0)
