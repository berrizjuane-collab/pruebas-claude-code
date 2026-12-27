"""musica.py — «Al fondo». Dos voces, y una se va.

    python3 musica.py ../salida/musica.wav                 la obra entera (88,4 s)
    python3 musica.py ../salida/fragmento.wav 0 33.8       un tramo

La canción es de la voz grave y suena entera desde el primer compás: si, do sostenido, re, fa sostenido, mi… Durante seis compases nadie la mira,
porque encima hay un violín que brilla. En la Banda Amarilla el violín se va por la izquierda y ya no vuelve. El violonchelo no cambia ni una nota:

    con el violín      parece el acompañamiento                             compases 0 a 5
    solo               la misma línea, con los huecos que el otro llenaba   compases 6 a 10
    en cordada         una viola se le pone al lado, a la sexta             compases 11 y 12
    en la cumbre       cuatro personas cantan cada una un trozo, sobre un suelo que no se mueve: trompa, clarinete, chelo solo, flauta
    en la cara sur     al doble de lento y casi sin aire. La trompa de 1979 vuelve y dice sus mismas notas del revés: la primera es la última
    al sol             la segunda mitad, con todos, y el compás que siempre le había faltado: el octavo, el de llegar a casa

La melodía dura ocho compases y hasta el final solo se oyen siete. Partitura original: no cita ni imita ninguna obra.
Solistas: tonejs-instruments (CC BY 3.0). Orquesta de cámara: VSCO 2 CE (CC0). Pincel, viento, hielo, cuerda y esquís: síntesis propia (sonido.py).
"""
import sys

import numpy as np

import guion as GU
import sonido as SO
from muestras import SR, canta, n_, puntea
from sonido import F32

DUR = GU.TOTAL + 2.0
q = GU.NEGRA
b = lambda compas, pulso=0.0: GU.c(compas) + pulso * q

# la canción: ocho compases (nota, negras)
CANCION = [[('B2', 1.5), ('C#3', .5), ('D3', 1), ('F#3', 1)], [('E3', 3), ('D3', 1)], [('G3', 1.5), ('F#3', .5), ('E3', 1), ('D3', 1)], [('F#3', 4)],
           [('A3', 1.5), ('G3', .5), ('F#3', 1), ('E3', 1)], [('D3', 2), ('G3', 2)], [('F#3', 1.5), ('E3', .5), ('C#3', 2)], [('D3', 4)]]

# la voz que brilla: seis compases y un eco
VIOLIN = [[('D6', .75), ('C#6', .25), ('B5', .5), ('A5', .5), ('F#5', .5), ('A5', .5), ('D6', .5), ('C#6', .25), ('B5', .25)],
          [('C#6', 1), ('E6', .5), ('C#6', .5), ('A5', .5), ('B5', .25), ('C#6', .25), ('F#5', .5), ('A5', .5)],
          [('B5', .75), ('C#6', .25), ('D6', 1), ('B5', .5), ('G5', .5), ('F#5', .5), ('A5', .5)],
          [('A5', .25), ('B5', .25), ('C#6', .25), ('D6', .25), ('E6', .25), ('F#6', .25), ('E6', .25), ('D6', .25), ('C#6', .5), ('E6', .25), ('C#6', .25), ('A5', .5), ('C#6', .5)],
          [('F#6', 1), ('D6', .5), ('B5', .5), ('A5', .5), ('D6', .5), ('C#6', .5), ('E6', .5)],
          [('F#6', 1.5), ('D6', .5), ('B5', .5), ('D6', .5), ('E6', 1)],
          [('A6', 3)]]


def linea(compases, t0, oct=0, v=.7, veces=1.0, liga=True, acento=.08):
    """compases de (nota, negras) → notas para canta(), ligadas dentro de cada compás"""
    o, t = [], t0
    for cc in compases:
        for k, (n, d) in enumerate(cc):
            d = d * q * veces
            o.append((t, d, n_(n) + 12 * oct, v + (acento if k == 0 else 0), liga and k > 0))
            t += d
    return o


def suma(*xs):
    n = max(len(x) for x in xs)
    y = np.zeros(n, F32)
    for x in xs:
        y[:len(x)] += x
    return y


