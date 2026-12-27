"""sonido.py — sala, aire, limitador y medida de sonoridad. Lo musical está en musica.py y los instrumentos, en muestras.py.

De videos-ochomiles/nanga-parbat vienen la sala, el limitador y la medida (BS.1770); el pincel, la cuerda, el hielo y el esquí son de aquí.
"""
import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, lfilter, resample_poly, sosfilt

SR = 48000
F32 = np.float32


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


# ---------------------------------------------------------------- ruidos de la pintura y de la montaña
def _env(n, sube, baja):
    t = np.arange(n) / SR
    d = n / SR
    return (np.clip(t / sube, 0, 1) ** 1.4 * np.clip((d - t) / baja, 0, 1) ** 1.6).astype(F32)


def pincel(dur, seed=1, f0=700, f1=2600, sube=.04, baja=.25, cerdas=.6):
    """una brocha casi seca que arrastra: ruido en banda que barre, roto por las cerdas"""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / n
    y = np.zeros(n, F32)
    for k in range(5):
        a = f0 * (f1 / f0) ** (k / 4)
        x = sosfilt(butter(2, (a * .75, a * 1.35), 'band', fs=SR, output='sos'), r.standard_normal(n))
        y += (x * np.exp(-((t - .15 - .17 * k) / .34) ** 2) * (1.0 - .12 * k)).astype(F32)
    roto = np.interp(np.arange(n), np.arange(0, n + 700, 700), r.random(n // 700 + 2)[:len(np.arange(0, n + 700, 700))])
    return y * (1 - cerdas + cerdas * roto ** 2 * 1.8).astype(F32) * _env(n, sube, baja) * .3


def hielo(seed=1, dur=.35, f=2300):
    """una punta que entra en hielo duro: golpe corto, crujido y cristales"""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = sosfilt(butter(2, (180, 900), 'band', fs=SR, output='sos'), r.standard_normal(n)) * np.exp(-t / .018) * 1.6
    y += sosfilt(butter(2, (f, f * 2.6), 'band', fs=SR, output='sos'), r.standard_normal(n)) * np.exp(-t / .045) * .55
    for _ in range(7):
        a, g = r.uniform(2600, 7600), r.uniform(.02, .16)
        y += np.where(t > g, np.sin(2 * np.pi * a * t) * np.exp(-np.clip(t - g, 0, None) / r.uniform(.006, .03)), 0) * r.uniform(.03, .12)
    return y.astype(F32) * .5


def mosqueton(seed=1):
    """un cierre que muerde la cuerda: dos chasquidos de metal pequeño"""
    r = np.random.default_rng(seed)
    n = int(.5 * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for g, a in ((0, 1.0), (.085, .7)):
        for f, d in ((2870, .05), (4410, .035), (6120, .022), (8300, .012), (1530, .03)):
            y += np.where(t > g, np.sin(2 * np.pi * f * r.uniform(.99, 1.01) * (t - g)) * np.exp(-np.clip(t - g, 0, None) / d), 0) * a * r.uniform(.5, 1)
        y += np.where(t > g, r.standard_normal(n) * np.exp(-np.clip(t - g, 0, None) / .004), 0) * a * .8
    return (y * .12).astype(F32)


def canto(dur, seed=1, fuerza=1.0):
    """los cantos de los esquís abriendo nieve dura: aire que crece hasta el centro del viraje y se corta"""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / n
    x = r.standard_normal(n)
    y = sosfilt(butter(2, (900, 5200), 'band', fs=SR, output='sos'), x) * .8 + sosfilt(butter(2, (260, 700), 'band', fs=SR, output='sos'), x) * .9
    return (y * np.sin(np.pi * np.clip(t, 0, 1) ** .7) ** 2 * (.8 + .2 * np.sin(2 * np.pi * 31 * t * dur))).astype(F32) * .30 * fuerza


def pon(y, x, t, g=1.0, pan=0.0):
    """suma x (mono) en y (estéreo) desde el segundo t"""
    i = int(t * SR)
    if i < 0:
        x, i = x[-i:], 0
    n = min(len(x), len(y) - i)
    if n > 0:
        a = (pan + 1) * np.pi / 4
        y[i:i + n, 0] += x[:n] * g * np.cos(a) * 1.414
        y[i:i + n, 1] += x[:n] * g * np.sin(a) * 1.414
    return y
