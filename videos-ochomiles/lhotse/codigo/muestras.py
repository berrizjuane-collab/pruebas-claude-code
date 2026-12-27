"""muestras.py — los instrumentos de la obra: grabaciones reales de libre uso, y un músico que las toca.

    python3 muestras.py       → las descarga (una vez) y mide su afinación

  · violín y violonchelo solistas: colección tonejs-instruments (CC BY 3.0), paquetes de npm tonejs-instrument-violin y tonejs-instrument-cello-mp3
  · la orquesta de cámara: VSCO 2 Community Edition, de Versilian Studios (CC0), paquetes @minicut/music-samples-1 y -2 y tiny-orchestra

El músico no dispara notas sueltas. Cada nota empieza donde acaba la anterior, sin volver a atacar si van ligadas; se desliza un poco en los saltos;
cambia de arco cuando la nota es más larga que el brazo; y toca más oscuro cuando toca más flojo.
"""
import functools
import glob
import io
import os
import re
import subprocess
import tarfile
import urllib.request

import numpy as np
from numba import njit

SR = 48000
F32 = np.float32
AQUI = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(os.path.abspath(os.environ.get('LHOTSE_CACHE', os.path.join(AQUI, '..', 'cache'))), 'muestras')
NPM = 'https://registry.npmjs.org/'
PAQUETES = [('tonejs-instrument-violin/-/tonejs-instrument-violin-1.1.0.tgz', r'package/wav/(.+\.wav)$', 'violin/'),
            ('tonejs-instrument-cello-mp3/-/tonejs-instrument-cello-mp3-1.1.1.tgz', r'package/(.+\.mp3)$', 'chelo/'),
            ('tiny-orchestra/-/tiny-orchestra-0.2.0.tgz', r'package/samples/(.+\.mp3)$', 'camara/'),
            ('@minicut/music-samples-1/-/music-samples-1-1.0.0.tgz', r'package/VSCO-2-CE/(.+\.wav)$', 'vsco/'),
            ('@minicut/music-samples-2/-/music-samples-2-1.0.0.tgz', r'package/VSCO-2-CE/(.+\.wav)$', 'vsco/')]
SEMI = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
#               carpeta, patrón, octavas que hay que sumar al nombre
INSTR = dict(violin=('violin', r'^([A-G])(s|#)?(\d)', 0), chelo=('chelo', r'^([A-G])(s|#)?(\d)\.', 0),
             violas=('camara/violas', r'^([A-G])(s|#)?(\d)', 0), arpa=('camara/harp', r'^([A-G])(s|#)?(\d)', 0), clarinete=('camara/clarinet', r'^([A-G])(s|#)?(\d)', 0),
             fagot=('camara/bassoon', r'^([A-G])(s|#)?(\d)', 0), flauta=('camara/flute', r'^([A-G])(s|#)?(\d)', 0), oboe=('camara/oboe', r'^([A-G])(s|#)?(\d)', 0),
             bajo=('camara/basses', r'^([A-G])(s|#)?(\d)', 0), pizz=('camara/celliPizz', r'^([A-G])(s|#)?(\d)', 0), pizzv=('camara/violinsPizz', r'^([A-G])(s|#)?(\d)', 0),
             chelos=('vsco/Strings/Cello Section/susvib', r'^susvib_([A-G])(#)?(\d)_v1_1', 1), chelosf=('vsco/Strings/Cello Section/susvib', r'^susvib_([A-G])(#)?(\d)_v3_1', 1),
             violines=('vsco/Strings/Violin Section/susVib', r'^VlnEns_susVib_([A-G])(#)?(\d)_v1', 1), trompa=('vsco/Brass/F Horn/sus', r'^MOHorn_sus_([A-G])(#)?(\d)_v1_1', 1),
             trompaf=('vsco/Brass/F Horn/sus', r'^MOHorn_sus_([A-G])(#)?(\d)_v2_1', 1), timbal=('vsco/Percussion/Timpani', r'^()()()', 0))
n_ = lambda s: (lambda m: SEMI[m[1]] + (1 if m[2] else 0) + 12 * (int(m[3]) + 1))(re.match(r'([A-G])(#|s)?(-?\d)', s))


