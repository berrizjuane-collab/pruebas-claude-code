"""musica.py — «8-6-1-1». La partitura entera cabe en la altura de la montaña.

    python3 musica.py entera SALIDA.wav
    python3 musica.py fragmento SALIDA.wav [desde hasta]

El motivo es 8 611 leído como grados de la escala: octava, sexta, tónica, tónica. En mi menor la sexta es un do natural:
piedra. Vuelve siempre igual y cada vez antes (guion.VUELTAS). La línea naranja también suena: un mi agudo tenido, que
se corta cuando se corta la cuerda. En el invierno de 2021 entran diez voces, cada una por su lado; las que llegan antes
al mi se quedan esperando a las otras. Cuando llega la última cantan las diez la misma medida, y la sexta sube un
semitono: do sostenido. Es la única nota cálida de la pieza. Después vuelve el do.
Lo demás es ruido de cosas: el lápiz, los pasos, el hielo. Cada uno cae en el fotograma en que se ve (los tiempos salen de linea.py y escenas.py).
La última vuelta es la más lenta de todas: su cuarta nota cae cuando la línea, por última vez, subraya.
"""
import sys

import numpy as np

import guion as G
import sonido as S
from sonido import SR, F32

DUR = 92.0
PASO = {10: 1.0, 9: 1.0, 8: 1.0, 7: 1.0, 6: 1.0, 5: .75, 4: .75, 3: .5}
FINAL = [83.0, 84.7, 86.4, 88.1]                             # la última: ya no tiene prisa
CUATRO, TACHA = [74.50, 74.66, 74.82, 74.98], 75.36        # cuatro palotes y el que tacha
TIRON = [28.68, 28.40, 28.06, 27.61, 26.86]                # linea.TIRON: cuándo le llega la cuerda a cada uno
FRIO, CALIDO = (0, -4, -12, -12), (0, -3, -12, -12)        # mi · do · mi · mi  /  mi · do# · mi · mi


def vueltas():
    v = G.VUELTAS
    return [(a, b - a, PASO[b - a]) for a, b in zip(v[:-1], v[1:])]


# ------------------------------------------------------------------ el frío
def pista_piedra():
    g = []
    for k, (a, _, p) in enumerate(vueltas()):
        f = .62 + .05 * k
        g += [(a + i * p, 76 + d, f * (1, .82, .92, .70)[i], (-.12, .10, 0, 0)[i]) for i, d in enumerate(FRIO)]
    g += [(t, 72, 1.15 - .05 * i, (-.1, .1, .25, .4)[i]) for i, t in enumerate(CUATRO)] + [(TACHA, 52, 1.7, .2), (TACHA, 64, .8, .2)]
    g += [(t, 76 + d, .92 - .10 * i, 0) for i, (t, d) in enumerate(zip(FINAL, FRIO))]
    g += [(48.15 + .17 * i, 95, .10 + .008 * i, -.05) for i in range(12)]                          # los frontales, que se encienden
    g += [(7.88, 88, .16, .2)]                                                                      # la línea toca el papel
    return S.piedra(g, DUR)


def pista_piano():
    n = []
    for k, (a, h, p) in enumerate(vueltas()):
        v = 58 + 5 * k
        n += [(a, h * .9, 52, v), (a, h * .9, 40, v - 6), (a + p, h * .8, 48, v - 8), (a + p, h * .8, 36, v - 10), (a + 2 * p, h * .75, 28, v + 14), (a + 2 * p, h * .75, 40, v), (a + 3 * p, h * .6, 28, v + 6)]
    n += [(0.02, 3.2, 28, 84), (0.02, 3.2, 40, 66)]                                                 # la montaña, de golpe
    n += [(t, 4 - .5 * i, x, 70 + 6 * i) for i, (t, x) in enumerate(zip(TIRON[::-1], (29, 31, 34, 35, 37)))]     # uno resbala y arrastra a los demás
    n += [(30.0, 6, x, v) for x, v in ((24, 122), (25, 104), (28, 118), (31, 96), (40, 100))]
    n += [(TACHA, 6, 24, 104), (TACHA, 6, 36, 90), (TACHA, 6, 31, 70)]
    n += [(83.0, 3.4, 28, 74), (83.0, 3.4, 40, 60), (86.4, 3.0, 28, 60), (88.1, 3.4, 28, 66), (88.1, 3.4, 40, 48)]
    return S.ancho(S.toca(n, 0, DUR), .13, .7)


