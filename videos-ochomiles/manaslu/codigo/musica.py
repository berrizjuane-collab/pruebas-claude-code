"""musica.py — «La vuelta». Siete notas que dan vueltas a un muro.

    python musica.py ../salida/fragmento.wav           el fragmento de la propuesta (la obra entera, en pequeño)
    python musica.py ../salida/musica.wav --entera     las siete vueltas completas

Hay una sola melodía de siete notas (GIRO) y se oye a tres tamaños:

  · de cerca: es el dibujo que repiten las piedras, una nota por paso;
  · de lejos: cada vuelta empieza una nota más tarde, así que los siete comienzos de vuelta, puestos en fila, son otra vez el GIRO,
    tan despacio que nadie lo oye. Está debajo todo el tiempo, sin verse;
  · al final, a tamaño de persona, sola y dos octavas más arriba.

El engaño es de tonalidad. Todo parece estar en la mayor y la gran cadencia cae en la mayor. Pero en siete vueltas falta una nota,
el re: ni natural ni sostenido. La mayor y mi mayor solo se distinguen por ella. Cuando por fin suena es un re sostenido, sube
medio tono y llega a mi: esa era la casa. Y el mi agudo al que llega estaba sonando, casi inaudible, desde el primer segundo.

Partitura original. No cita ni imita ninguna pieza, canto ni mantra. Las piedras, el metal frotado, el aire y la losa del final son
síntesis propia (suma de modos); cuerdas y clarinetes suenan con MuseScore_General (MIT).
"""
import sys

import numpy as np

import sonido as S

E = 0.32                                                   # un paso
C = 7 * E                                                  # un compás: siete pasos
NOTA = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
n_ = lambda s: 12 * (int(s[-1]) + 1) + NOTA[s[0]] + s.count('#')
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

GIRO = ['E4', 'B4', 'A4', 'C#5', 'F#4', 'G#4', 'B4']
#         bajo   cuerdas (tres voces)      lo que siente la vuelta
CAMINO = [('A2', 'E3 A3 C#4', .30),      # el nombre
          ('E2', 'E3 G#3 B3', .36),      # el muro
          ('F#2', 'F#3 A3 C#4', .44),    # 1954
          ('A2', 'E3 A3 C#4', .54),      # 1956
          ('F#2', 'F#3 A3 C#4', .66),    # 1972, la noche
          ('C#3', 'E3 G#3 C#4', .54),    # 1974
          ('E2', 'E3 G#3 B3', .74)]      # 2012, y el último repecho


def piedra(notas, dur, seed=5):
    """una losa afinada que se golpea: modos de barra libre (1 : 2,76 : 5,40 : 8,93), algo torcidos porque no hay dos losas iguales.
    notas: (t, nota, fuerza, paneo)"""
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    r = np.random.default_rng(seed)
    alma = {}
    for t0, m, v, pan in notas:
        f = hz(m)
        if m not in alma:                                                       # cada altura es siempre la misma piedra
            q = np.random.default_rng(1000 + int(m))
            alma[m] = 1 + q.normal(0, .012, 4) * (0, 1, 1, 1), q.uniform(.8, 1.2, 4), 1 + q.uniform(.0008, .0022)
        torc, peso, doble = alma[m]
        i0, cola = int((t0 + r.normal(0, .004)) * S.SR), 1.15 * (440 / f) ** .55
        n = min(int(cola * 3.2 * S.SR), len(y) - i0)
        if n <= 0 or i0 < 0:
            continue
        t = np.arange(n) / S.SR
        x = np.zeros(n)
        for k, (h, a, c) in enumerate(((1, 1, 1), (2.756, .34, .34), (5.404, .20, .16), (8.933, .10, .08))):
            if f * h * torc[k] > 15000:
                break
            g = a * peso[k] * (v ** (.55 * k))
            x += g * (np.sin(2 * np.pi * f * h * torc[k] * t) + .35 * np.sin(2 * np.pi * f * h * torc[k] * doble * t + 1)) * np.exp(-3.4 * t / (cola * c))
        # el golpe: grano de piedra contra piedra
        g = r.standard_normal(min(n, int(.030 * S.SR)))
        g = np.diff(g, prepend=0) * np.exp(-np.arange(len(g)) / S.SR / .0035)
        x[:len(g)] += .16 * v * g
        x *= np.clip(t / .0012, 0, 1) * v
        a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        y[i0:i0 + n] += (.20 * x[:, None] * (np.cos(a), np.sin(a))).astype(S.F32)
    return y


