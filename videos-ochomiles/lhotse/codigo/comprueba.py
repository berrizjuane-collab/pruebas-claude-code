"""comprueba.py — cada texto y cada cifra de la pantalla, contra la web del Lhotse (ochomiles-web/lhotse/index.html), que es la única fuente.

    python3 comprueba.py      → una línea por texto; termina con error si algo no está en la web
"""
import html
import os
import re
import sys

import guion as GU

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'ochomiles-web', 'lhotse', 'index.html')


def limpio(s):
    s = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)\b.*?</\1>', ' ', s, flags=re.S)))
    s = re.sub(r'[\u00a0\u202f\u2009\u2007\s]+', ' ', s)
    return re.sub(r'\s+([.,;:»)])', r'\1', s).replace('« ', '«')


web = limpio(open(WEB, encoding='utf-8').read())
esta = lambda f: limpio(f).lower() in web.lower()

# texto en pantalla → frases literales de la web que lo sostienen
PRUEBAS = {
    'EVEREST': ['Everest'],
    'Al fondo, el Lhotse.': ['desde el Campo Base, su cara oeste parece la pared del fondo de un pasillo que lleva a otra montaña'],
    'Suben por la cara del Lhotse. Van al Everest.': ['De noche, las linternas frontales de quienes ya suben la cara del Lhotse dibujan una línea de puntos en la oscuridad', 'Quien va al Everest gira a la izquierda'],
    'Banda Amarilla, hacia los 7 500 m': ['Banda Amarilla', 'hacia los 7 500 m en la cara del Lhotse'],
    'Aquí se separan los caminos.': ['Donde los caminos se separan'],
    'Quien va al Everest gira a la izquierda.': ['Quien va al Everest gira a la izquierda'],
    'Quien va al Lhotse sigue recto.': ['Quien va al Lhotse sigue recto'],
    'LHO-TSE': ['Lho-tse'],
    'pico sur': ['«pico sur»'],
    '1921: el reconocimiento británico del Everest le pone nombre a la cumbre vecina.': ['1921', 'El reconocimiento británico del Everest da a la cumbre vecina el nombre de Lho-tse'],
    'No es un nombre propio. Es una posición.': ['el Lhotse no tiene un nombre propio, tiene una posición'],
    '18 de mayo de 1956': ['18 de mayo de 1956'],
    'Ernst Reiss y Fritz Luchsinger, la primera cordada en la cumbre.': ['La primera cordada llegó el 18 de mayo de 1956: los suizos Ernst Reiss y Fritz Luchsinger'],
    '4 de octubre de 1979': ['1979', '4 de octubre. Jerzy Kukuczka hace cumbre'],
    'Jerzy Kukuczka. Su primer ochomil.': ['El primer ochomil de Kukuczka'],
    '16 de octubre de 1986': ['1986', '16 de octubre. Reinhold Messner'],
    'Reinhold Messner. El último de sus catorce.': ['El último de Messner', 'Reinhold Messner cierra en el Lhotse la colección de los catorce ochomiles'],
    '31 de diciembre de 1988': ['1988', '31 de diciembre. Krzysztof Wielicki llega solo a la cumbre en pleno invierno'],
    'Krzysztof Wielicki. Solo y con corsé.': ['Krzysztof Wielicki llega solo', 'con un corsé ortopédico'],
    'Mayo de 1996': ['1996', 'Mayo. La francesa Chantal Mauduit'],
    'Chantal Mauduit, la primera mujer. Sin oxígeno embotellado.': ['Chantal Mauduit se convierte en la primera mujer en pisar la cumbre, y lo hace sin oxígeno embotellado'],
    '30 de septiembre de 2018': ['30 de septiembre de 2018'],
    'Hilaree Nelson y Jim Morrison bajan el corredor con esquís.': ['Hilaree Nelson y Jim Morrison bajan esquiando el corredor desde la cima'],
    'LA CARA SUR': ['La cara sur'],
    '3 200 m de pared en apenas 2,25 km de distancia horizontal.': ['La cara sur sube 3 200 m en apenas 2,25 km de distancia horizontal'],
    'Octubre de 1989': ['En octubre de 1989'],
    'Kukuczka vuelve, por el otro lado.': ['El primer ochomil de Kukuczka', 'se rompió la cuerda que aseguraba a Jerzy Kukuczka y cayó por la pared'],
    'A unos 8 200 m se rompe la cuerda que lo asegura.': ['a unos 8 200 m, se rompió la cuerda que aseguraba a Jerzy Kukuczka'],
    'Había sido su primer ochomil. Fue también el último.': ['El Lhotse había sido su primer ochomil; fue también el último'],
    '16 de octubre de 1990': ['1990', '16 de octubre. Los soviéticos Serguéi Bershov y Vladímir Karatáev'],
    'Serguéi Bershov y Vladímir Karatáev completan la pared sur.': ['Serguéi Bershov y Vladímir Karatáev completan la primera ascensión indiscutida de la gran pared sur'],
    'LHOTSE': ['Lhotse'],
    '8 516 m · la cuarta montaña de la Tierra': ['8 516 m', 'La cuarta montaña de la Tierra'],
    'Al fondo, el Everest.': ['Desde allí el Everest queda enfrente, a menos de tres kilómetros'],
}
# lo que no es un dato de la web sino una lectura de este video, dicha a sabiendas (ver el README)
LECTURA = {'Sur es también donde da el sol.': 'geografía general: en el hemisferio norte, la ladera sur es la soleada'}

if __name__ == '__main__':
    mal = 0
    for e, a, b, x in GU.TEXTOS:
        x = x.replace('\n', ' ')
        if x in LECTURA:
            print('ojo ', f'{x[:78]:78s}', '← no sale de la web:', LECTURA[x])
            continue
        fr = PRUEBAS.get(x)
        no = ['(sin prueba)'] if fr is None else [f for f in fr if not esta(f)]
        mal += bool(no)
        print('MAL ' if no else 'bien', f'{x[:78]:78s}', f'no está: {no}' if no else '← «' + '» · «'.join(fr)[:120] + '»')
    todo = ' '.join(t[3] for t in GU.TEXTOS)
    for malo, porque in ((r'6 ?\d00 m|7 ?[12]\d0 m', 'una cota de campamento: las webs no coinciden'), (r'4[57]0 millones', 'la edad de la caliza no coincide entre webs'), ('Česen|Cesen', 'sigue en entredicho')):
        if re.search(malo, todo):
            print('MAL  sale', porque)
            mal += 1
    print('todo sale de la web' if not mal else f'{mal} cosas por revisar')
    sys.exit(bool(mal))
