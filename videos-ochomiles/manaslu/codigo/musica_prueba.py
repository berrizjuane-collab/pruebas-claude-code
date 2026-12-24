"""musica_prueba.py — lo que se puede comprobar de la música sin oídos: que el re no suene antes de que se mueva la niebla, que el mi agudo esté
siempre, que el final sea más pequeño, y que no sature.   python musica_prueba.py ../salida/fragmento.wav"""
import json
import sys

import numpy as np
import soundfile as sf

import musica as M
import sonido as S

y, sr = sf.read(sys.argv[1], dtype='float32')
K = json.load(open(sys.argv[1].replace('.wav', '.json')))
P, Q, _, _ = M.partitura(**(M.ENTERA if K['falsa'] > 45 else M.FRAGMENTO))
todas = [(t, n) for t, n, *_ in P] + [(t, n) for v in Q.values() for t, d, n, f in v]
re = sorted(t for t, n in todas if n % 12 in (2, 3))
assert re and abs(re[0] - K['re']) < 1e-6 and len(re) == 1, re
print('en la partitura el re aparece una sola vez, en', round(re[0], 2), 's')
ini = [max(n for t, n, *_ in P if abs(t - v) < 1e-6) for v in K['vueltas']]
assert ini == [M.n_(g) for g in M.GIRO]
print('los siete comienzos de vuelta son el giro:', ' '.join(M.GIRO))
mono, N = y.mean(1), 1 << 16
def nivel(a, b, f):                                                             # dB de una frecuencia frente al total del trozo
    x = mono[int(a * sr):int(b * sr)]
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)), max(N, len(x)))) ** 2
    fr = np.fft.rfftfreq(max(N, len(x)), 1 / sr)
    return 10 * np.log10(X[(fr > f * .985) & (fr < f * 1.015)].max() / X.max() + 1e-12)
mi, res = M.hz(M.n_('E6')), M.hz(M.n_('D#6'))
for nom, a, b in [(f'vuelta {i + 1}', v, v + 3) for i, v in enumerate(K['vueltas'])] + [('acorde', K['falsa'], K['silencio'] - 2.5), ('silencio', K['silencio'], K['verdad'] - .1), ('casa', K['casa'], K['losa'] - .3)]:
    print(f'{nom:9s} mi6 {nivel(a, b, mi):6.1f} dB   re#6 {nivel(a, b, res):6.1f} dB   (respecto a lo más fuerte)')
_, L = S.sonoridad(y)
m = lambda a, b: L[int(a * 10):int(b * 10)].max()
print(f"sonoridad momentánea máxima: vueltas {m(0, K['falsa']):.1f} · acorde {m(K['falsa'], K['falsa'] + 2):.1f} · silencio {m(K['silencio'] + .5, K['verdad'] - .5):.1f} · verdad {m(K['verdad'], K['losa'] - .5):.1f} LUFS")
assert np.abs(y).max() < .99 and np.abs(y[-200:]).max() < .002
print('sin saturación; acaba en silencio')
