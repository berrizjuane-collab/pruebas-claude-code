"""musica.py — «El otro lado». Partitura completa, a 80 pulsos por minuto.

    python3 musica.py ../salida/musica.wav                la obra entera
    python3 musica.py ../salida/fragmento.wav 17 31        solo unos segundos

Cada vez que alguien cruza, la música cambia de tonalidad y ya no vuelve: re, fa, la, do, mi, sol. Siempre por terceras, y siempre igual: hay
una nota que no se mueve. La sostiene alguien de un lado, y mientras suena, debajo cambia el suelo. Es la misma nota y ya significa otra cosa.
Eso es cruzar.

    viento → sal      la nota es LA: era la quinta de re, amanece como la tercera de fa
    sal → pueblo      el mismo LA: ahora es la casa. Entran cuatro voces, una por clan, cada una con el tema
    1952              con MI en lo alto, el bajo sube a do… y se vuelve a la. No cruzan
    la tienda         con el mismo MI, esta vez sí: do mayor, en los graves, despacio. Tres pulsos distintos acaban siendo uno
    la vuelta         MI es la casa. El tema va del revés, porque él va del revés
    la cima           todo empuja hacia un acorde que se queda en el aire, con SI arriba
    2006              el bajo sale de mi hacia sol y se para a mitad de camino: ni fa ni fa sostenido. Después, solo aire
    el otro lado      el bajo termina el camino que había dejado a medias. Sobre el sol se abren las quintas: sol, re, la, mi, si, fa#, do#

La primera nota de la película es un cencerro en re. La última, también. Pero ahora el re es la quinta de sol: el mismo sitio, visto desde
el otro lado.

Partitura original: no cita ni imita ninguna pieza tibetana, sherpa ni de otro sitio. Cuerdas, flauta, trompa y arpa suenan con
MuseScore_General (MIT). Cencerros, cuerda pulsada, corazones, pasos, viento, lona y el bajo que se desliza son síntesis propia.
"""
import os
import sys

import numpy as np

import guion as GU
import sonido as S
from sonido import F32, SR

P = GU.PULSO
FIN = GU.TOTAL
N = int(FIN * SR)
NOTA = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
I = GU.INI
CALOR, FUEGO, PARA, LEVANTA, EVEREST = 41.60, 68.90, 70.40, 78.30, 80.70          # los momentos que comparten la música y la pintura


def n(s):
    return 12 * (int(s[-1]) + 1) + NOTA[s[0]] + s.count('#') - s[1:-1].count('b')


hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
t_ = lambda a, b: np.arange(int((b - a) * SR)) / SR


# ---------------------------------------------------------------- instrumentos propios
def cencerro(m, dur=1.6, seco=.5, seed=1):
    """chapa de hierro doblada a mano: parciales que no son múltiplos y un badajo de madera"""
    r = np.random.default_rng(seed)
    t = t_(0, dur)
    f = hz(m)
    y = np.zeros(len(t))
    for k, (q, a, d) in enumerate(((1.0, 1.0, .55), (1.483, .62, .40), (2.09, .50, .30), (2.76, .42, .22), (3.58, .30, .15), (5.12, .22, .10), (6.9, .12, .06))):
        y += a * np.sin(2 * np.pi * f * q * (1 + r.normal(0, .0015)) * t + r.uniform(0, 6.28)) * np.exp(-t / (d * (.7 + .6 * (1 - seco))))
    g = r.standard_normal(len(t)) * np.exp(-t / .006)
    return ((y * .22 + S.filtro(g[:, None], 'band', (900, 3800))[:, 0] * .5) * (1 - np.exp(-t / .0008))).astype(F32)


def pulsa(m, dur=2.0, brillo=.55, seed=0):
    """una cuerda larga y suelta, pulsada con púa de cuerno (Karplus-Strong afinado)"""
    r = np.random.default_rng(seed + int(m * 10))
    f = hz(m)
    L = SR / f
    k = int(L - .5)
    fr = L - .5 - k
    b = r.standard_normal(k + 1)
    b = np.convolve(b, np.ones(3) / 3, 'same') * (1 - brillo) + b * brillo
    c = int(.13 * k) + 1
    b = b - np.roll(b, c)                                   # dónde se pulsa
    y = _ks(b.astype(np.float64), int(dur * SR), fr, .5 + .0, .9965 ** (220 / max(f, 60)) if f < 220 else .9968)
    y = S.filtro(y[:, None], 'high', 70)[:, 0]
    return (y / (np.abs(y).max() + 1e-9) * np.minimum(1, (dur - np.arange(len(y)) / SR) / .15)).astype(F32)


