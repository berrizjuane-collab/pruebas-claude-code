"""musica.py — música que se desnuda. Partitura completa, 33 compases de 10/8 (89,1 s).

    python3 musica.py ../salida/musica.wav

La idea es una resta. Un laúd repite un giro de diez notas en compás de 10/8 (3+2+2+3), en sol lidio: suena a cuento por su
do sostenido, la nota «encantada». Cada pérdida de la historia arranca un instrumento y, mientras quedan, una nota del giro:

    12,7 s  el alud          el cristal       do sostenido
    17,9 s  la nieve         la flauta        si, la tercera que daba el color
    24,8 s  1895             el arpa          mi (tres notas, una por hombre, y calla)
    30,7 s  1934             las cuerdas      sol grave
    32,9 s  1937             el tambor        (quedan solo re y la: una quinta desnuda)
    44,6 s  cae la montaña   los chelos
    48,2 s  deja el piolet   el laúd

Queda una línea sola, y entonces otra voz, casi inaudible, tararea justo la nota que faltaba: el si. Después la montaña devuelve
algo, nunca todo: con el piolet vuelve el mi, con Günther el sol. El si ya solo lo tiene la voz humana y el do sostenido no vuelve:
cuando el giro llega a su sitio, en el compás de Tomek, se para. Los treinta y un trazos del final son treinta y una notas de laúd,
y cada una tiene la altura del trazo que cae: la melodía la escribe el perfil de la montaña.

Partitura original. No cita ni imita ninguna pieza; del Karakórum toma solo el timbre pulsado, el tambor de marco y el compás impar.
El laúd, el tambor, el cristal, la voz y el pincel son síntesis propia; el resto suena con MuseScore_General (MIT).
"""
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.signal import lfilter

import sonido as S
from guion import DURACION, ESCENAS

E = 0.27                                                   # la corchea, en segundos
C = 10 * E
NOTA = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
n_ = lambda s: 12 * (int(s[-1]) + 1) + NOTA[s[0]] + s.count('#')
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
R = np.random.default_rng(1953)

GIRO = ['G3', 'D4', 'E4', 'B4', 'A4', 'C#5', 'B4', 'A4', 'E4', 'D4']
ACENTO = [1.0, .62, .66, .86, .64, .92, .66, .84, .62, .66]
#        segundo: (qué pasa, notas que el giro pierde desde ahí)
PERDIDAS = {12.7: ('el alud', {'C#5'}), 17.9: ('la nieve', {'C#5', 'B4'}), 24.8: ('1895', {'C#5', 'B4', 'E4'}), 30.7: ('1934', {'C#5', 'B4', 'E4', 'G3'})}
CUENTA = [34.22 + 1.62 * i / 30 for i in range(31)]        # las marcas del recuento, como en escenas.Marcas
FIN = DURACION


# ---------------------------------------------------------------- síntesis propia
def cuerda(f, dur, v, brillo=0.5):
    """una cuerda pulsada: ruido que da vueltas en un tubo del largo de la nota y pierde agudos en cada vuelta"""
    n = int(dur * S.SR)
    p = S.SR / f
    N = int(p - 0.5)
    fr = p - 0.5 - N
    exc = R.standard_normal(N + 1)
    exc = lfilter([1 - (0.25 + 0.5 * (1 - brillo) * (1.2 - v))], [1, -(0.25 + 0.5 * (1 - brillo) * (1.2 - v))], exc)
    k = max(2, int(N * 0.13))                                                    # la púa, cerca del puente
    exc = exc - np.roll(exc, k)
    x = np.zeros(n)
    x[:min(n, N + 1)] = exc[:n]
    g = 10 ** (-3 * p / S.SR / (1.9 * (220 / f) ** 0.45))
    a = np.zeros(N + 3)
    a[0] = 1
    a[N], a[N + 1], a[N + 2] = -g * 0.5 * (1 - fr), -g * 0.5, -g * 0.5 * fr
    y = lfilter([1], a, x)
    return y / (np.abs(y).max() + 1e-9) * v


