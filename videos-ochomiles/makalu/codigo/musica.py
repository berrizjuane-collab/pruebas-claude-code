"""musica.py — «Dos, tres, cuatro». Dos relojes y una sola nota.

    python3 musica.py fragmento ../propuesta/3_musica_fragmento.wav      → 1954 y los tres días de mayo de 1955 (de 20,7 a 62,6 s)

El reloj grande da un golpe cada 6,9 segundos, siempre exacto. El pequeño late nueve veces en ese hueco, a 78 por minuto, y se
adelanta y se atrasa como cualquiera. Nueve es dos más tres más cuatro: los que subieron cada día.

Debajo de todo hay un do grave que no cambia ni una sola vez. Lo que cambia es quién canta encima. En 1954 lleva pegados un re bemol
y un sol bemol, y es la misma nota la que da miedo. En 1955 la melodía se construye por días:

    15 de mayo   dos voces      sol do                        una quinta abierta: ni alegre ni triste, todavía
    16 de mayo   tres voces     mi re mi                     la tercera mayor llega con la tercera cuerda
    17 de mayo   cuatro voces   fa mi re do                  y la frase cierra
    los nueve    todos          sol do · mi re mi · fa mi re do

Cada grupo canta tantas notas como personas. La frase entera solo existe cuando han subido todos. Entonces el golpe cae otra vez, igual
que siempre, y se descubre que aquel do terrible era la tónica. Después se van, y el do sigue.

Partitura original. No cita ni imita canto, mantra ni pieza alguna. El golpe, el zumbido, las nueve voces, el silbido, las palmas, los
toques y el viento son síntesis propia; cuerdas, metales, piano y armónica suenan con MuseScore_General (MIT).
"""
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import sonido as S
from guion import GOLPE, LATIDO

SR, F32 = S.SR, S.F32
NOTA = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
n_ = lambda s: 12 * (int(s[-1]) + 1) + NOTA[s[0]] + s.count('#') - s.count('b')
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
FRASE = ('G3', 'C4', 'E4', 'D4', 'E4', 'F4', 'E4', 'D4', 'C4')
GRUPOS = ((0, 2), (2, 5), (5, 9))                              # qué notas canta cada día


def curva_(p):
    """las curvas están escritas sobre un golpe de 7,5 s: se ajustan al reloj de guion.py"""
    return [(q[0] * GOLPE / 7.5, *q[1:]) for q in p]


def rampa(t, *p):
    return np.interp(t, [q[0] for q in p], [q[1] for q in p])


# ------------------------------------------------------------------ el gran tiempo
def golpe(ts, dur):
    """la montaña: parche, hierro y piedra, y una cola que dura casi hasta el golpe siguiente. ts: (t, fuerza)"""
    r = np.random.default_rng(8485)
    y = np.zeros((int(dur * SR), 2), F32)
    par = np.sort(np.exp(r.uniform(np.log(88), np.log(3400), 90)))
    fas, gan, lad = r.uniform(0, 6.28, 90), r.uniform(.4, 1, 90) * (par / 88) ** -0.62, r.uniform(.25, .75, 90)
    for t0, v in ts:
        i = int(t0 * SR)
        n = min(int(8.5 * SR), len(y) - i)
        if n <= 0:
            continue
        t = np.arange(n) / SR
        f0 = hz(n_('C1'))
        f = f0 * (1 + 0.55 * np.exp(-t / 0.028) + 0.05 * np.exp(-t / 0.4))
        s = 1.00 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 2.3)
        for h, a, d in ((2, .50, 1.5), (3, .20, .9), (4, .13, .6), (1.593, .30, .32), (2.295, .20, .20)):
            s += a * np.sin(2 * np.pi * h * np.cumsum(f) / SR + h) * np.exp(-t / d)
        s *= 1 - np.exp(-t / 0.0025)
        g = r.standard_normal(n)                                 # la piedra que cruje al recibirlo
        g = S.sosfilt(S.butter(2, (120, 1500), 'band', fs=SR, output='sos'), g) * (0.9 * np.exp(-t / 0.030) + 0.10 * np.exp(-t / 0.55) * (r.random(n) < .5))
        # el hierro se abre tarde: primero se nota y luego se oye
        k = np.zeros((n, 2))
        for p, fa, ga, la in zip(par, fas, gan, lad):
            o = ga * np.sin(2 * np.pi * p * t + fa) * (1 - np.exp(-t / (.05 + .5 * (p / 3400) ** .5))) * np.exp(-t / (3.0 * (200 / p) ** .33))
            k += o[:, None] * (np.sqrt(1 - la), np.sqrt(la))
        k = k / np.abs(k).max()
        y[i:i + n] += (v * (0.80 * s[:, None] + 0.55 * g[:, None] + 0.17 * k)).astype(F32)
    return y * 0.5