from numba import njit


@njit(cache=True)
def _ks(b, n_, fr, s, g):
    k = len(b)
    y = np.zeros(n_)
    y[:k] = b
    a = 0.0
    for i in range(k + 1, n_):
        x = (1 - fr) * y[i - k] + fr * y[i - k - 1]
        z = g * (s * x + (1 - s) * a)
        a = x
        y[i] += z
    return y


def arco(curva, a, b, amp, parciales=14, seed=2, aire=.03):
    """una cuerda frotada cuya altura puede ir a cualquier sitio y quedarse donde quiera. curva, amp: [(t, valor)]"""
    r = np.random.default_rng(seed)
    t = t_(a, b)
    m = np.interp(t + a, [q[0] for q in curva], [q[1] for q in curva])
    y = np.zeros((len(t), 2))
    for v in range(4):
        d = r.normal(0, .035) + .05 * np.interp(t, np.arange(0, b - a + 1, .35), r.normal(0, 1, len(np.arange(0, b - a + 1, .35))))
        f = 2 * np.pi * np.cumsum(hz(m + d)) / SR
        x = np.zeros(len(t))
        for k in range(1, parciales + 1):
            fk = hz(m) * k
            x += np.sin(f * k + r.uniform(0, 6.28)) / k ** 1.15 / (1 + (fk / 1400) ** 2)
        y[:, v % 2] += x
        y[:, 1 - v % 2] += .45 * x
    g = S.filtro(r.standard_normal((len(t), 2)), 'band', (300, 2200)) * aire
    e = np.interp(t + a, [q[0] for q in amp], [q[1] for q in amp])[:, None]
    return ((y * .12 + g) * e).astype(F32)


def corazon(dur=.55, f=65.4):
    t = t_(0, dur)
    q = 2 * np.pi * (f * t + .55 * (1 - np.exp(-t / .02)))
    y = (np.sin(q) + .38 * np.sin(2 * q) * np.exp(-t / .05) + .16 * np.sin(3 * q) * np.exp(-t / .03)) * np.exp(-t / .10) * (1 - np.exp(-t / .003))
    z = np.zeros_like(y)
    k = int(.16 * SR)
    z[k:] = .6 * y[:-k]
    return (y + z).astype(F32)


def paso_nieve(seed, dur=.32):
    r = np.random.default_rng(seed)
    t = t_(0, dur)
    g = r.standard_normal(len(t)) * (r.random(len(t)) < .10) * 3
    e = np.exp(-((t - .05) / .035) ** 2) + .55 * np.exp(-((t - .16) / .05) ** 2)
    return (S.filtro((g * e)[:, None], 'band', (700, 5200))[:, 0] * .5).astype(F32)


def desgarro(dur=1.5, seed=3):
    """lona que se raja: chasquidos cada vez más juntos y un barrido de ruido"""
    r = np.random.default_rng(seed)
    t = t_(0, dur)
    g = r.standard_normal(len(t)) * (r.random(len(t)) < np.clip(.02 + .5 * (t / dur) ** 2, 0, .6))
    y = S.filtro(g[:, None], 'band', (900, 7000))[:, 0] + .5 * S.filtro(r.standard_normal((len(t), 1)), 'band', (250, 1400))[:, 0]
    return (y * np.interp(t, [0, .08, .7 * dur, dur], [0, .5, 1, 0]) * .5).astype(F32)


def resoplido(seed=4, dur=.62):
    """el aliento de un animal grande, muy cerca"""
    r = np.random.default_rng(seed)
    t = t_(0, dur)
    g = r.standard_normal((len(t), 1))
    y = S.filtro(g, 'band', (260, 1500))[:, 0] + .35 * S.filtro(g, 'band', (1500, 4200))[:, 0]
    e = (1 - np.exp(-t / .018)) * np.exp(-t / .15) * (1 + .5 * np.sin(2 * np.pi * 31 * t) * np.exp(-t / .12))
    return (y * e * np.clip((dur - t) / .1, 0, 1) * .5).astype(F32)


