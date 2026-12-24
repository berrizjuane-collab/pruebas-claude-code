"""musica.py — «Un solo trazo». Dos relojes y una sola nota.

    python3 musica.py ../salida/musica.wav

El reloj grande da un golpe cada 6,9 segundos, siempre exacto: trece golpes. El pequeño late nueve veces en ese hueco, a 78 por minuto,
y se adelanta y se atrasa como cualquiera. Nueve es dos más tres más cuatro: los que subieron cada día.

Debajo de todo hay un do grave que no cambia ni una sola vez. Lo que cambia es quién canta encima. Al principio lleva pegados un re bemol
y un sol bemol, y es la misma nota la que da miedo. En 1955 la melodía se construye por días:

    15 de mayo   dos voces      sol do                        una quinta abierta: ni alegre ni triste, todavía
    16 de mayo   tres voces     mi re mi                     la tercera mayor llega con la tercera cuerda
    17 de mayo   cuatro voces   fa mi re do                  y la frase cierra
    los nueve    todos          sol do · mi re mi · fa mi re do

Cada grupo canta tantas notas como personas. La frase entera solo existe cuando han subido todos. Después se queda en trozos, uno por
rendija: 1961, un violonchelo solo que dice sol do y tuerce la tercera a menor; 1981, alguien que silba sin acompañamiento, subiendo; 1990,
fa mi re do en una voz de mujer; 1997, dos toques de nudillos, y nada; 2009, sol do otra vez, dos voces roncas contra el viento.

Al alejarse la cámara entran, uno detrás de otro, los armónicos de aquel do: sol, do, mi, sol, si bemol, do, re, mi. La melodía estaba
dentro de la nota desde el primer golpe. Cae el último, y alguien silba sol do · mi re mi. Los cuatro que faltan son los del siguiente.

Partitura original. No cita ni imita canto, mantra ni pieza alguna. El golpe, el zumbido, las voces, el silbido, las palmas, los toques, las
cerdas, el oro, la caída y el viento son síntesis propia; cuerdas, metales, piano y armónica suenan con MuseScore_General (MIT).
"""
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import sonido as S
from guion import FIN, GOLPE, LATIDO, PINCEL

SR, F32 = S.SR, S.F32
NOTA = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
n_ = lambda s: 12 * (int(s[-1]) + 1) + NOTA[s[0]] + s.count('#') - s.count('b')
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
FRASE = ('G3', 'C4', 'E4', 'D4', 'E4', 'F4', 'E4', 'D4', 'C4')
GRUPOS = ((0, 2), (2, 5), (5, 9))                              # qué notas canta cada día


def curva_(p):
    """las curvas se escriben en golpes: 3.5 es la mitad del cuarto"""
    return [(q[0] * GOLPE, *q[1:]) for q in p]


def de55(p):
    """las del fragmento de la propuesta (de 1954 a los nueve) se escribieron en golpes de 7,5 s y empezando en 0"""
    return [(q[0] / 7.5 + 3, *q[1:]) for q in p]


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
         (.93, .12, -5, .030, 4.7), (1.02, -.72, 4, .016, 5.4), (.99, .72, -3, .040, 5.0), (1.05, .42, 7, .012, 5.7), (1.17, .06, 2, .015, 5.6)]        # la décima es una mujer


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


