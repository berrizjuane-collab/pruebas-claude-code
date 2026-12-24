"""guion.py — «Un solo trazo». Los tiempos y los textos, y de dónde sale cada dato.

    python3 guion.py            comprueba que dé tiempo a leer, que nada se pise y que cada dato esté, palabra por palabra, en la web
    python3 guion.py tabla      lo mismo, en Markdown

Trece golpes. El primero en 0 y el último en 82,8 s. Entre golpe y golpe caben nueve latidos: dos, más tres, más cuatro.
"""
import html
import os
import re
import sys

FPS = 30
GOLPE = 6.9            # 207 fotogramas
LATIDO = GOLPE / 9     # 23 fotogramas: 78 por minuto
FIN = 88.0
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'ochomiles-web', 'makalu', 'index.html')


def g(c, l=0.0):
    return round(c * GOLPE + l * LATIDO, 3)


# (golpe, latidos que dura, título, qué se ve)
ESCENAS = [
    (0, 0, 9, 'El trazo', 'Cielo de llamas. Un pincel enorme, cargado de negro, sube de un tirón hasta la cima y cae por el otro lado: es el Makalu'),
    (1, 0, 9, 'Kāla', 'El trazo no se detiene: sigue bajando y tapa el cuadro. Entre las cerdas, un instante, oro y llamas: Mahakala, el protector, a medio ver'),
    (2, 0, 9, 'El valle escondido', 'El negro lleva menos pintura y se abre. En los huecos, el Barun: bosque, un chorten, piolets apoyados en la piedra y humo de enebro'),
    (3, 0, 9, 'La tormenta', '1954. El viento inclina las cerdas. Una cordada se para, de espaldas, con la nieve de lado; el negro se cierra sobre ella'),
    (4, 0, 9, 'Dos', '15 de mayo de 1955. Una sola rendija de luz: dos hombres en una punta de nieve donde no cabe nadie más'),
    (5, 0, 9, 'Tres', '16 de mayo. La rendija se ensancha: los tres abrazados (la ilustración de personas)'),
    (6, 0, 9, 'Cuatro', '17 de mayo. Otros cuatro, de uno en uno, cada cual atento a la cuerda del siguiente'),
    (7, 0, 9, 'Los nueve', 'Las tres rendijas se abren a la vez y se tocan. Los nueve en un mismo cuadro, cada día con su luz; por una vez el negro no ocupa ni la mitad'),
    (8, 0, 5, 'Rendija · 1961', 'El negro vuelve. Mulgrew sentado en la nieve, de espaldas; muy abajo, una luz pequeña: Hillary, que dirige desde allí'),
    (8, 5, 5, 'Rendija · 1981', 'Un hombre solo, mínimo, en una arista enorme. No hay cuerda, porque no hay a quién atarla'),
    (9, 1, 5, 'Rendija · 1990', 'Una mujer en el pilar oeste, de perfil, mirando hacia arriba; el sol le llega antes que a la pared'),
    (9, 6, 6, 'Rendija · 1997', 'La cara oeste, una pared sin luz. Dos cascos quietos sobre una repisa. Nada más'),
    (10, 3, 6, 'Rendija · 2009', 'Dos hombres doblados contra un viento que arranca la nieve de la roca. Cada rendija ha sido más estrecha que la anterior'),
    (11, 0, 9, 'Un solo trazo', 'La cámara se va hacia atrás sin parar. Todo lo visto cabía en un solo trazo. Alrededor hay miles, y entre todos son la montaña, entera por primera vez'),
    (12, 0, (FIN - 12 * GOLPE) / LATIDO, 'El siguiente', 'Último golpe: al lado del nuestro cae otro trazo, igual de negro, igual de grande. Nadie lo firma. Las llamas siguen'),
]

