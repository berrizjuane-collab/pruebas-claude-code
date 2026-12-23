"""guion.py — los tiempos de la pieza. Música, pintura y textos leen de aquí: por eso no pueden desincronizarse.

    python3 guion.py            tabla de tiempos, velocidad de lectura y contraste de cada dato con la web del K2

Un pulso = un segundo = 30 fotogramas. El motivo (8-6-1-1, la altura de la montaña leída como grados de la escala)
vuelve cada vez un segundo antes que la anterior: 10, 9, 8, 7, 6, 5, 4, 3. En el siguiente paso, el serac rompe la línea.
Los cortes de escena caen en esas vueltas.
"""
import html
import os
import re

FPS = 30
VUELTAS = [3]
for hueco in range(10, 2, -1):
    VUELTAS.append(VUELTAS[-1] + hueco)                 # 3, 13, 22, 30, 37, 43, 48, 52, 55
ROTURA = VUELTAS[-1]
DURACION = 90.0

# (clave, entra, qué se pinta, cómo nace de lo anterior, [(entra, sale, texto)])   tiempos absolutos, en segundos
ESCENAS = [
    ('medida', 0, 'La pirámide, en el primer segundo: dos rectas y la pared. Después, 1856: Montgomerie inclinado sobre el teodolito; de su ojo sale una recta naranja que cruza el cuadro hasta un diente diminuto. La recta cae a la libreta y subraya «K2».',
     'Nace de la imprimación: las dos primeras pinceladas ya son el K2.',
     [(3.2, 7.0, '1856. Un teodolito, a más de doscientos kilómetros.'), (7.4, 12.6, 'K1, K2. No eran nombres: eran el orden de una libreta.')]),
    ('ketu', VUELTAS[1], 'Un porteador baltí, de cerca, con la carga a la espalda y el vaho en la boca. Mira hacia arriba, no hacia nosotros.',
     'El subrayado de «K2» se tensa y es la cuerda que ata la carga.',
     [(13.5, 17.3, 'Al K1 le devolvieron su nombre. De este, nadie supo decir cuál era.'), (17.6, 21.7, '«Chogori» apenas se oye en el valle. Los baltís dicen Ketu: «K2», en su voz.')]),
    ('cuerda', VUELTAS[2], 'La tormenta. Cinco figuras mínimas se van ladera abajo. En la cuarta vuelta del motivo la línea se tensa de golpe: Schoening, la rodilla en el hielo, el peso sobre el piolet.',
     'La cuerda de la carga pega un tirón y sale recta del cuadro.',
     [(22.4, 25.9, 'Agosto de 1953. Bajan a un compañero enfermo, en plena tormenta.'), (26.2, 29.4, 'Uno resbala y arrastra a los demás.'),
      (30.9, 33.8, 'Pete Schoening detiene él solo a cinco.'), (34.0, 36.8, 'Horas después, un alud se lleva a Art Gilkey.')]),
    ('repisa', VUELTAS[4], 'Una repisa tallada en el hielo, de noche. Dos hombres muy juntos, uno tapa las manos del otro; dos botellas en la nieve. Encima, solo las estrellas, que giran.',
     'El alud borra la cuerda de abajo arriba; lo que queda de ella, un palmo de línea, es el borde de la repisa.',
     [(37.4, 40.5, '1954. Bonatti y Mehdi suben el oxígeno a otros dos.'), (40.7, 43.9, 'Pasan la noche al raso, a más de ocho mil metros.'),
      (44.1, 46.0, 'Mehdi perdió los dedos de los pies.'), (46.1, 47.9, 'El acuerdo tardó cincuenta años.')]),
    ('serac', VUELTAS[6], 'La línea se pone de pie: una cuerda fija con frontales prendidos, diminuta bajo un muro de hielo que ocupa todo. El muro cruje. El bloque cae y corta la línea. Nada.',
     'El borde de la repisa gira noventa grados y se enciende luz a luz.',
     [(48.4, 51.6, '1 de agosto de 2008. Cuello de Botella.'), (55.3, 58.6, 'Entre ese día y el siguiente murieron once.')]),
    ('diez', 58, 'Sobre el lienzo casi negro, diez trazos. Son diez personas. Los primeros esperan a los últimos a diez metros de la cima. Luego ya no hay cuerda: la línea son ellos, hombro con hombro, y suben juntos.',
     'Donde la línea se rompió, diez puntos de luz tibia.',
     [(59.0, 62.4, '16 de enero de 2021. Nadie había llegado en invierno.'), (62.8, 66.2, 'A diez metros de la cima, se esperan unos a otros.'),
      (66.6, 69.8, 'Diez nepalíes. Ninguno quiso ser el primero.'), (70.4, 73.6, '16:58')]),
    ('cuenta', 74, 'Cuatro trazos verticales y uno que los cruza: así se cuenta en la pared de una celda. La cuenta se llena y es el memorial Gilkey: placas de metal, piedras, viento.',
     'Los diez se quedan quietos y son palotes; el quinto, el que tacha, es naranja.',
     [(74.5, 78.5, 'Durante medio siglo, por cada cuatro personas en la cumbre moría una.'), (78.8, 82.8, 'Hoy ronda una por cada diez, según quién lleve la cuenta.')]),
    ('esqueleto', 83, 'La pirámide del principio, pero ahora la pintura se retira hasta los huesos: dos rectas y un número. Debajo, el subrayado naranja, que se apaga.',
     'El trazo que tacha se acuesta y es una arista.',
     [(83.6, 89.0, '«…solo el esqueleto de un nombre, todo roca y hielo y tormenta y abismo.» / Fosco Maraini')]),
]

