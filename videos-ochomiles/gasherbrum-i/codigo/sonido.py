"""sonido.py — instrumentos, síntesis propia y mezcla. Lo musical está en musica.py.

El laúd, la madera de nogal, los cajones, la nieve y el viento son síntesis propia; pizzicatos, marimba, contrabajo y arcos suenan con
FluidSynth y MuseScore_General (licencia MIT). La sala, el limitador y la medida de sonoridad vienen de videos-ochomiles/manaslu.
"""
import hashlib
import os
import subprocess
import tempfile

import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, lfilter, resample_poly, sosfilt

SR = 48000
F32 = np.float32
AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('CACHE_VIDEO', os.path.join(AQUI, '..', 'cache'))
SF = next((f for f in ('/usr/share/sounds/sf3/MuseScore_General_Full.sf3', '/usr/share/sounds/sf3/MuseScore_General.sf3') if os.path.exists(f)), None)


def toca(notas, prog, dur, expr=None):
    """[(t, dur, nota, vel)] → audio (n, 2), seco. En caché: solo se vuelve a tocar lo que cambia"""
    import mido
    import soundfile as sf
    f_ = os.path.join(CACHE, 'mus', hashlib.sha1(repr((notas, prog, expr, dur, SF)).encode()).hexdigest()[:16] + '.npy')
    if os.path.exists(f_):
        return np.load(f_)
    ev = [(0.0, 0, mido.Message('program_change', program=prog)), (0.0, 1, mido.Message('control_change', control=7, value=110))]
    for t, d, n, v in notas:
        ev += [(t, 3, mido.Message('note_on', note=int(n), velocity=int(np.clip(v, 1, 127)))), (t + d, 2, mido.Message('note_off', note=int(n)))]
    if expr:
        e = sorted(expr)
        tt = np.arange(0, dur, 0.04)
        for t, x in zip(tt, np.interp(tt, [p[0] for p in e], [p[1] for p in e])):
            ev.append((t, 1, mido.Message('control_change', control=11, value=int(np.clip(127 * x, 0, 127)))))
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
        subprocess.run(['fluidsynth', '-ni', '-q', '-g', '0.5', '-r', str(SR), '-R', '0', '-C', '0', '-O', 'float', '-T', 'wav',
                        '-F', d + '/p.wav', SF, d + '/p.mid'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        x = sf.read(d + '/p.wav', dtype='float32')[0]
    n = int(dur * SR)
    y = np.zeros((n, 2), F32)
    y[:min(n, len(x))] = x[:n]
    os.makedirs(os.path.dirname(f_), exist_ok=True)
    np.save(f_, y)
    return y


def filtro(x, tipo, f, orden=2):
    return sosfilt(butter(orden, f, tipo, fs=SR, output='sos'), x, axis=0).astype(F32)


def viento(curva, dur, seed=3):
    """aire de altura: ruido con una banda que sube y baja"""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros((n, 2), F32)
    for f0, f1, vel, a in ((180, 420, 0.13, 1.0), (420, 950, 0.19, 0.7), (950, 2300, 0.27, 0.34)):
        for lado in (0, 1):
            x = sosfilt(butter(2, (f0, f1), 'band', fs=SR, output='sos'), r.standard_normal(n))
            y[:, lado] += (a * x * (0.45 + 0.55 * np.sin(2 * np.pi * vel * t + r.uniform(0, 6.28)) ** 2)).astype(F32)
    return y * np.interp(t, [p[0] for p in curva], [p[1] for p in curva]).astype(F32)[:, None] * 0.5


def sala(rt, brillo, pre, seed):
    r = np.random.default_rng(seed)
    n = int((rt * 1.35 + 0.05) * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2), F32)
    for f0, f1, k in ((60, 500, 1.10), (500, 2500, 1.0), (2500, 6000, 0.70 * brillo), (6000, 14000, 0.42 * brillo)):
        x = sosfilt(butter(2, (f0, f1), 'band', fs=SR, output='sos'), r.standard_normal((n, 2)), axis=0)
        out += (x * np.exp(-6.9 * t / (rt * k))[:, None] * (0.55 if f0 > 2500 else 1.0)).astype(F32)
    out *= (1 - np.exp(-t / 0.012))[:, None]
    out = np.concatenate([np.zeros((int(pre * SR), 2), F32), out])
    return out / np.sqrt((out ** 2).sum(0)).max()


def reverbera(x, *a):
    s = sala(*a)
    return np.stack([fftconvolve(x[:, c], s[:, c])[:len(x)] for c in (0, 1)], 1).astype(F32)


def ancho(x, pan=0.0, w=1.0):
    m, s = x.mean(1), 0.5 * (x[:, 0] - x[:, 1]) * w
    a = (pan + 1) * np.pi / 4
    return np.stack([(m + s) * np.cos(a) * 1.414, (m - s) * np.sin(a) * 1.414], 1).astype(F32)


def sonoridad(x):
    """LUFS integrados (BS.1770, doble compuerta)"""
    y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x, axis=0)
    y = lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], y, axis=0)
    b, h = int(0.4 * SR), int(0.1 * SR)
    c = np.concatenate([[0], np.cumsum((y ** 2).sum(1))])
    e = (c[b::h] - c[:-b:h][:len(c[b::h])]) / b
    L = -0.691 + 10 * np.log10(e + 1e-12)
    g = e[L > -70]
    u = -0.691 + 10 * np.log10(g.mean()) - 10
    return -0.691 + 10 * np.log10(e[L > u].mean()), L