# ------------------------------------------------------------------ lo que se ve, también se oye
def cerdas(ts, dur, lluvia=None):
    """el pincel sobre el lienzo: el roce ancho y, dentro, cada cerda que salta. ts: PINCEL. lluvia: (desde, hasta), miles de trazos que se acumulan"""
    r = np.random.default_rng(31)
    y = np.zeros((int(dur * SR), 2), F32)

    def roce(t0, d, v, p0, p1, tono):
        i, m = int(t0 * SR), int((d + .12) * SR)
        m = min(m, len(y) - i)
        if m < 400:
            return
        t = np.arange(m) / SR
        vel = np.interp(t / d, (0, .10, .38, .8, 1.0, 1.0 + .1 / d), (0, .55, 1, .75, .18, 0)) ** 1.3                 # lo que corre la mano
        x = r.standard_normal(m)
        gr = S.sosfilt(S.butter(2, (90 * tono, 520 * tono), 'band', fs=SR, output='sos'), x)
        ag = S.sosfilt(S.butter(2, (1500 * tono, 6200 * min(tono, 1.6)), 'band', fs=SR, output='sos'), x)
        sal = (r.random(m) < 520 / SR) * r.exponential(1.0, m)                                                         # las cerdas
        sal = S.sosfilt(S.butter(2, (900, 4200), 'band', fs=SR, output='sos'), sal) * 9
        te = 1 + .5 * np.interp(t, np.arange(0, d + 1, .035), r.standard_normal(len(np.arange(0, d + 1, .035))))      # el grano del lienzo
        o = v * (vel * (1.25 * gr + .55 * vel * ag * te + .45 * sal))
        p = (np.interp(t / d, (0, 1), (p0, p1)) + 1) * np.pi / 4
        y[i:i + m] += (.42 * o[:, None] * np.stack([np.cos(p), np.sin(p)], 1)).astype(F32)
    for a, b, v, p0, p1 in ts:
        roce(a, b - a, v, p0, p1, 1.35 - .5 * v)
    if lluvia:
        a, b = lluvia
        x = r.random(420) ** .42
        for k in np.sort(x):
            pa = r.uniform(-1, 1)
            roce(a + (b - a) * k * .985, r.uniform(.10, .34) * (1.3 - .7 * k), .12 + .36 * k * r.random(), pa, pa + r.uniform(-.3, .3), r.uniform(.8, 2.4))
    return y


def oro(ts, dur):
    """un brillo entre las cerdas: metal pequeño, sin altura clara. ts: (t, fuerza)"""
    r = np.random.default_rng(9)
    y = np.zeros((int(dur * SR), 2), F32)
    for t0, v in ts:
        i, m = int(t0 * SR), int(3.2 * SR)
        m = min(m, len(y) - i)
        t = np.arange(m) / SR
        for _ in range(26):
            f = np.exp(r.uniform(np.log(1900), np.log(7800)))
            p = r.uniform(.2, .8)
            o = np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * np.exp(-t / r.uniform(.12, 1.1)) * np.clip((t - r.uniform(0, .05)) / .006, 0, 1) * (f / 1900) ** -.8
            y[i:i + m] += (.03 * v * o[:, None] * (np.sqrt(1 - p), np.sqrt(p))).astype(F32)
    return y


def caida(ts, dur):
    """la escalera que baja y nunca llega: doce voces a una octava, cada una más grave que hace un momento. ts: (desde, hasta, octavas, fuerza)"""
    y = np.zeros((int(dur * SR), 2), F32)
    for a, b, oc, v in ts:
        i, m = int(a * SR), int((b - a) * SR)
        t = np.arange(m) / m
        o = np.zeros((m, 2))
        for k in range(9):
            e = (k - oc * t ** 1.5) % 9                                              # octava en la que va
            f = 27.5 * 2 ** e
            g = np.exp(-((e - 2.7) / 1.25) ** 2)
            ph = 2 * np.pi * np.cumsum(f) / SR
            for ce, p in ((0, .3), (9, .7)):
                x = np.sin(ph * 2 ** (ce / 1200) + k) + .33 * np.sin(2 * ph * 2 ** (ce / 1200))
                o += (g * x)[:, None] * (np.sqrt(1 - p), np.sqrt(p))
        env = np.clip(t / .25, 0, 1) ** 1.5 * np.clip((1 - t) / .03, 0, 1)
        y[i:i + m] += (.10 * v * o * env[:, None]).astype(F32)
    return y


# ------------------------------------------------------------------ la partitura, en ciclos de nueve
ACORDE = [('C3', 'G3'), ('C3', 'G3'), ('G3', 'C4'), ('G3', 'B3'), ('G3', 'C4'), ('A3', 'C4'), ('G3', 'C4'), ('F3', 'B3'), ('E3', 'G3')]     # lo que cantan los demás bajo cada nota
VOCAL = 'aoaoaaoao'


