"""musica.py — música que se desnuda. Fragmento de la propuesta: el cuento, las pérdidas y la noche.

    python3 musica.py ../propuesta/musica_fragmento.wav

La idea es una resta. Un laúd repite un giro de diez notas en compás de 10/8 (3+2+2+3), en sol lidio: suena a cuento por su
do sostenido, la nota «encantada». Cada pérdida arranca un instrumento y, a la vez, una nota del giro: primero ese do sostenido,
después el si —la tercera, que daba el color—, después el mi. Al final quedan quintas desnudas y una sola línea.
Cuando ya no hay nada, una segunda voz canta por debajo de lo audible justo la nota que la montaña había quitado: el si.

Partitura original. No cita ni imita ninguna pieza; del Karakórum toma solo el timbre pulsado, el tambor de marco y el compás impar.
El laúd, el tambor, el cristal, la voz y el pincel son síntesis propia; el resto suena con MuseScore_General (MIT).
"""
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.signal import lfilter

import sonido as S

E = 0.27                                                   # la corchea, en segundos
C = 10 * E
NOTA = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
n_ = lambda s: 12 * (int(s[-1]) + 1) + NOTA[s[0]] + s.count('#')
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
R = np.random.default_rng(1953)

GIRO = ['G3', 'D4', 'E4', 'B4', 'A4', 'C#5', 'B4', 'A4', 'E4', 'D4']
ACENTO = [1.0, .62, .66, .86, .64, .92, .66, .84, .62, .66]
#        compás: (qué se va, notas que el giro pierde)
PERDIDAS = {5: ('el valle', {'C#5'}), 6: ('los compañeros', {'C#5', 'B4'}), 7: ('la tienda', {'C#5', 'B4', 'E4'}), 8: ('la cuerda', {'C#5', 'B4', 'E4', 'G3'})}
FIN = 17.6 * C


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
        a[i:j] = np.maximum(a[i:j], v * np.clip(u / 0.55, 0, 1) ** 1.5 * np.clip((d - u) / 0.9, 0, 1) ** 1.3)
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


# ---------------------------------------------------------------- la partitura
#              programa GM, dB, paneo, anchura, paso alto, sala
MUESTRAS = dict(flauta=(73, -3.0, 0.20, 0.6, 220, 1.2), arpa=(46, 3.0, 0.30, 0.9, 70, 1.0), cuerdas=(48, -2.5, -0.10, 1.1, 130, 1.1), chelos=(42, 1.0, -0.22, 0.7, 60, 0.9), linea=(41, 5.0, -0.06, 0.5, 120, 1.5))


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

    # el giro del laúd: entero en el cuento, y con una nota menos en cada pérdida
    for c in range(0, 10):
        fuera = set()
        for k in PERDIDAS:
            if c >= k:
                fuera = PERDIDAS[k][1]
        for i, (m, a) in enumerate(zip(GIRO, ACENTO)):
            if m in fuera or (c == 9 and i not in (1, 7)):
                continue
            lento = 0.05 * i if c == 9 else 0.0
            P['laud'].append(((c * 10 + i) * E + lento, 2.4, n_(m), a * (0.62 + 0.05 * min(c, 4)) * (1 if c < 8 else 0.85)))
    # el tambor de marco, de puntillas: 3+2+2+3
    for c in range(1, 5):
        for i, g, v in ((0, 'd', .62), (3, 't', .30), (5, 'd', .42), (7, 't', .34), (9, 't', .18)):
            P['tambor'].append(((c * 10 + i) * E, g, v * (0.7 + 0.1 * c)))
    # el cristal: contesta al do sostenido, arriba
    for c, l in ((0, ((5, 'C#7'),)), (1, ((5, 'C#7'), (7, 'A6'))), (2, ((3, 'B6'), (5, 'C#7'), (8, 'E7'))), (3, ((2, 'D7'), (5, 'C#7'), (7, 'B6'), (9, 'F#6'))), (4, ((0, 'G6'), (3, 'B6'), (5, 'C#7'), (6, 'E7'), (7, 'F#7')))):
        for i, m in l:
            P['cristal'].append(((c * 10 + i) * E, n_(m), 0.55 + 0.06 * c))
    # el cuento
    pon('flauta', 1, 'D5:3 E5:2 F#5:2 E5:3 C#5:5 D5:2 B4:3 G5:3 F#5:2 E5:2 C#5:3 D5:7 A4:3', 74, 1.02)
    pon('flauta', 5, 'B4:5 A4:2 E5:3', 66, 1.02)                                 # todavía canta en la primera pérdida; en la segunda ya no
    X['flauta'] += [(C, .45), (2 * C, .75), (3.3 * C, .95), (5 * C, .8), (5.9 * C, .35)]
    for c, (b, ar, cu) in enumerate((('G2', 'G2:3 D3:2 A3:2 B3:3', 'B3+D4'), ('A2', 'A2:3 E3:2 C#4:2 E4:3', 'C#4+E4'), ('E2', 'E2:3 B2:2 G3:2 B3:3', 'B3+E4+G4'), ('A2', 'A2:3 E3:2 A3:2 C#4:3', 'A3+C#4+F#4')), 1):
        pon('arpa', c, ar, 60 + 3 * c, 2.2)
        pon('chelos', c, f'{b}:10', 62)
        pon('cuerdas', c, f'{cu}:10', 54 + 3 * c, 1.04)
    pon('arpa', 5, 'G2:3 D3:2 B3:2 E4:3', 66, 2.2), pon('arpa', 6, 'E2:3 B2:2 G3:5', 60, 2.0)
    pon('chelos', 5, 'G2:10', 62), pon('chelos', 6, 'E2:10', 58), pon('chelos', 7, 'D2:10', 54)
    pon('cuerdas', 5, 'B3+D4+G4:10', 60, 1.0), pon('cuerdas', 6, 'G3+D4+E4:10', 54, 1.0)
    X['cuerdas'] += [(C, .15), (3 * C, .55), (4.9 * C, .85), (6 * C, .6), (6.9 * C, .25)]
    X['chelos'] += [(C, .4), (4.8 * C, .8), (7 * C, .55), (7.95 * C, .2)]
    # la noche: una sola línea, sobre lo que quedó del giro (la, sol, mi, re)
    pon('linea', 10, 'A4:5 G4:2 E4:3 D4:9 _:1 E4:3 G4:2 A4:5 D5:5 A4:5 G4:5 E4:2 D4:3 D4:3 E4:2 G4:13', 70, 1.02)
    X['linea'] += [(9.9 * C, .25), (10.3 * C, .72), (11 * C, .62), (11.8 * C, .28), (12 * C, .35), (12.8 * C, .7), (13.2 * C, .80), (14 * C, .66), (15 * C, .5), (15.6 * C, .62), (16.3 * C, .4), (16.9 * C, .0), (18 * C, 0)]
    # y otra, apenas: la nota que faltaba
    voz = [(13.5 * C, 5 * E, n_('F#4'), .55), (14 * C, 5 * E, n_('B3'), .75), (14.5 * C, 5 * E, n_('C#4'), .7), (15 * C, 5 * E, n_('B3'), .85), (15.5 * C, 19 * E, n_('B3'), 1.0)]
    return P, X, voz


