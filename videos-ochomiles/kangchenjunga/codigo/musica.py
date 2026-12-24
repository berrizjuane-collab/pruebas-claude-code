"""musica.py — «Guardar». Partitura completa: 22 compases de 5/4 a 75 pulsos (88 s).

    python3 musica.py entera SALIDA.wav
    python3 musica.py muestra SALIDA.wav        lo de la propuesta: 0–32 s y 52–88 s
    python3 musica.py mide                      la nota que nadie toca, con números

Cinco tesoros, cinco timbres, cinco notas. Las cinco rodean a una sexta, y esa no la toca nadie:

    oro      trompas       la      armónico 3 de un re grave
    gemas    dulcémele     fa#     armónico 5
    grano    flauta        mi      armónico 9
    libros   chelo         do#     armónico 15
    plata    campanillas   sol     armónico 21

Los múltiplos de 3, 5, 9, 15 y 21 tienen siempre un factor impar; las octavas del re son 1, 2, 4, 8, 16…, potencias de dos.
Nunca coinciden: el re no está en ninguna de las cinco notas ni en ninguno de sus armónicos. Toda la pieza gira sobre un la grave,
que es la espera del re. En la cima de 1955 la melodía sube hasta el do# y se para un semitono antes. Al final los cinco timbres
sostienen sus cinco armónicos, afinados de verdad, y el oído, que completa las series, oye debajo un re que no está sonando.

Partitura original. No cita ni imita ninguna pieza ni ningún rito de Sikkim. Las campanillas, el tambor, los cascabeles, el pan de
oro, el papel y el acorde final son síntesis propia; el resto suena con MuseScore_General (MIT).
"""
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.signal import fftconvolve

import sonido as S

B = 0.8                                                    # el pulso
C = 5 * B
FIN = 88.0
PARA, VUELVE = 72.0, 76.8                                  # aquí se paran; aquí vuelve a haber música
NOTA = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
n_ = lambda s: 12 * (int(s[-1]) + 1) + NOTA[s[0]] + s.count('#')
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
RE = hz(n_('D2'))
PARCIAL = dict(oro=3, gemas=5, grano=9, libros=15, plata=21)
R = np.random.default_rng(1955)


# ---------------------------------------------------------------- síntesis propia
def campanillas(notas, dur):
    """campanas pequeñas de mano: el golpe, un zumbido debajo y parciales que no son enteros. (t, nota, fuerza)"""
    y = np.zeros((int(dur * S.SR) + 5 * S.SR, 2), S.F32)
    for t0, m, v in notas:
        i, f = int(max(0, t0 + R.normal(0, .004)) * S.SR), hz(m)
        t = np.arange(int(4.2 * S.SR)) / S.SR
        p = R.uniform(-.55, .55)
        for h, a, c in ((.5, .16, 1.5), (1, 1, 1.25), (1.19, .20, .8), (1.505, .22, .7), (2.01, .42, .60), (2.74, .16, .34), (3.76, .12, .22), (5.41, .06, .12)):
            if f * h > 15000:
                continue
            for l in (0, 1):
                g = np.sqrt((1 + (p if l else -p)) / 2)
                y[i:i + len(t), l] += (.16 * v * a * g * np.sin(2 * np.pi * f * h * (1 + .0007 * (l - .5)) * t + R.uniform(0, 6.28)) * np.exp(-t / (c * (1200 / f) ** .35)) * (1 - np.exp(-t / .0012))).astype(S.F32)
        k = int(.012 * S.SR)
        y[i:i + k] += (.05 * v * R.standard_normal((k, 2)) * np.exp(-np.arange(k) / (.002 * S.SR))[:, None]).astype(S.F32)
    return y[:int(dur * S.SR)]