def obra():
    """→ dict de pistas: (audio estéreo seco, cuánto va a la sala)"""
    P = {}
    T = np.arange(int(DUR * SR)) / SR
    cur = lambda *pts: np.interp(T, [p[0] for p in pts], [p[1] for p in pts]).astype(F32)

    def sitio(x, pan, g=1.0):
        a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        return np.stack([x * g * np.cos(a) * 1.414, x * g * np.sin(a) * 1.414], 1).astype(F32)

    # ---- el violín: delante, un poco a la derecha; en la Banda Amarilla cruza el escenario y se pierde por la izquierda
    s = GU.IZQUIERDA
    fr = [(0, .80), (b(0, 2), .72), (b(1), .90), (b(1, 3), .74), (b(2), .86), (b(2, 3), .74), (b(3), .82), (b(3, 1.5), 1.0), (b(4), 1.0), (b(5), .95), (b(6), .80), (b(7), .5)]
    x = canta('violin', linea(VIOLIN, 0, v=.80), DUR, exp=fr, ligado=.05, humano=1)
    lejos = cur((s - .3, 0), (s + 1.2, .35), (GU.SOLO, .82), (GU.SOLO + 1.6, 1.0))
    xo = SO.filtro(SO.filtro(x, 'low', 1500, 2), 'low', 2600, 1)
    x = (x * (1 - lejos) + xo * lejos * .9) * cur((0, 1), (s, 1), (s + 1.3, .80), (GU.SOLO - .2, .36), (GU.SOLO + 1.0, .10), (GU.SOLO + 1.9, 0))
    pan = cur((0, .16), (s - .4, .16), (s + 1.0, -.45), (GU.SOLO - .3, -.97), (99, -1))
    P['violin'] = (sitio(x, pan, 1.0), .40)
    P['violin_lejos'] = (sitio(xo * cur((s, 0), (GU.SOLO, .5), (GU.SOLO + 1.4, .22), (GU.SOLO + 2.4, 0)), np.full(len(T), -.9, F32)), 1.5)

    # ---- el violonchelo: la misma línea en los compases 0–6 y 7–12. Al principio, detrás; al quedarse solo, delante
    ex = [(0, .52), (b(1), .60), (b(1, 3), .50), (b(2), .60), (b(3), .58), (b(4), .66), (b(5), .62), (b(6), .72), (b(6, 1.5), .78), (b(6, 3.6), .42),
          (b(7), .62), (b(7, 3), .82), (b(8), .86), (b(8, 2.6), .52), (b(8, 3), .60), (b(9), .88), (b(9, 3), .66), (b(10), .80), (b(10, 1.6), .88), (b(10, 3.7), .46),
          (b(11), .86), (b(11, 3), .74), (b(12), .74), (b(12, 2), .90), (b(13), .62)]
    x = canta('chelo', linea(CANCION[:7], 0, v=.80) + linea(CANCION[:6], b(7), v=.86), b(13.3), exp=ex, ligado=.09, humano=2)
    x = np.pad(x, (0, max(0, len(T) - len(x))))[:len(T)]
    cerca = cur((0, 0), (GU.IZQUIERDA, .12), (GU.SOLO, .55), (b(7), 1))
    xl = SO.filtro(x, 'low', 1300, 1)
    P['chelo'] = (sitio((x * cerca + xl * (1 - cerca)) * (.80 + .34 * cerca), .30 * (1 - cerca)), .55)

    # ---- la viola que se ata a él en 1956: a la sexta
    va = [('F#4', 1.5), ('E4', .5), ('D4', 1), ('C#4', 1)], [('F#4', 2), ('B4', 2)]
    x = canta('violas', [(b(10, 2), 2 * q, n_('D4'), .55)] + linea(va, b(11), v=.72), b(13.2), exp=[(b(10, 2), .15), (b(11), .66), (b(12), .70), (b(12, 2), .86), (b(13), .50)], ligado=.08, humano=3)
    P['viola'] = (sitio(x, -.22, .62), .6)

    # ---- la cumbre: un suelo que no se mueve y cuatro voces que pasan. Cada retrato, seis negras
    suelo = []
    for k, t in enumerate(GU.AGUJA[:4]):
        f = (.62, .62, .34, .62)[k]
        for j, n in enumerate(('D2', 'A2', 'D3', 'E3', 'D3', 'A2')):
            if k == 2 and j not in (0, 3):                                 # Wielicki sube solo: también aquí
                continue
            suelo.append((t + j * q, n_(n), f * (1.0 if j == 0 else .62)))
    P['suelo'] = (sitio(puntea('pizz', suelo, DUR, cae=.9), .06, .95), .5)
    ar = [(t + j * q, n_(n), v) for t, k in zip(GU.AGUJA[:4], range(4)) if k != 2 for j, n, v in ((0, 'D3', .5), (.5, 'A3', .34), (1, 'D4', .34), (1.5, 'E4', .30), (3, 'A3', .30), (3.5, 'D4', .28), (4, 'E4', .26))]
    P['arpa'] = (sitio(puntea('arpa', ar, DUR), -.35, .55), .6)
    for n, pan in (('D3', .3), ('A3', -.1), ('E4', -.4)):
        x = canta('chelos' if n != 'E4' else 'violas', [(t, 6.2 * q, n_(n), .5) for t, k in zip(GU.AGUJA[:4], range(4)) if k != 2], b(19.3),
                  exp=[(b(13), .20), (b(13, 2), .46), (b(14.5), .36), (b(15.9), .42), (b(16), .05), (b(17.4), .05), (b(17.6), .44), (b(19), .52), (b(19.2), .1)], ligado=.3, humano=5)
        P['suelo_' + n] = (sitio(x, pan, .34), .6)
    a = GU.AGUJA
    seis = lambda t, ns, oct, v: linea([ns], t, oct=oct, v=v)
    r1 = [('B2', 1.5), ('C#3', .5), ('D3', 1), ('F#3', 1), ('E3', 1.9)]
    r2 = [('G3', 1.5), ('F#3', .5), ('E3', 1), ('D3', 1), ('F#3', 1.9)]
    r3 = [('A3', 1.5), ('G3', .5), ('F#3', 1), ('E3', 1), ('D3', 1), ('G3', .95)]
    r4 = [('F#3', 1.5), ('E3', .5), ('C#3', 2), ('E3', 1), ('A3', .95)]
    P['trompa'] = (sitio(canta('trompaf', seis(a[0], r1, 1, .78), b(15), exp=[(a[0], .55), (a[0] + 2 * q, .82), (a[0] + 4 * q, .80), (a[0] + 6 * q, .25)], ligado=.06, empareja=.5, humano=6), .22, 1.0), .75)
    P['clarinete'] = (sitio(canta('clarinete', seis(a[1], r2, 1, .74), b(17), exp=[(a[1], .62), (a[1] + 2 * q, .80), (a[1] + 4 * q, .78), (a[1] + 6 * q, .30)], ligado=.05, humano=7), -.25, .85), .6)
    P['chelo_solo'] = (sitio(canta('chelo', seis(a[2], r3, 1, .80), b(18), exp=[(a[2], .60), (a[2] + 1.4 * q, .86), (a[2] + 4 * q, .62), (a[2] + 5 * q, .74), (a[2] + 6 * q, .35)], ligado=.09, humano=8), 0.0, 1.0), .8)
    P['flauta'] = (sitio(canta('flauta', seis(a[3], r4, 2, .74), b(19.4), exp=[(a[3], .60), (a[3] + 1.4 * q, .84), (a[3] + 3.6 * q, .55), (a[3] + 5 * q, .80), (a[4], .72)], ligado=.045, humano=9), .20, .80), .6)

    # ---- los esquís: dos líneas que bajan enroscadas, un viraje por negra
    esc = [n_(x) for x in ('A4', 'B4', 'C#5', 'D5', 'E5', 'F#5', 'G5', 'A5', 'B5', 'C#6', 'D6', 'E6', 'F#6')]
    fl, cl, pz = [], [], []
    for k, g in enumerate((11, 10, 9, 8, 7, 6, 5, 4)):
        t = b(19) + k * q
        for j, d in enumerate((0, -2, -1, -3)):
            fl.append((t + j * q / 4, q / 4, esc[g + d], .66 + (.14 if j == 0 else 0), j > 0))
            if k:
                cl.append((t - q / 2 + j * q / 4, q / 4, esc[max(0, g + d - 1)] - 12 * (g + d - 1 < 0), .58 + (.12 if j == 0 else 0), j > 0))
        pz.append((t, n_(('D3', 'A3', 'B2', 'F#3', 'G2', 'D3', 'A2', 'E3')[k]), .75 if k % 2 == 0 else .55))
    zig = np.interp(T, [b(19) + k * q for k in range(9)], [.75 * (-1) ** k for k in range(9)]).astype(F32)
    P['esqui1'] = (sitio(np.pad(canta('flauta', fl, b(21.4), exp=[(b(19), .8), (b(20), .7), (b(21), .5)], ligado=.02, humano=10), (0, len(T)))[:len(T)], zig, .70), .5)
    P['esqui2'] = (sitio(np.pad(canta('clarinete', cl, b(21.4), exp=[(b(19), .7), (b(20), .7), (b(21), .5)], ligado=.02, humano=11), (0, len(T)))[:len(T)], -zig, .62), .5)
    P['esqui_pizz'] = (sitio(puntea('pizz', pz, DUR, cae=.6), .0, .85), .45)

    # ---- la cara sur
    P['golpe'] = (sitio(suma(canta('bajo', [(b(21), 4 * q, n_('B1'), .95)], DUR, exp=[(b(21), .95), (b(21, 2), .60), (b(22), .25)], ligado=.2, humano=12),
                             canta('chelosf', [(b(21), 4 * q, n_('F#2'), .9)], DUR, exp=[(b(21), .9), (b(21, 2), .5), (b(22), .1)], humano=13)), 0.0, 1.0), .8)
    lenta = [(b(22), 3 * q, n_('B1'), .7, False), (b(22, 3), q, n_('C#2'), .62, True), (b(23), 2 * q, n_('D2'), .68, True), (b(23, 2), 2 * q, n_('F#2'), .74, True),
             (b(24), 69.45 - b(24), n_('E2'), .72, True)]                                # el mi se queda: la nota siguiente no llega
    fondo = [(b(26.75) + 3.5 * q, b(28.25) - b(26.75) - 3.5 * q + .3, n_('B1'), .62, False)]
    x = canta('bajo', lenta + fondo, DUR, exp=[(b(22), .50), (b(23), .62), (b(24), .70), (b(25), .52), (69.4, .22), (71.5, .30), (73.4, .26), (74.2, 0)], ligado=.16, arco=2.4, humano=14, oscuro=.35)
    y = canta('chelo', [(t, d, h + 12 if h < 36 else h, v, *l) for t, d, h, v, *l in lenta], DUR, exp=[(b(22), .34), (b(24), .50), (b(25), .36), (69.4, .10)], ligado=.16, arco=2.6, humano=15, oscuro=.75)
    P['sur'] = (sitio(suma(x, .55 * y), .0, 1.05), .30)
    # la trompa de 1979, del revés
    reves = [[('E3', 1), ('F#3', 1), ('D3', 1), ('C#3', .5), ('B2', 3.0)]]
    P['trompa_vuelve'] = (sitio(SO.filtro(canta('trompa', linea(reves, b(26.75), oct=1, v=.70), DUR, exp=[(b(26.75), .42), (b(27, 1), .62), (b(27, 2), .56), (b(28.2), .16)], ligado=.08, empareja=.5, humano=16), 'low', 2400, 1), .22, .95), 1.1)
    # 1990: dos en la misma cuerda, uno entra detrás del otro
    dos = [[('G3', 1.5), ('F#3', .5), ('E3', 1), ('D3', 1), ('F#3', 3)]]
    P['dos1'] = (sitio(canta('chelo', linea(dos, b(28.25), v=.76), DUR, exp=[(b(28.25), .44), (b(29), .62), (b(30), .86)], ligado=.08, humano=17), .18, .82), .55)
    P['dos2'] = (sitio(canta('violas', linea([dos[0][:-1] + [('F#3', 1.2)]], b(28.75), v=.72), DUR, exp=[(b(28.75), .40), (b(29.4), .60), (b(30), .84)], ligado=.08, humano=18), -.22, .62), .55)
    x = suma(canta('chelosf', [(b(29.25), 3.1 * q, n_('A2'), .7)], DUR, exp=[(b(29.25), .05), (b(30), .95)], humano=19), canta('violines', [(b(29.25), 3.1 * q, n_('C#4'), .6)], DUR, exp=[(b(29.25), .02), (b(30), .8)], humano=20))
    P['sube'] = (sitio(x, .0, .55), .7)

    # ---- al sol: la segunda mitad, con todos. Y el octavo compás
    f = CANCION[4:]
    ex = [(b(30), .92), (b(30, 1.4), 1.0), (b(30, 3), .84), (b(31), .86), (b(31, 2), 1.0), (b(32), .95), (b(32, 1.5), .86), (b(32, 3.6), .70), (b(33), .84), (b(33, 1.2), .74), (88.2, .30), (89.4, 0)]
    f8 = f[:3] + [[('D3', 5.6)]]
    P['final_chelo'] = (sitio(canta('chelo', linea(f8, b(30), oct=1, v=.92), DUR, exp=ex, ligado=.09, humano=21), .0, 1.12), .6)
    P['final_abajo'] = (sitio(canta('chelosf', linea(f8, b(30), v=.80), DUR, exp=ex, ligado=.10, humano=22), .25, .60), .6)
    #        violas            violines          contrabajo       trompa
    arm = [(30, 0, 1.5, 'F#4', 'D5', 'D2', 'A3'), (30, 1.5, .5, 'E4', 'B4', 'E2', 'B3'), (30, 2, 1, 'D4', 'A4', 'F#2', 'D4'), (30, 3, 1, 'C#4', 'A4', 'A2', 'E4'),
           (31, 0, 2, 'D4', 'F#4', 'B1', 'F#4'), (31, 2, 2, 'B3', 'D5', 'G1', 'D4'), (32, 0, 1.5, 'A3', 'D5', 'A1', 'D4'), (32, 1.5, .5, 'A3', 'C#5', 'A1', 'C#4'), (32, 2, 2, 'G3', 'C#5', 'A1', 'E4'),
           (33, 0, 5.6, 'F#4', 'A4', 'D2', 'D4')]
    for col, ins, pan, g, hum in ((3, 'violas', -.38, .50, 23), (4, 'violines', -.10, .40, 24), (5, 'bajo', .34, .92, 25), (6, 'trompa', .16, .50, 26)):
        ns, ant = [], None
        for r in arm:
            t, d, h = b(r[0], r[1]), r[2] * q, n_(r[col])
            if ns and h == ant:                                               # la nota que se repite no se vuelve a atacar
                ns[-1][1] += d
            else:
                ns.append([t, d, h, .74, bool(ns)])
            ant = h
        e2 = [(t, v * (1 if t < b(33) else .8)) for t, v in ex]
        P['final_' + ins] = (sitio(canta(ins, [tuple(x) for x in ns], DUR, exp=e2, ligado=.12, humano=hum), pan, g), .7)
    ar = []
    for (c0, p0, ns) in ((30, 0, 'D3 A3 D4 F#4'), (30, 2, 'F#3 A3 D4 E4'), (31, 0, 'B2 F#3 B3 D4'), (31, 2, 'G2 D3 G3 B3'), (32, 0, 'A2 D3 F#3 A3'), (32, 2, 'A2 E3 G3 C#4'), (33, 0, 'D3 F#3 A3 D4'), (33, 2, 'F#4 A4 D5 F#5')):
        ar += [(b(c0, p0 + j * .5), n_(n), .52 - .05 * j) for j, n in enumerate(ns.split())]
    P['final_arpa'] = (sitio(puntea('arpa', ar, DUR), -.45, .75), .7)

    # ---- lo que suena sin ser música: pincel, linternas, viento, hielo, cuerda, esquís
    R = np.zeros((len(T), 2), F32)
    r = np.random.default_rng(1956)
    SO.pon(R, SO.pincel(1.15, 1, 420, 2400, .02, .5), .0, 1.0, .1)                          # la raya ocre
    for t0, d, g, p in ((GU.SOLO + .15, .8, .6, 0), (GU.SOLO + .9, .7, .5, .1), (GU.SOLO + 1.5, .8, .55, -.1), (b(12.35), .7, .45, .3), (b(12.6), .8, .45, -.3), (b(30), 1.6, .5, .4), (b(30.5), 1.5, .45, .1), (b(31), 1.5, .4, -.2)):
        SO.pon(R, SO.pincel(d, int(t0 * 10), 500, 2300, .05, .4), t0, g, p)
    SO.pon(R, SO.mosqueton(3), 9.72, .8, .15)
    SO.pon(R, SO.mosqueton(5), 12.42, .6, -.25)
    for k, t in enumerate((28.95, 29.55, 30.35, 31.0, 31.75, 32.4)):
        SO.pon(R, SO.hielo(k + 1), t, .55, .22 * (-1) ** k)
    for k in range(8):
        SO.pon(R, SO.canto(.62, 40 + k), b(19) + k * q - .06, .62, .62 * (-1) ** k)
    for k, t in enumerate((62.0, 63.35, 64.7, 73.7, 74.55, 75.35, 76.2, 76.95)):
        SO.pon(R, SO.hielo(20 + k, f=1700), t, .34, -.1 + .1 * (k % 3))
    P['cosas'] = (R, .35)
    vi = SO.viento([(0, .10), (6, .16), (13, .20), (15.6, .34), (17, .20), (25, .16), (33.0, .30), (41.4, .20), (41.8, .62), (45.2, .60), (45.7, .20), (49, .14), (54.0, .20), (55.2, .85), (57.2, .42), (62, .34), (65.6, .50), (69.4, .26), (73, .22), (78, .12), (84, .05), (88, 0)], DUR, seed=8)
    P['viento'] = (vi * .50, .2)
    # las linternas de las letras: un punto de arpa altísimo por cada puñado
    lu = [(float(t), n_(r.choice(['D6', 'F#6', 'A6', 'B6', 'E6', 'C#6'])), float(r.uniform(.10, .26))) for t in np.sort(r.uniform(.95, 2.5, 26))]
    P['luces'] = (sitio(puntea('arpa', lu, DUR, cae=.5), 0.1, .50), .9)
    return P