def metal(m, curva, dur, seed=8):
    """metal frotado con arco, casi un hilo de aire: una nota tenida que respira"""
    t = np.arange(int(dur * S.SR)) / S.SR
    f, r = hz(m), np.random.default_rng(seed)
    amp = np.interp(t, *zip(*curva))
    y = np.zeros((len(t), 2))
    for l in (0, 1):
        for h, a, d in ((1, 1, 0), (1, .55, .7), (1, .45, -.9), (2.003, .10, .4), (3.01, .035, .9)):
            y[:, l] += a * np.sin(2 * np.pi * (f * h + d) * t + r.uniform(0, 6.28))
    b = S.filtro(r.standard_normal((len(t), 2)), 'band', (f * .985, f * 1.015), 2) * 2.2                      # el arco
    res = .80 + .20 * np.sin(2 * np.pi * t / 6.7) * np.sin(2 * np.pi * t / 4.1 + 1)
    return (.075 * (y + b) * (amp * res)[:, None]).astype(S.F32)


def losa(t0, dur, v=1.0):
    """alguien deja una losa sobre el muro: roce corto, golpe seco y se asienta"""
    r = np.random.default_rng(77)
    y = np.zeros((int(dur * S.SR), 2), S.F32)
    def pon(t, x, pan=0.0):
        i = int(t * S.SR)
        x = x[:len(y) - i]
        a = (pan + 1) * np.pi / 4
        y[i:i + len(x)] += (x[:, None] * (np.cos(a), np.sin(a))).astype(S.F32)
    t = np.arange(int(.30 * S.SR)) / S.SR
    pon(t0 - .27, .05 * v * S.filtro(r.standard_normal((len(t), 1)), 'band', (900, 4200))[:, 0] * np.sin(np.pi * t / .30) ** 2 * (.5 + .5 * np.abs(np.sin(2 * np.pi * 23 * t))), .15)
    for dt, g in ((0, 1.0), (.072, .30), (.118, .12)):
        t = np.arange(int(.35 * S.SR)) / S.SR
        x = sum(a * np.exp(-t / c) * np.sin(2 * np.pi * f * t + f) for f, a, c in ((173, .9, .055), (412, .7, .040), (937, .5, .026), (1730, .34, .016), (3120, .2, .009)))
        x += .5 * r.standard_normal(len(t)) * np.exp(-t / .004)
        pon(t0 + dt, .22 * v * g * x, .15)
    return y