def laud(notas, dur):
    """caja de madera y parche, y cuatro cuerdas que nadie toca y suenan solas"""
    y = np.zeros(int(dur * S.SR) + S.SR * 4)
    for t, d, m, v in notas:
        i = int(max(0, t + R.normal(0, 0.005)) * S.SR)
        s = cuerda(hz(m), min(d, 3.2), v)
        s2 = cuerda(hz(m) * 1.0017, min(d, 3.2), v * 0.45, 0.35)
        s[:len(s2)] += s2
        s[-int(.05 * S.SR):] *= np.linspace(1, 0, int(.05 * S.SR))
        y[i:i + len(s)] += s
    y = y[:int(dur * S.SR)]
    caja = np.zeros_like(y)
    for f0, q, a in ((118, 9, .9), (236, 11, .8), (415, 10, .55), (720, 9, .35), (1450, 6, .22)):
        w = 2 * np.pi * f0 / S.SR
        r_ = np.exp(-w / (2 * q))
        caja += a * lfilter([(1 - r_)], [1, -2 * r_ * np.cos(w), r_ * r_], y)
    sim = np.zeros_like(y)
    for m in ('D3', 'A3', 'D4', 'G4'):
        w = 2 * np.pi * hz(n_(m)) / S.SR
        r_ = np.exp(-1 / (1.4 * S.SR))
        sim += lfilter([1 - r_], [1, -2 * r_ * np.cos(w), r_ * r_], y)
    z = 0.62 * y + 0.55 * caja / (np.abs(caja).max() + 1e-9) * np.abs(y).max() + 0.10 * sim / (np.abs(sim).max() + 1e-9) * np.abs(y).max()
    z = S.filtro(z[:, None], 'low', 5200, 2)[:, 0]                                # la yema, no la uña: sin chasquido
    return np.stack([z, np.roll(z, 11)], 1).astype(S.F32)


def tambor(golpes, dur):
    """tambor de marco: (t, 'd' grave en el centro | 't' seco en el borde, fuerza)"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    for t0, tipo, v in golpes:
        i = int(max(0, t0 + R.normal(0, 0.004)) * S.SR)
        t = np.arange(min(int(0.9 * S.SR), len(y) - i)) / S.SR
        if tipo == 'd':
            f = 78 * (1 + 0.35 * np.exp(-t / 0.018))
            s = np.sin(2 * np.pi * np.cumsum(f) / S.SR) * np.exp(-t / 0.24) + 0.4 * np.sin(2 * np.pi * 1.59 * 78 * t) * np.exp(-t / 0.12) + 0.2 * np.sin(2 * np.pi * 2.14 * 78 * t) * np.exp(-t / 0.09)
        else:
            s = 0.5 * np.sin(2 * np.pi * 318 * t) * np.exp(-t / 0.045) + 0.35 * np.sin(2 * np.pi * 517 * t) * np.exp(-t / 0.03)
        s += R.standard_normal(len(t)) * np.exp(-t / (0.006 if tipo == 'd' else 0.014)) * (0.10 if tipo == 'd' else 0.22)
        y[i:i + len(t)] += (0.5 * v * s * np.clip(t / 0.0015, 0, 1))[:, None] * (1.0, 0.92)
    return y


def cristal(notas, dur):
    """el castillo: copas de vidrio. Parciales inarmónicos con ataque blando y cola larga"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    for t0, m, v in notas:
        i, f = int(t0 * S.SR), hz(m)
        t = np.arange(min(int(3.0 * S.SR), len(y) - i)) / S.SR
        for k, (h, a, c) in enumerate(((1, 1, 1.0), (2.32, .22, .5), (4.25, .12, .28), (6.63, .05, .16))):
            for l in (0, 1):
                y[i:i + len(t), l] += (0.2 * v * a * np.sin(2 * np.pi * f * h * (1 + 0.0006 * (l - .5)) * t + R.uniform(0, 6.28)) * np.exp(-t / (0.9 * c)) * (1 - np.exp(-t / 0.004))).astype(S.F32)
    return y