def baja():
    if os.path.exists(DIR + '/listo'):
        return
    for ruta, pat, a in PAQUETES:
        print('descargando', ruta.split('/')[-1], flush=True)
        t = tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(NPM + ruta, timeout=300).read()))
        for m in t:
            q = re.match(pat, m.name)
            if q and m.isfile() and '..' not in m.name:
                f = os.path.join(DIR, a, q[1])
                os.makedirs(os.path.dirname(f), exist_ok=True)
                open(f, 'wb').write(t.extractfile(m).read())
    open(DIR + '/listo', 'w').write('ok')


def _lee(f):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, F32).copy()


def _tono(x, nota):
    """la altura real de la grabación, en semitonos MIDI"""
    g = 440 * 2 ** ((nota - 69) / 12)
    w, F = int(max(.08, 6 / g) * SR), []
    for i in np.linspace(.35 * SR, max(.36 * SR, min(len(x) - w - 1, 3.2 * SR)), 24).astype(int):
        y = x[i:i + w]
        if len(y) < w:
            continue
        X = np.fft.rfft(y * np.hanning(w), 4 * w)
        a = np.fft.irfft(np.abs(X) ** 2)[:w]
        lo, hi = int(SR / g * .90), int(SR / g * 1.11) + 2
        k = lo + int(np.argmax(a[lo:hi]))
        if not 0 < k < w - 1:
            continue
        y0, y1, y2 = a[k - 1:k + 2]
        F.append(SR / (k + .5 * (y0 - y2) / (y0 - 2 * y1 + y2 - 1e-12)))
    return nota + 12 * np.log2(np.median(F) / g) if F else float(nota)


@functools.lru_cache(maxsize=None)
def banco(nombre):
    """→ {altura real: (audio, envolvente)}, ordenado"""
    baja()
    d, pat, oc = INSTR[nombre]
    f_ = f'{DIR}/banco_{nombre}.npz'
    if not os.path.exists(f_):
        o = {}
        for f in sorted(glob.glob(os.path.join(DIR, d, '*.*'))):
            m = re.match(pat, os.path.basename(f))
            if not m or not f.endswith(('.wav', '.mp3')):
                continue
            nota = SEMI[m[1]] + (1 if m[2] else 0) + 12 * (int(m[3]) + 1 + oc)
            x = _lee(f)
            e = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, 'same'))
            i = int(np.argmax(e > .02 * e.max()))
            x = x[max(0, i - 240):]
            o[f'{_tono(x, nota):.4f}'] = x
        np.savez(f_, **o)
    q = np.load(f_)
    r = []
    for k in sorted(q.files, key=float):
        x = q[k]
        e = np.sqrt(np.maximum(np.convolve(x ** 2, np.ones(3600) / 3600, 'same'), 1e-10)).astype(F32)
        r.append((float(k), x, e))
    return r


@njit(fastmath=True, cache=True)
def _lector(x, pos, o, g):
    """lectura cúbica de x en posiciones fraccionarias"""
    n = len(x)
    for i in range(len(pos)):
        p = pos[i]
        k = int(p)
        if k < 1 or k > n - 3:
            continue
        f = p - k
        a, b, c, d = x[k - 1], x[k], x[k + 1], x[k + 2]
        o[i] += g[i] * (b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a))))


def _curva(t, pts):
    return np.interp(t, [p[0] for p in pts], [p[1] for p in pts]).astype(F32)


