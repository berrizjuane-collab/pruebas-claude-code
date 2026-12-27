"""musica.py — «Sin salida al mar», la música. Todo se escribe aquí, desde cero.

    python3 musica.py salida.wav [desde hasta]

Un espejo. La orilla es un re (D4) que casi no deja de sonar: vidrio frotado, quieto. Encima, una melodía lenta. Debajo, la misma, del revés: si una sube una
tercera, la otra la baja. El modo es el dórico de re, el único que se lee igual hacia arriba que hacia abajo, y el compás es de 7 pulsos (2 + 3 + 2), que
también suena igual del derecho y del revés.

El reflejo va siempre con retraso: un compás entero en la orilla, cinco pulsos en 1964, y así hasta que al final las dos voces caen juntas.

La lista de los catorce es una escala: trece golpes de vidrio que bajan hacia la orilla, y el decimocuarto, que es la propia orilla, no se toca. En 1987 la escala
sube entera. En 1999 la voz de arriba se corta en la nota que tocaba; la de abajo la devuelve en 2016. En 2023 dos voces se reparten la subida y callan en la
decimotercera. La decimocuarta, el re más alto, no suena hasta el nombre de la montaña.
"""
import os
import sys
import time

import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt

import guion as G
import sonido as S
from sonido import F32, SR

EJE = 62                                                   # re central: la orilla
N = int(G.TOTAL * SR)
P = G.PULSO
hz = lambda n: 440.0 * 2 ** ((n - 69) / 12)
espejo = lambda n: 2 * EJE - n

# la frase: (nota, pulsos). None es silencio
A = [(69, 2), (74, 1), (76, 1), (77, 1), (76, 2)]
B = [(72, 2), (74, 2), (69, 1), (67, 2)]
C = [(69, 2), (72, 1), (74, 1), (76, 1), (79, 2)]
D = [(77, 1), (76, 1), (74, 3), (None, 2)]
BAJA = [84, 83, 81, 79, 77, 76, 74, 72, 71, 69, 67, 65, 64]                    # trece, y la que falta es el re
SUBE = [64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84, 86]                # las catorce


def pon(y, t, x, g=1.0, pan=0.0):
    """suma un sonido (mono o estéreo) en el segundo t"""
    i = int(round(t * SR))
    if x.ndim == 1:
        a = (pan + 1) * np.pi / 4
        x = np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2
    j0 = max(0, -i)
    n = min(len(x) - j0, len(y) - max(i, 0))
    if n > 0:
        y[max(i, 0):max(i, 0) + n] += (g * x[j0:j0 + n]).astype(F32)


def curva(pts, n=N):
    return np.interp(np.arange(n) / SR, [p[0] for p in pts], [p[1] for p in pts]).astype(F32)


def lento(r, n, f):
    """una curva al azar que se mueve a unas f veces por segundo, −1..1"""
    k = max(4, int(n / SR * f) + 4)
    x = np.interp(np.linspace(0, k - 3, n), np.arange(k), r.uniform(-1, 1, k))
    return x


# ---------------------------------------------------------------- los instrumentos
def frotado(r, nota, dur, vel=1.0, ataque=.32, suelta=1.1, oscuro=0.0, hincha=.35):
    """vidrio frotado con el dedo mojado: tarda en hablar, tiembla un poco y se apaga solo. → (n, 2)"""
    n = int((dur + suelta * 2.6) * SR)
    t = np.arange(n) / SR
    f = hz(nota)
    env = (1 - np.exp(-t / (ataque * .45))) ** 1.6
    u = np.clip(t / max(dur, .1), 0, 1)
    env *= (1 - hincha) + hincha * np.sin(np.pi * np.clip(u * .92 + .08, 0, 1)) ** .8
    env *= np.where(t < dur, 1, np.exp(-(t - dur) / (suelta * .42)))
    y = np.zeros((n, 2), F32)
    f0_, ph = r.uniform(0, 6.28), r.uniform(0, 6.28, 8)
    dv = lento(r, n, .7) * 2.2 - 14 * np.exp(-t / .07)
    for c in (0, 1):
        det = 2 ** ((dv + (c - .5) * .5 * np.sin(2 * np.pi * .21 * t + f0_)) / 1200)
        fa = 2 * np.pi * np.cumsum(f * det) / SR + f0_ + .35 * c
        tr = 1 + .055 * np.sin(2 * np.pi * (4.6 * t + .25 * lento(r, n, .5))) + .05 * lento(r, n, 3.0)
        x = np.zeros(n)
        for j, (k, a) in enumerate(((1, 1.0), (2, .20), (3, .115), (4, .042), (5, .024), (6.02, .010))):
            if f * k < 15000:
                x += a * (1 - oscuro) ** (k - 1) * np.sin(fa * k + ph[j]) * (env ** (1 + .22 * (k - 1)))
        ro = r.standard_normal(n)                                               # el roce del dedo
        ro = sosfilt(butter(1, (f * .985, f * 1.015), 'band', fs=SR, output='sos'), ro) * 1.8 + .30 * sosfilt(butter(2, (f * 1.9, min(f * 3.4, 18000)), 'band', fs=SR, output='sos'), ro)
        y[:, c] = (x * tr + ro * (.10 + .16 * np.exp(-t / .22))) * env
    return y * vel * .30