def mezcla(log=print):
    P, X, voz = partitura()
    n = int(FIN * S.SR)
    seco, env = np.zeros((n, 2), S.F32), np.zeros((n, 2), S.F32)
    pistas = {}
    with ThreadPoolExecutor(4) as ex:
        fs = {k: ex.submit(S.toca, P[k], MUESTRAS[k][0], FIN, X[k] or None) for k in MUESTRAS}
        fs['laud'] = ex.submit(laud, P['laud'], FIN)
        fs['tambor'], fs['cristal'] = ex.submit(tambor, P['tambor'], FIN), ex.submit(cristal, P['cristal'], FIN)
        fs['voz'] = ex.submit(boca_cerrada, voz, FIN)
        fs['pincel'] = ex.submit(pincel, [(k * C - 0.16, 0.85, 0.20 - 0.015 * i) for i, k in enumerate((*PERDIDAS, 9))], FIN)
        fs['viento'] = ex.submit(S.viento, [(0, 0), (7 * C, 0), (9 * C, .20), (10 * C, .34), (13 * C, .22), (15.4 * C, .10), (17 * C, .06), (FIN, 0)], FIN)
        q = {k: f.result() for k, f in fs.items()}
    ruta = dict({k: v[1:] for k, v in MUESTRAS.items()}, laud=(-7.5, -0.10, 0.8, 70, 0.8), tambor=(-9.5, 0.05, 0.8, 38, 0.6), cristal=(-15.0, 0.30, 1.2, 500, 1.7),
                voz=(-13.0, 0.24, 0.8, 110, 1.3), pincel=(-6.0, 0.0, 1.0, 900, 0.7), viento=(-10.0, 0.0, 1.2, 140, 0.4))
    for k, x in q.items():
        db, pan, w, hp, s = ruta[k]
        y = S.ancho(S.filtro(x[:n], 'high', hp), pan, w) * 10 ** (db / 20)
        pistas[k] = y
        seco += y
        env += y * s
    y = seco + 0.34 * S.reverbera(S.filtro(env, 'high', 170), 3.1, 0.85, 0.024, 8126)
    y = S.filtro(y, 'high', 28)
    t = np.arange(n) / S.SR
    y *= (np.clip(t / 0.02, 0, 1) * np.cos(np.pi / 2 * np.clip((t - (FIN - 1.6)) / 1.55, 0, 1)) ** 1.5)[:, None]
    y = y * 10 ** ((-17.0 - S.sonoridad(y)[0]) / 20)
    y, red = S.limita(y)
    l, L = S.sonoridad(y)
    log(f'mezcla: {l:.1f} LUFS · pico real {20 * np.log10(S.pico_real(y)):.1f} dBTP · el limitador quita como mucho {-20 * np.log10(red):.1f} dB · {len(y) / S.SR:.1f} s')
    for c in range(0, 17):
        i, j = int(c * C * S.SR), int((c + 1) * C * S.SR)
        niv = {k: 20 * np.log10(np.sqrt((v[i:j] ** 2).mean()) + 1e-7) for k, v in pistas.items()}
        log(f'  compás {c:2d}  {c * C:5.1f} s  {10 * np.log10((10 ** (L[int(c * C * 10):int((c + 1) * C * 10)] / 10)).mean()):6.1f} LUFS  ' + ' '.join(f'{k[:5]}{v:5.0f}' for k, v in niv.items() if v > -75) + ('   ← se va ' + PERDIDAS[c][0] if c in PERDIDAS else ''))
    return y, pistas


if __name__ == '__main__':
    import soundfile as sf
    y, _ = mezcla()
    sf.write(sys.argv[1], y, S.SR, subtype='PCM_24')