def pista_grave():
    g = []
    for k, (a, h, p) in enumerate(vueltas()):
        g += [(a + 2 * p, 28, .62 + .04 * k, 2.4), (a + 3 * p, 28, .46 + .04 * k, 2.0)]
    g += [(0.02, 28, .85, 2.6), (30.0, 24, 1.15, 3.2), (13.0, 33, .5, 1.2), (TACHA, 24, .95, 3.4), (83.0, 28, .75, 3.0), (88.1, 28, .45, 2.4)]
    g += [(t, 33 - i, .40 + .06 * i, .9) for i, t in enumerate(TIRON[::-1])]
    t, d = 26.45, .58                                                                               # la caída: el pulso se acorta hasta que es un temblor
    while t < 29.9:
        g.append((t, 35, .16 + .40 * ((t - 26.4) / 3.5) ** 2, .35))
        t, d = t + d, max(d * .89, .065)
    for k in range(9):                                                                             # los pasos del que carga: uno pesa, el otro no
        g += [(14.05 + .86 * k, 36 if k % 2 else 33, .20 if k % 2 else .30, .5)]
    return S.grave(g, DUR)


def pista_cuerdas():
    """contrabajos y chelos: un mi que se ensucia. Cada vuelta añade la nota de al lado"""
    capas = [(37, 55, (28, 40)), (43, 55, (35, 47)), (48, 55, (41,)), (50, 55, (29, 53)), (52, 55, (52, 54)), (53, 55, (59, 60))]
    n = [(a, b - a, x, 74) for a, b, xs in capas for x in xs]
    e = [(37, .30), (42, .42), (43, .36), (47.8, .52), (48, .46), (51.8, .68), (52, .60), (54.9, 1.0), (55.0, 0.0)]
    a = S.toca([(t, d, x, v) for t, d, x, v in n if x < 44], 43, DUR, e)
    b = S.toca([(t, d, x, v) for t, d, x, v in n if x >= 44], 44, DUR, e)                                        # trémolo
    f = [(75.3, .0), (76.4, .42), (81, .50), (82.3, .62), (83.0, .22), (86, .16), (88.0, .10), (89.6, 0)]
    c = S.toca([(75.3, 14, 28, 72), (75.3, 14, 36, 58), (78.3, 4.6, 41, 60)], 43, DUR, f)
    # antes de la repisa: la carga, la tormenta, la caída
    h = [(2.1, .30), (3.3, .0), (12.0, 0), (13.0, .26), (15, .20), (21.0, .26), (22, .34), (26.3, .46), (28.7, .74), (29.94, 1.0), (30.0, .72), (31.5, .34), (33.8, .26), (35.6, .70), (36.7, 0)]
    n = [(2.1, 1.3, 28, 70), (13.0, 9.0, 28, 74), (13.0, 9.0, 35, 60), (22, 8, 28, 78), (22, 8, 29, 60), (30, 6.8, 28, 80), (30, 6.8, 34, 66)]
    q = S.toca(n, 43, DUR, h)
    n = [(22.0, 8.0, 52, 62), (24.2, 5.8, 53, 62)] + [(t, 30 - t, x, 84) for t, x in zip(TIRON[::-1], (54, 59, 60, 65, 66))] + [(29.1, .9, 71, 96), (29.3, .7, 72, 96), (30.0, 5.6, 52, 72), (30.0, 5.6, 53, 66)]
    q += .75 * S.toca(n, 44, DUR, h)
    return S.ancho(a + .8 * b, .08, .9) + S.ancho(c + q, .14, .7)


