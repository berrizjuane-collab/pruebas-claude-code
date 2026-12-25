"""musica_prueba.py — lo que se puede comprobar de la música sin oídos.   python musica_prueba.py ../salida/musica.wav

  1. que el tema esté en todas las escenas, con sus notas y en su sitio del compás (se mira en la partitura);
  2. que esté tapado hasta el final y al descubierto después (se mide en el sonido: cuánto pesa cada nota suya frente a lo más fuerte);
  3. sonoridad, picos, reparto entre los dos lados en 2012 y silencio al acabar.
"""
import sys

import numpy as np
import soundfile as sf

import musica as M
import sonido as S

y, sr = sf.read(sys.argv[1], dtype='float32')


class Muda(M.Mesa):
    def pon(self, *a, **k):
        pass


m = Muda(0, M.FIN)
_l = S.laud
S.laud = lambda *a, **k: np.zeros(1, np.float32)
for f in (M.celosia, M.k5, M.hidden, M.gasherbrum, M.cargas, M.dos, M.esquis, M.dos_lados, M.revelacion):
    f(m)
S.laud = _l
t_, n_ = np.array([q[0] for q in m.notas]), np.array([q[1] for q in m.notas])
#        escena, compás en que empieza la frase, frase, escala del tiempo
DONDE = [('celosia', 0, M.A, 1), ('k5', 4, M.B, 1), ('hidden', 8, M.A, 1), ('gasherbrum', 13, M.B, 1), ('cargas', 17, M.A, 1), ('dos', 23, M.B, .5), ('esquis', 25, M.A[:6], 1), ('2012, izquierda y derecha', 30, M.A[:6], 1), ('final', 38, M.TEMA, 1)]
mono, N = y.mean(1), 1 << 16


def peso(t, nota):
    """dB de esa nota (en la octava en que suene más) frente a la nota más fuerte de ese instante"""
    x = mono[int(t * sr):int((t + .30) * sr)]
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)), N)) ** 2
    f = np.fft.rfftfreq(N, 1 / sr)
    b = np.array([X[(f > g * .972) & (f < g * 1.029)].max() for g in 440 * 2 ** ((np.arange(33, 90) - 69) / 12)])
    # los graves pesan más en energía que en el oído: se compensan como en la curva A
    g = 440 * 2 ** ((np.arange(33, 90) - 69) / 12)
    a = 20 * np.log10(12194 ** 2 * g ** 4 / ((g ** 2 + 20.6 ** 2) * np.sqrt((g ** 2 + 107.7 ** 2) * (g ** 2 + 737.9 ** 2)) * (g ** 2 + 12194 ** 2)) + 1e-12)
    d = 10 * np.log10(b + 1e-12) + a
    return max(d[k] for k in range(57) if (33 + k) % 12 == nota % 12) - d.max(), d[[k for k in range(57) if 33 + k in (nota, nota - 12, nota + 12, nota - 24)]].max() - d.max()


for nom, c0, fr, es in DONDE:
    ok, w = 0, []
    for c, e, d, x in fr:
        t, k = M.T(c0) + (c * 8 + e) * M.E * es, M.n(x)
        ok += bool(((np.abs(t_ - t) < .03) & ((n_ - k) % 12 == 0)).any())
        w.append(peso(t + .02, k)[0])
    print(f'{nom:26s} {ok}/{len(fr)} notas en su sitio · pesan {np.mean(w):6.1f} dB frente a lo más fuerte · mandan en {sum(q > -.5 for q in w)} de {len(w)}')
    assert ok == len(fr), nom
L, q = S.sonoridad(y)
print(f'entera: {len(y) / sr:.2f} s · {L:.1f} LUFS · pico {20 * np.log10(S.pico_real(y)):.2f} dBTP')
e = sorted(M.ESC.items(), key=lambda k: k[1])
for (k, a), (_, b) in zip(e[:-1], e[1:]):
    z = q[int(M.T(a) * 10):int(M.T(b) * 10)]
    print(f'   {k:11s} media {10 * np.log10(np.mean(10 ** (z / 10))):6.1f} · máximo {z.max():6.1f} LUFS')


def lado(t, nota):
    """dB de esa nota a la derecha menos a la izquierda, justo después de tocarla (en ella o en su octava: la que no tape el bordón)"""
    q = []
    for l in (0, 1):
        x = y[int((t + .01) * sr):int((t + .36) * sr), l]
        X = np.abs(np.fft.rfft(x * np.hanning(len(x)), N)) ** 2
        f, g = np.fft.rfftfreq(N, 1 / sr), 440 * 2 ** ((nota - 69) / 12)
        q.append([X[(f > h * g * .985) & (f < h * g * 1.015)].max() + 1e-12 for h in (1, 2)])
    d = 10 * np.log10(np.array(q[1]) / np.array(q[0]))
    return d[np.abs(d).argmax()]


for nom, v, s in (('baja', M.BAJA, 1), ('sube', M.SUBE, -1)):
    z = [s * lado(M.T(30 + c, e), M.n(x)) for c, e, x in v]
    print(f'2012, la voz que {nom}: cuánto se va a su lado, nota a nota:', ' '.join(f'{q:+.0f}' for q in z), 'dB')
    assert np.mean(z[-3:]) > 8 and np.mean(z[-3:]) > np.mean(z[:3]) + 4, nom
assert np.abs(y).max() < .99 and np.abs(y[-200:]).max() < .003
print('sin saturación; acaba en silencio')
