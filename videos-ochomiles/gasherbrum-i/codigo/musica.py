"""musica.py — «Las mismas cinco notas». Partitura completa: 47 compases y medio de 3+3+2.

    python musica.py ../salida/musica.wav                 la obra entera
    python musica.py ../salida/fragmento.wav 12 25        solo unos compases (la muestra de la propuesta)

El tema dura ocho compases y tiene solo cinco notas: re, mi, fa sostenido, la y si. Esas cinco, puestas sobre un re, son re mayor; puestas
sobre un si, son si menor. Son las mismas: cambia el nombre según quién las sostiene por debajo. Como la montaña.

Está en todas las escenas, siempre con sus notas y siempre en los tres acentos del compás (3+3+2), y siempre lo tapa alguien:

    la celosía     lo pisan las notas más agudas del laúd y los dedos sobre la madera
    1856           lo llevan las violas en pizzicato, debajo de un topógrafo que cuenta hasta cinco
    1892           está en el contrabajo, tan abajo que parece solo el pulso del hielo
    Gasherbrum     va dentro de los acordes, en la voz de en medio, y ahí suena en mayor
    1958           lo tocan los cajones al caer: cada golpe tiene su altura
    1975           se lo reparten dos, una nota cada uno, al doble de velocidad
    1982           son las puntas del zigzag: cada viraje del esquiador es una nota
    2012           se oye por fin, en menor, a dos voces iguales; se separan, y la que sube se queda a medias

Al final se callan todos los demás y resulta que ya nos lo sabíamos. Empieza y acaba con dos nudillos sobre una tabla: hay alguien ahí.

Partitura original. No cita ni imita ninguna pieza, balti o de otro sitio. Laúd, maderas, cajones, nieve y viento son síntesis propia
(sonido.py); pizzicatos, marimba, contrabajo y arcos suenan con MuseScore_General (MIT).
"""
import os
import sys

import numpy as np

import sonido as S
from sonido import F32, SR

E = 0.236                                                  # una corchea
BAR = 8 * E
FIN = 89.9
NOTA = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def T(c, e=0.0):
    """segundos del compás c, corchea e"""
    return (c * 8 + e) * E


def n(s):
    return 12 * (int(s[-1]) + 1) + NOTA[s[0]] + s.count('#')


#        compás, corchea, duración, nota
A = [(0, 0, 3, 'D4'), (0, 3, 3, 'A4'), (0, 6, 2, 'B4'), (1, 0, 3, 'A4'), (1, 3, 3, 'F#4'), (1, 6, 2, 'E4'), (2, 0, 3, 'D4'), (2, 3, 3, 'F#4'), (2, 6, 2, 'A4'), (3, 0, 6, 'B4'), (3, 6, 2, 'A4')]
B = [(0, 0, 3, 'D5'), (0, 3, 3, 'B4'), (0, 6, 2, 'A4'), (1, 0, 3, 'F#4'), (1, 3, 3, 'A4'), (1, 6, 2, 'E4'), (2, 0, 3, 'F#4'), (2, 3, 3, 'E4'), (2, 6, 2, 'B3'), (3, 0, 8, 'D4')]
TEMA = A + [(c + 4, e, d, x) for c, e, d, x in B]

# los momentos que comparten la música y la pintura
ESC = dict(celosia=0, k5=4, hidden=8, gasherbrum=12, cargas=17, dos=21, esquis=25, dos_lados=29, negro=37, fin=47.6)
TOC = [.06, .36]
QUINTA = [T(6, 0), T(6, 2), T(6, 4), T(6, 6), T(7, 0)]                          # K1 … K5
CAJAS = [T(17 + c, e) for c, e, d, x in A]                                       # cuándo cae cada golpe de la pila
SIN = [T(21, 2), T(21, 6), T(22, 2)]                                              # sin, sin, sin
DIAS = [T(23, 0), T(23, 16 / 3), T(23, 32 / 3), T(25, 0)]                          # tres barridos de sol
VIRAJES = [T(27, 0), T(27, 3), T(27, 6), T(28, 0), T(28, 3), T(28, 6), T(29, 0)]
RAFAGAS = [55.95, 59.05, 62.15, 64.55, 66.55]                                        # 2012: el viento, y lo que deja ver cada vez
LUZ = T(38, 0)                                                                   # empieza el tema, y la luz
DESTELLOS = [T(41, 2 * k) for k in range(9)]                                      # ocho recuerdos, de dos corcheas cada uno
COLOR = T(42, 7)
ULTIMO = T(45, 0)
APAGA = T(46, -1)
TOC_FIN = [T(47, 1), T(47, 1) + .28]