def pista_metal():
    """trombones y tuba, desde muy abajo: el hielo que se apoya"""
    n = [(30.0, 3.4, 28, 112), (30.0, 3.4, 29, 98), (30.0, 3.0, 35, 104), (43.0, 4.9, 28, 60), (48.0, 3.9, 28, 74), (48.0, 3.9, 35, 62), (52.0, 3.0, 28, 96), (52.0, 3.0, 29, 82), (52.0, 3.0, 40, 90)]
    e = [(29.9, .95), (30.05, .95), (31.2, .40), (33.3, 0), (43, .0), (46, .40), (47.9, .10), (48, .1), (51, .62), (51.9, .2), (52, .25), (54.95, 1.0), (55.0, 0)]
    return S.toca(n, 57, DUR, e)


def pista_linea():
    a = S.linea([(0, 0, 0), (4.05, 0, 0), (4.9, .42, .05), (6.9, .40, .05), (7.0, .0, 0), (7.1, 0, 0), (12.0, 0, 0), (12.98, .62, .8), (13.02, 0, 0), (21.2, 0, 0), (21.95, .5, .7), (22.0, .30, .2), (26.3, .36, .3), (29.95, .95, 1.0), (30.0, 1.25, 1.0), (31.0, .8, .8),
                 (32.8, .30, .3), (34.8, .20, .2), (35.6, 0, 0)], DUR)
    b = S.linea([(0, 0, 0), (84.0, 0, 0), (85.0, .26, .04), (88.1, .30, .04), (88.7, .28, .1), (89.7, 0, .5)], DUR, seed=1857)
    r = np.random.default_rng(4)                                                                       # se gasta a trozos, como la tiza
    t = np.arange(len(b)) / SR
    b *= np.where(t > 88.75, np.interp(t, np.arange(88.7, 90.2, .035), np.clip(r.random(43) * 1.6 - np.linspace(-.6, 1.1, 43), 0, 1)), 1).astype(F32)[:, None]
    return a + b + 1.3 * S.cae(7.0, .86, DUR) + S.linea([(37, .0, 0), (38, .34, .05), (43, .40, .12), (48, .52, .25), (52, .74, .5), (54.98, 1.25, 1.0), (55.0, 0, 1), (90, 0, 0)], DUR)


def pista_aire():
    w = S.viento([(0, .10), (1, .42), (2.6, .55), (4, .26), (12, .20), (13, .30), (21, .34), (22, .80), (26, .95), (29.95, 1.5), (30.05, .8), (34, .85), (35.6, 1.3), (36.6, .45), (37, .50), (42, .72), (48, .38), (51, .34), (54, .9), (54.97, 1.2), (55.0, 0), (57.6, 0), (59, .16), (69, .10),
                  (70, 0), (73.9, 0), (74.3, .45), (82, .55), (83, .75), (88, .60), (89.3, .42), (90, .30)], DUR, 86)
    c = S.crujido([(47.45, .35), (49.4, .5), (50.9, .7), (52.0, 1.5), (52.12, 1.1), (53.25, 1.4), (53.7, .8), (54.05, 1.6), (54.15, 1.2), (54.5, 1.5), (54.75, 1.7)], DUR)
    d = S.alud(52.6, 4.6, DUR, 11)
    d = d + .85 * S.alud(33.85, 3.7, DUR, 12)
    return w, c, d


def placas():
    """cuándo se marca cada placa y con cuántos palotes (los mismos números que escenas.Cuenta)"""
    from escenarios import cuentas
    q = [(p.mean(0), 10 if p.mean(0)[1] > .62 * 1080 else 4) for p, _ in cuentas(1920, 1080)[1:]]
    n = len(q)
    return [(78.3 + 3.55 * (i / (n - 1)) ** .72, k, p[0] / 960 - 1) for i, (p, k) in enumerate(q)]