# lo que el video afirma ↔ el fragmento literal de ochomiles-web/k2/index.html que lo sostiene
DATOS = [
    ('1856, teodolito', 'En 1856, el teniente Thomas Montgomerie'), ('a más de doscientos kilómetros', 'A más de doscientos kilómetros'),
    ('el orden de una libreta', 'el orden en que el topógrafo anotó el pico'), ('no eran nombres', 'No era un nombre: era una etiqueta de trabajo'),
    ('al K1 le devolvieron su nombre', 'K1 resultó ser el Masherbrum'), ('nadie supo decir cuál era', 'nadie supo decir cómo se llamaba'),
    ('«Chogori» apenas se oye en el valle', 'apenas hay rastro de su uso en el valle'), ('Ketu', 'Así pronuncian «K2» los baltís'),
    ('agosto de 1953, enfermo, tormenta', 'Agosto de 1953. Art Gilkey enferma a 7 700 metros y sus compañeros deciden bajarlo envuelto en una tienda, en plena tormenta'),
    ('uno resbala y arrastra a los demás', 'Uno resbala y arrastra a los demás'), ('Schoening, solo, a cinco', 'Pete Schoening detiene él solo la caída de cinco hombres con un piolet clavado detrás de una roca'),
    ('un alud se lleva a Gilkey', 'Horas después, un alud se lleva a Gilkey'), ('Bonatti y Mehdi suben el oxígeno', 'Walter Bonatti y Amir Mehdi les habían subido las botellas'),
    ('al raso, a más de ocho mil metros', 'vivaquear al raso a más de ocho mil metros'), ('1954', '31 de julio de 1954'), ('los dedos de los pies', 'perdió los dedos de los pies'),
    ('cincuenta años', 'tardó cincuenta años en ponerse de acuerdo'), ('1 de agosto de 2008', 'El 1 de agosto, un bloque del serac arrancó las cuerdas fijas'),
    ('once', 'Entre ese día y el siguiente murieron once alpinistas'), ('16 de enero de 2021, 16:58', '16 de enero de 2021, 16:58'),
    ('nadie en invierno', 'Era el último ochomil sin ascensión invernal'), ('se esperan a diez metros', 'se esperan unos a otros a diez metros de la cima'),
    ('diez nepalíes', 'Diez alpinistas nepalíes'), ('ninguno quiso ser el primero', 'Ninguno quiso ser el primero'),
    ('una por cada cuatro', 'Durante medio siglo, por cada cuatro personas en la cumbre moría una'), ('una por cada diez', 'ronda una muerte por cada diez cumbres, según quién lleve la cuenta'),
    ('Maraini', '«…solo el esqueleto de un nombre, todo roca y hielo y tormenta y abismo.'), ('8-6-1-1', '8 611 m'),
]

# los cuadros de los que se compone la pieza: cuándo es suyo el compás y cuánto antes empieza a moverse la pintura
PLANOS = [('norte', 0, 0), ('teodolito', 3, .90), ('libreta', 7.4, .50), ('porteador', 13, .80), ('cinco', 22, .80), ('cuerda', 30, 0), ('repisa', 37, 1.90), ('serac', 48, .75),
          ('diez_lejos', 58, 0), ('diez', 66.6, .50), ('cuenta', 74, .70), ('esqueleto', 83, .70)]
ORDEN = [p[0] for p in PLANOS]


def corte(k):
    """fotogramas [a, b) que pinta cada cuadro"""
    i = ORDEN.index(k)
    f = lambda j: round((PLANOS[j][1] - PLANOS[j][2]) * FPS)
    return f(i), (f(i + 1) if i + 1 < len(PLANOS) else round(DURACION * FPS))


T = {k: (a, (ESCENAS[i + 1][1] if i + 1 < len(ESCENAS) else DURACION)) for i, (k, a, *_) in enumerate(ESCENAS)}


def web():
    s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'ochomiles-web', 'k2', 'index.html'), encoding='utf-8').read()
    s = re.sub(r'<(script|style)[\s\S]*?</\1>|<!--[\s\S]*?-->', '', s)
    s = html.unescape(re.sub(r'<[^>]+>', '', s))
    return re.sub(r'[\s\u00a0\u202f\u2009]+', ' ', s)


def comprueba():
    w, mal = web(), 0
    for dicho, fuente in DATOS:
        if fuente not in w:
            mal += 1
            print('  ✗ no está en la web:', dicho, '←', fuente)
    print(f'datos contrastados con la web: {len(DATOS) - mal}/{len(DATOS)}')
    ant = -1.0
    for k, _, _, _, ts in ESCENAS:
        for a, b, t in ts:
            v = len(t.replace(' / ', ' ')) / (b - a)
            aviso = ('   ← rápido' if v > 19.5 else '') + ('   ← se pisa con el anterior' if a < ant else '') + ('' if T[k][0] <= a else '   ← fuera de escena')
            mal += bool(aviso)
            ant = b
            print(f'{a:5.1f}–{b:5.1f}  {v:4.1f} car/s  {t}{aviso}')
    return mal


if __name__ == '__main__':
    print('vueltas del motivo:', VUELTAS)
    for k, (a, b) in T.items():
        print(f'{a:5.1f} – {b:5.1f} s  {k}')
    raise SystemExit(1 if comprueba() else 0)