def zumbido(curva, dur):
    """el do que no cambia: seis arcos que nunca van del todo a la vez. curva: (t, nivel, brillo)"""
    r = np.random.default_rng(27)
    n = int(dur * SR)
    t = np.arange(n) / SR
    niv, bri = rampa(t, *[(a, b) for a, b, _ in curva]), rampa(t, *[(a, c) for a, _, c in curva])
    y = np.zeros((n, 2))
    for m, a in (('C1', 1.0), ('C1', .8), ('C2', .62), ('C2', .5), ('C3', .16), ('C3', .13)):
        f = hz(n_(m)) * 2 ** (r.normal(0, 3.2) / 1200) * (1 + .0011 * np.sin(2 * np.pi * r.uniform(.07, .19) * t + r.uniform(0, 6.28)))
        ph = np.cumsum(f) / SR + r.random()
        la = r.uniform(.25, .75)
        o = np.zeros(n)
        for h in range(1, 25):
            q = h * hz(n_(m))
            if q > 1900:
                break
            o += np.sin(2 * np.pi * h * ph + r.uniform(0, 6.28)) / h ** 1.05 * np.exp(-q / (140 + 620 * bri))
        o *= 1 + .22 * np.sin(2 * np.pi * r.uniform(.11, .31) * t + r.uniform(0, 6.28))
        y += a * o[:, None] * (np.sqrt(1 - la), np.sqrt(la))
    return (0.16 * y * niv[:, None]).astype(F32)


# ------------------------------------------------------------------ la gente
FORM = {'l': (330, 1150, 2650, 3400), 'a': (720, 1180, 2500, 3350), 'o': (470, 860, 2450, 3250), 'e': (520, 1650, 2500, 3400)}
ANCHO, GAN = (85, 105, 170, 240), (1.0, .62, .34, .22)
#         formante, paneo, afinación (cents), retraso (s), vibrato (Hz)
GENTE = [(1.00, -.34, -4, .010, 5.3), (.95, .30, 5, .028, 4.9), (1.04, -.10, 3, .020, 5.6), (.97, -.55, -6, .035, 5.1), (1.07, .55, 6, .004, 5.8),
         (.93, .12, -5, .030, 4.7), (1.02, -.72, 4, .016, 5.4), (.99, .72, -3, .040, 5.0), (1.05, .42, 7, .012, 5.7)]


