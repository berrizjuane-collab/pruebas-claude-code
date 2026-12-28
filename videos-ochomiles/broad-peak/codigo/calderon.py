"""calderon.py — doce segundos fuera del compás: el 30 de julio de 2026.

    python3 calderon.py ../salida/musica.wav ../salida/musica_2026.wav              abre la obra por el compás 23 y la vuelve a cerrar
    python3 calderon.py ../salida/musica_2026.wav ../salida/fragmento.wav 78 101    corta un tramo para oírlo

La partitura de musica.py son veintitrés compases, uno por cada metro, y no se toca: hasta el segundo 83,6 y desde el 96,6 suenan sus mismas muestras.
Entre medias el pulso se para:

  · Se queda sola la nota de 2013, el fa sostenido de vidrio. Es la misma onda, sin costura: el oscilador se prolonga con su fase.
  · Hay viento, un poco de hielo y los pasos de los diez, cada uno cuando su bota pisa y tan lejos como se le ve.
  · La nieve no ruge: se oye el pincel. Y donde hay nieve nueva el sonido se apaga, primero lo agudo. Ni un golpe, ni un grito, ni un alud.
  · Con cada nombre entra una voz. Son diez y son la misma: igual nota, igual fuerza; y callan a la vez. Es un la, la primera nota del tema.
    En esta obra ese la siempre sube, y siempre vuelve a sonar. Aquí no sigue, y no vuelve.
"""
import sys

import numpy as np
import soundfile as sf

import fila as FI
import guion as GU
import musica as MU
import sonido as S

SR, F32 = S.SR, S.F32
T0, C = GU.c(23), GU.CALDERON
T1 = T0 + C
ANTES, DESPUES = 1.05, 1.0                                 # cuánto se anticipa el compás que vuelve, y cuánto tarda en callar lo de aquí
n_, hz = MU.n_, MU.hz


def curva(t, *p, liso=.25):
    """una curva por puntos (segundos, valor), sin esquinas"""
    from scipy.ndimage import gaussian_filter1d
    q = np.arange(t[0] - 2, t[-1] + 2, .01)
    v = gaussian_filter1d(np.interp(q, *zip(*p)), liso / .01)
    return np.interp(t, q, v).astype(F32)[:, None]


def sin_fin(N, ini, m, g, lado, seed, abre, parciales=((1, 1.0), (2.0, .16), (2.756, .10), (3.0, .05), (5.404, .035))):
    """la nota de vidrio que musica.nota_vidrio empezó en el segundo ini, sin principio ni fin: los mismos osciladores, con su misma fase"""
    r = np.random.default_rng(seed)
    i = np.arange(N) - int(round(ini * SR))
    t = i / SR
    vib = 1 + .0016 * np.sin(2 * np.pi * (4.1 + r.uniform(-.4, .4)) * t + r.uniform(0, 6)) * np.clip(t / 1.2, 0, 1)
    ac = np.cumsum(vib)
    ac -= ac[np.nonzero(i == 0)[0][0]] - 1 if (i == 0).any() else ac[0] - vib[0] - i[0]
    y = np.zeros((N, 2))
    for l, sg in ((0, -1), (1, 1)):
        for h, a in parciales:
            d = 1 + sg * abre * r.uniform(.0004, .0014)
            y[:, l] += a * np.sin(2 * np.pi * float(hz(m)) * h * d / SR * ac + r.uniform(0, 6.28))
    y += .05 * 2.5 * S.filtro(np.random.default_rng(seed + 1).standard_normal((N, 2)), 'band', (hz(m) * .9, hz(m) * 3.2))
    a = (lado + 1) * np.pi / 4
    return (y * g * np.array((np.cos(a), np.sin(a))) * 1.414 * .09).astype(F32)


def grave(x, f):
    """lo que queda de un sonido bajo la nieve"""
    return S.filtro(x, 'low', f, 3).astype(F32)