def tambor(golpes, dur):
    """tambor grande de dos parches, colgado: (t, 'd' centro | 't' borde, fuerza). Afinado en la, no en re"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    for t0, tipo, v in golpes:
        i = int(max(0, t0 + R.normal(0, .004)) * S.SR)
        t = np.arange(min(int(1.6 * S.SR), len(y) - i)) / S.SR
        if tipo == 'd':
            f = 55 * (1 + .30 * np.exp(-t / .022))
            s = np.sin(2 * np.pi * np.cumsum(f) / S.SR) * np.exp(-t / .42) + .42 * np.sin(2 * np.pi * 1.62 * 55 * t + 1) * np.exp(-t / .20) + .24 * np.sin(2 * np.pi * 2.31 * 55 * t) * np.exp(-t / .12) + .10 * np.sin(2 * np.pi * 3.52 * 55 * t) * np.exp(-t / .07)
        else:
            s = .42 * np.sin(2 * np.pi * 236 * t) * np.exp(-t / .055) + .30 * np.sin(2 * np.pi * 402 * t) * np.exp(-t / .035)
        r = S.filtro(R.standard_normal((len(t), 1)), 'low', 2600 if tipo == 'd' else 4200)[:, 0]
        s += r * np.exp(-t / (.010 if tipo == 'd' else .018)) * (.28 if tipo == 'd' else .34)
        y[i:i + len(t)] += (.5 * v * s * np.clip(t / .0018, 0, 1))[:, None] * (1.0, .93)
    return y


def cascabeles(ts, dur):
    """los tobillos de quien baila: un puñado de bolitas de latón por paso. (t, fuerza)"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    m = int(.12 * S.SR)
    t = np.arange(m) / S.SR
    for t0, v in ts:
        for _ in range(9):
            i = int((t0 + abs(R.normal(0, .035))) * S.SR)
            if i + m > len(y):
                continue
            f, p = R.uniform(4200, 8800), R.uniform(0, np.pi / 2)
            g = v * R.uniform(.3, 1) * np.exp(-t / R.uniform(.010, .030)) * (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 1.47 * t))
            y[i:i + m] += (.05 * g[:, None] * (np.cos(p), np.sin(p))).astype(S.F32)
    return y


def pan_de_oro(ts, dur):
    """una hoja de metal finísima que se posa: aire, y un brillo que apenas tiene nota. (t, nota, fuerza)"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    m = int(.9 * S.SR)
    t = np.arange(m) / S.SR
    for t0, n, v in ts:
        i, f = int(t0 * S.SR), hz(n)
        for l in (0, 1):
            x = sum(a * np.sin(2 * np.pi * f * h * t + R.uniform(0, 6.28)) * np.exp(-t / c) for h, a, c in ((1, .7, .34), (1.503, .35, .24), (2.24, .30, .20), (3.41, .22, .15), (4.87, .12, .10)))
            x = x * (.7 + .3 * np.sin(2 * np.pi * R.uniform(21, 31) * t + R.uniform(0, 6)))
            r = S.sosfilt(S.butter(2, (3200, 9500), 'band', fs=S.SR, output='sos'), R.standard_normal(m)) * np.exp(-t / .035)
            y[i:i + m, l] += (.10 * v * (x + .8 * r) * np.clip(t / .006, 0, 1)).astype(S.F32)
    return y


def papel(ts, dur):
    """un folio suelto que se vuelve: roce, comba y asiento. (t, segundos, fuerza)"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    for t0, largo, v in ts:
        i, n = int(t0 * S.SR), int(largo * S.SR)
        t = np.arange(n) / n
        g = np.interp(np.arange(n), np.arange(0, n + 70, 70), R.random(len(np.arange(0, n + 70, 70))) ** 3)
        for l in (0, 1):
            x = S.sosfilt(S.butter(2, (900, 6800), 'band', fs=S.SR, output='sos'), R.standard_normal(n)) * (.2 + g)
            b = S.sosfilt(S.butter(2, (160, 520), 'band', fs=S.SR, output='sos'), R.standard_normal(n)) * np.exp(-((t - .72) / .09) ** 2) * 1.6
            pan = np.interp(t, [0, 1], [.45, 1.0] if l == 0 else [1.0, .45])
            y[i:i + n, l] += (v * (x * np.sin(np.pi * t ** .7) ** 1.3 + b) * pan).astype(S.F32)
    return y


