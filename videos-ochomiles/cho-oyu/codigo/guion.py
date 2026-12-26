"""guion.py — «El otro lado»: escenas, compases y textos del video del Cho Oyu. Aquí están todos los tiempos.

    python3 guion.py        → tabla de tiempos y comprobación de lectura

La pieza anda a 80 pulsos por minuto: un pulso, 0,75 s; un compás de cuatro, 3 s. Cada cruce cae en un compás, y ahí cambian a la vez el
lado de la montaña, la paleta y la tonalidad.
"""
FPS = 30
PULSO = .75
COMPAS = 4 * PULSO
TOTAL = 89.5
c = lambda n: n * COMPAS

#           nombre, empieza (s), qué cruza, tonalidad
ESCENAS = [
    ('viento', 0.0, 'el viento', 're'),
    ('sal', 9.0, 'la sal, y de vuelta el grano', 'fa'),
    ('pueblo', 19.5, 'un pueblo', 'la'),
    ('barrera', 28.5, 'nadie: se dan la vuelta', 'la → do → la'),
    ('tienda', 36.0, 'el calor', 'do'),
    ('vuelta', 49.5, 'un hombre, contra el viento', 'mi'),
    ('cima', 57.0, 'tres hombres', 'mi'),
    ('paso', 64.5, 'alguien no llega', 'mi, sin resolver'),
    ('otro', 77.25, 'la mirada', 'sol'),
]
INI = {n: a for n, a, *_ in ESCENAS}

# estilo, entra, sale, texto. Estilos: verbo (Unbounded, hecho de viento), frase (Literata), cota (Red Hat Mono), nombre (el que va en la fila)
TEXTOS = [
    ('verbo', 3.60, 8.90, 'CHO OYU'),
    ('cota', 4.10, 8.90, '8 188 m'),
    ('frase', 4.90, 8.90, 'Se traduce casi siempre\ncomo «la Diosa Turquesa».'),
    ('verbo', 10.00, 14.20, 'CRUZA LA SAL'),
    ('cota', 10.60, 19.00, 'Nangpa La · 5 716 m'),
    ('frase', 10.60, 15.00, 'Hacia el sur, a lomos de yak,\nla sal y la lana de la meseta.'),
    ('frase', 15.30, 18.90, 'De vuelta, el grano\nde los valles.'),
    ('verbo', 20.20, 24.20, 'CRUZA UN PUEBLO'),
    ('frase', 21.20, 27.60, 'Según su tradición oral, por aquí bajaron\ndel Kham los cuatro clanes que fundaron\nel pueblo sherpa.'),
    ('cota', 21.60, 27.60, 'siglos XV–XVI'),
    ('cota', 28.90, 35.70, 'Primavera de 1952'),
    ('frase', 29.10, 32.55, 'Una barrera de hielo.\nHillary y Lowe se dan la vuelta.'),
    ('frase', 32.70, 36.40, '«Casi una sensación de vergüenza\npor habernos dejado vencer\ntan fácilmente.»'),
    ('cota', 37.00, 45.60, 'Otoño de 1954 · unos 7 000 m'),
    ('frase', 37.20, 41.20, 'Una tormenta rasga las tiendas.\nA Herbert Tichy se le congelan las manos.'),
    ('frase', 41.60, 45.60, 'Pasang Dawa Lama y Angnima Sherpa\nse las calientan entre los muslos.'),
    ('verbo', 45.90, 49.40, 'EL CALOR TAMBIÉN CRUZA'),
    ('frase', 49.90, 53.70, 'Pasang baja a por víveres.\nLos suizos están cerca.'),
    ('frase', 53.90, 57.10, 'Vuelve desde Marlung\npor el Nangpa La en tres días.'),
    ('cota', 57.60, 64.40, '19 de octubre de 1954 · 15 h'),
    ('frase', 57.80, 61.90, 'Tichy, Jöchler y Pasang Dawa Lama\ncruzan la meseta de la cima.'),
    ('frase', 62.05, 64.45, 'Y en el borde, de pronto…'),
    ('cota', 65.20, 71.50, '30 de septiembre de 2006 · hacia las 10:30'),
    ('frase', 65.60, 68.60, 'Unos 75 refugiados tibetanos\ncruzan el paso.'),
    ('frase', 68.90, 71.50, 'La policía armada china\nabre fuego.'),
    ('nombre', 65.60, 78.60, 'Kelsang Namtso'),
    ('frase', 72.30, 77.20, 'Muere Kelsang Namtso, monja, de 17 años.'),            # las palabras se juntan alrededor del nombre, que ya estaba en la fila
    ('frase', 80.70, 84.20, '…aparece el Everest.'),
    ('verbo', 84.60, 89.50, 'EL OTRO LADO'),
    ('credito', 86.00, 88.90, 'Relieve: Copernicus DEM GLO-30 · © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018,\nproporcionado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados'),
]


def pide(x):
    """segundos que hacen falta para leerlo sin correr"""
    return .7 + .24 * len(x.replace('·', ' ').split())


def escena(t):
    return max(k for k, e in enumerate(ESCENAS) if e[1] <= t + 1e-9)


if __name__ == '__main__':
    print(f'{TOTAL} s, {TOTAL / COMPAS:.1f} compases de {COMPAS} s')
    for k, (n, a, q, tono) in enumerate(ESCENAS):
        b = ESCENAS[k + 1][1] if k + 1 < len(ESCENAS) else TOTAL
        print(f'{n:8s} {a:5.2f}–{b:5.2f} s  cruza: {q:32s} {tono}')
    mal = 0
    for e, a, b, x in TEXTOS:
        ok = e == 'credito' or min(b, TOTAL) - a >= pide(x) - 1e-6                  # el aviso de licencia no se lee: se deja constancia (y está entero en el README)
        mal += not ok
        print(f'{a:6.2f}–{b:5.2f}  {b - a:4.1f} s, pide {pide(x):3.1f} {"" if ok else "  ← CORTO"}  {e:7s}{x!r}')
    print('todo se lee' if not mal else f'{mal} textos cortos')