class Mesa:
    """las pistas, y lo que se va poniendo en cada una"""

    def __init__(self, a, b):
        self.a, self.b = a, b
        self.m = int((b - a + 2.5) * SR)
        self.p, self.gm, self.notas = {}, {}, []                          # notas: todo lo que suena, para poder comprobarlo

    def pon(self, pista, t, x, g=1.0, pan=0.0):
        if t < self.a - .01 or t > self.b:
            return
        y = self.p.setdefault(pista, np.zeros((self.m, 2), F32))
        i = int((t - self.a) * SR)
        i = max(i, 0)
        x = np.asarray(x, F32)
        k = min(len(x), self.m - i)
        if x.ndim == 1:
            th = (pan + 1) * np.pi / 4
            x = np.stack([x * np.cos(th), x * np.sin(th)], 1) * 1.414
        y[i:i + k] += g * x[:k]

    def toca(self, pista, prog, notas, expr=None):
        """notas: [(segundo, duración, nota, fuerza 0..1)]"""
        q = [(t - self.a, d, n(x) if isinstance(x, str) else x, int(127 * v)) for t, d, x, v in notas if self.a - .01 <= t < self.b]
        self.notas += [(t + self.a, k, pista) for t, _, k, _ in q]
        if q:
            self.gm.setdefault((pista, prog, tuple((max(0, t - self.a), v) for t, v in expr) if expr else None), []).extend(q)

    def cierra(self):
        for (pista, prog, expr), q in self.gm.items():
            x = S.toca(sorted((max(0, t), d, k, v) for t, d, k, v in q), prog, self.m / SR, list(expr) if expr else None)
            self.p[pista] = self.p.get(pista, 0) + x
        return self.p


SEM = [0]


def L(m, pista, t, nota, dur, vel=.6, pan=0.0, g=1.0, **k):
    SEM[0] += 1
    r = np.random.default_rng(SEM[0])
    m.notas.append((t, n(nota) if isinstance(nota, str) else nota, pista))
    m.pon(pista, t + r.normal(0, .004), S.laud(n(nota) if isinstance(nota, str) else nota, dur, float(np.clip(vel * r.uniform(.94, 1.06), .05, 1)), SEM[0], **k), g, pan)


def ley(m, pista, prog, c0, frase, octava=0, vel=.4, corta=1.0, escala=1.0):
    """una frase del tema en un instrumento de orquesta"""
    m.toca(pista, prog, [(T(c0) + (c * 8 + e) * E * escala, d * E * escala * corta, n(x) + 12 * octava, vel) for c, e, d, x in frase])


# ------------------------------------------------------------------ las escenas
def celosia(m, c0=0):
    m.pon('madera', TOC[0], S.nudillo(1.0, 1, .95), 1.0, .05)
    m.pon('madera', TOC[1], S.nudillo(1.06, 2, .75), 1.0, .05)
    r = np.random.default_rng(4)
    for k in range(3, 64):                                                      # los dedos recorren los listones, en semicorcheas
        c, s = divmod(k, 16)
        ac = s in (0, 6, 12)
        if not ac and r.random() < .36:
            continue
        v = (.52 if ac else .20 + .16 * r.random()) * np.interp(k, (3, 12, 48, 64), (.3, .9, 1, .8))
        m.pon('madera', T(c0) + k * E / 2, S.yema(r.uniform(.74, 1.42), k, v), .8, np.sin(k * .47) * .75)
    cubre = {1: 'E5', 2: 'B4', 4: 'E5', 5: 'A4', 7: 'B4'}
    for c in range(4):
        for e in range(8):
            t = T(c0 + c, e)
            if c == 0 and e < 3:
                continue
            if e in cubre:                                                      # lo que se oye: un dibujo agudo y terco
                L(m, 'laud', t, cubre[e] if not (c == 3 and e == 7) else 'A4', 1.0, .50 + .10 * (e in (1, 4)), .10)
        for x in ('A2', 'E3') if c in (1, 3) else ('A2',):
            L(m, 'laud', T(c0 + c, 0) + (.02 if x == 'E3' else 0), x, 3.2, .42, -.10)
    for c, e, d, x in A:                                                        # lo que hay: el tema, por debajo
        L(m, 'tema', T(c0 + c, e), x, d * E * 1.5, .235, -.16)
    ley(m, 'marimba', 12, c0, A, 0, .20)
    m.toca('arcos', 49, [(T(c0 + 1), 3 * BAR, 'A2', .30), (T(c0 + 1), 3 * BAR, 'E3', .26)], [(T(c0 + 1), .0), (T(c0 + 3), .5), (T(c0 + 4), .1)])