def partitura(DUR):
    """los trece golpes. Los días de 1955 van del 4 al 7"""
    G = lambda c, l=0.0: c * GOLPE + l * LATIDO                      # golpe c, latido l
    V = {q: [] for q in range(10)}
    P = {k: [] for k in ('contrabajo', 'chelos', 'solo', 'violas', 'violines', 'metal', 'trompa', 'piano', 'pizz', 'armonica', 'coro')}
    X = {k: [] for k in P}
    si, pa, to, br = [], [], [], []
    gol = [(G(c), v) for c, v in enumerate((1.05, .90, .62, .95, .92, .90, .92, 1.0, 1.0, .80, .86, .95, 1.25))]
    for t, v in gol:
        P['piano'] += [(t, 6.5, n_('C1'), min(126, 104 * v)), (t, 6.5, n_('C2'), 74 * v)]
    # el do, de punta a punta, en los arcos graves
    for c in range(13):
        P['contrabajo'] += [(G(c), GOLPE - .03, n_('C2'), 78)]                    # si la nota vieja se suelta después de empezar la nueva, se la lleva
        P['chelos'] += [(G(c) + .02, GOLPE - .03, n_('C2'), 62)]
    # ---- 0: el pincel sube hasta la cima y cae por el otro lado
    P['metal'] += [(G(0) + .04, 2.5, n_(m), v) for m, v in (('C2', 104), ('G2', 96), ('C3', 92), ('G3', 84), ('C#4', 70))]
    P['violines'] += [(G(0, 2.6), 4.6, n_('C6'), 50), (G(0, 4.0), 3.5, n_('G5'), 46)]
    P['metal'] += [(G(0, 6.6), 1.85, n_(m), v) for m, v in (('C2', 96), ('C#3', 92), ('F#3', 88))]
    # ---- 1: el gran negro, a medio ver. Cada rendija es un golpe de metal
    for k, (l, v) in enumerate(((.55, 74), (2.0, 82), (3.5, 88), (5.0, 94), (6.5, 104))):
        P['metal'] += [(G(1, l), .42 + .12 * k, n_(m), v - 6 * j) for j, m in enumerate((('C2', 'C#3', 'F#3'), ('C2', 'C#3', 'G3'), ('C2', 'F#2', 'C3', 'C#4'), ('C2', 'C#3', 'F#3', 'C4'), ('C2', 'F#2', 'C#3', 'G3', 'C#4'))[k])]
        br += [(G(1, l) + .03, .7 + .1 * k)]
    P['violas'] += [(G(1, 3.5) + .096 * k, .085, n_('C4' if k % 2 else 'C#4'), 30 + 1.0 * k) for k in range(42)]
    to += [(G(1, 5 + k), .8, .20 + .05 * k) for k in range(4)]         # «y también es el tiempo»: se oye el latido por primera vez
    # ---- 2: el valle escondido. El mismo do, y encima la luz
    P['violas'] += [(G(2, .6), 3.0, n_(m), 50) for m in ('G3', 'C4', 'E4')] + [(G(2, 4.4), 1.65, n_(m), 54) for m in ('A3', 'C4', 'F4')] + [(G(2, 6.5), 1.85, n_(m), 50) for m in ('G3', 'C4', 'E4')]
    P['violines'] += [(G(2, 1.6), 2.2, n_('G5'), 48), (G(2, 4.4), 1.65, n_('A5'), 52), (G(2, 6.5), 1.8, n_('G5'), 48)]
    P['trompa'] += [(G(2, 6.5), LATIDO * .97, n_('G3'), 58), (G(2, 7.5), LATIDO * 1.4, n_('C4'), 62)]
    P['pizz'] += [(G(2, l), .5, n_(m), v) for l, m, v in ((1, 'C3', 46), (1.5, 'G3', 40), (2, 'E4', 42), (3, 'C3', 44), (3.5, 'G3', 38), (4.4, 'F3', 46), (4.9, 'C4', 40), (5.4, 'A4', 44), (6.5, 'C3', 46), (7, 'G3', 40), (7.5, 'E4', 42))]
    si += [(G(2, 2.0), LATIDO * .95, 'G5', .34), (G(2, 3.0) + .03, LATIDO * 1.3, 'C6', .32)]
    to += [(G(2, l), .3, .16) for l in range(9)]
    X['contrabajo'] = curva_([(0, 1.0), (1, .8), (2, .30), (2.9, .42)]) + curva_(de55([(0, .9), (6.8, .75), (8, .5), (30, .72), (37.2, .85), (38, .60)])) + curva_([(8.5, .42), (9.6, .25), (10.3, .6), (10.95, .8), (11.2, .55), (11.97, 1.0), (12, .9), (12.8, .3)])
    X['chelos'] = curva_([(0, .9), (1, .8), (2, .32), (2.9, .4)]) + curva_(de55([(0, .85), (6.6, .7), (8.2, .35), (22, .5), (30, .75), (37.4, .8), (38, .45)])) + curva_([(8.6, .22), (9.6, .16), (10.3, .55), (10.95, .8), (11.2, .5), (11.97, 1.0), (12, .75), (12.8, .2)])
    X['metal'] = curva_([(0, .75), (.03, .8), (.15, 1.0), (.36, .0), (.72, .0), (.74, .22), (.985, 1.0), (.999, .0), (1.05, 1.0), (1.9, 1.0), (1.95, .0), (2.98, .0)])
    F = lambda c, l=0.0: G(c + 3, l)
    # ---- 1954: el mismo do, con un re bemol y un sol bemol pegados. Crece hacia un golpe que no llega a parte alguna
    P['metal'] += [(F(0, .5), 6.1, n_(m), v) for m, v in (('C#2', 92), ('F#2', 88), ('C3', 80), ('F#3', 74), ('C#4', 70))]
    X['metal'] += curva_(de55([(0, .16), (1.2, .22), (4.6, .72), (6.3, 1.0), (6.62, .0)])) + curva_([(10.32, .0), (10.36, .15), (10.93, .95), (10.98, .0), (11.05, .22), (11.5, .5), (11.985, 1.0), (12.0, .0), (13, .0)])
    P['violines'] += [(F(0, 1), 5.7, n_('C#6'), 62), (F(0, 2), 4.9, n_('C6'), 58), (F(0, 4), 3.2, n_('F#5'), 60)]
    P['violas'] += [(F(0, 1) + .11 * k, .10, n_('F#3' if k % 2 else 'C#4'), 40 + 1.1 * k) for k in range(48)]
    # los nudillos: nueve latidos que no llegan a nueve
    to += [(F(0, l) + d, .1, v) for l, d, v in ((0, .06, .55), (1, 0, .5), (2, .02, .52), (3, .05, .46), (4, .12, .42), (5.45, 0, .34), (7.1, 0, .20))]
    # ---- 15, 16 y 17 de mayo
    def canta(c, l0, l1, quienes, fz, ultimo=1.0, acomp=True):
        for l in range(l0, l1):
            d = LATIDO * (.96 if l < l1 - 1 else ultimo)
            nt = (FRASE[l], *reversed(ACORDE[l]))                    # la melodía, y debajo lo demás
            for k, q in enumerate(quienes):
                m = nt[0] if k == 0 or not acomp else nt[k % 3] if len(quienes) < 9 else nt[(0, 0, 0, 1, 1, 2, 2, 0, 1)[k]]
                V[q].append((F(c, l), d, m, fz * (1.0 if k == 0 or m == nt[0] else .46), VOCAL[l]))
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
            to.append((F(c, l), 1.0 if ac else .25, v * (1.25 if ac else .8)))
            if c >= 3 or (c == 2 and l >= 5):
                to.append((F(c, l + .5), .15, v * .55))
                if c == 4 and l in (1, 4, 7, 8):
                    to.append((F(c, l + .75), .1, v * .40))
    pa += [(F(2, l), 3, .42) for l in (6, 8)]
    pa += [(F(3, l), 3 if l < 5 else 5, .55) for l in (1, 3, 4, 6, 7, 8)]
    pa += [(F(4, l), 9, .72 if l not in (1, 4, 8) else .85) for l in (1, 3, 4, 6, 7)] + [(F(4, 8), 9, .8), (F(4, 8.5), 9, .62)]
    # la cuerda pellizcada empieza cuando llega la tercera mayor
    def pizca(c, l0, v):
        for l in range(l0, 9):
            ba, ch = ('C3',), (FRASE[l], *ACORDE[l])
            if l in (0, 2, 5):
                P['pizz'] += [(F(c, l), .5, n_(m), v + 10) for m in ('C2', 'C3')]
            else:
                P['pizz'] += [(F(c, l), .4, n_(m), v) for m in ch]
            P['pizz'] += [(F(c, l + .5), .35, n_(m) + 12, v - 14) for m in ch[1:]]
    pizca(2, 3, 50), pizca(3, 0, 60), pizca(4, 0, 74)
    # la armónica: el instrumento que cabe en un bolsillo
    for c, l0, v in ((3, 5, 60), (4, 0, 74)):
        for a, b, ch in ((0, 2, ('C4', 'G4')), (2, 5, ('C4', 'E4', 'G4')), (5, 6, ('C4', 'F4', 'A4')), (6, 7, ('C4', 'E4', 'G4')), (7, 8, ('B3', 'D4', 'G4')), (8, 9, ('C4', 'E4', 'G4'))):
            if a >= l0:
                P['armonica'] += [(F(c, a), (b - a) * LATIDO * .93, n_(m), v) for m in ch]
    # el calor: cuerdas y trompa, desde el 16
    P['violas'] += [(F(2, 2), 5.3, n_('E3'), 46), (F(2, 2), 5.3, n_('G3'), 46)]
    for a, b, ch in ((0, 2, ('C3', 'G3')), (2, 5, ('G3', 'C4', 'E4')), (5, 6, ('A3', 'C4', 'F4')), (6, 7, ('G3', 'C4', 'E4')), (7, 8, ('G3', 'B3', 'D4')), (8, 9, ('G3', 'C4', 'E4'))):
        for c, v in ((3, 52), (4, 74)):
            P['violas'] += [(F(c, a), (b - a) * LATIDO * 1.02, n_(m), v) for m in ch]
        P['violines'] += [(F(4, a), (b - a) * LATIDO * 1.02, n_(m) + 12, 78) for m in ch[1:]]
        P['coro'] += [(F(4, a), (b - a) * LATIDO * .98, n_(m), 64) for m in ch]
    X['violas'] = curva_(de55([(0, .35), (5.6, .95), (6.6, .5), (16, .20), (20, .55), (22.5, .55), (29.6, .85), (30, .95), (36.9, 1.0), (37.35, .5)]))
    X['violines'] = curva_(de55([(0, .10), (5.8, .85), (6.5, .3), (29.9, .55), (31.5, .9), (36.9, 1.0)]))
    for l, m in enumerate(FRASE):
        P['trompa'] += [(F(4, l), LATIDO * (.97 if l < 8 else .80), n_(m), 84 if l else 78)]
    # encima, alguien silba la misma melodía a su aire
    sil = [(0, 1, 'G5'), (1, 1, 'C6'), (2, .5, 'E6'), (2.5, .5, 'F6'), (3, 1, 'D6'), (4, 1, 'E6'), (5, .5, 'F6'), (5.5, .5, 'G6'), (6, 1, 'E6'), (7, .5, 'D6'), (7.5, .5, 'E6'), (8, .8, 'C6')]
    si += [(F(4, l), d * LATIDO * .92, m, .80) for l, d, m in sil]
    # ---- 8: 1961. El violonchelo dice sol do, y la tercera llega en menor
    P['solo'] += [(G(8, .9), LATIDO * 1.02, n_('G2'), 78), (G(8, 1.9), LATIDO * 1.02, n_('C3'), 82), (G(8, 2.9), LATIDO * .55, n_('D3'), 74), (G(8, 3.4), LATIDO * 1.6, n_('D#3'), 84)]
    X['solo'] = curva_([(0, .5), (8.1, .55), (8.24, .8), (8.36, .7), (8.42, 1.0), (8.55, .35), (13, .4)])
    # 1981. Uno solo, silbando hacia arriba. El golpe cae a mitad de la frase y él sigue
    si += [(G(8, 5.6), LATIDO * .92, 'G5', .52), (G(8, 6.6) + .03, LATIDO * .92, 'C6', .55), (G(8, 7.6) - .02, LATIDO * .60, 'D6', .55), (G(8, 8.25), LATIDO * 1.9, 'E6', .58)]
    # 1990. Fa mi re do, en una voz de mujer, y el sol
    V[9] += [(G(9, 1.6 + k), LATIDO * (.96 if k < 3 else 1.15), m, .62, vo) for k, (m, vo) in enumerate(zip(('F4', 'E4', 'D4', 'C4'), 'aoea'))]
    for a, b, ch in ((1.5, 2.6, ('A3', 'C4', 'F4')), (2.6, 3.6, ('G3', 'C4', 'E4')), (3.6, 4.6, ('G3', 'B3', 'D4')), (4.6, 5.8, ('G3', 'C4', 'E4'))):
        P['violas'] += [(G(9, a), (b - a) * LATIDO, n_(m), 60) for m in ch]
        P['violines'] += [(G(9, a), (b - a) * LATIDO, n_(m) + 12, 56) for m in ch[1:]]
    P['pizz'] += [(G(9, l), .4, n_(m), 50) for l, m in ((1.6, 'F3'), (2.1, 'C4'), (2.6, 'C3'), (3.1, 'G3'), (3.6, 'G2'), (4.1, 'B3'), (4.6, 'C3'), (5.1, 'E4'))]
    # 1997. Dos toques. Nada más
    to += [(G(9, 6.35), .9, .62), (G(9, 6.35) + .43, .6, .50)]
    # 2009. Sol do, dos voces roncas; el viento, el metal de 1954 y un latido que no se deja parar
    for q_, m0, m1 in ((0, 'G3', 'C4'), (1, 'G2', 'C3')):
        V[q_] += [(G(10, 4.6), LATIDO * 1.1, m0, .85, 'a'), (G(10, 5.9), LATIDO * 2.5, m1, .95, 'o')]
    P['metal'] += [(G(10, 3.2), 4.35, n_(m), v) for m, v in (('C2', 92), ('F#2', 84), ('C#3', 80), ('F#3', 74))]
    P['violines'] += [(G(10, 3.4), 4.2, n_('C#6'), 58), (G(10, 4.6), 3.3, n_('C6'), 58)]
    to += [(G(10, 3.4 + .5 * k) + (.03 if k % 3 == 1 else 0), .25 if k % 2 else .8, .24 + .022 * k) for k in range(11)]
    # ---- 11: los armónicos del do, uno detrás de otro
    ARM = ('G2', 'C3', 'E3', 'G3', 'A#3', 'C4', 'D4', 'E4', 'F#4', 'G4', 'A4', 'B4', 'C5', 'D5', 'E5', 'G5', 'C6')
    for k, m in enumerate(ARM):
        t0 = G(11, .6 + 7.4 * (k / 16) ** .90)
        P['chelos' if k < 2 else 'violas' if k < 9 else 'violines'] += [(t0, G(12) - t0 - .02, n_(m), 60 + k)]
        if k in (0, 1, 3, 5):
            P['metal'] += [(G(11, 3.4 + .8 * k), G(12) - G(11, 3.4 + .8 * k) - .03, n_(m), 84)]
        if 3 <= k < 13:
            P['coro'] += [(t0 + .2, G(12) - t0 - .25, n_(m), 62)]
    for q_, (l0, m, vo) in enumerate(((1.0, 'G3', 'o'), (2.0, 'C4', 'o'), (3.0, 'E4', 'a'), (4.0, 'D4', 'e'), (5.0, 'E4', 'a'), (5.8, 'G4', 'o'), (6.5, 'E4', 'a'), (7.1, 'D4', 'e'), (7.6, 'C4', 'o'))):
        V[q_] += [(G(11, l0), G(12) - G(11, l0) - .10, m, .60 + .03 * q_, vo)]
    for l, m, d in ((1.0, 'G2', 1.9), (3.0, 'C3', 1.9), (5.0, 'E3', 1.4), (6.5, 'D3', .9), (7.4, 'E3', 1.5)):
        P['trompa'] += [(G(11, l), LATIDO * d, n_(m), 84)]
    to += [(G(11, l), .9 if l in (0, 2, 5) else .3, .18 + .03 * l) for l in range(9)]
    # ---- 12: el siguiente. Alguien silba las dos primeras líneas; la tercera queda por cantar
    si += [(G(12, 1.6), LATIDO * .90, 'G5', .60), (G(12, 2.6) + .02, LATIDO * .92, 'C6', .60), (G(12, 3.6), LATIDO * .60, 'E6', .60), (G(12, 4.25), LATIDO * .55, 'D6', .60), (G(12, 4.85), LATIDO * 1.5, 'E6', .60)]
    to += [(G(12, l), .8 if l in (1.6, 3.6) else .3, .20) for l in (1.6, 2.6, 3.6, 4.6, 5.6)]
    X['violas'] = curva_([(0, .3), (1.35, .35), (1.95, .95), (2.0, .25), (2.15, .62), (2.6, .75), (2.95, .30)]) + X['violas'] + curva_([(9.1, .55), (9.3, .72), (9.62, .55), (9.7, .3), (11.0, .20), (11.5, .5), (11.985, 1.0), (13, .3)])
    X['violines'] = curva_([(0, .1), (.3, .12), (.7, .5), (.98, .9), (1.0, .1), (2.1, .15), (2.35, .45), (2.6, .5), (2.95, .2)]) + X['violines'] + curva_([(9.15, .3), (9.35, .55), (9.62, .4), (10.35, .1), (10.95, .85), (11.05, .1), (11.6, .55), (11.985, 1.0), (13, .3)])
    X['coro'] = curva_([(0, .8), (8, .8), (11, .25), (11.985, 1.0), (13, .5)])
    X['trompa'] = curva_([(0, .55), (3, .55), (6.9, 1.0), (8, 1.0), (11, .5), (11.9, 1.0), (13, .5)])
    X = {k: sorted(v) for k, v in X.items()}
    for k, v in X.items():                                          # dos órdenes en el mismo instante no: manda la primera
        X[k] = [p for i, p in enumerate(v) if i == 0 or p[0] > v[i - 1][0] + 1e-6]
    return gol, P, X, V, si, pa, to, br