def voz(quien, notas, dur):
    """una persona que canta. notas: (t, dur, nota, fuerza, vocal). Cada sílaba empieza con una l y la voz llega a la nota desde abajo"""
    kf, pan, ce, ret, vib = GENTE[quien]
    r = np.random.default_rng(100 + quien)
    n = int(dur * SR)
    y = np.zeros(n)
    for t0, d, m, v, vo in notas:
        t0 = t0 + ret + r.normal(0, .008)
        i, k = int(t0 * SR), int((d + .16) * SR)
        k = min(k, n - i)
        t = np.arange(k) / SR
        f = hz(n_(m)) * 2 ** ((ce + r.normal(0, 3) - 55 * np.exp(-t / .045) + 16 * np.sin(2 * np.pi * vib * t + r.uniform(0, 6.28)) * np.clip((t - .28) / .5, 0, 1)
                               + 5 * np.interp(t, np.arange(0, d + 1, .12), r.standard_normal(len(np.arange(0, d + 1, .12))))) / 1200)
        ph = np.cumsum(f) / SR
        w = np.clip((t - .022) / .060, 0, 1) ** 1.2
        F_ = [kf * (a + (b - a) * w) for a, b in zip(FORM['l'], FORM[vo])]
        amp = np.clip(t / .035, 0, 1) * (.42 + .58 * np.clip((t - .03) / .07, 0, 1)) * (1 - .30 * np.clip((t - .12) / max(d, .3), 0, 1)) * np.clip((d + .10 - t) / .13, 0, 1) ** 1.5
        o = np.zeros(k)
        for h in range(1, 46):
            q = h * f
            if h * hz(n_(m)) > 5200:
                break
            g = sum(a / np.sqrt(1 + ((q - F0) / (b * (1 + .10 * j))) ** 2) for j, (F0, b, a) in enumerate(zip(F_, ANCHO, GAN)))
            o += g * np.sin(2 * np.pi * h * ph + .4 * h) / h ** (1.05 - .25 * v) * (1 + (.55 if h == 1 else 0))
        ai = S.sosfilt(S.butter(2, (900, 5200), 'band', fs=SR, output='sos'), r.standard_normal(k)) * .055
        y[i:i + k] += v * amp * (o + ai)
    p = (pan * .8 + 1) * np.pi / 4
    return (.11 * y[:, None] * (np.cos(p) * 1.41, np.sin(p) * 1.41)).astype(F32)


def silbido(notas, dur):
    """alguien silba: casi un seno, con aire alrededor"""
    r = np.random.default_rng(55)
    y = np.zeros(int(dur * SR))
    for t0, d, m, v in notas:
        i = int(t0 * SR)
        k = min(int((d + .1) * SR), len(y) - i)
        t = np.arange(k) / SR
        f = hz(n_(m)) * 2 ** ((-90 * np.exp(-t / .030) + 22 * np.sin(2 * np.pi * 5.6 * t) * np.clip((t - .16) / .3, 0, 1)) / 1200)
        ph = np.cumsum(f) / SR
        a = np.clip(t / .045, 0, 1) * np.clip((d + .06 - t) / .10, 0, 1) * (1 - .25 * t / (d + .1))
        w0 = hz(n_(m))
        ai = S.sosfilt(S.butter(2, (w0 * .88, w0 * 1.14), 'band', fs=SR, output='sos'), r.standard_normal(k))
        y[i:i + k] += v * a * (np.sin(2 * np.pi * ph) + .05 * np.sin(4 * np.pi * ph) + .30 * ai)
    return (.10 * y[:, None] * (.78, 1.0)).astype(F32)


def palmas(ts, dur):
    """ts: (t, cuántos, fuerza). Cada cual da la suya, con sus manos y a su tiempo"""
    r = np.random.default_rng(1955)
    y = np.zeros((int(dur * SR), 2), F32)
    ma = [(r.uniform(850, 1500), r.uniform(2100, 3300), r.uniform(.010, .020), r.uniform(-.8, .8), r.normal(0, .010)) for _ in range(9)]
    m = int(.20 * SR)
    t = np.arange(m) / SR
    for t0, cu, v in ts:
        for q in range(cu):
            f0, f1, de, pan, re = ma[q]
            i = int((t0 + re + r.normal(0, .007)) * SR)
            if i < 0 or i + m > len(y):
                continue
            x = S.sosfilt(S.butter(2, (f0 * .72, f1), 'band', fs=SR, output='sos'), r.standard_normal(m)) * (np.exp(-t / de) + .10 * np.exp(-t / .055))
            x += .35 * np.sin(2 * np.pi * f0 * .62 * t) * np.exp(-t / .012)
            p = (pan + 1) * np.pi / 4
            y[i:i + m] += (.16 * v * r.uniform(.75, 1.1) * x[:, None] * (np.cos(p), np.sin(p))).astype(F32)
    return y