def k5(m, c0=4):
    ley(m, 'pizz', 45, c0, B, -1, .36, .8)                                        # el tema, en las violas
    ost = ('A3', 'E4', 'B3', 'E4', 'A3', 'E4', 'D4', 'E4')
    m.toca('marimba', 12, [(T(c0 + c, e), .3, ost[(e + 3 * (c % 2)) % 8], (.40, .27)[e % 2] * np.interp(c, (0, 3), (.9, 1.1))) for c in range(4) for e in range(8)])
    m.toca('pizz', 45, [(T(c0 + c, 0), .6, x, .52) for c, x in enumerate(('E2', 'A2', 'E2', 'A2'))] + [(T(c0 + c, 3), .5, x, .32) for c, x in enumerate(('B2', 'E3', 'B2', 'E3'))])
    # a lo lejos, una quinta vacía: doscientos kilómetros de aire
    m.toca('arcos', 49, [(T(c0), 4 * BAR, x, v) for x, v in (('E3', .34), ('B3', .30), ('E5', .20))], [(T(c0) - .1, 0), (T(c0 + 1), .55), (T(c0 + 3), .60), (T(c0 + 4), .15)])
    for k, (t, x) in enumerate(zip(QUINTA, ('A4', 'B4', 'D5', 'E5', 'F#5'))):      # cuenta hasta cinco, y la quinta se queda
        L(m, 'laud', t, x, .9 if k < 4 else 2.6, .56 if k < 4 else .92, -.35 + .17 * k, 1.0, punto=.12)
        m.pon('madera', t, S.yema(1.25 + .04 * k, 200 + k, .40 if k < 4 else .7), .8, -.35 + .17 * k)
    L(m, 'laud', QUINTA[4] + .012, 'B4', 2.4, .55, .2)
    L(m, 'laud', QUINTA[4] + .024, 'E4', 2.4, .45, .1)
    vuela(m, T(c0 + 3, 4.5), T(c0 + 4, 1.0))


def vuela(m, a, b):
    d = b - a + .5
    m.pon('aire', a, S.soplo(d, 260, 1500, [(0, 0), (.72 * (b - a), .9), (b - a, .45), (d, 0)], 8, 1.6), .15)


def hidden(m, c0=8):
    ley(m, 'bajo', 32, c0, A, -2, .74)                                            # el tema, en el fondo del hielo
    m.toca('arcos', 49, [(T(c0), 4 * BAR, x, v) for x, v in (('B2', .40), ('F#3', .30), ('C#4', .16))], [(T(c0) - .1, .2), (T(c0 + 1), .55), (T(c0 + 3), .7), (T(c0 + 4), .95)])
    m.toca('agudos', 44, [(T(c0, 2), 4 * BAR - 2 * E, x, v) for x, v in (('F#5', .22), ('B5', .20))], [(T(c0), 0), (T(c0 + 1.5), .42), (T(c0 + 3.2), .5), (T(c0 + 4), .05)])
    r = np.random.default_rng(9)
    for c, e, x in ((0, 1, 'B5'), (0, 4.5, 'F#5'), (1, 1.5, 'E6'), (1, 5, 'B5'), (2, .5, 'C#6'), (2, 4, 'F#5'), (2, 7, 'B5'), (3, 2.5, 'E6'), (3, 5.5, 'C#6')):
        L(m, 'hielo', T(c0 + c, e), x, 1.8, r.uniform(.40, .62), r.uniform(-.8, .8), 1.0, punto=.5, doble=False)      # armónicos: gotas
    m.pon('aire', T(c0), S.soplo(4 * BAR + .6, 420, 760, [(0, 0), (1.2, .5), (3.5, .28), (5.6, .62), (7.5, .30), (8.1, 0)], 12, 1.3), .060)