def tocado(r, nota, vel=1.0, dura=1.0, duro=.5):
    """un vaso golpeado con una maza de fieltro: modos de una copa, cada uno doble y batiendo"""
    n = int(min(6.5, 5.6 * dura) * SR)
    t = np.arange(n) / SR
    f = hz(nota)
    y = np.zeros((n, 2), F32)
    for k, a, T in ((1, 1.0, 5.2), (2.32, .34, 2.5), (4.25, .20, 1.25), (6.63, .085, .62), (9.38, .035, .32)):
        g = f * k
        if g > 16000:
            continue
        a = a * (duro * 1.7) ** (.55 * np.log2(k + 1e-9))
        T = T * dura * (440 / f) ** .30
        b, p0, p1 = .28 + .22 * r.random(), r.uniform(0, 6.28), r.uniform(0, 6.28)
        for c in (0, 1):
            y[:, c] += (a * np.exp(-6.9 * t / T) * (np.sin(2 * np.pi * g * t + p0 + .3 * c) + (.45 + .2 * c) * np.sin(2 * np.pi * (g + b * (1 + .4 * k)) * t + p1 + .8 * c))).astype(F32)
    e = 1 - np.exp(-t / .0016)
    q = r.standard_normal(int(.012 * SR)) * np.exp(-np.arange(int(.012 * SR)) / SR / .0022)
    y *= e[:, None]
    y[:len(q)] += (S.filtro(q, 'low', 3800, 2) * .16 * duro)[:, None]
    return y * vel * .17


def hondo(notas, dur=G.TOTAL):
    """la voz de abajo: piano con sordina, arpa y un violonchelo lejos, oídos desde dentro del agua. notas: [(t, dur, nota, fuerza)]"""
    pi = S.toca([(t, d * 1.02, n, 34 + 40 * v) for t, d, n, v in notas], 0, dur)
    ar = S.toca([(t, d * 1.10, n, 40 + 44 * v) for t, d, n, v in notas], 46, dur)
    ex = sorted(sum(([(t, .30), (t + .35 * d, .30 + .62 * v), (t + d * .92, .34)] for t, d, n, v in notas), []))
    ch = S.toca([(t, d * .985, n, 46 + 30 * v) for t, d, n, v in notas], 42, dur, ex)
    x = S.filtro(pi, 'low', 1500, 1) * 1.05 + S.filtro(ar, 'low', 1900, 1) * .80 + S.filtro(S.filtro(ch, 'low', 1250, 1), 'high', 95, 1) * .72
    # la refracción: el tono se dobla un poco, y no igual en los dos oídos
    n = len(x)
    t = np.arange(n) / SR
    o = np.zeros_like(x)
    for c, fa in ((0, 0.0), (1, 1.7)):
        de = .0042 + .0011 * np.sin(2 * np.pi * .31 * t + fa) + .0005 * np.sin(2 * np.pi * .83 * t + 2 * fa)
        o[:, c] = np.interp(t - de, t, x[:, c])
    return (.70 * x + .50 * o).astype(F32)


