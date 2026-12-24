"""musica.py — «La vuelta». Siete notas que dan vueltas a un muro.

    python musica.py ../salida/fragmento.wav           el fragmento de la propuesta (la obra entera, en pequeño)
    python musica.py ../salida/musica.wav --entera     las siete vueltas completas

Hay una sola melodía de siete notas (GIRO) y se oye a tres tamaños:

  · de cerca: es el dibujo que repiten las piedras, una nota por paso;
  · de lejos: cada vuelta empieza una nota más tarde, así que los siete comienzos de vuelta, puestos en fila, son otra vez el GIRO,
    tan despacio que nadie lo oye. Está debajo todo el tiempo, sin verse;
  · al final, a tamaño de persona, sola y dos octavas más arriba.

El engaño es de tonalidad. Todo parece estar en la mayor y la gran cadencia cae en la mayor. Pero en siete vueltas falta una nota,
el re: ni natural ni sostenido. La mayor y mi mayor solo se distinguen por ella. En la obra entera, el re sostenido aflora en cuanto
la niebla se mueve, frotado y muy bajo contra el mi agudo: algo no encaja. Al final una piedra lo dice en claro, sube medio tono y
llega a mi: esa era la casa. Y el mi agudo al que llega estaba sonando, casi inaudible, desde el primer segundo.

Partitura original. No cita ni imita ninguna pieza, canto ni mantra. Las piedras, el metal frotado, el aire y la losa del final son
síntesis propia (suma de modos); cuerdas y clarinetes suenan con MuseScore_General (MIT).
"""
import sys

import numpy as np

import sonido as S

E = 0.32                                                   # un paso
C = 7 * E                                                  # un compás: siete pasos
NOTA = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
n_ = lambda s: 12 * (int(s[-1]) + 1) + NOTA[s[0]] + s.count('#')
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

GIRO = ['E4', 'B4', 'A4', 'C#5', 'F#4', 'G#4', 'B4']
#         bajo   cuerdas (tres voces)      lo que siente la vuelta
CAMINO = [('A2', 'E3 A3 C#4', .30),      # el nombre
          ('E2', 'E3 G#3 B3', .36),      # el muro
          ('F#2', 'F#3 A3 C#4', .44),    # 1954
          ('A2', 'E3 A3 C#4', .54),      # 1956
          ('F#2', 'F#3 A3 C#4', .66),    # 1972, la noche
          ('C#3', 'E3 G#3 C#4', .54),    # 1974
          ('E2', 'E3 G#3 B3', .74)]      # 2012, y el último repecho