def gasherbrum(m, c0=12):
    # la nube se abre: un arpegio que sube hasta que ella mira
    sube = ('A3', 'B3', 'D4', 'E4', 'F#4', 'A4', 'B4', 'D5', 'E5', 'F#5', 'A5', 'B5')
    for k in range(16):
        x = sube[min(int(k * .74), 11)]
        L(m, 'laud', T(c0, k / 2), x, 1.2, np.interp(k, (0, 15), (.20, .62)), np.sin(k * .8) * .5)
    m.toca('arcos', 49, [(T(c0), BAR + .1, x, v) for x, v in (('A2', .40), ('E3', .34), ('G3', .22), ('B3', .30))], [(T(c0) - .1, .5), (T(c0 + 1), .8)])
    #         bajo, acorde
    H = (('D2', ('A2', 'F#3', 'A3', 'E4', 'F#4')), ('A1', ('A2', 'E3', 'G3', 'C#4', 'E4')), ('G1', ('B2', 'D3', 'G3', 'A3', 'D4')), ('D2', ('A2', 'D3', 'F#3', 'A3', 'E4')))
    for c, (b, ac) in enumerate(H):
        t, d = T(c0 + 1 + c), BAR * (1.02 if c < 3 else 1.0)
        m.toca('arcos2', 49, [(t, d, x, .50 if x[-1] != '4' else .46) for x in ac], [(T(c0 + 1) - .02, .72), (T(c0 + 2), .9), (T(c0 + 3), 1.0), (T(c0 + 4), .86), (T(c0 + 5), .30)])
        m.toca('bajo', 32, [(t, d, b, .72)])
        m.toca('chelo', 42, [(t, d, n(b) + 12, .56)], [(T(c0 + 1), .7), (T(c0 + 5), .5)])
        ar = [x for x in ac] + ['A4', 'B4', 'E5']
        for e in range(8):
            L(m, 'laud', T(c0 + 1 + c, e) + .004, ar[(2 * e + (e > 4)) % len(ar)], 1.6, .40 + .12 * (e in (0, 3, 6)) * 0 + .10 * (e % 2), .30 * np.sin(e * 1.3 + c))
        for e, x in ((2, 'E5'), (5, 'F#5' if c != 1 else 'E5'), (7, 'A5' if c == 2 else 'B4')):        # el adorno que se lleva el oído
            L(m, 'laud', T(c0 + 1 + c, e), x, 1.4, .60, .35)
    m.toca('chelo', 41, [(T(c0 + 1 + c, e), d * E, n(x) - 12, .42) for c, e, d, x in B], [(T(c0 + 1), .62), (T(c0 + 5), .5)])       # el tema, en la voz de en medio


def cargas(m, c0=17):
    r = np.random.default_rng(17)
    for k, (c, e, d, x) in enumerate(A):                                          # el tema, a golpes de cajón
        m.notas.append((T(c0 + c, e), n(x) - 24, 'cajones'))
        m.pon('cajones', T(c0 + c, e), S.cajon(n(x) - 24, k, np.interp(k, (0, 10), (.72, 1.0))), 1.0, .35 * np.sin(k * 2.1))
    for c in range(4):                                                          # los que cargan: maderas, palmas en la caja, cuerda a contratiempo
        for k in range(16):
            if k in (0, 6, 12) or (c == 0 and k < 8) or (c == 3 and k > 12):
                continue
            v = (.30 if k % 2 == 0 else .15) * (1 + .2 * c) * r.uniform(.7, 1.1)
            m.pon('madera', T(c0 + c, k / 2), S.nudillo(r.uniform(.8, 1.35), 300 + c * 16 + k, v), .75, r.uniform(-.7, .7))
        ac = (('D4', 'A4', 'E5'), ('D4', 'B4', 'E5'), ('G3', 'D4', 'B4'), ('G3', 'E4', 'B4'))[c]
        for e in (1, 2, 4, 5, 7):
            if c == 3 and e > 5:
                continue
            m.toca('marimba', 12, [(T(c0 + c, e), .35, x, (.34 + .05 * c) * (1.15 if e in (2, 5) else .9)) for x in ac])
        m.toca('pizz', 45, [(T(c0 + c, e), .4, x, .40 + .05 * c) for e, x in ((2, ac[2]), (5, ac[2]), (7, ac[1]))])
    m.toca('arcos', 49, [(T(c0 + 2), 2 * BAR - E, x, v) for x, v in (('G2', .5), ('D3', .45), ('B3', .4), ('E4', .36))], [(T(c0 + 2), .1), (T(c0 + 3.7), .9), (T(c0 + 4), .0)])


