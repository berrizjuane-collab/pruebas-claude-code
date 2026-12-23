"""musica.py — partitura, síntesis y mezcla originales de «La ofrenda», sobre los tiempos de guion.py.

    python3 musica.py SALIDA.wav [--pistas]

Ideas
  · La unidad no es el compás, es la respiración: 6 s junto al mar, 5 en el campo base, 1,2 a 8 000 m. Y luego, ninguna.
  · Un motivo de tres notas (la–re–¿?) acompaña cada ofrenda. La tercera nota es distinta cada vez. En la foto de Ruth no suena.
    En el lápiz de Nima es fa sostenido, que no había sonado en toda la obra, y de él sale el amanecer en re mayor.
  · El bordón pierde armónicos con la altitud, como el pincel pierde cerdas, y los recupera todos al final.
  · Los tres nombres caen en tres contra las dos respiraciones de la escena.
  · Termina en una inspiración que no se suelta: llegar es la mitad del camino.
Bordón, respiración, tambor, bronces, hielo y alud son síntesis propia; cuerdas, trompas y celesta, MuseScore_General (MIT) con
FluidSynth. No hay voces ni se cita música ritual.
"""
import hashlib
import os
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, lfilter, resample_poly, sosfilt

from guion import DURACION, T

SR = 48000
N = int(round(DURACION * SR))
TT = np.arange(N) / SR
AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(AQUI, 'cache', 'mus')
SF = next((f for f in ('/usr/share/sounds/sf3/MuseScore_General_Full.sf3', '/usr/share/sounds/sf3/MuseScore_General.sf3') if os.path.exists(f)), None)
t0 = {k: v[0] for k, v in T.items()}
RESP = [r for k in T for r in T[k][2] if k != 'lapiz']                 # (inicio, duración) de cada respiración
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
db = lambda x: 10 ** (np.asarray(x, float) / 20)


def curva(*p):
    return np.interp(TT, [q[0] for q in p], [q[1] for q in p])


