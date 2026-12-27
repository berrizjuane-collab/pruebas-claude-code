"""comprueba.py — cada texto que sale en pantalla, contra la web del Dhaulagiri. Falla si falta una frase, si una cifra no está en la web o si no da tiempo a leer algo.

    python comprueba.py [../../../ochomiles-web/dhaulagiri/index.html]
"""
import html
import os
import re
import sys

import guion as GU

WEB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../ochomiles-web/dhaulagiri/index.html')
# de dónde sale cada texto: las palabras literales de la web. None: es nuestro (una broma o el nombre del juego) y no afirma ningún dato
DE = {
    'Dhaulagiri': ['Dhaulagiri I'],
    '8 167 m': ['8 167 m · la séptima montaña de la Tierra'],
    'siete maneras de medirla': None,
    '1808–1838 la más alta del mundo': ['entre 1808 y 1838 se tuvo por la más alta del mundo'],
    'la séptima': ['8 167 metros · séptima del mundo'],
    'A ella nadie le avisó.': None,
    'Cabe en un vaso. Boca abajo, pero cabe.': None,
    'Desde el río, su cima queda 5 600 m más arriba, a solo 13 km.': ['5 600 m sobre el Kali Gandaki, a 13 km', 'queda 5 600 m más arriba, a solo 13 km'],
    'Y la tapa una mula.': None,
    '1950. Los franceses vienen a mirarla de cerca.': ['1950 La expedición francesa de Maurice Herzog reconoce la arista sureste y la cara norte'],
    'La montaña blanca, de cerca, es una pared negra.': ['la «montaña blanca» es, de cerca, una pared negra'],
    'Demasiado difícil. Suben el Annapurna.': ['la juzga demasiado difícil y sube el Annapurna'],
    'Entre 1953 y 1959 se retiran seis expediciones.': ['1953–1959 Seis expediciones se retiran sin cumbre'],
    'La siguiente trae un avión.': ['El avión «Yeti» había subido la expedición al collado'],
    '3 de abril de 1960: el «Yeti» aterriza con esquís a unos 5 750 m.': ['el 3 de abril de 1960 aterrizó aquí un avión: el «Yeti»', 'con esquís', 'Tocó la nieve a unos 5 750 m'],
    'Un mes subiendo hombres y cargas.': ['durante un mes subió hombres y cargas al collado'],
    'El 5 de mayo se estrella. Sin heridos.': ['El 5 de mayo se estrelló en el Dhampus Pass, sin heridos'],
    '13 de mayo de 1960. La cima, sin oxígeno.': ['1960 13 de mayo', 'llegan a la cima por la arista noreste, sin oxígeno'],
    '1969. Un alud, en la arista sureste.': ['1969 Un alud mata a siete miembros', 'en la arista sureste'],
    'Mueren siete de la expedición de Boyd Everett.': ['mata a siete miembros de la expedición estadounidense de Boyd Everett'],
    '21 de enero de 1985. Kukuczka y Czok: la primera invernal.': ['1985 21 de enero. Primera ascensión invernal, de los polacos Jerzy Kukuczka y Andrzej Czok'],
    '8 167 metros sobre el mar.': ['8 167 metros'],
    '¿Qué mar?': None,
    'Este valle fue fondo de mar.': ['este valle fue fondo de mar'],
    'gracias por subir': ['gracias por subir'],
    **{n: ['Kurt Diemberger, Peter Diener, Ernst Forrer, Albin Schelbert, Nawang Dorje y Nima Dorje'] for n in
       ('Nima Dorje', 'Nawang Dorje', 'Albin Schelbert', 'Ernst Forrer', 'Peter Diener', 'Kurt Diemberger')},
}
liso = lambda s: re.sub(r'[\s\u00a0\u2009\u202f\u2002]+', ' ', s).strip()


def web():
    s = open(WEB, encoding='utf-8').read()
    s = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', s, flags=re.S)
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s))
    s = liso(s)
    return re.sub(r' ([,.;:»)])', r'\1', re.sub(r'([«(]) ', r'\1', s))


if __name__ == '__main__':
    w = web()
    mal = 0
    for e, a, b, x in GU.TEXTOS:
        x = liso(x.replace('\n', ' '))
        if x not in DE:
            print('SIN FUENTE  ', x)
            mal += 1
            continue
        f = DE[x]
        no = [q for q in (f or []) if liso(q) not in w]
        cifras = [n for n in re.findall(r'\d+(?: \d{3})*', x) if not re.search(r'(?<!\d)' + n + r'(?!\d)', w)]
        corto = min(b, GU.TOTAL) - a < GU.pide(x) - 1e-6
        mal += bool(no or cifras or corto)
        print(f'{a:6.2f}  {"MAL " if no or cifras or corto else "ok  "} {x}' + ('   (nuestro: no afirma ningún dato)' if f is None else '') + (f'   NO ESTÁ: {no}' if no else '') + (f'   CIFRA SIN FUENTE: {cifras}' if cifras else '') + ('   NO DA TIEMPO' if corto else ''))
    print('todo sale de la web y todo se lee' if not mal else f'{mal} textos mal')
    sys.exit(bool(mal))