def toques(ts, dur):
    """el latido pequeño: los nudillos en una caja de madera. ts: (t, grave 0..1, fuerza)"""
    r = np.random.default_rng(72)
    y = np.zeros((int(dur * SR), 2), F32)
    m = int(.35 * SR)
    t = np.arange(m) / SR
    for t0, g, v in ts:
        i = int((t0 + r.normal(0, .006)) * SR)
        if i < 0 or i + m > len(y):
            continue
        f = 310 - 150 * g
        x = np.sin(2 * np.pi * f * (1 + .10 * np.exp(-t / .008)) * t) * np.exp(-t / (.035 + .06 * g)) + .5 * np.sin(2 * np.pi * f * 2.31 * t) * np.exp(-t / .022)
        x += .55 * S.sosfilt(S.butter(2, (900, 3600), 'band', fs=SR, output='sos'), r.standard_normal(m)) * np.exp(-t / .005)
        y[i:i + m] += (.20 * v * x[:, None] * (1.0, .82)).astype(F32)
    return y


# ------------------------------------------------------------------ la partitura, en ciclos de nueve
ACORDE = [('C3', 'G3'), ('C3', 'G3'), ('G3', 'C4'), ('G3', 'B3'), ('G3', 'C4'), ('A3', 'C4'), ('G3', 'C4'), ('F3', 'B3'), ('E3', 'G3')]     # lo que cantan los demás bajo cada nota
VOCAL = 'aoaoaaoao'