def dos(m, c0=21):
    # tres cosas fuera. Cada una se lleva su sonido
    a, b, c = SIN
    m.pon('aire', T(c0) - .05, S.soplo(a - T(c0) + .45, 2600, 5200, [(0, 0), (.05, .55), (a - T(c0) + .03, .8), (a - T(c0) + .30, .0)], 31, .8), .12)
    m.pon('madera', a, S.nudillo(1.5, 40, .8), 1.0, -.3)
    r = np.random.default_rng(22)
    for k in range(13):
        m.pon('cajones', b + .035 * k + .0032 * k * k, S.cajon(52 - 1.4 * k + r.normal(0, .5), 60 + k, .62 * (1 - k / 17)), .62, np.linspace(.1, (-1) ** k * .9, 13)[k])
    for k in range(9):
        L(m, 'laud', c + .021 * k, ('D5', 'B4', 'A4', 'F#4', 'E4', 'D4', 'B3', 'A3', 'F#3')[k], .20, .66, .5 - .1 * k, tapado=.35)
    # y quedan dos, una nota cada uno
    for k, (q, e, d, x) in enumerate(B):
        t = T(c0 + 2) + (q * 8 + e) * E / 2
        la = -1 if k % 2 == 0 else 1
        o = 12 if k % 2 == 0 else 0
        L(m, 'dos', t, n(x) + o, .34, .62, la * .62, tapado=.42, punto=.12)
        m.toca('pizz', 45, [(t, .22, n(x) + o, .46)])
        m.pon('madera', t + E / 2, S.yema(1.1 + .2 * (la > 0), 400 + k, .24), .8, -la * .6)
    for k in range(3):
        t0, t1 = DIAS[k], DIAS[k + 1]
        m.toca('agudos', 49, [(t0, t1 - t0, x, .30) for x in (('A4', 'E5'), ('B4', 'F#5'), ('D5', 'A5'))[k]], [(T(c0 + 2) - .1, 0)] + [(DIAS[q] + f * (DIAS[q + 1] - DIAS[q]), v) for q in range(3) for f, v in ((0, .02), (.5, .62), (.98, .02))])
        m.toca('pizz', 45, [(t0, .5, ('D2', 'G2', 'A2')[k], .60)])


def esquis(m, c0=25):
    # ella: aire fino, casi quieto, y una voz de chelo que se adelanta al tema
    m.toca('agudos', 49, [(T(c0), 2 * BAR, x, v) for x, v in (('A4', .26), ('E5', .30), ('B5', .22))], [(T(c0) - .05, 0), (T(c0, 3), .75), (T(c0 + 1, 5), .8), (T(c0 + 2), .15)])
    m.toca('chelo', 42, [(T(c0, 1), 4 * E, 'F#4', .58), (T(c0, 5), 3 * E, 'E4', .50), (T(c0 + 1), 5 * E, 'D4', .56), (T(c0 + 1, 5), 3 * E, 'C#4', .44)], [(T(c0), .2), (T(c0, 4), .85), (T(c0 + 1, 3), .8), (T(c0 + 2), .3)])
    m.toca('bajo', 32, [(T(c0), BAR, 'D2', .62), (T(c0 + 1), BAR, 'A1', .56)])
    for c, e, d, x in A[:6]:
        L(m, 'tema', T(c0 + c, e), x, d * E * 1.6, .30, -.1)
    for c, e, x in ((0, 1.5, 'E5'), (0, 4.5, 'A5'), (1, 1.5, 'E5'), (1, 4.5, 'B4')):
        L(m, 'laud', T(c0 + c, e), x, 1.4, .46, .3)
    # él: una raya que no para. Las puntas del zigzag son las notas del tema
    esc = [n(x) for x in ('D3', 'E3', 'F#3', 'A3', 'B3', 'D4', 'E4', 'F#4', 'A4', 'B4', 'D5', 'E5', 'F#5', 'A5', 'B5', 'D6')]
    pu = [n(x) for x in ('D4', 'F#5', 'A3', 'B5', 'A4', 'A5')] + [n('D3')]
    for k in range(6):
        a, b = VIRAJES[k], VIRAJES[k + 1]
        q = int(round((b - a) / (E / 2)))
        i, j = esc.index(pu[k]), esc.index(pu[k + 1])
        for s in range(q):
            f = s / q
            x = esc[int(round(i + (j - i) * f))]
            la = np.interp(f, (0, 1), ((-1) ** k, -(-1) ** k)) * np.interp(k, (0, 6), (.35, .95))
            L(m, 'laud', a + s * E / 2, x, .8, (.74 if s == 0 else .40 + .10 * (s % 2)), la)
        d = b - a
        m.pon('aire', a - .10, S.soplo(d + .30, 3400, 1300, [(0, 0), (.10, 1.0), (.45 * d, .35), (d, .12), (d + .30, 0)], 50 + k, 1.7) * np.array((1 - .75 * (k % 2), .25 + .75 * (k % 2)), F32), np.interp(k, (0, 5), (.06, .20)))
        m.toca('marimba', 12, [(a, .4, pu[k], .46)])
    m.toca('arcos', 49, [(T(c0 + 2), 2 * BAR, x, v) for x, v in (('G2', .5), ('D3', .46), ('B3', .42), ('A4', .34))], [(T(c0 + 2), .2), (T(c0 + 3.4), 1.0), (T(c0 + 4), .25)])
    m.toca('bajo', 32, [(T(c0 + 2), BAR, 'G1', .74), (T(c0 + 3), BAR * .95, 'A1', .74)])