def canta(nombre, notas, dur, exp=None, ligado=.075, empareja=.75, arco=None, tras=0.0, humano=1, seco=.10, oscuro=0.0):
    """una voz sola. notas: [(t, dura, altura, fuerza 0..1, '-' si va ligada a la anterior)]; exp: curva de expresión [(t, 0..1)]

    arco: segundos que aguanta un arco (si la nota dura más, se cambia). empareja: cuánto se aplana el hinchado propio de cada grabación.
    """
    r = np.random.default_rng(int(humano * 101 + len(notas)))
    B = banco(nombre)
    N = int((dur + 3) * SR)
    y = np.zeros(N, F32)
    for q, (t, d, h, v, *lig) in enumerate(notas):
        lig = bool(lig and lig[0])
        sig = q + 1 < len(notas) and len(notas[q + 1]) > 4 and bool(notas[q + 1][4]) and abs(notas[q + 1][0] - t - d) < .02
        real, x, e = min(B, key=lambda b: abs(b[0] - h) + (.35 if b[0] < h - .5 else 0))
        t0 = t + (0 if lig else r.normal(0, .006) * humano) - (ligado * .5 if lig else 0)
        fin = t + d + (ligado * .5 if sig else seco)
        vida = (len(x) / SR - .25) * 2 ** ((real - h) / 12)
        ar = min(vida - .3, arco or 99)
        trozos, a = [], t0
        while fin - a > ar + .25:                                        # cambio de arco: otro golpe de la misma nota, casi sin costura
            trozos.append((a, a + ar, True))
            a += ar - .10
        trozos.append((a, fin, False))
        for j, (a, b, _) in enumerate(trozos):
            n = int((b - a) * SR)
            if n < 32:
                continue
            tt = np.arange(n) / SR
            desv = np.full(n, h - real, np.float64)
            if lig and j == 0:                                           # el dedo llega deslizándose, más cuanto mayor es el salto
                s = np.clip(notas[q - 1][2] - h, -5, 5)
                desv += .55 * s * np.exp(-tt / .022) * (abs(s) > .5)
            desv += .035 * humano * np.sin(2 * np.pi * (.31 * (t + tt) + r.random()))
            salta = (.055 if lig or j else .0) * SR                       # ligada: se entra con la cuerda ya en marcha
            pos = salta + np.cumsum(2 ** (desv / 12))
            ref = np.median(e[int(.4 * SR):int(1.6 * SR)]) if len(e) > SR else e.max()
            k = np.clip(pos.astype(int), 0, len(e) - 1)
            g = np.clip((ref / np.maximum(e[k], ref * .22)), .4, 4.2) ** empareja * (v / ref) * .09
            sube, baja_ = (ligado if (lig or j) else .018 + .03 * (1 - v)), (ligado if (sig or j < len(trozos) - 1) else min(.35 * (b - a), seco + .05))
            env = np.sin(np.clip(tt / sube, 0, 1) * np.pi / 2) * np.sin(np.clip((b - a - tt) / baja_, 0, 1) * np.pi / 2)
            i0 = int(a * SR)
            c = max(0, -i0)
            if i0 + n > N:
                continue
            o = np.zeros(n, F32)
            _lector(x, pos, o, (g * env).astype(F32))
            y[i0 + c:i0 + n] += o[c:]
    y = y[:int(dur * SR)]
    t = np.arange(len(y)) / SR
    if exp:
        g = _curva(t, exp)
        y = _timbre(y, g, oscuro) * g
    elif oscuro:
        y = _timbre(y, np.full(len(y), 1 - oscuro, F32), oscuro)
    return y


def _timbre(y, g, oscuro=0.0):
    """más flojo es más oscuro: mezcla la señal con su versión sin agudos"""
    from scipy.signal import butter, sosfilt
    lo = sosfilt(butter(1, 1500 if oscuro < .5 else 700, 'low', fs=SR, output='sos'), y).astype(F32)
    k = np.clip(.72 - .8 * g + oscuro, 0, .96)
    return y * (1 - k) + lo * k


def puntea(nombre, notas, dur, cae=None):
    """arpa, pizzicato, timbal: se pulsan y se dejan sonar. notas: [(t, altura, fuerza)]"""
    B, y = banco(nombre), np.zeros(int((dur + 5) * SR), F32)
    for t, h, v in notas:
        real, x, e = min(B, key=lambda b: abs(b[0] - h))
        n = int(len(x) / 2 ** ((h - real) / 12)) - 4
        o = np.zeros(n, F32)
        g = np.full(n, v * .5 / max(e.max(), 1e-4) * .25, F32)
        if cae:
            g *= np.exp(-np.arange(n) / SR / cae).astype(F32)
        g[-2400:] *= np.linspace(1, 0, min(2400, n))[-min(2400, n):]
        _lector(x, 1 + np.arange(n) * 2 ** ((h - real) / 12), o, g)
        i = int(t * SR)
        if i < 0 or i >= len(y):
            continue
        n = min(n, len(y) - i)
        y[i:i + n] += o[:n]
    return y[:int(dur * SR)]


if __name__ == '__main__':
    baja()
    for k in INSTR:
        if k != 'timbal':
            b = banco(k)
            print(f'{k:10s}', len(b), 'notas reales:', ' '.join(f'{q[0]:.2f}' for q in b))
