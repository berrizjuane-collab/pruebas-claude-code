"""guion.py — «La segunda vez»: escenas, compases y textos del video del Broad Peak. Aquí están todos los tiempos.

    python3 guion.py        → tabla de tiempos y comprobación de lectura

La pieza dura 23 compases, uno por cada metro que separa el Rocky Summit de la cima. Cada compás, 3,8 s: 114 fotogramas.
Entre el 22 y el 23 hay un calderón: doce segundos fuera de la cuenta, sin pulso, para el 30 de julio de 2026. Es lo único que ocurre una sola vez.
"""
FPS = 30
COMPAS = 3.8
PULSO = COMPAS / 4                                         # 0,95 s: 63,2 pulsaciones por minuto
COMPASES = 23
COLA = 1.6
CALDERON = 12.0                                            # el compás se detiene antes del 23 y sigue donde estaba
SIN_CALDERON = COMPASES * COMPAS + COLA                    # 89,0 s: lo que dura la música contada
TOTAL = SIN_CALDERON + CALDERON                            # 101,0 s
c = lambda n: (n - 1) * COMPAS                             # dónde empieza el compás n (de 1 a 23), sin contar el calderón

#           nombre, primer compás, compases, de estrecho a ancho
ESCENAS = [
    ('punta', 1, 3, 'una punta → una cresta'),
    ('cruce', 4, 3, 'un hombre que baja → otro que sube'),
    ('cima57', 7, 2, 'juntos, al atardecer'),
    ('chogolisa', 9, 2, 'un hombre → nadie'),
    ('cima84', 11, 2, 'un hombre → una mujer a su lado'),
    ('vuelo', 13, 2, 'un corredor → un ala'),
    ('antecima', 15, 3, 'un hombre en lo más alto → la arista sigue'),
    ('anos', 18, 2, 'veinticinco capas de hielo'),
    ('segunda', 20, 3, 'el mismo cuadro, ancho desde el principio'),
    ('fila', 23, 0, 'una persona → diez → solo nieve → diez nombres'),            # el calderón: cero compases
    ('linea', 23, 1, 'la montaña → el horizonte'),
]


def tramo(k):
    """cuándo empieza y cuándo acaba la escena k, en segundos de película"""
    n, a, m, _ = ESCENAS[k]
    if n == 'fila':
        return c(a), c(a) + CALDERON
    return (c(a) + CALDERON, TOTAL) if n == 'linea' else (c(a), c(a + m))


# estilo, entra, sale, texto. Estilos: titulo, sub, fecha (Archivo), frase (Newsreader), cifra, estrecha y ancha (la misma frase, dos veces)
TEXTOS = [
    ('titulo', 2.05, 6.45, 'BROAD PEAK'),
    ('sub', 3.60, 6.45, 'Faichan Kangri · 8 051 metros'),
    ('fecha', 6.55, 10.97, '1892'),
    ('frase', 6.65, 10.97, 'Martin Conway ve una montaña que no termina en punta.\nLa llama «la cima ancha».'),
    ('fecha', 11.95, 15.55, '9 de junio de 1957'),
    ('frase', 12.15, 15.55, 'Kurt Diemberger\nbaja de la cima.'),
    ('frase', 16.10, 19.20, 'Hermann Buhl todavía sube,\ndespacio.'),
    ('frase', 19.55, 22.75, 'Diemberger da media vuelta\npara acompañarlo.'),
    ('frase', 23.90, 26.60, 'Llegan juntos,\nal atardecer.'),
    ('sub', 26.85, 30.35, 'Primera ascensión:\ncuatro hombres,\nsin oxígeno\nembotellado\nni porteadores\nde altura'),
    ('frase', 31.15, 34.95, 'Dieciocho días después,\nen el Chogolisa,\nuna cornisa cede\nbajo Hermann Buhl.'),
    ('frase', 35.35, 37.75, 'Su cuerpo nunca se encontró.'),
    ('fecha', 38.60, 41.75, '1984'),
    ('frase', 38.80, 41.75, 'Veintisiete años\ndespués, Diemberger\nvuelve a la cima.'),
    ('frase', 42.00, 45.35, 'Con Julie Tullis,\nla primera británica\nen subir un ochomil.'),
    ('fecha', 46.05, 49.95, '2022'),
    ('frase', 46.20, 49.95, 'Benjamin Védrines,\ndel campo base a la cima:'),
    ('cifra', 47.45, 49.95, '7 horas y 28 minutos'),
    ('frase', 50.60, 53.05, 'Y despega\nen parapente.'),
    ('fecha', 54.15, 59.00, '6 de marzo de 1988'),
    ('frase', 54.35, 59.00, 'Maciej Berbeka, a 8 028 metros.\nNadie había subido tan alto\nen invierno en el Karakórum.'),
    ('estrecha', 59.65, 64.45, 'La cima verdadera seguía al final de la arista.'),
    ('cifra', 61.75, 64.45, '23 metros\nmás arriba'),
    ('frase', 66.60, 71.75, '¿Cuánto pesan veintitrés metros?'),
    ('frase', 72.95, 75.95, 'Volvió veinticinco años después.'),
    ('fecha', 76.30, 80.30, '5 de marzo de 2013'),
    ('frase', 78.15, 80.30, 'La primera invernal.'),
    ('frase', 80.70, 84.20, 'Maciej Berbeka y Tomasz Kowalski\nno regresaron del descenso.'),
    ('fecha', 84.40, 88.56, '30 de julio de 2026'),
    ('frase', 84.90, 88.58, 'Una avalancha, camino de la cima.'),
    ('frase', 86.40, 88.60, 'Diez alpinistas no regresaron.'),
    ('ancha', 96.70, 100.75, 'La cima verdadera seguía al final de la arista.'),
]

