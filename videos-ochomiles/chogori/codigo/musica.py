"""musica.py — «8-6-1-1». La partitura entera cabe en la altura de la montaña.

    python3 musica.py fragmento SALIDA.wav [desde hasta]

El motivo es 8 611 leído como grados de la escala: octava, sexta, tónica, tónica. En mi menor la sexta es un do natural:
piedra. Vuelve siempre igual y cada vez antes (guion.VUELTAS). La línea naranja también suena: un mi agudo tenido, que
se corta cuando se corta la cuerda. En el invierno de 2021 entran diez voces, cada una por su lado; las que llegan antes
al mi se quedan esperando a las otras. Cuando llega la última cantan las diez la misma medida, y la sexta sube un
semitono: do sostenido. Es la única nota cálida de la pieza. Después vuelve el do.
"""
import sys

import numpy as np

import guion as G
import sonido as S
from sonido import SR, F32

DUR = 92.0
PASO = {10: 1.0, 9: 1.0, 8: 1.0, 7: 1.0, 6: 1.0, 5: .75, 4: .75, 3: .5}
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
    g += [(74.0 + i, 72, 1.25 - .06 * i, (-.35, -.12, .12, .35)[i]) for i in range(4)]         # la cuenta: cuatro palotes…
    g += [(78.0, 52, 1.7, 0), (78.0, 64, .8, 0)]                                                                 # …y el que tacha
    return S.piedra(g, DUR)


def pista_piano():
    n = []
    for k, (a, h, p) in enumerate(vueltas()):
        v = 58 + 5 * k
        n += [(a, h * .9, 52, v), (a, h * .9, 40, v - 6), (a + p, h * .8, 48, v - 8), (a + p, h * .8, 36, v - 10), (a + 2 * p, h * .75, 28, v + 14), (a + 2 * p, h * .75, 40, v), (a + 3 * p, h * .6, 28, v + 6)]
    n += [(74.0, 5, 24, 92), (74.0, 5, 36, 80), (74.0, 5, 31, 60), (78.0, 6, 28, 96), (78.0, 6, 40, 76)]
    return S.ancho(S.toca(n, 0, DUR), .13, .7)


def pista_grave():
    g = []
    for k, (a, h, p) in enumerate(vueltas()):
        g += [(a + 2 * p, 28, .62 + .04 * k, 2.4), (a + 3 * p, 28, .46 + .04 * k, 2.0)]
    g += [(74.0, 24, .95, 3.4), (78.0, 28, .85, 3.0)]
    return S.grave(g, DUR)


def pista_cuerdas():
    """contrabajos y chelos: un mi que se ensucia. Cada vuelta añade la nota de al lado"""
    capas = [(37, 55, (28, 40)), (43, 55, (35, 47)), (48, 55, (41,)), (50, 55, (29, 53)), (52, 55, (52, 54)), (53, 55, (59, 60))]
    n = [(a, b - a, x, 74) for a, b, xs in capas for x in xs]
    e = [(37, .30), (42, .42), (43, .36), (47.8, .52), (48, .46), (51.8, .68), (52, .60), (54.9, 1.0), (55.0, 0.0)]
    a = S.toca([(t, d, x, v) for t, d, x, v in n if x < 44], 43, DUR, e)
    b = S.toca([(t, d, x, v) for t, d, x, v in n if x >= 44], 44, DUR, e)                                        # trémolo
    f = [(74, .0), (74.6, .42), (81, .30), (88, 0)]
    c = S.toca([(74, 13, 28, 72), (74, 13, 36, 58)], 43, DUR, f)
    return a + .8 * b + c


def pista_metal():
    """trombones y tuba, desde muy abajo: el hielo que se apoya"""
    n = [(43.0, 4.9, 28, 60), (48.0, 3.9, 28, 74), (48.0, 3.9, 35, 62), (52.0, 3.0, 28, 96), (52.0, 3.0, 29, 82), (52.0, 3.0, 40, 90)]
    e = [(43, .0), (46, .40), (47.9, .10), (48, .1), (51, .62), (51.9, .2), (52, .25), (54.95, 1.0), (55.0, 0)]
    return S.toca(n, 57, DUR, e)


