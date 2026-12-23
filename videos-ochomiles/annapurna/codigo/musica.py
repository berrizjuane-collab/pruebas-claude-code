"""musica.py — la canción de cuna del cuenco. Partitura original sobre los tiempos de guion.py.

    python3 musica.py ../salida/musica.wav [hasta_compás]

Idea: una melodía de cuna en 6/8 (la–re–mi, un balanceo de 2+1) que se llena como un cuenco: cada compás añade una capa.
En la cumbre la dicen todos. En cuanto se pierden los guantes se queda sola, en menor, y empieza a perder notas.
Pistas en corcheas dentro del compás; las alturas, en notación inglesa (D5 = re5).
"""
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import sonido as S
from guion import COMPAS, CORCHEA, DURACION, T, granos_cifra

E = CORCHEA
NOTA = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def n_(s):
    return 12 * (int(s[-1]) + 1) + NOTA[s[0]] + s.count('#') - s[1:].count('b')


#            programa GM, ganancia dB, paneo, anchura, paso alto, envío a la sala
PISTAS = dict(
    kalimba=(108, 5.0, -0.12, 0.8, 90, 0.9), arpa=(46, 1.0, 0.28, 0.9, 60, 1.0), celesta=(8, 0.0, 0.35, 0.8, 200, 1.2),
    clarinete=(71, 7.0, -0.25, 0.6, 120, 1.0), flauta=(73, 0.5, 0.18, 0.6, 200, 1.4), voces=(53, -1.0, 0.0, 1.2, 140, 1.5),
    trompas=(60, 0.5, -0.30, 0.9, 80, 1.3), violines=(48, 2.0, -0.15, 1.1, 180, 1.2), violas=(49, 1.5, 0.15, 1.1, 110, 1.1),
    chelo=(42, 3.5, 0.22, 0.6, 55, 0.9), bajos=(43, 2.5, 0.05, 0.7, 30, 0.5), pizz=(45, 9.0, -0.2, 0.9, 80, 0.9),
    tremolo=(44, 4.0, 0.1, 1.2, 120, 1.2), timbal=(47, 1.0, 0.0, 0.8, 28, 1.0), taiko=(116, -2.0, 0.0, 0.8, 26, 0.9))


class Partitura:
    def __init__(self):
        self.r = np.random.default_rng(1950)
        self.P = {k: [] for k in PISTAS}
        self.X = {k: [] for k in PISTAS}

    def pon(self, pista, compas, texto, vel, legato=0.98, octava=0, hum=0.006):
        """texto: 'A4:2 D5:1 _:3' — nota:corcheas, _ es silencio, + une notas de un acorde"""
        t = compas * COMPAS
        for tok in texto.split():
            a, d = tok.split(':')
            d = float(d) * E
            if a != '_':
                fuerte = 7 if abs((t / COMPAS) % 1) < 1e-6 else (3 if abs((t / COMPAS) % 0.5) < 1e-6 else 0)
                for q in a.split('+'):
                    self.P[pista].append((max(0.0, t + self.r.normal(0, hum)), d * legato, n_(q) + 12 * octava, int(vel + fuerte + self.r.normal(0, 2.5))))
            t += d

    def expr(self, pista, *pts):
        self.X[pista] += [(c * COMPAS, v) for c, v in pts]


# el tema: cuatro compases de balanceo. Las notas largas caen en el segundo y el cuarto
TEMA = ['A4:2 D5:1 E5:2 D5:1', 'F#5:3 E5:1 D5:1 B4:1', 'D5:2 E5:1 A4:3', 'B4:2 C#5:1 E5:3']