def roces(t0, t1, dens, seed=6):
    """muchos pinceles a la vez sobre el lienzo: granos de aire, blandos, cada uno en su sitio. dens: [(t, cuántos por segundo)]"""
    r = np.random.default_rng(seed)
    y = np.zeros((int((t1 - t0 + .4) * SR), 2), F32)
    t = t0
    while t < t1:
        t += r.exponential(1 / max(np.interp(t, [q[0] for q in dens], [q[1] for q in dens]), .5))
        k = int(r.uniform(.05, .15) * SR)
        g = S.filtro(r.standard_normal((k, 1)), 'band', (r.uniform(700, 1500), r.uniform(2600, 5200)))[:, 0] * np.sin(np.pi * np.arange(k) / k) ** 2 * r.uniform(.4, 1)
        a = (r.uniform(-.9, .9) + 1) * np.pi / 4
        i = int((t - t0) * SR)
        m = min(k, len(y) - i)
        if m > 0:
            y[i:i + m] += np.stack([g * np.cos(a), g * np.sin(a)], 1)[:m]
    return y


class Pista:
    def __init__(self):
        self.y = np.zeros((N + 8 * SR, 2), F32)

    def pon(self, t, x, g=1.0, pan=0.0):
        if x.ndim == 1:
            a = (pan + 1) * np.pi / 4
            x = np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.414
        i = int(t * SR)
        if i < 0:
            x, i = x[-i:], 0
        m = min(len(x), len(self.y) - i)
        self.y[i:i + m] += x[:m] * g


# ---------------------------------------------------------------- el tema: una quinta que se abre, dos pasos, y otra quinta
def tema(t, tono, inv=False, k=1.0, vel=78):
    """el tema entero desde t, sobre la tónica `tono` (nota MIDI). inv: del revés. → [(t, dur, nota, vel)]"""
    pasos = [(0, 0, 2.5), (2.5, 5, .5), (3, 7, 1), (4, 9, 1.5), (5.5, 7, .5), (6, 12, 2)]                    # pulso, semitonos desde la quinta grave, duración
    b = tono - 5
    o = []
    for q, s, d in pasos:
        m = b + s if not inv else b + 12 - s + (0 if s not in (9,) else -1 + 1)
        o.append((t + q * P * k, d * P * k * 1.02, m, vel + (6 if d > 1 else 0)))
    return o