# (entra, sale, texto, estilo, lo que dice la web)
TEXTOS = [
    (g(0, 3), g(0, 8.4), 'Makalu · 8 485 m', 'titulo', ['8 485 m', 'quinta montaña de la Tierra']),
    (g(1, .5), g(1, 4.2), 'Mahā Kāla: el gran negro.', 'frase', ['Mahā es grande. Kāla es negro', 'El gran negro']),
    (g(1, 4.6), g(1, 8.7), 'Kāla es negro. Y también es el tiempo.', 'frase', ['Kāla es negro, y es también el tiempo que todo lo consume']),
    (g(2, .5), g(2, 4.4), 'El Barun, un valle oculto:', 'frase', ['La tradición budista cuenta el Barun entre los beyul , valles ocultos']),
    (g(2, 4.4), g(2, 8.7), 'refugio para tiempos difíciles.', 'frase', ['bendijo como refugio para tiempos difíciles']),
    (g(3, .5), g(3, 3.0), '1954', 'fecha', ['1954']),
    (g(3, 3.2), g(3, 8.2), 'Las tormentas los paran a 7 100 m.', 'frase', ['las tormentas la detuvieron a 7 100 m']),
    (g(4, .3), g(4, 4.0), '15 de mayo de 1955', 'fecha', ['El 15 de mayo de 1955']),
    (g(4, 4.2), g(4, 8.7), 'Terray y Couzy.', 'nombres', ['Lionel Terray y Jean Couzy pisaron la cima']),
    (g(5, .3), g(5, 3.4), '16 de mayo', 'fecha', ['El 16 subieron']),
    (g(5, 3.6), g(5, 8.7), 'Franco, Magnone y Gyalzen Norbu.', 'nombres', ['Jean Franco, Guido Magnone y el sirdar Gyalzen Norbu']),
    (g(6, .3), g(6, 3.8), '17 de mayo', 'fecha', ['el 17, otros cuatro']),
    (g(6, 4.0), g(6, 8.7), 'Otros cuatro.', 'nombres', ['el 17, otros cuatro']),
    (g(7, .5), g(7, 4.2), 'Todos subieron.', 'frase', ['Toda la expedición llegó arriba', 'todos subieron y todos volvieron']),
    (g(7, 4.4), g(7, 8.6), 'Todos volvieron.', 'frase', ['todos subieron y todos volvieron']),
    (g(8, .3), g(8, 4.8), '1961 · A Mulgrew le cuesta las dos piernas.', 'rendija', ['1961', 'Peter Mulgrew sufrió una embolia pulmonar; la congelación le costó las dos piernas']),
    (g(8, 5.3), g(9, .8), '1981 · Kukuczka, solo y sin oxígeno.', 'rendija', ['1981', 'Jerzy Kukuczka abre solo y sin oxígeno una vía nueva']),
    (g(9, 1.3), g(9, 5.8), '1990 · Kitty Calhoun, la primera mujer.', 'rendija', ['1990', 'Primera mujer Kitty Calhoun llega a la cumbre']),
    (g(9, 6.3), g(10, 2.8), '1997 · Cara oeste. Khabibullin y Bugachevsky no vuelven.', 'rendija', ['1997', 'Salavat Khabibullin e Igor Bugachevsky mueren en la montaña']),
    (g(10, 3.3), g(10, 8.7), '2009 · Moro y Urubko, el primer invierno.', 'rendija', ['2009', 'Simone Moro y Denis Urubko firman la primera invernal']),
    (g(11, 1.0), g(11, 4.8), '«Los conquistadores de lo inútil»', 'cita', ['Los conquistadores de lo inútil Lionel Terray, 1961']),
    (g(11, 5.0), g(12, .9), 'Terray lo llamó inútil. Y le dedicó la vida.', 'frase', ['Terray llamaba inútil a la escalada, y aun así le dedicó la vida']),
    (g(12, 1.3), FIN - .1, 'Kāla', 'firma', ['Kāla El gran tiempo']),
]