def gota(r, f0=900.0, vel=1.0, larga=1.0):
    """una burbuja que se cierra: el tono sube mientras se apaga"""
    n = int(.42 * larga * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + .85 * np.clip(t / .075, 0, 1.6))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (.036 * larga)) * (1 - np.exp(-t / .0012))
    x += .35 * np.sin(2 * np.pi * np.cumsum(f * 1.51) / SR + 1) * np.exp(-t / (.016 * larga)) * (1 - np.exp(-t / .0012))
    d = r.standard_normal(n) * np.exp(-t / .0022)
    return (x + .16 * S.filtro(d.astype(F32), 'high', 1800)).astype(F32) * vel * .5


def orillea(r, dur, vel=1.0):
    """el agua que llega a la grava y se retira: ruido a oleadas menudas, con burbujas"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros((n, 2), F32)
    for c in (0, 1):
        for f0, f1, a, v in ((230, 640, 1.0, .33), (640, 1700, .62, .45), (1700, 5200, .24, .62)):
            e = np.clip(.5 + .75 * lento(r, n, v * 2.2), 0, 1) ** 2.2
            y[:, c] += (sosfilt(butter(1, (f0, f1), 'band', fs=SR, output='sos'), r.standard_normal(n)) * a * e).astype(F32)
    y *= .16
    for _ in range(int(dur * 1.5)):
        q = gota(r, r.uniform(380, 1300), r.uniform(.05, .22), r.uniform(.6, 1.2))
        pon(y, r.uniform(0, dur), q, 1.0, r.uniform(-.8, .8))
    return y * vel


def brocha(r, dur, vel=1.0, f0=900.0, f1=2600.0, seca=.6):
    """una pincelada casi sin pintura: las cerdas rascan el grano del papel"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = t / dur
    w = r.standard_normal(n)
    a = sosfilt(butter(1, (f0 * .6, f0 * 1.9), 'band', fs=SR, output='sos'), w)
    b = sosfilt(butter(1, (f1 * .6, min(f1 * 2.0, 20000)), 'band', fs=SR, output='sos'), w)
    g = np.abs(sosfilt(butter(1, 55, 'low', fs=SR, output='sos'), r.standard_normal(n)))
    g = g / (g.mean() + 1e-9)
    e = np.clip(u / .10, 0, 1) ** .7 * (1 - u) ** .8
    return ((a * (1 - u) + b * (.35 + .65 * u)) * e * (1 - seca + seca * np.clip(g, 0, 2.2))).astype(F32) * vel * .55


