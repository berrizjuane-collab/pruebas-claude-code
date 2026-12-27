"""guion.py — «Al fondo»: escenas, compases y textos del video del Lhotse. Aquí están todos los tiempos.

    python3 guion.py        → tabla de tiempos y comprobación de lectura

Un compás de cuatro negras dura 2,6 s (78 fotogramas). 34 compases: 88,4 segundos.
"""
FPS = 30
NEGRA = 0.65
COMPAS = 4 * NEGRA
COMPASES = 34
TOTAL = COMPASES * COMPAS                                  # 88,4 s
c = lambda n: n * COMPAS                                   # dónde empieza el compás n (de 0 a 33)

#           nombre, primer compás, compases, qué estaba al fondo y pasa delante
ESCENAS = [
    ('nombre', 0, 3.625, 'entre las letras de EVEREST había una pared'),
    ('fila', 3.625, 2.375, 'la raya de color es el suelo que pisan'),
    ('corredor', 6, 4, 'el hueco entre dos personas es un corredor de nieve'),
    ('suizos', 10, 3, 'el abismo que dejan detrás'),
    ('aguja', 13, 6, 'la gente pasa y la roca se queda'),
    ('esquis', 19, 2, 'lo que antes era subida'),
    ('sur', 21, 9, 'el lado de atrás'),
    ('cierre', 30, 4, 'el vecino'),
]

IZQUIERDA = c(5)                                           # 13,0 s: empiezan a girar
SOLO = c(6)                                                # 15,6 s: la primera voz ya se ha ido
RETRATO = c(1.5)                                           # 3,9 s cada persona de la aguja
AGUJA = [c(13) + k * RETRATO for k in range(5)]            # 33,8 · 37,7 · 41,6 · 45,5 · 49,4
OTRO_LADO = c(21)                                          # 54,6 s
CUERDA = c(25.25)                                          # 65,65 s
PAREJA = c(28.25)                                          # 73,45 s
SOL = c(30)                                                # 78,0 s

# estilo, entra, sale, texto. Estilos: luces (letras hechas de linternas), titular, frase, fecha, dato
TEXTOS = [
    ('luces', 0.90, 5.00, 'EVEREST'),
    ('frase', 2.50, 5.10, 'Al fondo, el Lhotse.'),
    ('frase', 5.45, 8.45, 'Suben por la cara del Lhotse.\nVan al Everest.'),
    ('fecha', 8.85, 12.45, 'Banda Amarilla, hacia los 7 500 m'),
    ('frase', 9.20, 12.45, 'Aquí se separan los caminos.'),
    ('frase', 12.60, 15.60, 'Quien va al Everest\ngira a la izquierda.'),
    ('frase', 16.25, 19.20, 'Quien va al Lhotse\nsigue recto.'),
    ('titular', 19.50, 25.20, 'LHO-TSE'),
    ('dato', 19.90, 25.20, 'pico sur'),
    ('frase', 20.40, 25.20, '1921: el reconocimiento británico del Everest\nle pone nombre a la cumbre vecina.'),
    ('frase', 25.50, 28.40, 'No es un nombre propio.\nEs una posición.'),
    ('fecha', 28.75, 33.40, '18 de mayo de 1956'),
    ('frase', 29.05, 33.40, 'Ernst Reiss y Fritz Luchsinger,\nla primera cordada en la cumbre.'),
    ('fecha', 33.90, 37.45, '4 de octubre de 1979'),
    ('frase', 34.10, 37.45, 'Jerzy Kukuczka.\nSu primer ochomil.'),
    ('fecha', 37.75, 41.45, '16 de octubre de 1986'),
    ('frase', 37.95, 41.45, 'Reinhold Messner.\nEl último de sus catorce.'),
    ('fecha', 41.70, 45.30, '31 de diciembre de 1988'),
    ('frase', 41.90, 45.30, 'Krzysztof Wielicki.\nSolo y con corsé.'),
    ('fecha', 45.60, 49.15, 'Mayo de 1996'),
    ('frase', 45.80, 49.15, 'Chantal Mauduit, la primera\nmujer. Sin oxígeno embotellado.'),
    ('fecha', 49.90, 54.40, '30 de septiembre de 2018'),
    ('frase', 50.30, 54.40, 'Hilaree Nelson y Jim Morrison\nbajan el corredor con esquís.'),
    ('titular', 56.90, 61.30, 'LA CARA SUR'),
    ('frase', 57.20, 61.30, '3 200 m de pared en apenas\n2,25 km de distancia horizontal.'),
    ('fecha', 61.70, 65.20, 'Octubre de 1989'),
    ('frase', 62.00, 65.20, 'Kukuczka vuelve,\npor el otro lado.'),
    ('frase', 65.50, 69.15, 'A unos 8 200 m se rompe\nla cuerda que lo asegura.'),
    ('frase', 69.50, 73.25, 'Había sido su primer ochomil.\nFue también el último.'),
    ('fecha', 73.60, 77.80, '16 de octubre de 1990'),
    ('frase', 73.90, 77.80, 'Serguéi Bershov y Vladímir Karatáev\ncompletan la pared sur.'),
    ('frase', 78.60, 81.80, 'Sur es también\ndonde da el sol.'),
    ('titular', 82.10, 89.00, 'LHOTSE'),
    ('dato', 82.70, 85.70, '8 516 m · la cuarta montaña de la Tierra'),
    ('dato', 85.80, 89.00, 'Al fondo, el Everest.'),
]


def escena(t):
    for k, (n, a, m, _) in enumerate(ESCENAS):
        if c(a) <= t < c(a + m) or k == len(ESCENAS) - 1:
            return k


def pide(x):
    """segundos que hacen falta para leerlo sin correr"""
    return .7 + .24 * len(x.replace('·', ' ').split())


if __name__ == '__main__':
    print(f'{COMPASES} compases de {COMPAS:.2f} s = {TOTAL:.1f} s')
    for n, a, m, q in ESCENAS:
        print(f'{n:9s} compases {a:5.2f}–{a + m:5.2f}  {c(a):5.1f}–{c(a + m):5.1f} s   {q}')
    # lo que está a la vez en pantalla se lee junto: se suma
    grupos = []
    for e, a, b, x in TEXTOS:
        if grupos and a < grupos[-1][1] - .5 and abs(b - grupos[-1][1]) < .2:
            grupos[-1][2].append(x)
        else:
            grupos.append([a, b, [x]])
    mal = 0
    for a, b, xs in grupos:
        p, d = pide(' '.join(xs)), min(b, TOTAL) - a
        mal += d < p - 1e-6
        print(f'{a:6.2f}–{b:5.2f}  {d:4.1f} s, pide {p:3.1f} {"" if d >= p - 1e-6 else "  ← CORTO"}  {" / ".join(xs)!r}')
    print('todo se lee' if not mal else f'{mal} textos cortos')