def mezcla(P, solo=None):
    n = int(DUR * SR)
    seco, envio = np.zeros((n, 2), F32), np.zeros((n, 2), F32)
    for k, (x, s) in P.items():
        if solo and k not in solo:
            continue
        x = x[:n]
        seco[:len(x)] += x
        envio[:len(x)] += x * s
    T = np.arange(n) / SR
    aire = np.interp(T, [0, GU.OTRO_LADO, GU.OTRO_LADO + 2.5, GU.SOL - .6, GU.SOL + .8, 99], [1, 1, .45, .45, 1.1, 1.1]).astype(F32)[:, None]     # en la cara sur la sala casi desaparece
    y = seco + SO.reverbera(SO.filtro(envio, 'high', 140), 2.3, .55, .022, 5) * .62 * aire
    return SO.filtro(y, 'high', 28)


if __name__ == '__main__':
    P = obra()
    y = mezcla(P)
    y = y[:int(GU.TOTAL * SR)]
    y[-int(.55 * SR):] *= np.linspace(1, 0, int(.55 * SR), dtype=F32)[:, None] ** 1.5
    L, _ = SO.sonoridad(y)
    y = y * 10 ** ((-16.0 - L) / 20)
    y, red = SO.limita(y, .84)
    L, M = SO.sonoridad(y)
    print(f'{L:.1f} LUFS · pico real {20 * np.log10(SO.pico_real(y)):.1f} dBTP · el limitador baja como mucho {20 * np.log10(red):.1f} dB')
    for k, (x, _) in P.items():
        a = np.sqrt((x ** 2).mean(1))
        v = np.nonzero(a > a.max() * .05)[0]
        e = x[v[0]:v[-1] + 1]
        print(f'{k:16s} {v[0] / SR:5.1f}–{v[-1] / SR:5.1f} s   rms {20 * np.log10(np.sqrt((e ** 2).mean()) + 1e-9):6.1f} dB   pico {np.abs(x).max():.2f}')
    if len(sys.argv) > 3:
        a, z = float(sys.argv[2]), float(sys.argv[3])
        y = y[int(a * SR):int(z * SR)].copy()
        k = int(.02 * SR)
        y[:k] *= np.linspace(0, 1, k, dtype=F32)[:, None]
        k = int(.6 * SR)
        y[-k:] *= np.linspace(1, 0, k, dtype=F32)[:, None]
    import soundfile as sf
    sf.write(sys.argv[1], y, SR, subtype='PCM_24')