#          programa, sonoridad (LUFS) en su golpe de referencia, paneo, ancho, paso alto, sala
MUESTRAS = dict(contrabajo=(43, -29, 3, .10, .8, 30, .35), chelos=(42, -30, 3, .22, .8, 45, .5), solo=(42, -24, 8, -.12, .7, 60, .9), violas=(48, -27.5, 7, .05, 1.1, 120, .9), violines=(49, -25.5, 7, -.15, 1.2, 220, 1.0), metal=(61, -21, 3, .05, 1.0, 45, .9),
                trompa=(60, -21, 7, -.20, .9, 90, 1.0), piano=(0, -27, 3, 0, .8, 25, .5), pizz=(45, -24, 7, .08, 1.1, 60, .6), armonica=(22, -28.5, 7, .28, .8, 220, .6), coro=(52, -29, 7, 0, 1.3, 130, 1.0))
#          lo mismo para lo sintetizado: sonoridad, golpe, paneo, ancho, paso alto, sala
PROPIAS = dict(golpe=(-20.5, 3, 0, 1, 24, .55), zumbido=(-26, 3, 0, 1, 24, .25), silbido=(-24.5, 7, .18, 1, 400, 1.3), palmas=(-26.5, 7, 0, 1, 250, .55), toques=(-29, 7, -.12, 1, 90, .5), viento=(-29, 3, 0, 1.2, 140, .4),
               voces=(-17.5, 7, 0, 1, 95, .62), cerdas=(-25, 0, 0, 1.0, 70, .35), oro=(-34, 1, 0, 1.2, 900, 1.2), caida=(-27, 0, 0, 1.1, 30, .5))


