"""guion.py — los tiempos de la pieza y lo que se lee en ella. Todo cae en la rejilla de musica.py: compases de 3+3+2.

    python guion.py          tabla del guion y comprobación de lectura
    python guion.py --md     la misma tabla, para propuesta/guion.md
"""
import sys

import musica as M

DURACION, FPS = M.FIN, 30
_o = ['celosia', 'k5', 'hidden', 'gasherbrum', 'cargas', 'dos', 'esquis', 'dos_lados', 'negro']
_t = dict(celosia='La celosía', k5='K5', hidden='Hidden Peak', gasherbrum='Gasherbrum', cargas='La pila', dos='Dos', esquis='La hoja en blanco', dos_lados='Dos lados', negro='Lo que había debajo')
#            clave, título, entra, sale
ESCENAS = [(k, _t[k], M.T(M.ESC[k]), M.T(M.ESC[_o[i + 1]]) if i + 1 < len(_o) else DURACION) for i, k in enumerate(_o)]
S0, S1, S2 = M.SIN
q = lambda x: round(x, 2)

#  (entra, sale, titular, detalle, sitio). Dos textos solo coinciden si están en lados distintos
TEXTOS = [
    (1.75, 4.35, 'En este cuadro hay una montaña.', '', 'abajo'),
    (4.60, 7.05, 'Desde aquí no se ve.', '', 'abajo'),
    (8.10, 11.75, '1856', 'Montgomerie numera el Karakórum desde más de 200 kilómetros.', 'abajo'),
    (13.00, 15.05, 'K5', 'Esta es la quinta.', 'quinta'),
    (16.05, 19.15, '1892', 'Desde el glaciar casi no se deja ver.', 'arriba'),
    (19.40, 22.55, 'Hidden Peak', 'Martin Conway la llama «el pico escondido».', 'arriba'),
    (24.55, 28.00, 'Gasherbrum', 'En balti, rgasha es «hermosa» y brum, «montaña».', 'arriba'),
    (28.30, 31.85, 'Dos nombres para la misma piedra,', 'según quién mira.', 'arriba'),
    (33.30, 36.45, '5 de julio de 1958', 'Pete Schoening y Andy Kauffman.', 'arriba'),
    (36.70, 39.55, 'La única primera ascensión estadounidense', 'de un ochomil.', 'arriba'),
    (39.72, 43.85, '1975', '', 'sin'),                                                      # la fecha va antes: los tres «sin» son de Messner y Habeler, no de 1958
    (q(S0), 43.85, 'Sin oxígeno.', '', 'sin0'),
    (q(S1), 43.85, 'Sin porteadores de altura.', '', 'sin1'),
    (q(S2), 43.85, 'Sin cuerdas fijas.', '', 'sin2'),
    (44.05, 47.00, 'Messner y Habeler', 'Dos personas, tres días.', 'arriba'),
    (47.85, 50.85, '27 de julio de 1982', 'Marie-José Vallençant, sin oxígeno.', 'hoja'),
    (51.00, 54.65, 'Sylvain Saudan', 'Ese verano baja esquiando desde la cima al campo base.', 'hoja'),
    (56.20, 59.00, '9 de marzo de 2012', 'La misma tarde.', 'centro'),
    (59.25, 66.50, 'Adam Bielecki y Janusz Gołąb', 'bajan de la primera invernal.', 'derecha'),
    (62.35, 66.50, 'Gerfried Göschl, Cedric Hählen y Nisar Hussain Sadpara', 'siguen subiendo por la vertiente sur.', 'izquierda'),
    (66.75, 69.05, 'Los vieron cerca de la cima.', '', 'centro'),
    (69.75, 71.70, 'Nunca se encontraron sus cuerpos.', '', 'centro'),
    (72.10, 75.25, 'Que no se vea no quiere decir que no esté.', '', 'pie'),
    (75.45, 77.60, 'Llevas más de un minuto mirándola.', '', 'pie'),
    (81.60, 84.05, 'GASHERBRUM I', '8080 m', 'titulo'),
    (84.25, 86.75, 'Nunca estuvo escondida.', 'Mirábamos otra cosa.', 'titulo'),
]


def palabras(*s):
    return len([p for p in ' '.join(s).split() if any(c.isalnum() for c in p)])


def comprueba():
    """cada texto necesita 0,7 s para encontrarlo y 0,24 s por palabra. Los tres «sin» se leen seguidos: cuentan juntos"""
    mal = []
    sin = [x for x in TEXTOS if x[4].startswith('sin')]
    if min(x[1] for x in sin) - sin[0][0] < .7 + .24 * sum(palabras(x[2]) for x in sin):
        mal.append('1975 y los tres «sin», muy deprisa')
    for i, (a, b, s, d, si) in enumerate(TEXTOS):
        n = palabras(s, d)
        if not si.startswith('sin') and b - a < .7 + .24 * n - 1e-9:
            mal.append(f'{b - a:.2f} s para {n} palabras: {s} {d}')
        for a2, b2, s2, _, s3 in TEXTOS[i + 1:]:
            if a2 < b + .10 and s3 == si:
                mal.append(f'se pisan: {s} / {s2}')
            if a2 < b and s3 != si and {si, s3} != {'izquierda', 'derecha'} and not (si[:3] == s3[:3] == 'sin'):
                mal.append(f'coinciden: {s} / {s2}')
        e = [k for k, _, x, y in ESCENAS if x <= a and b <= y + .01]
        if len(e) != 1 and si != 'centro':
            mal.append(f'cruza una escena: {s}')
    return mal


if __name__ == '__main__':
    co = lambda x: f'{x:.1f}'.replace('.', ',')
    for k, tit, a, b in ESCENAS:
        tx = [x for x in TEXTOS if a <= x[0] < b]
        if '--md' in sys.argv:
            print(f'| {co(a)}–{co(b)} | **{tit}** | ' + '<br>'.join(f'{co(x[0])} · {x[2]}' + (f' *{x[3]}*' if x[3] else '') for x in tx) + ' |')
        else:
            print(f'{a:5.2f}–{b:5.2f}  {tit}')
            for x in tx:
                print(f'      {x[0]:5.2f}–{x[1]:5.2f}  {x[2]} | {x[3]}  [{x[4]}]')
    m = comprueba()
    if '--md' not in sys.argv:
        print(f'{DURACION:.1f} s · {len(TEXTOS)} textos ·', 'todos se leen con tiempo' if not m else '\n'.join(['REVISAR'] + m))
    sys.exit(bool(m))
