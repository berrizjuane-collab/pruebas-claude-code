"""guion.py — los tiempos de la pieza y lo que se lee en ella. Todo cae en compases de 10/8 (2,7 s) de musica.py.

    python3 guion.py        → tabla del guion y comprobación de lectura
"""
CORCHEA = 0.27
COMPAS = 10 * CORCHEA
#         escena: (compás de entrada, compás de salida)
ESCENAS = dict(cuento=(0, 5), desnuda=(5, 8), treintayuno=(8, 14), uno=(14, 18), noche=(18, 23), devuelve=(23, 26), suben=(26, 29), cierre=(29, 33))
DURACION = 33 * COMPAS
FPS = 30
T = {k: (a * COMPAS, b * COMPAS) for k, (a, b) in ESCENAS.items()}
TITULOS = dict(cuento='El cuento', desnuda='La desnuda', treintayuno='Treinta y uno', uno='Uno', noche='La noche', devuelve='Lo que devuelve', suben='Los que suben', cierre='Lo que queda')

#  (entra, sale) en segundos de la pieza
TEXTOS = [
    (1.2, 4.6, 'Nanga Parbat'),
    (5.0, 8.8, 'Cuentan que en sus nieves viven las peri,'),
    (9.0, 13.0, 'y que en la cumbre hay un castillo de cristal.'),
    (14.2, 17.4, 'nanga, desnuda · parvata, montaña'),
    (17.8, 21.4, '4600 metros de pared. La nieve no se sostiene.'),
    (22.4, 26.4, '1895. Mummery, Ragobir Thapa y Goman Singh. Nunca se les volvió a ver.'),
    (27.0, 30.6, '1934. El sherpa Gaylay pudo bajar. No quiso.'),
    (31.2, 33.5, '1937. Dieciséis, mientras dormían.'),
    (34.2, 37.6, 'Treinta y un muertos antes de la primera cumbre.'),
    (38.6, 42.0, '3 de julio de 1953. Hermann Buhl sigue solo.'),
    (42.4, 45.0, 'Sin oxígeno. Sin cuerda.'),
    (45.4, 48.4, 'Arriba deja el piolet, como prueba.'),
    (49.6, 52.8, 'Sin tienda. Sin saco. De pie.'),
    (55.4, 60.6, 'Contó después que sintió a su lado a un compañero invisible.'),
    (62.8, 66.4, 'Cuarenta y seis años después, el piolet volvió a su viuda.'),
    (66.6, 70.0, 'El glaciar devolvió a Günther Messner donde su hermano siempre dijo.'),
    (70.6, 75.1, '2018. Dos hombres suben de noche más de mil metros a buscar a Élisabeth Revol.'),
    (75.5, 78.2, 'A Tomek no se le pudo alcanzar.'),
    (80.4, 87.6, 'La montaña desnuda también desnuda a quien la sube.'),
]


def comprueba():
    """cada texto necesita 0,7 s para encontrarlo y 0,24 s por palabra; y ninguno pisa al siguiente"""
    mal, ant = [], 0
    for a, b, t in TEXTOS:
        n = len([p for p in t.replace('·', ' ').split() if p])
        if b - a < 0.7 + 0.24 * n:
            mal.append(f'corto ({b - a:.1f} s, pide {0.7 + 0.24 * n:.1f}): {t}')
        if a < ant:
            mal.append(f'pisa al anterior: {t}')
        ant = b
    return mal


if __name__ == '__main__':
    for k, (a, b) in ESCENAS.items():
        a, b = a * COMPAS, b * COMPAS
        print(f'\n{TITULOS[k]:16s} {a:5.1f}–{b:5.1f} s  ({b - a:.1f} s)')
        for x, y, t in TEXTOS:
            if a <= x < b:
                print(f'    {x:5.1f}–{y:5.1f}  {t}' + ('' if y <= b else '   ← SE SALE DE LA ESCENA'))
    print(f'\nduración {DURACION:.1f} s')
    m = comprueba()
    print('\n'.join(m) if m else 'todos los textos tienen tiempo de lectura de sobra y ninguno se pisa')