def piedra(notas, dur, seed=5):
    """una losa afinada que se golpea: modos de barra libre (1 : 2,76 : 5,40 : 8,93), algo torcidos porque no hay dos losas iguales.
    notas: (t, nota, fuerza, paneo)"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    r = np.random.default_rng(seed)
    alma = {}
    for t0, m, v, pan in notas:
        f = hz(m)
        if m not in alma:                                                       # cada altura es siempre la misma piedra
            q = np.random.default_rng(1000 + int(m))
            alma[m] = 1 + q.normal(0, .012, 4) * (0, 1, 1, 1), q.uniform(.8, 1.2, 4), 1 + q.uniform(.0008, .0022)
        torc, peso, doble = alma[m]
        i0, cola = int((t0 + r.normal(0, .004)) * S.SR), 1.15 * (440 / f) ** .55
        n = min(int(cola * 3.2 * S.SR), len(y) - i0)
        if n <= 0 or i0 < 0:
            continue
        t = np.arange(n) / S.SR
        x = np.zeros(n)
        for k, (h, a, c) in enumerate(((1, 1, 1), (2.756, .34, .34), (5.404, .20, .16), (8.933, .10, .08))):
            if f * h * torc[k] > 15000:
                break
            g = a * peso[k] * (v ** (.55 * k))
            x += g * (np.sin(2 * np.pi * f * h * torc[k] * t) + .35 * np.sin(2 * np.pi * f * h * torc[k] * doble * t + 1)) * np.exp(-3.4 * t / (cola * c))
        # el golpe: grano de piedra contra piedra
        g = r.standard_normal(min(n, int(.030 * S.SR)))
        g = np.diff(g, prepend=0) * np.exp(-np.arange(len(g)) / S.SR / .0035)
        x[:len(g)] += .16 * v * g
        x *= np.clip(t / .0012, 0, 1) * v
        a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        y[i0:i0 + n] += (.20 * x[:, None] * (np.cos(a), np.sin(a))).astype(S.F32)
    return y


def metal(m, curva, dur, seed=8):
    """metal frotado con arco, casi un hilo de aire: una nota tenida que respira"""
    t = np.arange(int(dur * S.SR)) / S.SR
    f, r = hz(m), np.random.default_rng(seed)
    amp = np.interp(t, *zip(*curva))
    y = np.zeros((len(t), 2))
    for l in (0, 1):
        for h, a, d in ((1, 1, 0), (1, .55, .7), (1, .45, -.9), (2.003, .10, .4), (3.01, .035, .9)):
            y[:, l] += a * np.sin(2 * np.pi * (f * h + d) * t + r.uniform(0, 6.28))
    b = S.filtro(r.standard_normal((len(t), 2)), 'band', (f * .985, f * 1.015), 2) * 2.2                      # el arco
    res = .80 + .20 * np.sin(2 * np.pi * t / 6.7) * np.sin(2 * np.pi * t / 4.1 + 1)
    return (.075 * (y + b) * (amp * res)[:, None]).astype(S.F32)


def losa(t0, dur, v=1.0):
    """alguien deja una losa sobre el muro: roce corto, golpe seco y se asienta"""
    r = np.random.default_rng(77)
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    def pon(t, x, pan=0.0):
        i = int(t * S.SR)
        x = x[:len(y) - i]
        a = (pan + 1) * np.pi / 4
        y[i:i + len(x)] += (x[:, None] * (np.cos(a), np.sin(a))).astype(S.F32)
    t = np.arange(int(.30 * S.SR)) / S.SR
    pon(t0 - .27, .05 * v * S.filtro(r.standard_normal((len(t), 1)), 'band', (900, 4200))[:, 0] * np.sin(np.pi * t / .30) ** 2 * (.5 + .5 * np.abs(np.sin(2 * np.pi * 23 * t))), .15)
    for dt, g in ((0, 1.0), (.072, .30), (.118, .12)):
        t = np.arange(int(.35 * S.SR)) / S.SR
        x = sum(a * np.exp(-t / c) * np.sin(2 * np.pi * f * t + f) for f, a, c in ((173, .9, .055), (412, .7, .040), (937, .5, .026), (1730, .34, .016), (3120, .2, .009)))
        x += .5 * r.standard_normal(len(t)) * np.exp(-t / .004)
        pon(t0 + dt, .22 * v * g * x, .15)
    return y


# ---------------------------------------------------------------- lo que se ve, también se oye (solo en la obra entera; los tiempos son los de pelicula.py)
def _pon(y, t, x, pan=0.0):
    i = int(t * S.SR)
    if i < 0:
        x, i = x[-i:], 0
    x = x[:max(0, len(y) - i)]
    a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
    y[i:i + len(x)] += (x[:, None] * (np.cos(a), np.sin(a))).astype(S.F32) if x.ndim == 1 else x


def _ruido(r, dur, banda, orden=2):
    n = int(dur * S.SR)
    return np.arange(n) / S.SR, S.filtro(r.standard_normal((n + 400, 1)), 'band', banda, orden)[400:, 0]


def _modos(dur, modos):
    t = np.arange(int(dur * S.SR)) / S.SR
    return sum(a * np.exp(-t / c) * np.sin(2 * np.pi * f * t + f) for f, a, c in modos)


def escena(dur, K):
    """golpes, pasos, paneles, alud, papel, niebla y piedras: síntesis propia, cada cosa en su fotograma"""
    r = np.random.default_rng(1956)
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    # los pasos del lama en la nieve helada: uno cada dos notas, alejándose
    for a, b, v0, v1 in ((4.48, 8.2, .030, .022), (12.3, 17.0, .050, .026)):
        for i, t in enumerate(np.arange(a, b, .64)):
            tt, x = _ruido(r, .17, (700, 3800))
            cr = np.repeat(r.random(40) ** 3, len(tt) // 40 + 1)[:len(tt)]
            q = i * .64 / (b - a)
            _pon(y, t, (v0 + (v1 - v0) * q) * x * cr * 5 * np.sin(np.pi * np.clip(tt / .17, 0, 1)) ** .7, -.05 + .05 * (-1) ** i)
    # la maza sobre el cincel: hierro, piedra y dos rebotes
    for i, g in enumerate((12.80, 14.08, 15.36, 16.64)):
        for dt, v in ((0, 1.0), (.105, .24), (.165, .10)):
            x = _modos(.5, ((2870, .50, .060), (4390, .34, .040), (6720, .18, .022), (610, .55, .030), (238, .60, .040)))
            tt = np.arange(len(x)) / S.SR
            x = x + .7 * r.standard_normal(len(x)) * np.exp(-tt / .0025)
            _pon(y, g + dt, .115 * v * (1 - .06 * i) * x, -.45)
        for _ in range(5):                                                                        # las lascas que saltan
            _pon(y, g + r.uniform(.12, .42), r.uniform(.006, .018) * _modos(.05, ((r.uniform(3500, 7500), 1, .006),)), r.uniform(-.8, -.1))
    # la palma: un golpe seco y todo se para
    x = _modos(.5, ((92, 1.0, .080), (187, .6, .050), (431, .3, .020)))
    _pon(y, 26.88, .17 * x + .06 * r.standard_normal(len(x)) * np.exp(-np.arange(len(x)) / S.SR / .003), 0)
    # los paneles de la casa: corren y se posan, uno por uno
    for i, t0 in enumerate((.00, .16, .06, .22, .10, .30)):
        a = 27.22 + t0 * 1.2
        tt, x = _ruido(r, .62, (260, 2100))
        pan = -.8 + .32 * i
        _pon(y, a, .040 * x * np.clip(tt / .05, 0, 1) * np.exp(-tt / .26) * (.7 + .3 * np.sin(2 * np.pi * 31 * tt)), pan)
        z = _modos(.30, ((226 + 14 * i, 1.0, .042), (517 + 9 * i, .5, .024), (1190, .24, .012)))
        _pon(y, a + .56 + .02 * i, .075 * z, pan)
    # la cuerda que se tensa
    n = int(1.6 * S.SR)
    tt = np.arange(n) / S.SR
    f = 164.8 * (1 + .020 * np.exp(-tt / .10))
    _pon(y, 28.36, .055 * sum(np.sin(2 * np.pi * h * np.cumsum(f) / S.SR) * np.exp(-tt * (2.2 + 1.7 * h)) / h for h in range(1, 7)) * np.clip(tt / .002, 0, 1), -.2)
    # el periódico, y las hojas que se lleva el aire
    for t, d, v, p in ((29.6, .5, .010, -.2), (33.1, .7, .012, -.1), (55.0, .5, .022, .5), (55.9, .4, .018, .2), (57.0, .7, .020, .6), (58.7, .5, .014, .4), (60.4, .6, .012, .7), (61.9, .4, .010, .5)):
        tt, x = _ruido(r, d, (1600, 7000))
        _pon(y, t, v * x * np.sin(np.pi * tt / d) ** 1.5 * np.abs(np.sin(2 * np.pi * r.uniform(9, 14) * tt + r.uniform(0, 3))) ** 2.5 * 2.2, p)
    # el estruendo: crece desde abajo, se calla de golpe con el sol solo, y cae
    tt = np.arange(int(1.62 * S.SR)) / S.SR
    x = S.filtro(r.standard_normal((len(tt), 2)), 'band', (28, 130)) * (np.clip(tt / 1.45, 0, 1) ** 2.4 * np.clip((1.60 - tt) / .10, 0, 1))[:, None]
    _pon(y, 51.80, (.80 * x).astype(S.F32))
    tt = np.arange(int(5.0 * S.SR)) / S.SR
    f = 36 + 34 * np.exp(-tt / .09)
    _pon(y, 53.76, .21 * np.sin(2 * np.pi * np.cumsum(f) / S.SR) * np.exp(-tt / .62) * np.clip(tt / .003, 0, 1))
    x = S.filtro(r.standard_normal((len(tt), 2)), 'band', (45, 420)) * np.exp(-tt / .85)[:, None] * .26 + S.filtro(r.standard_normal((len(tt), 2)), 'band', (500, 4200)) * (np.exp(-tt / .55) * .11 + .030 * np.exp(-tt / 1.6))[:, None]
    _pon(y, 53.76, (x * np.clip(tt / .004, 0, 1)[:, None]).astype(S.F32))
    for _ in range(46):                                                                           # bloques que se posan
        t = r.exponential(.42)
        f = r.uniform(90, 420)
        _pon(y, 53.50 + t, .16 * np.exp(-t / .9) * r.uniform(.3, 1) * _modos(.25, ((f, 1, .035), (f * 2.3, .5, .02), (f * 5.1, .2, .008))), r.uniform(-.8, .8))
    # la luz que da la vuelta sobre sí misma
    tt = np.arange(int(2.1 * S.SR)) / S.SR
    x = S.filtro(r.standard_normal((len(tt), 1)), 'band', (240, 1500))[:, 0] * np.sin(np.pi * np.clip(tt / 2.1, 0, 1)) ** 2
    an = 2 * np.pi * (tt / 2.1) ** 1.3 * 1.5
    _pon(y, 62.55, (.050 * x[:, None] * np.stack([1 + .8 * np.sin(an), 1 - .8 * np.sin(an)], 1)).astype(S.F32))
    # la niebla se aparta; y vuelve
    for a, d, s, v in ((69.56, 5.0, 1, .016), (81.2, 1.9, -1, .020)):
        tt = np.arange(int(d * S.SR)) / S.SR
        x = S.filtro(r.standard_normal((len(tt), 1)), 'band', (900, 5200))[:, 0] * np.sin(np.pi * tt / d) ** 1.4
        p = s * (2 * tt / d - 1) * .8
        _pon(y, a, (v * x[:, None] * np.stack([np.sqrt(.5 - .5 * p), np.sqrt(.5 + .5 * p)], 1) * 1.4).astype(S.F32))
    # el muro crece, piedra a piedra
    for t, v, p in ((82.98, .55, -.6), (83.26, .42, .5), (83.52, .50, -.1), (83.80, .34, .7), (84.10, .30, -.4), (84.42, .20, .25)):
        x = _modos(.30, ((r.uniform(190, 330), .9, .045), (r.uniform(480, 720), .6, .030), (r.uniform(1100, 1700), .4, .016), (r.uniform(2600, 3600), .2, .007)))
        _pon(y, t, .085 * v * (x + .4 * r.standard_normal(len(x)) * np.exp(-np.arange(len(x)) / S.SR / .003)), p)
    return y


# cuándo la música contiene la respiración: {pista: [(t, ganancia)]}; «*» son todas
FRENOS = {'*': [(26.28, 1), (26.40, .16), (26.86, .10), (26.88, 1), (43.75, 1), (44.40, .34), (44.74, .34), (44.80, 1), (53.22, 1), (53.40, .05), (53.74, .04), (53.76, 1)],
          'cello': [(43.75, 1), (44.30, .10), (44.74, .10), (44.80, 1)]}


def partitura(compases, espera=1.9, pas=.84):
    """→ (piedras, muestras {instrumento: notas}, expresión, marcas). compases: cuántos dura cada una de las siete vueltas;
    espera: el silencio después de la cumbre que no era; pas: el paso de la melodía pequeña"""
    P, M, X, K = [], {k: [] for k in ('cuerda', 'cello', 'bajo', 'clar', 'pizz')}, {}, {}
    r = np.random.default_rng(8163)
    t, paso, exp = 0.0, 0, []
    K['vueltas'] = []
    ult = len(compases) - 1
    for k, nc in enumerate(compases):
        ba, vo, fz = CAMINO[k]
        K['vueltas'].append(t)
        t0 = t
        for c in range(nc):
            for i in range(7):
                nota = GIRO[(k + i) % 7]
                # el último compás se ensancha: el cuerpo ya sabe que llega
                largo = E * (1 + (.10 + .16 * (i - 3)) * (i >= 3)) if k == ult and c == nc - 1 else E
                ang = 2 * np.pi * ((k + i) % 7) / 7 - 2 * np.pi * (paso / (7.0 * nc * 7 / 7) / 7)                 # las piedras están en corro y tú caminas
                ac = (1.0, .50, .66, .48, .74, .50, .58)[i]
                f = (.34 + .50 * fz) * ac * (1 + r.normal(0, .05))
                P.append((t, n_(nota), f, .75 * np.sin(ang)))
                if i == 0:                                                       # el comienzo de vuelta, una octava abajo: la melodía escondida
                    P.append((t, n_(nota) - 12, .55 * f + .12, .3 * np.sin(ang)))
                if k >= 3 and i in (2, 4):                                       # desde 1956 se suma otra mano
                    P.append((t + E / 2, n_(GIRO[(k + i + 3) % 7]) + 12, .20 + .16 * fz, -.75 * np.sin(ang)))
                if k == 6 and i % 2 == 1:
                    P.append((t + E / 2, n_(GIRO[(k + i) % 7]) + 12, .26 + .10 * c / nc, .6 * np.cos(ang)))
                t += largo
                paso += 1
        d = t - t0
        exp += [(t0, .52 + .50 * fz * .7), (t0 + d * .5, .60 + .5 * fz), (t, .55 + .5 * fz)]
        M['bajo'].append((t0, d - .05, n_(ba), 58 + 45 * fz))
        if k:
            for v in vo.split():
                M['cuerda'].append((t0, d + .10, n_(v), 42 + 50 * fz))
        if k >= 1:                                                                # la melodía grande: una nota por vuelta
            M['clar'].append((t0 + .02, d - .12, n_(GIRO[k]) - 12, 44 + 42 * fz))
        if k >= 2:
            for c in range(nc):
                for i in (0, 2, 4):
                    M['pizz'].append((t0 + c * C + i * E, .3, n_(ba) + (12 if i else 0), 46 + 50 * fz))
        if k >= 4:                                                                # la noche: los chelos se agitan por debajo
            v = [n_(x) for x in vo.split()]
            for j in range(int(round(d / (E / 2))) if k == 4 else 0):
                M['cello'].append((t0 + j * E / 2, E / 2, v[(0, 1, 2, 1, 0, 2, 1)[j % 7]], 40 + 34 * np.sin(np.pi * j * E / 2 / d)))
            if k > 4:
                M['cello'].append((t0, d, v[0] - 12 if v[0] - 12 > 35 else v[0], 60 + 40 * fz))
    # ---- la cumbre que no era: la mayor, todo dentro
    K['falsa'] = t
    for m, v in (('A1', 96), ('A2', 88)):
        M['bajo'].append((t, 4.6, n_(m), v))
    for m in ('E3', 'A3', 'C#4', 'E4', 'A4', 'C#5', 'E5', 'A5'):
        M['cuerda'].append((t, 4.4, n_(m), 84 if m[-1] != '5' else 70))
    for m in ('A2', 'E3', 'A3'):
        M['cello'].append((t, 4.4, n_(m), 84))
    for m in ('A3', 'C#4', 'E4'):
        M['clar'].append((t, 4.0, n_(m), 72))
    for i, m in enumerate(('A2', 'E3', 'A3', 'E4', 'A4', 'C#5', 'E5', 'A5')):
        P.append((t + .026 * i, n_(m), .50, -.7 + 1.4 * i / 7))
    for i, m in enumerate(('A4', 'E4', 'C#4', 'A3')):                             # y las piedras se paran, como quien se sienta
        P.append((t + (3, 5, 8, 12)[i] * E, n_(m), .42 - .07 * i, .3 - .2 * i))
    exp += [(t, 1.0), (t + 1.6, .92), (t + 4.6, .50), (t + 6, 0)]
    K['silencio'] = t + 6.4
    # ---- lo que quedaba: el giro, pequeño y arriba
    u = K['silencio'] + espera
    K['verdad'] = u
    for i, m in enumerate(GIRO):
        P.append((u + i * pas, n_(m) + 12, .30 + .02 * i, (-.35, -.2, -.1, 0, .1, .2, .1)[i]))
    u += 7 * pas
    K['re'] = u + .10
    P.append((K['re'], n_('D#6'), .36, .05))
    K['casa'] = K['re'] + 1.62
    P.append((K['casa'], n_('E6'), .40, 0.0))
    P.append((K['casa'] + .02, n_('E5'), .16, 0.0))
    K['losa'] = K['casa'] + 3.9
    K['fin'] = K['losa'] + 1.5
    X.update(cuerda=exp, clar=[(a, min(1, b * 1.05)) for a, b in exp], cello=exp)
    return P, M, X, K


#           programa  dB   paneo ancho  corte  sala
RUTA = dict(cuerda=(49, -1.5, .05, 1.1, 150, 1.0), cello=(42, -5.0, .28, .8, 60, .8), bajo=(43, -7.5, .12, .5, 32, .4), clar=(71, -2.5, -.26, .7, 90, 1.0), pizz=(45, -6.0, .18, .8, 50, .7),
            piedra=(None, -1.5, 0, 1.0, 90, .75), metal=(None, 0.0, 0, 1.3, 500, 1.3), aire=(None, -11.0, 0, 1.3, 160, .3), losa=(None, 1.0, 0, 1.0, 60, .5),
            escena=(None, 1.0, 0, 1.0, 26, .30), falta=(None, 0.0, 0, 1.3, 500, 1.3), alba=(None, 0.0, 0, 1.3, 400, 1.3))


ENTERA, FRAGMENTO = dict(compases=[4] * 7, espera=3.0, pas=1.22), dict(compases=[2] * 7)


def mezcla(forma, log=print):
    P, M, X, K = partitura(**forma)
    fin, entera = K['fin'], len(set(forma['compases'])) == 1 and forma['compases'][0] == 4
    n = int(fin * S.SR)
    q = {k: S.toca(sorted(v), RUTA[k][0], fin, X.get(k)) for k, v in M.items()}
    for k in ('cuerda', 'clar'):                                                   # con sordina: se les quita el brillo
        q[k] = .75 * S.filtro(q[k], 'low', 2100, 1) + .25 * q[k]
    q['clar'] -= .92 * S.filtro(q['clar'], 'band', (1170, 1310), 2)                 # el quinto armónico del si es un re sostenido: que no se adelante
    q['piedra'] = piedra(P, fin)
    f, s, v, c = K['falsa'], K['silencio'], K['verdad'], K['casa']
    q['metal'] = metal(n_('E6'), [(0, 0), (1.5, .045), (f - 3, .055), (f, .10), (f + 4, .11), (s, .12), (v, .085), (K['re'], .09), (c, .17), (c + 1.4, .16), (K['losa'] - .2, .09), (K['losa'], .08), (K['losa'] + .10, 0), (fin, 0)], fin)
    b = K['vueltas']
    aire = [(0, .25), (b[1], .12), (b[4] - 1, .15), (b[4] + 1.5, .85), (b[5], .30), (b[6], .22), (f, .3), (f + 3, .12), (s, .20), (v, .12), (c, .05), (K['losa'] - .3, .06), (K['losa'], 0), (fin, 0)]
    if entera:                                                                     # la ráfaga entra por la ventana, el tiempo se para, amanece
        aire = [(0, .25), (b[1], .12), (34.6, .10), (35.55, 1.25), (36.6, .80), (39.6, .95), (43.7, .90), (44.30, .03), (44.75, .02), (46.2, .26), (52.8, .24), (53.3, .5), (53.42, .02), (53.72, .02), (53.8, .8), (56.5, .34),
                (62.6, .22), (f, .28), (f + 3, .12), (s, .20), (v, .16), (K['re'], .12), (c, .05), (K['losa'] - .3, .06), (K['losa'], 0), (fin, 0)]
        q['escena'] = escena(fin, K)
        # el re sostenido aflora con la niebla y no se resuelve hasta la casa
        q['falta'] = metal(n_('D#6'), [(0, 0), (s, 0), (s + 2.4, .035), (v, .050), (K['re'] - 1, .060), (K['re'], .085), (c - .06, .10), (c + .10, 0), (fin, 0)], fin, 9)
        # el sol del farol: una octava de aire que se abre
        q['alba'] = metal(n_('G#5'), [(0, 0), (44.55, 0), (45.5, .15), (47.2, .05), (50, 0), (fin, 0)], fin, 10) + metal(n_('C#6'), [(0, 0), (44.8, 0), (45.9, .11), (48.5, .03), (51, 0), (fin, 0)], fin, 11)
    q['aire'] = S.viento(aire, fin)
    q['losa'] = losa(K['losa'], fin)
    if entera:
        t = np.arange(n) / S.SR
        gir = int(.53 * S.SR)                                                      # el giro al revés suena al revés
        z = (q['piedra'] + .8 * q['pizz'])[int(25.75 * S.SR):int(25.75 * S.SR) + gir][::-1] * np.linspace(.6, 1.5, gir)[:, None]
        for k in q:
            if k in ('escena', 'losa', 'aire', 'falta', 'alba'):
                continue
            for w in ('*', k):
                if w in FRENOS:
                    q[k] = q[k][:n] * np.interp(t, *zip(*FRENOS[w]))[:, None].astype(S.F32)
        i = int(26.35 * S.SR)
        q['escena'][i:i + gir] += (.9 * z).astype(S.F32)
    seco, env, pistas = np.zeros((n, 2), S.F32), np.zeros((n, 2), S.F32), {}
    for k, x in q.items():
        _, db, pan, w, hp, sala = RUTA[k]
        y = S.ancho(S.filtro(x[:n], 'high', hp), pan, w) * 10 ** (db / 20)
        pistas[k] = y
        seco += y
        env += y * sala
    y = seco + .36 * S.reverbera(S.filtro(env, 'high', 180), 3.6, .80, .028, 1956)
    y = S.filtro(y, 'high', 27)
    t = np.arange(n) / S.SR
    y *= (np.clip(t / .015, 0, 1) * np.clip((fin - t) / .35, 0, 1) ** 1.5)[:, None]
    y = y * 10 ** ((-17.0 - S.sonoridad(y)[0]) / 20)
    y, red = S.limita(y)
    l, L = S.sonoridad(y)
    log(f'{fin:.1f} s · {l:.1f} LUFS · pico real {20 * np.log10(S.pico_real(y)):.1f} dBTP · el limitador quita como mucho {-20 * np.log10(red):.1f} dB')
    log('marcas: ' + '  '.join(f'{k} {v:.2f}' for k, v in K.items() if k != 'vueltas') + '  vueltas ' + ' '.join(f'{v:.2f}' for v in K['vueltas']))
    return y, pistas, K, L


if __name__ == '__main__':
    import json
    import soundfile as sf
    y, pistas, K, L = mezcla(ENTERA if '--entera' in sys.argv else FRAGMENTO)
    sf.write(sys.argv[1], y, S.SR, subtype='PCM_24')
    json.dump(K, open(sys.argv[1].replace('.wav', '.json'), 'w'))
    for a in np.arange(0, len(y) / S.SR, 2.24):
        i, j = int(a * S.SR), int((a + 2.24) * S.SR)
        niv = {k: 20 * np.log10(np.sqrt((v[i:j] ** 2).mean()) + 1e-7) for k, v in pistas.items()}
        print(f'{a:5.1f} {L[int(a * 10):int(a * 10) + 20].mean():6.1f}  ' + ' '.join(f'{k[:5]}{v:4.0f}' for k, v in sorted(niv.items(), key=lambda z: -z[1]) if v > -70))
