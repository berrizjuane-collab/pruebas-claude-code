"""guion.py — los tiempos de la pieza y lo que se lee en ella. Todo cae en pulsos de 0,8 s: compases de 5/4 (4 s), los de musica.py.

    python3 guion.py        → tabla del guion y comprobación de lectura
"""
PULSO = 0.8
FPS = 30
#         escena: (pulso de entrada, pulso de salida)
ESCENAS = dict(luces=(0, 15), nieve=(15, 25), danza=(25, 40), tienda=(40, 50), ellas=(50, 65), palabra=(65, 75), fisura=(75, 83), parada=(83, 98), cierre=(98, 110))
DURACION = 110 * PULSO
T = {k: (a * PULSO, b * PULSO) for k, (a, b) in ESCENAS.items()}
TITULOS = dict(luces='Cinco luces', nieve='Hechos de nieve', danza='El testigo', tienda='La tienda', ellas='Ella quiso seguir', palabra='La palabra', fisura='La fisura', parada='La parada', cierre='Donde ya no sigue')
SILENCIO = (72.0, 74.6)

#  (entra, sale) en segundos de la pieza
TEXTOS = [
    (1.2, 4.3, 'Kangchenjunga'),
    (4.5, 7.8, 'Los cinco tesoros de la gran nieve'),
    (8.0, 12.2, 'oro · plata · gemas · grano · libros sagrados'),
    (13.2, 19.2, 'Cuentan los lepchas que Itbu-moo hizo con esta nieve a la primera pareja.'),
    (20.6, 25.2, 'Cada año, en Sikkim, bailan para la montaña.'),
    (25.6, 31.4, 'Dos pueblos, lepchas y bhutias, se juraron hermandad. Ella fue el testigo.'),
    (32.8, 36.6, '1905. Una avalancha arrastra a Alexis Pache y a tres porteadores.'),
    (36.8, 39.6, 'Crowley se queda en su tienda.'),
    (40.6, 45.6, '1992. A unos 8300 metros, Wanda Rutkiewicz quiso seguir subiendo. Nadie volvió a verla.'),
    (45.64, 49.0, 'Se dijo que la montaña no dejaba subir a las mujeres.'),
    (49.5, 51.8, '1998. Ginette Harrison llega arriba.'),
    (52.4, 55.4, 'Los libros guardan palabras.'),
    (55.7, 59.9, '1955. Charles Evans promete al Chogyal de Sikkim no pisar lo más alto.'),
    (60.6, 65.6, 'Cerca de la cima, una fisura de unos seis metros. Joe Brown la escala.'),
    (66.92, 71.97, '25 de mayo de 1955. Joe Brown y George Band se detienen a pocos pasos de la cima.'),
    (74.6, 78.0, 'Guardaron la palabra.'),
    (79.8, 86.6, 'Desde entonces, la mayoría sube hasta donde la montaña ya no sigue, y se queda ahí.'),
]


def comprueba():
    """cada texto necesita 0,7 s para encontrarlo y 0,24 s por palabra; ninguno pisa al siguiente, y en el silencio no se lee nada"""
    mal, ant = [], 0
    for a, b, t in TEXTOS:
        n = len([p for p in t.replace('·', ' ').split() if p])
        if b - a < 0.7 + 0.24 * n:
            mal.append(f'corto ({b - a:.1f} s, pide {0.7 + 0.24 * n:.1f}): {t}')
        if a < ant:
            mal.append(f'pisa al anterior: {t}')
        if a < SILENCIO[1] and b > SILENCIO[0]:
            mal.append(f'habla en el silencio: {t}')
        if not any(x <= a and b <= y + .21 for x, y in T.values()):
            mal.append(f'se sale de su escena: {t}')
        ant = b
    return mal


if __name__ == '__main__':
    for k, (a, b) in T.items():
        print(f'\n{TITULOS[k]:18s} {a:5.1f}–{b:5.1f} s  ({b - a:.1f} s)')
        for x, y, t in TEXTOS:
            if a <= x < b:
                print(f'    {x:5.1f}–{y:5.1f}  {t}')
    print(f'\nduración {DURACION:.1f} s')
    m = comprueba()
    print('\n'.join(m) if m else 'todos los textos tienen tiempo de lectura, ninguno se pisa y el silencio queda limpio')