BAJA = ((2, 0, 'D4'), (2, 3, 'B3'), (2, 6, 'A3'), (3, 0, 'F#3'), (3, 4, 'E3'), (4, 1, 'D3'), (4, 6, 'B2'))
SUBE = ((2, .5, 'D4'), (2, 4, 'F#4'), (2, 7.5, 'A4'), (3, 3.5, 'B4'), (4, 0, 'D5'), (4, 5.5, 'E5'), (5, 4, 'F#5'))


def dos_lados(m, c0=29):
    a, z = T(c0), T(c0 + 7.4)
    g = [q - a + .4 for q in RAFAGAS]
    en = [(0, 0)]
    for k, (x, f) in enumerate(zip(g, (.80, .78, .95, .85, 1.0))):                   # cada ráfaga llega deprisa y se va despacio
        en += ([(x - .75, .30 if k else .15)]) + [(x, f), (x + .9, .42)]
    m.pon('aire', a - .4, S.soplo(z - a + 1.2, 240, 420, en + [(g[-1] + 1.7, .24), (z - a + 1.1, 0)], 71, 1.5), .17)
    en = [(0, 0)] + [q for x, f in zip(g[1:], (.45, .60, .50, .85)) for q in ((x - 1.4 - .55, .06), (x - 1.4, f), (x - 1.4 + .7, .10))]
    m.pon('aire', a + 1.0, S.soplo(z - a - .6, 900, 1500, en + [(z - a - .7, 0)], 72, 1.0), .055)
    m.toca('hondo', 43, [(T(c0), 7.0 * BAR, 'B1', .62)], [(a - .1, 0), (T(c0 + .8), .75), (T(c0 + 3), .6), (T(c0 + 5.4), .95), (T(c0 + 6.4), .5), (T(c0 + 7), 0)])
    m.toca('hondo', 42, [(T(c0 + 1), 2.5 * BAR, 'F#2', .46), (T(c0 + 3.5), 3.2 * BAR, 'G2', .50)], [(T(c0 + 1), 0), (T(c0 + 2), .5), (T(c0 + 5.4), .9), (T(c0 + 6.6), 0)])
    m.toca('hondo', 49, [(T(c0 + 4), 2.6 * BAR, 'C4', .26), (T(c0 + 4), 2.6 * BAR, 'B3', .24)], [(T(c0 + 4), 0), (T(c0 + 5.6), .62), (T(c0 + 6.5), .0)])
    # dos voces iguales, en el mismo sitio…
    c1 = c0 + 1
    for c, e, d, x in A[:6]:
        for la in (-1, 1):
            L(m, 'lados', T(c1 + c, e) + (.0 if la < 0 else .009), x, d * E * 1.9, .56, la * np.interp(c * 8 + e, (0, 15), (.08, .30)))
    # …hasta que una baja y la otra sube. Cada nota llega un poco más tarde a la cita
    for k, (c, e, x) in enumerate(BAJA):
        L(m, 'lados', T(c1 + c, e), x, 2.6, .58 - .055 * k, np.interp(k, (0, 6), (.40, 1.0)))
        L(m, 'eco', T(c1 + c, e), x, 2.6, .20 + .03 * k, np.interp(k, (0, 6), (.40, 1.0)))
    for k, (c, e, x) in enumerate(SUBE):
        L(m, 'lados', T(c1 + c, e), x, 2.2, .56 - .050 * k, np.interp(k, (0, 6), (-.40, -1.0)))
        L(m, 'eco', T(c1 + c, e), x, 2.2, .20 + .035 * k, np.interp(k, (0, 6), (-.40, -1.0)))
    # le faltaba una nota para llegar. No suena