def partitura(DUR):
    """el fragmento: ciclo 0 = 1954; 1, 2 y 3 = los tres días; 4 = los nueve; 5 = después"""
    G = lambda c, l=0.0: c * GOLPE + l * LATIDO                      # compás c, latido l
    V = {q: [] for q in range(9)}
    P = {k: [] for k in ('contrabajo', 'chelos', 'violas', 'violines', 'metal', 'trompa', 'piano', 'pizz', 'armonica', 'coro', 'arpegio')}
    X = {k: [] for k in P}
    si, pa, to = [], [], []
    gol = [(0, 1.0), (G(1), .92), (G(2), .90), (G(3), .92), (G(4), 1.0), (G(5), 1.0)]
    for t, v in gol:
        P['piano'] += [(t, 6.5, n_('C1'), 104 * v), (t, 6.5, n_('C2'), 74 * v)]
    # el do, de punta a punta, en los arcos graves
    for c in range(6):
        P['contrabajo'] += [(G(c), GOLPE + .25, n_('C2'), 78)]
        P['chelos'] += [(G(c) + .02, GOLPE + .2, n_('C2'), 62)]
    X['contrabajo'] = [(0, .9), (6.8, .75), (8, .5), (30, .72), (37.2, .85), (38, .60), (DUR, .35)]
    X['chelos'] = [(0, .85), (6.6, .7), (8.2, .35), (22, .5), (30, .75), (37.4, .8), (38, .45), (DUR, .2)]
    # ---- 1954: el mismo do, con un re bemol y un sol bemol pegados. Crece hacia un golpe que no llega a parte alguna
    P['metal'] += [(G(0, .5), 6.1, n_(m), v) for m, v in (('C#2', 92), ('F#2', 88), ('C3', 80), ('F#3', 74), ('C#4', 70))]
    X['metal'] = [(0, .16), (1.2, .22), (4.6, .72), (6.3, 1.0), (6.62, .0), (DUR, 0)]
    P['violines'] += [(G(0, 1), 5.7, n_('C#6'), 62), (G(0, 2), 4.9, n_('C6'), 58), (G(0, 4), 3.2, n_('F#5'), 60)]
    P['violas'] += [(G(0, 1) + .11 * k, .10, n_('F#3' if k % 2 else 'C#4'), 40 + 1.1 * k) for k in range(48)]
    # los nudillos: nueve latidos que no llegan a nueve
    to += [(G(0, l) + d, .1, v) for l, d, v in ((0, .06, .55), (1, 0, .5), (2, .02, .52), (3, .05, .46), (4, .12, .42), (5.45, 0, .34), (7.1, 0, .20))]
    # ---- 15, 16 y 17 de mayo
    def canta(c, l0, l1, quienes, fz, ultimo=1.0, acomp=True):
        for l in range(l0, l1):
            d = LATIDO * (.96 if l < l1 - 1 else ultimo)
            nt = (FRASE[l], *reversed(ACORDE[l]))                    # la melodía, y debajo lo demás
            for k, q in enumerate(quienes):
                m = nt[0] if k == 0 or not acomp else nt[k % 3] if len(quienes) < 9 else nt[(0, 0, 0, 1, 1, 2, 2, 0, 1)[k]]
                V[q].append((G(c, l), d, m, fz * (1.0 if k == 0 or m == nt[0] else .46), VOCAL[l]))
    canta(1, 0, 2, (0, 1), .95, 4.6)
    canta(2, 0, 2, (0, 1), .85, 1.9)
    canta(2, 2, 5, (2, 3, 4), .95, 3.4)
    canta(3, 0, 2, (0, 1), .88, 1.3)
    canta(3, 2, 5, (2, 3, 4), .95, 1.3)
    canta(3, 5, 9, (5, 6, 7, 8), 1.0, 1.0)
    canta(4, 0, 9, tuple(range(9)), .80, .80)
    # el latido pequeño vuelve, y poco a poco baila: 2 + 3 + 4
    for c, v in ((1, .30), (2, .36), (3, .42), (4, .46)):
        for l in range(9):
            ac = l in (0, 2, 5)
            to.append((G(c, l), 1.0 if ac else .25, v * (1.25 if ac else .8)))
            if c >= 3 or (c == 2 and l >= 5):
                to.append((G(c, l + .5), .15, v * .55))
                if c == 4 and l in (1, 4, 7, 8):
                    to.append((G(c, l + .75), .1, v * .40))
    pa += [(G(2, l), 3, .42) for l in (6, 8)]
    pa += [(G(3, l), 3 if l < 5 else 5, .55) for l in (1, 3, 4, 6, 7, 8)]
    pa += [(G(4, l), 9, .72 if l not in (1, 4, 8) else .85) for l in (1, 3, 4, 6, 7)] + [(G(4, 8), 9, .8), (G(4, 8.5), 9, .62)]
    # la cuerda pellizcada empieza cuando llega la tercera mayor
    def pizca(c, l0, v):
        for l in range(l0, 9):
            ba, ch = ('C3',), (FRASE[l], *ACORDE[l])
            if l in (0, 2, 5):
                P['pizz'] += [(G(c, l), .5, n_(m), v + 10) for m in ('C2', 'C3')]
            else:
                P['pizz'] += [(G(c, l), .4, n_(m), v) for m in ch]
            P['pizz'] += [(G(c, l + .5), .35, n_(m) + 12, v - 14) for m in ch[1:]]
    pizca(2, 3, 50), pizca(3, 0, 60), pizca(4, 0, 74)
    # la armónica: el instrumento que cabe en un bolsillo
    for c, l0, v in ((3, 5, 60), (4, 0, 74)):
        for a, b, ch in ((0, 2, ('C4', 'G4')), (2, 5, ('C4', 'E4', 'G4')), (5, 6, ('C4', 'F4', 'A4')), (6, 7, ('C4', 'E4', 'G4')), (7, 8, ('B3', 'D4', 'G4')), (8, 9, ('C4', 'E4', 'G4'))):
            if a >= l0:
                P['armonica'] += [(G(c, a), (b - a) * LATIDO * .93, n_(m), v) for m in ch]
    # el calor: cuerdas y trompa, desde el 16
    P['violas'] += [(G(2, 2), 5.3, n_('E3'), 46), (G(2, 2), 5.3, n_('G3'), 46)]
    for a, b, ch in ((0, 2, ('C3', 'G3')), (2, 5, ('G3', 'C4', 'E4')), (5, 6, ('A3', 'C4', 'F4')), (6, 7, ('G3', 'C4', 'E4')), (7, 8, ('G3', 'B3', 'D4')), (8, 9, ('G3', 'C4', 'E4'))):
        for c, v in ((3, 52), (4, 74)):
            P['violas'] += [(G(c, a), (b - a) * LATIDO * 1.02, n_(m), v) for m in ch]
        P['violines'] += [(G(4, a), (b - a) * LATIDO * 1.02, n_(m) + 12, 78) for m in ch[1:]]
        P['coro'] += [(G(4, a), (b - a) * LATIDO * .98, n_(m), 64) for m in ch]
    X['violas'] = [(0, .35), (5.6, .95), (6.6, .5), (16, .20), (20, .55), (22.5, .55), (29.6, .85), (30, .95), (36.9, 1.0), (37.35, .5), (DUR, .5)]
    X['violines'] = [(0, .10), (5.8, .85), (6.5, .3), (29.9, .55), (31.5, .9), (36.9, 1.0), (DUR, .6)]
    for l, m in enumerate(FRASE):
        P['trompa'] += [(G(4, l), LATIDO * (.97 if l < 8 else .80), n_(m), 84 if l else 78)]
    # encima, alguien silba la misma melodía a su aire
    sil = [(0, 1, 'G5'), (1, 1, 'C6'), (2, .5, 'E6'), (2.5, .5, 'F6'), (3, 1, 'D6'), (4, 1, 'E6'), (5, .5, 'F6'), (5.5, .5, 'G6'), (6, 1, 'E6'), (7, .5, 'D6'), (7.5, .5, 'E6'), (8, .8, 'C6')]
    si += [(G(4, l), d * LATIDO * .92, m, .80) for l, d, m in sil]
    # ---- después: el golpe, el do, y muy lejos las dos primeras notas
    si += [(G(5, 4) + .10, LATIDO * 1.2, 'G5', .24), (G(5, 5.3) + .10, LATIDO * 1.9, 'C6', .20)]
    return gol, P, {k: curva_(v) for k, v in X.items()}, V, si, pa, to


