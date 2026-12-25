"""guion.py — «A hombros»: escenas, compases y textos del video del Gasherbrum II. Aquí están todos los tiempos.

    python3 guion.py        → tabla de tiempos y comprobación de lectura

La pieza anda a 90 pasos por minuto. Un paso son 20 fotogramas; un compás, cuatro pasos. 33 compases: 88 segundos.
"""
FPS = 30
PASO = 2 / 3                                               # un paso, un pulso
COMPAS = 4 * PASO
COMPASES = 33
TOTAL = COMPASES * COMPAS                                  # 88,0 s
c = lambda n: n * COMPAS                                   # dónde empieza el compás n (de 0 a 32)
p = lambda n: n * PASO                                     # y el paso n (de 0 a 131)

#           nombre, primer compás, compases, qué pesa
ESCENAS = [
    ('anda', 0, 4.5, 'una montaña a la espalda de un hombre'),
    ('caravana', 4.5, 5, 'veinticinco kilos'),
    ('bidones', 9.5, 3.5, 'nada: es de noche y los bidones están vacíos'),
    ('vivac', 13, 4, 'una noche'),
    ('cordada', 17, 5, 'la otra'),
    ('invierno', 22, 2.5, 'el frío'),
    ('alud', 24.5, 2, 'la nieve'),
    ('mano', 26.5, 2, 'un compañero'),
    ('amarres', 28.5, 4.5, 'nada'),
]

# estilo, entra, sale, texto. Estilos: carga (esténcil sobre la propia carga), fecha (esténcil), frase (Literata), titular (esténcil grande)
TEXTOS = [
    ('carga', 1.00, 12.0, 'GASHERBRUM II'),
    ('carga', 1.70, 12.0, '8 035 M'),
    ('frase', 6.90, 11.70, 'Todo lo que hay\nen el campo base\nha subido a la espalda\nde un porteador balti.'),
    ('frase', 13.40, 16.50, 'Cada porteador carga\nunos 25 kilos.'),
    ('frase', 16.80, 20.40, 'Cada carga lleva su número.\nLa montaña, también: K4, 1856.'),
    ('frase', 20.67, 25.02, 'Unos ocho días de marcha, casi todos\nsobre los 63 km del glaciar del Baltoro.'),
    ('frase', 28.40, 34.00, 'Al caer la noche suelen juntarse a cantar.\nEl ritmo lo marcan los bidones vacíos.'),
    ('fecha', 36.60, 42.20, '7 de julio de 1956'),
    ('frase', 37.00, 42.20, 'Fritz Moravec, Josef Larch\ny Hans Willenpart llegan a la cima\ntras una noche de vivac.'),
    ('fecha', 47.00, 57.90, '12 de agosto de 1975'),
    ('frase', 47.40, 52.10, 'Halina Krüger-Syrokomska\ny Anna Okopińska'),
    ('frase', 52.70, 57.90, 'El primer ochomil subido\npor una cordada\nsolo de mujeres.'),
    ('fecha', 59.40, 65.00, '2 de febrero de 2011, 11:28'),
    ('frase', 59.80, 65.00, 'Simone Moro, Denis Urubko\ny Cory Richards.\nLa primera invernal\nde un ochomil de Pakistán.'),
    ('frase', 66.50, 70.65, 'Al bajar hacia el campo base,\nun alud los arrastra unos 150 metros.'),
    ('frase', 72.20, 75.90, 'Moro logra\nliberarse y saca\nde la nieve\na los otros dos.'),
    ('titular', 77.40, 80.30, 'SOLTANDO LOS AMARRES'),
    ('frase', 80.60, 84.40, 'Dejan la carga, recogen su paga\ny emprenden la vuelta hacia Askole.'),
    ('frase', 84.70, 88.60, 'Ninguna\nexpedición\nllega sola.'),
]

ALUD = c(24.5) + PASO                                      # 66,0 s: aquí se corta la música en seco
GOLPE = c(26.5)                                            # 70,67 s: vuelve con un solo golpe
SUELTA = c(28.5)                                           # 76,0 s: la carga llega al suelo


def escena(t):
    for k, (n, a, m, _) in enumerate(ESCENAS):
        if c(a) <= t < c(a + m) or k == len(ESCENAS) - 1:
            return k


def pide(x):
    """segundos que hacen falta para leerlo sin correr"""
    return 0.7 + 0.24 * len(x.replace('·', ' ').split())


if __name__ == '__main__':
    print(f'{COMPASES} compases de {COMPAS:.3f} s = {TOTAL:.1f} s')
    for n, a, m, q in ESCENAS:
        print(f'{n:10s} compases {a:4.1f}–{a + m:4.1f}  {c(a):5.1f}–{c(a + m):5.1f} s   pesa: {q}')
    mal = 0
    for e, a, b, x in TEXTOS:
        ok = min(b, TOTAL) - a >= pide(x) - 1e-6
        mal += not ok
        print(f'{a:6.2f}–{b:5.2f}  {b - a:4.1f} s, pide {pide(x):3.1f} {"" if ok else "  ← CORTO"}  {e:8s}{x!r}')
    print('todo se lee' if not mal else f'{mal} textos cortos')