def pista_roce():
    """el lápiz de 1856, y la tiza"""
    l = [(7.50, .66, .5, .3)] + [(7.86 + a, d, .9, .25) for a, d in ((0, .07), (.08, .05), (.14, .06), (.23, .03), (.26, .06))] + [(8.18 + a, d, 1.25, .2) for a, d in ((0, .09), (.10, .07), (.17, .08), (.27, .11), (.38, .05))]
    l += [(8.62, .42, 1.7, .2)] + [(9.3 + .21 * i, .13, .30, .15) for i in range(10)]
    t = [(0.0, .26, 1.5, -.35), (.04, .28, 1.4, .35), (TACHA - .07, .15, 2.2, .3)] + [(87.0 + a, d, 1.3, 0) for a, d in ((0, .14), (.16, .14), (.30, .14), (.47, .30))]
    return S.rasgueo(l, DUR), S.rasgueo(t, DUR, (900, 5200), 70, 5)


def pista_cuenta():
    """la pared se llena: cuatro y uno, cuatro y uno, cada vez más seguido; abajo, diez y uno"""
    g = []
    for i, (t, k, pan) in enumerate(placas()):
        d = .055 if k == 4 else .030
        g += [(t + d * j, 84 + (0, -1, 0, 2)[j % 4], .17 + .10 * i / 26, .8 * pan) for j in range(k)] + [(t + d * k + .10, 64, .34 + .16 * i / 26, .8 * pan)]
    return S.piedra(g, DUR, 26)


def pista_cuerpo():
    """lo que hacen los cuerpos: respirar, tirar de una cuerda, caer; y lo que mueve el aire al cambiar de cuadro"""
    b = [(t - .02, 1.15, .55, 1500, 700, .28, .3) for t in (14.6, 16.9, 19.2)]
    b += [(2.05, 1.4, 1.0, 1500, 160, .30, .2), (6.95, .95, .7, 900, 260, .80, .1), (21.25, 1.5, 1.1, 240, 1900, .45, -.2), (47.2, 1.1, 1.0, 130, 700, .55, 0), (82.3, .75, .9, 200, 1300, .9, 0), (86.3, 1.9, .55, 700, 130, .3, 0), (76.95, 1.2, .5, 1200, 300, .3, 0)]
    l = [(13.0, .9, 40), (22.0, .45, 40), (30.0, 1.7, 28)] + [(t, .45 + .10 * i, 45 + i) for i, t in enumerate(TIRON[::-1])]
    return S.soplo(b, DUR), S.latigo(l, DUR)


# ------------------------------------------------------------------ los diez
# (nombre, programa, pan, nivel, entra, [(segundo, nota)] camino hacia su mi, llega, octava de su mi)
DIEZ = [
    ('contrabajo', 43, .30, 1.05, 58.4, [(58.4, 35), (62.0, 37), (64.6, 35)], 66.4, 40),
    ('chelo', 42, .20, 1.00, 59.6, [(59.6, 49), (62.4, 47), (65.0, 44)], 66.9, 52),
    ('fagot', 70, -.10, .62, 60.8, [(60.8, 47), (63.6, 49), (65.8, 47)], 67.3, 52),
    ('trompa', 60, -.30, .66, 61.9, [(61.9, 56), (64.4, 54), (66.4, 56)], 67.8, 52),
    ('viola', 41, .12, .90, 62.9, [(62.9, 59), (65.2, 61), (67.0, 62.0)], 68.2, 64),
    ('corno inglés', 69, -.18, .55, 63.8, [(63.8, 66), (65.8, 68), (67.4, 66)], 68.6, 64),
    ('clarinete', 71, .08, .60, 64.6, [(64.6, 61), (66.4, 59), (67.8, 61)], 69.0, 64),
    ('voz de hombre', 52, -.05, 1.00, 65.3, [(65.3, 56), (67.0, 59), (68.2, 61)], 69.4, 64),
    ('voz de mujer', 53, .05, 1.00, 65.9, [(65.9, 71), (67.4, 73), (68.6, 71)], 69.8, 76),
    ('violín', 40, -.22, .85, 66.4, [(66.4, 71), (67.8, 73), (69.2, 75)], 70.4, 76),
]
JUNTOS, SILABA = 70.4, .9