def pisada(seed, lejos):
    """una bota que se hunde despacio en nieve dura"""
    r = np.random.default_rng(seed)
    n = int(.46 * SR)
    t = np.arange(n) / SR
    x = S.filtro(r.standard_normal((n + 600, 1)), 'band', (300, 4200 / (1 + .06 * lejos)))[600:, 0]
    g = np.repeat(r.random(n // 330 + 1) ** 3.0, 330)[:n]
    x *= np.convolve(g, np.hanning(260) / 130, 'same') * np.sin(np.pi * np.clip(t / .46, 0, 1) ** .62) ** 1.2
    x += .5 * np.sin(2 * np.pi * 66 * t) * np.exp(-t / .05) * np.clip(t / .004, 0, 1)
    return x.astype(F32)


def abre(ap):
    """ap: la obra aprobada → la obra con el calderón dentro"""
    dur = GU.TOTAL
    N = int(round(dur * SR))
    i0, i1 = int(round(T0 * SR)), int(round(T1 * SR))
    t = np.arange(N) / SR
    y = {k: np.zeros((N, 2), F32) for k in ('cerca', 'nota', 'voces')}

    # ---- la nota. Sus dos copias son la de la obra: una con la fase de antes del corte y otra con la de después
    capas = []
    for k in range(2):
        v = sin_fin(N, MU.B(22, 1) + k * C, n_('F#4'), .92, 0, 97, .4) + sin_fin(N, MU.B(22, 2) + k * C, n_('F#5'), .22, -.5, 98, .6)
        capas.append(.24 * v + .16 * S.reverbera(v, 6.2, .30, .060, 6))
    a, b = int((T0 + 2.4) * SR), int((T0 + 3.0) * SR)                               # su volumen en la mezcla, medido donde ya está casi sola
    vol = float((ap[a:b] * capas[0][a:b]).sum() / (capas[0][a:b] ** 2).sum())
    m = np.clip((t - (T0 + 4.2)) / 1.6, 0, 1)[:, None]
    nota = vol * (capas[0] * np.cos(m * np.pi / 2) + capas[1] * np.sin(m * np.pi / 2)).astype(F32)
    bajo = curva(t, (T0 + 3.9, 0), (T0 + 5.3, 1), (T0 + 6.3, 1), (T1 - 1.2, .55), (T1, 0))              # cuánta nieve tiene encima
    y['nota'] = (nota * (1 - bajo) + grave(nota, 620) * bajo) * curva(t, (T0, 0), (T0 + .2, .06), (T0 + 1.8, .60), (T0 + 3.4, .46), (T0 + 5.3, .23), (T1 - 2.5, .22), (T1 - .4, .30), (T1 + .5, 0))

    # ---- el aire y el hielo
    a = int((T0 - .5) * SR)
    vi = S.viento([(0, .0), (.6, .010), (2.4, .022), (3.6, .032), (4.6, .042), (5.3, .024), (6.1, .007), (10.5, .005), (12.0, .008), (13.4, 0)], C + 2.0, 26)
    nieve = S.filtro(np.random.default_rng(30).standard_normal((len(vi), 2)), 'band', (2600, 8200)) * curva(np.arange(len(vi)) / SR, (0, 0), (3.9, 0), (4.9, .0036), (5.7, .0022), (6.6, 0))
    y['cerca'][a:a + len(vi)] += vi + nieve.astype(F32)
    MU.escarcha(y['cerca'], T0 + .06, T0 + 1.25, lambda u: 8 + 44 * np.sin(np.pi * min(1, u)) ** 2, .010, 31)
    # el pincel: primero la luz, desde las dos cumbres; luego la nieve, cada pasada más ancha y más sorda
    for q, d, g, p, bd in ((.12, .50, .012, 1, (900, 5200)), (.30, .55, .012, -1, (900, 5200)), (.62, .70, .010, 1, (700, 4600)), (3.74, .80, .012, -1, (900, 5600)), (4.12, .95, .015, 1, (620, 4200)), (4.58, 1.10, .017, -1, (420, 3000)), (5.06, 1.20, .013, 1, (260, 1900))):
        MU.pon(y['cerca'], T0 + q, MU.cepillo(d, int(300 + 100 * q), g, p, bd))
    # los pasos: cada bota, cuando pisa
    for k in range(FI.N):
        for j in range(-1, 9):
            q = FI.T * (.46 + j) - FI.FASE[k] / 12 * FI.T
            if not (.70 if k == 0 else 1.45) < q < 4.9:
                continue
            cam, _ = FI.camino(q)
            s = FI.en(FI.sitio(k, q), 0)
            d = float(np.linalg.norm(s - cam.o))
            x = cam.pon(s[None])[0]
            if x[2] < .5 or not -200 < x[0] < 2120:
                continue
            MU.pon(y['cerca'], T0 + q, MU.pan(.060 * (3.75 / d) ** .80 * pisada(700 + 20 * k + j, d), np.clip(x[0] / 960 - 1, -1, 1) * .7))

    # ---- los diez
    import nombres
    e0, cada, _ = GU.ESCRIBE
    for k, (x, _y) in enumerate(nombres.sitios()):
        p = np.clip((x + 150) / 960 - 1, -1, 1) * .75
        MU.nota_vidrio(y['voces'], e0 + cada * k, T1 - .75, n_('A4'), .056, p, .42, 1.45, 400 + k, abre=.8, aire=.10)
        m = int(1.6 * SR)
        q = np.arange(m) / SR
        toque = np.sin(2 * np.pi * hz(n_('A4')) * q) * np.exp(-q / .38) + .30 * np.sin(2 * np.pi * hz(n_('A5')) * 1.001 * q) * np.exp(-q / .22)
        MU.pon(y['voces'], e0 + cada * k, MU.pan(.0040 * toque * np.clip(q / .012, 0, 1), p))
        MU.pon(y['cerca'], e0 + cada * k, MU.cepillo(.62, 500 + k, .0050, -1, (1100, 5200)))             # y el pincel que lo escribe, el mismo para los diez

    x = y['nota'] + y['cerca'] + .30 * S.reverbera(y['cerca'], 3.6, .42, .028, 5) + .62 * y['voces'] + .55 * S.reverbera(y['voces'], 6.2, .30, .060, 6)
    x = S.filtro(x, 'high', 28).astype(F32)
    x[:i0] = 0
    x *= np.clip((t - T0) / .25, 0, 1).astype(F32)[:, None] ** 1.5 * (.5 + .5 * np.cos(np.pi * np.clip((t - T1 + .15) / (DESPUES + .15), 0, 1))).astype(F32)[:, None]

    # ---- la obra, abierta por su línea de compás
    z = np.zeros((N, 2), F32)
    z[:i0] = ap[:i0]
    n = int(2.6 * SR)                                                               # lo que venía sonando se apaga solo
    z[i0:i0 + n] += ap[i0:i0 + n] * (.5 + .5 * np.cos(np.pi * np.arange(n) / n)).astype(F32)[:, None] ** 1.35
    m = min(N - i1, len(ap) - i0)
    z[i1:i1 + m] += ap[i0:i0 + m]
    n = int(ANTES * SR)                                                             # y el compás que falta se oye venir
    z[i1 - n:i1] += ap[i0 - n:i0] * (np.sin(np.pi / 2 * np.arange(n) / n) ** 2.6).astype(F32)[:, None]
    return z + x, x


if __name__ == '__main__':
    ap, sr = sf.read(sys.argv[1], dtype='float32')
    assert sr == SR
    if len(sys.argv) > 3:
        a, b = (int(float(q) * SR) for q in sys.argv[3:5])
        x = ap[a:b].copy()
        f = int(.6 * SR)
        x[:f] *= np.linspace(0, 1, f)[:, None] ** 1.5
        x[-f:] *= np.linspace(1, 0, f)[:, None] ** (1.5 if b < len(ap) else 0)
        sf.write(sys.argv[2], x, SR, subtype='PCM_24')
        sys.exit()
    assert abs(len(ap) / SR - GU.SIN_CALDERON) < .01, 'hace falta la obra sin el calderón (musica.py)'
    x, solo = abre(ap)
    L, c = S.sonoridad(x)
    print(f'LUFS {L:.1f} · pico real {20 * np.log10(S.pico_real(x)):.2f} dBTP · pico de lo nuevo {20 * np.log10(np.abs(solo).max()):.1f} dB')
    sf.write(sys.argv[2], x, SR, subtype='PCM_24')