def boca_cerrada(notas, dur):
    """alguien tararea muy cerca y muy bajo: pulso glotal, tres formantes de la m y un poco de aire. notas: (t, dur, nota, v)"""
    n = int(dur * S.SR)
    t = np.arange(n) / S.SR
    f, a = np.full(n, hz(notas[0][2])), np.zeros(n)
    for t0, d, m, v in notas:
        i, j = int(t0 * S.SR), int(min(dur, t0 + d) * S.SR)
        f[i:] = hz(m)
        u = np.linspace(0, d, j - i)
        a[i:j] = np.maximum(a[i:j], v * np.clip(u / min(0.55, .45 * d), 0, 1) ** 1.5 * np.clip((d - u) / min(0.9, .5 * d), 0, 1) ** 1.3)
    k = int(0.09 * S.SR)
    f = np.convolve(np.pad(f, k, 'edge'), np.hanning(k) / np.hanning(k).sum(), 'same')[k:-k]
    a = np.convolve(a, np.hanning(k) / np.hanning(k).sum(), 'same')
    der = np.interp(t, np.arange(0, dur + 1, .25), R.normal(0, 0.0022, int((dur + 1) / .25) + 1)[:len(np.arange(0, dur + 1, .25))])
    f = f * (1 + 0.0045 * np.sin(2 * np.pi * 4.9 * t) * np.clip(a / (a.max() + 1e-9), 0, 1) + der)
    ph = np.cumsum(f) / S.SR
    x = sum(np.sin(2 * np.pi * h * ph) / h ** 1.75 for h in range(1, 14))
    x = x + 0.035 * R.standard_normal(n)
    y = 1.0 * x
    for f0, bw, g in ((270, 70, 1.6), (1050, 160, 0.20), (2250, 260, 0.08)):
        r_ = np.exp(-np.pi * bw / S.SR)
        w = 2 * np.pi * f0 / S.SR
        y += g * lfilter([1 - r_], [1, -2 * r_ * np.cos(w), r_ * r_], x)
    y = y / np.sqrt(np.convolve(y ** 2, np.ones(9600) / 9600, 'same') + 1e-9)    # la voz, a nivel constante: manda la envolvente
    y = S.filtro((y * a)[:, None], 'low', 2600)[:, 0]
    return np.stack([y * 0.72, y], 1).astype(S.F32) * 0.05                       # un poco a la derecha: el lado del hueco


def pincel(ts, dur):
    """un trazo que se arranca del lienzo: cerdas secas sobre grano"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    for t0, largo, v in ts:
        i, n = int(t0 * S.SR), int(largo * S.SR)
        t = np.arange(n) / n
        g = np.interp(np.arange(n), np.arange(0, n + 90, 90), R.random(len(np.arange(0, n + 90, 90))) ** 2.2)
        for l in (0, 1):
            x = S.sosfilt(S.butter(2, (1400, 7800), 'band', fs=S.SR, output='sos'), R.standard_normal(n))
            pan = np.interp(t, [0, 1], [1.0, 0.45] if l == 0 else [0.45, 1.0])
            y[i:i + n, l] += (v * x * (0.25 + g) * np.sin(np.pi * t ** 0.55) ** 1.4 * pan).astype(S.F32)
    return y


def toque(ts, dur):
    """la punta del pincel que se apoya: (t, fuerza, paneo)"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    m = int(0.09 * S.SR)
    t = np.arange(m) / S.SR
    for t0, v, pan in ts:
        i = int(t0 * S.SR)
        if i + m > len(y):
            continue
        r = S.sosfilt(S.butter(2, (650, 3400), 'band', fs=S.SR, output='sos'), R.standard_normal(m)) * np.exp(-t / R.uniform(.005, .011))
        g = 0.9 * np.sin(2 * np.pi * R.uniform(150, 215) * t) * np.exp(-t / 0.018)
        p = (pan + 1) * np.pi / 4
        y[i:i + m] += (0.35 * v * (r + g) * np.clip(t / .001, 0, 1))[:, None] * (np.cos(p), np.sin(p))
    return y


def pisada(ts, dur):
    """nieve dura que cede: cruje al apoyar y se asienta. (t, fuerza, paneo)"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    m = int(0.19 * S.SR)
    t = np.arange(m) / S.SR
    for t0, v, pan in ts:
        i = int(t0 * S.SR)
        g = np.interp(np.arange(m), np.arange(0, m + 60, 60), R.random(len(np.arange(0, m + 60, 60))) ** 3)
        x = S.sosfilt(S.butter(2, (900, 5200), 'band', fs=S.SR, output='sos'), R.standard_normal(m)) * g * 2.2
        x += 1.5 * S.sosfilt(S.butter(2, (90, 260), 'band', fs=S.SR, output='sos'), R.standard_normal(m)) * np.exp(-t / .035)
        p = (pan + 1) * np.pi / 4
        y[i:i + m] += (v * x * np.clip(t / .012, 0, 1) * np.exp(-t / .07))[:, None] * (np.cos(p), np.sin(p))
    return y


def aliento(ts, dur):
    """una espiración larga, por la boca, con frío. (t, fuerza)"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    for t0, v in ts:
        i, m = int(t0 * S.SR), int(1.15 * S.SR)
        t = np.arange(m) / m
        for l in (0, 1):
            x = S.sosfilt(S.butter(2, (480, 1500), 'band', fs=S.SR, output='sos'), R.standard_normal(m)) + .35 * S.sosfilt(S.butter(2, (2400, 5200), 'band', fs=S.SR, output='sos'), R.standard_normal(m))
            y[i:i + m, l] += v * x * np.clip(t / .12, 0, 1) ** 1.5 * (1 - t) ** 2.2 * (1.0, .8)[l]
    return y