def pico_real(x):
    return float(np.abs(resample_poly(x, 4, 1, axis=0)).max())


def limita(x, techo=0.84, mira=0.004, suelta=0.12):
    p = np.abs(resample_poly(x, 4, 1, axis=0)).max(1)
    p = p[:len(p) // 4 * 4].reshape(-1, 4).max(1)[:len(x)]
    g = np.minimum(1, techo / np.maximum(p, 1e-6))
    k = int(mira * SR)
    g = -maximum_filter1d(-g, 2 * k + 1)
    a = np.exp(-1 / (suelta * SR))
    o, e = np.empty_like(g), 1.0
    for i in range(len(g)):
        e = g[i] if g[i] < e else min(g[i], 1 - (1 - e) * a)
        o[i] = e
    return (x * uniform_filter1d(o, k)[:, None]).astype(F32), float(o.min())


# ------------------------------------------------------------------ síntesis propia
from numba import njit                                                                          # noqa: E402


@njit(cache=True)
def _pulsada(exc, n, N, ap, g, lp):
    """una cuerda: una línea de retardo que se escucha a sí misma. ap: paso todo para la afinación; lp: cuánto se apaga el brillo"""
    b = np.zeros(N)
    o = np.zeros(n)
    k, x1, y1, z1 = 0, 0.0, 0.0, 0.0
    for i in range(n):
        x = b[k]
        z = (1 - lp) * x + lp * z1                       # el roce del aire y del puente
        z1 = x
        y = ap * (z - y1) + x1                           # la fracción de muestra que afina
        x1, y1 = z, y
        v = g * y + (exc[i] if i < len(exc) else 0.0)
        b[k] = v
        o[i] = v
        k = (k + 1) % N
    return o


CUERPO = ((98, 9, .9), (187, 13, 1.0), (268, 16, .75), (392, 18, .55), (545, 20, .42), (760, 22, .30), (1130, 24, .22), (1690, 24, .14))     # la caja de madera: Hz, Q, nivel


def _caja_(x):
    y = x * .62
    for f, q, a in CUERPO:
        w = 2 * np.pi * f / SR
        al = np.sin(w) / (2 * q)
        y = y + a * .55 * lfilter([al, 0, -al], [1 + al, -2 * np.cos(w), 1 - al], x)
    return y


def laud(nota, dur, vel=.7, seed=0, tapado=0.0, punto=.17, doble=True):
    """una nota de laúd: dos cuerdas de tripa casi iguales sobre una caja de nogal. nota en MIDI (admite decimales); tapado 0..1: la palma sobre el puente"""
    r = np.random.default_rng(int(seed) * 977 + int(nota * 10))
    f0 = 440 * 2 ** ((nota - 69) / 12)
    n = int((dur + .9) * SR)
    o = np.zeros(n)
    for c, (cen, ret, a) in enumerate(((-1.6, 0.0, 1.0), (2.1, .0038, .72)) if doble else ((0, 0, 1.0),)):
        f = f0 * 2 ** (cen / 1200)
        lp = np.clip(.18 + .20 * (1 - vel) + .22 * tapado, 0, .5)
        # el filtro de brillo retrasa lp muestras: se descuentan antes de afinar
        w = 2 * np.pi * f / SR
        fase = np.arctan2(lp * np.sin(w), 1 - lp + lp * np.cos(w)) / w
        T = SR / f - fase
        N = int(T - .35)
        d = T - N
        ap = (1 - d) / (1 + d)
        t60 = np.interp(nota, (38, 50, 62, 74, 88), (5.2, 4.2, 3.0, 2.0, 1.1)) * (1 - .90 * tapado)
        g = 10 ** (-3 / (t60 * f))
        # la púa: un soplo de ruido, más blando cuanto más piano, y pulsado cerca del puente
        m = int(N * 1.0)
        e = r.uniform(-1, 1, m)
        co = np.interp(vel, (0, 1), (.62, .18))
        e = lfilter([1 - co], [1, -co], e)
        p = max(1, int(N * punto))
        e = np.concatenate([e, np.zeros(p)])
        e[p:] -= .92 * e[:-p].copy() if p < len(e) else 0
        e = e / (np.sqrt((e ** 2).mean()) + 1e-9) * .30
        q = _pulsada(e, n, N, ap, g, lp)
        k = int(ret * SR)
        o[k:] += a * q[:n - k]
    # la yema: un golpecito sordo al soltar
    u = int(.012 * SR)
    o[:u] += .10 * vel * r.uniform(-1, 1, u) * np.exp(-np.arange(u) / (.0022 * SR))
    o = _caja_(o)
    t = np.arange(n) / SR
    o *= np.clip((dur + .5 - t) / .5, 0, 1) ** 1.5 if tapado == 0 else np.clip((dur + .12 - t) / .12, 0, 1)
    return (o * vel ** 1.25).astype(F32)


def modos(fs, dec, amp, dur, seed=0, golpe=.25, blando=.0009):
    """un objeto rígido golpeado: suma de modos que se apagan, y el toque"""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    o = np.zeros(n)
    for f, d, a in zip(fs, dec, amp):
        o += a * np.sin(2 * np.pi * f * (1 + r.normal(0, .004)) * t + r.uniform(0, .6)) * np.exp(-t / d)
    c = r.uniform(-1, 1, n) * np.exp(-t / .0035)
    o += golpe * sosfilt(butter(2, (500, 5200), 'band', fs=SR, output='sos'), c)
    return (o * (1 - np.exp(-t / blando))).astype(F32)


def nudillo(alto=1.0, seed=0, vel=1.0):
    """los nudillos sobre una tabla de nogal"""
    f = np.array((212, 388, 561, 834, 1215, 1702)) * alto
    return vel * modos(f, np.array((.060, .048, .036, .026, .018, .012)), (.9, 1.0, .55, .36, .22, .12), .5, seed, .30 * vel)


def yema(alto=1.0, seed=0, vel=1.0):
    """la punta del dedo sobre un listón fino de la celosía"""
    f = np.array((690, 1185, 1840, 2710)) * alto
    return vel * modos(f, np.array((.030, .022, .014, .009)), (1.0, .55, .3, .15), .25, seed, .22 * vel, .0005)


def cajon(nota, seed=0, vel=1.0):
    """un cajón de madera cargado que cae en su sitio: el golpe tiene altura, y detrás suenan las tablas"""
    f0 = 440 * 2 ** ((nota - 69) / 12)
    r = np.random.default_rng(seed + 50)
    o = modos((f0, f0 * 2.02, f0 * 3.1, f0 * 4.35, f0 * 6.2), (.23, .13, .07, .045, .03), (1.0, .50, .28, .17, .10), .9, seed, .5, .0012)
    for k in range(3):
        a = nudillo(r.uniform(.62, .95), seed + k, .16)
        j = int((.012 + .017 * k + r.uniform(0, .008)) * SR)
        m = min(len(a), len(o) - j)
        o[j:j + m] += a[:m]
    return (vel * o).astype(F32)


def soplo(dur, f0, f1, curva, seed=0, q=1.2):
    """aire o nieve: ruido cuyo color va de f0 a f1; curva: [(segundo, nivel)]"""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    x = r.standard_normal((n, 2))
    o = np.zeros((n, 2), F32)
    P = 960
    ven = np.hanning(2 * P)[:, None]
    for i in range(0, n - 2 * P, P):
        f = f0 * (f1 / f0) ** (i / max(n - 2 * P, 1))
        lo, hi = max(40, f / 2 ** (.5 * q)), min(SR * .47, f * 2 ** (.5 * q))
        o[i:i + 2 * P] += (sosfilt(butter(2, (lo, hi), 'band', fs=SR, output='sos'), x[i:i + 2 * P], axis=0) * ven).astype(F32)
    t = np.arange(n) / SR
    return o * np.interp(t, [c[0] for c in curva], [c[1] for c in curva]).astype(F32)[:, None]