def partitura(compases, espera=1.9, pas=.84):
    """→ (piedras, muestras {instrumento: notas}, expresión, marcas). compases: cuántos dura cada una de las siete vueltas;
    espera: el silencio después de la cumbre que no era; pas: el paso de la melodía pequeña"""
    P, M, X, K = [], {k: [] for k in ('cuerda', 'cello', 'bajo', 'clar', 'pizz')}, {}, {}
    r = np.random.default_rng(8163)
    t, paso, exp = 0.0, 0, []
    K['vueltas'] = []
    ult = len(compases) - 1
    for k, nc in enumerate(compases):
        ba, vo, fz = CAMINO[k]
        K['vueltas'].append(t)
        t0 = t
        for c in range(nc):
            for i in range(7):
                nota = GIRO[(k + i) % 7]
                # el último compás se ensancha: el cuerpo ya sabe que llega
                largo = E * (1 + (.10 + .16 * (i - 3)) * (i >= 3)) if k == ult and c == nc - 1 else E
                ang = 2 * np.pi * ((k + i) % 7) / 7 - 2 * np.pi * (paso / (7.0 * nc * 7 / 7) / 7)                 # las piedras están en corro y tú caminas
                ac = (1.0, .50, .66, .48, .74, .50, .58)[i]
                f = (.34 + .50 * fz) * ac * (1 + r.normal(0, .05))
                P.append((t, n_(nota), f, .75 * np.sin(ang)))
                if i == 0:                                                       # el comienzo de vuelta, una octava abajo: la melodía escondida
                    P.append((t, n_(nota) - 12, .55 * f + .12, .3 * np.sin(ang)))
                if k >= 3 and i in (2, 4):                                       # desde 1956 se suma otra mano
                    P.append((t + E / 2, n_(GIRO[(k + i + 3) % 7]) + 12, .20 + .16 * fz, -.75 * np.sin(ang)))
                if k == 6 and i % 2 == 1:
                    P.append((t + E / 2, n_(GIRO[(k + i) % 7]) + 12, .26 + .10 * c / nc, .6 * np.cos(ang)))
                t += largo
                paso += 1
        d = t - t0
        exp += [(t0, .52 + .50 * fz * .7), (t0 + d * .5, .60 + .5 * fz), (t, .55 + .5 * fz)]
        M['bajo'].append((t0, d - .05, n_(ba), 58 + 45 * fz))
        if k:
            for v in vo.split():
                M['cuerda'].append((t0, d + .10, n_(v), 42 + 50 * fz))
        if k >= 1:                                                                # la melodía grande: una nota por vuelta
            M['clar'].append((t0 + .02, d - .12, n_(GIRO[k]) - 12, 44 + 42 * fz))
        if k >= 2:
            for c in range(nc):
                for i in (0, 2, 4):
                    M['pizz'].append((t0 + c * C + i * E, .3, n_(ba) + (12 if i else 0), 46 + 50 * fz))
        if k >= 4:                                                                # la noche: los chelos se agitan por debajo
            v = [n_(x) for x in vo.split()]
            for j in range(int(round(d / (E / 2))) if k == 4 else 0):
                M['cello'].append((t0 + j * E / 2, E / 2, v[(0, 1, 2, 1, 0, 2, 1)[j % 7]], 40 + 34 * np.sin(np.pi * j * E / 2 / d)))
            if k > 4:
                M['cello'].append((t0, d, v[0] - 12 if v[0] - 12 > 35 else v[0], 60 + 40 * fz))
    # ---- la cumbre que no era: la mayor, todo dentro
    K['falsa'] = t
    for m, v in (('A1', 96), ('A2', 88)):
        M['bajo'].append((t, 4.6, n_(m), v))
    for m in ('E3', 'A3', 'C#4', 'E4', 'A4', 'C#5', 'E5', 'A5'):
        M['cuerda'].append((t, 4.4, n_(m), 84 if m[-1] != '5' else 70))
    for m in ('A2', 'E3', 'A3'):
        M['cello'].append((t, 4.4, n_(m), 84))
    for m in ('A3', 'C#4', 'E4'):
        M['clar'].append((t, 4.0, n_(m), 72))
    for i, m in enumerate(('A2', 'E3', 'A3', 'E4', 'A4', 'C#5', 'E5', 'A5')):
        P.append((t + .026 * i, n_(m), .50, -.7 + 1.4 * i / 7))
    for i, m in enumerate(('A4', 'E4', 'C#4', 'A3')):                             # y las piedras se paran, como quien se sienta
        P.append((t + (3, 5, 8, 12)[i] * E, n_(m), .42 - .07 * i, .3 - .2 * i))
    exp += [(t, 1.0), (t + 1.6, .92), (t + 4.6, .50), (t + 6, 0)]
    K['silencio'] = t + 6.4
    # ---- lo que quedaba: el giro, pequeño y arriba
    u = K['silencio'] + espera
    K['verdad'] = u
    for i, m in enumerate(GIRO):
        P.append((u + i * pas, n_(m) + 12, .30 + .02 * i, (-.35, -.2, -.1, 0, .1, .2, .1)[i]))
    u += 7 * pas
    K['re'] = u + .10
    P.append((K['re'], n_('D#6'), .36, .05))
    K['casa'] = K['re'] + 1.62
    P.append((K['casa'], n_('E6'), .40, 0.0))
    P.append((K['casa'] + .02, n_('E5'), .16, 0.0))
    K['losa'] = K['casa'] + 3.9
    K['fin'] = K['losa'] + 1.5
    X.update(cuerda=exp, clar=[(a, min(1, b * 1.05)) for a, b in exp], cello=exp)
    return P, M, X, K


