"""comprueba.py — cada texto y cada cifra de la pantalla, contra la web del Broad Peak (ochomiles-web/broad-peak/index.html), que es la única fuente.

    python comprueba.py      → una línea por texto; termina con error si algo no está en la web

Para cada texto hay que enseñar de qué frase literal sale. Las cuentas (días, años, metros) se rehacen aquí con las fechas y cotas de la web.
"""
import datetime as D
import html
import os
import re
import sys

import guion as GU

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'ochomiles-web', 'broad-peak', 'index.html')
VEINTISEIS = ('30 de julio de 2026', 'Una avalancha, camino de la cima.', 'Diez alpinistas no regresaron.')        # estos, además, tienen que salir de la entrada de 2026


def limpio(s):
    s = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)\b.*?</\1>', ' ', s, flags=re.S)))
    s = re.sub(r'[\u00a0\u202f\u2009\u2007\s]+', ' ', s)
    return re.sub(r'\s+([.,;:»)])', r'\1', s).replace('« ', '«')


bruto = open(WEB, encoding='utf-8').read()
web = limpio(bruto)
entrada = limpio(''.join(re.findall(r'<article[^>]*data-a="2026".*?</article>', bruto, flags=re.S)))
junto = re.sub(r'(?<=\d) (?=\d{3}\b)', '', web)                            # 8 051 → 8051, por si la web separa los millares de otra manera


def esta(f):
    f = limpio(f)
    return f in web or re.sub(r'(?<=\d) (?=\d{3}\b)', '', f) in junto or f.lower() in web.lower()


# texto en pantalla → frases literales de la web que lo sostienen, y la cuenta si la hay
F = D.date
PRUEBAS = {
    'BROAD PEAK': (['Broad Peak'], None),
    'Faichan Kangri · 8 051 metros': (['Faichan Kangri', '8 051'], None),
    '1892': (['1892'], None),
    'Martin Conway ve una montaña que no termina en punta. La llama «la cima ancha».': (['Conway', 'vio una montaña que no terminaba en punta', 'la cima ancha'], None),
    '9 de junio de 1957': (['9 de junio de 1957'], None),
    'Kurt Diemberger baja de la cima.': (['Kurt Diemberger continuó solo y llegó a la cima. Al bajar se cruzó con Buhl'], None),
    'Hermann Buhl todavía sube, despacio.': (['que seguía subiendo despacio', 'Hermann Buhl'], None),
    'Diemberger da media vuelta para acompañarlo.': (['dio media vuelta para acompañarle'], None),
    'Llegan juntos, al atardecer.': (['Llegaron juntos al atardecer'], None),
    'Primera ascensión: cuatro hombres, sin oxígeno embotellado ni porteadores de altura': (['Schmuck', 'Wintersteller', 'sin oxígeno embotellado ni porteadores de altura'], None),
    'Dieciocho días después, en el Chogolisa, una cornisa cede bajo Hermann Buhl.': (['Dieciocho días', 'Chogolisa', 'una cornisa cedió bajo Buhl', '27 de junio'], (F(1957, 6, 27) - F(1957, 6, 9)).days == 18),
    'Su cuerpo nunca se encontró.': (['Su cuerpo nunca se encontró'], None),
    '1984': (['1984'], None),
    'Veintisiete años después, Diemberger vuelve a la cima.': (['Veintisiete años después', 'volvió a la cima'], 1984 - 1957 == 27),
    'Con Julie Tullis, la primera británica en subir un ochomil.': (['Julie Tullis', 'la primera británica en subir un ochomil'], None),
    '2022': (['2022'], None),
    'Benjamin Védrines, del campo base a la cima:': (['Benjamin Védrines', 'campo base'], None),
    '7 horas y 28 minutos': (['7 h 28 min'], None),
    'Y despega en parapente.': (['despegó desde la cima en parapente'], None),
    '6 de marzo de 1988': (['6 de marzo de 1988'], None),
    'Maciej Berbeka, a 8 028 metros. Nadie había subido tan alto en invierno en el Karakórum.': (['Maciej Berbeka', '8 028', 'Nadie había subido tan alto en invierno en el Karakórum'], None),
    'La cima verdadera seguía al final de la arista.': (['la cima verdadera seguía al final de la arista'], None),
    '23 metros más arriba': (['23 metros más arriba'], 8051 - 8028 == 23),
    '¿Cuánto pesan veintitrés metros?': (['23 metros'], None),
    'Volvió veinticinco años después.': (['Volvió veinticinco años después'], 2013 - 1988 == 25),
    '5 de marzo de 2013': (['5 de marzo de 2013'], None),
    'La primera invernal.': (['la primera invernal'], None),
    'Maciej Berbeka y Tomasz Kowalski no regresaron del descenso.': (['no regresó del descenso', 'Berbeka y Kowalski desaparecieron durante el descenso', 'Tomasz Kowalski'], None),
    '30 de julio de 2026': (['2026 Diez alpinistas El 30 de julio, una avalancha cayó'], None),
    'Una avalancha, camino de la cima.': (['una avalancha cayó sobre la ruta normal', 'cuando diez alpinistas subían hacia la cima'], None),
    'Diez alpinistas no regresaron.': (['diez alpinistas subían hacia la cima. Murieron los diez.'], None),
}

if __name__ == '__main__':
    mal = 0
    for e, a, b, x in GU.TEXTOS:
        x = x.replace('\n', ' ')
        if x not in PRUEBAS:
            print('SIN PRUEBA ', x); mal += 1
            continue
        fr, cuenta = PRUEBAS[x]
        no = [f for f in fr if not esta(f) or (x in VEINTISEIS and limpio(f) not in entrada)]
        ok = not no and cuenta is not False
        mal += not ok
        print('bien' if ok else 'MAL ', f'{x[:74]:74s}', '← «' + '» · «'.join(fr)[:120] + '»' if ok else f'no está: {no}', '' if cuenta is None else ('· la cuenta sale' if cuenta else '· LA CUENTA NO SALE'))
    # los diez nombres: los mismos de la web, letra por letra y en el mismo orden, y cada uno con su país allí
    alli = re.findall(r'([^\W\d_][^,()]*?) \(([^()]+)\)', entrada.split('Eran ', 1)[-1])
    alli = [(re.sub(r'^y ', '', n), p) for n, p in alli]
    for i, n in enumerate(GU.NOMBRES):
        ok = i < len(alli) and alli[i][0] == n
        mal += not ok
        print('bien' if ok else 'MAL ', f'{n:74s}', f'← «{n} ({alli[i][1]})»' if ok else f'en la web, el {i + 1}.º es {alli[i:i + 1]}')
    ok = len(GU.NOMBRES) == len(alli) == 10
    mal += not ok
    print('bien' if ok else 'MAL ', f'nombres en pantalla: {len(GU.NOMBRES)}; en la web: {len(alli)}; «Murieron los diez»')
    # los inviernos de la escena del hielo: del 88 al 13 van veinticinco, de 1989 a 2013
    n = len(range(1989, 2014))
    print('bien' if n == 25 else 'MAL ', 'capas de hielo, de 1989 a 2013:', n)
    mal += n != 25
    if re.search(r'1,5 ?km', ' '.join(t[3] for t in GU.TEXTOS)):
        print('MAL  sale el dato de 1,5 km, que no cuadra'); mal += 1
    print('todo sale de la web' if not mal else f'{mal} cosas por revisar')
    sys.exit(bool(mal))