#          programa, sonoridad (LUFS) en su ciclo de referencia, paneo, ancho, paso alto, sala
MUESTRAS = dict(contrabajo=(43, -29, 0, .10, .8, 30, .35), chelos=(42, -30, 0, .22, .8, 45, .5), violas=(48, -27.5, 4, .05, 1.1, 120, .9), violines=(49, -25.5, 4, -.15, 1.2, 220, 1.0), metal=(61, -21, 0, .05, 1.0, 45, .9),
                trompa=(60, -21, 4, -.20, .9, 90, 1.0), piano=(0, -27, 0, 0, .8, 25, .5), pizz=(45, -24, 4, .08, 1.1, 60, .6), armonica=(22, -28.5, 4, .28, .8, 220, .6), coro=(52, -29, 4, 0, 1.3, 130, 1.0))
#          lo mismo para lo sintetizado: sonoridad, ciclo, paneo, ancho, paso alto, sala
PROPIAS = dict(golpe=(-21, 0, 0, 1, 24, .55), zumbido=(-26, 0, 0, 1, 24, .25), silbido=(-24.5, 4, .18, 1, 400, 1.3), palmas=(-26.5, 4, 0, 1, 250, .55), toques=(-29, 4, -.12, 1, 90, .5), viento=(-29, 0, 0, 1.2, 140, .4),
               voces=(-17.5, 4, 0, 1, 95, .62))


