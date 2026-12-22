"""musica.py — partitura y mezcla originales, generadas por código sobre los tiempos de guion.py.

    python3 musica.py ../salida/musica.wav [--pistas]

Ideas:  · el registro sube a medida que el pincel se afina: brochazos graves en la pasada 1, casi campanas en la 5
        · cada pasada entra con un acorde nuevo; el gesto del arpegio imita lo que se pinta (barridos, olas, quebrados)
        · empieza sin tercera (re–la–mi); el fa llega con el primer color y el fa sostenido, con el acabado
        · el principio suma notas compás a compás y el final las resta: un proceso y su espejo
Los instrumentos muestreados suenan con FluidSynth y MuseScore_General (licencia MIT); el órgano de fondo, la
reverberación y la mezcla son síntesis propia.
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

from guion import DURACION, PULSO, TRAMOS, tiempos

SR = 48000
SF = next((f for f in ('/usr/share/sounds/sf3/MuseScore_General_Full.sf3', '/usr/share/sounds/sf3/MuseScore_General.sf3', '/usr/share/sounds/sf2/FluidR3_GM.sf2') if os.path.exists(f)), None)
T = {nom: (a, b, c) for nom, a, b, c in tiempos()}
COMP = {nom: comp for nom, _, comp in TRAMOS}

# ---------------------------------------------------------------- armonía: (bajo, voces del arpegio, colchón de cuerda)
AC = {
    'Rem9':    (38, [50, 57, 62, 64, 65, 69, 74], [50, 57, 65, 69]),
    'Sib/Re':  (38, [50, 57, 58, 62, 65, 69, 74], [50, 58, 65, 69]),
    'Solm9':   (31, [55, 62, 65, 69, 70, 74, 77], [55, 62, 65, 70]),
    'Mib#11':  (39, [58, 62, 67, 69, 70, 74, 79], [51, 58, 67, 69]),
    'Fa9/La':  (33, [60, 65, 67, 69, 72, 76, 79], [57, 60, 65, 67]),
    'Do6/Sol': (31, [64, 67, 69, 72, 74, 76, 79], [55, 60, 64, 69]),
    'Lab7':    (32, [63, 67, 68, 72, 75, 79, 80], [56, 63, 67, 72]),
    'Fam9':    (29, [65, 67, 68, 72, 75, 79, 80], [53, 60, 63, 67]),
    'Reb#11':  (37, [72, 73, 77, 79, 80, 84, 85], [65, 68, 72, 79]),
    'Mib9':    (39, [70, 75, 77, 79, 82, 87, 89], [67, 70, 75, 77]),
    'Sib9':    (34, [58, 62, 65, 69, 72, 74, 77], [53, 58, 62, 69]),
    'Solm11':  (31, [55, 62, 65, 67, 70, 72, 77], [55, 58, 65, 72]),
    'Do9sus':  (36, [60, 65, 67, 70, 74, 77, 79], [55, 62, 65, 70]),
    'RE9':     (38, [50, 57, 62, 64, 66, 69, 74, 76, 78, 81, 86], [57, 62, 66, 69, 76]),
    'Sim9':    (35, [47, 54, 59, 62, 66, 69, 73, 74, 78, 81, 85], [54, 59, 62, 69, 73]),
    'Sol9':    (31, [43, 50, 55, 59, 62, 66, 69, 74, 78, 81, 83], [55, 59, 62, 66, 69]),
    'La7sus':  (33, [45, 52, 57, 62, 64, 69, 74, 76, 81, 86, 88], [57, 62, 64, 67, 76]),
}
PLAN = {                                                  # qué acorde suena en cada compás
    'pasada 1': ['Rem9'] * 3 + ['Sib/Re'] * 3,
    'pasada 2': ['Solm9'] * 4 + ['Mib#11'] * 4,
    'pasada 3': ['Fa9/La'] * 3 + ['Do6/Sol'] * 3,
    'pasada 4': ['Lab7'] * 4 + ['Fam9'] * 4,
    'pasada 5': ['Reb#11'] * 4 + ['Mib9'] * 4,
    'primer plano': ['Sib9', 'Sib9', 'Solm11', 'Solm11', 'Do9sus', 'Do9sus', 'Do9sus'],
    'acabado': ['RE9', 'Sim9', 'Sol9', 'La7sus'],
}
GRUPOS = {10: (3, 3, 2, 2), 12: (3, 3, 2, 2, 2), 14: (3, 3, 3, 3, 2), 16: (3, 3, 3, 3, 2, 2)}
GRUPOS2 = {10: (2, 3, 2, 3), 12: (3, 3, 3, 3), 14: (2, 2, 3, 3, 2, 2), 16: (3, 3, 2, 3, 3, 2)}


def celda(voz, n, gesto, k):
    """n semicorcheas de arpegio. gesto: cómo se mueve la mano · k: número de compás, para que nada se repita igual"""
    g = (GRUPOS if k % 2 == 0 else GRUPOS2)[n]
    m, out = len(voz), []
    for j, q in enumerate(g):
        s = {'barrido': (0, 1, 2, 3, 1, 0), 'ola': (0, 2, 3, 1, 2, 0), 'quebrado': (1, 3, 0, 2, 4, 1), 'fino': (2, 3, 4, 3, 2, 1), 'gotas': (4, 3, 2, 4, 3, 1), 'hierba': (0, 2, 1, 3, 2, 4)}[gesto][j]
        s = (s + (k // 2) % 2) % (m - 2)
        i = {'barrido': (0, 1, 2), 'ola': (0, 1, 2) if j % 2 == 0 else (2, 1, 0), 'quebrado': (0, 2, 1), 'fino': (0, 2, 0) if j % 2 else (2, 0, 2),
             'gotas': (2, 1, 0), 'hierba': (0, 0, 2)}[gesto][:q]
        out += [(voz[min(s + a, m - 1)], r == 0) for r, a in enumerate(i)]
    return out


# ---------------------------------------------------------------- partitura: pista → [(t, dur, nota, vel)]
def partitura(seed=7816):
    r = np.random.default_rng(seed)
    P = {k: [] for k in ('piano', 'piano2', 'graves', 'violas', 'violines', 'solista', 'pizz', 'organo', 'tutti')}
    X = {k: [] for k in ('graves', 'violas', 'violines', 'solista', 'organo', 'tutti')}     # expresión: (t, 0..1)
    A = []                                                # acordes para el órgano sintético: (t0, t1, notas, nivel)

    def pon(p, t, d, n, v, hum=0.004):
        P[p].append((max(0.0, t + r.normal(0, hum)), d, int(n), int(np.clip(v + r.normal(0, 3), 8, 124))))

    # el lienzo: re–la–mi, sin decir si es mayor o menor. Cada compás suma una nota
    fig = (62, 69, 76, 74, 67, 69, 64, 69, 57)
    for k, (t, n) in enumerate(zip(T['lienzo'][2], COMP['lienzo'])):
        if k < 6:
            for j in range(n // 2):
                pon('piano', t + 2 * j * PULSO, 2.2 if j == 0 else 1.2, fig[j], 46 + 2 * k + (9 if j == 0 else 0), 0.007)
        else:                                             # el pulso se dobla y empuja hacia el primer brochazo
            for j in range(5):
                pon('piano', t + 2 * j * PULSO, 1.0, fig[j], 58 + 2 * j, 0.006)
            for j, q in enumerate((57, 62, 64, 69, 57, 62, 64, 69)):
                pon('piano', t + (10 + j) * PULSO, 0.5, q, 58 + 3 * j)
        if k in (0, 3, 6):
            pon('piano', t, 4.0, 38, 44, 0.006)
            pon('piano', t, 4.0, 50, 40, 0.006)
    A.append((1.0, 9.0, (38, 50, 57), 0.55))

    gesto = {'pasada 1': 'barrido', 'pasada 2': 'ola', 'pasada 3': 'quebrado', 'pasada 4': 'fino', 'pasada 5': 'gotas', 'primer plano': 'hierba'}
    vel = {'pasada 1': (80, 76), 'pasada 2': (72, 68), 'pasada 3': (70, 64), 'pasada 4': (60, 56), 'pasada 5': (52, 46), 'primer plano': (62, 92)}
    for nom, g in gesto.items():
        a, b, cs = T[nom]
        v0, v1 = vel[nom]
        ant = None
        for k, (t, n, ac) in enumerate(zip(cs, COMP[nom], PLAN[nom])):
            bajo, voz, col = AC[ac]
            f = (t - a) / (b - a)
            v = v0 + (v1 - v0) * f
            cel = celda(voz, n, g, k)
            ult = nom == 'primer plano' and k == len(cs) - 1
            for j, (q, ac_) in enumerate(cel):
                if ult and j >= n - 2:                    # una respiración antes del acabado
                    break
                pon('piano', t + j * PULSO, PULSO * (2.6 if ac_ else 1.7), q, v + (11 if ac_ else 0) - (4 if j % 2 else 0))
            if nom != 'pasada 1' and nom != 'pasada 5':   # segundo piano: la misma celda, cada dos compases una semicorchea más tarde
                d = 1 + k // 2
                for j, (q, ac_) in enumerate(cel):
                    x = t + ((j + d) % n) * PULSO
                    if not (ult and x > t + (n - 3) * PULSO):
                        pon('piano2', x, PULSO * 1.8, q, v - 15 + (8 if ac_ else 0))
            if nom == 'pasada 1':                         # la izquierda, en octavas: el brazo entero
                pon('piano', t, n * PULSO, bajo, 82)
                pon('piano', t, n * PULSO, bajo - 12, 74)
                pon('piano', t + (n // 2) * PULSO, n // 2 * PULSO, bajo + 7 if ac == 'Rem9' else bajo + 8, 62)
            elif nom != 'pasada 5' or k % 4 == 0:
                pon('piano', t, n * PULSO, bajo + (12 if nom in ('pasada 4', 'pasada 5') else 0), v - 4)
            if ac != ant:                                 # el acorde nuevo
                fin = next((c for c, q in zip(cs[k:], PLAN[nom][k:]) if q != ac), b)
                ant = ac
                L = fin - t
                if nom != 'pasada 5':
                    pon('graves', t, L + 0.10, bajo if bajo >= 31 else bajo + 12, 70)
                    pon('graves', t, L + 0.10, bajo + 12 if bajo >= 31 else bajo + 24, 62)
                if nom in ('pasada 2', 'pasada 3', 'pasada 4', 'primer plano'):
                    for q in col[:3]:
                        pon('violas', t, L + 0.15, q, 62)
                A.append((t, fin + (0.2 if fin < T['acabado'][0] - 0.1 else -1.25), (bajo + (12 if nom == 'pasada 5' else 0), *col[:3]), {'pasada 1': 0.75, 'pasada 2': 0.62, 'pasada 3': 0.6, 'pasada 4': 0.5, 'pasada 5': 0.55, 'primer plano': 0.7}[nom]))
        for p, (x0, x1) in dict(graves={'pasada 1': (0.75, 0.62), 'pasada 2': (0.50, 0.58), 'pasada 3': (0.50, 0.50), 'pasada 4': (0.40, 0.34), 'pasada 5': (0.0, 0.0), 'primer plano': (0.45, 0.95)}[nom],
                                violas={'pasada 1': (0.0, 0.0), 'pasada 2': (0.30, 0.55), 'pasada 3': (0.46, 0.55), 'pasada 4': (0.42, 0.34), 'pasada 5': (0.0, 0.0), 'primer plano': (0.40, 0.95)}[nom]).items():
            X[p] += [(a, x0), (a + 0.5 * (b - a), 0.5 * (x0 + x1) + 0.06 * (x0 > 0))] + ([(b - 0.55, x1), (b - 0.30, 0.12), (b - 0.05, 0.05)] if nom == 'primer plano' else [(b - 0.05, x1)])

    # una línea larga que cruza las pasadas, siempre cada vez más arriba
    linea = [('pasada 2', 0, 4, 70), ('pasada 2', 4, 8, 74), ('pasada 3', 0, 3, 76), ('pasada 3', 3, 6, 74), ('pasada 4', 0, 4, 75), ('pasada 4', 4, 8, 79),
             ('pasada 5', 0, 4, 84), ('pasada 5', 4, 8, 82), ('primer plano', 0, 2, 74), ('primer plano', 2, 4, 77), ('primer plano', 4, 7, 79)]
    for nom, i, j, q in linea:
        a, b, cs = T[nom]
        t0, t1 = cs[i], cs[j] if j < len(cs) else b
        pon('violines', t0, t1 - t0 + 0.12, q, 60)
        if nom in ('primer plano', 'pasada 5'):
            pon('violines', t0, t1 - t0 + 0.12, q - (12 if nom == 'primer plano' else 5 if q == 84 else 7), 52)
        s = {'pasada 2': 0.56, 'pasada 3': 0.70, 'pasada 4': 0.66, 'pasada 5': 0.62, 'primer plano': 0.78}[nom]
        X['violines'] += [(t0, 0.35 * s), (t0 + 0.55 * (t1 - t0), s), (t1 - 0.05, 0.62 * s)] if t1 < T['acabado'][0] - 0.1 else [(t0, 0.35 * s), (t1 - 0.6, 1.1 * s), (t1 - 0.30, 0.10), (t1 - 0.05, 0.05)]
    # las flores: pizzicatos sueltos, uno por ramo
    a, b, cs = T['primer plano']
    for t, n, ac in zip(cs, COMP['primer plano'], PLAN['primer plano']):
        voz = AC[ac][1]
        for j in sorted(r.choice(np.arange(1, n - 2), 4, replace=False)):
            pon('pizz', t + j * PULSO, 0.3, voz[r.integers(2, 7)] + 12, 54 + 20 * (t - a) / (b - a), 0.006)

    # el acabado: todo el registro del piano, órgano lleno y la quinta del principio dicha por fin en mayor
    a, b, cs = T['acabado']
    tema = ((74, 81), (83, 78), (86, 83), (88, 85))
    for k, (t, n, ac) in enumerate(zip(cs, COMP['acabado'], PLAN['acabado'])):
        bajo, voz, col = AC[ac]
        sube = [voz[i] for i in (0, 2, 4, 5, 7, 8, 10, 9, 7, 6, 4, 3, 2, 1)]
        baja = [voz[i] for i in (3, 4, 6, 7, 9, 10, 8, 7, 5, 4, 3, 2, 1, 2)]
        if k == 3:                                        # la cuarta suspendida resuelve en la sensible a mitad de compás
            res = {62: 61, 74: 73, 86: 85}
            sube, baja = ([res.get(q, q) if j >= 8 else q for j, q in enumerate(f)] for f in (sube, baja))
        for j in range(n):
            pon('piano', t + j * PULSO, PULSO * 2.4, sube[j], 94 + (12 if j in (0, 3, 6, 9, 12) else 0))
            pon('piano2', t + j * PULSO, PULSO * 2.0, baja[j], 80 + (10 if j in (0, 4, 8) else 0))
        for o, v in ((0, 104), (-12, 98)):
            pon('piano', t, n * PULSO, bajo + o if bajo + o >= 21 else bajo, v)
        L = n * PULSO + 0.12
        for q in (bajo, bajo + 12):
            pon('graves', t, L, q, 92)
        for q in col:
            for p in ('violas', 'organo'):
                if k == 3 and q == 62:
                    pon(p, t, 8 * PULSO, 62, 84)
                    pon(p, t + 8 * PULSO, L - 8 * PULSO, 61, 88)
                else:
                    pon(p, t, L, q, 84)
        for q in (bajo, bajo + 12 if bajo > 24 else bajo):
            pon('organo', t, L, q, 88)
        m = 8 * PULSO
        for p, v in (('violines', 96), ('solista', 90)):
            for (q, d0, d1) in ((tema[k][0], 0, m), (tema[k][1], m, n * PULSO)):
                pon(p, t + d0, d1 - d0 + 0.10, q - (12 if p == 'solista' else 0), v)
        A.append((t, t + L, (bajo, bajo + 12, *[q for q in col if not (k == 3 and q == 62)]), 1.0))
    for p, x0, x1 in (('graves', 0.92, 1.0), ('violas', 0.90, 1.0), ('violines', 0.88, 1.0), ('solista', 0.85, 1.0), ('organo', 0.72, 0.95)):
        X[p] += [(a - 0.02, x0), (b - 0.6, x1), (b, 0.9 * x1)]

    # el cierre: la figura del principio, ahora en mayor, pierde notas compás a compás
    a, b, cs = T['cierre']
    fin = (62, 69, 76, 78, 74, 69, 66, 69)
    for k, (t, n) in enumerate(zip(cs, COMP['cierre'])):
        for j in range(n // 2):
            pon('piano', t + 2 * j * PULSO * (1 + 0.02 * k), 2.6, fin[j], 66 - 6 * k + (8 if j == 0 else 0), 0.008)
        if k in (0, 2, 4):
            pon('piano', t, 6.0, 38, 62 - 8 * k // 2, 0.006)
            pon('piano', t, 6.0, 50 if k != 2 else 55, 52 - 8 * k // 2, 0.006)
    pon('piano', cs[-1], 5.0, 86, 34, 0.0)
    for q, v in ((50, 70), (57, 66), (66, 62)):
        pon('violas', a, b - a + 1.0, q, v)
    pon('violines', a, 4.5, 86, 70)
    pon('violines', a, b - a + 1.0, 74, 60)
    pon('graves', a, b - a + 1.0, 38, 72)
    pon('graves', a, b - a + 1.0, 50, 60)
    X['violas'] += [(a, 0.80), (a + 3, 0.45), (b, 0.18), (b + 1.2, 0.0)]
    X['violines'] += [(a, 0.85), (a + 3, 0.40), (b, 0.12), (b + 1.2, 0.0)]
    X['graves'] += [(a, 0.80), (a + 3, 0.45), (b, 0.20), (b + 1.2, 0.0)]
    A.append((a, b + 1.0, (38, 50, 57, 66), 0.5))
    return P, X, A


# ---------------------------------------------------------------- instrumentos
PROG = dict(piano=0, piano2=0, graves=43, violas=48, violines=48, solista=40, pizz=45, organo=19)


def toca(notas, prog, expr=None, pedal=None):
    """pista → audio estéreo (n, 2) con FluidSynth, seco. Se guarda en caché: solo se vuelve a tocar lo que cambia"""
    import hashlib
    import mido
    import soundfile as sf
    from datos import CACHE
    f_ = os.path.join(CACHE, 'mus', hashlib.sha1(repr((notas, prog, sorted(expr or []), pedal, DURACION, SF)).encode()).hexdigest()[:16] + '.npy')
    if os.path.exists(f_):
        return np.load(f_)
    ev = [(0.0, 0, mido.Message('program_change', program=prog)), (0.0, 1, mido.Message('control_change', control=7, value=110))]
    for t, d, n, v in notas:
        ev += [(t, 3, mido.Message('note_on', note=n, velocity=v)), (t + d, 2, mido.Message('note_off', note=n))]
    if expr:
        e = sorted(expr)
        tt = np.arange(0, DURACION, 0.04)
        for t, x in zip(tt, np.interp(tt, [p[0] for p in e], [p[1] for p in e])):
            ev.append((t, 1, mido.Message('control_change', control=11, value=int(np.clip(127 * x, 0, 127)))))
    for t in pedal or []:                                 # el pedal se cambia con la armonía
        ev += [(max(0, t - 0.02), 1, mido.Message('control_change', control=64, value=0)), (t + 0.05, 4, mido.Message('control_change', control=64, value=100))]
    ev.sort(key=lambda q: (q[0], q[1]))
    m = mido.MidiFile(ticks_per_beat=480)
    tr = mido.MidiTrack()
    m.tracks.append(tr)
    ahora = 0
    for t, _, msg in ev:
        k = int(round(t * 960))
        tr.append(msg.copy(time=max(0, k - ahora)))
        ahora = max(ahora, k)
    with tempfile.TemporaryDirectory() as d:
        m.save(d + '/p.mid')
        subprocess.run(['fluidsynth', '-ni', '-q', '-g', '0.5', '-r', str(SR), '-R', '0', '-C', '0', '-O', 'float', '-T', 'wav', '-F', d + '/p.wav', SF, d + '/p.mid'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        x = sf.read(d + '/p.wav', dtype='float32')[0]
    n = int(DURACION * SR)
    y = np.zeros((n, 2), np.float32)
    y[:min(n, len(x))] = x[:n]
    os.makedirs(os.path.dirname(f_), exist_ok=True)
    np.save(f_, y)
    return y


def organo_fondo(A):
    """tubos de flauta: pocos armónicos, soplo al empezar, cada tubo con su desafinación y un trémolo lento"""
    r = np.random.default_rng(5)
    y = np.zeros((int(DURACION * SR), 2), np.float32)
    for t0, t1, notas, niv in A:
        n0, n = int(t0 * SR), int((t1 - t0 + 1.2) * SR)
        n = min(n, len(y) - n0)
        if n <= 0:
            continue
        t = np.arange(n) / SR
        env = np.clip(t / 0.55, 0, 1) ** 1.5 * np.clip((t1 - t0 + 1.0 - t) / 1.0, 0, 1) ** 1.5
        for q in notas:
            f = 440 * 2 ** ((q - 69) / 12)
            for lado in (0, 1):
                s = 0
                for h, g in ((1, 1.0), (2, 0.40), (3, 0.13), (4, 0.12), (0.5, 0.15), (6, 0.03)):
                    if 50 < f * h < 9000:
                        s = s + g * np.sin(2 * np.pi * f * h * (1 + r.normal(0, 0.0007)) * t + r.uniform(0, 6.28))
                trem = 1 + 0.05 * np.sin(2 * np.pi * (4.6 + 0.3 * lado) * t + r.uniform(0, 6.28))
                y[n0:n0 + n, lado] += (0.030 * niv * (60 / max(q, 36)) ** 0.8 * env * trem * s).astype(np.float32)
    return y


# ---------------------------------------------------------------- mezcla
def filtro(x, tipo, f, orden=2):
    return sosfilt(butter(orden, f, tipo, fs=SR, output='sos'), x, axis=0).astype(np.float32)


def sala(rt, brillo, pre, seed, dens=0.0):
    """respuesta de una sala: primeras reflexiones y cola que se oscurece"""
    r = np.random.default_rng(seed)
    n = int((rt * 1.35 + 0.05) * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2), np.float32)
    for f0, f1, k in ((60, 500, 1.10), (500, 2500, 1.0), (2500, 6000, 0.70 * brillo), (6000, 14000, 0.42 * brillo)):
        x = r.standard_normal((n, 2))
        x = sosfilt(butter(2, (f0, f1), 'band', fs=SR, output='sos'), x, axis=0)
        out += (x * np.exp(-6.9 * t / (rt * k))[:, None] * (0.55 if f0 > 2500 else 1.0)).astype(np.float32)
    out *= (1 - np.exp(-t / 0.012))[:, None]
    for _ in range(14):
        i = int(r.uniform(0.004, 0.045) * SR)
        out[i, r.integers(0, 2)] += dens * r.uniform(-1, 1) * np.exp(-i / SR / 0.03) * 12
    out = np.concatenate([np.zeros((int(pre * SR), 2), np.float32), out])
    return out / np.sqrt((out ** 2).sum(0)).max()


def curva(p):
    t = np.arange(int(DURACION * SR)) / SR
    return np.interp(t, [q[0] for q in p], [q[1] for q in p]).astype(np.float32)[:, None]


def ancho(x, pan=0.0, w=1.0):
    m, s = x.mean(1), 0.5 * (x[:, 0] - x[:, 1]) * w
    a = (pan + 1) * np.pi / 4
    return np.stack([(m + s) * np.cos(a) * 1.414, (m - s) * np.sin(a) * 1.414], 1).astype(np.float32)


def sonoridad(x):
    """LUFS integrados (BS.1770) con doble compuerta; también la curva por ventanas de 400 ms"""
    from scipy.signal import lfilter
    y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x, axis=0)
    y = lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], y, axis=0)
    b, h = int(0.4 * SR), int(0.1 * SR)
    c = np.concatenate([[0], np.cumsum((y ** 2).sum(1))])
    e = (c[b::h] - c[:-b:h][:len(c[b::h])]) / b
    L = -0.691 + 10 * np.log10(e + 1e-12)
    g = e[L > -70]
    u = -0.691 + 10 * np.log10(g.mean()) - 10
    return -0.691 + 10 * np.log10(e[L > u].mean()), L


def limita(x, techo=0.86, mira=0.004, suelta=0.12):
    """limitador con anticipación y pico real estimado a ×4"""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    from scipy.signal import resample_poly
    p = np.abs(resample_poly(x, 4, 1, axis=0)).max(1)
    p = p[:len(p) // 4 * 4].reshape(-1, 4).max(1)[:len(x)]
    g = np.minimum(1, techo / np.maximum(p, 1e-6))
    k = int(mira * SR)
    g = -maximum_filter1d(-g, 2 * k + 1)
    a = np.exp(-1 / (suelta * SR))
    o, e = np.empty_like(g), 1.0
    for i in range(len(g)):                               # baja al instante, vuelve despacio
        e = g[i] if g[i] < e else 1 - (1 - e) * a if 1 - (1 - e) * a < g[i] else g[i]
        o[i] = e
    return x * uniform_filter1d(o, k)[:, None], float(o.min())


def mezcla(pistas=None, log=print):
    P, X, A = partitura()
    t_ac = sorted({0.0, *[a for a, *_ in A], *T['lienzo'][2][::2], *T['cierre'][2][::2]})
    S = {}
    for k in PROG:
        S[k] = toca(P[k], PROG[k], X.get(k), t_ac if k.startswith('piano') else None)
    S['flautas'] = organo_fondo(A)
    #            ganancia dB · paneo · anchura · paso alto · envío a la sala
    M = dict(piano=(0.0, -0.10, 0.85, 30, 0.9), piano2=(-3.5, 0.30, 0.7, 140, 1.1), graves=(4.0, 0.08, 0.8, 32, 0.6), violas=(4.0, 0.12, 1.0, 110, 1.1),
             violines=(4.5, -0.18, 1.1, 180, 1.35), solista=(1.0, 0.10, 0.7, 200, 1.4), pizz=(9.0, 0.35, 0.8, 200, 1.2), organo=(-3.0, 0.0, 1.0, 30, 1.0), flautas=(-8.5, 0.0, 1.0, 34, 0.9))
    seco = np.zeros((int(DURACION * SR), 2), np.float32)
    env = np.zeros_like(seco)
    for k, x in S.items():
        g, pan, w, hp, s = M[k]
        y = ancho(filtro(x, 'high', hp), pan, w) * 10 ** (g / 20)
        log(f'  {k:9s} rms {20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9):6.1f} dB · pico {20 * np.log10(np.abs(y).max() + 1e-9):6.1f} dB')
        seco += y
        env += y * s
        if pistas:
            import soundfile as sf
            sf.write(os.path.join(pistas, k + '.wav'), y, SR, subtype='FLOAT')
    # la música empieza dentro de la cabaña y acaba en el valle
    a7, a8 = T['acabado'][0], T['cierre'][0]
    e = filtro(env, 'high', 150)
    cab = np.stack([fftconvolve(e[:, c], sala(0.55, 0.6, 0.004, 11, 0.02)[:, c])[:len(e)] for c in (0, 1)], 1)
    val = np.stack([fftconvolve((e * curva([(0, 0.35), (T['pasada 1'][0], 0.45), (T['pasada 5'][0], 0.95), (T['primer plano'][0], 0.75), (a7, 1.0), (a8, 1.15), (DURACION, 1.3)]))[:, c], sala(3.2, 0.95, 0.024, 12)[:, c])[:len(e)] for c in (0, 1)], 1)
    y = seco + 0.30 * cab * curva([(0, 1.0), (30, 0.6), (DURACION, 0.4)]) + 0.34 * val
    y = filtro(y.astype(np.float32), 'high', 26)
    # compresor suave de conjunto
    n = int(0.10 * SR)
    p = np.convolve((y ** 2).mean(1), np.ones(n) / n, 'same')
    y = y * (10 ** (-np.maximum(10 * np.log10(p + 1e-9) + 21, 0) * (1 - 1 / 1.6) / 20))[:, None]
    # la mano en el fader: se acercan los susurros y el clímax sin perder el arco
    tr = {k: v[0] for k, v in T.items()}
    dB = curva([(0, 3.5), (tr['pasada 1'] - 0.8, 3.5), (tr['pasada 1'], 0), (tr['pasada 4'], 0), (tr['pasada 5'], 4.0), (tr['primer plano'] - 0.6, 4.0), (tr['primer plano'] + 1.5, 0),
                (tr['acabado'] - 0.1, 0), (tr['acabado'], -1.5), (tr['cierre'], -1.0), (tr['cierre'] + 2, 1.0), (DURACION, 2.0)])
    y = y * 10 ** (dB / 20)
    # el final se apaga; el principio no entra de golpe
    t = np.arange(len(y)) / SR
    y = y * (np.sin(np.pi / 2 * np.clip(t / 0.05, 0, 1)) * np.cos(np.pi / 2 * np.clip((t - (DURACION - 4.2)) / 4.1, 0, 1)) ** 1.5)[:, None]
    for _ in range(3):
        l, _c = sonoridad(y)
        y = y * 10 ** ((-16.0 - l) / 20)
    y, red = limita(y)
    l, c = sonoridad(y)
    log(f'  mezcla: {l:.1f} LUFS · pico {20 * np.log10(np.abs(y).max()):.1f} dBFS · el limitador quita como mucho {-20 * np.log10(red):.1f} dB')
    return y.astype(np.float32), c


if __name__ == '__main__':
    import soundfile as sf
    out = sys.argv[1]
    pis = None
    if '--pistas' in sys.argv:
        pis = os.path.splitext(out)[0] + '_pistas'
        os.makedirs(pis, exist_ok=True)
    y, c = mezcla(pis)
    sf.write(out, y, SR, subtype='PCM_24')
    print(out, round(len(y) / SR, 2), 's')