def acero(t0, v, dur):
    """el piolet entra en la nieve helada y la cruz tiembla"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    i, m = int(t0 * S.SR), int(1.6 * S.SR)
    t = np.arange(m) / S.SR
    x = sum(a * np.sin(2 * np.pi * f * t + p) * np.exp(-t / d) for f, a, d, p in ((1170, .5, .22, 0), (2731, .35, .30, 1), (4417, .20, .16, 2), (6350, .10, .09, 3)))
    x += 2.2 * S.sosfilt(S.butter(2, (300, 2600), 'band', fs=S.SR, output='sos'), R.standard_normal(m)) * np.exp(-t / .016) + 1.2 * np.sin(2 * np.pi * 96 * t) * np.exp(-t / .05)
    y[i:i + m] += (v * x * np.clip(t / .0008, 0, 1))[:, None] * (1.0, .8)
    return y


# ---------------------------------------------------------------- la partitura
#              programa GM, dB, paneo, anchura, paso alto, sala
MUESTRAS = dict(flauta=(73, -3.0, 0.20, 0.6, 220, 1.2), arpa=(46, 3.0, 0.30, 0.9, 70, 1.0), cuerdas=(48, -2.5, -0.10, 1.1, 130, 1.1), chelos=(42, 1.0, -0.22, 0.7, 60, 0.9),
                bajo=(43, 6.0, 0.05, 0.6, 34, 0.7), linea=(41, 5.0, -0.06, 0.5, 120, 1.5))


def perfil_final():
    """los treinta y un trazos del cierre: cuándo cae cada uno y qué nota le toca por su altura en el cuadro"""
    from escenas import caen31
    t, y = caen31()
    esc = [n_(m) for m in ('D3', 'E3', 'G3', 'A3', 'D4', 'E4', 'G4', 'A4', 'D5', 'E5')]        # solo lo que la montaña devolvió: ni si ni do sostenido
    q = np.clip((y.max() - y) / (y.max() - y.min()), 0, 1) ** .9
    return sorted((float(a), esc[int(round(b * (len(esc) - 1)))]) for a, b in zip(t, q))


def partitura():
    P, X = {k: [] for k in MUESTRAS}, {k: [] for k in MUESTRAS}
    P.update(laud=[], tambor=[], cristal=[])

    def pon(q, c, txt, v, leg=1.0):
        t = c * C
        for tok in txt.split():
            a, d = tok.split(':')
            if a != '_':
                for m in a.split('+'):
                    P[q].append((max(0, t + R.normal(0, .007)), float(d) * E * leg, n_(m), int(v + R.normal(0, 2))))
            t += float(d) * E

    def toca(t, m, v, d=2.6):
        P['laud'].append((t, d, n_(m) if isinstance(m, str) else m, v))

    # ---- el giro: entero en el cuento, y con una nota menos en cada pérdida
    for c in range(0, 13):
        for i, (m, a) in enumerate(zip(GIRO, ACENTO)):
            t = (c * 10 + i) * E
            fuera = set()
            for k in PERDIDAS:
                if t >= k - .05:
                    fuera = PERDIDAS[k][1]
            if m in fuera or t > 32.8:
                continue
            toca(t, m, a * (0.60 + 0.05 * min(c, 4)) * (1 if c < 5 else .92))
    for i, t in enumerate(CUENTA):                                                  # treinta y uno, contados: una sola cuerda
        toca(t, 'D4', (.30 + .16 * np.sin(np.pi * i / 30)) * (1.25 if i in (0, 30) else 1), .5 if i < 30 else 3.0)
    for c, i, m, v in ((14, 0, 'D4', .50), (14, 4, 'A4', .44), (15, 0, 'D4', .52), (15, 3, 'A4', .46), (15, 7, 'D4', .46), (16, 0, 'D4', .60), (16, 3, 'A4', .55)):
        toca((c * 10 + i) * E, m, v)
    for k, m in enumerate(('D3', 'A3', 'D4')):                                      # clava el piolet: las tres cuerdas al aire
        toca(45.57 + .035 * k, m, .80 - .06 * k, 3.2)
    toca(46.98, 'A4', .46), toca(47.79, 'D4', .40, 3.2)                              # lo último que dice el laúd antes de quedarse arriba

    # ---- el tambor de marco, de puntillas: 3+2+2+3. Calla con el alud de 1937
    for c in range(1, 12):
        for i, g, v in ((0, 'd', .62), (3, 't', .30), (5, 'd', .42), (7, 't', .34), (9, 't', .18)):
            if c in (8, 9) and i in (3, 9):
                continue
            P['tambor'].append(((c * 10 + i) * E, g, v * (0.7 + 0.1 * min(c, 4)) * (1.12 if 5 <= c < 8 else 1)))
    P['tambor'].append((12 * C, 'd', .8))

    # ---- el cristal: contesta al do sostenido, arriba; crece con el castillo y se rompe con él
    for c, l in ((0, ((5, 'C#7'),)), (1, ((5, 'C#7'), (7, 'A6'))), (2, ((3, 'B6'), (5, 'C#7'), (8, 'E7'))), (3, ((2, 'D7'), (5, 'C#7'))), (4, ((3, 'B6'), (5, 'C#7')))):
        for i, m in l:
            P['cristal'].append(((c * 10 + i) * E, n_(m), 0.55 + 0.06 * c))
    for i, m in enumerate(('G5', 'B5', 'D6', 'E6', 'F#6', 'A6', 'B6', 'C#7', 'D7', 'E7', 'F#7', 'G7')):
        P['cristal'].append((9.32 + 1.72 * (i / 11) ** .85, n_(m), .30 + .015 * i))
    for i in range(26):
        P['cristal'].append((12.74 + .95 * (i / 25) ** 1.5 + R.uniform(0, .02), n_(('F#7', 'C#7', 'E7', 'B6', 'G#6', 'D7', 'A#6')[i % 7]) - 5 * (i // 7) + int(R.integers(-1, 2)), .46 * (1 - i / 34)))

    # ---- el cuento
    pon('flauta', 1, 'D5:3 E5:2 F#5:2 E5:3 C#5:5 D5:2 B4:3 G5:3 F#5:2 E5:2 C#5:3 D5:5', 74, 1.02)
    pon('flauta', 5, '_:3 B4:4 A4:3 E5:5 D5:1.5', 64, 1.02)                         # la nieve se la lleva a media frase
    X['flauta'] += [(C, .45), (2 * C, .75), (3.3 * C, .95), (4.7 * C, .8), (5.3 * C, .8), (6.3 * C, .6), (17.9, .30), (18.1, 0), (FIN, 0)]
    for c, (b, ar, cu) in enumerate((('G2', 'G2:3 D3:2 A3:2 B3:3', 'B3+D4'), ('A2', 'A2:3 E3:2 C#4:2 E4:3', 'C#4+E4'), ('E2', 'E2:3 B2:2 G3:2 B3:3', 'B3+E4+G4'), ('A2', 'A2:3 E3:2 A3:2 C#4:2', 'A3+C#4+F#4')), 1):
        pon('arpa', c, ar, 60 + 3 * c, 2.2)
        pon('chelos', c, f'{b}:10' if c < 4 else f'{b}:7', 62)
        pon('cuerdas', c, f'{cu}:10' if c < 4 else f'{cu}:7', 54 + 3 * c, 1.04)
    # ---- la pared
    for c, b, ar, cu in ((5, 'E2', 'E2:3 B2:2 G3:2 E4:3', 'B3+E4+G4'), (6, 'G2', 'G2:3 D3:2 A3:2 E4:3', 'A3+D4+G4'), (7, 'A2', 'A2:3 E3:2 A3:2 E4:3', 'A3+E4')):
        pon('arpa', c, ar, 62, 2.2), pon('chelos', c, f'{b}:10', 74), pon('bajo', c, f'{b}:10', 66), pon('cuerdas', c, f'{cu}:10', 62, 1.03)
    # ---- 1895: tres notas, una por hombre, y el arpa no vuelve
    pon('chelos', 8, 'D2+A2:10', 60), pon('chelos', 9, 'D2+A2:10', 56), pon('cuerdas', 8, 'D4+A4:10 D4+G4:10', 54, 1.02)
    P['arpa'] += [(23.15, 2.4, n_('E5'), 74), (23.95, 2.4, n_('A4'), 70), (24.75, 3.4, n_('E4'), 66)]
    # ---- 1934: el que se queda y el que no puede bajar: dos notas juntas que no se sueltan
    pon('cuerdas', 10, 'G3+D4:10 A3+D4:4.5', 66, 1.0)
    pon('chelos', 10, 'G2:3 A2:2 B2:5 D3:4.5', 72, 1.03)
    X['cuerdas'] += [(C, .15), (3 * C, .55), (4.6 * C, .85), (4.75 * C, .4), (5 * C, .75), (6.6 * C, .8), (7.9 * C, .45), (8.2 * C, .35), (9.8 * C, .4), (10.4 * C, .72), (30.5, .85), (30.95, 0), (FIN, 0)]
    # ---- 1953: los chelos suben con él, y se despeñan con la montaña
    pon('chelos', 13, '_:5 D2+A2:5', 52), pon('chelos', 14, 'D2+A2:10', 56)
    pon('bajo', 14, 'D2:10 D2:10 D2:5', 74, 1.03)
    pon('chelos', 14, '_:4 D3:3 E3:3 G3:3 A3:4 D4:3 E4:2 G4:3', 84, 1.05)
    X['chelos'] += [(C, .4), (4.6 * C, .75), (5 * C, .85), (7.9 * C, .7), (8.1 * C, .5), (9.9 * C, .45), (10.5 * C, .8), (30.6, .85), (31.3, .0), (13.45 * C, 0), (13.9 * C, .45), (14.4 * C, .5), (15.2 * C, .72), (43.4, 1.0), (43.9, .95), (44.6, 0), (FIN, 0)]
    X['bajo'] += [(5 * C, .75), (6.6 * C, .8), (7.95 * C, .3), (8 * C, 0), (14 * C, .15), (15 * C, .5), (43.4, 1.0), (43.9, .95), (44.6, 0), (FIN, 0)]

    # ---- la noche: una sola línea, con lo que quedó
    pon('linea', 19.2, 'A4:5 G4:2 E4:3 D4:7', 68, 1.02)
    pon('linea', 21.1, 'E4:3 G4:2 A4:4 D5:9', 70, 1.02)
    # ---- lo que devuelve
    pon('linea', 23, '_:4 A4:3 G4:3 E4:5 D4:5 E4:5 G4:7', 68, 1.03)
    # ---- los que suben: dos líneas, una detrás de la otra
    pon('linea', 26.24, 'D4:1.5 E4:1.5 G4:1.5 A4:1.5 D5:1.6', 74, 1.06)
    pon('linea', 27, 'E5:5 D5:2 A4:3 D5:6', 76, 1.04)
    # ---- lo que queda
    pon('linea', 30, '_:2 A4:5 G4:2 E4:3 D4:8', 64, 1.03)
    X['linea'] += [(19.1 * C, .3), (19.5 * C, .68), (20.1 * C, .62), (20.9 * C, .30), (21.1 * C, .3), (21.9 * C, .66), (22.4 * C, .74), (22.8 * C, .2), (23.3 * C, .4), (23.9 * C, .62), (24.9 * C, .5), (25.2 * C, .62), (25.9 * C, .25),
                   (26.2 * C, .45), (26.9 * C, .66), (27.4 * C, .74), (28 * C, .6), (28.5 * C, .35), (28.7 * C, .0), (30.1 * C, .0), (30.3 * C, .5), (30.9 * C, .6), (31.6 * C, .35), (32 * C, 0), (FIN, 0)]
    # ---- y otra, apenas: la nota que faltaba
    voz = [(56.75, 1.9, 'B3', .45), (58.4, 2.1, 'B3', .72), (60.3, 2.5, 'D4', .95), (64.2, 2.6, 'B3', .55), (67.6, 2.5, 'B3', .60),
           (71.22, .62, 'D4', .60), (71.62, .62, 'E4', .66), (72.02, .62, 'G4', .72), (72.42, .62, 'A4', .72), (72.85, 1.6, 'B3', .95), (74.2, 1.5, 'A3', .75), (75.6, 1.3, 'B3', .55),
           (82.9, 2.3, 'A3', .6), (84.9, 3.6, 'B3', 1.0)]
    voz = [(a, d, n_(m), v) for a, d, m, v in voz]

    # ---- el laúd vuelve, con el piolet; y con Günther recupera el sol. Lo demás no
    vuelve = {24: {'D4', 'E4', 'A4'}, 25: {'D4', 'E4', 'A4', 'G3'}, 26: {'D4', 'E4', 'A4', 'G3'}, 27: {'D4', 'E4', 'A4', 'G3'}, 28: {'D4', 'E4', 'A4', 'G3'}}
    toca(64.02, 'D4', .42), toca(64.29, 'E4', .46)
    for c, tiene in vuelve.items():
        for i, (m, a) in enumerate(zip(GIRO, ACENTO)):
            if m not in tiene or (c == 28 and i >= 5):                              # aquí iría el do sostenido
                continue
            toca((c * 10 + i) * E, m, a * {24: .50, 25: .54, 26: .60, 27: .66, 28: .52}[c])
    # ---- treinta y un trazos, treinta y una notas
    for i, (t, m) in enumerate(perfil_final()):
        toca(t, m, .20 + .06 * np.sin(np.pi * i / 30) + (.12 if i == 30 else 0), 1.6)
    for c, i, m, v in ((30, 5, 'G3', .44), (30, 6, 'D4', .36), (30, 7, 'E4', .38), (30, 9, 'A4', .42), (31, 3, 'D4', .36), (31, 5, 'A4', .38), (31, 8, 'E4', .32), (32, 1, 'D4', .32)):
        toca((c * 10 + i) * E, m, v, 3.0)
    toca(87.93, 'D3', .40, 1.2)                                                     # y se acabó
    for k in MUESTRAS:                                                              # la misma nota dos veces: se levanta el dedo antes de repetirla
        v = sorted(P[k])
        for i, (t, d, m, f) in enumerate(v):
            sig = next((q[0] for q in v[i + 1:] if q[2] == m and q[0] > t + .05), None)
            if sig is not None and t + d > sig - .03:
                v[i] = (t, sig - .03 - t, m, f)
        P[k] = v
    return P, X, voz


def pinceladas():
    """lo que se oye del cuadro: cada cosa que cae, vuela o se posa, en el instante en que se ve"""
    barre = [(0.0, 1.02, .16), (1.0, 1.5, .07), (2.0, 1.4, .06), (13.0, 1.5, .16), (15.3, .8, .06), (16.4, .7, .05), (17.85, 1.5, .13), (18.9, 1.5, .11), (20.8, .7, .10), (21.2, .6, .09), (21.6, .6, .07),
             (23.12, .55, .15), (23.92, .55, .15), (24.72, .60, .15), (26.42, .7, .12), (26.95, .8, .06), (30.66, .85, .22), (31.0, .7, .10), (32.86, 1.1, .12), (37.02, .8, .24), (37.45, 1.2, .06),
             (42.24, 1.0, .14), (43.55, 1.1, .20), (44.95, .62, .18), (45.7, .9, .05), (48.22, 1.62, .24), (50.35, .9, .05), (61.0, 1.0, .14), (61.95, .9, .08), (63.2, .8, .07), (66.05, .5, .10), (66.6, .75, .18), (67.2, 1.0, .08),
             (69.8, .5, .08), (70.1, .9, .20), (71.3, .8, .05), (75.35, 1.3, .10), (77.8, 1.1, .16), (78.4, .8, .08)]
    apoya = [(21.75 + .75 * i / 30, .20 + .10 * R.random(), -.8 + 1.6 * i / 30) for i in range(31)]
    apoya += [(t, .16, -.8 + 1.6 * i / 30) for i, t in enumerate(CUENTA)] + [(t, .12, R.uniform(-.7, .7)) for t, _ in perfil_final()]
    pasos = [(38.8 + (k + 1) * .215, .16 + .05 * (k % 2) + .004 * k, -.55 + .8 * k / 28) for k in range(28)]
    vaho = [(t, .10) for t in np.arange(51.7, 60.0, 1.62)]
    aire = [(0, .0), (12.6, .0), (13.6, .22), (15.5, .08), (18.5, .16), (20.5, .06), (22.5, .08), (24.8, .16), (26.0, .10), (30.2, .16), (30.9, .62), (31.9, .20), (32.8, .10), (34.0, .02), (36.7, .03), (37.3, .75), (38.4, .26),
            (41.0, .34), (43.6, .9), (44.7, .30), (46, .20), (48.2, .22), (49.6, .40), (52, .24), (56, .15), (60.2, .07), (62.5, .03), (67, .03), (70, .06), (71.2, .28), (75.2, .30), (76.8, .38), (78.6, .14), (81, .05), (84.5, .03), (87, 0), (FIN, 0)]
    return barre, apoya, pasos, vaho, aire


# la mano en el fader: (segundo, dB). El arco se llena, se vacía, empuja hasta la cumbre y se queda sin nada
FADER = [(0, 0), (12.6, 0), (13.2, 0), (32.8, 0), (34, 0), (38, 0), (43.5, 0), (48, 0), (60, 0), (77, 0), (FIN, 0)]


def mezcla(log=print):
    P, X, voz = partitura()
    barre, apoya, pasos, vaho, aire = pinceladas()
    n = int(FIN * S.SR)
    seco, env = np.zeros((n, 2), S.F32), np.zeros((n, 2), S.F32)
    pistas = {}
    with ThreadPoolExecutor(4) as ex:
        fs = {k: ex.submit(S.toca, sorted(P[k]), MUESTRAS[k][0], FIN, sorted(X[k]) or None) for k in MUESTRAS}
        q = {k: f.result() for k, f in fs.items()}
    # lo sintetizado va en orden: comparten el azar, y así cada vez sale igual
    q.update(laud=laud(P['laud'], FIN), tambor=tambor(P['tambor'], FIN), cristal=cristal(P['cristal'], FIN), voz=boca_cerrada(voz, FIN), pincel=pincel(barre, FIN), toque=toque(apoya, FIN),
             pisada=pisada(pasos, FIN), aliento=aliento(vaho, FIN), acero=acero(45.57, .22, FIN), viento=S.viento(aire, FIN))
    q['alud'] = S.alud(12.75, 3.0, FIN) + .55 * S.alud(17.7, 3.0, FIN, 10) + 1.0 * S.alud(32.5, 2.6, FIN, 11) + .65 * S.alud(43.4, 1.7, FIN, 12)
    ruta = dict({k: v[1:] for k, v in MUESTRAS.items()}, laud=(-7.5, -0.10, 0.8, 70, 0.8), tambor=(-9.5, 0.05, 0.8, 38, 0.6), cristal=(-15.0, 0.30, 1.2, 500, 1.7), voz=(-11.5, 0.24, 0.8, 110, 1.3),
                pincel=(-6.0, 0.0, 1.0, 900, 0.7), toque=(-10.0, 0.0, 1.0, 120, 0.7), pisada=(-9.0, 0.0, 1.0, 80, 0.5), aliento=(-9.0, -0.30, 0.8, 300, 0.4), acero=(-8.0, 0.05, 1.0, 80, 1.4), viento=(-10.0, 0.0, 1.2, 140, 0.4), alud=(-10.0, 0.0, 1.0, 30, 0.4))
    t = np.arange(n) / S.SR
    mano = 10 ** (np.interp(t, *zip(*FADER)) / 20).astype(S.F32)[:, None]
    for k, x in q.items():
        db, pan, w, hp, s = ruta[k]
        y = S.ancho(S.filtro(x[:n], 'high', hp), pan, w) * 10 ** (db / 20) * mano
        pistas[k] = y
        seco += y
        env += y * s
    y = seco + 0.34 * S.reverbera(S.filtro(env, 'high', 170), 3.1, 0.85, 0.024, 8126)
    y = S.filtro(y, 'high', 28)
    y *= (np.clip(t / 0.012, 0, 1) * np.cos(np.pi / 2 * np.clip((t - (FIN - 0.75)) / 0.72, 0, 1)) ** 1.5)[:, None]
    for _ in range(2):
        y = y * 10 ** ((-17.0 - S.sonoridad(y)[0]) / 20)
    y, red = S.limita(y)
    l, L = S.sonoridad(y)
    log(f'mezcla: {l:.1f} LUFS · pico real {20 * np.log10(S.pico_real(y)):.1f} dBTP · el limitador quita como mucho {-20 * np.log10(red):.1f} dB · {len(y) / S.SR:.1f} s')
    for c in range(33):
        i, j = int(c * C * S.SR), int((c + 1) * C * S.SR)
        niv = {k: 20 * np.log10(np.sqrt((v[i:j] ** 2).mean()) + 1e-7) for k, v in pistas.items()}
        esc = next(k for k, (a, b) in ESCENAS.items() if a <= c < b)
        log(f'  {c:2d} {esc[:8]:8s} {c * C:5.1f} s {10 * np.log10((10 ** (L[int(c * C * 10):int((c + 1) * C * 10)] / 10)).mean()):6.1f}  ' + ' '.join(f'{k[:5]}{v:4.0f}' for k, v in sorted(niv.items(), key=lambda z: -z[1]) if v > -62))
    return y, pistas


if __name__ == '__main__':
    import soundfile as sf
    y, _ = mezcla()
    sf.write(sys.argv[1], y, S.SR, subtype='PCM_24')