# los diez, por orden alfabético; el país, en la web. Se escriben en la nieve, uno a uno, y se quedan hasta que el blanco se hace horizonte
NOMBRES = ['Gyalu Sherpa', 'Kili Pemba Sherpa', 'Mallory Geis', 'Nadhira Al Harthy', 'Nawang Thindu Sherpa', 'Nima Sherpa', 'Nirmal Purja', 'Pur Bahadur Gurung', 'Sohail Sakhi', 'Wang Zhong']
ESCRIBE = (89.15, .24, .78)                                # cuándo empieza el primero, cada cuánto empieza otro y lo que se tarda en escribirlo


# ---------------------------------------------------------------- lo que ven a la vez la cámara, el título y la música
CRAC = 1.9                                                 # la primera grieta
ABRE = (1.9, 5.5)                                          # la montaña se da la vuelta: de punta a cresta
AZ0, GIRO = 351.0, 83.0                                    # la cámara va del nornoroeste (351°) al oeste (268°)
CORNISA = c(10)                                            # 34,2 s
LUCES = (97.50, 98.70)                                     # se apaga el Rocky Summit; un poco después, la cima


def giro(t):
    """cuánto se ha rodeado la montaña, 0..1: sale de golpe con la grieta y tarda en posarse"""
    import numpy as np
    u = np.clip((np.asarray(t, float) - ABRE[0]) / (ABRE[1] - ABRE[0]), 0, 1)
    return 1 - (1 - u) ** 3.2


def ancho(t):
    """la anchura que se ve de una línea que gira: L · sen θ. La misma curva abre la cresta, las letras y el acorde"""
    import numpy as np
    return np.sin(np.radians(GIRO * giro(t))) / np.sin(np.radians(GIRO))


def escena(t):
    for k in range(len(ESCENAS)):
        a, b = tramo(k)
        if a <= t < b or k == len(ESCENAS) - 1:
            return k


if __name__ == '__main__':
    print(f'{COMPASES} compases de {COMPAS} s + calderón de {CALDERON:.0f} s + cola = {TOTAL:.1f} s')
    for k, (n, a, m, q) in enumerate(ESCENAS):
        print(f'{n:10s} ' + (f'compases {a:2d}–{a + m - 1:2d}' if m else 'fuera de compás') + '  {:5.1f}–{:5.1f} s   '.format(*tramo(k)) + q)
    mal = 0
    for e, a, b, x in TEXTOS:
        n = len(x.replace('·', ' ').split())
        pide = 0.7 + 0.24 * n
        ok = b - a >= pide - 1e-6
        mal += not ok
        print(f'{a:6.2f}–{b:5.2f}  {b - a:4.1f} s, pide {pide:3.1f} {"" if ok else "  ← CORTO"}  {e:9s}{x!r}')
    n, fin = sum(len(x.split()) for x in NOMBRES), c(23) + CALDERON + .35        # siguen enteros un tercio de segundo más, mientras el lienzo empieza a bajar
    pide = .7 + .24 * n
    mal += fin - ESCRIBE[0] < pide
    print(f'{ESCRIBE[0]:6.2f}–{fin:5.2f}  {fin - ESCRIBE[0]:4.1f} s, pide {pide:3.1f}   los diez nombres ({n} palabras)')
    print('todo se lee' if not mal else f'{mal} textos cortos')