def partitura():
    p = Partitura()
    c = {k: v[2] for k, v in T.items()}

    # ── el cuenco (0–2): un golpe de bronce, granos y la melodía casi hablada
    p.pon('kalimba', 1, TEMA[0], 62, 2.0)
    p.pon('kalimba', 2, TEMA[1], 66, 2.0)
    p.pon('arpa', 2, 'D3:3 A3:3', 46, 2.0)

    # ── la montaña (3–5): entran bajo, arpa, clarinete y voces, uno por compás
    m = c['montana']
    for k, (tema, bajo, arp) in enumerate(((TEMA[0], 'D3', 'D3:1 A3:1 E4:1 F#4:1 E4:1 A3:1'), (TEMA[1], 'B2', 'B2:1 F#3:1 D4:1 A4:1 D4:1 F#3:1'),
                                            ('G5:2 F#5:1 E5:2 A4:1', 'G2', 'G2:1 D3:1 B3:1 A2:1 E3:1 C#4:1'))):
        p.pon('kalimba', m + k, tema, 70, 1.8)
        p.pon('arpa', m + k, arp, 52 + 4 * k, 2.2)
        p.pon('chelo', m + k, f'{bajo}:6' if k < 2 else 'G2:3 A2:3', 62)
        if k > 0:
            p.pon('clarinete', m + k, tema, 58)
        p.pon('voces', m + k, ('A3+D4:6', 'A3+D4:6', 'B3+D4:3 A3+C#4:3')[k], 54)
    p.expr('voces', (m, 0.25), (m + 3, 0.62))
    p.expr('chelo', (m, 0.45), (m + 3, 0.7))
    p.expr('clarinete', (m + 1, 0.55), (m + 3, 0.8))

    # ── los ríos (6–8): cuatro voces de arpa y cuerda que entran cada medio compás, y no paran
    m = c['rios']
    rio = [('arpa', 0, 0), ('celesta', 1, 1), ('pizz', 2, 0), ('kalimba', 3, 0)]
    arm = [('F#4', 'A4', 'D5', 'E5'), ('F#4', 'A4', 'D5', 'E5'), ('G4', 'B4', 'D5', 'F#5'), ('G4', 'B4', 'D5', 'A5'), ('G4', 'B4', 'E5', 'F#5'), ('G4', 'A4', 'C#5', 'E5')]
    for pista, entra, oc in rio:
        for h in range(entra, 6):
            q = arm[h]
            g = {0: (0, 1, 2, 3, 2, 1), 1: (3, 2, 1, 2, 3, 1), 2: (0, 2, 0, 1, 3, 1), 3: (2, 3, 1, 0, 1, 2)}[entra]
            t = ' '.join(f'{q[i]}:0.5' for i in g)
            p.pon(pista, m + h / 2, t, 50 + 2 * h - (4 if pista == 'pizz' else 0), 1.6, oc)
    for k, (tema, b, col) in enumerate(((TEMA[0], 'F#2:6', 'A3+D4+F#4:6'), ('A5:3 G5:1 F#5:1 E5:1', 'G2:6', 'B3+D4+F#4:6'), (TEMA[3], 'E2:3 A2:3', 'B3+E4+G4:3 A3+E4+G4:3'))):
        p.pon('flauta', m + k, tema, 72)
        p.pon('violines', m + k, tema, 60, 1.03)
        p.pon('violas', m + k, col, 58, 1.03)
        p.pon('bajos', m + k, b, 62, 1.02)
        p.pon('voces', m + k, col, 50, 1.03)
    p.expr('violines', (m, 0.35), (m + 2, 0.72), (m + 3, 0.6))
    p.expr('violas', (m, 0.35), (m + 2.5, 0.7), (m + 3, 0.35))
    p.expr('bajos', (m, 0.5), (m + 2.5, 0.7), (m + 3, 0.4))
    p.expr('voces', (m + 0.01, 0.5), (m + 2.5, 0.75), (m + 3, 0.3))
    p.expr('flauta', (m, 0.6), (m + 3, 0.8))

    # ── Shiva (9–11): se retiran las capas; el cuenco, vacío, y una flauta que pide
    m = c['shiva']
    p.pon('clarinete', m, 'F#4:2 B4:1 C#5:2 B4:1', 56)
    p.pon('arpa', m, 'B2:1 F#3:1 C#4:1 D4:3', 48, 2.0)
    p.pon('chelo', m, 'B2:12', 50)
    p.pon('flauta', m + 2, 'B4:2 E5:1 F#5:3', 60)
    p.pon('chelo', m + 2, 'E2:3 F#2:3', 46)
    p.expr('clarinete', (m, 0.75), (m + 1, 0.35))
    p.expr('chelo', (m, 0.6), (m + 1, 0.4), (m + 1.9, 0.12), (m + 2, 0.45), (m + 3, 0.3))
    p.expr('flauta', (m + 2, 0.7), (m + 2.6, 0.85), (m + 3, 0.2))

    # ── los mapas (12–13): el tema en tonos que no son; tropieza y se corrige
    m = c['mapas']
    p.pon('pizz', m, 'D4:1 _:1 G4:1 A4:1 _:1 G4:1', 66, 0.8)
    p.pon('pizz', m + 1, 'Eb4:1 _:1 A4:1 Bb4:1 A4:1 C#5:1', 72, 0.8)
    p.pon('clarinete', m, '_:3 D5:2 G5:1', 60)
    p.pon('clarinete', m + 1, 'Eb5:2 A4:1 C#5:3', 66)
    p.pon('bajos', m, 'G2:6', 54)
    p.pon('bajos', m + 1, 'Eb2:3 A2:3', 60)
    p.pon('tremolo', m, 'Bb3+D4:6 A3+Eb4:3 A3+G4:3', 58, 1.0)
    p.pon('timbal', m + 1, '_:3 A2:0.5 A2:0.5 A2:0.5 A2:0.5 A2:0.5 A2:0.5', 58, 1.2)
    p.expr('tremolo', (m, 0.15), (m + 1, 0.4), (m + 2, 0.95))
    p.expr('bajos', (m, 0.5), (m + 2, 0.95))
    p.expr('clarinete', (m, 0.7), (m + 2, 0.95))
    p.expr('timbal', (m + 1, 0.4), (m + 2, 1.0))

    # ── la cumbre (14–16): el tema, por fin entero y en manos de todos
    m = c['cumbre']
    tema = ('D5:2 G5:1 A5:2 G5:1', 'B5:3 A5:1 G5:1 E5:1', 'A5:2 D6:1 E6:2 F#6:1')
    arm = (('G2', 'B3+D4+A4:6', ('G3', 'B3', 'D4', 'A4')), ('G2', 'C#4+E4+A4:6', ('A3', 'C#4', 'E4', 'A4')), ('D2', 'A3+D4+F#4+A4:6', ('A3', 'D4', 'F#4', 'A4')))
    for k in range(3):
        b, col, q = arm[k]
        p.pon('violines', m + k, tema[k], 92 + 4 * k, 1.03)
        p.pon('violines', m + k, tema[k], 78, 1.03, -1)
        p.pon('trompas', m + k, tema[k], 84 + 5 * k, 1.0, -1)
        p.pon('flauta', m + k, tema[k], 84, 1.0)
        p.pon('violas', m + k, col, 80 + 4 * k, 1.03)
        p.pon('voces', m + k, col, 78 + 6 * k, 1.03)
        p.pon('bajos', m + k, f'{b}:6', 88, 1.02)
        p.pon('chelo', m + k, f'{b}:6', 84, 1.02, 1)
        for h in range(4):
            p.pon('arpa', m + k + h / 4, ' '.join(f'{x}:0.375' for x in (q if h % 2 == 0 else q[::-1])), 70 + 5 * k, 2.0, 0 if h < 2 else 1)
            p.pon('celesta', m + k + h / 4, ' '.join(f'{x}:0.375' for x in (q[::-1] if h % 2 == 0 else q)), 58 + 4 * k, 2.0, 0)
        p.pon('timbal', m + k, f'{b}:3 {b}:2 {b}:1', 78 + 8 * k, 1.5)
        p.pon('taiko', m + k, 'D3:6', 74 + 12 * k, 1.5)
    for q in ('violines', 'violas', 'voces', 'trompas', 'bajos', 'chelo', 'flauta'):
        p.expr(q, (m, 0.66), (m + 2, 0.92), (m + 2.55, 1.0), (m + 2.97, 0.80), (m + 3, 0.0))
    p.expr('timbal', (m, 0.75), (m + 2, 1.0))

    # ── los guantes (17–18): todo se corta. Queda la kalimba, en menor, y ya le faltan notas
    m = c['guantes']
    p.pon('kalimba', m, 'A4:2 D5:1 E5:2 D5:1', 60, 2.0)
    p.pon('kalimba', m + 1, 'F5:3 _:1 D5:2', 54, 2.0)
    p.pon('tremolo', m, 'A5+D6:12', 44, 1.0)
    p.expr('tremolo', (m, 0.10), (m + 1, 0.30), (m + 2, 0.45))

    # ── la bajada (19–22): alud, grieta, blanco
    m = c['bajada']
    p.pon('bajos', m, 'D2:6 Bb1:6 D2:9', 74, 1.02)
    p.pon('chelo', m, 'F3:2 E3:1 D3:3 Db3:6 D3:9', 66, 1.02)
    p.pon('tremolo', m, 'D4+F4:3 Eb4+G4:3 D4+E4:6', 74, 1.0)
    p.pon('taiko', m, 'D2:2 D2:1 _:3', 96, 1.5)
    p.pon('kalimba', m + 1, 'A4:2 _:1 E5:3', 48, 2.0)
    p.pon('kalimba', m + 2, 'A4:2 _:1 D5:3', 42, 2.0)
    p.pon('kalimba', m + 3, 'A4:6', 36, 2.0)
    p.expr('bajos', (m, 0.75), (m + 0.6, 1.0), (m + 1.2, 0.45), (m + 3, 0.30), (m + 3.6, 0.0))
    p.expr('chelo', (m, 0.75), (m + 1, 0.60), (m + 3, 0.30), (m + 3.6, 0.0))
    p.expr('tremolo', (m + 0.01, 0.55), (m + 0.6, 1.0), (m + 1, 0.42), (m + 2, 0.10), (m + 2.05, 0.0))

    # ── la cara sur (23–24): vuelve el pulso y todo sube, como la pared, en un solo gesto
    m = c['sur']
    p.pon('pizz', m, 'D3:1 A3:1 D4:1 E4:1 D4:1 A3:1', 74, 0.8)
    p.pon('pizz', m + 1, 'D3:1 A3:1 E4:1 F#4:1 E4:1 A3:1', 82, 0.8)
    p.pon('bajos', m, 'D2:6 D2:3 A2:3', 78, 1.02)
    p.pon('chelo', m, 'D3:2 E3:1 F3:2 G3:1 A3:2 C4:1 D4:3', 80, 1.03)
    p.pon('violas', m, 'A3:2 A3:1 C4:2 D4:1 E4:2 G4:1 A4:3', 74, 1.03)
    p.pon('violines', m, '_:3 F4:2 G4:1 A4:2 C5:1 D5:3', 78, 1.03)
    p.pon('trompas', m + 1, 'A3:2 C4:1 D4:3', 82, 1.0)
    p.pon('timbal', m, 'D2:2 D2:1 A2:3', 80, 1.4)
    p.pon('timbal', m + 1, 'D2:2 D2:1 A2:1 A2:1 A2:1', 88, 1.4)
    p.pon('taiko', m, 'D3:3 D3:3 D3:3 D3:1.5 D3:1.5', 84, 1.5)
    for q in ('chelo', 'violas', 'violines', 'bajos'):
        p.expr(q, (m - 0.01, 0.0), (m, 0.50), (m + 1.9, 1.0), (m + 2, 0.75))
    p.expr('trompas', (m + 1, 0.55), (m + 1.9, 1.0), (m + 2, 0.0))
    p.expr('timbal', (m, 0.7), (m + 2, 0.95))

    # ── las mujeres (25–27): se suman cuatro voces, cada una con su frase. En el último compás callan dos
    m = c['mujeres']
    p.pon('flauta', m, 'D5:2 G5:1 A5:2 G5:1 B5:3 A5:1 G5:1 E5:1', 78)
    p.pon('clarinete', m, '_:3 B4:2 C#5:1 D5:3 C#5:3', 72)
    p.pon('violines', m, 'B4:3 D5:3 G5:3 E5:3', 68, 1.03)
    p.pon('violas', m, '_:3 G4:3 G4:3 A4:3', 66, 1.03)
    p.pon('voces', m + 0.5, 'B3+D4+G4:3 B3+D4+G4:3 A3+C#4+E4:3', 66, 1.03)
    p.pon('arpa', m, 'G2:1 D3:1 B3:1 D4:1 B3:1 D3:1 E2:1 B2:1 G3:1 A2:1 E3:1 C#4:1', 62, 2.0)
    p.pon('bajos', m, 'G2:6 E2:3 A2:3', 66, 1.02)
    p.pon('violines', m + 2, 'F#5:2 E5:1 D5:3', 56, 1.03)                      # quedan estas dos
    p.pon('clarinete', m + 2, 'D5:2 C#5:1 B4:3', 58)
    p.pon('chelo', m + 2, 'B2:6', 52, 1.02)
    p.pon('arpa', m + 2, 'B2:1 F#3:1 D4:4', 48, 2.0)
    p.expr('flauta', (m - 0.01, 0.6), (m, 0.72), (m + 1.6, 0.9), (m + 1.95, 0.5), (m + 2, 0.0))
    p.expr('clarinete', (m, 0.7), (m + 1.5, 0.85), (m + 3, 0.35))
    p.expr('violines', (m + 0.01, 0.5), (m + 1.5, 0.82), (m + 2.2, 0.6), (m + 3, 0.2))
    p.expr('violas', (m + 0.01, 0.4), (m + 1.5, 0.8), (m + 1.95, 0.5), (m + 2, 0.0))
    p.expr('voces', (m + 0.4, 0.3), (m + 1.6, 0.8), (m + 1.98, 0.35), (m + 2, 0.0))
    p.expr('bajos', (m + 0.01, 0.55), (m + 1.6, 0.8), (m + 2, 0.3))
    p.expr('chelo', (m + 0.01, 0.0), (m + 1.99, 0.0), (m + 2, 0.55), (m + 3, 0.25))

    # ── el invierno (28): metal seco y aire
    m = c['invierno']
    p.pon('celesta', m, 'E6:1 _:1 A5:1 D6:1 _:2', 78, 0.7)
    p.pon('tremolo', m, 'D5+E5:6', 62, 1.0)
    p.pon('taiko', m, 'D2:3 _:3', 88, 1.5)
    p.pon('bajos', m, 'D2:6', 70, 1.0)
    p.expr('tremolo', (m - 0.01, 0.0), (m, 0.35), (m + 0.6, 0.65), (m + 1, 0.0))
    p.expr('bajos', (m, 0.8), (m + 1, 0.25))

    # ── la cifra (29–31): los granos llevan el pulso. Un acorde que se va apagando con ellos
    m = c['cifra']
    p.pon('chelo', m, 'B2:9 A2:9', 50, 1.02)
    p.pon('voces', m, 'F#3+B3+D4:9 E3+A3+D4:9', 52, 1.02)
    p.pon('kalimba', m + 1, 'F#5:3 _:3', 44, 2.0)
    p.pon('kalimba', m + 2, 'E5:2 _:1 D5:3', 42, 2.0)
    p.expr('chelo', (m, 0.45), (m + 3, 0.30))
    p.expr('voces', (m + 0.01, 0.55), (m + 1.0, 0.60), (m + 1.6, 0.22), (m + 2.3, 0.45), (m + 3, 0.12))

    # ── las banderas (32–33): la cuna regresa, incompleta
    m = c['lungta']
    p.pon('kalimba', m, 'A4:2 D5:1 E5:2 _:1', 60, 2.0)
    p.pon('kalimba', m + 1, 'F#5:3 _:1 D5:1 _:1', 62, 2.0)
    p.pon('arpa', m, 'G2:1 D3:1 B3:1 D4:3 A2:1 E3:1 C#4:1 E4:3', 50, 2.2)
    p.pon('flauta', m + 1, '_:3 E5:1 D5:1 B4:1', 54)
    p.pon('violas', m, 'B3+D4:6 A3+C#4:6', 50, 1.03)
    p.expr('violas', (m - 0.01, 0.0), (m, 0.25), (m + 2, 0.60))
    p.expr('flauta', (m + 1.4, 0.6), (m + 2, 0.75))

    # ── la cita (34–36): vuelve entera, pero cambiada: otra armonía debajo, y al final no baja a casa; se queda mirando
    m = c['cita']
    tema = ('A4:2 D5:1 E5:2 F#5:1', 'A5:3 F#5:1 E5:1 D5:1', 'B4:2 D5:1 E5:3')
    arm = (('B2', 'B3+D4+F#4:6', 'B2:1 F#3:1 D4:1 A4:1 D4:1 F#3:1'), ('G2', 'B3+D4+F#4:6', 'G2:1 D3:1 B3:1 F#4:1 B3:1 D3:1'), ('E2', 'B3+D4+G4:3 A3+D4+E4:3', 'E2:1 B2:1 G3:1 A2:1 E3:1 D4:1'))
    for k in range(3):
        b, col, q = arm[k]
        p.pon('kalimba', m + k, tema[k], 70 - 4 * k, 2.0)
        p.pon('violines', m + k, tema[k], 66, 1.03)
        p.pon('flauta', m + k, tema[k], 68, 1.0)
        p.pon('violas', m + k, col, 62, 1.03)
        p.pon('voces', m + k, col, 62, 1.03)
        p.pon('arpa', m + k, q, 60 - 4 * k, 2.2)
        p.pon('bajos', m + k, f'{b}:6' if k < 2 else 'E2:3 A2:3', 68, 1.02)
    p.pon('clarinete', m, 'F#4:3 A4:3 B4:3 C#5:3', 60)
    p.pon('arpa', m + 3, 'D3+A3+E4:3', 44, 2.5)
    p.pon('kalimba', m + 3, 'E5:3', 46, 2.5)
    for q, a, b in (('violines', 0.45, 0.82), ('flauta', 0.6, 0.8), ('violas', 0.5, 0.8), ('voces', 0.45, 0.85), ('bajos', 0.55, 0.8), ('clarinete', 0.6, 0.7)):
        p.expr(q, (m - 0.01, 0.0 if q != 'violas' else 0.6), (m, a), (m + 1.4, b), (m + 2.2, 0.6), (m + 3, 0.10), (m + 3.4, 0.0))
    return p


