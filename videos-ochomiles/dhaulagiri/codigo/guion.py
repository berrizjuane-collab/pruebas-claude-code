"""guion.py — «A ojo»: siete maneras de medir una montaña. Escenas, compases y textos del video del Dhaulagiri. Aquí están todos los tiempos.

    python3 guion.py        → tabla de tiempos y comprobación de lectura

Todo va de siete en siete: una corchea son 7 fotogramas; un compás, 7 corcheas (2 + 2 + 3: el baile cojea); una escena, 7 compases; la
película, 7 escenas. 7 · 7 · 7 · 7 = 2 401 fotogramas: 80,03 segundos. Desde el compás 39 el baile vuelve a la mitad de su paso.
"""
FPS = 30
F_CORCHEA = 7
CORCHEA = F_CORCHEA / FPS                                  # 0,233 s
COMPAS = 7 * CORCHEA                                       # 1,633 s
COMPASES = 49
N = 7 ** 4                                                 # fotogramas
TOTAL = N / FPS                                            # 80,03 s
PASO = COMPAS / 3.5                                        # dos corcheas: lo que tarda un renglón en seguir a otro
c = lambda n, k=0.0: (n * 7 + k) * CORCHEA                 # dónde empieza el compás n (de 0 a 48), más k corcheas

#           nombre, primer compás, compases, cómo se mide
ESCENAS = [
    ('pulgar', 0, 7, 'con el pulgar'),
    ('vaso', 7, 7, 'con un vaso'),
    ('prismaticos', 14, 7, 'con prismáticos'),
    ('mosca', 21, 7, 'con una mosca'),
    ('pie', 28, 7, 'a pie'),
    ('sombra', 35, 7, 'con la sombra'),
    ('mar', 42, 7, 'desde el mar'),
]
SILENCIO = c(35)                                           # 57,17 s: 1969, el baile se para
VUELVE = c(39)                                             # 63,70 s: vuelve, a la mitad de su paso

# estilo, entra, sale, texto. titulo y cifra: Yatra One; frase: Martel, lo que se sabe; nota: Kalam, lo que comenta el anfitrión; tabla: pintado en un letrero
TEXTOS = [
    ('titulo', c(0, 4), c(2, 6), 'Dhaulagiri'),
    ('cifra', c(1, 0), c(2, 6), '8 167 m'),
    ('nota', c(1, 4), c(2, 6), 'siete maneras de medirla'),
    ('tabla', c(3, 0), c(7, 1), '1808–1838\nla más alta\ndel mundo'),
    ('tabla', c(5, 3), c(7, 1), 'la séptima'),
    ('nota', c(5, 4), c(7, 1), 'A ella nadie le avisó.'),
    ('nota', c(7, 5), c(9, 5), 'Cabe en un vaso.\nBoca abajo, pero cabe.'),
    ('frase', c(9, 5), c(12, 3), 'Desde el río,\nsu cima queda\n5 600 m más arriba,\na solo 13 km.'),
    ('nota', c(12, 4), c(13, 6), 'Y la tapa una mula.'),
    ('frase', c(14, 0), c(15, 5), '1950. Los franceses\nvienen a mirarla\nde cerca.'),
    ('frase', c(15, 5), c(17, 4), 'La montaña blanca, de cerca,\nes una pared negra.'),
    ('nota', c(17, 4), c(18, 6), 'Demasiado difícil.\nSuben el Annapurna.'),
    ('frase', c(18, 6), c(20, 6), 'Entre 1953 y 1959 se retiran\nseis expediciones.'),
    ('nota', c(20, 6), c(22, 1), 'La siguiente trae un avión.'),
    ('frase', c(22, 2), c(25, 0), '3 de abril de 1960: el «Yeti»\naterriza con esquís\na unos 5 750 m.'),
    ('frase', c(25, 1), c(26, 4), 'Un mes subiendo\nhombres y cargas.'),
    ('frase', c(26, 4), c(28, 2), 'El 5 de mayo se estrella.\nSin heridos.'),
    ('nombre', c(28, 0), c(29, 6), 'Nima Dorje'),
    ('nombre', c(29, 0), c(30, 6), 'Nawang Dorje'),
    ('nombre', c(30, 0), c(31, 6), 'Albin Schelbert'),
    ('nombre', c(31, 0), c(32, 6), 'Ernst Forrer'),
    ('nombre', c(32, 0), c(33, 6), 'Peter Diener'),
    ('nombre', c(33, 0), c(34, 6), 'Kurt Diemberger'),
    ('frase', c(33, 2), c(35, 1), '13 de mayo de 1960.\nLa cima, sin oxígeno.'),
    ('frase', c(35, 4), c(37, 1), '1969. Un alud,\nen la arista sureste.'),
    ('frase', c(37, 1), c(39, 1), 'Mueren siete\nde la expedición\nde Boyd Everett.'),
    ('frase', c(39, 4), c(41, 6), '21 de enero de 1985.\nKukuczka y Czok:\nla primera\ninvernal.'),
    ('frase', c(42, 0), c(43, 4), '8 167 metros\nsobre el mar.'),
    ('nota', c(43, 5), c(44, 5), '¿Qué mar?'),
    ('frase', c(44, 5), c(46, 2), 'Este valle\nfue fondo de mar.'),
    ('tabla', c(46, 4), c(49), 'gracias por subir'),
]


def escena(t):
    for k, (n, a, m, _) in enumerate(ESCENAS):
        if c(a) <= t < c(a + m) or k == len(ESCENAS) - 1:
            return k


def pide(x):
    """segundos que hacen falta para leerlo sin correr"""
    return 0.7 + 0.24 * len(x.replace('·', ' ').split())


if __name__ == '__main__':
    print(f'{COMPASES} compases de {COMPAS:.3f} s = {TOTAL:.2f} s = {N} fotogramas')
    for n, a, m, q in ESCENAS:
        print(f'{n:12s} compases {a:4.1f}–{a + m:4.1f}  {c(a):5.2f}–{c(a + m):5.2f} s   {q}')
    mal = 0
    for e, a, b, x in TEXTOS:
        ok = min(b, TOTAL) - a >= pide(x) - 1e-6
        mal += not ok
        print(f'{a:6.2f}–{b:5.2f}  {b - a:4.1f} s, pide {pide(x):3.1f} {"" if ok else "  ← CORTO"}  {e:8s}{x!r}')
    print('todo se lee' if not mal else f'{mal} textos cortos')
