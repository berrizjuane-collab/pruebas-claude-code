"""comprueba.py — cada texto que sale en pantalla, contra el texto de la web cerrada (ochomiles-web/kangchenjunga). Solo lee.

    python3 comprueba.py
"""
import html
import os
import re
import sys

from guion import TEXTOS

AQUI = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(AQUI, '..', '..', '..', 'ochomiles-web', 'kangchenjunga', 'index.html')
t = re.sub(r'<(script|style|svg)[\s\S]*?</\1>', ' ', open(WEB, encoding='utf8').read())
t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t))).replace(' ,', ',').replace(' .', '.')

#  principio del texto en pantalla: lo que dice la web, palabra por palabra
APOYO = {
    'Kangchenjunga': ['Kangchenjunga es la forma inglesa del tibetano Gangchen Dzö-nga'],
    'Los cinco tesoros': ['Los cinco tesoros de la gran nieve'],
    'oro · plata': ['la montaña guarda cinco depósitos de los dioses: oro, plata, gemas, grano y libros sagrados'],
    'Cuentan los lepchas': ['Para los lepchas, los habitantes más antiguos de Sikkim, la creadora Itbu-moo modeló a la primera pareja humana con la nieve de estas cumbres'],
    'Cada año, en Sikkim': ['Cada año, a finales del verano, el festival de Pang Lhabsol le rinde culto con danzas de guerreros y de máscaras'],
    'Dos pueblos': ['recuerda el pacto de hermandad entre lepchas y bhutias, sellado con la montaña como testigo'],
    '1905.': ['Cuando una avalancha arrastró a Alexis Pache y a tres porteadores'],
    'Crowley': ['Crowley se quedó en su tienda y no bajó a ayudar'],
    '1992.': ['encontró a Wanda Rutkiewicz vivaqueando a unos 8 300 metros. Ella quiso seguir subiendo. Nadie volvió a verla'],
    'Se dijo que': ['circuló la leyenda de que la montaña no dejaba subir a las mujeres'],
    '1998.': ['El 18 de mayo de 1998, la británica Ginette Harrison la desmintió al llegar arriba'],
    'Los libros guardan': ['libros sagrados'],
    '1955.': ['Charles Evans prometió al Chogyal de Sikkim, Tashi Namgyal, que la expedición no pisaría lo más alto'],
    'Cerca de la cima': ['Cerca de la cima, en 1955, una fisura vertical de unos seis metros cerraba el paso. Joe Brown la escaló con el oxígeno a la espalda'],
    '25 de mayo': ['El 25 de mayo de 1955, Joe Brown y George Band se detuvieron a pocos pasos de la cima'],
    'Guardaron': ['prometió', 'se detuvieron a pocos pasos de la cima'],
    'Desde entonces': ['Desde entonces, la mayoría de quienes llegan arriba respetan la costumbre: suben hasta donde la montaña ya no sigue, y se quedan ahí'],
}

mal = 0
w = t.replace('\u202f', ' ').replace('\xa0', ' ')
for a, b, x in TEXTOS:
    k = next((q for q in APOYO if x.startswith(q)), None)
    ok = k is not None and all(q in w for q in APOYO[k])
    mal += not ok
    print(('  bien ' if ok else '  MAL  ') + x + ('' if ok else f'   ← {[q for q in APOYO.get(k, []) if q not in w]}'))
print('todos los textos tienen su frase en la web' if not mal else f'{mal} sin apoyo')
sys.exit(bool(mal))