#           programa  dB   paneo ancho  corte  sala
RUTA = dict(cuerda=(49, -1.5, .05, 1.1, 150, 1.0), cello=(42, -5.0, .28, .8, 60, .8), bajo=(43, -7.5, .12, .5, 32, .4), clar=(71, -2.5, -.26, .7, 90, 1.0), pizz=(45, -6.0, .18, .8, 50, .7),
            piedra=(None, -1.5, 0, 1.0, 90, .75), metal=(None, 0.0, 0, 1.3, 500, 1.3), aire=(None, -11.0, 0, 1.3, 160, .3), losa=(None, 5.0, 0, 1.0, 60, .5))


ENTERA, FRAGMENTO = dict(compases=[4] * 7, espera=3.0, pas=1.22), dict(compases=[2] * 7)


def mezcla(forma, log=print):
    P, M, X, K = partitura(**forma)
    fin = K['fin']
    n = int(fin * S.SR)
    q = {k: S.toca(sorted(v), RUTA[k][0], fin, X.get(k)) for k, v in M.items()}
    for k in ('cuerda', 'clar'):                                                   # con sordina: se les quita el brillo
        q[k] = .75 * S.filtro(q[k], 'low', 2100, 1) + .25 * q[k]
    q['clar'] -= .92 * S.filtro(q['clar'], 'band', (1170, 1310), 2)                 # el quinto armónico del si es un re sostenido: que no se adelante
    q['piedra'] = piedra(P, fin)
    f, s, v, c = K['falsa'], K['silencio'], K['verdad'], K['casa']
    q['metal'] = metal(n_('E6'), [(0, 0), (1.5, .045), (f - 3, .055), (f, .10), (f + 4, .11), (s, .12), (v, .085), (K['re'], .09), (c, .17), (c + 1.4, .16), (K['losa'] - .2, .09), (K['losa'], .08), (K['losa'] + .10, 0), (fin, 0)], fin)
    b = K['vueltas']
    q['aire'] = S.viento([(0, .25), (b[1], .12), (b[4] - 1, .15), (b[4] + 1.5, .85), (b[5], .30), (b[6], .22), (f, .3), (f + 3, .12), (s, .20), (v, .12), (c, .05), (K['losa'] - .3, .06), (K['losa'], 0), (fin, 0)], fin)
    q['losa'] = losa(K['losa'], fin)
    seco, env, pistas = np.zeros((n, 2), S.F32), np.zeros((n, 2), S.F32), {}
    for k, x in q.items():
        _, db, pan, w, hp, sala = RUTA[k]
        y = S.ancho(S.filtro(x[:n], 'high', hp), pan, w) * 10 ** (db / 20)
        pistas[k] = y
        seco += y
        env += y * sala
    y = seco + .36 * S.reverbera(S.filtro(env, 'high', 180), 3.6, .80, .028, 1956)
    y = S.filtro(y, 'high', 27)
    t = np.arange(n) / S.SR
    y *= (np.clip(t / .015, 0, 1) * np.clip((fin - t) / .35, 0, 1) ** 1.5)[:, None]
    y = y * 10 ** ((-17.0 - S.sonoridad(y)[0]) / 20)
    y, red = S.limita(y)
    l, L = S.sonoridad(y)
    log(f'{fin:.1f} s · {l:.1f} LUFS · pico real {20 * np.log10(S.pico_real(y)):.1f} dBTP · el limitador quita como mucho {-20 * np.log10(red):.1f} dB')
    log('marcas: ' + '  '.join(f'{k} {v:.2f}' for k, v in K.items() if k != 'vueltas') + '  vueltas ' + ' '.join(f'{v:.2f}' for v in K['vueltas']))
    return y, pistas, K, L


if __name__ == '__main__':
    import json
    import soundfile as sf
    y, pistas, K, L = mezcla(ENTERA if '--entera' in sys.argv else FRAGMENTO)
    sf.write(sys.argv[1], y, S.SR, subtype='PCM_24')
    json.dump(K, open(sys.argv[1].replace('.wav', '.json'), 'w'))
    for a in np.arange(0, len(y) / S.SR, 2.24):
        i, j = int(a * S.SR), int((a + 2.24) * S.SR)
        niv = {k: 20 * np.log10(np.sqrt((v[i:j] ** 2).mean()) + 1e-7) for k, v in pistas.items()}
        print(f'{a:5.1f} {L[int(a * 10):int(a * 10) + 20].mean():6.1f}  ' + ' '.join(f'{k[:5]}{v:4.0f}' for k, v in sorted(niv.items(), key=lambda z: -z[1]) if v > -70))
