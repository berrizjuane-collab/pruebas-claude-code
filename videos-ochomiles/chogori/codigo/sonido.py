"""sonido.py — instrumentos, síntesis propia y mezcla. Lo musical está en musica.py.

Los instrumentos muestreados suenan con FluidSynth y MuseScore_General (licencia MIT). La piedra, la línea, el viento y el
hielo son síntesis propia. La sala, el limitador y la medida de sonoridad vienen de los videos anteriores de la serie.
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
CACHE = os.environ.get('CHOGORI_CACHE', os.path.join(AQUI, '..', 'cache'))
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


# ---------------------------------------------------------------- síntesis
def hz(n):
    return 440 * 2 ** ((n - 69) / 12)


def piedra(golpes, dur, seed=8611):
    """litófono: una losa de roca golpeada. Modos de barra libre (1 : 2,756 : 5,404 : 8,933), secos y cortos.
    golpes: (t, nota, fuerza, pan)"""
    r = np.random.default_rng(seed)
    y = np.zeros((int(dur * SR), 2), F32)
    for t0, nota, v, pan in golpes:
        f, n0 = hz(nota), int(t0 * SR)
        n = min(int(3.2 * SR), len(y) - n0)
        if n <= 0:
            continue
        t = np.arange(n) / SR
        cola = 1.15 * (330 / f) ** .45
        s = np.zeros(n)
        for h, a, c in ((1, 1.0, 1.0), (1.004, .35, .8), (2.756, .42, .30), (5.404, .20, .13), (8.933, .10, .07), (13.34, .05, .04)):
            if f * h < 15000:
                s += a * np.sin(2 * np.pi * f * h * t + r.uniform(0, 6.28)) * np.exp(-t / (cola * c))
        m = int(.03 * SR)                                                                                       # el canto que golpea: polvo y un chasquido
        k = sosfilt(butter(2, (900, 5200), 'band', fs=SR, output='sos'), r.standard_normal(m)) * np.exp(-np.arange(m) / SR / .005)
        s[:m] += .55 * k[:n]
        s *= np.clip(t / .0008, 0, 1)
        p = (pan + 1) * np.pi / 4
        y[n0:n0 + n] += (.22 * v * s[:, None] * np.array([np.cos(p), np.sin(p)])).astype(F32)
    return y


def linea(curva, dur, nota=88, seed=1856):
    """la línea naranja, sonando: una sola nota tenida, como un arco que no se levanta. curva: (t, nivel, tensión 0..1)"""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    niv, ten = (np.interp(t, [q[0] for q in curva], [q[k] for q in curva]) for k in (1, 2))
    y = np.zeros((n, 2), F32)
    lento = lambda f: sosfilt(butter(1, f, 'low', fs=SR, output='sos'), r.standard_normal(n)) * np.sqrt(SR / f) * .5
    for lado in (0, 1):
        f = hz(nota) * (1 + .0006 * lento(1.5) * (1 + 2 * ten) + (.0011 if lado else -.0011) * ten)
        fase = 2 * np.pi * np.cumsum(f) / SR
        s = np.sin(fase) + (.18 + .40 * ten) * np.sin(2 * fase + 1) + (.05 + .30 * ten) * np.sin(3 * fase + 2) + .12 * ten * np.sin(5 * fase)
        crin = sosfilt(butter(2, (hz(nota) * .8, hz(nota) * 3.2), 'band', fs=SR, output='sos'), r.standard_normal(n))
        y[:, lado] = (s * (1 + .22 * lento(6.0)) + (.16 + .5 * ten) * crin) * niv * .08
    return y


def grave(golpes, dur):
    """un golpe hondo: el peso de la montaña al apoyarse. (t, nota, fuerza, segundos)"""
    y = np.zeros((int(dur * SR), 2), F32)
    for t0, nota, v, cola in golpes:
        n0 = int(t0 * SR)
        n = min(int(cola * 2.2 * SR), len(y) - n0)
        t = np.arange(n) / SR
        fase = 2 * np.pi * np.cumsum(hz(nota) * (1 + .55 * np.exp(-t / .035))) / SR
        s = np.sin(fase) + .45 * np.sin(2 * fase) * np.exp(-t / (cola * .5)) + .22 * np.sin(3 * fase) * np.exp(-t / (cola * .28))
        y[n0:n0 + n] += (.42 * v * np.tanh(1.5 * s * np.exp(-t / (cola * .55))) * np.clip(t / .004, 0, 1))[:, None].astype(F32)
    return y


def crujido(ts, dur, seed=2008):
    """hielo que avisa: racimos de chasquidos secos con resonancia de cámara grande. (t, fuerza)"""
    r = np.random.default_rng(seed)
    y = np.zeros((int(dur * SR), 2), F32)
    for t0, v in ts:
        for q in np.cumsum(r.exponential(.018, r.integers(9, 20))):
            i, m = int((t0 + q) * SR), int(.12 * SR)
            if i + m > len(y):
                continue
            t = np.arange(m) / SR
            f = r.uniform(260, 1900)
            g = np.sin(2 * np.pi * f * t * (1 - .25 * t / .12)) * np.exp(-t / r.uniform(.004, .028)) + .5 * r.standard_normal(m) * np.exp(-t / .002)
            p = (r.uniform(-.8, .8) + 1) * np.pi / 4
            y[i:i + m] += (.16 * v * r.uniform(.2, 1) ** 1.6 * g[:, None] * np.array([np.cos(p), np.sin(p)])).astype(F32)
    return y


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


def alud(t0, largo, dur, seed=9):
    """primero cruje, luego llega: el grave se abre y arrastra el agudo"""
    r = np.random.default_rng(seed)
    y = np.zeros((int(dur * SR), 2), F32)
    n0, n = int(t0 * SR), min(int(largo * SR), int(dur * SR) - int(t0 * SR))
    t = np.arange(n) / SR
    u = t / largo
    for f0, f1, a, p0, p1 in ((28, 75, 2.6, 0.10, 0.50), (75, 240, 1.3, 0.16, 0.46), (240, 900, 0.50, 0.24, 0.42), (900, 4200, 0.15, 0.30, 0.40)):
        env = np.clip(u / p1, 0, 1) ** (1 + 5 * p0) * np.clip((1 - u) / (1 - p1), 0, 1) ** 1.7
        for lado in (0, 1):
            x = sosfilt(butter(2, (f0, f1), 'band', fs=SR, output='sos'), r.standard_normal(n))
            g = uniform_filter1d(np.abs(r.standard_normal(n)), 2400)
            y[n0:n0 + n, lado] += (a * x * env * (0.5 + 0.8 * g)).astype(F32)
    return y


def rasgueo(trazos, dur, banda=(1800, 7000), grano=95.0, seed=4):
    """tiza o lápiz: el roce salta a tirones, como salta la mina sobre el papel. (t, segundos, fuerza, pan)"""
    r = np.random.default_rng(seed)
    y = np.zeros((int(dur * SR), 2), F32)
    for t0, d, v, pan in trazos:
        n0, n = int(t0 * SR), int((d + .02) * SR)
        n = min(n, len(y) - n0)
        t = np.arange(n) / SR
        x = sosfilt(butter(2, banda, 'band', fs=SR, output='sos'), r.standard_normal(n + 400))[400:]
        f = grano * (1 + .35 * np.sin(np.pi * np.clip(t / d, 0, 1)))
        tir = .45 + .55 * np.clip(np.sin(2 * np.pi * np.cumsum(f) / SR + r.uniform(0, 6)), 0, 1) ** .7
        tir *= .7 + .5 * np.interp(t, np.linspace(0, d + .02, 9), r.random(9))
        env = np.clip(t / .006, 0, 1) * np.clip((d + .02 - t) / .02, 0, 1) * np.sin(np.pi * np.clip(.12 + .80 * t / d, 0, 1)) ** .6
        p = (pan + 1) * np.pi / 4
        y[n0:n0 + n] += (v * x * tir * env)[:, None].astype(F32) * np.array([np.cos(p), np.sin(p)], F32)
    return y


def soplo(ts, dur, seed=6):
    """aire que pasa: un aliento, una ráfaga, algo grande que se mueve. (t, segundos, fuerza, frecuencia al empezar, al acabar, dónde está el máximo 0..1, pan)"""
    r = np.random.default_rng(seed)
    y = np.zeros((int(dur * SR), 2), F32)
    for t0, d, v, f0, f1, m, pan in ts:
        n0 = int(t0 * SR)
        n = min(int(d * SR), len(y) - n0)
        u = np.arange(n) / n
        env = np.where(u < m, (u / m) ** 2, np.clip((1 - u) / (1 - m), 0, 1) ** 1.6)
        for lado, g in ((0, np.cos((pan + 1) * np.pi / 4)), (1, np.sin((pan + 1) * np.pi / 4))):
            x, out = r.standard_normal(n + 2000), np.zeros(n)
            for k in range(8):                                                                                # el centro de la banda se mueve: ocho tramos que se cruzan
                f = f0 * (f1 / f0) ** (k / 7)
                b = sosfilt(butter(2, (f * .62, min(f * 1.6, 20000)), 'band', fs=SR, output='sos'), x)[2000:]
                out += b * np.clip(1 - np.abs(u * 7 - k), 0, 1)
            y[n0:n0 + n, lado] += (v * g * out * env).astype(F32)
    return y


def latigo(ts, dur, seed=12):
    """una cuerda que se tensa de golpe. (t, fuerza, nota)"""
    r = np.random.default_rng(seed)
    y = np.zeros((int(dur * SR), 2), F32)
    for t0, v, nota in ts:
        n0, n = int(t0 * SR), int(.9 * SR)
        t = np.arange(n) / SR
        x = r.standard_normal((n, 2))
        s = sosfilt(butter(2, (700, 9000), 'band', fs=SR, output='sos'), x, axis=0) * (np.exp(-t / .006) + .12 * np.exp(-t / .05))[:, None]
        f = hz(nota) * (1 + .20 * np.exp(-t / .05))
        fase = 2 * np.pi * np.cumsum(f) / SR
        q = sum(a * np.sin(h * fase + h) * np.exp(-t * (5 + 3 * h)) for h, a in ((1, 1.0), (2, .7), (3, .5), (4, .35), (5, .25), (7, .15)))
        y[n0:n0 + n] += (v * (.55 * s + .30 * q[:, None]) * np.clip(t / .0006, 0, 1)[:, None]).astype(F32)
    return y


def cae(t0, d, dur, n0=88, n1=64, v=1.0):
    """la línea que se suelta: la misma nota, cayendo como cae un palo"""
    y = np.zeros((int(dur * SR), 2), F32)
    i, n = int(t0 * SR), int(d * SR)
    u = np.arange(n) / n
    f = hz(n0 + (n1 - n0) * u ** 2.1)
    fase = 2 * np.pi * np.cumsum(f) / SR
    y[i:i + n] += (.08 * v * (np.sin(fase) + .22 * np.sin(2 * fase + 1) + .06 * np.sin(3 * fase)) * np.clip(u / .02, 0, 1) * np.clip((1 - u) / .03, 0, 1) * (.35 + .65 * u))[:, None].astype(F32)
    return y


# ---------------------------------------------------------------- mezcla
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