def pisada(r, vel=1.0, dura=1.0):
    """una bota en nieve fría: crujido corto de muchos granos y un poco de peso"""
    n = int(.34 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for _ in range(int(46 * dura)):
        k = int((r.beta(1.4, 2.6) * .23) * SR)
        m = int(r.uniform(.002, .010) * SR)
        q = r.standard_normal(m) * np.hanning(m) * r.uniform(.3, 1)
        x[k:k + m] += q[:max(0, min(m, n - k))]
    x = sosfilt(butter(2, (900, 5200), 'band', fs=SR, output='sos'), x)
    x += .55 * np.sin(2 * np.pi * (74 - 60 * t) * t) * np.exp(-t / .045) * (1 - np.exp(-t / .004))
    return x.astype(F32) * vel * .42


def pezuna(r, vel=1.0):
    """un yak en la hierba: casi todo peso, y un poco de tallo que se dobla"""
    n = int(.26 * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * (62 - 40 * t) * t + .4) * np.exp(-t / .05) * (1 - np.exp(-t / .006))
    x += .30 * sosfilt(butter(1, (500, 2300), 'band', fs=SR, output='sos'), r.standard_normal(n)) * np.exp(-t / .04) * (1 - np.exp(-t / .010))
    return x.astype(F32) * vel * .55


def cencerro(r, vel=1.0, f=440.0):
    """la campana del yak: hierro batido, ronca y corta"""
    n = int(1.5 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k, a, T in ((1, 1.0, 1.05), (1.004, .5, .9), (1.58, .55, .62), (2.71, .40, .36), (3.86, .22, .21), (5.3, .12, .12)):
        x += a * np.sin(2 * np.pi * f * k * t + r.uniform(0, 6.28)) * np.exp(-6.9 * t / T)
    q = r.standard_normal(n) * np.exp(-t / .004)
    return ((x * (1 - np.exp(-t / .0008)) + .4 * q) * vel * .16).astype(F32)


def ahogo(r, dur, vel=1.0, f=210.0):
    """lo que se oye de un alud desde muy lejos y por dentro: un aire grave que crece, lo tapa todo y se queda sin nada"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros((n, 2), F32)
    e = np.clip(t / 1.05, 0, 1) ** 1.7 * np.exp(-np.maximum(t - 1.05, 0) / (dur * .23)) * np.clip((dur - t) / (.40 * dur), 0, 1) ** 1.5    # y se apaga del todo
    for c in (0, 1):
        w = r.standard_normal(n)
        a = sosfilt(butter(2, (38, f), 'band', fs=SR, output='sos'), w)
        b = sosfilt(butter(1, (f, f * 4.2), 'band', fs=SR, output='sos'), r.standard_normal(n)) * .34 * np.clip(t / .8, 0, 1) * np.exp(-np.maximum(t - .8, 0) / .8)
        y[:, c] = (a * 1.5 + b) * e
    return y * vel


def seda(r, dur, vel=1.0):
    """la khata que se levanta o se posa: un roce ancho y muy fino"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros((n, 2), F32)
    for c in (0, 1):
        w = sosfilt(butter(1, (2300, 8200), 'band', fs=SR, output='sos'), r.standard_normal(n))
        y[:, c] = w * np.sin(np.pi * t / dur) ** 1.5 * (.6 + .4 * np.clip(lento(r, n, 9), -1, 1))
    return y * vel * .20


def crujido(r, dur=1.6, vel=1.0):
    """el hielo que cede, muy hondo"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 58 * (1 + .5 * lento(r, n, 2.0) * np.exp(-t))
    x = np.zeros(n)
    fa = np.cumsum(f) / SR * (1 + .0)
    pul = (np.diff(np.floor(fa * 1.0 + .22 * lento(r, n, 5)), prepend=0) > 0).astype(float)
    x = sosfilt(butter(2, (110, 760), 'band', fs=SR, output='sos'), pul * r.uniform(.4, 1.0, n)) * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.2
    return (x * vel * 3.0).astype(F32)


# ---------------------------------------------------------------- la partitura
def frase(t0, notas, k=1.0):
    """→ [(t, dur, nota)] a partir del segundo t0; k estira los valores"""
    o, t = [], t0
    for n, d in notas:
        if n is not None:
            o.append((t, d * P * k, n))
        t += d * P * k
    return o


def compone():
    r = np.random.default_rng(1964)
    z = lambda: np.zeros((N, 2), F32)
    arr, vid, ori, leh, agu, cer, hum = z(), z(), z(), z(), z(), z(), z()        # voz de arriba, golpes de vidrio, orilla, voces, agua, cerca, sordo
    ab = []                                                                    # la voz de abajo: (t, dur, nota, fuerza)
    canta = lambda ns, v=1.0, pan=0.0, **k: [pon(arr, t, S.ancho(frotado(r, n, d * .96, v, **k), pan, 1.0)) for t, d, n in ns]
    refleja = lambda ns, lag, v=.6: ab.extend((t + lag * P, d, espejo(n), v) for t, d, n in ns)

    # --- la orilla: un re que respira
    dr = curva([(0, 0), (.25, .0), (1.2, .55), (5.4, .42), (6.0, .95), (8.6, .60), (11, .42), (19.4, .40), (20, .28), (27, .34), (33.6, .34), (36.3, .40), (36.5, .62), (41.8, .50), (42.4, .30), (48, .34), (55, .36), (62.9, .40),
                (63.1, .74), (66, .56), (70.5, .44), (72.4, .62), (75, .40), (82.6, .46), (83.3, .80), (85.4, .52), (87.2, .20), (88.05, 0), (88.3, 0)])
    q = np.zeros((N, 2), F32)
    for k, t in enumerate(np.arange(0, G.TOTAL, 5.6)):                         # el arco se cambia sin que se note
        pon(q, t - .5, frotado(r, EJE, 6.4, 1.0, ataque=1.6, suelta=1.5, hincha=.12, oscuro=.15))
    ori += q * dr[:, None]
    lo = np.zeros((N, 2), F32)
    for t in np.arange(0, G.TOTAL, 7.0):
        pon(lo, t - .4, frotado(r, EJE - 12, 7.8, .55, ataque=2.0, suelta=1.8, hincha=.10, oscuro=.0))
    ori += lo * (dr * curva([(0, .0), (6, .5), (9, .9), (36.4, .7), (36.8, .2), (48, .5), (63, .7), (63.4, .12), (71.4, .2), (76, .9), (88, 1)]))[:, None]

    # --- 1 · la lista: trece golpes que bajan hacia la orilla, y su espejo que sube
    for k, (t, n) in enumerate(zip(G.TACHA, BAJA)):
        v = .82 + .05 * (k < 2) - .012 * k
        pon(vid, t, S.ancho(tocado(r, n, v, .85, .55), -.62 + 1.24 * ((k * 5) % 13) / 12, .9))
        ab.append((t + .02, .62 if k < 7 else .34, espejo(n), .42))
        pon(cer, t - .06, brocha(r, .42 if k < 7 else .24, .30, r.uniform(700, 1100), r.uniform(2200, 3400)), 1.0, -.5 + 1.0 * ((k * 5) % 13) / 12)
    pon(cer, G.CATORCE - .10, brocha(r, .30, .10, 700, 1500), 1.0, .4)            # llega, y se queda en el aire
    pon(cer, .02, brocha(r, 1.0, .42, 500, 1900, .75), 1.0, -.2)                # la línea de la orilla
    # --- 2 · los pastos: el tema, y el agua que lo devuelve un compás después
    t2 = G.p(14)
    te = frase(t2, A + B)
    canta(te, .80, -.10)
    refleja(te[:5], 7, .62)
    for t in (t2 + 1.9, t2 + 3.35, t2 + 5.2, t2 + 6.65, t2 + 8.2, t2 + 9.35):
        pon(cer, t + r.normal(0, .06), cencerro(r, r.uniform(.45, .75), 440 * r.uniform(.995, 1.005)), 1.05, .38)
    for k, t in enumerate(np.arange(G.ANILLO, G.VUELCO - .3, .7)):                # bebe
        pon(agu, t + r.uniform(0, .05), gota(r, r.uniform(360, 520), .50 - .04 * k, 1.5), .9, .10)
        pon(agu, t + .16 + r.uniform(0, .1), gota(r, r.uniform(700, 1100), .22, 1.0), .9, .25)
    # --- el vuelco
    pon(cer, G.VUELCO - .55, S.ancho(np.stack([brocha(r, 1.5, .55, 420, 3000, .4)] * 2, 1), 0, 1), 1.0)
    # --- 3 · los diez: el reflejo, a cinco pulsos
    t3 = G.p(28)
    te = frase(t3, C + [(77, 1), (76, 1), (74, 2)])
    canta(te, .84, -.10)
    refleja(te[:6], 5, .62)
    for k in range(6):                                                         # un paso cada dos pulsos; diez pares de botas no caen a la vez
        for j in range(10):
            t = t3 + (2 * k) * P + r.normal(.03, .055) + .02 * j
            if t < G.p(39):
                pon(cer, t, pisada(r, r.uniform(.20, .42)), .62, -.75 + 1.5 * j / 9)
    # --- 4 · el peine: la escala entera, una nota por cumbre
    pon(cer, G.p(38.55), brocha(r, .75, .42, 600, 2600, .9), 1.0, 0)
    for k in range(14):
        pon(cer, G.p(38.75) + .030 * k, gota(r, 1500 + 60 * k, .10, .3), 1.0, -.8 + 1.6 * k / 13)
    for k, (t, n) in enumerate(zip(G.PUAS, SUBE)):
        u = k / 13
        pon(vid, t, S.ancho(tocado(r, n, .60 + .34 * u, .9 + .3 * (k == 13), .5), -.72 + 1.44 * u, .9))
        ab.append((t + .02, .5 if k < 13 else 2.2, max(espejo(n), 38), .40 + .16 * u))
        if k:                                                                  # un pie en cada púa: uno de Kukuczka, uno de Hajzer
            x = (1772, 1618)[k % 2] - 95.2 * max(32.2 - t, 0)
            pon(cer, t, pisada(r, (.50, .42)[k % 2]), .60, x / 960 - 1)
    for t, x in ((32.63, 1772), (32.98, 1618)):                                 # y juntan los pies
        pon(cer, t, pisada(r, .30), .60, x / 960 - 1)
    canta([(G.PUAS[13], 1.6, 74)], .40, .2)
    # --- 5 · 1999: la frase se corta en la nota que tocaba
    t5 = G.p(48)
    te = frase(t5, C)[:3]
    canta(te, .92, -.08)
    refleja(te[:1], 2, .55)
    pon(cer, t5 + .02, brocha(r, 1.05, .30, 520, 2500, .75), 1.0, .45)           # la última púa crece hasta ser la cara sur
    pon(cer, t5 + .30, brocha(r, 1.00, .20, 900, 3200, .85), 1.0, -.35)
    # corte seco de lo que quedaba sonando arriba
    c0 = int(G.ALUD * SR)
    f = np.exp(-np.arange(N - c0) / SR / .035).astype(F32)[:, None]
    arr[c0:] *= f
    vid[c0:] *= f
    pon(hum, G.ALUD - .55, ahogo(r, 6.2, .85))
    pon(cer, 38.20, brocha(r, .85, .11, 700, 1900, .8), 1.0, .56)               # el que vuelve, a pincel
    for k, t in enumerate([40.93, 41.40] + [42.30 + .9 * j for j in range(6)]):    # y se va: lo único que se mueve en todo el blanco
        pon(cer, t, pisada(r, .46 * .84 ** k), .62, min(.56 + .055 * max(k - 1, 0), .95))
    # --- 6 · la espera: un año, una gota; la frase de abajo va y vuelve por el mismo camino
    pal = [50, 48, 45, 43, 41, 43, 45, 48, 50]                                 # nueve pulsos: baja, toca fondo en el pliegue del film y sube
    for k, n in enumerate(pal):
        ab.append((G.p(60 + k), P * 1.02, n, .40 + .12 * (k == 4)))
    for k, t in enumerate(G.ANOS):
        h = abs(k - 8.5) / 8.5
        pon(agu, t, gota(r, 470 + 330 * h + 35 * (k % 2), .62, 1.5), .95, -.6 + 1.2 * k / 17)
    for t in (42.9, 44.6, 46.7):
        pon(hum, t, crujido(r, 1.8, .5), .5, r.uniform(-.4, .4))
    # --- 7 · 2016: el agua devuelve el trozo que faltaba, y ya no del revés
    t7 = G.p(70)
    for t, d, n in frase(t7, [(52, 1), (55, 2), (53, 1), (52, 1), (50, 4)]):
        ab.append((t, d, n, .92))
    pon(cer, 48.22, brocha(r, .80, .24, 1500, 900, .8), 1.0, -.45)               # la tinta del último año se levanta
    pon(cer, 48.42, brocha(r, 1.35, .26, 520, 2700, .75), 1.0, .15)              # y con ella vuelve la montaña
    for k, t in enumerate((49.35, 49.68, 50.05, 50.38, 50.75, 51.08, 51.53, 51.86)):    # los dos que llegan; y se paran
        pon(cer, t, pisada(r, .52 - .035 * k), .60, (.08, .23)[k % 2])
    canta([(G.p(76), 2.6, 69)], .28, -.1, ataque=.9)                             # muy lejos, arriba, contesta el la
    # --- 8 · 2023: la noche sube desde la orilla y dos voces se reparten la escala
    pon(cer, 55.36, S.ancho(np.stack([brocha(r, 1.5, .24, 360, 1100, .5)] * 2, 1), 0, 1), 1.0)
    for k, (t, n) in enumerate(zip(G.SUBEN, SUBE)):
        d = (G.SUBEN[k + 1] - t if k < 12 else G.CORTE - t)
        pan = -.55 if k % 2 == 0 else .55
        pon(arr, t, S.ancho(frotado(r, n, max(d * 1.25, .22), .62 + .028 * k, ataque=min(.30, d * .5), suelta=.55), pan, .8))
        if k < 7 or k % 2 == 0:
            pon(vid, t, S.ancho(tocado(r, n, .26 + .02 * k, .6, .45), pan, .8))
        ab.append((t + .02, max(d, .2), max(espejo(n), 40), .34))
    c0 = int(G.CORTE * SR)
    f = np.exp(-np.arange(N - c0) / SR / .035).astype(F32)[:, None]
    arr[c0:] *= f
    vid[c0:] *= f
    for t, v in zip(G.ALUDES, (.62, .50)):                                       # dos trazos, dos ahogos: ni un estruendo
        pon(hum, t - .55, ahogo(r, 4.6, v, 180))
        pon(cer, t - .30, brocha(r, 1.7, .20, 300, 900, .5), 1.0, 0)
    # --- 9 · la khata: las dos voces, por fin a la vez, abriéndose desde la orilla
    for k in range(9):                                                         # las luces se hacen hilo
        pon(arr, G.HILOS + .10 * k + r.uniform(0, .5), S.ancho(frotado(r, (74, 81, 86, 69)[k % 4], 1.6, .085, ataque=.8, suelta=1.6), r.uniform(-.8, .8), 1))
    t9 = G.p(105)
    te = frase(t9, [(69, 2), (74, 2), (76, 1), (77, 1), (76, 1)] + [(76, 2), (79, 1), (81, 2), (84, 2)])
    canta(te, .86, -.05, suelta=1.4)
    refleja(te, 0, .74)
    for n, v, a in ((86, .74, .5), (74, .62, .5), (62, .40, .8), (81, .20, 1.0)):                # la decimocuarta
        pon(arr, G.FINAL, frotado(r, n, 2.5, v, ataque=a, suelta=2.0, hincha=.2))
    pon(vid, G.FINAL, S.ancho(tocado(r, 86, .80, 1.2, .5), .12, 1))
    pon(vid, G.FINAL + .02, S.ancho(tocado(r, 74, .55, 1.2, .4), -.12, 1))
    ab += [(G.FINAL, 4.3, 38, .92), (G.FINAL, 4.3, 50, .62), (G.FINAL, 4.3, 57, .40)]
    pon(cer, 72.30, S.ancho(np.stack([brocha(r, 1.7, .13, 420, 1300, .6)] * 2, 1), 0, 1), 1.0)    # la noche y ella, a pincel
    pon(cer, 74.30, seda(r, .9, .20))                                           # la línea pesa: era una seda
    pon(cer, 75.45, seda(r, 1.9, .55))
    pon(cer, 78.95, seda(r, 1.8, .45))
    pon(cer, 79.96, brocha(r, 1.35, .30, 700, 2900, .75), 1.0, -.30)             # la ropa se le va en pinceladas, y amanece
    pon(cer, 80.10, brocha(r, 1.30, .24, 1000, 3400, .8), 1.0, .35)
    for k in range(16):                                                        # la montaña se pone de pie: cerdas que suben, cada vez más juntas, hasta el acorde
        u = (k / 15) ** .72
        pon(cer, 81.02 + 2.10 * u, brocha(r, .46 - .20 * u, .10 + .13 * u, 420 + 900 * u, 1500 + 2600 * u, .8), 1.0, (-.75 + 1.5 * ((k * 7) % 16) / 15) * (1 - u * .9))
    x = lambda t, x0: ((x0 + .381 * .978 * 105 * max(t - 81.75, 0)) / 960) - 1       # dónde va cada uno en ese momento
    for t in np.arange(82.325, 87.2, .875):                                      # se van andando: ella
        pon(cer, t, pisada(r, .20 - .012 * (t - 82), .6), .5, x(t, 1140))
    for a, x0, v in ((82.075, 842, .22), (81.75, 506, .16)):                      # y los dos yaks, a cuatro patas
        for t in np.arange(a, 87.2, .525):
            pon(cer, t, pezuna(r, v), .5, x(t, x0))
    for t, v in ((82.66, .30), (84.76, .52), (85.81, .44), (86.86, .28)):        # el cencerro, cuando la cabeza llega abajo
        pon(cer, t, cencerro(r, v), 1.0, x(t, 960))

    # --- las voces graves, muy lejos
    vo = S.toca([(G.p(21), 4.9, 50, 58), (G.p(21), 4.9, 45, 52), (G.p(28), 4.6, 48, 58), (G.p(28), 4.6, 43, 50), (G.p(34), 3.3, 50, 56), (G.p(34), 3.3, 45, 50),
                 (G.p(60), 3.1, 50, 58), (G.p(64), 3.1, 41, 60), (G.p(64), 3.1, 48, 52), (G.p(75), 3.2, 50, 58), (G.p(75), 3.2, 45, 54),
                 (G.p(112), 2.7, 48, 60), (G.p(112), 2.7, 45, 58), (G.p(116), 2.0, 40, 62), (G.p(116), 2.0, 48, 58), (G.FINAL, 3.9, 50, 70), (G.FINAL, 3.9, 57, 60), (G.FINAL, 3.9, 38, 66)], 53, G.TOTAL)
    leh += S.filtro(vo, 'low', 950, 1)
    # --- el agua y el aire
    la = orillea(r, G.TOTAL)
    agu += la * curva([(0, 0), (1.0, .55), (9.8, .75), (19.3, .80), (20.2, .22), (33.0, .20), (36.4, .30), (36.8, 0), (48.3, .04), (55.3, .12), (62.9, .12), (63.1, 0), (71.4, 0), (74.5, .14), (80, .62), (85.5, .66), (88.0, 0), (88.2, 0)])[:, None]
    ai = S.viento([(0, 0), (9.8, .05), (13, .10), (20, .30), (27.3, .30), (33.6, .34), (36.3, .46), (36.6, .02), (48.3, .16), (55, .15), (56.5, .10), (62.9, .16), (63.1, .02), (71.4, .0), (80, .10), (85, .10), (88, 0)], G.TOTAL)
    hum += ai * .55
    return arr, vid, ori, leh, agu, cer, hum, ab


def pistas():
    arr, vid, ori, leh, agu, cer, hum, ab = compone()
    baj = hondo(ab)
    aire = (3.4, .95, .022, 11)                                                # la sala de arriba, clara
    fondo = (5.2, .22, .040, 12)                                               # la de abajo, honda y oscura
    b = S.filtro(baj, 'high', 34, 1)
    b = b + 1.1 * S.filtro(b, 'high', 420, 1)                                   # que el reflejo se oiga también en un altavoz pequeño
    return dict(arriba=.80 * arr + S.reverbera(arr, *aire) * .62,
                vidrio=.74 * vid + S.reverbera(vid, *aire) * .58,
                orilla=.50 * ori + S.reverbera(ori, *aire) * .32,
                abajo=2.60 * b + S.filtro(S.reverbera(b, *fondo), 'low', 2600, 1) * 1.70,
                voces=.10 * leh + S.reverbera(leh, *fondo) * .92,
                agua=.72 * agu + S.reverbera(agu, 2.6, .5, .015, 13) * .46,
                cerca=.80 * cer + S.reverbera(cer, 1.6, .7, .010, 14) * .40,
                sordo=.36 * hum + S.reverbera(hum, *fondo) * .15)


def mezcla():
    return sum(pistas().values())


def maestro(y):
    """ecualiza, aprieta un poco lo que sobresale y deja la pieza en −16 LUFS. Los silencios se quedan en silencio"""
    y = S.filtro(y, 'high', 28, 2)
    y = y + .20 * S.filtro(y, 'high', 5200, 1) - .12 * sosfiltfilt(butter(1, (230, 420), 'band', fs=SR, output='sos'), y, axis=0).astype(F32)
    e = np.sqrt(np.maximum(sosfiltfilt(butter(1, 2.0, 'low', fs=SR, output='sos'), (y ** 2).mean(1)), 0)) + 1e-6
    u = np.percentile(e, 82)
    y = y * (np.maximum(e / u, 1) ** -.34)[:, None].astype(F32)
    g = 1.0
    for _ in range(3):
        L, _ = S.sonoridad(y)
        y, m = S.limita(y * 10 ** ((-16.0 - L) / 20), .83)
        g = min(g, m)
    n = int(.012 * SR)
    y[:n] *= np.linspace(0, 1, n)[:, None]
    n = int(.20 * SR)
    y[-n:] *= (np.linspace(1, 0, n) ** 1.5)[:, None]
    return y.astype(F32), g


if __name__ == '__main__':
    import soundfile as sf
    i = time.time()
    y, g = maestro(mezcla())
    L, _ = S.sonoridad(y)
    if len(sys.argv) > 3:
        a, b = (int(float(v) * SR) for v in sys.argv[2:4])
        z = y[a:b].copy()
        n = int(.05 * SR)
        z[:n] *= np.linspace(0, 1, n)[:, None]
        n = int(1.2 * SR)
        z[-n:] *= (np.linspace(1, 0, n) ** 1.5)[:, None]
        sf.write(sys.argv[1], z, SR, 'PCM_24')
    else:
        sf.write(sys.argv[1], y, SR, 'PCM_24')
    print(f'{len(y) / SR:.2f} s · {L:.1f} LUFS · pico real {20 * np.log10(S.pico_real(y)):.1f} dBTP · el limitador baja como mucho {-20 * np.log10(g):.1f} dB · {time.time() - i:.0f} s')