def pista_diez():
    y = np.zeros((int(DUR * SR), 2), F32)
    for nom, prog, pan, niv, t0, cam, llega, mi in DIEZ:                                              # el mi que espera se suelta un instante antes: es la misma tecla que el de las 16:58
        cam = [(t, 61 if n == 62.0 else int(n)) for t, n in cam] + [(llega, mi)]
        n = [(t, (cam[i + 1][0] + .06 if i + 1 < len(cam) else JUNTOS - .05) - t, k, 78) for i, (t, k) in enumerate(cam) if t < JUNTOS]
        n += [(JUNTOS + i * SILABA, SILABA + .05 if i < 3 else 73.98 - JUNTOS - 3 * SILABA, mi + d, (104, 100, 104, 108)[i]) for i, d in enumerate(CALIDO)]
        e = [(t0, .10), (t0 + 1.2, .66 if t0 < 62 else .54), (llega, .62), (min(llega + .8, 70.3), .46), (69.6, .52), (70.35, .74), (70.4, .95), (72.2, .92), (73.1, 1.0), (73.9, .86), (74.0, 0)]
        e = sorted({round(a, 3): b for a, b in e}.items())
        y += niv * S.ancho(S.toca(n, prog, DUR, e), pan, .7)
    n = [(58.0 + .155 * i, 5.0, x, 52 + 3 * i) for i, x in enumerate((40, 47, 52, 54, 59, 64, 66, 71, 76, 78))]      # diez luces en lo negro
    n += [(JUNTOS + i * SILABA, 3.0, x + d, v - 4 * i) for i, d in enumerate(CALIDO) for x, v in ((40, 96), (52, 92), (64, 96), (76, 90))]      # y un arpa que clava las 16:58
    return y + .9 * S.toca(n, 46, DUR)


# ------------------------------------------------------------------ la mesa
def a_nivel(x, lufs, a, b):
    """lleva la pista a la sonoridad pedida, medida donde suena"""
    m = S.sonoridad(x[int(a * SR):int(b * SR)])[0]
    return x * F32(10 ** ((lufs - m) / 20))


def corta(x, t, ms=14):
    """la cuerda se rompe: todo, también la sala, deja de sonar"""
    k, m = int(t * SR), int(ms / 1000 * SR)
    x = x.copy()
    x[k:k + m] *= np.linspace(1, 0, m, dtype=F32)[:, None] ** 2
    x[k + m:] = 0
    return x


def cuerpo_grave(x):
    """el golpe hondo está a 41 Hz: un altavoz pequeño no lo da. Sus armónicos sí, y el oído reconstruye el resto"""
    q = np.tanh(5 * x / np.abs(x).max()).astype(F32)
    return S.filtro(x, 'high', 28) * F32(.62) + S.filtro(S.filtro(q, 'high', 72), 'low', 360) * F32(.30 * np.abs(x).max())