# el arco, en LUFS relativos: se llena, se vacía, empuja, estalla y se queda sin nada
ARCO = dict(cuenco=-24, montana=-20.5, rios=-17, shiva=-24, mapas=-20, cumbre=-12.5, guantes=-26, bajada=-22,
            sur=-18, mujeres=-19, invierno=-19, cifra=-25, lungta=-22, cita=-18)


def fader(y, fin, log):
    """la mano en el fader: lleva cada escena a su sitio en el arco, como mucho ±5 dB, sin tocar lo que pasa dentro"""
    L = S.sonoridad(y)[1]
    med = {k: 10 * np.log10((10 ** (L[int((a + 0.35 * (b - a)) * 10):int(b * 10) - 3] / 10)).mean()) for k, (a, b, _) in T.items() if b <= fin}
    base = np.median([ARCO[k] - v for k, v in med.items() if T[k][0] < T['sur'][0]])      # lo aprobado manda
    pt = []
    for k, v in med.items():
        a, b, _ = T[k]
        g = float(np.clip(ARCO[k] - v - base, -5, 5))
        log(f'    fader {k:9s} {g:+.1f} dB')
        pt += [(a + (0.05 if k == 'guantes' else 0.5), g), (b - (0.02 if k == 'cumbre' else 0.5), g)]
    t = np.arange(len(y)) / S.SR
    return 10 ** (np.interp(t, [q[0] for q in pt], [q[1] for q in pt]) / 20).astype(S.F32)