def suave(a, b, t):
    x = np.clip((t - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def filtro(x, tipo, f, orden=2):
    return sosfilt(butter(orden, f, tipo, fs=SR, output='sos'), x, axis=0)


def pon(y, t, x, g=1.0, pan=0.0):
    """suma x (mono o estéreo) en el instante t"""
    i = int(round(t * SR))
    x = x[:max(0, len(y) - i)]
    if x.ndim == 1:
        a = (pan + 1) * np.pi / 4
        x = x[:, None] * np.array([np.cos(a), np.sin(a)]) * 1.414
    y[i:i + len(x)] += g * x


# ---------------------------------------------------------------- la respiración
def aliento():
    """0 vacío → 1 lleno. Se inspira en el 42 % del ciclo y se suelta en el resto"""
    y = np.zeros(N)
    for a, d in RESP:
        m = (TT >= a) & (TT < a + d)
        u = (TT[m] - a) / d
        y[m] = np.where(u < 0.42, np.sin(np.pi / 2 * u / 0.42) ** 2, np.cos(np.pi / 2 * (u - 0.42) / 0.58) ** 1.6)
    return y


def soplo():
    """el aire: ruido con la forma de una boca; inspirar es más agudo que espirar, y arriba se jadea"""
    r = np.random.default_rng(8848)
    y = np.zeros((N, 2))
    for k, (a, d) in enumerate(RESP):
        if a >= t0['nieve'] - 0.01 and a < t0['nieve'] + 2.9:          # bajo la nieve no se respira
            continue
        fin = a >= t0['volver'] + 4.9
        cerca = np.interp(a, [0, 26, 53, 63.5, 70, 81, 86], [0.35, 0.40, 0.55, 0.8, 1.0, 0.45, 1.0])
        for tipo, u0, u1 in (('in', 0.0, 0.44), ('ex', 0.45, 1.0)):
            if fin and tipo == 'ex':                                   # la última no se suelta
                continue
            n = int((u1 - u0) * d * SR)
            u = np.arange(n) / n
            x = r.standard_normal((n, 2)) * 0.35 + r.standard_normal((n, 1)) * 0.8
            F = ((780, 1500), (1700, 2900), (3400, 5200)) if tipo == 'in' else ((330, 720), (1000, 1600), (2300, 3300))
            s = sum(g * filtro(x, 'band', f) for f, g in zip(F, (1.0, 0.75, 0.32)))
            e = np.sin(np.pi * u ** (0.75 if tipo == 'in' else 0.5)) ** 1.4
            if tipo == 'in':
                e = e * (0.6 + 0.6 * u)
            pon(y, a + u0 * d, s * e[:, None], cerca * (0.85 if tipo == 'in' else 0.7))
    return y


# ---------------------------------------------------------------- síntesis
def bordon(B):
    """re grave de cuerda frotada muy larga: cada armónico late por su cuenta; `corte` dice cuántos quedan"""
    r = np.random.default_rng(1953)
    f0 = hz(26)
    corte = curva((0, 14), (6, 20), (10, 12), (13.4, 30), (14, 18), (26, 22), (36, 18), (44.4, 30), (44.6, 4), (47.5, 5), (50, 16), (53.5, 13), (63.5, 12),
                  (71.3, 3), (72.5, 1), (79, 1), (81.2, 34), (85, 26), (88, 8), (DURACION, 4))
    niv = curva((0, 0.0), (0.25, 0.9), (6, 0.85), (13.2, 1.1), (14, 0.72), (26, 0.8), (36, 0.85), (44.4, 1.05), (44.7, 0.8), (53.5, 0.62), (63.5, 0.60), (70, 0.35), (71.5, 0.10),
                (72.4, 0.0), (79.6, 0.0), (81.1, 1.05), (85.5, 0.85), (87.6, 0.35), (DURACION, 0.0))
    y = np.zeros((N, 2))
    for h in range(1, 37):
        peso = h ** -0.92 * (1.25 if h in (2, 3, 4, 6) else 1.0) * (0.55 if h % 7 == 0 else 1.0)
        viva = np.clip(corte - h + 1, 0, 1)
        if not viva.any():
            continue
        late = 1 + 0.38 * np.sin(2 * np.pi * r.uniform(0.05, 0.19) * TT + r.uniform(0, 6.3)) * np.sin(2 * np.pi * r.uniform(0.02, 0.07) * TT + r.uniform(0, 6.3))
        for c in (0, 1):
            fase = 2 * np.pi * f0 * h * (1 + r.normal(0, 0.00045)) * TT + r.uniform(0, 6.3) + 0.25 * h ** 0.5 * np.sin(2 * np.pi * (0.11 + 0.02 * c) * TT)
            y[:, c] += peso * viva * late * np.sin(fase)
    y *= (niv * (0.62 + 0.38 * np.roll(B, int(0.12 * SR))))[:, None]
    return np.tanh(0.42 * y) / 0.42


def tambor(f=46.0, dur=2.6, golpe=1.0, seed=0):
    """parche grande: modos de membrana, el tono cae al principio, y un poco de maza"""
    r = np.random.default_rng(seed)
    t = np.arange(int(dur * SR)) / SR
    fase = 2 * np.pi * f * (t + 0.018 * (1 - np.exp(-t / 0.03)))
    y = sum(g * np.sin(fase * k + p) * np.exp(-t / d) for k, g, d, p in ((1, 1.0, 0.62, 0), (1.594, 0.50, 0.30, 0.4), (2.136, 0.32, 0.22, 1.0), (2.653, 0.20, 0.15, 0.2), (3.6, 0.12, 0.09, 0.7)))
    m = filtro(r.standard_normal(len(t)), 'band', (90, 900)) * np.exp(-t / 0.028) * golpe
    return (y + 0.9 * m) * np.minimum(1, t / 0.002)


def bronce(m, dur=9.0, brillo=1.0, blando=0.004, seed=0):
    """cuenco o campana de bronce: parciales inarmónicos, cada uno doble, para que lata"""
    r = np.random.default_rng(1000 + seed + int(m * 7))
    t = np.arange(int(dur * SR)) / SR
    f, y = hz(m), np.zeros((len(t), 2))
    for k, g, d in ((1, 1.0, 1.0), (2.74, 0.52, 0.62), (5.18, 0.30 * brillo, 0.36), (8.25, 0.15 * brillo, 0.20), (11.7, 0.07 * brillo, 0.12)):
        if f * k > 13000:
            continue
        for c in (0, 1):
            for s in (-1, 1):
                y[:, c] += 0.5 * g * np.sin(2 * np.pi * (f * k + s * (0.32 + 0.21 * k ** 0.5) * (1 + 0.1 * c)) * t + r.uniform(0, 6.3)) * np.exp(-t / (d * dur / 3.2))
    return y * np.minimum(1, t / blando)[:, None] * np.minimum(1, (dur - t) / 0.4)[:, None]


def crujido(seed, dur=1.4):
    """hielo: chasquidos que se aceleran y un armónico que cae, como una grieta que corre"""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    x, t = np.zeros(n), 0.02
    while t < dur - 0.1:
        x[int(t * SR)] += r.uniform(0.3, 1) * r.choice([-1, 1])
        t += r.exponential(0.055) * (1.4 - t / dur)
    s = sum(g * filtro(x, 'band', (f * 0.96, f * 1.04), 1) for f, g in ((r.uniform(500, 800), 9), (r.uniform(1300, 2100), 7), (r.uniform(3000, 4300), 4)))
    tt = np.arange(n) / SR
    f = r.uniform(900, 1300) * np.exp(-tt * r.uniform(0.5, 1.1))
    return s * np.exp(-tt / (0.5 * dur)) + 0.10 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.22) * (tt > 0.03)


# ---------------------------------------------------------------- instrumentos muestreados
def toca(notas, prog, expr=None):
    """[(inicio, duración, nota, fuerza)] → estéreo seco, con caché"""
    clave = hashlib.sha1(repr((notas, prog, expr, DURACION, SF)).encode()).hexdigest()[:16]
    f_ = os.path.join(CACHE, clave + '.npy')
    if os.path.exists(f_):
        return np.load(f_).astype(float)
    import mido
    ev = [(0.0, 0, mido.Message('program_change', program=prog)), (0.0, 1, mido.Message('control_change', control=7, value=112))]
    for a, d, n, v in notas:
        ev += [(a, 3, mido.Message('note_on', note=n, velocity=v)), (a + d, 2, mido.Message('note_off', note=n))]
    if expr:
        for t in np.arange(0, DURACION, 0.03):
            ev.append((t, 1, mido.Message('control_change', control=11, value=int(np.clip(127 * np.interp(t, [p[0] for p in expr], [p[1] for p in expr]), 0, 127)))))
    ev.sort(key=lambda q: (q[0], q[1]))
    m = mido.MidiFile(ticks_per_beat=480)
    tr = mido.MidiTrack()
    m.tracks.append(tr)
    ya = 0
    for t, _, msg in ev:
        k = int(round(t * 960))
        tr.append(msg.copy(time=max(0, k - ya)))
        ya = max(ya, k)
    with tempfile.TemporaryDirectory() as d:
        m.save(d + '/p.mid')
        subprocess.run(['fluidsynth', '-ni', '-q', '-g', '0.5', '-r', str(SR), '-R', '0', '-C', '0', '-O', 'float', '-T', 'wav', '-F', d + '/p.wav', SF, d + '/p.mid'],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        x = sf.read(d + '/p.wav')[0]
    y = np.zeros((N, 2), np.float32)
    y[:min(N, len(x))] = x[:N]
    os.makedirs(CACHE, exist_ok=True)
    np.save(f_, y)
    return y.astype(float)


# ---------------------------------------------------------------- partitura
def partitura():
    P = {}
    D = P['parches'] = np.zeros((N, 2))
    G = P['bronces'] = np.zeros((N, 2))
    Z = P['hielo'] = np.zeros((N, 2))
    e = {k: v for k, v in t0.items()}
    # el pulso: un golpe al empezar cada respiración y otro, menor, cuando el pecho está lleno
    for k, (a, d) in enumerate(RESP):
        g = np.interp(a, [0, 14, 44, 53.5, 63.5, 70.2, 81, 86], [0.62, 0.72, 0.85, 0.34, 0.42, 0.16, 1.0, 0.0])
        if e['nieve'] - 0.01 <= a < e['nieve'] + 2.9:
            g = 1.25
        pon(D, a, tambor(46 if a < 81 else 41, seed=k), g)
        if a > 13 and a < 81 and not (e['nieve'] - 0.01 <= a < e['nieve'] + 2.9):
            pon(D, a + 0.42 * d, tambor(52, 1.8, 0.4, seed=50 + k), 0.45 * g)
    for q, g in ((0.95, 0.34), (1.9, 0.26)):                           # enterrada: solo el corazón
        pon(D, e['nieve'] + q, tambor(50, 1.4, 0.2, seed=90), g * 1.6)
        pon(D, e['nieve'] + q + 0.27, tambor(56, 1.2, 0.1, seed=91), g)

    # ---- el motivo: la, re y una tercera nota que cambia
    motivo = lambda t, ult, g=0.5, paso=0.62, oct=0, **k: [pon(G, t + i * paso, bronce(m + oct, **k), g * (1.0, 0.85, 1.0)[i], (-0.35, 0.05, 0.35)[i])
                                                            for i, m in enumerate((69, 74, ult)) if m]
    pon(G, 0.0, bronce(38, 12, 0.8, 0.012), 0.95)
    motivo(1.7, 76, 0.40)                                              # el mar deja sus fósiles: mi
    pon(G, e['mar'] + 6.6, bronce(50, 9, 1.2), 0.9)                    # la cifra llega arriba
    pon(G, e['mar'] + 6.6, bronce(38, 9, 1.0), 0.8)
    pon(D, e['mar'] + 6.6, tambor(41, 3.2, 1.4, seed=77), 1.15)
    n1, n2, n3 = e['nombres'], e['nombres'] + 4, e['nombres'] + 8
    for i, (m, g) in enumerate(((69, .30), (74, .26), (73, .30))):     # el apellido: la tercera nota no encaja (do sostenido)
        pon(G, n1 + 0.2 + i * 0.5, bronce(m, 2.2, 1.6, 0.001, seed=3), g, -0.3 + 0.3 * i)
    motivo(n2 + 0.2, 81, 0.30, oct=0)                                  # la frente del cielo: la, arriba
    pon(G, n3, bronce(33, 10, 0.9, 0.01), 0.85)
    motivo(n3 + 0.2, 77, 0.42, oct=-12, dur=8.0)                       # el cuerpo: fa, abajo
    motivo(e['humo'] + 0.4, 76, 0.34, 0.8)
    pon(G, e['humo'] + 5.4, bronce(45, 10, 0.7, 0.02), 0.6)
    for i, m in enumerate((62, 64, 65, 69, 70, 74, 76, 77)):           # la escalera: ocho peldaños
        pon(Z, e['hielo'] + 2.55 + i * 0.53125, bronce(m + 12, 1.5, 2.2, 0.001, seed=9), 0.13, -0.6 + 0.17 * i)
    for i, (q, g) in enumerate(((0.25, .5), (2.1, .35), (4.4, .55), (5.9, .4), (7.3, .8))):
        pon(Z, e['hielo'] + q, crujido(20 + i), g * 0.55, (-0.7, 0.5, -0.2, 0.8, 0.0)[i])
    motivo(e['nieve'] + 4.5, 76, 0.30, 0.7)
    motivo(e['foto'] + 5.75, None, 0.34, 0.85)                         # la foto: falta la tercera nota
    pon(G, e['lapiz'] + 0.02, bronce(93, 5, 0.3, 0.05), 0.030)
    pon(G, e['volver'], bronce(38, 8.4, 1.1, 0.008), 1.0)
    pon(G, e['volver'] + 5.0, bronce(50, 3.5, 0.8, 0.01), 0.45)

    # ---- alud: ruido que baja de registro y crece; se corta en seco cuando te tapa
    r = np.random.default_rng(1975)
    a, b = e['nieve'] - 1.9, e['nieve'] + 0.35
    q = np.clip((TT - a) / (b - a), 0, 1)
    w = r.standard_normal((N, 2))
    env = q ** 2.6 * (TT < b) + (TT >= b) * np.exp(-(TT - b) / 0.16) * (TT < b + 2)
    P['alud'] = (filtro(w, 'band', (35, 190)) * 2.4 + filtro(w, 'band', (190, 900)) * 0.8 + filtro(w, 'high', 1800) * 0.16 * (1 - q)[:, None]) * env[:, None]
    # ---- agua y viento
    ola = 0.5 + 0.5 * np.sin(2 * np.pi * (TT - e['mar']) / 4.0 - 1.2)
    P['agua'] = filtro(w, 'band', (160, 620)) * (suave(e['mar'] - 0.6, e['mar'] + 1.2, TT) * suave(e['mar'] + 6.6, e['mar'] + 4.4, TT) * (0.35 + 0.65 * ola))[:, None]
    raf = 0.55 + 0.45 * np.sin(2 * np.pi * 0.13 * TT + 1) * np.sin(2 * np.pi * 0.047 * TT)
    P['viento'] = (filtro(w, 'band', (420, 900)) * 0.7 + filtro(w, 'band', (1150, 1500)) * 0.4) * (raf * curva((0, .10), (6, 0), (22, 0), (36, .16), (44, .3), (44.6, 0), (52, .10), (60, .5), (68, .62), (71.5, .22), (74, .10), (80, .12), (82, .22), (88, .2), (DURACION, 0)))[:, None]

    # ---- cuerdas: nacen y mueren con la respiración
    C = []                                                             # (inicio, fin, notas, fuerza)
    C += [(6.0, 10.3, (50, 57, 62, 69), 50), (n1, n2, (50, 55, 62), 46), (n2, n3, (57, 64, 69, 76), 52), (n3, n3 + 4, (38, 45, 53, 57, 62), 74)]
    C += [(26.0, 31.0, (46, 53, 58, 62, 65), 62), (31.0, 36.0, (43, 50, 57, 58, 65), 66)]
    C += [(50.0, 53.5, (50, 57, 64, 69, 76), 66)]
    C += [(53.5, 58.5, (43, 50, 58, 65), 48), (58.5, 63.5, (45, 52, 57, 62), 44), (63.5, 67.3, (57, 64, 69), 38), (67.3, 71.4, (69, 76), 32)]
    # el amanecer: re mayor, sol, y de nuevo re con la novena que no se cierra
    C += [(77.4, 81.0, (66, 69, 74), 46), (79.2, 81.0, (57, 62, 78, 81), 62), (81.0, 83.6, (38, 45, 50, 57, 62, 66, 69, 74, 78, 81), 108), (83.6, 86.0, (43, 50, 55, 59, 62, 66, 71, 74, 78), 98),
          (86.0, 88.9, (38, 45, 50, 57, 64, 66, 69, 76), 74)]
    P['cuerdas'] = toca([(a, b - a + 0.12, n, v) for a, b, ns, v in C for n in ns], 49,
                        [(0, .5), (6, .3), (8.5, .8), (10.4, .5), (14, .5), (18, .6), (22, .7), (24.5, 1), (26, .55), (28, .85), (31, .55), (33.2, .9), (36, .4), (50, .2), (52, .85), (53.5, .5), (56, .6), (58.5, .45), (60, .55),
                         (63.5, .4), (65.5, .5), (71.4, .12), (77.4, .04), (79.4, .30), (81.0, 1), (83.4, .9), (84.2, 1), (86, .7), (87.5, .5), (88.9, .1), (DURACION, 0)])
    # trémolo del hielo: medio tono arriba, muy piano
    P['tremolo'] = toca([(36.2, 4.0, 76, 58), (36.2, 4.0, 77, 50), (40.2, 4.2, 77, 66), (40.2, 4.2, 81, 60), (40.2, 4.2, 82, 58)], 44, [(36, .1), (38, .55), (40.2, .4), (44.3, 1), (44.5, 0), (DURACION, 0)])
    # el chelo de Mallory: dice el motivo dos veces. La primera se desvía hacia abajo; la segunda se calla antes de la tercera nota
    P['chelo'] = toca([(53.8, 0.95, 57, 74), (54.7, 1.7, 62, 82), (56.4, 0.8, 60, 70), (57.2, 1.6, 58, 72), (59.3, 1.0, 57, 78), (60.25, 2.2, 62, 84),
                       (26.4, 0.85, 45, 74), (27.2, 0.85, 50, 78), (28.0, 2.6, 52, 82), (31.4, 1.0, 50, 74), (32.4, 3.2, 45, 80), (49.0, 0.7, 57, 70), (49.7, 0.7, 62, 78), (50.4, 2.8, 64, 88)], 42)
    # el lápiz: celesta, sin prisa, y por primera vez la nota que faltaba
    P['celesta'] = toca([(74.35, 1.6, 81, 66), (75.25, 1.6, 86, 62), (76.45, 3.6, 90, 74), (78.9, 1.2, 81, 58), (79.6, 1.2, 86, 62), (80.3, 1.6, 90, 70), (87.0, 2.4, 88, 44)], 8)
    P['trompas'] = toca([(81.0, 1.05, 57, 96), (81.95, 1.75, 62, 104), (83.6, 2.5, 66, 108), (83.6, 2.5, 59, 92), (86.0, 2.4, 64, 72), (22.2, 3.6, 38, 74), (22.2, 3.6, 45, 66)], 60,
                        [(0, .7), (22.2, .4), (24, .9), (26, .3), (80, .7), (81.6, .9), (84.5, 1), (86, .7), (88.4, .15), (DURACION, 0)])
    P['contrabajos'] = toca([(a, b - a, n, v) for a, b, n, v in ((22.0, 26, 26, 96), (26, 31, 34, 86), (31, 36, 31, 88), (36, 44.4, 26, 90), (50, 53.5, 38, 78), (53.5, 58.5, 31, 70), (58.5, 63.4, 33, 66), (81, 83.6, 26, 118),
                             (83.6, 86, 31, 112), (86, 88.8, 26, 90))], 43)
    # el mar se levanta: una nube de glisandos que sube sin llegar hasta que llega
    y = np.zeros((N, 2))
    a, b = e['mar'] + 3.2, e['mar'] + 6.6
    u = np.clip((TT - a) / (b - a), 0, 1)
    for i in range(22):
        f = hz(26 + r.uniform(0, 14) + (30 + r.uniform(-3, 9)) * u ** 1.7) * (1 + 0.004 * np.sin(2 * np.pi * r.uniform(4, 6) * TT))
        s = np.sin(2 * np.pi * np.cumsum(f) / SR + r.uniform(0, 6))
        s = s + 0.5 * np.sin(2 * (2 * np.pi * np.cumsum(f) / SR)) + 0.3 * np.sin(3 * (2 * np.pi * np.cumsum(f) / SR))
        y += (s * np.where(TT < b, u ** 1.5, np.exp(-(TT - b) / 0.10)) * (TT > a))[:, None] * r.uniform(0.3, 1, 2)
    P['subida'] = y / 14
    return P


# ---------------------------------------------------------------- mezcla
def sala(rt, brillo, pre, seed):
    r = np.random.default_rng(seed)
    n = int(rt * 1.3 * SR)
    t = np.arange(n) / SR
    o = np.zeros((n, 2))
    for f0, f1, k in ((60, 400, 1.15), (400, 2000, 1.0), (2000, 5500, 0.62 * brillo), (5500, 13000, 0.34 * brillo)):
        o += filtro(r.standard_normal((n, 2)), 'band', (f0, f1)) * np.exp(-6.9 * t / (rt * k))[:, None] * (0.5 if f0 >= 2000 else 1.0)
    o *= (1 - np.exp(-t / 0.02))[:, None]
    o = np.concatenate([np.zeros((int(pre * SR), 2)), o])
    return o / np.sqrt((o ** 2).sum(0)).max()


def sonoridad(x):
    y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x, axis=0)
    y = lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], y, axis=0)
    b, h = int(0.4 * SR), int(0.1 * SR)
    c = np.concatenate([[0], np.cumsum((y ** 2).sum(1))])
    e = (c[b::h] - c[:-b:h][:len(c[b::h])]) / b
    L = -0.691 + 10 * np.log10(e + 1e-12)
    u = -0.691 + 10 * np.log10(e[L > -70].mean()) - 10
    return -0.691 + 10 * np.log10(e[L > u].mean()), L