def compone():
    cu, cb, vc, va, vn, fl, tr, ar, co = ([] for _ in range(9))                       # cuerdas, contrabajo, chelo, viola, violín, flauta, trompa, arpa, coro
    ex = {}
    ac = lambda a, b, ns, v=52: cu.extend((a, b - a + .12, n(x), v) for x in ns.split())
    ba = lambda a, b, ns, v=70: cb.extend((a, b - a + .05, n(x), v) for x in ns.split())

    # ---- el viento: re, con las cuerdas al aire
    ac(1.4, 9.0, 'D3 A3 E4', 44)
    ba(3.0, 9.0, 'D2', 58)
    t0 = tema(3.0, n('D5'), vel=66)
    fl += t0[:5]
    va += [(a, d, m - 12, v - 14) for a, d, m, v in t0[:5]]
    # LA cruza
    fl += [(7.5, 1.9, n('A5'), 80)]
    vn += [(7.35, 5.0, n('A5'), 74)]
    # ---- la sal: fa
    ba(9.0, 12.0, 'F1 F2', 92), ba(12.0, 15.0, 'A#1 A#2', 78), ba(15.0, 17.25, 'A1 A2', 76), ba(17.25, 19.5, 'D2', 80)
    ac(9.0, 12.0, 'C3 G3 A3 C4', 62), ac(12.0, 15.0, 'D3 F3 A3 C4', 58), ac(15.0, 17.25, 'C3 G3 A3 E4', 58), ac(17.25, 19.5, 'D3 A3 C4 F4', 62)
    t1 = tema(10.5, n('F5'), vel=76)
    va += [(a, d, m - 12, v) for a, d, m, v in t1]
    vn += t1[3:]
    fl += [(15.0, 1.1, n('A#5'), 70), (16.1, .4, n('A5'), 66), (16.5, .75, n('G5'), 68), (17.25, 4.4, n('A5'), 78)]
    vn += [(17.25, 4.6, n('A5'), 74)]
    # ---- un pueblo: la. Cuatro clanes, cuatro voces
    ba(19.5, 22.5, 'A1 A2', 94), ba(22.5, 25.5, 'D2', 82), ba(25.5, 27.0, 'E2', 80), ba(27.0, 30.0, 'A1 A2', 80)
    ac(19.5, 22.5, 'E3 A3 B3 C#4', 60), ac(22.5, 25.5, 'D3 A3 E4 F#4', 62), ac(25.5, 27.0, 'E3 B3 E4', 62), ac(27.0, 30.0, 'E3 A3 B3 E4', 60)
    x = tema(19.5, n('A3'), k=.72, vel=92)
    vc += x[:5] + [(*x[5][:3], 72)]                                                   # la primera voz se aparta para que se oiga la tercera
    va += tema(21.0, n('D4'), k=.72, vel=88)
    fl += tema(22.5, n('A4'), k=.72, vel=88)
    vn += tema(24.0, n('D5'), k=.72, vel=84)
    vn += [(27.3, 5.3, n('E5'), 80)]
    fl += [(27.3, 3.0, n('E6'), 66)]
    # ---- 1952: sube a do y se vuelve
    ba(30.0, 32.25, 'C2 G2', 84), ba(32.25, 33.0, 'B1', 72), ba(33.0, 36.0, 'A1 E2', 62)
    ac(30.0, 32.25, 'G3 C4 D4 E4', 66), ac(32.25, 33.0, 'F#3 B3 E4', 54), ac(33.0, 35.9, 'E3 A3 C4', 46)
    va += [(33.0, 1.1, n('E4'), 62), (34.1, .4, n('C4'), 56), (34.5, .75, n('B3'), 54), (35.25, .9, n('A3'), 48)]
    # ---- la tienda: primero no hay suelo
    trem = [(36.0, 5.3, n(x), v) for x, v in (('A2', 84), ('A#2', 70), ('E3', 76), ('F4', 60), ('E5', 62))]
    # y después, do: grave, junto, despacio
    ba(CALOR, 45.75, 'C2', 74), ba(45.75, 47.25, 'F2', 72), ba(47.25, 49.5, 'G2 C2', 74)
    ac(CALOR, 45.75, 'G2 C3 E3 G3', 50), ac(45.75, 47.25, 'C3 F3 A3 E4', 58), ac(47.25, 49.5, 'G2 E3 G3 C4 E4', 64)
    vc += tema(CALOR + .4, n('C4'), k=.92, vel=88)
    va += [(45.9, 1.1, n('A4'), 76), (47.0, .5, n('G4'), 72), (47.5, 2.4, n('E5'), 80)]
    vn += [(47.5, 4.2, n('E5'), 78)]
    tr += [(45.75, 1.5, n('A3'), 56), (47.25, 2.2, n('G3'), 60)]
    # ---- la vuelta: mi. El tema, del revés
    ba(49.5, 51.75, 'E1 E2', 96), ba(51.75, 54.0, 'D2', 88), ba(54.0, 55.5, 'A1 A2', 92), ba(55.5, 57.0, 'B1 B2', 96)
    ac(49.5, 51.75, 'B3 E4 F#4', 56), ac(51.75, 54.0, 'A3 D4 E4 F#4', 58), ac(54.0, 55.5, 'A3 C#4 E4', 62), ac(55.5, 57.0, 'B3 E4 F#4 A4', 66)
    for k, (a, m) in enumerate(((49.9, 'E5'), (52.2, 'E5'), (54.4, 'E5'))):
        x = tema(a, n(m), inv=True, k=.44, vel=84 + 5 * k)
        va += [(p, d, q - 12, v) for p, d, q, v in x]
        if k:
            vn += x
        if k == 2:
            fl += [(p, d, q + 12, v - 14) for p, d, q, v in x]
    # ---- la cima: todo empuja
    ba(57.0, 60.0, 'E2 B1', 82), ba(60.0, 62.25, 'A1 A2', 84), ba(62.25, 64.42, 'B1 B2', 96)
    ac(57.0, 60.0, 'B2 E3 G#3 F#4', 52), ac(60.0, 62.25, 'E3 A3 C#4 G#4', 62), ac(62.25, 64.42, 'F#3 B3 E4 A4 B4', 78)
    fl += [(a, d, m, v) for a, d, m, v in tema(57.4, n('E5'), k=.95, vel=74)]
    vn += [(60.0, 4.42, n('B5'), 84)]
    va += [(62.25, .75, n('E4'), 80), (63.0, .75, n('F#4'), 86), (63.75, .67, n('A4'), 94)]
    tr += [(60.0, 2.2, n('E3'), 64), (62.25, 2.17, n('B3'), 80)]
    # ---- el otro lado: sol, y las quintas que se abren
    q0 = LEVANTA + .55
    esc = [(q0, 'G2'), (q0 + .45, 'D3'), (q0 + .9, 'A3'), (q0 + 1.25, 'E4'), (q0 + 1.55, 'B4'), (EVEREST, 'F#5'), (EVEREST + .3, 'C#6')]
    cu.extend((a, 88.2 - a, n(x), 74 + 4 * k) for k, (a, x) in enumerate(esc[:5]))
    vn += [(a, 87.6 - a, n(x), 62) for a, x in esc[5:]]
    ba(EVEREST, 88.3, 'G1 G2', 104)
    tr += [(EVEREST, 3.7, n('D3'), 84), (EVEREST, 3.7, n('G3'), 84), (84.4, 3.6, n('B3'), 62), (84.4, 3.6, n('D3'), 62)]
    t8 = tema(EVEREST + .15, n('G5'), vel=98)
    vn += t8[:5] + [(t8[5][0], 3.0, t8[5][2], 96)]
    fl += t8[:5] + [(t8[5][0], 3.0, t8[5][2], 84)]
    vc += [(a, d, m - 24, v) for a, d, m, v in t8]
    co += [(EVEREST, 7.2, n(x), v) for x, v in (('G3', 70), ('D4', 72), ('A4', 70), ('B4', 72), ('F#5', 60))]
    for k, x in enumerate('G2 D3 A3 E4 B4 F#5 C#6 G6'.split()):
        ar.append((EVEREST - .42 + k * .06, 3.5, n(x), 84))
    for a, x in ((84.6, 'D6'), (85.35, 'A5'), (86.1, 'E5')):
        ar.append((a, 3, n(x), 58))

    # ---------------------------------------------------------------- suenan
    ve = lambda *q: list(q)
    pistas = dict(
        cuerdas=(S.toca(cu, 48, FIN, ve((0, .35), (4, .62), (8.4, .92), (9.3, .80), (18, .86), (20, 1), (28, .82), (31, .9), (33, .6), (35.8, .3), (41, .2), (43, .6), (47, .86), (50, .8), (57, .6), (60, .75), (64.3, 1), (64.6, 0), (78, .2), (80.7, 1), (84, .85), (88, .35), (89.4, 0))), .60, -.10, 1.1),
        bajo=(S.toca(cb, 43, FIN), .78, .12, .8),
        chelo=(S.toca(vc, 42, FIN), .80, .28, .9),
        viola=(S.toca(va, 41, FIN), .70, .10, .9),
        violin=(S.toca(vn, 40, FIN, ve((0, .8), (7.3, .25), (8.9, .95), (12, .55), (17.2, .45), (19.4, 1), (21.8, .6), (24, .9), (27.2, .5), (28.6, .95), (32, .5), (47.5, .5), (49.4, 1), (51.5, .6), (54, .95), (60, .30), (64.4, 1.0), (64.5, .0), (80.6, .75), (81, 1), (85, .8), (87.6, .25))), .50, -.34, .9),
        flauta=(S.toca(fl, 73, FIN), .62, -.05, .7),
        trompa=(S.toca(tr, 60, FIN), .60, .22, .8),
        arpa=(S.toca(ar, 46, FIN), .55, -.2, 1.0),
        coro=(S.toca(co, 52, FIN, ve((80, .3), (81.5, 1), (85, .7), (88, .1))), .42, 0, 1.2),
        tremolo=(S.toca(trem, 44, FIN, ve((36, .5), (37.5, 1), (40, .8), (41.3, 0))), .62, 0, 1.2))
    return pistas