def mezcla(hasta=None, log=print):
    p = partitura()
    fin = DURACION if hasta is None else min(DURACION, hasta * COMPAS + 1.8)
    n = int(fin * S.SR)
    c = {k: v[2] for k, v in T.items()}
    s_ = lambda x: x * COMPAS
    for k in p.P:                                         # sin expresión escrita, la pista va plena
        if p.X[k]:
            p.X[k].sort()
    seco, env = np.zeros((n, 2), S.F32), np.zeros((n, 2), S.F32)

    def suma(nom, x, db, pan, w, hp, s):
        nonlocal seco, env
        y = S.ancho(S.filtro(x[:n], 'high', hp), pan, w) * 10 ** (db / 20)
        log(f'  {nom:10s} rms {20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9):6.1f} dB · pico {20 * np.log10(np.abs(y).max() + 1e-9):6.1f} dB')
        seco += y
        env += y * s
    with ThreadPoolExecutor(4) as ex:                     # se tocan a la vez y quedan en caché
        list(ex.map(lambda k: S.toca(p.P[k], PISTAS[k][0], DURACION, p.X[k] or None), [k for k in PISTAS if p.P[k]]))
    for k, (prog, *m) in PISTAS.items():
        if p.P[k]:
            suma(k, S.toca(p.P[k], prog, DURACION, p.X[k] or None), *m)
    g = [(0.25, 38, 1.0, 7.0), (0.25, 50, 0.7, 6.0), (s_(c['montana']), 50, 0.5, 5.0), (s_(c['shiva'] + 1), 47, 0.95, 5.5), (s_(c['guantes']), 50, 0.9, 6.0),
         (s_(c['guantes'] + 1), 57, 0.35, 4.0), (s_(c['bajada'] + 2), 50, 0.45, 6.0), (s_(c['bajada'] + 3), 57, 0.25, 5.0),
         (s_(c['cifra']), 47, 0.55, 6.0), (s_(c['cifra'] + 1.625), 45, 0.45, 6.0), (s_(c['cita']), 47, 0.6, 6.0), (s_(c['cita'] + 2.5), 50, 0.8, 5.0)]
    suma('cuenco', S.cuenco(g, fin), -8.0, 0.0, 1.0, 30, 0.8)
    a, b = s_(c['montana']), s_(c['rios'])
    suma('granos', S.granos([(0, 0), (1.2, 0), (1.3, 5), (4.0, 45), (a - 0.4, 170), (a + 1.2, 60), (a + 3, 0), (s_(c['shiva'] + 1), 0), (s_(c['shiva'] + 1) + 0.2, 2.5), (s_(c['shiva'] + 2), 0), (200, 0)], fin), 1.0, 0.0, 1.0, 500, 0.7)
    m, q = s_(c['mapas']), s_(c['bajada'])
    suma('viento', S.viento([(0, 0), (s_(c['shiva'] + 0.6), 0), (s_(c['shiva'] + 1.5), 0.30), (m, 0.10), (s_(c['cumbre']), 0.10), (s_(c['guantes']) - 0.02, 0.05), (s_(c['guantes']) + 0.4, 0.42), (q, 0.40), (q + 2.6, 0.5),
                             (q + 3.4, 0.10), (q + 5.6, 0.10), (q + 7.4, 0.75), (q + 9.4, 0.55), (q + 10.6, 0.12), (s_(c['mujeres']), 0.14), (s_(c['mujeres'] + 2), 0.12), (s_(c['invierno']) - 0.1, 0.35), (s_(c['invierno']) + 0.5, 0.75), (s_(c['cifra']), 0.10),
                             (s_(c['lungta']) - 0.3, 0.03), (s_(c['lungta']) + 0.6, 0.38), (s_(c['cita']), 0.18), (s_(c['cita'] + 2), 0.0), (200, 0)], fin), -8.0, 0.0, 1.2, 150, 0.5)
    suma('alud', S.alud(q - 0.3, 3.9, fin), -13.5, 0.0, 1.0, 26, 0.5)
    if fin >= s_(c['lungta']):
        caen, _ = granos_cifra()
        suma('cuenta', S.toques(s_(c['cifra']) + caen, fin), 3.0, 0.0, 1.0, 400, 0.8)
    e = S.filtro(env, 'high', 160)
    y = seco + 0.32 * S.reverbera(e, 2.9, 0.9, 0.022, 12)
    y = S.filtro(y, 'high', 25)
    y = y * fader(y, fin, log)[:, None]
    k = int(0.10 * S.SR)                                  # compresor de conjunto, suave
    pw = np.convolve((y ** 2).mean(1), np.ones(k) / k, 'same')
    y = y * (10 ** (-np.maximum(10 * np.log10(pw + 1e-9) + 20, 0) * (1 - 1 / 1.5) / 20))[:, None]
    t = np.arange(n) / S.SR
    y = y * (np.clip(t / 0.05, 0, 1) * np.cos(np.pi / 2 * np.clip((t - (fin - 1.8)) / 1.75, 0, 1)) ** 1.5)[:, None]
    if hasta is None:                                     # y cuando ya no queda nada, un último grano
        u = S.toques([DURACION - 0.95], fin, 2.4, seed=1)
        y = y + u + 0.35 * S.reverbera(u, 1.6, 0.9, 0.02, 12)[:n]
    for _ in range(2):
        y = y * 10 ** ((-16.0 - S.sonoridad(y)[0]) / 20)
    y, red = S.limita(y)
    l, L = S.sonoridad(y)
    log(f'  mezcla: {l:.1f} LUFS · pico real {20 * np.log10(S.pico_real(y)):.1f} dBTP · el limitador quita como mucho {-20 * np.log10(red):.1f} dB')
    for k_, (a, b, _) in T.items():
        i, j = int(a * 10), int(min(b, fin - 0.5) * 10)
        if j > i:
            log(f'    {k_:9s} {a:5.1f}–{b:5.1f} s   {10 * np.log10((10 ** (L[i:j] / 10)).mean()):6.1f} LUFS')
    return y


if __name__ == '__main__':
    import soundfile as sf
    y = mezcla(int(sys.argv[2]) if len(sys.argv) > 2 else None)
    sf.write(sys.argv[1], y, S.SR, subtype='PCM_24')
    print(sys.argv[1], round(len(y) / S.SR, 2), 's')