def pico_real(x):
    return np.abs(resample_poly(x, 4, 1, axis=0)).max(1)


def limita(x, techo=0.84, mira=0.004, suelta=0.15):
    p = pico_real(x)
    p = p[:len(p) // 4 * 4].reshape(-1, 4).max(1)[:len(x)]
    k = int(mira * SR)
    g = -maximum_filter1d(-np.minimum(1, techo / np.maximum(p, 1e-6)), 2 * k + 1)
    a, o, e = np.exp(-1 / (suelta * SR)), np.empty_like(g), 1.0
    for i, v in enumerate(g):
        e = v if v < e else min(v, 1 - (1 - e) * a)
        o[i] = e
    return x * uniform_filter1d(o, k)[:, None], float(o.min())


#            ganancia dB · paso alto · envío a la sala
MEZCLA = dict(bordon=(-19.0, 28, 0.25), soplo=(-7.5, 220, 0.35), parches=(-9.0, 26, 0.45), bronces=(-15.0, 34, 1.0), hielo=(-3.0, 180, 1.2), alud=(0.0, 30, 0.5), agua=(-11.0, 90, 0.7), viento=(-4.5, 200, 0.6),
              cuerdas=(5.0, 34, 1.1), tremolo=(1.0, 200, 1.3), chelo=(3.0, 60, 0.9), celesta=(6.0, 200, 1.5), trompas=(4.0, 60, 1.4), contrabajos=(2.0, 28, 0.5), subida=(-7.0, 40, 0.9))


def mezcla(pistas=None, log=print):
    P = partitura()
    P['bordon'], P['soplo'] = bordon(aliento()), soplo()
    seco, env = np.zeros((N, 2)), np.zeros((N, 2))
    for k, (g, hp, s) in MEZCLA.items():
        y = filtro(P[k], 'high', hp) * db(g)
        log(f'  {k:12s} rms {20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9):6.1f} dB · pico {20 * np.log10(np.abs(y).max() + 1e-9):6.1f}')
        seco += y
        env += y * s
        if pistas:
            sf.write(os.path.join(pistas, k + '.wav'), y, SR, subtype='FLOAT')
    ir, e = sala(6.2, 0.9, 0.035, 7), filtro(env, 'high', 110)
    # la sala se abre con la altura, desaparece bajo la nieve y en el silencio de la cumbre queda muy lejos
    e = e * curva((0, .9), (14, 1.0), (44.4, 1.1), (44.6, .15), (47.5, .3), (50, 1), (63.5, 1.1), (71.5, 1.2), (81, 1.15), (DURACION, 1.0))[:, None]
    y = seco + 0.42 * np.stack([fftconvolve(e[:, c], ir[:, c])[:N] for c in (0, 1)], 1)
    # bajo la nieve: todo tras un muro. Se cruza de la mezcla a su versión sorda y se vuelve poco a poco
    sordo = filtro(y, 'low', 210, 3) * 1.25
    k = (suave(e0 := t0['nieve'] + 0.10, e0 + 0.22, TT) * (1 - suave(e0 + 2.7, e0 + 5.0, TT)))[:, None]
    y = y * (1 - k) + sordo * k
    y = filtro(y, 'high', 24)
    y *= np.minimum(1, TT / 0.02)[:, None] * (1 - suave(DURACION - 1.3, DURACION - 0.02, TT))[:, None]
    for _ in range(4):
        y *= db(-16.0 - sonoridad(y)[0])
        y, red = limita(y)
    L, c = sonoridad(y)
    log(f'  mezcla {L:.1f} LUFS · pico real {20 * np.log10(pico_real(y).max()):.2f} dBTP · el limitador quita como mucho {-20 * np.log10(red):.1f} dB')
    return y, c


if __name__ == '__main__':
    sal, pis = sys.argv[1], None
    if '--pistas' in sys.argv:
        pis = os.path.splitext(sal)[0] + '_pistas'
        os.makedirs(pis, exist_ok=True)
    y, c = mezcla(pis)
    sf.write(sal, y, SR, subtype='PCM_24')
    for k, (a, b, _) in T.items():
        q = c[int(a * 10):max(int(a * 10) + 1, int(b * 10) - 3)]
        print(f'  {k:8s} {a:5.1f}–{b:5.1f}  {np.median(q):6.1f} LUFS mediana · {q.max():6.1f} máx · {q.min():6.1f} mín')