def mezcla(log=print):
    DUR = 5 * GOLPE + 7.4
    gol, P, X, V, si, pa, to = partitura(DUR)
    n = int(DUR * SR)
    t = np.arange(n) / SR
    with ThreadPoolExecutor(4) as ex:
        fs = {k: ex.submit(S.toca, sorted(P[k]), MUESTRAS[k][0], DUR, sorted(X[k]) or None) for k in MUESTRAS if P[k]}
        fs['golpe'] = ex.submit(golpe, gol, DUR)
        fs['zumbido'] = ex.submit(zumbido, curva_([(0, .9, .55), (3, .8, .5), (6.9, 1.25, 1.0), (7.5, .8, .5), (9, .55, .25), (22, .60, .25), (30, .75, .40), (37, .80, .45), (37.5, 1.0, .6), (40, .85, .4), (50, .55, .2)]), DUR)
        for q in V:
            fs[f'voz{q}'] = ex.submit(voz, q, V[q], DUR)
        fs['silbido'], fs['palmas'], fs['toques'] = ex.submit(silbido, si, DUR), ex.submit(palmas, pa, DUR), ex.submit(toques, to, DUR)
        fs['viento'] = ex.submit(S.viento, curva_([(0, .55), (3, .8), (6.4, 1.0), (7.6, .35), (12, .22), (16, .12), (29, .08), (37, .06), (38.5, .30), (42, .42), (50, .30)]), DUR)
        q = {k: f.result()[:n] for k, f in fs.items()}
    q = {**{k: v for k, v in q.items() if not k.startswith('voz')}, 'voces': sum(v for k, v in q.items() if k.startswith('voz'))}
    # sin oídos, a medida: cada pista se lleva a su sonoridad en el ciclo donde manda, y de ahí no se mueve
    seco, env, pistas = np.zeros((n, 2), F32), np.zeros((n, 2), F32), {}
    for k, x in q.items():
        lu, c, pan, w, hp, s = MUESTRAS[k][1:] if k in MUESTRAS else PROPIAS[k]
        y = S.ancho(S.filtro(x, 'high', hp), pan, w)
        y = y * 10 ** ((lu - S.sonoridad(y[int(c * GOLPE * SR):int((c + 1) * GOLPE * SR)])[0]) / 20)
        pistas[k] = y
        seco += y
        env += y * s
    y = seco + .30 * S.reverbera(S.filtro(env, 'high', 150), 3.6, .80, .030, 8485)
    y = S.filtro(y, 'high', 24)
    y *= (np.clip(t / .004, 0, 1) * np.cos(np.pi / 2 * np.clip((t - (DUR - 3.2)) / 3.15, 0, 1)) ** 1.6)[:, None]
    for _ in range(2):
        y = y * 10 ** ((-16.0 - S.sonoridad(y)[0]) / 20)
    y, red = S.limita(y)
    l, L = S.sonoridad(y)
    log(f'mezcla: {l:.1f} LUFS · pico real {20 * np.log10(S.pico_real(y)):.1f} dBTP · el limitador quita como mucho {-20 * np.log10(red):.1f} dB · {len(y) / SR:.1f} s')
    for c in range(6):
        i, j = int(c * GOLPE * SR), min(n, int((c + 1) * GOLPE * SR))
        niv = {k: S.sonoridad(v[i:j] + 1e-6 * np.random.default_rng(0).standard_normal(v[i:j].shape))[0] for k, v in pistas.items()}
        log(f'  ciclo {c}  {10 * np.log10((10 ** (L[int(c * GOLPE * 10):int((c + 1) * GOLPE * 10)] / 10)).mean()):6.1f} LUFS  ' + ' '.join(f'{k}{v:4.0f}' for k, v in sorted(niv.items(), key=lambda z: -z[1]) if v > -48))
    return y, pistas


if __name__ == '__main__':
    import soundfile as sf
    y, _ = mezcla()
    sf.write(sys.argv[2], y, SR, subtype='PCM_24')