def revelacion(m, c0=38):
    k_ = dict(punto=.27)
    for c, e, d, x in TEMA:                                                      # nadie delante
        q = c * 8 + e
        v = np.interp(q, (0, 24, 32, 40, 56), (.60, .72, .92, .84, .74))
        L(m, 'solo', T(c0 + c, e), x, d * E + 1.7, v, 0, 1.0, **k_)
    m.toca('chelo', 42, [(T(c0 + 2), 2 * BAR, 'D3', .46)], [(T(c0 + 2), 0), (T(c0 + 3), .5), (T(c0 + 4), .75)])
    # ocho recuerdos: quien lo tapaba, un instante, y detrás la misma melodía
    d = DESTELLOS
    for k in range(4):
        m.pon('madera', d[0] + k * E / 2, S.yema(.9 + .17 * k, 500 + k, .46), .8, -.6 + .3 * k)
    for k, x in enumerate(('A4', 'B4', 'D5', 'E5')):
        L(m, 'laud', d[1] + k * E / 2, x, .5, .40, -.4 + .2 * k)
    for k, x in enumerate(('B5', 'E6')):
        L(m, 'hielo', d[2] + k * E, x, 1.2, .46, .6 - k, punto=.5, doble=False)
    m.toca('arcos2', 49, [(d[3], 2 * E, x, .46) for x in ('D3', 'A3', 'F#4')])
    for k in range(3):
        m.pon('cajones', d[4] + k * E * .66, S.cajon((38, 45, 47)[k], 80 + k, .55), .8, .3 * (k - 1))
    for k, x in enumerate(('D5', 'B4', 'A5')):
        L(m, 'dos', d[5] + k * E * .66, x, .3, .5, (-1) ** k * .6, tapado=.42)
    m.pon('aire', d[6] - .05, S.soplo(.62, 3400, 1500, [(0, 0), (.08, 1), (.5, 0)], 90, 1.7), .15)
    m.pon('aire', d[7] - .05, S.soplo(.9, 260, 420, [(0, 0), (.2, 1), (.8, 0)], 91, 1.5), .20)
    # y ahora los que tapaban acompañan
    H = ((4.0, 'G1', ('D3', 'G3', 'B3', 'F#4')), (5.0, 'A1', ('E3', 'A3', 'C#4', 'G4')), (6.0, 'B1', ('D3', 'F#3', 'A3', 'D4')), (6.5, 'E2', ('D3', 'G3', 'B3', 'E4')), (7.0, 'D2', ('A2', 'F#3', 'A3', 'D4', 'E4')))
    for i, (c, b, ac) in enumerate(H):
        f = H[i + 1][0] if i + 1 < len(H) else 8.4
        t, dd = T(c0 + c), (f - c) * BAR
        m.toca('arcos3', 49, [(t, dd, x, .56) for x in ac], [(T(c0 + 4) - .05, .15), (T(c0 + 5), .66), (T(c0 + 6.4), 1.0), (T(c0 + 7.1), .95), (T(c0 + 8), .42), (T(c0 + 8.4), .0)])
        m.toca('bajo', 32, [(t, dd, b, .74)])
        m.toca('chelo', 42, [(t, dd, n(b) + 12, .55)], [(T(c0 + 4), .5), (T(c0 + 6.4), .95), (T(c0 + 8.2), .1)])
    for c in range(4, 8):
        for e in range(8):
            if e in (0, 3, 6):
                continue
            ac = H[{4: 0, 5: 1, 6: 2, 7: 4}[c]][2]
            L(m, 'laud', T(c0 + c, e), n(ac[(3 * e + c) % len(ac)]), 1.4, np.interp(c, (4, 6, 7.9), (.20, .36, .24)), .5 * np.sin(e * 1.7))
    m.toca('marimba', 12, [(T(c0 + c, e), .5, x, .24) for c in (5, 6) for e, x in ((0, 'D4'), (3, 'A4'), (6, 'E4'))])
    # a oscuras: las tres últimas notas, y los nudillos
    for t, x, v in ((T(c0 + 8, 0), 'E4', .40), (T(c0 + 8, 3), 'B3', .36), (T(c0 + 8, 6), 'D4', .44)):
        L(m, 'solo', t, x, 1.9, v, 0, 1.0, **k_)
    L(m, 'solo', T(c0 + 8, 6) + .02, 'D3', 2.0, .30, 0, 1.0, **k_)
    m.pon('madera', TOC_FIN[0], S.nudillo(1.0, 1, .62), 1.0, .05)
    m.pon('madera', TOC_FIN[1], S.nudillo(1.06, 2, .48), 1.0, .05)


