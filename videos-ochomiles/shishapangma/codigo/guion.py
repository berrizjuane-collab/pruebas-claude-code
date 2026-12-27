"""guion.py — «Sin salida al mar»: escenas, compases y textos del video del Shishapangma. Aquí están todos los tiempos.

    python3 guion.py        → tabla de tiempos y comprobación de lectura

El compás es un espejo: siete pulsos, 2 + 3 + 2, que suenan igual del derecho que del revés. Un pulso son 21 fotogramas (0,7 s); un compás, 4,9 s.
Dieciocho compases, 88,2 segundos, con el pliegue justo en medio: la espera del glaciar.
"""
FPS = 30
PULSO = .7
COMPAS = 7 * PULSO
COMPASES = 18
TOTAL = COMPASES * COMPAS                                  # 88,2 s
c = lambda n: n * COMPAS                                   # dónde empieza el compás n (de 0 a 17)
p = lambda n: n * PULSO                                    # y el pulso n (de 0 a 125)
ORILLA = 540                                               # la línea que no se mueve hasta que unas manos la levantan

# ---------------------------------------------------------------- los golpes: lo que pintura y música hacen a la vez
TACHA = [1.4, 2.1, 2.8, 3.15, 3.5, 3.85, 4.2, 4.55, 4.725, 4.9, 5.075, 5.25, 5.425]      # trece nombres tachados, cada vez más deprisa
CATORCE = 5.6                                              # el pincel llega al decimocuarto y no lo tacha
ANILLO = p(24)                                             # 16,8 s: el yak toca el agua
VUELCO = p(28)                                             # 19,6: lo de arriba pasa abajo y lo de abajo, arriba
PUAS = [p(39.5) + .5 * PULSO * k for k in range(14)]       # catorce cumbres, una nota cada una (27,65 a 32,2)
ALUD = p(52)                                               # 36,4: la frase se corta en la nota que tocaba
ANOS = [p(60 + .5 * k) for k in range(18)]                 # 1999…2016, un año cada medio pulso
LLEGAN = p(73)                                             # 51,1: los dos que llegan se paran
SUBEN = [p(q) for q in (80, 82, 84, 85, 86, 87, 87.5, 88, 88.5, 89, 89.25, 89.5, 89.75)]   # trece notas a dos voces
CORTE = p(90)                                              # 63,0: la decimocuarta no llega
ALUDES = (p(90.5), p(92.5))                                # dos trazos blancos, lentos
HILOS = p(102)                                             # 71,4: las luces se estiran
FINAL = p(119)                                             # 83,3: el nombre, y por fin la nota que faltaba

#           nombre, primer pulso, pulsos, qué hay arriba (lo que pasa) / qué guarda el agua (lo que queda)
ESCENAS = [
    ('lista', 0, 14, 'una lista de nombres', 'la montaña'),
    ('orilla', 14, 14, 'una pastora y sus yaks', 'la montaña; luego, los que vendrán'),
    ('diez', 28, 11, 'diez alpinistas sobre la cresta', 'los pastos de siempre'),
    ('peine', 39, 9, 'dos hombres que terminan una cuenta', 'las catorce, como púas'),
    ('alud', 48, 12, 'tres que llegan; blanco; uno', 'dos'),
    ('espera', 60, 9, 'los años', 'dos que siguen andando, al paso del hielo'),
    ('dos', 69, 10, 'dos que llegan', 'dos'),
    ('luces', 79, 23, 'cuatro luces; la noche', 'cuatro luces'),
    ('khata', 102, 24, 'una cara, una cresta', 'sus manos y su falda; los pastos'),
]


def pide(x):
    """segundos que hacen falta para leerlo sin correr"""
    return 0.7 + 0.24 * len(x.replace('·', ' ').split())


# estilo, entra, sale, texto. Estilos: lista y titular (Gloock), frase (Piazzolla), dato (DM Mono), nombre (Gloock, los cuatro iguales)
TEXTOS = [
    ('frase', 5.70, 8.60, 'El último de los catorce\nen ser escalado.'),
    ('frase', 8.70, 11.10, 'El Tíbet estaba cerrado\na los extranjeros.'),
    ('dato', 11.40, 15.20, 'Paiku Tso · a unos 4 590 m'),
    ('frase', 11.60, 15.20, 'Un lago sin salida al mar.\nLo que llega, se queda.'),
    ('frase', 15.50, 19.40, 'Los drokpa, pastores nómadas,\nviven en tiendas negras\nde pelo de yak.'),
    ('dato', 21.00, 27.00, '2 de mayo de 1964'),
    ('frase', 21.30, 27.00, 'Diez alpinistas\nde una expedición china\nllegan a la cima. Según Explorersweb,\nseis chinos y cuatro tibetanos.'),
    ('dato', 28.30, 33.30, '18 de septiembre de 1987'),
    ('frase', 28.60, 33.30, 'Con esta cima, Jerzy Kukuczka\ncompleta los catorce.'),
    ('dato', 34.60, 41.30, '5 de octubre de 1999'),
    ('frase', 36.90, 41.30, 'Un alud sepulta a Alex Lowe\ny a David Bridges.\nConrad Anker sobrevive.'),
    ('dato', 49.90, 55.00, '27 de abril de 2016'),
    ('frase', 50.40, 55.00, 'David Göttler y Ueli Steck\nlos encuentran: el glaciar\nlos había devuelto.'),
    ('frase', 56.30, 62.20, 'Dos estadounidenses compiten por ser\nla primera de su país en subir los catorce.\nA las dos solo les falta este.'),
    ('dato', 63.00, 66.60, '7 de octubre de 2023'),
    ('frase', 63.30, 66.60, 'Dos aludes barren la ruta.'),
    ('nombre', 66.90, 71.60, 'Anna Gutu'),
    ('nombre', 67.25, 71.60, 'Mingmar Sherpa'),
    ('nombre', 67.60, 71.60, 'Gina Marie Rzucidlo'),
    ('nombre', 67.95, 71.60, 'Tenjen Lama Sherpa'),
    ('frase', 75.20, 79.20, 'La khata, la seda blanca,\nse ofrece al llegar y al partir.'),
    ('titular', 83.30, 87.30, 'Shishapangma'),
    ('frase', 83.90, 87.30, 'La cresta sobre los pastos.'),
    ('dato', 84.50, 87.30, '8 027 m'),
]


def escena(t):
    for k, (n, a, m, *_) in enumerate(ESCENAS):
        if p(a) <= t < p(a + m) or k == len(ESCENAS) - 1:
            return k


if __name__ == '__main__':
    print(f'{COMPASES} compases de {COMPAS:.2f} s = {TOTAL:.1f} s')
    for n, a, m, ar, ab in ESCENAS:
        print(f'{n:8s} pulsos {a:3d}–{a + m:3d}  {p(a):5.1f}–{p(a + m):5.1f} s   arriba: {ar} · en el agua: {ab}')
    assert sum(e[2] for e in ESCENAS) == 7 * COMPASES
    mal = 0
    for e, a, b, x in TEXTOS:
        ok = min(b, TOTAL) - a >= pide(x) - 1e-6
        mal += not ok
        print(f'{a:6.2f}–{b:5.2f}  {b - a:4.1f} s, pide {pide(x):3.1f} {"" if ok else "  ← CORTO"}  {e:8s}{x!r}')
    print('todo se lee' if not mal else f'{mal} textos cortos')