def propias():
    """lo que no está muestreado: cencerros, cuerda pulsada, corazones, pasos, viento y el bajo que se queda a medias"""
    r = np.random.default_rng(8188)
    seco, lejos = Pista(), Pista()
    # el primer sonido, y el último
    lejos.pon(.9, cencerro(n('D4'), 2.4, .3, 1), .85, -.35)
    lejos.pon(2.55, cencerro(n('A3'), 2.2, .3, 2), .50, -.20)
    lejos.pon(87.15, cencerro(n('D4'), 2.4, .3, 1), .95, .25)
    # los yaks: cada uno con su cencerro y su paso; cruzan de izquierda a derecha
    yk = [('F3', 1.52, .0), ('C4', 1.41, .35), ('A3', 1.63, .8), ('G3', 1.47, 1.1), ('C3', 1.70, .55)]
    for j, (m, paso_, f) in enumerate(yk):
        t = 9.3 + f
        while t < 20.6:
            u = (t - 9.3) / 11
            g = .30 * np.interp(t, [9, 10.5, 17.5, 20.6], [.35, 1, .8, .1]) * r.uniform(.65, 1.1)
            seco.pon(t, cencerro(n(m), 1.0, .8, 20 + j), g * .8, np.clip(-.9 + 1.7 * u + .25 * (j - 2) / 2, -1, 1))
            seco.pon(t + paso_ * r.uniform(.42, .5), cencerro(n(m) + .3, .8, .95, 30 + j), g * .42, np.clip(-.9 + 1.7 * u, -1, 1))
            t += paso_ * r.uniform(.94, 1.06)
    # el grande, que pasa pegado a nosotros
    for t, g, p in ((17.62, .30, -.75), (18.10, .50, -.25), (18.62, .46, .35), (19.12, .24, .75)):
        seco.pon(t, cencerro(n('F2') + .2, 1.8, .45, 90), g, p)
        seco.pon(t + .19, cencerro(n('F2') + .5, 1.2, .7, 91), g * .4, p)
    seco.pon(18.02, resoplido(), .55, -.30)
    # donde la pintura llega en tromba, se oyen los pinceles
    seco.pon(4.0, roces(4.0, 5.7, [(4, 20), (4.7, 60), (5.7, 6)], 6), .16)
    seco.pon(37.2, roces(37.2, 38.3, [(37.2, 20), (37.7, 60), (38.3, 6)], 7), .16)
    seco.pon(80.75, roces(80.75, 82.7, [(80.75, 10), (81.3, 110), (81.9, 90), (82.7, 6)], 8), .24)
    # cuando él va al revés, los cencerros le pasan de frente
    for j in range(9):
        t = 49.8 + .78 * j + r.uniform(-.1, .1)
        m = n(('E4', 'B3', 'F#3', 'E3', 'B3')[j % 5])
        seco.pon(t, cencerro(m + .8, 1.0, .8, 40 + j), .20, -.6)
        seco.pon(t + .45, cencerro(m - .6, 1.0, .8, 40 + j), .15, .7)
    # la cuerda pulsada: el paso del yak, y luego el del hombre que corre
    pat = {9.0: 'F2 C3 G3 C4 A3 C4 G3 C3', 12.0: 'A#2 F3 C4 F3 D4 C4 A3 F3', 15.0: 'A2 E3 G3 C4 E4 C4 G3 E3', 18.0: 'D3 A3 C4 F4 A3 C4 A3 C4'}
    for a, q in pat.items():
        for k, x in enumerate(q.split()):
            t = a + k * P / 2 + (.045 if k % 2 else 0)
            if t < 19.4:
                seco.pon(t, pulsa(n(x), 1.8, .5, k), (.34 if k % 4 == 0 else .22) * r.uniform(.85, 1.1), .30 if k % 2 else -.1)
    co = {49.5: 'E3 B3 F#4 B3 E4 B3', 51.75: 'D3 A3 E4 A3 F#4 A3', 54.0: 'A2 E3 C#4 E3 A3 E4', 55.5: 'B2 F#3 E4 F#3 A3 B3'}
    ts = sorted(co) + [57.0]
    for a, b in zip(ts, ts[1:]):
        k, t = 0, a
        while t < b - .02:
            x = co[a].split()[k % 6]
            seco.pon(t, pulsa(n(x), 1.0, .72, k), (.36 if k % 3 == 0 else .24) * (.8 + .4 * (t - 49.5) / 7.5), .4 * np.sin(k))
            t += P / 3
            k += 1
    # tres corazones que empiezan cada uno a su aire y acaban siendo uno
    h = corazon()
    for j, (f0, pan) in enumerate(((.0, -.35), (.31, 0), (.62, .35))):
        t, k = CALOR + .2 + f0, 0
        while t < 49.4:
            u = np.clip((t - CALOR) / 5.2, 0, 1)
            meta = CALOR + .2 + round((t - CALOR - .2) / (P * 1.5)) * P * 1.5
            tt = t + (meta - t) * u ** 1.5
            seco.pon(tt, h, .24 * (1 - .42 * u ** 2) * np.interp(t, [CALOR, CALOR + 1, 48.5, 49.4], [.4, 1, 1, .3]), pan * (1 - u))      # juntos no golpean más fuerte: laten a la vez
            t += P * 1.5
    # golpes graves: cada cruce tiene su umbral, afinado en la casa a la que se llega
    for a, m, g in ((I['sal'], 'F1', .9), (I['pueblo'], 'A1', .9), (30.0, 'C2', .5), (I['tienda'], 'A#0', 1.0), (I['vuelta'], 'E1', .9), (I['cima'], 'E1', .4), (EVEREST, 'G1', 1.2)):
        t = t_(0, 2.6)
        q = 2 * np.pi * (hz(n(m)) * t + .7 * (1 - np.exp(-t / .035)))
        y = (np.sin(q) + .45 * np.sin(2 * q) * np.exp(-t / .5) + .22 * np.sin(3 * q) * np.exp(-t / .3) + .10 * np.sin(5 * q) * np.exp(-t / .12)) * np.exp(-t / .62) * (1 - np.exp(-t / .004))
        seco.pon(a, y.astype(F32), .30 * g)
    seco.pon(36.15, desgarro(1.6), .75, -.45)
    seco.pon(38.9, desgarro(.8, 5), .40, -.3)
    # hielo
    for k in range(16):
        lejos.pon(28.7 + r.uniform(0, 3.4), cencerro(n('E6') + (0, 7, 12, 3)[k % 4] + r.normal(0, .1), .8, .9, 60 + k), .07, r.uniform(-.8, .8))
    # los pasos de la fila; cada vez menos
    for k in range(46):
        t = 65.3 + 5.4 * (k / 46) ** .9 + r.uniform(0, .12)
        seco.pon(t, paso_nieve(k), .34 * (1 - .6 * k / 46), np.interp(t, [65, 71], [-.7, .6]) + r.uniform(-.2, .2))
    # 2006: el bajo sale de mi hacia sol y se para a mitad de camino
    e2, g2 = n('E2'), n('G2')
    baj = arco([(64.4, e2), (FUEGO, e2), (PARA, e2 + 1.5), (73, e2 + 1.5)], 64.4, 72.6, [(64.4, 0), (65.4, .55), (FUEGO, .75), (PARA, 1.0), (71.4, .8), (72.5, 0)])
    med = arco([(64.4, n('B3')), (FUEGO, n('B3')), (PARA, n('B3')), (73, n('B3'))], 64.4, 72.3, [(64.4, 0), (66, .20), (FUEGO, .34), (PARA, .50), (71.2, .32), (72.2, 0)], 10, 5)
    med2 = arco([(64.4, n('G#3')), (FUEGO, n('G#3')), (PARA, n('G#3') + 1.0), (73, n('G#3') + 1.0)], 64.4, 72.0, [(64.4, 0), (66, .16), (FUEGO, .30), (PARA, .46), (71.0, .28), (71.9, 0)], 10, 6)
    lejos.pon(64.4, baj, .95), lejos.pon(64.4, med, .8, 0), lejos.pon(64.4, med2, .8, 0)
    # SI: la nota que se queda sola
    si = arco([(64.3, n('B5')), (90, n('B5'))], 64.3, 74.4, [(64.3, .9), (65.2, .50), (70, .42), (72.4, .30), (74.3, 0)], 5, 7, .012)
    lejos.pon(64.3, si, .42)
    si2 = arco([(77.2, n('B5')), (90, n('B5'))], 77.2, 82.0, [(77.2, 0), (78.3, .5), (80.6, .9), (81.9, 0)], 6, 8, .012)
    lejos.pon(77.2, si2, .42)
    # y el camino que faltaba, de donde se quedó hasta sol
    fin = arco([(LEVANTA - .3, e2 + 1.5), (LEVANTA, e2 + 1.5), (LEVANTA + .85, g2), (90, g2)], LEVANTA - .3, 84.5, [(LEVANTA - .3, 0), (LEVANTA + .2, .8), (LEVANTA + 1, 1.1), (EVEREST + 1, .9), (84.4, 0)])
    lejos.pon(LEVANTA - .3, fin, 1.0)
    # el viento, de principio a fin; solo una vez se calla del todo
    v = S.viento([(0, .10), (1.2, .55), (2.6, .32), (5, .40), (8.4, .75), (9.2, .30), (14, .20), (18.8, .42), (19.7, .18), (27, .16), (28.4, .42), (31, .24), (34.8, .34), (35.9, .95), (37.2, 1.15), (40.4, .95), (CALOR, .34), (46, .20), (49.0, .30),
                  (49.8, .80), (52, .55), (54, .80), (56.6, .50), (58, .30), (62, .36), (64.4, .60), (64.8, .22), (69, .20), (71.2, .10), (73, .045), (77.0, .035), (LEVANTA, .55), (EVEREST - .4, .95), (EVEREST + .6, .40), (85, .26), (88, .30), (89.5, 0)], FIN, 11)
    return seco.y[:N], lejos.y[:N], v