# Las pinceladas que se ven y suenan: (empieza, acaba, fuerza, de dónde a dónde va en la pantalla: −1 izquierda, 1 derecha)
PINCEL = [
    (0.0, 1.05, 1.0, -.8, 0), (1.05, 2.0, .8, 0, .8), (g(0, 7.4), g(1), 1.0, .5, 0),
    *[(g(1, l), g(1, l + .55), .45, a, a) for l, a in ((.55, -.1), (2.0, .25), (3.5, -.3), (5.0, .05), (6.5, .2))],
    (g(2, .1), g(2, 2.6), .55, -.4, .5),
    (g(3, 7.2), g(4), .85, .8, -.2),
    (g(4, .15), g(4, 1.0), .75, .1, .1), (g(4, 8.3), g(5), .5, 0, 0),
    (g(5, .05), g(5, 1.2), .6, 0, 0), (g(5, 8.3), g(6), .5, .2, -.3),
    *[(g(6, 4.78 + k), g(6, 5.35 + k), .62, -.6 + .4 * k, -.6 + .4 * k) for k in range(4)],
    (g(7, 0), g(7, .8), .8, -.7, .7), (g(7, 8.35), g(8, .1), 1.0, .7, -.7),
    (g(8, .5), g(8, 1.4), .45, -.3, -.3), (g(8, 4.7), g(8, 5.5), .6, -.6, .6), (g(9, .7), g(9, 1.5), .7, 0, 0), (g(9, 5.6), g(9, 6.4), .4, .2, 0), (g(10, 2.6), g(10, 3.4), .8, .7, -.5),
    (g(12, 0), g(12, .35), 1.0, .1, .12),
]


def web():
    s = open(WEB, encoding='utf8').read()
    s = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style).*?</\1>', ' ', s)))
    return re.sub(r'\s+', ' ', s)


def revisa():
    s, mal = web(), 0
    fin = 0
    for i, (a, b, t, est, dice) in enumerate(TEXTOS):
        necesita = 0.7 + len(t) / 17            # segundo escaso para encontrarlo y 17 letras por segundo para leerlo
        for q in dice:
            if q not in s:
                mal += 1
                print('NO ESTÁ EN LA WEB:', q)
        if b - a < necesita:
            mal += 1
            print(f'no da tiempo: {t!r} dura {b - a:.2f} s y pide {necesita:.2f}')
        if a < fin - 1e-6:
            mal += 1
            print('se pisa con el anterior:', t)
        fin = b
    t = 0
    for c, l, d, nom, _ in ESCENAS:
        if abs(g(c, l) - t) > 2e-3:        # los tiempos van redondeados a la milésima
            mal += 1
            print('hueco antes de', nom, t, g(c, l))
        t = round(g(c, l) + d * LATIDO, 3)
    if abs(t - FIN) > 2e-3 or any(abs(x * FPS - round(x * FPS)) > 1e-6 for x in (GOLPE, LATIDO)):
        mal += 1
        print('el total no cuadra', t)
    return mal


def tabla():
    print('| Tiempo | Escena | Qué se ve | En pantalla |\n|---|---|---|---|')
    f = lambda x: f'{x:.1f}'.replace('.', ',')
    for c, l, d, nom, ve in ESCENAS:
        a, b = g(c, l), g(c, l) + d * LATIDO
        tx = ' <br> '.join(t for x, _, t, _, _ in TEXTOS if a - 1e-6 <= x < b - 1e-6)
        print(f'| {f(a)}–{f(b)} | **{nom}** | {ve}. | {tx} |')


if __name__ == '__main__':
    if 'tabla' in sys.argv:
        tabla()
    else:
        m = revisa()
        print(f'{len(TEXTOS)} textos, {sum(len(t[4]) for t in TEXTOS)} citas de la web, {len(ESCENAS)} escenas, {FIN:.0f} s:', 'todo cuadra' if not m else f'{m} fallos')
        sys.exit(bool(m))
