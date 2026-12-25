"""musica.py — «A hombros». Una marcha de noventa pasos por minuto que va sumando gente.

    python3 musica.py ../salida/musica.wav                 la obra entera (89 s)
    python3 musica.py ../salida/fragmento.wav 12 34.7      un tramo

La partitura tiene un solo pulso, el paso, y una sola melodía de cinco notas (fa, sol, la, do, re) que cabe en cuatro compases y en cualquier
garganta. Lo que cambia es quién la lleva:

  · primero nadie: solo grava y una cuerda que cruje. Luego un laúd, luego una voz. Cada jornada de marcha se suma alguien;
  · de noche los bidones están vacíos y por eso suenan: son los mismos que de día callan, llenos, a la espalda;
  · en 1956 la melodía va al doble de lento; en 1975 la llevan dos voces de mujer, primero una y después las dos, a la par;
  · en 2011 pasa a menor y se corta en seco. Vuelve con un golpe, luego dos, luego todos;
  · al soltar la carga suena entera, y lo último que queda son los pasos ligeros de un hombre que ya no lleva nada.

Partitura original. No cita ni imita ninguna pieza balti ni de otro origen. Armonio, cuerdas y parte del coro suenan con MuseScore_General (MIT);
los pasos, la cuerda, los bidones, las palmas, el laúd, las voces, el fuego, el viento y el alud son síntesis propia.
"""
import sys

import numpy as np
from numba import njit

import guion as GU
import sonido as S

SR, F32 = S.SR, S.F32
P = GU.PASO
DUR = GU.TOTAL + 1.0
hz = lambda m: 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)
FA3, SOL3, LA3, DO4, RE3 = 53, 55, 57, 60, 50

#        nota, pulsos. Cuatro compases: la frase que pregunta y la que contesta
A_ = [(LA3, 1), (DO4, .5), (LA3, .5), (SOL3, 1), (FA3, 1), (SOL3, 1), (LA3, .5), (SOL3, .5), (FA3, 1), (RE3, 1)]
B_ = [(FA3, 1), (SOL3, .5), (LA3, .5), (DO4, 1.5), (LA3, .5), (SOL3, 1), (FA3, .5), (SOL3, .5), (FA3, 2)]
#        un acorde cada dos pasos: bajo y voces
ACORDES = [(41, (53, 57, 60)), (38, (53, 57, 62)), (36, (52, 55, 60)), (38, (53, 57, 62)), (34, (53, 58, 62)), (41, (53, 57, 60)), (36, (53, 55, 60)), (41, (53, 57, 60))]


def canta(frase, paso0, tr=0, k=1.0):
    """→ [(t, dur, nota)]"""
    o, s = [], paso0
    for n, d in frase:
        o.append((s * P, d * k * P, n + tr))
        s += d * k
    return o


def pon(y, t, x, g=1.0):
    i = int(round(t * SR))
    if i < 0:
        x, i = x[-i:], 0
    x = x[:max(0, len(y) - i)]
    y[i:i + len(x)] += x * g


def lado(x, p, w=0.0):
    """mono → estéreo. p de −1 a 1"""
    a = (np.clip(p, -1, 1) + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1).astype(F32) * 1.2


def curva(pts, n=None):
    t = np.arange(n or int(DUR * SR)) / SR
    return np.interp(t, [p[0] for p in pts], [p[1] for p in pts]).astype(F32)


# ---------------------------------------------------------------- lo que pisa, cruje y golpea
@njit(cache=True)
def _granos(n, t, f, q, a, fase, sr):
    y = np.zeros(n)
    for i in range(len(t)):
        k0 = int(t[i] * sr)
        m = int(q[i] * 6 * sr)
        w = 2 * np.pi * f[i] / sr
        for j in range(m):
            if k0 + j >= n:
                break
            y[k0 + j] += a[i] * np.exp(-j / (q[i] * sr)) * np.sin(w * j + fase[i]) * min(1.0, j / 8.0)
    return y


def grava(r, vel=1.0, peso=1.0, nieve=False):
    """una bota: el talón, y luego el pie que rueda. Muchas piedrecillas que se rozan, cada una con su nota; debajo, el peso"""
    n = int(.42 * SR)
    m = int(r.integers(150, 210) * (1.25 if nieve else 1))
    ta = np.abs(r.normal(0, .016, m))
    ro = .085 + np.abs(r.normal(0, .050, m)) + .02 * r.random(m)
    t = np.where(r.random(m) < .45, ta, ro)
    f = np.exp(r.normal(np.log(1350 if nieve else 2600), .52, m)).clip(300, 11000)
    q = np.exp(r.normal(np.log(.0021 if nieve else .0016), .5, m)).clip(.0004, .009)
    a = r.exponential(1, m) * np.exp(-t / .13) * (f / 2500) ** -.35
    y = _granos(n, t, f, q, a, r.random(m) * 6.28, SR) * .10
    j = np.arange(n) / SR
    z = np.sin(2 * np.pi * np.cumsum(52 + 60 * np.exp(-j / .018)) / SR) * np.exp(-j / .055) * (1 - np.exp(-j / .002))
    z += .5 * np.sin(2 * np.pi * np.cumsum(120 + 90 * np.exp(-j / .012)) / SR) * np.exp(-j / .026)
    return (vel * (y * (.9 if nieve else 1.0) + .42 * peso * z)).astype(F32)