def pista_linea():
    return S.linea([(37, .0, 0), (38, .34, .05), (43, .40, .12), (48, .52, .25), (52, .74, .5), (54.98, 1.25, 1.0), (55.0, 0, 1), (90, 0, 0)], DUR)


def pista_aire():
    w = S.viento([(37, .50), (42, .72), (48, .38), (51, .34), (54, .9), (54.97, 1.2), (55.0, 0), (57.6, 0), (59, .16), (69, .10), (70, 0), (73.9, 0), (74.3, .55), (90, .62)], DUR, 86)
    c = S.crujido([(49.4, .5), (50.9, .7), (52.3, .8), (53.1, 1.0), (53.7, 1.1), (54.15, 1.3), (54.5, 1.5), (54.75, 1.7)], DUR)
    d = S.alud(52.6, 4.6, DUR, 11)
    return w, c, d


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
    for nom, prog, pan, niv, t0, cam, llega, mi in DIEZ:
        cam = [(t, 61 if n == 62.0 else int(n)) for t, n in cam] + [(llega, mi)]
        n = [(t, (cam[i + 1][0] if i + 1 < len(cam) else JUNTOS) - t + .06, k, 78) for i, (t, k) in enumerate(cam) if t < JUNTOS]
        n += [(JUNTOS + i * SILABA, SILABA + .05 if i < 3 else 73.98 - JUNTOS - 3 * SILABA, mi + d, (104, 100, 104, 108)[i]) for i, d in enumerate(CALIDO)]
        e = [(t0, .10), (t0 + 1.2, .66 if t0 < 62 else .54), (llega, .62), (min(llega + .8, 70.3), .46), (69.6, .52), (70.35, .74), (70.4, .95), (72.2, .92), (73.1, 1.0), (73.9, .86), (74.0, 0)]
        e = sorted({round(a, 3): b for a, b in e}.items())
        y += niv * S.ancho(S.toca(n, prog, DUR, e), pan, .7)
    return y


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


def mezcla(solo=None):
    w, c, d = pista_aire()
    tr = {'piedra': (pista_piedra(), -23.5, .34), 'piano': (pista_piano(), -21.5, .20), 'grave': (S.filtro(pista_grave(), 'high', 26), -22.0, .06),
          'cuerdas': (S.filtro(pista_cuerdas(), 'high', 34), -23.0, .16), 'metal': (S.filtro(pista_metal(), 'high', 34), -23.5, .18), 'linea': (pista_linea(), -30.0, .30),
          'viento': (w, -34.0, .10), 'hielo': (c, -27.0, .40), 'alud': (S.filtro(d, 'high', 30), -21.5, .12)}
    nivel_v = -34.0 - S.sonoridad(w[37 * SR:55 * SR])[0]
    frio = np.zeros((int(DUR * SR), 2), F32)
    envio = np.zeros_like(frio)
    for k, (x, l, r) in tr.items():
        if solo and k not in solo:
            continue
        x = a_nivel(x, l, 37, 55)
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
    a, b = (float(q) for q in sys.argv[3:5]) if len(sys.argv) > 4 else (36.6, 80.0)
    y = mezcla()[int(a * SR):int(b * SR)]
    n = len(y)
    y[:int(.4 * SR)] *= np.linspace(0, 1, int(.4 * SR), dtype=F32)[:, None]
    m = int(1.8 * SR)
    y[-m:] *= (np.cos(np.linspace(0, np.pi, m)) * .5 + .5).astype(F32)[:, None]
    y *= F32(10 ** ((-16 - S.sonoridad(y)[0]) / 20))
    y, g = S.limita(y, .84)
    sf.write(sal, y, SR, subtype='PCM_24')
    I, L = S.sonoridad(y)
    print(f'{n / SR:.1f} s · {I:.1f} LUFS · pico real {20 * np.log10(S.pico_real(y)):.2f} dBTP · el limitador baja como mucho {20 * np.log10(g):.1f} dB')
    for q in range(int(a) + 1, int(b), 2):
        k = int((q - a) * SR)
        r = y[k:k + 2 * SR]
        print(f'  {q:3d}–{q + 2} s  {20 * np.log10(np.sqrt((r ** 2).mean()) + 1e-9):6.1f} dB rms   balance {10 * np.log10(((r[:, 0] ** 2).mean() + 1e-12) / ((r[:, 1] ** 2).mean() + 1e-12)):+.1f}')