# cuánto se acercan los músicos en cada momento (dB)
ARCO = [(0, 5), (7.3, 6), (8.9, 8), (9.1, 7), (19.3, 8.5), (19.6, 7), (27, 9), (29.9, 9), (32.4, 8), (35.9, 7), (36.1, 4), (41.4, 5), (41.7, 7), (47, 8), (49.4, 9), (49.6, 6), (56.9, 8), (57.1, 6), (62, 9), (64.3, 10.5), (64.6, 5), (78, 3), (80.5, 3),
        (80.7, 2.5), (84.4, 5), (88, 6.5), (89.5, 6.5)]


def obra():
    pi = compone()
    seco, lejos, v = propias()
    x = np.zeros((N, 2), F32)
    env = np.zeros((N, 2), F32)
    for q, (y, g, pan, w) in pi.items():
        y = S.ancho(y, pan, w) * g
        x += .72 * y
        env += .55 * y
    t = np.arange(N) / SR
    au = 10 ** (np.interp(t, [q[0] for q in ARCO], [q[1] for q in ARCO]) / 20).astype(F32)[:, None]
    x, env = x * au, env * au
    x += seco * .80 + lejos * .45
    env += seco * .22 + lejos * .75
    h = S.reverbera(S.filtro(env, 'high', 110), 3.4, .75, .028, 5)
    # el corte de 2006: la sala también se calla
    y = x + .62 * h
    y = S.filtro(y, 'high', 28)
    y += v * .62
    y *= np.interp(t, [0, .05, 88.4, 89.45], [0, 1, 1, 0])[:, None].astype(F32)
    return y


def final(y, lufs=-16.0):
    L, _ = S.sonoridad(y)
    y = y * 10 ** ((lufs - L) / 20)
    y, g = S.limita(y, .84)
    return y, g


if __name__ == '__main__':
    import soundfile as sf
    y, g = final(obra())
    a, b = (float(q) for q in sys.argv[2:4]) if len(sys.argv) > 3 else (0, FIN)
    z = y[int(a * SR):int(b * SR)].copy()
    if len(sys.argv) > 3:
        k = int(.35 * SR)
        z[:k] *= np.linspace(0, 1, k)[:, None]
        z[-2 * k:] *= np.linspace(1, 0, 2 * k)[:, None]
    os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True)
    sf.write(sys.argv[1], z, SR, subtype='PCM_24')
    print('sonoridad', round(float(S.sonoridad(y)[0]), 2), 'LUFS · pico', round(20 * np.log10(S.pico_real(y)), 2), 'dBTP · limitador', round(g, 2))