def cruje(r, dur=.30, f=70.0, sube=1.25, vel=1.0):
    """cáñamo tenso: se agarra y se suelta muchas veces por segundo"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    v = f * np.linspace(1, sube, n) * (1 + .10 * np.sin(2 * np.pi * r.uniform(5, 9) * t + r.uniform(0, 6)))
    ph = np.cumsum(v) / SR
    k = np.nonzero(np.diff(np.floor(ph)))[0]
    x = np.zeros(n)
    x[k] = r.uniform(.4, 1.0, len(k))
    y = S.filtro(x, 'band', (520, 980), 2) * 1.0 + .7 * S.filtro(x, 'band', (1500, 2600), 2) + .25 * S.filtro(x, 'band', (3300, 5200), 2)
    return (vel * 1.6 * y * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.4).astype(F32)


@njit(cache=True)
def _modos(n, f, T, a, ph, glide, sr):
    y = np.zeros(n)
    for m in range(len(f)):
        p = ph[m]
        for i in range(n):
            t = i / sr
            p += 2 * np.pi * f[m] * (1 + glide * np.exp(-t / .022)) / sr
            y[i] += a[m] * np.exp(-6.9 * t / T[m]) * np.sin(p)
    return y


def bidon(r, f0=98.0, modo='hondo', vel=1.0):
    """un bidón de plástico vacío, boca abajo. hondo: la palma en el centro; canto: los dedos en el aro; seco: la mano se queda"""
    n = int(.62 * SR)
    ra = np.array((1.0, 1.58, 2.14, 2.66, 3.17, 3.92, 4.63, 5.70, 6.85))
    if modo == 'hondo':
        a, T, g, br = np.array((1.0, .50, .26, .16, .10, .06, .04, .02, .01)), .46 * ra ** -.62, .16, 900
    elif modo == 'canto':
        a, T, g, br = np.array((.16, .42, .62, .70, .60, .50, .40, .30, .22)), .24 * ra ** -.40, .03, 4200
    else:
        a, T, g, br = np.array((.62, .55, .40, .28, .18, .10, .06, .03, .02)), .15 * ra ** -.45, .10, 1600
    j = r.uniform(-.012, .012, len(ra))
    y = _modos(n, f0 * ra * (1 + j), T, a * r.uniform(.85, 1.15, len(ra)), r.random(len(ra)) * .5, g, float(SR))
    t = np.arange(n) / SR
    y += S.filtro(r.standard_normal(n), 'low', br) * np.exp(-t / .006) * (1.6 if modo == 'hondo' else 1.1)
    y += .10 * S.filtro(r.standard_normal(n), 'band', (180, 700)) * np.exp(-t / .07)              # el aire de dentro
    return (vel * .34 * y * (1 - np.exp(-t / .0006)) * np.clip((n - np.arange(n)) / 900, 0, 1)).astype(F32)


def palmas(r, gente=5, vel=1.0, sueltas=.011):
    """cada cual tiene sus manos y su sitio en el corro"""
    n = int(.20 * SR)
    y = np.zeros((n, 2), F32)
    t = np.arange(n) / SR
    for k in range(gente):
        d = max(0.0, r.normal(.012, sueltas))
        x = S.filtro(r.standard_normal(n), 'band', (r.uniform(700, 1000), r.uniform(1500, 2600))) * np.exp(-t / r.uniform(.006, .012))
        x += .35 * S.filtro(r.standard_normal(n), 'band', (2600, 7000)) * np.exp(-t / .004)
        x += .18 * S.filtro(r.standard_normal(n), 'band', (500, 1500)) * np.exp(-t / .040)
        x = np.r_[np.zeros(int(d * SR)), x][:n]
        y += lado(x * r.uniform(.7, 1.1), (k + .5) / gente * 1.5 - .75)
    return y * vel * .62 / np.sqrt(gente)


@njit(cache=True)
def _cuerda(n, N, frac, b, g, exc):
    """Karplus y Strong, con la afinación entre muestras"""
    L = np.zeros(N + 2)
    L[:N] = exc[:N]
    y = np.zeros(n)
    i, ant, ap, x1 = 0, 0.0, 0.0, 0.0
    c = (1 - frac) / (1 + frac)
    for k in range(n):
        v = L[i]
        y[k] = v
        lp = g * ((1 - b) * v + b * ant)
        ant = v
        ap_n = c * lp + x1 - c * ap
        x1, ap = lp, ap_n
        L[i] = ap_n
        i = (i + 1) % N
    return y


def laud(r, m, dur=1.2, vel=1.0, pua=.17):
    """cuerda doble sobre caja con parche de piel: ataque de púa, cuerpo seco"""
    f = float(hz(m))
    n = int(min(dur, 2.6) * SR)
    y = np.zeros(n)
    for d in (-.0012, .0014):
        per = SR / (f * (1 + d)) - .5
        N = int(per)
        e = S.filtro(r.standard_normal(N * 3), 'low', min(9000, 2400 + 5200 * vel))[N:2 * N]
        q = max(1, int(pua * N))
        e = e - np.roll(e, q)
        y += _cuerda(n, N, per - N, .36, .9965 ** (220 / f) if f < 220 else .9955, e / (np.abs(e).max() + 1e-9))
    t = np.arange(n) / SR
    y = y * np.clip((n - np.arange(n)) / (.05 * SR), 0, 1)
    c = sum(g * S.filtro(y, 'band', (f0 * .84, f0 * 1.19)) for f0, g in ((190, .9), (410, .8), (860, .55)))
    pi = S.filtro(r.standard_normal(n), 'band', (1200, 5200)) * np.exp(-t / .003) * .35
    return (vel * .30 * (.62 * y + 1.05 * c + pi)).astype(F32)


# ---------------------------------------------------------------- las voces
#          formantes: (Hz, ancho, ganancia en dB)
VOCAL = dict(m=((255, 70, 0), (1050, 160, -23), (2250, 260, -29), (3300, 400, -36)), a=((690, 95, 0), (1130, 115, -5), (2550, 170, -17), (3450, 260, -21)),
             o=((430, 80, 0), (820, 100, -7), (2500, 170, -24), (3350, 260, -27)), u=((330, 70, 0), (760, 95, -12), (2350, 170, -31), (3300, 260, -34)))


@njit(cache=True, fastmath=True)
def _voz(f, amp, H, Fo, Bw, Ga, sr, blk=64):
    n = len(f)
    y = np.zeros(n)
    ph = np.zeros(H)
    a0 = np.zeros(H)
    for i in range(0, n, blk):
        fm = f[i]
        a1 = np.zeros(H)
        for h in range(H):
            q = fm * (h + 1)
            if q > 9000:
                break
            s = 0.0
            for k in range(Fo.shape[1]):
                x = (q - Fo[i // blk, k]) / Bw[k]
                s += Ga[i // blk, k] / (1 + x * x * 4) ** .5
            a1[h] = s * (h + 1) ** -1.15
        for h in range(H):
            if a0[h] == 0 and a1[h] == 0:
                continue
            p, w = ph[h], 2 * np.pi * (h + 1) / sr
            for j in range(min(blk, n - i)):
                u = j / blk
                p += w * f[i + j]
                y[i + j] += (a0[h] * (1 - u) + a1[h] * u) * np.sin(p) * amp[i + j]
            ph[h] = p % (2 * np.pi)
        a0 = a1
    return y


def voz(notas, vocal='m', sexo='h', seed=1, vel=1.0, entra=.09, vib=1.0, suelta=.12, aire=.05):
    """una persona cantando sin palabras. notas: [(t, dur, nota)]; vocal: una o una lista por nota. → (t0, audio mono)"""
    r = np.random.default_rng(seed)
    t0, t1 = notas[0][0] - .15, notas[-1][0] + notas[-1][1] + .5
    n = int((t1 - t0) * SR)
    t = t0 + np.arange(n) / SR
    des, tarde, esc = r.normal(0, 6), r.normal(.012, .016), (1.0 if sexo == 'h' else 1.17) * r.uniform(.95, 1.06)
    m, a = np.full(n, float(notas[0][2])), np.zeros(n)
    vo = [vocal] * len(notas) if isinstance(vocal, str) else vocal
    B = 64
    Fo, Ga = np.zeros((n // B + 2, 4)), np.zeros((n // B + 2, 4))
    tb = t0 + np.arange(n // B + 2) * B / SR
    for i, (s, d, k) in enumerate(notas):
        s = s + tarde + r.normal(0, .007)
        u = np.clip((t - s + .045) / .085, 0, 1)
        m = m + (k - m) * u * u * (3 - 2 * u)
        lig = i + 1 < len(notas) and notas[i + 1][0] - (notas[i][0] + d) < .02
        e = np.clip((t - s) / entra, 0, 1) * np.clip((s + d - (0 if lig else .03) - t) / (.05 if lig else suelta) + (1 if lig else 0), 0, 1)
        fuerza = .84 + .16 * (abs((notas[i][0] / P) % 1.0) < .05)
        a = np.maximum(a, e * fuerza * (1 - .16 * np.clip((t - s) / max(d, .1), 0, 1)))
        v = np.clip((tb - s + .05) / .10, 0, 1)[:, None]
        q = np.array(VOCAL[vo[i]])
        Fo = Fo + (q[:, 0] * esc - Fo) * (v if i else 1)
        Ga = Ga + (10 ** (q[:, 2] / 20) - Ga) * (v if i else 1)
    dr = np.interp(t, np.linspace(t0, t1, int((t1 - t0) * 3) + 2), r.normal(0, 6, int((t1 - t0) * 3) + 2))
    ji = np.interp(t, np.linspace(t0, t1, int((t1 - t0) * 40) + 2), r.normal(0, 2.2, int((t1 - t0) * 40) + 2))
    vi = np.zeros(n)
    fv = r.uniform(4.7, 5.6)
    for s, d, k in notas:
        vi = np.maximum(vi, np.clip((t - s - .22) / .35, 0, 1) * (t < s + d))
    c = des + dr + ji + vib * 17 * vi * np.sin(2 * np.pi * fv * (t - t0) + r.uniform(0, 6))
    f = hz(m + c / 100)
    am = a * (1 + .05 * vi * np.sin(2 * np.pi * fv * (t - t0) + 1.2)) * (1 + .04 * np.interp(t, np.linspace(t0, t1, int((t1 - t0) * 12) + 2), r.normal(0, 1, int((t1 - t0) * 12) + 2)))
    y = _voz(f, am, 46, Fo, np.array([q[1] for q in VOCAL['a']], float) * 1.15, Ga, float(SR))
    if aire:
        y += aire * a * S.filtro(r.standard_normal(n), 'band', (260, 3800)) * (.4 if vocal == 'm' else 1)
    return t0, (vel * .115 * y).astype(F32)


def coro(y, notas, vocal='m', sexo='h', gente=5, vel=1.0, seed=10, abre=.75, **k):
    for q in range(gente):
        t0, x = voz(notas, vocal, sexo, seed + 7 * q, vel / np.sqrt(gente) * 1.15, **k)
        pon(y, t0, lado(x, (0 if gente == 1 else (q / (gente - 1) * 2 - 1) * abre)))


# ---------------------------------------------------------------- fuego, fichas, alud
def fuego(dur, seed=5, densidad=16):
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    m = int(dur * densidad)
    t, y = r.random(m) * dur, np.zeros((n, 2), F32)
    for l in (0, 1):
        q = r.random(m) < .7
        y[:, l] = _granos(n, t[q], np.exp(r.normal(np.log(2100), .55, q.sum())).clip(400, 9000), np.exp(r.normal(np.log(.0022), .6, q.sum())), r.exponential(1, q.sum()) ** 1.7, r.random(q.sum()) * 6.28, SR)
    b = S.filtro(r.standard_normal((n, 2)), 'band', (70, 420))
    b *= (.6 + .4 * np.interp(np.arange(n) / SR, np.linspace(0, dur, int(dur * 7) + 2), r.random(int(dur * 7) + 2)))[:, None]
    return (.30 * y + .30 * b).astype(F32)


def fichas(r, dur=1.0, m=130):
    """un paño de cartones que se da la vuelta, de punta a punta"""
    n = int((dur + .2) * SR)
    t = np.sort(r.beta(1.6, 1.6, m)) * dur
    y = np.zeros((n, 2), F32)
    for k in range(m):
        q = int(.03 * SR)
        j = np.arange(q) / SR
        x = S.filtro(r.standard_normal(q), 'band', (r.uniform(500, 1200), r.uniform(2200, 5200))) * np.exp(-j / r.uniform(.002, .006)) + .5 * np.sin(2 * np.pi * r.uniform(300, 620) * j) * np.exp(-j / .006)
        pon(y, t[k], lado(x.astype(F32), t[k] / dur * 1.7 - .85), r.uniform(.3, 1.0))
    return y * .20


def alud(dur, seed=9):
    """el chasquido, y todo lo que viene detrás. Nada de sustos: un peso que llega"""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros((n, 2), F32)
    for f0, f1, g, lo in ((24, 70, 1.5, 0), (70, 190, 1.1, .05), (190, 600, .55, .12), (600, 2400, .20, .20)):
        b = S.filtro(r.standard_normal((n, 2)), 'band', (f0, f1))
        m_ = np.interp(t, np.linspace(0, dur, int(dur * 9) + 2), .55 + .45 * r.random(int(dur * 9) + 2))
        y += (b * g * m_[:, None] * (np.clip((t - lo) / .75, 0, 1) ** 1.6)[:, None]).astype(F32)
    return y


def chasquido(r):
    n = int(.9 * SR)
    t = np.arange(n) / SR
    x = S.filtro(r.standard_normal(n), 'high', 900) * np.exp(-t / .007) * 1.2 + S.filtro(r.standard_normal(n), 'band', (200, 1500)) * np.exp(-t / .035)
    x += 1.5 * np.sin(2 * np.pi * np.cumsum(34 + 60 * np.exp(-t / .05)) / SR) * np.exp(-t / .22)
    return x.astype(F32) * .8


# ---------------------------------------------------------------- la partitura
def compone():
    n = int(DUR * SR)
    r = np.random.default_rng(1856)
    Z_ = lambda: np.zeros((n, 2), F32)
    pasos, percu, manos, cuer, voces, ambiente = (Z_() for _ in range(6))
    # ---- los pasos: el pulso de toda la obra
    def paso(s, quien=0, vel=1.0, peso=1.0, nieve=False, pan=None):
        d = 0 if quien == 0 else r.normal(.012, .022) + .02 * (quien % 3)
        q = (-.16 if s % 2 < 1 else .16) if pan is None else pan
        pon(pasos, s * P + d, lado(grava(r, vel, peso, nieve), q))
    for s in range(4, 38):
        paso(s, vel=1.0 if s < 18 else .80, peso=1.25 if s == 4 else 1.0)
        g = .9 if s < 18 else .5
        pon(pasos, s * P + .05, lado(cruje(r, r.uniform(.22, .34), r.uniform(58, 84), r.uniform(1.1, 1.5), g * .55), .28 if s % 2 else -.28))
    for s in range(18, 38):                                                  # a la vuelta de la carga aparece la fila
        for q in range(1, min(6, 1 + (s - 17) // 2) + 1):
            paso(s, q, .42 * r.uniform(.7, 1.1), .35, pan=.18 + .13 * q * (-1) ** q)
    # el esténcil: la brocha pica la lona, letra a letra
    for t0, m, d in ((1.00, 13, .045), (1.70, 7, .045)):
        for k in range(m):
            for _ in range(3):
                j = int(.05 * SR)
                x = S.filtro(r.standard_normal(j), 'band', (700, 3200)) * np.exp(-np.arange(j) / SR / .010)
                pon(percu, t0 + k * d + r.uniform(0, .10), lado(x.astype(F32), -.3 + .6 * k / m), .10)
    for k, t0 in enumerate((1.74, 1.98, 2.22)):
        pon(pasos, t0, lado(cruje(r, .34, 62 + 12 * k, 1.6, .85), (-.4, .1, .45)[k]))
    pon(pasos, 2.36, lado(cruje(r, .30, 46, .72, 1.1), 0))
    pon(percu, 4 * P, lado(bidon(r, 58, 'hondo', .55), 0))
    # ---- el laúd
    def toca(notas, vel=1.0, pan=-.22, tr=0, acomp=None):
        for t, d, m in notas:
            pon(cuer, t + r.normal(0, .004), lado(laud(r, m + tr, d * 1.6 + .5, vel * (1.0 if abs(t / P % 1) < .05 else .82)), pan))
    toca(canta(A_, 8), .80)
    toca([(s * P, P, m) for s, m in ((16, 53), (16.5, 57), (17, 60), (17.5, 62))], .62)
    toca([(s * P, P, m) for s, m in ((18, 65), (18.5, 60), (19, 57), (19.5, 60), (20, 62), (20.5, 57), (21, 60), (21.5, 55))], .60)
    toca(canta(A_ + B_, 22), .95)
    toca(canta(A_ + B_, 22, 12), .40, .25)
    for q, (b, ac) in enumerate(ACORDES):                                      # y el bajo de la caravana
        pon(cuer, (22 + 2 * q) * P, lado(laud(r, b + 12 if b < 40 else b, 1.3, .62), -.05))
    # ---- una voz; luego, cada jornada, una más
    coro(voces, canta(A_, 8)[5:], 'm', gente=1, vel=.72, seed=3, abre=0)
    todo = canta(A_ + B_, 22)
    for q in range(6):
        nn = [x for x in todo if x[0] >= (22 + 2 * q) * P - .01]
        t0, x = voz(nn, 'm', 'h', 31 + 5 * q, .46)
        pon(voces, t0, lado(x, (0, -.4, .4, -.7, .7, .15)[q]))
        if q >= 2:
            t0, x = voz([(t, d, m - 12 if m > 56 else m) for t, d, m in nn], 'm', 'h', 131 + 5 * q, .30)
            pon(voces, t0, lado(x, (.6, -.6, .3, -.2)[q - 2]))
    # ---- palmas y bidones de la marcha: se van sumando
    for s in range(20, 38):
        if s >= 26 and s % 2 == 1:
            pon(manos, s * P, palmas(r, 3 + (s - 26) // 4, .50))
        if s >= 30:
            pon(manos, (s + .5) * P, palmas(r, 3, .26))
        if s >= 24:
            pon(percu, s * P, lado(bidon(r, 87.3 if s % 2 == 0 else 116.5, 'hondo', .40 + .012 * (s - 24)), -.2))
        if s >= 32:
            for u, m, v in ((.5, 'canto', .22), (.75, 'canto', .16)):
                pon(percu, (s + u) * P, lado(bidon(r, 130.8, m, v), .3))
    # ---- la noche de los bidones: el primer golpe enciende el fuego
    G1 = [(0, 'hondo', 87.3, 1.0), (.5, 'canto', 131, .42), (.75, 'canto', 131, .34), (1, 'seco', 116.5, .70), (1.5, 'hondo', 87.3, .62), (2, 'hondo', 87.3, .84), (2.5, 'canto', 131, .44), (3, 'seco', 116.5, .78), (3.25, 'canto', 147, .30), (3.5, 'canto', 131, .48), (3.75, 'canto', 147, .34)]
    pon(percu, 38 * P, lado(bidon(r, 87.3, 'hondo', 1.15), -.12))
    pon(percu, 39 * P, lado(bidon(r, 87.3, 'hondo', .95), -.12))
    for u in (39.5, 39.75):
        pon(percu, u * P, lado(bidon(r, 131, 'canto', .55), .1))
    for c in range(3):
        for u, m, f, v in G1:
            pon(percu, (40 + 4 * c + u) * P + r.normal(0, .004), lado(bidon(r, f, m, v * (.86 + .07 * c)), -.15 if f < 100 else (.05 if f < 120 else .30)))
        for u, m, f, v in ((0, 'hondo', 65.4, .55), (1.5, 'hondo', 65.4, .32), (2, 'hondo', 65.4, .48), (1.25, 'canto', 174.6, .20), (2.75, 'canto', 174.6, .22)):     # y otro bidón, más grande, enfrente
            if c:
                pon(percu, (40 + 4 * c + u) * P + r.normal(.004, .006), lado(bidon(r, f, m, v), .5))
        for u in range(4):
            if 4 * c + u >= 1:
                pon(manos, (40 + 4 * c + u) * P, palmas(r, 4 + 2 * c, (.62 if u % 2 else .34) * (.8 + .1 * c)))
        if c == 2:
            for u in (.5, 1.5, 2.5, 3.5):
                pon(manos, (48 + u) * P, palmas(r, 5, .30))
    pon(percu, 52 * P, lado(bidon(r, 87.3, 'hondo', .95), -.12))
    pon(percu, 52 * P, lado(bidon(r, 65.4, 'hondo', .60), .4))
    pon(manos, 52 * P, palmas(r, 8, .55))
    llama = canta(B_[:5], 40, 12)                                            # pregunta uno
    t0, x = voz(llama, ['a', 'a', 'a', 'o', 'a'], 'h', 77, .95, vib=1.3, aire=.07)
    pon(voces, t0, lado(x, -.18))
    contesta = canta(B_[5:8] + [(FA3, 2)], 44)                               # contestan todos
    coro(voces, contesta, 'o', gente=6, vel=.95, seed=200)
    coro(voces, [(t, d, m + 12) for t, d, m in contesta], 'o', gente=2, vel=.34, seed=260)
    juntos = canta([(LA3, 1), (DO4, .5), (LA3, .5), (DO4, 1), (RE3 + 12, 1), (DO4, 1.6)], 48)
    coro(voces, juntos, 'a', gente=7, vel=1.10, seed=300)
    coro(voces, [(t, d, m - (3 if m in (60, 57) else 5)) for t, d, m in juntos], 'o', gente=4, vel=.62, seed=360)
    toca(canta(B_[:5], 40, 12) + contesta + juntos, .55, -.35)
    # ---- 1956: al doble de lento, y arriba
    lento = canta(A_[:5], 54, 0, 2.0)
    for s in range(56, 62):                                                    # tres que suben, un paso por pulso
        for q in range(3):
            paso(s, q, (.20 + .05 * (s - 56) / 5) * r.uniform(.8, 1.1), .25, True, (-.25, 0, .25)[q])
    toca([(t, d, m) for t, d, m in lento[:4]], .42, .2, 12)
    pon(percu, 62 * P, lado(bidon(r, 58, 'hondo', .55), 0))
    toca(canta([(SOL3, 1), (FA3, .5), (SOL3, .5), (FA3, 2)], 64), .55)
    # ---- 1975: la cuerda se tensa, y dos voces
    for s in range(68, 88):
        if s < 80:
            pon(pasos, s * P + .02, lado(cruje(r, .26, r.uniform(66, 88), 1.35, .62 if s % 2 == 0 else .34), .15))
        for u, m in ((0, (53, 50, 48, 50, 46, 53, 48, 53)[((s - 72) // 2) % 8]), (.5, 60), (1, None)):
            if m:
                pon(cuer, (s + u) * P + r.normal(0, .004), lado(laud(r, m, .8, .40 if u == 0 else .27), -.25 if u == 0 else .1))
        pon(percu, s * P, lado(bidon(r, 65.4, 'hondo', .26 + .10 * (s >= 80)), 0))
        if s >= 76 and s % 2:
            pon(manos, s * P, palmas(r, 4, .22 + .10 * (s >= 80)))
        if s >= 80:
            pon(percu, (s + .5) * P, lado(bidon(r, 131, 'canto', .20), .25))
    t0, x = voz(canta(A_, 72, 12), 'u', 'm', 501, .92, vib=1.1)
    pon(voces, t0, lado(x, -.20))
    t0, x = voz(canta(B_, 80, 12), ['o'] * 9, 'm', 501, .90, vib=1.1)
    pon(voces, t0, lado(x, -.24))
    otra = [(69, 1), (72, .5), (72, .5), (77, 1.5), (72, .5), (72, 1), (69, .5), (70, .5), (69, 2)]             # la segunda voz, por encima: se tienen la una a la otra
    t0, x = voz(canta(otra, 80), ['o'] * 9, 'm', 523, .74, vib=1.1)
    pon(voces, t0, lado(x, .24))
    # ---- 2011: en menor
    pon(manos, 88 * P - .05, fichas(r, 1.05))
    for s in range(88, 98):
        for q in range(3):
            paso(s, q, .34 * r.uniform(.8, 1.1), .45, True, (-.3, 0, .3)[q])
        for u in (0, .5):
            pon(percu, (s + u) * P, lado(bidon(r, 58.3 if u == 0 else 65.4, 'seco', (.40 if u == 0 else .22) * (.75 + .05 * (s - 88))), 0))
        if s >= 94:
            for u in (.25, .75):
                pon(percu, (s + u) * P, lado(bidon(r, 65.4, 'seco', .16 + .05 * (s - 94)), .1))
    # ---- vuelve: uno, dos, todos
    pon(percu, 106 * P, lado(bidon(r, 87.3, 'hondo', 1.10), 0))
    for u, v in ((108, 1.05), (108.5, .90)):
        pon(percu, u * P, lado(bidon(r, 87.3, 'hondo', v), 0))
    for c in range(1):
        for u, m, f, v in G1:
            pon(percu, (110 + u) * P + r.normal(0, .004), lado(bidon(r, f, m, v), -.15 if f < 100 else (.05 if f < 120 else .30)))
            pon(percu, (110 + u) * P + r.normal(.006, .006), lado(bidon(r, f * .75, m, v * .5), .45))
    for s in range(110, 114):
        pon(manos, s * P, palmas(r, 8, .62 if s % 2 else .46))
        for q in range(4):
            paso(s, q, .5, .7, pan=(-.4, .4, -.15, .15)[q])
        if s >= 112:
            pon(manos, (s + .5) * P, palmas(r, 6, .42))
    for k in range(8):                                                       # el redoble
        pon(percu, (112 + k / 4) * P, lado(bidon(r, 116.5, 'seco', .22 + .07 * k), -.3 + .08 * k))
    coro(voces, canta([(SOL3, 1), (LA3, 1), (DO4, .98)], 111), 'a', gente=6, vel=.80, seed=600)
    # ---- la carga llega al suelo
    pon(percu, 114 * P, lado(bidon(r, 49, 'hondo', 1.0), 0))
    pon(pasos, 114 * P, lado(grava(r, 1.3, 2.4), 0))
    for k, s in enumerate((114.6, 115.2)):
        pon(pasos, s * P, lado(cruje(r, .40, 80 - 16 * k, .55, .55), (-.3, .3)[k]))
    fin = canta(A_ + B_, 114)
    toca(fin, 1.0)
    toca([(t, d, m + 12) for t, d, m in fin], .46, .28)
    coro(voces, fin[:-1] + [(fin[-1][0], 1.9 * P, FA3)], ['o'] * len(fin), gente=7, vel=.98, seed=700)
    coro(voces, [(t, d, m + 12) for t, d, m in fin], ['o'] * len(fin), 'm', gente=4, vel=.52, seed=760)
    ter = {LA3: 60, DO4: 65, SOL3: 60, FA3: 57, RE3: 57}
    coro(voces, [(t, d, ter[m]) for t, d, m in fin], ['o'] * len(fin), gente=3, vel=.40, seed=800)
    for q, (b, ac) in enumerate(ACORDES):
        pon(cuer, (114 + 2 * q) * P, lado(laud(r, b + 12 if b < 40 else b, 1.3, .66), -.05))
    for c in range(4):
        for u, m, f, v in G1:
            if c < 3 or u < 2.2:
                pon(percu, (114 + 4 * c + u) * P + r.normal(0, .004), lado(bidon(r, f, m, v * (.62 if c == 0 else .72)), -.15 if f < 100 else (.05 if f < 120 else .30)))
        for u in (1, 3):
            if c < 3 or u < 2:
                pon(manos, (114 + 4 * c + u) * P, palmas(r, 7, .55))
                pon(manos, (114 + 4 * c + u - .5) * P, palmas(r, 4, .22))
    for k in range(20, 36):                                                    # pasos ligeros: a dos por pulso, casi un baile
        s = 114 + k / 2
        if s >= 122:
            paso(s, 0, .62 if s < 130 else .74, .30, pan=-.12 if k % 2 else .12)
    toca([(130 * P, 2.0, FA3), (130.5 * P, 2.0, DO4), (131 * P, 2.4, 65)], .62)
    q = curva([(0, 0), (4.0, 0), (6.0, 1), (DUR, 1)])[:, None]                  # el primer paso pesa; los demás no hacen falta tan hondos
    pasos = pasos * (1 - q) + S.filtro(pasos, 'high', 52) * q
    # ---- fuego, viento, alud
    pon(ambiente, 38 * P, fuego(16 * P + 1.0) * curva([(0, 0), (.25, 1), (13.2 * P, 1), (15.6 * P, 0)], int((16 * P + 1.0) * SR))[:, None], .80)
    vi = S.viento([(0, .02), (.6, .16), (2.4, .10), (4, .05), (12, .04), (25, .02), (34, .05), (36, .15), (41, .20), (45, .10), (47, .14), (57, .12), (59, .30), (63, .46), (65.3, .56), (65.34, .10), (66.9, .02), (70.6, .015), (73, .10), (76, .06), (84, .05), (88, .05), (89, .0)], DUR)
    ambiente += vi * .9
    pon(ambiente, 98 * P, lado(chasquido(r), .1), .95)
    av = alud(5.6)
    k = curva([(0, 0), (.06, .10), (1.0, .85), (1.42, 1.0), (1.62, .30), (2.2, .05), (5.4, .0)], len(av))
    lo = S.filtro(av, 'low', 150)
    m = curva([(0, 0), (1.40, 0), (1.62, 1), (6, 1)], len(av))
    pon(ambiente, 98 * P, (av * (1 - m)[:, None] + lo * m[:, None]) * k[:, None], .95)
    # ---- armonio, cuerdas y coro muestreado
    fl = 1.5
    ar = [(.15, 4 * P - .15, 41, 60), (.3, 4 * P - .3, 48, 54), (4 * P, 14 * P, 41, 58), (4 * P, 14 * P, 48, 50)]
    for q, (b, ac) in enumerate(ACORDES):
        if q >= 2:
            ar += [((22 + 2 * q) * P, 2 * P, m, 46 + 2 * q) for m in ac]
        ar.append(((22 + 2 * q) * P, 2 * P, b if b > 36 else b + 12, 52))
        ar += [((114 + 2 * q) * P, 2 * P * (1.0 if q < 7 else .95), m, 66) for m in (*ac, b if b > 36 else b + 12)]
    ar += [(18 * P, 4 * P, 41, 52), (18 * P, 4 * P, 48, 46), (52 * P, 6 * P, 38, 44), (52 * P, 6 * P, 45, 40), (58 * P, 4 * P, 34, 46), (58 * P, 4 * P, 41, 44), (62 * P, 6 * P, 41, 56), (62 * P, 6 * P, 48, 50), (62 * P, 6 * P, 57, 48)]
    armonio = S.toca(ar, 20, DUR, [(0, .20), (2.5, .85), (2.7, .55), (12, .60), (25, .85), (25.4, .0), (34.6, .5), (45, .8), (75, .9), (86, .85), (88, 0)])
    cu = [(52 * P, 6 * P, 50, 40), (58 * P, 4 * P, 53, 48), (58 * P, 4 * P, 58, 44), (62 * P, 3 * P, 46, 74), (62 * P, 3 * P, 58, 70), (62 * P, 3 * P, 65, 72), (62 * P, 3 * P, 74, 66), (65 * P, 3 * P, 41, 62), (65 * P, 3 * P, 57, 58), (65 * P, 3 * P, 65, 58), (65 * P, 3 * P, 72, 56)]
    for q, (b, ac) in enumerate(ACORDES):
        cu += [((72 + 2 * q) * P, 2 * P + .05, m, 50 + 3 * q) for m in (b + 12 if b < 40 else b, *ac)]
        cu += [((114 + 2 * q) * P, 2 * P + .05, m, 78) for m in (b, b + 12, *ac, ac[1] + 12)]
    cuerdas = S.toca(cu, 48, DUR, [(0, .5), (40, .55), (41.33, 1.0), (45, .55), (53, .75), (58.6, .85), (75.9, .8), (76.1, 1), (86, .95), (87.6, .3), (89, 0)])
    # el chelo dice la frase larga; y en 2011, en menor, con los contrabajos en corcheas
    ce = [(t, d + .05, m - 12 if m > 55 else m, 74) for t, d, m in lento]
    me = {LA3: 53, DO4: 57, SOL3: 52, FA3: 50, RE3: 45}
    ce += [(t, d + .02, me[m], 88) for t, d, m in canta(A_, 88)]
    chelo = S.toca(ce, 42, DUR, [(0, .8), (58, .9), (64, 1.0), (65.33, 1.0), (65.36, 0), (89, 0)])
    ba = []
    for s in range(88, 98):
        b = (38, 34, 36, 38, 33)[(s - 88) // 2]
        ba += [((s + u) * P, P * .42, b, 78 + 3 * (s - 88)) for u in (0, .5)] + [((s + u) * P, P * .42, b + 12, 60 + 3 * (s - 88)) for u in (0, .5)]
    bajos = S.toca(ba, 48, DUR, [(0, .8), (65.32, 1), (65.36, 0), (89, 0)])
    co = [(t, d + .04, m, 70) for t, d, m in contesta + juntos] + [(t, d + .04, m, 74) for t, d, m in fin] + [(t, d + .04, m + 12, 60) for t, d, m in fin] + [(62 * P, 5.5 * P, m, 58) for m in (58, 65, 70)]
    coro_ = S.toca(co, 53, DUR, [(0, .9), (89, .9)])
    corta = curva([(0, 1), (98 * P - .004, 1), (98 * P + .010, 0), (106 * P - .02, 0), (106 * P - .01, 1), (DUR, 1)])[:, None]       # aquí se corta todo en seco
    cerca = pasos * 1.15 + percu * 1.0 + manos * .82
    lejos = cuer * .95 + voces * 1.0 + armonio * .46 + cuerdas * .50 + chelo * .60 + bajos * .52 + coro_ * .34
    campo = S.reverbera(cerca * corta, 1.1, .7, .018, 21) * .16 + S.reverbera((lejos + manos * .3) * corta, 2.6, .55, .030, 22) * .30
    campo += S.reverbera(percu * curva([(0, .3), (25, .3), (25.3, 1), (36, 1), (37, .3), (70.5, 1), (74, .6), (88, .6)])[:, None] * corta, 3.4, .35, .045, 23) * .16
    y = (cerca + lejos) * corta + campo + ambiente
    # la mezcla respira con el relato
    y *= curva([(0, .95), (2.6, .95), (12, 1.0), (25.3, 1.0), (25.4, 1.05), (34.7, .92), (35.5, 1.10), (45, 1.12), (53, 1.06), (58.6, .98), (65.3, .96), (65.4, .92), (70.6, 1.0), (76, .92), (86.6, .94), (88, 1.05)])[:, None]
    return y


#            la mano en el potenciómetro, en dB: cada escena a su altura
MEZCLA = [(0, 2.5), (2.6, 1.8), (5, 0), (14, 0), (20, -1.0), (25.2, -1.8), (25.33, .2), (27, .5), (29.3, 1.2), (32, 3.2), (34.6, 2.8), (35.0, 0), (41.2, .5), (41.33, 2.6), (45, 1.4), (48, -.9), (53.2, -.5), (53.4, 1.5), (58.6, 1.1),
          (59, .6), (62, 1.2), (65.30, 2.6), (65.34, 0), (73.2, .5), (73.4, 1.9), (75.9, 1.2), (76.0, .5), (81, .6), (86, .8), (88, 1.5)]


def maestro(y):
    y = S.filtro(y, 'high', 28)
    y = y + .22 * S.filtro(y, 'high', 5200, 1) - .14 * S.filtro(y, 'band', (230, 420), 1)                              # un poco de aire y menos barro
    e = np.sqrt(S.uniform_filter1d((y ** 2).mean(1), int(.16 * SR)) + 1e-9)                                           # un compresor lento: junta sin aplastar
    u = np.median(e[e > e.max() * .05]) * 1.5
    g = np.minimum(1, (np.maximum(e, 1e-6) / u) ** -.30)
    y = y * S.uniform_filter1d(g, int(.06 * SR))[:, None]
    y = y * (10 ** (curva(MEZCLA, len(y)) / 20))[:, None]
    for _ in range(3):
        L, _c = S.sonoridad(y)
        y, m = S.limita(y * 10 ** ((-16.0 - L) / 20), .83)
    return y, m


if __name__ == '__main__':
    import os
    import time
    import soundfile as sf
    i = time.time()
    y = compone()
    y, g = maestro(y)
    a, b = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0, GU.TOTAL)
    y = y[int(a * SR):int(b * SR)].copy()
    c = int(.25 * SR)
    y[-c:] *= np.linspace(1, 0, c)[:, None] ** 1.5
    if a:
        y[:c] *= np.linspace(0, 1, c)[:, None]
    os.makedirs(os.path.dirname(sys.argv[1]) or '.', exist_ok=True)
    sf.write(sys.argv[1], y, SR, subtype='PCM_24')
    L, l = S.sonoridad(y)
    print(f'{len(y) / SR:.2f} s · {L:.1f} LUFS · pico real {20 * np.log10(S.pico_real(y)):.1f} dBTP · el limitador baja como mucho {-20 * np.log10(g):.1f} dB · {time.time() - i:.0f} s')
