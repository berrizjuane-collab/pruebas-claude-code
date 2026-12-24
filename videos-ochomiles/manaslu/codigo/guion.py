"""guion.py — los tiempos de la pieza y lo que se lee en ella. Las siete vueltas duran lo mismo: cuatro compases de siete pasos.

    python guion.py          tabla del guion y comprobación de lectura
    python guion.py --md     la misma tabla, para propuesta/guion.md
"""
import sys

import musica as M

_, _, _, K = M.partitura(**M.ENTERA)
V = K['vueltas'] + [K['falsa']]
DURACION, FPS = K['fin'], 30
#            clave, título, entra, sale
ESCENAS = [('nombre', 'El nombre', V[0], V[1]), ('piedras', 'Las piedras', V[1], V[2]), ('no', 'El no', V[2], V[3]), ('cuerda', 'La cuerda', V[3], V[4]), ('noche', 'La noche', V[4], V[5]),
           ('tres', 'Las tres', V[5], V[6]), ('lampara', 'La lámpara', V[6], V[7]), ('falsa', 'La cumbre', V[7], K['silencio']), ('verdad', 'Lo que quedaba', K['silencio'], DURACION)]

#  (entra, sale, texto), en segundos de la pieza
TEXTOS = [
    (1.6, 4.4, 'MANASLU · La montaña del espíritu'),
    (4.8, 8.4, 'Manasa: en sánscrito, la mente, el espíritu.'),
    (9.8, 13.0, 'Las piedras, siempre a la derecha.'),
    (13.3, 17.3, 'Los nubri tienen la montaña por morada de Pungyen, su deidad protectora.'),
    (18.5, 22.2, '1954. Los vecinos de Sama y sus lamas les cerraron el paso.'),
    (22.4, 26.4, 'Culpaban a la expedición anterior de una avalancha y de epidemias de viruela.'),
    (28.2, 31.3, '9 de mayo de 1956. Toshio Imanishi y Gyalzen Norbu.'),
    (31.45, 34.9, 'Valor y esperanza para un Japón desmoralizado por la derrota.'),
    (35.95, 39.3, '25 de abril de 1972. En el descenso estalla una ventisca.'),
    (39.45, 41.5, 'Franz Jäger nunca apareció.'),
    (41.7, 44.6, 'Andi Schlick salió a buscarlo y murió esa noche.'),
    (46.1, 49.7, '4 de mayo de 1974. Naoko Nakaseko, Masako Uchida y Mieko Mori.'),
    (49.9, 53.0, 'Por primera vez, mujeres en la cima de un ochomil.'),
    (54.1, 58.7, '23 de septiembre de 2012, 4:45. Un serac cae sobre el Campo 3. Mueren once personas.'),
    (58.9, 62.8, 'Glen Plake se detuvo dentro de la tienda, con el frontal encendido.'),
    (64.2, 69.2, 'MANASLU · 8163 m'),
    (70.6, 73.6, 'Durante décadas, casi todos se detuvieron aquí.'),
    (74.2, 78.1, 'De 35 alpinistas de los catorce ochomiles, 6 pisaron la cima verdadera.'),
    (78.4, 81.4, 'Si creíste de buena fe que habías llegado, ¿llegaste?'),
    (83.0, 87.0, 'La montaña lleva el nombre de lo que no se ve.'),
]


def comprueba():
    """cada texto necesita 0,7 s para encontrarlo y 0,24 s por palabra; ninguno pisa al siguiente ni cruza un giro"""
    mal, ant = [], 0
    for a, b, s in TEXTOS:
        n = len([p for p in s.split() if any(c.isalnum() for c in p)])
        if b - a < .7 + .24 * n - 1e-9:
            mal.append(f'{b - a:.2f} s para {n} palabras: {s}')
        if a < ant + .15:
            mal.append(f'se pisa: {s}')
        e = [k for k, _, x, y in ESCENAS if x <= a and b <= y + .01]
        if len(e) != 1:
            mal.append(f'cruza una escena: {s}')
        ant = b
    return mal


if __name__ == '__main__':
    co = lambda x: f'{x:.1f}'.replace('.', ',')
    for k, tit, a, b in ESCENAS:
        tx = [(x, y, s) for x, y, s in TEXTOS if a <= x < b]
        if '--md' in sys.argv:
            print(f'| {co(a)}–{co(b)} | **{tit}** | ' + '<br>'.join(f'{co(x)} · {s}' for x, y, s in tx) + ' |')
        else:
            print(f'{a:5.1f}–{b:5.1f}  {tit}')
            for x, y, s in tx:
                print(f'      {x:5.1f}–{y:5.1f}  {s}')
    m = comprueba()
    if '--md' not in sys.argv:
        print(f'{DURACION:.1f} s · {len(TEXTOS)} textos ·', 'todos se leen con tiempo' if not m else '\n'.join(['REVISAR'] + m))
    sys.exit(bool(m))