#             dB   paneo ancho corte  sala pequeña  sala grande
PISTAS = dict(
    madera=(-3.0, 0, 1.0, 90, .22, .02), laud=(-6.5, 0, 1.0, 60, .30, .05), tema=(-5.5, 0, 1.0, 60, .34, .05), marimba=(-6.0, -.15, .8, 70, .32, .06), pizz=(-3.5, .18, .9, 45, .34, .08),
    bajo=(-1.0, 0, .5, 30, .14, .02), arcos=(-9.0, 0, 1.2, 60, .30, .20), arcos2=(-6.5, 0, 1.2, 60, .30, .20), arcos3=(-6.0, 0, 1.25, 55, .30, .25), agudos=(-10.5, .1, 1.3, 220, .25, .35), chelo=(-5.0, -.08, .7, 55, .30, .16),
    hielo=(-9.0, 0, 1.0, 300, .20, .70), cajones=(-4.0, 0, 1.0, 40, .26, .05), dos=(-3.0, 0, 1.0, 100, .30, .04), lados=(-.5, 0, 1.0, 60, .12, .16), eco=(-7.5, 0, 1.25, 120, .0, .9), hondo=(-4.0, 0, 1.0, 28, .15, .35),
    solo=(-1.2, 0, 1.0, 50, .30, .10), aire=(0.0, 0, 1.2, 70, .0, .12))


def partitura(a=0.0, b=FIN, notas=False):
    SEM[0] = 0
    m = Mesa(a, b)
    for f in (celosia, k5, hidden, gasherbrum, cargas, dos, esquis, dos_lados, revelacion):
        f(m)
    return (m.cierra(), m.notas) if notas else m.cierra()


def mezcla(p, solo=None):
    m = max(len(x) for x in p.values())
    seco, chica, grande = (np.zeros((m, 2), F32) for _ in range(3))
    for k, x in p.items():
        if solo and k not in solo:
            continue
        db, pan, w, hp, c, g = PISTAS[k]
        y = S.ancho(S.filtro(x, 'highpass', hp), pan, w) * 10 ** (db / 20)
        seco += y
        chica += c * y
        grande += g * y
    return seco + .95 * S.reverbera(chica, .95, .75, .012, 3) + 1.0 * S.reverbera(grande, 3.4, .7, .030, 5)


# la mano en el mando: dB por escena, para que ninguna se coma a la siguiente. (compás, dB)
MANDO = [(0, -1.0), (3.8, -1.0), (4.2, 4.2), (7.8, 3.6), (8.3, 3.0), (11.8, 2.4), (12.3, 1.2), (16.8, 1.0), (17.0, -3.6), (20.8, -4.2), (21.1, -2.2), (22.6, -2.0), (23.0, 1.2), (24.8, 1.4), (25.2, 2.0), (28.8, 1.0), (29.3, 1.0), (36.5, 1.5), (38, 1.6), (40.8, 1.0), (42.6, -.8), (45.5, -.8), (46.2, 2.0), (47.6, 2.0)]


def hazla(ruta, a=0.0, b=FIN):
    import soundfile as sf
    x = mezcla(partitura(a, b))[:int((b - a) * SR)]
    t = a + np.arange(len(x)) / SR
    x = x * (10 ** (np.interp(t / BAR, [q[0] for q in MANDO], [q[1] for q in MANDO]) / 20)).astype(F32)[:, None]
    # un poco de aire arriba y de cuerpo abajo; nada más
    x = x + .22 * S.filtro(x, 'highpass', 6500, 1)
    k = int(.35 * SR)
    x[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
    for _ in range(3):
        l = S.sonoridad(x)[0]
        x = x * 10 ** ((-16.0 - l) / 20)
        y, red = S.limita(x, .84)
        x = y
    print(f'{ruta}: {len(x) / SR:.2f} s · {S.sonoridad(x)[0]:.1f} LUFS · pico {20 * np.log10(S.pico_real(x)):.2f} dBTP · el limitador quita como mucho {-20 * np.log10(red):.1f} dB')
    sf.write(ruta, x, SR, subtype='PCM_24')
    return x


if __name__ == '__main__':
    ru = sys.argv[1] if len(sys.argv) > 1 else '../salida/musica.wav'
    if len(sys.argv) > 3:
        hazla(ru, T(float(sys.argv[2])), T(float(sys.argv[3])))
    else:
        hazla(ru)