def aliento(ts, dur):
    """alguien que se quita la máscara y suelta el aire. (t, fuerza)"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    for t0, v in ts:
        i, m = int(t0 * S.SR), int(1.5 * S.SR)
        t = np.arange(m) / m
        for l in (0, 1):
            x = S.sosfilt(S.butter(2, (420, 1500), 'band', fs=S.SR, output='sos'), R.standard_normal(m)) + .30 * S.sosfilt(S.butter(2, (2200, 5200), 'band', fs=S.SR, output='sos'), R.standard_normal(m))
            y[i:i + m, l] += v * x * np.clip(t / .14, 0, 1) ** 1.5 * (1 - t) ** 2.0 * (.85, 1.0)[l]
    return y


ACORDE = [('oro', 76.8, .95), ('gemas', 78.4, .62), ('grano', 80.0, .40), ('libros', 81.6, .23), ('plata', 83.2, .11)]


def acorde(dur, partes=ACORDE):
    """los cinco tesoros, cada uno sosteniendo su armónico del re que nadie toca. Entran de uno en uno con su timbre;
    poco a poco se parecen, respiran a la vez y dejan de ser cinco"""
    n = int(dur * S.SR)
    t = np.arange(n) / S.SR
    a0 = int(ACORDE[0][1] * S.SR)
    tt = t[a0:]
    y = np.zeros((n, 2), S.F32)
    # un solo pulso para todos: es lo que hace que el oído los funda
    vib = 1 + .0011 * np.sin(2 * np.pi * 4.3 * tt) * S_(80, 84.5, tt)
    ola = 1 + .09 * np.sin(2 * np.pi * .42 * (tt - 83.2)) * S_(82, 85, tt)
    fase = 2 * np.pi * np.cumsum(RE * vib) / S.SR
    #           armónicos propios de cada timbre
    PROPIO = dict(oro=(1, .72, .50, .30, .17, .10, .05), gemas=(1, .50, .34, .18, .12, .06), grano=(1, .22, .10, .03), libros=(1, .45, .20, .08), plata=(1, .30, .12))
    PAN = dict(oro=-.12, gemas=.30, grano=-.32, libros=.14, plata=.0)
    for k, t0, v in partes:
        p = PARCIAL[k]
        u = tt - t0
        ent = np.clip(u / dict(oro=1.3, gemas=.5, grano=.9, libros=1.4, plata=.05)[k], 0, 1)
        env = ent * ent * (3 - 2 * ent)
        if k == 'gemas':                                                          # el trémolo de los macillos, que se va cerrando
            tr = .5 + .5 * np.abs(np.sin(np.pi * 9.5 * np.maximum(u, 0))) ** .6
            env = env * (tr + (1 - tr) * S_(0, 5.0, u))
        if k == 'plata':
            env = env * (.55 + .45 * np.exp(-np.maximum(u, 0) / .8))
        puro = 1 - .38 * S_(82.5, 86.5, tt)
        x = sum(a * puro ** j * np.sin(p * (j + 1) * fase + R.uniform(0, 6.28)) for j, a in enumerate(PROPIO[k]))
        x = .10 * v * x * env * ola
        g = (PAN[k] + 1) * np.pi / 4
        y[a0:, 0] += (x * np.cos(g) * 1.414).astype(S.F32)
        y[a0:, 1] += (x * np.sin(g) * 1.414).astype(S.F32)
    return y


def S_(a, b, x):
    q = np.clip((x - a) / (b - a), 0, 1)
    return q * q * (3 - 2 * q)


# ---------------------------------------------------------------- la partitura
#              programa GM, dB, paneo, anchura, paso alto, sala
MUESTRAS = dict(oro=(60, 2.0, -.16, .9, 70, 1.1), gemas=(15, 7.0, .26, .9, 160, .9), grano=(75, 3.0, -.28, .6, 220, 1.3), libros=(42, 4.0, .12, .6, 60, 1.0), pedal=(43, 4.0, 0, .6, 32, .6))


def partitura():
    P, X = {k: [] for k in MUESTRAS}, {k: [] for k in MUESTRAS}
    P.update(plata=[], tambor=[])

    def pon(q, t0, txt, v, leg=1.0):
        t = t0
        for tok in txt.split():
            a, d = tok.split(':')
            if a != '_':
                for m in a.split('+'):
                    if q in MUESTRAS:
                        P[q].append((max(0, t + R.normal(0, .006)), float(d) * B * leg, n_(m), int(v + R.normal(0, 2))))
                    else:
                        P[q].append((t, n_(m), v))
            t += float(d) * B

    # ---- 0–12  cinco luces. Las trompas dicen el nombre; luego, un tesoro por pulso
    pon('oro', .35, 'A2+E3:4.6', 58)
    pon('oro', 4.0, 'A3:1.5 G3:.5 A3:1 E3:2', 70, 1.03)
    pon('oro', 8.0, 'A2+A3:1.6', 86)
    P['plata'] += [(8.8, n_('G6'), .85), (8.8, n_('C#7'), .30)]
    pon('gemas', 9.6, 'F#5+A5:2', 92, 1.6)
    pon('grano', 10.4, 'E5:1.35', 88)
    pon('libros', 11.2, 'C#4:2.6', 82)
    pon('pedal', 0.3, 'A1:9.4', 46), pon('pedal', 12, 'A1:10', 44)
    # ---- 12–20  nieve: la plata, sola. Cada nota nace dos veces, como la primera pareja
    for t, m, v in ((12.8, 'E6', .62), (14.0, 'F#6', .56), (14.8, 'C#6', .60), (16.0, 'G6', .66), (16.8, 'F#6', .56), (17.6, 'E6', .58), (18.4, 'A5', .56), (19.2, 'C#6', .50)):
        P['plata'] += [(t, n_(m), v), (t + .4, n_(m) - 12, v * .52)]
    # ---- 20–32  danza: gemas y tambor, 3 + 2. Doce segundos, tres vueltas, cada una con más pies
    G = [['A4', 'E5', 'C#5', 'F#5', 'E5', 'G5', 'F#5', 'C#5', 'E5', 'C#5'], ['A4', 'E5', 'C#5', 'F#5', 'G5', 'A5', 'F#5', 'E5', 'C#5', 'E5'], ['A4', 'G5', 'E5', 'A5', 'F#5', 'C#6', 'A5', 'G5', 'E5', 'F#5']]
    for c, vuelta in enumerate(G):
        for i, m in enumerate(vuelta):
            t, a = 20 + c * C + i * B / 2, (1, .55, .62, .84, .58, .66, .92, .58, .78, .60)[i]
            P['gemas'].append((t + R.normal(0, .005), .9, n_(m), int(58 + 34 * a + 5 * c)))
            if c and i in (0, 3, 6, 8):
                P['gemas'].append((t + .006, 1.1, n_(m) - 12, int(48 + 28 * a + 6 * c)))
        for i, q, v in ((0, 'd', .78), (3, 't', .34), (4, 't', .24), (6, 'd', .58), (8, 't', .38), (9, 't', .26)):
            P['tambor'].append((20 + c * C + i * B / 2, q, v * (.80 + .14 * c)))
    P['tambor'].append((32.0, 'd', 1.0))
    pon('pedal', 20, 'A1:5 A1:5 A1:5', 58)
    # ---- 32–40  1905. Ningún tesoro: el tambor cuenta cuatro
    pon('pedal', 32.4, 'E1+A1:9', 50)
    P['tambor'] += [(t, 'd', v) for t, v in ((36.8, .46), (37.6, .42), (38.4, .38), (39.2, .32))]
    # ---- 40–52  el grano: una frase que se queda en el aire, y otra que la termina de decir
    pon('grano', 40.4, 'E5:1.5 F#5:.5 G5:1 A5:3.2', 82, 1.0)
    pon('grano', 46.4, 'E5:1 F#5:.5 G5:.5 A5:1 C#6:1 E6:2.6', 86, 1.02)
    pon('pedal', 40, 'A1:5 A1:5 A1:5', 46)
    # ---- 52–60  los libros: el chelo da su palabra. Donde vendría el re, un hueco
    pon('libros', 52.0, 'A2:.5 E3:1 F#3:.5 G3:1 A3:1.5 G3:.5 A3:.5 C#4:2.3', 84, 1.03)
    pon('libros', 58.4, 'E3:.75 G3:.25 F#3:.9', 70, 1.0)
    pon('pedal', 52, 'A1:5 A1:4.5', 42)
    # ---- 60–66,4  la fisura: se suman uno a uno, por primera vez
    for i in range(16):
        P['libros'].append((60 + i * B / 2, .30, n_(('A2', 'E3', 'A2', 'G3', 'A2', 'F#3', 'A2', 'E3')[i % 8]), int(66 + 2.0 * i)))
    pon('grano', 61.6, 'E5:1.5 F#5:.5 G5:2 A5:1.9', 80, 1.02)
    for i in range(24):
        P['gemas'].append((63.2 + i * B / 6, .3, n_(('C#5', 'E5', 'G5')[i % 3]), int(52 + 1.3 * i)))
    P['plata'] += [(64.8, n_('F#6'), .6), (65.6, n_('G6'), .7)]
    P['tambor'] += [(60 + 1.6 * k + d, 'd', v * (.8 + .08 * k)) for k in range(4) for d, v in ((0, .55), (.27, .34))]
    pon('pedal', 60, 'A1:4 A1:4', 62)
    # ---- 66,4–72  los cinco a la vez. La melodía sube, y se para en el do sostenido
    sube = 'E:1 F#:.5 G:.5 A:1 C#+:1 E+:.5 G+:.5 A+:.75 C#++:1.25'
    def linea(o):
        out = []
        for tok in sube.split():
            a, d = tok.split(':')
            out.append(f"{a.strip('+')}{o + a.count('+') + 0}:{d}")
        return ' '.join(out)
    pon('libros', 66.4, linea(3), 100, 1.03)
    pon('grano', 66.4, linea(4), 98, 1.03)
    t = 66.4
    for tok in linea(4).split():
        a, d = tok.split(':')
        k = max(1, int(round(float(d) / .25)))
        for i in range(k):
            P['gemas'] += [(t + i * .25 * B, .5, n_(a), 92 + 4 * (i == 0)), (t + i * .25 * B + .004, .5, n_(a) + 12, 76)]
        P['plata'].append((t, n_(a) + 24 if n_(a) < 76 else n_(a) + 12, .75))
        t += float(d) * B
    pon('oro', 66.4, 'A2+E3+A3:2 A2+G3+C#4:2 A2+E3+G3+C#4:1.5 A2+E3+A3+E4+G4:1.5', 98, 1.02)
    pon('pedal', 66.4, 'A1:7', 86)
    P['tambor'] += [(66.4 + b * B, 'd', v) for b, v in ((0, 1.0), (2, .8), (4, .9), (5, .7), (5.75, .95))]
    # nada pasa de aquí
    for k in P:
        P[k] = [q if len(q) == 3 or not (q[0] < PARA < q[0] + q[1]) else (q[0], PARA - .02 - q[0], *q[2:]) for q in P[k]]
    X['oro'] += [(0, .15), (2.2, .62), (3.9, .45), (4.4, .72), (7.6, .30), (8.0, .85), (9.0, .45), (9.6, 0), (66.3, 0), (66.4, .70), (70.4, .95), (71.9, 1.0), (72.0, 0), (FIN, 0)]
    X['pedal'] += [(0, .2), (3, .7), (8, .5), (12, .55), (20, .7), (32, .7), (40, .5), (52, .5), (60, .7), (66, .85), (71.9, 1), (72, 0), (FIN, 0)]
    X['grano'] += [(0, .8), (10.4, .5), (10.8, .85), (11.4, .5), (40.4, .5), (42.8, .8), (45.2, .15), (46.4, .5), (49.6, .9), (51.6, .2), (61.6, .5), (66.4, .85), (72, 1), (FIN, 1)]
    X['libros'] += [(0, .8), (11.2, .45), (12.0, .8), (13.3, .1), (52, .45), (54.4, .75), (55.6, .60), (56.8, .85), (58.2, .30), (58.5, .5), (59.8, .3), (60, .8), (66.4, .85), (72, 1), (FIN, 1)]
    for k in MUESTRAS:                                                              # la misma nota dos veces: se levanta el dedo antes de repetirla
        v = sorted(P[k])
        for i, (t, d, m, f) in enumerate(v):
            sig = next((q[0] for q in v[i + 1:] if q[2] == m and q[0] > t + .03), None)
            if sig is not None and t + d > sig - .02:
                v[i] = (t, max(.05, sig - .02 - t), m, f)
        P[k] = v
    nadie = [q for k in MUESTRAS for q in P[k] if q[2] % 12 == 2] + [q for q in P['plata'] if q[1] % 12 == 2]
    assert not nadie, f'alguien ha tocado un re: {nadie}'
    return P, X


CIMAS = [.08, .25, .43, .62, .84]                                                   # las cinco luces del primer segundo


# la mano en el fader: (segundo, dB). Todo es íntimo, como a la luz de una lámpara, hasta que dejan de estar solos
FADER = [(0, 7), (11.5, 5), (13, 4), (19.5, 4), (20, 5.5), (31, 5.5), (32.5, 3), (39.5, 5), (40.4, 8), (51, 8), (52, 6), (59.5, 6), (60.5, 4.5), (64, 2), (66.4, -1.5), (72, -1.5), (72.2, 2), (76, 2), (FIN, 2)]


def ambiente():
    aire = [(0, .02), (3, .07), (8, .03), (12, .05), (19, .04), (20, .02), (32, .06), (33.5, .16), (36, .30), (39, .10), (41, .10), (45.2, .22), (47, .08), (52, .02), (60, .10), (66, .20), (71.9, .26), (72.2, .05), (73.5, .035), (76, .03), (80, .015), (84, 0), (FIN, 0)]
    hojas = [(11.6, .75, .10), (19.6, .75, .12), (31.75, .7, .10), (39.6, .8, .11), (51.6, .8, .11), (59.6, .7, .12)]
    return aire, hojas


def mezcla(log=print):
    P, X = partitura()
    aire, hojas = ambiente()
    n = int(FIN * S.SR)
    with ThreadPoolExecutor(3) as ex:
        fs = {k: ex.submit(S.toca, sorted(P[k]), MUESTRAS[k][0], FIN, sorted(X[k])) for k in MUESTRAS}
        q = {k: f.result() for k, f in fs.items()}
    q.update(plata=campanillas(P['plata'], FIN), tambor=tambor(P['tambor'], FIN), oro_hoja=pan_de_oro([(t, n_(m), .55 + .08 * i) for i, (t, m) in enumerate(zip(CIMAS, ('A5', 'C#6', 'E6', 'F#6', 'G6')))], FIN),
             cascabel=cascabeles([(20 + 4 * c + i * B, .55 + .25 * c + .2 * (i in (0, 3))) for c in range(3) for i in range(5)], FIN), papel=papel(hojas, FIN), aliento=aliento([(73.35, .10)], FIN),
             viento=S.viento(aire, FIN), alud=S.alud(33.4, 4.2, FIN))
    ruta = dict({k: v[1:] for k, v in MUESTRAS.items()}, plata=(-9.0, .0, 1.0, 300, 1.5), tambor=(-9.5, 0, .8, 36, .7), oro_hoja=(-5.0, .0, 1.2, 700, 1.5), cascabel=(-5.0, .0, 1.1, 2500, .7), papel=(-4.0, 0, 1, 140, .5),
                aliento=(-7.0, .05, .8, 250, .35), viento=(-12.0, 0, 1.2, 140, .3), alud=(-7.0, 0, 1, 30, .5))
    t = np.arange(n) / S.SR
    seco, env, pistas = np.zeros((n, 2), S.F32), np.zeros((n, 2), S.F32), {}
    for k, x in q.items():
        db, pan, w, hp, s = ruta[k]
        y = S.ancho(S.filtro(x[:n], 'high', hp), pan, w) * 10 ** (db / 20)
        pistas[k] = y
        seco += y
        env += y * s
    sala = S.reverbera(S.filtro(env, 'high', 180), 3.0, .85, .022, 8586)
    corta = 1 - S_(PARA + .02, PARA + .85, t)                                       # la sala también se calla: el silencio es silencio
    musica = [k for k in q if k not in ('aliento', 'viento')]
    y = (seco + .32 * sala * corta[:, None].astype(S.F32)) * (10 ** (np.interp(t, *zip(*FADER)) / 20)).astype(S.F32)[:, None]
    # el final va aparte: sin nada de lo anterior debajo
    f = acorde(FIN) * .56
    pistas['acorde'] = f
    y = y + f + .22 * S.reverbera(f, 2.6, .8, .018, 21)
    y = S.filtro(y, 'high', 28)
    y *= (np.clip(t / .010, 0, 1) * np.cos(np.pi / 2 * np.clip((t - (FIN - 1.9)) / 1.85, 0, 1)) ** 1.4)[:, None]
    for _ in range(2):
        y = y * 10 ** ((-17.0 - S.sonoridad(y)[0]) / 20)
    y, red = S.limita(y)
    l, L = S.sonoridad(y)
    log(f'mezcla: {l:.1f} LUFS · pico real {20 * np.log10(S.pico_real(y)):.1f} dBTP · el limitador quita como mucho {-20 * np.log10(red):.1f} dB · {len(y) / S.SR:.1f} s')
    for c in range(22):
        i, j = int(c * C * S.SR), int((c + 1) * C * S.SR)
        niv = {k: 20 * np.log10(np.sqrt((v[i:j] ** 2).mean()) + 1e-7) for k, v in pistas.items()}
        log(f'  {c:2d} {c * C:5.1f} s {10 * np.log10((10 ** (L[int(c * C * 10):int((c + 1) * C * 10)] / 10)).mean()):6.1f}  ' + ' '.join(f'{k[:7]}{v:4.0f}' for k, v in sorted(niv.items(), key=lambda z: -z[1]) if v > -62))
    return y, pistas


def mide(y, log=print):
    """la nota que nadie toca: cuánta energía hay en ella (ninguna) y qué altura deduce de las demás un oído de manual"""
    x = y[int(84.0 * S.SR):int(86.0 * S.SR)].mean(1)
    F = np.abs(np.fft.rfft(x * np.hanning(len(x)), 1 << 19)) ** 2
    fr = np.fft.rfftfreq(1 << 19, 1 / S.SR)
    banda = lambda f: F[(fr > f * .985) & (fr < f * 1.015)].sum()
    tot = F.sum()
    log('energía en los re (dB respecto al total): ' + ' · '.join(f'{RE * k:.0f} Hz {10 * np.log10(banda(RE * k) / tot):.0f}' for k in (1, 2, 4, 8, 16)))
    log('energía en los cinco armónicos:           ' + ' · '.join(f'{k} {RE * p:.0f} Hz {10 * np.log10(banda(RE * p) / tot):.0f}' for k, p in PARCIAL.items()))
    # autocorrelación resumida (Meddis y Hewitt): cada banda del oído, rectificada, y se suman sus periodicidades
    lag = np.arange(int(S.SR / 400), int(S.SR / 45))
    A = np.zeros(len(lag))
    for f0 in np.geomspace(150, 3000, 28):
        b = S.sosfilt(S.butter(2, (f0 * .87, f0 * 1.15), 'band', fs=S.SR, output='sos'), x[:S.SR])
        b = np.maximum(b, 0)
        b = S.sosfilt(S.butter(2, 1200, 'low', fs=S.SR, output='sos'), b)
        b = b - b.mean()
        G = np.abs(np.fft.rfft(b, 2 * len(b))) ** 2
        r = np.fft.irfft(G)[:lag[-1] + 1]
        A += r[lag] / (r[0] + 1e-12) * np.sqrt((b ** 2).mean())
    p = lag[A.argmax()]
    log(f'altura que deduce el modelo de oído: {S.SR / p:.1f} Hz (el re grave es {RE:.1f} Hz)')
    m = lambda a, b: 20 * np.log10(np.sqrt((y[int(a * S.SR):int(b * S.SR)] ** 2).mean()) + 1e-9)
    log(f'nivel: antes de pararse {m(70, 72):.0f} dB · en el silencio {m(74.9, 76.7):.0f} dB · el acorde {m(84, 86):.0f} dB')


if __name__ == '__main__':
    import soundfile as sf
    y, _ = mezcla()
    mide(y)
    if sys.argv[1] == 'entera':
        sf.write(sys.argv[2], y, S.SR, subtype='PCM_24')
    elif sys.argv[1] == 'muestra':
        a, b, k = int(32.6 * S.SR), int(51.9 * S.SR), int(.5 * S.SR)
        u = np.linspace(0, 1, k)[:, None]
        z = np.concatenate([y[:a - k], y[a - k:a] * np.cos(u * np.pi / 2), np.zeros((int(.7 * S.SR), 2), S.F32), y[b:b + k // 5] * u[::5], y[b + k // 5:]])
        sf.write(sys.argv[2], z, S.SR, subtype='PCM_24')