def mezcla(log=print):
    DUR = FIN
    gol, P, X, V, si, pa, to, br = partitura(DUR)
    n = int(DUR * SR)
    t = np.arange(n) / SR
    ZUM = curva_([(0, 1.3, 1.0), (.15, 1.0, .7), (.8, .9, .5), (1, 1.2, .9), (1.6, .85, .5), (1.95, .8, .6), (2.03, .5, .22), (2.9, .5, .2)] + de55([(0, .9, .55), (3, .8, .5), (6.9, 1.25, 1.0), (7.5, .8, .5), (9, .55, .25), (22, .60, .25), (30, .75, .40), (37, .80, .45)])
                 + [(8, 1.0, .6), (8.35, .85, .4), (8.62, .45, .15), (9, .75, .4), (9.2, .5, .2), (9.66, .55, .2), (9.75, .8, .3), (10, 1.0, .55), (10.35, .8, .4), (10.95, 1.1, .8), (11, .9, .5), (11.4, .8, .4), (11.98, 1.3, 1.0), (12, 1.5, 1.0), (12.25, .8, .45), (12.75, .5, .2)])
    VIE = curva_([(0, .30), (.5, .22), (.95, .5), (1.05, .1), (1.9, .15), (2.1, .10), (2.9, .16)] + de55([(0, .55), (3, .8), (6.4, 1.0), (7.6, .35), (12, .22), (16, .12), (29, .08), (37, .06)]) + [(8.05, .25), (8.4, .32), (8.6, .55), (9.05, .60), (9.15, .22), (9.6, .20), (9.75, .42), (10.3, .40), (10.4, .95), (10.9, 1.1), (11.05, .5), (11.6, .3), (12, .25), (12.3, .34), (12.75, .25)])
    with ThreadPoolExecutor(4) as ex:
        fs = {k: ex.submit(S.toca, sorted(P[k]), MUESTRAS[k][0], DUR, X[k] or None) for k in MUESTRAS if P[k]}
        fs['golpe'], fs['zumbido'] = ex.submit(golpe, gol, DUR), ex.submit(zumbido, ZUM, DUR)
        for q in V:
            fs[f'voz{q}'] = ex.submit(voz, q, V[q], DUR)
        fs['silbido'], fs['palmas'], fs['toques'] = ex.submit(silbido, si, DUR), ex.submit(palmas, pa, DUR), ex.submit(toques, to, DUR)
        fs['viento'] = ex.submit(S.viento, VIE, DUR)
        fs['cerdas'], fs['oro'] = ex.submit(cerdas, PINCEL, DUR, (11.12 * GOLPE, 12 * GOLPE)), ex.submit(oro, br, DUR)
        fs['caida'] = ex.submit(caida, [(6.5 / 9 * GOLPE, GOLPE, 1.6, 1.0), ((3 + 6.4 / 9) * GOLPE, 4 * GOLPE, 1.2, .55)], DUR)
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
    y *= (np.clip(t / .004, 0, 1) * np.cos(np.pi / 2 * np.clip((t - (DUR - 1.5)) / 1.46, 0, 1)) ** 1.6)[:, None]
    for _ in range(2):
        y = y * 10 ** ((-16.0 - S.sonoridad(y)[0]) / 20)
    y, red = S.limita(y)
    l, L = S.sonoridad(y)
    log(f'mezcla: {l:.1f} LUFS · pico real {20 * np.log10(S.pico_real(y)):.1f} dBTP · el limitador quita como mucho {-20 * np.log10(red):.1f} dB · {len(y) / SR:.1f} s')
    for c in range(13):
        i, j = int(c * GOLPE * SR), min(n, int((c + 1) * GOLPE * SR))
        niv = {k: S.sonoridad(v[i:j] + 1e-6 * np.random.default_rng(0).standard_normal(v[i:j].shape))[0] for k, v in pistas.items()}
        log(f'  golpe {c:2d}  {10 * np.log10((10 ** (L[int(c * GOLPE * 10):int((c + 1) * GOLPE * 10)] / 10)).mean()):6.1f} LUFS  ' + ' '.join(f'{k}{v:4.0f}' for k, v in sorted(niv.items(), key=lambda z: -z[1]) if v > -48))
    return y, pistas


if __name__ == '__main__':
    import soundfile as sf
    y, _ = mezcla()
    sf.write(sys.argv[1], y, SR, subtype='PCM_24')