def mezcla(solo=None):
    w, c, d = pista_aire()
    tr = {'piedra': (pista_piedra(), -21.5, .34), 'piano': (pista_piano(), -21.5, .20), 'grave': (cuerpo_grave(pista_grave()), -22.5, .06),
          'cuerdas': (S.filtro(pista_cuerdas(), 'high', 34), -23.0, .16), 'metal': (S.filtro(pista_metal(), 'high', 34), -23.5, .18), 'linea': (pista_linea(), -30.0, .30),
          'viento': (w, -34.0, .10), 'hielo': (c, -27.0, .40), 'alud': (S.filtro(d, 'high', 30), -21.5, .12)}
    la, ti = pista_roce()
    so, lt = pista_cuerpo()
    otras = {'lapiz': (la, -33.0, .10, 7.5, 9.1), 'tiza': (S.rasgueo([(0, .01, 0, 0)], DUR) + ti, -31.0, .22, 87.0, 87.9), 'cuenta': (pista_cuenta(), -27.0, .30, 80.5, 82.3), 'soplo': (so, -33.0, .20, 14.6, 20.5), 'latigo': (S.filtro(lt, 'high', 40), -20.0, .40, 30.0, 31.0)}
    nivel_v = -34.0 - S.sonoridad(w[37 * SR:55 * SR])[0]
    frio = np.zeros((int(DUR * SR), 2), F32)
    envio = np.zeros_like(frio)
    for k, (x, l, r) in tr.items():
        if solo and k not in solo:
            continue
        x = a_nivel(x, l, 37, 55)
        frio += x
        envio += r * x
    for k, (x, l, r, a, b) in otras.items():
        if solo and k not in solo:
            continue
        x = a_nivel(x, l, a, b)
        frio += x
        envio += r * x
    sala = S.reverbera(S.filtro(envio, 'high', 90), 5.2, .55, .038, 86)                                         # una nave de piedra
    antes, despues = frio + 1.15 * sala, None
    t = np.arange(len(frio)) / SR
    antes = corta(antes, G.ROTURA)
    e2 = envio.copy()
    e2[:int(73.5 * SR)] = 0
    despues = np.where(t[:, None] >= 73.9, frio, 0) + np.where((t[:, None] >= 57.4) & (t[:, None] < 73.9), tr['viento'][0] * F32(10 ** (nivel_v / 20)), 0) + 1.15 * S.reverbera(S.filtro(e2, 'high', 90), 5.2, .55, .038, 86)
    y = antes + despues.astype(F32)
    if not solo or 'diez' in solo:
        z = a_nivel(pista_diez(), -17.5, 58.4, 74)
        y += corta(z + .55 * S.reverbera(S.filtro(.40 * z, 'high', 140), 2.4, .8, .022, 21), 74.0, 90)            # una sala de madera, más cerca: por primera vez hay sitio para alguien
    return y


if __name__ == '__main__':
    import soundfile as sf
    sal = sys.argv[2]
    todo = sys.argv[1] == 'entera'
    a, b = (0.0, G.DURACION) if todo else ((float(q) for q in sys.argv[3:5]) if len(sys.argv) > 4 else (36.6, 80.0))
    y = mezcla()[int(a * SR):int(b * SR)]
    n = len(y)
    if not todo:
        y[:int(.4 * SR)] *= np.linspace(0, 1, int(.4 * SR), dtype=F32)[:, None]
    m = int((.35 if todo else 1.8) * SR)
    y[-m:] *= (np.cos(np.linspace(0, np.pi, m)) * .5 + .5).astype(F32)[:, None]
    y *= F32(10 ** ((-16 - S.sonoridad(y)[0]) / 20))
    y, g = S.limita(y, .84)
    sf.write(sal, y, SR, subtype='PCM_24')
    I, L = S.sonoridad(y)
    print(f'{n / SR:.1f} s · {I:.1f} LUFS · pico real {20 * np.log10(S.pico_real(y)):.2f} dBTP · el limitador baja como mucho {20 * np.log10(g):.1f} dB')
    for q in range(int(np.ceil(a)), int(b), 2):
        k = int((q - a) * SR)
        r = y[k:k + 2 * SR]
        print(f'  {q:3d}–{q + 2} s  {20 * np.log10(np.sqrt((r ** 2).mean()) + 1e-9):6.1f} dB rms   pico {20 * np.log10(np.abs(r).max() + 1e-9):6.1f}   balance {10 * np.log10(((r[:, 0] ** 2).mean() + 1e-12) / ((r[:, 1] ** 2).mean() + 1e-12)):+.1f}')
